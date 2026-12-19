# One-stop renderer: tilted chair sprite + depth for a door on edge N/W (near) or S/E (far, leaning toward camera).
import numpy as np, math
from PIL import Image, ImageFilter
from scipy.spatial import cKDTree
from scipy import ndimage
from tilt import A, B, C, CX, CY, ZPX, to_world, to_screen
from tilt2 import load_fixed
SS = 4
DIRS = {'N': (0, -1), 'S': (0, 1), 'W': (-1, 0), 'E': (1, 0)}
FACE_ANG = {'E': 0, 'S': 90, 'W': 180, 'N': 270}
BACK_FOR_EDGE = {'N': 'S', 'W': 'E', 'S': 'N', 'E': 'W'}   # chair facing whose back points at that edge

def cloud(spr, dep):
    s, D = load_fixed(spr, dep)
    H, W = D.shape
    s2 = s.repeat(SS, 0).repeat(SS, 1); D2 = D.repeat(SS, 0).repeat(SS, 1)
    yy, xx = np.mgrid[0:H*SS, 0:W*SS]
    m = ~np.isnan(D2) & (s2[..., 3] >= 100)
    x, y, z = to_world((xx[m] + .5) / SS, (yy[m] + .5) / SS, D2[m])
    return np.c_[x, y, z], s2[m], (H, W), D

def register(P, Q, face_p, face_q):
    """Rotate Q (another facing's cloud) into P's frame: start from the facing angle, try 4 yaws, then ICP translation."""
    rng = np.random.default_rng(0)
    Ps = P[rng.choice(len(P), min(3000, len(P)), replace=False)]; tree = cKDTree(Ps)
    Qs0 = Q[rng.choice(len(Q), min(3000, len(Q)), replace=False)]
    best = None
    for deg in ((FACE_ANG[face_p] - FACE_ANG[face_q]) % 360,):
        a = math.radians(deg); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        cq = Qs0 @ R.T; t = np.r_[Ps[:, :2].mean(0) - cq[:, :2].mean(0), 0.0]
        for _ in range(15):
            d, j = tree.query(cq + t); keep = d < max(0.03, np.percentile(d, 70))
            t[:2] += (Ps[j[keep], :2] - (cq + t)[keep, :2]).mean(0)
        d, _ = tree.query(cq + t); score = np.median(d)
        if best is None or score < best[0]: best = (score, deg, R, t.copy())
    score, deg, R, t = best
    return Q @ R.T + t, score, deg

