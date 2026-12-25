"""Kupiecki juk (postac.kon_podroz, mountskin_dapple): the horse of a travelling merchant with his whole camp on its back.
Signature: a tent of oiled canvas rolled up and slung over the croup like a yoke, its ends past the horse's flanks, a copper pot
hung from one, a lantern from the other. A woven travel blanket in broad stripes instead of armour: it hides the horse's old
stirrups, the girth is pulled tight over it. Small things: a fleece on the saddle, a low wooden cantle, bells on the breast strap,
a pair of scales tooled in the flaps, a rope, a bundle of tent poles.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_kupiec.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

Saddle, girth and stirrups come from kon_baza.py. Nothing here may stand higher than the riders' capes hang: their undersides
are measured in README ("What hangs under a cape")."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import BRASS, K, P, ZL, HorseSet, base_styles, lay_light_rim, lay_tooled, leather, run, steel  # noqa: E402
from kon_pogromca import lay_roll_folds, lay_spiral  # noqa: E402

MADDER, OCHRE, CREAM, TEAL = "#6E3226", "#B4853F", "#CDBC98", "#2C4650"
RUG_CREAM, RUG_OCHRE = "#A99A7A", "#8E662F"  # the blanket's: a tone under the canvas and the brass, which must stand out from it
CANVAS, ROPE, WOOD = "#B8A27A", "#A58A5C", "#7A5636"
VARIANT = "v3"

for _s, _p in (("copper", (0.40, 0.85, 0.0, 0.0)), ("glass", (0.25, 0.0, 0.0, 0.0)), ("blackiron", (0.62, 0.55, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


def cloth(col, layers=(), **kw):
    return dict(dict(kind="cloth", col=col, weave=0.10, weave_period=0.030, mottle=0.10, slub=0.05, fold_amount=0.42, edge_light=0.0,
                     layers=list(layers)), **kw)


# ---------------------------------------------------------------------------------------------------------- styles
def styles():
    st = base_styles(MADDER, CREAM, motif=lambda front: lay_tooled(front, scales, scales_lines, box=(-0.27, 0.23, 0.10, 0.70),
                                                                   raised="#8E6338", ground="#33200F"))
    honey = "#6B4526"
    for sd in (-1, 1):
        st["flap%d" % sd]["col"] = honey
    for k in ("flap", "knee", "leathers"):
        st[k]["col"] = honey
    st["seat"] = cloth("#B7A88C", [lay_fleece()], weave=0.0, fold_amount=0.0)
    st["fleece"] = cloth("#B7A88C", [lay_fleece(5)], weave=0.0, fold_amount=0.0)
    st["cantle"] = cloth(WOOD, [lay_wood(3), lay_light_rim(0.075, "#B08A5C"), lay_brand()], weave=0.0, fold_amount=0.0)
    st["pommel"] = cloth(WOOD, [lay_wood(5), lay_light_rim(0.06, "#B08A5C")], weave=0.0, fold_amount=0.0)
    st["padded"] = leather("#5A3A26", 2, layers=[L.lay_stitches((0.075,), seed=6)], rub_col="#8A7054", rub=0.4)
    st["stirrup"] = steel(20, dents=2, wear=8, col="#4C4640", layers=[lay_rust(4)])
    st["rug"] = cloth(MADDER, [lay_rug(ends=("b", "r", "l")), lay_road_dust(0.30), ZL.lay_wear(0.18, 0.15)])
    st["rugc"] = cloth(MADDER, [lay_rug(ends=("t", "r", "l")), lay_road_dust(0.10, side=True), ZL.lay_wear(0.14, 0.10)])
    st["tassel"] = cloth(CREAM, [lay_tassel()], weave=0.0, fold_amount=0.0)
    st["roll"] = cloth(CANVAS, [lay_canvas(3), lay_roll_folds((0.22, 0.78), turn=0.30), lay_patch()], weave=0.07, weave_period=0.022,
                       fold_amount=0.2)
    st["rollend"] = cloth(CANVAS, [lay_spiral(3.4)], fold_amount=0.0)
    st["bagc"] = leather("#5A3B25", 5, rub=0.45, layers=[lay_road_dust(0.10)])
    st["bagflap"] = leather("#7A5130", 6, rub=0.45, layers=[lay_light_rim(0.07), L.lay_stitches((0.10,), seed=5)], stitch=False)
    st["gourd"] = leather("#8A5A2E", 12, rub=0.3, stitch=False)
    st["pole"] = cloth(WOOD, [lay_wood(8, along=True)], weave=0.0, fold_amount=0.0)
    st["rope"] = cloth(ROPE, [lay_rope()], weave=0.0, fold_amount=0.0)
    st["pot"] = cloth("#B4683F", [lay_copper()], weave=0.0, fold_amount=0.0)
    st["lid"] = cloth("#C07A4E", [L.lay_ridges(4, 8, 0.25, 0), ZL.lay_wear(0.2, 0.2)], weave=0.0, fold_amount=0.0)
    st["lampiron"] = steel(31, dents=1, wear=10, col="#3E3A36", layers=[lay_rust(7)])
    st["lampbrass"] = dict(kind="brass", col="#B8924A", patina=0.35)
    st["lampglass"] = cloth("#FFC46A", [lay_lampglass()], weave=0.0, fold_amount=0.0, mottle=0.0)
    st["bell"] = dict(kind="brass", col="#C09A50", patina=0.35, layers=[lay_bell()])
    st["breast"] = cloth(TEAL, [lay_breastband()], fold_amount=0.0)
    st["nail"] = dict(kind="brass", col="#9A7A42", patina=0.65)
    st["hook"] = steel(33, dents=0, wear=6, col="#4A4540")
    return st


def noise(cv, size, seed):
    return P.value_noise(cv.h, cv.w, max(3, cv.ppu * size), np.random.default_rng(seed))


def lay_fleece(seed=1):
    """Sheepskin: small curls in tufts, dirty in the hollows, yellowed and rubbed flat where he sits."""
    def f(cv):
        n, m, g = noise(cv, 0.035, seed), noise(cv, 0.085, seed + 1), noise(cv, 0.014, seed + 2)
        a = np.sin((cv.su + 0.05 * m) / 0.028 + 5 * n) * np.sin((cv.sv + 0.05 * n) / 0.028 + 5 * m)
        t = np.clip(0.5 + 0.35 * a + 0.35 * m + 0.2 * g, 0, 1)
        cv.img = L.mix(cv.img, "#6E5B40", (1 - t) * 0.75)
        cv.img = L.mix(cv.img, "#D8CCB2", smooth(0.55, 0.95, t) * 0.8)
        cv.hgt = cv.hgt + 1.5 * t
    return f


def lay_wood(seed=1, along=False):
    """Old ash: long grain, darker in the pores, a crack or two."""
    def f(cv):
        r = np.random.default_rng(seed)
        x, y = (cv.su, cv.sv) if along else (cv.sv, cv.su)
        n = noise(cv, 0.20, seed)
        q = x / 0.030 + 1.6 * n + 0.5 * np.sin(y * 3.1 + seed)
        g = 0.5 + 0.5 * np.sin(q * 2 * math.pi * 0.6)
        fine = noise(cv, 0.012, seed + 3)
        cv.mul(0.80 + 0.30 * g + 0.10 * fine)
        cv.img = L.mix(cv.img, "#2E1D10", np.exp(-((np.modf(q * 0.5 + 40)[0] - 0.5) / 0.05) ** 2) * 0.55)
        for _ in range(2):
            x0 = r.uniform(np.min(x) * 0.7, np.max(x) * 0.7) if np.ptp(x) else 0
            y0 = r.uniform(np.min(y), np.max(y))
            k = np.exp(-((x - x0 - 0.01 * n) / 0.006) ** 2) * np.exp(-((y - y0) / 0.18) ** 2)
            cv.img = L.mix(cv.img, "#160D07", k)
            cv.hgt = cv.hgt - 0.8 * k
        cv.hgt = cv.hgt + 0.35 * g
    return f


def lay_brand():
    """The merchant's mark burnt into the board: a wheel with six spokes."""
    def f(cv):
        x, y = cv.su, cv.sv - cv.H * 0.52
        q, a = np.hypot(x, y), np.arctan2(y, x)
        k = np.exp(-((q - 0.125) / 0.016) ** 2) + np.exp(-((q - 0.030) / 0.014) ** 2)
        s = np.abs(np.modf(a / math.pi * 3 + 10.5)[0] - 0.5) / 3 * math.pi * q
        k = np.clip(k + np.exp(-(s / 0.011) ** 2) * (q < 0.125), 0, 1)
        cv.img = L.mix(cv.img, "#8A5A30", np.exp(-(np.clip(q - 0.145, 0, None) / 0.03) ** 2) * 0.35)
        cv.img = L.mix(cv.img, "#1A0F08", k * 0.9)
        cv.hgt = cv.hgt - 0.8 * k
    return f


