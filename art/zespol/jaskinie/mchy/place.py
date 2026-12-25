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


FINE = {'stars', 'carpet', 'wall'}
PAINT = {k: [v['kolor'], v['material']] for k, v in json.load(open(os.path.join(HERE, '../skaly/palety.json')))['palety']['mech'].items()}
ROOF = {'curtain': (12, 3), 'cocoons': (6, 3), 'rock_hang_01': (9, 9), 'rock_hang_02': (9, 9)}  # half width, half depth of the root

DEEP = 1.5  # R05: every root this much further into the rock (the game draws the ceiling a little higher)


def roof(x, z, rot, s, hw, hd):
    """a hanging model starts at the highest point of the ceiling over its root, so no edge of it hangs free"""
    k = s if isinstance(s, list) else [s] * 3; a = math.radians(rot); c, n = math.cos(a), math.sin(a); top = []
    for u in (-1, -.5, 0, .5, 1):
        for v in (-1, 0, 1):
            X, Z = u * hw * k[0], v * hd * k[1]; q = cell(x + c * X + n * Z, z - n * X + c * Z)
            if q and q[1] < 60:
                top.append(q[1])
    print(f'  hang at {x:.0f},{z:.0f}: ceiling {min(top):.1f}..{max(top):.1f}')
    return max(top)


# R07: stalactites in the colour the vault has in the game (the common rock paint shone out of the dark ceiling)
PAINT_HANG = {'skala': ['#404C48', 'Slate'], 'ciemna': ['#36413E', 'Slate'], 'nalot': ['#33502C', 'Grass']}
SINK = 2  # and deeper: their broken roots showed under the rock


def put(glb, x, z, rot, s=1, lights=(), y=None, hang=False):
    rock = glb.startswith('rock_')
    name = glb if glb[-1].isdigit() else glb + '_01'
    path = f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if rock else f'art/zespol/jaskinie/mchy/cave_moss_{name}.glb'
    if hang and glb in ROOF:
        y = roof(x, z, rot, s, *ROOF[glb]) + DEEP if y is None else y
    c = cell(x, z)
    y = y if y is not None else ((c[1] if hang else c[0]) if c else 0)
    if glb.startswith('rock_column'):  # the capital goes 2.5 into the ceiling
        s = [s[0], s[1], max(.6, min(1.25, rnum((roof(x, z, rot, s, 9, 9) - y + 2.5) / 40)))]
    e = {'glb': path, 'p': [rnum(x), rnum(y), rnum(z)], 'rot': rnum((rot + 180) % 360 - 180), 's': s}
    if rock:
        e['pal'] = 'mech'; e['paint'] = PAINT
        if 'hang' in glb:
            e['paint'] = PAINT_HANG; e['p'][1] = rnum(y + SINK)
    if glb in FINE:  # small ornaments: low graphics leave them out
        e['lod'] = 'fine'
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
        y = None
    else:  # the floor climbs towards the wall: stand on the lowest floor under the front half
        y = min(q[0] for q in (cell(*polar(room, b, d - k)[:2]) for k in (0, 4, 8, 11)) if q)
    put(glb, x, z, rot + turn, s, lights, None if y is None else y + dy, hang)


TEAL, GREEN, WARM, HONEY, PALE, SHAMAN = '#5FE8C8', '#8BE08A', '#FF9A48', '#FFB55A', '#9FE8D0', '#58F08A'


def walls(room, bs, s=1.0, inset=8, tall=1.0):
    for k, b in enumerate(bs):
        ring('wall', room, b, inset=inset + 5, turn=5 if k % 2 else -5, s=[s, s, s * (tall if k % 2 else tall * .9)])


# 1 entrance ------------------------------------------------------------------------------------------------------
ring('shrooms', 1, 48, inset=15, s=.72, lights=[((-3, -7, 12), TEAL, 34, .8)])
ring('rock_column_01', 1, 318, inset=12, s=[1, 1, .74]); ring('rock_boulders_01', 1, 300, inset=9)
put('curtain', -314, 4, 80, [1.1, 1.2, .8], hang=True)

ring('lantern', 1, 22, 46, s=1.2, lights=[((-2.4, -1.5, 6), WARM, 28, 1.6)])

