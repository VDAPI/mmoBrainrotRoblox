"""Krucze Pole v02 (swiat.krucze-pole): Crow Field as a landscape, not a set (owner on v01, 25/100: "the field around
could be more scattered and bigger").

~285 x 235 studs of forsaken farmland laid over the real ground of the Whispering Meadows: thirteen separate field patches
of different shape, height and state (withered standing grain, lodged and trampled, stubble, flooded furrows, weeds)
strewn over the meadow, thinning out at their edges; between them cart tracks, ditches, broken hedges and fences, dead
trees, field stones. The dead oak on its tor stays the landmark; the story is spread round it: a leaning tower stump, a
collapsed barn, a broken cart, haystacks, stuffed scarecrows leaning here and there (the game's accepted shape,
src/shared/Logic/Scarecrow.luau: one arm hanging, one bent, never a cross bar). No decorative crows.

Units: 1 Blender unit = 1 stud. Origin = map (6, -16) of `meadows` at the ground's height there; Blender x = map X - 6,
Blender y = -(map Z + 16) (rot = 180 in Data/WorldModels). Every piece stands on the ground's real height
(v02_teren.json, dumped from the game's code by v02_teren.luau), so the land needs no levelling.

    /tmp/bpyenv/bin/python build_v02.py --ver v02 [--no-render] [--samples 24] [--shots 1,2,3,4] [--res 100] [--out DIR]
"""
import json
import math
import os
import random
import sys

import bpy  # noqa: E402
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B  # noqa: E402

place, scaled, tri, quadf, poly, box, beam, limb, cyl, rock, blob, hull, tube, rings = (
    B.place, B.scaled, B.tri, B.quadf, B.poly, B.box, B.beam, B.limb, B.cyl, B.rock, B.blob, B.hull, B.tube, B.rings)
lerp, smooth, ragged = B.lerp, B.smooth, B.ragged

NEW = {
    # withered grain, straw, stubble; trodden and wet earth; weeds, hedges; thatch
    'skraj': '#66754A', 'podloze': '#8B7547', 'podloze2': '#7B673F', 'zboze': '#BF9D52', 'zboze2': '#A08346', 'zdzblo': '#8A7549', 'klos': '#D8BF7E', 'zwiedle': '#8E8160', 'sciern': '#B49A5E',
    'gleba': '#6A5743', 'gleba2': '#5C4B3B', 'gleba3': '#786450', 'bloto': '#4A4038', 'woda': '#37434A', 'obrzeze': '#7E7D4C',
    'chwast': '#5F6E3E', 'chwast2': '#73743F', 'oset': '#7B5C7C', 'zywoplot': '#46563A', 'zywoplot2': '#56603C', 'zywoplot3': '#6A5E40',
    'strzecha': '#776A4C', 'strzecha2': '#655A42', 'strzecha3': '#877753', 'trzcina': '#8B8450',
}
B.PAL.update(NEW)
B.ALLPAL.update(NEW)
B.ALLPAL.update({'c_man': '#7E4636', 'c_traw': '#5F7245', 'c_traw2': '#566A42', 'c_traw3': '#6B7A49', 'c_traw4': '#77804E', 'c_wod': '#3D5A70', 'c_mur': '#5B5550'})
B.ROUGH.update({'woda': 0.3, 'bloto': 0.55, 'c_wod': 0.15})

# ---------------------------------------------------------------- the real ground
MX0, MZ0 = 6.0, -16.0
with open(os.path.join(B.HERE, 'v02_teren.json')) as fh:
    TER = json.load(fh)


def sample(key, mx, mz):
    n, st = TER['n'], TER['step']
    u = min(n - 1.001, max(0.0, (mx - TER['x0']) / st))
    v = min(n - 1.001, max(0.0, (mz - TER['z0']) / st))
    i, j = int(u), int(v)
    f, g = u - i, v - j
    A = TER[key]
    return (A[j * n + i] * (1 - f) + A[j * n + i + 1] * f) * (1 - g) + (A[(j + 1) * n + i] * (1 - f) + A[(j + 1) * n + i + 1] * f) * g


H0 = sample('h', MX0, MZ0)


def H(x, y):
    return sample('h', x + MX0, MZ0 - y) - H0


def road(x, y):
    return sample('road', x + MX0, MZ0 - y)


