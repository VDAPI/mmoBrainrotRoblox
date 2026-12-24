"""Ramki frame_*: namalowana ramka z naszego atlasu (cell) przemalowana na barwy stroke/stroke2 z Data/Cosmetics, z nowym,
malowanym herbem u gory, okuciami i motywem (sople, kly, swietliki, lawa...).   python kosmetyki_ramki.py [id ...]"""
import os
import sys

from kosmetyki_aura import solid_, stamp, tex
from kosmetyki_dye import cell, crescent, hsv, snow
from malarz import *  # noqa: F403

OUT = os.environ.get("OUT_KOSMETYKI", "/tmp/ikony/kosmetyki/tylko_2d/kosmetyki")


def lum_ramp(c, mask, stops, gain=1.0, gamma=1.0):
    v = c.max(-1)
    hi = np.percentile(v[mask > 0.6], 98.5) if (mask > 0.6).any() else 1
    v = np.clip(v / hi, 0, 1.05) ** gamma * gain
    return ramp(np.clip(v, 0, 1), stops)


def start(base, metal, accent, split, gain=1.0, gamma=1.0, bg=None, bgk=0.4, again=1.0, body=None):
    """Ramka `base`: maska rzeczy z jasnosci, maska akcentu z `split(h, s, v)`, dwie rampy barw."""
    gain, again, gamma = gain * 0.88, again * 0.92, gamma * 1.18  # ciemniej, jak stare komorki
    c = cell("frame_" + base)
    v = blur(c.max(-1), 1.0)
    band = np.maximum(np.abs(XX - 256), np.abs(YY - (262 if base in WARM else 258)))
    obj = smooth(v, 0.16, 0.30) if body is None else body(v)
    obj = np.clip(obj + blur(((band > 172) & (band < 208)).astype(np.float32), 6) * smooth(v, 0.05, 0.14), 0, 1)
    h, s, vv = hsv(blur(c, 1.6))
    acc = blur(split(h, s, vv).astype(np.float32), 1.6)
    m = lum_ramp(c, obj * (1 - acc), metal, gain, gamma)
    a = lum_ramp(c, obj * acc, accent, again, gamma)
    p = Plotno(base="#0b0b0d", tint=bg, amount=bgk * 1.4, seed=len(base))
    p.c *= (0.8 + 0.4 * fbm(5, 30, 4))[..., None]
    p.shadow(obj, k=0.7)
    p.over(m * (1 - acc[..., None]) + a * acc[..., None], obj)
    p.obj = obj
    return p


WARM = ()
GOLDISH = lambda h, s, v: (h > 15) & (h < 60) & (s > 0.35)  # noqa: E731
GREENISH = lambda h, s, v: (h > 55) & (h < 160) & (s > 0.18)  # noqa: E731
TEAL = lambda h, s, v: (h > 150) & (h < 220) & (s > 0.3) & (v > 0.2)  # noqa: E731
REDDISH = lambda h, s, v: ((h < 14) | (h > 340)) & (s > 0.5)  # noqa: E731
BLUISH = lambda h, s, v: (h > 195) & (h < 260) & (s > 0.45)  # noqa: E731
NONE = lambda h, s, v: np.zeros_like(h) > 1  # noqa: E731


def dark(c, light="#ffffff", k=1.0):
    c = rgb(c)
    return [(0, c * 0.06), (0.25, c * 0.35 * k), (0.5, c * 0.95 * k), (0.75, np.clip(c * 0.8 + rgb(light) * 0.28, 0, 1)), (1, c * 0.25 + rgb(light) * 0.75)]


def plate(p, stops, y=72, r=46, seed=3, rim=None, inner="#0a0c14", shape="round"):
    """Tarcza herbu zaslaniajaca stary herb: pierscien i ciemne pole."""
    if shape == "round":
        m = disc(256, y, r)
        i = disc(256, y, r * 0.76)
    else:
        d = "M0 -58 L22 -40 L52 -34 L44 6 Q34 36 0 56 Q-34 36 -44 6 L-52 -34 L-22 -40Z"
        k = r / 46
        m = path_mask(f'<path transform="translate(256 {y}) scale({k})" d="{d}"/>')
        i = path_mask(f'<path transform="translate(256 {y}) scale({k * 0.78})" d="{d}"/>')
    p.lay(m, stops, depth=11, seed=seed, rim=rim, outline=3)
    p.over(np.broadcast_to(rgb(inner), (S, S, 3)) * (0.5 + 1.0 * fbm(9, 30, 3))[..., None], blur(i, 1.2))
    p.over("#000000", np.clip(i - ndi.shift(i, (5, 4), order=1), 0, 1), 0.6)
    return i


