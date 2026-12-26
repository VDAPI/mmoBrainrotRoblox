"""Rzad Smoczego Jezdzca (postac.smok_jezdziec, mountskin_drake_rider): the working kit of an order of dragon riders. Signature: a tail
guard of seven big lames in oxblood leather that step down from the saddle to the tip of the tail, each with a riveted bronze edge, under a
tall saddle back with a campaign blanket rolled up behind it. Up close: a quiver of three short dragon lances slung low on the right flank and
a saddlebag on the left, safety straps from the saddle back, knee rolls, a leather half-chamfron on a bridle, the badge of the order (a dragon's
claw round a ring) in bronze on the breast and the saddle back and stamped into the flaps.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I smok_jezdziec.py --out DIR [--only raw,quick | measure | ...] [--fast]

The base is smok_baza.py; `low` / `girth_at` and the fit come from smok_obsydian.py, `back_at`, `under_cape` and `lathe` from smok_burza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import smok_baza as B  # noqa: E402
from smok_baza import CX, K, P, lay_grain, leather  # noqa: E402
from smok_burza import StormDrake, lay_metal, metal, noise  # noqa: E402
from smok_obsydian import FLAP, dist_line, tag  # noqa: E402

OX, OX_RUB = "#5A1815", "#904C37"
BROWN, BROWN_D, BROWN_L, RUB = "#33201A", "#22150F", "#4A2F22", "#8F6748"
BRONZE, BRONZE_E, BRONZE_D = "#8E682F", "#BFA069", "#3A2610"
WOOL, WOOL_D, THREAD = "#B39D76", "#4B3527", "#C9A878"
K.SLOT_PROPS["hide"] = (0.74, 0.0, 0.0, 0.0)
for _s, _p in (("wool", (0.96, 0.0, 0.0, 0.0)), ("wood", (0.70, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def bronze_at(cv, k, q, seed=1, shine=1.0):
    """Old bronze where k = 1; q = -1..1 across the band (its crown at 0). `shine`: 1 = polished, 0 = dull, browned."""
    n = noise(cv, 0.07, seed + 3)
    c = L.mix(np.broadcast_to(P.hexf(BRONZE), cv.img.shape), BRONZE_D, np.clip(np.abs(q) ** 2.5 * 0.7 + 0.22 * n, 0, 1))
    c = L.mix(c, BRONZE_E, np.exp(-((q + 0.15) / 0.36) ** 2) * np.clip(0.50 + 0.6 * n, 0, 1) * (0.25 + 0.75 * shine))
    c = c * (0.80 + 0.20 * shine)
    cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
    cv.hgt = cv.hgt * (1 - k) + k * (0.8 + 0.8 * np.sqrt(np.clip(1 - q * q, 0, 1)))
    tag(cv, "gold", k * (0.35 + 0.65 * shine))


def rivets(cv, d, along, at, step=0.17, r=0.027, shine=1.0):
    """Domed heads along a band: `d` = distance from its edge, `at` = where their middle lies."""
    x = (np.modf(along / step + 100)[0] - 0.5) * step
    q = np.hypot(x, d - at)
    cv.mul(1 - 0.75 * np.exp(-((q - r * 1.35) / (r * 0.35)) ** 2))
    k = smooth(r * 1.1, r * 0.85, q)
    lit = np.exp(-(np.hypot(x + r * 0.25, d - at - r * 0.25) / (r * 0.6)) ** 2)
    c = L.mix(np.broadcast_to(P.hexf("#A67E40"), cv.img.shape), "#F2DCA8", lit * (0.35 + 0.55 * shine)) * (0.78 + 0.22 * shine)
    cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
    cv.hgt = cv.hgt + 1.4 * k * np.sqrt(np.clip(1 - (q / r) ** 2, 0, 1))
    tag(cv, "gold", k * (0.35 + 0.65 * shine))


def lay_worn(seed=1, amount=1.0, col=OX_RUB):
    """Thick leather that was ridden in: long soft creases, dry pale scuffs on what stands proud, a few scratches of claws and buckles."""
    def f(cv):
        n, m, g = noise(cv, 0.22, seed), noise(cv, 0.06, seed + 1), noise(cv, 0.018, seed + 2)
        cv.mul(1 + 0.20 * n + 0.07 * m)
        a = np.modf(cv.sv / 0.115 + 0.9 * n + 0.25 * m + 60)[0] - 0.5
        cr = np.exp(-(a / 0.045) ** 2) * np.clip(m + 0.1, 0, 1)
        cv.mul(1 - 0.38 * cr * amount)
        cv.img = L.mix(cv.img, col, np.exp(-((a - 0.11) / 0.06) ** 2) * np.clip(m + 0.1, 0, 1) * 0.30 * amount)
        s = np.clip(n * 0.8 + m * 0.8 - 0.42, 0, 1) * np.clip(0.75 + 0.7 * g, 0, 1) * amount
        cv.img = L.mix(cv.img, col, np.clip(s * 1.1, 0, 0.60))
        r = np.random.default_rng(seed + 77)
        for _ in range(int(3 * cv.W * cv.H * amount) + 1):
            x, y, w, ln = r.uniform(-cv.W / 2, cv.W / 2), r.uniform(0.1, cv.H), r.uniform(0, math.pi), r.uniform(0.05, 0.16)
            u, v = (cv.su - x) * math.cos(w) + (cv.sv - y) * math.sin(w), -(cv.su - x) * math.sin(w) + (cv.sv - y) * math.cos(w)
            k = np.exp(-(v / 0.006) ** 2) * smooth(ln, ln * 0.6, np.abs(u))
            cv.img = L.mix(cv.img, "#A8684C", k * 0.6)
            cv.hgt = cv.hgt - 0.4 * k
        cv.hgt = cv.hgt - 0.6 * cr + 0.25 * m
        tag(cv, "rub", np.clip(s * 1.3, 0, 0.8))
    return f


def lay_lame(seed=1, rim=0.070, inset=0.07, sides=True, top=False, dark=0.56, step=0.18, shine=1.0, glow=0.20):
    """A lame: bronze bound round its free edges with rivets through it, a double row of saddler's stitches inside, the belly rubbed pale,
    darkness where the lame before it lies over it. `glow`: how much lighter the middle of the plate is, so that the red holds at night."""
    def f(cv):
        v = np.clip((cv.sv - inset) / max(0.1, cv.H - inset), 0, 1)
        cv.mul(1 + glow * np.exp(-((v - 0.36) / 0.24) ** 2) * (1 - 0.6 * np.abs(cv.U * 2 - 1) ** 3))
        n = noise(cv, 0.10, seed + 5)
        cv.mul(1.06 - dark * 0.9 * 1.15 * smooth(0.50, 0.92, v) + 0.10 * np.exp(-((v - 0.36) / 0.15) ** 2))
        cv.img = L.mix(cv.img, OX_RUB, np.exp(-((v - 0.34) / 0.13) ** 2) * np.clip(0.18 + 0.5 * n, 0, 0.45))
        d, along = cv.sv - inset, cv.su
        if top:
            d2 = cv.H - cv.sv - inset
            d = np.minimum(d, d2)
        if sides:
            e = cv.edge - inset
            along = np.where(e < d, cv.sv, cv.su)
            d = np.minimum(d, e)
        for o in (0.045, 0.085):
            g = np.exp(-((d - rim - o) / 0.009) ** 2)
            on = np.modf(along / 0.058 + 100)[0]
            cv.mul(1 - 0.35 * g)
            cv.img = L.mix(cv.img, THREAD, g * ((on > 0.2) & (on < 0.8)) * 0.55)
            cv.hgt = cv.hgt - 0.4 * g + 0.8 * g * ((on > 0.2) & (on < 0.8))
        cv.mul(1 - 0.80 * np.exp(-((d - rim - 0.008) / 0.014) ** 2))
        bronze_at(cv, smooth(rim, rim * 0.92, d), np.clip(d / rim, 0, 1) * 2 - 1, seed, shine)
        cv.mul(1 - 0.5 * smooth(0.0, -0.02, d))
        rivets(cv, d, along, rim * 0.5, step, min(0.030, rim * 0.36), shine)
    return f


def lay_edge(col=OX_RUB, inset=0.045, w=0.05, k=0.7, seed=3):
    """The cut edge of thick leather, polished by hands."""
    def f(cv):
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge) - inset
        n = noise(cv, 0.05, seed)
        q = smooth(w, w * 0.6, d)
        cv.mul(1 - 0.5 * np.exp(-((d - w * 1.2) / 0.010) ** 2))
        cv.img = L.mix(cv.img, col, q * np.clip(k + 0.4 * n, 0, 0.9))
        tag(cv, "rub", q * 0.7)
    return f


# ------------------------------------------------------------------------------------------------ the badge
_BADGE = []


def badge(x, y):
    """The badge of the order at x, y in -1..1: a dragon's claw closing on a ring. Returns (figure, cut lines)."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import map_coordinates
    q = 600
    if not _BADGE:
        fig, cut = Image.new("L", (q, q), 0), Image.new("L", (q, q), 0)
        a, b = ImageDraw.Draw(fig), ImageDraw.Draw(cut)
        at = lambda x, y: ((x * 0.5 + 0.5) * q, (0.5 - y * 0.5) * q)  # noqa: E731

        def ball(d, x, y, r, c):
            u, v = at(x, y)
            d.ellipse((u - r * q / 2, v - r * q / 2, u + r * q / 2, v + r * q / 2), fill=c)
        for t in np.linspace(0, 2 * math.pi, 260):
            ball(a, 0.47 * math.cos(t), -0.18 + 0.47 * math.sin(t), 0.095, 255)
        for way in (((-0.10, 0.62), (-0.62, 0.42), (-0.86, -0.20), (-0.30, -0.44)), ((0.0, 0.66), (0.02, 0.35), (0.05, -0.05), (-0.02, -0.52)), ((0.10, 0.62), (0.62, 0.42), (0.86, -0.20), (0.30, -0.44))):
            w = np.array(way, float)
            t = np.linspace(0, 1, 220)[:, None]
            p = (1 - t) ** 3 * w[0] + 3 * t * (1 - t) ** 2 * w[1] + 3 * t ** 2 * (1 - t) * w[2] + t ** 3 * w[3]
            r = 0.155 * (1 - t[:, 0]) ** 0.75 + 0.012
            for c, k in zip(p, r):
                ball(b, *c, k + 0.045, 255)
                ball(a, *c, k + 0.045, 0)
            for c, k in zip(p, r):
                ball(b, *c, k, 0)
                ball(a, *c, k, 255)
            for h in (0.24, 0.44):  # its knuckles
                i = int(h * 219)
                n = unit(np.append(p[i + 2] - p[i - 2], 0))
                b.line([at(p[i][0] - n[1] * r[i] * s, p[i][1] + n[0] * r[i] * s) for s in (-1, 1)], fill=255, width=9)
        ball(a, 0, 0.70, 0.20, 255)
        _BADGE.extend(np.asarray(im, np.float32) / 255 for im in (fig, cut))
    u, v = (np.asarray(x) * 0.5 + 0.5) * q, (0.5 - np.asarray(y) * 0.5) * q
    return [map_coordinates(im, [v, u], order=1, mode="constant") for im in _BADGE]


