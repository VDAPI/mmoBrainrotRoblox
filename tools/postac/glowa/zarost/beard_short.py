"""beard_short: a trimmed full beard with a moustache: clear short locks from the cheek line down and forward, gathered at
the chin, over a dark shell; the lips stay open."""
import numpy as np

import wlosy as w
from zarost.beard_stubble import CHEEK, CORNER, LIP_LO, LIP_UP, UNDER, shell, tuft

COLS = (0, 5, 10, 14, 17.5, 24, 31, 40, 49, 57, 64, 70, 76, 82)


def build(seed=9):
    k = w.Kit(seed)
    shell(k, CHEEK, lambda a: UNDER(a) - 1.5 * w.smooth((50 - np.abs(a)) / 25), lambda a, t: 0.024 + 0.010 * w.smooth((t - 0.4) / 0.4), (LIP_UP, LIP_LO, CORNER), COLS,
          (3, 5), "hairdark", rim=5.0)
    for s in (1, -1):
        def lay(pts, width, thick=0.026, role="hair", **kw):
            da, de = k.rand(-1.2, 1.2), k.rand(-2, 2)  # no two alike
            pts = [(s * (a + da), e + de * i / 2, h) for i, (a, e, h) in enumerate(pts)]
            tuft(k, pts, width * k.rand(0.88, 1.1), thick, role, **{"tip": 0.16, "arch": 1.8, **kw})
        # the jaw's edge first, then the cheeks over it, all swept down and forward; an upper lock's tip covers the
        # lower one's root
        lay([(80, 4, -0.01), (69, -19, 0.026), (50, -37, 0.006)], 0.17, 0.022)
        lay([(64, -10, -0.01), (46, -33, 0.024), (29, -44, 0.004)], 0.17, 0.022)
        lay([(44, -20, -0.01), (29, -38, 0.024), (13, -45, 0.006)], 0.16, 0.022)
        lay([(77, 30, -0.02), (71, 6, 0.024), (56, -23, 0.028)], 0.13)
        lay([(69, 6, -0.03), (57, -12, 0.030), (35, -37, 0.032)], 0.15, role="hairlight" if s > 0 else "hair")
        lay([(52, -5, -0.03), (42, -20, 0.030), (21, -43, 0.030)], 0.15)
        lay([(19, -15, 0.004), (12, -28, 0.030), (6, -44, 0.014)], 0.12, 0.022)
        lay([(36, -8, -0.03), (28, -22, 0.032), (14, -42, 0.028)], 0.13, role="hairlight" if s < 0 else "hair")
        lay([(1, 3, -0.005), (9, 0.5, 0.020), (17, -6, 0.026), (22, -21, 0.022)], 0.080, 0.024, n=6)
    tuft(k, [(0, -18, 0.0), (1, -30, 0.036), (-1, -45, 0.022)], 0.14, 0.028, n=6, tip=0.2, arch=1.8)
    return k
