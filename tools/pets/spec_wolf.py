"""The wolf (postac.pet_wilk, 2026-12-22): one body on the shared `quad` skeleton, two coats and two sets of gear:
`pet_wolf_ice` (pet_s1_icewolf: white and frost blue, ice growing out of the ruff, a navy harness, an ice fang in
silver) and `pet_wolf_dusk` (pet_s2_duskwolf: graphite with pale tips, a leather mantle with a silver crescent, an old
notch in the ear). A wolf, not a dog: high withers, a narrow deep chest on long legs, a ruff of real fur locks, a tail
that hangs, a long closed muzzle under a stern brow.

The fur locks, straps and plates are light meshes laid on the body's surface (read from its distance field), skinned
like the skin under them, so nothing opens up in the sit or the trot. Budget: 8000 triangles, atlas 1024.

  python build.py wolf --out DIR        both wolves (SPECS)"""

import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import Quad, V, seg_dist, side

LOCK, LEATHER, METAL, ICE, CLOTH, CLAW, GEM = (cr.PART_EXTRA + i for i in range(7))
UP = V((0.0, 0.0, 1.0))


def unit(v):
    v = V(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def mesh(name, verts, faces, attrs=None, smooth=True, out=None):
    """A mesh from vertices and faces; `attrs` = {name: float per vertex}; `out(centroid)` gives the outward direction
    each face must look."""
    verts = [V(v, dtype=np.float64) for v in verts]
    fixed = []
    for f in faces:
        if out is not None:
            p = [verts[i] for i in f]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            if n @ out(sum(p) / len(p)) < 0:
                f = f[::-1]
        fixed.append(tuple(f))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], fixed)
    for key, val in (attrs or {}).items():
        at = me.attributes.new(key, 'FLOAT', 'POINT')
        at.data.foreach_set('value', np.asarray(val, dtype=np.float32))
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    for p in me.polygons:
        p.use_smooth = smooth
    return obj


