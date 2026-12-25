"""hair_k_waves ("Miękkie fale"), a woman's: long soft broad waves from a side parting on the character's right. The
bigger half sweeps over the forehead with volume, covers the left ear and comes forward over the left shoulder to the
collarbone; the small half is tucked behind the right ear; the rest falls down the back in wide waves.

hair_long's sheet carries the locks: q runs from the edge behind the right ear (-1) round the back (0) and the left ear
to the edge beside the face (2), v down it (0 = the parting). At q 1.12..1.24 the sheet parts at the shoulder: what is
before goes to the back, what is after comes to the front, inside a high collar's wings (the mage's) and lies on the chest.
The sheet itself hardly waves: every lock (`wavy`) has its own phase and wave length, a quarter to a half wave from its
neighbours, so they cross and slide over each other instead of folding at one height. `inside` closes the hair from
within, down to the ends: what is seen between the neck and the back is dark hair, not the back of the locks."""
import math

import numpy as np

import wlosy as w
from fryzury.hair_long import NV, Sheet, catmull, put, spline, strand
from wlosy import V, smooth, unit

LINE = w.Hairline({0: 0.418, -22: 0.425, -42: 0.378, -58: 0.285, -74: 0.150, -90: 0.10, -108: 0.00, -125: -0.20,
                   -150: -0.31, 180: -0.34, 14: 0.412, 34: 0.365, 52: 0.265, 68: 0.170, 90: 0.135, 104: 0.090, 114: -0.02,
                   126: -0.17, 150: -0.31}, mirror=False)
WAVE = 0.95  # studs of height per wave

# a guide: q, its place on the parting, 4 x (azimuth, elevation, lift) over the skull, then x y z below it
GUIDES = (
    (-1.0, 0.00, (36, 42, 0.036), (62, 29, 0.034), (92, 19.5, 0.036), (115, 2, 0.046),
     (0.500, -0.290, -0.25), (0.500, -0.380, -0.50), (0.570, -0.510, -0.80), (0.630, -0.590, -1.10), (0.600, -0.600, -1.40), (0.460, -0.560, -1.75)),
    (-0.6, 0.42, (70, 62, 0.070), (97, 45, 0.070), (122, 26, 0.056), (138, 2, 0.070),
     (0.430, -0.520, -0.25), (0.420, -0.580, -0.50), (0.450, -0.670, -0.80), (0.480, -0.720, -1.10), (0.450, -0.680, -1.40), (0.350, -0.600, -1.75)),
    (-0.2, 0.92, (148, 64, 0.072), (160, 45, 0.060), (165, 24, 0.036), (166, 1, 0.048),
     (0.150, -0.610, -0.25), (0.145, -0.635, -0.50), (0.155, -0.710, -0.80), (0.160, -0.725, -1.10), (0.150, -0.690, -1.40), (0.130, -0.620, -1.75)),
    (0.2, 1.00, (-160, 66, 0.072), (-164, 45, 0.060), (-166, 24, 0.036), (-167, 1, 0.048),
     (-0.150, -0.610, -0.25), (-0.145, -0.635, -0.50), (-0.155, -0.710, -0.80), (-0.160, -0.725, -1.10), (-0.150, -0.690, -1.40), (-0.130, -0.620, -1.75)),
    (0.6, 0.88, (-104, 68, 0.074), (-125, 47, 0.074), (-137, 25, 0.066), (-145, 2, 0.076),
     (-0.400, -0.530, -0.25), (-0.390, -0.590, -0.50), (-0.420, -0.670, -0.80), (-0.450, -0.720, -1.10), (-0.430, -0.680, -1.40), (-0.340, -0.600, -1.75)),
    (1.12, 0.62, (-68, 67, 0.080), (-97, 47, 0.070), (-111, 24, 0.056), (-0.545, -0.300, 0.02),
     (-0.560, -0.330, -0.25), (-0.540, -0.420, -0.50), (-0.590, -0.540, -0.80), (-0.640, -0.600, -1.10), (-0.600, -0.600, -1.40), (-0.460, -0.560, -1.75)),
    (1.24, 0.50, (-56, 66, 0.084), (-87, 47, 0.072), (-102, 24, 0.054), (-0.595, -0.170, 0.02),
     (-0.590, -0.110, -0.25), (-0.560, 0.040, -0.48), (-0.545, 0.230, -0.68), (-0.540, 0.380, -0.88), (-0.520, 0.470, -1.06), (-0.470, 0.500, -1.28)),
    (1.62, 0.22, (-30, 59, 0.090), (-60, 44, 0.082), (-78, 22, 0.058), (-0.605, 0.110, 0.02),
     (-0.580, 0.155, -0.25), (-0.500, 0.255, -0.47), (-0.430, 0.390, -0.70), (-0.400, 0.480, -0.92), (-0.385, 0.530, -1.10), (-0.350, 0.545, -1.32)),
    (2.00, 0.00, (-2, 47, 0.044), (-34, 39, 0.050), (-58, 21, 0.050), (-0.560, 0.285, 0.02),
     (-0.520, 0.310, -0.22), (-0.415, 0.355, -0.45), (-0.315, 0.440, -0.70), (-0.255, 0.510, -0.92), (-0.230, 0.545, -1.10), (-0.210, 0.555, -1.32)))


