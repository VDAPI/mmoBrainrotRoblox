"""Places the models in the Wyvern Lair -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
OUT = []
FINE = {'hang', 'hang_02', 'causeway', 'litter', 'scales', 'rock_boulders_01', 'rock_boulders_02', 'rock_rubble_01', 'rock_spikes_01'}  # low graphics leave them out
P = {k: [v['kolor'], v['material']] for k, v in json.load(open(os.path.join(HERE, '../skaly/palety.json')))['palety']['bazalt'].items()}


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    return (F[j][i], C[j][i]) if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False else None


def num(v):
    return round(v, 2)


def put(glb, x, z, rot=0, s=1, lights=(), y=None, hang=False, dy=0, fine=False):
    rock = glb.startswith('rock_')
    path = f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if rock else f'art/zespol/jaskinie/leze/cave_lair_{glb if glb[-1].isdigit() else glb + "_01"}.glb'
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


def door(a, b, want=30, h_=None):
    """an arch of basalt near the mouth of the passage between rooms a and b, as wide as the rock there"""
    ax, az, bx, bz = R[a]['x'], R[a]['z'], R[b]['x'], R[b]['z']; L = math.hypot(bx - ax, bz - az); ux, uz = (bx - ax) / L, (bz - az) / L; best = None
    tw = next(t['w'] for t in D['tunnels'] if abs(t['ax'] - ax) + abs(t['az'] - az) + abs(t['bx'] - bx) + abs(t['bz'] - bz) < 1)
    for k in range(int(R[a]['r']) + (14 if (a, b) == (2, 3) else -4), int(L - R[b]['r']) + 4):
        x, z = ax + ux * k, az + uz * k; ok = {t for t in range(-24, 25) if (q := cell(x - uz * t, z + ux * t)) and q[1] - q[0] > 9}
        lo = hi = 0
        while lo - 1 in ok: lo -= 1
        while hi + 1 in ok: hi += 1
        if 0 in ok and hi - lo < 40:
            m = (lo + hi) / 2; inner = (hi - lo) / 2 - 1.4; free = inner - (tw / 2 + .3); m2 = max(-max(0, free), min(max(0, free), m))
            c = abs(m - m2) * 4 + abs(hi - lo - (22 if (a, b) == (2, 4) else want)) + max(0, -free) * 6
            if best is None or c < best[0]:
                best = (c, x, z, m2, hi - lo, max(inner, tw / 2 - .4))
    _, x, z, m, w, inner = best; c = cell(x, z); s = [num((inner + .5) / 10.6), 1.1, num(max(.72, min(1.3, (c[1] - c[0] - 1) / 24)))]
    if (a, b) == (2, 3):  # a low passage: wider, so that the shoulders of the arch stay out of it
        s[0], s[2] = 1.34, .92
    if (a, b) == (2, 5):  # its outer columns stood before the lava of the chimneys
        s[0] = 1.2
    if (a, b) == (4, 6):  # its outer column stood in the wall with one edge out
        s[0] = 1.16
    print(f'  door {a}-{b} at {x:.0f},{z:.0f}: width {w}, off {m:.1f}, height {c[1] - c[0]:.0f}, scale {s}')
    put('arch_01', x - uz * m, z + ux * m, math.degrees(math.atan2(ux, uz)), s, y=c[0])


DAY, LAVA, EGG, ASH, COOL, WARM, LAMP = '#F3DDB4', '#FF6A24', '#FF9440', '#CBC4C0', '#9FB0C8', '#DCC2AA', '#FFC07A'
V = lambda a, d: (R[6]['x'] + math.cos(math.radians(a)) * d, R[6]['z'] + math.sin(math.radians(a)) * d)


DEPTH = {'organ_04': (-4.4, 3.9), 'organ_01': (-5.6, 5.4), 'organ_02': (-6.4, 7.8), 'organ_03': (-6.8, 6.8), 'brood': (-7.6, 7.6), 'fallen': (-9, 6.8), 'stash': (-7, 6), 'carcass': (-7.6, 6.4), 'ribs': (-9, 11), 'chimney_01': (-7, 7), 'seam': (-6.3, 9), 'perch': (-6.2, 9), 'moult': (-6, 7)}


def wall(glb, room, b, out=2, turn=0, s=1, lights=(), fine=False):
    """against the wall at bearing b: the back `out` studs in the rock, flattened where the core is near"""
    a = math.radians(b); d = 0; s = list(s) if isinstance(s, list) else [s] * 3; lo, hi = DEPTH[glb]
    while (q := cell(R[room]['x'] + math.cos(a) * d, R[room]['z'] + math.sin(a) * d)) and q[1] - q[0] > 7:
        d += 1
    s[1] = num(max(.5, min(s[1], (d + out - R[room]['core'] - 1.2) / (hi - lo)))); ring(glb, room, b, d + out - hi * s[1], turn, s, lights, fine=fine)


def ceil(glb, room, b, d, turn=0, s=1, low=None):
    """hanging from the ceiling near bearing b, d studs out, moved in to where the vault is level over the whole model: its
    origin at the lowest rock there, so every column shows"""
    best = None
    for k in range(0, 30, 2):
        x, z, rot = polar(room, b, d - k); q = [cell(x + math.cos(math.radians(a)) * r * s, z + math.sin(math.radians(a)) * r * s) for r in (0, 6, 11) for a in range(0, 360, 45)]
        c = [v[1] if v else 0 for v in q]; w = max(c) - min(c)
        if max(c) < 150 and (best is None or w < best[0] - .8):
            best = (w, x, z, rot, min(c), d - k)
        if best and best[0] < 5:
            break
    w, x, z, rot, y, d = best; put(glb, x, z, rot + turn, s, y=y, dy=.6)
    e = OUT[-1]; low = low or (15 if d - 8 < R[room]['core'] else 9); e['s'] = [s, s, num(max(.35, min(s, (y - cell(x, z)[0] - low) / 18)))]
    print(f'  hang in {room} at bearing {b}, {d} out: the vault {w:.1f} uneven, scale {e["s"][2]}')


# the lit shafts over the holes
for n, x, z in (('nest', 272.7, -218.7), ('roosts', 234.9, -18.9), ('sands', 17.55, 156.6), ('larder', -129.6, -278.1)):
    put('sky_' + n, x, z, y=0)
# the mouths of the passages
for a, b in ((1, 2), (2, 3), (3, 4), (2, 5), (4, 6), (2, 4)):
    door(a, b, 30)
    if (a, b) == (2, 5):  # behind the chimneys: dark, or their tops show as pale stripes over the left ones
        OUT[-1]['paint'] = {'bas': ['#34343B', 'Basalt'], 'dust': ['#34343B', 'Slate']}
    if (a, b) == (1, 2):
        OUT[-1]['lights'] = [{'p': [0, -9 if a == 1 else 9, 13], 'c': ASH, 'range': 34, 'b': 1.0}]

# 1 the way in: the hunters' ballista ---------------------------------------------------------------------------------
wall('organ_02', 1, 206, 2, lights=[((14, -24, 17), ASH, 36, 1.0)]); wall('organ_02', 1, 100, 2, s=[1, 1, .8]); wall('organ_03', 1, 262, 3); wall('organ_01', 1, 296, 3, s=[.9, 1, .75]); wall('organ_03', 1, 140, 3)
put('redoubt', -203, 10, -90, 1.18, [((6.4, -11.5, 10), LAMP, 38, 1.8)])  # by the way on: what is left of the wyvern hunters
put('ballista', -220, 27, -120, 1.45, [((-6, -10, 9), DAY, 34, 1.0)])
put('gate', -284.85, 0, 90, y=0); ceil('hang', 1, 300, 34)
put('scales', -277, 21, 118, 1.15); put('scales', -279, -20.5, 62, 1.0); put('litter', -273, -19, 40, [1.1, 1.1, 1]); put('litter', -272, 20, 200, [1.1, 1.1, 1])

# 2 the chimneys -------------------------------------------------------------------------------------------------------
put('chimney_02', -55, -130, -42, [1.2, 1.05, 1.05], [((0, -20, 7), LAVA, 38, 2.0), ((4, -19, 25), ASH, 40, 1.6)], y=-1)  # the great one in its niche, the lava runs into the pool
ring('chimney_01', 2, 290, 59, turn=15, s=[1.4, 1.15, 1.35]); ring('chimney_01', 2, 336, 58.5, turn=200, s=[1.15, 1.1, 1.05])
ring('moult', 2, 30, 53, s=1.12, lights=[((2, -20, 15), DAY, 40, 1.2)])  # between the two passages on the right: a shed skin
for b, d, t, k in ((346, 53, 30, .42), (358, 58, 200, .36)):  # low vents
    ring('chimney_01', 2, b, d, turn=t, s=[k * 1.25, k * 1.25, k], fine=True)
wall('organ_03', 2, 182, 3, s=[.85, 1, 1.15])  # right by the way in, seen from 12 studs: low steps of columns, not a chimney
OUT[-1]['paint'] = {'dust': ['#5B5550', 'Slate']}  # its heads lie under the lamp of the way in
wall('seam', 2, 84, 2, turn=12, lights=[((-4, -13, 9), LAVA, 26, .8)])  # the right side: the wall split by the heat
wall('perch', 2, 205, 2, lights=[((7, -17, 17), LAMP, 40, 1.6)]); wall('organ_01', 2, 238, 2, s=[.8, 1, .85])
for b, d in ((226, 44), (100, 44)):
    ceil('hang_02', 2, b, d, b, 1.2); OUT[-1]['p'][1] = num(OUT[-1]['p'][1] + 1.5)
ring('litter', 2, 60, 22, s=[1.6, 1.6, 1]); ring('scales', 2, 222, 53)

# 3 the sand nests -----------------------------------------------------------------------------------------------------
put('sandfall', 17.5, 158, 180, [1.05, 1.05, 1], y=2, lights=[((0, -13, 20), DAY, 40, 2.6)])
put('shaft', 17.5, 157, 0, [1.05, 1.05, .9], y=2)
ring('ribs', 3, 51, 52, turn=0, s=[1.7, 1.4, 1.35], lights=[((-6, -11, 11), DAY, 40, 2.0)])
ring('sandnest', 3, 118, 67, s=1.15); ring('sandnest', 3, 350, 73, s=1.2); ring('sandnest', 3, 196, 67, turn=40, s=1.0)
wall('organ_01', 3, 178, 2, lights=[((0, -13, 14), DAY, 36, 1.2)]); wall('organ_01', 3, 20, 2); wall('organ_02', 3, 286, 2); wall('organ_02', 3, 136, 2, s=1.1, lights=[((4, -14, 14), COOL, 38, 1.4)]); wall('organ_02', 3, 2, 2)
ring('litter', 3, 200, 30, s=[1.6, 1.6, 1])

# 4 the roosts ---------------------------------------------------------------------------------------------------------
# the light stands behind it: a dark beast on a bright wall
ring('sentinel', 4, 1, 65, turn=4, s=[1.18, 1.1, 1.1], lights=[((0, 7, 38), DAY, 40, 2.6), ((-13, 5, 22), DAY, 36, 1.6), ((13, 5, 22), DAY, 36, 1.6)])
# ledges that grow out of the wall, each nest at its own height; (bearing, distance, height over the floor, scale)
for b, d, h, s in ((63, 68, 18, 1.28), (230, 68, 22, 1.2), (250, 71, 29, 1.36), (158, 69, 21, 1.2), (337, 70, 16, 1.18)):
    x, z, rot = polar(4, b, d); put('roost', x, z, rot, s, [((-6, -19, 13), DAY, 40, 1.3)] if b in (63, 230) else (), y=4 + h)
ring('fallen', 4, 306, 62, -20, 1.2, [((0, -22, 20), '#C9CED6', 40, 2.0)])  # the dead wyvern on the left
wall('organ_01', 4, 98, 2, s=[.8, 1, 1.2]); wall('organ_02', 4, 38, 2, s=[1, 1, 1.2]); wall('organ_02', 4, 122, 2, s=[1, 1, 1.3])
for b, d in ((84, 56),):
    ceil('hang', 4, b, d, b, 1.4)
hx, hz, hr = polar(4, 343, 58); put('harness', hx, hz, hr, 1.3, y=4)  # at the foot of the sand, left of the great hole
ring('litter', 4, 340, 30, s=[1.6, 1.6, 1])

# 5 the larder ---------------------------------------------------------------------------------------------------------
put('wagon', -131, -268, polar(5, 258, 60)[2], 1.4, [((-2, -15, 15), DAY, 40, 2.0)], y=-4)
ring('carcass', 5, 296, 57, turn=-6, s=1.7, lights=[((0, -11, 8), DAY, 32, 1.1)]); wall('stash', 5, 218, 3, s=1.4, lights=[((0, -12, 12), ASH, 32, 1.0)])
wall('stash', 5, 4, 5, s=1.3)
wall('organ_02', 5, 236, 2, s=[.8, 1, .9]); wall('organ_01', 5, 332, 2, s=[.8, 1, .75]); wall('organ_02', 5, 150, 2, s=[1, 1, .75]); wall('organ_03', 5, 56, 2, lights=[((0, -12, 13), COOL, 38, 1.4)]); wall('organ_01', 5, 108, 3, s=[.6, 1, .7])
for b, d in ((322, 46), (40, 48)):
    ceil('hang', 5, b, d, b, 1.1)
put('fissure', -165, -212, 0, lights=[((0, 0, 0), LAVA, 24, 1.2)], y=0)  # the glowing crack by the west wall, on the drawn floor (instead of Crack_*)
ring('litter', 5, 270, 24, s=[1.5, 1.5, 1]); ring('litter', 5, 160, 24, s=[1.5, 1.5, 1])

# 6, the left wall: clutches of stone eggs outside the queen's ring, low steps of basalt between them
wall('brood', 6, 226, 3, s=1.4, lights=[((0, -9, 5), EGG, 28, 1.3)]); wall('brood', 6, 183, 3, s=1.2); wall('brood', 6, 262, 3, s=1.15, lights=[((0, -9, 5), EGG, 26, 1.0)])

# worn heads of columns level with the ground, before the walls
for room, b, d in ((2, 214, 48), (2, 96, 49), (4, 110, 56), (4, 256, 56), (5, 146, 47), (6, 222, 53), (6, 158, 53)):
    ring('causeway', room, b, d, turn=b % 14 - 7, s=[1.2, 1.1, 1])

# curtains of columns on the plain walls
for room, bs in ((1, (64, 122, 168, 226)), (3, (42, 100, 262)), (4, (76,)), (5, (196, 268, 344)), (6, (60, 180, 268))):
    for k, b in enumerate(bs):
        wall('organ_04', room, b, 2.4, (0, 4, -4)[k % 3], [(1, .85, .92)[k % 3], 1, {1: .85, 2: .95, 3: .95, 4: 1.35, 5: .8, 6: 1.25}[room] * (1, .8, 1.1)[k % 3]])

# 6 the queen's nest: one origin for the dragon, the nest and the shaft, the middle of the ring of lava -----------------
NX, NZ = 272.7, -218.7
NEST = polar(6, -30, 1)[2]
put('dragon_body', NX, NZ, NEST, y=-6, lights=[((-1, 3, 27), DAY, 40, 1.5), ((-20, -14, 20), DAY, 38, .8)])
put('dragon_head', NX, NZ, NEST, y=-6, lights=[((6, -25, 25), DAY, 38, .75)])
put('dragon_wing_01', NX, NZ, NEST, y=-6)
put('dragon_wing_02', NX, NZ, NEST, y=-6)
put('slag', NX, NZ, NEST, y=-6)
put('queennest', NX, NZ, NEST, 1.1, [((-2, -13, 7), EGG, 26, 1.0)], y=-3)
put('backdrop', NX, NZ, NEST, y=-6)  # no shaft of light here: it cut the wing
wall('organ_01', 6, 289, 2, s=1.0); wall('organ_02', 6, 280, 2, s=[1.1, 1, 1.2]); wall('organ_01', 6, 250, 2, s=[1.1, 1, 1.1]); wall('organ_02', 6, 215, 2, s=1.1, lights=[((4, -16, 16), COOL, 40, 1.5)]); wall('organ_01', 6, 194, 2, s=1.1)
wall('organ_02', 6, 168, 2, s=1.1); wall('organ_01', 6, 122, 2, s=[.8, 1, 1]); wall('organ_02', 6, 36, 2, s=[1, 1, 1.2]); wall('organ_01', 6, 146, 2)
for b, d in ((300, 56), (250, 62), (200, 58)):
    ceil('hang', 6, b, d, b, 1.25)
# the right edge of the niche behind the eggs: columns before it, a cluster over it, so that the dark has a torn outline
put('organ_01', 277, -172.5, -88, [.5, .8, 1.0]); put('hang', 263, -190, -80, [1, 1, .8], y=cell(263, -190)[1] + 1)
wall('stash', 6, 236, 5, s=1.3); ring('scales', 6, 160, 59); ring('litter', 6, 320, 34, s=[1.6, 1.6, 1]); ring('litter', 6, 200, 34, s=[1.6, 1.6, 1])

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
import struct
mesh = lambda p: len(json.loads((b := open(os.path.join(HERE, '../../../..', p), 'rb').read())[20:20 + struct.unpack('<I', b[12:16])[0]])['meshes'])
per, n, fine = {}, 0, 0
for e in OUT:
    k = mesh(e['glb']); n += k; fine += k if e.get('lod') else 0
    r = min((q for q in R.values() if q['i'] < 7), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'])['i']
    per[r] = per.get(r, 0) + len(e.get('lights', []))
print(len(OUT), 'placements;', n, 'meshes, of them fine:', fine, '; lights per room', dict(sorted(per.items())))
def tris(p):
    b = open(os.path.join(HERE, '../../../..', p), 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
    return sum(g['accessors'][q['indices']]['count'] // 3 for m in g['meshes'] for q in m['primitives'])


count = {}
for e in OUT:
    k = count.setdefault(os.path.basename(e['glb'])[10:-7], [0, 0, 0]); k[0] += 1; k[1] += tris(e['glb']); k[2] += mesh(e['glb'])
print('  '.join(f'{k} x{v[0]} {v[1]}t {v[2]}m' for k, v in sorted(count.items(), key=lambda q: -q[1][1])))
