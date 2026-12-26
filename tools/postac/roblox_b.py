"""Body B and its outfits for Roblox (postac integration R02, 2026-12-16; owner: B v3 and four outfits, all 100).

Turns the accepted Blender work into what Studio imports and the game reads:

1. Body B (tools/postac/cialo_b.py v3) as an R15 body like Roblox's own template (BlockyCharacter.fbx): the armature,
   `<Part>_Geo` meshes (one bone each), `<Part>_OuterCage` (the part's WrapTarget cage) and `<Name>_Att` markers. The
   cages are Roblox's block body cages (topology and UVs of the template, so layered clothing matches them through the
   UVs) moved onto body B: each point mapped from the block part's box to body B's part (along the limb between its
   joints) and then onto body B's surface, 0.03 out. The head stays the template's block head (faces and hair), with
   its own cage. The base clothes (shirt, trousers, boots) are a small colour atlas; the skin cells are transparent, so
   the part's Color (the look's skin) shows through (SurfaceAppearance AlphaMode Overlay or a MeshPart texture).
2. Every outfit (its own script's GLB, rebuilt on body B v3: tools/postac/stroje/*.py) as layered clothing: one FBX
   per layer (the R15 armature, the skinned layer, `<name>_InnerCage` / `_OuterCage`, `BodyFront_Att`), bottom to top;
   the first layer's inner cage is body B's cage (the clothing template's topology), each next one's the outer cage of
   the one under it (lclib.fit_outer). A loose layer (OUTFITS[..]["loose"]: the capes, Studio R02: the Forest Warden's
   cape out of its cage ballooned on a wider figure) gets the legs' outer cage as Roblox's skirt example (two halves
   of a ring round the hem) and pushes until every point lies inside (fit_layer); the report counts the points out of
   the outer cage by winding number. Bones Roblox does not know (the capes' `Cape`) go to UpperTorso. Rigid pieces
   (the Dawn Priest's halo) are no layer: they and every layer cut by body part (the previews' stand-ins, a figure no
   layered clothing fits on) go into one static FBX per outfit, `kb_<outfit>`, with the __ref / __up / __fwd markers.
3. `src/shared/Data/OutfitsB.luau` (generated): body B's parts at rest (centre and size, Roblox axes), the rig and
   accessory attachments of every part (for an import that made none), and each outfit's layers, pieces and lights.

Roblox axes in the generated data: X = the figure's right, Y up, -Z its front (Blender: -X, Z, Y). The templates are
Roblox's files: never in the repo, nor anything made from their meshes (the head, the cages): the output goes to the
package folder only.

CLI (bpy 5.3.1 as a module, Python 3.13):
    python -I tools/postac/roblox_b.py --templates DIR --src DIR --out DIR [--data src/shared/Data/OutfitsB.luau]
`--src` holds the outfits' builds (<id>/<files> of OUTFITS below, made by their scripts on body B v3, no renders):
    straznik_bramy.py --variant v3 --only glb, straznik_lasu.py --variant v3 --only glb,
    astrolog.py --variant v4 --no-render, kaplan_switu.py --variant v4 --no-render
R03 (2026-12-16): rycerz_zmierzchu.py --variant v5, mag_szronu.py --variant v4, zakon_lampy.py --variant v5,
lowca_nocy.py --variant v3 (or their GLB and maps from art/zespol/postac/<id>/ on the round's branches), built with
`--only rycerz_zmierzchu,mag_szronu,zakon_lampy,lowca_nocy`: the data file keeps the entries of the outfits not built.
Rigid pieces on a bone of their own (a lantern, scarf ends) swing in the game (OUTFITS[..]["swing"]).
R04 (2026-12-16): najemnik_polnocy.py --variant v6, popielny_arcymag.py --variant v4, wyrocznia.py --variant v4,
wydmowy_biegacz.py --variant v3 (GLB and maps from art/zespol/postac/<id>/ on the round's branches), built with
`--only najemnik_polnocy,popielny_arcymag,wyrocznia,wydmowy_biegacz`.
R05 (2026-12-17): zelazny_lord.py --variant v3, uczen_akademii.py --variant v2, tropiciel.py --variant v3,
pielgrzym.py --variant v7 (GLB and maps from art/zespol/postac/<id>/ on the round's branches; the Pilgrim's normal and
MR maps from the round's renders), built with `--only zelazny_lord,uczen_akademii,tropiciel,pielgrzym`.
R06 (2026-12-23): mieszczanin.py --variant v3, szlachcic.py --variant v3, wedrowiec.py --variant v4,
zimowe_swieto.py --variant v5 (GLB and maps from the round's renders, <round>/<id>/), built with
`--only mieszczanin,szlachcic,wedrowiec,zimowe_swieto`.
R10 (2026-12-23), the four class outfits every character starts in (Data/ClassLooks `bodyB`): baza_wojownik.py,
baza_mag.py and baza_kaplan.py --variant v5, baza_lowca.py --variant v3 (GLB and maps from the round's renders), built
with `--only baza_wojownik,baza_mag,baza_kaplan,baza_lowca`.
R11 (2026-12-23), three older skins remade (their ids stay, Data/Cosmetics `bodyB`): pan_choragwi.py --variant v3,
pogromca.py --variant v3, straz_switu.py --variant v4, built with `--only pan_choragwi,pogromca,straz_switu`.
R12 (2026-12-23), three more: wilcza_skora.py --variant v4, czarnoksieznik.py --variant v3, gwiezdny_mag.py --variant v3,
built with `--only wilcza_skora,czarnoksieznik,gwiezdny_mag`.
R13 (2026-12-23), three more: druid_jesieni.py, cien.py and hrabia.py, all --variant v3, built with
`--only druid_jesieni,cien,hrabia`.
R14 (2026-12-23), two more: wladca_nocy.py and wedrowiec_zmierzchu.py, both --variant v3, built with
`--only wladca_nocy,wedrowiec_zmierzchu`.
R15 (2026-12-24), one more: gwiezdna_suknia.py --variant v7, built with `--only gwiezdna_suknia`.
K02 (2026-12-26), eight women's outfits: zelazna_pani.py v3, tarczowniczka.py v4, wiedzma_ksiezyca.py v4,
strazniczka_plomienia.py v4, lowczyni_jelenia.py v3, mieszczka.py v3, dama_dworu.py v3 and pani_nocy.py v3, built with
`--only` those eight; their woman's cut: roblox_k.py.
"""

import itertools
import json
import math
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "layered"))
sys.path.insert(0, HERE)

import bpy  # noqa: E402,I001 (first: bpy as a module brings bmesh and mathutils)
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402

CAGE_GAP = 0.03  # body cage over body B's surface
LAYER_GAP = 0.02  # an outer cage over its layer
LAYER_LIMIT = 4000  # Roblox: triangles of one layered accessory

# ---------------------------------------------------------------------------------------------------------------
# the outfits (the owner's acceptance 2026-12-16; class and names: docs/zespol/postac/KARTA.md)

