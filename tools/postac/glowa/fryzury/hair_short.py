"""hair_short: the game's default. Short sides combed back over the ears, a full top swept from the parting (+X, the
character's right) to the left with a lifted front, three loose strands over the forehead, a clean tapered nape.

The locks run along hand-placed guides: points (azimuth, elevation, lift over the scalp), 0 = the front, 90 = +X,
180 = the back, a spline through them."""
import numpy as np

import wlosy as w

LINE = w.Hairline({0: 0.350, 25: 0.340, 45: 0.27, 60: 0.17, 72: -0.02, 82: 0.03, 94: 0.14, 110: 0.11, 124: -0.10,
                   148: -0.24, 164: -0.31, 180: -0.34})


def guide(pts, n):
    """n even points on a spline through (az, el, lift) points."""
    p = np.array(pts, float)
    a = np.radians(p[:, 0])
    e = np.radians(p[:, 1])
    D = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1)
    q = np.concatenate([D, p[:, 2:]], 1)
    q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 12, endpoint=i == len(q) - 3)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    q = np.concatenate(out)
    D = w.unit(q[:, :3])
    S = w.HEAD.shoot(np.zeros_like(D), D)
    P = S + w.HEAD.normal(S, 0.04) * q[:, 3:]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, P[:, i]) for i in range(3)], -1)


