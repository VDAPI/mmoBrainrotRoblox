"""hair_braid ("Długie z warkoczem"): loose hair to the shoulder blades, tucked behind the ears; from both temples a
braid runs round the head like a crown, the two meet at the back in a gold ring with a stone and go on as one heavy
braid down the middle of the back, over the loose hair.

Three layers: the top (from the parting back under the crown braid), the loose hair (out from under the crown braid,
down the outline), the braids. A guide point = azimuth, elevation, lift (0 = the front, 90 = +X, 180 = the back); an
outline point = azimuth, z, out."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from .hair_bob import tress
from .hair_long import spline
from .hair_short import guide
from .hair_warrior import cuff

LINE = w.Hairline({0: 0.335, 14: 0.340, 30: 0.325, 45: 0.285, 60: 0.225, 73: 0.17, 84: 0.18, 96: 0.17, 110: 0.10,
                   124: -0.14, 150: -0.35, 180: -0.37})
# the loose hair's outline: z, half width, depth behind
OUT = np.array([(0.15, 0.530, 0.545), (-0.12, 0.565, 0.565), (-0.38, 0.535, 0.520), (-0.62, 0.555, 0.510),
                (-0.90, 0.660, 0.530), (-1.15, 0.680, 0.545), (-1.45, 0.560, 0.530)])[::-1]
# the crown braid's middle line, from the temple to the ring
CROWN = [(31, 40, -0.015), (44, 38, 0.030), (62, 36, 0.062), (88, 34, 0.078), (116, 31, 0.085), (142, 23, 0.088),
         (163, 9, 0.062), (177, -2, 0.085)]


# how far the outfits reach round the shoulders (the priest's hood, the hunter's cloak): radius by azimuth and z; the
# loose hair goes over them
WEAR_AZ = np.array([100, 110, 120, 130, 140, 150, 160, 170, 180])
WEAR_Z = np.array([-0.5, -0.6, -0.7, -0.8, -0.9, -1.0, -1.1, -1.2, -1.3])
WEAR = np.array([(0.64, 0.63, 0.59, 0.30, 0.24, 0.23, 0.23, 0.23, 0.22), (0.70, 0.73, 0.74, 0.68, 0.55, 0.51, 0.48, 0.47, 0.46),
                 (0.75, 0.76, 0.77, 0.74, 0.68, 0.62, 0.56, 0.52, 0.51), (0.80, 0.80, 0.80, 0.82, 0.74, 0.64, 0.60, 0.56, 0.55),
                 (0.84, 0.84, 0.83, 0.82, 0.78, 0.73, 0.67, 0.59, 0.55), (0.90, 0.90, 0.88, 0.86, 0.82, 0.76, 0.69, 0.65, 0.63),
                 (0.94, 0.94, 0.92, 0.90, 0.86, 0.80, 0.72, 0.64, 0.59), (0.96, 0.96, 0.94, 0.92, 0.88, 0.82, 0.74, 0.66, 0.61),
                 (0.98, 0.98, 0.96, 0.94, 0.89, 0.83, 0.76, 0.67, 0.62)])


def wear(az, z):
    """The outfit's radius at (az, z), with a slope hair can follow above its brim."""
    az = np.clip(180 - abs(180 - az % 360), 100, 180)
    row = np.array([np.interp(az, WEAR_AZ, x) for x in WEAR])
    return float(np.max(row - 0.8 * np.abs(z - WEAR_Z)))


def over(p, gap):
    """p moved out until it is `gap` over the outfit."""
    x = math.hypot(p[0], p[1])
    out = max(x, wear(math.degrees(math.atan2(p[0], p[1])), p[2]) + gap)
    return V(p[0] * out / x, p[1] * out / x, p[2])


def outline(az, z, out=0.0):
    a = math.radians(az)
    r = [np.interp(z, OUT[:, 0], OUT[:, i]) + out for i in (1, 2)]
    return V(r[0] * math.sin(a), r[1] * math.cos(a) - 0.01, z)


def fall(head, down, n, gap=0.07, rise=0.03):
    """A path over the skull, then down the outline, `gap` off the neck and the shoulders, `rise` over the outfit."""
    P = np.vstack([guide(head, 7), [outline(*q) for q in down]])
    P = spline(P, 5 * n)
    for i in range(len(P)):
        for _ in range(4 if P[i][2] < -0.10 else 0):
            d, g = w.GRID.at(w.GRID.solid, P[i])
            if d >= gap:
                break
            P[i] = P[i] + unit(g) * (gap - d)
    free = smooth((0.05 - P[1:-1, 2:]) / 0.15)  # off the head: long soft waves; on it the path keeps its lift
    for i in range(44):
        Q = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        P[1:-1] += (Q - P[1:-1]) * (1 if i < 8 else free)
        if i % 6 == 1:
            P = np.array([over(p, rise) if p[2] < -0.10 else p for p in P])
    return bends(P, n)


