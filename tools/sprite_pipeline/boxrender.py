# Ground-truth check: render a chair's vanilla tileGeometry boxes (tilted) with flat shading.
import numpy as np, math
from PIL import Image
from tilt import to_screen
from geom import parse_tile, norm_yaw
SS = 4
def render_boxes(boxes, edge=None, theta=25.0, pivot=None, shift=0.0, H=256, W=128):
    nb = [norm_yaw(b) for b in boxes]
    pts, shade = [], []
    for b in nb:
        if b is None: continue
        mn, mx, t = b['mn']/1e4, b['mx']/1e4, b['t']/1e4
        for axis in range(3):
            for side, val in ((0, mn[axis]), (1, mx[axis])):
                o = [i for i in range(3) if i != axis]
                u = np.linspace(mn[o[0]], mx[o[0]], 40); v = np.linspace(mn[o[1]], mx[o[1]], 40)
                U, Vv = np.meshgrid(u, v); P = np.zeros(U.shape + (3,)); P[..., axis] = val; P[..., o[0]] = U; P[..., o[1]] = Vv
                P = P.reshape(-1, 3) + t
                pts.append(P); shade.append(np.full(len(P), [0.75, 1.0, 0.55][axis] * (0.85 if side == 0 else 1.0)))
    P = np.vstack(pts); sh = np.concatenate(shade)
    x, y, z = P[:, 0], P[:, 2], P[:, 1]          # geometry X=x, Z=PZ y, Y=height
    if edge:
        d = {'N': (0, -1), 'S': (0, 1), 'W': (-1, 0), 'E': (1, 0)}[edge]
        sd = x*d[0] + y*d[1]; tt = math.radians(theta)
        sd2 = pivot + (sd - pivot)*math.cos(tt) + z*math.sin(tt); z = -(sd - pivot)*math.sin(tt) + z*math.cos(tt)
        sd2 += shift; x = x + (sd2 - sd)*d[0]; y = y + (sd2 - sd)*d[1]
    tx, ty, tD = to_screen(x, y, z)
    img = np.zeros((H*SS, W*SS)); zb = np.full((H*SS, W*SS), np.inf)
    ix = (tx*SS).astype(int); iy = (ty*SS).astype(int); ok = (ix >= 0) & (ix < W*SS) & (iy >= 0) & (iy < H*SS)
    for k in np.argsort(-tD)[ok[np.argsort(-tD)]]:
        pass
    o = np.argsort(-tD); o = o[ok[o]]
    img[iy[o], ix[o]] = sh[o]
    im = Image.fromarray((img*200).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    a = Image.fromarray(((img > 0)*255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return Image.merge('RGBA', (im, im, im, a))