def lay_rust(seed=1, amount=0.45):
    def f(cv):
        n, m = noise(cv, 0.06, seed), noise(cv, 0.018, seed + 1)
        cv.img = L.mix(cv.img, "#6A4128", np.clip((n - 0.45) * 2 + 0.3 * m, 0, 1) * amount)
    return f


def lay_rug(ends=("b",), period=1.02, border=0.15):
    """The travel blanket: broad woven stripes down the horse's sides, a darker border with diamonds along the free edges, worn
    threads, a darn. The stripes keep their place from piece to piece, so saddle rug and croup rug read as one."""
    def f(cv):
        n, m = noise(cv, 0.06, 11), noise(cv, 0.016, 12)
        s = (cv.sv if "t" in ends else cv.su) + 0.012 * n
        t = np.modf(s / period + 20)[0]
        for a, b, c in ((0.00, 0.14, TEAL), (0.21, 0.27, RUG_OCHRE), (0.42, 0.58, RUG_CREAM), (0.465, 0.535, TEAL), (0.73, 0.79, RUG_OCHRE),
                        (0.86, 1.0, TEAL)):
            k = smooth(a - 0.006, a + 0.006, t) * (1 - smooth(b - 0.006, b + 0.006, t))
            cv.img = L.mix(cv.img, c, k * (0.90 + 0.10 * m))
        d = np.full_like(cv.su, 9.0)
        if "b" in ends:
            d = np.minimum(d, cv.sv)
        if "t" in ends:
            d = np.minimum(d, cv.H - cv.sv)
        if "l" in ends:
            d = np.minimum(d, cv.edge + 0.02)
        on = 1 - smooth(border - 0.004, border + 0.004, d)
        cv.img = L.mix(cv.img, "#22323A", on * 0.96)
        along = np.where((cv.edge < np.minimum(cv.sv if "b" in ends else 9, cv.H - cv.sv if "t" in ends else 9)), cv.sv, cv.su)
        q = np.abs(np.modf(along / 0.15 + 40)[0] - 0.5) * 2 + np.abs(d - border * 0.53) / 0.048
        cv.img = L.mix(cv.img, RUG_CREAM, on * (1 - smooth(0.80, 0.92, q)))
        cv.img = L.mix(cv.img, MADDER, on * (1 - smooth(0.32, 0.44, q)))
        for o in (0.022, border - 0.018):
            cv.img = L.mix(cv.img, RUG_OCHRE, np.exp(-((d - o) / 0.0085) ** 2) * (d < 5) * 0.95)
        rib = 0.5 + 0.5 * np.sin((cv.su if "t" in ends else cv.sv) / 0.017 * 2 * math.pi * 0.5)
        cv.mul(0.88 + 0.16 * rib + 0.10 * m)
        cv.hgt = cv.hgt + 0.5 * rib - 0.4 * np.exp(-((d - border) / 0.01) ** 2)
        # a darn in coarse thread
        x, y = cv.su - 0.31 * cv.W, cv.sv - 0.52 * cv.H
        k = smooth(0.10, 0.085, np.maximum(np.abs(x + 0.2 * y), np.abs(y)))
        cv.img = L.mix(cv.img, "#8A6A44", k * (0.35 + 0.5 * (np.modf(np.floor(x / 0.018) + np.floor(y / 0.018) + 200)[0] < 0.5) * (
            (np.floor(x / 0.018) + np.floor(y / 0.018)) % 2)))
    return f


def lay_road_dust(height=0.3, side=False, col="#8A7355"):
    """Dust and dried mud thrown up on the lower edge."""
    def f(cv):
        n, m = noise(cv, 0.11, 21), noise(cv, 0.028, 22)
        d = cv.edge if side else cv.sv
        cv.img = L.mix(cv.img, col, np.exp(-np.clip(d, 0, None) / height) * np.clip(0.30 + 0.55 * n, 0, 0.6))
        k = smooth(0.62, 0.80, m + 0.25 * n) * np.exp(-np.clip(d, 0, None) / height)
        cv.img = L.mix(cv.img, "#4A3B2A", k * 0.6)
        cv.hgt = cv.hgt + 0.4 * k
    return f


def lay_tassel():
    """A wool tassel: bound neck in ochre, threads that part downward, a dirty end. (V 0 = the free end.)"""
    def f(cv):
        r = np.random.default_rng(3)
        c = r.uniform(0.62, 1.12, 40)[np.clip((cv.U * 40).astype(int), 0, 39)]
        cv.mul(c * (0.72 + 0.35 * cv.V))
        cv.img = L.mix(cv.img, OCHRE, np.exp(-((cv.V - 0.78) / 0.05) ** 2))
        cv.mul(1 - 0.5 * np.exp(-((cv.V - 0.70) / 0.03) ** 2))
        cv.img = L.mix(cv.img, "#5F4C35", (1 - smooth(0.0, 0.35, cv.V)) * 0.55)
        cv.hgt = cv.hgt + c
    return f


def lay_canvas(seed=3):
    """Oiled canvas: water stains with a dark tide line, soot from the campfire, sewn widths."""
    def f(cv):
        n, m = noise(cv, 0.22, seed), noise(cv, 0.05, seed + 1)
        q = n + 0.25 * m
        cv.img = L.mix(cv.img, "#7C6848", smooth(0.45, 0.75, q) * 0.55)
        cv.img = L.mix(cv.img, "#54452F", np.exp(-((q - 0.46) / 0.05) ** 2) * 0.22)
        cv.img = L.mix(cv.img, "#C9B78E", (1 - smooth(-0.6, 0.0, q)) * 0.45)
        for v in (0.40, 0.62):
            k = np.exp(-((cv.V - v) * cv.H / 0.010) ** 2)
            cv.mul(1 - 0.4 * k)
            on = np.modf(cv.su / 0.04 + 50)[0]
            cv.img = L.mix(cv.img, "#DCCBA2", np.exp(-(((cv.V - v) * cv.H - 0.022) / 0.007) ** 2) * (on > 0.3) * 0.8)
            cv.hgt = cv.hgt + 0.6 * np.exp(-(((cv.V - v) * cv.H - 0.02) / 0.02) ** 2)
    return f


