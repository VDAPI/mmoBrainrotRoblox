"""The swamp stone (pet_frog; postac.pet_zabka, 2026-12-26; owner 2026-12-11: no crown): a broad, heavy old frog that has
sat so long that he turned to stone and the bog grew on him. The player sees his back: three angular slabs of grey rock
like a broken shell, moss only in the cracks and round their edges, two turquoise mushrooms low on the left, a small fern
and an open water lily on its round leaf over the right shoulder; golden eyes stand out on their turrets, also from
behind. Warty wet skin in three dull greens, darker on the back, a cream belly, long toes with pads. Nothing on the head:
neither a crown nor anything that reads as one.

The skeleton is the first frog's (bone names, the lids' axes, the shape of the legs), only the legs stand further apart
for the wider body, so the hop of Logic/PetMotion stays as it was. The warts are solid; the moss is a closed mesh from
the body's own distance field, thinning out to nothing at its border; the slabs are bevelled hulls; what grows on it rides on the skin under it. Laid pieces are
spec_wolf's and spec_pup's. Budget: 8000 triangles, atlas 1024.   python build.py frog --out DIR"""

import math

import bmesh
import bpy
import numpy as np
from scipy.spatial import cKDTree

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import V, seg_dist, side
from spec_pup import Pup
from spec_wolf import Wolf, mesh, unit

MOSS, PETAL, CAP, STEM, FERN, PAD, HEART, STONE = (cr.PART_EXTRA + 20 + i for i in range(8))
UP = V((0.0, 0.0, 1.0))
FWD = V((0.0, 1.0, 0.0))


