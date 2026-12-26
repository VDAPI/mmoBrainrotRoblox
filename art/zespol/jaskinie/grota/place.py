"""Places the models in the Ice Grotto -> place.json: python3 place.py view.json (export: lune run tools/maps/caveview.luau frostpeak_grotto view.json 2; two studs a step, or the models move)"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
OUT = []
FINE = {'icicles_01', 'icicles_02', 'floe_01', 'floe_03', 'bankdrift', 'shards', 'tracks', 'bones', 'furbed', 'rock_boulders_01', 'rock_boulders_02', 'rock_spikes_01'}  # low graphics leave them out
P = {'skala': ['#43506A', 'Slate'], 'ciemna': ['#262F42', 'Basalt'], 'nalot': ['#C4D4E2', 'Snow']}  # the kit's rocks: dark granite under snow


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    return (F[j][i], C[j][i]) if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False else None


def num(v):
    return round(v, 2)


def file(glb):
    return f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if glb.startswith('rock_') else f'art/zespol/jaskinie/grota/cave_grotto_{glb if glb[-1].isdigit() else glb + "_01"}.glb'


def put(glb, x, z, rot=0, s=1, lights=(), y=None, hang=False, dy=0, fine=False):
    rock = glb.startswith('rock_')
    path = file(glb)
    c = cell(x, z); around = lambda: [q for a in range(0, 360, 45) for k in (0, 5, 9) if (q := cell(x + math.cos(math.radians(a)) * k, z + math.sin(math.radians(a)) * k)) and q[1] < 150]
    if y is None:
        y = max(q[1] for q in around()) if hang else c[0] if c else 0  # hanging: the highest ceiling over its root
    if glb.startswith('rock_column') or glb in ('column', 'curtain_01', 'curtain_02'):
        s0 = s if isinstance(s, list) else [s, s]; s = [s0[0], s0[1], num(max(.4, min(1.5, (max(q[1] for q in around()) - y + 2) / (40 if 'curtain' not in glb else 36))))]
    e = {'glb': path, 'p': [num(x), num(y + dy), num(z)], 'rot': num((rot + 180) % 360 - 180), 's': s}
    if rock:
        e['paint'] = P
    if glb == 'boatden':  # its glowing depth is one big flat face seen from the doorway: ice, not a cyan sheet of light
        e['paint'] = {'glow_m': ['#2C7C94', 'Ice']}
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


def bounds(path, lib={}):
    if path not in lib:
        b = open(os.path.join(HERE, '../../../..', path), 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); A = [g['accessors'][q['attributes']['POSITION']] for m in g['meshes'] for q in m['primitives']]
        lib[path] = max(a['max'][2] for a in A), min(a['min'][2] for a in A)  # front, back (studs)
    return lib[path]


def wall(glb, room, b, out=2, turn=0, s=1, lights=(), fine=False, front=None):
    """against the wall at bearing b: the middle of the model `out` studs before the rock, its front clear of the core"""
    a = math.radians(b); d = 0
    while (q := cell(R[room]['x'] + math.cos(a) * d, R[room]['z'] + math.sin(a) * d)) and q[1] - q[0] > 9:
        d += 1
    ring(glb, room, b, max(d - out, R[room]['core'] + .8 + (front or bounds(file(glb))[0]) * (s if not isinstance(s, list) else s[1])), turn, s, lights, fine=fine)


def ice(room, b, d, v=1, s=1):
    """icicles under the ceiling at (bearing, distance): never lower than 15 over the fight's floor. Their root spreads over the rock: as low as the
    vault allows with its rim still inside the rock all round"""
    x, z, rot = polar(room, b, d); R_ = (15.4, 10.2)[v - 1] * s; q = [cell(x + math.cos(a * pi4) * k * R_, z + math.sin(a * pi4) * k * R_) for a in range(8) for k in (.35, .7, 1)]; c = [w[1] for w in q if w and w[1] < 150]
    low = min(cell(x, z)[1] - .6, sum(c) / len(c)) - (.5 if room == 5 else 1.9); y = low; k = 1 + (.16, -.1, .06)[int(b + d) % 3]
    for _ in range(12):  # flattened under a low vault, its top (6.4 of the model) still 1.2 over the highest rock at its rim
        h = max(.29, min(s * 1.2, (y - cell(x, z)[0] - 15) / (21.4, 16)[v - 1])); y = max(low, max(c) + 1.2 - 6.4 * h)
    put(f'icicles_0{v}', x, z, b * 3, s, y=y); OUT[-1]['s'] = [num(s * k), num(s / k), num(h)]; print(f'  icicles {room} at {b}: {max(c) - y:.1f} to the highest rock, {y + 6.4 * h - max(c):.1f} in it, y {y:.1f}, {h:.2f}')


pi4 = math.pi / 4
TEAL, WARM, SKY, DEEP, LAMP = '#48BEDC', '#FFA24A', '#CFE2FF', '#5A9CD8', '#FFE0BC'

# 2 the Icefalls: three frozen waterfalls opposite the way in, a bridge of ice over the hall, the frozen lake ---------
def toward(x, z, tx, tz):
    return math.degrees(math.atan2(tx - x, tz - z)) if False else math.degrees(math.atan2(-(x - tx), -(z - tz)))


VX, VZ = -160, 12  # where the falls look: the player on the way in
for g, x, z, s, L in (('fall_great', -40, -24, 1, [((-6, -17, 8), TEAL, 40, 2.5), ((5, -16, 31), TEAL, 40, 2.3)]), ('fall_left', -72, -62, 1, [((0, -14, 13), TEAL, 38, 2.1)]), ('fall_right', -41, 8.5, 1, [((2, -14, 12), TEAL, 36, 1.9)])):
    put(g, x, z, toward(x, z, VX, VZ), s, L, y=-.8)
put('arch', -97.5, 7, math.degrees(math.atan2(-(62 + 44), -76 + 123)) + 180, [1.085, 1, 1], [((-14, -13, 27), TEAL, 40, 1.7), ((26, 11, 25), DEEP, 40, 1.6)], y=0)
put('icehole', -83, -38, toward(-83, -38, -115, 14), 1, [((7, -6, 4), WARM, 36, 2.6)], y=0)
put('floe_01', -112, 8, 20, 1.1, y=.03); put('floe_02', -94, 2, 200, 1.1, y=.03); put('floe_03', -128, -8, 70, 1.0, y=.03); put('floe_03', -100, 24, 130, 1.1, y=.03)
wall('serac_01', 2, 317, 3); wall('column', 2, 283, 7, s=1.0); wall('column', 2, 72, 10); wall('serac_02', 2, 84, 6, s=1.2); wall('curtain_02', 2, 162, 6, s=1.2); wall('column', 2, 214, 7, s=.9); wall('curtain_01', 2, 238, 5, s=1.1); wall('hump', 2, 262, 8, s=1.2); wall('serac_02', 2, 122, 6)
for b, d, v in ((225, 48, 2), (120, 50, 1), (90, 44, 2), (285, 40, 2), (160, 40, 2), (30, 40, 2)):
    ice(2, b, d, v)
ring('shards', 2, 40, 61, turn=30); ring('shards', 2, 250, 63, turn=10); put('tracks', -150, 34, 60, 1.2, dy=.03)


TARGET = {(1, 2): 36}  # width of the rock where the door stands


def door(a, b, k0, h=1.0, lights=(), span=14):
    """blocks of ice at the mouth of the passage from room a to b, k0 studs from a's centre, as wide as the rock there"""
    ax, az, bx, bz = R[a]['x'], R[a]['z'], R[b]['x'], R[b]['z']; L = math.hypot(bx - ax, bz - az); ux, uz = (bx - ax) / L, (bz - az) / L; best = None
    for k in range(k0 - span, k0 + span + 1):
        x, z = ax + ux * k, az + uz * k; lo = hi = 0; ok = {t for t in range(-26, 27) if (q := cell(x - uz * t, z + ux * t)) and q[1] - q[0] > 9}
        while lo - 1 in ok: lo -= 1
        while hi + 1 in ok: hi += 1
        if 0 in ok and (best is None or abs(hi - lo - TARGET[a, b]) + 2 * abs(lo + hi) < best[0]):
            best = (abs(hi - lo - TARGET[a, b]) + 2 * abs(lo + hi), x, z, (lo + hi) / 2, hi - lo)
    _, x, z, m, w = best; c = cell(x, z); m = max(-.8, min(.8, m)); s = [num(max(1.02, min(1.35, w / 36))), 1, num(max(.8, min(1.14, (c[1] - c[0]) / 22)) * h)]
    print(f'  door {a}-{b} at {x:.0f},{z:.0f}: width {w}, off {m}, height {c[1] - c[0]:.0f}, {s}')
    put('door', x - uz * m, z + ux * m, math.degrees(math.atan2(-ux, -uz)) + (180 if False else 0), s, lights, y=c[0])


