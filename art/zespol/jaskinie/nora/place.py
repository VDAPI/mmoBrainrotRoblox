"""Places the models in Wolfden Hollow -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
OUT = []
FINE = {'pawprints', 'litter', 'floorroots', 'ferns', 'antlers', 'fungi_02', 'bed', 'rock_boulders_01', 'rock_boulders_02', 'rock_spikes_01'}  # low graphics leave them out
P = {k: [v['kolor'], v['material']] for k, v in json.load(open(os.path.join(HERE, '../skaly/palety.json')))['palety']['granat'].items()}


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    return (F[j][i], C[j][i]) if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False else None


def num(v):
    return round(v, 2)


def put(glb, x, z, rot=0, s=1, lights=(), y=None, hang=False, dy=0, fine=False):
    rock = glb.startswith('rock_')
    path = f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if rock else f'art/zespol/jaskinie/nora/cave_den_{glb if glb[-1].isdigit() else glb + "_01"}.glb'
    c = cell(x, z)
    if y is None:
        if hang:  # the highest ceiling over the root of the model: no edge hangs free
            y = max(q[1] for a in range(0, 360, 45) for k in (0, 5, 9) if (q := cell(x + math.cos(math.radians(a)) * k, z + math.sin(math.radians(a)) * k)) and q[1] < 150)
        else:
            y = c[0] if c else 0
    if glb.startswith('rock_column'):
        top = max(q[1] for a in range(0, 360, 45) for k in (0, 5, 9) if (q := cell(x + math.cos(math.radians(a)) * k, z + math.sin(math.radians(a)) * k)) and q[1] < 150)
        s = [s, s, num(max(.5, min(1.4, (top - y + 2.5) / 40)))]
    e = {'glb': path, 'p': [num(x), num(y + dy), num(z)], 'rot': num((rot + 180) % 360 - 180), 's': s}
    if rock:
        e['paint'] = P
    if glb in FINE or fine:
        e['lod'] = 'fine'
    if lights:
        e['lights'] = [{'p': list(p), 'c': c_, 'range': r, 'b': b} for p, c_, r, b in lights]
    OUT.append(e)


def polar(room, b, d):
    a = math.radians(b); r = R[room]
    return r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d, math.degrees(math.atan2(-math.cos(a), -math.sin(a)))


def ring(glb, room, b, d, turn=0, s=1, lights=(), dy=0, hang=False, fine=False):
    """at bearing b of a room, d studs from its centre, facing the centre, on the lowest floor under its front"""
    x, z, rot = polar(room, b, d)
    y = None if hang else min(q[0] for q in (cell(*polar(room, b, d - k)[:2]) for k in (0, 4, 8)) if q)
    put(glb, x, z, rot + turn, s, lights, y, hang, dy, fine)


def door(a, b, off=.5, w_=1.44):
    """an arch of roots in the corridor between rooms a and b, where the drawn passage runs over its straight axis"""
    ax, az, bx, bz = R[a]['x'], R[a]['z'], R[b]['x'], R[b]['z']; L = math.hypot(bx - ax, bz - az); ux, uz = (bx - ax) / L, (bz - az) / L; best = None
    for k in range(int(R[a]['r']) - 8, int(L - R[b]['r']) + 8):
        x, z = ax + ux * k, az + uz * k; ok = {t for t in range(-24, 25) if (q := cell(x - uz * t, z + ux * t)) and q[1] - q[0] > 7}
        lo = hi = 0
        while lo - 1 in ok: lo -= 1
        while hi + 1 in ok: hi += 1
        if 0 in ok and hi - lo < 40:
            c = abs(lo + hi) / 2 * 2 + max(0, hi - lo - 24)
            if best is None or c < best[0]:
                best = (c, x, z, (lo + hi) / 2, hi - lo)
    _, x, z, m, w = best; m = max(-off, min(off, m))
    print(f'  door {a}-{b} at {x:.0f},{z:.0f}: width {w}, off {best[3]}, height {cell(x, z)[1] - cell(x, z)[0]:.0f}')
    put('door', x - uz * m, z + ux * m, math.degrees(math.atan2(ux, uz)), [w_, 1, 1.2])


MOON, HONEY, FIRE, PALE, POOL = '#AFC8FF', '#FFA63C', '#FF9A48', '#8FA8D8', '#86C6DE'

# the roots of the vault, made for each hall
for i, n in enumerate(('threshold', 'feeding', 'bear', 'moon', 'wet')):
    put(f'vault_{n}', R[i + 1]['x'], R[i + 1]['z'], y=0); OUT[-1]['posts'] = json.load(open(os.path.join(HERE, 'feet.json')))[f'vault_{n}']
for a, b in ((1, 2), (2, 3), (3, 4), (2, 5), (3, 5)):
    door(a, b, 1.5 if (a, b) == (2, 3) else .5, 1.44 if (a, b) == (1, 2) else 1.34)

PORTAL = (-284.85, 0)  # the exit's painted arch (21 x 16.5) stands here, facing +x
# 1 the threshold: the hunters' camp, the first claw marks ------------------------------------------------------------
ring('camp', 1, 292, 42, s=1.1, lights=[((-2.6, -5, 4.5), FIRE, 38, 2.6)])
ring('packden', 1, 5, 46, turn=-14, s=[1.0, 1.0, .98], lights=[((3, -22, 16), PALE, 40, 1.25)])
put('pawprints', R[1]['x'] + 5, 1.5, -2, y=.02)
put('door', *PORTAL, 90, [1.26, 1.15, 1.32]); ring('rock_boulders_02', 1, 206, 40, turn=60); ring('claws', 1, 150, 45, turn=10, s=1.1)
ring('rock_boulders_01', 1, 82, 40, turn=20); ring('rock_buttress_01', 1, 48, 47, s=[.9, .8, .8]); ring('rock_spikes_01', 1, 238, 50, s=.8)
ring('ferns', 1, 100, 38, s=.9); ring('litter', 1, 60, 12, s=[1.2, 1.2, 1])

# 2 the Feeding Pit: the skeleton of the beast, the wagon, burrows ----------------------------------------------------
ring('beast', 2, 268, 72, turn=-2, s=[1.25, 1.25, 1.45], lights=[((-3, -17, 13), PALE, 40, 1.6)])
ring('wagon', 2, 304, 66.5, turn=8, s=1.35, lights=[((8, -10, 9), PALE, 30, .6)])
ring('claws', 2, 6, 63, turn=8, s=1.2); ring('claws', 2, 197, 62, turn=-6, s=.95)
ring('comblet', 2, 291, 60, s=1.3, lights=[((0, -4, 11), HONEY, 28, 1.4)])
ring('rock_boulders_02', 2, 322, 60, turn=30); ring('rock_buttress_01', 2, 172, 66, s=[.9, .8, .8])
ring('bed', 2, 72, 62, s=1.0); ring('bed', 2, 214, 63, turn=20, s=1.0)
for b, d in ((255, 30), (60, 26), (160, 34)):
    ring('litter', 2, b, d, turn=b, s=[1.4, 1.4, 1])


# 3 the Great Den: the oak, the nest full of honey --------------------------------------------------------------------
ring('nest', 3, 17, 74, s=[2.05, 1.6, 1.85], lights=[((0, 1, 13), HONEY, 40, 3.2), ((-3, -17, 9), HONEY, 40, 1.7), ((0, -3, 22), HONEY, 28, 1.0)])
put('taproot', 27, -70.2)
ring('bed', 3, 58, 64, s=1.0); ring('bed', 3, 118, 66, turn=16, s=1.3)
ring('claws', 3, 344, 74, turn=-10, s=1.25); ring('oldbear', 3, 180, 74, s=[1.15, 1.15, 1.15], lights=[((11, -21, 9), HONEY, 34, 1.8), ((-9, -20, 19), PALE, 40, 1.8)])
ring('rock_column_01', 3, 121, 82, turn=100, s=1.1); ring('rock_boulders_01', 3, 88, 64, turn=50, s=1.1); ring('rock_boulders_02', 3, 278, 63, turn=10); ring('rock_buttress_01', 3, 232, 80, s=[1, .9, .9])

for b, d in ((20, 40), (100, 34), (250, 32), (320, 36)):
    ring('litter', 3, b, d, turn=b * 2, s=[1.5, 1.5, 1])

# 4 the Moon Chamber: the howling wolf over the moonstone -------------------------------------------------------------
B = math.degrees(math.atan2(-37.4, 63.6)); y0 = 5.2


def scene(glb, right, back, s, lights, y):  # studs to the right of and behind the point 76 from the centre
    x, z, rot = polar(4, B, 76 + back); n = math.radians(B + 90); put(glb, x + math.cos(n) * right, z + math.sin(n) * right, rot, s, lights, y)


scene('moonstone', 0, 2, [1.2, 1.15, .82], [((-3, -24, 13), MOON, 40, 1.7)], y0)
scene('wolf', 8, 7, 1.16, [((-16, -14, 27), MOON, 34, .8)], y0 + 14.7)
scene('beam', -2, 17, [1.35, 1.1, 1], [((-6, 0, 38), MOON, 40, 5.0), ((3, 1, 22), MOON, 40, 5.0)], y0)
for b, d, v, t in ((B - 34, 66, 1, 6), (B - 51, 70, 2, 6), (B + 46, 63, 3, -4)):
    ring(f'phase_0{v}', 4, b, d, turn=t, s=1.25)
ring('antlers', 4, B - 23, 65, turn=20, s=1.1); ring('antlers', 4, B + 23, 64, turn=-20, s=1.0)
ring('rock_column_01', 4, 268, 70, s=1.1); ring('rock_column_01', 4, 52, 68, turn=170, s=1.0); ring('rock_buttress_01', 4, 205, 66, s=[1, .8, 1.0]); ring('rock_boulders_02', 4, 100, 62); ring('rock_boulders_01', 4, 246, 64, turn=40)
ring('claws', 4, 180, 63, turn=8, s=1.3); ring('bed', 4, 86, 63, s=1.2); ring('bed', 4, 222, 66, turn=10, s=1.3); ring('rock_spikes_01', 4, 108, 63)

for b, d in ((100, 36), (232, 40)):
    ring('litter', 4, b, d, turn=b, s=[1.4, 1.4, 1])

# the wall by the way in: a rotten trunk with pale mushrooms, a scored boulder, roots over the slope
ring('fungi_01', 4, 122, 64, turn=-8, s=[1.15, .9, 1.0], lights=[((-1, -6, 10), POOL, 34, 1.1)])
ring('rock_buttress_01', 4, 172, 68, s=[.9, .8, 1.1])
ring('ferns', 4, 116, 65, turn=90, s=1.1); ring('ferns', 4, 176, 66, turn=10, s=1.2)

# 5 the Wet Den: the spring ------------------------------------------------------------------------------------------
# on the axis of both ways in (bearing 122: 12 and 20 degrees off), nothing tall within 45 degrees of it
x, z, rot = polar(5, 122, 73)
put('spring', x, z, rot, [2.6, 1.5, 2.2], [((5, -19, 13), POOL, 40, 1.6), ((-9, -18, 8), POOL, 40, 1.0)], y=-7.25)
ring('fungi_01', 5, 28, 59, turn=10, s=[.95, .8, .8], lights=[((-1, -6, 10), POOL, 36, 1.4)])
ring('fungi_02', 5, 50, 58, s=1.2); ring('fungi_01', 5, 191, 62, turn=6, s=[.85, .7, .75]); ring('fungi_02', 5, 201, 59, s=1.0); ring('rock_buttress_01', 5, 13, 63, s=[.8, .7, .7]); ring('fungi_02', 5, 348, 60, s=1.1); ring('ferns', 5, 4, 62, turn=60, s=1.1)
ring('claws', 5, 308, 60, s=.9)
for b, d, s in ((46, 60, 1.3), (166, 62, 1), (218, 62, 1.2), (354, 58, .8)):
    ring('ferns', 5, b, d, turn=b * 3, s=s)
ring('rock_boulders_01', 5, 8, 58, s=.9); ring('rock_column_01', 5, 178, 62, turn=80, s=.8); ring('rock_boulders_02', 5, 84, 57, turn=70, s=.9)

# pale mushrooms by the mouths of the passages
for room, b, d, s in ((1, 38, 44, .9), (3, 315, 68, 1.2), (4, 191, 68, 1.2)):
    ring('fungi_02', room, b, d - (3 if room == 4 else 0), turn=b, s=s)

# roots over the bare walls, backs of roots in the floors
for room, bs in ((1, (75, 180, 222)), (2, (60, 172, 326)), (3, (88, 120, 284)), (4, (10, 66, 98, 124, 172, 196, 212, 256, 284)), (5, (20, 38, 72, 178, 192, 302))):
    for k, b in enumerate(bs):
        a = math.radians(b); d = 0
        while (q := cell(R[room]['x'] + math.cos(a) * d, R[room]['z'] + math.sin(a) * d)) and q[1] - q[0] > 6:
            d += 1
        x, z, _ = polar(room, b, d - 8); g = cell(x, z)[0]
        top = max(q[1] for k2 in (-10, 0, 10) for d2 in (22, 26, 30) if (q := cell(*[v + w * k2 for v, w in zip(polar(room, b, d - d2)[:2], (-math.sin(a), math.cos(a)))])) and q[1] < 150)
        ring('wallroots', room, b, d - 1, turn=(-6, 5, 0)[k % 3], s=[1.05, 1, num(max(.8, min(2.1, (top - g + 3) / 27)))], fine=k % 2 == 1)
for room, b, d, s in ((2, 30, 14, 1.4), (3, 110, 26, 1.2), (4, 50, 26, 1.2), (5, 240, 10, 1.3), (1, 0, 0, .8)):
    x, z, _ = polar(room, b, d); put('floorroots', x, z, b, [s, s, 1], dy=-.3)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
import struct
mesh = lambda p: len(json.loads((b := open(os.path.join(HERE, '../../../..', p), 'rb').read())[20:20 + struct.unpack('<I', b[12:16])[0]])['meshes'])
per, n, fine = {}, 0, 0
for e in OUT:
    k = mesh(e['glb']); n += k; fine += k if e.get('lod') else 0
    r = min((q for q in R.values() if q['i'] < 6), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'])['i']
    per[r] = per.get(r, 0) + len(e.get('lights', []))
print(len(OUT), 'placements;', n, 'meshes, of them fine:', fine, '; lights per room', dict(sorted(per.items())))
