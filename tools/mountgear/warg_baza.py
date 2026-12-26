"""The base of the rich warg sets (mount_grimrok): the warg's shells, the leather that hides the red harness modelled into the
animal, the saddle, girth and stirrups under this rider's feet, their weights, styles and the command line. Stirrups, buckles
and discs come from lew_baza.py. A set subclasses `WargSet` and writes `signature`.

Facts every warg set must respect (model space of the mount, studs):
- the body stands at x -0.02, the rider at x 0, low: his seat is 3.15 + 0.75, his thighs lie on the back (y 3.3 and up);
- his feet hang close to the body (hips 22 degrees apart, Data/Mounts QUAD_RIDE): boots fill |x| 0.40-1.25, y 2.31-3.8, z -1.0..0.
  The flank there is |x| 0.80-0.90 wide, so the inner half of each boot is inside the animal in the game itself; only the
  outer half of a stirrup can show, and armour of the shoulder ends at z -1.04;
- the red harness is part of the body's own mesh: a collar (a ring round the neck, tilted), a plate on each shoulder, bands over
  the back from z -1.0 to 1.25 down to y 2.35, a strap round the belly at z -0.33. `WargSet.red` marks it, `hidden` = all of it with its
  studs: `check` counts how much still shows. The big grey spikes of the withers (z -1.2..-0.7) are the animal's own; the one at z -0.3
  (y 3.94) is swallowed by the pommel;
- a rider's cape covers |x| < 1.35 down to y 2.8 behind the saddle: what shows from the player's camera stands past |x| 1.4.
  Under it nothing may stand higher over the croup than about 0.2 (`check`: peleryny);
- the tail starts at z 1.75 and lifts in the gallop."""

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
from gryf_baza import GriffinSet  # noqa: E402  (a skin of the animal's own shape)

G, K, P, ZL, MG = L.G, L.K, L.P, L.ZL, L.MG
CX = -0.02  # the middle of the warg's body
LEATHER, LEATHER_D, LEATHER_L = "#4A3628", "#2A1D15", "#6B4E37"
YAW = 27  # how far the rider's feet turn out


def lay_grain(size=0.036, seed=1, k=0.20, col="#7E6044", tall=None):
    """The grain of thick leather: small uneven pebbles with dark creases between them, a few of them rubbed pale, and nothing
    wider than that (soft clouds on a big hide read as smears). tall(cv.U) = how much longer the piece is there than its canvas."""
    def f(cv):
        r = np.random.default_rng(seed + 700)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.11), r)
        wob = 0.35 * P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), r)
        x, y = cv.su / size + wob, cv.sv * (1 if tall is None else tall(cv.U)) / (size * 0.8) - wob
        gx, gy = np.floor(x), np.floor(y)
        a = np.full(cv.img.shape[:2], 9.0)
        b, tone = a.copy(), 0 * a
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                p, q = gx + i, gy + j
                h = lambda m: np.modf(np.abs(np.sin(p * 127.1 + q * 311.7 + m * 74.7 + seed) * 43758.5))[0]  # noqa: B023,E731
                d = np.hypot(x - p - 0.5 - 0.7 * (h(1) - 0.5), y - q - 0.5 - 0.7 * (h(2) - 0.5))
                near = d < a
                b = np.where(near, a, np.minimum(b, d))
                tone = np.where(near, h(3), tone)
                a = np.minimum(a, d)
        crease = smooth(0.24, 0.04, b - a)
        cv.mul((1 + 0.10 * (tone - 0.5)) * (1 - k * crease))
        cv.img = L.mix(cv.img, col, 0.16 * smooth(0.72, 1.0, tone) * (1 - crease) * np.clip(0.6 + n, 0, 1))
        cv.hgt = cv.hgt + 0.16 * (1 - crease)
    return f


def tall_collar(u):
    """The collar is widest on the withers (the middle of its canvas): 1.0 of a stud there, 0.6 on the chest."""
    return 0.8 + 0.7 * np.exp(-((u - 0.5) / 0.20) ** 2)


