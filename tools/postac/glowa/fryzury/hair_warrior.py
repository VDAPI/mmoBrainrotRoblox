"""hair_warrior ("Warkocz wojownika"): shaved sides, a wide mane from the forehead over the crown to a heavy braid down
the back in silver rings, a thin braid along each edge of the shave."""
import math

import numpy as np

import wlosy as w
from wlosy import V

FRONT, BACK = 37.0, 181.0  # the mane's arc over the head in the middle plane (deg from the face's axis)
WIDTH = ((0, 0.20), (0.18, 0.25), (0.45, 0.28), (0.70, 0.22), (0.88, 0.13), (1, 0.075))  # half width along it, studs
RISE = ((0, 0.0), (0.10, 0.070), (0.28, 0.077), (0.55, 0.066), (0.82, 0.042), (1, 0.075))  # height over the scalp


# deep temples and a peak in the middle; short at the ears and the nape
LINE = w.Hairline({0: 0.312, 12: 0.350, 28: 0.395, 46: 0.335, 60: 0.19, 72: 0.00, 78: -0.03, 86: 0.04, 96: 0.13, 112: 0.10,
                   124: -0.14, 150: -0.29, 180: -0.33})


def curve(table, s):
    a = np.array(table, float)
    return np.interp(s, a[:, 0], a[:, 1])


def mane(s, q, lift):
    """Points of the mane: s 0 = the forehead .. 1 = the first ring, q -1..1 across it (+1 = +X)."""
    s, q, lift = np.broadcast_arrays(*(np.asarray(i, float) for i in (s, q, lift)))
    e, f = np.radians(FRONT + (BACK - FRONT) * s), q * curve(WIDTH, s) / 0.56
    D = np.stack([np.sin(f), np.cos(f) * np.cos(e), np.cos(f) * np.sin(e)], -1)
    P = w.HEAD.shoot(np.zeros_like(D), D)
    return P + w.HEAD.normal(P, 0.05) * lift[..., None]


def shave(k):
    """The stubble: a skin-tight cap that thins out to a soft uneven edge, its grain wide and faint; left out where
    the mane hides it."""
    def line(az):  # short uneven steps at the temples and round the nape, none in the middle of the forehead
        a = np.asarray(az, float)
        n = 0.45 * np.sin(11 * a + 0.7) + 0.40 * np.sin(17 * a + 2.1) + 0.35 * np.sin(23 * a)
        return LINE(a) + 0.020 * n * w.smooth((np.abs(a) - 0.35) / 0.4)

    k.cap(line, top=0.019, edge=0.007, band=0.12, role="hairdark", nt=48, ns=10, uk=4)
    p = k.parts["hairdark"]
    v, uv = p[0][0], p[2][0]
    uv[:, 0] += 0.8 * uv[:, 1]
    uv[:, 1] = 0.80 + 0.12 * uv[:, 1]  # the texture's root end: next to no light strands
    e = np.degrees(np.arctan2(v[:, 2], v[:, 1])) % 360
    s = (e - FRONT) / (BACK - FRONT)
    hidden = (s > 0.08) & (s < 0.95) & (np.abs(v[:, 0]) < 0.80 * curve(WIDTH, s))
    p[3] = [f for f in p[3] if not all(hidden[i] for i in f)]


def thin_braid(k, C, width, thick, turns):
    """Three crossing strands lying on the head along C, growing out of the scalp."""
    n = len(C)
    t = np.linspace(0, 1, n)
    T = w.unit(np.gradient(C, axis=0))
    U = w.HEAD.normal(C, 0.05)
    S = np.cross(T, U)
    g = (0.45 + 0.55 * w.smooth(t / 0.18))[:, None] * width
    for i in range(3):
        a = 2 * math.pi * (t * turns + i / 3)
        k.lock(C + S * np.sin(a)[:, None] * g * 0.30 + U * np.sin(2 * a)[:, None] * g * 0.13, width * 0.62, thick,
               tip=0.8, root=0.4, belly=0.2, prof=3, flat=0.4)


def cuff(k, c, axis, radius, height, role="silver", n=12):
    """A metal ring with raised rims."""
    a = w.unit(axis)
    s = w.unit(np.cross(a, V(0, 1, 0.2)))
    u = np.cross(a, s)
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    prof = ((-0.5, 0.75), (-0.5, 1.10), (-0.27, 1.10), (-0.20, 0.97), (0.20, 0.97), (0.27, 1.10), (0.5, 1.10), (0.5, 0.75))
    v = np.concatenate([c + a * h * height + (np.cos(th)[:, None] * s + np.sin(th)[:, None] * u) * radius * r
                        for h, r in prof])
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(len(prof) - 1) for i in range(n)]
    uv = np.stack([np.tile(th / 6.283, len(prof)), np.repeat(np.linspace(0.4, 0.6, len(prof)), n)], -1)
    k.closed(role, v, uv, faces)