OUTFITS = {
    "straznik_bramy": {
        "glb": "v3_straznik_bramy.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_atlas_normal.png"},
        "layers": ["Koszula", "Spodnie", "Przeszywanica", "Buty", "Pas", "Naramiennik", "Karwasze", "Szal",
                   "Peleryna"],
        "loose": ["Peleryna"],
        "rigid": [],
    },
    "astrolog": {
        "glb": "v4_astrolog.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Tunika", "L2_Szata", "L3_Wierzch", "L4_Pas", "L5_Ozdoby", "L6_Buty"],
        "rigid": [],
        # art/zespol/postac/astrolog/WPISY.md v4: the astrolabe's crystal (Blender coordinates)
        "glow": {"at": (0.0, -0.79, 1.10), "part": "UpperTorso", "color": "#FFB35C", "light": "#FFAD52",
                 "size": 0.16, "range": 4.0, "brightness": 1.5},
    },
    "kaplan_switu": {
        "glb": "v4_kaplan_switu.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Alba", "L2_Szata", "L3_Wierzch", "L4_Pas", "L5_Ozdoby", "L6_Buty"],
        # the halo: a rigid accessory on the back (art/zespol/postac/kaplan_switu/WPISY.md), its glow on its boss:
        # `front` past the boss's farthest point from the head (Studio R02: at the halo's middle it hid in the boss)
        "rigid": ["L5_Aureola"],
        "glow": {"at": "L5_Aureola", "front": 0.04, "part": "UpperTorso", "color": "#FFB35C", "light": "#FFBE6E",
                 "size": 0.2, "range": 6.0, "brightness": 1.2},
    },
    "straznik_lasu": {
        "glb": "v3_straznik_lasu.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_atlas_normal.png", "metal": "v3_metal.png",
                 "rough": "v3_rough.png"},
        "layers": ["Koszula", "Spodnie", "Kaftan", "Kubrak", "Buty", "Pas", "Karwasze", "Peleryna", "Kolczan"],
        "loose": ["Peleryna", "Kolczan"],
        "rigid": [],
        # the cape's hood lies down on the back (Studio R02): the hair is drawn
        "hood": False,
    },
    # postac R03 (owner 2026-12-16, all 100). `fit` "strict": the close layers' cages keep each leg's points on its
    # side of the middle plane and push until every point is inside (R02's layers keep their old fit). `extract`: a
    # rigid piece cut out of a layer (the faces on the given bones). `swing`: a rigid piece on a bone of its own
    # (non-R15) swings round `hinge` (the bone's head, or "top": the middle of the piece's top) with the character's
    # motion (Controllers/ClothController: `amp` of Config.Cloth's pitch, at most `most` radians).
    "rycerz_zmierzchu": {
        "glb": "v5_rycerz_zmierzchu.glb",
        "maps": {"color": "v5_atlas.png", "normal": "v5_normal.png", "mr": "v5_mr.png"},
        # L3_Plyty and L3_Rece stay two layers (together 4230 > 4000, WPISY v5)
        "layers": ["L1_Kolczuga", "L2_Tabard", "L3_Plyty", "L3_Rece", "L4_Pas", "L5_Ozdoby", "L6_Buty",
                   "L5_Peleryna"],
        "loose": ["L5_Peleryna"],
        "fit": "strict",
        # the order's lantern hangs on the cape's inner edge at the shoulder blade (Cape1 in the GLB); the cape is
        # layered (no bones of its own in Roblox), so the lantern swings a little round its hook by itself
        "extract": {"L5_Latarnia": {"from": "L5_Ozdoby", "bones": ["Cape1"]}},
        "rigid": ["L5_Latarnia"],
        "swing": {"Cape1": {"hinge": "top", "amp": 0.7, "most": 0.35}},
        # WPISY v5: Neon r 0.24 h 0.5 #FFD08A in the glass, PointLight range 9, brightness 1.3
        "glows": [{"at": (-0.25, 0.93, 0.98), "part": "UpperTorso", "swing": "Cape1", "color": "#FFD08A",
                   "light": "#FFD08A", "size": 0.42, "range": 9.0, "brightness": 1.3}],
    },
    "mag_szronu": {
        "glb": "v4_mag_szronu.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Spodnia", "L2_Szata", "L3_Plaszcz", "L4_Pas", "L5_Ozdoby", "L6_Buty"],
        "fit": "strict",
        # the shoulder plates and their ice crystals: rigid (fixed weights in the GLB)
        "rigid": ["L5_Krysztaly"],
        # WPISY v4: in the biggest crystal of each cluster, 0.35 over the plate and 0.12 out, Brightness 0.7 both;
        # R05 (Studio): the pale #BFE8FF Neon read as white dots under bloom: a saturated blue, smaller
        "glows": [
            {"at": (1.05, 0.05, 2.16), "part": "UpperTorso", "color": "#4FB6FF", "light": "#9FD8FF", "size": 0.11,
             "range": 6.0, "brightness": 0.7},
            {"at": (-1.05, 0.05, 2.16), "part": "UpperTorso", "color": "#4FB6FF", "light": "#9FD8FF", "size": 0.11,
             "range": 6.0, "brightness": 0.7},
        ],
    },
    "zakon_lampy": {
        "glb": "v5_zakon_lampy.glb",
        "maps": {"color": "v5_atlas.png", "normal": "v5_normal.png", "mr": "v5_mr.png"},
        "layers": ["L1_Przeszywanica", "L2_Kolczuga", "L3_Komza", "L4_Pas", "L5_Zbroja", "L5_Ozdoby", "L6_Buty"],
        "fit": "strict",
        # the crook staff along the back (UpperTorso) and its lantern on the bone `Lantern` (the hook's bottom)
        "rigid": ["L5_Drzewce", "L5_Latarnia"],
        # WPISY: walk 14 deg back, run 30 (Config.Cloth.pitch 0.32 at full run)
        "swing": {"Lantern": {"amp": 1.6, "most": 0.6}},
        # the flame ~0.41 over the lantern's floor (WPISY v5), Range 10, Brightness 1.6
        "glows": [{"at": {"piece": "Lantern", "up": 0.41}, "part": "UpperTorso", "swing": "Lantern",
                   "color": "#FFB35C", "light": "#FFB25C", "size": 0.22, "range": 10.0, "brightness": 1.6}],
        # the hood lies down on the back: the hair is drawn
        "hood": False,
    },
    "lowca_nocy": {
        "glb": "v3_lowca_nocy.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_atlas_normal.png", "metal": "v3_metal.png",
                 "rough": "v3_rough.png"},
        "layers": ["Koszula", "Spodnie", "Kaftan", "Kubrak", "Buty", "Pas", "Karwasze", "Peleryna"],
        "loose": ["Peleryna"],
        "fit": "strict",
        # the crossbow on the back (UpperTorso only) and the face scarf (Head) with its two loose ends on
        # ScarfTailL / ScarfTailR: rigid, the ends tilt back with the speed (WPISY v3: walk ~15, run ~38, at most 40)
        "rigid": ["Kusza", "Chusta"],
        "swing": {"ScarfTailL": {"amp": 1.6, "most": 0.7}, "ScarfTailR": {"amp": 1.7, "most": 0.7}},
    },
    # postac R04 (owner 2026-12-16, all 100). `extract` with `box` (Blender coordinates): the connected pieces of the
    # layer lying wholly inside it (a piece weighted like its layer, so no bone tells it apart). `pin`: a rigid piece
    # kept whole on one body part (else it is cut by its bones' parts). A glow with `light` None: Neon only.
    # `cage_skip` (najemnik-fix): a box of the layer's pieces left out of its outer cage's fit (the report's
    # poza_klatka counts the rest).
    "najemnik_polnocy": {
        "glb": "v6_najemnik_polnocy.glb",
        "maps": {"color": "v6_atlas.png", "normal": "v6_normal.png", "mr": "v6_mr.png"},
        "layers": ["L1_Spodnia", "L2_Lamelka", "L3_Plaszcz", "L4_Pas", "L5_Ozdoby", "L6_Buty"],
        "loose": ["L3_Plaszcz"],
        "fit": "strict",
        # The wolf pelt's head and its ears stay in L3_Plaszcz with the fur collar they lie on (owner, after R04: as a
        # rigid piece, L3_Leb cut out with a box, it stood off the collar in the game: the rigid piece grows with
        # UpperTorso's size from the part's centre, the layer follows its cage, so any body slider opened a gap).
        # `cage_skip`: the layer's pieces wholly inside the box are left out of its outer cage's fit (nothing above
        # wraps over them: the ears would blow the head's cage up ~1.2), so the cage and the layers above stay R04's.
        # The hatchet and the knife stay in L4_Pas (fixed torso weights, inside its cage: the report's poza_klatka).
        "cage_skip": {"L3_Plaszcz": ((-0.5, 0.66, 1.58), (0.5, 1.25, 2.95))},
        "rigid": [],
    },
    "popielny_arcymag": {
        "glb": "v4_popielny_arcymag.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Spodnia", "L2_Szata", "L3_Plaszcz", "L4_Pas", "L5_Ozdoby", "L6_Buty"],
        "fit": "strict",
        # the bone mask with its horns: rigid on the head (Head weights only); the crown of the head is bare, so
        # all of the hair is drawn (2026-12-25); what the high collar has no room for: Data/HeadB.OUTFIT_STYLES
        "rigid": ["L5_Maska"],
        "hair": "all",
        # WPISY v4: two Neon embers, no PointLight: the pendant's coal (r 0.07) and the book's stone (r 0.08; the
        # positions from popielny_arcymag.py's K.CFG["neon"]); the book swings with the skirt (61% RightUpperLeg,
        # 30% LowerTorso), so its stone goes on the thigh
        "glows": [
            {"at": (0.40, -0.615, 1.27), "part": "UpperTorso", "color": "#FF8A3C", "light": None, "size": 0.14,
             "range": 0.0, "brightness": 0.0},
            {"at": (-1.429, 0.666, -0.987), "part": "RightUpperLeg", "color": "#FF8A3C", "light": None,
             "size": 0.16, "range": 0.0, "brightness": 0.0},
        ],
    },
    "wyrocznia": {
        "glb": "v4_wyrocznia.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Spodnia", "L2_Szata", "L3_Szal", "L4_Pas", "L5_Ozdoby", "L6_Welony", "L7_Sandaly"],
        # the veils down the back: their bone chain Cape -> Cape2 -> Cape3 goes to UpperTorso (layered clothing has
        # no bones of its own: one board with the torso, like the other capes)
        "loose": ["L6_Welony"],
        "fit": "strict",
        # the cap with the diadem: rigid on the head; it and the veil-hood cover the hair
        "rigid": ["L5_Glowa"],
        "hood": True,
    },
    "wydmowy_biegacz": {
        "glb": "v3_wydmowy_biegacz.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_atlas_normal.png", "metal": "v3_metal.png",
                 "rough": "v3_rough.png"},
        "layers": ["Spodnie", "Kaftan", "Kamizelka", "Buty", "Pas", "Szarfy"],
        # the sash ends on the bone Cape (-> UpperTorso)
        "loose": ["Szarfy"],
        "fit": "strict",
        # the turban (Head) with its long tail on TurbanTailL, and the bow across the back kept whole on UpperTorso
        "rigid": ["Zawoj", "Luk"],
        "pin": {"Luk": "UpperTorso"},
        # WPISY v3: the tail back with the speed, walk +7, run +29 deg, at most ~40 from the back
        "swing": {"TurbanTailL": {"amp": 1.6, "most": 0.7}},
        "hood": True,
    },
    # postac R05 (owner 2026-12-17, all 100). `swing` with `with`: a bone chain swinging as one rigid piece.
    "zelazny_lord": {
        "glb": "v3_zelazny_lord.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Kolczuga", "L2_Szata", "L3_Napiersnik", "L3_Naramienniki", "L3_Rece", "L4_Pas", "L5_Ozdoby",
                   "L6_Buty", "L5_Peleryna"],
        # the cape on Cape1..Cape4 (-> UpperTorso): one board with the torso, like the other capes
        "loose": ["L5_Peleryna"],
        "fit": "strict",
        # the horned crown helm: rigid on the head (Head weights only), it hides the hair (WPISY v3)
        "rigid": ["L7_Helm"],
        "hood": True,
    },
    "uczen_akademii": {
        "glb": "v2_uczen_akademii.glb",
        "maps": {"color": "v2_atlas.png", "normal": "v2_normal.png", "mr": "v2_mr.png"},
        "layers": ["L1_Spodnia", "L2_Szata", "L3_Plaszcz", "L4_Pas", "L5_Ozdoby", "L6_Buty"],
        "fit": "strict",
        # the quill behind the right ear: rigid on the head (Head weights only); the scroll bag fanning over the left
        # shoulder (in L4_Pas, all UpperTorso) went 0.08 out of the belt's cage: cut out whole as a rigid piece
        "extract": {"L4_Torba": {"from": "L4_Pas", "box": ((-0.15, 0.55, 0.35), (1.6, 1.6, 3.25))}},
        "rigid": ["L5_Pioro", "L4_Torba"],
        "pin": {"L4_Torba": "UpperTorso"},
    },
    "tropiciel": {
        "glb": "v3_tropiciel.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_atlas_normal.png", "metal": "v3_metal.png",
                 "rough": "v3_rough.png"},
        "layers": ["Koszula", "Spodnie", "Kaftan", "Kubrak", "Buty", "Pas", "Karwasze", "Peleryna"],
        "loose": ["Peleryna"],
        "fit": "strict",
        # the quiver with its fletchings went 0.13 out of its cage as a layer: rigid (WPISY v3: quiver 100%
        # UpperTorso, the rope coil at the hip 100% LowerTorso; its strap is in Pas)
        "rigid": ["Kolczan"],
    },
    "pielgrzym": {
        "glb": "v7_pielgrzym.glb",
        "maps": {"color": "v7_atlas.png", "normal": "v7_normal.png", "mr": "v7_mr.png"},
        "layers": ["L1_Spodnia", "L2_Habit", "L3_Pas", "L4_Torba", "L5_Ozdoby", "L6_Kaptur", "L7_Sandaly"],
        "fit": "strict",
        # the hood thrown back (head bare, the hair drawn); its tail on HoodTail -> HoodTailEnd cut out of the hood
        # as one rigid piece swinging round HoodTail's hinge under the hood bag's tip (WPISY v7: walk 9+8, run 24+16
        # deg); the staff with the gourd rigid on UpperTorso
        "extract": {"L6_Ogon": {"from": "L6_Kaptur", "bones": ["HoodTail", "HoodTailEnd"]}},
        "rigid": ["L5_Kij", "L6_Ogon"],
        "swing": {"HoodTail": {"with": ["HoodTailEnd"], "amp": 1.6, "most": 0.6}},
    },
    # postac R06 (owner 2026-12-23, all 100): the outfits every class may wear.
    "mieszczanin": {
        "glb": "v3_mieszczanin.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L2_Kamizelka", "L3_Fartuch", "L4_Pas", "L5_Ozdoby", "L6_Buty"],
        "fit": "strict",
        # the beret with its net and feathers: rigid on the head; the net covers the nape, so the hair is not drawn
        "rigid": ["L7_Beret"],
        "hood": True,
    },
    "szlachcic": {
        "glb": "v3_szlachcic.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L2_Dublet", "L3_Bufy", "L4_Kolnierz", "L5_Pas", "L6_Ozdoby", "L7_Buty"],
        "fit": "strict",
        "rigid": [],
    },
    "wedrowiec": {
        "glb": "v4_wedrowiec.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Spodnia", "L2_Kamizelka", "L3_Plaszcz", "L4_Peleryna", "L5_Bagaz", "L7_Buty"],
        "loose": ["L3_Plaszcz", "L4_Peleryna"],
        "fit": "strict",
        # the felt hat sits 0.05 over the skull: rigid on the head, it hides the hair
        "rigid": ["L6_Kapelusz"],
        "hood": True,
    },
    "zimowe_swieto": {
        "glb": "v5_zimowe_swieto.glb",
        "maps": {"color": "v5_atlas.png", "normal": "v5_normal.png", "mr": "v5_mr.png"},
        "layers": ["L1_Spodnia", "L2_Kaftan", "L3_Plaszcz", "L4_Pas", "L5_Szal", "L6_Rekawice", "L7_Buty"],
        "loose": ["L3_Plaszcz"],
        "fit": "strict",
        "rigid": [],
        # WPISY v5: the garland's three upper bulbs lit, Neon only (positions and sizes: v5_pomiary.json `neon`)
        "glows": [
            {"at": (0.547, -0.618, 1.078), "part": "UpperTorso", "color": "#FFA23C", "light": None, "size": 0.145,
             "range": 0.0, "brightness": 0.0},
            {"at": (0.86, -0.525, 1.291), "part": "UpperTorso", "color": "#FFA23C", "light": None, "size": 0.179,
             "range": 0.0, "brightness": 0.0},
            {"at": (0.784, 0.934, 1.154), "part": "UpperTorso", "color": "#FFA23C", "light": None, "size": 0.204,
             "range": 0.0, "brightness": 0.0},
        ],
    },
    # postac R10 (owner 2026-12-23, all 100): the class outfits, worn without a cosmetic. Head bare, the hair drawn.
    "baza_wojownik": {
        "glb": "v5_baza_wojownik.glb",
        "maps": {"color": "v5_atlas.png", "normal": "v5_normal.png", "mr": "v5_mr.png"},
        "layers": ["L1_Przeszywanica", "L2_Spodnie", "L3_Napiersnik", "L3_Naramiennik", "L4_Pas", "L5_Karwasze",
                   "L5_Peleryna", "L6_Buty"],
        "loose": ["L5_Peleryna"],
        "fit": "strict",
        "hair": "all",
        "rigid": [],
    },
    "baza_mag": {
        "glb": "v5_baza_mag.glb",
        "maps": {"color": "v5_atlas.png", "normal": "v5_normal.png", "mr": "v5_mr.png"},
        "layers": ["L1_Spodnia", "L2_Szata", "L3_Kolnierz", "L4_Szarfa", "L5_Pas", "L6_Buty"],
        "fit": "strict",
        "hair": "all",
        # the sash's end behind on SashTail -> SashEnd (WPISY: run 27+38 deg): one rigid piece round SashTail's hinge;
        # as one piece the boot touches it in the run at 34 deg and clears it at 42 (0.75 rad)
        "extract": {"L7_SzarfaKoniec": {"from": "L4_Szarfa", "bones": ["SashTail", "SashEnd"]}},
        "rigid": ["L7_SzarfaKoniec"],
        "swing": {"SashTail": {"with": ["SashEnd"], "amp": 2.3, "most": 0.75}},
    },
    "baza_kaplan": {
        "glb": "v5_baza_kaplan.glb",
        "maps": {"color": "v5_atlas.png", "normal": "v5_normal.png", "mr": "v5_mr.png"},
        "layers": ["L1_Tunika", "L2_Szata", "L3_Pelerynka", "L4_Stula", "L5_Pas", "L6_Sandaly"],
        "fit": "strict",
        "hair": "all",
        "rigid": [],
    },
    "baza_lowca": {
        "glb": "v3_baza_lowca.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_atlas_normal.png", "metal": "v3_metal.png",
                 "rough": "v3_rough.png"},
        "layers": ["Koszula", "Spodnie", "Kaftan", "Buty", "Pas", "Karwasze", "Peleryna"],
        "loose": ["Peleryna"],
        "fit": "strict",
        "hair": "all",
        "rigid": ["Kolczan"],  # the hip quiver, 100% LowerTorso
    },
    # postac R11 (owner 2026-12-23, all 100): the older skins outfit_warrior_bannerlord, outfit_cleric_inquisitor and
    # outfit_cleric_dawnguard on body B.
    "pan_choragwi": {
        "glb": "v3_pan_choragwi.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spod", "L2_Napiersnik", "L3_Naramienniki", "L3_Rece", "L4_Tabard", "L5_Pas", "L6_Buty",
                   "L5_Peleryna"],
        "loose": ["L5_Peleryna"],
        "fit": "strict",
        "hair": "all",
        # the pole with its bucket and crossbar on UpperTorso; the cloth with its loops and tassels one piece on the
        # bone Banner, swinging from the bar (WPISY: walk 9, run 24 deg)
        "rigid": ["L7_Choragiew"],
        "swing": {"Banner": {"amp": 1.3, "most": 0.45}},
    },
    "pogromca": {
        "glb": "v3_pogromca.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnie", "L2_Plaszcz", "L3_Pancerz", "L4_Pas", "L6_Buty", "L5_Peleryna"],
        "loose": ["L2_Plaszcz", "L5_Peleryna"],
        "fit": "strict",
        # the hat: rigid on the head; the hair below the brim shows (`low`), an old hairstyle without a cut is hidden
        "rigid": ["L7_Kapelusz"],
        "hood": True,
        "hair": "low",
    },
    "straz_switu": {
        "glb": "v4_straz_switu.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Spodnia", "L2_Tunika", "L3_Kolczuga", "L4_Zbroja", "L6_Pas", "L7_Buty"],
        "fit": "strict",
        "hair": "all",
        # the feather wings: rigid, UpperTorso only
        "rigid": ["L5_Skrzydla"],
    },
    # postac R12 (owner 2026-12-23, all 100): outfit_hunter_wolfpelt, outfit_mage_warlock and outfit_lc_wizard_star on
    # body B.
    "wilcza_skora": {
        "glb": "v4_wilcza_skora.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Spodnia", "L2_Kamizela", "L9_Buty", "L8_Rece", "L7_Pas", "L3_Skora", "L4_Leb"],
        # the pelt with its paws; the wolf's head comes with the hind legs, which hang by the thighs
        "loose": ["L3_Skora", "L4_Leb"],
        "fit": "strict",
        "hair": "all",
        "rigid": ["L5_Ogon", "L6_Kolczan"],
        # the tail in two pieces, the end with the root (WPISY: at most 27 deg)
        "swing": {"Tail": {"with": ["TailEnd"], "amp": 1.1, "most": 0.47}},
    },
    "czarnoksieznik": {
        "glb": "v3_czarnoksieznik.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L2_Szata", "L7_Buty", "L6_Pas", "L4_Piora", "L5_Peleryna"],
        "loose": ["L5_Peleryna"],
        "fit": "strict",
        "hair": "all",
        # the collar of crooked thorns: UpperTorso only
        "rigid": ["L3_Ciernie"],
    },
    "gwiezdny_mag": {
        "glb": "v3_gwiezdny_mag.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L2_Szata", "L3_Kolnierz", "L5_Pas", "L6_Buty"],
        "loose": ["L2_Szata"],
        "fit": "strict",
        # the hat: rigid on the head; the hair below the brim shows (`low`), an old hairstyle without a cut is hidden
        "rigid": ["L7_Kapelusz"],
        "hood": True,
        "hair": "low",
    },
    # postac R13 (owner 2026-12-23, all 100): outfit_mage_autumn, outfit_lc_shade_night and outfit_lc_tailcoat_count on
    # body B.
    "druid_jesieni": {
        "glb": "v3_druid_jesieni.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L2_Szata", "L6_Buty", "L5_Pas", "L3_Liscie", "L4_Barki"],
        "loose": ["L2_Szata", "L3_Liscie"],
        "fit": "strict",
        "hair": "all",
        "rigid": [],
    },
    "cien": {
        "glb": "v3_cien.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L2_Kurta", "L7_Owijki", "L5_Pasy", "L6_Pas", "L4_Szal"],
        "loose": ["L2_Kurta"],
        "fit": "strict",
        # the hood: rigid on the head, no hair under it; the scarf's two ends hang from the knot, each one piece (they
        # swing little: a weapon on the back starts 0.1 behind them)
        "extract": {"L4_KoniecL": {"from": "L4_Szal", "bones": ["SzalL1", "SzalL2", "SzalL3"]},
                    "L4_KoniecR": {"from": "L4_Szal", "bones": ["SzalR1", "SzalR2", "SzalR3"]}},
        "rigid": ["L3_Kaptur", "L4_KoniecL", "L4_KoniecR"],
        "swing": {"SzalL1": {"with": ["SzalL2", "SzalL3"], "amp": 0.75, "most": 0.34},
                  "SzalR1": {"with": ["SzalR2", "SzalR3"], "amp": 0.85, "most": 0.36}},
        "hood": True,
        "hair": "none",
    },
    "hrabia": {
        "glb": "v3_hrabia.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnie", "L2_Kamizelka", "L3_Frak", "L5_Buty", "L4_Poly"],
        "loose": ["L4_Poly"],
        "fit": "strict",
        "hair": "all",
        "rigid": [],
    },
    # postac R14 (owner 2026-12-23, both 100): outfit_lc_nightlord_black and outfit_lc_wanderer_indigo on body B.
    "wladca_nocy": {
        "glb": "v3_wladca_nocy.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnie", "L6_Buty", "L2_Mundur", "L5_Ozdoby", "L3_Peleryna"],
        "loose": ["L3_Peleryna"],
        "fit": "strict",
        "rigid": ["L4_Kolnierz"],  # the high collar never bends; the hair it has no room for: Data/HeadB.OUTFIT_STYLES
        "hair": "all",
    },
    "wedrowiec_zmierzchu": {
        "glb": "v3_wedrowiec_zmierzchu.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L7_Nogi", "L2_Szata", "L3_Kamizela", "L4_Szarfa", "L9_Drobiazgi"],
        "loose": ["L2_Szata", "L3_Kamizela"],
        "fit": "strict",
        # the straw hat is rigid on the head, the rolled mat on the back; the sash's hanging ends are one swinging piece
        "rigid": ["L6_Mata", "L8_Kapelusz", "L5_Konce"],
        "swing": {"PasTail": {"with": ["PasTailEnd"], "amp": 0.8, "most": 0.36}},
        "hood": True,
        "hair": "low",
    },
    # postac R15 (owner 2026-12-24)
    "gwiezdna_suknia": {
        "glb": "v7_gwiezdna_suknia.glb",
        "maps": {"color": "v7_atlas.png", "normal": "v7_normal.png", "mr": "v7_mr.png"},
        # the corset over the train: its bow and the back of its belt lie on it
        "layers": ["L1_Spodnie", "L6_Buty", "L2_Stanik", "L3_Spodnica", "L4_Tren", "L5_Gorset"],
        # the train on Cape1..Cape3, like the back of the skirt and the bow (-> UpperTorso)
        "loose": ["L4_Tren"],
        "fit": "strict",
        "rigid": [],
        "hair": "all",
    },
    # postac K02 (owner 2026-12-25): eight outfits only a woman wears. Made and skinned on body B like the rest, so the man's
    # files carry their maps (Studio copies them onto the woman's cut); swapped hairstyles: Data/HeadB.OUTFIT_STYLES.
    "zelazna_pani": {
        "glb": "v3_zelazna_pani.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spod", "L6_Nogi", "L2_Plyta", "L3_Spodnica", "L7_Ozdoby", "L4_Peleryna"],
        # the cape on Cape1..Cape3 (-> UpperTorso)
        "loose": ["L4_Peleryna"],
        "fit": "strict",
        # the gate of forged petals on UpperTorso, the diadem on the head, over the hair
        "rigid": ["L5_Kolnierz", "L8_Diadem"],
        "hair": "all",
    },
    "tarczowniczka": {
        "glb": "v4_tarczowniczka.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Spodnia", "L7_Buty", "L2_Tunika", "L3_Kolczuga", "L4_Zbroja", "L6_Pas", "L5_Plaszcz"],
        # the cloak with the folded raven wings
        "loose": ["L5_Plaszcz"],
        "fit": "strict",
        "rigid": ["L8_Opaska"],
        "hair": "all",
    },
    "wiedzma_ksiezyca": {
        "glb": "v4_wiedzma_ksiezyca.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        "layers": ["L1_Spodnia", "L2_Suknia", "L6_Buty", "L5_Pas", "L3_Szal"],
        "loose": ["L2_Suknia", "L3_Szal"],
        "fit": "strict",
        # the hat, the hair below its brim shows; three silver moons on strings swing from its bent tip
        "rigid": ["L7_Kapelusz"],
        "swing": {"MoonChain": {"amp": 1.3, "most": 0.5}},
        "hair": "low",
    },
    "strazniczka_plomienia": {
        "glb": "v4_strazniczka_plomienia.glb",
        "maps": {"color": "v4_atlas.png", "normal": "v4_normal.png", "mr": "v4_mr.png"},
        # the mantle hangs over the belt, the gorget lies on its upper edge
        "layers": ["L1_Spodnie", "L6_Buty", "L2_Suknia", "L3_Spodnica", "L5_Pas", "L4_Plaszcz", "L5_Napiersnik"],
        "loose": ["L4_Plaszcz"],
        "fit": "strict",
        "rigid": ["L5_Czary", "L7_Diadem"],
        "hair": "all",
    },
    "lowczyni_jelenia": {
        "glb": "v3_lowczyni_jelenia.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L2_Kaftan", "L3_Spodnica", "L4_Skora", "L5_Pas", "L6_Buty", "L7_Rece"],
        "loose": ["L3_Spodnica", "L4_Skora"],
        "fit": "strict",
        # the wreath with the antlers lies on the hair
        "rigid": ["L8_Wieniec"],
        "hair": "all",
    },
    "mieszczka": {
        "glb": "v3_mieszczka.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Koszula", "L2_Suknia", "L3_Chusta", "L4_Fartuch", "L6_Buty"],
        "fit": "strict",
        # the wrist tape and the pincushion, one bone each (RightLowerArm, LeftLowerArm)
        "rigid": ["L5_Dodatki"],
        "hair": "all",
    },
    "dama_dworu": {
        "glb": "v3_dama_dworu.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spodnia", "L6_Buty", "L2_Suknia", "L3_Rekawy", "L5_Pas"],
        "fit": "strict",
        "rigid": ["L4_Kolnierz"],
        "hair": "all",
    },
    "pani_nocy": {
        "glb": "v3_pani_nocy.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spod", "L6_Buty", "L2_Gorset", "L3_Spodnica", "L4_Plaszcz", "L7_Ozdoby"],
        "fit": "strict",
        "rigid": ["L5_Kolnierz"],
        "hair": "all",
    },
}