def gems(p, pts, col, r=13, glow=0.8):
    """Kamienie w okuciach (romby)."""
    for x, y in pts:
        s = path_mask(f'<path d="M{x} {y - r * 1.35} L{x + r} {y} L{x} {y + r * 1.35} L{x - r} {y}Z"/>')
        o = path_mask(f'<path d="M{x} {y - r * 1.8} L{x + r * 1.4} {y} L{x} {y + r * 1.8} L{x - r * 1.4} {y}Z"/>')
        p.glow(s, col, r=(6, 16), k=(0.6 * glow, 0.7 * glow))
        p.lay(o, p.gm, depth=6, outline=2)
        p.lay(s, metal_stops(col, "#ffffff"), depth=r * 0.9, outline=1.5, rough=0.1, spec=1.2)


SIDES = ((72, 258), (440, 258), (256, 444))
CORN = ((78, 78), (434, 78), (78, 438), (434, 438))


def crest(p, name, col, y=72, size=70, rot=0, glow=None, depth=8, under=None, stops=None):
    m = sym(name, 256, y, size, rot)
    if under:
        p.over(under, solid_(m, 4))
    if glow:
        p.glow(m, glow, r=(5, 14, 30), k=(0.8, 0.8, 0.6))
    p.lay(m, stops or metal_stops(col, "#ffffff"), depth=depth, outline=2.4, rough=0.2)
    return m


def fin(p, **kw):
    kw = {**dict(crush=0.2, vig=0.3, expo=1.05, sat=1.12, sharpen=0.5), **kw}
    return p.image(**kw)


# ---- laury areny (ten sam wieniec, inny zywiol)
def laurel(metal, leaf, bg=None, bgk=0.5, gain=1.05):
    p = start("arena_season", metal, leaf, GOLDISH, again=gain, gain=0.95, gamma=1.3, bg=bg, bgk=bgk)
    p.gm = metal
    return p


def frame_arena_frost(a, b):
    p = laurel(dark(b), [(0, "#081826"), (0.25, "#2c567c"), (0.5, "#7cb4dc"), (0.75, "#cdeaff"), (1, "#ffffff")], b)
    plate(p, dark(b), r=52, rim=a, inner="#0c2036")
    snow(p, 256, 72, 38, "#e8f8ff", 1.0, 4)
    ice = smooth(fbm(9, 10, 3), 0.6, 0.9) * p.obj * smooth(ndi.shift(p.obj, (8, 0), order=1) * -1 + 1, 0.2, 0.9)
    p.over("#f4fcff", blur(ice, 0.8), 0.95)
    gems(p, SIDES, "#8ad0ff")
    p.sparks("#bfe4ff", 24, 3, r=(150, 240), size=(1, 2.2))
    return fin(p)


def frame_arena_ember(a, b):
    p = laurel(dark(b, "#ffd0a0"), [(0, "#1c0602"), (0.25, "#6a2008"), (0.5, "#d06a20"), (0.75, "#ffb860"), (1, "#fff0c8")], "#c04a10", 0.8)
    crack = ridges(12, 40, 14, 40) * p.obj
    p.add("#ff6a18", crack * 0.7)
    i = plate(p, dark(b, "#ffd0a0"), r=52, rim=a, inner="#2a0a04")
    p.flames(disc(256, 100, 20, 10), FIRE, seed=6, height=100, turb=14, k=1.0)
    p.add("#ff7a20", blur(i, 14) * 0.5)
    gems(p, SIDES, "#ff7a20", glow=1.2)
    p.sparks("#ff9040", 40, 4, r=(150, 245), up=True, streak=4, size=(1, 2.4))
    return fin(p)


def frame_arena_storm(a, b):
    p = laurel(dark(b), [(0, "#0c0a26"), (0.25, "#3a3490"), (0.5, "#8478f0"), (0.75, "#c8c0ff"), (1, "#ffffff")], a, 0.6)
    plate(p, dark(b), r=52, rim=a, inner="#14103a")
    b1 = path_mask('<path d="M274 22 L230 78 L252 80 L236 126 L286 64 L262 62Z"/>')
    p.glow(b1, "#8a78ff", r=(6, 16, 32), k=(1, 1, 0.8))
    p.lay(b1, [(0, "#6858e8"), (0.4, "#d8d0ff"), (1, "#ffffff")], depth=7, outline=2.2, rough=0.1)
    bolt = ridges(33, 70, 22, 70) * blur(p.obj, 12)
    p.add("#b0a4ff", bolt * 1.3)
    p.add("#7a68ff", blur(bolt, 6) * 1.8)
    gems(p, SIDES, "#a090ff", glow=1.2)
    return fin(p)


