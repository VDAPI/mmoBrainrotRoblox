"""The base of the rich drake sets (mount_vaelgrath): the drake's shells, the saddle that swallows the brown one modelled into the
animal, girth and stirrups under this rider's feet, their weights, styles and the command line. Stirrups, bows, the seat's rim and
`skin_of` come from warg_baza.py / gryf_baza.py, small parts from lew_baza.py. A set subclasses `DrakeSet` and writes `signature`.

Facts every drake set must respect (model space of the mount, studs):
- **the drake has no wings** (Data/QuadRigs: "the wingless frost drake") and never flies in the game: there are no wing bones, no fly
  or glide pose; stand, trot and gallop are all of its poses;
- bright blue (#1F78B8) with white spikes everywhere: down the neck, along the whole back and tail (0.15-0.25 high), a few on each
  shoulder and haunch. Anything laid on the back or tail goes over the spikes (`tl`), or they come up through it;
- the body stands at x -0.03, the rider at x 0. It is slender: |x| 0.75 at the girth, 1.1 at the haunches;
- the rider (BROAD_RIDE): boots fill |x| 0.60-1.47, y 2.55-3.77, z -1.02..-0.03, knees reach z -0.8: armour of the shoulder ends at z -1.07;
- the old saddle (z -0.76..0.63, |x| 0.8) has a high lip in front and behind (y 3.92); the seat lies over both, the rider's thighs
  cross the front lip in the game itself;
- the tail (bones bone_22 at z 1.76, bone_23 at 2.58, Tail_0 at 3.23) falls away at 45 degrees, so its upper side faces the player's
  camera: **the best place of the whole animal for a signature**. Long capes cover the croup and the tail's root and end at z 2.5
  (zelazny_lord) and 2.95 (wladca_nocy); past z 2.7 nothing ever covers it. Their undersides, standing, at |x| 0 / 0.4 / 0.8:
  z 1.3: 4.57 / 3.64 / 3.68, z 1.5: 4.16 / 4.10 / 3.86, z 1.9: 3.47 / 3.72 / 3.33, z 2.1: 3.15 / 3.47 / 3.04 (the back itself: 3.45, 3.35, 3.2, 3.0);
- the stray bones bone_25..29 carry the spikes and the skin of the back; they hang on Root, not on the spine."""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import lay_bow_rim, lay_light_rim, lay_pads, lay_quilt, leather  # noqa: E402
from lew_baza import LionSet, lay_band, lay_holes  # noqa: E402
from gryf_baza import gold  # noqa: E402  (registers the slot goldp, too)
from warg_baza import WargSet, lay_grain  # noqa: E402

G, K, P, ZL, MG = L.G, L.K, L.P, L.ZL, L.MG
CX = -0.03  # the middle of the drake's body


def base_styles(hide="#231F20", hide_d="#161415", hide_l="#39312F", rub="#6E5F55", metal="#C08F2E", stitch="#8C7440"):
    """Styles of every piece of the base: a hide in three values and one metal. A set overrides what makes it its own
    (`cantle`, `pommel`, `flap1` / `flap-1`, `fender`, `stirrup`)."""
    st = {}
    st["cantle"] = gold(18, [], dict(where="top", offset=0.05, spacing=0.10), 4, 22, col=metal)
    st["pommel"] = gold(19, [], None, 1, 10, col=metal)
    st["stirrup"] = gold(20, [], None, 2, 14, col=metal)
    st["tread"] = gold(21, [], None, 1, 20, col="#4A3B22", sheen=None)
    st["seat"] = leather(hide, 1, layers=[lay_grain(k=0.14, col=rub), lay_pads()], rub=0.38, rub_col=rub)
    st["seatrim"] = leather(hide_d, 6, layers=[], stitch=False, rub=0.45, rub_col=rub)
    st["padded"] = leather(hide_l, 2, layers=[lay_quilt()], rub_col=rub)
    for sd in (-1, 1):
        st["flap%d" % sd] = leather(hide_l, 3, layers=[lay_grain(k=0.16, col=rub), L.lay_stitches((0.13,), seed=4, col=stitch), lay_light_rim(col=rub)], stitch=False, rub=0.30, rub_col=rub)
    st["strap"] = leather(hide_d, 4, rub=0.30, rub_col=rub)
    st["girth"] = leather(hide_d, 14, rub=0.25, rub_col=rub, stitch=False, layers=[lay_band()])
    st["stirrupstrap"] = leather(hide_l, 15, rub=0.45, rub_col=rub, stitch=False, layers=[L.lay_stitches((0.026,), ends=False, col=stitch, seed=8), lay_holes()])
    st["fender"] = leather(hide, 16, layers=[lay_grain(k=0.16, col=rub), L.lay_stitches((0.045,), col=stitch, seed=9), lay_light_rim(col=rub)], stitch=False, rub=0.35, rub_col=rub)
    st["bowrim"] = leather(hide_d, 7, layers=[lay_bow_rim(rub)], stitch=False, rub=0.0)
    st["nail"] = gold(22, [], None, 0, 3, sheen=None, col=metal)
    return st


