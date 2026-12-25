"""hair_k_curls ("Bujne loki"), a woman's: a cloud of big springy ringlets to the shoulders, parted on the character's
left, the widest under the ears, two big curls along the hairline.

The crown is a rounded dome in the hair's own colour (`dome`, `over`), so between the locks there is hair, not a shadow.
Every lock is ONE ribbon (`ringlet`): flat at the parting, it runs over the scalp and winds up into a corkscrew
as its radius grows; its back always looks away from the corkscrew's axis, so the band turns by itself. The ringlets
differ in radius, pitch, hand, length and in how far they stand off. `puff` fills the cloud: a closed body between them,
so no gap shows the back of a lock or the neck."""
import math

import numpy as np

import wlosy as w
from fryzury.hair_long import spline
from wlosy import V, smooth, unit

LINE = w.Hairline({0: 0.410, 22: 0.400, 42: 0.350, 58: 0.250, 74: 0.120, 90: 0.08, 108: 0.00, 125: -0.20, 150: -0.31,
                   180: -0.34})


def part(t):
    """The parting: t 0 = the front hairline, 1 = the crown."""
    return w.HEAD.shoot(np.array([[-0.150 + 0.110 * t, 0.380 - 0.60 * t, 0.0]]), np.array([[0, 0, 1.0]]))[0]


def dome(el):
    """The hair's thickness over the scalp, by elevation: the top is raised and round."""
    return 0.040 + 0.066 * smooth((np.asarray(el, float) - 30) / 52)


def crown(az, k):
    """dome() for Kit.cap: k 0 = the crown, 1 = the hairline."""
    low = math.degrees(math.atan2(float(LINE(math.radians(az))), 0.50))
    return float(dome(89.5 - (89.5 - low) * k)) - 0.040


def over(az, el, lift):
    return w.on_head(az, el, float(dome(el)) + lift)


def seat(t, lift=0.006):
    """A lock's root on the parting, sunk in the dome."""
    p = part(t)[None]
    el = math.degrees(math.atan2(p[0, 2], math.hypot(p[0, 0], p[0, 1])))
    return (p + w.HEAD.normal(p, 0.05) * (float(dome(el)) + lift))[0]


def pol(az, r, z):
    a = math.radians(az)
    return V(r * math.sin(a), r * math.cos(a), z)


