"""beard_chinstrap: a close-cut band along the jaw from ear to ear, a thin line before the ear, broad and flat on the chin;
the cheeks and the lip bare. Short wisps break both its edges, so it is hair and not a strap."""
import numpy as np

import wlosy as w
from zarost._skorupa import ribbon, tuft

# (azimuth, elevation, half the width in studs), from the ear to the chin
BAND = ((74, 30, 0.034), (74, 23, 0.050), (75, 13, 0.050), (71, -4, 0.056), (59, -22, 0.070), (42, -31.5, 0.082),
        (22, -35.5, 0.094), (0, -35, 0.108))


def build(seed=7):
    k = w.Kit(seed)
    # half as thick before the ear and lying on the skin where it goes up under the hairline
    end = np.abs(np.linspace(-1, 1, 33))
    flat = 1 - 0.5 * w.smooth((end - 0.55) / 0.15) - 0.45 * w.smooth((end - 0.78) / 0.10)
    ribbon(k, BAND, flat[:, None] * np.array([0, 0.004, 0.012, 0.020, 0.014, 0]), n=33)
    for s in (1, -1):
        def wisp(pts, width, thick=0.009, role="hair", n=5, **kw):
            pts = [(s * (a + k.rand(-0.8, 0.8)), e + k.rand(-0.8, 0.8), h) for a, e, h in pts]
            tuft(k, pts, width * k.rand(0.9, 1.1), thick, role, n=n, prof=3, **{"tip": 0.08, "arch": 1.2, **kw})
        # before the ear the line breaks: two wisps forward onto the cheek, two back to the jaw's corner
        wisp([(75, 23, -0.008), (79, 9, 0.007), (79, -9, -0.006)], 0.055, 0.008, tip=0.06)
        wisp([(76, 18, -0.004), (69, 4, 0.012), (57, -6, -0.004)], 0.066, 0.009, tip=0.06)
        wisp([(75, 6, 0.002), (65, -9, 0.014), (47, -18, -0.004)], 0.076, 0.010, tip=0.06)
        wisp([(74, 10, 0.004), (77.5, -11, 0.010), (73, -35, -0.004)], 0.076, 0.010, tip=0.06)
        # over the upper edge: rooted in the bare cheek, laid into the band
        wisp([(55, -19, -0.01), (45, -28, 0.017), (30, -34, 0.010)], 0.070)
        wisp([(35, -28, -0.01), (22, -31, 0.014), (8, -33, 0.008)], 0.070)
        # over the lower edge: out of the band, the tips free on the skin
        wisp([(75, -6, -0.004), (69, -23, 0.012), (52, -41, -0.004)], 0.075)
        wisp([(63, -20, -0.006), (47, -36, 0.012), (31, -45, -0.004)], 0.075)
        wisp([(38, -34, -0.004), (22, -41, 0.015), (6, -45, -0.004)], 0.080)
    return k