def noise(x, y, s, seed=0):
    """Smooth value noise 0..1 at the scale s."""
    x, y = x / s, y / s
    i, j = math.floor(x), math.floor(y)
    f, g = x - i, y - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    q = lambda a, b: random.Random(a * 7919 + b * 104729 + seed * 1299709).random()  # noqa: E731
    return (q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g


# ---------------------------------------------------------------- the plan: open spots, tracks, patches
SPOTS = [(-30, 4, 22), (50, -46, 14), (-66, 77, 11), (78, 47, 13), (-80, -80, 10)]     # x, y, r: monster groups
TORC, TORR = (28.0, 26.0), math.radians(-69)
TOWER = (2.0, -84.0)
BARN = (104.0, -58.0)
KEEP = [(-116, -40, 15), (80, 82, 9), (-1, 41, 8), (TORC[0], TORC[1], 27), (TOWER[0], TOWER[1], 14), (BARN[0], BARN[1], 17), (15, 0, 9)]   # arrival, the generator's cart, props
TRACKS = {
    'glowny': ([(-34, 4), (-60, 2), (-84, 0), (-106, -2)], 8.0),
    'poludnie': ([(-22, -12), (-10, -38), (0, -56), (3, -70)], 5.0),
    'wschod': ([(-9, -37), (14, -42), (36, -44), (52, -46), (72, -49), (80, -51)], 5.0),
    'sad': ([(54, -35), (68, -22), (75, -4), (74, 20), (78, 44)], 4.4),
    'polnoc': ([(-40, 22), (-50, 42), (-58, 60), (-66, 76)], 4.4),
}
# name, state, x, y, rx, ry, turn of the rows, seed, spacing between rows, along
PATCHES = [
    ('zboze_a', 'stoi', -65, -40, 40, 23, 0.12, 1, 3.1, 2.85),
    ('zboze_b', 'lezy', -16, 62, 33, 20, -0.35, 2, 3.1, 3.10),
    ('pole_c', 'sciern', 50, -45, 47, 30, 0.25, 3, 3.6, 2.4),
    ('pole_d', 'zalane', 108, 4, 34, 23, 1.45, 4, 5.4, 3.0),
    ('pole_e', 'chwasty', -84, 42, 27, 22, 0.6, 5, 3.6, 3.4),
    ('zboze_f', 'stoi', -34, 99, 35, 13, 0.18, 6, 3.1, 3.00),
    ('zboze_g', 'stoi', 102, 80, 30, 19, 0.55, 7, 3.1, 3.00),
    ('zboze_h', 'lezy', -46, -92, 35, 16, -0.22, 8, 3.2, 3.20),
    ('pole_i', 'sciern', -132, 2, 33, 13, 1.5, 9, 3.6, 2.6),
    ('zboze_j', 'stoi', 48, -97, 29, 12, 0.1, 10, 3.1, 3.00),
    ('pole_k', 'chwasty', -128, 62, 17, 13, 0.9, 11, 3.6, 3.4),
    ('zboze_l', 'stoi', 57, -2, 18, 10, 1.2, 12, 3.0, 2.90),
    ('zboze_m', 'stoi', 26, 82, 25, 11, 0.12, 13, 3.1, 3.10),
]


def seg_d(x, y, P):
    best = 1e9
    for (ax, ay), (bx, by) in zip(P, P[1:]):
        dx, dy = bx - ax, by - ay
        t = min(1, max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def free(x, y, pad=0.0, spots=True):
    """> 0: how far (x, y) is from the open spots, the tracks, the road and the props."""
    d = min(math.hypot(x - a, y - b) - r for a, b, r in KEEP)
    if spots:
        d = min(d, min(math.hypot(x - a, y - b) - r for a, b, r in SPOTS))
    for P, w in TRACKS.values():
        d = min(d, seg_d(x, y, P) - w / 2 - 0.6)
    return min(d, road(x, y) - 4) - pad


def local(p, x, y):
    c, s = math.cos(p[6]), math.sin(p[6])
    return (x - p[2]) * c + (y - p[3]) * s, -(x - p[2]) * s + (y - p[3]) * c


def world(p, u, v):
    c, s = math.cos(p[6]), math.sin(p[6])
    return p[2] + u * c - v * s, p[3] + u * s + v * c


def depth(p, u, v):
    """0 at the patch's crooked outline, 1 in its middle, negative outside."""
    a = math.atan2(v / p[5], u / p[4])
    rr = random.Random(p[7] * 77)
    q = 1.0
    for k, w in ((2, 0.11), (3, 0.13), (4, 0.09), (5, 0.07), (7, 0.05)):
        q += w * math.sin(k * a + rr.uniform(0, 6.28))
    return 1 - math.hypot(u / p[4], v / p[5]) / q


# ---------------------------------------------------------------- the ground: soil, furrows, tracks, ditches
def sheet(p, m, lo, step, dz, seed, spots):
    """A sheet of low-poly ground over the patch: triangles inside the noisy outline, lying on the land."""
    nu, nv = int(p[4] * 1.35 / step) + 1, int(p[5] * 1.35 / step) + 1
    V = {}
    rr = random.Random(seed)
    for i in range(-nu, nu + 1):
        for j in range(-nv, nv + 1):
            u, v = (i + rr.uniform(-0.3, 0.3)) * step, (j + rr.uniform(-0.3, 0.3)) * step
            x, y = world(p, u, v)
            V[i, j] = (Vector((x, y, H(x, y) + dz)), depth(p, u, v) + 0.34 * (noise(x, y, 11, seed) - 0.5) > lo and free(x, y, -1.0, spots) > 0)
    rim = [k for k, (c, ok) in V.items() if not ok and any(V.get((k[0] + a, k[1] + b), (0, False))[1] for a in (-1, 0, 1) for b in (-1, 0, 1))]
    for k in rim:       # the rim runs out and dips into the turf: no hard edge, no gap under it
        V[k][0].z -= dz + 0.1
        V[k] = (V[k][0], True)
    for i in range(-nu, nu):
        for j in range(-nv, nv):
            q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
            for T in ((0, 1, 2), (0, 2, 3)) if (i + j) % 2 else ((0, 1, 3), (1, 2, 3)):
                if all(q[t][1] for t in T):
                    c = (q[T[0]][0] + q[T[1]][0] + q[T[2]][0]) / 3
                    tri(m[int(noise(c.x, c.y, 9, seed + 5) * 2.999 * len(m) / 3)] if len(m) > 1 else m[0], *[q[t][0] for t in T])


def ridge(m, P, w, h, seed):
    """A low earth ridge along the points P (x, y), its foot in the turf, the ends run out."""
    rr = random.Random(seed)
    L, C, Rr = [], [], []
    n = len(P)
    for i, (x, y) in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(n - 1, i + 1)]
        d = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        s = Vector((-d.y, d.x, 0)) * (w / 2 * rr.uniform(0.85, 1.15))
        z = H(x, y)
        L.append(Vector((x, y, z - 0.1)) + s)
        Rr.append(Vector((x, y, z - 0.1)) - s)
        C.append(Vector((x + rr.uniform(-0.2, 0.2), y + rr.uniform(-0.2, 0.2), z + (0 if i in (0, n - 1) else h * rr.uniform(0.8, 1.15)))))
    for i in range(n - 1):
        quadf(m, L[i], C[i], C[i + 1], L[i + 1])
        quadf(m, C[i], Rr[i], Rr[i + 1], C[i + 1])


def runs(p, off, step, lo):
    """The pieces of one row (at v = off) that lie inside the patch and off the open ground: lists of (x, y)."""
    out, cur = [], []
    n = int(p[4] * 1.3 / step)
    for i in range(-n, n + 1):
        u = i * step
        v = off + 1.6 * math.sin(u * 0.055 + p[7])
        x, y = world(p, u, v)
        ok = depth(p, u, v) + 0.25 * (noise(x, y, 9, p[7] + 40) - 0.5) > lo and free(x, y) > 0
        if ok:
            cur.append((x, y))
        if (not ok or i == n) and cur:
            if len(cur) > 1:
                out.append(cur)
            cur = []
    return out


def lands():
    for k, p in enumerate(PATCHES):
        st = p[1]
        B.G = 'gleba_' + ('zachod' if p[2] < -20 else 'wschod')
        sheet(p, ['skraj'], -0.33, 11.0, 0.07, 150 + k, False)
        sheet(p, ['obrzeze'], -0.15, 8.2, 0.12, 100 + k, True)
        sheet(p, {'zalane': ['bloto', 'gleba2', 'bloto'], 'chwasty': ['gleba', 'obrzeze', 'gleba3'], 'sciern': ['podloze', 'gleba3', 'podloze2']}.get(st, ['podloze', 'podloze2', 'gleba3']), 0.02 if st != 'chwasty' else 0.16, 6.7, 0.17, 200 + k, st != 'sciern')
        # the furrows run with the land
        B.G = 'bruzdy_' + ('zachod' if p[2] < -20 else 'wschod')
        gap = {'stoi': 5.8, 'lezy': 6.4, 'sciern': 3.6, 'zalane': 5.4, 'chwasty': 7.2}[st]
        rr = random.Random(300 + k)
        for i in range(-int(p[5] * 1.3 / gap), int(p[5] * 1.3 / gap) + 1):
            for run in runs(p, i * gap + gap / 2, 8.0 if st != 'zalane' else 6.0, 0.1):
                if rr.random() < 0.12:
                    continue
                ridge(rr.choice({'zalane': ('gleba', 'gleba3', 'gleba2'), 'sciern': ('sciern', 'podloze', 'sciern', 'podloze2')}.get(st, ('podloze2', 'gleba3', 'gleba'))), run, 2.6 if st != 'zalane' else 2.9, 0.42 if st != 'zalane' else 1.05, rr.randrange(9999))
        if st == 'zalane':
            B.G = 'woda'
            for i in range(-int(p[5] * 1.3 / gap), int(p[5] * 1.3 / gap) + 1):
                for run in runs(p, i * gap, 5.0, 0.13):
                    Q = [(x + 0.0, y) for x, y in run]
                    a = Vector((math.cos(p[6]), math.sin(p[6]), 0))
                    s = Vector((-a.y, a.x, 0))
                    e = [rr.uniform(1.4, 1.9) for _ in Q]
                    e[0] = e[-1] = 0.25
                    for q0, q1, h0, h1 in zip(Q, Q[1:], e, e[1:]):
                        A, C = Vector((*q0, H(*q0) + 0.36)), Vector((*q1, H(*q1) + 0.36))
                        quadf('woda', A - s * h0, C - s * h1, C + s * h1, A + s * h0)
    # trodden open ground, ragged: no plaza paving
    B.G = 'sciezki'
    for k, (x, y, r) in enumerate(SPOTS):
        if k == 1:
            continue
        rr = random.Random(400 + k)
        n = 22 if r > 15 else 14
        ph = rr.uniform(0, 6)
        rad = [r * (0.86 + 0.13 * math.sin(3 * 2 * math.pi * i / n + ph) + rr.uniform(-0.09, 0.09)) for i in range(n)]
        prev = None
        for q, m in ((0.4, 'gleba3'), (0.72, 'gleba'), (0.95, 'gleba3'), (1.16, 'obrzeze')):
            ring = [Vector((x + a * q * math.cos(2 * math.pi * i / n), y + a * q * math.sin(2 * math.pi * i / n), 0)) for i, a in enumerate(rad)]
            for v in ring:
                v.z = H(v.x, v.y) + (0.2 if q < 1 else -0.25)
            c = Vector((x, y, H(x, y) + 0.2))
            for i in range(n):
                j = (i + 1) % n
                mm = m if noise(ring[i].x, ring[i].y, 8, 9) > 0.42 else 'gleba2' if q < 0.8 else 'obrzeze' if q < 1 else 'skraj'
                if prev is None:
                    tri(mm, c, ring[i], ring[j])
                else:
                    quadf(mm, prev[i], ring[i], ring[j], prev[j])
            prev = ring
    # cart tracks: a pale bed with two ruts, broken here and there by grass
    for k, (P, w) in enumerate(TRACKS.values()):
        rr = random.Random(420 + k)
        Q = resample(P, 5.0)
        ridge('gleba3', Q, w * 1.08, 0.3, 430 + k)
        for s in (-1, 1):
            off = [offset(Q, i, s * w * 0.24) for i in range(len(Q))]
            i = 0
            while i < len(off) - 2:
                e = min(len(off), i + rr.randint(3, 7))
                bed(off[i:e], 'gleba2', 0.5, 0.24, rr, 0.2)
                i = e + rr.randint(0, 1)


def resample(P, step):
    out = []
    for (ax, ay), (bx, by) in zip(P, P[1:]):
        n = max(1, round(math.hypot(bx - ax, by - ay) / step))
        out += [(lerp(ax, bx, i / n), lerp(ay, by, i / n)) for i in range(n)]
    return out + [P[-1]]


def offset(Q, i, d):
    a, b = Q[max(0, i - 1)], Q[min(len(Q) - 1, i + 1)]
    L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
    return Q[i][0] - (b[1] - a[1]) / L * d, Q[i][1] + (b[0] - a[0]) / L * d


def bed(Q, m, half, dz, rr, jit):
    E = []
    for i in range(len(Q)):
        k = half * rr.uniform(1 - jit, 1 + jit) * (0.35 if i in (0, len(Q) - 1) else 1)
        a, b = offset(Q, i, k), offset(Q, i, -k)
        E.append((Vector((*a, H(*a) + dz)), Vector((*b, H(*b) + dz))))
    for (a, b), (c, d) in zip(E, E[1:]):
        quadf(m, b, d, c, a)


DITCHES = [[(-100, -64), (-82, -67), (-60, -66), (-40, -63), (-26, -54)], [(83, -28), (84, -10), (85, 10), (87, 28)], [(-54, 83), (-38, 83), (-20, 82), (-4, 86)]]


def ditches():
    B.G = 'rowy'
    rr = random.Random(50)
    for k, P in enumerate(DITCHES):
        Q = resample(P, 5.5)
        Q = [(x + rr.uniform(-0.7, 0.7), y + rr.uniform(-0.7, 0.7)) for x, y in Q]
        bed(Q, 'bloto', 2.0, 0.2, rr, 0.2)
        bed(Q[1:-1], 'woda', 1.0, 0.3, rr, 0.3)
        for s in (-1, 1):
            ridge('obrzeze' if s < 0 else 'gleba', [offset(Q, i, s * 2.6) for i in range(len(Q))], 2.4, 0.9, 60 + k)
        for x, y in Q:
            for q in range(3):
                bx, by = x + rr.uniform(-2.2, 2.2), y + rr.uniform(-2.2, 2.2)
                blade('trzcina', bx, by, rr.uniform(2.6, 4.6), rr.uniform(0, 3.1), 0.3, rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2))


