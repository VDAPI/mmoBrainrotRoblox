# Mount gear (owner 2026-12-13)

Skinned gear models for mount looks (Data/Cosmetics kind "mountskin" with `mount`), built headless with bpy 5.3
(Python 3.13 venv: `pip install bpy numpy pillow scipy`). Each look is one GLB carrying its own copy of the mount's
skeleton (bone names and rest frames of Assets.Mounts.<mount>); in game Util/MountGear attaches it and
client/Anim/QuadRig copies the body bones' Transforms onto it.

- `art/mounts/dump/<mount>.txt`: the mount meshes, bones and weights dumped from Studio (EditableMesh); `assemble.py`
  joins the dump chunks.
- `mglib.py` (scene, envelopes, drapes, heightfields, primitives, weights, decimation to 18.5k tris, GLB writer),
  `parts.py` (Kit: caparison, crinet, chamfron, peytral, saddle, banner, chains, ornaments...), `paint.py` +
  `mats.py` (procedural textures, one 1024 atlas per kit), `lms.py` (landmarks per mount).
- Kits: `kit_horse.py` (herald), `kits_horse.py`, `kits_lion.py`, `kits_warg.py`, `kits_deer.py`, `kits_drake.py`,
  `kits_griffin.py`; `build_all.sh` builds all 26 (4 at a time, ~10 min on 4 cores) into `$MG_OUT` with 4-view
  previews and wardrobe icons (`icon_<id>.png`; `ICON_ONLY=1` skips the previews).
- Output GLBs are copied to `art/mounts/gear/gear_<cosmetic id>.glb`; icons go through
  `tools/icons/import_ui.py --only kosmetyki` (restore MAP_FRAMES afterwards).

## Richer kit (from 2026-12-23, pattern: Barwy Pogromcy Smoka)

`lux*.py` builds a set to the standard of the outfits in `tools/postac/stroje/` (same painter: seams, wear, dents, baked
AO, normal from the painted relief), 9-10k triangles, same bones and GLB contract as above. The old kits still work.
- `lux.py`: `Shell` (a smooth surface ray-cast over a part of the mount: croup, neck, chest, face; pieces are laid on it
  with `at(v, u, offset)`), `Set` (grid / plate / tube pieces, shared UV rectangles for repeated parts), binds (surface,
  rigid at a point, one bone), `texture`, `gait_frames`, `body_through`.
- `lux_view.py`, `lux_board.py`: turnarounds, the 1:1 player camera with a rider, before / after, icon, map check and the
  clash check at rest, stand, trot and gallop (`clash` paints the coat magenta: any speck on the gear is a clash).
- `qa_ride.luau`: runs the game's own QuadMotion on the mount's rest rig and prints the bone turns per frame.
- `kon_pogromca.py`: the horse shells and the dragonslayer set. A new horse set = its own builders and `styles` on the
  same shells; a new species needs its own shells (axes and angle ranges in `Horse.__init__`).

      MG_LIBS=<folder with scipy> LUNE=<lune> python -I kon_pogromca.py --variant v2 --out DIR [--only sheet,close] [--fast]