def render(views, edge, theta=25.0, gap=0.46, shift=None, fill=None, close_px=None, shadow_alpha=0.30, pivot=None):
    """views: {facing: (sprite_png, depth_png)}. Primary = facing whose back is toward `edge`.
       fill: use other facings to fill disoccluded holes (default: far edges only).
       shift: slide toward the door in tile units (from geometry); default from the sprite."""
    prim_face = BACK_FOR_EDGE[edge]
    P, colP, (H, W), Dp = cloud(*views[prim_face])
    far = edge in ('S', 'E')
    if fill is None: fill = True
    if close_px is None: close_px = 12 if far else 2
    pts = [P]; cols = [colP]; prim = [np.ones(len(P), bool)]; reg = {}
    if fill:
        for f, v in views.items():
            if f == prim_face: continue
            Q, colQ, _, _ = cloud(*v)
            Q2, score, deg = register(P, Q, prim_face, f); reg[f] = (round(float(score), 3), deg)
            if score < 0.05:                          # only trust well-aligned views
                # keep only parts the primary view could NOT see: they project inside the primary's
                # silhouette but lie clearly behind the surface the primary drew there
                qx, qy, qD = to_screen(Q2[:, 0], Q2[:, 1], Q2[:, 2])
                ix = np.clip(qx.astype(int), 0, W - 1); iy = np.clip(qy.astype(int), 0, H - 1)
                dp = Dp[iy, ix]
                hidden = ~np.isnan(dp) & (qD > dp + 4.0)
                pts.append(Q2[hidden]); cols.append(colQ[hidden]); prim.append(np.zeros(int(hidden.sum()), bool))
    X = np.vstack(pts); col = np.vstack(cols); prim = np.concatenate(prim)
    x, y, z = X[:, 0], X[:, 1], X[:, 2]
    dx_, dy_ = DIRS[edge]
    sd = x*dx_ + y*dy_
    sp = np.percentile(sd[prim & (z < 0.12)], 99) if pivot is None else pivot
    t = math.radians(theta); c, sn = math.cos(t), math.sin(t)
    sd2 = sp + (sd - sp)*c + z*sn; z2 = -(sd - sp)*sn + z*c
    auto = gap - np.percentile(sd2[prim & (z > np.percentile(z[prim], 80))], 99.5)
    sd2 += auto if shift is None else shift
    x2 = x + (sd2 - sd)*dx_; y2 = y + (sd2 - sd)*dy_
    tx, ty, tD = to_screen(x2, y2, z2)
    out = np.zeros((H*SS, W*SS, 4), np.float32); zb = np.full((H*SS, W*SS), np.inf, np.float32)
    def splat(sel, mask=None, ztest=False, r=1):
        o0 = np.nonzero(sel)[0]; o0 = o0[np.argsort(-tD[o0])]
        for ox in range(-r, r + 1):
            for oy in range(-r, r + 1):
                ix = np.floor(tx[o0]*SS).astype(int) + ox; iy = np.floor(ty[o0]*SS).astype(int) + oy
                ok = (ix >= 0) & (ix < W*SS) & (iy >= 0) & (iy < H*SS); o, ix, iy = o0[ok], ix[ok], iy[ok]
                keep = np.ones(len(o), bool)
                if mask is not None: keep &= mask[iy, ix]
                if ox or oy or ztest: keep &= ~np.isfinite(zb[iy, ix]) | (tD[o] < zb[iy, ix] - 1.5)
                o, ix, iy = o[keep], ix[keep], iy[keep]
                out[iy, ix] = col[o]; zb[iy, ix] = np.minimum(zb[iy, ix], tD[o])
    splat(prim)
    covered = np.isfinite(zb)
    closed = ndimage.binary_closing(covered, structure=np.ones((close_px*SS+1, close_px*SS+1)), border_value=0)
    holes = closed & ~covered
    if fill and (~prim).any():
        before = np.isfinite(zb)
        splat(~prim, None, ztest=True, r=3)            # fill points are sparse: splat wider
        # trim fill that only grazes the outside of the chair (keeps hidden legs, drops halos)
        added = np.isfinite(zb) & ~before
        thin = added & ~ndimage.binary_opening(added, np.ones((5, 5)))
        out[thin] = 0; zb[thin] = np.inf
    # inpaint what is still a hole inside the closed silhouette (nearest covered pixel)
    covered = np.isfinite(zb); holes = closed & ~covered
    if holes.any() and covered.any():
        _, (iy, ix) = ndimage.distance_transform_edt(~covered, return_indices=True)
        out[holes] = out[iy[holes], ix[holes]]; zb[holes] = zb[iy[holes], ix[holes]]
    # drop specks: components smaller than 3% of the largest
    lab, n = ndimage.label(np.isfinite(zb))
    if n > 1:
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        keep = np.isin(lab, 1 + np.nonzero(sizes >= 0.08 * sizes.max())[0]); out[~keep] = 0; zb[~keep] = np.inf
    # new floor shadow from the tilted chair
    fx, fy, _ = to_screen(x2[prim], y2[prim], np.zeros(prim.sum()))
    sh = np.zeros((H*SS, W*SS), np.float32)
    sh[np.clip(np.floor(fy*SS).astype(int), 0, H*SS-1), np.clip(np.floor(fx*SS).astype(int), 0, W*SS-1)] = 1
    sha = np.array(Image.fromarray((sh*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255*shadow_alpha*255
    # hard-edged downsample like the vanilla pixel art: a pixel is chair if enough of it is covered,
    # with the covered subpixels' mean colour and alpha; otherwise it's floor shadow (soft) or empty
    chair = np.isfinite(zb)
    cov = chair.reshape(H, SS, W, SS).mean((1, 3))
    cnt = np.maximum(chair.reshape(H, SS, W, SS).sum((1, 3)), 1)[..., None]
    csum = (out * chair[..., None]).reshape(H, SS, W, SS, 4).sum((1, 3)) / cnt
    shadow_a = sha.reshape(H, SS, W, SS).mean((1, 3))
    is_chair = cov >= 0.35
    img = np.zeros((H, W, 4), np.float32)
    img[is_chair] = csum[is_chair]
    img[~is_chair, 3] = shadow_a[~is_chair]
    img = img.clip(0, 255).astype(np.uint8)
    zd = zb.reshape(H, SS, W, SS).min((1, 3)); gy, gx = np.mgrid[0:H, 0:W]
    zd = np.where(np.isfinite(zd), zd, C - A*((gy + .5) - CY))
    depth = np.zeros((H, W, 2), np.uint8)
    depth[..., 0] = np.clip(np.round(zd), 0, 255); depth[..., 1] = np.where(img[..., 3] > 0, 255, 0)
    return Image.fromarray(img, 'RGBA'), Image.fromarray(depth, 'LA'), dict(pivot=float(sp), shift=float(auto if shift is None else shift), reg=reg)

# Flush placement for bulky seats: slide the untouched sprite toward the door by an exact pixel amount.
# A slide of s tiles toward edge moves the sprite by (+-64s, +-32s) px and changes depth gray by +-64s; k = 64s kept even.
SLIDE = {'N': (1, -1, 1), 'W': (-1, -1, 1), 'S': (-1, 1, -1), 'E': (1, 1, -1)}   # (dsx sign, dsy sign, dD sign)
def flush(views, edge, gap=0.46):
    face = BACK_FOR_EDGE[edge]; spr, dep = views[face]
    P, _, _, _ = cloud(spr, dep); dx, dy = DIRS[edge]
    sd = P[:, 0]*dx + P[:, 1]*dy
    s = max(0.0, gap - float(np.percentile(sd, 99.5)))
    k = int(round(s * 64 / 2)) * 2; s = k / 64.0
    sx, sy, sD = SLIDE[edge]
    im = Image.open(spr).convert('RGBA'); out = Image.new('RGBA', im.size); out.paste(im, (sx*k, sy*(k//2)))
    from tilt2 import read_depth
    Dm = read_depth(dep); H, W = Dm.shape
    dep_out = np.zeros((H, W, 2), np.uint8); shifted = np.full((H, W), np.nan)
    ys, xs = np.nonzero(~np.isnan(Dm)); ny, nx = ys + sy*(k//2), xs + sx*k
    ok = (ny >= 0) & (ny < H) & (nx >= 0) & (nx < W); shifted[ny[ok], nx[ok]] = Dm[ys[ok], xs[ok]] + sD*k
    dep_out[..., 0] = np.clip(np.nan_to_num(shifted), 0, 255); dep_out[..., 1] = np.where(np.isnan(shifted), 0, 255)
    return out, Image.fromarray(dep_out, 'LA'), dict(shift=s, k=k)
