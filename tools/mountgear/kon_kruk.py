"""Kruczy (postac.kon_kruk, mountskin_raven): the black courier horse of a raven order.
Signature: a raven's tail over the hindquarters. Long feathers cut of black leather, each on a silver quill, fan out from under a
croup cloth; the longest leave the horse and end past the rider's cape on both sides (|x| to 1.79, below y 3.3). On the cloth a raven
in flight in silver thread. Small things: a carved raven sits on the pommel, a letter case and a sealed packet behind the saddle,
feathers tied into the mane and the tail, moon plates on the harness, a small wing over each stirrup's cloth.
Three darks, not one: warm black-brown leather worn at its edges, blue-black wool, near black vanes that are silver only at their tips.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_kruk.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

The coat on the boards is the game's own: `raven_coat` multiplies the horse's texture as Logic/Mounts.coatTint does."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import K, P, ZL, base_styles, lay_light_rim, lay_tooled, leather, run, steel  # noqa: E402
from kon_kupiec import Merchant, cloth, lay_road_dust, noise  # noqa: E402
from kon_laki import ClothMap  # noqa: E402

COAT, HORSE = (0x24, 0x22, 0x1E), (0x6B, 0x4A, 0x2B)  # Data/Cosmetics mountskin_raven base; Data/Mounts mount_horse base
SILVER, SILVER_D, SILVER_E = "#AEB6C0", "#6E7681", "#E2E7EC"
CHARCOAL, INK, VANE, VANE_L = "#2A1E17", "#171820", "#14161D", "#2C3140"
WORN = "#7C5B43"  # leather rubbed at its edges
VARIANT = "v3"

for _s, _p in (("satin", (0.56, 0.0, 0.0, 0.0)), ("silver", (0.36, 0.62, 0.0, 0.0)), ("wood", (0.50, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
MAPS = {}


# ---------------------------------------------------------------------------------------------------------- paint
def lay_warm(gain=1.0, tint=(1.17, 0.97, 0.82)):
    """Black-brown hide: the base's light and wear in one warm hue. What is already silver (bluer than red) keeps its colour."""
    def f(cv):
        k = smooth(-0.015, 0.015, cv.img[..., 0] - cv.img[..., 2])[..., None]
        g = cv.img.mean(-1) * gain * 0.80
        cv.img = (cv.img * (1 - k) + np.clip(g[..., None] * np.array(tint, np.float32), 0, 1) * k).astype(cv.img.dtype)
    return f


def warm(st, gain=1.0, col=None, **kw):
    st = dict(st)
    if col:
        st["col"] = col
    st["layers"] = list(st.get("layers", ())) + [lay_warm(gain, **kw)]
    return st


def lay_feather(col=VANE, sheen=VANE_L, rim=0.020, quill=0.019, seed=1, tip=0.05, bright=0.95):
    """One leather feather (V 0 = its root, 1 = its tip): barbs cut slantwise, one vane in the light and one in the shade, a few splits
    in the edge, a silver quill that thins toward the tip, a thin silver binding round the edge, rubbed off in places."""
    def f(cv):
        r = np.random.default_rng(seed)
        n, m = noise(cv, 0.09, seed), noise(cv, 0.018, seed + 1)
        x, y = cv.su, cv.sv
        a = np.abs(x)
        half = cv.W * 0.5
        e = np.abs(cv.U - 0.5) * 2
        cv.img = L.mix(cv.img, sheen, np.clip(np.where(x > 0, 0.55, 0.06) * np.exp(-((e - 0.52) / 0.30) ** 2) + 0.12 * n, 0, 0.8))
        q = (y - a * 1.5) / 0.021
        b = 0.5 + 0.5 * np.sin(q * 2 * math.pi + 3.0 * n)
        cv.mul(0.88 + 0.13 * b + 0.12 * m)
        cv.mul(1 - 0.35 * np.exp(-((a - quill * 1.7) / 0.014) ** 2))  # shade beside the quill
        cv.mul(0.66 + 0.30 * smooth(0.55, 0.95, cv.V))  # dark at the root and down its middle: the silver is for the tips
        for _ in range(5):  # splits: the barbs part at the edge
            s, y0, w = r.choice([-1, 1]), r.uniform(0.25, 0.92) * cv.H, r.uniform(0.006, 0.011)
            k = np.exp(-((y - a * 1.5 - (y0 - half * 1.5)) / w) ** 2) * (x * s > 0) * smooth(0.45, 0.75, e)
            cv.img = L.mix(cv.img, "#0A0B0F", k * 0.9)
            cv.hgt = cv.hgt - 0.7 * k
        d = np.minimum(half - a, cv.H - y)
        k = (1 - smooth(rim * 0.8, rim * 1.15, d)) * smooth(0.06, 0.16, cv.V)
        cv.mul(1 - 0.45 * np.exp(-((d - rim * 1.6) / (rim * 0.5)) ** 2))
        end = 0.40 + 0.60 * smooth(0.62, 0.92, cv.V)
        cv.img = L.mix(cv.img, SILVER, k * np.clip(bright + 0.25 * n, 0.12, 1) * end)
        cv.img = L.mix(cv.img, "#D2D9E1", (1 - smooth(tip * 0.7, tip, cv.H - y)) * 0.9)
        w = quill * (1.15 - 0.80 * cv.V)
        k = 1 - smooth(w * 0.75, w * 1.1, a)
        cv.img = L.mix(cv.img, SILVER_D, k * end)
        cv.img = L.mix(cv.img, SILVER_E, np.exp(-((x - w * 0.25) / (w * 0.35)) ** 2) * 0.7 * end ** 2)
        cv.hgt = cv.hgt + 0.14 * b + 1.3 * k
    return f


def lay_quill(cv):
    n = noise(cv, 0.03, 4)
    cv.mul(0.92 + 0.14 * n)
    for v in (0.05, 0.11, 0.17):  # wound with wire at its root
        cv.mul(1 - 0.55 * np.exp(-((cv.V - v) / 0.012) ** 2))
    cv.img = L.mix(cv.img, "#D2D9E1", smooth(0.62, 0.90, cv.V) * 0.9)
    cv.img = L.mix(cv.img, SILVER_E, np.exp(-((cv.U - 0.5) / 0.16) ** 2) * 0.35)


FINGERS = (((0.50, 0.42), (1.00, 0.36), 0.036), ((0.50, 0.38), (1.00, 0.13), 0.038), ((0.46, 0.34), (0.92, -0.10), 0.038),
           ((0.37, 0.28), (0.76, -0.30), 0.038), ((0.27, 0.21), (0.55, -0.41), 0.037), ((0.16, 0.12), (0.34, -0.42), 0.035))


