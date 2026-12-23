"""Places the models in the Ice Grotto -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
OUT = []
FINE = {'icicles_01', 'icicles_02', 'floe_01', 'floe_03', 'shards', 'tracks', 'bones', 'rock_boulders_01', 'rock_boulders_02', 'rock_spikes_01'}  # low graphics leave them out
P = {'skala': ['#43506A', 'Slate'], 'ciemna': ['#262F42', 'Basalt'], 'nalot': ['#C4D4E2', 'Snow']}  # the kit's rocks: dark granite under snow


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    return (F[j][i], C[j][i]) if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False else None


def num(v):
    return round(v, 2)


def put(glb, x, z, rot=0, s=1, lights=(), y=None, hang=False, dy=0, fine=False):
    rock = glb.startswith('rock_')
    path = f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if rock else f'art/zespol/jaskinie/grota/cave_grotto_{glb if glb[-1].isdigit() else glb + "_01"}.glb'
    c = cell(x, z); around = lambda: [q for a in range(0, 360, 45) for k in (0, 5, 9) if (q := cell(x + math.cos(math.radians(a)) * k, z + math.sin(math.radians(a)) * k)) and q[1] < 150]
    if y is None:
        y = max(q[1] for q in around()) if hang else c[0] if c else 0  # hanging: the highest ceiling over its root
    if glb.startswith('rock_column') or glb == 'column':
        s = [s, s, num(max(.4, min(1.5, (max(q[1] for q in around()) - y + 2) / 40)))]
    e = {'glb': path, 'p': [num(x), num(y + dy), num(z)], 'rot': num((rot + 180) % 360 - 180), 's': s}
    if rock:
        e['paint'] = P
    if (glb in FINE or fine) and not lights:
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


def wall(glb, room, b, out=2, turn=0, s=1, lights=(), fine=False, front=None):
    """against the wall at bearing b: the middle of the model `out` studs before the rock, its front clear of the core"""
    a = math.radians(b); d = 0
    while (q := cell(R[room]['x'] + math.cos(a) * d, R[room]['z'] + math.sin(a) * d)) and q[1] - q[0] > 9:
        d += 1
    ring(glb, room, b, max(d - out, R[room]['core'] + (front or 7.5) * (s if not isinstance(s, list) else s[1])), turn, s, lights, fine=fine)


def ice(room, b, d, v=1, s=1):
    """icicles under the ceiling at (bearing, distance): never lower than 15 over the fight's floor"""
    x, z, rot = polar(room, b, d); put(f'icicles_0{v}', x, z, b * 3, s, hang=True); e = OUT[-1]; e['s'] = [s, s, num(max(.35, min(s * 1.2, (e['p'][1] - cell(x, z)[0] - 15.5) / (19, 15)[v - 1])))]


TEAL, WARM, SKY, DEEP = '#3FC8DC', '#FFA24A', '#CFE2FF', '#5A9CD8'

# 2 the Icefalls: three frozen waterfalls opposite the way in, a bridge of ice over the hall, the frozen lake ---------
def toward(x, z, tx, tz):
    return math.degrees(math.atan2(tx - x, tz - z)) if False else math.degrees(math.atan2(-(x - tx), -(z - tz)))


VX, VZ = -160, 12  # where the falls look: the player on the way in
for g, x, z, s, L in (('fall_great', -40, -24, 1, [((-9, -13, 9), TEAL, 46, 2.2), ((9, -14, 26), TEAL, 46, 1.8)]), ('fall_left', -72, -62, 1, [((0, -12, 14), TEAL, 42, 2.0)]), ('fall_right', -41, 11, 1, [((-1, -12, 12), TEAL, 38, 1.7)])):
    put(g, x, z, toward(x, z, VX, VZ), s, L, y=-.8)
put('arch', -99.5, 9, math.degrees(math.atan2(-(62 + 44), -76 + 123)) + 180, 1, y=0)
put('icehole', -72.5, -28.5, toward(-72.5, -28.5, -150, 5), 1.15, [((7, -6, 4), WARM, 36, 2.6)], y=0)
put('floe_01', -112, 8, 20, 1.1, y=.05); put('floe_02', -88, -4, 200, 1.1, y=.05); put('floe_03', -128, -8, 70, 1.0, y=.05); put('floe_03', -100, 24, 130, 1.1, y=.05)
wall('serac_01', 2, 317, 3); wall('column', 2, 283, 7, s=1.0, front=8); wall('serac_02', 2, 60, 4); wall('column', 2, 80, 10); wall('serac_01', 2, 104, 6, s=1.1); wall('serac_03', 2, 138, 5); wall('serac_02', 2, 162, 6); wall('column', 2, 214, 7, s=.9); wall('serac_01', 2, 235, 5, s=.9); wall('rock_buttress_01', 2, 262, 8, s=[1, .8, .9]); wall('rock_buttress_01', 2, 122, 6, s=[1, .8, 1])
for b, d, v in ((225, 48, 1), (120, 50, 1), (90, 44, 2), (285, 40, 2), (160, 40, 2), (30, 40, 2)):
    ice(2, b, d, v)
