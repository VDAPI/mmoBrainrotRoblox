"""The base of the rich stag sets (mount_morvane): the stag's shells, the leather that hides the brown and orange tack modelled into
the animal, the saddle, girth and stirrups under this rider's feet, their weights and the command line. The shape of the stirrup, the
buckles and the painters come from warg_baza.py / lew_baza.py. A set subclasses `StagSet` and writes `signature`.

Facts every stag set must respect (model space of the mount, studs):
- the body stands at x 0.14 (half width 0.85), the rider at x 0: his right boot is partly in the flank in the game itself;
- he sits at 3.6 + 0.75, z 0.2: his boots fill |x| 0.40-1.25, y 2.76-4.25, z -1.2..-0.2 (Data/Mounts QUAD_RIDE);
- the stag wears its own tack: an orange seat (knob to y 4.25 at z -1.11..-0.87, rear bow to y 4.1 at z 0.78), a torn brown pad (z -1.3..0.9,
  down to y 2.57), a breast strap (withers to a ring at y 2.8, z -2.55), a big buckle on each shoulder (z -1.3..-0.96, y 2.6-3.2, 1.05 from the
  middle) and two straps that hang from it to y 2.05. `tack` marks it, `hidden` = what a rider's camera could see of it; `check` counts it.
  The bridle stays (it is thin and part of the face), the pale plates on the hips too;
- the white mane hangs over the breast strap and lies on the withers up to z -1.1: hair over a collar is hair;
- the antlers go with Head_2 (their roots partly Head_1): tips at 1.69 from the middle, rear tips y 6.24 z -0.54, top tips y 6.8 z -1.44.
  In the gallop the head swings 0.6 back and forth: `b_antler` carries whatever hangs on them;
- a rider's cape covers |x| < 1.35 behind the saddle."""

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import warg_baza as B  # noqa: E402
from warg_baza import base_styles, lay_grain, lay_panel, lay_seat_rim, leather, tall_collar  # noqa: E402,F401

G, K, P, MG = L.G, L.K, L.P, L.MG
CX = 0.14  # the middle of the stag's body


