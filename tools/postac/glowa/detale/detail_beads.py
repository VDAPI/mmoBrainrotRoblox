"""detail_beads: thin temple braids in the hair's colour with carved gold and silver beads: two on the character's left, a
long one with a stone set in its big bead and a short one by the ear, and one on the right. Each starts as a flat fan of
hair combed off the temple, its rim under the skin (it holds on a bald or shaven head too), gathered in a small knot; the
braid lies along the cheek and curves in under the jaw, just clear of the broadest of the eight faces. A thin thong ties
the knots together round the back of the head: under the hair, but on a bald head it is what holds the braids.

A braid is an ear of plump lobes, left and right in turns, each tucked under the one before: two chains of cheap closed
pieces that read as a plait from every side."""

import math

import numpy as np
from wlosy import HEAD, Kit, V, smooth, unit, vertex_normals

from detale.detail_circlet import tube
from fryzury.hair_long import spline

WIDTH, PITCH = 0.088, 0.091  # a braid's width; how far down the next pair of lobes sits


class Line:
    """A hanging line through (y, z, x) keys on one side of the head, and its frame: down, out, across."""

    def __init__(self, side, keys):
        self.P = spline([V(side * x, y, z) for y, z, x in keys], 120)
        self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.P, axis=0), axis=-1))])
        self.T = unit(np.gradient(self.P, axis=0))
        self.out = unit(V(side, 0.75, 0))
        self.len = float(self.s[-1])

    def __call__(self, s):
        C = V(*(np.interp(s, self.s, self.P[:, i]) for i in range(3)))
        T = unit(V(*(np.interp(s, self.s, self.T[:, i]) for i in range(3))))
        U = unit(self.out - T * (self.out @ T))
        return C, T, U, np.cross(T, U)


def lobe(k, A, B, U, half, deep, u0, v0, v1):
    """A plump strand from A to its point B: four-sided, open at A (that end is inside the lobe before)."""
    D = unit(B - A)
    U = unit(U - D * (U @ D))
    S = np.cross(D, U)
    rows = []
    for f, r in ((0.0, 0.62), (0.46, 1.0)):
        C = A + (B - A) * f
        rows += [C + U * deep * r, C + S * half * r, C - U * deep * r, C - S * half * r]
    v = np.array(rows + [B])
    f = [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)] + [(4 + j, 4 + (j + 1) % 4, 8) for j in range(4)]
    us = u0 + np.array([0.06, 0.12, 0.06, 0.0])
    uv = np.stack([np.concatenate([us, us, [u0 + 0.06]]), np.concatenate([[v0] * 4, [(v0 + v1) / 2] * 4, [v1]])], -1)
    k.closed("hair", v, uv, f)


def root(k, line, half, back=0.03, high=0.155):
    """Where a braid starts: hair combed flat off the skin from a rounded, sunk rim into a knot at the line's start."""
    C, T, U, S = line(0.0)
    skin = HEAD.snap(C[None])[0]
    top = skin + V(0, -back, high)
    cols, rows = (-1, -0.8, -0.4, 0, 0.4, 0.8, 1), (0.0, 0.16, 0.58, 1.0)
    P, lift, uv = [], [], []
    for t in rows:
        for j, c in enumerate(cols):
            w = half * (1 - 0.66 * smooth(t))
            rim = abs(c) == 1 or t == 0
            P.append(top + (skin - top) * t + V(0, c * w, (0.022 * (j % 2) - 0.060 * c * c) * (1 - t)))
            lift.append(-0.025 if rim else (0.020 if j % 2 else 0.006) * smooth(t / 0.5 + 0.1) + 0.016 * t)
            uv.append((0.5 + c * half * 2.4, 0.86 - 0.12 * t))
    P = HEAD.snap(np.array(P))
    P = P + HEAD.normal(P, 0.03) * np.array(lift)[:, None]
    f = [(i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7) for i in range(3) for j in range(6)]
    q = P[list(f[9])]
    if np.cross(q[1] - q[0], q[2] - q[0]) @ U < 0:
        f = [a[::-1] for a in f]
    k.add("hair", P, vertex_normals(P, f), np.array(uv), f)
    v, uv = [], []  # the knot: a strand wound once round, a little askew
    for h, q in ((-0.026, 0.55), (-0.010, 1.0), (0.012, 1.0), (0.030, 0.55)):
        for j in range(7):
            a = j * 2 * math.pi / 7
            v.append(C + T * (h + 0.008 * math.sin(a)) + (U * math.cos(a) * 0.036 + S * math.sin(a) * 0.044) * q)
            uv.append((0.3 + h * 4, 0.30 + 0.06 * abs(j - 3)))
    f = [(i * 7 + j, i * 7 + (j + 1) % 7, i * 7 + 7 + (j + 1) % 7, i * 7 + 7 + j) for i in range(3) for j in range(7)]
    k.closed("hair", np.array(v), np.array(uv), f)


