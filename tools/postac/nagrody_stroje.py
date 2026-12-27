"""The fourteen reward outfits (nagrody.py): what each wears of its source, its paint and its ornament.

base: the source outfit (roblox_b.OUTFITS), off: its layers left out, paint(p): the colours (nagrody.Paint), ornament(worn):
(nagrody.Ornament, {swatch: (w, h, painter)}). Colours are painted ones; "*" before a colour = the cloth a dye changes.
look: the name of its files in Assets.BodyB (kb_<look>, dye_<look>): small letters only, as tools/studio/import_dyes.luau reads.
Axes: +Y the back, +X the figure's left, Z up."""

import math

import numpy as np

from PIL import Image, ImageDraw

import barwniki as D
from nagrody import Ornament, cells, fbm, grid, noise, smooth, step

L = D.hex_lin
HOT, EMBER, DEEP, CHAR = "#FFD27A", "#FF7A22", "#A82C0C", "#1C1715"


# ---------------------------------------------------------------------------------------------------------------
# what several outfits share


def swatch(colour, dark=0.55, light=1.25, scale=5, seed=0, stretch=(1, 1), rim=0.0):
    """A plain material: noise and a shade across u; `rim`: a lit edge."""
    def f(w, h):
        u, v, p = grid(w, h)
        n = fbm(p * (*stretch, 1), scale, seed, 4)
        k = dark + (light - dark) * n
        k = k * (1 + rim * np.maximum(step(0.08, 0.0, v), step(0.92, 1.0, v)))
        return L(colour) * k[..., None]
    return f


def glow_ramp(t):
    """0 char, then deep red, ember, hot."""
    k = np.clip(t, 0, 1)[..., None] * 3
    a, b, c, d = (L(x) for x in (CHAR, DEEP, EMBER, HOT))
    return np.where(k < 1, a + (b - a) * k, np.where(k < 2, b + (c - b) * (k - 1), c + (d - c) * np.clip(k - 2, 0, 1)))


def cracks(p, mask, scale, wide=0.055, seed=0, glow=0.22):
    """Glowing cracks between plates of slag."""
    _, e, _ = cells(p.P, scale, seed)
    e = e + 0.05 * (noise(p.P, scale * 5, seed) - 0.5)
    p.lay(DEEP, mask * step(glow, 0.0, e) * 0.55)
    p.lay(glow_ramp(1 - 0.62 * step(0.0, wide, e)), mask * step(wide * 1.25, wide * 0.7, e))


def burnt_hem(p, layers, at, rag=0.35, scale=3.0, seed=0, line=0.035, sparks=True, width=0.45):
    """Cloth burnt from below: charred under a ragged line that still glows; `at`: its height (a number or an array)."""
    on = p.pl.of(*layers).astype(float)
    n = fbm(p.P * (1, 1, 0.6), scale, seed, 4)
    h = p.z - (at + rag * (n - 0.5) * 2)
    p.shade(0.45, on * step(width, 0.0, h))
    p.lay(CHAR, on * step(0.015, -0.03, h) * 0.95)
    p.lay(DEEP, on * step(line * 3, 0.0, np.abs(h)) * 0.6)
    p.lay(glow_ramp(1 - 0.6 * np.clip(np.abs(h) / line, 0, 1)), on * step(line, line * 0.45, np.abs(h)))
    if sparks:
        d, _, who = cells(p.P, 9, seed + 2)
        near = step(-0.5, -0.05, h) * step(0.7, 0.1, h)
        p.lay(EMBER, on * near * (who > 0.72) * step(0.17, 0.08, d))


def ash_dust(p, layers, amount=0.5, seed=4, colour="#8E8782"):
    """Pale ash on whatever faces up, and in blots."""
    on = p.pl.of(*layers).astype(float)
    up = np.clip(p.N[..., 2], 0, 1)
    p.lay(colour, on * amount * np.clip(0.75 * up + 0.35 * step(0.55, 0.75, fbm(p.P, 3.2, seed)), 0, 1), cloth=True)


def line(d, pts, w, h, colour, wide):
    q = [(x * w, y * h) for x, y in pts]
    d.line(q, fill=colour, width=int(wide * w), joint="curve")
    for x, y in q:
        r = wide * w / 2
        d.ellipse((x - r, y - r, x + r, y + r), fill=colour)


def poly(d, pts, w, h, colour):
    d.polygon([(x * w, y * h) for x, y in pts], fill=colour)


def flame_shape(cx, cy, r, lean=0.0):
    """A flame's outline, its foot at (cx, cy + r)."""
    pts = [(0, -2.1), (0.22, -1.35), (0.62, -0.75), (0.80, -0.05), (0.62, 0.62), (0, 1.0), (-0.62, 0.62), (-0.80, -0.02),
           (-0.52, -0.62), (-0.42, -0.2), (-0.20, -0.9)]
    return [(cx + x * r + lean * r * max(0, -y), cy + y * r) for x, y in pts]


# ---------------------------------------------------------------------------------------------------------------
# the Ashen Wastes


def ashen_warrior(p):
    plates = ["L3_Napiersnik", "L3_Naramienniki", "L3_Rece", "L6_Buty", "L1_Kolczuga"]
    p.swap(plates, [("#36393E #2C2F33 #3D4148 #3F434A #363A40", "#594B43"), ("#1F2124 #1E2023 #24272B #212327", "#2B2320"),
                    ("#7F848C #81878E #8E959D", "#94806C"), ("#544323 #745A2D", "#8E4C22")], g=1.1)
    p.swap(["L4_Pas", "L5_Ozdoby"], [("#3D4148 #45474B", "#4C423C"), ("#8C6E3A #94733A", "#9A5226"), ("#191311 #352A1D", "#2A1E18"),
                                     ("#838991", "#8A7A6A")])
    p.swap(["L2_Szata"], [("#381016 #41121A #571823 #22090E", "*#7C746D"), ("#4D361C", "#A85A26")], g=0.9)
    # tempered steel: straw, then copper, then a violet blue towards the rims
    metal = p.pl.of("L3_Napiersnik", "L3_Naramienniki", "L3_Rece").astype(float)
    n = fbm(p.P, 1.6, 2)
    p.lay(p.c * L("#D8924A") / 0.32, metal * step(0.50, 0.68, n) * 0.55)
    p.lay(p.c * L("#7A6A9A") / 0.20, metal * step(0.60, 0.74, fbm(p.P, 1.9, 7)) * 0.45)
    chest = p.pl.of("L3_Napiersnik").astype(float)
    far = np.hypot(p.x * 0.9, p.z - 1.12)
    cracks(p, chest * p.back * step(0.80, 0.40, far), 2.7, 0.075, 3)
    cracks(p, p.pl.of("L3_Naramienniki").astype(float) * step(0.44, 0.60, fbm(p.P, 1.7, 9)), 3.4, 0.055, 5)
    soot = p.pl.of("L2_Szata").astype(float)
    p.shade(0.50, soot * step(0.42, 0.68, fbm(p.P * (2.2, 2.2, 0.5), 2.4, 13, 4)))
    p.shade(0.55, soot * step(0.10, 0.34, p.z))
    burnt_hem(p, ["L2_Szata"], -0.92, 0.22, 3.2, 1, 0.04)
    ash_dust(p, ["L6_Buty", "L2_Szata"], 0.35)


def blades(worn):
    """Five broken blades of slag iron fanned behind the shoulders, still glowing at the tips."""
    o = Ornament()
    c = np.array(worn.back(0, 1.12, 0.0))
    for a, long, wide in ((-62, 1.10, 0.115), (-32, 1.42, 0.135), (0, 0.98, 0.12), (32, 1.62, 0.14), (62, 1.22, 0.115)):
        q = math.radians(a)
        d = np.array([math.sin(q), 0.0, math.cos(q)])
        side = np.array([math.cos(q), 0, -math.sin(q)])
        base = c + d * 0.16 + (0, 0.06, 0)
        # each blade leans in as far as the plates (and the hair above them) let it: no gap seen from the side
        lean = -0.30
        for t in np.linspace(0.2, 1.0, 12):
            for s in (-0.8, 0, 0.8):
                x, _, z = base + d * long * t + side * wide * s
                w = worn.back(x, z)
                y = w[1] if w is not None else -1.0
                if z > 1.95 and abs(x) < 0.62:
                    y = max(y, 0.60)
                lean = max(lean, (y + 0.045 - base[1]) / (long * t))
        d[1] = min(lean, 0.12)
        mid, tip = base + d * long * 0.72, base + d * long
        t = 0.034
        y = np.array([0, t, 0])
        cut = 0.55 if a in (0, 62) else 0.0  # broken off short, on the slant
        e = tip + side * wide * (0.5 if cut else 0)
        f = tip - side * wide * 0.6 - d * long * 0.12 if cut else tip
        for s in (1, -1):  # the back side seen by the camera, then the front
            r = y * s
            pts = [base + r, base + side * wide * 0.7, mid + side * wide, e, f, mid - side * wide, base - side * wide * 0.7]
            uv = [(0.5, 0), (1, 0), (1, 0.72), (0.75, 1), (0.25, 0.9 if cut else 1), (0, 0.72), (0, 0)]
            m, muv = mid + r, (0.5, 0.72)
            fs = [(0, 1, 2), (0, 2, "m"), ("m", 2, 3), ("m", 3, 4), ("m", 4, 5), (0, "m", 5), (0, 5, 6)]
            if not cut:
                fs[3] = None
            for tri in filter(None, fs):
                q3 = [m if k == "m" else pts[k] for k in tri]
                u3 = [muv if k == "m" else uv[k] for k in tri]
                n = np.cross(q3[1] - q3[0], q3[2] - q3[0])
                if n[1] * s < 0:
                    q3, u3 = q3[::-1], u3[::-1]
                o.face(q3, "ostrze", u3)
    # the boss that holds them: a ring of eight with an ember in it
    b = c + (0, 0.02, 0)
    ring = [[b + (math.cos(k * math.pi / 4) * r, h, math.sin(k * math.pi / 4) * r) for k in range(8)] for r, h in
            ((0.27, 0.0), (0.25, 0.12), (0.17, 0.14), (0.0, 0.10))]
    for i in range(3):
        for k in range(8):
            j = (k + 1) % 8
            tile = "zar" if i == 2 else "ostrze"
            v0, v1 = (0.2, 0.5) if i == 2 else (0.05, 0.3)
            if i == 2:
                o.face([ring[2][j], ring[2][k], ring[3][0]], tile, [(j / 8, 0), (k / 8, 0), (0.5, 1)])
            else:
                o.face([ring[i][j], ring[i][k], ring[i + 1][k], ring[i + 1][j]], tile, [(1, v0), (0, v0), (0, v1), (1, v1)])

    def blade(w, h):
        u, v, q = grid(w, h)
        n = fbm(q * (3, 14, 1), 1.0, 3, 4)
        base = L("#4A403A") * (0.5 + 1.0 * n)[..., None] * (1 + 0.8 * step(0.44, 0.5, u) * step(0.56, 0.5, u))[..., None]
        base = base * (1 + 0.9 * np.maximum(step(0.06, 0.0, u), step(0.94, 1.0, u)))[..., None]
        t = step(0.52, 1.0, v + 0.22 * (fbm(q * (5, 7, 1), 1.0, 8) - 0.5))
        return base * (1 - step(0.05, 0.3, t))[..., None] + glow_ramp(0.25 + 0.75 * t) * step(0.05, 0.3, t)[..., None]

    def coal(w, h):
        u, v, q = grid(w, h)
        return glow_ramp(0.45 + 0.55 * v - 0.4 * (fbm(q * (8, 3, 1), 1.0, 2) > 0.6))
    return o, {"ostrze": (64, 128, blade), "zar": (48, 24, coal)}


