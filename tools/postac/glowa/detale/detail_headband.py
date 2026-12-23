"""detail_headband ("Opaska"): a rust cloth band over the brows, its folds pressed down by a narrow leather strap with
gold studs, knotted over the character's left ear with two loose leather-trimmed
ends behind it.

The band lies 0.03-0.07 over the skin: locks of a fringe fall over it, the hair behind the temples hides it. The knot and
its ends stand out over the hair."""
import math

import numpy as np

import wlosy as w
from wlosy import V

KNOT = -97.0  # the knot's azimuth (deg); 0 = the face, -90 = the character's left
MID = w.Hairline({0: 0.322, 30: 0.318, 60: 0.272, 97: 0.212, 135: 0.150, 180: 0.115})  # the band's middle, z
HALF = 0.061  # half its height


def near_knot(az):
    """0 far from the knot .. 1 at it."""
    d = np.abs((np.asarray(az, float) - KNOT + 180) % 360 - 180)
    return w.smooth(1 - d / 34)


def on_band(az, q, lift):
    """A point of the band: azimuth (deg), q -1..1 across it (+1 = the upper edge), `lift` over the skin."""
    az, q, lift = np.broadcast_arrays(*(np.asarray(i, float) for i in (az, q, lift)))
    a = np.radians(az)
    z = MID(a) + q * HALF * (1 - 0.30 * near_knot(az))
    O = np.stack([np.zeros_like(z), np.zeros_like(z), z], -1)
    P = w.HEAD.shoot(O, np.stack([np.sin(a), np.cos(a), np.zeros_like(a)], -1))
    return P + w.HEAD.normal(P, 0.05) * (lift + 0.022 * near_knot(az) * (lift > 0))[..., None]


def strip(k, role, az, rows):
    """A strip round the head: `rows` = [(q(az), lift(az))] from its lower to its upper edge."""
    P = np.stack([on_band(az, q, h) for q, h in rows], 1)
    n, m = P.shape[:2]
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    v = P.reshape(-1, 3)
    if np.cross(v[faces[0][1]] - v[faces[0][0]], v[faces[0][2]] - v[faces[0][0]]) @ (v[faces[0][0]] * V(1, 1, 0)) < 0:
        faces = [f[::-1] for f in faces]
    nor = w.vertex_normals(v, faces, weld=[(j, (n - 1) * m + j) for j in range(m)])
    k.add(role, v, nor, np.zeros((len(v), 2)) + 0.5, faces)


def band(k):
    az = np.concatenate([np.linspace(-84, 84, 25), np.linspace(84, 276, 10)[1:]])
    a = np.radians(az)
    one = np.ones_like(az)
    up = 0.010 * w.smooth((az - 84) / 25) * w.smooth((276 - az) / 25)  # the long flat pieces behind clear the stubble
    # each half: under the skin, the hem, a crease, a fold with a steep outer side, under the strap. The folds run
    # askew from the strap to the hem one after another, as in cloth pulled tight (`step` must divide 360: the seam)
    for side, step, start in ((-1, 40.0, 0.35), (1, 45.0, 0.80)):
        run = (az * side / step + start) % 1
        run = np.where(run < 0.70, run / 0.70, (1 - run) / 0.30)
        top = 0.34 + 0.40 * run
        high = up + 0.043 + 0.024 * np.sin(math.pi * np.clip(run, 0, 1)) + 0.004 * np.sin(9 * a + side)
        rows = [(1.02 * one, -0.02 * one), (1.00 + 0.03 * np.sin(8 * a + 2 * side), 0.032 + up),
                (top + 0.17, 0.026 + 0.006 * run + up), (top, high), (0.12 * one, 0.024 + up)]
        rows = [(q * side, h) for q, h in rows]
        strip(k, "cloth", az, rows if side < 0 else rows[::-1])
    strip(k, "leather", az, [(-0.24 * one, 0.016 * one), (-0.20 * one, 0.042 + up), (0.20 * one, 0.042 + up),
                             (0.24 * one, 0.016 * one)])


def stud(k, az, r):
    """A round-headed gold stud on the strap."""
    c = on_band(az, 0.0, 0.040)
    N = w.unit(on_band(az, 0.0, 0.07) - c)
    s = w.unit(np.cross(V(0, 0, 1), N))
    u = np.cross(N, s)
    th = np.linspace(0, 2 * math.pi, 6, endpoint=False)
    ring = np.cos(th)[:, None] * s + np.sin(th)[:, None] * u
    v = np.vstack([c + ring * r, c + ring * r * 0.72 + N * r * 0.60, c + N * r * 0.85])
    f = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)]
    k.closed("gold", v, np.zeros((13, 2)) + 0.5, f)


