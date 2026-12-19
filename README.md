# Chairricade

Project Zomboid mod (Build 42.23+): wedge a chair under a door handle to lock the door and multiply its health.
Workshop item 3404288341, mod ID `ChairBarricade` (kept from the original "ChairBarricade" release so saves and servers keep working).

## Use
1. Pick up a chair (vanilla furniture pickup; the item keeps the exact chair).
2. Right-click a closed door → **Wedge Chair Under Handle**. The chair goes on your side of the door.
3. Right-click the wedged chair → **Remove Wedged Chair** to get the same chair back; lock state and health are restored.

Sandbox: `ChairBarricade.DoorHealthMultiplier` (default 5.0, range 1.0 to 10.0).

## What CAN'T be wedged (by design, not a bug)
- **Multi-tile seats: 36 vanilla tiles.** Benches, couches, waiting-room seats, patient chairs, dentist chairs and any other
  seat whose tiles carry `SpriteGridPos` (it spans 2+ tiles). These never show the wedge option.
- **Garage doors and truck doors** (tiles with the `GarageDoor` property, all 84 of them). The option shows greyed out.
- Doors that are already wedged, and spots where something or someone is already standing on the chair's tile.

## Rules while a chair is wedged
- Nobody can lock or unlock the door, **even with its key** (vanilla lets key holders bypass `CustomLock`; the mod closes that).
- If the chair disappears any other way (sledgehammer, fire, admin), the door is released: lock state and health restored.
- If the door is destroyed, the chair stays; removing it then just returns the chair.

## How it looks
- 44 single-tile chair types × 4 door placements = 176 custom tiles (3 tilesets in `ChairBarricade.pack`), each with a depth map,
  collision (`solidtrans`) and, where vanilla has it, tilted collision geometry.
- Upright chairs tilt 25° (your side of the door) or 15° (far side). Armchairs, rockers, theatre seats, the office chair and
  other bulky seats are pushed flush against the door instead.

## Multiplayer
Wedging and removal are timed actions whose `complete()` runs on the server (B42 pattern), which removes the item, places the
chair, locks the door (`setLockedByKey` + `syncIsoObject`, vanilla `CustomLock` flag) and scales its health. State is plain
values in modData (door and chair), never live objects. Tested: singleplayer and hosted game. Not yet tested: a second client
watching, and a dedicated server.

## Layout
- `Contents/mods/ChairBarricade/42/` Build 42 version (this rewrite). `common/` shared folder (required by B42).
- `Contents/mods/ChairBarricade/mod.info` + `media/` the original Build 41 version, unchanged, so B41 players aren't broken.
- `tools/sprite_pipeline/` regenerates every wedged tile from the vanilla game files (see its README).
- `legacy/` the old B42 attempt, for reference only.

## Credits
- Mod icon: door and chair emoji from [Noto Emoji](https://github.com/googlefonts/noto-emoji) by Google
  (image resources under the Apache License 2.0).
- Wedged chair tiles are generated from Project Zomboid's own chair sprites by `tools/sprite_pipeline/`.

## Cover art
Cover art by Aiden (`art/Chairricade.png`).