PARTS = [p for p in lclib.PARTS]  # 15 R15 parts
LIMB_PARTS = [p for p in PARTS if p != "Head"]
BONE_OF_GROUP = {"Root": "LowerTorso", "HumanoidRootNode": "LowerTorso", "Cape": "UpperTorso"}
# the outfit's own bones (capes, a lantern, scarf ends) -> their nearest R15 ancestor in its GLB (import_layers)
OWN_BONES = {}


def r15(bone):
    """The R15 part a bone's weight goes to in Roblox (layered clothing knows only the body's bones)."""
    return BONE_OF_GROUP.get(bone) or OWN_BONES.get(bone, bone)

# Roblox's attachment points (marker `<Name>_Att` in the template) -> the part that holds them
ATT_PART = {
    "Root_Att": "LowerTorso", "WaistCenter_Att": "LowerTorso", "WaistFront_Att": "LowerTorso",
    "WaistBack_Att": "LowerTorso", "BodyFront_Att": "UpperTorso", "BodyBack_Att": "UpperTorso",
    "Neck_Att": "UpperTorso", "LeftCollar_Att": "UpperTorso", "RightCollar_Att": "UpperTorso",
    "LeftShoulder_Att": "LeftUpperArm", "RightShoulder_Att": "RightUpperArm", "LeftGrip_Att": "LeftHand",
    "RightGrip_Att": "RightHand", "LeftFoot_Att": "LeftFoot", "RightFoot_Att": "RightFoot",
    "FaceCenter_Att": "Head", "FaceFront_Att": "Head", "Hair_Att": "Head", "Hat_Att": "Head",
}
# the template's head attachments (the head is the template's, unchanged)
HEAD_ATT = {"FaceCenter_Att": (0.0, 0.0, 2.443), "FaceFront_Att": (0.0, -0.6, 2.538), "Hair_Att": (0.0, 0.0, 3.144),
            "Hat_Att": (0.0, 0.0, 3.144)}

