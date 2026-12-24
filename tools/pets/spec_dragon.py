"""The dragon (pet_drake, worn by the cosmetic pet_dragon, flies; postac.pet_smok v1, owner 2026-12-24: a young predator, not a green puppy), 2.4 studs in the
game on the bones of the first dragon (the same names, Logic/PetMotion's `dragon` flies it). An angular head hewn from flat
planes under a stern brow, a fan of spikes behind it, a long neck over a deep chest; bottle-green scales with dark edges,
some of them solid on the outline, plates of old gold from the throat to the tail. Its mark from behind: torn wings on
dark ribs, their skin gold like old parchment; from the front the embers in its throat. It works for somebody: a leather
harness with brass buckles, a brass plate on the breast and a boss between the wings, a ring on one horn. v2 (the critic):
solid scales down the forelegs, a paler frill, ragged holes in the wings, a ridged spear on the tail. v3 (owner's polish): the
head read by value (a pale muzzle, a dark mask round the eyes, a hotter throat) with its brows and cheeks grown out of its own
scales, finer scales on all four legs, each wing torn its own way.

The trunk, the neck, the legs and the tail are one skin of a distance field; the head, the wings (two sheets, top and
underside, painted apart), scales, plates, spikes and gear are light meshes of their own.

  python build.py dragon --out DIR            (DRAGON_VARIANT=a|b)"""

import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import Quad, V, seg_dist, side

SCALES, PLATE, HEAD, HORN, SKINW, RIB, LEATHER, METAL, MOUTH = (cr.PART_EXTRA + i for i in range(9))
NAMES = {0: 'cialo', 1: 'oczy', 2: 'powieki', SCALES: 'luski', PLATE: 'plyty_brzucha', HEAD: 'glowa', HORN: 'rogi_kolce_pazury',
         SKINW: 'blona', RIB: 'zebra_skrzydel', LEATHER: 'skora', METAL: 'mosiadz', MOUTH: 'zar'}
UP = V((0.0, 0.0, 1.0))
X = V((1.0, 0.0, 0.0))
KEYS = ('t', 'x', 'gid', 'gu', 'gv', 'bk', 'wid')


