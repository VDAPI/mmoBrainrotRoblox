"""beard_vandyke: a groomed moustache with waxed tips, a bare gap, a tuft under the lip and a narrow beard drawn to a
sharp point. Its sign: the point below and the two turned-up tips above."""
import wlosy as w
from zarost.beard_full import A, F, path, shell, tuft


def build(seed=8):
    k = w.Kit(seed)
    shell(k, {0: -38, 9: -40, 17: -44, 24: -50}, {0: -55, 24: -52}, {0: 0.018, 24: 0.012}, az=23, nt=8, ns=5)

    def lay(pts, width, thick, n=7, role="hair", **kw):
        tuft(k, path(pts, n), width, thick, role, **kw)
    # the tuft under the lip, joined to the beard
    lay([F(0.0, -0.318, -0.030), F(0.0, -0.372, 0.004), F(0.0, -0.425, 0.015), F(0.0, -0.480, 0.018)], 0.130, 0.017, 7,
        root=0.35, belly=0.6, tip=0.7, rise=0.7, prof=5)
    # the back of the point
    lay([F(0.0, -0.50, 0.0), A(0.0, 0.42, -0.61), A(0.0, 0.52, -0.78)], 0.19, 0.05, 6, "hairdark", tip=0.02)
    for s in (1, -1):
        # the sides sweep in to the point in one clean line
        lay([F(s * 0.140, -0.430, -0.012), F(s * 0.106, -0.490, 0.018), A(s * 0.060, 0.480, -0.610),
             A(s * 0.008, 0.540, -0.800)], 0.145, 0.050, 9, ridge=-0.2 * s, root=0.05, belly=0.5, tip=0.03, rise=0.6)
        lay([F(s * 0.085, -0.395, -0.012), F(s * 0.064, -0.460, 0.022), A(s * 0.034, 0.525, -0.600),
             A(s * 0.004, 0.555, -0.825)], 0.130, 0.050, 9, "hairlight" if s > 0 else "hair", ridge=-0.2 * s, root=0.05,
            belly=0.5, tip=0.03, rise=0.6)
        # the moustache: thin under the nose, full, then a tip turned up
        lay([F(s * 0.014, -0.208, 0.002), F(s * 0.075, -0.218, 0.026), F(s * 0.150, -0.252, 0.032),
             F(s * 0.215, -0.245, 0.045), F(s * 0.245, -0.195, 0.060)], 0.085, 0.034, 10, root=0.55, belly=0.32,
            tip=0.06, ridge=0.2 * s)
    # the middle lock, the longest
    lay([F(0.0, -0.400, 0.0), F(0.0, -0.460, 0.030), A(0.0, 0.545, -0.610), A(0.0, 0.565, -0.850)], 0.085, 0.050, 9,
        root=0.4, tip=0.02, rise=0.4)
    return k
