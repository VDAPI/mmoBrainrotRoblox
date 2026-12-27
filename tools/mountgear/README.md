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

- `lew_wagi.py` (+ `lew_wagi_studio.luau`, `lew_wagi_obraz.py`): mends the lion's skin weights (right front paw off the hind leg, tail off the
  thighs) without touching anything else. It writes a Studio script with the new weights and, for way 2, a GLB that stays out of the public
  repo. The dumps keep only the two strongest bones of a vertex: small tears at the chest and armpits on a board may be the dump's, not the game's.

## Richer kit (from 2026-12-23, pattern: Barwy Pogromcy Smoka)

`lux*.py` builds a set to the standard of the outfits in `tools/postac/stroje/` (same painter: seams, wear, dents, baked
AO, normal from the painted relief), 9-10k triangles, same bones and GLB contract as above. The old kits still work.
- `lux.py`: `Shell` (a smooth surface ray-cast over a part of the mount: croup, barrel, neck, chest, face; pieces are laid
  on it with `at(v, u, offset)`), `Set` (grid / plate / tube pieces, shared UV rectangles for repeated parts), binds
  (surface, rigid at a point, one bone), `Clash` + `settle` (the fit in every pose), `texture`, `gait_frames`.
- `lux_view.py`, `lux_board.py`: turnarounds, the 1:1 player camera with two riders from 22 degrees aside and from right behind,
  before / after, icon, map check and the clash check at rest, stand, trot and gallop (`clash` = the board `przebicia`: the coat in magenta, any speck on the gear is a clash; below, the feet in the worst gallop frames). `check` also
  counts, per pose and for two riders, gear points inside the rider, gear faces that cross the boots and how much of the horse's
  own stirrups shows. `MG_THREADS` = render threads (1 by default).
- `qa_ride.luau`: runs the game's own QuadMotion on the mount's rest rig and prints the bone turns per frame.
- `kon_baza.py`: **the ready base of every horse set**: the horse's shells, saddle, girth, stirrups, flank plate, their
  weights and styles (`HorseSet`, `base_styles`, `lay_tooled`, `run`). Do not copy or re-measure any of it.
- `lew_baza.py`: the same for the lion; `lew_pustynny.py` (desert) and `lew_slonce.py` (temple guardian, sunburst of blades) sit on it.
  `lew_wojna.py` (siege veteran) sits on the sun set's fit; take from it: `lay_forged` (dented steel), `spur` + `seats` (spikes put back on their
  finished plate with its weights), banners of two skins (`vrow`, `two_sided`).
  Also `lance` (a snapped pole: uneven splinters, bark outside, raw wood inside), `lay_burnt_hem` (dry matt soot with a sharp border: red that darkens by
  degrees reads as wet), `DENTS` + `lay_dint` (a blow in the mesh and in the paint; the root of the next plate goes down with it or it pokes through),
  the brace's bind (rump below, saddle above), `mane_at` (how far the hair reaches: a collar sits there, a leather gorget closes the rest).
  Pieces that `share` a canvas take the size of the first one added: build the big ones first.
  `fitted(baked, frames)` = a set's last corrections after the fit (`SunLion.rise_over`: a plate that no pose lets the leather under it over),
  `finish(paths)` = of the maps (one metal for everything painted gold). Dents wider than 0.1 with a weak relief read as metal, fine grain as wood.
