import numpy as np, math
from PIL import Image, ImageFilter
from tilt import A, B, C, CX, CY, ZPX, to_world, to_screen
SS = 4

def read_depth(path):
    im = Image.open(path).convert('RGBA'); a = np.array(im).astype(np.float32)
    return np.where(a[..., 3] > 0, a[..., 0], np.nan)
DIRS = {'N': (0,-1), 'S': (0,1), 'W': (-1,0), 'E': (1,0)}

def load_fixed(spr, dep):
    s = np.array(Image.open(spr).convert('RGBA')).astype(np.float32)
    D = read_depth(dep)
    H, W = D.shape; yy, xx = np.mgrid[0:H, 0:W]
    # repair: opaque pixels whose reconstruction lands off the chair footprint -> extrapolate down the post above
    x, y, z = to_world(xx+0.5, yy+0.5, D)
    bad = (s[...,3] >= 100) & (~np.isnan(D)) & ((np.abs(x) > 0.34) | (np.abs(y) > 0.34))
    for r in range(1, H):
        for c in np.nonzero(bad[r])[0]:
            if not np.isnan(D[r-1, c]) and not bad[r-1, c]: D[r, c] = D[r-1, c] + B; bad[r, c] = False
    D[bad] = np.nan
    # silhouette edges: vanilla depth maps are ~1px off the art, so edge pixels can carry floor depth.
    # An opaque edge pixel whose height disagrees with its neighbours' median takes the median depth.
    from scipy import ndimage as _nd
    op_all = (s[..., 3] >= 100) & ~np.isnan(D)
    edge = op_all & ~_nd.binary_erosion(op_all, np.ones((3, 3)))
    for _ in range(2):
        zz = to_world(xx + 0.5, yy + 0.5, D)[2]
        Dn = np.where(op_all, D, np.nan)
        med = _nd.generic_filter(Dn, np.nanmedian, size=3, mode='constant', cval=np.nan)
        zm = to_world(xx + 0.5, yy + 0.5, med)[2]
        fix = edge & ~np.isnan(med) & (np.abs(zz - zm) > 0.06)
        D[fix] = med[fix]
    # leg bottoms: inside a narrow opaque run (a leg), depth must keep following the vertical post,
    # not drop to floor depth near the ground (that leaves "hooks" when the chair tips)
    op = s[..., 3] >= 160
    x, y, z = to_world(xx + 0.5, yy + 0.5, D)
    for r in range(1, H):
        row = op[r]
        if not row.any(): continue
        # run widths along this row
        edges = np.diff(np.r_[0, row.astype(int), 0]); starts = np.nonzero(edges == 1)[0]; ends = np.nonzero(edges == -1)[0]
        for a, b in zip(starts, ends):
            for c in range(a, b):
                if op[r-1, c] and not np.isnan(D[r-1, c]) and not np.isnan(D[r, c]) and 0.03 <= z[r-1, c] < 0.35 and z[r, c] < 0.06 and z[r, c] < z[r-1, c] - 0.02:
                    D[r, c] = D[r-1, c] + B
                    z[r, c] = to_world(c + 0.5, r + 0.5, D[r, c])[2]
    return s, D

def tilt(spr, dep, door, theta_deg, gap=0.46, shadow_alpha=0.30):
    s, D = load_fixed(spr, dep)
    H, W = D.shape; dx_, dy_ = DIRS[door]
    s2 = s.repeat(SS,0).repeat(SS,1); D2 = D.repeat(SS,0).repeat(SS,1)
    yy, xx = np.mgrid[0:H*SS, 0:W*SS]
    m = ~np.isnan(D2) & (s2[...,3] >= 100)          # drop the baked floor shadow (alpha ~25-51)
    sx = (xx[m]+0.5)/SS; sy = (yy[m]+0.5)/SS; col = s2[m]
    x, y, z = to_world(sx, sy, D2[m])
    sd = x*dx_ + y*dy_                                   # coordinate toward the door
    lat = x*dy_ - y*dx_ if dx_ == 0 else y              # lateral coordinate (unchanged)
    sp = np.percentile(sd[z < 0.12], 99)                 # pivot: door-side face of back legs
    t = math.radians(theta_deg); c, sn = math.cos(t), math.sin(t)
    sd2 = sp + (sd - sp)*c + z*sn; z2 = -(sd - sp)*sn + z*c
    sd2 += gap - np.percentile(sd2[z > 0.7], 99.5)       # slide so the backrest top touches the door
    x2 = x + (sd2 - sd)*dx_; y2 = y + (sd2 - sd)*dy_
    tx, ty, tD = to_screen(x2, y2, z2)
    out = np.zeros((H*SS, W*SS, 4), np.float32); zb = np.full((H*SS, W*SS), np.inf, np.float32)
    order = np.argsort(-tD)                              # far first, near last (near wins)
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            ix = np.floor(tx*SS).astype(int) + ox; iy = np.floor(ty*SS).astype(int) + oy
            ok = (ix >= 0) & (ix < W*SS) & (iy >= 0) & (iy < H*SS); o = order[ok[order]]
            # center sample always written; neighbours only fill empty subpixels
            if ox or oy: o = o[~np.isfinite(zb[iy[o], ix[o]]) | (tD[o] < zb[iy[o], ix[o]] - 1.5)]
            out[iy[o], ix[o]] = col[o]; zb[iy[o], ix[o]] = np.minimum(zb[iy[o], ix[o]], tD[o])
    # new shadow: vertical projection of the tilted chair onto the floor, blurred
    fx, fy, _ = to_screen(x2, y2, np.zeros_like(z2))
    sh = np.zeros((H*SS, W*SS), np.float32)
    ix = np.clip(np.floor(fx*SS).astype(int), 0, W*SS-1); iy = np.clip(np.floor(fy*SS).astype(int), 0, H*SS-1)
    sh[iy, ix] = 1.0
    shi = Image.fromarray((sh*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6))
    sha = np.array(shi).astype(np.float32)/255.0 * shadow_alpha * 255
    under = out[...,3] == 0
    out[under, 3] = sha[under]; out[under, :3] = 0
    pm = out.copy(); pm[...,:3] *= pm[...,3:4]/255.0
    pm = pm.reshape(H,SS,W,SS,4).mean((1,3)); a = pm[...,3:4]
    rgb = np.where(a > 0, pm[...,:3]*255.0/np.maximum(a,1e-6), 0)
    img = np.concatenate([rgb, a], -1).clip(0,255).astype(np.uint8)
    # depth: chair depth where chair is, floor depth under shadow
    zd = zb.reshape(H,SS,W,SS).min((1,3))
    gy, gx = np.mgrid[0:H, 0:W]; floorD = C - A*((gy+0.5) - CY)
    zd = np.where(np.isfinite(zd), zd, floorD)
    didx = np.where(img[...,3] > 0, np.clip(256 - np.round(zd), 1, 255), 0).astype(np.uint8)
    info = dict(pivot=float(sp), shift=float(np.median(sd2 - sd) ))
    return Image.fromarray(img, 'RGBA'), didx, info
