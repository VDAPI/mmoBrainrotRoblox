"""hair_k_halfup (a woman's): half up. From a centre parting the top is drawn back over the crown into a small gold leaf
clasp; a slim braid runs along its edge from each temple and ends under the clasp. The rest falls loose in soft waves to
the shoulder blades, tucked behind the ears, with one slim lock a side to the collarbone; the face stays bare.

Layers: the loose hair (strips of one waved sheet that starts under the braids: q -1 / 1 = the edges behind the ears, 0 =
the back's middle), the tail that spreads out of the clasp over it, the drawn-back top, the braids, the short strands.
A point on the skull = (azimuth, elevation, lift): 0 = the front, 90 = +X, 180 = the back."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from .hair_bob import tress
from .hair_braid import braid
from .hair_long import Sheet, catmull, lock, put, spline
from .hair_short import guide
from .hair_slicked import bends

LINE = w.Hairline({0: 0.385, 14: 0.390, 30: 0.360, 45: 0.300, 60: 0.215, 74: 0.150, 90: 0.135, 102: 0.08, 114: -0.03,
                   126: -0.17, 150: -0.31, 180: -0.34})
# the loose sheet's right half: q, three places on the skull, then x y z
GUIDES = (
    (0.00, (180, 24, 0.010), (180, 7, 0.038), (180, -7, 0.045), (0.0, -0.580, -0.25), (0.0, -0.600, -0.50),
     (0.0, -0.665, -0.80), (0.0, -0.685, -1.10), (0.0, -0.630, -1.40), (0.0, -0.560, -1.70)),
    (0.35, (155, 34, 0.010), (158, 10, 0.040), (160, -5, 0.045), (0.200, -0.565, -0.25), (0.190, -0.595, -0.50),
     (0.210, -0.660, -0.80), (0.225, -0.680, -1.10), (0.205, -0.625, -1.40), (0.170, -0.550, -1.70)),
    (0.70, (124, 43, 0.010), (136, 15, 0.040), (142, 0, 0.045), (0.385, -0.490, -0.25), (0.370, -0.545, -0.50),
     (0.415, -0.625, -0.80), (0.455, -0.645, -1.10), (0.430, -0.595, -1.40), (0.360, -0.520, -1.70)),
    (1.00, (88, 42, 0.010), (107, 19, 0.034), (117, 1, 0.040), (0.490, -0.310, -0.25), (0.475, -0.365, -0.50),
     (0.560, -0.445, -0.80), (0.640, -0.500, -1.10), (0.610, -0.510, -1.40), (0.520, -0.480, -1.70)))
CLASP = (180, 7)
BRAID = [(25, 47, -0.012), (38, 45, 0.040), (62, 44, 0.054), (92, 42, 0.054), (122, 36, 0.050), (148, 25, 0.056),
         (166, 13, 0.066), (178, 7, 0.046)]


class Fall(Sheet):
    """hair_long's sheet, but alike on both sides and starting on the skull under the braids, not at a parting."""

    def __init__(self, amp, wave, phase, nq=49, nv=81):
        row = [[w.on_head(*p) if abs(p[0]) > 1 else V(*p) for p in g[1:]] for g in GUIDES]
        R = np.array(row)
        K = np.concatenate([R[:0:-1] * V(-1, 1, 1), R])
        qs = np.array([-g[0] for g in GUIDES[:0:-1]] + [g[0] for g in GUIDES])
        self.q = np.linspace(-1, 1, nq)
        P = catmull(K, np.interp(self.q, qs, np.arange(len(qs))))
        P = catmull(P.transpose(1, 0, 2), np.linspace(0, K.shape[1] - 1, nv)).transpose(1, 0, 2)
        for _ in range(3):
            for i in range(nq):
                for j in range(2, nv):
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
        a = 2 * math.pi * z / wave + phase + 1.2 * self.q[:, None]
        k = (smooth((0.0 - z) / 0.6) * amp)[..., None]
        self.P = P + S * np.sin(a)[..., None] * k + N * np.cos(a)[..., None] * k * 0.35
        self.N = self.normals(self.P)


