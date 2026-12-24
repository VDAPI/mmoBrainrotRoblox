"""Barwniki dye_*: namalowana flakonowa komorka z naszego atlasu sklepu (dye_forest / dye_s1_midnight / dye_s1_glacier /
dye_caravan_teal / dye_gold), plyn i tkanina przemalowane na barwy barwnika z Data/Cosmetics, plus motyw (gwiazdy, szron, ksiezyc).
   python kosmetyki_dye.py [id ...]"""
import colorsys
import os
import re
import sys

from malarz import *  # noqa: F403

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
OUT = os.environ.get("OUT_KOSMETYKI", "/tmp/ikony/kosmetyki/tylko_2d/kosmetyki")
_ui = open(os.path.join(REPO, "src/shared/Data/UiArt.luau"), encoding="utf-8").read()


def cell(key):
    """Komorka 128 px atlasu -> 512 px float RGB (Lanczos + lekkie wyostrzenie)."""
    m = re.search(r'\["kosmetyki/' + key + r'"\] = \{ atlas = "(\w+)", s = (\d+), x = (\d+), y = (\d+)', _ui)
    x, y = int(m[3]), int(m[4])
    im = Image.open(os.path.join(REPO, f"art/ui/ui_{m[1]}_{int(m[2]):02d}.png")).convert("RGBA").crop((x, y, x + 128, y + 128))
    a = np.asarray(im, np.float32)
    al = a[..., 3] / 255
    rgb_ = a[..., :3]
    # zaokraglone rogi komorki sa puste: dociagnij kolor z najblizszego pelnego piksela
    idx = ndi.distance_transform_edt(al < 0.99, return_distances=False, return_indices=True)
    rgb_ = rgb_[idx[0], idx[1]]
    big = np.asarray(Image.fromarray(rgb_.astype(np.uint8)).resize((S, S), Image.Resampling.LANCZOS), np.float32) / 255
    return np.clip(big + 0.7 * (big - blur(big, 2.4)), 0, 1)


def hsv(c):
    mx, mn = c.max(-1), c.min(-1)
    d = np.maximum(mx - mn, 1e-5)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, (mx - mn) / np.maximum(mx, 1e-5), mx


def hue_mask(c, lo, hi, smin=0.2, soft=2.0, vmin=0.03):
    h, s, v = hsv(blur(c, 1.2))
    m = ((h > lo) & (h < hi)).astype(np.float32) * smooth(s, smin, smin + 0.18) * smooth(v, vmin, vmin + 0.05)
    return blur(m, soft)


def recolour(c, mask, main, second=None, gain=1.0, gamma=1.0, white=0.85):
    """Rampa z jasnosci: cien -> barwa glowna -> barwa druga/biel w swiatlach. Jasnosc wzgledem maski."""
    v = c.max(-1)
    hi = np.percentile(v[mask > 0.5], 97)
    v = np.clip(v / hi, 0, 1.25) ** gamma * gain
    a, b = rgb(main), rgb(second or main)
    top = np.clip(b * 0.55 + white * 0.5, 0, 1)
    out = ramp(np.clip(v, 0, 1.2), [(0, a * 0.03), (0.3, a * 0.42), (0.62, a * 1.0), (0.84, a * 0.35 + b * 0.75), (1.1, top)])
    m = np.clip(mask, 0, 1)[..., None]
    return c * (1 - m) + np.clip(out, 0, 1) * m


BASES = {"forest": ("dye_forest", (95, 185)), "midnight": ("dye_s1_midnight", (195, 285)), "glacier": ("dye_s1_glacier", (175, 235)),
         "caravan": ("dye_caravan_teal", (140, 200)), "gold": ("dye_gold", (18, 62))}


def base(kind):
    name, (lo, hi) = BASES[kind]
    c = cell(name)
    m = hue_mask(c, lo, hi, 0.16 if kind != "gold" else 0.45)
    return c, m


def neck(kind):
    """Strefa tkaniny na szyjce / pod flakonem."""
    if kind == "forest":
        return smooth(228 - YY, -14, 14) + smooth(XX, 330, 345) * smooth(290 - YY, -8, 8)
    if kind == "caravan":
        out = 1 - np.clip(blur(((np.hypot((XX - 266) / 1.0, YY - 270) < 116)).astype(np.float32), 3), 0, 1)
        return out * smooth(YY, 285, 300)
    return np.zeros((S, S), np.float32)