# 2 the Great Grotto ----------------------------------------------------------------------------------------------
put('waterfall', 57, 82, -122, [1.1, 1, 1], [((-22, -25, 16), PALE, 40, 1.1), ((22, -23, 26), PALE, 40, 1.1), ((-3, -21, 6), PALE, 34, 1)], y=-1.2)
ring('shrooms', 2, 84, 96, turn=8, s=.88, lights=[((-5, -8, 15), TEAL, 40, .9)])
ring('shrooms_02', 2, 335, 97, turn=-10, s=[.8, .8, .85])
ring('shrooms_02', 2, 139, 99, turn=10, s=[1, 1, .98])
# the lamp stands off the wall: beside the torch it burnt a disc with a hard rim into the rock (R07)
ring('avenue', 2, 289, 92, s=[.8, .7, .85], lights=[((14, -13, 8), WARM, 40, 1.8)])
ring('shrooms', 2, 237, 98, turn=-10, s=1)
ring('rock_column_01', 2, 310, 97, s=[2, 2, .98])
# R08: the goblins' house in the oldest mushroom, across from the water (a bay with a higher vault: CaveShapes, last in the list). Its light
# is the room's soft lamp of that side, moved before the house and made warm (no more lamps than before)
ring('home', 2, 206, 95, s=[1.2, 1.2, 1.15], lights=[((2, -21, 16), WARM, 40, 1.8)])
put('rock_arch_01', 74, 0, 90, [1.7, 1.3, 1.25])
ring('scouts', 2, 9, 92, turn=8, s=1.15, lights=[((4.2, -4, 5), WARM, 36, 2.4)]); ring('lantern', 2, 104, 86, turn=-20, s=1.2)
put('rock_boulders_02', 25.6, 56.4, 200, .8, y=-1.4); ring('rock_boulders_01', 2, 146, 90, turn=70)
walls(2, (156, 250), 1.3, 9)
for b, d, t, k in ((40, 66, 130, 1.15), (148, 62, 30, 1.1), (0, 14, 40, 1)):
    ring('curtain', 2, b, d, turn=t, s=[1.4, 1.5, k], hang=True)
for b, d in ((55, 34), (256, 46)):  # none before the goblins' house
    ring('rock_hang_01', 2, b, d, turn=b, s=1.2, hang=True)
for b, d, t, s in ((60, 52, 30, 1.7), (150, 44, 100, 1.7), (250, 48, 60, 1.6), (330, 42, 10, 1.5), (200, 12, 45, 1.2)):
    ring('carpet', 2, b, d, turn=t, s=[s, s, 1])

# 3 the bear den ----------------------------------------------------------------------------------------------------
put('bearden', -226, -258.6, -20, [1.25, 1.5, 1.55], [((-2, -13, 7), HONEY, 40, 1.7), ((25, -15, 13), WARM, 38, 1.9)], y=.2)
ring('shrooms_02', 3, 345, 58, s=.62, lights=[((-3, -7, 13), TEAL, 34, .75)])
ring('rock_column_02', 3, 312, 58, s=[1.1, 1.1, .6]); put('rock_boulders_02', -184, -238, 20, .9)
walls(3, (20,), .9, 6)
for b, d in ((200, 26),):
    ring('curtain', 3, b, d, turn=b, s=[1.1, 1.2, .54], hang=True)
ring('carpet', 3, 30, 14, s=[1.4, 1.4, 1])

# 4 the goblin barracks ---------------------------------------------------------------------------------------------
ring('camp', 4, 90, 55, s=[1.5, 1.2, 1.3], dy=.3, lights=[((0, -13, 5), WARM, 40, 3.2), ((-14, -9, 7), HONEY, 34, 1.8), ((14, -9, 7), HONEY, 34, 1.8)])
ring('avenue', 4, 38, 50, s=[.72, .6, .85], lights=[((15, -2, 9), WARM, 28, 1.6)])
ring('scouts', 4, 163, 45, s=1.15, lights=[((4.2, -4, 5), WARM, 30, 1.8)])
ring('rock_column_01', 4, 305, 57, s=[1, 1, .6])
walls(4, (330,), .9, 6); ring('carpet', 4, 300, 22, s=[1.3, 1.3, 1])

# 5 the Queen's nest --------------------------------------------------------------------------------------------------
ring('web', 5, 307, 66, s=[1.35, 1.1, 1.14], lights=[((8, 2, 11), TEAL, 36, .85), ((0, -8, 6), '#B6E88A', 30, 1.2), ((-14, -11, 16), PALE, 30, 1.0)])
ring('rock_column_02', 5, 274, 60, s=[1.1, 1.1, .8]); ring('rock_column_01', 5, 338, 60, s=[1.1, 1.1, .8]); ring('rock_boulders_02', 5, 262, 57)
ring('lantern', 5, 331, 53, turn=10, s=1.2, lights=[((-2.4, -1.5, 6), WARM, 26, 1.5)])
ring('amulet', 5, 300, 52, s=1)
walls(5, (62, 205), .95, 5)
for b, d in ((285, 28), (20, 32), (150, 30)):
    ring('cocoons', 5, b, d, turn=b, s=[1.2, 1.2, .8], hang=True)
ring('carpet', 5, 120, 20, turn=30, s=[1.4, 1.4, 1])