def ringlet(k, keys, R, pitch, width, thick, hand=1, start=0.3, grow=0.25, role="hair", per=8, root=0.8, tip=0.25,
            phase=0.0, end=0.45):
    """A ribbon round the smooth line `keys`: flat until `start` of its length, then a corkscrew whose radius grows to R
    over `grow`; `pitch` studs a turn, `per` rows a turn; towards the end it winds tighter, down to `end` of R."""
    C = spline(keys, 240)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=-1))])
    t = L / L[-1]
    T = unit(np.gradient(C, axis=0))
    near = (1 - smooth(w.HEAD.sdf(C) / 0.35))[:, None]
    U = unit(w.HEAD.normal(C, 0.08) * near + unit((C - V(0, -0.05, 0)) * V(1, 1, 0.0)) * (1 - near))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U) * hand
    g = smooth((t - start) / grow)
    late = smooth((t - 0.72) / 0.28)
    r = R * g * (1 - (1 - end) * late)
    rate = 2 * math.pi / (pitch * (1 - 0.25 * late)) * smooth((t - start * 0.8) / (grow * 0.8))
    a = np.concatenate([[0], np.cumsum(rate[1:] * np.diff(L))]) + phase * g
    N = U * np.cos(a)[:, None] + S * np.sin(a)[:, None]
    P = C + (N - U * 0.0) * r[:, None]
    # rows: even by turning and by length
    m = np.concatenate([[0], np.cumsum(np.diff(a) / (2 * math.pi) * per + np.diff(L) / 0.14 * (1 - g[1:]))])
    n = int(round(m[-1])) + 1
    i = np.interp(np.linspace(0, m[-1], n), m, np.arange(len(m)))

    def at(X):
        j = np.minimum(i.astype(int), len(X) - 2)
        f = (i - j).reshape((-1,) + (1,) * (X.ndim - 1))
        return X[j] * (1 - f) + X[j + 1] * f
    D = unit(np.gradient(P, axis=0))
    P, D, N, s, gg = at(P), unit(at(D)), unit(at(N)), at(t), at(g)
    N = unit(N - D * np.sum(N * D, -1, keepdims=True))
    B = np.cross(D, N)
    wd = np.where(s < 0.66, root + (1 - root) * smooth(s / 0.3), tip + (1 - tip) * (1 - smooth((s - 0.66) / 0.34))) * width / 2
    # where the band starts to turn on the scalp, it sinks by as much as its edge would rise: no plates standing off
    P = P - at(U) * (np.abs(np.sin(at(a))) * wd * (1 - gg) * 1.1)[:, None]
    h = thick * np.sqrt(wd / (width / 2)) * (0.55 + 0.45 * gg)  # low on the crown: no roof tiles
    # on the scalp the edges sink into the hair below, and so does the root, whole
    down = N * (0.036 - 0.026 * gg)[:, None]
    P = P - N * (0.050 * (1 - smooth(s / 0.10)) * (1 - gg))[:, None]
    Q = np.stack([P - B * wd[:, None] - down, P + N * h[:, None], P + B * wd[:, None] - down], 1)
    apex = P[-1] + D[-1] * wd[-1] * 1.8
    vs = np.vstack([Q.reshape(-1, 3), apex])
    u0 = k.rand(0, 1)
    ll = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    vv = 0.92 - 0.86 * ll / ll[-1]
    x = width / 1.0
    uv = np.stack([np.broadcast_to(u0 + np.array([0, 0.5, 1.0]) * x, (n, 3)), np.repeat(vv[:, None], 3, 1)], -1)
    uv = np.vstack([uv.reshape(-1, 2), [u0 + x / 2, 0.04]])
    # both sides split each step along the same diagonal, the one that bulges out: else the inner side cuts through the back
    f, g2 = [], []
    for q in range(n - 1):
        x = np.sum((Q[q + 1, 0] + Q[q, 2] - Q[q, 0] - Q[q + 1, 2]) * (N[q] + N[q + 1])) > 0
        for lst, cols in ((f, ((0, 1), (1, 2))), (g2, ((0, 2),))):
            for i, j in cols:
                a0, a1, b0, b1 = q * 3 + i, q * 3 + 3 + i, q * 3 + j, q * 3 + 3 + j
                lst += [(a0, a1, b0), (a1, b1, b0)] if x else [(a0, a1, b1), (a0, b1, b0)]
    f += [((n - 1) * 3 + j, n * 3, (n - 1) * 3 + j + 1) for j in (0, 1)]
    if np.cross(vs[f[2][1]] - vs[f[2][0]], vs[f[2][2]] - vs[f[2][0]]) @ N[1] < 0:
        f = [q[::-1] for q in f]
    else:
        g2 = [q[::-1] for q in g2]
    k.add(role, vs, w.vertex_normals(vs, f), uv, f)
    b = max(int(np.argmax(gg > 0.06)) - 2, 0)  # the inner side, from where it leaves the scalp
    e = (n - 1) * 3
    tip_f = (e, n * 3, e + 2)
    g2 = [q for q in g2 if min(q) >= b * 3] + [tip_f if np.cross(vs[n * 3] - vs[e], vs[e + 2] - vs[e]) @ N[-1] < 0 else tip_f[::-1]]
    # the inner side: the strands' light tips, and normals turned half way to the outside: no black slits between the turns
    away = unit((vs - V(0, -0.05, 0)) * V(1, 1, 0.3))
    k.add(role, vs, unit(w.vertex_normals(vs, g2) + 0.9 * away), uv * V(1, 0.45), g2)


