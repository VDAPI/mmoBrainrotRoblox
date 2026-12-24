"""beard_short: a trimmed full beard with a moustache: broad locks from the cheek line down and forward over a shell of the
same colour, three wide ones lapping over each other on the chin; the lips stay open."""
import numpy as np

import wlosy as w
from zarost._skorupa import CHEEK, LIP_LO, LIP_UP, UNDER, mouth, shell, tuft

CORNER = 14.0
COLS = (0, 5, 10, 14, 17.5, 24, 31, 40, 49, 57, 64, 70, 76, 82)


def build(seed=9):
    k = w.Kit(seed)
    mouth(k, "hair")
    def thick(a, t):  # fuller on the chin, under its three locks
        return 0.022 + (0.010 + 0.016 * w.smooth((34 - np.abs(a)) / 16)) * w.smooth((t - 0.4) / 0.2)

    shell(k, CHEEK, lambda a: UNDER(a) - 1.5 * w.smooth((50 - np.abs(a)) / 25), thick, (LIP_UP, LIP_LO, CORNER), COLS,
          (3, 5), "hair", rim=5.0)
    for s in (1, -1):
        def lay(pts, width, thick=0.024, role="hair", **kw):
            da, de = k.rand(-1.2, 1.2), k.rand(-2, 2)  # no two alike
            pts = [(s * (a + da), e + de * i / 2, h) for i, (a, e, h) in enumerate(pts)]
            tuft(k, pts, width * k.rand(0.94, 1.08), thick, role, **{"tip": 0.10, "arch": 1.6, **kw})
        # the jaw's edge in the dark, then the cheeks over it, all swept down and forward
        lay([(76, -4, -0.01), (62, -26, 0.024), (36, -43, 0.004)], 0.19, 0.022, "hairdark")
        lay([(77, 30, -0.02), (71, 4, 0.022), (52, -27, 0.016)], 0.15)
        lay([(68, 4, -0.02), (54, -17, 0.030), (25, -42, 0.018)], 0.20, n=6)
        lay([(47, -8, -0.02), (36, -24, 0.032), (13, -45, 0.020)], 0.19, n=6)
        lay([(62, -4, 0.0), (47, -22, 0.052), (26, -38, 0.030)], 0.065, 0.016, "hairlight", prof=3)
        # the chin: a wide lock from each corner of the mouth, gathered to the middle
        lay([(28, -10, -0.012), (17, -28, 0.026), (5, -46, 0.024)], 0.25, 0.020, n=7, root=0.5, arch=1.7)
        lay([(1, 3, -0.005), (9, 0.5, 0.020), (17, -6, 0.026), (22, -21, 0.022)], 0.080, 0.022, n=6)
    # and one over them down the middle
    tuft(k, [(1, -18.5, 0.006), (0, -30, 0.042), (-1.5, -47, 0.034)], 0.26, 0.022, n=7, root=0.75,
         tip=0.12, arch=3.4, belly=0.45)
    return k
