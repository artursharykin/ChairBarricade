# Render every chair group x 4 door edges: tilted sprite, depth (LA), tilted tileGeometry boxes.
import os, sys, json, math, time, traceback
sys.path.insert(0, os.path.expanduser('~/work'))
import numpy as np
from PIL import Image
from chairtilt import render, flush, cloud, BACK_FOR_EDGE, DIRS
from geom import parse_tile, tilt_boxes, shift_boxes, emit
W = os.path.expanduser('~/work'); D = W + '/chairs/'; OUT = W + '/out/'; os.makedirs(OUT, exist_ok=True)
EDGES = ['N', 'W', 'S', 'E']; SGN = {'N': -1, 'S': 1, 'W': -1, 'E': 1}; K = {'N': 2, 'S': 2, 'W': 0, 'E': 0}
THETA = {'N': 25.0, 'W': 25.0, 'S': 15.0, 'E': 15.0}
BULKY = ('Comfy', 'Lazy', 'Rattan', 'Victorian', 'Rocking', 'Theatre', 'Fancy White', 'Black Fancy', 'Modern White', 'Yellow Modern', 'Light Blue', 'Makeshift', 'Salon', 'Office')
FLUSH_FAR = ('Folding', "Pile o' Crepe", 'Plastic Chair')   # far-side tilt doesn't reconstruct well for these
# near-side hidden-leg fill, chosen by eye per chair/edge (fill restores the leg hidden behind a front leg)
FILL_NEAR = {('Poor quality Chair', 'N'), ('Poor quality Chair', 'W'), ('Exceptionally crafted Chair', 'N'), ('Exceptionally crafted Chair', 'W'),
             ('Green Dinner Chair', 'N'), ('Green Dinner Chair', 'W'), ('Dark Wooden Chair', 'N'), ('Dark Wooden Chair', 'W'),
             ('Wooden Chair', 'N'), ('Wooden Chair', 'W'), ('Red Wooden Chair', 'N'), ('White Wooden Chair', 'N'),
             ('Fancy Wooden Chair', 'N'), ("Pile o' Crepe Chair", 'N')}
def fill_for(name, edge): return True if edge in ('S', 'E') else (name, edge) in FILL_NEAR
def mode_of(name, edge='N'):
    if any(k in name for k in BULKY): return 'flush'
    if edge in ('S', 'E') and any(name == k + ' Chair' or name.startswith(k) for k in FLUSH_FAR): return 'flush'
    return 'tilt'
raw = json.load(open(D + 'groups.json'))
groups = []
for g in raw:                                   # merge split groups (same tileset+name, disjoint facings)
    m = next((h for h in groups if h['name'] == g['name'] and not (set(h['faces']) & set(g['faces']))), None)
    if m: m['faces'].update(g['faces'])
    else: groups.append(dict(ts=g['ts'], name=g['name'], faces=dict(g['faces'])))
json.dump(groups, open(OUT + 'groups_merged.json', 'w'), indent=1)
geo_txt = open(os.path.expanduser('~/mnt/Zomboid/_vanilla/media/tileGeometry.txt')).read()
only = set(sys.argv[1:])
results = json.load(open(OUT + 'results.json')) if os.path.exists(OUT + 'results.json') else {}
t0 = time.time()
for gi, g in enumerate(groups):
    if only and str(gi) not in only: continue
    views = {f: (D + s + '.png', D + 'DEPTH_' + s + '.png') for f, s in g['faces'].items()}
    for ei, edge in enumerate(EDGES):
        tile = gi * 4 + ei; key = str(tile)
        face = BACK_FOR_EDGE[edge]
        if face not in views: results[key] = dict(group=gi, edge=edge, skip='no facing'); continue
        try:
            sprite = g['faces'][face]; ts, i = sprite.rsplit('_', 1)
            if mode_of(g['name'], edge) == 'flush':
                img, dep, info = flush(views, edge)
                img.save(OUT + f'spr_{tile}.png'); dep.save(OUT + f'dep_{tile}.png')
                boxes, props = parse_tile(geo_txt, ts, int(i))
                if boxes: open(OUT + f'geo_{tile}.txt', 'w').write(emit(f'chairbarricade_tilted_01_{tile}', (tile % 8, tile // 8), shift_boxes(boxes, edge, info['shift']*1e4), props))
                results[key] = dict(group=gi, edge=edge, src=sprite, mode='flush', shift=info['shift'], geo=bool(boxes))
                json.dump(results, open(OUT + 'results.json', 'w'), indent=1); continue
            # pivot from the sprite (door-side face of the back legs)
            P, _, _, _ = cloud(*views[face]); dx, dy = DIRS[edge]
            sd = P[:, 0]*dx + P[:, 1]*dy; piv = float(np.percentile(sd[P[:, 2] < 0.12], 99))
            boxes, props = parse_tile(geo_txt, ts, int(i)); geo = None; shift = None
            if boxes:
                try:
                    tb, _, gshift = tilt_boxes(boxes, edge, THETA[edge], pivot=SGN[edge]*piv*1e4)
                    geo = (tb, props); shift = SGN[edge]*gshift/1e4
                except AssertionError as e:
                    geo = None
            img, dep, info = render(views, edge, THETA[edge], shift=shift, pivot=piv, fill=fill_for(g['name'], edge))
            img.save(OUT + f'spr_{tile}.png'); dep.save(OUT + f'dep_{tile}.png')
            if geo: open(OUT + f'geo_{tile}.txt', 'w').write(emit(f'chairbarricade_tilted_01_{tile}', (tile % 8, tile // 8), geo[0], geo[1]))
            results[key] = dict(group=gi, edge=edge, src=sprite, mode='tilt', theta=THETA[edge], pivot=round(piv, 3), shift=round(info['shift'], 3), geo=bool(geo), reg=info['reg'])
        except Exception as e:
            results[key] = dict(group=gi, edge=edge, error=repr(e), tb=traceback.format_exc()[-400:])
        json.dump(results, open(OUT + 'results.json', 'w'), indent=1)
    print(f'[{time.time()-t0:6.1f}s] group {gi+1}/{len(groups)} {g["name"]}', flush=True)
print('DONE', flush=True)
