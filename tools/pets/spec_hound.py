"""The tracker's hound (pet_hound; postac.pet_ogar, 2026-12-26; the first one was the bare beagle of 2026-12-11): a black
and tan scent hound on the unchanged `quad` skeleton (the first hound's joints, so Data/PetRigs' sit, tail and lids fit
as they are). A dog by its line: a domed narrow skull, a deep square muzzle with hanging flews, ears down to the throat, a
keel of a chest over a lean waist, a black saddle with a ragged hem on tan legs, a strong stern carried low behind it (v3: it
stood in the camera's axis and hid the back) with a thick pale brush.

Its job hangs on it: a worn leather breastplate harness with a brass tag, on the right a coil of hemp rope, on the left
a hunting horn; both lie high on the ribs, tilted to whoever walks behind; a madder cloth on the nape under the straps. Tufts, straps and fittings are spec_wolf's
and spec_pup's. Budget: 8000 triangles, atlas 1024.   python build.py hound --out DIR   (HOUND_VARIANT = a | b)"""

import math
import os

import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import V, seg_dist, side
from spec_pup import Pup, SnowPup, WolfPup
from spec_wolf import CLAW, CLOTH, LEATHER, LOCK, METAL, UP, unit

ROPE, HORN = cr.PART_EXTRA + 7, cr.PART_EXTRA + 8