# R15 Motor6D joints: name -> (parent part, child part, cialo_b joint)
RIG = {
    "Root": ("HumanoidRootPart", "LowerTorso", "Root"),
    "Waist": ("LowerTorso", "UpperTorso", "Waist"),
    "Neck": ("UpperTorso", "Head", "Neck"),
    "LeftShoulder": ("UpperTorso", "LeftUpperArm", "LeftShoulder"),
    "LeftElbow": ("LeftUpperArm", "LeftLowerArm", "LeftElbow"),
    "LeftWrist": ("LeftLowerArm", "LeftHand", "LeftWrist"),
    "RightShoulder": ("UpperTorso", "RightUpperArm", "RightShoulder"),
    "RightElbow": ("RightUpperArm", "RightLowerArm", "RightElbow"),
    "RightWrist": ("RightLowerArm", "RightHand", "RightWrist"),
    "LeftHip": ("LowerTorso", "LeftUpperLeg", "LeftHip"),
    "LeftKnee": ("LeftUpperLeg", "LeftLowerLeg", "LeftKnee"),
    "LeftAnkle": ("LeftLowerLeg", "LeftFoot", "LeftAnkle"),
    "RightHip": ("LowerTorso", "RightUpperLeg", "RightHip"),
    "RightKnee": ("RightUpperLeg", "RightLowerLeg", "RightKnee"),
    "RightAnkle": ("RightLowerLeg", "RightFoot", "RightAnkle"),
}


def rbx(v):
    """Blender (x, y, z) -> Roblox (X right, Y up, -Z front)."""
    return (-v[0], v[2], v[1])


def r3(v):
    return [round(float(c), 4) for c in v]


# ---------------------------------------------------------------------------------------------------------------
# body B's cage


def block_cages(templates):
    """The block body's part cages (world space, the template's own meshes and UVs) and their boxes."""
    new = lclib.import_fbx(os.path.join(templates, lclib.BLOCKY))
    cages = {}
    for o in new:
        if o.type == "MESH" and o.name.endswith("_OuterCage"):
            cages[o.name[: -len("_OuterCage")]] = lclib.baked_mesh(o, "BlockCage_" + o.name)
    lclib.remove(new)
    return cages


def box(points):
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    return lo, hi


def b_span(body, part):
    """Body B's part along z between its joints (the block cages split the body at the joints too)."""
    j = body.joints
    lo, hi = body.part_boxes[part]
    side = "Left" if part.startswith("Left") else "Right"
    kind = part[len(side):] if part.startswith(("Left", "Right")) else part
    if kind == "UpperTorso":
        return j["Waist"].z, 2.008
    if kind == "LowerTorso":
        return j["LeftHip"].z, j["Waist"].z
    if kind == "UpperArm":
        return j[side + "Elbow"].z, hi.z
    if kind == "LowerArm":
        return j[side + "Wrist"].z + 0.06, j[side + "Elbow"].z
    if kind == "Hand":
        return lo.z, j[side + "Wrist"].z + 0.06
    if kind == "UpperLeg":
        return j[side + "Knee"].z, j[side + "Hip"].z + 0.02
    if kind == "LowerLeg":
        return body.part_boxes[side + "Foot"][1].z, j[side + "Knee"].z
    if kind == "Foot":
        return lo.z, hi.z  # the boot's shaft and its cuff go 0.28 over the ankle
    raise KeyError(part)


def part_bvh(ob):
    me = ob.data
    mw = ob.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    return BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons]), verts


def fit_part_cage(body, part, cage_me):
    """Moves the block part's cage onto body B's part: box to box (z between the joints), then onto the surface."""
    pts = [v.co.copy() for v in cage_me.vertices]
    blo, bhi = box(pts)
    bvh, verts = part_bvh(body.geo[part])
    glo, ghi = box(verts)
    z0, z1 = b_span(body, part)
    out, nrm = [], []
    for p in pts:
        t = [(p[i] - blo[i]) / max(1e-6, bhi[i] - blo[i]) for i in range(3)]
        q = Vector((glo.x + t[0] * (ghi.x - glo.x), glo.y + t[1] * (ghi.y - glo.y), z0 + t[2] * (z1 - z0)))
        loc, n, _i, _d = bvh.find_nearest(q)
        out.append(loc + n * CAGE_GAP)
        nrm.append(n.copy())
    return out, nrm


def body_cage(body, templates):
    """Body B's part cages (`body.part_cages`: part -> (mesh, points)) and its cage in the clothing template's topology
    (`body.cage`, `body.vparts`, `body.normals`), like lclib.load_body does for the block body."""
    cages = block_cages(templates)
    body.part_cages = {}
    cage_pos, cage_part, cage_nrm = [], [], []
    for part, me in cages.items():
        if part == "Head":
            pts = [v.co.copy() for v in me.vertices]  # the template's head, unchanged
            hc = sum(pts, Vector()) / len(pts)
            nrm = [(p - hc).normalized() for p in pts]
        else:
            pts, nrm = fit_part_cage(body, part, me)
        for v, p in zip(me.vertices, pts):
            v.co = p
        me.update()
        body.part_cages[part] = me
        uv = me.uv_layers.active.data
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                cage_pos.append((lclib.uv_key(uv[li].uv), pts[vi]))
                cage_part.append(part)
                cage_nrm.append(nrm[vi])
    tnew = lclib.import_fbx(os.path.join(templates, lclib.TEMPLATE))
    tcage = next(o for o in tnew if o.name == lclib.TEMPLATE_CAGE)
    tme = lclib.baked_mesh(tcage, "BodyCageB")
    lclib.remove(tnew)
    kd = KDTree(len(cage_pos))
    for i, (key, _) in enumerate(cage_pos):
        kd.insert(key, i)
    kd.balance()
    uv = tme.uv_layers.active.data
    acc = [[] for _ in tme.vertices]
    nacc = [Vector() for _ in tme.vertices]
    parts = [set() for _ in tme.vertices]
    worst = 0.0
    for poly in tme.polygons:
        for li in poly.loop_indices:
            _, idx, dist = kd.find(lclib.uv_key(uv[li].uv))
            worst = max(worst, dist)
            vi = tme.loops[li].vertex_index
            p = cage_pos[idx][1]
            if all((p - q).length > 1e-6 for q in acc[vi]):
                acc[vi].append(p)
                nacc[vi] += cage_nrm[idx]
            parts[vi].add(cage_part[idx])
    spread = 0.0
    for vi, pts in enumerate(acc):
        mid = sum(pts, Vector()) / len(pts)
        spread = max(spread, max((p - mid).length for p in pts))
        tme.vertices[vi].co = mid
    tme.update()
    body.cage = lclib.link(bpy.data.objects.new("BodyCageB", tme))
    body.cage.hide_render = True
    body.vparts = parts
    normals = []
    for vi, ps in enumerate(parts):
        regions = {lclib.PART_REGION[p] for p in ps}
        n = nacc[vi]
        normals.append(n.normalized() if len(regions) == 1 and n.length > 1e-6 else Vector())
    body.normals = normals
    body.cage_uv_worst = worst
    body.cage_seam_spread = spread
    return body


def cage_coverage(body):
    """Body B's points outside their part's cage (signed distance > 0) per part: count and worst."""
    rep = {}
    for part in LIMB_PARTS:
        me = body.part_cages[part]
        bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        ob = body.geo[part]
        bad, worst = 0, 0.0
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            loc, n, _i, _d = bvh.find_nearest(p)
            s = (p - loc).dot(n)
            if s > 0:
                bad += 1
                worst = max(worst, s)
        rep[part] = {"poza_klatka": bad, "najdalej": round(worst, 3), "punkty": len(ob.data.vertices)}
    return rep


