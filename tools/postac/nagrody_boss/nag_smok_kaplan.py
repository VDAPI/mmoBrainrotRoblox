"""The Priest of the Cold Flame (outfit_cleric_frostpeak), Vaelgrath's trophy for the cleric: behind the shoulders an almond of dark
steel, like a dragon's eye, held by two scaled paws, six of the dragon's claws and a crest of three ice spikes on it, a small cold flame
for its pupil; a mantle of great scales, the robe turning to the same hide towards its rimed hem, the stole of belly plates."""

import math

import numpy as np

import barwniki as D
from nagrody import SIZE, Image, ImageDraw, ImageFilter, Ornament, fbm, grid, noise, smooth, step
from nagrody_stroje import swatch

L = D.hex_lin
STEEL, SCALE, FROST, ICE, DEEP = "#38414B", "#B4B9BC", "#E6EEF2", "#8FC6E6", "#3F7FB4"
SLEEVES = ((784, 606, 964, 748), (463, 878, 643, 1020), (132, 760, 336, 830))  # and their cuffs, on the atlas
NECKLACES = ((138, 452, 214, 548),)  # their shadow on the under robe


def around(p, draw, z0, z1, w=2400, per=300):
    """A picture rolled round the figure: x = the angle, the back in the middle; `draw(d, w, h)`; its colour (linear) and alpha."""
    h = int((z1 - z0) * per)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), w, h)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(2))).astype(np.float64) / 255
    u = (np.arctan2(p.x, p.y) / math.pi + 1) / 2
    v = (z1 - p.z) / (z1 - z0)
    got = a[np.clip((v * h).astype(int), 0, h - 1), np.clip((u * w).astype(int), 0, w - 1)]
    return D.lin(got[..., :3]), got[..., 3] * (v > 0) * (v < 1)


def tongue(x, y, wide, high, lean, grow=0.0):
    """A flame's outline: a fat foot, a bend, a long point; pixels, y up from the foot."""
    side = {-1: [], 1: []}
    for t in np.linspace(0, 1, 26):
        r = wide * (1 - t) ** 0.75 * (0.80 + 0.42 * math.sin(math.pi * min(t * 1.7, 1))) + grow * (1 - t)
        mid = x + lean * wide * (math.sin(t * 5.2) * 0.60 + 0.8 * t * t)
        for s in side:
            side[s].append((mid + s * r, y - high * t - (grow if t > 0.98 else 0)))
    return side[-1] + side[1][::-1]


def licks(d, w, h):
    """The rime on the hem: low, narrow tongues, the only trace of the flame on the cloth; two quiet tones."""
    n = 22
    for tone, k, high in (("#6A8FA8", 1.0, 0.150), ("#E4EEF3", 0.80, 0.125)):
        d.rectangle((0, h * (1 - 0.045 * k), w, h), fill=tone)
        for i in range(n):
            a = np.sin(i * 12.9 + 1.3) * 43.7 % 1
            d.polygon(tongue((i + 0.5 + 0.3 * (a - 0.5)) / n * w, h, 0.029 * w * k, high * h * (0.5 + 0.5 * a), 0.35 * (-1) ** i), fill=tone)


def scales(u, z, w, h, seed=0):
    """Great overlapping scales with points down on a sheet (u across, z up): (light 0.3..1.5, the edge 0..1)."""
    light, edge, done = np.full(u.shape, 0.4), np.zeros(u.shape), np.zeros(u.shape, bool)
    j0 = np.floor(z / h).astype(int)
    for up in (2, 1, 0):  # the upper scale lies over the lower one
        j = j0 + up
        x = u / w + 0.5 * (j % 2)
        i = np.floor(x)
        dx = np.abs(x - i - 0.5) * 2
        t = ((j + 1) * h - z) / (2.35 * h)
        rim = np.clip(1 - np.clip(t * 1.05 - 0.28, 0, 1) ** 1.7 * 1.75, 0, 1)
        room = rim - dx
        hit = ~done & (t > 0) & (t < 1) & (room > 0)
        tone = 0.84 + 0.32 * (np.sin(i * 12.9 + j * 78.2 + seed) * 43.7 % 1)
        ridge = np.where(x - i > 0.5, 0.90, 1.10)
        val = tone * ridge * (0.62 + 0.62 * t)
        light = np.where(hit, val, light)
        edge = np.where(hit, step(0.16, 0.05, room) * step(0.25, 0.5, t), edge)
        done |= hit
        near = ~done & (t > 0) & (t < 1.15) & (room > -0.2)  # its shadow
        light = np.where(near, light * 0.55, light)
    return light, edge


