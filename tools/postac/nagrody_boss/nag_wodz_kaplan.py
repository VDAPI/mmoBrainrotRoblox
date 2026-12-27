"""The Drumkeeper (outfit_cleric_meadows), Grimrok's trophy for the cleric: the chief's war drum on the back, its hide laced with
rope and painted with three slanting bands, two great horns on its rim; rusty scrap plates and a torn tunic."""

import math

import numpy as np

import barwniki as D
from nagrody import SIZE, Image, ImageDraw, Ornament, fbm, grid, noise, smooth, step
from nagrody_stroje import swatch

L = D.hex_lin
BONE, OCHRE, RUST, IRON, MOSS = "#DDCDA6", "#9A682C", "#7C4629", "#4B3A33", "#5F6636"

# squares of the source's atlas (x0, y0, x1, y1)
CHEST, BACK, KNEE = (353, 551, 588, 735), (591, 551, 820, 735), (828, 819, 943, 936)
SHOULDERS = ((637, 286, 879, 366), (104, 771, 345, 853))
STOLE = (1, 810, 70, 1020)
LAURELS = ((100, 97, 142, 252), (214, 97, 250, 252), (104, 290, 142, 444), (210, 290, 246, 444))
PATCHES = ((58, 206, 96, 244), (252, 400, 292, 438))


def on_atlas(p, rect, draw, up=4):
    """A picture on one square of the atlas: its colour (linear) and alpha over the whole map; `draw(d, w, h)` in 0..1 units."""
    x0, y0, x1, y1 = rect
    w, h = (x1 - x0) * up, (y1 - y0) * up
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), w, h)
    a = np.asarray(im.resize((x1 - x0, y1 - y0), Image.LANCZOS)).astype(np.float64) / 255
    col, al = np.zeros((SIZE, SIZE, 3)), np.zeros((SIZE, SIZE))
    col[y0:y1, x0:x1], al[y0:y1, x0:x1] = D.lin(a[..., :3]), a[..., 3]
    return col, al


def bands(d, w, h, pts, ink, turn=-62):
    """The clan's mark: three slanting bands with brushed ends; pts: (x, y, half length) of each, wide in 0..1 of the width."""
    for k, (x, y, long, wide) in enumerate(pts):
        rng = np.random.default_rng(k + 3)
        q = math.radians(turn)
        ax, ay = math.cos(q) * w, math.sin(q) * w
        nx, ny = -math.sin(q) * w, math.cos(q) * w
        a, b = [], []
        for t in np.linspace(-1, 1, 15):
            r = wide * (1 - 0.35 * max(0, t) ** 2 + 0.10 * rng.random())
            a.append((x * w + ax * long * t + nx * r, y * h + ay * long * t + ny * r))
            b.append((x * w + ax * long * t - nx * r, y * h + ay * long * t - ny * r))
        end = [(x * w + ax * long * (1 + s) + nx * wide * u, y * h + ay * long * (1 + s) + ny * wide * u)
               for u, s in ((0.6, 0.12), (0.25, 0.02), (-0.1, 0.18), (-0.5, 0.04))]
        d.polygon(a + end + b[::-1], fill=ink)


def rust(p, seed=0):
    """Old iron eaten by rust, for every texel."""
    n, m = fbm(p.P, 2.6, seed, 4), fbm(p.P, 9.0, seed + 5, 3)
    c = L(IRON) * (0.65 + 0.8 * m)[..., None]
    k = (step(0.30, 0.70, n + 0.25 * (m - 0.5)) * 0.9)[..., None]
    c = c * (1 - k) + L(RUST) * (0.55 + 1.0 * m)[..., None] * k
    k = (step(0.62, 0.80, fbm(p.P, 6.5, seed + 9, 3)) * 0.45)[..., None]
    return c * (1 - k) + L("#8C8278") * k