door(1, 2, 58, lights=[((0, -7, 12), DEEP, 34, 1.4)])

# 1 the way in: the trappers' camp, the Mouth of Icicles ---------------------------------------------------------------
ring('camp', 1, 316, 35, turn=6, s=1.15, lights=[((-2.6, -7.2, 3.4), WARM, 40, 2.6), ((3.5, -4, 4.6), WARM, 26, 1.4)])
put('fangs', -288, 0, 90, y=0, lights=[((0, -9, 14), DEEP, 38, 1.5)])
wall('serac_01', 1, 42, 5); wall('curtain_02', 1, 75, 5); wall('column', 1, 105, 6, s=.8); wall('curtain_01', 1, 256, 5); wall('column', 1, 285, 5, s=.8); put('serac_02', -212, 33, -130, .8)
for b in (62, 92, 118, 150, 210, 238, 268, 296, 318, 336):
    wall('bankdrift', 1, b, 4, turn=(b % 3 - 1) * 8, s=[1, 1, .8 + b % 4 * .12])
ice(1, 60, 30, 1, .9); ice(1, 250, 28, 1, .9); ice(1, 300, 14, 2); ice(1, 120, 36, 2)
put('tracks', -240, 3, 90, 1.2, dy=.03); put('tracks', -212, -2, 80, 1.2, dy=.03); ring('shards', 1, 40, 38)

