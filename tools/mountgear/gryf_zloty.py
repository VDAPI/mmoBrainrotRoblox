"""Zloty Gryf (postac.gryf_czaprak, mountskin_griffin_gold): the king's own griffin. Signature: gilt blades slid over the
long feathers of both wings and gilt hoops on their bend, so the wings themselves are armed; the rider's cape never hides
them. Crimson velvet in folds and gilt feathers over the croup, a breastplate under the hackle, a chain of office, a crown.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I gryf_zloty.py --variant v4 --out DIR [--only measure | sheet,close,...] [--fast]

Variants: v1a (chosen, grown into v4) = the armed wings; v1b = a second pair of gilt wings spread from the haunches. Saddle,
cloth, girth, stirrups and the sheaths come from gryf_baza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import gryf_baza as B  # noqa: E402
from gryf_baza import CRIMSON, CRIMSON_D, GOLD, GriffinSet, ZL, gold, lay_enamel, lay_sheen, lay_vane  # noqa: E402

RUBY = "#7E0A15"


def styles():
    st = B.base_styles()
    for k in range(3):
        st["plume%d" % k] = gold(60 + k, [lay_vane(9 + k, 0.8, 0.020, 0.45, worn=0.5, seed=60 + k)], None, 1, 8, dens=1.3, sheen=("v", 0.30, 0.14, 0.45))
        st["hoop%d" % k] = gold(70 + k, [lay_enamel(0.44, 0.60, seed=k)] if k == 0 else [lay_vane(7, 0.5, 0.020, 0.32, worn=0.85, seed=70 + k)], dict(where="bottom", offset=0.05, spacing=0.11), 3, 16)
        st["breast%d" % k] = gold(30 + k, [lay_scallop()], dict(where="bottom", offset=0.10, spacing=0.15, size=(0.020, 0.030)), 5, 30)
        st["pauld%d" % k] = gold(40 + k, [lay_flutes(9)] if k == 0 else [lay_scallop()], dict(where="bottom", offset=0.10, spacing=0.14, size=(0.018, 0.027)), 5, 24)
    # the top lame: cut grooves, seven rivets along its lower trim and one dent; nothing else may cloud it
    st["breast0"] = gold(30, [lay_grooves(), lay_blow()], None, 0, 12, patina=0.16)
    st["mantle"] = dict(kind="cloth", col=CRIMSON, weave=0.05, weave_period=0.028, mottle=0.12, slub=0.03, fold_amount=0.75, layers=[
        B.lay_velvet(9), B.lay_border(0.19), ZL.lay_wear(0.20, 0.10)])
    st["crown"] = gold(50, [lay_sheen("v", 0.7, 0.2, 0.5), lay_enamel(0.10, 0.32, seed=4)], None, 1, 8, sheen=None, dens=1.5)
    st["gem"] = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0, col=RUBY, mottle=0.25, layers=[
        L.lay_grad([(0, "#2E0408"), (0.60, RUBY), (0.92, "#961422"), (1, "#C9444C")])])
    st["boss"] = gold(51, [lay_laurel()], None, 0, 5, dens=1.6)
    st["medal"] = gold(52, [lay_laurel()], None, 0, 4, dens=1.6)
    st["coin"] = gold(56, [lay_laurel(9)], None, 0, 3, dens=1.4)
    st["chain"] = gold(53, [], None, 0, 4, sheen=None, col="#8A6424")
    st["greave"] = gold(54, [lay_flutes(5), lay_enamel(0.78, 0.90, seed=5)], dict(where="bottom", offset=0.05, spacing=0.10), 4, 22)
    st["tailring"] = gold(55, [lay_enamel(0.35, 0.65, seed=6)], None, 0, 5, sheen=None)
    return st


def lay_flutes(n=11):
    """Flutes fanned up from the lower middle, as on a parade cuirass."""
    def f(cv):
        x, y = cv.su / cv.W, cv.sv / cv.H
        a = np.arctan2(x, y + 0.75) / 0.60 * n
        g = np.abs(a - np.round(a)) * 2
        on = smooth(0.24, 0.32, y) * smooth(0.92, 0.80, y)
        cv.mul(1 + on * (0.20 - 0.62 * g ** 4))
        cv.img = L.mix(cv.img, B.GOLD_E, on * np.exp(-(g / 0.20) ** 2) * 0.45)
        cv.hgt = cv.hgt + on * 1.2 * (1 - g ** 2)
        for q in (0.22, 0.94):
            k = np.exp(-((y - q) * cv.H / 0.012) ** 2)
            cv.img = L.mix(cv.img, B.GOLD_E, k * 0.7)
            cv.hgt = cv.hgt + k
    return f


def lay_grooves(n=20, rivets=7):
    """Straight grooves cut into a broad plate, a little fanned: a thin dark line with a bright lip on its lit side, smooth
    metal between; a plain trim below, set off by a raised wire, with a few big rivets."""
    def f(cv):
        x, y = cv.su / cv.W, cv.sv / cv.H
        a = x / (0.86 + 0.20 * y) * n + 0.5
        g = (a - np.round(a)) * cv.W / n  # studs from the nearest groove
        on = smooth(0.29, 0.32, y) * smooth(0.90, 0.87, y) * smooth(0.045, 0.06, cv.edge)
        cut = np.exp(-(g / 0.011) ** 2)
        lip = np.exp(-((g + 0.021) / 0.009) ** 2)
        cv.mul(1 + on * (0.12 * np.cos(g * n / cv.W * 2 * math.pi) - 0.78 * cut))
        cv.img = L.mix(cv.img, B.GOLD_E, on * lip * 0.65)
        cv.hgt = cv.hgt + on * (0.6 * lip - 1.6 * cut)
        for q in (0.25, 0.93):
            k = np.exp(-((y - q) * cv.H / 0.014) ** 2)
            cv.mul(1 - 0.55 * np.exp(-((y - q) * cv.H + 0.028) ** 2 / 0.012 ** 2))
            cv.img = L.mix(cv.img, B.GOLD_E, k * 0.75)
            cv.hgt = cv.hgt + k
        for i in range(rivets):
            u, v = cv.su - (i - (rivets - 1) / 2) / (rivets - 1) * 2 * (cv.half_at(0.125 * cv.H) - 0.10), cv.sv - 0.125 * cv.H
            r = np.hypot(u, v) / 0.042
            cv.mul(1 - 0.60 * np.exp(-((r - 1.25) / 0.30) ** 2))
            k = smooth(1.05, 0.9, r)
            cv.img = L.mix(cv.img, "#D9AC4C", k * 0.95)
            cv.img = L.mix(cv.img, "#FFF0BE", k * np.exp(-np.hypot(u + 0.010, v - 0.012) ** 2 / 0.014 ** 2) * 0.9)
            cv.hgt = cv.hgt + 2.0 * k * np.sqrt(np.clip(1 - r * r, 0, 1))
    return f


def lay_blow(x=0.46, y=0.60, r=0.155):
    """One old blow that was never beaten out: a deep dent."""
    def f(cv):
        a, b = cv.su - x * cv.W / 2, cv.sv - y * cv.H
        d = np.hypot(a, b * 1.25) / r
        g = np.exp(-(d ** 2) * 1.8)
        cv.mul(1 - 0.85 * g * (0.62 + 0.8 * np.clip(b / r * 1.4, -1, 1)))
        cv.img = L.mix(cv.img, B.GOLD_E, np.exp(-((d - 1.0) / 0.13) ** 2) * (b < 0) * 0.85)
        cv.hgt = cv.hgt - 2.2 * g
    return f


def lay_scallop(w=0.17):
    """A row of short beaten feathers along the lower half of a lame."""
    def f(cv):
        n = max(3, int(round(cv.W / w)))
        for row, (v0, v1) in enumerate(((0.44, 0.86), (0.16, 0.62))):
            x = cv.U * n + 0.5 * row
            a = (x - np.floor(x) - 0.5) * 2
            v = (cv.V - v0) / (v1 - v0)
            low = 0.30 * np.abs(a) ** 2.2
            on = (v > low) & (v < 1)
            sh = np.exp(-((v - low + 0.05) / 0.05) ** 2) * (v < low)
            cv.mul(1 - 0.55 * sh)
            t = np.where(on, 0.58 + 0.60 * (1 - v), 1.0)
            cv.mul(t * np.where(on, 1 - 0.55 * np.exp(-((1 - np.abs(a)) / 0.10) ** 2), 1))
            cv.img = L.mix(cv.img, B.GOLD_E, on * (np.exp(-((v - low - 0.06) / 0.05) ** 2) * 0.75 + np.exp(-(a / 0.09) ** 2) * 0.35))
            cv.hgt = np.where(on, 1.0 - 0.7 * v + 0.4 * np.exp(-(a / 0.1) ** 2), cv.hgt)
    return f


def lay_laurel(n=12):
    """A wreath beaten round the middle."""
    def f(cv):
        x, y = cv.su / cv.W * 2, (cv.V - 0.5) * 2
        r, a = np.hypot(x, y), np.arctan2(y, x) / (2 * math.pi) * n
        g = (a - np.round(a)) * 2
        m = 1 - smooth(0.8, 1.05, np.hypot(g / 0.8, (r - 0.70 - 0.10 * g) / 0.17))
        cv.mul(np.where(r < 0.93, 0.62, 1.0))
        cv.img = L.mix(cv.img, B.GOLD_E, m * 0.8)
        cv.hgt = cv.hgt + 1.4 * m
    return f


class GoldGriffin(GriffinSet):
    def __init__(self, variant):
        super().__init__()
        self.b = variant == "v1b"
        self.rough = variant.startswith("v1")

    # ------------------------------------------------------------------------------------------------ feathers of gilt sheet
    def plume(self, name, p, n, d, w, ln, bind, part, k=0, curl=0.10, keel=0.035, cols=3):
        """One beaten feather: keeled, pointed, its tip curling up off what it lies on; a real turned edge."""
        n = unit(n)
        d = unit(d - n * (d @ n))
        s = unit(np.cross(n, d))
        rows = []
        for a, half in ((1.0, 0.05), (0.90, 0.48), (0.70, 0.88), (0.38, 1.0), (0.0, 0.80)):
            c = p + d * ln * a + n * (curl * a ** 2.5)
            e = np.linspace(-1, 1, cols)
            rows.append([c + s * w / 2 * half * q + n * keel * (1 - abs(q)) * (1 if a < 1 else 0.3) for q in e])
        rows = np.array(rows)
        self.st.plate(name, rows, "goldp", "plume%d" % k, bind, part, np.broadcast_to(n, rows.shape), thick=0.032, sides="lr", uv="norm", share="plume%d" % k, dens=1.3)

    def mantle(self):
        """Crimson velvet over the croup, cut round the tail: it lies close on the back and breaks into folds that deepen
        toward the hem; inside, a second face, so the open folds are not paper."""
        st = self.st
        v, t = np.linspace(0.05, 1.0, 12), np.linspace(-1, 1, 31)
        T, U = t[None], v[:, None]
        side = 0.70 + 0.05 * np.sin(v * math.pi)[:, None]
        cut = -0.30 * np.exp(-(T / 0.13) ** 2) * U ** 3
        far = np.maximum(smooth(0.35, 1.0, np.abs(T)), 0.55 * smooth(0.45, 1.0, U))
        wave = 0.5 + 0.5 * np.cos((T * 7.5 + 0.55 * U * np.sign(T)) * 2 * math.pi) * smooth(0.0, 0.25, U)
        wave = np.where(np.abs(T) > 0.55, 0.5 + 0.5 * np.cos((U * 4.2 + 0.30 * np.abs(T)) * 2 * math.pi), wave)
        off = 0.045 - 0.03 * smooth(0.25, 0.0, U) * smooth(0.3, 0.5, np.abs(T)) + far * (0.03 + 0.115 * wave) * smooth(0.0, 0.25, U)
        P0, N = self.cr(np.clip(U + cut - 0.02, 0, 1), T * side, off)
        N = L.grid_normals(P0, N.reshape(-1, 3).mean(0))
        fold = far * (1 - wave) * 0.9
        for j, i in enumerate((0, 6, 12, 18, 24, 30) if not self.rough else ()):  # gilt tassels where the hem hangs lowest
            e = P0[-1, i] + N[-1, i] * 0.01
            self.tassel(f"tassel{j}", e + V(0, 0.03, 0), V(0, -1, 0.05), 0.24, self.rigid(e, self.croup_skin), "Fredzle", sides=5)
        st.plate("mantle", P0[::-1], "velvet", "mantle", self.b_croup, "Plaszcz", N[::-1], thick=0.035, dens=0.95, fold=np.pad(fold[::-1], 1, mode="edge"))

    def crupper(self):
        """Gilt feathers over the velvet, three rows down the spine and out over the hips, as folded coverts."""
        rows = ((0.86, (-0.20, 0.20), 0.50, 0.40), (0.72, (-0.36, -0.12, 0.12, 0.36), 0.60, 0.42), (0.58, (-0.50, -0.26, 0.0, 0.26, 0.50), 0.62, 0.44),
                (0.45, (-0.62, -0.40, -0.19, 0.0, 0.19, 0.40, 0.62), 0.58, 0.40))
        for r, (v, ts, ln, w) in enumerate(rows):
            for j, t in enumerate(ts):
                p, n = self.cr(v - 0.42 * abs(t) ** 1.5, t, 0.085 + 0.022 * r + 0.05 * abs(t))
                q, _ = self.cr(min(1.0, v + 0.30 - 0.42 * abs(t) ** 1.5), t * 1.35, 0.10)
                self.plume(f"plume{r}{j}", p, n + unit(q - p) * 0.12, q - p, w, ln, self.rigid(p, self.croup_skin), "Zad", (r + j) % 3, 0.06)

    def hips(self):
        """v1b: the second wings: a fan of long gilt feathers from a boss on each haunch, out past the cape."""
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            p, n = self.cr(0.36, 0.62 * sd, 0.10)
            b = self.rigid(p, self.croup_skin, 40)
            for j, (x, y, z, ln) in enumerate(((0.62, 0.40, 0.70, 0.95), (0.62, 0.18, 0.80, 1.10), (0.55, -0.05, 0.85, 1.15), (0.45, -0.30, 0.82, 1.05), (0.34, -0.55, 0.72, 0.90))):
                self.plume(f"hip{sd}{j}", p + n * (0.10 - 0.015 * j), V(0.75 * sd, 0.35 + 0.1 * j, -0.35), V(x, y, z) * m, 0.30, ln, b, "Piora", j % 3, 0.18)
            self.disc(f"bosship{sd}", p + n * 0.10, n, 0.24, "boss", b, "Piora")

    # ------------------------------------------------------------------------------------------------ wings
    def hoops(self):
        """Gilt lames over the bend of the wing, each over the next, from above the rider's hand out to the first feathers; well
        above the root, on the wing's own bone."""
        st = self.st
        path = np.array([V(0.92, 4.95, -0.62), V(1.12, 5.22, -0.50), V(1.36, 5.24, -0.24), V(1.58, 5.12, 0.08), V(1.72, 4.98, 0.38)])
        s = np.linspace(0, 1, 26)
        x = np.linspace(0, 1, len(path))
        c = np.stack([np.interp(s, x, path[:, k]) for k in range(3)], -1)
        for _ in range(6):
            c[1:-1] = (c[:-2] + c[2:] + 2 * c[1:-1]) / 4
        ax = unit(np.gradient(c, axis=0))
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            up = V(0.35, 0.80, -0.75)
            e1 = unit(up - ax * (ax @ up)[:, None])
            e2 = np.cross(ax, e1)
            th = np.radians(np.linspace(-120, 120, 40))
            d = (np.cos(th)[None, :, None] * e1[:, None] + np.sin(th)[None, :, None] * e2[:, None]) * m
            sh = L.Shell(st.m, L.face_mask(st.m, self.wings), np.repeat((c * m)[:, None], 40, 1), d, reach=0.9, soft=1.0)
            # one smooth sheet over all the feathers of the bend: low waves round and along, lifted until nothing stands out
            S, T = np.meshgrid(s, np.linspace(-120, 120, 40), indexing="ij")
            basis = lambda a, b: np.stack([a ** i * f for i in range(4) for f in (1 + 0 * b, np.cos(np.radians(b)), np.sin(np.radians(b)), np.cos(np.radians(2 * b)), np.sin(np.radians(2 * b)))], -1)  # noqa: E731
            on = np.abs(T) < 84
            q = np.linalg.lstsq(basis(S[on], T[on]), sh.R[on], rcond=None)[0]
            fit = basis(S, T) @ q
            lift = np.array([max(0.0, (sh.R - fit)[max(0, i - 3):i + 4][on[max(0, i - 3):i + 4]].max()) for i in range(26)])
            for _ in range(8):
                lift[1:-1] = np.maximum(lift[1:-1], (lift[:-2] + lift[2:]) / 2)
            sh.R = fit + lift[:, None]
            for k, (a, z, w) in enumerate(self.HOOPS):
                u = 0.5 + np.linspace(-w, w, 9) / 240
                q = np.linspace(-1, 1, 9)
                rows, nn = [], []
                for f, off in ((1.0, 0.075), (0.5, 0.045), (0.0, 0.012)):  # each start lies under the end of the one before
                    v = a + (z - a) * f + 0.04 * (f - 0.0) * (1 - q ** 2)
                    rows.append(sh.at(v, u, off))
                    nn.append(sh.n(v, u))
                rows, nn = np.array(rows), np.array(nn)
                st.plate(f"hoop{k}{sd}", rows[:, ::sd], "goldp", "hoop%d" % (k % 3), self.b_wing[sd], "Skrzydla", nn[:, ::sd], thick=0.04, roll=0.0, sides="tblr" if k == 0 else "blr",
                         uv="norm", share="hoop%d" % (k % 3) if k % 3 else "hoopa", dens=1.0)

    HOOPS = ((0.03, 0.32, 72), (0.24, 0.56, 76), (0.48, 0.79, 74), (0.71, 0.97, 64))

    # ------------------------------------------------------------------------------------------------ chest and shoulders
    def breast(self):
        """Three thick gilt lames hung under the hackle, the top one fluted, a wreath with a small ruby; a deep dent by it."""
        st = self.st
        q = np.linspace(-1, 1, 15)
        org = V(0, 0, -1.60)

        def curve(y, a, off):
            """The chest at heights y and angles a, its feather ends ironed out along the row."""
            full = np.linspace(-80, 80, 33)
            r = np.zeros_like(y)
            for i in np.ndindex(y.shape):
                f, _ = self.ch(np.full(33, y[i]), full)
                rr = np.linalg.norm((f - org)[:, [0, 2]], axis=1)
                c = np.polyfit((full / 80) ** 2, rr, 3)  # the same on both sides
                fit = np.polyval(c, (full / 80) ** 2)
                r[i] = np.polyval(c, (a[i] / 80) ** 2) + max(0, np.percentile(rr - fit, 85)) + off
            t = np.radians(a)
            return np.stack([np.sin(t) * r, y, org[2] - np.cos(t) * r], -1), np.stack([np.sin(t), 0 * t, -np.cos(t)], -1)
        for k, (y1, y0, w1, w0) in enumerate(((3.16, 2.38, 72, 54), (2.54, 2.04, 45, 37), (2.20, 1.74, 38, 29))):
            f = np.array([0.0, 0.5, 1.0])[:, None]
            y = y0 + (y1 - y0) * f + (0.10 * np.abs(q) ** 2 - 0.05 * np.exp(-(q / 0.14) ** 2))[None] * (1 - f)
            rows, nn = curve(y, q[None] * (w0 + (w1 - w0) * f), 0.0)
            nn = unit(nn + V(0, -0.35, 0) * (y < 2.1)[..., None])
            rows = rows + nn * (np.array([0.115, 0.115, 0.03 if k == 0 else 0.045])[:, None, None] - 0.006 * k + (0.02 if k == 1 else 0))
            if k == 0:
                rows[1, 10] -= nn[1, 10] * 0.055  # the dent
                rows[1, [9, 11]] -= nn[1, [9, 11]] * 0.02
            if k == 2:
                rows[0, :, 2] += 0.07  # the last lame turns in under the breast
            if k == 0:
                self.breastplate = rows.copy(), nn  # (the chain of office rests on it)
            st.plate(f"breast{k}", rows, "goldp", "breast%d" % k, self.b_chest, "Napiersnik", nn, thick=0.075, roll=0.018, sides="blr", dens=1.15)

    def gem(self, name, p, n, r, bind, part):
        n = unit(n)
        x = unit(np.cross(V(0, 1, 0.01), n))
        u = np.cross(n, x)
        rows = [[p + (x * math.cos(q) + u * math.sin(q)) * r * k + n * h for q in np.linspace(0, 2 * math.pi, 7)[:-1]] for k, h in ((1, 0), (0.72, r * 0.55))]
        self.st.grid(name, np.array(rows), "glaze", "gem", bind, part, closed=True, uv="norm", share="gem", inside=p, caps=(None, p + n * r * 0.75), dens=1.5)

    # each lame: rows of (height in the middle, |x| in the middle, |x| at the front and rear edge), front and rear end (z)
    PAULD = ((((3.02, 1.32, 1.06), (3.40, 1.29, 1.02), (3.80, 1.14, 0.90), (4.06, 0.82, 0.70)), -2.14, -0.99),
             (((2.58, 1.32, 1.12), (2.90, 1.27, 1.09), (3.22, 1.18, 1.00)), -2.12, -1.06),
             (((2.18, 1.31, 1.10), (2.50, 1.26, 1.10), (2.80, 1.18, 1.04)), -2.04, -1.07))

    @staticmethod
    def half(a, b, q):
        return lambda pos: a(pos) * (1 - q) + b(pos).mean(0) * q

    def pauldrons(self):
        """Three lames a shoulder, one smooth dome: they cover the blue breast straps modelled into the griffin; the rear edge
        stays ahead of the rider's toes, the front one closes in on the hackle."""
        st = self.st
        q = np.linspace(-1, 1, 9)
        for sd in (-1, 1):
            for k, (prof, z0, z1) in enumerate(self.PAULD):
                rows = []
                for i, (y, xm, xe) in enumerate(prof):
                    edge = np.where(q < 0, xe - (0.10 if k == 0 else 0.0), xe)  # the front closes in on the hackle
                    z = (z0 + z1) / 2 + (z1 - z0) / 2 * q * (0.80 if k == 0 and i == 3 else 1)
                    dip = (0.24 if k == 0 else 0.16) * np.abs(q) ** 2.2 - 0.05 * np.exp(-(q / 0.25) ** 2) if i == 0 else -0.14 * np.abs(q) ** 2 * (i / 3) * (k == 0)
                    rows.append(np.stack([sd * (edge + (xm - edge) * (1 - np.abs(q) ** 2.8)), y + dip, z], -1))
                rows = np.array(rows)
                nn = L.grid_normals(rows, V(sd, 0.2, 0))
                b = self.rigid(rows[1, 4] - nn[1, 4] * 0.1, self.shoulder_skin, 40) if k else self.b_strap[sd]
                if k:  # and half with the plate above, so that a raised leg pushes no lame through the next
                    b = self.half(b, self.b_strap[sd], (0, 0.75, 0.50)[k])
                st.plate(f"lame{k}{sd}", rows[:, ::-sd], "goldp", "pauld%d" % k, b, "Naramienniki", nn[:, ::-sd], thick=0.055, roll=0.014, sides="tblr" if k == 0 else "blr", dens=1.1)
                if k == 0:
                    p = rows[1, 4] + nn[1, 4] * 0.01
                    self.disc(f"bossp{sd}", p, nn[1, 4], 0.19, "medal", b, "Naramienniki", dome=0.03)
                    st.pieces[-1].share = "medal"
                    self.gem(f"rubyp{sd}", p + nn[1, 4] * 0.07, nn[1, 4], 0.055, b, "Naramienniki")

    # ------------------------------------------------------------------------------------------------ head and neck
    def crown(self):
        """A coronet round the brow, above the eyes, leaning back with the head: a band and eight points, a ruby in front."""
        st, b = self.st, self.b_head
        a = np.linspace(-180, 180, 17)
        y0 = 5.56 - 0.05 * np.cos(np.radians(a))
        lo, _ = self.bw(y0, a, 0.05)
        out = unit((lo - lo[:-1].mean(0)) * [1, 0, 1])
        pt = np.where(np.arange(17) % 2 == 0, 1.0, 0.0)
        pt[0] = pt[-1] = 1.0
        tall = 0.20 + 0.16 * np.cos(np.radians(a)) * 0.6
        band = lo + V(0, 0.11, 0) + out * 0.015
        top = band + V(0, 1, 0.12) * (tall * pt + 0.02)[:, None] + out * (0.10 * pt)[:, None]
        rows = np.array([lo, band, top])[:, :-1]
        st.grid("crown", rows, "goldp", "crown", b, "Korona", closed=True, uv="norm", dens=1.4, inside=rows.reshape(-1, 3).mean(0), lining=dict(thick=0.03, style="crown", slot="goldp", density=0.7))
        for i in range(0, 16, 2):
            q = top[i] + V(0, 0.02, 0)
            self.coin(f"crownball{i}", q, out[i], 0.034, b, "Korona")
        p = (lo[8] + band[8]) / 2 + out[8] * 0.01
        self.gem("rubyc", p, out[8], 0.07, b, "Korona")

    def office(self):
        """The chain of office on the hackle: medals on a heavy chain, a pendant wreath in front."""
        st = self.st
        a = np.linspace(-128, 128, 33)
        y = 3.72 - 0.50 * np.exp(-(a / 62) ** 2)
        p, n = self.rf(y, a, 0.020)
        for k in range(3):
            p[1:-1] = (p[:-2] + p[2:] + 2 * p[1:-1]) / 4 + n[1:-1] * 0.004
        # the pendant lies on the breastplate, right under its upper edge, and moves with it; the chain runs down to its rim
        rows, nn = self.breastplate
        q, m = (rows[1, 7] * 0.30 + rows[2, 7] * 0.70), unit(nn[1, 7] + nn[2, 7])
        up = unit(V(0, 1, 0) - m * m[1])
        ring = q + up * 0.19 + m * 0.030
        for i, w in ((16, 1.0), (15, 0.62), (17, 0.62), (14, 0.25), (18, 0.25)):
            p[i] = p[i] * (1 - w) + (ring + V(p[i, 0] - ring[0], 0, 0) * (i != 16)) * w
        plate = self.b_chest(q[None])[0]
        near = lambda pos: np.exp(-(np.abs(np.asarray(pos, float)[:, 0]) / 0.16) ** 2)[:, None]  # noqa: E731
        st.tube("chain", p, 0.026, "goldp", "chain", lambda pos: self.b_neck(pos) * (1 - near(pos)) + plate * near(pos), "Lancuch", sides=4, cap=False, dens=0.8)
        for j in range(2, 31, 4):
            b = self.rigid(p[j], self.neck_skin, 24)
            self.coin(f"coin{j}", p[j] + n[j] * 0.03, n[j], 0.105, b, "Lancuch")
        b = lambda pos: np.repeat(plate[None], len(pos), 0)  # noqa: E731
        self.disc("pendant", q - m * 0.022, m, 0.20, "medal", b, "Lancuch", dome=0.03)
        st.pieces[-1].share = "medal"
        self.gem("rubyn", q + m * 0.055, m, 0.07, b, "Lancuch")

    # ------------------------------------------------------------------------------------------------ legs and tail
    def limb(self, sd, front):
        m, p = self.st.m, self.st.m.pos
        a, b = ((V(0.59, 0.42, -1.67), V(0.66, 1.42, -1.42)) if front else (V(1.09, 0.42, 1.64), V(0.90, 1.32, 1.86)))
        a, b = a * [sd, 1, 1], b * [sd, 1, 1]
        mask = (np.sign(p[:, 0]) == sd) & (p[:, 1] < 1.9) & ((p[:, 2] < 0) == front) & ~self.tail
        nv, nu = 24, 32
        s, t = np.linspace(0, 1, nv), np.linspace(0, 2 * math.pi, nu)
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.stack([np.sin(t), 0 * t, -np.cos(t)], -1), (nv, nu, 3))
        return L.Shell(m, L.face_mask(m, mask), org, d, reach=0.7, soft=1.4), mask & (p[:, 1] > 0.4)

    def greaves(self):
        """Fluted shin plates, open behind and closed by two straps, a gilt spur feather on the outer side."""
        st = self.st
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                t = np.linspace(-0.36, 0.36, 9)
                pt = np.clip(np.cos(t * 2 * math.pi), 0, 1)
                rows = np.array([sh.at(h + (0.10 * pt ** 3 if h > 0.7 else 0), t % 1.0, o) for h, o in ((0.18, 0.055), (0.52, 0.045), (0.84, 0.060))])
                c = rows.reshape(-1, 3).mean(0) + V(0, 0, 0.12)
                b = self.rigid(c, skin, 60)
                nn = unit((rows - rows.mean(1, keepdims=True) + V(0, 0, -0.12)) * [1, 0, 1])
                st.plate(f"greave{sd}{front}", rows, "goldp", "greave", b, "Nagolenniki", nn, thick=0.075, roll=0.016, share=f"greave{front}", dens=1.0)
                for y in (0.32, 0.70):
                    tt = np.linspace(0.32, 0.68, 7)
                    p = np.array([sh.at(y + dy, tt, 0.035) for dy in (-0.075, 0.075)])
                    nq = unit((p - c) * [1, 0, 1])
                    st.plate(f"grstrap{sd}{front}{y}", p, "hide", "strap", b, "Paski", nq, thick=0.035, sides="tb", share="grstrap", dens=0.9)
                if not self.rough:
                    # a gilt spur, forged like the blades of the wings
                    q = sh.at(0.62, (0.30 * sd) % 1.0, 0.045)
                    d = unit(V(0.35 * sd, 0.42, 0.85))
                    e, u = unit(np.cross(d, V(0, 1, 0))), None
                    u = np.cross(e, d)
                    g = [[q + d * (a - 0.06) + V(0, 0.06, 0) * a * a * 4 + e * x + u * y for x, y in ((r, 0), (0, r * 1.5), (-r, 0), (0, -r * 1.5))] for a, r in ((0.0, 0.065), (0.10, 0.075), (0.26, 0.050))]
                    st.grid(f"plumeleg{sd}{front}", np.array(g), "goldp", "sheath", b, "Nagolenniki", closed=True, uv="norm", share="sheath0",
                            inside=np.array(g).reshape(-1, 3).mean(0), caps=(None, q + d * 0.40 + V(0, 0.11, 0)), dens=1.0)

    def tailrings(self):
        """Two gilt rings at the tuft of the tail."""
        st = self.st
        m = st.m
        a, e = m.bpos("Tail_2"), m.bpos("Tail_3")
        ax = unit(e - a)
        q = m.pos[self.tail]
        for k, s in enumerate((-0.10, 0.03)):
            c = a + ax * s
            near = q[np.abs((q - c) @ ax) < 0.07]
            near = near[np.linalg.norm(near - c, axis=1) < 0.3]
            c = near.mean(0) if len(near) else c
            r = min(0.17, (np.linalg.norm(near - c, axis=1).max() if len(near) else 0.08) + 0.025)
            x = unit(np.cross(ax, V(1, 0, 0)))
            z = np.cross(ax, x)
            g = [[c + ax * h + (x * math.cos(t) + z * math.sin(t)) * r * w for t in np.linspace(0, 2 * math.pi, 9)[:-1]] for h, w in ((-0.05, 0.85), (-0.04, 1.1), (0.04, 1.1), (0.05, 0.85))]
            st.grid(f"tailring{k}", np.array(g), "goldp", "tailring", L.point_bind(st, c, self.tail, 12), "Ogon", closed=True, uv="norm", share="tailring", inside=c)

    def signature(self):
        self.mantle()
        self.breast()
        self.pauldrons()
        self.crown()
        self.greaves()
        if self.b:
            self.hips()
        else:
            self.sheaths()
            self.hoops()
            self.crupper()
        if not self.rough:
            self.office()
            self.tailrings()


if __name__ == "__main__":
    B.run(GoldGriffin, styles, "gear_mountskin_griffin_gold", "Zloty Gryf", "art/mounts/gear/gear_mountskin_griffin_gold.glb", "v4")
