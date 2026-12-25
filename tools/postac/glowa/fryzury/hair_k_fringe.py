"""hair_k_fringe ("Prosta z grzywką"), a woman's: long, sleek, straight hair to the shoulder blades, cut in one soft arc,
with an even, slightly thinned fringe just over the brows and a shorter lock along each cheek. The ears are covered.

One smooth sheet carries the long hair: q runs from the edge before the right ear (-1) round the back (0) to the edge
before the left one (1), v down it (0 = the short parting from the fringe's root to the crown). It hugs the neck and opens
towards the ends. The locks are hair_k_waves' `wavy` without its waves, `inside` closes the hair from within. The fringe
fans out of the parting's front end; its locks (`bang`) and the cheek locks are laid by hand."""
import numpy as np

import wlosy as w
from fryzury.hair_k_bob import Lit
from fryzury.hair_k_waves import Waves, inside, wavy
from fryzury.hair_long import NV, catmull, spline, strand
from fryzury.hair_short import guide
from fryzury.hair_short import strand as bang
from wlosy import V, unit

LINE = w.Hairline({0: 0.385, 22: 0.375, 42: 0.320, 56: 0.235, 68: 0.13, 90: 0.06, 108: 0.00, 125: -0.20, 150: -0.31, 180: -0.34})

# half of the sheet, the right side (+X): |q|, its place on the parting, 3 x (azimuth, elevation, lift), then x y z
HALF = (
    (0.00, 1.00, (180, 63, 0.054), (180, 44, 0.062), (180, 22, 0.050),
     (0.000, -0.615, 0.02), (0.000, -0.610, -0.25), (0.000, -0.600, -0.50), (0.000, -0.655, -0.80), (0.000, -0.680, -1.10), (0.000, -0.660, -1.40), (0.000, -0.640, -1.75)),
    (0.30, 0.90, (142, 65, 0.056), (150, 46, 0.066), (153, 23, 0.050),
     (0.285, -0.560, 0.02), (0.260, -0.550, -0.25), (0.235, -0.565, -0.50), (0.260, -0.630, -0.80), (0.290, -0.660, -1.10), (0.290, -0.640, -1.40), (0.270, -0.620, -1.75)),
    (0.56, 0.66, (102, 67, 0.062), (118, 47, 0.070), (125, 24, 0.056),
     (0.490, -0.405, 0.02), (0.470, -0.425, -0.25), (0.415, -0.475, -0.50), (0.455, -0.565, -0.80), (0.505, -0.605, -1.10), (0.505, -0.595, -1.40), (0.460, -0.570, -1.75)),
    (0.79, 0.34, (68, 66, 0.074), (88, 47, 0.072), (97, 24, 0.060),
     (0.600, -0.120, 0.02), (0.590, -0.170, -0.25), (0.525, -0.310, -0.50), (0.570, -0.475, -0.80), (0.630, -0.535, -1.10), (0.625, -0.540, -1.40), (0.570, -0.520, -1.75)),
    (1.00, 0.00, (30, 63, 0.062), (53, 45, 0.062), (66, 23, 0.056),
     (0.595, 0.170, 0.02), (0.600, 0.150, -0.25), (0.545, -0.070, -0.50), (0.605, -0.350, -0.80), (0.680, -0.465, -1.10), (0.670, -0.485, -1.40), (0.610, -0.480, -1.75)))


def part(t):
    """The parting: t 0 = the fringe's root, 1 = the crown."""
    return w.HEAD.shoot(np.array([[0.0, 0.130 - 0.36 * t, 0.0]]), np.array([[0, 0, 1.0]]))[0]


class Straight(Waves):
    """hair_k_waves' sheet over HALF and its mirror, with no waves."""

    def __init__(self, nq=61):
        gs = [(-q, 1, t, ks) for q, t, *ks in HALF[::-1]] + [(q, -1, t, ks) for q, t, *ks in HALF[1:]]
        K = []
        for q, s, t, ks in gs:
            root = part(t)[None]
            row = [(root + w.HEAD.normal(root, 0.05) * 0.030)[0]]
            K.append(row + [w.on_head(s * a, b, c) if abs(a) > 1 else V(s * a, b, c) for a, b, c in ks])
        K = np.array(K)
        qs = np.array([g[0] for g in gs])
        self.q = np.linspace(-1, 1, nq)
        P = catmull(K, np.interp(self.q, qs, np.arange(len(qs))))
        P = catmull(P.transpose(1, 0, 2), np.linspace(0, K.shape[1] - 1, NV)).transpose(1, 0, 2)
        for _ in range(4):
            self.push(P, 0.042)
            for _ in range(2):
                P[:, 1:-1] = 0.25 * P[:, :-2] + 0.5 * P[:, 1:-1] + 0.25 * P[:, 2:]
                P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        self.P, self.N = P, self.normals(P)