def frame_arena_moon(a, b):
    p = laurel(dark(b), [(0, "#10121e"), (0.25, "#4c5478"), (0.5, "#a4aac8"), (0.75, "#e4e8fa"), (1, "#ffffff")], b, 0.7)
    plate(p, dark(b), r=52, rim=a, inner="#141a3c")
    m = crescent(252, 72, 35, 0.5, -20)
    p.glow(m, "#d6daf0", r=(5, 14), k=(0.8, 0.9))
    p.lay(m, metal_stops("#d6daf0", "#ffffff"), depth=9, outline=1.5)
    gems(p, SIDES, "#7a8ae0")
    return fin(p)


def frame_arena_crown(a, b):
    p = laurel(dark("#a87a20", "#fff0b0"), [(0, "#1c0e02"), (0.25, "#6a3e0a"), (0.5, "#c88c20"), (0.75, "#f4c850"), (1, "#fff2b8")], a, 0.6)
    p.over("#120608", disc(256, 74, 44))
    cap = path_mask('<path d="M206 88 Q212 40 256 34 Q300 40 306 88Z"/>')
    p.lay(cap, metal_stops("#a01c34", "#ffb0b0"), depth=18, outline=3)
    cr = path_mask('<path d="M190 40 L220 66 L256 14 L292 66 L322 40 L310 98 Q256 114 202 98Z"/>')
    cr = np.clip(cr - path_mask('<path d="M222 82 L236 58 L250 84Z M262 84 L276 58 L290 82Z"/>'), 0, 1)
    p.glow(cr, "#ffc840", r=(8, 22), k=(0.6, 0.6))
    p.lay(cr, GOLD, depth=9, outline=3, rough=0.1)
    p.lay(path_mask('<path d="M200 96 Q256 112 312 96 L312 112 Q256 128 200 112Z"/>'), GOLD, depth=7, outline=2.5)
    for x, y in ((190, 40), (256, 14), (322, 40)):
        p.lay(disc(x, y + 2, 9), GOLD, depth=8, outline=2)
    gems(p, ((256, 82),), "#e03050", r=8)
    gems(p, SIDES, "#d8304a")
    gems(p, CORN, "#ffd860", r=8, glow=0.4)
    p.sparks("#ffd860", 22, 5, r=(150, 240), size=(1, 2.4))
    return fin(p)


# ---- regiony
def frame_region_meadows(a, b):
    p = start("tourney", [(0, "#0a1406"), (0.25, "#2c4a1a"), (0.5, "#5e8a3a"), (0.75, "#a4cc74"), (1, "#eaffc8")], GOLD, GOLDISH, bg=a, bgk=0.4)
    p.gm = GOLD
    f = sym("lorc/spoted-flower", 256, 66, 96)
    p.lay(solid_(f), metal_stops(b, "#fffbe0"), depth=10, outline=3)
    p.over("#6a3a08", np.clip(solid_(f) - f, 0, 1), 0.55)
    p.lay(disc(256, 66, 14), metal_stops("#8a4a14", "#ffd890"), depth=12)
    for x, y, r in ((116, 452, 130), (396, 452, 50), (120, 72, 210), (392, 72, -30)):
        lf = sym("lorc/linden-leaf", x, y, 56, r)
        p.lay(solid_(lf), metal_stops("#5e9a34", "#e8ffc0"), depth=9, outline=2)
        p.over("#16300c", np.clip(solid_(lf) - lf, 0, 1), 0.6)
    for x, y in ((70, 180), (444, 330), (150, 446), (362, 68)):
        d = sym("lorc/spoted-flower", x, y, 32)
        p.lay(solid_(d), metal_stops("#f4f0e0", "#ffffff"), depth=5, outline=2)
        p.lay(disc(x, y, 5), GOLD, depth=5, outline=0)
    return fin(p)


def frame_region_duskwood(a, b):
    p = start("thorns", [(0, "#07050e"), (0.25, "#241c3c"), (0.5, "#544680"), (0.75, "#a496d8"), (1, "#f0ecff")], [(0, "#0a0614"), (0.3, "#3a2060"), (0.6, "#8058c0"), (1, "#dcc8ff")], GREENISH, gain=1.1, bg="#4a3890", bgk=0.7)
    p.gm = dark("#544680")
    p.lay(disc(256, 70, 56), [(0, "#6a60a0"), (0.4, "#b8b0e0"), (0.7, "#e4e0ff"), (1, "#ffffff")], depth=44, rough=0.8, wear=0.6, outline=3)
    p.glow(disc(256, 70, 56), b, r=(16, 34), k=(0.5, 0.5), hide=1)
    r = sym("lorc/raven", 254, 74, 100)
    p.over("#08060f", blur(r, 0.8))
    p.over(b, np.clip(r - ndi.shift(r, (3, 3), order=1), 0, 1), 0.5)
    gems(p, SIDES, "#a080ff")
    mist = smooth(warp(fbm(8, 120, 5, 1.6, 0.6), (fbm(9, 80, 3) - 0.5) * 100, (fbm(10, 80, 3) - 0.5) * 60), 0.4, 1) * smooth(YY, 380, 480)
    p.over("#a098d0", mist, 0.4)
    return fin(p)


