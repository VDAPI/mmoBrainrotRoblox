"""The witch's cat (pet_cat; postac.pet_kot, 2026-12-26; the first cat was the bare tabby of 2026-12-11): a slim grey
tabby on the shared `quad` skeleton in its mistress's things: a dark patched hood with holes for the ears, a brass bell
on its drooping point, a pouch of herbs on the collar that ties it. A cat by its line: the back arched over the loins,
the shoulders low between the blades, a short neck in the cowl's three folds, a thick tail held as a question mark. The right ear was torn long
ago; the eyes are amber.

The hood is one closed mesh from the body's own distance field (grown by the cloth's thickness, a point added, the face
and the hem cut away), so it fits; the skull under it is dropped. Tufts, straps and fittings are spec_wolf's and
spec_pup's. Budget: 8000 triangles, atlas 1024.   python build.py cat --out DIR   (CAT_VARIANT = a | b, the first tries)"""

import math
import os

import bmesh
import bpy
import numpy as np

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import V, seg_dist, side
from spec_pup import LEAF, Pup, WolfPup
from spec_wolf import CLOTH, LEATHER, LOCK, METAL, Wolf, unit

WHISKER = cr.PART_EXTRA + 9
UP = V((0.0, 0.0, 1.0))


def spline(pts, n):
    """Catmull-Rom through `pts`: n points a span, (point, span + t)."""
    p = [V(q, dtype=np.float64) for q in pts]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n + (i == len(p) - 3)):
            t = k / n
            a, b, c, d = p[i - 1:i + 3]
            out.append((0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                               + (3 * b - a - 3 * c + d) * t ** 3), i - 1 + t))
    return out


def lean(x, y, z, a=math.radians(25)):
    return x * math.cos(a) - z * math.sin(a), y, 0.74 + z * math.cos(a) + x * math.sin(a)