def ashen_mage(p):
    p.heal(["L5_Peleryna"], (-0.62, 0.62, 0.15, 1.35))
    p.swap(["L2_Szata", "L1_Spodnia"], [("#3D3041 #2B222E #453943 #332F37", "*#3B3938"), ("#624280 #5C4962", "#6A3020"),
                                        ("#676165 #756E73 #585357", "#5A5450"), ("#816839", "#8A5A34")], g=0.9)
    p.swap(["L5_Peleryna"], [("#2E2B32 #19171C #55515D", "#2A2525"), ("#3D2D48 #271D2E", "#2A2322"), ("#6B4B8C", "#9A3A16")], g=0.95)
    p.swap(["L6_Pas", "L7_Buty"], [("#3F2D23 #2A1E18 #3E3029 #201916", "#2E2624"), ("#6E4A91", "#A8421A"), ("#6A562D #B2914D", "#7A6A62"),
                                   ("#B5A788", "#8A8078"), ("#35313A #6A6164", "#4A4442")])
    # the mountain that burns: a black cone, its rivers of fire and the smoke over it
    box = (-1.05, 1.05, -0.95, 1.45)

    def mountain(d, w, h):
        for k, (x, y, r) in enumerate(((0.50, 0.30, 0.085), (0.43, 0.235, 0.075), (0.545, 0.20, 0.085), (0.47, 0.145, 0.065), (0.57, 0.115, 0.05))):
            d.ellipse(((x - r) * w, y * h - r * w, (x + r) * w, y * h + r * w), fill="#5C514D")
        ridge = [(0.10, 0.74), (0.19, 0.655), (0.25, 0.64), (0.35, 0.49), (0.385, 0.475), (0.43, 0.365), (0.57, 0.365), (0.615, 0.45), (0.66, 0.48),
                 (0.74, 0.60), (0.80, 0.62), (0.90, 0.74), (0.72, 0.70), (0.60, 0.78), (0.50, 0.72), (0.36, 0.79), (0.24, 0.71)]
        poly(d, ridge, w, h, "#0C0A0A")
        line(d, ridge[:12], w, h, "#8A3A18", 0.010)
        for pts, wide in (([(0.50, 0.37), (0.49, 0.43), (0.53, 0.49), (0.485, 0.56), (0.51, 0.63), (0.49, 0.70)], 0.034),
                          ([(0.485, 0.42), (0.43, 0.49), (0.44, 0.56), (0.37, 0.64), (0.35, 0.74)], 0.022),
                          ([(0.525, 0.48), (0.59, 0.54), (0.585, 0.60), (0.655, 0.67)], 0.020)):
            line(d, pts, w, h, "#C23A0E", wide * 1.7)
            line(d, pts, w, h, "#FF7A22", wide)
            line(d, pts, w, h, "#FFD27A", wide * 0.35)
        poly(d, [(0.43, 0.367), (0.57, 0.367), (0.54, 0.392), (0.50, 0.40), (0.46, 0.392)], w, h, "#FFB04A")
        for x, y, r in ((0.36, 0.30, 7), (0.64, 0.28, 8), (0.40, 0.19, 5), (0.68, 0.36, 6), (0.33, 0.40, 5), (0.61, 0.20, 5), (0.29, 0.33, 4)):
            d.ellipse((x * w - r, y * h - r, x * w + r, y * h + r), fill="#FF9A3A")
    p.crest(["L5_Peleryna"], box, mountain, 0.3)
    burnt_hem(p, ["L2_Szata"], -1.42, 0.14, 4.0, 2, 0.028)
    cracks(p, p.pl.of("L2_Szata") * step(-0.5, -1.3, p.z) * 0.9, 2.6, 0.035, 6, 0.12)
    # the glass grows out of the left shoulder: its fire runs down the chest and thins out over the heart
    far = np.hypot((p.x - 0.62) * 0.95, p.z - 1.52) + 0.25 * (fbm(p.P, 2.6, 21) - 0.5)
    chest = p.pl.of("L2_Szata") * step(0.0, 0.25, -p.N[..., 1]) * step(0.45, 0.62, p.z)
    p.shade(0.55, chest * step(1.05, 0.35, far))
    cracks(p, chest * step(1.12, 0.72, far), 3.0, 0.075, 23, 0.26)
    ash_dust(p, ["L5_Peleryna", "L2_Szata"], 0.22, colour="#6E6662")


def obsidian(worn):
    """One great broken block of black glass grown out of the left shoulder, embers in its root; the right one is bare."""
    o = Ornament()
    o.sharp = 12
    for x, y, axis, long, r, sides, turn, cut in ((0.80, 0.10, (0.36, 0.12, 1.0), 1.60, 0.35, 6, 0.3, 0.42),
                                                  (0.70, 0.42, (0.16, 0.55, 1.0), 0.86, 0.20, 5, 0.9, 0.40),
                                                  (1.10, -0.10, (0.95, -0.25, 1.0), 0.66, 0.17, 5, 0.1, 0.45)):
        at = worn.top(x, y, -0.16)
        while at is None or at[2] < 1.30:
            x *= 0.94
            at = worn.top(x, y, -0.16)
        o.block(at, axis, long, r, sides, "obsydian", turn, cut, 0.85, (0.8, -0.6))

    def glass(w, h):
        u, v, q = grid(w, h)
        facet = np.array([0.45, 1.7, 0.75, 0.35, 1.25, 0.9])[np.clip((u * 6).astype(int), 0, 5)]
        streak = fbm(q * (8, 2.0, 1), 1.0, 5, 3)
        c = L("#2A2730") * (facet * (0.6 + 0.8 * streak))[..., None]
        c = c + L("#A8B8D0") * (0.40 * step(0.05, 0.0, np.abs((u * 6) % 1 - 0.05)) * step(0.12, 0.4, v))[..., None]
        c = np.where((v > 0.88)[..., None], L("#4E4C5C") * (0.7 + 0.6 * streak)[..., None], c)
        root = step(0.36, 0.0, v + 0.26 * (fbm(q * (9, 5, 1), 1.0, 9) - 0.5))
        c = c * (1 - root[..., None]) + glow_ramp(0.2 + 0.8 * root) * root[..., None]
        vein = step(0.030, 0.0, np.abs(fbm(q * (5, 2.6, 1), 1.0, 12) - 0.5)) * step(0.70, 0.30, v)
        return c * (1 - vein[..., None]) + L(EMBER) * vein[..., None]
    return o, {"obsydian": (96, 128, glass)}


def ashen_cleric(p):
    p.heal(["L3_Wierzch"], (-0.80, 0.80, -0.35, 1.66))
    p.swap(["L1_Alba", "L2_Szata"], [("#A4A096 #CAC0A8 #CCC7BB #A29D91 #D4CEBF #B7AD95 #908978", "*#716C68"), ("#B59654", "#A8662E"),
                                     ("#2C434F #39494D", "#33292A")], g=1.15)
    p.swap(["L3_Wierzch"], [("#CFC3A9 #84835D", "#4E4745"), ("#172329 #2D4450", "#6A2A18"), ("#C2A75B #725D33", "#B06A2E")], g=1.1)
    p.swap(["L4_Pas", "L5_Ozdoby", "L6_Buty"], [("#2B1D13 #472F1F #5B3E28 #2F2014", "#33241E"), ("#B4904B #8C6F38 #8D753D #DDCE6E", "#A2602C")])
    # the flame kept in a cupped ring, on the back
    box = (-0.60, 0.60, 0.25, 1.55)

    def flame(d, w, h):
        cx, cy, k = 0.5, 0.52, w / h
        for r, col in ((0.40, "#B06A2E"), (0.355, "#2A2322")):
            d.ellipse(((cx - r) * w, cy * h - r * w, (cx + r) * w, cy * h + r * w), fill=col)
        for r, col in ((0.19, "#C23A0E"), (0.145, "#FF7A22"), (0.082, "#FFD27A")):
            pts = [(cx + (x - cx), cy + 0.085 + (y - cy) * k) for x, y in flame_shape(cx, cy, r)]
            poly(d, pts, w, h, col)
        line(d, [(0.30, 0.60), (0.36, 0.70), (0.50, 0.735), (0.64, 0.70), (0.70, 0.60)], w, h, "#D8A05A", 0.035)
    p.crest(["L3_Wierzch"], box, flame, 0.35)
    burnt_hem(p, ["L2_Szata"], -1.70, 0.16, 3.4, 4, 0.032)
    burnt_hem(p, ["L3_Wierzch"], -1.32, 0.10, 4.2, 6, 0.022, sparks=False, width=0.2)
    ash_dust(p, ["L2_Szata", "L3_Wierzch"], 0.40, colour="#A29C97")


def candles(worn):
    """A bronze yoke behind the neck with seven candles burnt to different heights, three of them alight."""
    o = Ornament()
    pts = []
    for k in range(9):
        a = math.radians(-78 + 19.5 * k)
        x, y = 0.98 * math.sin(a), 0.10 + 0.74 * math.cos(a)
        pts.append((x, y, 1.86 + 0.05 * math.cos(a)))
    o.tube(pts, 0.05, 4, "braz", 0.8, up=(0, 0, 1), v1=1)
    for k, (tall, lit) in enumerate(((0.30, 1), (0.50, 1), (0.24, 0), (0.12, 0), (0.18, 1), (0.42, 0), (0.34, 1))):
        a = math.radians(-72 + 24 * k)
        x, y = 0.98 * math.sin(a), 0.10 + 0.74 * math.cos(a)
        z = 1.90 + 0.05 * math.cos(a)
        o.tube([(x, y, z), (x, y, z + 0.055)], [0.06, 0.115], 6, "braz", caps=True, v0=0.2, v1=0.9)
        o.tube([(x, y, z + 0.05), (x, y, z + 0.05 + tall * 0.6), (x + 0.012, y, z + 0.05 + tall)], [0.078, 0.066, 0.058], 6, "wosk")
        if lit:
            f = z + 0.05 + tall
            o.tube([(x, y, f), (x, y, f + 0.075), (x + 0.02, y, f + 0.24)], [0.018, 0.055, 0], 5, "plomien", caps=False)
    # the old sun on the breast is under a round copper with a flame on it
    c = np.array(worn.front(0, 1.10, 0.02))
    ring = [[c + (math.cos(q) * r, y, math.sin(q) * r) for q in np.arange(10) * math.pi / 5] for r, y in ((0.215, 0.09), (0.20, -0.03), (0.165, -0.01))]
    for i in range(2):
        for k in range(10):
            j = (k + 1) % 10
            o.face([ring[i][k], ring[i][j], ring[i + 1][j], ring[i + 1][k]], "braz", [(0, 0.5), (1, 0.5), (1, 0.97), (0, 0.97)])
    o.face(ring[2], "medal", [(0.5 + 0.5 * math.cos(q), 0.5 + 0.5 * math.sin(q)) for q in np.arange(10) * math.pi / 5])
    # two brackets down to the shoulder blades
    for s in (1, -1):
        q = worn.back(0.42 * s, 1.42, 0.02)
        o.tube([(0.42 * s, 0.10 + 0.74 * 0.90, 1.88), (0.42 * s, max(q.y + 0.10, 0.72), 1.66), tuple(q)], [0.04, 0.045, 0.035], 4, "braz")

    def wax(w, h):
        u, v, q = grid(w, h)
        run = noise(q * (9, 1, 1), 1.0, 4)
        k = 0.72 + 0.35 * v + 0.25 * step(0.0, 0.1, v - 1.1 + 0.8 * run)
        c = L("#C9BBA2") * k[..., None]
        return c * (1 - 0.7 * step(0.9, 1.0, v)[..., None]) + L("#FFB04A") * (0.5 * step(0.72, 1.0, v))[..., None]

    def fire(w, h):
        u, v, _ = grid(w, h)
        return glow_ramp(0.60 + 0.5 * step(0.55, 0.0, v) + 0.12)

    def medal(w, h):
        im = Image.new("RGB", (w * 4, h * 4), "#241C1A")
        q = ImageDraw.Draw(im)
        for r, col in ((0.24, "#C23A0E"), (0.18, "#FF7A22"), (0.10, "#FFD27A")):
            poly(q, flame_shape(0.5, 0.63, r), w * 4, h * 4, col)
        return D.lin(np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0)
    return o, {"medal": (48, 48, medal), "braz": (48, 48, swatch("#A8662E", 0.35, 1.7, 6, 1, rim=0.5)), "wosk": (32, 48, wax), "plomien": (24, 40, fire)}


def ashen_hunter(p):
    p.heal(["Peleryna"], (-1.2, 1.2, 0.0, 1.5))
    p.swap(["Peleryna"], [("#1E273A #171E2D #0F131D", "#241C1A"), ("#696D72", "#5A3A28"), ("#652F23", "#2A1C18")], g=0.8)  # the lining shows in a run: as dark as the hide
    p.swap(["Kaftan", "Koszula"], [("#413045 #291E2C #110C15", "*#6A3220"), ("#923D2A", "#A05A26"), ("#241C17", "#4A3024"),
                                   ("#9398A0 #66625B #77736A", "#A08A70")], g=0.95)
    p.swap(["Kubrak", "Karwasze", "Pas", "Buty"], [("#3F322A #302520 #352F2A #3A2D24 #0F0C0C #171211", "#452A1E"), ("#7C5C40 #B68962 #513F34", "#7A4A26"),
                                                   ("#8B8275 #4B4F55 #61646B", "#8A7A6A"), ("#505166", "#B8582A")])
    p.swap(["Spodnie"], [("#121318 #393C43 #2B2E34", "#3A322E")])
    # the hide of a salamander: glossy black with its own fire-coloured blots, and pale dots on the seams of the scales
    cape = p.pl.of("Peleryna").astype(float) * step(-0.2, 0.05, p.N[..., 1] + 0.6 * np.abs(p.N[..., 0]) + p.N[..., 2])
    _, e, who = cells(p.P * (1, 0.5, 1), 5.2 * 3, 1)
    p.shade(0.62, cape * step(0.16, 0.02, e))
    q = p.P * (1.0, 0.45, 0.72)
    d, _, who = cells(q, 3.6, 6, 0.95)
    low = step(0.75, -0.10, p.z)
    blot = (0.16 + 0.24 * low) * (0.7 + 0.5 * who) - d - 0.22 * (fbm(p.P, 7.0, 3) - 0.5)
    tail = [(0.51, 1.0), (0.50, 0.89), (0.57, 0.76), (0.63, 0.61), (0.56, 0.47), (0.40, 0.39), (0.24, 0.30), (0.17, 0.16), (0.25, 0.02), (0.45, -0.03)]
    near = np.min([np.hypot(p.x - x, p.z - z) for x, z in tail], 0)
    on = cape * (who > 0.45 - 0.35 * low) * np.maximum(step(0.20, 0.34, near), 1 - p.back)  # dark round the salamander's tail
    p.lay("#8A2A0C", on * step(-0.06, 0.0, blot))
    p.lay("#C25A18", on * step(0.0, 0.05, blot))
    p.lay("#DE9238", on * step(0.12, 0.22, blot) * 0.6)
    p.shade(0.72, cape * step(0.10, 0.0, e) * step(0.0, 0.05, blot))
    ash_dust(p, ["Buty", "Spodnie"], 0.35)