# the cloud's half width by azimuth, at z 0.12, -0.15, -0.42
SHAPE = ((56, 0.50, 0.50, 0.44), (75, 0.53, 0.60, 0.57), (100, 0.515, 0.69, 0.70), (130, 0.57, 0.72, 0.75), (180, 0.585, 0.73, 0.76),
         (230, 0.57, 0.72, 0.75), (260, 0.515, 0.69, 0.70), (285, 0.53, 0.60, 0.57), (304, 0.50, 0.50, 0.44))


def cloud(az, z):
    a = az % 360
    r = [np.interp(a, [s[0] for s in SHAPE], [s[i] for s in SHAPE]) for i in (1, 2, 3)]
    return float(np.interp(-z, (-0.12, 0.15, 0.42, 0.62, 0.80), (r[0], r[1], r[2], r[2] - 0.05, r[2] - 0.12)))


def puff(k, inset=0.075):
    az = np.linspace(73, 287, 12)
    P = []
    for i, a in enumerate(az):
        edge = i in (0, 11)
        q = 0.05 if edge else 0.0
        row = [w.on_head(a, 56, 0.040), w.on_head(a, 38, 0.020 if edge else 0.038), w.on_head(a, 21, 0.020 if edge else 0.045)]
        for z in (0.02, -0.17, -0.42, -0.48 if edge else -0.64 + 0.03 * (-1) ** i):
            row.append(pol(a, cloud(a, z) - inset - q - (0.06 if z < -0.5 else 0), z))
        row += [pol(a, 0.36, -0.46)]
        P.append(row)
    P = np.array(P)
    n, m = P.shape[:2]
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    for i in (0, n - 1):  # the ends by the face, closed onto the inner edge
        s = [i * m + j for j in range(1, m)]
        g = [(s[0], s[j], s[j + 1]) for j in range(1, len(s) - 1)]
        f += g if i == 0 else [x[::-1] for x in g]
    v = P.reshape(-1, 3)
    c = (v[f[2][1]] - v[f[2][0]])
    if np.cross(c, v[f[2][2]] - v[f[2][0]]) @ (v[f[2][0]] * V(1, 1, 0)) < 0:
        f = [x[::-1] for x in f]
    uv = np.stack([np.repeat(az / 90, m), np.tile(np.linspace(0.97, 0.45, m), n)], -1)
    k.add("hair", v, w.vertex_normals(v, f), uv, f)


