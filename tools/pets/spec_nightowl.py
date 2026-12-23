"""The night owl (postac.pet_nocna_sowa v3, pet_s2_nightowl): a barn owl on the skeleton of `pet_owl` (the same bone names,
so Logic/PetMotion's owl flies it), 1.8 studs in the game. A heart-shaped face in a ruff, a stern brow standing out
of the head, navy plumage. Its mark from behind: when the wings open, the silver coverts of both wings and of the back
draw one crescent moon; under it a constellation on the flight feathers. It works for somebody: a silver moon on a
collar, a letter in a tube on the leg.

Every feather is a light mesh of its own (a top sheet with a raised shaft and a flat underside), laid on the body's
distance field or fanned from the wing's bones; body feathers bend with the skin under their root, flight feathers are
rigid on their wing bone, the primaries a layer under the secondaries so the wing folds without a clash.

  python build.py nightowl --out DIR          (NIGHTOWL_VARIANT=a|b)"""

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

FEATHER, LEATHER, METAL, PAPER, CLAW = (cr.PART_EXTRA + i for i in range(5))
# feather classes
BODY, BREAST, PRIM, SEC, COV, UNDER, RUFF, BROW, TAIL, HEAD, LEG = range(11)
UP = V((0.0, 0.0, 1.0))


def unit(v):
    v = V(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def turn(v, axis, deg):
    """v turned about a unit axis."""
    a = math.radians(deg)
    return v * math.cos(a) + np.cross(axis, v) * math.sin(a) + axis * (axis @ v) * (1 - math.cos(a))


def mesh(name, verts, faces, attrs=None, smooth=True, out=None):
    verts = [V(v, dtype=np.float64) for v in verts]
    fixed = []
    for f in faces:
        if out is not None:
            p = [verts[i] for i in f]
            if np.cross(p[1] - p[0], p[2] - p[0]) @ out(sum(p) / len(p)) < 0:
                f = f[::-1]
        fixed.append(tuple(f))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], fixed)
    for key, val in (attrs or {}).items():
        me.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(val, dtype=np.float32))
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = smooth
    return obj