def frame_region_ashen(a, b):
    p = start("runic", [(0, "#080504"), (0.25, "#241612"), (0.5, "#5a3a30"), (0.75, "#a07a68"), (1, "#ffe0c8")], [(0, "#5a1002"), (0.35, "#ff5a10"), (0.7, "#ffb040"), (1, "#fff4c0")], TEAL, again=1.3, bg="#a03008", bgk=0.9)
    p.gm = dark("#5a3a30")
    crack = ridges(17, 46, 15, 50) * p.obj
    p.add("#ff5a10", crack * 1.3 + blur(crack, 4) * 1.6)
    p.add("#ffd060", crack ** 2 * 0.8)
    plate(p, dark("#6a4030", "#ffd0a0"), rim=b, inner="#2a0a02", shape="shield")
    p.flames(disc(256, 98, 20, 10), FIRE, seed=16, height=118, turb=16, k=1.0)
    gems(p, SIDES, b, glow=1.4)
    p.sparks("#ff8a3a", 50, 8, r=(150, 250), up=True, streak=3, size=(1, 2.4))
    return fin(p)


def snowcap(p, k=1.0, seed=3):
    """Snieg na gornych polkach okuc."""
    o = (p.obj > 0.5).astype(np.float32)
    top = np.clip(o - ndi.shift(o, (11, 0), order=0), 0, 1)
    top = blur(top, 2.2) * smooth(fbm(seed, 34, 3, 1.4, 1), 0.28, 0.5)
    m = smooth(top, 0.35, 0.6) * k
    p.lay(m, [(0, "#5a7898"), (0.4, "#b8d4ec"), (0.7, "#f0faff"), (1, "#ffffff")], depth=6, outline=0, shade=0.4, rough=0.3)


def frame_region_frostpeak(a, b):
    p = start("runic", dark("#4a6a8c"), [(0, "#0a3a5a"), (0.4, "#48b8f0"), (0.75, "#c8f4ff"), (1, "#ffffff")], TEAL, again=1.2, bg=a, bgk=0.8)
    p.gm = dark("#4a6a8c")
    snowcap(p)
    plate(p, dark("#5a7ea4"), r=50, y=70, rim=b, inner="#16304c", shape="shield")
    mt = path_mask('<path d="M212 92 L238 52 L250 68 L268 36 L300 92 L282 104 L256 114 L230 104Z"/>')
    p.lay(mt, [(0, "#16304a"), (0.4, "#4c7ca8"), (0.75, "#a8d4f0"), (1, "#ffffff")], depth=14, outline=2)
    cap = path_mask('<path d="M268 36 L283 63 L274 60 L268 68 L261 58 L253 64Z M238 52 L247 65 L240 66 L234 72 L229 66Z"/>')
    p.over("#f8feff", cap)
    gems(p, SIDES, "#6ad0ff")
    p.sparks("#dff6ff", 40, 9, r=(60, 245), size=(1, 2.6), k=0.7)
    return fin(p)


# ---- osiagniecia
def frame_bountyseal(a, b):
    p = start("bronze", metal_stops(a, "#ffe8b0"), GOLD, NONE, gain=1.05, bg=b, bgk=0.35)
    p.gm = GOLD
    for x, y in CORN:
        p.lay(disc(x, y, 30), STEEL, depth=9, outline=3, rough=0.5)
        p.lay(disc(x, y, 21), GOLD, depth=14, outline=2.5, rough=0.2)
        sk = path_mask(f'<path transform="translate({x} {y})" d="M-9 -2 A9 9 0 1 1 9 -2 L6 5 L5 11 L-5 11 L-6 5Z"/>')
        p.over("#3a1c04", sk, 0.8)
        for s in (-3.6, 3.6):
            p.over("#ffd870", disc(x + s, y - 1, 2.4))
    for x, y in SIDES[:2]:
        for d in (-34, 0, 34):
            p.lay(disc(x, y + d, 9), GOLD, depth=8, outline=2)
    pts = []
    for t in np.linspace(0, math.tau, 160, endpoint=False):
        r = 52 + 3.5 * math.sin(3 * t + 0.6) + 3 * math.sin(8 * t)
        pts.append(f"{256 + r * math.cos(t):.1f} {70 + r * math.sin(t):.1f}")
    rib = path_mask('<path d="M226 96 L208 160 L228 152 L240 168 L254 108Z M286 96 L304 160 L284 152 L272 168 L258 108Z"/>')
    p.lay(rib, metal_stops("#8a2418", "#ffc0a0"), depth=8, outline=2)
    p.lay(path_mask('<path d="M' + " L".join(pts) + 'Z"/>'), metal_stops("#b02a1c", "#ffd0b0"), depth=14, rough=0.5, outline=3)
    p.over("#4a0c08", ring(256, 70, 36, 3), 0.8)
    crest(p, "lorc/crossed-swords", b, y=70, size=62, stops=GOLD, depth=5)
    gems(p, ((256, 444),), b)
    return fin(p)