def lay_badge(th=0.05):
    """Cast in bronze: the figure proud and bright on a dark, pitted ground, a round rim with a bead."""
    def f(cv):
        a, b = np.clip(cv.su / (cv.W / 2 - th), -1, 1), np.clip((cv.sv - cv.H / 2) / (cv.H / 2 - th), -1, 1)
        x, y = a * np.sqrt(1 - b * b / 2), b * np.sqrt(1 - a * a / 2)
        r, n = np.hypot(x, y), noise(cv, 0.02, 4)
        fig, cut = badge(x / 0.80, y / 0.80)
        cv.img = L.mix(np.broadcast_to(P.hexf("#4B1512"), cv.img.shape).astype(np.float32).copy(), "#2A0B09", np.clip(0.5 * n + 0.3, 0, 1))
        soft = K.blur(fig, max(1.0, cv.ppu * 0.012))
        c = L.mix(np.broadcast_to(P.hexf("#CF9C4C"), cv.img.shape), "#FFE9B4", np.clip(soft - np.roll(soft, -max(1, int(cv.ppu * 0.014)), 0), 0, 1) * 1.6)
        cv.img = cv.img * (1 - fig[..., None]) + c * fig[..., None]
        cv.img = L.mix(cv.img, "#1E0A07", cut * 0.9)
        cv.hgt = cv.hgt + 1.8 * soft - 0.8 * cut
        tag(cv, "gold", fig * (1 - cut))
        k = smooth(0.83, 0.87, r)
        bronze_at(cv, k, np.clip((r - 0.93) / 0.09, -1, 1), 2)
    return f


STAMP = 0.17, 3.12, 0.20  # the middle (z), (y) and half the size of the stamp on the flap


def lay_stamp(sd):
    """The badge pressed blind into the flap: the ground sunk and dark, the figure left standing and rubbed by the knee."""
    def f(cv):
        from scipy.interpolate import griddata
        su, sv, z, y = FLAP[sd]
        zz, yy = (griddata((su, sv), k, (cv.su, cv.sv), method="linear", fill_value=-9.0) for k in (z, y))
        x, y = (zz - STAMP[0]) / STAMP[2], (yy - STAMP[1]) / STAMP[2]
        fig, cut = badge(x / 0.84, y / 0.84)
        r, n = np.hypot(x, y), noise(cv, 0.02, 8)
        on = smooth(1.0, 0.95, r)
        cv.mul(1 - on * (1 - fig) * 0.55)
        cv.img = L.mix(cv.img, "#C08058", fig * np.clip(0.55 + 0.3 * n, 0, 1))
        cv.mul(1 - 0.7 * cut * on)
        ring = np.exp(-((r - 1.0) / 0.055) ** 2)
        cv.img = L.mix(cv.img, "#A86C4A", ring * 0.7)
        cv.hgt = cv.hgt + on * (1.2 * fig - 0.8) + 0.8 * ring
    return f