class Hound(Pup):
    ID = 'pet_hound'
    VARIANT = 'b'
    BOX = ((-0.62, -1.42, -0.02), (0.62, 1.32, 1.66))
    SCALE = 0.9
    TRIS = 3700
    SMOOTH = 7
    FOLD = 0.2
    DETAIL = {'Head': 1.75, 'Jaw': 1.6, 'EarL': 1.15, 'EarR': 1.15}
    EYE_DETAIL = 2.6
    FUR_ACROSS = (24.0, 66.0)
    FUR_ALONG = (4.0, 9.0)
    FUR_DEPTH = 0.0055
    H = V((0.0, 0.77, 1.17))
    SPINE = [(0, -0.38, 0.74), (0, -0.14, 0.75), (0, 0.1, 0.755), (0, 0.3, 0.76), (0, 0.46, 0.8), (0, 0.58, 0.95),
             (0, 0.67, 1.07)]
    TAIL = [(0, -0.57, 0.84), (0, -0.742, 0.883), (0, -0.886, 0.935), (0, -1.01, 1.0), (0, -1.105, 1.075),
            (0, -1.175, 1.16)]
    TAIL_R = [0.07, 0.06, 0.052, 0.05, 0.05, 0.024]
    LEGS = {
        'scap': (0.13, 0.36, 0.95), 'shoulder': (0.17, 0.44, 0.66), 'elbow': (0.175, 0.37, 0.44),
        'wrist': (0.17, 0.41, 0.15), 'fball': (0.17, 0.46, 0.05), 'ftoe': (0.17, 0.56, 0.035),
        'hip': (0.16, -0.4, 0.72), 'knee': (0.185, -0.25, 0.46), 'hock': (0.178, -0.5, 0.22),
        'hball': (0.175, -0.45, 0.05), 'htoe': (0.175, -0.36, 0.035),
    }
    LEG_R = {'arm': (0.1, 0.074), 'fore': (0.068, 0.051), 'wrist': (0.052, 0.056), 'thigh': (0.12, 0.076),
             'shin': (0.07, 0.046), 'hock': (0.045, 0.051)}
    PAWS = (0.074, 0.094, 0.052)
    BODY = dict(head=1.0)
    # the head
    EYE_R = 0.041
    EYE_AT = (0.096, 0.145, 0.03)
    GAZE = (0.26, 1.0, 0.0)  # (the lids' axis in Data/PetRigs)
    EYE_SINK = 0.02
    SOCKET = (0.047, 0.034, 0.0235)
    SOCKET_TURN = (24, -11)  # the outer corners hang
    NOSE = (0.0, 0.415, -0.035)
    NOSE_R = 0.05
    FLOP = None
    EYE_FLAT = 0.7  # the eyeball's and the shut lid's depth along the gaze (v3: shut, they bulged like balls)
    LASH = -0.36  # the lash line's lowest point down the shut lid (parts of the ball)
    IRIS = ('#B4702C', '#5A3012', '#1C0F08')
    IRIS_DEG = 72
    PUPIL = (0.38, 0.4)
    SCLERA = '#C9B49A'
    SKIP = (25, 26, 27, 28, 38, 40, 41, 43, 44, 45, 57, 63, 68, 69)  # locks that lie buried in the skin (wolf_qa's list)
    SINK = 0.014
    # an ear: a fold of leather from the side of the skull to the throat, widest near its end
    EAR = (((0.135, -0.055, 0.075), 0.055), ((0.198, -0.065, -0.02), 0.094), ((0.236, -0.085, -0.15), 0.116),
           ((0.256, -0.09, -0.27), 0.114), ((0.25, -0.075, -0.375), 0.066))
    EAR_THICK = 0.2

    buckle, cloth = WolfPup.buckle, SnowPup.cloth

    def __init__(self, variant=None):
        self.VARIANT = variant or self.VARIANT

    def extras(self):
        """The wolf's; the eyes and the shut lids flattened along the gaze (as the fox's), so a blink closes flush."""
        out = super().extras()
        for o, part, _, _ in out:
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

    def skin(self, pet, bone, part, w):
        """As the pup's, but the straps and the cloth never follow the ears that hang over them (v3: they lifted the yoke
        off the nape in a run)."""
        out = super().skin(pet, bone, part, w)
        names = [b.name for b in self.skeleton()]
        head = np.array([nm.startswith(('Ear', 'Head', 'Jaw', 'Lid')) for nm in names])
        limb = np.array([nm.startswith(self.LIMBS) for nm in names])
        co, gid = self.rest[0], self.rest[4]
        neck = np.nonzero((part == cr.PART_BODY) & (w[:, head | limb].sum(axis=1) < 0.15))[0]
        tree = KDTree(len(neck))
        for i in neck:
            tree.insert(Vector(co[i]), int(i))
        tree.balance()
        for i in np.nonzero((gid == -1) & np.isin(part, (LEATHER, CLOTH)) & (out[:, head].sum(axis=1) > 0))[0]:
            hits = tree.find_n(Vector(co[i]), 6)
            k = V([1 / (h[2] + 0.02) ** 2 for h in hits])
            m = sum(x * w[h[1]] for x, h in zip(k, hits))
            m[head | limb] = 0
            own = np.where(head, 0, out[i])
            m = 0.6 * m / m.sum() + 0.4 * (own / own.sum() if own.sum() > 0.3 else m / m.sum())
            m[np.argsort(-m)[4:]] = 0
            out[i] = m / m.sum()
        return out

    # ------------------------------------------------------------------------------------------------ the body

    def torso(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        F.add(E((0, 0.29, 0.715), (0.205, 0.27, 0.27), sdf.euler(rx=-8), tag='Chest'), k=0.06)
        F.add(E((0, 0.45, 0.755), (0.165, 0.15, 0.22), sdf.euler(rx=-20), tag='Chest'), k=0.07)
        F.add(E((0, 0.33, 0.545), (0.095, 0.21, 0.13), sdf.euler(rx=-6), tag='Chest'), k=0.08)  # the keel
        F.add(RC((0, 0.14, 0.735), (0, -0.2, 0.795), 0.212, 0.138, tag='Spine2'), k=0.09)
        F.add(RC((0, -0.03, 0.775), (0, -0.26, 0.79), 0.16, 0.148, tag='Spine1'), k=0.08)
        F.add(E((0, -0.39, 0.775), (0.175, 0.215, 0.195), sdf.euler(rx=12), tag='Hips'), k=0.08)
        F.add(RC((0, 0.42, 0.85), (0, 0.6, 1.02), 0.178, 0.148, tag='Neck1'), k=0.08)
        F.add(RC((0, 0.6, 1.02), (0, 0.69, 1.12), 0.148, 0.135, tag='Neck2'), k=0.07)
        F.add(RC((0, 0.62, 0.87), (0, 0.76, 0.985), 0.07, 0.055, tag='Neck2'), k=0.08)  # the dewlap

    def head(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        H = self.H
        nose = H + self.v(self.NOSE)
        F.add(E(H + V((0, -0.01, 0.01)), (0.158, 0.185, 0.15), tag='Head'), k=0.05)
        F.add(E(H + V((0, -0.09, 0.075)), (0.105, 0.125, 0.095), tag='Head'), k=0.06)  # the peak of the skull
        side(lambda s: F.add(E(H + V((s * 0.092, 0.035, -0.07)), (0.08, 0.115, 0.085), tag='Head'), k=0.05))
        # the muzzle: deep and square, a straight bridge under a clear stop
        F.add(RC(H + V((0, 0.13, -0.05)), nose + V((0, -0.065, -0.03)), 0.094, 0.073, tag='Head'), k=0.05)
        F.add(E(nose + V((0, -0.14, 0.015)), (0.048, 0.14, 0.04), sdf.euler(rx=-6), tag='Head'), k=0.035)
        # the flews: they hang past the jaw, deepest behind
        for s in (-1, 1):
            F.add(E(H + V((s * 0.062, 0.3, -0.13)), (0.044, 0.092, 0.085), sdf.euler(rx=-10) @ sdf.euler(rz=s * 8), tag='Head'), k=0.035)
            F.add(E(H + V((s * 0.082, 0.19, -0.155)), (0.038, 0.085, 0.09), sdf.euler(rx=-16) @ sdf.euler(rz=s * 10), tag='Head'), k=0.035)
        F.add(E(nose, (self.NOSE_R, self.NOSE_R * 0.74, self.NOSE_R * 0.72), tag='Head'), k=0.014)
        F.add(RC(H + V((0, 0.06, -0.14)), H + V((0, 0.33, -0.165)), 0.072, 0.042, tag='Jaw'), k=0.02)
        # a worried brow: ridges rising to the middle
        side(lambda s: F.add(E(H + V((s * 0.074, 0.125, 0.09)), (0.052, 0.04, 0.02),
                               sdf.euler(rx=-20) @ sdf.euler(ry=s * 20) @ sdf.euler(rz=-s * 20), tag='Head'), k=0.025))
        side(lambda s: F.add(E(self.eye_centre(s) + V((s * 0.012, -0.012, 0.034)), (0.047, 0.032, 0.015),
                               sdf.euler(rx=-16) @ sdf.euler(ry=s * 15) @ sdf.euler(rz=-s * 24), tag='Head'), k=0.022))
        for s in (-1, 1):
            F.cut(sdf.sphere(nose + V((s * 0.023, 0.03, 0.003)), 0.013), k=0.006)
        F.cut(RC(nose + V((0, 0.036, -0.02)), nose + V((0, 0.0, -0.1)), 0.006, 0.006), k=0.01)

    def mouth(self, s):
        H = self.H
        return H + V((s * 0.098, 0.125, -0.19)), H + V((s * 0.1, 0.13, -0.195))

    def ear_points(self, s):
        return self.H + self.v(self.EAR[0][0], s), self.H + self.v(self.EAR[-1][0], s)

    def ear_normal(self, s):
        return unit((s * 1.0, 0.18, 0.1))

    def ear(self, F, s):
        name = 'Ear' + ('L' if s < 0 else 'R')
        n = self.ear_normal(s)
        pts = [(self.H + self.v(p, s), r) for p, r in self.EAR]
        for i, ((a, ra), (b, rb)) in enumerate(zip(pts[:-1], pts[1:])):
            m = unit(n + V((0, 0, 0.5 if i == 0 else 0)))
            m = unit(m - unit(b - a) * (m @ unit(b - a)))
            F.add(sdf.flat(sdf.round_cone(a, b, ra, rb, tag=name), (a + b) / 2, m, self.EAR_THICK * (1.7 if i == 0 else 1)), k=0.03)
        # the front edge rolls in on itself
        q = [pts[i][0] + V((s * 0.006, pts[i][1] * 0.8, 0)) for i in (1, 2, 3)]
        for a, b in zip(q[:-1], q[1:]):
            F.add(sdf.round_cone(a, b, 0.021, 0.021, tag=name), k=0.02)

    # -------------------------------------------------------------------------------------------------- the coat

    HANG = 62  # where the rope and the horn hang: degrees from the top of the back
    AT = 0.02  # and how far along it

    def under(self, y, a):
        """Whether the harness lies on the trunk at (y, degrees from the top): no tuft there."""
        a = abs(a)
        return -0.16 < y < 0.36 and a < 115 or 0.0 < y < 0.3 or y >= 0.36 and a < 30

    def coat(self):
        """Short hair, so few tufts, all where a hound has them: the hackles, the saddle's ragged hem, the breeches, the
        throat, the elbows and the feather of the stern."""
        sp = [V(p) for p in self.SPINE]
        nx = unit(sp[6] - sp[4])
        self.hem = set()

        def trunk(y, a, ln, w, lift, seed, black=True, flow=None, wisps=0.45, thick=0.32):
            if self.under(y, a):
                return
            r, first = math.radians(a), self.gid + 1
            z = np.interp(y, [p[1] for p in sp], [p[2] for p in sp]) + 0.02
            d = V((math.sin(r), -0.35 if y < -0.44 else 0, math.cos(r)))
            self.fluff((0, y, z), d, flow or (0.2 * math.sin(r), -1, -0.35 * abs(a) / 90), ln, w, lift, seed=seed, wisps=wisps, thick=thick)
            if black:
                self.hem |= set(range(first, self.gid + 1))

        def flow(a, r):
            return -nx + V((0, 0, -0.35 * (1 - math.cos(math.radians(a)))))
        self.ring(sp[5] + (sp[6] - sp[5]) * 0.3, nx, 5, 0.12, 0.09, flow, 0.22, 9, arc=(100, 260))
        for i, (y, a, ln) in enumerate(((-0.17, 8, 0.2), (-0.2, -24, 0.18), (-0.24, 30, 0.18), (-0.29, -6, 0.2), (-0.33, 44, 0.17),
                                        (-0.33, -42, 0.17), (-0.39, 16, 0.18), (-0.4, -20, 0.17), (-0.46, 0, 0.15), (-0.45, 52, 0.15), (-0.45, -52, 0.15))):
            trunk(y, a, ln, 0.12, 0.13, 120 + i)
        for s in (-1, 1):  # the saddle's hem over the loin and the haunch
            for i, (y, a, ln) in enumerate(((-0.17, 70, 0.17), (-0.18, 100, 0.13), (-0.235, 88, 0.16), (-0.29, 72, 0.17), (-0.35, 84, 0.16), (-0.42, 76, 0.15))):
                trunk(y, s * a, ln, 0.115, 0.13, 140 + i, flow=(0.05 * s, -0.8, -0.75))
            j = self.leg(s)
            for q_, k, b in ((j['fball'], 1.0, 'Paw'), (j['hball'], 0.94, 'Foot')):
                w, l, h = (x * k for x in self.PAWS)
                for dx in (-0.52, -0.18, 0.18, 0.52):
                    self.claw(q_ + V((dx * w, l * (0.98 - abs(dx) * 0.5) + h * 0.44, -h * 0.36)), b, s)
            for i, (dy, dz, ln) in enumerate(((-0.02, 0.2, 0.12), (0.04, 0.12, 0.12), (-0.07, 0.09, 0.16), (0.03, 0.02, 0.14))):
                first = self.gid + 1
                self.fluff(j['shoulder'] + V((-s * 0.08, dy, dz)), (s, 0, 0.05), (0, -0.8, -1), ln, 0.115 if i > 1 else 0.085, 0.06, seed=50 + i, wisps=0.3)
                if i < 1:
                    self.hem |= set(range(first, self.gid + 1))
            self.lock(self.surface(j['elbow'] + V((0, 0, 0.06)), (s * 0.3, -1, 0)), (0, -0.7, -1), 0.13, 0.075, 0.3, wisps=0)
            for i, (dz, ln) in enumerate(((0.0, 0.17), (-0.09, 0.16), (-0.17, 0.12))):  # breeches
                self.fluff(j['hip'] + V((s * 0.02, -0.02 + 0.03 * i, dz)), (s * 0.4, -1, 0), (s * 0.15, -0.7, -1), ln, 0.105, 0.2,
                           seed=90 + i, wisps=0.4)
        for i, x in enumerate((-0.05, 0.045)):  # the breast under the plate
            self.fluff((x, 0.36, 0.5), (x * 2, 1, -0.3), (x * 2, -0.6, -1), 0.13, 0.09, 0.25, seed=70 + i, wisps=0.5)
        # the stern: tight hair, its underside feathered
        tl = self.tail()
        for i, (at, n, ln, w, lift) in enumerate(((0.35, 5, 0.15, 0.09, 0.14), (1.15, 6, 0.16, 0.085, 0.18), (2.0, 6, 0.16, 0.08, 0.2),
                                                  (2.75, 7, 0.19, 0.105, 0.3), (3.45, 7, 0.2, 0.11, 0.2), (4.1, 6, 0.2, 0.105, 0.0), (4.6, 4, 0.17, 0.085, -0.25))):
            k = min(int(at), 4)
            d = unit(tl[k + 1] - tl[k])
            self.ring(tl[k] + (tl[k + 1] - tl[k]) * (at - k), d, n, ln, w, lambda a, r, d=d: d, lift, 100 + i, jitter=0.25,
                      scale=lambda a: 1 + 0.35 * max(-math.cos(math.radians(a)), 0))

    # -------------------------------------------------------------------------------------------------- the gear

    def belt(self, name, pts, widths, off, thick, across=None):
        """A strap whose every point across lies on the skin (Pup.cloth in leather)."""
        out = self.cloth(name, pts, widths, thick, off)
        o, _, b, e = self.parts[-1]
        self.parts[-1] = (o, LEATHER, b, e)
        return out

    def hoop_strap(self, base, axis, width, off, thick, count=20, arc=(-180, 180), belly=0.0, part=LEATHER, side_=(78, 118)):
        """A strap round `axis`: closed when the arc is the whole circle; `belly`: how much further off it runs below
        (the sit folds the belly into it)."""
        ax = unit(axis)
        top = unit(UP - ax * (UP @ ax))
        pts, nrm = [], []
        for q in np.linspace(*arc, count):
            r = math.radians(q)
            p = self.surface(base, top * math.cos(r) + V((1.0, 0, 0)) * math.sin(r))
            n = self.normal(p)
            pts.append(p + n * (off + belly * tx.smooth(*side_, np.array([abs(q)]))[0]))
            nrm.append(n)
        self.band('strap', pts, nrm, [width] * len(pts), thick, part)
        return pts, nrm

    BELLY = 0.042

    def hang(self, s):
        return self.HANG if self.VARIANT == 'b' else (6 if s > 0 else 84)

    def frame(self, s):
        """Where a thing hangs on the ribs: the point of the skin, back-to-front, up along the ribs, out."""
        r = math.radians(self.hang(s))
        c = self.surface((0, self.AT, 0.76), (s * math.sin(r), 0, math.cos(r)))
        n = unit(V((s * math.sin(r), -0.12, math.cos(r) + 0.05)))
        a = unit(V((0, 1.0, 0)) - n * n[1])
        return c, a, np.cross(n, a) * s, n

    def coil(self, s, R=0.192, r=0.028):
        """A hank of hemp rope: four rounds bound at the top, a knotted end hanging loose."""
        g = self.rigid()
        c, a, u, n = self.frame(s)
        c = c + n * 0.03 - u * 0.035
        rng = np.random.default_rng(6)
        seg = 13
        for i, (dr, dn) in enumerate(((0.0, 0.0), (-0.043, 0.006), (-0.012, 0.043), (-0.05, 0.05))):
            ph = rng.uniform(0, 6.28)
            pts = []
            for k in range(seg):
                q = 2 * math.pi * (k + 0.5 * (i % 2)) / seg
                e = R + dr + 0.007 * math.sin(2 * q + ph)
                # the rounds gather under the binding
                tight = max(math.sin(q), 0) ** 6
                e = e * (1 - tight) + (R - 0.024 + dr * 0.35) * tight
                pts.append(c + a * math.cos(q) * e * 1.02 + u * math.sin(q) * e + n * (dn * (1 - 0.3 * tight) + 0.006 * math.sin(3 * q + ph)))
            self.tube('rope', pts, [r] * seg, ROPE, sides=5, closed=True, ups=[n] * seg, gid=g)
        top = c + u * (R - 0.024) + n * 0.02
        self.tube('binding', [top - a * 0.062, top - a * 0.05, top + a * 0.05, top + a * 0.062], [0.045, 0.06, 0.06, 0.045], ROPE, sides=8,
                  ups=[n] * 4, gid=g, caps=True, flat_=0.92)
        o = self.parts[-1][0]
        o.data.attributes['rnd'].data.foreach_set('value', np.full(len(o.data.vertices), 2.0, dtype=np.float32))
        # the end: out from under the binding, across the hank, a knot, a frayed tuft
        p0 = top + n * 0.05 - a * 0.03
        path = [p0, p0 - u * 0.1 + n * 0.035 - a * 0.04, p0 - u * 0.25 + n * 0.03 - a * 0.07, p0 - u * 0.335 - n * 0.0 - a * 0.075, p0 - u * 0.4 - n * 0.03 - a * 0.07]
        self.tube('end', path, [r * 0.9] * 5, ROPE, sides=5, ups=[n] * 5, gid=g, caps=True)
        e = path[-1]
        d = unit(path[-1] - path[-2])
        self.tube('knot', [e - d * 0.03, e - d * 0.012, e + d * 0.02, e + d * 0.04], [0.024, 0.044, 0.042, 0.022], ROPE, sides=6, ups=[n] * 4, gid=g, caps=True)
        for k in range(4):
            q = 2 * math.pi * k / 4 + 0.4
            x = a * math.cos(q) + n * math.sin(q)
            b = e + d * 0.03 + x * 0.012
            t = unit(d + x * 0.4) * 0.07
            self.put('fray', [b + a * 0.011, b - a * 0.011, b + n * 0.011, b + t], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)], ROPE, gid=g,
                     rnd=[3.0] * 4, out=lambda z, m=b + t * 0.3: z - m)
        return c, a, u, n, g

    def horn(self, s):
        """A cow's horn with brass at the mouthpiece, the middle and the bell; the bell opens up and back,
        tilted off the flank."""
        g = self.rigid()
        c, a, u, n = self.frame(s)
        N = 11
        ts = np.linspace(0, 1, N)
        rad = lambda t: 0.021 + 0.043 * t + 0.072 * t ** 2.4  # noqa: E731
        path = []
        for t in ts:
            y = 0.27 - 0.65 * t + 0.03 * t * t
            z = 0.075 - 0.33 * math.sin(math.pi * (0.08 + 0.72 * t)) + 0.3 * t ** 2
            path.append(c + a * y + u * z + n * (rad(t) + 0.012 + 0.03 * t + 0.1 * t ** 2.5))
        sides = 9
        rows, gu, gv, rnd, ctr = [], [], [], [], []

        def row(p, d, r, t, flag):
            up = unit(n - d * (n @ d))
            w = np.cross(d, up)
            for k in range(sides):
                q = 2 * math.pi * k / sides
                rows.append(p + (up * math.cos(q) + w * math.sin(q)) * r)
                gu.append(t)
                gv.append(k / sides)
                rnd.append(flag)
            ctr.append(p)
        dirs = [unit(path[min(i + 1, N - 1)] - path[max(i - 1, 0)]) for i in range(N)]
        for i, t in enumerate(ts):
            row(path[i], dirs[i], rad(t), t, 0.0)
        e, d = path[-1], dirs[-1]
        row(e + d * 0.004, d, rad(1) * 0.84, 1.0, 1.0)  # the lip, then the dark of the bell
        row(e - d * 0.06, d, rad(1) * 0.55, 1.0, 2.0)
        rows.append(e - d * 0.075)
        gu.append(1.0)
        gv.append(0)
        rnd.append(2.0)
        m = N + 2
        fs = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(m - 1) for k in range(sides)]
        fs += [((m - 1) * sides + k, (m - 1) * sides + (k + 1) % sides, m * sides) for k in range(sides)]
        fs.append(tuple(range(sides)))
        V_ = [V(p) for p in rows]
        fixed = []
        for f in fs:  # outward on the outside, towards the mouth inside
            p = [V_[i] for i in f]
            q = np.cross(p[1] - p[0], p[2] - p[0])
            m_ = sum(p) / len(p)
            i = min(range(N), key=lambda k: np.linalg.norm(path[k] - m_))
            want = m_ - path[i] - dirs[i] * ((m_ - path[i]) @ dirs[i])
            if min(rnd[k] for k in f) >= 1.0:
                want = d * 1.0 - want
            elif max(rnd[k] for k in f) >= 1.0:
                want = d
            elif len(f) > 4:
                want = -dirs[0]
            fixed.append(f if q @ want >= 0 else f[::-1])
        self.put('horn', rows, fixed, HORN, gid=g, gu=gu, gv=gv, rnd=rnd)
        # brass: the mouthpiece, a middle ring, the bell's rim
        at = lambda t: V([np.interp(t, ts, [p[k] for p in path]) for k in range(3)])  # noqa: E731
        q0, d0 = path[0], dirs[0]
        self.tube('mouthpiece', [q0 - d0 * 0.055, q0 - d0 * 0.045, q0 - d0 * 0.015, q0 + d0 * 0.03], [0.027, 0.03, 0.017, 0.024], METAL, sides=7, ups=[n] * 4, gid=g, caps=True)
        for t, h in ((0.44, 0.024), (0.965, 0.024)):
            p, dd = at(t), unit(at(min(t + 0.04, 1)) - at(t - 0.04))
            self.tube('rim', [p - dd * h, p - dd * h * 0.7, p + dd * h * 0.7, p + dd * h], [rad(t - 0.03) + 0.002, rad(t - 0.02) + 0.01, rad(t + 0.02) + 0.01, rad(t + 0.03) + 0.002], METAL,
                      sides=9, ups=[n] * 4, gid=g)
        return at, rad, u, n, g

    def hanger(self, y, s, over, width=0.045, along=None):
        """A short strap from the back strap down over a thing: `over` = its outer points and their normals."""
        pts, nrm = [], []
        for q in (10, 30):
            r = math.radians(q)
            p = self.surface((0, y, 0.76), (s * math.sin(r), 0, math.cos(r)))
            m = self.normal(p)
            pts.append(p + m * 0.03)
            nrm.append(m)
        for p, m in over:
            pts.append(p)
            nrm.append(m)
        across = None
        if along is not None:  # square to the thing it holds
            along = along if along @ np.cross(pts[1] - pts[0], nrm[0]) > 0 else -along
            across = [unit(np.cross(pts[1] - pts[0], nrm[0])), unit(np.cross(pts[1] - pts[0], nrm[1]) + along)] + [along] * len(over)
        self.band('hanger', pts, nrm, [width] * len(pts), 0.011, LEATHER, back=True, across=across)

    def gear(self):
        sp = [V(p) for p in self.SPINE]
        self.tags = []
        y0 = self.AT
        # the girth behind the elbows, a second strap before the loin, the yoke round the neck's root
        self.hoop_strap((0, y0 + 0.075, 0.73), (0, 1, 0), 0.08, 0.012, 0.016, 19, belly=self.BELLY)
        self.hoop_strap((0, y0 - 0.095, 0.76), (0, 1, 0), 0.06, 0.012, 0.014, 17, belly=self.BELLY)
        nx = unit(sp[5] - sp[4])
        neck, tilt = sp[4] + V((0, 0.0, 0.045)), unit(nx + V((0, 0.35, 0)))
        self.hoop_strap(neck + tilt * 0.035, tilt, 0.185, 0.0, 0.014, 17, arc=(-125, 125), part=CLOTH)
        # the neckerchief's corner lies down the withers under the strap
        self.cloth('corner', [((0, y, 0.78), (0, 0, 1)) for y in (0.5, 0.42, 0.34, 0.26, 0.19, 0.13)], [0.36, 0.36, 0.3, 0.215, 0.12, 0.02], 0.012, 0.004)
        self.hoop_strap(neck, tilt, 0.085, 0.012, 0.02, 21, belly=0.003, side_=(35, 75))
        # the back: a pad under the rope and the horn, then the strap to the yoke
        pts = [((0, y, 0.77), (0, 0, 1)) for y in np.linspace(0.44, y0 - 0.15, 6)]
        self.belt('spine', pts, [0.06, 0.07, 0.075, 0.08, 0.09, 0.08], 0.014, 0.016)
        for s in (-1, 1):
            r = [math.radians(q) for q in (9, 32, 55, 77, 95)]
            self.belt('pad', [((0, y0, 0.76), (s * math.sin(q), 0, math.cos(q))) for q in r], [0.25, 0.32, 0.34, 0.3, 0.2], 0.003, 0.018)
        # the breastplate: a shield of boiled leather from the yoke to between the legs, a strap on to the girth
        pts = [((0, 0.42, 0.8), (0, 1, 0.3)), ((0, 0.4, 0.75), (0, 1, 0.05)), ((0, 0.38, 0.69), (0, 1, -0.05)), ((0, 0.36, 0.62), (0, 1, -0.15)),
               ((0, 0.34, 0.56), (0, 1, -0.35)), ((0, 0.32, 0.52), (0, 1, -0.75))]
        _, front, fn = self.belt('plate', pts, [0.2, 0.27, 0.29, 0.25, 0.17, 0.075], 0.021, 0.024)
        pts = [((0, y, 0.56), (0, 0, -1)) for y in (0.37, 0.31, 0.24, y0 + 0.085)]
        self.belt('keel', pts, [0.07, 0.065, 0.065, 0.065], [0.012, 0.02, 0.03, 0.012 + self.BELLY], 0.014)
        # brass: the tag on its ring, rivets at the plate's shoulders, a buckle on the back
        p, m = front[1] + fn[1] * 0.056, fn[1]
        v = unit(front[1] - front[3])
        self.hoop(p + v * 0.018 + m * 0.004, unit(np.cross(m, v)), 0.027, 0.0085, -2, seg=8)
        self.tag(p - v * 0.07 + m * 0.012, m, v, 0.072)
        for s in (-1, 1):
            q = self.surface((s * 0.06, 0.4, 0.74), (s * 0.55, 1, 0.12))
            self.stud(q + self.normal(q) * 0.034, self.normal(q), 0.018)
        q = self.surface((0, 0.31, 0.77), UP)
        self.buckle(q + self.normal(q) * 0.044, self.normal(q), (0, 1, 0), 0.05, 0.04, 0.0095, self.rigid())
        # the two things of its job
        c, a, u, n, _ = self.coil(1)
        t = c + u * 0.154
        self.hanger(y0 + 0.0, 1, ((t + u * 0.055 + n * 0.02, u + n * 0.6), (t + n * 0.092, n + u * 0.3), (t - u * 0.075 + n * 0.05, n - u)), 0.052)
        at, rad, u, n, _ = self.horn(-1)
        for t, w in ((0.22, 0.036), (0.7, 0.042)):
            p, r, d = at(t), rad(t) + 0.009, unit(at(t + 0.05) - at(t - 0.05))
            x = unit(u - d * (u @ d))
            z = unit(np.cross(d, x))
            z = z if z @ n > 0 else -z
            loop = [x * math.sin(q) + z * math.cos(q) for q in np.radians((112, 72, 30, -12, -54, -100))]
            self.hanger(p[1] + 0.02, -1, [(p + q * r, q) for q in loop], w, d)

    def tag(self, p, n, up, r):
        """The brass tag: a coin with a raised rim, a paw cut into it."""
        n = unit(n)
        w = unit(up - n * (up @ n))
        u = np.cross(w, n)
        k = 12
        vs, gv = [], []
        for rr, h, g in ((1.0, -0.12, 0.0), (0.97, 0.14, 0.6), (0.8, 0.14, 0.6), (0.76, 0.04, 0.1)):
            for i in range(k):
                q = 2 * math.pi * i / k
                vs.append(p + (u * math.cos(q) + w * math.sin(q)) * r * rr + n * r * h)
                gv.append(g)
        fs = [(q * k + i, q * k + (i + 1) % k, (q + 1) * k + (i + 1) % k, (q + 1) * k + i) for q in range(3) for i in range(k)]
        fs += [tuple(range(3 * k, 4 * k)), tuple(range(k))]
        self.tags.append((p, u, w, n, r))
        self.put('tag', vs, fs, METAL, gv=gv, gid=-2, smooth=False, out=lambda q: (n * 1.0 if (q - p) @ n > -r * 0.1 else -n) * 0.02 + (q - p))

    # --------------------------------------------------------------------------------------------------- paint

    BLACK = '#28211F'
    RIDGE = '#1B1719'
    TAN = '#B2682C'
    LIGHT = '#CB8842'  # the legs, the brows, under the tail
    PALE = '#E6CFA4'  # the breast, the toes, the tip of the stern
    EARS = '#7A3318'
    EAR_DARK = '#3C1D14'
    INNER = '#B98468'
    TIP_BLACK = '#6E5A4C'
    TIP_TAN = '#E9B878'
    LINE = '#1A100D'
    SHADE = '#6E4C4A'
    HIDE = ('#6B432A', '#B98654', '#E8D3A2', '#2E1A10')  # leather, worn, thread, dark
    MADDER = ('#8E2B22', '#B4483A', '#5C1916')  # the cloth, faded, its hem
    BRASS_COL = ('#7A5320', '#E9BE62', '#FFF0BC', '#3A2712')

    def paint(self, ctx):
        P, N, h = ctx.P, ctx.N, tx.hexc
        n1 = tx.fbm(P, 4.0, 3)
        n2 = tx.fbm(P, 17.0, 2, seed=5)
        hm = self.head_mask(ctx)
        cl = self.clump * (1 - 0.6 * hm)
        locks = ctx.part == LOCK
        furry = locks | (ctx.part == cr.PART_BODY)
        jag = 0.045 * cl + 0.02 * n2
        y = P[:, 1]
        sp = V(self.SPINE)
        ears = ctx.w('EarL', 'EarR')
        rise = P[:, 2] - np.interp(y, sp[:, 1], sp[:, 2])
        col = np.tile(h(self.TAN), (ctx.n, 1))
        # the legs lighten down to pale toes
        col = tx.mix(col, h(self.LIGHT), tx.smooth(0.5, 0.25, P[:, 2] + jag) * 0.8 * (1 - hm))
        toes = ctx.w('PawL', 'PawR', 'FootL', 'FootR')
        col = tx.mix(col, h(self.PALE), toes * tx.smooth(0.085, 0.05, P[:, 2] + 0.5 * jag) * 0.8)
        for s in (-1, 1):
            for at, k in ((self.leg(s)['fball'], 1.0), (self.leg(s)['hball'], 0.94)):
                w, l, _ = (x * k for x in self.PAWS)
                r = P - at
                for dx in (-0.35, 0.0, 0.35):
                    ln = tx.smooth(0.008, 0.002, np.abs(r[:, 0] - dx * w)) * tx.smooth(l * 0.55, l * 0.85, r[:, 1]) \
                        * (np.abs(r[:, 1]) < 0.3) * (np.abs(r[:, 0]) < w) * tx.smooth(-0.2, 0.2, N[:, 2] + N[:, 1])
                    col = tx.mix(col, h(self.LINE), ln * toes * 0.7)
        # the saddle: over the back and the nape, down the flanks, a tongue down the thigh and the shoulder
        low = np.interp(y, [-0.7, -0.5, -0.36, -0.2, 0.0, 0.2, 0.36, 0.5, 0.62, 0.75], [0.8, 0.7, 0.62, 0.7, 0.62, 0.62, 0.76, 0.93, 1.06, 1.22])
        limbs = ctx.group('Fore') + ctx.group('Shin') + ctx.group('Wrist') + ctx.group('Hock') + toes
        sad = tx.smooth(-0.022, 0.022, P[:, 2] - low + 1.3 * jag) * (1 - np.clip(hm + ears + limbs, 0, 1))
        sad = np.where(np.isin(np.round(ctx.f['gid']), list(self.hem)) & locks, 1.0, sad)
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        sad = np.where(tail > 0.5, tx.smooth(-0.35, 0.05, N[:, 2] + 0.5 * cl) * tx.smooth(0.8, 0.7, ts + jag), sad)
        col = tx.mix(col, h(self.BLACK), sad)
        col = tx.mix(col, h(self.RIDGE), sad * tx.smooth(0.1, 0.2, rise + jag) * 0.7)
        tip = tail * tx.smooth(0.58, 0.63, ts + 1.1 * jag)
        col = tx.mix(col, h(self.PALE), tip)
        breast = tx.smooth(0.42, 0.5, y + 0.8 * jag) * tx.smooth(0.12, 0.08, np.abs(P[:, 0]) + jag) * tx.smooth(-0.02, -0.08, rise + 0.5 * jag) * (1 - hm)
        belly = tx.smooth(-0.1, -0.17, rise + 0.8 * jag) * tx.smooth(0.11, 0.07, np.abs(P[:, 0]) + 0.8 * jag) * (y < 0.4) * (1 - limbs)
        pale = np.maximum(breast, belly * 0.75) * (1 - sad)
        col = tx.mix(col, h(self.PALE), pale * 0.85)
        hd = hm * (~locks)
        fuzz = 0.022 * cl + 0.012 * ctx.furh + 0.008 * n2
        col = self.face(ctx, col, hm, fuzz)
        for s in (-1, 1):
            we = ctx.w('Ear' + ('L' if s < 0 else 'R')) * (~locks)
            a, b = self.ear_points(s)
            te = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1.2)
            out = N @ self.ear_normal(s)
            c = tx.mix(np.tile(h(self.EARS), (ctx.n, 1)) * (1 + 0.16 * n1)[:, None], h(self.EAR_DARK), tx.smooth(0.55, 1.05, te + 0.05 * n2) * 0.75)
            rim = tx.smooth(0.72, 0.25, np.abs(out))
            c = tx.mix(c, h(self.EAR_DARK), rim * 0.65)
            c = tx.mix(c, h(self.TAN), tx.smooth(0.18, 0.0, te + 0.03 * n2) * 0.8)
            c = tx.mix(c, h(self.INNER), tx.smooth(-0.35, -0.75, out) * 0.6)
            q = np.stack([(P[:, 1] * 0.94 + P[:, 2] * 0.34) * 27 + 1.5 * n1, (P[:, 2] * 0.94 - P[:, 1] * 0.34) * 6 + n1, P[:, 0] * 9 + s * 5], axis=1)
            vein = 0.8 * tx.fbm(q, 1.0, 3)  # soft folds down the leather of the ear
            c = c * (1 + 0.22 * np.clip(vein, -0.8, 0.8))[:, None]
            col = tx.mix(col, c, np.clip(we * 1.6 - 0.3, 0, 1))
        fr = tx.bone_frames(ctx.bones)[ctx.names.index('Head')]
        hs = tx.strands(P, fr, 44.0, 12.0) + 0.5 * tx.strands(P, fr, 90.0, 20.0, seed=4)
        rel = P - self.H
        ny = self.NOSE[1]
        col = col * (1 + 0.1 * np.clip(hs * 1.6, -1, 0.7) * hd * tx.smooth(ny - 0.02, ny - 0.08, rel[:, 1]))[:, None]
        # a short glossy coat: painted clumps, a sheen on the black
        col[furry] = (col * (1 + 0.13 * np.clip(cl * 1.8, -1, 0.7) + 0.07 * n1 + (0.15 - 0.03 * hd) * ctx.furh)[:, None])[furry]
        gloss = sad * tx.smooth(0.35, 0.8, N[:, 2] + 0.35 * cl) * tx.smooth(-0.1, 0.4, ctx.furh)
        col[furry] = tx.mix(col, h('#5B5560'), gloss * 0.42)[furry]
        lk, rnd = ctx.f['lk'], ctx.f['rnd']
        own = np.modf(rnd * 7.31)[0]
        root = tx.mix(col * 0.88, col * 1.04, tx.smooth(0.0, 0.5, lk))
        lit = np.clip(tx.smooth(0.35 + 0.3 * own, 1.05, lk + 0.22 * self.strand), 0, 1) * (0.6 + 0.5 * rnd)
        tipc = tx.mix(np.tile(h(self.TIP_TAN), (ctx.n, 1)), h(self.TIP_BLACK), sad)
        lockc = tx.mix(root, tipc, lit * np.where(sad > 0.5, 0.42, 0.34) * (1 - np.maximum(pale, tip)))
        lockc = lockc * (1 + tx.smooth(0.05, 0.5, lk) * (0.16 * (rnd - 0.5) + 0.2 * np.clip(self.strand * 1.5, -1, 0.6)))[:, None]
        col = np.where(locks[:, None], lockc, col)
        shade = h(self.SHADE)
        ao = np.where(ctx.part == cr.PART_BODY, 0.55 + 0.45 * ctx.ao, 1.0) * (0.45 + 0.55 * tx.smooth(0.0, 0.8, ctx.f['vao']))
        ao = np.where((ctx.part == cr.PART_EYE) | (ctx.part == cr.PART_LID), 1.0, ao)
        ao = np.where(locks, ao + (1 - ao) * 0.3, ao)
        cav = np.where(ctx.part == cr.PART_BODY, 0.8 + 0.2 * ctx.cav, 1.0)
        col = col * (shade + (1 - shade) * ao[:, None]) * cav[:, None]
        col = col * (0.94 + 0.1 * np.clip(N[:, 2], -0.4, 1))[:, None]
        lidm = ctx.part == cr.PART_LID
        self.lids(ctx, col, lidm)
        self.paint_gear(ctx, col, ao)
        col[ctx.part == CLAW] = h(self.LINE) * 1.3
        col = self.eyes(ctx, col)
        return np.clip(col, 0, 1)

    def lids(self, ctx, col, lidm):
        """The lids painted as they lie shut (as the cat's): the face's tan, a crease over the ball, a dark lash line
        sagging along the lower edge."""
        h = tx.hexc
        for s in (-1, 1):
            m = lidm & (np.sign(ctx.P[:, 0]) == s)
            g = self.gaze(s)
            sd = unit(np.cross(g, UP))
            up = np.cross(sd, g)
            v = (ctx.P[m] - self.eyeball(s)) @ (np.stack([sd, g, up], axis=1) @ sdf.euler(rx=125.0)) / (self.EYE_R * 1.1)
            x, z = v[:, 0] * s, v[:, 2]  # x: + toward the ear; z: up the shut lid
            c = np.tile(h('#7C4220'), (len(v), 1)) * (1 + 0.12 * tx.fbm(v * 3.0 + 7 * s, 1.0, 2, seed=9))[:, None]
            c = tx.mix(c, h('#A0602F'), tx.smooth(0.3, 0.0, np.abs(z - 0.02 + 0.1 * x * x)) * 0.35)
            c = tx.mix(c, h(self.LINE), tx.smooth(0.3, 0.6, z + 0.15 * x * x) * 0.8)
            low = z - (self.LASH + 0.24 * x * x - 0.1 * x)
            c = tx.mix(c, h(self.LINE), tx.smooth(0.3, 0.08, low) * 0.4)
            c = tx.mix(c, h(self.LINE), tx.smooth(0.17, 0.1, np.abs(low)))
            c = tx.mix(c, h(self.LINE), tx.smooth(0.0, -0.1, low) * 0.55)
            c = tx.mix(c, h(self.LINE), tx.smooth(-0.72, -0.8, z))  # its edge, seen while it falls
            col[m] = c

    def face(self, ctx, col, hd, fuzz):
        P, N, h = ctx.P, ctx.N, tx.hexc
        rel = P - self.H
        ax = np.abs(rel[:, 0])
        col = tx.mix(col, h(self.TAN), hd)
        # the skull and the bridge darker, the cheeks and the brows' pips lighter
        cap = tx.smooth(0.07, 0.13, rel[:, 2] + fuzz) * tx.smooth(0.13, 0.02, rel[:, 1])
        col = tx.mix(col, h('#96531F'), hd * cap * 0.7)
        bridge = tx.smooth(0.05, 0.02, ax + 0.4 * fuzz) * tx.smooth(0.1, 0.2, rel[:, 1]) * tx.smooth(0.2, 0.6, N[:, 2])
        col = tx.mix(col, h('#6B3518'), hd * bridge * 0.65)
        flew = tx.smooth(-0.03, -0.09, rel[:, 2] + fuzz) * tx.smooth(0.02, 0.14, rel[:, 1] + fuzz)
        col = tx.mix(col, h(self.LIGHT), hd * flew * 0.8)
        for s in (-1, 1):
            c = self.eye_centre(s)
            spot = np.linalg.norm((P - c - V((-s * 0.026, 0.0, 0.064))) * V((1, 0.7, 1.5)), axis=1)
            col = tx.mix(col, h('#E0A45C'), tx.smooth(0.032, 0.016, spot + 0.3 * fuzz) * hd * 0.75)
        # furrows of the forehead, drawn over the brows
        for k, (z0, bend) in enumerate(((0.112, 0.9), (0.135, 0.75))):
            zc = z0 + bend * 0.03 - ax * bend * 0.7
            col = tx.mix(col, col * 0.55, tx.smooth(0.006, 0.0015, np.abs(rel[:, 2] - zc + 0.2 * fuzz)) * tx.smooth(0.085, 0.05, ax) * tx.smooth(0.06, 0.1, rel[:, 1]) * hd * 0.6)
        # whisker dots on the flews
        dots = tx.vnoise(P * 95) > 0.62
        on = dots & (rel[:, 1] > 0.2) & (rel[:, 1] < 0.37) & (rel[:, 2] < -0.07) & (rel[:, 2] > -0.17) & (ax > 0.06) & (hd > 0.5)
        col[on] = col[on] * 0.66
        col = self.face_lines(ctx, col, hd, line=self.LINE, nose='#17110F', rims=0.9, mouth_w=0.004)
        # the red of the drooping lower lid
        for s in (-1, 1):
            r = P - self.eyeball(s)
            d = np.linalg.norm(r, axis=1)
            haw = tx.smooth(1.34, 1.2, d / self.EYE_R) * tx.smooth(-0.35, -0.6, r[:, 2] / np.maximum(d, 1e-6)) * tx.smooth(0.2, 0.5, r[:, 1] / np.maximum(d, 1e-6))
            col = tx.mix(col, h('#9C4A3A'), haw * hd * 0.8)
        # the lips: a dark hem along the flews, the jaw in their shadow
        jaw = np.clip(ctx.w('Jaw') * 1.5, 0, 1)
        edge = np.interp(rel[:, 1], [0.1, 0.16, 0.22, 0.3, 0.37, 0.42], [-0.2, -0.232, -0.228, -0.2, -0.165, -0.13])
        lip = tx.smooth(0.012, -0.002, rel[:, 2] - edge + 0.3 * fuzz) * tx.smooth(0.1, 0.14, rel[:, 1]) * tx.smooth(0.03, 0.05, ax) * tx.smooth(-0.15, -0.6, N[:, 2])
        col = tx.mix(col, h('#3A1E18'), lip * hd * 0.7)
        col = tx.mix(col, col * 0.62, jaw * hd * 0.7)
        split = tx.smooth(0.009, 0.002, ax) * tx.smooth(-0.05, -0.07, rel[:, 2]) * tx.smooth(0.33, 0.37, rel[:, 1])
        return tx.mix(col, h(self.LINE), split * hd * 0.9)

    def paint_gear(self, ctx, col, ao):
        h = tx.hexc
        P = ctx.P
        gu, gv, rnd = ctx.f['gu'], ctx.f['gv'], ctx.f['rnd']
        n3 = tx.fbm(P, 45.0, 3, seed=9)
        n4 = tx.fbm(P, 9.0, 2, seed=2)
        shade = (0.35 + 0.65 * ao)[:, None]
        # leather: oiled hide, pale where it rubs, a double row of stitches
        m = ctx.part == LEATHER
        edge = np.minimum(gv, 1 - gv) * 2
        c = np.tile(h(self.HIDE[0]), (ctx.n, 1)) * (1 + 0.2 * n3 + 0.26 * n4)[:, None]
        c = tx.mix(c, h(self.HIDE[1]), tx.smooth(0.22, 0.03, edge + 0.12 * n3) * 0.75)
        c = tx.mix(c, h(self.HIDE[1]), tx.smooth(0.2, 0.7, n4 + 0.5 * n3) * 0.3)
        c = tx.mix(c, c * 0.6, tx.smooth(0.5, 0.75, tx.vnoise(P * V((26, 60, 26)))) * 0.45)
        stitch = tx.smooth(0.07, 0.03, np.abs(edge - 0.33)) * (np.sin(gu * 190) > -0.25)
        c = tx.mix(c, c * 0.5, tx.smooth(0.13, 0.06, np.abs(edge - 0.33)) * (1 - stitch))
        c = tx.mix(c, h(self.HIDE[2]), stitch * 0.85)
        col[m] = (c * shade)[m]
        # the neckerchief: madder-dyed linen, faded on the folds, a darker hem
        m = ctx.part == CLOTH
        weave = tx.vnoise(P * 150)
        c = tx.mix(np.tile(h(self.MADDER[0]), (ctx.n, 1)), h(self.MADDER[1]), tx.smooth(-0.3, 0.6, n4 + 0.5 * n3) * 0.6)
        c = tx.mix(c, h(self.MADDER[2]), tx.smooth(0.16, 0.06, edge) * 0.7) * (1 + 0.12 * weave)[:, None]
        col[m] = (c * shade)[m]
        # hemp: strands laid round each other, fuzz, a dirty worn side
        m = ctx.part == ROPE
        lay = np.sin(2 * math.pi * (gv * 2.0) + gu * 105)
        fine = tx.vnoise(np.stack([gu * 160, gv * 26, rnd], axis=1))
        c = tx.mix(np.tile(h('#46331F'), (ctx.n, 1)), h('#A78450'), tx.smooth(-0.85, 0.35, lay + 0.35 * fine))
        c = tx.mix(c, h('#C6A46E'), tx.smooth(0.5, 0.95, lay + 0.4 * fine) * 0.5)
        turns = np.abs(np.sin(gu * 95))
        c = np.where((np.abs(rnd - 2) < 0.4)[:, None], tx.mix(np.tile(h('#3E2817'), (ctx.n, 1)), h('#7E5A32'), tx.smooth(0.1, 0.6, turns + 0.15 * fine)), c)
        c = tx.mix(c, h('#66492A'), tx.smooth(0.1, 0.7, n4 + 0.5 * n3) * 0.4)
        col[m] = (c * shade)[m]
        # the horn: dark at the tip, honey, then cream at the bell; long streaks, a carved band
        m = ctx.part == HORN
        streak = tx.vnoise(np.stack([gu * 3.0, np.cos(2 * math.pi * gv) * 6, np.sin(2 * math.pi * gv) * 6], axis=1)) + 0.5 * tx.vnoise(
            np.stack([gu * 7.0, np.cos(2 * math.pi * gv) * 17, np.sin(2 * math.pi * gv) * 17], axis=1))
        t = gu + 0.1 * streak
        c = tx.mix(np.tile(h('#33231A'), (ctx.n, 1)), h('#A87440'), tx.smooth(0.12, 0.42, t))
        c = tx.mix(c, h('#EAD9B4'), tx.smooth(0.4, 0.72, t))
        c = c * (1 + 0.16 * streak)[:, None]
        zig = np.abs(np.modf(gv * 9)[0] - 0.5) * 0.09
        c = tx.mix(c, h('#5E3B20'), tx.smooth(0.011, 0.005, np.abs(gu - 0.7)) * 0.85)
        c = tx.mix(c, h('#5E3B20'), tx.smooth(0.011, 0.004, np.abs(gu - 0.71 - zig)) * 0.8)
        c = tx.mix(c, h('#35211A') * (1 + 0.2 * streak)[:, None], tx.smooth(0.845, 0.855, gu) * tx.smooth(0.952, 0.945, gu))  # the dark band at the bell
        c = tx.mix(c, h('#C9A874'), tx.smooth(0.5, 1.0, rnd))
        c = tx.mix(c, h('#1E130D'), tx.smooth(1.15, 1.75, rnd))
        col[m] = (c * (0.15 + 0.85 * shade))[m]
        m = ctx.part == METAL
        c = self.brass(ctx, n3, n4)
        for p, u, w, n, r in self.tags:
            q = P - p
            on = np.linalg.norm(q, axis=1) < r * 1.2
            a, b = q @ u / r, q @ w / r
            paw = tx.smooth(0.06, -0.03, np.hypot(a, (b + 0.18) * 1.25) - 0.26)
            for x, y in ((-0.36, 0.12), (-0.13, 0.34), (0.13, 0.34), (0.36, 0.12)):
                paw = np.maximum(paw, tx.smooth(0.05, -0.03, np.hypot((a - x) * 1.2, b - y) - 0.11))
            c = tx.mix(c, h('#D9AC55'), on * (gv < 0.3) * ((q @ n) > -0.01) * 0.75)
            c = tx.mix(c, h('#3A2408'), paw * on * ((q @ n) > -0.01) * 0.92)
        col[m] = (c * (0.15 + 0.85 * shade))[m]

    def metal_rough(self, ctx):
        out = super().metal_rough(ctx)
        out[ctx.part == ROPE, 1:] = (0.95, 0)
        out[ctx.part == HORN, 1:] = (0.42, 0)
        out[ctx.part == CLOTH, 1:] = (0.9, 0)
        out[ctx.part == LEATHER, 1:] = (0.64, 0)
        nd = np.linalg.norm(ctx.P - (self.H + self.v(self.NOSE)), axis=1)
        out[(nd < self.NOSE_R * 1.1) & (ctx.part == 0), 1] = 0.5
        return out


SPEC = Hound(os.environ.get('HOUND_VARIANT'))