# ---------------------------------------------------------------- the plants
def blade(m, x, y, h, a, w, lx=0.0, ly=0.0, z0=None):
    """One tapered blade: a triangle from the ground to its leaning tip; returns the tip."""
    z = H(x, y) if z0 is None else z0
    c, s = math.cos(a) * w, math.sin(a) * w
    t = Vector((x + lx * h, y + ly * h, z + h))
    tri(m, (x - c, y - s, z - 0.25), (x + c, y + s, z - 0.25), t)
    return t


def ear(t, d, L, w=0.15):
    """A drooping ear at the stalk's tip t, hanging along d."""
    d = Vector(d).normalized()
    s = Vector((-d.y, d.x, 0))
    s = s.normalized() * w if s.length > 0.01 else Vector((w, 0, 0))
    m = t + d * L * 0.4
    quadf('klos', t - d * 0.15, m - s, t + d * L, m + s)


def clump(x, y, h, seed, wind, thin=False):
    """Standing withered grain: two crossed sheaves of leaves, wide above; tapered stalks with ears nodding down the wind."""
    rr = random.Random(seed)
    z = H(x, y)
    a0 = rr.uniform(0, 3.14)
    m = rr.choice(('zboze2', 'zdzblo', 'zboze2', 'zwiedle'))
    for k in range(1 if thin else 2):
        a = a0 + k * 1.57 + rr.uniform(-0.3, 0.3)
        c, s = math.cos(a), math.sin(a)
        w, q = rr.uniform(1.4, 2.0), h * rr.uniform(0.52, 0.74)
        o = Vector((wind[0], wind[1], 0)) * q
        lo0, lo1 = Vector((x - 0.55 * c, y - 0.55 * s, z - 0.25)), Vector((x + 0.55 * c, y + 0.55 * s, z - 0.25))
        tri(m, lo0, lo1, Vector((x - w * c, y - w * s, z + q)) + o)
        tri('zboze', lo0, lo1, Vector((x + w * c, y + w * s, z + q * rr.uniform(0.85, 1.15))) + o)
    for k in range(2 if thin else 3):
        a = a0 + k * 2.1 + rr.uniform(-0.5, 0.5)
        ox, oy = 0.75 * math.cos(a), 0.75 * math.sin(a)
        hh = h * rr.uniform(0.78, 1.08)
        lx, ly = wind[0] + 0.1 * math.cos(a), wind[1] + 0.1 * math.sin(a)
        t = blade('zboze' if k % 2 else m, x + ox, y + oy, hh, a + 1.57, 0.24, lx, ly)
        ear(t, (wind[0] * 2 + 0.35 * math.cos(a), wind[1] * 2 + 0.35 * math.sin(a), -0.35 if k % 2 else 0.45), rr.uniform(1.1, 1.7))


def lodged(x, y, L, seed, a):
    """Grain beaten down: long stalks lying one over another along a."""
    rr = random.Random(seed)
    for k in range(4):
        b = a + rr.uniform(-0.5, 0.5)
        ox, oy = x + rr.uniform(-1.2, 1.2), y + rr.uniform(-1.2, 1.2)
        l = L * rr.uniform(0.8, 1.2)
        c, s = math.cos(b), math.sin(b)
        w = 0.42
        z = H(ox, oy)
        ex, ey = ox + c * l, oy + s * l
        t = Vector((ex, ey, H(ex, ey) + rr.uniform(0.35, 1.3)))
        mid = Vector(((ox + ex) / 2, (oy + ey) / 2, z + rr.uniform(0.8, 1.7)))
        m = ('zboze2', 'zboze', 'zwiedle', 'zdzblo')[(k + seed) % 4]
        v = Vector((-s * w, c * w, 0))
        o = Vector((ox, oy, z - 0.1))
        quadf(m, o - v * 0.6, mid - v * 1.3, t, mid + v * 1.3)
        if k % 2:
            ear(t, (c, s, -0.1), 1.4, 0.18)


def stubble(x, y, seed, h=1.0):
    rr = random.Random(seed)
    for k in range(3):
        blade('sciern' if k else 'zdzblo', x + rr.uniform(-1.1, 1.1), y + rr.uniform(-0.45, 0.45), h * rr.uniform(0.7, 1.4), rr.uniform(0, 3.1), 0.34, rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25))


def weed(x, y, h, seed):
    """Weeds and thistles: broad leaning leaves, sometimes a dry stem with a purple head."""
    rr = random.Random(seed)
    a0 = rr.uniform(0, 6.28)
    for k in range(5):
        a = a0 + k * 1.257
        blade(('chwast', 'chwast2', 'zwiedle')[(k + seed) % 3], x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), h * rr.uniform(0.5, 0.95), a + 1.57, 0.5, 0.55 * math.cos(a), 0.55 * math.sin(a))
    if seed % 3 == 0:
        t = blade('chwast', x, y, h * 1.5, a0, 0.16, 0.06, 0.04)
        for k in range(3):
            a = a0 + k * 2.1
            b = (math.cos(a) * 0.45, math.sin(a) * 0.45)
            c = (math.cos(a + 2.1) * 0.45, math.sin(a + 2.1) * 0.45)
            tri('oset', t + Vector((*b, 0.3)), t + Vector((*c, 0.3)), t + Vector((0, 0, -0.5)))
            tri('oset', t + Vector((*c, 0.3)), t + Vector((*b, 0.3)), t + Vector((0, 0, 0.55)))


def grass(x, y, h, seed, col=('darn2', 'obrzeze', 'zwiedle')):
    rr = random.Random(seed)
    for k in range(3):
        blade(col[k % len(col)], x + rr.uniform(-0.6, 0.6), y + rr.uniform(-0.6, 0.6), h * rr.uniform(0.7, 1.2), rr.uniform(0, 3.1), 0.34, rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3))