def salamander(worn):
    """A fat dark orange salamander asleep over the left shoulder: its hind legs spread on the capelet, its tail an S down it."""
    o = Ornament()
    o.sharp = 70
    body = [(None, 0.120), (None, 0.150), (None, 0.190), (None, 0.250), ((0.61, 1.50), 0.280), ((0.57, 1.28), 0.270), ((0.51, 1.06), 0.220),
            ((0.50, 0.89), 0.180), ((0.57, 0.76), 0.162), ((0.63, 0.61), 0.148), ((0.56, 0.47), 0.135), ((0.40, 0.39), 0.122), ((0.24, 0.30), 0.108),
            ((0.17, 0.16), 0.092), ((0.25, 0.02), 0.070), ((0.41, -0.04), 0.045), ((0.55, 0.01), 0.0)]
    pts = [worn.front(0.56, 1.34, 0.13), worn.front(0.61, 1.56, 0.17), worn.top(0.64, -0.10, 0.15), worn.top(0.62, 0.20, 0.17)]
    # the tail stays within x 0.1..0.7: farther out the arm lifts the capelet over it in a run
    pts += [worn.back(*at, 0.54 * r + 0.015) for at, r in body[4:]]
    pts = [np.array(q) for q in pts]
    r = [q for _, q in body]
    for _ in range(2):  # the way over the shoulder rounded, the S of the tail kept
        pts = [pts[0]] + [(a + 2 * b + c) / 4 if i < 5 else np.array([b[0], (a[1] + 2 * b[1] + c[1]) / 4, b[2]])
                          for i, (a, b, c) in enumerate(zip(pts, pts[1:], pts[2:]))] + [pts[-1]]
    pts = [q + (0, 0.02 if i > 3 else 0, 0.02 if i < 5 else 0) for i, q in enumerate(pts)]
    o.tube(pts, r, 8, "skora", 0.72, up=(1, 0, 0), v0=0.0, v1=1.0)
    # the head: broad and flat, asleep on the breast, a small eye on either side of the crown
    a, b = pts[0], pts[1]
    d = np.array([-0.22, 0.0, -1.0])
    d /= np.linalg.norm(d)
    side = np.array([-d[2], 0, d[0]]) * -1
    a = a + (0, -0.01, 0)
    where = lambda t: worn.front(*(a + d * t)[[0, 2]], 0.0)[1]  # noqa: E731
    line_ = [a] + [np.array([*(a + d * t)[:1], where(t) - lift, (a + d * t)[2]]) for t, lift in ((0.08, 0.11), (0.20, 0.10), (0.32, 0.085), (0.44, 0.07), (0.51, 0.06))]
    line_[1][1] = min(line_[1][1], a[1] + 0.03)
    rings = []
    for q, (wide, high) in zip(line_, ((0.120, 0.115), (0.128, 0.105), (0.188, 0.100), (0.170, 0.080), (0.130, 0.060), (0.064, 0.038))):
        rings.append([q + side * wide * math.sin(k * math.pi / 5) + np.array([0, -high * math.cos(k * math.pi / 5), 0]) for k in range(10)])
    for i in range(5):
        for k in range(10):
            j = (k + 1) % 10
            uv = [(k / 10, 1 - i / 5), ((k + 1) / 10, 1 - i / 5), ((k + 1) / 10, 1 - (i + 1) / 5), (k / 10, 1 - (i + 1) / 5)]
            f = [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]]
            n, out = np.cross(f[1] - f[0], f[2] - f[0]), (f[0] + f[2]) / 2 - (line_[i] + line_[i + 1]) / 2
            o.face(*((f, "glowa", uv) if n @ out > 0 else (f[::-1], "glowa", uv[::-1])))
    o.face(rings[5][::-1] if np.cross(rings[5][1] - rings[5][0], rings[5][2] - rings[5][0]) @ d < 0 else rings[5], "glowa", [(0.25, 0.02)] * 10)
    for s in (1, -1):
        e = line_[2] + side * 0.118 * s + np.array([0, -0.066, 0.02])
        o.tube([e + (0, 0.03, 0), e + (0, -0.016, 0), e + (0, -0.034, 0)], [0.036, 0.031, 0.0], 6, "oko", up=(0, 0, 1), caps=False)

    def leg(at, elbow, toe, thick, spread):
        """A leg lying on the cloth, three fingers fanned at its end."""
        o.tube([at, elbow, toe], [thick * 1.25, thick, thick * 0.9], 5, "skora", v0=0.42, v1=0.55)
        go = (toe - elbow) / np.linalg.norm(toe - elbow)
        for k in (-0.7, 0, 0.7):
            o.tube([toe - go * 0.02, toe + (go * math.cos(k) + spread * math.sin(k)) * 0.19 * (1 if k else 1.1)], [thick * 0.62, 0], 3, "skora", caps=False, v0=0.42, v1=0.5)
    for s, t in ((1, (0.26, -0.10, -0.16)), (-1, (-0.20, -0.16, -0.06))):  # the fore legs hold on to the shoulder
        at = pts[2] + np.array([0.13 * s, 0, 0])
        t = np.array(t)
        leg(at, at + t * 0.6 + (0, 0, 0.05), at + t * 1.25 - (0, 0, 0.03), 0.052, np.array([0.0, 0.7, 0.7]))
    lie = lambda x, z, out: np.array(worn.back(x, z, out))  # noqa: E731
    for hip, knee, toe in (((0.68, 1.12), (0.93, 1.20), (0.99, 0.94)), ((0.41, 1.12), (0.13, 1.20), (0.01, 0.95))):  # the hind ones to both sides
        leg(lie(*hip, 0.12), lie(*knee, 0.09), lie(*toe, 0.09), 0.078, np.array([1.0, 0, 0]))

    def hide(w, h):  # u round the body, v from the neck to the tail's end: small scales, big black blots
        u, v, q = grid(w, h)
        c = L("#8E430F") * (0.72 + 0.6 * fbm(q * (8, 20, 1), 1.0, 2))[..., None]
        ring = np.stack([np.cos(u * 2 * np.pi) * 0.42, np.sin(u * 2 * np.pi) * 0.42, v * 3.4], -1)
        d, _, who = cells(ring, 2.3, 4, 0.95)
        k = (step(-0.03, 0.03, 0.31 + 0.12 * who - d) * (who > 0.22))[..., None]
        c = c * (1 - k) + L("#1A1412") * k
        return c * scales(u * 14, v * 46)[..., None]

    def scales(a, b):
        """Rows of round scales: a dark seam under each, its middle lit."""
        row = np.floor(b)
        x, y = (a + 0.5 * (row % 2)) % 1 - 0.5, b - row
        r_ = np.hypot(x * 1.5, y - 0.75)
        return 0.62 + 0.75 * step(0.78, 0.30, r_)

    def eye(w, h):
        u, v, _ = grid(w, h)
        c = L("#0E0A08") * np.ones((w * h, 1)).reshape(h, w, 1)
        return np.where((v < 0.30)[..., None], L("#6A300C"), c)  # the lid's rim

    def face(w, h):  # u round the head (0 = its top), v from the snout to the neck
        u, v, q = grid(w, h)
        top = np.minimum(u, 1 - u) * 2
        c = L("#94480F") * (0.75 + 0.5 * fbm(np.stack([np.cos(u * 6.283), np.sin(u * 6.283), v * 3], -1), 2.0, 2))[..., None]
        dot = lambda t, y, r: step(0.02, -0.02, np.hypot((top - t) * 1.1, (v - y) * 0.75) - r)  # noqa: E731
        crown = np.maximum(dot(0.0, 0.80, 0.15 + 0.03 * np.sin(v * 25)), dot(0.0, 0.46, 0.07))
        crown = np.maximum(crown, step(0.03, 0.015, np.hypot(top - 0.12, (v - 0.10) * 0.8)))  # nostrils
        mouth = step(0.035, 0.015, np.abs(top - 0.48)) * step(0.72, 0.62, v)
        k = np.maximum(crown, mouth)[..., None]
        c = c * (1 - k) + L("#17110F") * k
        return c * scales(u * 20, v * 13)[..., None]
    return o, {"skora": (112, 224, hide), "glowa": (112, 80, face), "oko": (16, 16, eye)}


# ---------------------------------------------------------------------------------------------------------------
# Duskwood


BARK, MOSS, LICHEN = "#4A3A2A", "#5E7232", "#9BA36A"


def mossy(p, layers, amount=0.8, top=0.9, low=None, seed=1, colour=MOSS):
    """Moss that has grown on the shoulders and in blots, lichen on it; `low`: also up from this height."""
    on = p.pl.of(*layers).astype(float)
    n = fbm(p.P, 4.5, seed, 4)
    k = step(0.35, 0.95, np.clip(p.N[..., 2], 0, 1) + 0.35 * (n - 0.5)) * step(top - 0.4, top + 0.3, p.z)
    if low is not None:
        k = np.maximum(k, step(low + 0.35, low - 0.15, p.z + 0.9 * (n - 0.5)))
    k = on * amount * step(0.35, 0.6, k + 0.5 * (n - 0.5))
    grain = 0.55 + 0.9 * fbm(p.P, 26, seed + 3, 2)
    p.lay(L(colour) * grain[..., None], k)
    d, _, who = cells(p.P, 7, seed + 1)
    p.lay(LICHEN, k * (who > 0.8) * step(0.26, 0.16, d) * 0.8)


def bark(w, h):
    u, v, q = grid(w, h)
    n = fbm(q * (12, 3, 1), 1.0, 6, 4)
    c = L("#5A4632") * (0.35 + 1.3 * n)[..., None]
    k = step(0.52, 0.66, fbm(q * (5, 6, 1), 1.0, 9))[..., None]
    return c * (1 - k) + L(MOSS) * (0.6 + 0.8 * n)[..., None] * k


def leafy(colour, vein="#A8B070", seed=2):
    def f(w, h):
        u, v, q = grid(w, h)
        c = L(colour) * (0.7 + 0.7 * fbm(q * (6, 6, 1), 1.0, seed))[..., None] * (0.75 + 0.5 * v)[..., None]
        k = np.maximum(step(0.045, 0.01, np.abs(u - 0.5)), 0.6 * step(0.10, 0.0, np.abs(((v - np.abs(u - 0.5) * 0.9) * 6) % 1 - 0.5)))
        return c * (1 - 0.6 * k[..., None]) + L(vein) * 0.6 * k[..., None]
    return f


def tree(ink):
    def f(d, w, h):
        rng = np.random.default_rng(4)

        def grow(x, y, a, long, wide, n):
            x2, y2 = x + math.sin(a) * long, y - math.cos(a) * long * w / h
            line(d, [(x, y), (x2, y2)], w, h, ink, wide)
            if n:
                for t in (-0.55, 0.05, 0.6)[: 3 if n > 1 else 2]:
                    grow(x2, y2, a + t + rng.uniform(-0.12, 0.12), long * rng.uniform(0.62, 0.8), wide * 0.62, n - 1)
        grow(0.5, 0.80, 0.0, 0.21, 0.085, 4)
        for a in (-1.15, -0.55, 0.0, 0.6, 1.2):
            x, y = 0.5 + math.sin(a) * 0.17, 0.80 + math.cos(a) * 0.12
            line(d, [(0.5, 0.79), ((0.5 + x) / 2 + 0.01, (0.79 + y) / 2 - 0.01), (x, y)], w, h, ink, 0.028)
    return f


