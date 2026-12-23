"""detail_circlet: a diadem of two gold wires twisted round each other. Over the brow they part into a pointed frame, up
to a peak and down to a blade between the brows, round a cut drop of a stone in its setting; a small stone between two
leaves sits on each side of the forehead. The wires run into the hair over the ears; behind them one plain wire closes
the ring, close enough to the skin that only shaved sides show it.

The forehead over the brows is the same on all eight faces (within 0.001), so it is made on the middle one; the lowest
point of the band stays over the highest brows (brows_5: z 0.254 at x 0.21)."""

import math

import numpy as np
from scipy.interpolate import CubicSpline
from wlosy import HEAD, Kit, V, smooth, unit, vertex_normals

BAND = CubicSpline([0, 20, 45, 70, 95, 120, 150, 180], [0.284, 0.284, 0.292, 0.300, 0.286, 0.240, 0.205, 0.195],
                   bc_type="clamped")  # the band's height at each azimuth (deg)
WIRE = 0.0115  # the wire's radius
SWING, WEAVE = 0.0205, 0.0075  # half the twist's height and depth
PERIOD = 0.200
SHAVED = 0.019  # the plain wire's height behind the ears: on shaved sides, under everything longer
END = 104.0  # where the twist ends in the hair
STONE = V(0, 0.518, 0.283)  # the middle of the big stone's girdle


def faceted(k, role, v, faces, out, cut=1.0):
    """Every face with its own normal, turned along `out`: a cut, hard-edged piece. `cut` > 1 leans the normals further
    off `out`: a stone's facets catch the light as if cut deeper."""
    v = np.asarray(v, float)
    for f in faces:
        p = v[list(f)]
        n = unit(np.cross(p[1] - p[0], p[2] - p[0]))
        if n @ out < 0:
            p, n = p[::-1], -n
        n = unit(out * (n @ out) + (n - out * (n @ out)) * cut)
        k.add(role, p, np.repeat(n[None], len(p), 0), np.full((len(p), 2), 0.5), [tuple(range(len(p)))])


def ring_at(az):
    """The band's line on the skin: points, normals, tangents (az growing), the way up along the skin."""
    a = np.radians(az)
    z = BAND(np.abs(az))
    D = np.stack([np.sin(a), np.cos(a), np.zeros_like(a)], -1)
    P = HEAD.shoot(np.stack([z * 0, z * 0, z], -1), D)
    N = HEAD.normal(P, 0.05)
    T = unit(np.gradient(P, axis=0))
    N = unit(N - T * np.sum(N * T, -1, keepdims=True))
    return P, N, T, np.cross(N, T) * np.sign(np.cross(N, T)[:, 2:3])


def tube(k, P, N, r, role="gold", sides=3, turn=0.0):
    """A wire along P, an edge of its section toward N."""
    n = len(P)
    T = unit(np.gradient(P, axis=0))
    N = unit(N - T * np.sum(N * T, -1, keepdims=True))
    S = np.cross(T, N)
    r = np.broadcast_to(r, (n,))
    a = turn + 2 * math.pi * np.arange(sides) / sides
    Q = P[:, None] + (N[:, None] * np.cos(a)[None, :, None] + S[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]
    faces = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j)
             for i in range(n - 1) for j in range(sides)]
    v = Q.reshape(-1, 3)
    k.closed(role, v, np.full((len(v), 2), 0.5), faces)


def twist(k, side):
    """One side's two wires, from the peak and the blade to the hair."""
    az = np.linspace(0, END, 260)
    P, N, T, U = ring_at(az)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    x = s / 0.150  # 0 in the middle .. 1 where the frame closes
    phase = 2 * math.pi * np.maximum(s - 0.105, 0) / PERIOD
    fade = 1 - 0.75 * smooth((s - s[-1] + 0.28) / 0.28)
    # sections: closer in the frame's bends, five to a turn after it
    at = np.concatenate([[0, 0.022, 0.048, 0.078, 0.108], np.arange(0.142, s[-1], PERIOD / 7.8), [s[-1]]])
    for up in (1, -1):
        frame = np.clip(1 - x, 0, 1)
        # the ogee: a round shoulder, then a sharp point
        reach = (0.105 if up > 0 else 0.092) * (0.62 * smooth(frame * 1.15) + 0.38 * frame ** 3.2)
        h = up * (SWING * np.cos(phase) * fade + reach)
        # over shaved sides (0.022 thick) the band lies on the hair, under any longer hair it is gone
        side_ = smooth((az - 34) / 26)
        d = up * WEAVE * (1 - 0.35 * side_) * np.sin(phase) * fade + WIRE * 0.8 + 0.011 * side_
        Q = P + U * h[:, None] + N * d[:, None]
        # the frame stands off the skin with the setting, more at its peak than at its point
        off = smooth(frame * 1.1)
        Q[:, 1] += off * ((STONE[1] - 0.010 + (0.018 if up > 0 else -0.012) * off) - Q[:, 1])
        q = np.stack([np.interp(at, s, Q[:, i]) for i in range(3)], -1)
        n = np.stack([np.interp(at, s, N[:, i]) for i in range(3)], -1)
        w = WIRE * (1 + 0.15 * np.interp(at, s, off))
        tube(k, q * [side, 1, 1], n * [side, 1, 1], w)


