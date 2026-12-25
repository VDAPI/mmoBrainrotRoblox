"""hair_k_crown ("Korona z warkocza"): one thick braid pinned round the head like a crown, high over the forehead and
low at the back; under it a soft knot on the nape, a loose curl at each temple and a few short ends at the neck.

The braid is one closed ring that lies on the head. Inside it the hair is combed from the forehead back in soft waves,
outside it goes up from the hairline into the braid, and from the sides and the nape into the knot. Guide points =
azimuth, elevation, lift (0 = the front, 90 = +X, 180 = the back)."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from .hair_bob import tress
from .hair_long import spline
from .hair_short import guide

LINE = w.Hairline({0: 0.392, 12: 0.380, 30: 0.335, 45: 0.272, 58: 0.185, 69: 0.080, 76: 0.085, 85: 0.155, 97: 0.180,
                   112: 0.110, 126: -0.100, 150: -0.290, 180: -0.330})
# the ring's middle line: azimuth -> elevation
RING = np.array([(0, 57.0), (30, 53.5), (60, 45.0), (90, 38.0), (120, 33.0), (150, 30.5), (180, 29.5)])
WIDE = 0.255  # the braid's width
TURNS = 7

KNOT = V(0, -0.560, -0.185)  # the middle of the knot on the nape
OUT = unit(V(0, -1, -0.16))  # the way it looks
UP = unit(np.cross(V(1, 0, 0), OUT) * -1)
UP = UP * np.sign(UP[2])
SIZE = (0.250, 0.190, 0.165)  # half width, half height, depth


def crown(az):
    az = abs((az + 180) % 360 - 180)
    return float(np.interp(az, RING[:, 0], RING[:, 1]))


def ring_path(n):
    """n points round the head, evenly spaced, the last = the first."""
    a = np.linspace(-180, 180, 145)[:-1]
    e = np.array([crown(x) for x in a])
    for _ in range(12):  # no corners between the keys
        e = 0.25 * np.roll(e, 1) + 0.5 * e + 0.25 * np.roll(e, -1)
    S = w.on_head(a, e)
    N = w.HEAD.normal(S, 0.08)
    P = S + N * (0.088 - 0.061 * smooth((np.abs(a) - 100) / 60))[:, None]
    for _ in range(3):
        P = 0.25 * np.roll(P, 1, 0) + 0.5 * P + 0.25 * np.roll(P, -1, 0)
    P, N = np.vstack([P, P[:1]]), np.vstack([N, N[:1]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    s = np.linspace(0, L[-1], n)
    return (np.stack([np.interp(s, L, P[:, i]) for i in range(3)], -1),
            unit(np.stack([np.interp(s, L, N[:, i]) for i in range(3)], -1)))


def turn(P):
    """Tangents of a closed path whose last point = the first."""
    Q = P[:-1]
    T = unit(np.roll(Q, -1, 0) - np.roll(Q, 1, 0))
    return np.vstack([T, T[:1]])


def crown_braid(k, per=9, prof=5):
    """Three flat strands crossing round the ring. Each dives under the next at the edge, so the V of a plait shows."""
    n = TURNS * per + 1
    C, U = ring_path(n)
    T = turn(C)
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    t = np.linspace(0, 1, n)
    puff = 1 + 0.05 * np.sin(2 * math.pi * 3 * t + 0.6) + 0.03 * np.sin(2 * math.pi * 5 * t)  # not a machine's rope
    c = np.linspace(-1, 1, prof)
    for q in range(3):
        a = 2 * math.pi * (t * TURNS + q / 3)
        wd = WIDE * puff
        P = C + S * (np.sin(a) * wd * 0.30)[:, None] + U * (np.sin(2 * a) * wd * 0.155)[:, None]
        t1 = turn(P)
        u = unit(U + S * (np.sin(a) * 0.55)[:, None])
        u = unit(u - t1 * np.sum(u * t1, -1, keepdims=True))
        s = np.cross(t1, u)
        half, high = wd * 0.285, wd * 0.23
        y = 1.5 * np.sqrt(np.clip(1 - np.abs(c) ** 2.4, 0, 1)) - 0.5
        Q = P[:, None] + s[:, None] * (c[None] * half[:, None])[..., None] + u[:, None] * (y[None] * high[:, None])[..., None]
        uv = np.stack([np.broadcast_to(k.rand(0, 1) + (c + 1) / 2 * 0.36, (n, prof)),
                       np.repeat((0.42 - 0.16 * np.cos(2 * a))[:, None], prof, 1)], -1).reshape(-1, 2)
        f = [(i * prof + j, i * prof + j + 1, (i + 1) * prof + j + 1, (i + 1) * prof + j)
             for i in range(n - 1) for j in range(prof - 1)]
        v = Q.reshape(-1, 3)
        g = f[(prof - 1) // 2]
        if np.cross(v[g[1]] - v[g[0]], v[g[2]] - v[g[0]]) @ u[0] < 0:
            f = [x[::-1] for x in f]
        k.add("hairlight", v, w.vertex_normals(v, f, [(j, (n - 1) * prof + j) for j in range(prof)]), uv, f)


def on_knot(x, y, h=0.0):
    """A point of the knot over (x, y) of its unit disc, `h` over its surface; and the way out there."""
    r = math.hypot(x, y)
    if r > 0.995:
        x, y = x * 0.995 / r, y * 0.995 / r
    z = math.sqrt(max(1 - x * x - y * y, 0.0))
    p = KNOT + V(1, 0, 0) * x * SIZE[0] + UP * y * SIZE[1] + OUT * z * SIZE[2]
    n = unit(V(1, 0, 0) * x / SIZE[0] + UP * y / SIZE[1] + OUT * z / SIZE[2])
    return p + n * h, n


def wrap(k, pts, width, thick=0.05, role="hair", n=11, root=0.45, belly=0.5, tip=0.35, prof=5):
    """A lock over the knot through (x, y, lift) points of its disc."""
    q = spline(np.array(pts, float), n)
    P, N = map(np.array, zip(*(on_knot(*x) for x in q)))
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(P, axis=0))
    U = unit(N - T * np.sum(N * T, -1, keepdims=True))
    S = np.cross(T, U)
    f = np.where(t < belly, root + (1 - root) * np.sin(np.clip(t / belly, 0, 1) * np.pi / 2),
                 tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** 2))
    hw = f * width / 2
    c = np.linspace(-1, 1, prof)
    top = np.sqrt(np.clip(1 - np.abs(c) ** 2.2, 0, 1))
    y = top[None] * (thick * np.sqrt(f))[:, None] - (c[None] * hw[:, None]) ** 2 / (2 * 0.20)
    Q = P[:, None] + S[:, None] * (c[None] * hw[:, None])[..., None] + U[:, None] * y[..., None]
    uv = np.stack([np.broadcast_to(k.rand(0, 1) + (c + 1) / 2 * width / 0.42, (n, prof)),
                   np.repeat((0.75 - 0.6 * t)[:, None], prof, 1)], -1).reshape(-1, 2)
    fc = [(i * prof + j, i * prof + j + 1, (i + 1) * prof + j + 1, (i + 1) * prof + j)
          for i in range(n - 1) for j in range(prof - 1)]
    v = Q.reshape(-1, 3)
    g = fc[len(fc) // 2]
    if np.cross(v[g[1]] - v[g[0]], v[g[2]] - v[g[0]]) @ U[n // 2] < 0:
        fc = [x[::-1] for x in fc]
    k.add(role, v, w.vertex_normals(v, fc), uv, fc)


def knot(k):
    """The soft knot: a dark core, a sling round the bottom, a roll over the top, a lock through the middle."""
    a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
    v, uv = [], []
    for r, h in ((1.0, -0.13), (0.97, 0.0), (0.72, 0.0), (0.35, 0.0)):
        for x in a:
            p, _ = on_knot(r * math.cos(x), r * math.sin(x))
            v.append(p + OUT * h)
            uv.append((x, 0.8 - 0.3 * r))
    m = 14
    f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(3) for i in range(m)]
    k.closed("hairdark", np.array(v), np.array(uv), f + [tuple(range(3 * m, 4 * m))])
    # a roll round the edge, over it fat locks turned across the knot like a wrung cloth, the last end tucked in
    wrap(k, [(0.55, 0.66, -0.04), (-0.10, 0.92, 0.010), (-0.80, 0.52, 0.020), (-0.92, -0.25, 0.015), (-0.45, -0.85, -0.03)],
         0.21, 0.060, n=11, root=0.6, tip=0.5)
    wrap(k, [(-0.70, -0.62, -0.04), (0.0, -0.93, 0.010), (0.72, -0.62, 0.020), (0.95, 0.05, 0.015), (0.62, 0.70, -0.04)],
         0.21, 0.060, n=11, root=0.6, tip=0.5)
    wrap(k, [(-0.86, 0.10, -0.03), (-0.55, -0.16, 0.030), (-0.18, -0.52, 0.035), (0.05, -0.92, -0.04)], 0.19, 0.060, n=8,
         root=0.6, tip=0.45)
    wrap(k, [(-0.62, 0.66, -0.03), (-0.38, 0.30, 0.045), (0.06, -0.14, 0.050), (0.42, -0.45, 0.035), (0.62, -0.80, -0.04)],
         0.21, 0.070, role="hairlight", n=9, root=0.6, tip=0.45)
    wrap(k, [(-0.05, 0.92, -0.03), (0.08, 0.50, 0.040), (0.42, 0.10, 0.045), (0.76, -0.12, 0.020), (0.94, -0.28, -0.04)],
         0.20, 0.065, n=9, root=0.6, tip=0.45)
    wrap(k, [(0.44, 0.84, -0.02), (0.56, 0.52, 0.035), (0.86, 0.22, -0.02)], 0.13, 0.045, n=6)


def wisp(k, pts, width, thick=0.02, n=10, role="hair", head=(), **kw):
    """A loose strand: `head` = guide points on the hair, then (az, z, r) points round the head's axis."""
    P = np.array([V(r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), z) for a, z, r in pts])
    if head:
        P = np.vstack([guide(head, 4), P])
    k.lock(spline(P, n), width, thick, role=role, prof=3, **{"root": 0.45, "tip": 0.08, "belly": 0.4, **kw})


