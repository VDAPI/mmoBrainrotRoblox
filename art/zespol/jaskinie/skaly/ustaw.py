"""Stand the kit in a room: python ustaw.py view.json room palette plan out_place.json  (run from the repo root)
plan: kryjowka | grota below: (rock, bearing, where, scale, extra turn). where: 'wall' = back pressed into the wall,
'by' = between the core and the wall (columns: height made to meet the ceiling), a number = distance from the room's
centre (hang: from the ceiling, rubble: on the floor). What breaks cavespots --check is pushed outwards until it fits."""
import json, math, os, subprocess, sys

VIEW, ROOM, PAL, PLAN, OUT = sys.argv[1:]
D = json.load(open(VIEW)); half, st, F, C = D['half'], D['step'], D['floor'], D['ceiling']
R = next(r for r in D['rooms'] if r['i'] == int(ROOM))
SELF = 'art/zespol/jaskinie/skaly'
PAINT = {k: [v['kolor'], v['material']] for k, v in json.load(open(f'{SELF}/palety.json'))['palety'][PAL].items()}
DEPTH = dict(buttress=12, ledge=8, boulders=10, spikes=10, column=14, arch=10)
PLANS = {
    'kryjowka': [
        ('column_01', 285, 'by', 1.0, 20), ('column_02', 342, 'by', 1.05, 0), ('column_02', 160, 'by', 1.0, 140), ('column_01', 62, 'by', 1.05, 200),
        ('column_01', 105, 'by', 1.15, 80), ('column_02', 252, 'by', 1.0, 60),
        ('buttress_01', 84, 'wall', 1.0, 0), ('buttress_02', 40, 'wall', 1.0, 0), ('buttress_01', 18, 'wall', 0.9, 6), ('buttress_02', 128, 'wall', 1.1, 0),
        ('buttress_01', 182, 'wall', 1.0, -6), ('buttress_02', 299, 'wall', 1.0, 0), ('buttress_01', 270, 'wall', 1.0, 0), ('buttress_02', 200, 'wall', .8, 0),
        ('ledge_01', 72, 'wall', 1.1, 0), ('ledge_01', 146, 'wall', 1.1, 0), ('ledge_01', 5, 'wall', 1.0, 0),
        ('boulders_01', 95, 'by', 1.1, 40), ('boulders_02', 52, 'by', 1.0, 200), ('boulders_01', 172, 'by', 1.0, 100), ('boulders_02', 28, 'by', 1.2, 0),
        ('boulders_02', 332, 'by', .9, 90), ('boulders_01', 275, 'by', 1.0, 0),
        ('spikes_01', 78, 'by', 1.1, 0), ('spikes_02', 34, 'by', 1.1, 60), ('spikes_02', 152, 'by', 1.1, 0), ('spikes_01', 12, 'by', 1.1, 130), ('spikes_02', 262, 'by', 1.2, 0),
        ('hang_01', 60, 42, 1.0, 0), ('hang_02', 96, 50, .95, 40), ('hang_01', 330, 30, .9, 120), ('hang_02', 190, 40, 1.0, 200), ('hang_02', 20, 52, .9, 0),
        ('rubble_01', 70, 54, 1.3, 20), ('rubble_01', 35, 56, 1.2, 90), ('rubble_01', 165, 54, 1.3, 0), ('rubble_01', 340, 52, 1.2, 40)],
    'grota': [
        ('column_02', 60, 'by', 1.05, 0), ('column_01', 18, 'by', 1.1, 30), ('column_01', 126, 'by', 1.1, 120), ('column_02', 172, 'by', 1.05, 200),
        ('column_01', 230, 'by', 1.0, 0), ('column_02', 300, 'by', .95, 90),
        ('buttress_01', 42, 'wall', 1.0, 0), ('buttress_02', 80, 'wall', 1.15, 0), ('buttress_01', 100, 'wall', 1.1, 0), ('buttress_02', 144, 'wall', 1.0, 0),
        ('buttress_01', 160, 'wall', .9, 0), ('buttress_02', 2, 'wall', 1.0, 0), ('buttress_02', 216, 'wall', .9, 0), ('buttress_01', 306, 'wall', .85, 0),
        ('ledge_01', 70, 'wall', 1.2, 0), ('ledge_01', 134, 'wall', 1.1, 0), ('ledge_01', 28, 'wall', 1.2, 0),
        ('spikes_01', 50, 'by', 1.4, 0), ('spikes_02', 74, 'by', 1.3, 60), ('spikes_01', 112, 'by', 1.3, 200), ('spikes_02', 138, 'by', 1.3, 0), ('spikes_01', 8, 'by', 1.3, 90),
        ('spikes_01', 180, 'by', 1.3, 0), ('spikes_02', 238, 'by', 1.1, 0), ('spikes_02', 32, 'by', 1.3, 10),
        ('boulders_02', 88, 'by', 1.2, 0), ('boulders_01', 24, 'by', 1.1, 60), ('boulders_01', 152, 'by', 1.2, 180), ('boulders_02', 120, 'by', 1, 20),
        ('hang_02', 70, 46, 1.15, 0), ('hang_01', 40, 50, 1.1, 40), ('hang_01', 110, 44, 1.15, 120), ('hang_02', 150, 46, 1.1, 20), ('hang_01', 0, 34, 1.1, 0), ('hang_02', 220, 38, 1.1, 0),
        ('rubble_01', 64, 48, 1.3, 0), ('rubble_01', 130, 50, 1.3, 70), ('rubble_01', 20, 48, 1.2, 20)],
}
# lamps of the scene (bearing, distance, height, colour, range, brightness), at most 5 to a room
LAMPS = {'kryjowka': [(62, 55, 9, '#FFB35C', 38, 1.5), (20, 57, 8, '#FFB35C', 34, 1.3), (160, 56, 9, '#FFB35C', 38, 1.5), (334, 55, 9, '#FFB35C', 38, 1.6)],
         'grota': [(66, 50, 14, '#9FDCFF', 38, 0.7), (128, 50, 14, '#9FDCFF', 38, 0.7), (8, 48, 14, '#9FDCFF', 38, 0.6)]}