def scrap(p, rect, cuts, seed):
    """The square as plates hammered from scrap: `cuts` are polygons, each a little lighter or darker, with a dark seam under
    it, a worn bright edge and rivets in the corners. The source's scales and ribs go, their relief too."""
    x0, y0, x1, y1 = rect
    p.even[y0:y1, x0:x1] = 1
    y = smooth(D.lum(p.c), 10)
    box = np.zeros((SIZE, SIZE))
    box[y0:y1, x0:x1] = 1
    light = np.clip(y / max(float(y[y0:y1, x0:x1].mean()), 1e-4), 0.35, 1.5) ** 0.7
    base = rust(p, seed)
    p.lay(base * 0.45 * light[..., None], box)
    rng = np.random.default_rng(seed)
    for k, poly_ in enumerate(cuts):
        mid = np.mean(poly_, 0)
        at = lambda q, w, h, s=1.0: [((mid[0] + (x - mid[0]) * s) * w, (mid[1] + (v - mid[1]) * s) * h) for x, v in q]  # noqa: E731,B023
        _, dark = on_atlas(p, rect, lambda d, w, h: d.polygon([(x + 5, v + 9) for x, v in at(poly_, w, h, 1.03)], fill="#000000"))  # noqa: B023
        p.shade(0.30, dark)
        _, on = on_atlas(p, rect, lambda d, w, h: d.polygon(at(poly_, w, h), fill="#FFFFFF"))  # noqa: B023
        tone = (0.80, 1.25, 1.0, 1.45, 0.9)[(k + seed) % 5]
        p.lay(rust(p, seed + 11 * k) * tone * light[..., None], on)
        p.lay("#A89C8C", np.clip(on - np.roll(np.roll(on, 2, 0), 1, 1), 0, 1) * 0.75)
        p.shade(0.45, np.clip(on - np.roll(np.roll(on, -2, 0), -1, 1), 0, 1))

        def rivets(d, w, h):
            for x, v in at(poly_, w, h, 0.80):  # noqa: B023
                x, v, r = x + rng.uniform(-4, 4), v + rng.uniform(-4, 4), 11
                d.ellipse((x - r, v - r + 6, x + r + 3, v + r + 7), fill="#1C1411")
                d.ellipse((x - r, v - r, x + r, v + r), fill="#7A5B45")
                d.ellipse((x - r * 0.6, v - r * 0.8, x + r * 0.2, v), fill="#C9B499")
        p.lay(*on_atlas(p, rect, rivets))