- `lew_popiol.py` (Azgor's cinders, the lion's boss look) sits on the war and the sun set. Take from it: `crust` (a broken slab of any outline on any surface, its picture seen
  from above, a real thickness with a lit foot), `slabs` (cells of a mantle: each slab reaches half way to its neighbours less half a gap, drawn on the plane that touches the body at
  its seed; an outline drawn in the shell's own `cr` coordinates came out stretched on the rump), `lay_seam` (fire under the edge of the plate above), `crack`, `lay_horn`.
  Gaps read at 35 studs from 0.13 on; over the bend of the rump they open by 0.15 of themselves, so ask for 0 there. A soft dark vignette makes cushions of slabs: the cooled
  edge has a border of its own. Horns that rise outside |x| 1.5 above y 5.7 show past every rider and cape, clear of both by 1.3 (tips |x| 1.76, y 6.9, z -1.2).
  The lion's right front paw is bound half to its hind leg (`1_Right_Limb_1`, in the dump of the mount itself) and tears off its shin in the trot and the gallop: no gear can hide it.
- `kon_kupiec.py`: the merchant's set on that base, without armour (a rug and a saddlebag hide the old stirrups).
- `kon_kosc.py`: the ivory palfrey (net of gold cords over the bare croup, swan cantle) on that base and the merchant's cloth. Take from it: `haunch` +
  `on` + `hind_bind` (a free surface over the hindquarters, lifted till no pose of the walk, trot or gallop puts the thigh through it; anything hung
  on it by v, c clears the leg), `cord` (a rope without the twist of `Set.tube`), `rosette`, `bead`, `drop`, `tassel`, `rose`, `pic` + `carve` (a relief drawn
  from strokes and blobs: `hunt`), `lay_ivory` (cream, honey-brown only in the cuts). A net reads from 35 studs only with big meshes, thick pale cords and a broad
  hem; many small rosettes turn to yellow dots. Swans over 0.76 of their height, or necks not bowed
  forward, come through Straznik Lasu's cloak. `wiszace_w_koniu` counts the swinging tail as horse.
- `kon_laki.py`: the meadow set (herb panniers, flower wreath) on that base and the merchant's cloth. Take from it: `ClothMap` + `lay_border`
  (an embroidered border drawn once and laid at true size along a cloth's real edge: it cannot stretch round the stirrup), solid flower
  heads (`head`; no cap in the middle, a cap's fan smears one row of the texture), ribbons with two sides (`strip`, `bow`).
  Also `disc_uv` + `lay_umbel` / `lay_poppy` / `lay_cornflower` (a flower's picture is a square seen from above, `p.disc` = x, y of every
  point: no rows, three times the pixels of a wound strip), `lay_wicker` (stakes and withies), `lay_linen`, `lay_twine`, `lay_stalks`.
- `kon_gladiator.py`: the arena champion's set on that base and the merchant's cloth. Taken: round shield on crossed javelins over the tail dock,
  strips with brass tips on the haunches. Anything upright behind the cantle goes through every cape in the gallop; over the dock,
  tilted 44 degrees and bound to the tail, it stays clear and in sight.
- `kon_kruk.py`: the raven courier's set (black feathers and wool, black-brown leather) on that base and the merchant's cloth. Take from it: `feather` + `lay_feather` (a leaf along
  any path with a silver quill, two sides when it stands clear; `tube_path` turns every face by its own stretch of the path, so twisted leaves do not
  fall inside out), `TIPS` (a fan that ends past every cape: |x| 1.3-1.79, y 2.1-2.8, z 1.3-2.3, its face to the camera behind), `lift_feathers` (long free
  pieces cleared of the thighs in all 18 poses, row by row), `raven_coat` (the boards show the coat with the game's own tint), `warm` (the base's
  leathers in one black-brown, silver marks kept), `mask_of` (a drawing laid on a cloth in true studs), `lay_moon`, `crescent`.
- `kon_latarnia.py`: the lamplighter's set (two iron crooks with lanterns past the rider's shoulders) on that base and the merchant's cloth. Take from it: `POLES` (a way
  round every cape: out below them, |x| 1.87 at y 3.46, z 1.04, back in to 1.4 above y 4.9 at z 1.08; 4.1 studs wide in all, the only set past 3.6), a pole with one steady frame
  (`Set.tube` tears in a tight curl), `b_iron` (half saddle, half croup: a load on the back that neither sinks nor drifts from the rider), `glow` + `write_glow`
  (a layer marks what shines, the emissive map and the GLB follow), panes that lean in toward the top, `lay_blanket` (pictures that stand upright for the camera
  behind), `scarf`, (v3: two open strips laid on ray-cast coat, `tube_path` deep in the neck so no face turns over), `satin` (stitch with a direction), `rust`, `tuck_rug` (after `settle` a point of the rug came through the flap). Set `B.NOT_WORN` as it does.
- `kon_pogromca.py`: the dragonslayer set on that base; the pattern of a signature. A new species needs its own shells (axes
  and angle ranges in `HorseSet.__init__`).

      MG_LIBS=<folder with scipy> LUNE=<lune> python -I kon_pogromca.py --out DIR [--only measure | sheet,close,check] [--fast]

  `--only measure` gives the clash numbers without painting or rendering (half a minute): work with it, render at the end.
  Two runs at once need two `--out` folders (they write the same rig file).

### How a set is built (rules from six rounds of reviews; follow them in the next sets)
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
   The leather rolled over a bow has its own strip of the atlas (`bowrim`, `lay_bow_rim`): a seam along both sides, the crown rubbed
   pale, the feet dark.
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
7. **A chain is five big links, not a coil.** `HorseSet.link`: an oval of round wire (half length 0.17, half width 0.10, wire 0.034, 9 x 4 =
   72 triangles, shaded round: the piece is marked `soft`), each turned 37 degrees the other way and 2 * (a - wire) from the next, so they really
   lock. A coil of 17 small links (up to v10) read as a tangle of bars at any distance and cost 504 triangles. Dark matt iron (the `chain`
   slot: polished links are white crumbs in the player's camera), the outer ridge of the wire paler (`lay_link`). It hangs from under the roll:
   the first link goes with the saddle, the last with the flank (rigid on the flank alone it jumped up over the roll in the gallop).
8. **Soot is matt.** `texture` turns near-black paint on metal rough and non-metallic, and polishes the lip of scales.
9. **Room for the foot.** The rider's boot fills x 0.45-1.25, y 2.72-3.35 and reaches forward to z -1.79 (saddle frame of
   the horse; the shin z -1.5 up to y 4.1). Nothing of the breastplate may enter it: the rear edge of a shoulder plate is
   an arc (54-57 degrees round the chest at foot height), only a tail below y 2.6 runs back under the sole; the straps
   go up under the ruff, not back through the shin. Goal of `check`: no `Buty/Napiersnik` standing and in the trot.
10. **The stirrup is as wide as the boot, under the sole, and goes with the saddle.** The tread is the ball of the boot plus
   0.05-0.08 a side (0.55 wide, turned out 15 degrees with the foot, middle x 0.98, z -1.52: the ball, not the toes), its top at y 2.849; the bow
   stands 0.12 ahead of that middle, round the foot in front of the instep, the toes reach 0.1 past it, and swells 0.07 a side past the tread
   (`BOW_WIDE`). A wider tread is a shelf that sticks out from every camera. Its top is a canvas of its own (`lay_grip`, slot `tread`: matt, dark
   steel, raised lozenges, worn in the middle); as a cap of the rim's paint it faced the sky and was the brightest spot of the flank.
   **It follows the foot, not the saddle's skin**: the rider goes with the saddle's spring (up to 0.1 down
   and 0.14 to and fro against the skin under him), so tread and bow hang on `STIRRUP_BONES` (Root 0.88, Spine_1 0.12: fitted by counting
   the faces that cut the boots). **Its leather hangs plumb from the saddle**: from the crown (leaned in 0.12, `BOW_LEAN`) up to a buckle on the
   knee roll (`knee`), a padded leaf that grows out from under the flap's front edge ahead of the shin (`LEATHER_TOP`: 10 degrees off plumb from
   the side). The shin's front is z -1.50 (-1.55 in the gallop): the leather must stay ahead of z -1.68, at -1.66 the cuts double. The front of
   the knee roll goes with the leather, its rear with the flap (`bk`). Up to v10 the leather ran forward under the ruff: it read as hung from the
   collar. Cut boot faces, all poses, both riders: 1118 in v9, 352 in v10, 206 in v11.
   The horse's own stirrups are part of its mesh and are skinned to the upper leg: they turn round the elbow (y 2.3, z -1.5)
   by up to 74 degrees, half a stud up and forward. **Never hang a cover on their weights**: it folds up into a sharp corner
   and opens slots. `skirt` is a still pocket on the saddle's bind, big enough for the whole swing (x to 1.2, z -1.8..-0.7,
   from 0.17 under the flap down to y 2.03), closed on the horse's side fore and aft with a hidden column 0.24 inside the horse.
   **It is a piece of armour, not a bag**: three versions of one leather leaf (plain, folded, patched) all read as a sack. Now
   it is six things with a job each: the leather it hangs on (`skirt`: narrow lames laid like roof tiles, `lay_lames`, each with a
   pale cut edge and a seam; since the merchant's set plain smooth leather, `lay_plain`), a stiff pointed plate with a rolled rim (`guard`, shape in `PLATE_*`; next point), two riveted straps
   0.16 wide that carry the plate: from the band under its rim up on to the flap's edge (`hangers`; both behind the ridge, where the flap is right
   above, so they run straight up; one put under the tread had to slant and sank in the leather; changed again, see 16), the stirrup well clear of it, a buckled strap back to the girth (`guard_strap`),
   so plate, girth and breastplate make one belt of armour, and a burnt cloth behind the lower edge that closes the pocket from
   below (its ends go inside the horse; without them the old stirrup shows from under the belly in the trot).
   No strip of that leather may be flat and dark: up to v9 it was, and between tread and plate it read as filling.
   **It is a shield, not a tub.** With level edges (v8) plate, dark leather and stirrup read as a bucket with a handle. What cured it:
   the lower edge is a V (ends 2.25, point 1.92) that leans in 0.12 toward the horse, the upper edge climbs from 2.62 under the tread
   (0.15 clear of it) to 2.71 right under the flap, its rear top corner is pulled in 0.045 and ends 0.05 lower (`PLATE_REAR`; it used
   to stand off as a loose point), a folded ridge with a steel rib (`lay_rib`) cuts the window in two, the leather over it has no single pale
   rub ("earth in a pot"), the tread is thinner and 0.03 higher. The trim and the cloth follow the V (`plate_low`).
   The leather passes from under the flap to under the sole over three columns (`ahead`), in a round shoulder (`SK_DOME`, `SK_AHEAD`);
   its rows h 0.08 and 0.21 and columns -21, -3, 15 carry that shoulder: without any one of them the old stirrups show in the gallop
   (up to 10%). The flap's front corner flares over the old stirrup (`FLARE`). Measure all poses after every change.
   The horse's shoulder is at |x| 0.79 at the sole and 0.74 a quarter stud higher (all poses, z -1.7): the bow's inner arm must stand
   outside that (`BOW_IN`), or it ends in the air above the tread. The stirrup leather is a loop round the bow's crown, counted
   from `BALL` and `BOW_TOP`: move the stirrup and its lower end follows; its upper end is `LEATHER_TOP`.