def wood_warrior(p):
    p.heal(["L3_Komza"], (-0.70, 0.70, -0.1, 1.6))
    p.swap(["L3_Komza"], [("#6B6853", "*#28473A"), ("#1E2941 #1E232D #102143", "#1C3029"), ("#A8874A #726446", "#8A7A44")], g=1.0)
    p.swap(["L1_Przeszywanica"], [("#181F2E #1A2234 #1E283D", "#33301F"), ("#322B24 #433B31", "#4A3B28")])
    p.swap(["L2_Kolczuga", "L5_Zbroja", "L5_Ozdoby"], [("#292B2D #393C40 #4A4D53", "#3B3E36"), ("#5D6368 #868D93 #AFB5BB", "#7C8274"), ("#826433 #987F49", "#7E6A3C"),
                                                       ("#2E2016 #654630", "#4A3626"), ("#8B3A28", "#6E7A34")])
    p.swap(["L4_Pas", "L6_Buty"], [("#553A26 #2E2017 #5A3D28 #271A11", "#46331F"), ("#866948 #D3CA7A #7A563C", "#7E6A44")])
    p.crest(["L3_Komza"], (-0.93, 0.93, 0.43, 1.88), tree("#DAD6A2"), 0.15)
    mossy(p, ["L5_Zbroja", "L3_Komza"], 0.85, 1.35, None, 2)
    mossy(p, ["L3_Komza"], 0.7, 9, -0.75, 5)


def branch(worn):
    """A mossy oak branch grown out of the right pauldron, three leaves still on it."""
    o = Ornament()
    r = worn.top(-0.98, 0.05, -0.08)
    a = np.array(r)
    q = [a, a + (-0.10, 0.10, 0.34), a + (0.04, 0.16, 0.66), a + (-0.06, 0.20, 1.02), a + (0.10, 0.22, 1.36)]
    o.tube(q, [0.11, 0.085, 0.07, 0.05, 0.0], 6, "kora", caps=False)
    for i, d, long in ((1, (-0.75, 0.15, 0.65), 0.55), (2, (0.70, 0.20, 0.72), 0.52), (3, (-0.72, 0.10, 0.70), 0.40), (2, (-0.3, 0.8, 0.5), 0.30)):
        d = np.array(d) / np.linalg.norm(d)
        m = q[i] + d * long * 0.55 + (0, 0, 0.03)
        o.tube([q[i], m, q[i] + d * long + (0, 0, 0.10)], [0.05, 0.035, 0], 5, "kora", caps=False, v0=0.3)
    for i, d in ((1, (0.9, 0.3, 0.1)), (2, (-0.9, 0.35, 0.1)), (3, (0.9, 0.3, 0.2)), (0, (-0.9, 0.5, 0.2)), (0, (0.2, 0.9, -0.1)), (3, (-0.4, 0.6, -0.5))):
        d = np.array(d) / np.linalg.norm(d)
        o.leaf(q[i], q[i] + d * 0.34, (d[2] * -1, 0.2, d[0]), 0.10, "lisc", 0.04, (0, 1, 0))
    top = q[3] + (q[4] - q[3]) * 0.72  # the last one grows on from the twig's end
    o.leaf(top, q[4] + (0.10, 0.03, 0.17), (1, 0.2, -0.5), 0.10, "lisc", 0.03, (0, 1, 0))
    return o, {"kora": (48, 96, bark), "lisc": (32, 48, leafy("#6E7F33"))}


def wood_mage(p):
    p.heal(["L3_Plaszcz"], (-0.75, 0.75, 0.70, 1.62))
    p.swap(["L3_Plaszcz"], [("#55798F #1D253D #0E1736", "#3E4F28"), ("#8EA9B9", "#5C6C38"), ("#B1B7BC #646A72", "#9A9A72")], g=0.9)
    p.swap(["L2_Szata"], [("#37294A #2D223D #1D243F", "*#22361F"), ("#7A808F #C2C8CE #514F66", "#A8A67C")], g=1.0)
    p.swap(["L1_Spodnia"], [("#8E9BA3 #818D95 #768793", "#6A5A42"), ("#242943", "#2C261C"), ("#3B5C72 #476477", "#7E6A3C")])
    p.swap(["L4_Pas", "L5_Ozdoby", "L6_Buty"], [("#23202D #383143 #1C1923 #18161E", "#33271C"), ("#666B70 #8C9094 #606367", "#7A7254"), ("#3D7A95 #3C627B #7DA1B1 #688E9E", "#C08A34"),
                                                ("#C7D0D6 #B2B7BD", "#B9B38C"), ("#693D1F #71593C #6F4E27", "#5E4428")])
    mossy(p, ["L3_Plaszcz"], 0.55, 1.2, None, 3)

    box = p.pl.of("L3_Plaszcz") * p.back * step(0.90, 0.70, np.abs(p.x)) * step(0.62, 0.80, p.z) * step(1.66, 1.50, p.z) * step(0.10, 0.02, p.metal)
    y = D.lum(p.c)  # where the source's star was: the cape's own green again
    p.lay(L("#34482A") * np.clip(y / max(np.median(y[box > 0.5]), 1e-4), 0.5, 1.7)[..., None], box)

    def moons(d, w, h):  # the three moons: waxing, full, waning
        k, ink = w / h, "#DCD6B4"
        for sg in (1, -1):
            c, r = 0.5 - 0.29 * sg, 0.17
            a = [(c + r * sg * -math.cos(t) * 1.0, 0.5 + r * math.sin(t) * k) for t in np.linspace(-1.5, 1.5, 15)]
            b = [(c + r * sg * (-math.cos(t) * 0.45), 0.5 + r * math.sin(t) * k) for t in np.linspace(1.5, -1.5, 15)]
            poly(d, a + b, w, h, ink)
        for r, col in ((0.165, ink), (0.125, "#2C3A1E"), (0.07, "#D8A03A")):
            d.ellipse(((0.5 - r) * w, 0.5 * h - r * w, (0.5 + r) * w, 0.5 * h + r * w), fill=col)
    p.crest(["L3_Plaszcz"], (-0.84, 0.84, 0.58, 1.58), moons, 0.25)


def twigs(worn):
    """Two crooked boughs from the shoulders, bent together behind the head, pale mushrooms on them."""
    o = Ornament()
    for s in (1, -1):
        a = np.array(worn.top(0.78 * s, 0.22, -0.06))
        turn = lambda x, y, z: a + (s * (x * 0.94 + z * 0.342), y, z * 0.94 - x * 0.342)  # noqa: E731,B023  20 degrees outwards
        q = [a, turn(0.14, 0.10, 0.30), turn(0.05, 0.22, 0.62), turn(0.20, 0.26, 0.92), turn(0.02, 0.26, 1.20 + 0.12 * s)]
        o.tube(q, [0.10, 0.08, 0.065, 0.045, 0], 6, "kora", caps=False)
        for i, d, long in ((1, (0.9 * s, 0.1, 0.5), 0.36), (2, (-0.75 * s, 0.1, 0.65), 0.40), (3, (0.8 * s, 0, 0.6), 0.34)):
            d = np.array(d)
            o.tube([q[i], q[i] + d * long * 0.5 + (0, 0, -0.03), q[i] + d * long + (0, 0, 0.06)], [0.045, 0.03, 0], 5, "kora", caps=False, v0=0.3)
        for i, d, r in ((0, (0.10 * s, 0.10, 0.10), 0.12), (1, (-0.03 * s, 0.12, 0.05), 0.09), (2, (0.02 * s, 0.10, 0.02), 0.075)):
            c = q[i] + np.array(d)
            o.tube([c - (0, 0.02, 0.10), c], [0.03, 0.025], 5, "grzyb", caps=False, v0=0.0, v1=0.3)
            o.tube([c - (0, 0, 0.015), c + (0, 0, 0.03), c + (0, 0, r * 0.75)], [r, r * 0.85, 0], 7, "grzyb", caps=True, v0=0.4, v1=1.0)

    def cap(w, h):
        u, v, q = grid(w, h)
        c = L("#C9A25A") * (0.7 + 0.5 * v)[..., None]
        d, _, who = cells(q * (6, 5, 1), 1.0, 2)
        return np.where((v < 0.35)[..., None], L("#D8D0B8") * 0.8, c * (1 - 0.7 * step(0.3, 0.2, d)[..., None]) + L("#F0E8CC") * 0.7 * step(0.3, 0.2, d)[..., None])
    return o, {"kora": (48, 96, bark), "grzyb": (32, 48, cap)}


def wood_cleric(p):
    p.swap(["L2_Habit"], [("#4C3D2E #624F3B #2F261C", "*#6E735C"), ("#817257 #A0947B #D3C4A3", "#A8A070")], g=0.95)
    p.swap(["L6_Kaptur"], [("#705F4A #524132", "#6E5236"), ("#43392D", "#4A3624"), ("#45596C #525656 #4E5861", "#8C8862")], g=1.0)
    p.swap(["L1_Spodnia"], [("#8D836D #7E725F #9D9178 #BCAF91", "#9A9272"), ("#5D523F", "#5A5236")])
    p.swap(["L3_Pas", "L4_Torba", "L5_Ozdoby", "L7_Sandaly"], [("#4C647B #2E3B48", "#8A8658"), ("#39281D #6A4831 #513926 #261B12", "#4A3320"), ("#8D7958 #AA926A", "#8E7A4A")])
    mossy(p, ["L2_Habit"], 0.75, 9, -1.0, 4, "#5C6636")
    mossy(p, ["L6_Kaptur"], 0.6, 1.55, None, 6, "#5C6636")


