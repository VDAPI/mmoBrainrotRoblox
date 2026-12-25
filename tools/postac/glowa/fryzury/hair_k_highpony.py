"""hair_k_highpony ("Wysoka kitka", a woman's hairstyle): everything is drawn tight up to a leather thong on the crown; a
long full tail springs up out of it, arcs over behind the head and falls in one big S to the shoulder blades, its ends
flicked out. A fringe slants from the parting (+X) to the left temple, a long lock hangs before each ear.

Unlike hair_ponytail (a tie on the back of the head, a plain narrow tail) the tail rises over the head's outline, so it
shows from the front too. The tail is a bundle round one middle line; the locks on the head run the short way to the tie."""
import math

import numpy as np

import wlosy as w
from fryzury.hair_long import spline
from fryzury.hair_short import guide, strand
from fryzury.hair_slicked import at, bends, tress
from wlosy import V, smooth, unit

LINE = w.Hairline({-180: -0.335, -150: -0.300, -124: -0.120, -110: 0.080, -96: 0.150, -84: 0.080, -76: 0.020, -68: 0.090,
                   -56: 0.210, -40: 0.320, -20: 0.375, 0: 0.390, 20: 0.395, 38: 0.355, 56: 0.215, 68: 0.090, 76: 0.020,
                   84: 0.080, 96: 0.150, 110: 0.080, 124: -0.120, 150: -0.300}, mirror=False)
FOOT = w.on_head(180, 63)
OUT = unit(V(0, -0.62, 0.78))  # where the neck of hair points
# the tail's middle line: out of the head, through the tie, up and over, down the back in an S
TAIL = np.array([FOOT - OUT * 0.05, FOOT + OUT * 0.030, FOOT + OUT * 0.115, (0.020, -0.475, 0.706), (0.065, -0.600, 0.668),
                 (0.130, -0.705, 0.545), (0.185, -0.760, 0.350), (0.200, -0.755, 0.120), (0.130, -0.750, -0.120),
                 (-0.010, -0.790, -0.350), (-0.140, -0.860, -0.580), (-0.165, -0.855, -0.820), (-0.060, -0.810, -1.050),
                 (0.090, -0.840, -1.230), (0.230, -0.930, -1.340)])
N = 300
CURVE = spline(TAIL, N)
TIE = 0.047  # where on it (0..1) the tie sits
# how much of a lock's cuts lie up to each point: by length, and more where the line turns (the arc over the tie)
_d = np.linalg.norm(np.diff(CURVE, axis=0), axis=-1)
_turn = np.concatenate([[0], np.linalg.norm(np.diff(unit(np.diff(CURVE, axis=0)), axis=0), axis=-1)])
_turn = np.convolve(_turn, np.ones(25) / 25, "same") * np.interp(np.linspace(0, 1, N - 1), [0, 0.02, 0.05, 0.30, 0.40], [0, 0, 1, 1, 0.6])
CUTS = np.concatenate([[0], np.cumsum(_d / _d.sum() + 1.5 * _turn / _turn.sum())])


def tail(t):
    t = np.clip(np.asarray(t, float), 0, 1) * (N - 1)
    return np.stack([np.interp(t, np.arange(N), CURVE[:, i]) for i in range(3)], -1)


def tail_lock(k, a, width, thick, stop, role="hair", begin=0.025, r=1.0, fan=0.0, sway=0.0, ph=0.0, n=14, turn=0.0,
              over=0.0, **kw):
    """A lock of the tail at the angle `a` round it (0 = +X, 90 = its outer side), `r` = how far out; `fan` moves its end
    aside, `sway` = its own wave, `turn` = how far (deg) it winds round the tail, `over` = studs over its neighbours."""
    s = np.linspace(0, 1, n)
    q = np.linspace(0, 1, N)
    t = np.interp(np.interp(begin, q, CUTS) * (1 - s) + np.interp(stop, q, CUTS) * s, CUTS, q)
    T = unit(tail(t + 0.015) - tail(t - 0.015))
    O = unit(np.cross(T, V(1, 0, 0)))  # the arc's outer side: up at the tie, off the back further down
    S = np.cross(O, T)
    S = S * np.sign(S[:, :1])
    at = [0, TIE, 0.09, 0.16, 0.28, 0.45, 0.62, 0.80, 1]
    wide = np.interp(t, at, [0.070, 0.050, 0.120, 0.180, 0.215, 0.205, 0.195, 0.135, 0.03])
    deep = np.interp(t, at, [0.070, 0.050, 0.070, 0.090, 0.110, 0.120, 0.115, 0.080, 0.02])
    an = np.radians(a + turn * smooth((t - TIE) / 0.8))[:, None]
    side = fan * smooth((t - 0.45) / 0.55) ** 1.4 + sway * np.sin(t * 9.0 + ph) * smooth((t - 0.16) / 0.25)
    rise = over * smooth((t - max(begin, TIE - 0.02)) / (0.12 if begin > TIE else 0.06)) * (1 - 0.6 * smooth((t - 0.75) / 0.25))
    P = tail(t) + S * (np.cos(an) * wide[:, None] * r + side[:, None]) + O * (np.sin(an) * deep[:, None] * r + rise[:, None])
    up = unit(S * np.cos(an) * 0.8 + O * (np.sin(an) + 0.25))
    kw = {"tip": 0.02, "root": 0.38, "belly": 0.40, "flat": 0.4, "v": (0.84, 0.03), **kw}
    k.lock(P, width, thick, role=role, up=up, **kw)


