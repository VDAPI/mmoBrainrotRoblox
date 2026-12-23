"""hair_fringe: a squire's / archer's crop. Everything falls from a whorl a little behind the crown: a torn fringe of
three big locks and a few small ones, each its own length and way, open over the right eye; the ears bare with one wisp
before each, layers down the back and a choppy nape that kicks out off the neck.

A lock = the way from the whorl to its end (azimuth, elevation; hair_short's convention), bent to one side."""
import numpy as np

import wlosy as w
from fryzury.hair_short import guide, strand
from fryzury.hair_slicked import bends

LINE = w.Hairline({0: 0.350, 25: 0.350, 45: 0.29, 58: 0.18, 69: 0.05, 77: 0.10, 86: 0.165, 98: 0.17, 108: 0.10, 118: -0.06,
                   130: -0.19, 150: -0.32, 180: -0.35})


def direction(az, el):
    a, e = np.radians(az), np.radians(el)
    return w.V(np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e))


WHORL = direction(168, 70)


def fall(k, az, el, width, lift, start=0.06, bend=0.0, hook=0.0, thick=0.05, n=8, role="hair",
         kick=0.0, **kw):
    """`lift` = heights over the scalp, evenly from the root to the end; `start` = where on the way from the whorl it is
    rooted; `bend` = how far (rad) it bellies aside, `hook` = how far its end turns aside, `kick` = how far (studs) it turns out
    from the neck."""
    end = direction(az, el)
    full = np.arccos(np.clip(WHORL @ end, -1, 1))
    side = w.unit(np.cross(WHORL, end))
    m = max(len(lift), 5)
    s = np.linspace(0, 1, m)
    f = start + (1 - start) * s
    D = (np.sin((1 - f) * full)[:, None] * WHORL + np.sin(f * full)[:, None] * end) / np.sin(full)
    D = w.unit(D + side * (bend * np.sin(np.pi * s) + hook * s ** 3)[:, None])
    h = np.interp(s, np.linspace(0, 1, len(lift)), lift)
    pts = [(np.degrees(np.arctan2(d[0], d[1])), np.degrees(np.arcsin(d[2])), q) for d, q in zip(D, h)]
    P = bends(guide(pts, 80), n)
    n = len(P)
    t = np.linspace(0, 1, n)[:, None]
    P = P + w.unit(end * w.V(1, 1, 0)) * kick * np.clip((t - 0.5) / 0.5, 0, 1) ** 2 \
        + w.V(0, 0, 0.18 * kick) * np.clip((t - 0.7) / 0.3, 0, 1) ** 2
    strand(k, P, width, thick, role, **kw)