class NightOwl(Quad):
    ID = 'pet_nightowl'
    VARIANT = 'a'
    BOX = ((-1.05, -0.55, -0.02), (1.05, 0.55, 1.85))
    VOXEL = 0.0095
    TRIS = 1500
    SMOOTH = 6
    GAME = 1.5  # Data/PetRigs `scale`, as pet_owl's: the flight keeps the same room beside the owner
    SCALE = 1 / GAME
    BODY_BONE = 'Hips'
    DETAIL = {'Head': 1.45}
    EYE_DETAIL = 2.0
    UV_MARGIN = 0.002
    ROUGH = 0.85
    SHARP = {}
    ATTRS = ('t', 'gid', 'x', 'bk', 'gu', 'gv', 'vao')
    H = V((0.0, 0.05, 1.43))
    EYE_R = 0.058
    EYE_AT = (0.108, 0.198, 0.014)
    GAZE = (0.2, 1.0, -0.02)
    EYE_SINK = 0.03
    LID = 94.0  # how far the upper lid rests open: it hoods the eye (Data/PetRigs `blink` = the same turn)
    IRIS = ('#E8E8FF', '#D2D0F4', '#3A3560')
    IRIS_DEG = 84
    PUPIL = (0.39, 0.42)
    SCLERA = '#14122A'
    # colours
    NAVY = '#4A4A6A'
    DEEP = '#2C2D4C'
    NIGHT = '#1C1C34'
    LILAC = '#8A7AC8'
    FACE = '#C8C0E0'
    MOON = '#ECE9F8'

    def __init__(self, variant=None):
        if variant:
            self.VARIANT = variant

    # ----------------------------------------------------------------------------------------------- the wing's frame

    def wing_pts(self, s):
        """Shoulder, wrist, the end of the hand, the wing's tip: half spread and raised."""
        return [V((s * 0.235, -0.02, 1.02)), V((s * 0.66, 0.08, 1.2)), V((s * 0.95, 0.07, 1.31)),
                V((s * 1.52, -0.2, 1.38))]

    def wing_frame(self, s):
        """(span, chord, top): the arm's direction, back and down across the feathers, up through the wing."""
        sh, wr, _, _ = self.wing_pts(s)
        e = unit(wr - sh)
        c = V((0, -0.8, -0.6))
        c = unit(c - e * (c @ e))
        n = np.cross(e, c)
        return e, c, n if n[2] > 0 else -n

    def leg_pts(self, s):
        return [V((s * 0.115, 0.02, 0.52)), V((s * 0.125, 0.05, 0.3)), V((s * 0.125, 0.03, 0.075)),
                V((s * 0.125, 0.17, 0.035))]

    def ear_points(self, s):
        return self.H + V((s * 0.08, 0.2, 0.15)), self.H + V((s * 0.33, 0.04, 0.35))

    def head_point(self):
        return self.H + V((0, 0.15, 0))

    def skeleton(self):
        B = cr.Bone
        H = self.H
        out = [B('PetRoot', None, (0, 0, 0), (0, 0.3, 0)), B('Hips', 'PetRoot', (0, -0.03, 0.55), (0, -0.01, 0.8)),
               B('Chest', 'Hips', (0, -0.01, 0.8), (0, 0.0, 1.08)), B('Neck', 'Chest', (0, 0.0, 1.08), (0, 0.03, 1.24)),
               B('Head', 'Neck', (0, 0.03, 1.24), H + V((0, 0.02, 0.3)))]
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(B('Ear' + t, 'Head', *self.ear_points(s)))
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            out.append(B('Lid' + t, 'Head', c, c + unit(np.cross(self.gaze(s), UP)) * 0.05))
        for s, t in ((-1, 'L'), (1, 'R')):
            w = self.wing_pts(s)
            out += [B('Wing1' + t, 'Chest', w[0], w[1]), B('Wing2' + t, 'Wing1' + t, w[1], w[3])]
        for s, t in ((-1, 'L'), (1, 'R')):
            p = self.leg_pts(s)
            out += [B('Thigh' + t, 'Hips', p[0], p[1]), B('Shin' + t, 'Thigh' + t, p[1], p[2]),
                    B('Foot' + t, 'Shin' + t, p[2], p[3])]
        out.append(B('Tail1', 'Hips', (0, -0.2, 0.55), (0, -0.44, 0.24)))
        return out

    # ------------------------------------------------------------------------------------------------------ the body

    def shapes(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        H = self.H
        F.add(E((0, 0.0, 0.93), (0.275, 0.235, 0.27), tag='Chest'), k=0.06)
        F.add(E((0, -0.01, 0.72), (0.225, 0.205, 0.27), sdf.euler(rx=6), tag='Hips'), k=0.1)
        F.add(RC((0, -0.1, 0.62), (0, -0.25, 0.47), 0.13, 0.07, tag='Hips'), k=0.08)
        F.add(RC((0, 0.0, 1.08), (0, 0.03, 1.26), 0.215, 0.2, tag='Neck'), k=0.1)
        # the head: a broad skull behind a flat heart-shaped face
        F.add(E(H + V((0, -0.02, 0.0)), (0.27, 0.225, 0.25), tag='Head'), k=0.07)
        side(lambda s: F.add(E(H + V((s * 0.115, 0.115, 0.055)), (0.165, 0.105, 0.17), sdf.euler(rz=-s * 14), tag='Head'),
                             k=0.03))
        F.add(E(H + V((0, 0.12, -0.1)), (0.15, 0.1, 0.165), tag='Head'), k=0.05)
        side(lambda s: F.cut(E(H + V((s * 0.12, 0.29, 0.02)), (0.125, 0.115, 0.15), sdf.euler(ry=s * 12)), k=0.035))
        # the ridge down to the beak, the brow running out of it
        F.add(RC(H + V((0, 0.185, 0.13)), H + V((0, 0.235, -0.03)), 0.026, 0.032, tag='Head'), k=0.03)
        F.add(RC(H + V((0, 0.24, -0.045)), H + V((0, 0.285, -0.1)), 0.033, 0.021, tag='Head'), k=0.012)
        F.add(RC(H + V((0, 0.285, -0.1)), H + V((0, 0.272, -0.152)), 0.021, 0.006, tag='Head'), k=0.008)
        side(lambda s: F.add(sdf.flat(RC(H + V((s * 0.02, 0.24, 0.058)), H + V((s * 0.21, 0.19, 0.115)), 0.044, 0.026,
                                         tag='Head'), H + V((0, 0.2, 0.1)), V((0, 0.3, 1)), 0.6), k=0.02))
        side(lambda s: F.cut(E(self.eye_centre(s) + V((0, 0.005, -0.002)), (0.054, 0.035, 0.036),
                               sdf.euler(rz=-s * 11) @ sdf.euler(ry=-s * 20)), k=0.01))

        def wing(s):
            t = 'L' if s < 0 else 'R'
            sh, wr, hd, _ = self.wing_pts(s)
            _, c, n = self.wing_frame(s)
            F.add(E(sh + V((-s * 0.03, 0, -0.02)), (0.1, 0.12, 0.12), tag='Wing1' + t), k=0.07)
            F.add(sdf.flat(RC(sh + c * 0.05, wr + c * 0.03, 0.085, 0.055, tag='Wing1' + t), sh, n, 0.62), k=0.04)
            F.add(sdf.flat(RC(wr + c * 0.03, hd + c * 0.01, 0.055, 0.026, tag='Wing2' + t), wr, n, 0.6), k=0.03)

        side(wing)

        def leg(s):
            t = 'L' if s < 0 else 'R'
            p = self.leg_pts(s)
            F.add(E(p[0] + V((0, 0.02, -0.04)), (0.1, 0.105, 0.16), tag='Thigh' + t), k=0.05)
            F.add(RC(p[1] + V((0, 0, 0.04)), p[2], 0.062, 0.036, tag='Shin' + t), k=0.04)
            for tip in self.toes(s):
                F.add(RC(p[2] + V((0, 0, -0.01)), tip, 0.033, 0.02, tag='Foot' + t), k=0.014)

        side(leg)
        self.F = F
        self.sample = tx.sdf_sampler(F)

    def toes(self, s):
        c = self.leg_pts(s)[2]
        return [c + V((s * dx, dy, -0.053)) for dx, dy in ((-0.06, 0.115), (0.005, 0.15), (0.07, 0.11), (0.01, -0.1))]

    # ------------------------------------------------------------------------------------------------- the feathers

    def surface(self, c, d, reach=0.6):
        d = unit(d)
        ts = np.linspace(0, reach, 160)
        v = self.sample(V(c) + ts[:, None] * d)
        inside = np.nonzero(v < 0)[0]
        i = inside[0] if len(inside) else 0
        while i + 1 < len(ts) and v[i + 1] < 0:
            i += 1
        return V(c) + d * ts[i]

    def normal(self, p, e=0.012):
        o = np.eye(3) * e
        return unit([self.sample((p + o[i])[None])[0] - self.sample((p - o[i])[None])[0] for i in range(3)])

    def feather(self, cls, base, f, n, length, width, bone='Chest', lift=0.0, droop=0.0, curl=0.0, roll=0.0, ridge=0.07,
                rows=((-0.14, 0.4, -0.016), (0.26, 0.95, 0.0), (0.7, 0.72, 0.0)), root=0.0, tip=1.0, sheet=False):
        """One feather from `base` along f, its top along n: `rows` of (place, width, sink). It lifts off along a curve
        (`lift`), or bends down (`droop`), bows sideways (`curl`). `sheet`: no underside, for one that lies close."""
        own = np.random.default_rng(len(self.fe) * 13 + 1)
        rows = [rows[0]] + [(t + own.uniform(-0.05, 0.05), w * own.uniform(0.9, 1.1), k) for t, w, k in rows[1:]]
        f, n = unit(f), unit(n)
        n = unit(n - f * (n @ f))
        sd = np.cross(f, n)
        if roll:
            n, sd = turn(n, f, roll), turn(sd, f, roll)

        def at(t):
            u = max(t, 0.0)
            return base + f * length * t + n * length * (lift * u ** 1.7 - droop * u * u) \
                + sd * curl * length * (u * (1 - u) - u * u * 0.35)

        vs, ts, xs, bk = [], [], [], []
        axes = []
        for t, w, sink in rows:
            d = unit(at(t + 0.04) - at(t - 0.04))
            top = unit(np.cross(sd, d))
            c = at(t) + n * sink
            axes.append((c, d, top, w))
            for x, up in ((1.0, 0.0), (0.0, ridge * width * (0.4 + 0.6 * w)), (-1.0, 0.0)):
                vs.append(c + sd * width * w * x / 2 + top * up)
                xs.append(x)
                ts.append(max(t, 0))
                bk.append(0)
        end = at(tip)
        vs.append(end)
        xs.append(0)
        ts.append(1)
        bk.append(0)
        m = len(rows)
        fs = []
        for r in range(m - 1):
            a, b = r * 3, r * 3 + 3
            fs += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
        e = m * 3
        fs += [(e - 3, e - 2, e), (e - 2, e - 1, e)]
        k = len(vs)
        skip = 1 if len(rows) == 3 and cls not in (COV, UNDER) else 0  # a laid feather's root is hidden: no underside
        if sheet:
            rows, m = [], 0
        m -= skip * (not sheet)
        for (t, w, _), (c, d, top, _w) in list(zip(rows, axes))[skip:]:
            for x in (1.0, -1.0):
                vs.append(c + sd * width * w * x / 2 - top * 0.002)
                xs.append(x)
                ts.append(max(t, 0))
                bk.append(1)
        if not sheet:
            vs.append(end - n * 0.001)
            xs.append(0)
            ts.append(1)
            bk.append(1)
        low = []
        for r in range(m - 1):
            a, b = k + r * 2, k + r * 2 + 2
            low.append((a, b, b + 1, a + 1))
        if not sheet:
            low.append((k + m * 2 - 2, k + m * 2, k + m * 2 - 1))
        allf = [(q, 1) for q in fs] + [(q, -1) for q in low]
        fixed = []
        for q, sg in allf:
            p = [vs[i] for i in q]
            nn = np.cross(p[1] - p[0], p[2] - p[0])
            fixed.append(q if (nn @ n) * sg > 0 else q[::-1])
        g = len(self.fe) + 1
        self.fe.append({'cls': cls, 'base': V(base), 'f': f, 'n': n, 'len': length, 'w': width, 'bone': bone, 'root': root,
                        'rnd': float(np.random.default_rng(g * 7).random())})
        o = mesh('feather', vs, fixed, {'t': ts, 'gid': [g] * len(vs), 'x': xs, 'bk': bk})
        self.parts.append((o, FEATHER, bone, {}))
        return g

    LONG = ((-0.04, 0.4, 0.0), (0.3, 0.9, 0.0), (0.7, 1.0, 0.0), (0.92, 0.62, 0.0))
    # a breast feather: narrow at the root and at the tip, broad in its upper half
    SLIM = ((-0.14, 0.42, -0.016), (0.24, 0.95, 0.0), (0.66, 0.52, 0.0))
    MID = ((-0.05, 0.6, 0.0), (0.42, 1.0, 0.0), (0.8, 0.72, 0.0))

    def wing_feathers(self, s):
        """The wing's layers from below up: the primaries, the secondaries, the coverts in two rows; and one row of
        coverts closing the underside."""
        t = 'L' if s < 0 else 'R'
        rng = np.random.default_rng(17)  # both wings alike: the crescent is even
        sh, wr, hd, tip = self.wing_pts(s)
        e, c, n = self.wing_frame(s)
        out = unit(tip - wr)
        nh = unit(np.cross(out, c))
        nh = nh if nh[2] > 0 else -nh
        one, two = 'Wing1' + t, 'Wing2' + t
        r1 = -s * 5  # each feather lies over the next one outward
        # primaries: nine, the outermost along the wing's edge
        for i in range(9):
            k = i / 8
            b = wr + (hd - wr) * (1.0 - 0.93 * k) + c * 0.012 - nh * 0.012
            aim = unit(out * (1 - k) ** 0.8 * 1.0 + c * (0.06 + 0.94 * k ** 0.85))
            ln = [0.63, 0.7, 0.72, 0.7, 0.67, 0.63, 0.6, 0.58, 0.57][i] * rng.uniform(0.97, 1.03)
            self.feather(PRIM, b, aim, nh, ln, 0.128 + 0.012 * k, two, droop=0.07, curl=s * 0.10 * (1 - k), roll=r1,
                         rows=self.LONG, ridge=0.05)
        # secondaries: seven, and three broad ones that close the wing to the body
        for i in range(9):
            k = i / 8
            b = wr + (sh - wr) * (0.03 + 0.9 * k) + c * 0.03 + n * 0.004
            ln = (0.56 - 0.05 * k) * rng.uniform(0.94, 1.06)
            self.feather(SEC, b, unit(c + e * (0.16 - 0.3 * k)), n, ln, 0.13 + 0.03 * (k > 0.7), one, droop=0.1, roll=r1,
                         rows=self.LONG, ridge=0.05)
        # greater coverts over their roots
        for i in range(13):
            k = i / 12
            on = k < 0.36  # over the hand
            if on:
                q = k / 0.36
                b = hd + (wr - hd) * (0.12 + 0.88 * q) + c * 0.012 + nh * 0.022
                aim = unit(out * (1 - q) * 0.95 + c * (0.35 + 0.6 * q))
                self.feather(COV, b, aim, nh, rng.uniform(0.23, 0.32), 0.115, two, droop=0.08, roll=r1, rows=self.MID)
            else:
                q = (k - 0.36) / 0.64
                b = wr + (sh - wr) * q * 0.98 + c * 0.03 + n * 0.034
                self.feather(COV, b, unit(c + e * (0.14 - 0.25 * q)), n, rng.uniform(0.28, 0.4), rng.uniform(0.115, 0.145),
                             one, droop=0.12, roll=r1, rows=self.MID)
        # lesser coverts, short and loose, from the leading edge
        for i in range(9):
            k = (i + rng.uniform(-0.2, 0.2)) / 8
            on = k < 0.3
            a = hd + (wr - hd) * (0.25 + 0.75 * k / 0.3) if on else wr + (sh - wr) * (k - 0.3) / 0.7
            p = a + c * rng.uniform(-0.025, 0.01) + (nh if on else n) * (0.036 if on else 0.05)
            self.feather(COV, p, unit(c + e * rng.uniform(-0.05, 0.4)), nh if on else n, rng.uniform(0.15, 0.25),
                         rng.uniform(0.085, 0.12), two if on else one, droop=0.12, roll=r1, rows=self.MID, root=1.0)
        for i in range(7):
            k = 0.24 + 0.76 * (i + rng.uniform(-0.2, 0.2)) / 6.2
            p = self.surface(sh + (wr - sh) * k + c * 0.03, -c + n * rng.uniform(-0.25, 0.3), 0.2)
            self.feather(COV, p, unit(e * 0.8 - c * 0.12 + n * 0.1), unit(self.normal(p)), rng.uniform(0.12, 0.18), 0.085, one,
                         droop=0.1, rows=self.MID, root=1.0)
        # the underside
        for i in range(8):
            k = i / 7
            on = k < 0.36
            q = k / 0.36 if on else (k - 0.36) / 0.64
            b = hd + (wr - hd) * q if on else wr + (sh - wr) * q * 0.92
            aim = unit(out * (1 - q) * 0.9 + c * (0.4 + 0.6 * q)) if on else c
            m = -nh if on else -n
            self.feather(UNDER, b + m * 0.03 + c * 0.0, aim, m, rng.uniform(0.24, 0.31), 0.15, two if on else one,
                         droop=-0.03, rows=self.MID, sheet=True)

    def lay(self, cls, p, flow, length, width, lift, bone='Chest', curl=0.0, **kw):
        n = self.normal(p)
        f = V(flow, dtype=np.float64)
        f = unit(f - n * (f @ n))
        for _ in range(12):  # over a hollow it stands off just enough to clear the skin
            pts = V([p + f * length * u + n * length * lift * u ** 1.7 for u in (0.4, 0.7, 1.0)])
            if self.sample(pts).min() > 0.006:
                break
            lift += 0.06
        return self.feather(cls, p, f, n, length, width, bone, lift=lift, curl=curl, **{'ridge': 0.12, **kw})

    def scatter(self, rng, count, ray, radius, keep=lambda p: True):
        """Points of the skin at least `radius(p)` apart: feathers in no rows."""
        got = []
        for _ in range(count):
            p = self.surface(*ray(rng))
            if keep(p) and all(np.linalg.norm(p - q) > radius(p) for q in got):
                got.append(p)
        return got

    def plumage(self):
        rng = np.random.default_rng(5)
        H = self.H
        shoulders = [self.wing_pts(s)[0] for s in (-1, 1)]

        def ray(r):
            z = r.uniform(0.5, 1.2)
            a = r.uniform(-math.pi, math.pi)
            return (0, -0.01, z), (math.sin(a), math.cos(a), 0), 0.31

        def keep(p):
            near = min(np.linalg.norm(p - q) for q in shoulders)
            if p[1] > 0.04 or p[1] < -0.02 and p[2] > self.back_arc(p[0]) - 0.02:
                return False  # the breast's rows, the back's crescent
            return near > 0.085 and abs(self.sample(p[None])[0]) < 0.01 and not (abs(p[0]) > 0.17 and abs(p[1]) < 0.12 and p[2] > 1.0)

        for p in self.scatter(rng, 2600, ray, lambda p: rng.uniform(0.09, 0.125), keep):
            down = V((p[0] * 0.5 + rng.uniform(-0.32, 0.32), -0.12, -1.0))
            thin = rng.random() < 0.35  # slivers among the broad ones
            self.lay(BODY, p, down, rng.uniform(0.13, 0.32), rng.uniform(0.05, 0.075) if thin else rng.uniform(0.09, 0.14),
                     rng.uniform(0.1, 0.26), curl=rng.uniform(-0.35, 0.35), sheet=p[1] < -0.06)
        self.rows()
        # over the shoulder: long scapulars falling on the wing's root
        for s in (-1, 1):
            for x, y, z, ln in ((0.1, -0.2, 1.12, 0.36), (0.17, -0.16, 1.1, 0.4), (0.21, -0.08, 1.12, 0.34)):
                self.lay(BODY, self.surface((0, 0, z), (s * x, y, 0)), (s * 0.35, -0.3, -1), ln, 0.14, 0.1, curl=s * 0.1, root=2.0)
        # crown and nape
        def hray(r):
            d = r.normal(size=3)
            return H + V((0, -0.02, 0)), d

        def hkeep(p):
            q = p - H
            return q[2] > -0.24 and q[1] < 0.1 - 0.25 * max(q[2], 0) and (q[1] < 0.07 or q[2] > 0.15)

        for p in self.scatter(rng, 1500, hray, lambda p: 0.084 if p[1] < H[1] - 0.05 else 0.1, hkeep):
            q = p - H
            self.lay(HEAD, p, (q[0] * 0.8, -1.0, -0.9 if q[1] < -0.05 else 0.05), rng.uniform(0.1, 0.19),
                     rng.uniform(0.075, 0.105), rng.uniform(0.2, 0.4), 'Head', rng.uniform(-0.25, 0.25), sheet=q[2] < 0.1 and q[1] < -0.08)
        self.face()
        for s, t in ((-1, 'L'), (1, 'R')):
            hip, knee, ank, _ = self.leg_pts(s)
            for i in range(9):
                a = 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / 9
                z = [0.0, 0.1, 0.17][i % 3] + rng.uniform(-0.02, 0.02)
                p = self.surface(knee + V((0, 0, z)), (math.sin(a), math.cos(a), 0), 0.2)
                self.lay(LEG, p, (0, 0, -1), rng.uniform(0.11, 0.18), 0.085, 0.12, 'Thigh' + t, sheet=True)
            for i in range(5):
                a = 2 * math.pi * (i + 0.3) / 5
                p = self.surface(ank + (knee - ank) * (0.62 + 0.16 * (i % 2)), (math.sin(a), math.cos(a), 0), 0.15)
                self.lay(LEG, p, (0, 0, -1), rng.uniform(0.09, 0.13), 0.065, 0.12, 'Shin' + t, sheet=True)
        # the tail: a short fan over a second one
        for i, a in enumerate((-31, -19, -7, 7, 19, 31)):
            f = turn(unit((0, -0.62, -0.79)), unit((0, -0.79, 0.62)), -a)
            self.feather(TAIL, V((a * 0.0024, -0.235, 0.52)) - V((0, 0.0006, 0.0008)) * abs(a), f, (0, -0.79, 0.62),
                         0.44 - 0.0016 * abs(a) + rng.uniform(-0.015, 0.015), 0.125, 'Tail1', roll=4 if a > 0 else -4,
                         rows=self.LONG, droop=-0.05)
        for x, ln in ((-0.075, 0.2), (0.0, 0.25), (0.07, 0.19)):
            p = self.surface((x, -0.12, 0.62), (x * 2, -1, 0.2))
            self.lay(BODY, p, (x * 2, -0.75, -0.8), ln, 0.13, 0.02, 'Hips')

    def back_arc(self, x):
        """The height of the back's silver crescent (the roots of its upper row): it hangs between the wings."""
        return 1.0 + 0.11 * min(abs(x) / 0.2, 1.0) ** 2

    def rows(self):
        """The breast's feathers in staggered rows, two close ones of small feathers under the collar; on the back a dark
        row, then the two silver ones of the crescent that joins the wings' ones."""
        rng = np.random.default_rng(23)
        for z, n, a0, ln, w in ((0.53, 5, 38, 0.17, 0.1), (0.61, 6, 47, 0.2, 0.11), (0.69, 7, 52, 0.2, 0.11), (0.78, 8, 60, 0.21, 0.11),
                                (0.87, 7, 54, 0.21, 0.11), (0.95, 8, 56, 0.2, 0.11), (1.02, 9, 52, 0.18, 0.1),
                                (1.09, 8, 50, 0.16, 0.092), (1.15, 9, 50, 0.14, 0.088)):
            wild = 1.0 if z < 1.0 else 0.3  # looser towards the belly
            for i in range(n):
                a = math.radians(-a0 + 2 * a0 * i / (n - 1) + rng.uniform(-5, 5) * wild)
                p = self.surface((0, 0, z + rng.uniform(-0.025, 0.025) * wild), (math.sin(a), math.cos(a), 0), 0.3)
                self.lay(BREAST, p, (p[0] * 0.5 + rng.uniform(-0.18, 0.18) * wild, 0, -1), ln * rng.uniform(1 - 0.22 * wild, 1 + 0.22 * wild),
                         w * rng.uniform(1 - 0.12 * wild, 1 + 0.12 * wild), 0.14, curl=rng.uniform(-0.25, 0.25) * wild,
                         rows=self.SLIM, ridge=0.05, sheet=True)
        for s in (-1, 1):  # the bare shoulder by the collar
            for x, y, ln in ((0.17, 0.13, 0.17), (0.2, 0.06, 0.16)):
                p = self.surface((0, 0, 1.13), (s * x, y, 0), 0.3)
                self.lay(BODY, p, (s * 0.5, 0.15, -1), ln, 0.1, 0.1, root=2.0, sheet=True)
        for dz, n, x0, ln, w, root in ((-0.085, 5, 0.12, 0.17, 0.1, 3.0), (0.0, 7, 0.185, 0.16, 0.092, 3.0),
                                       (0.1, 5, 0.12, 0.12, 0.088, 0.0)):
            for i in range(n):
                x = -x0 + 2 * x0 * i / (n - 1)
                z = self.back_arc(x) + dz
                p = self.surface((x * 0.8, 0, min(z, 1.13)), (x * 0.25, -1, 0), 0.3)
                self.lay(BODY, p, (x * 0.4, -0.1, -1), ln, w, 0.1, root=root, sheet=True)

    # the face's edge: a cleft in the brow's middle, lobes over the eyes, narrowing to a point under the beak
    HEART = ([0, 10, 22, 38, 58, 85, 110, 130, 150, 168, 180],
             [0.115, 0.165, 0.245, 0.29, 0.3, 0.278, 0.224, 0.19, 0.182, 0.196, 0.21])

    def rim(self, q, y0):
        """The skin in front at the place q (across, up) from the head's middle; past its outline, on its side."""
        q = self.H + q
        if self.sample(V((q + V((0, y0 * 0.6, 0)),)))[0] < 0:
            return self.surface(q + V((0, y0 * 0.6, 0)), (0, 1, 0), 0.3)
        return self.surface(self.H, q - self.H + V((0, y0, 0)))

    def heart(self, a):
        """The face's edge at the angle a from the top (deg): how far from the head's middle."""
        return np.interp(abs(a), *self.HEART)

    def face(self):
        """The ruff: a double rim of stiff short feathers along the heart; the brow's plumes."""
        rng = np.random.default_rng(9)
        H = self.H
        for row, (cnt, ln, y0, lf) in enumerate(((32, 0.105, 0.15, 0.22), (22, 0.17, 0.09, 0.35))):
            for i in range(cnt):
                a = -180 + 360 * (i + 0.5 * row + rng.uniform(-0.12, 0.12)) / cnt
                if abs(a) < 20 or abs(a) > 170:
                    continue
                r = math.radians(a)
                rad = V((math.sin(r), 0, math.cos(r)))
                p = self.rim(rad * self.heart(a) * (1.0 + 0.1 * row), y0)
                k = (0.75 if row else 0.9) if abs(a) > 125 else 1.0  # shorter under the chin, over the collar
                self.lay(RUFF, p, rad + V((0, -0.35 - 0.5 * row, 0)), ln * k * rng.uniform(0.75, 1.25), rng.uniform(0.055, 0.085), lf,
                         'Head', rng.uniform(-0.15, 0.15), root=row, **({} if row else {'sheet': True, 'rows': self.SLIM, 'ridge': 0.06}))
        # the peak of the crown's feathers that cuts the heart's cleft
        for x, z, ln, w in ((0.0, 0.2, 0.13, 0.075), (-0.045, 0.235, 0.12, 0.08), (0.045, 0.235, 0.12, 0.08)):
            p = self.surface(H + V((x, 0.0, z * 0.6)), (0, 1, 0.6 + z))
            self.lay(HEAD, p, (-x * 0.9, 0.5, -1), ln, w, 0.05, 'Head', root=4.0, sheet=True)
        for s, t in ((-1, 'L'), (1, 'R')):
            base, tip = self.ear_points(s)
            d = tip - base
            for i, (u, ln, up, out, w) in enumerate(self.brow()):
                b = base + V((s * (u + 0.055), -0.03 - 0.04 * u / 0.1, 0.35 * u + 0.04))
                self.feather(BROW, b, d + V((s * out, 0, up)), (s * 0.15, 0.75, 0.65), ln, w, 'Ear' + t, lift=-0.1,
                             curl=-s * 0.12, ridge=0.16)

    def brow(self):
        if self.VARIANT == 'b':  # tall horns
            return ((-0.03, 0.42, 0.18, 0.0, 0.1), (0.03, 0.36, 0.06, 0.05, 0.095), (0.075, 0.28, -0.05, 0.1, 0.085),
                    (0.1, 0.2, -0.12, 0.15, 0.07))
        return ((-0.03, 0.15, 0.03, -0.03, 0.075), (0.02, 0.15, -0.05, 0.0, 0.075), (0.065, 0.13, -0.14, 0.03, 0.07))

    # ------------------------------------------------------------------------------------------------------ the gear

    def crescent(self, c, right, up, R, thick, bone, segs=12, width=0.45, sweep=2.3, taper=0.8):
        """A crescent plate, horns along `up`, its raised middle toward right x up."""
        right, up = unit(right), unit(up)
        n = np.cross(right, up)
        vs, gv, gu = [], [], []
        for i in range(segs + 1):
            q = i / segs
            a = -sweep + 2 * sweep * q
            po = V((math.sin(a), -math.cos(a))) * R
            k = math.cos((q - 0.5) * math.pi) ** taper if 0 < q < 1 else 0.0
            pi_ = po * (1 - width * k)
            for p, h, g in ((po, 0.0, 0.0), ((po + pi_) / 2, 0.5, 0.5), (pi_, 0.0, 0.0), ((po + pi_) / 2, -0.5, 0.5)):
                vs.append(c + right * p[0] + up * p[1] + n * h * thick * (0.3 + 0.7 * k))
                gv.append(g)
                gu.append(q)
        mids = [(vs[i * 4] + vs[i * 4 + 2]) / 2 for i in range(segs + 1)]
        fs = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(segs) for k in range(4)]
        o = mesh('moon', vs, fs, {'gv': gv, 'gu': gu, 'gid': [-3] * len(vs)},
                 out=lambda q: q - min(mids, key=lambda m: np.linalg.norm(q - m)))
        self.parts.append((o, METAL, bone, {}))

    def cuff(self, a, b, radii, part, bone, sides=8, cap=False, gid=-2):
        """Rings from a to b with `radii` (place 0..1, radius): a band, a tube."""
        d = unit(b - a)
        u = unit(np.cross(d, (1, 0.1, 0)))
        w = np.cross(d, u)
        vs, gu, gv = [], [], []
        for t, r in radii:
            for k in range(sides):
                q = 2 * math.pi * k / sides
                vs.append(a + (b - a) * t + (u * math.cos(q) + w * math.sin(q)) * r)
                gu.append(q / 6.283)
                gv.append(t)
        m = len(radii)
        fs = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k)
              for i in range(m - 1) for k in range(sides)]
        if cap:
            fs += [tuple(range(sides)), tuple(range((m - 1) * sides, m * sides))]
        mid = (a + b) / 2

        def out(q):
            e = q - a
            v = e - d * (e @ d)
            return v if np.linalg.norm(v) > 1e-4 else q - mid

        o = mesh('cuff', vs, fs, {'gu': gu, 'gv': gv, 'gid': [gid] * len(vs)}, out=out)
        self.parts.append((o, part, bone, {}))

    def seal(self, c, n, r, sides=10):
        """A round wax seal: a thick rim round a sunk middle, facing n."""
        u = unit(np.cross(n, UP))
        w = np.cross(n, u)
        vs, gv = [], []
        for k, h, g in ((1.0, 0.0, 1.0), (0.9, 0.014, 0.9), (0.66, 0.009, 0.62)):
            for i in range(sides):
                a = 2 * math.pi * i / sides
                vs.append(c + (u * math.cos(a) + w * math.sin(a)) * r * k + n * h)
                gv.append(g)
        fs = [(m * sides + i, m * sides + (i + 1) % sides, (m + 1) * sides + (i + 1) % sides, (m + 1) * sides + i)
              for m in range(2) for i in range(sides)] + [tuple(range(2 * sides, 3 * sides))]
        o = mesh('seal', vs, fs, {'gu': [(V(v) - c) @ u / r for v in vs], 'gv': gv, 't': [(V(v) - c) @ w / r for v in vs],
                                  'gid': [-5] * len(vs)}, smooth=False, out=lambda q: (q - c) + n * r * 0.6)
        self.parts.append((o, PAPER, 'ShinR', {}))

    def strap(self, z, y, tilt, width, off, sides=20):
        """The collar: a band round the neck's base, laid on the skin."""
        c = V((0, y, z))
        ax = unit((0, -math.sin(tilt), math.cos(tilt)))
        vs, gu, gv = [], [], []
        for i in range(sides + 1):
            a = 2 * math.pi * i / sides
            d = V((math.sin(a), 0, 0)) + np.cross(ax, (1, 0, 0)) * math.cos(a)
            for g, h, o in ((0, -0.5, off * 0.6), (0.5, 0, off), (1, 0.5, off * 0.6)):
                p = self.surface(c + ax * h * width, d, 0.245)  # not out onto the shoulders
                vs.append(p + unit(d) * o)
                gu.append(a * 0.25)
                gv.append(g)
        fs = [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(sides) for k in range(2)]
        o = mesh('strap', vs, fs, {'gu': gu, 'gv': gv, 'gid': [-1] * len(vs)}, out=lambda q: (q - c) * V((1, 1, 0.1)))
        self.parts.append((o, LEATHER, 'Chest', {}))
        return c, ax

    def gear(self):
        c, ax = self.strap(1.185, 0.01, -0.12, 0.05, 0.045)
        # the moon under it, horns up
        p = self.surface((0, 0, 0.97), (0, 1, 0))
        n = unit(self.normal(p) + V((0, 0.4, 0.1)))
        rt = V((-1.0, 0, 0))
        up = np.cross(n, rt)
        self.moon_at = p + n * 0.09 + up * 0.03
        self.crescent(p + n * 0.09 + up * 0.03, rt, up, 0.19, 0.06, 'Chest', segs=14, width=0.8, sweep=2.0, taper=0.7)
        for s in (-1, 1):  # its two rings on the collar
            a = p + n * 0.08 + up * 0.1 + V((s * 0.165, -0.015, 0))
            b = self.surface((0, 0.01, 1.185), (s * 0.5, 1, 0)) + V((0, 0.05, 0))
            self.cuff(a, b, ((0, 0.011), (0.5, 0.008), (1, 0.011)), METAL, 'Chest', sides=5, gid=-4)
        # the letter: a leather tube with silver caps strapped to the right shin, a sealed roll in it
        _, knee, ank, _ = self.leg_pts(1)
        m = (knee + ank) / 2 + V((0.092, 0.0, 0.005))
        d = unit(V((0.12, 0.22, 1.0)))
        lo, hi = m - d * 0.13, m + d * 0.13
        self.cuff(lo, hi, ((0.06, 0.04), (0.9, 0.04)), LEATHER, 'ShinR', sides=8)
        self.cuff(lo, lo + d * 0.05, ((0, 0.03), (0.25, 0.047), (1, 0.045)), METAL, 'ShinR', sides=8, cap=True)
        self.cuff(hi - d * 0.04, hi, ((0, 0.045), (0.7, 0.048), (1, 0.036)), METAL, 'ShinR', sides=8)
        top = hi + d * 0.135
        self.cuff(hi - d * 0.03, top, ((0, 0.028), (0.96, 0.034), (1.0, 0.022)), PAPER, 'ShinR', sides=7, cap=True)
        self.seal(hi + d * 0.075 + unit((0.62, 0.78, 0)) * 0.034, unit((0.62, 0.78, 0.05)), 0.04)
        for z in (0.3, 0.72):
            q = lo + (hi - lo) * z
            leg = ank + (knee - ank) * np.clip((q[2] - ank[2]) / (knee[2] - ank[2]), 0, 1)
            mid = (q + leg) / 2
            self.cuff(mid - UP * 0.014, mid + UP * 0.014, ((0, 0.092), (1, 0.092)), LEATHER, 'ShinR', sides=8)

    def extras(self):
        self.parts, self.fe = [], []
        for s, t in ((-1, 'L'), (1, 'R')):
            self.parts.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Head', segments=12, rings=9,
                                     keep_deg=80))
            self.parts.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.07, self.gaze(s), 'Lid' + t, open_deg=self.LID, segs=8, rings=5))
        self.plumage()
        side(self.wing_feathers)
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.leg_pts(s)[2]
            for tip in self.toes(s):
                d = unit(tip - c)
                self.parts.append((pk.tube('talon', [tip + d * 0.004, tip + d * 0.03 + V((0, 0, 0.006)),
                                                     tip + d * 0.065 + V((0, 0, 0.01))], [0.016, 0.012, 0.0], sides=4),
                                   CLAW, 'Foot' + t, {}))
        self.gear()
        return self.parts

    # ------------------------------------------------------------------------------------------- weights, uv, shading

    @staticmethod
    def attr(me, key):
        out = np.zeros(len(me.vertices), dtype=np.float32)
        me.attributes[key].data.foreach_get('value', out)
        return out

    def skin(self, pet, bone, part, w):
        """A body feather takes the skin's weights at its root, the collar the skin's under each vertex; the rest stay on
        their bone. Bakes `vao`, the whole mesh's occlusion per vertex."""
        me = pet.data
        co = pk.coords(pet)
        gid = np.round(self.attr(me, 'gid')).astype(int)
        body = np.nonzero(part == cr.PART_BODY)[0]
        tree = KDTree(len(body))
        for i in body:
            tree.insert(Vector(co[i]), int(i))
        tree.balance()

        names = [b.name for b in self.skeleton()]

        def near(p, k=5):
            hits = tree.find_n(Vector(p), k)
            ws = V([1 / (h[2] + 0.01) for h in hits])
            return sum(x * w[h[1]] for x, h in zip(ws, hits)) / ws.sum()

        out = w.copy()
        for i in np.nonzero(gid == -1)[0]:
            out[i] = near(co[i])
        link = self.attr(me, 'gv')
        for i in np.nonzero(gid == -4)[0]:  # the pendant's rings hold on to the collar, which goes with the neck
            out[i] = out[i] * (1 - link[i]) + near(co[i]) * link[i]
        for g, fe in enumerate(self.fe, 1):
            if fe['cls'] in (BODY, BREAST, LEG, HEAD):
                v = near(fe['base'])
                if fe['cls'] in (BODY, BREAST) and fe['root'] != 2:  # the flank's feathers stay on the trunk when the wing beats
                    arms = [i for i, nm in enumerate(names) if nm.startswith('Wing')]
                    v[names.index('Chest')] += v[arms].sum()
                    v[arms] = 0
                out[gid == g] = v
        order = np.argsort(-out, axis=1)
        cut = np.zeros_like(out)
        rows = np.arange(len(out))[:, None]
        cut[rows, order[:, :4]] = out[rows, order[:, :4]]
        cut[cut < 0.02] = 0
        out = cut / cut.sum(axis=1, keepdims=True)
        self.rest = {'co': co.copy(), 'part': part.copy(), 'gid': gid, 't': self.attr(me, 't'), 'bk': self.attr(me, 'bk')}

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
            o = Vector(co[i] + nrm[i] * 0.008)
            hit = 0.0
            for d in dirs @ m.T:
                h = bvh.ray_cast(o, Vector(d), 0.22)
                if h[0] is not None:
                    hit += 1 - h[3] / 0.22 * 0.6
            vao[i] = 1 - hit / len(dirs)
        me.attributes.new('vao', 'FLOAT', 'POINT').data.foreach_set('value', vao)
        return out

    def own_uv(self, bm, uvl):
        """Every feather's two sheets unfold flat, a sheet each."""
        gl, bl = (bm.verts.layers.float.get(k) for k in ('gid', 'bk'))
        pl = bm.verts.layers.int.get('part')
        a3 = a2 = 0.0
        for f in bm.faces:
            if f.verts[0][pl] == cr.PART_BODY:
                p = [l[uvl].uv for l in f.loops]
                a3 += f.calc_area()
                a2 += abs((p[1] - p[0]).cross(p[2] - p[0])) / 2
        k = math.sqrt(a2 / a3)
        for f in bm.faces:
            v0 = f.verts[0]
            if v0[pl] != FEATHER:
                continue
            g = round(v0[gl])
            fe = self.fe[g - 1]
            under = v0[bl] > 0.5
            sc = k * (0.55 if under and fe['cls'] not in (PRIM, SEC, COV, TAIL) else 0.8 if under else 1.0)
            o = Vector((10 + g * 1.0, 20.0 if under else 0.0))
            for l in f.loops:
                v = l.vert
                x = (V(v.co) - fe['base']) @ np.cross(fe['f'], fe['n'])
                l[uvl].uv = o + Vector((x, (V(v.co) - fe['base']) @ fe['f'])) * sc

    def lookup(self, ctx, key):
        g = np.round(ctx.f['gid']).astype(int)
        tab = V([0.0] + [fe[key] for fe in self.fe])
        return np.where((ctx.part == FEATHER) & (g > 0), tab[np.clip(g, 0, len(self.fe))], 0)

    def fur(self, ctx):
        """Barbs on the feathers, small painted feathers on the skin between them."""
        P = ctx.P
        fm = ctx.part == FEATHER
        self.t, self.x = ctx.f['t'], ctx.f['x']
        self.ln, self.wd = self.lookup(ctx, 'len'), self.lookup(ctx, 'w')
        self.cls = np.where(fm, self.lookup(ctx, 'cls'), -1)
        self.rnd = self.lookup(ctx, 'rnd')
        n = np.zeros((ctx.n, 3))
        n[:, 2] = 1
        # barbs slant from the shaft to the tip
        ax = np.abs(self.x)
        ph = (self.t * self.ln - ax * self.wd * 0.45) * 330 + 1.4 * tx.vnoise(P * 26)
        self.barb = np.sin(ph) * fm
        self.soft = np.isin(self.cls, (BREAST, LEG, RUFF))  # down: no shaft, no combed barbs (they read as a leaf's veins)
        self.barb = np.where(self.soft, 0.0, self.barb)
        # a few splits in the vane
        q = np.stack([np.round(self.rnd * 991), np.sign(self.x) * 7, (self.t * self.ln - ax * self.wd * 0.45) * 26], axis=1)
        self.split = tx.smooth(0.55, 0.75, tx.vnoise(q)) * tx.smooth(0.25, 0.9, ax) * fm * np.where(self.soft, 0.35, 1.0)
        n[fm, 1] = (np.cos(ph) * 0.1)[fm]
        n[self.soft, 1] = 0.05 * np.sin(self.x[self.soft] * 9 + 2 * tx.vnoise(P[self.soft] * 60))
        n[fm, 0] = (np.sign(self.x) * -0.1 + 0.25 * np.sign(self.x) * tx.smooth(0.16, 0.0, ax) * ~self.soft)[fm]
        # skin: overlapping little feathers
        body = ctx.part == cr.PART_BODY

        def scales(p):
            q = p * V((1, 1, 0.62))
            f1, f2 = tx.worley(q, 15.0, seed=5)
            return tx.smooth(0.0, 0.3, f2 - f1) * 0.7 + 0.3 * tx.vnoise(p * V((90, 90, 22)))

        b, h = tx.tangent_normals(scales, P, ctx.N, ctx.T, ctx.B, 0.002, 0.009)
        n[body] = b[body]
        self.scale = h
        ctx.furh = h * body
        return n / np.linalg.norm(n, axis=1)[:, None]

    # --------------------------------------------------------------------------------------------------------- paint

    def wing_uv(self, P):
        """(u, v, on): how far out along the open wing (0 the back's middle .. 1 the tip), how far behind its leading
        edge (studs)."""
        s = np.where(P[:, 0] < 0, -1.0, 1.0)
        u = np.zeros(len(P))
        v = np.zeros(len(P))
        for sg in (-1, 1):
            m = s == sg
            sh, wr, hd, tip = self.wing_pts(sg)
            _, c, _n = self.wing_frame(sg)
            u[m] = np.abs(P[m, 0]) / abs(tip[0])
            line = np.interp(np.abs(P[m, 0]), [0, abs(sh[0]), abs(wr[0]), abs(hd[0]), abs(tip[0])], [0, 1, 2, 3, 4])
            pts = np.stack([sh + V((-sg * abs(sh[0]), 0, 0.05)), sh, wr, hd, tip])
            i = np.clip(line.astype(int), 0, 3)
            f = (line - i)[:, None]
            v[m] = (P[m] - (pts[i] * (1 - f) + pts[i + 1] * f)) @ c
        return u, v

    def moon_mask(self, ctx, P):
        """The crescent across both wings and the back: broad in the middle, its horns at the wings' tips."""
        u, v = self.wing_uv(P)
        inner = np.interp(u, [0, 0.16, 0.35, 0.55, 0.75, 0.95], [0.0, 0.02, 0.035, 0.05, 0.075, 0.1])
        outer = np.interp(u, [0, 0.16, 0.35, 0.55, 0.75, 0.95], [0.3, 0.29, 0.29, 0.235, 0.165, 0.1])
        edge = 0.012
        return tx.smooth(-edge, edge, v - inner) * tx.smooth(edge, -edge, v - outer) * (u < 0.95)

    STARS = ((0.30, 0.43, 1.0), (0.42, 0.50, 0.7), (0.52, 0.40, 1.25), (0.62, 0.52, 0.75), (0.70, 0.36, 1.0),
             (0.80, 0.44, 0.7), (0.86, 0.24, 1.1), (0.47, 0.58, 0.55), (0.23, 0.55, 0.7), (0.36, 0.58, 0.5),
             (0.66, 0.44, 0.45), (0.92, 0.16, 0.6))
    LINES = ((8, 0), (0, 1), (1, 2), (2, 4), (4, 5), (5, 6), (6, 11), (2, 3), (1, 7))

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        h = tx.hexc
        H = self.H
        cls, t, x, rnd = self.cls, self.t, self.x, self.rnd
        ax = np.abs(x)
        fm = ctx.part == FEATHER
        bk = ctx.f['bk'] > 0.5
        n1 = tx.fbm(P, 4.0, 3)
        n2 = tx.fbm(P, 24.0, 2, seed=3)
        rel = P - H
        navy, deep, night, lilac, face, moon = (h(c) for c in (self.NAVY, self.DEEP, self.NIGHT, self.LILAC, self.FACE,
                                                               self.MOON))
        is_ = lambda *k: np.isin(cls, k)  # noqa: E731
        own = np.modf(rnd * 7.31)[0]
        # the skin: navy above, lilac-white below, speckled
        col = np.tile(navy, (ctx.n, 1)) * (1 + 0.14 * n1)[:, None]
        col = tx.mix(col, deep, tx.smooth(0.1, 0.7, N[:, 2]) * 0.45)
        trunk = ctx.w('Hips', 'Chest', 'Neck', 'ThighL', 'ThighR', 'ShinL', 'ShinR')
        front = tx.smooth(-0.02, 0.09, P[:, 1] + 0.05 * n2) * np.clip(trunk, 0, 1)
        pale = tx.mix(np.tile(face, (ctx.n, 1)), moon, tx.smooth(0.6, 1.05, P[:, 2]) * 0.7)
        body = ctx.part == cr.PART_BODY
        col = np.where(body[:, None], tx.mix(col, pale * 0.9, front), col)
        col = np.where(body[:, None], tx.mix(col, navy, self.behind_moon(P) * 0.85), col)
        col = np.where(body[:, None], tx.mix(col * (0.72 + 0.2 * front)[:, None], col * (1.08 - 0.06 * front)[:, None], np.clip(0.2 + self.scale, 0, 1)), col)
        if self.VARIANT == 'a':
            col = tx.mix(col, moon * 0.9, self.back_moon(P, P) * body)
        # feathers by class: root to tip
        dark = tx.mix(np.tile(navy, (ctx.n, 1)), deep, tx.smooth(0.2, 0.9, own))
        dark = tx.mix(dark, lilac, tx.smooth(0.75, 1.0, np.modf(rnd * 3.77)[0]) * 0.28)
        back = is_(BODY, HEAD, COV, BROW, RUFF)
        fcol = tx.mix(dark * 0.8, dark * 1.12, tx.smooth(0, 0.7, t))
        # a pale fringe, a dark drop with a silver point before the tip: the barn owl's back
        fringe = tx.smooth(0.72, 0.98, np.maximum(t, 0.55 * ax + 0.45 * t)) * back
        fcol = tx.mix(fcol, tx.mix(lilac, face, 0.45), fringe * 0.55)
        dd = np.hypot((t - 0.72) * self.ln, x * self.wd / 2)
        drop = is_(BODY, HEAD, COV) * (own > 0.35)
        fcol = tx.mix(fcol, night, tx.smooth(0.034, 0.02, dd) * drop * 0.8)
        fcol = tx.mix(fcol, moon, tx.smooth(0.014, 0.007, dd) * drop)
        # the breast: silver lilac with small dark arrows
        br = is_(BREAST, LEG, UNDER)
        bcol = tx.mix(pale * 0.8, pale * 1.04, tx.smooth(0, 0.55, t))
        arrow = tx.smooth(1.3, 0.7, np.hypot((t - 0.72) * self.ln / 0.024, x * self.wd / 2 / 0.0095))
        bcol = tx.mix(bcol, navy, arrow * (own > 0.5) * is_(BREAST, UNDER) * 0.8)
        bcol = tx.mix(bcol, lilac * 0.8, tx.smooth(0.42, 0.05, t) * 0.5)
        bcol = tx.mix(bcol, moon, tx.smooth(0.6, 0.95, np.maximum(t, 0.6 * ax + 0.4 * t)) * is_(BREAST) * 0.5)
        bcol = tx.mix(bcol, tx.mix(navy, lilac, 0.25), self.behind_moon(P) * is_(BREAST) * 0.82)
        down = tx.vnoise(np.stack([rnd * 971 + x * 7, t * 2.5, rnd * 0], axis=1))  # soft streaks along the down
        bcol = bcol * (1 + 0.13 * down * is_(BREAST, LEG))[:, None]
        fcol = np.where(br[:, None], bcol, fcol)
        # flight feathers: deep blue, barred, the inner vane paler
        fl = is_(PRIM, SEC, TAIL)
        bars = tx.smooth(0.35, 0.8, np.sin((t * self.ln - ax * self.wd * 0.3) * 48 + rnd * 1.5))
        ff = tx.mix(np.tile(deep, (ctx.n, 1)), navy * 1.05, 0.55 * bars)
        ff = tx.mix(ff, night, tx.smooth(0.55, 1.0, t) * 0.5)
        ff = tx.mix(ff, lilac, tx.smooth(0.9, 1.0, np.maximum(t, ax * 0.98)) * 0.5)
        under = tx.mix(face * 0.92, navy, 0.45 * bars * tx.smooth(0.3, 0.6, t))
        under = tx.mix(under, navy, tx.smooth(0.7, 1.0, t) * 0.6)
        ff = np.where(bk[:, None], under, ff)
        fcol = np.where(fl[:, None], ff, fcol)
        # the mark
        wings = np.clip(ctx.group('Wing'), 0, 1)
        fcol = self.mark(ctx, fcol, fl, bk, wings, moon, face, night, lilac)
        # the ruff: a dark edge round the pale face
        rf = is_(RUFF)
        inner = rf * (self.lookup(ctx, 'root') < 0.5)
        peak = is_(HEAD) * (self.lookup(ctx, 'root') > 3.5)
        rc = tx.mix(np.tile(face, (ctx.n, 1)), moon, 0.6)
        rc = tx.mix(rc, night, tx.smooth(0.3, 0.72, t + 0.1 * n2))
        fcol = np.where(inner[:, None], rc, fcol)
        fcol = np.where(peak[:, None], tx.mix(np.tile(navy, (ctx.n, 1)), night, tx.smooth(0.1, 0.8, t)), fcol)
        bw = is_(BROW)
        fcol = np.where(bw[:, None], tx.mix(tx.mix(np.tile(moon, (ctx.n, 1)), navy, tx.smooth(0.02, 0.3, t)), night,
                                            tx.smooth(0.35, 0.8, t)), fcol)
        # shaft, barbs, splits, the shade at the root
        fcol = tx.mix(fcol, tx.mix(fcol, moon, 0.5), tx.smooth(0.09, 0.03, ax) * tx.smooth(1.0, 0.7, t) * 0.55 * ~bk * ~self.soft)
        fcol = fcol * (1 + 0.06 * self.barb - 0.28 * self.split + 0.1 * (own - 0.5) + 0.05 * n2)[:, None]
        col = np.where(fm[:, None], fcol, col)
        # the face
        hd = np.clip(ctx.w('Head') + (ctx.part == cr.PART_LID), 0, 1) * (~fm)
        ang = np.degrees(np.arctan2(rel[:, 0], rel[:, 2]))
        rr = np.hypot(rel[:, 0], rel[:, 2]) / np.interp(np.abs(ang), *self.HEART)
        disc = hd * tx.smooth(1.03, 0.96, rr) * tx.smooth(0.02, 0.07, rel[:, 1])
        radial = tx.vnoise(np.stack([ang * 0.28, rr * 2.5, np.zeros(ctx.n)], axis=1))
        fc = tx.mix(np.tile(moon, (ctx.n, 1)), face, tx.smooth(0.55, 1.0, rr) * 0.8) * (1 + 0.16 * radial)[:, None]
        col = tx.mix(col, fc, disc)
        for s in (-1, 1):
            c = self.eye_centre(s)
            q = P - c
            # a dark tear from the eye to the beak and up under the brow
            e1 = np.hypot(q[:, 0] / 1.15, q[:, 2])
            _, dl = seg_dist(P, c, H + V((s * 0.028, 0.23, -0.075)))
            _, du = seg_dist(P, c, H + V((s * 0.19, 0.16, 0.09)))
            m = np.maximum(tx.smooth(0.078, 0.05, e1 + 0.012 * radial) * 0.9,
                           np.maximum(tx.smooth(0.05, 0.012, dl), tx.smooth(0.045, 0.012, du)))
            col = tx.mix(col, tx.mix(night, lilac, 0.22), np.clip(m, 0, 1) * hd * 0.92)
        bd = np.minimum(seg_dist(P, H + V((0, 0.245, -0.045)), H + V((0, 0.285, -0.1)))[1],
                        seg_dist(P, H + V((0, 0.285, -0.1)), H + V((0, 0.272, -0.152)))[1])
        beak = tx.smooth(0.042, 0.032, bd) * hd * (rel[:, 2] < -0.02)
        col = tx.mix(col, tx.mix(h('#D8CDB6'), h('#3A3346'), tx.smooth(-0.1, -0.15, rel[:, 2])), beak)
        # bare toes
        toes = ctx.w('FootL', 'FootR') * body * tx.smooth(0.12, 0.08, P[:, 2])
        col = tx.mix(col, h('#6D6780') * (1 + 0.25 * np.sin(P[:, 1] * 190))[:, None], toes)
        # shade: creases on the skin, the whole bird's on everything
        ao = np.where(body, 0.55 + 0.45 * ctx.ao, 1.0) * (0.42 + 0.58 * tx.smooth(0.05, 0.85, ctx.f['vao']))
        ao = np.where((ctx.part == cr.PART_EYE) | (ctx.part == cr.PART_LID), 1.0, ao)
        ao = ao + (1 - ao) * 0.6 * disc * tx.smooth(0.06, 0.09, np.minimum(*[np.hypot(P[:, 0] - self.eye_centre(s)[0], P[:, 2] - self.eye_centre(s)[2]) for s in (-1, 1)]))
        shade = h('#4C4878')
        col = col * (shade + (1 - shade) * ao[:, None])
        col = col * (0.95 + 0.1 * np.clip(N[:, 2], -0.4, 1))[:, None]
        lidm = ctx.part == cr.PART_LID
        col[lidm] = tx.mix(np.tile(tx.mix(lilac, navy, 0.6), (lidm.sum(), 1)), night, tx.smooth(0.55, 0.95, ctx.f['rim'][lidm]))
        self.paint_gear(ctx, col, ao)
        col = self.eyes(ctx, col)
        for s in (-1, 1):  # the pupil stays whole: the second glint lies beside it
            c, g = self.eyeball(s), self.gaze(s)
            sd = unit(np.cross(g, UP))
            v = P - c
            v = v / np.maximum(np.linalg.norm(v, axis=1), 1e-6)[:, None]
            pu = np.hypot(v @ sd / self.PUPIL[0], v @ np.cross(sd, g) / self.PUPIL[1])
            on = (ctx.part == cr.PART_EYE) * (np.sign(P[:, 0]) == s) * (v @ g > 0)
            col = tx.mix(col, h('#0A0705'), on * tx.smooth(1.06, 0.94, pu) * tx.smooth(0.968, 0.96, v @ unit(g + V((0.45, 0, 0.55)))))
        em = ctx.part == cr.PART_EYE  # the brow's shade on the eye
        dz = P[:, 2] - self.eyeball(1)[2]
        col = tx.mix(col, night, em * tx.smooth(0.004, 0.036, dz) * 0.8)
        return np.clip(col, 0, 1)

    def back_moon(self, P, q):
        low = np.hypot(q[:, 0], q[:, 2] - 1.14) - 0.3
        high = np.hypot(q[:, 0], q[:, 2] - 1.435) - 0.435
        return tx.smooth(0.006, -0.006, low) * tx.smooth(-0.006, 0.006, high) * (P[:, 1] < 0)

    def behind_moon(self, P):
        """1 on the breast behind the pendant: the silver stands out from darker feathers."""
        q = P - self.moon_at
        d = np.hypot(q[:, 0] / 0.22, (q[:, 2] + 0.005) / 0.215)
        return tx.smooth(1.12, 0.86, d) * (P[:, 1] > 0.05)

    def mark(self, ctx, col, fl, bk, wings, moon, face, night, lilac):
        P = ctx.P
        top = ~bk
        cls = self.cls
        upper = np.isin(cls, (COV, BODY)) | fl
        # each feather's own place decides with the texel's: the crescent's edge runs ragged along the feathers
        g = np.clip(np.round(ctx.f['gid']).astype(int), 0, len(self.fe))
        mid = V([(0, 0, 0)] + [fe['base'] + fe['f'] * fe['len'] * 0.55 for fe in self.fe])[g]
        if self.VARIANT == 'a':
            back = (P[:, 1] < -0.04) | (wings > 0.4)
            m = self.moon_mask(ctx, P * 0.55 + mid * 0.45) * upper * top * back
            # between the wings a crescent of its own, horns up: outside one circle, inside another
            m = np.where(cls == BODY, self.back_moon(P, P * 0.8 + mid * 0.2) * top, m)
            silver = tx.mix(np.tile(moon, (ctx.n, 1)), face, 0.55 * tx.smooth(0.7, 1.0, np.abs(self.x)) + 0.25 * (self.t < 0.15))
            col = tx.mix(col, silver, m * 0.96)
        stars = fl & top & (wings > 0.4)
        u, v = self.wing_uv(P)
        S = V(self.STARS)
        half = abs(self.wing_pts(1)[3][0])
        q = np.stack([u * half, v], axis=1)
        pts = np.stack([S[:, 0] * half, S[:, 1]], axis=1)
        if self.VARIANT == 'a':
            for a, b in self.LINES:
                _, d = seg_dist(q, pts[a], pts[b])
                col = tx.mix(col, lilac, tx.smooth(0.008, 0.003, d) * stars * 0.75)
            for (px, pv), k in zip(pts, S[:, 2]):
                dx, dv = np.abs(q[:, 0] - px), np.abs(q[:, 1] - pv)
                r = np.hypot(dx, dv)
                glow = tx.smooth(0.055 * k, 0.0, r) * 0.45
                ray = np.maximum(tx.smooth(0.05 * k, 0.0, dx + dv * 7), tx.smooth(0.05 * k, 0.0, dv + dx * 7))
                col = tx.mix(col, moon, np.clip(np.maximum(np.maximum(glow, ray * 1.3), tx.smooth(0.021 * k, 0.014 * k, r)), 0, 1)
                             * stars)
        else:  # a row of the moon's phases, one on every flight feather
            sel = np.isin(cls, (PRIM, SEC)) & top
            c = (self.t - 0.72) * self.ln
            a = self.x * self.wd / 2
            r = np.hypot(c, a)
            phase = np.cos(np.clip(u, 0.15, 1) * 7.0)
            lit = tx.smooth(-0.006, 0.006, a - phase * np.sqrt(np.clip(0.044 ** 2 - c * c, 0, 1)))
            disc = tx.smooth(0.046, 0.04, r)
            col = tx.mix(col, tx.mix(np.tile(lilac * 0.7, (ctx.n, 1)), moon, lit), disc * sel)
            m = np.isin(cls, (COV,)) & top & (self.lookup(ctx, 'root') < 0.5)
            col = tx.mix(col, face, tx.smooth(0.72, 0.9, self.t) * m * 0.9)
            bd = (cls == BODY) & top & (np.abs(P[:, 0]) < 0.12)
            col = tx.mix(col, moon, bd * tx.smooth(0.4, 0.8, self.t) * 0.8)
        return col

    def paint_gear(self, ctx, col, ao):
        h = tx.hexc
        P, N = ctx.P, ctx.N
        gu, gv = ctx.f['gu'], ctx.f['gv']
        n3 = tx.fbm(P, 45.0, 3, seed=9)
        n4 = tx.fbm(P, 9.0, 2, seed=2)
        edge = np.minimum(gv, 1 - gv) * 2
        shade = (0.4 + 0.6 * ao)[:, None]
        base = np.tile(h('#4A2F22'), (ctx.n, 1)) * (1 + 0.18 * n3 + 0.16 * n4)[:, None]
        base = tx.mix(base, h('#96683F'), tx.smooth(0.3, 0.05, edge + 0.12 * n3) * 0.7)
        base = tx.mix(base, h('#D9C79A'), tx.smooth(0.12, 0.05, np.abs(edge - 0.4)) * (np.sin(gu * 260) > 0) * 0.8)
        m = ctx.part == LEATHER
        col[m] = (base * shade)[m]
        sky = np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
        metal = tx.mix(np.tile(h('#8B92A8'), (ctx.n, 1)), h('#F6F8FF'), np.clip(tx.smooth(0.25, 0.75, sky) + 0.2 * n3, 0, 1))
        metal = tx.mix(metal, h('#2E3044'), tx.smooth(0.25, 0.6, n4 + 0.5 * n3) * 0.35)
        moon = np.abs(ctx.f['gid'] + 3) < 0.5
        metal = tx.mix(metal, h('#23243A'), (ctx.f['gid'] < -3.5) * tx.smooth(0.2, 0.7, np.sin(gv * 34)) * 0.9)  # links
        metal = metal * (1 - 0.32 * moon)[:, None]
        metal = tx.mix(metal, h('#FFFFFF'), moon * tx.smooth(0.2, 0.12, gv))
        metal = tx.mix(metal, h('#34365A'), moon * tx.smooth(0.05, 0.02, np.abs(gv - 0.24)) * 0.8)
        metal = tx.mix(metal, h('#34365A'), moon * tx.smooth(0.34, 0.42, gv) * (np.sin(gu * 90) > 0.72) * 0.7)
        edge_lit = moon * tx.smooth(0.2, 0.12, gv)
        shade = np.maximum(shade, 0.95 * edge_lit[:, None])
        m = ctx.part == METAL
        col[m] = (metal * shade)[m]
        paper = np.tile(h('#E6D8B4'), (ctx.n, 1)) * (1 + 0.12 * n3)[:, None]
        paper = tx.mix(paper, h('#8A6A3E'), tx.smooth(0.92, 1.0, gv) * 0.6 + tx.smooth(0.1, 0.0, np.abs(gu - 0.5) * 6) * 0.4)
        paper = tx.mix(paper, h('#A2442F'), tx.smooth(0.05, 0.035, np.abs(gv - 0.64)) * 0.95)  # its ribbon
        wax = ctx.f['gid'] < -4.5
        star = np.minimum(np.abs(gu) + 5 * np.abs(ctx.f['t']), np.abs(ctx.f['t']) + 5 * np.abs(gu))
        lac = tx.mix(np.tile(h('#A2342A'), (ctx.n, 1)), h('#D9604C'), tx.smooth(0.74, 0.86, gv) * tx.smooth(1.0, 0.93, gv))
        lac = tx.mix(lac, h('#6E1D1C'), tx.smooth(0.1, 0.04, np.abs(gv - 0.68)) * 0.8)
        lac = tx.mix(lac, h('#F0A58C'), tx.smooth(0.6, 0.45, star) * 0.85)
        paper = np.where(wax[:, None], lac, paper)
        m = ctx.part == PAPER
        col[m] = (paper * shade)[m]
        m = ctx.part == CLAW
        col[m] = h('#211C2C')

    def metal_rough(self, ctx):
        out = np.zeros((ctx.n, 3))
        out[:, 1] = 0.86
        for part, rough, metal in ((cr.PART_EYE, 0.12, 0), (LEATHER, 0.62, 0), (METAL, 0.36, 0.4), (CLAW, 0.4, 0),
                                   (PAPER, 0.9, 0)):
            out[ctx.part == part, 1] = rough
            out[ctx.part == part, 2] = metal
        out[ctx.f['gid'] < -4.5, 1] = 0.35  # wax
        lit = (np.abs(ctx.f['gid'] + 3) < 0.5) & (ctx.f['gv'] < 0.2)  # the pendant's rubbed edge
        out[lit, 1], out[lit, 2] = 0.45, 0.0
        return out


SPEC = NightOwl(os.environ.get('NIGHTOWL_VARIANT'))