def crops():
    n = 0
    for k, p in enumerate(PATCHES):
        st = p[1]
        B.G = p[0]
        rr = random.Random(500 + k)
        nv, nu = int(p[5] * 1.42 / p[8]), int(p[4] * 1.42 / p[9])
        for i in range(-nv, nv + 1):
            for j in range(-nu, nu + 1):
                u = j * p[9] + rr.uniform(-0.6, 0.6)
                v = i * p[8] + 1.6 * math.sin(u * 0.055 + p[7]) + rr.uniform(-0.45, 0.45)
                x, y = world(p, u, v)
                f = free(x, y, 0.0, True)
                if st == 'sciern' and k == 2:
                    f = max(f, free(x, y, 0.0, False) - 0.1) if math.hypot(x - 50, y + 46) < 40 else f
                if f < 0.4:
                    continue
                d = depth(p, u, v)
                # dense inside, thinning to single stalks past the outline; holes eaten by the beasts
                hole = noise(x, y, 13, 70 + k)
                dens = smooth(-0.3, 0.32, d + 0.3 * (noise(x, y, 8, 30 + k) - 0.5)) * (0.12 if hole < 0.24 else 1.0) * smooth(0, 5, f + 1.5)
                if st == 'stoi':
                    if rr.random() < dens:
                        wind = (0.13 + 0.12 * math.sin(y * 0.09), -0.1 + 0.1 * math.cos(x * 0.07))
                        clump(x, y, rr.uniform(4.6, 6.3) * lerp(0.62, 1.0, smooth(-0.1, 0.35, d)) * (0.86 + 0.28 * noise(x, y, 17, 3)), 1000 * k + n, wind, d < 0.08)
                elif st == 'lezy':
                    swirl = 2.6 * noise(x, y, 26, 80 + k) * 2
                    if rr.random() < dens * 0.8:
                        if noise(x, y, 12, 90 + k) > 0.6 or d < -0.05:
                            clump(x, y, rr.uniform(3.2, 5.0), 1000 * k + n, (0.45 * math.cos(swirl), 0.45 * math.sin(swirl)), d < 0.12)
                        else:
                            lodged(x, y, rr.uniform(3.6, 5.2), 1000 * k + n, swirl)
                elif st == 'sciern':
                    if rr.random() < dens * 0.85:
                        stubble(x, y, 1000 * k + n, 1.15 if math.hypot(x - 50, y + 46) > 14 else 0.6)
                elif st == 'zalane':
                    if rr.random() < dens * 0.55:
                        if rr.random() < 0.55:
                            stubble(x, y, 1000 * k + n, 2.4)
                        else:
                            lodged(x, y, 2.6, 1000 * k + n, rr.uniform(0, 6))
                elif rr.random() < dens * 0.8:
                    weed(x, y, rr.uniform(1.8, 3.6), 1000 * k + n) if rr.random() < 0.8 else clump(x, y, rr.uniform(3.4, 4.6), 1000 * k + n, (0.15, -0.1), True)
                n += 1
    # self-sown stalks, weeds and dry grass all over the meadow between the patches
    rr = random.Random(77)
    m = 0
    while m < 205:
        a, q = rr.uniform(0, 6.28), math.sqrt(rr.random())
        x, y = -8 + 136 * q * math.cos(a), 110 * q * math.sin(a)
        if noise(x, y, 22, 6) < 0.36 or free(x, y) < 1 or min(1 - depth(p, *local(p, x, y)) for p in PATCHES) < 0.95 or abs(road(x, y)) < 3:
            continue
        B.G = 'trawy_zachod' if x < -8 else 'trawy_wschod'
        t = rr.random()
        if t < 0.5:
            grass(x, y, rr.uniform(1.4, 2.9), m)
        elif t < 0.66:
            weed(x, y, rr.uniform(1.4, 2.6), m)
        else:
            clump(x, y, rr.uniform(2.8, 4.4), m, (0.14, -0.08), True)
        m += 1


# ---------------------------------------------------------------- hedges, trees, stones, fences
HEDGES = [[(114, -34), (124, -30), (130, -18)], [(127, 30), (131, 44), (130, 60)], [(-112, 74), (-100, 82), (-92, 94), (-80, 102)], [(12, -110), (32, -112), (56, -111), (74, -106)],
          [(-22, -72), (-14, -84), (-14, -98)], [(20, 60), (34, 64), (50, 62)]]
TREES = [(-104, 24, 1.0, 1), (-96, -68, 1.25, 2), (22, -72, 0.95, 3), (124, -44, 1.2, 4), (62, 74, 1.15, 5), (-104, 92, 1.1, 6), (-12, 92, 0.8, 7), (84, -88, 1.05, 8), (-146, -30, 0.9, 9)]


def growth():
    B.G = 'zywoploty'
    rr = random.Random(21)
    for k, P in enumerate(HEDGES):
        for x, y in resample(P, 4.6):
            if rr.random() < 0.2 or free(x, y) < 1:
                continue
            s = rr.uniform(0.75, 1.3)
            x, y = x + rr.uniform(-0.8, 0.8), y + rr.uniform(-0.8, 0.8)
            rock(rr.choice(('zywoplot', 'zywoplot2', 'zywoplot3')), (x, y, H(x, y) + 1.2 * s), (2.7 * s, 2.0 * s, rr.uniform(1.8, 2.8) * s), rr.randrange(9999), 9, 0.55)
            for q in range(2):
                a = rr.uniform(0, 6.28)
                limb('patyk2', (x, y, H(x, y) + 1.5 * s), (x + 2.2 * math.cos(a), y + 2.2 * math.sin(a), H(x, y) + rr.uniform(3.4, 5.2) * s), 0.16, 0, 3)
    B.G = 'drzewa'
    for x, y, s, seed in TREES:
        r = random.Random(seed * 13)
        lean = r.uniform(0, 6.28)
        with place((x, y, H(x, y)), rz=lean), scaled(s):
            P = [(0, 0, -0.8), (0.3, 0, 2.2), (1.3, 0.3, 6.5), (1.6, -0.4, 11), (3.2, 0.2, 16)]
            tube(lambda i, j: ('kora', 'kora2', 'kora3')[(i + j) % 3], P, [2.0, 1.25, 1.0, 0.75, 0.2], 6, wob=0.12, seed=seed, tip=True)
            for q in range(5):
                t = 0.45 + q * 0.12
                i = min(3, int(t * 4))
                b = Vector(P[i]).lerp(Vector(P[i + 1]), t * 4 - i)
                a = q * 2.3 + r.uniform(-0.4, 0.4)
                L = r.uniform(4.0, 7.0) * (1.25 - t * 0.6)
                m1 = b + Vector((math.cos(a) * L * 0.55, math.sin(a) * L * 0.55, L * r.uniform(0.1, 0.35)))
                e = m1 + Vector((math.cos(a + 0.5) * L * 0.4, math.sin(a + 0.5) * L * 0.4, L * r.uniform(0.35, 0.6)))
                tube('kora2', [b, m1, e], [0.42, 0.28, 0.05], 4, tip=True, seed=q)
                limb('kora2', m1, m1 + Vector((math.cos(a - 0.9) * L * 0.4, math.sin(a - 0.9) * L * 0.4, L * 0.25)), 0.17, 0, 3)
    B.G = 'kamienie'
    # stones ploughed up and heaped on the baulks, single ones strewn over the meadow
    for k, (x, y, s) in enumerate(((-34, -66, 1.3), (22, -18, 1.1), (90, 34, 1.4), (-108, 14, 1.0), (-58, 24, 1.0), (72, -78, 1.2), (6, 84, 1.0))):
        for q in range(4):
            a, d = q * 1.9, (0 if q == 0 else 1.6 * s)
            r = s * rr.uniform(0.9, 1.6)
            px, py = x + d * math.cos(a), y + d * math.sin(a)
            rock(('skala', 'skala2', 'skala3')[q % 3], (px, py, H(px, py) + (1.6 * s if q == 0 else 0.4)), (r, r * 0.85, r * 0.8), 40 * k + q, 8, 0.5)
    m = 0
    while m < 34:
        x, y = rr.uniform(-140, 128), rr.uniform(-104, 104)
        if free(x, y) < 2 or max(depth(p, *local(p, x, y)) for p in PATCHES) > 0.1:
            continue
        r = rr.uniform(0.6, 1.9)
        rock(('skala', 'skala2', 'skala3')[m % 3], (x, y, H(x, y) + 0.2 * r), (r, r * 0.8, r * 0.75), 900 + m, 7, 0.4)
        m += 1


FENCES = [([(-94, 9), (-78, 12), (-60, 17)], (2,), (1,)), ([(-88, -13), (-72, -17), (-56, -19)], (1, 4), (3,)), ([(18, -23), (34, -17), (46, -14)], (3,), (1,)),
          ([(86, 62), (92, 58), (106, 60), (120, 66)], (2, 4), (1,)), ([(-122, 26), (-124, 8), (-122, -12)], (1, 4), (3,)), ([(64, -82), (84, -78), (98, -80)], (2,), (4,)), ([(-70, -103), (-52, -108), (-34, -110)], (1, 3), (4,))]