def shrine(worn):
    """A wayside shrine carried on the back: a small gabled house with a candle in it, moss on the roof."""
    o = Ornament()
    o.sharp = 20
    z0, z1, zt, w = -0.10, 0.56, 0.90, 0.35
    y0 = max((worn.back(x, z) or (0, 0.5, 0))[1] for x in np.linspace(-0.27, 0.27, 9) for z in np.linspace(0.02, 0.52, 9)) - 0.045
    y1, yb = y0 + 0.22, y0 - 0.17  # its walls run back to the cloth past the girdle: no gap from the side

    def quad(a, b, c, d, tile, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        o.face([a, b, c, d], tile, uv)

    def block(x0, x1, ya, yb, za, zb, tile, faces="blrtdf"):
        p = lambda x, y, z: (x, y, z)  # noqa: E731
        for k, f in (("b", [p(x1, yb, za), p(x0, yb, za), p(x0, yb, zb), p(x1, yb, zb)]), ("f", [p(x0, ya, za), p(x1, ya, za), p(x1, ya, zb), p(x0, ya, zb)]),
                     ("l", [p(x0, yb, za), p(x0, ya, za), p(x0, ya, zb), p(x0, yb, zb)]), ("r", [p(x1, ya, za), p(x1, yb, za), p(x1, yb, zb), p(x1, ya, zb)]),
                     ("t", [p(x1, ya, zb), p(x1, yb, zb), p(x0, yb, zb), p(x0, ya, zb)]), ("d", [p(x0, ya, za), p(x0, yb, za), p(x1, yb, za), p(x1, ya, za)])):
            if k in faces:
                o.face(f, tile, [(0, 0), (1, 0), (1, 1), (0, 1)])
    block(-w - 0.05, w + 0.05, yb, y1 + 0.05, z0 - 0.08, z0, "deska")
    block(-w, w, y0, y0 + 0.05, z0, z1, "deska")
    for s in (1, -1):
        block(min(s * w, s * (w - 0.07)), max(s * w, s * (w - 0.07)), yb, y1, z0, z1, "deska")
    o.face([(w - 0.07, y0 + 0.055, z0), (-w + 0.07, y0 + 0.055, z0), (-w + 0.07, y0 + 0.055, z1), (w - 0.07, y0 + 0.055, z1)], "wnetrze", [(0, 0), (1, 0), (1, 1), (0, 1)])
    # the gable and the two slopes of the roof
    for y, k in ((y1 - 0.01, 1), (y0, -1)):
        f = [(w, y, z1), (-w, y, z1), (0, y, zt)]
        o.face(f if k > 0 else f[::-1], "deska", [(0, 0), (1, 0), (0.5, 1)])
    for s in (1, -1):
        e, r, t = np.array([s * (w + 0.13), 0, z1 - 0.10]), np.array([0, 0, zt + 0.05]), np.array([s * 0.03, 0, 0.065])
        near, far = np.array([0, yb, 0]), np.array([0, y1 + 0.08, 0])
        out = [e + near, e + far, r + far, r + near]
        up = [q + t for q in out]
        for f, uv in ((up, ((0, 0), (1, 0), (1, 1), (0, 1))), (out[::-1], ((0, 0), (1, 0), (1, 0.3), (0, 0.3))),
                      ([out[1], up[1], up[2], out[2]][::1], ((0, 0), (0, 0.2), (1, 0.2), (1, 0))), ([out[0], up[0], up[1], out[1]], ((0, 0), (0, 0.2), (1, 0.2), (1, 0)))):
            f = [np.array(q) for q in f]
            n = np.cross(f[1] - f[0], f[2] - f[0])
            c = sum(f) / 4 - (np.array([s * 0.25, (y0 + y1) / 2, 0.80]))
            if n @ c < 0:
                f, uv = f[::-1], uv[::-1]
            o.face(f, "dach", uv)
    o.tube([(0, y0 + 0.14, z0), (0, y0 + 0.14, z0 + 0.24)], [0.07, 0.06], 6, "wosk")
    o.tube([(0, y0 + 0.14, z0 + 0.24), (0, y0 + 0.14, z0 + 0.31), (0, y0 + 0.14, z0 + 0.44)], [0.015, 0.05, 0], 5, "plomien", caps=False)
    for x, z in ((0.17, 0.03), (-0.17, 0.03)):
        o.leaf((x, y1 - 0.02, z), (x * 1.5, y1 + 0.02, z + 0.22), (1, 0, 0.3), 0.07, "lisc", 0.03, (0, 1, 0))

    def inside(w_, h):
        u, v, _ = grid(w_, h)
        r = np.hypot((u - 0.5) * 1.1, v - 0.5)
        return glow_ramp(0.72 * step(0.75, 0.0, r) + 0.12) * 0.9

    def roof(w_, h):
        u, v, q = grid(w_, h)
        c = L("#6E5236") * (0.4 + 0.9 * fbm(q * (14, 4, 1), 1.0, 3))[..., None] * (0.55 + 0.45 * step(0.0, 0.25, (v * 4) % 1))[..., None]
        k = step(0.42, 0.56, fbm(q * (4, 4, 1), 1.0, 8))[..., None]
        return c * (1 - k) + L(MOSS) * (0.6 + 0.9 * fbm(q * (20, 20, 1), 1.0, 5))[..., None] * k

    def fire(w_, h):
        _, v, _ = grid(w_, h)
        return glow_ramp(0.72 + 0.28 * step(0.55, 0.0, v))
    return o, {"deska": (64, 64, swatch("#7A5A3A", 0.4, 1.4, 4, 2, (8, 1), 0.3)), "wnetrze": (32, 32, inside), "dach": (64, 48, roof),
               "wosk": (16, 24, swatch("#D8CBA8", 0.8, 1.1)), "plomien": (16, 24, fire), "lisc": (24, 32, leafy("#7E8F3A"))}


def wood_hunter(p):
    p.swap(["Kaftan"], [("#BCA174", "*#74633C"), ("#2C2520 #79674D", "#4A3E28"), ("#2B375D #525665", "#33301F"), ("#713021", "#B08A3A")], g=0.9)
    p.swap(["Kamizelka"], [("#956D4A #74553A", "#4A3826"), ("#433225 #211813", "#2E2218"), ("#BEB191", "#8E9A5A")], g=1.0)
    p.swap(["Pas", "Szarfy"], [("#795B37 #4E3629", "#5A4026"), ("#797161", "#8A8458"), ("#151A30 #1F2845", "#33301F"), ("#703824 #783323 #451C14", "#6E7634"), ("#8E6732", "#A88A3A")])
    p.swap(["Buty", "Spodnie"], [("#C3B595 #8E836C", "#7A7452"), ("#72563F #35312D", "#46331F"), ("#2D3957 #111624 #1C2439", "#332E22"), ("#96472F", "#8A7A38")])


def leaves(worn):
    """A short cape of great oak leaves in rows like scales, green at its point and gold at the neck, acorns on its cord."""
    o = Ornament()
    rng = np.random.default_rng(3)

    def leaf(b, tip, side, out, wide, tile, two=False):
        """Lobed: two halves folded on the midrib, `out` the way its middle stands off the body."""
        b, tip, side, out = (np.array(q, float) for q in (b, tip, side, out))
        at = lambda t, x, h: b + (tip - b) * t + side * x * wide + out * h  # noqa: E731
        for s in (1, -1):
            f = [at(0, 0, 0), at(0.26, 0.62 * s, 0.01), at(0.42, 0.50 * s, 0.015), at(0.64, 1.0 * s, 0.0), at(0.80, 0.52 * s, 0.01), at(1, 0, 0), at(0.5, 0, 0.055)]
            uv = [(0.5 + 0.5 * x * s, t) for t, x in ((0, 0), (0.26, 0.62), (0.42, 0.50), (0.64, 1.0), (0.80, 0.52), (1, 0), (0.5, 0))]
            for i, j, k in ((0, 1, 6), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 5, 6)):
                q, u = [f[i], f[j], f[k]], [uv[i], uv[j], uv[k]]
                if np.cross(q[1] - q[0], q[2] - q[0]) @ out < 0:
                    q, u = q[::-1], u[::-1]
                (o.both if two and i in (2, 3) else o.face)(q, tile, u)
    # the back, from its point up
    rows = ((0.62, 0.16, "ciemny", 2), (0.90, 0.46, "ciemny", 3), (1.16, 0.70, "lisc", 4), (1.40, 0.84, "lisc", 5), (1.62, 0.80, "jasny", 6), (1.80, 0.58, "zloty", 5))
    for k, (z, half, tile, n) in enumerate(rows):
        for i in range(n):
            x = half * (2 * i / (n - 1) - 1) + rng.uniform(-0.03, 0.03)
            top = min(z + rng.uniform(-0.03, 0.03), 1.80)
            lean = x * 0.16
            long = 0.54 + rng.uniform(-0.03, 0.05)
            y = max(q[1] for q in (worn.back(x, min(top, 1.70)), worn.back(x * 0.95, min(top, 1.70)), worn.back(x * 0.5, 1.5)) if q is not None)
            low = worn.back(x + lean, top - long)
            y1 = max(low[1] if low is not None else 0, y - 0.10)
            leaf((x, y + 0.01 + 0.008 * k, top), (x + lean, y1 + 0.075 + 0.008 * k, top - long), (1, 0, rng.uniform(-0.2, 0.2)), (0, 1, 0.15), 0.165, tile, k == 0)
    # over the shoulders to the breast
    for a, r, tile in [(q * s, r, t) for s in (1, -1) for q, r, t in ((80, 0.0, "jasny"), (112, 0.0, "jasny"), (142, 0.0, "lisc"), (92, -0.10, "zloty"), (126, -0.10, "zloty"))]:
        q = math.radians(a)
        d = np.array([math.sin(q), math.cos(q), 0])
        b = np.array([0, 0.0, 1.86 if r else 1.80]) + d * (0.56 + r, 0.36 + r / 2, 0)
        tip = b + d * (0.38, 0.32, 0)
        h = worn.top(tip[0], tip[1], 0.05)
        tip[2] = max(1.34, min(h[2] if h is not None else 1.4, b[2] - 0.12))
        leaf(b, tip, (math.cos(q), -math.sin(q), 0), d * 0.5 + (0, 0, 0.85), 0.16, tile)
    ring = [(0.52 * math.sin(math.radians(q)), 0.02 + 0.36 * math.cos(math.radians(q)), 1.90) for q in range(-150, 151, 30)]
    o.tube(ring, 0.04, 4, "sznur", up=(0, 0, 1), v1=1)
    for x in (-0.13, 0.13):
        c = np.array([x, 0.50, 1.76])
        o.tube([c + (0, -0.06, 0.13), c + (0, 0, 0.03), c - (0, 0, 0.08), c - (0, 0, 0.16)], [0.03, 0.08, 0.065, 0], 6, "zoladz", caps=False)

    def oak(colour, vein):
        def f(w, h):
            u, v, q = grid(w, h)
            d = np.abs(u - 0.5)
            c = L(colour) * (0.75 + 0.5 * fbm(q * (7, 7, 1), 1.0, 2))[..., None] * (0.50 + 0.75 * v)[..., None]
            c = c * (1 + 0.35 * step(0.34, 0.5, d))[..., None]
            k = np.maximum(step(0.05, 0.015, d), 0.5 * step(0.12, 0.0, np.abs(((v - d * 0.9) * 5) % 1 - 0.5)))[..., None]
            return c * (1 - 0.6 * k) + L(vein) * 0.6 * k
        return f

    def acorn(w, h):
        u, v, q = grid(w, h)
        return np.where((v < 0.4)[..., None], L("#4E3A22"), L("#B4843E")) * (0.7 + 0.6 * fbm(q * (9, 9, 1), 1.0, 1))[..., None]
    return o, {"ciemny": (32, 48, oak("#3E5A2C", "#8E9C58")), "lisc": (32, 48, oak("#5E7432", "#A8B068")), "jasny": (32, 48, oak("#94913A", "#CCC47C")),
               "zloty": (32, 48, oak("#C08A2E", "#E8CC78")), "sznur": (16, 48, swatch("#7A5E3A")), "zoladz": (16, 16, acorn)}


# ---------------------------------------------------------------------------------------------------------------
# the seasons, the herald, the wayfarer


def rime(p, layers, at, amount=0.9, seed=2, colour="#DCE9F4"):
    """Hoarfrost creeping up from a hem and lying on the edges that face up."""
    on = p.pl.of(*layers).astype(float)
    n = fbm(p.P * (1.3, 1.3, 0.5), 5, seed, 4)
    k = step(0.40, -0.05, p.z - at - 1.0 * (n - 0.5))
    p.lay(colour, on * amount * k * (0.55 + 0.45 * step(0.4, 0.6, fbm(p.P, 24, seed, 2))))
    p.lay(colour, on * amount * 0.55 * step(0.55, 0.95, p.N[..., 2] + 0.5 * (n - 0.5)))


def flake(d, w, h, ink="#E6F2FC", r=0.46, wide=0.030):
    k = w / h
    for q in range(6):
        a = q * math.pi / 3 + math.pi / 6
        at = lambda t, b=0.0: (0.5 + math.cos(a + b) * t, 0.5 + math.sin(a + b) * t * k)  # noqa: E731
        line(d, [at(0), at(r)], w, h, ink, wide)
        for t, s in ((0.42, 0.30), (0.68, 0.24), (0.88, 0.12)):
            for sg in (1, -1):
                x, y = at(r * t)
                b = a + sg * math.pi / 3
                line(d, [(x, y), (x + math.cos(b) * r * s, y + math.sin(b) * r * s * k)], w, h, ink, wide * 0.8)


def ferns(n, seed=3, ink="#C6DCEE"):
    """Frost ferns as on a window: fronds that rise from the lower edge, curl, and lean apart."""
    def f(d, w, h):
        rng = np.random.default_rng(seed)
        k = w / h
        for i in range(n):
            x, y, a = 0.12 + 0.76 * (i + 0.5) / n + rng.uniform(-0.03, 0.03), 1.0, (i + 0.5) / n * 0.9 - 0.45
            tall = (0.95 if i % 2 == 0 else 0.62) * rng.uniform(0.85, 1.05) / k
            curl = 0.055 * (1 if a > 0 else -1) * rng.uniform(0.6, 1.3)
            m = 13
            for t in range(m):
                q = 1 - t / m
                x2, y2 = x + math.sin(a) * tall / m, y - math.cos(a) * tall / m * k
                line(d, [(x, y), (x2, y2)], w, h, ink, 0.007 + 0.013 * q)
                for s in (1, -1):
                    b, long = a + s * 0.95, 0.135 * q**0.6
                    e = (x2 + math.sin(b) * long, y2 - math.cos(b) * long * k)
                    line(d, [(x2, y2), e], w, h, ink, 0.009)
                    for r in (0.45, 0.75):
                        c, z = (x2 + (e[0] - x2) * r, y2 + (e[1] - y2) * r), long * 0.30
                        line(d, [c, (c[0] + math.sin(a) * z, c[1] - math.cos(a) * z * k)], w, h, ink, 0.006)
                x, y, a = x2, y2, a + curl
    return f


def frostwarden(p):
    p.mend([(685, 803, 758, 920), (667, 816, 690, 857), (753, 816, 778, 857), (848, 809, 910, 874), (837, 887, 925, 935)])
    p.swap(["L2_Napiersnik", "L3_Naramienniki", "L3_Rece", "L6_Buty"], [("#41351C #5B4B27 #504734 #64512B #524224 #4C3E22", "#5C6E84"), ("#2F2615 #353028 #3C301A #281B14 #3B281D #1C130E", "#2E3848"),
                                                                       ("#7F6736 #745E31 #9B7E42 #90753D #8A713C", "#96AEC6"), ("#9B8965 #6C634E", "#C6D8E8")], g=1.0)
    p.swap(["L1_Spod"], [("#303336 #27282B #4C5055", "#3A4454"), ("#21263F #191C2F", "#1E2A4A")])
    p.swap(["L4_Tabard"], [("#202749 #1C1F34 #33313E", "#22335C"), ("#A98742 #695630 #4B443A", "#BCD2E6")])
    p.swap(["L5_Pas"], [("#38261B #251912", "#2A3442"), ("#67502E #5D523E #A3906A", "#A8BCD0"), ("#5D1F1A", "#3E6A9A")])
    p.swap(["L5_Peleryna"], [("#63462A #3E2B1A #251A0E", "*#2C4270"), ("#1A1E35 #1D1D29 #1C244D", "#BCD2E6")], g=0.9)
    plain = np.zeros_like(p.m)  # the star studs share one square: plain steel on the plates, under ice on the clasps and the buckle
    plain[315:372, 934:1018] = 1
    p.lay("#94A9BF", plain)
    # the order's stars and chevrons are off the tabard: frost ferns grow up it, one snowflake on the chest
    bib = ["L4_Tabard"]
    p.crest(bib, (-0.42, 0.42, -1.0, 0.16), ferns(5), 0.3, side="front")
    p.crest(bib, (-0.27, 0.27, 0.70, 1.24), lambda d, w, h: flake(d, w, h, "#DCEBF8", 0.44, 0.045), 0.25, side="front")
    rime(p, ["L5_Peleryna"], -0.30)
    rime(p, ["L3_Naramienniki", "L2_Napiersnik", "L6_Buty", "L4_Tabard"], -1.9, 0.75, 5)