def hide_of(p, u, z, w, h, seed=0, tone=SCALE, rime=FROST):
    """The dragon's cracked scales for every texel."""
    a, e = scales(u, z, w, h, seed)
    n = fbm(p.P, 7, seed, 4)
    c = L(tone) * (a * (0.72 + 0.56 * n))[..., None]
    crack = step(0.030, 0.012, np.abs(fbm(p.P, 5, seed + 4, 3) - 0.5)) * 0.35
    c = c * (1 - crack)[..., None]
    e = e[..., None] * 0.85
    return c * (1 - e) + L(rime) * e


def paint(p):
    p.mend(NECKLACES)
    y0 = D.lum(p.c)
    p.swap(["L2_Szata"], [("#21585B #2A7072 #123C40 #1A4A4E #0C2A2E", "*" + STEEL), ("#44283D #55324C #2F1A2C", SCALE), ("#C4A05A #A17E45 #DCB061", "#93A3AF"),
                          ("#E3D8C0 #B8AE9A", "#AEB9C1")], g=0.95)
    p.swap(["L1_Spodnia"], [("#E3D8C0 #B8AE9A #8E8676", "#99A6B0"), ("#21585B #3B7F7B", "#4A5A68"), ("#C4A05A #A17E45", "#8395A3"), ("#44283D", "#38414B")], g=1.0)
    p.swap(["L3_Szal"], [("#44283D #55324C #2F1A2C", SCALE), ("#C4A05A #A17E45 #DCB061", "#5D6A76"), ("#E3D8C0", FROST), ("#21585B #3B7F7B", DEEP)], g=1.0)
    p.swap(["L4_Pas"], [("#44283D #55324C #2F1A2C", "#2A3037"), ("#C4A05A #A17E45 #DCB061 #6B5528", "#A9B8C3"), ("#21585B #3B7F7B", DEEP), ("#E3D8C0", FROST)], g=1.1)
    p.swap(["L7_Sandaly"], [("#5A3D28 #3A2719 #7A5638", "#333A42"), ("#C4A05A #A17E45", "#8C9BA7"), ("#21585B #3B7F7B", DEEP)], g=1.05)

    robe = p.pl.of("L2_Szata")
    out = (p.N[..., 0] * p.x + p.N[..., 1] * p.y) > -0.02
    arm = np.zeros((SIZE, SIZE), bool)
    for x0, top, x1, low in SLEEVES:
        arm[top:low, x0:x1] = robe[top:low, x0:x1]
    body = robe & out & ~arm
    turn = np.arctan2(p.x, p.y)
    soft = smooth(y0, 5)
    fold = np.clip(soft / max(float(y0[body].mean()), 1e-4), 0.45, 1.7) ** 0.8
    grain = 0.86 + 0.28 * fbm(p.P * (1, 1, 0.3), 16, 8, 3)

    # the robe: plain dark cloth, the source's braids and coins gone with their relief
    p.even = np.maximum(p.even, body & ((p.z < -1.2) | (np.abs(p.z + 0.05) < 0.35)))
    p.lay(L(STEEL) * (fold * grain)[..., None], body * 1.0, cloth=True)
    p.m = np.maximum(p.m, body)
    # the cloth turns to the dragon's hide: great scales, dark at the hips, pale and rimed lower down
    lo = float(p.z[body].min())
    t = np.clip((p.z - lo) / (0.0 - lo), 0, 1)  # 0 the hem .. 1 the belt
    a, e = scales(turn * 12 / (2 * math.pi) + 0.5, p.z - lo, 1.0, 0.27, 2)
    n = fbm(p.P, 6, 21, 4)
    pale = step(0.95, 0.10, t + 0.10 * (n - 0.5))[..., None]
    crack = step(0.030, 0.012, np.abs(fbm(p.P, 7, 25, 3) - 0.5)) * 0.22
    hide = (L("#47535F") * (1 - pale) + L("#B4BCC1") * pale) * (np.clip(a, 0.22, 1.3) ** 1.9 * (0.72 + 0.56 * n) * (1 - crack) * np.clip(fold, 0.65, 1.25))[..., None]
    k = e[..., None] * (0.22 + 0.40 * pale)
    hide = hide * (1 - k) + L("#C9DCE8") * k
    k = body * step(1.0, 0.86, t)
    p.lay(hide, k, cloth=True)
    p.m = p.m * (1 - body * step(0.80, 0.55, t))  # the pale half keeps its own colour
    # rime on the hem
    col, al0 = around(p, licks, lo, 0.0)
    p.lay(col * (0.80 + 0.35 * noise(p.P, 14, 3))[..., None], al0 * body * 0.92)

    # the sleeves: the dragon's hide from the elbow down, darker than the mantle so its points stand off them
    side = np.sign(p.x)
    bend = np.arctan2(p.y, (p.x - side * 1.0) * side)
    k = arm * step(0.98, 0.80, p.z + 0.10 * np.cos(bend * 3))
    p.lay(hide_of(p, bend * 0.36, p.z, 0.283, 0.17, 3, "#78828B", "#A3B2BD") * np.clip(fold, 0.6, 1.3)[..., None], k)
    up = arm * (p.z > 0.2) * (1 - k)  # the row of coins above the elbow goes
    p.lay(L(STEEL) * (np.clip(fold, 0.7, 1.4) * grain)[..., None], up, cloth=True)
    p.m = np.maximum(p.m, up)
    p.even = np.maximum(p.even, np.maximum(k, up) > 0.5)

    inner = robe & ~out & ~arm  # the lining and the under robe: dark, with the same rime, as both show through in a run
    p.lay(L("#38414B") * np.clip(fold, 0.6, 1.4)[..., None], p.pl.of("L1_Spodnia") * step(0.25, 0.1, p.z))
    p.lay(L("#313943") * grain[..., None], inner)
    p.lay(col * 0.8, al0 * inner)
    # the under robe looks out of the robe's slits at the sides and behind, its lining in a run: there it is the same hide
    under = p.pl.of("L1_Spodnia") * np.maximum(step(-0.45, -0.25, p.y), ~out)
    p.lay(hide, under * step(1.0, 0.86, t))
    p.lay(col * (0.80 + 0.35 * noise(p.P, 14, 3))[..., None], al0 * under * 0.92)
    p.even = np.maximum(p.even, under * (t < 1) > 0.5)
    # the stole: the plates of the dragon's belly
    stole = p.pl.of("L3_Szal")
    mid = np.where(stole, np.abs(np.abs(p.x) - 0.42), 0)
    v = (p.z - 0.35 * mid) / 0.24
    f = v - np.floor(v)
    tone = 0.9 + 0.2 * (np.sin(np.floor(v) * 7.7) * 9.1 % 1)
    c = L("#C3C8CA") * (tone * (0.55 + 0.62 * step(1.0, 0.1, f)) * (0.8 + 0.4 * fbm(p.P, 8, 5, 4)))[..., None]
    c = c * (1 - 0.72 * step(0.86, 0.97, f))[..., None]
    k = (step(0.16, 0.04, f) * 0.6)[..., None]
    c = c * (1 - k) + L(FROST) * k
    p.lay(c, stole * 1.0)
    p.even = np.maximum(p.even, stole)
    # rime where the cold settles: the belt's edges, the boots
    p.lay(FROST, p.pl.of("L7_Sandaly") * step(-1.75, -2.35, p.z + 0.5 * (noise(p.P, 6, 6) - 0.5)) * 0.14)


