"""Lew Pustyni (postac.lew_pustynny, mountskin_lion_desert): the caravan guard's lion. Real armour of brass laced on
leather, bleached canvas and turquoise only as accents. Signature: the caravan's tent carried behind the saddle as a sail
on bent poles, over two rolled rugs.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I lew_pustynny.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

Variants: v1a = one lean-to roof over a quilted canvas croup; v1b (chosen, grown into v2) = the tent parted into two
wings beside the rider over a brass crupper. Saddle, girth and stirrups come from lew_baza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import lew_baza as B  # noqa: E402
from lew_baza import CANVAS, CX, TURQ, TURQ_D, P, ZL, LionSet, brass, leather  # noqa: E402

RUST = "#8F3B2A"
PATCHES = [(-0.34, 0.63, 0.17, 0.135, -8, "#A5715A"), (0.36, 0.42, 0.18, 0.125, 11, "#B08F55")]


def styles():
    st = B.base_styles()
    none = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0)
    for k in range(4):
        st["croup%d" % k] = brass(30 + k, [B.lay_lamellae(0.155, 0.10, 0.80, seed=k), B.lay_enamel(0.84, 0.93, seed=k)], None, 3, 22)
        st["pauld%d" % k] = brass(40 + k, [B.lay_enamel(0.54, 0.68, seed=9 + k), B.lay_bead(0.085)] if k else [lay_shell(), B.lay_enamel(0.175, 0.24, seed=9), B.lay_bead(0.085)], dict(where="bottom", offset=0.175, spacing=0.12), 5, 26)
    st["boss"] = brass(50, [B.lay_sun(0, 0.5, 0.075, 12, 0.23)], None, 1, 10)
    st["sundisc"] = brass(51, [B.lay_sun(0, 0.5, 0.115, 16, 0.31)], None, 3, 18)
    st["face"] = brass(52, [B.lay_enamel(0.60, 0.70, seed=3)], dict(where="edges", offset=0.045, spacing=0.10), 5, 26, dens=1.4)
    st["greave"] = brass(53, [lay_joints(), B.lay_enamel(0.68, 0.79, seed=4), B.lay_bead(0.085, 0.100)], dict(where="bottom", offset=0.165, spacing=0.10), 5, 26)
    st["plaque"] = brass(54, [B.lay_sun(0, 0.5, 0.03, 8, 0.075)], None, 0, 4)
    st["coin"] = brass(55, [], None, 0, 3, col="#A97F3E", patina=0.35)
    st["bell"] = brass(56, [L.lay_grad([(0, "#1C140A"), (0.16, "#2A1D0E"), (0.22, "#C79A4C"), (0.6, "#A67C3A"), (1, "#7A5A2A")])], None, 0, 4)
    st["gem"] = dict(none, col=TURQ, mottle=0.25, layers=[L.lay_grad([(0, TURQ_D), (0.6, TURQ), (1, "#7FC4B8")])])
    st["tongue"] = leather("#54331F", 9, stitch=False, rub=0.5, rub_col="#A07A50", layers=[lay_studs()])
    for name, seed, patches in (("canvas", 5, PATCHES), ("canvasin", 6, [(-x, y, w, h, -a, c) for x, y, w, h, a, c in PATCHES])):
        st[name] = dict(kind="cloth", col="#D8C598" if seed == 5 else "#C4AE7E", weave=0.07, weave_period=0.035, mottle=0.10, slub=0.06, fold_amount=0.45, layers=[
            lay_sail(), ZL.lay_wool_folds(0.24, 0.13), lay_bleach(), B.lay_patches(patches), B.lay_dust(0.20, 0.12),
            L.lay_stitches((0.05,), col="#6B4A2C", seed=seed)])
    st["quilt"] = dict(kind="cloth", col="#B79C6C", weave=0.06, mottle=0.12, slub=0.05, fold_amount=0.0, layers=[lay_diamonds(), B.lay_dust(0.35, 0.4)])
    st["pole"] = leather("#4B3524", 11, rub=0.5, stitch=False, rub_col="#8C6A46", layers=[L.lay_ridges(5, 3, 0.35, 5)])
    st["rolla"] = dict(kind="cloth", col="#C8B48C", weave=0.05, mottle=0.10, fold_amount=0.0, layers=[B.lay_kilim(along="v", period=0.66, seed=3), lay_roll_shade()])
    st["rollb"] = dict(kind="cloth", col="#C8B48C", weave=0.05, mottle=0.10, fold_amount=0.0, layers=[
        B.lay_kilim((TURQ_D, CANVAS, "#A9673A", RUST, "#1F1712"), along="v", period=0.56, seed=8), lay_roll_shade()])
    st["rollend"] = dict(none, col=CANVAS, mottle=0.1, layers=[B.lay_spiral()])
    return st


def lay_studs(n=2):
    def f(cv):
        for k in range(n):
            d = np.hypot(cv.su, cv.sv - cv.H * (0.40 + 0.36 * k))
            m = 1 - smooth(0.015, 0.020, d)
            cv.mul(1 - 0.5 * np.exp(-((d - 0.025) / 0.006) ** 2))
            cv.img = L.mix(cv.img, "#C79A4C", m * 0.95)
            cv.hgt = cv.hgt + 1.2 * m
    return f


def lay_sail(col="#1F6A68", line="#A9702E", band=(0.105, 0.285), seams=5, seed=12):
    """The sail's field (V 0 = its free edge): light canvas sewn of panels, one turquoise band with lozenges along the hem
    and a thin woven stripe above it. The cloth has to outweigh the colour, or the poles make it a dragon's wing."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.14), np.random.default_rng(seed))
        lum = cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean()))
        for k in range(1, seams):  # flat-felled seams between the panels, from root to hem
            x = (cv.U - k / seams + 0.012 * np.sin(cv.V * 7 + k)) * cv.W
            cv.mul(1 - 0.34 * np.exp(-((x - 0.022) / 0.007) ** 2) + 0.10 * np.exp(-(x / 0.014) ** 2))
            st = (np.abs(np.abs(x) - 0.012) < 0.004) * (np.modf(cv.sv / 0.045 + 9)[0] > 0.4)
            cv.img = L.mix(cv.img, "#6B4A2C", st * 0.6)
            cv.hgt = cv.hgt + 0.7 * np.exp(-(x / 0.016) ** 2)
        a, b = band
        k = smooth(b + 0.005, b - 0.005, cv.V) * smooth(a - 0.005, a + 0.005, cv.V)
        k = (k * np.clip(0.95 - 0.25 * np.clip(n, 0, 1), 0, 1))[..., None]
        cv.img = cv.img * (1 - k) + P.hexf(col) * lum * k
        for v, w, c in ((b + 0.030, 0.010, line), (0.50, 0.012, col), (0.535, 0.006, line)):
            cv.img = L.mix(cv.img, c, np.exp(-((cv.V - v) / w) ** 4) * 0.80)
        t = np.modf(cv.U * 11 + 0.5)[0] - 0.5
        d = np.abs(t) * 2.4 + np.abs(cv.V - (a + b) / 2) / 0.070
        cv.img = L.mix(cv.img, "#E6D3A2", (d < 1.0) * (d > 0.45) * 0.85)
    return f


