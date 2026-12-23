"""Places the models in the Cultist Barrow -> place.json: python3 place.py view.json (export: tools/maps/caveview.luau)"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = {r['i']: r for r in D['rooms']}
OUT = []
FINE = {'charms', 'urns', 'floor', 'roots', 'reeds'}
PAINT = {k: [v['kolor'], v['material']] for k, v in json.load(open(os.path.join(HERE, '../skaly/palety.json')))['palety']['granat'].items()}
PAINT['skala'][0], PAINT['ciemna'][0], PAINT['nalot'][0] = '#5C606C', '#2C2D38', '#777B87'
VIOLET, WARM, COLD, GHOUL = '#A45CFF', '#FFB35C', '#9FB4E8', '#B8D070'


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    return (F[j][i], C[j][i]) if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False else None


def roof(x, z, e=6):
    return max([q[1] for q in (cell(x + a, z + b) for a in (-e, 0, e) for b in (-e, 0, e)) if q] or [20])


def put(glb, x, z, rot=0, s=1, lights=(), y=None, hang=False):
    rock = glb.startswith('rock_'); name = glb if glb[-1].isdigit() else glb + '_01'
    c = cell(x, z)
    if y is None:
        y = roof(x, z) if hang else c[0] if c else 0
    e = {'glb': f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if rock else f'art/zespol/jaskinie/kurhan/cave_barrow_{name}.glb',
         'p': [round(x, 2), round(y, 2), round(z, 2)], 'rot': round((rot + 180) % 360 - 180, 2), 's': s}
    if rock:
        e['pal'] = 'granat'; e['paint'] = PAINT
    if glb in FINE:
        e['lod'] = 'fine'
    if lights:
        e['lights'] = [{'p': list(p), 'c': c_, 'range': r, 'b': b} for p, c_, r, b in lights]
    OUT.append(e)


def ring(glb, room, b, d, turn=0, s=1, lights=(), y=None, hang=False):
    """at bearing b of a room, d studs from its centre, front to the centre"""
    r = R[room]; a = math.radians(b); x, z = r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d
    put(glb, x, z, math.degrees(math.atan2(-math.cos(a), -math.sin(a))) + turn, s, lights, y, hang)


def gate(t, room, d, s=1):
    """over corridor t where it leaves a room, square to the corridor, d studs from the room's centre"""
    q = D['tunnels'][t - 1]; r = R[room]; e = (q['bx'], q['bz']) if math.hypot(q['ax'] - r['x'], q['az'] - r['z']) < 1 else (q['ax'], q['az'])
    dx, dz = e[0] - r['x'], e[1] - r['z']; L = math.hypot(dx, dz); dx /= L; dz /= L
    put('gate', r['x'] + dx * d, r['z'] + dz * d, math.degrees(math.atan2(-dx, -dz)), s)


FLAME = lambda z, b=1.8, r=36, y=0: [((0, y, z), VIOLET, r, b)]

# 1 the entry: an avenue of standing stones to the first gate, a robber's lantern, the cult's cages -----------------------
gate(1, 1, 45, [1.02, 1, 1.05])
for x, z, g, t, s in ((-270, -28, 'menhirs', 6, .95), (-232, -28, 'menhirs_02', -8, 1), (-266, 28.5, 'menhirs_02', 5, 1.08), (-228, 28, 'menhirs', -5, .92)):
    put(g, x, z, (0 if z < 0 else 180) + t, s)
put('wall', -250, -34.5, 0, [1.5, 1, .98]); put('wall', -250, 34.5, 180, [1.5, 1, .98])
put('brazier', -213, 21, -110, 1.1, FLAME(8, 1.7)); put('cages', -216, -25, -30, 1)
put('lantern', -287, 19, 120, 1.15, [((-.3, -.6, 3.4), WARM, 30, 1.9)])
put('drape', -204, 26, -90, [1, 1, 1]); put('drape', -204, -26, -90, [1, 1, 1])

