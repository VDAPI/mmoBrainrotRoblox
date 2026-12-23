"""beard_goatee: hair on the chin alone, one compact mass combed down into three short ends; no moustache, bare cheeks.
Its sign: the small goat's beard under a clean face."""
import numpy as np

import wlosy as w
from zarost.beard_full import A, F, outward, path, tuft

WIDE = 0.140  # half its width on the chin
# the lower edge: (across -1..1, x, z), its three ends and the notches between them
EDGE = ((-1.0, -0.100, -0.532), (-0.52, -0.058, -0.672), (-0.27, -0.032, -0.622), (0.02, 0.004, -0.742),
        (0.33, 0.037, -0.630), (0.56, 0.060, -0.695), (1.0, 0.100, -0.532))
# the strands' borders across it, uneven
GROOVES = (-1.0, -0.74, -0.40, -0.13, 0.20, 0.47, 0.78, 1.0)


def mass(k, n=9, relief=0.013):
    """One closed skin: columns of points from under the chin's skin down the front to the lower edge, and back up
    behind it. It crosses the skin at a flat angle all round, so no root shows."""
    ends = [e[0] for e in EDGE]
    u = np.unique(np.concatenate([np.linspace(a, b, 5) for a, b in zip(GROOVES, GROOVES[1:])]))
    g = np.searchsorted(GROOVES, u, side="right").clip(1, len(GROOVES) - 1)
    a, b = np.take(GROOVES, g - 1), np.take(GROOVES, g)
    ridge = np.sqrt(np.clip(np.sin(np.pi * (u - a) / (b - a)), 0, 1)) - 0.5
    rows, v = [], []
    for ui, ri, gi in zip(u, ridge, g):
        side = abs(ui) ** 3
        x, z0 = WIDE * ui, -0.372 - 0.070 * ui * ui - 0.010 * (gi % 2)
        zb, xb = np.interp(ui, ends, [e[2] for e in EDGE]), np.interp(ui, ends, [e[1] for e in EDGE])
        lift = 0.030 - 0.056 * abs(ui) ** 8
        end = np.array([xb, 0.508 - 0.085 * side - 0.01 * ui * ui, zb, lift])
        mid = np.array([x * 0.86, 0.528 - 0.050 * ui * ui - 0.070 * side, -0.565 + 0.033 * side, lift])
        P = path([F(x, z0, -0.032), F(x, z0 - 0.050, 0.35 * lift), F(x * 0.98, z0 - 0.095 + 0.02 * side, lift), mid, end], n)
        t = np.linspace(0, 1, n)
        P = P + outward(P) * (relief * ri * (1 - side) * np.sin(np.pi * np.clip(t * 0.86 + 0.10, 0, 1)) ** 0.6)[:, None]
        back = [P[-1] * (1 - s) + np.array([xb * 1.05, 0.40, -0.520]) * s - np.array([0, 0.012, 0]) * np.sin(np.pi * s)
                for s in (0.35, 0.7, 1.0)]
        rows.append(np.vstack([P, back]))
        v.append(np.concatenate([0.74 - 0.70 * t, [0.2, 0.4, 0.6]]))
    Q, m = np.array(rows), n + 3
    uv = np.stack([np.repeat(u[:, None] * 0.36, m, 1), np.array(v)], -1)
    c = len(u)
    faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(c - 1) for j in range(m - 1)]
    k.closed("hair", Q.reshape(-1, 3), uv.reshape(-1, 2), faces)


def build(seed=6):
    k = w.Kit(seed)
    mass(k)
    # one lit strand and a thin one lying on it
    for pts, width, thick, role in (
            ([F(0.040, -0.392, -0.024), F(0.042, -0.450, 0.027), A(0.034, 0.524, -0.570), A(0.014, 0.505, -0.690)],
             0.052, 0.016, "hairlight"),
            ([F(-0.062, -0.400, -0.024), F(-0.064, -0.455, 0.024), A(-0.056, 0.512, -0.565), A(-0.052, 0.490, -0.650)],
             0.040, 0.014, "hair")):
        tuft(k, path(pts, 7), width, thick, role, root=0.2, belly=0.5, tip=0.06, rise=0.5)
    return k
