"""Where everything stands: python3 place.py view.json -> place.json (rooms, bearings and floors from the cave's export)."""
import json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1]))
half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
OUT = []
DEEP = 1.5      # what hangs goes deeper into the rock than the roof's drawn height: the game's voxels are coarser
WARM, HOT, MOON = '#FFB066', '#FF9A4A', '#A9C4FF'
random.seed(12)
PAINT = {'skala': ['#4C566A', 'Slate'], 'ciemna': ['#262C3A', 'Basalt'], 'nalot': ['#66728A', 'Slate']}   # the palette `granat`

FINE = ('garland', 'hang', 'rug', 'runner', 'pit', 'floor', '@rubble_01')


def cell(x, z):
    j, i = int(round((z + half) / st)), int(round((x + half) / st))
    return (F[j][i], C[j][i]) if F[j][i] is not False else None


def floor(x, z, r=0):
    v = [cell(x + r * math.cos(a), z + r * math.sin(a)) for a in range(6)] + [cell(x, z)]
    v = [q[0] for q in v if q]
    return min(v) if v else 0


def put(glb, x, z, rot, y=None, s=1, lights=(), fine=False):
    path = f'art/zespol/jaskinie/skaly/cave_rock_{glb[1:]}.glb' if glb[0] == '@' else f'art/zespol/jaskinie/kryjowka/cave_smugglers_{glb if glb[-1].isdigit() else glb + '_01'}.glb'
    y = floor(x, z) if y is None else y
    e = {'glb': path, 'p': [round(x, 1), round(y, 1), round(z, 1)], 'rot': round((rot + 180) % 360 - 180, 1), 's': s}
    if glb[0] == '@':
        e['paint'] = PAINT
    if lights:
        e['lights'] = [{'p': list(p), 'c': c, 'range': r, 'b': b} for p, c, r, b in lights]
    if fine or glb in FINE:     # hidden at low detail
        e['lod'] = 'fine'
    OUT.append(e)


def pol(room, a, d, glb, turn=0, **k):
    """Polar in a room: bearing a (0 = +x, 90 = +z), distance d; the front looks at the middle, `turn` adds to it."""
    r = D['rooms'][room - 1]
    q = math.radians(a)
    put(glb, r['x'] + d * math.cos(q), r['z'] + d * math.sin(q), math.degrees(math.atan2(-math.cos(q), -math.sin(q))) + turn, **k)


def wall(room, a):
    r = D['rooms'][room - 1]
    q = math.radians(a)
    d = 20
    while True:
        c = cell(r['x'] + d * math.cos(q), r['z'] + d * math.sin(q))
        if not c or c[1] - c[0] < 9:
            return d
        d += 1


def roof(x, z, r):
    """The highest roof (and floor) within r of a point, leaving out the sinkhole."""
    c = [cell(x + r * k / 4 * math.cos(t * math.pi / 6), z + r * k / 4 * math.sin(t * math.pi / 6)) for k in range(5) for t in range(12)]
    c = [v for v in c if v and v[1] < 100]
    return (max(v[1] for v in c), max(v[0] for v in c)) if c else None


def rock(room, a, glb, back=0, turn=0, s=1, y=None):
    d = wall(room, a) + back
    if 'column' in glb:     # its capital goes 2.5 into the roof (the kit's rule)
        r = D['rooms'][room - 1]
        x, z = r['x'] + d * math.cos(math.radians(a)), r['z'] + d * math.sin(math.radians(a))
        y = floor(x, z) if y is None else y
        top = roof(x, z, 9 * s)
        s = [s, s, round(max(.6, min(1.25, (top[0] - y + 2.5) / 40)), 2)]
    pol(room, a, d, '@' + glb, turn, s=s, y=y)


def ceil(room, a, d, glb, turn=0, s=1):
    """Stalactites: their root in the highest point of the roof under their outline (9 x s round the spot), tips over 15."""
    r = D['rooms'][room - 1]
    q = math.radians(a)
    x, z = r['x'] + d * math.cos(q), r['z'] + d * math.sin(q)
    c = roof(x, z, 9 * s)
    if c:
        pol(room, a, d, '@' + glb, turn, s=[s, s, round(max(.45, min(s, (c[0] - c[1] - 15) / 14)), 2)], y=c[0] + DEEP, fine=True)