def lining(k, S, qs, v0, hem, nr):
    """The dark mass under the loose locks: hair_long's, but its inner face lies deep enough (as far as the neck and the
    shoulders let it) that no lock's edge comes through and shows its open back beside the neck."""
    r = np.linspace(0, 1, nr)
    v = v0 + (hem[:, None] - v0) * r[None]
    P = S(qs[:, None], v, 0.0)
    N = S(qs[:, None], v, 1.0) - P
    room = np.array([[w.GRID.at(w.GRID.solid, p)[0] for p in row] for row in P])
    deep = np.clip(room - 0.012, 0.034, 0.075)[..., None]
    deep[:, -1] = 0.024  # and it comes up to the outer face at the hem
    m = nr

    def faces(n):
        return [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    uv = np.stack([np.repeat((qs * 1.2)[:, None], m, 1), 0.8 - 0.7 * v], -1)
    near, far = P - N * 0.024, P - N * deep
    put(k, "hairdark", near.reshape(-1, 3), uv.reshape(-1, 2), faces(len(qs)), N.reshape(-1, 3))

    def shut(a, b):  # the inner face turns out to the locks at both side edges: no slit between the two
        return np.concatenate([a[:1], b, a[-1:]]).reshape(-1, b.shape[-1])
    edge = P + N * 0.004
    put(k, "hairdark", shut(edge, far), shut(uv, uv), faces(len(qs) + 2), -shut(N, N))


def clasp(k):
    """Two leaves and a bead across the gathered hair."""
    c = w.on_head(*CLASP, 0.118)
    out = unit(V(0, -1, 0.22))
    x = V(1, 0, 0)
    y = np.cross(out, x)
    y = y * np.sign(y[2])
    for s in (1, -1):
        d = unit(x * s + y * 0.22)
        e = np.cross(out, d)
        L, B = 0.205, 0.043
        prof = ((0.0, 0.35), (0.38, 1.0), (0.74, 0.55))
        v = []
        for t, b in prof:
            m = c + d * L * t - out * 0.060 * t ** 2
            v += [m + e * B * b - out * 0.03, m + e * B * b, m + out * 0.022, m - e * B * b, m - e * B * b - out * 0.03]
        v += [c + d * L * 1.12 - out * 0.075 + y * 0.018]
        f = [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(2) for j in range(4)]
        f += [(10 + j, 11 + j, 15) for j in range(4)]
        v = np.array(v)
        q = f[1]
        if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]) @ out < 0:
            f = [i[::-1] for i in f]
        k.add("gold", v, w.vertex_normals(v, f), np.full((16, 2), 0.5), f)
    th = np.linspace(0, 2 * math.pi, 8, endpoint=False)
    ring = np.cos(th)[:, None] * x + np.sin(th)[:, None] * y
    v = np.vstack([c + ring * 0.046 - out * 0.02, c + ring * 0.040 + out * 0.026, c + ring * 0.018 + out * 0.042])
    f = [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for i in range(2) for j in range(8)]
    k.closed("gold", v, np.full((24, 2), 0.5), f + [tuple(range(16, 24))])


