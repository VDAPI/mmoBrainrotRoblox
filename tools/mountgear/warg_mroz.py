"""Mrozny Warg (postac.warg_frost, mountskin_warg_frost): the riding beast of the northern hunters. Signature: clusters of real
faceted ice grow out of both haunches, backward and outward, each one longer than the one before it, and run on as a low comb
over the root of the tail; they stand past the rider and any cape from the player's camera. A thick white fur mantle on the withers,
pale rimed steel on shoulders and rump, blue woven cloth with a fur hem, icicles on the breast strap, the warg's own spikes frozen in.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I warg_mroz.py --variant v4 --out DIR [--only sheet,close,...] [--fast]

Saddle, girth, stirrups and the leather over the old red harness come from warg_baza.py. The look keeps its `frost` effect on Spine_1."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import warg_baza as B  # noqa: E402
import mag_szronu_paint as MP  # noqa: E402  (the frost mage's fur)
from warg_baza import CX, K, P, lay_grain, lay_panel, lay_seat_rim, leather  # noqa: E402
from kon_baza import lay_light_rim, lay_pads, lay_quilt  # noqa: E402

SNOW, BLUE, NAVY = "#E6F0F7", "#47749F", "#1F3552"  # (#DCEBF5 and #6FA8DC of Data/Cosmetics, the cloth a shade deeper than the ice)
STEEL, STEEL_D, STEEL_E = "#8FA3B4", "#46586A", "#DCE8F0"
ICE = ("#123A66", "#3B73A4", "#86BCE0", "#CBE7F5", "#F6FCFF")  # the heart of a crystal .. its lit edges
HIDE, HIDE_D, HIDE_L = "#4B3C33", "#2C231E", "#86705C"

for _s, _p in (("ice", (0.16, 0.0, 0.0, 0.0)), ("fur", (0.92, 0.0, 0.0, 0.0)), ("psteel", (0.50, 0.55, 0.0, 0.0)), ("wool", (0.90, 0.0, 0.0, 0.0)), ("rhide", (0.68, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


def noise(cv, size, seed):
    return P.value_noise(cv.h, cv.w, max(2, cv.ppu * size), np.random.default_rng(seed))


# ---------------------------------------------------------------------------------------------------------- painters
def lay_ice(seed=1, facets=6, foot=0.10, icicle=False):
    """Ice that has a depth: inside every cut face a dark blue heart, a paler skin toward the edges, planes of old cracks that catch
    light inside it, a white line on every edge, the tip nearly clear, a crust of rime at the root."""
    def f(cv):
        r = np.random.default_rng(seed + 900)
        x = cv.U * facets
        k = np.floor(x).astype(int) % facets
        u = np.abs(x - np.floor(x) - 0.5) * 2  # 0 the middle of a face .. 1 its edge
        v = cv.V
        n, q = noise(cv, 0.10, seed), noise(cv, 0.03, seed + 1)
        tone = r.permutation(np.linspace(-1, 1, facets))[k]
        # how much light comes through: little in the heart near the root, all of it at the edges and the tip
        t = 0.06 + 0.62 * v ** 1.5 + 0.10 * u ** 2.2 + 0.26 * tone * (1 - 0.4 * v) + 0.08 * n
        for i in range(facets):  # inner planes: one or two a face, a hard side and a soft one
            for _ in range(2):
                a, c, b = r.uniform(-1.6, 1.6), r.uniform(0.15, 0.95), r.uniform(0.10, 0.28)
                d = v + a * (x - np.floor(x) - 0.5) * 0.25 - c
                t = t + (k == i) * 0.24 * r.choice((-0.8, 1.0)) * np.where(d > 0, np.exp(-d / b), 0) * smooth(1.0, 0.8, u)
                t = t + (k == i) * 0.30 * np.exp(-(d / 0.008) ** 2) * smooth(1.0, 0.7, u) * np.clip(0.5 + q, 0, 1)
        t = np.clip(t, 0, 1)
        s = np.linspace(0, 1, len(ICE))
        c = np.stack([np.interp(t, s, [P.hexf(h)[j] for h in ICE]) for j in range(3)], -1)
        cv.img = c.astype(np.float32)
        clear = smooth(0.66, 0.95, v)  # the top quarter: thin ice, the light goes through it and the planes inside fade
        cv.img = L.mix(cv.img, "#D9EEF8", clear * (0.62 + 0.10 * n - 0.12 * tone))
        w = min(0.11, 0.018 * facets / max(cv.W, 1e-3))  # the edges: about 0.02 studs wide whatever the size
        e = smooth(1 - 2.4 * w, 1 - 0.6 * w, u)
        cv.img = L.mix(cv.img, ICE[4], e * (0.55 + 0.45 * v))
        for _ in range(int(6 + 40 * cv.W * cv.H)):  # air caught in it
            a, b, s_ = r.uniform(0, 1), r.uniform(0.1, 0.7), r.uniform(0.005, 0.011)
            d = np.hypot((cv.U - a) * cv.W, (v - b) * cv.H / 1.7)
            cv.img = L.mix(cv.img, ICE[4], smooth(s_, s_ * 0.4, d) * 0.6)
        if not icicle:
            g = smooth(foot, foot * 0.35, v + 0.05 * n + 0.05 * q)
            cv.img = L.mix(cv.img, "#F2F8FC", g * 0.92)
            cv.hgt = cv.hgt + 0.8 * g * (0.6 + 0.4 * q)
        cv.hgt = cv.hgt + 0.10 * n * (1 - e)
    return f


def ice(seed, dens=1.0, **kw):
    return dict(kind="cloth", col=ICE[2], weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=[lay_ice(seed, **kw)])


def lay_lock(seed=1, root="#5F7186", mid="#A3B2C0", late="#CBD6DF", tip="#FAFCFE"):
    """One lock of fur: V 0 the skin .. 1 the tip, fine strands along it, a grey-blue middle; only the last sixth of its length is white."""
    def f(cv):
        r = np.random.default_rng(seed + 60)
        n = noise(cv, 0.03, seed)
        x = cv.U - 0.5
        s = 0 * x
        for _ in range(17):
            a, w = r.uniform(-0.45, 0.45), r.uniform(0.012, 0.030)
            s = s + r.choice((-1.0, 0.8)) * np.exp(-((x * (1 + 0.6 * cv.V) - a + 0.02 * n) / w) ** 2)
        t = np.clip(cv.V + (0.13 * s + 0.05 * n) * (0.5 + cv.V) + 0.05 * (np.abs(x) * 2 - 0.5), 0, 1)
        st = np.array([P.hexf(c) for c in (root, mid, late, tip)])
        cv.img = np.stack([np.interp(t, (0.05, 0.45, 0.80, 0.96), st[:, j]) for j in range(3)], -1).astype(np.float32)
        cv.img = L.mix(cv.img, "#54667A", smooth(0.38, 0.5, np.abs(x)) * smooth(0.9, 0.2, cv.V) * 0.6)
        cv.hgt = 0.5 * s
    return f


def lay_fur(along="v", root="#6F8297", mid="#B3C1CE", tip="#E9F0F5"):
    """Snow fur without drawn leaves: clumps of strands, blue-grey between them."""
    def f(cv):
        cv.rng = np.random.default_rng(7)
        MP.fur(cv, root, mid, tip, along)
        cv.img = np.clip(cv.img, 0, 1).astype(np.float32)
    return f


def fur(layers=(), **kw):
    return dict(kind="cloth", col=SNOW, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_fur(**kw)] + list(layers))


def lay_bare_edge():
    """The rear edge of the collar, behind the pelt, is the plain leather it is made of: white fur there lay on the brown apron in torn scraps."""
    def f(cv):
        n, q = noise(cv, 0.05, 71), noise(cv, 0.02, 72)
        k = smooth(0.315, 0.295, np.abs(cv.U - 0.5) + 0.004 * n) * smooth(0.36, 0.30, cv.V + 0.04 * n)
        c = P.hexf("#3F322A")[None, None] * (1 + 0.14 * n + 0.10 * q)[..., None]
        cv.img = (cv.img * (1 - k[..., None]) + c * k[..., None]).astype(np.float32)
    return f


def lay_rime(width=0.10, sides=True, bottom=True, top=False, seed=1, k=0.95, start=0.0):
    """Hoarfrost on the edges of cold metal: thick and white on the rim, then needles that run in over the plate and thin out."""
    def f(cv):
        n, q = noise(cv, 0.07, seed), noise(cv, 0.018, seed + 1)
        x = np.full(cv.img.shape[:2], 9.0)
        for d, on, a in ((cv.sv, bottom, cv.su), (cv.H - cv.sv, top, cv.su), (cv.edge, sides and not cv.closed, cv.sv)):
            if on:
                needle = np.abs(np.modf(a / 0.030 + 0.8 * n + 50)[0] - 0.5) * 2  # comb-like teeth
                x = np.minimum(x, (d - start) / (width * (0.55 + 0.45 * n + 0.75 * needle ** 1.5)))
        m = smooth(1.0, 0.55, x + 0.18 * q)
        cv.img = L.mix(cv.img, "#C4DCEC", smooth(2.4, 0.9, x) * 0.35 * k)
        cv.img = L.mix(cv.img, "#F4F9FC", m * k)
        cv.mul(1 - 0.10 * m * smooth(0.1, -0.5, q))
        cv.hgt = cv.hgt + 1.1 * m * (0.8 + 0.4 * q)
    return f


def lay_cold_steel(seed=1):
    """Pale beaten steel: soft hammer marks, blue in the hollows, a bright worn ridge down the middle."""
    def f(cv):
        n, q, z = noise(cv, 0.16, seed), noise(cv, 0.045, seed + 1), noise(cv, 0.4, seed + 2)
        cv.img = (np.broadcast_to(P.hexf(STEEL), cv.img.shape) * (1 + 0.13 * n + 0.05 * q)[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, STEEL_D, 0.55 * smooth(0.1, 0.9, n + 0.4 * z))
        cv.img = L.mix(cv.img, STEEL_E, 0.45 * smooth(0.2, -0.8, n - 0.3 * q))
        r = np.random.default_rng(seed + 5)
        for _ in range(int(3 + 26 * cv.W * cv.H)):
            a, b, t, ln = r.uniform(-0.5, 0.5) * cv.W, r.uniform(0, 1) * cv.H, r.uniform(0, math.pi), r.uniform(0.03, 0.11)
            u, v = (cv.su - a) * math.cos(t) + (cv.sv - b) * math.sin(t), -(cv.su - a) * math.sin(t) + (cv.sv - b) * math.cos(t)
            cv.img = L.mix(cv.img, STEEL_E, 0.7 * smooth(ln, ln * 0.5, np.abs(u)) * np.exp(-(v / 0.005) ** 2))
        cv.hgt = 0.35 * n
    return f


def lay_line(d0, w=0.012, sides=True, bottom=True, top=True):
    """An engraved line that follows the edge of a plate at `d0`, soot in it and a lit lip."""
    def f(cv):
        x = np.full(cv.img.shape[:2], 9.0)
        for d, on in ((cv.sv, bottom), (cv.H - cv.sv, top), (cv.edge, sides and not cv.closed)):
            if on:
                x = np.minimum(x, d)
        g = np.exp(-((x - d0) / w) ** 2)
        cv.img = L.mix(cv.img, "#26323E", g * 0.85)
        cv.img = L.mix(cv.img, STEEL_E, np.exp(-((x - d0 - 1.9 * w) / (0.7 * w)) ** 2) * 0.55)
        cv.hgt = cv.hgt - 1.1 * g
    return f


def flake(x, y, r, arm=0.13, twig=0.62):
    """1 on a six-armed star of straight strokes round 0, 0 off it: the hunters' sign, the same everywhere on the set."""
    a = np.arctan2(y, x) + math.pi / 6
    d = np.hypot(x, y)
    t = np.abs((a + math.pi / 6) % (math.pi / 3) - math.pi / 6)
    along, off = d * np.cos(t), d * np.sin(t)
    m = (off < arm * r * 0.62) & (along < r)
    for c, ln in ((0.38, 0.34), (0.66, 0.24)):  # twigs, 60 degrees off the arm
        p, q = along - c * r, off
        s, o = p * 0.5 + q * 0.866, -p * 0.866 + q * 0.5
        m |= (np.abs(o) < arm * r * 0.45) & (s > 0) & (s < ln * r * twig * 1.6)
    return m