def plait(k, line, width, beads):
    """The braid down to the last bead, a tuft under it; lobes that a bead would hide are left out."""
    end = beads[-1][0]
    n = int(end / PITCH * WIDTH / width)
    step = end / n
    for i in range(n):
        for h, a in ((0, 1), (0.5, -1)):
            s = (i + h) * step
            if any(b - l / 2 < s + 0.35 * step and s + 1.25 * step < b + l / 2 for b, l in beads):
                continue
            w = width * (0.66 + 0.34 * smooth(s / 0.16))
            C, _, U, S = line(s)
            D = line(min(s + 1.75 * step, end + 0.02))[0]
            v = 0.80 - 0.45 * s / line.len
            lobe(k, C + S * a * w * 0.30, D + S * a * w * 0.04, U, w * 0.42, w * 0.42, 0.21 * i + h, v, v - 0.10)
    C, T, U, S = line(end)
    r = width * 0.5
    v, uv = [], []
    for d, q in ((0.0, 0.55), (0.075, 0.98)):
        v += [C + T * d + (U * math.cos(a) + S * math.sin(a)) * r * q for a in np.arange(5) * 2 * math.pi / 5]
        uv += [(0.1 * j, 0.45 - 3 * d) for j in range(5)]
    v.append(C + T * 0.20 + S * 0.012)
    uv.append((0.25, 0.03))
    f = [(j, (j + 1) % 5, 5 + (j + 1) % 5, 5 + j) for j in range(5)] + [(5 + j, 5 + (j + 1) % 5, 10) for j in range(5)]
    k.closed("hair", np.array(v), np.array(uv), f)


def bead(k, line, s, radius, height, role, profile, n=7, cut=False):
    """A turned bead round the braid, its bands crisp; `cut` = every row turned half a step: carved into diamonds."""
    C, T, U, S = line(s)
    R = []
    for i, (h, r) in enumerate(profile):
        a = (np.arange(n) + (0.5 * i if cut else 0.5)) * 2 * math.pi / n
        R.append(C + T * h * height + (np.cos(a)[:, None] * U + np.sin(a)[:, None] * S) * radius * r)
    for i in range(len(R) - 1):
        a, b = R[i], R[i + 1]
        if cut:
            tris = []
            for j in range(n):
                q = (j + 1) % n
                tris += [(a[j], a[q], b[j]), (a[q], b[q], b[j])]
            for t in tris:
                t = np.array(t)
                m = np.cross(t[1] - t[0], t[2] - t[0])
                o = t.mean(0) - C
                if m @ (o - T * (o @ T)) < 0:
                    t, m = t[::-1], -m
                k.add(role, t, np.repeat(unit(m)[None], 3, 0), np.full((3, 2), 0.5), [(0, 1, 2)])
        else:  # round about, a sharp edge between the bands
            v = np.concatenate([a, b])
            f = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]
            p = v[list(f[0])]
            o = p.mean(0) - C
            if np.cross(p[1] - p[0], p[2] - p[0]) @ (o - T * (o @ T)) < 0:
                f = [q[::-1] for q in f]
            k.add(role, v, vertex_normals(v, f), np.full((len(v), 2), 0.5), f)


WAISTED = ((-0.5, 0.70), (-0.38, 1.06), (-0.20, 0.86), (0.20, 0.86), (0.38, 1.06), (0.5, 0.70))
CARVED = ((-0.5, 0.66), (-0.20, 1.0), (0.20, 1.0), (0.5, 0.66))
SPACER = ((-0.5, 0.80), (-0.05, 1.0), (0.05, 1.0), (0.5, 0.80))


