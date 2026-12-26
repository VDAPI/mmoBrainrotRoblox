"""What one land's outposts wear over the common set (swiat.posterunek v03): snow and icicles in Lodowe Szczyty (`mroz`),
sand drifts, pennants and jars in Popielne Pustkowia (`piach`), nets, floats and rope on the coast (`morze`), moss, ivy and
more lanterns in Mroczna Puszcza (`las`). A file of its own (world_outpost_lands_01): the game places of it only the pieces
`<land>_<piece>` of a placement's `look` (Data/WorldModels `looks`, which also recolours roofs, cloth and walls), each in
its piece's own frame and on its ground. The roofs, stakes and pillars are read from build.py while it builds the set.

    /tmp/bpyenv/bin/python krainy.py          -> krainy.glb
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402

LANDS = ('mroz', 'piach', 'morze', 'las')
B.PAL.update({
    'snieg': '#E9EFF6', 'snieg2': '#C6D3E4', 'lod': '#A9D3E6', 'futro': '#8B7A66', 'futro2': '#B9AD9B',
    'piasek': '#BB9A6B', 'piasek2': '#A58559', 'glina': '#A5623C', 'glina2': '#C08A58', 'ochra': '#D0A24A', 'turkus': '#3F7F80', 'bialy': '#E2D6BC',
    'siec': '#B9AE8E', 'lina': '#A58F63', 'plawik': '#C4552F', 'plawik2': '#E0D8C4', 'wiklina': '#8C6E48',
    'mech': '#4B6438', 'mech2': '#3C5432', 'bluszcz': '#2F5230', 'grzyb': '#A8472E', 'grzyb2': '#D8C7A4', 'paproc': '#4B7238',
})

# ---------------------------------------------------------------- the common set's own roofs, stakes: noted while it is built
ROOFS, TIPS = {}, {}
NOTES = []


def note():
    roof, stake, hull, stable = B.slate_roof, B.palisade_log, B.hull, B.stable
    seen = []

    def slate_roof(*a, **k):
        NOTES.append((B.G, B.X().copy(), a, k))
        roof(*a, **k)

    def keep(m, pts, M=None):
        if m == 'sloj':
            seen.append([Vector(p) for p in pts])
        hull(m, pts, M)

    def palisade_log(*a, **k):
        B.hull = keep
        stake(*a, **k)
        B.hull = hull
        TIPS.setdefault(B.G, []).append((B.X().copy(), seen[-1][-1], seen[-1][:-1]))

    def mirrored():
        n = len(NOTES)
        stable()
        M = B.X() @ Matrix.Scale(-1, 4, Vector((1, 0, 0)))
        for i in range(n, len(NOTES)):
            g, T, a, k = NOTES[i]
            NOTES[i] = (g, M @ T, a, k)
    B.slate_roof, B.palisade_log, B.stable = slate_roof, palisade_log, mirrored
    B.build_set()
    B.slate_roof, B.palisade_log, B.stable = roof, stake, stable
    for g, T, a, k in NOTES:
        ROOFS.setdefault(g, []).append((T, a, k))
    B.BM.clear()
    del B.LIGHTS[:]


# ---------------------------------------------------------------- shapes
def quilt(m, f, us, vs, h, base=0.0, T=None):
    """A blanket over the surface f(u, v, o) (o: the height over it): the grid us x vs lies `h` high, its rim falls to
    `base`. `vs(i)`: the row of v for the i-th u (a ragged edge); `h(i, k)`: the height."""
    T = B.X() if T is None else T
    b = B.bm(m)
    top = [[T @ Vector(f(u, v, h(i, k))) for k, v in enumerate(vs(i))] for i, u in enumerate(us)]
    low = [[T @ Vector(f(u, v, base)) for v in vs(i)] for i, u in enumerate(us)]
    n, r = len(us), len(top[0])

    def face(q, out):
        nr = (q[1] - q[0]).cross(q[2] - q[0]) + (q[2] - q[0]).cross(q[3] - q[0])
        if nr.length < 1e-9:
            return
        if nr.dot(out) < 0:
            q = q[::-1]
        b.faces.new([b.verts.new(p) for p in q])
    for i in range(n - 1):
        for k in range(r - 1):
            face([top[i][k], top[i + 1][k], top[i + 1][k + 1], top[i][k + 1]], top[i][k] - low[i][k])
        for k, j in ((0, 1), (r - 1, r - 2)):
            face([top[i][k], top[i + 1][k], low[i + 1][k], low[i][k]], top[i][k] - top[i][j])
    for i, j in ((0, 1), (n - 1, n - 2)):
        for k in range(r - 1):
            face([top[i][k], top[i][k + 1], low[i][k + 1], low[i][k]], top[i][k] - top[j][k])


def slope_of(a, s):
    """f(x, d, o) of one side of a noted roof, its length up the slope, x from and to"""
    x0, x1, ym, hy, ze, zr = a[:6]
    rise = zr - ze
    L = math.hypot(hy, rise)

    def f(x, d, o):
        return (x, ym + s * hy - s * hy / L * d + s * rise / L * o, ze + rise / L * d + hy / L * o)
    return f, L, x0, x1


def sides_of(k):
    return k.get('sides', (-1, 1))


def snow_roof(roof, seed, m='snieg', thick=0.5, bare=(0.15, 1.5), step=2.2, ridge=True, gap=None):
    """Snow on both slopes of a roof, a ragged lower edge over the last slates, a rounded cap along the ridge. `gap`: x from
    and to left bare on the front slope (the emblem on the board's roof)."""
    T, a, k = roof
    rr = random.Random(seed)
    for s, part in [(s, q) for s in sides_of(k) for q in ((0, 1) if gap and s < 0 else (None,))]:
        f, L, x0, x1 = slope_of(a, s)
        if part is not None:
            x0, x1 = (x0, gap[0]) if part == 0 else (gap[1], x1)
        n = max(2, round((x1 - x0) / step))
        us = [x0 + 0.05 + (x1 - x0 - 0.1) * i / n for i in range(n + 1)]
        lo = [rr.uniform(*bare) if i % 2 else rr.uniform(bare[0], sum(bare) / 2) for i in range(n + 1)]
        lo[0], lo[-1] = max(lo[0], 0.5), max(lo[-1], 0.5)
        ht = [rr.uniform(0.8, 1.15) * thick for _ in us]
        quilt(m, f, us, lambda i: [lo[i], lo[i] + 0.4, L], lambda i, q: 0.55 + ht[i] * (0.55, 1.0, 0.8)[q], 0.45, T)
    if ridge and len(sides_of(k)) == 2 and k.get('ridge', True):
        ym, zr = a[2], a[5]
        for x0, x1 in ((a[0] - 0.45, gap[0]), (gap[1], a[1] + 0.45)) if gap else ((a[0] - 0.45, a[1] + 0.45),):
            n = max(2, round((x1 - x0) / 2.8))
            us = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
            w = [rr.uniform(0.85, 1.15) for _ in us]
            quilt(m, lambda x, v, o: (x, ym + v, zr + o), us, lambda i: [-0.95 * w[i], -0.45, 0.45, 0.95 * w[i]],
                  lambda i, q: 0.45 if q in (0, 3) else 1.2 * w[i], 0.15, T)


def patches(roof, seed, m, count, thick=0.16, size=(1.6, 3.4), low=0.6):
    """Moss or blown sand lying in a few ragged spots on a roof, more of them near the eaves."""
    T, a, k = roof
    rr = random.Random(seed)
    for i in range(count):
        s = rr.choice(sides_of(k))
        f, L, x0, x1 = slope_of(a, s)
        w = min(rr.uniform(*size), (x1 - x0) * 0.6)
        x = rr.uniform(x0 + 0.2, x1 - 0.2 - w)
        d = L * rr.random() ** 1.6 * low + 0.1
        ln = min(rr.uniform(1.0, 2.4), L - d - 0.2)
        n = 4
        us = [x + w * j / n for j in range(n + 1)]
        e = [0.0] + [rr.uniform(0.5, 1.0) for _ in range(n - 1)] + [0.0]
        c = [rr.uniform(-0.25, 0.25) for _ in us]
        quilt(m if i % 3 else B_second(m), f, us, lambda j: [d + ln * (0.5 + c[j] * 0.6 - 0.5 * e[j] - 0.04), d + ln * (0.5 + c[j] * 0.6 + 0.5 * e[j] + 0.04)],
              lambda j, q: 0.66 + thick, 0.5, T)


def sand_roof(roofs, seed, m='piasek', ridge=2, wide=(5.0, 8.5), long=(1.9, 3.6), keep=None):
    """Blown sand on a roof, only where the wind drops it: wedges against the ridge and in the valleys beside a dormer. Their edges
    run out under the slates' tops (0.4 .. 0.62 over the roof), so nothing ends in a thickness. `roofs`: the main one first,
    then its dormers; `ridge`: wedges a side; `keep`: x from and to left bare on the front."""
    T, a, k = roofs[0]
    rr = random.Random(seed)
    for s in sides_of(k):
        f, L, x0, x1 = slope_of(a, s)
        for i in range(ridge):
            c = x0 + (x1 - x0) * (i + rr.uniform(0.3, 0.7)) / ridge
            w = min(rr.uniform(*wide), (x1 - x0) / ridge * 0.9) / 2
            c = min(max(c, x0 + w + 0.3), x1 - w - 0.3)
            if keep and s < 0:
                c = keep[1] + w if i % 2 else keep[0] - w
            ln = min(rr.uniform(*long), L * 0.55)
            us = [c + w * q for q in (-1, -0.6, -0.15, 0.35, 0.7, 1)]
            fall = [0.12] + [ln * q * rr.uniform(0.85, 1.15) for q in (0.55, 0.9, 1.0, 0.6)] + [0.12]
            high = (0.0, 0.7, 1.0, 1.0, 0.65, 0.0)
            quilt(m, f, us, lambda j: [L - 0.3 - fall[j], L - 0.3 - fall[j] * 0.45, L - 0.1], lambda j, q: (0.42, 0.42 + 0.5 * high[j], 0.42 + 0.72 * high[j])[q], 0.3, T)
        for Td, ad, _ in roofs[1:]:
            M = T.inverted() @ Td
            tip, eave = M @ Vector((ad[1], ad[2], ad[5])), M @ Vector((ad[1], ad[2], ad[4]))
            if (tip.y - a[2]) * s < 0:
                continue

            def g(t, v, o, side):                       # t: up the valley, v: out of it over the main roof
                d = (eave.z + (tip.z - eave.z) * t - a[4]) / (a[5] - a[4]) * L
                return f(tip.x + side * (ad[3] * (1 - t) + v), min(max(d, 0.1), L - 0.1), o)
            for side in (-1, 1):
                ts = (0.12, 0.3, 0.5, 0.72, 0.95)
                out = [0.1, 1.3 * rr.uniform(0.8, 1.2), 1.9 * rr.uniform(0.85, 1.15), 1.7, 0.6]
                quilt(m, lambda t, v, o: g(t, v, o, side), ts, lambda j: [-0.45, 0.35 * (j % 4 > 0), out[j] + 0.1], lambda j, q: (0.44 + 0.95 * (0, 0.7, 1, 0.9, 0.3)[j], 0.44 + 0.66 * (0, 0.7, 1, 0.9, 0.3)[j], 0.42)[q],
                      0.3, T)


def B_second(m):
    return {'mech': 'mech2', 'piasek': 'piasek2', 'snieg': 'snieg2'}.get(m, m)


def icicles(roof, seed, share=0.5, longest=1.7, step=0.95):
    T, a, k = roof
    rr = random.Random(seed)
    B.XF.append(T)
    for s in sides_of(k):
        f, L, x0, x1 = slope_of(a, s)
        x = x0 + 0.3
        while x < x1 - 0.2:
            if rr.random() < share:
                p = Vector(f(x, -0.22, 0.42))
                ln, r = rr.uniform(0.35, 1.0) * longest, rr.uniform(0.12, 0.2)
                B.hull('lod', [p + Vector((r * math.cos(q), r * math.sin(q), 0.1)) for q in (0.3, 2.4, 4.5)] + [p - Vector((0, 0, ln))])
            x += step * rr.uniform(0.6, 1.4)
    B.XF.pop()


def tips(g, seed, m='snieg', share=1.0):
    rr = random.Random(seed)
    for T, tip, ring in TIPS.get(g, []):
        if rr.random() > share:
            continue
        c = sum(ring, Vector()) / len(ring)
        t = rr.uniform(0.38, 0.55)
        B.XF.append(T)
        B.hull(m, [c + (Vector((p.x, p.y, c.z)) - c) * (1 - t) * 1.16 + Vector((0, 0, (tip.z - c.z) * t)) for p in ring[::2]]
               + [c + (tip - c) * 0.75 + Vector((0.22 * math.cos(q), 0.22 * math.sin(q), 0.12)) for q in (0, 2.1, 4.2)] + [tip + Vector((0, 0, 0.16))])
        B.XF.pop()


def drift(m, x, y, L, W, h, rz=0.0, seed=0, foot=-1.2):
    """A drift against a wall: long, its crest towards +y of its own frame (the wall), running out in the ground."""
    rr = random.Random(seed * 7 + 5)
    L, W = L * 1.12, W * 1.22
    with B.local((x, y, 0), rz):
        q = [2 * math.pi * i / 10 for i in range(10)]
        B.hull(m, [(L * math.cos(a) * rr.uniform(0.92, 1.05), W * math.sin(a) * rr.uniform(0.92, 1.05), foot) for a in q]
               + [(L * 0.8 * math.cos(a), W * (0.76 * math.sin(a) + 0.06), h * rr.uniform(0.3, 0.42)) for a in q]
               + [(L * u, W * v, h * w) for u, v, w in ((-0.45, 0.4, 0.66), (0.05, 0.46, 0.95), (0.42, 0.36, 0.7), (-0.1, 0.05, 0.72))])


def ledge(m, x0, x1, y0, y1, z, seed=0, h=0.34, n=1):
    """A layer lying on a flat top."""
    rr = random.Random(seed + 31)
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        k = h * rr.uniform(0.75, 1.2)
        e = min(0.28, (y1 - y0) * 0.25, (b - a) * 0.25)
        B.hull(m, [(p, q, z - 0.12) for p in (a, b) for q in (y0, y1)] + [(p, q, z + k) for p in (a + e, b - e) for q in (y0 + e, y1 - e)])


def peak(m, x, y, r, z0, z1, t=0.35):
    """The upper part of a pyramid's roof under snow."""
    B.hull(m, [(x + sx * (r * (1 - t) + 0.14), y + sy * (r * (1 - t) + 0.14), z0 + (z1 - z0) * t) for sx in (-1, 1) for sy in (-1, 1)]
           + [(x + sx * r * (1 - t) * 0.6, y + sy * r * (1 - t) * 0.6, z0 + (z1 - z0) * (t + 0.4 * (1 - t)) + 0.3) for sx in (-1, 1) for sy in (-1, 1)] + [(x, y, z1 + 0.25)])


def tower_roof(m, seed, thick=0.4, spans=((0.16, 1.0), (0.12, 1.0), (0.3, 1.0))):
    rr = random.Random(seed)
    sec = [(6.5, 25.0), (4.4, 28.2), (3.0, 31.6), (2.1, 35.2)]
    for ((r0, z0), (r1, z1)), (t0, t1) in zip(zip(sec, sec[1:]), spans):
        for q in range(4):
            with B.local((B.TX, B.TY, 0), q * math.pi / 2):
                us = [-1, -0.62, -0.25, 0.1, 0.5, 1]
                lo = [t0 + (0 if i in (0, 5) else rr.uniform(-0.1, 0.2)) for i in range(6)]

                def f(u, t, o):
                    r = r0 + (r1 - r0) * t + 0.36 + o
                    return (u * r, -r, z0 + (z1 - z0) * t + 0.12 + 0.3 * o)
                quilt(m, f, us, lambda i: [lo[i], lo[i] + 0.12, t1], lambda i, k: thick * (0.5, 1.0, 0.7)[k], -0.1)


def canvas(m, seed, y0, y1, a0=48, a1=132, thick=0.3):
    """On the wagon's tilt (build.py wagon: W 2.85, H0 5.4, HH 4.1), along its crown."""
    rr = random.Random(seed)
    n = 6
    us = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    j = [(rr.uniform(-9, 9), rr.uniform(-9, 9)) for _ in us]

    def f(y, a, o):
        a = math.radians(a)
        k = 1.05 if abs(y) > 4.7 else 1.0
        return (math.cos(a) * (2.85 * k + 0.16 + o), y, B.STAND + 5.4 + math.sin(a) * (4.1 * k + 0.16 + o))
    quilt(m, f, us, lambda i: [a0 + j[i][0], a0 + j[i][0] + 9, 90, a1 + j[i][1] - 9, a1 + j[i][1]],
          lambda i, k: thick * (0.4, 0.9, 1.1, 0.9, 0.4)[k], -0.1)


def awning(m, seed, u0=0.12, u1=0.97, thick=0.28):
    """On the campfire's canvas (build.py campfire: ex)."""
    rr = random.Random(seed)
    ex = [(5.3, 9.65 + 0.16), (7.6, 7.65 + 0.16), (10.7, 6.15 + 0.16)]
    us = [-4.7 + 9.4 * i / 6 for i in range(7)]
    lo = [rr.uniform(0.0, 0.7) for _ in us]
    hi = [rr.uniform(0.0, 0.9) for _ in us]

    def f(y, x, o):
        for (xa, za), (xb, zb) in zip(ex, ex[1:]):
            if x <= xb + 1e-6:
                return (x, y, za + (zb - za) * (x - xa) / (xb - xa) + o)
        return (x, y, ex[-1][1] + o)
    quilt(m, f, us, lambda i: [5.35 + lo[i], 5.75 + lo[i], 7.6, 10.2 - hi[i], 10.55 - hi[i]], lambda i, k: thick * (0.5, 1, 1.1, 1, 0.5)[k], -0.08)


def wing_ledges(m, seed, h=0.32):
    """On the palisade's footing (build.py wing), either side of the stakes, and on its lamp pillars."""
    for side in (-1, 1):
        a, b = sorted((side * 14.9, side * 27.8))
        ledge(m, a, b, -0.66, 0.05, 3.3, seed + side, h, 4)
        ledge(m, a, b, 1.55, 2.26, 3.3, seed + 3 + side, h, 4)
        with B.local((side * 28.4, 0.8, 0), math.atan2(-0.88, side)):
            for y0, y1 in ((-1.4, -0.75), (0.75, 1.4)):
                ledge(m, 0.9, 7.4, y0, y1, 3.1, seed + 9, h, 2)


def wing_drifts(m, seed, size=1.0):
    for side in (-1, 1):
        for x, L, h, s in ((18.5, 4.2, 2.1, 0), (25.2, 3.6, 2.7, 1)):
            if side > 0 or s:
                drift(m, side * x, 3.0, L * size, 1.7 * size, h * size, math.pi, seed + s + side)
        with B.local((side * 28.4, 0.8, 0), math.atan2(-0.88, side)):
            for f in (-1, 1):
                drift(m, 4.4, f * 2.0, 3.8 * size, 1.6 * size, (2.6 if f * side < 0 else 2.0) * size, math.pi if f > 0 else 0, seed + 5 + f)
        for f in (-1, 1):     # the piers' outer corners
            drift(m, side * 13.4, f * 4.1, 2.2 * size, 1.0 * size, 1.9 * size, math.pi if f > 0 else 0, seed + 8 + f + side)
    drift(m, -19.6, 8.6, 3.4 * size, 1.4 * size, 2.3 * size, math.pi, seed + 14)
    drift(m, -22.9, 3.4, 4.0 * size, 1.4 * size, 2.2 * size, -math.pi / 2, seed + 15)


def pillar_caps(m):
    for side in (-1, 1):
        with B.local((side * 34.9, 0.8 - (34.9 - 28.5) * 0.88, 0), math.atan2(-0.88, side)):
            for x0, x1, y0, y1 in ((-1.42, 1.42, -1.42, -0.75), (-1.42, 1.42, 0.75, 1.42)):
                ledge(m, x0, x1, y0, y1, 10.2, 3, 0.3)
            peak(m, 0, 0, 0.66, 12.42, 13.1, 0.1)


def lathe(m, c, prof, n=8):
    x, y, z = c
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        B.hull(m, [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z + zz) for i in range(n) for r, zz in ((r0, z0), (r1, z1))])


