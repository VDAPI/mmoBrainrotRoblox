"""beard_chinstrap: a close-cut band along the jaw from ear to ear, a thin line before the ear, broad and flat on the chin;
the cheeks and the lip bare. Short wisps break both its edges all the way round, so it is hair and not a strap."""
import numpy as np

import wlosy as w
from zarost._skorupa import ribbon, tuft

# (azimuth, elevation, half the width in studs), from the ear to the chin
BAND = ((74, 30, 0.034), (74, 23, 0.050), (75, 13, 0.050), (71, -4, 0.054), (59, -22, 0.064), (42, -32, 0.072),
        (22, -36.5, 0.086), (0, -36.5, 0.096))


def build(seed=7):
    k = w.Kit(seed)
    # half as thick before the ear and lying on the skin where it goes up under the hairline
    end = np.abs(np.linspace(-1, 1, 33))
    flat = 1 - 0.5 * w.smooth((end - 0.55) / 0.15) - 0.45 * w.smooth((end - 0.78) / 0.10)
    ribbon(k, BAND, flat[:, None] * np.array([0, 0.004, 0.010, 0.016, 0.012, 0]), n=33)

    def wisp(s, pts, width, thick=0.009, role="hair", n=5, **kw):
        pts = [(s * (a + k.rand(-0.8, 0.8)), e + k.rand(-0.8, 0.8), h) for a, e, h in pts]
        tuft(k, pts, width * k.rand(0.9, 1.1), thick, role, n=n, prof=3, **{"tip": 0.08, "arch": 1.2, **kw})
    for s in (1, -1):
        # before the ear the line breaks: wisps forward onto the cheek, and back to the jaw's corner
        wisp(s, [(75, 22, -0.008), (78, 11, 0.007), (78, -3, -0.006)], 0.040, 0.007, tip=0.06)
        wisp(s, [(76, 17, -0.004), (71, 7, 0.011), (65, -3, -0.004)], 0.042, 0.008, tip=0.06)
        wisp(s, [(74, 7, 0.002), (67, -4, 0.013), (54.5, -13, -0.004)], 0.052, 0.009, tip=0.06)
        wisp(s, [(70, -5, 0.002), (61, -15, 0.014), (49, -23, -0.004)], 0.046, 0.009, tip=0.06)
        wisp(s, [(75, 8, 0.004), (77, -7, 0.010), (73, -24, -0.004)], 0.050, 0.009, tip=0.06)
        # over the lower edge: out of the band, the tips free on the skin
        wisp(s, [(74, -9, -0.004), (69, -22, 0.011), (57, -36, -0.004)], 0.050)
        wisp(s, [(64, -22, -0.004), (54, -34, 0.011), (40, -43, -0.004)], 0.050)
        wisp(s, [(49, -32, -0.004), (37, -40, 0.012), (22, -47, -0.004)], 0.054)
        wisp(s, [(30, -38, -0.004), (18, -43, 0.012), (3, -47, -0.004)], 0.060)
    # the chin's upper edge: short hairs out of the bare skin over it, along the jaw at the sides and turning down to the
    # middle, each lapping over the one before it, no two of a height; their tips end in the band
    for s, a, e, da, de, width in ((1, 55, -21.5, 21, -8, 0.060), (-1, 53, -22, 20, -8, 0.058),
                                   (1, 44, -24.5, 20, -9, 0.064), (-1, 42, -25, 19, -9, 0.062),
                                   (1, 34, -24.5, 17, -12, 0.068), (-1, 32, -26, 16, -11, 0.068),
                                   (1, 25.5, -26, 12, -13, 0.074), (-1, 24, -24.5, 12, -15, 0.076),
                                   (-1, 15.5, -26, 7, -14, 0.080), (1, 17, -24, 8, -16, 0.080),
                                   (1, 8.5, -25.5, 4, -15, 0.078), (-1, 6.5, -23.5, 4, -17, 0.082),
                                   (1, 0.5, -24.5, 0, -16, 0.074)):
        wisp(s, [(a, e, -0.014), (a - 0.45 * da, e + 0.5 * de, 0.014), (a - da, e + de, 0.004)], width, 0.009,
             root=0.05, belly=0.5, arch=1.6)
    return k