# ---------------------------------------------------------------------------------------------------------------


C, A, B, BACK = 1.22, 0.62, 1.00, 0.83  # the almond's middle, half width, half height, its place behind the back


def far(z):
    """The almond leans: its foot at the belt, its point away from the hair."""
    return BACK + 0.24 * (z - C)


def almond(s, k=1.0):
    """Its edge at s = -1 (the foot) .. 1 (the point)."""
    return A * k * (1 - abs(s) ** 1.9), C + B * k * s


def eye(_worn):
    o = Ornament()
    o.sharp = 38
    # the frame: two bows of steel that cross at the point
    for s in (1, -1):
        path, r = [], []
        for t in np.linspace(-1, 0.97, 10):
            x, z = almond(t)
            path.append((s * x, far(z), z))
            r.append(0.105 - 0.030 * max(t, 0) ** 2)
        o.tube(path, r, 5, "rama", flat=1.25, caps=False)
    # six claws out of it, each in a knuckle of scales; the upper pair spread clear of the head
    for s in (1, -1):
        for t, long, wide, tilt, bend in ((-0.46, 0.74, 0.130, -24, 74), (0.12, 0.98, 0.160, -2, 74), (0.52, 1.10, 0.165, 24, 60)):
            x, z = almond(t)
            at, path, r = np.array((x - 0.04, 0.0, z)), [], []
            for i, k in enumerate(np.linspace(0, 1, 6)):
                g = math.radians(tilt + bend * k)
                if i:
                    at = at + np.array((math.cos(g), 0, math.sin(g))) * long / 5
                path.append((s * at[0], far(z) + 0.07 * math.sin(math.pi * k), at[2]))
                r.append(wide * (1 - k) ** 0.72 * (1 + 0.25 * math.sin(math.pi * min(k * 2, 1))))
            r[-1] = 0.0
            o.tube(path, r, 6, "szpon", flat=0.85, caps=False)
            a, b = np.array(path[0]), np.array(path[1])
            o.tube([a + (b - a) * k for k in (-0.75, 0.10, 0.95)], [0.06, wide * 1.42, wide * 1.05], 6, "knykiec", flat=0.9, caps=False)
    # the set's sign: a crest of three ice spikes on the upper bow
    for x, t, long, wide, lean in ((0.0, 0.93, 0.76, 0.160, 0), (1, 0.79, 0.54, 0.125, 25), (-1, 0.79, 0.54, 0.125, -25)):
        z = almond(t)[1]
        at = np.array((x * almond(t)[0], far(z), z))
        g = math.radians(lean)
        d = np.array((math.sin(g), 0.30, math.cos(g)))
        o.shard(at - d * 0.05, at + d * long, wide, "lod", 5, twist=0.0, waist=0.30, wide=1.25, flat=0.75)
    # the flame: the outfit's name, read from the player's camera; it leans with the frame
    foot, n = C - B * 0.42, 8
    path, r = [], []
    for t in np.linspace(0, 1, n):
        path.append((0.07 * (math.sin(t * 5.0) + 0.4 * t), far(foot + 1.12 * t) + 0.10, foot + 1.12 * t))
        r.append(0.176 * (0.45 + 0.75 * math.sin(math.pi * min(t * 1.6 + 0.12, 1)) if t < 0.32 else 1.18 * (1 - (t - 0.32) / 0.68) ** 0.85))
    r[-1] = 0.0
    o.tube(path, r, 6, "plomien", flat=0.65, caps=False)
    # the bowl it burns in: a scale of steel on the frame's foot
    y = far(foot) + 0.06
    o.tube([(0, y - 0.05, foot - 0.44), (0, y, foot - 0.18), (0, y, foot + 0.05), (0, y, foot + 0.02)], [0.05, 0.16, 0.23, 0.14], 7, "rama", flat=0.7)
    # what carries it: two thick paws of the dragon from under the mantle, their talons closed on the bows
    for s in (1, -1):
        x, z = almond(-0.17)
        y = far(z)
        o.tube([(s * 0.46, 0.34, 1.50), (s * 0.60, 0.62, 1.36), (s * (x + 0.05), y - 0.03, z + 0.10), (s * (x + 0.02), y, z - 0.10)], [0.25, 0.235, 0.20, 0.12], 7, "knykiec")
        for dz in (0.10, -0.10):
            o.tube([(s * (x + 0.10), y + 0.09, z + dz), (s * (x - 0.03), y + 0.18, z + dz - 0.01), (s * (x - 0.19), y + 0.09, z + dz * 0.8 - 0.05)], [0.075, 0.082, 0], 5, "szpon", caps=False)
    mantle(o)
    return o, {"rama": (48, 128, frame), "szpon": (64, 160, claw), "knykiec": (64, 64, knuckle), "plomien": (48, 112, flame), "luska": (96, 96, plate("#99A2A8")), "bok": (96, 96, plate("#6C7780")),
               "grzbiet": (96, 96, plate("#3C4650")),
               "ciemno": (16, 16, swatch("#20262C", 0.7, 1.2, 4, 1)), "lod": (48, 96, gem)}