def fence_h(P, seed, gone, down):
    """The v01 fence, its posts on the land."""
    rr = random.Random(seed)
    Q = resample(P, 7.0)
    tops = []
    for k, (x, y) in enumerate(Q):
        t = Vector((rr.uniform(-1.0, 1.0), rr.uniform(-1.0, 1.0), rr.uniform(3.9, 5.0)))
        o = Vector((x, y, H(x, y)))
        limb('belka' if k % 3 else 'deska', o - Vector((0, 0, 0.6)), o + t, 0.44, 0.34, 4)
        tops.append((o, t))
    for k in range(len(Q) - 1):
        if k in gone:
            continue
        (a, ta), (b, tb) = tops[k], tops[k + 1]
        for q, zz in enumerate((1.7, 3.4)):
            pa, pb = a + ta * (zz / ta.z), b + tb * (zz / tb.z)
            if k in down:
                if q:
                    pb = b + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0.35))
                else:
                    continue
            d = (pb - pa).normalized()
            beam('deska' if (k + q) % 2 else 'deska2', pa - d * 0.6, pb + d * 0.6, 0.3, 0.7)


# ---------------------------------------------------------------- the scarecrows: Logic/Scarecrow's figure, stuffed and leaning
SCARE = [   # x, y, facing (deg: 0 = -Y), scale, coat, hat, lean, mirror
    (-60, -34, -72, 3.3, 'p_granat', 'kapelusz', 10, 1), (-86, -47, -75, 1.9, 'p_rdza', 'kapelusz2', 13, -1), (-24, 60, -30, 2.3, 'p_wino', 'kapelusz', 16, 1),
    (68, -58, -80, 2.2, 'p_mech', 'kapelusz2', 9, -1), (100, 10, -70, 2.0, 'p_szary', 'kapelusz', 18, 1), (-94, 46, -20, 1.9, 'p_mech', 'kapelusz', 12, 1),
    (106, 82, -60, 2.5, 'p_rdza', 'kapelusz2', 11, -1), (-46, -90, 10, 2.1, 'p_granat', 'kapelusz2', 15, -1), (48, -97, -30, 1.8, 'p_wino', 'kapelusz', 12, 1),
    (-134, 0, 80, 1.9, 'p_wino', 'kapelusz', 14, 1)]


def scarecrow(x, y, face, s, coat, hat, lean, mir, seed):
    """~6.3 studs at s = 1: a coat stuffed with straw slumped on its post, one arm hanging, the other bent, its hand on
    the belly, a straw skirt under the coat, a sack head nodding under a crooked hat. Nothing lies across the post."""
    rr = random.Random(seed)
    with place((x, y, H(x, y)), rz=math.radians(face)), place((0, 0, 0), ry=math.radians(lean) * mir, rx=0.07), scaled(s):
        limb('belka', (0, 0.45, -0.7), (0, 0.5, 4.3), 0.2, 0.17, 5)
        big = s > 3
        n = 9 if big else 7
        rg = lambda rx, ry, z, cx=0.0, j0=0.0: [(cx + rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n), z + (j0 * rr.uniform(-1, 1))) for i in range(n)]  # noqa: E731
        rings(lambda i, j: 'sloma' if j % 3 else 'zdzblo', [rg(1.3, 1.1, 0.55, 0, 0.35), rg(0.85, 0.72, 2.3)], False, False)
        lp = {(0, 6): 'p_latka', (1, 7): 'p_latka2', (0, 2): 'p_latka2', (1, 4): 'p_latka', (0, 8): 'p_rdza', (1, 6): 'p_mech'} if big else {(0, 5): 'p_latka', (1, 4): 'p_latka2'}
        rings(lambda i, j: lp.get((i, j), coat), [rg(1.18, 0.98, 1.75, 0, 0.28), rg(1.02, 0.8, 2.9), rg(0.98, 0.7, 3.8), rg(0.42, 0.4, 4.4)], False, True)
        for a in range(9 if big else 5):       # straw at the neck
            q = a * (0.7 if big else 1.26)
            limb('sloma', (0.2 * math.cos(q), 0.2 * math.sin(q), 4.42), (0.95 * math.cos(q), 0.85 * math.sin(q), 4.1 + 0.3 * (a % 2)), 0.14, 0, 3)
        m = mir
        arms = ([(0.75 * m, 0, 4.05), (1.25 * m, -0.05, 3.2), (1.38 * m, -0.15, 2.1)], [(-0.75 * m, 0, 4.0), (-1.42 * m, -0.1, 3.0), (-0.72 * m, -0.95, 2.45)])
        for P in arms:
            tube(coat, P, [0.36, 0.34, 0.42], 6 if big else 5, wob=0.06, seed=seed)
            e = Vector(P[-1])
            d = (e - Vector(P[-2])).normalized()
            for q in range(5 if big else 3):
                w = Vector((math.cos(q * 2.1), math.sin(q * 2.1), 0)) * 0.3
                limb('sloma', e + w * 0.5, e + d * rr.uniform(0.6, 1.0) + w * 1.6, 0.12, 0, 3)
        with place((0.12 * m, -0.12, 4.95), rx=0.28, ry=0.16 * m, rz=0.15 * m):
            blob('worek', (0, 0, 0), (0.7, 0.62, 0.74), seed, 18 if big else 12)
            cyl('szew', (0, 0, -0.78), 0.36, 0.14, 6)
            for sx in (-1, 1):       # torn holes for eyes, one lower; a zigzag seam for a mouth
                blob('szew', (sx * 0.27, -0.5, 0.1 - 0.05 * sx), (0.17, 0.12, 0.19), 2, 7 if big else 5)
            for q in range(6 if big else 3):
                k = 6 if big else 3
                box('szew', ((q - (k - 1) / 2) * 0.78 / k, -0.58 + 0.06 * abs(q - (k - 1) / 2) / k * 3, -0.33), (0.78 / k * 1.2, 0.08, 0.045), (0, 0.42 if q % 2 else -0.42, 0))
            with place((0, 0.05, 0.42), ry=0.2 * m, rx=-0.1):
                nb = 9 if big else 7
                br = [(1.15 * math.cos(2 * math.pi * i / nb), 1.1 * math.sin(2 * math.pi * i / nb), rr.uniform(-0.22, 0.06)) for i in range(nb)]
                tp = [(0.62 * math.cos(2 * math.pi * i / nb), 0.6 * math.sin(2 * math.pi * i / nb), 0.1) for i in range(nb)]
                rings(hat, [[(p[0] * 0.55, p[1] * 0.55, 0) for p in br], br, tp, [(p[0] * 0.8 + 0.08, p[1] * 0.8, 0.62) for p in tp]], True, False)
                rings(hat, [[(p[0] * 0.8 + 0.08, p[1] * 0.8, 0.62) for p in tp], [(p[0] * 0.3 + 0.3, p[1] * 0.3 + 0.1, 0.95) for p in tp]], False, True)


# ---------------------------------------------------------------- the farm's remains
def haystack(x, y, r, h, seed, slump=0.0):
    rr = random.Random(seed)
    n = 9
    z = H(x, y)
    L = []
    for q, zz in ((1.08, -0.3), (1.12, 0.22), (0.98, 0.5), (0.62, 0.8), (0.16, 1.0)):
        L.append([(x + r * q * rr.uniform(0.93, 1.07) * math.cos(2 * math.pi * i / n) + slump * zz * r, y + r * q * rr.uniform(0.93, 1.07) * math.sin(2 * math.pi * i / n), z + zz * h * rr.uniform(0.96, 1.04)) for i in range(n)])
    rings(lambda i, j: ('sloma', 'zboze', 'sciern', 'zboze2')[(i * 2 + j * 3 + seed) % 4], L, False, True)
    limb('belka', (x + slump * r, y, z + h * 0.8), (x + slump * r * 1.25, y + 0.2, z + h * 1.22), 0.24, 0.14, 4)
    for q in range(6):
        a = rr.uniform(0, 6.28)
        d = r * rr.uniform(1.0, 1.7)
        px, py = x + d * math.cos(a), y + d * math.sin(a)
        blade('sciern', px, py, rr.uniform(0.6, 1.3), a, 0.6, math.cos(a), math.sin(a))


def stook(x, y, s, seed):
    """Sheaves stood together, one fallen."""
    rr = random.Random(seed)
    n = 6
    for k in range(3):
        a = k * 2.6 + rr.uniform(-0.3, 0.3)
        fall = k == 2
        px, py = x + (0.95 if not fall else 2.9) * s * math.cos(a), y + (0.95 if not fall else 2.9) * s * math.sin(a)
        with place((px, py, H(px, py) + (0.6 * s if fall else -0.1)), rz=a), place((0, 0, 0), ry=1.42 if fall else -0.27), scaled(s):
            rg = lambda r, z: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]  # noqa: E731
            rings(lambda i, j: 'patyk2' if i == 1 else ('zboze' if j % 2 else 'zboze2'), [rg(0.85, 0), rg(0.42, 1.9), rg(0.45, 2.2), rg(0.95, 3.7)], fall, True)