def part(t):
    """The parting: t 0 = the front hairline, 1 = the crown."""
    return w.HEAD.shoot(np.array([[0.185 - 0.130 * t, 0.380 - 0.62 * t, 0.0]]), np.array([[0, 0, 1.0]]))[0]


class Waves(Sheet):
    """hair_long's sheet over GUIDES, with waves off the surface (`out`) and aside (`side`)."""

    def __init__(self, guides, out, side, phase=0.0, lean=0.5, nq=65, free=0.10):
        qs = np.array([g[0] for g in guides], float)
        K = []
        for _, t, *keys in guides:
            root = part(t)[None]
            row = [(root + w.HEAD.normal(root, 0.05) * 0.030)[0]]
            K.append(row + [w.on_head(a, b, c) if abs(a) > 1 else V(a, b, c) for a, b, c in keys])
        K = np.array(K)
        self.q = np.linspace(qs[0], qs[-1], nq)
        P = catmull(K, np.interp(self.q, qs, np.arange(len(qs))))
        P = catmull(P.transpose(1, 0, 2), np.linspace(0, K.shape[1] - 1, NV)).transpose(1, 0, 2)
        for _ in range(3):
            self.push(P, 0.040)
            P[:, 1:-1] = 0.25 * P[:, :-2] + 0.5 * P[:, 1:-1] + 0.25 * P[:, 2:]
            P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        N = self.normals(P)
        S = unit(np.gradient(P, axis=0))
        z = P[..., 2]
        a = 2 * math.pi * z / WAVE + phase + lean * self.q[:, None]
        k = smooth((free - z) / 0.50)
        k = k * (1 - 0.05 * smooth((self.q - 1.2) / 0.3))[:, None]
        self.P = P + N * (np.cos(a) * k * out)[..., None] + S * (np.sin(a) * k * side)[..., None]
        self.push(self.P, 0.030)
        self.N = self.normals(self.P)

    @staticmethod
    def push(P, lim):
        for i in range(P.shape[0]):
            for j in range(3, NV):
                for _ in range(3):
                    s, g = w.GRID.at(w.GRID.solid, P[i, j])
                    if s >= lim:
                        break
                    P[i, j] += unit(g) * (lim - s)


