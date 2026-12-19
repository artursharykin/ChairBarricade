# Wedged-chair sprite pipeline (B42.23)

Rebuild all wedged chair tiles from the vanilla game files (copy of `media/` at `~/Zomboid/_vanilla/media`):

    python3 parse_tiles.py .../newtiledefinitions.tiles.txt tiles.json   # tile properties -> JSON
    python3 extract_all.py      # every single-tile chair sprite + its depth tile (resolves depth aliases, any PNG mode)
    python3 batch.py            # 44 chair types x 4 door edges -> out/spr_*, dep_*, geo_*
    python3 pack_mod.py         # -> ChairBarricade.pack, .tiles, DEPTH_*.png, tileGeometry.txt, CB_ChairData.lua

How a tile is made
- Depth decode: gray = 187 - 2*U - 0.6*Zp (U = (x+y)*32 px, Zp = height px, 80 px per tile of height), tile centre (64,224).
- Upright chairs ("tilt"): 3D reconstruction from sprite + depth, rotated about the back-leg line toward the door,
  25 deg on the near side (door on N/W edge), 15 deg on the far side (S/E edge, chair leans toward the camera).
  Far side fills disoccluded areas from the other facings (ICP-aligned), then inpaints small gaps.
  Depth repairs: off-chair outliers, silhouette-edge pixels carrying floor depth, leg bottoms.
- Bulky seats ("flush": armchairs, rockers, theatre seats, office chair...): the untouched sprite slid flush to the door
  by an exact pixel amount; depth shifted to match.
- Collision: vanilla tileGeometry boxes rotated/slid by the same transform (150 of 176 tiles; the rest use depth only,
  as vanilla does for those chairs). Every tile has `solidtrans`.