def frame_streak(a, b):
    p = start("elitehunter", metal_stops("#8a5a30", "#ffe0b0"), GOLD, lambda h, s, v: (h > 24) & (h < 60) & (s > 0.4) & (v > 0.55), gain=1.1, again=0.8, gamma=1.25, bg="#a06a18", bgk=0.4,
              body=lambda v: smooth(v, 0.2, 0.36))
    p.gm = GOLD
    st = path_mask('<path transform="translate(256 74)" d="M' + " L".join(
        f"{(62 if i % 2 == 0 else 27) * math.sin(i * math.pi / 5):.1f} {-(62 if i % 2 == 0 else 27) * math.cos(i * math.pi / 5):.1f}" for i in range(10)) + 'Z"/>')
    p.glow(st, "#ffb830", r=(8, 22, 44), k=(0.6, 0.6, 0.5))
    p.lay(st, GOLD, depth=20, outline=3.5, rough=0.1, spec=1.1, rim="#fff0c0")
    for i in range(6):  # nity dni
        for x in (66, 446):
            p.lay(disc(x, 146 + i * 44, 7), GOLD, depth=7, outline=2)
    p.star(278, 52, 40, "#ffe080", 0.9, 2)
    return fin(p)


# ---- sezony
def icicles(p, seed=4, n=26, col=None):
    rng = np.random.default_rng(seed)
    st = [(0, "#1c4a78"), (0.35, "#6aa8dc"), (0.65, "#c8ecff"), (1, "#ffffff")]
    xs = np.linspace(60, 452, n) + rng.uniform(-5, 5, n)
    for row, (y, lo, hi) in enumerate(((108, 20, 62), (462, 14, 46))):
        body = ""
        for x in xs:
            L, w = rng.uniform(lo, hi), rng.uniform(5, 10)
            body += f'<path d="M{x - w:.1f} {y - 8} L{x + w:.1f} {y - 8} L{x + 1:.1f} {y + L:.1f}Z"/>'
        p.lay(path_mask(body), st, depth=7, outline=1.6, rough=0.1, spec=1.2, seed=row)


def frame_s1_icicle(a, b):
    p = start("silver", dark(a), GOLD, NONE, gain=1.1, bg="#2a5a90", bgk=0.7)
    p.gm = dark(a)
    icicles(p)
    snowcap(p, seed=8)
    c = path_mask('<path d="M256 14 L278 62 L256 128 L234 62Z M226 34 L240 66 L230 100 L214 64Z M286 34 L272 66 L282 100 L298 64Z"/>')
    p.glow(c, "#8ad0ff", r=(8, 22), k=(0.7, 0.7))
    p.lay(c, [(0, "#1c4a78"), (0.35, "#6ab0e8"), (0.65, "#d0f0ff"), (1, "#ffffff")], depth=16, outline=2.5, rough=0.1, spec=1.3)
    return fin(p)


def frame_s2_fang(a, b):
    p = start("gladiator", [(0, "#0a0812"), (0.25, "#2c2344"), (0.5, "#64528e"), (0.75, "#b0a0d4"), (1, "#f4f0ff")], [(0, "#120e20"), (0.4, "#544478"), (0.75, "#b0a0d8"), (1, "#ffffff")], GOLDISH, gain=1.1, bg=a, bgk=0.6)
    p.gm = dark("#64528e")
    for sx in (1, -1):
        for x, y, L, w, sg in ((166, 92, 92, 17, 1), (206, 92, 56, 12, 1), (170, 424, 74, 15, -1), (208, 424, 44, 11, -1)):
            xx = 256 + sx * (x - 256)
            d = f"M{xx - w} {y} Q{xx} {y - sg * 10} {xx + w} {y} Q{xx + w * 0.6 - sx * 4} {y + sg * L * 0.6} {xx + sx * 8} {y + sg * L} Q{xx - w * 0.9} {y + sg * L * 0.5} {xx - w} {y}Z"
            p.lay(path_mask(f'<path d="{d}"/>'), BONE, depth=14, outline=3, rough=0.4, rim="#b0a0ff", seed=int(x))
            p.lay(path_mask(f'<rect x="{xx - w - 5}" y="{y - 9}" width="{2 * w + 10}" height="17" rx="5"/>'), metal_stops("#9a8cc0", "#ffffff"), depth=7, outline=2)
    plate(p, dark("#8a7ab8"), y=70, r=56, inner="#160e2a", shape="shield")
    crest(p, "lorc/wolf-head", b, y=66, size=84, stops=metal_stops(b, "#ffffff"), under="#1a1230", glow="#8a70e0")
    return fin(p)