# ------------------------------------------------------------------ 1 the lookout: exit in the west, the way on at 340
pol(1, -20.3, 39, 'gate', lights=[((-9.8, -5, 13.6), WARM, 32, 1.6), ((13, -6, 9), WARM, 30, 1.5)])
# round the exit portal (R09: instead of the generator's SmugglersDoorway)
put('exitgate', -284.85, 0, 90, y=0, lights=[((-3, -14, 11.5), WARM, 40, 2.6)])
pol(1, 38, 34, 'bell', 20, lights=[((4, 0, 6.4), WARM, 26, 1.3)])
for a, d, m, t in ((92, 41, 'cargo', 0), (262, 38, 'cargo', 10)):
    q = '01' if a < 200 else '02'
    r = D['rooms'][0]
    b = math.radians(a)
    OUT_L = [((4.1, -3.4, 7), WARM, 26, 1.2)] if q == '02' else ()
    path_rot = math.degrees(math.atan2(-math.cos(b), -math.sin(b))) + t
    put('cargo_' + q, r['x'] + d * math.cos(b), r['z'] + d * math.sin(b), path_rot, s=1.15, lights=OUT_L)
pol(1, 340, 14, 'garland', 0, s=[.9, 1, 1])
for a, m, s in ((15, 'buttress_01', .8), (62, 'column_01', .75), (242, 'buttress_01', .8),
                (288, 'boulders_01', 1), (128, 'boulders_01', 1)):
    rock(1, a, m, -2 if 'butt' in m or 'col' in m else -6, 0, s)
for a, d, m in ((40, 26, 'hang_01'), (120, 30, 'hang_01')):
    ceil(1, a, d, m, a, .8)

# ------------------------------------------------------------------ 2 the landing: the basin at 222, passages 339/37/160/273
r2 = D['rooms'][1]
pol(2, 222, 49.5, 'dock', y=0, lights=[((-8.0, -1, 7.2), WARM, 40, 2.4), ((-9.4, 30, 8), WARM, 40, 2.6)])
q = math.radians(222)
rot = math.degrees(math.atan2(-math.cos(q), -math.sin(q)))
base = (r2['x'] + 49.5 * math.cos(q), r2['z'] + 49.5 * math.sin(q))


def off(b, rt, x, y):
    """A point in the axes of a model that stands at b with the turn rt (x right, y back)."""
    c, s = math.cos(math.radians(rt)), math.sin(math.radians(rt))
    return b[0] + c * x - s * y, b[1] - (s * x + c * y)


x, z = off(base, rot, 5.0, 18.5)
put('boat', x, z, rot - 84, y=-1.7, lights=[((3.5, -4, 9), WARM, 40, 2.4)])
x, z = off(base, rot, 22.4, 6.2)
put('crane', x, z, rot - 6, y=.4)
pol(2, 76, 55, 'rack', y=-.4, s=.92, lights=[((-7.5, -5.5, 12), WARM, 34, 1.6)])
for a, d, g, t, s in ((124, 54, 'cargo_01', 0, 1.1),):
    b = math.radians(a)
    put(g, r2['x'] + d * math.cos(b), r2['z'] + d * math.sin(b), math.degrees(math.atan2(-math.cos(b), -math.sin(b))) + t, s=s,
        lights=())
# the lugger under repair: left of the way on to the chief, clear of the core, the passages (273, 339) and the vein
pol(2, 306, 60, 'repair', 5, y=0, s=1.22, lights=[((8, -12.5, 10.5), WARM, 40, 2.6), ((-14, -11, 9), WARM, 36, 2.2)])
pol(2, 100, 14, 'hang')
pol(2, 250, 22, 'garland', 0)
pol(2, 60, 12, 'garland', 14)
for a, m, s in ((140, 'buttress_01', .75), (20, 'column_01', .72), (106, 'buttress_01', .85)):
    rock(2, a, m, 0 if 'butt' in m or 'col' in m else -5, 0, s)
