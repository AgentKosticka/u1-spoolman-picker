import sys,unittest,struct
sys.path.insert(0,'package/files')
from catalogue import CARD,PAGE,HEADER,project,palette
def roll(i):
    return dict(id=i,initial_weight=1000,remaining_weight=i*10,
                filament=dict(material='PLA' if i%2 else 'PETG',name='Basic',vendor=dict(name='Example')))
class Inventory(unittest.TestCase):
    def test_inventory(self):
        buf=project(list(map(roll,range(1,151))),1,[1,80,2,None],{})
        self.assertEqual((HEADER.size,PAGE.size,CARD.size),(112,52,108))
        self.assertEqual([x.rstrip(bytes(1)) for x in CARD.unpack_from(buf,164)[13:16]], [b'Example',b'#80',b'800g'])
        pages=HEADER.unpack_from(buf)[2]
        ids=[]
        for n in range(38):
            pos=112+n*484
            prev,nxt,flt,count,*_=PAGE.unpack_from(buf,pos)
            self.assertEqual(flt,38)
            self.assertEqual(prev,max(0,n-1))
            self.assertEqual(nxt,min(37,n+1))
            for i in range(count):
                ids.append(CARD.unpack_from(buf,pos+52+108*i)[0])
        self.assertEqual(ids,[80]+[i for i in range(3,151) if i!=80]+[1,2])
        self.assertEqual(len(buf),112+484*pages)
        self.assertEqual(PAGE.unpack_from(buf,112+484*38)[4].rstrip(b'\0'),b'PLA  (75)')
        self.assertEqual(PAGE.unpack_from(buf,112+484*57)[4].rstrip(b'\0'),b'PETG  (75)')
        self.assertEqual(CARD.unpack_from(buf,164)[1],1)
        self.assertEqual(CARD.unpack_from(buf,272)[1],4)
    def test_cached(self):
        self.assertEqual(HEADER.unpack_from(project([],0,[None]*4,{},True))[1:4],(1,1,0))
    def test_colors(self):
        self.assertEqual(palette(dict(multi_color_hexes='112233,FF0000')),[0x112233,0xff0000])
        self.assertEqual(len(palette(dict(multi_color_hexes=','.join(['FF0011']*10)))),8)
if __name__=='__main__':unittest.main()