def frame_s2_howl(a, b):
    p = start("trophy", [(0, "#07060e"), (0.25, "#221c3a"), (0.5, "#4e4478"), (0.75, "#9c92c8"), (1, "#eeeaff")], GOLD, NONE, gain=1.05, bg="#4a4088", bgk=0.7)
    p.gm = dark("#6a5ea0")
    m = disc(256, 72, 62)
    p.glow(m, "#c8c0f0", r=(12, 32), k=(0.6, 0.7), hide=1)
    p.over("#0a0716", m)
    w = sym("lorc/wolf-howl", 256, 72, 128)
    p.lay(w, [(0, "#4a4478"), (0.35, "#a8a0d0"), (0.65, "#e8e2ff"), (1, "#ffffff")], depth=18, rough=0.6, wear=0.6, outline=0, shade=0)
    p.lay(ring(256, 72, 63, 8), dark("#8a7cc0"), depth=4, outline=2.5)
    for r, k in ((82, 0.8), (100, 0.5), (118, 0.3)):
        th = np.arctan2(YY - 70, XX - 256)
        arc = ring(256, 70, r, 4) * smooth(np.sin(th), 0.0, 0.25) * smooth(np.abs(np.cos(th)), 0.35, 0.6)
        p.add(b, arc * k + blur(arc, 5) * k)
    gems(p, SIDES, "#9a88e8")
    return fin(p)


def frame_s2_moon(a, b):
    p = start("royal", [(0, "#101224"), (0.25, "#4a4e6c"), (0.5, "#a0a4c4"), (0.75, "#e4e6f8"), (1, "#ffffff")], [(0, "#04050e"), (0.4, "#1e2250"), (0.75, "#4a54a0"), (1, "#c0c8ff")], BLUISH, bg="#2c3070", bgk=0.8)
    p.gm = STEEL
    ms = [(0, "#4a4e78"), (0.35, "#a8acd0"), (0.65, "#e8e8f8"), (1, "#ffffff")]
    full = disc(256, 70, 56)
    p.glow(full, b, r=(14, 34), k=(0.8, 0.8), hide=1)
    p.lay(full, ms, depth=42, rough=1.6, wear=1.2, outline=3)
    for cx, cy, cr in ((242, 54, 9), (270, 76, 12), (250, 88, 6), (272, 48, 5)):
        p.over("#8a8eb4", ring(cx, cy, cr, 3) * 0.6 + disc(cx, cy, cr) * 0.35)
    for sx, rot in ((-1, 180), (1, 0)):
        for i, (dx, r, op) in enumerate(((86, 26, 0.6), (140, 20, 0.4))):
            c = crescent(256 + sx * dx, 74 + i * 4, r, op, 180 - rot)
            p.glow(c, b, r=(6,), k=(0.6,))
            p.lay(c, ms, depth=7, outline=2.5)
    p.sparks(b, 36, 6, r=(150, 245), size=(1, 2.2), k=0.8)
    return fin(p)


def frame_s2_silver(a, b):
    p = start("silver", [(0, "#0e1018"), (0.25, "#4a5068"), (0.48, "#98a0ba"), (0.7, "#e0e6f4"), (1, "#ffffff")], GOLD, NONE, gain=1.18, bg="#4a5880", bgk=0.6)
    p.gm = STEEL
    s = sym("delapouite/polar-star", 256, 70, 128)
    p.glow(s, "#c8d8ff", r=(8, 22, 44), k=(0.7, 0.7, 0.5))
    p.lay(s, STEEL, depth=14, outline=3, rough=0.1, spec=1.2)
    for (x, y), r in (((76, 80), 58), ((436, 80), 44), ((76, 436), 44), ((436, 436), 62), ((66, 210), 30), ((446, 300), 34), ((200, 446), 28), ((256, 70), 60)):
        p.star(x, y, r, "#b8ccff", 1.1, 2)
    p.sparks("#d8e4ff", 40, 6, r=(160, 245), size=(1, 2.4))
    return fin(p)


