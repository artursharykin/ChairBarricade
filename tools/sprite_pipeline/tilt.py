import numpy as np, math, sys
from PIL import Image, ImageDraw
A, B, C = 2.0, 0.6, 187.0          # depth: D = C - A*U - B*Zp   (U=(x+y)*32 px, Zp = height px)
CX, CY = 64, 224                    # tile center in 128x256 frame
ZPX = 80.0                          # px per tile of height (calibrated)
SS = 4                              # supersampling

def load(spr, dep):
    s = np.array(Image.open(spr).convert('RGBA')).astype(np.float32)
    d = np.array(Image.open(dep)).astype(np.float32)
    D = np.where(d > 0, 256 - d, np.nan)
    return s, D

def to_world(sx, sy, D):
    U = (C - D + B*(sy - CY)) / (A + B)
    Zp = U - (sy - CY)
    V = sx - CX
    xpy = U / 32.0; xmy = V / 64.0
    return (xpy + xmy)/2, (xpy - xmy)/2, Zp / ZPX     # x, y (tile units, +y = south), z (tile units)

def to_screen(x, y, z):
    U = (x + y) * 32.0; Zp = z * ZPX
    return CX + (x - y) * 64.0, CY + U - Zp, C - A*U - B*Zp

def tilt(spr, dep, axis, theta_deg, pivot, shift):
    """axis 'x': rotate in (y,z) about line y=pivot,z=0, positive theta tips top toward -y.
       axis 'y': rotate in (x,z) about x=pivot, positive theta tips top toward -x.
       shift: (dx,dy) applied after rotation."""
    s, D = load(spr, dep)
    H, W = D.shape
    # supersample source
    s2 = s.repeat(SS, 0).repeat(SS, 1); D2 = D.repeat(SS, 0).repeat(SS, 1)
    yy, xx = np.mgrid[0:H*SS, 0:W*SS]
    sx = (xx + 0.5) / SS; sy = (yy + 0.5) / SS
    m = ~np.isnan(D2) & (s2[..., 3] > 0)
    sx, sy, Dm, col = sx[m], sy[m], D2[m], s2[m]
    x, y, z = to_world(sx, sy, Dm)
    shadow = (col[:, 3] < 200) & (z < 0.04)          # floor shadow stays on the floor
    t = math.radians(theta_deg); c, sn = math.cos(t), math.sin(t)
    if axis == 'x':
        dy = y - pivot; y2 = pivot + dy*c - z*sn; z2 = dy*sn + z*c; x2 = x.copy()
    else:
        dx = x - pivot; x2 = pivot + dx*c - z*sn; z2 = dx*sn + z*c; y2 = y.copy()
    x2[shadow], y2[shadow], z2[shadow] = x[shadow], y[shadow], z[shadow]
    x2 += shift[0]; y2 += shift[1]
    if shift != (0, 0):
        x2[shadow] = x[shadow] + shift[0]; y2[shadow] = y[shadow] + shift[1]
    tx, ty, tD = to_screen(x2, y2, z2)
    # z-buffered splat at SS resolution (each sample covers ~1.6 subpixels: splat 2x2 to close gaps)
    out = np.zeros((H*SS, W*SS, 4), np.float32); zb = np.full((H*SS, W*SS), np.inf, np.float32)
    order = np.argsort(-tD)                      # far first, near overwrite
    for ox in (0, 1):
        for oy in (0, 1):
            ix = np.floor(tx*SS + ox - 0.5).astype(int); iy = np.floor(ty*SS + oy - 0.5).astype(int)
            ok = (ix >= 0) & (ix < W*SS) & (iy >= 0) & (iy < H*SS)
            for k in order[ok[order]]:
                pass
    # vectorized painter's algorithm: write far->near so near wins
    for ox in (0, 1):
        for oy in (0, 1):
            ix = np.floor(tx*SS + ox - 0.5).astype(int); iy = np.floor(ty*SS + oy - 0.5).astype(int)
            ok = (ix >= 0) & (ix < W*SS) & (iy >= 0) & (iy < H*SS)
            o = order[ok[order]]
            # non-shadow samples beat shadow samples at equal pixels
            o = np.concatenate([o[shadow[o]], o[~shadow[o]]])
            better = tD[o] < zb[iy[o], ix[o]]
            o = o[better | shadow[o]]
            out[iy[o], ix[o]] = col[o]; zb[iy[o], ix[o]] = np.minimum(zb[iy[o], ix[o]], tD[o])
    # downsample: premultiplied average for color, min for depth
    pm = out.copy(); pm[..., :3] *= pm[..., 3:4] / 255.0
    pm = pm.reshape(H, SS, W, SS, 4).mean((1, 3))
    a = pm[..., 3:4]; rgb = np.where(a > 0, pm[..., :3] * 255.0 / np.maximum(a, 1e-6), 0)
    img = np.concatenate([rgb, a], -1).clip(0, 255).astype(np.uint8)
    zd = zb.reshape(H, SS, W, SS).min((1, 3))
    zd = np.where(np.isfinite(zd) & (img[..., 3] > 0), zd, np.nan)
    didx = np.where(np.isnan(zd), 0, np.clip(256 - np.round(zd), 1, 255)).astype(np.uint8)
    return Image.fromarray(img, 'RGBA'), didx, (x, y, z, shadow)