def lay_panel(front, box=(0.225, 0.425, 0.13, 0.76), col="#33241A", rub="#7E5C3E"):
    """The panel sewn on the flap under the rider's calf: a second leather, turned in all round and held by two rows of stitches, its
    middle rubbed pale by the boot. box as in `lay_tooled`: x from the middle (+ forward), y from the bottom, fractions of the flap."""
    def f(cv):
        r = np.random.default_rng(67)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.09), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.022), r)
        cx, cy = (box[0] + box[1]) / 2 * cv.W * front, (box[2] + box[3]) / 2 * cv.H
        hx, hy, c = (box[1] - box[0]) / 2 * cv.W, (box[3] - box[2]) / 2 * cv.H, 0.07
        u, v = np.abs(cv.su - cx) - hx + c, np.abs(cv.sv - cy) - hy + c
        d = c - np.hypot(np.clip(u, 0, None), np.clip(v, 0, None)) - np.minimum(np.maximum(u, v), 0)  # > 0 inside
        k = smooth(-0.004, 0.006, d)
        cv.mul(1 - 0.55 * np.exp(-((d + 0.014) / 0.014) ** 2))
        lum = cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean()))
        m = k[..., None]
        cv.img = cv.img * (1 - m) + P.hexf(col)[None, None] * lum ** 0.6 * m
        worn = np.exp(-((cv.su - cx) / (hx * 0.62)) ** 2 - ((cv.sv - cy) / (hy * 0.62)) ** 2) * np.clip(0.75 + 0.35 * n + 0.25 * q, 0, 1)
        cv.img = L.mix(cv.img, rub, k * worn * 0.62)
        cv.img = L.mix(cv.img, "#8E6C4A", np.exp(-((d - 0.012) / 0.010) ** 2) * np.clip(0.55 + 0.5 * n, 0, 1) * 0.8)
        along = np.where(u > v, cv.sv, cv.su)
        on = np.modf(along / 0.05 + 50)[0] > 0.36
        for o in (0.036, 0.066):
            g = np.exp(-((d - o) / 0.007) ** 2)
            cv.mul(1 - 0.35 * g)
            cv.img = L.mix(cv.img, "#B89A6A", g * on * 0.9)
            cv.hgt = cv.hgt + 0.7 * g * on - 0.3 * g
        cv.hgt = cv.hgt + 0.9 * k
    return f


