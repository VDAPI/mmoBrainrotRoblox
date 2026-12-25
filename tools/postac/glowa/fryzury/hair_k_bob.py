"""hair_k_bob (women's): a jaw-length bob. Parted on the character's left (-X); the front sweeps over the forehead to the
right and falls beside the cheek, the left side is tucked behind the ear. A round, full back; every end curls in under
the hem, the back a little shorter than the cheek.

Written as if the parting were at +X and mirrored in `lay` and `outline`: a lock = keys on the skull (azimuth, elevation, lift; 0 = the
front, 180 = the back), then keys on the hair's round outline (azimuth, z, out)."""
import math

import numpy as np

import wlosy as w
from wlosy import V, unit

from .hair_bob import tress
from .hair_long import spline
from .hair_short import guide
from .hair_slicked import bends

_LINE = {-180: -0.36, -150: -0.34, -125: -0.26, -108: -0.08, -90: 0.05, -76: 0.05, -62: 0.17, -45: 0.27, -25: 0.335,
         0: 0.350, 25: 0.345, 45: 0.28, 60: 0.18, 74: 0.05, 84: 0.08, 96: 0.15, 110: 0.10, 124: -0.16, 150: -0.34}
LINE = w.Hairline({(-a if a > -180 else a): z for a, z in _LINE.items()}, mirror=False)
# the outline: z, half width, depth: widest below the ears, then in under the jaw
OUT = np.array([(0.14, 0.545, 0.555), (0.00, 0.590, 0.625), (-0.12, 0.610, 0.650), (-0.23, 0.588, 0.618),
                (-0.33, 0.530, 0.545), (-0.42, 0.455, 0.450), (-0.50, 0.400, 0.380)])[::-1]


def outline(az, z, out=0.0):
    a = math.radians(az)
    r = [np.interp(z, OUT[:, 0], OUT[:, i]) + out for i in (1, 2)]
    return V(-r[0] * math.sin(a), r[1] * math.cos(a) - 0.01, z)


def path(head, down, n, gap):
    """The keys as one smooth curve of n points (closer where it bends), kept `gap` off the jaw, neck and shoulders."""
    P = guide([(-a, e, h) for a, e, h in head], 4 * len(head) if len(head) > 2 else 6)
    if down:
        P = np.vstack([P, [outline(*q) for q in down]])
    P = spline(P, 70)
    if down:
        for i in range(len(P)):
            for _ in range(4 if P[i][2] < -0.05 else 0):
                d, g = w.GRID.at(w.GRID.solid, P[i])
                if d >= gap:
                    break
                P[i] = P[i] + unit(g) * (gap - d)
        for _ in range(8):
            P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return bends(P, n)


def curtain(k):
    """The dark mass under the locks, from behind the tucked ear round the back to the loose cheek; its hem turned in."""
    azs, zs = np.linspace(108, 296, 15), (0.04, -0.12, -0.25, -0.35, -0.41)
    G = np.array([[outline(az, z, -0.055 - 0.02 * (j == 4)) for j, z in enumerate(zs)] for az in azs])
    n, m = len(azs), len(zs)
    v = G.reshape(-1, 3)
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    uv = np.stack([np.repeat(np.linspace(0, 4, n)[:, None], m, 1),
                   np.repeat(np.linspace(0.8, 0.25, m)[None], n, 0)], -1).reshape(-1, 2)
    q = f[len(f) // 2]
    if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] > 0:
        f = [q[::-1] for q in f]
    nn = w.vertex_normals(v, f)
    k.add("hairdark", v, nn, uv, f)
    k.add("hairdark", v - nn * 0.012, -nn, uv, [q[::-1] for q in f])


END = dict(tip=0.20, sharp=2.2, belly=0.58)  # full ends, rounded