def snowflake(worn):
    """A six-armed snowflake of ice on the shoulder blades, icicles under the arms of the cross-piece."""
    o = Ornament()
    o.sharp = 15
    c = np.array(worn.back(0, 1.18, 0.07))
    for q in range(6):
        a = q * math.pi / 3 + math.pi / 6
        d, e = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        o.tube([c + d * 0.04, c + d * 0.38, c + d * 0.62], [0.045, 0.06, 0], 4, "lod", 0.7, caps=False)
        for t in (0.24, 0.42):
            for s in (1, -1):
                v = d * 0.5 + e * 0.87 * s
                b = c + d * t
                o.tube([b, b + v * 0.10, b + v * (0.24 if t < 0.3 else 0.18)], [0.025, 0.036, 0], 4, "lod", 0.7, caps=False)
    o.tube([c - (0, 0.04, 0), c + (0, 0.08, 0), c + (0, 0.14, 0)], [0.12, 0.10, 0], 6, "lod", caps=False)
    for x, z, r in ((-0.41, 1.62, 0.13), (0.41, 1.62, 0.13), (0.0, 0.33, 0.115)):  # ice over the stars of the clasps and the buckle
        b = min(worn.front(x + i, z + j)[1] for i in (-0.06, 0, 0.06) for j in (-0.06, 0, 0.06))
        o.tube([(x, b + 0.06, z), (x, b - 0.015, z), (x, b - 0.05, z)], [r, r * 0.82, 0], 6, "lod", up=(0, 0, 1), caps=False, v0=0.2)
    for s in (1,):  # on the left shoulder alone: a gift stays plainer than a bought outfit
        for x, long in ((0.98, 0.42), (1.12, 0.62), (1.25, 0.36)):
            t = worn.top(x * s, 0.10, -0.03)
            if t is not None:
                o.shard(tuple(t), (t.x + 0.16 * s, t.y + 0.08, t.z + long), 0.075, "lod", 4, x)

    def ice(w, h):
        u, v, q = grid(w, h)
        f = np.array([0.75, 1.15, 0.9, 1.3])[np.clip((u * 4).astype(int), 0, 3)]
        t = (0.15 + 0.85 * v)[..., None]
        c_ = (L("#4F8FC4") * (1 - t) + L("#D8F0FF") * t) * (f * (0.75 + 0.5 * fbm(q * (8, 5, 1), 1.0, 2)))[..., None]
        return c_
    return o, {"lod": (48, 64, ice)}


def wolf_head(d, w, h):
    """A wolf's head in profile before the full moon: one clean dark shape."""
    r, ink = 0.47, "#12121E"
    d.ellipse(((0.5 - r) * w, 0.5 * h - r * w, (0.5 + r) * w, 0.5 * h + r * w), fill="#E4E4F0")
    for x, y, q in ((0.24, 0.27, 0.055), (0.36, 0.17, 0.035), (0.17, 0.72, 0.045), (0.85, 0.36, 0.035)):
        d.ellipse(((x - q) * w, y * h - q * w, (x + q) * w, y * h + q * w), fill="#C4C4D6")
    rim = [(0.5 + r * math.cos(a), 0.5 + r * math.sin(a)) for a in np.linspace(0.92, 2.02, 14)]
    head = [(0.135, 0.520), (0.150, 0.470), (0.200, 0.455), (0.330, 0.415), (0.395, 0.345), (0.445, 0.300), (0.470, 0.115), (0.560, 0.235), (0.610, 0.250), (0.690, 0.120),
            (0.715, 0.315), (0.775, 0.420), (0.755, 0.450), (0.840, 0.560), (0.810, 0.590), (0.880, 0.700)]
    throat = [(0.335, 0.850), (0.400, 0.830), (0.335, 0.750), (0.410, 0.725), (0.350, 0.655), (0.330, 0.620), (0.215, 0.605), (0.185, 0.575), (0.300, 0.555), (0.300, 0.545), (0.165, 0.555)]
    small = lambda q: [(0.485 + (x - 0.5) * 0.84, 0.52 + (y - 0.5) * 0.84) for x, y in q]  # noqa: E731  the moon's rim shows behind the neck
    poly(d, small(head) + rim + small(throat), w, h, ink)
    poly(d, small([(0.370, 0.420), (0.445, 0.390), (0.422, 0.440)]), w, h, "#F0C050")
    line(d, small([(0.495, 0.190), (0.520, 0.275)]), w, h, "#4A4A64", 0.012)


def alpha(p):
    p.heal(["L3_Peleryna"], (-0.55, 0.55, 0.9, 1.7))
    p.swap(["L3_Peleryna"], [("#2D2A2B #4A4546", "*#24243A"), ("#6F2B30 #501F23 #280F12", "#5C5C78"), ("#8A6C40", "#7C7C98")], g=0.9)
    p.swap(["L2_Mundur"], [("#2F2C2C #3A2E1D", "#26263A"), ("#65262B #4E1E21 #4F2C27", "#5A5A76"), ("#88693D", "#C8C8D8")], g=1.0)
    p.swap(["L5_Ozdoby", "L1_Spodnie", "L6_Buty"], [("#532023 #732C31 #351518 #552325", "#4A4A64"), ("#6C5530 #B18C4F #B38E50 #765835", "#BFC0D0"), ("#434040 #545150 #2B2726 #312C2A", "#2C2A38"), ("#776F69", "#8A8A9C")])
    p.flat(["L3_Peleryna"], (-1.0, 1.0, -0.65, 1.45))
    p.crest(["L3_Peleryna"], (-1.02, 1.02, -0.62, 1.42), wolf_head, 0.10)


def fur(colour, tip, seed=3):
    def f(w, h):
        u, v, q = grid(w, h)
        n = fbm(q * (26, 5, 1), 1.0, seed, 3)
        c = L(colour) * (0.35 + 1.3 * n)[..., None]
        k = step(0.55, 0.75, n)[..., None]
        return c * (1 - k) + L(tip) * k
    return f


def ivory(w, h):
    u, v, q = grid(w, h)
    return (L("#6E5E48") * (1 - v)[..., None] + L("#E6DEC8") * v[..., None]) * (0.75 + 0.5 * fbm(q * (6, 3, 1), 1.0, 1))[..., None]


def fangs(worn):
    """A roll of black fur round the shoulders with the leader's fangs standing out of it."""
    o = Ornament()
    rng = np.random.default_rng(5)
    at = lambda q: np.array([0.90 * math.sin(q), 0.06 + 0.60 * math.cos(q), 1.80 + 0.07 * math.cos(q)])  # noqa: E731
    pts = [at(math.radians(-118 + 236 * k / 14)) for k in range(15)]
    o.tube(pts, [0.0 if k in (0, 14) else 0.225 + 0.05 * rng.random() for k in range(15)], 7, "futro", up=(0, 0, 1), caps=False, v1=1)
    for k in range(80):
        q = math.radians(-106 + 212 * (k + rng.random()) / 80)
        d = np.array([math.sin(q), math.cos(q), (-0.75, 0.15, 0.95)[k % 3] + rng.uniform(-0.2, 0.2)])
        d /= np.linalg.norm(d)
        b = at(q) + d * 0.185
        o.leaf(b, b + d * 0.16 + (0, 0, -rng.uniform(0.18, 0.34)), (math.cos(q), -math.sin(q), 0), rng.uniform(0.07, 0.11), "kosmyk", 0.05, d)
    for k, long in enumerate((0.46, 0.66, 0.50, 0.50, 0.66, 0.46)):
        q = math.radians((-96, -66, -36, 36, 66, 96)[k])
        d = np.array([math.sin(q), math.cos(q), 0])
        b = at(q) + (0, 0, 0.12)
        o.tube([b, b + d * long * 0.45 + (0, 0, long * 0.35), b + d * long * 0.50 + (0, 0, long * 0.95)], [0.115, 0.085, 0], 5, "kiel", caps=False)
    return o, {"futro": (48, 96, fur("#74748C", "#C8C8DA")), "kosmyk": (24, 48, fur("#9090A8", "#ECECF6")), "kiel": (24, 48, ivory)}


def paw(d, x, y, r, w, h, a, ink):
    c, s, k = math.cos(a), math.sin(a), w / h

    def dot(u, v, ru, rv):
        px, py = x + (u * c - v * s) * r, y + (u * s + v * c) * r * k
        q = [(px + (ru * math.cos(t) * c - rv * math.sin(t) * s) * r, py + (ru * math.cos(t) * s + rv * math.sin(t) * c) * r * k) for t in np.linspace(0, 2 * math.pi, 14)]
        poly(d, q, w, h, ink)
    dot(0, 0.35, 0.55, 0.45)
    for u, v in ((-0.62, -0.28), (-0.23, -0.68), (0.23, -0.68), (0.62, -0.28)):
        dot(u, v, 0.21, 0.32)


def tracker(p):
    """A pale coat under a dark wolf-fur mantle (the source: one teal, gold trims, patches, a map on the capelet)."""
    p.heal(["L4_Peleryna"], (-1.2, 1.2, 0.8, 1.75))
    p.mend([(468, 498, 502, 532), (722, 486, 763, 521), (724, 653, 755, 687), (905, 653, 935, 687), (906, 411, 933, 437), (92, 80, 140, 124), (404, 60, 500, 124)])
    pale, dark, edge = "*#A79F8E", "#25232C", "#6E6656"
    coat = [("#374748 #495B5C #535B55 #5A655F", pale), ("#86673B #816438 #A37E47 #947951 #988366", edge), ("#737365 #C6AC7F #BE9E69", edge)]
    p.swap(["L3_Plaszcz"], coat, g=0.9)
    p.swap(["L4_Peleryna"], [("#374748 #495B5C #535B55 #5A655F", dark), ("#86673B #816438 #A37E47 #947951 #988366 #737365 #C6AC7F #BE9E69", "#5E2A2C")], g=0.9)
    p.swap(["L1_Spodnia", "L2_Kamizelka", "L7_Buty"], [("#46372B #3A2E24 #302116 #3C2A1E #1E1610", "#2C2A32"), ("#A0957B #938971 #C4B796", "#4A4650"), ("#60422B #82663F #62503F", "#4C3A34")])

    rgb = D.srgb(p.old)  # the road's dust on the mantle would turn red with its trim
    dust = p.pl.of("L4_Peleryna") * step(0.55, 0.66, rgb[..., 2] / np.maximum(rgb[..., 0], 0.02))
    p.lay(L(dark) * np.clip(D.lum(p.old) / 0.09, 0.5, 1.6)[..., None], dust)
    badge = np.zeros_like(p.m)  # the compass badge is a plain disc
    badge[962:1024, 750:842] = 1
    p.lay("#8A8890", badge)

    def print_(d, w, h):  # one paw, claws and all
        ink = "#231F28"
        paw(d, 0.5, 0.55, 0.50, w, h, 0.0, ink)
        for x, y in ((0.19, 0.225), (0.385, 0.03), (0.615, 0.03), (0.81, 0.225)):
            poly(d, [(x - 0.035, y + 0.06), (x + (x - 0.5) * 0.12, y - 0.03), (x + 0.035, y + 0.06)], w, h, ink)
    p.flat(["L3_Plaszcz"], (-0.50, 0.50, 0.08, 0.90))
    p.crest(["L3_Plaszcz"], (-0.44, 0.44, 0.04, 0.88), print_, 0.2)