def inside(k, S, qs, v0, hem, nr, deep=0.060):
    """The hair's inner side: an outer face under the locks and, `deep` in, an inner one; the outer comes close to it at the
    edges and at the ragged hem. The inner one lies deeper than any lock's edge and shares the outer's grid, so nothing
    culled ever stands just before it: a face seen through another's culled back gets no light and renders black."""
    n, m = len(qs), nr
    r = np.linspace(0, 1, m)
    v = v0 + (hem[:, None] - v0) * r[None]
    side = np.minimum(np.arange(n), np.arange(n)[::-1])[:, None]
    lift = deep - 0.014 - (deep - 0.038) * np.minimum(side, 1) * np.minimum((1 - r) * 4, 1)[None]
    N = (S(qs[:, None], v, 1.0) - S(qs[:, None], v, 0.0)).reshape(-1, 3)
    uv = np.stack([np.repeat((qs * 1.2)[:, None], m, 1), 0.70 - 0.5 * v], -1).reshape(-1, 2)
    for h, first, sign in ((lift, 0, 1), (deep, m // 3, -1)):  # the inner one from the ears down: above is the head
        f = [t for i in range(n - 1) for j in range(first, m - 1) for a in (i * m + j,)
             for t in ((a, a + m, a + m + 1), (a, a + m + 1, a + 1))]  # split alike in both: warped quads would cross
        put(k, "hairdark", S(qs[:, None], v, -h).reshape(-1, 3), uv, f, N * sign)


def turned(k, role, v, uv, faces, out):
    """hair_long's put, turned by the faces' majority: the middle one may lie in a fold."""
    f = np.array([q[:3] for q in faces])
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if np.sum(np.sign(np.sum(g * out[f[:, 0]], -1))) < 0:
        faces = [q[::-1] for q in faces]
    k.add(role, v, w.vertex_normals(v, faces), uv, faces)


def wavy(k, S, q, half, v0, z1, height, base=0.0, role="hair", n=22, cols=5, phase=0.0, wave=WAVE, aside=0.085,
         out=0.032, drift=0.0, end=0.0, root=0.7, belly=0.62, tip=0.05, ridge=0.0, kick=0.0, rise=0.0, under=0.5, sink=0.35,
         inner="hairdark"):
    """hair_long's lock with a wave of its own: `aside` (in q) and `out` (studs) of it, `phase`, `wave` studs long; `rise`
    lifts it off the others below the ears. A closed body from `under` down, its inner side in the role `inner`. Its
    rows stand where the waved line bends."""
    v1 = S.low(q, z1)

    def line(v):
        t = (v - v0) / (v1 - v0)
        z = S(np.full(len(v), q), v, 0.0)[:, 2]
        g = smooth((0.26 - z) / 0.60)
        a = 2 * math.pi * z / wave + phase
        f = np.clip((t - belly) / (1 - belly), 0, 1)
        qc = q + drift * (t - 0.4) + end * f ** 1.5 + aside * g * np.sin(a)
        return t, f, qc, base + rise * smooth((0.04 - z) / 0.35) + out * smooth((0.02 - z) / 0.5) * (1 + np.cos(a)) + kick * f ** 2

    v = np.linspace(v0, v1, 160)
    _, _, qc, H = line(v)
    T = np.diff(S(qc, v, H), axis=0)
    d = np.linalg.norm(T, axis=-1)
    turn = np.concatenate([[0], np.linalg.norm(np.diff(T / d[:, None], axis=0), axis=-1)])
    c = d / d.sum() + 2.2 * np.convolve(turn, np.ones(13) / 13, "same") / max(turn.sum(), 1e-6)
    L = np.concatenate([[0], np.cumsum(c)])
    x = np.interp(np.linspace(0, L[-1], n - 1), L, v)
    v = np.concatenate([x[:1], [x[0] + 0.3 * (x[1] - x[0])], x[1:]])
    t, f, qc, H = line(v)
    wd = np.where(t < belly, root + (1 - root) * smooth(t / belly), tip + (1 - tip) * (1 - f ** 1.9)) * half
    c = np.linspace(-1, 1, cols)
    e = np.clip(1 - np.abs(c) ** 2.4, 0, 1) ** 0.7 * (1 + ridge * c)
    e[0] = e[-1] = -sink
    grow = smooth(0.25 + t / 0.10) if v0 < 0.05 else smooth(t / 0.22)
    H = (H * grow)[:, None] + (height * grow * np.sqrt(wd / half))[:, None] * e[None] - 0.030 * (1 - grow)[:, None]
    H[:, [0, -1]] -= 0.6 * (base * grow)[:, None]  # upper locks sink their edges into the ones below
    Q = S(qc[:, None] + wd[:, None] * c[None], v[:, None], H)
    apex = Q[-1].mean(0) + unit(Q[-1].mean(0) - Q[-2].mean(0)) * 0.05
    vs = np.vstack([Q.reshape(-1, 3), apex])
    u0, m = k.rand(0, 1), cols
    span = np.linalg.norm(Q[n // 2, -1] - Q[n // 2, 0]) / 1.10
    uv = np.stack([np.broadcast_to(u0 + (c + 1) / 2 * span, (n, m)),
                   np.repeat((0.94 - 0.90 * v / max(v1, 0.7))[:, None], m, 1)], -1)
    uv = np.vstack([uv.reshape(-1, 2), [u0 + span / 2, 0.03]])
    fs = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    fs += [((n - 1) * m + j, n * m, (n - 1) * m + j + 1) for j in range(m - 1)]
    o = S(qc, v, 1.0) - S(qc, v, 0.0)
    oo = np.repeat(o, m, 0)
    turned(k, role, vs, uv, fs, np.vstack([oo, oo[-1:]]))
    a = int(np.argmax(t > under))
    mid = S(qc[a:], v[a:], np.minimum(H[a:, 0], H[a:, -1]) - 0.012 * wd[a:] / half)  # follows the sheet: a flat one would cut the top
    ub, r = np.vstack([Q[a:, 0], mid, Q[a:, -1], apex]), n - a
    fb = [(i, i + 1, r + i + 1, r + i) for j in (0, r) for i in range(j, j + r - 1)]
    fb += [(r - 1, 3 * r, 2 * r - 1), (2 * r - 1, 3 * r, 3 * r - 1)]
    uu = uv[:-1].reshape(n, m, 2)
    turned(k, inner, ub, np.vstack([uu[a:, 0], uu[a:, [0, -1]].mean(1), uu[a:, -1], uv[-1:]]), fb, -np.vstack([o[a:], o[a:], o[a:], o[-1:]]))


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.034, band=0.16, nt=24, ns=5, role="hairdark")
    S = Waves(GUIDES, 0.044, 0.036, phase=0.9, lean=1.3)
    for qs, zs in ((np.linspace(-0.98, 1.10, 14), ((-0.98, -0.7, 0.0, 0.7, 1.10), (-1.05, -1.25, -1.40, -1.28, -1.00))),
                   (np.linspace(1.15, 1.99, 7), ((1.15, 1.35, 1.6, 1.99), (-0.34, -0.62, -0.84, -0.66)))):
        hem = np.interp(qs, *zs) + (0.03 if qs[0] < 0 else 0.012) * (-1.0) ** np.arange(len(qs))
        inside(k, S, qs, 0.12, np.array([S.low(q, z) for q, z in zip(qs, hem)]), 9)
    # the big waves: wide ones under, then others over their seams, no two alike in width, length, phase and wave length
    for q, hf, z1, h, b, ph, wl, dr, en, rg, n, role in (
            (-0.72, 0.290, -1.50, 0.062, 0.000, 0.4, 0.88, 0.00, 0.10, -0.2, 26, "hair"),
            (-0.08, 0.380, -1.64, 0.064, 0.000, 2.2, 1.00, 0.00, -0.06, 0.1, 27, "hair"),
            (0.64, 0.350, -1.56, 0.064, 0.000, 0.0, 0.92, 0.00, 0.07, 0.2, 27, "hair"),
            (1.00, 0.210, -1.30, 0.056, 0.000, 2.6, 0.88, 0.00, -0.06, 0.2, 23, "hair"),
            (1.30, 0.150, -0.74, 0.050, 0.000, 1.0, 0.95, 0.00, 0.00, 0.0, 16, "hair"),
            (1.75, 0.200, -1.14, 0.054, 0.000, 2.4, 1.00, 0.00, -0.08, 0.0, 23, "hair"),
            (-0.42, 0.270, -1.62, 0.062, 0.026, 3.6, 0.92, -0.02, 0.07, -0.2, 27, "hair"),
            (0.29, 0.290, -1.74, 0.064, 0.026, 4.0, 0.95, 0.02, 0.07, 0.2, 28, "hair"),
            (1.54, 0.260, -1.28, 0.060, 0.018, 4.2, 1.00, 0.02, 0.10, 0.2, 24, "hair")):
        wavy(k, S, q, hf, 0.0, z1, h, b, role, n=n, phase=ph, wave=wl, drift=dr, end=en, ridge=rg,
             aside=0.030 if q in (1.00, 1.30) else 0.085)  # these two stand at the split over the shoulder
    wavy(k, S, -0.925, 0.140, 0.0, -1.30, 0.050, 0.008, n=22, cols=4, phase=1.4, aside=0.035, end=0.03, ridge=-0.2, under=0.06, inner="hair")
    wavy(k, S, 1.890, 0.125, 0.0, -1.02, 0.048, 0.048, "hairlight", n=22, cols=4, phase=2.9, aside=0.060, ridge=0.2, under=0.06,
         sink=0.9, inner="hair")
    # shorter, narrower ones over the seams
    for q, hf, z1, ph, wl, en, kc, role in (
            (-0.60, 0.125, -1.24, 5.0, 0.95, -0.07, 0.02, "hairlight"),
            (0.08, 0.140, -1.46, 0.7, 1.00, -0.07, 0.02, "hairlight"),
            (0.80, 0.130, -1.18, 4.6, 1.00, 0.06, 0.02, "hair")):
        wavy(k, S, q, hf, 0.0, z1, 0.042, 0.037, role, n=25, cols=4, phase=ph, wave=wl, aside=0.070, out=0.014, rise=0.074, end=en, kick=kc, root=0.45, under=0.4)
    # short hair at the nape, round the neck inside a collar: closes the gap before the long back
    for az, r1, z, wd in ((124, 0.42, -0.52, 0.22), (142, 0.42, -0.54, 0.26), (-118, 0.42, -0.54, 0.26)):
        keys = [w.on_head(az, 6, 0.012), w.on_head(az, -8, 0.018)]
        for r, h in ((0.490, -0.28), (0.455, -0.40), (r1, z)):
            keys.append(V(r * math.sin(math.radians(az)), r * math.cos(math.radians(az)), h))
        strand(k, spline(keys, 7), wd, 0.045, "hair" if az == 124 else "hairdark", top=4, root=0.8, belly=0.4, tip=0.10, under=False)
    # loose hairs that break the hairline: before the right ear a long curved one, the right temple, the forehead
    for keys, wd in (
            (((48, 35, 0.024), (65, 25, 0.036), (77, 11, 0.040), (80, -8, 0.036), (74, -26, 0.040), (77, -42, 0.030)), 0.120),
            (((36, 39, 0.026), (51, 30, 0.034), (62, 19, 0.030), (65, 5, 0.018)), 0.100),
            (((20, 48, 0.040), (29, 39, 0.050), (39, 29, 0.034), (45, 18, 0.018)), 0.080),
            (((-20, 50, 0.040), (-33, 39, 0.050), (-45, 27, 0.044), (-52, 11, 0.022)), 0.100)):
        strand(k, spline([w.on_head(*p) for p in keys], 9), wd, 0.028, top=3, root=0.25, belly=0.45, tip=0.05)
    # thin strands at the ends
    for q, v0, z1, ph, en in ((0.02, 0.55, -1.66, 1.0, -0.07), (-0.66, 0.50, -1.60, 5.0, 0.07), (1.70, 0.45, -1.20, 1.0, 0.05)):
        wavy(k, S, q, 0.032, v0, z1, 0.022, 0.034, n=10, cols=3, phase=ph, end=en, root=0.25, belly=0.4, tip=0.30, under=0.2, inner="hair")
    return k