def build(seed=17):
    k = w.Kit(seed)
    k.cap(LINE, top=0.034, band=0.16, nt=26, ns=6, role="hair")
    S = Straight()
    qs = np.linspace(-0.97, 0.97, 19)
    hem = np.interp(np.abs(qs), (0, 0.5, 1), (-1.54, -1.40, -1.02)) + 0.015 * (-1.0) ** np.arange(19)
    inside(Lit(k), S, qs, 0.24, np.array([S.low(q, z) for q, z in zip(qs, hem)]), 8)

    def lock(q, half, z1, height, base, role="hair", n=17, cols=5, **kw):
        kw = {"tip": 0.30, "belly": 0.80, "root": 0.62, **kw}
        wavy(k, S, q, half, kw.pop("v0", 0.0), z1, height, base, role, n=n, cols=cols, aside=0.0, out=0.0, **kw)

    # the broad flat locks, then others over their seams: cut in an arc, the ends close but never level
    for q, hf, z1, b, en, rg, n, role in (
            (-0.71, 0.215, -1.30, 0.000, -0.02, -0.2, 16, "hair"),
            (-0.10, 0.250, -1.70, 0.000, 0.02, 0.1, 17, "hair"),
            (0.50, 0.225, -1.50, 0.000, -0.02, 0.2, 17, "hair"),
            (0.83, 0.155, -1.24, 0.000, 0.01, 0.1, 17, "hair"),
            (-0.42, 0.205, -1.55, 0.016, 0.02, -0.2, 17, "hair"),
            (0.215, 0.180, -1.58, 0.016, 0.02, 0.2, 17, "hair")):
        lock(q, hf, z1, 0.056, b, role, n=n, end=en, ridge=rg)
    # the edges before the ears
    lock(-0.915, 0.115, -1.12, 0.050, 0.010, n=18, cols=4, under=0.06, inner="hair", ridge=-0.2)
    lock(0.925, 0.105, -1.04, 0.050, 0.014, n=18, cols=4, under=0.06, inner="hair", ridge=0.2)
    # narrower ones over the seams, of different lengths
    for q, hf, z1, en, role in (
            (-0.265, 0.080, -1.44, -0.03, "hairlight"), (0.060, 0.120, -1.30, 0.02, "hair"),
            (0.365, 0.085, -1.50, 0.03, "hairlight"), (-0.590, 0.110, -1.16, 0.03, "hair"),
            (0.690, 0.080, -1.10, -0.04, "hair")):
        lock(q, hf, z1, 0.034, 0.045, role, v0=0.10, n=15, cols=4, end=en, root=0.12, belly=0.7, tip=0.12, under=0.6, sink=0.8)

    # the fringe: even, over the brows; broad soft-ended locks with narrow ones between, a little skin seen between the ends
    def fringe(a, e, wd, th, role="hair", root=0.45, tip=0.62, prof=4, n=9, up=0.0, lean=0.0):
        bang(k, guide([(a * 0.9, 81, 0.004), (a, 71, 0.044 + up), (a, 60, 0.066 + up), (a, 45, 0.078 + up), (a, 34, 0.064 + up), (a + lean, e, 0.036 + up)], n),
             wd, th, role, root=root, belly=0.70, tip=tip, arch=0.8, prof=prof)
        v = k.parts[role][0][-1]  # the end: a shallow arc, not a spike
        v[-1] = v[-2 - prof:-2].mean(0) + (v[-1] - v[-2 - prof:-2].mean(0)) * 0.42

    for a, e, wd, th, ln in ((-49, 20.5, 0.22, 0.034, -2), (48, 21.0, 0.21, 0.034, 2), (-32, 25.5, 0.23, 0.036, -1.5), (31, 25.0, 0.19, 0.036, 1),
                             (-14.5, 26.0, 0.19, 0.038, 1), (14, 26.5, 0.24, 0.038, 1.5), (-0.5, 25.5, 0.17, 0.040, -1.5)):
        fringe(a, e, wd, th, lean=ln)
    for a, e, wd, role in ((-23, 24.0, 0.075, "hair"), (22.5, 24.5, 0.070, "hairlight"), (6.5, 25.0, 0.060, "hair"),
                           (-8, 27.5, 0.075, "hairlight"), (39, 22.5, 0.085, "hair"), (-41, 22.0, 0.060, "hair")):
        fringe(a, e, wd, 0.020, role, root=0.3, tip=0.40, prof=3, n=7, up=0.018)
    # the cheek locks: from under the fringe's side, close along the cheek to the jaw; a thin strand leaves each
    for s, end in ((1, -0.53), (-1, -0.47)):
        for keys, wd, th, tip in (
                ((w.on_head(s * 34, 66, 0.050), w.on_head(s * 46, 47, 0.086), w.on_head(s * 55, 28, 0.088), w.on_head(s * 61, 9, 0.076), V(s * 0.508, 0.290, -0.10),
                  V(s * 0.490, 0.295, -0.30), V(s * 0.430, 0.335, end)), 0.27, 0.050, 0.10),
                ((w.on_head(s * 47, 53, 0.050), w.on_head(s * 58, 32, 0.082), w.on_head(s * 65, 11, 0.090), V(s * 0.580, 0.205, -0.10),
                  V(s * 0.560, 0.205, -0.28), V(s * 0.500, 0.230, end + 0.13)), 0.17, 0.038, 0.06)):
            strand(k, spline(keys, 14 if wd > 0.2 else 13), wd, th, top=5 if wd > 0.2 else 3, root=0.5, belly=0.55, tip=tip, skew=0.2 * s)
    return k