class DrakeSet(WargSet):
    TREAD = V(1.055, 2.522, -0.565)  # under the middle of the rider's sole (+X side): the lion's, under this seat
    TOES = LionSet.TOES
    EYE = (0.235, 0.045, 0.56)
    YC = 2.72
    BARREL = 184
    HEAD = -0.08  # the middle of the head

    def __init__(self):
        st = self.st = L.Set("mount_vaelgrath")
        m = st.m
        p, gr = m.pos, m.vgroup
        x = p[:, 0] - CX
        lab = self.lab = L.components(m)
        main = self.main = lab == np.bincount(lab).argmax()
        clump = np.zeros(len(p), bool)  # the small blue spikes loose on the withers
        for k in np.unique(lab[~main]):
            s = lab == k
            if p[s, 1].min() > 3.5 and p[s, 2].max() < -0.65:
                clump |= s
        self.clump, self.hidden = clump, ~main & ~clump  # the old saddle, its girth and rings
        self.tail = main & ((p[:, 2] > 1.78) & (p[:, 1] > 1.9 - 0.9 * np.clip(p[:, 2] - 2.2, 0, 2)) & (np.abs(x) < 0.55))
        hang = np.isin(gr, ["head"]) & (p[:, 1] > 3.3)
        ring = lambda th, nv, nu: np.stack([np.broadcast_to(np.sin(th), (nv, nu)), np.broadcast_to(np.cos(th), (nv, nu)),  # noqa: E731
                                            np.zeros((nv, nu))], -1)

        def shell(mask, org, d, **kw):
            return L.Shell(m, L.face_mask(m, mask), org, d, **kw)
        # croup: rays fan back toward the tail
        nv, nu = 46, 72
        vv = np.linspace(0, 1, nv)
        th = np.radians(np.linspace(132, -132, nu))
        z0 = 0.62 + 0.55 * np.clip(vv / 0.62, 0, 1)
        al = np.tan(np.radians(42 * smooth(0.45, 1.0, vv)))
        org = np.stack([np.full((nv, nu), CX), np.full((nv, nu), 2.55), np.repeat(z0[:, None], nu, 1)], -1)
        self.croup = shell(main & ~self.tail, org, ring(th, nv, nu) + al[:, None, None] * V(0, 0, 1), grow=2, soft=1.4, tight=1.0)
        self.croup_skin = main & ~self.tail & (p[:, 2] > 0.35) & (p[:, 1] > 1.5)
        # barrel, all the way round, with the old saddle inside it
        nv, nu = 54, 74
        zz = np.linspace(-1.25, 1.30, nv)
        th = np.radians(np.linspace(self.BARREL, -self.BARREL, nu))
        org = np.stack([np.full((nv, nu), CX), np.full((nv, nu), self.YC), np.repeat(zz[:, None], nu, 1)], -1)
        self.barrel = shell(~self.tail & ~hang, org, ring(th, nv, nu), grow=2, soft=0.8, tight=1.0)
        self.barrel_skin = main & np.isin(gr, ["torso", "limb"]) & (p[:, 2] > -1.0) & (p[:, 2] < 1.3) & (p[:, 1] > 1.75)
        # the old saddle from above: the seat lies on it, over both its lips
        nv, nu = 46, 40
        zz, xx = np.linspace(-0.95, 0.85, nv), np.linspace(-0.85, 0.85, nu)
        org = np.stack([np.repeat(xx[None], nv, 0), np.full((nv, nu), 2.0), np.repeat(zz[:, None], nu, 1)], -1)
        self.top = shell(~hang, org, np.broadcast_to(V(0, 1, 0), (nv, nu, 3)), grow=1, soft=0.8, tight=1.0)
        # the sides, seen straight from the side
        self.sides = {}
        nv, nu = 50, 44
        yy, zz = np.linspace(1.7, 4.2, nv), np.linspace(-2.5, -0.3, nu)
        for sd in (-1, 1):
            org = np.stack([np.full((nv, nu), CX), np.repeat(yy[:, None], nu, 1), np.repeat(zz[None], nv, 0)], -1)
            self.sides[sd] = shell(main, org, np.broadcast_to(V(sd, 0, 0), (nv, nu, 3)), grow=2, soft=1.4, tight=1.0)
        self.shoulder_skin = main & np.isin(gr, ["limb", "torso", "head"]) & (p[:, 2] < -0.8) & (p[:, 2] > -2.2) & (p[:, 1] > 1.6) & (p[:, 1] < 3.7) & (np.abs(x) > 0.45)
        # the neck, all round, from the withers and the breast to behind the jaw
        self.NECK = V(CX, 2.90, -1.22), V(-0.06, 4.95, -1.90)
        a, b = self.NECK
        ax = unit(b - a)
        up = unit(V(0, 0, 1) - ax * ax[2])
        nv, nu = 50, 80
        s, f = np.linspace(0, 1, nv), np.radians(np.linspace(-190, 190, nu))
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.sin(f)[None, :, None] * V(1, 0, 0) + np.cos(f)[None, :, None] * up, (nv, nu, 3))
        self.neck = shell(main & (p[:, 2] < -0.7) & (p[:, 1] > 2.0), org, d, reach=1.6, grow=2, soft=1.0, tight=1.0)
        self.neck_skin = main & (gr == "head") & (p[:, 1] > 2.6) & (p[:, 1] < 4.9) & (p[:, 2] < -0.8)
        # chest from the front
        nv, nu = 40, 50
        yy, ps = np.linspace(1.85, 4.2, nv), np.radians(np.linspace(-95, 95, nu))
        org = np.stack([np.full((nv, nu), CX), np.repeat(yy[:, None], nu, 1), np.full((nv, nu), -1.30)], -1)
        d = np.stack([np.broadcast_to(np.sin(ps), (nv, nu)), np.zeros((nv, nu)), np.broadcast_to(-np.cos(ps), (nv, nu))], -1)
        self.chest = shell(main & (p[:, 2] < -0.9) & (p[:, 1] < 4.4), org, d, grow=2, soft=1.4, tight=1.0)
        self.chest_skin = main & (p[:, 2] < -1.3) & (p[:, 1] > 1.8) & (p[:, 1] < 4.2)
        # the face, from between the horns to the nose, from above
        nv, nu = 40, 40
        a, b = V(self.HEAD, 4.95, -1.95), V(self.HEAD, 4.60, -3.05)
        ax = unit(b - a)
        up = unit(V(0, 1, 0) - ax * ax[1])
        s, t = np.linspace(0, 1, nv), np.radians(np.linspace(-90, 90, nu))
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.sin(t)[None, :, None] * V(1, 0, 0) + np.cos(t)[None, :, None] * up, (nv, nu, 3))
        self.face = shell(main & (gr == "head") & (np.abs(p[:, 0] - self.HEAD) < 0.44) & (p[:, 2] < -1.8) & (p[:, 1] < 5.62), org, d, grow=1, soft=1.0, tight=1.0)
        # back and tail as one: s = studs along the spine from z 0.8, f = degrees round it from the top
        way = np.array([(CX, 2.72, 0.80), (CX, 2.72, 1.35), (CX, 2.62, 1.85), (-0.02, 2.24, 2.42), (-0.01, 1.84, 2.92), (0, 1.36, 3.42), (0, 0.84, 3.95)], float)
        seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
        self.TAIL = float(seg[-1])
        nv, nu = 70, 60
        s = np.linspace(0, self.TAIL, nv)
        o = np.stack([np.interp(s, seg, way[:, k]) for k in range(3)], -1)
        for _ in range(30):
            o[1:-1] = (o[:-2] + o[2:] + 2 * o[1:-1]) / 4
        ax = unit(np.gradient(o, axis=0))
        up = unit(V(0, 1, 0) - ax * ax[:, 1:2])
        f = np.radians(np.linspace(-150, 150, nu))
        d = np.sin(f)[None, :, None] * V(1, 0, 0) + np.cos(f)[None, :, None] * up[:, None]
        self.spine = shell(main & (p[:, 2] > 0.4), np.repeat(o[:, None], nu, 1), d, reach=1.4, grow=2, soft=1.4, tight=1.0)
        self.spine_way = o, ax, up
        self.back = main & (p[:, 2] > 0.7) & (np.abs(x) < 0.5) & (p[:, 1] > 3.05 - 0.98 * np.clip(p[:, 2] - 1.75, 0, 3))
        # what may not come out through the gear: the hide with its spikes (not the paws, the head and neck, the elbows that sweep past the girth)
        elbow = (p[:, 1] < 2.25) & (p[:, 2] < -0.4) & (p[:, 2] > -1.4)
        self.mane = main & (gr == "head") & (p[:, 1] > 3.3)
        self.pads = np.zeros(len(p), bool)
        self.coat = ~clump & (p[:, 1] > 0.62) & ~elbow & ~self.mane
        self.b_croup = L.surface_bind(st, self.croup_skin, 8)
        self.b_barrel = L.surface_bind(st, self.barrel_skin, 8)
        self.b_saddle = L.point_bind(st, V(CX, 3.45, 0.0), self.hidden & (p[:, 1] > 3.0), 200)
        self.b_flap = L.surface_bind(st, (self.barrel_skin & (gr == "torso") | self.hidden) & (p[:, 2] > -0.7) & (p[:, 2] < 0.9), 120)
        self.b_chest = L.surface_bind(st, self.chest_skin, 12)
        self.b_neck = L.surface_bind(st, self.neck_skin, 12)
        self.b_spine = L.surface_bind(st, self.back, 24)
        self.b_head = L.bone_bind(st, "Head_2")

    # ------------------------------------------------------------------------------------------------ surfaces
    # (cr, br, sh, at_y are the warg's: the shells above keep its ranges)
    def cr(self, v, t, off=0.0):
        """Croup: v 0 behind the saddle .. 1 over the tail; t -1 .. 0 the back .. 1 down the thigh."""
        return WargSet.cr(self, v, t, off)

    def tp(self, x, z, off=0.0):
        """The saddle and the back seen from above."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        v, u = (z + 0.95) / 1.80, (x + 0.85) / 1.70
        return self.top.at(v, u, off), self.top.n(v, u)

    def nk(self, s, f, off=0.0):
        """Round the neck: s 0 at its root .. 1 behind the jaw, f = 0 the nape .. 180 the throat, + to +X."""
        s, f = np.broadcast_arrays(np.asarray(s, float), np.asarray(f, float))
        return self.neck.at(s, (f + 190) / 380, off), self.neck.n(s, (f + 190) / 380)

    def ch(self, y, a, off=0.0):
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        return self.chest.at((y - 1.85) / 2.35, (a + 95) / 190, off), self.chest.n((y - 1.85) / 2.35, (a + 95) / 190)

    def fc(self, s, t, off=0.0):
        """The face: s 0 between the horns .. 1 the nose, t = degrees from the ridge, + to +X."""
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        return self.face.at(s, (t + 90) / 180, off), self.face.n(s, (t + 90) / 180)

    def tl(self, s, f, off=0.0):
        """Back and tail, over the spikes: s = studs from z 0.8 along the spine (`TAIL` = the end), f = degrees from the top, + to +X."""
        s, f = np.broadcast_arrays(np.asarray(s, float), np.asarray(f, float))
        return self.spine.at(s / self.TAIL, (f + 150) / 300, off), self.spine.n(s / self.TAIL, (f + 150) / 300)

    def along(self, s):
        """The spine at s: (its middle, direction to the tail's tip, up)."""
        i = np.clip(s / self.TAIL, 0, 1) * (len(self.spine_way[0]) - 1)
        return tuple(np.array([np.interp(i, np.arange(len(a)), a[:, k]) for k in range(3)]) for a in self.spine_way)

    def limb(self, sd, front):
        """The shin and what lies round it: a shell (v 0 the ankle .. 1 the knee, u 0 forward) and its skin."""
        m, p = self.st.m, self.st.m.pos
        side = ("Right" if sd > 0 else "Left") + "_Limb_"  # (the drake stands in a stride: each leg has its own place)
        if front:
            lo, hi = m.bpos(f"0_{side}2"), m.bpos(f"0_{side}1")
        else:
            lo, hi = m.bpos(f"1_{side}3"), m.bpos(f"1_{side}2")
        a, b = lo + (hi - lo) * 0.05, lo + (hi - lo) * (0.72 if front else 0.88)
        mask = (np.sign(p[:, 0]) == sd) & (p[:, 1] < 1.9) & ((p[:, 2] < 0) == front) & ~self.tail & self.main
        nv, nu = 24, 32
        s, t = np.linspace(0, 1, nv), np.linspace(0, 2 * math.pi, nu)
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.stack([np.sin(t), 0 * t, -np.cos(t)], -1), (nv, nu, 3))
        return L.Shell(m, L.face_mask(m, mask), org, d, reach=0.7, soft=1.4, grow=2, tight=1.0), mask & (p[:, 1] > 0.4)

    # ------------------------------------------------------------------------------------------------ saddle
    FLAP_Z = (-0.80, 0.70)
    CANTLE = 0.26, 8  # its rise over 3.80, degrees it leans back
    POMMEL = 0.16
    SEAT_RIM = 0.032

    @staticmethod
    def flap_low(z):
        """The lower edge of the flaps (height): deep only over the drake's own girth; in a gallop the thighs come up to y 2.9 behind z 0.05 and the
        elbows to y 2.6 in front (one spike of theirs shows for a frame or two, behind the boot); cut higher in front it bares the old girth."""
        return np.interp(z, (-0.80, -0.62, -0.47, -0.31, -0.12, 0.06, 0.24, 0.45, 0.70), (2.80, 2.60, 2.48, 2.43, 2.52, 2.74, 2.92, 3.01, 3.07))

    def flaps(self):
        for sd in (-1, 1):
            z = np.linspace(*self.FLAP_Z, 10)
            h = np.linspace(0, 1, 6)[:, None]
            lo = self.at_y(z, self.flap_low(z), sd)
            a1 = np.degrees(np.arctan2((lo[:, 0] - CX) * sd, lo[:, 1] - self.YC))
            up = 33 + 10 * smooth(-0.55, -0.80, z)
            a = a1[None] + (up[None] - a1[None]) * h
            P0, N = self.br(z[None], a * sd, 0.040 - 0.024 * h - 0.03 * smooth(0.8, 1.0, h))
            hang = np.interp(z, (-0.8, -0.5, -0.2, 0.05, 0.3, 0.7), (0.84, 0.87, 0.85, 0.92, 0.99, 1.03))  # clear of the thigh that comes forward in a gallop
            x = (P0[..., 0] - CX) * sd
            P0[..., 0] = CX + sd * (x + (np.maximum(x, hang) - x) * smooth(48, 80, a))
            self.st.plate(f"flap{sd}", P0[:, ::sd], "hide", "flap%d" % sd, self.b_flap, "Siodlo", N[:, ::sd], thick=0.045, dens=1.4)

    def cantle(self):
        lean = math.tan(math.radians(self.CANTLE[1]))
        ph = np.radians(np.linspace(-78, 78, 11))
        co, si = np.cos(ph), np.sin(ph)
        y = 3.62 + 0.20 * co ** 0.5 + self.CANTLE[0] * co ** 0.8
        cb = self.br(0.68 + 0.07 * co, np.degrees(ph) * 0.70, 0.02 - 0.06 * co ** 4)[0]
        ct = np.stack([0.66 * si, y, 0.60 + 0.06 * co + (y - 3.3) * lean], -1)
        self.bow("cantle", cb, ct, unit(np.stack([si, 0 * si - lean, co * 0.8], -1)), 0.045, 6.0)
        self.cantle_top, self.cantle_base = ct, cb

    def pommel(self):
        """Low, close round the front lip of the old saddle: the thighs and the belly of the rider need the room."""
        ph = np.radians(np.linspace(-78, 78, 11))
        co, si = np.cos(ph), np.sin(ph)
        pb = self.br(-0.84 - 0.03 * co + 0.07 * np.abs(si) ** 4, np.degrees(ph) * 0.62, 0.02)[0]
        y = 3.58 + 0.26 * co ** 0.5 + self.POMMEL * co ** 0.8
        pt = np.stack([0.58 * si, y, -0.80 - 0.05 * co + 0.07 * np.abs(si) ** 4], -1)
        self.bow("pommel", pb, pt, unit(np.stack([si * 0.8, 0 * si, -co], -1)), 0.040, -5.0)
        self.pommel_top = pt

    def saddle(self):
        st, b = self.st, self.b_saddle
        self.flaps()
        self.girth()
        self.cantle()
        self.pommel()
        z = np.array([-0.84, -0.71, -0.50, -0.22, 0.08, 0.36, 0.58, 0.68])
        u = np.linspace(-1, 1, 11)
        w = np.interp(z, (-0.8, -0.3, 0.1, 0.7), (0.60, 0.72, 0.74, 0.66))[:, None]
        rows, N = self.tp(w * np.sin(u * 1.25)[None] / math.sin(1.25), z[:, None], 0.058)
        for a, c in ((0, 1), (-1, -2)):  # past either lip it runs on level under the bow, not down the lip
            rows[a, :, 1] = np.maximum(rows[a, :, 1], rows[c, :, 1] - 0.03)
        N = L.grid_normals(rows, V(0, 1, 0))
        st.plate("seat", rows, "hide", "seat", b, "Siodlo", N, thick=0.06, sides="blr")
        ix = [(j, 0) for j in range(7, -1, -1)] + [(0, i) for i in (2, 5, 8)] + [(j, 10) for j in range(8)]
        path = np.array([rows[c] - N[c] * 0.012 for c in ix])
        st.tube("seatrim", path, self.SEAT_RIM, "hide", "seatrim", b, "Siodlo", sides=5)
        st.pieces[-1].turned = np.ones(len(path) * 5 + 2, bool)
        self.stirrups()

    GIRTH_Z, GIRTH_H = -0.33, 0.20

    def girth(self):
        """One closed band over the drake's own strap and its rings, from flap to flap round the belly."""
        st = self.st
        a = np.concatenate([[88], np.linspace(100, 140, 7), np.linspace(149, 211, 8), np.linspace(220, 260, 7), [272]])
        s = (a + 180) % 360 - 180
        rows, nn = [], []
        for dz, o in ((-1.0, -0.03), (-0.93, 0.050), (0, 0.062), (0.93, 0.048), (1.0, -0.03)):
            p, n = self.br(self.GIRTH_Z + dz * self.GIRTH_H, s, o)
            rows.append(p)
            nn.append(n)
        rows, nn = np.array(rows), np.array(nn)
        st.grid("girth", rows, "hide", "girth", L.surface_bind(st, self.barrel_skin & (st.m.vgroup == "torso") | self.hidden & (st.m.pos[:, 1] < 2.8), 40), "Popreg", uv="trap", dens=0.8)
        st.pieces[-1].tube_path = [L.vec(V(CX, self.YC, z)) for z in np.linspace(-0.9, 0.3, 9)]
        st.pieces[-1].turned = np.repeat([True, False, False, False, True], len(s))
        for sd in (-1, 1):
            i = min((k for k in range(len(a)) if s[k] * sd > 0), key=lambda k: abs(rows[2, k, 1] - 2.13))
            self.buckle(f"girthb{sd}", rows[2, i] + nn[2, i] * 0.03, nn[2, i], V(0, 1, 0), 0.22, L.point_bind(st, rows[2, i], self.barrel_skin, 12), "Popreg")

    REIN = dict(bit=(4.42, -2.52), way=((0.84, 88), (0.66, 72), (0.46, 58), (0.30, 44)), half=0.030, end=(0.13, 0.03))

    def reins(self):
        """From a ring on each cheek (behind the corner of the mouth, well under the eye) back along the neck to the pommel, under the rider's hands: head,
        neck and saddle each move their own part, so they stretch evenly and never leave either end. `REIN`: the ring's place on the cheek
        (y, z), the way over the neck (s, f), half the strap's width, the knot on the pommel (|x|, over its top)."""
        st, r = self.st, self.REIN
        head = L.BVHTree.FromPolygons([L.Vector(q) for q in st.m.pos.tolist()], L.face_mask(st.m, self.main).tolist())
        for sd in (-1, 1):
            y0, z0 = r["bit"]
            hit = head.ray_cast(L.Vector((self.HEAD + sd * 1.2, y0, z0)), L.Vector((-sd, 0, 0)))
            n0 = unit(V(sd, 0, 0) + 0.5 * np.array(hit[1]) * (np.array(hit[1])[0] * sd > 0))
            p0 = np.array(hit[0]) + n0 * 0.012
            u = unit(V(0, 1, 0) - n0 * n0[1])
            x = np.cross(u, n0)
            c = p0
            rows = [[c + (x * math.cos(a) + u * math.sin(a)) * q + n0 * h for a in np.linspace(0, 2 * math.pi, 9)[:-1]] for q, h in ((0.100, -0.005), (0.088, 0.024), (0.060, 0.024), (0.050, -0.005))]
            st.grid(f"ringbit{sd}", np.array(rows), "nail", "nail", self.b_head, "Wodze", closed=True, uv="norm", inside=c - n0 * 0.5, share="ringbit", dens=1.1)
            way = [c - unit(V(0, 0.2, -1)) * 0.075 + n0 * 0.02] + [self.nk(s, f * sd, 0.045)[0] for s, f in r["way"]]
            top = self.pommel_top[5]
            way.append(V(r["end"][0] * sd, top[1] + r["end"][1], top[2] - 0.02))
            way = np.array(way)
            t = np.linspace(0, 1, len(way))
            q = np.linspace(0, 1, 11)
            path = np.stack([np.interp(q, t, way[:, k]) for k in range(3)], -1)
            for _ in range(2):
                path[1:-1] = (path[:-2] + path[2:] + 2 * path[1:-1]) / 4
            d = unit(np.gradient(path, axis=0))
            out = unit(np.stack([np.full(11, sd * 1.0), np.full(11, 0.25), np.zeros(11)], -1))
            y = unit(np.cross(d, out))
            o = np.cross(y, d)
            o = o * np.sign((o * out).sum(1))[:, None]
            w = r["half"]
            rows = np.array([[path[i] + y[i] * w * a + o[i] * 0.012 * b for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))] for i in range(11)])

            def bind(pos, path=path, q=q):
                j = q[np.linalg.norm(np.asarray(pos)[:, None] - path[None], axis=2).argmin(1)]
                h, e = smooth(0.30, 0.0, j)[:, None], smooth(0.62, 1.0, j)[:, None]
                return self.b_head(pos) * h + self.b_saddle(pos) * e + self.b_neck(pos) * (1 - h - e)
            g = st.grid(f"rein{sd}", rows, "hide", "strap", bind, "Wodze", closed=True, uv="norm", share="rein", inside=path.mean(0), caps=(path[0], path[-1]), dens=1.2)
            g.tube_path = [L.vec(k) for k in path]

    def build(self):
        self.signature()
        self.saddle()
        self.reins()
        return self.st