def raven(d, at):
    """The order's mark: a raven in flight seen from above, its head turned; x -1..1 wing to wing, y up toward its head."""
    def fill(*q):
        d.polygon([at(*p) for p in q], fill=255)
    for s in (-1, 1):
        fill(*[(s * x, y) for x, y in ((0.03, 0.20), (0.16, 0.31), (0.32, 0.43), (0.46, 0.46), (0.58, 0.41), (0.50, 0.34), (0.38, 0.26), (0.24, 0.17),
                                       (0.10, 0.05), (0.03, -0.10))])
        for a, b, w in FINGERS:  # every feather alone, cloth between them: from afar the wing is a hand, not a patch
            a, b = np.array(a), np.array(b)
            t = unit(b - a)
            n = np.array([-t[1], t[0]]) * w
            fill(*[(s * q[0], q[1]) for q in (a + n * 0.7, a + (b - a) * 0.62 + n, b, a + (b - a) * 0.62 - n, a - n * 0.7)])
    fill((-0.075, 0.24), (-0.055, 0.40), (-0.01, 0.48), (0.055, 0.475), (0.095, 0.44), (0.225, 0.40), (0.10, 0.385), (0.075, 0.24), (0.10, 0.02),
         (0.06, -0.20), (-0.06, -0.20), (-0.10, 0.02))
    fill((-0.05, -0.16), (0.05, -0.16), (0.21, -0.50), (0.13, -0.50), (0.105, -0.585), (0.045, -0.56), (0.0, -0.64), (-0.045, -0.56),
         (-0.105, -0.585), (-0.13, -0.50), (-0.21, -0.50))


def raven_lines(d, at):
    w = max(1, int(0.016 * at.s))
    for s in (-1, 1):
        for a, b in (((0.10, 0.17), (0.50, 0.33)), ((0.02, -0.24), (0.10, -0.53))):
            d.line([at(s * a[0], a[1]), at(s * b[0], b[1])], fill=255, width=w)


def mask_of(cv, fn, x, y, s):
    """A drawing stamped on a cloth: `x`, `y` = every pixel's place in the drawing's own frame (-1..1), `s` = studs a unit."""
    from PIL import Image, ImageDraw
    n = 640
    im = Image.new("L", (n * 2, n * 2), 0)

    def at(a, b):
        return n + a * n * 0.98, n - b * n * 0.98
    at.s = n
    fn(ImageDraw.Draw(im), at)
    T = np.asarray(im, np.float32) / 255
    T = K.blur(T, max(0.8, n / (s * cv.ppu) * 0.45))
    i, j = np.clip((n - y * n * 0.98).astype(int), 0, 2 * n - 1), np.clip((n + x * n * 0.98).astype(int), 0, 2 * n - 1)
    return T[i, j]


def lay_wool(seed=1, pale="#4A5162", dark="#1C1E26"):
    """Fulled black wool: slate where the nap is worn, a twill under it."""
    def f(cv):
        n, m, q = noise(cv, 0.22, seed), noise(cv, 0.06, seed + 1), noise(cv, 0.015, seed + 2)
        cv.img = L.mix(cv.img, pale, smooth(0.40, 0.90, n + 0.25 * m) * 0.45)
        cv.img = L.mix(cv.img, dark, (1 - smooth(0.10, 0.45, n + 0.2 * m)) * 0.55)
        t = np.sin((cv.su + cv.sv) / 0.020 * math.pi)
        cv.mul(0.92 + 0.05 * t + 0.16 * q)
        cv.hgt = cv.hgt + 0.12 * t + 0.35 * q
    return f


def silver_cord(cv, d, o, w=0.012, s=None):
    s = cv.su + cv.sv if s is None else s
    c = np.clip(np.exp(-((d - o) / w) ** 2) * 1.15, 0, 1)
    cv.mul(1 - 0.45 * np.exp(-((d - o) / (w * 2.4)) ** 2) * (1 - c))
    cv.img = L.mix(cv.img, SILVER, c * (0.72 + 0.28 * np.sin(s / 0.024 * 2 * math.pi)))
    cv.hgt = cv.hgt + 1.0 * c


def lay_crest(cv):
    """The croup cloth: a silver cord along its edge, small moons between two lines, the raven in the middle, all in thread."""
    lay_wool(31)(cv)
    M = MAPS["crest"]
    side = np.minimum(M.read(cv, M.left), M.read(cv, M.right))
    r = M.read(cv, M.top)
    d = np.minimum(r, side)
    s = np.where(r < side, M.read(cv, M.left), M.read(cv, M.up))
    band = 1 - smooth(0.135, 0.142, d)
    cv.img = L.mix(cv.img, INK, band * 0.85)
    silver_cord(cv, d, 0.030, 0.016, s)
    silver_cord(cv, d, 0.142, 0.010, s)
    x, y = (np.modf(s / 0.17 + 50)[0] - 0.5) * 0.17, d - 0.086
    k = (1 - smooth(0.030, 0.036, np.hypot(x, y))) * smooth(0.022, 0.028, np.hypot(x - 0.016, y + 0.004))
    size = 0.68
    k = k * smooth(0.17, 0.20, np.abs(M.read(cv, M.left) - M.read(cv, M.right)) / 2)  # (the raven's tail crosses the band)
    cv.img = L.mix(cv.img, SILVER, k * 0.75)
    x = (M.read(cv, M.left) - M.read(cv, M.right)) / 2
    y = r - 0.055 - 0.64 * size
    a, li = (mask_of(cv, fn, x / size, y / size, size) for fn in (raven, raven_lines))
    n = noise(cv, 0.014, 61)
    st = 0.80 + 0.17 * np.sin((np.abs(x) * 0.7 - y) / 0.015 * math.pi) + 0.14 * n
    cv.mul(1 - 0.5 * np.clip(K.blur(a, cv.ppu * 0.03) * 1.6, 0, 1) * (1 - a))
    cv.img = cv.img * (1 - a[..., None]) + np.clip(P.hexf("#A9B1BD") * st[..., None], 0, 1) * a[..., None]
    cv.img = L.mix(cv.img, "#3A4256", li * a * 0.9)
    cv.hgt = cv.hgt + 1.1 * a - 0.8 * li * a


def lay_flank(cv):
    """The blanket under the stirrup: wool, a silver cord and a line of moons above the feathered hem (V 0 = the hem)."""
    lay_wool(21)(cv)
    d = np.minimum(cv.sv, 9)
    silver_cord(cv, d, 0.10, 0.013, cv.su)
    silver_cord(cv, d, 0.235, 0.009, cv.su)
    x, y = (np.modf(cv.su / 0.20 + 50)[0] - 0.5) * 0.20, d - 0.167
    k = (1 - smooth(0.036, 0.042, np.hypot(x, y))) * smooth(0.026, 0.032, np.hypot(x - 0.018, y - 0.006))
    cv.img = L.mix(cv.img, SILVER, k * 0.85)


def lay_moon(phase, worn=3):
    """A silver plate with a phase of the moon (0 new .. 0.5 full .. 1 new). U goes round it, V from the rim to the middle."""
    def f(cv):
        n, m = noise(cv, 0.04, worn), noise(cv, 0.012, worn + 1)
        r, a = 1 - cv.V, cv.U * 2 * math.pi
        x, y = r * np.cos(a), r * np.sin(a)
        rim = smooth(0.78, 0.82, r)
        w = np.sqrt(np.clip(0.60 - y ** 2, 0, None))
        t = math.cos(phase * 2 * math.pi)
        lit = np.where(phase <= 0.5, x > t * w, x < -t * w) * (np.hypot(x, y) < 0.76)
        k = K.blur(lit.astype(np.float32), 1.2)
        cv.img = L.mix(cv.img, "#1B1F2B", (1 - rim) * (1 - k) * 0.95)
        cv.img = L.mix(cv.img, SILVER_E, k * (1 - rim) * np.clip(0.75 + 0.3 * n, 0, 1))
        cv.img = L.mix(cv.img, SILVER_D, k * (m > 0.62) * 0.5)
        cv.img = L.mix(cv.img, SILVER_E, np.exp(-((r - 0.90) / 0.04) ** 2) * 0.7)
        cv.mul(1 - 0.5 * np.exp(-((r - 0.77) / 0.025) ** 2))
        cv.hgt = cv.hgt + 0.8 * k + 1.0 * rim
    return f