def strand(k, P, width, thick, role, root=0.30, belly=0.42, tip=0.06, arch=0.9, ridge=0.0, prof=5):
    """A lock pointed at both ends that wraps the head: the edges drop by the head's curve (`arch`), so it lies on what
    is under it and nothing shows between; `ridge` -1..1 moves its highest line to one side."""
    n = len(P)
    t = np.linspace(0, 1, n)
    T = w.unit(np.gradient(P, axis=0))
    U = w.HEAD.normal(P, 0.08)
    U = w.unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    f = np.where(t < belly, root + (1 - root) * np.sin(np.clip(t / belly, 0, 1) * np.pi / 2),
                 tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** 1.35))
    hw = f * width / 2
    c = np.linspace(-1, 1, prof)
    top = np.sqrt(np.clip(1 - np.abs(c) ** 2.2, 0, 1))
    x = np.concatenate([c + ridge * 0.35 * top, [0.0]])
    y = np.concatenate([top, [-0.3]])
    m = prof + 1
    drop = arch * (np.concatenate([c, [0.6]])[None] * hw[:, None]) ** 2 / (2 * 0.42)
    Q = P[:, None] + S[:, None] * (x[None, :, None] * hw[:, None, None]) \
        + U[:, None] * (y[None] * (thick * np.sqrt(f))[:, None] - drop)[..., None]
    u = k.rand(0, 1) + np.concatenate([(c + 1) / 2, [0.5]]) * width / 0.42
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    vv = 0.93 - 0.90 * L / L[-1]
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat(vv[:, None], m, 1)], -1).reshape(-1, 2)
    V_ = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * hw[-1] * 1.5])
    uv = np.vstack([uv, [u[prof // 2], 0.02]])
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m)
             for i in range(n - 1) for j in range(m)]
    faces += [((n - 1) * m + j, n * m, (n - 1) * m + (j + 1) % m) for j in range(m)]
    k.closed(role, V_, uv, faces)


def build(seed=3):
    k = w.Kit(seed)
    k.cap(LINE, top=0.045, band=0.26, nt=28, ns=7, role="hairdark")

    def lay(pts, width, thick=0.05, n=8, role="hair", **kw):
        strand(k, guide(pts, n), width, thick, role, **kw)

    # the nape: short, dark, tucked in to the neck, drawn to its middle
    for az, el, wd in ((133, -14, 0.17), (147, -26, 0.17), (161, -38, 0.16), (177, -45, 0.17), (194, -39, 0.16),
                       (212, -26, 0.17), (229, -12, 0.15)):
        lay([(az, 8, 0.02), (az, 0.45 * el, 0.024), (az + 0.14 * (180 - az), el, 0.004)], wd, 0.026, 5, "hairdark", root=0.6)
    # its edge: short ends of different lengths that hang off the skull over the neck
    for az, to, drop, wd in ((150, 5, 0.035, 0.085), (165, 7, 0.115, 0.105), (180, -4, 0.050, 0.075),
                             (192, -8, 0.135, 0.110), (209, -5, 0.060, 0.090)):
        P = guide([(az, -8, 0.026), (az + 0.4 * to, -20, 0.036), (az + to, -32, 0.026)], 5)
        P = P + np.linspace(0, 1, 5)[:, None] ** 1.6 * drop * w.unit(P * w.V(-0.35, -0.35, 0) - w.V(0, 0, 0.55))
        strand(k, P, wd, 0.026, "hair", root=0.4, belly=0.5, tip=0.10, prof=3)
    # the sides, over the ears to the back, the lower first (s: +1 the right, -1 the left)
    for s in (1, -1):
        def side(pts, *a, **kw):
            lay([(s * x, y, z) for x, y, z in pts], *a, **kw)
        side([(58, 24, -0.01), (69, 11, 0.022), (77, -7, 0.004)], 0.14, 0.03, 5, "hairdark", root=0.5)
        side([(88, 24, 0.01), (112, 9, 0.035), (131, -11, -0.004)], 0.19, 0.04, 7)
        side([(52, 26, -0.015), (76, 26, 0.030), (106, 18, 0.042), (140, -4, 0.012)], 0.22, 0.045, 8, ridge=0.5)
        side([(43, 36, -0.02), (70, 42, 0.030), (106, 36, 0.045), (156, 4, 0.014)], 0.29, 0.055, 9,
             "hairlight" if s > 0 else "hair", ridge=0.5)
        side([(60, 38, 0.03), (88, 34, 0.085), (118, 22, 0.080), (147, -3, 0.03)], 0.075, 0.025, 7, prof=3)
    # the back: from the crown down in an S to the left, long and short by turns
    for a0, a1, a2, e2, wd, role in ((108, 138, 160, -14, 0.27, "hair"), (250, 236, 226, -10, 0.29, "hair"),
                                     (125, 156, 183, -22, 0.33, "hair"),
                                     (196, 205, 208, -20, 0.31, "hair"), (155, 181, 197, 0, 0.29, "hairlight")):
        lay([(a0, 72, 0.0), (a1, 50, 0.060), ((a1 + a2) / 2, 20, 0.045), (a2, e2, 0.012)], wd, 0.050, 9, role,
            ridge=0.4)
    lay([(135, 58, 0.05), (152, 36, 0.092), (168, 10, 0.070), (178, -13, 0.03)], 0.08, 0.026, 7, prof=3)
    # beside the parting, back along it
    lay([(33, 43, -0.02), (62, 55, 0.035), (108, 53, 0.050), (148, 26, 0.02)], 0.24, 0.045, 9, ridge=0.4)
    # the top, from the parting over to the left, back rows first
    for pts, wd, role in (
        ([(118, 58, -0.01), (150, 76, 0.045), (232, 64, 0.065), (238, 26, 0.055)], 0.33, "hair"),
        ([(90, 58, -0.01), (75, 80, 0.045), (262, 64, 0.075), (256, 18, 0.060)], 0.35, "hair"),
        ([(68, 55, -0.01), (45, 76, 0.055), (302, 62, 0.085), (277, 20, 0.058)], 0.35, "hair"),
        ([(50, 50, -0.01), (24, 66, 0.075), (326, 58, 0.11), (291, 24, 0.04)], 0.32, "hairlight"),
    ):
        lay(pts, wd, 0.06, 11, role, ridge=-0.4)
    # the lifted front
    lay([(-10, 41, -0.02), (-24, 46, 0.07), (-48, 41, 0.09), (-76, 20, 0.025)], 0.24, 0.05, 9, "hairdark")
    lay([(18, 44, -0.02), (2, 51, 0.10), (-28, 50, 0.14), (-66, 29, 0.05)], 0.28, 0.055, 10, ridge=0.4)
    lay([(38, 39, -0.02), (27, 52, 0.10), (-6, 57, 0.155), (-50, 42, 0.11)], 0.31, 0.06, 10, ridge=0.4)
    # loose strands over the forehead, falling the way the front is combed
    lay([(26, 50, 0.06), (4, 48, 0.140), (-15, 36, 0.105), (-19, 19, 0.025)], 0.125, 0.030, 9)
    lay([(30, 48, 0.07), (13, 44, 0.120), (1, 34, 0.080), (2, 24, 0.025)], 0.075, 0.024, 8)
    lay([(-8, 52, 0.04), (-33, 43, 0.120), (-50, 30, 0.080), (-52, 13, 0.018)], 0.110, 0.028, 8)
    return k
