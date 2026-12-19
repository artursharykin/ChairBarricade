import struct, io
from PIL import Image
def _s(b, txt): b.write(txt.encode() + b'\n')
def write_tiles(path, tilesets):
    """tilesets: [dict(name, cols, rows, id, tiles=[{prop: value}, ...] (row-major, len cols*rows))]"""
    b = io.BytesIO(); b.write(b'tdef'); b.write(struct.pack('<ii', 1, len(tilesets)))
    for ts in tilesets:
        _s(b, ts['name']); _s(b, ts['name'] + '.png')
        b.write(struct.pack('<iiii', ts['cols'], ts['rows'], ts['id'], len(ts['tiles'])))
        for props in ts['tiles']:
            b.write(struct.pack('<i', len(props)))
            for k, v in props.items(): _s(b, k); _s(b, v)
    open(path, 'wb').write(b.getvalue())
def read_tiles(path):
    f = open(path, 'rb'); assert f.read(4) == b'tdef'; ver, n = struct.unpack('<ii', f.read(8))
    line = lambda: f.readline()[:-1].decode()
    out = []
    for _ in range(n):
        name = line(); img = line(); cols, rows, tid, nt = struct.unpack('<iiii', f.read(16)); tiles = []
        for _ in range(nt):
            np_ = struct.unpack('<i', f.read(4))[0]; tiles.append({line(): line() for _ in range(np_)})
        out.append(dict(name=name, img=img, cols=cols, rows=rows, id=tid, tiles=tiles))
    return ver, out
def write_pack(path, page_name, sprites, page_w=1024):
    """sprites: {name: 128x256 RGBA PIL image}. Trims each to its alpha bbox, shelf-packs one page."""
    ents, x, y, shelf = [], 0, 0, 0
    trimmed = []
    for name, im in sprites.items():
        bb = im.getbbox() or (0, 0, 1, 1); trimmed.append((name, im.crop(bb), bb, im.size))
    trimmed.sort(key=lambda t: -t[1].height)
    for name, c, bb, (fw, fh) in trimmed:
        if x + c.width > page_w: x, y, shelf = 0, y + shelf + 1, 0
        ents.append((name, x, y, c, bb, fw, fh)); x += c.width + 1; shelf = max(shelf, c.height)
    H = 1
    while H < y + shelf + 1: H *= 2
    page = Image.new('RGBA', (page_w, H))
    for name, px, py, c, bb, fw, fh in ents: page.paste(c, (px, py))
    png = io.BytesIO(); page.save(png, 'PNG'); png = png.getvalue()
    b = io.BytesIO(); b.write(b'PZPK'); b.write(struct.pack('<ii', 1, 1))
    nb = page_name.encode(); b.write(struct.pack('<i', len(nb)) + nb); b.write(struct.pack('<ii', len(ents), 1))
    for name, px, py, c, bb, fw, fh in ents:
        nb = name.encode(); b.write(struct.pack('<i', len(nb)) + nb)
        b.write(struct.pack('<8i', px, py, c.width, c.height, bb[0], bb[1], fw, fh))
    b.write(struct.pack('<i', len(png))); b.write(png)
    open(path, 'wb').write(b.getvalue())