def heavy_braid(k, path, width=0.31, turns=2.75, rings=(0.0, 0.50, 0.90)):
    """The main braid: full between the rings, drawn in where a ring holds it, a tuft at the end."""
    n = 20
    x = np.linspace(0, len(path) - 1, n)
    C = np.stack([np.interp(x, np.arange(len(path)), path[:, i]) for i in range(3)], -1)
    t = np.linspace(0, 1, n)
    T = w.unit(np.gradient(C, axis=0))
    U = w.unit(V(0, -1, 0) - T * (T @ V(0, -1, 0))[:, None])
    S = np.cross(T, U)
    slim = 1 - 0.42 * w.smooth((t - 0.2) / 0.8)
    hold = np.max([np.exp(-((t - r) / 0.055) ** 2) for r in rings], 0)
    amp = (width / 2 * slim * (1 - 0.70 * hold))[:, None]
    for i in range(3):
        a = 2 * math.pi * (t * turns + i / 3)
        k.lock(C + S * np.sin(a)[:, None] * amp * 0.62 + U * np.sin(2 * a)[:, None] * amp * 0.34, width * 0.60,
               width * 0.40, tip=0.55, root=0.8, belly=0.25, flat=0.8)
    end = C[-1] + T[-1] * np.linspace(-0.12, 0.24, 6)[:, None]
    k.lock(end, width * 0.62, width * 0.34, tip=0.12, root=0.6, belly=0.5, flat=0.9)
    for r, rad, h in zip(rings, (0.140, 0.154, 0.124), (0.13, 0.12, 0.09)):
        c = np.array([np.interp(r, t, C[:, i]) for i in range(3)])
        cuff(k, c, np.array([np.interp(r, t, T[:, i]) for i in range(3)]), rad, h)


def strand(k, s0, s1, q0, q1, width, thick, over=0.0, role="hair", n=9, tip=0.35, root=0.6, belly=0.4,
           prof=5):
    """A lock combed back along the mane, its root in the scalp, `over` studs above the mane's own height."""
    t = np.linspace(0, 1, n)
    s, q = s0 + (s1 - s0) * t, q0 + (q1 - q0) * w.smooth(t)
    dome = 1 - 0.62 * np.abs(q) ** 2.2
    h = (curve(RISE, s) * dome + over) * w.smooth(t / 0.22) - 0.012 * (1 - w.smooth(t / 0.15))
    k.lock(mane(s, q, h), width, thick, tip=tip, root=root, belly=belly, role=role, prof=prof)


def build(seed=11):
    k = w.Kit(seed)
    # the shave
    shave(k)
    # the mane's dark under layer, wide and flat
    for q in (-0.66, 0.0, 0.66):
        strand(k, 0.05 + 0.05 * abs(q), 1.0, q, q * 0.95, 0.30, 0.05, -0.045, "hairdark", n=7, root=0.8, prof=3)
    # large locks from the forehead to the ring
    for q, s0, wd, role in ((-0.78, 0.085, 0.21, "hair"), (0.80, 0.075, 0.22, "hair"), (-0.40, 0.030, 0.25, "hair"),
                            (0.45, 0.018, 0.23, "hair"), (0.03, -0.012, 0.27, "hair")):
        strand(k, s0, 1.0, q, q * 0.9, wd, 0.055, -0.01 + 0.01 * (abs(q) < 0.1), role, n=9, root=0.14, belly=0.3)
    # middle ones over them, started at different places
    for q, q1, s0, s1, wd, role in ((-0.22, -0.5, 0.05, 0.72, 0.13, "hairlight"), (0.26, 0.15, 0.10, 0.90, 0.14, "hair"),
                                    (-0.60, -0.3, 0.22, 0.98, 0.14, "hair"), (0.62, 0.55, 0.16, 0.80, 0.12, "hairlight"),
                                    (0.02, -0.1, 0.36, 1.00, 0.15, "hair"), (0.40, 0.2, 0.45, 1.00, 0.12, "hair"),
                                    (-0.30, -0.1, 0.50, 1.00, 0.10, "hairlight")):
        strand(k, s0, s1, q, q1, wd, 0.045, 0.012, role, n=7, tip=0.15)
    # thin strays
    for q, q1, s0, s1 in ((-0.95, -0.9, 0.06, 0.6), (0.98, 0.9, 0.10, 0.62), (0.15, 0.4, 0.02, 0.5)):
        strand(k, s0, s1, q, q1, 0.055, 0.028, 0.012, "hair", n=6, tip=0.1, prof=3)
    # the braids along the shave's edges
    for side in (1, -1):
        s = np.linspace(0.075, 1.0, 25)
        q = side * (1.0 + 0.062 / curve(WIDTH, s) * (1 - w.smooth((s - 0.72) / 0.28)))
        lift = -0.012 + 0.050 * w.smooth(s / 0.20) + 0.045 * w.smooth((s - 0.82) / 0.18)
        thin_braid(k, mane(s, q, lift), 0.120, 0.042, 4.2)
    # the braid: out of the first ring, then down onto the back
    path = k.comb(mane(1.0, 0.0, 0.085), lambda p, t: V(0, 0.45 * w.smooth(t / 0.35) - 0.30, -1), 1.42, n=16,
                  lift=lambda t: 0.09 + 0.09 * w.smooth(t / 0.4))
    heavy_braid(k, path)
    return k
