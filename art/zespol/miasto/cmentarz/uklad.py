"""Layout of the graveyard on city.cemetery (72 x 40), in the frame of its middle: x east, y = -(game z), gate at y -20.
    python3 uklad.py  -> checks and the counts;  python3 uklad.py luau v1  -> the list in game coordinates."""
import math, random, sys

CX, CZ, HX, HY = -136.0, -112.0, 36.0, 20.0
GATE = 6.4                    # the gate piece's half width
RAD = {'krypta': 6.6, 'kolumbarium': 6.6, 'aniol': 3.4, 'cis': 2.6}


def walls():
    out = []
    n, l = 7, 2 * HX / 7
    out += [('mur', -HX + l * (i + 0.5), HY, 180.0, l / 10) for i in range(n)]
    for s in (-1, 1):
        l = (HX - GATE) / 3
        out += [('mur', s * (GATE + l * (i + 0.5)), -HY, 0.0, l / 10) for i in range(3)]
        out += [('mur', s * HX, -HY + 10 * (i + 0.5), s * 90.0, 1.0) for i in range(4)]
        out += [('naroznik', s * HX, y, 0.0, 1.0) for y in (-HY, HY)]
    return out + [('brama', 0.0, -HY, 0.0, 1.0)]


def seg(p, a, b):
    t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / (math.dist(a, b) ** 2)))
    return math.dist(p, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))


PATHS = {   # polylines with their half width (gravel); bends only, never two paths across each other
    'v1': [([(0, -20), (0.3, -12), (-0.2, -3)], 2.4), ([(-4, 1.5), (-10, 0.8), (-19, 1.2), (-25.5, 3.4), (-28, 6)], 1.5)],
    'v2': [([(0, -20), (-0.4, -13), (0, -5)], 2.4), ([(-6, 3.5), (-13, 2.2), (-21, 3.4), (-27, 6.5)], 1.5)],
}
PLAZA = {'v1': (0, 1.5, 5.6), 'v2': (0, 2.0, 7.0)}
PATHS['v3'], PLAZA['v3'] = PATHS['v1'], PLAZA['v1']


def layout(ver):
    rng = random.Random(28 if ver == 'v2' else 18)
    px, py, pr = PLAZA[ver]
    big = [('aniol', px, py, 0.0, 1.0), ('krypta' if ver != 'v2' else 'kolumbarium', -28.0, 12.2 if ver != 'v2' else 12.6, 0.0, 1.0)]
    yews = [(31.2, 14.6), (31.4, -14.8), (-14.5, 15.4), (-31.6, -15.2)] if ver != 'v2' else [(31.0, 14.8), (31.2, -14.4), (-13.0, 15.6), (-31.4, -14.8)]
    big += [('cis', x, y, rng.uniform(0, 360), rng.uniform(0.9, 1.1)) for x, y in yews]
    cand = []
    if ver != 'v2':
        for r, y in enumerate((-14.6, -9.2, -3.8, 1.6, 7.2, 13.4)):
            for s in (-1, 1):
                for k in range(7):
                    cand.append((s * (5.8 + 4.45 * k) + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.35, 0.35), rng.uniform(-4, 4)))
    else:
        for r, off in ((10.8, 0), (16.2, 1), (21.8, 0), (27.4, 1), (32.6, 0)):
            n = int(2 * math.pi * r / 4.7)
            for k in range(n):
                a = 2 * math.pi * (k + 0.5 * off) / n
                cand.append((px + r * math.cos(a), py + r * math.sin(a), math.degrees(a) - 90 + rng.uniform(-3, 3)))
    graves, last = [], None
    for x, y, yaw in cand:
        c = (x, y)
        if any(abs(p) > HX - 1.0 or abs(q) > HY - 1.0 for p, q in corners((0, x, y, yaw))):
            continue
        if any(math.dist(c, (b[1], b[2])) < RAD[b[0]] + 2.0 for b in big) or math.dist(c, (px, py)) < pr + 2.0:
            continue
        if any(seg(c, a, b) < w + 1.5 for pts, w in PATHS[ver] for a, b in zip(pts, pts[1:])):
            continue
        if any(math.dist(c, (g[1], g[2])) < 3.2 for g in graves):
            continue
        k = rng.choice([v for v in ('aaabbcccdddee' if ver == 'v3' else 'aabbccddee') if v != last])
        last = k
        graves.append(('grob_' + k, x, y, yaw, 1.0))
    if ver == 'v3':       # empty places in the rows, never two side by side
        gone = []
        for g in rng.sample(graves, len(graves)):
            if len(gone) < len(graves) - 50 and all(math.dist(g[1:3], h[1:3]) > 5.8 for h in gone):
                gone.append(g)
        graves = [g for g in graves if g not in gone]
    return walls() + big + graves


def corners(it):
    a = math.radians(it[3])
    return [(it[1] + x * math.cos(a) - y * math.sin(a), it[2] + x * math.sin(a) + y * math.cos(a)) for x, y in ((-1.05, -1.9), (1.05, -1.9), (1.05, 1.9), (-1.05, 1.9))]


def overlap(p, q):
    for poly in (p, q):
        for i in range(4):
            a, b = poly[i], poly[(i + 1) % 4]
            n = (b[1] - a[1], a[0] - b[0])
            f = lambda s: [n[0] * x + n[1] * y for x, y in s]
            if max(f(p)) <= min(f(q)) or max(f(q)) <= min(f(p)):
                return False
    return True


def check(ver):
    L = layout(ver)
    g = [i for i in L if i[0].startswith('grob')]
    for i, a in enumerate(g):
        for b in g[i + 1:]:
            assert not overlap(corners(a), corners(b)), (ver, a, b)
    for a in g:
        assert all(abs(x) < HX - 0.8 and abs(y) < HY - 0.8 for x, y in corners(a)), a
    # wall pieces: each end lies on the next piece's end, a corner post or the gate
    W = [i for i in L if i[0] == 'mur']
    ends = []
    for _, x, y, r, s in W:
        a = math.radians(r)
        ends += [(x + e * 5 * s * math.cos(a), y + e * 5 * s * math.sin(a)) for e in (-1, 1)]
    ends += [(sx * HX, sy * HY) for sx in (-1, 1) for sy in (-1, 1)] + [(-GATE, -HY), (GATE, -HY)]
    lone = [e for i, e in enumerate(ends[:2 * len(W)]) if not any(math.dist(e, f) < 0.01 for j, f in enumerate(ends) if j != i)]
    assert not lone, lone
    print(ver, 'graves', len(g), {k: sum(i[0][-1] == k for i in g) for k in 'abcde'}, 'walls', len(W), 'no overlap, no gap in the wall')


if __name__ == '__main__':
    if len(sys.argv) > 2:
        for n, x, y, r, s in layout(sys.argv[2]):
            print(f'\t{{ "{n}", {CX + x:.1f}, {CZ - y:.1f}, {r % 360:.0f} }},' + (f' -- span {s * 10:.2f}' if n == 'mur' else ''))
    else:
        check('v1')
        check('v2')
        check('v3')