def stone(k, line, s, off, w, h):
    """A cut stone in a collar on the bead's outer face."""
    C, T, U, S = line(s)
    a = np.arange(6) * math.pi / 3

    def ring(r, y):
        return C + U * (off + y) + S * (np.sin(a) * w * r)[:, None] + T * (np.cos(a) * h * r)[:, None]

    def flat(role, a_, b_):
        for j in range(6):
            q = (j + 1) % 6
            p = np.array([a_[j], a_[q], b_[q], b_[j]])
            m = np.cross(p[1] - p[0], p[2] - p[0])
            if m @ (p.mean(0) - C - U * (off - 0.05)) < 0:
                p, m = p[::-1], -m
            k.add(role, p, np.repeat(unit(m)[None], 4, 0), np.full((4, 2), 0.5), [(0, 1, 2, 3)])
    flat("gold", ring(1.45, -0.018), ring(1.22, 0.010))
    flat("gem", ring(1.10, 0.004), ring(0.55, 0.020))
    top = ring(0.55, 0.020)
    f = tuple(range(6))
    if np.cross(top[1] - top[0], top[2] - top[0]) @ U < 0:
        f = f[::-1]
    k.add("gem", top, np.repeat(U[None], 6, 0), np.full((6, 2), 0.5), [f])


def thong(k, sides=28):
    """From the knot on the left round the back to the knot on the right, on the skin."""
    a = np.radians(np.linspace(-68, -291, sides))
    z = 0.262 - 0.085 * np.sin(np.linspace(0, math.pi, sides)) ** 2
    D = np.stack([np.sin(a), np.cos(a), np.zeros(sides)], -1)
    P = HEAD.shoot(np.stack([z * 0, z * 0, z], -1), D)
    N = HEAD.normal(P, 0.05)
    lift = 0.007 + 0.030 * np.exp(-np.minimum(np.arange(sides), np.arange(sides)[::-1]) / 1.2)  # over the knots
    tube(k, P + N * lift[:, None], N, 0.015, "leather", 4, math.pi / 4)


def build():
    k = Kit(7)
    thong(k)
    # the left, long: a spacer, the big bead with the stone, a carved silver one over the tuft
    a = Line(-1, ((0.205, 0.255, 0.478), (0.190, 0.150, 0.522), (0.174, 0.000, 0.550), (0.170, -0.140, 0.534),
                  (0.180, -0.280, 0.494), (0.200, -0.420, 0.436), (0.226, -0.560, 0.384)))
    root(k, a, 0.088)
    plait(k, a, WIDTH, ((0.250, 0.04), (0.440, 0.120), (0.670, 0.085)))
    bead(k, a, 0.250, 0.056, 0.040, "silver", SPACER, n=6)
    bead(k, a, 0.440, 0.064, 0.120, "gold", WAISTED)
    stone(k, a, 0.440, 0.062, 0.026, 0.034)
    bead(k, a, 0.670, 0.058, 0.085, "silver", CARVED, cut=True)
    # the left, short, before the ear
    b = Line(-1, ((0.092, 0.225, 0.518), (0.080, 0.130, 0.549), (0.068, 0.000, 0.566), (0.064, -0.140, 0.548),
                  (0.072, -0.280, 0.526), (0.088, -0.420, 0.474)))
    root(k, b, 0.076)
    plait(k, b, WIDTH * 0.86, ((0.240, 0.090), (0.470, 0.062)))
    bead(k, b, 0.240, 0.053, 0.090, "silver", WAISTED)
    bead(k, b, 0.470, 0.050, 0.062, "gold", CARVED, cut=True)
    # the right one
    c = Line(1, ((0.165, 0.250, 0.496), (0.150, 0.150, 0.536), (0.136, 0.000, 0.560), (0.132, -0.140, 0.542),
                 (0.142, -0.280, 0.514), (0.162, -0.420, 0.456), (0.188, -0.540, 0.402)))
    root(k, c, 0.100)
    plait(k, c, WIDTH, ((0.330, 0.085), (0.405, 0.04), (0.640, 0.085)))
    bead(k, c, 0.330, 0.061, 0.085, "gold", CARVED, cut=True)
    bead(k, c, 0.400, 0.055, 0.040, "silver", SPACER, n=6)
    bead(k, c, 0.640, 0.060, 0.085, "gold", WAISTED)
    return k
