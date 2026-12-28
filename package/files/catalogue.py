"""Inventory projection for the U1's 340 x 264 material panel."""
import re
import struct
import zlib

CARD = struct.Struct('<12I16s12s12s12s8s')
PAGE = struct.Struct('<4I24s12s')
HEADER = struct.Struct('<4I32s32s32s')
LOW_GRAMS = 100

def field(value, limit):
    return re.sub(r'[^ -~]', '', str(value)).strip()[:limit].encode('ascii')

def material(roll):
    return (roll['filament'].get('material') or 'Other').strip().upper() or 'OTHER'

def palette(f):
    codes = (f.get('multi_color_hexes') or f.get('color_hex') or '').split(',')
    colors = [int(c,16) for item in codes if re.fullmatch('[a-fA-F0-9]{6}',c:=item.strip().lstrip('#'))]
    if len(colors)>8:
        colors = [colors[round(i*(len(colors)-1)/7)] for i in range(8)]
    return colors or [0x888888]

def card(roll, tool, tools, hints):
    f = roll['filament']
    ident = roll['id']
    vendor = (f.get('vendor') or {}).get('name') or 'Generic'
    grams = roll.get('remaining_weight')
    full = roll.get('initial_weight') or f.get('weight')
    percent = 0 if grams is None or not full else min(100,max(1,round(100*grams/full)))
    flags = (1 if tools[tool]==ident else 2 if ident in tools else 0)
    if grams is not None and grams<=LOW_GRAMS:
        flags |= 4
    mat = material(roll)
    name = f.get('name') or mat
    profile = next((p for p in ['SnapSpeed','Matte','Basic','Silk','Plus','Pro','HF','CF','Wood','Marble','Glow'] if re.search(r'\b'+p+r'\b',name,re.I)), '')
    title = (mat+' '+profile).strip()
    if not profile and name.upper()!=mat:
        title = name if name.upper().startswith(mat) else mat+' '+name
    colors = palette(f)
    weight = '?' if grams is None else f'{grams:.0f}g'
    badge = f'T{tools.index(ident)+1}' if ident in tools else hints.get(ident,'')
    return CARD.pack(ident,flags,percent,len(colors),*(colors+[0]*(8-len(colors))),
                     field(title if len(title)<=11 else profile or mat,11),field(vendor,11),f'#{ident}'.encode(),
                     field(weight,10),field(badge,6))

def project(rolls,tool,tools,hints,offline=False,diagnostic='Ready'):
    ordered = sorted(rolls,key=lambda r:(0 if r['id']==tools[tool] else 2 if r['id'] in tools else 1,r['id']))
    groups = {'All':ordered}
    for key in sorted({material(r) for r in ordered},key=lambda k:(k!='PLA',k)):
        groups[key]=[]
    for r in ordered:
        groups[material(r)].append(r)
    cards = {r['id']:card(r,tool,tools,hints) for r in ordered}
    pages = bytearray()
    start = 0
    for i,(name,group) in enumerate(groups.items()):
        count = max(1,(len(group)+3)//4)
        after = start+count if i+1<len(groups) else 0
        for n in range(count):
            batch = group[4*n:4*n+4]
            pages += PAGE.pack(start+n-1 if n else start, start+min(n+1,count-1),after,
                               len(batch),field(f"{'All materials' if name=='All' else name[:10]}  ({len(group)})",23),field(f'{n+1} / {count}',11))
            pages += b''.join(cards[r['id']] for r in batch).ljust(4*CARD.size,b'\0')
        start += count
    meta = HEADER.pack(0,offline,start,len(rolls),field(diagnostic,31),
                       field(f'Rolls: {len(rolls)}    Materials: {len(groups)-1}',31),
                       field('Tool %d | %s'%(tool+1,'#'+str(tools[tool]) if tools[tool] else 'No assignment'),31))
    return struct.pack('<I',zlib.crc32(meta+pages))+meta[4:]+pages
