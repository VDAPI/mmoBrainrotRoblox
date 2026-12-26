"""The snow fox (pet_snowfox, the season s1 pet; postac.pet_sniezny_lis, 2026-12-26): an arctic fox on the red fox's body
(`FoxBody`), but another animal: a round head on a short blunt muzzle, small round ears, a trunk that is all winter coat,
a ruff in rows, thick furred legs and a tail as thick as the trunk. White that is never flat: every tuft is cold
blue-grey at its root. It wears a woollen scarf of the frozen north: deep blue with a woven light pattern, its end lined
with fur and flying behind, held by a brass snowflake.

Same skeleton as before (Data/PetRigs fits as it is). Budget: 8000 triangles, atlas 1024.
  python build.py snowfox --out DIR   (SNOWFOX_VARIANT = a | b, the two first tries)"""

import math
import os

import numpy as np

import creature as cr
import sdf
import texel as tx
from quad import V, side
from spec_fox import FoxBody
from spec_wolf import CLOTH, LOCK, METAL, UP, unit


class SnowFox(FoxBody):
    ID = 'pet_snowfox'
    VARIANT = 'a'
    SKIP = ()
    TRIS = 3180
    RUFF = True
    SINK = 0.012
    LEG_R = dict(FoxBody.LEG_R, arm=(0.092, 0.074), fore=(0.074, 0.063), wrist=(0.06, 0.061), thigh=(0.108, 0.084),
                 shin=(0.077, 0.06), hock=(0.056, 0.058))
    PAWS = (0.073, 0.092, 0.044)
    TAIL_R = [0.095, 0.165, 0.205, 0.205, 0.115, 0.045]
    TAIL_ROWS = ((0.45, 6, 0.24, 0.16, 0.18), (1.0, 8, 0.31, 0.2, 0.26), (1.55, 9, 0.34, 0.225, 0.32),
                 (2.1, 10, 0.36, 0.235, 0.33), (2.65, 10, 0.35, 0.23, 0.3), (3.15, 9, 0.34, 0.21, 0.16),
                 (3.6, 8, 0.32, 0.185, 0.05), (4.05, 6, 0.3, 0.15, 0.0))
    TAIL_UNDER = 0.66
    TIP_TUFTS = (7, 0.39, 0.15)
    # the head: round, a short muzzle, small round ears far apart
    EYE_R = 0.04
    EYE_AT = (0.092, 0.14, 0.006)
    EYE_FLAT = 0.72
    SOCKET = (0.046, 0.034, 0.02)
    SOCKET_TURN = (30, 9)
    NOSE = (0.0, 0.268, -0.072)
    NOSE_R = 0.035
    EAR_BASE = (0.128, -0.065, 0.1)
    EAR_TIP = (0.176, -0.085, 0.208)
    EAR_R = (0.098, 0.066)
    EAR_FLAT = 0.36
    # near black, a brown glow low in the eye
    IRIS = ('#5F3F26', '#24160F', '#0B0809')
    PUPIL = (0.42, 0.52)
    SCLERA = '#0E0D12'

    BASE = '#F2F5F8'
    BACK = '#D3DDE8'
    LIGHT = '#F5F7F9'
    PALE = '#F8F9FA'
    DARK = '#5B6B82'
    TIP = '#FCFDFE'
    TIP_K = 2.6
    TIP_GAP = '#A3B5CE'  # the tufts' roots, the gaps between them
    LINE = '#141722'
    INNER = '#C4AEB0'
    SHADE = '#A6B7D0'
    MASK = 0.3
    EAR_BACK = 0.35

    def torso(self, F):
        """The fox's trunk under a winter coat: rounder, lower, the neck lost in it."""
        E, RC = sdf.ellipsoid, sdf.round_cone
        F.add(E((0, 0.25, 0.66), (0.21, 0.26, 0.25), sdf.euler(rx=-8), tag='Chest'), k=0.06)
        F.add(E((0, 0.43, 0.7), (0.165, 0.145, 0.205), sdf.euler(rx=-20), tag='Chest'), k=0.07)
        F.add(RC((0, 0.14, 0.675), (0, -0.18, 0.69), 0.22, 0.19, tag='Spine2'), k=0.09)
        F.add(RC((0, -0.02, 0.685), (0, -0.24, 0.7), 0.195, 0.19, tag='Spine1'), k=0.09)
        F.add(E((0, -0.36, 0.7), (0.19, 0.22, 0.205), sdf.euler(rx=12), tag='Hips'), k=0.08)
        F.add(RC((0, 0.41, 0.79), (0, 0.59, 0.96), 0.175, 0.145, tag='Neck1'), k=0.08)
        F.add(RC((0, 0.59, 0.96), (0, 0.67, 1.05), 0.145, 0.138, tag='Neck2'), k=0.07)

    def head(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        H = self.H
        nose = H + self.v(self.NOSE)
        F.add(E(H, (0.182, 0.175, 0.148), tag='Head'), k=0.05)
        F.add(E(H + V((0, -0.04, 0.04)), (0.158, 0.145, 0.13), tag='Head'), k=0.05)
        side(lambda s: F.add(E(H + V((s * 0.11, 0.0, -0.068)), (0.096, 0.118, 0.08), sdf.euler(rz=s * 15),
                               tag='Head'), k=0.05))
        # the muzzle: short, blunt, under a clear stop
        F.add(RC(H + V((0, 0.1, -0.05)), nose + V((0, -0.045, -0.008)), 0.092, 0.057, tag='Head'), k=0.055)
        F.add(E(nose + V((0, -0.095, 0.016)), (0.036, 0.1, 0.03), sdf.euler(rx=-9), tag='Head'), k=0.035)
        F.add(E(nose, (self.NOSE_R, self.NOSE_R * 0.8, self.NOSE_R * 0.78), tag='Head'), k=0.012)
        F.add(RC(H + V((0, 0.06, -0.1)), nose + V((0, -0.058, -0.05)), 0.066, 0.036, tag='Jaw'), k=0.035)
        side(lambda s: F.add(E(self.eye_centre(s) + V((s * 0.002, -0.012, 0.047)), (0.05, 0.036, 0.019),
                               sdf.euler(rx=-14) @ sdf.euler(ry=s * 2) @ sdf.euler(rz=-s * 26), tag='Head'), k=0.03))
        for s in (-1, 1):
            F.cut(sdf.sphere(nose + V((s * 0.016, 0.025, 0.002)), 0.009), k=0.005)

    def mouth(self, s):
        nose = self.H + self.v(self.NOSE)
        return self.H + V((s * 0.07, 0.132, -0.094)), nose + V((s * 0.02, -0.02, -0.042))

    # -------------------------------------------------------------------------------------------------- the coat

    def coat(self):
        super().coat()
        for s in (-1, 1):
            j = self.leg(s)
            # the haunch: long hair from the croup to the knee, no bare round thigh
            for i, (dy, dz, ln) in enumerate(((0.13, 0.04, 0.2), (0.02, 0.09, 0.2), (0.1, -0.1, 0.18), (-0.04, -0.02, 0.19))):
                self.fluff(j['hip'] + V((-s * 0.02, dy, dz)), (s, 0.1, 0), (0, -0.85, -0.9), ln, 0.125, 0.14, seed=140 + i,
                           wisps=0.3, thick=0.34)
            for i, (dy, dz) in enumerate(((0.0, 0.06), (-0.07, -0.02))):
                self.fluff(j['knee'] + V((-s * 0.02, dy, dz)), (s, 0.25 - 0.5 * i, 0), (0, -0.6, -1), 0.17, 0.115, 0.1, seed=146 + i, wisps=0, thick=0.32)
            # trousers over the hocks, feathers behind the forelegs
            self.fluff(j['hock'] + V((0, 0.02, 0.07)), (s * 0.2, -1, 0), (0, -0.35, -1), 0.13, 0.09, 0.2, seed=150, wisps=0)
            self.fluff(j['wrist'] + V((0, 0, 0.1)), (s * 0.2, -1, 0), (0, -0.35, -1), 0.13, 0.08, 0.2, seed=152, wisps=0)
            self.fluff(j['wrist'] + V((0, 0, 0.07)), (s, 0.2, 0), (0, -0.2, -1), 0.11, 0.08, 0.1, seed=154, wisps=0)
            # a thick brow of hair before the ears, the tufts that round the ears off
            base, tip = self.ear_points(s)
            self.fluff(self.H + V((s * 0.05, 0.0, 0.02)), (s * 0.5, 0.1, 1), (s * 0.4, -1, 0.3), 0.11, 0.075, 0.3, seed=160, wisps=0)

    def ruff(self, sp, nx, flow):
        """A lion's collar: two deep rows out of which the scarf stands, a short one over it under the jaw."""
        less = lambda a: 1.0 - 0.3 * max(-math.cos(math.radians(a)), 0)  # noqa: E731  (short on the breast: no skirt)
        self.ring(sp[3] + V((0, 0.03, 0.02)), unit(nx + V((0, 1.2, 0))), 14, 0.3, 0.2, flow, 0.44, 13, arc=(-140, 140), scale=less)
        self.ring(sp[4] + V((0, 0.0, 0.03)), nx, 15, 0.3, 0.2, flow, 0.62, 3, scale=less)
        self.ring(sp[5] + (sp[6] - sp[5]) * 0.5, nx, 11, 0.16, 0.12, flow, 0.5, 7)
        for i, x in enumerate((-0.05, 0.05, 0.0)):  # the throat, down into the scarf
            self.fluff((x, 0.55, 0.95 - 0.02 * i), (x * 2, 1, -0.45), (x, -0.1, -1), 0.17, 0.12, 0.3, seed=170 + i, wisps=0)

    # -------------------------------------------------------------------------------------------------- the scarf

    def wrap(self, base, tilt, count, rad, off, sag, seed, flat_=0.7):
        """One loose wrap of the scarf: a thick soft roll round the neck -> (path, normals)."""
        sp = [V(p) for p in self.SPINE]
        ax = unit(unit(sp[6] - sp[4]) + V((0, 0, tilt)))
        top = unit(UP - ax * (UP @ ax))
        rng = np.random.default_rng(seed)
        path, ups, rads = [], [], []
        for i in range(count):
            a = 2 * math.pi * i / count
            d = top * math.cos(a) + V((1.0, 0, 0)) * math.sin(a)
            front = max(-math.cos(a), 0)
            r = rad * rng.uniform(0.92, 1.1) * (1 + 0.1 * front)
            path.append(self.surface(base, d) + d * (r * flat_ * 0.7 + off + sag * front ** 2) - ax * sag * 0.9 * front ** 2)
            ups.append(d)
            rads.append(r)
        self.tube('wrap', path, rads, CLOTH, sides=8, closed=True, ups=ups, flat_=flat_, lump=0.05, seed=seed)
        return path, ups

    def flying(self, pts, nrm, widths, seed):
        """An end of the scarf in the wind: a waving band, a thick fur hem at its end."""
        # a smooth curve through the points
        t = np.linspace(0, len(pts) - 1, 2 * len(pts) - 1)
        P, N, W = V(pts), V(nrm), V(widths)
        at = np.arange(len(pts))
        curve = np.stack([np.interp(t, at, P[:, k]) for k in range(3)], axis=1)
        curve[1:-1] = 0.25 * curve[:-2] + 0.5 * curve[1:-1] + 0.25 * curve[2:]
        norm = np.stack([np.interp(t, at, N[:, k]) for k in range(3)], axis=1)
        w = np.interp(t, at, W)
        self.band('fly', curve, norm, w, 0.024, CLOTH, back=True)
        d = unit(curve[-1] - curve[-2])
        n = unit(norm[-1] - d * (norm[-1] @ d))
        self.hem(curve[-1], d, n, w[-1], seed)

    def hem(self, p, d, n, w, seed):
        """The fur sewn round an end: locks on both faces, fanned."""
        rng = np.random.default_rng(seed)
        x = np.cross(d, n)
        for f in (1, -1):  # the pelt's cuff, a puffed roll on both faces
            self.band('cuff', [p - d * b + n * f * 0.004 for b in (0.115, 0.095, 0.03, -0.01)], [n * f] * 4, [w * k for k in (1.02, 1.12, 1.16, 1.06)],
                      0.04, CLOTH, gu0=self.PELT)
            for i in range(7):
                q = (i + 0.5 + rng.uniform(-0.2, 0.2)) / 7 - 0.5
                e = unit(d + x * (q * 0.8 + rng.uniform(-0.15, 0.15)) + n * f * 0.1)
                m = unit(n * f - e * (n @ e) * f)
                self.blade(p + x * w * q * 1.1 - d * 0.03 + n * f * 0.02, e, m, 0.115 * rng.uniform(0.7, 1.25), w / 7 * rng.uniform(1.3, 1.7), 0.05, 0.35,
                           rng.uniform(-0.3, 0.3), fine=False)
                self.trim_gids.append(self.gid)

    PELT = 50.0  # (`gu` past this: fur, not wool)

    def snowflake(self, c, n, up, R, gid):
        """The clasp: a cast brass snowflake, six arms with two barbs each round a six-sided boss."""
        n = unit(n)
        u = unit(V(up) - n * (V(up) @ n))
        w = np.cross(n, u)
        ax = lambda a: u * math.cos(a) + w * math.sin(a)  # noqa: E731

        def bar(a, d, ln, r, h):
            """A ridged bar from a along d: a lozenge that narrows to its end."""
            x = np.cross(n, d)
            vs = [a - x * r, a + n * h, a + x * r, a + d * ln * 0.72 - x * r * 0.9, a + d * ln * 0.72 + n * h * 0.9,
                  a + d * ln * 0.72 + x * r * 0.9, a + d * ln]
            fs = [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 6), (4, 5, 6)]
            mid = a + d * ln * 0.4 - n * h
            self.put('flake', vs, fs, METAL, gv=[0.1, 0.62, 0.1, 0.1, 0.62, 0.1, 0.4], gid=gid, out=lambda q: q - mid, rnd=[4.0] * 7,
                     smooth=False)
        for i in range(6):
            a = math.pi * i / 3
            d = ax(a)
            bar(c + d * R * 0.12, d, R * 0.9, R * 0.1, R * 0.19)
            for b in (-1, 1):
                bar(c + d * R * 0.52, ax(a + b * math.radians(52)), R * 0.38, R * 0.08, R * 0.12)
        ring = [c + ax(math.pi * (i + 0.5) / 3) * R * 0.27 + n * R * 0.16 for i in range(6)]
        rim = [c + ax(math.pi * (i + 0.5) / 3) * R * 0.32 - n * R * 0.04 for i in range(6)]
        self.put('boss', ring + rim + [c + n * R * 0.24], [(i, (i + 1) % 6, 12) for i in range(6)] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)],
                 METAL, gv=[0.5] * 6 + [0.0] * 6 + [0.7], gid=gid, out=lambda q: q - c + n * R * 0.1, rnd=[4.0] * 13, smooth=False)

    def gear(self):
        sp = [V(p) for p in self.SPINE]
        self.trim_gids = []
        if self.VARIANT == 'a':  # high, under the cheeks: pinned at the right shoulder, one long end in the wind
            path, ups = self.wrap(sp[5] + V((0, -0.03, -0.03)), 0.1, 18, 0.088, 0.02, 0.03, 3)
            k = 4  # (80 degrees to the right)
            c = path[k] + ups[k] * 0.055 + V((0, 0.0, 0.0))
            r = path[k - 1]
            self.flying([r + V((0.0, 0.0, 0.03)), (0.17, 0.39, 1.11), (0.17, 0.24, 1.16), (0.12, 0.08, 1.11), (0.03, -0.08, 1.04),
                         (-0.09, -0.24, 1.02), (-0.19, -0.4, 1.09), (-0.27, -0.56, 1.1)],
                        [ups[k - 1], (0.5, 0.1, 0.9), (0.4, 0, 1), (0.25, 0.1, 1), (0.3, 0.1, 1), (0.45, -0.1, 1), (0.6, -0.1, 1), (0.5, 0.15, 1)],
                        [0.13, 0.19, 0.225, 0.24, 0.245, 0.25, 0.255, 0.255], 5)
            self.flying([path[k] + V((0.01, -0.02, -0.02)), path[k] + V((0.075, -0.07, -0.11)), path[k] + V((0.085, -0.13, -0.2)),
                         path[k] + V((0.1, -0.2, -0.27))], [ups[k], (1, 0, 0.35), (1, 0.1, 0.2), (1, 0.1, 0.3)], [0.11, 0.15, 0.17, 0.175], 6)
            self.snowflake(c + ups[k] * 0.03, ups[k], UP, 0.1, self.rigid())
        else:  # low on the breast like a cowl: pinned in front, both ends thrown back over the withers
            path, ups = self.wrap(sp[4] + (sp[5] - sp[4]) * 0.35, 0.0, 20, 0.1, 0.03, 0.05, 3)
            for s, ln in ((-1, 1.0), (1, 0.72)):
                q = path[0] + V((s * 0.06, 0, 0.03))
                self.flying([q, q + V((s * 0.04, -0.13 * ln, 0.08)), q + V((s * 0.06, -0.28 * ln, 0.1)), q + V((s * 0.09, -0.44 * ln, 0.08)),
                             q + V((s * 0.12, -0.6 * ln, 0.12)), q + V((s * 0.13, -0.76 * ln, 0.17))],
                            [(0, 0.3, 1), (s * 0.3, 0, 1), (s * 0.3, -0.1, 1), (s * 0.35, 0, 1), (s * 0.4, 0.2, 1), (s * 0.3, 0, 1)],
                            [0.12, 0.16, 0.18, 0.19, 0.195, 0.195], 6 + s)
            c = path[10]
            self.snowflake(c + ups[10] * 0.085, ups[10], UP, 0.1, self.rigid())

    # --------------------------------------------------------------------------------------------------- paint

    def coat_colour(self, ctx, jag, cl):
        """White by degrees: a cold grey-blue along the spine and the tail's top, palest at the belly and the paws."""
        P, N, h = ctx.P, ctx.N, tx.hexc
        sp = V(self.SPINE)
        hm = self.head_mask(ctx)
        rise = P[:, 2] - np.interp(P[:, 1], sp[:, 1], sp[:, 2])
        col = np.tile(h(self.BASE), (ctx.n, 1))
        col = tx.mix(col, h(self.BACK), tx.smooth(0.05, 0.2, rise + jag) * 0.7 * (1 - hm))
        col = tx.mix(col, h(self.PALE), tx.smooth(-0.04, -0.16, rise + jag) * 0.8)
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        col = tx.mix(col, h(self.BASE), tail)
        col = tx.mix(col, h(self.BACK), tail * tx.smooth(0.1, 0.8, N[:, 2] + 0.4 * cl) * tx.smooth(0.75, 0.2, ts) * 0.6)
        col = tx.mix(col, h(self.PALE), tail * tx.smooth(0.55, 0.9, ts + 0.6 * jag) * 0.9)
        locks = ctx.part == LOCK
        y = P[:, 1]
        ruff = tx.smooth(0.16, 0.3, y) * (1 - hm) * tx.smooth(0.45, 0.6, P[:, 2])
        point = tail * tx.smooth(0.66, 0.85, ts)  # (the tail's point: soft, no scales)
        # how blue the roots are (the fox's own field: its white tip)
        self.tip = np.where(locks, 0.25 + 0.55 * np.maximum(tail, ruff), 0.75 * tail + 0.35 * ruff)
        self.tip = self.tip * (1 - 0.6 * hm) * (1 - 0.55 * point)
        self.white = np.full(ctx.n, 0.75)
        self.black = np.zeros(ctx.n)
        return col

    def face(self, ctx, col, hd, cl, fuzz):
        col = super().face(ctx, col, hd, cl, fuzz)
        self.white = np.maximum(self.white * (1 - hd), 0.85 * hd)  # (the face keeps out of the deep shade: read as dirt on white)
        return col

    def paint(self, ctx):
        self.clump = self.clump * (1 - 0.95 * self.head_mask(ctx))  # (blots on a white face read as dirt)
        return super().paint(ctx)

    WOOL = ('#1F3A6B', '#101F40', '#D9DDD6', '#5D86B4')  # deep blue, its shade, undyed wool, ice blue

    def paint_gear(self, ctx, col, ao):
        h = tx.hexc
        P = ctx.P
        gu, gv, rnd = ctx.f['gu'], ctx.f['gv'], ctx.f['rnd']
        n3 = tx.fbm(P, 45.0, 3, seed=9)
        n4 = tx.fbm(P, 9.0, 2, seed=2)
        shade = (0.35 + 0.65 * ao)[:, None]
        m = ctx.part == CLOTH
        fly = np.abs(rnd) < 2.5
        # thick yarn: columns of V stitches
        row, rib = gu * 60, gv * 15
        v = np.abs(np.modf(np.abs(rib))[0] - 0.5) * 2
        stitch = np.abs(np.modf(np.abs(row + 0.5 * v))[0] - 0.5) * 2
        k = tx.smooth(0.05, 0.55, stitch) * tx.smooth(1.0, 0.72, v)
        wool = np.tile(h(self.WOOL[0]), (ctx.n, 1))
        # the woven pattern, repeating along: a zigzag between two lines, then a row of lozenges, plain blue between
        L = 0.3
        s = np.mod(gu + 0.05, L)
        zig = np.abs(np.mod(gv * 5, 1) - 0.5) * 2  # 0..1..0 across
        light = tx.smooth(0.011, 0.007, np.abs(s - 0.045 - 0.032 * zig))
        light = np.maximum(light, tx.smooth(0.009, 0.005, np.abs(s - 0.02)))
        light = np.maximum(light, tx.smooth(0.009, 0.005, np.abs(s - 0.105)))
        loz = np.abs(s - 0.2) / 0.04 + zig
        light = np.maximum(light, tx.smooth(1.0, 0.85, loz) * tx.smooth(0.3, 0.45, loz))
        light = np.maximum(light, tx.smooth(0.2, 0.1, loz))
        ice = np.maximum(tx.smooth(0.008, 0.005, np.abs(s - 0.148)), tx.smooth(0.008, 0.005, np.abs(s - 0.252)))
        wool = tx.mix(wool, h(self.WOOL[3]), ice * fly * 0.8)
        wool = tx.mix(wool, h(self.WOOL[2]), light * fly * 0.95)
        wool = tx.mix(wool * 0.5, wool * 1.08, k)
        wool = tx.mix(wool, wool * 1.25, tx.smooth(0.2, 0.7, n3) * 0.35)
        wool = wool * (1 + 0.16 * n4)[:, None]
        col[m] = (wool * shade)[m]
        m = ctx.part == METAL
        col[m] = (self.brass(ctx, n3, n4) * (0.3 + 0.7 * shade))[m]
        # the fur trim: a warmer, darker pelt than the fox's own white
        cuff = (ctx.part == CLOTH) & (gu > self.PELT - 0.5)
        m = np.isin(np.round(ctx.f['gid']), self.trim_gids) & (ctx.part == LOCK) | cuff
        hair = tx.vnoise(np.stack([gv * 60 + n3, (gu - self.PELT) * 14, 0 * gu], axis=1))
        lk = np.where(cuff, np.clip(0.42 + 0.35 * hair + 0.12 * n3, 0, 1), ctx.f['lk'])
        fur = tx.mix(np.tile(h('#6E6A6A'), (ctx.n, 1)), h('#D8D0C0'), tx.smooth(0.05, 0.75, lk + 0.2 * self.strand))
        fur = fur * (1 + 0.2 * (rnd - 0.5) + 0.15 * self.strand)[:, None]
        fur = np.where(cuff[:, None], fur * 1.1, fur)
        col[m] = (fur * (0.4 + 0.6 * shade))[m]


SPEC = SnowFox(os.environ.get('SNOWFOX_VARIANT'))
