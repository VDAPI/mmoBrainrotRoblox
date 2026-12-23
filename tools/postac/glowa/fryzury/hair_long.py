"""hair_long: long loose waves from a parting on the character's left. The bigger half sweeps over the forehead and falls
loose over the right ear, the other half is tucked behind the left ear; at the back the waves reach the shoulder blades.

One smooth sheet (as in hair_straight) carries the locks, so it is one mass from every side: q runs from the edge behind
the left ear (-1) round the back (0) and the right ear (1.4) to the edge beside the face (2), v down it (0 = the parting).
The hem falls in one line: the collarbone beside the face, the shoulder under the ear, then the back. The waves are in
the sheet, so neighbours swing together; a lock is a strip with a little height, its own drift and end (given as a z).
The middle of the back lies outside the outfits' collars, the sides go into them (the mage's collar, the priest's hood).

`spline`, `strand` and `path` are used by other hairstyles and beards."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

LINE = w.Hairline({0: 0.418, 22: 0.425, 42: 0.378, 58: 0.285, 74: 0.150, 90: 0.10, 108: 0.00, 125: -0.20, 150: -0.31,
                   180: -0.34, -14: 0.412, -34: 0.385, -52: 0.290, -68: 0.215, -90: 0.185, -104: 0.100, -114: -0.02,
                   -126: -0.17, -150: -0.31}, mirror=False)
WAVE = 1.00  # path(): studs of height per wave
NV = 81

# a guide: q, its place on the parting, then keys: (azimuth, elevation, lift) over the skull, x y z below it
GUIDES = (
    (-1.0, 0.00, (-32, 42, 0.034), (-60, 29, 0.030), (-92, 19.5, 0.034), (-115, 2, 0.040),
     (-0.475, -0.310, -0.25), (-0.450, -0.340, -0.50), (-0.500, -0.380, -0.80), (-0.540, -0.410, -1.10), (-0.500, -0.440, -1.40), (-0.420, -0.450, -1.70)),
    (-0.6, 0.42, (-66, 62, 0.068), (-95, 45, 0.062), (-122, 26, 0.036), (-138, 2, 0.045),
     (-0.390, -0.505, -0.25), (-0.370, -0.560, -0.50), (-0.390, -0.635, -0.80), (-0.400, -0.655, -1.10), (-0.380, -0.600, -1.40), (-0.320, -0.520, -1.70)),
    (-0.2, 0.92, (-150, 64, 0.070), (-162, 45, 0.062), (-165, 24, 0.036), (-166, 1, 0.045),
     (-0.140, -0.585, -0.25), (-0.135, -0.605, -0.50), (-0.140, -0.665, -0.80), (-0.145, -0.680, -1.10), (-0.140, -0.630, -1.40), (-0.120, -0.550, -1.70)),
    (0.2, 1.00, (160, 66, 0.070), (164, 45, 0.062), (166, 24, 0.036), (167, 1, 0.045),
     (0.140, -0.585, -0.25), (0.135, -0.605, -0.50), (0.140, -0.665, -0.80), (0.145, -0.680, -1.10), (0.140, -0.630, -1.40), (0.120, -0.550, -1.70)),
    (0.6, 0.88, (100, 68, 0.070), (124, 47, 0.062), (136, 25, 0.040), (145, 2, 0.045),
     (0.370, -0.525, -0.25), (0.365, -0.575, -0.50), (0.390, -0.645, -0.80), (0.400, -0.660, -1.10), (0.380, -0.605, -1.40), (0.320, -0.520, -1.70)),
    (1.0, 0.66, (72, 67, 0.076), (100, 47, 0.070), (113, 24, 0.060), (0.505, -0.330, 0.02),
     (0.520, -0.360, -0.25), (0.490, -0.450, -0.50), (0.505, -0.550, -0.80), (0.520, -0.580, -1.10), (0.500, -0.560, -1.40), (0.420, -0.500, -1.70)),
    (1.35, 0.40, (50, 66, 0.085), (80, 47, 0.085), (96, 24, 0.078), (0.590, -0.090, 0.02),
     (0.585, -0.120, -0.25), (0.530, -0.180, -0.50), (0.490, -0.250, -0.76), (0.560, -0.370, -1.05), (0.580, -0.480, -1.35), (0.500, -0.500, -1.65)),
    (1.68, 0.16, (27, 58, 0.085), (57, 43, 0.085), (75, 21, 0.078), (0.595, 0.140, 0.02),
     (0.585, 0.130, -0.25), (0.530, 0.100, -0.48), (0.560, 0.080, -0.70), (0.640, 0.050, -0.80), (0.720, 0.030, -0.95), (0.760, 0.020, -1.20)),
    (2.00, 0.00, (4, 48, 0.048), (35, 39, 0.036), (59, 20, 0.040), (0.550, 0.290, 0.02),
     (0.530, 0.305, -0.22), (0.470, 0.335, -0.44), (0.400, 0.405, -0.68), (0.380, 0.470, -0.90), (0.380, 0.480, -1.20), (0.380, 0.480, -1.50)))


def part(t):
    """The parting: t 0 = the front hairline, 1 = the crown."""
    return w.HEAD.shoot(np.array([[-0.150 + 0.095 * t, 0.385 - 0.62 * t, 0.0]]), np.array([[0, 0, 1.0]]))[0]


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


def catmull(P, x):
    """Rows P read at the fractional indices x: a smooth curve through all of them."""
    P = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    i = np.minimum(x.astype(int), len(P) - 4)
    t = (x - i).reshape((-1,) + (1,) * (P.ndim - 1))
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


class Sheet:
    """A smooth surface through guides; `amp` studs of side waves, `wave` studs of height each, their phase leaning by
    `lean` radians over q."""

    def __init__(self, guides, amp, wave, phase=0.0, lean=1.0, nq=61, free=0.10):
        qs = np.array([g[0] for g in guides], float)
        K = []
        for _, t, *keys in guides:
            root = part(t)[None]
            row = [(root + w.HEAD.normal(root, 0.05) * 0.030)[0]]
            for a, b, c in keys:
                row.append(w.on_head(a, b, c) if abs(a) > 1 else V(a, b, c))
            K.append(row)
        K = np.array(K)
        self.q = np.linspace(qs[0], qs[-1], nq)
        P = catmull(K, np.interp(self.q, qs, np.arange(len(qs))))
        P = catmull(P.transpose(1, 0, 2), np.linspace(0, K.shape[1] - 1, NV)).transpose(1, 0, 2)
        for _ in range(3):
            for i in range(nq):
                for j in range(3, NV):
                    for _ in range(3):
                        s, g = w.GRID.at(w.GRID.solid, P[i, j])
                        if s >= 0.036:
                            break
                        P[i, j] += unit(g) * (0.036 - s)
            P[:, 1:-1] = 0.25 * P[:, :-2] + 0.5 * P[:, 1:-1] + 0.25 * P[:, 2:]
            P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        N = self.normals(P)
        S = unit(np.gradient(P, axis=0))
        z = P[..., 2]
        a = 2 * math.pi * z / wave + phase + lean * self.q[:, None]
        k = (smooth((free - z) / 0.55) * amp * (1 - 0.55 * smooth(self.q - 0.8))[:, None])[..., None]
        self.P = P + S * np.sin(a)[..., None] * k + N * np.cos(a)[..., None] * k * 0.30
        self.N = self.normals(self.P)

    def low(self, q, z):
        """The v at which the sheet's line q comes down to z."""
        P = self(np.full(200, q), np.linspace(0, 1, 200), 0.0)
        return float(np.interp(-z, np.maximum.accumulate(-P[:, 2]), np.linspace(0, 1, 200)))

    @staticmethod
    def normals(P):
        n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        out = P * np.where(P[..., 2:] < 0, V(1, 1, 0), V(1, 1, 1))
        n = n * np.sign(np.sum(n * out, -1, keepdims=True))
        up = w.HEAD.normal(P[:, :6], 0.06)  # at the parting all share the skull's normal
        k = smooth(np.arange(6) / 5)[None, :, None]
        n[:, :6] = unit(up * (1 - k) + n[:, :6] * k)
        return n

    def __call__(self, q, v, h):
        q, v, h = np.broadcast_arrays(np.asarray(q, float), np.asarray(v, float), np.asarray(h, float))
        lo, hi = self.q[0], self.q[-1]
        c = np.clip(q, lo, hi)
        a, b = (c - lo) / (hi - lo) * (len(self.q) - 1), np.clip(v, 0, 1) * (NV - 1)
        i, j = np.minimum(a.astype(int), len(self.q) - 2), np.minimum(b.astype(int), NV - 2)
        s, t = (a - i)[..., None], (b - j)[..., None]

        def mix(F):
            return (F[i, j] * (1 - s) + F[i + 1, j] * s) * (1 - t) + (F[i, j + 1] * (1 - s) + F[i + 1, j + 1] * s) * t
        return mix(self.P) + unit(mix(self.N)) * (h - 0.25 * np.abs(q - c))[..., None]