def paint(p):
    p.mend(LAURELS + PATCHES)
    p.swap(["L2_Tunika"], [("#645745 #726553 #847864 #988B75 #AC9F88 #554837 #BFB39B", "*#6E4B35"), ("#503616 #946C34", "#3E2C20")], g=1.05, reach=0.03)
    p.swap(["L1_Spodnia"], [("#3E4144 #44484C #4C5157 #585C60", "#3B2C24"), ("#B1A487 #867961 #9B8E73", "#C6B48E")], g=1.1)
    p.swap(["L3_Kolczuga"], [("#353332 #3E3C3A #292726", "#3A2B24"), ("#5A5957 #737373", "#6A5040")], g=1.0)
    p.swap(["L4_Zbroja"], [("#826436 #90703D #765A30 #A17E45 #BC9350", "#6A4630"), ("#43311C #563F22 #2D2112", "#33241D")], g=1.25)
    p.swap(["L6_Pas"], [("#573D27 #66472D #4B3421 #402B1A #342114", "#4E3626"), ("#A17E46 #DCB061 #88693C", "#8A7460")], g=1.1)
    p.swap(["L7_Buty"], [("#2C1C12 #362316 #432D1D #4F3724", "#3A2A20"), ("#86683C #AA854A #634B32", "#75482C")], g=1.1)
    armour = p.pl.of("L4_Zbroja").astype(float)
    y = D.lum(p.c)
    p.lay(rust(p, 2) * np.clip(y / max(float(y[armour > 0].mean()), 1e-4), 0.3, 2.2)[..., None], armour * 0.8)
    # scrap plates, a few big ones each
    scrap(p, CHEST, [[(0.10, 0.16), (0.55, 0.06), (0.62, 0.50), (0.06, 0.62)], [(0.52, 0.05), (0.92, 0.18), (0.95, 0.58), (0.56, 0.46)],
                     [(0.05, 0.56), (0.50, 0.50), (0.54, 0.95), (0.07, 0.96)], [(0.46, 0.52), (0.95, 0.52), (0.93, 0.95), (0.50, 0.97)]], 1)
    scrap(p, BACK, [[(0.10, 0.10), (0.52, 0.05), (0.48, 0.55), (0.05, 0.50)], [(0.48, 0.05), (0.90, 0.10), (0.95, 0.55), (0.52, 0.52)],
                    [(0.05, 0.48), (0.95, 0.52), (0.95, 0.96), (0.05, 0.96)]], 2)
    for k, r in enumerate(SHOULDERS):
        scrap(p, r, [[(0.03, 0.95), (0.16, 0.20), (0.40, 0.08), (0.40, 0.95)], [(0.62, 0.95), (0.62, 0.06), (0.84, 0.22), (0.97, 0.95)],
                     [(0.34, 0.98), (0.36, 0.04), (0.68, 0.04), (0.66, 0.98)]], 3 + k)
    scrap(p, KNEE, [[(0.08, 0.10), (0.92, 0.08), (0.92, 0.55), (0.06, 0.50)], [(0.06, 0.48), (0.94, 0.52), (0.90, 0.94), (0.10, 0.96)]], 6)
    # the chief's mark in bone white over the breastplate
    mark = lambda d, w, h: bands(d, w, h, [(0.30, 0.50, 0.27, 0.042), (0.48, 0.50, 0.31, 0.046), (0.66, 0.50, 0.27, 0.042)], BONE)  # noqa: E731
    col, a = on_atlas(p, CHEST, mark)
    p.lay(L(BONE) * (0.75 + 0.4 * noise(p.P, 7, 3))[..., None], a * (0.70 + 0.30 * step(0.38, 0.52, fbm(p.P, 7, 4))))

    # the torn tunic: a ragged edge, under it a dark coarse cloth
    skirt = p.pl.of("L2_Tunika").astype(float) * step(0.45, 0.35, p.z) * (np.abs(p.x) < 1.05)
    x0, y0, x1, y1 = STOLE
    stole = np.zeros((SIZE, SIZE))
    stole[y0:y1, x0:x1] = 1
    skirt *= 1 - stole
    round_ = np.arctan2(p.x, -p.y)
    tooth = np.abs((round_ * 3.3 + 0.35 * np.sin(round_ * 5)) % 1 - 0.5) * 2
    fine = np.abs((round_ * 10.1) % 1 - 0.5) * 2
    edge = p.z - (-0.96 + 0.34 * tooth + 0.08 * fine)
    thread = 0.75 + 0.5 * fbm(p.P * (3, 3, 0.35), 5, 8, 3)
    y = D.lum(p.c)
    low = p.pl.of("L2_Tunika") & (p.z < -0.72) & (np.abs(p.x) < 1.05)
    p.even = np.maximum(p.even, low)  # the woven border goes, its relief too
    fold = np.clip(smooth(y, 9) / max(float(y[skirt > 0].mean()), 1e-4), 0.35, 1.6)
    p.lay(L("#6E4B35") * (thread * fold)[..., None], skirt * low, cloth=True)
    p.m = np.maximum(p.m, skirt * low)
    p.lay(L("#3F3A28") * (0.85 * thread * fold)[..., None], skirt * step(0.0, -0.02, edge))
    p.shade(0.40, skirt * step(-0.16, -0.02, edge) * step(0.0, -0.02, edge))
    p.lay("#A8825C", skirt * step(0.035, 0.012, np.abs(edge - 0.012)) * 0.6, cloth=True)
    p.shade(0.55, skirt * step(-0.80, -1.12, p.z))
    # the stole: a strip of the banner, green with the three bands
    p.even[y0:y1, x0:x1] = 1
    y = smooth(D.lum(p.c), 8)
    p.lay(L(MOSS) * (0.95 * thread)[..., None], stole)

    def strip(d, w, h):
        bands(d, w, h, [(0.5, v, 0.40, 0.125) for v in (0.50, 0.64, 0.78)], BONE, -32)
    col, a = on_atlas(p, STOLE, strip)
    p.lay(L(BONE) * (0.55 + 0.5 * thread)[..., None], a * 0.92)
    v = np.zeros((SIZE, SIZE))
    v[y0:y1, x0:x1] = np.linspace(0, 1, y1 - y0)[:, None]
    p.shade(0.35, stole * step(0.90, 0.99, v + 0.05 * tooth))
    # the sleeves: ivory linen with ochre bands, as on the chief's arms
    sleeve = p.pl.of("L2_Tunika").astype(float) * (p.z > 0.2) * ((np.abs(p.x) > 0.80) | ((np.abs(p.x) > 0.55) & (p.z > 0.62)))
    y = D.lum(p.c)
    fold = np.clip(y / max(float(y[sleeve > 0].mean()), 1e-4), 0.35, 1.5)
    s = p.z + 0.10 * p.y + 0.03 * (noise(p.P, 4, 2) - 0.5)
    c = np.where((np.abs((s * 4.4) % 1 - 0.5) < 0.24)[..., None], L(OCHRE), L("#B9A67E"))
    p.lay(c * (fold * thread)[..., None], sleeve)
    # wear: mud on the boots and the hem, soot in blots on the cloth
    p.shade(0.65, p.m * step(0.52, 0.72, fbm(p.P, 2.6, 12, 4)))
    p.lay("#6E5A42", p.pl.of("L7_Buty") * 0.5 * step(-1.75, -2.2, p.z + 0.4 * (noise(p.P, 5, 6) - 0.5)))


