"""The wolf pup (postac.pet_szczenie, 2026-12-23): the child of spec_wolf's wolf on the same `quad` skeleton, two coats
and two grown-up's things far too big for it: `pet_pup_snow` (pet_s1_snowpup: white with a blue shade, a huge wool scarf
with a brass bell) and `pet_pup_wolf` (pet_s2_wolfpup: grey, a grown man's belt slung over the back, a stick in it).
A pup by its proportions: a big domed head on a short neck, a short blunt muzzle, a round belly, short legs on paws it
has yet to grow into, one ear still folded. Down, not scales: few soft tufts that leave the coat at its own colour.

Budget: 7000 triangles, atlas 1024.   python build.py pup --out DIR   (PUP_VARIANT = a | b, the two first tries)"""

import math
import os

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import creature as cr
import petkit as pk
import sdf
import texel as tx
import spec_wolf as sw
from quad import V, seg_dist, side
from spec_wolf import CLAW, CLOTH, LEATHER, LOCK, METAL, UP, Wolf, mesh, unit

WOOD, LEAF = cr.PART_EXTRA + 7, cr.PART_EXTRA + 8


class Pup(Wolf):
    ID = 'pet_pup'
    VARIANT = 'a'
    BOX = ((-0.5, -1.05, -0.02), (0.5, 1.02, 1.4))
    TRIS = 3500
    HEIGHT = 1.7
    SMOOTH = 6
    DETAIL = {'Head': 1.6, 'Jaw': 1.6, 'EarL': 1.2, 'EarR': 1.2}
    FUR_ACROSS = (20.0, 56.0)
    FUR_ALONG = (4.5, 11.0)  # short hair: the strands of a pup's down are short
    FUR_DEPTH = 0.009
    EYE_R = 0.041
    EYE_AT = (0.1, 0.15, 0.012)
    GAZE = (0.42, 1.0, 0.02)
    EYE_SINK = 0.018
    SOCKET = (0.046, 0.034, 0.026)
    SOCKET_TURN = (32, 12)
    NOSE = (0.0, 0.272, -0.064)
    NOSE_R = 0.034
    EAR_BASE = (0.12, -0.05, 0.108)
    EAR_TIP = (0.19, -0.075, 0.312)
    EAR_R = (0.092, 0.022)
    EAR_N = (0.36, 1.0, 0.12)
    EAR_FLAT = 0.4
    FLOP = -1  # the side of the ear that has not stood up yet
    PUPIL = (0.5, 0.53)
    MUZZLE = (0.094, 0.06)
    SKIP = ()

    def __init__(self, variant=None):
        self.VARIANT = variant or self.VARIANT
        if self.VARIANT == 'a':  # a round pup of two months: all head, belly and paws
            self.H = V((0, 0.483, 0.841))
            self.SPINE = [(0, -0.253, 0.491), (0, -0.101, 0.505), (0, 0.034, 0.509), (0, 0.143, 0.519), (0, 0.244, 0.574),
                          (0, 0.328, 0.657), (0, 0.393, 0.741)]
            self.TAIL = [(0, -0.379, 0.528), (0, -0.472, 0.509), (0, -0.555, 0.463), (0, -0.629, 0.407),
                         (0, -0.694, 0.347), (0, -0.759, 0.306)]
            self.TAIL_R = [0.053, 0.066, 0.074, 0.068, 0.052, 0.02]
            self.LEGS = {
                'scap': (0.095, 0.169, 0.62), 'shoulder': (0.128, 0.243, 0.435), 'elbow': (0.138, 0.155, 0.315), 'wrist': (0.133, 0.201, 0.144),
                'fball': (0.133, 0.238, 0.054), 'ftoe': (0.133, 0.349, 0.031), 'hip': (0.114, -0.261, 0.463), 'knee': (0.142, -0.15, 0.319),
                'hock': (0.138, -0.335, 0.181), 'hball': (0.133, -0.294, 0.052), 'htoe': (0.133, -0.192, 0.031),
            }
            self.LEG_R = {'arm': (0.078, 0.066), 'fore': (0.064, 0.058), 'wrist': (0.058, 0.06), 'thigh': (0.1, 0.072),
                          'shin': (0.064, 0.052), 'hock': (0.049, 0.053)}
            self.PAWS = (0.087, 0.107, 0.057)
            self.BODY = dict(chest=(0.166, 0.176, 0.184), front=(0.126, 0.112, 0.156), belly=(0.174, 0.16),
                             hips=(0.153, 0.15, 0.155), neck=(0.148, 0.138, 0.13), head=1.08)
        else:  # a lanky one of four months: long legs, ears and tail grown first
            self.H = V((0.0, 0.62, 1.06))
            self.SPINE = [(0, -0.36, 0.7), (0, -0.15, 0.71), (0, 0.05, 0.715), (0, 0.22, 0.725), (0, 0.35, 0.79),
                          (0, 0.45, 0.88), (0, 0.53, 0.97)]
            self.TAIL = [(0, -0.52, 0.74), (0, -0.62, 0.69), (0, -0.7, 0.6), (0, -0.76, 0.5), (0, -0.82, 0.41),
                         (0, -0.9, 0.34)]
            self.TAIL_R = [0.052, 0.064, 0.074, 0.072, 0.056, 0.022]
            self.EAR_TIP = (0.2, -0.085, 0.36)
            self.EAR_R = (0.09, 0.014)
            self.EYE_AT = (0.084, 0.124, 0.014)
            self.NOSE = (0.0, 0.298, -0.066)
            self.LEGS = {
                'scap': (0.1, 0.26, 0.84), 'shoulder': (0.13, 0.35, 0.62), 'elbow': (0.14, 0.23, 0.45),
                'wrist': (0.135, 0.3, 0.19), 'fball': (0.135, 0.345, 0.062), 'ftoe': (0.135, 0.475, 0.036),
                'hip': (0.115, -0.37, 0.66), 'knee': (0.145, -0.225, 0.46), 'hock': (0.14, -0.46, 0.25),
                'hball': (0.135, -0.41, 0.06), 'htoe': (0.135, -0.29, 0.036),
            }
            self.LEG_R = {'arm': (0.074, 0.06), 'fore': (0.056, 0.048), 'wrist': (0.052, 0.058), 'thigh': (0.1, 0.066),
                          'shin': (0.058, 0.044), 'hock': (0.043, 0.05)}
            self.PAWS = (0.092, 0.118, 0.063)
            self.BODY = dict(chest=(0.155, 0.21, 0.205), front=(0.12, 0.125, 0.17), belly=(0.155, 0.135),
                             hips=(0.142, 0.175, 0.155), neck=(0.14, 0.13, 0.12), head=0.9)
        self.SCALE = self.HEIGHT / (self.H[2] + self.EAR_TIP[2] + 0.012)

    # ------------------------------------------------------------------------------------------------ the body

    def torso(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        sp = [V(p) for p in self.SPINE]
        b = self.BODY
        F.add(E(sp[3] + V((0, 0.02, -0.03)), b['chest'], sdf.euler(rx=-8), tag='Chest'), k=0.06)
        F.add(E(sp[3] + V((0, 0.115, -0.02)), b['front'], sdf.euler(rx=-16), tag='Chest'), k=0.07)
        F.add(RC(sp[2] + V((0, 0.05, -0.02)), sp[1] + V((0, 0.0, -0.015)), *b['belly'], tag='Spine2'), k=0.09)
        F.add(RC(sp[1] + V((0, 0.08, -0.01)), sp[1] + V((0, -0.1, -0.005)), b['belly'][1], b['belly'][1] * 0.97,
                 tag='Spine1'), k=0.09)
        F.add(E(sp[0], b['hips'], sdf.euler(rx=12), tag='Hips'), k=0.08)
        F.add(RC(sp[4] + V((0, -0.04, 0)), sp[5], b['neck'][0], b['neck'][1], tag='Neck1'), k=0.08)
        F.add(RC(sp[5], sp[6] + V((0, 0.02, 0)), b['neck'][1], b['neck'][2], tag='Neck2'), k=0.07)

    def head(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        H, q = self.H, self.BODY['head']
        nose = H + self.v(self.NOSE)
        m = self.MUZZLE
        F.add(E(H, V((0.18, 0.172, 0.15)) * q, tag='Head'), k=0.05)
        F.add(E(H + V((0, -0.03, 0.045)) * q, V((0.155, 0.142, 0.13)) * q, tag='Head'), k=0.05)  # the domed brow
        side(lambda s: F.add(E(H + V((s * 0.105, 0.0, -0.065)) * q, V((0.09, 0.118, 0.08)) * q, sdf.euler(rz=s * 14),
                               tag='Head'), k=0.05))
        # a short blunt muzzle under a clear stop
        F.add(RC(H + V((0, 0.09, -0.052)), nose + V((0, -0.05, -0.01)), m[0], m[1], tag='Head'), k=0.05)
        F.add(E(nose + V((0, -0.09, 0.016)), (0.038, 0.1, 0.034), sdf.euler(rx=-8), tag='Head'), k=0.035)
        F.add(E(nose, (self.NOSE_R, self.NOSE_R * 0.8, self.NOSE_R * 0.8), tag='Head'), k=0.014)
        F.add(RC(H + V((0, 0.05, -0.1)), nose + V((0, -0.058, -0.056)), 0.07, 0.042, tag='Jaw'), k=0.04)
        # the wolf's brow, softer
        side(lambda s: F.add(E(self.eye_centre(s) + V((-s * 0.004, -0.008, 0.05)), (0.05, 0.034, 0.018),
                               sdf.euler(rx=-14) @ sdf.euler(ry=-s * 6) @ sdf.euler(rz=-s * 24), tag='Head'), k=0.03))
        for s in (-1, 1):
            F.cut(sdf.sphere(nose + V((s * 0.016, 0.025, 0.002)), 0.0095), k=0.006)

    def mouth(self, s):
        nose = self.H + self.v(self.NOSE)
        return self.H + V((s * 0.068, 0.142, -0.109)), nose + V((s * 0.022, -0.02, -0.045))

    def flop(self, s):
        """The folded ear: where it breaks and where its tip hangs."""
        base, tip = self.ear_points(s)
        up = tip - base
        fold = base + up * 0.66 + V((s * 0.01, 0.0, 0))
        return base, fold, fold + V((s * 0.05, 0.105, -0.115)) * (np.linalg.norm(up) / 0.22)

    def ear(self, F, s):
        name = 'Ear' + ('L' if s < 0 else 'R')
        if s != self.FLOP:  # up, its tip rounded; the hollow stops short of it
            base, tip = self.ear_points(s)
            n = self.ear_normal(s)
            F.add(sdf.flat(sdf.round_cone(base, tip, *self.EAR_R, tag=name), base, n, self.EAR_FLAT), k=0.035)
            a = base + n * 0.044 + (tip - base) * 0.12
            F.cut(sdf.flat(sdf.round_cone(a, base + (tip - base) * 0.8 + n * 0.03, self.EAR_R[0] * 0.72, 0.012),
                           base + n * 0.044, n, 0.3), k=0.012)
            return
        base, fold, end = self.flop(s)
        n = self.ear_normal(s)
        r = self.EAR_R[0]
        F.add(sdf.flat(sdf.round_cone(base, fold, r, r * 0.62, tag=name), base, n, self.EAR_FLAT), k=0.035)
        d = unit(end - fold)
        out = unit(np.cross(np.cross(d, V((s * 0.45, 1.0, 0.75))), d))
        F.add(sdf.flat(sdf.round_cone(fold + d * 0.006, end, r * 0.66, 0.02, tag=name), fold, out, 0.32), k=0.02)
        hollow = sdf.round_cone(base + n * 0.042 + (fold - base) * 0.1, fold + n * 0.02 - V((0, 0, 0.03)), r * 0.66, r * 0.3)
        F.cut(sdf.flat(hollow, base + n * 0.042, n, 0.3), k=0.012)

    def foot(self, F, at, k, tag):
        """A big soft paw: four round toes over the ground."""
        w, l, h = (x * k for x in self.PAWS)
        F.add(sdf.ellipsoid(at + V((0, 0.03, -0.001)), (w, l, h), tag=tag), k=0.03)
        for dx in (-0.52, -0.18, 0.18, 0.52):
            F.add(sdf.sphere(at + V((dx * w, l * (0.98 - abs(dx) * 0.5), -h * 0.33)), h * 0.62, tag=tag), k=0.013)

    def front_leg(self, F, s):
        E, RC = sdf.ellipsoid, sdf.round_cone
        t = 'L' if s < 0 else 'R'
        j, r = self.leg(s), self.LEG_R
        k = r['arm'][0] / 0.088
        F.add(E((s * 0.128 * k, j['shoulder'][1] - 0.05, j['shoulder'][2] + 0.05), (0.09 * k, 0.12 * k, 0.17 * k),
                sdf.euler(rx=12), tag='Scap' + t), k=0.07)
        F.add(RC(j['shoulder'] + V((0, 0.0, 0.03)), j['elbow'], *r['arm'], tag='Arm' + t), k=0.05)
        F.add(RC(j['elbow'], j['wrist'], *r['fore'], tag='Fore' + t), k=0.04)
        F.add(RC(j['wrist'], j['fball'] + V((0, 0, 0.012)), *r['wrist'], tag='Wrist' + t), k=0.03)
        self.foot(F, j['fball'], 1.0, 'Paw' + t)

    def hind_leg(self, F, s):
        E, RC = sdf.ellipsoid, sdf.round_cone
        t = 'L' if s < 0 else 'R'
        j, r = self.leg(s), self.LEG_R
        F.add(E((s * 0.122, j['hip'][1] + 0.045, j['hip'][2] - 0.05), (0.088, 0.138, 0.152), sdf.euler(rx=-16),
                tag='Thigh' + t), k=0.07)
        F.add(RC(j['hip'] + V((s * 0.01, 0.02, -0.03)), j['knee'], *r['thigh'], tag='Thigh' + t), k=0.05)
        F.add(RC(j['knee'], j['hock'], *r['shin'], tag='Shin' + t), k=0.04)
        F.add(RC(j['hock'], j['hball'] + V((0, 0, 0.012)), *r['hock'], tag='Hock' + t), k=0.03)
        self.foot(F, j['hball'], 0.94, 'Foot' + t)

    # -------------------------------------------------------------------------------------------------- down

    def fluff(self, c, d, flow, length, width, lift=0.35, seed=0, wisps=0.5, thick=0.5):
        self.lock(self.surface(c, d), flow, length, width, lift, thick, seed=seed, wisps=wisps,
                  curl=float(np.random.default_rng(seed * 17 + 3).uniform(-0.3, 0.3)))

    NECK_FLUFF = True
    FLANK = ((0.205, 58), (0.215, 84), (0.165, 104), (-0.05, 72), (-0.13, 98), (0.045, 88), (-0.1, 52), (-0.02, 104), (-0.16, 70), (0.02, 58), (-0.075, 118),
             (0.075, 66), (-0.045, 40), (0.06, 112), (-0.15, 46), (0.005, 80), (-0.105, 78), (0.095, 94), (-0.18, 88),
             (-0.19, 58), (0.1, 48), (-0.215, 102), (-0.22, 76), (-0.255, 90), (-0.25, 58), (-0.21, 40), (-0.285, 72),
             (-0.225, 118))

    def under(self, y, a):
        """Whether something lies on the back at (y, angle): no tuft there."""
        return False

    def coat(self):
        """Down: tufts where a pup is fluffy (cheeks, crown, chest, breeches, tail), a few on the back."""
        sp = [V(p) for p in self.SPINE]
        H, q = self.H, self.BODY['head']
        nx = unit(sp[6] - sp[4])
        for s in (-1, 1):
            for i, (dz, dy, ln, out) in enumerate(((0.035, -0.07, 0.1, 0.7), (-0.01, -0.045, 0.13, 0.85),
                                                   (-0.055, -0.02, 0.15, 0.95), (-0.095, 0.01, 0.13, 0.7),
                                                   (-0.125, 0.045, 0.1, 0.4))):
                self.fluff(H + V((0, dy, dz)) * q, V((s, 0, -0.14 * i)), V((s * out, -1.0, -0.1 - 0.3 * i)), ln * q, 0.066, 0.5,
                           seed=40 + i, wisps=0.7)
        for i, (x, y, ln) in enumerate(((0.0, -0.01, 0.1), (-0.05, -0.06, 0.11), (0.045, -0.065, 0.12))):  # the crown
            self.fluff(H + V((x, y, 0)), (0, 0, 1), (x * 3, -1, 0.35), ln, 0.055, 0.5, seed=58 + i, wisps=1)
        if self.NECK_FLUFF:
            def flow(a, r):
                return -nx + V((0, 0, -0.35 * (1 - math.cos(math.radians(a)))))
            self.ring(sp[4] + (sp[5] - sp[4]) * 0.2, nx, 13, 0.14, 0.078, flow, 0.36, 5, scale=lambda a: 1.0 - 0.25 * max(math.cos(math.radians(a)), 0) + 0.2 * max(-math.cos(math.radians(a)), 0))
            self.ring(sp[5] + (sp[6] - sp[5]) * 0.4, nx, 11, 0.14, 0.07, flow, 0.48, 7)
        # the bib
        for i, (z, ln) in enumerate(((0.06, 0.15), (-0.03, 0.14))):
            for x in (-0.06, 0.005, 0.065):
                self.fluff(sp[3] + V((x, 0.05, z)), (0, 1, -0.1), (x * 2, -0.25, -1), ln, 0.066, 0.3, seed=70 + i, wisps=0.8)
        # the back and the croup: low, sparse, no rows
        rng = np.random.default_rng(4)
        for i, (y, a) in enumerate(((0.06, 30), (0.0, -48), (-0.1, 8), (-0.13, 62), (-0.17, -34), (-0.23, 34), (-0.27, -72),
                                    (-0.3, -4), (-0.34, 70), (-0.38, 32), (-0.4, -38), (-0.2, 5), (-0.26, 62), (-0.3, -50),
                                    (-0.34, 14), (-0.36, -76), (-0.15, 84), (-0.13, -80), (-0.41, 2), (-0.24, -14))):
            y = y * (0.88 if self.VARIANT == 'a' else 1.2)
            if self.under(y, a):
                continue
            r = math.radians(a)
            d = V((math.sin(r), -0.35 if y < -0.33 else 0, math.cos(r)))
            z = np.interp(y, [p[1] for p in sp], [p[2] for p in sp])
            self.fluff((0, y, z - 0.01), d, (0.35 * math.sin(r), -1, -0.25 * abs(a) / 90), 0.15 * rng.uniform(0.75, 1.25), 0.07,
                       0.17, seed=120 + i, wisps=0.8, thick=0.34)
        for s in (-1, 1):
            j = self.leg(s)
            for q_, k, b in ((j['fball'], 1.0, 'Paw'), (j['hball'], 0.94, 'Foot')):
                w, l, h = (x * k for x in self.PAWS)
                for dx in (-0.52, -0.18, 0.18, 0.52):
                    self.claw(q_ + V((dx * w, l * (0.98 - abs(dx) * 0.5) + h * 0.44, -h * 0.36)), b, s)
            self.fluff(j['shoulder'] + V((-s * 0.05, -0.02, 0.05)), (s, 0, 0), (0, -0.8, -1), 0.12, 0.085, 0.2, seed=50)
            self.fluff(j['shoulder'] + V((-s * 0.05, 0.03, -0.03)), (s, 0, 0), (0, -0.7, -1), 0.11, 0.08, 0.2, seed=51)
            for i, (dz, ln) in enumerate(((0.03, 0.13), (-0.05, 0.12))):  # breeches
                self.fluff(j['hip'] + V((s * 0.02, -0.02, dz)), (s * 0.4, -1, 0), (s * 0.25, -1, -0.9), ln, 0.085, 0.45,
                           seed=90 + i, wisps=0.7)
            self.fluff(j['hip'] + V((0, 0.05, -0.06)), (s, 0, 0), (0, -0.9, -0.8), 0.12, 0.08, 0.2, seed=95)
        self.flank_tufts = {}
        for s in (-1, 1):  # the smooth sides: ten low tufts each, wherever nothing lies on them
            put = kept = 0
            for i, (y, a) in enumerate(self.FLANK):
                y, a = y + rng.uniform(-0.012, 0.012), s * (a + rng.uniform(-6, 6))
                if put == 10 or self.under(y, a):
                    continue
                put += 1
                r, first = math.radians(a), self.gid + 1
                self.fluff((0, y, np.interp(y, [p[1] for p in sp], [p[2] for p in sp]) - 0.01), (math.sin(r), 0, math.cos(r)),
                           (0.1 * s, -1, -0.45), 0.12 * rng.uniform(0.8, 1.2), 0.068, 0.2, seed=200 + i, wisps=0.3, thick=0.36)
                kept += any(g not in self.SKIP for g in range(first, self.gid + 1))
            self.flank_tufts['L' if s < 0 else 'R'] = kept
        for i, y in enumerate((-0.07, -0.15)):  # the belly's fringe, behind the girth
            for s in (-1, 1):
                self.fluff((s * 0.05, y, sp[2][2]), (s * 0.35, 0, -1), (s * 0.1, -1, -0.2), 0.07, 0.07, 0.12, seed=80 + i, wisps=0)
        tl = self.tail()
        for i, (n, ln, w) in enumerate(((5, 0.11, 0.075), (6, 0.12, 0.08), (6, 0.12, 0.08), (5, 0.12, 0.07))):
            d = unit(tl[i + 2] - tl[i + 1])
            self.ring(tl[i + 1] + (tl[i + 2] - tl[i + 1]) * 0.3, d, n, ln, w, lambda a, r, d=d: d, 0.42, 100 + i,
                      jitter=0.35)

    # -------------------------------------------------------------------------------------------- laid pieces

    def put(self, name, vs, fs, part, bone='Chest', gu=None, gv=None, gid=-1, out=None, smooth=True, rnd=None):
        n = len(vs)
        at = {'gid': [gid] * n, 'gu': gu if gu is not None else [0.0] * n, 'gv': gv if gv is not None else [0.5] * n,
              'rnd': rnd if rnd is not None else [0.0] * n}
        self.parts.append((mesh(name, vs, fs, at, out=out, smooth=smooth), part, bone, {}))

    def tube(self, name, path, rads, part, sides=8, closed=False, ups=None, flat_=None, gid=-1, bone='Chest', caps=False,
             lump=0.0, seed=0, smooth=True):
        """A tube along `path`; radii per point, squashed by `flat_` along `ups` (its normal there)."""
        path = [V(p, dtype=np.float64) for p in path]
        n = len(path)
        rng = np.random.default_rng(seed)
        vs, gu, gv, ctr = [], [], [], []
        ln = 0.0
        for i in range(n + (1 if closed else 0)):
            p = path[i % n]
            a, b = (path[(i - 1) % n], path[(i + 1) % n]) if closed else (path[max(i - 1, 0)], path[min(i + 1, n - 1)])
            d = unit(b - a)
            u = V(ups[i % n]) if ups is not None else V((0.0, 0.05, 1.0))
            u = unit(u - d * (u @ d))
            w = np.cross(d, u)
            if i:
                ln += np.linalg.norm(p - path[i - 1])
            r = rads[i % n]
            f = 1.0 if flat_ is None else flat_
            if closed and i == n:
                vs += vs[:sides + 1]
            else:
                for k in range(sides + 1):
                    q = 2 * math.pi * k / sides + math.pi
                    if k == sides:
                        vs.append(vs[-sides])
                        continue
                    m = r * (1 + lump * rng.uniform(-1, 1))
                    vs.append(p + (u * math.cos(q) * f + w * math.sin(q)) * m)
            for k in range(sides + 1):
                gu.append(ln)
                gv.append(k / sides)
            ctr.append(p)
        m = sides + 1
        rows = len(ctr)
        fs = [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for i in range(rows - 1) for k in range(sides)]
        if caps:
            fs += [tuple(range(sides))[::-1], tuple((rows - 1) * m + k for k in range(sides))]
        self.put(name, vs, fs, part, bone, gu, gv, gid, None, smooth)

    def band(self, name, path, nrm, widths, thick, part, gid=-1, bone='Chest', across=None, back=False, gu0=0.0):
        """A strap or a cloth lying along `path` with the normals `nrm`: a raised middle, rounded edges, a back when it
        hangs free. gv runs 0..1 across, gu along."""
        n = len(path)
        path = [V(p, dtype=np.float64) for p in path]
        prof = ((-0.5, -0.3), (-0.47, 0.75), (0.0, 1.0), (0.47, 0.75), (0.5, -0.3))
        vs, gu, gv = [], [], []
        ln = gu0
        for i in range(n):
            d = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
            u = unit(V(nrm[i]) - d * (V(nrm[i]) @ d))
            w = V(across[i]) if across is not None else np.cross(d, u)
            if i:
                ln += np.linalg.norm(path[i] - path[i - 1])
            for (x, h), g in zip(prof, (0.0, 0.08, 0.5, 0.92, 1.0)):
                vs.append(path[i] + w * widths[i] * x + u * thick * h)
                gu.append(ln)
                gv.append(g)
        m = len(prof)
        fs = [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for i in range(n - 1) for k in range(m - 1)]
        fs += [tuple(range(m))[::-1], tuple((n - 1) * m + k for k in range(m))]
        if back:
            fs += [((i + 1) * m, (i + 1) * m + m - 1, i * m + m - 1, i * m) for i in range(n - 1)]
        self.put(name, vs, fs, part, bone, gu, gv, gid, None, rnd=[-1.0, 0.0, 0.0, 0.0, -1.0] * n)
        return vs[-m:]

    def fringe(self, row, d, n, length, count, part=CLOTH, w=0.018, seed=1):
        """Threads at the end of a cloth: thin tapered strands along d."""
        rng = np.random.default_rng(seed)
        a, b = V(row[0]), V(row[-1])
        n, d = unit(n), unit(d)
        sd = unit(b - a)
        for i in range(count):
            p = a + (b - a) * (i + 0.5) / count + n * 0.006
            e = unit(d + sd * rng.uniform(-0.25, 0.25) + n * rng.uniform(-0.05, 0.2)) * length * rng.uniform(0.75, 1.15)
            vs = [p - sd * w - e * 0.15, p + n * w * 0.9 - e * 0.15, p + sd * w - e * 0.15, p - n * w * 0.5 - e * 0.15, p + e]
            self.put('thread', vs, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], part, gu=[0.0] * 4 + [0.1], gv=[0.3] * 5,
                     rnd=[3.0] * 5, out=lambda c, p=p, e=e: c - (p + e * 0.2))

    def claw(self, p, bone, s):
        q = lambda x, y, z: p + V((x, y, z))  # noqa: E731
        self.put('claw', [q(-0.01, 0, 0.009), q(0.01, 0, 0.009), q(0, 0, -0.012), q(0, 0.034, -0.014)],
                 [(0, 1, 3), (1, 2, 3), (2, 0, 3)], CLAW, bone + ('L' if s < 0 else 'R'), gid=-2, out=lambda c: c - q(0, 0.01, 0))

    def rigid(self):
        """A number of its own for a rigid thing that rides on the skin at its root."""
        self.gid += 1
        return self.gid

    def bell(self, p, r, gid):
        """A brass sleigh bell hanging under p: ring, a round body with a rib, a dark slot."""
        c = p - V((0, 0, r * 1.25))
        prof = ((0.0, 1.0), (0.55, 0.84), (0.93, 0.36), (1.09, 0.1), (1.09, -0.08), (0.93, -0.34), (0.55, -0.84), (0.0, -1.0))
        sides = 10
        vs, gv = [], []
        for x, z in prof[1:-1]:
            for i in range(sides):
                a = 2 * math.pi * i / sides
                vs.append(c + V((math.cos(a) * x, math.sin(a) * x, z)) * r)
                gv.append(0.6 if abs(z) < 0.12 else 0.0)
        vs += [c + V((0, 0, r)), c - V((0, 0, r))]
        gv += [0.0, 0.0]
        m = len(prof) - 2
        fs = [(q * sides + i, q * sides + (i + 1) % sides, (q + 1) * sides + (i + 1) % sides, (q + 1) * sides + i)
              for q in range(m - 1) for i in range(sides)]
        fs += [(i, (i + 1) % sides, m * sides) for i in range(sides)]
        fs += [((m - 1) * sides + i, (m - 1) * sides + (i + 1) % sides, m * sides + 1) for i in range(sides)]
        self.put('bell', vs, fs, METAL, 'Chest', gv=gv, gid=gid, out=lambda q: q - c, rnd=[4.0] * len(vs))
        self.bell_at = (c, r)
        self.hoop(c + V((0, 0, r * 1.18)), (1, 0, 0), r * 0.34, r * 0.12, gid)

    def hoop(self, c, axis, R, r, gid, seg=9, sides=4, part=METAL):
        ax = unit(axis)
        u = unit(np.cross(ax, (0.2, 0.3, 1)))
        w = np.cross(ax, u)
        pts = [c + (u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg)) * R for i in range(seg)]
        self.tube('hoop', pts, [r] * seg, part, sides=sides, closed=True, ups=[ax] * seg, gid=gid)

    # -------------------------------------------------------------------------------------- weights, shading

    LIMBS = ('Scap', 'Arm', 'Fore', 'Wrist', 'Paw', 'Thigh', 'Shin', 'Hock', 'Foot')

    FOLD = 0.14  # how much of the smoothed blend at a leg's joint is kept (0 = a hinge between two stiff bones)

    def joints(self, w):
        """Short legs fold far: over the wide blend of the smoothed weights a forearm wrung to a thread. The blend
        between two bones of a leg kept to one band of faces, so a joint folds as a corner of its full thickness."""
        names = [b.name for b in self.skeleton()]
        w = w.copy()
        for t in 'LR':
            for limb, mid in ((('Arm', 'Fore', 'Wrist'), 0.32), (('Thigh', 'Shin', 'Hock'), 0.5)):  # (the elbow's skin rides the forearm)
                a = [names.index(b + t) for b in limb]
                tot = w[:, a].sum(axis=1)
                past = np.stack([w[:, a[1:]].sum(axis=1), w[:, a[2]]]) / np.maximum(tot, 1e-9)
                e = tx.smooth(mid - self.FOLD, mid + self.FOLD, past[0])
                k = tx.smooth(0.5 - self.FOLD, 0.5 + self.FOLD, past[1])
                k = np.minimum(e, k)
                w[:, a] = np.stack([1 - e, e - k, k], axis=1) * tot[:, None]
        return w

    def skin(self, pet, bone, part, w):
        """As the wolf's; the belt and the scarf follow the trunk more than the legs that swing beside them."""
        w = np.where((part == cr.PART_BODY)[:, None], self.joints(w), w)
        out = super().skin(pet, bone, part, w)
        names = [b.name for b in self.skeleton()]
        limb = np.array([nm.startswith(self.LIMBS) for nm in names])
        co, gid = self.rest[0], self.rest[4]
        trunk = np.nonzero((part == cr.PART_BODY) & (w[:, limb].sum(axis=1) < 0.15))[0]
        tree = KDTree(len(trunk))
        for i in trunk:
            tree.insert(Vector(co[i]), int(i))
        tree.balance()
        for i in np.nonzero((gid == -1) & np.isin(part, (LEATHER, CLOTH)))[0]:
            hits = tree.find_n(Vector(co[i]), 6)
            k = V([1 / (h[2] + 0.02) ** 2 for h in hits])
            m = sum(x * w[h[1]] for x, h in zip(k, hits))
            m[limb] = 0
            m = 0.6 * m / m.sum() + 0.4 * out[i]
            m[np.argsort(-m)[4:]] = 0
            out[i] = m / m.sum()
        return out

    COVERS = (LEATHER, CLOTH)
    SINK = 0.02

    def sink_under(self, me, co, part):
        """The skin under the scarf and the belt drawn in a little (as the wolf's, for the cloth too)."""
        plates = [tuple(p.vertices) for p in me.polygons if part[p.vertices[0]] in self.COVERS]
        tree = BVHTree.FromPolygons([tuple(c) for c in co], plates)
        nrm = np.empty(len(co) * 3, dtype=np.float32)
        me.vertex_normals.foreach_get('vector', nrm)
        nrm = nrm.reshape(-1, 3)
        body = part == cr.PART_BODY
        hid = np.zeros(len(co))
        for i in np.nonzero(body)[0]:
            hid[i] = tree.ray_cast(Vector(co[i] - nrm[i] * 0.004), Vector(nrm[i]), 0.1)[0] is not None
        a = cr.adjacency(me, body)
        hid = np.where(hid > 0.99, hid, 0.5 * (a @ hid))
        co[body] -= nrm[body] * (self.SINK * hid[body])[:, None]
        me.vertices.foreach_set('co', co.astype(np.float32).ravel())
        me.update()

    def trim(self, ctx):
        return np.zeros(ctx.n)

    def metal_rough(self, ctx):
        out = super().metal_rough(ctx)
        out[ctx.part == METAL, 1:] = (0.36, 0.45)
        out[ctx.part == WOOD, 1:] = (0.8, 0)
        out[ctx.part == LEAF, 1:] = (0.7, 0)
        return out

    def ear_regions(self, ctx, s, n2):
        we, ts, front, core = super().ear_regions(ctx, s, n2)
        if s == self.FLOP:  # past the fold the outside faces forward
            _, fold, end = self.flop(s)
            t, d = seg_dist(ctx.P, fold, end)
            past = tx.smooth(0.0, 0.12, t) * tx.smooth(0.1, 0.05, d)
            front = front * (1 - past) - 0.6 * past
            ts = np.where(past > 0.5, 0.62 + 0.38 * t, np.minimum(ts, 0.62))
        return we, ts, front, core

    # --------------------------------------------------------------------------------------------------- paint

    CHEEK = 0.0
    CROWN = None  # the top of the head, when it is not the back's colour
    TAIL_BACK = 0.8
    BACK_TIP = 0.0  # how much further the tips on the back and the tail are bleached

    def paint(self, ctx):
        P, N, H = ctx.P, ctx.N, self.H
        h = tx.hexc
        n1 = tx.fbm(P, 4.0, 3)
        n2 = tx.fbm(P, 17.0, 2, seed=5)
        hm = self.head_mask(ctx)
        cl = self.clump * (1 - 0.6 * hm)
        locks = ctx.part == LOCK
        furry = locks | (ctx.part == cr.PART_BODY)
        jag = 0.035 * cl + 0.02 * n2
        y = P[:, 1]
        sp = V(self.SPINE)
        q = self.BODY['head']
        rise = P[:, 2] - np.interp(y, np.r_[-0.9, sp[:, 1]], np.r_[sp[0, 2] - 0.06, sp[:, 2]])  # over the spine
        col = np.tile(h(self.BASE), (ctx.n, 1))
        col = tx.mix(col, h(self.BACK), tx.smooth(-0.02, 0.09, rise + jag - self.CAPE) * 0.95)
        col = tx.mix(col, h(self.RIDGE), tx.smooth(0.1, 0.17, rise + jag - self.CAPE - 0.02) * self.RIDGE_K)
        col = tx.mix(col, h(self.PALE), tx.smooth(-0.04, -0.13, rise + jag) * 0.9)
        bib = tx.smooth(sp[3, 1] + 0.05, sp[3, 1] + 0.13, y + jag) * tx.smooth(0.06, -0.03, rise + jag) * (1 - hm)
        col = tx.mix(col, h(self.PALE), bib * 0.9)
        # legs: pale, the paws palest (or darkest)
        fore = ctx.w('ForeL', 'ForeR', 'WristL', 'WristR', 'ShinL', 'ShinR', 'HockL', 'HockR')
        col = tx.mix(col, h(self.BACK), fore * tx.smooth(0.3, 0.9, np.abs(N[:, 0]) + 0.3 * cl) * 0.3)
        toes = ctx.w('PawL', 'PawR', 'FootL', 'FootR')
        col = tx.mix(col, h(self.SOCK), np.clip(toes + fore * tx.smooth(0.24, 0.12, P[:, 2] + 0.03 * cl), 0, 1) * 0.8)
        # the lines between the toes
        for s in (-1, 1):
            for at, k in ((self.leg(s)['fball'], 1.0), (self.leg(s)['hball'], 0.94)):
                w, l, hh = (x * k for x in self.PAWS)
                r = P - at
                for dx in (-0.35, 0.0, 0.35):
                    ln = tx.smooth(0.008, 0.002, np.abs(r[:, 0] - dx * w)) * tx.smooth(l * 0.55, l * 0.85, r[:, 1]) \
                        * (np.abs(r[:, 1]) < 0.3) * (np.abs(r[:, 0]) < w) * tx.smooth(-0.2, 0.2, N[:, 2] + N[:, 1])
                    col = tx.mix(col, h(self.TOE), ln * toes * 0.6)
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        col = tx.mix(col, h(self.BACK), tail * tx.smooth(-0.1, 0.4, N[:, 2] - N[:, 1] * 0.4 + 0.4 * cl) * self.TAIL_BACK)
        col = tx.mix(col, h(self.DARK), tail * tx.smooth(0.72, 0.92, ts + 0.08 * cl) * self.TAIL_K)
        # the face: the wolf's cap, mask and brow spots on a round head
        rel = P - H
        hd = hm * (~locks)
        ax = np.abs(rel[:, 0])
        fuzz = 0.03 * cl + 0.015 * ctx.furh
        if self.CROWN:
            col = tx.mix(col, h(self.BASE), hd)
        cap = tx.smooth(-0.015, 0.035, rel[:, 2] / q - 0.04 - self.CHEEK - 0.45 * np.clip(ax / q - 0.07, 0, 1) + fuzz)
        col = tx.mix(col, h(self.CROWN or self.BACK), cap * hd)
        stripe = tx.smooth(0.05, 0.02, ax + 0.01 * cl) * tx.smooth(0.03, 0.09, rel[:, 2] / q) * tx.smooth(0.0, 0.5, N[:, 2])
        col = tx.mix(col, h(self.RIDGE), stripe * hd * 0.6)
        bridge = tx.smooth(0.034, 0.016, ax + 0.008 * cl) * tx.smooth(0.12, 0.19, rel[:, 1]) * tx.smooth(0.1, 0.5, N[:, 2])
        col = tx.mix(col, h(self.RIDGE), bridge * hd * 0.55)
        muz = tx.smooth(0.0, -0.045, rel[:, 2] - self.CHEEK + 0.8 * fuzz) * tx.smooth(-0.13, -0.03, rel[:, 1] + 0.5 * fuzz)
        col = tx.mix(col, h(self.PALE), muz * hd)
        for s in (-1, 1):
            c = self.eye_centre(s)
            r = P - c
            spot = np.linalg.norm((r - V((-s * 0.024, 0.0, 0.066))) * V((1, 0.7, 1.4)), axis=1)
            col = tx.mix(col, h(self.PALE), tx.smooth(0.034, 0.018, spot + 0.012 * cl) * hd * 0.95)
            st, sd = seg_dist(P, c + V((-s * 0.03, 0.04, -0.018)), c + V((s * 0.062, -0.07, 0.012)))
            col = tx.mix(col, h(self.DARK), tx.smooth(0.05 - 0.018 * st, 0.022 - 0.01 * st, sd + 0.008 * cl) * hd * self.MASK)
        col = self.face_lines(ctx, col, hd, line=self.LINE, nose='#17161D', rims=0.95, mouth_w=0.011)
        ny = self.NOSE[1]
        zl = np.interp(rel[:, 1], [0.11, 0.15, ny - 0.1, ny - 0.05, ny], [-0.113, -0.1155, -0.117, -0.115, -0.106])
        span = tx.smooth(0.125, 0.15, rel[:, 1]) * tx.smooth(0.8, 0.5, N[:, 2]) * hd
        col = tx.mix(col, h(self.LINE), tx.smooth(0.0115, 0.0015, np.abs(rel[:, 2] - zl)) * span)
        col = tx.mix(col, col * 0.8, tx.smooth(0.0, -0.02, rel[:, 2] - zl) * span)
        for s in (-1, 1):
            we, te, front, core = self.ear_regions(ctx, s, n2)
            we = we * (~locks)
            col = tx.mix(col, h(self.RIDGE), we * tx.smooth(0.2, -0.2, front) * 0.9)
            col = tx.mix(col, h(self.DARK), we * tx.smooth(0.6, 0.92, te + 0.06 * cl) * self.EAR_K)
            col = tx.mix(col, h(self.INNER), tx.smooth(0.25, 0.6, front) * core * we * tx.smooth(0.9, 0.7, te) * 0.85)
        fr = tx.bone_frames(ctx.bones)[ctx.names.index('Head')]
        hs = tx.strands(P, fr, 44.0, 12.0) + 0.5 * tx.strands(P, fr, 90.0, 20.0, seed=4)
        col = col * (1 + 0.11 * np.clip(hs * 1.6, -1, 0.7) * hd * tx.smooth(ny - 0.02, ny - 0.08, rel[:, 1]))[:, None]
        # down: small soft clumps, hue wandering a little, never scales
        even = 1 - (0.65 * hd if self.CROWN else 0)  # a white face: large blots on it read as dirt
        col[furry] = (col * (1 + even * (0.15 * np.clip(cl * 1.8, -1, 0.7) + 0.07 * n1) + (0.17 - 0.03 * hd) * ctx.furh)[:, None])[furry]
        lk, rnd, gu = ctx.f['lk'], ctx.f['rnd'], ctx.f['gu']
        own = np.modf(rnd * 7.31)[0]
        root = tx.mix(col * 0.95, col * 1.03, tx.smooth(0.0, 0.5, lk))
        pale = tx.smooth(0.35 + 0.3 * own, 1.05, lk + 0.22 * self.strand)
        top = np.clip(tx.smooth(-0.02, 0.06, rise) * (1 - hm) + tail, 0, 1) * self.BACK_TIP
        lockc = tx.mix(root, h(self.TIP), np.clip(pale, 0, 1) * self.TIP_K * (0.6 + 0.5 * rnd))
        lockc = tx.mix(lockc, h(self.TIP), top * tx.smooth(0.35, 0.85, lk + 0.12 * self.strand))
        lockc = lockc * (1 + tx.smooth(0.1, 0.6, lk) * (0.1 * (rnd - 0.5) + 0.2 * np.clip(self.strand * 1.5, -1, 0.6)))[:, None]
        col = np.where(locks[:, None], lockc, col)
        vao = ctx.f['vao']
        shade = h(self.SHADE)
        ao = np.where(ctx.part == cr.PART_BODY, 0.55 + 0.45 * ctx.ao, 1.0) * (0.5 + 0.5 * tx.smooth(0.0, 0.8, vao))
        ao = np.where((ctx.part == cr.PART_EYE) | (ctx.part == cr.PART_LID), 1.0, ao)
        ao = np.where(locks, ao + (1 - ao) * 0.55, ao)  # down lets the light through
        cav = np.where(ctx.part == cr.PART_BODY, 0.82 + 0.18 * ctx.cav, 1.0)
        col = col * (shade + (1 - shade) * ao[:, None]) * cav[:, None]
        col = col * (0.94 + 0.1 * np.clip(N[:, 2], -0.4, 1))[:, None]
        lidm = ctx.part == cr.PART_LID
        col[lidm] = tx.mix(np.tile(h(self.BACK) * 0.8, (lidm.sum(), 1)), h(self.LINE),
                           tx.smooth(0.55, 0.95, ctx.f['rim'][lidm]))
        self.paint_gear(ctx, col, ao)
        col[ctx.part == CLAW] = h(self.LINE) * 1.4
        col = self.eyes(ctx, col)
        return np.clip(col, 0, 1)

    def eyes(self, ctx, col):
        col = super().eyes(ctx, col)
        em = ctx.part == cr.PART_EYE
        z = ctx.P[em][:, 2] - (self.H[2] + self.EYE_AT[2])
        col[em] = col[em] * (1 - 0.45 * tx.smooth(0.01, 0.034, z))[:, None]
        return col

    MASK = 0.55
    RIDGE_K = 0.8
    TAIL_K = 0.8
    EAR_K = 0.9
    TOE = '#5A6484'
    BRASS_COL = ('#7A5320', '#E9BE62', '#FFF0BC', '#3A2712')

    def brass(self, ctx, n3, n4):
        h = tx.hexc
        P, N, gv = ctx.P, ctx.N, ctx.f['gv']
        sky = np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
        band = tx.smooth(0.3, 0.75, sky) - 0.3 * tx.smooth(0.82, 0.96, sky)
        c = tx.mix(np.tile(h(self.BRASS_COL[0]), (ctx.n, 1)), h(self.BRASS_COL[1]), np.clip(band + 0.25 * n3 + 0.15, 0, 1))
        c = tx.mix(c, h(self.BRASS_COL[2]), tx.smooth(0.35, 0.6, gv) * (gv > 0.55) * 0.4 + tx.smooth(0.72, 0.8, sky) * 0.35)
        c = tx.mix(c, h(self.BRASS_COL[3]), tx.smooth(0.3, 0.65, n4 + 0.5 * n3) * 0.45)
        scr = tx.vnoise(np.stack([P[:, 0] * 160 + P[:, 2] * 60, P[:, 1] * 20, P[:, 2] * 14], axis=1))
        return tx.mix(c, h(self.BRASS_COL[2]), tx.smooth(0.55, 0.8, scr) * 0.4)

    def paint_gear(self, ctx, col, ao):
        n3 = tx.fbm(ctx.P, 45.0, 3, seed=9)
        n4 = tx.fbm(ctx.P, 9.0, 2, seed=2)
        shade = (0.35 + 0.65 * ao)[:, None]
        m = ctx.part == METAL
        col[m] = (self.brass(ctx, n3, n4) * shade)[m]
        self.own_gear(ctx, col, shade, n3, n4)

    def own_gear(self, ctx, col, shade, n3, n4):
        pass