class Wolf(Quad):
    ID = 'pet_wolf'
    VARIANT = 'b'
    BOX = ((-0.5, -1.35, -0.02), (0.5, 1.42, 1.85))
    VOXEL = 0.0085
    TRIS = 4200
    SMOOTH = 7
    HEIGHT = 2.3  # studs, ear tips included (SCALE follows)
    UV_MARGIN = 0.0025
    ATTRS = ('lk', 'gid', 'gu', 'gv', 'vao', 'rnd')
    DETAIL = {'Head': 1.75, 'Jaw': 1.75, 'EarL': 1.25, 'EarR': 1.25}
    EYE_DETAIL = 2.6
    FUR_ACROSS = (17.0, 46.0)
    FUR_ALONG = (2.6, 6.0)
    FUR_DEPTH = 0.0065
    EYE_R = 0.04
    EYE_AT = (0.083, 0.112, 0.026)
    GAZE = (0.4, 1.0, 0.0)
    EYE_SINK = 0.02
    SOCKET = (0.046, 0.034, 0.021)
    SOCKET_TURN = (30, 20)
    NOSE = (0.0, 0.365, -0.074)
    NOSE_R = 0.034
    EAR_BASE = (0.092, -0.065, 0.095)
    EAR_TIP = (0.142, -0.11, 0.3)
    EAR_R = (0.092, 0.01)
    EAR_N = (0.34, 1.0, 0.1)
    EAR_FLAT = 0.36
    LEG_TUFTS = False
    TAIL_TUFTS = False
    TAIL = [(0, -0.62, 0.93), (0, -0.735, 0.83), (0, -0.8, 0.69), (0, -0.845, 0.54), (0, -0.885, 0.4), (0, -0.95, 0.27)]
    TAIL_R = [0.07, 0.085, 0.098, 0.1, 0.08, 0.03]
    LEGS = {
        'scap': (0.115, 0.34, 1.06), 'shoulder': (0.15, 0.46, 0.76), 'elbow': (0.155, 0.295, 0.545),
        'wrist': (0.145, 0.4, 0.21), 'fball': (0.145, 0.45, 0.052), 'ftoe': (0.145, 0.57, 0.031),
        'hip': (0.135, -0.44, 0.83), 'knee': (0.16, -0.27, 0.56), 'hock': (0.15, -0.58, 0.28),
        'hball': (0.145, -0.52, 0.052), 'htoe': (0.145, -0.41, 0.031),
    }
    LEG_R = {'arm': (0.09, 0.068), 'fore': (0.062, 0.046), 'wrist': (0.048, 0.052), 'paw': (0.08, 0.1, 0.054),
             'thigh': (0.115, 0.072), 'shin': (0.064, 0.044), 'hock': (0.042, 0.046), 'foot': (0.073, 0.094, 0.052),
             'toe': 0.035}
    IRIS_DEG = 76
    PUPIL = (0.21, 0.3)
    MANE = True

    def __init__(self, variant=None):
        if variant:
            self.VARIANT = variant
        if self.VARIANT == 'a':  # proud: the head carried high
            self.H = V((0.0, 0.74, 1.4))
            self.SPINE = [(0, -0.42, 0.88), (0, -0.16, 0.89), (0, 0.1, 0.9), (0, 0.31, 0.92), (0, 0.46, 1.0),
                          (0, 0.56, 1.16), (0, 0.65, 1.31)]
        else:  # stalking: the head low ahead of the withers
            self.H = V((0.0, 0.88, 1.24))
            self.SPINE = [(0, -0.42, 0.88), (0, -0.16, 0.89), (0, 0.1, 0.905), (0, 0.31, 0.93), (0, 0.49, 1.0),
                          (0, 0.64, 1.09), (0, 0.78, 1.18)]
        self.SCALE = self.HEIGHT / (self.H[2] + self.EAR_TIP[2] + 0.008)

    # ------------------------------------------------------------------------------------------------ the body

    def shapes(self, F):
        super().shapes(F)
        self.F = F
        self.sample = tx.sdf_sampler(F)

    def torso(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        sp = [V(p) for p in self.SPINE]
        F.add(E((0, 0.29, 0.86), (0.19, 0.27, 0.265), sdf.euler(rx=-8), tag='Chest'), k=0.06)
        F.add(E((0, 0.45, 0.86), (0.145, 0.15, 0.22), sdf.euler(rx=-18), tag='Chest'), k=0.07)
        F.add(E((0, 0.3, 1.05), (0.12, 0.2, 0.12), sdf.euler(rx=6), tag='Chest'), k=0.09)
        F.add(RC((0, 0.14, 0.88), (0, -0.2, 0.93), 0.2, 0.148, tag='Spine2'), k=0.09)
        F.add(RC((0, -0.02, 0.9), (0, -0.26, 0.93), 0.17, 0.15, tag='Spine1'), k=0.09)
        F.add(E((0, -0.42, 0.9), (0.17, 0.21, 0.185), sdf.euler(rx=12), tag='Hips'), k=0.08)
        F.add(RC(sp[4] + V((0, -0.06, 0.0)), sp[5], 0.19, 0.17, tag='Neck1'), k=0.08)
        F.add(RC(sp[5], sp[6] + V((0, 0.02, 0.0)), 0.17, 0.14, tag='Neck2'), k=0.07)

    def head(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        H = self.H
        nose = H + self.v(self.NOSE)
        F.add(E(H, (0.158, 0.17, 0.132), tag='Head'), k=0.05)
        F.add(E(H + V((0, -0.05, 0.03)), (0.142, 0.13, 0.12), tag='Head'), k=0.05)
        side(lambda s: F.add(E(H + V((s * 0.095, 0.01, -0.06)), (0.085, 0.115, 0.075), sdf.euler(rz=s * 14),
                               tag='Head'), k=0.05))
        # the long wedge of the muzzle, its flat bridge, the narrow lower jaw
        F.add(RC(H + V((0, 0.1, -0.035)), nose + V((0, -0.045, -0.012)), 0.094, 0.052, tag='Head'), k=0.06)
        F.add(E(nose + V((0, -0.13, 0.012)), (0.036, 0.15, 0.034), sdf.euler(rx=-9), tag='Head'), k=0.04)
        F.add(E(nose, (self.NOSE_R, self.NOSE_R * 0.8, self.NOSE_R * 0.78), tag='Head'), k=0.014)
        F.add(RC(H + V((0, 0.06, -0.1)), nose + V((0, -0.06, -0.056)), 0.068, 0.037, tag='Jaw'), k=0.04)
        # a stern brow slanting down to the bridge
        side(lambda s: F.add(E(H + V((s * 0.07, 0.112, 0.068)), (0.052, 0.045, 0.024),
                               sdf.euler(rx=-14) @ sdf.euler(ry=-s * 24) @ sdf.euler(rz=-s * 22), tag='Head'), k=0.03))
        for s in (-1, 1):
            F.cut(sdf.sphere(nose + V((s * 0.017, 0.026, 0.002)), 0.01), k=0.006)

    def mouth(self, s):
        nose = self.H + self.v(self.NOSE)
        return self.H + V((s * 0.068, 0.12, -0.103)), nose + V((s * 0.022, -0.02, -0.043))

    # --------------------------------------------------------------------------------- fur locks and laid pieces

    def surface(self, c, d, reach=0.5):
        """The body's surface from the inside point c out along d (the last crossing within `reach`)."""
        d = unit(d)
        ts = np.linspace(0, reach, 160)
        v = self.sample(V(c) + ts[:, None] * d)
        inside = np.nonzero(v < 0)[0]
        i = inside[0] if len(inside) else 0
        while i + 1 < len(ts) and v[i + 1] < 0:
            i += 1
        return V(c) + d * ts[i]

    def normal(self, p, e=0.01):
        o = np.eye(3) * e
        return unit([self.sample((p + o[i])[None])[0] - self.sample((p - o[i])[None])[0] for i in range(3)])

    def lock(self, base, flow, length, width, lift=0.25, thick=0.45, curl=0.0, seed=0, wisps=0.42):
        """A clump of fur on the surface at `base`, combed along `flow`: a long narrow lock and, beside most of them
        (`wisps`), a thin one of another length fanning out, no two clumps alike."""
        rng = np.random.default_rng((self.gid + 1) * 131 + seed)
        n = self.normal(base)
        f = V(flow, dtype=np.float64)
        f = unit(f - n * (f @ n))
        sd = np.cross(f, n)
        turn = lambda a: unit(f * math.cos(math.radians(a)) + sd * math.sin(math.radians(a)))  # noqa: E731
        self.blade(base, turn(rng.uniform(-9, 9)), n, length * rng.uniform(0.9, 1.1), width * rng.uniform(0.62, 0.86),
                   lift, thick * 1.1, curl + rng.uniform(-0.12, 0.12))
        first = 1 if rng.random() < 0.5 else -1
        for e in (first,) if rng.random() < wisps else ():
            b = base + sd * e * width * rng.uniform(0.3, 0.46) + f * length * rng.uniform(-0.06, 0.12)
            v = self.sample(b[None])[0]
            b = b - self.normal(b) * v  # back onto the skin
            self.blade(b, turn(e * rng.uniform(7, 24)), self.normal(b), length * rng.uniform(0.5, 0.86),
                       width * rng.uniform(0.34, 0.52), lift * rng.uniform(0.75, 1.25), thick, e * rng.uniform(0, 0.3),
                       fine=False)

    SKIP = ()  # the locks a sit folds into the skin (numbers printed by wolf_qa.py), left out

    def blade(self, base, f, n, length, width, lift, thick, curl, fine=True):
        """One lock: it leaves the skin lying flat on it (its root sunk, narrow and thin, so it grows out of the coat
        with no step), widens, then lifts off along a curve to its point."""
        sd = unit(np.cross(f, n))

        def at(t):
            up = lift * length * (max(t, 0) ** 1.7) * 0.92
            return base + f * length * t + n * up + sd * curl * length * (t * (1 - t) * 1.1 - t * t * 0.25)

        rows = ((-0.14, 0.55, 0.12, -0.016), (0.24, 1.0, 0.75, -0.004), (0.62, 0.72, 0.8, 0.0)) if fine else \
            ((-0.12, 0.6, 0.15, -0.014), (0.36, 1.0, 0.85, 0.0))
        vs, lk, gu = [], [], []
        for t, w, h, sink in rows:
            c = at(t) + n * sink
            d = unit(at(t + 0.05) - at(t - 0.05))
            top = unit(np.cross(sd, d))
            for x, up, g in ((0.5, 0.0, 0.0), (0.0, thick * h, 0.33), (-0.5, 0.0, 0.66)):
                vs.append(c + sd * width * w * x + top * width * up)
                gu.append(g)
                lk.append(max(t, 0.0))
        vs.append(at(1.0))
        lk.append(1.0)
        gu.append(0.33)
        m = len(rows)
        tip = m * 3
        fs = []
        for r in range(m - 1):
            a, b = r * 3, r * 3 + 3
            fs += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
            if r:
                fs.append((a + 2, a, b, b + 2))
        a = tip - 3
        fs += [(a, a + 1, tip), (a + 1, a + 2, tip), (a + 2, a, tip)]
        ax = [(vs[r * 3] + vs[r * 3 + 2]) / 2 + n * width * thick * 0.2 for r in range(m)] + [vs[tip]]

        def out(c):
            best = None
            for p, q in zip(ax, ax[1:]):
                e = q - p
                k = min(max((c - p) @ e / (e @ e), 0), 1)
                v = c - p - e * k
                if best is None or v @ v < best @ best:
                    best = v
            return best + n * 1e-5

        self.gid += 1
        if self.gid in self.SKIP:
            return
        rnd = float(np.random.default_rng(self.gid * 7).random())
        k = len(vs)
        o = mesh('lock', vs, fs, {'lk': lk, 'gid': [self.gid] * k, 'rnd': [rnd] * k, 'gu': gu}, out=out)
        self.parts.append((o, LOCK, 'Chest', {}))

    def ring(self, c, axis, count, length, width, flow, lift, seed, arc=(-180, 180), jitter=0.2, scale=None, skip=None):
        """Locks round `axis` at c; the angle is 0 on top, + to the right; scale(a) and flow(a, radial) per lock."""
        ax = unit(axis)
        top = unit(UP - ax * (UP @ ax))
        rt = V((1.0, 0, 0))
        rng = np.random.default_rng(seed)
        for i in range(count):
            a = arc[0] + (arc[1] - arc[0]) * (i + 0.5 + rng.uniform(-jitter, jitter)) / count
            if skip and skip(a):
                continue
            r = math.radians(a)
            radial = top * math.cos(r) + rt * math.sin(r)
            k = (scale(a) if scale else 1.0) * rng.uniform(0.85, 1.12)
            base = self.surface(c, radial)
            self.lock(base, flow(a, radial), length * k, width * min(1.15, k ** 0.5), lift * rng.uniform(0.8, 1.2),
                      curl=rng.uniform(-0.34, 0.34), seed=seed)

    def coat(self):
        """The wolf's outline: ruff in four rows, mane over the withers, cheeks, bib, breeches, belly, tail."""
        sp = [V(p) for p in self.SPINE]
        nx = unit(sp[6] - sp[4])

        def flow(a, radial):
            down = 0.5 * (1 - math.cos(math.radians(a))) * 0.75
            return -nx + V((0, 0, -down))

        def big(a):
            c = math.cos(math.radians(a))
            return 1.0 + 0.18 * max(c, 0) + 0.22 * max(-c, 0)

        self.ring(sp[4] + V((0, -0.05, -0.01)), nx, 13, 0.27, 0.15, flow, 0.42, 3, scale=big)
        self.ring(sp[4] + (sp[5] - sp[4]) * 0.55, nx, 13, 0.25, 0.135, flow, 0.5, 5, scale=big)
        self.ring(sp[5] + (sp[6] - sp[5]) * 0.25, nx, 12, 0.21, 0.12, flow, 0.5, 7, scale=big)
        self.ring(sp[6] + V((0, -0.03, 0)), nx, 9, 0.17, 0.11, flow, 0.62, 9, arc=(-125, 125))
        # cheeks: fans behind the jaw
        H = self.H
        for s in (-1, 1):
            for i, (dz, dy, ln, out) in enumerate(((0.055, -0.06, 0.15, 0.5), (0.01, -0.03, 0.19, 0.65),
                                                   (-0.04, 0.0, 0.21, 0.7), (-0.085, 0.035, 0.18, 0.55),
                                                   (-0.115, 0.075, 0.13, 0.35))):
                b = self.surface(H + V((0, dy, dz)), V((s, 0, -0.12 * i)))
                self.lock(b, V((s * out, -1.0, -0.15 - 0.33 * i)), ln, 0.1, 0.62, seed=40 + i)
            j = self.leg(s)
            for i, (dy, dz, ln) in enumerate(((0.0, 0.16, 0.2), (0.05, 0.05, 0.19), (-0.03, 0.02, 0.17),
                                              (0.03, -0.07, 0.15))):
                b = self.surface(j['shoulder'] + V((-s * 0.06, dy, dz)), (s, 0, 0.1))
                self.lock(b, (s * 0.1, -0.7, -1), ln, 0.12, 0.16, seed=50 + i)
        for i, x in enumerate((-0.045, 0.0, 0.045)):
            b = self.surface(H + V((x, -0.085, 0)), (0, 0, 1))
            self.lock(b, (x * 2, -1, 0.0), 0.15, 0.09, 0.5, seed=58 + i)
        # the mane down the withers to the middle of the back
        for i, y in enumerate((0.3, 0.2, 0.08, -0.05) if self.MANE else ()):
            for s in (-1, 1):
                b = self.surface((0, y, 0.95), V((s * (0.32 + 0.1 * (i % 2)), 0, 1)))
                self.lock(b, (s * 0.25, -1, 0.02), 0.2 - 0.02 * i, 0.12, 0.3, seed=60 + i)
        # the bib between the front legs, the belly's fringe
        for i, (y, z, ln) in enumerate(((0.45, 0.82, 0.22), (0.4, 0.74, 0.2))):
            for x in (-0.075, 0, 0.075):
                b = self.surface((x, 0.35, z), (0, 1, -0.15))
                self.lock(b, (x * 1.5, -0.3, -1), ln, 0.115, 0.3, seed=70 + i)
        for i, y in enumerate((0.16, 0.0)):
            for s in (-1, 1):
                b = self.surface((s * 0.05, y, 0.86), (s * 0.25, 0, -1))
                self.lock(b, (s * 0.1, -1, -0.5), 0.13, 0.1, 0.35, seed=80 + i)
        # over the croup and down the haunches
        for i, (y, n, ln, arc) in enumerate(((-0.12, 5, 0.18, 62), (-0.23, 6, 0.19, 78), (-0.36, 8, 0.2, 105), (-0.5, 7, 0.19, 95))):
            self.ring((0, y, 0.9), (0, 1, 0), n, ln, 0.13, lambda a, r: V((0, -1, -0.35 * abs(a) / 90)), 0.16, 120 + i,
                      arc=(-arc, arc))
        # claws
        for s in (-1, 1):
            j = self.leg(s)
            for q, k in ((j['fball'] + V((0, 0.1, -0.012)), 1.0), (j['hball'] + V((0, 0.095, -0.012)), 0.95)):
                for dx in (-0.045, -0.016, 0.016, 0.045):
                    self.claw(q + V((dx * k, 0.012 - abs(dx) * 0.7, 0)), 'Paw' if k == 1 else 'Foot', s)
        # behind the elbows, the breeches behind the thighs, over the hocks
        for s in (-1, 1):
            j = self.leg(s)
            self.lock(self.surface(j['elbow'] + V((0, 0, 0.05)), (s * 0.35, -1, 0)), (s * 0.1, -0.6, -1), 0.17, 0.09,
                      0.35)
            for i, (dy, dz, ln) in enumerate(((-0.02, 0.05, 0.15), (0.0, -0.03, 0.12))):
                b = self.surface(j['hip'] + V((s * 0.02, dy, dz)), (s * 0.35, -1, 0))
                self.lock(b, (s * 0.3, -1, -0.8), ln, 0.1, 0.4, seed=90 + i, wisps=0)
            b = self.surface(j['hock'] + V((0, 0, 0.05)), (0, -1, 0))
            self.lock(b, (0, -0.1, -1), 0.1, 0.06, 0.1, wisps=0)
        # the tail: rows of locks to a brush
        tl = self.tail()
        for i, (n, ln, w) in enumerate(((6, 0.17, 0.1), (7, 0.2, 0.11), (7, 0.2, 0.11), (6, 0.18, 0.1))):
            d = unit(tl[i + 2] - tl[i + 1])
            self.ring(tl[i + 1] + (tl[i + 2] - tl[i + 1]) * 0.35, d, n, ln, w, lambda a, r, d=d: d, 0.3, 100 + i)

    def claw(self, p, bone, s):
        vs = [p + V(q) for q in ((-0.011, 0, 0.01), (0.011, 0, 0.01), (0, 0, -0.014), (0, 0.05, -0.02))]
        o = mesh('claw', vs, [(0, 1, 3), (1, 2, 3), (2, 0, 3)], {'gid': [-2] * 4}, out=lambda c: c - p - V((0, 0.02, 0)))
        self.parts.append((o, CLAW, bone + ('L' if s < 0 else 'R'), {}))

    def wrap(self, name, ys, angles, zc, off, part, thick=0.022, bulge=0.0, bone='Chest', gid=-1):
        """A plate laid on the torso: ys(v, a) the place along the back for v in 0..1 across, `angles` round it (0 on
        top, + right); it stands `off` over the skin (+ `bulge` in the middle) with a skirt down to it."""
        nv = 3 if bulge else 2
        vs, gu, gv, rnd = [], [], [], []  # rnd -1: the skirt under the plate's edges
        outs = []
        length = 0.0
        prev = None
        for a in angles:
            r = math.radians(a)
            d = V((math.sin(r), 0, math.cos(r)))
            row = []
            for k in range(nv):
                v = k / (nv - 1)
                y = ys(v, a)
                p = self.surface((0, y, zc), d)
                n = self.normal(p)
                row.append((p + n * (off + bulge * (4 * v * (1 - v))), n, v))
            mid = row[nv // 2][0]
            length += 0 if prev is None else np.linalg.norm(mid - prev)
            prev = mid
            skirt = [(row[0][0] - row[0][1] * thick, row[0][1], 0.0)] + row + \
                    [(row[-1][0] - row[-1][1] * thick, row[-1][1], 1.0)]
            for q, (p, n, v) in enumerate(skirt):
                rnd.append(-1.0 if q in (0, len(skirt) - 1) else 0.0)
                vs.append(p)
                outs.append(n)
                gu.append(length)
                gv.append(v)
        m = nv + 2
        fs = []
        for i in range(len(angles) - 1):
            for k in range(m - 1):
                fs.append((i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k))
        c = sum(vs) / len(vs)
        tree = KDTree(len(vs))
        for i, p in enumerate(vs):
            tree.insert(Vector(p), i)
        tree.balance()

        def out(q):
            i = tree.find(Vector(q))[1]
            row = i // m
            ctr = (vs[row * m + 1] + vs[row * m + m - 2]) / 2
            e = q - ctr
            return outs[i] + unit(e) * 1.2 if np.linalg.norm(e) > 1e-6 else outs[i]

        del c
        o = mesh(name, vs, fs, {'gu': gu, 'gv': gv, 'rnd': rnd, 'gid': [gid] * len(vs)}, out=out)
        self.parts.append((o, part, bone, {}))
        return vs

    def stud(self, p, n, r, part=METAL, bone='Chest', flatness=0.5, sides=6):
        """A domed rivet (a low cone frustum)."""
        n = unit(n)
        u = unit(np.cross(n, (0.3, 1, 0.2)))
        w = np.cross(n, u)
        vs = []
        for rr, h in ((r, -0.3), (r * 0.7, flatness)):
            for i in range(sides):
                a = 2 * math.pi * i / sides
                vs.append(p + (u * math.cos(a) + w * math.sin(a)) * rr + n * r * h)
        fs = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
        fs.append(tuple(range(sides, sides * 2)))
        o = mesh('stud', vs, fs, {'gid': [-2] * len(vs), 'gu': [0] * len(vs), 'gv': [0.0] * sides + [0.5] * sides},
                 out=lambda c: (c - p) + n * 1e-4)
        self.parts.append((o, part, bone, {}))

    def shard(self, base, d, length, r, bone='Chest', sides=5, seed=0, part=ICE, soft=True):
        """A splinter of ice: a crooked faceted spike, flat shaded."""
        rng = np.random.default_rng(seed)
        d = unit(d)
        u = unit(np.cross(d, (0.2, 0.9, 0.4)))
        w = np.cross(d, u)
        vs, lk = [], []
        lean = (u * rng.uniform(-1, 1) + w * rng.uniform(-1, 1)) * length * 0.06
        for t, rr in ((-0.15, 0.8), (0.28, 1.0), (0.66, 0.62)):
            for i in range(sides):
                a = 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / sides
                k = r * rr * rng.uniform(0.82, 1.15)
                vs.append(base + d * length * (t + rng.uniform(-0.05, 0.05)) + (u * math.cos(a) + w * math.sin(a)) * k
                          + lean * t)
                lk.append(max(t, 0))
        vs.append(base + d * length + lean)
        lk.append(1)
        fs = []
        for q in range(2):
            for i in range(sides):
                j = (i + 1) % sides
                fs.append((q * sides + i, q * sides + j, (q + 1) * sides + j, (q + 1) * sides + i))
        fs += [(2 * sides + i, 2 * sides + (i + 1) % sides, 3 * sides) for i in range(sides)]
        fs = [t for f in fs for t in ([f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])])]
        self.gid += 1

        def out(c):
            q = c - base
            return q - d * (q @ d)

        o = mesh('shard', vs, fs, {'lk': lk, 'gid': [self.gid if soft else -2] * len(vs),
                                   'rnd': [rng.random()] * len(vs)}, smooth=False, out=out)
        self.parts.append((o, part, bone, {}))

    def crescent(self, c, right, up, R, thick, bone='Chest', gid=-2, segs=12, width=0.45, sweep=(-2.25, 2.25), taper=0.9):
        """A crescent plate with a raised middle: horns along `up`, facing right x up."""
        right, up = unit(right), unit(up)
        n = np.cross(right, up)
        vs, lk = [], []
        for i in range(segs + 1):
            t = i / segs
            a = sweep[0] + (sweep[1] - sweep[0]) * t  # 0 = the belly of the moon (down)
            po = V((math.sin(a), -math.cos(a))) * R
            k = math.cos((t - 0.5) * math.pi) ** taper if 0 < t < 1 else 0.0
            pi_ = po * (1 - width * k)
            pm = (po + pi_) / 2
            for q, h in ((po, 0.0), (pm, 0.5), (pi_, 0.0), (pm, -0.5)):
                vs.append(c + right * q[0] + up * q[1] + n * h * thick * (0.25 + 0.75 * k))
                lk.append(t)
        fs = []
        for i in range(segs):
            for k in range(4):
                a, b = i * 4 + k, i * 4 + (k + 1) % 4
                fs.append((a, b, b + 4, a + 4))
        mids = [(vs[i * 4] + vs[i * 4 + 2]) / 2 for i in range(segs + 1)]

        def out(q):
            return q - min(mids, key=lambda m: np.linalg.norm(q - m))

        m = len(vs)
        o = mesh('crescent', vs, fs, {'gid': [gid] * m, 'gv': [0.0, 0.5, 0.0, 0.5] * (segs + 1),
                                      'gu': [x * R * 4 for x in lk], 'rnd': [2.0] * m}, out=out)
        self.parts.append((o, METAL, bone, {}))

    def cuff(self, limb, t0, t1, r, part, bone, rings=3, sides=8, flare=0.006, gid=-2):
        """A band round a leg: from t0 to t1 of the bone (a, b)."""
        a, b = limb
        d = unit(b - a)
        u = unit(np.cross(d, (1, 0, 0)))
        w = np.cross(d, u)
        vs, gu, gv = [], [], []
        for i in range(rings):
            t = i / (rings - 1)
            c = a + (b - a) * (t0 + (t1 - t0) * t)
            rr = r[0] + (r[1] - r[0]) * t + (flare if 0 < i < rings - 1 else 0)
            for k in range(sides + 1):
                q = 2 * math.pi * k / sides
                vs.append(c + (u * math.cos(q) + w * math.sin(q)) * rr)
                gu.append(q * rr)
                gv.append(t)
        m = sides + 1
        fs = [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for i in range(rings - 1)
              for k in range(sides)]

        def out(c):
            q = c - a
            return q - d * (q @ d)

        o = mesh('cuff', vs, fs, {'gu': gu, 'gv': gv, 'gid': [gid] * len(vs)}, out=out)
        self.parts.append((o, part, bone, {}))

    def ringlet(self, c, axis, R, r, bone, seg=10, sides=4, part=METAL):
        """A small metal ring round `axis`."""
        ax = unit(axis)
        u = unit(np.cross(ax, (0.2, 0.3, 1)))
        w = np.cross(ax, u)
        vs = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rad = u * math.cos(a) + w * math.sin(a)
            for k in range(sides):
                b = 2 * math.pi * k / sides
                vs.append(c + rad * (R + r * math.cos(b)) + ax * r * math.sin(b))
        fs = [(i * sides + k, i * sides + (k + 1) % sides, ((i + 1) % seg) * sides + (k + 1) % sides,
               ((i + 1) % seg) * sides + k) for i in range(seg) for k in range(sides)]

        def out(q):
            e = q - c
            e = e - ax * (e @ ax)
            return q - (c + unit(e) * R)

        o = mesh('ring', vs, fs, {'gid': [-2] * len(vs), 'gv': [0.5, 0.3, 0.0, 0.3] * seg}, out=out)
        self.parts.append((o, part, bone, {}))

    def strip(self, name, pts, widths, thick, hint, part, bone):
        """A hanging strip (cloth, thong) with a back: two flat faces."""
        vs, gu, gv = [], [], []
        ln = 0.0
        hint = unit(hint)
        for i, p in enumerate(pts):
            p = V(p)
            d = unit(V(pts[min(i + 1, len(pts) - 1)]) - V(pts[max(i - 1, 0)]))
            sd = unit(np.cross(d, hint))
            nm = np.cross(sd, d)
            ln += 0 if i == 0 else np.linalg.norm(p - V(pts[i - 1]))
            for q, v in ((sd * widths[i] / 2, 0), (nm * thick, 0.5), (-sd * widths[i] / 2, 1), (-nm * thick, 0.5)):
                vs.append(p + q)
                gu.append(ln)
                gv.append(v)
        fs = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(len(pts) - 1)
              for k in range(4)]
        fs.append((len(pts) * 4 - 4, len(pts) * 4 - 3, len(pts) * 4 - 2, len(pts) * 4 - 1))
        ctr = [V(p) for p in pts]

        def out(q):
            return q - min(ctr, key=lambda m: np.linalg.norm(q - m))

        o = mesh(name, vs, fs, {'gu': gu, 'gv': gv, 'gid': [-2] * len(vs)}, out=out)
        self.parts.append((o, part, bone, {}))

    def bracers(self):
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            self.cuff((j['elbow'], j['wrist']), 0.36, 0.92, (0.071, 0.064), LEATHER, 'Fore' + t, rings=4, sides=9, gid=-1)
            for k in (0.36, 0.9):
                self.cuff((j['elbow'], j['wrist']), k - 0.045, k + 0.045, (0.077, 0.073), METAL, 'Fore' + t, rings=3,
                          sides=9, flare=0.008, gid=-1)

    def disc(self, p, n, r, sides=10):
        """A round silver boss with a raised six-armed star."""
        n = unit(n)
        u = unit(np.cross(n, (0, 1, 0.01)))
        w = np.cross(n, u)
        vs, gv = [], []
        for rr, hh, g in ((r, -0.25, 0), (r * 0.92, 0.12, 0.1), (r * 0.7, 0.05, 0.0)):
            for i in range(sides):
                a = 2 * math.pi * i / sides
                vs.append(p + (u * math.cos(a) + w * math.sin(a)) * rr + n * r * hh)
                gv.append(g)
        vs.append(p + n * r * 0.4)
        gv.append(0.6)
        fs = [(q * sides + i, q * sides + (i + 1) % sides, (q + 1) * sides + (i + 1) % sides, (q + 1) * sides + i)
              for q in range(2) for i in range(sides)]
        fs += [(2 * sides + i, 2 * sides + (i + 1) % sides, 3 * sides) for i in range(sides)]
        o = mesh('disc', vs, fs, {'gid': [-2] * len(vs), 'gu': [0] * len(vs), 'gv': gv}, smooth=False, out=lambda c: (c - p) * 0.2 + n)
        self.parts.append((o, METAL, 'Chest', {}))

    def extras(self):
        self.gid = 0
        self.parts = []
        for s, t in ((-1, 'L'), (1, 'R')):
            self.parts.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Head', segments=14,
                                     rings=10, keep_deg=80))
            self.parts.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.1, self.gaze(s), 'Lid' + t, segs=8,
                                     rings=6))
        self.coat()
        self.gear()
        return self.parts

    def gear(self):
        pass

    # -------------------------------------------------------------------------------------- weights, uv, shading

    def skin(self, pet, bone, part, w):
        """Laid pieces bend with the skin under them: a lock or a shard by the weights at its root, a strap or a plate
        vertex by vertex (gid -1), rigid fittings (gid -2) stay on their bone. Also bakes `vao`, the occlusion of the
        whole mesh (locks and gear included) per vertex."""
        me = pet.data
        co = pk.coords(pet)
        gid = np.zeros(len(co), dtype=np.float32)
        me.attributes['gid'].data.foreach_get('value', gid)
        gid = np.round(gid).astype(int)
        lk = np.zeros(len(co), dtype=np.float32)
        me.attributes['lk'].data.foreach_get('value', lk)
        body = np.nonzero(part == cr.PART_BODY)[0]
        tree = KDTree(len(body))
        for i in body:
            tree.insert(Vector(co[i]), int(i))
        tree.balance()

        self.sink_under(me, co, part)

        def near(p, k=4):
            hits = tree.find_n(Vector(p), k)
            ws = V([1 / (h[2] + 0.01) for h in hits])
            return sum(x * w[h[1]] for x, h in zip(ws, hits)) / ws.sum()

        out = w.copy()
        skin = [tuple(p.vertices) for p in me.polygons if part[p.vertices[0]] == cr.PART_BODY]
        skin_tree = BVHTree.FromPolygons([tuple(c) for c in co], skin)
        for i in np.nonzero(gid == -1)[0]:  # exactly as the point of the skin under it
            q, _, f, _ = skin_tree.find_nearest(Vector(co[i]))
            a, b, c = (V(co[v]) for v in skin[f])
            m = np.linalg.lstsq(np.stack([a, b, c], axis=1), V(q), rcond=None)[0]
            m = np.clip(m, 0, 1)
            out[i] = sum(k * w[v] for k, v in zip(m / m.sum(), skin[f]))
        for g in range(1, self.gid + 1):
            idx = np.nonzero(gid == g)[0]
            if len(idx):
                root = co[idx[lk[idx] < 0.2]].mean(axis=0)
                out[idx] = near(root, 6)
                if part[idx[0]] == LOCK:  # the lock bends with the skin it lies on; a free tip follows its root more
                    base = out[idx[0]].copy()
                    for i in idx:
                        free = tree.find(Vector(co[i]))[2]
                        k = min(lk[i], 0.8) * tx.smooth(0.16, 0.05, np.array([free]))[0]
                        own = near(co[i], 6)
                        if own @ base > 0.02 * (base @ base):
                            out[i] = base * (1 - k) + own * k
        extra = {}
        for key in ('rnd', 'gv'):
            extra[key] = np.zeros(len(co), dtype=np.float32)
            me.attributes[key].data.foreach_get('value', extra[key])
        self.rest = (co.copy(), part.copy(), lk.copy(), extra['rnd'], gid.copy())  # studs / SCALE, for the measurements (wolf_qa.py)
        order = np.argsort(-out, axis=1)
        cut = np.zeros_like(out)
        rows = np.arange(len(out))[:, None]
        cut[rows, order[:, :4]] = out[rows, order[:, :4]]
        cut[cut < 0.02] = 0
        out = cut / cut.sum(axis=1, keepdims=True)

        bvh = BVHTree.FromPolygons([tuple(c) for c in co], [tuple(p.vertices) for p in me.polygons])
        nrm = np.empty(len(co) * 3, dtype=np.float32)
        me.vertex_normals.foreach_get('vector', nrm)
        nrm = nrm.reshape(-1, 3)
        k = np.arange(28) + 0.5
        phi = math.pi * (1 + 5 ** 0.5) * k
        z = np.sqrt(k / 28)  # cosine weighted
        rad = np.sqrt(1 - z * z)
        dirs = np.stack([rad * np.cos(phi), rad * np.sin(phi), z], axis=1)
        vao = np.ones(len(co), dtype=np.float32)
        for i in range(len(co)):
            m = sdf.rot_between((0, 0, 1), nrm[i]) if np.linalg.norm(nrm[i]) > 0.5 else np.eye(3)
            o = Vector(co[i] + nrm[i] * 0.006)
            hit = 0.0
            for d in dirs @ m.T:
                h = bvh.ray_cast(o, Vector(d), 0.26)
                if h[0] is not None:
                    hit += 1 - h[3] / 0.26 * 0.6
            vao[i] = 1 - hit / len(dirs)
        me.attributes.new('vao', 'FLOAT', 'POINT').data.foreach_set('value', vao)
        return out

    SINK = 0.022

    def sink_under(self, me, co, part):
        """The skin hidden under the straps and plates drawn in a little, so no pose brings it through them."""
        plates = [tuple(p.vertices) for p in me.polygons if part[p.vertices[0]] == LEATHER]
        tree = BVHTree.FromPolygons([tuple(c) for c in co], plates)
        nrm = np.empty(len(co) * 3, dtype=np.float32)
        me.vertex_normals.foreach_get('vector', nrm)
        nrm = nrm.reshape(-1, 3)
        body = part == cr.PART_BODY
        hid = np.zeros(len(co))
        for i in np.nonzero(body)[0]:
            hid[i] = tree.ray_cast(Vector(co[i] - nrm[i] * 0.004), Vector(nrm[i]), 0.12)[0] is not None
        a = cr.adjacency(me, body)
        for _ in range(2):
            hid = np.maximum(hid * 0.999, 0) if _ else hid
            hid = np.where(hid > 0.99, hid, 0.5 * (a @ hid))
        co[body] -= nrm[body] * (self.SINK * hid[body])[:, None]
        me.vertices.foreach_set('co', co.astype(np.float32).ravel())
        me.update()

    def own_uv(self, bm, uvl):
        """Every lock unfolds into one strip instead of the projection's crumbs."""
        lg = bm.verts.layers.float.get('gid')
        lk = bm.verts.layers.float.get('lk')
        pl = bm.verts.layers.int.get('part')
        fa = [f for f in bm.faces if f.verts[0][pl] == cr.PART_BODY]
        a3 = sum(f.calc_area() for f in fa)
        a2 = 0.0
        for f in fa:
            p = [l[uvl].uv for l in f.loops]
            a2 += abs((p[1] - p[0]).cross(p[2] - p[0])) / 2
        k = math.sqrt(a2 / a3)
        gu = bm.verts.layers.float.get('gu')
        groups = {}
        for f in bm.faces:
            if f.verts[0][pl] == LOCK:
                groups.setdefault(round(f.verts[0][lg]), []).append(f)
        for n, (g, fs) in enumerate(sorted(groups.items())):
            vs = {v for f in fs for v in f.verts}
            root = [v for v in vs if v[lk] < 0.1]
            tip = next(v for v in vs if v[lk] > 0.9)
            length = (tip.co - root[0].co).length
            wide = max((x.co - y.co).length for x in vs for y in vs if abs(x[lk] - 0.3) < 0.1 and abs(y[lk] - 0.3) < 0.1)
            o = Vector((10 + n * 1.0, 0))
            for f in fs:
                us = sorted({round(v[gu], 2) for v in f.verts if v[lk] < 0.9})
                back = us[0] < 0.1 and us[-1] > 0.5
                for l in f.loops:
                    v = l.vert
                    u = v[gu]
                    if back and u < 0.1:
                        u = 0.99  # the seam: the underside closes past the last edge
                    if v[lk] > 0.9:
                        u = 0.495
                    x = (u - 0.495) * wide * 1.9
                    l[uvl].uv = o + Vector((x, v[lk] * length)) * k

    def trim(self, ctx):
        """The thin silver binding along both edges of the straps and plates."""
        gv = ctx.f['gv']
        return tx.smooth(0.13, 0.09, np.minimum(gv, 1 - gv) * 2) * (ctx.f['gid'] < -0.5) * (ctx.f['gid'] > -1.5)

    def metal_rough(self, ctx):
        out = np.zeros((ctx.n, 3))
        out[:, 1] = 0.88
        out[ctx.w('Head') > 2] = 0
        for part, rough, metal in ((cr.PART_EYE, 0.12, 0), (LEATHER, 0.62, 0), (METAL, 0.4, 0.4), (ICE, 0.16, 0), (GEM, 0.12, 0),
                                   (CLOTH, 0.9, 0)):
            out[ctx.part == part, 1] = rough
            out[ctx.part == part, 2] = metal
        t = (self.trim(ctx) > 0.5) & (ctx.part == LEATHER)
        out[t, 1], out[t, 2] = 0.4, 0.4
        nd = np.linalg.norm(ctx.P - (self.H + self.v(self.NOSE)), axis=1)
        out[(nd < self.NOSE_R * 1.05) & (ctx.part == 0), 1] = 0.35
        return out

    # --------------------------------------------------------------------------------------------------- paint

    BACK = '#8FB0D0'
    RIDGE = '#5C7FA8'
    BASE = '#DDE8F2'
    PALE = '#FBFDFF'
    DARK = '#1E2A4A'
    TIP = '#FFFFFF'
    LEATHER_COL = '#26345A'
    LINE = '#1B2238'
    MASK = 0.8

    def fur(self, ctx):
        n = super().fur(ctx)
        frames = tx.bone_frames(ctx.bones)
        self.clump = tx.fur_height(ctx.P, ctx.W, frames, across=(9.0, 24.0), along=(2.4, 5.0), amps=(0.65, 0.35))
        n[(ctx.part >= LEATHER)] = (0, 0, 1)
        lm = ctx.part == LOCK
        # locks: strands running to the tip
        gu, rnd = ctx.f['gu'], ctx.f['rnd']
        q = np.stack([gu * 24 + rnd * 50, ctx.f['lk'] * 2.0, rnd * 91], axis=1)
        self.strand = tx.vnoise(q)
        n[lm, 0] = np.clip(self.strand[lm] * 0.35, -0.4, 0.4)
        n[lm] /= np.linalg.norm(n[lm], axis=1)[:, None]
        return n

    def paint(self, ctx):
        P, N = ctx.P, ctx.N
        H = self.H
        h = tx.hexc
        n1 = tx.fbm(P, 3.0, 3)
        n2 = tx.fbm(P, 15.0, 2, seed=5)
        cl = self.clump * (1 - 0.65 * self.head_mask(ctx))
        locks = ctx.part == LOCK
        furry = locks | (ctx.part == cr.PART_BODY)
        jag = 0.05 * cl + 0.025 * n2
        y, z = P[:, 1], P[:, 2]
        # three coats by height: the dark ridge, the back, the base, the pale underside
        back = np.interp(y, [-1.0, -0.6, -0.2, 0.2, 0.5, 0.75, 1.0], [0.62, 0.86, 0.9, 0.93, 1.0, 1.1, 1.2]) + self.CAPE
        belly = np.interp(y, [-1.0, -0.6, -0.2, 0.2, 0.45, 0.7], [0.3, 0.6, 0.83, 0.78, 0.84, 1.02])
        col = np.tile(h(self.BASE), (ctx.n, 1))
        col = tx.mix(col, h(self.BACK), tx.smooth(-0.045, 0.03, z - back + jag))
        col = tx.mix(col, h(self.RIDGE), tx.smooth(0.0, 0.06, z - back - 0.13 + jag) * 0.85)
        col = tx.mix(col, h(self.PALE), tx.smooth(0.03, -0.05, z - belly + jag) * 0.9)
        bib = np.zeros(ctx.n)
        if self.BIB:  # the bright chest and throat
            bib = tx.smooth(0.24, 0.42, y + 0.6 * jag) * tx.smooth(1.1, 0.94, z + jag) * tx.smooth(0.5, 0.62, z)
            bib = bib * (1 - self.head_mask(ctx) * (~locks)) * 0.95
            col = tx.mix(col, h(self.BIB), bib)
        # legs: pale inside, dark fronts running into the toes
        fore = ctx.w('ForeL', 'ForeR', 'WristL', 'WristR', 'ShinL', 'ShinR', 'HockL', 'HockR')
        col = tx.mix(col, h(self.BACK), fore * tx.smooth(0.1, 0.8, np.abs(P[:, 0] * 0 + N[:, 1]) + 0.3 * cl) * 0.45)
        toes = ctx.w('PawL', 'PawR', 'FootL', 'FootR')
        col = tx.mix(col, h(self.SOCK), np.clip(toes + fore * tx.smooth(0.35, 0.15, z + 0.04 * cl), 0, 1) * 0.75)
        # the tail: dark on top, dark brush
        tail = ctx.group('Tail')
        ts, _ = ctx.polyline(self.tail())
        col = tx.mix(col, h(self.BACK), tail * tx.smooth(-0.1, 0.4, N[:, 2] - N[:, 1] * 0.4 + 0.4 * cl) * 0.8)
        col = tx.mix(col, h(self.DARK), tail * tx.smooth(0.74, 0.9, ts + 0.08 * cl) * 0.85)
        # the face: a dark cap to the brow, a pale muzzle, cheeks and brow spots, dark ears
        rel = P - H
        hd = self.head_mask(ctx) * (~locks)
        ax = np.abs(rel[:, 0])
        cap = tx.smooth(-0.01, 0.03, rel[:, 2] - 0.035 - 0.5 * np.clip(ax - 0.06, 0, 1) + 0.045 * cl + 0.02 * ctx.furh)
        col = tx.mix(col, h(self.BACK), cap * hd)
        bridge = tx.smooth(0.04, 0.02, ax + 0.008 * cl) * tx.smooth(0.1, 0.2, rel[:, 1]) * tx.smooth(0.1, 0.5, N[:, 2])
        col = tx.mix(col, h(self.RIDGE), bridge * hd * 0.7)
        muz = tx.smooth(0.0, -0.04, rel[:, 2] + 0.03 * cl + 0.015 * ctx.furh) * tx.smooth(-0.12, -0.02, rel[:, 1])
        col = tx.mix(col, h(self.PALE), muz * hd)
        for s in (-1, 1):
            c = self.eye_centre(s)
            q = P - c
            sp = np.linalg.norm((q - V((-s * 0.02, 0.0, 0.058))) * V((1, 0.7, 1.5)), axis=1)
            col = tx.mix(col, h(self.PALE), tx.smooth(0.036, 0.02, sp + 0.012 * cl) * hd)
            # the mask: a dark streak from the eye's inner corner back to the cheek
            st, sd = seg_dist(P, c + V((-s * 0.026, 0.05, -0.022)), c + V((s * 0.055, -0.07, 0.03)))
            col = tx.mix(col, h(self.DARK), tx.smooth(0.036 - 0.014 * st, 0.018 - 0.01 * st, sd + 0.006 * cl) * hd * self.MASK)
        col = self.face_lines(ctx, col, hd, line=self.LINE, nose='#14161F', rims=0.95, mouth_w=0.012)
        # the closed mouth: one dark line under the flews, turned up at its corner; the lower jaw in its shade
        zl = np.interp(rel[:, 1], [0.08, 0.12, 0.19, 0.28, 0.36], [-0.126, -0.116, -0.112, -0.113, -0.107])
        span = tx.smooth(0.08, 0.12, rel[:, 1]) * tx.smooth(0.8, 0.5, N[:, 2]) * hd
        col = tx.mix(col, h(self.LINE), tx.smooth(0.0135, 0.0015, np.abs(rel[:, 2] - zl)) * span)
        col = tx.mix(col, col * 0.78, tx.smooth(0.0, -0.02, rel[:, 2] - zl) * span)
        for s in (-1, 1):
            we, te, front, core = self.ear_regions(ctx, s, n2)
            we = we * (~locks)
            col = tx.mix(col, h(self.RIDGE), we * tx.smooth(0.2, -0.2, front) * 0.9)
            col = tx.mix(col, h(self.DARK), we * tx.smooth(0.55, 0.85, te + 0.06 * cl))
            col = tx.mix(col, h(self.INNER), tx.smooth(0.25, 0.6, front) * core * we * tx.smooth(0.9, 0.7, te) * 0.85)
        fr = tx.bone_frames(ctx.bones)[ctx.names.index('Head')]
        hs = tx.strands(P, fr, 44.0, 9.0) + 0.5 * tx.strands(P, fr, 90.0, 16.0, seed=4)
        col = col * (1 + 0.13 * np.clip(hs * 1.6, -1, 0.7) * hd * tx.smooth(0.33, 0.27, rel[:, 1]))[:, None]
        # painted clumps on the skin, root to tip on the locks
        col[furry] = (col * (1 + 0.2 * np.clip(cl * 2.0, -1, 0.7) + 0.06 * n1 + (0.09 + 0.08 * hd) * ctx.furh)[:, None])[furry]
        lk = ctx.f['lk']
        rnd = ctx.f['rnd']
        gu = ctx.f['gu']
        # the root wears the coat it grows out of; each lock lightens to its own depth and strength
        own = np.modf(rnd * 7.31)[0]
        root = tx.mix(col * 0.9, col * 1.03, tx.smooth(0.0, 0.45, lk))
        pale = tx.smooth(0.24 + 0.26 * own, 0.95, lk + 0.2 * self.strand)
        pale = pale + 0.35 * tx.smooth(0.22, 0.05, np.abs(gu - 0.33)) * tx.smooth(0.15, 0.7, lk)
        lockc = tx.mix(root, h(self.TIP), np.clip(pale, 0, 1) * self.TIP_K * (0.72 + 0.36 * rnd))
        tone = 1 + tx.smooth(0.05, 0.5, lk) * (0.2 * (rnd - 0.5) + 0.2 * np.clip(self.strand * 1.5, -1, 0.6))
        lockc = lockc * tone[:, None]
        col = np.where(locks[:, None], lockc, col)
        # shading: the field's fine occlusion on the skin, the whole mesh's on everything
        vao = ctx.f['vao']
        shade = tx.hexc(self.SHADE)
        ao = np.where(ctx.part == cr.PART_BODY, 0.55 + 0.45 * ctx.ao, 1.0) * (0.5 + 0.5 * tx.smooth(0.0, 0.8, vao))
        ao = np.where((ctx.part == cr.PART_EYE) | (ctx.part == cr.PART_LID), 1.0, ao)
        ao = ao + (1 - ao) * 0.55 * bib * furry
        cav = np.where(ctx.part == cr.PART_BODY, 0.8 + 0.2 * ctx.cav, 1.0)
        col = col * (shade + (1 - shade) * ao[:, None]) * cav[:, None]
        col = col * (0.94 + 0.1 * np.clip(N[:, 2], -0.4, 1))[:, None]
        lidm = ctx.part == cr.PART_LID
        col[lidm] = tx.mix(np.tile(h(self.BACK) * 0.8, (lidm.sum(), 1)), h(self.LINE),
                           tx.smooth(0.55, 0.95, ctx.f['rim'][lidm]))
        self.paint_gear(ctx, col, ao)
        col[ctx.part == CLAW] = h(self.LINE) * 1.3
        col = self.eyes(ctx, col)
        return np.clip(col, 0, 1)

    BIB = None
    CAPE = 0.07  # how high the dark back starts
    SOCK = '#FBFDFF'
    INNER = '#B9A9B4'
    TIP_K = 0.75
    SHADE = '#5F6F9A'
    BRASS = False

    def paint_gear(self, ctx, col, ao):
        h = tx.hexc
        P, N = ctx.P, ctx.N
        gu, gv = ctx.f['gu'], ctx.f['gv']
        n3 = tx.fbm(P, 45.0, 3, seed=9)
        n4 = tx.fbm(P, 9.0, 2, seed=2)
        edge = np.minimum(gv, 1 - gv) * 2  # 0 at the edge, 1 in the middle
        shade = (0.35 + 0.65 * ao)[:, None]
        m = ctx.part == LEATHER
        base = np.tile(h(self.LEATHER_COL), (ctx.n, 1)) * (1 + 0.16 * n3 + 0.14 * n4)[:, None]
        base = tx.mix(base, h(self.LEATHER_WEAR), tx.smooth(0.3, 0.1, edge + 0.1 * n3) * 0.6)
        base = tx.mix(base, h(self.LEATHER_WEAR), tx.smooth(0.4, 0.7, n4 + 0.4 * n3) * 0.2)
        stitch = tx.smooth(0.075, 0.03, np.abs(edge - 0.32)) * (np.sin(gu * 230) > -0.2)
        base = tx.mix(base, h(self.THREAD), stitch * 0.9)
        base = base * (1 - 0.35 * tx.smooth(0.1, 0.0, np.abs(edge - 0.32) - 0.03) * (1 - stitch))[:, None]
        leather = base
        m = ctx.part == METAL
        sky = np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
        band = tx.smooth(0.35, 0.75, sky) - 0.35 * tx.smooth(0.8, 0.95, sky)
        metal = tx.mix(np.tile(h('#8E97A8'), (ctx.n, 1)), h('#F2F6FC'), np.clip(band + 0.2 * n3, 0, 1))
        metal = tx.mix(metal, h('#FFFFFF'), tx.smooth(0.3, 0.55, gv) * 0.35)
        metal = tx.mix(metal, h('#2C3140'), tx.smooth(0.25, 0.6, n4 + 0.5 * n3) * 0.4)
        moon = ctx.f['rnd'] > 1.5  # a crescent: a bright rim, a dark engraved line inside it
        metal = tx.mix(metal, h('#FFFFFF'), tx.smooth(0.14, 0.08, gv) * moon * 0.7)
        metal = tx.mix(metal, h('#3E4460'), tx.smooth(0.06, 0.025, np.abs(gv - 0.2)) * moon * 0.75)
        scr = tx.vnoise(np.stack([P[:, 0] * 160 + P[:, 2] * 60, P[:, 1] * 20, P[:, 2] * 14], axis=1))
        metal = tx.mix(metal, h('#FFFFFF'), tx.smooth(0.6, 0.8, scr) * 0.4)
        col[m] = (metal * shade)[m]
        m = ctx.part == LEATHER
        trim = self.trim(ctx)
        col[m] = (tx.mix(leather, metal, trim) * shade)[m]
        m = ctx.part == ICE
        lk = ctx.f['lk']
        f1, f2 = tx.worley(P, 13.0, seed=3)
        ice = tx.mix(np.tile(h('#1766B4'), (ctx.n, 1)), h('#4CC3F8'), tx.smooth(0.0, 0.5, lk))
        ice = tx.mix(ice, h('#F1FCFF'), tx.smooth(0.55, 1.0, lk + 0.15 * n4))
        ice = ice * (0.84 + 0.3 * np.clip(0.4 * N[:, 2] + 0.6 * N[:, 0] * 0.6 + 0.35, 0, 1))[:, None]
        ice = tx.mix(ice, h('#FFFFFF'), tx.smooth(0.07, 0.015, f2 - f1) * 0.65)
        col[m] = np.clip(ice * (0.6 + 0.4 * ao)[:, None], 0, 1)[m]
        m = ctx.part == GEM
        gem = tx.mix(np.tile(h('#6A5AC8'), (ctx.n, 1)), h('#EDE8FF'), tx.smooth(0.0, 1.0, lk + 0.3 * n4))
        col[m] = gem[m]
        m = ctx.part == CLOTH
        weave = np.sin(gu * 420) * np.sin(gv * 60)
        cloth = np.tile(h(self.CLOTH_COL), (ctx.n, 1)) * (1 + 0.1 * weave + 0.2 * n4)[:, None]
        cloth = tx.mix(cloth, h(self.THREAD), tx.smooth(0.16, 0.06, edge) * 0.6)
        col[m] = (cloth * shade)[m]

    LEATHER_WEAR = '#5A6FA0'
    THREAD = '#C9CED6'
    CLOTH_COL = '#B07A34'