ring('shards', 2, 45, 56, turn=30); ring('shards', 2, 250, 58, turn=10); put('tracks', -150, 34, 60, 1.2, dy=.05)


def door(a, b, k0, h=1.0, lights=()):
    """blocks of ice at the mouth of the passage from room a to b, k0 studs from a's centre, as wide as the rock there"""
    ax, az, bx, bz = R[a]['x'], R[a]['z'], R[b]['x'], R[b]['z']; L = math.hypot(bx - ax, bz - az); ux, uz = (bx - ax) / L, (bz - az) / L; best = None
    for k in range(k0 - 9, k0 + 10):
        x, z = ax + ux * k, az + uz * k; lo = hi = 0; ok = {t for t in range(-26, 27) if (q := cell(x - uz * t, z + ux * t)) and q[1] - q[0] > 9}
        while lo - 1 in ok: lo -= 1
        while hi + 1 in ok: hi += 1
        if 0 in ok and (best is None or abs(hi - lo - 27) + abs(lo + hi) < best[0]):
            best = (abs(hi - lo - 27) + abs(lo + hi), x, z, (lo + hi) / 2, hi - lo)
    _, x, z, m, w = best; c = cell(x, z); m = max(-2, min(2, m)); s = [num(max(1.02, min(1.35, w / 27))), 1, num(max(.8, min(1.3, (c[1] - c[0]) / 21)) * h)]
    print(f'  door {a}-{b} at {x:.0f},{z:.0f}: width {w}, off {m}, height {c[1] - c[0]:.0f}, {s}')
    put('door', x - uz * m, z + ux * m, math.degrees(math.atan2(-ux, -uz)) + (180 if False else 0), s, lights, y=c[0])


door(1, 2, 60, lights=[((0, -7, 12), DEEP, 34, 1.4)]); door(2, 3, 76); door(3, 4, 78); door(3, 5, 74); door(4, 5, 74)

# 1 the way in: the trappers' camp, the Mouth of Icicles ---------------------------------------------------------------
ring('camp', 1, 322, 33, turn=0, s=1.15, lights=[((-2.6, -7.2, 3.4), WARM, 40, 2.6), ((3.5, -4, 4.6), WARM, 26, 1.4)])
put('fangs', -288, 0, 90, y=0, lights=[((0, -9, 14), DEEP, 38, 1.5)])
wall('serac_01', 1, 42, 5); wall('serac_02', 1, 75, 5, s=[1, 1, .8]); wall('column', 1, 105, 6, s=.8); wall('serac_03', 1, 128, 5); wall('rock_buttress_01', 1, 232, 5, s=[1, .8, .8]); wall('serac_03', 1, 262, 5); wall('column', 1, 285, 5, s=.8); wall('serac_01', 1, 350, 3, s=[.7, .8, .8])
ice(1, 60, 30, 1, .9); ice(1, 250, 28, 1, .9); ice(1, 300, 14, 2); ice(1, 120, 36, 2)
put('tracks', -240, 3, 90, 1.2, dy=.05); put('tracks', -212, -2, 80, 1.2, dy=.05); put('floe_03', -262, 22, 40, 1.1, dy=.05); ring('shards', 1, 25, 40)

# 3 the Harpies' Chimney ----------------------------------------------------------------------------------------------
HX, HZ = 90.5, 106.7
put('shaft', HX, HZ, 0, 1, [((6, -4, -22), SKY, 60, 3.4), ((-10, 6, -34), SKY, 50, 2.6)], y=57)
put('needles', 90, 99, toward(90, 99, -45, 42), 1.15, y=11.4)
ring('bivouac', 3, 4, 68, turn=6, s=1.1, lights=[((-5.4, -8.4, 14), WARM, 40, 3.0)])
ring('crag', 3, 58, 64, turn=0, s=1.1); ring('crag', 3, 170, 64, s=1.0)
wall('serac_01', 3, 77, 5); wall('column', 3, 88, 6); wall('serac_02', 3, 112, 5); wall('column', 3, 130, 6); wall('serac_03', 3, 148, 5); wall('serac_01', 3, 224, 5); wall('column', 3, 238, 6, s=.9); wall('serac_02', 3, 300, 4, s=.9, lights=[((0, -10, 12), DEEP, 38, 1.5)]); wall('rock_buttress_01', 3, 312, 4, s=[.8, .8, .9]); wall('column', 3, 18, 5, s=.9)
for b, d, v in ((0, 40, 2), (130, 44, 1), (235, 44, 1), (300, 42, 1), (180, 40, 2), (75, 46, 2)):
    ice(3, b, d, v)
