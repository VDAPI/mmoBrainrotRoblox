"""Smok Burzy (postac.smok_burza, mountskin_drake_storm): the mount of a storm caller. Signature: a bank of thunderclouds in slate and
dark bronze that rolls over the croup and down the tail, split by one branching bolt let into the plates (it starts on the chanfron, runs
down the nape and breaks out again behind the saddle), and two short lightning rods of brass on the haunches, clear of every cape. Up close:
glass insulators and wound copper on the rods, a wire from each to the bolt, scrolls of cloud tooled into the flap, a torn cloth under the plates.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I smok_burza.py --out DIR [--only raw,quick | measure | ...] [--fast]

The base is smok_baza.py; `low` / `girth_at` (how a plate lies between the drake's spikes) and the fit come from smok_obsydian.py, the GLB with an
emissive map from warg_cien.py. The bolt is a ribbon of its own (`bolt`): it is laid on the plates by rays, once more after the fit, and takes the
weights of the plate under it, so it neither sinks in nor floats when they move."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import smok_baza as B  # noqa: E402
import warg_cien  # noqa: E402,F401  (its exporter writes the emissive map into the GLB)
from smok_baza import CX, K, P, gold, lay_grain, leather  # noqa: E402
from smok_obsydian import FLAP, ObsidianDrake, dist_line, jag, tag  # noqa: E402

BRASS, BRASS_E, COPPER = "#C8963C", "#FFE6A8", "#B4673A"
SLATE, SLATE_L, BRONZE, BRONZE_L = "#1A1E26", "#7C8699", "#54402A", "#C49A5C"
CYAN, CORE = "#12B4EE", "#BDF5FF"
for _s, _p in (("cloud", (0.60, 0.15, 0.0, 0.0)), ("bolt", (0.55, 0.0, 0.0, 0.0)), ("glass", (0.22, 0.0, 0.0, 0.0)), ("ragged", (0.92, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def noise(cv, size, seed):
    return P.value_noise(cv.h, cv.w, max(3, cv.ppu * size), np.random.default_rng(seed))


def lay_cloud(lobes, seed=1, warm=0.0, rim=0.055, inset=0.045, sides=True):
    """A plate beaten into a bank of cloud: every lobe of its free edge (V 0) swells, pale on top and dark in the folds between them,
    a second row of smaller billows behind, darkness where the next plate lies over it; a lip of dark bronze round the edge."""
    def f(cv):
        n, m = noise(cv, 0.16, seed), noise(cv, 0.035, seed + 1)
        u = (cv.U + 0.012 * n) * lobes
        v = np.clip((cv.sv - inset) / max(0.1, cv.H - inset), 0, 1)
        x = u - np.floor(u) - 0.5
        round_ = np.sqrt(np.clip(1 - (x / 0.5) ** 2, 0, 1))
        near = np.clip(1 - v / (0.50 + 0.10 * n), 0, 1)
        a = round_ * near ** 0.7
        x2 = u + 0.5 - np.floor(u + 0.5) - 0.5
        a2 = np.sqrt(np.clip(1 - (x2 / 0.5) ** 2 - ((v - 0.42) / 0.30) ** 2, 0, 1))
        k = np.clip(np.maximum(a, 0.75 * a2 * (v > 0.12)) + 0.10 * n, 0, 1)
        cv.img = L.mix(cv.img, "#0C0E13", (1 - k) * 0.40)
        cv.img = L.mix(cv.img, SLATE_L if not warm else "#97836A", k ** 1.8 * (0.66 + 0.10 * m))
        # a scroll cut into every lobe, curling out of its middle: dark line, pale lip above it
        r0 = cv.W / lobes * 0.46
        px, py = x * cv.W / lobes, (v - 0.34) * (cv.H - inset)
        rad, ang = np.hypot(px, py) / r0, np.arctan2(py, px * np.where(np.floor(u) % 2 > 0, -1, 1)) / (2 * math.pi)
        g = np.modf(rad * 1.7 - ang + 6)[0]
        on = smooth(1.0, 0.85, rad) * smooth(0.10, 0.2, rad)
        wide = 0.013 / r0 * 1.7
        line, lip = (np.exp(-((g - 0.5 - o * wide) / wide) ** 2) * on for o in (0, 1.7))
        cv.mul(1 - 0.72 * line)
        cv.img = L.mix(cv.img, "#B4BECE" if not warm else "#D0B48A", lip * 0.45)
        fold = np.exp(-((np.abs(x) - 0.5) * cv.W / lobes / 0.030) ** 2) * smooth(0.62, 0.30, v)
        cv.mul(1 - 0.75 * fold)
        cv.mul(1 - 0.60 * smooth(0.68, 1.0, v))
        d = cv.sv - inset
        if sides:
            d = np.minimum(d, cv.edge - inset)
        r = smooth(rim, rim * 0.75, d)
        q = np.clip(d / rim, 0, 1)
        c = L.mix(np.broadcast_to(P.hexf("#6E5230"), cv.img.shape), BRONZE_L, np.exp(-((q - 0.45) / 0.25) ** 2) * np.clip(0.75 + 0.4 * n, 0, 1))
        cv.mul(1 - 0.75 * np.exp(-((d - rim * 1.15) / 0.014) ** 2))
        cv.img = cv.img * (1 - r[..., None]) + c * r[..., None]
        cv.hgt = cv.hgt + 1.3 * k * (1 - r) - 0.6 * line + 1.0 * r * np.sqrt(np.clip(1 - (q * 2 - 1) ** 2, 0, 1)) + 0.05 * m
        tag(cv, "gold", r * 0.7)
    return f


def lay_bolt():
    """The inlay: a white-hot vein down the middle, cyan beside it, dark blue where it meets the plate."""
    def f(cv):
        d = np.abs(cv.U - 0.5) * 2
        n = noise(cv, 0.05, 5)
        k = smooth(0.90, 0.72, d + 0.05 * n)
        c = smooth(0.40, 0.10, d + 0.08 * n)
        cv.img = np.broadcast_to(P.hexf("#07141C"), cv.img.shape).astype(np.float32).copy()
        cv.img = L.mix(cv.img, CYAN, k)
        cv.img = L.mix(cv.img, CORE, c * 0.92)
        cv.hgt = cv.hgt + k
        tag(cv, "em", k * 0.60)
    return f


def lay_vein(lines):
    """A bolt painted on a plate too small for a ribbon: [(points in fractions, half width in studs)]."""
    def f(cv):
        for pts, w in lines:
            d = dist_line(cv, pts)
            cv.mul(1 - 0.85 * smooth(w * 1.9, w * 1.1, d))
            k = smooth(w * 1.1, w * 0.8, d)
            cv.img = L.mix(cv.img, CYAN, k)
            cv.img = L.mix(cv.img, CORE, smooth(w * 0.65, w * 0.25, d) * 0.9)
            tag(cv, "em", k)
    return f


def lay_wound(turns, axis="v"):
    """Copper wire wound tight."""
    def f(cv):
        g = np.abs(np.modf(cv.V * turns + cv.U * 0.5 + 50)[0] - 0.5) * 2
        cv.mul(1.25 - 0.95 * g ** 3)
        cv.img = L.mix(cv.img, "#FFC79A", np.exp(-((g - 0.15) / 0.2) ** 2) * 0.55)
        cv.hgt = cv.hgt + 1.5 * (1 - g ** 2)
        tag(cv, "gold", 1.0)
    return f


def lay_glass(glow=0.0):
    """Bottle glass: deep at the rim, light caught inside, one hard glint."""
    def f(cv):
        n = noise(cv, 0.05, 9)
        t = np.clip(cv.V + 0.10 * n, 0, 1)
        cv.img = L.mix(np.broadcast_to(P.hexf("#0A4A4C"), cv.img.shape).astype(np.float32).copy(), "#37A79C", np.exp(-((t - 0.52) / 0.22) ** 2) * 0.85)
        cv.img = L.mix(cv.img, "#E6FFFF", np.exp(-((t - 0.60) / 0.05) ** 2) * 0.7)
        if glow:
            cv.img = L.mix(cv.img, "#6FE6FF", 0.55 + 0.35 * np.exp(-((t - 0.5) / 0.3) ** 2))
            tag(cv, "em", glow)
        else:
            tag(cv, "em", 0.10 * np.exp(-((t - 0.52) / 0.25) ** 2))
    return f


def lay_torn():
    """Heavy sailcloth out in every storm: folds, wet and dark toward its torn edge (V 0), a few pale frayed threads there."""
    def f(cv):
        n, m = noise(cv, 0.12, 4), noise(cv, 0.018, 8)
        fold = np.sin(cv.su * 17 + 2 * n)
        cv.mul(1 + 0.32 * fold)
        cv.mul(0.60 + 0.65 * smooth(0.0, 0.8, cv.V))
        cv.img = L.mix(cv.img, "#8B94A3", smooth(0.10, 0.02, cv.sv + 0.03 * n) * np.clip(0.35 + 0.8 * m, 0, 0.8))
        cv.hgt = cv.hgt + 0.5 * fold + 0.2 * m
    return f


SCROLL = 0.20, 3.06, 0.30, 0.17  # the middle (z), (y), half its width and height


def lay_scroll(sd):
    """Three scrolls of cloud tooled into the flap, level as the world sees them; the lines lie in bronze."""
    def f(cv):
        from PIL import Image, ImageDraw
        from scipy.interpolate import griddata
        from scipy.ndimage import map_coordinates
        su, sv, z, y = FLAP[sd]
        zz, yy = (griddata((su, sv), k, (cv.su, cv.sv), method="linear", fill_value=-9.0) for k in (z, y))
        q = 700
        im = Image.new("L", (q, q), 0)
        d = ImageDraw.Draw(im)
        for cx, cy, r, turn in ((-0.52, -0.12, 0.34, 1), (0.05, 0.22, 0.48, -1), (0.60, -0.16, 0.32, -1)):
            t = np.linspace(0.0, 1.0, 80)
            a = (0.5 + t * 1.55 * turn) * 2 * math.pi * 0.95 + (0.5 if turn > 0 else 0)
            rr = r * (1 - 0.86 * t)
            d.line([((cx + rr[i] * math.cos(a[i])) * q * 0.45 + q / 2, q / 2 - (cy + rr[i] * math.sin(a[i])) * q * 0.45) for i in range(80)], fill=255, width=30, joint="curve")
        d.line([(q * 0.06, q * 0.76), (q * 0.94, q * 0.76)], fill=255, width=26)
        u, v = (zz - SCROLL[0]) / SCROLL[2] * 0.45 + 0.5, 0.5 - (yy - SCROLL[1]) / SCROLL[3] * 0.45
        k = map_coordinates(np.asarray(im, np.float32) / 255, [v * q, u * q], order=1, mode="constant")
        near = np.clip(K.blur(k, cv.ppu * 0.025) * 2.4, 0, 1) * (1 - k)
        cv.img = L.mix(cv.img, "#0E0C0C", near * 0.8)
        cv.img = L.mix(cv.img, "#93733F", k * 0.85)
        cv.hgt = cv.hgt + 1.0 * k - 0.6 * near
        tag(cv, "gold", k * 0.7)
    return f


def lay_metal():
    return lambda cv: tag(cv, "gold", 1.0)


def metal(seed, col=BRASS, layers=(), dents=1, wear=8, sheen=("v", 0.62, 0.16, 0.5), **kw):
    return gold(seed, list(layers) + [lay_metal()], None, dents, wear, col=col, sheen=sheen, **kw)


def cloud(seed, lobes, warm=0.0, extra=(), **kw):
    return dict(kind="cloth", col=SLATE, weave=0.0, mottle=0.10, fold_amount=0.0, edge_light=0.0, layers=[lay_cloud(lobes, seed, warm, **kw)] + list(extra))


def styles():
    st = B.base_styles(hide="#23211F", hide_d="#171514", hide_l="#322C28", metal=BRASS)
    for k in ("stirrup", "nail", "pommel"):
        st[k] = metal(30 + len(k), "#8A683A" if k != "nail" else BRASS)
    st["tread"] = metal(42, "#4A3A22", sheen=None)
    st["seatrim"] = leather("#4B4038", 6, layers=[], stitch=False, rub=0.55, rub_col="#96836E")
    st["bowrim"] = metal(41, COPPER, [lay_wound(46)], dents=0, wear=0, sheen=None)
    st["cantle"] = cloud(5, 3, 0.35, [lay_vein([(jag((0.47, 0.98), (0.53, 0.02), 9, 5, 0.09), 0.045), (jag((0.52, 0.62), (0.80, 0.35), 3, 3, 0.04), 0.024), (jag((0.48, 0.42), (0.22, 0.20), 6, 3, 0.04), 0.022)])], rim=0.03)
    rub = "#6E6258"
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#2A2624", 3, layers=[lay_grain(k=0.16, col=rub), lay_scroll(sd), L.lay_stitches((0.075,), seed=4, col="#7A6A50")], stitch=False, rub=0.30, rub_col=rub)
    for k in range(4):
        st["bank%d" % k] = cloud(10 + k, 5, (0.0, 0.55, 0.0, 0.55)[k])
    for k in range(4):
        st["tail%d" % k] = cloud(20 + k, 3 if k < 3 else 1, (0.0, 0.55, 0.0, 0.55)[k])
    for k in range(2):
        st["nape%d" % k] = cloud(30 + k, 3, 0.55 * k)
        st["chest%d" % k] = cloud(33 + k, 5, 0.55 * k)
        st["lame%d" % k] = cloud(36 + k, 3, 0.55 * k)
    st["front"] = cloud(40, 1, 0.0)
    st["cuff"] = cloud(44, 4, 0.3, sides=False)
    st["bolt"] = dict(kind="cloth", col="#07141C", weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_bolt()])
    st["torn"] = dict(kind="cloth", col="#262B36", weave=0.10, weave_period=0.03, mottle=0.14, fold_amount=0.0, edge_light=0.0, layers=[lay_torn()])
    st["rod"] = metal(50, "#D9A347", dents=0, wear=4)
    st["foot"] = metal(51, "#8A683A")
    st["coil"] = metal(52, COPPER, [lay_wound(7)], dents=0, wear=0, sheen=None)
    st["wire"] = metal(53, COPPER, [lay_wound(40)], dents=0, wear=0, sheen=None)
    st["shed"] = dict(kind="cloth", col="#0A4A4C", weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_glass()])
    st["bulb"] = dict(kind="cloth", col="#0A4A4C", weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_glass(0.85)])
    st["hornring"] = metal(47, COPPER, [lay_wound(3)], dents=0, wear=0, sheen=None)
    st["hip"] = cloud(48, 3, 0.55)
    return st


def lobed(q, n, deep):
    """The free edge of a bank of cloud across q -1..1: n round lobes, `deep` between them."""
    x = (q + 1) / 2 * n
    x = x - np.floor(np.minimum(x, n - 1e-6)) - 0.5
    return -deep * (1 - np.sqrt(np.clip(1 - (x / 0.52) ** 2, 0, 1)))


# ---------------------------------------------------------------------------------------------------------- the set
class StormDrake(ObsidianDrake):
    FIRM = ("bolt", "rod", "wire")

    def __init__(self, variant):
        super().__init__(variant)
        self.variant, self.laid = variant, []

    # ------------------------------------------------------------------------------------------------ surfaces in studs
    def back_at(self, s, x, off=0.0):
        """Back and tail: s along the spine, x studs to the side of it."""
        s, x = np.broadcast_arrays(np.asarray(s, float), np.asarray(x, float))
        c = np.clip(s, 0, None)
        p, n = self.tl(c, np.degrees(x / self.girth_at(c)), off)
        p = p.copy()
        p[..., 2] += np.minimum(s, 0)  # (its root runs in under the cantle)
        return p, n

    def nape_at(self, s, x, off=0.0):
        s, x = np.broadcast_arrays(np.asarray(s, float), np.asarray(x, float))
        return self.nk(s, np.degrees(x / 0.42), off)

    def face_at(self, s, x, off=0.0):
        s, x = np.broadcast_arrays(np.asarray(s, float), np.asarray(x, float))
        return self.fc(s, np.degrees(x / 0.36), off)

    # ------------------------------------------------------------------------------------------------ the bank of cloud
    # (from s, to s in the middle, half its width in studs, how far its ends run forward, lobes): each comes out from under the one before
    BANK = (-0.12, 0.46, 1.52, 0.10, 5), (0.26, 0.92, 1.42, 0.12, 5), (0.72, 1.40, 1.12, 0.16, 5), (1.20, 1.86, 0.78, 0.14, 5)
    TAIL_BANK = (1.68, 2.26, 0.56, 0.10, 3), (2.08, 2.68, 0.47, 0.10, 3), (2.50, 3.10, 0.38, 0.08, 3), (2.92, 3.62, 0.27, 0.05, 1)

    @staticmethod
    def under_cape(s, x):
        """1 where Wladca Nocy's cape lies on the very hide while the drake stands and trots: only a thin plate has room there."""
        return smooth(0.70, 0.88, s) * smooth(1.74, 1.56, s) * smooth(0.55, 0.32, np.abs(x))

    def bank(self):
        st = self.st
        b = L.surface_bind(st, self.back | self.croup_skin, 120)
        self.b_bank = b
        for name, rows in (("bank", self.BANK), ("tail", self.TAIL_BANK)):
            for k, (s0, s1, w, ends, n) in enumerate(rows):
                per = 4 if n > 1 else 8
                q = np.linspace(-1, 1, n * per + 1)[None]
                f = np.array([0, 0.2, 0.45, 0.75, 1.0])[:, None]  # 0 the free edge .. 1 the root under the next one
                deep = 0.21 if n == 5 else 0.15
                edge = s1 + lobed(q, n, deep) - ends * q ** 2 if n > 1 else s0 + 0.12 + (s1 - s0 - 0.12) * np.sqrt(np.clip(1 - np.abs(q) ** 1.7, 0, 1))
                s = edge + (s0 - ends * 0.6 * q ** 2 - edge) * f
                x = q * w * (1 - 0.05 * f)
                swell = 0.055 * np.sqrt(np.clip(1 - (lobed(q, n, 1.0)) ** 2, 0, 1)) * np.sin(np.clip(f / 0.75, 0, 1) * math.pi) ** 0.8 if n > 1 else 0.02
                off = 0.095 - 0.075 * f ** 0.8 + swell
                under = self.under_cape(s, x)
                off = off * (1 - 0.72 * under)
                a = np.degrees(x / self.girth_at(np.clip(s, 0, None)))
                off = off - self.low(np.clip(s, 0, None), a) * smooth(75, 40, np.abs(a)) * smooth(-0.05, 0.1, s)
                P0, N = self.back_at(s, x, off)
                st.plate(f"{name}{k}", P0, "cloud", f"{name}{k}", b, "Chmura", N, thick=0.07, sides="blr", uv="norm", dens=1.15 if name == "bank" else 1.3)

    def torn(self):
        """The cloth under the plates: it hangs down each haunch, torn by the wind."""
        q = np.linspace(-1, 1, 19)[None]
        for sd in (-1, 1):
            r = np.random.default_rng(77)
            low = 0.27 + 0.10 * r.uniform(-1, 1, 19) + 0.17 * (np.arange(19) % 3 == 1) - 0.13 * (np.arange(19) % 3 == 0)
            f = np.array([1.0, 0.6, 0.25, 0.0])[:, None]
            s = 0.44 + 0.50 * q + 0.10 * f + 0.05 * r.uniform(-1, 1, (1, 19))
            top = np.interp(0.44 + 0.50 * q, (-0.1, 0.4, 0.9, 1.2), (1.36, 1.30, 1.05, 0.80))
            x = (top + low[None] * f) * sd
            P0, N = self.back_at(s, x, 0.022 + 0.045 * f + 0.022 * np.sin(q * 16) * f)
            p = self.st.plate(f"torn{sd}", P0[:, ::sd], "ragged", "torn", L.surface_bind(self.st, self.croup_skin, 14), "Plotno", N[:, ::sd], thick=0.02, sides="blr", uv="norm", share="torn", dens=0.9)
            p.two_sided = True

    # ------------------------------------------------------------------------------------------------ the bolt
    # (s, x) in studs on the back; half width at both ends. The trunk goes on down the tail: past s 2 no cape ever covers it
    # (between s 0.9 and 1.6 it keeps to the side: in the middle the drake's own spikes push Wladca Nocy's cape up and the bolt would come through it)
    TRUNK = ((-0.10, 0.14), (0.36, -0.20), (0.29, 0.08), (0.96, -0.44), (0.90, -0.21), (1.69, -0.43), (1.63, 0.08), (2.30, -0.13), (2.24, 0.09), (2.98, -0.08), (2.93, 0.07), (3.52, -0.02)), 0.130, 0.040
    BRANCH = (((0.29, 0.08), (0.60, 0.42), (0.58, 0.54), (0.80, 0.84), (0.75, 0.95), (0.80, 1.22)), 0.080, 0.018), \
             (((0.36, -0.20), (0.56, -0.56), (0.50, -0.68), (0.72, -0.98), (0.68, -1.08), (0.78, -1.26)), 0.080, 0.018), \
             (((0.60, -0.10), (0.86, 0.30), (0.83, 0.42), (1.26, 0.50), (1.50, 0.68)), 0.070, 0.015), \
             (((0.96, -0.44), (1.16, -0.68), (1.12, -0.78), (1.30, -0.98)), 0.070, 0.015), \
             (((0.58, 0.54), (0.46, 0.80), (0.52, 1.10)), 0.048, 0.012), \
             (((0.50, -0.68), (0.34, -0.90), (0.36, -1.16)), 0.048, 0.012), \
             (((1.63, 0.08), (1.92, 0.30), (2.10, 0.34)), 0.050, 0.012), (((2.30, -0.13), (2.52, -0.24), (2.62, -0.26)), 0.045, 0.012)
    NAPE_TRUNK = ((0.96, 0.05), (0.75, -0.09), (0.77, 0.06), (0.49, -0.12), (0.52, 0.08), (0.24, -0.09), (0.26, 0.05), (0.13, -0.02)), 0.045, 0.070
    NAPE_BRANCH = (((0.77, 0.06), (0.60, 0.24)), 0.035, 0.010), (((0.49, -0.12), (0.34, -0.30)), 0.040, 0.010), (((0.52, 0.08), (0.36, 0.30)), 0.040, 0.010)
    FACE_TRUNK = ((0.86, 0.02), (0.58, -0.06), (0.62, 0.05), (0.28, -0.07), (0.33, 0.06), (0.10, -0.02)), 0.018, 0.048
    FACE_BRANCH = (((0.58, -0.06), (0.36, -0.22)), 0.024, 0.008), (((0.33, 0.06), (0.12, 0.20)), 0.028, 0.008)
    HIGH = (-0.030, 0.027, 0.034, 0.027, -0.030)

    def ribbon(self, name, surf, scale, pts, w0, w1, bind, on, part):
        """One arm of the bolt. `surf` (s, x, off) -> points and normals; `scale` = studs in one unit of s; `on` = the names of the plates it lies on."""
        q = np.array(pts, float) * (scale, 1)
        way, corner = [], []
        for a, c in zip(q[:-1], q[1:]):
            n = max(2, int(math.ceil(np.linalg.norm(c - a) / (0.12 if surf == self.back_at else 0.18))))
            for i in range(n):
                way.append(a + (c - a) * i / n)
        way = np.array(way + [q[-1]])
        d = unit(np.diff(way, axis=0))
        nrm = np.stack([-d[:, 1], d[:, 0]], -1)
        a, c = np.concatenate([nrm[:1], nrm]), np.concatenate([nrm, nrm[-1:]])
        m = unit(a + c)
        m = m / np.maximum((m * a).sum(1), 0.62)[:, None]
        t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
        half = w0 + (w1 - w0) * t / t[-1]
        along = np.abs(d[:, 0])  # (its short steps aside are thin, the long strokes broad: that is what makes it lightning, not a road)
        half = (half * (0.68 + 0.32 * np.minimum(np.append(along, along[-1]), np.append(along[:1], along)) ** 0.7))[:, None]
        k = np.array([-1, -0.66, 0, 0.66, 1.0])
        g = way[:, None] + m[:, None] * half[..., None] * k[None, :, None]
        # (down the ray it stands on, not down the normal: on the thin end of the tail the two part and the arm came down three times too wide)
        P1, N = surf(g[..., 0] / scale, g[..., 1], 0.40)
        N = unit(P1 - surf(g[..., 0] / scale, g[..., 1], 0.0)[0])
        flat = 1 - 0.35 * self.under_cape(g[..., 0], g[..., 1]) if surf == self.back_at else np.ones(g.shape[:2])
        lay = dict(name=name, at=P1, n=N, on=on, flat=flat)
        rows = self.drape(lay, *self.plates(on))[0]
        p = self.st.grid(name, rows[:, ::1], "bolt", "bolt", bind, part, uv="norm", share="bolt", inside=rows.reshape(-1, 3).mean(0) - unit(N.reshape(-1, 3).mean(0)) * 6, dens=1.0)
        p.turned = np.ones(rows.shape[0] * 5, bool)  # (it lies on the plates: the fit must not lift it by itself)
        self.laid.append(lay)

    def plates(self, on):
        """The plates `on` as they are drawn, before anything is baked: (points, triangles, no weights)."""
        pos, tri, n = [], [], 0
        for p in self.st.pieces:
            if p.name.startswith(on) and p.kind == "grid":
                R, C = len(p.rows), len(p.rows[0])
                pos.append(L.br(np.array([tuple(q) for r in p.rows for q in r])))
                i = np.arange((R - 1) * C).reshape(R - 1, C)[:, :-1].ravel() + n
                tri += [np.stack([i, i + 1, i + C], 1), np.stack([i + 1, i + C + 1, i + C], 1)]
                n += R * C
        return np.vstack(pos), np.vstack(tri), None

    def drape(self, lay, pos, tri, W):
        """Lays an arm down on the plates: every point goes along the surface's normal to the first plate, its row stands as high as its neighbours, so
        that it climbs the edge of the next plate instead of cutting it. Returns points and weights."""
        bv = L.BVHTree.FromPolygons([L.Vector(q) for q in pos.tolist()], tri.tolist())
        at, n = lay["at"], lay["n"]
        h, face = np.full(at.shape[:2], np.nan), np.zeros(at.shape[:2], int)
        for i in np.ndindex(*h.shape):
            hit = bv.ray_cast(L.Vector(at[i].tolist()), L.Vector((-n[i]).tolist()), 0.7)
            if hit[0] is not None:
                h[i], face[i] = -hit[3], hit[2]
        bad = np.isnan(h)
        for i in np.argwhere(bad):
            j = np.argwhere(~bad)[np.abs(np.argwhere(~bad) - i).sum(1).argmin()]
            h[tuple(i)], face[tuple(i)] = h[tuple(j)], face[tuple(j)]
        e = np.pad(h, ((2, 2), (0, 0)), mode="edge")
        up = np.max([h, e[1:-3] - 0.002, e[3:-1] - 0.002, e[:-4] - 0.012, e[4:] - 0.012], 0)
        up[:, 2] = up.max(1) * 0.5 + up[:, 2] * 0.5
        P1 = at + n * (up + np.array(self.HIGH) * lay["flat"])[..., None]
        if W is None:
            return P1, None
        w = np.zeros(h.shape + (W.shape[1],))
        for i in np.ndindex(*h.shape):
            t = tri[face[i]]
            a, b, c = pos[t]
            q = at[i] + n[i] * h[i]
            ab, ac, aq = b - a, c - a, q - a
            m = np.array([[ab @ ab, ab @ ac], [ab @ ac, ac @ ac]])
            u = np.clip(np.linalg.solve(m + np.eye(2) * 1e-9, np.array([aq @ ab, aq @ ac])), 0, 1)
            w[i] = np.maximum(1 - u.sum(), 0) * W[t[0]] + u[0] * W[t[1]] + u[1] * W[t[2]]
        low = np.argsort(-w, -1)[..., 4:]
        np.put_along_axis(w, low, 0, -1)
        return P1, w / w.sum(-1, keepdims=True)

    def bolt(self):
        for k, (pts, a, c) in enumerate(self.BRANCH[::-1] + (self.TRUNK,)):
            self.ribbon(f"bolt{k}", self.back_at, 1.0, pts, a, c, self.b_bank, ("bank", "tail"), "Blyskawica")
        for k, (pts, a, c) in enumerate(self.NAPE_BRANCH + (self.NAPE_TRUNK,)):
            self.ribbon(f"boltn{k}", self.nape_at, 2.16, pts, a, c, self.b_neck, ("nape",), "Blyskawica")
        for k, (pts, a, c) in enumerate(self.FACE_BRANCH + (self.FACE_TRUNK,)):
            self.ribbon(f"boltf{k}", self.face_at, 1.15, pts, a, c, self.b_head, ("front",), "Blyskawica")

    # ------------------------------------------------------------------------------------------------ the rods
    # (found by a search over all three capes in every pose: 0.15 further back it cuts Wladca Nocy's, 0.15 higher Straznik Lasu's)
    ROD = V(1.06, 2.60, 1.12), V(1.74, 2.55, 1.20), V(0.40, 1.0, 0.06), 1.92  # its foot on the haunch, the knee of the arm, the way up, its height

    def lathe(self, name, o, ax, prof, slot, style, bind, part, sides=8, caps=(False, False), dens=1.0, share=None):
        ax = unit(ax)
        x = unit(np.cross(ax, V(0, 0, 1)))
        y = np.cross(ax, x)
        a = np.linspace(0, 2 * math.pi, sides + 1)[:-1]
        rows = np.array([[o + ax * h + (x * math.cos(t) + y * math.sin(t)) * r for t in a] for h, r in prof])
        p = self.st.grid(name, rows, slot, style, bind, part, closed=True, uv="norm", share=share or style, inside=o + ax * np.mean([h for h, _ in prof]),
                         caps=tuple(o + ax * prof[i][0] if c else None for i, c in zip((0, -1), caps)), dens=dens)
        p.tube_path = [L.vec(o + ax * h) for h in np.linspace(prof[0][0], prof[-1][0], 12)]
        return p

    def rods(self):
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            foot, knee, up, ln = self.ROD[0] * m, self.ROD[1] * m, unit(self.ROD[2] * m), self.ROD[3]
            hull = L.BVHTree.FromPolygons([L.Vector(q) for q in self.st.m.pos.tolist()], self.st.m.faces.tolist())
            hit = hull.ray_cast(L.Vector((sd * 2.5, foot[1], foot[2])), L.Vector((-sd, 0, 0)))
            foot = np.array(hit[0])
            n = unit(np.array(hit[1]) * [1, 0.3, 0.6])
            b = self.rigid(foot, self.croup_skin, 160)
            # the haunch swings by 39 degrees in the trot: only the foot goes with it, the rod stands on the spine and the arm gives between them
            back = L.point_bind(self.st, V(CX, 3.4, 1.1), self.back, 60)

            def give(pos, a=foot, c=knee, b=b, back=back):
                k = smooth(0.15, 0.95, ((np.asarray(pos) - a) @ (c - a)) / ((c - a) @ (c - a)))[:, None]
                return b(pos) * (1 - k) + back(pos) * k
            self.lathe(f"rodfoot{sd}", foot, n, ((-0.03, 0.21), (0.16, 0.21), (0.19, 0.17), (0.22, 0.10)), "goldp", "foot", b, "Piorunochron", caps=(False, True))
            c = foot + n * 0.16
            t = np.linspace(0, 1, 6)[:, None]
            arm = (1 - t) ** 2 * c + 2 * t * (1 - t) * (knee + V(0, -0.06, 0)) + t ** 2 * (knee + up * 0.22)
            self.st.tube(f"rodarm{sd}", arm, 0.080, "goldp", "foot", give, "Piorunochron", sides=6, share="arm")
            o = knee + up * 0.16
            self.lathe(f"rodcup{sd}", o, up, ((-0.02, 0.10), (0.0, 0.16), (0.10, 0.17), (0.13, 0.10)), "goldp", "foot", back, "Piorunochron", share="cup", caps=(True, True))
            for k, (h, r) in enumerate(((0.13, 0.28), (0.31, 0.25), (0.49, 0.22))):
                self.lathe(f"rodshed{sd}{k}", o, up, ((h, r * 0.50), (h + 0.015, r), (h + 0.06, r * 0.92), (h + 0.17, r * 0.42)), "glass", "shed", back, "Piorunochron", sides=9)
            self.lathe(f"rodcoil{sd}", o, up, ((0.66, 0.08), (0.67, 0.155), (1.06, 0.130), (1.07, 0.06)), "goldp", "coil", back, "Piorunochron", sides=8, dens=1.4)
            self.lathe(f"rodcollar{sd}", o, up, ((1.06, 0.09), (1.07, 0.16), (1.12, 0.16), (1.13, 0.09)), "goldp", "rod", back, "Piorunochron", sides=8)
            self.lathe(f"rodbulb{sd}", o, up, ((1.12, 0.08), (1.17, 0.13), (1.25, 0.150), (1.33, 0.12), (1.36, 0.07)), "glass", "bulb", back, "Piorunochron", sides=8)
            self.lathe(f"rodtip{sd}", o, up, ((1.34, 0.115), (1.40, 0.115), (1.44, 0.065), (ln - 0.12, 0.042)), "goldp", "rod", back, "Piorunochron", sides=6, caps=(True, True)).caps = (None, L.vec(o + up * ln))
            # the wire that brings the storm down: from the cup, slack under the hem of every cape, to the end of an arm of the bolt
            end = self.back_at(0.79 if sd > 0 else 0.77, 1.20 if sd > 0 else -1.24, 0.09)[0]
            a = o + up * 0.04 + unit(V(-sd, 0, -1.0)) * 0.13
            t = np.linspace(0, 1, 9)[:, None]
            mid = (a + end) / 2 + V(0, -0.20, -0.10)
            way = (1 - t) ** 2 * a + 2 * t * (1 - t) * mid + t ** 2 * end

            def hang(pos, way=way, back=back):
                k = smooth(0.0, 1.0, np.linalg.norm(np.asarray(pos)[:, None] - way[None], axis=2).argmin(1) / 8)[:, None]
                return back(pos) * (1 - k) + self.b_bank(pos) * k
            self.st.tube(f"wire{sd}", way, 0.024, "goldp", "wire", hang, "Piorunochron", sides=4, share="wire")

    # ------------------------------------------------------------------------------------------------ neck, breast, head, legs
    NAPE = (0.98, 0.66, 0.30), (0.74, 0.44, 0.36), (0.52, 0.24, 0.42), (0.32, 0.13, 0.33)

    def nape(self):
        """Four plates down the nape for the bolt to run on: each lies over the one below it, like the lames of a crinet."""
        for k, (s0, s1, w) in enumerate(self.NAPE):
            q = np.linspace(-1, 1, 13)[None]
            f = np.array([0, 0.25, 0.6, 1.0])[:, None]
            edge = s1 - lobed(q, 3, 0.055) + 0.05 * q ** 2
            s = edge + (s0 - edge) * f
            P0, N = self.nape_at(s, q * w * (1 - 0.06 * f), 0.085 - 0.07 * f + 0.03 * np.sin(f * math.pi))
            self.st.plate(f"nape{k}", P0, "cloud", "nape%d" % (k % 2), self.b_neck, "Kark", N, thick=0.06, sides="tblr", uv="norm", share="nape%d" % (k % 2), dens=1.1)

    def breast(self):
        """Three rolls of cloud over the breast on a strap; a glass insulator in the middle holds them."""
        st = self.st
        for k, (y1, y0, wide, off) in enumerate(((2.86, 2.30, 40, 0.080), (3.20, 2.62, 58, 0.100), (3.50, 2.98, 74, 0.120))):
            q = np.linspace(-1, 1, 21)[None]
            f = np.array([0, 0.25, 0.6, 1.0])[:, None]
            edge = y0 - lobed(q, 5, 0.12) + 0.22 * q ** 2
            y = edge + (y1 + 0.10 * q ** 2 - edge) * f
            P0, N = self.ch(y, q * wide, off + 0.05 * (1 - f) + 0.03 * np.sin(f * math.pi))
            st.plate(f"chest{k}", P0, "cloud", "chest%d" % (k % 2), self.b_chest, "Napiersnik", N, thick=0.055, sides="tblr", uv="norm", share="chest%d" % (k % 2), dens=1.05)
        p, n = self.ch(3.26, 0.0, 0.15)
        b = L.point_bind(st, p, self.chest_skin, 60)
        self.lathe("boss", p, n, ((-0.05, 0.20), (0.03, 0.20), (0.06, 0.15)), "goldp", "foot", b, "Napiersnik", caps=(False, True), share="foot")
        self.lathe("bossglass", p, n, ((0.05, 0.075), (0.06, 0.14), (0.10, 0.13), (0.18, 0.06)), "glass", "bulb", b, "Napiersnik", sides=9, caps=(False, True))

    def shoulders(self):
        """Two lapped rolls of cloud a shoulder, clear of the boots; half with the leg, half with the body."""
        st = self.st
        q = np.linspace(-1, 1, 13)[None]
        for sd in (-1, 1):
            for k, (y1, y0, z0, z1) in enumerate(((3.42, 2.70, -1.98, -1.12), (2.86, 2.22, -1.90, -1.16))):
                f = np.array([0, 0.25, 0.6, 1.0])[:, None]
                edge = y0 - lobed(q, 3, 0.13) + 0.12 * q ** 2
                y = edge + (y1 - 0.10 * q ** 2 - edge) * f
                z = (z0 + z1) / 2 + q * (z1 - z0) / 2 * (0.96 + 0.04 * f)
                P0, N = self.sh(sd, y, z, 0.100 - 0.055 * f - 0.030 * k + 0.03 * np.sin(f * math.pi))
                leg, body = self.rigid(P0[2, 6], self.shoulder_skin, 80), self.b_chest(P0[3, 3:10]).mean(0)
                mix = 0.55 - 0.15 * k

                def b(pos, leg=leg, body=body, mix=mix):
                    return leg(pos) * (1 - mix) + body * mix
                st.plate(f"lame{k}{sd}", P0[:, ::-sd], "cloud", "lame%d" % k, b, "Naramienniki", N[:, ::-sd], thick=0.055, sides="tblr", uv="norm", share="lame%d" % k, dens=1.15)

    def chamfron(self):
        """One dark plate from the brow to the nose with a brow of cloud over each eye."""
        s = np.linspace(0.90, 0.08, 9)[:, None]
        wide = np.interp(s, (0.08, 0.2, 0.34, 0.5, 0.7, 0.90), (30, 46, 48, 32, 34, 16))
        q = np.linspace(-1, 1, 9)[None]
        P0, N = self.fc(s, q * wide, 0.074 + 0.025 * (1 - q ** 2))
        self.st.plate("front", P0, "cloud", "front", self.b_head, "Naczolek", N, thick=0.06, uv="norm", dens=1.4)

    def horns(self):
        super().horns()
        self.st.pieces[:] = [p for p in self.st.pieces if not p.name.startswith("hornringcap")]

    def greaves(self):
        """A cuff of cloud on each shin."""
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                u = np.linspace(0, 1, 17)[:-1]
                x = np.modf(u * 4)[0] - 0.5
                rows = np.array([sh.at(h + 0.13 * (1 - np.sqrt(np.clip(1 - (x / 0.55) ** 2, 0, 1))) * k, u, o) for h, o, k in ((0.24, 0.0, 1), (0.25, 0.060, 1), (0.42, 0.075, 0.3), (0.66, 0.050, 0), (0.70, 0.045, 0), (0.71, 0.0, 0))])
                c = rows.reshape(-1, 3).mean(0)
                self.st.grid(f"greave{sd}{front}", rows, "cloud", "cuff", self.rigid(c + V(0, 0, 0.12), skin, 60), "Nagolenniki", closed=True, uv="norm", share="cuff", inside=c, dens=0.9)

    def crest(self):
        """(No crown on the cantle: the bolt itself runs down its back.)"""

    def signature(self):
        self.bank()
        self.torn()
        self.nape()
        self.chamfron()
        self.bolt()
        self.breast()
        self.shoulders()
        self.horns()
        self.greaves()
        self.rods()

    # ------------------------------------------------------------------------------------------------ after the fit
    def clear_torc(self, baked, frames, sides=7, most=0.17):
        """(No torc here.)"""

    def relay(self, baked):
        """Lays the bolt on the plates where the fit left them and gives it their weights."""
        me = baked.ob.data
        me.calc_loop_triangles()
        tri = np.array([tuple(q.vertices) for q in me.loop_triangles])
        names = np.array([p.name for p in self.st.pieces])[baked.piece]
        for lay in self.laid:
            on = np.array([str(n).startswith(lay["on"]) for n in names])
            p, w = self.drape(lay, baked.rest, tri[on[tri].all(1)], baked.W)
            i = np.nonzero(names == lay["name"])[0]
            assert len(i) == p.shape[0] * 5, (lay["name"], len(i), p.shape)
            baked.rest[i], baked.W[i] = p.reshape(-1, 3), w.reshape(len(i), -1)
        L.set_points(baked.ob, baked.rest)

    def fitted(self, baked, frames):
        super().fitted(baked, frames)
        self.relay(baked)

    # ------------------------------------------------------------------------------------------------ maps
    def finish(self, paths):
        """Bronze and brass are metal wherever they lie; what glows is none. Writes `_emisja.png`, the emissive mask."""
        from PIL import Image
        sty, m, done = styles(), {}, set()
        for k, p in enumerate(self.st.pieces):
            if p.kind != "grid" or p.rect in done:
                continue
            done.add(p.rect)
            x, y, w, h = [int(q) for q in p.rect]
            cv = P.Canvas(w, h, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None, row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
            P.paint_piece(cv, sty[p.style], p.fold, p.row_v)
            for key in ("em", "gold"):
                if key in cv.__dict__:
                    y0, x0 = max(0, y - 3), max(0, x - 3)
                    a = np.pad(cv.__dict__[key], 3, mode="edge")[y0 - y + 3:, x0 - x + 3:]
                    s = m.setdefault(key, np.zeros((L.ATLAS, L.ATLAS), np.float32))[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                    s[:] = a[:s.shape[0], :s.shape[1]]
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        lum = np.asarray(Image.open(paths[0]).convert("L"), np.float32)[..., None] / 255
        put = lambda a, k, rough, met: a * (1 - k) + np.concatenate([0 * k, rough + 0 * k, met + 0 * k], -1) * k  # noqa: E731
        mr = put(mr, m["gold"][..., None], 0.46 - 0.16 * smooth(0.25, 0.75, lum), 0.85)
        em = m["em"]
        mr = put(mr, (em > 0.5)[..., None] * 1.0, 0.60, 0.0)
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])
        Image.fromarray((np.clip(em, 0, 1) * 255 + 0.5).astype(np.uint8), "L").save(paths[0].replace("_atlas", "_emisja"))


