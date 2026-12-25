"""Places the models in the Abandoned Mine: python3 place.py view.json -> place.json; python3 place.py view.json lines -> lines.json
(the ways of the rails, read by build.py). Export of the view: tools/maps/caveview.luau"""
import heapq, json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(sys.argv[1])); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']; n = len(F)
R = {r['i']: r for r in D['rooms']}
cell = lambda x, z: (int(round((x + half) / st)), int(round((z + half) / st)))


def floor(x, z):
    i, j = cell(x, z); v = F[j][i]; return None if v is False else v


BASE = {i: floor(R[i]['x'], R[i]['z']) for i in range(1, 6)}


def ground(x, z, up=1.2):
    """the floor to stand on: at most `up` over the room's (the foot of the wall rises)"""
    b = BASE[min(range(1, 6), key=lambda i: math.hypot(x - R[i]['x'], z - R[i]['z']) - R[i]['r'])]; v = floor(x, z); return b if v is None else min(v, b + up)


def way(pts):
    """the middle of the open floor from point to point, smoothed"""
    wall = [[0 if F[j][i] is False or C[j][i] - F[j][i] < 11 else 99 for i in range(n)] for j in range(n)]
    for _ in range(9):
        wall = [[min(wall[j][i], 1 + min(wall[j - 1][i], wall[j + 1][i], wall[j][i - 1], wall[j][i + 1])) if 0 < i < n - 1 and 0 < j < n - 1 else 0 for i in range(n)] for j in range(n)]
    out = []
    for a, b in zip(pts, pts[1:]):
        s, e = cell(*a), cell(*b); best = {s: 0}; prev = {}; q = [(0, s)]
        while q:
            c, p = heapq.heappop(q)
            if p == e: break
            if c > best[p]: continue
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    t = (p[0] + di, p[1] + dj)
                    if t == p or not wall[t[1]][t[0]]: continue
                    k = c + math.hypot(di, dj) * (1 + 6 / wall[t[1]][t[0]] ** 1.5)
                    if k < best.get(t, 1e9): best[t] = k; prev[t] = p; heapq.heappush(q, (k, t))
        L = [e]
        while L[-1] != s: L.append(prev[L[-1]])
        L = [(-half + i * st, -half + j * st) for i, j in reversed(L)]; out += L if not out else L[1:]
    for _ in range(30):
        out = [out[0]] + [tuple((out[i - 1][k] + 2 * out[i][k] + out[i + 1][k]) / 4 for k in (0, 1)) for i in range(1, len(out) - 1)] + [out[-1]]
    out = out[::4] + ([out[-1]] if (len(out) - 1) % 4 else [])
    return lay(out)


def lay(out):
    """the rails on the floor: half way between the floor there and the lowest beside it (the slopes swallowed them in the game)"""
    return [[round(p[0], 2), round((min(v for v in (floor(p[0] + a, p[1] + b) for a in (-2, 0, 2) for b in (-2, 0, 2)) if v is not None) + floor(*p)) / 2, 2), round(p[1], 2)] for p in out]


def mill():
    """from the way in of the Chief's Hall to the ore mill: the buffer stop stands beside it, just outside the fighting floor"""
    P = [(118.5, 73.6), (124, 65), (128, 55), (134, 47.5), (140.5, 40.5), (146.5, 34), (152.4, 26.6)]
    P = [tuple(P[i][k] + (P[i + 1][k] - P[i][k]) * j / 4 for k in (0, 1)) for i in range(len(P) - 1) for j in range(4)] + [P[-1]]
    for _ in range(12): P = [P[0]] + [tuple((P[i - 1][k] + 2 * P[i][k] + P[i + 1][k]) / 4 for k in (0, 1)) for i in range(1, len(P) - 1)] + [P[-1]]
    return lay(P[::2])


