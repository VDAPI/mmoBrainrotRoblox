"""hair_slicked: layered hair down to the jaw. A centre parting, two longer locks falling along the cheeks, the ears
covered; at the back three tiers of big locks that end at different heights over the collar, their tips tucked under and a
few kicking out.

Every lock is laid by hand: a place on the parting, where it passes the skull, then points (azimuth, z, distance from the
head's axis). Azimuths are for the right side (+X); `s` -1 mirrors."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from fryzury.hair_long import spline

LINE = w.Hairline({0: 0.350, 25: 0.335, 45: 0.27, 62: 0.16, 76: 0.02, 90: -0.02, 110: -0.10, 125: -0.24, 150: -0.31,
                   180: -0.33})


def part(t):
    """The parting: t 0 = the front hairline, 1 = the crown."""
    return w.HEAD.shoot(np.array([[0.012 * math.sin(t * 5), 0.40 - 0.58 * t, 0.0]]), np.array([[0, 0, 1.0]]))[0]


def over(t, az, el, lift, puff, n=7):
    """From the parting along the skull to a direction, `lift` over the scalp, `puff` more on the way (the rise of the
    root)."""
    a, b = unit(part(t)), unit(w.on_head(az, el))
    s = np.linspace(0, 1, n)
    th = math.acos(np.clip(a @ b, -1, 1))
    D = (np.sin((1 - s) * th)[:, None] * a + np.sin(s * th)[:, None] * b) / math.sin(th)
    P = w.HEAD.shoot(np.zeros_like(D), D)
    h = 0.012 + (lift - 0.012) * smooth(s / 0.35) + puff * np.sin(np.pi * s ** 0.6)
    return P + w.HEAD.normal(P, 0.04) * h[:, None]


def at(az, z, r):
    a = math.radians(az)
    return V(r * math.sin(a), r * math.cos(a), z)


def tress(k, P, width, thick, role="hair", root=0.35, belly=0.55, tip=0.10, arch=0.8, ridge=0.0, prof=5):
    """hair_short.strand for locks that leave the head: below the ears its back looks away from the head's axis, not along
    the skull's normal (which turns down under the jaw)."""
    n = len(P)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(P, axis=0))
    f = smooth((P[:, 2] + 0.10) / 0.25)[:, None]
    U = unit(w.HEAD.normal(P, 0.08) * f + unit(P * V(1, 1, 0)) * (1 - f))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    wd = np.where(t < belly, root + (1 - root) * np.sin(np.clip(t / belly, 0, 1) * np.pi / 2),
                  tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** 1.35))
    hw = wd * width / 2
    c = np.linspace(-1, 1, prof)
    top = np.sqrt(np.clip(1 - np.abs(c) ** 2.2, 0, 1))
    x = np.concatenate([c + ridge * 0.35 * top, [0.0]])
    y = np.concatenate([top, [-0.3]])
    m = prof + 1
    drop = arch * (np.concatenate([c, [0.6]])[None] * hw[:, None]) ** 2 / (2 * 0.46)
    Q = P[:, None] + S[:, None] * (x[None, :, None] * hw[:, None, None]) \
        + U[:, None] * (y[None] * (thick * np.sqrt(wd))[:, None] - drop)[..., None]
    u = k.rand(0, 1) + np.concatenate([(c + 1) / 2, [0.5]]) * width / 0.55
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    vv = 0.93 - 0.90 * L / L[-1]
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat(vv[:, None], m, 1)], -1).reshape(-1, 2)
    v = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * hw[-1] * 1.8])
    uv = np.vstack([uv, [u[prof // 2], 0.02]])
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m)
             for i in range(n - 1) for j in range(m)]
    faces += [((n - 1) * m + j, n * m, (n - 1) * m + (j + 1) % m) for j in range(m)]
    k.closed(role, v, uv, faces)


def bends(P, n):
    """n points of a dense path, closer together where it turns: no kinks for the same triangles."""
    P = spline(P[::2], 80)
    d = np.linalg.norm(np.diff(P, axis=0), axis=-1)
    T = unit(np.diff(P, axis=0))
    turn = np.concatenate([[0], np.linalg.norm(np.diff(T, axis=0), axis=-1)])
    c = d / d.sum() + 1.1 * np.convolve(turn, np.ones(9) / 9, "same") / max(turn.sum(), 1e-6)
    L = np.concatenate([[0], np.cumsum(c)])
    return np.stack([np.interp(np.linspace(0, L[-1], n), L, P[:, i]) for i in range(3)], -1)


def fall(k, s, t, az, el, pts, width, thick, lift=0.06, puff=0.03, n=11, ridge=0.0, **kw):
    """A lock from the parting at `t`, over the skull at (az, el), down through `pts` (az, z, r)."""
    keys = list(over(t, s * az, el, lift, puff)) + [at(s * a, z, r) for a, z, r in pts]
    P = spline(keys, 40)
    for i in range(12, 40):
        for _ in range(4):
            d, g = w.GRID.at(w.GRID.solid, P[i])
            if d >= 0.035:
                break
            P[i] = P[i] + unit(g) * (0.035 - d)
    for _ in range(12):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    tress(k, bends(P, n), width, thick, ridge=s * ridge, **kw)


def lining(k):
    """The dark mass under the locks from the ears to the nape: a sheet seen from outside and from under the jaw."""
    azs, rows = np.linspace(72, 288, 15), np.linspace(0, 1, 5)
    G = []
    for i, az in enumerate(azs):
        b = abs(math.cos(math.radians(az))) if 90 < az < 270 else 0
        hem = -0.31 - 0.16 * b + 0.06 * (-1) ** i
        for r in rows:
            G.append(at(az, 0.05 + (hem - 0.05) * r, (0.545 + 0.035 * b) * (1 - 0.22 * r ** 2)))
    n, m = len(azs), len(rows)
    v = np.array(G)
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    q = f[len(f) // 2]
    if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] > 0:
        f = [q[::-1] for q in f]
    uv = np.stack([np.repeat(np.linspace(0, 3, n)[:, None], m, 1), np.repeat((0.80 - 0.6 * rows)[None], n, 0)], -1)
    uv = uv.reshape(-1, 2)
    nn = w.vertex_normals(v, f)
    k.add("hairdark", v, nn, uv, f)
    k.add("hairdark", v - nn * 0.01, -nn, uv, [q[::-1] for q in f])


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.045, band=0.22, nt=28, ns=8, role="hairdark")
    lining(k)
    # tier 1, the longest: ends over the collar, drawn in to the neck
    for s, az, z, wd in ((1, 108, -0.50, 0.26), (1, 134, -0.55, 0.27), (1, 160, -0.61, 0.27), (-1, 174, -0.58, 0.25),
                         (-1, 148, -0.60, 0.28), (-1, 118, -0.51, 0.28)):
        fall(k, s, 0.9, az, 0, [(az + 2, -0.22, 0.550), (az + 4, z + 0.13, 0.545), (az + 8, z, 0.40)], wd + 0.03, 0.04,
             lift=0.012, puff=0.0, n=9, role="hair" if az == 160 else "hairdark", tip=0.10)
    # tier 2: down to under the ears, swinging back
    for s, t, az, a1, z, wd, role in (
            (1, 0.62, 104, 118, -0.36, 0.32, "hair"), (1, 0.90, 132, 146, -0.43, 0.35, "hair"),
            (-1, 1.0, 180, 188, -0.40, 0.36, "hair"), (-1, 0.92, 142, 154, -0.46, 0.30, "hairlight"),
            (-1, 0.65, 108, 124, -0.38, 0.35, "hair")):
        fall(k, s, t, az, 8, [((az + a1) / 2, -0.08, 0.600), (a1, z + 0.14, 0.608), (a1 + 4, z + 0.03, 0.565), (a1 + 6, z - 0.02, 0.515)], wd, 0.05,
             lift=0.034, puff=0.012, ridge=0.4)
    # tier 3: the short top layer off the crown
    for s, t, az, a1, z, wd, role in (
            (1, 0.80, 112, 129, -0.17, 0.35, "hair"), (1, 1.0, 150, 162, -0.09, 0.38, "hairlight"),
            (-1, 1.0, 170, 177, -0.20, 0.34, "hair"), (-1, 0.90, 136, 150, -0.07, 0.31, "hair"), (-1, 0.74, 108, 124, -0.19, 0.32, "hair")):
        q = 1 - 0.075 * math.sin(math.radians(a1))  # the head is narrower than it is deep
        fall(k, s, t, az, 26, [((az + a1) / 2, 0.10, 0.665 * q), (a1, z + 0.12, 0.690 * q),
                               (a1 + 4, z + 0.01, 0.650 * q), (a1 + 6, z - 0.05, 0.610 * q)], wd, 0.046,
             lift=0.072, puff=0.042, arch=0.6, n=10, role=role, ridge=0.4)
    for s in (1, -1):
        q = 0.03 * s
        # the sides, swept back over the ear: the longest under, the shorter over it
        fall(k, s, 0.52, 88, 8, [(94, -0.10, 0.590), (100, -0.32, 0.585), (108, -0.50 + q, 0.46)], 0.32, 0.055,
             lift=0.055, ridge=0.3)
        fall(k, s, 0.34, 70, 14, [(75, -0.06, 0.595), (80, -0.30, 0.60), (88, -0.53 - q, 0.47)], 0.32, 0.06, lift=0.055,
             puff=0.035, ridge=0.3, n=12)
        fall(k, s, 0.60, 84, 26, [(94, 0.08, 0.625), (103, -0.13, 0.640), (112, -0.30 - q, 0.545)], 0.29, 0.055,
             lift=0.075, puff=0.035, ridge=0.4)
        # the lock beside the front one, closing the temple
        fall(k, s, 0.16, 58, 24, [(66, 0.06, 0.600), (69, -0.20, 0.605), (68, -0.40, 0.570), (62, -0.53, 0.485)], 0.28,
             0.06, lift=0.055, puff=0.055, n=12, ridge=0.3)
        # the long lock along the cheek: up off the parting, open over the forehead, its tip under the jaw
        fall(k, s, 0.02, 38, 33, [(56, 0.10, 0.600), (58, -0.15, 0.595), (54, -0.40, 0.580), (43, -0.61 + q, 0.49)], 0.22,
             0.06, lift=0.075, puff=0.055, n=14, role="hairlight" if s > 0 else "hair", ridge=-0.3, belly=0.45, tip=0.06)
    # thin strands: over the big locks, at the hem kicking out, one off each cheek lock
    for s, t, az, el, pts, wd in (
            (1, 0.9, 132, 12, [(138, -0.05, 0.615), (147, -0.22, 0.650), (150, -0.36, 0.640)], 0.075),
            (-1, 0.9, 138, 24, [(146, 0.06, 0.635), (150, -0.22, 0.680), (150, -0.36, 0.620)], 0.080),
            (1, 1.0, 176, 10, [(180, -0.12, 0.630), (184, -0.34, 0.655), (178, -0.52, 0.600)], 0.075),
            (-1, 0.6, 96, 10, [(106, -0.10, 0.660), (114, -0.34, 0.620), (116, -0.50, 0.560)], 0.075),
            (1, 0.6, 112, 6, [(118, -0.16, 0.650), (124, -0.36, 0.610), (124, -0.49, 0.640)], 0.075),
            (1, 0.01, 30, 36, [(49, 0.10, 0.600), (50, -0.14, 0.615), (45, -0.38, 0.600)], 0.055),
            (-1, 0.04, 34, 36, [(52, 0.10, 0.625), (61, -0.16, 0.640), (60, -0.46, 0.590)], 0.060)):
        fall(k, s, t, az, el, pts, wd, 0.024, lift=0.085 if el > 30 else 0.045, puff=0.04 if el > 30 else 0.0, n=9, prof=3, root=0.1, tip=0.05)
    return k
