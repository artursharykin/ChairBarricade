# Assemble mod assets from out/: texture pack (multi-page), .tiles, depth sheets, tileGeometry.txt, CB_ChairData.lua
import os, sys, io, re, json, struct, math
sys.path.insert(0, os.path.expanduser('~/work'))
from PIL import Image
from pzwrite import write_tiles
W = os.path.expanduser('~/work'); O = W + '/out/'
M = os.path.expanduser('~/mnt/Zomboid/Workshop/ChairBarricade/Contents/mods/ChairBarricade/42/media')
groups = json.load(open(O + 'groups_merged.json')); res = json.load(open(O + 'results.json'))
tiles_json = json.load(open(W + '/tiles.json'))
PER, COLS = 64, 8; EDGES = ['N', 'W', 'S', 'E']; FACING = {'N': 'S', 'W': 'E', 'S': 'N', 'E': 'W'}
n_tiles = len(groups) * 4; n_sets = math.ceil(n_tiles / PER)
def name_of(t): return f'chairbarricade_tilted_{t // PER + 1:02d}', t % PER
# --- pack: shelf-pack trimmed sprites into 1024x1024 pages
sprites = []
for t in range(n_tiles):
    im = Image.open(O + f'spr_{t}.png').convert('RGBA'); bb = im.getbbox()
    ts, i = name_of(t); sprites.append((f'{ts}_{i}', im.crop(bb), bb, im.size))
sprites.sort(key=lambda s: -s[1].height)
pages = []; cur = []; x = y = shelf = 0
for s in sprites:
    w, h = s[1].size
    if x + w > 1024: x, y, shelf = 0, y + shelf + 1, 0
    if y + h > 1024: pages.append(cur); cur = []; x = y = shelf = 0
    cur.append((s, x, y)); x += w + 1; shelf = max(shelf, h)
pages.append(cur)
b = io.BytesIO(); b.write(b'PZPK'); b.write(struct.pack('<ii', 1, len(pages)))
for pi, pg in enumerate(pages):
    nm = f'ChairBarricade{pi}'.encode(); b.write(struct.pack('<i', len(nm)) + nm); b.write(struct.pack('<ii', len(pg), 1))
    atlas = Image.new('RGBA', (1024, 1024))
    for (name, crop, bb, (fw, fh)), px, py in pg:
        atlas.paste(crop, (px, py)); nb = name.encode(); b.write(struct.pack('<i', len(nb)) + nb)
        b.write(struct.pack('<8i', px, py, crop.width, crop.height, bb[0], bb[1], fw, fh))
    png = io.BytesIO(); atlas.save(png, 'PNG'); png = png.getvalue(); b.write(struct.pack('<i', len(png))); b.write(png)
open(M + '/texturepacks/ChairBarricade.pack', 'wb').write(b.getvalue())
# --- tiles + depth sheets
tilesets = []
for k in range(n_sets):
    ts = f'chairbarricade_tilted_{k+1:02d}'; rows = PER // COLS
    props = []; sheet = Image.new('LA', (COLS*128, rows*256))
    for i in range(PER):
        t = k*PER + i
        if t >= n_tiles: props.append({}); continue
        r = res[str(t)]; src = tiles_json.get(r['src'], {})
        p = {kk: src[kk] for kk in ('Material', 'Material2', 'Material3', 'MaterialType') if kk in src}
        p.update(CustomName='Chair', GroupName='Wedged', Facing=FACING[r['edge']], BlocksPlacement='', solidtrans='')
        props.append(p)
        sheet.paste(Image.open(O + f'dep_{t}.png').convert('LA'), ((i % COLS)*128, (i // COLS)*256))
    tilesets.append(dict(name=ts, cols=COLS, rows=rows, id=k+1, tiles=props))
    sheet.save(f'{M}/depthmaps/DEPTH_{ts}.png')
write_tiles(M + '/ChairBarricade.tiles', tilesets)
# --- tileGeometry
blocks = {}
for t in range(n_tiles):
    p = O + f'geo_{t}.txt'
    if not os.path.exists(p): continue
    ts, i = name_of(t); body = open(p).read()
    body = re.sub(r'/\* chairbarricade_tilted_01_\d+ \*/', f'/* {ts}_{i} */', body, count=1)
    body = re.sub(r'xy = \d+x\d+,', f'xy = {i % COLS}x{i // COLS},', body, count=1)
    blocks.setdefault(ts, []).append(body)
out = 'tileGeometry\n{\n    VERSION = 2,\n'
for ts, bl in blocks.items(): out += f'\n    tileset\n    {{\n        name = {ts},\n\n' + '\n'.join(bl) + '    }\n'
open(M + '/tileGeometry.txt', 'w').write(out + '}\n')
# --- chair data for Lua
L = ['ChairBarricade = ChairBarricade or {}', 'local CB = ChairBarricade', 'CB.GROUPS = {']
for gi, g in enumerate(groups):
    f = ', '.join(f'{d} = "{g["faces"][d]}"' for d in 'NESW' if d in g['faces'])
    tl = ', '.join(f'{e} = "{"%s_%d" % name_of(gi*4+ei)}"' for ei, e in enumerate(EDGES))
    L.append(f'    {{ name = "{g["name"]}", face = {{ {f} }}, tilt = {{ {tl} }} }},')
L += ['}', 'CB.CHAIRS = {}', 'for i, g in ipairs(CB.GROUPS) do', '    for _, s in pairs(g.face) do CB.CHAIRS[s] = i end', 'end', '']
open(M + '/lua/shared/ChairBarricade/CB_ChairData.lua', 'w').write('\n'.join(L))
print(f'{n_tiles} tiles in {n_sets} tilesets, {len(pages)} pack pages, {sum(len(v) for v in blocks.values())} geometry entries')
