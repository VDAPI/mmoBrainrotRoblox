"""The landmark models of the open world's regions and passes (swiat R03/R04/R05, owner-accepted 2026-12-17; art in
art/zespol/swiat/<x>/, each with its build.py and WPISY.md): the Meadows' windmill, Duskwood's Heart of the Forest,
the Ashen volcano (variant A), Frostpeak's Wyrm Spire, the Wolf Gorge watchtower and gate, the burnt bridge by the
Spalony Bród ford and the two guardians at the foot of the Popielne Schody; R05: the outposts' set (gate, wagon,
stable, board, signpost, campfire: one Import 3D file whose pieces the game places one by one at every outpost), the
Witch's Hut on stilts (Duskwood), the Whispering Circle (the Meadows' Wolf Hills) and the Ice Watch (Frostpeak).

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
from mathutils import Vector  # noqa: E402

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


def walk_segment(a, b, half, top):
    """A box along the segment a -> b (Blender x, y), `half` wide either side, its top at `top`."""
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    yaw = math.degrees(math.atan2(dy, dx))
    return rotated_box(cx, cy, length / 2 + 0.5, half, (top - 0.5, top), yaw)


WALKWAY = [(-5.0, -64.0), (-6.5, -50.0), (-1.5, -38.0), (0.8, -30.0), (0.5, -23.5)]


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

SPECS = {
    # Szepczące Łąki: the post windmill on its knoll; the sails turn about the hub (WPISY: glTF (0, 30.1, 7.6))
    'world_windmill_01': {
        'art': 'wiatrak/v01.glb', 'source': 'swiat.wiatrak v01',
        'rename': prefixed('wiatrak'),
        'lamps': {'wiatrak_ogien': (16, 1.2)},
        'collide': [
            box((-6, 6), (-6, 6), (0, 12.4)),  # the stone octagon (r 6)
            box((-5, 5), (-5, 5), (12.4, 27.9)),  # the smock body
        ],
        'spin': {'prefix': 'wiatrak_skrzydla', 'p': (0, -7.6, 30.1)},
    },
    # Mroczny Bór: the Heart of the Forest (v02); the trunk and the landing before its door collide
    'world_heart_tree_01': {
        'art': 'serce-puszczy/v02.glb', 'source': 'swiat.serce-puszczy v02',
        'rename': None,
        'lamps': {'Latarnie_Ogien': (16, 1.5), 'Okna_Ogien': (12, 1.2)},
        'lights': [light((0, -8, 8), 30, 2.0, '#FFB35C')],  # the warm hollow behind the door, seen from afar
        'collide': [
            cyl((0, 2), 17, (-4, 72)),  # the trunk (the buttresses' cores)
            cyl((0, 2), 23, (-4, 9)),
            box((-9.3, 9.3), (-36.5, -19), (-3, 1.3)),  # the landing before the door
        ],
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
    # Wilczy Wąwóz: the watchtower and the gate over the road (v02); the gate's passage 17.6 wide, wing walls into the
    # gorge's walls so the gate is the only way through
    'world_gorge_tower_01': {
        'art': 'wieza-wawozu/v02.glb', 'source': 'swiat.wieza-wawozu v02',
        'rename': prefixed('wieza'),
        'lamps': {'wieza_ogien': (16, 1.3), 'wieza_okno': (10, 0.8)},
        'lights': [light((-22.5, -4.5, 48.0), 60, 2.5, '#FF8A3A')],  # the signal brazier
        'collide': [
            box((-24, -12), (-6, 6), (0, 44)),  # the tower
            box((-12, -8.8), (-3.4, 3.4), (0, 17.4)),  # the left gate post against the tower
            box((8.8, 13.8), (-4.4, 4.4), (0, 17.4)),  # the right post and pillar
            box((-12, 13.8), (-5, 4.4), (16, 31)),  # the gatehouse storey over the passage (lintel 16)
            box((-8.8, -8.2), (3.6, 12.5), (0, 14)),  # the open gate leaves along the passage walls
            box((8.2, 8.8), (3.6, 12.5), (0, 14)),
            box((16, 24), (-19, -10), (0, 14)),  # the guards' booth
            box((-34, -24), (-3, 3), (0, 30)),  # wing walls into the gorge's sides
            box((13.8, 34), (-3, 3), (0, 30)),
        ],
    },
    # Spalony Bród: the burnt bridge beside the ford (v01); the road runs along the ford's stones (x 24 .. 28)
    'world_burnt_ford_01': {
        'art': 'spalony-brod/v01.glb', 'source': 'swiat.spalony-brod v01',
        'rename': prefixed('brod'),
        # the guard post, its barrier and roof (x < -7.6, y < -42) stay out: there the canyon's wall stands
        'cut': [((-40, -7.6), (-80, -42), (-10, 40))],
        'lamps': {'brod_ogien': (18, 1.3)},
        'lights': [light((sx * 3.0, sy * 12.0, 9.0), 8, 0.8, '#FF6020', lamp=False) for sx in (-1, 1)
                   for sy in (-1, 1)],
        'collide': [
            box((-11.2, 10.4), (-15.3, -8.7), (-4, 10.8)),  # the two piers (y +-12, 6 thick)
            box((-11.2, 10.4), (8.7, 15.3), (-4, 10.8)),
            box((-7, 7), (-42, -34), (-4, 12.45)),  # the abutments
            box((-7, 7), (34, 42), (-4, 12.45)),
            ramp((-7, 7), (-50, -42), (7.5, 12.45), -4),  # their ramps down to the old road (z 7.5)
            ramp((-7, 7), (50, 42), (7.5, 12.45), -4),
            box((-6, 6), (-34, -11), (10.8, 12.45)),  # the Duskwood span's deck, walkable to its broken end
            box((-6, 6), (-11.6, -11), (12.45, 16)),  # and the rail at that end
        ],
    },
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
        'art': 'chata-wiedzmy/v01.glb', 'source': 'swiat.chata-wiedzmy v01',
        'rename': prefixed('chata'),
        'lamps': {'chata_ogien': (14, 1.1)},
        'lights': [
            light((0.2, -2.0, 9.5), 12, 1.0, '#FFA352'),  # the door ajar
            light((0.5, -2.6, 18.6), 10, 0.8, '#FFA352'),  # the round window
            light((-5.6, -15.5, 2.0), 20, 1.4, '#FF8030', lamp=False),  # the fire under the cauldron
            light((-5.6, -15.5, 6.0), 14, 0.8, '#73FF59', lamp=False),  # the brew's green glow
        ],
        'fx': [
            {'kind': 'smoke', 'p': (8.6, 6.8, 27.6), 'color': '#B4CCA8'},  # the chimney (WPISY: greenish, wind +X)
            {'kind': 'fire', 'p': (-5.6, -15.5, 1.6)},  # under the cauldron
        ],
        'shadowless': ['chata_trzcina', 'chata_palka', 'chata_ziola', 'chata_ziola2', 'chata_lawenda'],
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
            rotated_box(6.6, -15.5, 2.25, 2.25, (0.6, 7.8), -17.2),  # the cage (bars, floor, roof)
        ] + [walk_segment(a, b, 2.0, 1.35) for a, b in zip(WALKWAY, WALKWAY[1:])],
    },
    # Szepczące Łąki, Wilcze Wzgórza: the Whispering Circle (v01) on the ridge's top. The ridge is its hill: the model
    # sinks so its plateau (8 .. 8.9) lies on the ridge and what lies past r 34 (its own slope, the path's foot and
    # lantern) stays out; the stones collide box by box, the gate (trilith) keeps its 5-stud passage.
    'world_whisper_circle_01': {
        'art': 'krag-kamieni/v01.glb', 'source': 'swiat.krag-kamieni v01',
        'rename': prefixed('krag'),
        'cut_r': 34.0,
        'mats': {'k_dark': 'Slate', 'k_light': 'Slate', 'k_mid': 'Slate'},
        'transparent': {'krag_runa': 0.2},
        'shadowless': ['krag_zdzblo', 'krag_zdzblo2', 'krag_kwiat_b', 'krag_kwiat_f', 'krag_kwiat_r', 'krag_kwiat_z',
                       'krag_wstazka_c', 'krag_wstazka_n', 'krag_wstazka_z', 'krag_runa'],
        'lamps': {'krag_ogien': (12, 0.9)},
        'lights': [
            light((0, 19.7, 19.6), 14, 0.6, '#99CCFF', lamp=True),  # before the Whispering Stone
            light((0, -26.1, 21.4), 12, 0.5, '#99CCFF', lamp=True),  # under the gate's lintel
        ],
        'island_boxes': {'keys': ['krag_k_dark', 'krag_k_light', 'krag_k_mid'], 'min': 1.6, 'zmin': 7.0},
        'collide': [
            cyl((0.4, 1.2), 0.7, (8.0, 13.0)),  # the hawthorn's trunk
        ],
    },
    # Lodowe Szczyty: the Ice Watch (v01), the order's ruined fortress on the knoll; the gate (17 x 14.5 under the
    # portcullis) faces -Y, the patrol road's square runs round it, the courtyard (y 13 .. 27) is the defenders' camp.
    'world_ice_watch_01': {
        'art': 'lodowa-straznica/v01.glb', 'source': 'swiat.lodowa-straznica v01',
        'rename': prefixed('straz'),
        'mats': {'k_dark': 'Slate', 'k_light': 'Slate', 'k_mid': 'Slate', 'k_v': 'Slate', 'fuga': 'SmoothPlastic',
                 'szczelina': 'SmoothPlastic', 'skala': 'Rock', 'skala2': 'Rock', 'lod': 'Glass', 'lod2': 'Glass',
                 'dach': 'Slate', 'listwy': 'Slate'},
        'transparent': {'straz_lod': 0.2, 'straz_lod2': 0.2},
        # the lantern post at the road's bend (x -11, y -30) would stand on the patrol road's crossing
        'cut': [((-14.5, -8.0), (-32.5, -27.5), (-5, 12))],
        'lamps': {'straz_ogien': (20, 1.4), 'straz_okno': (14, 1.0)},
        'lights': [
            light((-1.5, 18.5, 2.5), 24, 1.6, '#FF9447', lamp=False),  # the defenders' fire in the courtyard
            light((-31.5, 2.0, 9.0), 14, 0.8, '#78DCFF', lamp=False),  # the crystals in the breach
            light((36.5, 6.0, 8.0), 14, 0.8, '#78DCFF', lamp=False),  # and in the fallen tower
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
            box((46, 58), (22, 42), (0, 34)),  # the crag and the frozen fall
            box((48, 64), (38, 54), (0, 50)),
            box((67, 81), (23, 45), (0, 44)),
            box((67, 77), (9, 19), (0, 22)),
            box((46.5, 53.5), (12, 20), (0, 16)),
            box((55, 73), (45, 59), (0, 58)),
            box((75, 85), (15, 29), (0, 30)),
            box((-13.8, -11.2), (-10.8, -8.2), (-1, 4)),  # the braziers' posts
            box((11.2, 13.8), (-10.8, -8.2), (-1, 4)),
            box((-27.4, -20.6), (-2.6, -1.4), (0, 8.6)),  # the weapon rack
            box((17.2, 26.2), (-5.8, -1.6), (0, 5.4)),  # the frozen crates and barrels
            box((15.2, 18.2), (-11.8, -6.2), (0, 2.4)),
            box((17.2, 25.8), (-18.6, -15.4), (0, 3.4)),  # the sledge
            cyl((-1.5, 18.5), 2.2, (0, 2.5)),  # the courtyard's fire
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
    if k == 'box':
        return '{ kind = "box", x = %s, y = %s, z = %s%s }' % (vec(c['x']), vec(c['y']), vec(c['z']),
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
    lines.append('\tcolors = {')
    for k in sorted(info['colors']):
        lines.append('\t\t["%s"] = "%s",' % (k, info['colors'][k]))
    lines.append('\t},')
    lines.append('\ttransparent = %s,' % braces(['["%s"] = %s' % (k, tm.num(v)) for k, v in
                                                sorted(spec.get('transparent', {}).items())]))
    lines.append('\tshadowless = %s,' % braces(['"%s"' % s for s in spec.get('shadowless', [])]))
    lines += geo_lines(info['collide'], info['lights'], spec.get('fx'), '\t')
    spin = spec.get('spin')
    lines.append('\tspin = %s,' % ('{ prefix = "%s", p = %s }' % (spin['prefix'], vec(spin['p'])) if spin else 'nil'))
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
    if GLB:
        tm.export(objs, name, os.path.join(GLB, name + '.glb'))
    write(name, spec, {'box': (lo, hi), 'colors': colors, 'lights': lights, 'tris': tris, 'collide': collide})
    print('MODEL', name, 'tris', tris, 'meshes', len(objs), 'lights', len(lights), 'collide', len(collide), 'box',
          [round(v, 1) for v in lo], [round(v, 1) for v in hi])


# ------------------------------------------------------------------------------------------------ the outposts' set
# swiat.posterunek v01: seven objects (WPISY), each with several materials. The pieces' frames are the art's LAYOUT
# (build.py: the point and the turn each piece was built at); the loose props go to the piece they stand by.
OUTPOST = {
    'art': 'posterunek/v01.glb', 'source': 'swiat.posterunek v01',
    'rename': None,
    'shadowless': [],
    'collide': [],
}

PIECES = {
    # the gate over the road (origin = the road's middle under it, the front -Y towards the approach); passage 18.4
    # between the posts' plinths, nothing under 14.2 over it; the palisade's wings bend towards the approach
    'brama': {'origin': (0.0, 0.0, 0.0), 'yaw': 0.0, 'collide': [
        box((9.2, 11.8), (-1.4, 1.4), (0, 21)),  # the posts
        box((-11.8, -9.2), (-1.4, 1.4), (0, 21)),
        box((-11.8, 11.8), (-1.4, 1.4), (14.2, 18)),  # the lintel and its board
        box((11.2, 28.5), (-0.4, 2.2), (0, 13)),  # the palisade
        box((-28.5, -11.2), (-0.4, 2.2), (0, 13)),
        rotated_box(32.0, -3.0, 5.4, 0.9, (0, 12.5), -42),
        rotated_box(-32.0, -3.0, 5.4, 0.9, (0, 12.5), 42),
        box((-20.6, -12.6), (-0.4, 7.6), (0, 28)),  # the watch box on its legs
        box((8.3, 9.1), (1.2, 10), (0, 14)),  # the open leaves behind the gate
        box((-9.1, -8.3), (1.2, 10), (0, 14)),
        box((10.9, 16.9), (-4.6, -2.1), (0, 3.2)),  # crates and a barrel against the palisade
        box((19.3, 26.8), (-2.9, -0.4), (0, 2.8)),  # the woodpile
        cyl((18.0, -5.0), 0.6, (0, 1.3)),  # the chopping block
    ]},
    # the covered wagon, two horses and the hitching rail (front -Y: the horses)
    'woz': {'origin': (-19.0, -26.0, 0.0), 'yaw': 35.0, 'collide': [
        box((-3.0, 3.0), (-6.0, 6.0), (0, 9.7)),
        box((-4.1, 4.1), (-17.6, -16.8), (0, 4.2)),
    ]},
    # the stable, open at its front (-Y): two stalls under a loft; barrels by its side
    'stajnia': {'origin': (-29.0, -9.0, 0.0), 'yaw': 45.0, 'collide': [
        box((-7.5, 7.5), (4.0, 5.0), (0, 8.2)),  # the back wall
        box((-7.5, -6.6), (-4.8, 5.0), (0, 8.2)),  # the sides
        box((6.6, 7.5), (-4.8, 5.0), (0, 8.2)),
        box((-8.8, 8.8), (-7.2, 6.2), (8.2, 13.3)),  # loft and roof
        cyl((-2.33, -4.5), 0.45, (0, 8.2)),  # the front posts
        cyl((2.33, -4.5), 0.45, (0, 8.2)),
        box((-12.3, -9.3), (-5.2, -1.1), (0, 3.2)),  # the barrels
    ]},
    'tablica': {'origin': (12.2, -9.0, 0.0), 'yaw': -35.0, 'collide': [
        box((-3.8, 3.8), (-0.5, 0.5), (0, 9.6)),
    ]},
    'drogowskaz': {'origin': (11.5, -41.0, 0.0), 'yaw': 10.0, 'collide': [
        cyl((0.0, 0.0), 0.9, (0, 10.2)),
    ]},
    # the campfire (logs to sit on round it) and the lantern post at the road's edge
    'ognisko': {'origin': (17.0, -20.0, 0.0), 'yaw': 0.0, 'collide': [
        cyl((0.0, 0.0), 2.0, (0, 2.5)),
        cyl((-8.1, -4.0), 0.5, (0, 9.0)),
    ], 'lights': [light((0.0, 0.0, 1.8), 30, 1.6, '#FF9950', lamp=False)],
        'fx': [{'kind': 'fire', 'p': (0.0, 0.0, 0.8)}]},
}


def prop_owner(c):
    """The piece a loose prop (posterunek_rekwizyty) belongs to, by where it stands in the layout."""
    if c.x < -25:
        return 'stajnia'  # the barrels by the stable
    if (c.x - 9.6) ** 2 + (c.y + 24) ** 2 < 16:
        return 'ognisko'  # the lantern post at the road's edge
    return 'brama'  # crates, sacks, the woodpile and the chopping block by the gate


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
    return split_set(objs, 'posterunek', lambda piece, c: prop_owner(c) if piece == 'rekwizyty' else piece)


def build_outpost(name):
    spec = OUTPOST
    objs = split_outpost(load(spec))
    mats = dict(MAT)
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
    write(name, spec, {'box': (lo, hi), 'colors': colors, 'lights': [], 'tris': tris, 'collide': [],
                       'pieces': out})
    print('MODEL', name, 'tris', tris, 'meshes', len(objs), 'lights', nlights, 'box', [round(v, 1) for v in lo],
          [round(v, 1) for v in hi])


# ------------------------------------------------------------------------------------------------ the field watchtower
# swiat.wieza-polna v01 (R06, owner-accepted 2026-12-17): the city watch's outpost where the grain fields meet the
# Meadows, one Import 3D file the game places at the three field watch sites (Data/FieldWatch). The art: origin = the
# road's middle in the gate on the ground, the road along Y, the fields (the city's side) at -Y, the Meadows at +Y; each
# piece its own object with its pivot on the ground (WPISY). The pieces' frames are those pivots (no turn); the loose
# props (polna_rekwizyty) go to the piece they stand by. Walkable: the tower's outside stair (one ramp per flight, the
# corner landings) up to the lookout's deck (26); no collision on the banner, the pennant, the lanterns' chains, the
# sheaves' ears or the rune ring.
FIELD_TOWER = {
    'art': 'wieza-polna/v01.glb', 'source': 'swiat.wieza-polna v01',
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
        box((-4.7, 7.7), (-4.7, 7.7), (24, 26)),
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


if GLB:
    os.makedirs(GLB, exist_ok=True)
for _name, _spec in SPECS.items():
    if not ONLY or _name in ONLY:
        build(_name, _spec)
if not ONLY or 'world_outpost_set_01' in ONLY:
    build_outpost('world_outpost_set_01')
if not ONLY or 'world_field_tower_01' in ONLY:
    build_field_tower('world_field_tower_01')