def draw(k, az, el, width, thick=0.050, lift=0.030, bow=0.0, role="hair", n=8, end=0.11, high=0.066, root_w=0.45, **kw):
    """A lock from the hairline (azimuth, elevation) up into the tie the short way, `bow` = how far (rad) it swings
    aside on the way; it lies `lift` over the scalp and climbs the neck of hair at its end."""
    a, e = math.radians(az), math.radians(el)
    A, B = V(math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)), unit(FOOT)
    th = math.acos(np.clip(A @ B, -1, 1))
    s = np.linspace(0, 1, 40)
    g = s[:, None] * (th - end)
    D = (np.sin(th - g) * A + np.sin(g) * B) / math.sin(th)
    D = unit(D + unit(np.cross(A, B)) * (bow * np.sin(np.pi * s ** 0.8))[:, None])
    P = w.HEAD.shoot(np.zeros_like(D), D)
    left = (1 - s) * (th - end)
    h = -0.012 + (lift + 0.012) * smooth(s / 0.28) + (high - lift) * smooth(1 - left / 0.30) ** 1.5
    P = P + w.HEAD.normal(P, 0.05) * h[:, None]
    strand(k, spline(P[::3], n), width, thick, role, **{"root": root_w, "tip": 0.26, "belly": 0.42, **kw})