HALL = (R[2]['x'], R[2]['z'])
if sys.argv[2:] == ['lines']:
    a = math.radians
    L = {1: {'pts': way([(-262, 0), (-250, 0), (HALL[0] - 10.4, HALL[1] + 2.7)])}, 2: {'pts': way([(HALL[0] + 8, HALL[1] + 6.6), (-14, 56), (22, 76), (60, 76), (110, 76.5)]) + mill()},
         3: {'pts': way([(HALL[0] + 10, HALL[1] - 3.2), (18, -78), (47, -106), (54.2, -122), (54.2, -134)])}, 4: {'pts': way([(HALL[0] + 10.4, HALL[1] + .8), (-76, -25)])}}
    def seam(b0, b1, h0, h1, k=9):
        """points on the rock of the Chief's Hall from bearing b0, height h0 to b1, h1, and the way into the rock there"""
        pts, out = [], []
        for q in range(k):
            t = q / (k - 1); b = a(b0 + (b1 - b0) * t); c, s = math.cos(b), math.sin(b); y = BASE[4] + h0 + (h1 - h0) * t; d = R[4]['core'] - 4
            while True:
                i, j = cell(R[4]['x'] + c * d, R[4]['z'] + s * d)
                if F[j][i] is False or C[j][i] < y + .5 or F[j][i] > y + .5: break
                d += .25
            pts.append([round(R[4]['x'] + c * d, 2), round(y, 2), round(R[4]['z'] + s * d, 2)]); out.append([round(c, 3), round(s, 3)])
        for _ in range(2):
            pts = [pts[0]] + [[round((pts[i - 1][k] + 2 * pts[i][k] + pts[i + 1][k]) / 4, 2) for k in range(3)] for i in range(1, len(pts) - 1)] + [pts[-1]]
        return {'pts': pts, 'out': out}
    for p in L[3]['pts'][-3:]: p[1] = max(p[1], -8.25)  # over the sill of the torn bulkhead
    L['veins'] = {1: seam(328, 315, 1, 21, 10), 2: seam(25, 42, 1, 16, 10)}
    json.dump(L, open(os.path.join(HERE, 'lines.json'), 'w')); print({k: len(v['pts']) for k, v in L.items() if k != 'veins'}); sys.exit()

LINES = json.load(open(os.path.join(HERE, 'lines.json')))
PAL = {'skala': ['#58575C', 'Slate'], 'ciemna': ['#2B2A2E', 'Basalt'], 'nalot': ['#7D7A78', 'Slate']}
FINE = {'rock_hang_01', 'rock_rubble_01', 'supplies', 'pipes', 'orepile', 'wagon_02', 'rack'}  # low graphics leave them out
WARM, DAY, FIRE, MITH = '#FFB35C', '#C4D8E4', '#FF8A3A', '#9FD0F0'
OUT = []
W, E, N, S = 90, -90, 0, 180  # rot of a model standing at that wall, facing the room (W = the wall with the smallest x)


def cribs(room, *bs):
    """chocks at bearings bs, just outside the fighting floor, each as high as the roof there"""
    r = R[room]; d = (r['core'] or 37) + 7.2
    for b in bs:
        a = math.radians(b); x, z = r['x'] + math.cos(a) * d, r['z'] + math.sin(a) * d; i, j = cell(x, z); f = ground(x, z); top = min(v for v in (C[j + q][i + p] for p in (-1, 0, 1) for q in (-1, 0, 1)) if v is not False)
        h = min(top, f + 60) - f + 5; big = h > 34; put('crib' if big else 'crib_02', x, z, -b + 90 + (b % 7 - 3) * 3, [1, 1, round(h / (42.5 if big else 27), 2)], y=f)


def put(glb, x, z, rot=0, s=1, lights=(), y=None, fine=None):
    kit = glb.startswith('rock_'); name = glb if glb[-1].isdigit() else glb + '_01'
    e = {'glb': f'art/zespol/jaskinie/skaly/cave_{glb}.glb' if kit else f'art/zespol/jaskinie/kopalnia/cave_mine_{name}.glb',
         'p': [round(x, 2), round(ground(x, z, 4 if glb in ('supplies', 'wagon', 'wagon_02', 'orepile', 'lamppost') else 1.2) if y is None else y, 2), round(z, 2)], 'rot': round((rot + 180) % 360 - 180, 2), 's': s}
    if kit: e['paint'] = PAL
    if (glb in FINE if fine is None else fine) and not lights: e['lod'] = 'fine'
    if lights: e['lights'] = [{'p': list(p), 'c': c, 'range': r, 'b': b} for p, c, r, b in lights]
    OUT.append(e)


