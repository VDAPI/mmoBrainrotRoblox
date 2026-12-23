"""Places the models in Mosshollow Cave -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
OUT = []
rnd = random.Random(16)


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    return (F[j][i], C[j][i]) if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False else None


def rnum(v):
    return round(v, 2)


def put(glb, x, z, rot, s=1, lights=(), y=None, hang=False):
    rock = glb.startswith('rock_')
    path = f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if rock else f'art/zespol/jaskinie/mchy/cave_moss_{glb}_01.glb'
    c = cell(x, z)
    y = y if y is not None else ((c[1] if hang else c[0]) if c else 0)
    e = {'glb': path, 'p': [rnum(x), rnum(y), rnum(z)], 'rot': rnum((rot + 180) % 360 - 180), 's': s}
    if rock:
        e['pal'] = 'mech'
    if lights:
        e['lights'] = [{'p': list(p), 'c': c_, 'range': r, 'b': b} for p, c_, r, b in lights]
    OUT.append(e)


def ray(room, b, start=0):
    r = R[room]; a = math.radians(b); d = 0
    while True:
        q = cell(r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d)
        if not q or q[1] - q[0] < 6:
            return d
        d += 1


def polar(room, b, d):
    r = R[room]; a = math.radians(b)
    return r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d, math.degrees(math.atan2(-math.cos(a), -math.sin(a)))


def ring(glb, room, b, d=None, inset=0, turn=0, s=1, lights=(), dy=0, hang=False):
    """at bearing b of a room, d studs from its centre (or `inset` from the wall), facing the centre"""
    d = d if d is not None else ray(room, b) - inset
    x, z, rot = polar(room, b, d); c = cell(x, z)
    if hang:
        y = c[1] if c else 0
    else:  # the floor climbs towards the wall: stand on the lowest floor under the front half
        y = min(q[0] for q in (cell(*polar(room, b, d - k)[:2]) for k in (0, 4, 8, 11)) if q)
    put(glb, x, z, rot + turn, s, lights, y + dy, hang)


TEAL, GREEN, WARM, HONEY, PALE, SHAMAN = '#5FE8C8', '#8BE08A', '#FF9A48', '#FFB55A', '#9FE8D0', '#58F08A'


def walls(room, bs, s=1.0, inset=8, tall=1.0):
    for k, b in enumerate(bs):
        ring('wall', room, b, inset=inset + 5, s=[s if k % 2 else -s, s, s * tall])


# 1 entrance ------------------------------------------------------------------------------------------------------
ring('shrooms', 1, 48, inset=15, s=.72, lights=[((-3, -4, 13), TEAL, 36, 1.3)])
ring('rock_column_01', 1, 318, inset=12, s=[1, 1, .74]); ring('rock_boulders_01', 1, 300, inset=9)
put('curtain', -314, 4, 80, [1.1, 1.2, .8], hang=True)

# 2 the Great Grotto ----------------------------------------------------------------------------------------------
put('waterfall', 72, 97, 180 + 40, [1.3, 1.1, 1.12], [((0, -19, 9), TEAL, 40, 1.1), ((0, -3, 31), PALE, 34, 1.3)], y=-1.2)
ring('shrooms', 2, 69, 98, turn=8, s=1.05, lights=[((-5, -5, 17), TEAL, 40, 1.5)])
ring('shrooms', 2, 335, 97, turn=-10, s=[-.8, .8, .85])
ring('shrooms', 2, 139, 99, turn=10, s=[-1, 1, .98])
ring('avenue', 2, 289, 92, s=[.8, .7, .85], lights=[((15, -4, 9), WARM, 40, 2.2)])
ring('shrooms', 2, 232, 98, turn=-10, s=1, lights=[((-5, -5, 17), TEAL, 40, 1.3)])
ring('rock_column_01', 2, 310, 97, s=[2, 2, .98]); ring('rock_column_02', 2, 207, 96, s=[1.4, 1.4, .95])
put('rock_arch_01', 74, 0, 90, [1.7, 1.3, 1.25])
ring('rock_boulders_02', 2, 22, 92, turn=20, s=1.1); ring('rock_boulders_01', 2, 146, 90, turn=70)
walls(2, (156, 218, 250), 1.3, 9)
for b, d, t, k in ((40, 66, 130, 1.15), (165, 62, 30, 1.1), (0, 14, 40, 1)):
    ring('curtain', 2, b, d, turn=t, s=[1.4, 1.5, k], hang=True)
for b, d in ((55, 34), (215, 44)):
    ring('rock_hang_01', 2, b, d, turn=b, s=1.2, hang=True)
for b, d, t, s in ((60, 52, 30, 1.7), (150, 44, 100, 1.7), (250, 48, 60, 1.6), (330, 42, 10, 1.5), (200, 12, 45, 1.2)):
    ring('carpet', 2, b, d, turn=t, s=[s, s, 1])
ring('shrooms', 2, 27, 112, turn=-14, s=.95); ring('shroomlets', 2, 307, 100, s=1.4)

# 3 the bear den ----------------------------------------------------------------------------------------------------
ring('bearden', 3, 194, 57, s=1.0, dy=1, lights=[((-4, -7, 7), HONEY, 36, 2.0)])
ring('shrooms', 3, 345, 58, s=.62, lights=[((-3, -4, 14), TEAL, 34, 1.2)])
ring('rock_column_02', 3, 312, 58, s=[1.1, 1.1, .6]); ring('rock_boulders_02', 3, 285, 52)
walls(3, (20, 262), .9, 6)
for b, d in ((200, 26),):
    ring('curtain', 3, b, d, turn=b, s=[1.1, 1.2, .54], hang=True)
ring('carpet', 3, 30, 14, s=[1.4, 1.4, 1])

# 4 the goblin barracks ---------------------------------------------------------------------------------------------
ring('camp', 4, 129, 57, s=[1.15, 1.05, 1.3], dy=.6, lights=[((0, -7, 5), WARM, 40, 3.2), ((3, -7, 12), HONEY, 30, 1.0)])
ring('camp', 4, 188, 58, s=[-1.05, 1, 1.25], dy=.6, lights=[((0, -7, 5), WARM, 40, 3.0)])
ring('avenue', 4, 72, 53, s=[.72, .6, .75], lights=[((15, -2, 9), WARM, 28, 1.6)])
ring('rock_column_01', 4, 305, 57, s=[1, 1, .6]); None
walls(4, (330,), .9, 6); ring('curtain', 4, 160, 44, turn=20, s=[1.2, 1.2, .5], hang=True); ring('carpet', 4, 300, 22, s=[1.3, 1.3, 1])

# 5 the Queen's nest --------------------------------------------------------------------------------------------------
ring('web', 5, 307, 66, s=[1.35, 1.1, 1.14], lights=[((0, 5, 14), TEAL, 36, 1.7), ((0, -8, 6), '#B6E88A', 34, 1.8), ((-14, -11, 16), PALE, 30, 1.0)])
ring('rock_column_02', 5, 274, 60, s=[1.1, 1.1, .8]); ring('rock_column_01', 5, 338, 60, s=[1.1, 1.1, .8]); ring('rock_boulders_02', 5, 262, 57)
walls(5, (62, 205), .95, 5)
for b, d in ((285, 28), (20, 32), (150, 30)):
    ring('cocoons', 5, b, d, turn=b, s=[1.2, 1.2, .8], hang=True)
ring('carpet', 5, 120, 20, turn=30, s=[1.4, 1.4, 1])

# 6 the spider hall ---------------------------------------------------------------------------------------------------
ring('web', 6, 258, 86, s=1.05, lights=[((0, 5, 14), TEAL, 38, 1.7), ((0, -8, 6), '#B6E88A', 30, 1.5)])
ring('web', 6, 182, 79, s=[-.85, .85, .85], lights=[((0, 5, 14), TEAL, 34, 1.4)])
ring('rock_column_01', 6, 222, 71, s=[1.2, 1.2, .85]); ring('rock_column_02', 6, 295, 71, s=[1.2, 1.2, .85])
walls(6, (318, 22, 150), 1.05, 4)
ring('shrooms', 6, 332, 71, s=.62, lights=[((-3, -4, 14), TEAL, 34, 1.2)])
for b, d, s in ((262, 38, 1.4), (190, 42, 1.3), (330, 40, 1.4)):
    ring('cocoons', 6, b, d, turn=b * 2, s=[s, s, .74], hang=True)
ring('rock_boulders_01', 6, 240, 71); ring('carpet', 6, 60, 26, s=[1.5, 1.4, 1])

# 7 the shamans' shrine -----------------------------------------------------------------------------------------------
ring('shrine', 7, 90, 76, s=1.2, dy=3, lights=[((0, -3, 7), SHAMAN, 40, 2.6), ((0, -8, 14), SHAMAN, 32, 0.8)])
ring('shrooms', 7, 121, 71, s=.72, lights=[((-3, -4, 14), TEAL, 36, 1.2)]); ring('shrooms', 7, 185, 74, s=[-.82, .82, .82], lights=[((-3, -4, 14), GREEN, 36, 1.2)])
ring('rock_column_01', 7, 60, 70, s=[1.3, 1.3, .85]); ring('rock_column_02', 7, 300, 75, s=[1.2, 1.2, .72]); ring('rock_boulders_01', 7, 143, 70)
walls(7, (30, 325, 160, 270), 1.05, 4)
for b, d in ((45, 42), (150, 42), (330, 40)):
    ring('curtain', 7, b, d, turn=b, s=[1.2, 1.3, .8], hang=True)
ring('carpet', 7, 100, 28, s=[1.6, 1.4, 1]); ring('carpet', 7, 240, 30, turn=60, s=[1.4, 1.4, 1])

# 8 the antechamber ---------------------------------------------------------------------------------------------------
for k, x in enumerate((264, 299, 334)):
    for sgn in (-1, 1):
        put('avenue', x, sgn * (25 + 2 * k), 0 if sgn < 0 else 180, [1 if sgn < 0 else -1, 1, 1], [((15, -2, 9), WARM, 38, 1.7)] if k != 1 else ())
walls(8, (50, 310), 1.25, 9)
put('curtain', 300, 0, 90, [1.5, 1.2, .75], hang=True)

for room, spots in ((1, ((0, 20),)), (2, ((30, 40), (100, 45), (170, 45), (240, 45), (310, 45), (0, 0))), (3, ((180, 18),)), (5, ((300, 22), (120, 22))), (6, ((90, 28), (270, 30))), (7, ((80, 30), (200, 38))), (8, ((0, 0),))):
    for k, (b, d) in enumerate(spots):
        ring('stars', room, b, d, turn=k * 70, s=[1.3, 1.3, 1] if room in (2, 8) else [1, 1, .6], hang=True)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
per = {}
for e in OUT:
    r = min(R.values(), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'] if q['i'] < 9 else 1e9)['i']
    per[r] = per.get(r, 0) + len(e.get('lights', []))
print(len(OUT), 'placements; lights per room', dict(sorted(per.items())))
