"""The landmark models of the open world's regions and passes (swiat R03/R04/R05, owner-accepted 2026-12-17; art in
art/zespol/swiat/<x>/, each with its build.py and WPISY.md): the Meadows' windmill, Duskwood's Heart of the Forest,
the Ashen volcano (variant A), Frostpeak's Wyrm Spire, the Wolf Gorge watchtower and gate, the burnt bridge by the
Spalony Bród ford and the two guardians at the foot of the Popielne Schody; R05: the outposts' set (gate, wagon,
stable, board, signpost, campfire: one Import 3D file whose pieces the game places one by one at every outpost), the
Witch's Hut on stilts (Duskwood), the Whispering Circle (the Meadows' Wolf Hills) and the Ice Watch (Frostpeak);
R08: the monster camps (the bandits' and the goblins' camps on the Meadows, the trolls' village and the cultists'
settlement in Duskwood, the orcs' camp in Ashen): each one Import 3D file over 30 000 triangles as a whole, its meshes
merged by material under the one-mesh budget (`meshMax`), the collision fitted from its parts (palisade stakes chained
into wall runs, huts and props as boxes, boardwalks and ramps as walkable slabs; gates, breaches and plazas open).

For each model this script
  * reads the accepted GLB (Blender units = studs, x right, y back, z up; the front faces -Y),
  * renames every mesh "<part>__<RobloxMaterial>" (Util/KitAssets.paintNamed reads the material from the ending, the
    colour from the data), drops what the game does not take (the guardians' stair-and-gate set: the pass's terrain
    stairs climb there; the burnt ford's guard post: it would stand in the canyon's wall),
  * exports <glb_out>/<name>.glb for Import 3D with the 1-stud marker cube `<name>__ref` at the origin
    (tools/studio/sort_imports.luau files `world_*_NN` into ReplicatedStorage.Assets.Kit.world),
  * writes src/shared/Data/WorldModels/Models/<name>.luau: the box (marker excluded), the colour of every mesh, the
    transparent and shadowless ones, the invisible collision (boxes, ramps, cylinders; Util/TownModels.collide), the
    point lights (the centres of the lantern glass islands plus a few named ones), the windmill's sails (spin).

Where each model stands in the world, its ground fit and terrain pads: Data/WorldModels (placements), placed by
World/WorldModelWriter with the open-world prototype on.

    /tmp/bpyenv/bin/python tools/kit/world_models.py --art art/zespol/swiat --glb <out dir> [name ...]
"""
import heapq
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_argv = sys.argv
sys.argv = [sys.argv[0]]  # town_models reads its own arguments on import: none here
import town_models as tm  # noqa: E402

sys.argv = _argv

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

args = sys.argv[1:]


def arg(name, default=None):
    return args[args.index(name) + 1] if name in args else default


ART = arg('--art', os.path.join(HERE, '..', '..', 'art', 'zespol', 'swiat'))
GLB = arg('--glb')
DATA = arg('--data', os.path.join(HERE, '..', '..', 'src', 'shared', 'Data', 'WorldModels', 'Models'))
ONLY = [a for a in args if a.startswith('world_')]

# Material ending of a mesh by the art's material key (the WPISY tables; first exact key, then the default)
MAT = {
    'dach': 'RoofShingles', 'deski': 'WoodPlanks', 'drewno': 'Wood', 'jasne': 'WoodPlanks', 'listwy': 'Wood',
    'belki': 'Wood', 'kora': 'Wood', 'sloj': 'Wood', 'rzezba': 'Wood', 'drewno_jasne': 'WoodPlanks',
    'gniazdo': 'Wood', 'wegiel': 'Wood', 'skrzydla_drewno': 'Wood',
    'k_dark': 'Cobblestone', 'k_light': 'Cobblestone', 'k_mid': 'Cobblestone', 'k_v': 'Cobblestone',
    'fuga': 'Concrete', 'kamien': 'Cobblestone', 'kamien_c': 'Cobblestone', 'kamien_j': 'Cobblestone',
    'brod': 'Slate', 'brod2': 'Slate', 'skala': 'Slate', 'skala_ciemna': 'Rock', 'bruk': 'Cobblestone',
    'szczelina': 'Slate', 'bazalt': 'Basalt', 'bazalt2': 'Basalt', 'bazalt_j': 'Basalt', 'twarz': 'Basalt',
    'metal': 'Metal', 'skrzydla_metal': 'Metal', 'zelazo': 'Metal', 'braz': 'Metal', 'zloto': 'Metal',
    'luska': 'Metal', 'ogien': 'Neon', 'plomien': 'Neon', 'zar': 'Neon', 'okno': 'Neon', 'lampa': 'Neon',
    'lod_blask': 'Neon', 'trawa': 'Grass', 'trawa2': 'Grass', 'mech': 'Grass', 'mech2': 'Grass',
    'kwiat': 'SmoothPlastic', 'sciezka': 'Ground', 'popiol': 'Slate', 'popiol2': 'Slate', 'sadza': 'Slate',
    'plotno': 'Fabric', 'skrzydla_plotno': 'Fabric', 'worek': 'Fabric', 'lina': 'Fabric', 'sztandar': 'Fabric',
    'tynk': 'Plaster', 'snieg': 'Snow', 'szron': 'Snow', 'lod': 'Ice', 'kosc': 'SmoothPlastic',
    'kosc_ciemna': 'SmoothPlastic', 'jajo': 'SmoothPlastic',
    # R05 (posterunek, chata-wiedzmy, krag-kamieni, lodowa-straznica)
    'czerwien': 'SmoothPlastic', 'kamien2': 'Cobblestone', 'kamien3': 'Cobblestone', 'pal': 'Wood', 'pal2': 'Wood',
    'stare': 'WoodPlanks', 'skora': 'Fabric', 'siano': 'Grass', 'siano2': 'Grass', 'woda': 'Glass',
    'papier': 'SmoothPlastic', 'papier2': 'SmoothPlastic', 'biel': 'SmoothPlastic', 'koc': 'Fabric', 'kolo': 'Wood',
    'kon1': 'SmoothPlastic', 'kon1g': 'SmoothPlastic', 'kon2': 'SmoothPlastic', 'kon2g': 'SmoothPlastic',
    'kopyto': 'SmoothPlastic', 'oko': 'SmoothPlastic', 'plotno2': 'Fabric',
    'bloto': 'Mud', 'bloto2': 'Mud', 'deski2': 'WoodPlanks', 'deski3': 'WoodPlanks', 'drzwi': 'WoodPlanks',
    'grzyb': 'SmoothPlastic', 'grzyb2': 'SmoothPlastic', 'grzyb_sw': 'Neon', 'kladka': 'WoodPlanks',
    'kladka2': 'WoodPlanks', 'kociol': 'Metal', 'koszula': 'Fabric', 'krolik': 'Fabric', 'latka': 'Fabric',
    'lawenda': 'Grass', 'nos': 'SmoothPlastic', 'oczy': 'Neon', 'oko_k': 'SmoothPlastic', 'palka': 'Grass',
    'podbitka': 'WoodPlanks', 'porost': 'Grass', 'pysk': 'SmoothPlastic', 'rdza': 'CorrodedMetal',
    'sowa': 'SmoothPlastic', 'sowa2': 'SmoothPlastic', 'sowa3': 'SmoothPlastic', 'spodnie': 'Fabric',
    'sznur': 'Fabric', 'trzcina': 'Grass', 'ucho_in': 'SmoothPlastic', 'wnetrze': 'Neon', 'wywar': 'Neon',
    'ziola': 'Grass', 'ziola2': 'Grass', 'eliksir_b': 'Neon', 'eliksir_f': 'Neon', 'eliksir_n': 'Neon',
    'eliksir_r': 'Neon', 'eliksir_z': 'Neon',
    'glog': 'Grass', 'kwiat_b': 'SmoothPlastic', 'kwiat_f': 'SmoothPlastic', 'kwiat_r': 'SmoothPlastic',
    'kwiat_z': 'SmoothPlastic', 'runa': 'Neon', 'trawa3': 'Grass', 'wosk': 'SmoothPlastic', 'wstazka_c': 'Fabric',
    'wstazka_n': 'Fabric', 'wstazka_z': 'Fabric', 'zdzblo': 'Grass', 'zdzblo2': 'Grass', 'ziemia': 'Ground',
    'futro': 'Fabric', 'herb': 'SmoothPlastic', 'lod2': 'Ice', 'skala2': 'Slate',
}

WARM = '#FFA857'


def box(x, y, z, yaw=None):
    return {'kind': 'box', 'x': x, 'y': y, 'z': z, 'yaw': yaw}


def ramp(x, y, z, base, yaw=None):
    """y = (low end, high end), z = (height at the low end, at the high end); `yaw` turns it about its centre (as a
    box: degrees, counter-clockwise from above)."""
    return {'kind': 'ramp', 'x': x, 'y': y, 'z': z, 'base': base, 'yaw': yaw}


def cyl(c, r, z):
    return {'kind': 'cyl', 'c': c, 'r': r, 'z': z}


def light(p, rng, bright, color=WARM, lamp=True):
    return {'p': p, 'range': rng, 'brightness': bright, 'color': color, 'lamp': lamp}


def rotated_box(cx, cy, hx, hy, z, yaw):
    return box((cx - hx, cx + hx), (cy - hy, cy + hy), z, yaw)


def frame_pt(f, lx, ly):
    """The art's point (lx, ly) of the local frame f = (x, y, rz) (its `place`) in the scene's plan."""
    x, y, rz = f
    c, s_ = math.cos(rz), math.sin(rz)
    return (x + lx * c - ly * s_, y + lx * s_ + ly * c)


def frame_box(f, x, y, z, kind='box'):
    """A box of the local frame f = (x, y, rz) (x, y ranges in it) as a turned box of the scene."""
    cx, cy = frame_pt(f, (x[0] + x[1]) / 2, (y[0] + y[1]) / 2)
    out = rotated_box(round(cx, 2), round(cy, 2), round((x[1] - x[0]) / 2, 2), round((y[1] - y[0]) / 2, 2),
                      (round(z[0], 2), round(z[1], 2)), round(math.degrees(f[2]) % 180.0, 1))
    out['kind'] = kind
    return out


def truss(f, lx, ly, z0, z1):
    """A ladder's climbable truss (2 x 2 across) at the local point (lx, ly) of frame f, from z0 up to at least z1 (the
    TrussPart's height in whole 2-stud sections)."""
    h = max(2.0, 2.0 * math.ceil((z1 - z0) / 2.0 - 1e-6))
    return frame_box(f, (lx - 1.0, lx + 1.0), (ly - 1.0, ly + 1.0), (z0, z0 + h), 'truss')


def ladder_truss(f, lx, ly, z0, top):
    """A lookout's ladder: its climbable truss with the top exactly at `top` (level with the floor or the rail the
    player steps over) and its foot at z0 or up to 2 studs under it, in the ground."""
    h = 2.0 * math.ceil((top - z0) / 2.0 - 1e-6)
    return frame_box(f, (lx - 1.0, lx + 1.0), (ly - 1.0, ly + 1.0), (top - h, top), 'truss')


def ring_box(c, r, a, b, half, z):
    """A box along the chord of the ring of radius r round c between the angles a and b (degrees), `half` wide either side."""
    m, w = math.radians((a + b) / 2), math.radians(b - a) / 2
    d = r * math.cos(w * 0.6)  # between the chord and the arc
    return rotated_box(round(c[0] + d * math.cos(m), 2), round(c[1] + d * math.sin(m), 2), half, round(r * math.sin(w), 2), z,
                       round(math.degrees(m) % 180.0, 1))


# the Dragon Temple's low bowls of cold fire (swiat.smocza-swiatynia v02)
TEMPLE_BOWLS = [(-13.4, -49.4), (13.4, -49.4), (-13.6, -74.4), (13.6, -74.4), (-46.48, -55.46), (-46.48, -68.54)]


def walk_segment(a, b, half, top):
    """A box along the segment a -> b (Blender x, y), `half` wide either side, its top at `top`."""
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    yaw = math.degrees(math.atan2(dy, dx))
    return rotated_box(cx, cy, length / 2 + 0.5, half, (top - 0.5, top), yaw)


WALKWAY = [(-5.0, -64.0), (-6.5, -50.0), (-1.5, -38.0), (0.8, -30.0), (0.5, -23.5)]


# the Fisher's Haven's wagon stop (przystan-rybaka/build.py wagon_stop)
HAVEN_STOP = (35.2, -49.0, -math.pi / 2 + 0.05)
# the wattle fence on the crest of its grass bank (build.py BANK_FENCES): each stretch with the ground at its ends
HAVEN_FENCE = [((-9.0, -63.2, 8.0), (-4.6, -64.6, 7.9)), ((-4.6, -64.6, 7.9), (-0.4, -65.1, 7.6)),
               ((9.4, -64.7, 6.7), (13.2, -63.0, 6.0))]


def fence_box(a, b):
    """A thin box along a low fence from a to b (x, y, the ground's height), from under the ground to its top."""
    (x0, y0, z0), (x1, y1, z1) = a, b
    return rotated_box(round((x0 + x1) / 2, 2), round((y0 + y1) / 2, 2), round(math.hypot(x1 - x0, y1 - y0) / 2 + 0.2, 2), 0.25,
                       (round(min(z0, z1) - 0.6, 2), round(max(z0, z1) + 2.1, 2)), round(math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180, 1))


# ------------------------------------------------------------------------------------------------ the models
# rename: (object name) -> (part base, material key) or None to keep the name as it is ("<part>__<Mat>" already)
def prefixed(prefix):
    def f(name):
        key = name[len(prefix) + 1:] if name.startswith(prefix + '_') else name
        return '%s_%s' % (prefix, key), key
    return f


def guardians_name(name):
    statue, key = name.split('__')
    return '%s_%s' % (statue.replace('posag_', ''), key), key


K = 1.06  # the guardians' scale in the art (build.py STATUE_K): plinth 15.2 x 15.2 x 5.9 before it

def slice_points(objs, prefix, plane):
    """The points where the edges of the meshes named `prefix`... cross the plane `plane` (a function of a point, zero
    on it), with the edges' points under it left out."""
    out = []
    for ob in objs:
        if not ob.name.startswith(prefix):
            continue
        mw = ob.matrix_world
        ps = [mw @ v.co for v in ob.data.vertices]
        ds = [plane(p) for p in ps]
        for e in ob.data.edges:
            a, b = e.vertices
            if (ds[a] < 0) != (ds[b] < 0):
                out.append(ps[a].lerp(ps[b], ds[a] / (ds[a] - ds[b])))
    return out


def runs(numbers):
    """The sorted whole numbers in their runs without a gap."""
    out = []
    for n in numbers:
        if out and out[-1][-1] == n - 1:
            out[-1].append(n)
        else:
            out.append([n])
    return out


SPECS = {
    # Szepczące Łąki: the post windmill on its knoll; the sails turn about the hub (WPISY: glTF (0, 30.1, 7.6))
    'world_windmill_01': {
        'art': 'wiatrak/v02.glb', 'source': 'swiat.wiatrak v02',
        'rename': prefixed('wiatrak'),
        'mats': {'k_cieply': 'Cobblestone', 'fuga': 'Concrete', 'jasne2': 'WoodPlanks', 'jasne3': 'WoodPlanks', 'drzwi2': 'WoodPlanks',
                 'dach2': 'RoofShingles', 'dach3': 'RoofShingles', 'belki2': 'Wood', 'okiennica': 'WoodPlanks',
                 'okiennica2': 'WoodPlanks', 'strzecha': 'Grass', 'strzecha2': 'Grass', 'zboze': 'Grass', 'rzysko': 'Ground',
                 'plotno3': 'Fabric', 'worek2': 'Fabric', 'kwiat_c': 'SmoothPlastic', 'lisc': 'Grass', 'lisc2': 'Grass',
                 'jablko': 'SmoothPlastic', 'kura': 'SmoothPlastic', 'kura2': 'SmoothPlastic', 'grzebien': 'SmoothPlastic',
                 'skrzydla_deski': 'WoodPlanks', 'skrzydla_deski2': 'WoodPlanks', 'skrzydla_plotno2': 'Fabric',
                 'skrzydla_sznur': 'Fabric'},
        # the miller's yard, its bank and the path's bed: the terrain follows the art's ground
        'relief': {'names': ['wiatrak_trawa_', 'wiatrak_trawa2_', 'wiatrak_sciezka_', 'wiatrak_rzysko_'], 'least': -2.5, 'step': 2.5,
                   'down': 0.2, 'even': 1.0, 'skirt': 1},
        'shadowless': ['wiatrak_trawa3', 'wiatrak_kwiat', 'wiatrak_kwiat_c', 'wiatrak_siano', 'wiatrak_ogien'],
        'lamps': {'wiatrak_ogien': (16, 1.2)},
        'collide': [],
        'collide_fn': lambda objs, spec: art_scene_solids('wiatrak/build.py'),
        'spin': {'prefix': 'wiatrak_skrzydla', 'p': (0, -7.6, 30.1)},
    },
    # Mroczny Bór: the Heart of the Forest (v03): the hollow trunk is walked through, past the heart; the stair and the gallery
    # round the trunk are walked too (the art lists what is solid)
    'world_heart_tree_01': {
        'art': 'serce-puszczy/v03.glb', 'source': 'swiat.serce-puszczy v03',
        'rename': None,
        'transparent': {'Drzewo_Woda': 0.25},
        'shadowless': ['Drzewo_Serce', 'Drzewo_SerceJ', 'Drzewo_Zyla', 'Drzewo_Grzyb', 'Korzenie_Grzyb', 'Korzenie_Zyla', 'Lud_Grzyb',
                       'Lud_Lina', 'Lud_Ogien', 'Lud_Runy', 'Lud_Sciezka', 'Lud_Ziemia', 'Latarnie_Ogien', 'Poszycie_Grzyb',
                       'Poszycie_Paproc', 'Poszycie_PaprocJ', 'Poszycie_Mech', 'Poszycie_MechJ'],
        'lamps': {'Latarnie_Ogien': (16, 1.4)},
        'lights': [
            light((0, -10, 8), 30, 1.8, '#FFB35C'),  # the folk's side of the hollow, behind the north door
            light((0, 2.1, 12.6), 44, 1.6, '#6FF0D2', lamp=False),  # the heart (2026-12-25: 2.6 drowned the trunk's foot in green)
            light((0, 27, 9), 34, 1.6, '#6FF0D2', lamp=False),  # its light on the south sill and the path
            light((6.6, 82, 12), 24, 1.2, '#6FF0D2', lamp=False),  # the seed lamps under the south gate
            light((-24, 40, 6), 18, 1.2, '#FFB35C'),  # the round door by the heart's gate
            # 2026-12-25: a weak neutral light by the side roots, west and east, nearly black even by day
            light((-62, 20, 14), 40, 0.7, '#E6E2D4', lamp=False), light((42, 40, 14), 40, 0.7, '#E6E2D4', lamp=False),
        ],
        'collide': [],
        'collide_fn': lambda objs, spec: art_scene_solids('serce-puszczy/build.py'),
    },
    # Spalone Pustkowia: the living volcano (variant A), a far backdrop: no collision, no lantern lights
    'world_volcano_01': {
        'art': 'wulkan/v02a.glb', 'source': 'swiat.wulkan v02a',
        'rename': lambda n: (n, n.split('_', 1)[1]),
        'mats': {'Skala': 'Basalt', 'Popiol': 'Slate', 'Kolumny': 'Basalt', 'Sciezka': 'Basalt',
                 'Pioropusz_Dol': 'SmoothPlastic', 'Pioropusz_Gora': 'SmoothPlastic', 'Lawa': 'Neon',
                 'Latarnie': 'Neon'},
        # the art keeps its colours in the vertex colours, which Import 3D drops: the WPISY fallbacks
        'colors': {'Wulkan_Skala': '#34343A', 'Wulkan_Popiol': '#8E867B', 'Wulkan_Kolumny': '#2E2D33',
                   'Wulkan_Sciezka': '#221E2A', 'Wulkan_Pioropusz_Dol': '#8E847D',
                   'Wulkan_Pioropusz_Gora': '#B3ABA3', 'Wulkan_Lawa': '#FF7A1E', 'Wulkan_Latarnie': '#FFB35C'},
        'transparent': {'Wulkan_Pioropusz_Gora': 0.3},
        'shadowless': ['Wulkan_Pioropusz_Dol', 'Wulkan_Pioropusz_Gora'],
        'lights': [light((30, 70, 376), 60, 4, '#FF7A30', lamp=False)],  # the caldera's lake under the plume
        'collide': [],
    },
    # Lodowe Szczyty: the Wyrm Spire (v02), a skyline landmark behind the east rim: no collision, no lights
    'world_wyrm_spire_01': {
        'art': 'iglica-wyrmow/v02.glb', 'source': 'swiat.iglica-wyrmow v02',
        'rename': prefixed('Iglica'),
        'mats': {'lod': 'Glass', 'skala': 'Slate', 'skala_ciemna': 'Rock', 'snieg': 'Snow'},
        'transparent': {'Iglica_lod': 0.4},
        'collide': [],
    },
    # Wilczy Wąwóz: the guards' tower on the gorge's right side, the gate to the bastion in the left cliff (v04): the
    # passage 17.6 wide; the stone stair, the guards' room, the gate's walk, the timber stair and the crown are walked
    'world_gorge_tower_01': {
        'art': 'wieza-wawozu/v04.glb', 'source': 'swiat.wieza-wawozu v04',
        'rename': prefixed('wieza'),
        'drop': ['world_gorge_tower_01__ref'],
        'mats': dict([('%s%d' % (k, n), MAT[k]) for k in ('k_dark', 'k_light', 'k_mid', 'k_v', 'fuga') for n in range(2, 7)],
                     sztandar2='Fabric', dach2='RoofShingles', skala='Rock', skala2='Rock', rzezba='Slate', woda='Glass',
                     papier='Fabric', szczelina='Slate', siano='Grass'),
        'lamps': {'wieza_ogien': (16, 1.3)},
        'shadowless': ['wieza_ogien', 'wieza_plomien', 'wieza_zar', 'wieza_okno'],
        'lights': [light((22.9, -1.7, 46.0), 60, 2.5, '#FF8A3A', lamp=False),  # the signal fire
                   light((12.9, -18.6, 4.5), 24, 1.6, '#FF9950', lamp=False),  # the fire at the foot
                   light((17.2, -2.4, 24.0), 18, 1.4, '#FF9950', lamp=False)],  # the hearth
        'fx': [{'kind': 'smoke', 'p': (22.9, -1.7, 51.0), 'color': '#5A5A60'}],
        'collide': [],
        'collide_fn': lambda objs, spec: art_namespace('wieza-wawozu/build.py')['collision'](box, ramp, cyl),
    },
    # Spalony Bród: the burnt bridge beside the ford (v01); the road runs along the ford's stones (x 24 .. 28)
    # Popielne Schody: the two guardians flanking the stairs' foot (v01; the stair-and-gate set stays out)
    'world_ash_guardians_01': {
        'art': 'posagi-schodow/v01.glb', 'source': 'swiat.posagi-schodow v01',
        'rename': guardians_name,
        'drop': ['schody_brama'],
        'mats': {'lod': 'Ice'},
        'lamps': {'topor_plomien': (22, 1.5), 'tarcza_plomien': (22, 1.5)},
        'collide': [
            rotated_box(-18, -4, 7.6 * K, 7.6 * K, (-1, 5.9 * K), 8),  # the plinths, turned 8 deg to the road
            rotated_box(18, -4, 7.6 * K, 7.6 * K, (-1, 5.9 * K), -8),
            rotated_box(-18, -4, 6.0, 5.0, (5.9 * K, 44), 8),  # the figures
            rotated_box(18, -4, 6.0, 5.0, (5.9 * K, 44), -8),
        ],
    },
    # Wiedźmie Moczary (Duskwood): the witch's hut on stilts over the bog (v01); the origin is the water level under
    # the hut, the porch, steps, islet and boardwalk to the shore face -Y. Walkable: the deck (6), the steps down to the
    # islet (1.1), the boardwalk (1.35); the walls, the cauldron and the cage (its captive stays inside) collide.
    'world_witch_hut_01': {
        'art': 'chata-wiedzmy/v02.glb', 'source': 'swiat.chata-wiedzmy v02',
        'rename': prefixed('chata'),
        'mats': {'hat': 'RoofShingles', 'hat2': 'RoofShingles', 'hat3': 'RoofShingles', 'wstega': 'Fabric', 'wstega2': 'Fabric',
                 'mosiadz': 'Metal', 'miedz': 'Metal', 'kamien4': 'Slate', 'kamien2': 'Slate', 'drewno_ciete': 'Wood', 'paproc': 'Grass',
                 'dzbanek': 'SmoothPlastic', 'dzbanek2': 'SmoothPlastic', 'grzyb_f': 'SmoothPlastic', 'kamizelka': 'Fabric',
                 'obrus': 'Fabric', 'porcelana': 'SmoothPlastic', 'slimak': 'SmoothPlastic', 'ropucha': 'SmoothPlastic',
                 'ropucha2': 'SmoothPlastic', 'pysk_r': 'SmoothPlastic', 'skrzydlo': 'Fabric', 'skrzydlo2': 'Fabric', 'szklo': 'Glass',
                 'plyn': 'Neon', 'aksolotl': 'SmoothPlastic', 'dynia': 'SmoothPlastic', 'dynia2': 'SmoothPlastic',
                 'atrament': 'SmoothPlastic', 'plomyk': 'Neon',
                 'ciemno': 'SmoothPlastic'},
        'transparent': {'chata_szklo': 0.6},
        'lamps': {'chata_ogien': (14, 1.1)},
        'lights': [
            light((0.2, -2.0, 9.5), 12, 1.0, '#FFA352'),  # the door ajar
            light((0.5, -2.6, 18.6), 10, 0.8, '#FFA352'),  # the round window
            light((-5.6, -15.5, 2.0), 20, 1.4, '#FF8030', lamp=False),  # the fire under the cauldron
            light((-5.6, -15.5, 6.0), 14, 0.8, '#73FF59', lamp=False),  # the brew's green glow
            light((-33.0, -8.4, 5.0), 18, 1.1, '#B9F0C8'),  # the great shelf of vials
            light((-17.7, -14.6, 5.4), 16, 1.0, '#7DF0DC'),  # the flask with its creature
            light((-45.5, -10.4, 5.0), 14, 0.8, '#7DF0DC'),  # the toadstools
            light((-33.8, -43.5, 5.0), 16, 1.0, '#FFB060'),  # the work bench
            light((6.6, -18.0, 5.0), 12, 0.9, '#FFB876'),  # the tea table
            light((32.0, -11.5, 4.2), 16, 0.9, '#B690FF'),  # the ring: three pools of the signs' light
            light((43.0, -34.5, 4.2), 16, 0.9, '#B690FF'),
            light((24.0, -38.5, 4.2), 16, 0.9, '#B690FF'),
        ],
        'fx': [
            {'kind': 'smoke', 'p': (8.6, 6.8, 27.6), 'color': '#B4CCA8'},  # the chimney (WPISY: greenish, wind +X)
            {'kind': 'fire', 'p': (-5.6, -15.5, 1.6)},  # under the cauldron
        ],
        'shadowless': ['chata_papier', 'chata_trzcina', 'chata_palka', 'chata_ziola', 'chata_ziola2', 'chata_lawenda', 'chata_paproc', 'chata_runa',
                       'chata_plomyk', 'chata_porost', 'chata_szklo', 'chata_plyn'],
        'collide': [
            box((-8.4, 8.4), (-6.6, 10.4), (5.4, 6.0)),  # the deck
            box((-6.4, 7.0), (-1.3, 9.4), (6.0, 15.5)),  # the hut's walls (the door is a picture)
            box((-7.9, -2.4), (-6.4, -5.8), (6.0, 8.8)),  # the porch rails either side of the steps
            box((2.8, 8.1), (-6.4, -5.8), (6.0, 8.8)),
            box((-8.0, -7.3), (-6.4, -1.0), (6.0, 8.8)),
            box((7.5, 8.2), (-6.4, -1.0), (6.0, 8.8)),
            box((-8.4, 8.4), (-7.4, 10.4), (0.4, 5.4)),  # the stilts' thicket under the deck
            ramp((-1.9, 1.9), (-12.9, -6.6), (1.1, 6.0), 0.4),  # the steps down to the islet
            cyl((-5.6, -15.5), 2.0, (1.0, 5.0)),  # the cauldron on its ring of stones
        ] + [walk_segment(a, b, 2.0, 1.35) for a, b in zip(WALKWAY, WALKWAY[1:])],
        # the turret, the tea table, the plaza's rim, the gate of roots, the ring's stones: the art's own list
        'collide_fn': lambda objs, spec: art_scene_solids('chata-wiedzmy/build.py'),
    },
    # Dolina Młyńska, Wilcze Wzgórza: the Whispering Circle on its hill's top (Data/Lands/millvale). The hill is its own: the
    # model sinks so its plateau (8 .. 8.9) lies on it and what lies past r 34 (its own slope, the path's foot and
    # lantern) stays out; the stones collide box by box, the gate (trilith) keeps its 5-stud passage.
    'world_whisper_circle_01': {
        'art': 'krag-kamieni/v02.glb', 'source': 'swiat.krag-kamieni v02',
        'rename': prefixed('krag'),
        # the hilltop with its bank and the avenue's bed down the hill: the terrain follows both
        'relief': {'names': ['krag_trawa', 'krag_ziemia'], 'step': 2.5, 'down': 0.2, 'skirt': 2},
        'mats': {'k_dark': 'Slate', 'k_light': 'Slate', 'k_mid': 'Slate', 'plyta': 'Cobblestone', 'plyta2': 'Cobblestone',
                 'plyta3': 'Cobblestone', 'glog2': 'Grass'},
        'transparent': {'krag_runa': 0.2},
        'shadowless': ['krag_zdzblo', 'krag_zdzblo2', 'krag_kwiat_b', 'krag_kwiat_f', 'krag_kwiat_r', 'krag_kwiat_z',
                       'krag_wstazka_c', 'krag_wstazka_n', 'krag_wstazka_z', 'krag_runa', 'krag_porost', 'krag_ogien'],
        'lights': [light(p, 18, 1.1) for p in ((4.0, 4.3, 13.6), (-5.9, 2.2, 10.1), (-3.3, -105.0, 6.7), (4.1, -94.0, 5.6),
                                              (-9.6, -78.5, 7.6), (-1.7, -64.0, 9.2), (-7.9, -50.5, 12.0), (5.6, -31.5, 11.8),
                                              (-5.6, -31.5, 11.8))] + [
            light(p, 8, 0.6) for p in ((-4.4, 3.0, 14.5), (12.3, -16.2, 9.6), (19.2, -6.8, 9.6), (-0.4, 20.4, 9.6), (-12.4, 16.2, 9.6))] + [
            light((-0.7, 17.4, 20.8), 16, 0.8, '#99CCFF', lamp=True),  # before the Whispering Stone
            light((0.0, -26.9, 21.9), 14, 0.6, '#99CCFF', lamp=True),  # under the gate's lintel
            light((0.2, 6.1, 15.6), 14, 0.9, '#99CCFF', lamp=True)],  # the stone in the hawthorn
        'collide': [],
        'collide_fn': lambda objs, spec: circle_collision(objs, spec),
    },
    # Lodowe Szczyty: the Ice Watch (v02), the order's ruined fortress on the knoll; the gate (17 x 14.5 under the
    # portcullis) faces -Y, the patrol road's square runs round it, the courtyard (y 13 .. 27) is the defenders' camp.
    'world_ice_watch_01': {
        'art': 'lodowa-straznica/v02.glb', 'source': 'swiat.lodowa-straznica v02',
        'rename': prefixed('straz'),
        'mats': {'k_dark': 'Slate', 'k_light': 'Slate', 'k_mid': 'Slate', 'k_v': 'Slate', 'fuga': 'SmoothPlastic',
                 'szczelina': 'SmoothPlastic', 'skala': 'Rock', 'skala2': 'Rock', 'lod': 'Glass', 'lod2': 'Glass',
                 'dach': 'Slate', 'listwy': 'Slate', 'posag': 'Slate', 'zbroja': 'Metal', 'zbroja2': 'Metal'},
        'transparent': {'straz_lod': 0.2, 'straz_lod2': 0.2},
        'lamps': {'straz_ogien': (20, 1.4), 'straz_okno': (14, 1.0)},
        'lights': [
            light((-1.5, 18.5, 2.5), 24, 1.6, '#FF9447', lamp=False),  # the defenders' fire in the courtyard
            light((-31.5, 2.0, 9.0), 14, 0.8, '#78DCFF', lamp=False),  # the crystals in the breach
            light((36.5, 6.0, 8.0), 14, 0.8, '#78DCFF', lamp=False),  # and in the fallen tower
            light((-12.8, 57.0, 7.4), 24, 1.6, '#8FDCFF', lamp=False),  # the cold fires behind the keep (v02)
            light((6.8, 57.0, 7.4), 24, 1.6, '#8FDCFF', lamp=False),
        ],
        'fx': [{'kind': 'fire', 'p': (-1.5, 18.5, 1.0)}],
        'collide': [
            box((-14, -8.5), (-4, 13), (0, 30)),  # the gatehouse's piers
            box((8.5, 14), (-4, 13), (0, 30)),
            box((-8.5, 8.5), (-4, 13), (14.6, 30)),  # over the passage (portcullis teeth at 15)
            box((-46, -36), (0, 5), (0, 18)),  # the curtain wall, its breach down to 7
            box((-36, -27), (0, 5), (0, 7)),
            box((-27, -14), (0, 5), (0, 18)),
            box((14, 30), (0, 5), (0, 18)),
            box((-50, -44), (-2, 40), (0, 16)),  # the corner and the side wall
            box((-24, 18), (27, 49), (0, 46)),  # the keep
            cyl((-27, 29.5), 8.4, (0, 57)),  # the intact round tower
            cyl((36.5, 6), 8.0, (0, 20)),  # the fallen one
            # the crag's rocks (v02: a broad foot, narrower over it) and the frozen fall between them
            box((43.8, 60.2), (18.4, 45.6), (-1.0, 10.7)),
            box((45.5, 58.5), (21.1, 42.9), (10.7, 29.1)),
            box((45.1, 66.9), (35.1, 56.9), (-1.0, 15.7)),
            box((47.3, 64.7), (37.3, 54.7), (15.7, 42.8)),
            box((64.4, 81.8), (19.0, 43.2), (-1.0, 13.9)),
            box((66.4, 81.6), (22.1, 45.9), (13.9, 37.6)),
            box((65.2, 78.8), (7.2, 20.8), (-1.0, 6.9)),
            box((66.6, 77.4), (8.6, 19.4), (6.9, 18.8)),
            box((45.2, 54.8), (10.5, 21.5), (-1.0, 5.0)),
            box((46.2, 53.8), (11.7, 20.3), (5.0, 13.7)),
            box((51.7, 71.5), (42.4, 60.1), (-1.0, 18.3)),
            box((54.2, 73.8), (44.4, 59.6), (18.3, 49.6)),
            box((73.2, 86.8), (12.4, 31.6), (-1.0, 9.4)),
            box((74.6, 85.4), (14.4, 29.6), (9.4, 25.6)),
            box((54.5, 74.0), (13.4, 30), (0, 10)),
            box((56, 72), (17, 30), (10, 22)),
            box((57, 71), (20, 34), (22, 47)),
            box((-13.8, -11.2), (-10.8, -8.2), (-1, 4)),  # the braziers' posts
            box((11.2, 13.8), (-10.8, -8.2), (-1, 4)),
            box((-27.4, -20.6), (-2.6, -1.4), (0, 8.6)),  # the weapon rack
            box((17.2, 26.2), (-5.8, -1.6), (0, 5.4)),  # the frozen crates and barrels
            box((15.2, 18.2), (-11.8, -6.2), (0, 2.4)),
            box((17.2, 25.8), (-18.6, -15.4), (0, 3.4)),  # the sledge
            cyl((-1.5, 18.5), 2.2, (0, 2.5)),  # the courtyard's fire
            box((-20.2, -17.8), (-12.7, -10.3), (-1, 8.4)),  # the lantern pillars (v02)
            box((29.3, 31.7), (-12.7, -10.3), (-1, 8.4)),
            box((-49.5, -44.5), (40, 42.6), (-3, 12.5)),  # the side wall's broken end
            box((-49, -45), (42.6, 45.4), (-3, 8)),
            box((-48.8, -45.1), (45.4, 48.6), (-3, 3.6)),
            # the keep's rear: the buttresses, the stone knights' plinths, the portal's steps and its ice, the bowls' posts
            *[box((u - 1.5, u + 1.5), (49, 53.4), (-1, 9.5)) for u in (-22.6, -9.6, 3.6, 16.6)],
            *[box((c - 2, c + 2), (49, 52.4), (-0.5, 8)) for c in (-16.1, 10.1)],
            box((-8.6, 2.6), (49, 52.4), (-0.4, 0.55)),
            box((-7.4, -4.4), (49, 52), (0.5, 8)),
            box((-0.8, 1.6), (49, 52), (0.5, 8)),
            *[box((x - 1.5, x + 1.5), (55.5, 58.5), (-1, 5.5)) for x in (-12.8, 6.8)],
            # the frozen knights (KNIGHTS)
            *[cyl(c, 1.9, (-0.5, 5.6)) for c in ((52.6, -3.4), (59.5, 1.4), (84.6, -5.2), (74.3, 0.7), (45.5, -9.0),
                                                 (-21.5, 67.0), (18.5, 69.0))],
        ],
    },
    # Lodowe Szczyty: the Ruins of the Dragon Temple (v02, swiat.smocza-swiatynia): the origin is the snow before the
    # stairs, the platform's floor at 9 (x -34 .. 34, y -16 .. 36), the twelve steps (22 wide) from y -34, the path with
    # its two waymark posts to y -64 at -Y; the colonnade's six vertebra pillars, the hall's broken side walls under
    # the ribs (left side and the ridge's front fallen), the back wall (the dragon's breast, head and wings) at y 31 ..
    # 35, the three-tier dais (r 9.2, 7.2, 5.3 round (0, 19)) with the cracked amber egg. The ribs, the ridge, the
    # wings, the head, the icicles, the flames and the sigils are out of reach (no collision).
    'world_dragon_temple_01': {
        'art': 'smocza-swiatynia/v02.glb', 'source': 'swiat.smocza-swiatynia v02',
        'rename': prefixed('Swiatynia'),
        'mats': {k: m for key, m in {'snieg': 'Snow', 'braz': 'Metal', 'zelazo': 'Metal', 'zloto': 'Metal', 'kamien': 'Slate', 'kamien_ciemny': 'Slate', 'kamien_jasny': 'Limestone', 'posadzka': 'Slate',
                 'zebro': 'Limestone', 'zebro_ciemne': 'SmoothPlastic', 'posag': 'Slate', 'posag_ciemny': 'Slate',
                 'lod': 'Glass', 'plotno': 'Fabric', 'ogien_zimny': 'Neon', 'sigil_lod': 'Neon',
                 'sigil_bursztyn': 'Neon', 'pekniecie': 'Neon', 'jajo_rdzen': 'Neon', 'krysztal': 'Glass'}.items()
                 for k in (key, 'dz_' + key)},
        'transparent': {'Swiatynia_lod': 0.35, 'Swiatynia_sigil_lod': 0.3, 'Swiatynia_dz_sigil_lod': 0.3, 'Swiatynia_krysztal': 0.45},
        'shadowless': ['Swiatynia_ogien_zimny', 'Swiatynia_sigil_lod', 'Swiatynia_sigil_bursztyn',
                       'Swiatynia_pekniecie', 'Swiatynia_jajo_rdzen', 'Swiatynia_lod', 'Swiatynia_plotno', 'Swiatynia_dz_ogien_zimny', 'Swiatynia_dz_sigil_lod',
                       'Swiatynia_dz_plotno'],
        # (2026-12-25, a frame of the game: the art's #9FD4FF and #A8E8FF glowed flat white over the snow)
        'colors': {'Swiatynia_ogien_zimny': '#5FB4F0', 'Swiatynia_dz_ogien_zimny': '#5FB4F0',
                   'Swiatynia_sigil_lod': '#6CC4EE', 'Swiatynia_dz_sigil_lod': '#6CC4EE'},
        # the six baskets of cold fire (build.py build_braziers: the bowls' tops 5.2 x their scale over their feet)
        # and the egg's amber core (WPISY: Range 18 / 40)
        'lights': [light((sx * 12.6, -38.6, 7.0), 18, 1.2, '#A0D2FF', lamp=False) for sx in (-1, 1)] + [
            light((sx * 10.5, -13.0, 15.6), 18, 1.2, '#A0D2FF', lamp=False) for sx in (-1, 1)] + [
            light((sx * 11.5, 20.5, 15.4), 18, 1.2, '#A0D2FF', lamp=False) for sx in (-1, 1)] + [
            light((0, 19, 17.7), 40, 2.0, '#FF9628', lamp=False)] + [
            # v02: the low bowls round the two courts (build.py low_brazier)
            light((x, y, 3.4), 14, 1.0, '#A0D2FF', lamp=False) for x, y in TEMPLE_BOWLS],
        'collide': [
            # the platform (its floor at 9) and the stairs as one flight from the path (a wedge through the steps'
            # noses: 0 at y -34.75, 9 at -16.75), the cheeks either side and their posts at the foot
            box((-34, 34), (-16.75, 36), (0, 9)),
            ramp((-11, 11), (-34.75, -16.75), (0, 9), 0),
            ramp((11, 14.2), (-34.5, -15.5), (3, 11.4), 0),
            ramp((-14.2, -11), (-34.5, -15.5), (3, 11.4), 0),
            box((10.2, 15), (-36.7, -31.9), (0, 4.8)),
            box((-15, -10.2), (-36.7, -31.9), (0, 4.8)),
            # the coiled dragons on their plinths (the plinth 13.2 square to 5.5, the coil over it)
            box((-29.4, -16.2), (-34.1, -20.9), (0, 5.5)),
            box((16.2, 29.4), (-34.1, -20.9), (0, 5.5)),
            box((-28.3, -17.3), (-33, -22), (5.5, 22)),
            box((17.3, 28.3), (-33, -22), (5.5, 18.5)),  # the headless one
            rotated_box(21.2, -41.4, 3.6, 1.7, (-0.5, 5.2), 63),  # its head in the snow, the muzzle towards the way
            # the waymark posts by the path and the baskets of cold fire at the stairs' foot
            box((-8.6, -6.4), (-51.1, -48.9), (0, 6.4)),
            box((6.4, 8.6), (-54.1, -51.9), (0, 6.4)),
            cyl((-12.6, -38.6), 2.0, (0, 6.0)),
            cyl((12.6, -38.6), 2.0, (0, 6.0)),
            # the colonnade's vertebra pillars (to their capitals or broken tops) and its fallen drums
            cyl((20, -12), 2.6, (9, 37.7)),
            cyl((20, -4.5), 2.6, (9, 37.7)),
            cyl((20, 3), 2.6, (9, 25.2)),
            cyl((-20, -12), 2.6, (9, 37.7)),
            cyl((-20, -4.5), 2.6, (9, 18.2)),
            cyl((-20, 3), 2.6, (9, 34.3)),
            rotated_box(-10.0, -4.6, 6.0, 2.2, (9, 13.3), 20),
            rotated_box(24.3, 9.0, 2.3, 2.2, (9, 13.2), 60),
            # the baskets of cold fire on the floor
            cyl((-10.5, -13), 1.9, (9, 14)),
            cyl((10.5, -13), 1.9, (9, 14)),
            cyl((-11.5, 20.5), 1.8, (9, 14)),
            cyl((11.5, 20.5), 1.8, (9, 14)),
            # the hall's broken side walls (their lowest tops) and the pilasters under the ribs
            box((17.4, 19.6), (8, 31), (9, 11.4)),
            box((-19.6, -17.4), (8, 31), (9, 10.2)),
        ] + [box((sx * 18.5 - 2, sx * 18.5 + 2), (y - 2, y + 2), (9, 16.1)) for sx in (-1, 1)
             for y in (10.0, 14.5, 19.0, 23.5, 28.0)] + [
            # the back wall (the dragon's breast) in its steps up, its buttresses
            box((-21, 21), (30.5, 35), (9, 30)),
            box((-16, 16), (30.5, 35), (30, 33)),
            box((-11, 11), (30.5, 35), (33, 48)),
            box((-23.2, -19.8), (29, 31), (9, 30.9)),
            box((19.8, 23.2), (29, 31), (9, 30.9)),
            box((-14.2, -10.8), (29, 31), (9, 38.4)),
            box((10.8, 14.2), (29, 31), (9, 38.4)),
            # the dais in three tiers, the egg in its claws
            cyl((0, 19), 9.2, (9, 10)),
            cyl((0, 19), 7.2, (10, 11)),
            cyl((0, 19), 5.3, (11, 12.2)),
            cyl((0, 19), 4.0, (12.2, 23.3)),
            # v02, the forecourt (build.py build_forecourt); the paving and the thin snow on it are walked through, not on:
            # the low bowls, the necks on their plinths by the road, the stone ribs over the way
            *[cyl(p, 1.7, (-0.5, 2.0)) for p in TEMPLE_BOWLS],
            *[box((sx * 11.8 - 2.8, sx * 11.8 + 2.8), (-81.8, -76.2), (-0.5, 4.65)) for sx in (-1, 1)],
            *[box((sx * 11.8 - 2, sx * 11.8 + 2), (-80.6, -74.6), (4.65, 14.5)) for sx in (-1, 1)],
            *[cyl((sx * 9.1, y), 1.25, (-0.3, 5.5 if (sx, y) == (1, -57.6) else 9.0)) for sx in (-1, 1) for y in (-44.5, -57.6, -71.2)],
            # the stone wyrm round the Elite's court (19.6 round (-28, -62)): its humps out of the snow, the reared neck, the paws
            *[ring_box((-28.0, -62.0), 19.6, a, b, 1.6, (-1, h)) for a, b, h in (
                (96, 109, 1.5), (124, 131, 1.4), (131, 145, 2.3), (145, 152, 1.5), (208, 215, 1.0), (215, 229, 1.9),
                (229, 243, 1.9), (243, 250, 1.5))],
            cyl((-48.0, -62.2), 2.5, (-1, 12.5)),
            box((-47.4, -44.6), (-66.0, -58.4), (-1, 1.6)),
            # the east court's walls with the reliefs (19.6 round (28, -62)) and their posts
            *[ring_box((28.0, -62.0), 19.6, a, b, 0.95, z) for a, b, z in (
                (0.5, 17, (-1, 4.3)), (17, 33.5, (-1, 4.3)), (-92, -74, (-1, 4.3)))],
            rotated_box(48.3, -55.1, 0.85, 1.9, (-1, 11), 17.6),  # the stele's shaft behind the east wall
            # the two great horns' feet behind the hall
            *[box((sx * 29.5 - 4.5, sx * 29.5 + 4.5), (27.0, 36.0), (9, 13.3)) for sx in (-1, 1)],
            *[cyl((sx * 30.6, 31.6), 3.2, (13.3, 24)) for sx in (-1, 1)],
            # the east court's south-east edge (build.py nest_edge): the leaning stone with the sign and the broken rib by the
            # walls' ends; the low spine in the snow between them is walked through, like the paving
            rotated_box(34.0, -81.1, 1.3, 0.7, (-1, 10), 20),
            cyl((46.9, -63.5), 0.9, (-1, 9)),
        ],
    },
}


# ------------------------------------------------------------------------------------------------ helpers
def islands(ob):
    """Centres (world) of the connected pieces of a mesh."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
    bm.verts.ensure_lookup_table()
    seen, out = set(), []
    mw = ob.matrix_world
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, pts = [v], []
        seen.add(v.index)
        while stack:
            u = stack.pop()
            pts.append(mw @ u.co)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        c = sum(pts, Vector()) / len(pts)
        out.append(c)
    bm.free()
    # pieces of one lantern (glass panes, flame) closer than 3 studs are one light
    merged = []
    for c in out:
        for m in merged:
            if (m[0] / m[1] - c).length < 3.0:
                m[0] += c
                m[1] += 1
                break
        else:
            merged.append([c.copy(), 1])
    return [m[0] / m[1] for m in merged]


def cut(objs, boxes):
    for ob in objs:
        mw = ob.matrix_world
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        drop = []
        for f in bm.faces:
            c = mw @ f.calc_center_median()
            if any(b[0][0] <= c.x <= b[0][1] and b[1][0] <= c.y <= b[1][1] and b[2][0] <= c.z <= b[2][1]
                   for b in boxes):
                drop.append(f)
        if drop:
            bmesh.ops.delete(bm, geom=drop, context='FACES')
            bm.to_mesh(ob.data)
            print('CUT', ob.name, len(drop))
        bm.free()
    return [o for o in objs if len(o.data.polygons) > 0]


def braces(items):
    return '{ %s }' % ', '.join(items) if items else '{}'


def collide_line(c):
    num, vec = tm.num, tm.vec
    k = c['kind']
    if c.get('players') or c.get('color'):
        # 2026-12-23: a wall for player characters only; the colour the boss's ground marks read off an unseen floor
        extra = (', players = true' if c.get('players') else '') + ((', color = "%s"' % c['color']) if c.get('color') else '')
        return collide_line({a: b for a, b in c.items() if a not in ('players', 'color')})[:-2] + extra + ' }'
    if k == 'box':
        return '{ kind = "box", x = %s, y = %s, z = %s%s }' % (vec(c['x']), vec(c['y']), vec(c['z']),
                                                             (', yaw = %s' % num(c['yaw'])) if c.get('yaw') else '')
    if k == 'truss':
        # R13: an invisible climbable TrussPart (a ladder's), 2 x 2 across, as a box (Util/TownModels.collide)
        return '{ kind = "truss", x = %s, y = %s, z = %s%s }' % (vec(c['x']), vec(c['y']), vec(c['z']),
                                                               (', yaw = %s' % num(c['yaw'])) if c.get('yaw') else '')
    if k == 'ramp':
        return '{ kind = "ramp", x = %s, y = %s, z = %s, base = %s%s }' % (
            vec(c['x']), vec(c['y']), vec(c['z']), num(c['base']), (', yaw = %s' % num(c['yaw'])) if c.get('yaw') else '')
    return '{ kind = "cyl", c = %s, r = %s, z = %s }' % (vec(c['c']), num(c['r']), vec(c['z']))


def geo_lines(collide, lights, fx, tab):
    """The collision, lights and effects fields at the indent `tab`."""
    num, vec = tm.num, tm.vec
    out = []
    if not collide:
        out.append('%scollide = {} :: { any },' % tab)
    else:
        out.append('%scollide = {' % tab)
        for c in collide:
            out.append('%s\t%s,' % (tab, collide_line(c)))
        out.append('%s} :: { any },' % tab)
    if not lights:
        out.append('%slights = {},' % tab)
    else:
        out.append('%slights = {' % tab)
        for l in lights:
            out.append('%s\t{ p = %s, range = %s, brightness = %s, color = "%s", lamp = %s },' % (
                tab, vec(l['p']), num(l['range']), num(l['brightness']), l['color'], 'true' if l['lamp'] else 'false'))
        out.append('%s},' % tab)
    if fx:
        out.append('%sfx = {' % tab)
        for f in fx:
            color = (', color = "%s"' % f['color']) if f.get('color') else ''
            out.append('%s\t{ kind = "%s", p = %s%s },' % (tab, f['kind'], vec(f['p']), color))
        out.append('%s} :: { any },' % tab)
    return out


def write(name, spec, info):
    vec = tm.vec
    lines = ['--!strict',
             '-- GENERATED by tools/kit/world_models.py from %s (art/zespol/swiat/%s). Do not edit by hand: rerun'
             % (spec['source'], spec['art']),
             '-- the script. Blender units and axes (x right, y back, z up, front -Y); the placement is in',
             '-- Data/WorldModels, the fields in Data/WorldModels/Types (Geo).',
             '', 'return {']
    lines.append('\tmodel = "%s",' % name)
    lo, hi = info['box']
    # the import marker (a 1-stud cube over the origin) is part of the imported model's measured size
    lo = [min(lo[0], -0.5), min(lo[1], -0.5), min(lo[2], 0.0)]
    hi = [max(hi[0], 0.5), max(hi[1], 0.5), max(hi[2], 1.0)]
    lines.append('\tbox = { min = %s, max = %s },' % (vec(lo), vec(hi)))
    lines.append('\ttris = %d,' % info['tris'])
    if info.get('mesh_max'):
        lines.append('\tmeshMax = %d,' % info['mesh_max'])  # R08: the most triangles of one MeshPart
    lines.append('\tcolors = {')
    for k in sorted(info['colors']):
        lines.append('\t\t["%s"] = "%s",' % (k, info['colors'][k]))
    lines.append('\t},')
    lines.append('\ttransparent = %s,' % braces(['["%s"] = %s' % (k, tm.num(v)) for k, v in
                                                sorted(spec.get('transparent', {}).items())]))
    lines.append('\tshadowless = %s,' % braces(['"%s"' % s for s in spec.get('shadowless', [])]))
    lines += geo_lines(info['collide'], info['lights'], spec.get('fx'), '\t')
    relief = info.get('relief')
    if relief:
        lines.append('\trelief = {')
        lines.append('\t\tx = %s,' % tm.num(relief['x']))
        lines.append('\t\ty = %s,' % tm.num(relief['y']))
        lines.append('\t\tstep = %s,' % tm.num(relief['step']))
        lines.append('\t\tnx = %d,' % relief['nx'])
        lines.append('\t\t-- stylua: ignore')
        lines.append('\t\tz = {')
        for row in relief['rows']:
            lines.append('\t\t\t%s,' % ', '.join('false' if v is None else tm.num(v) for v in row))
        lines.append('\t\t} :: { any },')
        lines.append('\t},')
    spin = spec.get('spin')
    spins = [spin] if isinstance(spin, dict) else (spin or [])  # one turning group, or a list of them
    lines.append('\tspin = %s,' % (braces(['{ prefix = "%s", p = %s%s }' % (
        s['prefix'], vec(s['p']), ', speed = %s' % tm.num(s['speed']) if s.get('speed') else '') for s in spins])
        if spins else 'nil'))
    pieces = info.get('pieces')
    if pieces:
        lines.append('\tpieces = {')
        for key in sorted(pieces):
            pc = pieces[key]
            lines.append('\t\t%s = {' % key)
            lines.append('\t\t\tmesh = "%s",' % pc['mesh'])
            lines.append('\t\t\torigin = %s,' % vec(pc['origin']))
            lines.append('\t\t\tyaw = %s,' % tm.num(pc['yaw']))
            lines.append('\t\t\tsize = { min = %s, max = %s },' % (vec(pc['box'][0]), vec(pc['box'][1])))
            lines += geo_lines(pc['collide'], pc['lights'], pc.get('fx'), '\t\t\t')
            lines.append('\t\t},')
        lines.append('\t},')
    lines.append('}')
    os.makedirs(DATA, exist_ok=True)
    path = os.path.join(DATA, name + '.luau')
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    print('DATA', path)


def cut_radius(objs, r):
    """Drops the faces whose centre lies farther than `r` from the origin (in plan)."""
    for ob in objs:
        mw = ob.matrix_world
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        drop = [f for f in bm.faces if math.hypot(*(mw @ f.calc_center_median()).xy) > r]
        if drop:
            bmesh.ops.delete(bm, geom=drop, context='FACES')
            bm.to_mesh(ob.data)
        bm.free()
    return [o for o in objs if len(o.data.polygons) > 0]


def island_pieces(ob):
    """The connected pieces of a mesh as lists of world points."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
    bm.verts.ensure_lookup_table()
    seen, out = set(), []
    mw = ob.matrix_world
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, pts = [v], []
        seen.add(v.index)
        while stack:
            u = stack.pop()
            pts.append(mw @ u.co)
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        out.append(pts)
    bm.free()
    return out


def fitted_box(pts, z0=None):
    """The smallest box over the points' plan (yaw searched in 5 degree steps), from z0 (or their bottom) to their top."""
    best = None
    cx = sum(p.x for p in pts) / len(pts)
    cy = sum(p.y for p in pts) / len(pts)
    for deg in range(0, 90, 5):
        a = math.radians(deg)
        c, s_ = math.cos(a), math.sin(a)
        us = [(p.x - cx) * c + (p.y - cy) * s_ for p in pts]
        vs = [-(p.x - cx) * s_ + (p.y - cy) * c for p in pts]
        area = (max(us) - min(us)) * (max(vs) - min(vs))
        if best is None or area < best[0]:
            best = (area, deg, min(us), max(us), min(vs), max(vs))
    _, deg, u0, u1, v0, v1 = best
    a = math.radians(deg)
    mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
    bx, by = cx + mu * math.cos(a) - mv * math.sin(a), cy + mu * math.sin(a) + mv * math.cos(a)
    zs = [p.z for p in pts]
    return rotated_box(bx, by, (u1 - u0) / 2, (v1 - v0) / 2, (min(zs) if z0 is None else z0, max(zs)), deg)


def circle_collision(objs, spec):
    """The Whispering Circle v02 (krag-kamieni/build.py): a fitted box round every stone of the ring, the gate and the
    avenue (2 studs and more every way), the tall ones only over the waist's width; the art's own list (SOLIDS): the dais's
    two steps, the altar's slab, the hawthorn's trunks, the lantern stones."""
    ns = art_namespace('krag-kamieni/build.py')
    ns['build_scene']()
    out = art_solids(ns)
    for b in island_collision(objs, {'keys': ['krag_k_dark', 'krag_k_light', 'krag_k_mid'], 'min': 1.9}):
        cx, cy = sum(b['x']) / 2, sum(b['y']) / 2
        if math.hypot(cx, cy - 8.5) > 9.0:  # (on the dais: the altar's and the tree's own)
            out.append(b)
    return out


def art_scene_solids(rel):
    """The solid things the art's build.py lists while it builds its scene (SOLIDS)."""
    ns = art_namespace(rel)
    ns['build_scene']()
    return art_solids(ns)


def art_solids(ns):
    """What the art's build.py itself lists as solid: SOLIDS, ('cyl', (x, y), r, z) or ('box' | 'ramp', x, y, z,
    yaw degrees); a ramp climbs along its y from z[0] to z[1]."""
    out = []
    for c in ns['SOLIDS']:
        if c[0] == 'cyl':
            out.append(cyl(c[1], c[2], c[3]))
        else:
            (x0, x1), (y0, y1), z, yaw = c[1], c[2], c[3], c[4]
            if c[0] == 'ramp':
                out.append(ramp((round(x0, 2), round(x1, 2)), (round(y0, 2), round(y1, 2)), (round(z[0], 1), round(z[1], 1)),
                                round(z[0] - 1.0, 1), round(yaw, 1)))
            elif yaw:
                out.append(rotated_box(round((x0 + x1) / 2, 2), round((y0 + y1) / 2, 2), round((x1 - x0) / 2, 2), round((y1 - y0) / 2, 2),
                                       (round(z[0], 1), round(z[1], 1)), round(yaw % 180.0, 1)))
            else:
                out.append(box((round(x0, 2), round(x1, 2)), (round(y0, 2), round(y1, 2)), (round(z[0], 1), round(z[1], 1))))
    return out


def island_collision(objs, opts):
    out = []
    for ob in objs:
        if tm.base_name(ob.name) not in opts['keys']:
            continue
        for pts in island_pieces(ob):
            xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
            if max(max(xs) - min(xs), max(ys) - min(ys)) < opts['min'] or max(zs) - min(zs) < opts['min']:
                continue
            if max(zs) < opts.get('zmin', -1e9):
                continue
            out.append(fitted_box(pts))
    return out


def lamp_lights(objs, spec):
    lights = []
    for ob in objs:
        lamp = spec.get('lamps', {}).get(tm.base_name(ob.name))
        if lamp:
            for c in islands(ob):
                lights.append(light((c.x, c.y, c.z), lamp[0], lamp[1]))
    return lights


def material_objects(objs, spec, name):
    """Renames every mesh "<part>__<Mat>" and returns the colour of every part."""
    mats = dict(MAT)
    mats.update(spec.get('mats', {}))
    colors = {}
    for ob in objs:
        rename = spec['rename']
        if rename is None:
            base = tm.base_name(ob.name)
        else:
            base, key = rename(ob.name)
            mat = mats.get(key)
            assert mat, '%s: no Roblox material for %s' % (name, key)
            ob.name = ob.data.name = '%s__%s' % (base, mat)
        colors[base] = spec.get('colors', {}).get(base) or tm.colour_of(ob)
    return colors


def load(spec):
    tm.import_glb(os.path.join(ART, spec['art']))
    # free every mesh from its node (the guardians' sets are empties), keeping where it stands
    for ob in list(bpy.data.objects):
        if ob.type == 'MESH' and ob.parent is not None:
            mw = ob.matrix_world.copy()
            ob.parent = None
            ob.matrix_world = mw
    for ob in list(bpy.data.objects):
        if ob.type != 'MESH':
            bpy.data.objects.remove(ob)
            continue
        if any(ob.name.startswith(d) for d in spec.get('drop', [])):
            bpy.data.objects.remove(ob)
            continue
        # `keep`: only the meshes whose names start so (the Crows' Field's plants)
        if spec.get('keep') and not any(ob.name.startswith(k) for k in spec['keep']):
            bpy.data.objects.remove(ob)
            continue
        # one art file split into two Import 3D files (Port Mgieł: the harbour, the town): only these meshes (by
        # their exact names, each with its "_swiatlo" lights)
        only = spec.get('only')
        if only is not None:
            base = ob.name.split('.')[0]
            if base.endswith('_swiatlo'):
                base = base[:-len('_swiatlo')]
            if base not in only:
                bpy.data.objects.remove(ob)
    return [o for o in bpy.data.objects if o.type == 'MESH']


def keep_only(objs):
    for ob in [o for o in bpy.data.objects if o.type == 'MESH' and o not in objs]:
        bpy.data.objects.remove(ob)
    return objs


def build(name, spec):
    objs = load(spec)
    if spec.get('cut'):
        objs = keep_only(cut(objs, spec['cut']))
    if spec.get('cut_r'):
        objs = keep_only(cut_radius(objs, spec['cut_r']))
    colors = material_objects(objs, spec, name)
    lo, hi = tm.bounds(objs)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    lights = lamp_lights(objs, spec) + spec.get('lights', [])
    collide = list(spec['collide'])
    if spec.get('island_boxes'):
        collide += island_collision(objs, spec['island_boxes'])
    if spec.get('collide_fn'):
        collide += spec['collide_fn'](objs, spec)
    relief = ground_relief(objs, spec['relief']) if spec.get('relief') else None
    if GLB:
        tm.export(objs, name, os.path.join(GLB, name + '.glb'))
    # (a place over one mesh's budget as a whole: the most of one of its meshes, as build_camp writes it)
    mesh_max = max(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs) if tris > 20000 else None
    write(name, spec, {'box': (lo, hi), 'colors': colors, 'lights': lights, 'tris': tris, 'collide': collide,
                       'mesh_max': mesh_max, 'relief': relief})
    print('MODEL', name, 'tris', tris, 'meshes', len(objs), 'lights', len(lights), 'collide', len(collide), 'box',
          [round(v, 1) for v in lo], [round(v, 1) for v in hi])


# ------------------------------------------------------------------------------------------------ the outposts' set
# swiat.posterunek v03: six objects (WPISY), each with several materials. The pieces' frames are the art's LAYOUT
# (build.py: the point and the turn each piece was built at).
OUTPOST = {
    'art': 'posterunek/v03.glb', 'source': 'swiat.posterunek v03',
    'mats': dict(MAT, dach2='RoofShingles', okiennica='WoodPlanks'),
    'rename': None,
    'shadowless': [],
    'collide': [],
}

PIECES = {
    # the gate over the road (origin = the road's middle under it, the front -Y towards the approach); passage 18.4
    # between the piers (the open leaves stand 8.2 off the middle), nothing under 15.6 over it; the palisade's wings bend
    # towards the approach
    'brama': {'origin': (0.0, 0.0, 0.0), 'yaw': 0.0, 'collide': [
        box((9.2, 14.8), (-3.6, 3.6), (0, 15.6)),  # the piers
        box((-14.8, -9.2), (-3.6, 3.6), (0, 15.6)),
        box((-12.4, 14.5), (-4.5, 4.5), (15.6, 24.2)),  # the gatehouse and its roof
        box((-12.8, 15.1), (-5.4, 5.4), (24.2, 28.0)),
        box((-12.8, 15.1), (-2.8, 2.8), (28.0, 32.2)),
        box((14.4, 28.6), (-0.7, 2.3), (0, 12)),  # the palisade on its footing
        box((-28.6, -14.4), (-0.7, 2.3), (0, 12)),
        rotated_box(31.9, -2.3, 5.2, 1.4, (0, 12), -41.3),
        rotated_box(-31.9, -2.3, 5.2, 1.4, (0, 12), 41.3),
        # the lantern tower (posterunek/build.py TX, TY, TH): solid up to its deck (17.4), the breastwork on three sides
        # (the gatehouse on the fourth), the ladder's truss on the pass's side up to the deck
        box((-21.9, -12.9), (-1.1, 7.9), (0, 16.6)),
        box((-22.7, -12.3), (-1.9, 8.7), (16.6, 17.4)),
        box((-22.9, -12.3), (-2.0, -1.4), (17.4, 20.4)),
        box((-22.9, -15.1), (8.2, 8.8), (17.4, 20.4)),  # open where the ladder comes up
        box((-22.8, -22.2), (-1.4, 8.2), (17.4, 20.4)),
        box((-23.4, -12.8), (-2.6, 8.8), (25.0, 28.2)),
        box((-20.4, -14.4), (0.4, 6.4), (28.2, 42.0)),
        ladder_truss((-17.4, 3.4, 0.0), 3.45, 6.4, 0.0, 17.4),
        box((15.5, 21.6), (3.8, 6.6), (0, 1.6)),  # the pass's side: goods by the right wing, a bench under the left one
        box((15.8, 20.2), (4.0, 6.3), (1.6, 3.7)),
        box((-26.0, -21.4), (3.9, 5.3), (0, 2.0)),
        box((8.2, 9.2), (1.0, 10.2), (0, 14.6)),  # the open leaves behind the gate
        box((-9.2, -8.2), (1.0, 10.2), (0, 14.6)),
        box((18.0, 28.4), (-4.1, -0.7), (0, 6.8)),  # the firewood under its lean-to
        box((13.9, 17.8), (-7.1, -3.1), (0, 2.2)),  # the loading board, its crates and barrel
        box((14.0, 17.8), (-5.4, -3.4), (2.2, 5.7)),
        box((-21.7, -15.9), (-3.7, -1.1), (0, 3.3)),  # barrels by the tower's foot
    ]},
    # the covered wagon and two horses on their paving, a hitching post at either side (front -Y: the horses)
    'woz': {'origin': (-19.0, -26.0, 0.0), 'yaw': 35.0, 'collide': [
        box((-4.15, 4.15), (-18.4, 5.9), (0, 1.2)),
        ramp((-3.8, 3.8), (-21.3, -18.4), (-0.3, 1.2), -1.0),  # the wagon's way off at both ends (its sides are one step up: two
        # stops have their wagoner right beside them)
        ramp((-3.8, 3.8), (10.2, 5.9), (-0.3, 1.2), -1.0),
        box((-3.0, 3.0), (-6.0, 6.0), (1.2, 10.9)),
        box((-2.4, 2.4), (-14.8, -8.4), (1.2, 6.2)),
        cyl((-3.55, -15.2), 0.45, (1.2, 5.6)),  # the hitching posts
        cyl((3.55, -15.2), 0.45, (1.2, 5.6)),
    ]},
    # the stable, open at its front (-Y): two stalls under a loft, the wagoner's room at -X
    'stajnia': {'origin': (-29.0, -9.0, 0.0), 'yaw': 45.0, 'collide': [
        box((-7.7, 7.7), (-5.1, 5.1), (0, 1.45)),  # the floor
        box((-7.4, -2.2), (-4.7, 4.8), (1.45, 10.0)),  # the room
        box((-2.2, 7.5), (4.3, 5.0), (1.45, 10.0)),  # the stalls' walls
        box((6.9, 7.5), (-4.6, 4.3), (1.45, 10.0)),
        box((2.2, 2.6), (-4.2, 4.3), (1.45, 5.4)),  # the divider and the front posts
        cyl((2.4, -4.6), 0.5, (1.45, 10.0)),
        cyl((7.2, -4.6), 0.5, (1.45, 10.0)),
        box((3.7, 5.8), (-2.5, 3.6), (1.45, 6.4)),  # the horse at its manger
        box((-8.7, 8.7), (-6.6, 6.6), (9.7, 14.0)),  # loft and roof
        box((-8.7, 8.7), (-2.8, 2.8), (14.0, 18.4)),
        box((8.5, 10.7), (-4.4, 1.0), (0, 2.2)),  # the trough
        box((-9.9, -7.9), (1.2, 4.1), (0, 2.8)),  # the bales
    ]},
    'tablica': {'origin': (12.2, -9.0, 0.0), 'yaw': -35.0, 'collide': [
        box((-4.0, 4.0), (-1.6, 1.4), (0, 1.0)),
        box((-3.4, 3.4), (-0.5, 0.5), (1.0, 11.4)),
    ]},
    'drogowskaz': {'origin': (11.5, -41.0, 0.0), 'yaw': 10.0, 'collide': [
        cyl((0.0, 0.0), 1.4, (0, 1.6)),
        cyl((0.0, 0.0), 0.65, (1.6, 12.4)),
    ]},
    # the campfire, its benches, the canvas shelter and the lantern post at the road's edge
    'ognisko': {'origin': (17.0, -20.0, 0.0), 'yaw': 0.0, 'collide': [
        cyl((0.0, 0.0), 2.7, (0, 1.3)),
        cyl((0.0, 0.0), 1.5, (1.3, 3.8)),
        cyl((-5.4, -10.4), 1.0, (0, 1.9)),
        cyl((-5.4, -10.4), 0.5, (1.9, 11.0)),
        box((-2.2, 2.2), (-5.1, -3.9), (0, 2.0)),
        rotated_box(-4.3, 1.7, 1.9, 0.6, (0, 2.0), 66),
        box((4.8, 10.4), (-4.6, 4.6), (0, 1.3)),  # the shelter's floor, table, stores, back and canvas
        box((7.1, 9.0), (-3.4, 0.2), (1.3, 3.9)),
        box((8.4, 10.2), (2.5, 4.3), (1.3, 3.0)),
        box((10.0, 10.4), (-4.6, 4.6), (1.3, 6.2)),
        cyl((5.25, 4.25), 0.3, (1.3, 9.2)),
        cyl((5.25, -4.25), 0.3, (1.3, 9.2)),
        box((3.4, 7.7), (-5.0, 5.0), (8.3, 9.7)),
        box((7.7, 10.7), (-5.0, 5.0), (6.4, 7.8)),
    ], 'lights': [light((0.0, 0.0, 2.6), 34, 1.6, '#FF9950', lamp=False)],
        'fx': [{'kind': 'fire', 'p': (0.0, 0.0, 1.5)}]},
}


def to_local(piece, p):
    o, yaw = PIECES[piece]['origin'], math.radians(-PIECES[piece]['yaw'])
    dx, dy = p[0] - o[0], p[1] - o[1]
    return (dx * math.cos(yaw) - dy * math.sin(yaw), dx * math.sin(yaw) + dy * math.cos(yaw), p[2] - o[2])


def split_set(objs, prefix, owner_of):
    """Every (piece, material) its own object "<prefix>_<piece>_<material>", in the art's layout; `owner_of(piece, c)`
    is the piece a face of the art object `<prefix>_<piece>` (centre `c`) goes to."""
    buckets = {}
    for ob in objs:
        piece = ob.name[len(prefix) + 1:].split('.')[0] if ob.name.startswith(prefix + '_') else ob.name
        mw = ob.matrix_world
        me = ob.data
        for poly in me.polygons:
            owner = owner_of(piece, mw @ poly.center)
            key = (owner, me.materials[poly.material_index].name)
            buckets.setdefault(key, {}).setdefault(ob.name, []).append(poly.index)
    out = []
    for (owner, mat), sources in sorted(buckets.items()):
        whole = bmesh.new()
        for obname, faces in sources.items():
            ob = bpy.data.objects[obname]
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.faces.ensure_lookup_table()
            keep = set(faces)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES')
            bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
            tmp = bpy.data.meshes.new('tmp')
            bm.to_mesh(tmp)
            bm.free()
            whole.from_mesh(tmp)
            bpy.data.meshes.remove(tmp)
        new = bpy.data.meshes.new('%s_%s_%s' % (prefix, owner, mat))
        whole.to_mesh(new)
        whole.free()
        new.materials.append(bpy.data.materials[mat])
        for poly in new.polygons:
            poly.material_index = 0
        nob = bpy.data.objects.new('%s_%s_%s' % (prefix, owner, mat), new)
        bpy.context.scene.collection.objects.link(nob)
        out.append(nob)
    for ob in objs:
        bpy.data.objects.remove(ob)
    return out


def split_outpost(objs):
    """Every (piece, material) its own object "posterunek_<piece>_<material>", in the art's layout."""
    return split_set(objs, 'posterunek', lambda piece, c: piece)


def build_outpost(name):
    spec = OUTPOST
    objs = split_outpost(load(spec))
    mats = spec['mats']
    colors = {}
    pieces = {}
    for ob in objs:
        rest = ob.name[len('posterunek_'):]
        piece = next(p for p in PIECES if rest.startswith(p + '_'))
        key = rest[len(piece) + 1:]
        mat = mats.get(key)
        assert mat, '%s: no Roblox material for %s' % (name, key)
        base = 'posterunek_%s_%s' % (piece, key)
        colors[base] = tm.colour_of(ob)
        ob.name = ob.data.name = '%s__%s' % (base, mat)
        pc = pieces.setdefault(piece, {'objs': []})
        pc['objs'].append(ob)
    lo, hi = tm.bounds(objs)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    out = {}
    nlights = 0
    for piece, data in PIECES.items():
        pobjs = pieces[piece]['objs']
        pts = [to_local(piece, ob.matrix_world @ v.co) for ob in pobjs for v in ob.data.vertices]
        plo = [min(p[i] for p in pts) for i in range(3)]
        phi = [max(p[i] for p in pts) for i in range(3)]
        lights = []
        for ob in pobjs:
            if tm.base_name(ob.name).endswith('_ogien'):
                for c in islands(ob):
                    l = to_local(piece, (c.x, c.y, c.z))
                    if piece == 'ognisko' and math.hypot(l[0], l[1]) < 2.5:
                        continue  # the fire itself: its own light below
                    lights.append(light(l, 16, 1.2))
        lights += data.get('lights', [])
        nlights += len(lights)
        out[piece] = {'mesh': 'posterunek_%s_' % piece, 'origin': data['origin'], 'yaw': data['yaw'],
                      'box': (plo, phi), 'collide': data['collide'], 'lights': lights, 'fx': data.get('fx')}
        print('PIECE', piece, 'meshes', len(pobjs), 'lights', len(lights), 'box', [round(v, 1) for v in plo],
              [round(v, 1) for v in phi])
    if GLB:
        tm.export(objs, name, os.path.join(GLB, name + '.glb'))
    mesh_max = max(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs) if tris > 20000 else None
    write(name, spec, {'box': (lo, hi), 'colors': colors, 'lights': [], 'tris': tris, 'collide': [],
                       'mesh_max': mesh_max, 'pieces': out})
    print('MODEL', name, 'tris', tris, 'meshes', len(objs), 'lights', nlights, 'box', [round(v, 1) for v in lo],
          [round(v, 1) for v in hi])


# What one land's outposts wear over the set (posterunek/krainy.py): pieces `<land>_<piece>`, each in the frame of the
# set's piece and on its ground (Logic/WorldModels.expand). Only the things one could walk into collide; drifts, snow, nets,
# moss and ferns do not.
LANDS_SET = {
    'art': 'posterunek/krainy.glb', 'source': 'swiat.posterunek v03 (krainy.py)',
    'mats': dict(OUTPOST['mats'], snieg2='Snow', piasek='Sand', piasek2='Sand', glina='SmoothPlastic', glina2='SmoothPlastic', ochra='Fabric',
                 turkus='Fabric', bialy='Fabric', futro2='Fabric', siec='Fabric', plawik='SmoothPlastic', plawik2='SmoothPlastic',
                 wiklina='Wood', bluszcz='Grass', paproc='Grass'),
    'rename': None,
    'shadowless': [],
    'collide': [],
}
LANDS_SOLID = {
    'mroz_brama': [box((23.4, 28.9), (4.3, 6.9), (0, 3.4))],  # the sledge
    'piach_brama': [box((23.5, 27.9), (3.9, 7.2), (0, 2.3))],  # the jars and the carpet
    'piach_stajnia': [cyl((12.3, -4.7), 0.3, (0, 7.2)), cyl((12.3, 1.3), 0.3, (0, 7.2)), cyl((-8.9, -4.6), 0.8, (0, 2.3))],
    'piach_tablica': [cyl((4.9, -0.6), 0.7, (0, 2.0))],
    'piach_ognisko': [cyl((3.6, -5.6), 0.8, (0, 2.2)), cyl((4.9, -6.2), 0.6, (0, 1.7))],
    'morze_brama': [box((23.6, 28.0), (4.3, 6.2), (0, 2.6)), cyl((22.6, 5.6), 1.0, (0, 1.6)), box((-15.1, -11.2), (-4.9, -3.7), (0, 5.8))],
    'morze_stajnia': [cyl((-8.6, -4.9), 0.85, (0, 1.4))],
    'morze_ognisko': [cyl((7.6, 6.3), 0.3, (0, 6.2)), cyl((7.6, 10.2), 0.3, (0, 6.2)), cyl((3.7, -5.4), 0.95, (0, 1.5))],
    'las_brama': [cyl((25.9, 5.3), 1.4, (0, 3.6))],
}


def build_lands(name):
    objs = split_set(load(LANDS_SET), 'kraina', lambda piece, c: piece)
    colors, pieces = {}, {}
    for ob in objs:
        land, piece, key = ob.name.split('_', 3)[1:]
        mat = LANDS_SET['mats'].get(key)
        assert mat, '%s: no Roblox material for %s' % (name, key)
        base = 'kraina_%s_%s_%s' % (land, piece, key)
        colors[base] = tm.colour_of(ob)
        ob.name = ob.data.name = '%s__%s' % (base, mat)
        pieces.setdefault((land, piece), []).append(ob)
    lo, hi = tm.bounds(objs)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    out = {}
    for (land, piece), pobjs in sorted(pieces.items()):
        pts = [to_local(piece, ob.matrix_world @ v.co) for ob in pobjs for v in ob.data.vertices]
        lights = [light(to_local(piece, tuple(c)), 16, 1.2) for ob in pobjs if tm.base_name(ob.name).endswith('_ogien') for c in islands(ob)]
        key = '%s_%s' % (land, piece)
        out[key] = {'mesh': 'kraina_%s_' % key, 'origin': PIECES[piece]['origin'], 'yaw': PIECES[piece]['yaw'],
                    'box': ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]),
                    'collide': LANDS_SOLID.get(key, []), 'lights': lights}
        print('PIECE', key, 'meshes', len(pobjs), 'lights', len(lights))
    if GLB:
        tm.export(objs, name, os.path.join(GLB, name + '.glb'))
    write(name, LANDS_SET, {'box': (lo, hi), 'colors': colors, 'lights': [], 'tris': tris, 'collide': [],
                            'mesh_max': None, 'pieces': out})
    print('MODEL', name, 'tris', tris, 'meshes', len(objs))


# ------------------------------------------------------------------------------------------------ the field watchtower
# swiat.wieza-polna v01 (R06, owner-accepted 2026-12-17): the city watch's outpost where the grain fields meet the
# Meadows, one Import 3D file the game places at the three field watch sites (Data/FieldWatch). The art: origin = the
# road's middle in the gate on the ground, the road along Y, the fields (the city's side) at -Y, the Meadows at +Y; each
# piece its own object with its pivot on the ground (WPISY). The pieces' frames are those pivots (no turn); the loose
# props (polna_rekwizyty) go to the piece they stand by. Walkable: the tower's outside stair (one ramp per flight, the
# corner landings) up to the lookout's deck (26); no collision on the banner, the pennant, the lanterns' chains, the
# sheaves' ears or the rune ring.
FIELD_TOWER = {
    'art': 'wieza-polna/v02.glb', 'source': 'swiat.wieza-polna v02',
    'rename': None,
    'shadowless': [],
    'collide': [],
}
FIELD_MATS = {'glaz': 'Slate', 'glaz2': 'Slate', 'zywoplot': 'Grass', 'zywoplot2': 'Grass', 'rog': 'SmoothPlastic',
              'runa': 'Neon'}
FIELD_SIGNAL_Z = 38.0  # the signal lantern on the roof's peak: its own strong light, not a lantern's


def flight(x0, x1, y0, y1, z0, z1, yaw=None):
    """A stair flight as a thin ramp (1 stud under its treads): x across, y from its foot (y0) to its head (y1)."""
    return ramp((x0, x1), (y0, y1), (z0, z1), z0 - 1.0, yaw)


def wall_run(half):
    """A field wall with its hedge, `half` its half length along x."""
    return box((-half, half), (-1.3, 1.3), (0, 6.0))


FIELD_PIECES = {
    # the gate: two stone pillars (inner faces x +-7.5, 15 clear), the tie beam with the sign board (15.6 .. 21), the
    # leaves open towards the Meadows along the pillars; the lanterns on chains hang to 13.2 over the road
    'brama': {'origin': (0.0, 0.0, 0.0), 'collide': [
        box((7.5, 10.9), (-1.7, 1.7), (0, 16)),
        box((-10.9, -7.5), (-1.7, 1.7), (0, 16)),
        box((-10.9, 10.9), (-0.9, 0.9), (15.6, 21)),
        box((6.9, 7.5), (0.7, 7.5), (0, 5.5)),
        box((-7.5, -6.9), (0.7, 7.5), (0, 5.5)),
    ]},
    # the tower (shaft 9 x 9 to 24, the deck 12.4 x 12.4 at 26, its roof from 32.5) and its stair once round the shaft:
    # west face (0 -> 6.5), north (-> 13), east (-> 19.5), south (-> 26), landings on the corners, the deck's way in
    # through the gap in its south railing (x -4.5 .. -1.3)
    'wieza': {'origin': (-24.0, 2.0, 0.0), 'collide': [
        box((-4.8, 4.8), (-4.8, 4.8), (0, 24)),
        # the deck from 25, not from its beams' 24: under them the east flight's head left 4.5 studs, a body needs 5
        box((-4.7, 7.7), (-4.7, 7.7), (25, 26)),
        box((-1.3, 7.7), (-4.7, -4.3), (26, 29)),
        box((7.3, 7.7), (-4.7, 7.7), (26, 29)),
        box((-4.7, 7.7), (7.3, 7.7), (26, 29)),
        box((-4.7, -4.3), (-4.7, 7.7), (26, 29)),
        box((-6.1, 9.1), (-6.1, 9.1), (32.5, 37)),
        flight(-7.7, -4.5, -4.5, 4.5, 0.0, 6.5),
        box((-7.7, -4.5), (4.5, 7.7), (5.5, 6.5)),
        flight(-1.6, 1.6, 1.6, 10.6, 6.5, 13.0, -90),
        box((4.5, 7.7), (4.5, 7.7), (12.0, 13.0)),
        flight(4.5, 7.7, 4.5, -4.5, 13.0, 19.5),
        box((4.5, 7.7), (-7.7, -4.5), (18.5, 19.5)),
        flight(0.0, 3.2, -9.0, -3.2, 19.5, 26.0, 90),
        box((-4.7, -1.3), (-7.7, -4.5), (25.0, 26.0)),
        cyl((3.1, -6.1), 0.95, (0, 2.3)),  # the barrels and the crate at the stair's south-east corner
        cyl((1.1, -5.8), 0.95, (0, 2.3)),
        box((4.9, 6.7), (-7.9, -6.1), (0, 3.0)),
    ], 'lights': [light((1.5, 1.5, 41.0), 50, 2.5)]},  # the signal lantern on the roof's peak
    # the field walls topped with hedge (2.4 x 6 along each run), the last with its stone end
    'mur_lewy': {'origin': (-15.2, 0.0, 0.0), 'collide': [wall_run(4.3)]},
    'mur_prawy': {'origin': (17.9, 0.0, 0.0), 'collide': [wall_run(7.0)]},
    'mur_prawy2': {'origin': (31.9, 0.0, 0.0), 'collide': [
        box((-7.0, 7.0), (-1.3, 1.3), (0, 6.0)),
        box((5.4, 8.6), (-1.8, 1.8), (0, 5.0)),
    ]},
    # the guards' shelter: plank back wall (east), half wall to the fields (south), roof, the spear rack at its north
    # end, the barrel and the firewood; its floor 0.95 over the ground
    'wartownia': {'origin': (17.2, -13.2, 0.0), 'collide': [
        box((-4.6, 4.7), (-4.2, 4.1), (0, 0.95)),
        box((3.6, 4.4), (-3.8, 3.7), (0.95, 8.6)),
        box((-4.2, 4.3), (-3.65, -3.2), (0.95, 4.6)),
        box((-5.3, 5.4), (-4.9, 4.8), (8.6, 12.8)),
        cyl((-3.8, -3.4), 0.45, (0.95, 8.6)),
        cyl((-3.8, 3.3), 0.45, (0.95, 8.6)),
        box((-2.4, 2.4), (4.3, 4.9), (0, 9.0)),
        cyl((-5.2, -2.8), 1.0, (0, 2.4)),
        box((-2.6, 1.3), (-4.9, -3.4), (0, 2.2)),
    ]},
    # the hay cart on its prop (turned -28 deg in the art) and the three bales by it
    'woz': {'origin': (25.5, -27.0, 0.0), 'collide': [
        rotated_box(0.0, -1.5, 2.8, 5.2, (0, 6.0), -28),
        box((-7.9, -2.5), (3.7, 6.3), (0, 3.2)),
    ]},
    # the teleport stone: the stepped octagonal plinth (2.0) and the standing stone (turned 28 deg)
    'kamien': {'origin': (-38.0, -12.0, 0.0), 'collide': [
        cyl((0, 0), 5.2, (0, 0.6)),
        cyl((0, 0), 4.4, (0.6, 1.3)),
        cyl((0, 0), 3.4, (1.3, 2.0)),
        rotated_box(0.0, 0.0, 1.5, 1.0, (2.0, 11.0), 28),
    ], 'lights': [light((0.0, 0.0, 3.2), 12, 0.6, '#A9D2FF', lamp=False)]},
    # the loose props: a bale and three sheaves by the road on the tower's side, the two lantern posts by the road
    'snopy': {'origin': (-12.0, -29.0, 0.0), 'collide': [
        rotated_box(5.0, -2.0, 1.5, 1.0, (0, 1.6), 34),
        cyl((-4.0, 2.0), 1.0, (0, 3.0)),
        cyl((-6.0, -0.5), 1.0, (0, 3.0)),
        cyl((-1.8, -1.6), 1.0, (0, 3.0)),
    ]},
    'latarnia': {'origin': (10.8, -40.0, 0.0), 'collide': [
        box((-0.9, 0.9), (-0.9, 0.9), (0, 0.8)),
        box((-0.4, 0.4), (-0.4, 0.4), (0.8, 9.6)),
    ]},
    'latarnia2': {'origin': (-10.8, -52.0, 0.0), 'collide': [
        box((-0.9, 0.9), (-0.9, 0.9), (0, 0.8)),
        box((-0.4, 0.4), (-0.4, 0.4), (0.8, 9.6)),
    ]},
}


def field_owner(piece, c):
    """The piece a face of the art object polna_<piece> goes to (the emissive objects with their piece; the loose props
    by where they stand)."""
    piece = piece.replace('_swiatlo', '')
    if piece != 'rekwizyty':
        return piece
    if c.x > 15:
        return 'woz'  # the bales by the cart
    if c.y < -45:
        return 'latarnia2'
    if c.y < -35:
        return 'latarnia'
    return 'snopy'


def field_local(piece, p):
    o = FIELD_PIECES[piece]['origin']
    return (p[0] - o[0], p[1] - o[1], p[2] - o[2])


def build_field_tower(name):
    spec = FIELD_TOWER
    objs = split_set(load(spec), 'polna', field_owner)
    mats = dict(MAT)
    mats.update(FIELD_MATS)
    colors = {}
    pieces = {}
    for ob in objs:
        rest = ob.name[len('polna_'):]
        piece = next(p for p in FIELD_PIECES if rest.startswith(p + '_'))
        key = rest[len(piece) + 1:]
        mat = mats.get(key)
        assert mat, '%s: no Roblox material for %s' % (name, key)
        base = 'polna_%s_%s' % (piece, key)
        colors[base] = tm.colour_of(ob)
        ob.name = ob.data.name = '%s__%s' % (base, mat)
        pieces.setdefault(piece, []).append(ob)
    lo, hi = tm.bounds(objs)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    out = {}
    nlights = 0
    for piece, data in FIELD_PIECES.items():
        pobjs = pieces[piece]
        pts = [field_local(piece, ob.matrix_world @ v.co) for ob in pobjs for v in ob.data.vertices]
        plo = [min(p[i] for p in pts) for i in range(3)]
        phi = [max(p[i] for p in pts) for i in range(3)]
        lights = []
        for ob in pobjs:
            base = tm.base_name(ob.name)
            lamp = (16, 1.2) if base.endswith('_ogien') else (10, 0.8) if base.endswith('_okno') else None
            if not lamp:
                continue
            for c in islands(ob):
                if c.z > FIELD_SIGNAL_Z:
                    continue  # the signal lantern: its own light below
                lights.append(light(field_local(piece, (c.x, c.y, c.z)), lamp[0], lamp[1]))
        lights += data.get('lights', [])
        nlights += len(lights)
        out[piece] = {'mesh': 'polna_%s_' % piece, 'origin': data['origin'], 'yaw': 0.0, 'box': (plo, phi),
                      'collide': data['collide'], 'lights': lights, 'fx': None}
        print('PIECE', piece, 'meshes', len(pobjs), 'lights', len(lights), 'box', [round(v, 1) for v in plo],
              [round(v, 1) for v in phi])
    if GLB:
        tm.export(objs, name, os.path.join(GLB, name + '.glb'))
    write(name, spec, {'box': (lo, hi), 'colors': colors, 'lights': [], 'tris': tris, 'collide': [],
                       'pieces': out})
    print('MODEL', name, 'tris', tris, 'meshes', len(objs), 'lights', nlights, 'box', [round(v, 1) for v in lo],
          [round(v, 1) for v in hi])



# ------------------------------------------------------------------------------------------------ the monster camps
# swiat R08 (owner-accepted 100/100, 2026-12-18): the five monster camps of the hunting grounds (PLAN §10), each one
# Import 3D file placed whole at its ground (Data/WorldModels role "camp"): the bandits' camp on the Merchant Road and
# the goblins' camp (the Meadows), the trolls' stilt village and the cultists' barrow village (Duskwood), the ash orcs'
# war camp (Ashen). The art keeps several materials per object (or one object per part and material): the meshes are
# merged by material ("<prefix>_<key>__<Material>", one MeshPart per material, under the MeshPart's triangle budget).
# The collision is built from the art: the palisades' stakes chained into wall runs (their gaps are the gates and the
# breaches), the huts, tents, wagons and towers as boxes fitted round their pieces (`clusters`), the trolls' boardwalks
# as walkable slabs and ramps along their planks (`walks`), the rest by hand from WPISY; the plazas and the gates'
# passages stay free (tests/worldmodels.spec).
CAMP_MAT = {
    'beczka': 'Wood', 'broda': 'Fabric', 'but': 'Fabric', 'cien': 'SmoothPlastic', 'dywan': 'Fabric',
    'dywan2': 'Fabric', 'grzywa': 'Fabric', 'grzywa2': 'Fabric', 'jablko': 'SmoothPlastic', 'kon': 'SmoothPlastic',
    'mul': 'SmoothPlastic', 'kupiec_czapka': 'Fabric', 'kupiec_kaftan': 'Fabric', 'kupiec_plaszcz': 'Fabric',
    'kupiec_spodnie': 'Fabric', 'lata': 'Fabric', 'lata2': 'Fabric', 'lisc': 'Grass', 'lisc2': 'Grass',
    'martwe': 'Wood', 'martwe2': 'Wood', 'obrecz': 'Metal', 'p_czerw': 'Fabric', 'p_krem': 'Fabric',
    'p_musz': 'Fabric', 'p_ochra': 'Fabric', 'p_nieb': 'Fabric', 'p_ziel': 'Fabric', 'pieczec': 'SmoothPlastic', 'pieczen': 'SmoothPlastic',
    'pieczen2': 'SmoothPlastic', 'pioro': 'Fabric', 'pioro2': 'Fabric', 'plomien2': 'Neon', 'stal': 'Metal',
    'sukno_f': 'Fabric', 'sukno_s': 'Fabric', 'sukno_t': 'Fabric', 'swieca': 'SmoothPlastic', 'tarcza': 'WoodPlanks',
    'tusz': 'SmoothPlastic', 'woz2_farba': 'WoodPlanks', 'woz_farba': 'WoodPlanks', 'woz_kolo': 'Wood',
    'zloto_c': 'Metal', 'znak': 'Fabric', 'aksamit': 'Fabric', 'aksamit2': 'Fabric', 'blacha': 'Metal',
    'deski_c': 'WoodPlanks', 'deski_s': 'WoodPlanks', 'deski_z': 'WoodPlanks', 'farba_c': 'SmoothPlastic',
    'farba_n': 'SmoothPlastic', 'klejnot_n': 'Glass', 'klejnot_r': 'Glass', 'klejnot_z': 'Glass', 'lata_f': 'Fabric',
    'lata_m': 'Fabric', 'lata_n': 'Fabric', 'lata_r': 'Fabric', 'lata_z': 'Fabric', 'liscie': 'Grass',
    'liscie2': 'Grass', 'lustro': 'Glass', 'miedz': 'Metal', 'rzepa': 'SmoothPlastic', 'rzepa_l': 'Grass',
    'srebro': 'Metal', 'ubranie_b': 'Fabric', 'ubranie_c': 'Fabric', 'worek2': 'Fabric', 'zeliwo': 'Metal',
    'zupa': 'SmoothPlastic',
    # the trolls (material keys without the art's "ct_")
    'czolo': 'Wood', 'kora2': 'Wood', 'grzyb_n': 'SmoothPlastic', 'gulasz': 'SmoothPlastic', 'kosc2': 'SmoothPlastic',
    'oczodol': 'SmoothPlastic', 'pletwa': 'SmoothPlastic', 'ryba': 'SmoothPlastic', 'ryba_g': 'SmoothPlastic',
    'rzemien': 'Fabric', 'skora2': 'Leather', 'spod': 'Wood', 'trawa_b': 'Grass', 'wiklina': 'Fabric',
    'wiklina2': 'Fabric',
    # the cultists
    'k_v': 'Slate', 'lodyga': 'Grass', 'mrok': 'SmoothPlastic', 'ogien_f': 'Neon', 'ogien_z': 'Neon', 'pak': 'Neon',
    'pak2': 'Neon', 'plomyk': 'Neon', 'strzecha': 'Grass', 'strzecha2': 'Grass', 'strzecha3': 'Grass',
    'sztandar2': 'Fabric', 'trawa_k': 'Grass', 'ziemia2': 'Ground',
    # the ash orcs
    'grot': 'SmoothPlastic', 'flaga': 'Fabric', 'flaga_r': 'Fabric', 'goraco': 'Neon', 'piasek': 'Sand', 'rdza2': 'CorrodedMetal',
    'rog': 'SmoothPlastic', 'skora3': 'Fabric', 'skora_c': 'Fabric', 'skora_j': 'Fabric', 'sloma': 'Grass',
    'tarcza_b': 'SmoothPlastic', 'tarcza_n': 'SmoothPlastic', 'tarcza_z': 'SmoothPlastic',
}


def mat_key(name):
    """The art material's key: without Blender's ".NNN" and the trolls' "ct_"."""
    key = name.split('.')[0]
    return key[3:] if key.startswith('ct_') else key


def island_list(objs, names):
    """(object, points) of every connected piece of the objects whose name starts with one of `names`."""
    out = []
    for ob in objs:
        if any(ob.name.startswith(n) for n in names):
            for pts in island_pieces(ob):
                out.append((ob.name, pts))
    return out


def seg_box(a, b, half, z):
    """A box along a -> b (plan points), `half` wide either side, over the heights `z`."""
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    return rotated_box(cx, cy, length / 2 + half, half, z, yaw)


def chain_runs(points, gap):
    """The points (x, y, ...) as runs: each run walks from an end to its nearest unvisited neighbour while it is
    within `gap`; a gate, a breach or the open back of a ring ends a run."""
    left = list(points)
    runs = []
    while left:
        def degree(p):
            return sum(1 for q in left if q is not p and math.hypot(q[0] - p[0], q[1] - p[1]) < gap)
        start = min(left, key=lambda p: (degree(p), p[0], p[1]))
        run = [start]
        left.remove(start)
        while True:
            last = run[-1]
            near = [q for q in left if math.hypot(q[0] - last[0], q[1] - last[1]) < gap]
            if not near:
                break
            nxt = min(near, key=lambda q: math.hypot(q[0] - last[0], q[1] - last[1]))
            run.append(nxt)
            left.remove(nxt)
        runs.append(run)
    return runs


def stake_walls(objs, opts):
    """The palisade's stakes (pieces at most `maxw` across and `minh` tall, inside `region` when given) chained into
    wall runs, each cut into boxes of about `seg` studs, `half` thick either side, from the ground to the stakes'
    lowest top (at most `top`)."""
    stakes = []
    for _, pts in island_list(objs, opts['names']):
        xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
        if max(max(xs) - min(xs), max(ys) - min(ys)) > opts.get('maxw', 2.5):
            continue
        if max(zs) - min(zs) < opts.get('minh', 4.0):
            continue
        c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(zs))
        region = opts.get('region')
        if region and not region(c[0], c[1]):
            continue
        stakes.append(c)
    out = []
    for run in chain_runs(stakes, opts.get('gap', 3.2)):
        if len(run) < 2:
            continue
        i = 0
        while i < len(run) - 1:
            j = i + 1
            while j < len(run) - 1 and math.hypot(run[j][0] - run[i][0], run[j][1] - run[i][1]) < opts.get('seg', 7):
                j += 1
            top = min(min(p[2] for p in run[i:j + 1]), opts.get('top', 99))
            out.append(seg_box(run[i], run[j], opts.get('half', 0.8), (0, round(top, 1))))
            i = j
    return out


def plan_cells(c, step=0.5):
    """The cells (of `step` studs) of a box's plan."""
    x0, x1, y0, y1 = c['x'][0], c['x'][1], c['y'][0], c['y'][1]
    mx, my, a = (x0 + x1) / 2, (y0 + y1) / 2, math.radians(c.get('yaw') or 0)
    ca, sa = math.cos(a), math.sin(a)
    reach = math.hypot(x1 - x0, y1 - y0) / 2
    out = set()
    for i in range(math.floor((mx - reach) / step), math.ceil((mx + reach) / step)):
        for j in range(math.floor((my - reach) / step), math.ceil((my + reach) / step)):
            dx, dy = (i + 0.5) * step - mx, (j + 0.5) * step - my
            if abs(dx * ca + dy * sa) <= (x1 - x0) / 2 and abs(dy * ca - dx * sa) <= (y1 - y0) / 2:
                out.add((i, j))
    return out


def split_group(group, share):
    """A group of pieces (point lists) halved across its longer side until its pieces cover `share` of its box."""
    cells = plan_cells(fitted_box([q for piece in group for q in piece]))
    covered = set()
    for piece in group:
        covered |= plan_cells(fitted_box(piece))
    if len(group) == 1 or len(covered & cells) >= share * len(cells):
        return [group]
    mids = [(sum(q.x for q in piece) / len(piece), sum(q.y for q in piece) / len(piece)) for piece in group]
    axis = 0 if max(m[0] for m in mids) - min(m[0] for m in mids) >= max(m[1] for m in mids) - min(
        m[1] for m in mids) else 1
    order = sorted(range(len(group)), key=lambda i: mids[i][axis])
    cut_at = max(range(1, len(order)), key=lambda k: mids[order[k]][axis] - mids[order[k - 1]][axis])
    return split_group([group[i] for i in order[:cut_at]], share) + split_group([group[i] for i in order[cut_at:]],
                                                                                share)


def cluster_boxes(objs, opts):
    """Boxes fitted round the pieces of the named objects, pieces closer than `gap` (in plan) taken together; clusters
    under `min` studs across are left out; from `z0` (default: their bottom, at least 0) to their top (at most `top`).
    With `split`, a group whose box is under that part covered by its pieces is halved until its boxes are (a sleeper
    track or a skeleton is no slab: 2026-12-23 audit). Pieces lower than `low` (soot, sand, a flat mound) are walked
    over; `tier`: the pieces up to that height apart from the higher ones (rubble round a tower no part of it)."""
    if opts.get('tier'):
        rest = {k: v for k, v in opts.items() if k != 'tier'}
        return cluster_boxes(objs, dict(rest, low=opts['tier'])) + cluster_boxes(objs, dict(rest, high=opts['tier']))
    pieces = []
    for obname, pts in island_list(objs, opts['names']):
        xs, ys = [p.x for p in pts], [p.y for p in pts]
        region = opts.get('region')
        if region and not region((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2):
            continue
        if not opts.get('low', -99) <= max(p.z for p in pts) < opts.get('high', 1e9):
            continue
        pieces.append([min(xs), max(xs), min(ys), max(ys), pts])
    gap = opts.get('gap', 1.0)
    parent = list(range(len(pieces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, a in enumerate(pieces):
        for j in range(i + 1, len(pieces)):
            b = pieces[j]
            if a[0] - gap <= b[1] and b[0] - gap <= a[1] and a[2] - gap <= b[3] and b[2] - gap <= a[3]:
                parent[find(i)] = find(j)
    groups = {}
    for i, p in enumerate(pieces):
        groups.setdefault(find(i), []).append(p[4])
    out = []

    def add(group, least):
        pts = [q for piece in group for q in piece]
        xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
        if max(max(xs) - min(xs), max(ys) - min(ys)) < least or max(zs) - min(zs) < opts.get('minh', 0.0):
            return
        halves = split_group(group, opts['split']) if opts.get('split') else [group]
        if len(halves) > 1:
            for half in halves:
                add(half, min(least, 2.4))
            return
        b = fitted_box(pts, max(0.0, min(zs)) if opts.get('z0') is None else opts['z0'])
        z0, z1 = b['z']
        b['z'] = (round(z0, 1), round(min(z1, opts.get('top', 99)), 1))
        out.append(b)
    for group in groups.values():
        add(group, opts.get('min', 2.0))
    return out


def walk_slabs(objs, opts):
    """A walkway's planks (the named objects' pieces) chained along the way, cut into slabs of about `seg` studs:
    a box `half` wide under its deck (1 stud thick) where the deck is level, a ramp where it climbs."""
    out = []
    for name in opts['names']:
        planks = []
        for _, pts in island_list(objs, [name]):
            xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
            planks.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(zs)))
        for run in chain_runs(planks, opts.get('gap', 3.0)):
            i = 0
            while i < len(run) - 1:
                j = i + 1
                while j < len(run) - 1 and math.hypot(run[j][0] - run[i][0], run[j][1] - run[i][1]) < opts.get('seg', 6):
                    j += 1
                a, b = run[i], run[j]
                half = opts.get('half', 1.8)
                if abs(b[2] - a[2]) < 0.6:
                    top = max(a[2], b[2])
                    out.append(seg_box(a, b, half, (round(top - 1.0, 1), round(top, 1))))
                else:
                    lo, hi = (a, b) if a[2] < b[2] else (b, a)
                    length = math.hypot(hi[0] - lo[0], hi[1] - lo[1])
                    yaw = math.degrees(math.atan2(hi[1] - lo[1], hi[0] - lo[0])) - 90
                    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
                    out.append(ramp((cx - half, cx + half), (cy - length / 2, cy + length / 2),
                                    (round(lo[2], 1), round(hi[2], 1)), round(lo[2] - 1.0, 1), round(yaw, 1)))
                i = j
    return out


def merge_by_material(objs, prefix):
    """Every material its own object "<prefix>_<material name>" in the art's layout (all the objects' faces of it)."""
    return split_set(objs, prefix, lambda piece, c: 'm')


def ray_trees(objs, names, keep=None):
    """A BVH of every connected piece of the objects named by `names` (prefixes; `name$`: that one only): (tree,
    plan bounds, lowest, highest)."""
    from mathutils.bvhtree import BVHTree
    out = []
    for ob in objs:
        if not any(ob.name == n[:-1] if n.endswith('$') else ob.name.startswith(n) for n in names):
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
        bm.faces.ensure_lookup_table()
        left = set(range(len(bm.faces)))
        while left:
            first = left.pop()
            stack, faces = [first], [first]
            while stack:
                for e in bm.faces[stack.pop()].edges:
                    for f in e.link_faces:
                        if f.index in left:
                            left.remove(f.index)
                            stack.append(f.index)
                            faces.append(f.index)
            index, verts, polys = {}, [], []
            for i in faces:
                poly = []
                for v in bm.faces[i].verts:
                    if v.index not in index:
                        index[v.index] = len(verts)
                        verts.append(v.co.copy())
                    poly.append(index[v.index])
                polys.append(poly)
            xs, ys, zs = [v.x for v in verts], [v.y for v in verts], [v.z for v in verts]
            piece = (BVHTree.FromPolygons(verts, polys), (min(xs), max(xs), min(ys), max(ys)), min(zs), max(zs))
            if keep is None or keep(piece):
                out.append(piece)
        bm.free()
    return out


def top_at(trees, x, y, under=200.0):
    """The highest face of the pieces over the plan point, at most `under`; None beside them."""
    best = None
    for tree, (x0, x1, y0, y1), _, _ in trees:
        if x0 <= x <= x1 and y0 <= y <= y1:
            hit = tree.ray_cast(Vector((x, y, under)), Vector((0, 0, -1)))[0]
            if hit is not None and (best is None or hit.z > best):
                best = hit.z
    return best


def art_relief(opts, step):
    """2026-12-25: a model without a ground mesh of its own: the heights are its build.py's gz(x, y) where has_ground(x, y),
    a hand higher by RELIEF_UNDER (Logic/WorldModels), so the drawn terrain lies at them: grass grows right up to the walls."""
    ns = art_namespace(opts['art'])
    xs, ys = [p[0] for p in ns['OUTLINE']], [p[1] for p in ns['OUTLINE']]
    x0, y0 = math.floor(min(xs) / step) * step, math.floor(min(ys) / step - 3) * step
    nx, ny = math.ceil((max(xs) - x0) / step) + 1, math.ceil((max(ys) - y0) / step) + 1
    rows = [[round(ns['gz'](x0 + i * step, y0 + j * step) + 0.35, 2) if ns['has_ground'](x0 + i * step, y0 + j * step) else None
             for i in range(nx)] for j in range(ny)]
    print('RELIEF', nx, 'x', ny)
    return {'x': x0, 'y': y0, 'step': step, 'nx': nx, 'rows': rows}


def ground_relief(objs, opts):
    """The heights of the ground meshes `names` on a grid of `step` (4, a terrain voxel): Geo.relief. `least`: under it
    the mesh is its own skirt, no ground; `cap` (x, y -> height or None): the ground no higher there. `even` (2026-12-24):
    a height more than that over the middle one of its neighbours is a moss tuft or a stone, not the ground, and a point
    missing among them (a wall's foot) is filled: both take the neighbours' middle height. `skirt` (2026-12-24): so many
    points past the mesh's edge the ground stays at it, a little over: grass laps over the edge, no dark lip. `rim`
    (x, y -> height or None): the ground's own height where the mesh's rim dives under it, never let down.
    2026-12-24: at the end the grid is let down where the ground between its points would come through the mesh."""
    step = opts.get('step', 4.0)
    if opts.get('art'):
        return art_relief(opts, step)
    trees = ray_trees(objs, opts['names'])
    x0 = math.ceil(min(t[1][0] for t in trees) / step) * step
    x1 = math.floor(max(t[1][1] for t in trees) / step) * step
    y0 = math.ceil(min(t[1][2] for t in trees) / step) * step
    y1 = math.floor(max(t[1][3] for t in trees) / step) * step
    skirt = opts.get('skirt', 0)
    x0, x1, y0, y1 = x0 - skirt * step, x1 + skirt * step, y0 - skirt * step, y1 + skirt * step
    nx, ny = round((x1 - x0) / step) + 1, round((y1 - y0) / step) + 1
    rows, rims = [], set()
    for j in range(ny):
        row = []
        for i in range(nx):
            x, y = x0 + i * step, y0 + j * step
            z = top_at(trees, x, y)
            if z is not None and z < opts.get('least', -9.0):
                z = None
            cap = opts['cap'](x, y) if z is not None and opts.get('cap') else None
            rim = opts['rim'](x, y) if z is not None and opts.get('rim') else None
            if rim is not None:
                rims.add((i, j))
                z = rim
            row.append(None if z is None else round(z if cap is None else min(z, cap), 1))
        rows.append(row)
    for _ in range(4 if opts.get('even') else 0):  # (a tuft wider than a cell goes from its rim in)
        old = [list(row) for row in rows]
        for j in range(ny):
            for i in range(nx):
                near = sorted(old[j + b][i + a] for a in (-1, 0, 1) for b in (-1, 0, 1)
                              if (a or b) and 0 <= i + a < nx and 0 <= j + b < ny and old[j + b][i + a] is not None)
                mid, own = near[len(near) // 2] if len(near) >= 5 else None, old[j][i]
                if mid is not None and (own is None or own > mid + opts['even']):
                    rows[j][i] = mid
    inner = [[z is not None for z in row] for row in rows]
    shares = [(k + 0.5) / 5 for k in range(5)]
    under = {}  # cell -> [(share x, share y, the mesh's height there)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            if rims & {(i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)}:
                continue
            if inner[j][i] and inner[j][i + 1] and inner[j + 1][i] and inner[j + 1][i + 1]:
                spots = [(u, v, top_at(trees, x0 + (i + u) * step, y0 + (j + v) * step)) for u in shares for v in shares]
                four = rows[j][i], rows[j][i + 1], rows[j + 1][i], rows[j + 1][i + 1]
                low = min(four)
                if max(four) - low > 2.5:
                    continue  # a cliff's face: let down, the ground at its foot would be a ditch nobody sees
                under[i, j] = [s for s in spots if s[2] is not None and s[2] > low - 1.0]
    bed = opts.get('bed', opts.get('least', -9.0) + 0.1)  # (a pond's bed: waded out of)
    least = [[None if z is None else min(z, max(z - opts.get('down', 0.5), bed)) for z in row] for row in rows]
    for _ in range(12):
        for (i, j), spots in under.items():
            a, b, c, d = rows[j][i], rows[j][i + 1], rows[j + 1][i], rows[j + 1][i + 1]
            over = max(((a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v - z for u, v, z in spots), default=0)
            if over > 0.08:
                for q, r in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)):
                    rows[r][q] = max(rows[r][q] - min(over - 0.06, 0.6) * 0.5, least[r][q])
    rows = [[None if z is None else math.floor(z * 10 + 0.3) / 10 for z in row] for row in rows]
    for n in range(skirt):
        old = [list(row) for row in rows]
        for j in range(ny):
            for i in range(nx):
                near = [old[j + b][i + a] for a in (-1, 0, 1) for b in (-1, 0, 1)
                        if 0 <= i + a < nx and 0 <= j + b < ny and old[j + b][i + a] is not None]
                if old[j][i] is None and near:
                    rows[j][i] = round(sum(near) / len(near) + (0.6 if n == 0 else 0.1), 1)
    print('RELIEF', nx, 'x', ny)
    return {'x': x0, 'y': y0, 'step': step, 'nx': nx, 'rows': rows}


def build_camp(name, spec):
    objs = load(spec)
    if spec.get('cut'):
        objs = keep_only(cut(objs, spec['cut']))
    if spec.get('edit'):
        spec['edit'](objs)  # a thing of the art moved (never its own file)
    collide = list(spec.get('collide', []))
    for opts in spec.get('stakes', []):
        collide += stake_walls(objs, opts)
    for opts in spec.get('clusters', []):
        collide += cluster_boxes(objs, opts)
    for opts in spec.get('walks', []):
        collide += walk_slabs(objs, opts)
    if spec.get('collide_fn'):
        collide += spec['collide_fn'](objs, spec)  # R09
    relief = ground_relief(objs, spec['relief']) if spec.get('relief') else None
    prefix = spec['prefix']
    for ob in objs:
        ob.name = 'src_' + ob.name  # split_set reads "<prefix>_<piece>" names: any piece goes to one bucket
    # `apart`: art objects kept out of the merge as groups of their own ("<object>_<material>", a turning wheel's `spin`)
    groups = [(prefix, [ob for ob in objs if not any(ob.name.startswith('src_' + a) for a in spec.get('apart', []))])]
    groups += [(a, [ob for ob in objs if ob.name.startswith('src_' + a)]) for a in spec.get('apart', [])]
    assert all(g for _, g in groups), '%s: `apart` names no object' % name
    groups = [(ob, p) for p, g in groups for ob in merge_by_material(g, 'src')]
    objs = [ob for ob, _ in groups]
    mats = dict(MAT)
    mats.update(CAMP_MAT)
    mats.update(R09_MAT)
    mats.update(spec.get('mats', {}))
    colors = {}
    mesh_max = 0
    for ob, prefix in groups:
        mat_name = ob.data.materials[0].name
        key = mat_key(mat_name)
        mat = mats.get(key)
        assert mat, '%s: no Roblox material for %s' % (name, key)
        suffix = mat_name.split('.')[1] if '.' in mat_name else None
        base = '%s_%s' % (prefix, key) + ('_%d' % int(suffix) if suffix else '')
        colors[base] = spec.get('colors', {}).get(base) or tm.colour_of(ob)
        ob.name = ob.data.name = '%s__%s' % (base, mat)
        mesh_max = max(mesh_max, sum(len(p.vertices) - 2 for p in ob.data.polygons))
    lo, hi = tm.bounds(objs)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    lights = lamp_lights(objs, spec) + spec.get('lights', [])
    if GLB:
        tm.export(objs, name, os.path.join(GLB, name + '.glb'))
    write(name, spec, {'box': (lo, hi), 'colors': colors, 'lights': lights, 'tris': tris, 'collide': collide,
                       'mesh_max': mesh_max, 'relief': relief})
    print('MODEL', name, 'tris', tris, 'meshes', len(objs), 'mesh max', mesh_max, 'lights', len(lights), 'collide',
          len(collide), 'box', [round(v, 1) for v in lo], [round(v, 1) for v in hi])


def ellipse_band(cx, cy, ax, ay, band):
    """Whether a plan point lies within `band` studs of the ellipse (centre, semi-axes)."""
    def f(x, y):
        r = math.hypot((x - cx) / ax, (y - cy) / ay)
        return abs(r - 1.0) * min(ax, ay) < band
    return f


def ring_boxes(c, r, n, z, half, skip):
    """A ring of `n` wall boxes round the plan point `c` (radius `r`), leaving out those whose middle's angle
    (degrees, from +x counter-clockwise) passes `skip`."""
    out = []
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        mid = math.degrees((a0 + a1) / 2)
        if skip(mid):
            continue
        a = (c[0] + math.cos(a0) * r, c[1] + math.sin(a0) * r)
        b = (c[0] + math.cos(a1) * r, c[1] + math.sin(a1) * r)
        out.append(seg_box(a, b, half, z))
    return out


def lamp(p, rng=18, bright=1.2, color=WARM):
    return light(p, rng, bright, color, lamp=True)


def fire(p, rng, bright=1.6, color='#FF9A50'):
    return light(p, rng, bright, color, lamp=False)



def bandit_lookout():
    """The dead tree with the watchman's platform (oboz-bandytow/build.py `dead_tree_lookout`, its place (-22, -7)): the
    trunk, the deck at 14.15 with its rails on three sides, the ladder's truss at the open back (the camp's side). No
    collision on the canvas (3.8 .. 4.9 over the deck) and the log to sit on, where the climber steps in."""
    px, py, top = -45.9, -25.3, 14.15
    f = (px, py, 0.0)
    return [
        cyl((-46.5, -25.3), 1.5, (-0.5, 13.5)),
        cyl((-46.0, -25.5), 0.9, (13.5, 24.0)),
        frame_box(f, (-3.3, 3.3), (-3.46, 3.46), (13.5, top)),
        frame_box(f, (-3.1, 3.1), (-3.35, -3.05), (top, top + 2.9)),
        frame_box(f, (-3.15, -2.85), (-3.2, 3.2), (top, top + 2.9)),
        frame_box(f, (2.85, 3.15), (-3.2, 3.2), (top, top + 2.9)),
        ladder_truss(f, 1.2, 4.5, 0.0, top),
    ]


def bandit_platform():
    """The fighting platform by the gate (oboz-bandytow/build.py `fighting_platform`, PLAT): the deck at 5.2 on its posts, the
    breastwork leaning over the palisade, a rail at the west end and along half the back (a jump down past it), the ladder's
    truss at the open east end. No collision on the hide roof (4 over the deck), as on the other lookout."""
    x0, x1, yf, yb, top = 13.4, 20.6, -17.3, -13.4, 5.2
    posts = [cyl((x, y), 0.3, (0, top - 0.5)) for x in (x0 + 0.2, 17.2, x1 - 0.2) for y in (yf + 0.3, yb - 0.2)]
    return posts + [
        box((x0 - 0.1, x1), (yf - 0.2, yb), (top - 0.5, top)),
        box((x0, x1), (yf - 0.6, yf - 0.1), (top, top + 2.6)),
        box((x0, x0 + 0.35), (yf, yb), (top, top + 2.0)),
        box((x0, 17.3), (yb - 0.35, yb - 0.05), (top, top + 2.0)),
        ladder_truss((x1, -15.15, 0.0), 1.05, 0.0, 0.0, top),
    ]


def bandit_solids():
    """The bandits' camp (oboz-bandytow/build.py v03): what stops a body, in the art's studs. The tents are canvas walls
    with a floor to walk on, the chief's with its bed and coffer, the small ones with a strip under the ridge."""
    out = []
    # the chief's pavilion: twelve panels on r 7.4 round (0, 28), the door to -Y; the roof over the head
    c, r = (0.0, 28.0), 7.3
    at = [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in range(-75, 285, 30)]
    out += [seg_box(at[k], at[k + 1], 0.2, (0, 5.0)) for k in range(11)]
    out += [cyl(c, 7.9, (4.9, 6.6)), cyl(c, 5.2, (6.6, 9.4)), cyl(c, 2.6, (9.4, 13.0)), cyl(c, 0.25, (0, 4.9))]
    out += [box((-5.4, -1.2), (31.0, 33.4), (0, 1.0)), rotated_box(2.2, 32.4, 1.1, 0.7, (0, 1.4), -23),
            box((3.8, 5.4), (29.4, 31.0), (0, 1.5))]
    out += [box((1.95, 3.55), (18.5, 19.8), (0, 3.4)), box((-3.7, -1.9), (18.3, 19.8), (0, 1.9))]  # the seat, its coffer
    out += [cyl((x, 16.9), 0.2, (0, 4.6)) for x in (-4.0, 4.0)] + [cyl((x, 15.1), 0.3, (0, 8.6)) for x in (-6.6, 6.6)]
    # the small tents: the two slopes as low walls either side of the strip, the back
    for x, y, rz, half in ((-42.8, 3.4, 0.1, 3.8), (-25.5, 11.0, math.pi + 0.5, 3.5), (-44.0, -8.0, 0.55, 3.8),
                           (42.0, 18.0, math.pi + 0.15, 3.5), (40.0, 31.0, math.pi + 0.35, 3.8),
                           (16.0, 34.0, -math.pi / 2 + 0.2, 3.5)):
        f = (x, y, rz)
        out += [frame_box(f, (-half, half), (1.35, 3.0), (0, 3.2)), frame_box(f, (-half, half), (-3.0, -1.35), (0, 3.2)),
                frame_box(f, (-half, -half + 0.4), (-1.35, 1.35), (0, 4.8))]
    out += [
        rotated_box(-14.5, -26.0, 4.0, 1.8, (0, 3.8), 6.9),  # the overturned wagon
        rotated_box(30.0, -35.0, 4.1, 2.4, (0, 5.4), -10.3),  # the second one
        rotated_box(38.6, -5.6, 4.0, 2.6, (0, 1.9), 65.9),  # the one taken apart in the camp
        rotated_box(-16.0, -6.0, 2.3, 2.1, (0, 5.2), 17.2),  # the cage (the merchant inside)
        rotated_box(-11.8, 14.6, 2.0, 0.4, (0, 4.8), 25.8),  # the wanted board
        cyl((0, 4), 1.9, (0, 1.0)), cyl((-35.5, 0.5), 1.4, (0, 2.0)), cyl((-14.0, 25.0), 1.3, (0, 2.0)),  # the fires
        rotated_box(25.4, 24.7, 5.7, 0.6, (0, 3.6), -6.9),  # the sorters' shelves
        rotated_box(21.6, 21.4, 2.8, 0.95, (0, 1.75), -3.4), rotated_box(29.4, 20.6, 2.6, 0.95, (0, 1.75), -17.2),
        rotated_box(17.9, 22.0, 0.8, 1.3, (0, 1.4), 0), cyl((32.8, 20.0), 0.9, (0, 2.3)),  # sacks, crates by the tables
        rotated_box(13.0, 23.4, 2.6, 1.4, (0, 1.6), 0),  # the hoard's coffers and sacks
        rotated_box(17.0, -14.85, 2.5, 0.5, (0, 3.0), 0), cyl((29.0, -14.6), 1.0, (0, 2.8)), cyl((33.2, -14.2), 1.0, (0, 2.8)),
        rotated_box(48.6, -5.8, 0.7, 3.4, (0, 2.0), 2.9), rotated_box(50.2, -5.9, 0.6, 3.2, (0, 2.8), 2.9),  # the stall
        rotated_box(-7.0, -38.0, 3.6, 0.8, (0, 1.6), 20), rotated_box(20.5, -37.0, 3.6, 0.8, (0, 1.6), -17),  # the barriers
        rotated_box(-11.4, -27.2, 1.6, 1.3, (0, 1.6), 0),
        rotated_box(18.8, -23.0, 3.4, 0.9, (0, 1.9), 4.6), rotated_box(18.4, -21.5, 3.6, 0.7, (0, 2.6), 2.9),  # the barricade
        # the yard: the loot under the canvas, the wheels, the spears, the robbers' map
        rotated_box(-34.8, -51.0, 4.7, 0.8, (0, 2.3), 1.7),
        rotated_box(-25.2, -48.8, 2.8, 1.4, (0, 1.5), 28.6), rotated_box(-52.0, -31.5, 0.6, 2.7, (0, 3.4), 0),
        rotated_box(-37.6, -20.6, 2.3, 0.8, (0, 1.7), 1.7),
        cyl((-33.2, -18.5), 0.65, (0, 8.6)), cyl((-22.4, -18.3), 0.65, (0, 8.6)), cyl((-18.0, -38.8), 0.65, (0, 8.6)), cyl((-18.3, -27.2), 0.65, (0, 8.6)),
        cyl((-32.6, -20.6), 0.25, (0, 8.0)), cyl((-19.6, -40.6), 0.25, (0, 8.4)),
    ]
    out += [box((-7.0, -3.5), (-17.4, -15.8), (0, 1.8))]  # behind the crate and the barrel: no hole to fall into
    # the captain's stage: the deck 1.1 high with a step cut into its front, the seat and its high back, the chest, the fire
    # bowls, the banners' poles
    f = (-48.4, -44.4, math.radians(124))
    out += [frame_box(f, x, y, z) for x, y, z in (
        ((-4.3, 4.3), (-0.6, 2.3), (0, 1.1)), ((-4.3, -1.45), (-1.4, -0.6), (0, 1.1)), ((1.45, 4.3), (-1.4, -0.6), (0, 1.1)),
        ((-1.45, 1.45), (-1.4, -0.6), (0, 0.55)), ((-1.35, 1.35), (0.35, 1.5), (1.1, 2.2)), ((-2.0, 2.0), (1.4, 2.1), (1.1, 5.9)),
        ((1.9, 3.4), (0.4, 1.5), (1.1, 2.1)))]
    out += [cyl(frame_pt(f, s * 3.45, -0.6), 0.5, (1.1, 2.6)) for s in (-1, 1)]
    out += [cyl(frame_pt(f, s * 4.75, 1.75), 0.25, (0, 12.0)) for s in (-1, 1)]
    out += [cyl((1.4, -8.6), 0.8, (0, 1.8)), rotated_box(-8.4, 9.4, 1.9, 0.75, (0, 2.3), 63), cyl((-9.0, -11.2), 0.8, (0, 2.1))]
    # the paddock (x -53 .. -37, y 22.6 .. 37; its way in from the east, y 27.1 .. 31.7), the bales and the trough
    out += [box((-53.2, -52.8), (22.5, 37), (0, 2.5)), box((-53, -37), (22.4, 22.7), (0, 2.5)),
            box((-53, -37), (36.6, 37.1), (0, 5.0)), box((-37.2, -36.9), (22.5, 27.1), (0, 2.5)),
            box((-37.2, -36.9), (31.7, 37), (0, 2.5))]
    # the plaza's west edge: the netted stack of crates, the trophy pole
    out += [rotated_box(-18.4, 11.4, 2.2, 2.2, (0, 3.5), 20), rotated_box(-18.4, 11.4, 1.3, 1.3, (3.5, 6.6), 20), cyl((-12.6, 6.2), 0.8, (0, 9.6))]
    # barrels and stacked crates by the walls
    out += [cyl(p, 0.75, (0, 2.0)) for p in ((26.2, -15.6), (-4.2, -15.6), (-51.6, -6.6), (-50.8, -8.6), (51.8, 23.6),
                                             (30.2, 38.0), (-12.2, -14.8), (45.8, 12.6))]
    out += [cyl(p, 0.85, (0, 2.6)) for p in ((-6.2, -15.4), (-52.4, 13.4), (50.4, 26.0), (28.4, 37.4), (-14.0, -14.6),
                                             (47.2, 14.0))]
    return out


def troll_solids(spec):
    """The trolls' village (chaty-trolli/build.py v03): its SOLIDS; its LIGHTS, FIRES and SMOKE go into the spec."""
    ns = art_namespace('chaty-trolli/build.py')
    ns['build_all']()
    at = lambda p: tuple(round(v, 2) for v in p)
    spec['lights'] = [light(at(p), rng, bright, '#73FFEB', lamp=False) if kind == 'cold' else (fire if kind == 'fire' else lamp)(at(p), rng, bright)
                      for p, kind, rng, bright in ns['LIGHTS']]
    spec['fx'] = [{'kind': 'fire', 'p': at(p)} for p in ns['FIRES']] + [{'kind': 'smoke', 'p': at(p), 'color': '#8C9AA8'} for p in ns['SMOKE']]
    return art_solids(ns)


def goblin_solids():
    """The goblins' camp (oboz-goblinow/build.py v03): the boxes and posts its functions note while they build."""
    ns = art_namespace('oboz-goblinow/build.py')
    ns['build_all']()
    out = []
    for kind, x, y, hx, hy, yaw, z0, z1 in ns['SOLIDS']:
        out.append(cyl((x, y), round(max(hx, hy), 2), (z0, z1)) if kind == 'cyl' else rotated_box(x, y, hx, hy, (z0, z1), yaw))
    return out


def goblin_lights():
    """The camp's lamps: the kitchen's fire, the glow of the hoard, the torches, the gate's and the court's lanterns, the
    houses' windows."""
    return [fire((37, -10, 2.4), 26, 1.6), light((10, 12.5, 8.5), 26, 1.5, '#FFD27A', lamp=False),
            light((1.6, 44.4, 3.0), 14, 1.2, '#FFD27A', lamp=False)] + [
        lamp(p, 16, 1.1) for p in ((-10.8, -41.8, 5.4), (10.6, -40.8, 5.6), (-28.4, -25.0, 5.8), (-28.6, 0.6, 5.4), (-19.0, 9.6, 5.6),
                                   (-29.4, 26.4, 5.8), (-6.6, 38.0, 5.4), (30.4, 19.4, 5.6), (27.6, -22.6, 5.8), (41.0, 5.6, 5.4),
                                   (27.0, 33.0, 5.6))] + [
        lamp(p, 14, 1.0) for p in ((-3.4, -43.8, 6.6), (3.4, -43.8, 6.6), (-4.6, 11.4, 6.2), (24.6, 11.4, 6.2),
                                   (-41.6, -18.8, 3.6), (-46.4, -5.6, 3.4), (-42.6, 9.8, 7.4), (42.2, -18.8, 3.0),
                                   (45.8, -5.6, 3.0), (42.0, 10.2, 3.0), (31.4, 22.6, 4.4))]


def goblin_lookouts():
    """The goblins' two perches (oboz-goblinow/build.py `lookouts`): the tripod's legs as one post, the platform, the
    barrel nest on it as a ring of walls (WPISY: the scout stands in the barrel, on the platform's floor), the ladder's
    truss up to the barrel's rim: a player climbs over it and stands inside. The parasol has no collision."""
    out = []
    for (x, y, rz, k) in ((-28.0, -33.0, 0.0, 1.3), (30.0, -36.0, 0.6, 1.0)):
        f = (x, y, rz)
        floor, rim = round(11.05 * k, 2), round(13.2 * k, 2)
        out.append(cyl((x, y), round(1.4 * k, 2), (-0.5, round(10.7 * k, 2))))
        out.append(frame_box((x, y, rz + 0.2), (-1.8 * k, 1.8 * k), (-1.6 * k, 1.6 * k), (10.7 * k, floor)))
        out += ring_boxes((x, y), 1.4 * k, 8, (floor, rim), 0.12, lambda a: False)
        out.append(ladder_truss(f, -0.1 * k, -1.7 * k - 1.0, 0.0, rim))
    return out


ORC_TOWER_T = (215.0, 325.0, 145.0, 35.0)  # degrees on the palisade's ellipse (54 x 48)
ORC_TOWERS = [(round(54.0 * 0.985 * math.cos(math.radians(t)), 2), round(48.0 * 0.985 * math.sin(math.radians(t)), 2), t)
              for t in ORC_TOWER_T]


def orc_towers():
    """The four watchtowers on the orcs' palisade (oboz-orkow/build.py `watchtower`: its frame's +y towards the camp):
    the braced legs as one body up to the deck (11.95), the parapet of pales on the outer and the side edges, the rail
    on the inner one, the ladder's truss up to that rail."""
    out = []
    for (x, y, t) in ORC_TOWERS:
        a = math.radians(t)
        f = (x, y, math.atan2(math.sin(a) / 48.0, math.cos(a) / 54.0) + math.pi / 2)
        top = 11.95
        out += [
            frame_box(f, (-3.4, 3.4), (-3.4, 3.4), (0.0, top)),
            frame_box(f, (-3.4, 3.4), (-3.55, -3.15), (top, top + 1.8)),
            frame_box(f, (-3.55, -3.15), (-3.4, 3.4), (top, top + 1.6)),
            frame_box(f, (3.15, 3.55), (-3.4, 3.4), (top, top + 1.6)),
            frame_box(f, (-3.1, 3.1), (3.05, 3.35), (top, top + 1.05)),
            ladder_truss(f, 0.0, 4.45, 0.0, top + 1.05),
        ]
    return out


def cult_collision(objs, spec):
    """The cultists' settlement by its build.py (v04): the barrow either side of its cut way in, the Tower of the Eye with
    its wing and stair turret on it, the houses at their places in HOUSES by kind (jettied, round, turf, hooded, on
    stilts with its stair, the open shed), the elder's double house and the assembly hall. No collision: the path's
    slabs and candles, the ritual mark, braziers, banners, racks, the garden."""
    ns = art_namespace(spec['art_build'])
    ground = ns['ground']
    out = [
        # the barrow (radii 17 x 14 round (0, 33), 13 high)
        box((-17, -3.3), (21, 47), (0, 11)),
        box((3.3, 17), (21, 47), (0, 11)),
        box((-3.3, 3.3), (26, 47), (0, 13)),
        # the tower's foot and timber storey, its cap, the wing and the turret
        box((-5.3, 6.4), (28.2, 39.6), (0, 23.6)),
        cyl((1.0, 33.4), 5.0, (23.6, 33.0)),
        box((-15.2, -4.8), (30.2, 38.2), (0, 17.0)),
        cyl((8.9, 33.2), 3.7, (0, 21.5)),
    ]

    def at(x, y, deg):
        return (x, y, math.radians(deg) + math.pi / 2), ground(x, y) - 0.1
    for kind, x, y, deg, seed, opts in ns['HOUSES']:
        f, z = at(x, y, deg)
        low = z - 1.2
        if kind == 'tall':
            out += [frame_box(f, (-4.6, 4.6), (-4.5, 4.5), (low, z + 5.6)),
                    frame_box(f, (-5.3, 5.3), (-5.3, 5.3), (z + 5.6, z + 13.0)),
                    frame_box(f, (-2.6, 2.6), (-5.3, 5.3), (z + 13.0, z + 19.0))]
        elif kind == 'round':
            s = opts[1]
            out += [cyl((x, y), 5.1 * s, (low, z + 9.0 * s)), cyl((x, y), 2.8 * s, (z + 9.0 * s, z + 14.0 * s)),
                    frame_box(f, (-2.0 * s, 2.0 * s), (-6.2 * s, -4.0 * s), (low, z + 6.0 * s))]
        elif kind == 'turf':
            out += [frame_box(f, (-6.7, 6.7), (-4.4, 4.6), (low, z + 5.0)), frame_box(f, (-6.7, 6.7), (-2.4, 2.6), (z + 5.0, z + 8.6))]
        elif kind == 'hood':
            s = opts[1]
            out += [frame_box(f, (-4.6 * s, 4.6 * s), (-4.6 * s, 4.6 * s), (low, z + 4.0 * s)),
                    frame_box(f, (-2.8 * s, 2.8 * s), (-4.8 * s, 4.6 * s), (z + 4.0 * s, z + 8.5 * s)),
                    frame_box(f, (-1.2 * s, 1.2 * s), (-5.0 * s, 4.6 * s), (z + 8.5 * s, z + 12.5 * s))]
        elif kind == 'stilt':
            out += [frame_box(f, (sx * 3.5 - 0.6, sx * 3.5 + 0.6), (sy * 3.1 - 0.6, sy * 3.1 + 0.6), (low, z + 5.2))
                    for sx in (-1, 1) for sy in (-1, 1)]
            out += [frame_box(f, (-6.9, 4.5), (-6.2, -3.6), (z + 5.2, z + 5.7)), frame_box(f, (-4.5, 4.5), (-3.6, 4.1), (z + 5.2, z + 10.5)),
                    frame_box(f, (-2.4, 2.4), (-3.6, 3.6), (z + 10.5, z + 17.0))]
            out += [frame_box(f, (-6.8, -3.4), (-6.2 - 0.9 * (5 - k), -6.2 - 0.9 * (4 - k)), (z + 1.04 * k - 0.9, z + 1.04 * k + 0.35))
                    for k in range(5)]
        elif kind == 'shed':
            out += [frame_box(f, (-4.8, 4.8), (0.4, 3.0), (low, z + 5.4)), frame_box(f, (1.8, 4.3), (-0.9, 0.4), (low, z + 1.8))]
            out += [cyl(frame_pt(f, sx * 4.5, -2.7), 0.45, (low, z + 7.2)) for sx in (-1, 1)]
    f, z = at(*ns['LEADER'][:3])
    out += [frame_box(f, (-6.1, 6.1), (-4.4, 4.4), (z - 1.4, z + 6.0)), frame_box(f, (-6.8, 6.8), (-5.1, 5.1), (z + 6.0, z + 13.0)),
            frame_box(f, (-6.8, 6.8), (-2.4, 2.4), (z + 13.0, z + 18.5)), frame_box(f, (0.9, 6.7), (-7.7, -5.1), (z + 6.3, z + 13.0))]
    out += [cyl(frame_pt(f, lx, -7.2), 0.5, (z - 1.2, z + 6.3)) for lx in (1.3, 6.3)]
    f, z = at(*ns['HALL'][:3])
    out += [frame_box(f, (-6.4, 6.4), (-9.2, 9.2), (z - 1.6, z + 6.5)), frame_box(f, (-4.0, 4.0), (-10.2, 10.2), (z + 7.5, z + 11.0)),
            frame_box(f, (-1.8, 1.8), (-10.2, 10.2), (z + 11.0, z + 15.5))]
    out += [cyl(frame_pt(f, sx * 4.6, -10.8), 0.5, (z - 1.2, z + 7.5)) for sx in (-1, 1)]
    return out


CAMPS = {
    # Szepczące Łąki, Kupiecki Trakt (lvl 9-14 ground): the bandits' camp (v03, sized for a player of 5 at the placement's
    # 1.55). The open middle (19, 4) r 16 and the strippers' yard (-36, -36) r 13, the Elite's, stay free; the yard opens to
    # the road's side (y -38 .. -28 at x -18) and through the sally gap (x -32.4 .. -23.2) into the camp. The chief's tent
    # is walked into.
    'world_bandit_camp_01': {
        'art': 'oboz-bandytow/v03.glb', 'source': 'swiat.oboz-bandytow v03', 'prefix': 'bandyci',
        'drop': ['world_bandit_camp_01__ref'],
        'mats': {'oczy': 'SmoothPlastic', 'kamien': 'Slate', 'kamien2': 'Slate'},
        'colors': {'bandyci_plomien': '#FF7A24', 'bandyci_plomien2': '#FFB347'},
        'shadowless': ['bandyci_plomien', 'bandyci_plomien2', 'bandyci_ogien', 'bandyci_lina', 'bandyci_swieca'],
        'lamps': {'bandyci_ogien': (14, 1.1)},
        'lights': [
            fire((0, 4, 3.0), 30, 1.8), fire((-35.5, 0.5, 2.2), 18, 1.2),  # the camp's fire, the west group's
            # the fire bowls of the captain's stage (2026-12-25: 30 and 2.2 each flooded the Elite's yard orange)
            fire((-46.1, -47.1, 4.4), 18, 1.1), fire((-49.9, -41.4, 4.4), 18, 1.1),
        ] + [lamp((x, y, 4.4), 16, 1.2) for x, y in (
            (-0.6, -19.8), (14.6, -19.8), (-5.4, 14.7), (5.4, 14.7),  # the gate's torches, by the chief's flags
            (-51.4, -37.0), (-41.6, -50.2), (-27.6, -50.6), (-22.0, -21.0),  # the yard's
            (-9.5, 17.5), (-1.4, -16.6), (-22.0, -14.5), (33.6, 14.6), (-36.0, 13.0), (36.2, 3.4), (-30.0, 34.5),
            (25.6, -14.6), (48.4, 11.0))],
        'fx': [{'kind': 'fire', 'p': (0, 4, 0.6)}, {'kind': 'fire', 'p': (-35.5, 0.5, 0.4)},
               {'kind': 'fire', 'p': (-46.0, -46.9, 2.6)}, {'kind': 'fire', 'p': (-49.8, -41.2, 2.6)}],
        'stakes': [{'names': ['oboz_palisada'], 'maxw': 2.5, 'minh': 4.0, 'gap': 3.0, 'seg': 7, 'half': 0.6}],
        'collide': bandit_solids() + bandit_lookout() + bandit_platform(),
    },
    # Szepczące Łąki, Gobliński Obóz (lvl 13-18 ground): the goblin thieves' stash (v03); the gate (11 between its posts) at
    # -Y, the yard round (-10, -25), the Elite's fenced court round (12, -5) before the hoard and the chief's throne, the cave
    # in the Mound's bank at the back. What stops a body is written by the art's own build.py as it builds (SOLIDS).
    'world_goblin_camp_01': {
        'art': 'oboz-goblinow/v03.glb', 'source': 'swiat.oboz-goblinow v03', 'prefix': 'gobliny',
        'drop': ['oboz_goblinow__ref'],
        'mats': {'kamien': 'Slate', 'kamien2': 'Slate', 'skala': 'Rock', 'skala2': 'Rock', 'mech_c': 'Grass', 'sloma': 'Grass',
                 'farba_z': 'WoodPlanks', 'farba_f': 'WoodPlanks', 'bloto': 'Ground', 'bloto2': 'Ground',
                 'bloto3': 'Ground', 'bloto4': 'Ground'},
        'colors': {'gobliny_plomien': '#FF7A24', 'gobliny_plomien2': '#FFB347'},
        'shadowless': ['gobliny_plomien', 'gobliny_plomien2', 'gobliny_ogien', 'gobliny_cien', 'gobliny_lina', 'gobliny_bloto',
                       'gobliny_bloto2', 'gobliny_bloto3', 'gobliny_bloto4'],
        'lights': goblin_lights(),
        'fx': [{'kind': 'fire', 'p': (37, -10, 0.9)}],
        'collide': goblin_lookouts(),
        'collide_fn': lambda objs, spec: goblin_solids(),
    },
    # Mroczny Bór, Trolle Bagno (lvl 32-40 ground): the trolls' village (v03) in the marsh (origin = the water level): the
    # gate of tusks at -Y, the plaza's trodden mud, the island with the cauldron and the great totem, the chief's hall and
    # six huts of six kinds on stilts round it (one sunk), the Elite's ring with the chief's seat west of the plaza. The
    # solid things, the walked decks, the lamps, flames and smoke are written by the art's own build.py as it builds.
    'world_troll_village_01': {
        'art': 'chaty-trolli/v03.glb', 'source': 'swiat.chaty-trolli v03', 'prefix': 'trolle',
        'mats': {'grzyb': 'Neon', 'grzyb_c': 'Neon', 'grzyb_n': 'SmoothPlastic', 'kamien': 'Slate', 'kamien2': 'Slate', 'skora': 'Leather',
                 'skora2': 'Leather', 'skora3': 'Leather', 'bloto': 'Mud', 'bloto2': 'Mud', 'kaluza': 'SmoothPlastic', 'kladka': 'WoodPlanks',
                 'szary': 'Wood', 'kora3': 'Wood', 'kora4': 'Wood', 'szmata': 'Fabric', 'mech': 'Grass', 'mech2': 'Grass', 'strzecha': 'Grass', 'strzecha2': 'Grass',
                 'skorupa': 'Slate', 'skorupa2': 'Slate', 'muszla': 'SmoothPlastic', 'kosc': 'SmoothPlastic', 'kosc2': 'SmoothPlastic',
                 'rdza': 'CorrodedMetal', 'zloto': 'Metal', 'lisc': 'Grass', 'oczodol': 'SmoothPlastic', 'spod': 'Wood'},
        'shadowless': ['trolle_plomien', 'trolle_ogien', 'trolle_zar', 'trolle_wnetrze', 'trolle_grzyb', 'trolle_grzyb_c', 'trolle_kaluza',
                       'trolle_lisc', 'trolle_bloto', 'trolle_bloto2', 'trolle_rzemien'],
        'collide_fn': lambda objs, spec: troll_solids(spec),
    },
    # Mroczny Bór, Osada Kultystów (lvl 29-37 ground): the cultists' barrow village (v04); its own ground (raised round
    # the barrow), the gate (two marked stones and a cord of amulets) at -Y, side ways out west and east, the ritual
    # circle in the middle, the barrow with its portal behind. Open to the monsters: the yard between the gate and the
    # circle, both lanes and the ring round the circle.
    'world_cult_village_01': {
        'art': 'osada-kultystow/v04.glb', 'source': 'swiat.osada-kultystow v04', 'prefix': 'kult',
        'art_build': 'osada-kultystow/build.py',
        'drop': ['world_cult_village_01__ref'],
        'relief': {'names': ['kult_trawa$', 'kult_trawa2$', 'kult_mech', 'kult_ziemia'], 'least': -2.5, 'step': 3.0,
                   'even': 1.0, 'skirt': 2},
        'mats': dict({k: 'RoofShingles' for k in ('dach_f', 'dach_f2', 'dach_f3', 'dach_w', 'dach_w2', 'dach_w3')}, **{
            'k_dark': 'Slate', 'k_light': 'Slate', 'k_mid': 'Slate', 'skora': 'Fabric', 'drzwi': 'WoodPlanks',
            'sloma': 'Grass', 'sloma2': 'Grass', 'sloma3': 'Grass', 'tynk_c': 'SmoothPlastic', 'tynk_c2': 'SmoothPlastic',
            'popiol': 'Slate', 'rygle': 'Wood'}),
        'shadowless': ['kult_pioro', 'kult_pioro2', 'kult_sznur', 'kult_kosc', 'kult_plomyk', 'kult_ogien_z',
                       'kult_ogien_f', 'kult_runa', 'kult_znak', 'kult_lodyga', 'kult_lisc', 'kult_lisc2', 'kult_pak',
                       'kult_pak2', 'kult_okno', 'kult_popiol'],
        'lights': [
            fire((-10, -1.4, 5.7), 22, 1.4, '#A86BFF'), fire((10, -1.4, 5.7), 22, 1.4, '#A86BFF'),  # the baskets
            fire((-10, 15.4, 5.7), 22, 1.4, '#A86BFF'), fire((10, 15.4, 5.7), 22, 1.4, '#A86BFF'),
            fire((-18.2, -27, 4.2), 22, 1.4, '#A86BFF'), fire((18.2, -27, 4.2), 22, 1.4, '#A86BFF'),
            fire((-32.3, 25.0, 8.2), 20, 1.3, '#A86BFF'),
            fire((-40, -13, 1), 16, 1.2, '#A86BFF'), fire((40.5, -15, 1.5), 16, 1.2, '#A86BFF'),  # the lanes' fires
            fire((2.2, 7.9, 4.7), 18, 1.4, '#80FF59'),  # the altar's bowl
            light((0, 24.8, 1.1), 12, 1.0, '#B366FF', lamp=False),  # the barrow's portal
            light((0.5, 24.0, 19.5), 30, 1.8, '#B366FF', lamp=False),  # the great Eye on the tower
            lamp((37.0, 20.0, 5.0), 20, 1.3, '#B366FF'),  # the assembly hall's doors
            light((37.9, 6.7, 2.6), 18, 1.2, '#A050FF', lamp=False),  # the ritual mark
            lamp((-29.2, -21.0, 3.4), 16, 1.2, '#FFD9A0'),  # the candle maker's shelves
            lamp((1.5, -53.5, 2.6), 14, 1.0, '#C9A6FF'), lamp((-1.0, -40, 1.6), 12, 0.9, '#C9A6FF'),  # the path's candles
            lamp((0.5, -14, 2.0), 12, 0.9, '#C9A6FF'),
            lamp((-54, -4, 2.5), 12, 0.6, '#C8FF7A'),  # the garden
        ],
        'stakes': [{'names': ['kult_belki', 'kult_deski2'], 'maxw': 2.6, 'minh': 3.0, 'gap': 3.6, 'seg': 7,
                    'half': 0.7, 'top': 5.5, 'region': ellipse_band(0, 0, 66, 54, 4.0)}],
        'clusters': [
            # the standing stones of the circle and the boundary stones behind the barrow
            {'names': ['kult_k_dark', 'kult_k_mid', 'kult_k_light', 'kult_k_v'], 'gap': 0.3, 'min': 1.2, 'minh': 2.5,
             'region': lambda x, y: math.hypot(x, y - 7) < 12.5 or (y > 40 and math.hypot(x / 65.0, y / 53.0) > 0.88)},
        ],
        'collide_fn': cult_collision,
    },
    # Spalone Pustkowia, Obóz Popielnych Orków (lvl 48-56 ground): the ash orcs' war camp (v02); the palisade (an
    # ellipse 108 x 96) with the gate at -Y between its towers, four watchtowers on it, yurts and huts round the
    # campfire, the warchief's great tent, the training arena (its ring of stakes open to the camp), the drums and the
    # forge. The way from the gate to the fire and the ring along the palisade are free for the patrols.
    'world_orc_camp_01': {
        'art': 'oboz-orkow/v03.glb', 'source': 'swiat.oboz-orkow v03', 'prefix': 'orki',
        'mats': {'kamien': 'Slate', 'skora': 'Fabric', 'woda': 'Glass', 'oczodol': 'SmoothPlastic'},
        'transparent': {'orki_woda': 0.3},
        'shadowless': ['orki_ogien', 'orki_zar', 'orki_goraco', 'orki_flaga', 'orki_flaga_r', 'orki_lina'],
        'lights': [
            fire((0, -12, 3.2), 30, 1.8, '#FF8A3A'),  # the campfire
            fire((29, -18.6, 3.6), 26, 1.6, '#FF8A3A'), fire((29, -21.2, 2.6), 14, 1.0, '#FF8A3A'),  # the forge
        ] + [lamp(p, 22, 1.3, '#FF8A3A') for p in [
            (-8.9, -45.6, 16.1), (8.9, -45.6, 16.1), (-4.4, -41.6, 4.3), (4.4, -41.6, 4.3), (-10.8, -51.8, 4.9),
            (10.8, -51.8, 4.9), (-5.6, -26.6, 4.3), (5.6, -26.6, 4.3), (-6.6, 4.1, 4.3), (6.6, 4.1, 4.3),
            (-12.2, -7.5, 3.7), (-12.2, 3.5, 3.7), (-27.2, -25.4, 6.5), (-43.6, -27.1, 14.5), (43.6, -27.1, 14.5),
            (-43.6, 27.1, 14.5), (43.6, 27.1, 14.5)]],
        'fx': [{'kind': 'fire', 'p': (0, -12, 1.0)}, {'kind': 'fire', 'p': (29, -21.2, 1.5)},
               {'kind': 'smoke', 'p': (0, 25.5, 14.3), 'color': '#8E868C'},
               {'kind': 'smoke', 'p': (29, -18.5, 12.6), 'color': '#8E868C'}],
        'stakes': [{'names': ['oboz_palisada_pal'], 'maxw': 2.8, 'minh': 4.0, 'gap': 3.6, 'seg': 7, 'half': 1.0,
                    'top': 9, 'region': ellipse_band(0, 0, 54, 48, 5.0)}],
        'collide': [
            box((5.4, 10.4), (-49.1, -44.1), (0, 15)),  # the gate's towers (the passage 10.8 between them)
            box((-10.4, -5.4), (-49.1, -44.1), (0, 15)),
        ] + orc_towers() + [
            cyl(c, 5.0, (0, 7)) for c in
            [(-41, 13), (-31.5, 30), (-17.5, 39), (18.5, 39), (31, 30), (43, 9), (-43, -6.5), (-19.5, -32.5)]
        ] + [
            cyl(c, 3.8, (0, 6)) for c in [(42.5, -9.5), (-24.5, 17.5), (23, 15)]  # the huts
        ] + [
            cyl((0, 25.5), 11.5, (0, 14)),  # the warchief's tent
            box((-36, -25), (-26.5, -17.5), (0, 3.5)),  # the drums' dais (its steps from +x)
            box((26.2, 31.8), (-23.1, -18.9), (0, 2.4)),  # the forge's hearth
        ] + ring_boxes((-23, -2), 10, 14, (0, 3), 0.6, lambda a: a < 25 or a > 335),  # the arena's stakes
    },
}


# ------------------------------------------------------------------------------------------------ R09 hunting grounds
# R09 (2026-12-18, owner-accepted 100/100): the haunted ruins (Duskwood), the dead oasis (Ashen), the harpies' rocks
# (Frostpeak) and the fisher's haven (the Meadows). Built as the camps (one mesh per material under the one-mesh
# budget); their collision from the art: the ruins' walls from the art's own wall runs (build.py `wall`: each run's
# segments merged into boxes, doors and breaches open), the harpies' rock as columns over a grid of rays down the rock
# (the plateau, the spires, the shelves) with the ramp as wedges along its path, the oasis's palms as trunks, the
# rest fitted round the art's pieces or by hand from WPISY.
R09_MAT = {
    # the ruins
    'belki2': 'Wood', 'bluszcz': 'Grass', 'bluszcz2': 'Grass', 'duch': 'Neon', 'duch2': 'Neon', 'k_ziel': 'Slate',
    'listowie': 'Grass', 'listowie2': 'Grass', 'mgla': 'SmoothPlastic', 'ognik': 'Neon', 'plyty': 'Slate',
    # the oasis
    'bloto3': 'Mud', 'bloto_m': 'Mud', 'cegla': 'Brick', 'cegla2': 'Brick', 'czern': 'SmoothPlastic',
    'daktyl': 'SmoothPlastic', 'dzban': 'SmoothPlastic', 'dzban2': 'SmoothPlastic', 'dzban_c': 'SmoothPlastic',
    'kafel': 'Slate', 'kafel2': 'Slate', 'kopiec': 'Sand', 'lisc_s': 'Grass', 'lisc_s2': 'Grass', 'p_rdza': 'Fabric',
    'pancerz': 'SmoothPlastic', 'piaskowiec': 'Sandstone', 'piaskowiec2': 'Sandstone', 'pien': 'Wood', 'pien2': 'Wood',
    'popiol3': 'Slate', 'wegiel2': 'Wood',
    # the harpies' rocks
    'galaz': 'Wood', 'galaz2': 'Wood', 'galaz3': 'Wood', 'jajo_c': 'SmoothPlastic', 'klejnot': 'Neon',
    'klejnot2': 'Neon', 'pioro3': 'Fabric', 'skala3': 'Slate', 'skala_c': 'Rock', 'slomka': 'Fabric',
    'szmata_b': 'Fabric', 'szmata_n': 'Fabric', 'szmata_r': 'Fabric',
    # the fisher's haven
    'dach_l': 'RoofShingles', 'dachowka': 'RoofShingles', 'dachowka_l': 'RoofShingles', 'kadlub': 'WoodPlanks',
    'kadlub2': 'WoodPlanks', 'kapusta': 'Grass', 'korek': 'Wood', 'kwiat2': 'SmoothPlastic', 'mokry': 'WoodPlanks',
    'okiennice': 'WoodPlanks', 'okiennice2': 'WoodPlanks', 'pas': 'Fabric', 'siec': 'Fabric', 'stare2': 'WoodPlanks',
    'strzecha_l': 'Grass', 'trzcina2': 'Grass',
}


def art_namespace(rel, extra=()):
    """The art's build.py (`rel` under --art) run without its last line (`main()`: the scene, the export and the
    renders): its functions and layout constants, nothing built yet. R13: `extra` arguments for the art (the quarry's
    `--ver v02`)."""
    path = os.path.join(ART, rel)
    src = open(path).read().rstrip()
    assert src.endswith('main()'), path
    ns = {'__name__': 'r09_art', '__file__': path}
    saved = sys.argv
    sys.argv = [path, '--no-render'] + list(extra)
    src = src[:-len('main()')].rstrip()
    guard = "if __name__ == '__main__':"
    exec(compile(src[:-len(guard)] if src.endswith(guard) else src, path, 'exec'), ns)
    sys.argv = saved
    return ns


def ruins_walls(spec):
    """The ruins' wall runs as the art builds them (nawiedzone-ruiny/build.py run without its export: `wall` keeps each
    run in RUNS and its columns in SEGS, the round tower its ring in TOWER_RING): every run's columns merged into boxes
    of up to `seg` studs whose tops differ by under 1.2 (the lowest top), from the run's foot; a door (an opening from
    the ground) and anything under 1.0 over the ground stay open; the tower's ring, its door and its southern breach
    open, the rest of it to its tops. Returns (boxes, the art's namespace)."""
    ns = art_namespace(spec['art_build'])
    ns['build_model']()
    ground = ns['ground']
    out = []
    for name, (a, b_, t, opens, zfix) in ns['RUNS'].items():
        if name in spec.get('skip_walls', ()):
            continue
        cells = []
        for p0, p1, top, _, _, _ in ns['SEGS'][name]:
            foot = (zfix if zfix is not None else min(ground(*p0), ground(*p1)))
            s0 = math.hypot(p0[0] - a[0], p0[1] - a[1])
            s1 = math.hypot(p1[0] - a[0], p1[1] - a[1])
            if any(o[2] <= 0 and o[0] - 1e-3 <= s0 and s1 <= o[1] + 1e-3 for o in opens):
                cells.append(None)  # a door
                continue
            if top - foot < 1.0:
                cells.append(None)  # a breach
                continue
            cells.append(((p0[0], p0[1]), (p1[0], p1[1]), top, foot))
        i = 0
        while i < len(cells):
            if cells[i] is None:
                i += 1
                continue
            j = i
            while (j + 1 < len(cells) and cells[j + 1] is not None and abs(cells[j + 1][2] - cells[i][2]) < 1.2
                   and math.hypot(cells[j + 1][1][0] - cells[i][0][0], cells[j + 1][1][1] - cells[i][0][1]) <= spec['seg']):
                j += 1
            run = cells[i:j + 1]
            top = min(c[2] for c in run)
            foot = min(c[3] for c in run) - 0.6
            out.append(seg_box(run[0][0], run[-1][1], t / 2, (round(foot, 1), round(top, 1))))
            i = j + 1
    tx, ty, _ = ns['TOWER']
    for p0, p1, top, _, t, _ in ns['TOWER_RING']:
        am = math.atan2((p0[1] + p1[1]) / 2 - ty, (p0[0] + p1[0]) / 2 - tx)
        foot = ns['TF'] - 0.6
        if top - foot < 5.5:
            continue  # the breach and its broken edges: a way in over the rubble
        lo = foot + 6.2 if abs(am) < 0.25 else foot  # the door: only over its lintel
        # the ring's boxes overlap at their ends (half the wall's thickness), closing the corners
        out.append(seg_box((p0[0], p0[1]), (p1[0], p1[1]), t / 2, (round(lo, 1), round(top, 1))))
    return out, ns


def ruins_collision(objs, spec):
    out, ns = ruins_walls(spec)
    ground = ns['ground']
    x0, x1, y0, y1 = ns['CRYPT']
    cf = ns['CF']
    zb = cf - 4.6
    # the fountain's basin: a ring of 8 low walls (its low segment open), the Lady's pedestal and robe in the middle
    fx, fy = ns['FOUNT']
    fz = ground(fx, fy)
    out += ring_boxes((fx, fy), 5.45, 8, (round(fz - 0.4, 1), round(fz + 1.5, 1)), 0.45,
                      lambda a: abs(((a - 22.5 - 5 * 45) + 180) % 360 - 180) < 10)
    out.append(cyl((fx, fy), 1.9, (round(fz - 0.4, 1), round(fz + 11.0, 1))))
    # the arcade's columns (their heights in the art) and the well
    for y, h in zip(ns['ARC_Y'], ns['ARC_H']):
        z = ground(ns['ARC_X'], y)
        out.append(cyl((ns['ARC_X'], y), 0.78, (round(z - 0.4, 1), round(z + h, 1))))
    wx, wy = ns['WELL']
    out.append(cyl((wx, wy), 2.35, (round(ground(wx, wy) - 0.4, 1), round(ground(wx, wy) + 1.8, 1))))
    # the crypt: the stairs down as one wedge from the cut's top edge to the landing, the landing, the side walls,
    # the portal wall (its doorway is a picture), the crypt's head over the ground
    out.append(ramp((x0 + 0.9, x1 - 0.9), (y1 - 1.6, y0), (round(zb, 1), round(cf, 1)), round(zb - 0.6, 1)))
    out.append(box((x0 + 0.9, x1 - 0.9), (y1 - 1.6, y1 - 0.2), (round(zb - 0.6, 1), round(zb, 1))))
    out.append(box((x0, x0 + 0.9), (y0 - 0.3, y1), (round(zb - 0.6, 1), round(cf + 0.6, 1))))
    out.append(box((x1 - 0.9, x1), (y0 - 0.3, y1), (round(zb - 0.6, 1), round(cf + 0.6, 1))))
    out.append(box((x0 - 1.0, x1 + 1.0), (y1 - 0.2, y1 + 5.0), (round(zb - 0.6, 1), round(cf + 6.5, 1))))
    # the hall: the fireplace, the long table with the master's chair, the clock, the thing under a sheet
    hf = round(ns['HF'], 1)
    out += [box((-20.5, -17.7), (22.6, 31.4), (hf - 0.4, hf + 19.0)), box((-17.2, 2.0), (32.2, 35.0), (hf - 0.4, hf + 2.3)),
            box((0.0, 2.0), (37.0, 38.4), (hf - 0.4, hf + 7.0)), cyl((-19.0, 18.4), 1.1, (hf - 0.4, hf + 4.8))]
    # the kitchen: the hearth with its stack, the work table, the barrel
    ox0, _, oy0, oy1 = ns['OUTB']
    cz = round(ground(ox0 + 5, oy1 - 2), 1)
    out += [box((ox0 + 1.8, ox0 + 8.2), (oy1 - 2.9, oy1 - 0.6), (cz - 0.6, cz + 9.0)),
            rotated_box(-42.0, 9.0, 2.7, 1.4, (cz - 0.6, cz + 2.2), 6.9), cyl((ox0 + 2.0, oy0 + 1.9), 0.95, (cz - 0.6, cz + 2.2))]
    # the graves' two chest tombs, a fallen column's drums, the trees' trunks
    for x, y, yaw, z in ns['TOMBS']:
        out.append(rotated_box(x, y, 1.9, 3.1, (round(z - 0.4, 1), round(z + 2.4, 1)), round(math.degrees(yaw), 1)))
    out.append(rotated_box(24.1, -14.1, 3.3, 0.8, (-0.8, round(ground(24, -14) + 1.5, 1)), 12.0))
    for x, y, r, h in ((21.2, 25.5, 1.3, 14), (50, 0, 0.8, 10), (-51.5, 46.5, 0.95, 10), (-49, -12.5, 1.15, 11)):
        z = ground(x, y)
        out.append(cyl((x, y), r, (round(z - 0.4, 1), round(z + h, 1))))
    # the lantern posts; the stone servants, the mirror, the columns round the dancing floor
    out += [cyl((x, y), r, (round(lo - 0.4, 1), round(hi, 1))) for x, y, r, lo, hi in ns['POSTS'] + ns['SOLID']]
    return out


def ray_columns(objs, opts):
    """Columns over a grid of rays straight down the named objects (every `step` studs over their plan): each cell its
    column from 0 to the first hit, rows of cells along x with tops within `tol` merged into one box (their lowest
    top); cells under `zmin` and inside the `keep_out` test (the ramp's path) left out. `bank` (x, y -> a height or
    None): only the cells it names, up to that height; `under`: the columns start at the mesh's underside."""
    from mathutils.bvhtree import BVHTree
    trees = []
    lo = [1e9, 1e9]
    hi = [-1e9, -1e9]
    for ob in objs:
        if not any(ob.name.startswith(n) for n in opts['names']):
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
        for v in bm.verts:
            lo[0], lo[1] = min(lo[0], v.co.x), min(lo[1], v.co.y)
            hi[0], hi[1] = max(hi[0], v.co.x), max(hi[1], v.co.y)
        trees.append(BVHTree.FromBMesh(bm))
        bm.free()
    step = opts['step']
    out = []
    bank = opts.get('bank')
    y = math.floor(lo[1] / step) * step
    while y < hi[1]:
        row = []
        x = math.floor(lo[0] / step) * step
        while x < hi[0]:
            cx, cy = x + step / 2, y + step / 2
            top = None
            for t in trees:
                hit = t.ray_cast(Vector((cx, cy, 200.0)), Vector((0, 0, -1)))
                if hit[0] is not None and (top is None or hit[0].z > top):
                    top = hit[0].z
            keep = opts.get('keep_out')
            if bank and top is not None:
                level = bank(cx, cy)
                top = None if level is None else min(top, level)
            if top is None or top < opts.get('zmin', 0.8) or (keep and keep(cx, cy)):
                row.append(None)
            else:
                row.append((x, top))
            x += step
        i = 0
        while i < len(row):
            if row[i] is None:
                i += 1
                continue
            j = i
            while j + 1 < len(row) and row[j + 1] is not None and abs(row[j + 1][1] - row[i][1]) < opts.get('tol', 1.0):
                j += 1
            top = min(c[1] for c in row[i:j + 1])
            bottom = 0
            if opts.get('under'):  # an arch over open ground: from its underside
                for k in range(i, j + 1):
                    hits = [t.ray_cast(Vector((row[k][0] + step / 2, y + step / 2, -50.0)), Vector((0, 0, 1)))[0]
                            for t in trees]
                    low = min(h.z for h in hits if h is not None)
                    bottom = low if k == i else min(bottom, low)
                bottom = round(bottom, 1) if bottom > 6 else 0
            out.append(box((row[i][0], row[j][0] + step), (y, y + step), (bottom, round(top, 1))))
            i = j + 1
        y += step
    return out


def path_ramps(points, half, landing):
    """Wedges along a climbing path (Blender (x, y, z) points), `half` wide either side, each from the ground up; a
    round landing at every inner point."""
    out = []
    for a, b in zip(points, points[1:]):
        lo, hi = (a, b) if a[2] <= b[2] else (b, a)
        length = math.hypot(hi[0] - lo[0], hi[1] - lo[1])
        yaw = math.degrees(math.atan2(hi[1] - lo[1], hi[0] - lo[0])) - 90
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        out.append(ramp((cx - half, cx + half), (cy - length / 2, cy + length / 2), (round(lo[2], 1), round(hi[2], 1)),
                        0, round(yaw, 1)))
    for p in points[1:-1]:
        out.append(cyl((p[0], p[1]), landing, (0, round(p[2], 1))))
    return out


def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def ramp_bank(path, margin):
    """The rock either side of a climbing path up to a little under it: the grid's columns stand clear of the path by
    whole cells, and between them and the wedges a player fell through the visible rock into a pit (2026-12-23)."""
    def level(x, y):
        best = None
        for a, b in zip(path, path[1:]):
            d = seg_dist(x, y, a, b)
            if d < margin and (best is None or d < best[0]):
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
                best = (d, a[2] + (b[2] - a[2]) * t - 0.4)
        return best and best[1]
    return level


def way_cells(path, half, step):
    """The climbing path as columns of pit_fill's grid (it reads boxes only): the way a body stands on beside the rock"""
    level = ramp_bank(path, half)
    xs, ys = [p[0] for p in path], [p[1] for p in path]
    out = []
    for i in range(math.floor((min(xs) - half) / step), math.ceil((max(xs) + half) / step)):
        for j in range(math.floor((min(ys) - half) / step), math.ceil((max(ys) + half) / step)):
            z = level((i + 0.5) * step, (j + 0.5) * step)
            if z is not None and z > 0:
                out.append(box((i * step, (i + 1) * step), (j * step, (j + 1) * step), (0, z + 0.4)))
    return out


def mesa_top(cx, cy, a, b, z, step=3.0):
    """The level top of a plateau (its outline a superellipse of the power 4) as rows of the grid's cells: ray_columns
    gives a row its lowest cell, and at the rim that sank the feet of everybody on the row by a stud"""
    out = []
    for j in range(math.ceil((cy - b) / step), math.floor((cy + b) / step)):
        far = max(abs(j * step - cy), abs((j + 1) * step - cy)) / b
        if far < 1:
            half = a * (1 - far ** 4) ** 0.25
            x0, x1 = math.ceil((cx - half) / step) * step, math.floor((cx + half) / step) * step
            if x1 > x0:
                out.append(box((x0, x1), (j * step, (j + 1) * step), (0, z)))
    return out


HARPY_RAMP = [(-38, -18, 0), (-16, -15, 3.2), (6, -13, 6.4), (22, -10, 9.2), (29.5, -1, 11.6), (29.5, 9, 13.8),
              (21, 14, 14.6)]


def near_ramp(x, y, margin=4.2):
    return any(seg_dist(x, y, a, b) < margin for a, b in zip(HARPY_RAMP, HARPY_RAMP[1:]))


def harpy_collision(objs, spec):
    rock = ['harpie_plaskowyz', 'harpie_iglica_', 'harpie_polka_', 'harpie_wodospad']
    out = ray_columns(objs, {'names': rock, 'step': 3.0, 'tol': 1.2, 'zmin': 1.2, 'keep_out': near_ramp})
    # the arch from its underside: its columns stood on the ground, an unseen wall under it
    out += ray_columns(objs, {'names': ['harpie_luk'], 'step': 3.0, 'tol': 1.2, 'zmin': 1.2, 'under': True})
    out += path_ramps(HARPY_RAMP, 3.2, 3.4)
    out += ray_columns(objs, {'names': rock + ['harpie_rampa'], 'step': 3.0, 'tol': 0.5, 'zmin': 1.2,
                              'bank': ramp_bank(HARPY_RAMP, 9.0)})
    out += mesa_top(0, 14, 21.6, 16.6, 14.5)
    out += pit_fill(out + way_cells(HARPY_RAMP, 3.5, 3.0), 3.0, 4.4)  # (as the wyvern crags': no hollow without a way out)
    return out


def mudwall_boxes(a, b, h, gaps):
    """The oasis's mud-brick wall from a to b as the art lays it (bricks of about 2.2 along it, the `gaps` left out):
    its runs as boxes 0.65 either side, up to 0.7 of its height (the art's courses are ragged)."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    n = int(length / 2.2)
    out = []
    i = 0
    while i < n:
        if i in gaps:
            i += 1
            continue
        j = i
        while j + 1 < n and j + 1 not in gaps:
            j += 1
        p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
        q = (a[0] + (b[0] - a[0]) * (j + 1) / n, a[1] + (b[1] - a[1]) * (j + 1) / n)
        c = seg_box(p, q, 0.65, (0, round(h * 0.7, 1)))
        half = math.hypot(q[0] - p[0], q[1] - p[1]) / 2
        c['x'] = (round((p[0] + q[0]) / 2 - half, 2), round((p[0] + q[0]) / 2 + half, 2))  # no overhang at the gaps
        out.append(c)
        i = j + 1
    return out


def oasis_collision(objs, spec):
    """v02: the art lists itself what is solid (martwa-oaza/build_v02.py SOLIDS: the colossus on its plinth with the jar, the
    first dish, the dens' banks and mouths, the twin's head and hand, the beast, the palms, the gate's stelae, the
    carts, the well, the stones); the caravan rest's mud-brick walls (the gaps are its ways in) as before."""
    out = art_scene_solids(spec['art_build'])
    out += mudwall_boxes((62.0, -46.0), (62.0, -6.0), 4.0, (6, 7))
    out += mudwall_boxes((26.0, -48.0), (62.0, -48.0), 3.6, (3, 4, 5, 11))
    out += mudwall_boxes((26.0, -48.0), (24.0, -38.0), 2.6, ())
    out += mudwall_boxes((62.0, -6.0), (55.0, -2.0), 3.0, ())
    return out


# Port Mgieł (swiat.port-mgiel v02): the art's keys past MAT / CAMP_MAT / R09_MAT.
PORT_MATS = {'bruk': 'Cobblestone', 'bruk2': 'Cobblestone', 'lupek': 'Slate', 'lupek_l': 'Slate',
             'dno': 'WoodPlanks', 'poklad': 'WoodPlanks', 'skala': 'Slate', 'skala2': 'Slate', 'latarnia': 'Neon',
             'fiolet': 'Fabric', 'glina': 'SmoothPlastic', 'glina2': 'SmoothPlastic', 'koral': 'SmoothPlastic',
             'perla': 'SmoothPlastic', 'zielen': 'Fabric', 'ochra': 'Fabric', 'morze': 'SmoothPlastic',
             'piasek': 'SmoothPlastic', 'lod': 'Ice', 'mech': 'Grass', 'zloto': 'Metal', 'szczelina': 'Wood',
             'smola': 'SmoothPlastic'}

PORT_DECK = (1.8, 3)  # the decks' collision: 1.2 thick, its top on the decks' level 3 (WPISY)


def harbor_collision(objs):
    """The decks (WPISY "Kolizje": the promenade, the platforms of the buildings on piles, the piers A-D with their
    heads, the fish market's and the cargo platforms) as boxes topped at 3, the buildings and the ships fitted round
    their pieces (a ship to its deck). The captain's voyage board and the angler's stall stay free (the figures stand
    at the quay street, Data/Areas/coast npcSpots)."""
    decks = [
        ((-106, -62.5), (-40, -33)), ((-46, 85), (-40, -33)),
        ((-46, -35.5), (-33, -21.5)), ((-34.5, -22), (-33, -21)), ((-15.5, -4.5), (-33, -13.5)),
        ((4.5, 23), (-33, -17)), ((23.5, 33), (-33, -21.5)), ((33.5, 46), (-33, -20.5)),
        ((-21, -16), (-33, 15)), ((-3, 3), (-33, 34)), ((-7, 5), (34, 43)), ((-14.5, -3), (-6.5, 8.5)),
        ((-11, -3), (14, 24)), ((-88, -66), (-33, -19)), ((-102, -96.5), (-33, 18)), ((58, 64), (-33, 30)),
        ((55, 67), (30, 37)), ((64.5, 84), (-33, -23)),
    ]
    out = [box(x, y, PORT_DECK) for x, y in decks]
    out += cluster_boxes(objs, {'names': ['port_dom1', 'port_dom2', 'port_magazyn1', 'port_magazyn2', 'port_rybak',
                                          'port_kapitan', 'port_szkutnik', 'port_targ_rybny'],
                                'gap': 0.4, 'min': 3.0, 'z0': 3.0, 'top': 12})
    out += cluster_boxes(objs, {'names': ['port_statek', 'port_slup'], 'gap': 1.0, 'min': 4.0, 'z0': -2.0,
                                'top': 5.5})
    return out


# v03's town: its own tones past the harbour's.
TOWN_MATS = dict(PORT_MATS, **{
    'tynk2': 'Plaster', 'tynk3': 'Plaster', 'tynk4': 'Plaster', 'tynk5': 'Plaster', 'okien2': 'WoodPlanks',
    'okien3': 'WoodPlanks', 'murawa': 'Grass', 'kadlub': 'WoodPlanks', 'kadlub2': 'WoodPlanks', 'pas': 'WoodPlanks'})


def town_collision(objs, spec):
    """The walled town by its layout (port-mgiel/build.py v03): the houses from FRONT and BACK to their eaves, the
    tavern with its wing, the harbourmaster's, the warehouses, the Port Gate's piers (5.5 free either side of the
    road's axis, 12 high) under the galleon's stern, its turret and toll lodge, the town wall, the two terraces 3 over
    the market with their rails and the stairs up them, the market's stalls, the well, the great anchor, the lamps, the
    lighthouse on its cape. The paving is the terrain's (the pads level it to 3)."""
    ns = art_namespace(spec['art_build'], extra=('--ver', 'v03'))
    dz, tz = ns['DZ'], ns['TZ']
    out = []
    for row, z in ((ns['FRONT'], dz), (ns['BACK'], tz)):
        for _, c, rz, w, d, hs, _o in row:
            top = z + sum(hs) + 0.5 * (len(hs) - 1)
            out.append(rotated_box(c[0], c[1], w / 2 + 0.2, d / 2 + 0.2, (z - 0.5, round(top, 1)), round(math.degrees(rz), 1)))
    out += [
        box((-39.2, -22.8), (-64.8, -52.4), (2.5, 20.0)), box((-46.6, -39.0), (-64.4, -55.2), (2.5, 9.2)),  # the tavern
        box((22.3, 33.7), (-62.0, -51.6), (2.5, 17.0)),  # the harbourmaster's
        box((-99.2, -84.8), (-63.7, -51.3), (2.5, 13.0)), box((67.3, 79.7), (-63.2, -51.8), (2.5, 12.0)),  # warehouses
        # the Port Gate
        box((-12.4, -5.5), (-97.4, -87.4), (2.0, 17.1)), box((5.5, 12.4), (-97.4, -87.4), (2.0, 17.1)),
        box((-5.5, 5.5), (-97.0, -87.8), (15.2, 17.1)), box((-9.0, 9.0), (-97.2, -87.2), (17.1, 28.0)),
        cyl((-16.2, -92.0), 5.0, (2.0, 25.0)), box((12.8, 21.4), (-96.2, -87.4), (2.5, 16.0)),
        box((-27.6, -19.8), (-100.9, -97.3), (2.5, 4.9)),  # the boat under the wall
        # the great anchor on its plinth
        cyl((0.0, -77.0), 4.7, (2.5, 3.6)), cyl((0.0, -77.0), 3.9, (2.5, 4.2)), cyl((0.0, -77.0), 3.2, (2.5, 6.2)),
        cyl((0.0, -77.0), 1.2, (6.2, 14.0)),
        cyl((12.2, -74.8), 2.1, (2.5, 6.0)),  # the well
        rotated_box(16.9, -70.4, 1.7, 2.1, (2.5, 5.4), -20.0),  # the hand cart
    ]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        out.append(cyl((round(6.0 * math.cos(a), 2), round(-77.0 + 6.0 * math.sin(a), 2)), 0.7, (2.5, 5.0)))
    # the terraces: solid to their lawns, filled out to the wall's bend
    out += [box((-92.0, -21.0), (-96.0, -72.0), (2.0, tz)), box((-101.5, -92.0), (-86.0, -72.0), (2.0, tz)),
            box((-97.0, -92.0), (-90.4, -86.0), (2.0, tz)), box((21.0, 80.0), (-95.4, -72.0), (2.0, tz)),
            box((80.0, 86.5), (-84.0, -72.0), (2.0, tz)), box((80.0, 83.4), (-88.9, -84.0), (2.0, tz))]
    for pts in ns['WALL'].values():
        for a, b_ in zip(pts, pts[1:]):
            out.append(seg_box(a, b_, 0.95, (1.5, round(tz + 2.7, 1))))
        out.append(cyl(pts[-1], 3.0, (1.5, 11.6)))
    for (x, y), (dx, dy), w in ns['STAIRS']:  # four steps of 0.6 out of the terrace's edge, their cheeks
        out.append(flight((x + dx * 5.4, y + dy * 5.4, dz), (x, y, tz), w))
        for q in (-w / 2 - 0.6, w / 2 + 0.6):
            cx, cy = x + dx * 0.5 - dy * q, y + dy * 0.5 + dx * q
            hx, hy = (0.9, 0.6) if dx else (0.6, 0.9)
            out.append(box((cx - hx, cx + hx), (cy - hy, cy + hy), (2.5, tz + 1.8)))
    for x0, x1 in ((-60.6, -21.0), (-102.0, -67.4), (21.0, 60.6), (67.4, 87.0)):  # the rails along the lane
        out.append(box((x0, x1), (-72.25, -71.75), (tz, tz + 3.0)))
    for x, y, z in ((-63.5, -49.6, dz), (-17.0, -49.6, dz), (17.0, -49.6, dz), (50.5, -49.6, dz), (-18.6, -87.0, dz),
                    (-80.6, -79.4, tz), (-48.6, -79.4, tz), (50.0, -79.4, tz), (82.0, -79.4, tz)):
        out.append(cyl((x, y), 0.5, (z - 0.5, z + 7.4)))
    # barrels and crates
    for x, y, z, r_, h in ((-17.4, -53.1, dz, 1.6, 1.8), (18.6, -74.6, dz, 1.6, 1.8), (18.0, -54.2, dz, 1.7, 2.6),
                           (-46.4, -64.9, dz, 1.0, 1.8), (-18.4, -75.0, dz, 1.2, 2.0), (-31.3, -99.1, dz, 1.7, 1.8),
                           (-83.4, -92.0, tz, 1.0, 1.8), (35.0, -91.0, tz, 1.0, 1.8), (66.4, -91.4, tz, 1.2, 2.0),
                           (-65.0, -93.0, tz, 1.1, 1.8)):
        out.append(cyl((x, y), r_, (z - 0.5, z + h)))
    # the tavern's tables on the street, the stalls (the well, the anchor above)
    out += cluster_boxes(objs, {'names': ['port_karczma'], 'gap': 0.4, 'min': 2.0, 'z0': 3.0, 'top': 6,
                                'region': lambda x, y: y > -50.8})
    out += cluster_boxes(objs, {'names': ['port_targ'], 'gap': 0.4, 'min': 2.0, 'z0': 3.0, 'top': 6,
                                'region': lambda x, y: math.hypot(x - 12.2, y + 74.8) > 3.0})
    out += cluster_boxes(objs, {'names': ['port_latarnia'], 'gap': 1.0, 'min': 4.0, 'top': 20})
    return out


R09 = {
    # Mroczny Bór, Nawiedzone Ruiny (duskwood_ruins, the ghosts' ground): the manor's ruin (v02) with its own ground
    # (the edges dive 3 under it), the gate at -Y, the Lady's fountain, the great hall (its door south, its east wall
    # fallen), the round tower, the arcade, the graves, the kitchen, the crypt's stairs down a cut in the ground
    # (the terrain's hole: Data/WorldModels `holes`).
    'world_haunted_ruins_01': {
        'art': 'nawiedzone-ruiny/v02.glb', 'source': 'swiat.nawiedzone-ruiny v02', 'prefix': 'ruiny',
        'art_build': 'nawiedzone-ruiny/build.py', 'seg': 6.0,
        'drop': ['world_haunted_ruins_01__ref'],
        'relief': {'names': ['ruiny_trawa$', 'ruiny_trawa2$', 'ruiny_mech$', 'ruiny_ziemia', 'ruiny_plyty', 'ruiny_marmur'],
                   'least': -3.0, 'step': 3.0, 'even': 0.8, 'skirt': 2},
        'mats': {'k_dark': 'Slate', 'k_light': 'Slate', 'k_mid': 'Slate', 'znak': 'Neon', 'dachowka': 'Slate',
                 'dachowka2': 'Slate', 'marmur': 'Slate', 'marmur2': 'Slate', 'posag': 'Slate', 'posag2': 'Slate',
                 'cyna': 'Metal', 'obraz': 'Fabric', 'bochen': 'SmoothPlastic', 'glina': 'SmoothPlastic',
                 'mosiadz': 'Metal', 'plachta': 'Fabric', 'plyty2': 'Slate',
                 'wosk': 'SmoothPlastic', 'papier': 'SmoothPlastic',
                 'lustro': 'SmoothPlastic', 'lustro2': 'SmoothPlastic', 'woda': 'Glass'},
        'transparent': {'ruiny_woda': 0.15},
        'shadowless': ['ruiny_duch', 'ruiny_duch2', 'ruiny_znak', 'ruiny_bluszcz', 'ruiny_bluszcz2', 'ruiny_trawa_k',
                       'ruiny_sztandar', 'ruiny_sztandar2', 'ruiny_woda', 'ruiny_cyna'],
        'lights': [
            fire((-17.8, 27, 3.0), 26, 1.4, '#6BFFD9'),  # the hall's cold hearth
            light((0, 25.5, 18.8), 34, 1.6, '#6BFFD9', lamp=False),  # the chandelier behind the great window
            light((-44.2, 37.3, 29.1), 34, 1.6, '#80CCFF', lamp=False),  # the watch fire on the tower
            light((-1, -18.5, 8.9), 22, 1.0, '#6BFFD9', lamp=False),  # the Lady's flame
            light((29.2, -40.1, 5.7), 22, 1.0, '#80CCFF', lamp=False),  # the mirror
            light((-45.0, 14.4, 2.9), 20, 1.2, '#6BFFD9', lamp=False),  # the kitchen's hearth
            light((42.6, 39, -2.1), 14, 1.0, '#80CCFF', lamp=False),  # the crypt's door
        ] + [lamp(p, 16, 1.0, '#6BFFD9') for p in [(-6.6, -57.9, 1.0), (6.6, -57.9, 1.0), (-4.6, -42.6, 3.6), (4.6, -45.4, 3.6),
                                                   (-6.4, 9.6, 4.9), (6.4, 9.6, 4.9), (-20.4, 0.6, 4.6), (31.4, 12.6, 5.0),
                                                   (36.1, 23.5, 2.4)]],
        'fx': [{'kind': 'fire', 'p': (-19.4, 27, 1.4), 'color': '#6BFFD9'},
               {'kind': 'fire', 'p': (-44.2, 37.9, 27.4), 'color': '#80CCFF'}],
        'collide_fn': ruins_collision,
    },
    # Spalone Pustkowia, Martwa Oaza (the wasteland hyenas' seat): the dried pond's basin (2.4 under the ground: the terrain's
    # hole), the colossus of the Water Mother with her dry jar over it (NW), the pack's dens, the fallen twin's head and hand
    # with the pack's trodden floor (N, the Elite's place), the caravan rest (SE), the gate stelae (S). Its dunes are the placement's pads.
    'world_dead_oasis_01': {
        'art': 'martwa-oaza/v02.glb', 'source': 'swiat.martwa-oaza v02', 'prefix': 'oaza',
        'art_build': 'martwa-oaza/build_v02.py',
        'drop': ['world_dead_oasis_01__ref'],
        'mats': {'kamien': 'Slate', 'kamien2': 'Slate', 'pias': 'Sandstone', 'pias2': 'Sandstone', 'pias_j': 'Sandstone', 'pias_c': 'Sandstone',
                 'rysa': 'Slate', 'wapien': 'Limestone', 'wapien2': 'Limestone', 'wapien_c': 'Limestone', 'kopiec2': 'Ground', 'kopiec': 'Ground',
                 'udep0': 'Ground', 'udep': 'Ground', 'udep2': 'Ground', 'lisc_s3': 'Grass', 'futro': 'Fabric', 'mrok': 'SmoothPlastic', 'oko': 'Neon'},
        'transparent': {'oaza_woda': 0.2},
        'shadowless': ['oaza_zar', 'oaza_szczelina', 'oaza_woda', 'oaza_oko', 'oaza_mrok'],
        'lights': [fire((-40.0, 3.0, 3.4), 10, 0.8, '#FF6A26'), fire((40, -24, 1.5), 10, 0.8, '#FF6A26')],
        'collide_fn': oasis_collision,
    },
    # Lodowe Szczyty, Skały Harpii (frostpeak_harpyrocks): the plaza at the foot (A, open), the ramp (B) up the
    # plateau's flank, the plateau (C) with the mother's nest, the spires with the harpies' nests round it.
    'world_harpy_rocks_01': {
        'art': 'skaly-harpii/v02.glb', 'source': 'swiat.skaly-harpii v02', 'prefix': 'harpie',
        'drop': ['world_harpy_rocks_01__ref'],
        'mats': {'sciezka': 'Snow', 'skala': 'Slate', 'okno': 'Neon', 'lod2': 'Glass', 'rysa': 'Slate', 'slomka2': 'Grass',
                 'jajo_w': 'SmoothPlastic'},
        'shadowless': ['harpie_rysa', 'harpie_slomka2', 'harpie_lod_blask', 'harpie_klejnot', 'harpie_klejnot2', 'harpie_okno', 'harpie_pioro',
                       'harpie_pioro2', 'harpie_pioro3', 'harpie_szmata_b', 'harpie_szmata_n', 'harpie_szmata_r'],
        'lights': [lamp((-42.0, -22.0, 5.6), 14, 1.2, '#FFA050')] + [
            light(p, 11, 0.6, '#73D9FF', lamp=False) for p in
            [(-21, 9.5, 16), (18.5, 25.5, 15.7), (-39, -4, 2), (-38.5, 8.6, 1.6), (44, 10, 1.7)]],
        'clusters': [
            {'names': ['harpie_rekwizyty'], 'gap': 0.3, 'min': 1.8, 'minh': 1.8, 'top': 8},
        ],
        'collide_fn': harpy_collision,
    },
    # Szepczące Łąki, Przystań Rybaka (the fisher's place on Toad Pond): the fisher's cottage with its porch, the
    # smokehouse, three cottages, the jetty with its T-head and the four fishing places, the boat shed on piles, the
    # wagon stop's shelter. The origin is the water's level on the jetty's axis at the shore; the land 3 over it.
    'world_fisher_haven_01': {
        'art': 'przystan-rybaka/v02.glb', 'source': 'swiat.przystan-rybaka v02', 'prefix': 'przystan',
        'drop': ['world_fisher_haven_01__ref'],
        'mats': {'kamien': 'Slate', 'kamien2': 'Slate', 'strzecha': 'Grass', 'strzecha2': 'Grass', 'strzecha3': 'Grass',
                 'lisc': 'Grass', 'lisc2': 'Grass', 'ryba': 'SmoothPlastic', 'ryba2': 'SmoothPlastic',
                 'ryba3': 'SmoothPlastic', 'smola': 'WoodPlanks', 'smola2': 'WoodPlanks', 'smola3': 'WoodPlanks',
                 'podniebie': 'WoodPlanks', 'pas_c': 'WoodPlanks', 'deski_t': 'WoodPlanks', 'dachowka2': 'RoofShingles',
                 'dach2': 'RoofShingles', 'zagiel': 'Fabric', 'ziemia2': 'Ground', 'trzcina3': 'Grass',
                 'strzecha_l': 'Fabric'},      # withies of the bank's fence, as wiklina
        'transparent': {'przystan_woda': 0.3},
        'shadowless': ['przystan_ogien', 'przystan_okno', 'przystan_zar', 'przystan_siec', 'przystan_lina',
                       'przystan_woda', 'przystan_ziemia', 'przystan_ziemia2'],
        'lights': [lamp((-4.6, -26.0, 23.0), 34, 1.8)] + [
            lamp(p, 18) for p in [(2.0, -6.4, 10.9), (-2.0, 9.6, 10.9), (2.0, 26.0, 10.9), (30.6, -42.0, 10.6),
                                  (18.4, -46.0, 10.9), (10.4, -28.4, 10.9), (-17.2, -43.4, 10.9), (-29.5, -12.6, 10.6)]] + [
            lamp(p, 14) for p in [(-11.4, -32.8, 8.2), (-16.5, -17.2, 8.2), (-13.2, 34.2, 8.1), (-0.7, 34.2, 8.1),
                                  (9.3, 34.2, 8.1), (7.6, 19.0, 8.1), (-45.5, -32.9, 7.9), (-23.5, -53.0, 7.9),
                                  (40.7, -26.5, 7.9), (34.5, -13.1, 8.1), (35.9, 11.1, 8.5), (25.3, -9.2, 5.4)]] + [
            lamp((34.9, 1.2, 7.4), 20, 1.6),      # the lamp on the boat shed's shelf
            fire((-30.3, -23.4, 3.9), 10, 0.9, '#FF7A30')],
        'fx': [{'kind': 'smoke', 'p': (-33.0, -20.5, 13.8), 'color': '#8C8C8C'},
               {'kind': 'smoke', 'p': (-18.6, -22.5, 24.6), 'color': '#8C8C8C'}],
        'collide': [
            # the jetty (its decks' tops at 3): the stem, the T-head, the side jetty, the boats' landing, the quay
            box((-2.6, 2.6), (-8, 28), (1.8, 3)), box((-15, 15), (28, 35), (1.8, 3)),
            box((2.6, 8.6), (13, 18.5), (1.8, 3)), box((-7, -2.6), (4, 8), (1.8, 3)),
            box((-25.1, -2.6), (-9.9, -4.8), (1.6, 3)),
            # its three ladders out of the water
            ladder_truss((-7.0, 6.0, 0.0), -1.02, 0.0, -2.0, 3.0), ladder_truss((8.6, 15.7, 0.0), 1.02, 0.0, -2.0, 3.0),
            ladder_truss((-15.0, 31.5, 0.0), -1.02, 0.0, -2.0, 3.0),
            # the boat shed: its side walls, the back wall with its closed doors, the walkways inside
            box((23.8, 24.3), (-12, 10), (-0.6, 10.5)), box((35.8, 36.3), (-12, 10), (-0.6, 10.5)),
            box((23.8, 36.3), (-12.6, -11.8), (0.8, 10.5)),
            box((24, 26.6), (-11.8, 10), (1.8, 3)), box((33.4, 36), (-11.8, 10), (1.8, 3)),
            box((26.6, 33.4), (-11.8, -9.6), (1.8, 3)),
            # the ship house (its porches free, the posts under the bow and the stern), its lamp tower
            box((-21.2, -6.8), (-32.2, -18.0), (2.5, 19)),
            box((-6.9, -2.3), (-28.3, -23.7), (2.5, 22.5)),
            cyl((-18.4, -37.6), 0.4, (2.5, 11)), cyl((-9.6, -37.6), 0.4, (2.5, 11)),
            cyl((-20.2, -13.9), 0.4, (2.5, 11)), cyl((-7.8, -13.9), 0.4, (2.5, 11)),
            # the smokehouse, the three cottages
            rotated_box(-33, -20.5, 3.25, 3.0, (2.5, 10), 43.0),
            rotated_box(-47, -38, 6, 4.5, (2.5, 10), 165.7),
            rotated_box(-27.5, -50, 5.5, 4.25, (2.5, 10), 54.4),
            rotated_box(46, -26, 6, 4.5, (2.5, 10), -81.4),
            # the wagon stop's shelter, open to its bay: the floor, the back wall, the benches, the front posts
            frame_box(HAVEN_STOP, (-5.4, 5.4), (-2.7, 2.7), (2.5, 3.35)),
            frame_box(HAVEN_STOP, (-5.35, 5.35), (1.9, 2.65), (3, 9.8)),
            frame_box(HAVEN_STOP, (-4.4, 4.1), (0.75, 1.9), (3, 4.95)),
            *[frame_box(HAVEN_STOP, (x - 0.35, x + 0.35), (-2.65, -1.95), (3, 9.8)) for x in (-5, 0, 5)],
            # the trough and its rail, the handcart, the notice board, the signpost, the lantern posts
            rotated_box(17.9, -54.6, 3.3, 0.35, (2.5, 6.2), 54.4), frame_box((17.9, -54.6, 0.95), (-2.75, 2.75), (-1.85, -0.35), (2.5, 4.4)),
            rotated_box(9.2, -40, 1.95, 2.3, (2.5, 5.9), 57.3),
            rotated_box(10.4, -21, 2.9, 0.4, (2.5, 10.4), 28.6),
            cyl((20.6, -36.4), 0.45, (2.5, 11.6)),
            *[cyl(p, 0.4, (2.5, 10)) for p in ((30.6, -42), (18.4, -46), (10.4, -28.4), (-17.2, -43.4), (-29.5, -12.6))],
            # the slipway beside the shed and the boat on it, the boat keel up on its trestles, the sailing boat
            ramp((18.6, 22.8), (6.0, -9.5), (-0.65, 3.07), -1.5),
            box((19.35, 22.05), (-9.2, -2.2), (0.6, 4.2)),
            rotated_box(14.6, -14.6, 1.6, 3.4, (2.5, 6.5), 25.8),
            box((-8.3, -3.9), (11.1, 23.3), (-0.8, 1.25)),
            # the bank by the road: the wattle fence, the boat keel up in its gap
            *[fence_box(a, b) for a, b in HAVEN_FENCE],
            rotated_box(4.5, -64.9, 3.5, 1.4, (6.0, 9.4), 2.9),
        ],
    },
    # Wybrzeże Mgieł, Port Mgieł (swiat.port-mgiel: the harbour v02, the town v03): two Import 3D files under the
    # 32 000 budget each, both at the same origin (the water's level under pier B's axis, 40 studs out from the quay's
    # face; the land at -y, the sea at +y; decks, quay and land 3 over the water). The harbour: the quay's stone face,
    # the promenade and the four piers with their platforms, the buildings on piles, the ships, boats and cranes.
    'world_fog_harbor_01': {
        'art': 'port-mgiel/v02.glb', 'source': 'swiat.port-mgiel v02', 'prefix': 'port',
        'drop': ['world_fog_harbor_01__ref'],
        'only': ['port_nabrzeze', 'port_pomosty', 'port_szkutnik', 'port_dom1', 'port_dom2', 'port_magazyn1',
                 'port_magazyn2', 'port_rybak', 'port_kapitan', 'port_wedkarz', 'port_targ_rybny', 'port_statek',
                 'port_statek2', 'port_statek3', 'port_statek4', 'port_slup', 'port_slup2', 'port_lodzie',
                 'port_dzwigi'],
        'mats': PORT_MATS,
        'shadowless': ['port_ogien', 'port_okno', 'port_lina', 'port_siec'],
        'lights': [lamp(p, 18) for p in [(66.0, -35.5, 8.0), (-60.0, -35.5, 8.0), (-84.0, -35.5, 8.0),
                                         (65.3, 0.0, 8.4), (-99.0, 14.0, 8.4), (-6.3, 42.3, 7.0), (4.3, 42.3, 7.0),
                                         (4.0, -33.6, 8.0)]] + [lamp((-77.0, -26.0, 8.3), 14)],
        'collide_fn': lambda objs, spec: harbor_collision(objs),
    },
    # ... and the walled town on the land behind the quay street (v03, a file of its own): the Port Gate under a
    # galleon's stern, the paved market round the great anchor with its five stalls and the well, the front row with
    # the tavern and the harbourmaster's, the second row on two terraces, the old lighthouse's cape, the breakwater.
    'world_fog_harbor_town_01': {
        'art': 'port-mgiel/v03.glb', 'source': 'swiat.port-mgiel v03', 'prefix': 'portmiasto',
        'art_build': 'port-mgiel/build.py',
        'drop': ['world_fog_harbor_town_01__ref'],
        'mats': TOWN_MATS,
        'shadowless': ['portmiasto_ogien', 'portmiasto_okno', 'portmiasto_latarnia', 'portmiasto_lina'],
        'lights': [light((95.5, -29.0, 34.6), 60, 2.0, '#FFC773', lamp=False), lamp((74.0, 45.0, 9.6), 30)] + [
            lamp(p, 20) for p in [(0.0, -102.1, 33.3), (-6.3, -98.9, 10.2), (6.3, -98.9, 10.2), (-6.3, -85.9, 10.2),
                                  (6.3, -85.9, 10.2)]] + [
            lamp(p, 18) for p in [(-63.5, -47.8, 9.0), (-17.0, -47.8, 9.0), (17.0, -47.8, 9.0), (50.5, -47.8, 9.0),
                                  (-16.8, -87.0, 9.0), (-2.9, -77.0, 8.8), (2.9, -77.0, 8.8), (-80.6, -77.6, 12.0),
                                  (-48.6, -77.6, 12.0), (50.0, -77.6, 12.0), (82.0, -77.6, 12.0), (-103.0, -70.0, 14.6),
                                  (88.0, -70.0, 14.6)]] + [
            lamp(p, 14) for p in [(-29.4, -51.5, 8.1), (28.4, -50.8, 8.1), (10.0, -69.4, 6.4)]],
        'collide_fn': town_collision,
    },
}



# ------------------------------------------------------------------------------------------------ R10 models
# R10 (2026-12-18 art, owner-accepted 100/100, wired 2026-12-22): the smugglers' wreck and the crab cove (Wybrzeże
# Mgieł's two hunting grounds), the trappers' camp by the Frozen Lake (Frostpeak) and the wyvern crags (Ashen). Built
# as the camps (one mesh per material under the one-mesh budget); collision from the art's build scripts where they
# lay the pieces out (the wreck's two hull halves through their section frames, the cove's cliff lines, the crags'
# rock as ray columns with the ramp's wedges, as the harpies' rocks) and by hand from WPISY.
R10_MAT = {
    # the wreck
    'pakla': 'SmoothPlastic', 'butelka': 'Glass', 'butelka2': 'Glass', 'jaskinia': 'Rock', 'glony': 'Grass',
    'glony2': 'Grass', 'skala_m': 'Slate', 'jezowiec': 'SmoothPlastic', 'rozgwiazda': 'SmoothPlastic',
    'rozgwiazda2': 'SmoothPlastic', 'kaluza': 'SmoothPlastic', 'jedwab': 'Fabric', 'jedwab2': 'Fabric',
    'jedwab3': 'Fabric', 'zagiel': 'Fabric', 'zagiel2': 'Fabric', 'muszla': 'SmoothPlastic', 'przyprawa': 'SmoothPlastic',
    'herbata': 'SmoothPlastic', 'plachta': 'Fabric',
    # the crab cove
    'muszla_c': 'SmoothPlastic', 'muszla2': 'SmoothPlastic', 'muszla3': 'SmoothPlastic', 'dno': 'Sand',
    'pancerz_b': 'SmoothPlastic', 'pancerz_c': 'SmoothPlastic', 'pancerz2': 'SmoothPlastic', 'anemon': 'Neon',
    'anemon2': 'Neon', 'anem_baza': 'SmoothPlastic', 'piasek2': 'Sand', 'piasek_m': 'Sand', 'diuna': 'Sand',
    'kelp': 'Grass', 'kelp2': 'Grass', 'murawa': 'Grass', 'murawa2': 'Grass', 'dryf': 'Wood', 'dryf2': 'Wood',
    'nora': 'SmoothPlastic', 'nora2': 'Sand', 'sadzawka': 'SmoothPlastic',
    # the trappers' camp
    'log': 'Wood', 'log2': 'Wood', 'log3': 'Wood', 'rysa': 'SmoothPlastic', 'sosna': 'Grass', 'sosna2': 'Grass',
    'snieg2': 'Snow', 'futro2': 'Fabric', 'futro3': 'Fabric', 'futro4': 'Fabric',
    # the wyvern crags
    'bazalt3': 'Basalt', 'bazalt_r': 'Basalt', 'zuzel': 'Slate', 'lawa': 'Neon', 'jajo_l': 'SmoothPlastic',
    'jajo_w': 'SmoothPlastic', 'siarka': 'SmoothPlastic', 'plotno_s': 'Fabric', 'tarcza_r': 'SmoothPlastic',
}


def plane_ramp(corners, thick=1.0):
    """A walkable plane through the corner points (Blender (x, y, z), a tilted deck or a stair flight) as a ramp along
    its slope: the plane's own heights along the fall line, its outline the corners' bounding rectangle in that frame
    (a level plane: a box `thick` under its top)."""
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cy = sum(p[1] for p in corners) / n
    cz = sum(p[2] for p in corners) / n
    # least squares z = cz + b (x - cx) + c (y - cy)
    sxx = sum((p[0] - cx) ** 2 for p in corners)
    syy = sum((p[1] - cy) ** 2 for p in corners)
    sxy = sum((p[0] - cx) * (p[1] - cy) for p in corners)
    sxz = sum((p[0] - cx) * (p[2] - cz) for p in corners)
    syz = sum((p[1] - cy) * (p[2] - cz) for p in corners)
    det = sxx * syy - sxy * sxy
    b = (sxz * syy - syz * sxy) / det
    c = (syz * sxx - sxz * sxy) / det
    g = math.hypot(b, c)
    if g < 0.03:
        xs, ys = [p[0] for p in corners], [p[1] for p in corners]
        return box((round(min(xs), 2), round(max(xs), 2)), (round(min(ys), 2), round(max(ys), 2)),
                   (round(cz - thick, 2), round(cz, 2)))
    ux, uy = b / g, c / g  # uphill
    vx, vy = -uy, ux
    us = [(p[0] - cx) * ux + (p[1] - cy) * uy for p in corners]
    vs = [(p[0] - cx) * vx + (p[1] - cy) * vy for p in corners]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    mx = cx + ux * (u0 + u1) / 2 + vx * (v0 + v1) / 2
    my = cy + uy * (u0 + u1) / 2 + vy * (v0 + v1) / 2
    zlo, zhi = cz + g * u0, cz + g * u1
    half, length = (v1 - v0) / 2, u1 - u0
    yaw = math.degrees(math.atan2(uy, ux)) - 90
    return ramp((round(mx - half, 2), round(mx + half, 2)), (round(my - length / 2, 2), round(my + length / 2, 2)),
                (round(zlo, 2), round(zhi, 2)), round(zlo - thick, 2), round(yaw, 1))


def flight(a, b_, w):
    """A stair flight or a gangway from a to b (Blender points, the art's own) `w` wide, as a plane ramp."""
    dx, dy = b_[0] - a[0], b_[1] - a[1]
    ln = math.hypot(dx, dy)
    sx, sy = -dy / ln * w / 2, dx / ln * w / 2
    return plane_ramp([(a[0] + sx, a[1] + sy, a[2]), (a[0] - sx, a[1] - sy, a[2]), (b_[0] + sx, b_[1] + sy, b_[2]),
                       (b_[0] - sx, b_[1] - sy, b_[2])], 0.8)


def game_quad(pts):
    """WPISY's walking surfaces are given in the game's model frame (x, up, z) with z = -Blender y."""
    return [(x, -z, y) for (x, y, z) in pts]


WRECK = {}


def wreck_art():
    if not WRECK:
        WRECK.update(art_namespace('wrak-przemytnikow/build.py', ['--ver', 'v03']))
        WRECK['build_all']()
    return WRECK


def wreck_collision(objs, spec):
    """The wreck (wrak-przemytnikow/build.py v03): the art's own notes, filled while it builds: SOLIDS (hull sides, masts,
    ribs, cargo), WALKS (the tilted decks and hold floors), FLIGHTS (stairs, gangways, the rope bridge), LADDERS (the two
    rope ladders up the sides); by hand the cliff (its landward slope walked up to the lookout), the cave under its roof
    and the lookout."""
    ns = wreck_art()
    spec['lights'] = wreck_lights()
    out = []
    for kind, x, y, hx, hy, yaw, z0, z1 in ns['SOLIDS']:
        out.append(cyl((x, y), round(max(hx, hy), 2), (z0, z1)) if kind == 'cyl' else rotated_box(x, y, hx, hy, (z0, z1), yaw))
    for corners, thick in ns['WALKS']:
        out.append(plane_ramp(corners, thick))
    for a, b_, w in ns['FLIGHTS']:
        out.append(flight(a, b_, w))
    for x, y, yaw, foot, top, _ in ns['LADDERS']:
        out.append(ladder_truss((x, y, math.radians(yaw)), 0.0, 0.0, foot, top))
    # the cliff: the slope from the land (y -46, 5.1) up to the level top (y -4, 24), the cave (y 20 .. 44, roof 15)
    cave = ns['CAVE']
    out.append(ramp((-75.6, -44.8), (-46.0, -4.0), (round(ns['cliff_top'](-46.0), 2), 24.0), -2.0))
    out.append(box((-75.6, -44.8), (-4.0, cave[0]), (-6.0, 24.0)))
    out.append(box((-75.6, -44.8), (cave[1], 52.5), (-9.0, 24.0)))
    out.append(box((-75.6, -67.5), (cave[0], cave[1]), (-9.0, 24.0)))
    out.append(box((-67.5, -44.8), (cave[0], cave[1]), (13.6, 24.0)))
    # the ladder from the landing up the cliff; the lookout on the top: its legs, the deck at 30 with the boarded rails,
    # their gap at the west side's south end: the ladder there
    out.append(ladder_truss((-45.0, 15.0, 0.0), 1.25, 0.0, 9.0, 25.0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(cyl((-55.0 + sx * 2.4, 6.0 + sy * 2.4), 0.35, (23.0, 29.7)))
    out += [box((-58.0, -52.0), (3.0, 9.0), (29.4, 30.0)), box((-58.0, -52.0), (3.0, 3.25), (30.0, 31.5)),
            box((-58.0, -52.0), (8.75, 9.0), (30.0, 31.5)), box((-52.25, -52.0), (3.0, 9.0), (30.0, 31.5)),
            box((-58.0, -57.75), (5.0, 9.0), (30.0, 31.5)), cyl((-50.6, 10.6), 0.45, (23.0, 31.5)),
            ladder_truss((-58.0, 4.0, 0.0), -1.03, 0.0, 24.0, 30.0)]
    return out


def wreck_lights():
    """Every lantern of the art (LIGHTS): the signal far over the sea, the rest by their own ranges."""
    ns = wreck_art()
    return [lamp(tuple(round(c, 1) for c in p), rng, 2.0 if rng > 40 else 1.15) for p, _, rng, _ in ns['LIGHTS']]


CRAB_SEGS = 6.0


def crab_collision(objs, spec):
    """The cove's ring of cliffs along the art's foot lines (zatoka-krabow/build.py CLIFF_L, CLIFF_R: the wall about 8
    deep outward, its collision to 14 over the water: nobody climbs it; behind it the turf's shelf), every boulder of v02
    (its CRAGS: the blocks at the cliffs' feet, the gully's four shoulders, the arch's five with the way under it open),
    the sea stacks, the jetty's deck to its broken span (top 3), the camp's boats, shelter and gear, the shell mounds
    and the molts (the great one 3 over the sand), the driftwood; past the sandbar the wreck's two sides and its keel,
    the giant shells on the rim."""
    ns = art_namespace(spec['art_build'], extra=('--ver', 'v02'))
    gz = ns['gz']
    out = []
    for poly, mouth in ((ns['CLIFF_L'], -1), (ns['CLIFF_R'], 0)):
        poly = list(poly)      # a box reaches its half depth past its ends: at the gully's mouth not past the end boulders
        p, q = poly[mouth], poly[-2 if mouth else 1]
        t = 3.5 / math.hypot(q[0] - p[0], q[1] - p[1])
        poly[mouth] = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        for a, b_ in zip(poly, poly[1:]):
            mx, my = (a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2
            dx, dy = b_[0] - a[0], b_[1] - a[1]
            ln = math.hypot(dx, dy)
            nx, ny = dy / ln, -dx / ln
            if nx * mx + ny * (my + 8) < 0:
                nx, ny = -nx, -ny
            for off, half, top in ((4.0, 4.0, 14.0), (11.0, 3.0, 8.0)):
                # the shelf as far as the area's avoid circle covers it (115 studs, 6 to spare: 74 of the art's own)
                while half >= 1.0 and top < 14.0 and max(math.hypot(p[0] + nx * (off + half), p[1] + ny * (off + half)) + half
                                                         for p in (a, b_)) > 73.0:
                    off, half = off - 0.5, half - 0.5
                if half >= 1.0:
                    out.append(seg_box((a[0] + nx * off, a[1] + ny * off), (b_[0] + nx * off, b_[1] + ny * off), half, (-4.0, top)))
    ns['build_v02']()
    for group, c, s_, turn in ns['CRAGS']:
        if s_[0] < 1.8 and s_[1] < 1.8 or math.hypot(c[0], c[1]) + 0.5 * (s_[0] + s_[1]) > 74.0:
            continue
        if group == 'klify' and s_[0] < 3.3 and c[2] > 6.0 - s_[2] and s_[2] > 4.0:
            continue  # a bastion of the face: the wall's own boxes
        z = (round(max(-4.0, c[2] - 0.9 * s_[2]), 1), round(c[2] + 0.9 * s_[2], 1))
        if z[1] < 0.8:
            continue
        if s_[0] > 1.6 * s_[1]:
            out.append(rotated_box(round(c[0], 2), round(c[1], 2), 0.9 * s_[0], 0.85 * s_[1], z, round(math.degrees(turn), 1)))
        else:
            out.append(cyl((round(c[0], 2), round(c[1], 2)), round(0.44 * (s_[0] + s_[1]), 2), z))
    out += [cyl((-41.0, 33.0), 5.4, (-4.0, 23.0)), cyl((-55.0, 44.0), 4.0, (-4.0, 15.0)), cyl((20.0, 43.0), 3.2, (-4.0, 9.5))]
    c0, s0 = math.cos(0.56), math.sin(0.56)
    hull = lambda x, y: (round(-4.4 + x * c0 - y * s0, 2), round(47.4 + x * s0 + y * c0, 2))
    out.append(seg_box(hull(-18.6, 0.0), hull(17.0, 0.0), 0.8, (-4.0, -0.4)))
    for side in (-1, 1):  # the ribs stand 2.5 apart: a wall of them, open at the stern
        out.append(seg_box(hull(-16.0, 5.2 * side), hull(8.0, 5.4 * side), 0.6, (-4.0, 7.0)))
        out.append(seg_box(hull(8.0, 5.0 * side), hull(16.6, 0.8 * side), 0.6, (-4.0, 8.0)))
    out += [cyl((-30.4, 14.0), 3.0, (-1.0, 3.6)), rotated_box(14.4, 27.2, 3.8, 2.0, (-1.0, 4.2), -28.6),
            rotated_box(12.4, 8.4, 3.2, 0.6, (-1.0, 4.8), -54.4), rotated_box(15.4, 10.6, 1.9, 0.5, (-1.0, 2.6), -22.9)]
    out.append(box((19.8, 24.2), (-17.0, 6.0), (2.0, 3.0)))
    out.append(ladder_truss((19.8, 4.0, 0.0), -1.02, 0.0, -2.0, 3.0))  # the ladder down to the water at its end
    sx, sy = ns['SHELL']
    out.append(cyl((sx, sy), 5.0, (2.0, round(gz(sx, sy) + 3.0, 1))))
    out += cluster_boxes(objs, {'names': ['kraby_oboz'], 'gap': 0.4, 'min': 2.4, 'minh': 1.0, 'top': 9,
                                'region': lambda x, y: y < 0})
    out += cluster_boxes(objs, {'names': ['kraby_muszle'], 'gap': 0.3, 'min': 3.6, 'minh': 1.2, 'top': 7,
                                'region': lambda x, y: math.hypot(x - sx, y - sy) > 7})
    # the big uprooted trunk west of the gully's mouth (build.py TRUNK, r 1.1, its roots fanned round the first end) by
    # its own shapes: the cluster's box round it would close the walk behind it
    (tx0, ty0), (tx1, ty1) = ns['TRUNK']
    trunk = lambda x, y: tx0 - 3.0 < x < tx1 + 3.0 and ty1 - 3.0 < y < ty0 + 3.0
    out += cluster_boxes(objs, {'names': ['kraby_drewno'], 'gap': 0.4, 'min': 3.0, 'minh': 1.0, 'top': 6,
                                'region': lambda x, y: not trunk(x, y)})
    tz = gz((tx0 + tx1) / 2, (ty0 + ty1) / 2)
    out.append(seg_box((tx0, ty0), (tx1, ty1), 1.1, (round(tz - 0.4, 1), round(tz + 2.0, 1))))
    out.append(cyl((round(tx0 - 0.5, 2), ty0), 2.2, (round(tz - 0.4, 1), round(tz + 3.2, 1))))
    return out


def trapper_collision(objs, spec):
    """The trappers' camp v03 by chata-traperow/build.py's own frames: the lodge (hall, great gable on its posts over the
    porch, back gable, wing, chimney, firewood), the two cabins, the cache on its stilts (walked under), the kennels, the
    fur yard, the fish rack, the fire and its benches (jumped on), the arch's feet, the sleds, the board, the wagon stop,
    the lookout with its ladder, the steps onto the ice, the pines' trunks; on the ice the two huts (walked into), the
    hide tent's walls, the screen and the frozen boat; the torn back fence and the broken sledge (stepped over)."""
    def at(c, rz, x, y):
        return round(c[0] + x * math.cos(rz) - y * math.sin(rz), 2), round(c[1] + x * math.sin(rz) + y * math.cos(rz), 2)

    def rb(c, rz, x, y, hx, hy, z):
        px, py = at(c, rz, x, y)
        return rotated_box(px, py, hx, hy, z, round(math.degrees(rz), 1))
    a, b, w = (26.0, -30.0), (44.0, -12.5), (40.0, -42.0)
    out = [
        box((-29.6, 1.6), (-35.6, -20.4), (1.0, 11.3)), box((-29.6, 1.6), (-31.5, -24.5), (11.3, 17.5)),  # the hall, its roof
        box((-20.0, -12.0), (-24.5, -14.5), (11.3, 17.5)),  # the great gable
        box((-22.8, -9.2), (-20.8, -14.3), (1.55, 2.55)),  # its porch's floor
        box((-22.1, -19.3), (-18.6, -17.2), (2.55, 4.05)), box((-12.7, -9.9), (-18.6, -17.2), (2.55, 4.05)),  # benches
        box((-8.1, 0.3), (-20.4, -17.3), (1.0, 5.7)),  # the firewood under the lean-to
        box((-10.0, -3.0), (-38.6, -31.5), (11.3, 15.5)), box((-10.9, -2.1), (-38.8, -35.2), (1.34, 2.34)),  # the back gable
        box((-40.4, -29.0), (-33.6, -21.4), (1.0, 8.3)), box((-40.4, -29.0), (-30.0, -25.0), (8.3, 12.5)),  # the wing
        box((1.5, 4.9), (-30.4, -25.6), (1.0, 24.0)),  # the chimney
        rb(a, 0.45, 0, 0, 7.1, 5.6, (1.0, 9.3)), rb(a, 0.45, 0, 0, 7.1, 2.6, (9.3, 13.5)),  # cabin A
        rb(a, 0.45, 7.95, 0, 0.95, 3.4, (1.0, 4.6)), rb(a, 0.45, 6.0, 6.3, 1.0, 0.8, (1.0, 7.5)),  # its wood, the leaning sled
        rb(b, 1.35, 0, 0, 6.6, 5.3, (1.0, 9.3)), rb(b, 1.35, 0, 0, 6.6, 2.5, (9.3, 13.5)),  # cabin B
        rotated_box(-50.0, -40.0, 3.0, 2.4, (9.0, 14.0), 14.3),  # the food cache over its stilts
        box((12.0, 25.2), (-17.8, -13.6), (1.0, 6.8)),  # the kennels
        rb((-41.5, -13.2), 0.12, 0, 0, 6.2, 1.2, (1.0, 9.5)),  # the fur rack
        rb((-32.3, -11.8), -0.25, 0, -0.8, 3.5, 1.1, (1.0, 9.0)), rb((-50.5, -15.4), 0.5, 0, -0.8, 3.2, 1.1, (1.0, 8.6)),
        rb((-40.9, -9.6), 0.22, 0, 0, 2.4, 0.85, (1.0, 5.3)),  # the bales on their bench
        box((7.4, 17.6), (-6.7, -4.5), (1.0, 8.0)),  # the fish rack
        cyl((1.0, -10.6), 2.5, (1.0, 3.0)),  # the fire's stones
        cyl((-5.0, -14.4), 1.0, (1.0, 3.5)),  # the chopping block
        box((-30.0, -27.6), (-16.7, -14.5), (1.0, 4.0)), cyl((-31.0, -18.4), 1.0, (1.0, 4.6)), cyl((-32.8, -17.0), 1.0, (1.0, 4.6)),
        rb((26.0, -6.6), 0.12, -0.4, 0, 4.4, 1.35, (0.5, 4.8)), rb((-6.5, 9.0), 1.25, -0.4, 0, 4.4, 1.35, (-0.5, 2.8)),  # sleds
        rb((14.0, -34.5), -2.9, 0, 0, 2.8, 0.6, (1.0, 8.8)),  # the notice board
        rb(w, -0.75, 0, 0, 2.8, 0.5, (1.0, 10.0)), rb(w, -0.75, 6.6, 0, 1.8, 0.6, (1.0, 3.8)), rb(w, -0.75, -6.1, 1.0, 2.5, 0.3, (1.0, 4.6)),
        cyl(at(w, -0.75, 3.35, 0), 0.4, (1.0, 6.8)),
        # the lookout (`lookout`, z over the ice: the land at 2): its deck at 14.3 with the rails round it, the ladder's
        # truss at the land side up to the rail (the pyramid roof, 3.4 over the deck, without collision: a body is 5)
        box((-56.2, -49.8), (-12.2, -5.8), (13.5, 14.3)),
        box((-56.2, -49.8), (-12.25, -11.95), (14.3, 15.7)),
        box((-56.2, -49.8), (-6.05, -5.75), (14.3, 15.7)),
        box((-56.25, -55.95), (-12.2, -5.8), (14.3, 15.7)),
        box((-50.05, -49.75), (-12.2, -5.8), (14.3, 15.7)),
        ladder_truss((-53.0, -9.0, 0.0), 0.0, -4.27, 2.0, 15.7),
        ramp((-18.0, -12.0), (1.0, -5.2), (0.3, 2.0), 0.0),  # the steps down onto the ice
        rotated_box(-40.0, 30.0, 1.7, 4.8, (-0.5, 1.3), 31.5),  # the frozen boat
    ]
    for s in (-1, 1):
        out += [cyl((-16.0 + s * 6.0, -15.3), 0.75, (1.0, 11.3)), cyl((-16.0 + s * 2.9, -15.3), 0.6, (1.0, 11.3)),  # posts
                cyl((-6.5 + s * 4.1, -38.1), 0.6, (1.0, 11.3)),
                cyl((-15.0 + s * 4.6, -6.6), 1.0, (1.0, 7.5)), cyl((-15.0 + s * 6.3, -6.3), 0.5, (1.0, 5.4))]  # the arch
        for t in (-1, 1):
            out.append(cyl(at((-50.0, -40.0), 0.25, s * 2.0, t * 1.6), 0.4, (1.0, 9.0)))
            out.append(cyl((-53.0 + s * 2.4, -9.0 + t * 2.4), 0.45, (1.0, 13.5)))  # the lookout's legs
    for x in (-19.8, -23.7, -27.6):
        out.append(cyl((x, -38.5), 0.45, (1.0, 8.4)))  # the back lean-to's posts
    for q in (0.25, 1.95, 3.55, 5.0):
        out.append(rb((1.0 + 6.0 * math.cos(q), -10.6 + 6.0 * math.sin(q)), q - math.pi / 2, 0, 0, 2.8, 0.75, (1.0, 3.8)))
    for (x, y) in ((8.0, -23.5), (-26.5, -9.0), (17.0, -44.0), (31.5, -20.5)):
        out.append(cyl((x, y), 0.45, (1.0, 10.0)))  # the lantern posts
    for (x, y) in ((-9.4, 38.0), (-17.4, 30.0), (-9.0, 20.0), (-18.4, 5.6)):
        out.append(cyl((x, y), 0.6, (0.0, 3.8)))
    for (x, y, s_) in ((-58, -50, 1.6), (-46, -54, 1.9), (-21, -55, 1.8), (-7, -53, 1.45), (24, -55, 1.4), (55, -26, 1.5),
                       (57, -50, 1.7), (-62, -24, 1.7), (54, -39, 1.25), (57, -8, 1.1)):
        out.append(cyl((x, y), round(0.5 + 0.4 * s_, 2), (1.0, 11.0)))  # the pines' trunks (build.py PINES)
    for c, rz, oy in (((-35.0, 10.0), -0.62, 0.0), ((22.0, 14.0), -0.35, -8.2)):  # the ice huts: floor, three walls, cheeks, roof
        out += [rb(c, rz, 0, oy, 3.3, 2.8, (-0.5, 0.62)), rb(c, rz, 0, oy - 2.7, 3.4, 0.2, (0.6, 6.3)),
                rb(c, rz, 0, oy, 3.6, 3.2, (6.2, 8.6)), rb(c, rz, 2.2, oy - 1.7, 0.8, 0.8, (0.6, 2.2))]
        for s in (-1, 1):
            out += [rb(c, rz, s * 3.2, oy, 0.2, 2.8, (0.6, 6.3)), rb(c, rz, s * 2.65, oy + 2.7, 0.55, 0.2, (0.6, 6.3))]
    for run in (((-37.0, -44.0), (-31.0, -46.8), (-25.0, -48.4), (-19.6, -48.6)), ((-8.6, -48.6), (-5.4, -48.3), (-2.0, -47.9))):
        for (xa, ya), (xb, yb) in zip(run, run[1:]):  # the back fence, open where it was torn
            out.append(rotated_box(round((xa + xb) / 2, 2), round((ya + yb) / 2, 2), round(math.dist((xa, ya), (xb, yb)) / 2, 2), 0.3,
                                   (1.0, 5.4), round(math.degrees(math.atan2(yb - ya, xb - xa)), 1)))
    out += [cyl((-19.6, -48.6), 0.65, (1.0, 8.0)), cyl((-8.6, -48.6), 0.65, (1.0, 8.0))]  # its gate posts
    out += [rb((3.4, -44.0), 0.3, -2.1, 0.2, 2.2, 1.4, (1.0, 3.5)), rb((3.4, -44.0), 0.3, 2.3, -0.3, 2.2, 1.6, (1.0, 3.7))]  # the sledge's halves
    for k in (0, 3, 4, 5, 6, 7):  # the hide tent's walls (open towards the hole)
        q = 2 * math.pi * (k + 0.5) / 8
        out.append(rb((2.0 + 3.3 * math.cos(q), 17.8 + 3.3 * math.sin(q)), q - math.pi / 2, 0, 0, 1.35, 0.3, (-0.2, 5.0)))
    out.append(rb((38.0, 30.0), -0.6, 0, -5.5, 2.6, 0.5, (-0.2, 4.6)))  # the hide screen
    return out


def raise_pits(levels, seeds, climb):
    """The levels {cell: z} with every pit filled: from the `seeds` (open ground) inwards, the lowest known way first, no
    cell is left more than `climb` under the way that reached it, so whoever drops in jumps out again
    (mesh_solids, pit_fill).
    The first way to reach a cell counts: a lower one through a crack found later is too narrow to trust."""
    out, heap = {}, [(levels[c], c) for c in seeds]
    heapq.heapify(heap)
    while heap:
        h, c = heapq.heappop(heap)
        if c in out:
            continue
        out[c] = h
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (c[0] + d[0], c[1] + d[1])
            if q in levels and q not in out:
                heapq.heappush(heap, (max(levels[q], h - climb), q))
    return out


def pit_fill(boxes, step, jump=5.0, level=None, head=5.0):
    """Fills for the hollows of `boxes` a body could drop into and not jump out of (every way out higher than
    `jump`; raise_pits). A body (2 studs wide) stands on the corners of the grid of `step`, over the highest of the four cells
    round it; from the open ground at the grid's edge inwards, a hollow nobody leaves is raised until its lowest way
    out is a jump, under a walked way (`level`) no higher than 0.3 under it. Once over the floors under the overhangs
    at least `head` high (a cave open at its ends stays as it is), once over the tops; each time the single cells
    too, slots a body just drops into."""
    spans = {}
    for b in boxes:
        if b['kind'] != 'box' or b.get('yaw'):
            continue
        for i in range(math.ceil(b['x'][0] / step - 0.5), math.ceil(b['x'][1] / step - 0.5)):
            for j in range(math.ceil(b['y'][0] / step - 0.5), math.ceil(b['y'][1] / step - 0.5)):
                spans.setdefault((i, j), []).append(b['z'])
    i0, i1 = min(i for i, _ in spans) - 2, max(i for i, _ in spans) + 2
    j0, j1 = min(j for _, j in spans) - 2, max(j for _, j in spans) + 2
    out, settled = [], {}
    for wide, floors in ((1, True), (0, True), (1, False), (0, False)):
        cells, foot = {}, {}
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                z, z0 = 0.0, 0.0
                for lo, hi in sorted(spans.get((i, j), ())):
                    if lo > z + head:
                        if floors:
                            break
                        z0 = lo
                    z = max(z, hi)
                cells[(i, j)], foot[(i, j)] = z, z0

        def around(c):
            return [(c[0] - a, c[1] - b) for a in range(wide + 1) for b in range(wide + 1)]
        spots = {(i, j): max(cells[c] for c in around((i, j))) for i in range(i0 + 1, i1 + 1) for j in range(j0 + 1, j1 + 1)}
        seeds = [c for c, z in spots.items() if c[0] in (i0 + 1, i1) or c[1] in (j0 + 1, j1) or settled.get((wide, c)) == z]
        raised, fills = raise_pits(spots, seeds, jump), {}
        for c, z in raised.items():
            for q in around(c) if z > spots[c] else ():
                at = level((q[0] + 0.5) * step, (q[1] + 0.5) * step) if level else None
                zq = z if at is None else min(z, at - 0.3)
                if zq > max(cells[q], fills.get(q, (0.0, 0.0))[1]):
                    fills[q] = (round(foot[q], 1), round(zq, 1))
        spots = raised
        settled.update({(wide, c): z for c, z in spots.items()})
        for c, z in fills.items():
            spans.setdefault(c, []).append(z)
        while fills:
            (i, j) = min(fills)
            (z0, z), n = fills.pop((i, j)), 1
            while (i, j + n) in fills and fills[(i, j + n)][0] == z0 and abs(fills[(i, j + n)][1] - z) < 1.0:
                z = max(z, fills.pop((i, j + n))[1])
                n += 1
            out.append(box((round(i * step, 2), round((i + 1) * step, 2)), (round(j * step, 2), round((j + n) * step, 2)), (z0, z)))
    return out


WYVERN_RAMP = [(40.0, -25.0, 0.0), (18.0, -18.5, 3.8), (-6.0, -16.0, 7.4), (-25.0, -12.0, 10.4), (-33.0, -2.0, 12.8),
               (-33.0, 9.0, 15.2), (-23.0, 14.0, 16.0)]


def near_wyvern_ramp(x, y, margin=4.4):
    return any(seg_dist(x, y, a, b) < margin for a, b in zip(WYVERN_RAMP, WYVERN_RAMP[1:]))


def wyvern_collision(objs, spec):
    """The rock as the harpies' (columns over a grid of rays down the plateau with its columns, the crags and the
    shelves; the ramp's path kept out) and the ramp as wedges along its path (turnie-wywern/build.py RAMP, 6.6 wide)
    with its landings; the burnt camp's tents and gear, the
    skulls, the chimneys' cones."""
    rock = ['wywerny_plaskowyz', 'wywerny_turnia_', 'wywerny_polka_', 'wywerny_rekwizyty']  # (its stumps at the rims)
    out = ray_columns(objs, {'names': rock, 'step': 3.0, 'tol': 1.2, 'zmin': 1.2, 'keep_out': near_wyvern_ramp})
    out += path_ramps(WYVERN_RAMP, 3.3, 3.5)
    out += ray_columns(objs, {'names': rock + ['wywerny_rampa'], 'step': 3.0, 'tol': 0.5, 'zmin': 1.2,
                              'bank': ramp_bank(WYVERN_RAMP, 6.0)})
    out += mesa_top(0, 16, 21.6, 16.6, 16.0)
    # the two horned skulls (turnie-wywern/build.py base_props); between the ribs one walks
    out += [rotated_box(-2.9, -64.0, 1.7, 3.6, (0, 2.4), math.degrees(2.2)), rotated_box(42.2, -53.6, 1.3, 2.8, (0, 1.9), math.degrees(-0.9))]
    out.append(rotated_box(-39.5, -30.5, 1.3, 1.1, (0, 1.9), 40.1))  # the burnt camp's stone with the kite shield leaned on it
    # the hollows between the columns a body falls into and cannot jump out of (tools/world_audit.luau: TRAP)
    out += pit_fill(out + way_cells(WYVERN_RAMP, 3.6, 3.0), 3.0, 4.4)
    return out


R10 = {
    # Wybrzeże Mgieł, Wrak Przemytników (coast_wreck, 14-20), v03: the smugglers' ship in pieces on the east beach: the bow
    # in the sand, its land side torn open (the camp in the hold), the stern on the reef with the captain's cabin, the hull's
    # burst middle round the Elite's circle, the cliff with a way up, the lookout and the sea cave (the hidden dock, the
    # landing, the rope bridge to the poop deck). The origin is the water's level at the bow's break, the land at -y (the
    # model has no sand of its own: the terrain's pads).
    'world_smuggler_wreck_01': {
        'art': 'wrak-przemytnikow/v03.glb', 'source': 'swiat.wrak-przemytnikow v03', 'prefix': 'wrak',
        'drop': ['world_smuggler_wreck_01__ref'],
        'mats': dict(R10_MAT, rzezba2='Wood', jaskinia2='Rock', pas='WoodPlanks'),
        'shadowless': ['wrak_ogien', 'wrak_okno', 'wrak_siec', 'wrak_lina', 'wrak_glony', 'wrak_glony2', 'wrak_kaluza'],
        'lights': [],
        'collide_fn': wreck_collision,
    },
    # Wybrzeże Mgieł, Zatoka Krabów (coast_crabcove, 10-16): the sheltered cove, its crescent beach in a ring of cliffs,
    # the gully the only way down from the land (-y), the burrows and shell mounds, the great empty molt, the fishermen's
    # abandoned camp, the broken jetty, the sea stacks, the arch and the tide pools with their glowing anemones. The
    # origin is the water's level on the cove's axis at the shore line's middle, the beach's back 3 over it.
    'world_crab_cove_01': {
        'art': 'zatoka-krabow/v02.glb', 'source': 'swiat.zatoka-krabow v02', 'prefix': 'kraby',
        'art_build': 'zatoka-krabow/build.py',
        'drop': ['world_crab_cove_01__ref'],
        'mats': dict(R10_MAT, perla='SmoothPlastic', sloj='Wood', sosna='Grass', sosna2='Grass'),
        'shadowless': ['kraby_anemon', 'kraby_anemon2', 'kraby_kelp', 'kraby_kelp2', 'kraby_siec', 'kraby_lina',
                       'kraby_ogien', 'kraby_sadzawka', 'kraby_sosna', 'kraby_sosna2'],
        'lights': [lamp(p, 10, 0.6, '#59FFE0') for p in [(-45, -2, 2.8), (-37, 3.5, 2.8), (-50, 7, 2.8), (-30, -4.5, 2.8),
                                                         (-43, 11, 2.8)]] + [
            lamp((22, 18, 1.5), 9, 0.6, '#59FFE0'), lamp((16, -33.5, 7.5), 12, 1.0)],
        'relief': {'names': ['kraby_plaza'], 'least': 0.3, 'step': 3.0, 'even': 1.0},
        'collide_fn': crab_collision,
    },
    # Lodowe Szczyty, the trappers' camp by the Frozen Lake (a safe, warmly lit settlement; v03): the arch of shed antlers
    # over the steps from the ice, the great log lodge (a tall gable with a lit window over its porch, another towards the
    # road, the stone chimney, the wing), two cabins, the cache on stilts, the fur yard, the kennels, the sleds, the fish
    # rack, the common fire, the lookout, the wagon stop, the board; on the ice the four fishing holes (stool, rod, flag),
    # two huts on runners, the hide tent, a screen, the frozen boat; v03: a yeti's footprints over the ice and through the
    # torn back fence, a clawed gate post, a sledge broken in two. The origin is the shore at the ice's level (the land
    # 2 over it, the ice and the land are the terrain's).
    'world_trapper_camp_01': {
        'art': 'chata-traperow/v03.glb', 'source': 'swiat.chata-traperow v03', 'prefix': 'traperzy',
        'drop': ['world_trapper_lodge_01__ref'],
        'mats': dict(R10_MAT, snieg3='Snow', slad='Snow', ryba2='SmoothPlastic'),
        'shadowless': ['traperzy_ogien', 'traperzy_okno', 'traperzy_plomien', 'traperzy_zar', 'traperzy_lina',
                       'traperzy_sosna', 'traperzy_sosna2', 'traperzy_rysa', 'traperzy_woda', 'traperzy_snieg3', 'traperzy_slad'],
        'lights': [fire((1.0, -10.6, 5.0), 34, 2.2, '#FF8A3D'), fire((2.0, 18.4, 2.2), 14, 0.9, '#FF8A3D')] + [
            lamp((-16.0, -12.5, 13.5), 24, 1.4), lamp((-18.9, -14.2, 7.7), 18), lamp((-13.1, -14.2, 7.7), 18),  # the lodge
            lamp((-6.5, -39.5, 13.0), 18), lamp((-21.3, -6.3, 4.35), 16), lamp((-8.7, -6.3, 4.35), 16),  # the back, the arch
            lamp((-34.8, 10.3, 5.3), 14), lamp((19.3, 6.7, 5.3), 14)] + [  # the huts
            lamp(p, 18) for p in [(8.0, -23.5, 9.1), (-26.5, -9.0, 9.1), (17.0, -44.0, 9.1), (31.5, -20.5, 9.1)]] + [
            lamp((-50.7, -6.7, 16.4), 22), lamp((-9.4, 38.0, 3.1), 16), lamp((-17.4, 30.0, 3.1), 16)],
        'fx': [{'kind': 'smoke', 'p': p, 'color': '#8C8C8C'} for p in [
            (-24.5, -25.6, 21.3), (3.1, -28.0, 24.7), (-36.4, -29.7, 16.0), (29.9, -30.1, 17.6),
            (44.9, -15.8, 17.6), (-34.2, 7.3, 9.9), (20.7, 3.9, 9.9)]] + [
            {'kind': 'fire', 'p': (1.0, -10.6, 3.2)}],
        'collide_fn': trapper_collision,
    },
    # Spalone Pustkowia, Turnie Wywern (ashen_crags, 58-66): basalt crags round a mesa, the wyverns' nests on their
    # tops, the breeding nest on the mesa (the mother), the ramp up the mesa's flank, the burnt prospectors' camp, lava
    # seeping from the crags' feet; the ash plaza (A) at the foot open towards the way in (-y).
    'world_wyvern_crags_01': {
        'art': 'turnie-wywern/v02.glb', 'source': 'swiat.turnie-wywern v02', 'prefix': 'wywerny',
        'drop': ['world_wyvern_crags_01__ref'],
        'mats': dict(R10_MAT, spalone='Slate', spalone2='Slate', rysa='Slate', slomka2='Grass'),
        'shadowless': ['wywerny_lawa', 'wywerny_zar', 'wywerny_plotno', 'wywerny_plotno_s', 'wywerny_slomka', 'wywerny_slomka2',
                       'wywerny_rysa', 'wywerny_spalone', 'wywerny_spalone2'],
        'lights': [fire((-6.0, -38.0, 1.0), 14, 1.0, '#FF6A1A')] + [
            fire(p, 8, 0.6, '#FF6A1A') for p in [(12.5, -26.6, 2.0), (47.5, -45.4, 2.2), (-44.0, -4.0, 2.4),
                                                 (-13.0, 28.0, 17.8), (46.0, 24.0, 2.0)]] + [
            fire(p, 12, 0.9, '#FF6A1A') for p in [(9.2, 65.6, 1.0), (-44.8, 54.0, 1.0), (51.7, 34.4, 1.0),
                                                  (-45.5, 7.6, 1.0), (59.2, -47.6, 1.0), (-61.5, -38.2, 1.0)]] + [
            fire(p, 5, 0.5, '#FF8A2A') for p in [(-5.6, 27.3, 21.4), (40.1, 42.5, 46.7)]],
        'fx': [{'kind': 'smoke', 'p': p, 'color': '#6E6862'} for p in [(12.5, -26.6, 2.0), (47.5, -45.4, 2.2),
                                                                      (-44.0, -4.0, 2.4), (-13.0, 28.0, 17.8),
                                                                      (46.0, 24.0, 2.0)]],
        'clusters': [
            {'names': ['wywerny_oboz'], 'gap': 0.4, 'split': 0.6, 'low': 0.9, 'min': 2.4, 'minh': 1.2, 'top': 6},
            {'names': ['wywerny_komin_'], 'gap': 0.5, 'min': 2.0, 'minh': 1.0, 'top': 4},
        ],
        'collide_fn': wyvern_collision,
    },
}



# ------------------------------------------------------------------------------------------------ R11 models
# R11 (2026-12-22 art, owner-accepted 100/100, wired 2026-12-22): the Cape Lighthouse (Wybrzeże Mgieł's landmark), the
# Mammoth Graveyard (Frostpeak's tundra), the Desert Tombs and the Lava Forge (Ashen's tombs and golem fields). Built
# as the camps (one mesh per material under the one-mesh budget); the collision by hand from WPISY and the art's
# build scripts (their layout constants), clusters round the loose props, the rock and snow banks as ray columns.
R11_MAT = {
    # the lighthouse
    'bruk2': 'Cobblestone', 'igly': 'Grass', 'igly2': 'Grass', 'igly3': 'Grass', 'latarnia': 'Neon',
    'lupek': 'Slate', 'lupek_l': 'Slate', 'miedz2': 'Metal', 'sciezka2': 'Ground', 'wodorost': 'Grass',
    'wrzos': 'Grass',
    # the mammoth graveyard
    'kiel': 'SmoothPlastic', 'kiel2': 'SmoothPlastic', 'kosc3': 'SmoothPlastic', 'krzemien': 'Slate', 'lod3': 'Ice',
    'lod_tafla': 'Ice', 'ochra': 'Fabric', 'snieg3': 'Snow', 'sosna3': 'Grass',
    # the desert tombs
    'alabaster': 'Marble', 'piaskowiec3': 'Sandstone', 'plyta': 'Slate', 'plyta2': 'Slate', 'plyta3': 'Slate',
    'popiol4': 'Slate', 'tur': 'Neon',
    # the lava forge
    'braz2': 'Metal', 'dach2': 'Slate', 'dym': 'SmoothPlastic', 'dym2': 'SmoothPlastic', 'golem': 'Rock',
    'golem2': 'Rock', 'golem_m': 'CorrodedMetal', 'kamien_k': 'Slate', 'kamien_k2': 'Slate', 'lawa2': 'Neon',
    'obsydian': 'Glass', 'obsydian2': 'Glass', 'olej': 'SmoothPlastic', 'plyty2': 'Slate', 'ruda': 'Rock',
    'ruda2': 'Rock', 'runa_c': 'SmoothPlastic', 'skorupa': 'Basalt', 'zar_c': 'Neon', 'zuzel2': 'Basalt',
}
R11_MAT = dict(R10_MAT, **R11_MAT)  # the trappers' furs and pines, the crags' basalt


def polyline_boxes(pts, half, z):
    return [seg_box(a, b_, half, z) for a, b_ in zip(pts, pts[1:])]


# the brightest of the lanterns (build.py prints them all): the door's two, the stairs' head and foot, the yard gate, the
# cottage's door and workshop, the oil store, two of the path's bollards, the sea stairs' landings and the jetty's head
LIGHTHOUSE_LAMPS = [((4.0, 24.4, 12.4), 18), ((-0.75, 9.0, 4.9), 14), ((8.75, 9.0, 4.9), 14), ((-13.4, -14.5, 5.0), 16), ((-21.6, -9.0, 3.2), 13),
                    ((-13.6, -4.0, 4.4), 14), ((20.0, 2.7, 3.2), 14), ((-6.2, -38.0, 3.0), 14), ((7.4, -28.4, 3.0), 14),
                    ((42.2, -29.0, 1.6), 14), ((43.7, -16.5, -2.4), 14), ((70.3, 1.9, -5.7), 14)]


def lighthouse_collision(objs, spec):
    """The cape by WPISY (latarnia-cypla/build.py v02: OUTLINE, RIM, TX/TY/TZ, TR, ST_*, BAL, STAIRS, YARD ...). The
    plateau is the game's own ground (the relief), so only what stands on it: the rocky rim's lip along the sea with the
    rock behind it (the terrain falls away there), the knoll's terrace with its parapet and the ramp up its stairs, the
    drum with the outer stair as ramps up to the balcony and its parapet, the shaft, the bell's arch; the cottage with
    its woodshed and workshop, the yard's walls, gate pillars, boat and gear, the oil store, the whale-jaw gate's feet,
    the bollards, the fences (low), pines and outcrops; the sea stairs, the shelf, the jetty and the stacks as in v01."""
    ns = art_namespace(spec['art_build'])
    gz, rim, line = ns['gz'], [], ns['rim_line']()
    TX, TY, TZ, TR = ns['TX'], ns['TY'], ns['TZ'], ns['TR']
    out = []
    for (p, n, lip, e), (q, m, lip2, e2) in zip(line, line[1:]):
        if min(e, e2) < 0.3:
            continue
        a, b_ = (p.x - n.x * 2.6, p.y - n.y * 2.6), (q.x - m.x * 2.6, q.y - m.y * 2.6)
        rim.append(seg_box(a, b_, 2.6, (-9.0, round(min(lip, lip2) - 0.1, 2))))
    out += rim
    out.append(cyl((TX, TY), TR + 1.2, (-2.0, TZ)))
    out += ring_boxes((TX, TY), TR, 34, (TZ - 0.3, TZ + 2.5), 0.7, lambda a: abs(((a + 90.0 + 180.0) % 360.0) - 180.0) < 15.0)
    ys, ye = ns['STAIR_Y']
    zb = gz(TX, ys)
    out.append(ramp((TX - 4.0, TX + 4.0), (ys - 0.4, ye), (round(zb, 2), TZ), -1.0))
    for s in (-1, 1):       # the stairs' cheek walls by their three steps
        for k in range(3):
            y0, y1 = ys - 0.7 + (ye - ys + 0.9) * k / 3, ys - 0.7 + (ye - ys + 0.9) * (k + 1) / 3
            xs = sorted((TX + s * 4.0, TX + s * 5.6))
            out.append(box((round(xs[0], 2), round(xs[1], 2)), (round(y0, 2), round(y1, 2)), (-1.0, round(zb + (TZ - zb) * (k + 1) / 3 + 1.5, 2))))
    # the drum, its outer stair (a ramp per eighth), the balcony with its parapet, the shaft
    bal = TZ + ns['BAL']
    out.append(cyl((TX, TY), 9.3, (TZ - 0.5, bal)))
    a0, a1, r0, r1 = ns['ST_A0'], ns['ST_A1'], ns['ST_R0'], ns['ST_R1']
    nf, rm = 14, (r0 + r1) / 2 + 0.25
    for k in range(nf):
        b0, b1 = a0 + (a1 - a0) * k / nf, a0 + (a1 - a0) * (k + 1) / nf
        ext = 0.05
        p0 = (TX + rm * math.cos(b0 - ext), TY + rm * math.sin(b0 - ext), TZ + ns['BAL'] * k / nf)
        p1 = (TX + rm * math.cos(b1 + ext), TY + rm * math.sin(b1 + ext), TZ + ns['BAL'] * (k + 1) / nf)
        out.append(flight(p0, p1, 3.9))
    b0, b1, nb = a1, a0 + 2 * math.pi + math.radians(118), 12
    for k in range(nb):
        am = b0 + (b1 - b0) * (k + 0.5) / nb
        half = r1 * (b1 - b0) / nb / 2 + 0.1
        out.append(rotated_box(round(TX + 9.6 * math.cos(am), 2), round(TY + 9.6 * math.sin(am), 2), 2.8, round(half, 2), (bal - 1.0, bal), round(math.degrees(am), 1)))
        if k:
            out.append(rotated_box(round(TX + (r1 - 0.45) * math.cos(am), 2), round(TY + (r1 - 0.45) * math.sin(am), 2), 0.5, round(half, 2), (bal - 0.3, bal + 2.4), round(math.degrees(am), 1)))
    out.append(cyl((TX, TY), 7.3, (bal - 1.0, TZ + 78.0)))
    out.append(rotated_box(TX + 11.6, TY - 11.6, 4.4, 1.5, (TZ, TZ + 9.0), 0.0))   # the bell's arch
    # the cottage (17 x 10.5) with the woodshed on its west gable, turned 0.08; the workshop's bench and posts
    f = (ns['CX'], ns['CY'], ns['CRZ'])
    out.append(frame_box(f, (-14.0, 8.6), (-5.6, 5.6), (-0.5, 17.0)))
    out.append(frame_box(f, (-2.8, 2.0), (-7.0, -5.2), (-0.5, 0.8)))
    out.append(frame_box(f, (8.6, 11.1), (-4.2, 3.6), (0.0, 4.6)))
    out.append(frame_box(f, (8.6, 14.3), (-5.4, 5.0), (5.4, 6.8)))
    for y in (-4.6, 4.2):
        out.append(frame_box(f, (13.0, 13.8), (y - 0.4, y + 0.4), (0.0, 5.4)))
    # the yard: walls (2 high), gate pillars, the boat on its trestles, the tar pot, the block, kale, barrel, pots, net
    out += polyline_boxes(ns['YARD'], 0.65, (-0.5, 2.2))
    out += polyline_boxes(ns['YARD2'], 0.65, (-0.5, 2.2))
    for yy in (ns['YARD'][0][1], ns['YARD2'][0][1]):
        out.append(box((-14.6, -12.2), (yy - 1.2, yy + 1.2), (-0.5, 3.8)))
    out.append(rotated_box(-31.0, -17.6, 5.2, 1.9, (0.0, 3.3), 6.9))
    out += [cyl((-24.2, -21.6), 1.1, (0.0, 1.4)), cyl((-18.2, -20.6), 1.0, (0.0, 1.4)), cyl((-34.6, -9.4), 1.1, (0.0, 2.0))]
    out.append(box((-37.8, -32.6), (-16.1, -10.3), (0.0, 0.5)))
    z = gz(-17.0, -28.0)
    out.append(box((-21.0, -15.2), (-29.2, -26.9), (round(z - 0.5, 2), round(z + 1.6, 2))))
    z = gz(-23.5, -36.5)
    out.append(rotated_box(-23.5, -36.5, 4.9, 1.3, (round(z - 0.5, 2), round(z + 4.8, 2)), round(math.degrees(math.pi - 0.42), 1)))
    z = gz(-30.2, -35.2)
    out.append(cyl((-30.2, -35.2), 1.2, (round(z - 0.5, 2), round(z + 1.9, 2))))
    # the oil store, its casks, the lamp's stone, the handcart
    ox, oy = ns['OIL']
    z = gz(ox, oy)
    out.append(box((ox - 4.7, ox + 4.7), (oy - 4.2, oy + 4.2), (round(z - 1.0, 2), round(z + 6.4, 2))))
    out.append(box((round(ox - 1.5, 2), round(ox + 2.9, 2)), (oy - 7.2, oy - 4.2), (round(z - 0.5, 2), round(z + 3.6, 2))))
    z = gz(20.0, -19.0)
    out.append(rotated_box(20.0, -19.0, 2.0, 1.5, (round(z, 2), round(z + 3.3, 2)), 43.0))
    # the whale-jaw gate's feet, the kerbs of the way in, the bollards
    for s in (-1, 1):
        x = ns['ROAD_X'] + s * 8.0
        z = gz(x, -46.5)
        out.append(cyl((round(x, 2), -46.5), 1.9, (round(z - 0.5, 2), round(z + 1.1, 2))))
        out.append(cyl((round(x, 2), -46.5), 1.2, (round(z - 0.5, 2), round(z + 8.0, 2))))
    for (x, y) in ns['BOLLARDS']:
        z = gz(x, y)
        out.append(cyl((x, y), 0.9, (round(z - 0.5, 2), round(z + 3.2, 2))))
    for run in ns['FENCES']:
        for a, b_ in zip(run, run[1:]):
            zs = [gz(*a), gz(*b_)]
            out.append(seg_box(a, b_, 0.3, (round(min(zs) - 1.0, 2), round(max(zs) + 2.9, 2))))
    for (x, y, h, _) in ns['PINES']:
        z = gz(x, y)
        out.append(cyl((x, y), round(0.85 * h / 18.0 + 0.1, 2), (round(z - 0.5, 2), round(z + h * 0.5, 1))))
    for (x, y, s) in ns['OUTCROPS']:
        z = gz(x, y)
        out.append(cyl((x, y), round(s * 1.05, 2), (round(z - 0.5, 2), round(z + s * 0.8, 1))))
    # the sea stairs: ramps along the flights, the landings, the shelf at the waterline (WPISY)
    st = ns['STAIRS']
    for a_, b_ in zip(st, st[1:]):
        if abs(a_[2] - b_[2]) > 0.3:
            out.append(flight(a_, b_, 3.8))
        else:
            out.append(seg_box(a_[:2], b_[:2], 1.9, (round(a_[2] - 1.0, 1), a_[2])))
    for p in ((40.4, -29.0, -2.6), (41.8, -16.5, -6.6)):
        out.append(cyl((p[0], p[1]), 2.4, (p[2] - 1.0, p[2])))
    lz = ns['LEDGE_Z']
    out.append(box((37.5, 50.5), (-7.0, 7.0), (lz - 3.0, lz)))
    # the jetty's deck, the boat beside it, the sea stacks off the tip
    zd = lz + 0.05
    out.append(box((49.0, 71.0), (-2.3, 2.3), (round(zd - 1.0, 2), round(zd, 2))))
    out.append(box((57.0, 65.0), (-6.0, -3.2), (-15.0, -11.9)))
    out += [cyl((24.0, 72.0), 5.0, (-16.0, 4.0)), cyl((-22.0, 66.0), 3.8, (-16.0, -3.6)), cyl((32.0, 62.0), 3.0, (-16.0, -8.6))]
    return out


def mammoth_tf(c, rz, s, x, y):
    cs, sn = math.cos(rz), math.sin(rz)
    return (round(c[0] + s * (x * cs - y * sn), 2), round(c[1] + s * (x * sn + y * cs), 2))


def mammoth_collision(objs, spec):
    """The graveyard by WPISY (cmentarzysko-mamutow/build.py): the hollow's bank of snow as ray columns (its gaps S,
    NE, W open; the floor's low drifts walked over), the colossal skull's dome and its arching tusks low near their
    roots (the walk under the arch open), the jaw; skeleton A's ribs one by one round its tunnel (the missing ribs its
    ways in), its pelvis and skull; the collapsed B and the sunken C, the loose bones, the hunters' camp, the ice and
    the rocks by clusters; the gate's tusks with their cairns, the lantern posts, the totems,
    the pines on the bank."""
    ns = art_namespace(spec['art_build'])
    out = ray_columns(objs, {'names': ['mamuty_zaspy'], 'step': 3.0, 'tol': 1.2, 'zmin': 1.6})
    # the skull (0, 22) at 1.5, sunk 1: its dome, the tusks' low runs, the jaw lying west
    out.append(cyl((0.0, 22.5), 10.0, (0.0, 18.0)))
    for sx in (-1, 1):
        pts = [(sx * x * 1.5, 22.0 + y * 1.5, z * 1.5 - 1.0) for (x, y, z) in ns['TUSK_ARCH']]
        for a_, b_ in zip(pts, pts[1:]):
            lo = min(a_[2], b_[2])
            if lo < 9.0:
                out.append(seg_box(a_[:2], b_[:2], 1.8, (0.0, round(max(a_[2], b_[2]) + 1.8, 1))))
    out.append(cyl((-24.0, 30.0), 5.4, (0.0, 7.0)))
    # skeleton A (-33, -6), turned 0.12, at 1.12: the ribs round the tunnel, the gaps where they are missing
    cA, rzA, sA = (-33.0, -6.0), 0.12, 1.12
    missing = {(1, 4), (1, 5), (-1, 3), (-1, 4)}
    for i in range(10):
        y = -8.0 + i * 1.65
        w = 1.0 - ((y + 0.5) / 10.5) ** 2 * 0.35
        for sx in (-1, 1):
            if (sx, i) in missing:
                continue
            x0, y0_ = mammoth_tf(cA, rzA, sA, sx * 5.8 * w, y - 0.6)
            out.append(rotated_box(x0, y0_, 0.6, 0.75, (0.0, 6.0), round(math.degrees(rzA), 1)))
    px, py = mammoth_tf(cA, rzA, sA, 0.0, -12.0)
    out.append(rotated_box(px, py, 5.2, 1.9, (0.0, 7.4), round(math.degrees(rzA), 1)))
    kx, ky = mammoth_tf(cA, rzA, sA, 0.0, 15.4)
    out.append(cyl((kx, ky), 4.0, (0.0, 7.0)))
    for name in ('mamuty_szkielet_b', 'mamuty_szkielet_c'):
        out += cluster_boxes(objs, {'names': [name], 'gap': 0.8, 'split': 0.6, 'low': 1.6, 'min': 2.5, 'minh': 1.5, 'top': 6})
    out += cluster_boxes(objs, {'names': ['mamuty_kosci'], 'gap': 0.4, 'min': 3.0, 'minh': 1.2, 'top': 5})
    out += cluster_boxes(objs, {'names': ['mamuty_oboz'], 'gap': 0.5, 'split': 0.6, 'low': 0.9, 'min': 2.5, 'minh': 1.0, 'top': 7})
    out += cluster_boxes(objs, {'names': ['mamuty_lod'], 'gap': 0.3, 'min': 2.0, 'minh': 2.5, 'top': 16, 'z0': -0.3})
    out += cluster_boxes(objs, {'names': ['mamuty_skaly'], 'gap': 0.3, 'min': 2.0, 'minh': 1.2})
    out += cluster_boxes(objs, {'names': ['mamuty_sosny'], 'gap': 0.2, 'min': 2.0, 'top': 8})
    # the gate: the tusks' roots in their cairns (the arch over the passage high), the lanterns on bone posts
    for sx in (-1, 1):
        out.append(cyl((sx * 10.6, -50.0), 3.2, (0.0, 8.0)))
        out.append(cyl((sx * 14.0, -52.0), 0.7, (0.0, 4.5)))
    for (x, y, s) in ((-20.0, -48.0, 1.1), (21.0, -46.0, 1.0), (-50.0, 30.0, 1.0), (52.0, 32.0, 0.95), (-16.0, 6.0, 1.15)):
        out.append(cyl((x, y), round(1.9 * s, 2), (0.0, round(7.0 * s, 1))))
    return out


def tombs_collision(objs, spec):
    """v02: the necropolis's art lists itself what is solid (grobowce-pustyni/build.py SOLIDS): the way, the forecourt and
    the Elite's ring (floors 0.26 over the ground), the pylons, walls and sentinels, the columns, the podium with the ramp
    up its stairs, the great front and its kings, the crag, the ring's stelae and the bust, the three tombs, the rest."""
    return art_scene_solids(spec['art_build'])


def forge_collision(objs, spec):
    """v02: the forge's art lists itself what is solid (kuznia-lawy/build.py SOLIDS): the channel's edges, the bridge and
    its ramp, the court on its plinth with the Great Furnace, the anvil and the bellows, the sluice tower, the crucible's
    platform, the runnel and the flasks (stepped over), the casting floor's kerb and posts, the arms round it, the golem
    and its limbs, the workshops, the slag."""
    return art_scene_solids(spec['art_build'])


# the braziers of the Desert Tombs (build.py prints them): the forecourt's three, the stairs' two, the Elite's four
TOMB_FIRES = [(-17.5, 9.5, 5.6), (17.5, 9.5, 5.6), (-9.1, 16.4, 7.7), (9.1, 16.4, 7.7), (-17.5, -11.2, 5.6),
              (34.6, -6.6, 5.7), (61.6, -10.1, 5.7), (61.6, -30.5, 5.7), (34.6, -34.0, 5.7)]
R11 = {
    # Wybrzeże Mgieł, the Cape Lighthouse (the region's landmark): the rocky cape's plateau with its heath, pines and
    # fences, the knoll with the paved terrace and the tower (78 over the plateau, the beacon under its copper dome),
    # the keeper's cottage and its dry stone yard, the sea stairs down the cliff to the shelf and the jetty with its
    # boat, the sea stacks off the tip. The origin is the plateau's middle at the height the path arrives (the water's
    # line 13 under it; the land side, -y, buried in the shore).
    'world_cape_lighthouse_01': {
        'art': 'latarnia-cypla/v02.glb', 'source': 'swiat.latarnia-cypla v02', 'prefix': 'latarnia',
        'art_build': 'latarnia-cypla/build.py',
        'drop': ['world_cape_lighthouse_01__ref'],
        'relief': {'art': 'latarnia-cypla/build.py', 'step': 3.0},
        'mats': dict(R11_MAT, mokry='Slate', skala='Slate', skala3='Slate', kamien='Cobblestone', k_dark='Cobblestone', wapien='Limestone',
                     bazalt_l='Slate', fuga='Concrete', tynk='Plaster', dachowka='Slate', lupek2='Slate', szklo='Glass', szklo2='Glass',
                     boja='Wood', oliwka='Fabric', siec2='Fabric', kapusta='Grass', wrzos2='Grass', janowiec='SmoothPlastic',
                     zawciag='SmoothPlastic', mewa='SmoothPlastic', korek='Wood'),
        'shadowless': ['latarnia_latarnia', 'latarnia_okno', 'latarnia_ogien', 'latarnia_siec', 'latarnia_lina',
                       'latarnia_wodorost', 'latarnia_janowiec', 'latarnia_zawciag', 'latarnia_metal'],
        # (2026-12-25, a frame of the game: at brightness 5 the lantern washed the white tower out by day)
        'lights': [light((4.0, 36.0, 74.0), 60, 2.2, '#FFC773', lamp=False)] + [
            lamp(p, r, 1.0) for p, r in LIGHTHOUSE_LAMPS],
        'collide_fn': lighthouse_collision,
    },
    # Lodowe Szczyty, the Mammoth Graveyard (frostpeak_tundra, 82-89): the snow hollow in its ring of drifted banks
    # (gaps S for the road, NE and W), the colossal skull with its arching tusks, three skeletons (A's ribcage a
    # tunnel), the gate of planted tusks, the tusk hunters' camp, the totems, the ice and the pines. The origin is the
    # hollow's middle at the ground's level, the gate at -y.
    'world_mammoth_graveyard_01': {
        'art': 'cmentarzysko-mamutow/v02.glb', 'source': 'swiat.cmentarzysko-mamutow v02', 'prefix': 'mamuty',
        'art_build': 'cmentarzysko-mamutow/build.py',
        'drop': ['world_mammoth_graveyard_01__ref'],
        'mats': dict(R11_MAT, lod='Ice', lod2='Ice', rysa='SmoothPlastic', zar='Neon'),
        'shadowless': ['mamuty_ogien', 'mamuty_zar', 'mamuty_rysa', 'mamuty_lod_blask', 'mamuty_lina', 'mamuty_ochra'],
        'lights': [fire(p, 12, 1.4, '#FFB35C') for p in [(-14.0, -52.0, 4.1), (14.0, -52.0, 4.1), (25.9, -33.7, 1.4),
                                                        (37.0, -24.3, 2.8)]] + [
            fire((19.5, -26.2, 2.6), 20, 1.6, '#FF9447')] + [   # v02: the hunters' fire burns
            fire(p, 8, 0.4, '#9FE4FF') for p in [(-1.2, 54.8, 9.0), (-48.0, -30.0, 1.5), (-20.0, 44.0, 1.5)]],
        'fx': [{'kind': 'fire', 'p': (19.5, -26.2, 0.8)}],
        'collide_fn': mammoth_collision,
    },
    # Spalone Pustkowia, the Desert Tombs (ashen_tombs, 63-70), v02: the ash kings' necropolis: the great tomb's front in a
    # lone crag (the crowned mask over the sealed door, two colossal seated kings, one without its head), the way in
    # between two pylons and basalt sentinels, the forecourt with the inlaid seal and the broken colonnade, the Elite's
    # ring of painted stelae before a third king buried to the chest, three side tombs (opened, caved in, buried to the
    # lintel), the robbers' dig. The origin is the forecourt's middle at the ground's level, the way in at -y; nothing
    # lies under the ground any more.
    'world_desert_tombs_01': {
        'art': 'grobowce-pustyni/v02.glb', 'source': 'swiat.grobowce-pustyni v02', 'prefix': 'grob',
        'art_build': 'grobowce-pustyni/build.py',
        'drop': ['world_desert_tombs_01__ref'],
        'mats': dict(R11_MAT, rzezba='Sandstone', ochra='Sandstone', lazur='Sandstone', czern='SmoothPlastic', piasek='Sand', skala='Slate',
                     skala2='Slate', skala3='Slate', plyta='Slate', plyta2='Slate', plyta3='Slate', szczelina='Slate',
                     plotno2='Fabric', braz_c='Metal'),
        'shadowless': ['grob_zar', 'grob_plomien', 'grob_plomien2', 'grob_ogien', 'grob_tur', 'grob_lina'],
        'lights': [fire(p, 18, 1.2, '#FF8C40') for p in TOMB_FIRES] + [lamp((36.7, -67.7, 2.9), 10, 0.8),
                   light((0.0, 21.0, 10.0), 16, 0.8, '#6BE0FF', lamp=False), light((57.6, 18.2, 5.0), 18, 1.4, '#6BE0FF', lamp=False)],
        'fx': [{'kind': 'fire', 'p': (x, y, round(z - 1.2, 1))} for x, y, z in TOMB_FIRES[:4]],
        'collide_fn': tombs_collision,
    },
    # Spalone Pustkowia, the Lava Forge (ashen_golemfields, 52-60), v02: the dwarves' forge over the stone channel of the
    # Fire Vein: an open court with the great anvil before the Great Furnace (a smith's head, the fire in its mouth), two
    # giant bellows, the sluice tower, the crucible pouring into a runnel past two flasks and half way round the iron
    # casting floor (the Elite's place) among the colossus's half-made arms, the chained golem on its cradle, the ore
    # carts, the slag heaps, the gate's two worked pylons. The origin is the yard's middle at the ground's level, the road
    # in at -y; the lava 2 under the ground (the terrain's hole over the channel's strip).
    'world_lava_forge_01': {
        'art': 'kuznia-lawy/v02.glb', 'source': 'swiat.kuznia-lawy v02', 'prefix': 'kuznia',
        'art_build': 'kuznia-lawy/build.py',
        'drop': ['world_lava_forge_01__ref'],
        'mats': dict(R11_MAT, dach='Slate', bazalt='Basalt', zuzel='Basalt', rdza='CorrodedMetal',
                     zelazo='CorrodedMetal', plyty='Slate', stal='Metal', popiol='Slate'),
        'transparent': {'kuznia_dym': 0.35, 'kuznia_dym2': 0.35},
        'shadowless': ['kuznia_dym', 'kuznia_dym2', 'kuznia_lawa', 'kuznia_lawa2', 'kuznia_zar', 'kuznia_zar_c',
                       'kuznia_ogien', 'kuznia_plomien', 'kuznia_okno', 'kuznia_popiol', 'kuznia_fuga'],
        'lights': [fire(p, 18, 1.2, '#FF9A4C') for p in [(-11.4, -63.5, 17.6), (11.4, -63.5, 17.6), (-9.3, -43.5, 6.4),
                                                        (9.3, -43.5, 6.4), (-9.0, 8.4, 6.0), (9.0, 8.4, 6.0),
                                                        (-15.6, 33.9, 16.0), (15.6, 33.9, 16.0), (60.0, -33.4, 5.6)]] + [
            fire(p, 28, 1.7, '#FF7333') for p in [(0.0, 53.0, 9.0), (0.0, 40.0, 13.5)]] + [
            fire((46.0, -5.0, 8.0), 18, 1.3, '#FF7333')] + [
            fire(p, 12, 0.8, '#FF7333') for p in [(35.0, -11.4, 3.0), (35.0, -18.4, 3.0), (45.2, -38.5, 2.6),
                                                  (31.0, -57.0, 2.6), (26.0, -38.5, 2.4)]] + [
            fire((x, 18.0, 0.0), 16, 1.0, '#FF6A26') for x in (-48.0, -16.0, 16.0, 48.0)] + [
            fire((0.0, 74.0, 6.0), 16, 1.0, '#FF7333')],     # the slag door behind the furnace
        'fx': [{'kind': 'smoke', 'p': p, 'color': '#4A4448'} for p in [(0.0, 64.6, 57.0), (-23.0, 65.0, 44.0),
                                                                      (23.0, 65.0, 38.0)]],
        'collide_fn': forge_collision,
    },
}


if GLB:
    os.makedirs(GLB, exist_ok=True)
for _name, _spec in SPECS.items():
    if not ONLY or _name in ONLY:
        build(_name, _spec)
if not ONLY or 'world_outpost_set_01' in ONLY:
    build_outpost('world_outpost_set_01')
if not ONLY or 'world_outpost_lands_01' in ONLY:
    build_lands('world_outpost_lands_01')
if not ONLY or 'world_field_tower_01' in ONLY:
    build_field_tower('world_field_tower_01')
for _name, _spec in CAMPS.items():
    if not ONLY or _name in ONLY:
        build_camp(_name, _spec)
for _name, _spec in R09.items():
    if not ONLY or _name in ONLY:
        build_camp(_name, _spec)

for _name, _spec in R10.items():
    if not ONLY or _name in ONLY:
        build_camp(_name, _spec)

for _name, _spec in R11.items():
    if not ONLY or _name in ONLY:
        build_camp(_name, _spec)


# ------------------------------------------------------------------------------------------------ R12 models
# R12 (2026-12-22 art, owner-accepted 100/100, wired 2026-12-22): the Giants' Statues on the top of Szlak Olbrzymów
# (the pass's landmark), the Burnt Ruins (Ashen's burnt town, the ash imps' camp) and the Misty Crossroads (Duskwood's
# crossroads). Built as R11 (one mesh per material); the collision from WPISY and the art's build scripts: the art's
# own calls recorded (its crags, cairns and pines; the ruins' wall boxes as it builds them) and the crossroads' bowl
# from its ground function.
R12_MAT = {
    # the giants' statues
    'granit': 'Slate', 'granit2': 'Slate', 'granit3': 'Slate', 'twarz': 'Slate', 'stopnie': 'Cobblestone',
    # the burnt ruins (v02: the soot's steps, the cool stone, the shingles)
    'osmal': 'Slate', 'zimny': 'Slate', 'zimny2': 'Slate', 'tynk2': 'Plaster', 'tynk_o': 'Plaster', 'cegla': 'Brick',
    'cegla2': 'Brick', 'cegla_o': 'Brick',
    'kraweznik': 'Cobblestone', 'patyna': 'Metal', 'plotno3': 'Fabric',
    # the misty crossroads
    'droga': 'Ground', 'droga2': 'Ground', 'plac': 'Ground', 'polana': 'Wood', 'malowane': 'Wood', 'mech_k': 'Grass',
    'ryt': 'Slate', 'dziupla': 'SmoothPlastic', 'drewno2': 'Wood', 'gont': 'WoodPlanks', 'gont2': 'WoodPlanks',
    'lisc3': 'Grass', 'lisc4': 'Grass', 'paproc': 'Grass', 'paproc2': 'Grass',
}


def record_calls(ns, names, run):
    """Run the art's functions `run` (names in its namespace) with the art functions `names` wrapped to record their
    arguments (and the art's current transform `XF`) before they build: {name: [(args, kwargs, XF)]}."""
    calls = {n: [] for n in names}
    saved = {n: ns[n] for n in names}

    def wrap(n):
        def f(*a, **k):
            calls[n].append((a, k, ns['XF'].copy() if 'XF' in ns else None))
            return saved[n](*a, **k)
        return f
    for n in names:
        ns[n] = wrap(n)
    for fn in run:
        ns[fn]()
    for n in names:
        ns[n] = saved[n]
    return calls


def giants_collision(objs, spec):
    """The statues by WPISY (posagi-olbrzymow/build.py GX, giant, cliffs, steps, bridge): the plinths, the robes and
    torsos, the hammers and the fire bowls by the road, the summit's dressed edge; the crags they were carved from (the art's crag calls);
    the fallen lintel's pieces, the broken third giant (plinth, robe and stumps, torso, head, its rocks); the cairns
    (the art's), the summit table with its steps, the pines' trunks; the bridge's deck over the cleft and the
    invisible rails beside it, the stair's wedge up from the pass's floor and low kerbs along the cleft's lips. The
    summit plate itself is no collision: the pass's floor (Data/Terrain/Passes `levels`) and the pads carry it."""
    ns = art_namespace(spec['art_build'])
    GX = ns['GX']
    out = []
    for s in (-1, 1):
        x0, x1 = sorted((s * (GX - 9.0), s * (GX + 17.0)))
        out.append(box((x0, x1), (-12.0, 9.0), (-0.6, 3.0)))
        out.append(cyl((s * GX, 0.3), 7.9, (3.0, 23.0)))
        x0, x1 = sorted((s * (GX - 8.4), s * (GX + 8.4)))
        out.append(box((x0, x1), (-4.8, 5.2), (23.0, 36.0)))
        x0, x1 = sorted((s * (GX + 11.6 - 2.8), s * (GX + 11.6 + 2.8)))
        out.append(box((x0, x1), (-10.6, 0.6), (3.0, 8.4)))
        out.append(cyl((s * (GX + 11.6), -5.1), 1.4, (8.4, 20.0)))
    rec = record_calls(ns, ['crag', 'cairn', 'pine'], ['cliffs', 'steps', 'summit', 'cairns', 'pines'])
    for a, k, _ in rec['crag']:
        _, c, w, d, h = a[:5]
        lean = k.get('lean', a[6] if len(a) > 6 else (0.0, 0.0))
        cx, cy = c[0] + lean[0] * 0.25, c[1] + lean[1] * 0.25
        kw, kd, kh = (0.34, 0.42, 0.98) if h <= 12 else (0.4, 0.4, 0.85)   # (v02: the low ones to their sculpted tops)
        out.append(box((round(cx - w * kw, 2), round(cx + w * kw, 2)), (round(cy - d * kd, 2), round(cy + d * kd, 2)),
                       (round(c[2] - 1.5, 1), round(c[2] + h * kh, 1))))
    for a, k, _ in rec['cairn']:
        x, y, h = a[:3]
        z0 = k.get('z0', 0.0)
        out.append(box((round(x - 0.3 * h, 2), round(x + 0.3 * h, 2)), (round(y - 0.3 * h, 2), round(y + 0.3 * h, 2)),
                       (round(z0 - 0.5, 1), round(z0 + h * 0.95, 1))))
    for a, k, _ in rec['pine']:
        x, y, h = a[:3]
        z0 = k.get('z0', 0.0)
        out.append(cyl((round(x + 0.04 * h, 2), y), 1.0, (round(z0 - 0.5, 1), round(z0 + h * 0.45, 1))))
    # v02: the fire bowls, the summit's edge (its standing stones one by one, the low wall between them), the summit
    # table's corner stones
    for (x, y, z) in ns['BOWLS']:
        out.append(cyl((x, y), 2.3, (round(z - 0.3, 1), round(z + 5.0, 1))))
    for (x, y, w, d, h, yaw, tall) in ns['rim_stones']():
        out.append(rotated_box(round(x, 2), round(y, 2), round(w / 2, 2), round(d / 2, 2), (-0.5, round(h * (0.95 if tall else 1.0), 1)),
                               round(math.degrees(yaw), 1)))
    for (x, y) in ((55.0, 31.0), (55.0, 51.0)):
        out.append(rotated_box(x, y, 1.3, 1.3, (3.0, 6.2), 0.0))
    # the lintel's fallen middle (two pieces) beside the road
    out.append(rotated_box(round(-15.0 - 0.7 * math.cos(0.42), 2), round(-23.0 - 0.7 * math.sin(0.42), 2), 4.9, 3.1,
                           (0.0, 5.3), round(math.degrees(0.42), 1)))
    out.append(rotated_box(-24.5, -17.0, 2.6, 3.0, (0.0, 3.8), round(math.degrees(1.3), 1)))
    # the broken giant (-38, 40) turned 0.25: its plinth, robe and stumps, the hammer's head; its torso on the plaza
    # (-50, 20) turned 1.2, the head by the road, the rocks round it
    c, sn = math.cos(0.25), math.sin(0.25)

    def bg(x, y):
        return (round(-38.0 + x * c - y * sn, 2), round(40.0 + x * sn + y * c, 2))
    p = bg(0.0, -0.5)
    out.append(rotated_box(p[0], p[1], 10.0, 8.5, (-0.6, 3.0), round(math.degrees(0.25), 1)))
    p = bg(0.0, 0.2)
    out.append(cyl(p, 7.9, (3.0, 15.0)))
    p = bg(12.9, -1.2)
    out.append(rotated_box(p[0], p[1], 2.1, 4.8, (-0.4, 3.8), round(math.degrees(0.25), 1)))
    c2, s2 = math.cos(1.2), math.sin(1.2)
    out.append(rotated_box(round(-50.0 + 0.45 * c2, 2), round(20.0 + 0.45 * s2, 2), 9.1, 8.4, (0.0, 7.6),
                           round(math.degrees(1.2), 1)))
    out.append(cyl((-19.5, 24.0), 5.4, (0.0, 12.0)))   # v02: the head stands sunk to its beard
    for (x, y, sz) in ((-50.0, 30.0, 2.6), (-27.0, 33.0, 2.0), (-46.0, 54.0, 2.3), (-31.0, 51.0, 1.6), (-52.0, 44.0, 1.5)):
        out.append(cyl((x, y), round(sz * 1.3, 2), (0.0, round(sz + 0.3, 1))))
    # the summit table (x 34..56, y 30..52, 3.2) with its steps from the west
    out.append(box((34.0, 56.0), (30.0, 52.0), (-0.5, 3.2)))
    out.append(ramp((30.8 - 5.0, 30.8 + 5.0), (41.0 - 3.2, 41.0 + 3.2), (0.0, 3.2), -0.5, -90.0))
    # the bridge's deck over the cleft (walked on: Placement.gate.deck), the invisible rails beside it, the cleft's
    # lips past them (low kerbs), the stair's wedge (12 steps from -8.4 to the plate's 0)
    out.append(box((-6.3, 6.3), (-49.2, -36.8), (-1.0, 0.05)))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 7.0, sx * 7.6))
        out.append(box((x0, x1), (-50.0, -36.0), (0.0, 5.0)))
        x0, x1 = sorted((sx * 7.6, sx * 18.6))
        out.append(box((x0, x1), (-38.4, -37.6), (-0.5, 1.6)))
    out.append(ramp((-8.0, 8.0), (-70.0, -48.0), (-8.4, 0.0), -9.0))
    return out


def burnt_ruins_collision(objs, spec):
    """The burnt town by WPISY (spalone-ruiny/v02.py, SOLID: every wall's run as the art builds it, its doors and
    breaches open, a window closed; the towers, the great chimneys, the belfry), runs under 0.8 long left out; the
    gate arch's jambs, the round corner towers; the bridge's deck (its west half over the moat, the east half's ends),
    parapets and newels; the fountain's rim (its cracked segment open), the snapped column, the toppled bowl, the bell
    west of it, the stalls, the cart and the well. The moat's floor is the terrain (its hole)."""
    ns = art_namespace(spec['art_build'], ('--ver', 'v02'))
    for fn in ('gate2', 'walls2', 'houses2', 'town_hall2', 'chimneys2'):
        ns[fn]()
    out = []
    for M, u0, u1, y0, y1, z0, z1 in ns['SOLID']:
        if u1 - u0 < 0.8:
            continue
        c = M @ Vector(((u0 + u1) / 2, (y0 + y1) / 2, 0))
        out.append(rotated_box(round(c.x, 2), round(c.y, 2), round((u1 - u0) / 2, 2), round((y1 - y0) / 2, 2),
                               (round(c.z + z0, 1), round(c.z + z1, 1)), round(math.degrees(math.atan2(M[1][0], M[0][0])) % 180.0, 1)))
    out += [box((-5.05, -4.4), (-54.6, -46.0), (-0.5, 9.6)), box((4.4, 5.05), (-54.6, -46.0), (-0.5, 9.6))]
    SW, SE, NE, NW = (-57.0, -50.0), (57.0, -50.0), (55.0, 52.0), (-57.0, 50.0)
    for c, h in ((SW, 14.0), (SE, 6.0), (NW, 9.0), (NE, 2.0)):
        out.append(cyl(c, 5.2, (-0.5, h)))
    # the bridge (deck 0.35 + paving): the west half whole, the east half's two ends; the parapets, the newels
    out += [box((-4.2, -0.2), (-65.0, -51.2), (-0.6, 0.45)), box((-0.2, 4.2), (-65.0, -62.0), (-0.6, 0.45)),
            box((-0.2, 4.2), (-54.0, -51.2), (-0.6, 0.45)),
            box((-4.4, -3.5), (-65.0, -59.5), (0.35, 1.65)), box((-4.4, -3.5), (-57.8, -51.2), (0.35, 1.65)),
            box((3.5, 4.4), (-65.0, -62.5), (0.35, 1.65)), box((3.5, 4.4), (-53.8, -51.2), (0.35, 1.15)),
            box((-5.6, -3.8), (-66.6, -64.8), (-0.6, 3.4)), box((3.8, 5.6), (-66.6, -64.8), (-0.6, 1.9))]
    # the moat's apron over the terrain's ragged edge
    # (inside the placement's clearing, 82 from the middle)
    out += [box(sorted((sx * 5.0, sx * x)), y, (-0.7, 0.27)) for sx in (-1, 1)
            for x, y in ((47.0, (-66.5, -63.5)), (61.0, (-52.5, -49.5)))]
    # the paving over the terrain (0.44 against 0.2): the square with its kerb, the street
    out += [cyl((0.0, 0.0), 23.0, (-0.6, 0.44)), box((-7.0, 7.0), (-45.9, -22.0), (-0.6, 0.44)),
            box((-4.4, 4.4), (-51.3, -45.9), (-0.6, 0.44))]
    # the fountain: the rim's segments (the cracked one, k 3, open), the column's stump, the toppled bowl
    for k in range(8):
        if k == 3:
            continue
        a = k * math.pi / 4
        out.append(rotated_box(round(6.0 * math.cos(a), 2), round(6.0 * math.sin(a), 2), 2.45, 0.5, (-0.4, 2.0),
                               round(math.degrees(a + math.pi / 2) % 180.0, 1)))
    out.append(cyl((0.0, 0.0), 1.6, (-0.4, 4.9)))
    out.append(cyl((2.4, -1.6), 2.4, (-0.4, 1.9)))
    out.append(rotated_box(-10.3, 8.2, 3.0, 2.6, (-0.4, 5.6), 51.6))  # the bell on its side
    # the stalls, the cart, the well
    for (x, y, rz, hx, hy, h) in ((13.5, -10.0, 0.6, 2.8, 1.2, 2.6), (-14.5, -11.5, -0.7, 3.0, 1.8, 4.9),
                                  (15.0, 9.0, 2.2, 3.0, 2.2, 2.2), (8.5, 17.0, 0.3, 2.4, 0.7, 3.3),
                                  (-17.0, 14.5, 2.5, 2.8, 1.2, 2.6)):
        out.append(rotated_box(x, y, hx, hy, (-0.2, h), round(math.degrees(rz), 1)))
    out.append(cyl((21.0, -17.0), 2.5, (-0.4, 2.05)))
    return out


def burnt_ford_collision(objs, spec):
    """The burnt bridge by WPISY (spalony-brod/v02.py): the piers, the abutments and their ramps from the pads, the toll
    tower on the forest one (its arch open along the deck, its storey over it), the forest span's deck to its broken
    end, the wastes' corner, and the art's SOLID (the lamps, the wagon, the barrier's feet, the milestone, the basalt,
    the tree; the ford's stones as cylinders)."""
    ns = art_namespace(spec['art_build'], ('--ver', 'v02'))
    for fn in ('ford2', 'banks'):
        ns[fn]()
    out = [box((-8, 8), (-44.0, -34.0), (-4, 12.55)), box((-8, 8), (34.0, 44.0), (-4, 12.55)),
           ramp((-7, 7), (-55.4, -44.0), (7.1, 12.55), -4), ramp((-7, 7), (55.4, 44.0), (7.1, 12.55), -4),
           box((-10.4, 10.2), (-15.2, -8.8), (-4, 11.6)), box((-10.4, 10.2), (8.8, 15.2), (-4, 11.6)),
           box((-6.5, 6.5), (-34.0, -11.4), (11.1, 12.5)), box((-6.4, 6.4), (-11.8, -11.4), (12.5, 16.5))]
    for sx in (-1, 1):
        a, b_ = sorted((sx * 3.4, sx * 7.6))
        out += [box((a, b_), (-44.0, -42.6), (12.5, 24.0)), box((a, b_), (-36.0, -34.6), (12.5, 24.0))]
        a, b_ = sorted((sx * 6.2, sx * 7.6))
        out.append(box((a, b_), (-42.6, -36.0), (12.5, 24.0)))
        a, b_ = sorted((sx * 5.8, sx * 6.6))
        out.append(box((a, b_), (-34.0, -19.5), (12.5, 16.3)))  # the railing
        a, b_ = sorted((sx * 5.9, sx * 7.5))
        out.append(box((a, b_), (-56.0, -54.0), (3.0, 12.0)))  # the ramps' end posts
        out.append(box((a, b_), (54.0, 56.0), (3.0, 12.0)))
    out.append(box((-6.5, 8.5), (-5.8, 1.6), (-2.5, 1.3)))  # the fallen span in the river
    out += [box((-7.6, 7.6), (-44.8, -33.6), (23.6, 25.0)),
            box((-7.6, -3.4), (42.6, 44.0), (12.5, 20.0)), box((3.4, 7.6), (42.6, 44.0), (12.5, 17.0)),
            box((-7.6, -6.2), (35.4, 42.8), (12.5, 18.0)), box((6.2, 7.6), (36.0, 42.8), (12.5, 15.5))]
    for q in ns['SOLID']:
        if q[0] == 'cyl':
            out.append(cyl((round(q[1], 2), round(q[2], 2)), round(q[3], 2), (q[4], q[5])))
        else:
            out.append(box((round(q[1], 2), round(q[2], 2)), (round(q[3], 2), round(q[4], 2)), (q[5], round(q[6], 2))))
    return out


COLD_LAMP = '#9ADDF0'


def crossroads_collision(objs, spec):
    """The crossroads by WPISY (mglisty-rozstaj/build.py H, TX/TY, SHX/SHY): the bowl's ground over the pad (the
    terrain 0.2 under its plaza) as columns over a grid, each to between its middle's and its lowest height (rows of
    columns within 0.6 merged), the terrace and the tree's mound with it; the signpost's plinth and totem, the
    standing stones (by clusters, the fallen one too), the hearth, the stair's wedge up the terrace, the giant tree's
    trunk, the shelter's floor, back and side walls and posts (open to the north), the well and its trough, the
    lantern posts, the waystones and the rocks by clusters, the trees' trunks and the fallen log."""
    ns = art_namespace(spec['art_build'])
    H, RMAX, TX, TY, TERR = ns['H'], ns['RMAX'], ns['TX'], ns['TY'], ns['TERR']
    step, tol = 2.72, 0.7
    out = []
    y = -RMAX - step
    while y < RMAX:
        row = []
        x = -RMAX - step
        while x < RMAX:
            pts = [(x + u * step, y + v * step) for u, v in ((0.5, 0.5), (0, 0), (1, 0), (0, 1), (1, 1))]
            if math.hypot(x + step / 2, y + step / 2) > RMAX - 1.0:
                row.append(None)
            else:
                hs = [H(px, py) if math.hypot(px, py) <= RMAX else 0.0 for px, py in pts]
                top = (hs[0] + min(hs)) / 2  # v02: finer and nearer the turf, so feet sink less on the bank
                row.append((x, top) if top >= 0.5 else None)
            x += step
        i = 0
        while i < len(row):
            if row[i] is None:
                i += 1
                continue
            j = i
            while j + 1 < len(row) and row[j + 1] is not None and abs(row[j + 1][1] - row[i][1]) < tol:
                j += 1
            top = sum(c_[1] for c_ in row[i:j + 1]) / (j + 1 - i)
            out.append(box((row[i][0], row[j][0] + step), (y, y + step), (-1.0, round(top, 1))))
            i = j + 1
        y += step
    # v02: the Stone Guide on the junction's island (its plinth, robe, cape and hood, the staff with the lantern) and the
    # old owl signpost by the plaza
    out.append(cyl((0.0, 0.0), 5.6, (-0.5, 1.5)))
    out.append(cyl((0.0, 0.0), 5.1, (1.5, 2.6)))
    out.append(cyl((0.3, 0.0), 4.2, (2.6, 35.0)))
    out.append(cyl((3.7, -4.1), 0.7, (2.6, 47.0)))
    px, py = ns['TOTEM']
    out.append(cyl((px, py), 3.0, (-0.5, round(H(px, py) + 1.8, 1))))
    out.append(cyl((px, py), 0.95, (1.8, 19.5)))
    # v02: the cult's yard on the game's own ground (art: T): the watchers, the heap of stolen lanterns, the elder's
    # seat, the caravan's wagon and its things, the trees behind
    T = ns['T']
    for (x, y, h, who, look) in ns['WATCHERS']:
        z = T(x, y)
        tall = {2: 0.75, 3: 0.72, 4: 0.46}.get(who, 1.0)
        out.append(cyl((x, y), round((0.21 if who == 3 else 0.18) * h, 2), (round(z - 1.0, 1), round(z + h * tall, 1))))
        if who == 4:  # its upper half lying beside it
            rz = ns['facing'](x, y, look) + 2.3 + math.pi
            c0, s0 = ns['facing'](x, y, look), h / 10.0
            bx = x + s0 * (0.9 * math.cos(c0) + 2.0 * math.sin(c0)) + 2.4 * s0 * math.cos(rz)
            by = y + s0 * (0.9 * math.sin(c0) - 2.0 * math.cos(c0)) + 2.4 * s0 * math.sin(rz)
            out.append(rotated_box(round(bx, 2), round(by, 2), round(2.7 * s0, 2), round(1.1 * s0, 2), (round(z - 1.0, 1), round(z + 2.1 * s0, 1)),
                                   round(math.degrees(rz) % 180.0, 1)))
    x, y = ns['HEAP']
    z = T(x, y)
    for r, top in ((4.6, 1.5), (3.4, 3.0), (2.3, 4.6), (1.3, 9.0)):
        out.append(cyl((x, y), r, (round(z - 1.0, 1), round(z + top, 1))))
    x, y = ns['SEAT']
    f = (x, y, math.atan2(ns['ELITE'][1] - y, ns['ELITE'][0] - x))
    z = T(x, y)
    out.append(frame_box(f, (-4.6, 4.2), (-5.6, 5.6), (z - 1.5, z + 0.55)))
    out.append(frame_box(f, (-4.2, 2.8), (-4.8, 4.8), (z + 0.5, z + 1.15)))
    out.append(frame_box(f, (-2.6, 2.0), (-2.4, 2.4), (z + 1.1, z + 4.5)))
    for sgn, top in ((-1, 13.6), (1, 9.0)):
        lo_, hi_ = sorted((sgn * 2.35, sgn * 3.6))
        out.append(frame_box(f, (-2.6, 2.4), (lo_, hi_), (z + 1.1, z + 7.0)))
        lo_, hi_ = sorted((sgn * 4.2, sgn * 6.0))
        out.append(frame_box(f, (-4.1, -2.3), (lo_, hi_), (z + 0.5, z + top)))
    out.append(frame_box(f, (-4.7, -1.4), (-3.8, 3.8), (z + 1.1, z + 15.6)))
    out.append(frame_box(f, (-4.2, -0.2), (-2.0, 2.0), (z + 15.6, z + 27.5)))
    x, y = ns['CARAVAN']
    z = T(x, y)
    out.append(frame_box((x, y, 2.75), (-4.6, 4.6), (-3.0, 3.0), (z - 1.0, z + 4.6)))
    out.append(frame_box((x, y, 2.75), (-4.4, 3.2), (-2.4, 2.4), (z + 4.6, z + 7.0)))
    for dx, dy, hx, hy, h, yaw in ((6.4, -5.4, 1.3, 0.8, 1.4, 0.5), (8.0, -1.6, 1.2, 0.75, 1.5, 1.9), (-2.6, -5.8, 1.1, 0.7, 1.3, -0.4),
                                   (-5.6, -4.2, 1.05, 1.05, 2.0, 0.5), (6.6, 2.8, 1.2, 1.2, 1.7, 0.9)):
        z = T(x + dx, y + dy)
        out.append(rotated_box(round(x + dx, 2), round(y + dy, 2), hx, hy, (round(z - 0.6, 1), round(z + h, 1)),
                               round(math.degrees(yaw) % 180.0, 1)))
    for (x, y, h, dead) in ns['YARD_TREES']:
        z = T(x, y) - 1.0
        out.append(cyl((x, y), 1.2 if dead else 0.8, (round(z - 0.5, 1), round(z + h * (0.55 if dead else 0.35), 1))))
    # the ring of standing stones on the terrace (the hearth, the wall's stones and the steps left to their own)
    steps_a = math.atan2(-TY, -TX)

    def stones(px, py):
        d = math.hypot(px - TX, py - TY)
        off = abs((math.atan2(py - TY, px - TX) - steps_a + math.pi) % (2 * math.pi) - math.pi)
        return 8.0 < d < 14.0 or (14.0 <= d < 22.0 and off > 0.6)
    out += cluster_boxes(objs, {'names': ['rozstaj_krag'], 'gap': 0.4, 'min': 1.5, 'minh': 2.5, 'z0': TERR - 0.5,
                                'region': stones})
    out.append(cyl((TX, TY), 3.2, (TERR - 0.5, TERR + 0.8)))
    u = (-TX / math.hypot(TX, TY), -TY / math.hypot(TX, TY))
    sa = math.degrees(math.atan2(u[1], u[0]))
    lo_d, hi_d = 22.6, 15.0
    cx, cy = TX + u[0] * (lo_d + hi_d) / 2, TY + u[1] * (lo_d + hi_d) / 2
    half = (lo_d - hi_d) / 2
    # the wedge climbs towards the terrace (-u): its local +y points that way
    out.append(ramp((round(cx - 3.2, 2), round(cx + 3.2, 2)), (round(cy - half, 2), round(cy + half, 2)), (0.0, TERR),
                    -1.0, round(sa + 90.0, 1)))
    # the giant tree's trunk on its mound
    trx, try_ = ns['TRX'], ns['TRY']
    out.append(cyl((trx, try_), 6.0, (-0.5, 30.0)))
    # the shelter (11 x 7 at SHX, SHY; its open front +y): floor, back wall, the side walls (full at the back, low at
    # the front), the posts
    sx0, sy0 = ns['SHX'], ns['SHY']
    fz = max(H(sx0 + dx, sy0 + dy) for dx in (-5.9, 0, 5.9) for dy in (-3.9, 0, 3.9)) + 0.35
    out.append(box((round(sx0 - 5.9, 2), round(sx0 + 5.9, 2)), (round(sy0 - 3.9, 2), round(sy0 + 3.9, 2)),
                   (-1.0, round(fz + 0.25, 2))))
    out.append(box((round(sx0 - 5.5, 2), round(sx0 + 5.5, 2)), (round(sy0 - 3.5, 2), round(sy0 - 3.2, 2)),
                   (round(fz, 2), round(fz + 4.6, 2))))
    for s in (-1, 1):
        x0, x1 = sorted((sx0 + s * 5.0, sx0 + s * 5.5))
        out.append(box((round(x0, 2), round(x1, 2)), (round(sy0 - 3.5, 2), round(sy0 + 0.6, 2)),
                       (round(fz, 2), round(fz + 4.4, 2))))
        out.append(box((round(x0, 2), round(x1, 2)), (round(sy0 + 0.6, 2), round(sy0 + 3.5, 2)),
                       (round(fz, 2), round(fz + 2.6, 2))))
        out.append(cyl((round(sx0 + s * 5.2, 2), round(sy0 + 3.2, 2)), 0.4, (round(fz, 2), round(fz + 6.0, 2))))
    out.append(box((round(sx0 + 6.0, 2), round(sx0 + 8.6, 2)), (round(sy0 - 3.0, 2), round(sy0 + 1.4, 2)), (-1.0, round(fz + 2.9, 2))))
    # the well and its trough
    out.append(cyl((-18.5, -33.0), 3.1, (-0.5, round(H(-18.5, -33.0) + 2.5, 1))))
    out.append(rotated_box(-14.0, -35.6, 2.0, 0.8, (-0.5, round(H(-14.0, -35.6) + 1.0, 1)), round(math.degrees(0.5), 1)))
    # the lantern posts (the shelter's by its corner)
    for (x, y) in tuple(ns['POSTS']) + ((sx0 - 6.5, sy0 + 5.1),):
        out.append(cyl((round(x, 2), round(y, 2)), 0.45, (-0.5, round(H(x, y) + 7.0, 1))))
    out += cluster_boxes(objs, {'names': ['rozstaj_runy'], 'gap': 0.4, 'min': 1.0, 'minh': 1.0, 'z0': -0.5})
    out += cluster_boxes(objs, {'names': ['rozstaj_skaly'], 'gap': 0.4, 'min': 2.0, 'minh': 1.2, 'z0': -0.5})
    # the trees' trunks (firs, the old broadleaves, the dead snags) and the fallen log
    for (x, y, h) in ns['FIRS']:
        out.append(cyl((x, y), 0.8, (-0.5, round(H(x, y) + h * 0.35, 1))))
    for (x, y, h) in ns['OLD_TREES'] + ns['SNAGS']:
        out.append(cyl((x, y), 1.3, (-0.5, round(H(x, y) + h * 0.55, 1))))
    a_, b_ = (37.0 - 6.6, -24.0 - 2.4), (37.0 + 6.6, -24.0 + 2.4)
    out.append(seg_box(a_, b_, 1.2, (-0.5, round(max(H(*a_), H(*b_)) + 2.2, 1))))
    return out


R12 = {
    # Szlak Olbrzymów's top (the pass's landmark between Duskwood and Frostpeak): two colossal giants carved from the
    # cliff either side of the road, holding up the halves of a broken stone lintel (its middle fallen beside the
    # road), a third giant shattered on the summit plaza, the crags they were cut from, six giants' cairns, the summit
    # table with the tallest cairn, wind-bent pines; the carved stair's last flight and the plank bridge over the cleft
    # before the plate. The origin is the road's middle between the giants at the plate's top, +y along the way.
    'world_giant_statues_01': {
        'art': 'posagi-olbrzymow/v02.glb', 'source': 'swiat.posagi-olbrzymow v02', 'prefix': 'posagi',
        'art_build': 'posagi-olbrzymow/build.py',
        'drop': ['world_giant_statues_01__ref'],
        'mats': dict(R11_MAT, **dict(R12_MAT, zar='Neon')),
        'shadowless': ['posagi_ogien', 'posagi_zar', 'posagi_lina'],
        # the bridge's lanterns; the six great fire bowls (v02: BOWLS), by the road and on the summit table
        'lights': [lamp(p, 16, 1.0) for p in [(-6.7, -49.6, 6.5), (6.7, -49.6, 6.5), (-6.7, -36.4, 6.5),
                                              (6.7, -36.4, 6.5)]] + [
            fire((x, y, z), 28, 1.8, '#FF9447') for x, y, z in [
                (-10.6, -15.6, 6.6), (10.6, -15.6, 6.6), (-10.4, 14.6, 6.6), (10.4, 14.6, 6.6), (36.6, 33.4, 9.6),
                (36.6, 48.6, 9.6)]],
        'collide_fn': giants_collision,
    },
    # Spalone Pustkowia, the Burnt Ruins (ashen_burntruins, the ash imps' home): the burnt town's walls with their
    # breaches and corner towers, the gate (its west tower whole, the east one a stump) over the dry moat and its
    # half-fallen bridge, nine roofless house shells, the town hall with its arcade and empty belfry, the market square
    # with the dry fountain, the cracked bell and the stalls, the lone chimneys; embers glowing in the cracks and the
    # cellars. The origin is the square's middle at the ground's level, the gate at -y.
    'world_burnt_ford_01': {
        'art': 'spalony-brod/v02.glb', 'source': 'swiat.spalony-brod v02', 'prefix': 'brod',
        'art_build': 'spalony-brod/v02.py',
        'drop': ['world_burnt_ford_01__ref'],
        'mats': dict(R11_MAT, **R12_MAT),
        'shadowless': ['brod_zar', 'brod_ogien', 'brod_lina'],
        'lights': [lamp(p, 18, 1.2) for p in [(12.8, -18.4, 5.6), (11.2, 18.2, 5.7)]] + [
            light(p, 9, 0.8, '#FF6020', lamp=False) for p in [(-3.8, -8.0, 7.0), (3.0, -8.0, 7.0), (-3.8, 8.0, 7.0),
                                                              (3.0, 8.0, 7.0), (-2.2, 32.6, 8.0), (-2.0, 23.0, 4.0)]] + [
            light((0.0, -39.3, 16.5), 14, 0.9, '#FF8A40', lamp=False)],
        'fx': [{'kind': 'smoke', 'p': p, 'color': '#3E3A3A'} for p in [(1.0, 9.0, 11.4), (3.0, -37.0, 32.0)]],
        'collide_fn': burnt_ford_collision,
    },
    'world_burnt_ruins_01': {
        'art': 'spalone-ruiny/v02.glb', 'source': 'swiat.spalone-ruiny v02', 'prefix': 'ruiny',
        'art_build': 'spalone-ruiny/build.py',
        'drop': ['world_burnt_ruins_01__ref'],
        'mats': dict(R11_MAT, **R12_MAT),
        'shadowless': ['ruiny_zar', 'ruiny_szczelina', 'ruiny_plotno', 'ruiny_plotno2', 'ruiny_plotno3', 'ruiny_lina'],
        'lights': [fire(p, 12, 0.8, '#FF7A30') for p in [(-2.0, 1.5, 2.3), (42.8, -12.0, 1.8), (-44.4, -33.4, 2.0),
                                                       (-43.2, 18.8, 2.0), (34.4, -34.6, 2.0), (40.2, 11.4, 2.0),
                                                       (16.8, -33.6, 2.0), (6.0, 38.5, 2.2)]] + [
            fire(p, 10, 0.5, '#FF7A30') for p in [(-3.0, -38.0, 1.2), (12.0, 10.0, 1.2), (-14.0, -6.0, 1.2),
                                                  (-30.0, 40.0, 1.6), (28.0, -1.8, 1.4)]],
        'fx': [{'kind': 'smoke', 'p': p, 'color': '#3E3A3A'} for p in [(45.2, -12.0, 26.0), (47.0, 34.0, 17.7),
                                                                      (0.0, 43.5, 30.0)]],
        'collide_fn': burnt_ruins_collision,
    },
    # Mroczna Puszcza, the Misty Crossroads (duskwood_crossroads' landmark): the four roads meeting in a misty bowl
    # in the forest, v02: the Stone Guide (a colossal hooded wayfarer, its staff's cold lantern over the trees) on the
    # island at the junction, the owl signpost by the plaza, the cult's yard with its watchers behind the stone ring, the ring of standing stones on its
    # terrace with the rune hearth, the giant old tree on its mound, the travellers' shelter and the well, lantern
    # posts along the roads, waystones, rocks, firs and old trees on the bank, mushrooms and ferns. The origin is the
    # totem's foot at the roads' level; the bowl's own ground over the terrain (the pad 0.2 under it).
    'world_misty_crossroads_01': {
        'art': 'mglisty-rozstaj/v02.glb', 'source': 'swiat.mglisty-rozstaj v02', 'prefix': 'rozstaj',
        'art_build': 'mglisty-rozstaj/build.py',
        'drop': ['world_misty_crossroads_01__ref'],
        'mats': dict(R11_MAT, **dict(R12_MAT, zimne='Neon', linia='Slate')),
        'colors': {'rozstaj_zimne': '#7FC4DC'},  # (2026-12-25: the art's #A9E4F2 glowed flat white)
        'shadowless': ['rozstaj_linia', 'rozstaj_ogien', 'rozstaj_plomien', 'rozstaj_plomien2', 'rozstaj_runa', 'rozstaj_grzyb_sw',
                       'rozstaj_oczy', 'rozstaj_lina', 'rozstaj_zimne'],
        # the cold lanterns: the Guide's, its palm and its rack, the posts, the yard; warm ones only at the shelter
        'lights': [light((3.7, -4.1, 42.5), 45, 2.2, COLD_LAMP, lamp=False),
                   light((6.2, 2.2, 22.4), 16, 1.0, COLD_LAMP, lamp=False),
                   light((-7.3, 0.8, 18.9), 14, 0.9, COLD_LAMP, lamp=False)] + [
            # the posts; 2026-12-25: the four round the junction burn by day too (the bowl was too dark)
            light(p, 22, 1.2, COLD_LAMP, lamp=False) for p in [(-17.0, 6.0, 7.2), (17.0, 4.5, 7.3), (-5.5, 17.0, 7.3),
                                                               (0.5, -24.0, 7.2)]] + [
            light(p, 16, 1.0, COLD_LAMP) for p in [(-44.0, -14.5, 7.3), (43.0, -1.0, 7.2), (19.0, 40.0, 7.4),
                                                  (-10.5, -52.0, 7.6)]] + [
            light(p, 14, 0.9, COLD_LAMP, lamp=False) for p in [(101.0, -1.1, 13.3), (128.8, 1.7, 11.5), (68.9, 88.1, 13.9)]] + [
            light((135.1, 37.0, 7.9), 22, 1.4, COLD_LAMP, lamp=False),
            # the throne's crown and the arms' lanterns
            light((91.0, 100.6, 27.4), 28, 1.6, COLD_LAMP, lamp=False), light((88.9, 95.9, 10.7), 14, 0.9, COLD_LAMP, lamp=False)] + [
            lamp(p, 10, 0.8) for p in [(-38.5, -15.4, 7.2), (-33.0, -23.4, 5.5)]] + [
            light((34.0, 30.0, 4.2), 8, 0.5, '#8FE0D0', lamp=False)],
        'collide_fn': crossroads_collision,
    },
}

for _name, _spec in R12.items():
    if not ONLY or _name in ONLY:
        build_camp(_name, _spec)


# ------------------------------------------------------------------------------------------------ R13 models
# R13 (2026-12-22 art, owner-accepted 100/100, wired 2026-12-22): the Old Quarry v02 (the Meadows' diggings), the Cave
# Cliff (Duskwood's Wolf Den), the Meadow Farm (Bartosz's farmstead) and the Merchants' Waystation on the Kupiecki
# Trakt. Built as R12 (one mesh per material); the collision from WPISY and the art's build scripts (their layout
# constants and recorded calls, run in the art's own order so its random draws match the GLB). R13 adds the ladders'
# climbable trusses (collision kind "truss": an invisible TrussPart, Util/TownModels.collide).
R13_MAT = {
    # the old quarry
    'kamien_d': 'Cobblestone', 'zwir': 'Slate', 'zwir2': 'Slate', 'ziemia2': 'Ground', 'brzoza': 'Wood',
    'lisc': 'Grass', 'lisc2': 'Grass', 'lisc3': 'Grass', 'kwiat_o': 'SmoothPlastic', 'kwiat_n': 'SmoothPlastic',
    'ruda': 'Slate', 'ruda2': 'Slate', 'woda': 'Glass', 'woda2': 'Glass', 'woda3': 'Glass', 'skala3': 'Slate',
    'czern': 'SmoothPlastic', 'dach2': 'RoofShingles', 'stare2': 'WoodPlanks',
    # the cave cliff
    'skala_m': 'Slate', 'ciemny': 'Slate', 'mrok': 'SmoothPlastic', 'korzen': 'Wood', 'mech3': 'Grass',
    'mech_z': 'Grass', 'woda_j': 'Glass', 'kropla': 'Glass', 'grzyb_g': 'Neon', 'grzyb_g2': 'Neon',
    'krysztal': 'Neon', 'krysztal2': 'Neon', 'krysztal_p': 'Slate', 'kamyk': 'Slate', 'drzazga': 'Wood',
    'siec': 'SmoothPlastic', 'kokon': 'SmoothPlastic', 'grzyb_s': 'SmoothPlastic',
    # the meadow farm
    'kwiat2': 'SmoothPlastic', 'kwiat3': 'SmoothPlastic', 'klepisko': 'Ground', 'gleba': 'Ground', 'gleba2': 'Ground',
    'kaluza': 'Glass', 'stern': 'Grass', 'stern2': 'Grass', 'pszenica': 'Grass', 'pszenica2': 'Grass',
    'kapusta': 'SmoothPlastic', 'kapusta2': 'SmoothPlastic', 'nac': 'Grass', 'marchew': 'SmoothPlastic',
    'dynia': 'SmoothPlastic', 'dynia2': 'SmoothPlastic', 'fasola': 'Grass', 'zdeptane': 'Grass', 'siano3': 'Grass',
    'tynk2': 'Plaster', 'stodola': 'WoodPlanks', 'stodola2': 'WoodPlanks', 'okiennice': 'WoodPlanks',
    'strzecha_l': 'Grass', 'gont': 'RoofShingles', 'gont_l': 'RoofShingles', 'kapelusz': 'Fabric', 'szmata': 'Fabric',
    'szmata2': 'Fabric', 'pien': 'Wood', 'korona': 'Grass', 'korona2': 'Grass', 'korona3': 'Grass',
    'jablko2': 'SmoothPlastic', 'ul': 'Grass', 'ul2': 'Grass', 'kura': 'SmoothPlastic', 'grzebien': 'SmoothPlastic',
    'dziob': 'SmoothPlastic', 'swinia': 'SmoothPlastic', 'swinia2': 'SmoothPlastic',
    # the merchants' waystation
    'kupiec': 'Fabric', 'piana': 'SmoothPlastic', 'dzban': 'SmoothPlastic', 'dzban2': 'SmoothPlastic',
    'chleb': 'SmoothPlastic', 'ser': 'SmoothPlastic', 'dywan3': 'Fabric', 'woz2_kolo': 'Wood', 'kon3': 'SmoothPlastic',
    'kura2': 'SmoothPlastic', 'plotno': 'Fabric', 'plomien': 'Neon', 'pysk': 'SmoothPlastic',
}


def ramp_between(a, b, half, za, zb, base):
    """A ramp from the plan point a (height za) to b (zb), `half` wide either side."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - 90.0
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    return ramp((round(cx - half, 2), round(cx + half, 2)), (round(cy - length / 2, 2), round(cy + length / 2, 2)),
                (round(za, 2), round(zb, 2)), base, round(yaw, 1))


def record_steps(ns, names, steps):
    """record_calls with the art's own build order: `steps` (ns) -> None runs it (its calls go through ns, so the
    wrapped names record their arguments and the art's current transform XF)."""
    calls = {n: [] for n in names}
    saved = {n: ns[n] for n in names}

    def wrap(n):
        def f(*a, **k):
            calls[n].append((a, k, ns['XF'].copy() if 'XF' in ns else None))
            return saved[n](*a, **k)
        return f
    for n in names:
        ns[n] = wrap(n)
    steps(ns)
    for n in names:
        ns[n] = saved[n]
    return calls


def quarry_collision(objs, spec):
    """The quarry v03: what its build_v03.py lists as solid while it builds (SOLIDS: every bench a box a column, the wild
    rock, the slide and the sledge ramp as ramps, the adit's frames and boards, the wheelhouse, the dens' fronts, the
    foreman's seat ...), its ladders and the scaffold's as climbable trusses. The floor is the terrain."""
    ns = art_namespace(spec['art_build'])
    ns['build_scene']()
    out = art_solids({'SOLIDS': [c for c in ns['SOLIDS'] if c[0] != 'truss']})
    for _, (x0, x1), (y0, y1), z, yaw in [c for c in ns['SOLIDS'] if c[0] == 'truss']:
        out.append(truss(((x0 + x1) / 2, (y0 + y1) / 2, math.radians(yaw)), 0.0, 0.0, round(z[0], 2), round(z[1], 2)))
    return out


def cave_collision(objs, spec):
    """The cave cliff by WPISY (urwisko-jaskini/build.py): the cliff's columns as the art cuts them (chunk: each band's
    block, turned along the arc on the wings, square to the mouth beside it, none in the clear opening x +-10 under
    19.5); the mouth's inner side walls, the wings' buttresses; what the art itself lists as solid (SOLIDS, v02: the wolf's
    head and its jaws, the Alpha's ledge, the elk's bones, the menhir, the clawed trunks, the stakes, boulders, fallen
    trunks). No collision: roots, moss, small bones, chains, spears, grass, the trampled earth (a hand's breadth high)."""
    ns = art_namespace(spec['art_build'])
    yface, MHW, DEEP, XL = ns['yface'], ns['MOUTH_HW'], ns['DEEP'], ns['XL']
    rec = record_steps(ns, ['chunk'], lambda n: n['build_scene']())
    out = []
    for a, kw, _ in rec['chunk']:
        m, x0, x1, z0, z1, depth = a[:6]
        sb = kw.get('set_back', 0.0)
        zb = kw.get('zb')
        zlo = min(zb) if zb else z0
        xm = (x0 + x1) / 2
        if abs(xm) <= 22.0:
            # square to the mouth: never into the opening's width behind it (the den's passage)
            if x1 <= 0:
                x1 = min(x1, -MHW)
            else:
                x0 = max(x0, MHW)
            yf = min(yface(x0, zlo), yface(x1, zlo)) + sb
            if zlo >= 19.5 or x1 <= -MHW or x0 >= MHW:
                out.append(box((round(x0, 2), round(x1, 2)), (round(yf, 2), round(yf + depth, 2)),
                               (round(zlo, 1), round(z1, 1))))
            continue
        pts = []
        for x in (x0, x1):
            for z in (zlo, z1):
                yf = yface(x, zlo) + sb
                pts += [Vector((x, yf, z)), Vector((x, yf + depth, z))]
        b = fitted_box(pts)
        b['x'] = (round(b['x'][0], 2), round(b['x'][1], 2))
        b['y'] = (round(b['y'][0], 2), round(b['y'][1], 2))
        b['z'] = (round(zlo, 1), round(z1, 1))
        out.append(b)
    # the mouth's inner side walls (outside the clear rectangle) and the wings' buttresses
    for sx in (-1, 1):
        x0, x1 = sorted((sx * MHW, sx * (MHW + 3.0)))
        out.append(box((x0, x1), (0.4, DEEP + 0.5), (-0.3, 21.5)))
        x = sx * XL
        for j, (h, w, dy) in enumerate(((24, 9, -2), (14, 8, -7), (7, 7, -11))):
            cx, cy = x - sx * 2 + sx * j * 2.5, yface(x) + 8 + dy
            out.append(box((round(cx - w * 0.75, 2), round(cx + w * 0.75, 2)), (round(cy - 7.0, 2), round(cy + 7.0, 2)),
                           (-0.5, round(h * 0.95, 1))))
    out += art_solids(ns)
    return out


def waystation_collision(objs, spec):
    """The waystation by its build.py (v03): the inn (stone floor, jettied floor, the bay, the stair turret, the porch's
    deck and posts), the stable wing open under its loft, the store by the wagons, the gate's posts, the well and its
    trough, the low walls, the trestle tables, the handcart; the campfire's ring and its log benches, the two covered
    wagons and their unloaded goods, the stalls with their plank backs, the horse line's rail and trough, the
    paddock's fence (its gate open) and haystack, the milestone, the signpost's post, the lantern posts, the oaks'
    trunks. No collision: the setts and the packed earth, hens, mugs, the stalls' goods, the low kerb, the strings of
    lanterns, leaves and bushes."""
    ns = art_namespace(spec['art_build'])
    rec = record_steps(ns, ['tree', 'log_bench', 'trestle_table', 'lamp_post', 'barrel', 'crate'],
                       lambda n: [n[f]() for f in ('inn', 'stable_wing', 'inn_yard', 'campfire', 'wagons', 'goods', 'stalls',
                                                   'horse_line', 'paddock', 'roadside', 'trees')])
    out = []
    # the inn: the stone floor 22 x 12, the jettied one over it, the bay to the yard, the turret, the porch
    ix, iy = ns['INN']
    f = (ix, iy, 0.0)
    out += [frame_box(f, (-11.2, 11.2), (-6.2, 6.2), (-0.6, 8.0)), frame_box(f, (-12.0, 12.5), (-7.2, 7.2), (8.0, 17.0)),
            frame_box(f, (-12.5, 12.0), (-4.2, 4.6), (17.0, 22.5)), frame_box(f, (-12.5, 12.0), (-1.4, 1.8), (22.5, 27.0)),
            frame_box(f, (3.5, 10.1), (-9.7, -6.0), (-0.6, 8.0)), frame_box(f, (3.0, 10.8), (-10.7, -7.0), (8.0, 18.0)),
            frame_box(f, (5.2, 8.8), (-10.7, -4.0), (18.0, 23.5)),
            cyl((ix - 11.6, iy - 6.2), 4.1, (-0.6, 15.0)), cyl((ix - 11.8, iy - 6.4), 4.7, (15.0, 22.0)),
            cyl((ix - 11.6, iy - 6.6), 2.6, (22.0, 30.0)),
            frame_box(f, (-9.4, 2.4), (-10.4, -6.0), (-0.6, 1.0)), frame_box(f, (-4.7, -0.5), (-11.4, -10.4), (-0.6, 0.55)),
            frame_box(f, (-10.0, 2.8), (-10.6, -7.2), (6.9, 7.6)), frame_box(f, (-9.0, -5.6), (-7.5, -6.2), (1.0, 2.5)),
            frame_box(f, (-9.0, -5.2), (-10.1, -9.8), (1.0, 3.4)), frame_box(f, (-0.1, 2.1), (-10.1, -9.8), (1.0, 3.4))]
    out += [cyl((ix + x, iy - 9.95), 0.4, (1.0, 6.9)) for x in (-9.0, -5.2, -0.1, 2.1)]
    # the stable wing: its back and side walls, the partitions, the two closed half-doors, the loft
    f = (*ns['STABLE'], 0.0)
    out += [frame_box(f, (-8.5, 8.5), (-5.0, 5.0), (-0.6, 0.6)), frame_box(f, (-8.5, 8.5), (4.0, 5.0), (0.6, 7.0)),
            frame_box(f, (-8.5, -7.6), (-5.1, 5.0), (0.6, 7.0)), frame_box(f, (7.6, 8.5), (-5.1, 5.0), (0.6, 7.0)),
            frame_box(f, (-3.1, -2.2), (-5.1, 4.0), (0.6, 7.0)), frame_box(f, (2.2, 3.1), (-5.1, 4.0), (0.6, 7.0)),
            frame_box(f, (-7.6, -3.1), (-5.2, -4.8), (0.6, 3.8)), frame_box(f, (3.1, 7.6), (-5.2, -4.8), (0.6, 3.8)),
            frame_box(f, (-8.7, 9.5), (-6.0, 5.2), (7.0, 12.0)), frame_box(f, (-8.7, 9.5), (-2.8, 2.4), (12.0, 16.5))]
    # the merchants' store
    f = (*ns['STORE'], -math.pi / 2 - 0.12)
    out += [frame_box(f, (-5.2, 5.2), (-5.7, 5.7), (-0.6, 7.2)), frame_box(f, (-6.1, 6.1), (-6.6, 6.6), (7.2, 14.5)),
            frame_box(f, (-3.4, 3.4), (-6.6, 6.6), (14.5, 19.0)), frame_box(f, (-2.6, 2.4), (-7.6, -5.7), (-0.2, 2.6))]
    # the gate's posts and its beam high over the carts, the low walls either side
    gx, gy, h = ns['GATE']
    out += [box((gx + s_ * h - 0.9, gx + s_ * h + 0.9), (gy - 0.9, gy + 0.9), (-0.4, 14.6)) for s_ in (-1, 1)]
    out.append(box((gx - h - 1.6, gx + h + 1.6), (gy - 0.6, gy + 0.6), (14.0, 16.8)))
    for a_, b_ in (((-14.2, -44.0), (-22.0, -44.4)), ((-22.0, -44.4), (-31.0, -46.8)), ((23.0, -47.6), (34.0, -47.2)),
                   ((34.0, -47.2), (44.0, -46.6))):
        out.append(seg_box(a_, b_, 0.75, (-0.4, 2.3)))
    out += [frame_box((-24.5, -40.0, 0.5), (-2.6, 2.6), (-0.4, 0.4), (-0.3, 5.6)), cyl((-34.2, -26.0), 1.9, (-0.2, 1.9))]
    out += [cyl(p, 1.1, (-0.2, 1.3)) for p in ((-32.6, 25.6), (-38.9, 25.6), (-23.2, 26.6))]
    # the well: its kerb, the posts under the little roof, the trough
    wx, wy = ns['WELL']
    out += [cyl((wx, wy), 2.9, (-0.2, 2.6)), frame_box((wx, wy, 0.35), (-3.2, 3.2), (-2.0, 2.0), (6.9, 9.4)),
            frame_box((wx, wy, 0.35), (3.6, 5.4), (-2.6, 2.0), (-0.3, 1.6))]
    out += [frame_box((wx, wy, 0.35), (s_ * 2.5 - 0.35, s_ * 2.5 + 0.35), (-0.35, 0.35), (2.6, 6.9)) for s_ in (-1, 1)]
    # the tables, the log benches round the fire, the fire's stone ring and pot
    for a, kw, XF in rec['trestle_table']:
        c, rz = a[0], a[1]
        out.append(frame_box((c[0], c[1], rz), (-2.8, 2.8), (-2.3, 2.3), (-0.2, 3.0)))
    for a, kw, XF in rec['log_bench']:
        c, rz = a[0], a[1]
        L = a[2] if len(a) > 2 else kw.get('L', 3.6)
        out.append(frame_box((c[0], c[1], rz), (-L / 2, L / 2), (-0.6, 0.6), (-0.2, 1.3)))
    out.append(cyl((-4.0, 2.0), 2.9, (-0.2, 1.0)))
    # the barrels and the crates standing on the ground (the wagons' own over their beds, below)
    for a, kw, XF in rec['barrel']:
        c = XF @ Vector(a[0])
        r = a[2] if len(a) > 2 else kw.get('r', 1.15)
        rot = a[3] if len(a) > 3 else kw.get('rot', (0, 0, 0))
        if c.z < 0.5 and abs(rot[0]) < 0.1 and abs(rot[1]) < 0.1:
            h = a[1] if len(a) > 1 else kw.get('h', 3.0)
            out.append(cyl((round(c.x, 2), round(c.y, 2)), round(r * 1.05, 2), (-0.2, round(h, 1))))
    for a, kw, XF in rec['crate']:
        c = XF @ Vector(a[0])
        s_ = a[1] if len(a) > 1 else kw.get('s', 2.4)
        if c.z - s_ / 2 < 0.5:
            out.append(cyl((round(c.x, 2), round(c.y, 2)), round(s_ * 0.7, 2), (-0.2, round(c.z + s_ / 2, 1))))
    # the handcart by the inn
    out.append(frame_box((4.0, 33.0, 0.5), (-2.6, 5.6), (-2.3, 2.3), (-0.2, 3.0)))
    # the covered wagons (scaled 1.3: the bed 11.2 x 5.2 over its wheels, the canvas over it), their draw poles
    for (x, y, rz) in ((30.0, -27.0, 0.04), (38.0, -6.0, 0.6)):
        out.append(frame_box((x, y, rz), (-7.5, 7.5), (-4.6, 4.6), (-0.2, 9.6)))
    # the stalls (counter and posts, front at x -40: scaled 1.25, turned to face the yard)
    for y in (-32.0, -17.5, -3.0):
        out.append(box((-46.0 - 0.8 * 1.25 + 0.0, -46.0 + 4.4 * 1.25), (y - 4.3 * 1.25, y + 4.3 * 1.25), (-0.2, 3.7)))
        # its plank back with the goods stacked against it
        out.append(box((-48.6, -45.7), (y - 5.5, y + 5.5), (-0.2, 5.6)))
    # the horse line: the rail on its posts and the trough behind it
    out.append(box((22.0, 42.5), (12.4, 13.3), (-0.3, 3.6)))
    out.append(box((23.65, 40.85), (13.75, 15.25), (-0.2, 1.45)))
    # the paddock's fence (its gate 24..30 on the front open), the haystack
    for (a_, b_) in (((21.0, 20.0), (24.0, 20.0)), ((30.0, 20.0), (52.0, 20.0)), ((52.0, 20.0), (52.0, 48.0)),
                     ((52.0, 48.0), (21.0, 48.0)), ((21.0, 48.0), (21.0, 20.0))):
        out.append(seg_box(a_, b_, 0.35, (-0.3, 3.4)))
    out.append(cyl((45.5, 41.5), 4.0, (-0.2, 6.5)))
    # the milestone, the signpost, the lantern posts, the oaks
    out.append(box((-35.3, -32.7), (-48.3, -45.7), (-0.2, 4.0)))
    out.append(cyl((20.0, -46.5), 0.5, (-0.2, 9.5)))
    for a, kw, XF in rec['lamp_post']:
        out.append(cyl((a[0], a[1]), 0.4, (-0.2, round(a[2] if len(a) > 2 else 7.0, 1))))
    for a, kw, XF in rec['tree']:
        x, y, s_ = a[:3]
        out.append(cyl((round(x, 2), round(y, 2)), round(1.0 * s_, 2), (-0.3, round(7.0 * s_, 1))))
    return out


R13_MATS = dict(R11_MAT, **R12_MAT)
R13_MATS.update(R13_MAT)

R13 = {
    # Szepczące Łąki, the Old Quarry v03 (meadows_diggings' landmark, 2026-12-26): the bowl cut in sectors (the overgrown
    # benches, the spring's fall into its basin, the great face over the adit, the bay with the covered treadwheel and its
    # sledge ramp, the kobolds' dens, the slide of rubble), the adit's lit mouth under its shingled canopy, the rails, the
    # stone yard, the overseer's hut, the foreman's court (the Elite) west of the way in. The origin is the floor at the
    # mouth line's middle (the horseshoe's centre at (0, 8)).
    'world_old_quarry_01': {
        'art': 'stare-wyrobisko/v03.glb', 'source': 'swiat.stare-wyrobisko v03', 'prefix': 'wyrob',
        'art_build': 'stare-wyrobisko/build_v03.py',
        'drop': ['world_old_quarry_01__ref'],
        'mats': dict(R13_MATS, **{
            'wap1': 'Limestone', 'wap2': 'Limestone', 'wap3': 'Limestone', 'wap_c': 'SmoothPlastic', 'zyla': 'Sandstone', 'zyla2': 'Sandstone', 'polka': 'Slate',
            'skala2': 'Slate', 'mokra': 'Slate', 'glab': 'Slate', 'kurz': 'Ground', 'zwir': 'Ground', 'zwir2': 'Ground', 'koleina': 'Ground',
            'kaluza': 'Glass', 'piana': 'SmoothPlastic', 'lata1': 'Fabric', 'lata2': 'Fabric', 'lata3': 'Fabric', 'lata4': 'Fabric'}),
        'transparent': {'wyrob_woda': 0.2, 'wyrob_woda3': 0.15, 'wyrob_kaluza': 0.2, 'wyrob_piana': 0.1},
        'shadowless': ['wyrob_woda', 'wyrob_piana', 'wyrob_woda3', 'wyrob_kaluza', 'wyrob_ogien', 'wyrob_okno', 'wyrob_koleina', 'wyrob_kurz',
                       'wyrob_zwir', 'wyrob_zwir2', 'wyrob_ziemia', 'wyrob_wap_c'],
        'lights': [light((5.7, 43.7, 4.5), 26, 1.8),                                       # deep in the adit
                   light((4.0, 29.4, 15.4), 18, 1.2, lamp=False),                          # its canopy's candles
                   light((-21.7, 34.5, 19.0), 22, 1.4)] + [                                # the wheelhouse
            lamp(p, 16, 1.2) for p in [(-1.4, 33.7, 8.5), (10.3, 32.4, 8.5), (-9.5, 34.0, 1.8), (16.6, 29.9, 1.8), (5.1, 42.1, 16.8),
                                       (-33.5, 25.4, 8.3), (37.5, 15.8, 8.1), (37.3, -22.1, 2.5), (-15.5, -31.7, 7.4), (15.7, -31.7, 7.4),
                                       (23.8, 2.8, 5.0)]] + [
            light((-59.9, -54.6, 3.8), 18, 1.4), light((-60.1, -46.8, 3.8), 18, 1.4)],     # the foreman's candles
        'fx': [{'kind': 'smoke', 'p': (39.6, -29.0, 14.8), 'color': '#8C8C8C'}],
        'collide_fn': quarry_collision,
    },
    # Mroczna Puszcza, the Cave Cliff (the Wolf Den's mouth, duskwood_den): a dark slate cliff curving round a rocky
    # forecourt like an amphitheatre (its crown ~58 over the mouth, the wings down to ~20), the cave's mouth 20 x 19.5
    # clear at its foot with the dark wet lining 12 deep (the den's passage carved on into the terrain). v02 (2026-12-24):
    # the rock over the mouth is a wolf's head, the mouth its maw; the clawed trunks at the way in, the Alpha's howling
    # ledge (west), the elk's bones and the menhir with the torn chains (east), the trampled earth. The origin is the
    # mouth's floor at the face's line (Data/Areas caves duskwood_den); the black veil at the lining's end is left out
    # (it would stand across the den's passage: WPISY).
    'world_cave_cliff_01': {
        'art': 'urwisko-jaskini/v02.glb', 'source': 'swiat.urwisko-jaskini v02', 'prefix': 'urwisko',
        'art_build': 'urwisko-jaskini/build.py',
        'drop': ['world_cave_cliff_01__ref', 'urwisko_mrok'],
        'mats': dict(R13_MATS, **{'skala_j': 'Slate', 'skala_k': 'Slate', 'martwe': 'Wood', 'martwe2': 'Wood', 'rana': 'Wood',
                                  'rdza': 'CorrodedMetal', 'sukno': 'Fabric', 'sukno2': 'Fabric', 'kiel': 'SmoothPlastic',
                                  'slepie': 'Neon', 'ksiezyc': 'Neon', 'ksiezyc2': 'Neon', 'ziemia': 'Ground', 'ziemia2': 'Ground',
                                  'zdzblo': 'Grass', 'zdzblo2': 'Grass'}),
        'transparent': {'urwisko_ksiezyc': 0.25, 'urwisko_ksiezyc2': 0.25},
        'shadowless': ['urwisko_slepie', 'urwisko_ksiezyc', 'urwisko_ksiezyc2', 'urwisko_ogien', 'urwisko_ziemia', 'urwisko_ziemia2',
                       'urwisko_zdzblo', 'urwisko_zdzblo2'],
        'lights': [light((-8.5, -9.5, 45.0), 22, 1.4, '#FFA94A', lamp=False),  # the eyes under the brow
                   light((8.5, -9.5, 45.0), 22, 1.4, '#FFA94A', lamp=False)] + [
            light(p, 16, 1.2, '#A9C8FF', lamp=False) for p in ((-18.6, -3.4, 3.0), (19.4, -2.6, 2.8), (-34.6, -27.0, 2.4),
                                                               (31.0, -13.6, 2.6), (39.0, -14.5, 2.8))] + [
            lamp((-26.0, -14.5, 3.9), 14, 1.2)],
        'collide_fn': cave_collision,
    },
    # Szepczące Łąki, the Meadow Farm (Bartosz's farmstead) v02 (2026-12-25): the worn yard with the timber-framed farmhouse
    # facing the way in (its gabled porch wing, thatch), the tall octagonal dovecote (the farm's landmark), the barn turned to
    # the yard with its arched doorway open, the granary on staddle stones, the well, the cart, the hens' and the pigs' pens;
    # an arch of roses over the path from the south between the ripe wheat and the mown meadow with its sheep; the vegetable
    # garden (west: the fence quest's plot, its north span broken), the hives, the orchard and the oak behind the house, the
    # raided turnip patch (north-west). The origin is the yard's middle, the path out at -Y.
    'world_meadow_farm_01': {
        'art': 'farma-lak/v02.glb', 'source': 'swiat.farma-lak v02', 'prefix': 'farma',
        'art_build': 'farma-lak/build.py',
        'drop': ['world_meadow_farm_01__ref'],
        'mats': dict(R13_MATS, **{
            'klepisko2': 'Ground', 'deski2': 'WoodPlanks', 'stodola3': 'WoodPlanks', 'drzwi2': 'WoodPlanks', 'gont2': 'RoofShingles',
            'gont3': 'RoofShingles', 'dach3': 'RoofShingles', 'k_cieply': 'Cobblestone', 'wnetrze2': 'WoodPlanks', 'beczka': 'WoodPlanks',
            'kapelusz': 'Fabric', 'plotno': 'Fabric', 'welna': 'Fabric', 'kura2': 'SmoothPlastic', 'pysk': 'SmoothPlastic', 'jablko': 'SmoothPlastic',
            'wiklina': 'Wood', 'zloto': 'Metal', 'worek2': 'Fabric', 'trawa3': 'Grass', 'k_dark': 'Cobblestone'}),
        'transparent': {'farma_woda': 0.2, 'farma_kaluza': 0.15},
        'shadowless': ['farma_ogien', 'farma_okno', 'farma_woda', 'farma_kaluza', 'farma_trawa3', 'farma_nac', 'farma_kwiat', 'farma_kwiat2',
                       'farma_kwiat3', 'farma_klepisko', 'farma_klepisko2', 'farma_sciezka', 'farma_gleba', 'farma_gleba2', 'farma_bloto',
                       'farma_stern', 'farma_stern2'],
        'lights': [lamp(p, 16, 1.2) for p in [(-6.4, -26.1, 5.7), (12.0, -26.1, 5.7), (-15.5, 9.5, 6.1), (23.6, 8.8, 6.1),
                                              (45.5, -4.2, 5.7)]] + [
            lamp((8.0, 17.3, 5.0), 18, 1.2),  # the two lanterns by the porch's steps
            lamp((-15.6, 15.6, 4.6), 12, 1.0),  # by the dovecote's door
            light((41.3, 9.3, 3.4), 18, 1.4, '#FFB060'),  # on the barn's threshing floor
            lamp((-21.0, 22.5, 39.4), 26, 1.4)],  # the dovecote's lantern turret
        'fx': [{'kind': 'smoke', 'p': (17.6, 31.7, 34.2)}],
        'collide_fn': lambda objs, spec: art_scene_solids(spec['art_build']),
    },
    # Szepczące Łąki, the Merchants' Waystation on the Kupiecki Trakt: the inn "Pod Złotym Kuflem" (stone ground floor,
    # jettied timber upper floor), the two covered merchants' wagons with their unloaded goods, the horse line and the
    # paddock, three striped stalls, the campfire ring with its log benches, the milestone, the signpost and the
    # lantern posts round the yard; the road runs along its -Y side (its kerb on the verge). The origin is the yard's
    # middle at the ground's level.
    'world_merchant_waystation_01': {
        'art': 'woz-kupiecki/v03.glb', 'source': 'swiat.woz-kupiecki v03', 'prefix': 'postoj',
        'art_build': 'woz-kupiecki/build.py',
        'drop': ['world_merchant_waystation_01__ref'],
        'mats': dict(R13_MATS, **dict({k + n: 'RoofShingles' for k in ('lupek', 'rdza', 'gont') for n in ('', '2', '3')}, **{
            'tynk_o': 'SmoothPlastic', 'tynk_z': 'SmoothPlastic', 'bruk': 'Cobblestone', 'bruk2': 'Cobblestone',
            'bruk3': 'Cobblestone', 'ziemia': 'Ground', 'dynia': 'SmoothPlastic', 'kwiat3': 'SmoothPlastic'})),
        'transparent': {'postoj_woda': 0.2},
        'shadowless': ['postoj_ogien', 'postoj_okno', 'postoj_wnetrze', 'postoj_plomien', 'postoj_plomien2',
                       'postoj_woda', 'postoj_piana', 'postoj_lina', 'postoj_ziemia', 'postoj_kwiat', 'postoj_kwiat2',
                       'postoj_kwiat3'],
        'lights': [fire((-4.0, 2.0, 3.2), 30, 1.6)] + [
            lamp(p, 16, 1.1) for p in [(-35.6, 28.6, 5.2), (-21.0, 33.9, 5.6), (-5.0, 33.9, 5.6), (36.7, -29.5, 6.9),
                                       (45.0, -4.5, 6.9), (-42.4, 0.6, 4.2)]] + [
            lamp(p, 18, 1.2) for p in [(-12.0, -45.8, 10.2), (14.0, -45.8, 10.2)]] + [
            lamp((x, y, 7.8), 18, 1.1) for (x, y) in [(-27.0, -43.5), (-20.0, -22.0), (14.0, -18.0), (-15.0, 14.0),
                                                      (15.5, 23.0), (-37.0, -9.6), (47.0, -21.0), (-36.0, 7.5)]],
        'fx': [{'kind': 'smoke', 'p': (-41.8, 40.9, 33.2)}],
        'collide_fn': waystation_collision,
    },
}

for _name, _spec in R13.items():
    if not ONLY or _name in ONLY:
        build_camp(_name, _spec)



# ------------------------------------------------------------------------------------------------ prepared models
# 2026-12-23: models wired before the owner rated them (Data/WorldModels `prepared`; docs/zespol/swiat/PRZYGOTOWANE.md),
# each between its own marks, one commit each, so any of them can be dropped alone. Their GLB and import note wait in
# art/zespol/swiat/<model>/import (--glb), not in do_importu, until accepted (tools/swiat/wydaj_przygotowane.py).
# First the readings of the art's own meshes that serve them (the ground's relief: ground_relief, above): the solids of its
# rocks (every connected piece's own heights over a grid: arches and caves stay open).
PREPARED = {}


def solid_boxes(objs, opts):
    """Boxes of the pieces `names` read over a grid of `step`: in every cell the heights each piece takes there (its
    lowest and highest face on the line; a piece open below: from its foot), heights nearer than `fuse` (a body does not
    fit between) joined; cells alike within `tol` merged into rectangles. `ground` (trees): only what stands `zmin` over
    it, its foot a stud in it; `keep_out` (x, y, lo, hi): cells left open (a path, a passage); `foot`: every piece
    under that height stands on the ground; `paths` ((points, half), ...): walked paths over the pieces (walk_path): what
    lies under one ends 1.5 below it, nothing stands on it."""
    step, tol = opts.get('step', 3.0), opts.get('tol', 1.5)
    trees = ray_trees(objs, opts['names'], opts.get('piece'))
    ground = opts.get('ground')
    if not trees:
        return []
    i0 = math.floor(min(t[1][0] for t in trees) / step)
    i1 = math.ceil(max(t[1][1] for t in trees) / step)
    j0 = math.floor(min(t[1][2] for t in trees) / step)
    j1 = math.ceil(max(t[1][3] for t in trees) / step)
    subs = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))
    layers = {}  # layer -> {(i, j): (lo, hi)}
    for j in range(j0, j1):
        for i in range(i0, i1):
            spans = []
            for tree, (x0, x1, y0, y1), zlo, _ in trees:
                if x1 < i * step or x0 > (i + 1) * step or y1 < j * step or y0 > (j + 1) * step:
                    continue
                los, his = [], []
                for u, v in subs:
                    x, y = (i + u) * step, (j + v) * step
                    a = tree.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))[0]
                    if a is None:
                        continue
                    b = tree.ray_cast(Vector((x, y, -60.0)), Vector((0, 0, 1)))[0]
                    his.append(a.z)
                    los.append(b.z if a.z - b.z > 0.05 else zlo)
                if len(his) >= 2:
                    spans.append([sum(los) / len(los), sum(his) / len(his)])
            if not spans:
                continue
            cx, cy = (i + 0.5) * step, (j + 0.5) * step
            base = (top_at(ground, cx, cy) if ground else None) or 0.0
            spans.sort()
            joined = []
            for lo, hi in spans:
                if lo < base + opts.get('foot', 3.0):
                    lo = base - 1.0
                if joined and lo - joined[-1][1] < opts.get('fuse', 5.0):
                    joined[-1][1] = max(joined[-1][1], hi)
                else:
                    joined.append([lo, hi])
            n = 0
            for lo, hi in joined:
                keep = opts.get('keep_out')
                for points, half in opts.get('paths', ()):
                    near = near_path(points, half + step * 0.6)(cx, cy)
                    if near and lo < near[1] + 6.0 and hi > near[1] - 1.5:
                        if hi < near[1] + 2.5 or near[0] < half + 0.3:
                            hi = near[1] - 1.5
                if hi < base + opts.get('zmin', 1.2) or (keep and keep(cx, cy, lo, hi)):
                    continue
                layers.setdefault(n, {})[i, j] = (lo, min(hi, opts.get('top', 999.0)))
                n += 1
    out = []
    for n in sorted(layers):
        left = dict(layers[n])
        for key in sorted(left, key=lambda k: (k[1], k[0])):
            if key not in left:
                continue
            i, j = key
            lo, hi = left[key]

            def alike(q):
                c = left.get(q)
                return c is not None and abs(c[0] - lo) < tol and abs(c[1] - hi) < tol
            w = 1
            while alike((i + w, j)):
                w += 1
            h = 1
            while all(alike((i + k, j + h)) for k in range(w)):
                h += 1
            cells = [left.pop((i + a, j + b)) for a in range(w) for b in range(h)]
            out.append(box((i * step, (i + w) * step), (j * step, (j + h) * step),
                           (round(sum(c[0] for c in cells) / len(cells), 1),
                            round(sum(c[1] for c in cells) / len(cells), 1))))
    return out


def walk_path(points, half, thick=1.5, landing=None):
    """A walked path (Blender (x, y, z) points) as ramps `thick` under its surface, `half` wide either side, with a round
    landing at every inner point (`landing`, default `half`)."""
    out = []
    for a, b in zip(points, points[1:]):
        lo, hi = (a, b) if a[2] <= b[2] else (b, a)
        if hi[2] - lo[2] < 0.1:
            out.append(seg_box(a, b, half, (round(hi[2] - thick, 2), round(hi[2], 2))))
        else:
            out.append(ramp_between(lo, hi, half, lo[2], hi[2], round(lo[2] - thick, 2)))
    for p in points[1:-1]:
        out.append(cyl((round(p[0], 2), round(p[1], 2)), landing or half, (round(p[2] - thick, 2), round(p[2], 2))))
    return out


def rail_boxes(objs, names, least=3.0, half=0.35, to_ground=0.0):
    """Fences: every long thin piece (a rail, a board: `least` studs or more along the ground) of the objects `names` as a
    box along it, from the ground level `to_ground` up to its top, so nobody walks or crawls through."""
    out = []
    for ob in objs:
        if not any(ob.name.startswith(n) for n in names):
            continue
        up = list(range(len(ob.data.vertices)))

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i
        at = {}
        for v in ob.data.vertices:
            key = tuple(round(c, 3) for c in v.co)
            up[root(v.index)] = root(at.setdefault(key, v.index))
        for e in ob.data.edges:
            up[root(e.vertices[0])] = root(e.vertices[1])
        parts = {}
        for v in ob.data.vertices:
            parts.setdefault(root(v.index), []).append(ob.matrix_world @ v.co)
        for vs in parts.values():
            a = max(vs, key=lambda q: (q.xy - vs[0].xy).length)
            b = max(vs, key=lambda q: (q.xy - a.xy).length)
            long = (a.xy - b.xy).length
            if long < least:
                continue
            d = (b.xy - a.xy) / long
            wide = max(abs((q.xy - a.xy).x * d.y - (q.xy - a.xy).y * d.x) for q in vs)
            top = max(q.z for q in vs)
            if wide < 1.2 and to_ground + 0.8 < top < to_ground + 9.0:
                out.append(seg_box((round(a.x, 1), round(a.y, 1)), (round(b.x, 1), round(b.y, 1)), half,
                                   (round(to_ground, 1), round(top, 1))))
    return out


def near_path(points, margin):
    """(distance, height) of the nearest point of a path within `margin` of a plan point, else None."""
    def f(x, y):
        best = None
        for a, b in zip(points, points[1:]):
            d = seg_dist(x, y, a, b)
            if d < margin and (best is None or d < best[0]):
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
                best = (d, a[2] + (b[2] - a[2]) * t)
        return best
    return f


# prepared: wilcze-legowisko
# Szepczące Łąki, the Wolves' Lair (meadows_wolfhills, 4-8, on Mill Vale): a tor of leaning fins in the Wolf Hills,
# three dens under tilted slabs, the Howling Rock reached by a natural ramp of rock beds, the spring and its pool, the lone
# pine on the crest, the pack's trodden plaza between grassy banks, two leaning stones as its gate. The origin is the
# plaza's bowl at the ground's level, the way in at -Y.
WOLF_MATS = {'drewno_j': 'WoodPlanks', 'siersc': 'Fabric', 'siersc2': 'Fabric', 'sloma2': 'Grass',
             'wygon': 'Grass', 'wygon2': 'Ground', 'oko': 'Neon', 'skala_j': 'Slate', 'skala_w': 'Slate'}


def wolf_collision(objs, spec):
    """The rocks as they stand (solid_boxes: the dens open under their slabs, their dark backs solid), the walk up the
    ramp and out on the Howling Rock (wilcze-legowisko/build_v03.py RAMP, LR, LT), the spruces' trunks, the fallen one."""
    grass = ray_trees(objs, ['legowisko_murawa'])
    up = [(50.0, -7.0, top_at(grass, 50.0, -7.0) + 0.1), (48.5, 9.0, 8.7), (38.5, 20.0, 14.5), (23.0, 23.0, 20.1),
          (8.0, 21.5, 24.7), (4.0, 22.0, 24.9)]
    rock = [(4.0, 22.0, 24.9), (-6.0, -0.5, 31.3)]
    names = ['legowisko_turnia', 'legowisko_skrzydla', 'legowisko_nory', 'legowisko_rampa', 'legowisko_skala_wycia',
             'legowisko_glazy']
    out = solid_boxes(objs, {'names': names, 'step': 3.0, 'tol': 2.0, 'ground': grass, 'zmin': 1.8,
                             'paths': ((up, 4.6), (rock, 4.6))})
    out += walk_path(up, 4.3) + walk_path(rock, 4.4)
    out.append(cyl((4.0, 22.0), 4.4, (23.2, 24.9)))
    out.append(box((0.0, 9.0), (26.0, 30.0), (0.0, 20.0)))  # the cleft behind the ramp's top: a pit without a way out
    out.append(box((-24.0, -20.0), (32.0, 36.0), (0.0, 9.5)))  # a slot between two blocks: its floor a jump under the rim
    # v02: the clefts between the higher fins behind the ramp
    out += [box((20.0, 32.0), (30.0, 36.0), (0.0, 18.0)), box((13.0, 20.0), (30.0, 35.0), (0.0, 18.0)),
            box((21.0, 25.0), (28.5, 31.0), (0.0, 16.0))]
    # v03: the pits round the split and the snapped fangs
    out += [box((9.5, 15.0), (26.6, 30.5), (0.0, 23.2)), box((23.0, 28.0), (44.0, 49.0), (0.0, 14.0)), box((21.0, 25.0), (27.4, 28.6), (0.0, 19.0)),
            box((-1.5, 4.5), (19.5, 26.0), (0.0, 9.5))]  # the last: the gap behind the skull's boulder
    for (x, y, h) in ((-55.5, -9.0, 9.0), (56.5, -16.0, 7.0), (-38.0, -38.5, 7.5), (29.0, -44.0, 8.0), (60.5, -3.0, 8.0),
                      (-60.5, 12.0, 8.0), (-22.5, -53.5, 8.0), (23.0, -52.5, 8.0)):
        z = top_at(grass, x, y) or 0.0
        out.append(cyl((x, y), 1.2, (round(z - 1.0, 1), round(z + h, 1))))
    # the leader's rock (LOOK): two steps, the slab, the leaning stone and the skull's boulder behind it
    lx, ly = 5.9, 10.8
    out += [box((lx - 4.5, lx - 0.4), (ly - 5.4, ly - 3.2), (-0.5, 1.2)), box((lx - 2.7, lx + 1.5), (ly - 4.2, ly - 1.6), (-0.5, 1.98)),
            box((lx - 3.7, lx + 2.7), (ly - 1.9, ly + 2.4), (-0.5, 2.76)), box((lx + 2.7, lx + 4.8), (ly - 1.7, ly + 2.0), (-0.5, 2.35)),
            cyl((lx - 2.0, ly + 4.0), 2.0, (-0.5, 6.2)), box((lx + 1.2, lx + 5.8), (ly + 1.4, ly + 3.6), (-0.5, 9.0))]
    a, b = (31.5, -22.5), (41.5, -25.5)
    za, zb = top_at(grass, *a), top_at(grass, *b)
    out.append(seg_box(a, b, 1.0, (round(min(za, zb) - 0.5, 1), round(max(za, zb) + 1.6, 1))))
    return out


PREPARED['world_wolf_den_01'] = {
    'art': 'wilcze-legowisko/v03.glb', 'source': 'swiat.wilcze-legowisko v03', 'prefix': 'legowisko',
    'art_build': 'wilcze-legowisko/build_v03.py',
    'drop': ['world_wolf_den_01__ref'],
    'mats': dict(R13_MATS, **WOLF_MATS),
    'relief': {'names': ['legowisko_murawa'], 'least': -2.0},
    'transparent': {'legowisko_woda': 0.2, 'legowisko_woda2': 0.35, 'legowisko_woda3': 0.3},
    'shadowless': ['legowisko_woda', 'legowisko_woda2', 'legowisko_woda3', 'legowisko_oko'],
    'collide_fn': wolf_collision,
}
# (end wilcze-legowisko)


# prepared: matecznik-niedzwiedzi
# Szepczące Łąki, the Bears' Ravine (meadows_bearridge, 16-20): grey cliffs in a horseshoe round the green bowl, the
# waterfall, the bears' den under its overhang, the mossy arch over the Moss Cave's real mouth, the honey oak, clawed
# trunks, the fallen spruce over the stream. The origin is the bowl's floor, the way in at -Y. Its own floor and water stay
# out (the terrain has the bowl, the pond and the stream), and so does the black veil: the cave's passage runs on there.
BEAR_MATS = {'drewno_j': 'WoodPlanks', 'huba': 'SmoothPlastic', 'jagoda': 'SmoothPlastic', 'jagoda2': 'SmoothPlastic',
             'kora_s': 'Wood', 'liscie3': 'Grass', 'miod': 'Glass', 'miod2': 'Glass', 'plaster': 'SmoothPlastic',
             'plaster2': 'SmoothPlastic', 'prochno': 'SmoothPlastic', 'woda_p': 'Glass', 'dno': 'Slate'}


def bear_passage(x, y, lo, hi):
    """The Moss Cave's passage (matecznik-niedzwiedzi/build.py CAVE: the mouth at (30, 29), 45 degrees into the rock, 20 x
    19.5 clear) from before the arch to past the model's lining: no collision in it."""
    s, d = (x - 30.0 - (y - 29.0)) * 0.7071, (x - 30.0 + y - 29.0) * 0.7071
    return abs(s) < 11.5 and -14.0 < d < 32.0 and lo < 17.0


def bear_collision(objs, spec):
    """The cliffs, the den's rock and the arch as they stand (solid_boxes), the honey oak, the clawed trunks and the
    floor's spruces as cylinders, the fallen spruce, the logs and the bigger boulders."""
    out = solid_boxes(objs, {'names': ['jar_klif', 'jar_korona', 'jar_gawra', 'jar_jaskinia'], 'step': 3.0, 'tol': 3.0,
                             'zmin': 1.5, 'keep_out': bear_passage})
    out += solid_boxes(objs, {'names': ['jar_glazy'], 'step': 2.0, 'tol': 1.0, 'zmin': 1.4, 'keep_out': bear_passage})
    out.append(box((42.0, 45.0), (-12.0, -9.0), (12.0, 22.0)))  # a slot between two ledges: a pit without a way out
    out.append(cyl((35.5, -11.0), 4.4, (-1.0, 21.0)))
    out += [cyl(p, 1.5, (-1.0, h)) for p, h in (((-23.5, -60.0), 9.9), ((31.0, -28.5), 9.3), ((18.5, 27.0), 8.1),
                                                 ((-44.0, 9.5), 8.7))]
    out += [cyl(p, 0.9, (-1.0, 9.0)) for p in ((-47.5, -42.0), (-48.0, -8.0), (40.0, 6.0), (41.0, -21.0))]
    out.append(seg_box((-46.0, -30.5), (-19.8, -24.0), 1.1, (1.6, 3.8)))  # the fallen spruce over the stream
    out.append(seg_box((24.8, -44.0), (34.6, -31.6), 1.0, (-0.5, 2.1)))
    out.append(seg_box((-17.4, 28.8), (-11.4, 34.2), 0.9, (-0.5, 1.8)))
    out += [cyl((14.0, 35.5), 1.7, (-0.5, 1.4)), cyl((-41.5, -50.5), 1.8, (-0.5, 1.6))]
    return out


PREPARED['world_bear_ravine_01'] = {
    'art': 'matecznik-niedzwiedzi/v01.glb', 'source': 'swiat.matecznik-niedzwiedzi v01', 'prefix': 'jar',
    'drop': ['world_bear_ravine_01__ref', 'jar_mrok', 'jar_dno', 'jar_woda'],
    'mats': dict(R13_MATS, **BEAR_MATS),
    'transparent': {'jar_woda': 0.35, 'jar_woda_p': 0.35, 'jar_woda_j': 0.4, 'jar_piana': 0.2, 'jar_miod': 0.1},
    'shadowless': ['jar_woda', 'jar_woda_p', 'jar_woda_j', 'jar_piana', 'jar_miod', 'jar_miod2'],
    'lights': [light((-1.0, 40.0, 8.0), 16, 0.8, '#FFE0B0', lamp=False),
               light((0.0, 50.0, 7.0), 16, 0.8, '#FFE0B0', lamp=False),
               light((31.0, -13.0, 8.5), 12, 0.8, '#FFC060', lamp=False)],
    'collide_fn': bear_collision,
}
# (end matecznik-niedzwiedzi)

# prepared: ropuszy-mokradel
# Szepczące Łąki, the Toads' Mire (meadows_toadmire, 4-8): the horseshoe pond round the toads' trodden island, the hollow
# stump with the Toad King's hall in it, its roots and the bracket steps up to its broken rim, the giant lily pads to jump
# on, the crooked boardwalk, four willows, the giant toadstools at the way in, the toad catcher's punt. The origin is the
# ground's level (the pond's water on -1, the lake's own), the way in at -Y.
TOAD_MATS = {'belka': 'WoodPlanks', 'deska': 'WoodPlanks', 'deska2': 'WoodPlanks', 'drewno_w': 'Wood', 'drewno_w2': 'Wood',
             'huba': 'SmoothPlastic', 'huba2': 'SmoothPlastic', 'kapelusz': 'SmoothPlastic', 'kapelusz2': 'SmoothPlastic',
             'kora_c': 'Wood', 'krem': 'SmoothPlastic', 'kropka': 'SmoothPlastic', 'lisc_s': 'SmoothPlastic',
             'lisc_w': 'SmoothPlastic', 'lisc_w2': 'SmoothPlastic', 'lisc_z': 'SmoothPlastic', 'platek_b': 'SmoothPlastic',
             'platek_r': 'SmoothPlastic', 'skrzek': 'Glass', 'slom': 'Wood', 'srodek': 'SmoothPlastic', 'swiecik': 'Neon',
             'swiecik2': 'Neon', 'swietlik': 'Neon', 'trzon': 'SmoothPlastic', 'wierzba': 'Wood', 'wierzba2': 'Wood',
             'wit': 'Grass', 'wit2': 'Grass', 'wit3': 'Grass', 'wygon': 'Ground', 'dno': 'Ground', 'skraj': 'Grass',
             'bloto': 'Mud', 'bloto2': 'Mud', 'bloto3': 'Mud', 'bloto_c': 'Mud', 'woda3': 'Glass', 'kaluza': 'Glass',
             'rzesa': 'Grass', 'rzesa2': 'Grass', 'ikra': 'Neon', 'skora': 'Slate', 'skora2': 'Slate', 'skora_c': 'Slate',
             'gardlo': 'Slate', 'paszcza': 'Slate', 'bursztyn': 'SmoothPlastic', 'zrenica': 'SmoothPlastic', 'belka2': 'Wood',
             'sucha': 'Grass', 'kapelusz_r': 'SmoothPlastic', 'kapelusz_r2': 'SmoothPlastic', 'osc': 'SmoothPlastic',
             'muszla': 'SmoothPlastic', 'muszla2': 'SmoothPlastic', 'skrzydlo': 'SmoothPlastic', 'chityna': 'SmoothPlastic',
             'chityna2': 'SmoothPlastic', 'wiklina': 'Wood', 'wiklina2': 'Wood', 'skora_z': 'Fabric', 'skora_z2': 'Fabric',
             'skora_z3': 'Fabric', 'sloj': 'Glass', 'skala_c': 'Slate', 'mech': 'Grass', 'mech2': 'Grass',
             'skora_m': 'SmoothPlastic', 'gardlo_c': 'Slate', 'suche': 'Wood', 'suche2': 'Wood', 'suche_c': 'Wood'}
# ropuszy-mokradel/build_v03.py PADS and BRIDGE
TOAD_PADS = [(-3.5, -3.6, 4.6), (4.2, 3.6, 4.2), (-6.2, 6.6, 5.6), (-17.0, 1.5, 5.0), (-28.5, 6.5, 6.0),
             (-36.0, -8.5, 4.6), (-38.0, 17.0, 5.0), (-26.0, 24.0, 4.4), (-41.0, -23.5, 4.8), (14.2, -0.6, 3.8),
             (31.0, -7.0, 5.2), (36.5, -27.0, 4.6), (37.0, 23.5, 5.4), (46.5, -17.0, 4.0), (27.0, 17.8, 4.0)]
TOAD_BRIDGE = [(14.2, -19.0), (22.5, -14.0), (32.5, -18.5), (41.0, -10.5), (37.5, 1.0), (28.5, 4.5), (20.5, 5.6),
               (13.0, 7.6), (7.5, 13.0)]


def catmull_points(pts, step):
    """The art's own curve through plan points (build.py catmull), a point every `step` studs or so."""
    P = [Vector((p[0], p[1])) for p in pts]
    E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(E) - 2):
        m = max(2, int((E[i + 1] - E[i]).length / step))
        for k in range(m):
            t = k / m
            a, b, c, d = E[i - 1], E[i], E[i + 1], E[i + 2]
            q = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            out.append((round(q.x, 2), round(q.y, 2)))
    return out + [pts[-1]]


# build_v03.py snarers(): plan middle, half sizes, top, turn: the lean-to's back, the net rack, the cages, the log, the barrel,
# the dead willow's trunk (it leans over the lean-to), its cages, the net's fan
TOAD_GEAR = [(73.8, -51.3, 5.0, 1.8, 4.0, 87), (68.7, -38.8, 5.0, 0.9, 5.5, 121), (59.5, -31.8, 3.6, 1.9, 4.6, -30),
             (52.8, -30.2, 1.6, 1.6, 2.0, None), (46.0, -29.4, 3.4, 0.8, 1.6, 11), (50.9, -28.6, 1.0, 1.0, 2.0, None),
             (68.9, -65.5, 2.0, 2.0, 7.0, 50), (72.0, -61.2, 3.2, 1.6, 2.6, 17), (62.7, -69.2, 4.2, 0.7, 3.0, 51)]
# the stone toads at the way in: middle, radius, top
TOAD_STONES = [(-20.4, -50.0, 5.4, 6.0), (20.3, -52.8, 4.4, 4.6)]


def toad_gape(x, y, lo, hi):
    """The great toad's gape and the hall's doorway behind it (build_v03.py toad_arch)."""
    return lo < 5.0 and abs(x - 2.0) < 10.6 and y > 5.0


def toad_collision(objs, spec):
    """The stone toad's head with its gape open into the hall and its forelegs, the hollow stump as it stands (its hall and doorway open), its roots, the ramp along the right-hand root's back and
    the seven brackets as steps, the pads and the boardwalk as floors, the willows', the toadstools' and the rocks'
    trunks, the punt, the king's seat."""
    grass = ray_trees(objs, ['mokradel_murawa'])
    root = [(31.4, 31.4, 0.3), (28.5, 30.9, 2.9), (25.0, 30.4, 4.8), (20.0, 30.4, 7.2), (16.6, 29.6, 9.0)]
    out = solid_boxes(objs, {'names': ['mokradel_pien'], 'step': 2.0, 'tol': 2.0, 'zmin': 1.6, 'foot': 4.0,
                             'ground': grass})
    head = solid_boxes(objs, {'names': ['mokradel_glowa'], 'step': 2.0, 'tol': 1.6, 'zmin': 1.0, 'foot': 1.6, 'fuse': 4.0,
                              'ground': grass, 'keep_out': toad_gape})
    out += [dict(b, z=(-3.2, b['z'][1])) if b['z'][0] < 1.0 else b for b in head]  # (its forelegs down to the pond's bed)
    out += solid_boxes(objs, {'names': ['mokradel_korzenie'], 'step': 2.0, 'tol': 1.5, 'zmin': 1.0, 'foot': 4.0,
                              'ground': grass, 'paths': ((root, 1.3),)})
    out += walk_path(root, 1.4)
    for _, (x0, x1, y0, y1), lo, hi in ray_trees(objs, ['mokradel_huby']):
        if hi - lo < 0.5 and min(x1 - x0, y1 - y0) > 4.5 and hi > 9.0:  # a bracket's cap (its rim and foot under it)
            out.append(cyl((round((x0 + x1) / 2, 1), round((y0 + y1) / 2, 1)), round(min(x1 - x0, y1 - y0) / 2, 1),
                           (round(hi - 0.9, 1), round(hi, 1))))
    out += [cyl((x, y), round(r - 0.2, 1), (-1.0, -0.6)) for x, y, r in TOAD_PADS]
    deck = ray_trees(objs, ['mokradel_kladka'])
    line = catmull_points(TOAD_BRIDGE, 4.0)
    tops = [[z for z in (top_at(deck, x + a, y + b, 2.4) for a in (-0.7, 0, 0.7) for b in (-0.7, 0, 0.7)) if z]
            for x, y in line]
    walk = [(p[0], p[1], round(sorted(t)[len(t) // 2], 2)) for p, t in zip(line, tops) if t]
    out += walk_path(walk, 2.1, thick=0.6)
    out += [cyl((x, y), r, (-2.5, h)) for x, y, r, h in ((-51.0, 9.0, 2.7, 12.0), (50.5, 8.5, 2.6, 12.0),
                                                         (-47.5, -36.0, 2.2, 9.0), (31.0, 47.0, 2.6, 12.0))]
    out += [cyl((x, y), r, (-1.0, h)) for x, y, r, h in (
        (29.4, -58.2, 0.9, 6.0), (-35.0, -44.6, 1.0, 7.0), (-13.0, 53.0, 1.0, 8.0), (-57.0, -12.0, 1.0, 5.5),
        (47.5, 30.5, 1.2, 7.0))]
    out += [cyl((x, y), r, (-1.0, h)) for x, y, r, h in TOAD_STONES]
    out += solid_boxes(objs, {'names': ['mokradel_glazy'], 'step': 3.0, 'tol': 2.5, 'zmin': 1.6, 'ground': grass})
    out.append(seg_box((-30.3, -17.9), (-23.4, -7.8), 1.9, (-2.0, 0.3)))
    out += [box((-1.8, 6.4), (33.2, 37.2), (0.0, 2.8)), box((-1.8, 6.4), (35.6, 38.0), (2.8, 6.0))]
    # the snarers' gear round the Elite's wallow (TOAD_GEAR)
    out += [box((x - a, x + a), (y - b, y + b), (-0.8, h), yaw) for x, y, a, b, h, yaw in TOAD_GEAR]
    return out


PREPARED['world_toad_mire_01'] = {
    'art': 'ropuszy-mokradel/v03.glb', 'source': 'swiat.ropuszy-mokradel v03', 'prefix': 'mokradel',
    'art_build': 'ropuszy-mokradel/build_v03.py',
    'drop': ['world_toad_mire_01__ref'],
    'mats': dict(R13_MATS, **TOAD_MATS),
    'relief': {'names': ['mokradel_murawa'], 'least': -2.9, 'bed': -2.4, 'down': 0.0},
    'transparent': {'mokradel_woda': 0.18, 'mokradel_woda2': 0.25, 'mokradel_woda3': 0.12, 'mokradel_skrzek': 0.35,
                    'mokradel_kaluza': 0.15, 'mokradel_skrzydlo': 0.3},
    'shadowless': ['mokradel_woda', 'mokradel_woda2', 'mokradel_woda3', 'mokradel_kaluza', 'mokradel_rzesa',
                   'mokradel_rzesa2', 'mokradel_bloto_c', 'mokradel_skrzek', 'mokradel_ikra', 'mokradel_swiecik',
                   'mokradel_swiecik2', 'mokradel_ogien', 'mokradel_swietlik'],
    'lights': [lamp(p, 18, 1.2) for p in ((15.9, -22.8, 7.6), (39.4, -15.1, 8.7), (31.8, 7.7, 8.3), (-30.0, -17.4, 5.6),
                                          (70.1, -45.3, 6.9))] + [
        light((2.0, 30.0, 6.5), 22, 1.6, '#B4E08C', lamp=False)],
    'collide_fn': toad_collision,
}
# (end ropuszy-mokradel)

# prepared: debowy-las
# Szepczące Łąki, the Old Oakwood (meadows_oldforest, 6-11): the Grandfather Oak with the arch through its trunk and the
# brackets up its flank to the owl's hole, the horseshoe of seven mossy knolls walked all along their tops (roots, earth
# ridges, a log over the outflow), the boars' wallow with its brook, their den under the torn-up root plate, the
# forester's forgotten woodpile. The origin is the glade's level, the way in at -Y.
DAB_MATS = {'drewno_j': 'WoodPlanks', 'dziupla': 'Wood', 'prochno': 'Wood', 'kora_j': 'Wood', 'kora_z': 'Wood',
            'korzen2': 'Wood', 'dzwonek': 'SmoothPlastic', 'dzwonek2': 'SmoothPlastic', 'huba': 'SmoothPlastic',
            'huba2': 'SmoothPlastic', 'lisc_d': 'Grass', 'lisc_j': 'Grass', 'zloty': 'Grass', 'zloty2': 'Grass',
            'miseczka': 'Wood', 'zoladz': 'SmoothPlastic', 'sciolka': 'Grass', 'sciezka': 'Ground', 'sciezka2': 'Ground',
            'skraj': 'Grass', 'woda_b': 'Glass', 'otarte': 'Wood', 'sloma': 'Grass', 'sloma2': 'Grass',
            'szczecina': 'SmoothPlastic', 'kiel': 'Limestone', 'zywica': 'SmoothPlastic', 'dzik1': 'Slate',
            'dzik2': 'Slate', 'dzik3': 'Slate', 'szpara': 'Slate', 'slad': 'Ground', 'slad_m': 'Mud',
            'slad_b': 'Mud', 'skala2': 'Slate', 'skala3': 'Slate'}
# debowy-las/build.py WAYS: the walked roots, earth ridges (the terrain's own) and logs: half width, points
DAB_ROOTS = [(2.4, [(-14, -47.8, -0.8), (-17, -47, 0.3), (-26, -45, 4.0), (-33, -42, 7.2), (-41, -38, 9.4)]),
             (2.5, [(-49, 15, 17.4), (-46, 24, 20.8), (-41, 33, 23.6), (-35, 41, 25.4)]),
             (2.5, [(-26, 47, 25.4), (-17, 51, 28.6), (-8, 53, 30.6), (2, 53, 31.4)]),
             (2.5, [(13, 52, 31.4), (22, 49, 28.0), (30, 45, 23.6), (38, 41, 20.4)]),
             (2.2, [(57, 4.2, 11.5), (54.2, -34.6, 11.5)]),
             (2.1, [(48.4, -40.5, 12.3), (46, -41, 11.3), (20, -47, 0.4)])]
DAB_EARTH = [(3.4, [(-49, -29, 9.0), (-54, -14, 13.0), (-53, 2, 17.0)]),
             (3.4, [(49, 32, 20.0), (56, 20, 15.0), (57, 7, 11.0)])]


def dab_open(x, y, lo, hi):
    """The arch through the Grandfather Oak and the den's hollow with its mouth (its curtain of rootlets let through)."""
    c, s = math.cos(-0.35), math.sin(-0.35)
    u, v = (x + 34.0) * c + (y + 11.0) * s, (y + 11.0) * c - (x + 34.0) * s
    return lo < 5.0 and (abs(x + 2.0) < 4.6 and 2.0 < y < 40.0 or abs(v) < 3.6 and -7.0 < u < 9.0)


def dab_cap(x, y, _g=[]):
    """The terrain kept under the drawn floor where, between the relief's points, it stood out of it: in the fall's niche
    and by its pool, on the slopes behind the arch and over the wallow (there the lowest floor round the point), on its far bank."""
    if not _g:
        _g.append(art_namespace('debowy-las/build_v02.py')['ground_z'])
    if (37.0 < x < 50.0 and 18.0 < y < 34.0 or -15.0 < x < 13.0 and 33.0 < y < 45.0 or -29.0 < x < -17.0 and 30.0 < y < 41.0
            or 46.0 < x < 54.0 and 0.0 < y < 9.0):
        return round(max(-2.2, min(_g[0](x + r * math.cos(k * math.pi / 4), y + r * math.sin(k * math.pi / 4))
                                   for r in (0.0, 1.4, 2.8) for k in range(8))), 2)
    return round(_g[0](x, y) - 0.9, 2) if 41.0 < x < 53.0 and -8.0 < y < 7.0 else None


def dab_collision(objs, spec):
    """The knolls' cliffs, the great trunk with its roots and the den as they stand (solid_boxes: arch and hollow open),
    the walked roots and logs, the climb up the right-hand root and the nine brackets, the trunks, the woodpile."""
    ns = art_namespace('debowy-las/build_v02.py')
    grass = ray_trees(objs, ['dab_grunt_p', 'dab_grunt_t'])
    climb = [(23.0, 27.0, 0.4), (20.0, 25.0, 3.2), (17.0, 23.6, 4.3), (14.0, 21.8, 5.9), (11.6, 20.6, 7.4)]
    paths = tuple((p, h) for h, p in DAB_ROOTS + DAB_EARTH)
    out = solid_boxes(objs, {'names': ['dab_klify_l', 'dab_klify_p', 'dab_klify_t'], 'step': 3.0, 'tol': 3.0, 'zmin': 1.6,
                             'foot': 6.0, 'ground': grass, 'paths': paths})
    out += solid_boxes(objs, {'names': ['dab_glazy'], 'step': 2.0, 'tol': 1.0, 'zmin': 1.2, 'ground': grass, 'paths': paths})
    out += solid_boxes(objs, {'names': ['dab_dziadek'], 'step': 2.0, 'tol': 2.0, 'zmin': 1.5, 'foot': 4.0, 'ground': grass,
                              'keep_out': dab_open})
    out += solid_boxes(objs, {'names': ['dab_korzenie'], 'step': 2.0, 'tol': 1.5, 'zmin': 1.2, 'foot': 4.0, 'ground': grass,
                              'keep_out': dab_open, 'paths': ((climb, 1.6),)})
    out += solid_boxes(objs, {'names': ['dab_nora'], 'step': 2.0, 'tol': 2.0, 'zmin': 1.5, 'foot': 3.0, 'ground': grass,
                              'keep_out': dab_open})
    for half, points in DAB_ROOTS + DAB_EARTH:
        out += walk_path(points, half)
    out += walk_path(climb, 1.6)
    # the knolls' flat tops (KN: a terrain voxel rounds their edges off)
    out += [cyl((x, y), r, (h - 3.0, h)) for x, y, r, h in (
        (-47, -37, 9.3, 9.0), (-51, 9, 9.8, 17.0), (-33, 46, 9.8, 25.0), (7, 53, 9.3, 31.0), (43, 39, 10.3, 20.0),
        (52, -40, 9.3, 11.0), (57, 5, 5.3, 11.0))]
    for _, (x0, x1, y0, y1), lo, hi in ray_trees(objs, ['dab_huby']):
        if max(x1 - x0, y1 - y0) > 3.7 and hi - lo > 0.5:  # the nine big brackets (their light rims are flat)
            out.append(cyl((round((x0 + x1) / 2, 1), round((y0 + y1) / 2, 1)), round(min(x1 - x0, y1 - y0) / 2 + 0.2, 1),
                           (round(hi - 0.9, 1), round(hi, 1))))
    out += [cyl((x, y), 2.3, (z - 1.0, z + h)) for x, y, z, h in (
        (-51.7, -40.7, 9.0, 16.0), (-56.6, 11.2, 17.0, 17.0), (-36.4, 51.6, 25.0, 16.0), (8.4, 58.9, 31.0, 16.0),
        (47.1, 43.0, 20.0, 18.0), (55.5, -44.0, 11.0, 15.0))]
    out += [cyl((x, y), r, (-1.0, h)) for x, y, r, h in ((19.5, -36.5, 1.7, 9.5), (-19.0, -38.0, 1.6, 7.7),
                                                         (-22.0, -1.5, 1.5, 6.0))]
    # the wallow and its banks, where the terrain's coarse voxels lie well under the drawn mud: a floor in small steps
    low, inside, side = ns['ground_z'], ns['wallow_e'], 2.5
    tops = {}
    for i in range(6, 23):
        for j in range(-11, 5):
            x, y = (i + 0.5) * side, (j + 0.5) * side
            if inside(x, y) < (1.5 if x > 41.0 else 0.85):
                z = min(low(x + a * side / 2, y + b * side / 2) for a in (-1, 0, 1) for b in (-1, 0, 1)) - 0.1
                if z < 5.0:
                    tops[i, j] = max(-1.7, round(math.floor(z / 0.5) * 0.5, 1))
    while tops:                                           # equal neighbours joined
        i, j = min(tops)
        z, w, h = tops[i, j], 1, 1
        while tops.get((i, j + h)) == z:
            h += 1
        while all(tops.get((i + w, j + k)) == z for k in range(h)):
            w += 1
        for a in range(w):
            for k in range(h):
                del tops[i + a, j + k]
        out.append(box((i * side, (i + w) * side), (j * side, (j + h) * side), (-4.0, z)))
    out += [box(x, (-5.2, -2.8), (-4.0, z)) for x, z in (((50.4, 51.5), -0.2), ((51.5, 52.5), 0.8), ((52.5, 54.0), 1.7))]
    out.append(box((46.5, 51.0), (6.0, 9.0), (-3.0, 3.5)))  # the rock's foot east of the brook
    out += [cyl((x, y), r, (-3.0, -0.75)) for x, y, r in ((28.5, -14.0, 2.6), (39.5, -6.5, 2.2), (33.5, -4.0, 1.6), (37.5, -17.0, 1.9))]
    # the Stone Boar with its tusks and the slab it stands on
    out += solid_boxes(objs, {'names': ['dab_dzik'], 'step': 1.5, 'tol': 1.2, 'zmin': 1.2, 'foot': 3.0, 'ground': grass})
    out.append(seg_box((28.4, 6.8), (34.1, 14.7), 4.6, (-2.6, 0.6)))
    out += solid_boxes(objs, {'names': ['dab_drwal'], 'step': 1.5, 'tol': 1.0, 'zmin': 1.2, 'ground': grass})
    # clefts between the cliff blocks nobody would climb out of
    out += [box(x, y, (z - 12.0, z)) for x, y, z in (
        ((29.0, 33.0), (46.4, 51.0), 19.0), ((-14.6, -11.4), (45.5, 48.6), 13.0), ((-21.6, -17.6), (53.6, 57.6), 14.0),
        ((-42.5, -40.4), (33.6, 38.4), 22.6), ((-12.6, -9.6), (41.6, 45.0), 9.5),
        ((30.4, 33.8), (33.2, 35.8), 17.6), ((15.4, 18.6), (54.4, 57.0), 28.0))]
    # the den's trunk running back on to the second oak's knoll
    c, s = math.cos(-0.35), math.sin(-0.35)
    out += walk_path([(-34 - 2 * c, -11 - 2 * s, 11.4), (-33 - 23 * c, -10 - 23 * s, 13.2)], 2.3, thick=3.0)
    return out


PREPARED['world_old_oakwood_01'] = {
    'art': 'debowy-las/v02.glb', 'source': 'swiat.debowy-las v02', 'prefix': 'dab',
    'drop': ['world_old_oakwood_01__ref'],
    'mats': dict(R13_MATS, **DAB_MATS),
    'relief': {'names': ['dab_grunt_p', 'dab_grunt_t'], 'least': -3.4, 'cap': dab_cap},
    'transparent': {'dab_woda': 0.25, 'dab_woda_b': 0.1, 'dab_piana': 0.2},
    'shadowless': ['dab_woda', 'dab_woda_b', 'dab_piana', 'dab_ogien', 'dab_slad', 'dab_slad_m', 'dab_slad_b', 'dab_szpara'],
    'lights': [light((20.4, -61.4, 4.5), 18, 1.2, '#FF9E4D')],
    'collide_fn': dab_collision,
}
# (end debowy-las)

# prepared: polana-krolikow
# Szepczące Łąki, the Rabbits' Glade (meadows_rabbitfields, 1-4, the game's first hunting ground): the burrow hill with its
# path winding twice round it up to the cherry on the crest, the great burrow at its foot open to walk in, the plundered
# garden with the gaps in its fence, the spring and its brook with stepping stones, the forgotten picnic, three lesser
# mounds, birches. The origin is the glade's level, the way in at -Y. The lesser mounds are the terrain's (Geo.relief),
# the hill is the collision's.
KROLIK_MATS = {'brzoza2': 'Wood', 'chaber': 'SmoothPlastic', 'jaskier': 'SmoothPlastic', 'platek': 'SmoothPlastic',
               'srodek': 'SmoothPlastic', 'kon_k': 'SmoothPlastic', 'kon_k2': 'SmoothPlastic', 'drewno_j': 'WoodPlanks',
               'gleb': 'Ground', 'grzadka': 'Ground', 'nora': 'Ground', 'nora2': 'Ground', 'gliniany': 'SmoothPlastic',
               'kapusta3': 'SmoothPlastic', 'marchew2': 'SmoothPlastic', 'nac2': 'Grass', 'koc_k': 'Fabric',
               'koc_n': 'Fabric', 'korzen2': 'Wood', 'lisc_d': 'Grass', 'lisc_j': 'Grass', 'trawa_j': 'Grass',
               'plot': 'WoodPlanks', 'plot2': 'WoodPlanks', 'udept': 'Grass', 'udept2': 'Ground',
               'marchew_j': 'SmoothPlastic', 'skala_m': 'Slate', 'woda_j': 'Glass', 'korona': 'Wood', 'korona2': 'Wood'}
# polana-krolikow/build_v02.py: the hill's middle, its path (HX, HY, SY, A0, RHO0, PITCH, HW, TURN), the great burrow's rings
# (depth, half width, height)
KROLIK_RINGS = [(-1.0, 6.1, 11.2), (2.5, 5.7, 10.4), (6.5, 7.6, 11.6), (12.0, 8.6, 12.2), (17.0, 7.2, 10.2),
                (20.5, 3.6, 5.6)]
KROLIK_STONES = [(22.5, -9.0, 2.6), (26.0, -11.0, 1.5), (-19.0, -7.5, 2.2), (-54.2, -10.6, 2.4), (-59.0, -30.5, 2.8),
                 (62.8, 14.5, 1.9), (37.0, 29.5, 1.5), (-12.0, -61.0, 2.0), (12.5, -60.5, 1.6),
                 (30.0, 58.0, 2.6), (-37.0, 58.0, 2.2), (63.5, 29.0, 1.9), (-61.0, 28.0, 2.4), (24.0, -58.0, 2.1),
                 (-20.5, -10.5, 1.2)]


def krolik_hill(phi, rho):
    """The plan point `rho` from the hill's middle, `phi` degrees along the winding path."""
    a = math.radians(phi - 62.0)
    k = rho * (1 + 0.028 * math.sin(3 * a + 0.5) + 0.02 * math.sin(5 * a + 2))
    return -2.0 + k * math.cos(a), 26.0 + k * 0.85 * math.sin(a)


def krolik_bank(ns, kind, phi, run):
    """A point of a bank between the path's turns (polana-krolikow/build_v03.py bank with its swells and hollows): kind 0 the
    meadow up to the path (phi 0..360), 1 the path up to its next turn (0..360), 2 the path up to the crest (360..720);
    `run` 0 its foot, 1 its head. Over the path a swell overhangs: the wedge keeps to the plain bank or behind it."""
    t = {0.0: 0.0, 0.36: 0.5, 1.0: 1.0}[run]
    p = ns['bank'](kind, phi, t)
    if kind and run == 0.36:
        (r0, z0), (r1, z1) = ns['bank_ends'](kind, phi)
        q = ns['hp'](phi, r0 + (r1 - r0) * 0.36, z0 + (z1 - z0) * 0.66)
        if math.hypot(p.x + 2.0, (p.y - 26.0) / 0.85) > math.hypot(q.x + 2.0, (q.y - 26.0) / 0.85):
            p = q
    (_, z0), (_, z1) = ns['bank_ends'](kind, phi)
    return p.x, p.y, z0 + (z1 - z0) * {0.0: 0.0, 0.36: 0.66, 1.0: 1.0}[run]


def krolik_collision(objs, spec):
    """The winding path as ramps, the banks between its turns as two wedges every 15 degrees (their cushions' profile), the
    crest, the great burrow's walls and vault (the burrow open), the fence with its gaps, the garden's beds, carrots and
    cabbages, the stepping stones, the boulders, the trunks, the carrots' store."""
    ns = art_namespace(spec['art_build'])
    grass = ray_trees(objs, ['krolik_grunt_p', 'krolik_grunt_t'])
    path = []
    for k in range(49):
        x, y = krolik_hill(15.0 * k, 39.0 - 13.6 * 15.0 * k / 360)
        path.append((round(x, 2), round(y, 2), round(21.0 * 15.0 * k / 360 - (0.15 if 0 < k < 48 else 0.0), 2)))

    def under(phi):
        """How far down the hill is solid at `phi`: to the ground, over the great burrow only to its vault."""
        return 17.0 if 308.0 < phi % 360 < 360.0 and phi > 308.0 else -1.0
    out = []
    for k, (a, b) in enumerate(zip(path, path[1:])):
        out.append(ramp_between(a, b, 3.4, a[2], b[2], under(15.0 * k + 7.5)))
        out.append(cyl(b[:2], 3.4, (max(under(15.0 * k + 15.0), under(15.0 * k + 7.5)), b[2])))
    out += [cyl((-2.0, 26.0), 7.6, (39.0, 43.0)), cyl((-1.7, 27.3), 2.3, (42.0, 53.0))]
    for kind, first in ((0, 0), (1, 0), (2, 360)):
        for k in range(24):
            phi = first + 15.0 * k + 7.5
            if kind == 0 and 318.0 < phi < 352.0:
                continue  # the great burrow's mouth
            p = [krolik_bank(ns, kind, phi, run) for run in (0.0, 0.36, 1.0)]
            for a, b in ((p[0], p[1]), (p[1], p[2])):
                if b[2] - a[2] < 0.3 or p[2][2] - p[0][2] < 1.0:
                    continue
                half = round(math.hypot(a[0] + 2.0, (a[1] - 26.0) / 0.85) * math.tan(math.radians(7.5)) * 1.06 + 0.6, 2)
                out.append(ramp_between(a, b, half, round(a[2], 2), round(b[2], 2), under(phi) if kind else -1.0))
    # the turf thrown up along the path's outer edge (LIPS): low walls where it is over a stud high
    for k in range(72):
        phi = 10.0 * k + 5.0
        lip = ns['lip_of'](phi)
        if lip > 1.2:
            p, q = (ns['ledge'](phi + d, 1) for d in (-5.0, 5.0))
            f = 1 + 0.45 * lip / math.hypot(p.x + 2.0, p.y - 26.0) + 0.02
            ends = [(round(-2.0 + (e.x + 2.0) * f, 2), round(26.0 + (e.y - 26.0) * f, 2)) for e in (p, q)]
            out.append(seg_box(*ends, 0.6, (round(min(p.z, q.z) - 1.0, 1), round((p.z + q.z) / 2 + lip * 0.8, 1))))
    # the great burrow: its middle line runs from its mouth's foot straight at the hill's middle
    mx, my = krolik_hill(335, 41.9 - 5.8 * 335 / 360)
    ix, iy = krolik_bank(ns, 0, 335, 1.0)[:2]
    n = math.hypot(ix - mx, iy - my)
    ix, iy = (ix - mx) / n, (iy - my) / n

    def inside(d, s):
        return round(mx + ix * d - iy * s, 2), round(my + iy * d + ix * s, 2)
    for (d0, w0, h0), (d1, w1, h1) in zip(KROLIK_RINGS, KROLIK_RINGS[1:]):
        for side in (-1, 1):
            out.append(seg_box(inside(d0, side * (w0 + 0.9)), inside(d1, side * (w1 + 0.9)), 1.0, (-1.0, 12.0)))
        if d1 < 3.0:
            continue
        # the vault: across the burrow, so it ends over its mouth
        roof, half, mid = max(w0, w1) + 1.8, (d1 - d0) / 2, (d1 + d0) / 2
        a, b = inside(mid, half - roof), inside(mid, roof - half)
        out.append(seg_box(a, b, round(half, 2), (round(max(h0, h1), 1), 17.0)))
    for side in (-1, 1):  # the mouth's cheeks, up to the banks beside it
        out.append(seg_box(inside(4.0, side * 8.6), inside(4.0, side * 10.4), 1.8, (-1.0, 11.0)))
    out.append(seg_box(inside(21.4, -4.5), inside(21.4, 4.5), 1.0, (-1.0, 12.0)))
    out += [box((-20.0, 16.0), (15.0, 37.0), (-1.0, 19.0)), box((-13.0, 12.0), (16.5, 35.5), (19.0, 39.0))]  # its heart
    for k in range(24):  # the crest out to its rim, which runs in from the path's outer edge to its inner one
        x, y, _ = krolik_bank(ns, 2, 367.5 + 15.0 * k, 1.0)
        far = math.hypot(x + 2.0, y - 26.0)
        fx, fy = (x + 2.0) / far, (y - 26.0) / far
        half = round(far * math.tan(math.radians(7.5)) + 0.5, 2)
        out.append(seg_box((-2.0 + fx * half, 26.0 + fy * half), (x - fx * half, y - fy * half), half, (38.0, 42.0)))
    # the lesser mounds' round tops (a terrain voxel cuts them off): discs just under their grass
    for x, y, r in ((-54.0, 4.0, 11.5), (50.0, 39.0, 13.0), (-49.0, 46.0, 14.0), (-26.0, -54.0, 8.5), (53.5, 19.5, 12.0)):
        n = round(r)
        tops = {(i, j): top_at(grass, x + i, y + j) or 0.0 for i in range(-n, n + 1) for j in range(-n, n + 1)}
        high = max(tops.values())
        for less in (0.3, 1.2, 2.4, 4.0):
            level = high - less
            on = [p for p, z in tops.items() if z >= level]
            cx, cy = sum(p[0] for p in on) / len(on), sum(p[1] for p in on) / len(on)
            rim = min((math.hypot(p[0] - cx, p[1] - cy) for p, z in tops.items() if z < level), default=0.0) - 0.4
            if rim > 1.0:
                out.append(cyl((round(x + cx, 1), round(y + cy, 1)), round(rim, 1),
                               (round(level - 2.0, 1), round(level, 1))))
    out += rail_boxes(objs, ['krolik_plotek'])
    out += solid_boxes(objs, {'names': ['krolik_warzywnik'], 'step': 1.5, 'tol': 0.5, 'zmin': 0.5})
    out += solid_boxes(objs, {'names': ['krolik_kapusty', 'krolik_marchewki', 'krolik_warzywnik_z'], 'step': 1.5, 'tol': 2.0, 'zmin': 1.6,
                              'fuse': 1.0, 'top': 6.0, 'keep_out': lambda x, y, lo, hi: lo > 2.0})
    out.append(cyl((43.8, -37.2), 2.6, (-1.0, 6.5)))  # the garden's giant carrot
    out.append(cyl((59.6, -45.5), 1.7, (-1.0, 2.0)))  # the tunnel's heap that fills the gap in the fence behind it
    # the king's mound: the giant carrot on its top, its door's arch of roots; the stone hare
    lift = top_at(grass, 52.5, 17.0) or 0.0
    out.append(cyl((53.8, 20.3), 2.5, (0.0, round(lift + 7.0, 1))))
    # the king's door: his room behind it (its back, its sides, its roof under the turf, the hoard), the arch's two legs
    def room(f, b):
        return round(53.5 - 0.341 * f + 0.940 * b, 2), round(19.5 - 0.940 * f - 0.341 * b, 2)
    out.append(seg_box(room(3.4, -4.2), room(3.4, 4.2), 0.9, (-1.0, 6.6)))
    out += [seg_box(room(3.4, 4.6 * sg), room(8.6, 4.6 * sg), 0.7, (-1.0, 6.6)) for sg in (-1, 1)]
    out.append(seg_box(room(5.9, -1.8), room(5.9, 1.8), 2.6, (6.2, 7.0)))
    out.append(seg_box(room(5.4, -2.2), room(5.4, 1.2), 1.0, (-1.0, 2.4)))
    out += [cyl(p, 0.9, (-1.0, 5.2)) for p in ((45.7, 12.0), (54.7, 8.8))]
    out.append(cyl((-24.4, -54.0), 2.5, (0.0, round((top_at(grass, -24.4, -54.0) or 0.0) + 5.2, 1))))
    # the king's court (build_v03.py ARCHES, court): the arches' feet and tops, open to walk under; the mossy stones
    for deg, r, wide, high, fat in ((102.0, 18.5, 6.6, 5.8, 0.8), (32.0, 21.2, 5.6, 7.0, 0.8), (13.0, 19.7, 7.2, 5.6, 1.1)):
        a = math.radians(deg)
        feet = [(43.7 + r * math.cos(a) - s * math.sin(a), -7.5 + r * math.sin(a) + s * math.cos(a)) for s in (-wide / 2, wide / 2)]
        low = min(top_at(grass, *p) or 0.0 for p in feet)
        if deg == 13.0:  # the broken one: two stubs, its middle lying between them
            out += [cyl((round(x, 2), round(y, 2)), 0.8, (round(low - 1.0, 1), round(low + up, 1))) for (x, y), up in zip(feet, (3.2, 5.4))]
            out.append(seg_box(*[(round(x, 2), round(y, 2)) for x, y in feet], 0.7, (round(low - 1.0, 1), round(low + 1.3, 1))))
            continue
        out += [cyl((round(x, 2), round(y, 2)), fat, (round(low - 1.0, 1), round(low + high * 0.8, 1))) for x, y in feet]
        out.append(seg_box(*[(round(x, 2), round(y, 2)) for x, y in feet], 0.7, (round(low + high * 0.86, 1), round(low + high + 0.5, 1))))
    for deg, r, s, high in ((23.6, 20.9, 1.6, 4.4), (18.6, 22.0, 1.2, 3.0), (85.5, 20.1, 1.5, 3.9)):
        x, y = 43.7 + r * math.cos(math.radians(deg)), -7.5 + r * math.sin(math.radians(deg))
        z = top_at(grass, x, y) or 0.0
        out.append(cyl((round(x, 2), round(y, 2)), round(s * 0.85, 2), (round(z - 1.0, 1), round(z + high * 0.95, 1))))
    x, y = 43.7 + 18.6 * math.cos(math.radians(-6)), -7.5 + 18.6 * math.sin(math.radians(-6))      # the sunk stone (low)
    out.append(cyl((round(x, 2), round(y, 2)), 1.6, (-1.0, round((top_at(grass, x, y) or 0.0) + 1.1, 1))))
    # the king's seat (build_v03.py SEAT): its root, the roots risen behind it
    a = math.radians(47.8)

    def seat(b, c):
        r = 19.7 + b
        return round(43.7 + r * math.cos(a) - c * math.sin(a), 2), round(-7.5 + r * math.sin(a) + c * math.cos(a), 2)
    z = top_at(grass, *seat(0.0, 0.0)) or 0.0
    out.append(seg_box(seat(-0.2, -2.0), seat(-0.2, 2.0), 1.4, (round(z - 1.5, 1), round(z + 1.9, 1))))
    out.append(seg_box(seat(1.5, -2.4), seat(1.5, 2.4), 0.6, (round(z - 1.5, 1), round(z + 5.4, 1))))
    out += solid_boxes(objs, {'names': ['krolik_spizarnia'], 'step': 1.5, 'tol': 1.5, 'zmin': 1.3,
                              'keep_out': lambda x, y, lo, hi: lo > 2.0})
    out += [cyl((x, y), r, (-1.9, 0.35)) for x, y, r in ((-26.6, -21.2, 1.5), (-29.6, -20.6, 1.6), (-32.8, -21.2, 1.6),
                                                       (-36.0, -20.8, 1.5))]
    for x, y, r in KROLIK_STONES:
        z = top_at(grass, x, y) or 0.0
        out.append(cyl((x, y), round(r * 0.95, 1), (round(z - 1.0, 1), round(z + r * 1.15, 1))))
    for x, y, h in ((-61.0, -9.0, 9.0), (-57.0, 10.0, 10.0), (-49.0, 53.0, 9.0), (-57.5, 45.0, 8.0), (55.0, 44.0, 10.0),
                    (49.5, 48.0, 8.0), (-41.0, -57.5, 8.0)):
        z = top_at(grass, x, y) or 0.0
        out.append(cyl((x, y), 0.9, (round(z - 1.0, 1), round(z + h, 1))))
    return out


def krolik_low(x, y):
    """The terrain stays down in the king's door (its floor is the court's, the hood over it the model's)."""
    a, b = -0.341 * (x - 53.5) - 0.940 * (y - 19.5), 0.940 * (x - 53.5) - 0.341 * (y - 19.5)
    return 0.0 if abs(b) < 6.0 and 1.5 < a < 12.0 else None


def krolik_rim(x, y, known={}):
    """The glade's rim dives under the meadow (build_v03.py rim_dip): there the ground runs on at the height it had, just over it."""
    ns = known.setdefault('ns', None) or art_namespace('polana-krolikow/build_v03.py')
    known['ns'] = ns
    if ns['edge_k'](x, y) < 0.955:
        return None
    return ns['ground_z'](x, y) + ns['rim_dip'](x, y) + 0.4


PREPARED['world_rabbit_glade_01'] = {
    'art': 'polana-krolikow/v03.glb', 'source': 'swiat.polana-krolikow v03', 'prefix': 'krolik',
    'art_build': 'polana-krolikow/build_v03.py',
    'drop': ['world_rabbit_glade_01__ref'],
    'mats': dict(R13_MATS, **KROLIK_MATS),
    'relief': {'names': ['krolik_grunt_p', 'krolik_grunt_t'], 'least': -3.0, 'skirt': 1, 'cap': krolik_low, 'rim': krolik_rim},
    'transparent': {'krolik_woda': 0.3, 'krolik_woda_j': 0.25, 'krolik_piana': 0.2},
    'shadowless': ['krolik_woda', 'krolik_woda_j', 'krolik_piana', 'krolik_ogien', 'krolik_platki'],
    'lights': [light((5.5, 1.5, 1.6), 18, 1.4, '#FFAD5C'), light((-2.4, 7.0, 1.9), 16, 1.6, '#FFAD5C'),
               light((53.5, 12.5, 1.9), 11, 0.9, '#FFA050')],
    'collide_fn': krolik_collision,
}
# (end polana-krolikow)


# prepared: wiszacy-most
def bridge_collision(objs, spec):
    """The hanging bridge (its build.py: deck, towers, spires, pinnacle, toll_hut, duskwood, ashen): the deck's eight
    tilted planks on the sagging arc, the rails with the opening to the pinnacle, the pinnacle's plateau, steps and
    lookout inside their invisible ring, the towers' and spires' feet, the hut, the trunks and the big rocks."""
    out = []
    span, sag = 31.0, 3.6

    def deck(y):
        u = (y + span) / (2 * span)
        return -sag * 4 * u * (1 - u)
    ys = [-span + 7.75 * i for i in range(9)]
    for a, b in zip(ys[:-1], ys[1:]):
        lo, hi = (a, b) if deck(a) <= deck(b) else (b, a)
        out.append(ramp_between((0.0, lo), (0.0, hi), 7.75, deck(lo), deck(hi), round(deck(lo) - 0.6, 2)))
    for s in (-1, 1):
        out.append(box((-7.0, 7.0), tuple(sorted((s * 31.0, s * 43.0))), (-0.6, 0.05)))
    # the rails: 14 high, outside the ropes; the east one open to the pinnacle at y -6..10
    out.append(box((-8.7, -7.7), (-33.0, 33.0), (-4.5, 9.5)))
    for (a, b) in ((-33.0, -6.0), (10.0, 33.0)):
        out.append(box((7.7, 8.7), (a, b), (-4.5, 9.5)))
    # the pinnacle: the plank apron, the plateau, the steps along its south rim and the lookout on its horn
    px, py, plat = 21.5, 2.5, -3.55
    lx, ly = 34.7, -3.0
    out.append(box((7.75, 16.0), (-6.0, 10.0), (-4.4, -3.45)))
    out.append(cyl((px, py), 12.0, (-9.0, plat)))
    out.append(ramp_between((19.4, -7.9), (31.2, -4.2), 2.1, plat, 2.6, -4.5))
    out.append(cyl((lx, ly), 4.5, (-6.0, 2.9)))
    r = 12.4
    out += ring_boxes((px, py), r, 60, (-5.0, 9.0), 0.4,
                      lambda a: -40.0 < (a + 180.0) % 360.0 - 180.0 < -6.0 or abs(a - 180.0) < 37.0 or abs(a % 360.0 - 120.0) < 5.0)
    # v02: the way back up from the chasm's floor: a ladder on the pinnacle's north-west side; at its head the ring is open
    # over a sill 3 studs high (a player climbs in over it, and nobody walks out by mistake)
    ladder = (px, py, math.radians(120.0))
    out.append(ladder_truss(ladder, 14.1, 0.0, -50.0, plat + 3.1))
    out.append(frame_box(ladder, (11.9, 12.9), (-2.3, 2.3), (-5.0, plat + 3.1)))
    # its rock down to the stream, the gate piers, the stores along the north rim
    out.append(cyl((px, py), 9.0, (-52.0, -9.0)))
    out += [box((8.9, 12.3), (-8.7, -5.4), (-4.6, 5.8)), box((8.9, 12.3), (9.7, 13.0), (-4.6, 1.4)),
            cyl((30.8, 4.1), 1.5, (-3.8, -1.8)), cyl((24.3, 11.8), 1.0, (-3.8, -0.9)),
            rotated_box(26.6, 11.1, 1.05, 1.05, (-3.8, -1.5), 28.6)]
    # the chasm's floor: the wyrm's skull, the first bridge's trunk (low enough to jump over), its pier and leaning deck
    skull = (-13.0, 1.2, math.radians(74.0))
    out += [frame_box(skull, (-4.0, 4.0), (-3.5, 6.0), (-51.0, -41.5)), frame_box(skull, (-2.4, 2.4), (-14.2, -3.5), (-51.0, -45.0))]
    out += [seg_box((-9.5, -13.0), (2.2, 5.0), 1.3, (-51.0, -45.0)), seg_box((2.6, 5.2), (9.0, 10.2), 1.0, (-51.0, -46.0)),
            box((-3.7, 5.9), (-15.2, -8.3), (-52.0, -38.7)), cyl((9.5, -12.8), 2.0, (-52.0, -40.2)),
            ramp_between((9.6, 0.6), (9.6, -11.6), 3.3, -48.2, -39.2, -52.0)]
    for a in (math.radians(143.0), math.radians(217.0)):  # from the ring to the rails' ends
        q = (px + r * math.cos(a), py + r * math.sin(a))
        out.append(seg_box((8.2, 10.0 if q[1] > py else -6.0), (round(q[0], 2), round(q[1], 2)), 0.4, (-5.0, 9.0)))

    def over_plateau(deg):
        a = math.radians(deg)
        return math.hypot(lx + 4.7 * math.cos(a) - px, ly + 4.7 * math.sin(a) - py) < r - 0.6
    out += ring_boxes((lx, ly), 4.7, 24, (0.0, 12.0), 0.3, over_plateau)
    # its needles and the watch fire's drum
    out += [cyl((33.4, 12.0), 4.2, (-5.0, 14.0)), cyl((26.3, 14.9), 2.7, (-5.0, 9.0)), cyl((36.3, -1.8), 1.0, (2.8, 5.2))]
    # the watcher towers and the basalt spires, to 25 up (they lean off above it)
    for s in (-1, 1):
        out.append(cyl((s * 15.5, -39.3), 6.0, (-1.0, 25.0)))
        out.append(cyl((s * 15.6, 39.8), 7.0, (-1.0, 25.0)))
    # the toll hut with its counter, barrel and firewood; the two boards
    hut = (-28.5, -54.0, math.radians(78.0))
    out.append(frame_box(hut, (-5.9, 5.9), (-4.7, 4.7), (-0.6, 16.0)))
    out.append(frame_box(hut, (-3.1, 3.3), (-6.0, -4.6), (-0.3, 3.9)))
    out.append(cyl(tuple(round(v, 2) for v in frame_pt(hut, -6.9, -4.6)), 1.15, (-0.3, 3.0)))
    out.append(frame_box(hut, (6.5, 9.4), (-3.2, 0.2), (-0.3, 2.5)))
    out.append(frame_box((-17.5, -63.0, math.radians(24.0)), (-3.6, 3.6), (-0.8, 0.4), (-0.5, 9.0)))
    # the warning horns on their stone cradles
    for (x, y, deg) in ((19.0, -59.5, 70.0), (-18.5, 57.0, -80.0)):
        out.append(frame_box((x, y, math.radians(deg)), (-2.5, 3.0), (-1.2, 1.2), (-0.8, 3.9)))
    # the lantern posts, the spruces' trunks, the fallen one
    for (x, y) in ((-14.8, -50.5), (14.6, -50.5), (14.4, -72.0), (-14.4, -75.0), (14.4, 50.0), (-14.6, 70.0)):
        out.append(cyl((x, y), 0.4, (-0.3, 5.6)))
    for (x, y, h) in ((-40, -38.5, 37), (-37.5, -66, 44), (-22, -73, 34), (39, -37.5, 34), (31, -45, 43), (39.5, -53, 38),
                      (27.5, -61, 33), (30.5, -71, 41), (19.5, -76, 30), (-40.5, -49.5, 28)):
        out.append(cyl((float(x), float(y)), round(0.026 * h + 0.2, 2), (-0.5, round(h * 0.5, 1))))
    out.append(seg_box((21.0, -34.5), (36.0, -31.5), 1.1, (-0.5, 2.2)))
    # the basalt organ pipes, the burnt trees, the big rocks and the boulders the back stays hold to
    for (x, y, n, h) in ((-39, 41, 7, 17), (40, 45, 8, 20), (-36, 62, 8, 23), (34, 62, 7, 18), (24.5, 76, 6, 15)):
        out.append(cyl((float(x), float(y)), round(2.0 * math.sqrt(n - 1) + 1.0, 1), (-0.5, round(h * 0.7, 1))))
    for (x, y, s) in ((-29, 47, 3), (30, 37.5, 3.2), (21.5, 56, 2.6), (-24, 58, 2.4), (-31, 38, 2.6), (18, 72, 2.2),
                      (-18, 74, 2.6), (28, 50, 2)):
        out.append(cyl((float(x), float(y)), round(s * 0.8, 1), (-0.5, round(s * 0.8 + 0.2, 1))))
    for (x, y, h) in ((-28, 53.5, 22), (26, 69, 25)):
        out.append(cyl((float(x), float(y)), round(0.055 * h, 2), (-0.5, round(h * 0.45, 1))))
    for sx in (-1, 1):
        for y in (-63.0, 63.0):
            out.append(cyl((sx * 23.5, y), 2.3, (-0.5, 2.6)))
    return out


# Mroczna Puszcza -> Spalone Pustkowia, the Hanging Bridge on Wiszący Most: the great bridge of whole trunks and ropes
# over the chasm (its deck the pass's own arc, Data/Terrain/Passes `bridge`), the two leaning watcher towers on
# Duskwood's side, the basalt spires on Ashen's, the rock pinnacle half-way (a plateau level with the deck, steps up to
# the watch fire's lookout), the terraces with the toll hut, the horns, spruces and scorched rock; under it the torn
# old bridge and the wrecked cart, on the chasm's floor lava, a wyrm's bones, the first bridge's wreck, and the ladder up. The origin is the way over the stream, z 0 the deck's ends.
PREPARED['world_hanging_bridge_01'] = {
    'art': 'wiszacy-most/v03.glb', 'source': 'swiat.wiszacy-most v03', 'prefix': 'most',
    'art_build': 'wiszacy-most/build.py',
    'drop': ['world_hanging_bridge_01__ref'],
    'mats': dict(R13_MATS, **{
        'lupek2': 'Slate', 'lupek3': 'Slate', 'rzezba2': 'Wood', 'ciern': 'Wood', 'deski_m': 'WoodPlanks',
        'deski_p': 'WoodPlanks', 'deski_w': 'WoodPlanks', 'lina2': 'Fabric', 'mosiadz': 'Metal'}),
    'shadowless': ['most_lina', 'most_lina2', 'most_p_ziel', 'most_p_krem', 'most_p_rdza', 'most_ogien',
                   'most_plomien', 'most_zar'],
    'lights': [lamp(p, 16, 1.2) for p in [(-14.7, -50.5, 5.9), (14.7, -50.5, 5.9), (14.4, -72.0, 5.9), (-14.4, -75.0, 5.9),
                                          (14.4, 50.0, 5.9), (-14.6, 70.0, 5.9), (-23.0, -55.1, 6.4)]] + [
        fire((36.3, -1.8, 6.8), 24, 1.6, '#FF8F42'), fire((10.6, -7.0, 7.2), 22, 1.4, '#FF8F42')] + [
        light(p, 34, 1.6, '#FF6B29', lamp=False) for p in [(-40.0, 5.4, -43.0), (-20.0, 8.2, -43.0), (0.0, 11.0, -43.0), (42.0, 17.0, -42.0)]] + [
        light(p, 8, 0.8, '#FF6B29', lamp=False) for p in [(-10.0, 35.0, 3.0), (10.0, 35.0, 3.0), (-24.0, 43.0, 1.6),
                                                          (25.0, 44.0, 1.6), (20.5, 67.0, 1.6), (-26.0, 68.0, 1.6),
                                                          (33.0, 54.0, 1.6)]],
    'fx': [{'kind': 'fire', 'p': (36.3, -1.8, 5.2)}, {'kind': 'fire', 'p': (10.6, -7.0, 5.9)},
           {'kind': 'smoke', 'p': (-41.0, 4.0, -46.5)}, {'kind': 'smoke', 'p': (-2.0, 9.5, -46.5)}],
    'collide_fn': bridge_collision,
}
# (end wiszacy-most)

# prepared: wies-mlynska
def mill_village_collision(objs, spec):
    """The Mill Village (its build.py: mill, mill_race, the six cottages, bakery, linden, green, yards, jetty): the
    houses as turned boxes under their roofs, the outside stair and the jetty's steps as ramps, the quay, the race's wall
    and sluice in the river, the linden with its round bench, the well, the tables, the walls and hedges. The turning
    wheels carry none (the race between the quay and its wall is all theirs). v02: the gate's and the bridgehead's piers, the
    greengrocer's stall, the closed yards; the paving lies flat on the ground and has none."""
    out = []

    def f(x, y, deg):
        return (x, y, math.radians(deg))

    def at(fr, lx, ly):
        p = frame_pt(fr, lx, ly)
        return (round(p[0], 2), round(p[1], 2))
    # the mill with its wider storeys and its roof, the lower wing
    out += [box((-50.0, -28.0), (22.5, 43.5), (-1.5, 13.0)), box((-51.8, -26.2), (20.7, 45.3), (13.0, 34.0)),
            box((-51.8, -26.2), (26.0, 40.0), (34.0, 44.0)),
            box((-67.5, -49.5), (26.0, 43.0), (-1.5, 17.0)), box((-68.1, -49.5), (30.0, 39.0), (17.0, 24.0)),
            box((-26.9, -25.2), (22.9, 30.7), (-0.3, 3.9))]
    # the quay's top; the bearings, the axles, the race's wall, the sluice with its plank walk
    out.append(box((-70.0, -25.0), (41.0, 48.6), (-7.2, 0.15)))
    for x, z in ((-39.0, 4.9), (-60.0, 2.9)):
        out.append(box((x - 1.6, x + 1.6), (46.8, 48.4), (0.0, z + 0.8)))
        out.append(box((x - 1.6, x + 1.6), (59.4, 61.0), (-5.0, z + 0.8)))
    out += [box((-70.0, -25.0), (59.2, 61.4), (-8.6, -2.5)), box((-71.0, -70.0), (49.2, 60.2), (-8.0, 4.6)),
            box((-73.2, -71.0), (48.4, 61.0), (0.0, 0.55)), box((-73.2, -72.8), (48.4, 61.0), (0.5, 3.4))]
    for x in (-48.6, -25.8):
        out.append(box((x - 0.4, x + 0.4), (47.0, 47.9), (0.0, 7.0)))
    # the cottages: the one with the roof to the ground, the L, the turfed one, the tall one, the round one
    c = f(58.0, -31.5, -112.0)
    out += [frame_box(c, (-8.3, 8.3), (-5.8, 8.8), (-0.6, 4.6)), frame_box(c, (-8.3, 8.3), (-6.0, 4.0), (4.6, 10.0)),
            frame_box(c, (-8.3, 8.3), (-3.5, 1.5), (10.0, 17.0))]
    c = f(60.5, -3.0, -88.0)
    out += [frame_box(c, (-8.5, 8.5), (-5.0, 5.0), (-0.6, 9.0)), frame_box(c, (-9.1, 9.1), (-5.6, 5.6), (9.0, 17.0)),
            frame_box(c, (-9.1, 9.1), (-3.0, 3.0), (17.0, 23.0)), frame_box(c, (2.4, 9.6), (-12.2, -5.0), (-0.6, 8.5))]
    c = f(-47.0, -31.0, 128.0)
    out += [frame_box(c, (-8.8, 8.8), (-5.6, 5.6), (-0.6, 8.0)), frame_box(c, (-8.8, 8.8), (-3.2, 3.2), (8.0, 13.0))]
    c = f(52.0, 25.5, -48.0)
    out += [frame_box(c, (-5.3, 5.3), (-5.3, 5.3), (-0.6, 7.5)), frame_box(c, (-6.2, 6.2), (-6.2, 6.2), (7.5, 25.0))]
    c = f(27.5, 31.0, -6.0)
    out += [cyl((27.5, 31.0), 7.0, (-0.6, 11.0)), cyl((27.5, 31.0), 4.0, (11.0, 18.0))]
    a = math.radians(255.0)
    porch = (27.5 + 6.4 * math.cos(a + c[2]), 31.0 + 6.4 * math.sin(a + c[2]), a + c[2] + math.pi / 2)
    out.append(frame_box(porch, (-2.4, 2.4), (-1.7, 0.6), (-0.3, 7.6)))
    # the stone one with its outside stair up to the landing
    c = f(-23.5, -39.0, 80.0)
    out += [frame_box(c, (-7.5, 7.5), (-5.5, 5.5), (-0.6, 8.5)), frame_box(c, (-8.0, 8.0), (-6.0, 6.0), (8.5, 17.0)),
            frame_box(c, (-8.0, 8.0), (-3.2, 3.2), (17.0, 23.0)),
            frame_box(c, (-7.9, -2.6), (-9.1, -5.9), (8.4, 9.1)),
            ramp_between(at(c, -17.3, -7.55), at(c, -7.7, -7.55), 1.55, 0.0, 9.1, -0.6)]
    for x in (-7.5, -3.0):
        out.append(cyl(at(c, x, -8.8), 0.35, (-0.2, 8.4)))
    # the bakery, its counter, the domed oven with its sill and chimney
    c = f(-17.5, -9.0, 94.0)
    out += [frame_box(c, (-8.8, 8.8), (-6.3, 6.3), (-0.6, 9.0)), frame_box(c, (-9.4, 9.4), (-7.0, 7.0), (9.0, 17.0)),
            frame_box(c, (-9.4, 9.4), (-3.5, 3.5), (17.0, 24.0)), frame_box(c, (0.6, 6.8), (-8.0, -6.0), (-0.2, 3.7)),
            cyl(at(c, -13.7, 0.0), 5.7, (-0.4, 5.0)), cyl(at(c, -13.7, 0.0), 3.6, (5.0, 8.2)),
            frame_box(c, (-16.3, -11.1), (-7.2, -4.5), (-0.4, 2.4)), frame_box(c, (-23.0, -17.7), (-0.9, 1.9), (-0.2, 3.4)),
            cyl(at(c, -13.7, 1.4), 1.2, (8.0, 15.6))]
    # the linden and its bench, the well, the feast tables with their benches, the poles, the barrel
    out.append(cyl((40.0, -12.0), 2.8, (-0.3, 14.0)))
    out += ring_boxes((40.0, -12.0), 5.3, 10, (0.0, 2.1), 0.8, lambda _: False)
    out += [cyl((27.5, -31.0), 2.8, (-0.3, 2.6)), cyl((27.5, -31.0), 3.9, (-0.3, 0.42))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(cyl((round(27.5 + sx * 1.66, 2), round(-31.0 + sy * 1.66, 2)), 0.3, (2.4, 6.8)))
    for x, y in ((35.6, 5.6), (35.8, 13.2)):
        t = f(x, y, 1.7)
        out.append(frame_box(t, (-7.0, 7.0), (-1.5, 1.5), (0.0, 3.2)))
        for s in (-1, 1):
            out.append(frame_box(t, (-6.7, 6.7), tuple(sorted((s * 2.35, s * 3.45))), (0.0, 1.9)))
    for x, y in ((25.5, 1.5), (46.0, 3.0), (45.5, 16.5), (26.0, 17.5)):
        out.append(cyl((x, y), 0.45, (-0.2, 11.0)))
    out += [box((46.2, 49.0), (7.7, 10.3), (0.0, 4.2)), cyl((23.8, -0.2), 0.8, (-0.2, 3.0)), cyl((47.6, 4.6), 0.8, (-0.2, 3.0))]
    # (the millstone in the green has none: it is 0.42 high and the village road runs over its edge)
    # the lamp posts, the notice board
    for x, y in ((1.4, -20.6), (0.9, -4.4), (12.4, 8.6), (-10.6, 20.4)):
        out.append(cyl((x, y), 0.6, (-0.3, 8.5)))
    out.append(frame_box(f(2.4, -39.4, 66.0), (-3.4, 3.4), (-0.5, 0.5), (-0.3, 8.0)))
    # the yards: the flour cart with its sacks, the stacks of hay, the hives, the piles of wood, the fences
    out += [box((-47.1, -39.2), (13.8, 19.0), (-0.2, 4.4)), box((-53.3, -50.7), (18.9, 21.5), (-0.2, 2.4)),
            cyl((-29.6, 20.6), 1.15, (-0.2, 3.0)), cyl((-27.4, 21.0), 0.9, (-0.2, 1.6)), cyl((-36.8, 19.7), 1.5, (-0.2, 1.7)),
            cyl((-49.6, 21.3), 1.4, (-0.2, 1.7)), cyl((-60.0, 2.0), 3.3, (-0.3, 6.0)), cyl((-65.0, 10.0), 2.6, (-0.3, 4.8)),
            cyl((-52.6, 4.4), 2.0, (-0.3, 3.4)), frame_box(f(-63.0, -10.0, 72.0), (-5.8, 5.8), (-1.6, 1.2), (-0.2, 5.6)),
            frame_box(f(65.6, 5.6, 90.0), (-2.8, 2.8), (-1.3, 1.3), (-0.2, 2.7)), box((-37.8, -36.0), (-39.4, -37.6), (-0.2, 1.5))]
    pen = [(-27.6, -15.4), (-27.0, -4.2), (-33.0, -3.2), (-37.6, -6.6), (-38.2, -14.6), (-35.4, -16.8), (-27.6, -15.4)]
    for a, b in [q for k, q in enumerate(zip(pen[:-1], pen[1:])) if k != 2] + [
            ((-62.5, -21.0), (-50.5, -21.0)), ((-50.5, -14.0), (-62.5, -14.0)), ((-62.5, -14.0), (-62.5, -21.0)),
            ((58.5, 12.0), (69.0, 12.0)), ((69.0, 12.0), (69.0, 18.0)), ((69.0, 18.0), (58.5, 18.0)),
            ((-35.6, -27.6), (-26.4, -27.6)), ((-26.4, -27.6), (-26.4, -20.2)), ((-26.4, -20.2), (-35.6, -20.2)),
            ((-70.2, -0.6), (-68.6, -7.0))]:
        out.append(seg_box(a, b, 0.2, (-0.3, 1.8)))
    # the benches, the tubs of flowers, the grindstone, the spare millstones, the handcart, the wood behind the bakery
    for a in (-1.4, -0.3):
        out.append(frame_box((27.5 + 6.6 * math.cos(a), -31.0 + 6.6 * math.sin(a), a + math.pi / 2), (-2.3, 2.3), (-0.65, 0.65), (0.0, 1.85)))
    for x, y, a in ((52.7, -36.2, 158.0), (54.6, 4.0, 92.0), (-41.6, -21.6, 38.0), (-10.7, -15.6, 184.0)):
        out.append(frame_box(f(x, y, a), (-2.1, 2.1), (-0.65, 0.65), (0.0, 1.85)))
    x0 = 26.9 - 21.24 * 28.8 / 77.76                              # the road's middle at the gate (y -43.3)
    for x, y in ((51.6, -26.4), (55.0, -5.2), (44.4, 25.8), (-9.8, -4.0), (-38.6, -31.6), (-16.4, -34.6), (-13.6, 34.6),
                 (3.8, 34.4), (round(x0 + 10.3, 2), -43.5), (round(x0 - 10.3, 2), -43.1)):
        out.append(cyl((x, y), 1.05, (-0.2, 1.6)))
    out += [frame_box((-30.2, 11.2, 0.35), (-1.6, 1.6), (-0.95, 0.95), (-0.1, 4.2)), cyl((-55.7, 11.3), 1.85, (-0.1, 1.55)),
            frame_box((-24.6, 18.4, 2.5), (-1.8, 1.8), (-1.5, 1.5), (0.0, 2.6)),
            frame_box(f(-23.5, -9.4, -86.0), (-3.6, 6.6), (-2.6, 0.0), (-0.2, 2.7)), box((12.8, 14.4), (28.0, 29.6), (-0.1, 1.6))]
    # the gate's piers and the bridgehead's, the side gate's posts, the greengrocer's stall
    for x in (x0 - 13.2, x0 + 13.2):
        out.append(box((round(x - 1.6, 2), round(x + 1.6, 2)), (-44.9, -41.7), (-0.4, 11.0)))
    for x in (-13.2, 3.4):
        out.append(box((x - 1.3, x + 1.3), (36.3, 38.9), (-0.8, 5.6)))
    for x, y in ((44.9, -44.0), (51.6, -44.6)):
        out.append(cyl((x, y), 1.0, (-0.3, 3.6)))
    c = f(-1.6, -27.4, 78.0)
    out.append(cyl(at(c, -4.7, -1.3), 0.75, (-0.1, 1.6)))
    out += [frame_box(c, (-3.9, 3.9), (-1.95, 0.2), (0.0, 3.5)), frame_box(c, (-3.5, 0.2), (2.2, 3.9), (0.0, 1.7))]
    for x in (-3.6, 3.6):
        for y, h in ((-1.8, 6.6), (1.8, 7.9)):
            out.append(cyl(at(c, x, y), 0.25, (-0.1, h)))
    # the dry-stone walls, the hedges, the orchards' trees
    for pts, h in ((((4.2, -43.3), (-13.0, -43.6)), 2.3), (((33.8, -43.3), (44.6, -44.0)), 2.3), (((52.0, -44.6), (58.0, -45.6)), 2.3),
                   (((-30.4, -46.2), (-31.5, -51.5), (-43.0, -47.0), (-53.5, -40.5)), 2.3),
                   (((-12.8, 37.6), (-20.4, 38.0), (-20.0, 23.5)), 2.3), (((14.6, 25.0), (6.6, 26.0), (5.6, 36.6)), 2.1),
                   (((4.0, 37.6), (19.8, 37.4)), 2.1), (((34.6, 34.6), (41.4, 38.4)), 2.0), (((48.4, 38.4), (61.0, 36.0)), 2.0)):
        for a, b in zip(pts[:-1], pts[1:]):
            out.append(seg_box(a, b, 0.75, (-0.7, h)))
    for pts in (((58.0, -45.5), (69.0, -40.0), (70.0, -24.0), (70.5, 9.0)), ((70.5, 21.0), (62.0, 34.0)),
                ((-54.5, -39.5), (-61.0, -31.0), (-64.5, -22.5)), ((-70.5, 14.0), (-70.0, 30.0))):
        for a, b in zip(pts[:-1], pts[1:]):
            out.append(seg_box(a, b, 0.85, (-0.4, 2.6)))
    for x, y, s in ((-39.4, -44.2, 0.8), (-34.0, -45.6, 0.72), (11.4, 32.4, 0.85), (17.0, 31.6, 0.7), (-66.0, -14.6, 0.85), (64.5, 29.0, 1.0)):
        out.append(cyl((round(x + 0.25 * s, 2), y), 0.6, (-0.3, 6.0)))
    # the jetty: its steps down the bank, the deck, the wash-house's posts and its boards; the line's posts, the ducks' house
    out += [ramp_between((45.0, 42.4), (45.0, 38.2), 2.8, -0.95, 0.05, -4.0), ramp_between((45.0, 46.5), (45.0, 42.4), 2.8, -1.93, -0.95, -5.0),
            ramp_between((45.0, 50.6), (45.0, 46.5), 2.8, -2.9, -1.93, -7.0), box((40.0, 52.0), (50.0, 62.5), (-3.6, -2.9))]
    for x in (40.6, 51.4):
        for y in (50.8, 56.4, 62.1):
            out.append(cyl((x, y), 0.45, (-9.0, -1.4 if y > 60 else -3.0)))
    for x in (41.0, 51.0):
        for y in (53.4, 61.4):
            out.append(cyl((x, y), 0.35, (-3.0, 4.3)))
    out += [box((42.2, 50.0), (59.2, 61.3), (-3.0, -2.0)), box((40.0, 52.0), (54.0, 60.8), (4.3, 6.0)),
            cyl((52.0, 41.6), 0.25, (-1.6, 6.0)), cyl((62.6, 40.0), 0.25, (-1.6, 6.0)),
            frame_box(f(26.5, 44.6, 172.0), (-2.2, 2.2), (-1.8, 1.8), (-4.2, 4.4)),
            frame_box(f(57.6, 58.6, 11.5), (-3.8, 3.6), (-1.4, 1.4), (-6.2, -3.4))]
    return out


# Szepczące Łąki, the land Dolina Młyńska south of the city: the Mill Village the road to the sea runs through. The
# watermill on its quay with its two undershot wheels in the race, six crooked cottages, no two alike, the bakery with
# the domed oven, the green under the old linden (the well, the feast tables, the lantern strings), the jetty with its
# wash-house. The origin is the village's middle on the ground, the river along +Y (its water 3.9 under it), the
# crossroads at -Y; the game's road and timber bridge run through and stay the game's.
PREPARED['world_mill_village_01'] = {
    'art': 'wies-mlynska/v03.glb', 'source': 'swiat.wies-mlynska v03', 'prefix': 'wies',
    'art_build': 'wies-mlynska/build.py',
    'drop': ['world_mill_village_01__ref'],
    'apart': ['wies_kolo_1', 'wies_kolo_2'],
    'spin': [{'prefix': 'wies_kolo_1', 'p': (-39.0, 54.5, 4.9), 'speed': 12}, {'prefix': 'wies_kolo_2', 'p': (-60.0, 54.0, 2.9), 'speed': 15}],
    'mats': dict(R13_MATS, **dict(
        {k + n: 'RoofShingles' for k in ('lupek', 'sliwka', 'rdza', 'gont') for n in ('', '2', '3')}, **{
            'tynk_b': 'SmoothPlastic', 'tynk_o': 'SmoothPlastic', 'tynk_r': 'SmoothPlastic', 'tynk_z': 'SmoothPlastic',
            'chleb2': 'SmoothPlastic', 'drzwi2': 'WoodPlanks', 'okiennice3': 'WoodPlanks', 'ges': 'SmoothPlastic',
            'kaczka': 'SmoothPlastic', 'kaczka2': 'SmoothPlastic', 'maka': 'Fabric', 'obrus': 'Fabric',
            'bruk3': 'Cobblestone', 'kraweznik': 'Cobblestone', 'jablko': 'SmoothPlastic', 'zywoplot': 'Grass', 'zywoplot2': 'Grass'})),
    'shadowless': ['wies_kwiat', 'wies_kwiat2', 'wies_kwiat3', 'wies_piana', 'wies_ogien', 'wies_okno', 'wies_zar',
                   'wies_sciezka', 'wies_lina', 'wies_papier', 'wies_jablko', 'wies_bruk',
                   'wies_bruk2', 'wies_bruk3'],
    'lights': [light((-9.2, -22.2, 4.2), 16, 1.5, '#FF7A35')] + [
        lamp(p, 18, 1.2) for p in [(1.4, -20.6, 7.8), (0.9, -4.4, 7.8), (12.4, 8.6, 7.8), (-10.6, 20.4, 7.8),
                                   (5.8, -45.5, 6.2), (32.2, -45.5, 6.2), (-13.2, 37.6, 6.1), (3.4, 37.6, 5.9)]] + [
        lamp(p, 16, 1.1) for p in [(34.4, 17.1, 7.6), (25.7, 8.4, 7.8), (45.8, 8.8, 7.8), (-48.6, 47.5, 6.3),
                                   (-25.8, 47.5, 6.3)]],
    'fx': [{'kind': 'smoke', 'p': (-45.4, 38.1, 56.2)}, {'kind': 'smoke', 'p': (-18.0, -22.5, 17.2)}],
    'collide_fn': mill_village_collision,
}
# (end wies-mlynska)

# prepared: kryjowka-przemytnikow
def den_collision(objs, spec):
    """The smugglers' den (its v02_build.py: podloga, nabrzeze, statek, dzwig, galerie, schody, mosty, kajuta, zycie,
    kontrabanda): the planks and the quay, the ship's decks and sides, the crane's platforms, the three storeys of
    galleries behind their invisible rails, the rope bridges between their side walls, the captain's cabin and the big
    goods; the ladders climbable trusses."""
    out = []

    def pol(r, deg):
        a = math.radians(deg)
        return (round(r * math.cos(a), 2), round(r * math.sin(a), 2))

    def arc(r0, r1, a0, a1, z, skips=()):
        n = max(1, math.ceil((a1 - a0) / 8.0))
        for k in range(n):
            mid, half = a0 + (a1 - a0) * (k + 0.5) / n, (a1 - a0) / n / 2
            if any(s0 < mid < s1 for s0, s1 in skips):
                continue
            w = r1 * math.tan(math.radians(half)) + 0.05
            out.append(frame_box((0.0, 0.0, math.radians(mid)), (r0, r1), (-w, w), z))

    def rail(r0, a0, a1, z, gaps):
        edges = [a0] + [v for g in gaps for v in g] + [a1]
        for lo, hi in zip(edges[::2], edges[1::2]):
            if hi - lo > 0.5:
                arc(r0 - 0.2, r0 + 0.1, lo, hi, (z, z + 3.0))
    # the planks of the way and of the square, the quay with its piles and goods, the gangplank
    out.append(box((-9.0, 9.0), (-44.0, 44.0), (-0.6, 0.12)))
    out.append(cyl((-9.0, -6.0), 18.0, (-0.6, 0.12)))
    out.append(box((9.6, 16.4), (-7.6, 20.6), (-1.6, 0.7)))
    for y in (-6.8, -1.4, 5.2, 11.6, 19.6):
        out.append(cyl((16.6, y), 0.55, (-5.0, 3.0)))
    out += [cyl((11.1, -5.9), 1.15, (0.6, 3.7)), cyl((13.4, -6.2), 1.15, (0.6, 3.7)),
            box((10.1, 12.7), (7.5, 10.1), (0.6, 3.3)), box((10.8, 13.1), (5.0, 6.2), (0.6, 2.2)),
            box((10.3, 14.5), (13.5, 15.7), (0.6, 2.6))]
    out.append(ramp_between((15.2, 2.6), (20.6, 3.2), 1.2, 0.7, 4.75, -0.4))
    out.append(ramp_between((22.7, 3.45), (20.1, 3.15), 1.2, 2.5, 4.75, 2.0))  # from its head over the rail to the deck
    out += [cyl((28.6, -11.4), 1.4, (-6.0, 3.4)), cyl((37.0, 8.6), 1.4, (-6.0, 4.4))]
    for (x, y, s) in ((16.4, -10.8, 1.5), (20.6, -15.8, 1.7), (24.0, -18.0, 1.4), (28.6, -17.6, 1.6), (33.8, -17.4, 1.5),
                      (18.6, 23.4, 1.4), (22.4, 26.8, 1.6), (27.0, 28.6, 1.6)):
        out.append(cyl((x, y), round(s * 0.8, 1), (-3.0, round(s * 0.7, 1))))
    # the ship: the three decks over a filled hull (the hold's floor the top of its goods), the coaming, the bulkheads,
    # the sides to their rails, the masts, the steps to the after deck
    ship, zs = (25.2, 5.6, -0.1), -1.0
    st = ((-15.8, 0.3, 9.6), (-13.2, 2.5, 8.6), (-9.6, 4.2, 7.3), (-5.0, 5.0, 6.0), (0.4, 5.2, 5.6), (5.6, 5.0, 6.0),
          (10.4, 4.6, 8.2), (15.0, 4.0, 9.8))

    def hw(y):
        for (y0, w0, _), (y1, w1, _) in zip(st[:-1], st[1:]):
            if y0 <= y <= y1:
                return w0 + (w1 - w0) * (y - y0) / (y1 - y0)
        return 0.3

    def deck(y0, y1, top, bottom=-4.0):
        w = round(min(hw(y0), hw(y1)) - 0.1, 2)
        out.append(frame_box(ship, (-w, w), (y0, y1), (bottom + zs, top + zs)))
    for y0, y1, top in ((-13.6, -12.0, 5.7), (-12.0, -10.2, 5.7), (-10.2, -8.4, 5.7), (-8.4, -3.6, 3.5), (3.2, 6.6, 3.5),
                        (6.6, 10.8, 6.7), (10.8, 14.9, 6.7)):
        deck(y0, y1, top)
    for s in (-1, 1):
        out.append(frame_box(ship, tuple(sorted((s * 2.4, s * 4.9))), (-3.6, 3.2), (-4.0 + zs, 3.5 + zs)))
        out.append(frame_box(ship, tuple(sorted((s * 2.4, s * 2.7))), (-3.6, 3.2), (3.0 + zs, 4.4 + zs)))
    out.append(frame_box(ship, (-2.4, 2.4), (-3.6, 3.2), (-4.0 + zs, 2.8 + zs)))
    for y in (-3.6, 3.2):
        out.append(frame_box(ship, (-2.7, 2.7), (y - 0.15, y + 0.15), (3.0 + zs, 4.4 + zs)))
    f0 = frame_pt(ship, 3.5, 4.3)
    f1 = frame_pt(ship, 3.5, 6.7)
    out.append(ramp_between(f0, f1, 1.0, 3.5 + zs, 6.7 + zs, 2.5))
    for (y0, w0, z0), (y1, w1, z1) in zip(st[:-1], st[1:]):
        for s in (-1, 1):
            a, b = frame_pt(ship, s * w0, y0), frame_pt(ship, s * w1, y1)
            out.append(seg_box(a, b, 0.2, (-5.0, round((z0 + z1) / 2 + zs, 2))))
    a, b = frame_pt(ship, -4.0, 15.0), frame_pt(ship, 4.0, 15.0)
    out.append(seg_box(a, b, 0.2, (-5.0, 8.8)))
    for y in (-6.2, 6.0):
        p = frame_pt(ship, 0.0, y)
        out.append(cyl((round(p[0], 2), round(p[1], 2)), 0.6, (0.0, 24.0)))
    out.append(frame_box((34.8, -0.6, 0.75), (-1.6, 1.6), (-4.2, 4.2), (-2.0, 0.6)))
    # the crane: its four legs, the treadwheel, the two platforms, the ladder
    cx, cy = 13.2, 26.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(cyl((round(cx + sx * 3.3, 2), round(cy + sy * 3.3, 2)), 0.5, (-0.5, 9.0)))
            out.append(cyl((round(cx + sx * 2.8, 2), round(cy + sy * 2.4, 2)), 0.45, (9.0, 26.0)))
    for hy, z in ((2.4, (0.8, 9.4)), (3.7, (2.2, 8.0)), (4.3, (3.6, 6.6))):
        out.append(box((cx - 1.75, cx + 1.75), (cy - hy, cy + hy), z))
    out.append(box((10.0, 16.4), (23.95, 29.25), (17.6, 18.0)))
    out.append(box((9.9, 16.5), (23.3, 29.9), (26.1, 26.5)))
    out.append(box((9.9, 16.5), (23.3, 29.9), (31.8, 34.0)))
    out.append(ladder_truss((0.0, 0.0, 0.0), 14.6, 22.2, 0.0, 26.5))
    # the galleries (inner radius, from, to, height, the rail's openings)
    for (r0, a0, a1, z, gaps) in (
            (36.9, 111, 249, 9.0, [(139, 147)]),
            (40.3, 111, 169, 18.0, [(146, 154)]), (40.3, 191, 249, 18.0, [(196, 204), (242, 249)]),
            (41.2, 111, 169, 26.5, [(111, 117), (146, 154)]), (41.2, 191, 214, 26.5, []),
            (38.6, -31, 25, 9.0, [(-31, -25), (-6, 0)]),
            (40.3, -69, 29, 18.0, [(-69, -61), (-6, 0), (5, 13), (23, 29)]),
            (41.2, 5, 27, 26.5, [(5, 12.5), (20, 27)])):
        arc(r0, 45.0, a0, a1, (z - 0.4, z))
        rail(r0, a0, a1, z, gaps)
    for (r, deg, z0, top) in ((40.1, 150, 18.0, 26.5), (37.5, -28, 0.0, 9.0), (39.2, -3, 9.0, 18.0), (40.1, 9, 18.0, 26.5)):
        out.append(ladder_truss((0.0, 0.0, math.radians(deg)), r, 0.0, z0, top))
    # the two flights
    out.append(ramp_between((-14.6, 32.0), (-28.8, 22.4), 1.9, 0.0, 9.0, -0.8))
    out.append(ramp_between(pol(38.5, 224), pol(38.9, 201.5), 1.45, 9.0, 18.0, 8.2))
    arc(37.4, 40.6, 197.5, 201.8, (17.6, 18.0))
    # the rope bridges: four sagging slabs between their ropes
    for (a, b, z, sag) in ((pol(41.0, 246), pol(41.0, -66), 17.98, 1.7), (pol(41.8, 113.5), (9.9, 27.2), 26.48, 1.7),
                           ((16.4, 27.0), pol(41.8, 24), 26.48, 1.6), ((16.4, 27.6), pol(40.9, 26.5), 17.98, 1.6)):
        pts = []
        for k in range(7):
            u = k / 6
            pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, z - sag * 4 * u * (1 - u)))
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = -(b[1] - a[1]) / ln * 1.95, (b[0] - a[0]) / ln * 1.95
        for k, (p, q) in enumerate(zip(pts[:-1], pts[1:])):
            lo, hi = (p, q) if p[2] <= q[2] else (q, p)
            out.append(ramp_between(lo[:2], hi[:2], 1.8, lo[2], hi[2], round(lo[2] - 0.4, 2)))
            for s in (-1, 1):
                p1, q1 = p, q
                if k == 0:
                    p1 = tuple(p[i] + (q[i] - p[i]) * 0.3 for i in range(3))
                if k == 5:
                    q1 = tuple(p[i] + (q[i] - p[i]) * 0.7 for i in range(3))
                out.append(seg_box((p1[0] + s * nx, p1[1] + s * ny), (q1[0] + s * nx, q1[1] + s * ny), 0.12,
                                   (round(lo[2] - 0.4, 2), round(hi[2] + 3.0, 2))))
    # the captain's cabin: the floor, the front, the side walls with their doors, the roof deck with its crest
    ox = -44.3
    out.append(box((-45.0, ox + 9.6), (-8.7, 8.7), (17.4, 18.0)))
    out.append(box((ox + 9.4, ox + 10.2), (-8.8, 8.8), (17.4, 26.2)))
    for s in (-1, 1):
        ys = tuple(sorted((s * 8.4, s * 8.9)))
        out += [box((ox + 4.9, ox + 9.6), ys, (17.6, 26.2)), box((-45.0, ox + 0.9), ys, (17.6, 26.2)),
                box((ox + 0.9, ox + 4.9), ys, (24.6, 26.2))]
        out.append(cyl((ox + 7.4, s * 6.6), 0.6, (-0.5, 17.6)))
    out.append(box((-45.0, ox + 10.75), (-8.9, 8.9), (26.0, 26.5)))
    out.append(box((ox + 10.35, ox + 10.75), (-8.9, 8.9), (26.5, 31.0)))
    out.append(cyl((ox + 6.2, 0.0), 0.9, (26.4, 30.0)))
    out.append(box((ox + 0.9, ox + 5.1), (-1.7, 1.7), (17.9, 20.2)))
    # the band's life: the counting table and its coffers, the map wall, the card table, the bunks
    out.append(box((-33.7, -30.3), (-3.7, 3.7), (0.0, 2.9)))
    for (x, y) in ((-33.8, 5.8), (-33.6, -6.0), (-35.6, -8.4), (-35.6, 8.6)):
        out.append(box((x - 1.5, x + 1.5), (y - 1.0, y + 1.0), (0.0, 2.2)))
    mx, my = pol(38.9, 209)
    out.append(frame_box((mx, my, math.radians(119.0)), (-4.7, 4.7), (-0.3, 0.3), (0.0, 7.3)))
    out.append(cyl((-24.4, -26.0), 2.1, (0.0, 2.7)))
    for deg in (-24, -10, 4, 18):
        out.append(frame_box((0.0, 0.0, math.radians(deg)), (42.0, 44.0), (-3.4, 3.4), (9.0, 10.4)))
        out.append(frame_box((0.0, 0.0, math.radians(deg)), (42.0, 44.0), (-3.4, 3.4), (13.4, 14.2)))
    # the goods
    for (x, y, s, h) in ((16.0, -36.4, 3.0, 5.6), (19.6, -34.0, 3.0, 5.6), (23.2, -31.0, 2.8, 2.8), (-14.2, -36.6, 2.9, 5.2),
                         (-17.6, -34.6, 2.6, 2.6), (-32.6, 19.4, 2.8, 5.0), (14.0, 35.6, 3.0, 5.2), (17.6, 33.4, 2.7, 2.7)):
        out.append(box((round(x - s / 2, 2), round(x + s / 2, 2)), (round(y - s / 2, 2), round(y + s / 2, 2)), (-0.2, h)))
    for (x, y) in ((19.0, -28.6), (-20.6, -32.4), (-22.6, 31.6), (-19.8, 33.4)):
        out.append(cyl((x, y), 1.15, (-0.2, 3.0)))
    for (x, y) in ((-35.4, -14.0), (-35.0, 14.8)):
        out.append(cyl((x, y), 1.4, (-0.2, 2.2)))
    for (r, deg, z, s) in ((42.8, 157, 9.0, 1.2), (42.8, 234, 9.0, 1.2), (43.2, 239, 9.0, 1.0), (43.7, 128, 18.0, 0.7),
                           (43.7, 211, 18.0, 0.7), (43.9, 17, 26.5, 0.6)):
        out.append(cyl(pol(r, deg), s, (z, z + 2.4)))
    # the rock column, the stalagmites, the lantern posts by both mouths
    out.append(cyl((23.4, 35.6), 2.5, (-0.5, 38.0)))
    for (x, y) in ((41.6, 13.0), (42.6, 7.4), (41.8, -8.0), (-41.0, 13.6), (-20.6, 36.6), (32.0, -27.6), (35.4, -22.6),
                   (27.6, 33.6), (-31.0, -29.0), (38.6, -14.6)):
        out.append(cyl((x, y), 1.0, (-2.0, 3.0)))
    for (x, y) in ((-11.0, -41.0), (11.4, -40.8), (-11.0, 41.0), (11.4, 40.8)):
        out.append(cyl((x, y), 0.4, (-0.3, 6.0)))
    return out


# Szepczące Łąki -> Mroczna Puszcza, the smugglers' den in Ścieżka Przemytników's hall (Data/Terrain/Tunnels: r 45, 40
# high, `dock` its lagoon): the two-master at the quay under the lantern crane, three storeys of galleries joined by rope
# bridges, the captain's cabin on the left wall, the square, the goods, the waterfall. The origin is the hall's middle on
# its floor, -Y toward the Meadows' mouth.
PREPARED['world_smuggler_den_01'] = {
    'art': 'kryjowka-przemytnikow/v02.glb', 'source': 'swiat.kryjowka-przemytnikow v02', 'prefix': 'kryjowka',
    'art_build': 'kryjowka-przemytnikow/v02_build.py',
    'drop': ['world_smuggler_den_01__ref'],
    'mats': dict(R13_MATS, **{
        'kamien': 'Rock', 'kamien2': 'Rock', 'kamien3': 'Rock', 'fala': 'Glass', 'fala2': 'Glass', 'farba': 'SmoothPlastic',
        'glina': 'SmoothPlastic', 'j_fiolet': 'Fabric', 'j_nieb': 'Fabric', 'j_szafran': 'Fabric', 'j_teal': 'Fabric',
        'j_wino': 'Fabric', 'ksiezyc': 'Neon', 'mokre': 'Wood', 'moneta': 'Metal', 'pas': 'WoodPlanks', 'pas2': 'WoodPlanks',
        'rufa': 'WoodPlanks', 'rufa2': 'WoodPlanks', 'skrzynia': 'WoodPlanks', 'skrzynia2': 'WoodPlanks', 'szklo': 'Glass',
        'zielen': 'Fabric'}),
    'transparent': {'kryjowka_fala': 0.25, 'kryjowka_fala2': 0.25},
    'shadowless': ['kryjowka_lina', 'kryjowka_siec', 'kryjowka_farba', 'kryjowka_papier', 'kryjowka_moneta',
                   'kryjowka_ogien', 'kryjowka_okno', 'kryjowka_ksiezyc', 'kryjowka_fala', 'kryjowka_fala2', 'kryjowka_piana'],
    'lights': [light(p, rng, br, '#FFA85A', lamp=False) for p, rng, br in [
        ((-33.4, -8.0, 30.7), 30, 1.3), ((-33.4, 8.0, 30.7), 30, 1.3), ((-39.8, 0.0, 23.6), 18, 1.2),
        ((-36.0, -6.6, 13.4), 20, 1.2), ((-36.0, 6.6, 13.4), 20, 1.2), ((23.6, 20.8, 11.6), 26, 1.3),
        ((30.3, 20.2, 11.4), 26, 1.3), ((27.6, -5.5, 8.7), 20, 1.2), ((37.5, -3.5, 2.8), 16, 1.1),
        ((28.6, -11.4, 4.2), 20, 1.1), ((15.8, -6.8, 4.2), 16, 1.1), ((16.0, 19.6, 4.9), 16, 1.1),
        ((13.2, 26.6, 30.1), 26, 1.3), ((-12.2, -41.0, 6.4), 20, 1.2), ((12.2, -41.0, 6.4), 20, 1.2),
        ((-12.2, 41.0, 6.4), 20, 1.2), ((12.2, 41.0, 6.4), 20, 1.2), ((-24.8, -25.6, 4.4), 14, 1.1),
        ((33.1, -22.3, 15.4), 20, 1.1), ((37.7, 15.6, 23.9), 20, 1.1)]] + [
        light((26.0, 13.0, 34.0), 40, 0.7, '#B8D4FF', lamp=False)],
    'collide_fn': den_collision,
}
# (end kryjowka-przemytnikow)

# prepared: stara-sztolnia
def adit_collision(objs, spec):
    """The old adit's winch hall (its build_v02.py: shaft, lift, big_wheel, tracks, platform, gallery, crusher, hut,
    frames, story, cavein): the incline up to the high platform behind its invisible rails, the siding, the gallery, the
    broken bridge and its stub, the wall round the glowing shaft with the ladder out of it, the wheel, the lift tower,
    the props, the hut, the crusher, the carts and the rock."""
    out = []
    high, mid, low = 28.0, 22.0, 11.3
    r0, half = 34.0, 2.8

    def pol(deg, r):
        a = math.radians(deg)
        return (round(r * math.cos(a), 2), round(r * math.sin(a), 2))

    def inward(deg, r):  # the art's `place(pol(deg, r), rz=face_in(deg))`: local -y to the hall's middle
        x, y = pol(deg, r)
        return (x, y, math.radians(deg - 90.0))

    def inc_z(deg):
        if deg <= 36:
            return 0.35 + 14.15 * max(0.0, (deg + 66.0) / 102.0)
        return min(high, 14.5 + (high - 14.5) * (deg - 36.0) / 76.0)

    # the incline, its rails (open at the siding, the hut's ladder and the gallery's ladder)
    n = 36
    for k in range(n):
        d0, d1 = -66.0 + 178.0 * k / n, -66.0 + 178.0 * (k + 1) / n
        za, zb = inc_z(d0), inc_z(d1)
        a, b = pol(d0 - 0.4, r0), pol(d1 + 0.4, r0)
        dz = (zb - za) * 0.08
        out.append(ramp_between(a, b, half, za - dz, zb + dz, -0.5 if za < 4.5 else round(za - 1.1, 2)))
        m = (d0 + d1) / 2
        for r, open_ in ((r0 - half - 0.2, m < -44 or 6.0 < m < 24.0), (r0 + half + 0.2, m < -44 or 17.0 < m < 23.0)):
            if not open_ and m < 108.0:
                out.append(seg_box(pol(d0, r), pol(d1, r), 0.15, (round(za - 1.0, 2), round(zb + 4.0, 2))))
    out.append(ramp_between(pol(-68.2, r0), pol(-65.5, r0), half, 0.0, 0.42, -0.5))
    for a in (-42, -26, -10, 6, 22, 36, 48, 75, 111.5):
        for s in (-1, 1):
            z = inc_z(a)
            if z > 4.0:
                out.append(cyl(pol(a, r0 + s * 2.4), 0.6, (-0.3, round(z - 1.2, 1))))
    # the siding to the crusher, railed on the hall's side
    side = [pol(13.5, 32.0), (29.0, 10.6), (27.0, 13.2)]
    for a, b in zip(side[:-1], side[1:]):
        out.append(seg_box(a, b, 2.5, (low - 1.0, low)))
    out.append(seg_box((30.8, 3.9), (28.7, 6.4), 0.15, (9.6, 15.0)))
    out.append(seg_box((28.7, 6.4), (27.0, 9.0), 0.15, (10.3, 15.0)))
    out.append(seg_box((27.0, 9.0), (23.6, 13.4), 0.15, (10.3, 15.0)))
    out.append(seg_box((23.6, 13.4), (27.6, 16.4), 0.4, (10.3, 15.0)))
    # the gallery along the east wall, the bridge out over the hall as far as its break, the stub over the way
    n = 8
    for k in range(n):
        a = -10.0 + 42.0 * (k + 0.5) / n
        w = 42.0 * math.tan(math.radians(21.0 / n)) + 0.05
        out.append(frame_box((0.0, 0.0, math.radians(a)), (36.9, 42.0), (-w, w), (mid - 0.5, mid)))
        if a < 16.0:
            out.append(frame_box((0.0, 0.0, math.radians(a)), (36.8, 37.0), (-w, w), (mid, mid + 4.0)))
    out.append(frame_box((0.0, 0.0, math.radians(-10.2)), (36.9, 42.0), (-0.3, 0.0), (mid, mid + 4.0)))
    out.append(box((5.4, 34.6), (17.2, 22.8), (mid - 0.8, mid)))
    out.append(box((5.4, 31.6), (16.9, 17.2), (mid - 0.8, mid + 4.0)))
    out.append(box((5.4, 31.6), (22.8, 23.1), (mid - 0.8, mid + 4.0)))
    out.append(box((-15.9, -7.6), (17.2, 22.8), (mid - 0.8, mid)))
    out.append(box((-16.1, -7.6), (16.9, 17.2), (mid - 0.8, mid + 4.0)))
    out.append(box((-16.1, -7.6), (22.8, 23.1), (mid - 0.8, mid + 4.0)))
    out.append(box((-16.2, -15.9), (16.9, 23.1), (mid - 0.8, mid + 4.0)))
    for x in (11.2, -12.4):
        for s in (-1, 1):
            out.append(cyl((x, round(20.0 + s * 2.6, 2)), 0.6, (-0.3, 20.6)))
    # the high platform: a U round the lift tower, walled on every side but the incline's and the ladder's
    for x, y in (((-15.9, -9.6), (21.6, 33.6)), ((-24.4, -15.9), (29.6, 33.6)), ((-31.0, -24.1), (20.0, 29.6))):
        out.append(box(x, y, (high - 1.0, high)))
    out.append(box((-26.2, -23.6), (28.6, 31.4), (high - 1.0, high)))  # where the two arms meet by the tower's corner
    top = (high - 1.0, high + 4.0)
    for x, y in (((-16.2, -15.9), (21.4, 29.9)), ((-22.8, -15.9), (29.4, 29.7)), ((-24.3, -24.0), (19.8, 28.0)),
                 ((-31.2, -24.0), (19.8, 20.1)), ((-31.3, -31.0), (19.8, 29.8)), ((-31.2, -26.2), (29.5, 29.8)),
                 ((-24.6, -24.3), (31.4, 33.8)), ((-24.6, -11.0), (33.6, 33.9)), ((-9.6, -9.3), (21.4, 28.4)),
                 ((-16.0, -13.6), (21.4, 21.7)), ((-10.8, -9.4), (21.4, 21.7))):
        out.append(box(x, y, top))
    for x, y in ((-11.9, 25.6), (-12.9, 33.0)):
        out.append(cyl((x, y), 1.0, (-0.3, 26.9)))
    out += [cyl((-29.6, 27.6), 1.1, (high, high + 2.9)), box((-29.5, -27.3), (24.3, 26.5), (high, high + 2.2)),
            box((-22.4, -16.8), (29.8, 33.2), (high, high + 3.9))]
    # the ladders: the incline to the gallery, the stub to the platform, the incline to the hut
    hut = inward(-32.0, 33.8)
    out.append(ladder_truss((0.0, 0.0, math.radians(20.0)), 36.5, 0.0, 12.3, mid))
    out.append(ladder_truss((0.0, 0.0, 0.0), -12.2, 20.7, mid, high))
    out.append(ladder_truss(hut, -7.6, 1.7, 6.8, 14.0))
    # the shaft: its wall, 6 high, on every edge; the ladder out of the glow by the torn bay, level with the wall's top
    for x, y in (((-16.6, -16.0), (-22.4, 28.6)), ((-20.1, -16.0), (-22.6, -22.0)), ((-20.1, -19.5), (-28.6, -22.0)),
                 ((-31.6, -19.5), (-28.6, -28.0)), ((-31.6, -16.0), (28.0, 28.6)), ((-31.6, -31.0), (-28.6, -16.9)),
                 ((-31.6, -31.0), (16.9, 28.6)), ((-37.6, -31.0), (-17.5, -16.9)), ((-37.6, -31.0), (16.9, 17.5)),
                 ((-37.6, -37.0), (-17.5, 17.5))):
        out.append(box(x, y, (-1.0, 6.0)))
    out.append(ladder_truss((0.0, 0.0, 0.0), -17.6, 12.0, -22.0, 6.0))
    # the wheel in it, its axle, the lift's drum, the bearing on the edge
    for z0, z1, w in ((-17.0, -13.0, 11.0), (-13.0, -7.0, 17.5), (-7.0, 1.0, 22.5), (1.0, 15.0, 25.0), (15.0, 23.0, 22.5),
                      (23.0, 29.0, 17.5), (29.0, 33.0, 11.0)):
        out.append(box((-29.5, -24.5), (-w, w), (z0, z1)))
    out += [box((-40.0, -29.5), (-1.2, 1.2), (6.8, 9.2)), box((-24.5, -15.6), (-2.2, 2.2), (5.8, 10.2)),
            box((-15.9, -14.5), (-4.6, 4.6), (-0.3, 4.0)), box((-15.9, -14.5), (-2.6, 2.6), (4.0, 9.8)),
            box((-42.0, -38.2), (-3.6, 3.6), (-0.3, 6.6))]
    # the lift tower's posts and its stuck cage
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append(box((round(-20.0 + sx * 2.9 - 0.5, 2), round(-20.0 + sx * 2.9 + 0.5, 2)),
                           (round(25.0 + sy * 3.5 - 0.5, 2), round(25.0 + sy * 3.5 + 0.5, 2)), (-14.0, 35.6)))
    out.append(box((-22.3, -17.7), (22.2, 27.8), (12.9, 19.2)))
    # the hut (its door shut) on its stilts, the landing with its rails
    out.append(frame_box(hut, (-6.6, 3.8), (-3.4, 3.4), (13.5, 14.0)))
    out.append(frame_box(hut, (-3.8, 3.8), (-3.4, 3.4), (14.0, 20.5)))
    for s in (-1, 1):
        out.append(frame_box(hut, (-6.6, -3.8), tuple(sorted((s * 3.1, s * 3.4))), (14.0, 17.0)))
        for sx in (-1, 1):
            p = frame_pt(hut, sx * 3.2, s * 3.0)
            out.append(cyl((round(p[0], 2), round(p[1], 2)), 0.5, (-0.3, 13.4)))
    out.append(frame_box(hut, (-6.6, -6.3), (-3.4, 0.4), (14.0, 17.0)))
    # the crusher with its ore, the carts
    mill = inward(38.0, 28.6)
    out.append(frame_box(mill, (-3.6, 3.9), (-3.0, 3.0), (-0.3, 9.4)))
    p = frame_pt(mill, 0.4, -4.1)
    out.append(cyl((round(p[0], 2), round(p[1], 2)), 1.5, (-0.3, 1.2)))
    for x, y, rz, z in ((13.6, -24.6, 0.75, (-0.2, 3.9)), (19.0, -19.6, 0.6, (-0.2, 3.4)), (23.4, -14.0, 1.25, (-0.2, 4.0)),
                        (17.6, 11.8, -0.75, (-0.2, 3.9)), (14.6, 20.0, 0.0, (mid, mid + 3.9)), (7.0, 20.0, 0.0, (mid, mid + 3.9))):
        out.append(frame_box((x, y, rz), (-2.8, 2.8), (-1.7, 1.7), z))
    out.append(box((1.3, 4.2), (18.6, 21.8), (11.0, 19.0)))
    # the great props, the portals' posts, the boarded-up tunnel
    for a in (-46, -17, 36.5, 118, 145, 168, 192, 215, 236):
        out.append(cyl(pol(a, 40.7), 1.2, (-0.3, 36.0)))
    for a in (math.degrees(math.atan2(-41.7, -5.0)), math.degrees(math.atan2(41.9, -2.8))):
        f = inward(a, 39.6)
        for s in (-1, 1):
            p = frame_pt(f, s * 10.3, 0.0)
            out.append(cyl((round(p[0], 2), round(p[1], 2)), 1.2, (-0.3, 17.0)))
    out.append(frame_box(inward(119.0, 40.6), (-3.8, 3.8), (-0.6, 1.0), (-0.3, 8.5)))
    # the bench with the helmets, the tally slab, the stores under the incline
    out.append(box((-16.1, -14.3), (-35.8, -26.3), (-0.2, 2.9)))
    out.append(frame_box((-19.0, -34.8, math.radians(40.0)), (-2.8, 2.8), (-0.4, 1.6), (-0.3, 7.0)))
    for a, r, s, h in ((22, 38.0, 1.3, 4.6), (24.5, 35.8, 1.1, 2.2), (-24, 28.6, 1.2, 2.4)):
        x, y = pol(a, r)
        out.append(box((round(x - s, 2), round(x + s, 2)), (round(y - s, 2), round(y + s, 2)), (-0.2, h)))
    for a, r in ((9, 28.0), (12, 27.0)):
        out.append(cyl(pol(a, r), 1.15, (-0.2, 2.9)))
    # the cave-in, the crystal wall's front rank and feet, the warm rock by the Ashen portal
    for x, y, z0, z1, r in ((-27.0, -30.8, -1.0, 5.4, 4.0), (-31.0, -26.0, -3.0, 4.4, 3.2), (-23.4, -33.4, -0.5, 5.0, 2.9),
                            (-28.4, -28.8, 4.0, 9.7, 3.0), (-25.2, -32.2, 5.0, 10.2, 2.3), (-31.8, -25.0, 4.0, 8.9, 2.2),
                            (-28.6, -29.6, 9.0, 14.2, 2.1), (-26.6, -25.6, -2.5, 2.2, 2.6), (-20.4, -30.6, -0.5, 1.9, 1.7)):
        out.append(cyl((x, y), r, (z0, z1)))
    for x, y, r, h in ((15.6, 26.0, 2.2, 10.0), (12.8, 27.8, 1.8, 7.5), (18.4, 24.6, 1.8, 8.0), (14.4, 24.0, 1.4, 5.0),
                       (17.2, 23.2, 1.2, 4.0), (11.4, 29.0, 1.4, 4.5)):
        out.append(cyl((x, y), r, (-0.3, h)))
    for a, r in ((52, 31.0), (57, 29.6), (63, 30.4), (69, 31.0)):
        out.append(cyl(pol(a, r), 2.1, (-0.4, 1.5)))
    for a in (49, 53, 58, 62, 67, 72):
        out.append(cyl(pol(a, 39.6), 1.9, (-0.3, 6.0)))
    for a in (79, 109):
        out.append(cyl(pol(a, 41.0), 2.2, (-0.5, 5.0)))
    for a in (-52, -30, -4, 9, 34, 124, 140, 152, 164, 194, 206, 220):
        out.append(cyl(pol(a, 41.2), 1.8, (-0.4, 1.9)))
    return out


# Szepczące Łąki -> Spalone Pustkowia, the winch hall half-way through Stara Sztolnia (Data/Terrain/Tunnels: r 42, 42 high,
# the shaft cut only while the model stands): the winding wheel 50 across in its glowing shaft, the lift tower, the
# track up round the east wall over the Ashen portal to the platform at 28, the gallery and the broken bridge at 22, the
# crusher, the foreman's hut, the crystal wall and the cave-in. The origin is the hall's middle on its floor, -Y toward
# the Meadows.
PREPARED['world_old_adit_01'] = {
    'art': 'stara-sztolnia/v02.glb', 'source': 'swiat.stara-sztolnia v02', 'prefix': 'sztolnia',
    'art_build': 'stara-sztolnia/build_v02.py',
    'drop': ['world_old_adit_01__ref'],
    'mats': dict(R13_MATS, **{
        'helm': 'Metal', 'helm2': 'Metal', 'kreda': 'SmoothPlastic', 'krysztal_m': 'Glass', 'krysztal2': 'Glass',
        'lancuch': 'Metal', 'potok': 'Glass', 'skala_c2': 'Rock', 'swit': 'Neon', 'szyb': 'Slate', 'szyna': 'Metal',
        'zar2': 'Neon'}),
    'transparent': {'sztolnia_potok': 0.25, 'sztolnia_woda': 0.2},
    'shadowless': ['sztolnia_lina', 'sztolnia_mech', 'sztolnia_mech2', 'sztolnia_paproc', 'sztolnia_paproc2',
                   'sztolnia_potok', 'sztolnia_woda', 'sztolnia_kreda', 'sztolnia_ogien', 'sztolnia_okno', 'sztolnia_zar',
                   'sztolnia_zar2', 'sztolnia_swit', 'sztolnia_krysztal', 'sztolnia_grzyb'],
    'lights': [light(p, rng, br, c, lamp=False) for p, rng, br, c in [
        ((-21.0, -17.0, -3.0), 24, 1.4, '#FF5C1A'), ((-21.0, 17.0, -3.0), 24, 1.4, '#FF5C1A'),
        ((-26.5, 0.0, -14.0), 28, 1.6, '#FF5C1A'),
        ((5.2, -38.7, 9.1), 20, 1.3, '#FFA857'), ((-14.2, -36.4, 9.1), 20, 1.3, '#FFA857'),
        ((-12.2, 37.1, 9.1), 20, 1.3, '#FFA857'), ((7.2, 38.4, 9.1), 20, 1.3, '#FFA857'),
        ((19.3, 17.4, 9.0), 24, 1.0, '#4D8CFF'), ((6.3, 25.2, 8.0), 24, 1.0, '#4D8CFF'), ((13.0, 22.5, 20.0), 24, 1.0, '#4D8CFF'),
        ((-16.0, -22.0, 4.8), 14, 1.1, '#FFA857'), ((-16.0, 17.6, 4.8), 14, 1.1, '#FFA857'),
        ((-19.7, 23.9, 17.5), 16, 1.2, '#FFA857'), ((-30.7, 20.3, 32.4), 18, 1.2, '#FFA857'),
        ((-9.9, 21.9, 32.4), 18, 1.2, '#FFA857'), ((11.5, 17.1, 26.1), 18, 1.2, '#FFA857'),
        ((28.8, -11.7, 10.6), 18, 1.2, '#FFA857'), ((30.5, 5.9, 15.1), 18, 1.2, '#FFA857'),
        ((22.4, 21.6, 20.0), 18, 1.2, '#FFA857'), ((18.0, 17.8, 6.9), 16, 1.1, '#FFA857'),
        ((-15.2, -27.0, 3.2), 14, 1.1, '#FFA857'), ((-37.4, -7.9, 15.4), 20, 1.2, '#FFA857')]],
    'collide_fn': adit_collision,
}
# (end stara-sztolnia)


def solid_spans(tree, x, y, gap):
    """The solid stretches (bottom, top) of a mesh on the vertical line at (x, y), highest first: the faces met on the
    way down, a top opening and an underside closing it; a stretch nothing closes stands on the ground (bottom None);
    stretches less than `gap` apart are one (a burrow's niche, a crack)."""
    z, depth, top, out = 200.0, 0, None, []
    while True:
        co, normal, _, _ = tree.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)))
        if co is None:
            break
        if normal.z > 0:
            if depth == 0:
                top = co.z
            depth += 1
        elif depth > 0:
            depth -= 1
            if depth == 0:
                out.append((co.z, top))
        z = co.z - 0.01
    if depth > 0:
        out.append((None, top))
    joined = []
    for low, high in out:
        if joined and joined[-1][0] is not None and joined[-1][0] - high < gap:
            joined[-1] = (low, joined[-1][1])
        else:
            joined.append((low, high))
    return joined


def mesh_solids(objs, opts):
    """Boxes filling the named meshes: over a grid of `step` studs each cell takes the spans most of its nine sample
    lines agree on (columns from `foot` up, and stretches that hang over `head` studs of free room from their
    underside), equal neighbours joined into rectangles (within `tol` of each other where a player gets, up to `reach`
    studs; 5 above it). `keep_out` (x, y): cells left to the caller's own shapes (a path); `level` (x, y) -> a height or
    None: the ground beside a path no higher than that; `solids`: the caller's walked tops { (x, y) -> height or None }
    for the pits: a cell a player could drop into and not jump out of (over `climb` studs down on every side) is filled
    up to `climb` under its lowest way out (`over`: a mesh over a walked top counts, a cliff standing in a basin)."""
    from mathutils.bvhtree import BVHTree
    trees = []
    for ob in objs:
        if any(ob.name.startswith(n) for n in opts['names']):
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
            trees.append(BVHTree.FromBMesh(bm))
            bm.free()
    step, head, foot = opts.get('step', 3.0), opts.get('head', 7.0), opts.get('foot', -1.0)
    reach, tol = opts.get('reach', 22.0), opts.get('tol', 1.2)
    n = int(math.ceil(opts.get('half', 81.0) / step))
    keep, level, walked = opts.get('keep_out'), opts.get('level'), opts.get('solids')
    ground, hanging = {}, {}
    for i in range(-n, n):
        for j in range(-n, n):
            cx, cy = (i + 0.5) * step, (j + 0.5) * step
            if keep and keep(cx, cy):
                continue
            columns, slabs = [], []
            for dx in (-0.33, 0.0, 0.33):
                for dy in (-0.33, 0.0, 0.33):
                    column, slab = None, None
                    for t in trees:
                        for low, high in solid_spans(t, cx + dx * step, cy + dy * step, opts.get('gap', 5.0)):
                            if low is None or low < head:
                                column = high if column is None else max(column, high)
                            elif slab is None or low < slab[0]:
                                slab = (low, high)
                    if column is not None and column > opts.get('zmin', 0.8):
                        columns.append(column)
                    if slab is not None and (column is None or slab[0] > column):
                        slabs.append(slab)
            if len(columns) >= 5:
                top = sorted(columns)[len(columns) // 2]
                lim = level(cx, cy) if level else None
                top = top if lim is None else min(top, lim)
                if top > opts.get('zmin', 0.8):
                    ground[i, j] = top
            if len(slabs) >= 5:
                hanging[i, j] = (sorted(s[0] for s in slabs)[len(slabs) // 2], sorted(s[1] for s in slabs)[len(slabs) // 2])
    climb = opts.get('climb', 5.5)
    if climb:
        level_of = {}
        for i in range(-n - 1, n + 1):
            for j in range(-n - 1, n + 1):
                h = ground.get((i, j), 0.0)
                own = walked((i + 0.5) * step, (j + 0.5) * step) if walked else None
                level_of[i, j] = h if own is None else max(h, own) if opts.get('over') else own
        out = raise_pits(level_of, [c for c in level_of if c[0] in (-n - 1, n) or c[1] in (-n - 1, n)], climb)
        filled = 0
        for c, h in out.items():
            if h > level_of[c] + 0.5 and not (keep and keep((c[0] + 0.5) * step, (c[1] + 0.5) * step)):
                ground[c] = h
                filled += 1
        print('PITS filled', filled)
    boxes = []

    def join(cells, near, make):
        left = set(cells)
        for c in sorted(cells):
            if c not in left:
                continue
            w = 1
            while (c[0] + w, c[1]) in left and near(cells[c], cells[c[0] + w, c[1]]):
                w += 1
            h = 1
            while all((c[0] + k, c[1] + h) in left and near(cells[c], cells[c[0] + k, c[1] + h]) for k in range(w)):
                h += 1
            rect = [(c[0] + k, c[1] + m) for k in range(w) for m in range(h)]
            left -= set(rect)
            z = make([cells[q] for q in rect])
            boxes.append(box((c[0] * step, (c[0] + w) * step), (c[1] * step, (c[1] + h) * step),
                             (round(z[0], 1), round(z[1], 1))))

    def allowed(top):
        return tol if top < reach else 5.0
    join(ground, lambda a, b: abs(a - b) < allowed(min(a, b)),
         lambda t: (foot, min(t) if min(t) < reach else sum(t) / len(t)))
    join(hanging, lambda a, b: abs(a[0] - b[0]) < 2.5 and abs(a[1] - b[1]) < 6.0,
         lambda t: (sum(q[0] for q in t) / len(t), sum(q[1] for q in t) / len(t)))
    print('SOLIDS', len(ground), 'cells', len(hanging), 'hanging,', len(boxes), 'boxes')
    return boxes


def path_height(paths, extra=0.0):
    """(x, y) -> the walked height of the climbing paths [(half width, points)] there, None off them."""
    def f(x, y):
        best = None
        for half, pts in paths:
            for a, b in zip(pts, pts[1:]):
                d = seg_dist(x, y, a, b)
                if d <= half + extra and (best is None or d < best[0]):
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
                    best = (d, a[2] + (b[2] - a[2]) * t)
        return best and best[1]
    return f


def path_shapes(paths):
    """The climbing paths [(half width, points)] as wedges with a round landing at every inner point and at the ends
    that stand over the ground."""
    out = []
    for half, pts in paths:
        for a, b in zip(pts, pts[1:]):
            out.append(ramp_between(a, b, half, a[2], b[2], -1.0))
        for p in pts:
            if p[2] > 1.0:
                out.append(cyl((p[0], p[1]), half, (-1.0, round(p[2], 1))))
    return out


def path_level(paths, margin=0.6, step=3.0):
    """(x, y) -> how high a grid cell of `step` studs there may stand under and beside the climbing paths: a hair under
    the lowest walked height over the cell (no slot is left between a path's wedge and its bank), None off them."""
    near = path_height(paths, margin)

    def f(x, y):
        z = [near(x + dx * step / 2, y + dy * step / 2) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        z = [q for q in z if q is not None]
        return min(z) - 0.15 if z else None
    return f


def root_boxes(calls, least=0.9):
    """The art's `root` limbs (their points, start and end radius) as low walls one walks round or jumps onto: a box
    along every stretch whose radius is over `least`, from under the ground to the root's back."""
    out = []
    for a, _, xf in calls:
        pts, r0, r1 = a[0], a[1], a[2]
        n = len(pts) - 1
        for i in range(n):
            r = r0 + (r1 - r0) * (i + 0.5) / n
            p, q = Vector(pts[i]), Vector(pts[i + 1])
            if r < least or min(p.z, q.z) > 9.0 or (p.xy - q.xy).length < 1.0:
                continue
            for k in range(2):
                u, v = p.lerp(q, k / 2), p.lerp(q, (k + 1) / 2)
                top = min(u.z, v.z) + r * 0.8
                b = seg_box(u, v, r * 0.8, (round(min(u.z, v.z) - 3.0, 1), round(top, 1)))
                out.append(b)
    return out


PREPARED_MATS = dict(R13_MATS)
# prepared: klify-nietoperzy
def klify_collision(objs, spec):
    """v02: the bedded rock as it stands (mesh_solids: the towers, the gate's arch and the window from their undersides,
    the great roost open to its back wall; the earth is the terrain: `relief`); the ledge up the east side as three
    wedges, its two landings and the lookout, a slab over the first landing with its solid back; the witch's shelf and
    the five steps to it, her cauldron, stump, table, bed and posts; the fangs, the broken stalagmites and fallen
    stalactites, the scree's boulders. The rim's stones, bats, bones, mushrooms and guano have none."""
    ns = art_namespace('klify-nietoperzy/build.py')
    legs, perch, pz = ns['LEGS'], ns['PERCH'], ns['PERCH_Z']
    walk = path_height([(3.5, leg) for leg in legs])
    flats = [((33.4, 49.8), (19.0, 30.0), 9.0), ((41.0, 57.0), (-31.0, -21.6), 18.0), ((36.6, 56.4), (20.6, 35.6), 27.0)]
    shelf = [((-44.5, -30.0), (-4.5, 8.0), pz), ((-44.5, -34.0), (-8.0, 11.5), pz), ((-34.0, -31.5), (-6.5, 9.5), pz)]

    def walked(x, y):
        z = [z for (x0, x1), (y0, y1), z in flats + shelf if x0 - 0.5 < x < x1 + 0.5 and y0 - 0.5 < y < y1 + 0.5]
        z += [top for (cx, cy), (hx, hy), _, top in ns['STAIR'] if abs(x - cx) < hx and abs(y - cy) < hy]
        return min(z) if z else walk(x, y)

    near = path_height([(3.5, leg) for leg in legs], 2.0)
    out = mesh_solids(objs, {'names': ['klify_skaly_'], 'keep_out': lambda x, y: walked(x, y) is not None, 'solids': walked,
                             'zmin': 1.6, 'level': lambda x, y: near(x, y) and near(x, y) - 0.3 if x < 50 else None})
    for a, b in legs:
        out.append(ramp_between(a, b, 3.5, a[2], b[2], -1.0))
    for (x0, x1), (y0, y1), z in flats[:2] + shelf:
        out.append(box((x0, x1), (y0, y1), (-1.0, z)))
    (x0, x1), (y0, y1), z = flats[2]
    out.append(box((x0, x1), (y0, y1), (21.6, z)))
    out.append(box((50.0, x1), (y0, y1), (-1.0, 21.6)))
    out.append(box((56.8, 59.6), (20.0, 35.6), (-1.0, 27.5)))
    out.append(box((59.0, 64.5), (20.5, 27.0), (-1.0, 25.5)))  # a slot behind the lookout, too deep to jump out of (tools/world_audit)
    for (cx, cy), (hx, hy), rot, top in ns['STAIR']:
        out.append(rotated_box(cx, cy, hx, hy, (-1.0, top), round(math.degrees(rot), 1)))
    out += [cyl(ns['CAULDRON'], 1.7, (pz, pz + 3.1)), cyl((-38.0, -2.4), 0.9, (pz, pz + 1.4)), cyl((-32.0, 2.4), 0.4, (pz, pz + 8.5)),
            cyl(ns['POLE'], 0.5, (pz - 1.0, pz + 14.0)),
            cyl((-32.4, 10.2), 0.4, (pz, pz + 8.5)), rotated_box(-41.6, 1.4, 2.5, 1.0, (pz, pz + 1.9), 83.1),
            rotated_box(-38.6, 8.0, 2.7, 1.4, (pz, pz + 0.6), 11.5), cyl((-26.6, -23.6), 0.4, (-1.0, 6.0))]
    for (x, y), (tx, ty), h, r in ns['FANGS']:
        out.append(cyl((x, y), round(r * 1.3, 2), (-1.0, 3.0)))
        out.append(cyl((round(x + (tx - x) * 0.3, 2), round(y + (ty - y) * 0.3, 2)), round(r * 0.85, 2), (3.0, round(h * 0.6, 1))))
    for x, y, r, h in ns['STUMPS']:
        out.append(cyl((x, y), round(r * 1.2, 2), (-1.0, round(ns['gz'](x, y) + h, 1))))
    for x, y, L, r, yaw, _ in ns['FALLEN']:
        c, s_ = math.cos(yaw), math.sin(yaw)
        for t0, t1 in ((0.0, 0.42), (0.42, 0.78)):
            u, half, q = (t0 + t1 - 1) / 2 * L, (t1 - t0) / 2 * L, r * (1 - 0.82 * t0)
            out.append(rotated_box(round(x + c * u, 2), round(y + s_ * u, 2), round(half, 2), round(q * 0.85, 2),
                                   (-1.0, round(ns['gz'](x, y) + q * 1.5, 1)), round(math.degrees(yaw), 1)))
    for x, y, h, _, r in ns['TREES'][:2]:
        z = -1.0 if y < 0 else 26.0
        out.append(cyl((x, y), r, (z, z + 9.0)))
    return out


PREPARED['world_bat_cliffs_01'] = {
    # Mroczna Puszcza, Klify Nietoperzy (duskwood_bloodcliffs, 38-45), v02: towers of tilted, jointed rust-red beds with
    # slate seams (17-73) round a bowl, a natural arch over the way in, a trail to the great roost at the back (a cave with
    # bats in clusters), the Elite's place before it between two stone fangs, the marsh witch's shelf in the west, the
    # switchback ledge up the east side to a lookout 27 over the bowl. The origin is the bowl's middle at its floor; the
    # red is rust, nothing runs down the rock but pale guano.
    'art': 'klify-nietoperzy/v02.glb', 'source': 'swiat.klify-nietoperzy v02', 'prefix': 'klify',
    'drop': ['world_bat_cliffs_01__ref'],
    'mats': dict(PREPARED_MATS, gardziel='Slate', polka='Slate', rdza='Slate', rdza2='Slate', rdza3='Slate', rdza_c='Slate',
                 lupek='Slate', lupek2='Slate', grzyb='Neon', grzyb2='Neon', trzon='SmoothPlastic', guano='SmoothPlastic',
                 guano2='SmoothPlastic', guano3='Ground', ziemia4='Ground', opar='Neon', tarcza='Wood', tarcza2='Wood', stal='Metal', ziemia2='Ground', ziemia3='Ground', sciezka='Ground', sciezka2='Ground', woda='Glass',
                 nietoperz='SmoothPlastic', skrzydlo='SmoothPlastic', oko='Neon', glina='SmoothPlastic', glina2='SmoothPlastic',
                 ziolo='Grass', ziolo2='Grass', wywar='Neon', skora='Fabric', skora2='Fabric', plotno='Fabric',
                 drewno='Wood', drewno2='Wood', wegiel='Wood', kosc2='SmoothPlastic', swieca='SmoothPlastic'),
    'transparent': {'klify_woda': 0.15, 'klify_oko': 0.35, 'klify_opar': 0.65},
    'shadowless': ['klify_guano', 'klify_guano2', 'klify_guano3', 'klify_opar', 'klify_grzyb', 'klify_grzyb2', 'klify_ogien', 'klify_oko', 'klify_wywar', 'klify_woda',
                   'klify_sciezka', 'klify_sciezka2'],
    'relief': {'names': ['klify_niecka'], 'step': 2.5, 'least': 0.05, 'down': 0.4},
    'lights': [lamp(p, 14, 1.2) for p in [(33.9, 28.0, 10.5), (55.0, -28.0, 19.6), (38.8, 33.6, 28.6), (31.2, -29.6, 1.8),
                                          (-24.8, -24.2, 5.3)]] + [
        light((-39.6, 1.6, 10.0), 24, 2.2, '#FFA35C', lamp=False), light((-30.8, -4.8, 11.0), 30, 3.4, '#78F050', lamp=False),
        light((-29.0, -1.2, 21.8), 22, 2.0, '#78F050', lamp=False),
        light((5.0, 45.0, 9.0), 34, 2.2, '#8C96F0', lamp=False), light((5.0, 32.0, 6.0), 22, 1.0, '#A6B0FF', lamp=False)] + [
        light(p, 10, 0.7, '#8033FF', lamp=False) for p in [(-18.7, 35.8, 3.1), (-36.8, 27.3, 3.1), (28.8, 36.3, 3.1), (-21.7, -36.6, 3.1)]],
    'clusters': [{'names': ['klify_piarg'], 'gap': 0.0, 'min': 2.2, 'minh': 1.2, 'z0': -0.5, 'low': 1.0}],
    'collide_fn': klify_collision,
}
# (end klify-nietoperzy)

# prepared: gawra-czarnych
def gawra_collision(objs, spec):
    """v02: the rock faces, the tors and the lair's open mouth from the art's meshes (the earth is the terrain: `relief`); the
    six earth ramps as wedges; the hollow trunk on the floor as its walls, its back and its side door's lintel, walked
    through and along the top, the fallen stem leading onto it; the raided bee tree, the clawed trunks, the boulders, the
    stem over the brook; the living giants' boles, the earth over their dens and their outer roots; the hunter's seat with
    its climbable ladder. Honey, bones, brambles, ferns, bedding and the brook have none."""
    ns = art_namespace('gawra-czarnych/build.py')
    paths = ns['RAMPS']
    walk, level = path_height(paths, 0.4), path_level(paths)
    out = mesh_solids(objs, {'names': ['gawra_skaly', 'gawra_turnie'], 'solids': walk, 'level': level, 'tol': 1.0})
    out += path_shapes(paths)
    ground = ns['ground_z']
    # the hollow trunk: local x along it from the root end, y to its left (the side door is on the right)
    (ax, ay), (bx, by) = ns['LOG']
    log = (ax, ay, math.atan2(by - ay, bx - ax))
    c, L = ns['LOG_Z'], math.hypot(bx - ax, by - ay)
    d0, d1 = L * 4 / 9, L * 6 / 9
    for x, y, z in (((-1.2, L), (6.0, 8.2), (-1.0, c + 3.8)), ((-1.2, L), (4.9, 6.0), (-1.0, 1.7)), ((-1.2, L), (5.2, 7.2), (c + 3.6, c + 6.6)),
                    ((-1.2, d0), (-8.2, -6.0), (-1.0, c + 3.8)), ((d1, L), (-8.2, -6.0), (-1.0, c + 3.8)),
                    ((-1.2, d0), (-6.0, -4.9), (-1.0, 1.7)), ((d1, L), (-6.0, -4.9), (-1.0, 1.7)), ((-1.2, d0), (-7.2, -5.2), (c + 3.6, c + 6.6)),
                    ((d0, d1), (-7.2, -4.4), (c + 5.0, c + 6.6)), ((d1, L), (-7.2, -5.2), (c + 3.6, c + 6.6)), ((-1.2, L), (-5.2, 5.2), (c + 6.4, c + 8.0))):
        out.append(frame_box(log, x, y, z))
    a, b = ns['BEAM']
    out += [frame_box((a[0], a[1], math.atan2(b[1] - a[1], b[0] - a[0])), (q * k / 4, q * (k + 1) / 4), (-1.1, 1.1),
                      (h - 1.6, h)) for q in [math.hypot(b[0] - a[0], b[1] - a[1])] for k in range(4)
            for h in [a[2] + (b[2] - a[2]) * (k + 0.5) / 4 + 1.1]]
    calls = record_calls(ns, ['clawed', 'boulder', 'giant'], ['rocks', 'small', 'trees'])
    out.append(cyl(ns['BEE'], 3.3, (-1.0, 16.5)))
    for (x, y, h, r, *_), _, _ in calls['clawed']:
        z = ground(x, y)
        out.append(cyl((x, y), round(r * 1.05, 2), (round(z - 1.0, 1), round(z + h * 0.75, 1))))
    for (x, y, r, *_), kw, _ in calls['boulder']:
        z = kw.get('z', ground(x, y))
        out.append(cyl((x, y), round(r * 0.84, 2), (round(z - 1.0, 1), round(z + r * 1.0, 1))))
    out.append(seg_box((16.4, -14.3), (25.6, -10.9), 0.75, (0.0, 1.7)))
    out.append(cyl((9.5, 58.5), 5.6, (20.0, 55.0)))                    # the bole over the lair
    for u in (-15.5, -12.6, 13.0, 16.2):                               # its roots' feet beside the mouth
        out.append(cyl((round(8.0 + u * 1.05, 2), 44.3), 0.9, (-1.0, 9.0)))
    # the giants: bole, the earth their roots hold over the den, the outer roots down to the ground
    for (den, zb, h, r, face, seed), kw, _ in calls['giant']:
        rd = kw.get('rd', 8.2)
        out.append(cyl((den[0], den[1]), round(r * 1.1, 1), (zb + 0.5, zb + 32.0)))
        out.append(cyl((den[0], den[1]), round(rd * 0.8, 1), (zb - 2.6, zb + 0.6)))
        for k in range(13):
            a = face + 0.42 + (math.tau - 0.84) * k / 12
            x, y = den[0] + rd * math.cos(a), den[1] + rd * math.sin(a)
            fz = ground(x, y)
            if fz < zb - 3 and walk(x, y) is None:
                out.append(cyl((round(x, 2), round(y, 2)), 0.7, (round(fz - 1.0, 1), round((zb + fz) / 2 + 1.0, 1))))
    for x, y, h in ns_spruces(ns):
        out.append(cyl((x, y), 0.9, (round(ground(x, y) - 1.0, 1), round(ground(x, y) + h * 0.5, 1))))
    # the seat: its pine, the floor, the rails, the ladder up to the floor's front edge
    z = round(ground(41.0, -43.0), 2)
    seat = (41.0, -43.0, 0.35)
    floor = z + 12.68
    out += [cyl((41.0, -43.0), 1.5, (z - 1.0, z + 24.0)), frame_box(seat, (-4.5, 4.5), (-4.3, 4.4), (floor - 0.5, floor)),
            frame_box(seat, (-4.4, 4.4), (4.0, 4.4), (floor, floor + 2.0)),
            frame_box(seat, (4.1, 4.5), (-4.0, 4.4), (floor, floor + 2.0)),
            frame_box(seat, (-4.5, -4.1), (-3.0, 4.4), (floor, floor + 2.0)),
            ladder_truss(seat, -1.6, -5.35, z, floor)]
    return out


def ns_spruces(ns):
    """The spruces on the banks (x, y, height), those on the fallen trunk left out."""
    calls = record_calls(ns, ['spruce'], ['trees'])['spruce']
    return [(a[0], a[1], a[3]) for a, _, _ in calls if a[4] < 930]


def gawra_cap(x, y):
    """The lair is open to its back wall, the ledge's den to its floor: the banks over them do not lean in."""
    return 0.0 if math.hypot(x - 8.0, y - 54.0) < 11.5 else 7.5 if math.hypot(x - 41.0, y + 20.0) < 9.5 else None


PREPARED['world_bear_hollow_01'] = {
    # Mroczna Puszcza, Gawra Czarnych Niedźwiedzi (duskwood_bearhollow, 21-27), v02: the gorge's blind end as the black
    # bears' home: a giant's hollow trunk lying on the floor (walked through, a side door to the brook), the raided bee
    # tree, the spring's fall with its fishing pool and picked fish, brambles, bears' prints; at the back the Elite's lair,
    # an open mouth of rock under the oldest tree with wild combs under its brow. Two dens under living giants, earth
    # ramps up both banks, a hunter's abandoned seat with a ladder. The origin is the floor's middle, the way in from the
    # front. No blood; the bones are fish and old.
    'art': 'gawra-czarnych/v02.glb', 'source': 'swiat.gawra-czarnych v02', 'prefix': 'gawra',
    'drop': ['world_bear_hollow_01__ref'],
    'mats': dict(PREPARED_MATS, grzyb='Neon', grzyb2='Neon', ogien='Neon', miod='Neon', deska='WoodPlanks', deska2='WoodPlanks',
                 kora_s='Wood', kora_z='Wood', korzen2='Wood', drewno_j='Wood', prochno='Wood', prochno2='Wood', prochno3='Wood',
                 liscie3='Grass', liscie4='Grass', trawa2='Grass', sciolka='Ground', sciolka2='Ground', blotko='Ground',
                 zwir='Pebble', zwir2='Pebble', skala_j='Slate', trzon='SmoothPlastic', jagoda='SmoothPlastic',
                 jagoda2='SmoothPlastic', huba='SmoothPlastic', plaster='SmoothPlastic', plaster_c='SmoothPlastic',
                 oczodol='SmoothPlastic', woda='Glass', woda2='Glass', piana='SmoothPlastic'),
    'transparent': {'gawra_woda': 0.2, 'gawra_woda2': 0.25},
    'shadowless': ['gawra_grzyb', 'gawra_grzyb2', 'gawra_ogien', 'gawra_paproc', 'gawra_paproc2', 'gawra_miod', 'gawra_woda',
                   'gawra_woda2', 'gawra_piana', 'gawra_blotko', 'gawra_trawa2'],
    'relief': {'names': ['gawra_grunt_p', 'gawra_grunt_t'], 'step': 2.5, 'cap': gawra_cap, 'down': 1.6},
    # (2026-12-25, a frame of the game: the hollow stood black under the Duskwood's grey sky: the warm ones twice as bright)
    'lights': [light((14.0, -40.3, 2.0), 22, 2.4, '#FF9E4D', lamp=False), light((8.0, 50.5, 7.0), 34, 2.8, '#FFC070', lamp=False),
               light((-14.1, 8.9, 7.5), 22, 2.0, '#FFC27A', lamp=False), light((-18.6, -19.5, 7.0), 20, 2.0, '#FFB04D', lamp=False),
               light((-29.6, -9.9, 7.5), 20, 1.8, '#FFB04D', lamp=False), light((37.4, -22.0, 14.5), 22, 2.0, '#FFB04D', lamp=False)] + [
        light(p, 8, 0.6, '#40FFDB', lamp=False) for p in [(-3.4, 14.0, 2.3), (25.8, 31.0, 2.6), (-6.0, 41.0, 2.3)]],
    'collide_fn': gawra_collision,
}
# (end gawra-czarnych)

# prepared: zgnily-gaj
def grove_steps(ns):
    ns['giants']()
    ns['mother']()


def gaj_collision(objs, spec):
    """v02: the grove's banks, shelves, crags, the Mother's arms and roots, the pool with its dam and the holes' heaps from the
    art's meshes; the five earth ramps as wedges; the eight giants as leaning boles (four with an open hollow, a ring of
    walls round it); the Mother as a stack of boles, her brow over her open mouth; the twelve shelf fungi climbed by
    jumps as flat boxes; the feet of the root arches, the gravestones, the cart, the well, the chest, the young one, the
    lantern's post. The basin's floor, the slime's channels, pods, toadstools and arms have none."""
    ns = art_namespace('zgnily-gaj/build.py')
    calls = record_steps(ns, ['fungus', 'root'], grove_steps)
    paths, ground = ns['RAMPS'], ns['ground_z']
    walk, level = path_height(paths, 0.4), path_level(paths)
    out = mesh_solids(objs, {'names': ['gaj_grunt', 'gaj_skaly', 'gaj_turnie', 'gaj_matka_rece'],
                             'solids': walk, 'level': level, 'tol': 1.0})
    # under the arms' rising ends one walks: no cell of theirs there
    out = [c for c in out if not (c['kind'] == 'box' and 14.9 < min(abs(c['x'][0]), abs(c['x'][1])) and max(abs(c['x'][0]), abs(c['x'][1])) < 18.1
                                  and 20.9 < c['y'][0] and c['y'][1] < 24.1)]
    out += path_shapes(paths)
    out += [box((-11.4, 11.4), (22.4, 31.0), (-1.0, 0.78)), box((-7.4, 7.4), (20.2, 22.4), (-1.0, 0.8))]   # the pool, its dam
    out += ring_boxes(ns['ELITE'][:2], 18.0, 24, (-1.0, 0.75), 1.3, lambda a: 40.0 < a < 140.0 or 205.0 < a < 335.0)   # the bank
    out += [cyl((x, y), r - 0.4, (-1.0, z)) for x, y, r, z, _ in ns['FLATS']]
    for key, (x, y, h, r, lean, deg, hollow, face) in ns['GIANTS'].items():
        t = ns['TREES'][key]
        low = 0.0
        if hollow:
            gap, low = math.degrees(hollow[0]) + 4.0, hollow[1] - 1.5
            c = t.axis(low / 2 / h)
            out += ring_boxes((c.x, c.y), r * 0.98, 14, (round(t.z - 1.0, 1), round(t.z + low, 1)), r * 0.15,
                              lambda a, d=deg, g=gap: abs((a - d + 180.0) % 360.0 - 180.0) < g)
        for a, b in ((0.0, 0.12), (0.12, 0.35), (0.35, 0.6), (0.6, 0.85)):
            z0, z1 = max(a * h, low), b * h
            if z1 > z0:
                c = t.axis((z0 + z1) / 2 / h)
                out.append(cyl((round(c.x, 2), round(c.y, 2)), round(t.rad((z0 + z1) / 2 / h) * 0.97, 1),
                               (round(t.z + z0 - (12.0 if z0 == 0 else 0.0), 1), round(t.z + z1, 1))))
    s = ns['TREES']['pniak']
    for z0, z1, k in ((-1.0, 7.0, 0.96), (7.0, 17.0, 0.62), (17.0, 24.0, 0.98), (24.0, 31.1, 0.95)):
        c = s.axis((z0 + z1) / 2 / s.h)
        r = s.rad((z0 + z1) / 2 / s.h)
        out.append(cyl((round(c.x, 2), round(c.y + (r * 0.3 if k < 0.7 else 0.0), 2)), round(r * k, 1), (z0, z1)))
    c = s.axis(0.86)                                      # the broken crown's wall, low at the back where the fungi lead in
    out += ring_boxes((c.x, c.y), s.rad(0.86) * 0.92, 18, (31.0, 36.0), 1.0, lambda a: abs(a - 90.0) < 28.0)
    c = s.axis(0.3)                                       # her cheeks, either side of the open mouth
    out += ring_boxes((c.x, c.y), s.rad(0.3) * 0.88, 20, (7.0, 17.0), 1.5, lambda a: abs(a - 270.0) < 42.0)
    for (c, a, r, seed, *_), _, _ in calls['fungus']:
        if 930 <= seed < 936 or 990 <= seed < 996:
            u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
            p = [(c[0] + u[0] * k, c[1] + u[1] * k) for k in (-0.4 * r, 0.84 * r)]
            mid = ((p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2)
            out.append(rotated_box(round(mid[0], 2), round(mid[1], 2), round(0.62 * r, 2), round(0.95 * r, 2),
                                   (round(c[2] - 1.2, 1), round(c[2], 1)), round(math.degrees(a) % 180.0, 1)))
    out += root_boxes([c for c in calls['root'] if c[0][0][0][2] < 24.0])
    for x, y, r, top in ((-18.6, -49.0, 1.9, 11.0), (17.0, -50.4, 1.0, 5.0), (19.9, -43.6, 1.7, 13.0), (-21.8, -41.6, 1.1, 15.0),
                         (-30.0, -2.6, 1.3, 15.0), (-43.6, -5.0, 1.1, 14.0), (30.2, 8.8, 1.3, 16.0), (45.0, 12.4, 1.1, 14.0),
                         (13.6, -39.5, 0.6, 8.0)):
        out.append(cyl((x, y), r, (-1.0, top)))
    for x, y, w, h, rz, _, _ in ns['GRAVES']:
        z = ground(x, y)
        out.append(frame_box((x, y, rz), (-w * 0.5, w * 0.5), (-0.6, 0.6), (z - 1.0, z + h * 0.72)))
    out.append(frame_box(ns['CART'], (-4.2, 3.6), (-2.2, 2.2), (-0.5, 2.6)))
    x, y, r = ns['WELL']
    out.append(cyl((x, y), r + 0.1, (-0.5, 2.5)))
    out.append(frame_box(ns['CHEST'], (-1.7, 1.7), (-1.1, 1.3), (-0.5, 1.5)))
    x, y, r = ns['PITS'][0]
    out.append(cyl((x, y), 1.7, (-0.5, 6.0)))
    return out


PREPARED['world_rotting_grove_01'] = {
    # Mroczna Puszcza, Zgniły Gaj v02 (duskwood_heart, 26-33), the rot ents' home: a ring of eight dead giants (45-65) on
    # earth banks, three with a sleeping face; at the back the Mother, the oldest ent, dead on her feet, slime running out of
    # her open mouth into a pool and on into the Elite's basin between her hands; its channels past a cart, a well and arms the
    # grove has swallowed. The origin is the floor's middle, the way in under two arches of wound roots.
    'art': 'zgnily-gaj/v02.glb', 'source': 'swiat.zgnily-gaj v02', 'prefix': 'gaj',
    'drop': ['world_rotting_grove_01__ref'],
    'mats': dict(PREPARED_MATS, zywica='Neon', ogien='Neon', sluz='SmoothPlastic', sluz_c='SmoothPlastic', sluz_j='SmoothPlastic',
                 crust='Ground', bloto='Mud', slad='Mud', trawa_b='Grass', kora_s='Wood', kora_z='Wood', korzen2='Wood', prochno='Wood',
                 sciolka='Ground', sciolka2='Ground', ciemny='SmoothPlastic', huba='SmoothPlastic', huba2='SmoothPlastic',
                 huba_j='SmoothPlastic', strak='SmoothPlastic', strak2='SmoothPlastic', lisc='Grass', lisc2='Grass', lisc3='Grass',
                 stal='Metal', plyta='Slate', plyta2='Slate'),
    'transparent': {'gaj_sluz': 0.08, 'gaj_sluz_j': 0.08},
    'shadowless': ['gaj_zywica', 'gaj_ogien', 'gaj_sluz', 'gaj_sluz_c', 'gaj_sluz_j', 'gaj_crust', 'gaj_bloto', 'gaj_slad', 'gaj_lisc',
                   'gaj_lisc2', 'gaj_lisc3', 'gaj_paproc', 'gaj_paproc2'],
    'lights': [light((0.0, 20.0, 6.0), 22, 0.9, '#B8D65A', lamp=False), light((0.0, 33.5, 11.5), 16, 0.8, '#B8D65A', lamp=False),
               light((14.3, -41.9, 7.4), 18, 1.2, '#FF9E4D', lamp=False)],
    'clusters': [
        {'names': ['gaj_uschniete'], 'gap': 0.2, 'split': 0.8, 'min': 0.8, 'minh': 6.0},
    ],
    'collide_fn': gaj_collision,
}
# (end zgnily-gaj)

# prepared: gniazda-skorpionow
def skorp_collision(objs, spec):
    """The nest towers, the low stumps and the stone arch from the art's meshes (the great burrow and the towers' leaning
    sides open under them); the giant shed shell as its head, back, tail, two lying claws and the legs' feet; the Elite's
    fence of moulted plates; the half-buried wagon, crates, the warning stone, the old ribcage."""
    ns = art_namespace('gniazda-skorpionow/build.py')
    out = mesh_solids(objs, {'names': ['skorp_pletwa', 'skorp_odlamki'], 'tol': 2.0, 'reach': 9.0})
    husk = (ns['HUSK'][0], ns['HUSK'][1], ns['HUSK_RZ'])

    def part(x, y, z):
        return frame_box(husk, x, y, z)

    def turned(x, y, hx, hy, z, deg):
        px, py = frame_pt(husk, x, y)
        return rotated_box(round(px, 2), round(py, 2), hx, hy, z, round((deg + math.degrees(husk[2])) % 180.0, 1))

    def post(x, y, r, z):
        px, py = frame_pt(husk, x, y)
        return cyl((round(px, 2), round(py, 2)), r, z)
    out += [part((-7.6, 7.6), (-17.6, -13.0), (-1.0, 10.8)), part((-10.2, 10.2), (-13.0, 1.0), (-1.0, 14.4)),
            part((-11.6, 11.6), (1.0, 13.0), (-1.0, 14.6)), part((-8.6, 8.6), (13.0, 20.5), (-1.0, 12.0)),
            part((-4.6, 4.6), (20.5, 27.0), (-1.0, 14.0)), post(0.5, 29.2, 4.4, (5.0, 36.0)),
            part((-3.9, 3.9), (2.0, 26.0), (36.0, 46.0)), part((-3.6, 3.6), (-22.0, -17.6), (-1.0, 7.0))]
    for s in (-1, 1):
        out += [turned(s * 13.2, -10.8, 6.2, 2.6, (5.0, 11.0), s * 14.0), turned(s * 21.4, -13.35, 1.85, 2.65, (-1.0, 9.6), s * 14.0),
                turned(s * 22.0, -20.8, 4.6, 5.2, (-1.0, 8.8), -s * 6.0), turned(s * 19.0, -28.6, 3.0, 3.6, (-1.0, 8.0), s * 14.0),
                turned(s * 15.6, -33.4, 1.7, 3.0, (-1.0, 3.2), -s * 58.0), turned(s * 12.5, -35.2, 1.9, 1.1, (-1.0, 2.8), 0.0)]
        for i, (x, y) in enumerate(((26.2, -3.6), (28.0, 6.2), (26.2, 14.6), (20.8, 22.2))):
            if (i, s) != (2, -1):
                out.append(post(s * x, y, 1.2, (-1.0, 9.0)))
    # the high sand heaps behind and between the towers: two steps each, the crest on the lee side
    for (c, long, wide, h, rz, *_), _, _ in record_steps(ns, ['ash_drift'], lambda n: (n['sand'](), n['husk']()))['ash_drift']:
        if h >= 2.5:
            f = (c[0], c[1], rz)
            out.append(frame_box(f, (-0.72 * long, 0.72 * long), (-0.5 * wide, 0.62 * wide), (-1.0, 0.45 * h)))
            out.append(frame_box(f, (-0.45 * long, 0.45 * long), (0.0, 0.5 * wide), (-1.0, 0.85 * h)))
    ex, ey = ns['ELITE']
    for a, size, _ in ns['ARENA']:
        q = math.radians(a)
        out.append(rotated_box(round(ex + 19.0 * math.cos(q), 2), round(ey + 19.0 * math.sin(q), 2), round(0.9 * size, 2), round(2.4 * size, 2),
                               (-1.0, round(4.6 * size, 2)), round(a % 180.0, 1)))
    out.append(frame_box((45.2, -11.5, -0.45), (-2.2, 2.2), (-4.0, 5.0), (-1.0, 2.0)))
    wagon = (25.0, -35.0, 2.35)
    for x, lift in (((-6.5, -0.2), 0.8), ((-0.2, 6.2), -0.7)):
        out.append(frame_box(wagon, x, (-2.8, 2.8), (-2.0, 0.4 + lift)))
        for y in ((-3.3, -2.8), (2.8, 3.3)):
            out.append(frame_box(wagon, x, y, (-2.0, 3.0 + lift)))
    out.append(frame_box(wagon, (-6.6, -6.2), (-2.9, 2.9), (0.0, 4.2)))
    out += [rotated_box(21.5, -47.5, 1.1, 1.1, (-0.5, 1.9), 23), rotated_box(35.0, -35.0, 1.2, 1.2, (-0.5, 1.8), 57),
            frame_box((-16.5, -60.5, 0.32), (-3.5, 3.5), (-1.4, 1.4), (-1.0, 11.0)),
            frame_box((-33.0, -24.0, 0.9), (-5.2, 5.2), (-2.6, 2.6), (-0.5, 4.0))]
    return out


PREPARED['world_scorpion_nests_01'] = {
    # Spalone Pustkowia, Gniazda Skorpionów (ashen_dunes, 55-63): a bowl of soft sand in a ring of layered, wind-worn clay
    # towers (17-57) with clustered burrows, a giant's dry shed shell crouched over the plaza (one walks between its open
    # claws up to the face), egg clutches, the Elite's circle fenced with moulted plates, a half-buried wagon by the way
    # in. The origin is the bowl's middle at the sand, the way in from the front. Old clean bones and empty shell only.
    'art': 'gniazda-skorpionow/v02.glb', 'source': 'swiat.gniazda-skorpionow v02', 'prefix': 'skorp',
    'drop': ['world_scorpion_nests_01__ref'],
    'mats': dict(PREPARED_MATS, jajo='Glass', jajo2='Glass', jajo_rdzen='Neon', ogien='Neon', zar='Neon', nici='Fabric',
                 skorupa='Limestone', skorupa2='Limestone', skor='SmoothPlastic', skor2='SmoothPlastic',
                 glaz='Slate', glaz2='Slate', glaz3='Slate', piasek3='Sand', slad='Sand',
                 popiol='Sand', popiol2='Sand', piask='Sandstone', piask2='Sandstone', piask3='Sandstone',
                 piask4='Sandstone', pancerz3='SmoothPlastic', staw='SmoothPlastic',
                 wnetrze='SmoothPlastic', zadlo='SmoothPlastic'),
    'transparent': {'skorp_jajo': 0.5, 'skorp_jajo2': 0.5},
    'shadowless': ['skorp_jajo', 'skorp_jajo2', 'skorp_jajo_rdzen', 'skorp_zar', 'skorp_ogien', 'skorp_slad', 'skorp_nici'],
    'lights': [light(p, 18, 0.8, '#FF9440', lamp=False) for p in [
        (-16.0, 6.5, 6.0), (31.8, 22.8, 6.0), (-39.9, -13.3, 6.0), (-23.3, -47.5, 6.0), (39.9, -26.6, 6.0), (-34.2, 36.1, 6.0)]] + [
        light((-5.6, 14.4, 8.5), 16, 0.7, '#FF7A33', lamp=False), light((15.6, -52.0, 2.6), 16, 1.2, '#FFA857', lamp=False)] + [
        light(p, 10, 0.8, '#FF6B29', lamp=False) for p in [(-37.0, -14.8, 1.8), (-37.0, 38.6, 1.8), (45.7, -36.0, 1.8), (-23.0, -54.3, 1.8), (28.5, 3.2, 1.8)]],
    'collide_fn': skorp_collision,
}
# (end gniazda-skorpionow)

# prepared: leze-bazyliszka
def bazyl_collision(objs, spec):
    """The horseshoe of basalt columns, its terraces, the gate's bundles, the serpent's head with its open jaw and the
    throat behind it, the fallen columns and the nest's ring from the art's meshes; the spiral up the left arm as low
    wedges along the art's own walked line; the fangs, the eggs, the vents and the people and beasts turned to stone.
    The shed skins, thorns, sulphur crust and ash are walked through."""
    ns = art_namespace('leze-bazyliszka/build.py')
    for step in ('columns', 'gate', 'head', 'floor', 'marks', 'embers', 'sulphur', 'thorns', 'nest', 'sheds', 'statues'):
        ns[step]()
    line = [(p[0], p[1], round(p[2], 2)) for p in ns['WALK']]
    paths = [(3.4, line[:15]), (3.4, line[14:])]
    walk = path_height(paths, 0.2)
    out = mesh_solids(objs, {'names': ['bazyl_kolumny', 'bazyl_tarasy', 'bazyl_brama', 'bazyl_zwaly', 'bazyl_glowa', 'bazyl_gardziel',
                                       'bazyl_gniazdo'], 'solids': walk, 'level': path_level(paths, 0.3), 'tol': 0.8, 'reach': 15.0})
    out += path_shapes(paths)
    for s in (-1, 1):
        out.append(cyl((8.7 * s, 19.4), 1.1, (5.6, 15.0)))
    for name, x, y in ns['FIGLIST']:
        if name.startswith('ko'):
            out.append(rotated_box(x, y, 1.9, 3.6, (-0.5, 9.5), round(math.degrees(1.05), 1)))
        elif name.startswith('przewr'):
            out.append(rotated_box(x, y, 1.4, 1.4, (-0.5, 1.8), 45))
        elif name == 'hiena':
            out.append(rotated_box(x, y, 1.0, 2.0, (-0.5, 4.2), round(math.degrees(2.7) % 180, 1)))
        else:
            out.append(cyl((x, y), 1.2, (-0.5, 3.6 if name.startswith(('kl', 'z\u0142')) else 5.6)))
    out += [cyl((22.2, 16.1), 2.0, (0.0, 6.0)), cyl((18.7, 17.3), 1.7, (0.0, 5.0)), cyl((24.9, 18.4), 1.7, (0.0, 5.2)),
            cyl((25.2, 13.9), 1.6, (0.0, 4.6)), cyl((20.2, 12.8), 1.6, (0.0, 4.4)), cyl((21.4, 19.8), 1.6, (0.0, 4.4))]
    out += [cyl((x, y), round(1.6 * z / 1.7, 2), (-0.5, round(0.9 * z, 1))) for x, y, z in ns['VENTS']]
    out.append(cyl((17.9, -23.4), 1.6, (-0.5, 2.2)))
    # two slots between the rocks a body falls into and does not jump out of (tools/world_audit)
    out += [box((-27.0, -21.0), (-46.0, -42.0), (-1.0, 9.0)), box((-42.0, -39.0), (-37.0, -33.0), (-1.0, 8.0))]
    return out


PREPARED['world_basilisk_lair_01'] = {
    # Spalone Pustkowia, Leże Bazyliszka (ashen_ashroad, 61-69): a horseshoe of basalt columns (16-65) whose middle is a
    # stone serpent's head, its open jaw the lair; a spiral of column tops up the left arm to a lookout, terraces on the
    # right, a nest of crushed stone, travellers and beasts turned to dry grey stone. The origin is the basin's floor, the
    # way in from the front. No blood and no remains.
    'art': 'leze-bazyliszka/v01.glb', 'source': 'swiat.leze-bazyliszka v01', 'prefix': 'bazyl',
    'drop': ['world_basilisk_lair_01__ref'],
    'mats': dict(PREPARED_MATS, zar='Neon', zielen='Neon', zielen2='Neon', szczyt='Basalt', szczyt_p='Basalt', stopien='Slate',
                 ciern='Wood', ciern2='Wood', glowa='Basalt', glowa2='Basalt', glowa3='Basalt', luska='Slate', gruz='Slate',
                 gruz2='Slate', gruz3='Slate', posag='Slate', posag2='Slate', posag3='Slate', zlom='Slate',
                 jajo_j='SmoothPlastic', siarka2='SmoothPlastic', siarka3='SmoothPlastic', slad='Slate', wal='Slate',
                 wylinka='SmoothPlastic', wylinka2='SmoothPlastic', wylinka3='SmoothPlastic', zuzel='Basalt'),
    'transparent': {'bazyl_wylinka': 0.1, 'bazyl_wylinka2': 0.1, 'bazyl_wylinka3': 0.1},
    'shadowless': ['bazyl_zar', 'bazyl_zielen', 'bazyl_zielen2', 'bazyl_siarka', 'bazyl_siarka2', 'bazyl_siarka3',
                   'bazyl_slad', 'bazyl_ciern', 'bazyl_ciern2'],
    'lights': [light((0.0, 47.5, 6.0), 24, 0.8, '#5CFF7A', lamp=False), light((0.0, 40.0, 9.0), 16, 0.5, '#5CFF7A', lamp=False)] + [
        light(p, 10, 0.6, '#FF6B24', lamp=False) for p in [(30.4, 1.6, 1.6), (-29.4, 15.4, 1.6), (-24.4, -39.4, 1.6),
                                                           (24.0, -40.4, 1.6), (20.8, 27.0, 1.6), (-20.4, 27.4, 1.6)]],
    'fx': [{'kind': 'smoke', 'p': p, 'color': '#B8B48A'} for p in [(30.6, 13.6, 2.1), (34.4, -13.0, 1.7), (-33.0, 8.6, 1.9),
                                                                    (-17.6, -42.6, 1.5), (26.4, -33.4, 1.4)]],
    'collide_fn': bazyl_collision,
}
# (end leze-bazyliszka)

# prepared: rowniny-salamander
def salamandry_pools(ns):
    """The terraces' basins: a full cylinder up to the water one wades on and the rim 0.6 over it as a ring of boxes
    (none where a higher basin covers it); the bowls hanging on the cone as their own short cylinders."""
    out = []
    pools = ns['POOLS']
    for p in pools:
        if p.group == 'gejzer' and p.h > 8.0:
            out.append(cyl((round(p.x, 2), round(p.y, 2)), round(p.r, 2), (round(p.h - p.r, 1), round(p.h - 0.1, 1))))
            continue
        wide = min(2.0, p.r * 0.27)
        out.append(cyl((round(p.x, 2), round(p.y, 2)), round(p.r + 0.1, 2), (-1.0, round(p.h - 0.6, 1))))
        n = 7 if p.r < 5.5 else 10
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            mid = (a0 + a1) / 2
            x, y, _ = p.pt(mid, -wide / 2, 0)
            if any(q is not p and q.h > p.h and q.holds(x, y, -0.3) for q in pools):
                continue
            a, b = p.pt(a0, -wide / 2, 0), p.pt(a1, -wide / 2, 0)
            out.append(seg_box(a[:2], b[:2], wide / 2, (round(p.h - 1.4, 1), round(p.h, 1))))
    return out


def salamandry_bath(ns):
    """The bathhouse in its own frame: the podium with the front step, the bath at its water, the kerb, the columns and
    their beam, the side walls, the apse, the rubble and the spout."""
    f = (ns['BATH'][0], ns['BATH'][1], -math.pi / 2)

    def b(x0, x1, y0, y1, z0, z1):
        return frame_box(f, (x0, x1), (y0, y1), (z0, z1))

    def c(x, y, r, z0, z1):
        px, py = frame_pt(f, x, y)
        return cyl((round(px, 2), round(py, 2)), r, (z0, round(z1, 1)))
    out = [b(-15, 15, -12.5, -3, -1, 1), b(-15, 15, 7.5, 12, -1, 1), b(-15, -6.5, -3, 7.5, -1, 1), b(6.5, 15, -3, 7.5, -1, 1),
           b(-12, 10, -14.1, -12.5, -1, 0.5), b(-6.5, 6.5, -3, 7.5, -1, 0.7),
           b(-6.5, -3.2, -3.6, -2.4, 0.5, 1.6), b(0, 6.5, -3.6, -2.4, 0.5, 1.6), b(-6.5, 6.5, 6.9, 8.1, 0.5, 1.6),
           b(-7.1, -5.9, -2.4, 6.9, 0.5, 1.6), b(5.9, 7.1, -2.4, 6.9, 0.5, 1.6),
           b(-15, -1.4, -11.8, -9.2, 12.5, 15.8), b(-1.2, 1.2, 8.2, 11, 1, 3.6)]
    for i, x in enumerate((-13.0, -8.2, -3.4, 3.4, 8.2, 13.0)):
        out.append(b(x - 1.5, x + 1.5, -12.0, -9.0, 1.0, 1.6))
        out.append(c(x, -10.5, 1.1, 1.0, 12.5 if i < 3 else 1.0 + (7.4, 3.8, 5.6)[i - 3]))
    for sx, prof in ((-1, (9.5, 9.0, 7.4, 6.2)), (1, (3.0, 4.6, 5.2, 7.8))):
        for i, h in enumerate(prof):
            out.append(b(sx * 14.2 - 0.85, sx * 14.2 + 0.85, -4 + 4 * i, 4 * i, 1.0, 1.7 + h))
    # the apse: nine lengths of wall, the first five under the broken half dome
    for i, h in enumerate((9.6, 9.6, 9.6, 9.6, 9.6, 8.2, 6.0, 4.2, 2.8)):
        p, q = [frame_pt(f, 8.35 * math.cos(a), 11 + 8.35 * math.sin(a)) for a in (math.pi * (1 - i / 9), math.pi * (1 - (i + 1) / 9))]
        out.append(seg_box(p, q, 0.65, (-0.5, round(1.0 + h + (3.0 if i < 5 else 0), 1))))
    for x, y, s in ((6.0, 9.4, 1.5), (9.0, 12.6, 1.8), (11.2, 9.0, 1.2), (16.8, 14.0, 1.6), (17.4, 3.0, 1.1), (12.5, 16.2, 1.4)):
        out.append(c(x, y, round(s * 0.9, 2), -0.5, (1.0 if x < 14 and y < 12 else 0) + s))
    for x, y, half, a in ((5.6, -17.5, 1.3, 0.25), (9.2, -16.6, 1.2, 0.05), (12.4, -17.6, 1.0, 0.6)):
        u, v = half * math.cos(a), half * math.sin(a)
        out.append(seg_box(frame_pt(f, x - u, y - v), frame_pt(f, x + u, y + v), 0.8, (-0.5, 1.8)))
    out.append(b(13.4, 16.4, -14.9, -12.3, -0.5, 1.4))
    return out


def salamandry_collision(objs, spec):
    """The basins (salamandry_pools), the stair of basalt columns as sloped wedges along the art's own path, the cone,
    its twin spire and the vents as stacked cylinders after their profiles, the basalt cliffs and the hyenas' shelter
    from their meshes, the slabs over the embers with their real tops, the gate's columns with the stone salamanders,
    the burrows, clutches and big obsidian; the bathhouse in salamandry_bath. The falls, the creek, the mosaic, reeds,
    sulphur, bones, shed skins, ash drifts and embers are walked through."""
    ns = art_namespace('rowniny-salamander/build.py')
    cones = record_calls(ns, ['cone_mesh'], ['terraces', 'geyser', 'cliffs'])['cone_mesh']
    ns['basking']()
    small = record_calls(ns, ['burrow', 'clutch', 'shards'], ['life'])
    gate = record_calls(ns, ['hexcol'], ['gate'])['hexcol']
    # the walked line up the stair: the middle of its two columns abreast, from the ground up onto the top basin's rim
    line = []
    for x, y, h in ns['STAIR']:
        a = math.atan2(y - ns['TY'], x - ns['TX'])
        line.append((round(x + 1.65 * math.cos(a), 2), round(y + 1.65 * math.sin(a), 2), round(h, 2)))
    a = math.atan2(line[1][1] - line[0][1], line[1][0] - line[0][0])
    line = [(round(line[0][0] - 3.0 * math.cos(a), 2), round(line[0][1] - 3.0 * math.sin(a), 2), 0.0)] + line
    peak = max(ns['POOLS'], key=lambda p: p.h)
    d = math.atan2(peak.y - line[-1][1], peak.x - line[-1][0])
    line.append((round(line[-1][0] + 3.4 * math.cos(d), 2), round(line[-1][1] + 3.4 * math.sin(d), 2), round(peak.h, 2)))
    paths = [(3.5, line)]
    path = path_height(paths, 0.2)
    pools = [p for p in ns['POOLS'] if p.group != 'gejzer' or p.h <= 8.0]

    def walked(x, y):
        z = [p.h - 0.6 for p in pools if p.holds(x, y)]
        s = path(x, y)
        return max(z + [s]) if s is not None else max(z) if z else None
    out = mesh_solids(objs, {'names': ['salamandry_klif_tyl', 'salamandry_klif_boki', 'salamandry_hieny'], 'solids': walked,
                             'level': path_level(paths, 0.3), 'tol': 1.2, 'reach': 40.0, 'over': True})
    for p, q in zip(line, line[1:]):
        out.append(ramp_between(p, q, 3.5, p[2], q[2], -1.0))
        if p[2] > 1.0:      # closes the wedge-shaped gap between two lengths, under both
            out.append(cyl(p[:2], 3.4, (-1.0, round(p[2] - 1.9, 1))))
    # the narrow cleft between the stair and the back cliff: a floor one gets out of over the cliff (12 and up there)
    for x, y, h in ns['STAIR']:
        if 22.0 < h < 36.0:
            a = math.atan2(y - ns['TY'], x - ns['TX'])
            out.append(cyl((round(x + 6.0 * math.cos(a), 2), round(y + 6.0 * math.sin(a), 2)), 2.4, (-1.0, 8.0)))
    # and the slits a stud wide between the stair's inner edge and the columns beside it
    out += [box((27.8, 32.2), (47.6, 49.2), (-1.0, 17.0)), box((35.8, 38.2), (44.8, 47.2), (-1.0, 13.0)),
            box((13.8, 15.2), (44.8, 46.2), (-1.0, 13.0)), box((10.8, 12.2), (39.8, 42.2), (-1.0, 30.0))]
    out += salamandry_pools(ns)
    kx, ky = ns['KX'], ns['KY']
    for z0, z1, r in ((-1.0, 3.0, 16.4), (3.0, 8.6, 12.6), (8.6, 14.5, 9.6), (14.5, 23.0, 7.6), (23.0, 34.6, 5.6), (34.6, 48.8, 4.1), (48.8, 58.2, 3.3)):
        t = ((z0 + z1) / 2 / 58.2) ** 2
        out.append(cyl((round(kx + 4.0 * t, 2), round(ky - 1.5 * t, 2)), r, (z0, z1)))
    for a, k, _ in cones:
        cx, cy, prof = a[0], a[1], a[2]
        if prof[-1][0] > 50:
            continue
        lean, top = k.get('lean', (0.0, 0.0)), prof[-1][0]
        cuts = (0.0, 0.3, 0.55, 0.8, 1.0) if top > 20 else (0.0, 0.35, 1.0)
        for u, v in zip(cuts, cuts[1:]):
            m, t = (u + v) / 2 * top, ((u + v) / 2) ** 2
            r = next(r0 + (r1 - r0) * (m - z0) / (z1 - z0) for (z0, r0), (z1, r1) in zip(prof, prof[1:]) if z0 <= m <= z1)
            out.append(cyl((round(cx + lean[0] * t, 2), round(cy + lean[1] * t, 2)), round(r, 2), (round(u * top, 1) if u else -0.5, round(v * top, 1))))
    for x, y, reach, high in ns['TOPS']:
        out.append(cyl((round(x, 2), round(y, 2)), round(reach * 0.92, 2), (-0.5, round(high - 0.05, 2))))
    # the Elite's basking rock: its worn back in two steps, the slab lying tilted towards its ground
    f = (*ns['ROCK'], 0.12)
    for y0, y1, z in ((-5.2, -1.5, 2.6), (-1.5, 1.8, 3.1), (1.8, 5.2, 3.6)):
        out.append(frame_box(f, (-7.6, 7.6), (y0, y1), (-0.5, z)))
    # the great stone salamander: her tail and flanks as far up as anybody gets, and the head
    ns['beast_path']()
    for x, y, z, r in [q for q in ns['beast_path']()[1] if q[2] - q[3] < 26.0]:
        out.append(cyl((round(x, 2), round(y, 2)), round(r * 0.9, 2), (round(z - r * 0.85, 1), round(z + r * 0.85, 1))))
    for a, _, _ in gate:
        out.append(cyl((round(a[0], 2), round(a[1], 2)), round(a[3] * 0.93, 2), (-0.5, round(a[2], 1))))
    for s in (-1, 1):
        out.append(seg_box((s * 24.2, -54.0), (s * 16.8, -57.0), 1.8, (5.4, 9.2)))
        out.append(seg_box((s * 14.4, -58.8), (s * 11.2, -63.6), 1.9, (7.8, 10.6)))
        out.append(cyl((s * 12.4, -64.4), 1.3, (-0.5, 4.3)))
    f = (ns['BATH'][0], ns['BATH'][1], -math.pi / 2)
    for x, y, z in ((-10.6, -14.6, 4.1), (10.2, -5.6, 4.5)):
        out.append(cyl(tuple(round(v, 2) for v in frame_pt(f, x, y)), 1.1, (-0.5, z)))
    out += salamandry_bath(ns)
    for a, _, _ in small['burrow']:
        x, y, s, rz = a[:4]
        out.append(frame_box((x, y, rz), (-2.5 * s, 2.5 * s), (-0.7 * s, 4.0 * s), (-0.5, 2.7 * s)))
    for a, _, _ in small['clutch']:
        x, y, s = a[:3]
        out.append(cyl((x, y), round(3.5 * s, 2), (-0.5, 0.6)))
        out.append(cyl((x, y), round(2.1 * s, 2), (0.0, round(2.3 * s, 1))))
    for a, _, _ in small['shards']:
        x, y, s = a[:3]
        if s >= 1.9:
            out.append(cyl((x, y), round(s * 0.65, 2), (-0.5, round(s * 1.7, 1))))
    for x, y, rz, length in ((-22, 2, 0.5, 8), (50, -3.5, 2.7, 7), (-49, -21, 1.2, 6)):
        u, v = length * math.cos(rz), length * math.sin(rz)
        out.append(seg_box((x + 1.5 * math.cos(rz), y + 1.5 * math.sin(rz)), (x + u - 1.5 * math.cos(rz), y + v - 1.5 * math.sin(rz)), 1.5, (-0.5, 3.2)))
    # the pocket behind the west steps, shut in by the stump: its floor level with the stone at its mouth (tools/world_audit)
    out += [box((-63.0, -55.0), (5.0, 12.0), (-1.0, 2.4)), box((-57.0, -53.0), (3.0, 6.0), (-1.0, 2.4))]
    return out


PREPARED['world_salamander_springs_01'] = {
    # Spalone Pustkowia, Równiny Salamander (ashen_flats, 45-50): a hill of travertine basins (3-39.5) with falls from one
    # to the next, a leaning geyser cone (59) beside it with a great stone salamander wound round it, basalt cliffs whose lower columns are a stair to the top basin,
    # warm slabs over embers with burrows and clutches, a ruined bathhouse with a mosaic, the hyenas' corner; the way in
    # between two stone salamanders. The origin is the plain's level, the way in from the front.
    'art': 'rowniny-salamander/v03.glb', 'source': 'swiat.rowniny-salamander v03', 'prefix': 'salamandry',
    'drop': ['world_salamander_springs_01__ref'],
    'mats': dict(PREPARED_MATS, kafel3='Slate', kafel4='Slate', zar2='Neon', siarka2='SmoothPlastic', trawertyn='Limestone',
                 trawertyn2='Limestone', trawertyn3='Limestone', woda_g='SmoothPlastic', 
                 woda_t='SmoothPlastic', woda_s='SmoothPlastic', jajo2='SmoothPlastic',
                 wylinka='SmoothPlastic', wylinka2='SmoothPlastic', glina='Slate', glina2='Slate', glina3='Slate', ochra='Limestone', rdza='Limestone', cien='Limestone',
                 bestia='Basalt', bestia2='Basalt', plama='Slate', bazalt4='Basalt'),
    'transparent': {'salamandry_woda_s': 0.3, 'salamandry_piana': 0.2, 'salamandry_wylinka': 0.1, 'salamandry_wylinka2': 0.1},
    'shadowless': ['salamandry_zar', 'salamandry_zar2', 'salamandry_siarka', 'salamandry_siarka2', 'salamandry_szczelina',
                   'salamandry_woda_s', 'salamandry_piana', 'salamandry_trzcina', 'salamandry_trzcina2'],
    'lights': [light((-33.0, 33.0, 59.5), 30, 1.2, '#FF9947', lamp=False), light((-17.5, 17.0, 25.0), 22, 1.0, '#FF8C40', lamp=False), light((44.2, -28.0, 3.0), 16, 0.8, '#73F2E6', lamp=False)] + [
        light(p, 10, 0.6, '#FF8C40', lamp=False) for p in [(-57.0, 15.0, 13.8), (-12.5, 8.5, 9.3), (57.0, 36.0, 11.8),
                                                           (-60.0, 41.0, 17.8), (-50.9, -22.6, 1.5), (-49.6, -9.6, 1.9),
                                                           (-50.4, 1.7, 1.3), (-13.4, 41.0, 1.8), (-45.8, -9.4, 4.6)]] + [
        light(p, 16, 0.8, '#FF7330', lamp=False) for p in [(-33.0, -10.6, 4.5), (-31.0, 9.0, 3.0)]] + [
        lamp(p, 14, 1.0) for p in [(27.4, -17.4, 5.6), (36.4, -38.2, 6.0), (12.4, -64.4, 5.8), (-12.4, -64.4, 5.8)]],
    'fx': [{'kind': 'smoke', 'p': p, 'color': '#EDE8DC'} for p in [(-31.0, 32.5, 58.0), (-57.0, 15.0, 13.2), (-52.0, 7.5, 7.2),
                                                                    (-12.5, 8.5, 8.7), (57.0, 36.0, 11.2), (-60.0, 41.0, 17.2)]],
    'collide_fn': salamandry_collision,
}
# (end rowniny-salamander)


def mesh_spans(objs, names, step):
    """{(i, j): [(z0, z1), ...]}: the solid heights of the named objects over each cell of `step` studs (a ray down the
    cell's middle through every connected piece on its own: inside from a face that looks up to the face that looks
    down under it)."""
    from mathutils.bvhtree import BVHTree
    cells = {}
    down = Vector((0, 0, -1))
    for ob in objs:
        if not any(ob.name.startswith(n) for n in names):
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.transform(bm, matrix=ob.matrix_world, verts=bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
        bm.verts.index_update()
        seen = set()
        for start in bm.verts:
            if start.index in seen:
                continue
            seen.add(start.index)
            stack, verts, faces = [start], [], set()
            while stack:
                v = stack.pop()
                verts.append(v)
                faces.update(v.link_faces)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w.index not in seen:
                        seen.add(w.index)
                        stack.append(w)
            if not faces:
                continue
            at = {v.index: k for k, v in enumerate(verts)}
            tree = BVHTree.FromPolygons([v.co for v in verts], [[at[v.index] for v in f.verts] for f in faces])
            xs, ys = [v.co.x for v in verts], [v.co.y for v in verts]
            for i in range(math.floor(min(xs) / step), math.ceil(max(xs) / step)):
                for j in range(math.floor(min(ys) / step), math.ceil(max(ys) / step)):
                    p = Vector(((i + 0.5) * step + 0.0137, (j + 0.5) * step + 0.0071, 200.0))
                    depth, top, last = 0, None, None
                    while True:
                        hit, normal, _, _ = tree.ray_cast(p, down)
                        if hit is None:
                            break
                        last = hit.z
                        if normal.z > 0:
                            depth += 1
                            top = hit.z if depth == 1 else top
                        elif depth > 0:
                            depth -= 1
                            if depth == 0:
                                cells.setdefault((i, j), []).append((hit.z, top))
                        p = hit + down * 1e-3
                    if depth > 0:  # two faces in one place: down to the last of them
                        cells.setdefault((i, j), []).append((last, top))
        bm.free()
    return cells


def way_level(paths, x, y):
    """The walked height of the nearest of `paths` ({'pts': (x, y, z) points, 'half': its half-width}) over (x, y), None
    off them all."""
    best = None
    for path in paths:
        for a, b in zip(path['pts'], path['pts'][1:]):
            d = seg_dist(x, y, a, b)
            if d < path['half'] and (best is None or d < best[0]):
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
                best = (d, a[2] + (b[2] - a[2]) * t)
    return best and best[1]


def storey_boxes(objs, opts):
    """Boxes over the solid heights of the named objects (mesh_spans at `step`), cells alike within `tol` taken as one
    box. Openings lower than `head` are closed; a solid whose foot is under `foot` stands on the ground; pieces under
    `zmin` high or thinner than `thin` are walked over or through. Where `level` (x, y) gives a walked height, nothing
    stands in the walker's way: the rock ends 0.3 under it and starts again over a head. `clip` (x, y) -> False leaves
    a cell out. `high` (z, tol): tops over z, where nobody gets to, are taken together within the wider tol."""
    high = opts.get('high', (1e9, 0.0))
    step, tol, head = opts['step'], opts.get('tol', 1.2), opts.get('head', 5.0)
    items, walked = {}, set()
    for (i, j), spans in mesh_spans(objs, opts['names'], step).items():
        x, y = (i + 0.5) * step, (j + 0.5) * step
        if opts.get('clip') and not opts['clip'](x, y):
            continue
        out = []
        for z0, z1 in sorted(spans):
            z0 = 0.0 if z0 < opts.get('foot', 2.0) else z0
            if out and z0 - out[-1][1] < head:
                out[-1][1] = max(out[-1][1], z1)
            else:
                out.append([z0, z1])
        level = opts['level'](x, y) if opts.get('level') else None
        if level is not None:
            walked.add((i, j))
            cut_ = []
            for z0, z1 in out:
                if z0 < level - 0.3:
                    cut_.append([z0, min(z1, level - 0.3)])
                if z1 > level + 6.0:
                    cut_.append([max(z0, level + 6.0), z1])
            out = cut_
        keep = [s for s in out if s[1] >= opts.get('zmin', 1.2) and s[1] - s[0] >= opts.get('thin', 0.6)
                and s[0] < opts.get('below', 1e9)]
        if keep:
            items[(i, j)] = keep
    boxes = []
    while items:
        (i, j) = min(items)
        z0, z1 = items[(i, j)][0]
        lo, hi = [z0, z0], [z1, z1]

        def near(low, top):
            return top - low < (high[1] if low >= high[0] else tol)

        def match(cell):
            for s in items.get(cell, ()):
                if (near(min(hi[0], s[1]), max(hi[1], s[1]))
                        and (s[0] == z0 or max(lo[1], s[0]) - min(lo[0], s[0]) < max(tol, 2.0)) and (s[0] == 0) == (z0 == 0)):
                    return s
            return None

        def take(cells):
            got = [match(c) for c in cells]
            if any(s is None for s in got):
                return False
            tops, feet = hi + [s[1] for s in got], lo + [s[0] for s in got]
            if not near(min(tops), max(tops)) or max(feet) - min(feet) >= max(tol, 2.0):
                return False
            for c, s in zip(cells, got):
                items[c].remove(s)
                if not items[c]:
                    del items[c]
            hi[:] = [min(tops), max(tops)]
            lo[:] = [min(feet), max(feet)]
            return True
        take([(i, j)])
        w, d = 1, 1
        grow = [True, True]
        while any(grow):
            if grow[0]:
                grow[0] = take([(i + w, j + k) for k in range(d)])
                w += grow[0]
            if grow[1]:
                grow[1] = take([(i + k, j + d) for k in range(w)])
                d += grow[1]
        # under a way the lowest of the taken tops: no edge stands up through it
        under = any((i + k, j + m) in walked for k in range(w) for m in range(d))
        if lo[1] >= (hi[0] if under else (hi[0] + hi[1]) / 2) - 0.2:
            continue  # a sliver under a wide tolerance
        boxes.append(box((round(i * step, 2), round((i + w) * step, 2)), (round(j * step, 2), round((j + d) * step, 2)),
                         (round(lo[1] if lo[1] else 0.0, 1), round(hi[0] if under else (hi[0] + hi[1]) / 2, 1))))
    return boxes


def thin_way(pts, half, thick=1.2, seg=6.0, landing=None):
    """A walked way through the points (x, y, z) as short thin ramps (`thick` under their low end), open below; a round
    landing at every inner point (its radius `landing`, default the half-width)."""
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / seg)) if abs(b[2] - a[2]) > 0.05 else 1
        for k in range(n):
            p, q = [tuple(a[i] + (b[i] - a[i]) * t / n for i in range(3)) for t in (k, k + 1)]
            if abs(q[2] - p[2]) < 0.05:
                c = seg_box(p, q, half, (round(p[2] - thick, 2), round(p[2], 2)))
                length = math.hypot(q[0] - p[0], q[1] - p[1])
                mx = (c['x'][0] + c['x'][1]) / 2
                c['x'] = (round(mx - length / 2, 2), round(mx + length / 2, 2))
                c['y'] = tuple(round(v, 2) for v in c['y'])
                c['yaw'] = round(c['yaw'], 1)
                out.append(c)
            else:
                lo, hi = (p, q) if p[2] < q[2] else (q, p)
                out.append(ramp_between(lo, hi, half, lo[2], hi[2], round(max(lo[2] - thick, -0.6), 2)))
    for p in pts[1:-1]:
        out.append(cyl((round(p[0], 2), round(p[1], 2)), landing or half, (round(p[2] - thick, 2), round(p[2], 2))))
    return out


def piece_posts(objs, names, minh, shrink=0.8):
    """Every connected piece of the named objects at least `minh` tall (a leaning prism, a post) as a cylinder round its
    middle, `shrink` of its half-width in radius."""
    out = []
    for _, pts in island_list(objs, names):
        xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
        if max(zs) - min(zs) < minh:
            continue
        r = (max(xs) - min(xs) + max(ys) - min(ys)) / 4 * shrink
        out.append(cyl((round((min(xs) + max(xs)) / 2, 2), round((min(ys) + max(ys)) / 2, 2)), round(r, 2),
                       (round(min(zs), 1), round(max(zs) - r * 0.3, 1))))
    return out


# prepared: jaskinie-yeti
def yeti_collision(objs, spec):
    """The cliff from its mesh (storey_boxes: the grotto's hall and the two high caves open, the ledge thin over the
    grotto's mouth), the terraces as thin ramps over the art's own segments, the snow ramp as wedges, the caves'
    floors; the giant snowballs, the boulders, the stone stacks, the ice pillars, the firs' trunks. No collision:
    icicles, tracks, drifts, bones, nests, the torn tent and the sled (its snowball has)."""
    ns = art_namespace(spec['art_build'])
    path_z, y_low, y_up, RAMP = ns['path_z'], ns['y_low'], ns['y_up'], ns['RAMP']
    ramp_way = [{'pts': RAMP, 'half': 5.6}]
    caves = ((ns['CAVE_B'], ns['T_B']), (ns['CAVE_C'], ns['T_C']))

    def level(x, y):
        z = path_z(x)
        if -50.5 < x < 63.5 and y_low(x, z) < y < y_up(x, z) - 0.6:
            return z
        for (a, b), tz in caves:
            if a + 0.4 < x < b - 0.4 and y < y_up((a + b) / 2, tz) + 9.0 and y > 0:
                return tz
        return way_level(ramp_way, x, y)
    rock = ['yeti_skala_dol', 'yeti_skala_gora', 'yeti_grota', 'yeti_ostrogi', 'yeti_wodospad', 'yeti_rampa']
    out = storey_boxes(objs, {'names': rock, 'step': 2.0, 'tol': 3.0, 'thin': 1.2, 'zmin': 1.6, 'level': level})
    # the snowfield behind the cliff, coarse: nobody walks there but by going round
    out += storey_boxes(objs, {'names': ['yeti_grzbiet'], 'step': 4.0, 'tol': 4.0, 'zmin': 1.6,
                              'clip': lambda x, y: y > 30})
    # two slots in the rock a body could drop into
    out += [box((-58, -52), (-18, -14), (0.0, 11.0)), box((-10, -6), (12, 18), (0.0, 15.2))]
    out += pit_fill(out, 2.0, 5.0, level)
    xs = [-50.5, -44, -38, -32, -26, -20, -14, -8, -2, 4, 10, 16, 22, 28, 34, 40, 46, 52, 57, 63.5]
    for a, b in zip(xs, xs[1:]):
        za, zb = path_z(a), path_z(b)
        ya = min(y_low(a, za), y_low(b, zb)) - 0.6
        yb = max(y_up(a, za), y_up(b, zb)) + 1.0
        if za == zb:
            out.append(box((a, b), (round(ya, 2), round(yb, 2)), (za - 1.2, za)))
        else:
            # it falls towards +x: the low end at b
            out.append(ramp_between((b, (ya + yb) / 2), (a, (ya + yb) / 2), round((yb - ya) / 2, 2), zb, za,
                                    round(zb - 1.2, 2)))
    for (a, b), tz in caves:
        yb = y_up((a + b) / 2, tz)
        out.append(box((a, b), (round(yb - 1.0, 2), round(yb + 10.0, 2)), (tz - 1.0, tz)))
        out.append(box((a - 0.5, b + 0.5), (round(yb + 9.5, 2), round(yb + 11.0, 2)), (tz - 0.6, tz + 12.0)))
    out += path_ramps(RAMP, 5.0, 3.0)
    rec = record_steps(ns, ['ball', 'rock', 'stone_stack', 'fir'], lambda n: n['build_scene']())
    for a, kw, XF in rec['ball']:
        c, r = XF @ Vector(a[1]), a[2]
        out.append(cyl((round(c.x, 2), round(c.y, 2)), round(r * 0.85, 2), (round(c.z - r, 1), round(c.z + r * 0.85, 1))))
    for a, kw, XF in rec['rock']:
        m, c, s_ = a[:3]
        # the boulder heaps and the loose boulders (`ammunition`: seeds 640..665 and the heaps' seed * 17)
        if m in ('kamien', 'kamien2', 'skala2') and (660 <= a[3] < 670 or 640 * 17 <= a[3] <= 643 * 17 + 9):
            out.append(cyl((round(c[0], 2), round(c[1], 2)), round((s_[0] + s_[1]) * 0.44, 2),
                           (round(c[2] - s_[2], 1), round(c[2] + s_[2] * 0.85, 1))))
    for a, kw, _ in rec['stone_stack']:
        c, n, s_ = a[:3]
        out.append(cyl((c[0], c[1]), round(s_ * 0.85, 2), (round(c[2] - 0.2, 1), round(c[2] + n * s_ * 0.25, 1))))
    for a, kw, _ in rec['fir']:
        x, y, h = a[:3]
        z = a[4] if len(a) > 4 else kw.get('z', 0.0)
        out.append(cyl((x, y), 0.6, (round(z - 0.4, 1), round(z + h * 0.5, 1))))
    out += piece_posts(objs, ['yeti_slupy'], 5.0)
    # the nook between the snowball pile and the cliff: a body on the lower balls would not get out of it
    out.append(box((-23.0, -17.0), (-14.8, -12.0), (0, 6.0)))
    return out


PREPARED['world_yeti_caves_01'] = {
    # Lodowe Szczyty, the Yeti Caves (frostpeak_slopes, 71-80): a slate cliff with its crown of horns to 66, three caves
    # on three levels (the ice grotto at the bowl's floor, the den on the terrace at 14, the lookout at 31), one broad
    # way up over the grotto's mouth, giant snowballs and boulders to throw, the frozen fall, the expedition's torn
    # camp by the gate of ice in the west. The origin is the bowl's middle at the snow's level.
    'art': 'jaskinie-yeti/v01.glb', 'source': 'swiat.jaskinie-yeti v01', 'prefix': 'yeti',
    'art_build': 'jaskinie-yeti/build.py',
    'drop': ['world_yeti_caves_01__ref'],
    'mats': dict(PREPARED_MATS, sciezka='Snow', slad='Snow', lod_g='Ice', lod_g2='Ice'),
    'shadowless': ['yeti_lod_blask', 'yeti_ogien', 'yeti_slad', 'yeti_sciezka', 'yeti_lina'],
    'lights': [light((0, 11.5, 9.0), 30, 2.0, '#4CADFF', lamp=False), light((-3, -1, 11), 22, 1.4, '#4CADFF', lamp=False)] + [
        light(p, 10, 0.9, '#66CCFF', lamp=False) for p in [(-41.6, 8, 32.8), (48, 6, 15.9), (-49, -18, 2.3)]] + [
        lamp((-37.3, -29.9, 2.3), 12, 0.7, '#FF9E4C')],
    'collide_fn': yeti_collision,
}
# (end jaskinie-yeti)

# prepared: dolina-wilkow
def wolves_collision(objs, spec):
    """The ice wolf, the split glacier, its slate and the dens' slabs from their meshes (storey_boxes: the crevasse's
    floor, the dens and the hollow under the bridge open), the snow ramp as wedges, the way over the bridge to the
    shelf by the wolf's neck; the leopard's perch, the trail stones, the ice boulders, the pines' trunks, the trapper's
    cache (its rock, chest and barrels; the hides overhead have none). No collision: drifts, bones, tracks, spikes."""
    ns = art_namespace(spec['art_build'])
    RAMP, BY, BZ, split = ns['RAMP'], ns['BY'], ns['BZ'], ns['split']
    mid = split(BY)
    top = [RAMP[-2], RAMP[-1], (33.0, 32.0, BZ), (mid + 6.0, BY, BZ), (mid - 6.0, BY, BZ), (6.0, 32.0, BZ), (1.5, 25.0, BZ),
           (2.6, 19.0, BZ)]
    ways = [{'pts': RAMP[:-1], 'half': 5.6}, {'pts': top, 'half': 4.6}]
    rock = ['wilki_wilk_szyja', 'wilki_wilk_skala', 'wilki_wilk_futro', 'wilki_lodowiec_', 'wilki_szczelina', 'wilki_rampa',
            'wilki_most', 'wilki_legowiska', 'wilki_czatownia']
    out = storey_boxes(objs, {'names': rock, 'step': 2.0, 'tol': 4.0, 'high': (28.0, 14.0), 'thin': 1.0, 'zmin': 1.6, 'below': 34.0,
                             'level': lambda x, y: way_level(ways, x, y)})
    out += path_ramps(RAMP[:-1], 5.0, 3.0)
    out += thin_way(top, 4.2, 1.4)
    # nooks between the rock's blocks a player could drop into and not jump out of: filled to their lower rim
    for x0, x1, y0, y1, z in ((-2, 6, 32, 38, 23.4), (-28, -26, -2, 4, 10.0), (-32, -28, -2, 4, 7.9), (48, 50, -26, -18, 5.5),
                              (50, 52, -12, -4, 12.2), (46, 50, -8, -2, 8.0), (50, 56, 36, 42, 19.0),
                              (-22, -10, 16, 22, 31.0), (10, 24, 60, 62, 28.0), (-20, -10, 54, 56, 30.5), (-60, -58, -22, -20, 4.0),
                              (-32, -24, 12, 20, 16.2)):
        out.append(box((x0, x1), (y0, y1), (0.0, z)))
    out += pit_fill(out, 2.0, 5.0, lambda x, y: way_level(ways, x, y))
    rec = record_steps(ns, ['ice_boulder', 'pine'], lambda n: n['build_scene']())
    for a, kw, _ in rec['ice_boulder']:
        x, y, s_ = a[:3]
        out.append(cyl((x, y), round(s_ * 0.95, 2), (-0.3, round(s_ * 1.05, 1))))
    for a, kw, _ in rec['pine']:
        x, y, h = a[:3]
        out.append(cyl((x, y), 0.6, (-0.4, round(h * 0.4, 1))))
    out += piece_posts(objs, ['wilki_drogowskazy'], 5.0, 0.9)
    out.append(frame_box((-15.5, -47.5, 0.5), (-3.0, 4.2), (-1.0, 1.0), (0.0, 1.8)))  # the fallen stone
    f = (29.5, -34.5, -0.55)
    out += [frame_box(f, (-3.7, 4.7), (2.4, 7.2), (0.0, 6.0)), frame_box(f, (-3.5, -0.1), (-0.5, 1.7), (0.0, 2.1))]
    for lx, ly, h in ((1.6, 0.9, 2.7), (3.4, -0.3, 2.3), (0.6, -3.6, 1.4)):
        p = frame_pt(f, lx, ly)
        out.append(cyl((round(p[0], 2), round(p[1], 2)), 0.95, (0.0, h)))
    return out


PREPARED['world_ice_wolf_valley_01'] = {
    # Lodowe Szczyty, the Ice Wolves' Valley (frostpeak_valley, 70-75): the wolf of ice 61 high howling over the pack's
    # field, the split glacier behind it (its floor walked to the crystals at the blind end), the snow ramp and the ice
    # bridge over the split, three dens under slate slabs, the leopard's perch, a trapper's lost cache with its lantern,
    # the old trail stones. The origin is the model's middle at the snow's level, the way in at -Y.
    'art': 'dolina-wilkow/v03.glb', 'source': 'swiat.dolina-wilkow v03', 'prefix': 'wilki',
    'art_build': 'dolina-wilkow/build.py',
    'drop': ['world_ice_wolf_valley_01__ref'],
    'mats': dict(PREPARED_MATS, udeptany='Snow', slad='Snow', slad2='Snow', rysa='Slate', rysa2='Slate', lod_g='Ice', slup='Slate', znak='SmoothPlastic'),
    'shadowless': ['wilki_lod_blask', 'wilki_ogien', 'wilki_slad', 'wilki_slad2', 'wilki_rysa', 'wilki_rysa2', 'wilki_udeptany', 'wilki_lina'],
    'lights': [light((23.6, 24, 9), 30, 1.8, '#52ADFF', lamp=False), light((19.7, 46, 10), 30, 2.0, '#52ADFF', lamp=False),
               light((22, 9, 6), 16, 1.2, '#52ADFF', lamp=False), light((-33, -8, 40), 24, 0.9, '#73CCFF', lamp=False),
               light((-14, -14, 24), 24, 0.9, '#73CCFF', lamp=False), lamp((27.5, -39, 3.2), 16, 1.2, '#FF9947')],
    'collide_fn': wolves_collision,
}
# (end dolina-wilkow)

# prepared: krysztaly-jeziora
def crystal_heart_collision(objs, spec):
    """The great crystals, the cave's shell, the piers, the leaning plates, the gate and the unborn from their meshes
    (storey_boxes: the cave open from mouth to mouth, the ways over it cut free), the loop over the plates as thin ramps
    along the art's own points with the platforms, the ship's deck as strips along its tilted keel line with its
    bulwarks, deckhouse and mast; the pillars' shards. No collision: the heart and its claws, small crystals, the
    windows, drifts, icicles, the sail on the deck."""
    ns = art_namespace(spec['art_build'])
    V, SHIP, DK, ST = ns['Vector'], ns['SHIP'], ns['DK'], ns['ST']
    inv = SHIP.inverted()
    bendw, prow, s_in, s_out = (tuple(ns[k]) for k in ('BENDW', 'PROW', 'SHIP_IN', 'SHIP_OUT'))

    def at(u, v, w=DK):
        return tuple(round(c, 2) for c in SHIP @ V((u, v, w)))

    def half(u):
        for a, b in zip(ST, ST[1:]):
            if a[0] <= u <= b[0]:
                return a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0])
        return 0.0
    end = tuple(prow[i] + (prow[i] - (42, 27.5, 17)[i]) * 0.09 for i in range(3))  # the lookout's tip
    ways = [([(21.5, -26, 0.05), (42, -13.2, 8), (49, -9, 8), (49.7, -1.5, 8), (47.3, 21.5, 17), (45, 29.5, 17)], 4.6),
            ([(42, 27.5, 17), (31.0, 6.2, 22.7), prow, end], 4.2),
            ([(45, 29.5, 17), (41.5, 34, 17), (10, 53.5, 22), (4, 53.5, 22), (-3.5, 53, 22), bendw], 4.4),
            ([bendw, s_in], 4.2), ([(-30, -34, 0.05), s_out], 4.2)]
    plates = [(49, -9, 8.0, 8.2), (45, 29.5, 17.0, 8.7), (-33, 42, 14.6, 5.2), (4, 53.5, 22.0, 7.8)]
    paths = [{'pts': p, 'half': h + 0.6} for p, h in ways]

    def deck(x, y):
        # the deck's height over (x, y): along the plane's normal by the tilt
        n = SHIP.to_3x3() @ V((0, 0, 1))
        o = SHIP @ V((0, 0, DK))
        z = o.z - (n.x * (x - o.x) + n.y * (y - o.y)) / n.z
        p = inv @ V((x, y, z))
        return z if -15.2 < p.x < 14.0 and abs(p.y) < half(max(-14.5, min(p.x, 15.1))) + 0.6 else None

    def level(x, y):
        z = deck(x, y)
        if z is not None:
            return z
        for px, py, pz, r in plates:
            if math.hypot(x - px, y - py) < r:
                return pz
        return way_level(paths, x, y)
    rock = ['krysztal_wielkie_przod', 'krysztal_srednie', 'krysztal_filary', 'krysztal_kra', 'krysztal_brama',
            'krysztal_pod_statkiem', 'krysztal_nienarodzone', 'krysztal_dziob', 'krysztal_statek']
    out = storey_boxes(objs, {'names': rock, 'clip': lambda x, y: deck(x, y) is None, 'step': 2.0, 'tol': 4.0, 'high': (26.0, 40.0), 'thin': 1.4, 'zmin': 1.6,
                             'below': 10.0, 'foot': 6.0, 'level': level})
    out += storey_boxes(objs, {'names': ['krysztal_kopiec', 'krysztal_wielkie_tyl'], 'step': 2.0, 'tol': 4.0, 'high': (26.0, 40.0),
                              'thin': 0.8, 'zmin': 1.6, 'below': 18.0, 'level': level})
    # the ship's belly on its crystals and broken ice: solid from the ice to under the deck
    for j in range(-6, 14):
        row = [(i * 2, deck(i * 2 + 1, j * 2 + 1)) for i in range(-36, -10)]
        row = [(x, z) for x, z in row if z is not None]
        for k in range(0, len(row), 3):
            part = row[k:k + 3]
            out.append(box((part[0][0], part[-1][0] + 2), (j * 2, j * 2 + 2), (0.0, round(min(z for _, z in part) - 0.7, 1))))
    # the mound and the crystals' feet as one block 15 high round the cave: from the ground a wall, over it a roof to run
    # off, no crevices between them to fall into
    for b in out:
        cx, cy = (b['x'][0] + b['x'][1]) / 2, (b['y'][0] + b['y'][1]) / 2
        if math.hypot(cx, cy - 20) < 27.0 and 5.5 <= b['z'][1] < 15.0 and level(cx, cy) is None:
            b['z'] = (b['z'][0], 15.0)
    out += [box((-20, -12), (4, 32), (0.0, 15.0)), box((12, 20), (4, 32), (0.0, 15.0)), box((-54, -50), (-34, -28), (0.0, 9.0)),
            box((-24, -20), (8, 12), (0.0, 15.0))]
    # the hollows between the mound, the crystals and the plates; not the cave (open at both ends under its roof)
    out += pit_fill(out, 2.0, 5.0, level)
    for pts, h in ways:
        # solid to the ice where nobody stands upright under them
        for w in thin_way(pts, h, 1.4, 8.0, 3.0):
            if w['kind'] == 'ramp' and w['base'] < 5.5:
                w['base'] = 0
            elif w['kind'] != 'ramp' and w['z'][0] < 5.5:
                w['z'] = (0.0, w['z'][1])
            out.append(w)
    out += [cyl((x, y), r, (0.0 if z < 9 else z - 2.0, z)) for x, y, z, r in plates]
    # the deck: three strips along the keel line, each at its own height, as wide as the hull lets them
    for v0, v1, u0, u1 in ((-1.7, 1.7, -14.8, 12.6), (1.7, 5.0, -10.5, 7.5), (-5.0, -1.7, -10.5, 7.5)):
        vm = (v0 + v1) / 2
        out += thin_way([at(u0, vm), at(u1, vm)], (v1 - v0) / 2 * 1.25 + 0.05, 1.2, 10.0)
    for s_ in (-1, 1):
        for i, (a, b) in enumerate(zip(ST, ST[1:])):
            if s_ > 0 and i == 3 or i == 6:
                continue
            p, q = at(a[0], s_ * (a[1] - 0.2)), at(b[0], s_ * (b[1] - 0.2))
            top = max(at(a[0], s_ * a[1], a[3])[2], at(b[0], s_ * b[1], b[3])[2])
            out.append(seg_box(p[:2], q[:2], 0.45, (round(min(p[2], q[2]) - 1.0, 1), round(top, 1))))
    p, q = at(6.0, -0.35), at(10.8, -0.35)
    out.append(seg_box(p[:2], q[:2], 2.9, (round(q[2] - 1.5, 1), round(p[2] + 7.0, 1))))
    p = at(1.1, -1.3)
    out.append(cyl(p[:2], 0.8, (round(p[2] - 0.5, 1), round(p[2] + 15.0, 1))))
    # the shards on their pillars
    for x, y, h, s_ in ((-37, -50, 13, 2.9), (-31, -59, 8, 2.0), (52, -58, 11, 2.5), (62, -10, 15, 3.0), (-63, 3, 12, 2.6),
                        (-56, 46, 14, 3.0), (62, 28, 10, 2.3), (-64, -16, 8, 1.9)):
        out.append(cyl((x, y), round(s_ * 0.6 + 0.6, 2), (0.0, float(h))))
    return out


PREPARED['world_crystal_heart_01'] = {
    # Lodowe Szczyty, the Crystal Heart of the Frozen Lake (frostpeak_lake, 82-90): great crystals burst through the ice
    # to 76, the pale heart (28) in claws of ice over a cave from the plaza to the lake behind, the loop over the thrown
    # up plates (8 / 17 / the lookout at 25.5 / 22) to the fishing boat lifted out of the ice and back down, the unborn
    # elementals, shards on pillars, clear windows with fish. The origin is the middle at the ice's level.
    'art': 'krysztaly-jeziora/v01.glb', 'source': 'swiat.krysztaly-jeziora v01', 'prefix': 'krysztal',
    'art_build': 'krysztaly-jeziora/build.py',
    'drop': ['world_crystal_heart_01__ref'],
    'mats': dict(PREPARED_MATS, tafla='Ice', tafla2='Ice', lod2='Ice', lod3='Ice', grota='Ice', grota2='Ice', zar_lodu='Ice',
                 zyw='Ice', zyw2='Ice', zyw3='Ice', babel='Ice', nieb='Glass', nieb2='Glass', nieb3='Glass', turk='Glass',
                 turk2='Glass', turk3='Glass', fiol='Glass', fiol2='Glass', fiol3='Glass', krawedz='Glass', glebia='Glass',
                 serce='Neon', serce2='Neon', swiatlo='Neon', ryba='SmoothPlastic', mrok='SmoothPlastic', burta='WoodPlanks',
                 pas='WoodPlanks', zagiel='Fabric', siec='Fabric'),
    'shadowless': ['krysztal_serce', 'krysztal_serce2', 'krysztal_swiatlo', 'krysztal_ogien', 'krysztal_ryba', 'krysztal_babel',
                   'krysztal_glebia'],
    'lights': [light((0, 8, 27), 60, 2.2, '#8CD9FF', lamp=False), light((-9, 18, 46), 40, 1.0, '#8CD9FF', lamp=False),
               light((9, 26, 44), 40, 1.0, '#8CD9FF', lamp=False), light((0, 20, 9), 24, 1.6, '#59B8FF', lamp=False),
               light((0, 4, 7), 14, 1.0, '#59B8FF', lamp=False), light((0, 38, 7), 14, 1.0, '#59B8FF', lamp=False),
               lamp((-64.5, -7.8, 25.1), 18, 1.3, '#FF9947'), lamp((-55.1, -2.7, 14.8), 8, 0.9, '#FF9947')],
    'collide_fn': crystal_heart_collision,
}
# (end krysztaly-jeziora)

# prepared: krucze-pole
# Szepczące Łąki, the Crows' Field (meadows_crowfield, 7-11, on Mill Vale), v02: not a set but a landscape of ~280 x 225 laid over the
# map's own ground (Data/WorldModels crow_field: a fixed base, no pads; the ground: Data/Lands/CrowGround): thirteen ragged fields, cart tracks,
# ditches, the dead oak on its rock with the ramp up to it, the leaning tower's stump, the fallen barn, scarecrows,
# haystacks, dead trees. Two Import 3D files under the 32 000 budget, both at the same origin: the ground with everything
# that stands on it, and the plants (stalks, stubble, weeds, dry grass: no collision, no shadow, both sides drawn by
# tools/studio/sort_imports.luau). No crows in it (owner 2026-11-01).
CROW_MATS = {'belka': 'WoodPlanks', 'bloto': 'Mud', 'chwast': 'Grass', 'chwast2': 'Grass', 'darn': 'Grass', 'darn2': 'Grass',
             'deska': 'WoodPlanks', 'deska2': 'WoodPlanks', 'drzazga': 'Wood', 'dziupla': 'Wood', 'gleba': 'Ground',
             'gleba2': 'Ground', 'gleba3': 'Ground', 'gont': 'RoofShingles', 'gont2': 'RoofShingles', 'kapelusz': 'Fabric',
             'kapelusz2': 'Fabric', 'klejnot': 'Glass', 'klejnot2': 'Glass', 'klos': 'Grass', 'kora3': 'Wood',
             'mur': 'Slate', 'mur2': 'Slate', 'mur3': 'Slate', 'obrzeze': 'Grass', 'oset': 'Grass', 'p_granat': 'Fabric',
             'p_latka': 'Fabric', 'p_latka2': 'Fabric', 'p_mech': 'Fabric', 'p_rdza': 'Fabric', 'p_szary': 'Fabric',
             'p_wino': 'Fabric', 'patyk': 'Wood', 'patyk2': 'Wood', 'patyk3': 'Wood', 'podloze': 'Ground',
             'podloze2': 'Ground', 'sciern': 'Grass', 'skraj': 'Grass', 'sloma': 'Grass', 'strzecha': 'Grass',
             'strzecha2': 'Grass', 'strzecha3': 'Grass', 'szew': 'Fabric', 'trzcina': 'Grass', 'woda': 'SmoothPlastic',
             'zboze': 'Grass', 'zboze2': 'Grass', 'zdzblo': 'Grass', 'ziemia2': 'Ground', 'ziemia3': 'Ground',
             'zwiedle': 'Grass', 'zywoplot': 'Grass', 'zywoplot2': 'Grass', 'zywoplot3': 'Grass'}
CROW_PLANTS = ['krucze_zboze_', 'krucze_pole_', 'krucze_trawy_']
# the art's dead tree 1 and field stone 4 stand in the middle of road 2 (map (-98, -40) and (-102, -30)): the tree 11 studs
# east, by the weeds' edge, the stone 10 west, before the fence. (mesh, point, move, how far its parts reach)
CROW_MOVES = [('krucze_drzewa', (-104.0, 24.0), (11.0, 0.0), 20.0), ('krucze_kamienie', (-108.0, 14.0), (-10.0, 0.0), 4.0)]


def crow_moved(x, y):
    """Where the thing the art stood at (x, y) stands."""
    for _, at, by, _ in CROW_MOVES:
        if at == (x, y):
            return x + by[0], y + by[1]
    return x, y


def crow_move(objs):
    """Moves them off the road, each with its foot on the ground of its new place."""
    ns = art_namespace('krucze-pole/build_v02.py')
    for name, (x, y), (dx, dy), reach in CROW_MOVES:
        up = ns['H'](x + dx, y + dy) - ns['H'](x, y)
        for ob in objs:
            if ob.name.startswith(name):
                inv = ob.matrix_world.inverted()
                for v in ob.data.vertices:
                    p = ob.matrix_world @ v.co
                    if math.hypot(p.x - x, p.y - y) < reach:
                        v.co = inv @ (p + Vector((dx, dy, up)))


def crow_collision(objs, spec):
    """From the art's own layout (build_v02.py), every foot a stud in the ground of its place: the oak's rock with its ramp,
    the trunk, the tower's wall and ledge (its doorway open), the barn as a solid heap, crags, haystacks, scarecrows,
    trees, piers, lantern stones, field stones, the cart, the plough, the fences' standing spans. No collision: every
    plant and soil, hedges, nests, sheaves, pumpkins, branches."""
    from mathutils.bvhtree import BVHTree
    ns = art_namespace('krucze-pole/build_v02.py')
    H = ns['H']
    n = 76
    verts = [Vector((-150 + 4 * i, -150 + 4 * j, H(-150 + 4 * i, -150 + 4 * j))) for j in range(n) for i in range(n)]
    land = [(BVHTree.FromPolygons(verts, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
                                          for j in range(n - 1) for i in range(n - 1)]), (-150, 150, -150, 150), -9.0, 9.0)]

    def post(x, y, r, h):
        z = H(x, y)
        return cyl((round(x, 2), round(y, 2)), round(r, 2), (round(z - 1.0, 1), round(z + h, 1)))
    # the rock and its ramp: v01's, turned round the rock's middle
    (tx, ty), turn = ns['TORC'], ns['TORR']
    c, s = math.cos(turn), math.sin(turn)
    base = min(H(tx + 22 * math.cos(i * 0.785), ty + 22 * math.sin(i * 0.785)) for i in range(8)) + 0.15
    way = [(-14.4, 18.4, 0.2), (-10.0, 16.0, 1.3), (-5.5, 14.2, 2.6), (4.2, 13.7, 5.2), (12.2, 17.2, 7.9),
           (16.9, 23.4, 10.5), (17.4, 30.0, 12.9), (14.9, 35.5, 14.1)]
    way = [(round(tx + (x - 4) * c - (y - 31) * s, 2), round(ty + (x - 4) * s + (y - 31) * c, 2), round(z + base, 2))
           for x, y, z in way]
    print('CROW RAMP', way)
    out = solid_boxes(objs, {'names': ['krucze_skala_dab'], 'step': 2.0, 'tol': 1.2, 'zmin': 1.2, 'foot': 6.0, 'ground': land,
                             'paths': ((way, 2.3),)})
    out += walk_path(way, 2.4)
    out += solid_boxes(objs, {'names': ['krucze_dab_pien'], 'step': 2.0, 'tol': 2.5, 'zmin': 1.5, 'top': 40.0, 'ground': land,
                              'paths': ((way, 2.3),)})
    # the tower: v01's, scaled 0.92, turned 205 and tilted; its doorway (v01 at -15 degrees) 4 wide
    ox, oy = ns['TOWER']
    door = math.radians(205.0 - 15.0)

    def open_door(x, y, lo, hi):
        u, v = (x - ox) * math.cos(door) + (y - oy) * math.sin(door), (y - oy) * math.cos(door) - (x - ox) * math.sin(door)
        return u > 3.0 and abs(v) < 2.6 and lo < 6.0
    out += solid_boxes(objs, {'names': ['krucze_wieza_mur', 'krucze_wieza_polka'], 'step': 1.5, 'tol': 2.5, 'zmin': 1.2,
                              'foot': 4.0, 'fuse': 5.0, 'ground': land, 'keep_out': open_door})
    out += solid_boxes(objs, {'names': ['krucze_skalki'], 'step': 3.0, 'tol': 3.0, 'zmin': 1.5, 'ground': land, 'foot': 6.0})
    # the barn: under its slid ridge a solid heap in slices along it, each three boxes high
    bx, by = ns['BARN']
    f, z = (bx, by, math.radians(200.0)), H(bx, by)
    out.append(frame_box(f, (-16.6, -14.4), (-9.6, 9.6), (z - 1.0, z + 7.5)))
    out.append(frame_box(f, (-16.6, -14.4), (-5.0, 5.0), (z - 1.0, z + 12.5)))
    for k in range(6):
        t = (k + 0.5) / 6.0
        x0 = -14.4 + k * 5.2
        ridge, eave, wide = 15.4 + (2.4 - 15.4) * t, max(0.8, 5.9 + (0.4 - 5.9) * 1.5 * t), 11.9 + 1.5 * t
        for u in (0.9, 0.6, 0.28):
            top = ridge + (eave - ridge) * u
            if top > 1.0:
                out.append(frame_box(f, (x0, x0 + 5.2), (-wide * u, wide * u), (z - 1.0, z + top)))
    for x, y, r, h, slump in ns['HAY']:
        out.append(post(x + slump * r * 0.4, y, r * 0.98, h * 0.72))
    for x, y, _, size, *_rest in ns['SCARE']:
        out.append(post(x, y, 0.45 * size, 4.6 * size))
    for x, y, size, _ in ns['TREES']:
        x, y = crow_moved(x, y)
        out.append(post(x, y, 1.3 * size, 11.0 * size))
    for x, y, r, h in ((-88, 8.4, 2.2, 8.0), (-90, -9.6, 2.1, 4.8), (87, -61.5, 1.6, 4.2), (-52, 26, 1.5, 4.0), (66, 40, 1.6, 4.2)):
        out.append(post(x, y, r, h))
    for x, y, size in ((-34, -66, 1.3), (22, -18, 1.1), (90, 34, 1.4), (-108, 14, 1.0), (-58, 24, 1.0), (72, -78, 1.2),
                       (6, 84, 1.0)):
        x, y = crow_moved(x, y)
        out.append(post(x, y, 1.9 * size, 2.4 * size))
    z = H(-12, -60)
    out.append(frame_box((-12, -60, 0.9), (-4.9, 4.9), (-3.1, 3.1), (z - 1.0, z + 4.2)))
    z = H(94, -14)
    out.append(frame_box((94, -14, 1.2), (-6.0, 8.5), (-1.3, 1.3), (z - 1.0, z + 2.8)))
    for points, gone, down in ns['FENCES']:
        q = ns['resample'](points, 7.0)
        for k, (a, b) in enumerate(zip(q, q[1:])):
            if k not in gone and k not in down:
                z = (H(*a) + H(*b)) / 2
                out.append(seg_box(a, b, 0.4, (round(z - 1.2, 1), round(z + 3.6, 1))))
    return out


PREPARED['world_crow_field_01'] = {
    'art': 'krucze-pole/v02.glb', 'source': 'swiat.krucze-pole v02', 'prefix': 'krucze',
    'drop': ['world_crow_field_01__ref'] + CROW_PLANTS,
    'edit': crow_move,
    'mats': dict(R13_MATS, **CROW_MATS),
    'shadowless': ['krucze_' + m for m in ('gleba', 'gleba2', 'gleba3', 'podloze', 'podloze2', 'obrzeze', 'skraj', 'bloto', 'woda',
                                           'trzcina', 'pioro', 'pioro2', 'ogien')],
    'lights': [light(p, 14, 1.2, '#FFA352') for p in ((-87.8, 8.1, 8.6), (-52.0, 26.0, 4.1), (66.0, 40.0, 3.6),
                                                      (87.0, -61.5, 4.5), (-6.5, -90.0, 1.4), (3.3, -82.4, 18.2))],
    'collide_fn': crow_collision,
}
PREPARED['world_crow_field_grain_01'] = {
    'art': 'krucze-pole/v02.glb', 'source': 'swiat.krucze-pole v02', 'prefix': 'lany',
    'keep': CROW_PLANTS,
    'mats': dict(R13_MATS, **CROW_MATS),
    'shadowless': ['lany_' + m for m in ('chwast', 'chwast2', 'darn2', 'klos', 'obrzeze', 'oset', 'sciern', 'zboze', 'zboze2',
                                         'zdzblo', 'zwiedle')],
}
# (end krucze-pole)


# prepared: twierdza-olbrzymow
def hold_put(M, c):
    """A collision piece written in the frame of the matrix M (moved, turned about the vertical, scaled) in the scene's."""
    p = M.translation
    ex, ey = M.to_3x3() @ Vector((1, 0, 0)), M.to_3x3() @ Vector((0, 1, 0))
    sx, sy, turn = ex.length, ey.length, math.degrees(math.atan2(ex.y, ex.x))

    def at(x, y):
        return p.x + ex.x * x + ey.x * y, p.y + ex.y * x + ey.y * y

    def up(z):
        return round(z[0] + p.z, 2), round(z[1] + p.z, 2)
    if c['kind'] == 'cyl':
        return cyl(tuple(round(v, 2) for v in at(*c['c'])), round(c['r'] * sx, 2), up(c['z']))
    x0, x1, y0, y1 = c['x'][0], c['x'][1], c['y'][0], c['y'][1]
    cx, cy = at((x0 + x1) / 2, (y0 + y1) / 2)
    hx, hy = (x1 - x0) / 2 * sx, (y1 - y0) / 2 * sy
    out = dict(c, x=(round(cx - hx, 2), round(cx + hx, 2)), y=(round(cy - hy, 2), round(cy + hy, 2)), z=up(c['z']),
               yaw=round((c.get('yaw') or 0) + turn, 2) or None)
    if c['kind'] == 'ramp':
        out['base'] = round(c['base'] + p.z, 2)
    return out


def hold_tower(rb, rt, h, z0=0.0, floor=None):
    """An eight-sided tower round its own axis as cylinders: its flared foot, the shaft in three, the head."""
    def r(z):
        return (rb + (rt - rb) * (z - z0) / (h - z0)) * 1.04
    a, b = (floor, floor + 30.0) if floor else (z0 + (h - z0) * 0.35, z0 + (h - z0) * 0.7)
    cuts = [z0 + 5.5, a, b, h - 4.5]
    out = [cyl((0, 0), round((rb + 2.6) * 1.02, 2), (z0, z0 + 5.5))]
    out += [cyl((0, 0), round(r(p), 2), (p, q)) for p, q in zip(cuts, cuts[1:])]
    out.append(cyl((0, 0), round((rt + 3.4) * 1.03, 2), (h - 4.5, h + 13.0)))
    return out


def hold_mound(x, y, a, b, h, z=-0.5):
    """A drift of snow (the art's half ellipsoid) in steps a player walks up."""
    out, top = [], 1.9
    while top < h + z - 0.2:
        f = math.sqrt(max(0.0, 1 - ((top - 0.9 - z) / h) ** 2))
        for u, v in ((0.95, 0.42), (0.74, 0.74), (0.42, 0.95)):
            out.append(box((round(x - a * f * u, 2), round(x + a * f * u, 2)), (round(y - b * f * v, 2), round(y + b * f * v, 2)), (0.0, round(top, 1))))
        top += 1.9
    return out


def hold_scene(spec):
    """The art's layout: the matrices of its repeated groups by name and part, the pen's boulders and rails, the places of
    the things along the lower court's edges."""
    ns = art_namespace(spec['art_build'])
    rec = record_steps(ns, ['pen_stone', 'pen_rail'], lambda n: n['build_scene']())
    rec.update({k: ns[k] for k in ('SHIELD', 'SLEDGE', 'BONES', 'BLOCKS', 'HAY', 'TROUGH', 'DRIFTS')})
    rec['PAN'] = ns['pen_at'](ns['PEN_FIRE'])
    for items in ns['BM'].values():
        for bm in items.values():
            bm.free()
    return ns['INST'], rec


def hold_bowl(M):
    return [hold_put(M, c) for c in (cyl((0, 0), 5.4, (-1.0, 3.0)), cyl((0, 0), 3.6, (3.0, 15.4)), cyl((0, 0), 7.8, (15.4, 21.0)))]


def hold_collision(objs, spec):
    """The walls from the art's own layout: every piece of curtain wall as its body, the walk at 48, the parapet and its
    teeth, the drift at its foot as a ramp; the towers as cylinders with the gallery round their inner side; the
    gatehouse with its passage open and the two doors as they stand; the forge, the pen's slabs, the bowls, the drifts in
    the court in steps, the ice against the walls; the rock shoulders from their mesh. No collision: the king's face,
    horns, banners, nests, flames, flagstones, arms on the wall."""
    inst, art = hold_scene(spec)
    walk, out = 48.0, []
    for name, extra in (('mur_a', [box((-6.0, 6.0), (-17.0, -9.0), (0, 18.0)), box((-5.0, 4.0), (-12.8, -9.0), (18.0, 34.0))]),
                        ('mur_b', [box((-13.5, 3.5), (-13.0, -9.0), (0, 18.0))])):
        v = 0 if name == 'mur_a' else 1
        body = [box((-15, 15), (-9.0, 6.6), (0, 46.4)), box((-15, 15), (-9.4, 7.8), (46.4, walk)),
                box((-15, 15), (-9.4, -4.0), (walk, 52.6)), ramp((-15, 15), (-19.6, -11.8), (0.0, 4.6), 0.0),
                box((-15, 15), (-11.8, -9.0), (0, 5.0))]
        # (v03: the stones set on end along the walk, each of its own height)
        body += [box((x - w / 2, x + w / 2), (-9.3, -4.5), (52.6, 52.6 + h)) for x, w, h in zip(
            (-11.0, -3.2, 5.2, 12.2), (7.2, 6.8, 8.2, 5.0), ((11.5, 7.0, 14.0, 9.0), (7.0, 13.0, 6.0, 9.5))[v])]
        for _, M in inst[name]:
            out += [hold_put(M, c) for c in body + extra]
    gallery = []
    for k in range(8):
        a = math.radians(-9.5 + 25 * k)
        c = (20.6 * math.cos(a), 20.6 * math.sin(a))
        gallery.append(rotated_box(c[0], c[1], 5.0, 5.7, (45.4, walk + 0.25), round(math.degrees(a), 2)))
    for _, M in inst['baszta'] + inst['baszta_b']:
        out += [hold_put(M, c) for c in hold_tower(18.5, 15.0, 84.0, 0.0, walk) + gallery]
    for _, M in inst['brama_baszta']:
        out += [hold_put(M, c) for c in hold_tower(20.5, 17.0, 92.0, 0.0, walk)]
    # the gatehouse: the passage 34 wide and 43 high under its shoulders
    for s in (-1, 1):
        out += [box(tuple(sorted((s * 17.0, s * 27.4))), (-137.0, -104.8), (0, 104.0)),
                box(tuple(sorted((s * 16.6, s * 23.4))), (-138.6, -103.4), (0, 58.0)),
                box(tuple(sorted((s * 10.5, s * 17.0))), (-138.0, -104.0), (50.4, 58.0))]
    out.append(box((-17.0, 17.0), (-137.0, -104.8), (57.0, 104.0)))
    for s, turn in ((-1, math.radians(60)), (1, math.radians(-82))):
        dx, dy = -s * math.cos(turn), -s * math.sin(turn)
        out.append(seg_box((s * 17.0 + dx * 1.7, -127.0 + dy * 1.7), (s * 17.0 + dx * 14.8, -127.0 + dy * 14.8), 1.7, (0, 48.6)))
    for part, M in inst['misa']:
        if part == 'a':
            out += hold_bowl(M)
    for _, M in inst['kry']:
        out += [hold_put(M, cyl((0, 0), 12.0, (0, 7.0))), hold_put(M, cyl((0, 0), 6.0, (7.0, 24.0)))]
    # the forge: its floor a step up, the furnace with its mouth, the chimney, the anvil, the hammer, the trough
    X, Y = 88.0, -62.0
    out += [box((X - 21.8, X + 13.8), (Y - 18.8, Y + 18.8), (0, 2.0)), box((82.8, 100.2), (-69.2, -46.8), (2.0, 28.0)),
            box((79.8, 82.8), (-66.6, -63.0), (2.0, 14.0)), box((79.8, 82.8), (-53.0, -49.4), (2.0, 14.0)),
            box((79.6, 82.8), (-67.0, -49.0), (13.8, 18.4)), cyl((93.0, -58.0), 6.4, (28.0, 65.0))]
    f = (X - 15.5, Y - 9.0, 0.25)
    out += [cyl(f[:2], 4.0, (2.0, 7.6)), frame_box(f, (-8.0, 5.4), (-2.4, 2.4), (7.6, 12.0)),
            frame_box(f, (3.1, 12.1), (-8.9, -3.9), (2.0, 6.8)), frame_box((X - 13.0, Y + 13.0, 0.1), (-8, 8), (-3.4, 3.4), (2.0, 7.4))]
    for a, _, _ in art['pen_stone']:
        x, y, w, d, h, rz = a[:6]
        out.append(rotated_box(round(x, 2), round(y, 2), w / 2, d / 2, (0, round(h - 0.2, 1)), round(math.degrees(rz), 2)))
    for a, _, _ in art['pen_rail']:
        out.append(seg_box(a[0], a[1], 2.0, (0, 12.0)))
    # the pen's gate: its post, the hurdle swung out on it
    out += [cyl((-56.4, -72.2), 1.9, (0, 19.0)), seg_box((-54.8, -71.1), (-48.4, -83.6), 1.6, (0, 14.4))]
    for s in (-1, 1):
        for e in (0, 1):
            out.append(cyl((-62.0 + e * 5, -54.0 + s * (15.8 - e * 1.4)), 1.7, (0, 14.0)))
    for x, y, r, h in ((-96, -72, 8, 9.4), (-90, -76, 6, 5.8)):
        out += [cyl((x, y), round(r * q, 2), (0, round(h * t, 1))) for q, t in ((0.96, 0.5), (0.72, 0.8), (0.4, 0.98))]
    out.append(box((-104, -98), (-58, -38), (0, 4.5)))
    for d in ((-98, -96, 15, 10, 7), (95, -98, 16, 10, 7), (-60, -104, 14, 6, 4), (62, -104, 13, 6, 4), (-104, -8, 10, 9, 6)):
        out += hold_mound(*d)
    # the champion's place (its meshes are in the keep's file): the dais, the seat between its arms, the stones of the back,
    # the two fires, the hearth in the terrace wall, the shield on the ramp's wall; the axe on the terrace by its haft
    out += [box((93.2, 110.0), (-37.4, -12.6), (0, 2.8)), box((98.0, 108.0), (-32.4, -17.6), (2.8, 11.6)),
            box((97.0, 107.0), (-36.2, -31.8), (2.8, 16.2)), box((97.0, 107.0), (-18.2, -13.8), (2.8, 16.2)), box((104.6, 110.0), (-36.0, -14.0), (2.8, 28.0))]
    for x, y in ((90.5, -40.0), (94.0, -8.5)):
        out += [cyl((x, y), 3.5, (0, 7.0)), cyl((x, y), 4.6, (7.0, 9.4))]
    out += [box((59.2, 84.8), (-5.4, -1.0), (0, 18.0)), box((52.8, 55.2), (-15.0, -0.4), (0, 16.0)), box((52.8, 53.8), (-34.0, -17.0), (0, 14.4))]
    out += [cyl((-76.5, -15.5), 1.9, (0, 6.0)), cyl((-75.6, -12.4), 1.9, (4.0, 13.0))]
    # along the court's edges: the split shield, the sledge, the bones, the fallen stones
    out += [frame_box(art['SHIELD'], (-7.6, 7.6), (-0.8, 3.4), (0, 7.0)), frame_box(art['SHIELD'], (-7.0, 7.6), (-9.6, -0.8), (0, 2.4)),
            frame_box(art['SLEDGE'], (-8.2, 9.8), (-4.8, 4.8), (0, 9.0)), cyl(art['BONES'][:2], 8.0, (0, 2.4)), cyl(art['BONES'][:2], 5.0, (2.4, 6.0))]
    out += [frame_box((x, y, rz), (-6.6 * k, 6.6 * k), (-4.4 * k, 4.4 * k), (0, 6.6 * k)) for x, y, rz, _, k in art['BLOCKS']]
    # the pen's side: the pan on its boulder, the hay by the gate, the manger, the drifts at the walls' feet as steps
    x, y, r, h = art['HAY']
    out += [cyl(art['PAN'], 2.8, (12.4, 17.0)), cyl((x, y), round(r * 0.85, 2), (0, round(h * 0.45, 1))), cyl((x, y), round(r * 0.5, 2), (0, round(h * 0.85, 1))),
            frame_box(art['TROUGH'], (-8.2, 8.2), (-2.9, 2.9), (0, 4.7))]
    for x, y, a, hw, q, h in art['DRIFTS']:
        out += [frame_box((x, y, a + math.pi / 2), (-hw * u, hw * u), (-q * v, 1.0), (0, round(h * t, 1))) for u, v, t in ((0.8, 0.6, 0.38), (0.6, 0.3, 0.7))]
    out += storey_boxes(objs, {'names': ['twierdza_turnie'], 'step': 4.0, 'tol': 5.0, 'high': (40.0, 14.0), 'zmin': 1.6, 'foot': 30.0})
    return out


def hold_keep_collision(objs, spec):
    """The terrace (the upper court, 24), the giants' four steps, the players' ramp beside them, the two ramps on to the
    wall walks with their landings, the blocks along them and the teeth on the edge; the table and the benches with the
    way under them open; the frozen stream and the two falls; the keep round its throne hall: the doorway (28 x 40) and
    the hall open, the hearth's stones, the cauldron, the throne. No collision: skull, banners, axe, tankards, flames,
    the glacier in the keep's shoulder (nobody gets there)."""
    inst, _ = hold_scene(spec)
    up, walk = 24.0, 48.0
    out = [box((-121, 121), (-1.0, 150), (0, up))]
    out += [box((-28, 28), (-28 + 7 * k, 0 if k < 3 else 2), (0, 6.0 * (k + 1))) for k in range(4)]
    out += [box((s * 32 - 4, s * 32 + 4), (-34, 4), (0, up + 3)) for s in (-1, 1)]
    out.append(ramp((36, 48.8), (-55, 1.0), (0.0, up + 0.05), 0.0))
    for k in range(5):
        y = -46 + 10.4 * k
        out.append(box((48.6, 53.0), (round(y - 4.4, 2), round(y + 4.4, 2)), (0, round((y + 55) / 56 * up + 6.5, 1))))
    for s in (-1, 1):
        for k in range(6):
            if s > 0 or k > 1:
                x = s * (57 + 11.5 * k)
                out.append(box((x - 3.4, x + 3.4), (-0.6, 3.4), (up, up + 5.4 + k % 2)))
    for s, xo in ((-1, 118.0), (1, 113.8)):
        xi = xo - 11
        out += [ramp(tuple(sorted((s * xi, s * (xo + 2)))), (59, 6), (up + 0.05, walk + 0.05), up - 1),
                box(tuple(sorted((s * xi, s * (xo + 3)))), (-8.4, 6), (0, walk + 0.05))]
        for k in range(4):
            y = 47 - 11.5 * k
            out.append(box(tuple(sorted((s * (xi - 3), s * (xi + 0.4)))), (y - 4.6, y + 4.6),
                           (up, round(up + (59 - y) / 53 * (walk - up) + 4.5, 1))))
    for part, M in inst['misa']:
        if part == 'b':
            out += hold_bowl(M)
    # the great beast's ribs: each one's foot and the shaft over it
    for x, y, z in ((32.0, -8.0, up + 3), (31.0, 26.0, up), (33.0, 40.0, up)):
        for s in (-1, 1):
            out += [cyl((s * x, y), 3.3, (z, z + 6)), cyl((s * (x + 2.8), y - 0.5), 3.5, (z + 6, z + 17))]
    # the giants' table 15 up and their benches 8 up, walked under
    tx, ty = 74.0, 30.0
    out.append(box((tx - 6.8, tx + 6.8), (ty - 18, ty + 18), (up + 13, up + 15.2)))
    out += [cyl((tx + sx * 4.9, ty + sy * 13.6), 1.6, (up, up + 13.2)) for sx in (-1, 1) for sy in (-1, 1)]
    for s in (-1, 1):
        x = tx + s * 11
        out.append(box((x - 2.5, x + 2.5), (ty - 15.6, ty + 15.6), (up + 5.3, up + 7.95)))
        out += [box((x - 2.1, x + 2.1), (ty + dy - 1.8, ty + dy + 1.8), (up, up + 5.4)) for dy in (-10, 10)]
    # the frozen stream a stud up, the lower falls into the outer court, the upper falls down the keep
    out += [box(x, y, (up, up + 1.0)) for x, y in (((-63, -37), (-1, 12)), ((-61, -34), (12, 26)), ((-58, -31), (26, 38)), ((-55, -27), (38, 47)))]
    out += [box((-66, -37), (-11, -1), (0, 12.0)), box((-65, -38), (-7.5, -1), (12.0, up + 1.0)), box((-63, -39), (-20, -11), (0, 0.9)),
            box((-66, -39), (-14.0, -11), (0.9, 4.0)), box((-56, -25), (42.6, 45.0), (up, up + 3.0)),
            box((-59, -20), (45.0, 54), (up, 80.0))]
    # the keep
    for s in (-1, 1):
        out += [box(tuple(sorted((s * 30.3, s * 58.4))), (52.6, 146), (up, 92)), box(tuple(sorted((s * 13.8, s * 30.3))), (52.6, 64), (up, 80)),
                box(tuple(sorted((s * 13.6, s * 22))), (50.8, 52.6), (up, 72))]
        out += [box(tuple(sorted((s * 58.4, s * 66.5))), (y - 5.4, y + 5.4), (up, 52.0)) for y in (76, 100, 124)]
    out += [box((-13.8, 13.8), (50, 64), (68, 80)), box((-30.3, 30.3), (130.2, 146), (up, 80)), box((-30.3, 30.3), (56, 146), (80, 92)),
            box((22.9, 32.1), (44.6, 52.6), (up, 56)), box((-22.7, -16.3), (47.0, 52.6), (up, 50)),
            box((-41, 41), (65, 142), (92, 139)), cyl((4, 106), 22.0, (139, 185))]
    for x, y, h in ((56, 60, 120), (-54, 122, 146)):
        out += [hold_put(Matrix.Translation((x, y, 0)), c) for c in hold_tower(13.5, 11.5, float(h), up)]
    # the throne hall
    out.append(cyl((0, 84), 9.0, (up, up + 1.1)))
    out += [cyl((round(10 * math.cos(2 * math.pi * k / 13), 2), round(84 + 10 * math.sin(2 * math.pi * k / 13), 2)), 2.4, (up, up + 3.3))
            for k in range(13)]
    out.append(cyl((-4.6, 85.4), 5.0, (up, up + 10.3)))
    out += [box((-13, 13), (99.6, 117), (up, up + 3)), box((-7.4, 7.4), (103.5, 113), (up + 3, up + 12.3)), box((-11.4, 11.4), (113, 118.5), (up, up + 25.3)),
            box((-8.2, 8.2), (113, 118.5), (up + 25.3, up + 43))]
    out += [box(tuple(sorted((s * 6.6, s * 10.5))), (102.7, 114), (up + 3, up + 18)) for s in (-1, 1)]
    return out


HOLD_MATS = dict(PREPARED_MATS, kam='Slate', kam2='Slate', kam3='Slate', plyta='Slate', plyta2='Slate', lod='Ice', lod2='Ice', lod3='Ice',
                 lod_g='Ice', snieg='Snow', snieg2='Snow', slad='Snow', kora='Wood', drewno='Wood', sloj='Wood', metal='Metal', kosc='SmoothPlastic',
                 futro='Fabric', baner='Fabric', znak='Fabric', zar='Neon', ogien='Neon', ogien2='Neon', okno='Neon', zimny='Neon')
HOLD_HEARTH = 72.0  # the hearth in the terrace wall, by the champion's seat
HOLD_GLOW = ['twierdza_zar', 'twierdza_ogien', 'twierdza_ogien2', 'twierdza_okno', 'twierdza_zimny', 'twierdza_znak']
PREPARED['world_giants_hold_01'] = {
    # Lodowe Szczyty, the Frost Giants' Hold (frostpeak_pass, 78-86), the first of two files at one origin: a horseshoe of
    # curtain walls 293 x 298 with their walk at 48, six towers, the gatehouse as the giant king's head (its passage 34
    # wide, the doors half open), the outer court with the plaza, the forge and the mammoths' pen. The origin is on the
    # way in at the outer court's level, 136 inside the gate's face; the way in at -Y.
    'art': 'twierdza-olbrzymow/v03_a.glb', 'source': 'swiat.twierdza-olbrzymow v03', 'prefix': 'twierdza',
    'art_build': 'twierdza-olbrzymow/build_v03.py', 'drop': ['world_giants_hold_01__ref'], 'mats': HOLD_MATS, 'shadowless': HOLD_GLOW,
    'lights': [fire(p, 45, 2.0, '#FF8033') for p in ((-31, -169, 30), (31, -169, 30), (-46, -99, 30), (50, -101, 30))] + [
        fire((74, -58, 12), 30, 1.8, '#FF8033'),
        fire((HOLD_HEARTH, -9, 8), 34, 2.2, '#FF8033'), fire((90, -36, 16), 32, 1.8, '#FF8033'), fire((91, -11, 16), 32, 1.8, '#FF8033'),
        fire((57, -26, 16), 30, 1.6, '#FF8033'), fire((-55, -71, 24), 40, 1.8, '#FF8033'), fire((-63, -36, 21), 34, 1.6, '#FF8033')],
    'fx': [{'kind': 'smoke', 'p': (93.0, -58.0, 66.0), 'color': '#6E7480'}],
    'collide_fn': hold_collision,
}
PREPARED['world_giants_hold_keep_01'] = {
    # the second file: the upper court at 24 with the giants' stair, the players' ramps up to it and on to the wall
    # walks, the table, the frozen falls, the keep (185, its crown of ice 208) round the open throne hall
    'art': 'twierdza-olbrzymow/v03_b.glb', 'source': 'swiat.twierdza-olbrzymow v03', 'prefix': 'twierdza',
    'art_build': 'twierdza-olbrzymow/build_v03.py', 'drop': ['world_giants_hold_keep_01__ref'], 'mats': HOLD_MATS, 'shadowless': HOLD_GLOW,
    'lights': [fire(p, 40, 1.6, '#FF8033') for p in ((-20, 45, 54), (20, 45, 54))] + [
        light(p, 40, 1.6, '#66CCFF', lamp=False) for p in ((-32, -30, 57), (32, -30, 57))] + [
        fire((3, 83, 33), 50, 2.2, '#FF8033'), fire((0, 98, 64), 50, 1.2, '#FF8033'), fire((4, 100, 205), 60, 1.6, '#FF8033'),
        light((-40, 40, 62), 55, 1.8, '#59ADFF', lamp=False), light((-50, -18, 16), 30, 1.4, '#59ADFF', lamp=False),
        light((-36, 56, 136), 55, 1.4, '#59ADFF', lamp=False)],
    'collide_fn': hold_keep_collision,
}
# (end twierdza-olbrzymow)

# prepared: kurhan-hrimvalda (bossy)
# how far the loose pieces round the barrow sink, so none hangs over the game's ground (tools: bottom against
# Data/Terrain/frostpeak)
KURHAN_SINK = {
    'glazy_03': 4, 'glazy_04': 3, 'glazy_05': 5, 'glazy_07': 7, 'glazy_08': 12, 'glazy_10': 14, 'glazy_11': 17,
    'holdownik_t_01': 2, 'holdownik_t_02': 3.5, 'holdownik_t_03': 4, 'holdownik_w_01': 2, 'holdownik_w_02': 3.5,
    'holdownik_w_03': 4.5, 'holdownik_w_04': 3.5, 'kry_04': 2, 'kry_08': 6, 'kry_10': 7, 'kry_14': 2, 'kry_17': 10,
    'kry_18': 14, 'kry_19': 10, 'kry_20': 7,
}
KURHAN_FLOOR = 0.07  # the slabs' top
KURHAN_R = 135.0  # the open floor (Data/WorldBoss.spots r)


def kurhan_edit(objs):
    for ob in objs:
        ob.location.z -= KURHAN_SINK.get(ob.name[len('kurhan_'):], 0)
    bpy.context.view_layer.update()


def kurhan_collision(objs, spec):
    """The floor, the thrones (stool, seat, back), the front with its two wings and its two broken lids, the closed chamber
    round the gate's open way, the king's throne over it, the guards, the bowls, the kneelers, the blocks, a full wall of
    ice in each gap between the thrones; an unseen wall in the gate for players only (the boss may come out of the
    chamber). No collision: crowns, cracks, snow, icicles, flames, the chamber's own meshes, the ice teeth in the gate."""
    out = [dict(cyl((0, 0), KURHAN_R + 2, (-2.0, KURHAN_FLOOR)), color='#303A49')]

    def of(ob, x, y, z):
        m = ob.matrix_world
        t, q, s = m.to_translation(), m.to_euler(), m.to_scale()
        return frame_box((t.x, t.y, q.z), (x[0] * s.x, x[1] * s.x), (y[0] * s.y, y[1] * s.y), (t.z + z[0] * s.z, t.z + z[1] * s.z))

    for ob in sorted(objs, key=lambda o: o.name):
        n = ob.name[len('kurhan_'):]
        if n.startswith('tron_') and n != 'tron_krola':
            broken = n.startswith('tron_zlamany')
            out += [of(ob, (-25, 25), (-29.6, -18.5), (-4, 7)), of(ob, (-29.6, 29.6), (-18.5, 21.3 if broken else 29), (-4, 45))]
            out += [of(ob, (-17, 17), (21.3, 62), (-4, 14)), of(ob, (-17, 10), (62, 86), (-4, 20))] if broken else [
                of(ob, (-28.5, 28.5), (6, 24), (45, 75))]
        elif n.startswith('strazniczy'):
            out.append(of(ob, (-9.2, 9.2), (-5.3, 5.3), (0, 62)))
        elif n.startswith('holdownik'):
            out.append(of(ob, (-4.2, 4.2), (-5.2, 5.8), (0, 9.8)))
        elif n.startswith('misa'):
            t, s = ob.matrix_world.to_translation(), ob.matrix_world.to_scale()
            top = max((ob.matrix_world @ v.co).z for v in ob.data.vertices)
            out.append(cyl((round(t.x, 2), round(t.y, 2)), round(4.4 * s.x, 2), (round(t.z - 2, 2), round(t.z + (top - t.z) * 0.55, 2))))
        elif n.startswith('glazy'):
            out += [of(ob, (-6.4, 7), (-4.5, 4.5), (-1, 7)), of(ob, (6, 12), (-1, 5), (-1, 5))]
        elif n.startswith('kry'):
            out.append(of(ob, (-6.6, 7), (-6, 3.8), (-0.6, 10)))
        elif n.startswith('wieko_l'):
            out.append(of(ob, (-35.6, 1), (-5.2, 4), (-36, 36)))
        elif n.startswith('wieko_p'):
            out.append(of(ob, (-1, 35.6), (-5.2, 4), (-36, 36)))
    # the gaps between the thrones
    for deg in (118, 144, -118, -144):
        a = math.radians(deg)
        out.append(frame_box((166 * math.sin(a), 166 * math.cos(a), -a), (-7, 7), (-10, 10), (-2, 40)))
    for s in (-1, 1):
        f = (s * 67.0, 158.0, math.radians(-s * 24))
        out.append(frame_box(f, tuple(sorted((0, s * 78))), (1, 30), (-2, 100)))
        out.append(box(tuple(sorted((s * 54, s * 69))), (151, 175), (-2, 122)))
        out.append(box(tuple(sorted((s * 54, s * 68))), (175, 238), (-2, 122)))
    out += [box((-68, 68), (222, 238), (-2, 122)), box((-69, 69), (150, 238), (119, 146)), box((-60, 60), (146, 222), (146, 226)),
            box((-50, 50), (200, 230), (226, 388))]
    out.append(dict(box((-58, 58), (157.5, 161.5), (-1, 121)), players=True))
    return out


KURHAN_MATS = {'kam': 'Slate', 'kam_c': 'Slate', 'kam_j': 'Slate', 'kam_k': 'Slate', 'wneka': 'Slate', 'lod': 'Ice', 'lod_c': 'Ice',
               'blask': 'Neon', 'blask_c': 'Neon', 'snieg': 'Snow', 'zbroja': 'Metal', 'zbroja_c': 'Slate', 'zloto': 'Metal',
               'zloto_c': 'Metal', 'plyta': 'Slate', 'plyta_b': 'Slate', 'plyta_j': 'Slate', 'lod_p': 'Glacier', 'lod_pc': 'Glacier',
               'fuga': 'Slate', 'zelazo': 'CorrodedMetal', 'ogien': 'Neon', 'ogien_j': 'Neon'}
PREPARED['world_hrimvald_barrow_01'] = {
    # Lodowe Szczyty, Hrimvald's Barrow (the world boss's place, Data/WorldBoss): a floor 270 across in a ring of eight
    # giants' thrones (128-240), the king's throne 392 over the gate of his chamber (108 x 120). The origin is the floor's
    # centre, the main way in at -Y, two side ways in at +-76 degrees. The owner's 100 (v5).
    'art': '../bossy/kurhan-hrimvalda/v5.glb', 'source': 'bossy.kurhan-hrimvalda v5', 'prefix': 'kurhan',
    'art_build': '../bossy/kurhan-hrimvalda/build.py', 'mats': KURHAN_MATS,
    'shadowless': ['kurhan_blask', 'kurhan_blask_c', 'kurhan_ogien', 'kurhan_ogien_j', 'kurhan_plyta', 'kurhan_plyta_b', 'kurhan_plyta_j',
                   'kurhan_lod_p', 'kurhan_lod_pc', 'kurhan_fuga'],
    'lights': [light(p, 60, 2.6, '#FFA04A', lamp=False) for p in ((-41, -206, 32), (41, -206, 32))] + [
        light(p, 56, 2.4, '#FFA04A', lamp=False) for p in ((216.2, 15, 36.5), (201.1, 81.2, 35.5), (-200.6, 81.2, 46.5), (-188.6, 8.7, 32.5))] + [
        light((0, 206, 46), 60, 3.6, '#58C8FF', lamp=False)] + [
        light(p, 60, 2.8, '#58C8FF', lamp=False) for p in ((-52, 144, 34), (52, 144, 34))] + [
        light((0, 190, 300), 60, 2.0, '#7FD6FF', lamp=False)],
    'edit': kurhan_edit, 'collide_fn': kurhan_collision,
}
# (end kurhan-hrimvalda)

# prepared: leze-wyrmow
def lair_solids(spec):
    """The lair's whole model (its build.py `build_model`: the GLBs have lost the faces nobody sees) as objects by group,
    every open foot closed (solid all through for mesh_spans); the caves' linings, which are only skins, left out."""
    ns = art_namespace(spec['art_build'])
    ns['build_model']()
    coll = bpy.data.collections.new('collision')
    bpy.context.scene.collection.children.link(coll)
    objs = ns['realize'](ns['MODEL'], coll, 'c_')
    for ob in objs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        if ob.name == 'c_nory':
            skin = set()
            for e in bm.edges:
                if len(e.link_faces) == 1 and e.link_faces[0] not in skin:
                    stack = [e.link_faces[0]]
                    skin.add(stack[0])
                    while stack:
                        for g in [g for e2 in stack.pop().edges for g in e2.link_faces if g not in skin]:
                            skin.add(g)
                            stack.append(g)
            bmesh.ops.delete(bm, geom=list(skin), context='FACES')
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
    return ns, objs


def lair_down(boxes):
    """What stands on the ground goes down into it: the bowl's floor is 3.6 under the base, the south falls away (a foot up to
    1 over the base too: over the bowl it would hang)."""
    out = []
    for c in boxes:
        if c['z'][0] <= 1.0:
            c = dict(c, z=(-16.0 if (c['c'][0] if c['kind'] == 'cyl' else c['x'][1]) > 92 else -6.0, c['z'][1]))
        out.append(c)
    return out


def lair_collision(objs, spec):
    """The rock: the crags, the ledge under the skull and the frozen falls from their mesh, the brood mother's cave open (its
    sides, back and brow), the burrows' porches; boulders and crystals as cylinders, the clawed rocks as boxes, the higher
    drifts against the walls in steps. No collision: the broken walls' ledges and icicles (they stand out 3 studs, over
    the heads), shelves on the walls, scales, tracks, panes of ice, wind ridges."""
    ns, own = lair_solids(spec)
    rock = ['c_turnie_', 'c_polka_czaszki', 'c_lodospady']
    out = storey_boxes(own, {'names': rock, 'step': 3.0, 'tol': 9.0, 'high': (18.0, 60.0), 'zmin': 1.4, 'foot': 12.0, 'head': 14.0, 'below': 40.0})
    out += storey_boxes(own, {'names': ['c_nory'], 'step': 2.0, 'tol': 5.0, 'high': (13.0, 20.0), 'zmin': 1.4, 'foot': 3.0, 'head': 6.0, 'thin': 1.0})
    out += [box((-11.0, -5.4), (108.0, 126.0), (0, 24.0)), box((21.2, 27.0), (108.0, 126.0), (0, 24.0)), box((-11.0, 27.0), (124.4, 128.0), (0, 30.0))]
    out += piece_posts(own, ['c_glazy'], 1.8, 0.86)
    out += piece_posts([o for o in own if o.name == 'c_krysztaly'], ['c_krysztaly'], 5.0, 0.62)
    for _, pts in island_list(own, ['c_drapane']):
        lo, hi = min(p.z for p in pts), max(p.z for p in pts)
        if hi - lo > 6.0:
            out.append(tidy_box(fitted_box(pts)))
        elif hi - lo > 1.8:
            x, y = [p.x for p in pts], [p.y for p in pts]
            out.append(cyl((round((min(x) + max(x)) / 2, 2), round((min(y) + max(y)) / 2, 2)), round((max(x) - min(x)) * 0.42, 2), (round(lo, 1), round(hi - 0.3, 1))))
    rec = record_steps(ns, ['drift'], lambda n: (n.__setitem__('MODEL', n['Acc']()), n['wyrm'](), n['skull'](), n['crags'](), n['lair']()))
    for a, _, _ in rec['drift']:
        x, y, L, W, h, rz = a
        if h < 2.3:
            continue
        g = ns['ground'](x, y)
        for q, t in ((0.80, 0.36), (0.56, 0.72), (0.28, 1.0)) if h >= 3.0 else ((0.74, 0.55), (0.34, 1.0)):
            out.append(rotated_box(round(x, 2), round(y, 2), round(L * q, 2), round(W * q, 2), (round(g - 2.0, 1), round(g + h * t, 1)), round(math.degrees(rz), 1)))
    drop_objects(own)
    return lair_down(out)


def tidy_box(c):
    return dict(c, **{k: tuple(round(v, 2) for v in c[k]) for k in 'xyz'})


def drop_objects(objs):
    for ob in objs:
        bpy.data.objects.remove(ob)


def lair_bones_collision(objs, spec):
    """The bones and the works: every rib of the gate and of the old skeletons from its own mesh (the way between them open),
    the tail's end on the snow, the cast skin, the old skull; the nests a step up with their eggs; the terrace with its
    three steps, broken walls, obelisk, banner stones, pylons, bowls; lanterns, the way stone. No collision: the spine,
    the neck and the skull (nobody gets there), icicles."""
    ns, own = lair_solids(spec)
    out = storey_boxes(own, {'names': ['c_zebra'], 'step': 1.5, 'tol': 8.0, 'high': (12.0, 40.0), 'zmin': 1.9, 'foot': 1.0, 'thin': 1.5, 'below': 14.0, 'head': 4.0})
    out += storey_boxes(own, {'names': ['c_stare_kosci'], 'step': 1.5, 'tol': 4.0, 'zmin': -1.6, 'foot': 0.0, 'thin': 1.2, 'below': 6.0})
    out += storey_boxes(own, {'names': ['c_zrzucona_skora'], 'step': 2.0, 'tol': 2.5, 'zmin': 0.0, 'foot': 1.0, 'thin': 1.5})
    out += storey_boxes(own, {'names': ['c_ogon'], 'step': 2.0, 'tol': 3.0, 'zmin': 1.0, 'foot': 1.0, 'thin': 1.0, 'below': 7.0})
    out = [c for c in out if c['z'][0] < 3.0 or c['z'][1] - c['z'][0] > 4.0]  # (the crooked tips' lone cells)
    drop_objects(own)
    rec = record_steps(ns, ['nest', 'egg', 'lantern', 'cold_bowl', 'wyrm_pylon', 'banner_stone'],
                       lambda n: (n.__setitem__('MODEL', n['Acc']()), n['wyrm'](), n['skull'](), n['crags'](), n['lair'](), n['terrace']()))
    g = ns['ground']
    for a, _, _ in rec['nest']:
        z = g(a[0], a[1])
        out.append(cyl((a[0], a[1]), round(a[2] * 0.88, 2), (round(z - 2, 1), round(z + 1.8, 1))))
    for a, _, _ in rec['egg']:
        c, s_ = a[0], a[1]
        out.append(cyl((round(c[0], 2), round(c[1], 2)), round(1.7 * s_, 2), (round(c[2] - 3 * s_, 1), round(c[2] + 2.5 * s_, 1))))
    for a, _, _ in rec['lantern']:
        z = g(a[0], a[1])
        out.append(cyl((a[0], a[1]), 1.05, (round(z - 1, 1), round(z + 9.0, 1))))
    for a, _, _ in rec['cold_bowl']:
        x, y, z = a[:3]
        out += [box((x - 1.7, x + 1.7), (y - 1.7, y + 1.7), (z - 0.3, z + 4.2)), cyl((x, y), 2.4, (z + 4.2, z + 6.2))]
    for a, _, _ in rec['wyrm_pylon']:
        x, y, h = a[:3]
        out += [box((x - 3.2, x + 3.2), (y - 3.2, y + 3.2), (-6.0, h - 0.5)), box((x - 3.6, x + 3.6), (y - 3.6, y + 3.6), (h - 0.5, h + 6.5))]
    for a, _, _ in rec['banner_stone']:
        x, y, h = a[:3]
        w = a[5] if len(a) > 5 else 9.0
        out.append(box((x - 2.0, x + 2.0), (round(y - w / 2 - 0.6, 2), round(y + w / 2 + 0.6, 2)), (-3.0, h - 3.6)))
    out += [box((40.5, 88), (-27, 31), (-8, 0.7))]
    out += [box((40.6 - 2.5 * (k + 1), 40.9), (round(-21.0 - k * 0.6, 1), round(25 + k * 0.6, 1)), (-7, round(0.7 - 1.08 * (k + 1), 2))) for k in range(3)]
    out += [box((x0, x1), (y - 1.5, y + 1.5), (-5, h + 0.4)) for x0, x1, y, h in ((47, 58, -28.4, 4.2), (58.3, 66, -28.4, 3.0), (72, 80, -28.4, 3.8), (47, 60, 32.0, 4.0), (60.3, 70, 32.0, 2.6))]
    out += [box((50.4, 57.6), (-3.6, 3.6), (0.3, 2.1)), box((51.2, 56.8), (-2.8, 2.8), (2.1, 3.5)), box((52.1, 55.9), (-1.9, 1.9), (3.5, 28.0)),
            box((59.5, 65.5), (-25.6, -22.6), (0.6, 2.4))]
    z = g(-60, -100)
    out.append(box((-62.4, -57.6), (-101.2, -98.8), (round(z - 1, 1), round(z + 11.6, 1)), round(math.degrees(0.35), 1)))
    return lair_down(out)


LAIR_MATS = dict(PREPARED_MATS, lod_skalny='Ice', lod_jasny='Ice', oko='Neon', skorka='SmoothPlastic', mrok='SmoothPlastic', udeptany='Snow', galaz='Wood',
                 snieg='Snow', skala='Slate', skala_ciemna='Slate', kamien='Slate', bruk='Cobblestone')
LAIR_GLOW = ['leze_lod_blask', 'leze_lampa', 'leze_oko', 'leze_udeptany', 'leze_mrok']
PREPARED['world_wyrm_lair_01'] = {
    # Lodowe Szczyty, the Frost Wyrms' Lair (frostpeak_wyrmspire, 94-100), the first of two files at one origin: the crags
    # (265 x 257, to 136) round a sunken bowl of snow, the brood mother's cave, three burrows, six frozen falls. The origin
    # is the middle of the wyrms' plaza at the plateau's level (the bowl's floor, the terrain's own, is 3.6 under it); the
    # way in at -Y, two more ways out in the north and the south-east.
    'art': 'leze-wyrmow/v03_a.glb', 'source': 'swiat.leze-wyrmow v03', 'prefix': 'leze',
    'art_build': 'leze-wyrmow/build.py', 'drop': ['world_wyrm_lair_01__ref'], 'mats': LAIR_MATS, 'shadowless': [g for g in LAIR_GLOW if g not in ('leze_lampa', 'leze_oko')],
    'lights': [light((8, 115.5, 8.7), 40, 2.0, '#66CCFF', lamp=False), light((8, 104, 4.7), 30, 1.2, '#66CCFF', lamp=False)] + [
        light(p, 40, 1.6, '#66CCFF', lamp=False) for p in ((34, 92, 22), (-50, 88, 20), (-40, 22, 22), (80, -12, 22), (8, 92, 34))] + [
        light(p, 18, 1.2, '#66CCFF', lamp=False) for p in ((-24, 97, 5.2), (14, -67, 6.2), (-72, -47, 6.6))],
    'collide_fn': lair_collision,
}
PREPARED['world_wyrm_lair_bones_01'] = {
    # the second file: the skeleton of the great wyrm (the gate of ribs 34 wide, the neck, the horned skull at 87-156, the
    # tail on the southern crags), older bones, the cast skin, three nests, the dragonspawn's terrace with the obelisk
    'art': 'leze-wyrmow/v03_b.glb', 'source': 'swiat.leze-wyrmow v03', 'prefix': 'leze',
    'art_build': 'leze-wyrmow/build.py', 'drop': ['world_wyrm_lair_bones_01__ref'], 'mats': LAIR_MATS,
    'shadowless': [g for g in LAIR_GLOW if g != 'leze_udeptany'],
    'lights': [light(p, 16, 1.6, '#66CCFF', lamp=False) for p in ((-80, 28.5, 101.9), (-39.4, 41.6, 101.9))] + [
        light(p, 24, 1.2, '#66CCFF', lamp=False) for p in ((-33, 83, 8.6), (27, -49, 9.4), (47, 51, 8.6))] + [
        light(p, 32, 1.6, '#66CCFF', lamp=False) for p in ((46.5, -21, 9.7), (46.5, 25, 9.7), (80.5, -9, 9.7), (80.5, 13, 9.7))] + [
        light((60, 0, 16), 20, 1.0, '#66CCFF', lamp=False)] + [
        lamp(p, 24, 1.4) for p in ((-19, -101, 7.2), (-61, -84, 7.2), (-60, -30, 7.5), (-47, 4, 4.2), (27, -25, 5.3), (27, 31, 3.9), (64, 62, 7.1), (57, 102, 7.5))],
    'collide_fn': lair_bones_collision,
}
# (end leze-wyrmow)
# prepared: twierdza-kultu
def fortress_piece(part):
    """What stops a body and what gives light in one of the fortress's four files: the art's own lists (build.py SOLIDS
    and LAMPS), all in the one frame of the four."""
    def f(objs, spec):
        ns = art_namespace('twierdza-kultu/build.py')
        ns['build_scene']()
        spec['lights'] = [light(p, rng, bright, color, lamp=lantern) for p, rng, bright, color, _, lantern in ns['LAMPS'][part]]
        return art_solids({'SOLIDS': ns['SOLIDS'][part]})
    return f


FORTRESS_MATS = dict(
    PREPARED_MATS, baz='Basalt', baz2='Basalt', baz3='Basalt', plyta='Slate', plyta2='Slate', plyta3='Slate', czarne='Wood', czarne2='Wood',
    czarne3='Wood', deski='WoodPlanks', deski2='WoodPlanks', sloj='Wood', rzezba='Wood', rzezba2='Wood', rzezba3='Wood', ciern='Wood', ciern2='Wood',
    kosc='SmoothPlastic', dach_f='RoofShingles', dach_f2='RoofShingles', dach_f3='RoofShingles', dach_w='RoofShingles', dach_w2='RoofShingles',
    dach_w3='RoofShingles', plotno='Fabric', plotno2='Fabric', plotno3='Fabric', sztandar='Fabric', sztandar2='Fabric', znak='Fabric',
    sloma='Grass', sloma2='Grass', skora='Fabric', sznur='Fabric', metal='Metal', metal2='Metal', ziemia='Ground', mech='Grass',
    mrok='SmoothPlastic', wegiel='Slate', wosk='SmoothPlastic', ogien_f='Neon', ogien_f2='Neon', ogien='Neon', ogien2='Neon', oko='Neon',
    okno_f='Neon', okno='Neon', krag='Neon')
FORTRESS_GLOW = ['forteca_' + m for m in ('ogien_f', 'ogien_f2', 'ogien', 'ogien2', 'oko', 'okno_f', 'okno', 'krag', 'znak', 'ziemia', 'wosk', 'sznur')]
# Mroczny Bor, the cult's fortress (duskwood_cultfortress, 35-40, a party ground), 2026-12-25: four files at one origin, on the
# axis of the way in at the courtyards' level; the gate at -Y. Not placed yet (Data/WorldModels): WPISY.md has the entries.
for _part in ('gate', 'yard', 'ritual', 'keep'):
    PREPARED['world_cult_fortress_%s_01' % _part] = {
        'art': 'twierdza-kultu/v01_%s.glb' % _part, 'source': 'swiat.twierdza-kultu v01', 'prefix': 'forteca',
        'drop': ['world_cult_fortress_%s_01__ref' % _part], 'mats': FORTRESS_MATS, 'shadowless': FORTRESS_GLOW,
        'collide_fn': fortress_piece(_part),
    }
PREPARED['world_cult_fortress_ritual_01']['fx'] = [{'kind': 'fire', 'p': (0, -36, 2), 'color': '#A860FF'}]
PREPARED['world_cult_fortress_keep_01']['fx'] = [{'kind': 'smoke', 'p': (103.6, 51.2, 36), 'color': '#4E4A58'}]
# (end twierdza-kultu)
# prepared: cytadela-lawy
def citadel_piece(part):
    """The Lava Citadel's four files: the art's own lists of what is solid and what gives light, as the cult's fortress."""
    def f(objs, spec):
        ns = art_namespace('cytadela-lawy/build.py')
        ns['build_scene']()
        spec['lights'] = [light(p, rng, bright, color, lamp=lantern) for p, rng, bright, color, _, lantern in ns['LAMPS'][part]]
        return art_solids({'SOLIDS': ns['SOLIDS'][part]})
    return f


CITADEL_MATS = dict(
    PREPARED_MATS, baz='Basalt', baz2='Basalt', baz3='Basalt', golem='Slate', golem2='Slate', plyta='Slate', plyta2='Slate', plyta3='Slate',
    zel='Metal', zel2='Metal', rdza='CorrodedMetal', rdza2='CorrodedMetal', stal='Metal', skora='Fabric', skora2='Fabric', skora3='Fabric', drewno='Wood',
    drewno2='Wood', sznur='Fabric', popiel='Fabric', popiel2='Fabric', znak='Fabric', kosc='SmoothPlastic', zuzel='Slate', mrok='SmoothPlastic',
    lawa='Neon', lawa2='Neon', zar='Neon', okno='Neon')
CITADEL_GLOW = ['cytadela_' + m for m in ('lawa', 'lawa2', 'zar', 'okno', 'znak', 'zuzel', 'sznur', 'mrok')]
# Pustkowia, the orcs' and golems' Lava Citadel (ashen_lavacitadel, 62-68, a party ground), 2026-12-25: four files at one origin,
# on the axis of the way in at the courtyards' level; the gate at -Y. Placed by art/zespol/swiat/cytadela-lawy/wstaw.py.
for _part in ('gate', 'yard', 'forge', 'keep'):
    PREPARED['world_lava_citadel_%s_01' % _part] = {
        'art': 'cytadela-lawy/v01_%s.glb' % _part, 'source': 'swiat.cytadela-lawy v01', 'prefix': 'cytadela',
        'drop': ['world_lava_citadel_%s_01__ref' % _part], 'mats': CITADEL_MATS, 'shadowless': CITADEL_GLOW,
        'collide_fn': citadel_piece(_part),
    }
PREPARED['world_lava_citadel_forge_01']['fx'] = [{'kind': 'smoke', 'p': (-103, -41.5, 72), 'color': '#3E3638'}]
PREPARED['world_lava_citadel_keep_01']['fx'] = [{'kind': 'smoke', 'p': (10, 193, 188), 'color': '#3E3638'}]
# (end cytadela-lawy)


# prepared: lodowa-warownia
def ice_hold_piece(part):
    """As the cult's fortress: the art's own lists (build.py SOLIDS and LAMPS), all in the one frame of the four files."""
    def f(objs, spec):
        ns = art_namespace('lodowa-warownia/build.py')
        ns['build_scene']()
        spec['lights'] = [light(p, rng, bright, color, lamp=lantern) for p, rng, bright, color, _, lantern in ns['LAMPS'][part]]
        return art_solids({'SOLIDS': ns['SOLIDS'][part]})
    return f


ICE_HOLD_MATS = dict(
    PREPARED_MATS, kam='Limestone', kam2='Limestone', kam3='Slate', cokol='Slate', plyta='Slate', plyta2='Slate', plyta3='Slate', posag='Slate', posag2='Slate', posag3='Slate',
    lod='Ice', lod2='Ice', lod3='Ice', lod4='Ice', bryla='Glass', blask='Neon', blask2='Neon', snieg='Snow', snieg2='Snow',
    lupek='RoofShingles', lupek2='RoofShingles', lupek3='RoofShingles', belki='Wood', deski='WoodPlanks', drewno='Wood', stal='Metal', stal2='Metal',
    metal='Metal', zloto='Metal', granat='Fabric', granat2='Fabric', znak='Fabric', sloma='Grass', futro='Fabric', igly='Grass', mrok='SmoothPlastic',
    ogien='Neon', plomien='Neon', zar='Neon', okno='Neon')
ICE_HOLD_GLOW = ['warownia_' + m for m in ('blask', 'blask2', 'ogien', 'plomien', 'zar', 'okno', 'znak', 'mrok', 'bryla', 'snieg2')]
# Lodowe Szczyty, the frozen knights' hold (frostpeak_icehold, 90-95, a party ground), 2026-12-25: four files at one origin, on the
# axis of the way in at the courtyards' level; the gate at -Y. Placed by art/zespol/swiat/lodowa-warownia/wstaw.py.
for _part in ('gate', 'yard', 'hall', 'keep'):
    PREPARED['world_ice_hold_%s_01' % _part] = {
        'art': 'lodowa-warownia/v01_%s.glb' % _part, 'source': 'swiat.lodowa-warownia v01', 'prefix': 'warownia',
        'drop': ['world_ice_hold_%s_01__ref' % _part], 'mats': ICE_HOLD_MATS, 'shadowless': ICE_HOLD_GLOW,
        'transparent': {'warownia_bryla': 0.6}, 'collide_fn': ice_hold_piece(_part),
    }
PREPARED['world_ice_hold_gate_01'].pop('transparent')
PREPARED['world_ice_hold_yard_01']['fx'] = [{'kind': 'fire', 'p': (-68, -121, 1)}]
PREPARED['world_ice_hold_hall_01']['fx'] = [{'kind': 'fire', 'p': (-60.8, 47, 2)}]
# (end lodowa-warownia)

for _name, _spec in PREPARED.items():
    if not ONLY or _name in ONLY:
        build_camp(_name, _spec)


# ------------------------------------------------------------------------------------------------ the seats' props
# swiat.ozdoby-siedzib v01 (2026-12-24): two sets of small props that dress the rims of the bare plazas and the Elites'
# places, each one Import 3D file whose pieces the game places one by one (as the outposts' set): `wild` for the
# Meadows, Duskwood, the coast and Ashen, `frost` for the Frost Peaks and the dragons. A piece is one art object
# "<prefix>_<piece>" with its origin at its foot (no turn, front -Y); the collision below is in that frame and coarse: what
# stops a body, nothing for ropes, horns, flames, chips and the skirts of the snow.
SEAT_MATS = {
    'kora2': 'Wood', 'martwe': 'Wood', 'martwe2': 'Wood', 'kosc2': 'SmoothPlastic', 'zweglone': 'SmoothPlastic', 'zweglone2': 'SmoothPlastic',
    'runa2': 'Neon', 'urok': 'Neon', 'szklo_z': 'Glass', 'szklo_b': 'Glass', 'szklo_n': 'Glass', 'granat': 'Fabric', 'czerwien': 'Fabric',
    'ochra': 'Fabric', 'fiolet': 'Fabric', 'bazalt3': 'Basalt', 'jajo2': 'SmoothPlastic', 'plamka': 'SmoothPlastic', 'piasek': 'Sand',
    'muszla': 'SmoothPlastic', 'muszla2': 'SmoothPlastic', 'muszla3': 'SmoothPlastic', 'glon': 'Grass', 'glon2': 'Grass',
    'koral': 'SmoothPlastic', 'jablko': 'SmoothPlastic', 'glina': 'SmoothPlastic',
    'bryla': 'Glass', 'k_jasny': 'Slate', 'kamien': 'Slate', 'kamien2': 'Slate', 'k_dark': 'Slate', 'stal': 'Metal', 'stal2': 'Metal',
    'zimny': 'Neon', 'zimny2': 'Neon', 'futro2': 'Fabric', 'futro3': 'Fabric', 'skala': 'Slate', 'skala2': 'Slate',
}
COLD = '#7FD4FF'
WITCH = '#79F26A'


def post_ring():
    """The witch's crooked poles (ozdoby-siedzib/build_wild.py krag: seven on r 4.3, open to the front)."""
    out = []
    for k in range(7):
        a = -math.pi / 2 + math.radians(38) + k * math.radians(284) / 6
        out.append(cyl((round(4.3 * math.cos(a), 2), round(4.3 * math.sin(a), 2)), 0.45, (0, 9.0 if k == 3 else 5.2)))
    return out


SEAT_SETS = {
    'world_seat_set_wild_01': {
        'art': 'ozdoby-siedzib/world_seat_set_wild_01.glb', 'source': 'swiat.ozdoby-siedzib v01', 'prefix': 'dzikie',
        'pieces': {
            'slup': {'collide': [cyl((0.1, 0), 1.5, (0, 10.5))]},
            'wilk': {'collide': [box((-2.3, 2.3), (-1.7, 1.7), (0, 2.35)), cyl((0.2, 0.1), 1.6, (2.35, 8.0))]},
            'kosci': {'collide': [box((-1.5, 2.1), (-3.4, 0.6), (0, 3.2)), box((-3.4, 3.0), (-2.0, 1.9), (0, 1.2))]},
            'palisada': {'collide': [
                box((-6.9, -1.0), (-0.8, 1.0), (0, 7.4)), box((0.5, 2.1), (-0.8, 1.0), (0, 2.6)), box((2.1, 7.4), (-0.8, 1.0), (0, 7.4)),
                rotated_box(-2.4, -3.35, 3.4, 0.6, (0, 1.05), 57.5), rotated_box(3.6, -2.25, 2.9, 0.6, (0, 1.4), 45.9)]},
            'krag': {'collide': post_ring() + [cyl((0, 0.9), 1.4, (0, 1.65))],
                     'lights': [light((0.05, 1.4, 5.8), 22, 1.6, WITCH), light((0, 0.9, 2.2), 9, 0.7, WITCH, lamp=False)]},
            'stol': {'collide': [cyl((0, 0), 2.15, (0, 2.7)), cyl((-3.7, -1.3), 0.8, (0, 1.35)), cyl((3.1, -2.2), 0.8, (0, 1.2))],
                     'lights': [light((1.1, 0.4, 3.6), 9, 0.7, WITCH, lamp=False)]},
            'drzewo': {'collide': [cyl((0.35, 0), 1.45, (0, 6.5)), cyl((-0.6, 0.0), 1.1, (6.5, 11.0))]},
            'runa1': {'collide': [box((-1.75, 1.8), (-0.95, 1.0), (0, 8.4))]},
            'runa2': {'collide': [box((-2.5, 1.2), (-0.5, 1.5), (0, 5.0)), rotated_box(1.9, -2.6, 1.4, 1.7, (0, 1.2), -28)]},
            'zarnik': {'collide': [cyl((0, 0), 2.75, (0, 0.6)), cyl((0, 0), 2.1, (0.6, 5.2))],
                       'lights': [light((0, 0, 6.6), 26, 1.8, '#FF9147', lamp=False)], 'fx': [{'kind': 'fire', 'p': (0, 0, 5.3)}]},
            'wywerna': {'collide': [
                box((-4.0, 2.6), (-1.6, 2.4), (0, 3.4)), box((-7.6, -4.0), (-0.1, 1.4), (0, 0.9)), box((2.6, 6.2), (-2.2, 0.4), (0, 2.6)),
                box((6.2, 9.6), (-2.8, -0.6), (0, 2.0))]},
            'gniazdo': {'collide': [cyl((0, 0), 3.0, (0, 1.4)), cyl((0, 0), 1.7, (1.4, 2.7))]},
            'zarzewie': {'collide': [cyl((0, 0), 4.3, (0, 0.8)), cyl((0, 0), 2.7, (0.8, 2.0)), cyl((0, 0), 1.9, (2.0, 4.2))],
                         'lights': [light((0, 0, 2.6), 22, 1.6, '#FF6A26', lamp=False)],
                         'fx': [{'kind': 'smoke', 'p': (0, 0, 3.6), 'color': '#6E655F'}]},
            'bazalt': {'collide': [
                box((-3.9, 3.9), (0.2, 3.7), (0, 5.0)), box((-1.8, 2.8), (0.5, 3.7), (5.0, 8.4)), box((-2.6, 5.6), (-1.1, 0.8), (0, 2.6)), box((-5.7, -3.9), (0.3, 2.4), (0, 2.4)),
                rotated_box(-1.5, -3.3, 3.0, 0.85, (0, 1.55), -34), rotated_box(3.6, -2.4, 3.0, 0.85, (0, 1.6), -16)]},
            'lup': {'collide': [
                rotated_box(-1.2, -0.4, 1.8, 1.2, (0, 1.9), -12), box((0.75, 3.4), (0.15, 2.6), (0, 3.7)), cyl((-2.9, 1.9), 1.2, (0, 2.65)),
                rotated_box(4.83, -1.8, 1.1, 0.95, (0, 1.95), -28), rotated_box(-1.0, 1.4, 1.8, 0.6, (0, 3.4), -12)],
                'lights': [light((-2.9, 1.9, 3.4), 14, 1.1)]},
            'muszla': {'collide': [rotated_box(-0.3, 0.3, 3.0, 1.4, (0, 5.6), -34), cyl((0.3, 0.3), 2.0, (0, 5.2))]},
            'lodz': {'collide': [box((-6.0, 6.2), (-2.0, 2.7), (0, 3.6)), box((6.2, 8.0), (-0.6, 0.8), (0, 5.8)), rotated_box(-1.2, -3.7, 1.2, 0.95, (0, 1.9), -66)]},
            'towary': {'collide': [box((-3.5, 3.4), (-1.8, 1.9), (0, 2.6)), box((-3.6, -0.7), (-0.8, 2.0), (2.6, 4.1)), box((-5.1, 0.1), (-3.5, -1.0), (0, 1.6)),
                                   box((-0.5, 1.4), (-0.4, 1.9), (2.6, 3.1)), cyl((3.5, -0.8), 0.9, (0, 2.6))],
                       'lights': [light((-2.0, 0.1, 4.9), 14, 1.1)]},
            'studnia': {'collide': [cyl((0, 0), 2.35, (0, 2.45)), box((-2.25, -1.65), (-0.3, 0.3), (2.45, 6.5)), box((1.65, 2.25), (-0.3, 0.3), (2.45, 6.5)),
                                    box((-2.8, 2.8), (-2.1, 2.1), (6.3, 8.3)), cyl((2.4, -2.3), 0.62, (0, 0.95))],
                        'lights': [light((-1.95, -1.75, 5.3), 14, 1.1)]},
            'wozek': {'collide': [box((-3.7, 3.2), (-2.7, 2.7), (0, 4.6)), box((3.2, 6.0), (-1.4, 1.4), (0, 1.5))]},
            # 13.4 clear between the posts' footings; the sign's foot 8.2 over the road
            'brama': {'collide': [box((-8.0, -6.8), (-0.6, 0.6), (0, 13)), box((6.8, 8.0), (-0.6, 0.6), (0, 13)), box((-9.1, 9.1), (-0.6, 0.6), (10.9, 13.4)),
                                  box((8.6, 10.4), (-0.5, 1.3), (0, 1.5)), cyl((-9.4, 0.3), 0.9, (0, 1.95))],
                      'lights': [light((s * 7.4, -1.8, 6.5), 18, 1.3) for s in (-1, 1)]},
        }},
    'world_seat_set_frost_01': {
        'art': 'ozdoby-siedzib/world_seat_set_frost_01.glb', 'source': 'swiat.ozdoby-siedzib v01', 'prefix': 'mrozne',
        'transparent': {'mrozne_rycerz1_bryla': 0.6, 'mrozne_rycerz2_bryla': 0.6},
        'pieces': {
            'rycerz1': {'collide': [cyl((0.1, 0), 2.45, (0, 7.6))], 'lights': [light((0.2, -2.6, 3.0), 9, 0.5, COLD, lamp=False)]},
            'rycerz2': {'collide': [cyl((0, 0), 2.4, (0, 6.2))], 'lights': [light((0, -2.6, 2.6), 9, 0.5, COLD, lamp=False)]},
            'oreze': {'collide': [box((-3.4, 4.0), (-1.4, 0.9), (0, 2.6))]},
            'misa': {'collide': [cyl((0, 0), 2.35, (0, 0.5)), cyl((0, 0), 1.5, (0.5, 2.6)), cyl((0, 0), 2.2, (2.6, 5.0))],
                     'lights': [light((0, 0, 6.2), 24, 1.7, COLD, lamp=False)]},
            'barykada': {'collide': [box((-6.6, 1.4), (-1.6, 1.8), (0, 4.2)), box((2.6, 6.5), (-1.7, 1.8), (0, 3.4)), rotated_box(2.8, -3.45, 2.5, 0.45, (0, 0.85), -14)]},
            # the spine over the head; the ribs one by one, so the cage can be walked through between them
            'zebra': {'ribs': True},
            'gniazdo': {'collide': [cyl((0, 0), 3.9, (0, 1.4)), cyl((-1.35, 0.75), 1.3, (1.4, 3.9)), cyl((1.55, 0.95), 1.2, (1.4, 3.6)), cyl((0.1, -1.15), 1.4, (1.4, 2.4)),
                                    cyl((2.6, -4.5), 1.0, (0, 0.8))],
                        'lights': [light((0.1, -1.2, 3.4), 20, 1.5, COLD, lamp=False)]},
            'kolumna': {'collide': [box((-7.7, -3.5), (-1.8, 2.4), (0, 1.0)), cyl((-5.6, 0.3), 1.6, (1.0, 4.4)), rotated_box(-1.3, -1.45, 1.75, 1.4, (0, 2.65), -11.6),
                                    rotated_box(2.75, -0.75, 1.65, 1.4, (0, 2.6), 16.2), rotated_box(5.8, 0.45, 1.5, 1.9, (0, 3.4), 24)]},
            'dlon': {'collide': [box((-1.9, 2.0), (-1.2, 1.6), (0, 4.8)), box((-1.9, 2.1), (-0.8, 1.2), (4.8, 7.4)), rotated_box(3.7, -2.4, 1.4, 0.55, (0, 1.1), 33)]},
            'glowa': {'collide': [cyl((-0.6, 0.6), 2.9, (0, 7.6)), box((-1.9, 2.4), (-3.0, 0.0), (0, 2.6))],
                      'lights': [light((0, -3.6, 4.2), 9, 0.5, COLD, lamp=False)]},
            'palenisko': {'collide': [cyl((0, 0), 4.1, (0, 0.65)), cyl((0, 0), 3.0, (0.65, 3.6)), cyl((0, 0), 3.8, (3.6, 5.9))],
                          'lights': [light((0, 0, 8.4), 40, 2.2, '#FF9147', lamp=False)], 'fx': [{'kind': 'fire', 'p': (0, 0, 6.1)}]},
            'sople': {'collide': [box((-4.0, -0.2), (-1.2, 2.1), (0, 5.2)), box((-0.2, 4.0), (-1.1, 2.1), (0, 4.6)), box((-3.9, 4.6), (-1.5, 2.2), (4.6, 7.6))]},
            'stojak': {'collide': [box((-4.4, 4.4), (-1.3, 0.8), (0, 6.2)), box((-3.7, -1.3), (-3.4, -1.6), (0, 1.0)), cyl((2.6, -2.7), 0.75, (0, 1.15))]},
            'drogowskaz': {'collide': [cyl((0, 0), 2.1, (0, 1.2)), box((-1.2, 1.2), (-0.9, 0.9), (1.2, 8.0))],
                           'lights': [light((2.5, -0.1, 4.2), 16, 1.2), light((0, -1.6, 4.6), 9, 0.5, COLD, lamp=False)]},
        }},
}
SEAT_GLOW = ('ogien', 'plomien', 'zar', 'runa', 'runa2', 'urok', 'zimny', 'zimny2', 'bryla', 'lina', 'plamka')


def rib_collision(objs):
    """The dragon's cage: one low post where each rib stands (the art's bone cut at 2.5 studs) and the spine's ends."""
    pts = [p for ob in objs if ob.name.rsplit('_', 1)[1] in ('kosc', 'kosc2') for p in slice_points([ob], '', lambda p: p.z - 2.5)]
    groups = []
    for p in pts:
        for g in groups:
            if any((p.xy - q.xy).length < 0.75 for q in g):
                g.append(p)
                break
        else:
            groups.append([p])
    out = []
    for g in groups:
        x, y = sum(p.x for p in g) / len(g), sum(p.y for p in g) / len(g)
        if all(math.hypot(x - a, y - b) > 1.0 for a, b in out):
            out.append((x, y))
    return out


def build_seat_set(name, spec):
    objs = load(dict(spec, drop=[name + '__ref']))
    prefix = spec['prefix']
    origin = {ob.name[len(prefix) + 1:]: tuple(ob.matrix_world.translation) for ob in objs}
    assert set(origin) == set(spec['pieces']), '%s: %s' % (name, set(origin) ^ set(spec['pieces']))
    mats = dict(MAT, **SEAT_MATS)
    objs = split_set(objs, prefix, lambda piece, c: piece)
    colors, by_piece, glow = {}, {}, []
    for ob in objs:
        rest = ob.name[len(prefix) + 1:]
        piece = next(p for p in origin if rest.startswith(p + '_'))
        by_piece.setdefault(piece, []).append(ob)
    pieces = {}
    for piece, data in spec['pieces'].items():
        o = Vector(origin[piece])
        pobjs = by_piece[piece]
        pts = [ob.matrix_world @ v.co - o for ob in pobjs for v in ob.data.vertices]
        collide = data.get('collide')
        if data.get('ribs'):
            collide = [cyl((round(x - o.x, 2), round(y - o.y, 2)), 0.6, (0, 5.0)) for x, y in rib_collision(pobjs)]
        pieces[piece] = {'mesh': '%s_%s_' % (prefix, piece), 'origin': origin[piece], 'yaw': 0,
                         'box': ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]),
                         'collide': collide, 'lights': data.get('lights', []), 'fx': data.get('fx')}
        print('PIECE', piece, 'meshes', len(pobjs), 'collide', len(collide))
    for ob in objs:
        key = ob.data.materials[0].name
        base = ob.name
        colors[base] = tm.colour_of(ob)
        if key in SEAT_GLOW:
            glow.append(base)
        ob.name = ob.data.name = '%s__%s' % (base, mats[key])
    count = [sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs]
    if GLB:
        tm.export(objs, name, os.path.join(GLB, name + '.glb'))
    write(name, dict(spec, shadowless=sorted(glow)), {'box': tm.bounds(objs), 'colors': colors, 'lights': [], 'tris': sum(count), 'mesh_max': max(count),
                                                      'collide': [], 'pieces': pieces})
    print('MODEL', name, 'tris', sum(count), 'meshes', len(objs), 'largest', max(count))


for _name, _spec in SEAT_SETS.items():
    if not ONLY or _name in ONLY:
        build_seat_set(_name, _spec)