# ------------------------------------------------------------------------------------------------ blanket, wood, steel
def lay_wool(bands=((0.10, 0.034), (0.165, 0.014), (0.835, 0.014), (0.90, 0.034)), edge=0.36):
    """Undyed fulled wool: nap, a broad and a narrow stripe near each end, the free edge of the blanket with its blanket stitch along the roll."""
    def f(cv):
        n, m, g = noise(cv, 0.10, 3), noise(cv, 0.03, 4), noise(cv, 0.012, 5)
        cv.mul(1 + 0.08 * n + 0.04 * m + 0.07 * g)
        t = np.sin((cv.su + cv.sv) * 2 * math.pi / 0.042)  # the twill
        fold = np.sin(cv.U * 2 * math.pi * 5 + 1.6 * n) * np.clip(0.5 + n, 0, 1)
        cv.mul(1 + 0.05 * t + 0.09 * fold)
        for c, w in bands:
            k = smooth(w * 1.15, w * 0.85, np.abs(cv.V + 0.003 * m - c))
            cv.img = L.mix(cv.img, WOOL_D if w > 0.02 else "#7A2A20", k * np.clip(0.88 + 0.2 * g, 0, 1))
        d = (cv.U - edge) * cv.W
        cv.mul(1 - 0.65 * np.exp(-(np.clip(d, 0, 9) / 0.035) ** 2) * (d > -0.004))
        on = np.abs(np.modf(cv.sv / 0.085 + 40)[0] - 0.5) < 0.10
        cv.img = L.mix(cv.img, "#5A2A1E", (on & (d < 0) & (d > -0.055)) * 0.8)
        cv.hgt = cv.hgt + 0.05 * m + 0.05 * g + 0.10 * t + 0.35 * fold + 0.9 * smooth(0.0, -0.02, d) * smooth(-0.3, -0.05, d)
    return f


def lay_spiral(turns=3.2):
    def f(cv):
        g = np.abs(np.modf(cv.V * turns + cv.U + 40)[0] - 0.5) * 2
        cv.mul((0.80 + 0.25 * g) * (1 - 0.72 * np.exp(-(g / 0.22) ** 2)))
        cv.hgt = cv.hgt + g
    return f


def lay_wood():
    def f(cv):
        n = noise(cv, 0.03, 6)
        cv.mul(1 + 0.18 * np.sin(cv.U * 25 + 3 * n) + 0.12 * n)
        cv.img = L.mix(cv.img, "#C49A68", np.exp(-((cv.U - 0.25) / 0.12) ** 2) * 0.35)
    return f


def lay_head():
    """A forged lance head: a bright ground edge, a dark blood-free fuller, the middle ridge catching the light."""
    def f(cv):
        e = np.abs(np.modf(cv.U * 2)[0] - 0.5) * 2  # 0 on the ridge .. 1 on the edge
        n = noise(cv, 0.04, 7)
        cv.mul(0.80 + 0.12 * n)
        cv.img = L.mix(cv.img, "#E4E9EE", smooth(0.62, 0.80, e) * 0.85)
        cv.img = L.mix(cv.img, "#FFFFFF", np.exp(-(e / 0.12) ** 2) * 0.55)
        cv.mul(1 - 0.35 * np.exp(-((e - 0.42) / 0.14) ** 2))
    return f


def ox(seed, col=OX, layers=(), worn=1.0):
    return leather(col, seed, layers=[lay_grain(k=0.17, seed=seed, col=OX_RUB), lay_worn(seed, worn)] + list(layers), stitch=False, rub=0.20, rub_col=OX_RUB)


def styles():
    st = B.base_styles(hide=BROWN, hide_d=BROWN_D, hide_l=BROWN_L, rub=RUB, metal=BRONZE, stitch=THREAD)
    for k in ("stirrup", "nail"):
        st[k] = metal(30 + len(k), "#9A7238" if k != "nail" else "#C8974A")
    st["tread"] = metal(42, "#4F3C22", sheen=None)
    st["seatrim"] = leather("#6B4630", 6, layers=[], stitch=False, rub=0.60, rub_col="#B48A62")
    st["bowrim"] = leather("#5E3F28", 7, layers=[B.lay_bow_rim("#A98458")], stitch=False, rub=0.20, rub_col="#A98458")
    st["cantle"] = ox(5, layers=[lay_lame(5, rim=0.0001, inset=0.0, sides=False, dark=0.0), lay_nails()])
    st["pommel"] = ox(8, layers=[lay_nails()])
    st["padded"] = leather("#5A3A28", 2, layers=[B.lay_quilt()], rub_col=RUB)
    for sd in (-1, 1):
        st["flap%d" % sd] = ox(3, "#431412", [lay_stamp(sd), L.lay_stitches((0.115, 0.15), seed=4, col=THREAD), lay_edge()], 0.7)
    st["fender"] = ox(16, "#431412", [L.lay_stitches((0.10,), col=THREAD, seed=9), lay_edge()], 0.6)
    for k in range(7):
        st["lame%d" % k] = ox(20 + k, layers=[lay_lame(20 + k, shine=1.0 - k % 2)])
    for k in range(2):
        st["breast%d" % k] = ox(40 + k, layers=[lay_lame(40 + k, inset=0.055, rim=0.057, dark=0.45, shine=1.0 - k % 2)])
        st["should%d" % k] = ox(44 + k, layers=[lay_lame(44 + k, inset=0.055, rim=0.057, dark=0.45, shine=1.0 - k % 2)])
    st["crin"] = ox(48, layers=[lay_lame(48, inset=0.055, rim=0.050, dark=0.45, step=0.15, shine=0.0)])
    st["front"] = ox(50, layers=[lay_lame(50, inset=0.055, rim=0.042, top=True, dark=0.1, step=0.15), lay_ridge()])
    st["cuff"] = ox(52, "#481512", [lay_cuff()], 0.8)
    st["knee"] = leather("#50321F", 53, layers=[lay_grain(k=0.2, col=RUB), lay_roll()], stitch=False, rub=0.4, rub_col="#8F6748")
    st["belt"] = leather(BROWN, 54, layers=[L.lay_stitches((0.022,), ends=False, col="#A88A62", seed=8)], stitch=False, rub=0.55, rub_col=RUB)
    st["safety"] = leather("#4E3524", 55, layers=[L.lay_stitches((0.026,), ends=False, col="#D0B080", seed=8), B.lay_holes()], stitch=False, rub=0.5, rub_col="#A87C56")
    st["badge"] = dict(kind="cloth", col="#4B1512", weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_badge()])
    st["blanket"] = dict(kind="cloth", col=WOOL, weave=0.05, weave_period=0.026, mottle=0.04, fold_amount=0.0, edge_light=0.0, layers=[lay_wool()])
    st["rollend"] = dict(kind="cloth", col=WOOL, weave=0.0, mottle=0.08, fold_amount=0.0, edge_light=0.0, layers=[lay_spiral()])
    st["case"] = ox(56, "#481512", [lay_case()], 1.0)
    st["ring"] = metal(57, "#B07F38")
    st["shaft"] = dict(kind="cloth", col="#7A5434", weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[lay_wood()])
    st["head"] = metal(58, "#8D949B", [lay_head()], dents=0, wear=6, sheen=None)
    st["bag"] = leather("#5A3A26", 59, layers=[lay_grain(k=0.2, col=RUB), lay_worn(9, 1.0, "#A87C56")], stitch=False, rub=0.4, rub_col="#A87C56")
    st["bagflap"] = leather("#6B442C", 60, layers=[lay_grain(k=0.2, col=RUB), lay_worn(11, 0.8, "#B48A62"), L.lay_stitches((0.09,), col=THREAD, seed=3), lay_edge("#C89A6C", w=0.035)], stitch=False, rub=0.4, rub_col="#A87C56")
    return st


