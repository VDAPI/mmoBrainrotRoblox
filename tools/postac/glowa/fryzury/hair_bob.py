"""hair_bob: thick shoulder-length hair parted on the character's right (+X). A long slanting fringe sweeps over the
forehead to the left and runs into the loose side; the right side is tucked behind the ear. The ends turn softly outward
just over the shoulders, no two level.

A lock = keys on the skull (azimuth, elevation, lift; 0 = the front, 90 = +X, 180 = the back), then keys on the hair's
outline under it (azimuth, z, out)."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from .hair_long import spline
from .hair_short import guide

LINE = w.Hairline({-180: -0.36, -150: -0.34, -125: -0.26, -108: -0.08, -90: 0.05, -76: 0.05, -62: 0.17, -45: 0.27,
                   -25: 0.335, 0: 0.350, 25: 0.345, 45: 0.28, 60: 0.18, 74: 0.05, 84: 0.08, 96: 0.15, 110: 0.10,
                   124: -0.16, 150: -0.34}, mirror=False)
# the outline: z, half width, depth: full at the ears, in at the neck, the ends out
OUT = np.array([(0.10, 0.540, 0.555), (-0.12, 0.580, 0.600), (-0.32, 0.585, 0.605), (-0.48, 0.520, 0.530),
                (-0.61, 0.535, 0.540), (-0.72, 0.650, 0.665), (-0.82, 0.750, 0.760)])[::-1]


def outline(az, z, out=0.0):
    a = math.radians(az)
    r = [np.interp(z, OUT[:, 0], OUT[:, i]) + out for i in (1, 2)]
    return V(r[0] * math.sin(a), r[1] * math.cos(a) - 0.01, z)


def path(head, down, n, gap=0.05):
    """The keys as one curve of n points, kept `gap` off the neck and the shoulders."""
    P = guide(head, 9 if len(head) > 2 else 6)
    if down:
        P = np.vstack([P, [outline(*q) for q in down]])
    P = spline(P, 5 * n)
    if down:
        for i in range(len(P)):
            for _ in range(4 if P[i][2] < -0.05 else 0):
                d, g = w.GRID.at(w.GRID.solid, P[i])
                if d >= gap:
                    break
                P[i] = P[i] + unit(g) * (gap - d)
        for _ in range(8):
            P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return spline(P[::2], n)


def tress(k, P, width, thick, role="hair", root=0.4, belly=0.55, tip=0.10, arch=0.9, ridge=0.0, prof=5, under=True,
          sharp=1.5):
    """A lock that wraps the head and the hair's round outline: the edges drop with the curve, the ridge is off centre;
    the underside is one flat strip (or open, over other hair)."""
    n = len(P)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(P, axis=0))
    near = (1 - smooth((w.HEAD.sdf(P) - 0.06) / 0.16)) * smooth((P[:, 2] + 0.25) / 0.35)
    U = unit(w.HEAD.normal(P, 0.08) * near[:, None] + unit(P * V(1, 1, 0)) * (1 - near[:, None]))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    f = np.where(t < belly, root + (1 - root) * np.sin(np.clip(t / belly, 0, 1) * np.pi / 2),
                 tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** sharp))
    hw = f * width / 2
    c = np.linspace(-1, 1, prof)
    top = np.sqrt(np.clip(1 - np.abs(c) ** 2.2, 0, 1))
    drop = arch * (c[None] * hw[:, None]) ** 2 / (2 * 0.45)
    Q = P[:, None] + S[:, None] * ((c + ridge * 0.35 * top)[None, :, None] * hw[:, None, None]) \
        + U[:, None] * (top[None] * (thick * np.sqrt(f))[:, None] - drop)[..., None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    vv = 0.93 - 0.90 * L / L[-1]
    uv = np.stack([np.broadcast_to(k.rand(0, 1) + (c + 1) / 2 * width / 0.44, (n, prof)),
                   np.repeat(vv[:, None], prof, 1)], -1).reshape(-1, 2)
    end = P[-1] + T[-1] * hw[-1] * 1.6
    vs, uv = np.vstack([Q.reshape(-1, 3), end]), np.vstack([uv, [uv[-1 - prof // 2 - 1][0], 0.02]])
    m = prof
    # S = T x U, so along x across faces against U: turn it
    f_ = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    f_ += [((n - 1) * m + j, (n - 1) * m + j + 1, n * m) for j in range(m - 1)]
    q = f_[(n // 2) * (m - 1) + m // 2]
    flip = np.cross(vs[q[1]] - vs[q[0]], vs[q[2]] - vs[q[0]]) @ U[n // 2] < 0
    if flip:
        f_ = [q[::-1] for q in f_]
    k.add(role, vs, w.vertex_normals(vs, f_), uv, f_)
    if under:
        a, b = Q[:, 0], Q[:, -1]
        ub = np.vstack([a, b, end[None]])
        fb = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(n - 1, 2 * n, 2 * n - 1)]
        if flip:
            fb = [q[::-1] for q in fb]
        k.add("hairdark", ub, np.vstack([-U, -U, -U[-1:]]),
              np.vstack([uv[0:n * m:m], uv[m - 1:n * m:m], uv[-1:]]), fb)


def curtain(k):
    """The dark mass under the locks, from behind the tucked ear round the back to the left cheek."""
    azs, rows = np.linspace(106, 292, 16), np.linspace(0, 1, 6)
    G = np.array([[outline(az, z, -0.050) for z in 0.02 + (-0.665 - 0.04 * math.cos(i * 2.5) - 0.02) * rows]
                  for i, az in enumerate(azs)])
    n, m = len(azs), len(rows)
    f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    v = G.reshape(-1, 3)
    uv = np.stack([np.repeat(np.linspace(0, 4, n)[:, None], m, 1), np.repeat((0.85 - 0.6 * rows)[None], n, 0)],
                  -1).reshape(-1, 2)
    q = f[len(f) // 2]
    if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] > 0:
        f = [q[::-1] for q in f]
    nn = w.vertex_normals(v, f)
    k.add("hairdark", v, nn, uv, f)
    k.add("hairdark", v - nn * 0.012, -nn, uv, [q[::-1] for q in f])


END = dict(tip=0.20, sharp=2.0, belly=0.62)  # full, soft ends


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.050, band=0.22, nt=26, ns=7, role="hairdark")
    curtain(k)

    def lay(head, down, width, thick, n=14, role="hair", gap=0.05, **kw):
        tress(k, path(head, down, n, gap), width, thick, role, **kw)

    # the back, the long under layer: the ends out over the collar
    for a0, a1, a2, hem, wd, role in ((112, 121, 113, -0.71, 0.32, "hair"), (135, 141, 156, -0.79, 0.40, "hairdark"),
                                      (160, 166, 176, -0.73, 0.40, "hair"), (190, 190, 203, -0.80, 0.42, "hairdark"),
                                      (215, 217, 226, -0.74, 0.38, "hair"), (238, 243, 254, -0.79, 0.38, "hair"),
                                      (258, 267, 263, -0.73, 0.34, "hairdark")):
        lay([(a0, 62, 0.02), (a1, 32, 0.045), (a1, 6, 0.045)],
            [(a1, -0.14, -0.02), (a1 + 1, -0.34, -0.01), ((a1 + a2) / 2, -0.52, -0.01), (a2, -0.66, 0),
             (a2 + 0.3 * (a2 - a1), hem, 0.03)],
            wd, 0.055, 12, role, under=False, ridge=k.rand(-0.5, 0.5), **END)
    # over it: big locks fanning out from the parting's end in an S to the left, shorter, no two alike
    lay([(112, 64, 0.0), (134, 46, 0.060), (143, 14, 0.070)],
        [(146, -0.12, 0.020), (152, -0.32, 0.025), (165, -0.48, 0.030), (174, -0.62, 0.09)], 0.40, 0.065, 13,
        under=False, ridge=0.4, **END)
    lay([(112, 67, 0.0), (150, 56, 0.065), (171, 24, 0.062)],
        [(174, -0.10, 0.020), (180, -0.32, 0.035), (194, -0.52, 0.030), (204, -0.70, 0.08)], 0.48, 0.060, 16,
        "hairlight", under=False, ridge=0.4, **END)
    lay([(108, 70, 0.0), (163, 67, 0.070), (199, 36, 0.080)],
        [(205, -0.08, 0.035), (211, -0.32, 0.035), (226, -0.50, 0.035), (236, -0.66, 0.08)], 0.48, 0.062, 17,
        ridge=0.4, **END)
    lay([(95, 70, 0.0), (160, 80, 0.070), (226, 52, 0.095), (232, 14, 0.080)],
        [(234, -0.14, 0.035), (239, -0.34, 0.040), (248, -0.46, 0.045), (255, -0.59, 0.09)], 0.40, 0.060, 17,
        ridge=0.4, **END)
    # middle and thin locks that lie in the big ones' valleys and break the hem
    lay([(152, 40, 0.06), (158, 14, 0.090)],
        [(162, -0.12, 0.045), (171, -0.32, 0.060), (186, -0.46, 0.055), (194, -0.57, 0.10)], 0.15, 0.038, 11,
        ridge=0.3, root=0.15)
    lay([(178, 52, 0.05), (190, 30, 0.085), (194, 8, 0.090)], [(198, -0.14, 0.050), (206, -0.36, 0.055), (219, -0.56, 0.055), (226, -0.74, 0.09)],
        0.18, 0.040, 13, ridge=0.3, root=0.15)
    lay([(222, 44, 0.09), (226, 10, 0.095)], [(228, -0.18, 0.055), (235, -0.40, 0.065), (243, -0.58, 0.070), (244, -0.74, 0.10)],
        0.10, 0.032, 10, prof=3, root=0.15)

    # the right side, tucked: from the temple over the ear and down behind it
    lay([(57, 24, 0.0), (74, 19, 0.030), (95, 20, 0.045), (112, 8, 0.055)],
        [(118, -0.12, 0.0), (120, -0.34, 0.01), (116, -0.54, 0.01), (108, -0.70, 0.02)], 0.21, 0.045, 16, ridge=0.3, root=0.6)
    lay([(44, 37, -0.01), (68, 34, 0.035), (98, 29, 0.055), (120, 10, 0.065)],
        [(126, -0.12, 0.025), (129, -0.34, 0.03), (127, -0.54, 0.03), (120, -0.76, 0.03)], 0.30, 0.055, 16, ridge=0.3, root=0.62)
    lay([(38, 48, -0.01), (64, 51, 0.035), (104, 47, 0.065), (136, 16, 0.080)],
        [(142, -0.12, 0.045), (145, -0.32, 0.045), (143, -0.50, 0.045), (138, -0.66, 0.06)], 0.37, 0.060, 17,
        ridge=0.3, root=0.62, **END)

    # the top: from the parting over the crown to the left and down the loose side, the back rows first
    lay([(70, 66, 0.01), (20, 84, 0.050), (262, 62, 0.085), (253, 20, 0.055)],
        [(253, -0.12, 0.025), (259, -0.34, 0.035), (253, -0.52, 0.03), (243, -0.66, 0.08)], 0.40, 0.060, 19, ridge=-0.3, **END)
    lay([(52, 60, 0.01), (20, 72, 0.055), (296, 62, 0.090), (276, 22, 0.050)],
        [(272, -0.12, 0.02), (277, -0.36, 0.03), (272, -0.58, 0.02), (260, -0.80, 0.03)], 0.38, 0.060, 19, ridge=-0.3, **END)
    lay([(42, 54, 0.01), (18, 64, 0.075), (318, 54, 0.100), (293, 22, 0.065)],
        [(288, -0.12, 0.015), (291, -0.36, 0.015), (290, -0.54, 0.0), (277, -0.69, 0.05)], 0.34, 0.055, 19,
        ridge=-0.3, **END)
    # over the loose side: two swept back across the big ones
    lay([(26, 60, 0.05), (322, 60, 0.088), (293, 30, 0.082), (284, 8, 0.080)],
        [(281, -0.14, 0.050), (276, -0.32, 0.060), (264, -0.46, 0.060), (252, -0.58, 0.11)], 0.22, 0.048, 17,
        "hairlight", ridge=-0.3, tip=0.14, sharp=1.8, belly=0.6)
    lay([(300, 26, 0.075), (296, 6, 0.080)], [(294, -0.14, 0.040), (289, -0.32, 0.055), (279, -0.47, 0.055), (268, -0.63, 0.10)],
        0.11, 0.034, 12, prof=3, root=0.15)
    # the fringe: slanting over the forehead into the cheek
    lay([(34, 48, 0.0), (12, 53, 0.090), (-22, 42, 0.115), (-52, 20, 0.060)],
        [(-64, -0.04, -0.02), (-66, -0.26, 0.005), (-71, -0.48, 0.0), (-66, -0.63, -0.02), (-57, -0.74, -0.02)], 0.30, 0.055, 19, ridge=-0.4)
    lay([(30, 44, 0.0), (8, 45, 0.085), (-22, 32, 0.085), (-47, 14, 0.035)], [(-60, -0.06, -0.04), (-63, -0.22, -0.03)],
        0.20, 0.045, 11, ridge=-0.4)
    lay([(27, 45, 0.02), (10, 40, 0.070), (-12, 29, 0.065), (-32, 20, 0.025)], [], 0.09, 0.026, 8)
    # wisps
    lay([(52, 30, 0.0), (62, 18, 0.030), (67, 2, 0.028)], [(66, -0.18, -0.10), (64, -0.36, -0.09)], 0.090, 0.028, 11, prof=3)
    return k