def bends(P, n, k=0.16):
    """n points along P, closer together where it turns."""
    d = np.diff(P, axis=0)
    step = np.linalg.norm(d, axis=-1)
    T = unit(d)
    turn = np.concatenate([[0], np.linalg.norm(np.diff(T, axis=0), axis=-1)])
    turn = np.convolve(np.pad(turn, 4, mode="edge"), np.ones(9) / 9, "valid")
    L = np.concatenate([[0], np.cumsum(step + k * turn)])
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, P[:, i]) for i in range(3)], -1)


def ply(k, P, U, width, thick, v, role, prof=5):
    """One strand of a braid: a rounded back over deep sides, open underneath (it lies on hair)."""
    n = len(P)
    T = unit(np.gradient(P, axis=0))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    c = np.linspace(-1, 1, prof)
    x = np.sign(c) * np.abs(c) ** 0.8
    y = 1.55 * np.sqrt(np.clip(1 - np.abs(c) ** 2.6, 0, 1)) - 0.55
    Q = P[:, None] + S[:, None] * (x[None] * width[:, None] / 2)[..., None] + U[:, None] * (y[None] * thick[:, None])[..., None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    uv = np.stack([np.broadcast_to(k.rand(0, 1) + (c + 1) / 2 * width.max() / 0.36, (n, prof)),
                   np.repeat((v[0] + (v[1] - v[0]) * L / L[-1])[:, None], prof, 1)], -1).reshape(-1, 2)
    f = [(i * prof + j, i * prof + j + 1, (i + 1) * prof + j + 1, (i + 1) * prof + j)
         for i in range(n - 1) for j in range(prof - 1)]
    vs, q = Q.reshape(-1, 3), f[(prof - 1) // 2]
    if np.cross(vs[q[1]] - vs[q[0]], vs[q[2]] - vs[q[0]]) @ U[0] < 0:
        f = [i[::-1] for i in f]
    k.add(role, vs, w.vertex_normals(vs, f), uv, f)


def braid(k, C, U, width, turns, roles, v=(0.60, 0.10), prof=5, phase=0.0, deep=0.30, thick=0.36):
    """Three strands crossing along C; `width` = per point."""
    t = np.linspace(0, 1, len(C))
    T = unit(np.gradient(C, axis=0))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    for q in range(3):
        a = 2 * math.pi * (t * turns + q / 3) + phase
        P = C + S * (np.sin(a) * width * 0.29)[:, None] + U * (np.sin(2 * a) * width * deep / 2)[:, None]
        ply(k, P, U + S * (np.sin(a) * 0.45)[:, None], width * 0.56, width * thick * 0.62, v, roles[q], prof)


def curtain(k):
    """The dark mass under the loose hair."""
    azs, rows = np.linspace(101, 259, 11), np.linspace(0, 1, 5)
    G = []
    for i, az in enumerate(azs):
        hem = -0.86 + 0.05 * math.cos(i * 2.5) - 0.14 * math.cos(math.radians(az)) ** 2 + 0.04
        hem += 0.10 * (i in (0, 10))
        col = []
        for z in 0.05 + (hem - 0.05) * rows:
            # the sides turn to the back above the shoulders
            turn = az + (180 - az) * 0.42 * float(smooth((-0.10 - z) / 0.50))
            p = outline(turn, z, -0.045 + 0.040 * (i in (0, 10)))
            for _ in range(4 if z < -0.2 else 0):
                d, g = w.GRID.at(w.GRID.solid, p)
                if d >= 0.05:
                    break
                p = p + unit(g) * (0.05 - d)
            col.append(over(p, 0.0) if z < -0.2 else p)
        G.append(col)
    n, m = len(azs), len(rows)
    v = np.array(G).reshape(-1, 3)
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    uv = np.stack([np.repeat(np.linspace(0, 3, n)[:, None], m, 1), np.repeat((0.85 - 0.6 * rows)[None], n, 0)],
                  -1).reshape(-1, 2)
    q = f[len(f) // 2]
    if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] > 0:
        f = [q[::-1] for q in f]
    nn = w.vertex_normals(v, f)
    k.add("hairdark", v, nn, uv, f)
    k.add("hairdark", v - nn * 0.012, -nn, uv, [q[::-1] for q in f])


def brooch(k, c, out, r):
    """A four-pointed gold star with a stone, on the ring."""
    a = unit(np.cross(out, V(0, 0, 1)))
    b = np.cross(a, out)
    th = np.linspace(0, 2 * math.pi, 8, endpoint=False)
    arm = np.array([1.0, 0.62, 1.18, 0.62] * 2)

    def rim(x, h):
        return c + (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) * np.broadcast_to(x, 8)[:, None] + out * h

    def side(i):
        return [(i + j, i + (j + 1) % 8, i + 8 + (j + 1) % 8, i + 8 + j) for j in range(8)]
    v = np.vstack([rim(arm * r, -0.03), rim(arm * r, 0.010), rim(0.55 * r, 0.026)])
    k.closed("gold", v, np.full((24, 2), 0.5), side(0) + side(8) + [tuple(range(16, 24))])
    v = np.vstack([rim(0.46 * r, 0.02), rim(0.40 * r, 0.042), rim(0.20 * r, 0.054)])
    k.closed("gem", v, np.full((24, 2), 0.5), side(0) + side(8) + [tuple(range(16, 24))])


SOFT = dict(tip=0.16, sharp=2.0, belly=0.60)


def build(seed=5):
    k = w.Kit(seed)
    k.cap(LINE, top=0.045, band=0.24, nt=26, ns=6, role="hairdark")
    curtain(k)

    def lay(head, down, width, thick, n=13, role="hair", under=False, rise=0.03, **kw):
        P = fall(head, down, n, rise=rise) if down else guide(head, n)
        tress(k, P, width, thick, role, under=under, **kw)

    def under_crown(az):
        """The crown braid's elevation: loose hair starts under it, else its blunt dark roots show above."""
        return float(np.interp(min(az, 360 - az), [c[0] for c in CROWN], [c[1] for c in CROWN]))

    # the loose hair, the under layer: out from under the crown braid down to the shoulder blades
    for a0, a1, a2, hem, wd, role in (
            (110, 118, 144, -0.98, 0.31, "hair"), (136, 141, 154, -1.12, 0.34, "hair"),
            (222, 218, 205, -1.16, 0.34, "hair"), (250, 241, 217, -0.95, 0.31, "hair")):
        e = under_crown(a0)
        lay([(a0, e, 0.02), (a1, min(20, e - 9), 0.035), (a1, 2, 0.035)],
            [(a1 + (a2 - a1) * q, z, o) for q, z, o in ((0.08, -0.16, -0.015), (0.35, -0.38, 0), (0.75, -0.62, 0),
                                                        (0.85, -0.82, 0), (1, hem, 0))],
            wd, 0.055, 10, role, ridge=k.rand(-0.4, 0.4), **SOFT)
    lay([(180, 0, 0.03), (180, -10, 0.03)], [(180, -0.45, 0), (178, -0.80, 0), (179, -1.20, 0)], 0.40, 0.05, 7, "hairdark", **SOFT)
    # over it, big S locks, ends at different heights; the two beside the heavy braid are dark, so it stands out
    for a0, a1, a2, a3, hem, wd, role in (
            (116, 125, 143, 146, -1.07, 0.30, "hair"), (142, 153, 158, 163, -1.24, 0.31, "hairdark"),
            (218, 207, 202, 197, -1.18, 0.31, "hairdark"), (240, 235, 218, 214, -1.02, 0.30, "hair")):
        e = under_crown(a0)
        lay([(a0, e, 0.03), (a1, min(18, e - 9), 0.060), (a1, 0, 0.065)],
            [(a1, -0.16, 0.025), ((a1 + a2) / 2, -0.38, 0.045), (a2, -0.62, 0.025), (a2 * 0.8 + a3 * 0.2, -0.84, 0.03),
             (a3, hem, 0.030)], wd, 0.070, 14, role, rise=0.055, ridge=k.rand(-0.4, 0.4), **SOFT)
    # middle ones in the valleys, with the big ones
    for a0, a1, a2, a3, hem, wd, role in (
            (132, 140, 149, 153, -0.98, 0.17, "hairlight"), (229, 222, 212, 207, -0.90, 0.16, "hairlight")):
        lay([(a0, under_crown(a0), 0.04), (a1, 12, 0.088)],
            [(a1, -0.14, 0.060), ((a1 + a2) / 2, -0.36, 0.088), (a2, -0.62, 0.090), (a3, hem, 0.09)],
            wd, 0.038, 14, role, rise=0.10, prof=4, root=0.2, tip=0.08)

    # the top: from the parting back and down, under the crown braid
    for s in (1, -1):
        def top(pts, *a, **kw):
            lay([(s * x, y, z) for x, y, z in pts], [], *a, **kw)
        full = dict(root=0.55, tip=0.35, belly=0.6, sharp=3.0)
        top([(3, 41, -0.012), (24, 47, 0.045), (62, 49, 0.055), (104, 36, 0.040), (111, 28, 0.012)], 0.24, 0.050, 10, ridge=0.4 * s, **full)
        top([(5, 52, 0.000), (40, 60, 0.058), (92, 57, 0.062), (129, 31, 0.044), (137, 19, 0.014)], 0.31, 0.055, 10, ridge=0.4 * s, **full)
        top([(8, 66, 0.000), (62, 74, 0.060), (128, 60, 0.064), (145, 25, 0.046), (150, 10, 0.014)], 0.33, 0.055, 10, ridge=0.4 * s,
            role="hairlight" if s < 0 else "hair", **full)
        top([(20, 82, 0.000), (120, 79, 0.055), (164, 55, 0.066), (170, 13, 0.042), (172, 1, 0.012)], 0.30, 0.055, 10, ridge=0.4 * s, **full)
        # under the braid, over the ear, tucked behind it
        lay([(s * 50, 29, -0.012), (s * 74, 24, 0.024), (s * 96, 18, 0.034), (s * 108, 4, 0.050)],
            [(s * 113, -0.16, -0.010), (s * 121, -0.38, -0.010), (s * 135, -0.62, 0), (s * 142, -0.86 - 0.05 * s, 0)],
            0.25, 0.050, 14, under=True, ridge=0.3 * s, root=0.5, **SOFT)
    # the hairline from the parting to the temple
    for s in (1, -1):
        tress(k, guide([(s * 2.2, 43, 0.004), (s * 18, 41, 0.030), (s * 36, 37, 0.020)], 5), 0.13, 0.026, "hair", prof=4,
              under=False, root=0.6, tip=0.4)
        tress(k, guide([(s * -0.6, 39.5, 0.002 + 0.003 * s), (s * 20, 35.5, 0.022), (s * 40, 28, 0.026), (s * 60, 21, 0.014)], 7), 0.12, 0.028,
              "hair", prof=4, under=False, root=0.6, tip=0.3)
    # short hairs that break the line at the forehead, not alike
    for az, e0, turn, e1, wd in ((7, 39, 13, 29, 0.050), (-14, 38, -24, 26.5, 0.060)):
        tress(k, guide([(az, e0, 0.030), ((az + turn) / 2 + 1, (e0 + e1) / 2 + 1, 0.034), (turn, e1, 0.014)], 5), wd, 0.014, "hair",
              prof=3, under=False, root=0.7, belly=0.3, tip=0.05)
    # a loose lock at each temple, not alike
    for s, end, wd in ((1, -0.60, 0.115), (-1, -0.72, 0.135)):
        P = np.vstack([guide([(s * 34, 40, 0.0), (s * 52, 29, 0.050), (s * 63, 12, 0.036)], 5),
                       [V(s * 0.500, 0.255, -0.10), V(s * 0.475, 0.285, -0.32), V(s * 0.455, 0.335, 0.6 * end - 0.12),
                        V(s * 0.500, 0.350, end)]])
        tress(k, spline(P, 13), wd, 0.032, "hair", prof=4, root=0.3, tip=0.08, belly=0.45)

    # the crown braids
    n = 23
    for s in (1, -1):
        C = guide([(s * a, e, h) for a, e, h in CROWN], n)
        wd = 0.185 * (0.50 + 0.50 * smooth(np.linspace(0, 1, n) / 0.16))
        braid(k, C, w.HEAD.normal(C, 0.06), wd, 4.0 * s, ("hair", "hair", "hair"), prof=4)

    # the heavy braid: out of the ring, down the middle over the loose hair
    keys = [V(0, -0.590, 0.070), V(0, -0.660, -0.03), V(0.008, -0.660, -0.20), V(0.018, -0.675, -0.44),
            V(0.006, -0.705, -0.72), V(-0.016, -0.735, -1.00), V(-0.02, -0.715, -1.27)]
    n = 28
    C = spline(keys, n)
    t = np.linspace(0, 1, n)
    wd = 0.38 * (1 - 0.40 * smooth((t - 0.3) / 0.7)) * (1 - 0.48 * np.exp(-((t - 0.065) / 0.055) ** 2)) \
        * (1 - 0.35 * np.exp(-((t - 1) / 0.05) ** 2))
    braid(k, C, np.broadcast_to(V(0, -1, 0.05), C.shape), wd, 3.05, ("hairlight",) * 3, prof=5, phase=0.5)
    T = unit(C[-1] - C[-3])
    k.lock(C[-1] + T * np.linspace(-0.04, 0.18, 6)[:, None], 0.20, 0.085, tip=0.10, root=0.45, belly=0.45, role="hairlight",
           flat=0.9)
    cuff(k, C[-1] + T * 0.01, T, 0.082, 0.085, "gold", 10)
    c, ax = V(0, -0.630, -0.032), unit(V(0, -0.12, -1))
    k.ring(c, ax, 0.152, 0.120, "gold", 14)
    out = unit(V(0, -1, 0.10))
    brooch(k, c + out * 0.160, out, 0.092)
    return k
