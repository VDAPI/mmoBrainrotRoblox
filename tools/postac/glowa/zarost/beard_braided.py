"""beard_braided ("Broda z warkoczem"): a full beard drawn together under the chin into one thick braid down the chest,
held by a wide silver band, with a leather tie and a brush of loose hair at its end."""
import numpy as np

import wlosy as w
from fryzury.hair_braid import braid
from fryzury.hair_long import spline
from wlosy import V, smooth, unit

from .beard_forked import bulk, cheeks, layer, moustache, shell
from ._skorupa import mouth


def band(k, c, axis, radius, height, role="silver", n=10, deep=0.82, rims=True):
    """A metal band round a braid: a rolled rim on both ends, open inside; `deep` = flatter towards the chest."""
    a = unit(axis)
    s = unit(np.cross(a, V(0, 1, 0)))
    u = np.cross(a, s)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    prof = ((-0.5, 0.75), (-0.44, 1.12), (-0.24, 1.06), (0.24, 1.06), (0.44, 1.12), (0.5, 0.75)) \
        if rims else ((-0.5, 0.80), (-0.40, 1.0), (0.40, 1.0), (0.5, 0.80))
    v = np.concatenate([c + a * h * height + (np.cos(th)[:, None] * s + np.sin(th)[:, None] * u * deep) * radius * r
                        for h, r in prof])
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
         for j in range(len(prof) - 1) for i in range(n)]
    uv = np.stack([np.tile(th / 6.283, len(prof)), np.repeat(np.linspace(0.4, 0.6, len(prof)), n)], -1)
    k.closed(role, v, uv, f)


def plait(k, keys, width, turns, holds, tail, n=20, tn=5, role="hair", prof=4, deep=0.36, thick=0.42, hold=0.42):
    """A braid down the points `keys`, narrower to its end, drawn in at `holds` (0..1), and its loose end `tail` long.
    -> a function t -> (centre, axis, half width)."""
    C = spline(keys, n)
    t = np.linspace(0, 1, n)
    wd = width * (1 - 0.30 * smooth((t - 0.2) / 0.8))
    for h in holds:
        wd = wd * (1 - hold * np.exp(-((t - h) / 0.075) ** 2))
    braid(k, C, np.broadcast_to(V(0, 1, 0.15), C.shape), wd, turns, (role,) * 3, v=(0.62, 0.12), prof=prof, deep=deep,
          thick=thick)
    T = unit(np.gradient(C, axis=0))
    if tail:
        P = C[-1] + T[-1] * np.linspace(-0.03, tail, tn)[:, None]
        k.lock(P, width * 0.66, width * 0.26, tip=0.08, root=0.45, belly=0.45, role=role, up=V(0, 1, 0), flat=0.9, v=(0.5, 0.03))

    def at(q):
        return (np.array([np.interp(q, t, C[:, i]) for i in range(3)]), np.array([np.interp(q, t, T[:, i]) for i in range(3)]),
                float(np.interp(q, t, wd)) / 2)
    return at


def build(seed=4):
    k = w.Kit(seed)
    mouth(k)
    shell(k, bulk, n=17)
    for s in (1, -1):
        lay = layer(k, s)
        cheeks(k, lay, s, ([(0.285, 0.410, -0.52), (0.185, 0.510, -0.63), (0.085, 0.585, -0.74), (0.045, 0.630, -0.83)],
                           [(0.215, 0.540, -0.54), (0.125, 0.610, -0.64), (0.055, 0.650, -0.75), (0.030, 0.665, -0.83)],
                           [(0.140, 0.605, -0.52), (0.075, 0.660, -0.63), (0.028, 0.695, -0.74), (0.015, 0.690, -0.83)]),
               lit=1, back=[(0.245, 0.340, -0.56), (0.140, 0.455, -0.68), (0.055, 0.590, -0.83)])
    # the chin's own lock
    layer(k, 1)([(0, -0.370, -0.02), (0, -0.44, 0.065)], [(0.0, 0.640, -0.56), (0.0, 0.690, -0.66), (0.0, 0.700, -0.755),
                (0.0, 0.660, -0.82)], 0.18, 0.045, n=9, tip=0.3)
    at = plait(k, [V(0, 0.620, -0.75), V(0, 0.690, -0.85), V(0.004, 0.755, -0.97), V(0, 0.785, -1.10), V(-0.004, 0.785, -1.23)],
               0.33, 1.7, (0.08, 1.0), 0.19, hold=0.50)
    c, a, r = at(0.10)
    band(k, c, a, 0.138, 0.125)
    c, a, r = at(0.985)
    band(k, c, a, 0.088, 0.075, "leather", 8, rims=False)
    moustache(k, [(0.3, -0.214, 0.004), (6, -0.209, 0.024), (13, -0.232, 0.032), (20, -0.29, 0.045), (28, -0.35, 0.060),
                  (35, -0.37, 0.085)], [], width=0.110, thick=0.038, n=9)
    return k
