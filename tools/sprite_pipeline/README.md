# Tilted chair sprite pipeline

Generates "chair wedged under a door" tiles from vanilla B42 chair sprites.

- `parse_tiles.py`: dumps `newtiledefinitions.tiles.txt` to JSON; chairs = tiles with CustomName containing "Chair" (216 tiles, ~50 types x 4 facings in 42.23).
- `pzpack.py`: reads PZ `.pack` atlases (PZPK v1: pages -> named rects -> PNG).
- `tilt.py`: depth decode + 3D reconstruction. Depth gray D = 187 - 2*U - 0.6*Zp
  (U = (x+y)*32 px, Zp = height px, 80 px per tile of height), tile center at (64,224) in the 128x256 frame.
- `fuse.py`: rotates the reconstructed chair about its back-leg line toward the door, re-projects with a z-buffer,
  redraws the floor shadow, writes sprite + depth. Multi-view hole fill exists for far-side placements (still WIP).
- `geom.py`: tilts the vanilla `tileGeometry.txt` boxes by the same transform.

Door placement -> chair facing used: door N edge -> S-facing sprite; door W edge -> E-facing sprite (done).
Door on the S/E edge of the chair's tile (chair on far side) -> N/W-facing sprites: WIP, disocclusion artifacts.