def make(id_):
    kind, main, second, fn, kw = DYES[id_]
    c, m = base(kind)
    n = np.clip(neck(kind), 0, 1)
    kw = dict(kw)
    cloth = kw.pop("cloth", second)
    smoke = kw.pop("smoke", None)
    c0 = c
    if kind in ("midnight", "glacier", "gold"):
        flask = blur((((XX - 256) / 158) ** 2 + ((YY - (322 if kind == "midnight" else 316)) / (142 if kind == "midnight" else 136)) ** 2 < 1).astype(np.float32), 5)
        flask = np.maximum(flask, blur(((np.abs(XX - 256) < 66) & (YY < 230) & (YY > 140)).astype(np.float32), 4))
        c = recolour(c0, m * flask, main, second, **kw)
        out = m * (1 - flask)
        sm = rgb(smoke or main)
        v = c0.max(-1)[..., None]
        c = c * (1 - out[..., None]) + np.clip(v * (sm * 1.15 + 0.06), 0, 1) * out[..., None]
    else:
        c = recolour(c0, m * (1 - n), main, second, **kw)
        c = recolour(c, m * n, cloth, None, gain=1.0, white=0.6)
    p = Plotno()
    p.c = c
    if fn:
        fn(p, rgb(main), rgb(second))
    out = np.clip(p.c, 0, None)
    out = np.where(out > 0.85, 0.85 + 0.15 * (1 - np.exp(-(out - 0.85) / 0.15)), out)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


# ---- motywy
def stars_in(p, col, n, seed, cy=320, r=110, k=1.0, big=3):
    rng = np.random.default_rng(seed)
    for i in range(n):
        t, q = rng.uniform(0, 6.283), r * rng.random() ** 0.5
        p.star(256 + q * math.cos(t), cy + q * 0.75 * math.sin(t), rng.uniform(9, 16) if i >= big else rng.uniform(26, 40), col, k, 1.4)


def snow(p, x, y, r, col="#e8f8ff", k=1.0, w=4, rot=0):
    b = ""
    for i in range(6):
        b += f'<g transform="translate({x} {y}) rotate({i * 60 + rot})"><path d="M0 0 V{-r} M0 {-r * .55} l{r * .26} {-r * .24} M0 {-r * .55} l{-r * .26} {-r * .24}" stroke="#fff" stroke-width="{w}" stroke-linecap="round" fill="none"/></g>'
    m = path_mask(b)
    p.over("#0a1830", blur(m, 3), 0.7 * k)
    p.add(col, (m * 0.9 + blur(m, 5) * 0.8) * k)


def crescent(x, y, r, open_=0.42, rot=-25):
    a = math.radians(rot)
    return np.clip(disc(x, y, r) - disc(x + r * open_ * math.cos(a), y + r * open_ * math.sin(a), r * 0.84), 0, 1)


def moon_glow(p, m, col, k=1.0, stops=None):
    p.glow(m, col, r=(5, 14, 34), k=(0.7 * k, 0.6 * k, 0.5 * k))
    p.over(paint(m, stops or metal_stops(col, "#ffffff"), depth=12, rough=0.6, seed=3), m)


def hunt(p, a, b):  # galazka lisci i zloty medalion z lukiem
    for x, y, s, r in ((150, 440, 100, 200), (366, 446, 92, 60), (200, 462, 78, 170)):
        p.lay(sym("delapouite/oak-leaf", x, y, s, r), metal_stops("#5f7a38", "#e0e8a0"), depth=8, rim="#c9a45c", outline=2.4)
    p.lay(disc(256, 226, 25), GOLD, depth=9, seed=2)
    p.lay(sym("lorc/arrowhead", 256, 226, 34, 0), metal_stops("#3a2408"), depth=4, outline=0)


def bronze(p, a, b):  # brazowe opilki i moneta trofeum
    for x, y, r in ((136, 446, 38), (196, 468, 30), (372, 452, 40)):
        d = np.clip(1.0 - np.hypot(XX - x, (YY - y) / 0.62) + r, 0, 1)
        p.lay(d, GOLD, depth=12, outline=2.4, rough=0.1, wear=0.3, bump=ring(x, y, r * 0.66, 3) * 3)
    p.sparks("#e0a050", 26, 5, 256, 330, r=(110, 200), size=(1, 2.4))


