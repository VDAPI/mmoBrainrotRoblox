"""beard_chinstrap: a close-cut band along the jaw from ear to ear, a thin line before the ear, broad and flat on the
chin; the cheeks and the lip bare. Short wisps break both its edges all the way round, so it is hair and not a strap."""
import numpy as np

import wlosy as w
from zarost._skorupa import ribbon, tuft

# (azimuth, elevation, half the width in studs), from the ear to the chin
BAND = ((74, 30, 0.034), (74, 23, 0.050), (75, 13, 0.050), (71, -4, 0.054), (59, -22, 0.064), (42, -32, 0.072),
        (22, -36.5, 0.086), (0, -36.5, 0.096))


def build(seed=7):
    k = w.Kit(seed)
    # half as thick before the ear and lying on the skin where it goes up under the hairline
    end = np.abs(np.linspace(-1, 1, 31))
    flat = 1 - 0.5 * w.smooth((end - 0.55) / 0.15) - 0.45 * w.smooth((end - 0.78) / 0.10)
    ribbon(k, BAND, flat[:, None] * np.array([0, 0.004, 0.010, 0.016, 0.012, 0]), n=31)

    def wisp(s, pts, width, thick=0.009, role="hair", n=5, **kw):
        pts = [(s * (a + k.rand(-0.8, 0.8)), e + k.rand(-0.8, 0.8), h) for a, e, h in pts]
        tuft(k, pts, width * k.rand(0.9, 1.1), thick, role, n=n, prof=3, **{"tip": 0.08, "arch": 1.2, **kw})
    for s in (1, -1):
        # before the ear the line breaks: wisps forward onto the cheek, and back to the jaw's corner
        wisp(s, [(75, 22, -0.008), (78, 11, 0.007), (78, -3, -0.006)], 0.034, 0.007, tip=0.06)
        wisp(s, [(76, 17, -0.004), (71, 7, 0.011), (65, -3, -0.004)], 0.036, 0.008, tip=0.06)
        wisp(s, [(74, 7, 0.002), (67, -4, 0.013), (56, -12, -0.004)], 0.043, 0.009, tip=0.06)
        wisp(s, [(70, -5, 0.002), (61, -15, 0.014), (50, -22.5, -0.004)], 0.040, 0.009, tip=0.06)
        wisp(s, [(75, 4, 0.004), (77, -8, 0.010), (73, -21, -0.004)], 0.040, 0.009, tip=0.06)
        # over the lower edge: out of the band, the tips free on the skin
        wisp(s, [(74, -9, -0.004), (69, -22, 0.011), (57, -36, -0.004)], 0.050)
        wisp(s, [(64, -22, -0.004), (54, -34, 0.011), (40, -43, -0.004)], 0.050)
        wisp(s, [(49, -32, -0.004), (37, -40, 0.012), (22, -47, -0.004)], 0.054)
        wisp(s, [(30, -38, -0.004), (18, -43, 0.012), (3, -47, -0.004)], 0.060)
    # the chin's upper edge: short pointed hairs out of the bare skin over it, combed along the jaw to the middle, each
    # lapping over the one before it, no two of a height; their tips end in the band
    for s, a, e, da, de, width in ((1, 56, -22, 21, -8, 0.050), (-1, 54, -22.5, 20, -8, 0.050),
                                   (1, 46, -25, 20, -8, 0.052), (-1, 44, -24, 20, -10, 0.052),
                                   (1, 37, -25, 19, -10, 0.054), (-1, 35, -27, 18, -9, 0.054),
                                   (1, 29, -28, 17, -9, 0.054), (-1, 27, -25.5, 17, -12, 0.056),
                                   (1, 21.5, -25, 15, -13, 0.056), (-1, 19, -28, 14, -10, 0.056),
                                   (1, 14.5, -27.5, 12, -11, 0.056), (-1, 11, -25, 11, -14, 0.056),
                                   (1, 8.5, -25.5, 9, -14, 0.056), (-1, 4.5, -28, 6, -11, 0.054),
                                   (1, 2, -26, 3, -13, 0.054)):
        wisp(s, [(a, e, -0.004), (a - 0.45 * da, e + 0.5 * de, 0.014), (a - da, e + de, 0.004)], width, 0.010,
             root=0.03, belly=0.65, arch=1.6)
    return k
