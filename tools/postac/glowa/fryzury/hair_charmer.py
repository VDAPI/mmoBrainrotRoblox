"""hair_charmer ("Rozwiane"): an adventurer's middle-long hair with the wind in it: big bent locks lifted off the forehead,
thrown back over the ears and off the nape, their tips kicked up behind the head; one lock falls over the forehead.

The wind comes from the front and a little from the character's right, so every end drifts to -X. A lock = points on the
head (azimuth, elevation, lift; as in hair_short), then points in the air (x, y, z)."""
import numpy as np

import wlosy as w
from fryzury.hair_long import spline
from fryzury.hair_short import guide, strand

LINE = w.Hairline({0: 0.355, 25: 0.345, 45: 0.28, 60: 0.18, 72: 0.00, 82: 0.04, 94: 0.14, 110: 0.11, 124: -0.12,
                   148: -0.30, 164: -0.36, 180: -0.38})


def path(head, air, n):
    """The curve over the head and off it, kept clear of the shoulders."""
    P = guide(head, 2 + 4 * (len(head) - 1))
    if air:
        P = np.vstack([P[:-1:2], P[-1:], np.array(air, float)])
    P = spline(P, 5 * n)
    for i in range(len(P) // 2, len(P)):
        for _ in range(4):
            d, g = w.GRID.at(w.GRID.solid, P[i])
            if P[i][2] > -0.25 or d >= 0.085:
                break
            P[i] = P[i] + w.unit(g) * (0.085 - d)
    for _ in range(16):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        P[-1] = 2 * P[-2] - P[-3]  # the end goes with its neighbours: a pinned one would kink the tip
    # the points crowd towards the free end: that is where the lock bends
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    t = np.linspace(0, 1, n)
    q = (0.72 * t + 0.28 * np.sin(t * np.pi / 2)) * L[-1] if air else t * L[-1]
    return np.stack([np.interp(q, L, P[:, i]) for i in range(3)], -1)


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.050, band=0.24, nt=28, ns=8, role="hairdark")

    def lay(head, air, width, thick=0.06, n=10, role="hair", **kw):
        kw.setdefault("tip", 0.05)
        kw.setdefault("belly", 0.52)
        strand(k, path(head, air, n), width, thick, role, **kw)

    # the nape: a dark fringe under everything, thrown off the neck
    for az, air, wd in ((122, [(0.45, -0.52, -0.36), (0.47, -0.68, -0.44)], 0.24),
                        (142, [(0.30, -0.60, -0.46), (0.27, -0.76, -0.56)], 0.27),
                        (163, [(0.10, -0.62, -0.52), (0.04, -0.80, -0.65)], 0.28),
                        (186, [(-0.09, -0.62, -0.50), (-0.17, -0.80, -0.60)], 0.28),
                        (208, [(-0.28, -0.60, -0.48), (-0.37, -0.77, -0.60)], 0.27),
                        (232, [(-0.45, -0.52, -0.38), (-0.54, -0.68, -0.48)], 0.24)):
        lay([(az, 22, 0.0), (az, -4, 0.035), (az, -22, 0.045)], air, wd, 0.055, 8, "hairdark", root=0.6, arch=0.6)

    # the sides: from the temple up over the ear, the ends behind it in the air
    lay([(56, 20, -0.012), (72, 12, 0.022), (80, -3, 0.006)], [], 0.13, 0.03, 6, "hairdark", root=0.5, tip=0.06)
    lay([(-56, 20, -0.012), (-72, 12, 0.022), (-80, -3, 0.006)], [], 0.13, 0.03, 6, "hairdark", root=0.5, tip=0.06)
    lay([(76, 22, 0.0), (102, 13, 0.045), (124, -6, 0.06)], [(0.47, -0.52, -0.25), (0.54, -0.70, -0.27)], 0.24, 0.055, 9)
    lay([(-76, 22, 0.0), (-102, 13, 0.045), (-124, -6, 0.06)], [(-0.53, -0.50, -0.26), (-0.66, -0.66, -0.29)], 0.24, 0.055, 9)
    lay([(50, 27, -0.015), (76, 28, 0.045), (108, 20, 0.065), (134, 2, 0.08)], [(0.42, -0.66, -0.14), (0.43, -0.86, -0.12)],
        0.31, 0.065, 11, "hairlight", ridge=0.4)
    lay([(-50, 27, -0.015), (-76, 28, 0.045), (-108, 20, 0.065), (-132, 2, 0.08)],
        [(-0.53, -0.62, -0.12), (-0.68, -0.80, -0.10)], 0.31, 0.065, 11, ridge=-0.4)

    # the back: big locks from the crown, off the head under the ears' height, long and short by turns. Over z 0.1 all of
    # it stays within a helmet's reach (y -0.70), so the wind lifts only what hangs lower
    for head, air, wd, role in (
            ([(116, 58, 0.0), (134, 34, 0.030), (146, 4, 0.025)], [(0.31, -0.68, -0.27), (0.27, -0.86, -0.40), (0.19, -1.02, -0.43)], 0.36, "hair"),
            ([(240, 58, 0.0), (225, 34, 0.030), (218, 4, 0.025)], [(-0.42, -0.66, -0.28), (-0.52, -0.82, -0.42), (-0.67, -0.96, -0.47)], 0.36, "hair"),
            ([(166, 60, 0.0), (172, 34, 0.020), (175, 2, 0.020)], [(0.03, -0.70, -0.34), (-0.04, -0.88, -0.52), (-0.16, -1.05, -0.61)], 0.40, "hair")):
        lay(head, air, wd, 0.065, 13, role, ridge=0.35)

    # the top: from the forehead's edge up, over the crown and away; high and low by turns
    for head, air, wd, role, rd in (
            ([(46, 34, -0.02), (64, 45, 0.055), (104, 46, 0.060), (134, 28, 0.050), (144, 9, 0.045)], [(0.34, -0.72, -0.10), (0.28, -0.90, -0.17), (0.19, -1.06, -0.17)], 0.36, "hair", 0.4),
            ([(-46, 34, -0.02), (-66, 42, 0.050), (-104, 42, 0.060), (-134, 26, 0.050), (-142, 8, 0.045)], [(-0.48, -0.68, -0.10), (-0.61, -0.84, -0.17), (-0.77, -0.98, -0.16)], 0.36, "hair", -0.4),
            ([(27, 41, -0.02), (42, 58, 0.065), (108, 66, 0.065), (154, 34, 0.045), (166, 10, 0.035)], [(0.09, -0.74, -0.13), (0.03, -0.94, -0.26), (-0.08, -1.12, -0.29)], 0.40, "hair", 0.4),
            ([(-30, 40, -0.02), (-46, 57, 0.055), (-115, 66, 0.060), (-156, 34, 0.040), (-157, 10, 0.030)], [(-0.31, -0.73, -0.14), (-0.42, -0.92, -0.28), (-0.58, -1.08, -0.32)], 0.40, "hair", -0.4),
            ([(6, 41, -0.02), (4, 59, 0.085), (150, 86, 0.065), (180, 42, 0.056), (182, 14, 0.032)], [(-0.07, -0.74, -0.11), (-0.15, -0.94, -0.19), (-0.30, -1.12, -0.18)], 0.34, "hairlight", 0.3)):
        lay(head, air, wd, 0.060, 15, role, ridge=rd, root=0.62)
    # the gust's own locks: from the parting across to the left and back, and one over the right temple; they cross the rest
    lay([(27, 46, -0.01), (4, 53, 0.120), (-40, 56, 0.115), (-96, 50, 0.080), (-130, 31, 0.068), (-139, 14, 0.055)],
        [(-0.50, -0.68, -0.05), (-0.64, -0.86, -0.08)], 0.28, 0.055, 14, "hairlight", ridge=-0.4, root=0.45)
    lay([(12, 44, -0.01), (34, 42, 0.070), (64, 37, 0.090), (100, 36, 0.095), (128, 22, 0.080)],
        [(0.52, -0.58, -0.02), (0.47, -0.80, -0.10), (0.42, -0.94, -0.09)], 0.25, 0.045, 14, ridge=0.4, root=0.5)
    # a middle one across the back, out of the big ones' row
    lay([(172, 74, -0.02), (190, 52, 0.070), (201, 26, 0.072), (207, 6, 0.065)],
        [(-0.38, -0.77, -0.20), (-0.50, -0.95, -0.27)], 0.24, 0.045, 13, root=0.2, ridge=-0.3)

    # the fallen lock and its thin companion
    lay([(24, 48, 0.03), (4, 50, 0.13), (-16, 39, 0.115), (-33, 23, 0.055), (-46, 5, 0.03)], [], 0.17, 0.038, 11, tip=0.05)
    lay([(20, 48, 0.05), (4, 45, 0.12), (-6, 34, 0.08), (-5, 21, 0.03)], [], 0.075, 0.024, 8, prof=3)

    # wisps that leave the outline
    for head, air in (
            ([(60, 34, 0.03), (90, 32, 0.09), (120, 16, 0.10)], [(0.56, -0.58, -0.04), (0.60, -0.76, -0.06)]),
            ([(-64, 36, 0.03), (-92, 32, 0.09), (-122, 16, 0.10)], [(-0.64, -0.56, -0.02), (-0.80, -0.72, -0.02)]),
            ([(140, 40, 0.06), (160, 6, 0.09)], [(0.16, -0.82, -0.20), (0.12, -1.02, -0.28)]),
            ([(214, 20, 0.05), (212, -8, 0.10)], [(-0.36, -0.74, -0.42), (-0.50, -0.90, -0.54)])):
        lay(head, air, 0.10, 0.03, 9, prof=3)
    return k