def lay_rivets(at, r=0.024):
    """Round heads at (fraction of the width from the middle, fraction of the height), each in its own shadow."""
    def f(cv):
        for x, y in at:
            d = np.hypot(cv.su - x * cv.W, cv.sv - y * cv.H)
            m = smooth(r, r * 0.8, d)
            cv.img = L.mix(cv.img, "#26323E", np.exp(-((d - r * 1.15) / 0.009) ** 2) * 0.7)
            cv.img = L.mix(cv.img, STEEL, m)
            cv.img = L.mix(cv.img, STEEL_E, m * np.exp(-(d / (r * 0.6)) ** 2))
            cv.hgt = cv.hgt + 1.4 * m
    return f


def lay_under(depth=0.13, k=0.55):
    """The shade a plate gets from the one that lies over its upper edge."""
    def f(cv):
        cv.img = L.mix(cv.img, "#2B3947", smooth(depth, 0.0, cv.H - cv.sv - 0.16) * k)
    return f


def lay_lip(w=0.030, seed=8):
    """The lower edge of a lame: a bright worn lip over a thin groove, frost only here and there on it."""
    def f(cv):
        q = noise(cv, 0.05, seed)
        cv.img = L.mix(cv.img, "#1F2A36", np.exp(-((cv.sv - 1.7 * w) / (0.32 * w)) ** 2) * 0.85)
        cv.img = L.mix(cv.img, "#F0F6FA", smooth(1.25 * w, 0.9 * w, cv.sv) * np.clip(0.78 + 0.35 * q, 0, 1))
        cv.hgt = cv.hgt + 0.9 * smooth(1.5 * w, 0.8 * w, cv.sv)
    return f