def lay_bleach(col="#DCCBA2"):
    """Sun-bleached: the farther out from the root, the paler, eaten in uneven tongues."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), np.random.default_rng(21))
        k = smooth(0.55, 0.02, cv.V + 0.16 * n) * 0.62
        lum = np.clip(cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean())), 0.6, 1.25)
        cv.img = cv.img * (1 - k[..., None]) + P.hexf(col) * lum * k[..., None]
    return f


def lay_shell(n=11):
    """Flutes fanned over the big shoulder lame from under the mane, cut off by a beaded line."""
    def f(cv):
        x, y = cv.su / cv.W, cv.sv / cv.H
        a = np.arctan2(x, 1.55 - y) / 0.62 * n
        g = np.abs(a - np.round(a)) * 2
        on = smooth(0.25, 0.30, y) * smooth(0.98, 0.80, y)
        cv.mul(1 + on * (0.16 - 0.40 * g ** 3))
        cv.img = L.mix(cv.img, B.BRASS_E, on * np.exp(-(g / 0.22) ** 2) * 0.32)
        cv.hgt = cv.hgt + on * 1.1 * (1 - g ** 2)
        t = np.abs(np.modf(cv.su / 0.05 + 50)[0] - 0.5) * 0.05
        d = np.hypot(t, cv.sv - cv.H * 0.255)
        cv.img = L.mix(cv.img, B.BRASS_E, (d < 0.016) * 0.7)
        cv.hgt = cv.hgt + (d < 0.016) * 1.0
    return f


def lay_joints(at=(0.30, 0.50)):
    """A greave of three hoops: dark joints with a rolled lip above each, and a ridge up the shin (U 0)."""
    def f(cv):
        for v in at:
            d = cv.sv - v * cv.H
            cv.mul(1 - 0.65 * np.exp(-(d / 0.010) ** 2) - 0.25 * smooth(-0.07, 0, d) * (d < 0))
            cv.img = L.mix(cv.img, B.BRASS_E, np.exp(-((d - 0.018) / 0.010) ** 2) * 0.65)
            cv.hgt = cv.hgt - 1.0 * np.exp(-(d / 0.010) ** 2) + 0.8 * np.exp(-((d - 0.02) / 0.012) ** 2)
        k = np.exp(-(np.minimum(cv.U, 1 - cv.U) * cv.W / 0.025) ** 2)
        cv.img = L.mix(cv.img, B.BRASS_E, k * 0.5)
        cv.hgt = cv.hgt + 0.9 * k
    return f


def lay_diamonds(p=0.21):
    def f(cv):
        a, b = (cv.su + cv.sv) / p, (cv.su - cv.sv) / p
        da, db = np.abs(a - np.round(a)), np.abs(b - np.round(b))
        s = np.exp(-(np.minimum(da, db) / 0.06) ** 2)
        puff = np.sqrt(np.clip(np.sin(np.pi * da) * np.sin(np.pi * db), 0, 1))
        cv.mul((0.80 + 0.32 * puff) * (1 - 0.40 * s))
        cv.hgt = cv.hgt + 1.4 * puff - 0.8 * s
    return f


def lay_roll_shade():
    def f(cv):
        k = np.abs(np.modf(cv.U * 1.0 + 0.0)[0] - 0.62)
        cv.mul(1 - 0.75 * np.exp(-(k / 0.018) ** 2))  # the free edge of the rug
        cv.hgt = cv.hgt - np.exp(-(k / 0.02) ** 2)
    return f


class DesertLion(LionSet):
    def __init__(self, variant):
        super().__init__()
        self.roof = variant == "v1a"

    # ------------------------------------------------------------------------------------------------ shoulders
    # upper edge, lower edge (heights), front and rear end (z)
    PAULD = ((3.88, 3.06, -1.96, -0.92), (3.26, 2.72, -2.06, -0.94), (2.96, 2.40, -2.04, -0.96), (2.64, 2.10, -1.96, -1.00))

    def pauldrons(self):
        """Four lames a shoulder, each over the one below, each moving with its own part of the leg; a sun boss on the
        second. The top one goes in under the mane and hides the lion's own grey pad. The rear edge stays ahead of the
        rider's toes (z -0.92)."""
        st = self.st
        for sd in (-1, 1):
            q = np.linspace(-1, 1, 9)
            for k, (yt, yl, z0, z1) in enumerate(self.PAULD):
                z = (z0 + z1) / 2 + (z1 - z0) / 2 * q
                rows = []
                for a, off in ((0.0, 0.13), (0.45, 0.10), (1.0, 0.045)) if k else ((0.0, 0.145), (0.34, 0.15), (0.68, 0.14), (1.0, 0.02)):
                    lo = yl + 0.13 * np.abs(q) ** 2.2 - 0.03 * np.exp(-(q / 0.25) ** 2)
                    lo = lo + (0.16 * smooth(0.3, 1.0, q) if k == 0 else 0)
                    hi = yt - (0.0 if k else 0.36) * np.abs(q) ** 2
                    p, n = self.sh(sd, lo + (hi - lo) * a, z, off)
                    rows.append(p)
                rows = np.array(rows)
                low = self.even(rows[: 3 if k else 2], sd)
                rows = np.concatenate([low, rows[len(low):]])
                if k == 0:  # its rear edge closes in on the body, over the end of the grey pad
                    rows[:, -1, 0] = sd * np.minimum(rows[:, -1, 0] * sd, self.sh(sd, rows[:, -1, 1], rows[:, -1, 2], 0.03)[0][:, 0] * sd + 0.02)
                    rows[:, -2, 0] = rows[:, -2, 0] * 0.8 + rows[:, -1, 0] * 0.2
                nn = L.grid_normals(rows, V(sd, 0.2, 0))
                boss_at, boss_n = rows[1, 4], nn[1, 4]
                rows, nn = B.beaded(rows, nn)
                b = self.rigid(boss_at - boss_n * 0.1, self.shoulder_skin if k else self.pads, 40)
                st.plate(f"lame{k}{sd}", rows[:, ::-sd], "brassp", "pauld%d" % k, b, "Naramienniki", nn[:, ::-sd], thick=0.055,
                         roll=0.014, sides="blr", dens=1.1)
                if k == 1:
                    p = boss_at + boss_n * 0.01
                    self.disc(f"boss{sd}", p, boss_n, 0.235, "boss", b, "Naramienniki")
            # tongues of leather with studs under the last lame
            for j, qq in enumerate((-0.62, -0.31, 0.0, 0.31, 0.62)):
                z = -1.465 + 0.43 * qq
                p, n = self.sh(sd, 2.20 + 0.10 * abs(qq) ** 2, z, 0.075)
                self.tongue(f"lametongue{sd}{j}", p, n, V(0, -1, 0), 0.155, 0.27, self.rigid(p, self.shoulder_skin, 40), "Naramienniki")

    @staticmethod
    def even(rows, sd, deg=3):
        """Beaten plate is smooth: the body's bumps are ironed out along each row, on the outer side of them."""
        q = np.linspace(-1, 1, rows.shape[1])
        for r in rows:
            x = np.polyval(np.polyfit(q, r[:, 0] * sd, deg), q)
            r[:, 0] = sd * (x + 0.5 * max(0.0, (r[:, 0] * sd - x).max()))
        return rows

    def tongue(self, name, p, n, d, w, ln, bind, part):
        n = unit(n)
        d = unit(d - n * (d @ n) * 0.8)
        s = unit(np.cross(n, d))
        rows = [[p + d * ln * a + s * w / 2 * e + n * h for e in (-k, k)] for a, k, h in ((1.0, 0.25, 0.0), (0.82, 0.94, 0.01), (0, 0.9, 0.0))]
        self.st.plate(name, np.array(rows), "hide", "tongue", bind, part, np.broadcast_to(n, (3, 2, 3)), thick=0.03, sides="lr", uv="norm",
                      share="tongue", dens=1.6)

    # ------------------------------------------------------------------------------------------------ chest and head
    def breast(self):
        """A plaqued strap from shoulder to shoulder under the beard of the mane, a sun disc in the middle: the mane stays
        in view."""
        st = self.st
        a = np.linspace(-74, 74, 17)
        org = V(CX, 0, -1.55)
        way = np.stack([np.sin(np.radians(a)), 0 * a, -np.cos(np.radians(a))], -1)

        def line(aa, dy=0.0, off=0.03):
            """The strap's run: the chest's own bumps ironed out along it."""
            y = 2.42 + 0.50 * (np.abs(a) / 80) ** 1.5
            r = np.array([max((self.ch(yy + d, x)[0] - org)[[0, 2]] @ w[[0, 2]] for d in (-0.08, 0, 0.08)) for yy, x, w in zip(y, a, way)])
            fit = np.polyval(np.polyfit(a, r, 4), a)
            fit = fit + 0.6 * max(0.0, (r - fit).max())
            rr = np.interp(aa, a, fit) + off
            t = np.radians(aa)
            return org + np.stack([np.sin(t) * rr, 2.42 + 0.50 * (np.abs(aa) / 80) ** 1.5 + dy, -np.cos(t) * rr], -1)
        rows = np.array([line(a, -0.085), line(a, 0.085)])
        nn = np.stack([way, way]) + V(0, 0.1, 0)
        st.plate("breaststrap", rows, "hide", "strap", self.b_chest, "Napiersnik", nn, thick=0.04, sides="tb")
        for sd in (-1, 1):
            for j, aa in enumerate((26, 42, 58)):
                p = line(np.array([aa * sd]), 0.0, 0.075 if j == 2 else 0.045)[0]
                n = V(math.sin(math.radians(aa * sd)), 0.1, -math.cos(math.radians(aa * sd)))
                self.disc(f"plaque{sd}{j}", p, n, 0.115, "plaque", self.rigid(p, self.chest_skin, 20), "Napiersnik", th=0.03, dome=0.03)
                st.pieces[-1].share = "plaque"
        p = line(np.array([0.0]), 0.0, 0.06)[0]
        n = V(0, 0.05, -1)
        b = self.rigid(p, self.chest_skin, 40)
        self.disc("disc", p, n, 0.34, "sundisc", b, "Napiersnik", dome=0.09)
        for j, x in enumerate((-0.24, -0.12, 0.0, 0.12, 0.24)):
            q = p + V(x, -0.34 + 0.55 * x * x * 2.2, -0.05)
            self.tassel(f"tasselb{j}", q, V(0, -1, -0.05), 0.24 - 0.10 * abs(x), b, "Fredzle")

    def mask(self):
        """A brass browband with a nose piece; eyes, ears and mane are free."""
        st, b = self.st, self.b_head
        s = np.array([0.10, 0.24, 0.42, 0.56, 0.68, 0.80, 0.90])
        hw = np.array([0.10, 0.17, 0.15, 0.20, 0.46, 0.50, 0.26])
        t = np.linspace(-1, 1, 7)
        drop = np.array([0, 0, 0, 0, -0.03, -0.05, 0.0])[:, None] * np.abs(t)[None] ** 2
        P0, N = self.fc(s[:, None] + drop, hw[:, None] * t[None], 0.035)
        P0 = P0 + N * (0.03 * np.exp(-(t / 0.3) ** 2))[None, :, None]
        st.plate("mask", P0, "brassp", "face", b, "Maska", N, thick=0.045, roll=0.01, dens=1.5)
        p, n = self.fc(0.72, 0.0, 0.07)
        x = unit(np.cross(V(0, 1, 0), n))
        u = np.cross(n, x)
        rows = [[p + (x * math.cos(q) * 0.75 + u * math.sin(q)) * r + n * h for q in np.linspace(0, 2 * math.pi, 9)[:-1]] for r, h in ((0.105, 0.0), (0.09, 0.05))]
        st.grid("gemface", np.array(rows), "glaze", "gem", b, "Maska", closed=True, uv="norm", share="gem", inside=p, caps=(None, p + n * 0.075), dens=1.5)

    def coins(self):
        """Three garlands of coins over the nape: cords in the mane, a coin at every step, turquoise beads between."""
        st = self.st
        for g, (s, wd, droop, m) in enumerate(((0.46, 0.38, 0.10, 7), (0.66, 0.58, 0.10, 11), (0.88, 0.56, 0.08, 9))):
            t = np.linspace(-wd, wd, m * 2 + 1)
            p, n = self.nk(s - 0.18 * np.abs(t) ** 2, t, 0.02)
            st.tube(f"garland{g}", p[::2], 0.016, "canvas", "cord", self.b_neck, "Monety", sides=3, share="garland", cap=False)
            for j in range(m):
                q, nn = p[j * 2 + 1], n[j * 2 + 1]
                r = 0.058 + 0.016 * (j % 3 == 1)
                dn = unit(V(0, -1, 0.1) - nn * (V(0, -1, 0.1) @ nn))
                self.coin(f"coin{g}{j}", q + dn * r * 1.0 + nn * 0.02, nn + V(0, 0.15, 0), r, self.rigid(q, self.neck_skin, 12), "Monety", up=-dn)

    # ------------------------------------------------------------------------------------------------ legs
    def limb(self, sd, front):
        """A smooth sleeve round one leg: rows up, angles round (0 = forward)."""
        m, p = self.st.m, self.st.m.pos
        a, b = ((V(0.85, 0.45, -1.52), V(0.87, 1.56, -1.37)) if front else (V(1.12, 0.38, 1.43), V(0.92, 1.18, 1.65)))
        a, b = a * [sd, 1, 1] + V(CX * 0.7, 0, 0), b * [sd, 1, 1] + V(CX * 0.7, 0, 0)
        mask = (np.sign(p[:, 0] - CX) == sd) & (p[:, 1] < 1.9) & ((p[:, 2] < 0) == front)
        nv, nu = 24, 32
        s, t = np.linspace(0, 1, nv), np.linspace(0, 2 * math.pi, nu)
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.stack([np.sin(t), 0 * t, -np.cos(t)], -1), (nv, nu, 3))
        return L.Shell(m, L.face_mask(m, mask), org, d, reach=0.7, soft=1.0), mask & (p[:, 1] > 0.5)

    # height along the leg and distance from it, front leg and hind leg: the top closes in on the leg
    GREAVE = {True: ((0.22, 0.055), (0.50, 0.044), (0.78, 0.036)), False: ((0.36, 0.040), (0.56, 0.030), (0.74, 0.026))}

    def greaves(self):
        st = self.st
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                t = np.linspace(-0.38, 0.38, 9)  # straps close it behind, over the lion's feathers
                pt = np.cos(t * 2 * math.pi)
                hs = self.GREAVE[front]
                rows = np.array([sh.at(h + (0.10 * np.clip(pt, 0, 1) ** 3 if h > 0.7 else 0) - (0.03 * pt if h < 0.4 else 0), t % 1.0, o) for h, o in hs])
                c = rows.reshape(-1, 3).mean(0) + V(0, 0, 0.12)
                b = self.rigid(c, skin, 60)
                nn = unit((rows - rows.mean(1, keepdims=True) + V(0, 0, -0.12)) * [1, 0, 1])
                rows, nn = B.beaded(rows, nn, bottom=False, top=True)
                st.plate(f"greave{sd}{front}", rows, "brassp", "greave", b, "Nagolenniki", nn, thick=0.115, roll=0.016,  # (turned in to the leg all round)
                         share=f"greave{front}", dens=1.0)
                for y in ((0.30, 0.67) if front else (0.42, 0.65)):  # two straps close it behind
                    tt = np.linspace(0.34, 0.66, 7)
                    p = np.array([sh.at(y + dy, tt, 0.030) for dy in (-0.085, 0.085)])
                    st.plate(f"grstrap{sd}{front}{y}", p, "hide", "strap", b, "Paski", unit((p - c) * [1, 0, 1]), thick=0.035, sides="tb", share="grstrap", dens=0.9)
                    st.grid(f"grstrapin{sd}{front}{y}", p - unit((p - c) * [1, 0, 1]) * 0.035, "hide", "strap", b, "Paski", inside=p.reshape(-1, 3).mean(0) + V(0, 0, 9), share="grstrapin", dens=0.4)
                for j, tt in enumerate((-0.14, 0.0, 0.14) if front else (0.36, 0.5, 0.64)):  # bells on the outer strap
                    q = sh.at((0.17 if front else 0.31), (tt + 0.25 * sd * (0.35 if front else -0.35)) % 1.0, 0.030)
                    self.bell(f"bell{sd}{front}{j}", q + V(0, 0.05, 0), V(0, -1, 0), 0.060, b, "Dzwonki")

    # ------------------------------------------------------------------------------------------------ croup
    def crupper(self):
        """Four brass lames across the croup, laced plates on each, the front one over the next; studded tongues at the
        ends. Cut round the root of the tail."""
        st = self.st
        t = np.linspace(-1, 1, 17)
        for k in range(4):
            v0, v1 = 0.05 + 0.215 * k, 0.05 + 0.215 * k + 0.30
            wd = (0.80, 0.86, 0.84, 0.76)[k]
            rows, nn = [], []
            for a, off in ((1.0, 0.125), (0.5, 0.09), (0.0, 0.045)):
                v = v0 + (v1 - v0) * a
                cut = -0.17 * np.exp(-(t / 0.13) ** 2) * a if k == 3 else 0.02 * np.exp(-(t / 0.10) ** 2) * a
                p, n = self.cr(np.minimum(v + cut - 0.03 * np.abs(t) ** 3 * a, 1.0), t * wd, off)
                rows.append(p)
                nn.append(n)
            rows, nn = np.array(rows), np.array(nn)
            st.plate(f"crup{k}", rows, "brassp", "croup%d" % k, self.b_croup, "Zad", nn, thick=0.045, roll=0.012, sides="blr", dens=1.1)
            for sd in (-1, 1):
                for j, f in enumerate((0.25, 0.62, 0.95)):
                    p, n = self.cr(v0 + (v1 - v0) * f, sd * (wd - 0.05), 0.05)
                    q, _ = self.cr(v0 + (v1 - v0) * f, sd * (wd + 0.05), 0.05)
                    self.tongue(f"crtongue{k}{sd}{j}", p, n, q - p, 0.165, 0.36 - 0.03 * (j % 2), self.rigid(p, self.croup_skin), "Zad")

    def quilted(self):
        """v1a: a quilted canvas croup with brass discs."""
        st = self.st
        v, t = np.linspace(0.03, 1.0, 8), np.linspace(-0.88, 0.88, 17)
        P0, N = self.cr(v[:, None] - 0.16 * np.exp(-(t[None] / 0.12) ** 2) * v[:, None] ** 4, t[None], 0.05)
        st.plate("quilt", P0[::-1], "canvas", "quilt", self.b_croup, "Zad", N[::-1], thick=0.05, dens=0.9)
        for sd in (-1, 1):
            for j, (vv, tt) in enumerate(((0.2, 0.55), (0.5, 0.55), (0.8, 0.55), (0.35, 0.76), (0.65, 0.76))):
                p, n = self.cr(vv, tt * sd, 0.06)
                self.disc(f"discq{sd}{j}", p, n, 0.115, "plaque", self.rigid(p, self.croup_skin), "Zad", th=0.03, dome=0.03)
                st.pieces[-1].share = "plaque"
            for j, vv in enumerate(np.linspace(0.08, 0.94, 7)):
                p, n = self.cr(vv, 0.86 * sd, 0.06)
                q, _ = self.cr(vv, 0.95 * sd, 0.06)
                self.tassel(f"tasselq{sd}{j}", p, q - p, 0.26, self.rigid(p, self.croup_skin), "Fredzle")

    def rolls(self):
        """Two rolled rugs across the croup, strapped, their ends in view on both sides."""
        st = self.st
        for i, (v, r, half, y, sty) in enumerate(((0.40, 0.155, 1.16, 0.0, "rolla"), (0.66, 0.115, 0.66, 0.0, "rollb"))):
            c0, _ = self.cr(v, 0.0, 0.15 + r)
            x = np.array([-1, -0.7, -0.42, -0.2, 0, 0.2, 0.42, 0.7, 1]) if i else np.linspace(-1, 1, 7)
            run = lambda x: np.stack([CX + half * x, c0[1] - 0.10 * np.abs(x) ** 2.2, np.full(len(x), c0[2])], -1)  # noqa: B023,E731
            if i:
                run = lambda x: self.low_rug(x, half)  # noqa: B023,E731
            c = run(x)
            b = self.rigid(V(CX, 3.2, 1.45), self.croup_skin, 40) if i else self.b_saddle  # the front one carries the sails
            self.ringed(f"roll{i}", c, V(1, 0, 0), [r * k for k in ((0.94, 1, 1.02, 1, 1, 1, 1.02, 1, 0.94) if i else (0.94, 1, 1.02, 1.0, 1.02, 1, 0.94))], "canvas", sty, b, "Dywany", cols=9)
            for e, sd in ((0, -1), (-1, 1)):
                a = unit(c[e] - c[1 if e == 0 else -2])
                u = unit(np.cross(V(0, 0, 1), a))
                w = np.cross(a, u)
                rim = np.array([c[e] + (u * math.cos(q) + w * math.sin(q)) * r * 0.94 for q in np.linspace(0, 2 * math.pi, 10)[:-1]])
                # a flat end, painted as one spiral
                g = np.linspace(-1, 1, 4)
                rows = [[c[e] + (w * p * math.sqrt(1 - q * q / 2) + u * q * math.sqrt(1 - p * p / 2)) * r * 0.95 + a * 0.004 for p in g] for q in g]
                st.grid(f"rollend{i}{sd}", np.array(rows), "canvas", "rollend", b, "Dywany", uv="norm", share="rollend", inside=c[e] - a, dens=1.3)
                del rim
                q, q1 = run(np.array([(0.45 if i else 0.40) * sd, (0.45 if i else 0.40) * sd + 0.01]))  # straps
                d = unit(q1 - q)
                y = unit(V(0, 1, 0) - d * d[1])
                w = np.cross(d, y)
                ring = [[q + d * dx + (y * math.cos(h) + w * math.sin(h)) * (r + 0.022) for h in np.linspace(0, 2 * math.pi, 10)[:-1]] for dx in (-0.045, 0.045)]
                st.grid(f"rollstrap{i}{sd}", np.array(ring), "hide", "strap", b, "Dywany", closed=True, share="rollstrap", inside=q, dens=0.8)
                out = unit(V(0, -0.15, 1.0) if i else V(0, 0.55, 0.85))
                self.buckle(f"rollb{i}{sd}", q + out * (r + 0.03), out, d, 0.12 if not i else 0.105, b, "Dywany")

    @staticmethod
    def low_rug(x, half):
        """The lower rug bends round the rump over the root of the tail and hangs a little crooked. The run was searched so that
        in all 18 poses it lies clear of the hem and of every hanging leaf of the `straznik_lasu` cloak, of the tail and
        of the crupper (at most 0.06 off it)."""
        return np.stack([CX + half * x, 3.324 - 0.62 * (np.sqrt(x * x + 0.04) - 0.2) + 0.13 * x, 1.80 + 0.068 * x * x - 0.07 * x], -1)

    # ------------------------------------------------------------------------------------------------ the tent
    def sheet(self, name, P0, bind, drop, tassels, face=(0, 1, 0.4), share=None):
        """Canvas with a seen underside: the grid, its back, tassels along `drop` (a list of points and directions)."""
        N = L.grid_normals(P0, V(*face))
        fold = np.zeros(P0.shape[:2])
        self.st.plate(name, P0, "canvas", "canvas", bind, "Zagiel", N, thick=0.03, sides="tblr", fold=np.pad(fold, 1), dens=0.95, share=share)
        self.st.grid(name + "_in", P0 - N * 0.03, "canvas", "canvasin", bind, "Zagiel", inside=P0.reshape(-1, 3).mean(0) + unit(V(*face)) * 5,
                     dens=0.95 if share else 0.5, share="canvasin")
        for j, (p, d) in enumerate(tassels):
            self.tassel(f"tasselt{name}{j}", p, d, drop, bind, "Fredzle")

    def tent_roof(self):
        """v1a: a lean-to from the cantle back over the rugs on five ribs."""
        b = self.b_saddle
        t, s = np.linspace(-1, 1, 11), np.linspace(0, 1, 6)
        rib = np.cos(t * 2 * math.pi) * 0.5 + 0.5  # 1 on the ribs
        P0 = np.zeros((6, 11, 3))
        for j, q in enumerate(s):
            w = 0.78 + 0.92 * q ** 0.8
            y = 4.24 - 0.62 * q - 0.10 * np.abs(t) ** 2 + 0.16 * q * np.abs(t) ** 3 + 0.06 * rib * np.sin(q * math.pi * 0.8)
            P0[j] = np.stack([0.03 + w * t, y - 0.07 * (1 - rib) * q, 1.24 + 0.98 * q - 0.12 * np.abs(t) ** 2 * q + 0.05 * rib * q], -1)
        self.sheet("roof", P0[::-1], b, 0.22, [(P0[-1][i] + V(0, -0.02, 0), V(0, -1, 0.1)) for i in range(11)] +
                   [(P0[j][e] + V(0, -0.02, 0), V(0, -1, 0)) for j in (2, 3, 4) for e in (0, -1)])
        for i in (0, 2, 5, 8, 10):
            path = P0[:, i] - V(0, 0.05, 0)
            self.st.tube(f"rib{i}", np.concatenate([path[::2], path[-1:] + unit(path[-1] - path[-2]) * 0.12]), 0.03, "hide", "pole", b, "Zagiel", sides=4, share="rib")

    # each sail's three poles: from the end of the rug, how it bends, its tip
    ROOT = (1.20, 3.43, 1.04)
    RIBS = (((2.36, 3.30, 0.96), (2.26, 4.56, 0.74)), ((2.40, 3.12, 1.45), (2.50, 4.20, 1.66)), ((2.16, 2.85, 1.66), (2.38, 3.50, 2.16)))

    def tent_wings(self):
        """The tent parted in two sails. Three bent poles come out of each end of the front rug, pass low under the capes and
        rise beside them, the canvas stretched between: a trough that fills upward, clear of the widest cape (`straznik_lasu`:
        |x| 1.92 at y 3.5-4.2, z 0.6-1.7) and the longest (`wladca_nocy`: 1.64 to z 3)."""
        b, root = self.b_saddle, V(*self.ROOT)
        E, T = np.array([r[0] for r in self.RIBS]), np.array([r[1] for r in self.RIBS])
        f = np.linspace(0, 1, 9)
        mid = np.abs(np.sin(f * 2 * math.pi))  # 0 on the poles, 1 half way
        w = np.stack([(1 - f) * (1 - 2 * f), 4 * f * (1 - f), f * (2 * f - 1)], -1)  # a smooth curve through the three
        e, t = w @ E, w @ T

        def at(h):
            h = np.asarray(h, float)[:, None, None]
            return (1 - h) ** 2 * root + 2 * h * (1 - h) * e + h ** 2 * t
        r = np.array([0.13, 0.30, 0.47, 0.64, 0.82, 1.0])
        P0 = at(r)
        P0[-1] -= (P0[-1] - P0[-2]) * (0.10 * mid)[:, None]  # hardly an arc: a hem laced to a batten
        N = L.grid_normals(P0, V(0.7, -0.7, 0))
        P0 = P0 + N * (0.075 * mid * np.sin(np.pi * np.minimum(r, 0.85))[:, None])[..., None]  # filled by the wind
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            tas = [(P0[-1, i] * m, V(0, -1, 0.1)) for i in range(1, 8)]
            self.sheet(f"wing{sd}", (P0 * m)[::-1, ::-sd], b, 0.19, tas, V(0.7 * sd, -0.7, 0), "sail")
            for i, c in enumerate((0, 4, 8)):
                q = at([0.0, 0.16, 0.36, 0.56, 0.78, 1.0, 1.05])[:, c] * m
                q[1:-1] -= np.array([np.interp(k, r, N[:, c, x] * m[x]) for k in (0.16, 0.36, 0.56, 0.78, 1.0) for x in range(3)]).reshape(-1, 3) * 0.052
                self.st.tube(f"pole{i}{sd}", q, lambda t: 0.044 - 0.014 * t, "hide", "pole", b, "Zagiel", sides=5, share="pole")
                d = unit(q[-1] - q[-2])
                x = unit(np.cross(d, V(0, 1, 0.1)))
                y = np.cross(d, x)
                rows = [[q[-1] + d * o + (x * math.cos(g) + y * math.sin(g)) * k for g in np.linspace(0, 2 * math.pi, 7)[:-1]] for o, k in ((-0.07, 0.040), (0.0, 0.052), (0.05, 0.026))]
                self.st.grid(f"spike{i}{sd}", np.array(rows), "nail", "nail", b, "Zagiel", closed=True, uv="norm", share="spike", inside=q[-1],
                             caps=(None, q[-1] + d * 0.12))
            # a batten along the hem, from pole to pole: a sail on a frame, not a wing
            q = at([0.985])[0] * m - N[-1] * m * 0.035
            self.st.tube(f"batten{sd}", q, 0.026, "hide", "pole", b, "Zagiel", sides=4, share="batten", cap=False)
            # the brass socket in the rug's end that holds the poles
            d = unit(V(1, -0.10, 0.02))
            self.ringed(f"socket{sd}", np.array([root - d * 0.06, root + d * 0.07]) * m, V(1, 0, 0), [0.105, 0.085], "nail", "nail", b, "Zagiel", cols=8, share="socket")
            # a guy rope from the last pole forward and down to the edge of the crupper, under the capes
            c = T[2] * m
            g, _ = self.cr(0.12, 0.78 * sd, 0.12)
            self.st.tube(f"guy{sd}", [c, (c + g) / 2 - V(0, 0.05, 0), g], 0.014, "canvas", "cord", b, "Zagiel", sides=3, share="guy", cap=False)

    def signature(self):
        self.pauldrons()
        self.breast()
        self.mask()
        self.coins()
        self.greaves()
        if self.roof:
            self.quilted()
            self.tent_roof()
        else:
            self.crupper()
            self.tent_wings()
        self.rolls()


if __name__ == "__main__":
    B.run(DesertLion, styles, "gear_mountskin_lion_desert", "Lew Pustyni", "art/mounts/gear/gear_mountskin_lion_desert.glb", "v4")
