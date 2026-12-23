"""hair_slicked: a layered cut to the jaw, parted on the character's left (-X). The bigger half sweeps over the forehead
and falls over the right ear to the jaw; the left side is tucked behind the ear. At the back a short full layer rounds the
crown and ends on the occiput; under it, clearly stepped, a longer one hugs the nape down to the collar.

A lock = points on the skull (azimuth, elevation, lift over the scalp; 0 = the front, 90 = +X, 180 = the back), then
points off it (azimuth, z, distance from the head's axis). `tress` and `bends` are used by other hairstyles."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from fryzury.hair_long import spline
from fryzury.hair_short import guide

LINE = w.Hairline({-180: -0.33, -150: -0.31, -124: -0.16, -110: 0.08, -96: 0.15, -84: 0.09, -74: 0.05, -60: 0.18,
                   -45: 0.27, -25: 0.335, -10: 0.360, 10: 0.350, 25: 0.335, 45: 0.27, 62: 0.16, 76: 0.02, 90: -0.02,
                   110: -0.10, 125: -0.24, 150: -0.31}, mirror=False)


def at(az, z, r):
    a = math.radians(az)
    return V(r * math.sin(a), r * math.cos(a), z)


def tress(k, P, width, thick, role="hair", root=0.35, belly=0.55, tip=0.10, arch=0.8, ridge=0.0, prof=5):
    """hair_short.strand for locks that leave the head: below the ears its back looks away from the head's axis, not along
    the skull's normal (which turns down under the jaw)."""
    n = len(P)
    t = np.linspace(0, 1, n)
    T = unit(np.gradient(P, axis=0))
    f = smooth((P[:, 2] + 0.10) / 0.25)[:, None]
    U = unit(w.HEAD.normal(P, 0.08) * f + unit(P * V(1, 1, 0)) * (1 - f))
    U = unit(U - T * np.sum(U * T, -1, keepdims=True))
    S = np.cross(T, U)
    wd = np.where(t < belly, root + (1 - root) * np.sin(np.clip(t / belly, 0, 1) * np.pi / 2),
                  tip + (1 - tip) * (1 - np.clip((t - belly) / (1 - belly), 0, 1) ** 1.35))
    hw = wd * width / 2
    c = np.linspace(-1, 1, prof)
    top = np.sqrt(np.clip(1 - np.abs(c) ** 2.2, 0, 1))
    x = np.concatenate([c + ridge * 0.35 * top, [0.0]])
    y = np.concatenate([top, [-0.3]])
    m = prof + 1
    drop = arch * (np.concatenate([c, [0.6]])[None] * hw[:, None]) ** 2 / (2 * 0.46)
    Q = P[:, None] + S[:, None] * (x[None, :, None] * hw[:, None, None]) \
        + U[:, None] * (y[None] * (thick * np.sqrt(wd))[:, None] - drop)[..., None]
    u = k.rand(0, 1) + np.concatenate([(c + 1) / 2, [0.5]]) * width / 0.55
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1))])
    vv = 0.93 - 0.90 * L / L[-1]
    uv = np.stack([np.broadcast_to(u, (n, m)), np.repeat(vv[:, None], m, 1)], -1).reshape(-1, 2)
    v = np.vstack([Q.reshape(-1, 3), P[-1] + T[-1] * hw[-1] * 1.8])
    uv = np.vstack([uv, [u[prof // 2], 0.02]])
    faces = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m)
             for i in range(n - 1) for j in range(m)]
    faces += [((n - 1) * m + j, n * m, (n - 1) * m + (j + 1) % m) for j in range(m)]
    k.closed(role, v, uv, faces)


def bends(P, n):
    """n points of a dense path, closer together where it turns: no kinks for the same triangles."""
    P = spline(P[::2], 80)
    d = np.linalg.norm(np.diff(P, axis=0), axis=-1)
    T = unit(np.diff(P, axis=0))
    turn = np.concatenate([[0], np.linalg.norm(np.diff(T, axis=0), axis=-1)])
    c = d / d.sum() + 1.1 * np.convolve(turn, np.ones(9) / 9, "same") / max(turn.sum(), 1e-6)
    L = np.concatenate([[0], np.cumsum(c)])
    return np.stack([np.interp(np.linspace(0, L[-1], n), L, P[:, i]) for i in range(3)], -1)


def course(head, down, n, gap=0.035):
    """The points as one curve of n points, kept `gap` off the head and the shoulders where it leaves the skull."""
    P = guide(head, 3 * len(head))
    if down:
        P = np.vstack([P, [at(*q) for q in down]])
    P = spline(P, 60)
    free = down[0][1] + 0.12 if down else -9
    for i in range(12, 60):
        for _ in range(4 if P[i][2] < free else 0):
            d, g = w.GRID.at(w.GRID.solid, P[i])
            if d >= gap:
                break
            P[i] = P[i] + unit(g) * (gap - d)
    for _ in range(8):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return bends(P, n)


def lining(k):
    """The dark mass under the locks from the right cheek round the nape to behind the tucked ear: a sheet seen from
    outside and from under the jaw."""
    azs, rows = np.linspace(72, 246, 14), np.linspace(0, 1, 5)
    G = []
    for i, az in enumerate(azs):
        b = max(-math.cos(math.radians(az)), 0)
        hem = -0.33 - 0.14 * b + 0.05 * (-1) ** i
        for r in rows:
            G.append(at(az, 0.05 + (hem - 0.05) * r, (0.525 + 0.045 * b) * (1 - (0.18 + 0.20 * b) * r ** 1.5)))
    n, m = len(azs), len(rows)
    v = np.array(G)
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    q = f[len(f) // 2]
    if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[1] > 0:
        f = [q[::-1] for q in f]
    uv = np.stack([np.repeat(np.linspace(0, 3, n)[:, None], m, 1), np.repeat((0.80 - 0.6 * rows)[None], n, 0)], -1)
    uv = uv.reshape(-1, 2)
    nn = w.vertex_normals(v, f)
    k.add("hairdark", v, nn, uv, f)
    k.add("hairdark", v - nn * 0.01, -nn, uv, [q[::-1] for q in f])


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.045, band=0.22, nt=28, ns=8, role="hairdark")
    lining(k)

    def lay(head, down, width, thick, n=12, role="hair", **kw):
        tress(k, course(head, down, n), width, thick, role, **{"tip": 0.05, "belly": 0.5} | kw)

    # the nape, the long layer: out from under the short one, close to the neck, the tips turned out over the collar
    for a, da, z, r, wd in ((118, 4, -0.47, 0.42, 0.22), (141, -5, -0.58, 0.43, 0.25), (163, 5, -0.55, 0.40, 0.24),
                            (184, -5, -0.62, 0.43, 0.27), (207, 5, -0.55, 0.42, 0.24), (229, -5, -0.60, 0.43, 0.24),
                            (244, 4, -0.48, 0.41, 0.19)):
        lay([(a, 14, 0.01), (a, 2, 0.028)], [(a, -0.16, 0.535), (a + da * 0.4, -0.32, 0.455), (a + da, z + 0.08, 0.385),
                                             (a + da * 1.8, z, r)],
            wd, 0.045, 10, ridge=da * 0.06, root=0.6, tip=0.06)
    # the middle layer, in the shade between the two: closes the step
    for a, da, z, wd in ((128, 8, -0.36, 0.30), (162, -6, -0.33, 0.34), (196, 6, -0.35, 0.34), (226, 7, -0.40, 0.28)):
        lay([(a, 30, 0.02), (a, 12, 0.030)], [(a, -0.06, 0.560), (a + da * 0.5, z + 0.12, 0.525), (a + da, z, 0.440)],
            wd, 0.045, 8, ridge=da * 0.05, root=0.5)
    # the short layer off the crown: a full round of broad locks swinging to the left, its ends on the occiput
    for h, down, wd, role in (
            ([(-45, 78, 0.0), (118, 74, 0.060), (126, 42, 0.080), (131, 16, 0.090)],
             [(136, -0.02, 0.605), (146, -0.18, 0.555)], 0.40, "hair"),
            ([(-70, 70, 0.0), (238, 54, 0.060), (232, 30, 0.080), (232, 12, 0.090)],
             [(234, -0.05, 0.605), (241, -0.23, 0.540)], 0.36, "hair"),
            ([(-60, 76, 0.0), (208, 64, 0.075), (204, 38, 0.078), (205, 16, 0.076)],
             [(209, -0.02, 0.620), (219, -0.17, 0.580)], 0.44, "hair"),
            ([(-55, 80, 0.0), (172, 66, 0.085), (172, 38, 0.078), (175, 16, 0.073)],
             [(180, -0.03, 0.622), (191, -0.23, 0.565)], 0.46, "hair"),
            ([(-50, 80, 0.02), (146, 70, 0.090), (146, 40, 0.088), (150, 17, 0.082)],
             [(155, 0.02, 0.625), (166, -0.12, 0.590)], 0.32, "hairlight")):
        lay(h, down, wd, 0.050, 11, role, ridge=0.4, arch=0.6, root=0.45, belly=0.62)

    # the left side, tucked: from the temple over the ear and down behind it
    lay([(-45, 31, -0.01), (-68, 17, 0.032), (-93, 16.5, 0.045), (-112, 7, 0.050)],
        [(-120, -0.12, 0.545), (-124, -0.30, 0.480), (-122, -0.50, 0.400)], 0.22, 0.045, 14, ridge=-0.3, root=0.2)
    lay([(-26, 41, -0.01), (-58, 35, 0.045), (-96, 29, 0.060), (-122, 11, 0.070)],
        [(-129, -0.10, 0.590), (-133, -0.29, 0.530), (-130, -0.42, 0.470)], 0.29, 0.055, 14, ridge=-0.3, root=0.45)
    lay([(-17, 49, -0.01), (-50, 53, 0.055), (-102, 46, 0.075), (-134, 20, 0.086)],
        [(-142, -0.02, 0.620), (-146, -0.20, 0.575)], 0.36, 0.058, 14, ridge=-0.3, root=0.45)

    # the right side: over the ear, layered from the back to the front, the front one the longest
    lay([(80, 40, 0.02), (92, 16, 0.040)], [(97, -0.08, 0.540), (100, -0.30, 0.535), (98, -0.51, 0.440)], 0.30, 0.050, 10)
    lay([(60, 34, 0.02), (72, 14, 0.040)], [(76, -0.08, 0.545), (78, -0.30, 0.535), (72, -0.55, 0.450)], 0.30, 0.050, 10)
    lay([(-28, 72, 0.0), (70, 74, 0.075), (100, 46, 0.085), (107, 20, 0.080)],
        [(109, 0.0, 0.585), (115, -0.16, 0.580), (123, -0.32, 0.490)], 0.34, 0.055, 14, ridge=0.4)
    lay([(-20, 64, 0.0), (42, 72, 0.085), (78, 46, 0.090), (87, 20, 0.075)],
        [(90, -0.02, 0.570), (92, -0.22, 0.580), (98, -0.42, 0.500)], 0.32, 0.055, 15, "hairlight", ridge=0.4)
    lay([(-14, 54, 0.0), (16, 63, 0.090), (54, 45, 0.095), (68, 20, 0.070)],
        [(72, -0.04, 0.565), (73, -0.26, 0.570), (66, -0.52, 0.470)], 0.30, 0.055, 16, ridge=-0.3)
    # the fringe: over the forehead and along the cheek to the jaw
    lay([(-12, 43, 0.0), (6, 50, 0.095), (32, 40, 0.095), (50, 21, 0.065)],
        [(57, 0.00, 0.570), (58, -0.22, 0.560), (52, -0.44, 0.525), (40, -0.62, 0.450)], 0.25, 0.055, 17, ridge=-0.4,
        belly=0.45)
    # strands on the forehead, all from the parting
    lay([(-10, 45, 0.01), (6, 43, 0.080), (22, 31, 0.065), (34, 17, 0.030)], [], 0.13, 0.030, 9, root=0.3)
    lay([(-11, 44, 0.02), (-2, 42, 0.070), (8, 33, 0.060), (13, 22, 0.030)], [], 0.085, 0.026, 8, prof=3, root=0.3)
    lay([(-13, 43, 0.02), (-20, 41, 0.055), (-30, 32, 0.050), (-35, 21, 0.025)], [], 0.075, 0.024, 8, prof=3, root=0.3)
    # thin strands: before the tucked ear, off the cheek, over the back's steps
    lay([(-47, 33, 0.0), (-62, 18, 0.034), (-68, 3, 0.028)], [(-68, -0.10, 0.520), (-65, -0.24, 0.510)], 0.075, 0.026, 9,
        prof=3)
    lay([(40, 38, 0.10), (60, 20, 0.095)], [(66, -0.05, 0.610), (66, -0.26, 0.610), (57, -0.48, 0.560)], 0.075, 0.026, 9,
        prof=3, root=0.1)
    lay([(160, 32, 0.075), (163, 10, 0.088)], [(168, -0.10, 0.622), (177, -0.30, 0.560)], 0.085, 0.026, 8, prof=3, root=0.1)
    lay([(214, 30, 0.085), (217, 12, 0.098)], [(222, -0.10, 0.615), (232, -0.32, 0.540)], 0.080, 0.026, 8, prof=3, root=0.1)
    return k