def drop(n, w, hi, lo, sharp=1.5):
    """An outline (x, z) of a stone cut as a drop: round above, drawn to a point below."""
    a = 2 * math.pi * np.arange(n) / n
    x, z = np.sin(a), np.cos(a)
    return np.stack([w * x * np.where(z < 0, (1 + z * 0.62) ** (1 / sharp), 1), np.where(z > 0, hi, lo) * z], -1)


def setting(k, C, X, Y, Z, line, back, rim, wall, crown, table=0.52):
    """A stone in its collar: `line` = its outline over (X, Z) round C, Y outward; the collar runs from `back` behind C,
    `wall` wide and `rim` high, the stone rises `crown` over it."""
    n = len(line)
    away = unit(np.roll(line, -1, 0) - np.roll(line, 1, 0))[:, ::-1] * [-1, 1]
    away *= np.sign(np.sum(away * line, -1, keepdims=True))

    def ring(o, y):
        q = line + away * o
        return C + X * q[:, :1] + Z * q[:, 1:] + Y * y

    prof = [ring(-wall * 0.7, -back), ring(wall, rim * 0.35), ring(wall * 0.45, rim), ring(-wall * 0.12, rim * 0.25)]
    v = np.concatenate(prof)
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(len(prof) - 1) for i in range(n)]
    p = v[list(faces[0])]
    if np.cross(p[1] - p[0], p[2] - p[0]) @ (p.mean(0) - C + Y * 0) < 0:
        faces = [f[::-1] for f in faces]
    k.add("gold", v, vertex_normals(v, faces), np.full((len(v), 2), 0.5), faces)
    # the cut: kites from the girdle to a small table turned half a step
    girdle = ring(0, rim * 0.3)
    t = (line + np.roll(line, -1, 0)) / 2 * table
    top = C + X * t[:, :1] + Z * t[:, 1:] + Y * (rim * 0.3 + crown)
    v = np.concatenate([girdle, top])
    faces = [(i, (i + 1) % n, n + i) for i in range(n)] + [((i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    faceted(k, "gem", v, faces + [tuple(range(n, 2 * n))], Y, 2.1)


def leaf(k, root, tip, N, w, belly=0.42, lift=0.006):
    """A folded leaf: a raised rib, two bent halves."""
    A = tip - root
    S = unit(np.cross(A, N))
    mid = root + A * belly
    v = [root, mid + S * w - N * lift, tip, mid - S * w - N * lift, mid + N * w * 0.55]
    faceted(k, "gold", v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], N)


def build():
    k = Kit(11)
    X, Y, Z = V(1, 0, 0), unit(V(0, 1, 0.06)), unit(V(0, -0.06, 1))
    setting(k, STONE, X, Y, Z, drop(10, 0.051, 0.055, 0.069), 0.066, 0.018, 0.016, 0.030, 0.46)
    # the blade under the stone, along the frame's point
    p = STONE - Z * 0.077
    faceted(k, "gold", [p + X * 0.017 - Y * 0.004, p - Z * 0.052 - Y * 0.018, p - X * 0.017 - Y * 0.004,
                        p + Y * 0.018 - Z * 0.004, p + Z * 0.012 + Y * 0.004],
            [(0, 1, 3), (1, 2, 3), (2, 4, 3), (4, 0, 3)], Y)
    for side in (1, -1):
        twist(k, side)
        # leaves in the frame's corners, against the setting
        for dz, tz in ((0.012, 0.018), (-0.012, -0.012)):
            r = STONE + V(side * 0.056, -0.012, dz)
            leaf(k, r, r + V(side * 0.066, -0.030, tz), unit(V(side * 0.35, 1, 0)), 0.013)
        az = np.array([36.0, 37.0, 38.0])
        P, N, T, U = [a[1] * [side, 1, 1] for a in ring_at(az)]
        C = P + N * 0.026
        setting(k, C, T * side, N, U, drop(8, 0.021, 0.021, 0.021, 1e9), 0.022, 0.012, 0.009, 0.014)
        for d, reach in ((1, 0.128), (-1, 0.106)):
            r = C + T * d * 0.018 + U * 0.012 - N * 0.004
            leaf(k, r, r + T * d * reach * 0.88 + U * reach * 0.42 - N * 0.012, N, 0.019, 0.55)
    az = np.linspace(END - 6, 360 - END + 6, 13)
    a = (az + 180) % 360 - 180
    P, N, T, U = ring_at(a)
    low = SHAVED - 0.036 * smooth((np.abs(a) - 146) / 20)  # under the skin where a parting opens at the back
    tube(k, P + N * low[:, None], N, WIRE)
    return k