for a, d, m, s in ((250, 66, 'spikes_01', 1), (205, 82, 'buttress_01', .9), (243, 88, 'buttress_01', .9), (196, 74, 'spikes_01', 1.2)):
    pol(2, a, d, '@' + m, 0, s=s)
for a, d, m in ((20, 40, 'hang_01'), (222, 74, 'hang_01'), (232, 58, 'hang_01')):
    ceil(2, a, d, m, a, .7)
pol(2, 200, 34, '@rubble_01', 90)

# ------------------------------------------------------------------ 3 the council hall: passages 217 and 318, the sinkhole at 113


def G(a, g, lights=()):
    r = D['rooms'][2]
    b = math.radians(a)
    put(g, r['x'] + 66 * math.cos(b), r['z'] + 66 * math.sin(b), math.degrees(math.atan2(-math.cos(b), -math.sin(b))), y=0, lights=lights)


G(22, 'gallery_01', [((-1, -10, 13), WARM, 40, 3.4)])
G(170, 'gallery_01', [((-2, -9, 8), WARM, 40, 2.8)])
G(72, 'gallery_02', [((0, -8, 10), WARM, 40, 2.8)])
G(258, 'gallery_02', [((0, -9, 10), WARM, 40, 2.6)])
for a in (22, 72, 170, 258):
    pol(3, a, 0.001, 'bridge', y=0)
r3 = D['rooms'][2]
put('hub', r3['x'], r3['z'], math.degrees(math.atan2(-math.cos(math.radians(22)), -math.sin(math.radians(22)))), y=0, lights=[((1.6, -1.2, 21), WARM, 30, 1.6)])
put('moon', -6.75, 97.2, 0, y=0, lights=[((0, 0, 26), MOON, 40, 2.6)])
pol(3, 32, 68.5, 'bar', y=.2)
pol(3, 10, 65.5, 'table', y=-.3)
pol(3, 164, 66, 'loot')
pol(3, 178, 65, 'table', 180, y=0)
b = math.radians(178)
q = math.degrees(math.atan2(-math.cos(b), -math.sin(b))) + 180
x, z = off((r3['x'] + 65 * math.cos(b), r3['z'] + 65 * math.sin(b)), q, 6.3, .2)
put('ledger', x, z, q + 172, y=3.3)       # W21's secret, read from the hall's side
r = r3
put('floor', r['x'], r['z'], -37, y=floor(r['x'], r['z'], 14))
for a, d, g, s in ((252, 65, 'cargo_02', 1.05), (345, 66, 'cargo_01', 1.2), (135, 62.5, 'cargo_02', 1)):
    b = math.radians(a)
    put(g, r['x'] + d * math.cos(b), r['z'] + d * math.sin(b), math.degrees(math.atan2(-math.cos(b), -math.sin(b))), s=s)
for a, m, s in ((338, 'buttress_01', 1), (100, 'column_01', 1), (142, 'buttress_01', 1), (150, 'column_01', .85), (235, 'column_01', .9), (297, 'column_01', .9), (112, 'spikes_01', 1.3)):
    rock(3, a, m, 0 if 'butt' in m or 'col' in m else -8, 0, s)
for a, d, m in ((40, 50, 'hang_01'), (300, 50, 'hang_01'), (200, 48, 'hang_01'), (10, 30, 'hang_01')):
    ceil(3, a, d, m, a, .9)
for a, d, t in ((113, 46, 0),):
    pol(3, a, d, '@rubble_01', t, s=[1.3, 1.3, .7] if a == 113 else 1)