def horn(worn):
    """A great dark hunting horn with silver bands slung across the shoulder blades, over the scarf's ends."""
    o = Ornament()
    r = [0.0, 0.05, 0.07, 0.095, 0.125, 0.16, 0.215]
    flat = [(-0.98, 1.86), (-0.80, 1.62), (-0.50, 1.42), (-0.14, 1.28), (0.26, 1.24), (0.64, 1.33), (0.96, 1.54)]

    def out(x, z, q):  # the farthest cloth under the horn's width
        got = [worn.back(x * 0.92 + a, min(z, 1.55) + b) for a in (-0.12, 0, 0.12) for b in (-q * 0.6, 0, q * 0.6)]
        return max(g[1] for g in got if g is not None) + q * 0.8
    y = [out(x, z, q) for (x, z), q in zip(flat, r)]
    y = [y[1]] + [max(y[i], (y[i - 1] + y[i + 1]) / 2) for i in range(1, 6)] + [y[5] + 0.03]
    pts = [np.array([x, v, z]) for (x, z), v in zip(flat, y)]
    o.tube(pts[1:], r[1:], 9, "rog", 1.0, up=(0, 1, 0), caps=False)
    d = (pts[6] - pts[5]) / np.linalg.norm(pts[6] - pts[5])
    o.tube([pts[6], pts[6] - d * 0.20], [0.215, 0.0], 9, "ciemno", up=(0, 1, 0), caps=False)
    o.tube([pts[1] + (0.02, 0, -0.02), pts[1] + (-0.10, 0, 0.13), pts[1] + (-0.12, 0, 0.18)], [0.07, 0.04, 0.07], 6, "srebro", up=(0, 1, 0))
    for i, k, half in ((2, 1.28, 0.05), (3, 1.22, 0.06), (5, 1.14, 0.07), (6, 1.10, 0.055)):
        t = pts[min(i + 1, 6)] - pts[i - 1]
        t /= np.linalg.norm(t)
        o.tube([pts[i] - t * half * 1.4, pts[i], pts[i] + t * half * 0.6], [r[i] * k * 0.93, r[i] * k, r[i] * k], 9, "srebro", up=(0, 1, 0), caps=i != 6)
    for i, x in ((2, -0.42), (5, 0.42)):  # its strap goes up over the mantle to the scarf
        q = [pts[i] + (0, 0.0, r[i]), None, None]
        for k, z in ((1, 1.62), (2, 1.80)):
            b = worn.back(x, z, 0.03)
            q[k] = np.array([x, b[1] if b is not None else 0.4, z])
        o.tube(q, 0.05, 4, "rzemien", 0.4, up=(1, 0, 0), caps=False)
    # a hunter's string of wolf fangs on the breast
    n = 5
    for k in range(n):
        x = 0.27 * (k - 2) / 2
        z = 1.44 - 0.16 * math.cos(x / 0.27 * 1.3)
        a = np.array(worn.front(x, z, 0.03))
        long = 0.20 if k == 2 else 0.15
        tip = np.array(worn.front(x * 1.05, z - long, 0.045))
        o.tube([a, a * 0.5 + tip * 0.5 - (0, 0.012, 0), tip], [0.036, 0.032, 0], 4, "kiel", caps=False)

    def dark(w, h):
        u, v, q = grid(w, h)
        n = fbm(q * (4, 12, 1), 1.0, 3, 3)
        c = L("#2A2024") * (0.6 + 0.9 * n)[..., None]
        return c + L("#7A6A72") * (0.35 * step(0.16, 0.0, np.abs((u * 2) % 1 - 0.5)) * n)[..., None]
    return o, {"kiel": (16, 32, ivory), "rog": (48, 96, dark), "ciemno": (8, 8, swatch("#120E12")), "srebro": (32, 16, swatch("#D4D8E8", 0.7, 1.3, 6, 1, rim=0.5)),
               "rzemien": (16, 32, swatch("#3A2A2C", 0.5, 1.4, 5, 1))}


def wolfnight(p):
    p.swap(["L3_Skora", "L5_Ogon"], [("#3C3937 #2B2725 #5F5B56 #8A857E #7A6954 #B9B1A4 #938A7C #E0D7C5 #B7AE9F", "*#33335C")], g=1.15)
    pale = p.pl.of("L3_Skora", "L5_Ogon") * step(0.20, 0.42, D.lum(p.old))
    p.lay("#AEB4DC", pale * 0.75)
    p.swap(["L1_Spodnia"], [("#676460 #87847E #55524F", "#46445E"), ("#373F3A #565445", "#22223A")])
    p.swap(["L2_Kamizela", "L7_Pas", "L8_Rece", "L9_Buty"], [("#32261C #3B2D21 #4D3A2B #4C3625 #473425 #2C2017 #312317", "#2A2438"), ("#4B542E #323820 #504E3D", "#8E92C8"),
                                                            ("#6C4D35 #533C2A", "#3E3650"), ("#A29C91 #C4BCAD #958C75 #7C776F #635E58", "#8A8CB0"), ("#3A3734 #5A5751", "#33324E")])
    # moonlight down the back of the pelt, stars in the fur
    on = p.pl.of("L3_Skora").astype(float) * p.back
    p.c = p.c * (1 + 0.6 * on * step(0.55, 0.0, np.abs(p.x)) * step(-0.9, 1.4, p.z))[..., None]
    d, _, who = cells(p.P * (1, 0.6, 1), 5.5, 3)
    p.lay("#EEF0FF", on * (who > 0.62) * step(0.10, 0.05, d))
    d, _, who = cells(p.P * (1, 0.5, 1), 2.6, 8)
    p.lay("#F4F4FF", on * (who > 0.45) * step(0.13, 0.09, d) * step(0.70, 0.80, np.hypot(p.x, p.z - 0.98)))

    def stars(d, w, h):  # three bigger ones between the moon's horns
        for x, y, r, turn in ((0.58, 0.18, 0.155, 0.1), (0.40, 0.51, 0.215, -0.12), (0.52, 0.83, 0.115, 0.25)):
            q = [turn + k * math.pi / 5 for k in range(10)]
            poly(d, [(x + math.sin(a) * r * (0.42 if k % 2 else 1), y - math.cos(a) * r * (0.42 if k % 2 else 1) * w / h) for k, a in enumerate(q)], w, h, "#DADDF2")
    col, a = p.picture(["L3_Skora"], (-0.30, 0.56, 0.52, 1.44), stars)
    hair = fbm(p.P * (9, 4, 1.6), 3.0, 21, 3)  # combed into the fur: the strands cut its edge and shade it
    y = D.lum(p.c)
    lit = np.clip(y / np.maximum(smooth(y, 12), 1e-4), 0.35, 1.7)
    p.lay(col * (0.35 + 0.65 * lit)[..., None], smooth(a, 1) * (0.55 + 0.45 * step(0.35, 0.55, hair)))


def crescent(worn):
    """A thin crescent of aged silver upright on the pelt, pressed into the fur: it bends with the back."""
    o = Ornament()
    o.sharp = 30
    c = np.array([0.02, 0.0, 0.98])
    n, R = 13, 0.74
    rim = []
    for k in range(n):
        a = math.radians(58 + 244 * k / (n - 1))
        t = 0.36 * math.sin(math.pi * k / (n - 1)) ** 0.75
        u = np.array([math.cos(a), 0, math.sin(a)])
        rim.append([c + u * R, c + u * (R - t * 0.45), c + u * (R - t)])

    def pelt(q):  # the fur's height about a point, single tufts left out
        got = [worn.back(q[0] + a, q[2] + b) for a in np.linspace(-0.13, 0.13, 7) for b in np.linspace(-0.13, 0.13, 7)]
        return np.percentile([g[1] for g in got if g is not None and g[1] > 0.2], 80)
    high = np.array([[pelt(q) for q in r] for r in rim])
    high = (high + high.mean(1, keepdims=True)) / 2
    for _ in range(2):  # bent along its length, never kinked
        high = np.maximum(high, np.pad(high, ((1, 1), (0, 0)), "edge")[[*range(n)]] / 2 + np.pad(high, ((1, 1), (0, 0)), "edge")[[*range(2, n + 2)]] / 2)
    for r, h in zip(rim, high):
        for i, out in enumerate((-0.005, 0.030, -0.005)):
            r[i] = np.array([r[i][0], h[i] + out, r[i][2]])
    rim[0][1:] = [rim[0][0]] * 2
    rim[-1][1:] = [rim[-1][0]] * 2
    for k in range(n - 1):
        (a0, m0, b0), (a1, m1, b1) = rim[k], rim[k + 1]
        for q, uv in (([a0, a1, m1, m0], ((0, 0), (0, 1), (0.5, 1), (0.5, 0))), ([m0, m1, b1, b0], ((0.5, 0), (0.5, 1), (1, 1), (1, 0)))):
            v = [(x, (k + z) / (n - 1)) for x, z in uv]
            f = [q[0], q[1], q[2]] if np.linalg.norm(q[0] - q[3]) < 1e-6 else [q[0], q[2], q[3]] if np.linalg.norm(q[1] - q[2]) < 1e-6 else q
            v = [v[0], v[1], v[2]] if len(f) == 3 and f[1] is q[1] else [v[0], v[2], v[3]] if len(f) == 3 else v
            flip = np.cross(f[1] - f[0], f[2] - f[0])[1] < 0
            o.face(f[::-1] if flip else f, "srebro", v[::-1] if flip else v)
        for p, q in ((a0, a1), (b0, b1)):  # its edge, down into the fur
            deep = np.array([0, -0.07, 0])
            f = [p, q, q + deep, p + deep]
            away = (p + q) / 2 - (m0 + m1) / 2
            if np.linalg.norm(p - q) > 1e-6:
                flip = np.cross(f[1] - f[0], f[2] - f[0]) @ away < 0
                o.face(f[::-1] if flip else f, "srebro", [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)])

    def silver(w, h):
        u, v, q = grid(w, h)
        d, _, who = cells(q * (5, 12, 1), 1.0, 4)
        c_ = L("#B2B6C8") * (0.70 + 0.35 * step(0.35, 0.5, u) + 0.35 * fbm(q * (4, 14, 1), 1.0, 2))[..., None]
        c_ = c_ * (1 - 0.40 * step(0.30, 0.22, d) * (who > 0.5))[..., None]
        old = np.maximum(step(0.46, 0.64, fbm(q * (3, 9, 1), 1.0, 7, 4)), step(0.10, 0.0, np.minimum(u, 1 - u)))[..., None] * 0.6
        return c_ * (1 - old) + L("#3E4152") * old  # tarnish in blots and along the edges
    return o, {"srebro": (48, 112, silver)}


def herald(p):
    p.swap(["L2_Dublet"], [("#275846 #1B3C30 #344532", "*#243870"), ("#C5A871 #9B773C #5B5B39", "#D2A540", 0.6)], g=0.95)
    p.swap(["L3_Bufy", "L1_Spodnia"], [("#9F885B #CDAE75 #786744 #98743C #C59C68", "#DCD2B8", 0.8), ("#1F4637 #072924 #0F261F #1D4134 #4B5D50", "#22356A"), ("#C4BEAC #95896D", "#D8DCEA")], g=0.95)
    p.swap(["L5_Pas", "L6_Ozdoby", "L7_Buty"], [("#291A12 #1F130D #482E20 #2D1D14 #6A4A29", "#3A2A1E"), ("#9B8459 #9E793E #957A46 #CCA860 #D9C686 #755529 #BB924C", "#E0B850"),
                                                ("#713621 #7A3323", "#A83A32"), ("#206247", "#2E4A8E")])