def build(seed=17):
    k = w.Kit(seed)
    k.cap(LINE, top=0.038, band=0.22, nt=20, ns=6, role="hairdark")
    # big locks all round up into the tie
    for az, el, wd, bow, lift, role in (
            (180, -33, 0.27, 0.05, 0.026, "hair"), (152, -29, 0.27, -0.04, 0.026, "hair"), (-151, -28, 0.28, 0.06, 0.026, "hair"),
            (126, -11, 0.27, -0.06, 0.028, "hair"), (-126, -11, 0.26, 0.07, 0.028, "hair"),
            (101, 12, 0.27, -0.10, 0.030, "hair"), (-101, 12, 0.27, 0.10, 0.030, "hairlight"),
            (73, 6, 0.27, -0.16, 0.032, "hair"), (-73, 6, 0.27, 0.16, 0.032, "hair"),
            (54, 24, 0.29, -0.12, 0.040, "hair"), (-50, 28, 0.32, 0.12, 0.040, "hair"),
            (31, 43, 0.28, -0.05, 0.044, "hair"), (-18, 46, 0.34, 0.08, 0.044, "hair")):
        draw(k, az, el, wd, 0.050, lift, bow, role, n=8, root_w=0.45 if abs(az) < 90 else 0.75)
    # middle ones across the seams
    for az, el, wd, bow, lift, role in (
            (166, -31, 0.11, 0.05, 0.062, "hairlight"), (-139, -20, 0.11, 0.00, 0.062, "hair"), (114, 0, 0.12, -0.02, 0.064, "hair"),
            (-88, 16, 0.12, 0.10, 0.066, "hair"), (64, 15, 0.12, -0.16, 0.068, "hair"), (42, 33, 0.11, -0.12, 0.078, "hair")):
        draw(k, az, el, wd, 0.034, lift, bow, role, tip=0.2, prof=3 if wd < 0.12 else 5)

    # the fringe: from the parting across the forehead to the left temple, in steps
    def lay(pts, width, thick=0.05, n=9, role="hair", **kw):
        strand(k, guide(pts, n), width, thick, role, **{"root": 0.40, "tip": 0.05, "belly": 0.45, **kw})

    lay([(20, 56, -0.01), (-6, 54, 0.085), (-34, 44, 0.105), (-58, 27, 0.075), (-70, 8, 0.040)], 0.25, 0.050, 10, ridge=0.3)
    lay([(26, 48, -0.01), (10, 47, 0.080), (-14, 38, 0.092), (-36, 25, 0.055), (-49, 12, 0.026)], 0.22, 0.046, 10)
    lay([(27, 43, -0.01), (17, 41, 0.055), (2, 34, 0.055), (-14, 25, 0.024)], 0.13, 0.034, 8)
    lay([(23, 54, 0.02), (2, 52, 0.118), (-26, 42, 0.140), (-50, 25, 0.100), (-62, 11, 0.065)], 0.09, 0.028, 9, "hairlight", prof=3)
    lay([(30, 45, 0.0), (36, 38, 0.030), (41, 29, 0.020), (42, 20, 0.008)], 0.08, 0.024, 6, prof=3)
    # a long lock before each ear, bending in to the jaw and out again
    root = guide([(-42, 46, 0.04), (-57, 32, 0.075), (-65, 17, 0.055)], 4)
    strand(k, spline(np.vstack([root, [(-0.540, 0.215, -0.02), (-0.520, 0.270, -0.20), (-0.500, 0.315, -0.38), (-0.445, 0.355, -0.54),
                                       (-0.440, 0.375, -0.66), (-0.480, 0.385, -0.75)]]), 14),
           0.170, 0.046, "hair", root=0.35, belly=0.48, tip=0.03, arch=0.4)
    root = guide([(38, 45, 0.04), (55, 32, 0.070), (65, 17, 0.050)], 4)
    strand(k, spline(np.vstack([root, [(0.540, 0.205, -0.02), (0.515, 0.265, -0.18), (0.500, 0.305, -0.34), (0.450, 0.345, -0.48),
                                       (0.445, 0.365, -0.58), (0.480, 0.375, -0.66)]]), 13),
           0.150, 0.042, "hair", root=0.35, belly=0.48, tip=0.03, arch=0.4)

    # the tail: a dark core, the sides, the outer big ones (one lit), a middle one and thin ones on the edges
    tail_lock(k, 270, 0.32, 0.10, 0.80, "hairdark", r=0.45, flat=0.9, n=9)
    tail_lock(k, 184, 0.29, 0.085, 0.84, fan=-0.20, sway=0.012, n=18, belly=0.52)
    tail_lock(k, -4, 0.29, 0.085, 0.90, fan=0.21, sway=0.012, ph=1.0, n=19, belly=0.52)
    tail_lock(k, 50, 0.30, 0.075, 0.96, fan=0.07, sway=0.016, ph=0.2, n=19, turn=14, belly=0.52)
    tail_lock(k, 122, 0.33, 0.080, 1.00, "hairlight", fan=-0.04, sway=0.018, n=20, turn=14, over=0.012, belly=0.52)
    # one that crosses the others, from the right edge over to the left
    tail_lock(k, 25, 0.165, 0.050, 0.93, fan=-0.20, begin=0.20, turn=165, n=12, root=0.15, over=0.060)
    tail_lock(k, 184, 0.085, 0.032, 0.70, r=1.35, fan=-0.26, begin=0.20, n=8, prof=3)
    tail_lock(k, 0, 0.085, 0.032, 0.76, r=1.35, fan=0.28, begin=0.20, n=8, prof=3)
    # the thong: wound leather, its knotted ends hanging at the side
    c = tail(TIE)
    ax = unit(tail(TIE + 0.02) - tail(TIE - 0.02))
    k.ring(c - ax * 0.030, unit(ax + V(0.16, 0, 0)), 0.150, 0.066, "leather", 12)
    k.ring(c + ax * 0.034, unit(ax + V(-0.14, 0, 0)), 0.156, 0.064, "leather", 12)
    for dx, dy, long in ((0.0, 0.0, 1.0), (0.055, -0.055, 0.70)):
        q = c + V(-0.165 + dx, -0.02 + dy, 0.02)
        P = spline([q + V(0.05, 0.03, 0.01), q + V(-0.060, -0.025, 0.0), q + V(-0.125, -0.070, -0.12 * long), q + V(-0.145, -0.150, -0.27 * long),
                    q + V(-0.190, -0.200, -0.43 * long)], 7)
        k.lock(P, 0.048, 0.016, role="leather", tip=0.8, root=0.8, prof=3)
        k.ring(P[-1], P[-1] - P[-2], 0.026, 0.050, "gold", 6)

    # loose hairs at the nape and behind the ears: off the skull, down the neck, each its own length and way
    def slip(head, down, width, n=6):
        P = spline(np.vstack([guide(head, 4), [at(*q) for q in down]]), 60)
        tress(k, bends(P, n), width, 0.026, root=0.12, belly=0.50, tip=0.04, arch=0.9, prof=3)

    slip([(150, -10, 0.02), (156, -25, 0.050)], [(163, -0.40, 0.35), (171, -0.52, 0.315)], 0.120)
    slip([(175, -14, 0.02), (179, -28, 0.050)], [(183, -0.39, 0.36), (187, -0.46, 0.315)], 0.100)
    slip([(-153, -11, 0.02), (-159, -26, 0.050)], [(-167, -0.42, 0.34), (-164, -0.58, 0.330)], 0.120)
    slip([(130, 2, -0.01), (136, -14, 0.050)], [(144, -0.29, 0.455), (152, -0.36, 0.37)], 0.110)
    slip([(-129, 2, -0.01), (-136, -14, 0.050)], [(-143, -0.31, 0.44), (-139, -0.41, 0.35)], 0.110)
    slip([(104, 26, -0.01), (112, 9, 0.046)], [(118, -0.10, 0.565), (117, -0.24, 0.475)], 0.120, 7)
    slip([(-104, 26, -0.01), (-112, 9, 0.046)], [(-118, -0.08, 0.570), (-121, -0.18, 0.525)], 0.115, 7)
    return k