def lay_patch(at=((0.86, 0.33, 0.085, TEAL), (0.90, 0.665, 0.075, "#7A4B32"), (0.12, 0.60, 0.07, "#8C7446")), size=1.0):
    """Patches of other cloth sewn on with big stitches (U, V, half size, colour)."""
    def f(cv):
        for u, v, h, c in at:
            x, y = (cv.U - u) * cv.W, (cv.V - v) * cv.H
            x, y = x + 0.18 * y, y - 0.12 * x
            q = np.maximum(np.abs(x), np.abs(y)) - h * size
            k = 1 - smooth(-0.004, 0.004, q)
            cv.img = L.mix(cv.img, c, k * 0.88)
            cv.mul(1 - 0.35 * np.exp(-((q - 0.006) / 0.008) ** 2))
            on = np.modf((np.where(np.abs(x) > np.abs(y), y, x)) / 0.034 + 50)[0]
            cv.img = L.mix(cv.img, "#E2D3AE", np.exp(-((q + 0.004) / 0.012) ** 2) * (np.abs(on - 0.5) < 0.17))
            cv.hgt = cv.hgt + 0.8 * k
    return f


def lay_rope():
    def f(cv):
        t = np.modf(cv.V * cv.H / 0.055 + cv.U * 2 + 50)[0]
        s = np.sin(math.pi * t)
        cv.mul(0.55 + 0.65 * s)
        cv.hgt = cv.hgt + 1.3 * s
    return f


def lay_copper():
    """Hammered copper: small round dents, a bright rim, green in the seams, black soot from below (V 0 = the bottom)."""
    def f(cv):
        r = np.random.default_rng(5)
        n = noise(cv, 0.08, 6)
        for _ in range(int(cv.W * cv.H * 95)):  # the marks of the hammer: shallow, one over another, in no rows (rows read as wicker)
            x, y = cv.su - r.uniform(-cv.W / 2, cv.W / 2), cv.sv - r.uniform(0, cv.H)
            q = np.hypot(x, y) / r.uniform(0.035, 0.055)
            g = np.exp(-q ** 4)
            cv.mul(1 - 0.10 * g * np.clip(y / 0.04, -1, 1) + 0.03 * g)
            cv.hgt = cv.hgt * (1 - 0.5 * g) - 0.45 * g * (1 - q ** 2 * 0.6).clip(0, 1)
        sheen = np.exp(-((cv.V - 0.66) / 0.10) ** 2)
        cv.img = L.mix(cv.img, "#D98C60", sheen * 0.55)
        cv.mul(0.92 + 0.12 * n)
        cv.img = L.mix(cv.img, "#E9A878", np.exp(-((cv.V - 0.93) / 0.045) ** 2) * 0.8)
        cv.img = L.mix(cv.img, "#4F7A68", np.exp(-((cv.V - 0.83) / 0.02) ** 2) * np.clip(0.4 + n, 0, 1) * 0.7)
        cv.img = L.mix(cv.img, "#1B1512", (1 - smooth(0.12, 0.52, cv.V + 0.10 * n)) * 0.92)
    return f


def lay_lampglass():
    """Six panes: a flame behind smoky glass, dark leads between them. (U goes round, V 0 = the bottom.)"""
    def f(cv):
        t = np.modf(cv.U * 6 + 60)[0] - 0.5
        q = np.hypot(t / 0.30, (cv.V - 0.42) / 0.36)
        n = noise(cv, 0.05, 9)
        cv.img = np.broadcast_to(P.hexf("#E8983A"), cv.img.shape).copy()
        cv.img = L.mix(cv.img, "#FFCB66", 1 - smooth(0.65, 1.45, q))
        cv.img = L.mix(cv.img, "#FFF6D6", 1 - smooth(0.22, 0.85, q))
        cv.img = L.mix(cv.img, "#A8692C", smooth(0.80, 1.0, cv.V + 0.1 * n) * 0.5)
        fr = np.maximum(smooth(0.39, 0.42, np.abs(t)), np.maximum(smooth(0.075, 0.05, cv.V), smooth(0.925, 0.95, cv.V)))
        cv.img = L.mix(cv.img, "#25211D", fr)
        cv.hgt = cv.hgt + 1.4 * fr
    return f


def lay_bell():
    def f(cv):
        cv.img = L.mix(cv.img, "#1C140C", np.exp(-((cv.V - 0.24) / 0.045) ** 2) * (np.abs(np.modf(cv.U * 2 + 9)[0] - 0.5) < 0.30))
        cv.img = L.mix(cv.img, "#F0DCA0", np.exp(-((cv.V - 0.72) / 0.07) ** 2) * 0.55)
        cv.mul(1 - 0.35 * np.exp(-((cv.V - 0.50) / 0.03) ** 2))
    return f


def lay_breastband():
    """A woven band sewn on leather: cream zigzag on dark teal between ochre lines."""
    def f(cv):
        y = cv.sv / cv.H
        z = np.abs(np.modf(cv.su / 0.16 + 40)[0] - 0.5) * 2
        k = np.exp(-((y - 0.32 - 0.36 * z) / 0.07) ** 2)
        cv.img = L.mix(cv.img, CREAM, k * 0.95)
        for a in (0.16, 0.84):
            cv.img = L.mix(cv.img, OCHRE, np.exp(-((y - a) / 0.045) ** 2))
        lea = np.maximum(1 - smooth(0.05, 0.08, y), smooth(0.92, 0.95, y))
        cv.img = L.mix(cv.img, "#4C2F20", lea)
        cv.hgt = cv.hgt + 0.8 * k + 0.5 * lea
    return f


# the pair of scales tooled in the flaps (x 0..1 toward the head, y 0..1 up)
def scales(d, at):
    def fill(*q):
        d.polygon([at(*p) for p in q], fill=255)

    def disc(x, y, r):
        a, b = at(x, y)
        r *= at.s
        d.ellipse((a - r, b - r, a + r, b + r), fill=255)
    fill((0.47, 0.10), (0.53, 0.10), (0.525, 0.84), (0.475, 0.84))
    fill((0.30, 0.00), (0.70, 0.00), (0.62, 0.07), (0.54, 0.13), (0.46, 0.13), (0.38, 0.07))
    disc(0.5, 0.90, 0.055)
    disc(0.5, 0.74, 0.045)
    fill((0.06, 0.70), (0.08, 0.76), (0.50, 0.785), (0.92, 0.70), (0.94, 0.64), (0.90, 0.645), (0.50, 0.71), (0.10, 0.70))
    for x, y in ((0.09, 0.71), (0.91, 0.655)):
        disc(x, y, 0.030)
    for x, y in ((0.12, 0.31), (0.88, 0.25)):
        fill((x - 0.17, y), (x + 0.17, y), (x + 0.12, y - 0.075), (x + 0.05, y - 0.105), (x - 0.05, y - 0.105), (x - 0.12, y - 0.075))
        for s in (-1, 1):
            d.line([at(x, y + 0.40), at(x + s * 0.145, y)], fill=255, width=int(0.016 * at.s))
    for x, y, r in ((0.07, 0.345, 0.042), (0.155, 0.345, 0.042), (0.112, 0.405, 0.040), (0.88, 0.305, 0.055)):
        disc(x, y, r)