def ring(glb, room, b, d, turn=0, s=1, lights=(), y=None, side=0, fine=None):
    """at bearing b of a room, d studs from its centre (`side` studs along the wall), facing the centre"""
    a = math.radians(b); r = R[room]; c, m = math.cos(a), math.sin(a)
    put(glb, r['x'] + c * d - m * side, r['z'] + m * d + c * side, math.degrees(math.atan2(-c, -m)) + turn, s, lights, y, fine)


def mouth(room, t, d, s=1, lights=(), glb='gateway'):
    """a frame round the passage t (1..5 of the plan), d studs from the room's centre, square to it, facing the room"""
    t = D['tunnels'][t - 1]; r = R[room]; a, b = (t['ax'], t['az']), (t['bx'], t['bz'])
    if math.hypot(a[0] - r['x'], a[1] - r['z']) > 3: a, b = b, a
    L = math.hypot(b[0] - a[0], b[1] - a[1]); dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    if d is None:  # where the rock closes in at both sides, 12 studs off the way
        shut = lambda q, k: (lambda i, j: F[j][i] is False or C[j][i] - F[j][i] < 15)(*cell(a[0] + dx * q - dz * k, a[1] + dz * q + dx * k)); d = r['core'] + 4
        while not (shut(d, 12) and shut(d, -12)) and d < r['core'] + 34: d += .5
        d -= .6
    x, z = a[0] + dx * d, a[1] + dz * d
    k = max(1, t['w'] / 18.6); put(glb, x, z, math.degrees(math.atan2(-dx, -dz)), [round(k, 2), 1, s if isinstance(s, (int, float)) else s[2]], lights, max(v for v in (floor(x + a, z + b) for a in (-6, 0, 6) for b in (-6, 0, 6)) if v is not None) if glb == 'gateway' else floor(x, z))


def bay(glb, a, b, y=0, flip=False, s=1):
    """a bay of the high line from a to b (x, z), its front to the right of the way (flip: to the left)"""
    if flip: a, b = b, a
    put(glb, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0])), s, y=y)


def rail(back):
    """a place on the rails to the ore mill, `back` studs before their end: x, z, the turn of a model whose x runs along them, y"""
    P = LINES['2']['pts'][::-1]; i = 0
    while back > (L := math.dist(P[i], P[i + 1])): back -= L; i += 1
    (x, y, z), (u, v, w) = P[i], P[i + 1]; t = back / L; return x + (u - x) * t, z + (w - z) * t, math.degrees(math.atan2(-(z - w), x - u)), y + (v - y) * t


# 1 the Pithead ----------------------------------------------------------------------------------------------------
mouth(1, 1, 46.3, 1, [((0, -12, 17), WARM, 46, 2.6)], 'tipple')
# 2 the Lift Hall ---------------------------------------------------------------------------------------------------
put('turntable', *HALL, 20)
put('headframe', -59, -23, E, 1, [((0, -8, 12), WARM, 36, 2.4), ((0, 6, 46), DAY, 60, 6)], y=0)
put('shaftlight', -55.35, -22.95, 4, 1, y=0)
put('winder', -98, 28, 139, 1, [((-4, -9, 20), WARM, 34, 1.8)], y=0)
PTS = [(-66.6, -36.5), (-82.4, -69.2), (-100.6, -82.3), (-120.5, -87.6)]
bay('trestle_02', PTS[1], PTS[0], s=[1.18, 1, 1]); [bay('trestle', b, a, s=[1.06, 1, 1]) for a, b in zip(PTS[1:], PTS[2:])]
bay('trestle_03', (-140.6, -85.4), PTS[-1])