# ---------------------------------------------------------------------------------------------------------------
# body B's colours as a small atlas (skin transparent: the part's Color shows)

BODY_CELLS = [
    ("B_Skin", None),
    ("B_Shirt", cialo_b.SHIRT),
    ("B_Trousers", cialo_b.TROUSERS),
    ("B_Shoe", cialo_b.SHOE),
    ("B_Sole", cialo_b.SOLE),
]
BODY_ATLAS = 64  # 4 x 4 cells of 16 px


def body_atlas(body, out):
    px = np.zeros((BODY_ATLAS, BODY_ATLAS, 4), dtype=np.uint8)
    cell = BODY_ATLAS // 4
    for i, (_name, hexc) in enumerate(BODY_CELLS):
        if hexc is None:
            continue
        r, g, b = (int(hexc.lstrip("#")[k : k + 2], 16) for k in (0, 2, 4))
        y0, x0 = (i // 4) * cell, (i % 4) * cell
        px[y0 : y0 + cell, x0 : x0 + cell] = (r, g, b, 255)
    path = os.path.join(out, "body_b_atlas.png")
    Image.fromarray(px, "RGBA").save(path)
    img = bpy.data.images.load(path)
    mat = bpy.data.materials.new("body_b")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.8
    for part, ob in body.geo.items():
        me = ob.data
        uvl = me.uv_layers.get("map1") or me.uv_layers.new(name="map1")
        me.uv_layers.active = uvl
        names = [m.name if m else "" for m in me.materials]
        for poly in me.polygons:
            mname = names[poly.material_index] if poly.material_index < len(names) else "B_Skin"
            k = next((i for i, (n, _) in enumerate(BODY_CELLS) if mname.startswith(n)), 0)
            cu = ((k % 4) + 0.5) / 4
            cv = 1.0 - ((k // 4) + 0.5) / 4
            for j, li in enumerate(poly.loop_indices):
                a = 2 * math.pi * j / max(3, len(poly.loop_indices))
                uvl.data[li].uv = (cu + 0.06 * math.cos(a) / 4, cv + 0.06 * math.sin(a) / 4)
        me.materials.clear()
        me.materials.append(mat)
        for poly in me.polygons:
            poly.material_index = 0
    return path


# ---------------------------------------------------------------------------------------------------------------
# export helpers


def select_only(objs, active):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active


def fbx(path, objs, active):
    select_only(objs, active)
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        object_types={"ARMATURE", "MESH", "EMPTY"},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z",
        axis_up="Y",
        add_leaf_bones=False,
        use_armature_deform_only=False,
        bake_anim=False,
        path_mode="COPY",
        embed_textures=True,
        mesh_smooth_type="FACE",
    )
    return path


def att_mesh(name, at):
    """A small cube marker (the template's markers are spheres; the importer only reads where it stands)."""
    me = bpy.data.meshes.new(name)
    s = 0.05
    vs = [(x * s, y * s, z * s) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
    fs = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    me.from_pydata(vs, [], fs)
    me.update()
    ob = lclib.link(bpy.data.objects.new(name, me))
    ob.location = at
    return ob


def parent_to_bone(ob, arm, bone):
    mw = ob.matrix_world.copy()
    ob.parent = arm
    ob.parent_type = "BONE"
    ob.parent_bone = bone
    bpy.context.view_layer.update()
    ob.matrix_world = mw


def attachments(body):
    """Every attachment point of body B (world, Blender): cialo_b's and the template head's."""
    pts = {k: Vector(v) for k, v in cialo_b.ATT.items()}
    for k, v in HEAD_ATT.items():
        pts[k] = Vector(v)
    return pts


def export_body(body, out):
    """body_b.fbx: like BlockyCharacter.fbx (armature, `<Part>_Geo`, `<Part>_OuterCage`, `<Name>_Att`)."""
    arm = body.arm
    arm.name = "Armature"
    objs = [arm]
    for part, ob in body.geo.items():
        ob.name = part + "_Geo"
        ob.data.name = part + "_Geo"
        objs.append(ob)
    for part, me in body.part_cages.items():
        me.name = part + "_OuterCage"
        ob = lclib.link(bpy.data.objects.new(part + "_OuterCage", me))
        ob.hide_render = True
        objs.append(ob)
    for name, at in attachments(body).items():
        ob = att_mesh(name, at)
        parent_to_bone(ob, arm, ATT_PART[name])
        objs.append(ob)
    path = fbx(os.path.join(out, "body_b.fbx"), objs, arm)
    return path, objs


# ---------------------------------------------------------------------------------------------------------------
# outfits


def split_mr(src, out_dir, stem):
    """A combined map (G roughness, B metalness) as Roblox's two grey maps."""
    im = np.asarray(Image.open(src).convert("RGB"))
    rough = os.path.join(out_dir, f"{stem}_rough.png")
    metal = os.path.join(out_dir, f"{stem}_metal.png")
    Image.fromarray(im[..., 1], "L").save(rough)
    Image.fromarray(im[..., 2], "L").save(metal)
    return metal, rough


def outfit_maps(oid, cfg, src, out):
    """Copies the outfit's maps into the package under Roblox's names: <id>_color / _normal / _metal / _rough."""
    maps = {}
    for kind, name in cfg["maps"].items():
        path = os.path.join(src, oid, name)
        if kind == "mr":
            maps["metal"], maps["rough"] = split_mr(path, out, oid)
            continue
        dest = os.path.join(out, f"{oid}_{kind}.png")
        shutil.copyfile(path, dest)
        maps[kind] = dest
    return maps


def outfit_material(oid, maps):
    mat = bpy.data.materials.new(f"mat_{oid}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    def image(path, colour):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(path)
        if not colour:
            tex.image.colorspace_settings.name = "Non-Color"
        return tex

    nt.links.new(image(maps["color"], True).outputs["Color"], bsdf.inputs["Base Color"])
    if "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(image(maps["normal"], False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if "metal" in maps:
        nt.links.new(image(maps["metal"], False).outputs["Color"], bsdf.inputs["Metallic"])
    if "rough" in maps:
        nt.links.new(image(maps["rough"], False).outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def import_layers(path):
    """The outfit's layer meshes from its GLB, in world space, without their own armature, and the heads of its bones
    (world). Bones Roblox does not know go to their nearest R15 ancestor (OWN_BONES)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    layers, heads = {}, {}
    OWN_BONES.clear()
    for o in new:
        if o.type == "MESH" and o.vertex_groups and not o.name.startswith("Body_"):
            me = o.data.copy()
            me.transform(o.matrix_world)
            layers[o.name] = (me, [g.name for g in o.vertex_groups])
        elif o.type == "ARMATURE":
            for b in o.data.bones:
                heads[b.name] = o.matrix_world @ b.head_local
                anc = b
                while anc is not None and anc.name not in PARTS and anc.name not in BONE_OF_GROUP:
                    anc = anc.parent
                if b.name not in PARTS and b.name not in BONE_OF_GROUP:
                    OWN_BONES[b.name] = r15(anc.name) if anc is not None else "UpperTorso"
    lclib.remove(new)
    return layers, heads


def dominant(me, gnames):
    """Per vertex: the R15 part with the largest weight (unknown bones folded into theirs)."""
    out = []
    for v in me.vertices:
        acc = {}
        for g in v.groups:
            name = r15(gnames[g.group])
            if name in PARTS:
                acc[name] = acc.get(name, 0.0) + g.weight
        out.append(max(acc, key=acc.get) if acc else "UpperTorso")
    return out


def skinned_layer(name, me, gnames, arm, mat):
    """A layer object on body B's armature: vertex groups only of R15 parts (Cape -> UpperTorso, root -> LowerTorso),
    at most 4 a vertex, normalised; regions for lclib.fit_outer."""
    weights = []
    for v in me.vertices:
        acc = {}
        for g in v.groups:
            bone = r15(gnames[g.group])
            if bone in PARTS:
                acc[bone] = acc.get(bone, 0.0) + g.weight
        top = sorted(acc.items(), key=lambda kv: -kv[1])[:4] or [("UpperTorso", 1.0)]
        tot = sum(w for _, w in top) or 1.0
        weights.append([(b, w / tot) for b, w in top])
    me.name = name
    me.materials.clear()
    me.materials.append(mat)
    for p in me.polygons:
        p.material_index = 0
    ob = lclib.link(bpy.data.objects.new(name, me))
    ob.vertex_groups.clear()  # (the GLB's weights read above; this drops them from the mesh)
    groups = {}
    for vi, ws in enumerate(weights):
        for bone, w in ws:
            if bone not in groups:
                groups[bone] = ob.vertex_groups.new(name=bone)
            groups[bone].add([vi], w, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    ob.parent = arm
    regions = []
    for ws in weights:
        regions.append({"trunk": "t", "armL": "l", "armR": "r", "head": "h"}[lclib.PART_REGION[ws[0][0]]])
    ob["regions"] = "".join(regions)
    return ob


def tris_of(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def cut_by_part(name, me, parts_of_vertex, mat):
    """The layer cut into static pieces by body part (a face goes to the part most of its points belong to)."""
    out = {}
    for poly in me.polygons:
        votes = {}
        for vi in poly.vertices:
            votes[parts_of_vertex[vi]] = votes.get(parts_of_vertex[vi], 0) + 1
        part = max(votes, key=votes.get)
        out.setdefault(part, []).append(poly)
    uvl = me.uv_layers.active.data if me.uv_layers.active else None
    pieces = {}
    for part, polys in out.items():
        verts, faces, uvs, remap = [], [], [], {}
        for poly in polys:
            f = []
            for li, vi in zip(poly.loop_indices, poly.vertices):
                if vi not in remap:
                    remap[vi] = len(verts)
                    verts.append(tuple(me.vertices[vi].co))
                f.append(remap[vi])
                uvs.append(tuple(uvl[li].uv) if uvl else (0.0, 0.0))
            faces.append(f)
        pname = f"{name}__{part}"
        pm = bpy.data.meshes.new(pname)
        pm.from_pydata(verts, [], faces)
        pm.update()
        uv = pm.uv_layers.new(name="map1")
        for li, val in enumerate(uvs):
            uv.data[li].uv = val
        for p in pm.polygons:
            p.use_smooth = True
        pm.materials.append(mat)
        pieces[pname] = (lclib.link(bpy.data.objects.new(pname, pm)), part)
    return pieces


def markers(prefix):
    """The kit frame's markers (Util/MarkerFrame): a 1-stud cube at the origin, 2 studs up and 2 forward."""
    obs = []
    for suffix, at in (("__ref", (0, 0, 0)), ("__up", (0, 0, 2)), ("__fwd", (0, -2, 0))):
        me = bpy.data.meshes.new(prefix + suffix)
        s = 0.5
        vs = [(x * s, y * s, z * s) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]
        fs = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        me.from_pydata(vs, [], fs)
        me.update()
        ob = lclib.link(bpy.data.objects.new(prefix + suffix, me))
        ob.location = at
        obs.append(ob)
    return obs


def boss_front(obs, front, axis=0.1):
    """The middle of the pieces' box (a halo's face), moved back (+y, away from the head) to the farthest point within
    `axis` of its middle line plus `front`: a glow ball there stands in front of the boss, not inside it."""
    vs = [ob.matrix_world @ v.co for ob in obs for v in ob.data.vertices]
    lo, hi = box(vs)
    c = (lo + hi) / 2
    near = [v.y for v in vs if math.hypot(v.x - c.x, v.z - c.z) < axis]
    c.y = (max(near) if near else hi.y) + front
    return c


SKIRT_TOP = 0.3  # over body B's legs' cage: a loose layer's legs cage is a skirt under it (Roblox's skirt example)
SKIRT_LOOSE = 0.25  # a layer is loose when a point hangs this far out of the legs' cage between the crotch and the
SKIRT_BAND = (-1.6, -0.35)  # ankles (a waistband over the hips or a boot's toe is no skirt)
SKIRT_MARGINS = (0.04, 0.1, 0.18, 0.3)  # the skirt's ring round the layer's points, tried in turn until it holds all


def loose_regions(body, inner, ob):
    """A loose layer's points over the shoulders go to the cage region they lie nearest (a cape's edge weighted to
    UpperTorso but lying over the upper arm: the trunk's cage cannot reach out there, the arm's can); its points
    under the wrists go to the trunk (the skirt holds a hem hanging by the hands; the hands' cage pushed out round it
    would fold at the wrist and drag the hem with every swing)."""
    faces = [tuple(p.vertices) for p in body.cage.data.polygons]
    fregion = lclib.cage_face_regions(body)
    bvh = {rg: BVHTree.FromPolygons(inner, [f for f, r in zip(faces, fregion) if r == rg])
           for rg in ("trunk", "armL", "armR")}
    low = body.joints["LeftShoulder"].z - 0.3
    hands = body.joints["LeftWrist"].z + 0.15
    mw = ob.matrix_world
    code = {"trunk": "t", "armL": "l", "armR": "r"}
    regions = list(ob["regions"])
    for i, v in enumerate(ob.data.vertices):
        p = mw @ v.co
        if regions[i] not in "tlr":
            continue
        if p.z < hands:
            regions[i] = "t"
            continue
        if p.z < low:
            continue
        arm = "armL" if p.x > 0 else "armR"
        d_t = bvh["trunk"].find_nearest(p)[3]
        d_a = bvh[arm].find_nearest(p)[3]
        regions[i] = code[arm] if d_a < d_t else "t"
    ob["regions"] = "".join(regions)


def layer_skirt(body, inner, ob, margin=SKIRT_MARGINS[0]):
    """A loose layer under the hips (a cape, a coat's skirt) as Roblox's skirt example: the legs' outer cage turns
    into the two halves of a ring round the layer at each height, split on the middle plane, so the whole hem lies
    inside the cage (pushing the legs' points out along their own normals leaves the hem between the legs and round
    the sides outside it). None when the layer hugs the legs (trousers, boots)."""
    regions = lclib.regions_of(ob)
    mw = ob.matrix_world
    pts = [mw @ v.co for v, rg in zip(ob.data.vertices, regions) if rg == "trunk"]
    pts = [p for p in pts if p.z < SKIRT_TOP]
    if not pts:
        return None
    legs = [(lclib.leg_side(body.vparts[i], c), c) for i, c in enumerate(inner) if body.vparts[i] <= lclib.LEGS]
    leg_ids = [i for i in range(len(inner)) if body.vparts[i] <= lclib.LEGS]
    # the directions round each leg come from body B's own cage: the inner cage of a layer over others can have its
    # crotch points pressed onto x = 0 (out of their order round the leg)
    base = [v.co.copy() for v in body.cage.data.vertices]
    base_side = {i: lclib.leg_side(body.vparts[i], base[i]) or 1 for i in leg_ids}
    faces = [tuple(p.vertices) for p in body.cage.data.polygons]
    faces = [f for f in faces if all(body.vparts[v] <= lclib.LEGS for v in f)]
    bvh = BVHTree.FromPolygons(inner, faces)

    def out_of_legs(p):
        loc, n, _i, _d = bvh.find_nearest(p)
        return (p - loc).dot(n)

    loose = [out_of_legs(p) for p in pts if SKIRT_BAND[0] <= p.z <= SKIRT_BAND[1]]
    if not loose or max(loose) < SKIRT_LOOSE:
        return None
    hem = min(p.z for p in pts)
    step = 0.1
    rings, centres = [], []
    z = hem
    while z < SKIRT_TOP + step:
        near = [p for p in pts if abs(p.z - z) <= step]
        band = [(sd, c) for sd, c in legs if abs(c.z - z) <= step]
        if near or band:
            both = near + [c for _s, c in band]
            # one ring for both halves, its middle on x = 0 where they meet
            half = max(abs(p.x) for p in both) + margin
            y0, y1 = min(p.y for p in both) - margin, max(p.y for p in both) + margin
            hy = (y1 - y0) / 2
            rings.append((z, (0.0, (y0 + y1) / 2, half, hy, 0.35 * min(half, hy))))
        cs = []
        for side in (1, -1):
            own = [base[i] for i in leg_ids if abs(base[i].z - z) <= step and base_side[i] == side]
            if own:
                lx, ly = sum(c.x for c in own) / len(own), sum(c.y for c in own) / len(own)
                cs.extend((lx, ly, max(0.05, max(abs(c.y - ly) for c in own))))
            else:
                cs.extend((0.34 * side, 0.0, 0.3))
        centres.append((z, tuple(cs)))
        z += step

    def lerp(table, zq):
        if zq <= table[0][0]:
            return table[0][1]
        for (za, ra), (zb, rb) in itertools.pairwise(table):
            if zq <= zb:
                t = (zq - za) / (zb - za)
                return tuple(a + (b - a) * t for a, b in zip(ra, rb))
        return table[-1][1]

    def ring(zq):
        return lerp(rings, zq)

    def frame(i, p):
        """The point's leg side, its ring, and from body B's cage: its leg's middle and depth there, the point's y and
        its direction from that middle."""
        b = base[i]
        side = base_side[i]
        rg = ring(p.z)
        lc = lerp(centres, b.z)
        lx, ly, dy = lc[0:3] if side > 0 else lc[3:6]
        d = Vector((b.x - lx, b.y - ly))
        if d.length < 1e-6:
            d = Vector((side, 0.0))
        d.normalize()
        return side, rg, (b.y - ly) / dy, d

    # each loop of a leg's cage (its points at one height) gets a point on each corner where its half of the ring
    # meets the middle plane, front and back: the loop's chords would cut them off, and a cape hangs there
    snap = {}
    loops = {}
    for i in leg_ids:
        p = inner[i]
        if not (hem - 0.12 <= p.z <= SKIRT_TOP):
            continue
        loops.setdefault((base_side[i], round(base[i].z / 0.05)), []).append(i)
    for (side, _k), ids in loops.items():
        for sign in (1, -1):
            best = None
            for i in ids:
                p = inner[i]
                _sd, (_cx, cy, half, hy, _r), _u, d = frame(i, p)
                corner = Vector((-side * half * 0.5, sign * hy)).normalized()
                score = d.dot(corner)
                if best is None or score > best[0]:
                    best = (score, i, cy, hy)
            if best and best[1] not in snap:
                _s, i, cy, hy = best
                snap[i] = Vector((0.0, cy + sign * (hy + LAYER_GAP), inner[i].z))

    def place(i, p, _parts):
        """The leg's cage point on its half of the ring: from the half's middle in the direction the point lies from
        the leg's middle, out to the ring or onto the middle plane (Roblox's skirt example). The half is the leg's
        own (a crotch point of the right leg's cage can lie a little left of x = 0)."""
        if i in snap:
            return snap[i].copy()
        side, (cx, cy, half, hy, r), u, d = frame(i, p)
        hc = Vector((side * half * 0.5, cy))

        def inside(t):
            q = hc + d * t
            return q.x * side >= 0 and lclib.inside_rrect(q.x, q.y, cx, cy, half, hy, r)

        lo, hi = 0.0, 4.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if inside(mid):
                lo = mid
            else:
                hi = mid
        q = hc + d * lo
        if abs(q.x) < 1e-3 or (d.x * side < 0 and abs(q.x) < 0.02):
            # on the middle plane the leg's inner side spreads over the ring's whole depth
            u = max(-1.0, min(1.0, u))
            return Vector((0.0, cy + u * (hy + LAYER_GAP), p.z))
        q = q + d * LAYER_GAP
        return Vector((q.x, q.y, p.z))

    return {"top": SKIRT_TOP, "hem": hem, "ring": ring, "place": place}


def winding(co, tris, pts):
    """Generalised winding number of each point about the closed cage (`co`, triangles `tris`): about 1 inside, 0
    outside. The legs' skirt halves meet on the middle plane with opposite faces that cancel, where a nearest-face
    test reads a point by the other half's face."""
    v = np.asarray([tuple(c) for c in co], dtype=np.float64)
    t = np.asarray(tris, dtype=np.int64)
    a0, b0, c0 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    out = np.empty(len(pts))
    for k in range(0, len(pts), 256):
        p = np.asarray([tuple(q) for q in pts[k : k + 256]], dtype=np.float64)[:, None, :]
        a, b, c = a0 - p, b0 - p, c0 - p
        la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        det = np.einsum("ijk,ijk->ij", a, np.cross(b, c))
        den = (la * lb * lc + np.einsum("ijk,ijk->ij", a, b) * lc + np.einsum("ijk,ijk->ij", b, c) * la
               + np.einsum("ijk,ijk->ij", c, a) * lb)
        out[k : k + 256] = np.arctan2(det, den).sum(axis=1) / (2 * math.pi)
    return out


def cage_tris(body):
    tris = []
    for poly in body.cage.data.polygons:
        vs = list(poly.vertices)
        tris.extend((vs[0], vs[i], vs[i + 1]) for i in range(1, len(vs) - 1))
    return tris


def check_layer(body, outer, ob, inner=None):
    """The layer's points outside its outer cage (by winding number; a point hidden in another region's body part at
    rest, a torso's side under the arm, is left out like lclib.check_inside does): count and worst (distance to the
    cage). With `inner`: also its points inside the inner cage (an outfit's layer under the one below it)."""
    regions = lclib.regions_of(ob)
    mw = ob.matrix_world
    pts = [mw @ v.co for v, rg in zip(ob.data.vertices, regions)]
    pts = [p for p, rg in zip(pts, regions) if not lclib.hidden_in_other(body, p, rg)]
    tris = cage_tris(body)
    w = winding(outer, tris, pts)
    bvh = BVHTree.FromPolygons(outer, [tuple(p.vertices) for p in body.cage.data.polygons])
    bad = [p for p, x in zip(pts, w) if x < 0.5]
    worst = max((bvh.find_nearest(p)[3] for p in bad), default=0.0)
    if inner is None:
        return len(bad), worst
    wi = winding(inner, tris, pts)
    return len(bad), worst, int((wi > 0.5).sum())


FIT_LOOSE = {"reach": 1.6, "extra": 1.5, "iters": 24, "step": 0.1, "keep": 1.0}  # a cape: every point inside
FIT_CLOSE = {"reach": 1.6, "extra": 0.9, "iters": 6, "step": 0.1, "keep": 0.85}  # R02's fit for the rest
FIT_STRICT = {"reach": 1.6, "extra": 1.5, "iters": 24, "step": 0.1, "keep": 1.0}  # R03: every point inside


def fit_layer(body, inner, ob, loose, strict=False):
    """The layer's outer cage (lclib.fit_outer) and its points left outside: count and worst. A loose layer (a cape)
    gets its shoulder points onto the arms' cage, its legs' cage as a skirt (the smallest ring that holds it) and as
    many pushes as it takes. `strict` (R03): a close layer's legs keep to their sides of the middle plane (the chain of
    cages let the crotch's points cross it, R02) and it is pushed until every point is inside."""
    if not loose:
        if strict:
            outer, _n = lclib.fit_outer(body, inner, [ob], gap=LAYER_GAP, midplane=True, leg_sides=True,
                                        **FIT_STRICT)
            bad, worst = check_layer(body, outer, ob)
            return nudge(body, outer, bad, worst, ob)
        outer, _n = lclib.fit_outer(body, inner, [ob], gap=LAYER_GAP, midplane=True, **FIT_CLOSE)
        bad, worst = check_layer(body, outer, ob)
        return outer, bad, worst
    loose_regions(body, inner, ob)
    best = None
    for flip in (False, True):
        if flip:
            # the points still out: try them with the other region (trunk <-> the arm on their side)
            if best[1] == 0:
                break
            flip_outside(body, best[0], ob)
        for margin in SKIRT_MARGINS:
            skirt = layer_skirt(body, inner, ob, margin)
            outer, _n = lclib.fit_outer(body, inner, [ob], gap=LAYER_GAP, skirt=skirt, midplane=True,
                                        leg_sides=True, **FIT_LOOSE)
            bad, worst = check_layer(body, outer, ob)
            if best is None or bad < best[1]:
                best = (outer, bad, worst, ob["regions"])
            if skirt is None or bad == 0:
                break
    ob["regions"] = best[3]
    return nudge(body, *best[:3], ob)


def nudge(body, outer, bad, worst, ob, rounds=6, most=0.1):
    """The last few points out (a hem's corner by the hand, a collar's edge on the shoulder seam): the cage face nearest
    each moves out over it along its normal, at most `most`, kept only while fewer points stay out."""
    faces = [tuple(p.vertices) for p in body.cage.data.polygons]
    mw = ob.matrix_world
    regions = lclib.regions_of(ob)
    pts = [mw @ v.co for v in ob.data.vertices]
    pts = [p for p, rg in zip(pts, regions) if not lclib.hidden_in_other(body, p, rg)]
    tris = cage_tris(body)
    for _ in range(rounds):
        if bad == 0:
            break
        w = winding(outer, tris, pts)
        bvh = BVHTree.FromPolygons(outer, faces)
        trial = [c.copy() for c in outer]
        for p, x in zip(pts, w):
            if x >= 0.5:
                continue
            _loc, n, fi, d = bvh.find_nearest(p)
            k = min(d + LAYER_GAP, most)
            for v in faces[fi]:
                trial[v] = outer[v] + n * k
        b2, w2 = check_layer(body, trial, ob)
        if b2 >= bad:
            break
        outer, bad, worst = trial, b2, w2
    return outer, bad, worst


def flip_outside(body, outer, ob):
    """A loose layer's points outside `outer` move to the other cage region: trunk <-> the arm on their side."""
    regions = list(ob["regions"])
    mw = ob.matrix_world
    idx = [i for i, rg in enumerate(regions) if rg in "tlr"]
    pts = [mw @ ob.data.vertices[i].co for i in idx]
    w = winding(outer, cage_tris(body), pts)
    for i, p, x in zip(idx, pts, w):
        if x < 0.5:
            regions[i] = ("l" if p.x > 0 else "r") if regions[i] == "t" else "t"
    ob["regions"] = "".join(regions)


SWING_MIN = 0.05  # a point with this much weight on a swinging bone goes with it (the cut lies at the bone's hinge)


def bone_of_vertices(me, gnames, own):
    """Per vertex: the bone of `own` with the most weight when it has at least SWING_MIN of it, else its R15 part.
    `own` a set of bones, or bone -> key (R05: a bone chain swinging as one piece sums its weights on its key)."""
    out = dominant(me, gnames)
    key_of = own if isinstance(own, dict) else {b: b for b in own}
    for i, v in enumerate(me.vertices):
        acc = {}
        for g in v.groups:
            key = key_of.get(gnames[g.group])
            if key is not None:
                acc[key] = acc.get(key, 0.0) + g.weight
        best = max(acc.items(), key=lambda kv: kv[1]) if acc else None
        if best and best[1] >= SWING_MIN:
            out[i] = best[0]
    return out


def swing_keys(cfg):
    """`swing` bone -> its key, with the bones each swings `with` (R05: the Pilgrim's hood tail, HoodTail and its
    child HoodTailEnd as one rigid piece round HoodTail's hinge)."""
    out = {}
    for bone, sw in cfg.get("swing", {}).items():
        out[bone] = bone
        for other in sw.get("with", ()):
            out[other] = bone
    return out


def face_owners(me, keys):
    """Per face: the key most of its points have."""
    owners = []
    for poly in me.polygons:
        votes = {}
        for vi in poly.vertices:
            votes[keys[vi]] = votes.get(keys[vi], 0) + 1
        owners.append(max(votes, key=votes.get))
    return owners


def keep_faces(me, keep):
    """A copy of the mesh with only the faces in `keep` (indices); its weights and UVs stay."""
    out = me.copy()
    bm = bmesh.new()
    bm.from_mesh(out)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
    bm.to_mesh(out)
    bm.free()
    return out


def faces_in_box(me, lo, hi):
    """The faces of the connected pieces of a mesh lying wholly inside the box (lo, hi)."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, take = set(), set()
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index)
                    stack.append(y)
        if all(lo[i] <= x.co[i] <= hi[i] for x in comp for i in range(3)):
            take.update(f.index for x in comp for f in x.link_faces)
    bm.free()
    return take


def extract_pieces(oid, cfg, layers):
    """`extract`: a rigid piece cut out of a layer (its faces on the given bones, or its connected pieces inside a
    box), the layer keeps the rest."""
    for xname, x in cfg.get("extract", {}).items():
        me, gnames = layers[x["from"]]
        if "box" in x:
            take = faces_in_box(me, *x["box"])
            owners = list(range(len(me.polygons)))
        else:
            owners = face_owners(me, bone_of_vertices(me, gnames, set(x["bones"])))
            take = {i for i, k in enumerate(owners) if k in x["bones"]}
        if not take:
            raise SystemExit(f"{oid}: no faces of {x['from']} for {xname}")
        layers[xname] = (keep_faces(me, take), gnames)
        layers[x["from"]] = (keep_faces(me, set(range(len(owners))) - take), gnames)


def piece_box(ob):
    return box([ob.matrix_world @ v.co for v in ob.data.vertices])


def piece_top(ob, band=0.03):
    """The middle of a piece's top (its hook)."""
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    top = max(v.z for v in vs)
    near = [v for v in vs if v.z >= top - band]
    return Vector((sum(v.x for v in near) / len(near), sum(v.y for v in near) / len(near), top))


LAYER, KIT = "lb_", "kb_"  # the names' prefixes (roblox_k.py: the woman's, lbk_ / kbk_)


def export_outfit(body, oid, cfg, src, out, report):
    maps = outfit_maps(oid, cfg, src, out)
    mat = outfit_material(oid, maps)
    layers, heads = import_layers(os.path.join(src, oid, cfg["glb"]))
    extract_pieces(oid, cfg, layers)
    missing = [n for n in cfg["layers"] + cfg["rigid"] if n not in layers]
    if missing:
        raise SystemExit(f"{oid}: layers missing in the GLB: {missing} (has {sorted(layers)})")
    extra = sorted(set(layers) - set(cfg["layers"]) - set(cfg["rigid"]))
    if extra:
        raise SystemExit(f"{oid}: GLB layers not listed in OUTFITS: {extra}")
    strict = cfg.get("fit") == "strict"
    inner = [v.co.copy() for v in body.cage.data.vertices]
    names, kit_objs, pieces, rep = [], [], {}, {"warstwy": {}}
    for lname in cfg["layers"]:
        me, gnames = layers[lname]
        asset = f"{LAYER}{oid}_{ascii_name(lname)}"
        t = tris_of(me)
        if t > LAYER_LIMIT:
            raise SystemExit(f"{asset}: {t} triangles > {LAYER_LIMIT}")
        parts_of = dominant(me, gnames)
        cut = cut_by_part(asset, me.copy(), parts_of, mat)
        for pname, (pob, part) in cut.items():
            kit_objs.append(pob)
            pieces[pname] = part
        skip = cfg.get("cage_skip", {}).get(lname)
        fit_ob = None
        if skip:
            rest_faces = set(range(len(me.polygons))) - faces_in_box(me, *skip)
            fit_ob = skinned_layer(asset + "_Fit", keep_faces(me, rest_faces), gnames, body.arm, mat)
        ob = skinned_layer(asset, me, gnames, body.arm, mat)
        outer, bad, worst = fit_layer(body, inner, fit_ob or ob, lname in cfg.get("loose", ()), strict)
        if fit_ob is not None:
            lclib.remove([fit_ob])
        att_src = cialo_b.ATT["BodyFront_Att"]
        att = att_mesh("BodyFront_Att", att_src)
        parent_to_bone(att, body.arm, "UpperTorso")
        cage = lclib.link(bpy.data.objects.new("Cage", None))
        ic = lclib.cage_object(body, asset + "_InnerCage", inner)
        oc = lclib.cage_object(body, asset + "_OuterCage", outer)
        ic.parent = cage
        oc.parent = cage
        fbx(os.path.join(out, asset + ".fbx"), [body.arm, ob, att, cage, ic, oc], body.arm)
        lclib.remove([att, ic, oc, cage, ob])
        rep["warstwy"][asset] = {"trojkaty": t, "poza_klatka": bad, "najdalej": round(worst, 3)}
        names.append(asset)
        inner = outer
    rigid, swings, by_bone = {}, {}, {}
    swing_cfg = cfg.get("swing", {})
    for lname in cfg["rigid"]:
        me, gnames = layers[lname]
        asset = f"{LAYER}{oid}_{ascii_name(lname)}"
        keys = bone_of_vertices(me, gnames, swing_keys(cfg))
        pin = cfg.get("pin", {}).get(lname)
        if pin:
            keys = [pin] * len(keys)
        cut = cut_by_part(asset, me, keys, mat)
        for pname, (pob, key) in cut.items():
            part = r15(key)
            kit_objs.append(pob)
            pieces[pname] = part
            rigid[pname] = part
            sw = swing_cfg.get(key)
            if sw:
                hinge = piece_top(pob) if sw.get("hinge") == "top" else heads[key].copy()
                swings[pname] = {"part": part, "hinge": hinge, "amp": sw["amp"], "most": sw.get("most")}
                by_bone[key] = pname
        rep["warstwy"][asset] = {"trojkaty": tris_of(me), "sztywna": True}
    missing = sorted(set(swing_cfg) - set(by_bone))
    if missing:
        raise SystemExit(f"{oid}: no rigid piece on the swinging bones {missing}")
    kit = f"{KIT}{oid}"
    kit_objs.extend(markers(kit))
    glow = None
    g = cfg.get("glow")
    if g:
        at = g["at"]
        if isinstance(at, str):
            # the glow on the boss of the rigid piece of that layer (the halo, behind the head: +y)
            prefix = f"{LAYER}{oid}_{ascii_name(at)}__"
            cands = [o for o in kit_objs if o.name.startswith(prefix)]
            if not cands:
                raise SystemExit(f"{oid}: no rigid piece {at} for the glow")
            at = boss_front(cands, g.get("front", 0.0))
        glow = {"part": g["part"], "at": Vector(at), "color": g["color"], "light": g["light"], "size": g["size"],
                "range": g["range"], "brightness": g["brightness"]}
    glows = []
    for g in cfg.get("glows", []):
        at = g["at"]
        if isinstance(at, dict):
            # in a swinging piece: `up` over its floor, in the middle of its box
            pob = next(o for o in kit_objs if o.name == by_bone[at["piece"]])
            lo, hi = piece_box(pob)
            at = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + at["up"])
        sw = swings[by_bone[g["swing"]]] if g.get("swing") else None
        if sw and sw["part"] != g["part"]:
            raise SystemExit(f"{oid}: a glow swings with a piece on {sw['part']}, not on {g['part']}")
        glows.append({"part": g["part"], "at": Vector(at), "color": g["color"], "light": g["light"],
                      "size": g["size"], "range": g["range"], "brightness": g["brightness"], "swing": sw})
    for o in kit_objs:
        o.data.name = o.name
    fbx(os.path.join(out, kit + ".fbx"), kit_objs, kit_objs[0])
    total = sum(v["trojkaty"] for v in rep["warstwy"].values())
    rep["razem"] = total
    report[oid] = rep
    lclib.remove(kit_objs)
    return {"layers": names, "kit": kit, "pieces": pieces, "rigid": rigid, "glow": glow, "glows": glows,
            "swing": swings, "maps": maps, "hood": cfg.get("hood", False), "hair": cfg.get("hair")}


def ascii_name(name):
    base = name.split("_", 1)[1] if name[:1] == "L" and name[1:2].isdigit() and "_" in name else name
    table = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
    return base.translate(table).lower()


# ---------------------------------------------------------------------------------------------------------------
# generated game data


def part_rest(body):
    """Each part's centre and size at rest (its mesh's box, as Roblox centres a MeshPart), Roblox axes."""
    rest = {}
    for part, ob in body.geo.items():
        lo, hi = box([ob.matrix_world @ v.co for v in ob.data.vertices])
        c = (lo + hi) / 2
        size = hi - lo
        rest[part] = {"at": rbx(c), "size": (size.x, size.z, size.y), "centre": c}
    return rest


def rig_attachments(body, rest):
    """Per part: Roblox's rig attachments (`<Joint>RigAttachment` on both parts of a joint) and the accessory ones
    (`<Name>Attachment`), part-local positions in Roblox axes."""
    out = {p: {} for p in PARTS}
    for joint, (parent, child, j) in RIG.items():
        at = body.joints[j]
        for part in (parent, child):
            if part == "HumanoidRootPart":
                continue
            out[part][joint + "RigAttachment"] = rbx(at - rest[part]["centre"])
    for name, at in attachments(body).items():
        if name == "Root_Att":
            continue  # Roblox's RootAttachment is the HumanoidRootPart's
        part = ATT_PART[name]
        out[part][name[: -len("_Att")] + "Attachment"] = rbx(at - rest[part]["centre"])
    return out


def lua_num(c):
    c = round(float(c), 4)
    return f"{c:.4f}".rstrip("0").rstrip(".") if abs(c) >= 1e-4 else "0"


def lua_vec(v):
    return "{ " + ", ".join(lua_num(c) for c in v) + " }"


OUTFITS_HEAD = "local outfits: { [string]: Outfit } = {"


def old_tail(path):
    """What stands after the outfits, by hand: the cuts of the outfits (Data/StarterOutfits, Data/RewardOutfits)."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    return lines[lines.index("}", lines.index(OUTFITS_HEAD)) + 1 :]


def old_outfits(path):
    """The outfit entries of the file written before (their lines as they stand), in order: an outfit not rebuilt now
    keeps its entry (R03 built only its four; R02's stay as imported)."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    head = OUTFITS_HEAD
    if head not in lines:
        return []
    blocks, cur, oid = [], None, None
    for ln in lines[lines.index(head) + 1 :]:
        if ln == "}":
            break
        m = re.match(r"^\t(\w+) = \{$", ln)
        if m and cur is None:
            cur, oid = [ln], m.group(1)
            continue
        if cur is not None:
            cur.append(ln)
            if ln == "\t},":
                blocks.append((oid, cur))
                cur = None
    return blocks


def swing_lua(sw, rest):
    hinge = rbx(sw["hinge"] - rest[sw["part"]]["centre"])
    most = f", most = {lua_num(sw['most'])}" if sw.get("most") is not None else ""
    return f"{{ hinge = {lua_vec(hinge)}, amp = {lua_num(sw['amp'])}{most} }}"


def glow_lua(g, rest):
    local = rbx(g["at"] - rest[g["part"]]["centre"])
    sw = f", swing = {swing_lua(g['swing'], rest)}" if g.get("swing") else ""
    if not g.get("light"):  # Neon only (R04)
        return f'{{ part = "{g["part"]}", at = {lua_vec(local)}, color = "{g["color"]}", size = {lua_num(g["size"])}{sw} }}'
    return (
        f'{{ part = "{g["part"]}", at = {lua_vec(local)}, color = "{g["color"]}", light = "{g["light"]}", '
        f'size = {lua_num(g["size"])}, range = {lua_num(g["range"])}, brightness = {lua_num(g["brightness"])}{sw} }}'
    )


def outfit_lines(oid, o, rest):
    lines = [f"\t{oid} = {{"]
    lines.append("\t\tlayers = { " + ", ".join(f'"{n}"' for n in o["layers"]) + " },")
    lines.append(f'\t\tkit = "{o["kit"]}",')
    lines.append("\t\tpieces = {")
    for pname in sorted(o["pieces"]):
        lines.append(f'\t\t\t{pname} = "{o["pieces"][pname]}",')
    lines.append("\t\t},")
    lines.append("\t\trigid = {" + ",".join(f" {n} = true" for n in sorted(o["rigid"])) + (" }," if o["rigid"] else "},"))
    if o.get("swing"):
        lines.append("\t\tswing = {")
        for pname in sorted(o["swing"]):
            lines.append(f"\t\t\t{pname} = {swing_lua(o['swing'][pname], rest)},")
        lines.append("\t\t},")
    if o.get("glow"):
        lines.append(f"\t\tglow = {glow_lua(o['glow'], rest)},")
    if o.get("glows"):
        lines.append("\t\tglows = {")
        for g in o["glows"]:
            lines.append(f"\t\t\t{glow_lua(g, rest)},")
        lines.append("\t\t},")
    if o.get("hood"):
        lines.append("\t\thood = true,")
    if o.get("hair"):
        lines.append(f'\t\thair = "{o["hair"]}",')
    lines.append("\t},")
    return lines


def write_luau(path, body, rest, rigs, outfits):
    feet = min(body.part_boxes[p][0].z for p in ("LeftFoot", "RightFoot"))
    hip = body.joints["LeftHip"].z
    lines = [
        "--!strict",
        "-- GENERATED by tools/postac/roblox_b.py (postac integration R02-R04, 2026-12-16): body B v3 (tools/postac/cialo_b.py)",
        "-- and its outfits as Roblox imports them (Downloads\\do_wgrania\\postac-R0N). Roblox axes: X = the figure's right, Y",
        "-- up, -Z its front. `parts`: each body part's rest centre (from the root joint) and size, the size its MeshPart",
        "-- has before the body sliders; `attachments`: the part-local rig and accessory attachments (an import that made",
        "-- none gets these, Util/BodyB). `outfits`: the layered layers bottom to top (Assets.Layered.<asset>), the kit of",
        "-- static stand-ins (Assets.BodyB.<kit>: every layer cut by body part for a figure no layered clothing fits on,",
        "-- `<layer>__<part>`) and its rigid pieces worn in the game too (R03: `swing` = a piece on a bone of its own swinging",
        "-- round its hinge, part-local, Controllers/ClothController), and the glow of a lit gem or lantern (a Neon ball and a",
        "-- PointLight, part-local; `glows` from R03, swinging with its piece; R04: no `light` = Neon only). An outfit not",
        "-- rebuilt keeps its entry. Looks only.",
        "",
        "export type Vec = { number }",
        "export type Part = { at: Vec, size: Vec }",
        "export type Swing = { hinge: Vec, amp: number, most: number? }",
        "export type Glow = {",
        "\tpart: string,",
        "\tat: Vec,",
        "\tcolor: string,",
        "\tlight: string?, -- nil: Neon only, no PointLight (R04)",
        "\tsize: number,",
        "\trange: number?,",
        "\tbrightness: number?,",
        "\tswing: Swing?, -- swings with that rigid piece (the same hinge)",
        "}",
        "export type Outfit = {",
        "\tlayers: { string },",
        "\tkit: string,",
        "\tpieces: { [string]: string }, -- stand-in or rigid piece -> the body part it goes on",
        "\trigid: { [string]: boolean }, -- pieces worn in the game too (not covered by a layer)",
        "\tswing: { [string]: Swing }?, -- rigid pieces swinging round a hinge on their part",
        "\tglow: Glow?,",
        "\tglows: { Glow }?,",
        "\thood: boolean?, -- a hood among the layers: the hair is not drawn",
        "\t-- the hair under its headwear (head B: Logic/HeadPieces.hairMode); nil = Data/HeadB.OUTFIT_HAIR, else by `hood`",
        "\thair: (\"all\" | \"low\" | \"none\")?,",
        "\t-- 2026-12-26 (Data/RewardOutfits): the outfit's own rigid piece in a kit of its own (Assets.BodyB.<kit>), wearing its",
        "\t-- own maps; the outfit is worn in its colour map only (Util/BodyB.ready waits for both)",
        "\tornament: { kit: string, piece: string, part: string }?,",
        "}",
        "",
        "local RewardOutfits = require(\"./RewardOutfits\")",
        "local StarterOutfits = require(\"./StarterOutfits\")",
        "",
        "local OutfitsB = {}",
        "",
        "-- the hip joint over the soles at scale 1 (the block body: 2.04)",
        f"OutfitsB.LEGS = {hip - feet:.4f}",
        "",
        "OutfitsB.parts = table.freeze({",
    ]
    for p in PARTS:
        lines.append(f"\t{p} = {{ at = {lua_vec(rest[p]['at'])}, size = {lua_vec(rest[p]['size'])} }},")
    lines += ["} :: { [string]: Part })", "", "OutfitsB.attachments = table.freeze({"]
    for p in PARTS:
        lines.append(f"\t{p} = table.freeze({{")
        for name in sorted(rigs[p]):
            lines.append(f"\t\t{name} = {lua_vec(rigs[p][name])},")
        lines.append("\t} :: { [string]: Vec }),")
    lines += ["} :: { [string]: { [string]: Vec } })", "", OUTFITS_HEAD]
    kept, tail = old_outfits(path), old_tail(path)
    for oid, block in kept:
        lines.extend(outfit_lines(oid, outfits[oid], rest) if oid in outfits else block)
    for oid, o in outfits.items():
        if oid not in dict(kept):
            lines.extend(outfit_lines(oid, o, rest))
    lines += ["}"] + tail
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# ---------------------------------------------------------------------------------------------------------------


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--data", default="")
    ap.add_argument("--only", default=",".join(OUTFITS))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    templates = args.templates.rstrip("/") + "/"
    lclib.clear()
    r = bpy.context.scene.render
    r.threads_mode = "FIXED"
    r.threads = 1
    body = cialo_b.build(templates)
    body.arm.name = "Armature"
    body_cage(body, templates)
    cover = cage_coverage(body)
    rest = part_rest(body)
    rigs = rig_attachments(body, rest)
    body_atlas(body, args.out)
    report = {"klatka_ciala": {"uv_najgorzej": round(body.cage_uv_worst, 5),
                               "szew_rozrzut": round(body.cage_seam_spread, 4), "czesci": cover}}
    print("body cage", json.dumps(report["klatka_ciala"], ensure_ascii=False))
    outfits = {}
    for oid in args.only.split(","):
        outfits[oid] = export_outfit(body, oid, OUTFITS[oid], args.src, args.out, report)
        print(oid, json.dumps(report[oid], ensure_ascii=False))
    export_body(body, args.out)
    with open(os.path.join(args.out, "raport.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    if args.data:
        write_luau(args.data, body, rest, rigs, outfits)
        print("data", args.data)


if __name__ == "__main__":
    main()