def lay_nails(step=0.085):
    """Brass nails under the roll of a bow, one long seam below them."""
    def f(cv):
        d = cv.H - cv.sv if cv.V[0, 0] > cv.V[-1, 0] else cv.sv
        rivets(cv, d, cv.su, 0.095, step, 0.024)
        g = np.exp(-((d - 0.165) / 0.009) ** 2)
        on = np.modf(cv.su / 0.055 + 100)[0]
        cv.mul(1 - 0.4 * g)
        cv.img = L.mix(cv.img, THREAD, g * ((on > 0.2) & (on < 0.8)) * 0.85)
        cv.mul(1 - 0.45 * smooth(0.45, 0.95, d / cv.H))
    return f


def lay_ridge():
    """A low ridge down the middle of the half-chamfron, stitched along both sides."""
    def f(cv):
        d = np.abs(cv.su)
        k = smooth(0.075, 0.055, d) * smooth(0.13, 0.17, cv.sv) * smooth(0.13, 0.17, cv.H - cv.sv)
        cv.mul(1 + 0.25 * k - 0.5 * np.exp(-((d - 0.08) / 0.010) ** 2) * (cv.sv > 0.14) * (cv.H - cv.sv > 0.14))
        cv.img = L.mix(cv.img, OX_RUB, k * np.exp(-(d / 0.025) ** 2) * 0.6)
        cv.hgt = cv.hgt + 1.0 * k
    return f


def lay_cuff():
    """A shin guard: two straps round it, bronze edge at both ends. (V from the ankle up.)"""
    def f(cv):
        n = noise(cv, 0.05, 3)
        for v, w in ((0.36, 0.055), (0.68, 0.055)):
            d = np.abs(cv.V - v)
            k = smooth(w * 1.05, w * 0.9, d)
            cv.mul(1 - 0.6 * np.exp(-((d - w * 1.2) / 0.02) ** 2))
            cv.img = L.mix(cv.img, BROWN_L, k * 0.95)
            cv.img = L.mix(cv.img, "#A87C56", k * np.exp(-(d / (w * 0.5)) ** 2) * np.clip(0.2 + 0.5 * n, 0, 0.5))
            cv.hgt = cv.hgt + 0.9 * k
            b = np.maximum(np.abs(np.modf(cv.U * 2 + 0.25)[0] - 0.5) * cv.W / 2 / 0.050, d / (w * 1.3))
            q = smooth(1.0, 0.92, b) * smooth(0.48, 0.56, b)
            bronze_at(cv, q, np.zeros_like(b), 5)
        for v0, s in ((0.06, 1), (0.95, -1)):
            d = np.abs(cv.V - v0)
            bronze_at(cv, smooth(0.075, 0.068, d), np.clip(d / 0.07, 0, 1), 6)
    return f


def lay_roll():
    """A stuffed roll: a seam along it, puckers beside the seam."""
    def f(cv):
        u = np.abs(np.modf(cv.U + 0.25)[0] - 0.5) * cv.W
        p = 0.5 * np.sin(cv.sv * 2 * math.pi / 0.075) * np.exp(-(u / 0.045) ** 2)
        cv.mul((1 + 0.22 * p) * (1 - 0.6 * np.exp(-(u / 0.012) ** 2)))
        cv.hgt = cv.hgt + 0.6 * p - np.exp(-(u / 0.012) ** 2)
    return f


def lay_case():
    """The quiver: laced up one side, a stamped claw, scuffed at the foot."""
    def f(cv):
        cv.img = L.mix(cv.img, "#8F6748", smooth(0.20, 0.0, cv.V) * 0.5)
        for u0 in (0.25, 0.75):
            d = (cv.U - u0) * cv.W
            z = np.abs(np.modf(cv.sv / 0.11 + 20)[0] - 0.5) * 2 * 0.075 - 0.0375
            for s in (-1, 1):
                k = np.exp(-((d - s * z) / 0.010) ** 2) * smooth(0.05, 0.10, cv.V) * smooth(0.98, 0.93, cv.V)
                cv.mul(1 - 0.3 * k)
                cv.img = L.mix(cv.img, THREAD, k * 0.85)
                cv.hgt = cv.hgt + 0.8 * k
    return f


