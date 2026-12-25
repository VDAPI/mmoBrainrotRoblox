"""hair_k_chignon (a woman's): a big twisted chignon low on the nape with a straight metal pin through it. From a centre
parting the hair lies in soft finger waves over the tops of the ears and runs back into the knot; one long waved strand
falls beside each cheek. No braids.

The waves: every big lock is a guide over the skull (azimuth, elevation, lift: 0 = the front, 90 = +X, 180 = the back) moved
aside and up by one shared wave, so the crests of neighbours line up. The chignon is a spiral rope of three strands on an
oval, its middle standing out."""
import math

import numpy as np

import wlosy as w
from wlosy import V, smooth, unit

from .hair_bob import tress
from .hair_long import spline
from .hair_short import guide
from .hair_slicked import bends

LINE = w.Hairline({0: 0.392, 12: 0.385, 30: 0.335, 45: 0.270, 58: 0.190, 69: 0.110, 78: 0.100, 88: 0.150, 98: 0.150,
                   110: 0.060, 124: -0.110, 150: -0.290, 180: -0.330})

KNOT = V(0, -0.575, -0.190)  # the chignon's middle, at the scalp
OUT = unit(V(0, -1, -0.10))
RIGHT = V(1, 0, 0)
UP = unit(np.cross(RIGHT, OUT))
UP = UP * np.sign(UP[2])
OVAL = (1.30, 1.04)  # wider than high


def at(a, r, d):
    """A point of the chignon: angle (deg; 0 = +X, 90 = up), radius, height off the scalp."""
    a = np.radians(np.asarray(a, float))[..., None]
    r = np.asarray(r, float)[..., None]
    return KNOT + RIGHT * np.cos(a) * r * OVAL[0] + UP * np.sin(a) * r * OVAL[1] + OUT * np.asarray(d, float)[..., None]


# the rope's middle line: angle, radius, height, the rope's radius
COIL = np.array([(-200, 0.150, 0.010, 0.060), (-140, 0.176, 0.050, 0.095), (-70, 0.184, 0.085, 0.112),
                 (0, 0.184, 0.105, 0.116), (75, 0.180, 0.120, 0.116), (150, 0.172, 0.140, 0.112),
                 (215, 0.150, 0.175, 0.104), (280, 0.112, 0.215, 0.094), (345, 0.074, 0.245, 0.084),
                 (415, 0.044, 0.258, 0.070), (485, 0.020, 0.248, 0.048), (550, 0.010, 0.200, 0.014)])