RIGID = ("buckle", "tread", "wall", "eye", "sleeve", "boss", "disc", "lame", "blade", "socket", "ring", "gem", "scute")
SOFT = ("Popreg",)
FIRM = ("cantle", "pommel", "torc", "blade", "socket")


def fit(h, baked, frames, not_worn, rounds=6):
    """Lifts the gear off the hide in every pose, then finishes the girth."""
    h.start = baked.rest.copy()  # (what hangs on another piece finds its place by it: smok_szron `follow`)
    F = [f for _, f in frames]
    cl = L.Clash(h.st.m, baked, h.coat | h.clump, not_worn + SOFT)
    # (the bows of the saddle and what hangs clear keep their drawn shape: the spikes beside them are the drake's own)
    keep = np.array([not p.name.startswith(FIRM + getattr(h, "FIRM", ())) for p in h.st.pieces])[baked.piece[cl.tri[:, 0]]]
    cl.tri, cl.part, cl.edge = cl.tri[keep], cl.part[keep], cl.edge[keep]
    L.settle(cl, F, rounds=rounds, rigid=RIGID, most=0.08)
    q = h.st.m.pos
    h.snug(baked, F, "girth", 20, 0.06, h.coat & (h.st.m.vgroup == "torso") & (q[:, 2] > -0.9) & (q[:, 2] < 0.2) & (q[:, 1] < 2.9))
    h.fitted(baked, frames)