RINGS = ((0.40, 0.36, 1.93), (0.60, 0.50, 1.86), (0.90, 0.60, 1.74), (1.22, 0.66, 1.50), (1.36, 0.70, 1.22))


def shell(q, k):
    """The mantle's surface: q = the angle (0 the back), k = 0 the neck .. 4 the hem."""
    i = min(int(k), len(RINGS) - 2)
    a = np.array(RINGS[i]) + (np.array(RINGS[i + 1]) - RINGS[i]) * (k - i)
    s, c = math.sin(q), math.cos(q)
    n = 1.45
    x, y = np.sign(s) * abs(s) ** (2 / n / 1.38), np.sign(c) * abs(c) ** (2 / n / 1.38)
    drop = 0.16 * max(0, abs(c) - 0.55) * (k / 4)
    return np.array((a[0] * x, a[1] * y, a[2] - drop))


def mantle(o):
    """Three rows of the dragon's great scales over the shoulders, the points off the cloth."""
    n = 14
    for i in range(n):  # what lies under them
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for k in (0, 1.95):
            f = [shell(a, k), shell(a, k + 1.95), shell(b, k + 1.95), shell(b, k)]
            o.face(f[::-1], "ciemno", [(0, 1), (0, 0), (1, 0), (1, 1)][::-1])
    for row, (k0, k1, m, off) in enumerate(((2.20, 4.40, 13, 0.0), (1.10, 3.15, 12, 0.5), (0.20, 1.90, 10, 0.0))):
        lift = 0.05 + 0.03 * row
        for i in range(m):
            q = 2 * math.pi * (i + off) / m
            h = math.pi / m * 1.15
            put = lambda dq, k, up: shell(q + dq, min(k, 3.999)) + out(q, k) * up + (0, 0, -0.12 * max(0, k - 4))  # noqa: E731,B023
            tl, tr, sl, sr, tip = put(-h * 0.8, k0, 0.02), put(h * 0.8, k0, 0.02), put(-h, k0 + (k1 - k0) * 0.52, lift), put(h, k0 + (k1 - k0) * 0.52, lift), put(0, k1, lift + 0.05)
            top, mid = put(0, k0, 0.06), put(0, k0 + (k1 - k0) * 0.5, lift + 0.07)
            tile = "grzbiet" if math.cos(q) > 0.45 else "luska" if math.cos(q) < -0.3 else "bok"  # darker on the back, as on the beast
            for f, uv in (((tl, sl, mid, top), ((0.1, 1), (0, 0.48), (0.5, 0.5), (0.5, 1))), ((top, mid, sr, tr), ((0.5, 1), (0.5, 0.5), (1, 0.48), (0.9, 1))),
                          ((sl, tip, mid), ((0, 0.48), (0.5, 0), (0.5, 0.5))), ((mid, tip, sr), ((0.5, 0.5), (0.5, 0), (1, 0.48)))):
                o.face(f[::-1], tile, list(uv)[::-1])
    # the clasp: two claws round a drop of ice
    c = shell(math.pi, 2.9) + (0, -0.15, 0)
    o.shard(c + (0, 0, 0.17), c + (0, -0.02, -0.26), 0.10, "lod", 5, waist=0.3, wide=1.3, flat=0.8)
    for s in (1, -1):
        o.tube([c + (s * x, y, z) for x, y, z in ((0.20, 0.02, 0.34), (0.27, -0.03, 0.14), (0.24, -0.05, -0.08), (0.10, -0.06, -0.27))], [0.06, 0.085, 0.062, 0], 6, "szpon", caps=False)


