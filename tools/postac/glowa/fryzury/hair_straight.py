"""hair_straight: long, sleek, straight hair: a high bare forehead, a centre parting, both sides tucked behind the ears, a
calm wide fall of a few big flat locks to the middle of the back that ends in short broad points of different lengths. The
hairline comes down over the temples to the ears' tops and is broken by loose strands; one slim strand a side comes from
behind the ear to the collarbone.

One smooth sheet carries everything. q runs across it: -1 / +1 = the edge that goes from the front of the parting along the
hairline and behind the left / right ear, 0 = from the crown down the middle of the back. v runs down it: 0 = the parting,
0.4 = the ears' level, 1 = past the ends. A lock is a strip of the sheet with a little height, so all locks lie on one calm
surface whatever they do. The loose strands (`wisp`, `front`) are laid by hand over it."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from fryzury.hair_long import spline
from fryzury.hair_short import guide as over_head
from fryzury.hair_short import strand
from fryzury.hair_slicked import bends, tress

LINE = w.Hairline({0: 0.392, 18: 0.402, 40: 0.330, 56: 0.215, 70: 0.140, 92: 0.120, 104: 0.060, 114: -0.030, 126: -0.17,
                   150: -0.31, 180: -0.34})
# directions (azimuth, elevation) over the skull between the parting and the ears' level, for q = 0, 0.5, 1
HEAD_KEYS = (((180, 60), (72, 66), (26, 41)), ((180, 42), (112, 47), (56, 22)), ((180, 23), (133, 27), (92, 15.5)),
             ((180, 2), (147, 2), (117, 0)))
# the fall: z, half width, depth at the middle, how much nearer the sheet's edge is (share of the depth)
FALL = ((-0.25, 0.515, 0.565, 0.44), (-0.50, 0.500, 0.570, 0.34), (-0.80, 0.520, 0.590, 0.26), (-1.10, 0.535, 0.605, 0.24),
        (-1.40, 0.500, 0.605, 0.24), (-1.75, 0.430, 0.590, 0.24))
NQ, NV = 57, 61
LIFT = 0.037


def part(t):
    """The parting: t 0 = the front hairline, 1 = the crown."""
    return w.HEAD.shoot(np.array([[0.0, 0.375 - 0.60 * t, 0.0]]), np.array([[0, 0, 1.0]]))[0]


def ray(az, el):
    a, e = math.radians(az), math.radians(el)
    return V(math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))


def guide(q):
    """One line of the sheet, q 0..1 (the right side)."""
    root = part(1 - q)[None]
    keys = [(root + w.HEAD.normal(root, 0.05) * (0.034 - 0.016 * (1 - q) ** 4))[0] + V(0.012, 0, 0)]
    for a, b, c in HEAD_KEYS:
        a, b, c = ray(*a), ray(*b), ray(*c)
        d = unit(a * (1 - q) * (1 - 2 * q) + b * 4 * q * (1 - q) + c * q * (2 * q - 1))
        p = w.HEAD.shoot(np.zeros((1, 3)), d[None])
        high = 0.034 * smooth((d[2] - 0.45) / 0.5) * (1 - 0.8 * q)  # a little height at the crown rounds the skull off
        keys.append((p + w.HEAD.normal(p, 0.05) * (LIFT + high))[0])
    for z, wd, dp, near in FALL:
        keys.append(V(wd * math.sin(q * 1.35) / math.sin(1.35), -dp * (1 - near * q ** 2.6), z))
    n = len(keys)
    # by key, not by length: neighbours stay level
    P = np.vstack([keys[0], keys, 2 * keys[-1] - keys[-2]])
    x = np.linspace(0, n - 1, NV)
    i = np.minimum(x.astype(int), n - 2)
    t = (x - i)[:, None]
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    P = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
    for _ in range(3):
        for j in range(3, NV):
            lim = LIFT + 0.035 * smooth((-0.35 - P[j][2]) / 0.3)
            for _ in range(4):
                s, g = w.GRID.at(w.GRID.solid, P[j])
                if s >= lim:
                    break
                P[j] = P[j] + unit(g) * (lim - s)
        for _ in range(10):
            P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return P


class Sheet:
    def __init__(self):
        half = np.array([guide(q) for q in np.linspace(0, 1, NQ // 2 + 1)])
        self.P = np.concatenate([half[:0:-1] * V(-1, 1, 1), half])
        for _ in range(2):
            self.P[1:-1] = 0.25 * self.P[:-2] + 0.5 * self.P[1:-1] + 0.25 * self.P[2:]
        a, b = int(0.10 * NV), int(0.62 * NV)  # rounds the outline where the skull turns into the fall
        k = np.sin(np.pi * np.linspace(0, 1, b - a))[None, :, None] ** 0.5
        for _ in range(30):
            M = 0.5 * (self.P[:, a - 1:b - 1] + self.P[:, a + 1:b + 1])
            self.P[:, a:b] += 0.5 * k * (M - self.P[:, a:b])
        n = np.cross(np.gradient(self.P, axis=1), np.gradient(self.P, axis=0))
        out = self.P - V(0, 0, 0) * 1.0
        out = out * np.where(out[..., 2:] < 0, V(1, 1, 0), V(1, 1, 1))
        n = unit(n) * np.sign(np.sum(n * out, -1, keepdims=True))
        up = w.HEAD.normal(self.P[:, :5], 0.06)  # at the parting the two halves share the skull's normal
        k = smooth(np.arange(5) / 4)[None, :, None]
        n[:, :5] = unit(up * (1 - k) + n[:, :5] * k)
        self.N = n

    def __call__(self, q, v, h):
        q, v, h = np.broadcast_arrays(np.asarray(q, float), np.asarray(v, float), np.asarray(h, float))
        over = q - np.clip(q, -1, 1)
        a = (np.clip(q, -1, 1) + 1) / 2 * (NQ - 1)
        b = np.clip(v, 0, 1) * (NV - 1)
        i, j = np.minimum(a.astype(int), NQ - 2), np.minimum(b.astype(int), NV - 2)
        s, t = (a - i)[..., None], (b - j)[..., None]

        def mix(F):
            return (F[i, j] * (1 - s) + F[i + 1, j] * s) * (1 - t) + (F[i, j + 1] * (1 - s) + F[i + 1, j + 1] * s) * t
        P, N = mix(self.P), unit(mix(self.N))
        return P + N * (h - 0.25 * np.abs(over))[..., None]


def put(k, role, v, uv, faces, out):
    """Faces turned to `out` (a direction per vertex)."""
    f = faces[len(faces) // 2]
    if np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]) @ out[f[0]] < 0:
        faces = [f[::-1] for f in faces]
    k.add(role, v, w.vertex_normals(v, faces), uv, faces)


def lock(k, S, q, half, v0, v1, height, base=0.0, role="hair", n=15, cols=6, drift=0.0, end=0.0, root=0.85, belly=0.74,
         tip=0.12, ridge=0.0, under=True):
    """A strip of the sheet round q, `half` its half width (in q), from v0 to v1: `height` over `base`; `drift` = a slow
    lean all the way, `end` = where its point goes aside; `ridge` moves its crest."""
    # the root rises at once (a narrow parting); then rows close together over the skull, sparse down the straight fall
    x = np.linspace(0, 1, n - 2)[1:]
    t = np.concatenate([[0, 0.018, 0.052], np.interp(x, [0, 0.52, 0.80, 1], [0.052, 0.40, 0.80, 1])])
    v = v0 + (v1 - v0) * t
    wd = np.where(t < belly, root + (1 - root) * smooth(t / belly),
                  tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** 2.4)) * half
    qc = q + drift * (t - 0.4) + end * smooth((t - belly) / (1 - belly))
    c = np.linspace(-1, 1, cols)
    e = np.clip(1 - np.abs(c) ** 2.6, 0, 1) ** 0.7 * (1 + ridge * c)
    e[0] = e[-1] = -0.95 if base > 0.04 else -0.30  # upper locks sink their edges into the ones below
    grow = np.interp(t, [0, 0.018, 0.052, 0.12], [0, 0.30, 0.70, 1])
    if v0 >= 0.1 or base > 0.04:  # the upper ones rise slowly: no steps along the parting
        grow = grow * smooth(0.25 * (v0 < 0.1) + t / 0.25)
    sink = 0.012 if abs(q) < 0.15 and v0 < 0.1 else 0.030  # the crown's middle fills the parting's end, level with the rest
    H = -sink * np.interp(t, [0, 0.018, 0.10], [1, 0, 0])[:, None] + base * grow[:, None] + height * grow[:, None] * e[None] * np.sqrt(wd / half)[:, None]
    Q = S(qc[:, None] + wd[:, None] * c[None], v[:, None], H)
    apex = S(qc[-1], v1 + 0.012, base)
    vs = np.vstack([Q.reshape(-1, 3), apex])
    u0 = k.rand(0, 1)
    vv = 0.95 - 0.90 * v / max(v1, 0.75)
    uv = np.stack([np.broadcast_to(u0 + (c + 1) * half * 0.80, (n, cols)), np.repeat(vv[:, None], cols, 1)], -1)
    uv = np.vstack([uv.reshape(-1, 2), [u0 + half * 0.8, 0.03]])
    m = cols
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    f += [((n - 1) * m + j, n * m, (n - 1) * m + j + 1) for j in range(m - 1)]
    out = np.repeat(S(qc, v, 1.0) - S(qc, v, 0.0), m, 0)
    out = np.vstack([out, out[-1:]])
    put(k, role, vs, uv, f, out)
    if under:  # seen where the ends pass the lining
        a = int(np.argmax(v > 0.60))
        ub = np.vstack([Q[a:, 0], Q[a:, -1], apex])
        r = n - a
        fb = [(i, i + 1, r + i + 1, r + i) for i in range(r - 1)] + [(r - 1, 2 * r, 2 * r - 1)]
        uu = uv[:-1].reshape(n, m, 2)
        o = -out[:-1].reshape(n, m, 3)[a:, 0]
        put(k, "hairdark", ub, np.vstack([uu[a:, 0], uu[a:, -1], uv[-1:]]), fb, np.vstack([o, o, o[-1:]]))


def lining(k, S):
    """The dark mass under the locks from the ears down, its hem in points hidden under theirs."""
    qs = np.linspace(-1.0, 1.0, 17)
    rows = np.linspace(0, 1, 6)
    hem = 0.800 - 0.10 * qs ** 2 + 0.018 * (-1.0) ** np.arange(17)
    v = 0.34 + (hem[:, None] - 0.34) * rows[None]
    P = S(qs[:, None], v, -0.022 + 0.026 * (np.abs(qs[:, None]) > 0.99)).reshape(-1, 3)  # its edges close on the locks
    N = (S(qs[:, None], v, 1.0) - S(qs[:, None], v, 0.0)).reshape(-1, 3)
    n, m = len(qs), len(rows)
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    uv = np.stack([np.repeat(np.linspace(0, 2, n)[:, None], m, 1), 0.8 - 0.7 * v], -1).reshape(-1, 2)
    put(k, "hairdark", P, uv, f, N)
    put(k, "hairdark", P - N * 0.010, uv, f, -N)


def crown(k, S):
    """The floor of the crown: a dark strip under the parting and a dark dome under the roots behind it, so nothing shows
    between the locks where the parting ends."""
    P = np.array([part(t) for t in np.linspace(0.12, 0.95, 6)])
    N = w.HEAD.normal(P, 0.05)
    side = V(0.040, 0, 0)
    v = np.vstack([P + N * 0.0225 - side, P + N * 0.0225 + side])
    uv = np.stack([np.repeat([0.30, 0.44], 6), np.tile(np.linspace(0.9, 0.4, 6), 2)], -1)
    put(k, "hairdark", v, uv, [(i, i + 1, i + 7, i + 6) for i in range(5)], np.vstack([N, N]))
    qs, vs = np.linspace(-0.45, 0.45, 7), np.array([0.0, 0.07, 0.15, 0.26])
    q, x = np.meshgrid(qs, vs, indexing="ij")
    h = np.array([-0.004, 0.002, 0.004, -0.02])[None] + 0 * q
    f = [(i * 4 + j, i * 4 + 4 + j, i * 4 + 5 + j, i * 4 + 1 + j) for i in range(6) for j in range(3)]
    put(k, "hairdark", S(q, x, h).reshape(-1, 3), np.stack([q, 0.9 - x], -1).reshape(-1, 2), f,
        (S(q, x, 1.0) - S(q, x, 0.0)).reshape(-1, 3))


def wisp(k, s, pts, width, thick=0.022, role="hair", n=7, **kw):
    """A loose strand on the skull through (azimuth, elevation, lift) points."""
    strand(k, over_head([(s * a, e, h) for a, e, h in pts], n), width, thick, role, **{"tip": 0.02, "prof": 3, **kw})


def front(k, s, pts, width, thick, n=12, **kw):
    """A slim strand from behind the ear, under its lobe and along the jaw to the collarbone. It runs inside x 0.42 below
    z -0.6: there an open high collar (the mage's) has its gap."""
    P = spline([V(s * x, y, z) for x, y, z in pts], 40)
    for _ in range(14):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    tress(k, bends(P, n), width, thick, **{"tip": 0.03, "arch": 0.3, **kw})


def build(seed=5):
    k = w.Kit(seed)
    k.cap(LINE, top=0.020, band=0.16, nt=32, ns=8, role="hairdark")
    S = Sheet()
    lining(k, S)
    crown(k, S)
    # the big flat locks: q, half width, v of the end, base, drift, end
    for q, hf, v1, b, dr, en, rg, role in (
            (0.70, 0.190, 0.80, 0.000, 0.02, 0.05, 0.2, "hair"), (-0.70, 0.195, 0.84, 0.000, -0.02, -0.03, -0.2, "hair"),
            (0.02, 0.190, 0.965, 0.018, 0.00, 0.03, 0.1, "hair"),
            (0.355, 0.200, 0.90, 0.026, 0.03, -0.05, -0.2, "hair"), (-0.345, 0.205, 0.93, 0.026, -0.03, 0.05, 0.2, "hair")):
        lock(k, S, q, hf, 0.0, v1, 0.055, b, role, drift=dr, end=en, ridge=rg, cols=8, n=19, belly=0.74)
    # the edges: from the front of the parting along the hairline, round behind the ear
    for s in (1, -1):
        lock(k, S, s * 0.915, 0.115, 0.0, 0.74 if s > 0 else 0.70, 0.050, 0.004, "hair", drift=0.0, end=-0.10 * s, ridge=0.2 * s,
             root=0.7, n=20)
    # middle ones over the seams
    for q, hf, v0, v1, dr, en, role in (
            (0.245, 0.075, 0.00, 0.86, 0.05, 0.02, "hairlight"), (-0.150, 0.085, 0.05, 0.86, -0.02, -0.02, "hair"),
            (0.60, 0.085, 0.00, 0.755, 0.05, 0.04, "hair"), (-0.505, 0.075, 0.00, 0.865, -0.02, -0.04, "hairlight"),
            (0.80, 0.060, 0.00, 0.69, 0.0, -0.03, "hairlight"), (-0.81, 0.070, 0.00, 0.76, 0.0, 0.02, "hair")):
        lock(k, S, q, hf, v0, v1, 0.035, 0.054, role, drift=dr, end=en, cols=5, n=15, root=0.4)
    # a few thin strands at the ends
    for q, v0, v1, en in ((0.27, 0.55, 0.955, 0.04), (-0.22, 0.55, 0.985, -0.03), (-0.47, 0.50, 0.90, 0.02),
                          (0.64, 0.50, 0.87, 0.06), (-0.86, 0.45, 0.80, -0.03)):
        lock(k, S, q, 0.030, v0, v1, 0.018, 0.020, "hair", end=en, cols=3, n=8, root=0.2, belly=0.5)
    # the temples: down before the ear, never over it
    for s in (1, -1):
        wisp(k, s, [(46, 32, 0.00), (62, 23, 0.030), (74, 11, 0.022), (79, -3, 0.004)], 0.13, 0.028, prof=5, root=0.5)
        wisp(k, s, [(30, 39, 0.00), (50, 28, 0.034), (68, 19, 0.034), (84, 14, 0.02)], 0.10, 0.026, n=8, root=0.5)
    # loose strands over the forehead, no two alike
    wisp(k, 1, [(7, 49, 0.03), (14, 42, 0.056), (27, 32, 0.028), (38, 18, 0.008)], 0.085, n=10)
    wisp(k, -1, [(5, 50, 0.03), (10, 43, 0.054), (18, 35, 0.026), (24, 27, 0.008)], 0.060, n=8)
    wisp(k, -1, [(20, 45, 0.03), (32, 36, 0.050), (43, 25, 0.024), (51, 11, 0.008)], 0.080, n=9)
    # behind the ears, down the neck to the collarbones
    for s in (1, -1):
        d = 0.0 if s > 0 else 0.07
        front(k, s, [(0.49, -0.20, 0.04), (0.515, -0.14, -0.16), (0.485, -0.05, -0.34), (0.405, 0.06, -0.52),
                     (0.340, 0.19, -0.70), (0.325, 0.33, -0.87), (0.32, 0.42, -1.06 + d)], 0.18, 0.034, n=12, root=0.5, belly=0.55,
              ridge=0.4 * s)
        front(k, s, [(0.50, -0.20, -0.04), (0.530, -0.11, -0.22), (0.490, 0.00, -0.38), (0.405, 0.13, -0.55),
                     (0.345, 0.26, -0.70), (0.330, 0.37, -0.86 + d)], 0.09, 0.024, n=9, prof=3, root=0.5, belly=0.5)
    return k