class IceWolf(Wolf):
    ID = 'pet_wolf_ice'
    SKIP = (50, 52, 105, 113, 158, 162, 166, 168)
    IRIS = ('#A8F4FF', '#1FA4F0', '#0E2A55')
    SCLERA = '#1B2238'

    def gear(self):
        sp = [V(p) for p in self.SPINE]
        nx = unit(sp[6] - sp[4])
        # the crown: ice growing out of the ruff, tallest over the withers
        top = unit(UP - nx * (UP @ nx))
        for i, (a, ln, r, back) in enumerate(((0, 0.62, 0.075, 0.75), (-27, 0.48, 0.062, 0.7), (25, 0.5, 0.064, 0.8),
                                              (-54, 0.38, 0.054, 0.7), (52, 0.36, 0.054, 0.6), (-84, 0.2, 0.032, 0.7),
                                              (80, 0.21, 0.034, 0.7))):
            r_ = math.radians(a)
            d = top * math.cos(r_) + V((1, 0, 0)) * math.sin(r_)
            b = self.surface(sp[4] + V((0, -0.02, 0)), d)
            self.shard(b, d - nx * back, ln, r, seed=11 + i)
        for i, (y, x, ln) in enumerate(((0.12, 0.0, 0.36), (0.0, 0.02, 0.28), (-0.12, -0.01, 0.21), (-0.24, 0.0, 0.15))):
            b = self.surface((x, y, 0.95), (x, 0, 1))
            self.shard(b, (x * 4, -0.95, 0.85), ln, 0.044 - 0.005 * i, seed=31 + i)
        self.harness()

    def harness(self):
        full = list(np.linspace(-180, 180, 19))
        self.wrap('girth', lambda v, a: -0.045 + 0.12 * v, full, 0.88, 0.026, LEATHER)
        for a in (-125, -58, 58, 125):
            r = math.radians(a)
            p = self.surface((0, 0.015, 0.88), (math.sin(r), 0, math.cos(r)))
            n = self.normal(p)
            self.stud(p + n * 0.03, n, 0.024)
        for s in (-1, 1):
            p = self.surface((0, 0.015, 0.9), (s, 0, 0.05))
            n = self.normal(p)
            self.disc(p + n * 0.036, n, 0.085)
            self.stud(p + n * 0.055, n, 0.036, part=ICE, flatness=0.7)
        self.bracers()
        self.fang()

    def fang(self):
        """The necklace: a cord under the ruff, an ice fang in a silver cap on the chest."""
        c = V((0, 0.36, 0.93))
        pts = []
        for s in (-1, 1):
            for a in (75, 45, 18):
                r = math.radians(a)
                d = V((s * math.sin(r), math.cos(r), 0.55 * (a / 75) - 0.12))
                p = self.surface(c, d)
                pts.append((s, a, p + self.normal(p) * 0.085))
        left = [p for s, a, p in pts if s < 0]
        right = [p for s, a, p in pts if s > 0][::-1]
        mid = self.surface(c, V((0, 1, -0.16)))
        mid = mid + self.normal(mid) * 0.09
        line = left + [mid] + right
        self.strip('cord', line, [0.026] * len(line), 0.012, (0, 1, 0.2), LEATHER, 'Chest')
        self.ringlet(mid + V((0, 0.012, -0.012)), (1, 0, 0), 0.026, 0.008, 'Chest')
        top = mid + V((0, 0.018, -0.04))
        d = unit(V((0, 0.12, -1)))
        self.cuff((top, top + d * 0.1), 0.0, 0.62, (0.026, 0.044), METAL, 'Chest', rings=3, sides=7)
        self.shard(top + d * 0.05, d, 0.2, 0.038, sides=5, seed=77, soft=False)


