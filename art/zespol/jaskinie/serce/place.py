"""Places the models in the Heart of the Glacier -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
FINE = {'floes', 'crack', 'prints', 'treasure', 'druse', 'icicles', 'spill', 'ledge', 'scales'}  # low graphics leave them out (never a model with lights)
TEAL, VIOLET, DAY, WARM, ROSE, DEEP, PALE = '#4FD6EC', '#8F66FF', '#B8DCF2', '#FFB35C', '#E29AFF', '#3F8CE0', '#A9C6D2'
OUT = []
W, E, N, S = 90, -90, 0, 180  # rot of a model standing at that wall, facing the room (W = the wall with the smallest x)


def floor(x, z):
    i, j = round((x + half) / st), round((z + half) / st); v = F[j][i] if 0 <= i < len(F) and 0 <= j < len(F) else False
    return v if v is not False else None


def ceil(x, z):
    i, j = round((x + half) / st), round((z + half) / st); return C[j][i] if F[j][i] is not False else None


# the Crystal Hall's own colours for models that stand in other rooms too: calm grey-blue ice, so the heart is the brightest thing in it (NEAR: at the way in, before the camera)
HALL = {'navy': ['#1E2D3A', 'Ice'], 'deep': ['#2C4150', 'Ice'], 'mid': ['#4B6574', 'Ice'], 'light': ['#5A7685', 'Ice'], 'edge': ['#7F9AA6', 'Ice'], 'violet': ['#4A4470', 'Ice'], 'lilac': ['#6F6A94', 'Ice'], 'cliffr': ['#4A5A68', 'Glacier']}
NEAR = {**HALL, 'mid': ['#3A4F5D', 'Ice'], 'light': ['#435967', 'Ice'], 'edge': ['#5B7280', 'Ice'], 'violet': ['#38385A', 'Ice'], 'lilac': ['#504E72', 'Ice']}
FLOOR = {'deep': ['#364A58', 'Ice'], 'mid': ['#364A58', 'Ice'], 'glow': ['#2F6478', 'Neon']}
PAINT = [None]


def put(glb, x, z, rot=0, s=1, lights=(), y=None, hang=False, fine=False):
    fine = fine or glb.startswith('cluster') and not isinstance(s, list) and s < 1.25  # the small druses
    if y is None:
        y = ceil(x, z) if hang else floor(x, z)
        if y is None: y = 0
        if hang: y += 1.5  # the drawn rock ends a little over the plan's ceiling
    e = {'glb': f'art/zespol/jaskinie/serce/cave_heart_{glb if glb[-1].isdigit() else glb + "_01"}.glb', 'p': [round(x, 2), round(y, 2), round(z, 2)], 'rot': round((rot + 180) % 360 - 180, 2), 's': s}
    if glb in FINE or fine:
        e['lod'] = 'fine'
    if PAINT[0] and not glb.startswith(('colossus', 'heart', 'vault')):
        e['paint'] = FLOOR if glb in ('floes', 'crack') else NEAR if x < -190 else PAINT[0]
    if lights:
        e['lights'] = [{'p': list(p), 'c': c, 'range': r, 'b': b} for p, c, r, b in lights]; assert glb not in FINE, glb
    OUT.append(e)


def ring(glb, room, b, d, turn=0, s=1, lights=(), y=None, side=0, hang=False, fine=False):
    """at bearing b of a room, d studs from its centre (`side` studs along the wall), facing the centre"""
    a = math.radians(b); r = R[room]; c, n = math.cos(a), math.sin(a)
    put(glb, r['x'] + c * d - n * side, r['z'] + n * d + c * side, math.degrees(math.atan2(-c, -n)) + turn, s, lights, y, hang, fine)


# 1 the Crevasse: a narrow gorge under a slit of sky ---------------------------------------------------------------
for k, t in ((-1, N), (1, S)):
    for i, x in enumerate((-375, -337, -300)):
        put(('cliff', 'cliff_02')[(i + (k > 0)) % 2], x, k * 25, t + (i - 1) * -k * 4, [1.0, 1, .98 if i != 1 else 1.03])
put('lantern', -318, 15.5, S, 1.25, [((0, -1.6, 4), WARM, 30, 1.7)])
put('exitfall', -381, 0, W, [.95, .97, 1], [((-24, -9, 23), TEAL, 34, 1.3)], y=0)
put('slit', -337, 0, 0, 1, y=42.2)
put('mouth_02', -289, 0, E, [1.1, 1, 1.12], [((-6, -14, 26), DAY, 46, 1.7)])
put('icicles', -350, -13, 5, .8, hang=True); put('icicles', -322, 13, 175, .8, hang=True)

# 2 the Crystal Hall ------------------------------------------------------------------------------------------------
PAINT[0] = HALL
for b, d, g, l, t in ((37, 93, 'colossus', PALE, 12), (323, 93, 'colossus_02', PALE, -12), (143, 92, 'colossus_03', PALE, -4), (217, 91, 'colossus_04', PALE, 6)):
    ring(g, 2, b, d, t, 1.14, [((0, -25, 15), l, 40, 2.3 if b in (37, 323) else 1.2)])
put('heart', -135, 0, 0, 1, [((0, -2, 13), VIOLET, 60, 2.6)], y=0); put('vault', -135, 0, 0, 1, y=0)
put('mouth', -47, 0, E, [1.15, 1, 1.45]); put('mouth_02', -148.5, 91, S, [1.13, 1, 1.02]); put('mouth', -148.5, -91, N, [1.06, 1, 1.02]); put('mouth_02', -229, 0, W, [1.15, 1, 1.15])
for b, s in ((73, .95), (285, .92)):
    ring('grove', 2, b, 88, s=s)
for b, s in ((118, 1.1), (242, 1.2)):
    ring('strata', 2, b, 88, s=[.62, 1, s])
for b, g, s in ((16, 'cluster_02', 1.1), (344, 'cluster', 1.3), (162, 'cluster', 1.2), (198, 'cluster_02', 1.1)):
    ring(g, 2, b, 90, s=s)
put('beam', -102, 36, 90, 1, y=43); put('beam', -166, -47, -90, 1, y=43)
for x, z in ((-104, 34), (-170, 26)):
    put('druse', x, z, x, 1.35, hang=True)
for b in (37, 143, 217, 323):
    ring('crack', 2, b, 67, turn=-b % 9 * 4 - 10, y=.24)
put('floes', -104, 36, 20, 1.2); put('floes', -168, -30, 80, 1.1, y=0); put('floes', -98, -34, 140, 1.1); put('floes', -172, 34, 10, 1.1)

PAINT[0] = None

# 3 the Hatchery ----------------------------------------------------------------------------------------------------
put('nest', -148.5, -306.5, N, [2.15, 1.3, 2.0], [((0, -14, 9.5), ROSE, 40, 2.8)], y=4)
put('nest_02', -210, -275, W + 30, 1.45, [((0, -8, 7), ROSE, 32, 1.7)])
put('mouth', -148.5, -185, S, [1.13, 1, 1.02]); put('mouth_02', -90, -229.5, E, [1.06, 1, 1.02])
ring('grove', 3, 130, 61.5, s=.95); ring('cradle', 3, 328, 62, s=1.15, lights=[((0, -13, 9), ROSE, 36, 1.9)]); ring('shells', 3, 47, 58.5, s=.9); ring('shells', 3, 178, 57, -8, 1.3, [((1, -14, 11), VIOLET, 38, 2.2)]); ring('icicles', 3, 180, 48, hang=True)
put('druse', -184, -236, -184, 1.1, hang=True)  # none over the great clutch
ring('pipes', 3, 216, 62, s=[1.15, 1, .8], fine=True)  # pale ice behind the monsters: they are as blue as the rock
put('floes', -166, -250, 40, 1.1); put('floes', -128, -262, 130, 1.0)

# 4 the Ice Organ -----------------------------------------------------------------------------------------------------
put('organ', -148.5, 307, S, [1.08, 1.05, 1.08], [((-6, -17, 15), TEAL, 54, 2.8), ((14, -13, 6), VIOLET, 32, 1.6)])
put('mouth', -148.5, 185, N, [1.06, 1, 1.02]); put('mouth_02', -88, 229.5, E, [1.06, 1, 1.02])
for b in (138, 42, 166):
    ring('pipes', 4, b, 60, s=[1.15, 1, 1.05])
for b, g in ((120, 'cluster_02'), (24, 'cluster')):
    ring(g, 4, b, 60, s=1.1)
ring('icewall', 4, 207, 54.2, s=[1, .6, .93], y=-.3); ring('icedrake', 4, 207, 54.2, s=[1, .6, .93], y=-.3, lights=[((0, -13, 13), TEAL, 30, 1.0)]); ring('pipes', 4, 322, 62, s=[1.2, 1, .95], fine=True)
put('floes', -170, 262, 0, 1.2); put('floes', -126, 250, 100, 1.1)

# 5 the Wyrm Burrows ----------------------------------------------------------------------------------------------------
ring('burrow', 5, 353, 57, 0, [2.2, 1.62, 1.88], [((4, -11, 13), VIOLET, 40, 2.6), ((1.5, 5.6, 11), DEEP, 28, 1.1)])  # one great hole: never two of a size side by side; a faint light deep in it
ring('burrow', 5, 231, 63, 8, [1.24, 1.2, 1.08], [((4, -17, 13), TEAL, 38, 1.7)])  # the other end of the burrow, at the way in: it lies behind the player who looks at the great one
ring('shedskin_02', 5, 231, 62, 8, 1.1, y=.05)  # a younger one's skin, on the other side of its hole
ring('shedskin', 5, 353, 54, s=1.25, y=.05, lights=[((-20, -22, 14), DAY, 36, 1.2)]); ring('cluster_02', 5, 40, 61, s=1.3)
put('mouth_02', 22, -209, W, [1.06, 1, 1.02]); put('mouth', 82, -139, -153.4, [1.06, 1, 1.02])
ring('gnawed', 5, 289, 60, s=.98)

# 6 the Ice Hoard ----------------------------------------------------------------------------------------------------------
ring('hoard', 6, 50, 72, s=[1.65, 1.4, 1.75], lights=[((0, -19, 16), WARM, 40, 2.1)])  # seen from both ways in: from the Ribs left of the middle, from the Organ right of it
ring('warden', 6, 100, 60, s=1.1, lights=[((0, -8, 9), TEAL, 28, 1.5)])
ring('treasure', 6, 14, 61, -14, 1.5); ring('treasure', 6, 340, 60, 10, 1.2); ring('prow', 6, 134, 65, s=1.12, lights=[((-6, -15, 9), WARM, 34, 1.1)])
put('mouth', 27, 209, W, [1.06, 1, 1.02]); put('mouth_02', 79.3, 144.4, -5, [1.06, 1, 1.02])
ring('icewall', 6, 229, 57.5, s=[.95, 1, .98], y=-.3); ring('icehoard', 6, 229, 57.5, s=[.95, 1, .98], y=-.3, lights=[((0, -13, 14), WARM, 30, 1.2)])
ring('spill', 6, 50, 52, s=[1.7, 1.1, 1], y=.05); put('floes', 62, 192, 30, 1.2); put('floes', 100, 212, 100, 1.0)

# 7 the Dragon's Ribs ---------------------------------------------------------------------------------------------------------
X, k7 = R[7]['x'], 1.02
put('spine', X, 0, 0, [1.13, 1, k7], y=2)
# the ways in from the Burrows and the Hoard come out at x 121: no foot of a rib between them and the skull, the two pairs over them are snapped high
for dx, w, g in ((-43, .86, 'ribs'), (-27, .95, 'ribs_02'), (-8, 1.03, 'ribs_02'), (10, 1.02, 'ribs'), (23, .98, 'stumps')):
    put(g, X + dx, 0, 90, [w, 1.1, k7], y=1.6 - (abs(dx) / 66) ** 2.6 * 9, lights=[((0, -4, 38), DAY, 40, .7)] if dx == 10 else ())
put('skull', 222, 0, E, 1, [((-14, -70, 25), DAY, 40, .75), ((0, -9, 14), TEAL, 40, 1.9)], y=0)
ring('wing', 7, 283, 64, s=1.05); ring('wing', 7, 74, 66, s=1.05, lights=[((0, -12, 20), DAY, 40, .9)])
put('mouth', 85, 0, W, [1.15, 1, 1.45])
for b in (42, 318):
    ring('grove', 7, b, 72, s=1.05)
for b, g in ((140, 'cluster'), (215, 'cluster_02')):
    ring(g, 7, b, 67, s=1.15)
put('crack', X + 10, 52, S, 1, y=.24); put('crack', X + 20, -50, N, 1, y=.24); put('floes', X, 32, 10, 1.1); put('floes', X + 16, -30, 100, 1.1)

# 8 the antechamber: the gate stays free and seen ----------------------------------------------------------------------------------
put('claws', 390, 0, E, [1.03, 1.05, 1], [((-24, -25, 19), TEAL, 50, 2.6), ((24, -25, 19), VIOLET, 46, 2.6)], y=0)
put('sleeper', 330, 45.5, S, [1.05, 1, 1], [((0, -12, 13), TEAL, 40, 1.8)], y=0)
put('slashes', 330, -49, N, [1.2, 1, 1.05], (), y=0)
for k, t in ((-1, N), (1, S)):
    put('grove', 368, k * 48, t + k * 10, .9, y=0)
    put('icicles', 314, k * 22, 0, 1.2, hang=True)
put('mouth_02', 268, 0, W, [1.12, 1, 1.15]); put('icewall', 289, -44, N + 8, [.92, .95, .95], y=0); put('icearms', 289, -44, N + 8, [.92, .95, .95], [((1, -10, 16), PALE, 30, 2.2)], y=0); put('scales', 292, 42, S - 14, 1.25, y=0); put('scales', 352, -40, N - 10, 1.05, y=0); put('prints', 340, 17, -90, 1.2, y=0); put('floes', 318, -26, 20, 1.1, y=0); put('floes', 300, 26, 120, 1.0, y=0)

# frozen overhangs high on the bare walls -------------------------------------------------------------------------------
for room, d, L in ((2, 84, ((72, 34), (288, 33), (180, 36))), (4, 60, ((164, 26),)), (7, 66, ((60, 33), (300, 33)))):
    PAINT[0] = HALL if room == 2 else None
    for b, y in L:
        ring('ledge', room, b, d, y=y)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
per, mesh, fine = {}, 0, 0; tr = {}
for e in OUT:
    r = min((q for q in R.values() if q['i'] < 9), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'])['i']
    per[r] = per.get(r, 0) + len(e.get('lights', []))
    b = open(os.path.join(HERE, '../../../..', e['glb']), 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); n = len(g['meshes']); mesh += n; fine += n * (e.get('lod') == 'fine')
    t = sum(g['accessors'][p['indices']]['count'] // 3 for m in g['meshes'] for p in m['primitives']); q = tr.setdefault(e['glb'].split('_', 2)[-1], [0, 0, 0]); q[0] += 1; q[1] += t; q[2] += n
print(len(OUT), 'placements;', mesh, 'meshes,', mesh - fine, 'without fine; lights', sum(per.values()), dict(sorted(per.items())), 'tris', sum(q[1] for q in tr.values()))
if '-v' in sys.argv:
    for k, q in sorted(tr.items(), key=lambda q: -q[1][1]): print(k, q)
