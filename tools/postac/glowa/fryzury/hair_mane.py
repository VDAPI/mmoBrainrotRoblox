"""hair_mane ("Grzywa"): a chieftain's lion mane. Big locks combed back off the whole forehead, tight over the ears,
then bursting out behind them: three ragged tiers that end on the nape, the shoulders and the upper back. From each temple a
thin braid runs over the ear into the mane's front edge and hangs there in a gold ring.

A lock = points on the skull (azimuth, elevation, lift: 0 = the front, 90 = +X, 180 = the back), then points of the
mane's outline (azimuth, z, scale)."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from fryzury.hair_long import spline, strand
from fryzury.hair_short import guide
from fryzury.hair_slicked import bends, tress
from fryzury.hair_warrior import cuff

LINE = w.Hairline({0: 0.375, 14: 0.355, 30: 0.380, 46: 0.300, 60: 0.18, 73: 0.00, 82: 0.05, 95: 0.14, 110: 0.10,
                   124: -0.14, 150: -0.31, 180: -0.33})
# the mane's outline: z, half width, depth behind
OUT = np.array([(0.22, 0.575, 0.575), (0.10, 0.612, 0.597), (-0.08, 0.790, 0.775), (-0.30, 0.960, 0.920),
                (-0.55, 0.980, 0.940), (-0.80, 0.860, 0.860), (-1.10, 0.680, 0.760), (-1.45, 0.480, 0.700)])[::-1]


def out(az, z, r=1.0):
    a = math.radians(az)
    W, D = np.interp(z, OUT[:, 0], OUT[:, 1]), np.interp(z, OUT[:, 0], OUT[:, 2])
    return V(W * math.sin(a) * r, D * math.cos(a) * r, z)


def course(s, head, tail, n, gap=0.05):
    """The path through both sets of points, `gap` off the head and the shoulders; `s` -1 mirrors it."""
    H = guide([(s * a, e, h) for a, e, h in head], 24)
    P = spline(np.vstack([H[::4], H[-1:]] + [out(s * a, z, r)[None] for a, z, r in tail]), 60)
    for i in range(14, 60):
        for _ in range(4):
            d, g = w.GRID.at(w.GRID.solid, P[i])
            if d >= gap:
                break
            P[i] = P[i] + unit(g) * (gap - d)
    P[:, 1] = np.maximum(P[:, 1], -0.612 - 0.6 * np.maximum(0.10 - P[:, 2], 0))  # helmets: the back above the ears
    for _ in range(8):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return bends(P, n)


def lining(k):
    """The dark mass inside: a sheet from over the ears' backs to the shoulders pleated, with a jagged hem, both
    sides (its inside is what shows beside the neck from the front)."""
    azs, rows = np.linspace(104, 256, 15), np.linspace(0, 1, 5)
    G = []
    for i, az in enumerate(azs):
        hem = -0.66 - 0.26 * abs(math.cos(math.radians(az))) + 0.09 * (-1) ** i
        for r in rows:
            p = out(az, 0.12 + (hem - 0.12) * r, 0.84 - 0.10 * r - 0.09 * (i % 2) * min(1, 2 * r))
            for _ in range(4):
                d, g = w.GRID.at(w.GRID.solid, p)
                if d >= 0.05:
                    break
                p = p + unit(g) * (0.05 - d)
            G.append(p)
    n, m = len(azs), len(rows)
    v = np.array(G)
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    q = f[len(f) // 2]
    if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] > 0:
        f = [q[::-1] for q in f]
    f = [t for a, b, c, d in f for t in ((a, b, c), (a, c, d))]  # both sheets must fold along the same diagonal
    uv = np.stack([np.repeat(np.linspace(0, 4, n)[:, None], m, 1), np.repeat((0.85 - 0.6 * rows)[None], n, 0)], -1)
    uv = uv.reshape(-1, 2)
    nn = w.vertex_normals(v, f)
    k.add("hairdark", v, nn, uv, f)
    k.add("hairdark", v - nn * 0.012, -nn, uv, [q[::-1] for q in f])


def temple_braid(k, s, head, tail, width, turns, ring):
    """Three crossing strands, a gold ring at `ring` of the length, a tuft under it."""
    n = 25
    C = course(s, head, tail, 60)
    C = spline(C, n)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(C, axis=0))
    f = smooth((C[:, 2] + 0.05) / 0.2)[:, None]
    U = unit(w.HEAD.normal(C, 0.06) * f + unit(C * V(1, 1, 0)) * (1 - f))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    g = (0.5 + 0.5 * smooth(t / 0.15))[:, None] * width
    for i in range(3):
        a = 2 * math.pi * (t * turns + i / 3)
        strand(k, C + S * np.sin(a)[:, None] * g * 0.32 + U * np.sin(2 * a)[:, None] * g * 0.15, width * 0.62,
               width * 0.42, top=3, root=0.5, belly=0.15, tip=0.75, role="hairlight" if i == 0 else "hair")
    d = T[-1]
    tress(k, C[-1] + d * np.linspace(-0.03, 0.21, 5)[:, None], width * 1.05, width * 0.45, root=0.5, belly=0.4, prof=4)
    cuff(k, C[-1], d, width * 0.56, width * 0.75, role="gold", n=9)


def build(seed=5):
    k = w.Kit(seed)
    k.cap(LINE, top=0.045, band=0.22, nt=24, ns=7, role="hairdark")
    lining(k)

    def lay(s, head, tail, wd, th=0.065, n=12, role="hair", ridge=0.3, **kw):
        kw = {"root": 0.35, "belly": 0.55, "tip": 0.05, "arch": 0.55} | kw
        tress(k, course(s, head, tail, n), wd, th, role, ridge=s * ridge, **kw)

    # tier 1, the longest: from under the crown to the shoulders and the upper back
    for s, az, z, wd, da, role in ((1, 117, -0.80, 0.34, -4, "hair"), (1, 138, -1.10, 0.36, 5, "hairdark"),
                                   (1, 160, -1.34, 0.38, -5, "hairdark"), (-1, 178, -1.16, 0.36, 5, "hairdark"),
                                   (-1, 156, -1.44, 0.40, -5, "hair"), (-1, 134, -1.02, 0.36, 5, "hairdark"),
                                   (-1, 116, -0.88, 0.32, -4, "hair")):
        lay(s, [(az, 26, 0.0), (az, 8, 0.02)],
            [(az, -0.24, 0.83), (az - da, 0.55 * z - 0.05, 0.90), (az + da * 0.6, 0.86 * z, 0.92), (az + da, z, 1.04)],
            wd, 0.07, 8, role, root=0.6, belly=0.5, prof=4)
    # tier 2, the big ones: off the forehead over the whole head, ends round the shoulders
    for s, a0, e0, q, az, z, wd, da, root, role in (
            (1, 45, 31, 50, 121, -0.62, 0.38, -5, 0.35, "hair"), (1, 27, 42, 29, 146, -0.92, 0.42, 5, 0.52, "hair"),
            (1, 3, 40, 6, 174, -0.98, 0.44, -5, 0.55, "hair"), (-1, 19, 42, 18, 160, -0.74, 0.36, 6, 0.30, "hairlight"),
            (-1, 34, 38, 36, 138, -1.00, 0.42, -5, 0.45, "hair"), (-1, 50, 28, 53, 119, -0.68, 0.38, 5, 0.35, "hair")):
        lay(s, [(a0, e0, -0.02), (a0 + 6 + q * 0.1, e0 + 11, 0.085), (95, 90 - q, 0.040), (az, 30, 0.045)],
            [(az, 0.02, 0.93), (az - da, 0.42 * z, 1.01), (az + da * 0.3, 0.80 * z, 1.01), (az + da * 1.6, z, 1.10)],
            wd, 0.080, 13, role, root=root, belly=0.62)
    # tier 3, short: the crown's layer, tips thrown out
    for s, a0, e0, q, az, z, wd, da, role in (
            (1, 36, 52, 41, 128, -0.30, 0.31, 7, "hair"), (1, 14, 55, 17, 161, -0.52, 0.34, -7, "hairlight"),
            (-1, 8, 54, 9, 171, -0.26, 0.28, 7, "hair"), (-1, 28, 52, 29, 145, -0.50, 0.33, -7, "hair"),
            (-1, 42, 46, 46, 124, -0.24, 0.26, 6, "hairlight")):
        lay(s, [(a0, e0, 0.02), (95, 90 - q, 0.074), (az, 34, 0.090)],
            [(az, 0.06, 0.98), (az - da * 0.6, 0.5 * z - 0.02, 1.12), (az + da, z - 0.04, 1.17)], wd, 0.07, 11, role,
            root=0.25, belly=0.6)
    for s in (1, -1):
        j = 0.05 * s
        # the temple, over the ear and out behind it
        lay(s, [(59, 20, -0.015), (73, 22, 0.030), (94, 20, 0.040), (114, 10, 0.06)],
            [(117, -0.12, 0.98), (115, -0.36 + j, 1.02), (117, -0.62 + j, 1.08)], 0.36, 0.11, 11, belly=0.62, tip=0.08)
        lay(s, [(66, 9, -0.015), (76, 17, 0.025), (92, 19, 0.040), (111, 8, 0.05)],
            [(117, -0.20, 0.84), (114, -0.45, 0.82), (112, -0.76 - j, 0.84)], 0.34, 0.11, 10, belly=0.65, prof=4)
        temple_braid(k, s, [(55, 27, 0.0), (72, 34, 0.078), (94, 32, 0.098), (108, 20, 0.105)],
                     [(107, 0.02, 1.02), (103, -0.22, 0.95), (102, -0.50 + 0.6 * j, 0.90)], 0.115, 3.6, 1)
    # thin strays that break the outline
    for s, head, tail, wd in (
            (1, [(12, 44, 0.0), (60, 72, 0.10), (150, 40, 0.10)],
             [(150, 0.0, 1.05), (146, -0.36, 1.14), (152, -0.66, 1.26)], 0.08),
            (1, [(130, 30, 0.08), (130, 15, 0.09)], [(127, -0.3, 1.04), (122, -0.6, 1.06), (118, -0.86, 1.22)], 0.08),
            (-1, [(176, 24, 0.06), (177, 8, 0.095)], [(178, -0.4, 1.04), (184, -0.9, 1.04), (178, -1.22, 1.14)], 0.09)):
        lay(s, head, tail, wd, 0.030, 9, prof=3, root=0.2)
    return k
