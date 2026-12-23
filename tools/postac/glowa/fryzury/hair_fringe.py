"""hair_fringe: a squire's / archer's crop. Everything falls from a whorl a little behind the crown: a torn fringe of
uneven locks just over the brows, sides over the upper half of the ears, layers down the back and a choppy nape that
kicks out off the neck.

A lock = the way from the whorl to its end (azimuth, elevation; hair_short's convention), bent to one side."""
import numpy as np

import wlosy as w
from fryzury.hair_short import guide, strand

LINE = w.Hairline({0: 0.345, 25: 0.335, 45: 0.27, 60: 0.16, 72: 0.02, 84: 0.05, 96: 0.12, 112: 0.06, 126: -0.17,
                   150: -0.32, 180: -0.35})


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
    P = guide(pts, n)
    t = np.linspace(0, 1, n)[:, None]
    P = P + w.unit(end * w.V(1, 1, 0)) * kick * np.clip((t - 0.5) / 0.5, 0, 1) ** 2 \
        + w.V(0, 0, 0.18 * kick) * np.clip((t - 0.7) / 0.3, 0, 1) ** 2
    strand(k, P, width, thick, role, **kw)


def build(seed=7):
    k = w.Kit(seed)
    k.cap(LINE, top=0.045, band=0.24, nt=22, ns=8, role="hairdark")

    def layer(rows, **kw):
        for az, el, wd, lift, bend, hook, *role in rows:
            fall(k, az, el, wd, lift, bend=bend, hook=hook, role=role[0] if role else "hair", **kw)

    # the nape under everything: dark, close to the neck, then kicking out off it
    layer(((139, -35, 0.20, (0.0, 0.03, 0.02, 0.08), 0.03, 0.08), (161, -46, 0.23, (0.0, 0.03, 0.02, 0.11), -0.03, -0.05),
           (187, -49, 0.23, (0.0, 0.03, 0.02, 0.12), 0.02, 0.06), (211, -43, 0.22, (0.0, 0.03, 0.02, 0.10), 0.03, 0.07)),
          start=0.62, thick=0.04, n=6, belly=0.45, kick=0.04)
    # the long layer: sides to the middle of the ear, the back to the nape; pulled in under the skull's bulge
    layer(((64, 4, 0.21, (0.01, 0.04, 0.05, 0.02), 0.05, -0.05), (-63, 1, 0.22, (0.01, 0.04, 0.05, 0.02), -0.05, 0.03),
           (88, -2, 0.27, (0.01, 0.04, 0.065, 0.07), 0.03, 0.09), (-85, -4, 0.27, (0.01, 0.04, 0.065, 0.07), 0.03, -0.05),
           (111, -10, 0.25, (0.01, 0.04, 0.06, 0.07), 0.04, 0.08), (-111, -14, 0.27, (0.01, 0.04, 0.06, 0.07), 0.05, -0.08)),
          start=0.30, thick=0.05, n=7, belly=0.45)
    layer(((131, -29, 0.25, (0.01, 0.05, 0.035, 0.11), 0.05, 0.10), (-134, -23, 0.28, (0.01, 0.05, 0.035, 0.11), 0.05, -0.05),
           (153, -35, 0.30, (0.01, 0.05, 0.035, 0.12), -0.04, 0.07), (-157, -41, 0.26, (0.01, 0.05, 0.035, 0.14), 0.06, 0.05),
           (178, -40, 0.28, (0.01, 0.05, 0.035, 0.14), 0.05, -0.09)),
          start=0.30, thick=0.05, n=8, belly=0.45, kick=0.17)
    # the upper layer: from the whorl, ends at every height, broad and narrow by turns
    layer(((74, 17, 0.33, (-0.01, 0.055, 0.068, 0.05), 0.08, 0.16), (-73, 25, 0.31, (-0.01, 0.055, 0.068, 0.055), 0.10, 0.05),
           (101, 20, 0.23, (-0.01, 0.065, 0.080, 0.065), 0.10, 0.10, "hairlight"),
           (-99, 7, 0.34, (-0.01, 0.055, 0.068, 0.055), 0.16, 0.16),
           (122, -3, 0.35, (-0.01, 0.06, 0.080, 0.06), 0.14, 0.18), (-126, 10, 0.24, (-0.01, 0.068, 0.092, 0.075), 0.12, 0.10),
           (152, 2, 0.26, (-0.01, 0.068, 0.092, 0.075), 0.14, 0.12), (-147, -20, 0.36, (-0.01, 0.055, 0.076, 0.065), 0.16, 0.17, "hairlight"),
           (176, -17, 0.34, (-0.01, 0.052, 0.076, 0.066), 0.10, -0.12)),
          start=0.04, thick=0.055, n=8, belly=0.5, ridge=0.3)
    # the fringe: six uneven locks from the whorl to the brows, all drawn a little to one side
    layer(((-48, 13, 0.29, (-0.01, 0.07, 0.09, 0.03), 0.04, 0.08), (47, 15, 0.25, (-0.01, 0.07, 0.09, 0.035), 0.05, 0.12),
           (-32, 19, 0.29, (-0.01, 0.08, 0.105, 0.035), 0.05, 0.10), (26, 21, 0.25, (-0.01, 0.08, 0.11, 0.04), 0.05, 0.14),
           (7, 22, 0.34, (-0.01, 0.085, 0.12, 0.045), 0.07, 0.17, "hairlight"),
           (-13, 23.5, 0.23, (0.01, 0.10, 0.14, 0.05), 0.08, 0.16)),
          start=0.04, thick=0.055, n=8, belly=0.62, ridge=0.3, tip=0.14)
    # round the whorl, so it does not close to a point
    strand(k, guide([(30, 74, 0.030), (150, 78, 0.047), (180, 62, 0.052), (190, 40, 0.074), (193, 22, 0.092)], 8), 0.25, 0.04, "hair", root=0.45,
           belly=0.35)
    # the hairline's edge beside and behind the ears
    for az, el, wd in ((73, -9, 0.13), (-73, -10, 0.13), (122, -24, 0.17), (-123, -25, 0.17)):
        fall(k, az, el, wd, (0.0, 0.03, 0.03, 0.015), start=0.66, thick=0.03, n=5, role="hairdark", prof=3)
    # dark ends between the fringe's locks
    for az, el, wd in ((-42, 20, 0.16), (-20, 28, 0.17), (17, 27, 0.16), (37, 22, 0.17)):
        fall(k, az, el, wd, (0.0, 0.045, 0.045, 0.02), start=0.6, hook=0.08, thick=0.03, n=5, role="hairdark", prof=3)
    # thin loose ones
    layer(((-39, 15, 0.07, (0.05, 0.10, 0.11, 0.03), 0.06, 0.12), (18, 18, 0.065, (0.05, 0.12, 0.13, 0.035), 0.06, 0.16),
           (-119, -14, 0.075, (0.05, 0.08, 0.10, 0.10), 0.10, 0.12)),
          start=0.45, thick=0.026, n=6, prof=3)
    layer(((143, -33, 0.08, (0.05, 0.08, 0.07, 0.12), 0.04, 0.14), (-168, -41, 0.085, (0.05, 0.08, 0.07, 0.13), 0.10, 0.10)),
          start=0.45, thick=0.026, n=6, prof=3, kick=0.22)
    return k