def cart(x, y, rz):
    B.G = 'woz'
    with place((x, y, H(x, y)), rz=rz):
        with place((0, 0, 1.55), rx=0.32, ry=0.12):       # one axle end broken: it has gone down on a corner
            for q in range(4):
                if q != 2:
                    box('deska' if q % 2 else 'deska2', (0, -2.1 + q * 1.4, 0), (9.6, 1.3, 0.32))
            for sy in (-1, 1):
                for q in range(2):
                    if (sy, q) != (1, 1):
                        box('deska2' if q else 'deska', (0, sy * 2.85, 0.75 + q * 1.15), (9.6, 0.28, 1.0), (0, 0.02 * sy, 0))
                for px in (-4.2, 0.1, 4.2):
                    box('belka', (px, sy * 3.1, 1.0), (0.42, 0.3, 2.5))
            box('belka', (1.2, 0, -0.55), (0.7, 7.4, 0.6))
            B.wheel((1.2, 4.0, -0.5), 2.6, (1.57, 0, 0))
            limb('belka', (4.6, -1.5, -0.3), (11.0, -1.4, -1.0), 0.28, 0.2, 5)
            limb('belka', (4.6, 1.5, -0.3), (8.4, 1.7, -0.9), 0.28, 0.22, 5)
            haylump = [(-4.2, -2.4, 0.2), (3.6, -2.5, 0.2), (3.4, 2.3, 0.2), (-4.2, 2.4, 0.2), (-2.6, -1.2, 2.1), (0.4, 0.3, 2.6), (1.9, -0.8, 1.7), (-2.2, 1.4, 1.9)]
            hull('sloma', haylump)
        B.wheel((3.6, -6.4, 0.35), 2.6, (0.08, 0.05, 0.4), 2)
    B.G = 'dynie'
    for k, (dx, dy, r) in enumerate(((-7, -3, 1.5), (-8.6, 1.0, 1.0), (-6.4, 4.6, 1.8), (7.5, 4.0, 1.2))):
        B.pumpkin(x + dx, y + dy, r, k, 'dynia' if k % 3 else 'dynia2', H(x + dx, y + dy) - 0.1, (B.rr_(k) * 0.35, B.rr_(k + 9) * 0.3, k))


def barn():
    """The barn fallen in: one gable still up, the ridge slid down to the ground behind it, torn thatch over bare rafters."""
    B.G = 'stodola'
    rr = random.Random(31)
    x, y = BARN
    with place((x, y, H(x, y)), rz=math.radians(200)):
        W, L = 9.5, 15.0
        # field-stone footing
        for sx in (-1, 1):
            q = -L
            while q < L - 1:
                l = rr.uniform(3.2, 5.0)
                if rr.random() > 0.15:
                    box(rr.choice(('mur', 'mur2', 'mur3')), (q + l / 2, sx * W, 0.5), (l - 0.15, 1.8, rr.uniform(1.8, 3.0)), (0, 0, rr.uniform(-0.05, 0.05)))
                q += l
        # the standing gable (at -L), leaning out: upright boards under a slope, a doorway in the middle
        with place((-L, 0, 0), ry=-0.12):
            n = 13
            for i in range(n):
                yy = -W + (i + 0.5) * 2 * W / n
                top = 7.2 + (1 - abs(yy) / W) * 8.4
                if i in (2, 9):
                    top *= 0.62
                z0 = 8.2 if 5 <= i <= 7 else 0.2
                box(('deska', 'deska2', 'belka')[(i * 2) % 3], (rr.uniform(-0.1, 0.1), yy, (z0 + top) / 2), (0.4, 2 * W / n - 0.12, top - z0), (rr.uniform(-0.03, 0.03), 0, 0))
            for sy in (-1, 1):
                limb('belka', (0.55, sy * W, -0.4), (0.55, sy * W, 7.8), 0.62, 0.55, 5)
                limb('belka', (0.6, sy * (W + 1.4), 6.2), (0.6, sy * -0.4, 16.4), 0.5, 0.45, 5)
                limb('belka', (0.55, sy * 2.35, -0.4), (0.55, sy * 2.35, 8.2), 0.45, 0.42, 5)
        # the ridge, slid: high at the gable, on the ground at the far end; rafters and torn thatch either side
        a, b = Vector((-L + 1.2, 0, 15.2)), Vector((L + 3.5, 2.0, 1.8))
        limb('belka', a, b, 0.6, 0.5, 6)
        for sy in (-1, 1):
            def slope(t, u):
                r = a.lerp(b, t)
                e = Vector((r.x + 0.5, sy * (W + 2.4 + 1.5 * t), lerp(5.6, 0.1, t * 1.5)))
                return r.lerp(e, u)
            for k in range(8):
                t = 0.03 + k * 0.125
                limb('deska' if k % 2 else 'belka', slope(t, 0) + Vector((0, 0, 0.1)), slope(t, rr.uniform(0.8, 1.04)), 0.3, 0.24, 4)
            for i in range(7):
                for j in range(3):
                    if rr.random() < 0.24 + 0.08 * (i == 3) + (0.4 if j == 2 and i in (1, 4) else 0):
                        continue
                    t0, t1, u0, u1 = i / 7 + 0.01, (i + 1.06) / 7, j / 3 - (0.02 if j else 0), (j + 1.1) / 3
                    P = [slope(t0, u0), slope(t1, u0), slope(t1, u1 + rr.uniform(-0.05, 0.05)), slope(t0, u1 + rr.uniform(-0.05, 0.05))]
                    nrm = Vector((0.25, sy * 0.6, 0.75))
                    lift = 0.35 + 0.18 * (2 - j)
                    hull(rr.choice(('strzecha', 'strzecha2', 'strzecha3')), [q + nrm * lift for q in P] + [q + nrm * (lift + rr.uniform(0.5, 1.1)) for q in P])
        # hay spilt from the doorway, fallen boards
        for k, (px, py, r, h) in enumerate(((-L - 3.5, 1.0, 3.2, 1.8), (-L + 3, -3.5, 4.0, 3.2))):
            cyl('sloma' if k else 'sciern', (px, py, -0.2), r, h, 8, r * 0.35, (0, 0.05, k))
        for k in range(5):
            px, py = rr.uniform(-L - 7, L), rr.choice((-1, 1)) * rr.uniform(W + 3, W + 5)
            box('deska', (px, py, 0.35), (rr.uniform(4, 7), 0.8, 0.28), (rr.uniform(-0.06, 0.06), 0.05, rr.uniform(0, 3)))
    B.G = 'latarnie'
    ox, oy = 87.0, -61.5
    stump(ox, oy)


def stump(x, y, s=1.0):
    """A field stone with a lantern left on it."""
    z = H(x, y)
    rock('skala3', (x, y, z + 0.5), (1.7 * s, 1.5 * s, 1.3 * s), int(x * 3) % 97, 11, 0.5)
    cyl('skala', (x, y, z + 1.0 * s), 1.05 * s, 0.75 * s, 7, 0.95 * s)
    B.lantern((x, y, z + 1.75 * s), 0.95 * s)


def piers():
    """Where the track leaves the road: two worn field-stone piers, one sunk and leaning."""
    B.G = 'slupy'
    rr = random.Random(6)
    for (x, y, s, ln, nn) in ((-88, 8.4, 3.4, 0.03, 4), (-90, -9.6, 3.2, -0.16, 3)):
        with place((x, y, H(x, y)), rx=ln, ry=ln * 0.6):
            z = -0.6
            for q in range(nn):
                h = rr.uniform(1.5, 1.9)
                k = s - q * 0.2
                box(('mur', 'mur2', 'mur3')[q % 3], (rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), z + h / 2), (k, k, h), (0, 0, rr.uniform(-0.14, 0.14)))
                z += h - 0.02
            if nn == 4:
                B.lantern((0, 0, z), 1.2)
    with place((-93, -14, H(-93, -14) + 0.4), rz=0.4, ry=0.05):
        for q in range(4):
            box('deska' if q % 2 else 'deska2', (0, -2.2 + q * 1.5, 0), (8.0, 0.85, 0.32))


HAY = [(34, -60, 4.6, 6.4, 0.1), (68, -34, 3.8, 5.4, 0.0), (82, -66, 4.4, 5.0, 0.25), (30, -30, 3.4, 4.4, 0.15), (-36, 76, 4.0, 5.4, 0.12), (-137, 20, 3.8, 5.2, 0.0), (-58, 32, 3.6, 4.2, 0.3), (24, -100, 3.6, 5.0, 0.1), (74, 66, 3.6, 4.6, 0.2)]
STOOKS = [(26, -48, 1.2), (42, -64, 1.15), (50, -20, 1.1), (74, -63, 1.2), (57, -66, 1.0), (-130, -12, 1.15), (-48, 58, 1.1)]