# 2 the rite circle: ribs of the corbelled vault, the hanging bowl, standing stones, the scribes' corner ---------------------
put('floor', R[2]['x'], R[2]['z'], 0, [1.05, 1.05, .8], y=-.04); put('bowl', R[2]['x'], R[2]['z'], 0, [1.1, 1.1, 1], [((0, 0, 14), VIOLET, 40, 1.5), ((0, 0, 25), VIOLET, 40, 1.8)])
for k in range(8):
    b = 22.5 + 45 * k; ring('rib_02', 2, b, 73.06, y=0)
    if k not in (3,):
        ring('pier', 2, b, 70.5, s=[1.1, .9, .82])
for b in (45, 135, 225, 315):
    ring('wall', 2, b, 66.5, s=[1.62, 1, .96])
ring('scribe', 2, 315, 62.6, s=[1, .9, 1], lights=[((0, -3, 7), WARM, 40, 2.6)])
ring('menhirs', 2, 222, 60, s=[1, .9, 1.02]); ring('menhirs_02', 2, 135, 60.5, s=[1.05, .9, 1.1]); ring('menhirs', 2, 48, 60, s=[1, .9, .95])
gate(2, 2, 66.5, [1.1, 1, 1]); gate(4, 2, 67.5); gate(1, 2, 67)
ring('drape', 2, 289, 63.5, turn=-14, s=[1, 1, 1.05]); ring('urns', 2, 338, 63, s=1); ring('cages', 2, 236, 62, turn=-6, s=[.9, .9, .9])
for b, d in ((315, 40), (110, 38), (215, 42)):
    ring('charms', 2, b, d, turn=b, s=[1.3, 1.3, 1.05], hang=True)

# 3 the burial chamber: walls of niches, two enthroned kings with candles at their feet ------------------------------------
for x in (6, 37.5, 69):
    put('niches', x, -88, 0, [1.03, 1, 1.02])
for x in (21.8, 53.2):  # two arches of the vault right across the chamber
    put('rib_03', x, 35.1, 180, y=0); put('rib_03', x, -89.1, 0, y=0)
for x in (37, 68):
    put('niches', x, 34.5, 180, [1.03, 1, 1.02])
put('niches', 101.5, -40, -90, [1.05, 1, 1.02]); put('niches', -26.5, -61, 90, [1.03, 1, 1.02])
put('king_03', -15, -77, 45, 1.12, [((0, -12.5, 7), WARM, 38, 1.7)]); put('offering', -6.5, -68.5, 45, .95)
put('king_03', 90, -77, -45, 1.12, [((0, -10, 13), COLD, 34, .9)]); put('tomb', 91.5, -56, -84, .95)
put('king_01', -20, 27, 135, 1.05); put('tomb', -17, 10, 75, .95)
gate(2, 3, 64, [1.1, 1, 1]); put('brazier', 88, 27, -140, 1.05, FLAME(8, 1.6))
for x, z in ((70, -50), (5, -5)):
    put('charms', x, z, x, [1.3, 1.3, 1.1], hang=True)

# 4 the Altar Hall: the drowned head in the apse, bowl-bearing kings, ribs ---------------------------------------------------
H4 = R[4]
put('head', 270, H4['z'], -90, 1.06, [((10, -22, 2), VIOLET, 38, 1.8), ((6, -15, 36), VIOLET, 40, 1.8), ((-13, -25, 21), COLD, 40, 2.1)], y=3.2)
put('altar', 236.6, H4['z'], -90, [.95, .85, .72], [((0, -4.4, 4), WARM, 28, 1.6)])
for k in range(8):
    b = 22.5 + 45 * k; ring('rib_04', 4, b, 64.3, y=2)
    if k != 4:
        ring('pier', 4, b, 62.5, s=[1.05, .85, 1.03])