def scales_lines(d, at):
    w = int(0.012 * at.s)
    for x, y in ((0.12, 0.31), (0.88, 0.25)):
        d.line([at(x - 0.15, y - 0.028), at(x + 0.15, y - 0.028)], fill=255, width=w)
    d.line([at(0.47, 0.145), at(0.53, 0.145)], fill=255, width=w)
    d.line([at(0.44, 0.745), at(0.56, 0.745)], fill=255, width=w)


# ---------------------------------------------------------------------------------------------------------- the set
class Merchant(HorseSet):
    CANTLE, POMMEL, BOW_SLOT = (3.84, 0.54, 5), (3.92, 0.42, 10), "felt"
    RUG_LOW = 1.82, 2.36  # the rug's lower edge ahead (over the old stirrup) and behind the girth
    GIRTH_OVER = 0.050, 2.36
    SK_FRONT, SK_AHEAD, SK_DOME = 2.81, 0.05, 0.12  # no plate here: the rug goes right up under the tread and hides more of the old stirrup

    # ------------------------------------------------------------------------------------------------ the rug
    def rug_low(self, z):
        a, b = self.RUG_LOW
        return a + (b - a) * smooth(-0.95, 0.0, z) + 0.18 * smooth(-1.42, -1.82, z)  # (its front corner is cut round: the leg swings there)

    # how far out the blanket hangs below the sole, along the horse: the room the old stirrup needs in the gallop. The same at every
    # height, so the cloth bends one way only and its stripes hang straight whichever side they are seen from
    OUT_Z = (-1.82, -1.72, -1.60, -1.48, -1.36, -1.00, -0.88, -0.74, -0.60)
    OUT_X = (0.87, 0.98, 1.10, 1.185, 1.215, 1.215, 1.13, 0.99, 0.90)

    def out(self, z):
        """`OUT_X` at z, its corners rounded."""
        q = np.linspace(-0.07, 0.07, 9)
        return np.interp(np.asarray(z, float)[..., None] + q, self.OUT_Z, self.OUT_X).mean(-1)

    def rug_col(self, zz, y0, fold):
        """One thread of the blanket from the hem up, at one place along the horse: (x, y) of its ten points. Ahead of the flap it goes
        down the shoulder, out over a shelf under the tread and straight down; behind it, out from under the flap."""
        def sx(y):
            hit = self.skin_bvh.ray_cast(L.Vector((2.5, y, zz)), L.Vector((-1, 0, 0)), 2.5)[0]
            return hit[0] if hit else 0.45
        ze = min(max(zz, -1.30), 0.40)
        e = self.br(ze, self.flap_low(ze), self.flap_off(ze, 1.0))[0]
        ahead = float(smooth(-1.20, -1.31, zz))
        out = float(self.out(zz))
        # (between the tread and the flap the lifted old stirrup comes up to 2.88: a shelf that high hides its last sliver, but stands
        # there as a red wedge in every pose)
        shelf = 2.79 + 0.045 * float(smooth(-1.46, -1.38, zz)) + 0.022 * float(smooth(-1.36, -1.30, zz))
        # ahead: heights, how far out
        ya = np.array([shelf - 0.16, shelf - 0.05, shelf, 2.81 + 0.055 * float(smooth(-1.37, -1.30, zz)), 2.94, 3.16, 3.42])
        xa = np.array([out, out - 0.030, max(out - 0.10, sx(2.76) + 0.06), min(out - 0.14, sx(2.80) + 0.085), sx(2.93) + 0.05, sx(3.16) + 0.06,
                       sx(3.42) + 0.06])
        xa[3] = max(xa[3], sx(2.80) + 0.04)
        # behind: from under the flap's edge
        yb = e[1] + np.array([-0.17, -0.075, -0.015, 0.04, 0.10, 0.17, 0.24])
        slack = 0.045 + 0.035 * math.exp(-((zz + 1.17) / 0.14) ** 2)  # (over the swell of its corner the flap is built of flats: more room)
        fl = [self.flap(ze, max(y, e[1]))[0] - slack for y in yb]
        hang = e[0] - slack
        w = max(out - hang, 0) if zz < -0.60 else 0.0
        xb = np.array([hang + w, hang + w * 0.86, hang + w * (0.10 + 0.50 * math.exp(-((zz + 1.25) / 0.06) ** 2)), *fl[3:]])
        tight = math.exp(-((zz - 0.10) / 0.12) ** 2)
        if zz >= -0.72:  # the flank: it hangs from the flap's edge, pulled in at the girth
            k = float(smooth(-0.72, -0.62, zz))
            for i in range(3):
                xb[i] = xb[i] * (1 - k) + max(e[0] - 0.03 - 0.10 * max(0, e[1] - yb[i]), sx(yb[i]) + 0.035) * k
        yt, xt = ya * ahead + yb * (1 - ahead), xa * ahead + xb * (1 - ahead)
        # below: straight down, a little in
        yl = np.array([y0, y0 + 0.16, (y0 + 0.16) * 0.5 + yt[0] * 0.5])
        flank = float(smooth(-0.80, -0.60, zz))
        xl = np.array([xt[0] * (1 - flank) + max(e[0] - 0.03 - 0.10 * max(0, e[1] - y), sx(y) + 0.035) * flank for y in yl])
        y, x = np.concatenate([yl, yt]), np.concatenate([xl, xt])
        for i in range(len(y)):
            if tight > 0.02 and y[i] < e[1] + 0.05:
                x[i] = x[i] * (1 - tight) + (sx(y[i]) + 0.040) * tight
        down = smooth(e[1] + 0.02 if ahead < 0.5 else 2.70, y0, y) * (1 - 0.85 * tight) * (0.30 + 0.70 * float(smooth(-0.86, -0.55, zz)))
        lim = np.array([self.flap(ze, max(q, e[1]))[0] - slack + 8.0 * max(0, e[1] - q) for q in y])
        x = np.minimum(x + 0.075 * fold * down, lim + 0.9 * float(smooth(-1.26, -1.32, zz)))
        return x, y, down, sx

    def skirt(self):
        """No armour: a woven travel blanket under the saddle hangs down to the horse's elbow. In front it swells over the old
        stirrup (`OUT_X`: the pocket `sk` of the base made a plain curtain), at the girth it is pulled tight to the belly. Its columns
        stand at even steps *along the cloth*, so a stripe is as wide on the pocket's slanting front as on the flank."""
        st = self.st
        zz = np.linspace(-1.80, 0.42, 400)
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zz), np.diff(np.where(zz < -0.6, self.out(zz), 0.90))))])
        z = np.concatenate([[-1.825], np.interp(np.linspace(0, s[-1], 25), s, zz)])
        for sd in (-1, 1):
            r = np.random.default_rng(40 + sd)
            fold = 0.5 + 0.5 * np.sin(z * 15.0 + 0.9 * np.sin(z * 5 + sd) + r.uniform(0, 6))
            P0, F = np.zeros((10, len(z), 3)), np.zeros((10, len(z)))
            for i, zi in enumerate(z):
                x, y, down, sx = self.rug_col(zi, float(self.rug_low(zi)), fold[i])
                if i == 0:
                    x = np.array([sx(q) for q in y]) - 0.12  # the front edge goes in under the horse's elbow: no slot to look into
                P0[:, i] = np.stack([x, y, np.full(10, zi)], -1)
                F[:, i] = np.clip((fold[i] - 0.45) * 1.8 * down, -1, 1)
            m = V(sd, 1, 1)
            N = L.grid_normals(P0, V(1, 0.1, 0))
            s = self.stir & (np.sign(st.m.pos[:, 0]) == sd)
            hang_b = L.point_bind(st, st.m.pos[s].mean(0), s, 600)

            def bind(pos, hang_b=hang_b):
                k = self.SKIRT_SWING * smooth(2.75, 2.15, pos[:, 1])[:, None]
                a = self.b_saddle(pos) * (1 - k) + hang_b(pos) * k
                c = (smooth(-0.85, -0.25, pos[:, 2]) * smooth(2.95, 2.55, pos[:, 1]))[:, None]
                return a * (1 - c) + self.b_barrel(pos) * c
            bind.keep = self.b_saddle.keep
            st.grid(f"rug{sd}", (P0 * m)[:, ::sd], "felt", "rug", bind, "Derka", inside=V(0, 3.0, -0.7), fold=F[:, ::sd], uv="norm",
                    dens=1.15)
            st.pieces[-1].vrow = True  # (the threads across run level, though the columns over the pocket are longer)
            p = np.zeros((10, len(z)), bool)
            p[:, 0] = True
            p[:3, z < -0.90] = True  # (the front hem swings free, as the cloth under the armour's plate does: `settle` leaves it alone)
            p[6:, z > -1.25] = True  # (hidden under the flap: lifted there it would come through the leather)
            st.pieces[-1].turned = p[:, ::sd].ravel()
            # its back, seen from low cameras and through the gap behind it
            back = st.grid(f"rugin{sd}", ((P0 - N * 0.030) * m)[:3, 1:][:, ::sd], "felt", "rug", bind, "Derka",
                    inside=V(sd * 5, 2.4, -0.7), uv="norm", dens=0.4, share="rugin")
            back.turned = np.ones(len(back.rows) * len(back.rows[0]), bool)  # (the skin beside it is the far leg's, not a clash)
            # two curtains across the pocket, before and behind the old stirrup: a camera level with the hem looked in there
            for e, zc in ((0, -1.68), (1, -0.80)):
                k = int(np.argmin(np.abs(z - zc)))
                x = P0[0, k, 0] - 0.03
                cur = np.array([[(u, y, z[k]) for u in (0.42, (0.42 + x) / 2, x)] for y in (P0[0, k, 1] - 0.04, 2.55)])
                st.grid(f"curtain{sd}{e}", (cur * m)[:, ::sd], "felt", "rug", bind, "Derka", inside=V(0.8 * sd, 2.2, -1.2), uv="norm",
                        dens=0.3, share="curtain")
                st.pieces[-1].turned = np.ones(6, bool)
            # and a third along them on the belly's side: from behind the far girth a low camera saw the old stirrup drop in the gallop
            cur = np.array([[(0.80, y, zz) for zz in (-1.42, -1.10, -0.80)] for y in (1.80, 2.32)])
            st.grid(f"curtain{sd}2", (cur * m)[:, ::sd], "felt", "rug", bind, "Derka", inside=V(1.2 * sd, 2.1, -1.1), uv="norm", dens=0.3,
                    share="curtain")
            st.pieces[-1].turned = np.ones(6, bool)
            self.bag(sd, bind)
            self.tassels(f"rt{sd}", (P0 * m)[0, 1:], (N * m)[0, 1:], bind, "Derka", 0.150, seed=sd)

    # the saddlebag on the rug: its place along the horse, heights of its lower and upper edge
    BAG_Z, BAG_Y = (-1.60, -1.53, -1.40, -1.23, -1.06, -0.93, -0.86), (2.13, 2.66)

    def bag(self, sd, bind):
        """A flat saddlebag over the place where the rug swells: the reason it swells. A flap with a curved edge, two straps
        with buckles, a gusset all round."""
        st, m = self.st, V(sd, 1, 1)
        a = np.array(self.BAG_Z, float)

        def on(yy, zz, o):  # `o` off the blanket, straight out from its curve
            t = float(self.out(zz + 0.03) - self.out(zz - 0.03)) / 0.06
            return V(float(self.out(zz)), yy, zz) + unit(V(1, 0, -t)) * o
        y0, y1 = self.BAG_Y
        f = np.linspace(-1, 1, len(a))
        rows = []
        for q, o in ((0.0, 0.085), (0.22, 0.125), (0.62, 0.120), (1.0, 0.075)):
            y = y0 + (y1 - y0) * q + 0.07 * np.abs(f) ** 3 * (1 - 1.9 * q)  # round corners
            rows.append(np.array([on(yy, aa, o - 0.03 * abs(ff) ** 3) for yy, aa, ff in zip(y, a, f)]))
        P0 = np.array(rows)
        N = L.grid_normals(P0, V(1, 0.1, 0))
        st.plate(f"bag{sd}", (P0 * m)[:, ::sd], "hide", "bagc", bind, "Sakwa", (N * m)[:, ::sd], thick=0.11, dens=1.1, uv="norm")
        st.pieces[-1].turned[:] = True
        rows = []
        for q, o in ((0.0, 0.150), (0.45, 0.152), (0.9, 0.118), (1.0, 0.045)):
            lo = y0 + (y1 - y0) * (0.40 + 0.22 * np.abs(f) ** 2.2)
            y = lo + (y1 + 0.02 - 0.06 * np.abs(f) ** 3 - lo) * q
            rows.append(np.array([on(yy, aa, o - 0.02 * abs(ff) ** 3) for yy, aa, ff in zip(y, a * 1.03 - a.mean() * 0.03, f)]))
        P1 = np.array(rows)
        N = L.grid_normals(P1, V(1, 0.1, 0))
        st.plate(f"bagflap{sd}", (P1 * m)[:, ::sd], "hide", "bagflap", bind, "Sakwa", (N * m)[:, ::sd], thick=0.03, sides="blr", dens=1.2,
                 uv="norm")
        st.pieces[-1].turned[:] = True
        for i, aa in enumerate((-1.42, -1.04)):
            c = np.array([on(y0 + (y1 - y0) * q, aa, o) for q, o in ((0.10, 0.135), (0.42, 0.172), (0.75, 0.172), (0.97, 0.125))])
            P2 = np.stack([c - V(0, 0, 0.045), c + V(0, 0, 0.045)], 1)
            N = L.grid_normals(P2, V(1, 0.1, 0))
            st.plate(f"bagstrap{sd}{i}", (P2 * m)[:, ::sd], "hide", "strap", bind, "Sakwa", (N * m)[:, ::sd], thick=0.02, sides="blr",
                     share="bagstrap")
            st.pieces[-1].turned[:] = True
            self.buckle(f"bagb{sd}{i}", (c[1] + V(0.018, -0.02, 0)) * m, N[1, 0] * m, V(0, 1, 0), 0.13, bind, "Sakwa")

    def tassels(self, name, path, nrm, bind, part, step, ln=0.17, seed=0, out=None):
        """Wool tassels along an edge, not quite even."""
        r = np.random.default_rng(60 + seed)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        for i, x in enumerate(np.arange(step * 0.4, s[-1], step)):
            if r.uniform() < 0.06:
                continue
            p = np.array([np.interp(x, s, path[:, k]) for k in range(3)])
            n = unit(np.array([np.interp(x, s, nrm[:, k]) for k in range(3)]))
            d = unit(V(0, -1, 0) + n * 0.10 + (0 if out is None else np.array(out)) + r.uniform(-0.10, 0.10, 3))
            a = unit(np.cross(d, n))
            b = np.cross(d, a)
            w = bind(p[None])
            h = ln * r.uniform(0.85, 1.12)
            rows = [[p + d * h * u + (a * math.cos(q) + b * math.sin(q)) * rr for q in (0.4, 0.4 + 2.094, 0.4 + 4.189, )]
                    for u, rr in ((1.0, 0.040), (0.30, 0.036), (0.20, 0.022), (-0.06, 0.030))]
            self.st.grid(f"{name}{i}", np.array(rows), "felt", "tassel", lambda pos, w=w: np.repeat(w, len(pos), 0), part, closed=True,
                         uv="norm", inside=p + d * h * 0.4, share="tassel", caps=(p + d * h, None), dens=2.0)
            self.st.pieces[-1].soft = True
            self.st.pieces[-1].turned = np.ones(12, bool)

    def croup_rug(self, v1):
        """The blanket's rear half, over the croup under the load: square corners, folds that deepen toward the hem."""
        st = self.st
        vs, ts = np.linspace(0.02, v1, 11), np.concatenate([np.linspace(-0.98, -0.5, 7), np.linspace(-0.36, 0.36, 5), np.linspace(0.5, 0.98, 7)])
        P0, N = self.cr(vs[:, None], ts[None, :], 0.022)
        ph = vs * 34 + 0.8 * np.sin(vs * 9)
        F = (0.5 + 0.5 * np.sin(ph))[:, None] * smooth(0.45, 1.0, np.abs(ts))[None]
        P0 = P0 + N * (0.075 * F)[..., None]
        for sd, sl in ((-1, np.s_[:, 0]), (1, np.s_[:, -1])):  # the hem hangs straight, it does not wrap under the flank
            P0[sl][:, 0] = sd * np.maximum(np.abs(P0[sl][:, 0]), np.abs(P0[:, 1 if sd < 0 else -2, 0]) - 0.01)
        st.plate("rugc", P0, "felt", "rugc", self.b_croup, "Plaszcz", N, thick=0.03, sides="tlr", uv="norm", dens=1.0)
        for sd in (-1, 1):
            e = 0 if sd < 0 else -1
            self.tassels(f"ct{sd}", P0[1:, e], N[1:, e], self.b_croup, "Plaszcz", 0.150, seed=4 + sd)
        a = unit(P0[-1] - P0[-2])
        for sd, sl in ((-1, np.s_[1:7]), (1, np.s_[-7:-1])):  # (none over the tail: there they came through the longest cape)
            self.tassels(f"ctr{sd}", P0[-1, sl], N[-1, sl], self.b_croup, "Plaszcz", 0.150, seed=9 + sd, out=a[9] * 0.8 + V(0, 0.05, 0))

    def fleece(self):
        """A sheepskin over the seat: its ragged edge hangs a hand's breadth over the seat's skirt."""
        pc = next(p for p in self.st.pieces if p.name == "seat")
        R = np.array([[L.br(np.array(tuple(q))[None])[0] for q in row] for row in pc.rows])[:, 1:-1]
        r = np.random.default_rng(12)
        rows = np.array([R[j] * (1 - k) + R[j + 1] * k for j in range(1, len(R) - 1) for k in (0.0, 0.5)])[:-1]
        N = L.grid_normals(rows, V(0, 1, 0))
        P0 = rows + N * 0.045
        q = np.linspace(0, 1, len(P0))
        for e, s in ((0, 1), (-1, -1)):
            # its hem: the hide's own slow line (longest over the thigh, short at the bows), not one tooth a row
            out = unit(P0[:, e] - P0[:, e + s])
            low = 0.02 + 0.10 * np.sin(math.pi * q) ** 0.7 + 0.035 * np.sin(q * 11 + e * 2)
            P0[:, e] += out * low[:, None]
            # locks of wool of any length over it, some in pairs, with gaps between
            w = unit(np.gradient(P0[:, e], axis=0))
            x = 0.05
            i = 0
            while x < 0.95:
                at = lambda A, x=x: np.array([np.interp(x, q, A[:, k]) for k in range(3)])  # noqa: E731
                p, d, n, t = at(P0[:, e]), unit(at(out) + V(0, -0.35, 0)), unit(at(N[:, e])), at(w)
                half, ln, lean = r.uniform(0.050, 0.095), r.choice([r.uniform(0.02, 0.05), r.uniform(0.06, 0.12)]), r.uniform(-0.05, 0.05)
                g = [[p + d * y + t * (k * half * b + lean * max(y, 0) / 0.12) + n * (h + (0.012 if k == 0 else 0)) for k in (-1, 0, 1)]
                     for y, b, h in ((ln, 0.12, -0.02), (ln * 0.25, 0.80, 0.010), (-0.10, 0.95, 0.002))]
                self.st.grid(f"lock{e}{i}", np.array(g), "felt", "fleece", self.b_saddle, "Siodlo", inside=p - n * 3, uv="norm", dens=1.0,
                             share=f"lock{i % 4}")
                self.st.pieces[-1].soft = True
                self.st.pieces[-1].turned = np.ones(9, bool)
                x += half * r.uniform(1.1, 3.0) / max(np.linalg.norm(P0[-1, e] - P0[0, e]), 0.5)
                i += 1
        self.st.plate("fleece", P0, "felt", "fleece", self.b_saddle, "Siodlo", N, thick=0.05, sides="tblr", uv="norm", dens=0.8)

    # ------------------------------------------------------------------------------------------------ the load
    def roll(self, name, path, radii, up, bind, style="roll", straps=(0.22, 0.78), cols=12, part="Juki", flat=1.0):
        """A roll of canvas along a path, wound ends, two buckled straps. `up`: about upward, across the path."""
        st = self.st
        path = np.asarray(path, float)
        T = unit(np.gradient(path, axis=0))
        rows, fr = [], []
        flat = np.broadcast_to(np.asarray(flat, float), len(path))
        for c, t, q, fl in zip(path, T, radii, flat):
            u = unit(np.asarray(up, float) - t * (np.asarray(up, float) @ t))
            w = np.cross(t, u)
            fr.append((u, w))
            rows.append([c + (u * math.cos(a) * fl + w * math.sin(a)) * q for a in np.linspace(0, 2 * math.pi, cols + 1)[:-1]])
        st.grid(name, np.array(rows), "felt", style, bind, part, closed=True, uv="norm", inside=path[len(path) // 2])
        st.pieces[-1].tube_path = [L.vec(p) for p in path]
        for e, s in ((0, -1), (-1, 1)):
            u, w = fr[e]
            c, t = path[e], T[e] * s
            ring = [[c + t * o + (u * math.cos(a) * flat[e] + w * math.sin(a)) * radii[e] * k for a in np.linspace(0, 2 * math.pi, cols + 1)[:-1]]
                    for o, k in ((0, 1.0), (0.035, 0.80), (0.012, 0.42), (0.030, 0.03))]
            st.grid(f"{name}end{s}", np.array(ring), "felt", "rollend", bind, part, closed=True, uv="norm", inside=c - t * 2,
                    share="rollend", dens=1.6)
        s = np.linspace(0, 1, len(path))
        out = []
        for i, v in enumerate(straps):
            c = np.array([np.interp(v, s, path[:, k]) for k in range(3)])
            t = unit(np.array([np.interp(v, s, T[:, k]) for k in range(3)]))
            u = unit(np.asarray(up, float) - t * (np.asarray(up, float) @ t))
            w = np.cross(t, u)
            q = float(np.interp(v, s, radii))
            fl = float(np.interp(v, s, flat))
            rows = [[c + t * o + u * math.cos(a) * (rr - q + q * fl) + w * math.sin(a) * rr for a in np.linspace(0, 2 * math.pi, cols + 1)[:-1]]
                    for o, rr in ((-0.055, q - 0.01), (-0.05, q + 0.022), (0.05, q + 0.022), (0.055, q - 0.01))]
            st.grid(f"{name}strap{i}", np.array(rows), "hide", "strap", bind, part, closed=True, uv="norm", inside=c, share="rollstrap")
            out.append((c, t, u, w, q))
        return out

    ROLL_FLAT = 0.74, 0.74, 0.74, 0.72, 0.80, 0.94, 1.0, 1.0  # how far the canvas is pressed flat, from the middle out

    def yoke(self):
        """v1a: the tent rolled into one long sausage, slung over the croup like a yoke; its ends stand out past the flanks."""
        # it lies on the croup, pressed flat under the middle strap, and leaves it below the hip. Heights: README, "What hangs
        # under a cape"
        z0 = 0.89  # (its ends swing back to 1.0, clear of the flask and the rope)
        t = np.array([0, 0.17, 0.34, 0.50, 0.64])
        p, n = self.cr((z0 - 0.30) / 1.484, t, 0.0)
        flat = np.array(self.ROLL_FLAT)
        rad = np.array([0.260, 0.260, 0.250, 0.235, 0.225, 0.215, 0.205, 0.185])
        c = p + n * (0.045 + rad[:5] * flat[:5])[:, None]
        c = np.vstack([c, c[-1] + [0.24, -0.20, 0], c[-1] + [0.44, -0.32, 0], c[-1] + [0.60, -0.39, 0]])
        c[-1, 0] = min(c[-1, 0], 1.70)
        c[:, 2] = z0 + 0.13 * smooth(0.45, 1.05, c[:, 0]) + 0.03 * np.sin(c[:, 0] * 4)
        # one soft line over the hip instead of eight straight pieces
        from scipy.interpolate import make_smoothing_spline
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
        full, u = np.vstack([c[:0:-1] * [-1, 1, 1], c]), np.concatenate([-s[:0:-1], s])
        v = np.linspace(0, s[-1], 11)
        c = np.stack([make_smoothing_spline(u, full[:, k], lam=0.0012)(v) for k in range(3)], -1)
        c[0, 0] = 0
        rad, flat = np.interp(v, s, rad), np.interp(v, s, flat)
        c = np.vstack([c[:0:-1] * [-1, 1, 1], c])
        two = lambda q: np.concatenate([q[:0:-1], q])  # noqa: E731
        b = self.b_load
        for i, (p, t, u, w, q) in enumerate(self.roll("roll", c, two(rad), V(0, 1, 0), b, straps=(0.20, 0.5, 0.80), cols=12, flat=two(flat))):
            w = w * np.sign(w[2])
            n = unit(w + u * 0.35)
            if i != 1:  # (the middle strap is under the cape: its buckle came through)
                self.buckle(f"rb{i}", p + w * (q + 0.016) + u * 0.03, n, u, 0.15, b, "Juki")
        e = c[-1]
        self.pot(V(-1.46, e[1] - 0.66, 1.02), b, V(-1.46, e[1] - 0.17, 1.02))
        self.lantern(V(1.49, e[1] - 0.80, 1.04), b, V(1.49, e[1] - 0.17, 1.04))
        self.extras()

    def extras(self):
        """A coil of rope on the left, a leather flask on the right, both hung from the pad behind the saddle."""
        p, n = self.cr(0.17, -0.70, 0.075)
        up = unit(V(0, 1, 0) - n * n[1])
        x = np.cross(up, n)
        bb = self.rigid(p, self.croup_skin)
        for i, (r, o, dy) in enumerate(((0.185, 0.0, 0.0), (0.165, 0.045, -0.015), (0.195, 0.03, -0.03))):
            t = np.linspace(0, 2 * math.pi, 13)[:-1]
            path = p + n * (o + 0.02 * np.sin(t * 2 + i))[:, None] + (x * np.cos(t)[:, None] * 0.82 + up * np.sin(t)[:, None] * 1.12) * r + up * dy
            self.st.tube(f"coil{i}", path, 0.032, "felt", "rope", bb, "Sprzet", sides=4, closed_path=True, share="coil")
        q = p + up * 0.19 + n * 0.03
        self.st.tube("coilt", [q - n * 0.07 + up * 0.10, q + n * 0.055 + up * 0.03, q + n * 0.055 - up * 0.06, q - n * 0.05 - up * 0.09], 0.030, "hide",
                     "strap", bb, "Sprzet", sides=4)
        p, n = self.cr(0.17, 0.70, 0.13)
        up = unit(V(0, 1, 0) - n * n[1])
        bb = self.rigid(p, self.croup_skin)
        self.lathe("flask", p, ((-0.24, 0.05), (-0.21, 0.13), (-0.10, 0.175), (0.02, 0.155), (0.11, 0.09), (0.17, 0.05), (0.21, 0.055)), "hide", "gourd", bb,
                   "Sprzet", 9, axis=up, caps=(-0.25, None), dens=1.2)
        self.lathe("cork", p, ((0.20, 0.045), (0.255, 0.04)), "felt", "pole", bb, "Sprzet", 6, axis=up, caps=(None, 0.26))
        self.lathe("flaskband", p, ((-0.055, 0.176), (-0.05, 0.188), (-0.005, 0.180), (0.0, 0.165)), "hide", "strap", bb, "Sprzet", 9, axis=up)

    def bales(self):
        """v1b: two canvas bales lengthwise along the flanks, tent poles through them past the tail."""
        b = self.b_load
        for sd in (-1, 1):
            z = np.linspace(0.42, 1.62, 7)
            path = np.stack([np.full(7, 1.20 * sd) + 0.05 * sd * np.sin(z * 3), 2.90 - 0.10 * (z - 0.42), z], -1)
            for c, t, u, w, q in self.roll(f"bale{sd}", path, np.array([0.25, 0.275, 0.27, 0.28, 0.27, 0.275, 0.25]), V(sd * 0.6, 1, 0), b):
                self.buckle(f"rb{sd}{c[2]:.1f}", c + u * (q + 0.022), u, w, 0.16, b, "Juki")
            for i, (dx, dy, e) in enumerate(((0.02, 0.10, 2.35), (0.12, -0.02, 2.25))):
                p = V(sd * (1.20 + dx), 2.86 + dy, 0.10)
                self.st.tube(f"pole{sd}{i}", [p, p + V(0, -0.06, 1.1), V(p[0], p[1] - 0.12, e)], 0.036, "felt", "pole", b, "Juki", sides=6)
        self.pot(V(-1.24, 2.10, 1.20), b, V(-1.24, 2.62, 1.20))
        self.lantern(V(1.32, 2.30, 2.22), b, V(1.32, 2.72, 2.22))

    def lathe(self, name, c, prof, slot, style, bind, part, cols, axis=V(0, 1, 0), caps=(None, None), **kw):
        a = unit(axis)
        u = unit(np.cross(a, V(0, 0, 1)) if abs(a[2]) < 0.9 else np.cross(a, V(0, 1, 0)))
        w = np.cross(a, u)
        rows = [[c + a * y + (u * math.cos(t) + w * math.sin(t)) * q for t in np.linspace(0, 2 * math.pi, cols + 1)[:-1] + 0.26]
                for y, q in prof]
        p = self.st.grid(name, np.array(rows), slot, style, bind, part, closed=True, uv="norm", inside=kw.pop("inside", c),
                         caps=tuple(None if k is None else c + a * k for k in caps), **kw)
        return p

    def pot(self, c, b, hang):
        """A round copper pot black from the fire, a wire bail, a lid held down by a thong."""
        self.lathe("pot", c, ((-0.27, 0.10), (-0.235, 0.20), (-0.13, 0.285), (0.0, 0.30), (0.11, 0.255), (0.155, 0.235), (0.19, 0.275), (0.20, 0.25)),
                   "copper", "pot", b, "Garnek", 12, caps=(-0.28, None), dens=1.5)
        self.lathe("lid", c, ((0.185, 0.245), (0.215, 0.20), (0.245, 0.06), (0.265, 0.035), (0.30, 0.055), (0.32, 0.03)), "copper", "lid", b, "Garnek", 10,
                   caps=(None, 0.325), inside=c - V(0, 0.5, 0), dens=1.2)
        t = np.linspace(0, math.pi, 8)
        self.st.tube("bail", c + np.stack([0 * t, 0.15 + (hang[1] - c[1] - 0.17) * np.sin(t) ** 0.8, 0.285 * np.cos(t)], -1), 0.020, "blackiron",
                     "hook", b, "Garnek", sides=5)
        self.sling("ps", hang, b, "Garnek")

    def sling(self, name, p, b, part):
        """The strap round the roll that holds what hangs, with an iron hook."""
        self.st.tube(name, [p + V(0, 0.10, 0), p + V(0, 0.02, 0.035), p + V(0, -0.045, 0.0), p + V(0, -0.02, -0.05), p + V(0, 0.03, -0.055)], 0.022,
                     "blackiron", "hook", b, part, sides=5, share="hookw")

    LAMP = 1.50  # its size

    def lantern(self, c, b, hang):
        """An iron travelling lantern, its panes leaning in toward the top, so the flame shows from the camera above it: foot, six panes, a hood with a vent, a ring; brass bands at the foot and under the hood."""
        k = "Latarnia"
        sc = self.LAMP

        def lathe(name, prof, *a, caps=(None, None), **kw):
            return self.lathe(name, c, [(y * sc, q * sc) for y, q in prof], *a, caps=tuple(None if q is None else q * sc for q in caps), **kw)
        lathe("lfoot", ((-0.36, 0.16), (-0.35, 0.225), (-0.30, 0.225), (-0.27, 0.20)), "blackiron", "lampiron", b, k, 6, caps=(-0.36, None), dens=1.3)
        lathe("lband", ((-0.275, 0.222), (-0.245, 0.228), (-0.225, 0.195)), "nail", "lampbrass", b, k, 6, dens=1.3, share="lband")
        lathe("lglass", ((-0.24, 0.200), (0.05, 0.145)), "glass", "lampglass", b, k, 6, dens=2.0)
        self.st.pieces[-1].flat = True
        lathe("lband2", ((0.02, 0.155), (0.045, 0.180), (0.075, 0.170)), "nail", "lampbrass", b, k, 6, dens=1.3, share="lband")
        lathe("lhood", ((0.06, 0.195), (0.075, 0.200), (0.17, 0.115), (0.19, 0.085), (0.235, 0.085), (0.24, 0.12), (0.275, 0.03)), "blackiron", "lampiron", b, k,
                   6, caps=(0.06, 0.28), dens=1.3)
        t = np.linspace(-0.2, math.pi + 0.2, 7)
        self.st.tube("lring", c + np.stack([0 * t, 0.27 * sc + (hang[1] - c[1] - 0.29 * sc) * np.clip(np.sin(t), 0, 1), 0.085 * np.cos(t)], -1), 0.018, "blackiron",
                     "hook", b, k, sides=5)
        self.sling("ls", hang, b, k)

    # ------------------------------------------------------------------------------------------------ the front
    def front(self):
        st = self.st
        # breast band: from the knee roll round the chest, deepest in the middle
        a = np.linspace(-64, 64, 19)
        f = np.abs(a) / 80
        y = 3.12 + 0.72 * f ** 1.6
        lo, n0 = self.ch(y - 0.085, a, 0.05)
        md, n1 = self.ch(y, a, 0.075)
        hi, n2 = self.ch(y + 0.085, a, 0.05)
        st.plate("breast", np.array([lo, md, hi]), "felt", "breast", self.b_chest, "Napiersnik", np.array([n0, n1, n2]), thick=0.045, dens=1.2)
        for i, q in enumerate((-46, -30, -15, 0, 15, 30, 46)):
            y = 3.12 + 0.72 * (abs(q) / 80) ** 1.6 - 0.085
            p, n = self.ch(y, q, 0.075)
            big = 1.45 if q == 0 else 1.0
            bb = self.rigid(p, self.chest_skin)
            self.lathe(f"bell{i}", p - V(0, 0.075 * big, 0) + n * 0.02, [(yy * big, rr * big) for yy, rr in ((-0.055, 0.04), (-0.02, 0.066), (0.02, 0.066),
                       (0.05, 0.045), (0.075, 0.018))], "nail", "bell", bb, "Dzwonki", 7, caps=(-0.066 * big, None), share="bell", dens=2.0)
        # brow: a woven strap with tassels over the horse's forehead
        ts = np.linspace(-0.86, 0.86, 11)
        rows, nn = [], []
        for s, o in ((0.80, 0.045), (0.87, 0.055), (0.94, 0.045)):
            p, n = self.fc(s, ts, o)
            rows.append(p)
            nn.append(n)
        st.plate("brow", np.array(rows), "felt", "breast", self.b_head, "Naczolek", np.array(nn), thick=0.035, dens=1.2)
        self.tassels("bt", rows[0], nn[0], self.b_head, "Naczolek", 0.115, ln=0.20, seed=20)

    def signature(self):
        p = self.st.m.pos
        self.b_load = L.point_bind(self.st, V(0, 3.6, 0.95), self.croup_skin & (np.abs(p[:, 0]) < 0.45), 60)
        a = VARIANT != "v1b"
        self.croup_rug(0.72 if a else 0.60)
        self.front()
        self.yoke() if a else self.bales()

    def build(self):
        self.signature()
        self.saddle()
        self.fleece()
        return self.st


CLOSE = [("zwiniety namiot, garnek, latarnia", 158, 26, (0, 3.2, 0.9), 4.2),
         ("latarnia", 120, 14, (1.3, 2.30, 0.9), 2.4),
         ("garnek", 235, 14, (-1.3, 2.5, 0.9), 2.2),
         ("siodlo i waga na tybince", 76, 18, (0.3, 3.6, -0.4), 2.9),
         ("strzemie, derka, sakwa", 66, 12, (0.9, 2.65, -1.1), 2.6),
         ("strzemie od przodu", 28, 14, (0.9, 2.95, -1.3), 2.2),
         ("lina i derka pod popregiem", 262, 12, (-0.7, 3.0, 0.3), 2.4),
         ("naczolek i napiersnik z dzwonkami", 24, 10, (0, 4.0, -2.2), 3.4)]
CFG = dict(riders=("zelazny_lord", "straznik_lasu", "wladca_nocy"), hangs=("Juki", "Garnek", "Latarnia", "Sprzet"), close=CLOSE)

if __name__ == "__main__":
    import lux_board as B
    B.NOT_WORN = (*B.NOT_WORN, "Garnek", "Latarnia", "Dzwonki", "Sprzet")
    if "--variant" in sys.argv:
        VARIANT = sys.argv[sys.argv.index("--variant") + 1]
    run(Merchant, styles, "gear_mountskin_dapple", "Kupiecki juk", "art/mounts/gear/gear_mountskin_dapple.glb", "v3", **CFG)
