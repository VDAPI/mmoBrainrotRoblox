"""hair_charmer ("Rozwiane"): an adventurer's middle-long hair, wild and thrown back: big bent locks lifted off the
forehead, over the ears and down the back of the head to the nape, of very different lengths; only the last quarter of
each kicks out, to its own side; one lock falls over the forehead.

It was combed by the wind but hangs by its weight (the character stands still, capes hang), so nothing flies level. A
lock = points on the head (azimuth, elevation, lift; as in hair_short), then points in the air (x, y, z)."""
import numpy as np

import wlosy as w
from fryzury.hair_long import spline
from fryzury.hair_short import guide, strand
from fryzury.hair_slicked import bends, tress

LINE = w.Hairline({0: 0.355, 25: 0.345, 45: 0.28, 60: 0.18, 72: 0.00, 82: 0.04, 94: 0.14, 110: 0.11, 124: -0.12,
                   148: -0.30, 164: -0.36, 180: -0.38})


def path(head, air, n):
    """The curve over the head and off it, kept clear of the shoulders."""
    P = guide(head, 2 + 4 * (len(head) - 1))
    if not air:
        return spline(P, n)
    P = spline(np.vstack([P[:-1:2], P[-1:], np.array(air, float)]), 5 * n)
    for i in range(len(P) // 2, len(P)):
        for _ in range(4):
            d, g = w.GRID.at(w.GRID.solid, P[i])
            if P[i][2] > -0.25 or d >= 0.075:
                break
            P[i] = P[i] + w.unit(g) * (0.075 - d)
    for _ in range(8):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        P[-1] = 2 * P[-2] - P[-3]  # the end goes with its neighbours: a pinned one would kink the tip
    return bends(P, n)


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.050, band=0.24, nt=28, ns=8, role="hairdark")

    def lay(head, air, width, thick=0.06, n=10, role="hair", **kw):
        kw.setdefault("tip", 0.02)
        kw.setdefault("belly", 0.60)
        (tress if air else strand)(k, path(head, air, n), width, thick, role, **kw)

    # the nape: a dark layer under everything, close to the neck, shorter than what covers it
    for az, x, y, z, wd in ((122, 0.40, -0.40, -0.46, 0.25), (143, 0.27, -0.49, -0.54, 0.27), (163, 0.10, -0.53, -0.58, 0.28),
                            (186, -0.08, -0.53, -0.57, 0.28), (208, -0.25, -0.50, -0.55, 0.27), (234, -0.41, -0.40, -0.46, 0.25)):
        lay([(az, 22, 0.0), (az, -4, 0.030), (az, -22, 0.035)], [(x, y, z)], wd, 0.045, 7, "hairdark", root=0.6, tip=0.1)

    # the sides: the temple's tuft in front of the ear, then up over the ear and down behind it
    for s in (1, -1):
        lay([(s * 56, 20, -0.012), (s * 72, 12, 0.022), (s * 80, -3, 0.006)], [], 0.13, 0.03, 6, "hairdark", root=0.5, tip=0.06)
    lay([(76, 22, 0.0), (102, 13, 0.045), (122, -6, 0.05)], [(0.44, -0.44, -0.36), (0.45, -0.50, -0.50), (0.51, -0.58, -0.58)],
        0.25, 0.055, 10)
    lay([(-76, 22, 0.0), (-102, 13, 0.045), (-122, -6, 0.05)], [(-0.45, -0.43, -0.34), (-0.48, -0.49, -0.45), (-0.58, -0.58, -0.52)],
        0.25, 0.055, 10)
    lay([(50, 27, -0.015), (76, 28, 0.045), (108, 20, 0.065), (130, 2, 0.07)],
        [(0.44, -0.54, -0.20), (0.44, -0.57, -0.34), (0.51, -0.67, -0.44)], 0.31, 0.065, 12, "hairlight", ridge=0.4)
    lay([(-50, 27, -0.015), (-76, 28, 0.045), (-108, 20, 0.065), (-130, 2, 0.07)],
        [(-0.46, -0.53, -0.22), (-0.49, -0.60, -0.36), (-0.62, -0.71, -0.45)], 0.31, 0.065, 12, ridge=-0.4)

    # the back: the longest, from the crown down along the nape
    for head, air, wd in (
            ([(116, 58, 0.0), (134, 34, 0.030), (146, 4, 0.030)], [(0.27, -0.60, -0.32), (0.25, -0.59, -0.50), (0.31, -0.70, -0.64)], 0.36),
            ([(240, 58, 0.0), (225, 34, 0.030), (216, 4, 0.030)], [(-0.31, -0.60, -0.30), (-0.30, -0.59, -0.50), (-0.35, -0.67, -0.66)], 0.36),
            ([(166, 60, 0.0), (172, 34, 0.020), (175, 2, 0.025)], [(0.03, -0.63, -0.34), (0.00, -0.61, -0.55), (-0.08, -0.69, -0.72)], 0.38)):
        lay(head, air, wd, 0.065, 13, ridge=0.35)

    # the top: from the forehead's edge up, over the crown and down the back; long and short by turns
    for head, air, wd, role, rd in (
            ([(46, 34, -0.02), (64, 45, 0.055), (104, 47, 0.060), (138, 29, 0.055), (153, 8, 0.055)], [(0.18, -0.67, -0.24), (0.10, -0.70, -0.43), (0.02, -0.86, -0.56)], 0.36, "hair", 0.4),
            ([(-46, 34, -0.02), (-66, 42, 0.050), (-104, 42, 0.060), (-129, 25, 0.055), (-134, 6, 0.055)], [(-0.45, -0.55, -0.18), (-0.49, -0.59, -0.33), (-0.62, -0.68, -0.43)], 0.35, "hair", -0.4),
            ([(-30, 40, -0.02), (-46, 57, 0.055), (-115, 66, 0.060), (-150, 34, 0.045), (-151, 10, 0.045)], [(-0.30, -0.64, -0.22), (-0.33, -0.67, -0.42), (-0.49, -0.83, -0.55)], 0.37, "hair", -0.4),
            ([(27, 41, -0.02), (42, 58, 0.065), (108, 67, 0.065), (160, 36, 0.050), (178, 10, 0.055)], [(-0.05, -0.70, -0.17), (-0.13, -0.72, -0.34), (-0.31, -0.88, -0.44)], 0.38, "hair", 0.4),
            ([(6, 41, -0.02), (4, 59, 0.085), (150, 86, 0.065), (188, 44, 0.060), (201, 18, 0.060)], [(-0.27, -0.68, -0.05), (-0.36, -0.71, -0.17), (-0.56, -0.85, -0.23)], 0.31, "hairlight", 0.3)):
        lay(head, air, wd, 0.060, 15, role, ridge=rd, root=0.62)
    # the wild ones: from the parting across to the left and back, and one over the right temple; they cross the rest
    lay([(27, 46, -0.01), (4, 53, 0.120), (-40, 56, 0.115), (-96, 50, 0.080), (-130, 31, 0.075), (-137, 14, 0.075)],
        [(-0.46, -0.62, -0.09), (-0.49, -0.68, -0.22), (-0.62, -0.79, -0.29)], 0.28, 0.055, 15, "hairlight", ridge=-0.4, root=0.45)
    lay([(12, 44, -0.01), (34, 42, 0.070), (64, 37, 0.090), (100, 36, 0.095), (126, 22, 0.085)],
        [(0.51, -0.50, -0.02), (0.52, -0.58, -0.15), (0.60, -0.70, -0.22)], 0.24, 0.045, 14, ridge=0.4, root=0.5)
    # one against the flow: from under the light lock across the back to the right
    lay([(168, 58, -0.02), (170, 40, 0.045), (163, 20, 0.078), (152, 3, 0.080)],
        [(0.32, -0.66, -0.18), (0.39, -0.69, -0.31), (0.56, -0.80, -0.38)], 0.29, 0.050, 13, root=0.35, ridge=-0.3)

    # the fallen lock and its thin companion
    lay([(24, 48, 0.03), (4, 50, 0.13), (-16, 39, 0.115), (-33, 23, 0.055), (-46, 5, 0.03)], [], 0.17, 0.038, 11)
    lay([(20, 48, 0.05), (4, 45, 0.12), (-6, 34, 0.08), (-5, 21, 0.03)], [], 0.075, 0.024, 8, prof=3)

    # wisps that leave the outline
    for head, air in (
            ([(-64, 36, 0.03), (-92, 32, 0.09), (-122, 14, 0.095)], [(-0.59, -0.50, -0.10), (-0.70, -0.60, -0.17)]),
            ([(214, 20, 0.05), (212, -4, 0.09)], [(-0.30, -0.70, -0.44), (-0.26, -0.84, -0.60)])):
        lay(head, air, 0.10, 0.03, 9, prof=3)
    return k