def lay_seat_rim(col="#9A7650"):
    """The leather rolled round the edge of the seat: its crown rubbed pale, a sewn seam where it meets the seat."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(29))
        up = np.exp(-(np.sin((cv.U - 0.12) * math.pi) / 0.45) ** 2)
        cv.img = L.mix(cv.img, col, up * np.clip(0.55 + 0.5 * n, 0.1, 0.85))
        g = np.modf(cv.sv / 0.055 + 50)[0]
        cv.mul(1 - 0.18 * np.exp(-((g - 0.5) / 0.10) ** 2))
        cv.hgt = cv.hgt + 0.3 * np.abs(g - 0.5)
    return f


def base_styles():
    """Styles of every piece of the base in dark leather and iron; a set overrides what makes it its own."""
    st = {}
    iron = lambda s, c: dict(kind="brass", col=c, patina=0.45, layers=[L.lay_dents(3, s, (0.04, 0.09), 0.2), L.lay_edge_wear("#9A9C9E", 0.5, 0.012, s)])  # noqa: E731
    for k, s in (("cantle", 18), ("pommel", 19), ("stirrup", 20)):
        st[k] = iron(s, "#4A4C50")
    st["tread"] = iron(21, "#3A3C40")
    st["nail"] = iron(22, "#5C5E60")
    st["seat"] = leather(LEATHER, 1, layers=[lay_pads()], rub=0.40, rub_col="#8A6A4A")
    st["padded"] = leather(LEATHER, 2, layers=[lay_quilt()], rub_col="#8A6A4A")
    for sd in (-1, 1):
        st["flap%d" % sd] = leather(LEATHER, 3, layers=[lay_grain(seed=4), L.lay_stitches((0.15,), seed=4), lay_panel(-sd), lay_light_rim(col="#8A6A4A")], stitch=False, rub=0.30)
    st["seatrim"] = leather(LEATHER_D, 6, layers=[lay_seat_rim()], stitch=False, rub=0.0)
    st["strap"] = leather(LEATHER_D, 4, rub=0.30)
    st["girth"] = leather("#33241A", 14, rub=0.25, stitch=False, layers=[lay_band()])
    st["stirrupstrap"] = leather(LEATHER_L, 15, rub=0.45, rub_col="#A67C50", stitch=False, layers=[L.lay_stitches((0.026,), ends=False, col="#C9B48A", seed=8), lay_holes()])
    st["fender"] = leather(LEATHER, 16, layers=[L.lay_stitches((0.045,), col="#A8906A", seed=9), lay_light_rim(col="#8A6A4A")], stitch=False, rub=0.35)
    st["apron"] = leather("#3A2A1F", 18, rub=0.35, rub_col="#7E6044", stitch=False, layers=[lay_grain(seed=11), L.lay_stitches((0.085,), col="#A8906A", seed=11)])
    st["collar"] = leather("#33241A", 17, rub=0.35, rub_col="#7E6044", stitch=False, layers=[lay_grain(0.042, 10, tall=tall_collar), L.lay_stitches((0.06, 0.09), col="#A8906A", seed=10)])
    st["bowrim"] = leather(LEATHER_D, 7, layers=[lay_bow_rim()], stitch=False, rub=0.0)
    return st


class WargSet(LionSet):
    skin_of = GriffinSet.skin_of
    TREAD = V(0.855, 2.300, -0.545)  # under the middle of the rider's sole (+X side); its top must stay under y 2.306
    TOES = unit(V(math.sin(math.radians(YAW)), 0, -math.cos(math.radians(YAW))))
    BARREL = 184
    YC = 2.85
    YOKE = V(CX, 3.12, -1.6), unit(V(0, 0.55, -0.835)), unit(V(0, 0.835, 0.55))  # the collar's ring: its middle, axis (to the head), up

    def __init__(self):
        from scipy.spatial import cKDTree
        st = self.st = L.Set("mount_grimrok")
        m = st.m
        p, gr = m.pos, m.vgroup
        x = p[:, 0] - CX
        lab = self.lab = L.components(m)
        main = self.main = lab == np.bincount(lab).argmax()
        t = m.d["tex"].astype(float) / 255
        uv = np.clip((m.d["uv"] * 128).astype(int), 0, 127)
        self.colour = c = t[uv[:, 1], uv[:, 0]]
        red = (c[:, 0] > c[:, 1] * 1.6) & (c[:, 0] > 0.28)
        near = cKDTree(p[red]).query(p, k=6)[0][:, -1]  # (lone reddish specks of the coat do not count)
        self.red = red & (near < 0.22) & (p[:, 1] > 1.75) & (p[:, 2] < 1.3) & (p[:, 2] > -2.4)  # (not the tongue and the eyes)
        dist = cKDTree(p[self.red]).query(p)[0]
        stud, spike = np.zeros(len(p), bool), np.zeros(len(p), bool)
        for k in np.unique(lab[~main]):
            s = lab == k
            if np.ptp(p[s], 0).max() < 0.24 and np.median(dist[s]) < 0.12 and p[s, 2].min() > -2.2 and np.abs(x[s]).min() > 0.3:
                stud |= s
            else:
                spike |= s
        # (the two flat pieces of the belly strap's ends count as harness)
        strap = ~main & (p[:, 1] < 3.4) & (p[:, 2] > -0.7) & (p[:, 2] < 0.3)
        self.stud, self.spike = (stud | strap) & ((p[:, 1] < 3.95) | (p[:, 2] > -1.3)), spike & ~strap
        self.hidden = self.red | self.stud
        self.tail = main & ((gr == "tail") | (p[:, 2] > 1.80) & (p[:, 1] > 2.7))
        hair = main & (gr == "head") & (p[:, 2] < -1.65) & (p[:, 1] > 2.45) & ~self.hidden  # the ruff: hair over a collar is hair
        self.mane = self.spike & (p[:, 2] < 0.3) | hair
        body = ~self.tail & ~self.spike
        ring = lambda th, nv, nu: np.stack([np.broadcast_to(np.sin(th), (nv, nu)), np.broadcast_to(np.cos(th), (nv, nu)),  # noqa: E731
                                            np.zeros((nv, nu))], -1)

        def shell(mask, org, d, **kw):
            return L.Shell(m, L.face_mask(m, mask), org, d, **kw)
        # croup: rays fan back toward the tail
        nv, nu = 46, 72
        vv = np.linspace(0, 1, nv)
        th = np.radians(np.linspace(132, -132, nu))
        z0 = 0.82 + 0.55 * np.clip(vv / 0.62, 0, 1)
        al = np.tan(np.radians(42 * smooth(0.45, 1.0, vv)))
        org = np.stack([np.full((nv, nu), CX), np.full((nv, nu), 2.62), np.repeat(z0[:, None], nu, 1)], -1)
        self.croup = shell(body, org, ring(th, nv, nu) + al[:, None, None] * V(0, 0, 1), soft=1.6)
        self.croup_skin = main & body & (p[:, 2] > 0.45) & (p[:, 1] > 1.6)
        self.croup_top = main & body & (p[:, 2] > 0.8) & (p[:, 1] > 2.9)
        # barrel, all the way round
        nv, nu = 54, 74
        zz = np.linspace(-1.25, 1.30, nv)
        th = np.radians(np.linspace(self.BARREL, -self.BARREL, nu))
        org = np.stack([np.full((nv, nu), CX), np.full((nv, nu), self.YC), np.repeat(zz[:, None], nu, 1)], -1)
        self.barrel = shell(body, org, ring(th, nv, nu), grow=2, soft=0.8, tight=1.0)  # (close over the red panels: their steps are 0.1 high)
        self.barrel_skin = main & np.isin(gr, ["torso", "limb"]) & (p[:, 2] > -1.0) & (p[:, 2] < 1.3) & (p[:, 1] > 1.75)
        # the sides, seen straight from the side
        self.sides = {}
        nv, nu = 50, 44
        yy, zz = np.linspace(1.7, 4.2, nv), np.linspace(-2.5, -0.3, nu)
        for sd in (-1, 1):
            org = np.stack([np.full((nv, nu), CX), np.repeat(yy[:, None], nu, 1), np.repeat(zz[None], nv, 0)], -1)
            self.sides[sd] = shell(body, org, np.broadcast_to(V(sd, 0, 0), (nv, nu, 3)), soft=1.4)
        self.shoulder_skin = main & np.isin(gr, ["limb", "torso", "head"]) & (p[:, 2] < -0.8) & (p[:, 2] > -2.2) & (p[:, 1] > 1.6) & (p[:, 1] < 3.7) & (np.abs(x) > 0.45)
        # the yoke: all round the neck where the red collar lies
        o, a, u = self.YOKE
        nv, nu = 46, 90
        s, f = np.linspace(-1.0, 0.6, nv), np.radians(np.linspace(-190, 190, nu))
        org = np.repeat((o + s[:, None] * a)[:, None], nu, 1)
        d = np.broadcast_to(np.sin(f)[None, :, None] * V(1, 0, 0) + np.cos(f)[None, :, None] * u, (nv, nu, 3))
        self.yoke = shell(body, org, d, reach=1.7, grow=2, soft=0.8, tight=1.0)
        self.yoke_skin = main & (p[:, 2] < -0.5) & (p[:, 1] > 1.9) & (p[:, 2] > -2.5)
        # what may not come out through the gear: the coat with the red harness (not the tail, the spikes, the paws)
        elbow = (p[:, 1] < 2.25) & (p[:, 2] < -0.4) & (p[:, 2] > -1.4)
        self.pads = np.zeros(len(p), bool)
        self.coat = ~self.tail & ~self.spike & ~hair & (p[:, 1] > 0.62) & ~elbow
        self.b_croup = L.surface_bind(st, self.croup_skin, 8)
        self.b_cage = L.point_bind(st, V(CX, 3.4, 1.35), self.croup_top, 200)
        self.b_saddle = L.point_bind(st, V(CX, 3.5, 0.35), self.barrel_skin & (np.abs(x) < 0.5) & (p[:, 1] > 3.0), 60)
        self.b_barrel = L.surface_bind(st, self.barrel_skin, 8)
        self.b_flap = L.surface_bind(st, self.barrel_skin & (gr == "torso") & (p[:, 2] > -0.6), 90)  # stiff leather: a wide average
        self.b_yoke = L.surface_bind(st, self.yoke_skin, 4)
        self.b_head = L.bone_bind(st, "Head_1")

    # ------------------------------------------------------------------------------------------------ surfaces
    def cr(self, v, t, off=0.0):
        """Croup: v 0 behind the saddle .. 1 over the tail; t -1 .. 0 the back .. 1 down the thigh."""
        v, t = np.broadcast_arrays(np.asarray(v, float), np.asarray(t, float))
        u = (132 - t * (104 + 12 * smooth(0.0, 0.55, v))) / 264
        return self.croup.at(v, u, off), self.croup.n(v, u)

    def br(self, z, a, off=0.0):
        """Barrel at z, a = degrees down from the back (+ to +X)."""
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        u = (self.BARREL - a) / (2 * self.BARREL)
        return self.barrel.at((z + 1.25) / 2.55, u, off), self.barrel.n((z + 1.25) / 2.55, u)

    def sh(self, sd, y, z, off=0.0):
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        v, u = (y - 1.7) / 2.5, (z + 2.5) / 2.2
        return self.sides[sd].at(v, u, off), self.sides[sd].n(v, u)

    def yk(self, s, f, off=0.0):
        """Round the neck in the plane of the old collar: s along the neck (+ to the head), f = 0 on the withers .. 180 on the
        chest, + to +X."""
        s, f = np.broadcast_arrays(np.asarray(s, float), np.asarray(f, float))
        v, u = (s + 1.0) / 1.6, (f + 190) / 380
        return self.yoke.at(v, u, off), self.yoke.n(v, u)

    def at_y(self, z, y, sd, off=0.0):
        a = np.linspace(40, 165, 60)
        g = self.br(np.asarray(z)[:, None], a[None] * sd, np.reshape(off, (-1, 1)))[0]
        y = np.broadcast_to(np.asarray(y, float), len(g))
        return np.array([[np.interp(-yy, -np.minimum.accumulate(r[:, 1]), r[:, k]) for k in range(3)] for yy, r in zip(y, g)])

    # ------------------------------------------------------------------------------------------------ the leather over the red harness
    COLLAR_F = (0, 12, 25, 38, 51, 64, 77, 90, 103, 116, 130, 145, 162, 180)
    COLLAR_FRONT = ((0, 60, 100, 130, 180), (0.37, 0.37, 0.39, 0.42, 0.40))
    COLLAR_BACK = ((0, 40, 90, 112, 130, 150, 180), (-0.62, -0.72, -0.66, -0.52, -0.24, -0.18, -0.24))
    COLLAR_OFF = 0.026

    def collar(self):
        """One hide all round the neck over the red collar and the front of the red shoulder plates; every point moves with the skin
        right under it."""
        f = np.concatenate([-np.array(self.COLLAR_F[1:])[::-1], self.COLLAR_F]).astype(float)
        fr, bk = np.interp(np.abs(f), *self.COLLAR_FRONT), np.interp(np.abs(f), *self.COLLAR_BACK)
        q = np.array([0.0, 0.07, 0.28, 0.5, 0.72, 0.93, 1.0])[:, None]
        off = self.COLLAR_OFF + 0.030 * np.array([0, 1, 0.6, 0.6, 0.6, 1, 0])[:, None]  # (a thick turned edge on both sides)
        P0, N = self.yk(bk + (fr - bk) * q, f[None], off)
        self.st.plate("collar", P0, "hide", "collar", self.b_yoke, "Kolnierz", N, thick=0.05, sides="tb", dens=1.15)

    APRON_A = 110

    def apron(self):
        """The leather between collar and saddle: over the rear of the red shoulder plates, from under the seat to behind the boots."""
        a = self.APRON_A * np.linspace(-1, 1, 19)
        z = np.array([-1.16, -0.98, -0.78, -0.58, -0.38, -0.20, -0.02])  # (its rear goes 0.2 in under the flaps and the seat)
        ahead = np.outer(smooth(-0.95, -1.16, z), 0.09 * smooth(80, 100, np.abs(a)))  # (its lower front corner meets the collar behind the elbow)
        under = np.outer(smooth(-0.42, -0.56, z), 0.032 * smooth(72, 52, np.abs(a)))  # (the collar lies over it on the withers: level with it, it showed through in scraps)
        short = np.outer(smooth(-0.45, -0.02, z), 0.20 * smooth(42, 26, np.abs(a)))  # (not under the middle of the seat: it came up through it in galop3)
        P0, N = self.br(z[:, None] - ahead - short, a[None], np.interp(z, (-1.16, -0.9, -0.25, -0.02), (0.012, 0.028, 0.022, -0.010))[:, None] - under)
        skin = L.surface_bind(self.st, self.barrel_skin | self.shoulder_skin, 4)
        self.st.plate("apron", P0, "hide", "apron", skin, "Fartuch", N, thick=0.05, sides="lr", dens=1.0)

    # ------------------------------------------------------------------------------------------------ saddle
    @staticmethod
    def flap_low(z):
        """The lower edge of the flaps (height): under the last of the red panels, its corners cut round."""
        z = np.asarray(z, float)
        return 2.25 + 0.10 * np.abs((z - 0.15) / 0.8) ** 3 + 0.05 * smooth(-0.35, -0.75, z)

    FLAP_Z = (-0.72, 1.02)
    CANTLE = 0.24, 3  # its rise over 3.72, degrees it leans back

    def bow(self, name, base, top, out, half, far):
        st, b = self.st, self.b_saddle
        m = base * 0.45 + top * 0.55
        st.grid(name, np.stack([base + out * half, m + out * (half + 0.025), top + out * half]), "brassp", name, b, "Siodlo", inside=V(0, 3.6, -far), dens=1.2)
        st.grid(name + "_in", np.stack([base - out * half, m - out * (half + 0.01), top - out * half]), "hide", "padded", b, "Siodlo", inside=V(0, 3.6, far), dens=0.7)
        st.tube(name + "_rim", np.concatenate([base[:1], top, base[-1:]]), half + 0.018, "hide", "bowrim", b, "Siodlo", sides=5)

    def cantle(self):
        lean = math.tan(math.radians(self.CANTLE[1]))
        ph = np.radians(np.linspace(-75, 75, 11))
        co, si = np.cos(ph), np.sin(ph)
        y = 3.70 + self.CANTLE[0] * co ** 0.8
        cb = self.br(0.95 + 0.12 * co, np.degrees(ph) * 0.66, 0.075)[0]
        ct = np.stack([0.60 * si, y, 0.95 + 0.13 * co + (y - 3.3) * lean], -1)
        self.bow("cantle", cb, ct, unit(np.stack([si, 0 * si - lean, co * 0.8], -1)), 0.045, 6.0)
        self.cantle_top, self.cantle_base = ct, cb

    def pommel(self):
        """A stout knob over the animal's last spike."""
        rows = [[V(CX + rx * math.cos(t), y, z + rz * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
                for y, z, rx, rz in ((3.50, -0.29, 0.17, 0.25), (3.72, -0.30, 0.13, 0.20), (3.90, -0.31, 0.12, 0.18), (4.02, -0.32, 0.17, 0.19), (4.12, -0.32, 0.10, 0.12))]
        self.st.grid("pommel", np.array(rows), "brassp", "pommel", self.b_saddle, "Siodlo", closed=True, uv="norm", inside=V(CX, 3.9, -0.31), caps=(None, V(CX, 4.15, -0.32)))

    def saddle(self):
        st, b = self.st, self.b_saddle
        for sd in (-1, 1):
            z = np.linspace(*self.FLAP_Z, 10)
            h = np.linspace(0, 1, 6)[:, None]
            low = self.flap_low(z)
            lo = self.at_y(z, low, sd)  # the angle of the edge at each z
            a1 = np.degrees(np.arctan2((lo[:, 0] - CX) * sd, lo[:, 1] - self.YC))
            up = 38 + 14 * smooth(-0.35, -0.60, z)  # (its front corner lies low, under the stirrup skirt: higher it stood off like an ear)
            a = a1[None] + (up[None] - a1[None]) * h
            P0, N = self.br(z[None], a * sd, 0.050 - 0.012 * h + 0.055 * smooth(0.0, -0.25, z)[None] * (0.7 + 0.3 * smooth(0.95, 0.60, h)))  # (over the apron and the girth)
            # it hangs straight past the narrow of the belly instead of curling in under it
            hang = np.interp(z, (-0.72, -0.3, 0.6, 1.02), (0.76, 0.84, 0.95, 0.99))
            x = (P0[..., 0] - CX) * sd
            P0[..., 0] = CX + sd * (x + (np.maximum(x, hang) - x) * smooth(82, 100, a))
            st.plate(f"flap{sd}", P0[:, ::sd], "hide", "flap%d" % sd, self.b_flap, "Siodlo", N[:, ::sd], thick=0.045, dens=1.4)
        self.apron()
        self.girth()
        self.cantle()
        self.pommel()
        u, q = np.linspace(-1, 1, 11), np.linspace(0, 1, 7)
        f = np.abs(u)
        z1 = 0.99 + 0.10 * np.sqrt(1 - (0.9 * f) ** 2)
        z0 = -0.24 + 0.17 * f ** 5  # (the front corners are cut round and drawn in: square ones stood out like a beak)
        z = z0[None] * (1 - q[:, None]) + z1[None] * q[:, None]
        crown = 3.69 + 0.09 * smooth(0.25, 0.0, q) + 0.12 * smooth(0.60, 1.0, q)
        down = 46 - 9 * smooth(0.22, 0.0, q)
        edge, _ = self.br(z, down[:, None] * np.sign(u)[None], 0.075)
        w = edge[..., 0] - CX
        xx = CX + w * np.sin(f * 1.35) / math.sin(1.35)
        rows = np.stack([xx, crown[:, None] - (crown[:, None] - edge[..., 1]) * f[None] ** 2.6, z], -1)
        N = L.grid_normals(rows, V(0, 1, 0))
        st.plate("seat", rows, "hide", "seat", b, "Siodlo", N, thick=0.05, sides="blr")
        # its edge: leather rolled over a cord, all round the sides and the front, one closed line without corners
        ix = [(j, 0) for j in range(6, -1, -1)] + [(0, i) for i in (2, 5, 8)] + [(j, 10) for j in range(7)]
        path = np.array([rows[c] - N[c] * 0.012 for c in ix])
        st.tube("seatrim", path, self.SEAT_RIM, "hide", "seatrim", b, "Siodlo", sides=5)
        st.pieces[-1].turned = np.ones(len(path) * 5 + 2, bool)  # (it is the seat's edge: the coat beside it is no clash)
        self.stirrups()

    SEAT_RIM = 0.034  # half the thickness of the seat's rolled edge

    GIRTH_Z, GIRTH_H = -0.33, 0.165

    def girth(self):
        """One closed band over the red belly strap, from flap to flap: flat, its long edges tucked down."""
        st = self.st
        a = np.concatenate([np.linspace(113, 141, 7), np.linspace(149, 211, 8), np.linspace(219, 247, 7)])  # (its ends stay under the flaps' hems)
        s = (a + 180) % 360 - 180
        rows, nn = [], []
        out = 0.045 * (1 - smooth(112, 132, np.abs(s))) * smooth(108, 118, np.abs(s))  # over the ends of the red strap
        ahead = 0.10 + 0.09 * smooth(140, 122, np.abs(s))  # it widens forward, most of all up on the sides: the red strap reaches z -0.62 there and
        # its torn front edge comes down before any narrower band in galop1 and 6
        lump = 0.05 * np.exp(-((np.abs(s) - 145) / 14) ** 2) + 0.035 * smooth(150, 165, np.abs(s))
        lo, hi = self.GIRTH_Z - self.GIRTH_H - ahead, self.GIRTH_Z + self.GIRTH_H
        # (two of the rows run right over the two edges of the red strap: between any others its corners come through in galop1 and 2)
        for z, o in ((lo, -0.05), (lo + 0.012, 0.036), (-0.445 + 0 * s, 0.050), (-0.225 + 0 * s, 0.050), (hi - 0.008 + 0 * s, 0.036), (hi + 0 * s, -0.05)):
            p, n = self.br(z, s, (o + out + lump * (z < -0.3)) if o > 0 else o)
            rows.append(p)
            nn.append(n)
        rows, nn = np.array(rows), np.array(nn)
        st.grid("girth", rows, "hide", "girth", L.surface_bind(st, self.barrel_skin, 5), "Popreg", uv="trap", dens=0.8)
        st.pieces[-1].tube_path = [L.vec(V(CX, self.YC, z)) for z in np.linspace(-0.9, 0.3, 9)]
        st.pieces[-1].turned = np.repeat([True, False, False, False, False, True], len(s))  # (the tucked edges go into the coat on purpose)

        # right under the belly the strap's front corners tear out through any band in galop1 and 2: a skin of its own shape in the girth's leather
        q = st.m.pos
        # (two sides of it: folded over, the strap shows its inner face)
        on = self.red & (q[:, 1] < 1.95) & (np.abs(q[:, 0] - CX) < 0.32) & (q[:, 2] > -0.6) & (q[:, 2] < 0.0)
        for k, off in (("", 0.016), ("in", -0.014)):
            P0, F, b = self.skin_of(on, off)
            st.solid("girthskin" + k, P0, F if off > 0 else [f[::-1] for f in F], "hide", "strap", b, "Popreg", dens=0.5)
            st.pieces[-1].turned = np.ones(len(P0), bool)

    # The stirrup hangs under the ball of the foot, not under the middle of the sole: only there (z -0.95..-0.65) is the boot clear of the
    # animal's flank, so both arms of the bow stand free. (forward from TREAD, outward, up to the bar the leather hangs on)
    EYE = (0.32, 0.085, 0.56)
    HALF, DEEP = 0.275, 0.125  # half the width of the bow, half the length of its tread
    BOW = ((1.0, -0.055), (1.03, 0.04), (1.07, 0.15), (1.0, 0.27), (0.78, 0.385), (0.42, 0.465), (0.0, 0.49))  # one arm: outward (of HALF), up

    BUCKLE = 0.15

    STIRRUP_OUT = {}  # side -> how much further out its stirrup stands

    def leather_path(self, sd, o, fw):
        """From the eye straight up in front of the shin, then in to the shoulder and under the small skirt."""
        z = o[2] - 0.06
        low = self.br(z, 62 * sd, 0.070)[0]
        up = self.br(z + 0.02, 48 * sd, 0.030)[0]
        c0 = o + V(0, 0.055, 0)
        c1 = V(c0[0] + 0.05 * sd, max(low[1] - 0.05, c0[1] + 0.2), z - 0.02)
        h = np.linspace(0, 1, 5)[:, None]
        return np.concatenate([(1 - h) ** 2 * c0 + 2 * h * (1 - h) * c1 + h ** 2 * low, [up]])

    def stirrups(self):
        """A closed bow with two equal arms round the ball of the foot, a narrow tread, a bar on the crown for the leather; the small
        skirt over the leather's upper end."""
        st, b = self.st, self.b_saddle
        fw = self.TOES
        ac = V(-fw[2], 0, fw[0])  # across, outward
        ea, es, top = self.EYE
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            c = self.TREAD + fw * ea + ac * es
            pt = lambda a, s, y: (c + fw * a + ac * s + V(self.STIRRUP_OUT.get(sd, 0), y, 0)) * m  # noqa: E731,B023
            w = self.HALF
            rows = np.array([[pt(a, s * w, h + y) for s, h in ((-1, 0), (1, 0), (1, -0.045), (-1, -0.045))]
                             for a, y in ((-self.DEEP, 0.0), (0.0, -0.012), (self.DEEP, 0.0))])
            st.grid(f"tread{sd}", rows, "brassp", "tread", b, "Strzemiona", closed=True, inside=pt(0, 0, -0.02), share="tread",
                    caps=(rows[0].mean(0), rows[-1].mean(0)), dens=1.3)
            half = np.array(self.BOW)
            line = np.concatenate([half * (-1, 1), half[-2::-1]])
            d = unit(np.gradient(line, axis=0))
            k = np.abs(np.linspace(-1, 1, len(line)))
            wide, thick = 0.040 + 0.045 * k ** 2.5, 0.026 + 0.008 * k ** 3  # broad where it holds the tread, a round bar at the crown
            rows = []
            for (s, y), t, wd, th in zip(line, d, wide, thick):
                o = np.array([t[1], -t[0]])  # out of the ring
                rows.append([pt(math.cos(g) * wd, s * w - o[0] * math.sin(g) * th, y - o[1] * math.sin(g) * th) for g in np.linspace(0, 2 * math.pi, 7)[:-1]])
            p = st.grid(f"wall{sd}", np.array(rows), "brassp", "stirrup", b, "Strzemiona", closed=True, uv="norm", share="wall", dens=1.6,
                        caps=(np.mean(rows[0], 0), np.mean(rows[-1], 0)))
            p.tube_path = [L.vec(pt(0, s * w, y)) for s, y in line]
            p.soft = True
            # the bar over the crown
            rows = np.array([[pt(dx, s, top - 0.045 + dy) for dx, dy in ((-0.036, -0.03), (0.036, -0.03), (0.036, 0.04), (-0.036, 0.04))] for s in (-0.115, 0.115)])
            st.grid(f"eye{sd}", rows, "brassp", "stirrup", b, "Strzemiona", closed=True, share="eye", inside=rows.mean((0, 1)),
                    caps=(rows[0].mean(0), rows[1].mean(0)))
            # the leather: up in front of the shin and in under the skirt
            o = pt(0, 0, top)
            path = self.leather_path(sd, o, fw * m)
            rows, nn = [], []
            for i, q in enumerate(path):
                d = unit(path[min(i + 1, 5)] - path[max(i - 1, 0)])
                x = ac * m * (1 - i / 5) + V(0, 0, 1) * i / 5
                x = unit(x - d * (x @ d))
                n = np.cross(d, x)
                n = n * np.sign(n @ (V(sd, 0.3, -0.9)))
                rows.append([q - x * self.LEATHER_W, q + x * self.LEATHER_W])
                nn.append([n, n])
            rows, nn = np.array(rows), np.array(nn)
            st.plate(f"sleeve{sd}", rows, "hide", "stirrupstrap", b, "Strzemiona", nn, thick=0.030, sides="lr", dens=1.9)
            st.grid(f"sleevein{sd}", rows - nn * 0.030, "hide", "strap", b, "Strzemiona", inside=(rows + nn * 3).reshape(-1, 3).mean(0), share="sleevein", dens=0.7)
            q = path[3]
            self.buckle(f"sleeveb{sd}", q + nn[3, 0] * 0.012, nn[3, 0], path[4] - path[2], self.BUCKLE, b, "Strzemiona")
            x, f = ac * m, fw * m  # the loop round the bar
            rows = np.array([[o + V(0, y, 0) + x * a * self.LEATHER_W + f * e * h for a, e in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
                             for y, h in ((-0.085, 0.040), (-0.03, 0.054), (0.02, 0.050), (0.085, 0.022))])
            st.grid(f"sleeveloop{sd}", rows, "hide", "stirrupstrap", b, "Strzemiona", closed=True, share="sleeveloop",
                    caps=(rows[0].mean(0), rows[-1].mean(0)), inside=o)
            z0 = float(o[2]) - 0.06
            z, u = np.linspace(z0 - 0.17, z0 + 0.21, 6), np.linspace(-1, 1, 6)
            a = 42 + (58 - 5 * np.abs(u)[None] ** 2.5 - 42) * np.linspace(1, 0, 4)[:, None]
            P0, N = self.br(z[None], a * sd, 0.082)
            st.plate(f"skirt{sd}", P0[:, ::sd], "hide", "fender", self.b_flap, "Siodlo", N[:, ::sd], thick=0.06, dens=1.3)

    def signature(self):
        """The set's own pieces."""

    def fitted(self, baked, frames):
        """After the fit: a set's own last corrections (nothing here)."""

    def finish(self, paths):
        """After the painting: a set's own corrections of the maps (nothing here)."""

    def build(self):
        self.signature()
        self.collar()
        self.saddle()
        return self.st


RIGID = ("buckle", "tread", "wall", "eye", "sleeve", "tassel", "boss", "disc", "lame", "tooth", "token", "claw", "cord", "rib", "vert", "wrap", "skull", "horn", "strip", "ice", "lock", "icicle")
SOFT = ("Popreg", "Kolnierz", "Fartuch")  # laid right on torn skin: `snug` finishes them


def fit(h, baked, frames, not_worn, rounds=6):
    """Lifts the gear off the coat in every pose, then finishes the leather that lies right on it."""
    F = [f for _, f in frames]
    h.start = baked.rest.copy()
    L.settle(L.Clash(h.st.m, baked, h.coat, not_worn + SOFT), F, rounds=rounds, rigid=RIGID)
    q = h.st.m.pos
    h.snug(baked, F, "girth", 26, 0.06, h.coat & (q[:, 2] > -0.9) & (q[:, 2] < 0.2) & (q[:, 1] < 3.1))
    h.snug(baked, F, "apron", 26, 0.05, h.coat & (q[:, 2] > -1.5) & (q[:, 2] < 0.0) & (q[:, 1] > 2.4))
    h.snug(baked, F, "collar", 30, 0.06, h.coat & (q[:, 2] > -2.5) & (q[:, 2] < -0.6) & (q[:, 1] > 2.0))
    h.fitted(baked, frames)


def red_tack(h, baked, frames):
    """The animal's own red harness, in % of its points that a camera at or above level sees."""
    import lux_board as LB
    tri = L.Clash(h.st.m, baked, h.coat).tri
    return {tag: LB.old_stirrups(h, baked, L.pose_points(h.st.m, f, baked.rest, baked.W) if f else baked.rest, tri, f)
            for tag, f in frames if tag in ("stanie", "klus0", "klus3", "galop0", "galop3", "galop5", "galop7")}


VIEWS = dict(mid=(0.0, 2.65, 0.15), wide=8.4, player=(0, 4.1, 0.4), icon=6.6,
             gaps=(("bok", 90, 4, (0, 2.9, -0.8), 2.6), ("3/4 przod", 50, 12, (0.4, 2.9, -1.2), 2.8),
                   ("drugi bok, 3/4 tyl", 235, 18, (-0.5, 3.0, 0.3), 3.6), ("z gory zza siodla", 160, 42, (0, 3.6, -0.2), 3.6)))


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
    import lew_board as B
    B.HIPS = 22  # Data/Mounts QUAD_RIDE
    B.grey_tack = red_tack
    B.setup(title=title, old=old, **{**VIEWS, **dict(style="canine", saddle=(0, 3.15, 0.4)), **cfg})
    MG.reset()
    h = make(a.variant)
    st = h.build()
    st.density = G.pack(st.pieces, L.ATLAS, 4, mode="guillotine")
    baked = L.Baked(st, gear)
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1), flush=True)
    if a.only == "tris":
        return None
    frames = B.poses(h, a.out)
    if "raw" not in a.only.split(","):  # (raw: a look at the shapes without the fit)
        fit(h, baked, frames, cfg.get("not_worn", B.NOT_WORN), 3 if a.fast else 6)
    info = dict(trojkaty=baked.total(), wierzcholki=0, czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1))
    if a.only == "measure":
        return B.run(h, baked, None, a, frames, info)
    paths = L.texture(st, baked, styles(), a.out, a.variant, ao=8 if a.fast else 24)
    h.finish(paths)
    glb = os.path.join(a.out, f"{gear}.glb")  # the file name becomes the mesh name the game looks up
    tris, verts = baked.export(glb, paths)
    return B.run(h, baked, paths, a, frames, dict(info, glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts))
