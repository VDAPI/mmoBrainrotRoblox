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


def scene_base(sc):
    # paved forecourt in the kit's stone, slabs with joints
    for i in range(-6, 7):
        for j in range(-6, 7):
            box((i * 4.0, j * 4.0, -0.25), (3.9, 3.9, 0.5), 'plyty' if (i + j) % 3 else 'plyty_jasne')
    box((0, 0, -0.55), (60, 60, 0.4), 'fuga')


def lights(sc, cx, cy, top):
    # two braziers in front of the plinth (warm key from below, like the barracks), cool rim from behind
    for s in (-1, 1):
        x, y = cx + s * 7.5, cy - 3.0
        common.point(sc, 'br%d' % s, (x, y, 3.6), 1400, (1.0, 0.58, 0.28), soft=0.6)
    common.spot(sc, 'key', (cx - 9, cy - 16, top + 6), (cx, cy, top + 5.5), 6000, angle=30, color=(1.0, 0.78, 0.55))
    common.spot(sc, 'rim', (cx + 6, cy + 12, top + 12), (cx, cy, top + 5.5), 14000, angle=28, color=(0.55, 0.68, 1.0))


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
    lights(sc, 0, 0, top)
    common.finalize('base', '/tmp')
    cam = common.setup(sc, SAMPLES, RES, sun_energy=1.1, sun_az=-130, sun_el=10, exposure=0.15)
    common.backdrop(sc, center=(0, 0), ground_z=-0.5, skip=lambda x, y: abs(x) < 26 and abs(y) < 26)
    lookz = top + H_ST * 0.55
    shots = {1: ((-10.0, -17.5, 3.0), (0.3, 0, top + 5.0), 22)}
    if cls == 'warrior':
        shots = {1: ((-11.0, -19.5, 3.0), (0.3, 0, top + 5.6), 22)}
    if cls == 'hunter':
        shots = {1: ((11.5, -16.5, 3.0), (0.9, 0, top + 4.6), 22)}
    common.shoot(sc, cam, shots, [1], os.path.join(OUT, 'posag_%s%s' % (cls, '' if MAT == 'bronze' else '_' + MAT)) + '%.0s.png')


def render_group():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib.bm.clear()
    heroes._MATS.clear()
    sc = bpy.context.scene
    scene_base(sc)
    xs = {'warrior': -9.0, 'mage': -3.0, 'hunter': 3.0, 'cleric': 9.0}
    mats = {'warrior': 'bronze', 'mage': 'marble', 'hunter': 'bronze', 'cleric': 'marble'}
    top = 0
    for c, x in xs.items():
        top, _ = place(c, x, 0, mats[c] if MAT == 'mixed' else MAT)
    for s in (-1, 1):
        common.point(sc, 'g%d' % s, (s * 6, -8, 4), 2200, (1.0, 0.58, 0.28), soft=0.6)
    common.spot(sc, 'key', (-14, -26, top + 8), (0, 0, top + 5), 16000, angle=40, color=(1.0, 0.78, 0.55))
    common.spot(sc, 'rim', (8, 18, top + 14), (0, 0, top + 5), 20000, angle=45, color=(0.55, 0.68, 1.0))
    common.finalize('base', '/tmp')
    cam = common.setup(sc, SAMPLES, RES, sun_energy=1.1, sun_az=-130, sun_el=10, exposure=0.15)
    common.backdrop(sc, center=(0, 0), ground_z=-0.5, skip=lambda x, y: abs(x) < 26 and abs(y) < 26)
    shots = {1: ((-5, -34, 3.0), (0.3, 0, top + 4.0), 24)}
    common.shoot(sc, cam, shots, [1], os.path.join(OUT, 'posagi_razem%s' % ('' if MAT == 'bronze' else '_' + MAT)) + '%.0s.png')


os.makedirs(OUT, exist_ok=True)
for c in CLS:
    if c == 'group':
        render_group()
    else:
        render_one(c)