def build(seed=4):
    k = w.Kit(seed)
    k.cap(LINE, top=0.040, band=0.16, crown=crown, nt=26, ns=6)
    puff(k)
    # the under layer, the longest: azimuth, z of the end, radius, pitch, hand, phase
    for a, z1, R, p, hand, ph in (
            (84, -0.68, 0.085, 0.24, 1, 0.0), (108, -0.80, 0.125, 0.34, -1, 1.5), (133, -0.86, 0.100, 0.26, 1, 3.0),
            (158, -0.95, 0.130, 0.34, -1, 0.5), (182, -0.84, 0.095, 0.25, 1, 2.2), (206, -0.97, 0.130, 0.33, 1, 4.0),
            (231, -0.82, 0.100, 0.27, -1, 1.0), (256, -0.82, 0.125, 0.32, 1, 2.6), (280, -0.66, 0.085, 0.24, -1, 0.6)):
        keys = [w.on_head(a, 9, 0.03)] + [pol(a, cloud(a, z) - 0.060, z) for z in np.arange(-0.10, z1 + 0.1, -0.24)]
        keys.append(pol(a, cloud(a, z1) + (0.04 if 140 < a < 220 else 0.01), z1))
        ringlet(k, keys, R, p, p * 0.88, 0.045, hand, 0.02, 0.20, per=5.8, phase=ph, end=0.42, tip=0.24)
    # the upper layer from the parting: t on it, azimuth over the scalp and at the end, z of the end, radius, pitch, hand,
    # start, stand-off, phase
    for t, a0, a1, z1, R, p, hand, st, o, ph in (
            (0.35, 66, 96, -0.40, 0.100, 0.28, -1, 0.34, 0.040, 0.0),
            (0.65, 98, 121, -0.60, 0.115, 0.31, 1, 0.32, 0.045, 0.8),
            (0.95, 143, 145, -0.32, 0.095, 0.26, 1, 0.34, 0.060, 0.0),
            (1.00, 170, 170, -0.62, 0.120, 0.32, -1, 0.30, 0.045, 1.0),
            (1.00, 198, 195, -0.34, 0.100, 0.27, -1, 0.34, 0.060, 0.4),
            (0.95, 226, 219, -0.58, 0.115, 0.31, 1, 0.31, 0.045, 0.0),
            (0.65, 254, 244, -0.38, 0.105, 0.28, -1, 0.34, 0.055, 0.9),
            (0.35, 283, 268, -0.52, 0.100, 0.27, 1, 0.34, 0.040, 0.0)):
        keys = [seat(t), over(a0, 66, 0.010), over((a0 + a1) / 2, 44, 0.012)]
        keys += [pol(a1, cloud(a1, z) - 0.055 + o * smooth((0.4 - z) / 0.5), z) for z in np.arange(0.12, z1 + 0.1, -0.24)]
        keys.append(pol(a1, cloud(a1, z1) + o, z1))
        ringlet(k, keys, R, p, p * 0.88, 0.045, hand, st - 0.12, 0.36, per=6.8, root=0.6, phase=ph, end=0.45, tip=0.24)
    # middle ones that fill the back of the head under the crown
    for a, el, z1, R, p, hand, ph in ((157, 50, -0.16, 0.085, 0.24, 1, 0.0), (212, 52, -0.10, 0.090, 0.25, -1, 0.6)):
        keys = [over(a, el + 14, -0.030), over(a, el, 0.022), over(a, el - 22, 0.035)]
        keys += [pol(a, cloud(a, z) + o, z) for z, o in ((0.06, 0.0), (z1, 0.03))]
        ringlet(k, keys, R, p, p * 0.88, 0.040, hand, 0.10, 0.35, per=7, root=0.8, phase=ph, end=0.6, tip=0.24)
    # short springs over the seams that catch the light
    for a, el, z1, R, p, hand in ((127, 34, -0.18, 0.070, 0.20, -1), (184, 38, -0.12, 0.075, 0.21, 1), (236, 36, -0.22, 0.080, 0.22, -1)):
        zs = np.linspace(0.12, z1, 3)
        keys = [over(a, el + 18, -0.030), over(a, el, 0.035)] + [pol(a, cloud(a, z) + 0.035 * (i + 1) - 0.035, z) for i, z in enumerate(zs)]
        ringlet(k, keys, R, p, p * 0.88, 0.036, hand, 0.10, 0.35, "hairlight", per=6.4, root=1.1, end=0.6, tip=0.24)
    # beside the face
    ringlet(k, [seat(0.05), over(22, 54, 0.024), over(48, 38, 0.020), pol(68, 0.560, 0.10),
                pol(69, 0.600, -0.15), pol(68, 0.62, -0.42), pol(67, 0.64, -0.60)], 0.080, 0.24, 0.19, 0.040, 1, 0.34, 0.25, root=0.9, per=6.8, end=0.6, tip=0.24)
    ringlet(k, [seat(0.05), over(-40, 50, 0.016), over(-60, 36, 0.016), pol(-70, 0.555, 0.10),
                pol(-70, 0.595, -0.15), pol(-69, 0.61, -0.36), pol(-69, 0.62, -0.46)], 0.070, 0.21, 0.17, 0.040, -1, 0.30, 0.25, root=0.9, per=6.8, end=0.6, tip=0.24)
    # on the forehead: two big clean curls from the parting along the hairline, high over the brows
    for pts, R, p, h, st in (
            (((-2, 47, 0.012), (16, 43, 0.040), (34, 35, 0.052), (47, 24, 0.045)), 0.068, 0.25, 1, 0.12),
            (((-27, 47, 0.012), (-39, 38, 0.040), (-51, 25, 0.040)), 0.060, 0.22, -1, 0.12)):
        ringlet(k, [seat(0.03)] + [over(*q) for q in pts], R, p, p * 0.98, 0.034, h, st, 0.30, per=8, root=0.6, end=0.6, tip=0.24)
    return k