NOT_WORN = ("Strzemiona", "Naczolek", "Nagolenniki", "Wodze", "Blyskawica", "Piorunochron", "Kark")
GAPS = tuple((f"{lab}", y, p, t, o) for lab, y, p, t, o in (("bok", 90, 4, (0, 2.8, -0.5), 2.6), ("drugi bok", 270, 4, (0, 2.8, -0.5), 2.6), ("kark", 200, 35, (-0.1, 3.9, -1.3), 2.6), ("chmura z tylu", 160, 35, (0, 2.9, 1.5), 4.2)))
CLOSE = [("blyskawica na zadzie", 180, 42, (0, 2.9, 1.5), 3.6), ("piorunochron", 160, 14, (1.6, 3.3, 1.2), 2.4), ("naczolek", 32, 18, (-0.05, 4.95, -2.5), 2.0),
         ("piers", 12, 4, (0, 3.0, -1.9), 2.6), ("siodlo i strzemie", 90, 14, (0.6, 3.1, -0.1), 2.6), ("kark", 165, 40, (0, 4.2, -1.4), 2.4),
         ("naramiennik", 70, 8, (0.9, 2.9, -1.4), 2.2), ("podarte plotno", 110, 14, (0.9, 2.8, 1.2), 2.8)]
QUICK = ((90, 5, (0, 3.2, 0.3), 7.4, None), (150, 28, (0, 2.9, 1.2), 5.0, None), (180, 38, (0, 2.9, 1.5), 4.8, None), (35, 12, (0, 3.4, -0.6), 6.4, None), (165, 40, (0, 4.4, -1.6), 3.4, None),
         (180, 35, (0, 3.2, 1.0), 6.0, "tropiciel"), (180, 35, (0, 3.2, 1.0), 6.0, "wladca_nocy"), (158, 30, (0, 3.4, 1.0), 6.0, "straznik_lasu"), (150, 24, (0, 3.4, 0.6), 7.0, "zelazny_lord"))

if __name__ == "__main__":
    B.run(StormDrake, styles, "gear_mountskin_drake_storm", "Smok Burzy", "art/mounts/gear/gear_mountskin_drake_storm.glb", "v2", gaps=GAPS, quick=QUICK, close=CLOSE, not_worn=NOT_WORN, beside="przy piorunochronach")
