"""The foxes (postac.pet_lis, 2026-12-26): one body on the unchanged `quad` skeleton (the joints of the first fox, so
Data/PetRigs' sit, tail and lids fit as they are), one coat of solid fur clumps, and what each fox carries.

`FoxBody` is the animal without gear: a lean trunk on thin black-stockinged legs, a wedge of a head between wide white
cheeks, broad ears with tufts, and the brush: a tail as long as the trunk, built of solid tufts, its tip white.
`Fox` (pet_fox) is the postman: worn leather panniers, wax seals, letters, a green neckerchief with a frayed edge.
The snow fox takes FoxBody with its own colours, RUFF = True and its own `gear()` (art/zespol/postac/pet_lis/WPISY.md).

Budget: 8000 triangles, atlas 1024.   python build.py fox --out DIR   (FOX_VARIANT = a | b, the two first tries)"""

import math
import os

import numpy as np

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import Quad, V, seg_dist, side
from spec_pup import Pup, SnowPup, WolfPup
from spec_wolf import CLAW, CLOTH, LEATHER, LOCK, METAL, UP, Wolf, unit

PAPER, WAX = cr.PART_EXTRA + 7, cr.PART_EXTRA + 8


class FoxBody(Pup):
    ID = 'pet_fox_body'
    BOX = ((-0.62, -1.98, -0.02), (0.62, 1.28, 1.62))
    SCALE = 0.86
    TRIS = 3500
    SMOOTH = 7
    FOLD = 0.2
    DETAIL = {'Head': 1.75, 'Jaw': 1.75, 'EarL': 1.2, 'EarR': 1.2}
    EYE_DETAIL = 2.6
    FUR_ACROSS = (20.0, 56.0)
    FUR_ALONG = (3.2, 8.0)
    FUR_DEPTH = 0.007
    LEGS, LEG_R, TAIL = Quad.LEGS, dict(Quad.LEG_R, arm=(0.08, 0.06), fore=(0.053, 0.04), wrist=(0.041, 0.045),
                                        thigh=(0.096, 0.064), shin=(0.056, 0.038), hock=(0.037, 0.042)), Quad.TAIL
    SPINE, H = Quad.SPINE, Quad.H
    PAWS = (0.057, 0.08, 0.043)
    TAIL_R = [0.066, 0.116, 0.16, 0.166, 0.1, 0.045]
    # the head: a low wedge
    EYE_R = 0.042
    EYE_AT = (0.083, 0.128, 0.02)
    GAZE = Quad.GAZE  # (the lids' axis in Data/PetRigs)
    EYE_SINK = 0.02
    SOCKET = (0.05, 0.034, 0.0185)
    SOCKET_TURN = (30, 24)
    NOSE = (0.0, 0.392, -0.082)
    NOSE_R = 0.03
    EAR_BASE = (0.105, -0.055, 0.092)
    EAR_TIP = (0.186, -0.085, 0.4)
    EAR_R = (0.108, 0.014)
    EAR_N = (0.42, 1.0, 0.1)
    EAR_FLAT = 0.34
    FLOP = 0
    IRIS = ('#F2AE3A', '#B45C16', '#2E1606')
    IRIS_DEG = 74
    PUPIL = (0.2, 0.5)
    SCLERA = '#1A0F0A'
    RUFF = False  # the full neck ruff of a winter coat (the snow fox)

    def __init__(self, variant=None):
        self.VARIANT = variant or self.VARIANT

    # ------------------------------------------------------------------------------------------------ the body

    def torso(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        F.add(E((0, 0.26, 0.665), (0.175, 0.25, 0.225), sdf.euler(rx=-8), tag='Chest'), k=0.06)
        F.add(E((0, 0.42, 0.7), (0.135, 0.14, 0.185), sdf.euler(rx=-20), tag='Chest'), k=0.07)
        F.add(RC((0, 0.14, 0.69), (0, -0.18, 0.72), 0.185, 0.145, tag='Spine2'), k=0.09)
        F.add(RC((0, -0.02, 0.71), (0, -0.24, 0.72), 0.16, 0.15, tag='Spine1'), k=0.09)
        F.add(E((0, -0.36, 0.7), (0.16, 0.21, 0.18), sdf.euler(rx=12), tag='Hips'), k=0.08)
        F.add(RC((0, 0.41, 0.79), (0, 0.59, 0.96), 0.15, 0.122, tag='Neck1'), k=0.08)
        F.add(RC((0, 0.59, 0.96), (0, 0.67, 1.05), 0.122, 0.118, tag='Neck2'), k=0.07)

    def head(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        H = self.H
        nose = H + self.v(self.NOSE)
        F.add(E(H + V((0, -0.01, 0.0)), (0.155, 0.17, 0.125), tag='Head'), k=0.05)
        F.add(E(H + V((0, -0.05, 0.03)), (0.135, 0.13, 0.115), tag='Head'), k=0.05)
        side(lambda s: F.add(E(H + V((s * 0.105, -0.005, -0.065)), (0.082, 0.11, 0.07), sdf.euler(rz=s * 18),
                               tag='Head'), k=0.05))
        # the muzzle: thin and long, a slight stop, a straight bridge
        F.add(RC(H + V((0, 0.1, -0.046)), nose + V((0, -0.03, -0.006)), 0.076, 0.033, tag='Head'), k=0.065)
        F.add(E(nose + V((0, -0.14, 0.018)), (0.03, 0.13, 0.026), sdf.euler(rx=-10), tag='Head'), k=0.035)
        F.add(E(nose, (self.NOSE_R, self.NOSE_R * 0.8, self.NOSE_R * 0.78), tag='Head'), k=0.012)
        F.add(RC(H + V((0, 0.06, -0.1)), nose + V((0, -0.062, -0.04)), 0.056, 0.026, tag='Jaw'), k=0.035)
        side(lambda s: F.add(E(H + V((s * 0.066, 0.118, 0.06)), (0.048, 0.042, 0.02),
                               sdf.euler(rx=-14) @ sdf.euler(ry=-s * 20) @ sdf.euler(rz=-s * 22), tag='Head'), k=0.03))
        for s in (-1, 1):
            F.cut(sdf.sphere(nose + V((s * 0.014, 0.023, 0.002)), 0.008), k=0.005)

    TAIL_END = 0.3  # how far along the last bone the tail's flesh goes: past it only tufts (tests/petrigs.spec: length)

    def tail_shape(self, F):
        tl, tr = self.tail(), self.TAIL_R
        tl[5] = tl[4] + (tl[5] - tl[4]) * self.TAIL_END
        for i in range(5):
            F.add(sdf.round_cone(tl[i], tl[i + 1], tr[i], tr[i + 1], tag=f'Tail{i + 1}'), k=0.1)

    def mouth(self, s):
        nose = self.H + self.v(self.NOSE)
        return self.H + V((s * 0.056, 0.145, -0.107)), nose + V((s * 0.016, -0.02, -0.032))

    def ear(self, F, s):
        Quad.ear(self, F, s)

    def ear_regions(self, ctx, s, n2):
        return Wolf.ear_regions(self, ctx, s, n2)

    EYE_FLAT = 0.8  # the eyeball's and the shut lid's depth along the gaze

    def extras(self):
        """The wolf's; the eyes and the shut lids flattened along the gaze, so a blink closes flush with the cheek."""
        out = super().extras()
        for o, part, bone, _ in out:
            if part not in (cr.PART_EYE, cr.PART_LID):
                continue
            co = pk.coords(o)
            s = 1 if co[:, 0].mean() > 0 else -1
            g, at = self.gaze(s), self.eyeball(s)
            q = co - at
            if part == cr.PART_LID:  # it rests turned back: flatten the direction that looks ahead once it is shut
                sd = unit(np.cross(g, (0, 0, 1)))
                a = math.radians(125.0)
                g = g * math.cos(a) + np.cross(sd, g) * math.sin(a)
            q = q - np.maximum(q @ g, 0)[:, None] * g * (1 - self.EYE_FLAT)
            o.data.vertices.foreach_set('co', (at + q).astype(np.float32).ravel())
            o.data.update()
        return out

    # -------------------------------------------------------------------------------------------------- the coat

    def under(self, y, a):
        """Whether the gear lies on the trunk at (y, angle from the top): no tuft there."""
        return False

    def neck_free(self, a):
        """Whether the neck's front ring keeps its lock at the angle a."""
        return True

    TAIL_ROWS = ((0.5, 6, 0.22, 0.14, 0.14), (1.05, 8, 0.3, 0.18, 0.2), (1.6, 9, 0.33, 0.205, 0.24), (2.2, 9, 0.35, 0.215, 0.25),
                 (2.8, 9, 0.34, 0.21, 0.24), (3.3, 9, 0.32, 0.19, 0.12), (3.7, 8, 0.28, 0.16, 0.05), (4.1, 6, 0.22, 0.13, 0.02))

    def coat(self):
        """Clumps where a fox has them: the white cheeks, the chest, breeches, a light saddle and above all the brush."""
        sp = [V(p) for p in self.SPINE]
        H = self.H
        self.ear_gids = []
        nx = unit(sp[6] - sp[4])
        for s in (-1, 1):
            # the cheeks: a fan that widens the head into the fox's triangle
            for i, (dz, dy, ln, out) in enumerate(((0.035, -0.06, 0.13, 0.75), (-0.005, -0.03, 0.18, 1.0),
                                                   (-0.05, 0.0, 0.21, 1.05), (-0.09, 0.03, 0.17, 0.75),
                                                   (-0.115, 0.07, 0.12, 0.4))):
                b = self.surface(H + V((0, dy, dz)), V((s, 0, -0.12 * i)))
                self.lock(b, V((s * out, -1.0, -0.12 - 0.27 * i)), ln, 0.092, 0.5, seed=40 + i, wisps=0.6)
            # tufts in the ears: the inner edge's long pale hair
            base, tip = self.ear_points(s)
            up, n = tip - base, self.ear_normal(s)
            for i, (t, x, ln) in enumerate(((0.12, -0.05, 0.16), (0.1, 0.005, 0.13), (0.3, -0.036, 0.1))):
                b = base + up * t + unit(np.cross(n, up)) * s * x + n * 0.03
                self.blade(b, unit(unit(up) * 1.0 + V((s * 0.32, 0.25, 0))), n, ln, 0.042, 0.12, 0.4, 0.1 * s, fine=False)
                self.ear_gids.append(self.gid)
        for i, (x, y, ln) in enumerate(((0.0, -0.03, 0.12), (-0.05, -0.08, 0.13), (0.05, -0.085, 0.13))):
            self.fluff(H + V((x, y, 0)), (0, 0, 1), (x * 2, -1, 0.1), ln, 0.07, 0.3, seed=58 + i, wisps=0.4)

        def flow(a, r):
            return -nx + V((0, 0, -0.35 * (1 - math.cos(math.radians(a)))))
        if self.RUFF:
            self.ruff(sp, nx, flow)
        else:
            self.ring(sp[5] + (sp[6] - sp[5]) * 0.3, nx, 9, 0.13, 0.09, flow, 0.4, 7, skip=lambda a: not self.neck_free(a))
        # the white bib running down between the legs
        for i, (z, ln) in enumerate(((0.76, 0.2), (0.67, 0.2), (0.59, 0.16))):
            for x in ((-0.07, 0.0, 0.07) if i < 2 else (-0.035, 0.04)):
                self.fluff((x, 0.32, z), (x, 1, -0.05), (x * 2, -0.25, -1), ln, 0.1, 0.3, seed=70 + i, wisps=0.5)
        # the back, the croup, the flanks: broad flat clumps, few
        rng = np.random.default_rng(4)
        for i, (y, a) in enumerate(((0.3, 14), (0.27, -22), (0.2, 46), (0.17, -52), (0.12, 4), (0.02, 24), (-0.02, -24), (-0.1, 2),
                                    (-0.16, 38), (-0.18, -36), (-0.24, 6), (-0.3, 52), (-0.31, -50), (-0.36, 20),
                                    (-0.38, -16), (-0.43, 62), (-0.43, -62), (-0.47, 2), (-0.2, 70), (-0.2, -72),
                                    (0.14, 82), (0.14, -82), (-0.02, 74), (-0.02, -76), (-0.1, 98), (-0.1, -98), (0.22, 72), (0.22, -72))):
            if self.under(y, a):
                continue
            r = math.radians(a)
            d = V((math.sin(r), -0.35 if y < -0.42 else 0, math.cos(r)))
            z = np.interp(y, [p[1] for p in sp], [p[2] for p in sp])
            self.fluff((0, y, z), d, (0.25 * math.sin(r), -1, -0.3 * abs(a) / 90), 0.2 * rng.uniform(0.85, 1.2), 0.12,
                       0.12, seed=120 + i, wisps=0.5, thick=0.3)
        for s in (-1, 1):
            j = self.leg(s)
            for q_, k, b in ((j['fball'], 1.0, 'Paw'), (j['hball'], 0.94, 'Foot')):
                w, l, h = (x * k for x in self.PAWS)
                for dx in (-0.52, -0.18, 0.18, 0.52):
                    self.claw(q_ + V((dx * w, l * (0.98 - abs(dx) * 0.5) + h * 0.44, -h * 0.36)), b, s)
            for i, (dy, dz, ln) in enumerate(((0.02, 0.16, 0.18), (-0.06, 0.08, 0.17), (0.05, 0.03, 0.15))):
                self.fluff(j['shoulder'] + V((-s * 0.06, dy, dz)), (s, 0, 0.05), (0, -0.8, -1), ln, 0.115, 0.12, seed=50 + i, wisps=0.3)
            self.lock(self.surface(j['elbow'] + V((0, 0, 0.05)), (s * 0.3, -1, 0)), (0, -0.7, -1), 0.13, 0.075, 0.3, wisps=0)
            for i, (dz, ln) in enumerate(((0.02, 0.19), (-0.07, 0.17), (-0.15, 0.13))):  # breeches
                self.fluff(j['hip'] + V((s * 0.02, -0.02 + 0.03 * i, dz)), (s * 0.45, -1, 0), (s * 0.2, -0.8, -1), ln, 0.12, 0.18,
                           seed=90 + i, wisps=0.3)
            self.fluff(j['hip'] + V((0, 0.06, -0.04)), (s, 0, 0), (0, -0.8, -0.9), 0.17, 0.1, 0.16, seed=95)
            for i, (dy, dz, ln) in enumerate(((0.14, -0.05, 0.17), (0.12, -0.14, 0.15), (0.06, -0.2, 0.13))):  # the groin's fold
                self.fluff(j['hip'] + V((-s * 0.03, dy, dz)), (-s * 0.5, 0.8, -0.1), (-s * 0.1, -0.35, -1), ln, 0.1, 0.1,
                           seed=100 + i, wisps=0)
        for i, (y, x) in enumerate(((0.2, 0.04), (0.02, -0.03), (-0.14, 0.03))):
            if not self.under(y, 180):
                self.fluff((x, y, 0.68), (x, 0, -1), (0, -1, -0.45), 0.12, 0.09, 0.25, seed=80 + i, wisps=0.5)
        self.brush()

    def ruff(self, sp, nx, flow):
        """The rows of the winter ruff (RUFF): from the shoulders up to the jaw."""
        grow = lambda a: 1.0 + 0.25 * max(-math.cos(math.radians(a)), 0)  # noqa: E731
        self.ring(sp[4] + V((0, -0.04, 0)), nx, 12, 0.23, 0.135, flow, 0.42, 3, scale=grow)
        self.ring(sp[4] + (sp[5] - sp[4]) * 0.65, nx, 12, 0.22, 0.125, flow, 0.5, 5, scale=grow)
        self.ring(sp[5] + (sp[6] - sp[5]) * 0.4, nx, 10, 0.17, 0.11, flow, 0.55, 7)

    def brush(self):
        """The tail: rows of tufts, each row growing from under the one before, the last ones closing into the tip."""
        tl = self.tail()
        for i, (at, n, ln, w, lift) in enumerate(self.TAIL_ROWS):
            k = min(int(at), 4)
            f = at - k
            d0 = unit(tl[k + 1] - tl[k])
            d1 = unit(tl[min(k + 2, 5)] - tl[min(k + 1, 4)])
            d = unit(d0 * (1 - f) + d1 * f)
            self.ring(tl[k] + (tl[k + 1] - tl[k]) * f, d, n, ln, w, lambda a, r, d=d: d, lift, 100 + i, jitter=0.25,
                      scale=lambda a, i=i: 1 - self.TAIL_UNDER * (1.6 if i < 4 else 1 if i < 6 else 0.4) * max(-math.cos(math.radians(a)), 0),
                      skip=lambda a, i=i: i < 4 and abs(a) > (150 if i < 3 else 140))  # (it lies on them in the sit)
        # the tip: the middle tufts, longer than the rows', closing into a point
        d = unit(tl[5] - tl[4])
        top = unit(UP - d * (UP @ d))
        rng = np.random.default_rng(31)
        n, ln, w = self.TIP_TUFTS
        for i in range(n):
            a = math.radians(360 * (i + rng.uniform(-0.15, 0.15)) / (n - 1) + 25)
            m = top * math.cos(a) + np.cross(d, top) * math.sin(a)
            mid = i == n - 1  # one on the axis, the longest, the others round it (rooted in the flesh's end)
            b = tl[4] + d * (0.045 if mid else 0.02) - (m * 0.03 if mid else m * -0.07)
            f = unit(d - m * (0 if mid else 0.16))
            self.blade(b, f, unit(m - f * (m @ f)), ln * (1.02 if mid else rng.uniform(0.86, 1.05)), w * (1.2 if mid else 1), 0.04, 0.8 if mid else 0.6,
                       rng.uniform(-0.2, 0.2))

    TAIL_UNDER = 0.45  # how much shorter the tufts under the tail are
    TIP_TUFTS = (6, 0.293, 0.145)

    # --------------------------------------------------------------------------------------------------- paint

    BACK = '#B4501C'  # along the spine
    BASE = '#D66A26'
    LIGHT = '#E98A40'  # flanks, forehead
    PALE = '#F4EFE0'
    DARK = '#2A1D1A'
    TIP = '#FFC27E'
    TIP_K = 0.34
    TAIL_TIP = '#FBF6EA'
    TIP_FROM = 0.7
    TIP_GAP = '#A2958B'  # between the white tufts of the tip
    LINE = '#1C1210'
    INNER = '#E3C9B4'
    SHADE = '#7A4A4E'
    MASK = 0.75

    def coat_colour(self, ctx, jag, cl):
        """The coat's fields by place: red back, lighter flanks, white throat and belly, black stockings, white tip."""
        P, N, h = ctx.P, ctx.N, tx.hexc
        y = P[:, 1]
        sp = V(self.SPINE)
        hm = self.head_mask(ctx)
        rise = P[:, 2] - np.interp(y, sp[:, 1], sp[:, 2])
        col = np.tile(h(self.BASE), (ctx.n, 1))
        col = tx.mix(col, h(self.LIGHT), tx.smooth(0.06, -0.08, rise + jag) * 0.75)
        col = tx.mix(col, h(self.BACK), tx.smooth(0.08, 0.17, rise + jag) * 0.85 * (1 - hm))
        trunk = 1 - np.clip(ctx.group('Tail') + ctx.group('Shin') + ctx.group('Fore') + ctx.group('Hock') + ctx.group('Wrist')
                            + ctx.group('Paw') + ctx.group('Foot') + 1.6 * ctx.group('Thigh'), 0, 1)
        belly = tx.smooth(-0.1, -0.16, rise + 0.8 * jag) * tx.smooth(0.17, 0.13, np.abs(P[:, 0]) + 0.8 * jag)
        front = tx.smooth(0.36, 0.45, y + 0.9 * jag) * tx.smooth(0.0, -0.05, rise + 0.5 * jag) \
            * tx.smooth(0.135, 0.115, np.abs(P[:, 0]) + 0.9 * jag)
        col = tx.mix(col, h(self.PALE), np.maximum(belly, front) * trunk * (1 - hm))
        # black stockings to over the elbow's fold and the hock
        fl = ctx.w('WristL', 'WristR', 'PawL', 'PawR')
        hl = ctx.w('HockL', 'HockR', 'FootL', 'FootR')
        for t in 'LR':
            tf, _ = ctx.along('Fore' + t)
            fl = fl + ctx.w('Fore' + t) * tx.smooth(0.1, 0.4, tf + 1.2 * jag)
            ts, _ = ctx.along('Shin' + t)
            hl = hl + ctx.w('Shin' + t) * tx.smooth(0.5, 0.8, ts + 1.2 * jag)
        col = tx.mix(col, h(self.DARK), np.clip(fl + hl, 0, 1))
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        col = tx.mix(col, h(self.BASE), tail)
        col = tx.mix(col, h(self.BACK), tail * tx.smooth(0.0, 0.5, N[:, 2] + 0.5 * cl) * 0.55)
        col = tx.mix(col, h(self.LIGHT), tail * tx.smooth(0.0, -0.6, N[:, 2]) * 0.6)
        col = tx.mix(col, h(self.DARK), tail * tx.smooth(self.TIP_FROM - 0.12, self.TIP_FROM - 0.02, ts + 0.6 * jag) * 0.4)
        col = tx.mix(col, h(self.TAIL_TIP), tail * tx.smooth(self.TIP_FROM - 0.01, self.TIP_FROM + 0.02, ts + 0.9 * jag))
        self.tip = tail * tx.smooth(self.TIP_FROM - 0.01, self.TIP_FROM + 0.02, ts)
        self.white = np.clip(np.maximum(belly, front) * trunk * (1 - hm) + self.tip, 0, 1)
        self.black = np.clip(fl + hl, 0, 1)
        return col

    def face(self, ctx, col, hd, cl, fuzz):
        P, N, h = ctx.P, ctx.N, tx.hexc
        rel = P - self.H
        ax = np.abs(rel[:, 0])
        col = tx.mix(col, h(self.BASE), hd)
        col = tx.mix(col, h(self.LIGHT), hd * tx.smooth(0.05, 0.1, rel[:, 2] + fuzz) * 0.5)
        col = tx.mix(col, h(self.BACK), hd * tx.smooth(0.045, 0.015, ax + 0.3 * fuzz) * tx.smooth(0.0, 0.5, N[:, 2]) * 0.55)
        # the white of the muzzle's sides and the cheeks: under a line from the nose to below the ear
        line = np.interp(rel[:, 1], [-0.2, -0.06, 0.04, 0.12, 0.2, 0.3, 0.4], [-0.02, -0.02, -0.035, -0.06, -0.064, -0.07, -0.08])
        white = tx.smooth(0.012, -0.012, rel[:, 2] - line + fuzz)
        self.white = np.maximum(self.white, white * hd)
        col = tx.mix(col, h(self.PALE), white * hd)
        for s in (-1, 1):
            c = self.eye_centre(s)
            r = P - c
            spot = np.linalg.norm((r - V((-s * 0.03, 0.0, 0.056))) * V((1, 0.7, 1.5)), axis=1)
            col = tx.mix(col, h(self.PALE), tx.smooth(0.026, 0.014, spot + 0.3 * fuzz) * hd * 0.7)
            # the dark streak from the eye's inner corner down the muzzle: the fox's own mark
            st, sd = seg_dist(P, c + V((-s * 0.024, 0.03, -0.018)), self.H + V((s * 0.036, 0.3, -0.066)))
            col = tx.mix(col, h(self.DARK), tx.smooth(0.02 - 0.01 * st, 0.007 - 0.004 * st, sd + 0.3 * fuzz) * hd * self.MASK * (1 - 0.6 * st))
            st, sd = seg_dist(P, c + V((s * 0.024, -0.01, 0.01)), c + V((s * 0.05, -0.05, 0.03)))
            col = tx.mix(col, h(self.DARK), tx.smooth(0.02, 0.008, sd) * hd * self.MASK)
        col = self.face_lines(ctx, col, hd, line=self.LINE, nose='#15100F', rims=0, mouth_w=0.01)
        col = self.lash(ctx, col, hd)
        ny = self.NOSE[1]
        zl = np.interp(rel[:, 1], [0.12, 0.16, ny - 0.1, ny - 0.04, ny], [-0.106, -0.111, -0.112, -0.11, -0.104])
        span = tx.smooth(0.12, 0.15, rel[:, 1]) * tx.smooth(0.8, 0.5, N[:, 2]) * hd
        col = tx.mix(col, h(self.LINE), tx.smooth(0.0095, 0.0015, np.abs(rel[:, 2] - zl)) * span)
        return tx.mix(col, col * 0.8, tx.smooth(0.0, -0.02, rel[:, 2] - zl) * span)

    def lash(self, ctx, col, hd):
        """The eye's dark line: on the skin only below the eye (above it the eyeball's own dark edge, that a shut lid hides)."""
        for s in (-1, 1):
            r = ctx.P - self.eyeball(s)
            d = np.linalg.norm(r, axis=1)
            g = self.gaze(s)
            up = (r @ np.cross(unit(np.cross(g, (0, 0, 1))), g)) / np.maximum(d, 1e-6)
            col = tx.mix(col, tx.hexc(self.LINE), tx.smooth(self.EYE_R * 1.42, self.EYE_R * 1.12, d) * hd * 0.95 * tx.smooth(0.1, -0.35, up))
        return col

    def eyes(self, ctx, col):
        col = super().eyes(ctx, col)
        em = ctx.part == cr.PART_EYE
        for s in (-1, 1):
            r = ctx.P - self.eyeball(s)
            g = self.gaze(s)
            up = r @ np.cross(unit(np.cross(g, (0, 0, 1))), g) / self.EYE_R
            m = em & (np.sign(ctx.P[:, 0]) == s)
            col[m] = tx.mix(col, tx.hexc(self.LINE), tx.smooth(0.52, 0.68, up))[m]
        return col

    EAR_BACK = 1.0

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        h = tx.hexc
        n1 = tx.fbm(P, 4.0, 3)
        n2 = tx.fbm(P, 17.0, 2, seed=5)
        hm = self.head_mask(ctx)
        cl = self.clump * (1 - 0.6 * hm)
        locks = ctx.part == LOCK
        furry = locks | (ctx.part == cr.PART_BODY)
        jag = 0.045 * cl + 0.02 * n2
        fuzz = 0.022 * cl + 0.012 * ctx.furh + 0.008 * n2
        col = self.coat_colour(ctx, jag, cl)
        hd = hm * (~locks)
        rel = P - self.H
        col = self.face(ctx, col, hm, cl, fuzz)
        for s in (-1, 1):
            we, te, front, core = self.ear_regions(ctx, s, n2)
            we = we * (~locks)
            col = tx.mix(col, h(self.DARK), we * tx.smooth(0.2, -0.15, front) * tx.smooth(0.1, 0.35, te + 0.1 * cl) * self.EAR_BACK)
            col = tx.mix(col, h(self.DARK), we * tx.smooth(0.72, 0.88, te + 0.06 * cl) * self.EAR_BACK)
            col = tx.mix(col, h(self.INNER), tx.smooth(0.25, 0.6, front) * core * we * tx.smooth(0.9, 0.7, te) * 0.9)
        col[np.isin(np.round(ctx.f['gid']), self.ear_gids)] = h(self.PALE)
        fr = tx.bone_frames(ctx.bones)[ctx.names.index('Head')]
        hs = tx.strands(P, fr, 44.0, 12.0) + 0.5 * tx.strands(P, fr, 90.0, 20.0, seed=4)
        ny = self.NOSE[1]
        col = col * (1 + 0.1 * np.clip(hs * 1.6, -1, 0.7) * hd * tx.smooth(ny - 0.02, ny - 0.08, rel[:, 1]))[:, None]
        # painted clumps on the skin; root to tip on the locks
        col[furry] = (col * (1 + 0.15 * np.clip(cl * 1.8, -1, 0.7) + 0.07 * n1 + (0.15 - 0.03 * hd) * ctx.furh)[:, None])[furry]
        lk, rnd, gu = ctx.f['lk'], ctx.f['rnd'], ctx.f['gu']
        own = np.modf(rnd * 7.31)[0]
        root = tx.mix(col * 0.86, col * 1.04, tx.smooth(0.0, 0.5, lk))
        pale = tx.smooth(0.35 + 0.3 * own, 1.05, lk + 0.22 * self.strand) * (1 - 0.8 * self.black)
        lockc = tx.mix(root, h(self.TIP), np.clip(pale, 0, 1) * self.TIP_K * (0.6 + 0.5 * rnd) * (1 - self.white))
        lockc = lockc * (1 + tx.smooth(0.05, 0.5, lk) * (0.16 * (rnd - 0.5) + 0.2 * np.clip(self.strand * 1.5, -1, 0.6)))[:, None]
        col = np.where(locks[:, None], lockc, col)
        gap = np.where(locks, tx.smooth(0.5, 0.05, lk) * 0.85, 0.9) * self.tip * furry
        col = tx.mix(col, h(self.TIP_GAP), gap)
        vao = ctx.f['vao']
        shade = h(self.SHADE)
        ao = np.where(ctx.part == cr.PART_BODY, 0.55 + 0.45 * ctx.ao, 1.0) * (0.45 + 0.55 * tx.smooth(0.0, 0.8, vao))
        ao = np.where((ctx.part == cr.PART_EYE) | (ctx.part == cr.PART_LID), 1.0, ao)
        ao = np.where(locks, ao + (1 - ao) * 0.3, ao)
        ao = ao + (1 - ao) * 0.6 * self.white
        cav = np.where(ctx.part == cr.PART_BODY, 0.82 + 0.18 * ctx.cav, 1.0)
        col = col * (shade + (1 - shade) * ao[:, None]) * cav[:, None]
        col = col * (0.94 + 0.1 * np.clip(N[:, 2], -0.4, 1))[:, None]
        lidm = ctx.part == cr.PART_LID
        col[lidm] = tx.mix(np.tile(h(self.BASE) * 0.74, (lidm.sum(), 1)), h(self.LINE), tx.smooth(0.12, 0.45, ctx.f['rim'][lidm]))
        self.paint_gear(ctx, col, ao)
        col[ctx.part == CLAW] = h(self.LINE) * 1.3
        col = self.eyes(ctx, col)
        return np.clip(col, 0, 1)

    def metal_rough(self, ctx):
        out = super().metal_rough(ctx)
        out[ctx.part == PAPER, 1:] = (0.85, 0)
        out[ctx.part == WAX, 1:] = (0.3, 0)
        out[ctx.part == LEATHER, 1:] = (0.66, 0)
        return out


class Fox(FoxBody):
    ID = 'pet_fox'
    VARIANT = 'b'
    SKIP = ()
    SINK = 0.013
    HIDE = ('#5F3B26', '#C2925E', '#E8D6A8', '#2C180E')  # leather, worn, thread, dark
    GREEN = ('#3A6E40', '#21482B', '#7BA468')  # cloth, its shade, where it wore thin
    BAG = (0.0, 0.735)  # the middle of a bag along the back, its height
    BAG_SIZE = (0.18, 0.29, 0.185)  # half its length, its height, its depth

    def under(self, y, a):
        a = abs(a)
        if a > 150:
            return -0.02 < y < 0.12
        if a > 34:
            return self.BAG[0] - 0.17 < y < self.BAG[0] + 0.3 and a < 125  # (a lock grows backwards: from before the bag)
        return -0.14 < y < (0.24 if self.VARIANT == 'a' else 0.5)

    def neck_free(self, a):
        return abs(a) > 60 or self.VARIANT == 'a'

    # -------------------------------------------------------------------------------------------------- the gear

    def box(self, name, c, u, v, n, w, h, t, part, gid, bend=0.0):
        """A letter: a thin slab w x h (along u, v), t thick, a little bent. Painted by its own frame (self.letters)."""
        u, v, n = unit(u), unit(v), unit(n)
        vs, gu, gv = [], [], []
        for k in (1, -1):
            for y in (-0.5, 0.0, 0.5):
                for x in (-0.5, 0.5):
                    vs.append(c + u * w * x + v * h * y + n * (t * 0.5 * k + bend * (0.25 - y * y)))
                    gu.append(x + 0.5)
                    gv.append(y + 0.5)
        fs = [(0, 1, 3, 2), (2, 3, 5, 4), (6, 8, 9, 7), (8, 10, 11, 9), (0, 2, 8, 6), (2, 4, 10, 8), (1, 7, 9, 3), (3, 9, 11, 5),
              (0, 6, 7, 1), (4, 5, 11, 10)]
        self.letters.append((c, u, v, n, w, h))
        self.put(name, vs, fs, part, gu=gu, gv=gv, gid=gid, out=lambda q: (q - c) - n * ((q - c) @ n) * 0 + n * ((q - c) @ n) * 40,
                 smooth=False, rnd=[float(len(self.letters))] * len(vs))

    def seal(self, p, n, r, gid, seed=1):
        """A blob of red wax with a raised rim, stamped in the middle."""
        rng = np.random.default_rng(seed)
        n = unit(n)
        u = unit(np.cross(n, (0.0, 1.0, 0.1)))
        w = np.cross(n, u)
        k = 10
        blob = [1 + rng.uniform(-0.1, 0.16) for _ in range(k)]
        vs, gv = [], []
        for rr, hh, g in ((1.0, -0.1, 0.0), (0.9, 0.24, 0.4), (0.7, 0.26, 0.6), (0.6, 0.18, 0.5)):
            for i in range(k):
                a = 2 * math.pi * i / k
                q = r * rr * (blob[i] if rr > 0.8 else 1)
                vs.append(p + (u * math.cos(a) + w * math.sin(a)) * q + n * r * hh)
                gv.append(g)
        vs.append(p + n * r * 0.2)
        gv.append(0.55)
        fs = [(q * k + i, q * k + (i + 1) % k, (q + 1) * k + (i + 1) % k, (q + 1) * k + i) for q in range(3) for i in range(k)]
        fs += [(3 * k + i, 3 * k + (i + 1) % k, 4 * k) for i in range(k)]
        self.seals.append((p, u, w, n, r))
        self.put('seal', vs, fs, WAX, gv=gv, gid=gid, out=lambda q: n * 1.0 + (q - p) * 6)

    def pannier(self, s):
        """One bag: a stuffed leather pouch riding high on the flank, its flap held by a wax seal, letters standing out."""
        y0, z0 = self.BAG
        L, T, D = self.BAG_SIZE
        g = self.rigid()
        c = self.surface((0, y0, z0), (s, 0, 0))
        n = unit(V((s, 0, 0.16)))  # leaning out at the foot
        a = V((0.0, 1.0, 0.0))
        u = unit(UP - n * (UP @ n))
        at = lambda x, z, d: c + a * x + u * z + n * d  # noqa: E731
        rows = ((-0.5, 0.72, 0.6), (-0.42, 0.95, 0.9), (-0.15, 1.05, 1.08), (0.2, 1.0, 1.0), (0.44, 0.94, 0.8), (0.5, 0.84, 0.66))
        ring = ((-1, -0.1), (-0.97, 0.55), (-0.72, 0.95), (0.0, 1.06), (0.72, 0.95), (0.97, 0.55), (1, -0.1))
        vs, gu, gv = [], [], []
        for z, kl, kd in rows:
            for i, (x, d) in enumerate(ring):
                vs.append(at(x * L * kl, z * T, max(d, 0) * D * kd - 0.03 * (d < 0)))
                gu.append(i / 6)
                gv.append(z + 0.5)
        m = len(ring)
        fs = [(r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i) for r in range(len(rows) - 1) for i in range(m - 1)]
        fs += [tuple(range(m)), tuple((len(rows) - 1) * m + i for i in range(m))]
        mid = at(0, 0, D * 0.35)
        self.put('bag', vs, fs, LEATHER, gu=gu, gv=gv, gid=g, out=lambda q: q - mid, rnd=[2.0] * len(vs))
        # the flap over the top and down the front
        path = [at(0, 0.5 * T, -0.012), at(0, 0.56 * T, D * 0.4), at(0, 0.45 * T, D * 0.92), at(0, 0.16 * T, D * 1.13),
                at(0, -0.12 * T, D * 1.18), at(0, -0.22 * T, D * 1.17)]
        nrm = [u, u + n * 0.2, n + u * 0.7, n + u * 0.1, n, n]
        k = 2 * L
        self.band('flap', path, nrm, [k * 0.7, k * 0.72, k * 0.74, k * 0.72, k * 0.52, k * 0.22], 0.014, LEATHER, gid=g,
                  across=[a * s] * 6, back=True)
        self.seal(at(0, -0.1 * T, D * 1.18 + 0.016), n, 0.052, g, seed=3 + s)
        # the letters, fanned out before and behind the flap
        for x, z, d, lean, w, h in ((-0.7, 0.44, 0.24, -0.3, 0.14, 0.21), (0.8, 0.44, 0.3, 0.26, 0.13, 0.2), (0.62, 0.46, 0.12, 0.08, 0.13, 0.19)):
            v = unit(u + a * lean + n * 0.12)
            m = unit(n + a * lean * 1.6 - a * 0.35)  # turned a little to whoever walks behind
            uu = unit(np.cross(v, m))
            m = np.cross(uu, v)
            self.box('letter', at(x * L, z * T, d * D), uu, v, m, w, h, 0.014, PAPER, g, bend=0.012)
        return c

    def strap(self, y, width, off, angles=None):
        ang = angles if angles is not None else np.linspace(-180, 180, 23)
        pts, nrm = [], []
        for q in ang:
            r = math.radians(q)
            p = self.surface((0, y, 0.7), (math.sin(r), 0, math.cos(r)))
            n = self.normal(p)
            pts.append(p + n * off)
            nrm.append(n)
        self.band('strap', pts, nrm, [width] * len(pts), 0.014, LEATHER)
        return pts, nrm

    def kerchief(self, back):
        """A green neckerchief: a loose roll round the neck, its triangle with a frayed hem over the withers (`back`) or
        the breast, the knot on the other side."""
        sp = [V(p) for p in self.SPINE]
        nx = unit(sp[6] - sp[4])
        base = sp[4] + (sp[5] - sp[4]) * 0.55
        ax = unit(nx + V((0, 0, -0.1)))
        top = unit(UP - ax * (UP @ ax))
        path, ups, rads = [], [], []
        rng = np.random.default_rng(5)
        for i in range(16):
            q = 2 * math.pi * i / 16
            d = top * math.cos(q) + V((1.0, 0, 0)) * math.sin(q)
            r = 0.05 * rng.uniform(0.86, 1.14)
            path.append(self.surface(base, d) + d * r * 0.45)
            ups.append(d)
            rads.append(r)
        self.tube('roll', path, rads, CLOTH, sides=7, closed=True, ups=ups, flat_=0.62, lump=0.07, seed=5)
        # the triangle: every row across it follows the skin
        if back:
            pts = [((0, y, z), (0, -0.25 if y > 0.45 else 0, 1)) for y, z in ((0.51, 0.86), (0.44, 0.8), (0.36, 0.72), (0.28, 0.7), (0.2, 0.7), (0.14, 0.7))]
        else:
            pts = [((0, y, z), (0, 1, 0.1)) for y, z in ((0.46, 0.86), (0.4, 0.8), (0.34, 0.74), (0.32, 0.68), (0.32, 0.61))]
        n = len(pts)
        widths = np.linspace(0.4 if back else 0.32, 0.05, n)
        row, trail, nrm = self.cloth('triangle', pts, widths, 0.018, 0.024)
        rng = np.random.default_rng(8)
        for i in range(n - 1):  # the frayed hem
            d = unit(trail[i + 1] - trail[i])
            for s in (-1, 1):
                for f in (0.2, 0.55, 0.9):
                    w = widths[i] + (widths[i + 1] - widths[i]) * f
                    p = trail[i] + (trail[i + 1] - trail[i]) * f
                    m = unit(nrm[i] * (1 - f) + nrm[i + 1] * f)
                    x = unit(np.cross(d, m)) * s
                    q = p + x * w * 0.47
                    for _ in range(4):
                        e = self.normal(q)
                        q = q - e * self.sample(q[None])[0]
                    q = q + e * 0.03
                    self.thread(q, unit(x * 0.75 + d * rng.uniform(0.5, 1.1) - e * 0.25), e, 0.055 * rng.uniform(0.7, 1.25), 0.014)
        self.fringe(row, trail[-1] - trail[-2], nrm[-1], 0.06, 3, seed=3)
        # the knot and its two ends
        d = -top if back else top
        k = self.surface(base, d) + d * 0.045
        f = V((0, 1.0, -0.2)) if back else UP
        sd = V((1.0, 0, 0))
        self.tube('knot', [k - sd * 0.06, k - sd * 0.02 + d * 0.012, k + sd * 0.025 + d * 0.012, k + sd * 0.06], [0.03, 0.052, 0.05, 0.028], CLOTH, sides=6,
                  ups=[d] * 4, caps=True, flat_=0.85)
        for s, ln in ((-1, 1.0), (1, 0.75)):
            e = V((s * 0.55, 0.12, -1.0)) if back else V((s * 0.6, -1.0, -0.12))
            e = unit(e) * 0.17 * ln
            p = [k + sd * s * 0.03, k + sd * s * 0.045 + e * 0.35 + d * 0.022, k + sd * s * 0.045 + e + d * 0.012]
            r = self.band('end', p, [f + d] * 3, [0.05, 0.085, 0.1], 0.012, CLOTH, back=True)
            self.fringe(r, e, d, 0.04, 4, seed=4 + s)

    def thread(self, p, e, n, length, w):
        sd = unit(np.cross(e, n))
        vs = [p - sd * w - e * 0.02, p + n * w * 0.6 - e * 0.02, p + sd * w - e * 0.02, p + e * length]
        self.put('thread', vs, [(0, 1, 3), (1, 2, 3), (2, 0, 3)], CLOTH, gu=[0.0] * 3 + [0.1], gv=[0.3] * 4, rnd=[3.0] * 4,
                 out=lambda c: c - (p + e * length * 0.3))

    def gear(self):
        self.letters, self.seals = [], []
        for s in (-1, 1):
            self.pannier(s)
        # two straps over the back carry the bags, one of them closes under the belly
        y0 = self.BAG[0]
        self.strap(y0 + 0.085, 0.07, 0.012)
        self.strap(y0 - 0.085, 0.07, 0.012, np.linspace(-78, 78, 11))
        top = self.surface((0, y0, 0.7), UP)
        if self.VARIANT == 'a':  # a leather pad between them with the buckle
            self.strap(y0, 0.15, 0.02, np.linspace(-50, 50, 9))
            p = self.surface((0, y0 + 0.085, 0.7), (0.25, 0, 1))
            self.buckle(p + self.normal(p) * 0.034, self.normal(p), (1, 0, 0), 0.045, 0.045, 0.01, self.rigid())
        else:  # the bundle of the day's post tied down on the back
            self.strap(y0, 0.2, 0.012, np.linspace(-46, 46, 7))
            g = self.rigid()
            for i, (w, l, turn, dx, dy) in enumerate(((0.21, 0.27, 4, 0, 0), (0.2, 0.25, -7, 0.008, 0.006), (0.185, 0.24, 9, -0.006, -0.008))):
                r = math.radians(turn)
                u = V((math.cos(r), math.sin(r), 0))
                v = V((-math.sin(r), math.cos(r), 0))
                self.box('post', top + V((dx, dy, 0.043 + 0.03 * i)), u, v, UP, w, l, 0.026, PAPER, g)
            zt = 0.043 + 0.06 + 0.016
            self.tie(top, zt, g)
            self.seal(top + V((0, 0, zt + 0.012)), UP, 0.045, g, seed=9)
        self.kerchief(self.VARIANT == 'b')

    buckle, cloth = WolfPup.buckle, SnowPup.cloth

    def tie(self, top, zt, g):
        """The string round the bundle, both ways."""
        for d, l in ((V((1.0, 0, 0)), 0.108), (V((0, 1.0, 0)), 0.14)):
            x = np.cross(UP, d)
            pts = [top + d * -l + V((0, 0, 0.02)), top + d * -l * 0.96 + V((0, 0, zt)), top + d * l * 0.96 + V((0, 0, zt)), top + d * l + V((0, 0, 0.02))]
            self.band('string', pts, [-d + UP * 0.2, UP - d * 0.4, UP + d * 0.4, d + UP * 0.2], [0.02] * 4, 0.009, METAL, gid=g, across=[x] * 4)

    # ------------------------------------------------------------------------------------------- the gear's paint

    def paint_gear(self, ctx, col, ao):
        h = tx.hexc
        P = ctx.P
        gu, gv, rnd = ctx.f['gu'], ctx.f['gv'], ctx.f['rnd']
        n3 = tx.fbm(P, 45.0, 3, seed=9)
        n4 = tx.fbm(P, 9.0, 2, seed=2)
        shade = (0.35 + 0.65 * ao)[:, None]
        # leather: oiled hide worn pale at the edges and the corners
        m = ctx.part == LEATHER
        bag = rnd > 1.5
        edge = np.where(bag, np.minimum(np.minimum(gv, 1 - gv) * 4, 1), np.minimum(gv, 1 - gv) * 2)
        c = np.tile(h(self.HIDE[0]), (ctx.n, 1)) * (1 + 0.2 * n3 + 0.24 * n4)[:, None]
        c = tx.mix(c, h(self.HIDE[1]), tx.smooth(0.3, 0.05, edge + 0.12 * n3) * 0.7)
        c = tx.mix(c, h(self.HIDE[1]), tx.smooth(0.25, 0.7, n4 + 0.5 * n3) * 0.22)
        c = tx.mix(c, c * 0.62, tx.smooth(0.5, 0.75, tx.vnoise(P * V((26, 60, 26)))) * 0.45)  # scuffs
        stitch = tx.smooth(0.075, 0.035, np.abs(edge - 0.36)) * (np.sin(gu * np.where(bag, 60, 230)) > -0.25)
        c = tx.mix(c, c * 0.55, tx.smooth(0.13, 0.06, np.abs(edge - 0.36)) * (1 - stitch))
        c = tx.mix(c, h(self.HIDE[2]), stitch * 0.85)
        col[m] = (c * shade)[m]
        m = ctx.part == METAL  # (in b the string: hemp)
        if self.VARIANT == 'a':
            col[m] = (self.brass(ctx, n3, n4) * shade)[m]
        else:
            twist = np.sin((P[:, 0] + P[:, 1]) * 420) * 0.5 + 0.5
            col[m] = (tx.mix(np.tile(h('#6E4A2A'), (ctx.n, 1)), h('#B98A54'), twist) * shade)[m]
        # paper: the envelope's folds, lines of an address, a stamp
        m = ctx.part == PAPER
        c = np.tile(h('#EFE4C8'), (ctx.n, 1))
        tone = V([(1.0, 1.0, 1.0), (0.96, 0.92, 0.84), (1.0, 0.98, 0.92), (0.9, 0.86, 0.8)])
        c = c * tone[np.round(rnd).astype(int) % 4]
        x, y = np.abs(gu - 0.5) * 2, gv
        fold = np.minimum(np.abs(y - (0.42 + 0.5 * x)), np.abs(y - (0.52 - 0.5 * x)) + (y > 0.55))
        c = tx.mix(c, h('#8C7550'), tx.smooth(0.035, 0.012, fold) * 0.7)
        rim = np.minimum(np.minimum(gu, 1 - gu), np.minimum(gv, 1 - gv))
        c = tx.mix(c, h('#A98E62'), tx.smooth(0.07, 0.0, rim + 0.05 * n3) * 0.6)
        c = tx.mix(c, h('#B59A6C'), tx.smooth(0.2, 0.7, n4 + 0.4 * n3) * 0.35)
        col[m] = (c * (0.25 + 0.75 * shade))[m]
        # wax
        m = ctx.part == WAX
        c = tx.mix(np.tile(h('#8E1A16'), (ctx.n, 1)), h('#D8463A'), tx.smooth(0.2, 0.6, gv) * tx.smooth(0.9, 0.5, gv))
        for p, u, w, n, r in self.seals:  # a post horn: a ring and its mouth
            q = P - p
            on = np.linalg.norm(q, axis=1) < r * 1.4
            a, b = q @ u / r, q @ w / r
            horn = tx.smooth(0.1, 0.05, np.abs(np.hypot(a, b) - 0.26)) + tx.smooth(0.1, 0.05, np.abs(b + 0.26 - 0.1 * a)) * (a > 0) * (a < 0.5)
            c = tx.mix(c, h('#4E0B0B'), np.clip(horn, 0, 1) * on * 0.8)
        c = tx.mix(c, h('#FF9A86'), tx.smooth(0.55, 0.8, tx.vnoise(P * 70)) * 0.3)
        col[m] = (c * (0.2 + 0.8 * shade))[m]
        # the neckerchief: a loose weave, faded folds, a pale checked line along the hem
        m = ctx.part == CLOTH
        weave = np.sin(gu * 380) * np.sin(gv * 70)
        c = np.tile(h(self.GREEN[0]), (ctx.n, 1)) * (1 + 0.1 * weave + 0.12 * n3)[:, None]
        c = tx.mix(c, h(self.GREEN[1]), tx.smooth(0.05, 0.6, np.sin(gv * 16 + gu * 9 + 3 * n4)) * 0.5)
        c = tx.mix(c, h(self.GREEN[2]), tx.smooth(0.2, 0.7, n4 + 0.6 * n3) * 0.55)
        e2 = np.minimum(gv, 1 - gv)
        flat = (rnd < 2.5) & (rnd > -1.5)
        c = tx.mix(c, h('#D9D2A4'), tx.smooth(0.022, 0.01, np.abs(e2 - 0.14)) * flat * 0.7)
        c = tx.mix(c, h(self.GREEN[2]) * 1.1, (rnd > 2.5) * 0.8)
        col[m] = (c * shade)[m]

    def metal_rough(self, ctx):
        out = super().metal_rough(ctx)
        if self.VARIANT == 'b':
            out[ctx.part == METAL, 1:] = (0.9, 0)
        return out


SPEC = Fox(os.environ.get('FOX_VARIANT'))