# 2, the walls: old workings, chocks of logs, rock ribs
ring('adit', 2, 112, 57, s=1.1); ring('gallery', 2, 205.5, 58.3, lights=[((-2, 3, 23), WARM, 38, 2.2)], y=0); put('adit', -85.2, -84.2, -35.6, 1, [((-3, -4, 27), WARM, 40, 2.6)], y=0)
ring('orepile', 2, 86, 57, s=1.1, fine=False); ring('wagon_02', 2, 130, 56, turn=20)
mouth(2, 1, 54.2); mouth(2, 2, 66); mouth(2, 5, None)
cribs(2, 132, 256)
for b, g, s in ((143, 'rock_buttress_02', 1.2), (75, 'rock_buttress_01', 1.2), (12, 'rock_buttress_02', 1.0), (276, 'rock_buttress_01', 1.25)): ring(g, 2, b, 65, s=s)
put('wagon', -106, -83.75, -15, 1, y=19.35)
# 1
ring('orepile', 1, 88, 45, s=1.2); ring('supplies', 1, 42, 45, s=1.1); ring('wagon_02', 1, 252, 40, turn=25); ring('lamppost', 1, 128, 36, s=1.15, lights=[((0, -4.2, 9), WARM, 40, 2.6)]); ring('wagon', 1, 118, 42, turn=78); ring('wagon', 1, 107, 41, turn=95)
ring('adit', 1, 292, 46, s=[1, 1, .95]); ring('tent', 1, 222, 42, s=.9)
cribs(1, 62, 270)
for b, g in ((150, 'rock_buttress_01'), (205, 'rock_buttress_01'), (318, 'rock_buttress_02')): ring(g, 1, b, 52, s=1.05)
# 3 the Camp in the Pump Chamber
put('pump', 58.6, 112.9, -128, 1.16, [((0, -11, 7), FIRE, 40, 1.7), ((0, -18, 18), WARM, 42, 1.4)], y=-4.7)
mouth(3, 2, 57); mouth(3, 4, None); mouth(3, 3, None)
for x, z, t, s in ((-9, 145, 155, 1.1), (11, 150, 180, 1.2), (30, 143, 212, 1.1)): put('tent', x, z, t, s)
put('firepit', 10, 133.5, 180, 1.15, [((0, 0, 7.5), FIRE, 46, 3.6)])
ring('pipes', 3, 335, 65); ring('orepile', 3, 140, 60); ring('supplies', 3, 125, 62, fine=False)
ring('wagon', 3, 195, 57, turn=80); ring('supplies', 3, 248, 62, s=1.1); ring('lamppost', 3, 187, 55, s=1.15, lights=[((0, -4.2, 9), WARM, 40, 2.6)])
cribs(3, 326, 157)
for b, g in ((185, 'rock_buttress_01'), (302, 'rock_buttress_01'), (245, 'rock_buttress_02')): ring(g, 3, b, 68, s=1.05)
# 4 the Chief's Hall
put('office', 218, 71.5, E, 1, [((-2, -5, 10), WARM, 36, 2.4), ((0, -18, 20), WARM, 40, 1.8)], y=-4.9)
for i, v in LINES['veins'].items():
    (x, y, z), (c, q) = v['pts'][4], v['out'][4]; put(f'vein_{i}', 0, 0, 0, y=0, lights=[((x - c * 8, -z + q * 8, y), MITH, 30, 1.1)] if i == '2' else ())  # five lights to a hall: the other seam glows by itself, the lamp went to the loading stage
