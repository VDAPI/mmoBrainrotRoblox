"""hair_k_lowpony ("Niska kitka"), a woman's: smooth hair from a soft parting on the character's left (-X), drawn over the
tops of the ears down to the nape and tied there with a leather band; a long soft tail leaves the band down the back,
widens toward its lower third and ends in uneven points. A loose lock hangs before each ear, the right one longer.

The locks on the head are guides over the skull (azimuth, elevation, lift: 0 = the front, 90 = +X, 180 = the back) that end
in the band (`drawn`). The tail is a bundle round one middle line (`tail_lock`) that runs clear of every outfit's collar and
cape: the capes reach y -0.45 at z -0.7, -0.57 at -1.1 and -0.64 at -1.5, so the tail's inner side stays behind these."""
import math

import numpy as np

import wlosy as w
from fryzury.hair_bob import tress
from fryzury.hair_long import spline
from fryzury.hair_short import guide, strand
from fryzury.hair_slicked import at, bends
from wlosy import V, smooth, unit

LINE = w.Hairline({-180: -0.335, -150: -0.300, -124: -0.120, -110: 0.080, -96: 0.150, -84: 0.090, -76: 0.050, -68: 0.100,
                   -56: 0.215, -40: 0.325, -20: 0.392, 0: 0.390, 20: 0.375, 38: 0.330, 56: 0.215, 68: 0.100, 76: 0.050,
                   84: 0.090, 96: 0.150, 110: 0.080, 124: -0.120, 150: -0.300}, mirror=False)


class Soft:
    """The kit with a lighter underside for the locks: where one shows between two waves it is no black slit."""

    def __init__(self, k):
        self.k, self.rand = k, k.rand

    def add(self, role, *a):
        self.k.add("hair" if role == "hairdark" else role, *a)


# the tail's middle line: out of the nape, through the band, down the back in a slow S
TAIL = np.array([(0, -0.500, -0.160), (0, -0.585, -0.205), (0.000, -0.668, -0.290), (0.012, -0.735, -0.400), (0.050, -0.770, -0.540),
                 (0.095, -0.778, -0.720), (0.090, -0.790, -0.920), (0.030, -0.822, -1.110), (-0.050, -0.862, -1.290),
                 (-0.085, -0.870, -1.450), (-0.040, -0.862, -1.620)])
N = 300
CURVE = spline(TAIL, N)
TIE = 0.115  # where on it (0..1) the band sits


def tail(t):
    t = np.clip(np.asarray(t, float), 0, 1) * (N - 1)
    return np.stack([np.interp(t, np.arange(N), CURVE[:, i]) for i in range(3)], -1)


BAND = tail(TIE)
AXIS = unit(tail(TIE + 0.02) - tail(TIE - 0.02))


def tail_lock(k, a, width, thick, stop, role="hair", begin=0.03, r=1.0, fan=0.0, sway=0.0, ph=0.0, n=14, turn=0.0,
              over=0.0, kick=0.0, **kw):
    """A lock of the tail at the angle `a` round it (0 = +X, 90 = its outer side), `r` = how far out; `fan` moves its end
    aside and `kick` off the back, `sway` = its own wave, `turn` = how far (deg) it winds round, `over` = over its
    neighbours."""
    s = np.linspace(0, 1, n)
    t = begin + (stop - begin) * (0.72 * s + 0.28 * s ** 2)  # more cuts at the band
    T = unit(tail(t + 0.015) - tail(t - 0.015))
    O = unit(np.cross(T, V(1, 0, 0)))
    O = O * np.sign(-O[:, 1:2])  # off the back
    S = np.broadcast_to(V(1, 0, 0), O.shape)
    x = [0, 0.15, 0.185, 0.25, 0.42, 0.62, 0.80, 0.92, 1]
    wide = np.interp(t, x, [0.075, 0.058, 0.120, 0.155, 0.185, 0.215, 0.195, 0.130, 0.05])
    deep = np.interp(t, x, [0.060, 0.056, 0.092, 0.108, 0.118, 0.120, 0.105, 0.070, 0.02])
    an = np.radians(a + turn * smooth((t - TIE) / 0.8))[:, None]
    side = fan * smooth((t - 0.40) / 0.60) ** 1.4 + sway * np.sin(t * 10.0 + ph) * smooth((t - 0.20) / 0.25)
    rise = over * smooth((t - max(begin, 0.15)) / 0.10) * (1 - 0.6 * smooth((t - 0.75) / 0.25)) + kick * smooth((t - 0.6) / 0.4) ** 1.5
    P = tail(t) + S * (np.cos(an) * wide[:, None] * r + side[:, None]) + O * (np.sin(an) * deep[:, None] * r + rise[:, None])
    up = unit(S * np.cos(an) * 0.8 + O * (np.sin(an) + 0.25))
    k.lock(P, width, thick, role=role, up=up, **{"tip": 0.02, "root": 0.36, "belly": 0.56, "flat": 0.4, "v": (0.84, 0.03), **kw})