class Frog(Pup):
    ID = 'pet_frog'
    BOX = ((-0.74, -0.58, -0.03), (0.74, 0.68, 0.76))
    VOXEL = 0.0058
    TRIS = 3260
    LEG_TRIS = {'Thigh': 230, 'Shin': 150, 'Foot': 290}
    MOSS_TRIS = 1150
    # the slabs: middle x, y, radii, turn in degrees, rise over the skin, lean of the top (x, y), seed
    SLABS = ((0.058, -0.213, 0.188, 0.15, 12, 0.052, (0.0, 0.16), 3), (-0.075, 0.0, 0.168, 0.105, -10, 0.05, (-0.14, 0.12), 8),
             (-0.182, -0.142, 0.066, 0.058, 30, 0.04, (0.3, 0.0), 5))
    TUFTS = ((-0.172, -0.25, 0.06), (-0.085, -0.375, 0.05), (0.2, -0.1, 0.05))  # moss under what grows: x, y, radius
    LILY = (0.195, 0.03, 0.1)  # x, y, the flower's radius
    SMOOTH = 5
    SCALE = 1.22
    BODY_BONE = 'Hips'
    DETAIL = {'Head': 1.35, 'Jaw': 1.3, 'HandL': 1.1, 'HandR': 1.1, 'ToesL': 1.1, 'ToesR': 1.1}
    EYE_DETAIL = 2.2
    AO_STEP = 0.02
    ROUGH = 0.5
    SHARP = {'Jaw': 2}
    H = V((0.0, 0.2, 0.39))
    EYE_R = 0.066
    EYE_AT = (0.192, 0.026, 0.14)
    GAZE = (0.64, 0.58, 0.52)  # the lids' axes in Data/PetRigs come from it
    EYE_SINK = 0.004
    TURRET = 0.074
    IRIS = ('#F8CE4C', '#C07818', '#1A1006')
    IRIS_DEG = 95
    PUPIL = (0.6, 0.2)
    SCLERA = '#7A5A1E'
    LEG = -5  # gid of the hind legs' own meshes
    WIDE = 0.036  # how much further out the legs stand than the first frog's
    COVERS = (MOSS, STONE)
    SINK = 0.006
    SKIP = ()

    def __init__(self):
        pass  # (Pup's scales a wolf down)

    def leg(self, s):
        w = self.WIDE
        x = lambda q: s * (q + w)  # noqa: E731
        return {
            'shoulder': V((x(0.17), 0.2, 0.24)), 'elbow': V((x(0.225), 0.27, 0.12)), 'wrist': V((x(0.2), 0.35, 0.03)),
            'hand': V((x(0.2), 0.43, 0.02)),
            'hip': V((x(0.15), -0.22, 0.2)), 'knee': V((x(0.345), -0.02, 0.2)), 'ankle': V((x(0.3), -0.33, 0.075)),
            'ball': V((x(0.44), 0.02, 0.026)), 'toe': V((x(0.5), 0.15, 0.02)),
        }

    def toes(self, s):
        """Hind toes: their tips fanning forward and out from the ball of the foot, the fourth the longest. (No longer
        than the bone less its pad: a hop stands on their tips.)"""
        j = self.leg(s)
        out = []
        for ang, ln in ((-46, 0.08), (-21, 0.1), (1, 0.107), (22, 0.114), (44, 0.092)):
            a = np.radians(ang)
            out.append(j['ball'] + V((np.sin(a) * s, np.cos(a), 0.0)) * ln + V((0, 0, -0.008)))
        return out

    def fingers(self, s):
        j = self.leg(s)
        out = []
        for ang, ln in ((-50, 0.075), (-16, 0.1), (14, 0.105), (46, 0.08)):
            a = np.radians(ang)
            out.append(j['wrist'] + V((np.sin(a) * s, np.cos(a), 0.0)) * ln + V((0, 0.0, -0.012)))
        return out

    def turret(self, s):
        return self.eye_centre(s) - self.gaze(s) * 0.036 - V((0, 0, 0.012))

    def tympanum(self, s):
        return self.H + V((s * 0.262, -0.105, 0.0))

    def ridge(self, s):
        """The fold of skin from behind the eye down the flank."""
        return [V((s * 0.215, 0.12, 0.475)), V((s * 0.245, 0.0, 0.44)), V((s * 0.245, -0.14, 0.385)), V((s * 0.2, -0.28, 0.32))]

    def skeleton(self):
        B = cr.Bone
        H = self.H
        out = [
            B('PetRoot', None, (0, 0, 0), (0, 0.25, 0)),
            B('Hips', 'PetRoot', (0, -0.22, 0.24), (0, 0.0, 0.28)),
            B('Spine', 'Hips', (0, 0.0, 0.28), (0, 0.12, 0.33)),
            B('Head', 'Spine', (0, 0.12, 0.33), H + V((0, 0.24, 0.0))),
            B('Jaw', 'Head', H + V((0, -0.08, -0.08)), H + V((0, 0.22, -0.09))),
            B('Throat', 'Jaw', H + V((0, -0.02, -0.2)), H + V((0, 0.12, -0.21))),
        ]
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            sd = np.cross(self.gaze(s), (0, 0, 1))
            out.append(B('Lid' + t, 'Head', c, c + sd / np.linalg.norm(sd) * 0.05))
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [B('Arm' + t, 'Spine', j['shoulder'], j['elbow']), B('Fore' + t, 'Arm' + t, j['elbow'], j['wrist']),
                    B('Hand' + t, 'Fore' + t, j['wrist'], j['hand'])]
        for s, t in ((-1, 'L'), (1, 'R')):
            j = self.leg(s)
            out += [B('Thigh' + t, 'Hips', j['hip'], j['knee']), B('Shin' + t, 'Thigh' + t, j['knee'], j['ankle']),
                    B('Foot' + t, 'Shin' + t, j['ankle'], j['ball']), B('Toes' + t, 'Foot' + t, j['ball'], j['toe'])]
        return out

    # ------------------------------------------------------------------------------------------------ the body

    def shapes(self, F):
        E, RC, S = sdf.ellipsoid, sdf.round_cone, sdf.sphere
        H = self.H
        # a heavy sack of a body, sagging between the legs, hunched over the hips
        F.add(E((0, -0.1, 0.235), (0.3, 0.3, 0.19), sdf.euler(rx=14), tag='Hips'), k=0.05)
        F.add(E((0, -0.17, 0.3), (0.19, 0.17, 0.12), sdf.euler(rx=14), tag='Hips'), k=0.08)
        F.add(E((0, 0.08, 0.275), (0.29, 0.21, 0.19), tag='Spine'), k=0.08)
        side(lambda s: F.add(E((s * 0.2, -0.05, 0.17), (0.12, 0.2, 0.11), tag='Hips'), k=0.07))  # the belly's sag
        # a broad flat head: a blunt snout, heavy jowls, a double chin
        F.add(E(H, (0.285, 0.2, 0.13), sdf.euler(rx=-6), tag='Head'), k=0.08)
        F.add(E(H + V((0, 0.13, -0.02)), (0.215, 0.115, 0.09), tag='Head'), k=0.06)
        F.add(E(H + V((0, 0.035, -0.105)), (0.25, 0.182, 0.066), tag='Jaw'), k=0.022)
        F.add(E(H + V((0, 0.015, -0.17)), (0.205, 0.16, 0.085), tag='Throat'), k=0.04)
        side(lambda s: F.add(E(H + V((s * 0.21, -0.06, -0.1)), (0.075, 0.1, 0.06), tag='Jaw'), k=0.04))
        # glands behind the eyes and the folds down the flanks
        side(lambda s: F.add(E(H + V((s * 0.2, -0.13, 0.06)), (0.06, 0.095, 0.042), sdf.euler(rz=s * 14) @ sdf.euler(rx=16), tag='Head'), k=0.03))

        self.sample = tx.sdf_sampler(F)
        self.fold = {}
        for s in (-1, 1):
            p = []
            for q in self.ridge(s):
                c = V((s * 0.06, q[1], q[2] - 0.13))
                e = unit(q - c)
                p.append(self.surface(c, e) - e * 0.006)
            self.fold[s] = p
            for i in range(3):
                F.add(RC(p[i], p[i + 1], 0.019, 0.018, tag=('Spine', 'Hips', 'Hips')[i]), k=0.03)

        # eye turrets under a heavy brow, the sockets
        side(lambda s: F.add(S(self.turret(s), self.TURRET, tag='Head'), k=0.05))
        side(lambda s: F.add(E(self.turret(s) + V((-s * 0.016, 0.0, 0.058)), (0.056, 0.058, 0.03), sdf.euler(ry=s * 16) @ sdf.euler(rx=-8), tag='Head'), k=0.02))
        side(lambda s: F.cut(S(self.eyeball(s), self.EYE_R * 1.035), k=0.006))
        side(lambda s: F.cut(S(H + V((s * 0.045, 0.248, 0.012)), 0.011), k=0.008))

        def arm(s):
            t = 'L' if s < 0 else 'R'
            j = self.leg(s)
            F.add(RC(j['shoulder'], j['elbow'], 0.074, 0.054, tag='Arm' + t), k=0.04)
            F.add(RC(j['elbow'], j['wrist'], 0.052, 0.036, tag='Fore' + t), k=0.022)
            F.add(E(j['wrist'] + V((0, 0.015, 0.0)), (0.044, 0.038, 0.023), tag='Hand' + t), k=0.015)
            for tip in self.fingers(s):
                F.add(RC(j['wrist'] + V((0, 0.01, 0.0)), tip, 0.017, 0.012, tag='Hand' + t), k=0.01)
                F.add(E(tip + V((0, 0.004, 0.002)), (0.021, 0.021, 0.015), tag='Hand' + t), k=0.006)

        side(arm)
        self.sample = self.trunk = tx.sdf_sampler(F)

        # the hind legs are closed pieces of their own (thigh, shank, foot), meeting in balls round their joints: folded
        # tight they lie against each other and the flank, and a hop opens them by 150 degrees; as one skin the faces
        # between them were drawn out into boards
        def hind(s, G):
            t = 'L' if s < 0 else 'R'
            j = self.leg(s)
            m = (j['hip'] + j['knee']) / 2
            T, C, A = G['Thigh'], G['Shin'], G['Foot']
            T.add(RC(j['hip'], j['knee'], 0.122, 0.074, tag='Thigh' + t), k=0)
            T.add(E(m + V((s * 0.01, -0.01, 0.01)), (0.1, 0.13, 0.09), sdf.euler(rz=-s * 44), tag='Thigh' + t), k=0.04)
            C.add(RC(j['knee'], j['ankle'], 0.0735, 0.046, tag='Shin' + t), k=0)
            c = j['knee'] * 0.62 + j['ankle'] * 0.38
            C.add(E(c + V((s * 0.012, 0, 0.004)), (0.062, 0.105, 0.06), sdf.euler(rx=22), tag='Shin' + t), k=0.03)
            A.add(RC(j['ankle'], j['ball'], 0.0455, 0.031, tag='Foot' + t), k=0)
            tips = self.toes(s)
            for tip in tips:
                A.add(RC(j['ball'], tip, 0.02, 0.0125, tag='Toes' + t), k=0.01)
                A.add(E(tip + V((0, 0.0, 0.002)), (0.023, 0.021, 0.016), tag='Toes' + t), k=0.006)
            for a, b in zip(tips[:-1], tips[1:]):
                A.add(sdf.triangle(j['ball'] + V((0, 0, 0.002)), j['ball'] + (a - j['ball']) * 0.66,
                                   j['ball'] + (b - j['ball']) * 0.66, 0.0055, tag='Toes' + t), k=0.008)

        self.legs = {}
        for s in (-1, 1):
            x = sorted((s * 0.03, s * 0.72))
            G = {k: sdf.Field((x[0], -0.5, -0.02), (x[1], 0.32, 0.38), 0.0055) for k in self.LEG_TRIS}
            hind(s, G)
            self.legs[s] = G
        self.leg_sample = {s: {k: tx.sdf_sampler(f) for k, f in G.items()} for s, G in self.legs.items()}
        self.warty(F)
        self.F = F
        self.sample = tx.sdf_sampler(F)
        self.moss_field(F)

    def warty(self, F):
        """Solid warts: big ones in loose rows along the back and the glands, smaller down the sides and the legs."""
        rng = np.random.default_rng(12)
        self.warts = []

        def wart(c, d, r, leg=0, piece='Thigh'):
            self.sample = self.leg_sample[leg][piece] if leg else self.trunk
            G = self.legs[leg][piece] if leg else F
            p = self.surface(c, d, 0.6)
            if not leg and self.moss_edge(p[None])[0] < 0.012:  # under the moss
                return
            if not leg and math.hypot(p[0] - self.LILY[0], p[1] - self.LILY[1]) < 0.2 and p[2] > 0.3:  # under the lily's leaf
                return
            if any(np.linalg.norm(p - q) < (r + k) * 1.25 for q, k in self.warts):
                return
            for s in (-1, 1):
                if np.linalg.norm(p - self.eyeball(s)) < self.EYE_R + r + 0.02:
                    return
            n = self.normal(p)
            self.warts.append((p, r))
            G.add(sdf.ellipsoid(p + n * r * 0.12, (r, r, r * 0.82), sdf.rot_between((0, 0, 1), n)), k=r * 0.45)

        for s in (-1, 1):
            for i in range(5):  # along the glands and the folds
                q = self.fold[s]
                f = i * 0.62
                k = min(int(f), 2)
                p = q[k] + (q[k + 1] - q[k]) * (f - k)
                wart((s * 0.1, p[1], p[2] - 0.12), p - V((s * 0.1, p[1], p[2] - 0.12)), (0.03, 0.026, 0.028, 0.024, 0.02)[i])
            j = self.leg(s)
            for i in range(9):
                t = rng.uniform(0.1, 0.95)
                a = rng.uniform(-0.8, 1.0)
                wart(j['hip'] * (1 - t) + j['knee'] * t, (s * a, -0.2 * a, 1), rng.uniform(0.012, 0.021), s)
            for i in range(5):
                t = rng.uniform(0.05, 0.8)
                wart(j['knee'] * (1 - t) + j['ankle'] * t, (s * rng.uniform(0.3, 1.2), 0, 1), rng.uniform(0.01, 0.016), s, 'Shin')
            for i in range(4):
                t = rng.uniform(0.2, 1)
                wart(j['shoulder'] * (1 - t) + j['elbow'] * t, (s, rng.uniform(-0.6, 0.6), 0.6), rng.uniform(0.01, 0.017))
        for i in range(150):
            y = rng.uniform(-0.4, 0.3)
            a = rng.uniform(-1.75, 1.75)
            wart((0, y, 0.27 + 0.12 * max(y, 0) / 0.3), (math.sin(a), 0, math.cos(a)), rng.uniform(0.011, 0.023) * (0.8 if y > 0.18 else 1))
        self.wart_tree = cKDTree([p for p, _ in self.warts])

    # ------------------------------------------------------------------------------------------------ the moss

    def outline(self, k):
        """Slab k's angular outline seen from above (n x 2)."""
        x, y, rx, ry, turn, _, _, seed = self.SLABS[k]
        rng = np.random.default_rng(seed)
        n = 7 if rx > 0.1 else 5
        a = np.radians(turn) + 2 * math.pi * (np.arange(n) + rng.uniform(-0.24, 0.24, n)) / n
        q = rng.uniform(0.9, 1.1, n)
        return np.stack([x + np.cos(a) * rx * q, y + np.sin(a) * ry * q], axis=1)

    def slab_dist(self, P):
        """How far from the nearest slab's outline seen from above; < 0 under a slab."""
        out = np.full(len(P), 9.0)
        for k in range(len(self.SLABS)):
            o = self.outline(k)
            d, inside = np.full(len(P), 9.0), np.ones(len(P), dtype=bool)
            for a, b in zip(o, np.roll(o, -1, axis=0)):
                e, v = b - a, P[:, :2] - a
                t = np.clip(v @ e / (e @ e), 0, 1)
                d = np.minimum(d, np.linalg.norm(v - t[:, None] * e, axis=1))
                inside &= e[0] * v[:, 1] - e[1] * v[:, 0] > 0
            out = np.minimum(out, np.where(inside, -d, d))
        return out

    def moss_edge(self, P):
        """< 0 where the moss grows: in the cracks between the slabs, a ragged fringe round them and under the plants."""
        q = P * V((1, 1, 0.3))
        d = self.slab_dist(P)
        for x, y, r in self.TUFTS:
            d = np.minimum(d, np.hypot(P[:, 0] - x, P[:, 1] - y) - r + 0.04)
        return d - 0.036 + 0.05 * tx.vnoise(q * 11 + 3.0) + 0.016 * tx.vnoise(q * 27) + 0.6 * np.maximum(0.31 - P[:, 2], 0) \
            + 0.7 * np.maximum(P[:, 1] - 0.08, 0)

    def moss_field(self, F):
        G = sdf.Field((-0.36, -0.52, 0.15), (0.36, 0.2, 0.62), F.voxel)
        x, y, z = G._grid((0, 0, 0), G.shape)
        P = np.stack([x, y, z], axis=-1).reshape(-1, 3)
        d = self.sample(P)
        near = np.abs(d) < 0.08
        Q = P[near]
        e = self.moss_edge(Q)
        f1, _ = tx.worley(Q, 15.0, seed=4)
        f2, _ = tx.worley(Q, 34.0, seed=9)
        for s, f in ((s, g['Thigh']) for s, g in self.leg_sample.items()):  # it stops short of the thighs, which move under it
            e = np.maximum(e, np.where(Q[:, 0] * s > 0.04, 0.03 - f(Q), -1))
        full = 0.018 + 0.02 * tx.smooth(0.75, 0.1, f1) + 0.008 * tx.smooth(0.7, 0.1, f2)
        k = np.clip(-e / 0.062, 0, 1)
        full = full * (1 - 0.6 * tx.smooth(0.2, 0.15, np.hypot(Q[:, 0] - self.LILY[0], Q[:, 1] - self.LILY[1])))  # the lily's bed
        # it thins out to nothing at its border and dives under the skin there: no step, no gap
        puff = np.where(e < 0, full * k ** 1.25, -0.5 * np.minimum(e, 0.05))
        grown = np.full(len(P), 1.0)
        grown[near] = np.maximum(d[near] - puff, -d[near] - 0.034)
        G.d = np.where(near, grown, 0.05).reshape(G.shape).astype(np.float32)
        self.G = G
        self.moss_sample = tx.sdf_sampler(G)

    def moss(self):
        verts, faces, _ = self.G.mesh()
        o = pk.mesh_object('moss', verts, faces)
        pk.keep_largest(o, 0.05)
        co = pk.coords(o)
        # (its underside goes, and what a slab hides; the rim reaches just under the skin)
        inside = (self.sample(co) < -0.012) | (self.slab_dist(co) < -0.016)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(inside)[0]], context='VERTS')
        bm.to_mesh(o.data)
        bm.free()
        pk.smooth_decimate(o, self.MOSS_TRIS, 3)
        bm = bmesh.new()  # its edge pressed into the skin all round (the decimation lifts it into a step)
        bm.from_mesh(o.data)
        for v in bm.verts:
            if v.is_boundary:
                q = V(v.co)
                for _ in range(3):
                    q = q - self.normal(q) * (self.sample(q[None])[0] + 0.013)
                v.co = q
        bm.to_mesh(o.data)
        bm.free()
        n = len(o.data.vertices)
        for key, val in (('gid', -1.0), ('gv', 0.5), ('gu', 0.0), ('rnd', 0.0), ('lk', 0.0)):
            o.data.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', np.full(n, val, dtype=np.float32))
        self.parts.append((o, MOSS, 'Hips', {}))

    def slab(self, k):
        """A flat-topped angular rock, bevelled, its foot in the skin."""
        x, y, rx, ry, _, rise, lean, seed = self.SLABS[k]
        rng = np.random.default_rng(seed + 50)
        o = self.outline(k)
        c = V((x, y))
        ground = lambda q: self.on_skin(q[0], q[1])  # noqa: E731
        foot = V([ground(q) for q in o])
        mid = V([ground(c + (q - c) * 0.5) for q in o])
        top = max(mid[:, 2].mean(), foot[:, 2].mean() + 0.02) + rise
        plane = lambda q: top + (q[0] - x) * lean[0] + (q[1] - y) * lean[1]  # noqa: E731
        pts = []
        for i, q in enumerate(o):
            h = foot[i][2]
            t = max(plane(q), h + 0.03)
            pts.append(V((*(c + (q - c) * 0.97), h - 0.03)))
            pts.append(V((*q, h + (t - h) * rng.uniform(0.42, 0.62))))
            p = c + (q - c) * rng.uniform(0.7, 0.84)
            pts.append(V((*p, plane(p) + rng.uniform(-0.008, 0.004))))
        for j in range(2 if rx > 0.1 else 1):  # a low ridge
            a = (0.6 + math.pi * j) + rng.uniform(-0.3, 0.3)
            p = c + V((math.cos(a) * rx, math.sin(a) * ry)) * 0.3
            pts.append(V((*p, plane(p) + rng.uniform(0.012, 0.02))))
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        hull = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=[v for v in set(hull['geom_interior'] + hull['geom_unused']) if isinstance(v, bmesh.types.BMVert)], context='VERTS')
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(13), verts=bm.verts[:], edges=bm.edges[:])
        self.edges += [(V(e.verts[0].co), V(e.verts[1].co)) for e in bm.edges if e.calc_face_angle(0) > 0.5]
        bm.normal_update()
        low = [f for f in bm.faces if f.normal.z < -0.3]
        bmesh.ops.delete(bm, geom=low, context='FACES')
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if not e.is_boundary and e.calc_face_angle(0) > 0.3], offset=0.0065, segments=1, affect='EDGES')
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new('slab')
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new('slab', me)
        bpy.context.scene.collection.objects.link(ob)
        for f in me.polygons:
            f.use_smooth = False
        g = self.rigid()
        n = len(me.vertices)
        co = pk.coords(ob)
        lk = (co[:, 2] - co[:, 2].min()) / np.ptp(co[:, 2])
        lk[np.argsort(co[:, 2])[:4]] = 0
        for key, val in (('gid', np.full(n, g)), ('gv', lk), ('gu', np.zeros(n)), ('rnd', np.full(n, k)), ('lk', lk)):
            me.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', val.astype(np.float32))
        self.parts.append((ob, STONE, 'Hips', {}))

    def on_skin(self, x, y):
        zs = np.linspace(0.66, 0.1, 400)
        i = np.nonzero(self.sample(np.stack([np.full(400, x), np.full(400, y), zs], axis=1)) < 0)[0]
        return V((x, y, zs[i[0]] if len(i) else 0.1))

    def on_moss(self, x, y):
        """The top of the moss (or the skin) over (x, y)."""
        zs = np.linspace(0.66, 0.15, 400)
        q = np.stack([np.full(400, x), np.full(400, y), zs], axis=1)
        v = np.minimum(self.sample(q), np.where(self.moss_edge(q) < 0, self.moss_sample(q), 1))
        i = np.nonzero(v < 0)[0]
        return V((x, y, zs[i[0]] if len(i) else 0.15))

    def hind_legs(self):
        for s, G in self.legs.items():
            for piece, f in G.items():
                verts, faces, _ = f.mesh()
                o = pk.mesh_object('leg', verts, faces)
                pk.keep_largest(o)
                pk.smooth_decimate(o, self.LEG_TRIS[piece], 3)
                n = len(o.data.vertices)
                for key, val in (('gid', self.LEG), ('gv', 0.5), ('gu', 0.0), ('rnd', 0.0), ('lk', 0.0)):
                    o.data.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', np.full(n, val, dtype=np.float32))
                self.parts.append((o, cr.PART_BODY, piece + ('L' if s < 0 else 'R'), {}))

    # --------------------------------------------------------------------------------------------- laid pieces

    def put(self, name, vs, fs, part, bone='Head', gu=None, gv=None, gid=-2, out=None, smooth=True, rnd=None, lk=None):
        n = len(vs)
        at = {'gid': [gid] * n, 'gu': gu if gu is not None else [0.0] * n, 'gv': gv if gv is not None else [0.5] * n,
              'rnd': rnd if rnd is not None else [0.0] * n, 'lk': lk if lk is not None else [0.0] * n}
        self.parts.append((mesh(name, vs, fs, at, out=out, smooth=smooth), part, bone, {}))

    def recolour(self, value, count=1):
        """The `rnd` of the last pieces: which of their part's colours they take."""
        for o, *_ in self.parts[-count:]:
            o.data.attributes['rnd'].data.foreach_set('value', np.full(len(o.data.vertices), value, dtype=np.float32))

    # ------------------------------------------------------------------------------------------ what grows on him

    def mushroom(self, x, y, h, r, lean):
        """A pale stem and a bell of a cap with a rolled rim, gills under it."""
        g = self.rigid()
        p = self.on_moss(x, y) - V((0, 0, 0.012))
        d = unit(UP + V(lean))
        q = [p, p + UP * h * 0.45 + V(lean) * h * 0.25, p + d * h]
        self.tube('stem', q, [r * 0.27, r * 0.18, r * 0.2], STEM, sides=6, gid=g, bone='Hips', ups=[FWD] * 3)
        o = self.parts[-1][0]
        o.data.attributes['lk'].data.foreach_set('value', np.repeat([0.0, 0.5, 1.0], 7).astype(np.float32))
        u = unit(np.cross(d, (1, 0.2, 0)))
        v = np.cross(d, u)
        c = q[-1]
        prof = ((0.12, -0.02, 0.0), (0.9, -0.3, 0.25), (1.02, -0.27, 0.35), (0.93, 0.02, 0.5), (0.6, 0.38, 0.75), (0.0, 0.56, 1.0))
        sides = 14
        vs, gu, gv = [], [], []
        for rr, z, t in prof[:-1]:
            for i in range(sides):
                b = 2 * math.pi * i / sides
                k = 1 + 0.05 * math.sin(b * 3 + x * 40)
                vs.append(c + (u * math.cos(b) + v * math.sin(b)) * rr * r * k + d * z * r)
                gu.append(i / sides)
                gv.append(t)
        vs.append(c + d * prof[-1][1] * r)
        gu.append(0.0)
        gv.append(1.0)
        fs = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i)
              for k in range(len(prof) - 2) for i in range(sides)]
        fs += [((len(prof) - 2) * sides + i, (len(prof) - 2) * sides + (i + 1) % sides, len(vs) - 1) for i in range(sides)]
        self.put('cap', vs, fs, CAP, 'Hips', gu, gv, g, lambda m: (m - c) - d * ((m - c) @ d) * (1 if (m - c) @ d < 0 else 0) if (m - c) @ d > -0.22 * r else -d,
                 lk=[1.0] * len(vs))
        self.caps.append((c, r))

    def lily(self, x, y, r):
        """An open water lily on its round, notched leaf, which lies over the shoulder and follows it."""
        g = self.rigid()
        c = self.on_moss(x, y) + V((0, 0, 0.018))
        ax = unit((0.3, -0.42, 1.0))  # turned to the player behind him
        u = unit(np.cross(FWD, ax))
        w = np.cross(ax, u)
        n, big = 17, r * 1.4
        pts, gu, gv = [c - ax * 0.004], [0.0], [0.5]
        for k in (0.55, 1.0):
            for e, t in enumerate(np.linspace(0.2, 2 * math.pi - 0.2, n)):
                q = c + (u * math.cos(t - 0.5) + w * math.sin(t - 0.5)) * big * k
                q[2] = max(q[2] - 0.03 * k, max(self.on_moss(q[0] + i, q[1] + j)[2] for i in (-0.02, 0, 0.02) for j in (-0.02, 0, 0.02)) + 0.016) + (0.006 * (e % 2) if k == 1 else 0)
                pts.append(q)
                gu.append(k)
                gv.append(e / (n - 1))
        fs = [(0, i, i + 1) for i in range(1, n)]
        for i in range(1, n):
            fs += [(i, i + n, i + n + 1), (i, i + n + 1, i + 1)]
        self.put('pad', [p + ax * 0.003 for p in pts], fs, PAD, 'Spine', gu, gv, g, lambda q: ax)
        self.put('pad', [p - ax * 0.003 for p in pts], fs, PAD, 'Spine', gu, gv, g, lambda q: -ax)
        c = c + ax * 0.024

        def petal(t, base, wide, rise, ln, k):
            """From `base` off the middle, `ln` long, rising at `rise` degrees and curling in at the tip."""
            d = u * math.cos(t) + w * math.sin(t)
            v = np.cross(ax, d)
            a = math.radians(rise)
            e = d * math.cos(a) + ax * math.sin(a)
            o = d * math.sin(a) - ax * math.cos(a)  # its outer side
            m = c + d * base + e * ln * 0.55
            q = [c + d * base, m + v * wide - o * 0.008, m + o * 0.006, m - v * wide - o * 0.008, c + d * base + e * ln - o * ln * 0.1]
            fs = [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)]
            at = dict(gu=[0, 0.5, 0.5, 0.5, 1.0], gv=[0.5, 0, 0.5, 1, 0.5], gid=g, rnd=[k] * 5, lk=[1.0] * 5)
            self.put('petal', [p - o * 0.0015 for p in q], fs, PETAL, 'Spine', out=lambda _: -o, **at)
            self.put('petal', [p + o * 0.0015 for p in q], fs, PETAL, 'Spine', out=lambda _: o, **at)

        for i in range(8):
            petal(2 * math.pi / 8 * i, r * 0.12, r * 0.29, 16 + 5 * (i % 2), r * 0.92, i % 2)
        for i in range(7):
            petal(2 * math.pi / 7 * i + 0.25, r * 0.12, r * 0.24, 44, r * 0.76, 2)
        # the yellow heart: a low cup of stamens
        m = 8
        ring = lambda k, z: [c + (u * math.cos(2 * math.pi * i / m) + w * math.sin(2 * math.pi * i / m)) * r * k + ax * r * z for i in range(m)]  # noqa: E731
        vs = ring(0.17, 0.02) + ring(0.33, 0.36) + [c + ax * r * 0.27]
        fs = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [(m + i, m + (i + 1) % m, 2 * m) for i in range(m)]
        self.put('heart', vs, fs, HEART, 'Spine', gv=[0.0] * m + [1.0] * m + [0.35], gid=g, lk=[1.0] * len(vs),
                 out=lambda q: ax if (q - c) @ ax > r * 0.25 else (q - c) - ax * ((q - c) @ ax))

    def fern(self, x, y):
        g = self.rigid()
        p = self.on_moss(x, y) - V((0, 0, 0.01))
        s = 1 if x > 0 else -1
        fronds = ((s * 0.75, -0.75, 0.2), (s * 1.0, -0.1, 0.17), (s * 0.1, -1.0, 0.18), (s * 1.0, 0.5, 0.13))
        for i, (dx, dy, ln) in enumerate(fronds):
            o = unit((dx, dy, 0))
            v = np.cross(UP, o)
            at = lambda t: p + o * ln * (0.16 * t + 0.56 * t * t) + UP * ln * (1.25 * t - 0.72 * t * t)  # noqa: E731
            n = 7
            vs, gu, gv, fs = [], [], [], []

            def add(q, t, w):
                vs.append(q)
                gu.append(t)
                gv.append(w)
                return len(vs) - 1

            for k in range(n):
                t = 0.24 + 0.7 * k / (n - 1)
                a, b = at(t - 0.045), at(t + 0.035)
                w = ln * 0.36 * math.sin(math.pi * min(1, 0.24 + 0.72 * t)) ** 0.8 * (1 if k < n - 1 else 0.6)
                f = unit(b - a)
                for e in (-1, 1):
                    tip = (a + b) / 2 + v * e * w + f * w * 0.42 - UP * w * 0.22
                    m = (a + b) / 2 + (tip - (a + b) / 2) * 0.45 + UP * 0.004
                    ia, ib, im, it = add(a, t, 0.5), add(b, t, 0.5), add(m + f * 0.011, t, 0.7), add(tip, t, 1.0)
                    ic = add(m - f * 0.012, t, 0.75)
                    fs += [(ia, ib, im), (ia, im, ic), (ic, im, it)]
            a, tip = at(0.95), at(1.06)
            ia, ib, it = add(a + v * 0.008, 1, 0.5), add(a - v * 0.008, 1, 0.5), add(tip, 1, 1.0)
            fs.append((ia, ib, it))
            up = lambda q: UP * 0.6 + o * 0.4  # noqa: E731
            lk = [t if t > 0.3 else 0.0 for t in gu]
            rn = [float(i)] * len(vs)
            self.put('fern', vs, fs, FERN, 'Hips', gu, gv, g, up, rnd=rn, lk=lk)
            self.put('fern', [q - UP * 0.003 for q in vs], fs, FERN, 'Hips', gu, gv, g, lambda q, up=up: -up(q), rnd=rn, lk=lk)
            self.tube('rachis', [at(0), at(0.5), at(0.98)], [0.0065, 0.005, 0.003], FERN, sides=3, gid=g, bone='Hips', ups=[v] * 3)
            self.parts[-1][0].data.attributes['lk'].data.foreach_set('value', np.repeat([0.0, 0.5, 1.0], 4).astype(np.float32))
            self.recolour(9)

    def extras(self):
        self.gid = 0
        self.parts = []
        self.caps = []
        self.edges = []
        for s, t in ((-1, 'L'), (1, 'R')):
            self.parts.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Head', segments=18, rings=12, keep_deg=112))
            self.parts.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.08, self.gaze(s), 'Lid' + t, segs=12, rings=7, cover=(-98, 80) if s > 0 else (-80, 98)))
        self.hind_legs()
        self.moss()
        for k in range(len(self.SLABS)):
            self.slab(k)
        self.mushroom(-0.17, -0.25, 0.14, 0.112, (-0.22, -0.1, 0))
        self.mushroom(-0.085, -0.375, 0.07, 0.07, (-0.2, -0.4, 0))
        self.fern(0.225, -0.115)
        self.lily(*self.LILY)
        return self.parts

    # -------------------------------------------------------------------------------------------------- weights

    LIMBS = ('Arm', 'Fore', 'Hand', 'Thigh', 'Shin', 'Foot', 'Toes')

    def skin(self, pet, bone, part, w):
        names = [b.name for b in self.skeleton()]
        me = pet.data
        gid = np.zeros(len(part), dtype=np.float32)
        me.attributes['gid'].data.foreach_get('value', gid)
        legs = np.round(gid) == self.LEG
        co = pk.coords(pet)
        # the thigh and the shank are stiff; the toes bend at the ball of the foot
        a = cr.adjacency(me, legs)
        w = np.where(legs[:, None], np.eye(len(names))[bone], w)
        for s, G in self.legs.items():
            t = 'L' if s < 0 else 'R'
            foot, toes = names.index('Foot' + t), names.index('Toes' + t)
            i = np.nonzero(legs & (bone == foot))[0]
            own = G['Foot'].owner_at(co[i])
            k = np.zeros(len(part))
            k[i] = [G['Foot'].tags[max(q, 0)].startswith('Toes') for q in own]
            for _ in range(3):
                k = np.where(legs, 0.5 * k + 0.5 * (a @ k), 0)
            w[i, foot], w[i, toes] = 1 - k[i], k[i]
        out = Wolf.skin(self, pet, bone, part, w)
        # the moss and what grows in it stay with the trunk, whatever the thighs do
        limb = [names.index(n) for n in names if n.startswith(self.LIMBS)]
        m = np.isin(part, (MOSS, CAP, STEM, FERN, PETAL, PAD, HEART, STONE))
        out[m, names.index('Hips')] += out[m][:, limb].sum(axis=1)
        for i in limb:
            out[m, i] = 0
        out[out < 0] = 0
        return out

    def own_uv(self, bm, uvl):
        pass

    # ------------------------------------------------------------------------------------------ relief, paint

    def warts_at(self, P, sel):
        """(distance from the nearest solid wart's middle in its radii, its number)."""
        d, k = np.full(len(P), 9.0), np.zeros(len(P), dtype=int)
        dist, j = self.wart_tree.query(P[sel])
        k[sel] = j
        d[sel] = dist / V([r for _, r in self.warts])[j]
        return d, k

    def fur(self, ctx):
        """Skin: grains, pores and the fine creases between them; moss: a pile of tiny stars."""
        body = (ctx.part == cr.PART_BODY) | (ctx.part == cr.PART_LID)
        back = tx.smooth(-0.35, 0.25, ctx.N[:, 2]) * (1 - 0.6 * ctx.w('HandL', 'HandR', 'ToesL', 'ToesR'))
        ms = ctx.part == MOSS
        st = ctx.part == STONE

        hdm = self.head_mask(ctx)
        self.wart_r = V([r for _, r in self.warts])

        def height(p):
            h = np.zeros(ctx.n)
            q = p[body]
            q = q + 0.006 * np.stack([tx.vnoise(q * 30), tx.vnoise(q * 30 + 9), tx.vnoise(q * 30 + 17)], axis=1)
            f1, f2 = tx.worley(q, 42.0)
            g1, g2 = tx.worley(q, 105.0, seed=3)
            b = back[body]
            grain = 0.0036 * tx.smooth(0.62, 0.05, f1) * (0.25 + 0.75 * b) 
            crease = -0.0016 * tx.smooth(0.12, 0.0, f2 - f1) * (0.3 + 0.7 * b)
            fine = 0.0011 * tx.smooth(0.6, 0.1, g1) + 0.0012 * tx.vnoise(q * V((26, 60, 26)))
            h[body] = (grain + crease + fine) * (1 - 0.72 * hdm[body])  # (finer on the face: it broke the shine into flakes)
            wd, wk = self.warts_at(p[body], np.ones(len(q), dtype=bool))
            wr = self.wart_r[wk]
            h[body] += wr * 0.3 * tx.smooth(1.15, 0.35, wd) - wr * 0.06 * tx.smooth(1.5, 1.2, wd) * tx.smooth(0.95, 1.2, wd)
            f1, _ = tx.worley(p[ms], 62.0, seed=5)
            g1, _ = tx.worley(p[ms], 150.0, seed=6)
            h[ms] = 0.0065 * tx.smooth(0.7, 0.05, f1) + 0.0028 * tx.smooth(0.7, 0.05, g1)
            q = p[st] + 0.012 * np.stack([tx.vnoise(p[st] * 22), tx.vnoise(p[st] * 22 + 5), tx.vnoise(p[st] * 22 + 11)], axis=1)
            crack = np.full(len(q), 1.0)  # rock: a long crack or two across each slab, chipped planes, grain
            for k, (x, y, rx, *_) in enumerate(self.SLABS):
                for a, off in ((0.5 + k, 0.3), (2.0 + 0.6 * k, -0.35)):
                    on = np.abs((q[:, 0] - x) * math.cos(a) + (q[:, 1] - y) * math.sin(a) - off * rx)
                    crack = np.where(np.round(ctx.f['rnd'][st]) == k, np.minimum(crack, on), crack)
            g1, _ = tx.worley(p[st], 70.0, seed=13)
            h[st] = -0.006 * tx.smooth(0.0036, 0.0004, crack) + 0.003 * tx.fbm(p[st], 24.0, 3, seed=14) - 0.0016 * tx.smooth(0.35, 0.1, g1)
            return h

        n, h = tx.tangent_normals(height, ctx.P, ctx.N, ctx.T, ctx.B, 0.0014, 1.0)
        n[~(body | ms | st)] = (0, 0, 1)
        n /= np.linalg.norm(n, axis=1)[:, None]
        self.h = h
        return n

    # light enough that the shape holds at night from the player's place, 35 studs off
    SKIN = dict(BASE='#9CCB58', DARK='#528A46', TAN='#E4D272', LIGHT='#C8E67C', BELLY='#FCF4D6', FLASH='#E09C40')
    GLOW = ('#D6F6EA', '#6FD6CA', '#2F9A98')

    def paint(self, ctx):
        P, N, H, h = ctx.P, ctx.N, self.H, tx.hexc
        c_ = {k: h(v) for k, v in self.SKIN.items()}
        n1 = tx.fbm(P, 4.0, 3)
        n2 = tx.fbm(P, 16.0, 2, seed=5)
        n3 = tx.fbm(P, 45.0, 3, seed=9)
        vao = ctx.f['vao']
        skin = (ctx.part == cr.PART_BODY) | (ctx.part == cr.PART_LID)
        vao = np.where(skin & (np.abs(P[:, 0]) > 0.1) & (P[:, 1] < 0.12), np.maximum(vao, 0.45), vao)  # bared by a hop
        vao = np.where(np.round(ctx.f['gid']) == self.LEG, np.maximum(vao, 0.7), vao)
        by_moss = skin * tx.smooth(0.1, 0.04, self.moss_edge(P)) * (N[:, 2] > -0.4)
        ao = np.maximum(ctx.ao * (0.3 + 0.7 * vao), 0.75 * by_moss)
        hd = self.head_mask(ctx) * skin
        limbs = np.clip(sum(ctx.group(k) for k in self.LIMBS), 0, 1)
        up = N[:, 2]
        jag = 0.12 * n2 + 0.1 * n1
        # three greens: a lighter flank, the back, dark clouds with a tan rim
        col = tx.mix(c_['LIGHT'], c_['BASE'], tx.smooth(-0.1, 0.55, up + jag))
        col = tx.mix(col, c_['TAN'], tx.smooth(0.1, 0.5, tx.fbm(P, 7.0, 2, seed=21)) * 0.45)
        warp = P + 0.03 * np.stack([n2, tx.fbm(P, 15.0, 2, seed=6), n1], axis=1)
        f1, f2 = tx.worley(warp, 5.4, seed=11)
        above = tx.smooth(-0.25, 0.25, up + 0.5 * jag) * (1 - ctx.w('Throat')) * (1 - 0.7 * ctx.w('Jaw'))
        big = tx.smooth(0.43, 0.33, f1 + 0.05 * n3) * above
        rim = np.clip(tx.smooth(0.52, 0.43, f1 + 0.05 * n3) * above - big, 0, 1)
        col = tx.mix(col, c_['TAN'] * 1.08, rim * 0.55)
        col = tx.mix(col, c_['DARK'], big * 0.8)
        g1, _ = tx.worley(warp, 15.0, seed=31)
        col = tx.mix(col, c_['DARK'], tx.smooth(0.27, 0.19, g1) * above * 0.6)
        # bars across the legs, broken at the edges
        for t in 'LR':
            for nm, f in (('Thigh' + t, 3.0), ('Shin' + t, 3.0), ('Foot' + t, 2.5), ('Fore' + t, 2.0)):
                tt, _ = ctx.along(nm)
                bar = tx.smooth(0.25, 0.6, np.sin(tt * math.pi * f * 2 + 0.6 + 1.2 * n1) + 0.5 * n2)
                col = tx.mix(col, c_['DARK'], ctx.w(nm) * bar * tx.smooth(-0.3, 0.3, up) * tx.smooth(0.02, 0.16, tt) * tx.smooth(0.99, 0.85, tt) * 0.75)
        # the cream belly and throat, freckled where it meets the green; warm inside the thighs
        low = tx.smooth(-0.02, -0.42, up + 0.6 * jag) * (1 - 0.75 * limbs)
        chin = ctx.w('Throat', 'Jaw') * tx.smooth(0.25, -0.2, up + 0.5 * jag)
        cream = np.clip(low + chin, 0, 1)
        col = tx.mix(col, c_['BELLY'], cream)
        g1, _ = tx.worley(warp, 26.0, seed=17)
        col = tx.mix(col, c_['BASE'] * 0.8, tx.smooth(0.36, 0.2, g1) * cream * tx.smooth(-0.95, -0.45, up) * 0.65)
        for s, t in ((-1, 'L'), (1, 'R')):
            inner = np.clip(tx.smooth(0.1, -0.5, N[:, 0] * s) + tx.smooth(-0.2, -0.7, up), 0, 1)
            far = tx.smooth(0.05, 0.14, np.linalg.norm(P - self.leg(s)['ankle'], axis=1))
            col = tx.mix(col, c_['FLASH'], ctx.w('Thigh' + t, 'Shin' + t) * inner * far * (0.62 + 0.25 * n2))
            for at, wide in (('knee', 0.115), ('ankle', 0.078)):  # one colour round a joint, where two pieces meet in a hop
                d = np.linalg.norm(P - self.leg(s)[at], axis=1) + 0.012 * n2
                m = tx.smooth(wide, wide * 0.68, d) * ctx.w('Thigh' + t, 'Shin' + t, 'Foot' + t)
                col = tx.mix(col, tx.mix(c_['LIGHT'], c_['TAN'], 0.3) * (0.88 + 0.12 * n1)[:, None], m)
            sp, d = ctx.polyline(self.fold[s])
            m = tx.smooth(0.026, 0.01, d + 0.006 * n2) * (1 - limbs) * tx.smooth(1.0, 0.8, sp)
            col = tx.mix(col, c_['TAN'] * 1.12, m * 0.6)
        # warts: a pale worn top in a dark ring
        wd, wk = self.warts_at(P, skin)
        lit = tx.mix(c_['TAN'], c_['LIGHT'], (wk % 3 == 0) * 0.7) * 1.1
        col = tx.mix(col, c_['DARK'], tx.smooth(1.55, 1.12, wd) * tx.smooth(0.7, 1.0, wd) * 0.35 * skin)
        col = tx.mix(col, lit, tx.smooth(1.0, 0.3, wd) * 0.6 * skin)
        # the grain: pits dark, tops light
        g = np.clip(self.h / 0.006, -0.4, 1)
        col = col * (0.86 + 0.24 * g)[:, None]
        # the ear drum, nostrils, the dark line of the wide mouth over a pale lip
        rel = P - H
        for s in (-1, 1):
            dt = np.linalg.norm((P - self.tympanum(s)) * V((0.6, 1, 1)), axis=1)
            col = tx.mix(col, c_['DARK'] * 1.25, tx.smooth(0.05, 0.044, dt) * tx.smooth(0.03, 0.038, dt) * hd * 0.85)
            col = tx.mix(col, c_['TAN'] * 0.8, tx.smooth(0.036, 0.02, dt) * hd * 0.7)
            dn = np.linalg.norm(P - (H + V((s * 0.045, 0.245, 0.01))), axis=1)
            col = tx.mix(col, h('#141C10'), tx.smooth(0.014, 0.008, dn) * hd)
            # a dark mask runs back from the eye
            _, d = seg_dist(P, self.eyeball(s) + V((s * 0.03, -0.05, -0.035)), H + V((s * 0.27, -0.16, -0.03)))
            col = tx.mix(col, c_['DARK'], tx.smooth(0.034, 0.014, d + 0.012 * n2) * hd * 0.55)
            de = np.linalg.norm(P - self.eyeball(s), axis=1)
            col = tx.mix(col, c_['DARK'] * 0.6, tx.smooth(self.EYE_R * 1.22, self.EYE_R * 1.03, de) * hd * 0.9)
        zm = -0.07 + 0.02 * np.clip(np.abs(rel[:, 0]) / 0.28, 0, 1) ** 2 - 0.03 * tx.smooth(0.03, -0.12, rel[:, 1])
        dz = rel[:, 2] - zm + 0.002 * n2
        front = tx.smooth(-0.17, -0.1, rel[:, 1]) * tx.smooth(0.33, 0.3, np.abs(rel[:, 0])) * (ctx.part == cr.PART_BODY) * hd
        col = tx.mix(col, c_['BELLY'] * 0.92, tx.smooth(-0.034, -0.012, dz) * tx.smooth(0.0, -0.008, dz) * front * 0.7)
        col = tx.mix(col, c_['TAN'], tx.smooth(0.026, 0.008, dz) * tx.smooth(0.0, 0.006, dz) * front * 0.4)
        col = tx.mix(col, h('#161A10'), tx.smooth(0.0085, 0.0035, np.abs(dz)) * front)
        # pale pads
        for s in (-1, 1):
            for tip in self.toes(s) + self.fingers(s):
                d = np.linalg.norm(P - tip, axis=1)
                col = tx.mix(col, c_['TAN'] * 1.25, tx.smooth(0.03, 0.02, d) * 0.7 * skin)
        # a green stain runs out of the moss; duckweed sticks to the wet flanks
        e = self.moss_edge(P)
        col = tx.mix(col, h('#5A7C30'), tx.smooth(0.06, 0.0, e) * (up > -0.2) * skin * (1 - hd) * 0.6)
        w1, w2 = tx.worley(P, 15.0, seed=41)
        weed = tx.smooth(0.135, 0.115, w1) * skin * tx.smooth(-0.3, 0.1, up) * tx.smooth(0.36, 0.28, P[:, 2]) * (1 - hd)
        col = tx.mix(col, h('#A8C850'), weed * 0.95)
        self.weed = weed
        # shade in the folds, a cool one below
        shade = np.clip(0.64 + 0.36 * ao, 0, 1) * (0.76 + 0.24 * ctx.cav)
        shade = shade + (1 - shade) * 0.5 * cream  # the belly lit from the ground
        col = col * tx.mix(h('#6E7C84'), V((1.03, 1.03, 1.0)), shade)
        col = col * (0.94 + 0.12 * np.clip(up, 0, 1))[:, None]
        lidm = ctx.part == cr.PART_LID
        if lidm.any():
            rim = ctx.f['rim'][lidm]
            c = self.dull(tx.mix(c_['BASE'], h('#E8B040'), 0.45)[None]) * (0.9 + 0.25 * g[lidm] + 0.15 * n2[lidm])[:, None]
            col[lidm] = tx.mix(c, c_['DARK'] * 0.7, tx.smooth(0.6, 0.95, rim))
        # wet bog skin, not plastic: a quarter less colour, the back a tone darker than the flanks and the face
        back = tx.smooth(0.1, 0.75, up + 0.4 * jag) * skin * (1 - 0.65 * hd) * (1 - 0.3 * limbs)
        col = self.dull(col, 0.3) * (1.06 - 0.42 * back)[:, None]
        self.paint_growth(ctx, col, ao, n1, n2, n3)
        return np.clip(self.eyes(ctx, col), 0, 1)

    @staticmethod
    def dull(c, k=0.25):
        g = c @ V((0.3, 0.59, 0.11))
        return c + (g[:, None] - c) * k

    def paint_growth(self, ctx, col, ao, n1, n2, n3):
        P, N, h = ctx.P, ctx.N, tx.hexc
        gu, gv, rnd = ctx.f['gu'], ctx.f['gv'], ctx.f['rnd']
        sh = (0.54 + 0.46 * ao)[:, None]
        up = np.clip(N[:, 2], 0, 1)
        one = np.ones(ctx.n)
        glow = [h(c) for c in self.GLOW]
        # moss: dark between the cushions, lime on their crowns, rusty here and there
        m = ctx.part == MOSS
        f1, _ = tx.worley(P, 13.0, seed=4)
        k = np.clip(self.h / 0.009, 0, 1)
        c = tx.mix(h('#4E7428'), h('#92B440'), tx.smooth(0.8, 0.25, f1 + 0.25 * n2) * 0.75 + 0.25 * up)
        c = tx.mix(c, h('#C8DC7C'), tx.smooth(0.3, 0.9, k) * (0.35 + 0.35 * tx.smooth(0.5, 0.1, f1)))
        c = tx.mix(c, h('#A88A3C'), tx.smooth(0.35, 0.7, n1 + 0.4 * n2) * 0.35)
        # (its rim is no dark gap from the side)
        c = c * (0.8 + 0.34 * k)[:, None] * np.maximum(sh, 0.76 * tx.smooth(-0.05, -0.015, self.moss_edge(P))[:, None])
        c = self.dull(c)
        for q, r in self.caps:  # the caps' light on the moss
            d = np.linalg.norm(P - q, axis=1)
            c = tx.mix(c, glow[1] * (0.65 + 0.4 * k)[:, None], tx.smooth(r * 1.7, r * 0.9, d) * 0.22)
        col[m] = c[m]
        # the slabs: cool grey rock, pale worn edges, dark cracks; moss and damp creep in from the foot, ochre lichen
        m = ctx.part == STONE
        Q = P[m]
        ed = np.full(len(Q), 9.0)
        for a, b in self.edges:
            ed = np.minimum(ed, seg_dist(Q, a, b)[1])
        c = tx.mix(h('#ADB3B2'), h('#DCDDD3'), tx.smooth(-0.35, 0.45, n1[m] + 0.5 * n2[m]))
        c = c * (0.93 + 0.07 * (rnd[m] % 2) + 0.1 * n3[m])[:, None]
        c = c * (0.74 + 0.3 * tx.smooth(-0.1, 0.9, N[m][:, 2]))[:, None]
        c = tx.mix(c, h('#F6F4EA'), tx.smooth(0.011, 0.003, ed + 0.012 * n2[m] + 0.006 * n3[m]) * tx.smooth(0.25, 0.6, gv[m]) * 0.5)
        c = tx.mix(c, h('#3E4446'), tx.smooth(-0.0024, -0.0056, self.h[m]) * 0.65)
        lich, _ = tx.worley(Q + 0.01 * n2[m][:, None], 13.0, seed=15)
        c = tx.mix(c, h('#C2B068'), tx.smooth(0.26, 0.14, lich + 0.16 * n3[m] + 0.1 * n2[m]) * 0.45)
        grown = tx.smooth(-0.022, 0.0, self.slab_dist(Q) + 0.03 * n2[m] + 0.018 * n1[m]) * tx.smooth(0.8, 0.45, gv[m])
        c = tx.mix(c, h('#64793E') * (0.85 + 0.3 * n3[m])[:, None], grown * 0.75)
        col[m] = c * (0.74 + 0.26 * ao[m])[:, None]
        # the lily: cream petals, warm at their roots, a yellow heart
        m = ctx.part == PETAL
        vein = 0.5 + 0.5 * np.sin(gv * 40)
        c = tx.mix(h('#F2D27C'), h('#FFF4D2'), tx.smooth(0.05, 0.5, gu)) * (0.95 + 0.05 * vein)[:, None]
        c = c * (1 - 0.06 * (rnd < 0.5))[:, None]
        col[m] = (c * (0.9 + 0.1 * ao)[:, None])[m]
        m = ctx.part == HEART
        c = tx.mix(h('#D88A18'), h('#FFD23C'), tx.smooth(0.1, 0.8, gv + 0.3 * n3))
        col[m] = c[m]
        m = ctx.part == PAD
        c = tx.mix(h('#3E8A5A'), h('#74BC72'), tx.smooth(0.3, 1.0, gu) * 0.6 + 0.25 * (np.sin(gv * 50) > 0.75))
        c = tx.mix(c, h('#A86A4A'), tx.smooth(0.9, 1.0, gu) * 0.5)
        col[m] = (c * sh)[m]
        # the mushrooms shine by their colour alone: no light in the game
        m = ctx.part == CAP
        rag = gv + 0.05 * n2 + 0.03 * np.sin(gu * 2 * math.pi * 9)
        c = tx.mix(glow[2], glow[1], tx.smooth(0.4, 0.68, rag))
        c = tx.mix(c, glow[0], tx.smooth(0.66, 1.0, gv + 0.12 * n2) * 0.7)
        c = c * (0.94 + 0.12 * np.sin(gu * 2 * math.pi * 26 + 3 * n2) * tx.smooth(0.8, 0.45, gv))[:, None]  # furrows run up from the rim
        c = tx.mix(c, h('#1E5E62'), tx.smooth(0.76, 0.46, rag) * 0.85)  # a dark rim
        f1, _ = tx.worley(P, 26.0, seed=8)
        c = tx.mix(c, h('#E9EBDC'), tx.smooth(0.27, 0.19, f1) * (gv > 0.45) * 0.75)
        c = tx.mix(c, h('#5C4C30'), tx.smooth(0.12, 0.42, n1 + 0.7 * n2) * tx.smooth(0.95, 0.4, gv) * 0.6)  # dirt
        gill = (gv < 0.3) * 1.0
        c = tx.mix(c, tx.mix(h('#2E6A68'), h('#C8E6D2'), 0.5 + 0.5 * np.sin(gu * 2 * math.pi * 24)), gill)
        col[m] = (c * (0.7 + 0.3 * ao)[:, None])[m]
        m = ctx.part == STEM
        c = tx.mix(h('#C9C2A0'), glow[0], tx.smooth(0.3, 1.0, ctx.f['lk']) * 0.4) * (1 + 0.16 * n3)[:, None]
        col[m] = (c * (0.6 + 0.4 * ao)[:, None])[m]
        m = ctx.part == FERN
        c = tx.mix(h('#3C7A3A'), h('#8CBC58'), tx.smooth(0.45, 1.0, gv) * 0.6 + 0.35 * tx.smooth(0.3, 1, gu))
        c = tx.mix(c, h('#6A4A24'), one * (rnd > 8.5) * 0.7)
        col[m] = (c * (0.55 + 0.45 * ao)[:, None])[m]

    def eyes(self, ctx, col):
        """Gold with dark flecks and a level pupil edged in light; one small spark, the brow's shadow on top."""
        em = ctx.part == cr.PART_EYE
        P = ctx.P[em]
        h = tx.hexc
        out = np.zeros((len(P), 3))
        for s in (-1, 1):
            sel = np.sign(P[:, 0]) == s
            g = self.gaze(s)
            sd = unit(np.cross(g, (0, 0, 1)))
            up = np.cross(sd, g)
            v = P[sel] - self.eyeball(s)
            v /= np.linalg.norm(v, axis=1)[:, None]
            ang = np.degrees(np.arccos(np.clip(v @ g, -1, 1)))
            u, w = v @ sd, v @ up
            c = tx.mix(h(self.IRIS[0]), h(self.IRIS[1]), tx.smooth(28, 84, ang) ** 1.4)
            net = tx.vnoise(np.stack([np.arctan2(w, u) * 7, ang * 0.16, np.full(len(u), s * 3.0)], axis=1))
            c = tx.mix(c, h('#6A3A10'), tx.smooth(0.15, 0.6, net) * 0.55)
            pu = np.sqrt((u / self.PUPIL[0]) ** 2 + (w / (self.PUPIL[1] * (1 - 0.35 * (u / self.PUPIL[0]) ** 2))) ** 2)
            c = tx.mix(c, h('#FFE58A'), tx.smooth(1.35, 1.12, pu) * 0.8)
            c = tx.mix(c, h('#0A0705'), tx.smooth(1.1, 0.95, pu))
            c = tx.mix(c, h(self.IRIS[2]), tx.smooth(88, 97, ang))
            c = c * (1 - 0.5 * tx.smooth(0.35, 0.85, w))[:, None]
            c = tx.mix(c, h('#4A5C2C'), tx.smooth(-0.72, -0.8, w))  # the lower lid: a closed eye shows no gold
            c = tx.mix(c, V((1.0, 1.0, 0.96)), tx.smooth(0.978, 0.988, v @ unit(g + 0.38 * up + 0.3 * s * sd)))
            out[sel] = c
        col[em] = out
        return col

    def metal_rough(self, ctx):
        """Wet skin: a film that shines on the grains' tops and in patches, dull in the pits and on the belly."""
        out = np.zeros((ctx.n, 3))
        n2 = tx.fbm(ctx.P, 11.0, 3, seed=51)
        g = np.clip(self.h / 0.005, 0, 1)
        out[:, 1] = np.clip(0.56 - 0.16 * g - 0.14 * tx.smooth(0.0, 0.4, n2) + 0.16 * tx.smooth(0.8, 0.3, ctx.ao) + 0.13 * self.head_mask(ctx), 0.36, 0.85)
        for part, r in ((cr.PART_EYE, 0.1), (MOSS, 0.96), (STONE, 0.88), (PETAL, 0.6), (HEART, 0.8), (CAP, 0.5), (STEM, 0.6), (FERN, 0.8), (PAD, 0.75)):
            out[ctx.part == part, 1] = r
        return out


SPEC = Frog()