def put(k, role, v, uv, faces, out):
    """Faces turned to `out` (a direction per vertex)."""
    f = faces[len(faces) // 2]
    if np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]) @ out[f[0]] < 0:
        faces = [f[::-1] for f in faces]
    k.add(role, v, w.vertex_normals(v, faces), uv, faces)


def rows(S, q, v0, v1, n):
    """n places down a lock, closer where the sheet bends: round arcs for the same triangles."""
    v = np.linspace(v0, v1, 90)
    P = S(np.full(90, q), v, 0.0)
    T = np.diff(P, axis=0)
    d = np.linalg.norm(T, axis=-1)
    turn = np.concatenate([[0], np.linalg.norm(np.diff(T / d[:, None], axis=0), axis=-1)])
    c = d / d.sum() + 1.8 * np.convolve(turn, np.ones(11) / 11, "same") / max(turn.sum(), 1e-6)
    L = np.concatenate([[0], np.cumsum(c)])
    x = np.interp(np.linspace(0, L[-1], n - 1), L, v)
    return np.concatenate([x[:1], [x[0] + 0.3 * (x[1] - x[0])], x[1:]])  # the root rises at once


def lock(k, S, q, half, v0, z1, height, base=0.0, role="hair", n=18, cols=6, drift=0.0, end=0.0, root=0.75, belly=0.55,
         tip=0.07, ridge=0.0, sway=0.0, kick=0.0, under=0.45, sink=0.35):
    """A strip of the sheet round q, `half` its half width (in q), from v0 down to the height z1, `height` over `base`. `drift` = a slow
    lean, `sway` = a wave of its own, `end` / `kick` = its point goes aside / off the sheet, `ridge` moves its crest;
    an underside from v = `under` down; `sink` = how deep its edges go."""
    v1 = S.low(q, z1)
    v = rows(S, q, v0, v1, n)
    n = len(v)
    t = (v - v0) / (v1 - v0)
    f = np.clip((t - belly) / (1 - belly), 0, 1)
    wd = np.where(t < belly, root + (1 - root) * smooth(t / belly), tip + (1 - tip) * (1 - f ** 1.7)) * half
    qc = q + drift * (t - 0.4) + end * f ** 1.5 + sway * np.sin(2 * math.pi * 1.25 * t + 9 * q) * smooth(t / 0.5)
    c = np.linspace(-1, 1, cols)
    e = np.clip(1 - np.abs(c) ** 2.4, 0, 1) ** 0.7 * (1 + ridge * c)
    e[0] = e[-1] = -0.90 if base > 0.03 else -sink  # upper locks sink their edges into the ones below
    grow = smooth(0.25 + t / 0.10) if v0 < 0.05 else smooth(t / 0.22)
    H = (base * grow + kick * f ** 2)[:, None] + (height * grow * np.sqrt(wd / half))[:, None] * e[None] \
        - 0.022 * (1 - grow)[:, None]
    Q = S(qc[:, None] + wd[:, None] * c[None], v[:, None], H)
    apex = S(qc[-1] + 0.25 * (qc[-1] - qc[-2]), min(v1 + 0.016, 1.0), base + kick)
    vs = np.vstack([Q.reshape(-1, 3), apex])
    u0, m = k.rand(0, 1), cols
    span = np.linalg.norm(Q[n // 2, -1] - Q[n // 2, 0]) / 1.10
    uv = np.stack([np.broadcast_to(u0 + (c + 1) / 2 * span, (n, m)),
                   np.repeat((0.94 - 0.90 * v / max(v1, 0.7))[:, None], m, 1)], -1)
    uv = np.vstack([uv.reshape(-1, 2), [u0 + span / 2, 0.03]])
    fs = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    fs += [((n - 1) * m + j, n * m, (n - 1) * m + j + 1) for j in range(m - 1)]
    out = np.repeat(S(qc, v, 1.0) - S(qc, v, 0.0), m, 0)
    put(k, role, vs, uv, fs, np.vstack([out, out[-1:]]))
    a = int(np.argmax(v > under))
    ub = np.vstack([Q[a:, 0], Q[a:, -1], apex])
    r = n - a
    fb = [(i, i + 1, r + i + 1, r + i) for i in range(r - 1)] + [(r - 1, 2 * r, 2 * r - 1)]
    uu = uv[:-1].reshape(n, m, 2)
    o = -out.reshape(n, m, 3)[a:, 0]
    put(k, "hairdark", ub, np.vstack([uu[a:, 0], uu[a:, -1], uv[-1:]]), fb, np.vstack([o, o, o[-1:]]))


def lining(k, S, qs, v0, hem, nr):
    """The dark mass under a sheet's locks, its hem in points hidden under theirs."""
    r = np.linspace(0, 1, nr)
    v = v0 + (hem[:, None] - v0) * r[None]
    P = S(qs[:, None], v, -0.024).reshape(-1, 3)
    N = (S(qs[:, None], v, 1.0) - S(qs[:, None], v, 0.0)).reshape(-1, 3)
    n, m = len(qs), nr
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    uv = np.stack([np.repeat((qs * 1.2)[:, None], m, 1), 0.8 - 0.7 * v], -1).reshape(-1, 2)
    put(k, "hairdark", P, uv, f, N)
    put(k, "hairdark", P - N * 0.010, uv, f, -N)


def build(seed=5):
    k = w.Kit(seed)
    k.cap(LINE, top=0.034, band=0.16, nt=26, ns=7, role="hairdark")
    S = Sheet(GUIDES, 0.066, 0.90, phase=0.4, lean=1.7)
    qs = np.linspace(-0.98, 1.94, 20)
    hem = np.interp(qs, (-1, -0.5, 0.3, 0.9, 1.35, 1.9), (-0.62, -1.10, -1.14, -0.94, -0.68, -0.50))
    lining(k, S, qs, 0.20, np.array([S.low(q, z) for q, z in zip(qs, hem)]) + 0.012 * (-1.0) ** np.arange(20), 7)
    # the big waves, wide ones under, wide ones over their seams: the longest in the middle of the back, no two ends level
    for q, hf, z1, b, dr, en, rg, role in (
            (-0.72, 0.200, -1.30, 0.000, 0.00, 0.06, -0.2, "hair"), (0.02, 0.190, -1.60, 0.000, 0.02, 0.05, 0.1, "hair"),
            (0.70, 0.190, -1.33, 0.000, 0.00, -0.05, 0.2, "hair"), (1.24, 0.190, -1.00, 0.000, 0.00, -0.06, 0.1, "hair"),
            (1.70, 0.170, -0.66, 0.000, 0.00, -0.05, 0.0, "hair"),
            (-0.36, 0.215, -1.50, 0.024, -0.02, -0.06, -0.2, "hair"), (0.37, 0.210, -1.45, 0.024, 0.02, 0.07, 0.2, "hair"),
            (0.98, 0.200, -1.16, 0.024, 0.02, -0.08, 0.2, "hair"), (1.47, 0.200, -0.71, 0.022, 0.02, -0.08, 0.2, "hair"),
            (1.89, 0.130, -0.74, 0.020, 0.00, 0.00, 0.2, "hairlight")):
        lock(k, S, q, hf, 0.0, z1, 0.060, b, role, drift=dr, end=en, ridge=rg, cols=6, n=21 if q < 1.1 else 18, under=0.45 if q < 1.8 else 0.06,
             sink=0.35 if q < 1.8 else 1.0)
    # the left edge: along the hairline and behind the ear
    lock(k, S, -0.925, 0.105, 0.0, -1.02, 0.052, 0.006, "hair", end=0.02, ridge=-0.2, n=18, cols=5, under=0.06)
    # shorter layers over the seams
    for q, hf, z1, dr, en, sw, kc, role in (
            (-0.17, 0.110, -1.17, -0.04, 0.05, 0.02, 0.02, "hair"), (0.20, 0.100, -1.33, 0.03, -0.05, 0.02, 0.01, "hairlight"),
            (-0.56, 0.095, -1.07, 0.02, -0.06, 0.02, 0.02, "hairlight"), (0.62, 0.110, -1.05, 0.00, 0.07, 0.02, 0.02, "hair"),
            (1.22, 0.090, -0.72, 0.02, -0.07, 0.02, 0.02, "hairlight")):
        lock(k, S, q, hf, 0.0, z1, 0.040, 0.047, role, drift=dr, end=en, sway=sw, kick=kc, cols=5, n=16, root=0.45, under=0.6)
    # loose hairs that break the hairline: the left temple, before the ear, the forehead
    for keys, wd in (
            (((-48, 35, 0.024), (-65, 25, 0.034), (-78, 12, 0.032), (-81, -4, 0.022), (-77, -19, 0.022)), 0.130),
            (((-36, 39, 0.026), (-51, 30, 0.034), (-62, 19, 0.030), (-65, 5, 0.018)), 0.100),
            (((-16, 48, 0.040), (-26, 39, 0.050), (-37, 29, 0.034), (-43, 18, 0.018)), 0.080),
            (((2, 50, 0.040), (12, 42, 0.056), (24, 33, 0.034), (32, 21, 0.016)), 0.085),
            (((16, 47, 0.050), (30, 38, 0.064), (44, 27, 0.042), (52, 11, 0.022)), 0.090)):
        strand(k, spline([w.on_head(*p) for p in keys], 8), wd, 0.028, top=3, root=0.5, belly=0.35, tip=0.05)
    # short hair at the nape, round the neck: it stays inside a collar and closes the gap before the long back
    for az, r1, z, wd in ((-118, 0.40, -0.42, 0.20), (-140, 0.41, -0.48, 0.22), (180, 0.39, -0.52, 0.24), (140, 0.41, -0.48, 0.22)):
        keys = [w.on_head(az, 6, 0.012), w.on_head(az, -8, 0.018)]
        for r, h in ((0.485, -0.28), (0.450, -0.39), (r1, z)):
            keys.append(V(r * math.sin(math.radians(az)), r * math.cos(math.radians(az)), h))
        strand(k, spline(keys, 6), wd, 0.045, "hairdark", top=4, root=0.8, belly=0.3, tip=0.03, under=False)
    # thin strands: at the ends and off the edges
    for q, v0, z1, en in ((0.10, 0.50, -1.65, -0.06), (-0.30, 0.50, -1.58, 0.05), (0.52, 0.45, -1.42, 0.06), (-0.78, 0.45, -1.20, -0.06),
                          (1.10, 0.40, -1.12, -0.06), (1.62, 0.30, -0.72, -0.05)):
        lock(k, S, q, 0.030, v0, z1, 0.020, 0.040, "hair", end=en, kick=0.02, cols=3, n=9, root=0.25, belly=0.4, under=0.6)
    return k
