"""Places the models in the Cultist Barrow -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
OUT = []
FINE = {'sledge', 'trestle', 'digging', 'charms', 'urns', 'floor', 'roots', 'reeds', 'drape', 'cages', 'tomb', 'boat_02'}
PAINT = {k: [v['kolor'], v['material']] for k, v in json.load(open(os.path.join(HERE, '../skaly/palety.json')))['palety']['granat'].items()}
PAINT['skala'][0], PAINT['ciemna'][0], PAINT['nalot'][0] = '#5C606C', '#2C2D38', '#777B87'
VIOLET, WARM, COLD, GHOUL = '#A45CFF', '#FFB35C', '#9FB4E8', '#B8D070'


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    return (F[j][i], C[j][i]) if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False else None


def roof(x, z, e=6):
    return max([q[1] for q in (cell(x + a, z + b) for a in (-e, 0, e) for b in (-e, 0, e)) if q] or [20])


def low(x, z, e=4):
    """the lowest ceiling over a spread of e studs: what hangs there is seen to come out of the rock"""
    return min(q[1] for q in (cell(x + a, z + b) for a in (-e, 0, e) for b in (-e, 0, e)) if q)


def put(glb, x, z, rot=0, s=1, lights=(), y=None, hang=False):
    rock = glb.startswith('rock_'); name = glb if glb[-1].isdigit() else glb + '_01'
    c = cell(x, z)
    if y is None:
        y = (low(x, z) if glb == 'charms' else roof(x, z) + 1.5) if hang else c[0] if c else 0
    e = {'glb': f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if rock else f'art/zespol/jaskinie/kurhan/cave_barrow_{name}.glb',
         'p': [round(x, 2), round(y, 2), round(z, 2)], 'rot': round((rot + 180) % 360 - 180, 2), 's': s}
    if rock:
        e['pal'] = 'granat'; e['paint'] = PAINT
    if glb in ('exitgate', 'sign_slab', 'sledge'):  # by the exit portal's own two lights: a darker stone, or it washes out in the game
        e['paint'] = {'stone': ['#484B56', 'Slate']}
    if glb in FINE:
        e['lod'] = 'fine'
    if lights:
        e['lights'] = [{'p': list(p), 'c': c_, 'range': r, 'b': b} for p, c_, r, b in lights]
    OUT.append(e)


def ring(glb, room, b, d, turn=0, s=1, lights=(), y=None, hang=False):
    """at bearing b of a room, d studs from its centre, front to the centre"""
    r = R[room]; a = math.radians(b); x, z = r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d
    if y is None and not hang and room == 5:  # the floor climbs at the den's wall: stand on the floor in front of it
        y = min(0, cell(r['x'] + math.cos(a) * 47, r['z'] + math.sin(a) * 47)[0]) - .1
    put(glb, x, z, math.degrees(math.atan2(-math.cos(a), -math.sin(a))) + turn, s, lights, y, hang)


def gate(t, room, d, s=1):
    """over corridor t where it leaves a room, square to the corridor, d studs from the room's centre"""
    q = D['tunnels'][t - 1]; r = R[room]; e = (q['bx'], q['bz']) if math.hypot(q['ax'] - r['x'], q['az'] - r['z']) < 1 else (q['ax'], q['az'])
    dx, dz = e[0] - r['x'], e[1] - r['z']; L = math.hypot(dx, dz); dx /= L; dz /= L
    put('gate', r['x'] + dx * d, r['z'] + dz * d, math.degrees(math.atan2(-dx, -dz)), s)


FLAME = lambda z, b=1.8, r=36, y=0: [((0, y, z), VIOLET, r, b)]

# 1 the entry: an avenue of standing stones to the first gate, a robber's lantern, the cult's cages -----------------------
gate(1, 1, 45, [1.02, 1, 1.05])
for x, z, g, t, s in ((-232, -28, 'menhirs_02', -8, 1), (-249.5, 28.5, 'menhirs_02', 5, 1.08), (-228, 28, 'menhirs', -5, .92)):
    put(g, x, z, (0 if z < 0 else 180) + t, s)
put('wall', -250, -32, 0, [1.5, 1, .98]); put('wall', -250, 32, 180, [1.5, 1, .98])
put('brazier', -213, 21, -110, 1.1, FLAME(8, 1.7)); put('cages', -216, -25, -30, 1)
# R10: the exit portal stands in the barrow's old dolmen; the slab being painted takes the place of a standing stone at its right, the next one lies at its left
put('exitgate', -284.85, 0, 90, y=0)
put('sign_slab', -267, -28, 42, 1, [((-9, -10, 12), VIOLET, 30, .5)]); put('trestle', -267, -28, 42)
put('sledge', -272.5, 25, 12, 1, [((-5, .5, 10), WARM, 32, 1.0)])
put('drape', -204, 26, -90, [1, 1, 1]); put('drape', -204, -26, -90, [1, 1, 1])

