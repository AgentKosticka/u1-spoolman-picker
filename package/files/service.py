#!/usr/bin/python3 -B
"""Bespok3D U1 display extension. All generated files reside on tmpfs."""
import hashlib, json, os, signal, stat, subprocess as sp, sys, time
from pathlib import Path
if os.name=="posix": import fcntl
from urllib.request import urlopen

HERE=Path(__file__).resolve().parent
BASE=Path('/userdata/bespok3d')
RUN=Path('/tmp/u1-picker')
GUI=Path('/usr/bin/gui')
IMAGE=RUN/'picker-gui'
LOG=BASE/'var/log/u1-spoolman-picker.log'
MODE=HERE.parent/'user_vars.json'
BUILD='2.2.0.262_20261207151246'
STOCK='219d268074105446f62aa57b52ecff5de31b784ac1f92514c002838ca921eff8'
def digest(data):
    return hashlib.sha256(data).hexdigest()
def supported(version,build,stock):
    return version=='2.2.0' and build==BUILD and digest(stock)==STOCK
def firmware():
    return (Path('/etc/VERSION').read_text().strip(),Path('/etc/FULLVERSION').read_text().strip())
def make_image(stock,patch):
    if digest(stock)!=STOCK: raise ValueError('unsupported stock GUI')
    image=bytearray(stock)
    for offset,data in patch['changes']:
        data=bytes.fromhex(data)
        image[offset:offset+len(data)]=data
    image.extend(bytes.fromhex(patch['append']))
    if digest(image)!=patch['sha256']:raise ValueError('image checksum mismatch')
    return image
def same(a,b):
    try:return a.samefile(b)
    except OSError:return False
def pids():
    return [int(x) for x in sp.run(['pidof','gui'],capture_output=True).stdout.split()]
def exe(pid):return Path('/proc')/str(pid)/'exe'
def mounted():
    return any(line.split()[1]==str(GUI) for line in Path('/proc/mounts').read_text().splitlines())
def idle():
    with urlopen('http://127.0.0.1:7125/printer/objects/query?print_stats',timeout=3) as r:
        return json.load(r)['result']['status']['print_stats']['state'] in ('standby','complete','cancelled')
def wait_ready():
    deadline=time.monotonic()+120
    note("waiting for stock GUI and Moonraker")
    while time.monotonic()<deadline and not (RUN/'stop').exists():
        ids=pids()
        if ids:
            if len(ids)!=1 or not same(exe(ids[0]),GUI):return []
            try:return ids if idle() else []
            except (OSError,ValueError,KeyError,TypeError):pass
        time.sleep(1)
    return []
def note(msg):
    print(msg,flush=True)
    (RUN/'status-service').write_text(msg)
def rollback():
    (RUN/'enabled').unlink(missing_ok=True)
    if same(GUI,IMAGE):sp.run(['umount','-l',str(GUI)],check=True)
    for pid in pids():
        if same(exe(pid),IMAGE):
            try:os.kill(pid,signal.SIGTERM)
            except ProcessLookupError:pass
def helix():
    mode=BASE/'var/lib/helixscreen-ui/screen-ui'
    return mode.exists() and mode.read_text().strip()!='snapmaker'
FAILURES=BASE/'var/lib/u1-spoolman-picker-crashes'
def crashes():
    try:return int(FAILURES.read_text())
    except (OSError,ValueError):return 0
def record_crash():
    count=crashes()+1
    FAILURES.write_text(str(count))
    note('disabled: GUI exited; stock restored (failure %d)'%count)
def supervise():
    with (RUN/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        worker=None
        def end(*args):raise SystemExit()
        signal.signal(signal.SIGTERM,end)
        try:
            if mounted() or helix():return note('inactive: other screen selected')
            stock=GUI.read_bytes()
            if not supported(*firmware(),stock):return note('disabled: unsupported firmware or GUI')
            original=wait_ready()
            if not original:
                return note('inactive: printer busy or unexpected GUI')
            if (RUN/'stop').exists():return
            for name in ['rows','request','status','enabled',*(f'view{i}' for i in range(4)),*(f'cache{i}' for i in range(4))]:
                (RUN/name).unlink(missing_ok=True)
            data=make_image(stock,json.loads((HERE/'extension.json').read_text()))
            tmp=RUN/'image.new'
            tmp.write_bytes(data)
            tmp.chmod(0o500)
            tmp.replace(IMAGE)
            worker=sp.Popen([sys.executable,'-B',str(HERE/'worker.py')])
            time.sleep(.35)
            if worker.poll()!=None:raise RuntimeError('Spoolman worker unavailable')
            if mounted() or helix() or pids()!=original or not idle() or not supported(*firmware(),GUI.read_bytes()):raise RuntimeError('display changed')
            sp.run(['mount','--bind',str(IMAGE),str(GUI)],check=True)
            if original:os.kill(original[0],signal.SIGTERM)
            note('starting')
            current=None
            deadline=time.monotonic()+70
            while not (RUN/'stop').exists():
                if worker.poll()!=None or not same(GUI,IMAGE) or firmware()!=('2.2.0',BUILD):
                    return note('disabled: dependency, firmware or mount changed')
                ids=pids()
                if current is None:
                    if len(ids)==1 and same(exe(ids[0]),IMAGE):
                        current=ids[0]
                        (RUN/'enabled').touch()
                        note('active')
                    elif time.monotonic()>deadline:return note('disabled: startup timeout')
                elif ids!=[current] or not same(exe(current),IMAGE):
                    return record_crash()
                time.sleep(.75)
            note('disabled')
        except Exception as e:
            note('inactive: '+str(e))
            raise
        finally:
            rollback()
            if worker and worker.poll()==None:
                worker.terminate()
                worker.wait(timeout=3)
def running():
    with (RUN/'lock').open('a') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return True
    return False
def stop():
    (RUN/'stop').touch()
    for _ in range(60):
        if not running():break
        time.sleep(.1)
    if running():raise RuntimeError('supervisor still busy')
    rollback()
    note('disabled')
def start():
    if running():return
    if crashes()>=2:return note('disabled: repeated GUI exits; disable then enable to reset')
    if not MODE.is_file() or json.loads(MODE.read_text()).get('PICKER_MODE')!='enabled':
        return note('disabled')
    if mounted() or helix():return note('inactive: other display')
    if not supported(*firmware(),GUI.read_bytes()):return note('disabled: unsupported firmware or GUI')
    (RUN/'stop').unlink(missing_ok=True)
    note('launching')
    with LOG.open('a') as log:
        proc=sp.Popen([sys.executable,'-B',str(HERE/'service.py'),'supervise'],
            stdin=sp.DEVNULL,stdout=log,stderr=log,start_new_session=True)
    for _ in range(50):
        if proc.poll()!=None or running():break
        time.sleep(.1)
def main(args):
    RUN.mkdir(mode=0o700,exist_ok=True)
    info=RUN.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid or info.st_mode&0o077:raise RuntimeError('unsafe runtime directory')
    if args==['supervise']:return supervise()
    if args==['status']:
        print((RUN/'status-service').read_text() if (RUN/'status-service').exists() else 'inactive')
        return
    with (RUN/'control').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if args in (['start'],['configure','enabled']):start()
        elif args in (['stop'],['configure','disabled'],['remove']):
            if args!=['stop'] and same(GUI,IMAGE) and not idle():raise RuntimeError('printer busy')
            stop()
            if args!=['stop']:FAILURES.unlink(missing_ok=True)
        else:raise ValueError(args)
if __name__=='__main__':main(sys.argv[1:])