def unit(v):
    v = V(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def turn(v, axis, deg):
    """v turned about a unit axis."""
    a = math.radians(deg)
    return v * math.cos(a) + np.cross(axis, v) * math.sin(a) + axis * (axis @ v) * (1 - math.cos(a))


def spline(pts, per=8):
    """A dense Catmull-Rom line through the points: (places, the control index of each)."""
    p = [V(q, dtype=np.float64) for q in pts]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out, ix = [], []
    for i in range(1, len(p) - 2):
        for k in range(per):
            t = k / per
            a, b, c, d = p[i - 1:i + 3]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            ix.append(i - 1 + t)
    return V(out + [p[-2]]), V(ix + [len(p) - 3.0])


class Tube:
    """A place (q, angle) round a bent axis lying in an upright plane, in rows of scales: q counts rows (each as long as the
    axis is thick there), the angle is 0 on the back, + to the right."""

    def __init__(self, pts, radii, around, stretch=0.92):
        self.p, ix = spline(pts)
        self.r = np.interp(ix, np.arange(len(radii)), radii)
        d = np.gradient(self.p, axis=0)
        self.d = d / np.linalg.norm(d, axis=1)[:, None]
        step = np.linalg.norm(np.diff(self.p, axis=0), axis=1)
        self.around = around
        w = 2 * math.pi * (self.r[1:] + self.r[:-1]) / 2 / around * stretch
        self.q = np.concatenate([[0], np.cumsum(step / w)])
        self.s = np.concatenate([[0], np.cumsum(step)])

    def frame(self, q):
        c = V([np.interp(q, self.q, self.p[:, i]) for i in range(3)])
        d = unit([np.interp(q, self.q, self.d[:, i]) for i in range(3)])
        side_ = unit(X - d * (X @ d))
        return c, d, side_, np.cross(d, side_), float(np.interp(q, self.q, self.r))

    def coords(self, P):
        best = np.full(len(P), 1e9)
        q, ang = np.zeros(len(P)), np.zeros(len(P))
        for i in range(len(self.p) - 1):
            a, e = self.p[i], self.p[i + 1] - self.p[i]
            t = np.clip((P - a) @ e / (e @ e), 0, 1)
            v = P - (a + np.outer(t, e))
            dist = (v * v).sum(axis=1)
            m = dist < best
            best[m] = dist[m]
            q[m] = (self.q[i] + t * (self.q[i + 1] - self.q[i]))[m]
            _, _, sd, top, _ = self.frame((self.q[i] + self.q[i + 1]) / 2)
            ang[m] = np.arctan2(v @ sd, v @ top)[m]
        return q, ang

    def cells(self, P):
        """(t along the scale 0..1, across -1..1, its number) of the pointed scale on top at each place."""
        q, ang = self.coords(P)
        n = self.around
        row = np.floor(q)
        y = q - row
        p = ang / (2 * math.pi) * n
        xa = p + 0.5 * (row % 2)
        xb = p + 0.5 * ((row - 1) % 2)
        fa, fb = xa - np.round(xa), xb - np.round(xb)
        over = y < 0.92 * (1 - 1.55 * np.abs(fb))
        t = np.where(over, (1 + y) / 1.92, y / 1.92)
        x = np.where(over, fb, fa) * 2
        num = np.where(over, (row - 1) * 37 + np.round(xb) % n, row * 37 + np.round(xa) % n)
        return t, x, num


class Dragon(Quad):
    ID = 'pet_drake'
    VARIANT = 'a'
    BOX = ((-0.62, -2.8, -0.02), (0.62, 1.2, 2.3))
    VOXEL = 0.0125
    TRIS = 2350
    SMOOTH = 5
    GAME = 1.75  # Data/PetRigs `scale`: modelled in the game's studs, exported smaller, as the first dragon was
    SCALE = 1 / GAME
    BODY_BONE = 'Hips'
    DETAIL = {'Head': 1.5, 'Jaw': 1.4, 'EarL': 0.9, 'EarR': 0.9, 'Neck1': 1.1, 'Neck2': 1.1,
              **{f'Wing{b}{t}': 0.82 for b in ('A1', 'A2', 'F1', 'F2', 'F3') for t in 'LR'}}
    EYE_DETAIL = 2.2
    UV_MARGIN = 0.0022
    AO_STEP = 0.045
    ROUGH = 0.7
    SHARP = {}
    ATTRS = KEYS + ('vao',)
    H = V((0.0, 0.8, 2.0))
    EYE_R = 0.056
    EYE_AT = (0.128, 0.125, 0.05)
    GAZE = (0.74, 0.7, 0.02)
    EYE_SINK = 0.018
    LID = 106.0
    IRIS = ('#FFD35A', '#F0861A', '#4A1604')
    IRIS_DEG = 62
    PUPIL = (0.13, 0.62)
    SCLERA = '#2A1208'
    # colours
    GREEN = '#2F5A3E'
    DARK = '#1A3324'
    EDGE = '#101D15'
    MOSS = '#6E8A4E'
    GOLD = '#A8843C'
    PALE = '#D6B468'
    BONE = '#CDBB92'
    HORNC = '#2A2320'
    BACKBONE = [(0, 0.71, 1.93), (0, 0.65, 1.74), (0, 0.56, 1.52), (0, 0.4, 1.31), (0, 0.16, 1.15), (0, -0.2, 1.11),
                (0, -0.55, 1.1)]
    THICK = [0.12, 0.125, 0.145, 0.21, 0.28, 0.23, 0.22]
    TAIL = [(0, -0.8, 1.08), (0, -1.14, 0.99), (0, -1.5, 0.91), (0, -1.87, 0.9), (0, -2.23, 0.98), (0, -2.56, 1.14)]
    TAIL_R = [0.17, 0.125, 0.092, 0.066, 0.045, 0.025]

    def __init__(self, variant=None):
        if variant:
            self.VARIANT = variant

    # ------------------------------------------------------------------------------------------------------ skeleton

    def leg(self, s):
        return {
            'shoulder': V((s * 0.22, 0.3, 1.0)), 'elbow': V((s * 0.3, 0.13, 0.64)), 'wrist': V((s * 0.29, 0.27, 0.24)),
            'fball': V((s * 0.29, 0.34, 0.075)), 'ftoe': V((s * 0.29, 0.5, 0.05)),
            'hip': V((s * 0.19, -0.5, 1.06)), 'knee': V((s * 0.31, -0.24, 0.68)), 'hock': V((s * 0.29, -0.64, 0.36)),
            'hball': V((s * 0.29, -0.52, 0.075)), 'htoe': V((s * 0.29, -0.35, 0.05)),
        }

    def wing(self, s):
        """Shoulder, elbow, wrist, the three fingers' tips, where the skin ends on the flank."""
        if self.VARIANT == 'b':  # broad, short: a cloak
            p = {'root': (0.19, 0.2, 1.4), 'elbow': (0.6, -0.08, 1.74), 'wrist': (0.95, 0.24, 2.02), 'f1': (1.72, -0.12, 2.42),
                 'f2': (1.62, -0.78, 2.12), 'f3': (1.12, -1.2, 1.76), 'back': (0.16, -0.62, 1.24)}
        else:
            p = {'root': (0.19, 0.2, 1.4), 'elbow': (0.6, -0.14, 1.72), 'wrist': (0.98, 0.34, 1.98), 'f1': (1.9, 0.02, 2.36),
                 'f2': (1.78, -0.74, 2.06), 'f3': (1.24, -1.16, 1.72), 'back': (0.16, -0.56, 1.24)}
        return {k: V((s * q[0], q[1], q[2])) for k, q in p.items()}

    def ear_points(self, s):
        return self.H + V((s * 0.14, -0.13, 0.0)), self.H + V((s * 0.36, -0.4, 0.08))

    def head_point(self):
        return self.H + V((0, 0.1, 0))

    JAW = (0.0, -0.03, -0.12)

    def skeleton(self):
        B = cr.Bone
        sp = [(0, -0.55, 1.1), (0, -0.2, 1.12), (0, 0.16, 1.16), (0, 0.42, 1.32), (0, 0.6, 1.62), (0, 0.7, 1.9)]
        H = self.H
        out = [B('PetRoot', None, (0, 0, 0), (0, 0.4, 0)), B('Hips', 'PetRoot', sp[0], sp[1]), B('Spine1', 'Hips', sp[1], sp[2]),
               B('Chest', 'Spine1', sp[2], sp[3]), B('Neck1', 'Chest', sp[3], sp[4]), B('Neck2', 'Neck1', sp[4], sp[5]),
               B('Head', 'Neck2', sp[5], H + V((0, 0.5, -0.04))), B('Jaw', 'Head', H + V(self.JAW), H + V((0, 0.45, -0.2)))]
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(B('Ear' + t, 'Head', *self.ear_points(s)))
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            out.append(B('Lid' + t, 'Head', c, c + unit(np.cross(self.gaze(s), UP)) * 0.08))
        for s, t in ((-1, 'L'), (1, 'R')):
            w = self.wing(s)
            out += [B('WingA1' + t, 'Chest', w['root'], w['elbow']), B('WingA2' + t, 'WingA1' + t, w['elbow'], w['wrist'])]
            out += [B(f'WingF{i}{t}', 'WingA2' + t, w['wrist'], w[f'f{i}']) for i in (1, 2, 3)]
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [B('Arm' + t, 'Chest', j['shoulder'], j['elbow']), B('Fore' + t, 'Arm' + t, j['elbow'], j['wrist']),
                    B('Paw' + t, 'Fore' + t, j['wrist'], j['ftoe'])]
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [B('Thigh' + t, 'Hips', j['hip'], j['knee']), B('Shin' + t, 'Thigh' + t, j['knee'], j['hock']),
                    B('Foot' + t, 'Shin' + t, j['hock'], j['htoe'])]
        tl = self.tail()
        for i in range(5):
            out.append(B(f'Tail{i + 1}', 'Hips' if i == 0 else f'Tail{i}', tl[i], tl[i + 1]))
        return out

    # ------------------------------------------------------------------------------------------------------ the body

    def toes(self, s):
        j = self.leg(s)
        out = []
        for key, bone in (('fball', 'Paw'), ('hball', 'Foot')):
            for dx, dy in ((-0.08, 0.1), (0.0, 0.14), (0.08, 0.1)):
                out.append((bone, j[key] + V((dx * 0.55, 0.02, 0.0)), j[key] + V((dx, dy, -0.03))))
        return out

    def shapes(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        # a deep keeled chest carried back over the forelegs, a tucked waist, lean hips
        F.add(E((0, 0.18, 1.08), (0.225, 0.35, 0.28), sdf.euler(rx=14), tag='Chest'), k=0.06)
        F.add(RC((0, 0.4, 1.08), (0, 0.04, 0.88), 0.13, 0.1, tag='Chest'), k=0.12)
        F.add(RC((0, 0.0, 1.13), (0, -0.4, 1.13), 0.195, 0.165, tag='Spine1'), k=0.1)
        F.add(E((0, -0.54, 1.09), (0.185, 0.28, 0.2), sdf.euler(rx=6), tag='Hips'), k=0.09)
        F.add(RC((0, 0.32, 1.24), (0, 0.55, 1.5), 0.19, 0.125, tag='Neck1'), k=0.12)
        F.add(RC((0, 0.55, 1.5), (0, 0.65, 1.75), 0.125, 0.105, tag='Neck2'), k=0.06)
        F.add(RC((0, 0.65, 1.75), (0, 0.72, 1.98), 0.105, 0.115, tag='Neck2'), k=0.05)
        side(lambda s: F.add(E((s * 0.17, 0.16, 1.3), (0.1, 0.17, 0.12), tag='Chest'), k=0.08))  # the wings' muscle

        def legs(s):
            t = 'L' if s < 0 else 'R'
            j = self.leg(s)
            F.add(E(j['shoulder'] + V((s * 0.01, -0.03, 0.0)), (0.095, 0.15, 0.2), sdf.euler(rx=22), tag='Arm' + t), k=0.06)
            F.add(RC(j['shoulder'], j['elbow'], 0.095, 0.066, tag='Arm' + t), k=0.05)
            F.add(RC(j['elbow'], j['wrist'], 0.087, 0.06, tag='Fore' + t), k=0.03)
            F.add(E(j['elbow'] * 0.68 + j['wrist'] * 0.32 + V((s * 0.012, 0.014, 0.0)), (0.09, 0.092, 0.15), sdf.euler(rx=18), tag='Fore' + t), k=0.04)
            F.add(RC(j['wrist'], j['fball'], 0.06, 0.06, tag='Paw' + t), k=0.03)
            F.add(E(j['hip'] + V((s * 0.05, 0.08, -0.1)), (0.105, 0.2, 0.24), sdf.euler(rx=-28), tag='Thigh' + t), k=0.07)
            F.add(RC(j['hip'] + V((s * 0.04, 0.08, -0.14)), j['knee'], 0.12, 0.076, tag='Thigh' + t), k=0.05)
            F.add(RC(j['knee'], j['hock'], 0.082, 0.053, tag='Shin' + t), k=0.03)
            F.add(RC(j['hock'], j['hball'], 0.053, 0.056, tag='Foot' + t), k=0.03)
            for bone, a, b in self.toes(s):
                F.add(RC(a, b, 0.05, 0.036, tag=bone + t), k=0.015)

        side(legs)
        tl = self.tail()
        F.add(RC((0, -0.55, 1.1), tl[0], 0.19, self.TAIL_R[0], tag='Hips'), k=0.09)
        for i in range(5):
            F.add(RC(tl[i], tl[i + 1], self.TAIL_R[i], self.TAIL_R[i + 1], tag=f'Tail{i + 1}'), k=0.05)
        self.sample = tx.sdf_sampler(F)
        self.trunk = Tube(self.BACKBONE + self.TAIL, self.THICK + self.TAIL_R, 14)
        self.limbs = {}
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            self.limbs['f' + t] = Tube([j[k] for k in ('shoulder', 'elbow', 'wrist', 'fball')], [0.12, 0.085, 0.058, 0.055], 10)
            self.limbs['h' + t] = Tube([j[k] for k in ('hip', 'knee', 'hock', 'hball')], [0.15, 0.09, 0.05, 0.05], 10)

    def surface(self, c, d, reach=0.6):
        d = unit(d)
        ts = np.linspace(0, reach, 150)
        inside = self.sample(V(c) + ts[:, None] * d) < 0
        i = int(np.argmax(inside)) if inside.any() else 0
        while i + 1 < len(ts) and inside[i + 1]:
            i += 1
        return V(c) + d * ts[i]

    def normal(self, p, e=0.015):
        o = np.eye(3) * e
        return unit([self.sample((p + o[i])[None])[0] - self.sample((p - o[i])[None])[0] for i in range(3)])

    # ------------------------------------------------------------------------------------------------------- meshes

    def put(self, part, bone, vs, fs, out=None, sharp=None, w=None, **at):
        """A mesh of its own. `w`: a {bone: weight} for every vertex (or one for all), else rigid on `bone`; `gid` -1: as
        the skin under it. `sharp` (deg): the edges bent more stay hard."""
        vs = [V(v, dtype=np.float64) for v in vs]
        fixed = []
        for f in fs:
            if out is not None:
                p = [vs[i] for i in f]
                if np.cross(p[1] - p[0], p[2] - p[0]) @ out(sum(p) / len(p)) < 0:
                    f = f[::-1]
            fixed.append(tuple(f))
        n = len(vs)
        me = bpy.data.meshes.new('piece')
        me.from_pydata([tuple(v) for v in vs], [], fixed)
        wid = [0] * n
        if w is not None:
            ws = w if isinstance(w, list) else [w] * n
            wid = []
            for d in ws:
                self.wtab.append(d)
                wid.append(len(self.wtab) - 1)
        for key in KEYS:
            val = wid if key == 'wid' else at.get(key, 0.0)
            val = np.full(n, val, dtype=np.float32) if np.isscalar(val) else np.asarray(val, dtype=np.float32)
            me.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', val)
        for p in me.polygons:
            p.use_smooth = True
        if sharp is not None:
            me.update()
            me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new('piece', me)
        bpy.context.scene.collection.objects.link(o)
        self.parts.append((o, part, bone, {}))
        return o

    def rod(self, part, bone, pts, radii, sides=5, flat=1.0, hint=UP, sharp=40, w=None, gid=0, ridges=0.0):
        """A tapering rod through the points (a horn, a rib, a claw): a radius 0 is a point; t runs along it."""
        pts = [V(p, dtype=np.float64) for p in pts]
        vs, t, gu, ww = [], [], [], []
        rings = []
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            u = unit(np.cross(d, hint))
            v = np.cross(u, d)
            ring = []
            for k in range(sides if radii[i] > 0 else 1):
                a = 2 * math.pi * (k + 0.5) / sides
                ring.append(len(vs))
                vs.append(p + (u * math.cos(a) + v * math.sin(a) * flat) * radii[i])
                t.append(i / (len(pts) - 1))
                gu.append(k / sides)
                if isinstance(w, list):
                    ww.append(w[i])
            rings.append(ring)
        fs = []
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                if len(b) == 1:
                    fs.append((a[k], a[(k + 1) % sides], b[0]))
                else:
                    fs.append((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        if len(rings[-1]) > 1:
            fs.append(tuple(rings[-1]))
        ax = [(p + q) / 2 for p, q in zip(pts, pts[1:])] + pts

        def out(q):
            return q - min(ax, key=lambda m: np.linalg.norm(q - m))

        return self.put(part, bone, vs, fs, out, sharp, ww if isinstance(w, list) else w, t=t, gu=gu, gid=gid)

    def hull(self, part, bone, pts, sharp=20, **kw):
        """The convex hull of the points: a hewn plate."""
        from scipy.spatial import ConvexHull
        pts = V(pts, dtype=np.float64)
        hu = ConvexHull(pts)
        c = pts.mean(axis=0)
        ix = {v: i for i, v in enumerate(hu.vertices)}
        return self.put(part, bone, pts[hu.vertices], [tuple(ix[v] for v in f) for f in hu.simplices], lambda q: q - c, sharp, **kw)

    def kite(self, base, f, n, length, width, lift, num, bone=None, keel=0.2):
        """One solid scale: a keeled kite whose root is sunk in the skin, its point standing off. It moves with the skin under
        it, or with `bone`."""
        f, n = unit(f), unit(n)
        n = unit(n - f * (n @ f))
        sd = np.cross(f, n)
        self.sc.append({'base': V(base), 'f': f, 'n': n, 'num': num, 'bone': bone})
        g = len(self.sc)
        vs = [base - f * length * 0.12 - n * 0.02, base + f * length * 0.42 + sd * width / 2 - n * 0.006 + n * lift * length * 0.15,
              base + f * length * 0.42 - sd * width / 2 - n * 0.006 + n * lift * length * 0.15,
              base + f * length + n * lift * length, base + f * length * 0.5 + n * (width * keel + lift * length * 0.3)]
        self.put(SCALES, bone or 'Chest', vs, [(0, 1, 4), (1, 3, 4), (3, 2, 4), (2, 0, 4)], lambda q: n, None,
                 t=[0, 0.42, 0.42, 1, 0.5], x=[0, 1, -1, 0, 0], gid=g)

    # ------------------------------------------------------------------------------------------------------- the head

    def head(self):
        H = self.H
        b = self.VARIANT == 'b'
        k = 0.84 if b else 1.0  # the shorter muzzle
        wd = 1.08 if b else 1.0
        # the upper head: (y, crown z, brow, temple / eye wall, cheekbone, lip, palate z), from the nape to the beak
        rows = [(-0.26, 0.1, (0.08, 0.085), (0.12, 0.03), (0.125, -0.05), (0.08, -0.12), -0.13),
                (-0.12, 0.165, (0.105, 0.16), (0.175, 0.06), (0.2, -0.035), (0.14, -0.135), -0.14),
                (0.03, 0.172, (0.115, 0.17), (0.158, 0.07), (0.218, -0.045), (0.155, -0.125), -0.115),
                (0.16, 0.135, (0.09, 0.14), (0.098, 0.05), (0.158, -0.05), (0.132, -0.105), -0.085),
                (0.29, 0.085, (0.05, 0.092), (0.075, 0.03), (0.108, -0.05), (0.108, -0.09), -0.07),
                (0.42, 0.055, (0.038, 0.062), (0.064, 0.01), (0.084, -0.05), (0.086, -0.088), -0.07),
                (0.52, 0.06, (0.046, 0.066), (0.07, 0.008), (0.074, -0.05), (0.07, -0.098), -0.085),
                (0.585, 0.012, (0.026, 0.012), (0.04, -0.02), (0.042, -0.062), (0.032, -0.128), -0.125)]
        vs, mouth, gu = [], [], []
        m = 10
        for y, zt, p1, p2, p3, p4, zb in rows:
            y = y * k if y > 0.1 else y
            for x, z in ((0, zt), p1, p2, p3, p4, (0, zb)):
                vs.append(H + V((x * wd, y, z)))
            for x, z in (p4, p3, p2, p1):
                vs.append(H + V((-x * wd, y, z)))
        n = len(rows)
        fs = []
        for i in range(n - 1):
            for q in range(m):
                f = (i * m + q, i * m + (q + 1) % m, (i + 1) * m + (q + 1) % m, (i + 1) * m + q)
                (mouth if q in (4, 5) else fs).append(f)
        fs += [tuple(range(m)), tuple(range((n - 1) * m, n * m))]
        mid = [H + V((0, r[0] * (k if r[0] > 0.1 else 1), 0.0)) for r in rows]

        def out(q):
            return q - V((0, np.clip(q[1], mid[0][1] + 0.05, mid[-1][1] - 0.05), H[2] - 0.02))

        self.put(HEAD, 'Head', vs, fs, out, 24, gid=1)
        self.put(MOUTH, 'Head', vs, mouth, lambda q: -UP, 24, gid=1)
        # the lower jaw, resting a little open: the embers show between the teeth
        px, py, pz = self.JAW
        op = math.radians(13)
        rows = [(-0.08, 0.13, -0.135, 0.09, -0.2), (0.08, 0.135, -0.135, 0.1, -0.215), (0.24, 0.1, -0.118, 0.066, -0.19),
                (0.4, 0.074, -0.108, 0.045, -0.165), (0.52, 0.05, -0.112, 0.03, -0.155)]
        vs, fs, lip = [], [], []
        for y, x1, z1, x2, z2 in rows:
            y = y * k if y > 0.1 else y
            for x, z in ((0, z1 - 0.03), (x1, z1), (x2, z2), (-x2, z2), (-x1, z1)):
                q = V((x * wd, y - py, z - pz))
                q = V((q[0], q[1] * math.cos(op) + q[2] * math.sin(op), q[2] * math.cos(op) - q[1] * math.sin(op)))
                vs.append(H + V((q[0], q[1] + py, q[2] + pz)))
        for i in range(len(rows) - 1):
            for q in range(5):
                f = (i * 5 + q, i * 5 + (q + 1) % 5, i * 5 + 5 + (q + 1) % 5, i * 5 + 5 + q)
                (lip if q in (0, 4) else fs).append(f)
        fs.append(tuple(range(20, 25)))
        c = [sum(vs[i * 5:i * 5 + 5]) / 5 for i in range(5)]
        self.put(HEAD, 'Jaw', vs, fs, lambda q: q - min(c, key=lambda e: np.linalg.norm(e - q)), 24, gid=2)
        self.put(MOUTH, 'Jaw', vs, lip, lambda q: UP, 24, gid=2)
        side(lambda s: self.fangs(s, k, wd, vs))

        def plates(s):
            q = lambda *p: H + V((s * p[0] * wd, p[1] * (k if p[1] > 0.1 else 1), p[2]))  # noqa: E731
            # the brow: a hewn beam over the eye, low in front
            self.hull(HEAD, 'Head', [q(0.045, 0.29, 0.095), q(0.1, 0.25, 0.075), q(0.05, 0.27, 0.125), q(0.178, 0.09, 0.115),
                                     q(0.1, 0.09, 0.185), q(0.222, -0.11, 0.155), q(0.12, -0.08, 0.205), q(0.15, 0.0, 0.1),
                                     q(0.12, -0.2, 0.13)], gid=3)
            # the cheek's plate, ending in a spur
            self.hull(HEAD, 'Head', [q(0.15, 0.14, -0.03), q(0.17, 0.12, -0.075), q(0.225, 0.02, -0.02), q(0.235, 0.0, -0.08),
                                     q(0.18, -0.02, -0.115), q(0.29, -0.2, -0.06), q(0.15, -0.1, 0.02), q(0.13, -0.1, -0.1)], gid=3)
            # the head's own scales lapping over the brow's root: it starts without a seam (v3)
            for i, (at, f, nr, ln, wide) in enumerate((((0.052, 0.24, 0.112), (0.22, -1, 0.3), (-0.35, 0.2, 1), 0.105, 0.06),
                                                       ((0.07, 0.15, 0.146), (0.18, -1, 0.3), (-0.4, 0.15, 1), 0.125, 0.074),
                                                       ((0.084, 0.05, 0.176), (0.15, -1, 0.14), (-0.4, 0.05, 1), 0.13, 0.08))):
                self.kite(q(*at), V((s * f[0], f[1], f[2])), V((s * nr[0], nr[1], nr[2])), ln, wide, 0.05, 2300 + 7 * i + (s > 0), 'Head')
            # a nostril's lip
            self.hull(HEAD, 'Head', [q(0.03, 0.5, 0.07), q(0.07, 0.49, 0.03), q(0.055, 0.56, 0.02), q(0.035, 0.44, 0.075),
                                     q(0.075, 0.44, 0.01), q(0.03, 0.55, 0.045)], gid=3)
            # spikes under the jaw
            for y, z, ln in ((0.1, -0.25, 0.1), (-0.02, -0.2, 0.13)):
                a = q(0.09, y, z)
                self.rod(HORN, 'Jaw', [a, a + V((s * 0.03, -ln, -ln * 0.75))], [0.026, 0.0], 4)

        side(plates)
        # the muzzle's ridge
        for y, z, ln, r in ((0.33, 0.075, 0.085, 0.026), (0.43, 0.058, 0.07, 0.022)) if not b else ((0.32, 0.075, 0.13, 0.035),):
            a = H + V((0, y * k, z))
            self.rod(HORN, 'Head', [a, a + V((0, -ln * 0.6, ln))], [r, 0.0], 4)
        side(self.horns)
        side(self.frill)

    def fangs(self, s, k, wd, jaw):
        H = self.H
        for y, x, z, ln in ((0.53, 0.055, -0.1, 0.075), (0.42, 0.082, -0.085, 0.045), (0.32, 0.1, -0.085, 0.06), (0.2, 0.118, -0.092, 0.04)):
            a = H + V((s * x * wd, y * k, z))
            self.rod(HORN, 'Head', [a, a + V((-s * 0.008, -0.012, -ln))], [0.017, 0.0], 3, gid=9)
        lip = [(jaw[i * 5 + (1 if s > 0 else 4)]) for i in range(5)]
        for i, f, ln in ((3, 0.7, 0.07), (2, 0.6, 0.045), (1, 0.8, 0.04)):
            a = lip[i] * (1 - f) + lip[i + 1] * f - V((s * 0.012, 0, 0.004))
            self.rod(HORN, 'Jaw', [a, a + V((s * 0.004, -0.006, ln))], [0.016, 0.0], 3, gid=9)

    def horns(self, s):
        H = self.H
        q = lambda *p: H + V((s * p[0], p[1], p[2]))  # noqa: E731
        if self.VARIANT == 'b':  # a bull's: out, then up and forward
            line = [q(0.1, -0.1, 0.13), q(0.24, -0.2, 0.2), q(0.36, -0.2, 0.28), q(0.41, -0.1, 0.36), q(0.38, 0.02, 0.42)]
            radii = [0.07, 0.06, 0.048, 0.03, 0.0]
        else:  # long, swept back in an S
            line = [q(0.105, -0.08, 0.13), q(0.165, -0.24, 0.225), q(0.25, -0.4, 0.275), q(0.335, -0.56, 0.3), q(0.385, -0.71, 0.365),
                    q(0.37, -0.83, 0.47)]
            radii = [0.07, 0.06, 0.05, 0.038, 0.024, 0.0]
        self.rod(HORN, 'Head', line, radii, 6, hint=X)
        if s > 0:  # the brass ring
            i = 2
            d = unit(line[i + 1] - line[i - 1])
            self.ring(line[i], d, radii[i] + 0.02, 0.017, 'Head', 9)
        self.rod(HORN, 'Head', [q(0.15, -0.14, 0.09), q(0.215, -0.32, 0.12), q(0.24, -0.5, 0.17)], [0.04, 0.026, 0.0], 5)

    def frill(self, s):
        """The fan of spikes behind the skull and the jaw, a torn web between their roots; it turns on the ear's bone."""
        t = 'L' if s < 0 else 'R'
        H = self.H
        b = self.VARIANT == 'b'
        fan = ((38, 0.3), (62, 0.42), (88, 0.5), (114, 0.47), (140, 0.36)) if b else \
            ((44, 0.38), (68, 0.47), (93, 0.52), (118, 0.44), (143, 0.33))
        roots, tips = [], []
        for a, ln in fan:
            r = math.radians(a)
            rad = V((s * math.sin(r), 0, math.cos(r)))
            base = H + V((0, -0.15, -0.02)) + rad * V((0.135, 0, 0.11))
            d = unit(rad + V((0, -0.62 if b else -0.95, 0)))
            tip = base + d * ln
            mid = base + d * ln * 0.5 + V((0, -0.025, 0))
            self.rod(HORN, 'Ear' + t, [base, mid, tip], [0.032, 0.022, 0.0], 4, gid=5)
            roots.append(base)
            tips.append((mid, tip))
        reach = 0.86 if b else 0.6
        vs, gv, gu, fs = [], [], [], []
        for i, (r0, (m0, t0)) in enumerate(zip(roots, tips)):
            p = m0 + (t0 - m0) * (reach - 0.5) * 2
            for q, g in ((r0, 0.0), (m0, 0.6), (p, 1.0)):
                vs.append(q)
                gv.append(g)
                gu.append(i)
            if i < len(roots) - 1:  # the web's hollow edge
                n0 = [roots[i + 1], *tips[i + 1]]
                low = (r0 + n0[0]) / 2
                e = (m0 + n0[1]) / 2 * 0.55 + low * 0.45
                for q, g in ((low, 0.0), ((low + e) / 2, 0.45), (e, 1.0)):
                    vs.append(q - V((0, 0.006, 0)))
                    gv.append(g)
                    gu.append(i + 0.5)
        for i in range(len(vs) // 3 - 1):
            for j in range(2):
                fs.append((i * 3 + j, i * 3 + j + 1, i * 3 + 4 + j, i * 3 + 3 + j))
        for back in (0, 1):
            dirn = V((0, -1.0 if back else 1.0, 0))
            self.put(SKINW, 'Ear' + t, [v + dirn * 0.003 for v in vs], fs, lambda q, d=dirn: d, None, gu=gu, gv=gv, bk=back, gid=100 + 10 * back + (s > 0))

    # ------------------------------------------------------------------------------------------------------ the wings

    def ribs(self, s):
        """The fingers' lines, bowed: rib(i, v) for v 0 (wrist) .. 1 (tip)."""
        w = self.wing(s)

        def rib(i, v):
            a, b = w['wrist'], w[f'f{i}']
            ln = np.linalg.norm(b - a)
            bow = V((0, (0.09, 0.05, 0.0)[i - 1], (0.1, 0.09, 0.08)[i - 1])) * ln
            return a + (b - a) * v + bow * math.sin(math.pi * min(v, 1.0)) * (1.0 - 0.3 * v)

        return w, rib

    # each skin between two ribs, the left wing's and the right's: its hollow edge's depth, the tears (from, deepest, to, depth)
    # and a hole (across); no two alike, and none where the other wing has its own (v3)
    TEARS_A = {
        -1: {1: (0.15, ((0.1, 0.19, 0.24, 0.1), (0.46, 0.51, 0.66, 0.4), (0.84, 0.9, 0.94, 0.12)), 0.35),
             2: (0.2, ((0.12, 0.26, 0.31, 0.17), (0.7, 0.8, 0.84, 0.42)), None),
             3: (0.13, ((0.08, 0.13, 0.22, 0.13), (0.5, 0.6, 0.65, 0.46), (0.76, 0.8, 0.9, 0.17)), None)},
        1: {1: (0.18, ((0.24, 0.33, 0.37, 0.27), (0.72, 0.76, 0.86, 0.13)), None),
            2: (0.14, ((0.14, 0.18, 0.22, 0.09), (0.36, 0.41, 0.53, 0.33), (0.62, 0.67, 0.7, 0.13)), 0.8),
            3: (0.2, ((0.1, 0.22, 0.27, 0.34), (0.34, 0.38, 0.42, 0.1), (0.72, 0.77, 0.88, 0.21)), 0.55)},
    }
    TEARS_B = {1: (0.1, ((0.25, 0.3, 0.35, 0.12), (0.65, 0.7, 0.75, 0.2)), 0.5), 2: (0.1, ((0.33, 0.4, 0.47, 0.24), (0.71, 0.75, 0.79, 0.12)), 0.6),
               3: (0.08, ((0.15, 0.2, 0.25, 0.16), (0.65, 0.7, 0.75, 0.22)), 0.5)}

    def tears(self, panel, s):
        return self.TEARS_B[panel] if self.VARIANT == 'b' else self.TEARS_A[1 if s > 0 else -1][panel]

    def edge(self, panel, u, s):
        """How far out along the ribs the skin reaches at u."""
        deep, tears, _ = self.tears(panel, s)
        v = 1 - deep * math.sin(math.pi * u) ** 0.8
        for a, c, b, d in tears:
            v -= d * float(np.interp(u, (a, c, b), (0, 1, 0)))
        return v

    def patch(self, s, panel, u, v):
        """The skin of a panel: (place, weights) at u across, v along (1 = the ribs' tips)."""
        w, rib = self.ribs(s)
        t = 'L' if s < 0 else 'R'
        if panel < 3:
            a, b = rib(panel, v), rib(panel + 1, v)
            sag = 0.16 * math.sin(math.pi * u) * v * np.linalg.norm(a - b)
            p = a + (b - a) * u - UP * sag
            near = 1 - (1 - min(1.0, 0.25 + v)) * min(1.0, 5 * u * (1 - u))  # beside a rib the skin is the rib's: no gap in flight
            wt = {f'WingF{panel}{t}': (1 - u) * near, f'WingF{panel + 1}{t}': u * near, f'WingA2{t}': 1 - near}
        else:
            a = rib(3, v)
            b = w['elbow'] + (w['back'] - w['elbow']) * v
            top = w['wrist'] + (w['elbow'] - w['wrist']) * u
            low = rib(3, 1.0) + (w['back'] - rib(3, 1.0)) * u
            flat = (w['wrist'] * (1 - v) + rib(3, 1.0) * v) * (1 - u) + (w['elbow'] * (1 - v) + w['back'] * v) * u
            p = a + (b - a) * u + top + (low - top) * v - flat  # (a Coons patch: its edge is the bowed rib itself)
            p = p - UP * 0.1 * math.sin(math.pi * u) * math.sin(math.pi * min(v, 1) * 0.8)
            body = tx.smooth(0.75, 1.0, V([u]))[0] * tx.smooth(0.35, 1.0, V([v]))[0]
            near = 1 - (1 - min(1.0, 0.25 + v)) * min(1.0, 4 * u)
            wt = {f'WingF3{t}': (1 - u) * near, f'WingA2{t}': (1 - u) * (1 - near), f'WingA1{t}': u * (1 - body), 'Chest': u * body * 0.75, 'Hips': u * body * 0.25}
        return p, wt

    ROWS = (0.0, 0.36, 0.7, 1.0)  # the skin's rows from the arm to its edge

    def wings(self, s):
        t = 'L' if s < 0 else 'R'
        w, rib = self.ribs(s)
        # the arm, muscled, and the thumb's claw
        r, e, wr = w['root'], w['elbow'], w['wrist']
        a1, a2 = 'WingA1' + t, 'WingA2' + t
        self.rod(RIB, a1, [r - (e - r) * 0.18, r + (e - r) * 0.35 + UP * 0.02, e], [0.085, 0.078, 0.05], 6, w=[{'Chest': 0.6, a1: 0.4}, {a1: 1.0}, {a1: 0.5, a2: 0.5}])
        self.rod(RIB, a2, [e + (r - e) * 0.03, e + (wr - e) * 0.35 + UP * 0.01, wr], [0.052, 0.056, 0.042], 6, w=[{a1: 0.5, a2: 0.5}, {a2: 1.0}, {a2: 1.0}])
        self.rod(HORN, a2, [wr - UP * 0.01, wr + V((s * 0.05, 0.12, 0.08)), wr + V((s * 0.13, 0.17, 0.05))], [0.034, 0.024, 0.0], 5)
        self.rod(HORN, a1, [e, e + V((-s * 0.02, -0.12, 0.09))], [0.03, 0.0], 4)
        # the fingers, past the skin into a claw
        for i in (1, 2, 3):
            r0 = (0.036, 0.032, 0.03)[i - 1]
            pts = [rib(i, v) for v in (0.0, 0.33, 0.66, 0.93, 1.07)]
            self.rod(RIB, f'WingF{i}{t}', pts, [r0, r0 * 0.85, r0 * 0.62, r0 * 0.42, 0.0], 5, gid=i)
        # a strut in the skin by the body
        u0 = 0.38 if s > 0 else 0.42  # beside the hole, not over it
        q = [self.patch(s, 3, u0, v) for v in (0.0, 0.35, 0.7, self.edge(3, u0, s) + 0.06)]
        self.rod(RIB, a2, [p + UP * 0.004 for p, _ in q], [0.026, 0.021, 0.015, 0.0], 4, w=[x for _, x in q], gid=4)
        # the skins
        for panel in (1, 2, 3):
            _, tears, at = self.tears(panel, s)
            hole = (at, 1) if at else None
            us = {0.0, 1.0} | {u for tear in tears for u in tear[:3]}
            us = sorted(us)
            full = [us[0]]
            for a, b in zip(us, us[1:]):
                if b - a > 0.17 and not (hole and a < hole[0] < b):
                    full.append((a + b) / 2)
                full.append(b)
            self.sheet(s, panel, full, hole)
        self.gusset(s, w)

    def sheet(self, s, panel, us, hole):
        rows = self.ROWS
        m = len(rows)
        vs, ws, gu, gv, t = [], [], [], [], []
        rng = np.random.default_rng(panel * 7 + (s > 0))
        for u in us:
            top = self.edge(panel, u, s)
            for k, r in enumerate(rows):
                v = r * top
                j = rng.uniform(-0.025, 0.025) if 0 < k and 0 < u < 1 else 0.0
                p, wt = self.patch(s, panel, u, v + j)
                vs.append(p)
                ws.append(wt)
                gu.append(u)
                gv.append(v)
                t.append(r)
        cell = None
        if hole:
            cell = (next(i for i in range(len(us) - 1) if us[i] < hole[0] < us[i + 1]), hole[1])
        fs = [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for i in range(len(us) - 1) for k in range(m - 1) if (i, k) != cell]
        if cell:
            i, k = cell
            ring = (i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k)
            n = len(vs)
            fs += self.rent(ring, self.RENTS[(panel + (s > 0)) % 3], vs, ws, gu, gv, t)
            self.holes.append(vs[n:])
        for back in (0, 1):
            d = -UP if back else UP
            free = [0.0 if x == 1.0 else 0.0045 for x in t]
            self.put(SKINW, 'Chest', [V(v) + d * f for v, f in zip(vs, free)], fs, lambda q, d=d: d, None, w=ws, gu=gu, gv=gv, t=t, x=panel,
                     bk=back, gid=panel + 10 * back + (20 if s > 0 else 0))

    # ragged holes: their corners (across, along) in the cell they are torn in
    RENTS = (((0.46, 0.08), (0.72, 0.3), (0.56, 0.5), (0.8, 0.74), (0.4, 0.92), (0.2, 0.46)),
             ((0.6, 0.12), (0.84, 0.46), (0.62, 0.62), (0.52, 0.9), (0.24, 0.66), (0.38, 0.4)),
             ((0.34, 0.14), (0.7, 0.2), (0.78, 0.6), (0.5, 0.88), (0.42, 0.58), (0.16, 0.48)))

    @staticmethod
    def rent(ring, corners, vs, ws, gu, gv, t):
        """The skin round a ragged hole in the cell `ring`: its corners join the lists (their edge burnt: t 1), its faces are returned."""
        square = ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0))
        inner = []
        for x, y in corners:
            k = [(1 - x) * (1 - y), (1 - x) * y, x * y, x * (1 - y)]
            inner.append(len(vs))
            vs.append(sum(q * vs[v] for q, v in zip(k, ring)))
            w = {}
            for q, v in zip(k, ring):
                for bone, share in ws[v].items():
                    w[bone] = w.get(bone, 0.0) + q * share
            ws.append(w)
            for lst in (gu, gv):
                lst.append(sum(q * lst[v] for q, v in zip(k, ring)))
            t.append(1.0)
        cx, cy = (sum(c[i] for c in corners) / len(corners) for i in (0, 1))
        out = sorted((math.atan2(y - cy, x - cx), v) for (x, y), v in zip(square, ring))
        hole = sorted((math.atan2(y - cy, x - cx), v) for (x, y), v in zip(corners, inner))
        fs, a, b = [], 0, 0
        n, m = len(out), len(hole)
        while hole[b % m][0] < out[0][0] and b < m - 1:  # start abreast
            b += 1
        b0 = b

        def at(lst, i):
            return lst[i % len(lst)][0] + 2 * math.pi * (i // len(lst))

        while a < n or b < b0 + m:
            if b >= b0 + m or (a < n and at(out, a + 1) <= at(hole, b + 1)):
                fs.append((out[a % n][1], out[(a + 1) % n][1], hole[b % m][1]))
                a += 1
            else:
                fs.append((out[a % n][1], hole[(b + 1) % m][1], hole[b % m][1]))
                b += 1
        return fs

    def gusset(self, s, w):
        """The small skins before the elbow and behind the upper arm."""
        t = 'L' if s < 0 else 'R'
        a1, a2 = 'WingA1' + t, 'WingA2' + t
        r, e, wr, bk = w['root'], w['elbow'], w['wrist'], w['back']
        front = r + V((s * 0.0, 0.1, -0.03))
        mid = (front + wr) / 2 + V((-s * 0.02, -0.09, -0.02))
        half = (r + bk) / 2 + V((s * 0.0, 0, 0.02))
        rim = [self.patch(s, 3, 1.0, v) for v in self.ROWS]  # the flight skin's own edge: no gap in flight
        lots = (([front, mid, wr, e, r], [(0, 1, 4), (1, 3, 4), (1, 2, 3)],
                 [{'Chest': 0.8, a1: 0.2}, {a1: 0.6, a2: 0.4}, {a2: 1}, {a1: 0.5, a2: 0.5}, {'Chest': 0.6, a1: 0.4}], [0, 0.4, 1, 0.7, 0], 4),
                ([r, half] + [p for p, _ in rim], [(0, 2, 3), (0, 3, 1)] + [(1, i + 2, i + 3) for i in range(1, len(rim) - 1)],
                 [{'Chest': 0.6, a1: 0.4}, {'Chest': 1}] + [x for _, x in rim], [0, 0.5, *self.ROWS], 5))
        for vs, fs, ws, gv, panel in lots:
            for back in (0, 1):
                d = -UP if back else UP
                self.put(SKINW, 'Chest', [V(v) + d * 0.003 for v in vs], fs, lambda q, d=d: d, None, w=ws, gu=0.5, gv=gv, t=0.3, x=panel, bk=back,
                         gid=panel + 10 * back + (20 if s > 0 else 0))

    # ------------------------------------------------------------------------------------------- scales, plates, spines

    def hide(self):
        T = self.trunk
        q_of = lambda y0, y1: (lambda c: (c.min(), c.max()))(T.q[(T.p[:, 1] < y0) & (T.p[:, 1] > y1)])  # noqa: E731
        rng = np.random.default_rng(4)
        n = T.around
        wing = [self.wing(s)['root'] for s in (-1, 1)]
        end = float(np.interp(4.0, np.arange(6), [np.interp(-p[1], -T.p[:, 1], T.q) for p in self.TAIL]))
        for row in range(2, int(end)):
            c, d, sd, top, r = T.frame(row)
            tail = c[1] < -0.8
            for col in range(-n // 2, n // 2):
                a = 2 * math.pi * (col - 0.5 * (row % 2)) / n
                deg = abs(math.degrees(a))
                lim = 80 if tail else 104 if c[1] < 0.42 else 118
                if deg < 9 or deg > lim or (tail and row % 2 and r < 0.09):
                    continue
                p = self.surface(c, top * math.cos(a) + sd * math.sin(a))
                if any(abs(self.strap_at(p, k)) < 0.075 for k in (0, 1)) or min(np.linalg.norm((p - w) * V((1, 0.8, 1))) for w in wing) < 0.15:
                    continue
                if abs(p[0]) < 0.12 and -0.06 < p[1] < 0.42 and p[2] > 1.2:
                    continue  # the saddle's pad
                w = 2 * math.pi * np.linalg.norm(p - c) / n
                big = rng.uniform(0.92, 1.12)
                self.kite(p, d, self.normal(p), w * 1.5 * big, w * 0.98 * big, rng.uniform(0.1, 0.2) + 0.1 * tail, row * 37 + col % n)
        # the shoulders and the haunches
        for key, L in self.limbs.items():
            s = -1 if key[1] == 'L' else 1
            hind = key[0] == 'h'
            for row in range(0 if hind else 1, 6 if hind else 5):
                c, d, sd, top, r = L.frame(row + 0.5)
                for a in (-46, -10, 26, 62) if row % 2 else (-28, 8, 44):
                    a = math.radians(a + 6)
                    p = self.surface(c, X * s * math.cos(a) - np.cross(d, X) * math.sin(a), 0.4)
                    if self.sample(p[None] + X * s * 0.03)[0] < 0.015 or abs(self.strap_at(p, 1)) < 0.09:
                        continue
                    if not hind and p[2] < self.leg(s)['elbow'][2] + 0.07:
                        continue  # the forearm wears its own
                    k = 1.0 - 0.09 * row
                    self.kite(p, d + V((0, -0.35, 0)), self.normal(p), 0.145 * k, 0.1 * k, rng.uniform(0.08, 0.16), 900 + row * 11 + int(math.degrees(a)))
        side(self.bracers)
        self.belly(T)
        self.spines(T)

    def bracers(self, s):
        """Overlapping scales down a foreleg, from the elbow to the wrist, its front broken into steps, and down a hind shank."""
        j = self.leg(s)
        d = unit(j['wrist'] - j['elbow'])
        face = unit(V((s * 0.42, 0.9, 0.0)) - d * (V((s * 0.42, 0.9, 0.0)) @ d))
        for i, (h, a, ln, wd) in enumerate(((-0.1, 60, 0.145, 0.108), (-0.05, -6, 0.147, 0.115), (0.12, -48, 0.13, 0.1), (0.14, 34, 0.135, 0.105),
                                            (0.27, -8, 0.135, 0.108), (0.36, 62, 0.13, 0.1), (0.42, -54, 0.12, 0.095), (0.47, 24, 0.13, 0.1),
                                            (0.6, -16, 0.12, 0.095), (0.7, 44, 0.115, 0.088), (0.78, -50, 0.108, 0.082), (0.88, 4, 0.11, 0.085))):
            c = j['elbow'] + (j['wrist'] - j['elbow']) * h
            p = self.surface(c, turn(face, d, s * a), 0.3)
            self.kite(p, d, self.normal(p), ln, wd, 0.2, 1700 + 13 * i + (s > 0), keel=0.28)
        d = unit(j['elbow'] - j['shoulder'])  # the shoulder's front, bare in v1
        face = unit(V((s * 0.4, 0.9, 0.0)) - d * (V((s * 0.4, 0.9, 0.0)) @ d))
        for i, (h, a) in enumerate(((0.1, 8), (0.24, -34), (0.28, 46), (0.4, 6), (0.54, -36), (0.58, 46), (0.72, 4), (0.86, 48), (0.88, -36))):
            p = self.surface(j['shoulder'] + (j['elbow'] - j['shoulder']) * h, turn(face, d, s * a), 0.4)
            if min(abs(self.strap_at(p, k)) for k in (0, 1)) > 0.075:
                self.kite(p, d, self.normal(p), 0.13, 0.1, 0.16, 1900 + 17 * i + (s > 0), keel=0.24)
        for k, (a, b, spots) in enumerate((('knee', 'hock', ((0.02, 4), (0.2, 58), (0.26, -36), (0.44, 16), (0.66, 56), (0.72, -20))),
                                           ('hock', 'hball', ((0.16, 30), (0.5, 0))))):
            d = unit(j[b] - j[a])
            face = unit(V((s * 0.6, 0.8, 0.0)) - d * (V((s * 0.6, 0.8, 0.0)) @ d))
            for i, (h, deg) in enumerate(spots):
                p = self.surface(j[a] + (j[b] - j[a]) * h, turn(face, d, s * deg), 0.3)
                size = 1 - 0.22 * (k + h)
                self.kite(p, d, self.normal(p), 0.14 * size, 0.108 * size, 0.18, 2100 + 40 * k + 19 * i + (s > 0), keel=0.28)

    def belly(self, T):
        """Overlapping plates of old gold from the throat to under the tail."""
        q = 1.2
        end = float(np.interp(1.2, -T.p[:, 1], T.q))
        i = 0
        while q < end:
            c, d, sd, top, r = T.frame(q)
            ln = r * 0.62
            c2, d2, sd2, top2, r2 = T.frame(q + ln / (2 * math.pi * r / T.around * 0.92) * 1.45)
            span = 40 if r < 0.2 else 34
            vs, gv, gu = [], [], []
            for k, (cc, tt, off) in enumerate(((c, top, -0.012), ((c + c2) / 2, unit(top + top2), 0.02), (c2, top2, 0.034))):
                for j in range(5):
                    a = math.radians(-span + span * j / 2) * (0.86 if k == 2 and j in (0, 4) else 1.0)
                    p = self.surface(cc, -tt * math.cos(a) + X * math.sin(a))
                    o = off * (1 - 0.75 * abs(j - 2) / 2) - (0.01 if j in (0, 4) else 0)
                    vs.append(p + self.normal(p) * o)
                    gv.append(k / 2)
                    gu.append(j / 4)
            fs = [(k * 5 + j, k * 5 + j + 1, k * 5 + 6 + j, k * 5 + 5 + j) for k in range(2) for j in range(4)]
            i += 1
            self.put(PLATE, 'Chest', vs, fs, lambda q_, c=c: q_ - c, None, gid=-1, gu=gu, gv=gv, t=float(T.frame(q)[0][2]), x=i)
            q += ln / (2 * math.pi * r / T.around * 0.92)

    def spines(self, T):
        """Blades down the neck, the hips and the tail; the tail's spear."""
        end = T.q[-1]
        q, i = 1.6, 0
        while q < end - 5:
            c, d, sd, top, r = T.frame(q)
            i += 1
            saddle = -0.2 < c[1] < 0.42 or min(abs(self.strap_at(c + top * r, k)) for k in (0, 1)) < 0.07
            h = (0.2 if c[1] > 0.4 else 0.17 if c[1] > -0.9 else 0.06 + r * 0.75) * (1.12 if i % 2 else 0.82)
            if not saddle:
                p = self.surface(c, top) - top * 0.015
                b = h * 0.46
                vs = [p - d * b * 0.8, p + X * 0.03, p + d * b, p - X * 0.03, p + top * h + d * h * 0.72]
                self.put(HORN, 'Chest', vs, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], lambda q_, p=p, d=d: (q_ - p) * V((8, 1, 1)), 20, gid=-6, w=None,
                         t=[0, 0, 0, 0, 1])
                self.roots.append((self.parts[-1][0], p))
            q += max(0.9, h * 0.95 / (2 * math.pi * r / T.around * 0.92))
        tl = self.tail()
        d = unit(tl[-1] - tl[-2])
        nrm = np.cross(d, X)
        e = tl[-1]
        # a leaf of horn, thick along its middle rib and sharp at its edges, growing out of the tail's scales
        rib = [(-0.13, 0.032), (0.03, 0.062), (0.2, 0.034), (0.4, 0.0)]  # (along, the rib's height)
        rim = [(-0.13, 0.03), (-0.035, 0.175), (0.09, 0.085), (0.21, 0.07), (0.4, 0.0)]  # (along, out to the side)
        for s in (-1, 1):
            for up in (-1, 1):
                vs = [e + d * y + nrm * up * z for y, z in rib] + [e + d * y + X * s * x for y, x in rim[:-1]]
                fs = [(0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (6, 7, 2), (2, 7, 3)]
                self.put(HORN, 'Tail5', vs, fs, lambda q_, g=nrm * up + X * s * 0.3: g, 20, t=[(q[0] + 0.13) / 0.53 for q in rib + rim[:-1]], x=[0] * 4 + [1] * 4, gid=7)
        for i in (3, 4):
            for s in (-1, 1):
                p = tl[i] + X * s * self.TAIL_R[i] * 0.7
                self.rod(HORN, f'Tail{i + 1}', [p, p + X * s * 0.09 - V((0, 0.1, 0))], [0.02, 0.0], 3)

    def claws(self, s):
        t = 'L' if s < 0 else 'R'
        for bone, a, b in self.toes(s):
            d = unit((b - a) * V((1, 1, 0)))
            self.rod(HORN, bone + t, [b + d * 0.005 + UP * 0.012, b + d * 0.055 + UP * 0.012, b + d * 0.12 - UP * 0.03], [0.026, 0.02, 0.0], 4)
        j = self.leg(s)
        for p, bone in ((j['elbow'], 'Fore'), (j['hock'], 'Foot')):
            self.rod(HORN, bone + t, [p - V((0, 0.03, 0)), p + V((s * 0.02, -0.16, 0.07))], [0.032, 0.0], 4)

    # -------------------------------------------------------------------------------------------------------- the gear

    STRAPS = (((0, 0.41, 1.3), (0, 0.72, 0.69), 0.082), ((0, -0.03, 1.12), (0, 0.985, -0.17), 0.088))  # centre, axis, width

    def strap_at(self, p, k):
        c, ax, _ = self.STRAPS[k]
        return float((V(p) - V(c)) @ unit(ax))

    def ring(self, c, axis, R, r, bone, seg=10, sides=4, gid=-2, w=None):
        ax = unit(axis)
        u = unit(np.cross(ax, (0.2, 0.3, 1)))
        v = np.cross(ax, u)
        vs = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rad = u * math.cos(a) + v * math.sin(a)
            vs += [c + rad * (R + r * math.cos(b)) + ax * r * 1.6 * math.sin(b) for b in (math.pi * 2 * (k + 0.5) / sides for k in range(sides))]
        fs = [(i * sides + k, i * sides + (k + 1) % sides, ((i + 1) % seg) * sides + (k + 1) % sides, ((i + 1) % seg) * sides + k)
              for i in range(seg) for k in range(sides)]

        def out(q):
            e = q - c
            return q - (c + unit(e - ax * (e @ ax)) * R)

        self.put(METAL, bone, vs, fs, out, 50, gid=gid, w=w, gv=0.5)

    def strap(self, k, sides=16, off=0.034):
        c, ax, width = self.STRAPS[k]
        c, ax = V(c), unit(ax)
        up = np.cross(X, ax)
        up = up if up[2] > 0 else -up
        vs, gu, gv = [], [], []
        ln = 0.0
        prev = None
        for i in range(sides + 1):
            a = 2 * math.pi * i / sides
            d = X * math.sin(a) + up * math.cos(a)
            row = [self.surface(c + ax * h * width, d, 0.42) for h in (-0.5, 0, 0.5)]
            ln += 0 if prev is None else np.linalg.norm(row[1] - prev)
            prev = row[1]
            for p, g, o in zip(row, (0, 0.5, 1), (off * 0.72, off, off * 0.72)):
                vs.append(p + d * o)
                gu.append(ln)
                gv.append(g)
        fs = [(i * 3 + q, i * 3 + q + 1, i * 3 + q + 4, i * 3 + q + 3) for i in range(sides) for q in range(2)]
        for g, sg in ((0, -1), (2, 1)):  # the leather's cut edge
            b = len(vs)
            for i in range(sides + 1):
                p = vs[i * 3 + g]
                vs.append(p - unit(p - c) * 0.03)
                gu.append(gu[i * 3 + g])
                gv.append(gv[g])
            fs += [(i * 3 + g, i * 3 + 3 + g, b + i + 1, b + i) for i in range(sides)]
        self.put(LEATHER, 'Chest', vs, fs, lambda q: (q - c) - ax * ((q - c) @ ax) * 0.2 + ax * ((q - c) @ ax) * 1.2, 50, gid=-1, gu=gu, gv=gv)
        return c, ax, up

    def band(self, pts, normals, width, off=0.03, tips=False):
        """A strap along the points on the skin."""
        vs, gu, gv = [], [], []
        ln = 0
        for i, (p, n) in enumerate(zip(pts, normals)):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            sd = unit(np.cross(d, n))
            ln += np.linalg.norm(p - pts[i - 1]) if i else 0
            w = width[i] if isinstance(width, (list, tuple)) else width
            for x, o in ((-0.5, 0.002), (-0.5, off * 0.8), (0, off), (0.5, off * 0.8), (0.5, 0.002)):
                vs.append(p + sd * x * w + n * o)
                gu.append(ln)
                gv.append(x + 0.5)
        fs = [(i * 5 + q, i * 5 + q + 1, i * 5 + q + 6, i * 5 + q + 5) for i in range(len(pts) - 1) for q in range(4)]
        mid = sum(pts) / len(pts)
        nm = unit(sum(normals))
        self.put(LEATHER, 'Chest', vs, fs, lambda q: (q - mid) * 0.02 + nm, 60, gid=-1, gu=gu, gv=gv)

    def buckle(self, p, n, along, w, h):
        """A brass frame round the strap with its tongue."""
        n, along = unit(n), unit(along)
        along = unit(along - n * (along @ n))
        ac = np.cross(n, along)
        r = 0.013
        vs, fs = [], []
        for (a, b), z in (((h, w), 0.0), ((h, w), 1.0), ((h - 0.024, w - 0.024), 1.0), ((h - 0.024, w - 0.024), 0.0)):
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vs.append(p + along * x * a / 1 + ac * y * b + n * (z * r * 2 - 0.004))
        fs = [(k * 4 + i, k * 4 + (i + 1) % 4, k * 4 + 4 + (i + 1) % 4, k * 4 + 4 + i) for k in range(3) for i in range(4)]
        cen = V(p)
        mids = [cen + along * x * (h - 0.012) + ac * y * (w - 0.012) + n * r * 0.6 for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))]
        self.put(METAL, 'Chest', vs, fs, lambda q: (q - min(mids, key=lambda m: np.linalg.norm(m - q))) + n * 0.002, 30, gid=-3, gv=0.5)
        self.roots.append((self.parts[-1][0], cen))
        self.rod(METAL, 'Chest', [p - along * h + n * 0.012, p + along * h * 1.1 + n * 0.026], [0.011, 0.009], 4, gid=-3)
        self.roots.append((self.parts[-1][0], cen))

    def boss(self, p, n, r, up, sides=10, spikes=False):
        """A round brass boss with a raised rim; `up` turns its engraved flame."""
        n = unit(n)
        up = unit(V(up) - n * (V(up) @ n))
        rt = np.cross(up, n)
        vs, gu, gv = [], [], []
        for rr, h in ((1.0, -0.1), (0.98, 0.2), (0.8, 0.24), (0.7, 0.12)):
            for i in range(sides):
                a = 2 * math.pi * i / sides
                q = rt * math.cos(a) + up * math.sin(a)
                vs.append(p + q * r * rr + n * r * h)
                gu.append(q @ rt * rr)
                gv.append(q @ up * rr)
        vs.append(p + n * r * 0.26)
        gu.append(0)
        gv.append(0)
        fs = [(m * sides + i, m * sides + (i + 1) % sides, (m + 1) * sides + (i + 1) % sides, (m + 1) * sides + i) for m in range(3) for i in range(sides)]
        fs += [(3 * sides + i, 3 * sides + (i + 1) % sides, 4 * sides) for i in range(sides)]
        self.put(METAL, 'Chest', vs, fs, lambda q: (q - p) * 0.4 + n * r * 0.3, 40, gid=-4, gu=gu, gv=gv)
        self.roots.append((self.parts[-1][0], V(p)))

    def gear(self):
        (c0, a0, u0), (c1, a1, u1) = self.strap(0), self.strap(1)
        # the pad between the wings with its boss: the harness' sign for the one who walks behind
        pts, nrm = [], []
        for y in np.linspace(0.27, -0.03, 5):
            p = self.surface((0, y, 1.12), (0, 0.25 * (y > 0.3), 1))
            pts.append(p)
            nrm.append(self.normal(p))
        self.band(pts, nrm, [0.16, 0.24, 0.28, 0.25, 0.18], 0.045)
        self.boss(pts[2] + nrm[2] * 0.05, nrm[2] + V((0, -0.25, 0)), 0.108, (0, 1, 0))
        # the breast strap from the collar to the girth, the plate on it
        pts, nrm = [], []
        for k in np.linspace(0, 1, 6):
            c = c0 * (1 - k) + c1 * k
            d = unit(-u0 * (1 - k) - u1 * k)
            p = self.surface(c, d, 0.5)
            pts.append(p)
            nrm.append(self.normal(p))
        self.band(pts, nrm, 0.08, 0.05)
        p, n = pts[1] + nrm[1] * 0.045, nrm[1]
        dn = unit(pts[2] - pts[0])
        rt = np.cross(dn, n)
        q = lambda x, y, z: p + (rt * x + dn * y) * 1.2 + n * z * 1.25  # noqa: E731
        shape = [(-0.115, -0.1), (0, -0.075), (0.115, -0.1), (0.105, 0.05), (0, 0.175), (-0.105, 0.05)]
        vs = [q(x, y, 0.0) for x, y in shape] + [q(x, y, 0.028) for x, y in shape] + [q(x * 0.78, y * 0.78 + 0.004, 0.034) for x, y in shape] + [q(0, 0.02, 0.06)]
        gu = [x / 0.115 for x, y in shape] * 2 + [x * 0.78 / 0.115 for x, y in shape] + [0]
        gv = [-y / 0.115 for x, y in shape] * 2 + [-y * 0.78 / 0.115 for x, y in shape] + [0]
        fs = [(m * 6 + i, m * 6 + (i + 1) % 6, m * 6 + 6 + (i + 1) % 6, m * 6 + 6 + i) for m in range(2) for i in range(6)] + [(12 + i, 12 + (i + 1) % 6, 18) for i in range(6)]
        self.put(METAL, 'Chest', vs, fs, lambda e: (e - p) * 0.6 + n * 0.02, 25, gid=-5, gu=gu, gv=gv)
        self.roots.append((self.parts[-1][0], V(p)))
        # buckles on both sides, rivets, a pouch on the right flank and a coil of rope on the left
        for (c, ax, up), a_ in (((c0, a0, u0), 62), ((c1, a1, u1), 78)):
            for s in (-1, 1):
                a = math.radians(a_) * s
                d = X * math.sin(a) + up * math.cos(a)
                e = self.surface(c, d, 0.42)
                along = np.cross(ax, d)
                self.buckle(e + d * 0.036, d, along, 0.06, 0.044)
        for s in (-1, 1):
            for a_ in (28, 118, 150):
                a = math.radians(a_) * s
                d = X * math.sin(a) + u1 * math.cos(a)
                e = self.surface(c1, d, 0.42) + d * 0.03
                self.rod(METAL, 'Chest', [e, e + d * 0.018], [0.02, 0.013], 5, gid=-3, hint=ax)
                self.roots.append((self.parts[-1][0], e))
            a = math.radians(104) * s
            d = X * math.sin(a) + u1 * math.cos(a)
            e = self.surface(c1, d, 0.42) + d * 0.075
            f, z = -a1, unit(np.cross(d, a1) * (1 if np.cross(d, a1)[2] > 0 else -1))
            box = [e + d * o * 0.052 + f * (x * w + 0.045) + z * (y * h) for o, w, h in ((-1, 0.095, 0.1), (0.7, 0.095, 0.1), (1.2, 0.07, 0.07)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            fs = [(k * 4 + i, k * 4 + (i + 1) % 4, k * 4 + 4 + (i + 1) % 4, k * 4 + 4 + i) for k in range(2) for i in range(4)] + [(8, 9, 10, 11)]
            cc = sum(box) / len(box)
            self.put(LEATHER, 'Chest', box, fs, lambda q_, cc=cc: q_ - cc, 40, gid=-3, gu=[0, 0.2] * 6, gv=[0.1, 0.1, 0.9, 0.9] * 3)
            self.roots.append((self.parts[-1][0], cc))
            o1 = e + d * 0.045 + f * 0.045
            flap = [o1 + f * x * 0.1 + z * y + d * o for x, y, o in ((-1, 0.108, -0.09), (1, 0.108, -0.09), (1, 0.104, 0.012), (-1, 0.104, 0.012), (0.8, -0.02, 0.03), (-0.8, -0.02, 0.03), (0, -0.055, 0.03))]
            self.put(LEATHER, 'Chest', flap, [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6)], lambda q_, cc=cc: q_ - cc, 40, gid=-3, gu=[0, 0.2, 0.2, 0, 0.2, 0, 0.1],
                     gv=[0.02, 0.02, 0.4, 0.4, 0.04, 0.04, 0.02], x=1)
            self.roots.append((self.parts[-1][0], cc))
            self.rod(METAL, 'Chest', [o1 - z * 0.03 + d * 0.025, o1 - z * 0.03 + d * 0.045], [0.022, 0.014], 5, gid=-3, hint=z)
            self.roots.append((self.parts[-1][0], cc))

    # ------------------------------------------------------------------------------------------------------- assembly

    def extras(self):
        self.parts, self.sc, self.wtab, self.roots, self.holes = [], [], [{}], [], []
        for s, t in ((-1, 'L'), (1, 'R')):
            self.parts.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Head', segments=12, rings=9, keep_deg=75))
            self.parts.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.07, self.gaze(s), 'Lid' + t, open_deg=self.LID, segs=8, rings=5))
        self.head()
        side(self.wings)
        self.hide()
        side(self.claws)
        self.gear()
        for k, (o, p) in enumerate(self.roots):  # rigid pieces on the skin: their bone is the skin's under their root
            o.data.attributes['bk'].data.foreach_set('value', np.full(len(o.data.vertices), 1000.0 + k, dtype=np.float32))
        return self.parts

    @staticmethod
    def attr(me, key):
        out = np.zeros(len(me.vertices), dtype=np.float32)
        me.attributes[key].data.foreach_get('value', out)
        return out

    def skin(self, pet, bone, part, w):
        """Scales and fittings take the skin's weights at their root, plates and straps the skin's under each vertex, the
        wings' skins their own blend of the fingers. Bakes `vao`, the whole mesh's occlusion per vertex."""
        me = pet.data
        co = pk.coords(pet)
        names = [b.name for b in self.skeleton()]
        gid, bk, wid = (np.round(self.attr(me, k)).astype(int) for k in ('gid', 'bk', 'wid'))
        body = np.nonzero(part == cr.PART_BODY)[0]
        tree = KDTree(len(body))
        for i in body:
            tree.insert(Vector(co[i]), int(i))
        tree.balance()

        def near(p, k=5):
            hits = tree.find_n(Vector(p), k)
            ws = V([1 / (h[2] + 0.01) for h in hits])
            v = sum(x * w[h[1]] for x, h in zip(ws, hits)) / ws.sum()
            return v

        out = w.copy()
        for i in np.nonzero((gid == -1) & (part != 0))[0]:
            out[i] = near(co[i])
        for g, sc in enumerate(self.sc, 1):
            own = (part == SCALES) & (gid == g)
            if sc['bone']:
                out[own] = [float(b == sc['bone']) for b in names]
            else:
                out[own] = near(sc['base'])
        for k, (_, p) in enumerate(self.roots):
            out[(bk == 1000 + k) & (part != 0)] = near(p, 8)
        for i in np.nonzero(wid > 0)[0]:
            out[i] = 0
            for nm, v in self.wtab[wid[i]].items():
                out[i, names.index(nm)] = v
        order = np.argsort(-out, axis=1)
        cut = np.zeros_like(out)
        rows = np.arange(len(out))[:, None]
        cut[rows, order[:, :4]] = out[rows, order[:, :4]]
        cut[cut < 0.02] = 0
        out = cut / cut.sum(axis=1, keepdims=True)
        self.rest = {'co': co.copy(), 'part': part.copy(), 'gid': gid, 't': self.attr(me, 't')}

        bvh = BVHTree.FromPolygons([tuple(c) for c in co], [tuple(p.vertices) for p in me.polygons])
        nrm = np.empty(len(co) * 3, dtype=np.float32)
        me.vertex_normals.foreach_get('vector', nrm)
        nrm = nrm.reshape(-1, 3)
        k = np.arange(24) + 0.5
        phi = math.pi * (1 + 5 ** 0.5) * k
        z = np.sqrt(k / 24)
        rad = np.sqrt(1 - z * z)
        dirs = np.stack([rad * np.cos(phi), rad * np.sin(phi), z], axis=1)
        vao = np.ones(len(co), dtype=np.float32)
        for i in range(len(co)):
            m = sdf.rot_between((0, 0, 1), nrm[i]) if np.linalg.norm(nrm[i]) > 0.5 else np.eye(3)
            o = Vector(co[i] + nrm[i] * 0.012)
            hit = 0.0
            for d in dirs @ m.T:
                h = bvh.ray_cast(o, Vector(d), 0.26)
                if h[0] is not None:
                    hit += 1 - h[3] / 0.26 * 0.6
            vao[i] = 1 - hit / len(dirs)
        me.attributes.new('vao', 'FLOAT', 'POINT').data.foreach_set('value', vao)
        return out

    def own_uv(self, bm, uvl):
        """A scale unfolds whole; each skin of a wing is one flat sheet."""
        L = {k: bm.verts.layers.float.get(k) for k in ('gid', 'bk', 'gu', 'gv', 'x')}
        pl = bm.verts.layers.int.get('part')
        a3 = a2 = 0.0
        for f in bm.faces:
            if f.verts[0][pl] == cr.PART_BODY:
                p = [l[uvl].uv for l in f.loops]
                a3 += f.calc_area()
                a2 += abs((p[1] - p[0]).cross(p[2] - p[0])) / 2
        k = math.sqrt(a2 / a3)
        w = {s: self.wing(s) for s in (-1, 1)}
        for f in bm.faces:
            v0 = f.verts[0]
            pt = v0[pl]
            if pt == METAL and round(v0[L['gid']]) in (-4, -5) or pt == MOUTH:  # the signs and the embers: finer
                for l in f.loops:
                    l[uvl].uv *= 1.7
            if pt == SCALES:
                g = round(v0[L['gid']])
                sc = self.sc[g - 1]
                sd = np.cross(sc['f'], sc['n'])
                o = Vector((10 + g % 40, 10 + g // 40))
                for l in f.loops:
                    q = V(l.vert.co) - sc['base']
                    l[uvl].uv = o + Vector((q @ sd, q @ sc['f'])) * k * 0.85
            elif pt == SKINW:
                g = round(v0[L['gid']])
                o = Vector((10 + 4 * (g % 12), -10 - 4 * (g // 12)))
                s = 1 if v0.co.x > 0 else -1
                for l in f.loops:
                    q = V(l.vert.co)
                    if g < 100:
                        ax = unit(w[s]['f2'] - w[s]['root'])
                        nn = unit(np.cross(ax, V((0, 1.0, 0.25))))
                        ay = np.cross(nn, ax)
                        uv = Vector((q @ ax, q @ ay)) * 0.8
                    else:
                        uv = Vector((q[0], q[2] - 0.4 * q[1])) * 0.9
                    l[uvl].uv = o + uv * k

    # --------------------------------------------------------------------------------------------------------- paint

    def cells(self, ctx, P, m):
        """The painted scales of the skin's texels `m`: trunk, limbs."""
        t, x, num = self.trunk.cells(P)
        for key, L in self.limbs.items():
            names = ('Arm', 'Fore', 'Paw') if key[0] == 'f' else ('Thigh', 'Shin', 'Foot')
            sel = ctx.w(*[n + key[1] for n in names])[m] > 0.5
            if sel.any():
                a, b, c = L.cells(P[sel])
                t[sel], x[sel], num[sel] = a, b, c + 5000
        return t, x, num

    def relief(self, t, x):
        ax = np.abs(x)
        rim = np.minimum((1 - t) * 2.2, np.clip(1.15 - ax - np.clip(t - 0.5, 0, 1) * 1.6, 0, 1) * 1.6)
        return (0.25 + 0.75 * t) * tx.smooth(0.0, 0.28, rim) + 0.25 * tx.smooth(0.22, 0.0, ax)

    def fur(self, ctx):
        P = ctx.P
        n = np.zeros((ctx.n, 3))
        n[:, 2] = 1
        body = ctx.part == cr.PART_BODY
        self.ct, self.cx, self.cn = np.zeros(ctx.n), np.zeros(ctx.n), np.zeros(ctx.n)
        self.ct[body], self.cx[body], self.cn[body] = self.cells(ctx, P[body], body)
        sub = cr.Ctx(ctx.names, ctx.bones, P[body], ctx.N[body], ctx.T[body], ctx.B[body], ctx.part[body], ctx.W[body], {}, None, None, None)
        one = np.ones(sub.n, dtype=bool)
        nn, h = tx.tangent_normals(lambda p: self.relief(*self.cells(sub, p, one)[:2]), sub.P, sub.N, sub.T, sub.B, 0.003, 0.014)
        n[body] = nn
        self.h = np.zeros(ctx.n)
        self.h[body] = h
        # the head: small plates; horns: rings; wings' skin: wrinkles; leather: grain
        for part, f, s in ((HEAD, 'plates', 0.010), (HORN, 'rings', 0.006), (SKINW, 'creases', 0.010), (LEATHER, 'grain', 0.004), (PLATE, 'grain', 0.004),
                           (RIB, 'plates', 0.007), (METAL, 'grain', 0.003)):
            m = ctx.part == part
            if not m.any():
                continue

            def height(p, f=f, m=m):
                if f == 'plates':
                    a, b = tx.worley(p, 21.0, seed=5)
                    return tx.smooth(0.0, 0.32, b - a)
                if f == 'rings':
                    return 0.5 * np.sin(ctx.f['t'][m] * 60) + 0.5 * tx.vnoise(p * 60)
                if f == 'creases':
                    return tx.vnoise(p * V((9, 26, 9))) + 0.5 * tx.vnoise(p * V((22, 60, 22)))
                return tx.vnoise(p * 70) + 0.6 * tx.vnoise(p * 24)

            a, h = tx.tangent_normals(height, P[m], ctx.N[m], ctx.T[m], ctx.B[m], 0.003, s)
            n[m] = a
            self.h[m] = h
        ctx.furh = self.h
        return n / np.linalg.norm(n, axis=1)[:, None]

    @staticmethod
    def rnd(num, k=1.0):
        return np.modf(np.abs(np.sin(num * 12.9898 * k + 4.1) * 43758.5453))[0]

    def ember(self, k):
        """Coal to white heat for k 0..1."""
        h = tx.hexc
        c = tx.mix(np.tile(h('#3A1208'), (len(k), 1)), h('#D9540C'), tx.smooth(0.08, 0.42, k))
        c = tx.mix(c, h('#FF8A1E'), tx.smooth(0.35, 0.68, k))
        return tx.mix(c, h('#FFE48A'), tx.smooth(0.68, 1.0, k))

    def paint(self, ctx):
        P, N, h = ctx.P, ctx.N, tx.hexc
        tile = lambda c: np.tile(h(c), (ctx.n, 1))  # noqa: E731
        t, x, gu, gv, bk = (ctx.f[k] for k in ('t', 'x', 'gu', 'gv', 'bk'))
        gid = np.round(ctx.f['gid']).astype(int)
        n1 = tx.fbm(P, 3.0, 3)
        n2 = tx.fbm(P, 16.0, 2, seed=6)
        part = ctx.part
        body, sc = part == cr.PART_BODY, part == SCALES
        # one coat for the skin and the solid scales: bottle green, darker above, mossy towards the belly
        num = self.cn.copy()
        tab = V([0.0] + [s['num'] for s in self.sc])
        num[sc] = tab[np.clip(gid[sc], 0, len(self.sc))]
        st, sx = np.where(sc, t, self.ct), np.where(sc, x, self.cx)
        r1, r2 = self.rnd(num), self.rnd(num, 1.7)
        green = tx.mix(tile(self.GREEN), h(self.DARK), tx.smooth(0.15, 0.95, N[:, 2]) * 0.55)
        green = tx.mix(green, h(self.MOSS), tx.smooth(0.1, -0.7, N[:, 2]) * 0.6)
        limb = np.clip(ctx.group('Fore') + ctx.group('Paw') + ctx.group('Shin') + ctx.group('Foot'), 0, 1)
        green = tx.mix(green, h(self.DARK), limb * np.where(sc, 0.0, 0.6))
        green = green * (1 + 0.2 * (r1 - 0.5) + 0.12 * n1)[:, None]
        green = tx.mix(green, h('#8E7A3A'), (r2 > 0.86) * 0.4)
        ax = np.abs(sx)
        breast = tx.smooth(0.12, 0.34, P[:, 1]) * tx.smooth(1.62, 1.42, P[:, 2]) * tx.smooth(0.82, 0.98, P[:, 2])  # darker under the pale head
        green = tx.mix(green, h(self.EDGE), breast * np.where(sc, 0.15, 0.42))
        rim = np.minimum((1 - st) * 1.9, np.clip(1.15 - ax - np.clip(st - 0.5, 0, 1) * 1.6, 0, 1) * 1.5)
        coat = green * (0.62 + 0.62 * tx.smooth(0.05, 0.75, st))[:, None]
        coat = tx.mix(coat, h(self.MOSS), tx.smooth(0.45, 0.8, st) * tx.smooth(0.3, 0.0, ax) * 0.5)  # the keel catches light
        coat = tx.mix(coat, h(self.EDGE), tx.smooth(0.24, 0.05, rim) * np.where(sc, 0.75, 0.9))
        coat = tx.mix(coat, h(self.EDGE), (sc & (P[:, 2] > self.H[2] + 0.06)) * 0.35)  # on the brow: the crown's own green
        col = coat.copy()
        # the skin between the plates of the throat glows
        q, ang = self.trunk.coords(P)
        front = tx.smooth(1.9, 2.45, np.abs(ang)) * np.clip(ctx.w('Neck1', 'Neck2', 'Chest', 'Hips', 'Spine1') + ctx.group('Tail'), 0, 1)
        gold = tile(self.GOLD) * (1 + 0.16 * n2)[:, None]
        col = np.where(body[:, None], tx.mix(col, gold * 0.6, front), col)
        heat = tx.smooth(1.18, 1.62, P[:, 2]) * tx.smooth(2.04, 1.94, P[:, 2])
        glow = body * front * heat
        side_ = body * heat * tx.smooth(1.5, 2.1, np.abs(ang)) * (1 - front)  # the scales beside it are charred, their joints lit
        col = tx.mix(col, h('#120C0A'), side_ * 0.75)
        col = tx.mix(col, self.ember(0.62 + 0.2 * n2), side_ * tx.smooth(0.24, 0.08, rim) * 0.95)
        col = tx.mix(col, self.ember(0.6 + 0.17 * heat + 0.2 * n2), np.clip(glow * 2.4, 0, 1))
        # belly plates
        pl = part == PLATE
        e = np.abs(gu - 0.5) * 2
        pc = tx.mix(gold * 0.82, h(self.PALE), tx.smooth(0.35, 0.85, gv) * tx.smooth(1.0, 0.3, e) * 0.65)
        pc = tx.mix(pc, h('#5E4520'), tx.smooth(0.3, 0.02, gv) * 0.75)
        pc = tx.mix(pc, h('#4A3A1E'), tx.smooth(0.965, 1.0, gv) * 0.7 + tx.smooth(0.72, 1.0, e) * 0.5)
        pc = pc * (1 + 0.1 * tx.vnoise(np.stack([gu * 26, gv * 3, x], axis=1)))[:, None]
        up_ = tx.smooth(1.2, 1.68, P[:, 2])  # hotter towards the jaw: the light wells from under each plate and round its sides
        lick = np.maximum(tx.smooth(0.8 + 0.5 * up_, 0.14, gv + 0.14 * n2), tx.smooth(0.55, 1.0, e + 0.1 * n2) * 0.8)
        hp = up_ * lick
        pc = tx.mix(pc, h('#6A3414'), up_ * 0.5)  # scorched, so that the fire is the brightest thing on the neck
        pc = tx.mix(pc, self.ember(0.42 + 0.42 * hp + 0.1 * n2), np.clip(hp * 2.6, 0, 1))
        col = np.where(pl[:, None], pc, col)
        self.paint_head(ctx, col, n1, n2)
        # horns, spines, claws: near black at the root, old bone at the point
        m = part == HORN
        hc = tx.mix(tile(self.HORNC), h('#6B5A44'), tx.smooth(0.15, 0.6, t + 0.08 * n2))
        hc = tx.mix(hc, h(self.BONE), tx.smooth(0.5, 0.98, t + 0.06 * n2))
        hc = hc * (1 + 0.12 * np.sin(t * 60) * (gid == 0))[:, None]
        claw = np.clip(ctx.group('Paw') + ctx.group('Foot'), 0, 1)
        hc = tx.mix(hc, h('#1B1715') * 1.0, claw * tx.smooth(1.0, 0.4, t) * 0.8)
        hc = np.where((gid == 9)[:, None], tx.mix(tile('#A8894E'), h('#F2E8CC'), tx.smooth(0.1, 0.6, t)), hc)
        # the tail's spear: the tail's green runs out over its root, a pale rib and pale edges
        sp = tx.mix(tile('#3B3128'), h('#8F7B58'), tx.smooth(0.3, 0.75, t + 0.08 * n2))
        sp = tx.mix(sp, h('#E4D6AE'), np.maximum(tx.smooth(0.14, 0.03, x), tx.smooth(0.8, 0.97, x)) * tx.smooth(0.2, 0.45, t) * 0.9)
        sp = tx.mix(sp, h('#E4D6AE'), tx.smooth(0.72, 1.0, t))
        sp = tx.mix(sp, h('#24483A'), tx.smooth(0.56, 0.3, t + 0.1 * n2 + 0.08 * x))
        hc = np.where((gid == 7)[:, None], sp, hc)
        # the frill's points stand out from the breast behind them
        hc = np.where((gid == 5)[:, None], tx.mix(hc, h('#F0E3BC'), tx.smooth(0.3, 0.72, t + 0.06 * n2) * 0.92), hc)
        col[m] = hc[m]
        self.paint_wings(ctx, col, n1, n2, gid)
        # shade
        occ = tx.smooth(0.05, 0.85, ctx.f['vao'])
        ao = np.where(body, 0.6 + 0.4 * ctx.ao, 1.0) * (0.42 + 0.58 * occ)
        ao = np.where(part == SKINW, 0.7 + 0.3 * occ, ao)
        lit = np.maximum(glow, np.where(pl, hp, 0))
        ao = np.where((part == cr.PART_EYE) | (part == MOUTH), 1.0, ao)
        ao = ao + (1 - ao) * np.clip(lit * 1.2, 0, 1)
        shade = h('#3A4A5C')
        col = col * (shade + (1 - shade) * ao[:, None])
        col = col * (0.96 + 0.1 * np.clip(N[:, 2], -0.4, 1))[:, None]
        lidm = part == cr.PART_LID
        col[lidm] = tx.mix(np.tile(h(self.DARK), (lidm.sum(), 1)), h('#0B1512'), tx.smooth(0.55, 0.95, ctx.f['rim'][lidm]))
        self.paint_gear(ctx, col, ao, gid)
        col = self.eyes(ctx, col)
        em = part == cr.PART_EYE  # the brow's shade on the eye
        col = tx.mix(col, h('#2A0E06'), em * tx.smooth(0.012, 0.045, P[:, 2] - self.eyeball(1)[2]) * 0.75)
        return np.clip(col, 0, 1)

    def eyes(self, ctx, col):
        """A hunter's eye: gold at the slit burning out to deep orange, a dark rim, one small light."""
        em = ctx.part == cr.PART_EYE
        P, h = ctx.P[em], tx.hexc
        out = np.zeros((len(P), 3))
        for s in (-1, 1):
            sel = np.sign(P[:, 0]) == s
            g = unit(self.gaze(s))
            sd = unit(np.cross(g, UP))
            up = np.cross(sd, g)
            v = P[sel] - self.eyeball(s)
            v /= np.linalg.norm(v, axis=1)[:, None]
            ang = np.degrees(np.arccos(np.clip(v @ g, -1, 1)))
            u, w = v @ sd, v @ up
            c = tx.mix(h(self.IRIS[0]), h(self.IRIS[1]), tx.smooth(6, 34, ang))
            c = tx.mix(c, h('#A83A08'), tx.smooth(30, 52, ang))
            ray = tx.vnoise(np.stack([np.arctan2(w, u) * 9, ang * 0.1, np.full(len(u), s * 3.0)], axis=1))
            c = c * (1 + 0.16 * ray)[:, None]
            c = tx.mix(c, h(self.IRIS[2]), tx.smooth(48, 58, ang))
            c = tx.mix(c, h(self.SCLERA), tx.smooth(58, 64, ang))
            pu = (u / self.PUPIL[0]) ** 2 + (w / self.PUPIL[1]) ** 2
            c = tx.mix(c, h('#0A0503'), tx.smooth(1.2, 0.85, pu))
            c = tx.mix(c, h('#FFF3D0'), tx.smooth(0.982, 0.992, v @ unit(g + V((0.3, 0.0, 0.32)))) * 0.85)
            out[sel] = c
        col[em] = out
        return col

    # the head's edges that catch the light, right side: (points from the head's own place, half width, colour, the plate)
    HEAD_EDGES = (
        (((0.1, 0.25, 0.075), (0.178, 0.09, 0.115), (0.222, -0.11, 0.155)), 0.016, '#BAC58C', 3),
        (((0.225, 0.02, -0.02), (0.29, -0.2, -0.06)), 0.012, '#94A56C', 3),
        (((0.155, 0.03, -0.125), (0.132, 0.16, -0.105), (0.108, 0.29, -0.09), (0.086, 0.42, -0.088), (0.07, 0.52, -0.098), (0.032, 0.585, -0.128)), 0.022,
         '#E6CB82', 1),
    )

    def paint_head(self, ctx, col, n1, n2):
        P, N, h = ctx.P, ctx.N, tx.hexc
        m = ctx.part == HEAD
        rel = P - self.H
        gid = np.round(ctx.f['gid']).astype(int)
        f1, f2 = tx.worley(P, 21.0, seed=5)
        c = tx.mix(np.tile(h(self.GREEN), (ctx.n, 1)), h(self.DARK), tx.smooth(0.1, 0.9, N[:, 2]) * 0.5)
        c = c * (1 + 0.16 * n1 + 0.1 * (self.rnd(np.round(f1 * 9)) - 0.5))[:, None]
        c = tx.mix(c, h(self.EDGE), tx.smooth(0.16, 0.02, f2 - f1) * 0.65)
        # read by value from the player's camera (v3): one coat for the skull, the brows and the cheeks, darkest on the crown, that
        # pales scale by scale to old bone at the end of the muzzle
        k = 0.84 if self.VARIANT == 'b' else 1.0
        scale = tx.smooth(0.03, 0.22, f2 - f1)  # 1 on a scale, 0 in its seam
        c = tx.mix(c, h(self.EDGE), (gid == 1) * tx.smooth(0.3, 0.8, N[:, 2]) * tx.smooth(0.16, 0.04, rel[:, 1]) * 0.55)
        pale = tx.smooth(0.12 * k, 0.33 * k, rel[:, 1] + 0.05 * n2 + 0.02 * n1) * (gid != 2) * (0.74 + 0.26 * scale)
        pale = pale * (1 - 0.45 * tx.smooth(0.45, 0.0, N[:, 2]) * tx.smooth(0.56 * k, 0.4 * k, rel[:, 1]))  # its flanks stay greener than its bridge
        # its tongue runs up between the brows, all that a camera above the head sees of a face
        wide = np.interp(rel[:, 1], (-0.2, 0.0, 0.16 * k, 0.24 * k), (0.004, 0.036, 0.07, 0.09))
        pale = np.maximum(pale, tx.smooth(1.5, 0.5, np.abs(rel[:, 0]) / wide + 0.9 * tx.vnoise(P * 24)) * tx.smooth(0.3, 0.6, N[:, 2]) * (gid == 1) * (0.5 + 0.25 * scale)
                          * tx.smooth(-0.2, 0.12, rel[:, 1]))
        c = tx.mix(c, h('#98A268'), np.clip(pale * 1.7, 0, 1) * 0.9)
        c = tx.mix(c, h('#E0CD92'), tx.smooth(0.35, 0.95, pale) * 0.88)
        # gold along the lips and under the jaw, a dark mask from the eye to the nostril
        low = tx.smooth(-0.045, -0.1, rel[:, 2]) * (gid == 1) + (gid == 2) * tx.smooth(0.25, -0.35, N[:, 2])
        c = tx.mix(c, h(self.GOLD) * 0.95, np.clip(low, 0, 1) * 0.85 * tx.smooth(-0.2, 0.05, rel[:, 1]))
        for s in (-1, 1):
            e = self.eye_centre(s)
            _, d = seg_dist(P, e + V((0, -0.02, 0)), self.H + V((s * 0.075, 0.42, 0.0)))
            c = tx.mix(c, h('#0A1210'), tx.smooth(0.07, 0.025, d + 0.05 * tx.smooth(0.2, 0.42, rel[:, 1])) * (gid == 1) * 0.92)
            de = np.linalg.norm(P - self.eyeball(s), axis=1)
            c = tx.mix(c, h('#080D0B'), tx.smooth(self.EYE_R * 2.3, self.EYE_R * 1.35, de) * np.where(gid == 3, 0.55 * tx.smooth(0.2, -0.3, N[:, 2]), 0.97))
            dn = np.linalg.norm(P - (self.H + V((s * 0.062, 0.53 * k, 0.012))), axis=1)
            c = tx.mix(c, h('#160805'), tx.smooth(0.028, 0.016, dn))
        q = V((np.abs(rel[:, 0]), rel[:, 1], rel[:, 2])).T
        wd = 1.08 if self.VARIANT == 'b' else 1.0
        for line, r, tint, g in self.HEAD_EDGES:
            line = [V((x * wd, y * (k if y > 0.1 else 1), z)) for x, y, z in line]
            d = np.min([seg_dist(q, a, b)[1] for a, b in zip(line, line[1:])], axis=0)
            c = tx.mix(c, h(tint), tx.smooth(r, r * 0.4, d + 0.004 * n2) * (gid == g) * (0.3 + 0.62 * scale))
        col[m] = c[m]
        m = ctx.part == MOUTH
        back = tx.smooth(0.5, 0.12, rel[:, 1] + 0.05 * n2)
        mid = tx.smooth(0.12, 0.02, np.abs(rel[:, 0]))
        a, b = tx.worley(P, 15.0, seed=8)  # coals: dark crusts, the fire in their cracks, white hot down the throat
        crack = tx.smooth(0.34, 0.02, b - a)
        col[m] = self.ember(np.clip(0.12 + 0.8 * back ** 1.3 + (0.25 + 0.5 * back) * crack * (0.55 + 0.45 * mid) + 0.08 * n2, 0, 1))[m]

    def paint_wings(self, ctx, col, n1, n2, gid):
        P, h = ctx.P, tx.hexc
        gu, gv, t, x = (ctx.f[k] for k in ('gu', 'gv', 't', 'x'))
        m = ctx.part == SKINW
        web = m & (gid >= 100)
        under = np.where(web, gid >= 110, (gid % 20) >= 10)
        # old parchment: green blood near the arm, gold in the middle, burnt and frayed at the edge
        c = tx.mix(np.tile(h('#33472F'), (ctx.n, 1)), h('#9A7330'), tx.smooth(0.08, 0.45, gv + 0.1 * n1))
        c = tx.mix(c, h('#C49A48'), tx.smooth(0.3, 0.7, gv + 0.12 * n1) * np.sin(np.pi * np.clip(gu, 0, 1)) ** 0.7 * 0.85)
        c = tx.mix(c, h('#6A3E1E'), tx.smooth(0.72, 0.93, t + 0.05 * n2) * 0.75)
        c = tx.mix(c, h('#2A1A12'), tx.smooth(0.93, 1.0, t + 0.03 * n2) * 0.9)
        c = c * (1 + 0.1 * n2 + 0.07 * self.h)[:, None]
        for ring in self.holes:  # burnt round every hole
            d = np.min([seg_dist(P, a, b)[1] for a, b in zip(ring, ring[1:] + ring[:1])], axis=0) + 0.012 * n2
            c = tx.mix(c, h('#6A3E1E'), tx.smooth(0.075, 0.03, d) * 0.7)
            c = tx.mix(c, h('#20130D'), tx.smooth(0.036, 0.018, d) * 0.92)
        # veins running from the wrist, forked
        own = np.where(P[:, 0] > 0, 0.0, 0.37)  # not the same on both wings
        ph = gu * (5 + own * 3) + own + 0.35 * tx.vnoise(np.stack([gv * 7, x * 3.1, gu * 0], axis=1))
        vein = tx.smooth(0.1, 0.02, np.abs(ph - np.round(ph)) * (0.35 + 0.65 * gv)) * tx.smooth(0.05, 0.2, gv)
        ph = gu * 11 + gv * 3 + own + 0.5 * tx.vnoise(np.stack([gv * 9, x * 2.3, gu * 4], axis=1))
        vein = np.maximum(vein, tx.smooth(0.1, 0.02, np.abs(ph - np.round(ph))) * tx.smooth(0.4, 0.6, gv) * 0.55)
        c = tx.mix(c, h('#4A2A16'), vein * 0.6)
        flat = np.isin(np.round(x), (4, 5)) & ~web
        c = np.where(flat[:, None], tx.mix(np.tile(h('#33472F'), (ctx.n, 1)), h('#7C6230'), 0.4 + 0.3 * n1), c)
        rib = tx.smooth(0.09, 0.0, np.minimum(gu, 1 - gu)) * ~flat * ~web
        c = tx.mix(c, h('#2A3A28'), rib * 0.65)
        c = np.where(under[:, None], tx.mix(c * 0.95, h('#8E5A2C'), 0.3), c)
        w = tx.mix(np.tile(h('#6E2A12'), (ctx.n, 1)), h(self.GOLD), tx.smooth(0.1, 0.7, gv + 0.1 * n2))
        w = tx.mix(w, h('#2A1A12'), tx.smooth(0.85, 1.0, gv) * 0.8)
        c = np.where(web[:, None], w, c)
        col[m] = c[m]
        m = ctx.part == RIB
        f1, f2 = tx.worley(P, 21.0, seed=5)
        c = tx.mix(np.tile(h(self.GREEN) * 0.85, (ctx.n, 1)), h(self.DARK), 0.4 + 0.3 * n1)
        c = tx.mix(c, h(self.EDGE), tx.smooth(0.16, 0.02, f2 - f1) * 0.6)
        c = tx.mix(c, h('#3A2E22'), (gid > 0) * tx.smooth(0.3, 0.7, t) * 0.8)
        c = tx.mix(c, h(self.BONE), (gid > 0) * tx.smooth(0.78, 0.95, t))
        col[m] = c[m]

    def flame(self, u, v, eye=0.42, up=0.34):
        """The sign of the harness: a flame, 1 inside (u right, v up, about -1..1)."""
        def drop(u, v):
            low = np.sqrt(np.clip(0.44 ** 2 - (v + 0.2) ** 2, 0, 1))
            w = np.where(v < -0.1, low, 0.428 * np.clip(1 - (v + 0.1) / 0.92, 0, 1) ** 1.25)
            return tx.smooth(0.03, -0.03, np.abs(u - 0.16 * np.sin(np.clip(v + 0.1, 0, 1) * 5.0)) - w) * (v > -0.64) * (v < 0.82)

        return drop(u, v) * (1 - drop(u / eye, (v + up) / eye))

    def paint_gear(self, ctx, col, ao, gid):
        P, N, h = ctx.P, ctx.N, tx.hexc
        gu, gv, x = ctx.f['gu'], ctx.f['gv'], ctx.f['x']
        n3 = tx.fbm(P, 45.0, 3, seed=9)
        n4 = tx.fbm(P, 9.0, 2, seed=2)
        shade = (0.4 + 0.6 * ao)[:, None]
        edge = np.minimum(gv, 1 - gv) * 2
        c = np.tile(h('#5A3420'), (ctx.n, 1)) * (1 + 0.2 * n3 + 0.18 * n4)[:, None]
        c = tx.mix(c, h('#A8713F'), tx.smooth(0.28, 0.05, edge + 0.12 * n3) * 0.75 + tx.smooth(0.35, 0.7, n4 + 0.4 * n3) * 0.25)
        st = tx.smooth(0.1, 0.04, np.abs(edge - 0.36)) * (np.sin(gu * 230) > -0.1)
        c = tx.mix(c, h('#E2CF9C'), st * 0.85)
        c = tx.mix(c, h('#7A4A28'), (x > 0.5) * 0.35)
        m = ctx.part == LEATHER
        col[m] = (c * shade)[m]
        sky = np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
        c = tx.mix(np.tile(h('#8A5E22'), (ctx.n, 1)), h('#F2CE74'), np.clip(tx.smooth(0.2, 0.8, sky) + 0.22 * n3, 0, 1))
        c = tx.mix(c, h('#3A2A16'), tx.smooth(0.3, 0.65, n4 + 0.5 * n3) * 0.4)
        r = np.hypot(gu, gv)
        c = tx.mix(c, h('#24130B'), ((gid == -4) & (r < 0.76)) * 0.94)
        # the breast's plate: the boss' own pale brass (it hangs upright: painted, not left to the sky), its flame sunk dark
        inner = np.maximum(np.abs(gu), np.where(gv < 0, -gv * 0.62 + np.abs(gu) * 0.55, gv))
        plate = tx.mix(np.tile(h('#CF9D3E'), (ctx.n, 1)), h('#FFE08E'), np.clip(tx.smooth(0.72, 0.84, inner) + 0.25 * n3 + 0.2 * gv, 0, 1))
        plate = tx.mix(plate, h('#6A4417'), tx.smooth(0.05, 0.015, np.abs(inner - 0.74)) * 0.8)
        c = np.where((gid == -5)[:, None], plate, c)
        k = np.where(gid == -4, 1.3, 1.15)
        c = tx.mix(c, h('#2A150B'), (gid == -5) * self.flame(gu * k, (gv + 0.25) * k, 0.3, 0.2) * 0.95)
        c = tx.mix(c, h('#FFD98A'), (gid == -4) * self.flame(gu * k, gv * k) * (r < 1.2) * 0.95)
        m = ctx.part == METAL
        col[m] = (c * np.maximum(shade, np.where(gid == -5, 0.94, 0.72)[:, None]))[m]

    def metal_rough(self, ctx):
        out = np.zeros((ctx.n, 3))
        out[:, 1] = 0.66
        for part, rough, metal in ((cr.PART_EYE, 0.12, 0), (HEAD, 0.84, 0), (RIB, 0.9, 0), (PLATE, 0.66, 0), (HORN, 0.8, 0), (SKINW, 0.85, 0), (LEATHER, 0.62, 0),
                                   (METAL, 0.36, 0.4), (MOUTH, 0.9, 0)):
            out[ctx.part == part, 1] = rough
            out[ctx.part == part, 2] = metal
        return out


SPEC = Dragon(os.environ.get('DRAGON_VARIANT'))