# 3 the Harpies' Chimney ----------------------------------------------------------------------------------------------
HX, HZ = 90.5, 106.7
put('shaft', HX, HZ, 0, 1, [((6, -4, -20), SKY, 40, 3.0), ((-10, 6, -34), SKY, 40, 2.6), ((-14, 20, -30), SKY, 40, 1.8)], y=57)
put('needles', 90, 99, toward(90, 99, -45, 42), 1.1, y=11.4); put('rift', 101, 113.8, toward(101, 113.8, 30, 69), 1, y=11); ring('stone', 3, 22, 59, s=[.9, .7, .42]); ring('stone', 3, 33, 60, s=[1, .7, .36])
ring('roost', 3, 235, 64.5, turn=2, s=1.15, lights=[((9, -11, 14), WARM, 40, 2.6)])  # R09: the other side of the hall
ring('bivouac', 3, 4, 68, turn=6, s=1.1, lights=[((-5.4, -8.4, 14), WARM, 40, 3.0)])
ring('crag', 3, 58, 64, turn=0, s=1.1); ring('crag', 3, 170, 64, s=1.0)
wall('stone', 3, 77, 5); wall('column', 3, 88, 6); wall('curtain_02', 3, 112, 5, s=1.2); wall('column', 3, 130, 6); wall('stone', 3, 150, 5, s=[1.2, 1, .7]); wall('stone', 3, 294, 4, s=1.1); wall('column', 3, 18, 5, s=.9)
for b, d, v in ((0, 40, 2), (130, 44, 1), (300, 42, 1), (180, 40, 2), (75, 46, 2)):
    ice(3, b, d, v)
