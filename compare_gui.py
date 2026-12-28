"""Read-only comparison of stock U1 GUI builds. No device writes or patch generation."""
from pathlib import Path
import argparse,hashlib,struct,sys
sys.path.insert(0,'package/files')
from service import STOCK,BUILD
from elftools.elf.elffile import ELFFile

def section(path):
    with path.open('rb') as binary:
        elf=ELFFile(binary)
        if elf['e_machine']!='EM_AARCH64' or not elf.little_endian:
            raise ValueError('Expected little-endian AArch64 ELF')
        code=elf.get_section_by_name('.text')
        return code['sh_addr'],code.data()

def mask(w):
    if w&0x7c000000==0x14000000:return 0xfc000000
    if w&0x9f000000==0x90000000:return 0x9f00001f
    if w&0xff000000==0x91000000:return 0xffc003ff
    if w&0xff000010==0x54000000:return 0xff00001f
    return 0xffffffff

def locations(code,window):
    words=[i[0] for i in struct.iter_unpack('<I',window)]
    tests=[(4*i,w,mask(w)) for i,w in enumerate(words)]
    anchor=max(range(len(tests)),key=lambda i:tests[i][2].bit_count())
    delta,word,_=tests[anchor]
    needle=struct.pack('<I',word)
    pos=code.find(needle)
    while pos>=0:
        start=pos-delta
        if start>=0 and start%4==0 and start+len(window)<=len(code):
            if all((struct.unpack_from('<I',code,start+j)[0]^w)&m==0 for j,w,m in tests):
                yield start+32
        pos=code.find(needle,pos+1)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--reference',type=Path,default=Path('local/gui'))
    args=parser.parse_args()
    if hashlib.sha256(args.reference.read_bytes()).hexdigest()!=STOCK:
        sys.exit('Reference must be the verified stock GUI')
    origin,ref=section(args.reference)
    base,code=section(args.candidate)
    for symbol,address in [('brand layout',0x12b448),('list cleanup',0x12a344),('editor back',0x12ab84),('colour read',0x16d1d0),('editor close',0x12b890),('timer create',0x4d5d0),('timer delete',0x4d710)]:
        offset=address-origin
        matches=list(locations(code,ref[offset-32:offset+36]))
        print(symbol,hex(base+matches[0]) if len(matches)==1 else f'{len(matches)} matches, unresolved')
    if hashlib.sha256(args.candidate.read_bytes()).hexdigest()!=STOCK:
        sys.exit('UNSUPPORTED: candidates are for manual review only')
    print('Exact stock GUI. Runtime also requires firmware',BUILD)