ring('loader', 4, 230, 57.6, y=-8, lights=[((0, -12, 17), WARM, 40, 2.2)])
ring('stamps', 4, 299, 58, turn=0, s=1.05, lights=[((-6, -15, 26), DAY, 46, 3.4)], y=-8)
put('airshaft', 156.6, 35.1, 12, [.98, .98, 1.02], y=-8); put('airshaft', -153.9, -83.7, 0, [.58, .58, 1.12], y=0)
mouth(4, 3, None); ring('orepile', 4, 56, 57, s=1.1); ring('adit', 4, 112, 51, s=[1, .6, .84]); x, z, t, y = rail(1.5); put('buffer', x, z, t, [1, 1.12, 1.35], y=round(y, 2)); ring('wagon_02', 4, 135, 52.3); ring('pipes', 4, 228, 56); ring('lamppost', 4, 162, 53, s=1.15); ring('supplies', 4, 67, 57)
cribs(4, 48, 150)
for b, g in ((122, 'rock_buttress_02'), (92, 'rock_buttress_01')): ring(g, 4, b, 62, s=1.1)
# 5 the Kennel
put('bulkhead', 54.2, -136, N, 1, [((-6, 9, 8), FIRE, 50, 4)], y=-8.6)
ring('pens', 5, 349, 58, s=1.2, lights=[((-5, -9, 8), WARM, 34, 2.0)]); ring('pens', 5, 65, 56, s=1.05); ring('pens', 5, 205, 58, s=1.2, lights=[((-5, -9, 8), WARM, 30, 1.6)])
mouth(5, 5, 45.6); mouth(5, 4, None)
ring('orepile', 5, 235, 52, s=.9); ring('supplies', 5, 128, 50)
cribs(5, 28)
for b, g in ((38, 'rock_buttress_01'), (325, 'rock_buttress_02'), (236, 'rock_buttress_01')): ring(g, 5, b, 56, s=.95)
# the backs of the halls, seen on the way out
ring('rack', 1, 156, 46, s=1.15); ring('rack', 3, 254, 60, s=1.1); ring('rack', 4, 200, 54); ring('rack', 5, 142, 51)
# in the passages
for r, t, ds in ((1, 1, (70, 82)), (2, 2, (88, 103)), (3, 3, (88,)), (2, 5, (88, 106)), (3, 4, (84, 100))):
    for d in ds: mouth(r, t, d, glb='props')
# broken stone on the floors (flat, 0.45 high)
for r, b, d, k in ((2, 285, 38, 1.4), (2, 95, 42, 1.3), (2, 192, 38, 1.4), (3, 45, 46, 1.4), (3, 200, 40, 1.4), (3, 300, 44, 1.3), (4, 272, 36, 1.4), (4, 40, 40, 1.3), (4, 130, 38, 1.4), (5, 250, 30, 1.3), (5, 70, 30, 1.3), (1, 330, 32, 1.3)):
    ring('rock_rubble_01', r, b, d, 3 * b, [k, k, .8], y=BASE[r] - .15)
# stone teeth under the roof (their top in the rock)
for r, b, d, k in ((2, 150, 34, 1.3), (2, 60, 38, 1.2), (3, 345, 36, 1.2), (3, 160, 36, 1.1), (4, 100, 32, 1.1), (5, 200, 26, 1.0), (1, 60, 26, 1.0)):
    a = math.radians(b); x, z = R[r]['x'] + math.cos(a) * d, R[r]['z'] + math.sin(a) * d; i, j = cell(x, z); put('rock_hang_01', x, z, b * 7, k, y=max(min(C[j + p][i + q], C[j][i] + 6) for p in range(-5, 6) for q in range(-5, 6) if C[j + p][i + q] is not False) + 3.2 * k)
for i in (k for k in LINES if k != 'veins'): put(f'track_{i}', 0, 0, 0, y=0)

json.dump(OUT, open(os.path.join(HERE, 'place.json'), 'w'), indent=0)
per, mesh, fine, uniq = {}, 0, 0, {}
for e in OUT:
    for l in e.get('lights', []):
        t = math.radians(e['rot']); vx, vz = l['p'][0], -l['p'][1]; x, z = e['p'][0] + math.cos(t) * vx + math.sin(t) * vz, e['p'][2] - math.sin(t) * vx + math.cos(t) * vz
        r = min((q for q in R.values() if q['i'] < 6), key=lambda q: math.hypot(x - q['x'], z - q['z']) - q['r'])['i']; per[r] = per.get(r, 0) + 1
    b = open(os.path.join(HERE, '../../../..', e['glb']), 'rb').read(); j = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
    k = len(j['meshes']); mesh += k; fine += k * (e.get('lod') == 'fine'); uniq[e['glb']] = sum(j['accessors'][p['indices']]['count'] // 3 for m in j['meshes'] for p in m['primitives'])
print(len(OUT), 'placements;', mesh, 'meshes,', fine, 'of them fine; unique', sum(uniq.values()), '; lights', sum(per.values()), dict(sorted(per.items())))