def jar(c, s=1.0, m='glina'):
    lathe(m, c, [(0.42 * s, 0), (0.88 * s, 0.9 * s), (0.72 * s, 1.75 * s), (0.36 * s, 2.15 * s)])
    lathe('glina2' if m == 'glina' else 'glina', (c[0], c[1], c[2] + 2.1 * s), [(0.36 * s, 0), (0.52 * s, 0.32 * s)])
    lathe('glina2' if m == 'glina' else 'glina', (c[0], c[1], c[2] + 0.95 * s), [(0.9 * s, 0), (0.87 * s, 0.18 * s)])


def sag(a, b, n, dip):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Vector((0, 0, dip * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]


def pennants(a, b, n, dip, colours):
    q = sag(a, b, n, dip)
    for i, (p, r) in enumerate(zip(q, q[1:])):
        B.beam('lina', p, r, 0.09)
        d = (r - p) * 0.38
        c = (p + r) / 2
        B.hull(colours[i % len(colours)], [c - d + Vector((0, y, 0)) for y in (-0.04, 0.04)] + [c + d + Vector((0, y, 0)) for y in (-0.04, 0.04)]
               + [c + Vector((0, y, -1.55)) for y in (-0.03, 0.03)])


def net(x0, x1, z0, z1, y, face, seed, floats=5):
    """A fishing net hung on the palisade: knotted cords in loose diamonds, corks along its upper rope, sagging below."""
    rr = random.Random(seed)
    nx, nz = max(4, round((x1 - x0) / 0.95)), 6
    P = {}
    for i in range(nx + 1):
        for k in range(nz + 1):
            u, v = i / nx, k / nz
            pull = 0.55 * math.sin(math.pi * u * 2.5) * v
            P[i, k] = Vector((x0 + (x1 - x0) * u + 0.25 * v * math.sin(6 * u), y + face * (0.08 + 0.3 * v), z1 - (z1 - z0) * v * (0.86 + 0.14 * math.cos(9 * u)) - 0.35 * math.sin(math.pi * u * 2) * (1 - v) * 0.5 - pull * 0.4))
    b = B.bm('siec')

    def cord(p, q, w):
        d = q - p
        s = Vector((-d.z, 0, d.x)).normalized() * w
        v = [B.P(c) for c in (p - s, p + s, q + s, q - s)]
        nr = (v[1] - v[0]).cross(v[2] - v[0])
        if nr.dot(B.X().to_3x3() @ Vector((0, face, 0))) < 0:
            v.reverse()
        b.faces.new([b.verts.new(c) for c in v])
    for i in range(nx + 1):
        for k in range(nz):
            for j in (i - 1, i + 1):
                if 0 <= j <= nx and (i + k) % 2 == 0:
                    cord(P[i, k], P[j, k + 1], 0.055)
    for i in range(nx):
        B.beam('lina', P[i, 0], P[i + 1, 0], 0.15)
    for i in range(floats):
        p = P[round((i + 0.5) * nx / floats), 0]
        B.ell('plawik' if i % 2 else 'plawik2', p + Vector((0, face * 0.22, -0.2)), (0.32, 0.32, 0.42), 6, 4)


def coil(m, c, r, n=9, turns=2, t=0.3):
    x, y, z = c
    for k in range(turns):
        q = [Vector((x + r * (1 - 0.08 * k) * math.cos(2 * math.pi * i / n + k), y + r * (1 - 0.08 * k) * math.sin(2 * math.pi * i / n + k), z + t * (k + 0.5))) for i in range(n)]
        for a, b in zip(q, q[1:] + q[:1]):
            B.beam(m, a, b, t)


def ivy(x, z0, z1, y, face, seed, spread=1.6, n=26, across='x'):
    """Ivy up a wall that looks to `face` * y (across 'y': to `face` * x): leaves laid like shingles, a stem under them."""
    rr = random.Random(seed)
    for i in range(n):
        v = (i + rr.random()) / n
        u = x + (rr.uniform(-1, 1) * spread * (1 - 0.65 * v)) + 0.5 * math.sin(4 * v + seed)
        z = z0 + (z1 - z0) * v
        s = rr.uniform(0.42, 0.72) * (1.1 - 0.35 * v)
        tilt = rr.uniform(-0.5, 0.5)
        q = [(-s * 0.75, 0.05), (0, 0.75 * s), (s * 0.75, 0.05), (s * 0.35, -0.65 * s), (-0.35 * s, -0.65 * s)]
        q = [(a * math.cos(tilt) - b * math.sin(tilt), a * math.sin(tilt) + b * math.cos(tilt)) for a, b in q]
        o = [0.05, 0.05, 0.05, 0.3, 0.3]
        pts = [Vector((u + a, y + face * (0.06 + d + 0.0), z + b)) if across == 'x' else Vector((y + face * (0.06 + d), u + a, z + b)) for (a, b), d in zip(q, o)]
        w = [B.P(p) for p in pts]
        nr = (w[1] - w[0]).cross(w[2] - w[0])
        out = B.X().to_3x3() @ (Vector((0, face, 0)) if across == 'x' else Vector((face, 0, 0)))
        if nr.dot(out) < 0:
            w.reverse()
        b = B.bm(('bluszcz', 'mech2', 'bluszcz', 'mech')[i % 4])
        b.faces.new([b.verts.new(p) for p in w])


def mushrooms(c, s, seed, n=4):
    rr = random.Random(seed)
    for i in range(n):
        x, y = c[0] + rr.uniform(-0.8, 0.8) * s, c[1] + rr.uniform(-0.5, 0.5) * s
        k = s * rr.uniform(0.5, 1.0)
        B.cyl('grzyb2', (x, y, c[2] - 0.8), 0.17 * k, 0.8 + 0.6 * k, 5, 0.13 * k)
        B.cyl('grzyb', (x, y, c[2] + 0.5 * k), 0.55 * k, 0.45 * k, 7, 0.1 * k)


def fern(c, s, seed):
    rr = random.Random(seed)
    x, y, z = c
    for i in range(6):
        a = 2 * math.pi * i / 6 + rr.uniform(-0.3, 0.3)
        ca, sa = math.cos(a), math.sin(a)
        L = s * rr.uniform(0.8, 1.15)
        p = [(0, 0, -0.6), (0.5 * L, 0.24 * L, 0.75 * L), (0.5 * L, -0.24 * L, 0.75 * L), (1.05 * L, 0, 0.45 * L), (0.5 * L, 0, 0.66 * L)]
        B.hull('paproc', [(x + u * ca - v * sa, y + u * sa + v * ca, z + w) for u, v, w in p])


# ---------------------------------------------------------------- the lands
def mroz(piece):
    roofs = ROOFS.get(piece, [])
    for i, r in enumerate(roofs):
        small = r[1][1] - r[1][0] < 9
        snow_roof(r, 100 + i, thick=0.42 if small else 0.55, bare=(0.1, 0.9) if small else (0.2, 1.9), step=1.9 if small else 2.5, gap=(-1.45, 1.45) if piece == 'tablica' else None)
        icicles(r, 150 + i, 0.42, 1.1 if small else 1.8)
    if piece == 'brama':
        tower_roof('snieg', 11)
        peak('snieg', B.TX, B.TY, 2.7, 39.7, 42.8, 0.16)
        tips('brama', 12)
        wing_ledges('snieg', 13, 0.36)
        pillar_caps('snieg')
        wing_drifts('snieg', 14)
        for y in (B.TY - 5.05, B.TY + 5.05):
            ledge('snieg', B.TX - 5.4, B.TX + (4.9 if y < B.TY else 1.8), y - 0.3, y + 0.3, B.FLOOR + 3.0, 15, 0.26, 3)
        ledge('snieg', B.TX - 5.35, B.TX - 4.75, B.TY - 4.7, B.TY + 4.7, B.FLOOR + 3.0, 16, 0.26)
        for side in (-1, 1):       # the piers' corbels, the battered feet
            for f in (-1, 1):
                a, b = sorted((side * 9.4, side * (14.7 if side > 0 else 12.8)))
                ledge('snieg', a, b, *sorted((f * 3.4, f * 2.75)), 2.9, 17 + side, 0.5)
        rr = random.Random(18)
        for f in (-1, 1):          # icicles under the jetty, clear of the passage
            for i in range(12):
                x = -13.2 + i * 2.4
                if abs(x) > 8.6 or rr.random() < 0.5:
                    for _ in range(2):
                        p = Vector((x + rr.uniform(-0.28, 0.28), f * 4.35, B.SOFFIT + 1.05))
                        B.hull('lod', [p + Vector((0.14 * math.cos(q), 0.14 * math.sin(q), 0)) for q in (0, 2.1, 4.2)] + [p - Vector((0, 0, rr.uniform(0.35, 1.0)))])
        ledge('snieg', 15.05, 17.2, 3.95, 4.3, 1.58, 20, 0.3)
        # a sledge with furs, ready for the pass
        with B.local((25.9, 5.6, 0), 0.12):
            for y in (-1.0, 1.0):
                B.beam('drewno', (-2.4, y, 1.15), (2.0, y, 1.15), 0.24, 0.3)
                B.beam('drewno', (2.0, y, 1.15), (2.9, y, 2.1), 0.24, 0.3)
                for x in (-1.7, 0.0, 1.5):
                    B.boxr('belki', x - 0.13, x + 0.13, y - 0.13, y + 0.13, 1.2, 2.0)
                B.boxr('belki', -2.2, 2.0, y - 0.14, y + 0.14, 1.95, 2.15)
            for x in (-1.9, -1.0, -0.1, 0.8, 1.7):
                B.boxr('deski', x - 0.4, x + 0.4, -1.2, 1.2, 2.12, 2.3)
            for y, m, r in ((-0.6, 'futro', 0.55), (0.55, 'futro2', 0.6)):
                B.cyl(m, (-1.7, y, 2.3 + r * 0.9), r, 3.2, 8, rot=(0, math.pi / 2, 0))
            B.cyl('skora', (-0.9, 0, 3.1), 0.5, 1.9, 8, rot=(0, math.pi / 2, 0))
            B.beam('lina', (-0.9, -1.2, 2.3), (-0.9, 0, 3.7), 0.1)
            B.beam('lina', (-0.9, 0, 3.7), (-0.9, 1.2, 2.3), 0.1)
            drift('snieg', -0.2, 0.9, 3.0, 1.5, 1.35, math.pi, 21)
    elif piece == 'woz':
        canvas('snieg', 31, -6.2, 5.9)
        with B.local((0, 0, B.STAND)):
            ledge('snieg', -1.9, 1.9, -6.45, -5.75, 5.65, 32, 0.25)
            for x in (-3.55, 3.55):
                peak('snieg', x, -15.2, 0.42, 3.95, 4.4, 0.1)
        for i, (x, y, L, W, h, rz) in enumerate(((-4.6, 3.4, 2.8, 1.2, 1.75, math.pi / 2), (4.7, -6.5, 3.4, 1.2, 1.7, -math.pi / 2), (4.4, 4.6, 2.2, 1.3, 1.9, -math.pi / 2),
                                                 (-4.7, -11.5, 2.6, 1.2, 1.65, math.pi / 2))):
            drift('snieg', x, y, L, W, h, rz, 33 + i)
    elif piece == 'stajnia':
        for i, (x, y, L, W, h, rz) in enumerate(((-3, 5.9, 4.6, 1.6, 2.6, math.pi), (4, 5.9, 3.6, 1.5, 2.2, math.pi), (-8.5, -2.4, 2.4, 1.3, 2.0, -math.pi / 2),
                                                 (-5.6, -5.75, 2.1, 1.15, 1.15, 0), (6.4, -5.75, 1.7, 1.1, 1.0, 0))):
            drift('snieg', x, y, L, W, h, rz, 41 + i)
        ledge('snieg', -6.4, -4.2, 1.5, 3.7, 20.1, 42, 0.45)
        ledge('snieg', 8.62, 8.98, -4.3, 0.9, 2.2, 43, 0.22)
        ledge('snieg', 10.32, 10.66, -4.3, 0.9, 2.2, 44, 0.22)
        ledge('snieg', -9.7, -7.9, 1.4, 3.9, 2.8, 45, 0.3)
        B.hull('lod', [(x, y, 2.26) for x in (9.0, 10.3) for y in (-4.05, 0.65)] + [(x, y, 2.3) for x in (9.05, 10.25) for y in (-4.0, 0.6)])
    elif piece == 'tablica':
        for x0, x1 in ((-3.95, -3.2), (3.2, 3.95)):
            ledge('snieg', x0, x1, -1.5, 1.3, 1.0, 51, 0.3)
        ledge('snieg', -2.6, 2.6, -1.5, -0.5, 1.04, 52, 0.28, 2)
        drift('snieg', 0.4, 2.1, 3.8, 1.2, 1.9, math.pi, 53)
        drift('snieg', -4.4, -0.8, 1.4, 1.1, 1.6, 0.3, 54)
    elif piece == 'drogowskaz':
        peak('snieg', 0, 0, 1.15, 11.4, 12.7, 0.12)
        for a, z, L in ((math.radians(90), 9.0, 4.2), (math.radians(-60), 7.5, 3.8), (math.radians(200), 6.0, 4.0)):
            with B.local((0, 0, z), a):
                ledge('snieg', 0.6, L - 0.85, -0.78, -0.38, 0.55, round(z), 0.26, 2)
        drift('snieg', 0.2, 1.3, 2.3, 1.4, 1.35, math.pi, 61)
        drift('snieg', -0.6, -1.4, 1.7, 1.1, 1.0, 0.4, 62)
    elif piece == 'ognisko':
        awning('snieg', 71)
        x, y = B.LAMP
        peak('snieg', x, y, 1.0, 10.8, 11.9, 0.12)
        ledge('snieg', x - 0.9, x + 0.9, y - 0.9, y - 0.42, 1.9, 72, 0.3)
        ledge('snieg', x - 2.3, x - 0.5, y - 0.2, y + 0.2, 9.82, 73, 0.24)
        drift('snieg', x + 0.3, y + 1.4, 1.8, 1.0, 1.3, math.pi, 74)
        drift('snieg', 11.0, 0.2, 4.6, 1.5, 2.4, math.pi / 2, 75)
        drift('snieg', 8.2, 5.4, 2.6, 1.2, 1.9, math.pi, 76)
        drift('snieg', 8.0, -5.4, 2.4, 1.1, 1.6, 0, 77)
        ledge('snieg', -2.0, 0.3, -5.0, -4.2, 2.0, 78, 0.2)


def piach(piece):
    roofs = ROOFS.get(piece, [])
    main = max(roofs, key=lambda r: r[1][1] - r[1][0], default=None)
    if piece == 'tablica':
        sand_roof([main], 206, ridge=2, wide=(1.9, 2.3), long=(0.8, 1.2), keep=(-1.35, 1.35))
    elif main:
        axis = (main[0].to_3x3() @ Vector((1, 0, 0)))
        sand_roof([main] + [r for r in roofs if abs((r[0].to_3x3() @ Vector((1, 0, 0))).dot(axis)) < 0.5], 200)
    if piece == 'brama':
        wing_drifts('piasek', 214, 1.22)
        wing_ledges('piasek2', 213, 0.2)
        # pennants from the piers to the lamp pillars, on both faces
        for side in (-1, 1):
            pennants((side * 14.9, 3.5, 13.6), (side * 33.6, -2.2, 12.6), 9, 1.5, ('ochra', 'sztandar', 'turkus', 'bialy'))
        for side in (1,):
            pennants((side * 14.9, -3.6, 13.6), (side * 34.0, -6.4, 12.6), 9, 1.3, ('turkus', 'bialy', 'ochra', 'sztandar'))
        # the caravan's jars and a rolled carpet waiting by the wing
        for x, y, s, m in ((24.6, 5.0, 1.15, 'glina'), (26.5, 5.2, 0.95, 'glina2'), (25.7, 6.5, 0.8, 'glina')):
            jar((x, y, 0.1), s, m)
        B.cyl('turkus', (27.3, 4.2, 0.9), 0.45, 2.3, 8, rot=(-math.pi / 2, 0, 0))
        B.cyl('ochra', (27.3, 4.6, 0.9), 0.48, 0.3, 8, rot=(-math.pi / 2, 0, 0))
        B.cyl('ochra', (27.3, 5.8, 0.9), 0.48, 0.3, 8, rot=(-math.pi / 2, 0, 0))
        drift('piasek', 25.6, 5.9, 2.9, 1.4, 1.1, math.pi, 215)
    elif piece == 'woz':
        for i, (x, y, L, W, h, rz) in enumerate(((-4.5, 2.6, 4.2, 1.7, 1.75, math.pi / 2), (4.7, -5.5, 4.6, 1.5, 1.6, -math.pi / 2), (0.6, 7.6, 3.4, 1.5, 1.45, math.pi),
                                                 (-4.8, -12.5, 3.0, 1.4, 1.55, math.pi / 2))):
            drift('piasek', x, y, L, W, h, rz, 233 + i)
    elif piece == 'stajnia':
        for i, (x, y, L, W, h, rz) in enumerate(((-2.5, 6.0, 5.4, 2.0, 3.6, math.pi), (4.6, 5.9, 3.8, 1.6, 2.6, math.pi), (-8.6, -2.4, 2.8, 1.5, 2.4, -math.pi / 2), (-5.6, -5.8, 2.2, 1.25, 1.2, 0))):
            drift('piasek', x, y, L, W, h, rz, 241 + i)
        # a sun sail over the trough
        q = [(7.9, -5.0, 9.3), (7.9, 1.6, 9.3), (12.4, -4.7, 7.0), (12.4, 1.3, 7.0)]
        for i in range(4):
            t0, t1 = i / 4, (i + 1) / 4
            e = lambda a, b, t: Vector(a).lerp(Vector(b), t)
            for u0, u1, dz0, dz1 in ((0, 0.5, 0, -0.35), (0.5, 1, -0.35, 0)):
                pts = [e(q[0], q[2], u).lerp(e(q[1], q[3], u), t) + Vector((0, 0, dz)) for u, dz in ((u0, dz0), (u1, dz1)) for t in (t0, t1)]
                B.hull('ochra' if i % 2 else 'bialy', [p + Vector((0, 0, o)) for p in pts for o in (0, 0.13)])
        for y in (-4.7, 1.3):
            B.beam('drewno', (12.3, y, -1.4), (12.3, y, 7.3), 0.36)
        jar((-8.9, -4.6, 0.1), 0.95)
    elif piece == 'tablica':
        drift('piasek', 0.4, 2.2, 4.2, 1.5, 2.0, math.pi, 253)
        drift('piasek', -4.5, -0.6, 1.8, 1.4, 1.5, 0.3, 254)
        jar((4.9, -0.6, 0.1), 0.8, 'glina2')
    elif piece == 'drogowskaz':
        drift('piasek', 0.2, 1.3, 2.6, 1.7, 1.45, math.pi, 261)
        drift('piasek', -0.6, -1.4, 1.9, 1.3, 1.0, 0.4, 262)
    elif piece == 'ognisko':
        x, y = B.LAMP
        drift('piasek', x + 0.3, y + 1.3, 2.0, 1.2, 1.5, math.pi, 274)
        drift('piasek', 11.1, 0.2, 5.0, 1.8, 3.0, math.pi / 2, 275)
        drift('piasek', 8.2, 5.5, 2.8, 1.4, 2.1, math.pi, 276)
        jar((3.6, -5.6, 0.1), 0.9)
        jar((4.9, -6.2, 0.1), 0.7, 'glina2')


def morze(piece):
    if piece == 'brama':
        net(15.2, 22.6, 4.3, 11.2, 2.25, 1, 311)
        net(-27.4, -21.9, 4.2, 10.8, -0.25, -1, 312, 4)
        for x, s in ((26.6, 1), (27.3, 2), (22.6, 3)):       # floats on their cords from the rail
            B.beam('lina', (x, 2.45, 9.5), (x, 2.45, 7.2 - 0.4 * s), 0.09)
            B.ell('plawik' if s % 2 else 'plawik2', (x, 2.55, 6.7 - 0.4 * s), (0.45, 0.45, 0.62), 7, 4)
        # crab pots, a coil of rope, an anchor leaning on the right pier's foot
        for x, y, z, r in ((24.7, 5.3, 0.2, 0.1), (26.9, 5.2, 0.2, -0.15), (25.7, 5.2, 2.0, 0.3)):
            with B.local((x, y, z), r):
                B.boxr('drewno', -0.95, 0.95, -0.7, 0.7, -0.9 if z < 1 else 0.0, 0.16)
                arc = [(0.68 * math.cos(math.pi * i / 5), 0.16 + 1.5 * math.sin(math.pi * i / 5)) for i in range(6)]
                for xx in (-0.88, 0, 0.88):
                    for (a, b), (c, d) in zip(arc, arc[1:]):
                        B.beam('wiklina', (xx, a, b), (xx, c, d), 0.12)
                for a, b in arc[1:-1]:
                    B.beam('wiklina', (-0.95, a, b), (0.95, a, b), 0.09)
                B.hull('siec', [(xx, a * 0.9, 0.16 + (b - 0.16) * 0.9) for xx in (-0.84, 0.84) for a, b in arc])
        coil('lina', (22.6, 5.6, 0.7), 0.85, 9, 3, 0.32)
        with B.local((-13.2, -4.55, 0), 0):
            B.beam('metal', (0, 0.0, 0.6), (0.3, 0.75, 5.4), 0.34)
            q = [(1.75 * math.sin(a), -0.05 + 0.0 * a, 2.2 - 1.85 * math.cos(a)) for a in [math.radians(d) for d in (-78, -40, 0, 40, 78)]]
            for a, b in zip(q, q[1:]):
                B.beam('metal', a, b, 0.32)
            for s, p in ((-1, q[0]), (1, q[-1])):
                B.hull('metal', [(p[0] + s * 0.42, p[1], p[2] + 0.1), (p[0] - s * 0.45, p[1], p[2] + 0.1), (p[0], p[1] - 0.12, p[2] + 0.75), (p[0], p[1] + 0.12, p[2] + 0.75), (p[0], p[1], p[2] - 0.2)])
            r = [Vector((0.32 + 0.42 * math.cos(2 * math.pi * i / 7), 0.8, 5.75 + 0.42 * math.sin(2 * math.pi * i / 7))) for i in range(7)]
            for a, b in zip(r, r[1:] + r[:1]):
                B.beam('metal', a, b, 0.14)
        for x, l in ((-27.6, 0.4), (-28.3, 0.1)):    # a pair of oars against the left wing's stakes
            B.beam('stare', (x, -2.0, -0.6), (x + l, -0.35, 11.0), 0.26)
            B.hull('stare', [(x + l + u, -0.33 + v, z) for u, z in ((-0.12, 10.2), (0.12, 10.2), (-0.42, 11.4), (0.42, 11.4), (-0.34, 13.0), (0.34, 13.0)) for v in (-0.07, 0.07)])
    elif piece == 'woz':
        with B.local((0, 0, B.STAND)):
            for i, y in enumerate((-3.6, 0.9, 3.6)):
                B.beam('lina', (3.05, y, 5.2), (3.05, y, 4.5), 0.08)
                B.ell('plawik' if i % 2 else 'plawik2', (3.12, y, 4.1), (0.3, 0.34, 0.44), 6, 4)
        coil('lina', (3.1, 4.9, B.STAND), 0.6, 8, 2, 0.24)
    elif piece == 'stajnia':
        net(-6.6, 1.2, 3.0, 9.0, 4.95, 1, 341, 5)
        with B.local((-7.55, 0, 0), -math.pi / 2):
            B.beam('stare', (-3.6, -0.9, 0.2), (-3.2, -0.35, 9.6), 0.24)
            B.hull('stare', [(-3.2 + u, -0.33 + v, z) for u, z in ((-0.12, 9.0), (0.12, 9.0), (-0.4, 10.0), (0.4, 10.0), (-0.32, 11.2), (0.32, 11.2)) for v in (-0.07, 0.07)])
        coil('lina', (-8.6, -4.9, 0.6), 0.7, 9, 3, 0.28)
    elif piece == 'tablica':
        for x in (-3.75, 3.75):
            B.beam('lina', (x, -1.9, 8.8), (x, -1.9, 7.4), 0.08)
            B.ell('plawik' if x < 0 else 'plawik2', (x, -1.9, 6.95), (0.36, 0.36, 0.5), 6, 4)
        coil('lina', (3.0, -0.95, 1.02), 0.48, 8, 2, 0.2)
    elif piece == 'drogowskaz':
        for z in (3.4, 3.7, 4.0):
            B.beam('lina', (-0.6, -0.6, z), (0.6, -0.6, z + 0.08), 0.24)
            B.beam('lina', (0.6, -0.6, z + 0.08), (0.6, 0.6, z + 0.16), 0.24)
            B.beam('lina', (0.6, 0.6, z + 0.16), (-0.6, 0.6, z + 0.24), 0.24)
            B.beam('lina', (-0.6, 0.6, z + 0.24), (-0.6, -0.6, z + 0.3), 0.24)
        B.beam('lina', (0.6, -0.65, 3.6), (0.8, -0.75, 2.4), 0.09)
        B.ell('plawik', (0.82, -0.78, 1.95), (0.36, 0.36, 0.52), 7, 4)
    elif piece == 'ognisko':
        # the catch drying on a line before the shelter's end
        for y in (6.3, 10.2):
            B.beam('drewno', (7.6, y, -1.5), (7.6, y, 6.2), 0.36)
        q = sag((7.6, 6.3, 5.9), (7.6, 10.2, 5.9), 4, 0.3)
        for a, b in zip(q, q[1:]):
            B.beam('lina', a, b, 0.1)
        for i in range(5):
            y = 6.9 + i * 0.7
            z = 5.75 - 0.25 * math.sin(math.pi * (i + 0.8) / 5.6)
            m = 'plawik2' if i % 2 else 'siec'
            B.hull(m, [(7.6, y, z), (7.42, y, z - 0.7), (7.78, y, z - 0.7), (7.6, y - 0.26, z - 0.8), (7.6, y + 0.26, z - 0.8), (7.6, y, z - 1.6)])
            B.hull(m, [(7.6, y, z - 1.45), (7.57, y - 0.3, z - 2.0), (7.63, y - 0.3, z - 2.0), (7.57, y + 0.3, z - 2.0), (7.63, y + 0.3, z - 2.0)])
        coil('lina', (3.7, -5.4, 0.6), 0.8, 9, 3, 0.3)


def las(piece):
    roofs = ROOFS.get(piece, [])
    for i, r in enumerate(roofs):
        big = r[1][1] - r[1][0] > 9
        patches(r, 400 + i, 'mech', 18 if big else 5, 0.08, (1.0, 2.9) if big else (0.8, 1.8), 0.85)
    if piece == 'brama':
        wing_ledges('mech', 413, 0.2)
        ivy(B.TX - 2.6, 0.2, 15.0, B.TY + B.TH, 1, 422, 1.9, 40)
        ivy(B.TX - 2.9, 0.2, 12.0, B.TY - B.TH, -1, 423, 1.6, 26)
        ivy(B.TY + 0.6, 0.2, 14.0, B.TX - B.TH, -1, 424, 2.4, 40, across='y')
        ivy(1.2, 0.4, 13.5, 14.4, 1, 425, 1.5, 30, across='y')
        for side in (-1, 1):
            for f, x in ((1, 19.5), (-1, 16.2 if side > 0 else 25.0)):   # lanterns on the palisade, both faces
                y = 1.85 if f > 0 else 0.1
                B.hung_lantern(side * x, y, 10.6, f, reach=1.5, size=1.2, rng=20)
        # a stump with mushrooms and a lamp on it
        B.cyl('kora', (25.9, 5.3, -1.6), 1.5, 3.3, 8, 1.15)
        B.cyl('sloj', (25.9, 5.3, 1.68), 1.05, 0.08, 8)
        B.lantern((25.7, 5.3, 2.62), 1.25, 200, 16)
        for i, (x, y, s) in enumerate(((23.9, 5.4, 1.2), (27.5, 5.9, 1.0), (-15.8, 9.0, 0.9), (33.0, -1.2, 1.1), (-27.2, 3.6, 1.0))):
            mushrooms((x, y, 0.35), s, 431 + i)
        for i, (x, y, s) in enumerate(((22.4, 3.2, 1.7), (28.7, 3.6, 1.9), (-19.6, 9.4, 1.6), (-29.0, 3.4, 1.8), (-31.5, 1.6, 1.5), (31.9, 1.0, 1.6), (-24.2, -1.8, 1.7), (12.6, -4.6, 1.3))):
            fern((x, y, 0.4), s, 441 + i)
    elif piece == 'woz':
        for i, (x, y, s) in enumerate(((-6.4, 3.0, 1.3), (6.5, -9.0, 1.3), (5.8, 5.6, 1.4))):
            fern((x, y, 0.5), s, 451 + i)
        for i, (x0, x1, y0, y1) in enumerate(((-4.0, -2.6, -3.0, 0.2), (2.6, 4.0, -13.5, -10.5), (-3.9, -2.2, -18.0, -16.6))):
            ledge('mech', x0, x1, y0, y1, B.STAND, 455 + i, 0.09)
    elif piece == 'stajnia':
        ivy(-3.0, 0.4, 9.2, 4.85, 1, 461, 2.4, 40)
        ivy(3.4, 0.3, 9.0, -7.3, -1, 462, 1.0, 24, across='y')
        with B.local((7.4, 0, 0), math.pi / 2):
            B.hung_lantern(2.6, 0, 8.6, -1, reach=1.5, size=1.15, rng=18)
        with B.local((-7.4, 0, 0), -math.pi / 2):
            B.hung_lantern(-3.6, 0, 9.4, -1, reach=1.5, size=1.15, rng=18)
        for i, (x, y, s) in enumerate(((-8.8, -4.6, 1.6), (-4.6, 6.4, 1.8), (3.0, 6.3, 1.5), (8.4, 3.2, 1.6))):
            fern((x, y, 0.4), s, 465 + i)
        mushrooms((-1.2, 6.2, 0.35), 1.1, 469)
    elif piece == 'tablica':
        ledge('mech', -3.9, -2.4, -1.5, 1.3, 1.0, 471, 0.12)
        fern((-4.9, 0.4, 0.4), 1.5, 472)
        fern((4.7, 1.2, 0.4), 1.3, 473)
        with B.local((-3.4, 0, 0), -math.pi / 2):
            B.hung_lantern(0, 0, 7.2, -1, reach=1.1, size=0.95, rng=16)
    elif piece == 'drogowskaz':
        fern((1.7, 1.0, 0.3), 1.4, 481)
        mushrooms((-1.7, -0.9, 0.3), 1.0, 482, 5)
        ledge('mech', -0.9, 0.9, -1.3, -0.5, 1.15, 483, 0.12)
    elif piece == 'ognisko':
        x, y = B.LAMP
        fern((x + 1.6, y + 0.6, 0.4), 1.3, 491)
        fern((10.9, 4.6, 0.4), 1.7, 492)
        fern((10.9, -4.2, 0.4), 1.5, 493)
        mushrooms((4.4, 5.9, 0.35), 1.1, 494, 5)
        for s in (-1, 1):       # lanterns at the shelter's front corners
            B.beam('metal', (4.4, s * 4.3, 8.75), (4.4, s * 4.3, 7.4), 0.09)
            B.lantern((4.4, s * 4.3, 6.55), 0.85, 160, 15)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    note()
    for land in LANDS:
        for piece, (c, rz) in B.LAYOUT.items():
            B.G = '%s_%s' % (land, piece)
            with B.local(c, rz):
                globals()[land](piece)
    coll = bpy.data.collections.new('krainy')
    bpy.context.scene.collection.children.link(coll)
    objs = B.build_groups(coll)
    total = {}
    for o in objs:
        o.name = o.data.name = o.name.replace('posterunek_', 'kraina_')
        n = B.tris([o])
        land = o.name.split('_')[1]
        total[land] = total.get(land, 0) + n
        print('OBJ %-28s tris %5d mats %d' % (o.name, n, len(o.data.materials)))
        o.select_set(True)
    print('TRIS', total, sum(total.values()))
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'krainy.glb'), use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')


if __name__ == '__main__':
    main()