FULL = dict(root=0.55, tip=0.40, belly=0.5, sharp=2.5, under=False)


def build(seed=4):
    k = w.Kit(seed)
    k.cap(LINE, top=0.036, band=0.20, nt=28, ns=7, role="hairdark")

    def lay(pts, width, thick=0.045, n=8, role="hair", **kw):
        tress(k, guide(pts, n), width, thick, role, **{**FULL, **kw})

    # inside the ring: from the forehead over the crown to the back
    for s in (1, -1):
        lay([(s * 78, 37, 0.0), (s * 98, 46, 0.050), (s * 128, 42, 0.055), (s * 146, 22, 0.02)], 0.27, ridge=0.4 * s)
        lay([(s * 44, 46, 0.0), (s * 76, 62, 0.055), (s * 132, 58, 0.065), (s * 161, 20, 0.02)], 0.32, n=9, ridge=0.4 * s)
    lay([(-20, 50, 0.0), (-42, 75, 0.060), (-164, 68, 0.070), (-172, 18, 0.02)], 0.32, n=10, ridge=-0.3)
    lay([(16, 50, 0.0), (28, 76, 0.065), (160, 70, 0.078), (177, 18, 0.02)], 0.32, n=10, ridge=0.3)
    # thinner ones that cross the big ones
    lay([(38, 58, 0.03), (62, 73, 0.082), (142, 68, 0.092), (166, 34, 0.04)], 0.11, 0.028, 8, prof=3, root=0.2)
    lay([(-50, 56, 0.03), (-92, 66, 0.080), (-146, 52, 0.082), (-158, 33, 0.04)], 0.10, 0.026, 7, prof=3, root=0.2)
    # outside it, the front: long soft locks along the hairline from the middle to the temples, their lower edge clean
    for s in (1, -1):
        lay([(s * 14, 56, 0.0), (s * 27, 47, 0.036), (s * 46, 39, 0.042), (s * 70, 34, 0.02)], 0.19, 0.042, 8, ridge=0.4 * s)
        lay([(s * 1.5, 52, 0.0), (s * 10, 45, 0.034), (s * 27, 36.5, 0.046), (s * 50, 26, 0.042), (s * 78, 21, 0.03)], 0.175, 0.046,
            10, root=0.35, ridge=0.35 * s)
        # the temples, over the ear, behind it down into the knot
        lay([(s * 50, 25, -0.004), (s * 72, 22, 0.038), (s * 100, 18, 0.045), (s * 130, 2, 0.050), (s * 160, -13, 0.04)],
            0.24, 0.042, 11, ridge=0.4 * s, root=0.4)
        lay([(s * 60, 37, 0.0), (s * 90, 30, 0.045), (s * 126, 19, 0.058), (s * 158, -5, 0.05)], 0.27, 0.045, 9,
            ridge=-0.3 * s)
        # from under the ring down to the knot
        lay([(s * 124, 32, 0.0), (s * 142, 19, 0.054), (s * 166, 0, 0.055)], 0.25, 0.045, 7, ridge=0.3 * s)
        # the nape: one along its edge from behind the ear, one from below
        lay([(s * 102, 11, -0.004), (s * 120, -4, 0.028), (s * 140, -19, 0.034), (s * 164, -22, 0.04)], 0.22, 0.036, 8, root=0.4)
        lay([(s * 134, -20, -0.006), (s * 150, -29, 0.022), (s * 170, -26, 0.03)], 0.18, 0.030, 6, prof=4, root=0.35)
    lay([(206, 30, 0.0), (199, 16, 0.051), (184, -2, 0.055)], 0.27, 0.045, 6, ridge=-0.4)
    lay([(146, 31, 0.0), (163, 19, 0.052), (184, 5, 0.060), (196, -3, 0.055)], 0.28, 0.050, 8, ridge=0.4)
    lay([(166, 30, 0.02), (184, 18, 0.080), (199, 3, 0.085)], 0.10, 0.028, 6, prof=3, root=0.3)
    lay([(166, -37, -0.004), (176, -31, 0.02), (184, -22, 0.02)], 0.17, 0.026, 4, prof=4)
    lay([(196, -37, -0.004), (186, -31, 0.02), (178, -22, 0.02)], 0.15, 0.026, 4, prof=4)

    crown_braid(k)
    knot(k)

    # the temples: a longer curl on the right, a shorter one on the left, a thin one beside each
    wisp(k, [(57, -0.02, 0.610), (54, -0.22, 0.575), (46, -0.38, 0.575),
             (48, -0.54, 0.555), (57, -0.62, 0.535)], 0.095, 0.026, n=15, head=[(38, 47, 0.03), (47, 36, 0.085), (54, 20, 0.075)])
    wisp(k, [(69, -0.10, 0.585), (65, -0.27, 0.570), (69, -0.36, 0.555)], 0.050, n=10, head=[(56, 38, 0.03), (62, 24, 0.080), (66, 11, 0.070)])
    wisp(k, [(-57, -0.01, 0.610), (-55, -0.18, 0.585), (-47, -0.32, 0.580),
             (-51, -0.44, 0.555)], 0.085, 0.026, n=13, head=[(-37, 47, 0.03), (-46, 36, 0.085), (-53, 20, 0.075)])
    wisp(k, [(-68, -0.07, 0.590), (-66, -0.20, 0.575)], 0.045, n=9, head=[(-54, 38, 0.03), (-60, 24, 0.080), (-65, 12, 0.070)])
    # short ends at the forehead and the nape
    for pts, wd in (([(5, 53, 0.02), (-7, 43, 0.080), (-24, 30, 0.060), (-41, 18, 0.016)], 0.060),
                    ([(-1, 52, 0.02), (8, 42, 0.075), (21, 31, 0.055), (31, 25, 0.018)], 0.042)):
        tress(k, guide(pts, 8), wd, 0.018, prof=3, under=False, root=0.6, belly=0.35, tip=0.05)
    for pts, wd in (([(146, -0.24, 0.49), (142, -0.36, 0.495), (145, -0.47, 0.455), (153, -0.56, 0.44)], 0.065),
                    ([(212, -0.22, 0.49), (217, -0.35, 0.500), (215, -0.45, 0.455)], 0.050)):
        wisp(k, pts, wd, n=8)
    return k