# ---------------------------------------------------------------------------------------------------------- the set
class RiderDrake(StormDrake):
    FIRM = ("roll", "quiv", "lance", "bag", "badge", "belt", "safety", "cheek")
    CANTLE = 0.56, 5
    POMMEL = 0.18

    # ------------------------------------------------------------------------------------------------ small parts
    def strap(self, name, p, n, half, style, bind, part, share=None, thick=0.028, sides="lr", dens=1.2):
        """A strap along the points p with its face toward n."""
        p, n = np.asarray(p, float), unit(np.broadcast_to(np.asarray(n, float), np.shape(p)))
        d = unit(np.gradient(p, axis=0))
        x = unit(np.cross(d, n))
        n = np.cross(x, d)
        rows = np.stack([p - x * half, p + x * half], 1)
        return self.st.plate(name, rows, "hide", style, bind, part, np.stack([n, n], 1), thick=thick, sides=sides, uv="norm", share=share or name, dens=dens)

    def bow(self, name, base, top, out, half, far):
        """The bows are leather over wood."""
        st, b = self.st, self.b_saddle
        m = base * 0.45 + top * 0.55
        st.grid(name, np.stack([base + out * half, m + out * (half + 0.025), top + out * half]), "hide", name, b, "Siodlo", inside=V(0, 3.6, -far), dens=1.4)
        st.grid(name + "_in", np.stack([base - out * half, m - out * (half + 0.01), top - out * half]), "hide", "padded", b, "Siodlo", inside=V(0, 3.6, far), dens=0.8)
        st.tube(name + "_rim", np.concatenate([base[:1], top, base[-1:]]), half + 0.030, "hide", "bowrim", b, "Siodlo", sides=6)

    # ------------------------------------------------------------------------------------------------ the tail guard
    # (from s, to s in the middle, half its width in studs at the root, at the free edge, how far its ends run forward)
    # (the rim of the second ends before s 0.95: from there to 1.25 Wladca Nocy's cape lies on the hide and only smooth leather has room)
    LAMES = (-0.12, 0.51, 1.50, 1.53, 0.08), (0.30, 0.92, 1.38, 1.42, 0.10), (0.68, 1.50, 1.02, 1.10, 0.16), (1.28, 2.02, 0.60, 0.68, 0.12), \
            (1.82, 2.50, 0.50, 0.62, 0.12), (2.28, 2.96, 0.40, 0.51, 0.10), (2.74, 3.52, 0.31, 0.38, 0.08)

    def guard(self):
        """Seven lames, each over the one behind it; the bronze stands proud of the leather, their corners stand off the tail."""
        st = self.st
        b = self.b_bank = L.surface_bind(st, self.back | self.croup_skin, 120)
        tongues = 3 if self.variant.endswith("b") else 0
        for k, (s0, s1, w0, w1, ends) in enumerate(self.LAMES):
            q = np.linspace(-1, 1, 27 if k < 3 else 17)
            q = (np.sign(q) * np.abs(q) ** 0.9)[None]
            ln = s1 - s0
            f = np.array([0, 0.055, 0.090, 0.22, ln * 0.62, ln])[:, None]  # studs from the free edge
            aq = np.abs(q)
            edge = s1 - ends * aq ** 1.6 + 0.075 * np.clip(1 - aq / 0.20, 0, 1) - 0.10 * smooth(0.86, 1.0, aq) - 0.03
            if tongues:
                x = np.modf((q + 1) / 2 * tongues - 1e-6)[0] - 0.5
                edge = s1 - ends * aq ** 1.6 - 0.16 * (np.abs(x) * 2) ** 3
            s = edge - f * (1 - 0.35 * ends / ln * aq ** 1.6)
            v = f / ln
            x = q * (w1 + (w0 - w1) * v)
            most = self.girth_at(np.clip(s, 0, None)) * np.radians(np.interp(s, (0.9, 1.35, 1.7, 2.3), (150, 96, 78, 84)))  # (further round, the rays leave the tail and find the thigh)
            x = np.clip(x, -most, most)
            tail = smooth(2.1, 2.5, s1)
            off = 0.120 - 0.090 * v ** 0.8 - 0.030 * smooth(0.45, 0.62, v) + np.array([0.012, 0.024, -0.004, 0.006, 0.016, 0.0])[:, None]
            off = off + (0.05 + 0.03 * tail) * smooth(0.6, 1.0, aq) * (1 - v) ** 2 * tail + 0.018 * np.clip(1 - aq / 0.10, 0, 1) * (1 - v)
            off = off * (1 - (0.90 if k == 2 else 0.45) * self.under_cape(s, x))
            c = np.clip(s, 0, None)
            a = np.degrees(x / self.girth_at(c))
            off = off - self.low(c, a) * smooth(75, 40, np.abs(a)) * smooth(-0.05, 0.1, s)
            P0, N = self.back_at(s, x, off)
            st.plate(f"tlame{k}", P0, "hide", f"lame{k}", b, "Folgi", N, thick=0.075, sides="blr", uv="norm", dens=1.35)

    # ------------------------------------------------------------------------------------------------ behind the saddle
    ROLL = 0.915, 3.80, 0.125, 0.205, 0.86  # its middle (z, y), half its depth and height, half its length

    def blanket(self):
        """The campaign blanket, rolled and strapped flat against the saddle back: as deep as every cape allows."""
        st, b = self.st, self.b_saddle
        z0, y0, rz, ry, ln = self.ROLL
        at = lambda x: V(x, y0 - 0.17 * (x / ln) ** 2, z0 - 0.14 * (x / ln) ** 2)  # noqa: E731
        t = np.linspace(-1, 1, 15)
        a = np.linspace(0, 2 * math.pi, 15)[:-1]

        def ring(x, k):
            return [at(x) + V(-0.10 * math.sin(g) * x, math.sin(g) * ry * k, math.cos(g) * rz * k) for g in a]
        pinch = lambda x: 1 - 0.10 * math.exp(-((abs(x) - 0.46) / 0.075) ** 2) + 0.03 * math.sin(9 * x + 1)  # noqa: E731
        rows = np.array([ring(x * ln, pinch(x * ln)) for x in t])
        p = st.grid("roll", rows, "wool", "blanket", b, "Koc", closed=True, uv="norm", inside=at(0), dens=1.1)
        p.tube_path = [L.vec(at(x * ln)) for x in t]
        p.soft = True
        for sd in (-1, 1):
            e = [at(sd * ln * h) for h in (0.99, 1.02, 0.985)]
            rows = np.array([[c + (q - at(sd * ln)) * k for q in ring(sd * ln, 1)] for c, k in zip(e, (1.0, 0.85, 0.12))])
            st.grid(f"rollend{sd}", rows, "wool", "rollend", b, "Koc", closed=True, uv="norm", share="rollend", inside=at(0), caps=(None, e[2]), dens=1.6)
            x = sd * 0.46
            c = np.array(ring(x, pinch(x)))
            m = at(x)
            rows = np.array([[m + (q - m) * h + V(dx, 0, 0) for q in c] for dx, h in ((-0.052, 0.96), (-0.050, 1.09), (0.050, 1.09), (0.052, 0.96))])
            st.grid(f"rollstrap{sd}", rows, "hide", "belt", b, "Koc", closed=True, uv="norm", share="rollstrap", inside=m, dens=1.0)
            n = unit(V(0, 0.75, 0.65))
            self.buckle(f"rollb{sd}", m + V(0, 0.75 * ry * 1.06, 0.65 * rz * 1.12), n, V(0, 0.65, -0.75), 0.17, b, "Koc")

    def crest(self):
        """The badge of the order on the saddle back, over the blanket; the two safety straps from its corners to the flaps."""
        st, b = self.st, self.b_saddle
        top = self.cantle_top[5]
        n = unit(V(0, -0.09, 1.0))
        self.disc("badgeback", V(0, top[1] - 0.20, top[2] + 0.030), n, 0.165, "badge", b, "Siodlo", dome=0.02, th=0.03, dens=1.6)
        st.pieces[-1].share = "badge"
        for sd in (-1, 1):
            i = 9 if sd > 0 else 1
            a = self.cantle_top[i] + V(sd * 0.055, -0.03, 0.0)
            z, g = np.array([0.54, 0.47, 0.40, 0.34, 0.29]), np.array([36, 42, 47, 51, 55])  # (down to just over the stamp)
            p, nn = self.br(z, g * sd, np.array([0.13, 0.11, 0.095, 0.09, 0.085]))
            p, nn = np.concatenate([[a + V(sd * 0.03, 0.05, 0)], p]), np.concatenate([[V(sd, 0.35, 0.1)], nn])
            self.strap(f"safety{sd}", p, nn, 0.048, "safety", b, "Paski", share="safety", sides="lrtb", dens=1.5)
            self.buckle(f"safetyb{sd}", p[3] + nn[3] * 0.012, nn[3], p[2] - p[4], 0.165, b, "Paski")

    def knees(self):
        """The knee rolls: stuffed leather along the front of each flap, for a rider who hangs on in a dive."""
        for sd in (-1, 1):
            a = np.linspace(38, 66, 7)
            p, n = self.br(-0.80 + 0.02 * np.sin(np.linspace(0, math.pi, 7)), a * sd, 0.085)
            r = [0.035, 0.066, 0.080, 0.085, 0.082, 0.066, 0.032]
            d = unit(np.gradient(p, axis=0))
            x = np.cross(d, n)
            t = np.linspace(0, 2 * math.pi, 9)[:-1]
            rows = np.array([[p[i] + (n[i] * math.sin(g) + x[i] * math.cos(g)) * r[i] for g in t] for i in range(7)])
            q = self.st.grid(f"kneeroll{sd}", rows, "hide", "knee", self.b_flap, "Siodlo", closed=True, uv="norm", share="knee", inside=p[3], caps=(p[0], p[-1]), dens=1.1)
            q.tube_path = [L.vec(k) for k in p]
            q.soft = True

    # ------------------------------------------------------------------------------------------------ the flanks
    QUIVER = V(1.24, 2.32, 0.30), V(0.50, 0.65, 0.57), 1.02  # its foot, the way it points, its length

    def quiver(self):
        """Three short dragon lances in a case low on the right flank, their heads out past the haunch, under the hem of every cape."""
        st = self.st
        o, ax, ln = self.QUIVER
        ax = unit(ax)
        b = L.point_bind(st, V(CX, 3.4, 1.1), self.back, 60)
        self.lathe("quiver", o, ax, ((0.0, 0.125), (0.10, 0.150), (0.5 * ln, 0.165), (ln, 0.185), (ln + 0.005, 0.13), (ln - 0.12, 0.12)), "hide", "case", b, "Lance", sides=12, dens=1.1)
        self.lathe("quivfoot", o, ax, ((-0.07, 0.07), (-0.04, 0.135), (0.09, 0.165), (0.10, 0.14)), "goldp", "ring", b, "Lance", sides=10, caps=(True, False))
        self.lathe("quivring", o, ax, ((ln - 0.10, 0.17), (ln - 0.09, 0.207), (ln + 0.015, 0.212), (ln + 0.02, 0.15)), "goldp", "ring", b, "Lance", sides=10, share="ring")
        u = unit(np.cross(ax, V(0, 0, 1)))
        w = np.cross(ax, u)
        out = u if u[0] > 0 else -u
        w = w if w[1] > 0 else -w
        for i, (a, h, sp, up, n) in enumerate(((-0.065, -0.045, -0.13, 0.02, 0.50), (0.080, 0.0, 0.11, -0.06, 0.62), (-0.02, 0.080, -0.01, 0.12, 0.78))):
            p = o + ax * (ln - 0.10) + out * a + w * h
            d = unit(ax + out * sp + w * up)
            e = p + d * (n - 0.02)
            st.tube(f"lance{i}", [p, e], 0.040, "wood", "shaft", b, "Lance", sides=5, share="shaft", cap=False)
            self.lathe(f"lancebind{i}", e, d, ((-0.10, 0.038), (-0.09, 0.058), (0.02, 0.052), (0.06, 0.036)), "goldp", "ring", b, "Lance", sides=6, share="bind")
            x = unit(np.cross(d, V(0.35, 1, 0.55)))  # (their broad sides look up and back, at the player)
            y = np.cross(x, d)
            rows = np.array([[e + d * k + x * wd, e + d * k + y * th, e + d * k - x * wd, e + d * k - y * th] for k, wd, th in ((0.03, 0.036, 0.034), (0.20, 0.200, 0.065), (0.42, 0.150, 0.055))])
            st.grid(f"lancehead{i}", rows, "goldp", "head", b, "Lance", closed=True, uv="norm", share="head", inside=e + d * 0.2, caps=(None, e + d * 0.90), dens=1.8).flat = True
        for k, h in enumerate((0.20, 0.52)):
            c = o + ax * h
            top = self.back_at(0.02 + 0.52 * k, 1.12, 0.045)[0]
            m = c + unit(V(1, 0.25, 0)) * 0.195
            r = 0.175 + 0.01 * k
            g = np.linspace(0, 2 * math.pi, 11)[:-1]
            ring = lambda q, z: [c + ax * z + (u * math.cos(t) + np.cross(ax, u) * math.sin(t)) * q for t in g]  # noqa: B023,E731
            st.grid(f"quivstrap{k}", np.array([ring(r * 0.9, -0.052), ring(r, -0.05), ring(r, 0.05), ring(r * 0.9, 0.052)]), "hide", "belt", b, "Lance", closed=True, uv="norm", share="rollstrap", inside=c)
            t = np.linspace(0, 1, 4)[:, None]
            mid = V(top[0] + 0.08, c[1] + 0.26, (c[2] + top[2]) / 2)
            p = (1 - t) ** 2 * top + 2 * t * (1 - t) * mid + t ** 2 * (c + V(0.02, 0.165, 0))
            self.strap(f"quivhang{k}", p, V(1, 0.4, 0), 0.050, "belt", b, "Lance", share="hang", sides="lr")
            self.buckle(f"quivbuck{k}", m, m - c, ax, 0.17, b, "Lance")

    BAG = V(-1.27, 2.78, 0.74), 0.30, 0.30, 0.125  # its middle, half its width along the drake, half its height, half its depth

    def saddlebag(self):
        """The other flank: a bag for a week in the saddle, its flap buckled down."""
        st = self.st
        c, w, h, d = self.BAG
        b = L.point_bind(st, V(CX, 3.4, 0.9), self.back, 60)
        g = np.linspace(0, 2 * math.pi, 13)[:-1]
        sq = lambda v: np.sign(v) * np.abs(v) ** 0.62  # noqa: E731
        ring = lambda y, k, e: [c + V(-sq(math.sin(t)) * d * e + (0.06 * (1 - y / h) if y < h else 0) * 0, y, sq(math.cos(t)) * w * k) for t in g]  # noqa: E731
        rows = np.array([ring(-h, 0.72, 0.60), ring(-h * 0.80, 0.95, 1.05), ring(-h * 0.2, 1.02, 1.18), ring(h * 0.6, 0.96, 0.95), ring(h, 0.86, 0.65)])
        p = st.grid("bag", rows, "hide", "bag", b, "Sakwa", closed=True, uv="norm", inside=c, caps=(c - V(0, h * 1.02, 0), c + V(0, h * 1.05, 0)), dens=1.0)
        p.soft = True
        q = np.linspace(-1, 1, 6)[None]
        f = np.array([[-0.75, h + 0.02], [0.35, h + 0.050], [1.02, h * 0.62], [1.27, h * 0.1], [1.26, -h * 0.40]])
        y = f[:, 1:] + np.array([0, 0, 0, 0, 1])[:, None] * 0.13 * np.abs(q) ** 2.5
        rows = np.stack([c[0] - np.broadcast_to(f[:, :1] * d + 0.015, y.shape), c[1] + y, c[2] + np.broadcast_to(q * w * 0.99, y.shape)], -1)
        n = L.grid_normals(rows, V(-1, 0.6, 0))
        st.plate("bagflap", rows[::-1], "hide", "bagflap", b, "Sakwa", n[::-1], thick=0.035, uv="norm", dens=1.2)
        for k, z in enumerate((-0.15, 0.15)):
            p = np.stack([rows[1:, 2 if k == 0 else 3, 0] - 0.006, rows[1:, 2, 1], np.full(4, c[2] + z)], -1)
            p[-1, 1] -= 0.13
            self.strap(f"bagstrap{k}", p, n[1:, 2], 0.036, "belt", b, "Sakwa", share="bagstrap", thick=0.02, sides="lrb")
            self.buckle(f"bagbuck{k}", p[-2] + V(0.012, -0.05, 0), V(-1, 0, 0), V(0, 1, 0), 0.125, b, "Sakwa")
            top = self.back_at(0.02 + 0.30 * k, -1.06, 0.045)[0]
            e = c + V(0, h, z * 0.9)
            self.strap(f"baghang{k}", np.array([top, (top + e) / 2 + V(-0.05, 0.05, 0), e]), V(-1, 0.5, 0), 0.045, "belt", b, "Sakwa", share="hang")

    # ------------------------------------------------------------------------------------------------ breast, shoulders, head, legs
    def breast(self):
        """Two lames over the breast under a broad strap from the pommel; the badge in the middle holds them."""
        st = self.st
        for k, (y1, y0, wide, off) in enumerate(((3.02, 2.30, 48, 0.080), (3.46, 2.74, 70, 0.115))):
            q = np.linspace(-1, 1, 17)[None]
            f = np.array([0, 0.085, 0.12, 0.40, 1.0])[:, None]
            aq = np.abs(q)
            edge = y0 - 0.07 * np.clip(1 - aq / 0.2, 0, 1) + 0.24 * aq ** 2 + 0.08 * smooth(0.86, 1, aq)
            ln = y1 + 0.12 * q ** 2 - edge
            y = edge + np.where(f < 0.2, f, f * ln)
            P0, N = self.ch(y, q * wide, off + 0.055 * (1 - f) + np.array([0.01, 0.022, -0.004, 0.012, 0])[:, None])
            st.plate(f"chest{k}", P0, "hide", "breast%d" % k, self.b_chest, "Napiersnik", N, thick=0.06, sides="tblr", uv="norm", dens=1.2)
        p, n = self.ch(3.13, 0.0, 0.115)
        self.disc("badge", p, unit(n + V(0, 0.15, 0)), 0.245, "badge", L.point_bind(st, p, self.chest_skin, 60), "Napiersnik", dome=0.035, th=0.05, dens=1.3)
        st.pieces[-1].share = "badge"

    def shoulders(self):
        """Two lames a shoulder, clear of the boots; half with the leg, half with the body."""
        st = self.st
        q = np.linspace(-1, 1, 11)[None]
        for sd in (-1, 1):
            for k, (y1, y0, z0, z1) in enumerate(((3.42, 2.74, -1.98, -1.12), (2.92, 2.26, -1.90, -1.16))):
                f = np.array([0, 0.085, 0.12, 0.45, 1.0])[:, None]
                aq = np.abs(q)
                edge = y0 - 0.06 * np.clip(1 - aq / 0.22, 0, 1) + 0.13 * aq ** 2 + 0.05 * smooth(0.84, 1, aq)
                y = edge + np.where(f < 0.2, f, f * (y1 - 0.10 * q ** 2 - edge))
                z = (z0 + z1) / 2 + q * (z1 - z0) / 2 * (0.96 + 0.04 * f)
                P0, N = self.sh(sd, y, z, 0.105 - 0.060 * f - 0.030 * k + np.array([0.01, 0.022, -0.004, 0.012, 0])[:, None])
                leg, body = self.rigid(P0[2, 5], self.shoulder_skin, 80), self.b_chest(P0[4, 3:8]).mean(0)
                mix = 0.55 - 0.15 * k

                def b(pos, leg=leg, body=body, mix=mix):
                    return leg(pos) * (1 - mix) + body * mix
                st.plate(f"lame{k}{sd}", P0[:, ::-sd], "hide", "should%d" % k, b, "Naramienniki", N[:, ::-sd], thick=0.055, sides="tblr", uv="norm", share="should%d" % k, dens=1.2)

    def chamfron(self):
        """A half-chamfron of leather from between the horns to the middle of the face, on a bridle: cheek straps to the bit, a noseband."""
        st, b = self.st, self.b_head
        q = np.linspace(-1, 1, 9)[None]
        aq = np.abs(q)
        lo, hi = 0.66 - 0.20 * aq ** 1.5, 0.06 + 0.05 * aq ** 2
        f = np.array([0, 0.10, 0.14, 0.5, 0.86, 0.90, 1.0])[:, None]
        s = lo + (hi - lo) * f
        wide = np.interp(s, (0.06, 0.2, 0.34, 0.5, 0.66), (34, 50, 52, 36, 24))
        P0, N = self.fc(s, q * wide, 0.085 + 0.035 * (1 - aq ** 2) + np.array([0.0, 0.014, 0, 0.012, 0, 0.014, 0])[:, None])
        st.plate("front", P0, "hide", "front", b, "Naczolek", N, thick=0.055, uv="norm", dens=1.7)
        head = L.BVHTree.FromPolygons([L.Vector(k) for k in st.m.pos.tolist()], L.face_mask(st.m, self.main).tolist())
        y1, z1 = self.REIN["bit"]
        for sd in (-1, 1):
            a, na = self.fc(0.20, 50 * sd, 0.05)
            p, nn = [a], [na]
            for t, back in ((0.25, 0.10), (0.50, 0.15), (0.75, 0.10), (0.95, 0.0)):  # (it passes behind the eye)
                y, z = a[1] + (y1 - a[1]) * t, a[2] + (z1 - a[2]) * t + back
                hit = head.ray_cast(L.Vector((self.HEAD + sd * 1.2, y, z)), L.Vector((-sd, 0, 0)))
                n = unit(np.array(hit[1]) + V(sd * 0.6, 0, 0))
                p.append(np.array(hit[0]) + n * 0.040)
                nn.append(n)
            self.strap(f"cheek{sd}", p, nn, 0.045, "belt", b, "Naczolek", share="cheek", sides="lr", dens=1.3)
            self.buckle(f"cheekb{sd}", p[3] + nn[3] * 0.012, nn[3], p[2] - p[4], 0.135, b, "Naczolek")
        t = np.linspace(-78, 78, 11)
        p, n = self.fc(np.full(11, 0.80), t, 0.040)
        ends = []
        for sd in (-1, 1):  # (its ends run back to the rings of the bit)
            for k in (0.5, 0.95):
                a = p[0] if sd * p[0][0] > sd * p[-1][0] else p[-1]
                hit = head.ray_cast(L.Vector((self.HEAD + sd * 1.2, a[1] + (y1 - a[1]) * k, a[2] + (z1 - a[2]) * k)), L.Vector((-sd, 0, 0)))
                q, m = np.array(hit[0]), unit(np.array(hit[1]) + V(sd * 0.6, 0, 0))
                if (q[0] - self.HEAD) * sd < 0.2:  # (through the open mouth to the other cheek)
                    q, m = V(self.HEAD + sd * 0.30, q[1], q[2]), V(sd, 0, 0)
                ends.append((q + m * 0.035, m))
        lo, hi = (ends[:2], ends[2:]) if p[0][0] < p[-1][0] else (ends[2:], ends[:2])
        p = np.concatenate([[lo[1][0], lo[0][0]], p, [hi[0][0], hi[1][0]]])
        n = np.concatenate([[lo[1][1], lo[0][1]], n, [hi[0][1], hi[1][1]]])
        self.strap("cheeknose", p, n, 0.045, "belt", b, "Naczolek", sides="lr", dens=1.0)

    def greaves(self):
        """A buckled leather guard on each shin."""
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                u = np.linspace(0, 1, 13)[:-1]
                rows = np.array([sh.at(h, u, o) for h, o in ((0.20, 0.0), (0.21, 0.070), (0.34, 0.062), (0.60, 0.058), (0.78, 0.070), (0.79, 0.0))])
                c = rows.reshape(-1, 3).mean(0)
                self.st.grid(f"greave{sd}{front}", rows, "hide", "cuff", self.rigid(c + V(0, 0, 0.12), skin, 60), "Nagolenniki", closed=True, uv="norm", share="cuff", inside=c, dens=0.9)

    CRINET = (0.70, 0.42, 0.34), (0.50, 0.25, 0.42), (0.33, 0.09, 0.46)  # (from s, to s, half its width) up the neck

    def crinet(self):
        """Three small lames where the neck meets the saddle: the tail guard once more, under the rider's hands."""
        for k, (s0, s1, w) in enumerate(self.CRINET):
            q = np.linspace(-1, 1, 11)[None]
            aq = np.abs(q)
            f = np.array([0, 0.045, 0.065, 0.13, 1.0])[:, None]
            edge = s1 - 0.035 * np.clip(1 - aq / 0.22, 0, 1) + 0.09 * aq ** 1.7 + 0.03 * smooth(0.84, 1, aq)
            s = np.where(f < 0.2, edge + f, s0 + 0.05 * q ** 2)
            P0, N = self.nape_at(s, q * w * (1 - 0.06 * (f > 0.5)), np.array([0.11, 0.125, 0.10, 0.10, 0.095 if k == 0 else 0.03])[:, None])
            self.st.plate(f"crin{k}", P0, "hide", "crin", self.b_neck, "Kark", N, thick=0.055, sides="blr", uv="norm", share="crin", dens=1.2)

    def layered(self, baked, gap=0.034, most=0.09):
        """After the fit every lame lies clear over the one behind it: what is hidden under its neighbour goes down, then the free edge of the
        upper one comes up if it must."""
        me = baked.ob.data
        me.calc_loop_triangles()
        tri = np.array([tuple(q.vertices) for q in me.loop_triangles])
        names = np.array([p.name for p in self.st.pieces])[baked.piece]
        own = [np.nonzero(names == f"tlame{k}")[0] for k in range(len(self.LAMES))]
        way, _, _ = self.spine_way

        def out(p):
            return unit(p - way[np.linalg.norm(p[:, None] - way[None], axis=2).argmin(1)])

        def over(p, n, k):  # how far lame k stands over the points p
            bv = L.BVHTree.FromPolygons([L.Vector(q) for q in baked.rest.tolist()], tri[names[tri[:, 0]] == f"tlame{k}"].tolist())
            h = np.full(len(p), np.nan)
            for i, (a, b) in enumerate(zip(p, n)):
                hit = bv.ray_cast(L.Vector((a + b * 0.3).tolist()), L.Vector((-b).tolist()), 0.45)
                if hit[0] is not None:
                    h[i] = 0.3 - hit[3]
            return h
        for k in range(len(own) - 1):
            i = own[k + 1]
            n = out(baked.rest[i])
            d = np.clip(np.nan_to_num(gap - over(baked.rest[i], n, k)), 0, most) * ~baked.turned[i]
            baked.rest[i] -= n * d[:, None]
        for k in range(len(own) - 2, -1, -1):
            i = own[k]
            n = out(baked.rest[i])
            # (the highest of the neighbour round each point: its rows run askew to the rim and came up through it between two points)
            p, near = baked.rest[i], [V(x, -0.7 * z, z) for x in (-0.05, 0, 0.05) for z in (-0.03, 0, 0.03)]
            h = np.max([np.nan_to_num(over(p + o, n, k + 1) + 0.012) for o in near], 0)
            h = np.array([(h * np.exp(-(np.linalg.norm(p - q, axis=1) / 0.09) ** 4)).max() for q in p])
            baked.rest[i] += n * (np.clip(h, 0, 0.045) * ~baked.turned[i])[:, None]  # (its turned-in edge stays down and closes the gap)
        L.set_points(baked.ob, baked.rest)

    def fitted(self, baked, frames):
        super().fitted(baked, frames)
        self.layered(baked)
        cl = L.Clash(self.st.m, baked, self.coat)  # a spike of the back that comes up between two rows of a lame
        keep = np.array([p.name.startswith(("tlame",)) for p in self.st.pieces])[baked.piece[cl.tri[:, 0]]]
        cl.tri, cl.part, cl.edge = cl.tri[keep], cl.part[keep], cl.edge[keep]
        L.settle(cl, [f for _, f in frames], rounds=4, rigid=("-",), gap=0.022, most=0.07)
        self.layered(baked)

    def signature(self):
        self.guard()
        self.crinet()
        self.breast()
        self.shoulders()
        self.chamfron()
        self.greaves()
        self.quiver()
        self.saddlebag()

    def saddle(self):
        super().saddle()  # (calls `crest`)
        self.blanket()
        self.knees()

    # ------------------------------------------------------------------------------------------------ maps
    def finish(self, paths):
        """Bronze and steel are metal wherever they lie; where the leather is rubbed it is smoother, so the light breaks up on it."""
        from PIL import Image
        sty, m, done = styles(), {k: np.zeros((L.ATLAS, L.ATLAS), np.float32) for k in ("gold", "rub")}, set()
        for k, p in enumerate(self.st.pieces):
            if p.kind != "grid" or p.rect in done:
                continue
            done.add(p.rect)
            x, y, w, h = [int(q) for q in p.rect]
            cv = P.Canvas(w, h, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None, row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
            P.paint_piece(cv, sty[p.style], p.fold, p.row_v)
            for key in m:
                if key in cv.__dict__:
                    y0, x0 = max(0, y - 3), max(0, x - 3)
                    a = np.pad(cv.__dict__[key], 3, mode="edge")[y0 - y + 3:, x0 - x + 3:]
                    s = m[key][y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                    s[:] = a[:s.shape[0], :s.shape[1]]
        im = np.asarray(Image.open(paths[0]).convert("RGB"), np.float32).copy()
        for p in self.st.pieces:  # the painter of metals lights every edge in gold: the lance heads are steel to the tip
            if p.kind == "grid" and p.style == "head":
                x, y, w, h = [int(q) for q in p.rect]
                a = im[max(0, y - 3):y + h + 3, max(0, x - 3):x + w + 3]
                a[:] = a.mean(-1, keepdims=True) * np.array([0.97, 1.0, 1.03])
        Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), "RGB").save(paths[0])
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        lum = np.asarray(Image.open(paths[0]).convert("L"), np.float32)[..., None] / 255
        put = lambda a, k, rough, met: a * (1 - k) + np.concatenate([0 * k, rough + 0 * k, met + 0 * k], -1) * k  # noqa: E731
        mr[..., 1] -= 0.22 * m["rub"]
        mr = put(mr, m["gold"][..., None], 0.50 - 0.16 * smooth(0.25, 0.75, lum), 0.80)
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])


