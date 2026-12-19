import numpy as np, math
from PIL import Image, ImageFilter
from tilt import A, B, C, CX, CY, ZPX, to_world, to_screen
from tilt2 import load_fixed, DIRS
SS = 4
REG = {}
FACE_ANG = {'E': 0, 'S': 90, 'W': 180, 'N': 270}   # facing vector angle in (x east, y south)

def cloud(spr, dep):
    s, D = load_fixed(spr, dep)
    H, W = D.shape
    s2 = s.repeat(SS,0).repeat(SS,1); D2 = D.repeat(SS,0).repeat(SS,1)
    yy, xx = np.mgrid[0:H*SS, 0:W*SS]
    m = ~np.isnan(D2) & (s2[...,3] >= 100)
    x, y, z = to_world((xx[m]+.5)/SS, (yy[m]+.5)/SS, D2[m])
    return x, y, z, s2[m], (H, W)

def fused(views, primary):
    """views: {facing: (spr, dep)}. Returns points in primary's frame + flag primary."""
    px, py, pz, pc, HW = cloud(*views[primary])
    band = (pz > 0.38) & (pz < 0.5); pcx, pcy = px[band].mean(), py[band].mean()
    X=[px]; Y=[py]; Z=[pz]; Cc=[pc]; P=[np.ones(len(px), bool)]
    for f, (spr, dep) in views.items():
        if f == primary: continue
        x, y, z, c, _ = cloud(spr, dep)
        b = (z > 0.38) & (z < 0.5); x = x - x[b].mean(); y = y - y[b].mean()
        rng = np.random.default_rng(0)
        pi = rng.choice(len(px), 1500, replace=False); oi = rng.choice(len(x), 1500, replace=False)
        P0 = np.c_[px[pi]-pcx, py[pi]-pcy, pz[pi]]
        best = None
        for deg in (0, 90, 180, 270):
            a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
            Q = np.c_[x[oi]*ca - y[oi]*sa, x[oi]*sa + y[oi]*ca, z[oi]]
            dd = np.sqrt(((P0[:,None,:]-Q[None,:,:])**2).sum(-1))
            score = dd.min(1).mean() + dd.min(0).mean()
            if best is None or score < best[0]: best = (score, deg)
        REG[f] = best
        a = math.radians(best[1]); ca, sa = math.cos(a), math.sin(a)
        X.append(x*ca - y*sa + pcx); Y.append(x*sa + y*ca + pcy); Z.append(z); Cc.append(c); P.append(np.zeros(len(x), bool))
    return np.concatenate(X), np.concatenate(Y), np.concatenate(Z), np.concatenate(Cc), np.concatenate(P), HW

def render_tilt(views, primary, door, theta_deg, gap=0.46, shadow_alpha=0.30, fill_penalty=0.04, close_px=12, shift_sd=None):
    x, y, z, col, prim, (H, W) = fused(views, primary)
    dx_, dy_ = DIRS[door]
    sd = x*dx_ + y*dy_
    sp = np.percentile(sd[prim & (z < 0.12)], 99)
    t = math.radians(theta_deg); c, sn = math.cos(t), math.sin(t)
    sd2 = sp + (sd - sp)*c + z*sn; z2 = -(sd - sp)*sn + z*c
    sd2 += (gap - np.percentile(sd2[prim & (z > 0.7)], 99.5)) if shift_sd is None else shift_sd
    x2 = x + (sd2 - sd)*dx_; y2 = y + (sd2 - sd)*dy_
    tx, ty, tD = to_screen(x2, y2, z2)
    out = np.zeros((H*SS, W*SS, 4), np.float32); zb = np.full((H*SS, W*SS), np.inf, np.float32)
    def splat(sel, only_empty_mask=None):
        order = np.nonzero(sel)[0]; order = order[np.argsort(-tD[order])]
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                ix = np.floor(tx[order]*SS).astype(int) + ox; iy = np.floor(ty[order]*SS).astype(int) + oy
                ok = (ix >= 0) & (ix < W*SS) & (iy >= 0) & (iy < H*SS); o = order[ok]; ix = ix[ok]; iy = iy[ok]
                keep = np.ones(len(o), bool)
                if only_empty_mask is not None: keep &= only_empty_mask[iy, ix]
                if ox or oy: keep &= ~np.isfinite(zb[iy, ix]) | (tD[o] < zb[iy, ix] - 1.5)
                o, ix, iy = o[keep], ix[keep], iy[keep]
                out[iy, ix] = col[o]; zb[iy, ix] = np.minimum(zb[iy, ix], tD[o])
    splat(prim)
    pmask = Image.fromarray((np.isfinite(zb)*255).astype(np.uint8))
    closed = np.array(pmask.filter(ImageFilter.MaxFilter(close_px*SS+1)).filter(ImageFilter.MinFilter(close_px*SS+1))) > 0
    holes = closed & ~np.isfinite(zb)
    zb_fill_start = zb.copy()
    splat(~prim, only_empty_mask=holes)
    from scipy import ndimage
    lab, n = ndimage.label(np.isfinite(zb))
    if n > 1:
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n+1)); keep = np.isin(lab, 1 + np.nonzero(sizes >= 0.02*sizes.max())[0])
        out[~keep] = 0; zb[~keep] = np.inf
    fx, fy, _ = to_screen(x2[prim], y2[prim], np.zeros(prim.sum()))
    sh = np.zeros((H*SS, W*SS), np.float32)
    sh[np.clip(np.floor(fy*SS).astype(int),0,H*SS-1), np.clip(np.floor(fx*SS).astype(int),0,W*SS-1)] = 1
    sha = np.array(Image.fromarray((sh*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255*shadow_alpha*255
    under = out[...,3] == 0; out[under,3] = sha[under]; out[under,:3] = 0
    pm = out.copy(); pm[...,:3] *= pm[...,3:4]/255.0
    pm = pm.reshape(H,SS,W,SS,4).mean((1,3)); a = pm[...,3:4]
    img = np.concatenate([np.where(a>0, pm[...,:3]*255/np.maximum(a,1e-6), 0), a], -1).clip(0,255).astype(np.uint8)
    zd = zb.reshape(H,SS,W,SS).min((1,3)); gy, gx = np.mgrid[0:H,0:W]
    zd = np.where(np.isfinite(zd), zd, C - A*((gy+.5) - CY))
    didx = np.where(img[...,3] > 0, np.clip(256 - np.round(zd), 1, 255), 0).astype(np.uint8)
    return Image.fromarray(img, 'RGBA'), didx, dict(pivot=float(sp), theta=theta_deg)