def lay_silver(seed=1):
    """Old silver: pale where it is touched, near black in the hollows."""
    def f(cv):
        n, m = noise(cv, 0.05, seed), noise(cv, 0.015, seed + 1)
        cv.img = L.mix(cv.img, "#3E444E", np.clip((n - 0.30) * 1.2 + 0.3 * m, 0, 0.75))
        cv.img = L.mix(cv.img, SILVER_E, np.exp(-(np.minimum(cv.sv, cv.H - cv.sv) / 0.014) ** 2) * 0.55)
    return f


def lay_carved(seed=1):
    """The carved bird: bog oak, knife cuts for feathers, rubbed grey by the hand that rests on it. (V 0 = the tail, 1 = the head.)"""
    def f(cv):
        n, m = noise(cv, 0.05, seed), noise(cv, 0.012, seed + 1)
        i = np.floor(cv.V * 11)
        x = np.modf(cv.U * 9 + 0.5 * (i % 2) + 9)[0] - 0.5
        y = cv.V * 11 - i
        k = np.exp(-((y - 0.15 - 1.6 * x ** 2) / 0.10) ** 2)
        cv.mul(0.85 + 0.25 * y + 0.12 * m)
        cv.img = L.mix(cv.img, "#8E97A6", k * 0.55 + np.clip(0.30 * n * np.exp(-((cv.U - 0.25) / 0.2) ** 2), 0, 0.3))
        cv.hgt = cv.hgt + 0.7 * k
    return f


def lay_paper(cv):
    n, m = noise(cv, 0.06, 7), noise(cv, 0.014, 8)
    cv.mul(0.86 + 0.16 * n + 0.08 * m)
    cv.img = L.mix(cv.img, "#6B5E48", np.exp(-(np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge) / 0.018) ** 2) * 0.7)
    for v in (0.35, 0.62):
        cv.mul(1 - 0.35 * np.exp(-((cv.V - v) / 0.02) ** 2))
    cv.img = L.mix(cv.img, "#20232C", np.exp(-((cv.U - 0.5) * cv.W / 0.012) ** 2))


def lay_seal(cv):
    n = noise(cv, 0.02, 3)
    r = 1 - cv.V
    cv.mul(0.85 + 0.2 * n)
    cv.img = L.mix(cv.img, "#7E8BB4", np.exp(-((r - 0.72) / 0.07) ** 2) * 0.7)
    cv.mul(1 - 0.4 * np.exp(-((r - 0.55) / 0.06) ** 2))


# the mark on the flaps: a feather laid across a crescent (x 0..1 toward the head, y 0..1 up)
def quillmoon(d, at):
    def arc(cx, cy, r, a0, a1, n=26):
        return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]
    d.polygon([at(*p) for p in arc(0.46, 0.5, 0.46, 52, 308) + arc(0.60, 0.5, 0.37, 291, 69)], fill=255)
    c = np.array([(0.18, 0.06), (0.36, 0.26), (0.56, 0.48), (0.78, 0.72), (0.98, 0.97)])
    w = np.array([0.010, 0.085, 0.125, 0.105, 0.0])
    n = unit(np.array([-0.95, 0.80]))
    d.polygon([at(*p) for p in [q + n * k for q, k in zip(c, w)] + [q - n * k for q, k in zip(c[::-1], w[::-1])]], fill=255)


def quillmoon_lines(d, at):
    w = max(1, int(0.014 * at.s))
    d.line([at(0.12, 0.0), at(0.30, 0.19), at(0.56, 0.48), at(0.94, 0.92)], fill=255, width=int(w * 1.5))
    for k in np.linspace(0.30, 0.86, 7):
        x, y = 0.12 + 0.82 * k, 0.92 * k
        d.line([at(x, y), at(x - 0.075, y + 0.115)], fill=255, width=w)
        d.line([at(x, y), at(x + 0.115, y - 0.035)], fill=255, width=w)


def styles():
    st = base_styles(CHARCOAL, INK, motif=lambda front: lay_tooled(front, quillmoon, quillmoon_lines, box=(-0.25, 0.17, 0.10, 0.76),
                                                                   raised="#8A92A1", ground="#0D0E12"))
    for sd in (-1, 1):
        st["flap%d" % sd] = warm(st["flap%d" % sd], 0.95, "#3A291F")
    st["flap"] = warm(st["flap"], 0.85, "#38281E")
    for k, c, g in (("seat", "#36261C", 0.85), ("padded", "#36261C", 0.85), ("strap", "#2A1D16", 0.95), ("knee", "#3A291F", 0.90),
                    ("leathers", "#38281E", 0.90), ("hanger", "#38281E", 0.90), ("skirt", "#271B14", 0.9), ("bowrim", "#2E2018", 0.95)):
        st[k] = warm(st[k], g, c)
    st["cantle"] = warm(leather("#33241B", 31, layers=[lay_cantle, lay_light_rim(0.055, WORN)], stitch=False, rub=0.25, rub_col="#6E4F38"))
    st["pommel"] = warm(leather("#33241B", 32, layers=[lay_light_rim(0.055, WORN)], stitch=False, rub=0.35, rub_col="#6E4F38"))
    st["stirrup"] = steel(20, dents=1, wear=10, col="#59616C")
    st["nail"] = cloth(SILVER, [lay_silver(5)], weave=0.0, fold_amount=0.0)
    plain = dict(weave=0.0, fold_amount=0.0, mottle=0.0, slub=0.0)
    st["rug"] = cloth("#2B2E39", [lay_flank, lay_road_dust(0.20, col="#5B564F"), ZL.lay_wear(0.12, 0.10)], **plain)
    st["crest"] = cloth("#2B2E39", [lay_crest, ZL.lay_wear(0.10, 0.08)], **plain)
    st["under"] = cloth("#20222B", [lay_wool(41)], **plain)
    for i in range(3):
        st["lot%d" % i] = cloth((VANE, "#101218", "#191C25")[i], [lay_feather(seed=11 + i * 7, rim=0.011, quill=0.009, tip=0.15, bright=0.38)], **plain)
        st["cov%d" % i] = cloth(("#171A21", "#12141A", "#1D2029")[i], [lay_feather(seed=51 + i * 7, rim=0.0085, quill=0.006, tip=0.050, bright=0.36)], **plain)
    st["lotb"] = cloth("#1C1F29", [lay_feather("#14161D", "#262B38", rim=0.010, quill=0.008, seed=91, bright=0.25)], **plain)
    st["quill"] = cloth("#4A515C", [lay_quill], **plain)
    st["silver"] = cloth("#98A0AC", [lay_silver(9)], **plain)
    for i, ph in enumerate((0.13, 0.25, 0.5, 0.75, 0.87)):
        st["moon%d" % i] = cloth(SILVER, [lay_moon(ph, 3 + i)], **plain)
    st["breast"] = warm(leather("#33241B", 12, layers=[lay_light_rim(0.040, WORN), L.lay_stitches((0.058,), seed=3)], stitch=False, rub=0.25,
                                rub_col="#6E4F38"), 1.0)
    st["carved"] = cloth("#2A2B31", [lay_carved(3)], **plain)
    st["beak"] = cloth("#8C95A2", [lay_silver(13)], **plain)
    st["round"] = warm(leather("#2E2018", 15, stitch=False, rub=0.2), 1.0)
    st["case"] = warm(leather("#4A3425", 14, layers=[L.lay_stitches((0.05,), seed=9), L.lay_ridges(3, 9, 0.2, 0)], stitch=False, rub=0.4, rub_col=WORN), 1.0)
    st["paper"] = cloth("#B8AC92", [lay_paper], **plain)
    st["seal"] = cloth("#38456E", [lay_seal], **plain)
    return st


