"""pvp.plac_czempionow v04 for the game (owner 2026-12-16: pvp-R03 plac_v04 rated 100, "naprawdę super").

The accepted v04 (build_d.py) cut down to what stands in the city north of the Ristalle, at GAME scale:
  * the square only: round drum (its base just under the street, not 6 deep into a hill), sun mosaic, the Champions'
    Fire column, the gothic cloister, the north gatehouse, the entrance stair with its pylons. No town, no terraces,
    no arena backdrop, no forecourt (the city's paving is there);
  * eight empty gothic plinths on the ring (west 4 = the arena season's champions, east 4 = the tournament's): no
    carved name (the game writes the champion on a plaque, Leaderboard), no statue (the game puts the champion's
    class statue on it); the banners and braziers of v04 stay;
  * the two Hall of Fame boards as big gothic steles flanking the foot of the stair, facing the approach (the boards'
    writing surfaces are the game's parts, 12 x 6 studs like the old boards); the gatehouse keeps its canopies;
  * the four class statues (heroes.py, patinated bronze + gilt) as separate models, standing at the origin facing -Y.

Everything is scaled by SCALE (the whole v04 is ~73 x 88 units; the square in the city has ~48 x 58 studs).
Writes into OUT (default ./game):
  city_champions_01.glb   the square (one mesh per material `<part>__<Material>`, no marker: tools/kit/town_models.py
                          adds it), city_champion_<class>.glb (4 statues), square.json (layout for the game data).

    python3 build_game.py [--out DIR] [--scale 0.65] [--statue-tris 6000]
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
OUT_DIR = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'game')
SCALE = float(argv[argv.index('--scale') + 1]) if '--scale' in argv else 0.65
STATUE_TRIS = int(argv[argv.index('--statue-tris') + 1]) if '--statue-tris' in argv else 4500

# ------------------------------------------------------------------------------------- v04's code, trimmed
SRC = open(os.path.join(HERE, 'build_d.py')).read()
MAIN = '# ------------------------------------------------------------------------------------------------ main'
assert MAIN in SRC
SRC = SRC.split(MAIN)[0]


def cut(src, start, end):
    """Removes the text from `start` (included) to `end` (kept)."""
    i = src.index(start)
    j = src.index(end, i)
    return src[:i] + src[j:]


# the forecourt slabs and kerbs: the city's paving is there
SRC = cut(SRC, '    # forecourt slabs and kerbs\n', '    for s in (-1, 1):\n        x = s * 13.2\n')
# the gatehouse keeps its canopies, the hall boards move to the stair's foot (GAME_BOARD)
OLD_BOARD = "        arch.hall_board(x, y - 3.4, ZF, 0, w=6.6, h=9.5, stone='marmur', dark=STJ)\n"
assert OLD_BOARD in SRC
SRC = SRC.replace(OLD_BOARD, "        GATE_PANEL(x, y - 3.4)\n")
sys.argv = [os.path.join(HERE, 'build_d.py'), '--no-render']
G = {'__name__': 'plac_game', '__file__': os.path.join(HERE, 'build_d.py')}
exec(compile(SRC, 'build_d.py', 'exec'), G)

import bpy  # noqa: E402  (after build_d reset the factory settings)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

lib, common, arch, heroes = G['lib'], G['common'], G['arch'], G['heroes']
box, cyl, ball, prism, T, R = G['box'], G['cyl'], G['ball'], G['prism'], G['T'], G['R']
Z0, ZF, RP, RF, RB, RS = G['Z0'], G['ZF'], G['RP'], G['RF'], G['RB'], G['RS']
STJ, ST = G['STJ'], G['ST']
LIGHTS = G['LIGHTS']

LAYOUT = {'scale': SCALE, 'plinths': [], 'boards': [], 'lights': []}

# ------------------------------------------------------------------------------------- game detail level
# The render had ~113k triangles of square and 70k of plinths; the game takes ~40k. Same shapes with fewer facets:
# round pieces get about half their segments (they are 0.65 of the size, seen from a game camera), balusters every
# 1.1 units instead of 0.7, the plinths' bevels and small spheres go.
_lib_cyl, _lib_ball, _lib_limb = lib.cyl, lib.ball, lib.limb


def _seg(n, lo):
    return max(lo, int(round(n * 0.5)))


def cyl_lo(c, r1, r2, h, mat, seg=12, M=lib.I4, smooth=False, rot=None):
    return _lib_cyl(c, r1, r2, h, mat, seg=_seg(seg, 6) if seg > 8 else seg, M=M, smooth=smooth, rot=rot)


def ball_lo(c, r, mat, M=lib.I4, sc=(1, 1, 1), u=10, v=6, smooth=True):
    return _lib_ball(c, r, mat, M=M, sc=sc, u=min(u, 6), v=min(v, 4), smooth=smooth)


def limb_lo(a, b, r1, r2, mat, seg=8, M=lib.I4, smooth=True, twist=0.0):
    return _lib_limb(a, b, r1, r2, mat, seg=min(seg, 5), M=M, smooth=smooth, twist=twist)


for ns in (G, vars(arch), vars(lib)):
    ns['cyl'], ns['ball'], ns['limb'] = cyl_lo, ball_lo, limb_lo


def balustrade_lo(p0, p1, h=1.3, mat='marmur'):
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    n = max(2, int(L / 1.1))
    for i in range(n + 1):
        p = p0 + (p1 - p0) * (i / n)
        _lib_cyl((p.x, p.y, p.z), 0.16, 0.2, h - 0.4, mat, seg=4)
    _lib_limb(p0 + Vector((0, 0, h - 0.25)), p1 + Vector((0, 0, h - 0.25)), 0.3, 0.3, STJ, seg=4, smooth=False)
    _lib_limb(p0 + Vector((0, 0, -0.05)), p1 + Vector((0, 0, -0.05)), 0.3, 0.3, STJ, seg=4, smooth=False)


G['balustrade_line'] = balustrade_lo
_box, _ring_seg, _lancet = G['box'], G['ring_seg'], G['lancet']
STD = G['STD']


def box_lo(c, s, mat, M=lib.I4, rot=None):
    if mat == 'fuga' and not FUGA[0]:
        return None  # mortar lines only on the drum (the Slate material carries the coursing elsewhere)
    return _box(c, s, mat, M=M, rot=rot)


FUGA = [False]
G['box'] = box_lo
G['ring_seg'] = lambda r0, r1, a0, a1, z0, z1, mat, n=48: _ring_seg(r0, r1, a0, a1, z0, z1, mat, n=max(2, min(n, 36)))


def gothic_column_lo(x, y, z, h, r, mat='marmur', ring='kamien_jasny'):
    """v04's clustered column with fewer facets: four crockets instead of eight, no crocket balls."""
    M = T(x, y, z)
    _lib_cyl((0, 0, 0), r * 1.9, r * 1.9, 0.5, STD, seg=8, M=M)
    _lib_cyl((0, 0, 0.5), r * 1.7, r * 1.55, 0.35, ring, seg=8, M=M)
    sh = h - 2.6
    _lib_cyl((0, 0, 0.85), r * 1.5, r * 1.4, 0.25, mat, seg=8, M=M, smooth=True)
    _lib_cyl((0, 0, 1.1), r, r, sh, mat, seg=8, M=M, smooth=True)
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        _lib_cyl((math.cos(a) * r * 0.95, math.sin(a) * r * 0.95, 1.1), r * 0.42, r * 0.42, sh, mat, seg=5, M=M,
                 smooth=True)
    _lib_cyl((0, 0, 1.1 + sh * 0.5), r * 1.5, r * 1.5, 0.22, ring, seg=8, M=M, smooth=True)
    zc = 1.1 + sh
    _lib_cyl((0, 0, zc), r * 1.45, r * 1.45, 0.18, ring, seg=8, M=M, smooth=True)
    _lib_cyl((0, 0, zc + 0.18), r * 1.2, r * 1.75, 0.95, mat, seg=8, M=M, smooth=True)
    for k in range(4):
        a = 2 * math.pi * k / 4 + math.pi / 4
        _lib_limb((math.cos(a) * r * 1.25, math.sin(a) * r * 1.25, zc + 0.35),
                  (math.cos(a) * r * 1.95, math.sin(a) * r * 1.95, zc + 1.0), r * 0.28, r * 0.1, mat, seg=4, M=M)
    _lib_cyl((0, 0, zc + 1.13), r * 2.2, r * 2.2, 0.32, ring, seg=8, M=M)
    _lib_cyl((0, 0, zc + 1.45), r * 2.0, r * 2.0, 0.15, STD, seg=8, M=M)
    return z + zc + 1.6