11. **Sheet metal, not a box.** A plate's free end is 0.05 thick: front, back face, a rolled rim (a thin tube along the edge,
   0.07 across) and nothing else; it narrows to about two thirds before it ends. What grips a horn is a small socket of its own
   with a brass rivet front and back, one for each horn, not a bar along the whole edge.
12. **Bright edges are an accent.** The lip of a scale is bright only along its bottom, a third darker up the sides; about one
   scale in three is scuffed (`WORN`, `MIX`). Leather too: a pale rolled rim, 0.05 wide past the turned-in edge.
13. **Nothing tall under a cape.** A long cape lies 0.7 studs over the croup right behind the bedroll (z 0.9), 0.54 at z 1.06, 0.33
   at z 1.33 and 0.2 from z 1.5 to its hem (z 1.7); only the gallop lifts it. Spines down the middle lie back and stay
   under that line, lower toward the hem; tall things belong at the sides past |x| 1.3 (rule 1). `check` lists what comes through
   (`rzad_w_jezdzcu_2_peleryna`); no `Kolce` there. Scales, too, lie flatter where it rests (z 0.9-1.7, |x| to 1.0: `low` in `cloak`). The tail hides the ridge from v 0.8 on.
   The girth goes all the way round: both halves run to 184 degrees and lap under the belly. Below the flap it lies 0.03 off the real skin
   (not the smoothed shell) and takes the weights of the coat's own ring of points at z 0.1; on the shell's soft weights `settle` pushed
   it 0.1 off the belly and its width jumped in the gallop.
14. **The ruff leaves the thigh free.** The two lowest plates are cut back 0.19 studs at the flanks (`thigh`) and lie closer to the
   neck there; their wings and spines keep their place.
15. **The flap is a picture.** The rider's leg hides its front third: the motif (`lay_tooled`, two fifths of the flap) sits
   behind the calf, its head forward, the ground beaten dark round it; under the calf the leather is rubbed pale. One bold
   silhouette with cut lines; fine pattern is gone at 110 px a stud.

16. **Changes of the base after v11** (critic, before the second set; the dragonslayer GLB in the game is still v11 and was not exported again):
   - the plate's two straps sit at 20% and 80% of its width (`HANGERS`, -37 and 37 degrees). The front one starts under the sole and runs
     back to the flap's front corner in one stitched curve laid over the leather (`hangers` lifts it clear of whatever is under it);
   - the leather behind them is smooth and dark and ends lower (`SK_FRONT` 2.768), so 0.13 of air shows between tread and plate rim;
   - the bow has an eye on its crown (`EYE`, a slot whose bar runs along the horse); the leather is looped round that bar and goes straight up
     to its buckle, 0.13 wide (was 0.10), its width along the horse from end to end. For that the bow stands 0.18 ahead of the ball.
   Dragonslayer on the new base, measured only: 10 096 triangles before the export drops empty ones (v11: 9960). Take ~60 off it before
   exporting it again.