# 6 the spider hall ---------------------------------------------------------------------------------------------------
# the great web straight before the way in: 90 wide, from wall to wall of the bay
ring('web', 6, 269, 60, s=[1.95, 1.2, 1.5], lights=[((7, 2, 11), TEAL, 40, 1), ((-17, 2, 8), TEAL, 34, .55), ((16, 2, 12), TEAL, 34, .8), ((0, -8, 6), '#B6E88A', 28, 1.1)])
ring('web', 6, 184, 80, s=[.8, .8, .8], lights=[((8, 2, 10), TEAL, 34, .7)])
ring('rock_column_01', 6, 219, 71, s=[1.2, 1.2, .85]); ring('rock_column_02', 6, 313, 71, s=[1.2, 1.2, .85])
walls(6, (318,), 1.05, 4)
put('elder', 49, -276, -84, [.95, .95, .8], [((-10, -15, 25), TEAL, 40, 1.4), ((4, -17, 8), GREEN, 40, 1.1)], y=.4)
for b, i, t, s in ((352, 12, 8, 1.1), (205, 9, 0, 1)):  # ferns and boulders at the foot of the walls
    ring('verge', 6, b, inset=i, turn=t, s=s, dy=.6)
put('verge', 51, -242, -88, .85, y=.4)
ring('shrooms_02', 6, 332, 71, s=.62, lights=[((-3, -7, 13), TEAL, 34, .75)])
for b, d, s in ((190, 42, 1.3), (330, 40, 1.4)):
    ring('cocoons', 6, b, d, turn=b * 2, s=[s, s, .74], hang=True)
ring('rock_boulders_01', 6, 227, 71); ring('lantern', 6, 230, 60, turn=-10, s=1.2, lights=[((-2.4, -1.5, 6), WARM, 26, 1.5)]); ring('carpet', 6, 60, 26, s=[1.5, 1.4, 1])

# 7 the shamans' shrine -----------------------------------------------------------------------------------------------
ring('shrine', 7, 90, 76, s=1.2, dy=3, lights=[((0, -3, 7), SHAMAN, 40, 2.6), ((0, -8, 14), SHAMAN, 32, 0.8)])
ring('shrooms', 7, 121, 71, s=.72, lights=[((-3, -7, 13), TEAL, 34, .75)]); ring('shrooms_02', 7, 185, 74, s=.82)
for b in (75, 105):
    ring('bowls', 7, b, 64, s=1.25, lights=[((0, -1.5, 5), WARM, 24, 1.5)])
ring('rock_column_01', 7, 60, 70, s=[1.3, 1.3, .85]); ring('rock_column_02', 7, 300, 75, s=[1.2, 1.2, .72]); ring('rock_boulders_01', 7, 143, 70)
walls(7, (30, 325, 160), 1.05, 4)
for b, d in ((45, 42), (150, 42), (330, 40)):
    ring('curtain', 7, b, d, turn=b, s=[1.2, 1.3, .8], hang=True)
ring('carpet', 7, 100, 28, s=[1.6, 1.4, 1]); ring('carpet', 7, 240, 30, turn=60, s=[1.4, 1.4, 1])

# 8 the antechamber ---------------------------------------------------------------------------------------------------
# R06: the guard stands along the walls, the way from the tunnel to the gate (z = 0) and both sides of it are free
for k, b in enumerate((49, 88, 127, 233, 272, 311)):
    ring('avenue', 8, b, min(64, ray(8, b) - 9), s=1, lights=[((15.6, -5, 9), WARM, 38, 1.5)])
walls(8, (68, 252), 1.25, 9)
put('curtain', 296, 40, 70, [1.5, 1.2, .75], hang=True)

# the soft light over the middle of a room is one number for the whole cave (cave_models.py FILL): it is lowered for the spider hall (its
# floor burnt out), the other rooms get the difference back here
for i in (1, 2, 3, 4, 5, 7, 8):
    r = R[i]; great = r['r'] >= 70 and i != 6
    for k in range(3 if great else 1):
        if i == 2 and k == 1:
            continue  # it lights the goblins' house
        # R07: in the grotto they stand between the game's three fill lamps (same angles as here), the middle of its floor was black
        a = (k + (.5 if i == 2 else 1)) * 2 * math.pi / 3; d = r['r'] * .5 if great else 0; x, z = r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d
        OUT.append({'p': [rnum(x), rnum(cell(x, z)[0] + (13 if i == 2 else 18)), rnum(z)], 'lights': [{'p': [0, 0, 0], 'c': '#A4D5CB', 'range': 40, 'b': .5 if great and i != 2 else .6}]})

for room, spots in ((1, ((0, 20),)), (2, ((30, 40), (100, 45), (170, 45), (250, 45), (0, 0))), (3, ((180, 18),)), (5, ((300, 22), (120, 22))), (6, ((90, 28), (270, 30))), (7, ((80, 30), (200, 38))), (8, ((0, 0),))):
    for k, (b, d) in enumerate(spots):
        ring('stars', room, b, d, turn=k * 70, s=[1.3, 1.3, 1] if room in (2, 8) else [1, 1, .6], hang=True)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
per = {}
for e in OUT:
    r = min(R.values(), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) - q['r'] if q['i'] < 9 else 1e9)['i']
    per[r] = per.get(r, 0) + len(e.get('lights', []))
print(len(OUT), 'placements; lights per room', dict(sorted(per.items())))