def ring(o, c, r, tube, n, sides, tile, axis="y", rep=6):
    """A ring of rope or iron round `c`, seen along the axis."""
    pt = lambda q, k: np.array(c) + (math.cos(q) * (r + tube * math.cos(k)), tube * math.sin(k), math.sin(q) * (r + tube * math.cos(k)))  # noqa: E731
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        u = (i * rep / n) % 1
        for j in range(sides):
            k, m = 2 * math.pi * j / sides, 2 * math.pi * (j + 1) / sides
            f = [pt(a, k), pt(b, k), pt(b, m), pt(a, m)]
            o.face(f[::-1], tile, [(j / sides, u + rep / n), (j / sides, u), ((j + 1) / sides, u), ((j + 1) / sides, u + rep / n)][::-1]
                   if rep / n <= 1 else [(0, 0)] * 4)


def drum(worn):
    o = Ornament()
    o.sharp = 48
    n, R = 24, 0.86
    c = np.array((0.0, 0.0, 1.02))
    y0, y1 = 0.34, 1.10
    at = lambda r, y, i, wob=0.0: c + (math.cos(2 * math.pi * i / n) * r * (1 + wob), y, math.sin(2 * math.pi * i / n) * r * (1 + wob))  # noqa: E731
    # the shell: staves, narrower at the back so that a swinging arm clears it
    shell = ((0.64, y0), (0.78, 0.72), (0.86, y1 - 0.08))
    for (ra, ya), (rb, yb), v0, v1 in ((*shell[:2], 0, 0.5), (*shell[1:], 0.5, 1)):
        for i in range(n):
            u = (i % 4) / 4
            o.face([at(ra, ya, i), at(rb, yb, i), at(rb, yb, i + 1), at(ra, ya, i + 1)], "klepki", [(u, v0), (u, v1), (u + 0.25, v1), (u + 0.25, v0)])
    for i in range(n):  # its front, against the back
        o.face([at(0.64, y0, i), at(0.64, y0, i + 1), c + (0, y0, 0)], "ciemno", [(0, 0), (1, 0), (0.5, 1)])
    # the hide: a dome, over the rim, a ragged edge
    disc = lambda q: (0.5 - (q[0] - c[0]) / 1.84, 0.5 + (q[2] - c[2]) / 1.84)  # noqa: E731
    rings = [(0.45, y1 + 0.035), (0.80, y1), (0.885, y1 - 0.05)]
    for i in range(n):
        q = [at(rings[0][0], rings[0][1], i), at(rings[0][0], rings[0][1], i + 1), c + (0, y1 + 0.05, 0)]
        o.face(q[::-1], "blona", [disc(x) for x in q][::-1])
        for (ra, ya), (rb, yb) in zip(rings, rings[1:]):
            q = [at(ra, ya, i), at(rb, yb, i), at(rb, yb, i + 1), at(ra, ya, i + 1)]
            o.face(q[::-1], "blona", [disc(x) for x in q][::-1])
        drop = (0.17, 0.10, 0.21, 0.12)
        q = [at(0.885, y1 - 0.05, i), at(0.905, y1 - drop[i % 4], i), at(0.905, y1 - drop[(i + 1) % 4], i + 1), at(0.885, y1 - 0.05, i + 1)]
        o.face(q[::-1], "brzeg", [(0, 1), (0, 0), (1, 0), (1, 1)][::-1])
    ring(o, c + (0, y1 - 0.055, 0), 0.895, 0.05, n, 5, "lina")
    # an iron hoop at the body's end
    for i in range(n):
        u = (i % 2) / 2
        o.face([at(0.715, 0.52, i), at(0.785, 0.64, i), at(0.785, 0.64, i + 1), at(0.715, 0.52, i + 1)], "obrecz", [(u, 0), (u, 1), (u + 0.5, 1), (u + 0.5, 0)])

    for s in (1, -1):  # great horns out of iron cups on the rim
        pts = [(0.52, 0.80, 1.50), (0.88, 0.82, 1.78), (1.22, 0.80, 2.00), (1.45, 0.76, 2.30), (1.50, 0.69, 2.66), (1.38, 0.62, 2.98), (1.18, 0.57, 3.20)]
        o.tube([(s * x, y, z) for x, y, z in pts], [0.21, 0.225, 0.20, 0.165, 0.12, 0.068, 0], 8, "rog", caps=False)
        a, b = np.array(pts[0]), np.array(pts[1])
        o.tube([(np.array((s, 1, 1)) * (a + (b - a) * t)) for t in (0.1, 0.95, 1.02)], [0.235, 0.275, 0.225], 8, "obrecz", caps=False)
    # the beater slung under the drum, its head wrapped in hide
    f = lambda t: np.array((-0.74, 0.86, 0.06)) + np.array((1.30, 0.0, -0.26)) * t  # noqa: E731
    o.tube([f(0), f(0.85)], 0.055, 6, "kij")
    o.tube([f(0.74), f(0.80), f(0.94), f(1.05), f(1.10)], [0.09, 0.19, 0.225, 0.18, 0.08], 8, "leb")
    for t in (0.22, 0.62):
        q = f(t)
        o.tube([q + (0, 0.02, -0.09), q + (0, 0.09, 0), (q[0], y1 - 0.12, c[2] - math.sqrt(0.86**2 - q[0] ** 2) + 0.03)], 0.035, 5, "sznur", caps=False, v1=0.3)
    # rags of the banner under the drum
    for x, w, z, tip in ((-0.50, 0.15, 0.36, -0.44), (-0.06, 0.18, 0.24, -0.70)):
        y = 0.74
        m = (z + tip) / 2
        a, b, e, d, t = (x - w, y - 0.04, z), (x + w, y - 0.04, z), (x + w * 1.05, y + 0.05, m), (x - w * 0.9, y + 0.05, m), (x + 0.04, y + 0.02, tip)
        o.both([a, d, e, b], "szmata", [(0, 1), (0, 0.45), (1, 0.45), (1, 1)])
        o.both([d, t, e], "szmata", [(0, 0.45), (0.5, 0), (1, 0.45)])
    # rope over the shoulders, a bone ring on the chest
    hub = np.array(worn.front(0, 1.22, 0.07))
    for s in (1, -1):
        path = [(s * 0.50, 0.62, 1.70)]
        for y in (0.30, 0.0, -0.25):
            q = worn.top(s * 0.52, y, 0.05)
            path.append(tuple(q))
        for x, z in ((0.42, 1.50), (0.18, 1.32)):
            path.append(tuple(worn.front(s * x, z, 0.05)))
        o.tube(path, 0.062, 6, "sznur", caps=False)
        path = [tuple(worn.front(s * x, z, 0.05)) for x, z in ((0.14, 1.12), (0.45, 0.88), (0.72, 0.66))]
        o.tube(path, 0.055, 6, "sznur", caps=False)
    ring(o, hub, 0.17, 0.05, 12, 5, "kosc")
    return o, {"blona": (180, 180, hide), "klepki": (72, 60, staves), "brzeg": (32, 32, swatch("#A8895C", 0.5, 1.3, 5, 2)), "lina": (24, 48, rope),
               "sznur": (24, 160, lambda w, h: rope(w, h, 7)), "obrecz": (40, 24, hoop), "rog": (56, 150, horn), "kij": (16, 64, swatch("#5A4030", 0.5, 1.4, 4, 1)),
               "leb": (48, 48, wrapped), "szmata": (56, 90, rag), "kosc": (16, 16, swatch("#D8C8A2", 0.7, 1.2, 4, 5)), "ciemno": (8, 8, swatch("#2A1D16"))}