class SnowPup(Pup):
    ID = 'pet_pup_snow'
    SKIP = (48, 50, 59, 70, 77, 103, 108, 109, 114, 121, 129)
    BASE = '#F2F6FA'
    BACK = '#BCD0E8'
    RIDGE = '#86A6CC'
    PALE = '#F2F6FA'
    CROWN = '#DEE8F3'
    MASK = 0.42
    CHEEK = 0.045  # the white of the face reaches this much higher
    DARK = '#5F7BA6'
    TIP = '#FFFFFF'
    SOCK = '#FBFDFF'
    LINE = '#1B2238'
    INNER = '#C9A9B2'
    SHADE = '#AEBBD6'
    CAPE = 0.035
    TAIL_BACK = 0.25
    TIP_K = 0.5
    IRIS = ('#7FC6E2', '#2C7CB8', '#0E2A55')
    SCLERA = '#1B2238'
    NECK_FLUFF = False
    TRIS = 3800

    WOOL = ('#8E3026', '#541815', '#B8AB98')  # wool, its shade, the undyed stripes
    PATCH = ('#4A5F6B', '#C9BDA6')  # the darned patch: another yarn, its big stitches
    # the scarf's long end: (y, degrees from the top): along the back, its last third down the left flank
    TRAIL = ((0.21, 4), (0.15, 0), (0.09, -6), (0.03, -17), (-0.025, -34), (-0.065, -54), (-0.09, -74), (-0.102, -92), (-0.108, -108))

    def under(self, y, a):
        if y > 0.09 - 0.03 * math.cos(math.radians(a)):  # the wraps
            return True
        r = 0.17 * math.pi / 180
        return min(math.hypot(y - v, (a - b) * r) for v, b in self.TRAIL) < 0.108

    def scarf(self, base, tilt, count, rad, off, sag, seed, flat_=0.8):
        """One loose wrap round the neck: a thick roll whose front hangs."""
        sp = [V(p) for p in self.SPINE]
        nx = unit(sp[6] - sp[4])
        ax = unit(nx + V((0, 0, tilt)))
        top = unit(UP - ax * (UP @ ax))
        rng = np.random.default_rng(seed)
        path, ups, rads = [], [], []
        for i in range(count):
            a = 2 * math.pi * i / count
            d = top * math.cos(a) + V((1.0, 0, 0)) * math.sin(a)
            front = max(-math.cos(a), 0)
            r = rad * rng.uniform(0.9, 1.12) * (1 + 0.12 * front)
            p = self.surface(base, d) + d * (r * flat_ * 0.72 + off + sag * front ** 2) - ax * sag * 0.9 * front ** 2
            path.append(p)
            ups.append(d)
            rads.append(r)
        self.tube('wrap', path, rads, CLOTH, sides=9, closed=True, ups=ups, flat_=flat_, lump=0.05, seed=seed)
        return path, ups

    def cloth(self, name, pts, widths, thick, off):
        """A cloth lying on the coat: every point across it follows the skin under it, so it bends over the back and
        hangs down the flank. `pts` = (inside point, direction) along its middle. -> (last row, path, normals)"""
        path = [self.surface(c, d) for c, d in pts]
        n = len(path)
        offs = np.broadcast_to(off, n)
        prof = ((-0.5, -0.25), (-0.46, 0.7), (-0.2, 0.95), (0.2, 1.0), (0.46, 0.7), (0.5, -0.25))
        vs, gu, gv, nrm, ln = [], [], [], [], 0.0
        for i in range(n):
            d = unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
            m = self.normal(path[i])
            nrm.append(m)
            w = unit(np.cross(d, m))
            if i:
                ln += np.linalg.norm(path[i] - path[i - 1])
            for x, h in prof:
                q = path[i] + w * widths[i] * x
                for _ in range(4):
                    e = self.normal(q)
                    q = q - e * self.sample(q[None])[0]
                vs.append(q + e * (offs[i] + thick * h))
                gu.append(ln)
                gv.append(x + 0.5)
        m = len(prof)
        fs = [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for i in range(n - 1) for k in range(m - 1)]
        fs += [tuple(range(m))[::-1], tuple((n - 1) * m + k for k in range(m))]
        self.put(name, vs, fs, CLOTH, gu=gu, gv=gv)
        return vs[-m:], path, nrm

    def drape(self, pts, width, thick, off, free=0, seed=1, fringe=0.075, count=6):
        """A scarf end laid over the skin from the inside points `pts` = (centre, direction); the last `free` points
        hang as given."""
        path, nrm = [], []
        for i, (c, d) in enumerate(pts):
            if i >= len(pts) - free:
                path.append(V(c))
                nrm.append(unit(d))
            else:
                p = self.surface(c, d)
                n = self.normal(p)
                path.append(p + n * off)
                nrm.append(n)
        w = [width * k for k in np.linspace(0.8, 1.05, len(path))]
        row = self.band('end', path, nrm, w, thick, CLOTH, back=True)
        self.fringe(row, path[-1] - path[-2], nrm[-1], fringe, count, seed=seed)
        return path

    def gear(self):
        sp = [V(p) for p in self.SPINE]
        mid = sp[4] + (sp[5] - sp[4]) * 0.5
        if self.VARIANT == 'a':  # two wraps up to the ears; one end down the back and over the flank, one down the chest
            low, ups0 = self.scarf(sp[4], -0.15, 21, 0.09, 0.0, 0.03, 3)
            path, ups = self.scarf(sp[5], 0.25, 20, 0.08, 0.004, 0.02, 5)
            z = sp[2][2]
            pts = [((0, y, z - 0.01 if y < 0.12 else z + 0.02), (math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
                   for y, a in self.TRAIL]
            row, trail, nrm = self.cloth('end', pts, np.linspace(0.17, 0.205, len(pts)), 0.032, 0.012)
            self.fringe(row, trail[-1] - trail[-2], nrm[-1], 0.07, 8, seed=2)
            self.drape([((0.06, 0.18, z + 0.05), (0.25, 1, 0.1)), ((0.07, 0.17, z - 0.03), (0.2, 1, 0)),
                        ((0.08, 0.17, z - 0.1), (0.2, 1, -0.05))], 0.13, 0.028, 0.06, seed=4, count=5)
            front = path[10]
            self.patch_at = low[14], ups0[14], low[15] - low[13]
        else:  # one big loop knotted at the nape, both ends trailing over the back
            path, ups = self.scarf(mid, 0.05, 18, 0.1, 0.0, 0.07, 3)
            z = sp[2][2]
            k = path[0] + V((0.0, -0.05, 0.02))
            self.tube('knot', [k + V((-0.085, 0, -0.01)), k + V((-0.04, 0, 0.015)), k + V((0.04, 0, 0.015)), k + V((0.085, 0, -0.01))],
                      [0.05, 0.085, 0.085, 0.05], CLOTH, sides=7, ups=[UP] * 4, flat_=0.8, caps=True)
            for s, ln in ((-1, 1.0), (1, 0.72)):
                self.drape([((s * 0.03, y_, z), (s * x, 0, 1)) for y_, x in ((0.24, 0.1), (0.14, 0.22), (0.03, 0.34), (-0.09 * ln, 0.44),
                                                                      (-0.22 * ln, 0.5))], 0.14, 0.03, 0.02, seed=6 + s)
            front = path[9]
        g = self.rigid()
        self.bell(front + V((0, 0.03, -0.075)), 0.064, g)
        self.hoop(front + V((0, 0.03, -0.055)), (0, 1, 0), 0.03, 0.01, g)

    def own_gear(self, ctx, col, shade, n3, n4):
        """Hand-knitted wool: ribs of stitches, cream stripes, a darned patch of another thread."""
        h = tx.hexc
        gu, gv, rnd = ctx.f['gu'], ctx.f['gv'], ctx.f['rnd']
        m = ctx.part == CLOTH
        row = gu * 52
        rib = gv * 13
        v = np.abs(np.modf(np.abs(rib))[0] - 0.5) * 2  # 0 in the middle of a stitch column
        stitch = np.abs(np.modf(np.abs(row + 0.5 * v))[0] - 0.5) * 2
        k = tx.smooth(0.05, 0.55, stitch) * tx.smooth(1.0, 0.72, v)
        wool = np.tile(h(self.WOOL[0]), (ctx.n, 1))
        # stripes of whatever yarn was left: no two of a width or a distance, some of them broken
        rng = np.random.default_rng(11)
        at = 0.1
        cream, thin = np.zeros(ctx.n), np.zeros(ctx.n)
        off = 0.012 * np.sin(gv * 6.3 + 1.0)
        while at < 3.2:
            half = rng.choice((0.018, 0.032, 0.05, 0.026))
            cream = np.maximum(cream, tx.smooth(half + 0.006, half - 0.006, np.abs(gu + off - at)))
            if rng.random() < 0.5:
                thin = np.maximum(thin, tx.smooth(0.014, 0.007, np.abs(gu + off - at - half - 0.034)))
            at += rng.uniform(0.17, 0.46)
        cloth = rnd < 2.5
        wool = tx.mix(wool, h(self.WOOL[2]), cream * cloth * 0.92)
        wool = tx.mix(wool, h(self.WOOL[1]), thin * cloth * 0.8)
        wool = tx.mix(wool, h(self.WOOL[2]), (rnd > 2.5) * 0.9)
        c, up, u = (unit(x) if k else x for k, x in enumerate(self.patch_at))
        v_ = np.cross(up, u)
        q = ctx.P - c
        a, b = (q @ u + 0.12 * (q @ v_)) / 0.062, (q @ v_) / 0.05
        edge = np.maximum(np.abs(a), np.abs(b))
        on = (q @ up > 0) * (np.linalg.norm(q, axis=1) < 0.16)
        wool = tx.mix(wool, h(self.PATCH[0]), tx.smooth(1.06, 0.98, edge) * on)
        sew = tx.smooth(0.2, 0.12, np.abs(edge - 0.98)) * (np.sin(np.where(np.abs(a) > np.abs(b), b, a) * 11) > 0.1) * on
        wool = tx.mix(wool, h(self.PATCH[1]), sew)
        wool = tx.mix(wool * 0.55, wool * 1.06, np.maximum(k, rnd > 2.5))
        wool = tx.mix(wool, wool * 1.18, tx.smooth(0.2, 0.7, n3) * 0.35)
        wool = wool * (1 + 0.16 * n4)[:, None]
        col[m] = (wool * shade)[m]
        # the bell's slot
        c, r = self.bell_at
        q = ctx.P - c
        slot = (tx.smooth(0.14, 0.07, np.abs(q[:, 0]) / r) * tx.smooth(-0.12, -0.2, q[:, 2] / r)
                + tx.smooth(0.24, 0.16, np.linalg.norm(q[:, [0, 2]] / r - (0, -0.3), axis=1)))
        b = (ctx.part == METAL) & (np.linalg.norm(q, axis=1) < r * 1.2)
        col[b] = tx.mix(col, h('#1E130A'), np.clip(slot, 0, 1) * (q[:, 1] > 0) * 0.95)[b]


class WolfPup(Pup):
    ID = 'pet_pup_wolf'
    SKIP = (16, 24, 26, 32, 42, 43, 65, 67, 69, 80, 81, 82, 92, 96, 102, 112, 149, 150, 154, 162, 172)
    BASE = '#918F9E'
    BACK = '#6B6979'
    RIDGE = '#454352'
    PALE = '#DAD7E2'
    DARK = '#292733'
    TIP = '#D6D3E0'
    SOCK = '#C2BFCE'
    LINE = '#121019'
    INNER = '#9A7A86'
    SHADE = '#565570'
    TOE = '#3A364C'
    MASK = 0.8
    CAPE = 0.0
    TIP_K = 0.34
    BACK_TIP = 0.85
    IRIS = ('#FFD46A', '#E0861E', '#3A1C08')
    SCLERA = '#100E18'
    TRIS = 3700

    def under(self, y, a):
        return -0.125 - 0.055 * self.slant(a) < y < 0.15 - 0.055 * self.slant(a)

    HIDE = ('#8A5230', '#CF9A62', '#E8D6A8', '#2C180E')  # leather, worn, thread, holes
    BARK = ('#A98458', '#6E4E30', '#F3DDAE')

    @staticmethod
    def slant(a):
        """Across the back askew, down the sides straight between the elbow and the thigh."""
        return math.sin(math.radians(2 * a)) if abs(a) < 90 else 0.0

    def hoopline(self, y0, diag, zc, off, sag, angles, lift=None):
        """The belt's line round the trunk: (points, normals) by angle (0 on top, + right), diagonal by `diag`, loose
        below by `sag`."""
        pts, nrm = [], []
        for a in angles:
            r = math.radians(a)
            d = V((math.sin(r), 0, math.cos(r)))
            p = self.surface((0, y0 + diag * self.slant(a), zc), d)
            n = self.normal(p)
            n = unit(n * V((1, 0.35, 1)))
            low = max(-math.cos(r), 0)
            tight = 1 - 0.5 * tx.smooth(-0.2, 0.5, low)  # snug under the belly, where the legs pass
            pts.append(p + n * (off * tight + (lift(a) if lift else 0)) + V((0, 0, -sag * low ** 1.5)))
            nrm.append(n)
        return pts, nrm

    def buckle(self, p, n, along, w, l, r, gid):
        """A cast square buckle: frame, bar, prong."""
        n = unit(n)
        u = unit(V(along) - n * (V(along) @ n))
        v = np.cross(n, u)
        c = [p + u * x * l + v * y * w for x, y in ((-1, -0.82), (-0.82, -1), (0.82, -1), (1, -0.82), (1, 0.82), (0.82, 1),
                                                   (-0.82, 1), (-1, 0.82))]
        self.tube('buckle', c, [r] * 8, METAL, sides=5, closed=True, ups=[n] * 8, gid=gid)
        self.tube('prong', [p - u * l * 0.75 + n * r * 0.6, p + n * r * 1.5, p + u * l * 1.1 + n * r * 1.15], [r * 0.62, r * 0.6, r * 0.45],
                  METAL, sides=5, ups=[n] * 3, gid=gid, caps=True)

    def stick(self, c, d, n, length, r, gid, seed=2):
        """A stick it found: crooked bark, both ends chewed to pale wood, a twig with two dry leaves."""
        d, n = unit(d), unit(n)
        v = np.cross(n, d)
        rng = np.random.default_rng(seed)
        ts = (-0.5, -0.47, -0.3, -0.12, 0.08, 0.27, 0.45, 0.5)
        path = [c + d * length * t + (n * rng.uniform(-0.2, 0.6) + v * rng.uniform(-1, 1)) * r * (0.9 if abs(t) > 0.2 else 0.25)
                + n * (abs(t) ** 2) * length * 0.1 for t in ts]
        rads = [r * k for k in (0.62, 0.95, 1.12, 0.96, 1.05, 0.94, 1.0, 0.6)]
        self.ends = (path[0], path[-1])
        self.tube('stick', path, rads, WOOD, sides=6, ups=[n] * len(path), gid=gid, caps=True, smooth=True)
        a = path[5]
        t1 = a + d * 0.07 + n * 0.09 + v * 0.05
        self.tube('twig', [a, a + d * 0.03 + n * 0.05 + v * 0.02, t1], [r * 0.6, r * 0.5, r * 0.32], WOOD, sides=5, ups=[v] * 3, gid=gid, caps=True)
        for e, u, k in ((d * 0.5 + n * 0.9, v, 1.0), (d * 0.9 + n * 0.1 + v * 0.6, n, 0.85)):
            self.leaf(t1, e, u, 0.15 * k, gid)

    def leaf(self, p, d, n, l, gid):
        d = unit(d)
        n = unit(V(n) - d * (V(n) @ d))
        v = np.cross(n, d)
        w = l * 0.32
        top = [p, p + d * l * 0.35 + v * w + n * 0.012, p + d * l * 0.38 - n * 0.006, p + d * l * 0.35 - v * w + n * 0.012,
               p + d * l * 0.72 + v * w * 0.62 + n * 0.004, p + d * l * 0.72 - v * w * 0.62 + n * 0.004, p + d * l - n * 0.012]
        k = 0.004
        vs = [q + n * k for q in top] + [q - n * k for q in top]
        fs = [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 6), (2, 6, 5), (2, 5, 3)]
        gv = [0.5, 0.0, 0.5, 1.0, 0.0, 1.0, 0.5] * 2
        gu = [0, 0.35, 0.38, 0.35, 0.72, 0.72, 1.0] * 2
        self.put('leaf', vs, fs, LEAF, gu=gu, gv=gv, gid=gid, out=lambda c: n)
        self.put('leaf', vs, [tuple(i + 7 for i in f) for f in fs], LEAF, gu=gu, gv=gv, gid=gid, out=lambda c: -n)

    def gear(self):
        sp = [V(p) for p in self.SPINE]
        z = sp[2][2] - 0.01
        w = 0.132
        if self.VARIANT == 'a':  # slung across from the shoulder to the hip, buckle on the back, the stick crosswise
            y0, diag = -0.036, -0.055
            lift = lambda a: 0.068 * math.exp(-((a + 6) / 28.0) ** 2)  # noqa: E731  over the stick
            angles = np.linspace(-180, 180, 27)
            pts, nrm = self.hoopline(y0, diag, z, 0.034, 0.0, angles, lift)
            self.band('belt', pts, nrm, [w * (1 - 0.55 * tx.smooth(-0.35, 0.5, -math.cos(math.radians(a)))) for a in angles], 0.02, LEATHER)
            top = self.surface((0, y0 + 0.01, z), (-0.1, 0, 1))
            g = self.rigid()
            self.stick(top + V((-0.03, 0.0, 0.036)), (1.0, 0.5, 0.13), UP, 1.1, 0.044, g)
            i = 16
            p, n = pts[i], nrm[i]
            self.buckle(p + n * 0.026, n, pts[i + 1] - pts[i - 1], w * 0.7, 0.098, 0.021, self.rigid())
            # the end, far too long: through the buckle, off the belt and down past the belly
            q = [pts[i] + nrm[i] * 0.024, pts[i + 1] + nrm[i + 1] * 0.03, pts[i + 2] + nrm[i + 2] * 0.034 + V((0, -0.015, 0)),
                 pts[i + 3] + nrm[i + 3] * 0.04 + V((0, -0.045, 0)), pts[i + 4] + nrm[i + 4] * 0.05 + V((0, -0.085, -0.01)),
                 pts[i + 4] + nrm[i + 4] * 0.055 + V((0.01, -0.12, -0.075))]
            m = [nrm[i], nrm[i + 1], nrm[i + 2], nrm[i + 3], nrm[i + 4], nrm[i + 4]]
            self.band('tongue', q, m, [w * 0.86] * 5 + [w * 0.5], 0.016, LEATHER, back=True, gu0=2.0)
        else:  # a girth with the buckle on top and the stick along the back, up like a sword
            y0 = 0.0
            lift = lambda a: 0.05 * math.exp(-((a + 38) / 18.0) ** 2)  # noqa: E731
            angles = np.linspace(-180, 180, 27)
            pts, nrm = self.hoopline(y0, 0.0, z, 0.026, 0.09, angles, lift)
            self.band('belt', pts, nrm, [w * 1.2] * len(pts), 0.022, LEATHER)
            top = self.surface((0, y0, z), (-0.8, 0, 1))
            self.stick(top + V((-0.02, -0.1, 0.09)), (-0.25, -1.0, 0.55), UP, 0.9, 0.032, self.rigid())
            i = 14
            self.buckle(pts[i] + nrm[i] * 0.034, nrm[i], pts[i + 1] - pts[i - 1], w * 0.85, 0.1, 0.02, self.rigid())
            q = [pts[i + k] + nrm[i + k] * (0.024 + 0.006 * k) + V((0, -0.012 * k * k, 0)) for k in range(5)]
            self.band('tongue', q, nrm[i:i + 5], [w] * 4 + [w * 0.6], 0.016, LEATHER, back=True, gu0=2.0)

    def own_gear(self, ctx, col, shade, n3, n4):
        h = tx.hexc
        gu, gv, P = ctx.f['gu'], ctx.f['gv'], ctx.P
        edge = np.minimum(gv, 1 - gv) * 2
        m = ctx.part == LEATHER
        c = np.tile(h(self.HIDE[0]), (ctx.n, 1)) * (1 + 0.18 * n3 + 0.2 * n4)[:, None]
        c = tx.mix(c, h(self.HIDE[1]), tx.smooth(0.24, 0.06, edge + 0.1 * n3) * 0.75)
        c = tx.mix(c, h(self.HIDE[1]), tx.smooth(0.3, 0.7, n4 + 0.4 * n3) * 0.3)
        stitch = tx.smooth(0.075, 0.035, np.abs(edge - 0.36)) * (np.sin(gu * 190) > -0.25)
        c = tx.mix(c, c * 0.6, tx.smooth(0.12, 0.06, np.abs(edge - 0.36)) * (1 - stitch))
        c = tx.mix(c, h(self.HIDE[2]), stitch * 0.9)
        k = np.modf(np.abs(gu) / 0.062)[0] - 0.5  # the holes of a grown man's belt, on its long end
        hole = np.sqrt((k * 0.062) ** 2 + ((gv - 0.5) * 0.132) ** 2)
        far = gu > 1.99
        c = tx.mix(c, h(self.HIDE[1]), far * tx.smooth(0.016, 0.012, hole) * 0.8)
        c = tx.mix(c, h(self.HIDE[3]), far * tx.smooth(0.011, 0.008, hole))
        col[m] = (c * shade)[m]
        m = ctx.part == WOOD
        d = unit(self.ends[1] - self.ends[0])
        e = np.minimum(np.linalg.norm(P - self.ends[0], axis=1), np.linalg.norm(P - self.ends[1], axis=1))
        along = P @ d
        fib = tx.vnoise(np.stack([along * 9, gv * 11, np.full(ctx.n, 2.0)], axis=1))
        c = tx.mix(np.tile(h(self.BARK[0]), (ctx.n, 1)), h(self.BARK[1]), tx.smooth(0.0, 0.45, fib + 0.3 * n3) * 0.8)
        c = tx.mix(c, h(self.BARK[2]), tx.smooth(0.095, 0.07, e + 0.018 * n4 + 0.012 * n3))
        c = tx.mix(c, h(self.BARK[1]), tx.smooth(0.016, 0.006, np.abs(e - 0.086 + 0.018 * n4)) * 0.4)
        col[m] = (c * shade)[m]
        m = ctx.part == LEAF
        c = tx.mix(np.tile(h('#C8772A'), (ctx.n, 1)), h('#E8B04A'), tx.smooth(-0.2, 0.4, n4))
        c = tx.mix(c, h('#7A3E18'), tx.smooth(0.09, 0.03, np.abs(gv - 0.5)) * 0.7)
        col[m] = (c * (0.6 + 0.4 * shade))[m]


SPECS = [SnowPup(os.environ.get('PUP_VARIANT')), WolfPup(os.environ.get('PUP_VARIANT'))]
SPEC = SPECS[0]
