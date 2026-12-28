"""On-printer worker. Handles manual assignments from the native picker."""
from pathlib import Path
import time,struct,os,json,urllib.request as http,urllib.parse as url,re
from picker import plan
import sys
sys.path.append('/home/lava/klipper/klippy/extras')
from spoolman.spool_candidates import candidate_spools
from spoolman.filament_info import is_untagged_filament
def tags():
    return json.loads(Path('/oem/printer_data/config/bespok3d/data/rfid_data.json').read_text())
def markers(rolls,tools,records):
    marks={}
    for i,spool in enumerate(tools):
        tag=records.get(str(i))
        if spool:
            marks[spool]=f'T{i+1}'
        elif not is_untagged_filament(tag):
            for r in candidate_spools(tag,rolls)[:2]:
                marks.setdefault(r['id'],f'T{i+1}?')
    return marks
def catalogue():
    rolls=inventory()
    marks=markers(rolls,state()['tools'],tags())
    return b''.join(row(s,marks.get(s['id'],'')) for s in rolls[:64])
root=Path('/tmp/u1-picker')
def publish(name,data):
    temp=root/(name+'.new')
    temp.write_bytes(data)
    temp.replace(root/name)
def get(path):
    with http.urlopen('http://127.0.0.1:7125/'+path,timeout=3) as f:
        return json.load(f)['result']
def state():
    stat=get('printer/objects/query?print_stats&print_task_config'+''.join('&gcode_macro%20T'+str(i) for i in range(4)))['status']
    task=stat['print_task_config']
    if task['extruder_map_table'][:4]!=list(range(4)): raise ValueError('Tool remapped')
    return dict(colors=task['filament_color_rgba'],tools=[stat[f'gcode_macro T{i}']['spool_id'] for i in range(4)],state=stat['print_stats']['state'],official=task['filament_official'],exists=task['filament_exist'])
def inventory():
    if not get('server/spoolman/status')['spoolman_connected']:raise ValueError('Disconnected')
    host=get('server/config')['config']['spoolman']['server'].rstrip('/')
    with http.urlopen(host+'/api/v1/spool',timeout=4) as f:
        return [s for s in json.load(f) if not s.get('archived') and s.get('remaining_weight')!=0]
def row(s,mark):
    f=s['filament']
    name=(f.get('vendor') or {}).get('name') or 'Generic'
    grams=s.get('remaining_weight')
    desc=(f.get('name') or f['material']).replace('PLA ','').replace('SnapSpeed ','')
    desc=desc.split()[-1]
    weight='' if grams==None else f' {grams:.0f}g'
    if mark:
        name=mark+' '+{'FlashForge':'Flash','Snapmaker':'Snap'}.get(name,name[:5])
    title=f"{name[:10]} #{s['id']}\n{desc[:9]}{weight}"
    rgb=(f.get('color_hex') or f.get('multi_color_hexes') or '888888').split(',')[0]
    return struct.pack('<II64s',s['id'],int(rgb,16),title.encode('ascii','replace'))
def assign(t,s):
    rolls=inventory()
    data=state()
    if not 0<=t<4 or not data['exists'][t]:return 'No filament'
    if data['tools'][t]==s:return 'Already set'
    if not is_untagged_filament(tags().get(str(t))) or data['official'][t]:return 'RFID protected'
    script=plan(dict(data,rolls=rolls),t,s)
    if not (root/'enabled').exists():return 'Preview only'
    req=http.Request('http://127.0.0.1:7125/printer/gcode/script',data=url.urlencode(dict(script=script)).encode())
    with http.urlopen(req,timeout=4) as f:
        if json.load(f).get('result')!='ok':return 'Check tool'
    filament=next(r['filament'] for r in rolls if r['id']==s)
    color=(filament.get('color_hex') or '')[:6].upper()
    deadline=time.monotonic()+7
    while time.monotonic()<deadline:
        time.sleep(.25)
        current=state()
        if current['tools'][t]!=s:continue
        if color and not filament.get('multi_color_hexes') and current['colors'][t][:6].upper()!=color:continue
        time.sleep(.35)  # let the stock overview receive its subscription update
        return 'Assigned'
    return 'Check tool'
def main():
    refresh=0
    while True:
        if time.monotonic()>refresh:
            try:publish('rows',catalogue())
            except Exception:publish('rows',b'')
            refresh=time.monotonic()+15
        req=root/'request'
        if req.exists() and req.stat().st_size==8:
            publish('status',b'Checking')
            try:msg=assign(*struct.unpack('<II',req.read_bytes()))
            except ValueError as e:msg=str(e)[:16]
            except Exception:msg='Check tool'
            publish('status',msg.encode('ascii','replace'))
            req.unlink()
            refresh=0
        time.sleep(.2)
if __name__=='__main__':main()
