"""Render the v03 champion statues (heroes.py) alone on their gothic plinths at style C dusk.

python3 render_heroes.py [--cls warrior,mage,hunter,cleric|group] [--mat bronze|marble] [--samples 48]
                         [--res 1280x720] [--out DIR]
Writes <out>/posag_<class>.png and (with group) posagi_razem.png.
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import lib, common, heroes
from lib import box, T
from mathutils import Vector

argv = sys.argv[1:]


def arg(k, d):
    return argv[argv.index(k) + 1] if k in argv else d


CLS = arg('--cls', 'warrior,mage,hunter,cleric,group').split(',')
MAT = arg('--mat', 'bronze')
SAMPLES = int(arg('--samples', '48'))
RES = tuple(int(x) for x in arg('--res', '1280x720').split('x'))
OUT = arg('--out', '/mnt/project-files/zespol/pvp/R03/plac')
NAMES = {'warrior': ('AELRIC', 'sword'), 'mage': ('ISOLDE', 'sun'), 'hunter': ('BRAN', 'sword'),
         'cleric': ('TEODORA', 'sun')}
H_ST = 11.0
ROT = {'warrior': 0, 'mage': 0, 'hunter': -15, 'cleric': 0}
# v04 camera azimuth per class (3/4 front where the pose reads best: shield emblem, drawn bow, raised relic)
AZ = {'warrior': 225.0, 'mage': 258.0, 'hunter': -62.0, 'cleric': -55.0}


def scene_base(sc):
    # paved forecourt in the kit's stone, slabs with joints
    for i in range(-6, 7):
        for j in range(-6, 7):
            box((i * 4.0, j * 4.0, -0.25), (3.9, 3.9, 0.5), 'plyty' if (i + j) % 3 else 'plyty_jasne')
    box((0, 0, -0.55), (60, 60, 0.4), 'fuga')


def lights(sc, cx, cy, top, az=225.0):
    """v04 (critic: "backlit frog view, dark figure on dark sky"): two braziers in front of the plinth, a warm
    uplight from the front at the camera side (like a floodlight in the paving), a soft warm fill and a cool rim."""
    a = math.radians(az)
    fx, fy = math.cos(a), math.sin(a)
    px, py = -fy, fx
    for s in (-1, 1):
        common.point(sc, 'br%d' % s, (cx + fx * 4.5 + px * s * 5.5, cy + fy * 4.5 + py * s * 5.5, 3.8), 1600,
                     (1.0, 0.58, 0.28), soft=0.6)
    common.spot(sc, 'up', (cx + fx * 7.0, cy + fy * 7.0, top - 1.5), (cx, cy, top + 6.5), 11000, angle=34,
                color=(1.0, 0.8, 0.6))
    common.spot(sc, 'fill', (cx + fx * 16 + px * 8, cy + fy * 16 + py * 8, top + 7), (cx, cy, top + 5.5), 5000,
                angle=30, color=(1.0, 0.85, 0.7))
    common.spot(sc, 'rim', (cx - fx * 10 - px * 4, cy - fy * 10 - py * 4, top + 14), (cx, cy, top + 6), 12000,
                angle=28, color=(0.55, 0.68, 1.0))


def place(cls, x, y, mat):
    name, crest = NAMES[cls]
    top = heroes.build_plinth((x, y, 0), 0, width=3.6, height=6.0, name=name, crest=crest,
                              title='CZEMPION SEZONU' if cls in ('warrior', 'hunter') else 'CZEMPION TURNIEJU')
    objs = heroes.build_statue(cls, mat, (x, y, top), ROT[cls], H_ST)
    return top, objs


def render_one(cls):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib.bm.clear()
    heroes._MATS.clear()
    sc = bpy.context.scene
    scene_base(sc)
    top, objs = place(cls, 0, 0, MAT)
    lights(sc, 0, 0, top, AZ[cls])
    common.finalize('base', '/tmp')
    cam = common.setup(sc, SAMPLES, RES, sun_energy=1.1, sun_az=-130, sun_el=10, exposure=0.15)
    common.backdrop(sc, center=(0, 0), ground_z=-0.5, skip=lambda x, y: abs(x) < 26 and abs(y) < 26)
    # eye level with the statue's chest from a raised viewpoint (a terrace / the cloister), 3/4 front
    a = math.radians(AZ[cls])
    shots = {1: ((math.cos(a) * 24.0, math.sin(a) * 24.0, top + 3.6), (0, 0, top + 5.4), 25)}
    common.shoot(sc, cam, shots, [1], os.path.join(OUT, 'posag_%s%s' % (cls, '' if MAT == 'bronze' else '_' + MAT)) + '%.0s.png')


def render_group():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib.bm.clear()
    heroes._MATS.clear()
    sc = bpy.context.scene
    scene_base(sc)
    xs = {'warrior': -9.0, 'mage': -3.0, 'hunter': 3.0, 'cleric': 9.0}
    mats = {'warrior': 'bronze', 'mage': 'bronze', 'hunter': 'bronze', 'cleric': 'bronze'}  # v04: one material
    top = 0
    for c, x in xs.items():
        top, _ = place(c, x, 0, mats[c] if MAT == 'mixed' else MAT)
    for s in (-1, 1):
        common.point(sc, 'g%d' % s, (s * 6, -8, 4), 2200, (1.0, 0.58, 0.28), soft=0.6)
    for x in xs.values():
        common.spot(sc, 'up%d' % x, (x, -7.0, top - 1.5), (x, 0, top + 6.5), 9000, angle=26, color=(1.0, 0.72, 0.45))
    common.spot(sc, 'key', (-14, -26, top + 8), (0, 0, top + 5), 12000, angle=40, color=(1.0, 0.78, 0.55))
    common.spot(sc, 'rim', (8, 18, top + 14), (0, 0, top + 5), 20000, angle=45, color=(0.55, 0.68, 1.0))
    common.finalize('base', '/tmp')
    cam = common.setup(sc, SAMPLES, RES, sun_energy=1.1, sun_az=-130, sun_el=10, exposure=0.15)
    common.backdrop(sc, center=(0, 0), ground_z=-0.5, skip=lambda x, y: abs(x) < 26 and abs(y) < 26)
    shots = {1: ((-4, -36, top + 2.5), (0.3, 0, top + 4.6), 30)}
    common.shoot(sc, cam, shots, [1], os.path.join(OUT, 'posagi_razem%s' % ('' if MAT == 'bronze' else '_' + MAT)) + '%.0s.png')


os.makedirs(OUT, exist_ok=True)
for c in CLS:
    if c == 'group':
        render_group()
    else:
        render_one(c)