def old_tack(h, baked, frames):
    """The brown saddle and girth modelled into the drake, in % of their points that a camera at or above level sees."""
    import lux_board as LB
    tri = L.Clash(h.st.m, baked, h.coat).tri
    return {tag: LB.old_stirrups(h, baked, L.pose_points(h.st.m, f, baked.rest, baked.W) if f else baked.rest, tri, f)
            for tag, f in frames if tag in ("stanie", "klus0", "klus3", "galop0", "galop3", "galop5", "galop7")}


VIEWS = dict(quick=((38, 14, (0, 3.0, 0.3), 7.6, None), (90, 5, (0, 3.0, 0.5), 8.0, None), (150, 26, (0, 2.9, 0.6), 7.4, None),
                   (180, 35, (0, 2.4, 1.6), 5.4, None), (180, 35, (0, 3.4, 0.8), 7.2, "tropiciel"), (165, 35, (0, 3.4, 0.8), 7.2, "zelazny_lord")),
             mid=(0.0, 2.95, 0.45), wide=8.4, ride=(0, 3.4, 0.4), ride_wide=8.4, player=(0, 4.1, 0.6), icon=7.6, icon_mid=(0.0, 3.0, 0.2), feet_at=(1.0, 2.95, -0.5), feet_wide=2.2,
             gaps=(("bok", 90, 4, (0, 2.9, -0.8), 2.6), ("3/4 przod", 50, 12, (0.4, 2.9, -1.2), 2.8),
                   ("drugi bok, 3/4 tyl", 235, 18, (-0.5, 3.0, 0.5), 3.8), ("z gory zza siodla", 160, 42, (0, 3.3, 0.6), 3.8)))