def trumpet(worn):
    """A long brass trumpet slung across the back, its bell over the right shoulder, the royal pennant hanging from it."""
    o = Ornament()
    c = np.array([0, max(worn.back(x, 1.4)[1] for x in (-0.5, 0, 0.5)) + 0.10, 1.42])
    a, b = c + (0.98, 0.04, -0.12), c + (-1.12, 0.10, 0.62)
    d = (b - a) / np.linalg.norm(b - a)
    long = np.linalg.norm(b - a)
    at = lambda t: a + d * long * t  # noqa: E731
    o.tube([at(0), at(0.03), at(0.05), at(0.78), at(0.90), at(0.97), at(1.0)], [0.07, 0.055, 0.032, 0.040, 0.085, 0.17, 0.25], 9, "mosiadz", caps=False)
    o.tube([at(1.0), at(0.90)], [0.24, 0.0], 9, "ciemno", caps=False)
    for t in (0.19, 0.465, 0.74):
        o.tube([at(t) - d * 0.04, at(t) + d * 0.04], 0.065, 8, "mosiadz")
    # the pennant between two rings, three folds, a swallowtail
    p0, p1, drop = at(0.22), at(0.71), 1.36
    n = 5
    top = [p0 + (p1 - p0) * i / (n - 1) + (0, 0.035 * (-1) ** i, 0) for i in range(n)]
    cut = [0.0, 0.13, 0.26, 0.13, 0.0]
    low = [np.array([q[0] - 0.05, q[1] + 0.05 * (-1) ** i, q[2] - drop + cut[i]]) for i, q in enumerate(top)]
    for q in low:  # clear of the coat's skirt
        q[1] = max([q[1]] + [r[1] + 0.06 for z in (0, 0.25, 0.5, 0.75) for r in [worn.back(q[0], q[2] + z)] if r is not None])
    for i in range(n - 1):
        f = [top[i], top[i + 1], low[i + 1], low[i]]
        uv = [(i / (n - 1), 1), ((i + 1) / (n - 1), 1), ((i + 1) / (n - 1), cut[i + 1]), (i / (n - 1), cut[i])]
        o.both(f, "proporzec", uv)

    def flag(w, h):
        g, W, H = "#F0C65A", w * 4, h * 4
        im = Image.new("RGB", (W, H), "#8E2430")
        q = ImageDraw.Draw(im)
        for box in ((0, 0, W, H * 0.05), (0, 0, W * 0.06, H), (W * 0.94, 0, W, H)):
            q.rectangle(box, fill=g)
        poly(q, [(0.0, 1.0), (0.0, 0.94), (0.5, 0.75), (1.0, 0.94), (1.0, 1.0), (0.5, 0.81)], W, H, g)
        pt = lambda x, y: (x, 0.14 + 0.46 * y)  # noqa: E731
        poly(q, [pt(*k) for k in ((0.20, 0.72), (0.13, 0.22), (0.31, 0.46), (0.38, 0.12), (0.46, 0.44), (0.50, 0.02), (0.54, 0.44), (0.62, 0.12), (0.69, 0.46), (0.87, 0.22), (0.80, 0.72))], W, H, g)
        poly(q, [pt(*k) for k in ((0.20, 0.79), (0.80, 0.79), (0.78, 0.98), (0.22, 0.98))], W, H, g)
        for x, y in ((0.13, 0.20), (0.38, 0.10), (0.50, 0.0), (0.62, 0.10), (0.87, 0.20)):
            x, y = pt(x, y)
            q.ellipse(((x - 0.04) * W, y * H - 0.04 * W, (x + 0.04) * W, y * H + 0.04 * W), fill=g)
        im = im.resize((w, h), Image.LANCZOS)
        u, v, _ = grid(w, h)
        return D.lin(np.asarray(im) / 255.0) * (0.90 + 0.16 * np.sin(u * 4 * math.pi))[..., None]
    return o, {"mosiadz": (48, 96, swatch("#D8A544", 0.45, 1.5, 2, 3, (8, 2), 0.3)), "ciemno": (8, 8, swatch("#3A2A14")), "proporzec": (112, 144, flag)}


def wayfarer(p):
    p.heal(["L3_Plaszcz"], (-0.4, 0.4, 0.95, 1.75))
    p.swap(["L2_Szata"], [("#55212C #441A23 #35141C #271822", "*#6A5A42"), ("#AA9879 #71524A", "#B8A684")], g=1.1)
    p.swap(["L3_Plaszcz"], [("#C4B797 #968664", "#8A3A2A"), ("#421922 #57212D #36151C", "#5E241C"), ("#B99659", "#C8A878")], g=1.0)
    p.swap(["L1_Spodnia", "L4_Pas", "L5_Ozdoby", "L6_Buty"], [("#403227 #37271B #534C3A #3E2C1F #1B130E", "#4A3A2A"), ("#918870 #9E947A #B19F77 #CFC3A3 #E9E0C5", "#B4A480"), ("#853625 #3D1820", "#7A2E22"),
                                                              ("#BA9252 #573D2A #705730", "#A8865A")])
    # the road: dust from the hem up, faded shoulders, patches with big stitches
    on = p.pl.of("L2_Szata").astype(float)
    n = fbm(p.P, 3.0, 3, 4)
    p.lay("#A8977A", on * 0.80 * step(0.25, -0.75, p.z + 0.35 + 0.8 * (n - 0.5)))
    p.lay("#B4705A", p.pl.of("L3_Plaszcz") * 0.45 * step(0.45, 0.75, p.N[..., 2] + 0.6 * (n - 0.5)), cloth=True)

    def patches(d, w, h):
        for x, y, r, a, col in ((0.30, 0.58, 0.085, 0.25, "#8A7A56"), (0.66, 0.70, 0.10, -0.18, "#4E5A4E"), (0.45, 0.82, 0.07, 0.5, "#7E3A2A")):
            k = w / h
            q = [(x + (u * math.cos(a) - v * math.sin(a)) * r, y + (u * math.sin(a) + v * math.cos(a)) * r * k) for u, v in ((-1, -1), (1, -0.9), (0.95, 1), (-1.05, 0.95))]
            poly(d, q, w, h, col)
            for i in range(4):
                (x0, y0), (x1, y1) = q[i], q[(i + 1) % 4]
                for t in np.linspace(0.12, 0.88, 5):
                    px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    dx, dy = (x - px) * 0.22, (y - py) * 0.22
                    line(d, [(px - dx, py - dy), (px + dx, py + dy)], w, h, "#E0D2AC", 0.008)
    p.crest(["L2_Szata"], (-0.95, 0.95, -1.05, 0.95), patches, 0.5)

    def rose(d, w, h):  # the Academy's badge is a traveller's compass now
        d.rectangle((0, 0, w, h), fill="#5A4630")
        d.ellipse((w * 0.14, h * 0.5 - w * 0.36, w * 0.86, h * 0.5 + w * 0.36), fill="#D8C8A0")
        for k in range(4):
            a = k * math.pi / 2
            at = lambda q, r: (0.5 + math.sin(q) * r, 0.5 - math.cos(q) * r * w / h)  # noqa: E731,B023
            poly(d, [at(a, 0.33), at(a + 0.8, 0.09), (0.5, 0.5), at(a - 0.8, 0.09)], w, h, "#8A3A2A" if k == 0 else "#4A3A2A")
    p.flat(["L5_Ozdoby"], (0.40, 0.80, 1.05, 1.60), "front")
    p.crest(["L5_Ozdoby"], (0.45, 0.72, 1.14, 1.46), rose, 0.2, side="front")


def bedroll(worn):
    """A fat rolled blanket strapped over the shoulders, a copper kettle swinging under it."""
    o = Ornament()
    o.sharp = 50
    c = np.array(worn.back(0, 1.30, 0.23))
    x = np.linspace(-0.96, 0.96, 7)
    bend = lambda v: 0.03 - 0.12 * abs(v)  # noqa: E731
    o.tube([c + (v, bend(v), 0.02 * math.sin(v * 4)) for v in x], [0.265, 0.285, 0.275, 0.295, 0.28, 0.285, 0.265], 10, "koc", up=(0, 0, 1), v1=1)
    for v in (-0.52, 0.52):
        o.tube([c + (v - 0.06, bend(v), 0), c + (v + 0.06, bend(v), 0)], 0.32, 10, "rzemien", up=(0, 0, 1), caps=False)
        q = worn.top(v, 0.05, 0.03)
        o.tube([c + (v, 0.0, 0.28), (v, 0.30, q[2] + 0.05), (v * 0.95, 0.0, q[2] + 0.02)], [0.055, 0.055, 0.03], 4, "rzemien", 0.4, up=(1, 0, 0))
    k = c + (-0.12, 0.06, -0.74)
    o.tube([k - (0, 0, 0.23), k - (0, 0, 0.15), k + (0, 0, 0.05), k + (0, 0, 0.17), k + (0, 0, 0.21)], [0.15, 0.25, 0.245, 0.14, 0.12], 10, "kociol")
    o.tube([k + (0, 0, 0.21), k + (0, 0, 0.27)], [0.03, 0.045], 5, "kociol")
    for s in (1, -1):
        o.tube([k + (0.22 * s, 0, 0.09), k + (0.17 * s, 0, 0.30), k + (0, 0, 0.40)], 0.022, 4, "zelazo", caps=False)
    o.tube([k + (0, 0, 0.39), k + (0.0, -0.03, 0.52)], 0.025, 4, "rzemien", caps=False)
    o.tube([k + (-0.19, 0.02, -0.06), k + (-0.34, 0.03, 0.05), k + (-0.40, 0.03, 0.19)], [0.075, 0.045, 0.04], 6, "kociol")

    def blanket(w, h):
        u, v, q = grid(w, h)
        s = (v * 7) % 1
        c_ = np.where((np.abs(s - 0.5) < 0.13)[..., None], L("#8A3A2A"), np.where((np.abs(s - 0.5) < 0.22)[..., None], L("#D8C8A8"), L("#6E7A6A")))
        return c_ * (0.65 + 0.7 * fbm(q * (6, 40, 1), 1.0, 2))[..., None]
    return o, {"koc": (64, 112, blanket), "rzemien": (24, 24, swatch("#5A3E26", 0.5, 1.4, 5, 1, rim=0.5)), "kociol": (48, 48, swatch("#C07840", 0.65, 1.4, 4, 3, rim=0.2)), "zelazo": (8, 8, swatch("#3A3634"))}


OUTFITS = {
    "outfit_warrior_ashen": {"look": "nag_popiol_wojownik", "name": "Zahartowany w Popiele", "base": "zelazny_lord", "off": ["L7_Helm", "L5_Peleryna"],
                             "paint": ashen_warrior, "ornament": blades, "source_hair": "none"},
    "outfit_mage_ashen": {"look": "nag_popiol_mag", "name": "Mag Popielisk", "base": "czarnoksieznik", "off": ["L3_Ciernie", "L4_Piora"],
                          "paint": ashen_mage, "ornament": obsidian, "shade": 0.25},
    "outfit_cleric_ashen": {"look": "nag_popiol_kaplan", "name": "Popielny Kapłan", "base": "kaplan_switu", "off": ["L5_Aureola"], "paint": ashen_cleric, "ornament": candles},
    "outfit_hunter_ashen": {"look": "nag_popiol_lowca", "name": "Łowca Salamander", "base": "lowca_nocy", "off": ["Kusza", "Chusta"], "paint": ashen_hunter,
                            "ornament": salamander},
    "outfit_warrior_duskwood": {"look": "nag_bor_wojownik", "name": "Strażnik Boru", "base": "zakon_lampy", "off": ["L5_Drzewce", "L5_Latarnia"], "paint": wood_warrior, "ornament": branch},
    "outfit_mage_duskwood": {"look": "nag_bor_mag", "name": "Wiedźmi Strój Boru", "base": "mag_szronu", "off": ["L5_Krysztaly"], "paint": wood_mage, "ornament": twigs},
    "outfit_cleric_duskwood": {"look": "nag_bor_kaplan", "name": "Opiekun Kapliczek", "base": "pielgrzym", "off": ["L5_Kij", "L4_Torba"], "paint": wood_cleric, "ornament": shrine},
    "outfit_hunter_duskwood": {"look": "nag_bor_lowca", "name": "Leśny Strzelec", "base": "wydmowy_biegacz", "off": ["Zawoj", "Luk", "Szarfy"], "paint": wood_hunter, "ornament": leaves,
                               "source_hair": "none"},
    "outfit_s1_frostwarden": {"look": "nag_szron", "name": "Strażnik Szronu", "base": "pan_choragwi", "off": ["L7_Choragiew"], "paint": frostwarden, "ornament": snowflake},
    "outfit_s2_alpha": {"look": "nag_alfa", "name": "Strój Alfy", "base": "wladca_nocy", "off": ["L4_Kolnierz"], "paint": alpha, "ornament": fangs},
    "outfit_s2_tracker": {"look": "nag_tropiciel", "name": "Płaszcz Tropiciela", "base": "wedrowiec", "off": ["L5_Bagaz", "L6_Kapelusz"], "paint": tracker, "ornament": horn, "source_hair": "none"},
    "outfit_s2_wolfnight": {"look": "nag_wilcza_noc", "name": "Peleryna Wilczej Nocy", "base": "wilcza_skora", "off": ["L4_Leb", "L6_Kolczan"], "paint": wolfnight, "ornament": crescent,
                             "gloss": {"srebro": (0.55, 0.62)}},
    "outfit_vip_herald": {"look": "nag_herold", "name": "Strój Herolda", "base": "szlachcic", "off": ["L4_Kolnierz"], "paint": herald, "ornament": trumpet},
    "outfit_wayfarer": {"look": "nag_wedrowiec", "name": "Płaszcz Wędrowca", "base": "uczen_akademii", "off": ["L5_Pioro", "L4_Torba"], "paint": wayfarer, "ornament": bedroll,
                        "extract": {"L4_Torba": {"from": "L4_Pas", "box": ((-0.15, 0.55, 0.35), (1.6, 1.6, 3.25))}}},
}


def boss_sets():
    """The outfits of the region bosses Grimrok and Vaelgrath, one file each: nagrody_boss/<look>.py with OUTFIT = (id, cfg)."""
    import importlib.util
    import os
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nagrody_boss")
    for name in sorted(os.listdir(here)):
        if name.startswith("nag_") and name.endswith(".py"):
            spec = importlib.util.spec_from_file_location(name[:-3], os.path.join(here, name))
            mod = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(mod)
                OUTFITS[mod.OUTFIT[0]] = mod.OUTFIT[1]
            except Exception as why:  # one outfit in work does not stop the others
                print(f"nagrody_boss/{name}: {why!r}")


boss_sets()