def pinnacle_lo(x, y, z, w, h, mat='kamien_jasny'):
    """v04's pinnacle: shaft, two crossing gablets, a four-sided spire and its gilt knob (no crocket balls)."""
    _box((x, y, z + 0.7), (w, w, 1.4), mat)
    prism([(-w / 2, 0), (w / 2, 0), (0, w * 0.8)], w, mat, T(x, y, z + 1.4))
    prism([(-w / 2, 0), (w / 2, 0), (0, w * 0.8)], w, mat, T(x, y, z + 1.4) @ R(90, 'Z'))
    _lib_cyl((0, 0, 0), w * 0.6, 0.04, h, mat, seg=4, M=T(x, y, z + 1.4) @ R(45, 'Z'))
    _lib_ball((x, y, z + 1.4 + h), w * 0.16, 'zloto', u=5, v=3)


G['gothic_column'], G['pinnacle'] = gothic_column_lo, pinnacle_lo
G['lancet'] = lambda hw, spring, seg=6: _lancet(hw, spring, seg=min(seg, 4))
_h_box, _h_cyl, _h_sphere, _h_torus, _h_tube = heroes.box, heroes.cyl, heroes.sphere, heroes.torus, heroes.tube


def plinth_detail(low):
    """heroes.build_plinth with fewer facets (the statues keep the full kit: they are decimated on their own)."""
    if low:
        heroes.box = lambda b, c, size, M=None, bevel=0.0, seg=2: _h_box(b, c, size, M=M, bevel=0.0)
        heroes.cyl = lambda b, c, r1, r2, h, M=None, seg=16: _h_cyl(b, c, r1, r2, h, M=M, seg=max(6, seg // 2))
        heroes.sphere = lambda b, c, r, sc=(1, 1, 1), M=None, u=16, v=10: _h_sphere(b, c, r, sc=sc, M=M, u=5, v=3)
        heroes.torus = lambda b, c, axis, R_, r, seg=32, sseg=8: _h_torus(b, c, axis, R_, r, seg=12, sseg=4)
        heroes.tube = lambda b, ctrl, radii, seg=12, per=5, **kw: _h_tube(b, ctrl, radii, seg=4, per=1, **kw)
    else:
        heroes.box, heroes.cyl, heroes.sphere, heroes.torus, heroes.tube = _h_box, _h_cyl, _h_sphere, _h_torus, _h_tube


def gate_panel(x, y):
    """In place of v04's gate boards: a carved stone panel with the city's crest under the canopy (no writing)."""
    M = T(x, y, ZF)
    box((0, 0.3, 0.4), (8.2, 2.2, 0.8), STJ, M)
    box((0, 0.3, 0.4 + 4.75), (6.6, 1.4, 9.5), 'marmur', M)
    for s in (-1, 1):
        box((s * 3.0, -0.45, 0.8 + 4.35), (0.9, 0.5, 8.7), 'marmur', M)
    box((0, -0.5, 5.2), (4.2, 0.12, 6.4), 'kamien_sadza', M)
    Mf = G['frame'](Vector((x, y - 0.55, ZF)), (1, 0, 0), (0, -1, 0))
    G['shield'](Mf, 0, 6.0, 0.05, 1.7, field='sztandar', charge='zloto')
    G['quatrefoil'](Mf, 0, 2.6, 0.7, 0.05)


G['GATE_PANEL'] = gate_panel

# the Hall of Fame boards: writing surface 12 x 6 studs (the old boards' size, Logic/TownGen/Props fameHall)
BOARD_W, BOARD_H = 12.0 / SCALE, 6.0 / SCALE
BOARD_X, BOARD_Y = 21.0, -45.5


def game_board(cx, cy, hall):
    """A gothic stele with the board's slate field on both faces (the game's part goes through it), pilasters with
    crockets, a gable with the hall's shield; front (-Y) to the approach, back to the drum."""
    w, h = BOARD_W + 2.4, BOARD_H + 3.2
    M = T(cx, cy, Z0)
    box((0, 0, 0.4), (w + 1.6, 3.0, 0.8), ST, M)
    box((0, 0, 1.0), (w + 0.8, 2.4, 0.4), 'marmur', M)
    z0 = 1.2
    box((0, 0, z0 + h / 2), (w, 1.6, h), STJ, M)
    for s in (-1, 1):
        for q in (-1, 1):  # pilasters on both faces
            box((s * (w / 2 - 0.4), q * 0.9, z0 + h / 2), (0.9, 0.5, h), 'marmur', M)
        G['pinnacle'](cx + s * (w / 2 - 0.4), cy, Z0 + z0 + h, 1.1, 3.4, 'marmur')
    for q in (-1, 1):  # moulded frame round the field on both faces
        for zz in (z0 + 1.4, z0 + 1.6 + BOARD_H + 0.2):
            box((0, q * 0.85, zz), (BOARD_W + 0.8, 0.3, 0.35), 'marmur', M)
    prism([(-w / 2 - 0.4, 0), (w / 2 + 0.4, 0), (0, 3.4)], 1.9, STJ, M @ T(0, 0, z0 + h))
    prism([(-w / 2 + 0.6, 0.3), (w / 2 - 0.6, 0.3), (0, 2.7)], 2.0, 'marmur', M @ T(0, 0, z0 + h))
    Mf = G['frame'](Vector((cx, cy - 1.05, Z0)), (1, 0, 0), (0, -1, 0))
    G['shield'](Mf, 0, z0 + h + 1.3, 0.0, 1.1, field='sztandar' if hall == 'arena' else 'sztandar_kraj',
                charge='zloto')
    ball((cx, cy, Z0 + z0 + h + 3.7), 0.4, 'zloto', u=8, v=5)
    zc = z0 + 1.6 + BOARD_H / 2
    LAYOUT['boards'].append({'hall': hall, 'p': [cx, cy, Z0 + zc], 'rot': 0, 'w': BOARD_W, 'h': BOARD_H,
                             'd': 1.9})
    for q in (-1, 1):
        LIGHTS.append((cx, cy + q * 4.5, Z0 + zc + 1.0, 600))
    return w + 1.6


def podium_game():
    """v04's drum from just under the street (the city's ground) to the plaza floor."""
    rd = RB + 1.6
    zb = Z0 - 0.6
    cyl((0, 0, zb), rd, rd, ZF - zb, ST, seg=48)
    for j in range(3):  # coursing
        z = zb + 1.9 + j * 1.9
        G['ring_seg'](rd - 0.02, rd + 0.06, 0, 2 * math.pi, z, z + 0.12, 'fuga', n=48)
    for k in range(24):  # buttresses
        a = 2 * math.pi * k / 24 + math.pi / 24
        if abs(math.degrees(a) - 270) < 26:
            continue
        x, y = math.cos(a), math.sin(a)
        box((x * (rd + 0.9), y * (rd + 0.9), (zb + ZF - 0.3) / 2), (2.2, 2.0, ZF - 0.3 - zb), STJ,
            rot=(math.degrees(a), 'Z'))
    G['ring_seg'](rd - 0.3, rd + 0.9, 0, 2 * math.pi, ZF - 0.3, ZF + 0.1, STJ, n=48)
    for k in range(48):
        a = 2 * math.pi * k / 48
        box((math.cos(a) * (rd + 0.4), math.sin(a) * (rd + 0.4), ZF - 0.7), (0.8, 0.5, 0.5), STJ,
            rot=(math.degrees(a), 'Z'))


# v04's eight ring places: index order = the game's plinth order (Data/Arena.BRACKETS), west = arena season
ARENA_DEG = [195, 165, 135, 105]
TOURNEY_DEG = [75, 45, 15, -15]
PLINTH_W, PLINTH_H = 3.8, 6.0
PLINTHS = []  # (x, y, rot) for the plinth meshes


def plinths_game():
    for hall, degs in (('arena', ARENA_DEG), ('tourney', TOURNEY_DEG)):
        for i, deg in enumerate(degs):
            a = math.radians(deg)
            x, y = math.cos(a) * RS, math.sin(a) * RS
            rot = math.degrees(math.atan2(-x, y))  # the plinth's front and the figure face the centre
            top = heroes.build_plinth((x, y, ZF), rot, width=PLINTH_W, height=PLINTH_H, name='',
                                      crest='sword' if hall == 'arena' else 'sun', title='', stone_hex='#8E9095')
            PLINTHS.append((x, y, rot))
            # the plaque: over the name and title of the carved panel (heroes.build_plinth: name at pz + ph * 0.3)
            dz0, dz1 = 1.16, PLINTH_H - 1.2
            pz, ph = dz0 + (dz1 - dz0) * 0.1, (dz1 - dz0) * 0.8
            pw = PLINTH_W * 0.56
            pzc = ZF + pz + ph * 0.24
            dx, dy = -math.cos(a), -math.sin(a)  # towards the centre
            front = PLINTH_W / 2 + 0.1
            LAYOUT['plinths'].append({
                'hall': hall, 'index': i + 1, 'p': [x, y, ZF], 'rot': rot, 'top': top,
                'plaque': {'p': [x + dx * front, y + dy * front, pzc], 'w': pw, 'h': pw / 2},
            })
            dx, dy = -math.cos(a), -math.sin(a)
            bx, by = math.cos(a) * (RS + 4.2), math.sin(a) * (RS + 4.2)
            arch.banner_pole(bx, by, ZF, 13.5, color='sztandar' if hall == 'arena' else 'sztandar_kraj', bh=6.5,
                             w=2.4, face=(dx, dy, 0), seed=deg)
            LIGHTS.append((x + dx * 5.0, y + dy * 5.0, ZF + 1.0, 400))
    for deg in (124, 56):
        a = math.radians(deg)
        arch.brazier(math.cos(a) * RS, math.sin(a) * RS, ZF, h=4.4, big=0.85)


def build():
    plinth_detail(True)
    podium_game()
    G['plaza_floor']()
    G['fire_column']()
    G['cloister']()
    G['north_gate']()
    G['entrance']()
    plinths_game()
    for s, hall in ((-1, 'arena'), (1, 'tourney')):
        game_board(s * BOARD_X, BOARD_Y, hall)
    plinth_detail(False)


def join(objs, name):
    """Joins objects (same material) into one named object with its transforms applied."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def apply_scale(objs, s, about=(0, 0, 0)):
    m = Matrix.Scale(s, 4)
    for o in objs:
        o.matrix_world = m @ o.matrix_world
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in objs:
        for md in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=md.name)


def decimate(o, target):
    have = tris([o])
    if have <= target:
        return
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    md = o.modifiers.new('dec', 'DECIMATE')
    md.decimate_type = 'COLLAPSE'
    md.ratio = target / have
    md.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=md.name)
    print('DECIMATE', o.name, have, '->', tris([o]))


BUDGET = {'cokol__Limestone': 5000, 'marmur__Marble': 10000, 'kamien_jasny__Slate': 6000, 'zloto__SmoothPlastic': 3500,
          'ogien__Neon': 1738}


def tris(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', path, os.path.getsize(path), 'tris', tris(objs))


def color_of(ob):
    mat = ob.data.materials[0] if ob.data.materials else None
    return mat.diffuse_color[:3] if mat else (0.5, 0.5, 0.5)


os.makedirs(OUT_DIR, exist_ok=True)
build()
sc, raw = common.finalize('placG', OUT_DIR, None)
arch_objs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('plinth')]
plinths = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('plinth')]
pl = join(plinths, 'cokol__Limestone')
objs = arch_objs + [pl]
apply_scale(objs, SCALE)
for o in objs:
    n = tris([o])
    decimate(o, BUDGET.get(o.name, n if n <= 1500 else int(n * 0.6)))
per = {o.name: tris([o]) for o in objs}
for k in sorted(per, key=lambda n: -per[n]):
    print('  %-28s %6d' % (k, per[k]))
export(objs, os.path.join(OUT_DIR, 'city_champions_01.glb'))

s = SCALE


def sc3(p):
    return [round(v * s, 3) for v in p]


layout = {
    'scale': s,
    'z0': Z0 * s, 'zf': ZF * s, 'rd': (RB + 1.6) * s, 'rb': RB * s, 'rf': RF * s,
    'plinths': [{'hall': p['hall'], 'index': p['index'], 'p': sc3(p['p']), 'rot': round(p['rot'], 2),
                 'top': round(p['top'] * s, 3), 'w': PLINTH_W * s,
                 'plaque': {'p': sc3(p['plaque']['p']), 'w': round(p['plaque']['w'] * s, 3),
                            'h': round(p['plaque']['h'] * s, 3)}} for p in LAYOUT['plinths']],
    'boards': [{'hall': b['hall'], 'p': sc3(b['p']), 'rot': b['rot'], 'w': round(b['w'] * s, 3),
                'h': round(b['h'] * s, 3), 'd': round(b['d'] * s, 3)} for b in LAYOUT['boards']],
    'lights': [sc3(l[:3]) + [l[3]] for l in LIGHTS],
    'fire': sc3(G['FIRES'][0]) if G['FIRES'] else None,
    'colors': {o.name.split('__')[0]: '#%02X%02X%02X' % tuple(
        round((c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055) * 255) for c in color_of(o))
        for o in objs},
}

# ------------------------------------------------------------------------------------- the class statues
STATUE_H = 11.0
statues = {}
for cls in ('warrior', 'mage', 'hunter', 'cleric'):
    for o in list(bpy.data.objects):
        o.select_set(False)
    before = set(bpy.data.objects)
    made = heroes.build_statue(cls, 'bronze', (0, 0, 0), 0.0, STATUE_H, max_tris=STATUE_TRIS)
    apply_scale(made, SCALE)
    by_mat = {}
    for o in made:
        by_mat.setdefault(o.name.split('__')[-1].split('.')[0], []).append(o)
        part = o.name.split('__')[0].replace('statue_%s_' % cls, '')
        o.name = o.data.name = 'posag_%s__%s' % (part, o.name.split('__')[-1].split('.')[0])
    export(made, os.path.join(OUT_DIR, 'city_champion_%s.glb' % cls))
    top = max((o.matrix_world @ Vector(c)).z for o in made for c in o.bound_box)
    statues[cls] = {'tris': tris(made), 'height': round(top, 3),
                    'colors': {o.name.split('__')[0]: '#%02X%02X%02X' % tuple(
                        round((c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055) * 255)
                        for c in color_of(o)) for o in made}}
    for o in made:
        bpy.data.objects.remove(o)
layout['statues'] = statues
with open(os.path.join(OUT_DIR, 'square.json'), 'w') as f:
    json.dump(layout, f, indent=1)
print('SQUARE raw', raw, 'scaled tris', tris(objs))