def frame_s2_stars(a, b):
    p = start("silver", [(0, "#04040c"), (0.25, "#14143a"), (0.5, "#30307a"), (0.75, "#6c6cc8"), (1, "#d8d4ff")], GOLD, NONE, gain=0.95, bg="#24246a", bgk=0.9)
    for r in (218, 162):
        ln = np.abs(np.maximum(np.abs(XX - 256), np.abs(YY - 258)) - (r - 24)) < 2.6
        p.lay(blur((ln & (p.obj > 0.4)).astype(np.float32), 0.6), GOLD, depth=3, outline=1.5, shade=0.3)
    p.gm = GOLD
    star = path_mask('<path transform="translate(256 68)" d="M' + " L".join(
        f"{(58 if i % 2 == 0 else 20) * math.sin(i * math.pi / 8):.1f} {-(58 if i % 4 == 0 else 38 if i % 2 == 0 else 17) * math.cos(i * math.pi / 8):.1f}" for i in range(16)) + 'Z"/>')
    p.glow(star, "#ffd060", r=(8, 24), k=(0.7, 0.7))
    p.lay(star, GOLD, depth=15, outline=3, rough=0.1)
    pts = [(78, 90), (62, 170), (84, 250), (66, 334), (82, 424), (170, 446), (256, 434), (346, 450), (432, 424), (448, 336), (428, 256), (450, 172), (434, 90)]
    ln = path_mask('<path d="M' + " L".join(f"{x} {y}" for x, y in pts) + '" fill="none" stroke="#fff" stroke-width="2.4"/>')
    p.add("#ffe8a8", ln * 0.8 + blur(ln, 4) * 0.6)
    for i, (x, y) in enumerate(pts):
        p.star(x, y, 48 if i % 3 == 1 else 30, "#ffd050", 0.9, 2.2)
    return fin(p)


def frame_s2_fireflies(a, b):
    p = start("thorns", [(0, "#080a04"), (0.25, "#2a2e16"), (0.5, "#5c5a34"), (0.75, "#a8a268"), (1, "#f4f0c0")], [(0, "#081004"), (0.35, "#34501a"), (0.65, "#7aa03c"), (1, "#e8ffb0")], GREENISH, gain=1.1, again=1.3, bg="#4a6a1c", bgk=0.7)
    p.gm = dark("#5c5a34")
    lan = path_mask('<path d="M236 40 L276 40 L286 58 L226 58Z M228 98 L284 98 L276 112 L236 112Z"/><circle cx="256" cy="28" r="10" fill="none" stroke="#fff" stroke-width="5"/>')
    glass = path_mask('<path d="M230 56 L282 56 L286 100 L226 100Z"/>')
    p.over("#1a2408", glass, 0.95)
    p.glow(glass, b, r=(6, 26, 50), k=(0.7, 0.9, 0.8))
    p.add("#fff8b0", np.exp(-(((XX - 256) / 13) ** 2 + ((YY - 80) / 17) ** 2)) * 1.6)
    p.lay(path_mask('<path d="M226 56 L231 56 L228 100 L223 100Z M286 56 L281 56 L284 100 L289 100Z"/>'), GOLD, depth=3, outline=2)
    p.lay(lan, GOLD, depth=8, outline=3)
    rng = np.random.default_rng(11)
    for i in range(24):
        t = rng.uniform(0, math.tau)
        r = rng.uniform(150, 235)
        x, y = 256 + np.clip(r * 1.25 * math.cos(t), -228, 228), 262 + np.clip(r * 1.25 * math.sin(t), -228, 228)
        s = rng.uniform(2.5, 4.5)
        g = np.exp(-((XX - x) ** 2 + (YY - y) ** 2) / s ** 2)
        q = np.exp(-np.hypot(XX - x, YY - y) / (s * 3.4))
        p.add("#ffffd0", g * 1.0)
        p.add("#c8e060", q * 0.55)
    return fin(p)


def frame_s2_crescent(a, b):
    p = start("bloodmoon", [(0, "#08060f"), (0.25, "#2a2140"), (0.5, "#5e4c8c"), (0.75, "#b0a0d8"), (1, "#f4eeff")], [(0, "#1c1204"), (0.4, "#8a7030"), (0.75, "#e8d8a8"), (1, "#ffffff")], REDDISH, gain=1.15, again=1.3, bg="#4a3a80", bgk=0.7)
    p.gm = GOLD
    c = np.clip(disc(256, 74, 60) - disc(256, 48, 47), 0, 1)
    p.over("#0a0814", disc(256, 66, 46), 0.92)
    p.glow(c, b, r=(8, 24, 46), k=(0.6, 0.6, 0.5))
    p.lay(c, metal_stops("#e8cc80", "#fffbe8"), depth=16, outline=3, rough=0.3)
    p.star(256, 50, 44, "#ffe8b0", 1.1, 2.4)
    for x, y, rot in ((72, 258, 180), (440, 258, 0), (256, 446, 90)):
        q = crescent(x, y, 22, 0.55, rot + 180)
        p.lay(q, metal_stops("#e8cc80", "#fffbe8"), depth=8, outline=2.5)
    return fin(p)