class DuskWolf(Wolf):
    MANE = False
    CAPE = 0.0
    ID = 'pet_wolf_dusk'
    SKIP = (50, 52, 93, 101, 102, 113, 143, 147, 151, 152)
    BASE = '#524D66'
    SOCK = '#2F2A3E'
    BACK = '#413B54'
    RIDGE = '#2A2539'
    PALE = '#AFA9C8'
    DARK = '#1B1826'
    TIP = '#D6CFF2'
    LINE = '#100E18'
    INNER = '#8A6F80'
    SHADE = '#46426A'
    MASK = 0.9
    BIB = '#E2DCF6'
    TIP_K = 0.88
    IRIS = ('#FFD96A', '#F08A1E', '#3A1C08')
    SCLERA = '#100E18'
    LEATHER_COL = '#4E2F20'
    LEATHER_WEAR = '#9A6A44'
    THREAD = '#E0D0A8'
    CLOTH_COL = '#6E5AA8'

    def ear(self, F, s):
        super().ear(F, s)
        if s > 0:  # an old notch
            base, tip = self.ear_points(s)
            c = base + (tip - base) * 0.5 + V((0.05, 0, 0.0))
            F.cut(sdf.round_cone(c + V((0.01, -0.08, 0)), c + V((0.01, 0.08, 0)), 0.03, 0.03), k=0.004)

    def gear(self):
        full = list(np.linspace(-180, 180, 19))
        self.wrap('girth', lambda v, a: 0.0 + 0.075 * v, full, 0.88, 0.024, LEATHER)
        # the mantle: two overlapping plates over the withers and shoulders
        ang = list(np.linspace(-98, 98, 15))
        self.wrap('mantle_low', lambda v, a: -0.07 + 0.05 * abs(a) / 98 + (0.27 - 0.10 * (abs(a) / 98) ** 3) * v,
                  ang, 0.92, 0.045, LEATHER, bulge=0.014, thick=0.04)
        ang = list(np.linspace(-74, 74, 13))
        self.wrap('mantle_top', lambda v, a: 0.03 + 0.05 * abs(a) / 74 + (0.24 - 0.08 * (abs(a) / 74) ** 3) * v,
                  ang, 0.92, 0.075, LEATHER, bulge=0.014, thick=0.04)
        # the moon over the withers, horns up, leaning back to the camera; two small ones on the shoulders
        p = self.surface((0, 0.08, 0.95), (0, 0, 1)) + V((0, -0.02, 0.09))
        up = unit(V((0, 0.66, 0.75)))
        tilt = math.radians(24)
        rt = V((math.cos(tilt), 0, 0)) - up * math.sin(tilt)
        u2 = V((math.sin(tilt), 0, 0)) + up * math.cos(tilt)
        self.crescent(p + up * 0.265, rt, u2, 0.3, 0.105, width=0.88, segs=16, taper=0.6)
        self.stud(p + V((0, 0, 0.0)), up, 0.055, sides=8, flatness=0.8)
        self.shard(p + up * 0.25 - u2 * 0.1, u2, 0.17, 0.036, seed=5, soft=False, part=GEM)
        for s in (-1, 1):
            d = V((s, 0, 0.12))
            q = self.surface((0, 0.12, 0.92), d)
            n = self.normal(q)
            r = unit(np.cross(UP, n))
            self.crescent(q + n * 0.095, r, np.cross(n, r), 0.115, 0.035, segs=9, width=0.66)
            for y in (-0.01, 0.19):
                q = self.surface((0, y, 0.92), V((s * 0.95, 0, 0.5)))
                self.stud(q + self.normal(q) * 0.09, self.normal(q), 0.018)
        self.bracers()
        # a silver ring on the tail
        tl = self.tail()
        self.cuff((tl[1], tl[2]), 0.1, 0.42, (0.118, 0.13), METAL, 'Tail2', sides=10)


SPECS = [IceWolf(os.environ.get('WOLF_VARIANT')), DuskWolf(os.environ.get('WOLF_VARIANT'))]
SPEC = SPECS[0]
