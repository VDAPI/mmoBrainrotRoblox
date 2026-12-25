"""hair_k_bob (women's): a graduated bob. Parted on the character's left (-X); the front sweeps over the forehead to the
right and falls past the jaw, the left side is tucked behind a wholly bare ear. The back is cut in three steps, full at
the crown and close at the nape; the hem climbs in an arc from the long cheek locks to the short nape.

Written as if the parting were at +X and mirrored in `lay` and `outline`: a lock = keys on the skull (azimuth,
elevation, lift; 0 = the front, 180 = the back), then keys on the hair's round outline (azimuth, z, out)."""
import math

import numpy as np

import wlosy as w
from wlosy import V, unit

from .hair_bob import tress
from .hair_long import spline
from .hair_short import guide
from .hair_slicked import bends

_LINE = {-180: -0.36, -150: -0.34, -125: -0.26, -108: -0.08, -90: 0.05, -76: 0.05, -62: 0.17, -45: 0.27, -25: 0.335,
         0: 0.350, 25: 0.345, 45: 0.28, 60: 0.21, 74: 0.20, 84: 0.20, 96: 0.20, 110: 0.18, 124: -0.16, 150: -0.34}
LINE = w.Hairline({(-a if a > -180 else a): z for a, z in _LINE.items()}, mirror=False)
# the outline: z, half width, depth: widest below the ears, then in under the jaw
OUT = np.array([(0.14, 0.545, 0.555), (0.00, 0.590, 0.625), (-0.12, 0.585, 0.645), (-0.23, 0.540, 0.600),
                (-0.33, 0.480, 0.530), (-0.42, 0.440, 0.450), (-0.50, 0.400, 0.390)])[::-1]


# behind, the outline is cut in to the nape: z, the outline's share
NAPE = np.array([(0.05, 1.0), (-0.08, 0.97), (-0.20, 0.87), (-0.30, 0.78), (-0.40, 0.75), (-0.50, 0.78)])[::-1]


def outline(az, z, out=0.0):
    a = math.radians(az)
    r = [np.interp(z, OUT[:, 0], OUT[:, i]) + out for i in (1, 2)]
    back = w.smooth((85 - abs(az % 360 - 180)) / 50)
    m = 1 + (np.interp(z, NAPE[:, 0], NAPE[:, 1]) - 1) * back
    return V(-r[0] * m * math.sin(a), r[1] * m * math.cos(a) - 0.01, z)


class Lit:
    """The kit with a lock's underside in the hair's own colour: for the locks seen from inside."""

    def __init__(self, k):
        self.k, self.rand = k, k.rand

    def add(self, role, *a):
        self.k.add("hair" if role == "hairdark" else role, *a)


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
    """The dark mass deep under the locks, from behind the tucked ear round the back to the loose cheek."""
    azs, ts = np.linspace(140, 276, 12), np.linspace(0, 1, 5)
    hem = np.interp(azs, (140, 180, 225, 276), (-0.32, -0.32, -0.33, -0.38))
    G = np.array([[outline(az, 0.04 + (h - 0.04) * t, -0.06 - 0.02 * (t == 1)) for t in ts] for az, h in zip(azs, hem)])
    n, m = len(azs), len(ts)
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


END = dict(tip=0.05, sharp=1.8, belly=0.52)  # full locks, the ends drawn to a soft point
STEP = dict(tip=0.04, sharp=1.35, belly=0.50)  # the top step: tapered longer, each end stands free over the next step


