"""hair_sidetail ("Kucyk na boku"): everything is drawn across the back of the head into a leather tie low behind the
right ear; a thick wavy tail falls from it over the back of the right shoulder. A soft slanting fringe goes the other
way, to the left temple, with a loose lock by the cheek.

The locks on the head are hair_short's guides (azimuth, elevation, lift), all ending in the tie. The tail is a bundle
round one middle line that keeps behind the wings of a high collar and off a cape."""
import math

import numpy as np

import wlosy as w
from fryzury.hair_long import spline
from fryzury.hair_short import guide, strand
from wlosy import V, smooth, unit

LINE = w.Hairline({-180: -0.36, -150: -0.33, -126: -0.17, -110: 0.06, -96: 0.14, -82: 0.11, -70: 0.10, -56: 0.20,
                   -40: 0.31, -20: 0.36, 0: 0.375, 20: 0.385, 38: 0.355, 56: 0.225, 70: 0.105, 82: 0.115, 96: 0.145,
                   110: 0.08, 124: -0.14, 150: -0.33}, mirror=False)

# the tail's middle line, from inside the head through the tie to the ends
TAIL = np.array([(0.235, -0.330, -0.150), (0.325, -0.455, -0.205), (0.390, -0.560, -0.265), (0.475, -0.650, -0.400),
                 (0.530, -0.690, -0.600), (0.450, -0.740, -0.820), (0.370, -0.815, -1.030), (0.440, -0.865, -1.230),
                 (0.545, -0.870, -1.390), (0.500, -0.880, -1.530)])
TIE = 0.150  # where on it (0..1) the tie sits
CURVE = spline(TAIL, 200)


def tail(t):
    t = np.clip(np.asarray(t, float), 0, 1) * 199
    return np.stack([np.interp(t, np.arange(200), CURVE[:, i]) for i in range(3)], -1)


def frame(t):
    """Along, aside (+X) and outward (off the back) at each point of the tail."""
    T = unit(tail(np.asarray(t) + 0.03) - tail(np.asarray(t) - 0.03))
    O = V(0.10, -1, 0.25) - T * np.sum(T * V(0.10, -1, 0.25), -1, keepdims=True)
    O = unit(O)
    S = np.cross(T, O)
    return T, S * np.sign(S[:, :1]), O


def girth(t):
    """The bundle's half width: tight in the tie, full a hand below it, tapering."""
    return np.interp(t, [0, 0.08, TIE, 0.20, 0.30, 0.42, 0.62, 0.82, 1], [0.08, 0.070, 0.050, 0.090, 0.150, 0.170, 0.150, 0.095, 0.030])


def tail_lock(k, a, width, thick, stop, role="hair", begin=0.03, r=1.0, fan=0.0, sway=0.0, ph=0.0, n=13, turn=0.0, **kw):
    """A lock of the bundle at the angle `a` round it (0 = +X, 90 = outward), `r` = how far out; `fan` moves its end
    aside, `sway` is its own wave, `turn` = how far (deg) it winds round the bundle."""
    t = np.linspace(begin, stop, n)
    _, S, O = frame(t)
    an = np.radians(a + turn * smooth((t - TIE) / 0.8))[:, None]
    g = girth(t)[:, None] * r
    side = fan * smooth((t - 0.50) / 0.50) ** 1.4 + sway * np.sin(t * 9.5 + ph) * smooth((t - 0.16) / 0.25)
    P = tail(t) + S * (np.cos(an) * g + side[:, None]) + O * np.sin(an) * g * 0.72
    up = unit(S * np.cos(an) + O * np.sin(an) * 1.2)
    kw = {"tip": 0.02, "root": 0.42, "belly": 0.42, "flat": 0.4, "v": (0.84, 0.03), **kw}
    k.lock(P, width, thick, role=role, up=up, **kw)


