"""Places the models in the Heart of the Glacier -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
FINE = {'floes', 'crack', 'prints', 'treasure', 'druse', 'icicles', 'spill', 'ledge'}  # low graphics leave them out (never a model with lights)
TEAL, VIOLET, DAY, WARM = '#4FD6EC', '#8F66FF', '#B8DCF2', '#FFB35C'
OUT = []
W, E, N, S = 90, -90, 0, 180  # rot of a model standing at that wall, facing the room (W = the wall with the smallest x)


def floor(x, z):
    i, j = round((x + half) / st), round((z + half) / st); v = F[j][i] if 0 <= i < len(F) and 0 <= j < len(F) else False
    return v if v is not False else None


def ceil(x, z):
    i, j = round((x + half) / st), round((z + half) / st); return C[j][i] if F[j][i] is not False else None


def put(glb, x, z, rot=0, s=1, lights=(), y=None, hang=False, fine=False):
    fine = fine or glb.startswith('cluster') and s < 1.15  # the small druses
    if y is None:
        y = ceil(x, z) if hang else floor(x, z)
        if y is None: y = 0
    e = {'glb': f'art/zespol/jaskinie/serce/cave_heart_{glb if glb[-1].isdigit() else glb + "_01"}.glb', 'p': [round(x, 2), round(y, 2), round(z, 2)], 'rot': round((rot + 180) % 360 - 180, 2), 's': s}
    if glb in FINE or fine:
        e['lod'] = 'fine'
    if lights:
        e['lights'] = [{'p': list(p), 'c': c, 'range': r, 'b': b} for p, c, r, b in lights]; assert glb not in FINE, glb
    OUT.append(e)


def ring(glb, room, b, d, turn=0, s=1, lights=(), y=None, side=0, hang=False):
    """at bearing b of a room, d studs from its centre (`side` studs along the wall), facing the centre"""
    a = math.radians(b); r = R[room]; c, n = math.cos(a), math.sin(a)
    put(glb, r['x'] + c * d - n * side, r['z'] + n * d + c * side, math.degrees(math.atan2(-c, -n)) + turn, s, lights, y, hang)


# 1 the Crevasse: a narrow gorge under a slit of sky ---------------------------------------------------------------
for k, t in ((-1, N), (1, S)):
    for i, x in enumerate((-375, -337, -300)):
        put(('cliff', 'cliff_02')[(i + (k > 0)) % 2], x, k * 25, t + (i - 1) * -k * 4, [1.0, 1, .98 if i != 1 else 1.03])
put('lantern', -318, 15.5, S, 1.25, [((0, -1.6, 4), WARM, 30, 1.7)])
put('mouth', -289, 0, E, [1.12, 1, 1.12], [((-6, -14, 26), DAY, 46, 1.7)])
put('icicles', -350, -13, 5, .8, hang=True); put('icicles', -322, 13, 175, .8, hang=True)

# 2 the Crystal Hall ------------------------------------------------------------------------------------------------
for b, d, g, l, t, s in ((37, 87, 'colossus', TEAL, 14, 1), (323, 87, 'colossus_02', TEAL, -14, 1), (143, 88, 'colossus_03', TEAL, 0, .97), (217, 87, 'colossus', VIOLET, 0, .97)):
    ring(g, 2, b, d, t, s, [((0, -23, 14), l, 54, 2.2)])
put('heart', -135, 0, 0, 1, [((0, 0, 24), VIOLET, 60, 2.6)], y=0)
put('mouth', -47, 0, E, [1.15, 1, 1.15]); put('mouth', -148.5, 91, S, [1.13, 1, 1.02]); put('mouth', -148.5, -91, N, [1.06, 1, 1.02]); put('mouth', -229, 0, W, [1.15, 1, 1.15])
for b, s in ((73, .95), (285, .92)):
    ring('grove', 2, b, 88, s=s)
for b, g, s in ((16, 'cluster_02', 1.1), (344, 'cluster', 1.3), (162, 'cluster', 1.2), (198, 'cluster_02', 1.1), (116, 'cluster_02', 1.35), (243, 'cluster', 1.4), (128, 'cluster', 1.0), (233, 'cluster_02', 1.0)):
    ring(g, 2, b, 90, s=s)
for x, z, y, t, s in ((-66, 0, 47, 90, 1.15), (-204, 6, 47, 88, 1.15)):
    put('beam', x, z, t, s, y=y)
for x, z in ((-104, 34), (-170, 26), (-160, -38)):
    put('druse', x, z, x, 1.35, hang=True)
for b in (37, 143, 217, 323):
    ring('crack', 2, b, 67, turn=-b % 9 * 4 - 10, y=0)
put('floes', -104, 36, 20, 1.2); put('floes', -168, -30, 80, 1.1, y=0); put('floes', -98, -34, 140, 1.1); put('floes', -172, 34, 10, 1.1)

# 3 the Hatchery ----------------------------------------------------------------------------------------------------
put('nest', -147.5, -312, N, 1.4, [((0, -13, 9), VIOLET, 52, 2.8)], y=5.5)
put('nest_02', -210, -275, W + 30, 1.45, [((0, -8, 7), VIOLET, 32, 1.7)]); put('nest_02', -92, -288, E - 40, 1.45, [((0, -8, 7), TEAL, 32, 1.7)])
put('mouth', -148.5, -185, S, [1.13, 1, 1.02]); put('mouth', -90, -229.5, E, [1.06, 1, 1.02])
for b, s in ((180, 1), (128, 1), (47, .9)):
    ring('grove', 3, b, 62, s=s)
for b, g, s in ((224, 'cluster_02', 1.0), (338, 'cluster_02', 1.0)):
    ring(g, 3, b, 61, s=s)
for x, z in ((-148, -262), (-184, -236), (-116, -228)):
    put('druse', x, z, x, 1.1, hang=True)
put('floes', -166, -250, 40, 1.1); put('floes', -128, -262, 130, 1.0)

# 4 the Ice Organ -----------------------------------------------------------------------------------------------------
put('organ', -148.5, 308.5, S, [1.2, 1.05, 1.1], [((0, -15, 14), TEAL, 54, 2.8), ((0, -4, 4), VIOLET, 30, 1.6)])
put('mouth', -148.5, 185, N, [1.06, 1, 1.02]); put('mouth', -88, 229.5, E, [1.06, 1, 1.02])
for b in (138, 42, 180):
    ring('pipes', 4, b, 60, s=[1.15, 1, 1.05])
for b, g in ((122, 'cluster_02'), (58, 'cluster_02'), (22, 'cluster')):
    ring(g, 4, b, 60, s=1.1)
ring('grove', 4, 218, 62); ring('flow', 4, 318, 66)
put('floes', -170, 262, 0, 1.2); put('floes', -126, 250, 100, 1.1)

# 5 the Wyrm Burrows ----------------------------------------------------------------------------------------------------
ring('burrow', 5, 12, 64, 0, 1.38, [((0, -6, 9), VIOLET, 42, 2.2)])
ring('burrow', 5, 321, 64, s=.95); ring('burrow', 5, 346, 60, s=.72, y=10.5); ring('burrow', 5, 285, 61, s=.62, y=12); ring('burrow', 5, 221, 67, s=1.2, lights=[((0, -6, 8), TEAL, 38, 1.9)])
ring('shedskin', 5, 240, 57, s=.95, lights=[((6, -13, 12), VIOLET, 38, 1.7)])
put('mouth', 27, -209, W, [1.06, 1, 1.02]); put('mouth', 82, -139, -153.4, [1.06, 1, 1.02])
for b in (137,):
    ring('grove', 5, b, 63, s=.95)
for b, g in ((296, 'cluster_02'), (36, 'cluster_02')):
    ring(g, 5, b, 60, s=1.05)
ring('druse', 5, 270, 25, hang=True); ring('druse', 5, 30, 28, hang=True, s=1.2); put('floes', 98, -218, 60, 1.1); put('floes', 60, -190, 150, 1.0)

# 6 the Ice Hoard ----------------------------------------------------------------------------------------------------------
ring('hoard', 6, 45, 69, s=[1.35, 1.25, 1.5], lights=[((0, -14, 14), WARM, 54, 2.8), ((-14, -10, 7), WARM, 28, 1.4)])
ring('warden', 6, 100, 60, s=1.1, lights=[((0, -8, 9), TEAL, 28, 1.5)])
ring('treasure', 6, 338, 59, s=1.1); ring('treasure', 6, 142, 59, s=1.05)
put('mouth', 27, 209, W, [1.06, 1, 1.02]); put('mouth', 82, 139, -26.6, [1.06, 1, 1.02])
ring('grove', 6, 225, 64, s=.95); ring('grove', 6, 312, 61, s=.9)
for b, g in ((4, 'cluster'), (72, 'cluster_02')):
    ring(g, 6, b, 61, s=1.1)
ring('spill', 6, 45, 47, s=1.15, y=.05); put('floes', 62, 192, 30, 1.2); put('floes', 100, 212, 100, 1.0)

# 7 the Dragon's Ribs ---------------------------------------------------------------------------------------------------------
X, k7 = R[7]['x'], 1.02
put('spine', X, 0, 0, [1.13, 1, k7], y=2)
for dx, w, g in ((-42, .86, 'ribs'), (-27, .95, 'ribs_02'), (-9, 1.03, 'ribs'), (5, 1.02, 'ribs'), (21, .99, 'ribs'), (36, .9, 'ribs')):
    put(g, X + dx, 0, 90, [w, 1.1, k7], y=1.6 - (abs(dx) / 66) ** 2.6 * 9, lights=[((0, -4, 38), DAY, 58, 1.8)] if dx in (-9,) else ())
put('skull', 222, 0, E, [1.28, 1.2, 1.08], [((0, -58, 13), DAY, 48, 2.0), ((0, -6, 12), TEAL, 40, 2.4)], y=0)
ring('wing', 7, 283, 64, s=1.05); ring('wing', 7, 74, 66, s=1.05, lights=[((0, -12, 20), DAY, 46, 1.6)])
put('mouth', 85, 0, W, [1.15, 1, 1.15])
for b in (42, 318):
    ring('grove', 7, b, 72, s=1.05)
for b, g in ((140, 'cluster'), (215, 'cluster_02'), (98, 'cluster_02'), (274, 'cluster')):
    ring(g, 7, b, 67, s=1.15)
put('crack', X + 10, 52, S, 1, y=0); put('crack', X + 20, -50, N, 1, y=0); put('floes', X, 32, 10, 1.1); put('floes', X + 16, -30, 100, 1.1)

# 8 the antechamber: the gate stays free and seen ----------------------------------------------------------------------------------
put('claws', 390, 0, E, [1.05, 1.1, 1.02], [((-16, -22, 15), TEAL, 48, 2.4), ((16, -22, 15), VIOLET, 42, 2.0)], y=0)
put('sleeper', 330, 49, S, [1.05, 1, 1], [((0, -12, 13), TEAL, 40, 1.8)], y=0)
put('slashes', 330, -49, N, [1.2, 1, 1.05], (), y=0)
for k, t in ((-1, N), (1, S)):
    put('grove', 372, k * 47, t + k * 10, .95, y=0); put('grove', 288, k * 47, t - k * 14, .95, y=0)
    put('icicles', 314, k * 22, 0, 1.2, hang=True)
put('mouth', 268, 0, W, [1.15, 1, 1.15]); put('prints', 340, 17, -90, 1.2, y=0); put('floes', 318, -26, 20, 1.1, y=0); put('floes', 300, 26, 120, 1.0, y=0)

# frozen overhangs high on the bare walls -------------------------------------------------------------------------------
for room, d, L in ((2, 84, ((55, 33), (305, 32), (180, 36))), (3, 59, ((272, 25), (180, 20))), (4, 60, ((180, 26), (330, 21))), (5, 59, ((345, 21), (265, 21), (140, 21))), (6, 59, ((90, 22), (340, 21), (230, 23))), (7, 66, ((60, 33), (300, 33)))):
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