def hide(w, h):
    """The drum's skin: pale in the middle where it is struck, dark at the rim, the three bands in burnt umber with an ochre edge."""
    u, v, q = grid(w, h)
    r = np.hypot(u - 0.5, v - 0.5) * 2
    n = fbm(q, 5, 3, 4)
    c = L("#D9C49A") * (0.70 + 0.5 * n)[..., None]
    k = (step(0.55, 0.98, r + 0.25 * (n - 0.5)) * 0.75)[..., None]
    c = c * (1 - k) + L("#7A5733") * k
    def mark(grow):
        im = Image.new("L", (w * 4, h * 4), 0)
        bands(ImageDraw.Draw(im), w * 4, h * 4, [(0.27, 0.53, 0.23, 0.066 + grow), (0.50, 0.50, 0.32, 0.072 + grow), (0.73, 0.47, 0.23, 0.066 + grow)], 255)
        return (np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0)[..., None]
    grain = (0.75 + 0.5 * fbm(q * (4, 1.5, 1), 9, 8, 3))[..., None]
    a = mark(0.018) * 0.9
    c = c * (1 - a) + L("#B27C34") * grain * a
    a = mark(0.0) * 0.96
    c = c * (1 - a) + L("#40261A") * grain * a
    # the lacing: loops of rope through holes along the rim
    turn = (np.arctan2(v - 0.5, u - 0.5) / (2 * math.pi) * 20) % 1 - 0.5
    x = turn * 2 * math.pi * r / 20
    c = c * (1 - 0.75 * step(0.050, 0.030, np.hypot(x, r - 0.84)))[..., None]
    k = (step(0.030, 0.018, np.abs(x)) * step(0.835, 0.85, r))[..., None]
    return c * (1 - k) + L("#C2A06A") * (0.75 + 0.3 * np.sin(r * 160))[..., None] * k