17. **What hangs under a cape.** Undersides of three long capes, standing (the gallop lifts them): height over the ground at |x| 0 / 0.6 / 1.0 / 1.3.
   `.` = no cape there. Anything behind the saddle stays under the lowest of them; `check` counts what stands out (`..._nad_peleryna`,
   with the bare horse's own points as `kon`), the board `peleryny` shows it.

   | z | zelazny_lord | straznik_lasu | wladca_nocy |
   |---|---|---|---|
   | 0.5 | 4.99 / 4.78 / 4.16 / . | 3.13 / 5.25 / 4.03 / 4.03 | 5.45 / 5.05 / 5.24 / 4.33 |
   | 0.7 | 4.79 / 4.44 / 3.91 / . | . / 4.06 / 3.50 / 3.72 | 4.75 / 4.56 / 4.76 / 3.80 |
   | 0.9 | 4.41 / 4.26 / 3.56 / . | . | 4.33 / 4.30 / 4.27 / 3.46 |
   | 1.1 | 4.21 / 4.09 / 3.51 / . | . | 3.97 / 4.12 / 3.83 / . |
   | 1.3 | 4.03 / 3.90 / 3.60 / . | . | 3.66 / 3.91 / 3.51 / . |
   | 1.5 | 3.80 / 3.61 / . / . | . | 3.34 / 3.65 / 3.34 / 3.21 |

   So a tall load behind the saddle is impossible; what is seen past a cape is what hangs *below y 3.2 and outside |x| 1.3* at z 1.0.
18. **A set without armour** overrides `skirt` (see `Merchant.skirt`). Its cloth bends one way only: how far it stands out (`OUT_X`) depends on the
   place along the horse, not on the height, and its columns stand at even steps along the cloth. Laid on the pocket `sk` (v2) the stripes went
   zigzag and fanned out behind the stirrup. The lifted old stirrup needs |x| 1.16 for z -1.4..-0.95 at y 2.0-2.85. Three hidden curtains: before it,
   behind it and on the belly's side (seen from under the far flank in the gallop); a hem at y 1.82.
   `GIRTH_OVER` lifts the girth over a cloth; `CANTLE`, `POMMEL`, `BOW_SLOT` shape and re-material the bows.
19. What hangs free goes in `CFG["hangs"]`: `check` then counts its points inside the horse in every pose (`wiszace_w_koniu`). Hang it rigidly
   on one spot of the croup (`point_bind`), never on the skin's own weights.

### The next horse set, step by step
1. Copy `kon_pogromca.py`'s head and tail (imports, `run(...)`) to `kon_<name>.py`; `class X(HorseSet)` with an empty `signature`
   already builds, fits and renders: the saddle, girth, stirrups, skirt and pad. Run `--only measure` once: this is the zero.
2. **Take as it is (no edits, no overrides of shape; the flank plate's *look* is yours, point 3h):** `saddle` with its flaps and bows, `stirrups`, `skirt` with its plate and strap, girth and buckles, the
   pad, the weights (`b_saddle`, `b_barrel`, `b_chest`, `b_croup`, `b_head`, `rigid`), `flap_low`, `SK_*`, `PLATE_*`, `BALL`, `HALF`.
   A fault there is fixed in `kon_baza.py` for all sets, never in one.
   `hangers`, `knee`, `STIRRUP_BONES`, `BOW_*`, `TREAD_*`, `LEATHER_*`, `KNEE_*` belong here too. Only `PLATE_*` may get other values in a subclass (a longer or blunter point), and then `--only measure` must pass again.
3. **What makes the set its own** (all in its file), in this order: (a) the silhouette past the rider: the ruff's wings or something else in the
   windows of rule 1; (b) the croup: cloth, hide, plates; (c) chamfron; (d) breastplate, inside the bounds of rule 9; (e) two or
   three small stories on the saddle (roll, satchel, trophy); (f) `skirt_trim` and the breastplate's lower edge in the same
   material; (g) the flap motif: `figure` and `cut` for `lay_tooled` (see `wyvern`); (h) the flank plate, style `guard`.
   **The flank plate is set per set and never the same in two sets.** Its build stays (it hides the old stirrups; only the
   `PLATE_*` numbers move). Its face is one call with three choices, `st["guard"] = flank_plate(fill, window, rib, ...)`:

   | choice | ready ones | your own |
   |---|---|---|
   | `window` (the shape let into the plate) | `"box"` one wide window, `"halves"` an almond each side of the rib, `"band"` a low girdle, `"lozenge"` a diamond behind the rib | a function cv -> signed distance in studs, > 0 inside |
   | `fill` (what is in it) | `fill_mail()`, `fill_quilt(col)`, `fill_engraved(ground, line)`, dragon scale as in kon_pogromca.py | any painter layer: it paints the whole canvas, the window cuts it |
   | `rib` (the ornament on the ridge) | `lay_rib()` steel ridge, `lay_rib_rope(col)` twisted cable, `lay_rib_studs(band, col)` leather with domed nails, `lay_rib_blade()` a spearhead point down | a layer round su 0; the fold itself stays |

   plus `metal`, `frame`, `rivets` (colours) and `soot`, `dents`, `wear`. Change **at least two of the three** against every set
   already made, or the next set looks like a recolour; no triangles change.
   Taken: Pogromca Smoka = box + dragon scale + steel ridge (add your set's three here). Kupiecki juk has no plate.

       st["guard"] = flank_plate(fill_engraved("#1F2A36", "#C9A45A"), "band", lay_rib_rope("#B08A4A"),
                                 metal="#3E444B", frame="#C9A45A", rivets="#C9A45A")

   The other two things to change: the trim under it (`skirt_trim`: here scales; elsewhere mail, tassels, tatters, nothing) and the
   cloth (`fringe`). The plate repeats the breastplate's material and frame, so the two read as one armour. The rivets stay in the
   band above the window (`offset=0.095`; less and the rim cuts them). The straps and the lames may take the set's own leather
   (`hanger`, `skirt`, `knee`, `leathers`): keep the lames' pale edges and seams.
4. Styles: `st = base_styles(cloth, cloth_l, motif=..., guard=flank_plate(...))`, then your own; override `cantle`, `pommel`, `lining` for the
   set's metal and colours. One dark main colour, one metal, pale accents (rule 12).
5. Name the parts so that the check reads right: `Kryza`, `Naczolek`, `Napiersnik`, `Plaszcz`, `Podszycie`; what hangs clear of the
   horse goes under a name in `lux_board.NOT_WORN` (`Kolce`, `Lancuch`, `Kly`, `Juki`).
6. Budget: the base takes 2208 triangles with this set's trim (saddle with girth, knee rolls and flank straps 1296, stirrups 352, flank plate with
   its leather, straps, cloth and 12 trim scales 560); at most 7780 for the rest.
7. `--only measure` until: coat through the gear < 0.05 in all 18 poses, `Buty/Napiersnik` 0, no `Kolce` through the cape, the old
   stirrups at most 2% standing and in the trot and 6% in the gallop. Then all boards; look at `jezdziec` and `kamera_gracza` first.

### Griffin sets (base `gryf_baza.py`, boards `gryf_board.py`, first set `gryf_zloty.py`)

      python -I gryf_zloty.py --variant v4 --out DIR [--prev OLD.glb] [--only tris | measure | check,sheet,gaps,gallop,close,rider,player,before,capes,icon] [--fast]

The facts of the animal are in the head of `gryf_baza.py`; the stirrups, buckles, discs and tassels come from `lew_baza.py`.
1. **The wings are the only place that a cape never hides** (|x| 1.5-2.1): a set's signature belongs there. `sheaths` slides a straight
   blade over each long feather: `feather` follows the wing's mesh from the tip, never the feathers beside it (at the root they are
   welded together: the start direction `lie` in `FEATHERS` keeps the line on its own feather). `GoldGriffin.hoops` lays smooth
   lames over the bend: a low-order surface fitted to the wing and lifted over every feather, not the bumpy shell itself. Anything on a wing takes `b_wing` and nothing else does.
2. **The saddle lies in the V between the wing roots.** `clear(points, gap)` tells whether points stay out of the wings; seat,
   flaps, tongue and strap shrink row by row until they do. Do not replace the measured widths by hand.
3. **The old tack is a body of its own** (`tack`), skinned partly to the forelegs. `under`, `underin`, `tongue` hide its blue
   seat; `gusset` lies over the whole harness ahead of the saddle, from under the flap to under the shoulder plates, with the
   harness's own weights. The top shoulder plate takes the mean weights of many straps under it (`b_strap`).
4. Shoulder plates are drawn as a dome (`PAULD`: height, |x| in the middle, |x| at the edge), not laid on the shell: the bumps of the
   straps came through as dents. The lower two go half with the leg, half with the top one,
   and end at z -1.06, clear of the stirrup.
   The end of the old strap swings with the elbow and tears any cloth over it: `strap_ends` gives it a skin of its own shape and
   weights, as thin as it can be, with a flat keeper and chape where its ring of points splits between body and leg (with the girth's
   weights the blue tip comes out by itself). The cloth stops at the girth there.
   `armpit` does the same for the coat between gusset and shoulder plates (`ARMPIT`: |x|, y, z of the patch): in a gallop that coat
   folds up through any cover laid over it. (`check` counts leg coat that passes over its cut hem, too: judge it on the board `gaps`.) `skin_of(mask, off, clip)` makes such a skin of any patch of the animal, with a clean cut edge.
   The stirrup (`TREAD`, `TREAD_W`, `EYE`, `leather_path`): the leather goes straight up in front of the shin and in under `SKIRT`;
   wider or further in and its inner wall comes out through the flap, narrower and the boot goes through it.
5. The game does not move the wings today; `lot_gora`, `lot_dol`, `szybowanie` are made-up poses that prove they could.
6. The next set: subclass `GriffinSet`, own `signature`, override `cantle`, `cloth`, the flap `figure`, colours; other feathers may be dressed
   by other `FEATHERS`. Taken by Zloty Gryf: blades and hoops on the wings, crown, gilt feathers over crimson velvet.
7. Light sets (`gryf_niebo.py`): the coat of the foreleg folds up right behind the shoulder pad in a gallop and tears any skin or cloth laid
   on it (v1). What hides it is one stiff leaf under the pad (`LEAF`), half on the leg, half on the straps, that runs back to z -0.86 at |x| 1.14-1.17
   (measured: the lump in the leaf's own frame, all poses); `ARMPIT` then keeps only the strip behind it. A navy set may calm the gusset
   (`GUSSET_K` 30: the old harness under it is just as blue). `STRAP_CUT`: below that height the loose end of the animal's own girth strap wears
   the coat's colour; it cannot be shortened, it is part of the animal's mesh. It turns inside out in galop1-3, so that skin has an
   inner side (`two_sided`: the boards draw it solid). `CANTLE`, `BOSS`: rise, lean and boss of the rear bow; over 0.44 / 3 it
   comes through Straznik Lasu's cloak. What stands behind the saddle past every cape:
   from |x| 1.3, y 3.15, z 1.45 outward and back; cloth there hangs on the croup, its end up to 0.45 on `Tail_1`. Metal on the white wings must be
   dark (#6C7A88), pale silver vanishes. Pieces that unfold with a leg get
   `no_ao`. Taken by Gryf Niebios: hip pennants, vanes on the wing's front edge, crescent, swift on the flap, wind rose.
8. Fur and horn (`gryf_dziki.py`): a pelt is one sheet (`mantle`) whose columns are locks: random width, a long point with a short one beside
   it, gaps of three depths, `uv="norm"` so that the hairs run to each point; equal locks with pale rims read as leaves. `ragged` is the same as a
   fringe. `rod` = a bent tube without the twist that `Set.tube` gives a path which climbs past the vertical. The stirrup rises into the rear upper
   corner of the sky set's leaf in a trot: cut that corner (`LEAF` here, gap 0.052, was 0.024). In a gallop the chest folds open beside the shoulder leaf: a breastband 0.28 broad at y 2.35 (middle) to 2.88 (sides) covers it. What stands up behind the wings needs
   |x| > 1.7 and z > 2.15, dark (white plumage behind it). Painted fur: big frayed tufts with pale
   tips (`lay_fur`), hairs weak; strong streaks read as wood splinters, small clean tufts as feathers. Neighbouring locks lean together in twos and
   threes. A flat fan is a line from somewhere: cup it (`CUP`). Dark hide that folds in a gallop goes into the slot `fur` (rough), or it flashes pale.
   Taken by Dziki Gryf: antlers with feather fans at the hips, pelts, claws, wing ties.

### Warg sets (base `warg_baza.py`, boards `lew_board.py`, first set `warg_kosc.py`)

      python -I warg_kosc.py --variant v2 --out DIR [--prev OLD.glb] [--only raw,... | tris | measure | check,sheet,close,rider,player,before,capes,gaps,shoulder,icon] [--fast]

The facts of the animal are in the head of `warg_baza.py`; discs, buckles and `snug` come from `lew_baza.py` (`WargSet(LionSet)`).
1. **The red harness is painted into the body**, it cannot be taken off: `collar`, `apron`, the flaps and `girth` lie over it. `red`
   is its mask, `hidden` the part a rider's camera can see. Keep these four shapes; a set changes their leather only.
2. The flap hangs straight from the flank (`hang`), it does not follow the narrow of the belly: following it gave a pointed corner behind
   the stirrup. Its front part stands 0.055 further out, or apron and girth come through it.
3. **The room behind the saddle** (lowest underside of the three capes, standing and trot): z 1.1: y 3.6 at |x| 1.1, z 1.5: 2.7, z 1.9: 3.1,
   z 2.3: 2.6. Anything on the croup stays below; what is seen past a cape is outside |x| 1.2. `CANTLE` over 0.24 / 3 comes through
   Straznik Lasu's cloak while standing (in the gallop his hem cuts through the saddle and the animal's own rump whatever the set does).
4. The animal's own grey spikes on the withers stand up through any leather: `skin_of` cases them in the set's material (`claws`).
5. What hangs free goes in the set's `NOT_WORN`; hang it on one spot (`rigid`), clear of the chest fur (offset 0.115 or more).
6. The next set: subclass `WargSet`, own `signature` and `styles()` on `base_styles()`; `--only raw,player` shows a shape in two minutes
   without fitting it. Taken by the bone set: rib cage on the croup, horned skull, bone lamellae, tooth strings, beast skull on the flap.
   The base takes about 2400 triangles.
7. Plates on a shoulder: weights by `BoneWarg.sway` (a mix of leg and body that only depends on the plate's place: front half with the leg, rear
   mostly with the body, lower rows a little more). One bind for all turned them as a board, a bind from the skin under each one swung the
   lower rows up through the top one. Nothing of them behind z -1.2: `check` prints the gap to the stirrup, it must stay over 0.05 in every pose.
   A strap ends under the leather, behind its last plate, with the plates' own weights (the skin's weights pull it out in galop1 and 6).
8. The stirrup (`EYE`, `HALF`, `DEEP`, `BOW`) hangs under the ball of the foot, z -0.95..-0.65: only there is the boot clear of the flank, so that
   both arms of the bow show. A set gives the styles `stirrup` and `tread`; dark, never the colour of the shoulder plates.
9. The saddle's painters: `lay_grain` (all big leathers; `tall_collar` for the collar), `lay_panel` (under the calf), `lay_seat_rim`. A figure tooled
   into the flap keeps to x -0.25..0.18 of its canvas: ahead of it lies the panel.
10. The girth has two rows right over the edges of the red strap and a two-sided skin (`girthskin`) on its middle: between other rows its corners tear
   through in galop1 and 2. What `check` still lists as `girth (lokiec obok)` is the forearm folded up past the belly in galop1.
11. Taken by the frost set (`warg_mroz.py`): ice on the haunches and the tail, fur mantle, woven blue cloth with a fur hem, three steel plates a shoulder.
   Reusable from it: `crystal` (faceted, `foot` = grows out of another one), `lock` (a fur lock, 10 triangles), `lay_weave`, `lay_rime`, `icicle`, `drop` (the top of the animal at x, z).
   **What rises beside a cape starts past |x| 1.55** (low, y under 2.8, then straight up): this way it is seen past every cape but Straznik Lasu's. On the tail
   (z over 2.7) things stand upright: leaned back they point at the player's camera and shrink to dots. A pelt on the withers ends at yoke s -0.1 at the sides (knees).
   Two cloths that meet on the spine open a slit over the red harness: sew a strap over it (`strip6`).
   A shoulder plate ends above y 2.45 at z -1.65: lower or further back the toes of the boots go into it in galop2 and 7. `--only gallop,feet` takes the frames from
   `gallop_shots` and `feet` (with `feet_at`, `feet_wide`) of the set's `run`.
12. The shadow set (`warg_cien.py`): what stands beside the rider is free from |x| 1.45 outward at z 1.05-1.35, up to y 5.5: a crescent of two circles
   (`MOON`) clears two of the three capes in every pose. Rays on its back read as ribs from the camera, so its outline stays bare. Its inner half is pale
   and no metal, or it goes dark at dusk. `blade` = a sickle of real thickness between two edges. A sickle over the rump must be under y 2.65 at its
   tip or it comes through the capes. A forged blade (`forge`): six points a ring, `crease` keeps its ridge and spine hard, a dark tang and a ferrule before it, the
   white only on the edge: a white bevel reads as a petal. `clamp` holds the moon (a strap whose weights run from the croup to the saddle). Five big phases or
   two glowing discs on a cantle with horns read as a face. Painters `tag` maps beside the colour ("em", "steel", "keen", "pale", "hem"), `finish` turns them into
   metal and `_emisja.png`, and the GLB carries the emissive map for Studio's importer (SurfaceAppearance.EmissiveMaskContent).
   Taken: crescent moon, sickles, torn veil, crescent shoulder plates, moon phases on the cantle, wolf in a crescent on the flap.
13. Taken by the raider set (`warg_najezdzca.py`): round shield on a chain, sheath of weapons, two files of rump plates, broad war strips. Reusable from it:
   `rag` (a cloth band of two real sides, closed at both ends, no `tube_path`: with one half of its faces turned inward), `chainrun` (real links along a path),
   `fc` (the head's surface for a browplate), `rides` (boards with a rider).

### Drake sets (base `smok_baza.py`, boards `lew_board.py`, first set `smok_obsydian.py`)

      python -I smok_obsydian.py --variant v2 --out DIR [--prev OLD.glb] [--only raw,... | tris | measure | quick,check,sheet,ride,close,rider,player,before,capes,gallop,feet,icon] [--fast]

The facts of the animal are in the head of `smok_baza.py`; bows, seat rim, stirrups and `skin_of` come from `warg_baza.py`, buckles and discs from `lew_baza.py`.
1. **The drake has no wings** and never flies (QuadRigs: "the wingless frost drake"): no wing bones, no glide pose, nothing to test. A storm or
   rider set that wants wings has to bring them as gear.
2. **What shows from behind is the tail**: it falls at 45 degrees toward the camera and no cape reaches past z 2.95. Stand things on it nearly plumb
   (`RIDGE`: lean 0.05-0.2): leaned back they are seen end-on and turn into lumps. Turn them left and right by 0.6 and stand them 0.5 studs apart: their
   points then break the outline of the tail, the only thing that still reads at 35 studs (upright ones 0.4 apart were a dark stripe). (Small blades low on the haunches were dropped in v7: from behind they were specks.)
3. **Dark on dark disappears.** Black blades on black plates over the whole tail (v1, first draft) read as noise; on a strap 0.4 wide, with the ice-white
   spikes left bare beside it, they read at 35 studs. The body is bright blue, spikes white: black, gold, dark red stand out, silver and blue do not.
4. Surfaces: `tl(s, f)` back and tail in one piece *over* the white spikes (s = studs along the spine, `along(s)` = its axis), `cr` croup, `br` barrel,
   `sh` sides, `nk` neck all round, `ch` breast, `fc` face, `tp` the old saddle from above, `limb(sd, front)` shins (each leg has its own place: the
   drake stands in a stride). Weights for the tail: `b_spine`, rigid things on it `L.point_bind(st, p, self.back, 60)`.
5. The base takes the old brown saddle in: the seat lies on it (`tp`), over both lips; both bows stand just outside them. `CANTLE` (rise, lean) up to
   0.26 / 8 clears every cape. On the back, z 1.3-2.2, nothing higher than 0.1 (`SCUTES`): blades there cut Zelazny Lord's cape. The girth covers the old strap and its rings.
6. `reins()`: a ring on each cheek behind the mouth (`REIN["bit"]`: y, z; higher than 4.5 it sits round the eye), a strap along the neck to the pommel;
   head, neck and saddle each move their part.
   `fit` keeps the drawn shape of the pieces in `FIRM` (bows, torc, blades) and moves the rest by 0.08 at most: more bent the breast plate over the torc.
7. A set subclasses `DrakeSet`, writes `signature` and `styles()` on `base_styles(hide, hide_d, hide_l, rub, metal, stitch)`; the drake's hide against
   the set's own colours is the first thing to look at (`--only raw,quick`: six small views without the fit).
8. Reusable from `smok_obsydian.py`: `blade` (a knapped blade, flat facets, two broad halves), `socket`, `lay_flakes` (volcanic glass), `pour` / `lay_mend` /
   `lay_frame` (gold in a crack or on a rim, tagged as metal), `maps` + `finish` (tags "glass" and "gold" into the MR map).
   Taken: obsidian ridge, blades at the hips, torc with two knobs, split chamfron, crown of shards on the flap, shards along the cantle, the mantle of three plates a side (point 13).
 9. Room under the capes over the spine, by `tl`'s s (standing, the lowest of the three capes): 0.2: 1.4, 0.35: 1.0, 0.5: 0.78, 0.65: 0.47, 0.8: 0.27, then 0.95-1.25 the cape lies on the
    hide itself (nothing there but thin leather), free again from 1.5. In the gallop they hang 1.1-1.2 over the whole tail: blades of the ridge stay under that (1.12) up to s 1.8.
 10. A figure on the flap is drawn in the world's (z, y) (`FLAP`, `lay_crown`): the flap's own rows run askew at 40 degrees and tilt anything tooled along them.
 11. After the fit (`ObsidianDrake.fitted`): `clear_torc` bends the ring round the neck's spikes, the flaps swell where an elbow comes up, `lift_out` takes the girth out of the trunk, the
     flaps end under the seat and its rolled rim closes the seam. The girth follows the trunk only (bound to the limbs, too, it tore in the gallop).
 12. Glass reads at 35 studs by a pale lip (`rim`) round a dark face and one gold seam, in shapes of 0.9 studs and more; three seams and a clasp on each of five blades were crumbs.

 13. **A croup of many small plates melts into white dashes at 35 studs.** `ObsidianDrake.mantle` covers it with three broad ones a side (0.55 wide, 1.0-1.7 long), fanned
     from under the cantle, each lapped over the next and lifted along its lower edge; dark at the root, lighter at the point, one gold lip, roughness 0.40 (`satin`:
     polished glass turned each plate into a white blot).
 14. The hull of `tl` runs over the tips of the spikes, up to 0.27 above the hide between them. `low(s, f)` tells how far a plate may sink there without baring one: that is
     what brings the strap and the scutes under Wladca Nocy's cape. Straznik Lasu's cloak hangs into the bare drake itself (52-76 of its triangles cross in every pose):
     whatever covers the croup crosses it, so keep it flat and closed there, nothing upright before s 1.8.
 15. Blades on the haunch: root at f 95-110, sweeping out 0.45 and down, the only place that is free under all three capes in every pose.
 16. `smok_burza.py`: a figure that crosses several lapped plates is a ribbon of its own (`ribbon`), not paint: laid on the plates by rays (`drape`), once more after the
     fit (`relay`), with the weights of the plate under it. A light line reads at 35 studs from half a width of 0.12 on; long strokes broad, the steps aside thin and running
     a little back, or it looks like a pair of legs. A small emissive share (0.6 x colour) keeps it cyan: with 1.0 it burns out white.
 17. Things that stand beside the croup: a knee at |x| 1.74, y 2.55, z 1.20, leaning out by 0.40, clears all three capes in every pose. Stand them on the spine
     (`point_bind(V(CX, 3.4, 1.1), self.back, 60)`): the haunch swings by 39 degrees in the trot; only the foot goes with it, the arm gives (`give`).
     Taken: the bank of cloud with scrolls, the bolt, lightning rods of brass, glass and copper, the torn cloth, the bows wound with copper.
 18. `smok_szron.py`: one closed cloth over croup and tail (`drape`): it lies on the hull of `tl` up to 80 degrees (56 on the tail), then falls plumb to a hem of its own (`WIDE`, `HEM` by s) taken
     from the mean of both sides, because the drake stands in a stride. 0 body-through in every pose with `LEG` 0.8 of the haunch's swing at the hem. Behind the haunches keep it a wide cone
     (`WIDE` 1.17 at s 1.35): drawn in to the tail it folds into itself. What hangs on it (crust, icicles) goes with it after the fit (`follow`, uses `start` from `fit`).
     The export is one-sided: free-hanging cloth needs an inner side of its own (`inner`), the boards alone will not show that it is missing if `two_sided` is set.
 19. At 35 studs that is the clearest shape a drake can wear: a dark kite with a pale rim 0.32 high, seen under all three capes. Clear ice beside the blue hide needs a dark core and pale edges;
     mid-blue ice is lost on it. Taken: frozen caparison with crust and icicles, frost ferns, the wave of ice blades over poll and nape, the fur edge behind the cantle.
     v3: the middle of a dark cloth needs something as large as the rim or it is a black blot in the gallop: three branches (`BOUGHS`, stem 0.06 wide, 1.2-2.0 long) run in from the hem. A rim of one
     width reads as piping: `drift` lets the crust run 0.6-1.5 of its mean, and both the crust (`lay_rime(scatter)`) and the cloth beside it break up into flecks. Behind the cantle Straznik Lasu's
     cape lies on the very back at |x| < 0.35: fur there stays 0.1 lower than beside it and ends by s 0.3.
     A lining needs the cloth's own weights point by point and the same diagonals (`same_split`), else a gallop pushes it out through the cloth in black patches.
 20. `smok_jezdziec.py`: the second drake cape map (saddle's own frame, every pose): behind the cantle nothing hangs in front of z 0.85 at |x| < 0.7 up to y 4.8, so
     the saddle back may rise to 4.35 (`CANTLE` 0.56, 5) and a flat roll (half depth 0.125) fits behind it at z 0.79-1.04; Straznik Lasu's hem touches the roll in the gallop only.
 21. Rims of croup lames end before s 0.92 or after s 1.45. Between them Wladca Nocy's cape lies on the hide: only smooth leather there, no rim, no keel.
     `layered` (after the fit) keeps each lame clear over the next: hidden rows go down, the free edge comes up, its turned-in edge stays and closes the gap.
 22. Past s 1.5 a lame may reach only 78-84 degrees round the tail: further on the rays of `tl` find the thigh and the corners grow into thorns.
     Things slung on the flank stand on the spine (`point_bind`, `back`), foot |x| 1.24, y 2.32, pointing (0.34, 0.40, 0.85). A cheek strap runs behind the eye.
     Taken: oxblood lames with riveted bronze rims, tall saddle back with the blanket roll, quiver of lances, saddlebag, claw-and-ring badge, bridle with half-chamfron.
 23. **Gold that must read as a line at 35 studs is a real bead plus a flat even lip, half a metal** (`lay_lip`, style `bead`, tag "lip": metalness 0.60, roughness 0.44), 0.11-0.12 wide.
     A round painted seam (`lay_frame`) is half shadow and pure metal mirrors the ground: 0.058 of it fell apart into dots.
     Only the outer edges: six equal bright ribs looked like a wasp. The ribs beside the spine are 0.08 wide and a tone darker (`RIB`, `LIP_D`).
 24. White spikes that come up through thin leather get a low flat scale of glass (`thorns`): cheaper than lifting the leather into the longest cape; standing thorns read as clutter.
 25. Black glass at night: a wide dull cold-grey bevel (`lay_chipped`) holds the blades' outline, but under a cape only a faint emissive mask in the gold cracks (`lay_mend(glow=)`) carries to 35 studs.
 26. The upper arms swing across the girth in gallop frames 4-6, 0.3 thick. No place, width, height or weights of the band avoid that (all measured); buckles take the band's weights.
     A parity test calls the overlap of arm and trunk "outside": it reports a false cure.
 27. A blade's two ridges must close toward the point together with its edges (`blade`: m1, m2), or the tip is cut off square. Tail blades 0.75 apart, leaning 0.78 aside, stay three shapes at 35 studs.

### Stag sets (base `jelen_baza.py`, boards `lew_board.py`, first set `jelen_ksiezyc.py`)

      python -I jelen_ksiezyc.py --variant v4 --out DIR [--only raw,... | tris | patches | measure | check,sheet,ride,close,rider,player,capes,gallop,before,icon] [--fast]

The facts of the animal are in the head of `jelen_baza.py`; shells, stirrup, buckles, `snug` and painters come from the warg's base (`StagSet(WargSet)`).
1. The body stands at x 0.14, the rider at x 0: everything is built round `CX`, only the stirrups round 0. The left leather therefore comes from further in.
2. The brown pad, breast strap and buckles belong to the body and are covered (`tack`, `hidden`), the bridle gets a skin of its own shape in the set's leather.
3. Saddle, cantle and pommel are `STIFF`: `settle` must not touch them (it tore the cantle apart), they follow the back through a wide surface bind instead.
   The rear corner of the flap stands 0.16 off: the thigh swings under it in the gallop.
4. What hangs on the antlers takes `b_antler` (Head_2). Free of rider, back and antlers: tines at y 6.5 z -1.4 (top) and y 5.9 z -1.9 (outer), discs up to r 0.56 at |x| 1.5.
   The rider's head hides the middle 1.2 from behind, so the big ones hang outside.
5. A cloth and its lining never share a plane (offset 0.016 at the hem): the quads are not flat and the back shows through as black triangles.
6. What lies on the collar takes the collar's finished weights and its lift, point by point (`fitted`, parts named in `CARRIED`), or the shoulder comes through it.
7. The rear bow stays under y 4.25 and in front of z 0.84: Straznik Lasu's cape hangs there in the gallop (and dips 0.65 into the bare croup by itself). Always
   check him and Wladca Nocy by name, a check with one caped rider missed both. Behind z 1.7 nothing on the spine: Wladca Nocy's cape touches the back there.
8. Scraps of the old brown tack get a skin of their very faces (`patches`, list in `jelen_laty.json`). After any change of the pieces run `--only patches` again.
9. Moons read from behind only as open bright shapes: a dark enamel disc becomes a navy ball at 35 studs.
   Both faces of a moon are equal and engraved (`plate2`); the one toward the front lies in shade and gets more of the emissive map. A dark chamfer holds its outline.
10. Croup under a cape: nothing proud of the cloth before z 1.3 (Straznik Lasu's hem ends there, inside the bare croup), the boss lies flat at z 1.49.
    An ornament on the breast sits in a plate on the leather (crown y 2.9, z -2.70), never in front of it.
   Taken by the moon set: open silver crescents and phases on antler chains, crescent croup cloth with birches, star map on the flap, a sprig of silver leaves,
   moonstone in a crescent.
11. The spring set (`jelen_wiosna.py`): what grows on a cloth (leaves, flowers, twigs, bells) names its `host` and takes the cloth's finished weights and lift in `fitted`,
    leaves point by point, flowers whole. A flower is a cupped rosette of 10-20 triangles with a picture seen from above; it has no back, so on the antlers every other
    spray looks forward. No leaf before q 0.11 at the front edge (it flies off alone), none by the spine behind z 1.5 (Wladca Nocy). A set may keep a list of
    patches of its own (`PATCHES`). Taken by it: cape of leaves, blossom on the antlers, wicker and birch bow, the bough from winter to spring on the flap.
12. The shroud set (`jelen_calun.py`): three tiers of torn cloth over one surface (`on`), nested by the same folds (`fold_at`: mesh and painter read one table).
    Torn hems: shreds three to five columns wide with blunt slanting ends and one deep tear; single points on a pale tier read as feathers. A fall behind the thigh takes
    the thigh's skin (y > 2.1, z > 1.3) and ends above y 2.1. Lanterns hang from the outer tines (y 5.93), glass wider than its leads: two green lights at 35 studs.
    One bright hem only, on the lowest tier: three over one another turn to grey noise at 1x. A green thread along the middle tier (`glow` of `lay_shroud`, in the emissive
    map) keeps the outline at night. `LOW` sets the top as low as the coat allows (0.01 over the spine in the gallop); `seat_strap` puts strap and ribs on the finished cloth.
    `fitted` joins the halves of the first tier along the spine. `yk` past 190 degrees needs f - 360. Taken by it: tiered shroud, grave lanterns, candles on the antlers,
    silver rib yoke, veil over the brow.
