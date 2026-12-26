"""Owl (pet_owl, flies; postac.pet_sowa v3): the academy's eagle owl, 2 studs tall with its ear tufts. A broad bird: a flat
wide head low on the shoulders, two deep facial dishes with amber eyes under a scowling brow that runs out into the tufts,
a deep breast of overlapping feathers, thick feathered legs. Umber, tawny and cream. Its mark from behind: the two horned
tufts, wings barred dark and cream right across when they open, and a cream band across the rump that holds the bars together
when the wings lie edge-on in fast flight. It is a scholar: a scroll case slung on a belt across
the breast (a big brass badge holds the belt on the back), wire spectacles pushed up on the brow.

The feather meshes, the skinning and the skeleton's names are the night owl's (spec_nightowl.py); the bird, its colours
and its gear are this file's. Bones, eyelids and size are those Data/PetRigs has for `pet_owl`.

  python build.py owl --out DIR"""

import math

import numpy as np

import creature as cr
import sdf
import texel as tx
from quad import V, seg_dist, side
from spec_nightowl import (BODY, BREAST, BROW, CLAW, COV, FEATHER, HEAD, LEATHER, LEG, METAL, PAPER, PRIM, RUFF, SEC, TAIL,
                           UNDER, UP, NightOwl, mesh, turn, unit)