def farm():
    B.G = 'stogi'
    for k, (x, y, r, h, sl) in enumerate(HAY):
        haystack(x, y, r, h, k + 1, sl)
    for k, (x, y, s) in enumerate(STOOKS):
        stook(x, y, s, k)
    cart(-12, -60, 0.9)
    barn()
    piers()
    B.G = 'latarnie'
    stump(-52, 26, 0.95)
    stump(66, 40, 1.0)
    B.G = 'ploty'
    for k, (P, gone, down) in enumerate(FENCES):
        fence_h(P, k + 1, gone, down)
    for k, a in enumerate(SCARE):
        B.G = 'strachy_zachod' if a[0] < 0 else 'strachy_wschod'
        scarecrow(*a, 60 + k)
    # a plough left in the flooded field's furrow
    B.G = 'plug'
    x, y = 94, -14
    with place((x, y, H(x, y) + 0.4), rz=1.2, ry=0.14), scaled(1.3):
        tube('belka', [(-4.6, 0, 1.3), (-1.0, 0, 2.2), (2.2, 0, 1.5), (4.0, 0, 0.6)], [0.34, 0.4, 0.42, 0.36], 6, cap0=True, seed=2)
        for sy in (-1, 1):
            tube('deska', [(2.0, sy * 0.2, 1.4), (4.2, sy * 0.8, 2.9), (7.0, sy * 1.2, 4.3)], [0.28, 0.25, 0.2], 5, seed=3)
        hull('zelazo', [(0.2, 0, 1.9), (2.6, 0.1, 1.5), (-1.6, 0, -0.5), (2.2, 1.3, -0.4), (2.7, 0.9, 1.4), (0.2, 0.5, -0.4)])
        B.wheel((-4.4, 0.75, 0.7), 1.3, (1.57, 0, 0.1))


def nests():
    """v01's nests in the crown, lighter: fewer sticks, three trinkets each."""
    for k, (name, t, r) in enumerate(B.NESTS):
        p, rad, d = B.limb_at(name, t)
        c = (p.x, p.y, p.z + rad * 0.5 + 0.3 * r)
        B.nest(c, r, 800 + k, int(3 + r * 1.9), False)
        B.G = 'blyskotki'
        top = c[2] + 0.3 * r
        cyl('zloto', (c[0], c[1], top - 0.25), r * 0.5, 0.7, 7, r * 0.18, (0.06, 0, 0))
        for q, it in enumerate((('goblet', 'gem'), ('crown', 'coin'), ('silver', 'coin'), ('gem', 'goblet'))[k % 4]):
            a = k * 1.1 + q * 2.4
            o = (c[0] + 0.6 * r * math.cos(a), c[1] + 0.6 * r * math.sin(a), top + 0.35)
            if it in ('goblet', 'silver'):
                B.goblet(o, 1.0, (0.5, -0.4, a), 'zloto' if it == 'goblet' else 'srebro')
            elif it == 'crown':
                B.crown(o, 1.1, (0.3, 0.4, a))
            elif it == 'gem':
                blob('klejnot', o, (0.5, 0.5, 0.65), k, 7)
            else:
                B.coin(o, 0.65, (0.8, 0.4, a))
    # one blown down by the tor's foot, and the hoard in the hollow
    B.nest((-21.0, 9.5, 1.3), 4.4, 880, 15, False)
    for k, (x, y) in enumerate(((-20.0, 10.9), (-22.8, 10.6))):
        B.egg((x, y, 2.9), 0.95, (0.5, 0.3, 0), k)
    B.G = 'blyskotki'
    B.crown((-19.6, 7.9, 2.6), 1.2, (0.25, 0.2, 0))
    hx, hy, hz = B.OX - 0.5, B.OY - 5.7, B.OZ + 3.7
    cyl('zloto', (hx, hy + 0.4, hz), 1.35, 1.1, 8, 0.4)
    B.goblet((hx + 0.5, hy - 0.1, hz + 0.6), 0.75, (0.3, 0.3, 0))
    blob('klejnot', (hx - 0.2, hy - 0.4, hz + 0.95), (0.4, 0.4, 0.5), 9, 7)


def landmark():
    """v01's oak on its tor with the nests, turned so the ramp and the hollow face the big open ground; the tower's stump."""
    c = Vector((4.0, 31.0, 0))
    cs, sn = math.cos(TORR), math.sin(TORR)
    o = (TORC[0] - (c.x * cs - c.y * sn), TORC[1] - (c.x * sn + c.y * cs))
    z = min(H(TORC[0] + 22 * math.cos(a), TORC[1] + 22 * math.sin(a)) for a in [i * 0.785 for i in range(8)])
    print('TOR base z', round(z, 2), 'highest', round(max(H(TORC[0] + 22 * math.cos(a), TORC[1] + 22 * math.sin(a)) for a in [i * 0.785 for i in range(8)]), 2))
    with place((o[0], o[1], z + 0.15), rz=TORR):
        B.tor()
        B.oak()
        nests()
    B.G = 'skalki'
    for k, (x, y, r, h) in enumerate(((54, 44, 7.2, 27), (45, 55, 5.6, 15), (57, 30, 4.6, 11), (120, 106, 5.4, 13))):
        with place((0, 0, H(x, y) - 0.5)):
            B.crag(x, y, r, h, 500 + k, (random.Random(k).uniform(-1.5, 1.5), 0.5))
    # the tower: v01's stump, sunk on one side
    x, y = TOWER
    with place((x, y, H(x, y) - 1.0), rz=math.radians(205)), place((0, 0, 0), rx=-0.13, ry=0.06), scaled(0.92), place((-B.TX, -B.TY, 0)):
        B.tower()
    # a nest blown on to a haystack, one on the barn's gable; feathers on the open ground
    x, y, r, h, sl = HAY[1]
    B.nest((x, y, H(x, y) + h * 0.9), 2.9, 881, 10, False)
    B.G = 'piora'
    rr = random.Random(15)
    for k in range(26):
        sx, sy, sr = SPOTS[k % 5]
        a, d = rr.uniform(0, 6.28), sr * rr.uniform(0.2, 1.1)
        px, py = sx + d * math.cos(a), sy + d * math.sin(a)
        B.feather(px, py, H(px, py) + 0.33, rr.uniform(1.4, 2.3), rr.uniform(0, 6.28), k)


# ---------------------------------------------------------------- render-only: the game's ground, its road and trees, figures, monsters
MEN = [(-22, -2, 1.2), (-98, -1, 1.57), (54, -40, 2.4), (-64, 2, 1.6)]
BEASTS = [(-38, 10, 0.4, 2.0), (-32, 17, 2.0, 1.8), (-24, 12, 4.0, 1.9), (46, -50, 1.0, 1.8), (55, -52, 3.0, 1.8), (76, 50, 5.0, 1.8), (82, 45, 2.0, 1.7), (-68, 78, 1.0, 1.8), (-80, -82, 0.6, 1.7)]


