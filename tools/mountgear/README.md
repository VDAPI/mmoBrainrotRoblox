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
- `lux.py`: `Shell` (a smooth surface ray-cast over a part of the mount: croup, barrel, neck, chest, face; pieces are laid
  on it with `at(v, u, offset)`), `Set` (grid / plate / tube pieces, shared UV rectangles for repeated parts), binds
  (surface, rigid at a point, one bone), `Clash` + `settle` (the fit in every pose), `texture`, `gait_frames`.
- `lux_view.py`, `lux_board.py`: turnarounds, the 1:1 player camera with two riders from 22 degrees aside and from right behind,
  before / after, icon, map check and the clash check at rest, stand, trot and gallop (`clash` paints the coat magenta: any speck on the gear is a clash).
- `qa_ride.luau`: runs the game's own QuadMotion on the mount's rest rig and prints the bone turns per frame.
- `kon_pogromca.py`: the horse shells and the dragonslayer set. A new horse set = its own builders and `styles` on the
  same shells; a new species needs its own shells (axes and angle ranges in `Horse.__init__`).

      MG_LIBS=<folder with scipy> LUNE=<lune> python -I kon_pogromca.py --variant v3 --out DIR [--only sheet,close,check] [--fast]

### How a set is built (rules from three rounds of reviews; follow them in the next sets)
1. **Something must show past the rider.** A rider hides the neck up to |x| about 1.2 studs right behind him, so a ruff
   that only follows the neck is never seen in play. Three plates (`Horse.WINGS`) leave the neck at about 60 degrees,
   turn outward and forward and carry long spines out to about 2.2 studs. Free space for them: z < -1.6 (in front of the
   knees and hands). They have a back side (seen from the front), one rigid bind per plate and a clamp
   along the edge that hides the roots of the spines on both sides. The croup hem works the
   same way: its spines go sideways first (past a long cape), then hook back.
2. **Swallow the horse's own saddle.** The barrel shell counts the old seat, flap and stirrup leather in; new flaps start
   under the seat, reach below and in front of the old ones; the seat's skirt lands on the flaps; both bows take their
   feet from the shell (`br`), so nothing hangs or sinks. A bow = outer face, padded inner face and one rolled leather edge
   up, over and down (0.12 thick, the back one leans 13 degrees). A pad runs from the cantle to the first scales.
3. **Plates, not a bumper.** A breastplate is three overlapping plates, wide (54-62 degrees a side), the top one close to
   the neck (offset 0.035 at its upper edge), with two straps a side that end under the flap.
4. **Fit by measurement.** `Clash.find` samples vertices, edge middles and face centres of the coat and the old saddle and
   keeps only what a camera outside can see. A hit on a plate's turned-in edge is the skin beside the plate, not a clash
   (`edge`); plates mark those points themselves. `settle` then lifts the gear off the coat over all 18 poses: plates bulge
   smoothly, scales and other small parts move whole. If it does not converge below 0.05, the construction is wrong at
   that spot (a foot inside the old saddle, a back face too close to the neck): move the piece, do not raise `most`.
5. **Scales are shields, not leaves.** Broad, short, blunt, with a turned-under tip (a real edge), no line down the middle,
   a pale polished lip on dark green. Few variants (`share`) and three or so spoiled ones (`HURT`).
6. **Cloth under metal is dark and burnt**: navy, tatters of random width and length with a black end; no even teeth.
7. **Real links outside, painted rope inside** for a coil of chain (30-36 triangles a link).
8. **Soot is matt.** `texture` turns near-black paint on metal rough and non-metallic, and polishes the lip of scales.