def build(seed=21):
    k = w.Kit(seed)
    k.cap(LINE, top=0.050, band=0.22, nt=22, ns=7, role="hair")
    curtain(k)

    def lay(head, down, width, thick, n=12, role="hair", gap=0.045, ridge=0.0, lit=False, **kw):
        tress(Lit(k) if lit else k, path(head, down, n, gap), width, thick, role, ridge=-ridge, **kw)

    # step 1, the nape: short and close, four ends of different length
    for a, d, hem, wd in ((148, 9, -0.450, 0.23), (173, 7, -0.475, 0.25), (198, -8, -0.430, 0.25), (222, 8, -0.465, 0.24)):
        lay([(a, 4, 0.02), (a, -10, 0.026)], [(a, -0.30, -0.055), (a + d / 2, -0.37, -0.050), (a + d, hem, -0.035)],
            wd, 0.035, 6, gap=0.035, lit=True, tip=0.10, sharp=2.0, belly=0.5)
    # step 2, round the back: broad, lower towards the cheek
    for a, d, hem, wd in ((136, -8, -0.420, 0.26), (156, 7, -0.345, 0.27), (180, -9, -0.385, 0.28),
                          (204, 9, -0.330, 0.29), (229, 11, -0.435, 0.31), (257, 12, -0.500, 0.32)):
        lay([(a, 30, 0.03), (a, 8, 0.045)],
            [(a, -0.08, -0.035), (a, -0.18, -0.045), (a + d / 2, 0.78 * hem, -0.040), (a + d, hem, -0.020)],
            wd, 0.055, 8, ridge=k.rand(-0.4, 0.4), lit=True, **END)

    # step 3, the big locks from the parting's end, sweeping over the crown to the loose side; full, they end high
    lay([(108, 60, 0.0), (126, 46, 0.055), (140, 16, 0.062)],
        [(145, 0.02, 0.040), (151, -0.05, 0.055), (159, -0.14, 0.075), (168, -0.225, 0.110)], 0.32, 0.074, 13,
        ridge=0.5, **STEP)
    lay([(108, 65, 0.0), (144, 56, 0.062), (166, 24, 0.038)],
        [(172, 0.04, 0.018), (180, -0.02, 0.060), (191, -0.06, 0.075), (206, -0.100, 0.090)], 0.35, 0.078, 14,
        "hairlight", ridge=0.5, **STEP)
    lay([(104, 69, 0.0), (158, 68, 0.068), (194, 36, 0.058)],
        [(203, 0.02, 0.022), (211, -0.06, 0.060), (222, -0.14, 0.085), (235, -0.225, 0.130)], 0.37, 0.078, 15,
        ridge=0.5, **STEP)
    lay([(92, 70, 0.0), (160, 80, 0.054), (222, 50, 0.080), (232, 14, 0.060)],
        [(238, -0.04, 0.045), (245, -0.13, 0.055), (250, -0.23, 0.090), (254, -0.345, 0.185)], 0.35, 0.074, 15,
        ridge=0.5, **STEP)
    # in their valleys, thinner and loose
    lay([(150, 42, 0.06), (156, 14, 0.072)],
        [(161, -0.03, 0.052), (169, -0.12, 0.075), (179, -0.20, 0.075), (189, -0.280, 0.07)], 0.13, 0.038, 10,
        ridge=0.3, root=0.15)
    lay([(182, 60, 0.07), (206, 34, 0.080), (214, 8, 0.066)],
        [(219, -0.06, 0.055), (227, -0.15, 0.080), (237, -0.24, 0.080), (249, -0.330, 0.07)], 0.15, 0.038, 12,
        ridge=0.3, root=0.15)

    # the tucked side: a short soft lock on the temple; the rest passes over the ear and falls behind it, the ends forward
    lay([(44, 33, 0.0), (58, 25, 0.022), (66, 10, 0.016), (68, -8, 0.012), (63, -22, 0.006)], [],
        0.115, 0.030, 9, root=0.5, belly=0.35, tip=0.03, lit=True)
    lay([(120, 14, 0.02), (126, 2, 0.030)], [(127, -0.12, -0.05), (124, -0.26, -0.06), (115, -0.38, -0.05), (102, -0.50, -0.05)],
        0.19, 0.040, 10, gap=0.035, lit=True, tip=0.05, sharp=1.7, belly=0.5)
    lay([(47, 34, -0.01), (68, 30, 0.040), (94, 30, 0.056), (118, 20, 0.062)],
        [(134, -0.04, 0.010), (135, -0.18, 0.015), (130, -0.32, 0.005), (119, -0.480, 0.0)], 0.28, 0.054, 15,
        ridge=0.3, root=0.62, lit=True, **END)
    lay([(38, 49, -0.01), (64, 52, 0.040), (102, 48, 0.068), (133, 20, 0.076)],
        [(143, -0.06, 0.035), (147, -0.17, 0.040), (147, -0.28, 0.035), (141, -0.385, 0.015)], 0.36, 0.060, 14,
        ridge=0.4, root=0.62, **END)
    lay([(48, 44, 0.02), (74, 43, 0.060), (104, 41, 0.080), (127, 18, 0.084)],
        [(138, -0.05, 0.050), (141, -0.18, 0.065), (133, -0.32, 0.125), (122, -0.42, 0.270)], 0.21, 0.046, 13, "hairlight",
        ridge=0.3, root=0.2)

    # the top: from the parting over the crown and down the loose side, the back rows first
    lay([(70, 66, 0.01), (20, 84, 0.052), (262, 62, 0.082), (256, 20, 0.046)],
        [(257, -0.08, 0.025), (263, -0.24, 0.040), (271, -0.38, 0.025), (280, -0.500, 0.0)], 0.35, 0.070, 16,
        lit=True, ridge=-0.4, **END)
    lay([(52, 60, 0.01), (20, 72, 0.056), (296, 62, 0.086), (278, 22, 0.042)],
        [(276, -0.08, 0.02), (282, -0.25, 0.035), (290, -0.41, 0.020), (299, -0.550, 0.0)], 0.35, 0.070, 16,
        lit=True, ridge=-0.4, **END)
    lay([(42, 54, 0.01), (18, 64, 0.080), (318, 54, 0.104), (296, 22, 0.064)],
        [(291, -0.08, 0.018), (294, -0.24, 0.035), (301, -0.42, 0.020), (311, -0.565, 0.0)], 0.32, 0.058, 16,
        "hairlight", ridge=-0.4, lit=True, **END)
    # loose over the side: one swept back, one falling with the front
    lay([(332, 62, 0.085), (288, 44, 0.095), (270, 18, 0.072)],
        [(266, -0.08, 0.060), (265, -0.22, 0.070), (262, -0.34, 0.120), (257, -0.43, 0.260)], 0.25, 0.050, 14,
        ridge=0.3, root=0.15, tip=0.05)
    lay([(300, 28, 0.070), (289, 6, 0.064)],
        [(285, -0.10, 0.050), (288, -0.26, 0.060), (295, -0.40, 0.040), (305, -0.53, 0.0)], 0.10, 0.032, 10,
        lit=True, prof=3, root=0.15)
    # the front: over the forehead, open at the brow, down beside the cheek and in to the chin
    lay([(30, 45, 0.0), (10, 46, 0.085), (-20, 34, 0.090), (-46, 15, 0.035)], [(-62, -0.06, -0.04), (-68, -0.22, -0.03)],
        0.20, 0.045, 10, ridge=-0.4, lit=True)
    lay([(34, 48, 0.0), (12, 54, 0.095), (-22, 43, 0.120), (-52, 20, 0.065)],
        [(-65, -0.05, 0.0), (-68, -0.22, 0.030), (-62, -0.42, 0.020), (-50, -0.60, 0.0)], 0.30, 0.058, 17,
        ridge=-0.4, lit=True, tip=0.08, sharp=1.8)
    lay([(27, 45, 0.02), (10, 41, 0.070), (-12, 30, 0.065), (-31, 21, 0.025)], [], 0.09, 0.026, 7, lit=True)
    lay([(36, 44, 0.01), (42, 36, 0.045), (51, 27, 0.030), (58, 20, 0.012)], [], 0.10, 0.026, 6, root=0.5, tip=0.03, lit=True)
    return k
