"""beard_goatee: hair on the chin alone: seven thin strands of uneven length combed down off the chin into short loose
ends, and over them a narrow strip from under the lip; no moustache, bare cheeks. Its sign: the small goat's beard under
a clean face."""
import wlosy as w
from zarost.beard_full import A, F, path, shell, tuft

# the strands across the chin: the root (x, z), the tip (x, y, z), the width, the height over the skin; the roots
# climb to the middle, no two of a height, and the later lie over the earlier
STRANDS = (((-0.106, -0.470), (-0.056, 0.410, -0.610), 0.070, 0.002),
           ((0.104, -0.460), (0.062, 0.408, -0.594), 0.068, 0.002),
           ((-0.026, -0.350), (-0.018, 0.440, -0.712), 0.080, 0.012),
           ((0.040, -0.372), (0.036, 0.434, -0.694), 0.080, 0.012),
           ((-0.076, -0.430), (-0.044, 0.426, -0.664), 0.076, 0.010),
           ((0.078, -0.408), (0.056, 0.420, -0.642), 0.074, 0.010),
           ((-0.050, -0.390), (-0.032, 0.442, -0.690), 0.070, 0.018))


def build(seed=6):
    k = w.Kit(seed)
    # close-cut hair under them, so no skin shows between the strands
    shell(k, {0: -31.5, 6: -35.5, 12: -40, 18: -44.5, 24: -48}, {0: -56, 12: -55, 22: -51},
          {0: 0.018, 24: 0.014}, az=22, nt=12, ns=7, role="hair")
    # the beard's back, dark
    tuft(k, path([F(0.0, -0.50, 0.0), A(0.0, 0.40, -0.600), A(0.004, 0.405, -0.680)], 6), 0.150, 0.050, "hairdark",
         tip=0.1)
    for (x, z), tip, width, lift in STRANDS:
        xm = 0.45 * x + 0.55 * tip[0]
        tuft(k, path([F(0.98 * x, z, -0.030), F(x, 0.5 * z - 0.240, 0.000), F(0.90 * x + 0.1 * tip[0], -0.498, lift),
                      A(xm, tip[1] + 0.036 + lift, -0.585), A(*tip)], 10),
             width, 0.026, "hair", ridge=0.2 if x < 0 else -0.2, root=0.02, belly=0.72, tip=0.05, rise=0.7, arch=1.8)
    # the middle one: a narrow strip from under the lip, wide only on the chin
    tuft(k, path([F(0.004, -0.308, -0.015), F(0.000, -0.350, 0.000), F(-0.004, -0.420, 0.008), F(0.004, -0.490, 0.024),
                  A(0.014, 0.484, -0.590), A(0.008, 0.446, -0.744)], 13),
         0.088, 0.028, "hairlight", root=0.10, belly=0.68, tip=0.04, rise=0.6, arch=1.6)
    return k
