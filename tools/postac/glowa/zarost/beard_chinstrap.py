"""beard_chinstrap: a close-cut band along the jaw from ear to ear, a thin line before the ear, broad and flat on the chin;
the cheeks and the lip bare. Short wisps break both its edges, so it is hair and not a strap."""
import wlosy as w
from zarost._skorupa import ribbon, tuft

# (azimuth, elevation, half the width in studs), from the ear to the chin
BAND = ((77, 34, 0.040), (75, 16, 0.048), (71, -4, 0.056), (59, -22, 0.070), (42, -31.5, 0.082), (22, -35.5, 0.094),
        (0, -35, 0.108))


def build(seed=7):
    k = w.Kit(seed)
    ribbon(k, BAND, (0, 0.004, 0.012, 0.020, 0.014, 0))
    for s in (1, -1):
        def wisp(pts, width, thick=0.013, role="hair", n=5, **kw):
            pts = [(s * (a + k.rand(-0.8, 0.8)), e + k.rand(-0.8, 0.8), h) for a, e, h in pts]
            tuft(k, pts, width * k.rand(0.9, 1.1), thick, role, n=n, prof=3, **{"tip": 0.14, "arch": 1.2, **kw})
        # over the upper edge: rooted in the bare cheek, laid into the band
        wisp([(68, 9, -0.01), (65, -8, 0.022), (56, -24, 0.018)], 0.060)
        wisp([(55, -19, -0.01), (45, -28, 0.024), (32, -34, 0.018)], 0.070, role="hairlight")
        wisp([(33, -25, -0.01), (22, -30, 0.014), (10, -33, 0.008)], 0.080)
        # over the lower edge: out of the band, the tips free on the skin
        wisp([(77, 4, 0.012), (73, -14, 0.024), (65, -29, 0.002)], 0.070)
        wisp([(60, -23, 0.008), (47, -36, 0.016), (33, -45, -0.004)], 0.085, role="hairdark")
        wisp([(34, -36, 0.004), (21, -42, 0.012), (8, -45, -0.004)], 0.090)
    return k
