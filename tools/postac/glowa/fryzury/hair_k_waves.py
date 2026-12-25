"""hair_k_waves ("Miękkie fale"), a woman's: long soft broad waves from a side parting on the character's right. The
bigger half sweeps over the forehead with volume, covers the left ear and comes forward over the left shoulder to the
collarbone; the small half is tucked behind the right ear; the rest falls down the back in wide waves.

hair_long's sheet carries the locks: q runs from the edge behind the right ear (-1) round the back (0) and the left ear
to the edge beside the face (2), v down it (0 = the parting). At q 1.12..1.24 the sheet parts at the shoulder: what is
before goes to the back, what is after comes to the front, inside a high collar's wings (the mage's) and over the chest.
Unlike hair_long the waves go in and out as well as aside, nearly level across, so the light reads them as broad bands
and the outline swells and narrows."""
import math

import numpy as np

import wlosy as w
from fryzury.hair_long import NV, Sheet, catmull, lining, lock, spline, strand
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
     (-0.590, -0.130, -0.25), (-0.560, 0.000, -0.48), (-0.550, 0.210, -0.68), (-0.570, 0.450, -0.88), (-0.560, 0.570, -1.04), (-0.500, 0.620, -1.24)),
    (1.62, 0.22, (-30, 59, 0.090), (-60, 44, 0.082), (-78, 22, 0.058), (-0.605, 0.110, 0.02),
     (-0.580, 0.155, -0.25), (-0.500, 0.265, -0.47), (-0.430, 0.460, -0.70), (-0.410, 0.630, -0.92), (-0.400, 0.690, -1.08), (-0.360, 0.710, -1.28)),
    (2.00, 0.00, (-2, 47, 0.044), (-34, 39, 0.050), (-58, 21, 0.050), (-0.560, 0.285, 0.02),
     (-0.520, 0.310, -0.22), (-0.415, 0.375, -0.45), (-0.305, 0.530, -0.70), (-0.235, 0.660, -0.92), (-0.205, 0.710, -1.08), (-0.170, 0.720, -1.28)))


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


class Plain:
    """A kit whose dark undersides are plain hair: for the locks at the face, whose undersides are seen."""

    def __init__(self, kit):
        self.kit, self.rand = kit, kit.rand

    def add(self, role, *a):
        self.kit.add("hair" if role == "hairdark" else role, *a)


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.034, band=0.16, nt=24, ns=6, role="hairdark")
    S = Waves(GUIDES, 0.062, 0.085, phase=0.9, lean=0.35)
    qs = np.concatenate([np.linspace(-0.96, 1.08, 13), np.linspace(1.16, 1.97, 6)])
    hem = np.interp(qs, (-0.96, -0.5, 0.3, 1.08, 1.16, 1.5, 1.92), (-0.80, -1.20, -1.20, -0.80, -0.50, -0.70, -0.55))
    lining(k, S, qs, 0.10, np.array([S.low(q, z) for q, z in zip(qs, hem)]), 7)
    # the big waves: wide ones under, wide ones over their seams
    for q, hf, z1, b, dr, en, rg, n, be, role in (
            (-0.68, 0.300, -1.55, 0.000, 0.00, 0.08, -0.2, 28, 0.66, "hair"),
            (0.00, 0.330, -1.80, 0.000, 0.00, 0.05, 0.1, 29, 0.66, "hair"),
            (0.72, 0.320, -1.62, 0.000, 0.00, -0.08, 0.2, 28, 0.66, "hair"),
            (1.17, 0.170, -0.58, 0.000, 0.00, 0.03, 0.0, 14, 0.60, "hair"),
            (1.40, 0.210, -1.12, 0.004, 0.00, 0.08, 0.0, 22, 0.74, "hair"),
            (1.78, 0.185, -1.20, 0.004, 0.00, -0.06, 0.0, 22, 0.74, "hair"),
            (-0.36, 0.270, -1.72, 0.028, -0.02, -0.07, -0.2, 28, 0.66, "hair"),
            (0.35, 0.270, -1.74, 0.028, 0.02, 0.08, 0.2, 28, 0.66, "hair"),
            (0.93, 0.170, -1.46, 0.026, 0.00, -0.05, 0.2, 27, 0.66, "hair"),
            (1.61, 0.230, -1.30, 0.040, 0.02, 0.05, 0.2, 23, 0.76, "hair")):
        lock(k, S, q, hf, 0.0, z1, 0.062, b, role, drift=dr, end=en, ridge=rg, cols=5, n=n, tip=0.10, belly=be,
             under=0.06 if q == 1.78 else 0.45)  # its underside is seen at the temple
    edge = Plain(k)
    lock(edge, S, -0.915, 0.120, 0.0, -1.36, 0.052, 0.006, "hair", end=0.03, ridge=-0.2, n=22, cols=4, under=0.06)
    lock(edge, S, 1.890, 0.125, 0.0, -1.04, 0.050, 0.042, "hairlight", ridge=0.2, n=22, cols=4, under=0.06, sink=1.0, belly=0.72)
    # shorter waves over the seams
    for q, hf, z1, dr, en, sw, kc, role in (
            (-0.56, 0.120, -1.34, 0.02, -0.07, 0.02, 0.02, "hairlight"),
            (0.14, 0.130, -1.50, 0.03, -0.06, 0.02, 0.02, "hairlight"),
            (0.66, 0.110, -1.30, 0.00, 0.08, 0.02, 0.02, "hair"),
            (1.76, 0.080, -1.12, 0.00, -0.10, 0.02, 0.03, "hair")):
        lock(k, S, q, hf, 0.0, z1, 0.040, 0.050, role, drift=dr, end=en, sway=sw, kick=kc, cols=4, n=19, root=0.45, under=0.6)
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
    for q, v0, z1, en in ((0.06, 0.55, -1.90, -0.07), (-0.62, 0.50, -1.62, 0.07), (0.86, 0.50, -1.60, 0.06),
                          (1.66, 0.45, -1.26, 0.06)):
        lock(k, S, q, 0.032, v0, z1, 0.020, 0.040, "hair", end=en, kick=0.02, cols=3, n=9, root=0.25, belly=0.4, under=0.6)
    return k