def falcon(p, a, b):  # sokole pioro przy szyjce
    f = sym("lorc/feather", 384, 262, 210, rot=8)
    p.lay(solid_(f), metal_stops("#5c6e86", "#e8e0cc"), depth=16, rough=0.3, outline=2.5)
    p.lay(f, metal_stops("#b8b4a8", "#ffffff"), depth=7, outline=0, shade=0)


def solid_(m, c=5):
    return blur(ndi.binary_fill_holes(blur(m, c) > 0.42).astype(np.float32), 1.2)


def icicle(p, a, b):
    for i, (x, L, w) in enumerate(((204, 60, 10), (226, 96, 13), (250, 54, 10), (276, 112, 14), (300, 66, 11), (318, 40, 8))):
        m = path_mask(f'<path d="M{x - w} 196 L{x + w} 196 L{x + 1} {196 + L}Z"/>')
        p.lay(m, [(0, "#164068"), (0.35, "#5c9cd0"), (0.65, "#c0e8ff"), (1, "#ffffff")], depth=9, outline=2, seed=i, spec=1.2)
    p.add("#d8f0ff", smooth(fbm(9, 9, 2), 0.62, 0.9) * np.exp(-((YY - 192) / 14) ** 2) * (np.abs(XX - 262) < 70) * 1.3)
    snow(p, 410, 120, 44, k=0.9, rot=12)


def aurora(p, a, b):
    for i, (col, off, k) in enumerate((("#5affb0", 0, 0.85), ("#58c8ff", 34, 0.7), ("#a06cff", 66, 0.6))):
        y = 120 + off + 34 * np.sin(XX / 74 + i * 0.6) + 14 * np.sin(XX / 31 + i)
        u = (y - YY)
        cur = np.where(u > 0, np.exp(-u / 62), np.exp(-(u / 7) ** 2)) * (0.45 + 0.8 * fbm(20 + i, 22, 3, 0.7, 9))
        ins = np.exp(-np.clip(np.hypot((XX - 256) / 158, (YY - 322) / 142) - 0.0, 0, 9) ** 8)
        p.add(col, cur * k * (1 - blur(((np.hypot((XX - 256) / 160, (YY - 322) / 146) < 1) | ((np.abs(XX - 256) < 84) & (YY < 250))).astype(np.float32), 5) * 0.92))
        yy = 300 + off * 0.7 + 20 * np.sin(XX / 46 + i)
        u = yy - YY
        p.add(col, np.where(u > 0, np.exp(-u / 34), np.exp(-(u / 5) ** 2)) * ins * 0.6 * k)


def bloodmoon(p, a, b):
    m = disc(400, 112, 58)
    p.glow(m, "#e02a30", r=(10, 26, 60), k=(0.7, 0.6, 0.5))
    p.over(paint(m, [(0, "#1a0206"), (0.35, "#6a0e18"), (0.65, "#d04038"), (1, "#ffc0a0")], depth=50, rough=1.3, wear=1.6, seed=4), m)


def dusk(p, a, b):
    moon_glow(p, crescent(108, 118, 46, 0.45, -20), "#d8c8e8")
    stars_in(p, "#e8d0ff", 7, 4, r=115, k=0.6, big=1)


def eclipse(p, a, b):
    d = disc(256, 322, 64)
    p.rays("#ffc850", 256, 322, 22, 3, 60, 150, 0.7)
    p.glow(ring(256, 322, 65, 7), "#ffb030", r=(3, 10, 28), k=(1.3, 1.3, 1.2))
    p.over("#050308", blur(d, 1.2), 1.0)
    p.star(296, 272, 46, "#ffd880", 1.1, 2.4)


def frostfur(p, a, b):
    snow(p, 256, 330, 74, k=0.75, w=6)
    snow(p, 412, 140, 34, k=0.8, w=3, rot=20)
    snow(p, 92, 170, 26, k=0.7, w=3, rot=8)


def mist(p, a, b):
    f = warp(fbm(44, 150, 5, 1.8, 0.7), (fbm(45, 90, 3) - 0.5) * 120, (fbm(46, 90, 3) - 0.5) * 80)
    band = np.exp(-((YY - 440) / 62) ** 2) + 0.5 * np.exp(-((YY - 330) / 30) ** 2)
    p.over("#c8c0e4", smooth(f, 0.35, 0.95) * np.clip(band, 0, 1) * 0.8)