def cell(x, z):
    i, j = int(round((x + half) / st)), int(round((z + half) / st))
    if 0 <= i < len(F) and 0 <= j < len(F) and F[j][i] is not False:
        return F[j][i], C[j][i]


def at(b, d):
    a = math.radians(b)
    return R['x'] + math.cos(a) * d, R['z'] + math.sin(a) * d


def wall(b, h=6):
    d = 0
    while d < R['r'] + 40:
        q = cell(*at(b, d))
        if not q or q[1] - q[0] < h:
            break
        d += 1
    return d


def entry(it, push):
    n, b, where, s, turn = it
    kind = n.split('_')[0]; face = math.degrees(math.atan2(-math.cos(math.radians(b)), -math.sin(math.radians(b))))
    d = where
    if where == 'wall':
        d = min(wall(b + k) for k in (-6, 0, 6)) - DEPTH[kind] * s / 2 + 4.5
    elif where == 'by':
        d = R['core'] + DEPTH[kind] * s * 0.55
    d += push
    x, z = at(b, d); q = cell(x, z)
    if not q:
        return None
    y, sc = q[0], [s, s, s]
    e = 9 if kind == 'column' else 6
    around = [c for c in (cell(x + u * s, z + v * s) for u in (-e, 0, e) for v in (-e, 0, e)) if c]
    roof = max([c[1] for c in around if c[1] < 60] + [0])
    if kind not in ('hang', 'rubble'):  # on the edge of a terrace: stand on the lower floor, not in the air
        y = min([y] + [c[0] + 1.5 for c in around])
    if kind == 'hang':
        rim = [cell(x + math.cos(t * math.pi / 6) * k * s, z + math.sin(t * math.pi / 6) * k * s) for t in range(12) for k in (3, 6, 9)]
        y = max([c[1] for c in rim + [q] if c and c[1] < 60] + [0])  # the highest ceiling over the bundle: the collar is all in the rock
        if q[1] > 60 or y - 14 * s < q[0] + 14.5:
            sc = [s, s, max(0.6, (y - q[0] - 14.6) / 14)] if q[1] < 60 else None
            if not sc:
                return None
    if kind == 'column':
        if q[1] > 60:
            return None
        sc = [s, s, min(1.25, max(0.6, (roof - y + 2.5) / 40))]
    if kind == 'rubble':
        sc = [s, s, 1]
        y = max(cell(x + u, z + v)[0] for u in (-3, 0, 3) for v in (-3, 0, 3) if cell(x + u, z + v))
    return {'glb': f'{SELF}/cave_rock_{n}.glb', 'paint': PAINT, 'p': [round(x, 1), round(y, 1), round(z, 1)], 'rot': round(face + turn) % 360,
            's': [round(v, 2) for v in sc]}