NOT_WORN = ("Strzemiona", "Naczolek", "Nagolenniki", "Wodze", "Koc", "Lance", "Sakwa", "Paski", "Kark")
GAPS = tuple((f"{lab}", y, p, t, o) for lab, y, p, t, o in (("bok", 90, 4, (0, 2.8, -0.5), 2.6), ("drugi bok", 270, 4, (0, 2.8, -0.5), 2.6), ("kolczan", 70, 10, (1.2, 2.7, 0.8), 2.8), ("folgi z tylu", 160, 35, (0, 2.9, 1.5), 4.2)))
CLOSE = [("folgi na zadzie i ogonie", 172, 40, (0, 2.8, 1.7), 3.8), ("oparcie siodla i koc", 158, 22, (0, 3.9, 0.7), 2.3), ("lance na boku", 118, 16, (1.4, 2.8, 1.2), 2.7), ("sakwa", 250, 14, (-1.1, 2.9, 0.7), 2.2),
         ("naczolek i oglowie", 38, 16, (-0.05, 4.85, -2.5), 2.0), ("piers i odznaka", 14, 4, (0, 2.95, -1.9), 2.4), ("siodlo i strzemie", 90, 14, (0.6, 3.2, -0.1), 2.6), ("naramiennik", 70, 8, (0.9, 2.9, -1.4), 2.2)]
QUICK = ((90, 5, (0, 3.2, 0.3), 7.4, None), (150, 28, (0, 3.0, 1.0), 5.0, None), (180, 38, (0, 2.9, 1.5), 4.8, None), (35, 12, (0, 3.4, -0.6), 6.4, None), (235, 22, (0, 3.2, 0.6), 5.0, None),
         (180, 35, (0, 3.2, 1.0), 6.0, "tropiciel"), (180, 35, (0, 3.2, 1.0), 6.0, "wladca_nocy"), (150, 28, (0, 3.4, 0.6), 6.4, "straznik_lasu"), (150, 24, (0, 3.4, 0.6), 7.0, "zelazny_lord"))
CFG = dict(gaps=GAPS, quick=QUICK, close=CLOSE, not_worn=NOT_WORN, beside="przy kocu i lancach")

if __name__ == "__main__":
    B.run(RiderDrake, styles, "gear_mountskin_drake_rider", "Rząd Smoczego Jeźdźca", "art/mounts/gear/gear_mountskin_drake_rider.glb", "v3", **CFG)
