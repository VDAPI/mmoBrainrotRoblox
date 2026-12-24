"""beard_bushy ("Krzaczasta broda"): a wide wild beard to the collarbones, thick locks that stand off to the sides and
down in uneven tufts, a heavy moustache lost in it."""
import math

import wlosy as w
from wlosy import smooth

from zarost.beard_long import Beard, cheeks
from zarost._skorupa import mouth

OUTLINE = ((-0.20, 0.44, 0.06, 0.52), (-0.35, 0.47, 0.08, 0.57), (-0.50, 0.50, 0.12, 0.63), (-0.65, 0.46, 0.20, 0.655),
           (-0.80, 0.36, 0.30, 0.65), (-0.95, 0.24, 0.40, 0.63))


def build(seed=4):
    k = w.Kit(seed)
    mouth(k)
    b = Beard(k, OUTLINE, leave=(-0.22, -0.50))
    b.core(lambda a: -0.80 + 0.24 * smooth(abs(a) / 90) + 0.04 * math.cos(a * 0.25), thick=0.03, rows=5)
    lay = b.lay
    for s in (1, -1):
        def side(keys, *a, **kw):
            lay([(s * x, y, z) for x, y, z in keys], *a, **kw)
        # off the jaw to the side: the wild outline
        side([(78, -0.02, -0.01), (79, -0.18, 0.050), (81, -0.36, 0.085), (87, -0.56 - 0.04 * s, 0.16)], 0.26, 0.070, 6, tip=0.05)
        side([(70, -0.14, -0.01), (71, -0.32, 0.060), (74, -0.52, 0.080), (82, -0.76 - 0.04 * s, 0.12 + 0.02 * s)], 0.34, 0.080, 8, tip=0.05)
        side([(54, -0.20, 0.0), (55, -0.36, 0.060), (56, -0.58, 0.075), (58, -0.80 + 0.05 * s, 0.09)], 0.27, 0.075, 7, under=False)
        side([(33, -0.26, 0.0), (37, -0.40, 0.055), (40, -0.62, 0.080), (33, -0.82, 0.08), (45, -1.00 + 0.05 * s, 0.12)], 0.38,
             0.085, 9, tip=0.05)
        side([(84, -0.22, 0.0), (86, -0.38, 0.03), (90, -0.54, 0.05), (88, -0.66, 0.08)], 0.22, 0.05, 5, role="hairdark")
        # tufts over them
        side([(47, -0.30, 0.04), (49, -0.44, 0.110), (52, -0.58, 0.130), (62, -0.71, 0.20)], 0.15, 0.050, 6,
             role="hairlight" if s < 0 else "hair")
        side([(66, -0.24, 0.03), (68, -0.36, 0.105), (72, -0.46, 0.130), (80, -0.56, 0.22)], 0.13, 0.045, 6)
    cheeks(b, 0.045)
    # the chin
    lay([(11, -0.372, -0.01), (13, -0.48, 0.060), (20, -0.70, 0.085), (10, -0.86, 0.08), (24, -0.98, 0.10)], 0.27, 0.080, 8)
    lay([(-10, -0.372, -0.01), (-13, -0.48, 0.060), (-17, -0.68, 0.085), (-28, -0.84, 0.08), (-14, -1.12, 0.08)], 0.37, 0.085, 9, tip=0.05)
    lay([(1, -0.356, -0.02), (0, -0.415, 0.055), (4, -0.56, 0.130), (-5, -0.72, 0.130), (6, -0.93, 0.13)], 0.24, 0.055, 6,
        role="hairlight", root=0.5)
    for s in (1, -1):
        lay([(s * a, z, h) for a, z, h in ((0.5, -0.206, -0.012), (9, -0.212, 0.036), (19, -0.262, 0.060), (28, -0.365, 0.100),
                                           (36, -0.475, 0.125), (47, -0.545 - 0.02 * s, 0.19))], 0.150, 0.055, 9, root=0.42, under=False,
            belly=0.5, tip=0.06)
        # thin strays off the outline
        lay([(s * a, z, h) for a, z, h in ((58, -0.40, 0.09), (61, -0.56, 0.14), (56, -0.72, 0.14), (66, -0.90, 0.17))], 0.075,
            0.030, 5, top=3)
    return k