def run(make, styles, gear, title, old, variant, **cfg):
    """Build, fit in every pose, paint, export, boards. `make(variant)` gives the set. `--only raw,...` = no fit;
    `--only quick` = one fast look (cfg `quick`: shots of the lion's `views`)."""
    a = argparse.ArgumentParser()
    a.add_argument("--variant", default=variant)
    a.add_argument("--out", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--prev", default="", help="GLB of the version before, for the before / after board")
    a.add_argument("--fast", action="store_true")
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import lew_board as B
    B.HIPS = 30  # Data/Mounts BROAD_RIDE
    B.grey_tack = old_tack
    B.setup(title=title, old=old, **{**VIEWS, **dict(style="lion", saddle=(0, 3.35, 0.3)), **cfg})
    MG.reset()
    h = make(a.variant)
    st = h.build()
    st.density = G.pack(st.pieces, L.ATLAS, 4, mode="guillotine")
    baked = L.Baked(st, gear)
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1), flush=True)
    if a.only == "tris":
        return None
    frames = B.poses(h, a.out)
    if "raw" not in a.only.split(","):
        fit(h, baked, frames, cfg.get("not_worn", B.NOT_WORN), 3 if a.fast else 6)
    info = dict(trojkaty=baked.total(), wierzcholki=0, czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1))
    if a.only == "measure":
        return B.run(h, baked, None, a, frames, info)
    paths = L.texture(st, baked, styles(), a.out, a.variant, ao=8 if a.fast else 24)
    h.finish(paths)
    glb = os.path.join(a.out, f"{gear}.glb")  # the file name becomes the mesh name the game looks up
    tris, verts = baked.export(glb, paths)
    return B.run(h, baked, paths, a, frames, dict(info, glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts))