def wrapped(w, h):
    """The beater's head: pale hide bound with dark cord."""
    u, v, q = grid(w, h)
    c = L("#C2A676") * (0.6 + 0.8 * fbm(q, 6, 6, 4))[..., None]
    k = np.maximum(step(0.10, 0.07, np.abs(v - 0.24)), step(0.05, 0.03, np.abs(v - 0.72)))[..., None]
    return c * (1 - k) + L("#4A3020") * (0.75 + 0.35 * np.sin((u * 8 + v * 4) * 6.28))[..., None] * k


def staves(w, h):
    """Four staves and the lacing: a zigzag of pale rope over dark wood."""
    u, v, q = grid(w, h)
    c = L("#5E3D27") * (0.55 + 0.9 * fbm(q * (14, 2, 1), 1.0, 2, 4))[..., None]
    c = c * (1 - 0.7 * step(0.06, 0.0, np.abs((u * 4) % 1 - 0.5) * -1 + 0.5))[..., None]
    z = np.abs(((u * 2) % 1) - 0.5) * 2
    d = np.abs(z - (0.12 + 0.88 * v))
    c = c * (1 - 0.6 * step(0.26, 0.12, d))[..., None]
    k = step(0.15, 0.10, d)[..., None]
    return c * (1 - k) + L("#C2A472") * (0.7 + 0.4 * np.sin((u + v) * 60))[..., None] * k