def build(seed=5):
    k = w.Kit(seed)
    k.cap(LINE, top=0.040, band=0.24, nt=24, ns=7, role="hairdark")

    def lay(pts, width, thick=0.05, n=9, role="hair", **kw):
        strand(k, guide(pts, n), width, thick, role, **{"root": 0.45, "tip": 0.30, "belly": 0.45, **kw})

    # under everything: the nape, drawn to the right
    lay([(-116, 0, -0.01), (-138, -19, 0.022), (-168, -31, 0.026), (168, -31, 0.035), (150, -24, 0.05)], 0.21, 0.040, 9)
    lay([(-150, -30, -0.012), (-172, -40, 0.012), (168, -39, 0.022), (151, -27, 0.04)], 0.13, 0.030, 7)
    lay([(122, -4, -0.012), (130, -14, 0.02), (141, -20, 0.04)], 0.13, 0.03, 5)
    # the left side over the ear and round the back
    lay([(-54, 27, -0.012), (-88, 29, 0.030), (-124, 12, 0.036), (-160, -10, 0.036), (172, -20, 0.045), (149, -22, 0.06)],
        0.27, 0.050, 12)
    lay([(-40, 39, -0.012), (-84, 45, 0.036), (-128, 32, 0.044), (-164, 8, 0.044), (172, -10, 0.050), (148, -20, 0.065)],
        0.32, 0.055, 12, ridge=0.3)
    # over the crown
    lay([(-10, 52, -0.012), (-75, 65, 0.040), (-138, 51, 0.050), (-174, 24, 0.048), (164, 0, 0.055), (146, -18, 0.070)],
        0.33, 0.055, 12, ridge=0.3)
    lay([(18, 60, -0.012), (-40, 82, 0.040), (-172, 66, 0.052), (172, 36, 0.050), (156, 7, 0.058), (145, -16, 0.075)],
        0.33, 0.055, 12, "hairlight", ridge=0.3)
    lay([(24, 57, -0.012), (72, 76, 0.042), (146, 60, 0.052), (152, 32, 0.054), (149, 4, 0.062), (144, -15, 0.078)],
        0.29, 0.052, 11)
    # the right side, from the parting back over the ear
    lay([(47, 29, -0.012), (72, 26, 0.024), (100, 21, 0.034), (122, 4, 0.042), (139, -17, 0.060)], 0.18, 0.042, 9)
    lay([(17, 44, -0.012), (42, 38, 0.028), (68, 37, 0.036), (103, 34, 0.044), (127, 13, 0.050), (141, -15, 0.068)], 0.27, 0.050, 11, root=0.35, ridge=-0.3)
    lay([(27, 51, -0.012), (68, 60, 0.038), (116, 50, 0.050), (137, 21, 0.055), (143, -14, 0.075)], 0.30, 0.055, 10)
    # middle ones across the big ones' seams
    lay([(-30, 47, 0.01), (-82, 55, 0.072), (-132, 41, 0.084), (-168, 16, 0.080), (168, -5, 0.085), (147, -19, 0.085)],
        0.13, 0.034, 11, "hairlight", tip=0.2)
    lay([(6, 60, 0.01), (-90, 78, 0.078), (-162, 56, 0.088), (-179, 28, 0.080), (161, 3, 0.085), (146, -17, 0.090)],
        0.14, 0.036, 11, tip=0.2)
    lay([(-60, 33, 0.01), (-104, 32, 0.066), (-142, 10, 0.074), (-172, -10, 0.074), (164, -20, 0.080), (149, -22, 0.08)],
        0.12, 0.032, 10, tip=0.2)
    lay([(30, 47, 0.01), (68, 50, 0.072), (110, 42, 0.080), (133, 16, 0.085), (143, -15, 0.085)], 0.12, 0.032, 9, tip=0.2)

    # the fringe: from the parting across the forehead to the left temple
    lay([(4, 53, 0.00), (-24, 50, 0.085), (-54, 38, 0.080), (-80, 22, 0.050), (-104, 14, 0.045)], 0.27, 0.050, 10, tip=0.10)
    lay([(22, 48, -0.01), (0, 50, 0.082), (-28, 41, 0.100), (-54, 24, 0.070), (-72, 5, 0.040)], 0.25, 0.050, 11, tip=0.08,
        ridge=0.3)
    lay([(25, 44, -0.01), (8, 43, 0.080), (-14, 34, 0.080), (-36, 24, 0.045), (-54, 13, 0.022)], 0.17, 0.040, 10, tip=0.06)
    lay([(22, 50, 0.05), (2, 53, 0.112), (-28, 45, 0.136), (-56, 27, 0.105), (-74, 10, 0.070)], 0.09, 0.028, 9, "hairlight", tip=0.06)
    # the loose lock by the left cheek, and a thin one before the right ear
    root = guide([(-38, 46, 0.03), (-54, 33, 0.055), (-63, 18, 0.045)], 4)
    strand(k, spline(np.vstack([root, [(-0.525, 0.235, -0.02), (-0.500, 0.285, -0.20), (-0.505, 0.305, -0.34), (-0.455, 0.335, -0.46), (-0.450, 0.345, -0.54)]]), 13),
           0.18, 0.050, "hair", root=0.35, belly=0.50, tip=0.06, arch=0.4)
    strand(k, spline(np.vstack([root[1:] + V(0.0, -0.045, 0), [(-0.545, 0.150, -0.04), (-0.545, 0.190, -0.22), (-0.515, 0.200, -0.36), (-0.530, 0.215, -0.46)]]), 10),
           0.07, 0.024, "hair", root=0.35, belly=0.50, tip=0.06, arch=0.4, prof=3)
    root = guide([(50, 30, 0.01), (62, 21, 0.035)], 3)
    strand(k, spline(np.vstack([root, [(0.535, 0.200, 0.02), (0.515, 0.225, -0.14), (0.530, 0.215, -0.28), (0.500, 0.240, -0.38)]]), 9),
           0.06, 0.022, "hair", root=0.35, belly=0.45, tip=0.06, arch=0.4, prof=3)

    # the tail: a dark core, big locks round it, a lit one and thin ones on top
    tail_lock(k, 270, 0.29, 0.12, 0.86, "hairdark", r=0.25, flat=0.9, n=12)
    for a, wd, th, stop, role, fan, sway, ph in (
            (182, 0.24, 0.080, 0.83, "hair", -0.06, 0.012, 0.0), (-2, 0.24, 0.080, 0.93, "hair", 0.07, 0.012, 1.0),
            (138, 0.25, 0.080, 1.00, "hair", -0.03, 0.015, 0.5), (44, 0.24, 0.080, 0.90, "hair", 0.03, 0.015, 0.2),
            (92, 0.21, 0.075, 0.96, "hair", 0.00, 0.020, 0.0)):
        tail_lock(k, a, wd, th, stop, role, fan=fan, sway=sway, ph=ph, turn=25, n=15)
    tail_lock(k, 105, 0.13, 0.045, 0.80, "hairlight", r=1.38, fan=-0.04, sway=0.030, begin=0.10, turn=35, n=12)
    tail_lock(k, 52, 0.08, 0.034, 0.74, "hair", r=1.38, fan=0.06, sway=0.028, ph=1.0, begin=0.10, turn=30, n=11)
    tail_lock(k, 175, 0.055, 0.024, 0.74, "hair", r=1.25, fan=-0.10, begin=0.16, n=9, prof=3)
    tail_lock(k, 5, 0.055, 0.024, 0.80, "hair", r=1.25, fan=0.11, begin=0.16, n=9, prof=3)
    # the tie: a wound leather strap
    c, ax = tail(TIE), frame(np.array([TIE]))[0][0]
    k.ring(c - ax * 0.036, unit(ax + V(0.12, 0, 0.05)), 0.140, 0.066, "leather", 12)
    k.ring(c, ax, 0.146, 0.018, "gold", 12)
    k.ring(c + ax * 0.036, unit(ax + V(-0.10, 0, 0)), 0.136, 0.062, "leather", 12)
    return k