# 2 the rite circle: ribs of the corbelled vault, the hanging bowl, standing stones, the scribes' corner ---------------------
put('floor', R[2]['x'], R[2]['z'], 0, [1.05, 1.05, .8], y=-.04); put('bowl', R[2]['x'], R[2]['z'], 0, [1.1, 1.1, 1], [((0, 0, 7), '#B78CFF', 40, 2.6), ((0, -8, 10), '#B78CFF', 40, 1.6)])
for k in range(8):
    b = 22.5 + 45 * k; ring('rib_02', 2, b, 73.06, y=0)
    if k not in (3,):
        ring('pier', 2, b, 70.5, s=[1.1, .9, .82])
for b in (45, 135, 225, 315):
    ring('wall', 2, b, 64, s=[1.62, 1, .96])
ring('scribe', 2, 315, 62.6, s=[1, .9, 1], lights=[((0, -3, 7), WARM, 40, 1.5)])
ring('menhirs', 2, 222, 60, s=[1, .9, 1.02]); ring('menhirs_02', 2, 135, 60.5, s=[1.05, .9, 1.1]); ring('menhirs', 2, 48, 60, s=[1, .9, .95])
gate(2, 2, 66.5, [1.1, 1, 1]); gate(4, 2, 67.5); gate(1, 2, 67)
ring('drape', 2, 289, 63.5, turn=-14, s=[1, 1, 1.05]); ring('urns', 2, 338, 63, s=1); ring('cages', 2, 119, 59.5, turn=4, s=[.9, .9, .9])  # on the ground, away from the wall's roots

# 3 the burial chamber: walls of niches, the lord of the chamber on his dais by the way on ------------------------------------
for x in (6, 37.5, 69):
    put('niches', x, -88, 0, [1.03, 1, 1.02])
for x in (21.8,):  # an arch of the vault right across the chamber; a second one would cut off the lord's head
    put('rib_03', x, 35.1, 180, y=0); put('rib_03', x, -89.1, 0, y=0)
for x in (37, 68):
    put('niches', x, 34.5, 180, [1.03, 1, 1.02])
put('niches', 101.5, -75, -90, [1.0, 1, 1.02]); put('niches', -26.5, -61, 90, [1.03, 1, 1.02])
put('king_03', -15, -77, 45, 1.12, [((0, -12.5, 7), WARM, 38, 1.7)]); put('offering', -6.5, -68.5, 45, .95)
# 60 studs high in a tall bay of his own (CaveShapes); candle light from below, cold light on his face
put('king_05', 112, -33, -90, [2.25, 1.8, 2.1], [((0, -12.5, 9.5), WARM, 40, 1.3), ((-6, -11, 21), '#C4D0F0', 40, 2.4), ((6, -11, 15), COLD, 40, 1.6)], y=-.2)
put('tomb', 88, -76, -48, .95)
put('king_01', -20, 27, 135, 1.05); put('tomb', -17, 10, 75, .95)
gate(2, 3, 61, [1.3, 1, 1]); put('brazier', 88, 27, -140, 1.05, FLAME(8, .8, 32))
for x, z in ((72, -72),):
    put('charms', x, z, x, [1.3, 1.3, 1.1], hang=True)

# 4 the Altar Hall: the drowned head in the apse, bowl-bearing kings, ribs ---------------------------------------------------
H4 = R[4]
put('head', 270, H4['z'], -90, 1.06, [((10, -22, 2), VIOLET, 30, .7), ((6, -21, 34), '#FFE2BE', 34, .9), ((-11, -24, 19), '#FFE2BE', 38, 2.0)], y=-2.6)
# R09: across from the head his hand, dug out of the wall
put('hand', 129, H4['z'] + .6, 90, 1.12); put('digging', 129, H4['z'] + .6, 90, 1.12)
ring('sledge', 4, 237, 55.5, turn=176, s=.92)  # the stone that stood before it goes out
put('altar', 236.6, H4['z'] + 12, -90, [.95, .85, .72], [((-8, -4.4, 4), WARM, 28, .9)])
for k in range(8):
    b = 22.5 + 45 * k; ring('rib_04', 4, b, 64.3, y=2)
    if k != 4:
        ring('pier', 4, b, 62.5, s=[1.05, .85, 1.03])
ring('king_02', 4, 45, 58.7, s=1.12, lights=FLAME(12, 1.1, 36, -10)); ring('king_02', 4, 315, 58.7, s=1.12)
for b in (45, 90, 135, 270, 315):
    ring('wall', 4, b, 56.8 if b == 135 else 62, s=[1.45, .9, 1.05])
ring('king_01', 4, 90, 56.8, s=1.12); ring('king_01', 4, 270, 56.8, s=1.12)
for b in (78, 102, 282, 258):
    ring('drape', 4, b, 57.5, turn=0, s=[.9, .8, 1.1])
ring('coffin', 4, 335, 56.5, turn=0, s=1); ring('tomb', 4, 135, 55.5, s=[1, .85, 1]); ring('reeds', 4, 26, 61, s=.9)