def rope(w, h, turns=2):
    u, v, q = grid(w, h)
    t = (u * 2 + v * turns * 3) % 1
    return L("#B59461") * (0.35 + 0.95 * np.sin(np.pi * t) ** 0.7)[..., None]


def hoop(w, h):
    u, v, q = grid(w, h)
    c = L("#6E412A") * (0.55 + 0.9 * fbm(q, 6, 3, 4))[..., None]
    k = step(0.5, 0.65, fbm(q, 4, 9, 3))[..., None]
    c = c * (1 - k) + L("#5A4B44") * k
    c = c * (1 + 0.9 * step(0.85, 1.0, v))[..., None]
    d = np.hypot(((u * 2) % 1 - 0.5) * w / 2, (v - 0.5) * h) / h
    c = c * (1 - 0.6 * step(0.30, 0.22, d))[..., None]
    k = step(0.21, 0.16, d)[..., None]
    return c * (1 - k) + L("#B09A82") * k


def horn(w, h):
    """A horn: dark rough root with rings, ivory further on, a dark tip."""
    u, v, q = grid(w, h)
    n = fbm(q * (3, 10, 1), 1.0, 4, 4)
    k = step(0.10, 0.55, v + 0.25 * (n - 0.5))[..., None]
    c = L("#8A6A48") * (1 - k) + L("#E4D6B2") * k
    c = c * (0.72 + 0.5 * n)[..., None] * (1 - 0.30 * step(0.62, 0.1, v) * (np.sin(v * 95 + 2 * n) > 0.35))[..., None]
    t = step(0.84, 0.97, v)[..., None]
    return c * (1 - t) + L("#5A4634") * t


def rag(w, h):
    u, v, q = grid(w, h)
    c = L(MOSS) * (0.55 + 0.9 * fbm(q * (26, 3, 1), 1.0, 2, 3))[..., None]
    return c * (0.55 + 0.6 * step(0.0, 0.5, v))[..., None]


OUTFIT = ("outfit_cleric_meadows", {
    "look": "nag_wodz_kaplan", "name": "Strażnik Bębna", "base": "straz_switu", "off": ["L5_Skrzydla"], "paint": paint, "ornament": drum,
    "gloss": {"blona": (0.0, 0.7), "klepki": (0.0, 0.8), "brzeg": (0.0, 0.85), "lina": (0.0, 0.9), "sznur": (0.0, 0.9), "obrecz": (0.6, 0.6),
              "rog": (0.0, 0.45), "leb": (0.0, 0.8), "szmata": (0.0, 0.95), "kosc": (0.0, 0.5)}})