def out(q, k):
    v = np.array((math.sin(q), math.cos(q), 0.75))
    return v / np.linalg.norm(v)


def frame(w, h):
    """Dark steel, its edges rimed: they part it from the mantle behind."""
    u, v, q = grid(w, h)
    c = L("#8293A1") * (0.6 + 0.8 * fbm(q * (5, 14, 1), 1.0, 2, 4))[..., None]
    ragged = 0.05 * (fbm(q * (3, 16, 1), 1.0, 9, 3) - 0.5)
    k = np.maximum(step(0.12, 0.05, np.abs(u - 0.25)) * 0.7, step(0.125, 0.065, np.abs((u * 5 + 0.5) % 1 - 0.5) / 5 * 2 + ragged) * 0.75)[..., None]
    return c * (1 - k) + L("#DCE9F1") * k


def claw(w, h):
    """A claw: grey horn at the root, growth rings, pale ice further on, a white point."""
    u, v, q = grid(w, h)
    n = fbm(q * (4, 12, 1), 1.0, 4, 4)
    k = step(0.05, 0.50, v + 0.2 * (n - 0.5))[..., None]
    c = L("#A9B1B5") * (1 - k) + L("#F0F4F4") * k
    c = c * (0.75 + 0.45 * n)[..., None] * (1 - 0.28 * step(0.5, 0.1, v) * (np.sin(v * 100 + 2 * n) > 0.3))[..., None]
    k = (step(0.66, 0.95, v) * 0.8)[..., None]
    return c * (1 - k) + L("#8FD0F2") * k


