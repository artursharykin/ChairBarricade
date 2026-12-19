import re, math, numpy as np
def parse_tile(txt, tileset, idx):
    i = txt.find(f'name = {tileset},'); j = txt.find(f'/* {tileset}_{idx} */', i)
    k = txt.find('/* ', j+5); blk = txt[j:k if k > 0 else None]
    boxes = []
    for b in re.findall(r'box\s*\{(.*?)\}', blk, re.S):
        g = lambda key: np.array([int(v) for v in re.search(key + r' = (-?\d+)x(-?\d+)x(-?\d+)', b).groups()], float)
        boxes.append(dict(t=g('translate'), r=g('rotate'), mn=g('min'), mx=g('max')))
    props = re.search(r'properties\s*\{(.*?)\}', blk, re.S); return boxes, props.group(1) if props else ''
def norm_yaw(bx):
    # vanilla chair boxes only use yaw (0/±90/180) and are x/z-symmetric: fold yaw into extents
    rx, ry, rz = bx['r'] / 10000.0
    yaw = ry if abs(rx) < 1 and abs(rz) < 1 else (ry + 180 if abs(abs(rx) - 180) < 1 and abs(abs(rz) - 180) < 1 else None)
    if yaw is None: return None
    q = int(round(yaw / 90.0)) % 2
    mn, mx = bx['mn'].copy(), bx['mx'].copy()
    if q: mn[[0,2]], mx[[0,2]] = mn[[2,0]].copy(), mx[[2,0]].copy()
    return dict(t=bx['t'], mn=mn, mx=mx)
def tilt_boxes(boxes, door, theta, gap=0.46, pivot=None):
    # geometry axes: X = PZ x (east), Y = up, Z = PZ y (south); 1 tile = 10000
    ax = {'N': ('Z', -1), 'S': ('Z', 1), 'W': ('X', -1), 'E': ('X', 1)}[door]
    nb = [norm_yaw(b) for b in boxes]; assert all(nb), 'non-yaw rotation present'
    k = 2 if ax[0] == 'Z' else 0; sgn = ax[1]
    corners = lambda b: np.array([[b['t'][0]+x, b['t'][1]+y, b['t'][2]+z] for x in (b['mn'][0], b['mx'][0]) for y in (b['mn'][1], b['mx'][1]) for z in (b['mn'][2], b['mx'][2])])
    legs = [b for b in nb if b['t'][1] < 100]
    if pivot is None:
        pivot = max(sgn*(b['t'][k] + (b['mx'][k] if sgn > 0 else b['mn'][k])) for b in legs) * sgn   # door-side face of back legs
    t = math.radians(theta) * sgn
    def rot(p):  # tilt top toward the door about the pivot line on the floor
        d = p[k] - pivot; q = p.copy(); q[k] = pivot + d*math.cos(t) + p[1]*math.sin(t); q[1] = -d*math.sin(t) + p[1]*math.cos(t); return q
    allc = np.vstack([np.array([rot(c) for c in corners(b)]) for b in nb])
    edge = (allc[:, k].max() if sgn > 0 else allc[:, k].min())
    shift = sgn*gap*10000 - edge
    out = []
    for b in nb:
        tt = rot(b['t']); tt[k] += shift
        # Euler: X-rotation tips toward +Z for positive angle; Z-rotation tips toward -X for positive angle (right-handed)
        r = [0, 0, 0]
        if k == 2: r[0] = int(round(math.degrees(t) * 10000))
        else: r[2] = int(round(-math.degrees(t) * 10000))
        out.append(dict(t=tt.round().astype(int), r=r, mn=b['mn'].astype(int), mx=b['mx'].astype(int)))
    return out, pivot, shift
def emit(name, xy, boxes, props):
    s = f'        /* {name} */\n        tile\n        {{\n            xy = {xy[0]}x{xy[1]},\n\n'
    for b in boxes:
        s += '            box\n            {\n'
        s += f"                translate = {b['t'][0]}x{b['t'][1]}x{b['t'][2]},\n                rotate = {b['r'][0]}x{b['r'][1]}x{b['r'][2]},\n"
        s += f"                min = {b['mn'][0]}x{b['mn'][1]}x{b['mn'][2]},\n                max = {b['mx'][0]}x{b['mx'][1]}x{b['mx'][2]},\n            }}\n\n"
    s += '            properties\n            {' + props + '}\n        }\n'
    return s

def shift_boxes(boxes, door, s_units):
    """Flush placement: move boxes toward the door by s_units (1 tile = 10000), rotations untouched."""
    k = 2 if door in ('N', 'S') else 0; sgn = 1 if door in ('S', 'E') else -1
    out = []
    for b in boxes:
        t = b['t'].copy(); t[k] += sgn * s_units
        out.append(dict(t=t.round().astype(int), r=[int(v) for v in b['r']], mn=b['mn'].astype(int), mx=b['mx'].astype(int)))
    return out