def tail(k, path, side, width, slant, fold):
    """A loose end: a folded cloth strip along `path`, `side` = across it, cut at a slant and
    trimmed with leather."""
    P = np.asarray(path, float)
    P = np.vstack([P[:-1], P[-1] + (P[-2] - P[-1]) * 0.30, P[-1]])  # the last short piece is the leather trim
    n = len(P)
    t = np.append(np.linspace(0, 0.97, n - 1), 1.0)
    T = w.unit(np.gradient(P, axis=0))
    S = np.vstack([side, side[-1]])
    S = w.unit(S - T * np.sum(S * T, -1, keepdims=True))
    U = np.cross(T, S)
    U *= np.sign(np.sum(U * P * V(1, 1, 0), -1, keepdims=True))
    wd = width / 2 * (0.42 + 0.58 * w.smooth(t / 0.45))
    deep = fold * (1.25 - 0.75 * t)
    c = np.array([-1, -0.45, 0.1, 0.55, 1, 0.55, -0.45])
    h = np.array([0.0, 0.9, -0.15, 0.75, 0.0, 0.10, 0.15])  # two folds in front, the back follows them
    m = len(c)
    Q = P[:, None] + S[:, None] * (c[None, :, None] * wd[:, None, None]) + U[:, None] * (h[None, :, None] * deep[:, None, None])
    Q[:, 5:] -= U[:, None] * 0.018
    Q[-2:] += T[-2:, None] * (c * slant)[None, :, None]
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n - 1)
             for j in range(m)]
    e = (n - 1) * m
    faces += [(e, e + 1, e + 6), (e + 1, e + 2, e + 5, e + 6), (e + 2, e + 3, e + 5), (e + 3, e + 4, e + 5)]
    Q = Q.reshape(-1, 3)
    k.closed("cloth", Q[:e], np.zeros((e, 2)) + 0.5, faces[:(n - 2) * m])
    trim = [tuple(i - e + m for i in f) for f in faces[(n - 2) * m:]]
    k.closed("leather", Q[e - m:], np.zeros((2 * m, 2)) + 0.5, trim)


def knot(k):
    c = on_band(KNOT, 0.0, 0.0)
    N = w.unit(c * V(1, 1, 0))
    F = np.cross(N, V(0, 0, 1))  # along the band
    F = F if F[1] > 0 else -F  # towards the face
    Z = V(0, 0, 1)
    # two wraps over each other
    for turn, r_out, r_up, wd, off in ((0.42, 0.128, 0.068, 0.100, -0.012), (-0.30, 0.154, 0.062, 0.076, 0.010)):
        th = np.radians(np.linspace(-112, 112, 6))
        up = Z * math.cos(turn) + F * math.sin(turn)
        path = c + F * off + N * (0.012 + (r_out - 0.012) * np.cos(th))[:, None].clip(-0.01) + up * (r_up * np.sin(th))[:, None]
        k.lock(path, wd, 0.022, tip=0.8, root=0.8, belly=0.5, role="cloth", flat=2.4,
               up=w.unit(N * np.cos(th)[:, None] + up * np.sin(th)[:, None]))
    # the ends: back over the ear, then down behind it
    for dy, dz, length, out, wd, slant, spread in ((-0.19, 0.00, 0.52, 0.155, 0.145, 0.034, 0.13),
                                                    (-0.07, -0.02, 0.38, 0.125, 0.130, -0.032, -0.03)):
        t = np.linspace(0, 1, 6)[:, None]
        bow = np.sin(t * math.pi / 2)
        path = c + N * (0.085 + (out - 0.085) * bow) - V(0, 1, 0) * (0.02 - (dy - 0.03) * bow + spread * t ** 2) \
            + Z * (0.01 + dz + 0.03 * np.sin(t * math.pi) * (1 - t) - length * t ** 1.35)
        side = V(0, 1, 0.55) * (1 - t) + V(-0.75, 0.80, 0.0) * t
        tail(k, path, side, wd, slant, 0.036)


def build(seed=1):
    k = w.Kit(seed)
    band(k)
    for az in (-54, -36, -18, 0, 18, 36, 54):
        stud(k, az, 0.0185 if az else 0.021)
    knot(k)
    return k