def navy(p, a, b):  # gwiazdozbior w plynie
    pts = [(178, 300), (214, 352), (262, 330), (300, 372), (338, 316), (306, 276)]
    m = path_mask('<path d="M' + " L".join(f"{x} {y}" for x, y in pts) + '" fill="none" stroke="#fff" stroke-width="2.6"/>')
    p.add("#a8c0ff", m * 0.8 + blur(m, 4) * 0.7)
    for i, (x, y) in enumerate(pts):
        p.star(x, y, 26 if i % 2 else 36, "#c0d0ff", 1.1, 1.8)


def shadow(p, a, b):
    for x in (222, 290):
        r = 0.32 if x < 256 else -0.32
        dx, dy = XX - x, YY - 322
        u, w = dx * math.cos(r) + dy * math.sin(r), -dx * math.sin(r) + dy * math.cos(r)
        e = np.clip(1.2 - (u / 23) ** 2 - (w / 9) ** 2, 0, 1)
        p.add("#a070ff", e * 1.5 + blur(e, 8) * 1.8)
        p.add("#ffffff", e ** 2 * 0.8)


def silverfur(p, a, b):
    f = sym("lorc/paw-print", 256, 326, 130)
    p.over("#2a2c38", blur(f, 3), 0.55)
    p.add("#ffffff", f * 0.4 + blur(f, 6) * 0.35)


def starlight(p, a, b):
    p.star(256, 320, 110, "#ffd870", 0.7, 3)
    stars_in(p, "#ffe8a8", 12, 9, r=120, k=0.8, big=3)
    for x, y, r in ((96, 140, 40), (420, 110, 52), (430, 300, 26), (80, 330, 24)):
        p.star(x, y, r, "#b8a0ff", 1.0, 1.8)


# id: (flakon, glowna, druga, motyw, korekty)
DYES = {
    "dye_huntgreen": ("forest", "#4a6e30", "#7ea04c", hunt, dict(cloth="#c9a45c", gain=1.15)),
    "dye_trophybronze": ("forest", "#9a6426", "#e0a050", bronze, dict(cloth="#e8d8a0", gain=1.15)),
    "dye_falconblue": ("forest", "#4c6c98", "#7c9cc8", falcon, dict(cloth="#e8e0cc", gain=1.15)),
    "dye_s1_icicle": ("glacier", "#7cb8e4", "#c4ecfc", icicle, dict(smoke="#6f9cc8", gain=0.86, gamma=1.5)),
    "dye_s1_aurora": ("midnight", "#2e4a9a", "#8fe0d0", aurora, dict(smoke="#1a2450")),
    "dye_s2_bloodmoon": ("midnight", "#8a1c2c", "#e8b8a8", bloodmoon, dict(smoke="#5a1420")),
    "dye_s2_dusk": ("midnight", "#6a4c9a", "#f0b8c8", dusk, dict(smoke="#5a4a7a")),
    "dye_s2_eclipse": ("midnight", "#1c1826", "#6a5a48", eclipse, dict(smoke="#5a4420")),
    "dye_s2_frostfur": ("glacier", "#8c9cc0", "#dde4f0", frostfur, dict(smoke="#5a6a8a", gain=0.8, gamma=1.6)),
    "dye_s2_mist": ("caravan", "#a8a0c8", "#e8e4f8", mist, dict(cloth="#4a4270")),
    "dye_s2_navy": ("midnight", "#1c2a62", "#a8b0c8", navy, dict(smoke="#28345c")),
    "dye_s2_shadow": ("midnight", "#3a3458", "#6a5a98", shadow, dict(smoke="#2a2444", gain=0.62)),
    "dye_s2_silverfur": ("caravan", "#b8bcc8", "#ffffff", silverfur, dict(cloth="#5a5a6c")),
    "dye_s2_starlight": ("glacier", "#d8a848", "#fff2c8", starlight, dict(smoke="#8a7ac8", gain=0.82, gamma=1.5)),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k in sys.argv[1:] or DYES:
        make(k).save(os.path.join(OUT, k + ".png"))
        print(k, flush=True)
