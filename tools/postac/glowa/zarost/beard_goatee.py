"""beard_goatee: hair on the chin alone, a short shaggy lock hanging off it with a flick to the front; no moustache,
bare cheeks. Its sign: the small tufted hook under a clean face."""
import wlosy as w
from zarost.beard_full import A, F, path, shell, tuft


def build(seed=6):
    k = w.Kit(seed)
    shell(k, {0: -38, 10: -40, 18: -45, 26: -51}, {0: -55, 26: -53}, {0: 0.018, 26: 0.012}, az=25, nt=8, ns=5)

    def lay(pts, width, thick, n=7, role="hair", **kw):
        tuft(k, path(pts, n), width, thick, role, **kw)
    # behind, dark: the lock's depth
    lay([F(0.0, -0.50, 0.0), A(0.0, 0.41, -0.60), A(0.01, 0.43, -0.685)], 0.19, 0.06, 5, "hairdark", tip=0.2)
    for s in (1, -1):
        # the chin's corners: flat on the skin, gathered to the middle, short
        lay([F(s * 0.158, -0.445 - 0.012 * s, -0.012), F(s * 0.130, -0.490, 0.018), A(s * 0.082, 0.440, -0.585),
             A(s * 0.050, 0.455, -0.650 - 0.018 * s)], 0.13, 0.045, 8, ridge=-0.3 * s, root=0.05, belly=0.58, rise=0.6)
        lay([F(s * 0.105, -0.395 + 0.010 * s, -0.012), F(s * 0.095, -0.455, 0.018), A(s * 0.066, 0.500, -0.575),
             A(s * 0.036 + 0.008, 0.510, -0.690 + 0.022 * s)], 0.135, 0.045, 8, ridge=-0.3 * s, root=0.05, belly=0.55, rise=0.6)
    # the front locks, over them, flicked forward and aside
    lay([F(-0.040, -0.385, -0.012), F(-0.034, -0.455, 0.028), A(-0.024, 0.535, -0.585), A(-0.022, 0.545, -0.690)],
        0.125, 0.045, 8, root=0.05, belly=0.55, rise=0.6)
    lay([F(0.028, -0.375, -0.012), F(0.026, -0.450, 0.034), A(0.018, 0.550, -0.590), A(0.018, 0.555, -0.670),
         A(0.065, 0.605, -0.722)], 0.125, 0.048, 10, "hairlight", root=0.05, belly=0.55, rise=0.6)
    # loose hairs at its upper edge
    lay([F(-0.072, -0.372, -0.010), F(-0.066, -0.430, 0.020), A(-0.060, 0.525, -0.560)], 0.050, 0.020, 5, root=0.1)
    lay([F(0.066, -0.360, -0.010), F(0.058, -0.425, 0.024), A(0.050, 0.545, -0.570)], 0.050, 0.020, 5, root=0.1)
    return k
