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