def lay_cantle(cv):
    """The back board: a thin crescent inlaid in silver over a line of stitches."""
    x, y = cv.su, cv.sv - cv.H * 0.56
    q = np.hypot(x, y)
    k = (1 - smooth(0.150, 0.156, q)) * smooth(0.138, 0.144, np.hypot(x, y - 0.050))
    n = noise(cv, 0.04, 8)
    cv.mul(1 - 0.5 * np.exp(-((q - 0.165) / 0.012) ** 2))
    cv.img = L.mix(cv.img, SILVER_E, k * np.clip(0.8 + 0.3 * n, 0, 1))
    cv.hgt = cv.hgt + 0.9 * k


# ---------------------------------------------------------------------------------------------------------- the set
class Raven(Merchant):
    CANTLE, POMMEL, BOW_SLOT = (3.94, 0.54, 9), (3.94, 0.40, 10), "hide"

    count = 0

    def feather(self, path, nrm, half, style, bind, part, back=False, quill=False, fold=0.022, share=None, bow=None, dens=1.0, slot="satin"):
        """A feather along `path` (root first), `nrm` its face. Broadest past the middle, a blunt point, the vanes a little below the
        quill. `back`: its underside too, for those that stand clear; `quill`: the quill as a rod of silver on it."""
        path = np.asarray(path, float)
        nrm = unit(np.broadcast_to(np.asarray(nrm, float), path.shape))
        m = len(path)
        self.count += 1
        t = unit(np.gradient(path, axis=0))
        nrm = unit(nrm - t * (nrm * t).sum(-1, keepdims=True))
        x = np.cross(t, nrm)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        s /= s[-1]
        w = half * np.interp(s, (0, 0.12, 0.45, 0.70, 0.86, 0.95, 1.0), (0.34, 0.62, 0.95, 1.0, 0.80, 0.46, 0.05) if bow is None else bow)
        lean = 0.10 * half * np.sin(s * math.pi)  # (one vane a little broader)
        L0, R0 = path - x * (w - lean)[:, None] - nrm * fold, path + x * (w + lean)[:, None] - nrm * fold
        rows = np.stack([L0, path, R0], 1)
        mid = path.mean(0) - nrm.mean(0) * 5
        p = self.st.grid(f"feather{self.count}", rows, slot, style, bind, part, uv="norm", inside=mid, share=share or style, dens=dens)
        p.turned = np.ones(m * 3, bool) if part in ("Lotki", "Ozdoby") else np.zeros(m * 3, bool)
        p.tube_path = [L.vec(q) for q in path - nrm * 0.08]  # (a face looks away from its own stretch of the path: the feathers twist)
        if back:
            b = rows - nrm[:, None] * 0.012
            p = self.st.grid(f"featherb{self.count}", b[:, ::2] if fold < 0.03 else b, "satin", "lotb", bind, part, uv="norm",
                             inside=path.mean(0) + nrm.mean(0) * 5, share="lotb", dens=0.45)
            p.turned = np.ones(len(p.rows) * len(p.rows[0]), bool)
            p.tube_path = [L.vec(q) for q in path + nrm * 0.08]
        if quill:
            k = np.interp(s, (0, 0.2, 1.0), (0.020, 0.018, 0.006))
            r = np.stack([path - x * k[:, None] - nrm * 0.004, path + nrm * k[:, None] * 1.1, path + x * k[:, None] - nrm * 0.004], 1)[:-1]
            p = self.st.grid(f"quill{self.count}", r, "silver", "quill", bind, part, uv="norm", inside=mid, share="quill", dens=1.2)
            p.turned = np.ones(len(r) * 3, bool)
            p.tube_path = [L.vec(q) for q in path - nrm * 0.08]

    # ------------------------------------------------------------------------------------------------ the raven's tail
    # the tips of the long feathers, from beside the horse's tail round to the flank (|x|, y, z)
    TIPS = {"v1a": ((0.40, 2.74, 2.34), (0.72, 2.42, 2.32), (1.04, 2.20, 2.23), (1.33, 2.10, 2.08), (1.55, 2.14, 1.90), (1.70, 2.30, 1.70),
                    (1.78, 2.54, 1.50), (1.79, 2.80, 1.28)),
            # v1b: two folded wings, all the feathers lie one way, back and down along the flank
            "v1b": ((1.00, 3.02, 2.62), (1.14, 2.84, 2.50), (1.26, 2.66, 2.34), (1.36, 2.48, 2.16), (1.44, 2.32, 1.96), (1.49, 2.18, 1.74),
                    (1.50, 2.08, 1.50), (1.47, 2.02, 1.24))}
    WIDE = 0.185  # half the width of a long feather

    def clear(self, path, nrm, half, a, b):
        """Lifts a feather's line off the hindquarters, `a` at its root to `b` further down, where the thigh swells in the gallop."""
        path = path.copy()
        t = unit(np.gradient(path, axis=0))
        x = np.cross(t, unit(nrm)) * half
        for _ in range(4):
            add = np.zeros_like(path)
            for i, p in enumerate(path):
                need = a + (b - a) * min(i / 5, 1)
                for q, k in ((p, 1.0), (p - x[i], 0.8), (p + x[i], 0.8)):
                    at, n, _, d = self.skin_bvh.find_nearest(L.Vector(q.tolist()))
                    n = np.array(n)
                    d = (q - np.array(at)) @ n if L.parity_inside(self.skin_bvh, L.Vector(q.tolist())) else d
                    if need * k - d > np.linalg.norm(add[i]):
                        add[i] = n * (need * k - d)
            if not add.any():
                break
            path += add
            path[2:-1] = path[2:-1] * 0.6 + (path[1:-2] + path[3:]) * 0.2
        return path

    def fan(self):
        """Three tiers of feathers over a dark cloth: short coverts from under the crest cloth, a longer row, then the long ones that leave
        the horse. Every tier lies on the one below it like tiles."""
        st, r = self.st, np.random.default_rng(3)
        tips = self.TIPS.get(VARIANT, self.TIPS["v1a"])
        n = len(tips)
        # the cloth under them: closes every gap
        vs, ts = np.linspace(0.03, 0.90, 9), np.linspace(-0.93, 0.93, 13)
        P0, N = self.cr(vs[:, None], ts[None], 0.016)
        st.plate("under", P0, "felt", "under", self.b_croup, "Plaszcz", N, thick=0.02, sides="tlr", uv="norm", dens=0.4)
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            for i in range(n):
                q = (i + 0.35) / n
                a, na = self.cr(0.72 - 0.36 * q ** 2, (0.18 + 0.42 * q) * sd, 0.035 + 0.006 * (i % 2))
                b, nb = self.cr(0.90 - 0.42 * q ** 2, (0.26 + 0.44 * q) * sd, 0.040 + 0.006 * (i % 2))
                tip = np.array(tips[i]) * m
                t0 = unit(b - a)
                ln = np.linalg.norm(tip - b)
                h = np.linspace(0, 1, 9)[1:, None]
                t1 = unit(unit(tip - b) + V(0.30 * sd, 0.10, 0.10))
                c = (b * (2 * h ** 3 - 3 * h ** 2 + 1) + t0 * ln * 0.9 * (h ** 3 - 2 * h ** 2 + h) + tip * (3 * h ** 2 - 2 * h ** 3)
                     + t1 * ln * 0.9 * (h ** 3 - h ** 2))
                path = np.vstack([a, b, c])
                up = unit(np.cross(unit(tip - b), unit(np.array(tips[max(i - 1, 0)]) - np.array(tips[min(i + 1, n - 1)])) * m))
                up = up * np.sign(up @ (nb + V(0, 0.3, 0)))
                up = unit(up + V(0.15 * sd, 0.30, 0.85) * 1.6 * max(0, 1 - i / 2.5))  # (beside the horse's tail they face back, or they roll up)
                k = np.linspace(0, 1, len(path))[:, None] ** 0.7
                nn = unit(np.array([na, nb] + [nb] * 8) * (1 - k) + up * k)
                path = self.clear(path, nn, self.WIDE, 0.050, 0.110)
                own = self.rigid(b, self.croup_skin)

                def bind(pos, own=own):
                    return self.b_load(pos) * 0.45 + own(pos) * 0.55
                bind.keep = self.croup_skin
                self.feather(path, nn, self.WIDE * (1.0 - 0.10 * abs(q - 0.55)), "lot%d" % ((i * 2 + (sd > 0)) % 3), bind, "Lotki", back=True, quill=True, dens=1.7)
        # two rows of coverts
        for j, (k, v0, v1, t0, t1, w, off) in enumerate(((14, 0.66, 0.98, 0.66, 1.00, 0.165, 0.045), (12, 0.60, 0.90, 0.57, 0.86, 0.165, 0.062))):
            for i in range(k):
                q = -1 + 2 * (i + 0.5) / k
                if j == 0 and abs(q) < 0.10:  # the horse's own tail starts here
                    continue
                e = 1 + r.uniform(-0.05, 0.05)
                h = np.linspace(0, 1, 7)
                va = v0 - 0.34 * q ** 2 + (0.74 - v0) * math.exp(-(q / 0.32) ** 2)  # (in the middle only their tips go under the cloth)
                vb = min((v1 - 0.38 * q ** 2) * e, 1.0)
                p, nn = self.cr(va + (vb - va) * h, (t0 + (t1 * e - t0) * h) * np.sign(q) * abs(q) ** 0.95, (off + 0.008 * (i % 2) + 0.055 * h ** 1.5) * (1 - 0.78 * math.exp(-(q / 0.32) ** 2)))  # (low in the middle: long capes rest there)
                self.feather(p, nn, w, "cov%d" % int(r.integers(3)), self.b_croup, "Plaszcz", dens=1.9)
        # the cloth with the crest
        vs, ts = np.linspace(0.02, 0.75, 9), np.linspace(-0.60, 0.60, 13)
        P0, N = self.cr(vs[:, None] * (1 - 1.05 * ts[None] ** 2 * smooth(0.1, 0.75, vs)[:, None]), ts[None], (0.145 - 0.08 * smooth(0.30, 0.02, vs)[:, None]) * (1 - np.exp(-(ts / 0.30) ** 2)[None] * (0.60 * smooth(0.22, 0.45, vs) + 0.23 * smooth(0.45, 0.62, vs))[:, None]))
        st.plate("crest", P0, "felt", "crest", self.b_croup, "Plaszcz", N, thick=0.05, sides="tlr", uv="norm", dens=1.5)
        for sd in (-1, 1):  # at the hips, where the long feathers are gathered: a big crescent on a leather round
            p, n = self.cr(0.50, 0.66 * sd, 0.185)
            b = self.rigid(p, self.croup_skin)
            self.lathe(f"hip{sd}", p, ((-0.06, 0.175), (-0.01, 0.175), (0.0, 0.155), (0.004, 0.003)), "hide", "round", b, "Ozdoby", 11, axis=n, share="hip", inside=p - n)
            self.crescent(p, n, V(0, 1, 0.3), 0.130, b, "Ozdoby", wide=0.42)

    # ------------------------------------------------------------------------------------------------ silver
    def moon(self, p, n, s, k, bind, part, turn=0.0):
        """A round plate with a phase of the moon (`k` 0..4), its rim bevelled."""
        n = unit(n)
        a = unit(np.cross(V(0, 1, 0), n))
        b = np.cross(n, a)
        rows = [[p + n * h * s + (a * math.cos(q + turn) + b * math.sin(q + turn)) * s * r for q in np.linspace(0, 2 * math.pi, 11)[:-1]]
                for h, r in ((-0.12, 1.0), (0.16, 0.97), (0.22, 0.80), (0.24, 0.004))]
        self.count += 1
        self.st.grid(f"moon{self.count}", np.array(rows), "silver", "moon%d" % k, bind, part, closed=True, uv="norm", inside=p - n * 2,
                     share="moon%d" % k, dens=1.8)

    def crescent(self, p, n, up, s, bind, part, wide=0.36):
        """A crescent of silver, horns along `up`, ridged down its middle."""
        n = unit(n)
        up = unit(up - n * (up @ n))
        x = np.cross(up, n)
        a = np.radians(np.linspace(-128, 128, 9)) - math.pi / 2
        w = np.cos(np.linspace(-1, 1, 9) * math.pi / 2) ** 0.75 * wide + 0.02
        ring = lambda r, h: p + ((x * np.cos(a)[:, None] + up * np.sin(a)[:, None]) * r[:, None] + n * h) * s  # noqa: E731
        o = np.ones(9)
        rows = np.array([ring(o, -0.10), ring(o, 0.05), ring(o - w * 0.45, 0.16), ring(o - w, 0.05), ring(o - w, -0.10)])
        self.count += 1
        self.st.grid(f"crescent{self.count}", rows, "silver", "silver", bind, part, uv="norm", inside=p - n * 2, share="crescent", dens=1.4)

    # ------------------------------------------------------------------------------------------------ cloth over the old stirrup
    def bag(self, sd, bind):
        """A small wing over the place where the blanket swells: a moon plate, five feathers fanned back from it."""
        m = V(sd, 1, 1)

        def on(y, z, o):
            t = float(self.out(z + 0.03) - self.out(z - 0.03)) / 0.06
            n = unit(V(1, 0, -t))
            return V(float(self.out(z)), y, z) + n * o, n
        root = (2.60, -1.46)
        for i, (dy, dz) in enumerate(((-0.72, 0.03), (-0.70, 0.21), (-0.62, 0.38), (-0.51, 0.53), (-0.37, 0.65), (-0.21, 0.73))):
            h = np.linspace(0, 1, 5)
            p, n = zip(*[on(root[0] + dy * k - 0.05 * math.sin(k * math.pi) * (i / 4), root[1] + dz * k, 0.030 + 0.012 * i + 0.03 * k) for k in h])
            self.feather(np.array(p) * m, np.array(n) * m, 0.135, "cov%d" % ((i + (sd > 0)) % 3), bind, "Skrzydelko")
            self.st.pieces[-1].turned = np.ones(15, bool)
        p, n = on(root[0], root[1] + 0.03, 0.105)
        self.moon(p * m, n * m, 0.105, 2, bind, "Skrzydelko")

    def tassels(self, name, path, nrm, bind, part, step, ln=0.17, seed=0, out=None):
        """The hem: two close rows of short feathers, a longer dark one behind the first."""
        r = np.random.default_rng(60 + seed)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        k = max(2, int(round(s[-1] / 0.175)))
        at = lambda x, A: np.array([np.interp(x, s, A[:, j]) for j in range(3)])  # noqa: E731
        for j, i in [(0, i) for i in range(k)] + [(1, i) for i in range(1, k)]:
            x = (i + (0.0 if j else 0.5)) * s[-1] / k
            p, n = at(x, path), unit(at(x, nrm))
            t = unit(at(x + 0.04, path) - at(x - 0.04, path))
            d = np.cross(t, n)
            d = unit(d * np.sign(-d[1]) + V(0, 0, 0.18))
            h = (0.40 if j else 0.28) * r.uniform(0.90, 1.10)
            o = n * (-0.012 if j else 0.016 + 0.012 * (i % 2))
            b = bind(p[None])
            self.feather([p + o - d * 0.10, p + o + d * h * 0.45, p + o + d * h * 0.8 + n * 0.01, p + o + d * h], n, 0.115, "cov%d" % (1 if j else i % 3 // 2 * 2),
                         lambda pos, b=b: np.repeat(b, len(pos), 0), part, fold=0.012)
            self.st.pieces[-1].turned = np.ones(12, bool)

    # ------------------------------------------------------------------------------------------------ the front
    def front(self):
        """A breast collar with five phases of the moon, a crescent hung from the middle, throat feathers under it; a brow band with a
        crescent and a crest of feathers between the ears."""
        st = self.st
        a = np.linspace(-64, 64, 15)
        line = lambda q: 2.84 + 0.86 * (np.abs(q) / 80) ** 1.5  # noqa: E731
        for i, q in enumerate(np.linspace(-46, 46, 9)):  # the raven's shaggy throat
            h = np.array([0.02, -0.14, -0.27, -0.36]) * (1.15 - 0.35 * abs(q) / 46)
            p, n = self.ch(line(q) + h, q * (1 - 0.04 * np.arange(4)), 0.045 + 0.012 * (i % 2) + 0.012 * np.arange(4))
            self.feather(p, n, 0.125, "cov%d" % (i % 3), self.rigid(p[1], self.chest_skin), "Napiersnik", fold=0.012)
            st.pieces[-1].turned = np.ones(12, bool)
        rows, nn = zip(*[self.ch(line(a) + d, a, o) for d, o in ((-0.085, 0.075), (0, 0.095), (0.085, 0.060))])
        st.plate("breast", np.array(rows), "hide", "breast", self.b_chest, "Napiersnik", np.array(nn), thick=0.05, dens=1.2)
        for i, q in enumerate((-44, -23, 0, 23, 44)):
            p, n = self.ch(line(q), q, 0.105)
            self.moon(p, n, 0.125 if i == 2 else 0.095, i, self.rigid(p, self.chest_skin), "Napiersnik")
        p, n = self.ch(2.62, 0.0, 0.135)
        self.crescent(p, n, V(0, 1, 0), 0.115, self.rigid(p, self.chest_skin), "Napiersnik")
        b = self.b_head
        ts = np.linspace(-0.86, 0.86, 11)
        rows, nn = zip(*[self.fc(s, ts, o) for s, o in ((0.80, 0.045), (0.87, 0.055), (0.94, 0.045))])
        st.plate("brow", np.array(rows), "hide", "breast", b, "Naczolek", np.array(nn), thick=0.035, dens=1.2)
        p, n = self.fc(0.72, 0.0, 0.055)
        self.crescent(p, n, V(0, 1, 0.6), 0.135, b, "Naczolek")
        for t, s in ((-0.62, 1), (0.62, 1)):
            p, n = self.fc(0.87, t, 0.065)
            self.moon(p, n, 0.070, 2, b, "Naczolek")
        # the crest: five feathers raised between the ears, swept back
        p, n = self.fc(1.00, 0.0, 0.02)
        for i, (x, up, bk) in enumerate(((-0.26, 0.24, 0.30), (0.26, 0.24, 0.30), (-0.14, 0.36, 0.26), (0.14, 0.36, 0.26), (0.0, 0.44, 0.20))):
            h = np.linspace(0, 1, 5)[:, None]
            c = p + V(x * 0.35, -0.02, 0.012 * i) + h * V(x * 0.9, up, bk * 0.35) + h ** 2 * V(0, -0.03, bk * 0.75)
            self.feather(c, unit(V(x * 0.7, 0.30, -0.9)), 0.068, "cov%d" % (i % 3), b, "Ozdoby", back=True, fold=0.014)

    # ------------------------------------------------------------------------------------------------ small things
    def on_mane(self):
        m = self.st.m
        mane = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], L.face_mask(m, self.mane | self.neck_skin).tolist())
        a, b = V(0, 3.62, -1.18), V(0, 5.02, -2.18)

        def on(s, ang, off):
            o = a + (b - a) * s
            d = self.neck_up * math.cos(ang) + V(1, 0, 0) * math.sin(ang)
            hit = mane.ray_cast(L.Vector((o + d * 2).tolist()), L.Vector((-d).tolist()), 2)
            q = np.array(hit[0]) if hit[0] else o + d * 0.4
            return q + d * off, d
        return on

    def bead(self, p, d, r, bind, part):
        self.count += 1
        self.lathe(f"bead{self.count}", p, ((-0.045, r * 0.75), (-0.025, r), (0.025, r), (0.045, r * 0.75)), "silver", "silver", bind, part, 6, axis=d,
                   share="bead", dens=1.4)

    def mane_feathers(self):
        """Feathers braided into the mane, four a side, each under a silver bead."""
        on, hold = self.on_mane(), self.neck_skin | self.mane
        for sd in (-1, 1):
            for i, (s, a, ln) in enumerate(((0.56, 42, 0.38), (0.67, 48, 0.44), (0.78, 45, 0.36), (0.89, 50, 0.40))):
                h = np.linspace(0, 1, 5)
                pts, nn = zip(*[on(s - 0.20 * ln * k, math.radians(a + 62 * ln * k * 1.6) * sd, 0.045 + 0.02 * k) for k in h])
                pts, nn = np.array(pts), np.array(nn)
                pts[1:-1] = pts[1:-1] * 0.5 + (pts[2:] + pts[:-2]) * 0.25 + nn[1:-1] * 0.012
                b = self.rigid(pts[1], hold)
                self.feather(pts, nn, 0.075, "cov%d" % ((i + 2) % 3), b, "Ozdoby", fold=0.012)
                self.bead(pts[0] + (pts[1] - pts[0]) * 0.25 + nn[0] * 0.01, pts[1] - pts[0], 0.032, b, "Ozdoby")

    def tail_feathers(self):
        """The horse's tail held by a silver clasp under the dock, three feathers hung from it."""
        st, m = self.st, self.st.m
        P0, tail = m.pos, m.vgroup == "tail"
        q = P0[tail & (np.abs(P0[:, 1] - 2.62) < 0.10)]
        lo, hi = q.min(0), q.max(0)
        c = (lo + hi) / 2
        rx, rz = (hi[0] - lo[0]) / 2 + 0.025, (hi[2] - lo[2]) / 2 + 0.025
        b = L.point_bind(st, V(c[0], 2.62, c[2]), tail, 24)
        rows = [[V(c[0] + math.cos(t) * rx * k, 2.62 + y, c[2] + math.sin(t) * rz * k) for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
                for y, k in ((-0.050, 0.92), (-0.040, 1.0), (0.0, 1.03), (0.040, 1.0), (0.050, 0.92))]
        st.grid("clasp", np.array(rows), "silver", "silver", b, "Ozdoby", closed=True, uv="norm", inside=c * [1, 0, 1] + V(0, 2.62, 0), dens=1.3)
        z = c[2] + rz
        for x, ln in ((-0.13, 0.62), (0.13, 0.62), (0.0, 0.78)):
            h = np.linspace(0, 1, 5)[:, None]
            f = V(c[0] + x * 0.6, 2.60, z + 0.03 + (0.02 if x == 0 else 0)) + h * V(x * 1.1, -ln, 0.10)
            self.feather(f, V(x, 0.15, 1), 0.085, "lot%d" % (0 if x else 2), b, "Ozdoby", back=True, fold=0.014)
        self.moon(V(c[0], 2.62, z + 0.045), V(0, 0.1, 1), 0.10, 2, b, "Ozdoby")

    def bird(self):
        """A raven carved of bog oak on a silver perch before the pommel, over the mane: ahead of every rider's belt, clear of coat skirts."""
        st, b = self.st, self.b_saddle
        o, g = V(0, 4.88, -1.44), 0.90  # (between the belt, z -1.15, and the mane, z -1.5, in all 18 poses)
        prof = ((0.165, -0.150, 0.026, 0.010), (0.130, -0.060, 0.048, 0.024), (0.080, 0.050, 0.088, 0.070), (0.030, 0.145, 0.112, 0.102), (-0.020, 0.245, 0.104, 0.104),
                (-0.045, 0.330, 0.078, 0.082), (-0.060, 0.395, 0.070, 0.070), (-0.085, 0.450, 0.072, 0.072), (-0.130, 0.480, 0.058, 0.054))
        prof = [tuple(g * k for k in q) for q in prof]  # z, y, half width, half height
        c = np.array([o + V(0, y, z) for z, y, _, _ in prof])
        t = unit(np.gradient(c, axis=0))
        rows = []
        for q, d, (_, _, w, h) in zip(c, t, prof):
            u = np.cross(V(1, 0, 0), d)
            u = u * np.sign(u[1] * 0.4 - u[2] * -1.0 + 1e-6)
            rows.append([q + V(1, 0, 0) * w * math.cos(a) + u * h * math.sin(a) for a in np.linspace(0, 2 * math.pi, 9)[:-1]])
        st.grid("raven", np.array(rows), "wood", "carved", b, "Kruk", closed=True, uv="norm", inside=c[3], dens=2.0, caps=(None, c[-1] + t[-1] * 0.02))
        st.pieces[-1].tube_path = [L.vec(q) for q in c]
        # beak: long, heavy, bent at the tip
        p = c[-1]
        bk = [[p + V(math.cos(a) * w, dy + math.sin(a) * h, dz) for a in np.linspace(0, 2 * math.pi, 6)[:-1]]
              for dz, dy, w, h in ((0.03, -0.005, 0.040, 0.040), (-0.06, -0.012, 0.028, 0.030), (-0.115, -0.024, 0.016, 0.019))]
        st.grid("beak", np.array(bk), "silver", "beak", b, "Kruk", closed=True, uv="norm", inside=p, caps=(None, p + V(0, -0.052, -0.150)), dens=2.0)
        for sd in (-1, 1):
            # folded wing: one long feather a side; the eye; the leg down to the board
            w = np.array([(0.080, 0.300, -0.030), (0.122, 0.225, 0.030), (0.118, 0.120, 0.085), (0.080, -0.010, 0.135), (0.036, -0.135, 0.180)]) * g
            self.feather(o + w * [sd, 1, 1], np.array([(sd, 0.1, 0.0), (sd, 0.1, 0.2), (sd, 0.15, 0.45), (sd, 0.2, 0.7), (sd, 0.2, 0.8)]), 0.090, "cov1", b,
                         "Kruk", fold=0.016, bow=(0.55, 0.95, 1.0, 0.75, 0.5, 0.3, 0.05))
            e = o + V(sd * 0.066, 0.470, -0.110) * g
            st.solid(f"eye{sd}", [e + V(0, 0.018, 0), e + V(0, 0, 0.018), e - V(0, 0.018, 0), e - V(0, 0, 0.018), e + V(sd * 0.012, 0, 0)],
                     [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "silver", "silver", b, "Kruk", inside=e - V(sd, 0, 0), share="bead")
            st.tube(f"leg{sd}", [o + V(sd * 0.045, 0.08, 0.01), o + V(sd * 0.050, -0.10, 0.0)], 0.018, "silver", "beak", b, "Kruk", sides=4, cap=False,
                    share="leg")
        st.tube("perch", [o + V(x, -0.115, 0) for x in (-0.12, 0.12)], 0.024, "silver", "beak", b, "Kruk", sides=5, cap=True, share="leg")
        # its foot is deep in the mane: a coat skirt lies over the pommel itself
        st.tube("post", [V(0, 4.42, -1.76), o + V(0, -0.115, 0)], 0.026, "silver", "beak", b, "Kruk", sides=5, cap=False, share="leg")

    def letters(self):
        """Behind the saddle: on the right a hard leather case with silver caps, on the left a packet of letters under a blue seal."""
        st = self.st
        p, n = self.cr(0.165, 0.80, 0.160)
        bb = self.rigid(p, self.croup_skin)
        ax = unit(V(0.10, 0.42, 0.90) - n * (V(0.10, 0.42, 0.90) @ n))
        self.lathe("case", p, ((-0.27, 0.088), (0.27, 0.088)), "hide", "case", bb, "Sprzet", 9, axis=ax, dens=1.3)
        for s in (-1, 1):
            self.lathe(f"cap{s}", p, [(s * y, q) for y, q in ((0.215, 0.090), (0.22, 0.102), (0.30, 0.102), (0.325, 0.080), (0.335, 0.010))], "silver", "silver", bb,
                       "Sprzet", 9, axis=ax, share="cap", dens=1.3, inside=p)
        for i, o in enumerate((-0.12, 0.12)):
            c = p + ax * o
            x = np.cross(ax, n)
            path = [c + (n * math.cos(a) + x * math.sin(a)) * 0.104 for a in np.radians((-130, -80, -30, 20, 70, 130))]
            q = np.array(path)
            nn = np.array([unit(k - c) for k in q])
            st.plate(f"casestrap{i}", np.array([q - ax * 0.030, q + ax * 0.030]), "hide", "strap", bb, "Sprzet", np.array([nn, nn]), thick=0.014, sides="tb",
                     share="casestrap")
        self.moon(p + n * 0.105, n, 0.060, 0, bb, "Sprzet")
        p, n = self.cr(0.215, -0.80, 0.135)
        bb = self.rigid(p, self.croup_skin)
        up = unit(V(0, 1, 0.10) - n * n[1])
        x = np.cross(up, n)
        for i, (o, w, h, tl) in enumerate(((0.0, 0.200, 0.155, 0.12), (0.045, 0.185, 0.140, -0.10))):
            a, b = x * math.cos(tl) + up * math.sin(tl), up * math.cos(tl) - x * math.sin(tl)
            rows = np.array([[p + n * (o + 0.012 * (1 - abs(u))) + a * u * w + b * k * h for u in (-1, 0, 1)] for k in (-1, 1)])
            st.plate(f"letter{i}", rows, "felt", "paper", bb, "Sprzet", n, thick=0.045, share="paper", dens=1.2)
        q = p + n * 0.062
        rows = [[q + n * h + (x * math.cos(a) + up * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 9)[:-1]] for h, r in ((0.0, 0.062), (0.022, 0.056), (0.018, 0.004))]
        st.grid("seal", np.array(rows), "wood", "seal", bb, "Sprzet", closed=True, uv="norm", inside=q - n, dens=2.0)

    def signature(self):
        p = self.st.m.pos
        self.b_load = L.point_bind(self.st, V(0, 3.6, 0.95), self.croup_skin & (np.abs(p[:, 0]) < 0.45), 60)
        self.fan()
        self.front()
        self.mane_feathers()
        self.tail_feathers()
        self.bird()
        self.letters()

    def build(self):
        self.signature()
        self.saddle()
        for q in self.st.pieces:
            if q.name == "crest":
                MAPS["crest"] = ClothMap(q)
        return self.st


def raven_coat(body):
    """The horse as the game shows it under this skin: its texture times coatTint (Logic/Mounts)."""
    k = [min(1.0, a / b) for a, b in zip(COAT, HORSE)]
    mat = body.data.materials[0]
    im = next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
    a = np.array(im.pixels[:], np.float32).reshape(-1, 4)
    a[:, :3] *= np.array(k, np.float32)
    im.pixels[:] = a.ravel()
    im.update()
    im.pack()
    return body


def lift_feathers(clash, frames, gap=0.022, rounds=5):
    """After the common fit: in every pose the long feathers clear the thighs. A feather (front, back and quill together) moves row by
    row along the body's normal, its rows eased into each other, so it bends and never dents."""
    b, m, names = clash.b, clash.m, [p.name for p in clash.b.st.pieces]
    body = m.faces[(m.vgroup != "tail")[m.faces].all(1)].tolist()
    sets = []
    for i, p in enumerate(b.st.pieces):
        if p.part == "Lotki" and p.name.startswith("feather") and not p.name.startswith("featherb"):
            at = [np.nonzero(b.piece == j)[0] for j in (i, i + 1, i + 2)]  # front, back, quill
            sets.append([a.reshape(-1, len(b.st.pieces[j].rows[0])) for a, j in zip(at, (i, i + 1, i + 2))])
            assert names[i + 1].startswith("featherb") and names[i + 2].startswith("quill")
    pose = [(m.pos, None) if f is None else (L.pose_points(m, f, m.pos, m.W), f) for f in frames]
    trees = [L.BVHTree.FromPolygons([L.Vector(q) for q in P.tolist()], body) for P, _ in pose]
    for r in range(rounds):
        worst, move = 0.0, [np.zeros((len(s[0]), 3)) for s in sets]
        for bv, (_, f) in zip(trees, pose):
            G = b.rest if f is None else L.pose_points(m, f, b.rest, b.W)
            for s, mv in zip(sets, move):
                for k in range(2, len(s[0])):
                    for v in s[0][k]:
                        q = L.Vector(G[v].tolist())
                        at, n, _, d = bv.find_nearest(q, 0.5)
                        if at is None:
                            continue
                        n = np.array(n)
                        d = -d if L.parity_inside(bv, q) else d
                        worst = max(worst, -d)
                        if gap - d > np.linalg.norm(mv[k]):
                            mv[k] = n * (gap - d)
        for s, mv in zip(sets, move):
            soft = mv.copy()
            for k in range(2, len(mv)):
                for e, w in ((-1, 0.6), (1, 0.6)):
                    if 1 <= k + e < len(mv) and np.linalg.norm(mv[k + e]) * w > np.linalg.norm(soft[k]):
                        soft[k] = mv[k + e] * w
            for a in s:
                b.rest[a] += soft[:len(a)][:, None]
        print("lotki", r, "najglebiej", round(worst, 3))
        if worst < 0.004:
            break
    L.set_points(b.ob, b.rest)
    b.sharpen(b.ob.data)


CLOSE = [("kruczy ogon", 180, 34, (0, 3.0, 1.3), 4.2),
         ("lotki z boku", 128, 20, (1.0, 2.8, 1.2), 2.8),
         ("godlo na czapraku", 180, 58, (0, 3.6, 0.8), 2.2),
         ("kruk na leku", 52, 20, (0, 4.8, -1.35), 1.6),
         ("siodlo i ksiezyc na tybince", 76, 18, (0.3, 3.6, -0.4), 2.9),
         ("listy, lak, pioro", 250, 18, (-0.7, 3.3, 0.6), 1.9),
         ("tuba kurierska", 110, 18, (0.7, 3.3, 0.6), 1.9),
         ("strzemie i skrzydelko", 66, 12, (0.9, 2.65, -1.1), 2.6),
         ("napiersnik z fazami ksiezyca", 16, 8, (0, 3.0, -2.0), 2.6),
         ("czub, grzywa, naczolek", 40, 14, (0, 4.8, -2.3), 2.6)]
CFG = dict(riders=("zelazny_lord", "straznik_lasu", "wladca_nocy"), hangs=("Lotki", "Sprzet"), close=CLOSE)

if __name__ == "__main__":
    import lux_board as B
    _body = B.W.body
    B.W.body = lambda m, out: raven_coat(_body(m, out))
    _aim = B.W.aim

    def aim(cam, target, yaw, pitch, **kw):
        """The wardrobe icon (512 px) shows this set from behind: its signature is there."""
        if B.bpy.context.scene.render.resolution_x == 512:
            target, yaw, pitch, kw = (0, 2.95, -0.25), 128, 24, dict(ortho=6.5)
        return _aim(cam, target, yaw, pitch, **kw)
    B.W.aim = aim
    _settle = L.settle

    def settle(clash, frames, **kw):
        _settle(clash, frames, **kw)
        lift_feathers(clash, frames)
    L.settle = settle
    B.NOT_WORN = (*B.NOT_WORN, "Lotki", "Ozdoby", "Kruk", "Sprzet", "Skrzydelko")
    if "--variant" in sys.argv:
        VARIANT = sys.argv[sys.argv.index("--variant") + 1]
    run(Raven, styles, "gear_mountskin_raven", "Kruczy", "art/mounts/gear/gear_mountskin_raven.glb", "v3", **CFG)