class Cat(Pup):
    ID = 'pet_cat'
    VARIANT = 'a'
    BOX = ((-0.6, -0.95, -0.02), (0.42, 0.95, 1.6))
    VOXEL = 0.0075
    SCALE = 0.95
    TRIS = 4060
    HOOD_TRIS = 1500
    SMOOTH = 6
    DETAIL = {'Head': 1.7, 'Jaw': 1.7, 'EarL': 1.25, 'EarR': 1.25}
    FUR_ACROSS = (26.0, 74.0)
    FUR_ALONG = (4.0, 10.0)
    FUR_DEPTH = 0.006
    H = V((0.0, 0.582, 0.885))
    EYE_R = 0.039
    EYE_AT = (0.071, 0.122, 0.018)
    GAZE = (0.24, 1.0, 0.02)
    EYE_SINK = 0.02
    SOCKET = (0.044, 0.034, 0.026)
    SOCKET_TURN = (24, 13)
    NOSE = (0.0, 0.212, -0.04)
    NOSE_R = 0.02
    EAR_BASE = (0.108, -0.025, 0.09)
    EAR_TIP = (0.222, -0.05, 0.385)
    EAR_R = (0.095, 0.012)
    EAR_N = (0.4, 1.0, 0.1)
    EAR_FLAT = 0.36
    FLOP = None
    TORN = 1  # the side of the ear with the old tear
    SPINE = [(0, -0.3, 0.625), (0, -0.11, 0.665), (0, 0.09, 0.645), (0, 0.26, 0.6), (0, 0.375, 0.65), (0, 0.462, 0.738),
             (0, 0.525, 0.822)]
    # the question mark: up off the croup, out to the left, over and back to the right (seen from behind), the whole arc
    # leant 25 degrees to the left, so from the player's place it stands beside the mantle, not before it
    TAIL = [(0, -0.45, 0.665), (0.0, -0.585, 0.74)] + [
        lean(x, y, z) for x, y, z in ((0.02, -0.655, 0.26), (-0.18, -0.69, 0.46), (-0.125, -0.71, 0.675), (0.035, -0.695, 0.575))]
    TAIL_R = [0.054, 0.055, 0.057, 0.059, 0.058, 0.046]
    LEGS = {
        'scap': (0.1, 0.25, 0.71), 'shoulder': (0.125, 0.325, 0.475), 'elbow': (0.13, 0.235, 0.32),
        'wrist': (0.115, 0.28, 0.105), 'fball': (0.115, 0.315, 0.036), 'ftoe': (0.115, 0.4, 0.026),
        'hip': (0.115, -0.31, 0.575), 'knee': (0.14, -0.165, 0.37), 'hock': (0.128, -0.4, 0.185),
        'hball': (0.125, -0.355, 0.036), 'htoe': (0.125, -0.27, 0.026),
    }
    LEG_R = {'arm': (0.07, 0.053), 'fore': (0.049, 0.036), 'wrist': (0.036, 0.04), 'thigh': (0.092, 0.06),
             'shin': (0.05, 0.034), 'hock': (0.033, 0.037)}
    PAWS = (0.052, 0.066, 0.037)
    BODY = dict(head=1.0)
    IRIS = ('#F6B53A', '#B8651A', '#2A1406')
    IRIS_DEG = 76
    PUPIL = (0.13, 0.5)
    SCLERA = '#1B1418'
    SKIP = ()

    leaf = WolfPup.leaf

    def __init__(self, variant=None):
        self.VARIANT = variant or self.VARIANT

    # ------------------------------------------------------------------------------------------------ the body

    def torso(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        sp = [V(p) for p in self.SPINE]
        F.add(E((0, 0.225, 0.585), (0.135, 0.2, 0.17), sdf.euler(rx=-10), tag='Chest'), k=0.06)
        F.add(E((0, 0.345, 0.605), (0.112, 0.11, 0.15), sdf.euler(rx=-20), tag='Chest'), k=0.06)
        F.add(RC((0, 0.12, 0.61), (0, -0.08, 0.65), 0.14, 0.122, tag='Spine2'), k=0.08)
        F.add(RC((0, -0.02, 0.645), (0, -0.2, 0.655), 0.123, 0.128, tag='Spine1'), k=0.08)
        F.add(E((0, -0.3, 0.63), (0.132, 0.18, 0.152), sdf.euler(rx=10), tag='Hips'), k=0.07)
        # the blades standing over the low back between them
        side(lambda s: F.add(E((s * 0.066, 0.2, 0.725), (0.038, 0.09, 0.062), sdf.euler(rx=18), tag='Scap' + ('L' if s < 0 else 'R')), k=0.05))
        F.add(RC(sp[4] + V((0, -0.03, 0.0)), sp[5], 0.118, 0.1, tag='Neck1'), k=0.07)
        F.add(RC(sp[5], sp[6] + V((0, 0.02, 0.0)), 0.1, 0.1, tag='Neck2'), k=0.06)

    def head(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        H = self.H
        nose = H + self.v(self.NOSE)
        F.add(E(H, (0.152, 0.152, 0.13), tag='Head'), k=0.05)
        F.add(E(H + V((0, 0.05, 0.05)), (0.105, 0.1, 0.085), tag='Head'), k=0.05)
        side(lambda s: F.add(E(H + V((s * 0.095, 0.035, -0.045)), (0.07, 0.085, 0.066), sdf.euler(rz=s * 18), tag='Head'), k=0.045))
        # the straight bridge, whisker pads, a small chin
        F.add(RC(H + V((0, 0.1, 0.012)), nose + V((0, -0.022, 0.012)), 0.052, 0.026, tag='Head'), k=0.035)
        side(lambda s: F.add(E(H + V((s * 0.036, 0.168, -0.07)), (0.044, 0.043, 0.035), tag='Head'), k=0.026))
        F.add(E(nose, (0.023, 0.016, 0.0145), tag='Head'), k=0.012)
        F.add(RC(H + V((0, 0.05, -0.1)), H + V((0, 0.165, -0.107)), 0.046, 0.026, tag='Jaw'), k=0.028)
        # a level, watchful brow
        side(lambda s: F.add(E(self.eye_centre(s) + V((-s * 0.002, -0.006, 0.041)), (0.046, 0.034, 0.014),
                               sdf.euler(rx=-10) @ sdf.euler(ry=-s * 8) @ sdf.euler(rz=-s * 22), tag='Head'), k=0.024))
        for s in (-1, 1):
            F.cut(sdf.sphere(nose + V((s * 0.012, 0.016, -0.002)), 0.006), k=0.004)

    def mouth(self, s):
        return self.H + V((s * 0.05, 0.186, -0.094)), self.H + V((s * 0.002, 0.212, -0.088))

    def ear(self, F, s):
        super().ear(F, s)
        if s == self.TORN:  # an old tear out of the outer edge, healed to a ragged V
            base, tip = self.ear_points(s)
            u = unit(tip - base)
            n = self.ear_normal(s)
            o = unit(np.cross(u, n)) * s
            o = o if o[0] * s > 0 else -o
            q = base + (tip - base) * 0.62
            F.cut(sdf.flat(sdf.round_cone(q + o * 0.105 + u * 0.03, q - o * 0.012, 0.075, 0.008), q, u, 0.62), k=0.004)
            q = base + (tip - base) * 0.4
            F.cut(sdf.flat(sdf.round_cone(q + o * 0.11, q + o * 0.032, 0.03, 0.004), q, u, 0.7), k=0.004)

    def tail_shape(self, F):
        line = spline(self.TAIL, 5)
        for (a, s), (b, t) in zip(line, line[1:]):
            r = np.interp([s, t], range(6), self.TAIL_R)
            F.add(sdf.round_cone(a, b, r[0], r[1], tag=f'Tail{min(int((s + t) / 2) + 1, 5)}'), k=0.03)

    def tail_line(self):
        return [p for p, _ in spline(self.TAIL, 5)]

    # ------------------------------------------------------------------------------------------------ the hood

    CLOTH_OFF = 0.02
    AX = unit((0, 0.72, 0.69))  # along the neck: the hem is a level of it
    HEM_AT = V((0, 0.35, 0.66))

    def peak(self):
        H = self.H
        if self.VARIANT == 'a':  # a witch's point: up and back, its end bent over by the bell
            return [H + V(p) for p in ((0, -0.055, 0.085), (0, -0.135, 0.215), (0.0, -0.21, 0.33), (-0.03, -0.285, 0.405), (-0.105, -0.335, 0.37))], \
                [0.112, 0.08, 0.05, 0.03, 0.016]
        return [H + V(p) for p in ((0, -0.05, 0.08), (0, -0.16, 0.16), (0.01, -0.28, 0.16), (0.03, -0.38, 0.06), (0.05, -0.44, -0.08))], \
            [0.125, 0.095, 0.065, 0.045, 0.022]

    def hem(self, P):
        """How far over the hem's edge a point lies (its ragged points by the angle round the neck)."""
        q = P - self.HEM_AT
        ang = np.arctan2(P[..., 0], q @ unit(np.cross(self.AX, (1, 0, 0))) * -1)
        k = ang * 9 / (2 * np.pi)
        tri = np.abs((k + 0.25) % 1 - 0.5) * 2  # 0..1
        odd = 0.75 + 0.35 * np.sin(np.floor(k + 0.25) * 2.4 + 0.7)
        long_ = 0.112 if self.VARIANT == 'a' else 0.15
        return q @ self.AX + long_ + 0.05 * tri * odd - 0.02

    def face(self, P):
        """The face's opening: < 0 inside it."""
        r = V((0.29, 0.262, 0.205))
        q = (P - (self.H + V((0, 0.235, -0.028)))) / r
        k0 = np.linalg.norm(q, axis=-1)
        k1 = np.linalg.norm(q / r, axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)

    def shapes(self, F):
        super().shapes(F)
        G = sdf.Field(F.lo, F.hi, F.voxel)
        self.torso(G)
        self.head(G)
        side(lambda s: self.front_leg(G, s))
        G.d -= self.CLOTH_OFF
        pts, rad = self.peak()
        line = spline(pts, 3)
        for (a, s), (b, t) in zip(line, line[1:]):
            r = np.interp([s, t], range(5), rad)
            G.add(sdf.round_cone(a, b, *r), k=0.03)
        x, y, z = G._grid((0, 0, 0), G.shape)
        P = np.stack([x, y, z], axis=-1)
        # the cowl's loose folds round the neck and down the mantle
        q = P - self.HEM_AT
        ang = np.arctan2(P[..., 0], q @ unit(np.cross(self.AX, (1, 0, 0))) * -1)
        low = tx.smooth(0.3, 0.0, q @ self.AX)
        G.d -= (low * 0.007 * np.sin(ang * 9 + 2 * np.sin(ang * 2)) + 0.006 * low).astype(np.float32)
        # and its hem stands off the shoulders
        G.d -= (0.02 * tx.smooth(0.07, -0.1, q @ self.AX)).astype(np.float32)
        self.folds(G)
        rim = self.face(P)
        G.d = np.maximum(G.d - 0.012 * np.exp(-((rim - 0.016) / 0.014) ** 2), -rim)  # a rolled hem round the face
        G.d = np.maximum(G.d, -self.hem(P)).astype(np.float32)
        self.G = G
        self.hood_sample = tx.sdf_sampler(G)

    # the cowl's heavy folds over the collar: along the neck, thickness, how far it stands out, its sag in front
    FOLDS = ((0.028, 0.034, 0.026, -0.012), (0.086, 0.032, 0.024, 0.01), (0.138, 0.027, 0.012, 0.026))

    def folds(self, G):
        v = tx.sdf_sampler(G)
        self.fold_line = []
        ax = unit((0, 0.5, 0.86))
        top, rt = unit((0, -0.86, 0.5)), V((1.0, 0, 0))
        for i, (up, r, out, sag) in enumerate(self.FOLDS):
            c = V(self.SPINE[5]) + V((0, -0.012, -0.0)) + ax * up
            pts = []
            for k in range(24):
                a = 2 * math.pi * k / 24
                d = top * math.cos(a) + rt * math.sin(a)
                q = c - ax * (sag * (1 - math.cos(a)) / 2 + 0.009 * math.sin(2 * a + 1.7 * i) + 0.005 * math.sin(5 * a + i))
                ts = np.linspace(0, 0.3, 120)
                w = np.nonzero(v(q + ts[:, None] * d) < 0)[0]
                pts.append((q + d * (ts[w[-1]] - r * 0.45 + out), r * (0.9 + 0.16 * math.sin(3 * a + 2.1 * i))))
            self.fold_line.append(pts)
            for (p, r0), (q, r1) in zip(pts, pts[1:] + pts[:1]):
                G.add(sdf.round_cone(p, q, r0, r1), k=0.008)

    def hood(self):
        verts, faces, _ = self.G.mesh()
        o = pk.mesh_object('hood', verts, faces)
        pk.keep_largest(o)
        # the faces of the cuts lie inside the body: only what can be seen stays
        inside = self.sample(pk.coords(o)) < -0.012
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(inside)[0]], context='VERTS')
        bm.to_mesh(o.data)
        bm.free()
        pk.smooth_decimate(o, self.HOOD_TRIS, 1)
        n = len(o.data.vertices)
        for key, val in (('gid', -1.0), ('gv', 0.5), ('gu', 0.0), ('rnd', 5.0)):
            o.data.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', np.full(n, val, dtype=np.float32))
        self.parts.append((o, CLOTH, 'Head', {}))

    def drop_skull(self):
        """The skull deep under the hood goes: nothing uncovers it."""
        o = bpy.data.objects['pet']
        co = pk.coords(o)
        rel = co - self.H
        ears = np.min([np.min([seg_dist(co, *self.ear_points(s))[1]], axis=0) for s in (-1, 1)], axis=0)
        gone = (self.hood_sample(co) < -0.014) & (self.face(co) > 0.045) & (rel[:, 2] > -0.02) & (ears > self.EAR_R[0] * 1.02)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(gone)[0]], context='VERTS')
        bm.to_mesh(o.data)
        bm.free()
        print('skull dropped', int(gone.sum()), 'verts')

    def ear_hem(self, s):
        """The stitched rim of the hole the ear comes through."""
        base, tip = self.ear_points(s)
        u = unit(tip - base)
        n = self.ear_normal(s)
        n = unit(n - u * (n @ u))
        o = np.cross(u, n)
        path, ups = [], []
        for i in range(12):
            a = 2 * math.pi * i / 12
            d = n * math.sin(a) * 0.5 + o * math.cos(a)
            c = base + u * 0.03 + d * (self.EAR_R[0] * 1.02)
            t = np.linspace(-0.09, 0.12, 60)
            v = self.hood_sample(c + t[:, None] * u)
            i0 = np.nonzero(v < 0)[0]
            path.append(c + u * (t[i0[-1]] if len(i0) else 0.0))
            ups.append(unit(d))
        self.tube('earhem', path, [0.0155] * 12, CLOTH, sides=5, closed=True, ups=ups, flat_=0.8)
        k = len(self.parts[-1][0].data.vertices)
        self.parts[-1][0].data.attributes['rnd'].data.foreach_set('value', np.full(k, 6.0, dtype=np.float32))

    def strap(self):
        """The collar over the cowl: a loop round the neck, on whatever is outermost there."""
        body = self.sample
        both = lambda p: np.minimum(body(p), self.hood_sample(p))  # noqa: E731
        c = V(self.SPINE[5]) + V((0, -0.012, -0.045))
        ax = unit((0, 0.42, 0.9))
        top, rt = unit((0, -0.9, 0.42)), V((1.0, 0, 0))
        path, nrm = [], []
        self.sample = both
        for i in range(19):
            a = 2 * math.pi * i / 18
            d = top * math.cos(a) + rt * math.sin(a)
            p = self.surface(c, d, 0.3)
            path.append(p + d * 0.001)
            nrm.append(d)
        self.sample = body
        m = V(path[:-1])
        for _ in range(2):  # drawn tight: no dent of the folds shows in it
            m = (np.roll(m, 1, 0) + 2 * m + np.roll(m, -1, 0)) / 4
        e = np.eye(3) * 0.012
        for i in range(len(m)):  # and lies on the cloth all the way round
            for _ in range(5):
                g = unit([both((m[i] + e[q])[None])[0] - both((m[i] - e[q])[None])[0] for q in range(3)])
                m[i] = m[i] - g * (both(m[i][None])[0] - 0.003) * 0.8
        path = list(m) + [m[0]]
        nrm, across = [], []
        for i in range(18):  # flat on the cloth, not straight up off the neck
            g = unit([both((m[i] + e[q])[None])[0] - both((m[i] - e[q])[None])[0] for q in range(3)])
            t = unit(m[(i + 1) % 18] - m[i - 1])
            across.append(unit(np.cross(g, t)))
        across = [a * (1 if a @ ax > 0 else -1) for a in across]
        across = [unit(across[i - 1] + 2 * across[i] + across[(i + 1) % 18]) for i in range(18)]
        for i in range(18):
            t = unit(m[(i + 1) % 18] - m[i - 1])
            n = unit(np.cross(across[i], t))
            nrm.append(n * (1 if n @ (m[i] - c) > 0 else -1))
        self.band('collar', path, nrm + nrm[:1], [0.042] * 19, 0.012, LEATHER, across=across + across[:1])
        self.collar = path, nrm
        return path, nrm

    def pouch(self, p, n, gid):
        """A little herb bag on the collar: gathered neck, a cord, sprigs sticking out."""
        n = unit(n * V((1, 1, 0)))
        sd = np.cross(UP, n)
        c = p + n * 0.034 - UP * 0.075
        self.tube('bag', [c + UP * z for z in (-0.062, -0.052, -0.02, 0.016, 0.034, 0.05)],
                  [0.02, 0.043, 0.053, 0.037, 0.019, 0.03], LEATHER, sides=9, ups=[n] * 6, flat_=0.78, gid=gid, caps=True, lump=0.05, seed=5)
        self.tube('cord', [c + UP * 0.034 + (n * math.cos(a) * 0.8 + sd * math.sin(a)) * 0.023 for a in np.linspace(0, 2 * math.pi, 9)[:-1]],
                  [0.007] * 8, CLOTH, sides=4, closed=True, ups=[UP] * 8, gid=gid)
        k = len(self.parts[-1][0].data.vertices)
        self.parts[-1][0].data.attributes['rnd'].data.foreach_set('value', np.full(k, 6.0, dtype=np.float32))
        top = c + UP * 0.045
        for dx, dn, l in ((-0.5, 0.35, 0.085), (0.1, 0.55, 0.1), (0.6, 0.3, 0.08), (-0.1, 0.1, 0.075)):
            self.leaf(top, unit(UP + sd * dx + n * dn), n + sd * 0.4 * dx, l, gid)

    def small_bell(self, tip, gid):
        r = 0.05
        self.bell(tip - V((0, 0, 0.026)), r, gid)
        for o, part, bone, _ in self.parts[-2:]:
            pass
        self.parts[-2:] = [(o, part, 'Head', x) for o, part, _, x in self.parts[-2:]]

    def gear(self):
        self.hood()
        self.drop_skull()
        for s in (-1, 1):
            self.ear_hem(s)
        path, nrm = self.strap()
        i = 5  # the right side, a little behind: seen from the player's place too
        self.pouch(path[i], nrm[i], self.rigid())
        pts, _ = self.peak()
        g = self.rigid()
        self.small_bell(pts[-1], g)
        # a brass buckle at the throat
        self.buckle(path[9], nrm[9], path[10] - path[8])

    def buckle(self, p, n, along):
        n = unit(n)
        u = unit(V(along) - n * (V(along) @ n))
        v = np.cross(n, u)
        c = [p + n * 0.014 + u * x * 0.028 + v * y * 0.032 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.tube('buckle', c, [0.0075] * 4, METAL, sides=4, closed=True, ups=[n] * 4, gid=self.rigid())

    # -------------------------------------------------------------------------------------------------- fur

    def covered(self, p):
        return self.hood_sample(V(p)[None])[0] < 0.012

    def tuft(self, c, d, flow, ln, w, lift=0.3, seed=0, wisps=0.35, thick=0.42):
        p = self.surface(c, d)
        if not self.covered(p):
            self.fluff(c, d, flow, ln, w, lift, seed, wisps, thick)

    def coat(self):
        """A short coat: fur stands off only where a cat has it (cheeks, breast, elbows, breeches, belly, tail)."""
        H = self.H
        rng = np.random.default_rng(8)
        for s in (-1, 1):
            for i, (dz, ln) in enumerate(((-0.045, 0.07), (-0.08, 0.07))):
                self.fluff(H + V((0, 0.085 - 0.004 * i, dz)), V((s, 0.1, -0.1 * i)), V((s * 0.75, -0.55, -0.55 - 0.3 * i)), ln, 0.05, 0.12, seed=40 + i, wisps=0.4, thick=0.3)
            j = self.leg(s)
            self.fluff(j['elbow'] + V((0, 0, 0.05)), (s * 0.35, -1, 0), (s * 0.1, -0.5, -1), 0.09, 0.06, 0.16, seed=50, wisps=0.2, thick=0.3)
            for i, (dz, ln) in enumerate(((0.03, 0.12), (-0.04, 0.125), (-0.11, 0.1))):  # breeches
                self.fluff(j['hip'] + V((s * 0.015, -0.03, dz)), (s * 0.35, -1, 0), (s * 0.1, -0.6, -1), ln, 0.085, 0.16, seed=90 + i, wisps=0.35, thick=0.3)
            for i, (y, a, ln) in enumerate(((-0.1, 84, 0.15), (-0.2, 62, 0.16), (-0.31, 80, 0.15))):  # sleek sides
                r = math.radians(s * (a + rng.uniform(-8, 8)))
                z = np.interp(y, [p[1] for p in self.SPINE], [p[2] for p in self.SPINE])
                self.tuft((0, y, z), (math.sin(r), 0, math.cos(r)), (0.05 * s, -1, -0.35), ln * rng.uniform(0.9, 1.1), 0.085, 0.0,
                          seed=200 + i, thick=0.12, wisps=0)
        for i, (x, z, ln) in enumerate(((-0.05, 0.6, 0.12), (0.05, 0.6, 0.12), (0.0, 0.565, 0.14), (-0.045, 0.52, 0.11), (0.045, 0.52, 0.11))):
            self.tuft((x, 0.3, z), (x, 1, -0.1), (x * 2, -0.2, -1), ln, 0.062, 0.32, seed=70 + i, wisps=0.6)
        for i, y in enumerate((0.1, 0.02, -0.07, -0.14)):  # the belly's loose fringe
            s = 1 if i % 2 else -1
            self.fluff((s * 0.03, y, 0.6), (s * 0.25, 0, -1), (s * 0.1, -1, -0.45), 0.085, 0.07, 0.16, seed=80 + i, wisps=0.2, thick=0.3)
        # the thick tail: fur laid along the curl, wider toward its end
        line = self.tail_line()
        for i in range(4, len(line) - 1, 2):
            d = unit(line[min(i + 1, len(line) - 1)] - line[i - 1])
            k = i / len(line)
            self.ring(line[i], d, 4 if i % 4 else 5, 0.1, 0.078, lambda a, r, d=d: d, 0.1, 100 + i, jitter=0.35)
        d = unit(line[-1] - line[-3])
        self.ring(line[-1] - d * 0.03, d, 5, 0.1, 0.07, lambda a, r, d=d: d - 0.35 * r, 0.0, 131, jitter=0.2)

    def extras(self):
        out = super().extras()
        H = self.H
        for s in (-1, 1):
            for dz, drop in ((0.01, 0.012), (-0.004, -0.022), (-0.018, -0.055)):
                base = H + V((s * 0.052, 0.18, -0.066 + dz))
                out.append((pk.tube('whisker', [base, base + V((s * 0.085, 0.0, -0.002 + drop * 0.3)), base + V((s * 0.175, -0.04, drop - 0.02))],
                                    [0.0045, 0.0032, 0.0], sides=3), WHISKER, 'Head', {}))
        for o, part, _, _ in out[-6:]:
            o.data.attributes.new('gid', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(o.data.vertices), -2, dtype=np.float32))
        return out

    # -------------------------------------------------------------------------------------- weights, shading

    def skin(self, pet, bone, part, w):
        """As the pup's; what the hood is made of never follows an ear, and its point stays the head's."""
        names = [b.name for b in self.skeleton()]
        ears = [names.index('EarL'), names.index('EarR')]
        self.ear_w = w[:, ears].sum(axis=1)
        out = super().skin(pet, bone, part, w)
        head = names.index('Head')
        gear = np.isin(part, (CLOTH, LEATHER, METAL, LEAF))
        out[gear, head] += out[gear][:, ears].sum(axis=1)
        for e in ears:
            out[gear, e] = 0
        for a, b in (('Jaw', head), ('LidL', head), ('LidR', head)):
            i = names.index(a)
            out[gear, b] += out[gear, i]
            out[gear, i] = 0
        return out

    def sink_under(self, me, co, part):
        before = co.copy()
        super().sink_under(me, co, part)
        k = np.clip(self.ear_w * 3, 0, 1)[:, None]  # not the ears where they pass the cloth
        co[:] = co * (1 - k) + before * k
        me.vertices.foreach_set('co', co.astype(np.float32).ravel())
        me.update()

    def metal_rough(self, ctx):
        out = super().metal_rough(ctx)
        out[ctx.part == CLOTH, 1:] = (0.92, 0)
        out[ctx.part == LEATHER, 1:] = (0.7, 0)
        return out

    # patches: centre from H or the body, towards, size, turn, colour
    PATCHES = (
        ((0.075, -0.13, 0.9), (0.75, -0.5, 0.45), (0.062, 0.05), 14, '#5F6B3C'),
        ((-0.05, 0.205, 0.74), (-0.3, -0.45, 0.9), (0.07, 0.056), -22, '#7A4A34'),
        ((-0.11, 0.43, 0.955), (-0.9, -0.3, 0.3), (0.05, 0.06), 18, '#A88A54'),
        ((0.1, 0.3, 0.7), (0.8, -0.1, 0.55), (0.05, 0.046), 30, '#8A7A4C'),
        ((0.03, 0.4, 1.12), (0.2, -0.75, 0.5), (0.05, 0.062), -10, '#3E6A70'),
        ((-0.11, 0.42, 0.62), (-0.7, 0.6, 0.1), (0.05, 0.05), 8, '#5F6B3C'),
    )

    def patches(self, P):
        """Per patch (inside 0..1, the seam's stitch 0..1, colour); laid from its place on the cloth."""
        if not hasattr(self, '_pl'):
            self._pl = []
            for i, (c, d, sz, turn, colour) in enumerate(self.PATCHES):
                c, d = V(c), unit(d)
                if i == 0:
                    c = self.H + V((0.08, -0.1, 0.06))
                ts = np.linspace(-0.12, 0.3, 200)
                v = self.hood_sample(c + ts[:, None] * d)
                k = np.nonzero(v < 0)[0]
                c = c + d * (ts[k[-1]] if len(k) else 0)
                e = np.eye(3) * 0.012
                n = unit([self.hood_sample((c + e[q])[None])[0] - self.hood_sample((c - e[q])[None])[0] for q in range(3)])
                u = unit(np.cross(n, (0.1, 0.3, 1.0)))
                w = np.cross(n, u)
                a = math.radians(turn)
                self._pl.append((c, n, u * math.cos(a) + w * math.sin(a), w * math.cos(a) - u * math.sin(a), sz, colour))
        out = []
        for i, (c, n, u, w, sz, colour) in enumerate(self._pl):
            q = P - c
            near = (np.linalg.norm(q, axis=1) < 0.13) * (q @ n > -0.07)
            wob = 0.05 * np.sin(q @ u * 60 + i) + 0.05 * np.sin(q @ w * 70 + 2 * i)
            a, b = q @ u / sz[0], q @ w / sz[1]
            e = np.maximum(np.abs(a), np.abs(b)) + wob
            along = np.where(np.abs(a) > np.abs(b), q @ w, q @ u)
            out.append((e + (1 - near) * 9, along, colour))
        return out

    def cloth_height(self, P):
        """The cloth's relief (studs): creases, the weave, patches standing up with their puckered seams."""
        h = 0.0035 * tx.fbm(P * V((1, 1, 0.55)), 13.0, 3, seed=3)
        h = h + 0.0012 * tx.vnoise(P * 150)
        for e, along, _ in self.patches(P):
            h = h + 0.0035 * tx.smooth(1.03, 0.93, e) - 0.002 * tx.smooth(0.13, 0.0, np.abs(e - 1.03))
            h = h + 0.003 * tx.smooth(0.16, 0.08, np.abs(e - 0.97)) * (np.sin(along * 210) > 0.1)
        return h

    def fur(self, ctx):
        n = super().fur(ctx)
        m = (ctx.part == CLOTH) & (ctx.f['rnd'] > 4.5) & (ctx.f['rnd'] < 5.5)
        c, _ = tx.tangent_normals(self.cloth_height, ctx.P, ctx.N, ctx.T, ctx.B, 0.0025, 1.0)
        n[m] = c[m]
        return n

    # --------------------------------------------------------------------------------------------------- paint

    COATS = {'a': dict(BASE='#96959C', BACK='#5F5E68', STRIPE='#2B2A31', PALE='#EDE8DE', TIP='#C9C6CC'),
             'b': dict(BASE='#5B5550', BACK='#403B3A', STRIPE='#191618', PALE='#C9BDA8', TIP='#8E857C')}
    LINE = '#17131A'
    INNER = '#B98C88'
    SHADE = '#5A5874'
    HOOD = ('#66568A', '#30274A', '#9685B4', '#E6DDEA')  # cloth, its depth, worn, thread

    def paint(self, ctx):
        P, N, H, h = ctx.P, ctx.N, self.H, tx.hexc
        c_ = self.COATS[self.VARIANT]
        n0 = tx.fbm(P, 3.2, 2, seed=11)
        n1 = tx.fbm(P, 5.0, 3)
        n2 = tx.fbm(P, 17.0, 2, seed=5)
        hm = self.head_mask(ctx)
        cl = self.clump * (1 - 0.6 * hm)
        locks = ctx.part == LOCK
        furry = locks | (ctx.part == cr.PART_BODY)
        fuzz = 0.022 * cl + 0.014 * n2
        y = P[:, 1]
        sp = V(self.SPINE)
        rise = P[:, 2] - np.interp(y, sp[:, 1], sp[:, 2])
        tail = ctx.group('Tail')
        limb = ctx.w('ForeL', 'ForeR', 'WristL', 'WristR', 'PawL', 'PawR', 'ShinL', 'ShinR', 'HockL', 'HockR', 'FootL', 'FootR')
        trunk = np.clip(1 - hm - tail - limb - ctx.w('EarL', 'EarR'), 0, 1)
        col = np.tile(h(c_['BASE']), (ctx.n, 1))
        col = tx.mix(col, h(c_['BACK']), np.clip(tx.smooth(0.0, 0.11, rise + fuzz) * trunk + tail * 0.05, 0, 1) * 0.9)
        # the stripes: no two alike: they lean, fork, break off
        st = np.zeros(ctx.n)
        lean = y * 30 + 2.6 * n0 + 1.2 * n2 - rise * 7 + np.abs(P[:, 0]) * 5
        cut = 0.34 + 0.5 * tx.fbm(P, 6.0, 2, seed=31)
        st = np.maximum(st, tx.smooth(cut, cut + 0.28, np.sin(lean) + 0.35 * np.sin(lean * 0.47 + 1.3)) * tx.smooth(-0.13, -0.04, rise + 0.05 * n0) * trunk)
        st = np.maximum(st, tx.smooth(0.045, 0.018, np.abs(P[:, 0]) + 0.02 * n1) * tx.smooth(0.05, 0.11, rise) * trunk * 0.9)
        for i, nm in enumerate(('ArmL', 'ArmR', 'ForeL', 'ForeR', 'ThighL', 'ThighR', 'ShinL', 'ShinR')):
            t, _ = ctx.along(nm)
            a = 0.5 + 0.35 * np.sin(i * 2.1)
            st = np.maximum(st, tx.smooth(a, a + 0.3, np.sin(t * (9.5 + 1.5 * (i % 3)) + 1.8 * n0 + 1.1 * n2 + i)) * ctx.w(nm) * tx.smooth(1.0, 0.7, t if 'Fore' in nm else t * 0) * 0.9)
        ts, _ = ctx.polyline(self.tail_line())
        ringy = np.sin(ts * 30 + 1.4 * np.sin(ts * 9) + 1.1 * n2)
        a = 0.05 + 0.3 * np.sin(ts * 13)
        st = np.maximum(st, tx.smooth(a, a + 0.3, ringy) * tail)
        st = np.maximum(st, tx.smooth(0.74, 0.78, ts + 0.02 * cl) * tail) * (1 - tail * tx.smooth(0.85, 0.9, ts + 0.02 * cl))
        tipw = tail * tx.smooth(0.85, 0.9, ts + 0.02 * cl)  # and ends white: the hook shows on the dark hood
        # the face: the M over the brows, lines back from the eyes, pale spectacles, muzzle and chin
        rel = P - H
        hd = hm * (~locks)
        ax = np.abs(rel[:, 0])
        m_ = np.sin(rel[:, 0] * 74 + 1.57 + 0.8 * n2) * tx.smooth(0.045, 0.065, rel[:, 2] - 0.15 * ax) * tx.smooth(0.0, 0.05, rel[:, 1])
        st = np.maximum(st, tx.smooth(0.1, 0.5, m_) * hd)
        for s in (-1, 1):
            e = self.eye_centre(s)
            for a, b, r in (((s * 0.038, -0.01, 0.004), (s * 0.11, -0.12, -0.012), 0.013), ((s * 0.03, 0.0, -0.034), (s * 0.095, -0.1, -0.06), 0.01)):
                _, d = seg_dist(P, e + V(a), e + V(b))
                st = np.maximum(st, tx.smooth(r, r * 0.4, d + 0.004 * n2) * hm)
        col = tx.mix(col, h(c_['PALE']), tail * 0.28)  # the tail stands off the darker back
        col = tx.mix(col, h(c_['STRIPE']), np.clip(st, 0, 1) * 0.9)
        pale = tx.smooth(-0.105, -0.15, rise + fuzz) * trunk * tx.smooth(0.3, -0.2, N[:, 2])
        pale = np.maximum(pale, tx.smooth(0.28, 0.36, y + fuzz) * tx.smooth(0.07, 0.0, rise + fuzz) * trunk)
        pads = sum(tx.smooth(0.058, 0.042, np.linalg.norm(P - (H + V((s * 0.036, 0.168, -0.07))), axis=1) + 0.3 * fuzz) for s in (-1, 1)) * hd
        chin = tx.smooth(-0.075, -0.1, rel[:, 2] + 0.4 * fuzz) * tx.smooth(-0.02, 0.05, rel[:, 1]) * hm
        spect = sum(tx.smooth(0.066, 0.046, np.linalg.norm((P - self.eye_centre(s)) * V((1, 0.8, 1.15)), axis=1) + 0.3 * fuzz) for s in (-1, 1)) * hd * 0.55
        # socks of four lengths: the left fore a paw, the right fore to the wrist...
        socks = np.zeros(ctx.n)
        for nm, top in (('ForeL', 0.085), ('ForeR', 0.15), ('ShinL', 0.12), ('ShinR', 0.07)):
            t = nm[-1]
            mine = ctx.w(*((nm, 'Wrist' + t, 'Paw' + t) if nm[0] == 'F' else (nm, 'Hock' + t, 'Foot' + t)))
            socks += mine * tx.smooth(top + 0.018, top - 0.012, P[:, 2] + 0.7 * fuzz)
        col = tx.mix(col, h(c_['PALE']), np.clip(np.maximum.reduce([pale, pads, chin, spect, socks, tipw]), 0, 1) * 0.95)
        for s in (-1, 1):
            for at, k in ((self.leg(s)['fball'], 1.0), (self.leg(s)['hball'], 0.94)):
                w, l, _ = (x * k for x in self.PAWS)
                r = P - at
                for dx in (-0.35, 0.0, 0.35):
                    ln = tx.smooth(0.006, 0.0015, np.abs(r[:, 0] - dx * w)) * tx.smooth(l * 0.5, l * 0.8, r[:, 1]) * (np.abs(r[:, 1]) < 0.2) * (np.abs(r[:, 0]) < w)
                    col = tx.mix(col, h('#4A4450'), ln * limb * 0.65)
        # ears: dark rims, pink-brown inside with pale tufts; the tear's healed edge bare and pale
        for s in (-1, 1):
            we, te, front, core = self.ear_regions(ctx, s, n2)
            we = we * (~locks)
            col = tx.mix(col, h(c_['BASE']) * 1.08, we * tx.smooth(0.2, -0.2, front) * 0.85)  # pale backs: two ears against the dark hood
            col = tx.mix(col, h(c_['STRIPE']), we * tx.smooth(0.8, 0.97, te + 0.05 * cl) * 0.9)
            inn = tx.smooth(0.2, 0.55, front) * core * we
            col = tx.mix(col, h(self.INNER), inn * tx.smooth(0.92, 0.7, te) * 0.95)
            col = tx.mix(col, h(self.INNER) * 0.55, inn * tx.smooth(0.45, 0.1, te) * 0.7)
            wisp = tx.vnoise(np.stack([rel[:, 0] * 90, rel[:, 2] * 12, np.full(ctx.n, 3.0)], axis=1))
            col = tx.mix(col, h(c_['PALE']), inn * tx.smooth(0.62, 0.2, te) * tx.smooth(0.2, 0.5, wisp) * 0.85)
            if s == self.TORN:
                base, tip = self.ear_points(s)
                for at, r in ((0.62, 0.045), (0.4, 0.028)):
                    q = base + (tip - base) * at + V((s * 0.028, 0, 0))
                    col = tx.mix(col, h('#C4A7A0'), tx.smooth(r, r * 0.6, np.linalg.norm(P - q, axis=1)) * we * tx.smooth(0.3, 0.7, np.abs(N @ unit(np.cross(tip - base, self.ear_normal(s))))) * 0.8)
        col = self.face_lines(ctx, col, hd, line=self.LINE, nose='#8E5A58', rims=0.95, mouth_w=0.007)
        _, d = seg_dist(P, H + V((0, 0.215, -0.05)), H + V((0, 0.212, -0.088)))
        col = tx.mix(col, h(self.LINE), tx.smooth(0.006, 0.002, d) * hd * 0.9)
        # whisker spots, short strokes on the face
        for s in (-1, 1):
            for a, b in ((0.0, 0.0), (0.012, -0.014), (-0.008, -0.022), (0.022, 0.002)):
                q = H + V((s * (0.046 + a), 0.205 - a, -0.062 + b))
                col = tx.mix(col, h('#5B5058'), tx.smooth(0.0065, 0.003, np.linalg.norm(P - q, axis=1)) * hd * 0.8)
        fr = tx.bone_frames(ctx.bones)[ctx.names.index('Head')]
        hs = tx.strands(P, fr, 50.0, 14.0) + 0.5 * tx.strands(P, fr, 100.0, 22.0, seed=4)
        col = col * (1 + 0.13 * np.clip(hs * 1.6, -1, 0.7) * hd * tx.smooth(0.2, 0.15, rel[:, 1]))[:, None]
        col[furry] = (col * (1 + 0.14 * np.clip(cl * 1.9, -1, 0.7) + 0.06 * n1 + 0.13 * ctx.furh)[:, None])[furry]
        # the tufts wear the coat they grow from (the stripes run on over them), their ends silvered
        lk, rnd = ctx.f['lk'], ctx.f['rnd']
        own = np.modf(rnd * 7.31)[0]
        tipk = tx.smooth(0.45 + 0.3 * own, 1.05, lk + 0.22 * self.strand) * (0.15 + 0.3 * rnd)
        lockc = tx.mix(col * (0.92 + 0.1 * tx.smooth(0, 0.5, lk))[:, None], h(c_['TIP']), tipk * (1 - 0.55 * st))
        lockc = lockc * (1 + tx.smooth(0.1, 0.6, lk) * (0.12 * (rnd - 0.5) + 0.2 * np.clip(self.strand * 1.5, -1, 0.6)))[:, None]
        col = np.where(locks[:, None], lockc, col)
        shade = h(self.SHADE)
        ao = np.where(ctx.part == cr.PART_BODY, 0.55 + 0.45 * ctx.ao, 1.0) * (0.45 + 0.55 * tx.smooth(0.0, 0.8, ctx.f['vao']))
        ao = np.where((ctx.part == cr.PART_EYE) | (ctx.part == cr.PART_LID) | (ctx.part == WHISKER), 1.0, ao)
        ao = np.where(locks, ao + (1 - ao) * 0.35, ao)
        cav = np.where(ctx.part == cr.PART_BODY, 0.82 + 0.18 * ctx.cav, 1.0)
        col = col * (shade + (1 - shade) * ao[:, None]) * cav[:, None] * (0.94 + 0.1 * np.clip(N[:, 2], -0.4, 1))[:, None]
        self.lids(ctx, col, c_)
        self.paint_gear(ctx, col, ao)
        col[ctx.part == WHISKER] = h('#F4F1EA')
        return np.clip(self.eyes(ctx, col), 0, 1)

    def lids(self, ctx, col, c_):
        """The lids painted as they lie shut: the face's fur and stripes run on over them, a shadow in the crease over the
        ball, a dark lash line sagging along the lower edge of the eye."""
        h = tx.hexc
        for s in (-1, 1):
            m = (ctx.part == cr.PART_LID) & (np.sign(ctx.P[:, 0]) == s)
            g = self.gaze(s)
            sd = unit(np.cross(g, UP))
            up = np.cross(sd, g)
            v = (ctx.P[m] - self.eyeball(s)) @ (np.stack([sd, g, up], axis=1) @ sdf.euler(rx=125.0)) / (self.EYE_R * 1.1)
            x, z = v[:, 0] * s, v[:, 2]  # x: + toward the ear; z: up the shut lid
            n = tx.fbm(v * V((3.0, 1, 1)) + 7 * s, 2.2, 2, seed=9)
            c = np.tile(h(c_['BASE']) * 0.95, (len(v), 1)) * (1 + 0.14 * n)[:, None]
            for at, lean_, w in ((-0.3, -0.3, 0.1), (0.24, 0.35, 0.12)):  # the brow's stripes run down over them
                d = np.abs(x - at - lean_ * (z + 0.1) - 0.06 * n) - w * tx.smooth(-0.12, 0.4, z) + 0.05 * tx.smooth(0.05, -0.05, z)
                c = tx.mix(c, h(c_['STRIPE']), tx.smooth(0.05, -0.03, d) * 0.85)
            c = tx.mix(c, h(self.LINE), tx.smooth(0.2, 0.55, z + 0.12 * x * x) * 0.85)
            low = z - (self.LASH + 0.3 * x * x)
            c = tx.mix(c, h(self.LINE), tx.smooth(0.34, 0.1, low) * 0.35)
            c = tx.mix(c, h(self.LINE), tx.smooth(0.16, 0.1, np.abs(low)))
            c = tx.mix(c, h(self.LINE), tx.smooth(0.0, -0.1, low) * 0.6)
            c = tx.mix(c, h(self.LINE), tx.smooth(-0.72, -0.8, z))  # its edge, seen while it falls
            col[m] = c

    LASH = -0.41  # the lash line's lowest point down the shut lid (parts of the ball)

    def own_gear(self, ctx, col, shade, n3, n4):
        h = tx.hexc
        P, N, gu, gv, rnd = ctx.P, ctx.N, ctx.f['gu'], ctx.f['gv'], ctx.f['rnd']
        base, deep, worn, thread = (h(x) for x in self.HOOD)
        m = ctx.part == CLOTH
        rel = self.cloth_height(P)
        big = tx.fbm(P * V((1, 1, 0.55)), 13.0, 3, seed=3)
        c = np.tile(base, (ctx.n, 1)) * (1 + 0.12 * n4)[:, None]
        c = tx.mix(c, deep, tx.smooth(0.0, -0.45, big) * 0.75)
        c = tx.mix(c, worn, tx.smooth(0.1, 0.55, big) * 0.5)
        ds = np.sort([np.min([seg_dist(P, a[0], b[0])[1] - a[1] for a, b in zip(l, l[1:] + l[:1])], axis=0) for l in self.fold_line], axis=0)
        near = tx.smooth(0.03, 0.01, ds[0])
        c = tx.mix(c, worn, near * tx.smooth(0.012, 0.03, ds[1] - ds[0]) * tx.smooth(-0.1, 0.6, N[:, 2]) * 0.4)
        c = tx.mix(c, deep, np.clip(tx.smooth(0.016, 0.0, ds[1] - ds[0]) * near + tx.smooth(0.0, 0.012, ds[0]) * tx.smooth(0.035, 0.014, ds[0]) * 0.7
                                    + near * tx.smooth(-0.15, -0.8, N[:, 2]) * 0.5, 0, 1) * 0.85)
        weave = np.sin(P[:, 0] * 330 + P[:, 1] * 90) * np.sin(P[:, 2] * 330 - P[:, 1] * 90)
        c = c * (1 + 0.07 * weave)[:, None]
        # the hems: a worn edge, a line of big stitches along the face and the mantle
        for d, w in ((self.face(P), 0.03), (self.hem(P), 0.024)):
            c = tx.mix(c, worn, tx.smooth(w * 0.55, w * 0.2, d + 0.006 * n3) * 0.85)
            ang = np.arctan2(P[:, 0], (P - self.H)[:, 2] + (P - self.H)[:, 1] * 0.5) if w > 0.025 else np.arctan2(P[:, 0], -(P - self.HEM_AT) @ unit(np.cross(self.AX, (1, 0, 0))))
            c = tx.mix(c, thread, tx.smooth(0.0065, 0.003, np.abs(d - w * 1.25)) * (np.sin(ang * (62 if w > 0.025 else 88)) > -0.1) * 0.9)
        for e, along, colour in self.patches(P):
            p = np.tile(h(colour), (ctx.n, 1)) * (1 + 0.14 * n3 + 0.16 * n4 + 0.1 * weave)[:, None]
            p = tx.mix(p, p * 0.6, tx.smooth(0.75, 1.0, e) * 0.6)
            c = tx.mix(c, deep * 0.8, tx.smooth(1.22, 1.03, e) * 0.75)
            c = tx.mix(c, p, tx.smooth(1.03, 0.98, e))
            c = tx.mix(c, h('#E3D6B8'), tx.smooth(0.17, 0.11, np.abs(e - 0.99)) * (np.sin(along * 210) > 0.1) * 0.95)
        hemc = tx.mix(np.tile(worn, (ctx.n, 1)), thread, (np.sin(gu * 230) > 0.2) * tx.smooth(0.35, 0.2, np.abs(gv - 0.5)) * 0.9)
        c = np.where((rnd > 5.5)[:, None], hemc * (1 + 0.1 * n3)[:, None], c)
        col[m] = (c * shade)[m]
        m = ctx.part == LEATHER
        edge = np.minimum(gv, 1 - gv) * 2
        c = np.tile(h('#6B4128'), (ctx.n, 1)) * (1 + 0.2 * n3 + 0.2 * n4)[:, None]
        bag = ctx.f['gid'] > 0
        c = tx.mix(c, np.tile(h('#A0764A'), (ctx.n, 1)) * (1 + 0.16 * n3 + 0.18 * n4)[:, None], bag * 1.0)
        c = tx.mix(c, h('#B98A58'), tx.smooth(0.3, 0.08, edge + 0.1 * n3) * (~bag) * 0.8)
        c = tx.mix(c, h('#E6D3A4'), tx.smooth(0.12, 0.05, np.abs(edge - 0.45)) * (np.sin(gu * 260) > -0.1) * (~bag) * 0.85)
        col[m] = (c * shade)[m]
        m = ctx.part == LEAF
        c = tx.mix(np.tile(h('#5E7B3E'), (ctx.n, 1)), h('#B7C67E'), tx.smooth(0.2, 0.0, np.abs(gv - 0.5)) * 0.7 + 0.2 * n4)
        c = tx.mix(c, h('#9B7FC0'), tx.smooth(0.7, 0.95, gu) * 0.9)
        col[m] = (c * shade)[m]
        c0, r = self.bell_at
        q = P - c0
        slot = (tx.smooth(0.16, 0.08, np.abs(q[:, 0]) / r) * tx.smooth(-0.1, -0.2, q[:, 2] / r))
        b = (ctx.part == METAL) & (np.linalg.norm(q, axis=1) < r * 1.25)
        col[b] = tx.mix(col, h('#1E130A'), slot * 0.95)[b]


SPEC = Cat(os.environ.get('CAT_VARIANT'))
