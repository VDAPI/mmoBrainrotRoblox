"""beard_goatee: hair on the chin alone: seven thin strands of uneven length combed down off the chin into short loose
ends, the middle one growing out of a narrow strip under the lip; no moustache, bare cheeks. Its sign: the small goat's
beard under a clean face."""
import wlosy as w
from zarost.beard_full import A, F, path, shell, tuft

# the strands across the chin: the root (x, z), the tip (x, y, z), the width, the height over the skin, the role; the later
# lie over the earlier
STRANDS = (((-0.138, -0.440), (-0.086, 0.402, -0.628), 0.100, 0.006, "hair"),
           ((0.143, -0.430), (0.094, 0.398, -0.608), 0.098, 0.006, "hair"),
           ((-0.040, -0.366), (-0.028, 0.440, -0.712), 0.104, 0.012, "hair"),
           ((0.056, -0.384), (0.052, 0.434, -0.692), 0.104, 0.012, "hair"),
           ((-0.090, -0.398), (-0.066, 0.426, -0.670), 0.100, 0.016, "hair"),
           ((0.102, -0.408), (0.080, 0.418, -0.642), 0.094, 0.015, "hair"))


def build(seed=6):
    k = w.Kit(seed)
    # close-cut hair under them, so no skin shows between the strands
    shell(k, {0: -31.5, 6: -33, 12: -36.5, 18: -40, 24: -44}, {0: -57, 24: -55}, {0: 0.020, 24: 0.020}, az=24, nt=12, ns=7,
          role="hair")
    # the beard's back, dark
    tuft(k, path([F(0.0, -0.50, 0.0), A(0.0, 0.40, -0.600), A(0.004, 0.405, -0.680)], 6), 0.21, 0.050, "hairdark", tip=0.1)
    for (x, z), tip, width, lift, role in STRANDS:
        xm = 0.45 * x + 0.55 * tip[0]
        tuft(k, path([F(0.96 * x, z, -0.026), F(x, 0.5 * z - 0.234, 0.0), F(0.90 * x + 0.1 * tip[0], -0.498, lift),
                      A(xm, tip[1] + 0.036 + lift, -0.585), A(*tip)], 10),
             width, 0.026, role, ridge=0.2 if x < 0 else -0.2, root=0.02, belly=0.6, tip=0.05, rise=0.6, arch=1.8)
    # the middle one: a narrow strip from under the lip, wide only on the chin
    tuft(k, path([F(0.006, -0.318, -0.024), F(0.000, -0.352, 0.004), F(-0.006, -0.420, 0.010), F(0.000, -0.490, 0.024),
                  A(0.012, 0.484, -0.590), A(0.006, 0.446, -0.744)], 13),
         0.094, 0.028, "hairlight", root=0.28, belly=0.62, tip=0.04, rise=0.6, arch=1.6)
    return k