items = [[it, 0] for it in PLANS[PLAN]]
for t in D['tunnels']:  # an arch where every passage leaves the room
    for (ax, az), (bx, bz) in (((t['ax'], t['az']), (t['bx'], t['bz'])), ((t['bx'], t['bz']), (t['ax'], t['az']))):
        if math.hypot(ax - R['x'], az - R['z']) < 1:
            b = math.degrees(math.atan2(bz - az, bx - ax))
            ends = []
            for side in (-14, 14):  # where the wall beside the passage begins
                d = R['core'] * 0.6
                while d < R['r'] + 30:
                    x, z = at(b, d); a = math.radians(b); q = cell(x - math.sin(a) * side, z + math.cos(a) * side)
                    if not q or q[1] - q[0] < 9:
                        break
                    d += 1
                ends.append(d)
            items.append([('arch_01', b, max(R['core'] + 6, min(ends) - 2), max(1.0, round((t['w'] + 2) / 20, 2)), 0), 0])
            for k, side in enumerate((-1, 1)):  # ribs that tie the arch to the wall
                d0 = items[-1][0][2]; b2 = b + side * math.degrees(math.atan2(27, d0))
                n = ('buttress_01', 'buttress_02')[(k + len(items)) % 2]
                if not any(math.hypot(d0 * (math.cos(math.radians(b2)) - math.cos(math.radians(i[0][1]))),
                                      d0 * (math.sin(math.radians(b2)) - math.sin(math.radians(i[0][1])))) < 13
                           for i in items if i[0][0][:4] in ('butt', 'arch')):
                    items.append([(n, b2, max(d0, min(ends[k] + 1, math.hypot(27, d0) + 3)), 0.85, side * -12), 0])
for go in range(40):
    P = [entry(*i) for i in items]
    items = [i for i, p in zip(items, P) if p]; P = [p for p in P if p]
    json.dump(P, open(OUT, 'w'), indent=0)
    out = subprocess.run([sys.executable, 'tools/maps/cavespots.py', VIEW, '--check', OUT], capture_output=True, text=True).stdout.splitlines()
    bad = [k for k, l in enumerate(out[:len(P)]) if l.startswith('BAD')]
    if not bad:
        break
    for k in bad:
        items[k][1] += 1
    items = [i for i in items if i[1] < (4 if i[0][0] == 'rubble_01' else 14)]
print('\n'.join(out)); print('pushed:', [(i[0][0], round(i[0][1]), i[1]) for i in items if i[1]]); print('left out:', len(PLANS[PLAN]) - sum(i[0][0] != 'arch_01' for i in items))
for b, d, h, c, rng, br in LAMPS[PLAN]:
    x, z = at(b, d); q = cell(x, z)
    P.append({'p': [round(x, 1), round(q[0], 1), round(z, 1)], 'rot': 0, 's': 1, 'lights': [{'p': [0, 0, h], 'c': c, 'range': rng, 'b': br}]})
with open(OUT, 'w') as f:
    f.write('[\n' + ',\n'.join(json.dumps(p) for p in P) + '\n]\n')
