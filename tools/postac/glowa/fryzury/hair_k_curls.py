"""hair_k_curls ("Bujne loki"), a woman's: a cloud of big springy ringlets to the shoulders, parted on the character's
left, the widest under the ears, a few curls fallen on the forehead.

Every lock is ONE ribbon (`ringlet`): flat and broad at the parting, it runs over the scalp and winds up into a corkscrew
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
    m = np.concatenate([[0], np.cumsum(np.diff(a) / (2 * math.pi) * per + np.diff(L) / 0.21 * (1 - g[1:]))])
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
    wd = np.where(s < 0.75, root + (1 - root) * smooth(s / 0.3), tip + (1 - tip) * (1 - smooth((s - 0.75) / 0.25))) * width / 2
    h = thick * np.sqrt(wd / (width / 2))
    down = N * (0.034 - 0.022 * gg)[:, None]  # on the scalp the edges sink into the hair below
    Q = np.stack([P - B * wd[:, None] - down, P + N * h[:, None], P + B * wd[:, None] - down], 1)
    apex = P[-1] + D[-1] * wd[-1] * 1.4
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
    k.add(role, vs, w.vertex_normals(vs, g2), uv, g2)


# the cloud's half width by azimuth, at z 0.12, -0.15, -0.42
SHAPE = ((56, 0.50, 0.50, 0.44), (75, 0.53, 0.60, 0.57), (100, 0.515, 0.69, 0.70), (130, 0.57, 0.72, 0.75), (180, 0.585, 0.73, 0.76),
         (230, 0.57, 0.72, 0.75), (260, 0.515, 0.69, 0.70), (285, 0.53, 0.60, 0.57), (304, 0.50, 0.50, 0.44))


def cloud(az, z):
    a = az % 360
    r = [np.interp(a, [s[0] for s in SHAPE], [s[i] for s in SHAPE]) for i in (1, 2, 3)]
    return float(np.interp(-z, (-0.12, 0.15, 0.42, 0.62, 0.80), (r[0], r[1], r[2], r[2] - 0.05, r[2] - 0.12)))


def puff(k, inset=0.075):
    az = np.linspace(73, 287, 14)
    P = []
    for i, a in enumerate(az):
        edge = i in (0, 13)
        q = 0.05 if edge else 0.0
        row = [w.on_head(a, 58, 0.0), w.on_head(a, 38, 0.020 if edge else 0.055), w.on_head(a, 21, 0.020 if edge else 0.050)]
        for z in (0.02, -0.17, -0.42, -0.48 if edge else -0.64 + 0.03 * (-1) ** i):
            row.append(pol(a, cloud(a, z) - inset - q - (0.06 if z < -0.5 else 0), z))
        row += [pol(a, 0.42, -0.60), pol(a, 0.30, -0.30)]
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
    k.add("hairdark", v, w.vertex_normals(v, f), uv, f)


def build(seed=4):
    k = w.Kit(seed)
    k.cap(LINE, top=0.042, band=0.16, nt=20, ns=5, role="hairdark")
    puff(k)
    # the under layer, the longest: azimuth, z of the end, radius, pitch, hand, phase
    for a, z1, R, p, hand, ph in (
            (84, -0.68, 0.085, 0.24, 1, 0.0), (108, -0.80, 0.125, 0.34, -1, 1.5), (133, -0.86, 0.100, 0.26, 1, 3.0),
            (158, -0.95, 0.130, 0.34, -1, 0.5), (182, -0.84, 0.095, 0.25, 1, 2.2), (206, -0.97, 0.130, 0.33, 1, 4.0),
            (231, -0.82, 0.100, 0.27, -1, 1.0), (256, -0.82, 0.125, 0.32, 1, 2.6), (280, -0.66, 0.085, 0.24, -1, 0.6)):
        keys = [w.on_head(a, 14, 0.03)] + [pol(a, cloud(a, z) - 0.060, z) for z in np.arange(-0.04, z1 + 0.1, -0.24)]
        keys.append(pol(a, cloud(a, z1) + (0.04 if 140 < a < 220 else 0.01), z1))
        ringlet(k, keys, R, p, p * 0.80, 0.045, hand, 0.02, 0.20, per=6.5, phase=ph, end=0.60, tip=0.35)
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
        keys = [part(t) + V(0, 0, 0.026), w.on_head(a0, 66, 0.085), w.on_head((a0 + a1) / 2, 42, 0.075)]
        keys += [pol(a1, cloud(a1, z) - 0.055 + o * smooth((0.4 - z) / 0.5), z) for z in np.arange(0.12, z1 + 0.1, -0.24)]
        keys.append(pol(a1, cloud(a1, z1) + o, z1))
        ringlet(k, keys, R, p, p * 0.82, 0.045, hand, st, 0.36, per=8, root=1.5, phase=ph, end=0.65, tip=0.35)
    # short springs over the seams that catch the light
    for a, el, z1, R, p, hand in ((127, 34, -0.18, 0.070, 0.20, -1), (184, 38, -0.12, 0.075, 0.21, 1), (236, 36, -0.22, 0.080, 0.22, -1),
                                  (264, 34, -0.14, 0.070, 0.20, 1)):
        zs = np.linspace(0.12, z1, 3)
        keys = [w.on_head(a, el + 18, 0.06), w.on_head(a, el, 0.080)] + [pol(a, cloud(a, z) + 0.035 * (i + 1) - 0.035, z) for i, z in enumerate(zs)]
        ringlet(k, keys, R, p, p * 0.80, 0.036, hand, 0.10, 0.35, "hairlight", per=6.4, root=1.1, end=0.6, tip=0.35)
    # beside the face
    ringlet(k, [part(0.05) + V(0, 0, 0.02), w.on_head(22, 54, 0.08), w.on_head(48, 38, 0.07), pol(68, 0.560, 0.10),
                pol(69, 0.600, -0.15), pol(68, 0.62, -0.42), pol(67, 0.64, -0.60)], 0.080, 0.24, 0.19, 0.040, 1, 0.42, 0.25, root=1.3, per=7.2, end=0.6, tip=0.35)
    ringlet(k, [part(0.05) + V(0, 0, 0.02), w.on_head(-40, 50, 0.05), w.on_head(-60, 36, 0.06), pol(-70, 0.555, 0.10),
                pol(-70, 0.595, -0.15), pol(-69, 0.61, -0.36), pol(-69, 0.62, -0.46)], 0.070, 0.21, 0.17, 0.040, -1, 0.36, 0.25, root=1.2, per=7.2, end=0.6, tip=0.35)
    # on the forehead
    for t, pts, R, p, h, st in (
            (0.15, ((8, 52, 0.08), (22, 44, 0.100), (30, 34, 0.095), (32, 22, 0.085)), 0.062, 0.20, 1, 0.38),
            (0.02, ((-7, 48, 0.06), (1, 39, 0.090), (4, 27, 0.080)), 0.052, 0.17, -1, 0.25),
            (0.02, ((-26, 46, 0.05), (-38, 37, 0.080), (-42, 21, 0.080)), 0.056, 0.19, 1, 0.25)):
        ringlet(k, [part(t) + V(0, 0, 0.02)] + [w.on_head(*q) for q in pts], R, p, p * 0.72, 0.028, h, st, 0.30, per=8, end=0.7, tip=0.35)
    return k