put('floe_01', 20, 60, 10, 1.1, dy=.03); ring('shards', 3, 50, 67, turn=60); put('bones', 44, 128, 30, 1.2); put('tracks', -14, 52, 60, 1.2, dy=.03)

# 4 the Yeti King's Den -----------------------------------------------------------------------------------------------
put('throne', 241, -19, toward(241, -19, 120, 0), 1.12, [((-8, -8.5, 5), WARM, 38, 2.2), ((3, 2, 18), TEAL, 30, 1.4)], y=4)
put('mammoth', 227, 34, toward(227, 34, 150, -10), 1.0, [((-5, -20, 15), LAMP, 40, 1.9), ((18, -8, 3.4), WARM, 20, 1.6)], y=3.6)
ring('boatden', 4, 177.5, 63, turn=-4, s=1.05, lights=[((6, -12, 9), WARM, 40, 2.6)])  # R09: opposite the throne, the king's young
put('tracks', 129, -14, 82, .6, dy=.03)
ring('furbed', 4, 283, 60, s=1.3); ring('furbed', 4, 120, 60, turn=40, s=1.1); ring('bones', 4, 296, 56, s=1.2); ring('bones', 4, 18, 57, turn=50, s=1.2)
wall('serac_01', 4, 330, 3); wall('serac_02', 4, 262, 6); wall('column', 4, 296, 4, s=.9); wall('curtain_01', 4, 246, 5, s=1.1); wall('column', 4, 68, 5, s=.9); wall('hump', 4, 82, 6); wall('curtain_02', 4, 103, 4, s=1.1)
for b, d, v in ((340, 42, 1), (280, 42, 1), (138, 46, 2), (15, 40, 2)):
    ice(4, b, d, v)
put('floe_02', 205, 17, 140, 1.1, dy=-.05); put('tracks', 140, 6, 100, 1.3, dy=.03); put('tracks', 201, -14, -100, 1.1, dy=-.05); ring('shards', 4, 62, 56)

# 5 the Wolf Den ------------------------------------------------------------------------------------------------------
ring('packden', 5, 268, 63, s=1, lights=[((-15, -3, 6.5), WARM, 30, 2.4), ((15, -15, 18), TEAL, 30, 1.6)])  # the one great den; the others are low dens of rock
ring('burrow_02', 5, 3, 57, s=1.0, turn=-8); ring('burrow_02', 5, 205, 57, s=[1.25, 1.1, .85], turn=-34); ring('burrow_02', 5, 143, 54, s=[.95, 1.05, 1.1], turn=-12, lights=[((0, -9, 8), DEEP, 34, 1.3)]); ring('hump', 5, 332, 57, s=[1, 1, .7])
wall('stone', 5, 311, 2, turn=6, s=[.8, .7, .5]); wall('serac_02', 5, 226, 2, turn=-5, s=[1.0, .75, .95]); wall('column', 5, 345, 4, s=.8, lights=[((0, -9, 10), DEEP, 34, 1.2)]); wall('curtain_01', 5, 170, 6, s=[.8, 1, 1]); wall('column', 5, 120, 5, s=.8); wall('curtain_02', 5, 58, 3, s=.9)
for b, d, v in ((0, 36, 2), (116, 33, 2), (180, 38, 2), (222, 38, 2), (318, 36, 2)):
    ice(5, b, d, v)
ring('furbed', 5, 285, 49.5 + 6, s=.9); ring('bones', 5, 222, 50.5, s=1.1); ring('bones', 5, 330, 50, s=1.0, turn=80); put('floe_03', 26, -112, 110, 1, dy=.03); ring('shards', 5, 250, 51)

for k in ('lake', 'brook', 'pond', 'path'):
    put('ground_' + k, 0, 0, y=-.1 if k == 'lake' else 0, fine=True)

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