put('floe_01', 20, 60, 10, 1.1, dy=.05); put('floe_02', 58, 86, 120, 1, dy=.05); put('floe_03', 8, 96, 60, 1.2, dy=.05); ring('shards', 3, 42, 57, turn=60); put('bones', 40, 118, 30, 1.2); put('tracks', -14, 52, 60, 1.2, dy=.05)

# 4 the Yeti King's Den -----------------------------------------------------------------------------------------------
put('throne', 241, -19, toward(241, -19, 120, 0), 1.12, [((-9, -9, 6), WARM, 40, 2.8), ((8, -9, 6), WARM, 34, 1.8), ((0, 1.5, 21), TEAL, 40, 2.0)], y=4)
put('mammoth', 227, 34, toward(227, 34, 150, -10), 1.12, [((0, -9, 13), TEAL, 44, 2.0)], y=3.6)
ring('furbed', 4, 283, 59, s=1.3); ring('furbed', 4, 120, 57, turn=40, s=1.1); ring('bones', 4, 300, 53, s=1.3); ring('bones', 4, 20, 53, turn=50, s=1.2)
wall('serac_01', 4, 330, 3); wall('serac_02', 4, 262, 6, lights=[((0, -10, 12), DEEP, 40, 1.4)]); wall('column', 4, 296, 4, s=.9); wall('serac_01', 4, 243, 5); wall('column', 4, 68, 5, s=.9); wall('serac_03', 4, 82, 6); wall('serac_02', 4, 103, 4); wall('column', 4, 182, 8); wall('rock_buttress_01', 4, 172, 6, s=[.8, .8, 1]); wall('rock_buttress_01', 4, 272, 4, s=[.9, .8, .9])
for b, d, v in ((340, 42, 1), (280, 42, 1), (100, 42, 1), (15, 44, 2), (200, 42, 2)):
    ice(4, b, d, v)
put('floe_02', 200, 6, 150, 1.1, dy=.05); put('floe_03', 196, -34, 20, 1.1, dy=.05); put('floe_01', 160, -30, 80, 1, dy=.05); put('tracks', 214, -14, 90, 1.3, dy=.05); ring('shards', 4, 62, 53)

# 5 the Wolf Den ------------------------------------------------------------------------------------------------------
ring('packden', 5, 268, 61, s=1.0, lights=[((-12.5, -5.5, 4), WARM, 32, 3.0), ((2, -13, 12), TEAL, 36, 1.7)])
ring('burrow', 5, 322, 56, s=1.15); ring('burrow', 5, 3, 57, s=1.0, turn=-8); ring('burrow', 5, 205, 57, s=1.1); ring('burrow', 5, 143, 54, s=1.0, lights=[((0, -9, 8), DEEP, 34, 1.3)])
wall('serac_03', 5, 300, 4); wall('serac_02', 5, 238, 4, s=[.9, .9, .7]); wall('column', 5, 345, 4, s=.8, lights=[((0, -9, 10), DEEP, 34, 1.2)]); wall('serac_01', 5, 180, 6, s=[1, 1, .7]); wall('rock_buttress_01', 5, 160, 6, s=[.9, .7, .6]); wall('column', 5, 120, 5, s=.8); wall('serac_03', 5, 60, 3, s=[.8, .8, .9])
for b, d, v in ((0, 36, 2), (90, 30, 2), (180, 38, 2), (225, 36, 1), (300, 38, 1)):
    ice(5, b, d, v)
ring('furbed', 5, 285, 49.5 + 6, s=.9); ring('bones', 5, 222, 51, s=1.1); ring('bones', 5, 330, 50, s=1.0, turn=80); put('floe_02', 24, -88, 100, 1, dy=.05); put('floe_03', 10, -66, 20, 1.1, dy=.05); ring('shards', 5, 250, 51)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)


def info(p):
    b = open(os.path.join(HERE, '../../../..', p), 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
    return len(g['meshes']), sum(g['accessors'][q['indices']]['count'] // 3 for m in g['meshes'] for q in m['primitives'])


per, n, fine, lib = {}, 0, 0, {}
for e in OUT:
    k, t = lib.setdefault(e['glb'], info(e['glb'])); n += k; fine += k if e.get('lod') else 0
    r = min((q for q in R.values() if q['i'] < 6), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'])['i']; per[r] = per.get(r, 0) + len(e.get('lights', []))
print(len(OUT), 'placements;', n, 'meshes, without fine:', n - fine, '; lights per room', dict(sorted(per.items())), sum(per.values()))
print('triangles placed', sum(lib[e['glb']][1] for e in OUT), 'unique', sum(t for _, t in lib.values()), 'biggest', max((t, p.split('/')[-1]) for p, (_, t) in lib.items()))
