from pathlib import Path
import struct,hashlib
from elftools.elf.elffile import ELFFile
import sys
sys.path.insert(0,"package/files")
from service import STOCK as HASH, make_image
import json
d=Path('local')
b=bytearray((d/'gui').read_bytes())
assert hashlib.sha256(b).hexdigest()==HASH
e=ELFFile(open(d/'native.elf','rb'))
code=e.get_section_by_name('.picker').data()
assert e.get_section_by_name('.bss')['sh_size']<=0x1600
for addr,name in [(0x12b448,'entry'),(0x12a344,'restore'),(0x12ab84,'on_back')]:
    target=e.get_section_by_name('.symtab').get_symbol_by_name(name)[0]['st_value']
    struct.pack_into('<I',b,addr,0x94000000|((target-addr)//4))
off=(len(b)+65535)&~65535
b.extend(bytes(off-len(b))+code)
assert struct.unpack_from('<I',b,64+56*5)[0]==4
struct.pack_into('<II6Q',b,64+56*5,1,5,off,0x2800000,0x2800000,len(code),len(code),65536)
struct.pack_into('<Q',b,64+56*3+40,0x2721000-0x647d40)
(d/'trial').write_bytes(b)
stock=(d/'gui').read_bytes()
if '--generate' in sys.argv:
    changes=[[i,b[i:i+1].hex()] for i,x in enumerate(stock) if x!=b[i]]
    delta=dict(changes=changes,append=b[len(stock):].hex(),sha256=hashlib.sha256(b).hexdigest())
    Path('package/files/extension.json').write_text(json.dumps(delta))
expected=make_image(stock,json.loads(Path('package/files/extension.json').read_text()))
if b!=expected:raise SystemExit('Compiled GUI differs from the tested image. Check compiler and linker versions.')
print(hashlib.sha256(b).hexdigest())
