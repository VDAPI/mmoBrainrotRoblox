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
  before / after, icon, map check and the clash check at rest, stand, trot and gallop (`clash` paints the coat magenta: any speck on the gear is a clash). `check` also
  counts, per pose and for two riders, gear points inside the rider, gear faces that cross the boots and how much of the horse's
  own stirrups shows. `MG_THREADS` = render threads (1 by default).
- `qa_ride.luau`: runs the game's own QuadMotion on the mount's rest rig and prints the bone turns per frame.
- `kon_pogromca.py`: the horse shells and the dragonslayer set. A new horse set = its own builders and `styles` on the
  same shells; a new species needs its own shells (axes and angle ranges in `Horse.__init__`).

      MG_LIBS=<folder with scipy> LUNE=<lune> python -I kon_pogromca.py --variant v4 --out DIR [--only sheet,close,check] [--fast]

### How a set is built (rules from four rounds of reviews; follow them in the next sets)
1. **Something must show past the rider, inside 3.6 studs.** The whole set is at most 3.6 studs wide (tips at |x| 1.8;
   a rider's cape or shoulders reach 1.6). A rider hides the neck, so a ruff that only follows it is never seen in play:
   three plates (`Horse.WINGS`) leave the neck, turn outward and forward and carry spines. Right behind the rider the
   free window is |x| 1.3-1.8 *below* his cape and arms, so root the spines low (y 3.8-4.4 at z -2) and let them go out
   nearly level (7-48 degrees) with a hook up; steep ones vanish behind his shoulders, ones that point down cover his
   thigh and knee. `WINGS` gives the place of the tip, the length follows. The croup hem works the same way: its spines
   go sideways first (past a long cape), then hook back.
2. **Swallow the horse's own saddle.** The barrel shell counts the old seat, flap and stirrup leather in; new flaps start
   under the seat, reach below and in front of the old ones; the seat's skirt lands on the flaps; both bows take their
   feet from the shell (`br`), so nothing hangs or sinks. A bow = outer face, padded inner face and one rolled leather edge
   up, over and down (0.12 thick, the back one leans 13 degrees). A pad runs from the cantle to the first scales.
3. **Plates, not a bumper.** A breastplate is three overlapping plates, wide (53-57 degrees a side, rule 9), the top
   one close to the neck (offset 0.035 at its upper edge), hung from a strap a side that goes up under the ruff.
4. **Fit by measurement.** `Clash.find` samples vertices, edge middles and face centres of the coat and the old saddle and
   keeps only what a camera outside can see. A hit on a plate's turned-in edge is the skin beside the plate, not a clash
   (`edge`); plates mark those points themselves. `settle` then lifts the gear off the coat over all 18 poses: plates bulge
   smoothly, scales and other small parts move whole. If it does not converge below 0.05, the construction is wrong at
   that spot (a foot inside the old saddle, a back face too close to the neck): move the piece, do not raise `most`.
5. **Scales are shields, not leaves.** Broad, short, blunt, with a turned-under tip (a real edge), no line down the middle,
   a polished lip on dark green (rule 12). Few variants (`share`) and three or so spoiled ones (`HURT`).
6. **Cloth under metal is dark and burnt**: navy, tatters of random width and length with a black end; no even teeth.
7. **Real links only** (24-30 triangles a link): a painted rope of chain inside the coil reads as a black lump.
8. **Soot is matt.** `texture` turns near-black paint on metal rough and non-metallic, and polishes the lip of scales.
9. **Room for the foot.** The rider's boot fills x 0.45-1.25, y 2.72-3.35 and reaches forward to z -1.79 (saddle frame of
   the horse; the shin z -1.5 up to y 4.1). Nothing of the breastplate may enter it: the rear edge of a shoulder plate is
   an arc (54-57 degrees round the chest at foot height), only a tail below y 2.6 runs back under the sole; the straps
   go up under the ruff, not back through the shin. Goal of `check`: no `Buty/Napiersnik` standing and in the trot.
10. **The stirrup is under the sole and goes with the saddle.** Tread top 0.05 under the standing sole (y 2.82), bow over the
   toes in front of the shin (z -1.6), everything on the saddle's bind: the rider moves with the saddle, not with the
   horse's shoulder (at most 0.05 apart in the trot, 0.15 in the gallop). The horse's own stirrups are part of its mesh, hang half a stud lower and swing:
   `skirt`, a leather panel out of the flap with the breastplate's scale and lining, hides them. Its top is on the barrel,
   its lower half has the weights of the old stirrup.
11. **Sheet metal, not a box.** A plate's free end is 0.05 thick: front, back face, a rolled rim (a thin tube along the edge,
   0.07 across) and nothing else; it narrows to about two thirds before it ends. What grips a horn is a small socket of its own
   with a brass rivet front and back, one for each horn, not a bar along the whole edge.
12. **Bright edges are an accent.** The lip of a scale is bright only along its bottom, a third darker up the sides; about one
   scale in three is scuffed (`WORN`, `MIX`). Chain: 600 triangles for a coil (links of 24-30), no filler behind it.