def build(seed=21):
    k = w.Kit(seed)
    k.cap(LINE, top=0.050, band=0.22, nt=22, ns=7, role="hairdark")
    curtain(k)

    def lay(head, down, width, thick, n=12, role="hair", gap=0.045, ridge=0.0, **kw):
        tress(k, path(head, down, n, gap), width, thick, role, ridge=-ridge, **kw)

    # the nape: a short close layer that shows under the raised back hem
    for a, d, hem, wd in ((140, 6, -0.47, 0.22), (166, 6, -0.51, 0.24), (194, -6, -0.50, 0.24), (220, -6, -0.475, 0.22)):
        lay([(a, 10, 0.02), (a, -6, 0.022)], [(a, -0.26, -0.13), (a + d / 2, -0.38, -0.12), (a + d, hem, -0.055)],
            wd, 0.035, 5, "hairdark", gap=0.03, tip=0.12, sharp=1.6, belly=0.5)
    # the under layer round the back: broad, the ends in under the hem, shorter behind than at the cheek
    for a, d, hem, wd in ((124, -8, -0.450, 0.30), (150, 8, -0.425, 0.33), (180, -6, -0.400, 0.33),
                          (210, 8, -0.430, 0.33), (240, 8, -0.465, 0.33), (268, 8, -0.505, 0.32)):
        lay([(a, 30, 0.03), (a, 8, 0.045)],
            [(a, -0.12, -0.02), (a, -0.25, -0.015), (a + d / 2, -0.36, -0.010), (a + d, hem, -0.01)],
            wd, 0.055, 8, ridge=k.rand(-0.4, 0.4), **END)

    # the back's big locks from the parting's end, sweeping over the crown to the loose side; they end at every height
    lay([(108, 60, 0.0), (126, 46, 0.055), (138, 16, 0.070)],
        [(143, -0.08, 0.025), (149, -0.22, 0.035), (158, -0.33, 0.030), (170, -0.420, 0.012)], 0.34, 0.074, 13,
        under=False, ridge=0.5, **END)
    lay([(108, 65, 0.0), (144, 56, 0.062), (166, 24, 0.042)],
        [(172, -0.06, 0.018), (180, -0.20, 0.040), (190, -0.28, 0.050), (202, -0.355, 0.030)], 0.40, 0.078, 14,
        "hairlight", under=False, ridge=0.5, **END)
    lay([(104, 69, 0.0), (158, 68, 0.068), (194, 36, 0.066)],
        [(203, -0.04, 0.040), (212, -0.22, 0.045), (223, -0.33, 0.040), (236, -0.430, 0.012)], 0.42, 0.078, 15,
        ridge=0.5, **END)
    lay([(92, 70, 0.0), (160, 80, 0.054), (222, 50, 0.080), (231, 14, 0.072)],
        [(236, -0.10, 0.040), (243, -0.24, 0.050), (253, -0.32, 0.050), (264, -0.400, 0.025)], 0.37, 0.074, 15,
        ridge=0.5, **END)
    # in their valleys, thinner and loose
    lay([(150, 42, 0.06), (156, 14, 0.088)],
        [(161, -0.10, 0.055), (170, -0.24, 0.070), (182, -0.34, 0.060), (194, -0.455, 0.03)], 0.13, 0.038, 10,
        ridge=0.3, root=0.15)
    lay([(182, 60, 0.07), (206, 34, 0.095), (214, 8, 0.085)],
        [(219, -0.12, 0.065), (229, -0.27, 0.070), (240, -0.38, 0.055), (251, -0.485, 0.025)], 0.15, 0.038, 12,
        ridge=0.3, root=0.15)

    # the tucked side: a short soft lock on the temple, then back over the ear, down behind it, the ends forward
    lay([(44, 33, 0.0), (58, 23, 0.034), (68, 8, 0.034), (71, -10, 0.026), (66, -24, 0.012)], [], 0.125, 0.030, 9, root=0.5, belly=0.35, tip=0.03)
    lay([(54, 27, 0.0), (72, 21, 0.036), (95, 22, 0.050), (112, 9, 0.055)],
        [(120, -0.10, -0.02), (122, -0.24, -0.03), (115, -0.36, -0.03), (103, -0.44, -0.03)], 0.23, 0.045, 14,
        ridge=0.3, root=0.6, **END)
    lay([(42, 39, -0.01), (68, 35, 0.040), (98, 31, 0.062), (121, 9, 0.066)],
        [(129, -0.10, 0.015), (133, -0.25, 0.020), (129, -0.37, 0.010), (120, -0.47, 0.0)], 0.30, 0.055, 14,
        ridge=0.3, root=0.62, **END)
    lay([(38, 49, -0.01), (64, 52, 0.040), (102, 48, 0.068), (134, 16, 0.076)],
        [(141, -0.10, 0.035), (145, -0.23, 0.040), (145, -0.34, 0.030), (140, -0.43, 0.005)], 0.36, 0.060, 14,
        ridge=0.4, root=0.62, **END)
    lay([(48, 44, 0.02), (74, 43, 0.075), (104, 38, 0.092), (126, 14, 0.088)],
        [(134, -0.08, 0.050), (139, -0.23, 0.055), (138, -0.36, 0.035)], 0.12, 0.032, 11, "hairlight", ridge=0.3,
        root=0.2)

    # the top: from the parting over the crown and down the loose side, the back rows first
    lay([(70, 66, 0.01), (20, 84, 0.052), (262, 62, 0.082), (256, 20, 0.046)],
        [(257, -0.08, 0.025), (263, -0.24, 0.040), (270, -0.37, 0.025), (278, -0.485, 0.0)], 0.35, 0.070, 16,
        ridge=-0.4, **END)
    lay([(52, 60, 0.01), (20, 72, 0.056), (296, 62, 0.086), (278, 22, 0.042)],
        [(276, -0.08, 0.02), (282, -0.25, 0.035), (289, -0.39, 0.020), (297, -0.52, 0.0)], 0.35, 0.070, 16,
        ridge=-0.4, **END)
    lay([(42, 54, 0.01), (18, 64, 0.080), (318, 54, 0.104), (296, 22, 0.064)],
        [(291, -0.08, 0.018), (294, -0.24, 0.035), (300, -0.38, 0.020), (309, -0.505, 0.0)], 0.32, 0.058, 16,
        "hairlight", ridge=-0.4, **END)
    # loose over the side: one swept back, one falling with the front
    lay([(332, 62, 0.085), (288, 44, 0.095), (270, 18, 0.072)],
        [(266, -0.08, 0.060), (268, -0.23, 0.070), (276, -0.35, 0.050), (286, -0.45, 0.010)], 0.15, 0.038, 13,
        ridge=0.3, root=0.15)
    lay([(300, 28, 0.070), (289, 6, 0.064)],
        [(285, -0.10, 0.050), (288, -0.26, 0.060), (295, -0.40, 0.040), (305, -0.53, 0.0)], 0.10, 0.032, 10,
        prof=3, root=0.15)
    # the front: over the forehead, open at the brow, down beside the cheek and in to the chin
    lay([(30, 45, 0.0), (10, 46, 0.085), (-20, 34, 0.090), (-46, 15, 0.035)], [(-62, -0.06, -0.04), (-68, -0.22, -0.03)],
        0.20, 0.045, 10, ridge=-0.4)
    lay([(34, 48, 0.0), (12, 54, 0.095), (-22, 43, 0.120), (-52, 20, 0.065)],
        [(-65, -0.05, 0.0), (-68, -0.22, 0.030), (-63, -0.38, 0.020), (-52, -0.53, 0.0)], 0.30, 0.058, 17,
        ridge=-0.4, tip=0.12, sharp=1.8)
    lay([(27, 45, 0.02), (10, 41, 0.070), (-12, 30, 0.065), (-31, 21, 0.025)], [], 0.09, 0.026, 7)
    lay([(36, 44, 0.01), (42, 36, 0.045), (51, 27, 0.030), (58, 20, 0.012)], [], 0.10, 0.026, 6, root=0.5, tip=0.03)
    return k
