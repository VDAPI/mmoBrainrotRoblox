"""hair_long: long thick waves from a parting a little to the character's right: two soft locks frame the face, the ears
are covered, a layered cascade falls to the middle of the back with an uneven hem.

Every lock is laid by hand: a place on the parting, the azimuth where it passes the ears, the height of its end. It runs
over the skull (`over`), then down the hair's outline (`outline`), off the shoulders; the waves follow the height, so
neighbours swing together and only drift apart towards the tips."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

# the hair's outline round the head and the back: z, half width, depth behind
OUT = np.array([(0.10, 0.555, 0.600), (-0.15, 0.580, 0.600), (-0.40, 0.580, 0.560), (-0.70, 0.640, 0.570),
                (-1.00, 0.660, 0.610), (-1.30, 0.590, 0.630), (-1.70, 0.420, 0.610)])[::-1]
WAVE = 1.00  # studs of height per wave


def part(t):
    """The parting: t 0 = the front hairline, 1 = the crown."""
    x, y = 0.150 - 0.085 * t, 0.375 - 0.66 * t
    return w.HEAD.shoot(np.array([[x, y, 0.0]]), np.array([[0, 0, 1.0]]))[0]


def outline(az, z):
    a = math.radians(az)
    W, D = np.interp(z, OUT[:, 0], OUT[:, 1]), np.interp(z, OUT[:, 0], OUT[:, 2])
    s, c = math.sin(a), math.cos(a)
    back = smooth((-0.35 - z) / 0.45)  # under the jaw everything goes behind the shoulders
    c = c + (min(c, -0.62) - c) * back
    return V(W * s, D * c - 0.01, z)


def spline(P, n, dense=False):
    """n points along a Catmull-Rom curve through P, evenly, or `dense` where the waves are (under the ears)."""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 12, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [P[-1:]])
    step = np.linalg.norm(np.diff(out, axis=0), axis=-1)
    if dense:
        step = step * (0.55 + 0.75 * smooth((0.25 - out[1:, 2]) / 0.4))
    L = np.concatenate([[0], np.cumsum(step)])
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, out[:, i]) for i in range(3)], -1)


def over(t, az, el, lift, puff, n=8):
    """From the parting over the skull to the azimuth, `lift` over the scalp, `puff` more just off the parting."""
    a, b = unit(part(t)), unit(w.on_head(az, el))
    s = np.linspace(0, 1, n)
    th = math.acos(np.clip(a @ b, -1, 1))
    D = (np.sin((1 - s) * th)[:, None] * a + np.sin(s * th)[:, None] * b) / math.sin(th)
    P = w.HEAD.shoot(np.zeros_like(D), D)
    h = 0.030 + (lift - 0.030) * smooth(s / 0.25) + puff * np.sin(np.pi * s ** 0.55) ** 1.2
    return P + w.HEAD.normal(P, 0.04) * h[:, None]


def path(keys, n, lift, amp, phase, free=0.12, seat=0):
    """The keys as a curve, waved below `free`, kept `lift` off the head and the shoulders."""
    P = spline(keys, 4 * n)
    T = unit(np.gradient(P, axis=0))
    U = unit((P - V(0, -0.05, 0)) * V(1, 1, 0.1))
    S = unit(np.cross(T, U))
    k = smooth((free - P[:, 2]) / 0.65)[:, None] * amp
    a = (2 * math.pi * P[:, 2] / WAVE + phase)[:, None]
    P = P + S * np.sin(a) * k + U * np.cos(a + 0.5) * k * 0.45
    for i in range(seat, len(P)):
        for _ in range(4):
            d, g = w.GRID.at(w.GRID.solid, P[i])
            lim = max(lift, 0.07) if P[i][2] < 0.05 else 0.02
            if d >= lim:
                break
            P[i] = P[i] + unit(g) * (lim - d)
    for _ in range(10):  # the skull's corners and the pushes off the shoulders must not kink the lock
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return spline(P[::2], n, True)


def strand(k, P, width, thick, role="hair", top=5, root=0.55, belly=0.62, tip=0.26, under=True, skew=0.0):
    """Like Kit.lock, cheaper: `top` points across the back, a flat or an open underside, the ridge off centre by
    `skew`, and a soft pulse of the width with the length."""
    n = len(P)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(P, axis=0))
    near = w.HEAD.normal(P, 0.06)
    f = (1 - smooth(w.HEAD.sdf(P) / 0.30))[:, None]
    U = unit(near * f + unit((P - V(0, 0.0, 0)) * V(0.75, 1, 0.0)) * (1 - f))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    wd = np.where(t < belly, root + (1 - root) * smooth(t / belly),
                  tip + (1 - tip) * (1 - smooth((t - belly) / (1 - belly)) ** 1.3)) * width / 2
    h = thick * np.sqrt(np.clip(wd / (width / 2), 0, 1)) * (1 - 0.45 * smooth((P[:, 2] + 0.15) / 0.4))
    c = np.linspace(-1, 1, top)
    c = c + skew * (1 - c ** 2)
    e = np.sqrt(np.clip(1 - np.abs(np.linspace(-1, 1, top)) ** 1.7, 0, 1)) ** 1.15
    Q = P[:, None] + S[:, None] * (c[None, :, None] * wd[:, None, None]) + U[:, None] * (e[None, :, None] * h[:, None, None])
    m = top
    u0 = k.rand(0, 1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    vv = 0.97 - 0.94 * L / L[-1]
    uv = np.stack([np.broadcast_to(u0 + (c + 1) / 2 * max(width, 0.03) / 1.25, (n, m)), np.repeat(vv[:, None], m, 1)], -1)
    vs = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * wd[-1] * 1.9])
    uv = np.vstack([uv.reshape(-1, 2), [u0, 0.03]])
    top_f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    top_f += [((n - 1) * m + j, n * m, (n - 1) * m + j + 1) for j in range(m - 1)]
    a = np.cross(vs[top_f[m][1]] - vs[top_f[m][0]], vs[top_f[m][2]] - vs[top_f[m][0]])
    if a @ U[1] < 0:
        top_f = [q[::-1] for q in top_f]
    nor = w.vertex_normals(vs, top_f)
    k.add(role, vs, nor, uv, top_f)
    if under:
        e0, e1 = np.arange(n) * m, np.arange(n) * m + m - 1
        ub = np.vstack([Q[:, 0], Q[:, -1], vs[-1:]])
        fb = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(n - 1, 2 * n, 2 * n - 1)]
        q = fb[1]
        if np.cross(ub[q[1]] - ub[q[0]], ub[q[2]] - ub[q[0]]) @ U[1] > 0:
            fb = [q[::-1] for q in fb]
        k.add("hairdark" if role == "hairdark" else "hair", ub, np.vstack([-U, -U, -U[-1:]]),
              np.vstack([uv[e0], uv[e1], uv[-1:]]), fb)


def curtain(k):
    """The dark mass under the locks, from the ears down: an outer and an inner sheet with a jagged hem."""
    azs = np.linspace(82, 278, 15)
    rows = np.linspace(0, 1, 7)
    G = []
    for i, az in enumerate(azs):
        hem = -1.32 + 0.10 * math.cos(i * 2.4) - 0.10 * math.sin(math.radians(az - 90)) + 0.42 * abs(math.cos(math.radians(az))) ** 2
        col = []
        for r in rows:
            p = outline(az, 0.02 + (hem - 0.02) * r)
            p = p * V(0.90, 0.90, 1)
            for _ in range(4):
                d, g = w.GRID.at(w.GRID.solid, p)
                if d >= 0.045:
                    break
                p = p + unit(g) * (0.045 - d)
            col.append(p)
        G.append(col)
    G = np.array(G)
    n, m = len(azs), len(rows)
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    v = G.reshape(-1, 3)
    uv = np.stack([np.repeat(np.linspace(0, 4, n)[:, None], m, 1), np.repeat((0.85 - 0.75 * rows)[None], n, 0)], -1).reshape(-1, 2)
    q = f[len(f) // 2]
    if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] > 0:
        f = [q[::-1] for q in f]
    nn = w.vertex_normals(v, f)
    k.add("hairdark", v, nn, uv, f)
    k.add("hairdark", v - nn * 0.012, -nn, uv, [q[::-1] for q in f])


def back(k, t, az, hem, width, thick, lift, amp=0.085, ph=0.0, n=19, dx=0.0, **kw):
    """A lock from the parting that falls behind the shoulder; `dx` moves its end aside."""
    keys = list(over(t, az, 8, 0.040 + 0.3 * (lift - 0.07), 0.045))
    for z in (-0.22, -0.50, -0.80, -1.10, -1.40):
        if z > hem + 0.12:
            p = outline(az, z) * V(1 + 0.35 * (lift - 0.07), 1 + 1.0 * (lift - 0.07), 1)
            keys.append(p + V(dx * smooth((-0.4 - z) / 1.0), 0, 0))
    p = outline(az, hem) * V(1 + 0.35 * (lift - 0.07), 1 + 1.0 * (lift - 0.07), 1)
    keys.append(p + V(dx, -0.01, 0))
    strand(k, path(keys, n, lift, amp, ph + math.radians(az) * 0.8), width, thick, under=False, **kw)


def front(k, side, t, az, el, pts, width, thick, lift, amp=0.055, ph=0.0, n=17, puff=0.05, **kw):
    """A lock over the temple and down in front of the shoulder through `pts` (x outwards)."""
    keys = list(over(t, side * az, el, lift, puff)) + [V(side * x, y, z) for x, y, z in pts]
    strand(k, path(keys, n, lift, amp, ph, free=0.02), width, thick, **kw)


def build(seed=7):
    k = w.Kit(seed)
    k.cap(w.LINE_LONG, top=0.068, band=0.20, nt=28, ns=8)
    curtain(k)
    # the long back: big locks to the middle of the back, no two ends level
    for t, az, hem, wd, ph, dx, role in (
            (0.55, 104, -1.12, 0.34, 0.3, 0.00, "hairdark"), (0.80, 128, -1.44, 0.40, 0.0, 0.02, "hair"),
            (0.95, 152, -1.50, 0.34, 0.5, 0.03, "hairdark"), (1.00, 173, -1.70, 0.42, 0.1, 0.02, "hair"),
            (1.00, 196, -1.52, 0.32, 0.7, -0.03, "hairdark"), (0.95, 214, -1.62, 0.42, 0.2, -0.02, "hair"),
            (0.80, 236, -1.36, 0.34, 0.6, -0.02, "hairdark"), (0.55, 256, -1.22, 0.38, 0.0, 0.02, "hair")):
        back(k, t, az, hem, wd, 0.100, 0.070, ph=ph, dx=dx, role=role, skew=k.rand(-0.25, 0.25))
    # the layer over it: ends between the shoulders
    for t, az, hem, wd, ph, dx, role in (
            (0.66, 118, -0.98, 0.30, 0.9, 0.04, "hair"), (0.92, 146, -1.20, 0.36, 0.4, -0.04, "hair"),
            (1.00, 186, -1.30, 0.38, 0.9, 0.05, "hair"), (0.96, 207, -0.98, 0.24, 0.2, 0.05, "hairlight"),
            (0.82, 230, -1.16, 0.34, 1.1, 0.03, "hair")):
        back(k, t, az, hem, wd, 0.100, 0.120, ph=ph, dx=dx, role=role, amp=0.10, n=17, skew=k.rand(-0.3, 0.3))
    # the short top layer
    for t, az, hem, wd, ph, dx, role in (
            (0.82, 134, -0.70, 0.22, 1.3, -0.05, "hairlight"), (1.00, 167, -0.84, 0.28, 1.2, -0.06, "hair"),
            (0.70, 246, -0.74, 0.27, 0.8, 0.04, "hair")):
        back(k, t, az, hem, wd, 0.085, 0.145, ph=ph, dx=dx, role=role, amp=0.09, n=15, skew=k.rand(-0.3, 0.3))
    # the sides over the ears and the two soft locks round the face
    for s in (1, -1):
        front(k, s, 0.50, 92, 4, [(0.60, -0.04, -0.22), (0.62, 0.02, -0.50), (0.63, 0.22, -0.76), (0.52, 0.44, -0.98)],
              0.38, 0.100, 0.038, ph=0.6 + s * 0.3, puff=0.030, tip=0.18)
        front(k, s, 0.27, 74, 8, [(0.565, 0.14, -0.10), (0.52, 0.17, -0.36), (0.60, 0.31, -0.66), (0.47, 0.47, -0.90), (0.40, 0.49, -1.08)],
              0.40, 0.110, 0.046, ph=1.2 - s * 0.3, puff=0.026, root=0.55, belly=0.45, tip=0.15,
              role="hairlight" if s < 0 else "hair")
        front(k, s, 0.07, 60, 15, [(0.565, 0.27, 0.02), (0.465, 0.29, -0.24), (0.590, 0.33, -0.52), (0.45, 0.45, -0.76), (0.47, 0.49, -0.90)],
              0.29, 0.100, 0.040, ph=0.2 + s * 0.4, puff=0.034, root=0.42, belly=0.45, tip=0.12)
        # a flat lock along the forehead: the hairline is an edge of hair, not of the cap
        strand(k, spline(over(-0.05, s * 56, 17 if s < 0 else 20, 0.030, 0.010), 9), 0.15, 0.035, top=4, root=0.45,
               belly=0.5, tip=0.12)
    # wisps that break the hem and the outline
    for t, az, hem, ph, dx in ((0.7, 126, -1.40, 2.0, 0.03), (0.95, 160, -1.70, 1.5, -0.05), (0.98, 200, -1.76, 2.2, 0.03),
                               (0.75, 243, -1.50, 1.7, -0.08), (0.9, 178, -1.02, 2.6, -0.04)):
        back(k, t, az, hem, 0.085, 0.035, 0.140, ph=ph, dx=dx, amp=0.10, n=14, top=3, root=0.4)
    return k