# ------------------------------------------------------------------ 4 the chief: passages 171 and 138, the alcove at 15
r4 = D['rooms'][3]
pol(4, 15, 52, 'throne', y=0, s=[1.3, 1.2, 1.22], lights=[((0, -3, 11), WARM, 40, 3.0), ((7, 1, 7), HOT, 28, 1.3)])
put('chandelier', r4['x'] - 13, r4['z'] + 1, 0, y=0, lights=[((0, 0, 13), WARM, 40, 2.0)])
pol(4, 62, 55, 'mapwall', lights=[((-5, -6.5, 9), WARM, 28, 1.2)])
pol(4, 327, 53, 'loot')
pol(4, 43, 51.5, 'banners', y=0, s=1.1)
pol(4, 348, 51.5, 'banners', y=0, s=1.1)
pol(4, 199, 52, 'banners', y=0)
pol(4, 228, 54, 'bar', y=.3, lights=[((0, -6, 9), WARM, 36, 2.0)])
pol(3, 338, 70, 'banners', y=0, s=1.35)
pol(3, 140, 65, 'banners', y=0, s=1.2)
pol(4, 290, 51, 'loot', 0, s=.95)
# from the way in (138) to the throne's steps
put('runner', 184.0, -75.0, math.degrees(math.atan2(-77.2, 19.4)))
for a, d, t in ((66, 38, 8), (318, 32, -20)):
    r = r4
    b = math.radians(a)
    put('rug', r['x'] + d * math.cos(b), r['z'] + d * math.sin(b), math.degrees(math.atan2(-math.cos(b), -math.sin(b))) + t)
for a, d, g in ((252, 53, 'cargo_02'),):
    b = math.radians(a)
    put(g, r4['x'] + d * math.cos(b), r4['z'] + d * math.sin(b), math.degrees(math.atan2(-math.cos(b), -math.sin(b))), s=.95)
for a, m, s in ((30, 'column_01', .7), (315, 'buttress_01', .8), (205, 'buttress_01', .75), (100, 'buttress_01', .7)):
    rock(4, a, m, 1, 0, s)
for a, d, m in ((30, 38, 'hang_01'), (260, 36, 'hang_01'), (320, 40, 'hang_01')):
    ceil(4, a, d, m, a, .65)

# ------------------------------------------------------------------ 5 the boars: passage 93, veins 180 and 27
pol(5, 264, 58, 'boarhouse', y=0, s=[1.12, 1.05, 1.08], lights=[((0, -10.5, 7.5), WARM, 40, 2.6)])
put('pit', D['rooms'][4]['x'], D['rooms'][4]['z'], 20, y=0)
for a, d, s in ((315, 52, 1),):
    pol(5, a, d, 'fence', s=s)
pol(5, 140, 55, 'stand', lights=[((-8, -9, 9), WARM, 38, 1.7)])
pol(5, 341, 56, 'stand', s=.92, lights=[((-8, -9, 9), WARM, 38, 1.7)])
# the grandstands (R09): across the pen from the boars' house and beside it
pol(5, 49, 56, 'tribune', y=0, s=[1.1, 1.1, 1.05], lights=[((0, -17, 11), WARM, 40, 2.4)])
pol(5, 199, 56, 'tribune', y=0, lights=[((0, -17, 11), WARM, 40, 2.0)])
r5 = D['rooms'][4]
b = math.radians(330)
pol(5, 5, 21, 'garland', 0)     # along the right side: nothing hangs before the house's skull
pol(5, 90, 16, 'garland', 10)
for a, m, s in ((300, 'column_01', .75), (8, 'buttress_01', .7)):
    rock(5, a, m, 2, 0, s)
for a, d, m in ((40, 40, 'hang_01'), (270, 38, 'hang_01'), (330, 40, 'hang_01')):
    ceil(5, a, d, m, a, .7)

# ------------------------------------------------------------------ timber frames and rock arches where a passage is as wide as they are
for t, d, off_, g, lamp in ((4, 65, -1.2, 'frame', 1), (1, 82, 0, '@arch_01', 0), (4, 231, 0, '@arch_01', 0)):
    t = D['tunnels'][t]
    dx, dz = t['bx'] - t['ax'], t['bz'] - t['az']
    n = math.hypot(dx, dz)
    dx, dz = dx / n, dz / n
    put(g, t['ax'] + dx * d - dz * off_, t['az'] + dz * d + dx * off_, math.degrees(math.atan2(-dx, -dz)), y=0, s=[1.08, 1, 1.12] if g == 'frame' else 1,
        lights=[((10.9, -3, 10), WARM, 26, 1.2)] if lamp and t['w'] > 20 else ())

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
print(len(OUT), 'placed,', sum(len(e.get('lights', [])) for e in OUT), 'lights')