def knuckle(w, h):
    u, v, q = grid(w, h)
    a, e = scales(u * 4, v * 2.2, 1.0, 0.7)
    c = L("#5B6670") * (a * (0.7 + 0.6 * fbm(q, 9, 3, 3)))[..., None]
    return c * (1 - 0.8 * e[..., None]) + L(FROST) * 0.8 * e[..., None]


def flame(w, h):
    """Cold fire: a white heart on the side away from the back (u = 0.75), narrowing upwards, in a coat of saturated ice."""
    u, v, q = grid(w, h)
    n = fbm(q * (9, 2.2, 1), 1.0, 6, 3) - 0.5
    k = step(0.45, 0.95, v + 0.2 * n)[..., None]
    c = L("#4CC3FA") * (1 - k) + L("#1F82D6") * k
    wide = 0.105 * np.clip(1 - np.clip(v - 0.22, 0, 1) / 0.50, 0, 1) ** 0.7 + 0.05 * n
    away = np.abs(u - 0.75)
    for reach, col in ((0.050, "#A6E8FF"), (0.0, "#FFFFFF")):
        k = (step(0.035, -0.005, away - wide - reach) * step(0.80, 0.62, v))[..., None]
        c = c * (1 - k) + L(col) * k
    return c


def plate(tone):
    """One great scale: cracked, darker at the root, rime on its edge and along the ridge."""
    def paint_(w, h):
        u, v, q = grid(w, h)
        n = fbm(q, 6, 3, 4)
        c = L(tone) * ((0.72 + 0.5 * n) * (1.12 - 0.72 * step(0.30, 0.95, v)))[..., None]
        c = c * (1 - 0.40 * step(0.030, 0.012, np.abs(fbm(q, 4, 8, 3) - 0.5)))[..., None]
        x = np.abs(u - 0.5) * 2
        rim = np.where(v < 0.49, v / 0.49 - x, 1 - x)
        k = np.maximum(step(0.17, 0.05, rim) * step(0.75, 0.45, v), step(0.05, 0.02, x) * 0.5)[..., None] * 0.8
        return c * (1 - k) + L("#DCEAF2") * k
    return paint_


def gem(w, h):
    """Ice as on the whole set: deep blue at the root, pale at the point, a light ridge on every facet."""
    u, v, q = grid(w, h)
    k = step(0.05, 0.85, v + 0.15 * (fbm(q, 5, 3, 3) - 0.5))[..., None]
    c = (L("#2A78BC") * (1 - k) + L("#A9DDF5") * k) * (0.85 + 0.3 * fbm(q * (6, 2, 1), 1.0, 5, 3))[..., None]
    k = (step(0.88, 0.97, np.abs(u * 5 % 1 - 0.5) * 2) * 0.6)[..., None]
    return c * (1 - k) + L("#E6F6FD") * k


OUTFIT = ("outfit_cleric_frostpeak", {
    "look": "nag_smok_kaplan", "name": "Kapłan Zimnego Płomienia", "base": "wyrocznia", "off": ["L5_Glowa", "L6_Welony", "L5_Ozdoby"], "paint": paint, "ornament": eye,
    "gloss": {"rama": (0.45, 0.45), "szpon": (0.0, 0.32), "knykiec": (0.0, 0.6), "plomien": (0.0, 0.55), "luska": (0.0, 0.5), "bok": (0.0, 0.5), "grzbiet": (0.0, 0.5), "ciemno": (0.3, 0.6),
              "lod": (0.0, 0.15)}})