def lay_flake(cx=0.0, cy=0.5, r=0.2, cut=True, col="#22303E", up=STEEL_E):
    """The sign cut into steel (cut) or laid on."""
    def f(cv):
        x, y = cv.su - cx * cv.W, cv.sv - cy * cv.H
        m = K.blur(flake(x, y, r).astype(np.float32), max(0.6, cv.ppu * 0.004))
        hi = np.clip(m - np.roll(m, int(max(1, cv.ppu * 0.010)), 0), 0, 1)
        cv.img = L.mix(cv.img, col, m * 0.88)
        cv.img = L.mix(cv.img, up, hi * 0.8)
        cv.hgt = cv.hgt + (-1.3 if cut else 1.0) * m
    return f


def lay_weave(bands=0.30, y0=0.09, step=0.021, field=True, seed=3, rows=1):
    """Heavy blue wool, woven, not printed: everything stands in one grid of threads. A pale band with stepped diamonds along the hem, two
    navy lines, small crosses over the field; the nap worn pale in places, frost in the hem."""
    def f(cv):
        n, q = noise(cv, 0.22, seed), noise(cv, 0.03, seed + 1)
        gx, gy = np.floor(cv.su / step + 0.5), np.floor(cv.sv / step)
        cv.img = np.broadcast_to(P.hexf(BLUE), cv.img.shape).astype(np.float32).copy()
        cv.img = L.mix(cv.img, "#315A86", 0.6 * smooth(-0.1, 0.8, n))
        y1, h = round(y0 / step), round(bands / step)
        b = gy - y1  # threads over the lower edge of the band
        pale, navy = (b >= 0) & (b < h), (b == -2) | (b == h + 1) | (b == -3) | (b == h + 2)
        half = h // 2
        per = 2 * half + 2
        dx, dy = np.abs((gx + 400 * per) % per - per // 2), np.abs(b - half)
        dia = pale & (dx + dy <= half - 1) & (dx + dy >= half - 3)
        core = pale & (dx + dy <= half - 5)
        side = pale & (dx + dy >= half + 3) & (dy > half - 4)
        cv.img = L.mix(cv.img, "#E4ECF2", pale * 0.95)
        cv.img = L.mix(cv.img, "#2C5684", dia * 0.95)
        cv.img = L.mix(cv.img, NAVY, (core | side | navy) * 0.95)
        if field:
            p = 17
            fy = gy - y1 - h - 9
            c, l_ = np.floor(fy / p), (fy % p) - p // 2
            m = ((gx + 40 * p + (c % 2) * (p // 2)) % p) - p // 2
            on = (fy > 0) & ((np.abs(m) + np.abs(l_) == 3) | (np.abs(m) + np.abs(l_) == 0) | ((np.abs(m) == np.abs(l_)) & (np.abs(m) == 3)))
            cv.img = L.mix(cv.img, "#C6DAEA", on * 0.85)
        # the threads: every other one over, with a dark gap
        a, c = np.modf(np.abs(cv.su / step + 0.5) + 60)[0] - 0.5, np.modf(cv.sv / step + 60)[0] - 0.5
        over = (gx + gy) % 2 == 0
        thr = np.where(over, 1 - (2 * a) ** 2, 1 - (2 * c) ** 2)
        cv.mul(0.80 + 0.26 * thr + 0.05 * q)
        cv.img = L.mix(cv.img, "#A9C4DC", 0.30 * smooth(0.35, 0.9, -n) * np.clip(0.6 + q, 0, 1))
        cv.hgt = 0.45 * thr
    return f


def wool(**kw):
    return dict(kind="cloth", col=BLUE, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_weave(**kw), lay_rime(0.05, sides=False, seed=6, k=0.75, start=0.02)])


def lay_studs(step=0.16, v=0.5, r=0.022):
    def f(cv):
        n = max(2, round(cv.W / step))
        for i in range(n):
            d = np.hypot(cv.su - (-cv.W / 2 + (i + 0.5) * cv.W / n), cv.sv - v * cv.H)
            m = smooth(r, r * 0.8, d)
            cv.img = L.mix(cv.img, "#0F1318", np.exp(-((d - r * 1.15) / 0.008) ** 2) * 0.7)
            cv.img = L.mix(cv.img, STEEL, m)
            cv.img = L.mix(cv.img, STEEL_E, m * np.exp(-(d / (r * 0.6)) ** 2))
            cv.hgt = cv.hgt + 1.4 * m
    return f


def psteel(seed, layers=(), rime=0.09, line=0.11, dens=1.0, **kw):
    return dict(kind="cloth", col=STEEL, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens,
                layers=[lay_cold_steel(seed)] + ([lay_line(line)] if line else []) + list(layers) + ([lay_rime(rime, seed=seed, **kw)] if rime else []))


def styles():
    st = B.base_styles()
    for k in range(4):
        st["ice%d" % k] = ice(10 + 7 * k, dens=1.0)
    st["icicle"] = ice(50, facets=5, icicle=True)
    st["frozen"] = ice(55, facets=4, foot=0.02)
    for k in range(3):
        st["lock%d" % k] = dict(kind="cloth", col=SNOW, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_lock(k)])
    st["collar"] = fur([lay_bare_edge()])
    st["mantle"] = fur()
    st["hem"] = fur(along="u")
    st["zad"] = wool()
    st["lame0"] = psteel(30, [lay_flake(0.0, 0.27, 0.125), lay_rivets(((-0.40, 0.34), (0.40, 0.34)))], line=0.075, rime=0.06, sides=False)
    for k in (1, 2):  # they belong to the plate over them: no frame of their own, a rivet at each end, frost on the lower edge
        st["lame%d" % k] = psteel(30 + k, [lay_under(), lay_lip(), lay_rivets(((-0.40, 0.42), (0.40, 0.42)))], line=0, rime=0)
    st["hip"] = psteel(40, [lay_flake(0.0, 0.5, 0.17)], rime=0.075, line=0.09, top=True)
    st["brow"] = psteel(41, [lay_flake(0.0, 0.72, 0.13)], rime=0.05, line=0.07, dens=1.2)
    st["disc"] = psteel(42, [lay_flake(0.0, 0.5, 0.19)], rime=0.0, line=0)
    st["cantle"] = psteel(43, [lay_flake(0.0, 0.5, 0.115), lay_flake(-0.28, 0.45, 0.07), lay_flake(0.28, 0.45, 0.07)], rime=0.05, line=0.0, top=True, bottom=False)
    st["pommel"] = psteel(44, rime=0.05, line=0.0, top=True, bottom=False)
    st["strap"] = leather(HIDE_D, 4, rub=0.30, rub_col=HIDE_L)
    st["thong"] = leather("#3A2D26", 50, layers=[lay_light_rim(0.03, HIDE_L), lay_studs()], stitch=False, rub=0.3, rub_col=HIDE_L)
    st["seam"] = leather("#3A2D26", 51, layers=[lay_light_rim(0.05, HIDE_L), L.lay_stitches((0.075,), ends=False, col="#C8D4DC", seed=5)], stitch=False, rub=0.3, rub_col=HIDE_L)
    st["apron"] = leather("#3F322A", 53, layers=[lay_grain(seed=3, col=HIDE_L), L.lay_stitches((0.085,), col="#C8D4DC", seed=8)], stitch=False, rub=0.35, rub_col=HIDE_L)
    for sd in (-1, 1):
        st["flap%d" % sd] = dict(wool(field=True), layers=[lay_weave(), lay_panel(-sd, col="#3A2C24", rub=HIDE_L), lay_rime(0.05, sides=False, seed=6, k=0.75, start=0.05)])
    st["seat"] = leather(HIDE, 1, layers=[lay_pads()], rub=0.40, rub_col=HIDE_L)
    st["padded"] = leather(HIDE, 2, layers=[lay_quilt()], rub_col=HIDE_L)
    st["seatrim"] = leather("#33281F", 6, layers=[lay_seat_rim()], stitch=False, rub=0.0)
    st["fender"] = leather(HIDE, 16, layers=[L.lay_stitches((0.045,), col="#C8D4DC", seed=9), lay_light_rim(col=HIDE_L)], stitch=False, rub=0.35, rub_col=HIDE_L)
    return st


# ---------------------------------------------------------------------------------------------------------- the set
class FrostWarg(B.WargSet):
    def __init__(self, variant):
        super().__init__()
        self.variant = variant
        self.count = 0
        self.b_hip = L.surface_bind(self.st, self.croup_skin, 110)
        self.b_mantle = L.surface_bind(self.st, self.yoke_skin, 16)

    # ------------------------------------------------------------------------------------------------ small parts
    def crystal(self, name, root, d, ln, r, bind, style=None, sides=6, waist=True, bury=0.10, part="Lod", dens=1.0, flat=1.0, turn=None, foot=0.0, blunt=0.0, broken=False):
        """A six-sided crystal: it widens a little out of its root, its shoulders are cut at uneven heights, its point stands off the axis.
        Every face is flat. `flat` < 1 presses it to a blade; `foot` = it grows out of another crystal: its lower end tapers away inside that one.
        `blunt` = it keeps its width further out (what grows from its end hides its own foot in it); `broken` = the point has snapped off, askew."""
        g = np.random.default_rng(500 + self.count)
        self.count += 1
        d = unit(d)
        x = unit(np.cross(d, V(0.13, 0.9, 0.2) if abs(d[1]) < 0.9 else V(1, 0, 0)))
        y = np.cross(d, x)
        a = np.linspace(0, 2 * math.pi, sides + 1)[:-1] + (g.uniform(0, 6.28) if turn is None else turn)
        w = np.array([(x * math.cos(t) + y * math.sin(t) * flat) for t in a]) * r * g.uniform(0.86, 1.14, sides)[:, None]
        cut = ln * (0.74 + blunt + 0.10 * (1 - 3 * blunt) * np.cos(a - g.uniform(0, 6.28)) + g.uniform(-0.03, 0.03, sides))
        tip = root + d * ln + w[g.integers(sides)] * 0.35
        rows = [root - d * bury + w * 0.80] if not foot else [root - d * foot * 0.45 + w * 0.10, root + d * foot * 0.55 + w * 0.92]
        if waist:
            rows.append(root + d * ln * 0.30 + w * 1.06)
        if broken:  # a slanting break across the shoulders, a splinter left standing on its high side
            slant = np.cos(a - a[1])
            top = root + d * (ln * (0.80 + 0.085 * slant))[:, None] + w * 0.80
            rows += [root + d * (ln * (0.62 + 0.05 * slant))[:, None] + w * 0.97, top, np.repeat((top.mean(0) - d * r * 0.10 + w[1] * 0.25)[None], sides, 0)]
        else:
            rows += [root + d * cut[:, None] + w * 0.84, np.repeat(tip[None], sides, 0)]
        style = style or "ice%d" % (self.count % 4)
        p = self.st.grid(name, np.array(rows), "ice", style, bind, part, closed=True, uv="norm", inside=root + d * ln * 0.4, share=style + ("w" if waist else "s") + ("f" if foot else "") + ("x" if broken else ""), dens=dens)
        p.flat = True
        return tip

    def lock(self, name, p, d, n, ln, w, bind, lift=0.35, part="Futro", split=0.0):
        """A lock of fur that leaves the skin at p along d, bows out along n and curls back in: two faces with a crest, ten triangles.
        `split` = a second, shorter strand leaves the same root to one side (+ or -): the lock ends in two points."""
        d, n = unit(d), unit(n)
        n = unit(n - d * (n @ d))
        s = np.cross(d, n)
        self.count += 1
        rows = []
        for t, k, up in ((0, 0.80, -0.02), (0.36, 0.95, 0.55), (0.74, 0.50, 0.72), (1.0, 0.0, 0.34)):
            c = p + d * ln * t + n * ln * lift * up
            c = c - s * split * ln * 0.10 * t * t
            rows.append([c - s * w * k - n * w * 0.35 * k, c + n * w * 0.55 * k, c + s * w * k - n * w * 0.35 * k])
        style = "lock%d" % (self.count % 3)
        q = self.st.grid(name, np.array(rows), "fur", style, bind, part, uv="norm", inside=p + d * ln * 0.5 - n * 3, share=style, dens=1.3)
        q.soft = True
        if split:
            rows = []
            for t, k, up in ((0.10, 0.60, 0.05), (0.42, 0.62, 0.50), (0.80, 0.0, 0.46)):
                c = p + d * ln * t + n * ln * lift * up + s * split * (w * 0.35 + ln * 0.34 * t * t)
                rows.append([c - s * w * k - n * w * 0.35 * k, c + n * w * 0.45 * k, c + s * w * k - n * w * 0.35 * k])
            q = self.st.grid(name + "s", np.array(rows), "fur", style, bind, part, uv="norm", inside=p + d * ln * 0.5 - n * 3, share=style + "s", dens=1.3)
            q.soft = True

    def icicle(self, name, p, ln, r, bind, dn=V(0, -1, 0), part="Sople"):
        """Water frozen as it ran: a thick root, a bead, a needle."""
        g = np.random.default_rng(900 + self.count)
        self.count += 1
        t = np.linspace(0, 2 * math.pi, 6)[:-1] + g.uniform(0, 6)
        dn = unit(dn + V(*g.uniform(-0.05, 0.05, 3)))
        rows = [[p + dn * ln * a + V(math.cos(k), 0, math.sin(k)) * r * b for k in t] for a, b in ((-0.08, 0.9), (0.30, 0.72), (0.62, 0.36), (1.0, 0.0))]
        q = self.st.grid(name, np.array(rows), "ice", "icicle", bind, part, closed=True, uv="norm", inside=p + dn * ln * 0.4, share="icicle", dens=1.4)
        q.soft = True

    def drop(self, x, z):
        """The highest point of the bare animal at x, z."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        if not hasattr(self, "_top"):
            m = self.st.m
            self._top = BVHTree.FromPolygons([Vector(q) for q in m.pos.tolist()], m.faces[self.main[m.faces].all(1)].tolist())
        return np.array(self._top.ray_cast(Vector((x, 9.0, z)), Vector((0, -1, 0)))[0])

    # ------------------------------------------------------------------------------------------------ the ice
    # v, t on the croup; direction out, up, back; length; radius: every one is longer than the one before it, the last two fall off to the tail
    CREST = ((0.12, 0.78, (0.94, 0.03, 0.10), 0.72, 0.130), (0.32, 0.84, (0.94, 0.10, 0.22), 0.98, 0.175), (0.50, 0.86, (0.93, 0.05, 0.33), 1.12, 0.205),
             (0.70, 0.82, (0.76, -0.16, 0.66), 0.62, 0.150))
    # the comb itself rises from the big ones, past the cape: of which crystal, how far along it, direction, length, radius. From behind they
    # open like a fan, the tallest inside, so that each one stands alone against the ground
    BUDS = ((0, 0.72, (0.50, 0.84, 0.05), 0.52, 0.100), (1, 0.82, (0.14, 0.98, 0.06), 1.16, 0.165), (1, 0.94, (0.66, 0.70, 0.10), 0.46, 0.095),
            (2, 0.95, (0.13, 0.95, 0.20), 1.66, 0.220), (2, 0.96, (0.36, 0.88, 0.28), 0.98, 0.150), (2, 0.40, (0.70, -0.55, 0.45), 0.46, 0.095))

    # the two big ones a side are no pair: height, extra lean (out, up, back), broken
    UNEVEN = {(1, 1): (0.90, (0.10, 0, 0.10), False), (-1, 1): (1.10, (-0.02, 0, -0.06), False),
              (1, 3): (1.07, (0.02, 0, 0.12), False), (-1, 3): (0.93, (0.12, 0, -0.10), True)}

    def crest(self):
        g = np.random.default_rng(5)
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            roots = []
            for i, (v, t, d, ln, r) in enumerate(self.CREST):
                p = self.cr(v, t * sd, 0.05)[0]
                b = self.rigid(p, self.croup_skin, 110)
                d = unit(V(*d) * m + g.uniform(-0.05, 0.05, 3))
                ln = ln * g.uniform(0.94, 1.06)
                roots.append((p, d, ln, b))
                self.crystal(f"ice{sd}m{i}", p, d, ln, r, b, dens=1.0, blunt=(0, 0.10, 0.17, 0)[i])
            for i, (k, a, e, ln, r) in enumerate(self.BUDS):
                p, d, big, b = roots[k]
                tall, lean, broken = self.UNEVEN.get((sd, i), (1.0, (0, 0, 0), False))
                self.crystal(f"ice{sd}b{i}", p + d * big * a, unit(V(*e) + V(*lean)) * m, ln * tall * g.uniform(0.95, 1.05), r, b, waist=ln > 0.9, foot=r * 0.85, broken=broken)
            p, d, big, b = roots[2]
            for i, (a, e, ln, r) in enumerate(((0.80, (0.55, 0.30, -0.60), 0.32, 0.085), (0.90, (0.88, 0.22, 0.30), 0.30, 0.085))):  # round the foot of the tallest: seen from below in the gallop
                self.crystal(f"ice{sd}u{i}", p + d * big * a - V(0, 0.05, 0), V(*e) * m, ln, r, b, waist=False, sides=5, bury=0.05)
            for i in range(7):  # small ones all round the roots, they lie flatter
                k = i % 4
                v, t = self.CREST[k][0] + g.uniform(-0.09, 0.09), self.CREST[k][1] + g.choice((-1, 1)) * g.uniform(0.10, 0.17)
                p, n = self.cr(np.clip(v, 0.03, 0.9), t * sd, 0.045)
                self.crystal(f"ice{sd}s{i}", p, n * 0.7 + V(0, 0.05, 0.8) + g.uniform(-0.3, 0.3, 3), g.uniform(0.22, 0.36), g.uniform(0.065, 0.095), self.rigid(p, self.croup_skin, 110), sides=5, waist=False, bury=0.05)

    def tail_comb(self):
        """The comb goes on over the root of the tail: seen under every cape. Each crystal rides on the tail right under it."""
        skin = self.tail
        for i, (z, ln, r) in enumerate(((2.72, 0.60, 0.140), (2.94, 0.68, 0.155), (3.20, 0.54, 0.130), (3.44, 0.40, 0.105))):
            p = self.drop(CX + 0.05 * (-1) ** i, z) - V(0, 0.05, 0)
            b = self.rigid(p, skin, 24)
            self.crystal(f"icet{i}", p, V(0.14 * (-1) ** i, 0.95, 0.30), ln, r, b, waist=False, bury=0.12)
            self.crystal(f"icet{i}b", p + V(-0.10 * (-1) ** i, -0.05, 0.02), V(-0.62 * (-1) ** i, 0.75, 0.25), ln * 0.60, r * 0.70, b, waist=False, bury=0.10, sides=5)

    def frozen(self):
        """The warg's own grey spikes on withers and neck are frozen in: ice on their own shape, a taller crystal behind each of the larger."""
        m, lab = self.st.m, self.lab
        for k in np.unique(lab[self.spike]):
            on = lab == k
            q = m.pos[on]
            if not (-2.6 < q[:, 2].min() and q[:, 2].max() < -0.6 and q[:, 1].min() > 3.6) and not (0.9 < q[:, 2].min() and q[:, 2].max() < 1.3):
                continue
            P0, F, b = self.skin_of(on, 0.016)
            p = self.st.solid(f"claw{k}", P0, F, "ice", "frozen", b, "Pazury", dens=0.7)
            p.flat = True

    def neck_comb(self):
        g = np.random.default_rng(12)
        for i, (z, ln) in enumerate(((-1.36, 0.40), (-1.66, 0.48), (-1.98, 0.50), (-2.30, 0.44))):
            for j, sx in enumerate((0.13, -0.15)):
                p = self.drop(CX + sx, z + 0.08 * j) - V(0, 0.02, 0)
                mask = self.yoke_skin if z > -2.0 else self.main & (self.st.m.vgroup == "head")
                self.crystal(f"icen{i}{j}", p, V(sx * 2.0, 0.80, 0.62), ln * g.uniform(0.75, 1.05), 0.068, self.rigid(p, mask, 16), waist=False, bury=0.12, sides=5)

    # ------------------------------------------------------------------------------------------------ croup
    def hem_at(self, v):
        return np.interp(v, (-0.1, 0.2, 0.5, 0.75, 0.9), (0.95, 0.99, 0.92, 0.74, 0.50))

    def cloth(self):
        """The woven cloth over the rump and the red plates, its hem bound with fur; two steel plates lie on it, strapped to each other over the back
        and to the saddle; the ice has broken out round them."""
        st = self.st
        v = np.linspace(-0.10, 0.88, 12)
        H = (1.0, 0.82, 0.62, 0.42, 0.21, 0.0)
        for sd in (-1, 1):
            rows = []
            for h, o in zip(H, (0.052, 0.050, 0.046, 0.042, 0.040, 0.040)):
                rows.append(self.cr(np.clip(v, 0, 1), h * self.hem_at(v) * sd, o + 0.018 * np.sin(np.arange(12) * 1.7) * (h > 0.7))[0] + V(0, 0, 1) * np.minimum(v, 0)[:, None])
            P0 = np.array(rows)
            N = L.grid_normals(P0, V(sd, 0.6, 0.3))
            st.plate(f"cloth{sd}", P0[:, ::sd], "wool", "zad", self.b_croup, "Zad", N[:, ::sd], thick=0.035, sides="blr", share="zad", dens=1.0)
            # the fur sewn to the hem: a roll and locks that hang from it
            hem = np.concatenate([P0[0], P0[1:4, -1]])
            nrm = np.concatenate([N[0], N[1:4, -1]])
            st.tube(f"hemroll{sd}", hem + nrm * 0.012, 0.062, "fur", "hem", self.b_croup, "Futro", sides=5, share="hem", dens=0.9)
            st.pieces[-1].turned = np.ones(len(hem) * 5 + 2, bool)
            fall = np.concatenate([P0[0] - P0[1], np.repeat(V(sd * 0.04, -0.08, 0.18)[None], 3, 0)])
            s = np.linspace(0.15, len(hem) - 1.1, 25)
            g = np.random.default_rng(31)
            for i, k in enumerate(s):
                at = lambda A: np.array([np.interp(k, np.arange(len(hem)), A[:, j]) for j in range(3)])  # noqa: E731,B023
                p, n = at(hem), unit(at(nrm))
                self.lock(f"lockh{sd}{i}", p + n * 0.02, unit(at(fall)) + V(0, -0.5, 0.15) + g.uniform(-0.2, 0.2, 3), n, g.uniform(0.22, 0.38), g.uniform(0.038, 0.050), self.rigid(p, self.croup_skin, 8), lift=0.18, split=g.choice((-1, 1)))

    def hips(self):
        st = self.st
        for sd in (-1, 1):
            vv, tt = np.linspace(0.05, 0.80, 7), np.linspace(1, -1, 5)
            rows = []
            for a in tt:
                half = 0.21 + 0.03 * np.sin(np.linspace(0, math.pi, 7))
                mid = 0.42 + 0.02 * np.linspace(-1, 1, 7)
                w = half * np.interp(np.linspace(-1, 1, 7), (-1, -0.6, 0.4, 1), (0.72, 1.0, 0.95, 0.35))
                rows.append(self.cr(vv, (mid + a * w) * sd, 0.078 + 0.045 * (1 - a ** 2))[0])
            P0 = np.array(rows)
            N = L.grid_normals(P0, V(sd, 0.8, 0.2))
            st.plate(f"hip{sd}", P0[:, ::sd], "psteel", "hip", self.b_hip, "Blacha", N[:, ::sd], thick=0.05, share="hip", dens=1.15)
        t = np.linspace(-0.05, 0.86, 8)  # a strap sewn over the seam of the two cloths, from the saddle to the tail
        P0 = np.array([self.cr(np.clip(t, 0, 1), 0.0, 0.066)[0] + V(dx, -0.012 * (dx != 0), 0) + V(0, 0, 1) * np.minimum(t, 0)[:, None] for dx in (-0.075, 0.0, 0.075)])
        N = L.grid_normals(P0, V(0, 1, 0))
        st.plate("strip6", P0, "rhide", "seam", self.b_hip, "Paski", N, thick=0.045, sides="tb", dens=1.0)
        for j, v in enumerate((0.20, 0.55)):  # straps over the back from plate to plate, a buckle on each
            t = np.linspace(-0.27, 0.27, 7)
            P0 = np.array([self.cr(v + dv, t, 0.092 + 0.012 * (np.abs(t) > 0.2))[0] for dv in (0.045, -0.045)])
            N = np.repeat(self.cr(v, t)[1][None], 2, 0)
            st.plate(f"strip9{j}", P0, "rhide", "thong", self.b_hip, "Paski", N, thick=0.03, sides="tb", share="thong", dens=1.0)
            p, n = self.cr(v, 0.13, 0.098)
            self.buckle(f"buckleh{j}", p, n, V(0, 0, 1), 0.14, self.rigid(p, self.croup_skin, 110), "Paski")

    # ------------------------------------------------------------------------------------------------ the mantle
    def mantle(self):
        """A thick white pelt over the withers, on the leather collar: a padded body and three rows of locks; it laps over the shoulder plates."""
        st = self.st
        f = np.linspace(-80, 80, 21)
        k = np.abs(f) / 80
        # long on the back in front of the pommel, cut away at the sides where the rider's knees are
        BK, FR = lambda a: np.interp(np.abs(a), (0, 12, 32, 60, 80), (-0.36, -0.32, -0.08, -0.06, -0.14)), lambda a: np.interp(np.abs(a), (0, 40, 80), (0.50, 0.50, 0.40))  # noqa: E731
        bk, fr = BK(f), FR(f)
        q = np.array([0.0, 0.10, 0.38, 0.68, 0.92, 1.0])[:, None]
        puff = np.array([0.055, 0.105, 0.150, 0.140, 0.095, 0.05])[:, None] * (1 - 0.35 * smooth(0.55, 1.0, k))
        P0, N = self.yk(bk + (fr - bk) * q, f[None], puff + 0.055 * smooth(0.6, 1.0, k))
        st.plate("mantle", P0, "fur", "mantle", self.b_mantle, "Futro", N, thick=0.05, dens=1.0)
        g = np.random.default_rng(3)
        for r_, (s, n_, ln, w) in enumerate(((0.02, 31, 0.42, 0.054), (0.33, 27, 0.45, 0.056), (0.64, 23, 0.44, 0.054))):
            for i, u in enumerate((np.arange(n_) + 0.5) / n_ * 2 - 1):
                a = u * 82 + g.uniform(-2.4, 2.4)
                if r_ == 2 and abs(a) > 72:
                    continue  # (its place is the pauldron's: the tips came out through the cap)
                kk = abs(a) / 80
                low = 1 - smooth(0.72, 0.92, kk)  # beside the pauldron they lie flat and short
                sj = s + (g.uniform(-0.09, 0.09) if r_ else g.uniform(-0.01, 0.08))  # (no straight rows)
                b0, b1 = BK(a), FR(a)
                off = float(np.interp(sj, q[:, 0], puff[:, 10])) * (1 - 0.35 * smooth(0.55, 1.0, kk)) + 0.055 * smooth(0.6, 1.0, kk)
                p, n = self.yk(b0 + (b1 - b0) * sj, a, off - 0.02)
                e = self.yk(b0 + (b1 - b0) * sj - 0.12, a, off)[0]
                sweep = 0.22 * math.sin(a * 0.11 + 2.1 * r_)  # whole tufts lie one way, then the other
                back = unit(e - p) + V(np.sign(a) * 0.35 * kk + sweep * (1 - 0.6 * kk), -0.35 * kk, 0.5 * sweep * kk) + g.uniform(-0.16, 0.16, 3)
                size = ln * g.uniform(0.72, 1.28) * np.interp(kk, (0, 0.2, 0.35, 0.9, 1), ((0.55, 0.52, 0.5, 0.5, 0.8), (0.72, 0.72, 0.8, 0.95, 1.0), (1, 1, 1, 1, 1))[r_]) * (0.62 + 0.38 * low)
                self.lock(f"lockm{r_}{i}", p, back, n, size, w * g.uniform(0.8, 1.2), self.rigid(p, self.yoke_skin, 16), lift=g.uniform(0.16, 0.27) * (0.35 + 0.65 * low), split=g.choice((-1, 1)) * g.uniform(0.7, 1.2))
        for sd in (-1, 1):  # its two ends fall over the shoulder plates
            for i, s in enumerate(np.linspace(0.02, 0.38, 6)):
                p, n = self.yk(s, 76 * sd, 0.085)
                self.lock(f"locke{sd}{i}", p, V(sd * 0.12, -1, 0.05) + g.uniform(-0.18, 0.18, 3), n, g.uniform(0.17, 0.30), 0.050, self.rigid(p, self.yoke_skin, 16), lift=0.18, split=g.choice((-1, 1)))

    # ------------------------------------------------------------------------------------------------ shoulders
# one pauldron: a domed cap and two narrow lames that slide out from under it, all inside one outline that rounds to a blunt point.
    # middle of the lower edge, how far its corners rise, middle z, half width, top, offset from the skin
    LAMES = ((2.83, 0.20, -1.575, 0.375, 3.52, 0.125), (2.62, 0.20, -1.60, 0.315, 2.98, 0.108), (2.49, 0.16, -1.655, 0.215, 2.76, 0.102))

    def sway(self, sd, q, k):
        """As BoneWarg.sway: the front of a plate goes a third with the leg, its rear mostly with the body."""
        w = self.rigid(V(sd, 2.4, -1.3), self.shoulder_skin, 60)(np.zeros((1, 3)))[0]
        leg = np.zeros_like(w)
        leg[w.argmax()] = 1
        body = self.rigid(V(sd, 3.6, -1.3), self.shoulder_skin, 60)(np.zeros((1, 3)))[0] * (1 - leg)
        a = np.clip(0.33 - 0.13 * np.asarray(q, float) + 0.03 * k, 0, 1)[..., None]
        return body / body.sum() * (1 - a) + leg * a

    def pauldron(self):
        """A shoulder in one piece to the eye: the cap with the hunters' sign, two lames under it that follow its curve, one keel down all three.
        It ends over the rider's toes, which come forward to it in galop2 and 7; frost on the lower edges, icicles on the front half."""
        st = self.st
        for sd in (-1, 1):
            for k, (low, rise, mid, half, top, off) in enumerate(self.LAMES):
                n = 9
                q = np.linspace(-1, 1, n)
                zz = mid + q * half

                def bind(pos, k=k, mid=mid, half=half, sd=sd):
                    return self.sway(sd, np.clip((pos[:, 2] - mid) / half, -1, 1), k)
                bind.keep = self.shoulder_skin
                edge = low + rise * np.abs(q) ** 2.2
                rows = []
                for t in ((1.0, 0.80, 0.52, 0.24, 0.0) if k == 0 else (1.0, 0.55, 0.0)):
                    crown = top - (0.26 if k == 0 else 0.06) * np.abs(q) ** 3  # (round shoulders, no square corner beside the fur)
                    y = crown + (edge - crown) * t
                    z = mid + (zz - mid) * (1 - 0.10 * t ** 3 * (k == 0))
                    a = self.sh(sd, y, z, 0.0)[0][:, 0] * sd
                    x = np.polyval(np.polyfit(q, a, 2), q)
                    dome = 0.075 * math.sin(math.pi * min(1, 0.15 + 0.75 * t)) if k == 0 else 0.020 * t
                    x = x + 0.7 * max(0, (a - x).max()) + off + (0.085 - 0.012 * k + dome) * (1 - q ** 2) - 0.03 * np.abs(q) ** 3 + 0.022 * np.exp(-(q / 0.16) ** 2)
                    rows.append(np.stack([x * sd, y, z], -1))
                P0 = np.array(rows)
                N = L.grid_normals(P0, V(sd, 0.1, 0))
                st.plate(f"lame{sd}{k}", P0[:, ::-sd], "psteel", "lame%d" % k, bind, "Naramienniki", N[:, ::-sd], thick=0.045, share="lame%d" % k, dens=1.15)
                g = np.random.default_rng(70 + k)
                for i, u in enumerate(((2.0,), (1.4, 2.6), (1.3, 2.4, 3.6))[k]):
                    p = np.array([np.interp(u, np.arange(n), P0[0, :, c]) for c in range(3)])
                    w = self.sway(sd, np.clip((p[2] - mid) / half, -1, 1), k)
                    b = lambda pos, w=w: np.repeat(np.reshape(w, (1, -1)), len(pos), 0)  # noqa: E731
                    b.keep = self.shoulder_skin
                    self.icicle(f"icicles{sd}{k}{i}", p + V(-sd * 0.02, 0.01, 0), g.uniform(0.12, 0.21), 0.024, b)

    # ------------------------------------------------------------------------------------------------ chest and head
    def breast(self):
        st = self.st
        b = L.surface_bind(st, self.yoke_skin, 60)
        f = np.linspace(100, 260, 17)  # (both ends go in under the shoulder plates)
        g = np.where(f > 180, f - 360, f)
        s0 = 0.10
        up, n = self.yk(s0 + 0.075, g, 0.075)
        lo, _ = self.yk(s0 - 0.075, g, 0.085)
        st.plate("strip8", np.array([lo, up]), "rhide", "thong", b, "Napiersnik", np.array([n, n]), thick=0.035, sides="tb", dens=1.2)
        r = np.random.default_rng(17)
        for i in range(17):
            k = 0.7 + i * 14.6 / 16
            p = np.array([np.interp(k, np.arange(17), lo[:, c]) for c in range(3)])
            nn = unit(np.array([np.interp(k, np.arange(17), n[:, c]) for c in range(3)]))
            mid = 1 - abs(i - 8) / 8
            ln = (0.20 + 0.26 * mid) * (1.0 if i % 2 == 0 else 0.62) * r.uniform(0.85, 1.12)
            self.icicle(f"icicleb{i}", p + nn * 0.025 + V(0, 0.03, 0), ln, 0.034 + 0.016 * mid * (i % 2 == 0), b)
        p, n = self.yk(s0 + 0.02, 180.0, 0.10)
        c = self.rigid(p, self.yoke_skin, 60)
        self.disc("disc", p, n, 0.23, "disc", c, "Napiersnik", dome=0.06, th=0.05, dens=1.4)
        st.pieces[-1].slot = "psteel"
        for sd in (-1, 1):
            p, n = self.yk(s0, 150 * sd, 0.088)
            self.buckle(f"buckleb{sd}", p, n, self.yk(s0, 160 * sd, 0)[0] - self.yk(s0, 140 * sd, 0)[0], 0.17, b, "Napiersnik")

    def brow(self):
        """A steel plate on the warg's brow, ridged, held by a strap under the jaw, a crown of small ice crystals behind it."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        st, b, m = self.st, self.b_head, self.st.m
        a, e = self.drop(CX, -3.28), self.drop(CX, -2.42)
        d = unit(e - a)
        up = unit(V(0, 1, 0) - d * d[1])
        ln = np.linalg.norm(e - a)
        rows = []
        for z, w, h in ((-3.28, 0.09, 0.03), (-3.08, 0.17, 0.035), (-2.86, 0.23, 0.045), (-2.64, 0.27, 0.05), (-2.42, 0.21, 0.06)):  # it lies on the brow itself
            c = self.drop(CX, z)
            row = []
            for x in (-1, -0.66, -0.33, 0, 0.33, 0.66, 1):
                y = max(self.drop(CX + x * w, z)[1], c[1] - 0.20 * x * x)
                row.append(V(CX + x * w, y + h + 0.030 * (1 - abs(x)), z))
            rows.append(row)
        P0 = np.array(rows)
        N = L.grid_normals(P0, V(0, 1, 0))
        st.plate("skull", P0, "psteel", "brow", b, "Czolo", N, thick=0.05, dens=1.5)
        for i, (x, t, l_, r) in enumerate(((0.0, 0, 0.50, 0.095), (0.13, 32, 0.36, 0.075), (-0.14, -32, 0.40, 0.078))):
            c = self.drop(CX + x, -2.50) + V(0, 0.03, 0)
            self.crystal(f"iceh{i}", c, d * 0.9 + up * 0.62 + V(math.sin(math.radians(t)) * 0.75, 0, 0), l_, r, b, waist=False, bury=0.08)
        # the strap: rays from inside the head find the way under the jaw
        F = m.faces[(self.main & (m.vgroup == "head"))[m.faces].all(1)]
        bv = BVHTree.FromPolygons([Vector(q) for q in m.pos.tolist()], F.tolist())
        c = a + d * ln * 0.62 - up * 0.16
        g = np.radians(np.linspace(66, 294, 17))
        R = []
        for t in g:
            q = V(math.sin(t), 0, 0) + up * math.cos(t)
            hit = bv.ray_cast(Vector((c + q * 1.4).tolist()), Vector((-q).tolist()), 1.4)
            R.append(1.4 - hit[3] if hit[0] is not None else 0.4)
        R = np.array(R)
        R = np.maximum(np.convolve(np.pad(R, 1, mode="edge"), (0.25, 0.5, 0.25), "valid"), R)
        q = V(1, 0, 0) * np.sin(g)[:, None] + up * np.cos(g)[:, None]
        path = c + q * (R + 0.022)[:, None]
        st.plate("strip7", np.array([path - d * 0.045, path + d * 0.045]), "rhide", "thong", b, "Czolo", np.array([q, q]), thick=0.03, sides="tb", dens=1.2)

    def fitted(self, baked, frames):
        """The fit may move a shoulder plate alone: a row moves outward only, and no more than the one above it."""
        names = [p.name for p in self.st.pieces]
        for sd in (-1, 1):
            most = 0.08
            for k in range(3):
                q = baked.piece == names.index(f"lame{sd}{k}")
                out = (baked.rest[q] - self.start[q]).mean(0)[0] * sd
                most = float(np.clip(out, 0, most))
                baked.rest[q] = self.start[q] + V(sd * most, 0, 0)
                print("row", sd, k, "out", round(out, 3), "->", round(most, 3))
                for i, nm in enumerate(names):
                    if nm.startswith(f"icicles{sd}{k}"):
                        baked.rest[baked.piece == i] = self.start[baked.piece == i] + V(sd * most, 0, 0)
        L.set_points(baked.ob, baked.rest)
        baked.sharpen(baked.ob.data)

    def finish(self, paths):
        """Rime is snow, not metal: white paint on the steel goes matt."""
        from PIL import Image
        col = np.asarray(Image.open(paths[0]).convert("RGB"), np.float32) / 255
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32).copy() / 255
        lum = col.mean(2)
        k = np.zeros_like(lum)
        for p in self.st.pieces:
            if p.slot in ("psteel", "ice"):
                x, y, w, h = [int(q) for q in p.rect]
                k[y:y + h, x:x + w] = smooth(0.84, 0.93, lum[y:y + h, x:x + w]) if p.slot == "psteel" else 0.35 * smooth(0.90, 0.98, lum[y:y + h, x:x + w])
        mr[..., 1] = mr[..., 1] * (1 - k) + 0.88 * k
        mr[..., 2] *= 1 - 0.95 * k
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])

    def signature(self):
        self.crest()  # (first: the biggest pieces give their canvases their size)
        self.tail_comb()
        self.cloth()
        self.hips()
        self.pauldron()
        self.mantle()
        self.frozen()
        self.neck_comb()
        self.breast()
        self.brow()

    def build(self):
        st = super().build()
        for p in st.pieces:
            if p.style in ("cantle", "pommel"):
                p.slot = "psteel"
            elif p.style == "collar":
                p.slot = "fur"
            elif p.style.startswith("flap"):
                p.slot = "wool"
            elif p.slot == "hide":
                p.slot = "rhide"
        return st


NOT_WORN = ("Lod", "Sople", "Futro", "Strzemiona", "Czolo", "Pazury", "Paski")
CLOSE = [("grzebien z lodu", 150, 28, (0, 3.0, 1.6), 4.0), ("czolo i futro", 32, 14, (0, 4.2, -2.4), 3.0), ("blachy na barku", 75, 8, (0.9, 2.95, -1.5), 2.2),
         ("siodlo i strzemie", 90, 14, (0.6, 3.1, 0.1), 2.6), ("strzemie od przodu", 40, 14, (0.9, 2.8, -0.5), 2.0), ("piers i sople", 8, 4, (0, 2.6, -2.3), 2.2),
         ("nasada lodu, paski", 185, 48, (0, 3.3, 1.4), 2.4), ("futro na klebie", 140, 40, (0, 3.8, -1.2), 2.4)]

if __name__ == "__main__":
    B.run(FrostWarg, styles, "gear_mountskin_warg_frost", "Mrozny Warg", os.environ.get("MG_OLD", "art/mounts/gear/gear_mountskin_warg_frost.glb"), "v4", close=CLOSE, not_worn=NOT_WORN, beside="przy lodzie",
          ride=(0, 3.3, 0.2), ride_wide=8.0, gallop_shots=(1, 2, 6, 7), feet=(2, 7), feet_at=(0.9, 2.8, -0.8), feet_wide=2.6)
