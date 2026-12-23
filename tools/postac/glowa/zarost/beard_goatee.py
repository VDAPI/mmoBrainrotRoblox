"""beard_goatee: hair on the chin alone, one compact mass combed down into three short ends; no moustache, bare cheeks.
Its sign: the small goat's beard under a clean face."""
import numpy as np

import wlosy as w
from zarost.beard_full import A, F, outward, path, tuft

WIDE = 0.176  # half its width: round the chin to the jaw's bar
# the lower edge: (across -1..1, x, z), its three ends and the notches between them
EDGE = ((-1.0, -0.150, -0.512), (-0.70, -0.098, -0.590), (-0.46, -0.058, -0.676), (-0.25, -0.032, -0.634),
        (0.03, 0.004, -0.738), (0.30, 0.037, -0.640), (0.52, 0.062, -0.698), (0.74, 0.104, -0.588), (1.0, 0.150, -0.512))
# the strands' borders across it, uneven, and where each strand's tip lies under the lip
GROOVES = (-1.0, -0.66, -0.24, 0.12, 0.60, 1.0)
TOPS = (-0.408, -0.354, -0.324, -0.366, -0.418)


def mass(k, n=9, relief=0.013):
    """One closed skin: columns of points from under the chin's skin down the front to the lower edge, and back up
    behind it. It crosses the skin at a flat angle all round, so no root shows; its top ends strand by strand."""
    ends = [e[0] for e in EDGE]
    u = np.unique(np.concatenate([np.linspace(a, b, 7) for a, b in zip(GROOVES, GROOVES[1:])]))
    g = np.searchsorted(GROOVES, u, side="right").clip(1, len(GROOVES) - 1)
    a, b = np.take(GROOVES, g - 1), np.take(GROOVES, g)
    ridge = np.sqrt(np.clip(np.sin(np.pi * (u - a) / (b - a)), 0, 1)) - 0.5
    # the notch between two tips reaches a little under the lower of them
    notch = np.array([-0.478, *(np.minimum(TOPS[1:], TOPS[:-1]) - 0.010), -0.478])
    base = np.interp(u, GROOVES, notch)
    # a tip leans to the middle of the chin
    s = (u - a) / (b - a)
    s = np.where(u < 0, s, 1 - s)
    top = base + (np.take(TOPS, g - 1) - base) * np.sin(np.pi * s ** 1.5) ** 1.2
    rows, v = [], []
    for ui, ri, z0 in zip(u, ridge, top):
        side = abs(ui) ** 3
        x = WIDE * ui
        zb, xb = np.interp(ui, ends, [e[2] for e in EDGE]), np.interp(ui, ends, [e[1] for e in EDGE])
        lift = 0.030 - 0.052 * abs(ui) ** 5
        end = np.array([xb, 0.478 - 0.030 * ui * ui - 0.090 * side, zb, lift])
        mid = np.array([x * 0.90, 0.506 - 0.045 * ui * ui - 0.085 * side, -0.560 + 0.050 * side, lift])
        chin = -0.462 - 0.012 * side
        P = path([F(x, z0, -0.032), F(x, z0 + 0.36 * (chin - z0), 0.5 * lift), F(x * 0.98, chin, lift), mid, end], n)
        t = np.linspace(0, 1, n)
        P = P + outward(P) * (relief * ri * (1 - side) * np.sin(np.pi * np.clip(t * 0.86 + 0.10, 0, 1)) ** 0.6)[:, None]
        back = [P[-1] * (1 - s) + np.array([xb * 1.05, 0.36, -0.520]) * s - np.array([0, 0.012, 0]) * np.sin(np.pi * s)
                for s in (0.35, 0.7, 1.0)]
        rows.append(np.vstack([P, back]))
        v.append(np.concatenate([0.74 - 0.70 * t, [0.2, 0.4, 0.6]]))
    Q, m = np.array(rows), n + 3
    uv = np.stack([np.repeat(u[:, None] * 0.44, m, 1), np.array(v)], -1)
    c = len(u)
    faces = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(c - 1) for j in range(m - 1)]
    k.closed("hair", Q.reshape(-1, 3), uv.reshape(-1, 2), faces)


def build(seed=6):
    k = w.Kit(seed)
    mass(k)
    # strands lying on it: over the notches at the top, and one a side out of the jaw's bar, so the chin is held all round
    for pts, width, thick, role in (
            ([F(0.050, -0.338, -0.030), F(0.050, -0.415, 0.024), A(0.036, 0.508, -0.565), A(0.012, 0.478, -0.700)],
             0.066, 0.016, "hairlight"),
            ([F(-0.050, -0.352, -0.030), F(-0.060, -0.405, 0.024), A(-0.056, 0.498, -0.560), A(-0.050, 0.462, -0.655)],
             0.056, 0.014, "hair"),
            ([F(-0.214, -0.452, -0.028), F(-0.180, -0.472, 0.004), F(-0.140, -0.502, 0.024), A(-0.080, 0.440, -0.600)],
             0.085, 0.018, "hair"),
            ([F(0.206, -0.460, -0.028), F(0.174, -0.478, 0.004), F(0.134, -0.504, 0.024), A(0.082, 0.440, -0.606)],
             0.080, 0.018, "hair")):
        tuft(k, path(pts, 8), width, thick, role, root=0.2, belly=0.5, tip=0.06, rise=0.5)
    return k