class StagSet(B.WargSet):
    CARRIED = ()  # parts that a set lays on finished leather itself, in `fitted`
    TREAD = V(0.855, 2.750, -0.745)  # the warg's, moved with the saddle (0, +0.45, -0.2)
    BARREL = 184
    YC = 2.95
    YOKE = V(CX, 3.35, -1.85), unit(V(0, 0.707, -0.707)), unit(V(0, 0.707, 0.707))
    BZ = -1.55, 1.15  # the barrel's shell along the body
    RZ = 0.45, 2.45  # the rump's

    def __init__(self):
        from scipy.spatial import cKDTree
        st = self.st = L.Set("mount_morvane")
        m = st.m
        p, gr = m.pos, m.vgroup
        x = p[:, 0] - CX
        lab = self.lab = L.components(m)
        order = np.argsort(-np.bincount(lab))
        main = self.main = np.isin(lab, order[:2])
        t = m.d["tex"].astype(float) / 255
        uv = np.clip((m.d["uv"] * 128).astype(int), 0, 127)
        self.colour = c = t[uv[:, 1], uv[:, 0]]
        horn = np.isin(lab, [k for k in np.unique(lab) if p[lab == k, 1].max() > 5.6])
        self.antlers = horn
        head = horn | (gr == "head") | (p[:, 1] > 4.4)
        self.seat_old = lab == [k for k in np.unique(lab) if 400 < (lab == k).sum() < 460 and p[lab == k, 1].max() > 4.0 and p[lab == k, 2].min() > -1.2][0]
        brown = (c[:, 0] > c[:, 2] * 1.25) & (c[:, 0] < 0.85)  # the old tack's leather
        near = cKDTree(p[brown]).query(p, k=6)[0][:, -1]
        zone = (p[:, 1] > 1.98) & (p[:, 1] < 4.36) & (p[:, 2] > -2.8) & (p[:, 2] < 1.0) & ~((p[:, 1] > 4.15) & (p[:, 2] < -2.1)) & ~horn
        self.brown = brown & (near < 0.10)
        self.pad = main & brown & (near < 0.16) & zone
        small = ~main & ~horn & ~self.seat_old & (p[:, 2] < 0.95) & zone & ~((p[:, 1] > 4.2) & (p[:, 2] < -2.0))
        self.tack = self.pad | small | self.seat_old
        self.dangle = (self.pad | small) & (p[:, 1] < 2.66) & (p[:, 2] < -0.62) & (p[:, 2] > -1.36) & (np.abs(x) > 0.30)
        self.hidden = self.tack
        size = np.bincount(lab)[lab]
        self.tufts = (size < 500) & ~main & ~horn & (p[:, 2] > 0.95) & (p[:, 2] < 1.9) & (p[:, 1] > 1.85) & (p[:, 1] < 3.3) & (np.abs(x) > 0.4)  # brown rags of hair on the thighs
        self.tail = main & (p[:, 2] > 2.05) & (p[:, 1] > 2.65) & (np.abs(x) < 0.55) & ((c.min(1) > 0.55) | (p[:, 2] > 2.25))
        pale = c.min(1) > 0.55
        self.mane = main & pale & (p[:, 2] < -1.0) & (p[:, 1] > 2.6) & (p[:, 1] < 4.6) & ~self.tack | main & ~brown & (p[:, 1] > 4.02) & (p[:, 2] < -1.2)
        body = ~horn & ~self.tail & ~self.seat_old & ~(head & (p[:, 1] > 4.2)) & ~self.mane
        ring = lambda th, nv, nu: np.stack([np.broadcast_to(np.sin(th), (nv, nu)), np.broadcast_to(np.cos(th), (nv, nu)), np.zeros((nv, nu))], -1)  # noqa: E731

        def shell(mask, org, d, **kw):
            return L.Shell(m, L.face_mask(m, mask), org, d, **kw)
        # barrel, all the way round
        nv, nu = 56, 74
        zz = np.linspace(*self.BZ, nv)
        th = np.radians(np.linspace(self.BARREL, -self.BARREL, nu))
        org = np.stack([np.full((nv, nu), CX), np.full((nv, nu), self.YC), np.repeat(zz[:, None], nu, 1)], -1)
        self.barrel = shell(body, org, ring(th, nv, nu), reach=2.0, grow=2, soft=1.0, tight=1.0)
        self.barrel_skin = main & (p[:, 2] > -1.3) & (p[:, 2] < 1.2) & (p[:, 1] > 1.95) & (p[:, 1] < 4.0) & ~self.mane
        # rump: rings at even places along the body, up to the tail
        nv, nu = 44, 74
        zz = np.linspace(*self.RZ, nv)
        org = np.stack([np.full((nv, nu), CX), np.full((nv, nu), 2.75), np.repeat(zz[:, None], nu, 1)], -1)
        self.rump = shell(body & (p[:, 1] > 1.9), org, ring(th, nv, nu), reach=2.0, grow=2, soft=1.4, tight=1.0)
        self.croup_skin = main & ~self.tail & (p[:, 2] > 0.55) & (p[:, 1] > 1.8)
        self.croup_top = main & ~self.tail & (p[:, 2] > 0.8) & (p[:, 2] < 1.9) & (p[:, 1] > 2.9)
        # the sides, seen straight from the side
        self.sides = {}
        nv, nu = 50, 44
        yy, zz = np.linspace(1.9, 4.3, nv), np.linspace(-2.6, -0.4, nu)
        for sd in (-1, 1):
            org = np.stack([np.full((nv, nu), CX), np.repeat(yy[:, None], nu, 1), np.repeat(zz[None], nv, 0)], -1)
            self.sides[sd] = shell(body, org, np.broadcast_to(V(sd, 0, 0), (nv, nu, 3)), soft=1.4)
        self.shoulder_skin = main & (p[:, 2] < -0.8) & (p[:, 2] > -2.3) & (p[:, 1] > 1.8) & (p[:, 1] < 3.9) & (np.abs(x) > 0.4) & ~self.mane
        # the yoke: all round the neck where the old breast strap lies
        o, a, u = self.YOKE
        nv, nu = 46, 90
        s, f = np.linspace(-0.8, 0.6, nv), np.radians(np.linspace(-190, 190, nu))
        org = np.repeat((o + s[:, None] * a)[:, None], nu, 1)
        d = np.broadcast_to(np.sin(f)[None, :, None] * V(1, 0, 0) + np.cos(f)[None, :, None] * u, (nv, nu, 3))
        self.yoke = shell(body | self.mane & (p[:, 1] < 4.2), org, d, reach=1.7, grow=2, soft=1.2, tight=1.0)
        self.yoke_skin = main & (p[:, 2] < -0.9) & (p[:, 1] > 2.2) & (p[:, 2] > -2.8) & (p[:, 1] < 4.4)
        # the face, from the nose up between the antlers
        nv, nu = 30, 30
        a0, b0 = V(CX, 4.35, -3.05), V(CX, 4.86, -2.45)
        up = unit(V(0, 0.76, -0.65))
        s, f = np.linspace(-0.05, 1.05, nv), np.radians(np.linspace(-80, 80, nu))
        org = np.repeat((a0 + s[:, None] * (b0 - a0))[:, None], nu, 1)
        d = np.broadcast_to(np.sin(f)[None, :, None] * V(1, 0, 0) + np.cos(f)[None, :, None] * up, (nv, nu, 3))
        self.face = shell((p[:, 1] > 4.2) & (p[:, 2] < -2.3) & ~horn, org, d, reach=1.0, soft=1.0)
        # what may not come out through the gear: the coat with the old tack (not the tail, the mane, the hooves, the straps' loose ends)
        elbow = (p[:, 1] < 2.45) & (p[:, 2] < -0.55) & (p[:, 2] > -1.9)
        self.pads = np.zeros(len(p), bool)
        self.coat = ~self.tail & ~self.mane & ~head & (p[:, 1] > 0.62) & ~elbow
        self.thigh = main & (gr == "limb") & (p[:, 2] > 0.55) & (p[:, 1] < 3.0)  # swings under the flap in the gallop: only the cloth has to clear it
        self.b_croup = L.surface_bind(st, self.croup_skin, 10)
        self.b_cage = L.point_bind(st, V(CX, 3.6, 1.2), self.croup_top, 200)
        self.b_saddle = L.surface_bind(st, main & (p[:, 1] > 3.0) & (p[:, 2] > -1.35) & (p[:, 2] < 1.1) & ~self.mane, 70)  # (soft: the back bends under it)
        self.b_barrel = L.surface_bind(st, self.barrel_skin, 8)
        self.b_flap = L.surface_bind(st, self.barrel_skin & (p[:, 2] > -0.7), 90)
        self.b_yoke = L.surface_bind(st, self.yoke_skin, 4)
        self.b_head = L.bone_bind(st, "Head_2")
        self.b_antler = self.b_head

    # ------------------------------------------------------------------------------------------------ surfaces
    def br(self, z, a, off=0.0):
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        u, v = (self.BARREL - a) / (2 * self.BARREL), (z - self.BZ[0]) / (self.BZ[1] - self.BZ[0])
        return self.barrel.at(v, u, off), self.barrel.n(v, u)

    def rp(self, z, a, off=0.0):
        """Rump at z, a = degrees down from the spine (+ to +X)."""
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        u, v = (self.BARREL - a) / (2 * self.BARREL), (z - self.RZ[0]) / (self.RZ[1] - self.RZ[0])
        return self.rump.at(v, u, off), self.rump.n(v, u)

    def cr(self, v, t, off=0.0):
        """The croup as the other bases give it: v 0 behind the saddle .. 1 over the tail; t -1 .. 0 the back .. 1 down the thigh."""
        return self.rp(0.8 + 1.15 * np.asarray(v, float), 104 * np.asarray(t, float), off)

    def sh(self, sd, y, z, off=0.0):
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        v, u = (y - 1.9) / 2.4, (z + 2.6) / 2.2
        return self.sides[sd].at(v, u, off), self.sides[sd].n(v, u)

    def yk(self, s, f, off=0.0):
        s, f = np.broadcast_arrays(np.asarray(s, float), np.asarray(f, float))
        v, u = (s + 0.8) / 1.4, (f + 190) / 380
        return self.yoke.at(v, u, off), self.yoke.n(v, u)

    def fc(self, s, f, off=0.0):
        """The face: s 0 the nose .. 1 between the antlers, f = degrees round it (+ to +X)."""
        s, f = np.broadcast_arrays(np.asarray(s, float), np.asarray(f, float))
        v, u = (s + 0.05) / 1.1, (f + 80) / 160
        return self.face.at(v, u, off), self.face.n(v, u)

    # ------------------------------------------------------------------------------------------------ leather over the old tack
    COLLAR_FRONT = ((0, 60, 100, 140, 180), (0.18, 0.28, 0.36, 0.42, 0.42))
    COLLAR_BACK = ((0, 40, 90, 125, 150, 180), (-0.30, -0.34, -0.36, -0.28, -0.14, -0.08))
    COLLAR_OFF = 0.040

    APRON_A = 114

    def apron(self):
        """The leather between collar and saddle: over the shoulder buckles and the front of the torn pad, from under the seat down to where the
        straps come out of it."""
        a = self.APRON_A * np.linspace(-1, 1, 21)
        z = np.array([-1.50, -1.32, -1.12, -0.95, -0.80, -0.60, -0.36])  # (thin at its rear, under the flap: thicker it only filled the place of the boots)
        P0, N = self.br(z[:, None], a[None], np.interp(z, (-1.50, -1.32, -0.8, -0.60, -0.36), (0.014, 0.034, 0.028, 0.018, -0.02))[:, None])
        skin = L.surface_bind(self.st, self.barrel_skin | self.shoulder_skin, 6)
        self.st.plate("apron", P0, "hide", "apron", skin, "Fartuch", N, thick=0.05, sides="lr", dens=1.0)
        t = self.st.pieces[-1].turned.reshape(len(z), -1)
        t[-1] = True  # (tucked into the coat under the flap on purpose)

    PATCHES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jelen_laty.json")

    def patches(self):
        """The scraps of the old tack that a camera finds between the pieces in some pose (`--only patches` lists them): a skin of their very shape
        in the set's dark leather, with their own weights, so nothing brown comes out whatever the stag does."""
        if not os.path.exists(self.PATCHES):
            return
        ids = np.array(json.load(open(self.PATCHES))["faces"])
        tuft = self.tufts[self.st.m.faces[ids]].all(1)
        self.face_skin("patches", ids[~tuft], "hide", "strap")
        self.face_skin("tuftskin", ids[tuft], "coat", "coat")  # (in the colour of the coat round them: they read as rags of the old tack)

    def face_skin(self, name, ids, slot, style):
        """The listed faces of the animal lifted by 0.008, with their own weights."""
        m, p = self.st.m, self.st.m.pos
        F = m.faces[ids]
        c = p[F]
        fn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
        keep = np.linalg.norm(fn, axis=1) > 1e-6
        F, fn = F[keep], unit(fn[keep])
        at = np.unique(np.round(p[F.ravel()] * 500).astype(int), axis=0, return_inverse=True)[1].reshape(-1, 3)
        pts, src, faces, seen = [], [], [], {}
        for i, f in enumerate(F):  # (the torn pad is a sheet with two sides on the same points: each side is lifted its own way)
            g = []
            for k in range(3):
                near = np.nonzero((at == at[i, k]).any(1))[0]
                n = unit(fn[near][fn[near] @ fn[i] > 0.3].sum(0))
                n = n / max(0.55, float(n @ fn[i]))
                key = (int(at[i, k]), *np.round(n * 8).astype(int).tolist())
                if key not in seen:
                    seen[key] = len(pts)
                    pts.append(p[f[k]] + n * 0.008)
                    src.append(f[k])
                g.append(seen[key])
            if len(set(g)) == 3:
                faces.append(tuple(g))
        W = m.W[src]

        def bind(pos):
            return W
        bind.keep = None
        self.st.solid(name, pts, faces, slot, style, bind, "Laty", dens=0.35)
        self.st.pieces[-1].no_ao = True
        self.st.pieces[-1].turned = np.ones(len(pts), bool)

    def brown_faces(self):
        """Faces of the body with any brown of the old tack on them (by the colour of the texture at five places, not by the piece they belong to:
        the marked zone of `hidden` holds a good deal of plain coat as well)."""
        m, p = self.st.m, self.st.m.pos
        t = m.d["tex"].astype(float) / 255
        uv = m.d["uv"][m.faces]
        w = np.array([(1, 1, 1), (8, 1, 1), (1, 8, 1), (1, 1, 8), (1, 1, 0), (0, 1, 1), (1, 0, 1)], float)
        w /= w.sum(1, keepdims=True)
        q = np.clip((np.einsum("sk,fkc->fsc", w, uv) * t.shape[0]).astype(int), 0, t.shape[0] - 1)
        c = t[q[..., 1], q[..., 0]]
        brown = ((c[..., 0] > c[..., 2] * 1.25) & (c[..., 0] > 0.16) & (c[..., 0] < 0.85)).sum(1) >= 2
        a = p[m.faces]
        zone = ((a[..., 1] > 1.95) & (a[..., 1] < 4.36) & (a[..., 2] > -2.8) & (a[..., 2] < 1.6) & ~((a[..., 1] > 4.15) & (a[..., 2] < -2.05)) & ~((a[..., 1] < 2.45) & (a[..., 2] > 1.1)) & ~((a[..., 1] < 2.62) & (a[..., 2] < -1.4))).all(1)  # (not the folds of the legs, they only
        # look brown in the texture)
        return brown & zone & ~self.antlers[m.faces].any(1) & ~self.dangle[m.faces].all(1)

    def find_patches(self, baked, frames, skip=()):
        """The faces of the old tack that show, over all the poses: a corner or the middle of the face
        seen from outside, not edge-on."""
        m = self.st.m
        tri = L.Clash(m, baked, self.coat).tri
        F = np.nonzero(self.brown_faces() | self.tufts[m.faces].all(1))[0]
        seen, rag = np.zeros(len(F), bool), self.tufts[m.faces[F]].all(1)
        for _, f in frames:
            G0, P0 = (L.pose_points(m, f, *x) if f else x[0] for x in ((baked.rest, baked.W), (m.pos, m.W)))
            bv = [L.BVHTree.FromPolygons([L.Vector(q) for q in a.tolist()], t.tolist()) for a, t in ((G0, tri), (P0, m.faces))]
            c = P0[m.faces[F]]
            for k in np.nonzero(~seen)[0]:
                n = unit(np.cross(c[k, 1] - c[k, 0], c[k, 2] - c[k, 0]))
                mid = c[k].mean(0)
                for o in [mid] + [mid * 0.15 + v * 0.85 for v in c[k]]:
                    o = L.Vector((o + n * 0.002).tolist())
                    for yaw in range(0, 360, 15 if rag[k] else 30):
                        for pitch in (0, 10, 20, 40):
                            a, e = math.radians(yaw), math.radians(pitch)
                            d = L.Vector((math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)))
                            if d.dot(L.Vector(n.tolist())) > 0.25 and all(b.ray_cast(o, d, 8)[0] is None for b in bv):
                                seen[k] = True
                                break
                        if seen[k]:
                            break
                    if seen[k]:
                        break
        cl, out = L.Clash(m, baked, self.coat, skip=skip), []  # and the tack that stands over a piece of the set in some pose
        for _, f in frames:
            out += [m.faces[(m.faces == v).any(1)] for i, d, _, _, edge in cl.find(f) if d > 0.03 and not edge for v in set(cl.idx[i].tolist()) if self.tack[v]]
        out = {tuple(q) for x in out for q in x.tolist()}
        more = [k for k, q in enumerate(m.faces.tolist()) if tuple(q) in out and self.tack[q].all()]
        return np.union1d(F[seen], more).astype(int)

    def straps(self):
        """The two straps that hang from the old buckle on each side: a skin of their own shape in the girth's leather."""
        for sd in (-1, 1):
            on = self.dangle & ((self.st.m.pos[:, 0] - CX) * sd > 0)
            P0, F, b = self.skin_of(on, 0.014)
            self.st.solid(f"strapskin{sd}", P0, F, "hide", "strap", b, "Popreg", dens=0.6)
            self.st.pieces[-1].turned = np.ones(len(P0), bool)

    # ------------------------------------------------------------------------------------------------ saddle
    @staticmethod
    def flap_low(z):
        z = np.asarray(z, float)
        return 2.47 + 0.12 * np.abs((z - 0.05) / 0.9) ** 3 + 0.16 * smooth(0.45, 0.86, z) ** 2  # (its rear corner is cut round: the thigh swings under it)

    FLAP_Z = (-0.86, 0.86)
    CANTLE = 0.10, -9  # low and leaning forward: the capes of Straznik Lasu and Wladca Nocy hang at z 0.84 here in the gallop
    CANTLE_Z = 0.755

    def cantle(self):
        lean = math.tan(math.radians(self.CANTLE[1]))
        ph = np.radians(np.linspace(-75, 75, 11))
        co, si = np.cos(ph), np.sin(ph)
        y = 4.12 + self.CANTLE[0] * co ** 0.8
        cb = self.br(self.CANTLE_Z + 0.035 * co, np.degrees(ph) * 0.52, np.interp(np.abs(ph), (0.9, 1.31), (0.120, 0.100)))[0]
        ct = np.stack([CX + 0.58 * si, y, self.CANTLE_Z + 0.035 * co + (y - 3.95) * lean], -1)
        self.bow("cantle", cb, ct, unit(np.stack([0.5 * si, 0 * si - lean, co * 0.8 + 0.2], -1)), 0.030, 6.0)
        self.cantle_top, self.cantle_base = ct, cb

    def pommel(self):
        """A broad knob over the old orange one."""
        rows = [[V(CX + rx * math.cos(t), y, z + rz * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
                for y, z, rx, rz in ((3.72, -0.97, 0.47, 0.195), (3.90, -0.975, 0.42, 0.165), (4.14, -0.98, 0.40, 0.155), (4.24, -0.98, 0.43, 0.175), (4.33, -0.98, 0.35, 0.14))]
        #  (it goes with the old knob inside it, not with the wide average of the back: the withers push up in front of it in the trot)
        old = L.point_bind(self.st, V(CX, 4.0, -0.97), self.seat_old & (self.st.m.pos[:, 2] < -0.84), 60)
        self.st.grid("pommel", np.array(rows), "brassp", "pommel", old, "Siodlo", closed=True, uv="norm", inside=V(CX, 4.0, -0.99), caps=(None, V(CX, 4.37, -0.99)))

    SEAT_Z = -0.80, 0.66
    SEAT_Y = 4.00  # its crown under the rider

    def saddle(self):
        st, b = self.st, self.b_saddle
        for sd in (-1, 1):
            z = np.linspace(*self.FLAP_Z, 10)
            h = np.linspace(0, 1, 6)[:, None]
            lo = self.at_y(z, self.flap_low(z), sd)
            a1 = np.degrees(np.arctan2((lo[:, 0] - CX) * sd, lo[:, 1] - self.YC))
            a = a1[None] + (40 - a1[None]) * h
            P0, N = self.br(z[None], a * sd, 0.052 - 0.012 * h - 0.022 * smooth(-0.1, -0.5, z)[None] + 0.19 * smooth(0.10, 0.70, z)[None] * (1 - h) ** 0.45)
            x = (P0[..., 0] - CX) * sd  # it hangs straight, it does not curl in under the belly
            P0[..., 0] = CX + sd * (x + (np.maximum(x, 0.93 + 0.10 * smooth(0.25, 0.86, z)) - x) * smooth(82, 100, a))
            st.plate(f"flap{sd}", P0[:, ::sd], "hide", "flap%d" % sd, self.b_flap, "Siodlo", N[:, ::sd], thick=0.045, dens=1.5)
        self.apron()
        self.girth()
        self.straps()
        self.patches()
        self.cantle()
        self.pommel()
        u, q = np.linspace(-1, 1, 11), np.linspace(0, 1, 7)
        f = np.abs(u)
        z1 = self.SEAT_Z[1] + 0.06 * np.sqrt(1 - (0.9 * f) ** 2)
        z0 = self.SEAT_Z[0] + 0.10 * f ** 5
        z = z0[None] * (1 - q[:, None]) + z1[None] * q[:, None]
        crown = self.SEAT_Y + 0.10 * smooth(0.25, 0.0, q) + 0.12 * smooth(0.60, 1.0, q)
        down = 46 - 9 * smooth(0.22, 0.0, q)
        edge, _ = self.br(z, down[:, None] * np.sign(u)[None], 0.105 - 0.045 * smooth(0.0, -0.4, z))
        w = edge[..., 0] - CX
        xx = CX + w * np.sin(f * 1.35) / math.sin(1.35)
        rows = np.stack([xx, crown[:, None] - (crown[:, None] - edge[..., 1]) * f[None] ** 2.6, z], -1)
        N = L.grid_normals(rows, V(0, 1, 0))
        st.plate("seat", rows, "hide", "seat", b, "Siodlo", N, thick=0.05, sides="blr")
        ix = [(j, 0) for j in range(6, -1, -1)] + [(0, i) for i in (2, 5, 8)] + [(j, 10) for j in range(7)]
        path = np.array([rows[c] - N[c] * 0.012 for c in ix])
        st.tube("seatrim", path, self.SEAT_RIM, "hide", "seatrim", b, "Siodlo", sides=5)
        st.pieces[-1].turned = np.ones(len(path) * 5 + 2, bool)
        self.stirrups()

    GIRTH_Z, GIRTH_H = -0.80, 0.17

    def girth(self):
        """One closed band over the old belly strap, from flap to flap."""
        st = self.st
        a = np.concatenate([np.linspace(108, 141, 7), np.linspace(149, 211, 8), np.linspace(219, 252, 7)])
        s = (a + 180) % 360 - 180
        lo, hi = self.GIRTH_Z - self.GIRTH_H, self.GIRTH_Z + self.GIRTH_H
        rows, nn = [], []
        for z, o in ((lo, -0.05), (lo + 0.012, 0.045), (self.GIRTH_Z, 0.070), (hi - 0.012, 0.055), (hi, -0.05)):
            p, n = self.br(z, s, o)
            rows.append(p)
            nn.append(n)
        st.grid("girth", np.array(rows), "hide", "girth", L.surface_bind(st, self.barrel_skin, 5), "Popreg", uv="trap", dens=0.8)
        st.pieces[-1].tube_path = [L.vec(V(CX, self.YC, z)) for z in np.linspace(-1.3, -0.2, 9)]
        st.pieces[-1].turned = np.repeat([True, False, False, False, True], len(s))

    STIRRUP_OUT = {1: 0.06}  # the body stands to the right of the rider: this one stands off the shoulder

    def leather_path(self, sd, o, fw):
        """From the eye straight up in front of the shin, then in to the shoulder and under the small skirt."""
        z = o[2] - 0.05
        low, up = self.br(z, (55 if sd > 0 else 51) * sd, 0.085)[0], self.br(z + 0.02, 42 * sd, 0.030)[0]  # (the body stands to the right of the rider)
        c0 = o + V(0, 0.055, 0)
        c1 = V(c0[0] + 0.05 * sd, max(low[1] - 0.05, c0[1] + 0.2), z - 0.02)
        h = np.linspace(0, 1, 5)[:, None]
        return np.concatenate([(1 - h) ** 2 * c0 + 2 * h * (1 - h) * c1 + h ** 2 * low, [up]])


RIGID = B.RIGID + ("moon", "ring", "link", "bell", "leaf", "gem", "knob", "star", "wrap")
STIFF = ("cantle", "pommel", "seat", "cres")  # the saddle's tree and the breast moon keep their shape: their place is right by build


def fit(h, baked, frames, not_worn, rounds=6):
    """Lifts the gear off the coat in every pose, then finishes the leather that lies right on it."""
    F = [f for _, f in frames]
    h.start = baked.rest.copy()
    cl = L.Clash(h.st.m, baked, h.coat & ~h.thigh, not_worn + B.SOFT + h.CARRIED)
    keep = np.array([not baked.st.pieces[k].name.startswith(STIFF) for k in baked.piece[cl.tri[:, 0]]])
    cl.tri, cl.part, cl.edge = cl.tri[keep], cl.part[keep], cl.edge[keep]
    L.settle(cl, F, rounds=rounds, rigid=RIGID, most=0.17)
    q = h.st.m.pos
    h.snug(baked, F, "girth", 26, 0.06, h.coat & (q[:, 2] > -1.3) & (q[:, 2] < -0.3) & (q[:, 1] < 3.1))
    h.snug(baked, F, "apron", 26, 0.06, h.coat & (q[:, 2] > -1.8) & (q[:, 2] < -0.1) & (q[:, 1] > 2.4))
    h.snug(baked, F, "collar", 30, 0.07, h.coat & (q[:, 2] > -2.8) & (q[:, 2] < -0.9) & (q[:, 1] > 2.3))
    h.fitted(baked, frames)


VIEWS = dict(mid=(0.1, 3.35, -0.1), wide=8.9, player=(0, 4.4, 0.2), icon=7.6, icon_mid=(0.1, 3.35, -0.1), ride=(0.1, 3.9, -0.1), ride_wide=9.2,
             feet_at=(1.0, 3.3, -0.6), feet_wide=2.2,
             gaps=(("bok", 90, 4, (0, 3.1, -0.9), 2.8), ("3/4 przod", 50, 12, (0.4, 3.1, -1.4), 2.9),
                   ("drugi bok, 3/4 tyl", 235, 18, (-0.5, 3.2, 0.4), 3.8), ("z gory zza siodla", 160, 42, (0, 3.8, -0.2), 3.8)))


def run(make, styles, gear, title, old, variant, **cfg):
    """Build, fit in every pose, paint, export, boards. `make(variant)` gives the set."""
    a = argparse.ArgumentParser()
    a.add_argument("--variant", default=variant)
    a.add_argument("--out", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--prev", default="", help="GLB of the version before, for the before / after board")
    a.add_argument("--fast", action="store_true")
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import lew_board as LW
    LW.HIPS = 22  # Data/Mounts QUAD_RIDE
    LW.grey_tack = B.red_tack
    LW.setup(title=title, old=old, **{**VIEWS, **dict(style="horse", saddle=(0, 3.6, 0.2)), **cfg})
    MG.reset()
    h = make(a.variant)
    if a.only == "patches" and os.path.exists(h.PATCHES):  # (a set may keep a list of its own)
        os.remove(h.PATCHES)
    st = h.build()
    st.density = G.pack(st.pieces, L.ATLAS, 4, mode="guillotine")
    baked = L.Baked(st, gear)
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1), flush=True)
    if a.only == "tris":
        return None
    frames = LW.poses(h, a.out)
    if "raw" not in a.only.split(","):  # (raw: a look at the shapes without the fit)
        fit(h, baked, frames, cfg.get("not_worn", LW.NOT_WORN), 3 if a.fast else 6)
    if a.only == "patches":  # (run it on a build without the old list: it is deleted first)
        fc = h.find_patches(baked, frames, cfg.get("not_worn", ()))
        json.dump({"faces": fc.tolist()}, open(h.PATCHES, "w"))
        return print("patches", len(fc))
    info = dict(trojkaty=baked.total(), wierzcholki=0, czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1))
    if a.only == "measure":
        return LW.run(h, baked, None, a, frames, info)
    paths = L.texture(st, baked, styles(), a.out, a.variant, ao=8 if a.fast else 24)
    h.finish(paths)
    glb = os.path.join(a.out, f"{gear}.glb")  # the file name becomes the mesh name the game looks up
    tris, verts = baked.export(glb, paths)
    return LW.run(h, baked, paths, a, frames, dict(info, glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts))