ring('king_02', 4, 45, 57, s=1.12, lights=FLAME(16, 1.7, 36, -6)); ring('king_02', 4, 315, 57, s=1.12)
for b in (45, 90, 270, 315):
    ring('wall', 4, b, 58.5, s=[1.45, .9, 1.05])
ring('king_01', 4, 90, 56, s=1.12); ring('king_01', 4, 270, 56, s=1.12)
for b in (78, 102, 282, 258):
    ring('drape', 4, b, 57.5, turn=0, s=[.9, .8, 1.1])
ring('coffin', 4, 335, 56.5, turn=0, s=1); ring('tomb', 4, 135, 55.5, s=[1, .85, 1]); ring('reeds', 4, 26, 61, s=.9)

# 5 the ghouls' den: an old beast's ribs, the burst wall, roots ----------------------------------------------------------------
ring('ribs', 5, 193, 57.5, turn=8, s=[1.3, 1, 1.3], lights=[((-4, -5, 7), GHOUL, 40, 2.0)])
ring('burrow', 5, 318, 59, s=[1.15, 1, 1.15]); ring('burrow', 5, 236, 56, s=[1, .9, 1.1], lights=[((0, -4, 7), GHOUL, 34, 1.3)]); ring('burrow', 5, 40, 57, s=[.95, .9, 1])
ring('lantern', 5, 293, 51.5, turn=10, s=1.3, lights=[((-.3, -.6, 3.6), WARM, 36, 2.6)])
ring('urns', 5, 262, 50, s=1.15); gate(4, 5, 53, [1, 1, .9])
for b, d in ((200, 30), (320, 28), (100, 20), (20, 34), (255, 33)):
    ring('roots', 5, b, d, turn=b, s=[1.6, 1.5, .85], hang=True)
for g, b, d, t, s in (('rock_buttress_01', 0, 60, 0, .75), ('rock_boulders_01', 148, 53, 20, .8), ('rock_boulders_02', 275, 57, 70, .85), ('rock_column_01', 168, 56, 0, [.95, .95, .62]), ('rock_column_02', 281, 60, 0, [.9, .9, .62]), ('rock_column_02', 110, 55, 0, [.8, .8, .6])):
    ring(g, 5, b, d, t, s)

# 6 the flooded crypt: kings to the waist in black water, grave boats --------------------------------------------------------------
WATER = -4.4 * 1.0
for b in (22.5, 62, 118, 157.5, 202.5, 337.5):
    ring('king_01', 6, b, 59, s=[1.42, 1.1, 1.42], y=WATER - 9.2 * 1.42, lights=[((0, -13, 18), COLD, 40, 1.2)] if b in (22.5, 180, 157.5) else ())
for k in range(8):
    ring('rib_06', 6, 22.5 + 45 * k, 65.76, y=-5)
put('king_02', -93.3, 237, 180, 1.28, FLAME(17, 2.3, 40, -7), y=-8)
for x, z, rot, l in ((-105, 216, 25, 1), (-80, 219, -40, 0)):
    put('boat', x, z, rot, 1.05, [((0, 0, 4), WARM, 36, 2.2)] if l else (), y=WATER)
ring('boat', 6, 45, 57, turn=6, s=[1.05, .9, 1.05], y=WATER, lights=[((0, 0, 4), WARM, 32, 1.7)]); ring('boat', 6, 138, 57, turn=-8, s=[1.05, .9, 1.05], y=WATER)
for b in (0, 180):
    ring('niches', 6, b, 60.5, s=[1.4, .8, .8], y=-7)
gate(5, 6, 61, [1.03, 1, .85]); ring('reeds', 6, 232, 54, s=1)
for b, d in ((90, 30), (220, 34)):
    ring('charms', 6, b, d, turn=b, s=[1.3, 1.3, .8], hang=True)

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
print(len(OUT), 'placements,', n, 'meshes (', lod, 'fine ),', t, 'triangles,', len(seen), 'models,', sum(v[1] for v in seen.values()), 'unique; lights', sum(per.values()), dict(sorted(per.items())))