def frame_s2_shadow(a, b):
    p = start("elitehunter", [(0, "#030308"), (0.25, "#14121e"), (0.5, "#34304c"), (0.75, "#6a6490"), (1, "#c8c0f0")], [(0, "#10082a"), (0.4, "#4a3888"), (0.75, "#8a70e0"), (1, "#e0d4ff")], lambda h, s, v: (h > 24) & (h < 60) & (s > 0.4) & (v > 0.6), gain=1.0, bg="#30206a", bgk=0.8,
              body=lambda v: smooth(v, 0.2, 0.36))
    p.gm = dark("#3a3458")
    o = np.clip(p.obj, 0, 1)
    p.wisps(o, "#4a30a8", seed=33, reach=60, k=1.1, hot="#a890ff", smoke=0.8)
    f = warp(fbm(44, 110, 5), (fbm(45, 80, 3) - 0.5) * 160, (fbm(46, 80, 3) - 0.5) * 160)
    p.over("#04030a", smooth(f, 0.5, 0.9) * blur(o, 14), 0.75)
    plate(p, dark("#4a4470"), y=70, r=50, rim=b, inner="#07050f", shape="shield")
    e = sym("skoll/evil-eyes", 256, 74, 70)
    p.add("#a078ff", e * 2.2 + blur(e, 6) * 1.8 + blur(e, 16) * 1.4)
    p.add("#ffffff", blur(e, 1) ** 2 * 0.9)
    return fin(p)


def frame_s2_wolfking(a, b):
    p = start("royal", GOLD, [(0, "#05040c"), (0.4, "#221c3c"), (0.75, "#4c4278"), (1, "#b8b0e0")], BLUISH, gain=1.0, bg="#6a4a20", bgk=0.7)
    p.gm = GOLD
    c = sym("lorc/queen-crown", 256, 44, 84)
    p.lay(c, GOLD, depth=8, outline=3, rim="#fff0c0")
    head = path_mask('<path transform="translate(0 14)" d="M200 44 L232 66 Q256 58 280 66 L312 44 L308 92 L320 112 L298 122 L280 140 L268 160 L256 168 L244 160 L232 140 L214 122 L192 112 L204 92Z"/>')
    p.glow(head, "#ffb830", r=(10, 30), k=(0.5, 0.5))
    br = np.exp(-(((XX - 256) / 9) ** 2 + ((YY - 134) / 40) ** 2)) * 9
    p.lay(head, GOLD, depth=26, outline=3.5, rough=0.2, bump=br, rim="#fff0c0")
    p.over("#2a1204", path_mask('<path transform="translate(0 14)" d="M206 58 L228 74 L214 90Z M306 58 L284 74 L298 90Z M246 152 L266 152 L256 162Z M212 112 L236 134 L228 116Z M300 112 L276 134 L284 116Z"/>'), 0.75)
    for s in (1, -1):
        e = path_mask(f'<path transform="translate(0 14)" d="M{256 + s * 10} 106 L{256 + s * 36} 92 L{256 + s * 30} 108Z"/>')
        p.over("#1a0a02", blur(e, 2.5), 1.5)
        p.add("#8a6cff", e * 1.6 + blur(e, 5) * 1.0)
        p.add("#ffffff", e * 0.5)
    gems(p, SIDES, "#8a70e0", glow=1)
    return fin(p)


ITEMS = {
    "frame_arena_frost": ("#BFE4FF", "#5A86B0"), "frame_arena_ember": ("#E08A3A", "#6A3418"), "frame_arena_storm": ("#9A8CFF", "#3A3478"),
    "frame_arena_moon": ("#D6DAF0", "#4A5488"), "frame_arena_crown": ("#F2C94E", "#7A5A18"), "frame_bountyseal": ("#8A6A3A", "#FFC94D"),
    "frame_region_ashen": ("#4A2418", "#FF8A3A"), "frame_region_duskwood": ("#3A2E5A", "#CFC8F0"), "frame_region_frostpeak": ("#2A4A6A", "#CFF6FF"),
    "frame_region_meadows": ("#5E8A3A", "#E8C25A"), "frame_s1_icicle": ("#6F9CC8", "#EAF6FF"), "frame_s2_crescent": ("#3A2E58", "#E8D8A8"),
    "frame_s2_fang": ("#4A3A6A", "#D8D4E8"), "frame_s2_fireflies": ("#5A6A3A", "#E8F0A8"), "frame_s2_howl": ("#2A2440", "#B8B0D8"),
    "frame_s2_moon": ("#1E1E3A", "#E8E8F8"), "frame_s2_shadow": ("#14121E", "#5A4A8A"), "frame_s2_silver": ("#8A90A8", "#E8ECF4"),
    "frame_s2_stars": ("#1A1A30", "#FFE8A8"), "frame_s2_wolfking": ("#2A2440", "#E8C878"), "frame_streak": ("#6B4A2B", "#E8C25A"),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k in sys.argv[1:] or ITEMS:
        globals()[k](*ITEMS[k]).save(os.path.join(OUT, k + ".png"))
        print(k, flush=True)