# 5 the ghouls' den: the old beast in its bay, three breaches in the wall, beds of bones, roots down the walls, a sunken king -------
ring('ribs', 5, 192, 56.5, s=[1.2, 1.15, 1.32], lights=[((-13, -13, 6), GHOUL, 36, 1.0), ((1, -15, 13), '#C9CBE0', 36, 1.2)])
ring('burrow', 5, 323, 54.5, s=[1, 1, 1.02]); ring('burrow', 5, 239, 54, s=[.92, 1, 1], lights=[((0, -4, 7), GHOUL, 34, 1.3)]); ring('burrow', 5, 36, 54, s=[.92, 1, 1])
ring('hoard', 5, 266.5, 52, s=.88); ring('hoard', 5, 126, 52.5, s=1, lights=[((0, -4, 7), GHOUL, 32, 1.1)])
ring('lantern', 5, 293, 51, turn=10, s=1.3, lights=[((-.3, -.6, 3.6), WARM, 36, 2.2)])
for b, d, t, s in ((297, 54, 0, [.9, 1, 1]), (167, 55, 0, [1, 1, 1]), (5, 54, 0, [1.05, 1, 1]), (106, 53, 0, [.8, 1, 1])):
    ring('rootwall', 5, b, d, t, s)
ring('king_04', 5, 146, 54, turn=-14, s=1.15, y=-8.5); ring('urns', 5, 347, 50.5, s=1); gate(4, 5, 48.5, [1.22, 1, 1])
for b, d, t, s in ((221, 35, 0, 1), (291, 35, 140, .95), (130, 24, 200, .8), (15, 27, 290, .9), (252, 11, 25, .85)):
    ring('roots', 5, b, d, turn=t, s=[s * 1.1, s * 1.1, s], y=cell(R[5]['x'] + math.cos(math.radians(b)) * d, R[5]['z'] + math.sin(math.radians(b)) * d)[1] - .4)
for g, b, d, t, s in (('rock_buttress_01', 58, 55, 0, .75), ('rock_column_01', 171, 57, 0, [.95, .95, .62])):
    ring(g, 5, b, d, t, s)

# 6 the flooded crypt: kings to the waist in black water, one grave boat still lit ------------------------------------------------
WATER = -4.4 * 1.0
for b in (62, 118, 202.5, 337.5):
    n = 'king_04' if b == 62 else 'king_01'; k = 1.3 if b in (62, 118) else 1.42
    ring(n, 6, b, 59, turn=16 if b == 62 else 0, s=[k, 1.1, k], y=WATER - (9.2 if n == 'king_01' else 10.4) * k, lights=[((0, -13, 18), COLD, 40, 1.0)] if b == 337.5 else ())
for b in (24, 156):  # between them the sarcophagi of their queens, their feet in the water
    ring('tomb', 6, b, 58.2, turn=-6 if b == 24 else 6, s=1.45, y=WATER - .6, lights=[((0, -5, 7), WARM, 32, 1.3)] if b == 156 else [((0, -5, 9), COLD, 36, 1.1)])
for k in range(8):
    ring('rib_06', 6, 22.5 + 45 * k, 65.76, y=-5)
# the first king: twice the others, at the head of his deep nave; cold light on him from the front, the wall behind him dark
put('king_02', -93.2, 219, 180, [2.5, 1.9, 2.5], [((0, -9.5, 10), VIOLET, 32, .8), ((-2.5, -10, 14.5), '#C4D0F0', 40, 2.2), ((2.5, -8.5, 18), '#C4D0F0', 40, 1.8)], y=-17)
for x, t in ((-108.5, 10), (-78, -10)):  # two lit boats at his feet
    put('boat', x, 208, t, 1.25, [((0, -1, 5), WARM, 34, 1.2)], y=WATER)
ring('boat_02', 6, 43, 55, turn=6, s=[1.25, 1.05, 1.25], y=WATER); ring('boat_02', 6, 138, 55, turn=-8, s=[1.25, 1.05, 1.25], y=WATER)
for b in (0, 180):
    ring('niches', 6, b, 60.5, s=[1.4, .8, .8], y=-7)
gate(5, 6, 57.5, [1.2, 1, 1]); ring('reeds', 6, 232, 54, s=1)
for b, d in ((36, 53), (220, 53)):
    ring('charms', 6, b, d, s=[1.3, 1.3, .8], hang=True)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
import struct
n = t = u = 0; seen = {}; lod = 0
for e in OUT:
    if e['glb'] not in seen:
        b = open(os.path.join(HERE, '../../../..', e['glb']), 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
        seen[e['glb']] = (len(g['meshes']), sum(g['accessors'][p['indices']]['count'] // 3 for m in g['meshes'] for p in m['primitives']))
    a = seen[e['glb']]; n += a[0]; t += a[1]; lod += a[0] if e.get('lod') else 0
per = {}
for e in OUT:
    r = min(R.values(), key=lambda q: math.hypot(e['p'][0] - q['x'], e['p'][2] - q['z']) if q['i'] < 7 else 1e9)['i']; per[r] = per.get(r, 0) + len(e.get('lights', []))
print('without fine', n - lod);print(len(OUT), 'placements,', n, 'meshes (', lod, 'fine ),', t, 'triangles,', len(seen), 'models,', sum(v[1] for v in seen.values()), 'unique; lights', sum(per.values()), dict(sorted(per.items())))