def build(seed=7):
    k = w.Kit(seed)
    k.cap(LINE, top=0.045, band=0.24, nt=26, ns=8, role="hairdark")

    def layer(rows, **kw):
        for az, el, wd, lift, bend, hook, *role in rows:
            fall(k, az, el, wd, lift, bend=bend, hook=hook, role=role[0] if role else "hair", **kw)

    def lay(pts, width, thick=0.05, n=8, role="hair", **kw):
        strand(k, bends(guide(pts, 80), n), width, thick, role, **kw)

    # the nape under everything: close to the neck, three uneven ends
    layer(((143, -35, 0.21, (0.0, 0.03, 0.02, 0.05), 0.03, 0.08), (170, -50, 0.26, (0.0, 0.03, 0.02, 0.09), -0.03, -0.05),
           (204, -43, 0.25, (0.0, 0.03, 0.02, 0.07), 0.03, 0.07)),
          start=0.62, thick=0.04, n=6, belly=0.45, kick=0.04, tip=0.02)
    # behind the ears, clear of them
    layer(((124, -20, 0.20, (0.01, 0.04, 0.035, 0.035), 0.0, 0.0), (-125, -25, 0.21, (0.01, 0.04, 0.035, 0.04), 0.0, 0.0)),
          start=0.35, thick=0.045, n=7, belly=0.5, tip=0.02)
    # the long layer down the back
    layer(((139, -31, 0.27, (0.01, 0.05, 0.035, 0.09), 0.05, 0.06), (-142, -22, 0.29, (0.01, 0.05, 0.035, 0.09), 0.05, -0.05),
           (161, -41, 0.30, (0.01, 0.05, 0.035, 0.12), -0.04, 0.07), (-165, -45, 0.29, (0.01, 0.05, 0.035, 0.14), 0.06, 0.05)),
          start=0.30, thick=0.05, n=8, belly=0.45, kick=0.15, tip=0.02)
    # the temples, then over the ears: swept back round them and down behind
    layer(((60, 9, 0.22, (0.0, 0.05, 0.05, 0.015), 0.05, 0.02), (-59, 7, 0.23, (0.0, 0.05, 0.05, 0.015), -0.05, -0.02)),
          start=0.20, thick=0.05, n=7, belly=0.5, tip=0.02)
    lay([(62, 27, 0.0), (80, 23, 0.035), (100, 21, 0.045), (116, 9, 0.035), (123, -6, 0.015)], 0.17, 0.04, 8, tip=0.02)
    lay([(-60, 26, 0.0), (-80, 22.5, 0.035), (-101, 21, 0.045), (-118, 6, 0.035), (-124, -14, 0.015)], 0.18, 0.04, 8, tip=0.02)
    lay([(52, 42, -0.01), (72, 36, 0.055), (95, 31, 0.065), (116, 17, 0.06), (129, -4, 0.04)], 0.27, 0.05, 9, ridge=0.3, tip=0.02)
    lay([(-50, 40, -0.01), (-72, 34, 0.055), (-95, 29, 0.065), (-114, 17, 0.06), (-124, 1, 0.045)], 0.25, 0.05, 9, ridge=-0.3,
        tip=0.02)
    # the upper layer: from the whorl, ends at every height, broad and narrow by turns
    layer(((121, 2, 0.33, (-0.01, 0.06, 0.080, 0.05), 0.12, 0.05, "hairlight"), (-126, 7, 0.32, (-0.01, 0.062, 0.078, 0.05), 0.0, 0.04),
           (150, 6, 0.26, (-0.01, 0.068, 0.092, 0.075), 0.14, 0.12), (-150, -20, 0.36, (-0.01, 0.055, 0.076, 0.065), 0.16, 0.17, "hairlight"),
           (174, -17, 0.35, (-0.01, 0.052, 0.076, 0.066), 0.10, -0.12)),
          start=0.04, thick=0.055, n=8, belly=0.5, ridge=0.3, tip=0.02)
    # the sides of the top: forward from the whorl, then turning back over the ears
    lay([(112, 74, 0.0), (80, 62, 0.06), (79, 47, 0.085), (92, 34, 0.09), (112, 22, 0.065)], 0.36, 0.055, 9, ridge=0.3, tip=0.02)
    lay([(180, 78, -0.01), (-74, 68, 0.055), (-73, 49, 0.085), (-86, 36, 0.09), (-106, 26, 0.07)], 0.36, 0.055, 10, ridge=-0.3, tip=0.02)
    lay([(150, 72, 0.0), (110, 58, 0.06), (106, 42, 0.08), (118, 22, 0.065)], 0.27, 0.05, 7, tip=0.02)
    lay([(-150, 72, 0.0), (-104, 58, 0.06), (-103, 40, 0.085), (-116, 20, 0.07)], 0.27, 0.05, 7, tip=0.02)
    # the fringe. Short ones on the hairline first: they break the cap's edge in the gap over the right eye
    lay([(22, 62, 0.02), (24, 48, 0.065), (30, 35, 0.045), (39, 24, 0.015)], 0.19, 0.045, 7, tip=0.02)
    lay([(8, 60, 0.02), (6, 48, 0.07), (8, 38, 0.055), (15, 30, 0.018)], 0.15, 0.04, 6, tip=0.02)
    # three big ones: the left one long, over the brow's end; the middle one across the forehead; the right one to the temple
    lay([(180, 78, -0.01), (-32, 70, 0.07), (-45, 44, 0.10), (-50, 24, 0.055), (-46, 9, 0.02)], 0.31, 0.055, 10, ridge=0.3, tip=0.02)
    lay([(160, 80, -0.01), (52, 70, 0.07), (49, 46, 0.10), (52, 29, 0.055), (59, 15, 0.02)], 0.29, 0.055, 10, ridge=-0.3, tip=0.02)
    lay([(150, 78, -0.01), (22, 72, 0.07), (4, 52, 0.105), (-8, 37, 0.085), (-24, 18, 0.025)], 0.33, 0.05, 12, "hairlight",
        ridge=0.3, tip=0.02)
    # small ones from under them
    lay([(4, 54, 0.02), (3, 42, 0.055), (0, 31, 0.045), (-6, 19, 0.018)], 0.17, 0.035, 7, tip=0.02)
    lay([(-22, 64, 0.03), (-27, 48, 0.09), (-31, 36, 0.075), (-38, 21, 0.025)], 0.17, 0.04, 8, tip=0.02)
    # round the whorl, so it does not close to a point
    lay([(30, 74, 0.030), (150, 78, 0.047), (180, 62, 0.052), (190, 40, 0.074), (193, 22, 0.092)], 0.25, 0.04, 8,
        root=0.45, belly=0.35, tip=0.02)
    # a wisp before each ear
    lay([(53, 40, 0.02), (65, 23, 0.055), (72, 3, 0.03), (70, -13, 0.012)], 0.13, 0.03, 7, root=0.05, belly=0.55, tip=0.02)
    lay([(-52, 40, 0.02), (-65, 22, 0.055), (-72, 4, 0.03), (-71, -8, 0.012)], 0.12, 0.03, 7, root=0.05, belly=0.55, tip=0.02)
    # a thin loose one at the back
    layer(((-172, -38, 0.085, (0.05, 0.08, 0.07, 0.13), 0.10, 0.10),),
          start=0.45, thick=0.026, n=6, prof=3, kick=0.20, tip=0.02)
    return k
