"""hair_k_pixie (women's): a soft pixie. Parted on the character's right (+X); a long fringe sweeps over the forehead to
the left and ends beside the cheekbone, over the left ear; the right ear is bare, with a curl before it. The crown is
full, the back lies in close to a slim nape and ends in loose points along the neck.

A lock = keys on the skull (azimuth, elevation, lift; 0 = the front, 90 = +X, 180 = the back), then, for the ends that
leave it, free keys (azimuth, distance from the axis, z)."""
import numpy as np

import wlosy as w

from .hair_long import spline
from .hair_short import guide, strand
from .hair_slicked import bends

LINE = w.Hairline({0: 0.350, 25: 0.345, 45: 0.29, 58: 0.19, 69: 0.07, 77: 0.10, 86: 0.165, 98: 0.17, 108: 0.10, 118: -0.06,
                   132: -0.22, 150: -0.35, 180: -0.40, -150: -0.35, -132: -0.24, -118: -0.10, -106: 0.08, -92: 0.12,
                   -76: 0.10, -62: 0.16, -45: 0.28, -25: 0.345}, mirror=False)


def build(seed=11):
    k = w.Kit(seed)
    k.cap(LINE, top=0.045, band=0.24, nt=24, ns=6, role="hair")

    def lay(pts, width, thick=0.05, n=8, role="hair", tip=0.02, free=(), **kw):
        P = guide(pts, 6 * len(pts))
        if free:
            P = np.vstack([P, [(r * np.sin(np.radians(a)), r * np.cos(np.radians(a)), z) for a, r, z in free]])
        strand(k, bends(spline(P, 80), n), width, thick, role, tip=tip, **kw)

    # the nape: close to the neck, then loose points along it, every one its own length and way
    for a, b, c, r, z, wd in ((140, 150, 143, 0.35, -0.440, 0.15), (155, 162, 170, 0.340, -0.520, 0.15),
                              (172, 173, 165, 0.35, -0.465, 0.14), (187, 184, 191, 0.340, -0.545, 0.16),
                              (205, 199, 208, 0.35, -0.475, 0.15), (222, 210, 219, 0.35, -0.430, 0.15)):
        lay([(a, 4, 0.01), (a, -16, 0.035), (b, -36, 0.030)], wd, 0.036, 7, free=[(b, 0.325, 0.6 * z - 0.15), (c, r, z)],
            root=0.5, belly=0.45)
    # behind the ears
    lay([(112, 20, 0.0), (124, 4, 0.036), (131, -14, 0.03), (127, -33, 0.035)], 0.17, 0.04, 7)
    lay([(242, 14, 0.02), (240, -4, 0.065), (244, -20, 0.080), (249, -36, 0.060)], 0.20, 0.045, 7)
    # the middle step: long locks that hug the skull and turn in under the crown
    for pts, wd in (([(132, 46, 0.0), (142, 22, 0.055), (152, -4, 0.050), (160, -34, 0.055)], 0.29),
                    ([(222, 46, 0.0), (218, 20, 0.065), (211, -6, 0.060), (205, -36, 0.065)], 0.31),
                    ([(170, 46, 0.0), (184, 20, 0.032), (186, -6, 0.030), (181, -30, 0.055)], 0.30)):
        lay(pts, wd, 0.05, 8, ridge=0.3)
    # the crown: full, from the parting's end over to the left and down, ends at every height, turned out a little
    lay([(118, 62, 0.0), (134, 44, 0.055), (150, 18, 0.060), (164, -6, 0.055), (174, -19, 0.080)], 0.32, 0.055, 9, ridge=0.4)
    lay([(120, 76, 0.0), (188, 62, 0.075), (203, 36, 0.072), (215, 9, 0.066), (221, -15, 0.070), (230, -28, 0.105)],
        0.35, 0.06, 11, ridge=0.4)
    lay([(100, 70, 0.0), (150, 62, 0.060), (169, 28, 0.074), (184, 2, 0.062), (203, -15, 0.100)], 0.31, 0.055, 11,
        "hairlight", ridge=0.4)
    lay([(90, 74, 0.0), (240, 72, 0.085), (238, 42, 0.082), (243, 16, 0.078), (249, -4, 0.080), (257, -20, 0.105)],
        0.40, 0.06, 11, ridge=0.4)
    lay([(138, 56, 0.05), (152, 34, 0.088), (158, 10, 0.075), (155, -12, 0.075), (147, -25, 0.095)], 0.12, 0.03, 9, prof=3)
    lay([(150, 74, 0.06), (205, 56, 0.115), (221, 28, 0.095), (227, 6, 0.085), (221, -14, 0.090), (213, -27, 0.110)],
        0.13, 0.03, 10, prof=3)
    # the bare side: short, swept back over the ear and down behind it
    lay([(60, 27, 0.0), (80, 24, 0.035), (101, 21, 0.045), (118, 8, 0.040), (126, -8, 0.025)], 0.17, 0.04, 8)
    lay([(48, 38, -0.01), (70, 38, 0.035), (98, 33, 0.050), (122, 16, 0.055), (137, -8, 0.045)], 0.26, 0.05, 9, ridge=0.3)
    lay([(44, 46, -0.01), (70, 53, 0.045), (104, 48, 0.070), (130, 26, 0.072), (145, -2, 0.065), (150, -14, 0.090)],
        0.28, 0.055, 10, ridge=0.3)
    # the covered side: over the ear, its ends feathered back and forward; before the ear a longer one down the cheek
    lay([(-58, 42, 0.0), (-84, 30, 0.070), (-104, 10, 0.095), (-114, -10, 0.085), (-121, -31, 0.065)], 0.27, 0.05, 9)
    lay([(-52, 44, 0.0), (-74, 28, 0.050), (-83, 8, 0.060), (-86, -14, 0.050), (-79, -40, 0.030)], 0.24, 0.05, 10)
    lay([(-48, 44, 0.0), (-76, 30, 0.075), (-93, 10, 0.090), (-99, -10, 0.095), (-94, -31, 0.070)], 0.27, 0.05, 10)
    lay([(60, 70, 0.0), (-60, 76, 0.080), (-90, 46, 0.085), (-103, 20, 0.085), (-112, -2, 0.100), (-121, -14, 0.130)],
        0.40, 0.06, 12, ridge=-0.4)
    # the top and the fringe, back rows first: over the forehead to the left, down beside the eye
    lay([(48, 60, 0.0), (0, 74, 0.080), (-56, 58, 0.105), (-78, 30, 0.085), (-88, 4, 0.092), (-91, -17, 0.110)],
        0.31, 0.06, 12, ridge=-0.4)
    lay([(24, 46, 0.0), (2, 42, 0.050), (-24, 31, 0.055), (-46, 14, 0.020)], 0.22, 0.04, 8, ridge=-0.3)
    lay([(42, 53, -0.01), (12, 62, 0.085), (-30, 53, 0.115), (-58, 30, 0.095), (-71, 6, 0.075), (-73, -18, 0.055),
         (-64, -40, 0.030)], 0.30, 0.06, 13, ridge=-0.4)
    lay([(36, 44, -0.01), (14, 49, 0.105), (-14, 40, 0.125), (-39, 21, 0.095), (-54, 0, 0.060), (-58, -20, 0.030)],
        0.29, 0.05, 13, "hairlight", ridge=-0.4)
    lay([(30, 45, 0.02), (12, 42, 0.090), (-8, 32, 0.090), (-25, 21, 0.045), (-38, 12, 0.022)], 0.17, 0.038, 9, ridge=-0.3)
    # loose over the fringe, its end apart from it
    lay([(20, 62, 0.06), (-16, 51, 0.158), (-45, 30, 0.140), (-59, 8, 0.095), (-61, -12, 0.070), (-51, -31, 0.045)], 0.10,
        0.028, 10, prof=3, belly=0.5)
    # the short side of the parting, and the curl before the ear
    lay([(34, 46, 0.0), (42, 38, 0.035), (52, 27, 0.028), (62, 13, 0.012)], 0.18, 0.035, 7)
    lay([(54, 32, 0.01), (66, 18, 0.030), (74, 0, 0.018), (71, -16, 0.012), (62, -28, 0.016)], 0.10, 0.028, 9, root=0.1,
        belly=0.5)
    return k