def build(seed=7):
    k = w.Kit(seed)
    k.cap(LINE, top=0.040, band=0.20, nt=26, ns=6, role="hairdark")
    S = Fall(0.066, 0.95, 0.9)
    qs = np.linspace(-0.97, 0.97, 11)
    hem = -0.94 + 0.46 * qs ** 4
    lining(k, S, qs, 0.02, np.array([S.low(q, z) for q, z in zip(qs, hem)]) + 0.012 * (-1.0) ** np.arange(11), 6)
    # (cols 6 with n 15: hair_long.put reads a strip's side from its middle face, which must not be an edge one)
    # the loose waves: wide ones under, wide ones over their seams, no two ends level
    for q, hf, z1, b, dr, en, rg in (
            (-0.80, 0.200, -1.08, 0.000, 0.00, 0.05, -0.2), (-0.30, 0.200, -1.36, 0.000, 0.02, 0.05, 0.1),
            (0.22, 0.200, -1.40, 0.000, 0.00, -0.05, 0.2), (0.78, 0.200, -1.14, 0.000, 0.00, -0.06, 0.1),
            (-0.56, 0.190, -1.26, 0.024, -0.02, -0.07, -0.2), (0.52, 0.190, -1.22, 0.024, 0.02, 0.08, 0.2)):
        lock(k, S, q, hf, 0.051, z1, 0.060, b, "hair", drift=dr, end=en, ridge=rg, cols=6, n=15, under=0.12, belly=0.62)
    for q, z1, en in ((-0.86, -1.18, 0.10), (0.40, -1.44, -0.05), (0.88, -1.24, -0.10), (-0.45, -1.46, 0.05)):  # thin ends
        lock(k, S, q, 0.035, 0.45, z1, 0.022, 0.045, "hair", end=en, kick=0.02, cols=3, n=7, root=0.25, belly=0.4, under=0.3 if abs(q) > 0.8 else 0.6)
    # out of the clasp: the drawn-back hair spreads over the loose
    c = w.on_head(*CLASP, 0.050)
    for x0, x1, x2, z1, wd, role in ((-0.035, -0.17, -0.21, -1.06, 0.20, "hair"), (0.035, 0.16, 0.24, -0.98, 0.20, "hair"),
                                     (0.0, 0.03, -0.05, -1.20, 0.23, "hairlight")):
        up = 0.02 if x0 == 0 else 0.0
        P = [c + V(x0, up, 0.02), c + V(x0 * 1.4, -0.030 - up, -0.10), V(x1 * 0.55, -0.650 - up, -0.20), V(x1, -0.685 - up, -0.38),
             V(x1 * 0.9 + 0.03, -0.705 - up, -0.62), V(x2, -0.755 - up, -0.86), V(x2 * 0.85, -0.735 - up, z1)]
        tress(k, bends(spline(P, 40), 14), wd, 0.052, role, root=0.42, belly=0.55, tip=0.06, ridge=0.3, sharp=2.0)
    # the top: from the parting over the crown into the clasp
    for s in (1, -1):
        def top(pts, wd, th=0.05, n=9, role="hair", **kw):
            tress(k, guide([(s * a, e, h) for a, e, h in pts], n), wd, th, role, under=False,
                  **{"root": 0.55, "tip": 0.30, "belly": 0.45, "sharp": 1.6, **kw})
        top([(2.5, 47, -0.004), (30, 53, 0.050), (85, 50, 0.056), (140, 31, 0.054), (174, 9, 0.028)], 0.25, ridge=0.3 * s, n=10)
        top([(4, 58, 0.000), (45, 65, 0.064), (110, 61, 0.074), (152, 36, 0.066), (176, 10, 0.034)], 0.29, 0.055, 10, ridge=0.3 * s)
        top([(9, 74, 0.000), (80, 80, 0.066), (148, 66, 0.080), (168, 38, 0.074), (178, 10, 0.040)], 0.29, 0.055, 9, ridge=0.3 * s)
        # the hairline, swept to the braid's root and on under it, over the ear
        top([(-0.5, 42, 0.004), (14, 43, 0.042), (30, 40, 0.050), (48, 37, 0.030)], 0.14, 0.036, 6, prof=4)
        top([(27, 42, 0.000), (48, 35, 0.046), (72, 29, 0.050), (98, 25, 0.038), (116, 12, 0.026), (126, -4, 0.02)], 0.21, 0.042, 9, ridge=0.3 * s,
            tip=0.25)
        top([(38, 36, 0.000), (56, 26, 0.030), (74, 19, 0.034), (94, 17, 0.036), (110, 6, 0.030), (118, -10, 0.02)], 0.13, 0.030, 9, prof=4, tip=0.2)
    top_mid = guide([(180, 84, 0.040), (180, 62, 0.094), (180, 36, 0.086), (180, 10, 0.044)], 8)
    tress(k, top_mid, 0.19, 0.045, "hairlight", under=False, root=0.25, belly=0.4, tip=0.35)
    # the braids along the edge of the top
    n = 25
    for s in (1, -1):
        C = guide([(s * a, e, h) for a, e, h in BRAID], n)
        t = np.linspace(0, 1, n)
        braid(k, C, w.HEAD.normal(C, 0.06), 0.155 * (0.55 + 0.45 * smooth(t / 0.15)) * (1 - 0.25 * smooth((t - 0.8) / 0.2)), 4.6 * s,
              ("hair", "hairlight", "hair"), prof=4, thick=0.42)
    clasp(k)
    # one slim waved lock a side from behind the ear to the collarbone, not alike
    for s, z, wd in ((1, -1.04, 0.145), (-1, -0.92, 0.125)):
        P = spline([V(s * a, b, c) for a, b, c in ((0.500, -0.19, 0.04), (0.525, -0.13, -0.16), (0.480, -0.04, -0.34),
                    (0.415, 0.08, -0.52), (0.405, 0.23, -0.70), (0.330, 0.375, -0.86), (0.375, 0.42, z))], 40)
        tress(k, bends(P, 15), wd, 0.034, root=0.4, belly=0.5, tip=0.05, prof=4, arch=0.3)
    # a middle lock a side between that one and the loose hair: no light comes through beside the neck; it ends inside the collars
    for s, z, wd in ((1, -0.72, 0.21), (-1, -0.77, 0.20)):
        P = spline([V(s * a, b, c) for a, b, c in ((0.470, -0.25, 0.06), (0.490, -0.25, -0.16), (0.462, -0.23, -0.36),
                    (0.452, -0.19, -0.52), (0.462, -0.16, -0.64), (0.440, -0.10, z))], 40)
        tress(k, bends(P, 9), wd, 0.060, root=0.5, belly=0.45, tip=0.05, prof=4, arch=0.3)
    # soft strands out of the parting and off the temples, no two alike
    for pts, wd, th in (
            (((38, 38, 0.02), (54, 29, 0.048), (66, 16, 0.036), (72, 1, 0.026), (72, -14, 0.026), (65, -28, 0.044)), 0.120, 0.034),
            (((-36, 38, 0.02), (-52, 29, 0.048), (-66, 14, 0.036), (-73, -3, 0.026), (-71, -18, 0.040)), 0.135, 0.034),
            (((1, 48, 0.010), (6, 41, 0.066), (17, 31, 0.064), (33, 23, 0.044), (47, 16, 0.034)), 0.125, 0.034),
            (((-3, 48, 0.010), (-9, 40, 0.066), (-23, 30, 0.056), (-40, 24, 0.034)), 0.110, 0.034),
            (((16, 44, 0.03), (27, 37, 0.060), (39, 30, 0.050), (49, 20, 0.024)), 0.060, 0.020)):
        tress(k, guide(pts, 8), wd, th, under=wd > 0.1, prof=4 if wd > 0.1 else 3, root=0.4, belly=0.4, tip=0.03)
    return k