def context_scene():
    B.G = 'ctx'
    rr = random.Random(9)
    st = 3.0
    x0, y0 = -299.0, -290.0
    V = [[None] * 201 for _ in range(201)]
    for j in range(201):
        for i in range(201):
            x, y = x0 + i * st, y0 + j * st
            V[j][i] = Vector((x, y, H(x, y) - 0.05))
    for j in range(200):
        for i in range(200):
            q = (V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i])
            for T in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                c = (T[0] + T[1] + T[2]) / 3
                w = sample('water', c.x + MX0, MZ0 - c.y)
                f = noise(c.x, c.y, 34, 1)
                m = 'c_road' if road(c.x, c.y) < 0.5 else 'c_wod' if w < -1 else 'c_traw4' if f > 0.72 else 'c_traw3' if f > 0.55 else 'c_traw' if f > 0.35 else 'c_traw2'
                tri(m, *T)
    for (a, b, c, d) in ((-2500, -1500, 2500, -289), (-2500, 309, 2500, 2500), (-2500, -289, -299, 309), (299, -289, 2500, 309)):
        poly('c_traw2', [(a, b, 0.0), (c, b, 0.0), (c, d, 0.0), (a, d, 0.0)])

    def pine(x, y, h):
        z = H(x, y)
        limb('c_pien', (x, y, z - 1), (x, y, z + h * 0.3), h * 0.03, h * 0.025, 5)
        for q in range(4):
            cyl(('c_las', 'c_las2', 'c_las3')[(q + int(x)) % 3], (x, y, z + h * (0.16 + 0.2 * q)), h * (0.24 - 0.045 * q), h * 0.3, 7, 0, (0, 0, q))
    for t in TER['trees']:
        x, y = t[0] - MX0, MZ0 - t[1]
        if -146 < x < 134 and -114 < y < 114:
            continue
        pine(x, y, rr.uniform(24, 36))
    k = 0
    while k < 210:
        a, d = rr.uniform(0, 6.28), rr.uniform(215, 620)
        x, y = math.cos(a) * d * 1.15, math.sin(a) * d
        if road(x, y) < 14 and abs(x) < 290 or sample('water', x + MX0, MZ0 - y) < 8 and abs(y) < 290 or y < -120 and abs(x + 160) < 90:
            continue
        pine(x, y, rr.uniform(22, 38))
        k += 1
    # the burnt mill on its hill (the game's own): a dark stump
    x, y = 40 - MX0, MZ0 + 150
    cyl('c_mur', (x, y, H(x, y) - 1), 7, 13, 9, 5.8)
    for k in range(6):
        a = k * 1.05
        limb('c_pien', (x + 5 * math.cos(a), y + 5 * math.sin(a), H(x, y) + 11), (x + 4 * math.cos(a + 0.4), y + 4 * math.sin(a + 0.4), H(x, y) + 15 + 2 * (k % 3)), 0.6, 0.3, 4)
    for k in range(9):
        cyl('c_traw2' if k % 2 else 'c_las3', (-620 + k * 150, 640 + rr.uniform(-40, 60), -8), rr.uniform(120, 170), rr.uniform(26, 46), 11, 34)
    for k in range(20):
        x = -1800 + k * 185 + rr.uniform(-60, 60)
        y, r, h = 1500 + rr.uniform(-150, 150), rr.uniform(190, 300), rr.uniform(150, 330)
        rot = rr.uniform(0, 3)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), r, h, 6, 0.0, (0, 0, rot))
        cyl('c_snow', (x, y - 1.5, h * 0.7 - 5), r * 0.302, h * 0.302, 6, 0.0, (0, 0, rot))
    for fx, fy, rz in MEN:
        with place((fx, fy, H(fx, fy) + 0.2), rz=rz):
            B.boxr('c_man', -0.95, -0.05, -0.45, 0.45, 0, 2.0)
            B.boxr('c_man', 0.05, 0.95, -0.45, 0.45, 0, 2.0)
            B.boxr('c_man', -0.95, 0.95, -0.48, 0.48, 2.0, 3.9)
            for sx in (-1, 1):
                box('c_man', (sx * 1.35, 0, 2.95), (0.7, 0.8, 1.9))
            box('c_man2', (0, 0, 4.45), (1.0, 1.0, 1.05))
    for bx, by, rz, s in BEASTS:
        B.crow((bx, by, H(bx, by) + 0.2), rz, s, 0.3)


# the wide view, the eye among the stalks, from above, the way in from the road, then check views
SHOTS = [
    ((-150.0, -106.0, 50.0), (6.0, 14.0, -4.0), 20, 'PERSP'),
    ((-90.0, -40.0, None), (14.0, 8.0, 20.0), 19, 'PERSP'),
    ((-10.0, -128.0, 262.0), (-8.0, -6.0, 0.0), 29, 'PERSP'),
    ((-112.0, -6.0, None), (0.0, 14.0, 20.0), 20, 'PERSP'),
    ((-8.0, 0.0, 420.0), (0, 0, 0), 0, 'ORTHO'),
    ((74.0, -92.0, 20.0), (104.0, -58.0, 6.0), 26, 'PERSP'),        # (6) the barn
    ((-20.0, -106.0, 14.0), (2.0, -84.0, 12.0), 20, 'PERSP'),       # (7) the tower
    ((-72.0, -52.0, 8.0), (-60.0, -35.0, 10.0), 22, 'PERSP'),       # (8) the giant
    ((78.0, -34.0, 14.0), (106.0, 4.0, 0.0), 22, 'PERSP'),          # (9) the flooded field
    ((30.0, -20.0, 12.0), (56.0, -50.0, 2.0), 20, 'PERSP'),         # (10) the stubble, haystacks
    ((-26.0, -72.0, 9.0), (-12.0, -60.0, 1.0), 24, 'PERSP'),        # (11) the cart
    ((-46.0, 40.0, 14.0), (-14.0, 66.0, 1.0), 22, 'PERSP'),         # (12) the lodged grain
    ((190.0, 150.0, 80.0), (0.0, 0.0, 4.0), 26, 'PERSP'),           # (13) from the other side
    ((-110.0, -20.0, 14.0), (-30.0, 4.0, 6.0), 26, 'PERSP'),        # (14) the way in from above
]


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = B.SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = int(B.arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(B.arg('--exposure', '1.1'))
    B.setup_world()
    for name, e, col, rot, ang in (('sun', 2.6, (1.0, 0.8, 0.64), (57, 0, -42), 0.05), ('fill', 1.2, (0.55, 0.65, 1.0), (40, 0, 150), 0.2)):
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        o.data.energy, o.data.color, o.data.angle = e, col, ang
        o.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(o)
    for i, (p, w, col) in enumerate(B.LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = w, col, 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i in [int(c) for c in B.arg('--shots', '1,2,3,4').split(',')]:
        loc, tgt, lens, kind = SHOTS[i - 1]
        cam.location = loc if loc[2] is not None else (loc[0], loc[1], H(loc[0], loc[1]) + 5.6)
        B.look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 330.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 5000
        cam.data.clip_start = 2.4 if i == 2 else 0.1       # no single blade right before the eye
        sc.render.filepath = os.path.join(B.OUT if i < 5 else '/tmp/kpole_out', '%s_%d.png' % (B.VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath, flush=True)


SOFT = ('gleba_', 'bruzdy_', 'sciezki', 'piora', 'woda', 'rowy', 'trawy_', 'zboze_', 'pole_')


def check():
    """The open spots and the tracks free of anything solid; the grain off them too."""
    from mathutils.bvhtree import BVHTree
    for title, skip in (('SOLID', SOFT), ('ANY PLANT', ('gleba_', 'bruzdy_', 'sciezki', 'piora', 'woda', 'rowy'))):
        allp, polys = [], []
        for g, ms in B.BM.items():
            if g.startswith(skip):
                continue
            for b in ms.values():
                b.verts.index_update()
                k = len(allp)
                allp += [v.co.copy() for v in b.verts]
                polys += [[k + v.index for v in f.verts] for f in b.faces]
        bv = BVHTree.FromPolygons(allp, polys)
        hit = lambda x, y: bv.ray_cast(Vector((x, y, H(x, y) + 9)), Vector((0, 0, -1)), 8.4)[0] is not None  # noqa: E731
        for x, y, r in SPOTS:
            bad = [(i, j) for i in range(-r, r + 1) for j in range(-r, r + 1) if math.hypot(i, j) < r - 0.5 and hit(x + i, y + j)]
            print(title, 'spot', (x, y, r), 'obstacles', len(bad), bad[:5])
        for name, (P, w) in TRACKS.items():
            Q = resample(P, 1.0)
            bad = [Q[i] for i in range(len(Q)) for o in (-w / 2 + 0.6, 0, w / 2 - 0.6) if hit(*offset(Q, i, o))]
            print(title, 'track', name, 'obstacles', len(bad), [tuple(round(c) for c in b) for b in bad[:5]])
    for p in PATCHES:
        z = [H(*world(p, u * p[4], v * p[5])) for u in (-0.8, 0, 0.8) for v in (-0.8, 0, 0.8)]
        print('PATCH', p[0], p[1], 'map', (round(p[2] + MX0), round(MZ0 - p[3])), 'ground %.1f..%.1f' % (min(z), max(z)), 'road >', round(min(road(*world(p, p[4] * math.cos(a), p[5] * math.sin(a))) for a in [i * 0.4 for i in range(16)]), 1))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lands()
    ditches()
    landmark()
    farm()
    growth()
    crops()
    check()
    sc = bpy.context.scene
    model = bpy.data.collections.new('krucze_pole')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(B.BM):
        o = B.build_group(g, B.BM[g], model)
        objs.append(o)
        t = B.tris([o])
        print('  %-24s %6d tris  %d mats %s' % (o.name, t, len(o.data.materials), '  <<< OVER 5k' if t >= 5000 else ''))
    B.BM.clear()
    ref = B.marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', B.tris(objs), 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)], [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('H0', round(H0, 2), 'LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in B.LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(B.OUT, B.VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True, export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if B.RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        B.build_group('ctx', B.BM['ctx'], ctxc)
        render_all()


if __name__ == '__main__':
    main()