class Owl(NightOwl):
    ID = 'pet_owl'
    BOX = ((-1.15, -0.6, -0.02), (1.15, 0.6, 1.85))
    TRIS = 1270
    DETAIL = {'Head': 1.4}
    H = V((0.0, 0.06, 1.37))
    EYE_R = 0.08
    EYE_AT = (0.128, 0.178, 0.0)
    GAZE = (0.14, 1.0, 0.02)  # the lids' axis in Data/PetRigs
    EYE_SINK = 0.036
    LID = 125.0
    IRIS = ('#FFB53A', '#E0700F', '#2A1208')
    IRIS_DEG = 78
    PUPIL = (0.4, 0.4)
    SCLERA = '#1C100A'
    UMBER = '#5A3B25'
    BARK = '#2A1A12'
    TAWNY = '#B57A42'
    BUFF = '#DDB67C'
    CREAM = '#F0E2C2'
    RUMP = (0.6, 0.735)  # the cream band across the back, heights
    BAR = 0.19  # one dark and one pale bar of the flight feathers, studs

    # ------------------------------------------------------------------------------------------------- the skeleton

    def wing_pts(self, s):
        return [V((s * 0.3, -0.03, 1.02)), V((s * 0.74, 0.08, 1.2)), V((s * 1.02, 0.07, 1.31)), V((s * 1.58, -0.2, 1.38))]

    def leg_pts(self, s):
        return [V((s * 0.145, 0.02, 0.5)), V((s * 0.155, 0.05, 0.29)), V((s * 0.155, 0.03, 0.08)),
                V((s * 0.155, 0.18, 0.035))]

    def ear_points(self, s):
        return self.H + V((s * 0.17, 0.1, 0.14)), self.H + V((s * 0.48, -0.04, 0.55))

    def toes(self, s):
        c = self.leg_pts(s)[2]
        return [c + V((s * dx, dy, -0.05)) for dx, dy in ((-0.075, 0.125), (0.005, 0.165), (0.085, 0.12), (0.01, -0.11))]

    # ------------------------------------------------------------------------------------------------------ the body

    def shapes(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        H = self.H
        F.add(E((0, 0.0, 0.92), (0.43, 0.29, 0.3), tag='Chest'), k=0.06)
        F.add(E((0, -0.01, 0.68), (0.285, 0.245, 0.27), sdf.euler(rx=6), tag='Hips'), k=0.1)
        F.add(RC((0, -0.12, 0.6), (0, -0.28, 0.45), 0.15, 0.08, tag='Hips'), k=0.08)
        F.add(RC((0, 0.0, 1.08), (0, 0.03, 1.24), 0.265, 0.25, tag='Neck'), k=0.1)
        side(lambda s: F.add(E((s * 0.2, -0.03, 1.02), (0.175, 0.19, 0.14), sdf.euler(ry=s * 22), tag='Chest'), k=0.08))  # the shoulders
        # a broad flat skull; the two dishes of the face, the ridge between them down to the beak
        F.add(E(H + V((0, -0.02, 0.0)), (0.33, 0.25, 0.23), tag='Head'), k=0.08)
        side(lambda s: F.add(E(H + V((s * 0.14, 0.1, 0.0)), (0.185, 0.14, 0.19), sdf.euler(rz=-s * 12), tag='Head'), k=0.03))
        side(lambda s: F.cut(E(H + V((s * 0.142, 0.31, -0.005)), (0.146, 0.165, 0.155)), k=0.03))
        F.add(RC(H + V((0, 0.18, 0.12)), H + V((0, 0.235, -0.04)), 0.03, 0.036, tag='Head'), k=0.035)
        F.add(RC(H + V((0, 0.235, -0.035)), H + V((0, 0.292, -0.095)), 0.042, 0.027, tag='Head'), k=0.012)
        F.add(RC(H + V((0, 0.292, -0.095)), H + V((0, 0.272, -0.165)), 0.027, 0.006, tag='Head'), k=0.008)
        # the brow: a heavy ridge out of the beak's root into the tufts, over the eyes
        side(lambda s: F.add(sdf.flat(RC(H + V((s * 0.02, 0.225, 0.045)), H + V((s * 0.23, 0.17, 0.135)), 0.045, 0.04, tag='Head'),
                                      H + V((0, 0.2, 0.1)), V((0, 0.3, 1)), 0.6), k=0.025))
        side(lambda s: F.cut(E(self.eye_centre(s) + V((0, 0.02, -0.01)), (0.08, 0.05, 0.074)), k=0.012))

        def wing(s):
            t = 'L' if s < 0 else 'R'
            sh, wr, hd, _ = self.wing_pts(s)
            _, c, n = self.wing_frame(s)
            F.add(E(sh + V((-s * 0.04, 0, -0.02)), (0.11, 0.14, 0.13), tag='Wing1' + t), k=0.07)
            F.add(sdf.flat(RC(sh + c * 0.05, wr + c * 0.03, 0.095, 0.06, tag='Wing1' + t), sh, n, 0.62), k=0.04)
            F.add(sdf.flat(RC(wr + c * 0.03, hd + c * 0.01, 0.06, 0.028, tag='Wing2' + t), wr, n, 0.6), k=0.03)

        side(wing)

        def leg(s):  # feathered down to the toes
            t = 'L' if s < 0 else 'R'
            p = self.leg_pts(s)
            F.add(E(p[0] + V((0, 0.02, -0.05)), (0.125, 0.135, 0.18), tag='Thigh' + t), k=0.05)
            F.add(RC(p[1] + V((0, 0, 0.03)), p[2], 0.082, 0.056, tag='Shin' + t), k=0.04)
            for tip in self.toes(s):
                F.add(RC(p[2] + V((0, 0, -0.01)), tip, 0.045, 0.026, tag='Foot' + t), k=0.014)

        side(leg)
        self.F = F
        self.sample = tx.sdf_sampler(F)

    # ------------------------------------------------------------------------------------------------- the feathers

    LONG = ((-0.04, 0.42, 0.0), (0.3, 0.92, 0.0), (0.7, 1.0, 0.0), (0.93, 0.68, 0.0))
    MID = ((-0.05, 0.6, 0.0), (0.42, 1.0, 0.0), (0.82, 0.8, 0.0))
    ROUND = ((-0.14, 0.5, -0.016), (0.32, 1.0, 0.0), (0.76, 0.84, 0.0))  # a broad breast feather with a blunt end

    def wing_feathers(self, s):
        t = 'L' if s < 0 else 'R'
        rng = np.random.default_rng(31)
        sh, wr, hd, tip = self.wing_pts(s)
        e, c, n = self.wing_frame(s)
        out = unit(tip - wr)
        nh = unit(np.cross(out, c))
        nh = nh if nh[2] > 0 else -nh
        one, two = 'Wing1' + t, 'Wing2' + t
        r1 = -s * 5
        for i in range(8):  # broad fingered primaries, the outermost along the wing's edge
            k = i / 7
            b = wr + (hd - wr) * (1.0 - 0.93 * k) + c * 0.012 - nh * 0.012
            aim = unit(out * (1 - k) ** 0.8 + c * (0.05 + 0.95 * k ** 0.85))
            ln = [0.6, 0.68, 0.72, 0.72, 0.69, 0.66, 0.64, 0.63][i]
            self.feather(PRIM, b, aim, nh, ln, 0.158 + 0.012 * k, two, droop=0.07, curl=s * 0.09 * (1 - k), roll=r1,
                         rows=self.LONG, ridge=0.05)
        for i in range(8):
            k = i / 7
            b = wr + (sh - wr) * (0.03 + 0.92 * k) + c * 0.03 + n * 0.004
            self.feather(SEC, b, unit(c + e * (0.14 - 0.3 * k)), n, (0.63 - 0.07 * k) * rng.uniform(0.98, 1.02),
                         0.158 + 0.03 * (k > 0.7), one, droop=0.1, roll=r1, rows=self.LONG, ridge=0.05)
        for i in range(12):  # greater coverts over their roots
            k = i / 11
            if k < 0.36:
                q = k / 0.36
                b = hd + (wr - hd) * (0.12 + 0.88 * q) + c * 0.012 + nh * 0.022
                self.feather(COV, b, unit(out * (1 - q) * 0.95 + c * (0.35 + 0.6 * q)), nh, rng.uniform(0.25, 0.28), 0.13, two,
                             droop=0.08, roll=r1, rows=self.MID)
            else:
                q = (k - 0.36) / 0.64
                b = wr + (sh - wr) * q * 0.98 + c * 0.03 + n * 0.036
                self.feather(COV, b, unit(c + e * (0.14 - 0.25 * q)), n, rng.uniform(0.3, 0.34), 0.15, one, droop=0.12, roll=r1,
                             rows=self.MID)
        for i in range(9):  # lesser coverts
            k = (i + rng.uniform(-0.2, 0.2)) / 8
            on = k < 0.3
            a = hd + (wr - hd) * (0.25 + 0.75 * k / 0.3) if on else wr + (sh - wr) * (k - 0.3) / 0.7
            p = a + c * rng.uniform(-0.025, 0.005) + (nh if on else n) * (0.038 if on else 0.056)
            self.feather(COV, p, unit(c + e * rng.uniform(-0.05, 0.3)), nh if on else n, rng.uniform(0.17, 0.22),
                         rng.uniform(0.11, 0.135), two if on else one, droop=0.12, roll=r1, rows=self.MID, root=1.0)
        for i in range(7):  # the leading edge
            k = 0.24 + 0.76 * (i + rng.uniform(-0.2, 0.2)) / 6.2
            p = self.surface(sh + (wr - sh) * k + c * 0.03, -c + n * rng.uniform(-0.25, 0.3), 0.2)
            self.feather(COV, p, unit(e * 0.8 - c * 0.12 + n * 0.1), unit(self.normal(p)), rng.uniform(0.14, 0.19), 0.095, one,
                         droop=0.1, rows=self.MID, root=1.0)
        for i in range(8):  # the underside
            k = i / 7
            on = k < 0.36
            q = k / 0.36 if on else (k - 0.36) / 0.64
            b = hd + (wr - hd) * q if on else wr + (sh - wr) * q * 0.92
            aim = unit(out * (1 - q) * 0.9 + c * (0.4 + 0.6 * q)) if on else c
            m = -nh if on else -n
            self.feather(UNDER, b + m * 0.032, aim, m, rng.uniform(0.26, 0.33), 0.165, two if on else one, droop=-0.03,
                         rows=self.MID, sheet=True)

    # the belt: from the right shoulder, close by the neck, under the left wing and back over the spine
    BELT_AT = V((0.0, 0.0, 0.9))
    BELT_AX = unit((-0.62, 0.0, 0.78))

    def belt_off(self, p):
        """How far p lies above the belt's plane (below it: negative)."""
        return float((V(p) - self.BELT_AT) @ self.BELT_AX)

    def flat_under_belt(self, p, ln, lift):
        d = self.belt_off(p)
        return 0.02 if -0.05 < d < ln * 0.9 + 0.03 else lift

    def plumage(self):
        rng = np.random.default_rng(5)
        H = self.H
        shoulders = [self.wing_pts(s)[0] for s in (-1, 1)]

        def ray(r):
            a = r.uniform(-math.pi, math.pi)
            return (0, -0.01, r.uniform(0.46, 1.2)), (math.sin(a), math.cos(a), 0), 0.42

        def keep(p):
            if p[1] > 0.05:
                return False  # the breast's rows
            near = min(np.linalg.norm(p - q) for q in shoulders)
            return near > 0.1 and abs(self.sample(p[None])[0]) < 0.01 and not (abs(p[0]) > 0.24 and abs(p[1]) < 0.13 and p[2] > 1.0)

        for p in self.scatter(rng, 2400, ray, lambda p: rng.uniform(0.112, 0.14), keep):
            ln = rng.uniform(0.2, 0.32)
            self.lay(BODY, p, (p[0] * 0.5 + rng.uniform(-0.2, 0.2), -0.12, -1.0), ln, rng.uniform(0.12, 0.165),
                     self.flat_under_belt(p, ln, rng.uniform(0.08, 0.2)), curl=rng.uniform(-0.2, 0.2), sheet=p[1] < -0.06)
        self.rows()
        for s in (-1, 1):  # long scapulars over the wing's root
            for x, y, z, ln in ((0.13, -0.24, 1.12, 0.38), (0.21, -0.19, 1.1, 0.42), (0.27, -0.1, 1.12, 0.36)):
                self.lay(BODY, self.surface((0, 0, z), (s * x, y, 0)), (s * 0.35, -0.3, -1), ln, 0.165, 0.08, curl=s * 0.1, root=2.0)

        def hray(r):
            return H + V((0, -0.02, 0)), r.normal(size=3)

        def hkeep(p):  # crown and nape; the forehead under the spectacles stays short
            q = p - H
            return q[2] > -0.24 and q[1] < 0.12 - 0.25 * max(q[2], 0) and (q[1] < 0.05 or q[2] > 0.15) \
                and not (q[1] > -0.12 and abs(q[0]) < 0.24 and q[2] > 0.1)

        for p in self.scatter(rng, 3200, hray, lambda p: 0.08 if p[1] < H[1] - 0.05 else 0.1, hkeep):
            q = p - H
            if q[1] < -0.05:  # the nape: close rows of uneven, soft feathers that lie down
                self.lay(HEAD, p, (q[0] * 0.8 + rng.uniform(-0.12, 0.12), -1.0, -0.9), 0.175 * rng.uniform(0.8, 1.2), rng.uniform(0.095, 0.125),
                         rng.uniform(0.0, 0.07), 'Head', rng.uniform(-0.3, 0.3), sheet=True)
                continue
            self.lay(HEAD, p, (q[0] * 0.8, -1.0, 0.05), rng.uniform(0.14, 0.21), rng.uniform(0.09, 0.125),
                     rng.uniform(0.03, 0.14), 'Head', rng.uniform(-0.2, 0.2))
        for x, y in ((-0.17, -0.03), (-0.06, -0.01), (0.06, -0.02), (0.17, -0.03), (-0.11, -0.1), (0.0, -0.1), (0.11, -0.1)):  # the crown's top
            self.lay(HEAD, self.surface(H + V((x, y, 0)), UP, 0.4), (x * 0.6, -1, 0), 0.17, 0.115, 0.05, 'Head', sheet=True)
        self.face()
        for s, t in ((-1, 'L'), (1, 'R')):  # the trousers
            hip, knee, ank, _ = self.leg_pts(s)
            for i in range(11):
                a = 2 * math.pi * (i + rng.uniform(-0.15, 0.15)) / 11
                z = [-0.01, 0.1, 0.17][i % 3] + rng.uniform(-0.015, 0.015)
                p = self.surface(knee + V((0, 0, z)), (math.sin(a), math.cos(a), 0), 0.24)
                self.lay(LEG, p, (0, 0, -1), rng.uniform(0.14, 0.2), 0.11, 0.1, 'Thigh' + t, sheet=True)
            for i in range(6):
                a = 2 * math.pi * (i + 0.3) / 6
                p = self.surface(ank + (knee - ank) * (0.62 + 0.2 * (i % 2)), (math.sin(a), math.cos(a), 0), 0.16)
                self.lay(LEG, p, (0, 0, -1), rng.uniform(0.09, 0.11) if s > 0 else 0.085, 0.09, 0.08, 'Shin' + t, sheet=True)
            c = ank
            for tip in self.toes(s)[:3]:  # and the feathered toes
                d = tip - c
                self.lay(LEG, self.surface(c + d * 0.35, UP, 0.2), d + V((0, 0, -0.02)), 0.1, 0.07, 0.03, 'Foot' + t, sheet=True)
        for i, a in enumerate((-36, -22, -8, 8, 22, 36)):
            f = unit((0, -0.62, -0.79))
            ax = unit((0, -0.79, 0.62))
            r = math.radians(-a)
            f = f * math.cos(r) + np.cross(ax, f) * math.sin(r)
            self.feather(TAIL, V((a * 0.0026, -0.27, 0.5)) - V((0, 0.0006, 0.0008)) * abs(a), f, (0, -0.79, 0.62),
                         0.44 - 0.0016 * abs(a), 0.15, 'Tail1', roll=4 if a > 0 else -4, rows=self.LONG, droop=-0.05)
        for x, ln in ((-0.085, 0.22), (0.0, 0.27), (0.08, 0.21)):
            self.lay(BODY, self.surface((x, -0.12, 0.6), (x * 2, -1, 0.2), 0.4), (x * 2, -0.75, -0.8), ln, 0.15, 0.02, 'Hips')

    def skeleton(self):
        out = super().skeleton()
        for b in out:
            if b.name == 'Tail1':
                b.head, b.tail = V((0, -0.24, 0.53)), V((0, -0.48, 0.22))
        return out

    def rows(self):
        """The breast: broad blunt feathers in staggered rows, each over the row beneath."""
        rng = np.random.default_rng(23)
        for z, n, a0, ln, w in ((0.5, 5, 40, 0.19, 0.13), (0.59, 6, 50, 0.22, 0.145), (0.69, 7, 58, 0.23, 0.15), (0.79, 6, 52, 0.23, 0.155),
                                (0.88, 7, 58, 0.22, 0.155), (0.97, 6, 50, 0.21, 0.15), (1.06, 7, 54, 0.19, 0.14), (1.14, 8, 56, 0.17, 0.125)):
            wild = 1.0 if z < 1.0 else 0.4
            for i in range(n):
                a = math.radians(-a0 + 2 * a0 * i / (n - 1) + rng.uniform(-3, 3) * wild)
                p = self.surface((0, 0, z + rng.uniform(-0.016, 0.016) * wild), (math.sin(a), math.cos(a), 0), 0.42)
                ln_ = ln * rng.uniform(0.9, 1.1)
                self.lay(BREAST, p, (p[0] * 0.5 + rng.uniform(-0.1, 0.1) * wild, 0, -1), ln_, w * rng.uniform(0.92, 1.08),
                         self.flat_under_belt(p, ln_, 0.12), curl=rng.uniform(-0.15, 0.15) * wild, rows=self.ROUND, ridge=0.06, sheet=True)
        for s in (-1, 1):  # the bare shoulder by the neck
            for x, y, ln in ((0.2, 0.15, 0.19), (0.24, 0.07, 0.18)):
                p = self.surface((0, 0, 1.13), (s * x, y, 0), 0.36)
                if s > 0 or abs(self.belt_off(p)) > 0.13:  # (none through the belt)
                    self.lay(BODY, p, (s * 0.5, 0.15, -1), ln, 0.12, 0.08, root=2.0, sheet=True)

    HEART = ([0, 12, 25, 42, 60, 90, 115, 135, 155, 180],
             [0.1, 0.15, 0.2, 0.265, 0.305, 0.315, 0.29, 0.255, 0.225, 0.205])

    def tuft(self):
        """The feathers of one ear tuft: (across, length as a share of the tuft's, lean outward, width, back)."""
        return ((0.0, 1.0, 0.0, 0.2, 0.0), (0.065, 0.82, 0.12, 0.185, -0.025), (-0.065, 0.72, -0.08, 0.175, -0.02),
                (0.035, 0.55, 0.04, 0.175, 0.035), (0.115, 0.5, 0.28, 0.15, -0.03))

    TUFT_OUT = 12  # the tufts spread wider than their bones by this much (deg): the skeleton stays v2's

    def face(self):
        rng = np.random.default_rng(9)
        H = self.H
        for row, (cnt, ln, y0, lf) in enumerate(((26, 0.105, 0.15, 0.16), (20, 0.18, 0.08, 0.25))):  # the ruff
            for i in range(cnt):
                a = -180 + 360 * (i + 0.5 * row + rng.uniform(-0.1, 0.1)) / cnt
                if abs(a) < 38:
                    continue  # the brow
                r = math.radians(a)
                rad = V((math.sin(r), 0, math.cos(r)))
                p = self.rim(rad * self.heart(a) * (1.0 + 0.08 * row), y0)
                k = (0.75 if row else 0.9) if abs(a) > 125 else 1.0
                self.lay(RUFF, p, rad + V((0, -0.35 - 0.5 * row, 0)), ln * k * rng.uniform(0.85, 1.15), rng.uniform(0.08, 0.105), lf,
                         'Head', rng.uniform(-0.12, 0.12), root=row, **({} if row else {'sheet': True, 'rows': self.SLIM, 'ridge': 0.06}))
        for x, z in ((0.0, 0.1), (-0.06, 0.17), (0.06, 0.17), (0.0, 0.22), (-0.14, 0.2), (0.14, 0.2)):  # the forehead's, laid flat
            p = self.surface(H, (x, 0.2, z), 0.4)
            self.lay(HEAD, p, (x * 0.5, -0.6, 1.0 - z * 3), 0.15, 0.1, 0.0, 'Head', root=4.0, sheet=True)
        for s, t in ((-1, 'L'), (1, 'R')):
            # the brow's cream plumes, from the beak's root over the eye
            for x, z, ln in ((0.035, 0.055, 0.17), (0.09, 0.08, 0.17), (0.155, 0.11, 0.17)):
                p = H + V((s * x, 0.262 - 0.3 * x, z))
                self.feather(BROW, p, (s * 1.0, -0.16, 0.6), (0, 0.85, 0.6), ln, 0.075, 'Head', lift=0.02, droop=0.04, ridge=0.2)
            for z, ln in ((-0.035, 0.12), (-0.075, 0.13)):  # whiskers beside the beak
                p = H + V((s * 0.035, 0.24, z))
                self.feather(BROW, p, (s * 1.0, -0.12, -0.75), (s * 0.2, 1, 0.1), ln, 0.05, 'Head', lift=0.02, ridge=0.12, sheet=True)
            base, tip = self.ear_points(s)
            d = tip - base
            size = np.linalg.norm(d) * 1.05
            d = turn(unit(d), V((0, 1, 0)), s * self.TUFT_OUT) * size
            for x, k, lean, w, back in self.tuft():
                b = base + V((s * x, back, -0.05 - 0.3 * abs(x)))
                self.feather(BROW, b, d / size + V((s * lean, 0, 0)), (s * 0.12, 0.92, 0.1), size * k, w, 'Ear' + t, lift=-0.05,
                             curl=-s * 0.12, ridge=0.2, root=1.0, rows=((-0.02, 0.6, 0.0), (0.3, 1.0, 0.0), (0.66, 0.6, 0.0)))

    # ------------------------------------------------------------------------------------------------------ the gear

    def wire(self, pts, r, part, bone, sides=4, gid=-6, closed=False):
        """A round wire along `pts` (closed: a ring)."""
        pts = [V(p, dtype=np.float64) for p in pts]
        m = len(pts)
        vs, gu, gv = [], [], []
        ref = None
        for i, p in enumerate(pts):
            a = pts[(i - 1) % m] if closed or i else p
            b = pts[(i + 1) % m] if closed or i < m - 1 else p
            d = unit(b - a)
            ref = unit(np.cross(d, UP if ref is None and abs(d[2]) < 0.9 else (V((1, 0.2, 0)) if ref is None else np.cross(ref, d))))
            w = np.cross(d, ref)
            for k in range(sides):
                q = 2 * math.pi * (k + 0.5) / sides
                vs.append(p + (ref * math.cos(q) + w * math.sin(q)) * r)
                gu.append(i / m)
                gv.append(k / sides)
        fs = []
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            fs += [(i * sides + k, i * sides + (k + 1) % sides, j * sides + (k + 1) % sides, j * sides + k) for k in range(sides)]
        o = mesh('wire', vs, fs, {'gu': gu, 'gv': gv, 'gid': [gid] * len(vs)},
                 out=lambda q: q - min(pts, key=lambda p: np.linalg.norm(q - p)))
        self.parts.append((o, part, bone, {}))

    def belt(self, width=0.075, off=0.068, sides=26):
        c, ax = self.BELT_AT, self.BELT_AX
        e1 = unit(np.cross(ax, (0, 1, 0)))
        e2 = np.cross(ax, e1)
        vs, gu, gv = [], [], []
        for i in range(sides + 1):
            a = 2 * math.pi * i / sides
            d = e1 * math.cos(a) + e2 * math.sin(a)
            hits = [self.surface(c + ax * h * width, d, 0.36) for h in (-0.5, 0, 0.5)]
            for (g, o), p in zip(((0, off * 0.7), (0.5, off), (1, off * 0.7)), hits):
                vs.append(p + d * o)
                gu.append(a * 0.32)
                gv.append(g)
        fs = [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(sides) for k in range(2)]
        o = mesh('belt', vs, fs, {'gu': gu, 'gv': gv, 'gid': [-1] * len(vs)}, out=lambda q: q - c - ax * ((q - c) @ ax))
        self.parts.append((o, LEATHER, 'Chest', {}))

    def on_belt(self, d, off):
        """(place, outward, along): a place on the belt toward d, `off` over the skin."""
        ax = self.BELT_AX
        d = unit(V(d) - ax * (V(d) @ ax))
        p = self.surface(self.BELT_AT, d, 0.36)
        return p + d * off, d, unit(np.cross(ax, d))

    def disc(self, c, n, r, part, bone, sides=12, gid=-7, up=UP):
        """A round badge: a raised rim round a sunk face, facing n; gu, t = the face's own axes (-1..1)."""
        n = unit(n)
        u = unit(np.cross(up, n))
        w = np.cross(n, u)
        vs, gv = [], []
        for k, h, g in ((1.0, -0.012, 1.0), (0.98, 0.016, 0.95), (0.78, 0.016, 0.8), (0.72, 0.007, 0.7)):
            for i in range(sides):
                a = 2 * math.pi * i / sides
                vs.append(c + (u * math.cos(a) + w * math.sin(a)) * r * k + n * h)
                gv.append(g)
        fs = [(m * sides + i, m * sides + (i + 1) % sides, (m + 1) * sides + (i + 1) % sides, (m + 1) * sides + i)
              for m in range(3) for i in range(sides)] + [tuple(range(3 * sides, 4 * sides))]
        o = mesh('badge', vs, fs, {'gu': [(V(v) - c) @ u / r for v in vs], 'gv': gv, 't': [(V(v) - c) @ w / r for v in vs],
                                   'gid': [gid] * len(vs)}, smooth=False, out=lambda q: (q - c) + n * r * 0.8)
        self.parts.append((o, part, bone, {}))

    def gear(self):
        H = self.H
        self.belt()
        # the scroll case, slung along the belt on the breast: leather with brass ends, the roll looking out on top
        p, n, al = self.on_belt((-0.12, 1, 0), 0.105)
        al = al if al[2] > 0 else -al
        n = unit(n + V((0, 0.15, 0)))
        al = unit(al - n * (al @ n))
        lo, hi = p - al * 0.2, p + al * 0.17
        self.case = (lo, hi)
        self.cuff(lo, hi, ((0.05, 0.062), (0.95, 0.062)), LEATHER, 'Chest', sides=10, gid=-8)
        self.cuff(lo - al * 0.015, lo + al * 0.06, ((0, 0.04), (0.2, 0.07), (0.85, 0.07), (1, 0.064)), METAL, 'Chest', sides=10, cap=True)
        self.cuff(hi - al * 0.055, hi + al * 0.008, ((0, 0.064), (0.12, 0.071), (0.85, 0.071), (1, 0.052)), METAL, 'Chest', sides=10)
        self.cuff(hi - al * 0.03, hi + al * 0.085, ((0, 0.042), (0.96, 0.044), (1.0, 0.03)), PAPER, 'Chest', sides=9, cap=True)
        for z in (0.3, 0.68):  # two loops hold it to the belt
            q = lo + (hi - lo) * z - n * 0.012
            self.cuff(q - al * 0.016, q + al * 0.016, ((0, 0.077), (1, 0.077)), LEATHER, 'Chest', sides=8)
        # the academy's badge on the belt between the wings
        q, m, _ = self.on_belt((0.02, -1, 0), 0.084)
        self.badge = q
        self.disc(q, m, 0.124, METAL, 'Chest', sides=14)
        # wire spectacles pushed up on the forehead: two round rims, the bridge, arms back past the tufts
        up = unit((0, -0.5, 0.86))
        nn = unit(np.cross((1, 0, 0), up))
        nn = nn if nn[1] > 0 else -nn
        R = 0.088
        c0 = self.surface(H, (0, 0.19, 0.2), 0.4) + nn * 0.052
        for s in (-1, 1):
            c = c0 + V((s * 0.112, -0.012, 0.0))
            e = unit(V((s, -0.16, 0)))
            self.wire([c + (e * math.cos(a) + up * math.sin(a)) * R for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], 0.0105,
                      METAL, 'Head', closed=True)
            a = c + e * R
            b = self.surface(H, (s * 0.3, 0.02, 0.12), 0.45) + V((s * 0.05, 0, 0.0))
            z = self.surface(H, (s * 0.3, -0.16, 0.05), 0.45) + V((s * 0.05, -0.02, 0.0))
            self.wire([a, b, z], 0.009, METAL, 'Head')
        self.wire([c0 + V((-0.028, 0.0, 0)) + up * 0.02, c0 + nn * 0.012 + up * 0.035, c0 + V((0.028, 0.0, 0)) + up * 0.02], 0.0095, METAL, 'Head')

    def skin(self, pet, bone, part, w):
        out = super().skin(pet, bone, part, w)
        names = [b.name for b in self.skeleton()]
        arms = [i for i, nm in enumerate(names) if nm.startswith('Wing')]
        belt = self.rest['gid'] == -1  # the belt stays on the trunk when the wings beat
        out[belt, names.index('Chest')] += out[np.ix_(belt, arms)].sum(axis=1)
        out[np.ix_(belt, arms)] = 0
        return out

    # --------------------------------------------------------------------------------------------------------- paint

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        h = tx.hexc
        H = self.H
        cls, t, x, rnd = self.cls, self.t, self.x, self.rnd
        ax = np.abs(x)
        n = ctx.n
        fm = ctx.part == FEATHER
        body = ctx.part == cr.PART_BODY
        bk = ctx.f['bk'] > 0.5
        n1, n2 = tx.fbm(P, 4.0, 3), tx.fbm(P, 24.0, 2, seed=3)
        rel = P - H
        umber, bark, tawny, buff, cream = (h(c) for c in (self.UMBER, self.BARK, self.TAWNY, self.BUFF, self.CREAM))
        root = self.lookup(ctx, 'root')
        d = t * self.ln  # studs from the root
        half = x * self.wd / 2

        def full(c):
            return np.tile(c, (n, 1))

        def is_(*k):
            return np.isin(cls, k)

        own = np.modf(rnd * 7.31)[0]
        # the skin between the feathers
        trunk = np.clip(ctx.w('Hips', 'Chest', 'Neck', 'ThighL', 'ThighR', 'ShinL', 'ShinR', 'FootL', 'FootR'), 0, 1)
        front = np.maximum(tx.smooth(0.0, 0.1, P[:, 1] + 0.05 * n2), ctx.w('ShinL', 'ShinR', 'FootL', 'FootR')) * trunk
        col = tx.mix(full(umber) * (1 + 0.14 * n1)[:, None], tawny * 0.85, front)
        col = tx.mix(col, tx.mix(buff, cream, 0.3), ctx.w('FootL', 'FootR') * (0.75 + 0.25 * np.sin(P[:, 1] * 150)))
        nape = body * ctx.w('Head') * tx.smooth(0.0, -0.08, rel[:, 1])  # what shows between the nape's feathers is down, not a dark gap
        col = tx.mix(col, tx.mix(tawny, umber, 0.3), nape * 0.8)
        col = np.where(body[:, None], tx.mix(col * 0.68, col * 1.08, np.clip(0.2 + self.scale, 0, 1)), col)

        # the back: tawny edges, a wide dark heart along the shaft, thin bars out of it
        zig = 0.006 * np.sin(half * 190 + rnd * 20)
        bars = tx.smooth(-0.15, 0.35, np.sin((d + zig) * 2 * math.pi / 0.075 + rnd * 6))
        heart = tx.smooth(0.62, 0.34, ax + 0.45 * t + 0.1 * n2)
        fcol = tx.mix(full(tawny), buff, tx.smooth(0.5, 1.0, t) * 0.55)
        fcol = tx.mix(fcol, umber, bars * 0.75)
        fcol = tx.mix(fcol, bark, heart * 0.9)
        fcol = tx.mix(fcol, umber, (own > 0.6) * 0.45)
        # the scapulars' pale outer half: two braces down the back
        brace = is_(BODY) & (root == 2)
        fcol = np.where(brace[:, None], tx.mix(fcol, tx.mix(cream, buff, 0.4), tx.smooth(0.15, 0.35, ax) * tx.smooth(0.15, 0.4, t) * (1 - 0.8 * bars * tx.smooth(0.75, 0.9, t)) * 0.85), fcol)
        # the rump's band: cream right across the back, dark above and below it, as one more bar of the wings
        rump = (is_(BODY) | body & (trunk > 0.5)) & (P[:, 1] < 0.02) & ((root != 2) | (np.abs(P[:, 0]) < 0.3))
        z = P[:, 2] + 0.012 * n2 + 0.02 * ax
        band = tx.smooth(self.RUMP[0] - 0.012, self.RUMP[0] + 0.012, z) * tx.smooth(self.RUMP[1] + 0.012, self.RUMP[1] - 0.012, z)
        edge = tx.smooth(self.RUMP[0] - 0.09, self.RUMP[0] - 0.05, z) * tx.smooth(self.RUMP[1] + 0.09, self.RUMP[1] + 0.05, z)
        fcol = np.where(body[:, None], col, fcol)
        fcol = tx.mix(fcol, tx.mix(full(bark), umber, 0.3), rump * edge * 0.85)
        fcol = tx.mix(fcol, tx.mix(cream, buff, 0.25), rump * band * 0.95)
        col = np.where(body[:, None], fcol, col)
        # crown and nape: dark streaks on tawny
        hc = tx.mix(full(tawny * 1.02), buff, tx.smooth(0.55, 1.0, t) * 0.5)
        hc = tx.mix(hc, bark, tx.smooth(0.42, 0.18, ax + 0.25 * t) * 0.85)
        fcol = np.where(is_(HEAD)[:, None], hc, fcol)
        # coverts: dark, a cream drop on the end of each: rows of spots along the wing
        great = is_(COV) & (root == 0)
        cc = tx.mix(full(umber), bark, tx.smooth(0.1, 0.6, t) * 0.75)
        cc = tx.mix(cc, tawny, tx.smooth(0.6, 0.95, ax) * 0.6)
        cc = tx.mix(cc, tawny, tx.smooth(0.74, 0.92, t) * ~great * 0.85)
        cc = tx.mix(cc, tx.mix(cream, buff, 0.4), tx.smooth(0.66, 0.78, t + 0.08 * ax) * great * 0.95)
        fcol = np.where(is_(COV)[:, None], cc, fcol)
        # the breast: above it broad black drops on tawny, below it a thin shaft streak and fine wavy bars on cream
        low = tx.smooth(1.0, 0.72, P[:, 2])
        bc = tx.mix(full(tx.mix(tawny, buff, 0.45)), tx.mix(cream, buff, 0.35), low)
        bc = tx.mix(bc * 0.82, bc * 1.05, tx.smooth(0.0, 0.6, t))
        bc = tx.mix(bc, tawny, tx.smooth(0.55, 1.0, ax) * 0.35)
        drop = tx.smooth(1.15, 0.8, np.hypot((d - 0.62 * self.ln) / (0.34 * self.ln), half / (0.036 - 0.014 * low)))
        bc = tx.mix(bc, bark, drop * 0.92)
        fine = tx.smooth(0.3, 0.75, np.sin((d + 0.008 * np.sin(half * 120 + rnd * 9)) * 2 * math.pi / 0.05))
        bc = tx.mix(bc, umber, fine * low * 0.6 * tx.smooth(0.2, 0.4, t))
        bc = tx.mix(bc, cream, tx.smooth(0.88, 1.0, t) * 0.5)
        fcol = np.where(is_(BREAST)[:, None], bc, fcol)
        lc = tx.mix(full(buff), cream, tx.smooth(0.2, 0.9, t) * 0.7)
        lc = tx.mix(lc, umber, tx.smooth(0.45, 0.8, np.sin(d * 2 * math.pi / 0.055 + rnd * 5)) * 0.45)
        fcol = np.where(is_(LEG)[:, None], lc, fcol)
        fcol = np.where(is_(UNDER)[:, None], tx.mix(tx.mix(full(buff), cream, 0.3) * 1.05, umber, fine * 0.35), fcol)
        # flight and tail feathers: the bars, dark and cream, unbroken across the wing
        fl = is_(PRIM, SEC, TAIL)
        phase = np.where(cls == TAIL, d / (self.BAR * 0.85), d / self.BAR) + 0.012 * np.sin(half * 150) + 0.06 * ax
        saw = np.abs(np.modf(phase + 0.12)[0] - 0.5) * 2  # 1 mid-dark .. 0 mid-pale
        dark = tx.smooth(0.4, 0.52, saw + 0.05 * n2)
        light = tx.mix(full(buff), cream, 0.3)
        light = tx.mix(light, tawny, tx.smooth(0.5, 0.1, np.abs(saw - 0.42) * 6) * 0.7)  # a rusty edge between the bars
        ff = tx.mix(light, tx.mix(full(bark), umber, 0.3 + 0.2 * n1), dark)
        ff = tx.mix(ff, bark, tx.smooth(0.86, 0.94, t) * 0.8)
        under = tx.mix(tx.mix(full(cream), buff, 0.7), umber, dark * 0.65)
        ff = np.where(bk[:, None], under, ff)
        fcol = np.where(fl[:, None], ff, fcol)
        # the ruff: the inner row pale with black ends that ring the face, the outer one tawny
        inner = is_(RUFF) & (root < 0.5)
        rc = tx.mix(full(buff), bark, tx.smooth(0.12, 0.42, t + 0.1 * n2))
        ro = tx.mix(full(tawny), bark, np.maximum(tx.smooth(0.5, 0.25, ax + 0.2 * t), tx.smooth(0.8, 1.0, t)) * 0.85)
        fcol = np.where(is_(RUFF)[:, None], np.where(inner[:, None], rc, ro), fcol)
        # the brow's plumes and the whiskers cream; the tufts black with a tawny inner vane
        bw = is_(BROW)
        tuft = bw & (root > 0.5)
        plume = tx.mix(full(cream), tawny, tx.smooth(0.55, 1.0, t) * 0.6)
        plume = tx.mix(plume, umber, tx.smooth(0.12, 0.04, ax) * 0.35)
        horn = tx.mix(full(tx.mix(tawny, buff, 0.4)), cream, tx.smooth(0.5, 0.95, ax) * 0.6)  # pale edges: they show on a dark ground
        horn = tx.mix(horn, bark, np.maximum(tx.smooth(0.42, 0.22, ax + 0.12 * n2), tx.smooth(0.72, 0.9, t)) * 0.95)
        rear = tx.mix(full(tx.mix(tawny, buff, 0.6)), cream, tx.smooth(0.35, 0.9, ax) * 0.55)  # their backs are pale: two horns, not one dark spike
        rear = tx.mix(rear, umber, np.maximum(tx.smooth(0.16, 0.06, ax) * 0.6, tx.smooth(0.76, 0.94, t) * 0.85))
        horn = np.where(bk[:, None], rear, horn)
        fcol = np.where(bw[:, None], np.where(tuft[:, None], horn, plume), fcol)
        # shaft, barbs, splits; a dark line at each feather's root sets it off the one above
        fcol = tx.mix(fcol, tx.mix(fcol, buff, 0.5), tx.smooth(0.08, 0.03, ax) * tx.smooth(1.0, 0.7, t) * 0.45 * ~bk * ~self.soft)
        fcol = fcol * (1 + 0.07 * self.barb - 0.28 * self.split + 0.12 * (own - 0.5) + 0.06 * n2)[:, None]
        fcol = fcol * (1 - 0.3 * tx.smooth(0.3, 0.0, t) * ~fl)[:, None]
        col = np.where(fm[:, None], fcol, col)

        # the face: two dishes of fine rings round the eyes, a black edge, the cream cross between them
        hd = np.clip(ctx.w('Head') + (ctx.part == cr.PART_LID), 0, 1) * ~fm
        ang = np.degrees(np.arctan2(rel[:, 0], rel[:, 2]))
        rr = np.hypot(rel[:, 0], rel[:, 2]) / np.interp(np.abs(ang), *self.HEART)
        disc = hd * tx.smooth(1.05, 0.98, rr) * tx.smooth(0.0, 0.06, rel[:, 1])
        near = np.full(n, 9.0)
        for s in (-1, 1):
            c = self.eye_centre(s)
            near = np.minimum(near, np.hypot(P[:, 0] - c[0], P[:, 2] - c[2]))
        radial = tx.vnoise(np.stack([ang * 0.3, rr * 2.5, np.zeros(n)], axis=1))
        rings = tx.smooth(0.2, 0.8, np.sin((near + 0.006 * radial) * 2 * math.pi / 0.03))
        fc = tx.mix(full(tx.mix(buff, cream, 0.6)), tawny, tx.smooth(0.1, 0.2, near) * 0.6)
        fc = tx.mix(fc, umber, rings * 0.42 * tx.smooth(0.09, 0.115, near)) * (1 + 0.14 * radial)[:, None]
        fc = tx.mix(fc, bark, tx.smooth(0.86, 1.0, rr) * 0.85)
        col = tx.mix(col, fc, disc)
        cross = np.zeros(n)
        for s in (-1, 1):
            cross = np.maximum(cross, tx.smooth(0.05, 0.02, seg_dist(P, H + V((s * 0.02, 0.24, -0.02)), H + V((s * 0.2, 0.17, 0.13)))[1]))
            cross = np.maximum(cross, tx.smooth(0.045, 0.015, seg_dist(P, H + V((s * 0.03, 0.24, -0.04)), H + V((s * 0.11, 0.17, -0.15)))[1]))
        col = tx.mix(col, cream, cross * hd * 0.95)
        col = tx.mix(col, bark, tx.smooth(self.EYE_R * 1.36, self.EYE_R * 1.08, near) * hd * (rel[:, 1] > 0.05) * 0.95)  # the eyes' black rims
        col = tx.mix(col, cream, hd * body * tx.smooth(-0.16, -0.2, rel[:, 2]) * tx.smooth(0.04, 0.12, rel[:, 1]) * 0.8)  # the bib
        bd = np.minimum(seg_dist(P, H + V((0, 0.245, -0.04)), H + V((0, 0.292, -0.095)))[1],
                        seg_dist(P, H + V((0, 0.292, -0.095)), H + V((0, 0.272, -0.165)))[1])
        beak = tx.smooth(0.05, 0.04, bd) * hd * (rel[:, 2] < -0.015)
        col = tx.mix(col, tx.mix(full(h('#3A342F')), h('#8C8272'), tx.smooth(0.2, 0.8, N[:, 2]) * 0.8), beak)
        # shade: creases on the skin, the whole bird's on everything
        ao = np.where(body, 0.55 + 0.45 * ctx.ao, 1.0) * (0.42 + 0.58 * tx.smooth(0.05, 0.85, ctx.f['vao']))
        ao = np.where((ctx.part == cr.PART_EYE) | (ctx.part == cr.PART_LID), 1.0, ao)
        ao = ao + (1 - ao) * 0.65 * disc
        shade = h('#5C4640')
        col = col * (shade + (1 - shade) * ao[:, None])
        col = col * (0.95 + 0.1 * np.clip(N[:, 2], -0.4, 1))[:, None]
        lidm = ctx.part == cr.PART_LID
        col[lidm] = tx.mix(np.tile(tx.mix(tawny, umber, 0.35), (lidm.sum(), 1)), bark, tx.smooth(0.55, 0.95, ctx.f['rim'][lidm]))
        dl = np.min([np.linalg.norm(P - (self.eyeball(s) + V((0, 0.3, 0.05))), axis=1) for s in (-1, 1)], axis=0)
        fine = tx.smooth(0.1, 0.8, np.sin(dl * 260 + 2 * n2))
        col[lidm] = tx.mix(col, tx.mix(buff, cream, 0.3), fine * 0.45)[lidm]  # fine down on the lids
        self.paint_gear(ctx, col, ao)
        col = self.eyes(ctx, col)
        for s in (-1, 1):  # the pupil stays whole: the glint lies beside it
            c, g = self.eyeball(s), self.gaze(s)
            sd = unit(np.cross(g, UP))
            v = P - c
            v = v / np.maximum(np.linalg.norm(v, axis=1), 1e-6)[:, None]
            pu = np.hypot(v @ sd / self.PUPIL[0], v @ np.cross(sd, g) / self.PUPIL[1])
            on = (ctx.part == cr.PART_EYE) * (np.sign(P[:, 0]) == s) * (v @ g > 0)
            col = tx.mix(col, h('#0A0705'), on * tx.smooth(1.06, 0.94, pu) * tx.smooth(0.978, 0.97, v @ unit(g + V((0.45, 0, 0.55)))))
        em = ctx.part == cr.PART_EYE  # the brow's shade on the eye
        dz = P[:, 2] - self.eyeball(1)[2]
        col = tx.mix(col, bark, em * tx.smooth(0.02, 0.07, dz) * 0.75)
        return np.clip(col, 0, 1)

    def paint_gear(self, ctx, col, ao):
        h = tx.hexc
        P, N = ctx.P, ctx.N
        gu, gv, gid, t = ctx.f['gu'], ctx.f['gv'], ctx.f['gid'], ctx.f['t']
        n3, n4 = tx.fbm(P, 45.0, 3, seed=9), tx.fbm(P, 9.0, 2, seed=2)
        shade = (0.45 + 0.55 * ao)[:, None]

        def full(c):
            return np.tile(h(c), (ctx.n, 1))

        def put(m, c, k=shade):
            col[m] = (c * k)[m]

        edge = np.minimum(gv, 1 - gv) * 2
        base = full('#6B2F22') * (1 + 0.2 * n3 + 0.16 * n4)[:, None]  # oxblood
        base = tx.mix(base, h('#A8683F'), tx.smooth(0.3, 0.05, edge + 0.12 * n3) * 0.7)
        base = tx.mix(base, h('#E2CC96'), tx.smooth(0.12, 0.05, np.abs(edge - 0.42)) * (np.sin(gu * 230) > 0) * 0.85)
        case = np.abs(gid + 8) < 0.5
        cs = full('#3E4A3A') * (1 + 0.2 * n3 + 0.2 * n4)[:, None]  # the case: dark green leather, tooled in gold
        cs = tx.mix(cs, h('#D9A94C'), np.maximum(tx.smooth(0.02, 0.01, np.abs(np.abs(gv - 0.5) - 0.2)),
                                                 tx.smooth(0.05, 0.02, np.abs(np.abs(gv - 0.5) * 3 - np.abs(np.modf(gu * 5)[0] - 0.5))) * (np.abs(gv - 0.5) < 0.17)) * 0.85)
        put(ctx.part == LEATHER, np.where(case[:, None], cs, base))
        sky = np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
        br = tx.mix(full('#8A5A22'), h('#F4CE74'), np.clip(tx.smooth(0.2, 0.75, sky) + 0.2 * n3, 0, 1))
        br = tx.mix(br, h('#5A3A1C'), tx.smooth(0.25, 0.6, n4 + 0.5 * n3) * 0.35)
        wire = np.abs(gid + 6) < 0.5
        br = tx.mix(br, h('#FFE09A'), wire * 0.35)
        # the badge: an open book under a star
        bad = np.abs(gid + 7) < 0.5
        inn = bad & (gv < 0.76)
        br = np.where(inn[:, None], full('#243A5A') * (1 + 0.15 * n3)[:, None], br)
        gx = np.abs(gu)
        mid = -0.14 + 0.1 * np.sin(np.clip(gx / 0.56, 0, 1) * math.pi) - 0.05 * gx  # the pages' curve
        book = (gx < 0.56) & (np.abs(t - mid) < 0.23) & (gx > 0.035)
        sy = t - 0.42
        star = np.minimum(gx + 3 * np.abs(sy), np.abs(sy) + 3 * gx) < 0.24
        br = tx.mix(br, h('#FFF6DC'), inn * (book | star))
        put(ctx.part == METAL, br, np.where((bad | wire)[:, None], np.maximum(shade, 0.92), shade))
        paper = full('#EADBB2') * (1 + 0.12 * n3)[:, None]
        paper = tx.mix(paper, h('#8A6A3E'), tx.smooth(0.92, 1.0, gv) * 0.6 + tx.smooth(0.1, 0.0, np.abs(gu - 0.5) * 6) * 0.4)
        paper = tx.mix(paper, h('#B0342A'), tx.smooth(0.14, 0.11, np.abs(gv - 0.6)) * 0.95)
        put(ctx.part == PAPER, paper)
        col[ctx.part == CLAW] = h('#1C1613')

    def metal_rough(self, ctx):
        out = np.zeros((ctx.n, 3))
        out[:, 1] = 0.88
        for part, rough, metal in ((cr.PART_EYE, 0.12, 0), (LEATHER, 0.6, 0), (METAL, 0.36, 0.45), (CLAW, 0.4, 0), (PAPER, 0.9, 0)):
            out[ctx.part == part, 1] = rough
            out[ctx.part == part, 2] = metal
        inn = (np.abs(ctx.f['gid'] + 7) < 0.5) & (ctx.f['gv'] < 0.76)
        out[inn, 1], out[inn, 2] = 0.4, 0.0
        return out


SPEC = Owl()
