"""beard_sage ("Broda mędrca"): a narrow, smooth beard to the belt, long still locks that part into three ends, and a
long thin moustache that falls over it, each end held by a gold bead."""
import wlosy as w
from wlosy import smooth, unit

from zarost.beard_long import Beard, cheeks
from zarost._skorupa import mouth

OUTLINE = ((-0.30, 0.43, 0.06, 0.52), (-0.45, 0.37, 0.14, 0.58), (-0.58, 0.27, 0.29, 0.615), (-0.72, 0.205, 0.44, 0.650),
           (-1.00, 0.190, 0.55, 0.685), (-1.30, 0.195, 0.57, 0.685), (-1.55, 0.185, 0.55, 0.655), (-1.85, 0.130, 0.48, 0.590))


def bead(k, P, radius, height, role="gold"):
    k.ring(P, unit(w.V(0, 0.05, -1)), radius, height, role, n=8)


def build(seed=9):
    k = w.Kit(seed)
    mouth(k)
    b = Beard(k, OUTLINE, leave=(-0.30, -0.60))
    b.core(lambda a: -1.60 + 0.92 * smooth(abs(a) / 88), thick=0.016, rows=8)
    lay = b.lay
    for s in (1, -1):
        def side(keys, *a, **kw):
            lay([(s * x, y, z) for x, y, z in keys], *a, **kw)
        # from the jaw's corner forward and in, one long line each
        side([(80, -0.16, -0.015), (80, -0.32, 0.028), (78, -0.50, 0.035), (72, -0.72, 0.03), (70, -1.04, 0.02)], 0.23,
             0.045, 7)
        side([(60, -0.22, 0.0), (59, -0.36, 0.042), (60, -0.56, 0.050), (62, -0.90, 0.040), (62, -1.36 - 0.07 * s, 0.015)],
             0.25, 0.050, 9, wave=0.012, length=1.1, ph=s, under=False)
        side([(35, -0.26, 0.0), (36, -0.38, 0.045), (39, -0.60, 0.055), (42, -1.05, 0.045), (46, -1.60 + 0.07 * s, 0.03)],
             0.24, 0.055, 11, wave=0.018, length=1.2, ph=1 + s, under=False)
    cheeks(b, 0.034)
    # the middle: three long locks, their ends apart
    lay([(10, -0.372, -0.01), (15, -0.47, 0.045), (21, -0.75, 0.055), (22, -1.20, 0.050), (20, -1.76, 0.03)], 0.24, 0.062,
        11, wave=0.015, length=1.2)
    lay([(-10, -0.372, -0.01), (-15, -0.47, 0.045), (-21, -0.75, 0.055), (-24, -1.15, 0.050), (-22, -1.67, 0.03)], 0.24,
        0.062, 11, wave=0.015, length=1.2, ph=1)
    lay([(0, -0.356, -0.02), (0, -0.425, 0.045), (0, -0.70, 0.085), (-3, -1.20, 0.080), (3, -1.86, 0.03)], 0.18, 0.055, 11,
        role="hairlight", wave=0.015, length=1.2, ph=2, root=0.45)
    # the moustache lies on it to the breast
    for s in (1, -1):
        P = lay([(s * x, z, h) for x, z, h in ((0.5, -0.208, -0.012), (8, -0.216, 0.036), (18, -0.262, 0.050),
                                               (25, -0.38, 0.080), (29, -0.56, 0.095), (36, -0.85, 0.082), (36, -1.24, 0.095))],
                0.140, 0.048, 11, root=0.55, belly=0.30, tip=0.25, role="hairlight")
        bead(k, P[-3], 0.050, 0.085)
    return k