def coil(k, n=54, pitch=1.15):
    t = np.linspace(0, len(COIL) - 1, 400)
    a, r, d, R = (np.interp(t, np.arange(len(COIL)), COIL[:, i]) for i in range(4))
    ker = np.ones(31) / 31
    r, d, R = (np.convolve(np.pad(x, 15, "edge"), ker, "valid") for x in (r, d, R))
    C = at(a, r, d)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    g = np.concatenate([[0], np.cumsum(np.diff(L) / R[1:] ** 0.7)])
    s = np.interp(np.linspace(0, g[-1], n), g, L)
    C = np.stack([np.interp(s, L, C[:, i]) for i in range(3)], -1)
    R = np.interp(s, L, R)
    T = unit(np.gradient(C, axis=0))
    X = unit(np.cross(T, OUT))
    Y = np.cross(X, T)
    # one twisted section with three lobes, a sheet for each: clean grooves, no seams of crossing tubes; two of them
    # light, so the knot stands off the head from afar
    m = 6
    x = np.linspace(-1, 1, m)
    rr = 0.74 + 0.40 * np.sqrt(np.clip(1 - np.abs(x) ** 2.1, 0, 1))
    for q, role in enumerate(("hairlight", "hairlight", "hair")):
        ph = 2 * math.pi * (s / pitch + q / 3)[:, None] + x[None] * math.pi / 3
        Q = C[:, None] + (X[:, None] * np.cos(ph)[..., None] + Y[:, None] * np.sin(ph)[..., None]) * (R[:, None] * rr[None])[..., None]
        uv = np.stack([np.broadcast_to(k.rand(0, 1) + (x + 1) / 2 * 0.42, (n, m)),
                       np.repeat(np.linspace(0.72, 0.15, n)[:, None], m, 1)], -1).reshape(-1, 2)
        f = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
        v = Q.reshape(-1, 3)
        g = f[(n // 2) * (m - 1) + m // 2]
        if np.cross(v[g[1]] - v[g[0]], v[g[2]] - v[g[0]]) @ (v[g[0]] - C[n // 2]) < 0:
            f = [y[::-1] for y in f]
        k.add(role, v, w.vertex_normals(v, f), uv, f)


def core(k):
    """The dark inside of the chignon, from the scalp out."""
    a = np.linspace(0, 360, 14, endpoint=False)
    v = np.concatenate([at(a, np.full(14, r), np.full(14, d)) for r, d in ((0.17, -0.06), (0.19, 0.06), (0.15, 0.15), (0.05, 0.21))])
    f = [(j * 14 + i, j * 14 + (i + 1) % 14, (j + 1) * 14 + (i + 1) % 14, (j + 1) * 14 + i) for j in range(3) for i in range(14)]
    k.closed("hairdark", v, np.tile([0.5, 0.5], (len(v), 1)), f + [tuple(range(42, 56))])


def turned(k, p0, p1, prof, role, m=8):
    """A turned rod from p0 to p1: (distance from p0, radius) rings."""
    d = unit(p1 - p0)
    s = unit(np.cross(d, OUT))
    u = np.cross(d, s)
    th = np.linspace(0, 2 * math.pi, m, endpoint=False)
    v = np.concatenate([p0 + d * h + (np.cos(th)[:, None] * s + np.sin(th)[:, None] * u) * r for h, r in prof])
    f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(len(prof) - 1) for i in range(m)]
    k.closed(role, v, np.full((len(v), 2), 0.5), f)


def pin(k):
    p0, p1 = at(np.array([30.0, 207.0]), np.array([0.44, 0.40]), np.array([0.235, 0.165]))
    L = float(np.linalg.norm(p1 - p0))
    turned(k, p0, p1, [(-0.012, 0.004), (0.004, 0.030), (0.034, 0.042), (0.064, 0.030), (0.074, 0.019), (L - 0.12, 0.018), (L, 0.004)], "silver")


def waved(pts, s, n, amp=0.042, phase=0.0):
    """A guide with the shared finger wave: down and up along the head, higher on the crests."""
    P = guide(pts, 60)
    az = np.degrees(np.arctan2(P[:, 0] * s, P[:, 1]))
    az = np.where(az < -20, az + 360, az)
    T = unit(np.gradient(P, axis=0))
    N = w.HEAD.normal(P, 0.08)
    S = np.cross(N, T) * s
    a = 2 * math.pi * (az - 38) / 62 + phase
    k = smooth((az - 18) / 25) * (1 - smooth((az - 135) / 30))
    P = P + S * (np.sin(a) * amp * k)[:, None] + N * (np.cos(a) * amp * 0.32 * k)[:, None]
    return bends(P, n)


class Soft:
    """The kit with a lighter underside for the locks: where one shows between two waves it is no black slit."""

    def __init__(self, k):
        self.k, self.rand = k, k.rand

    def add(self, role, *a):
        self.k.add("hair" if role == "hairdark" else role, *a)


FULL = dict(root=0.55, tip=0.40, belly=0.5, sharp=2.2, under=False)


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.055, band=0.20, nt=30, ns=7, role="hairdark")

    soft = Soft(k)

    def lay(pts, s, width, thick=0.045, n=10, role="hair", amp=0.042, **kw):
        tress(soft, waved([(s * a, e, h) for a, e, h in pts], s, n, amp), width, thick, role, **{**FULL, **kw})

    for s in (1, -1):
        # the hairline under the waves, from the forehead to the front of the ear: skin meets hair, not a shadow
        lay([(22, 40, -0.004), (42, 31, 0.026), (56, 20, 0.032), (68, 11, 0.030), (82, 7, 0.030)], s, 0.17, 0.028, 8, amp=0, prof=4, root=0.5, tip=0.12)
        # the nape: along its edge from behind the ear, and from below
        lay([(104, 4, 0.010), (122, -10, 0.034), (142, -22, 0.036), (166, -22, 0.04)], s, 0.24, 0.038, 8, amp=0, root=0.5)
        lay([(138, -18, -0.006), (153, -25, 0.022), (172, -24, 0.03)], s, 0.18, 0.030, 6, amp=0, prof=4, root=0.35)
        # the back, from the crown down into the knot
        lay([(-14, 78, 0.012), (85, 79, 0.052), (138, 60, 0.062), (160, 30, 0.062), (174, -4, 0.05)], s, 0.38, 0.052, 11, ridge=0.3 * s)
        # the waves (they start past the parting: the two sides close it), the upper first; under the seam of the upper two a flat one
        lay([(52, 53, 0.030), (90, 42, 0.050), (124, 23, 0.052), (150, 4, 0.045)], s, 0.28, 0.040, 8, amp=0)
        lay([(-6, 66, 0.012), (48, 66, 0.058), (95, 53, 0.060), (128, 35, 0.060), (152, 12, 0.062), (172, -10, 0.05)], s, 0.39, 0.055, 15,
            ridge=0.3 * s, under=True)
        lay([(-4, 55, 0.012), (32, 51, 0.060), (66, 37, 0.070), (98, 23, 0.074), (128, 10, 0.070), (152, -5, 0.066), (170, -16, 0.05)], s,
            0.33, 0.058, 16, ridge=0.3 * s, under=True)
        lay([(-2.5, 46, 0.006), (18, 42, 0.040), (42, 31, 0.046), (66, 15, 0.062), (90, 4, 0.090), (114, -1, 0.080), (138, -12, 0.064),
             (162, -19, 0.05)], s, 0.27, 0.052, 17, ridge=0.35 * s, under=True)
        # thin ones that ride on the waves and catch the light
        lay([(14, 56, 0.04), (44, 52, 0.086), (84, 39, 0.102), (118, 21, 0.108), (150, 1, 0.080)], s, 0.095, 0.026, 11, "hairlight", prof=3,
            root=0.15, tip=0.15)
        lay([(30, 38, 0.04), (54, 28, 0.094), (82, 14, 0.120), (112, 7, 0.116), (142, -7, 0.080)], s, 0.075, 0.024, 10, prof=3,
            root=0.15, tip=0.15, role="hairlight" if s > 0 else "hair")
    # the back's middle, over the end of the parting
    tress(k, guide([(0, 74, 0.025), (180, 88, 0.072), (183, 70, 0.086), (184, 45, 0.092), (181, 15, 0.080), (180, -6, 0.05)], 11), 0.24, 0.046,
          **{**FULL, "root": 0.2, "ridge": 0.4})
    core(k)
    coil(k)
    pin(k)
    # one long strand beside each cheek
    for s, top, z in ((1, 40, -0.56), (-1, 42, -0.50)):
        H = guide([(s * 9, top + 8, 0.02), (s * 25, top + 1, 0.078), (s * 43, 28, 0.088), (s * 53, 13, 0.098)], 7)
        D = [V(s * r * math.sin(math.radians(a)), r * math.cos(math.radians(a)), h) for a, h, r in
             ((62, -0.02, 0.632), (67, -0.14, 0.630), (59, -0.27, 0.622), (46, -0.38, 0.632), (46, z + 0.07, 0.636), (55, z, 0.625))]
        P = bends(spline(np.vstack([H, D]), 60), 19)
        k.lock(P, 0.165, 0.042, root=0.3, tip=0.08, belly=0.45, prof=5)
    return k