def drawn(pts, n, r=0.085, past=0.03):
    """The guide over the skull, then off it into the band, on the side of the band it comes from."""
    P = guide(pts, 40)
    d = P[-1] - BAND
    d = unit(d - AXIS * (d @ AXIS))
    P = np.vstack([P[::5], BAND - AXIS * 0.075 + d * (r + 0.020), BAND + AXIS * past + d * r * 0.55])
    return bends(spline(P, 80), n)


def build(seed=23):
    k = w.Kit(seed)
    k.cap(LINE, top=0.040, band=0.20, nt=26, ns=6, role="hairdark")

    soft = Soft(k)

    def lay(pts, width, thick=0.046, n=10, role="hair", **kw):
        tress(soft, drawn(pts, n), width, thick, role, **{"root": 0.50, "tip": 0.26, "belly": 0.48, "sharp": 1.7, **kw})

    # the nape: from behind the ear along the edge, and from below, up into the band
    for s in (1, -1):
        lay([(s * 150, -27, -0.012), (s * 161, -26, 0.024), (s * 171, -23, 0.040)], 0.19, 0.034, 6, root=0.45)
        lay([(s * 106, 9, -0.012), (s * 120, -5, 0.026), (s * 138, -16, 0.034), (s * 160, -20, 0.045)], 0.25, 0.040, 9, root=0.25, belly=0.6)
    # the right, bigger side, from the parting: the lowest runs along the hairline over the ear
    lay([(56, 21, -0.012), (74, 17, 0.028), (96, 17, 0.034), (122, 5, 0.040), (152, -12, 0.050)], 0.20, 0.038, 11, root=0.35)
    lay([(-23, 46, -0.008), (4, 45, 0.046), (34, 37, 0.050), (68, 25, 0.050), (100, 20, 0.052), (130, 6, 0.054), (157, -10, 0.056)],
        0.30, 0.050, 15, ridge=-0.3)
    lay([(-28, 55, -0.022), (-10, 58, 0.026), (14, 57, 0.058), (52, 47, 0.060), (92, 36, 0.060), (128, 18, 0.060), (158, -5, 0.060)], 0.35, 0.052, 14, ridge=-0.3)
    lay([(-38, 65, -0.022), (-14, 71, 0.030), (26, 72, 0.060), (78, 61, 0.062), (122, 43, 0.062), (151, 17, 0.062), (169, -5, 0.062)], 0.37, 0.052, 13, ridge=0.2)
    # the left side
    lay([(-50, 27, -0.012), (-73, 17, 0.028), (-96, 17, 0.034), (-122, 5, 0.040), (-152, -12, 0.050)], 0.20, 0.038, 11, root=0.35)
    lay([(-22, 46, -0.012), (-47, 37, 0.044), (-72, 26, 0.050), (-101, 21, 0.052), (-130, 6, 0.054), (-157, -10, 0.056)], 0.29, 0.050, 14,
        ridge=0.3)
    lay([(-27, 55, -0.024), (-42, 53, 0.020), (-64, 48, 0.056), (-97, 37, 0.060), (-130, 18, 0.060), (-159, -5, 0.060)], 0.34, 0.052, 13, ridge=0.3)
    lay([(-34, 65, -0.026), (-58, 66, 0.022), (-88, 61, 0.056), (-124, 44, 0.062), (-152, 17, 0.062), (-170, -5, 0.062)], 0.35, 0.052, 12, ridge=-0.2)
    # the back, off the crown
    lay([(-50, 70, -0.026), (-60, 82, 0.026), (165, 78, 0.062), (174, 60, 0.070), (177, 30, 0.072), (179, 0, 0.066)], 0.38, 0.054, 12, ridge=0.3)
    for s in (1, -1):  # under the seams beside it
        lay([(s * 110, 72, 0.030), (s * 150, 48, 0.046), (s * 164, 20, 0.050), (s * 172, -4, 0.055)], 0.26, 0.044, 9)
    # narrow ones over the seams that catch the light
    for pts, wd, role in (
            ([(-14, 51, 0.03), (24, 49, 0.100), (66, 37, 0.108), (104, 28, 0.108), (138, 8, 0.100), (161, -9, 0.080)], 0.110, "hairlight"),
            ([(10, 66, 0.03), (60, 56, 0.102), (108, 40, 0.108), (142, 18, 0.106), (164, -5, 0.086)], 0.090, "hair"),
            ([(-40, 50, 0.03), (-74, 41, 0.102), (-108, 28, 0.106), (-140, 8, 0.100), (-162, -9, 0.080)], 0.095, "hair"),
            ([(-120, 72, 0.02), (-150, 58, 0.078), (-163, 32, 0.092), (-172, 0, 0.082)], 0.120, "hairlight")):
        lay(pts, wd, 0.030, 12, role, root=0.15, tip=0.15, arch=12, under=False)  # the edges sink into the locks below

    # the tail: a dark core, the two sides, two big outer ones, one that crosses them, thin ones off the edges
    tail_lock(k, 270, 0.36, 0.090, 0.84, "hairdark", r=0.45, flat=0.9, n=11)
    tail_lock(k, 182, 0.31, 0.100, 0.85, fan=-0.13, sway=0.014, n=17)
    tail_lock(k, -2, 0.31, 0.100, 0.91, fan=0.14, sway=0.014, ph=1.0, n=18)
    tail_lock(k, 48, 0.32, 0.086, 0.95, fan=0.08, sway=0.018, ph=0.2, n=18, turn=16)
    tail_lock(k, 118, 0.35, 0.090, 1.00, "hairlight", fan=-0.03, sway=0.020, n=19, turn=18, over=0.012)
    tail_lock(k, 25, 0.175, 0.052, 0.90, fan=-0.12, begin=0.17, turn=150, n=15, root=0.12, over=0.055)
    tail_lock(k, 150, 0.120, 0.040, 0.80, fan=0.10, begin=0.30, turn=-70, n=11, root=0.12, over=0.048)
    tail_lock(k, 182, 0.090, 0.034, 0.72, r=1.30, fan=-0.19, begin=0.24, n=10, prof=3)
    tail_lock(k, 0, 0.090, 0.034, 0.78, r=1.30, fan=0.20, begin=0.24, n=10, prof=3)
    # the band: a broad strip of leather between two thin cords
    k.ring(BAND, AXIS, 0.132, 0.120, "leather", 14)
    for d in (-1, 1):
        k.ring(BAND + AXIS * 0.052 * d, AXIS, 0.143, 0.026, "gold", 14)

    # a loose lock before each ear, off the lowest sweep, bending in to the cheek and out again
    def loose(head, down, width, n):
        P = spline(np.vstack([guide(head, 5), [at(*q) for q in down]]), 60)
        k.lock(bends(P, n), width, 0.038, root=0.25, belly=0.45, tip=0.03)

    loose([(24, 45, 0.03), (43, 36, 0.080), (58, 23, 0.075)], [(66, 0.02, 0.585), (68, -0.13, 0.600), (61, -0.28, 0.585), (52, -0.42, 0.580),
                                                              (53, -0.55, 0.600)], 0.135, 14)
    loose([(-38, 42, 0.03), (-51, 33, 0.074), (-61, 20, 0.066)], [(-67, 0.01, 0.575), (-68, -0.12, 0.590), (-62, -0.24, 0.580), (-60, -0.35, 0.595)],
          0.105, 12)

    # short hairs that break the edge: one on the forehead, three off the nape down the neck
    strand(k, guide([(-24, 47, 0.01), (-36, 38, 0.034), (-46, 28, 0.022), (-51, 17, 0.010)], 6), 0.075, 0.022, "hair", root=0.3, belly=0.45,
           tip=0.05, arch=0.5, prof=3)
    for head, down, wd in (([(128, -2, 0.00), (136, -17, 0.034)], [(143, -0.32, 0.415), (148, -0.43, 0.365)], 0.115),
                           ([(-138, -8, 0.00), (-145, -22, 0.034)], [(-150, -0.36, 0.375), (-147, -0.47, 0.350)], 0.125),
                           ([(-120, 4, 0.00), (-126, -10, 0.034)], [(-131, -0.26, 0.460), (-136, -0.36, 0.385)], 0.090)):
        P = spline(np.vstack([guide(head, 4), [at(*q) for q in down]]), 60)
        k.lock(bends(P, 7), wd, 0.024, root=0.15, belly=0.5, tip=0.04, prof=3, flat=0.4)
    return k
