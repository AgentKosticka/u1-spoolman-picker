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
from catalogue import project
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
def gcode(script):
    request=http.Request('http://127.0.0.1:7125/printer/gcode/script',
                         data=url.urlencode(dict(script=script)).encode())
    with http.urlopen(request,timeout=4) as response:
        if json.load(response).get('result')!='ok':
            raise RuntimeError('Bridge request failed')

def recovery_targets(data,records):
    if data['state']!='standby':
        return []
    return [t for t in range(4) if not data['tools'][t] and data['exists'][t]
            and not is_untagged_filament(records.get(str(t)))]

def recover_once(data,records):
    # Re-read only unresolved tagged channels during startup. Never write tags.
    uptime=float(Path('/proc/uptime').read_text().split()[0])
    done=root/'rfid-checked'
    if done.exists() or not 45<=uptime<=300 or not (root/'enabled').exists():
        return
    if data['state']!='standby' or (root/'request').exists():
        return
    targets=recovery_targets(data,records)
    done.touch()
    if not targets:return
    previous=get('server/spoolman/status')['spool_id']
    for t in targets:
        if (root/'request').exists() or t not in recovery_targets(state(),tags()):break
        gcode(f'FILAMENT_DT_UPDATE CHANNEL={t}')
        time.sleep(.8)
    time.sleep(2)
    now=state()
    if (previous and previous in now['tools'] and now['state']=='standby'
        and not (root/'request').exists() and get('server/spoolman/status')['spool_id']!=previous):
        gcode('SH_SET_ACTIVE_TOOL TOOL='+str(now['tools'].index(previous)))

def refresh():
    try:
        rolls=inventory()
        data=state()
        records=tags()
        try:recover_once(data,records)
        except Exception as e:print('RFID retry:',type(e).__name__,flush=True)
        hints=markers(rolls,data['tools'],records)
        frames=[project(rolls,t,data['tools'],hints,False,'Bridge connected') for t in range(4)]
        for t,frame in enumerate(frames):
            publish('cache2-'+str(t),frame)
            publish('view2-'+str(t),frame)
    except Exception as exc:
        print('Inventory refresh:',type(exc).__name__,flush=True)
        for t in range(4):
            path=root/('cache2-'+str(t))
            if path.exists():
                b=bytearray(path.read_bytes())
                b[4:8]=struct.pack('<I',1)
                b[16:48]=b'Offline | cached'.ljust(32,b'\0')
                publish('view2-'+str(t),b)
            else:
                publish('view2-'+str(t),project([],t,[None]*4,{},True,'Offline | no cache'))

def main():
    deadline=0
    req=root/'request'
    while True:
        if req.exists():
            if req.stat().st_size!=8:
                if time.time()-req.stat().st_mtime>3:
                    publish('status',b'Incomplete pick')
                    req.unlink(missing_ok=True)
                time.sleep(.1)
                continue
            publish('status',b'Checking')
            try:msg=assign(*struct.unpack('<II',req.read_bytes()))
            except ValueError as exc:msg=str(exc)[:16]
            except Exception:msg='Check connection'
            publish('status',msg.encode('ascii','replace'))
            req.unlink()
            deadline=0
        if time.monotonic()>=deadline:
            refresh()
            deadline=time.monotonic()+12
        time.sleep(.15)
if __name__=='__main__':main()
