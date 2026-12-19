# Pull every chair facing's sprite and depth tile into ~/work/chairs/<sprite>.png and DEPTH_<sprite>.png
import json, os, re, io, sys
sys.path.insert(0, os.path.expanduser('~/work'))
from pzpack import read_pack
from PIL import Image
V = os.path.expanduser('~/mnt/Zomboid/_vanilla/media')
OUT = os.path.expanduser('~/work/chairs'); os.makedirs(OUT, exist_ok=True)
tiles = json.load(open(os.path.expanduser('~/work/tiles.json')))
# tileset grid sizes
cols = {}
cur = None
for line in open(V + '/tile_definitions/newtiledefinitions.tiles.txt', encoding='utf-8', errors='replace'):
    s = line.strip()
    m = re.match(r'file = (\S+)', s)
    if m: cur = m.group(1)
    m = re.match(r'size = (\d+),(\d+)', s)
    if m and cur: cols[cur] = int(m.group(1))
# depth aliases
alias = {}
for line in open(V + '/tileDepthTextureAssignments.txt'):
    m = re.match(r'\s*(\S+) = (\S+),', line)
    if m: alias[m.group(1)] = m.group(2)
want = {}
for name, p in tiles.items():
    if 'Chair' in p.get('CustomName', '') and 'Facing' in p:
        if 'SpriteGridPos' in p: continue          # multi-tile furniture: skip
        want[name] = p
print('chair sprites wanted', len(want), 'multi-tile skipped', sum(1 for n,p in tiles.items() if 'Chair' in p.get('CustomName','') and 'SpriteGridPos' in p))
ver, pages = read_pack(V + '/texturepacks/Tiles2x.pack', None)
need_pages = {}
for pi, p in enumerate(pages):
    for e in p['entries']:
        if e['name'] in want: need_pages.setdefault(pi, []).append(e)
f = open(V + '/texturepacks/Tiles2x.pack', 'rb')
got = 0
for pi, ents in need_pages.items():
    f.seek(pages[pi]['pngoff']); atlas = Image.open(io.BytesIO(f.read(pages[pi]['pnglen']))).convert('RGBA')
    for e in ents:
        fr = Image.new('RGBA', (e['fw'], e['fh'])); fr.paste(atlas.crop((e['x'], e['y'], e['x']+e['w'], e['y']+e['h'])), (e['ox'], e['oy']))
        fr.save(f"{OUT}/{e['name']}.png"); got += 1
print('sprites extracted', got)
sheets = {}; missing = []
for name in want:
    src = alias.get(name, name)
    ts, i = src.rsplit('_', 1); i = int(i)
    path = f'{V}/depthmaps/DEPTH_{ts}.png'
    if not os.path.exists(path) or ts not in cols: missing.append((name, src)); continue
    if ts not in sheets: sheets[ts] = Image.open(path)
    c = cols[ts]; col, row = i % c, i // c
    d = sheets[ts].crop((col*128, row*256, col*128+128, row*256+256))
    d.save(f'{OUT}/DEPTH_{name}.png')
print('depth missing', len(missing), missing[:8])
json.dump({n: dict(facing=p['Facing'], group=p.get('GroupName',''), cname=p['CustomName'], alias=alias.get(n)) for n,p in want.items()}, open(OUT + '/index.json', 'w'), indent=0)
