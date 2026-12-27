"""outfit_mage_frostpeak, "Szept Lodowca": the mage who took Vaelgrath's mane. The ashen archmage's robe without its mask and
brass, painted anew: a frost-grey robe with nine broad blades of ice grown up from its hem, a mantle of large dark steel scales
with rimed edges; behind the collar the dragon's frill, five great spikes of ice with a dark skin between them, and from its tallest
one the dragon's spine down the cape: four single spikes, each smaller than the one above. On the breast the dragon's eye.
Read by nagrody_stroje.boss_sets."""

import math

import numpy as np

import barwniki as D
from nagrody import SIZE, Ornament, cells, fbm, grid, noise, smooth, step

L = D.hex_lin
FROST, STEEL, DARK = "#B0BDC9", "#33414F", "#141C26"
DEEP, ICE, PALE, WHITE = "#0F3A66", "#4793C4", "#9CD3EE", "#F2FAFF"
# the squares of the source's map (x0, y0, x1, y1)
SKIRT, SKIRT_IN = (0, 0, 826, 226), (0, 226, 580, 384)
BODICE, SLEEVES = (0, 590, 455, 767), ((684, 696, 862, 820), (684, 820, 862, 942))
COLLAR, COLLAR_IN = (0, 384, 512, 467), (0, 963, 361, 1024)
MANTLE, CAPE, CAPE_IN = (512, 383, 1000, 462), (0, 467, 500, 591), ((496, 465, 750, 534), (748, 465, 998, 510))
UNDER, PLASTRON = (576, 224, 1010, 357), (0, 803, 385, 965)


def square(p, layer, r):
    """The square's texels and their place in it: u along its rows (each row stretched to 0..1), v down it."""
    x0, y0, x1, y1 = r
    on = np.zeros((SIZE, SIZE), bool)
    on[y0:y1, x0:x1] = True
    on &= p.pl.of(layer)
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(float)
    a, b = np.full(SIZE, float(x0)), np.full(SIZE, float(x1))
    for k in range(y0, y1):
        s = np.where(on[k])[0]
        if len(s):
            a[k], b[k] = s[0], s[-1] + 1
    return on, (x + 0.5 - a[:, None]) / (b - a)[:, None], (y + 0.5 - y0) / (y1 - y0)


def scales(u, v, count, rows, seed=0, long=1.62):
    """Overlapping pointed scales, `count` round and `rows` down: (inside, along 0 top..1 tip, from the middle 0..1 the rim,
    who 0..1). The upper row lies over the lower one."""
    a, b = u * count, v * rows + 0.55
    inside, along = np.zeros(u.shape, bool), np.zeros(u.shape)
    rim, who = np.ones(u.shape), np.zeros(u.shape)
    for up in (1, 0):
        r = np.floor(b) - up
        t = (b - r) / long
        q = a + 0.5 * (r % 2)
        c = np.floor(q)
        half = 0.50 * (1 - np.clip((t - 0.42) / 0.58, 0, 1) ** 1.9)
        d = np.abs(q - c - 0.5) / np.maximum(half, 1e-4)
        hit = ~inside & (t <= 1) & (d <= 1)
        inside |= hit
        along = np.where(hit, t, along)
        rim = np.where(hit, np.maximum(d, t), rim)
        name = np.sin((c % count) * 12.9898 + r * 78.233 + seed * 3.7) * 43758.5453
        who = np.where(hit, name - np.floor(name), who)
    return inside, along, rim, who


def hide(p, u, v, count, rows, body, edge, gap=DARK, seed=0, crack=5.0):
    """The dragon's hide: every scale rises to its tip, a ridge down its middle, a rimed edge, cracks like old ice."""
    inside, along, rim, who = scales(u, v, count, rows, seed)
    _, e, _ = cells(p.P, crack, seed + 2)
    k = (0.42 + 0.85 * along) * (0.78 + 0.44 * who) * (0.72 + 0.56 * fbm(p.P, 9, seed, 4)) * (1 - 0.40 * step(0.07, 0.01, e))
    c = L(body) * k[..., None]
    rime = step(0.80, 0.96, rim) * step(0.30, 0.75, along)
    c = c * (1 - rime)[..., None] + L(edge) * ((0.75 + 0.5 * fbm(p.P, 14, seed + 5)) * rime)[..., None]
    return np.where(inside[..., None], c, L(gap) * 0.9)


def folds(p, on, u):
    """The source's painted folds of a square as a profile along its rows, without its damask."""
    lum = smooth(D.lum(p.old), 2)
    n = 160
    k = np.clip((u * n).astype(int), 0, n - 1)
    ys = np.where(on.any(1))[0]
    use = on & (np.arange(SIZE)[:, None] < ys[0] + (ys[-1] - ys[0]) * 0.62)
    f = np.bincount(k[use], lum[use], n) / np.maximum(np.bincount(k[use], minlength=n), 1)
    pad = np.concatenate([f[-9:], f, f[:9]])
    f = np.convolve(pad, np.ones(5) / 5, "same")[9:-9]
    wide = np.convolve(np.concatenate([f[-20:], f, f[:20]]), np.ones(41) / 41, "same")[20:-20]
    return np.interp(np.clip(u, 0, 1) * n - 0.5, np.arange(n), np.clip(f / wide, 0.55, 1.5) ** 1.5)


def shards(p, u, up, fold, layers, seed=3):
    """Ice grown up from the hem, the mane's own shape: rows of tall blades, each with a lit and a dark side, deep at its foot
    and white at its tip; `up`: the height over the hem 0..1, `layers`: (blades round, height, light) from the back row on.
    Returns (colour, mask)."""
    c, on = np.zeros((SIZE, SIZE, 3)), np.zeros((SIZE, SIZE))
    n = fbm(p.P, 7, seed, 4)
    for i, (count, high, light) in enumerate(layers):
        for odd in (0.0, 0.5):  # neighbours overlap
            a = u * count + 0.31 * i + odd
            k = np.floor(a)
            r = np.sin((k % count) * 12.9898 + (i + odd) * 47.1 + seed) * 43758.5453
            r = r - np.floor(r)
            h = high * (0.62 + 0.55 * r)
            t = up / h
            x = a - k - 0.5 - (r - 0.5) * 0.30 * t  # leaning
            half = 0.47 * np.where(t < 0.35, 0.80 + 0.57 * t, np.clip((1 - t) / 0.65, 0, 1))
            m = step(0.0, 0.05, half - np.abs(x)) * (t < 1)
            q = np.clip(t + 0.14 * (n - 0.5), 0, 1)
            col = L(DEEP) * step(0.42, 0.0, q)[..., None] + L(ICE) * (step(0.0, 0.42, q) * step(0.80, 0.42, q))[..., None]
            col = col + L(PALE) * (step(0.42, 0.80, q) * step(1.05, 0.82, q))[..., None] + L(WHITE) * step(0.82, 1.05, q)[..., None]
            ridge = 0.05 * (r - 0.5)
            col = col * (np.where(x > ridge, 0.66, 1.18) * light * (0.72 + 0.56 * n) * (0.6 + 0.4 * fold))[..., None]
            rim = step(0.085, 0.03, half - np.abs(x)) * step(0.15, 0.5, t) * 0.6 + 0.35 * step(0.05, 0.015, np.abs(x - ridge)) * step(0.1, 0.4, t)
            col = col * (1 - rim)[..., None] + L("#DDF3FF") * rim[..., None]
            c = c * (1 - 0.45 * step(0.16, 0.0, np.abs(x) - half) * (t < 1.05))[..., None]  # its shadow on those behind
            c = c * (1 - m)[..., None] + col * m[..., None]
            on = np.maximum(on, m)
    return c, on


def blades(P, rows, foot=0.0):
    """Broad blades of ice at the skirt's hem by the place on the figure, so they stand upright and straight whatever the map does:
    each a lit and a dark side with a hard ridge between, deep at its foot, white along its edges. `rows` from the back one on:
    (blades round, turn, lowest tip, highest tip, light). `foot`: see `fine`. Returns (colour, mask, the shadow on the
    cloth behind)."""
    x, y, z = (P[..., k] for k in range(3))
    turn = np.arctan2(x / 1.30, -(y - 0.05) / 0.95) / (2 * math.pi) + 0.5
    foot = -2.05 + 0.30 * step(0.1, 0.6, y)  # the torn hem is shorter behind: the ice stands higher there
    c, on, dark = np.zeros(P.shape), np.zeros(x.shape), np.zeros(x.shape)
    for i, (count, off, low, high, light) in enumerate(rows):
        a = turn * count + off
        wide = 6.6 / count
        for q in (0, 1, -1):  # a blade is wider than its place: the neighbours' feet lie under it
            k = np.floor(a) + q
            r = np.sin((k % count) * 78.233 + i * 12.99 + 1.3) * 43758.5453
            r = r - np.floor(r)
            top = low + (high - low) * r
            t = (z - foot) / (top + 2.05)
            lean = 0.34 * (((k % count) * 0.618 + 0.3 * i) % 1 - 0.5)
            d = (a - k - 0.5 - lean * t) * wide  # studs from its middle
            half = 0.66 * wide * np.clip(1 - t, 0, 1) ** 1.12
            edge = half - np.abs(d)
            ridge = 0.16 * wide * (r - 0.4) * (1 - t)
            lit = d < ridge
            col = L("#0B2B52") * step(0.45, 0.0, t)[..., None] + L("#2F7FBE") * (step(0.0, 0.45, t) * step(1.0, 0.55, t))[..., None]
            col = (col + L("#7CC4EA") * step(0.55, 1.0, t)[..., None]) * (np.where(lit, 1.45, 0.50) * light)[..., None]
            col = np.where(((edge < np.maximum(np.where(lit, 0.036, 0.018), 1.2 * foot) * step(0.10, 0.45, t)))[..., None], L("#E4F6FF") * light, col)
            m = (edge > 0) & (t < 1)
            near = step(0.09, 0.0, -edge) * (t < 1.03) * ~m
            c = np.where(m[..., None], col, c * (1 - 0.55 * near)[..., None])
            dark = np.where(m, 0, np.maximum(dark, near))
            on = np.maximum(on, m)
    return c, on, dark


def ghost(u, v, count, rows):
    """The scales woven into the robe: light and dark over its colour."""
    inside, along, rim, _ = scales(u, v, count, rows, 9)
    return np.where(inside, 0.80 + 0.30 * along, 0.78) * (1 + 0.24 * step(0.84, 0.95, rim) * inside)


def fine(P, on, draw, across=5, down=15):
    """`draw(P, foot)` (a tuple of arrays) averaged over each texel's own patch of the figure, weighted as the game blends texels (a tent
    some three texels wide): hard edges without a saw, also where the skirt's square is squeezed and an upright line lies almost along
    its rows. `foot`: how far round the figure one texel reaches there, in studs: a line thinner than that breaks into dots."""
    d = []
    for ax in (1, 0):
        a, b = np.roll(P, -1, ax), np.roll(P, 1, ax)
        ha, hb = (on & np.roll(on, k, ax) & (np.abs(q - P).max(-1) < 0.3) for k, q in ((-1, a), (1, b)))
        g = np.where(ha[..., None], a - P, 0) + np.where(hb[..., None], P - b, 0)
        d.append(g / np.maximum(ha.astype(float) + hb, 1)[..., None])
    use = np.where(on)
    foot = np.hypot(d[1][use][:, 0], d[1][use][:, 1])
    out, total = None, 0.0
    for i in np.linspace(-1, 1, across + 2)[1:-1]:
        for j in np.linspace(-1, 1, down + 2)[1:-1]:
            w = (1 - abs(i)) * (1 - abs(j))
            got = [np.asarray(v, float) * w for v in draw(P[use] + d[0][use] * i * 1.4 + d[1][use] * j * 2.0, foot)]
            out = got if out is None else [o + v for o, v in zip(out, got)]
            total += w
    back = []
    for v in out:
        full = np.zeros(on.shape + v.shape[1:])
        full[use] = v / total
        back.append(full)
    return back


def cover(a, b):
    """A cover of the book, `a` towards the clasp and `b` up from its middle in studs: one great scale of the dragon in a dark
    frame, held by its claw, which reaches over from the clasp's side."""
    flat = np.stack([a, b, a * 0], -1)
    t = np.clip((0.33 - b) / 0.66, 0, 1)  # down the scale
    half = 0.265 * np.where(t < 0.38, np.sqrt(np.clip(1 - ((0.38 - t) / 0.40) ** 2, 0, 1)), 1 - np.clip((t - 0.38) / 0.62, 0, 1) ** 1.7)
    edge = np.minimum(half - np.abs(a), 0.35 - np.abs(b))
    n = fbm(flat, 9, 3, 4)
    _, crack, who = cells(flat, 4.6, 4)
    c = L("#C2CDD6") * ((0.55 + 0.75 * t) * (0.80 + 0.40 * n) * (0.84 + 0.32 * who) * np.where(a > 0, 1.12, 0.78))[..., None]
    c = c * (1 - 0.62 * step(0.060, 0.015, crack))[..., None]
    rime = step(0.050, 0.022, edge)[..., None]
    c = c * (1 - rime) + L(WHITE) * rime
    ground = L("#1A2836") * ((0.7 + 0.6 * n) * (1 - 0.6 * step(0.06, 0.0, -edge)))[..., None]
    frame = step(0.045, 0.030, np.minimum(0.31 - np.abs(a), 0.375 - np.abs(b)))[..., None]
    ground = ground * (1 - frame) + L("#5E7488") * frame
    k = step(-0.006, 0.006, edge)[..., None]
    c = ground * (1 - k) + c * k
    far, along, over = np.full(a.shape, 9.0), np.zeros(a.shape), np.zeros(a.shape)
    for q in np.linspace(0, 1, 40):  # the claw: an arch over the scale's middle, its point down
        x, y = 0.33 - 0.46 * q + 0.06 * q * q, 0.03 + 0.44 * q - 0.66 * q * q
        d = np.hypot(a - x, b - y) - 0.105 * (1 - q) ** 0.50
        hit = d < far
        far, along, over = np.where(hit, d, far), np.where(hit, q, along), np.where(hit, b - y + 0.5 * (x - a), over)
    c = c * (1 - 0.65 * step(0.045, 0.0, far))[..., None]
    claw = L("#1F3345") * np.where(over > 0.012, 2.3, 0.7)[..., None] + L("#4FA3D6") * (step(0.60, 1.0, along) * np.where(over > 0.012, 1.0, 0.4))[..., None]
    claw = claw * (1 - 0.8 * step(-0.022, -0.008, far))[..., None]
    k = step(0.006, -0.006, far)[..., None]
    return c * (1 - k) + claw * k


def book(p):
    """The book at the belt: its covers by their squares, the clasp's drop and knob by their place over the outer cover."""
    belt = p.pl.of("L4_Pas")
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(float)
    for x0, y0 in ((506, 541), (586, 541)):  # the outer faces: slanted squares, 48 x 68
        v = (y + 0.5 - y0) / 68
        u = (x + 0.5 - x0 - 11.5 * v) / 48
        face = belt & (u > -0.14) & (u < 1.14) & (v > -0.10) & (v < 1.10)
        where = np.stack([(u - 0.5) * 0.62, (0.5 - v) * 0.75, u * 0], -1)
        p.lay(fine(where, face, lambda q, _: (cover(q[..., 0], q[..., 1]),), 9, 13)[0], face)
    out = np.array([-0.84, 0.43, 0.33])
    out /= np.linalg.norm(out)
    up = np.array([0, 0, 1.0]) - out * out[2]
    up /= np.linalg.norm(up)
    q = p.P - (-1.375, 0.635, -0.995)
    clasp = belt & (p.x < -1.2) & ((x >= 934) & (x < 979) & (y >= 613) & (y < 649) | (x >= 990) & (y >= 638) & (y < 651))
    p.lay(fine(q, clasp, lambda w, _: (cover(w @ np.cross(out, up), w @ up),), 5, 5)[0], clasp)
    p.lay("#2C4458", clasp & (x >= 990))  # the claw's knuckle
    p.lay("#4E6274", belt & (x >= 991) & (y >= 612) & (y < 634))  # the corners


def paint(p):
    robe, mantle = "L2_Szata", "L3_Plaszcz"
    grain = 0.84 + 0.32 * fbm(p.P, 16, 3, 4)
    worn = 1 - 0.20 * step(0.50, 0.75, fbm(p.P, 1.7, 8, 4))
    # the robe: frost-grey wool with a ghost of scales woven in, blades of ice grown up from its hem
    turn = np.arctan2(p.x, -p.y) / (2 * math.pi) + 0.5
    for r in (SKIRT, SKIRT_IN, BODICE, *SLEEVES):
        on, u, v = square(p, robe, r)
        if r is SKIRT_IN:  # it lies on the outer cloth in front and shows through in places: the same folds, the same scales
            f = np.interp(turn, *outer)
        else:
            f = folds(p, on, u)
        if r is SKIRT:
            top = on & (v < 0.4)
            row = np.clip((turn[top] * 200).astype(int), 0, 199)
            have = np.bincount(row, minlength=200)
            outer = (np.where(have > 0)[0] + 0.5) / 200, (np.bincount(row, f[top], 200) / np.maximum(have, 1))[have > 0]
        if r in (SKIRT, SKIRT_IN):
            weave = fine(p.P, on, lambda q, _: (ghost(np.arctan2(q[..., 0], -q[..., 1]) / (2 * math.pi) + 0.5, (0.56 - q[..., 2]) / 2.45, 16, 4.5),))[0]
        elif r is BODICE:
            weave = ghost(turn, v, 14, 4.2)
        else:
            weave = 1.0
        p.lay(L(FROST) * (f * grain * worn * weave)[..., None], on.astype(float))
        p.m = np.where(on, 1.0, p.m)
        if r in (SKIRT, SKIRT_IN):
            up = 1 - v
            c, m, dark = fine(p.P, on, lambda q, foot: blades(q, ((9, 0.5, -1.35, -1.12, 0.62), (9, 0.0, -1.08, -0.72, 1.0)), foot))
            p.shade(0.42, on * dark)
            c = c / np.maximum(m, 1e-3)[..., None] * (0.86 + 0.14 * f + 0.30 * (fbm(p.P, 5, 3, 4) - 0.5))[..., None]
            p.lay(c, on * m)
            p.lay(L(WHITE) * (0.95 * grain)[..., None], on * step(0.035, 0.015, up + 0.02 * (fbm(p.P, 9, 6) - 0.5)))
            if r is SKIRT_IN:
                p.shade(0.74, on * step(-0.15, -0.25, p.y))
        elif r in SLEEVES:
            p.lay(hide(p, u, v, 7, 5.0, STEEL, PALE, seed=4), on * step(0.60, 0.62, v))
            p.lay(L(WHITE) * 0.8, on * step(0.03, 0.01, np.abs(v - 0.60)))
        p.even = np.maximum(p.even, on)
    # the mantle: two tiers of large scales
    for r, count, rows, body, edge, seed in ((CAPE, 12, 2.7, "#3C4C5C", PALE, 1), (MANTLE, 14, 2.0, "#A3ADB5", WHITE, 2)):
        on, u, v = square(p, mantle, r)
        p.lay(hide(p, u, v, count, rows, body, edge, seed=seed), on.astype(float))
        p.shade(0.45, on * step(0.10, 0.0, v))
        p.lay(L(WHITE) * 0.85 * grain[..., None], on * step(0.945, 0.965, v))
        p.even = np.maximum(p.even, on)
    for r in CAPE_IN:
        on, u, v = square(p, mantle, r)
        p.lay(L("#16283B") * grain[..., None], on.astype(float))
        p.even = np.maximum(p.even, on)
    # the collar: dark hide outside, a wall of ice within, its burnt teeth now rimed
    on, u, v = square(p, mantle, COLLAR)
    p.lay(hide(p, u, 1 - v, 15, 2.4, "#2A3848", ICE, seed=6), on.astype(float))
    p.lay(L(WHITE) * grain[..., None], on * step(0.17, 0.10, v + 0.06 * (fbm(p.P, 6, 2) - 0.5)))
    p.even = np.maximum(p.even, on)
    on, u, v = square(p, mantle, COLLAR_IN)
    p.lay(L("#123356") * grain[..., None], on.astype(float))
    c, m = shards(p, u, v * 0 + np.clip(1.02 - v, 0, 1), np.ones_like(u), ((15, 1.05, 0.75),), 5)
    p.lay(c, on * m)
    p.lay(L(WHITE) * grain[..., None], on * step(0.14, 0.07, v))
    p.even = np.maximum(p.even, on)
    # under it all: the belly's plates, dark
    for r, rows in ((UNDER, 6), (PLASTRON, 8)):
        on, u, v = square(p, "L1_Spodnia", r)
        t = (v * rows) % 1
        p.lay(L("#27435E") * ((0.45 + 0.9 * t) * grain)[..., None], on.astype(float))
        p.even = np.maximum(p.even, on)
    p.swap(["L1_Spodnia"], [("#24211F #1A1817 #2E2A28", None), ("#8E8E8A #B0B0AA #6E6E6A", "#7F8B96")], g=0.9)
    p.swap(["L6_Buty"], [("#24211F #3D3836 #161413", "#27323E"), ("#8E8E8A #B8B6B0 #6E6E6A", "#8C98A4"), ("#B07A2A #8A6A30 #5E4A20", "#8FA3B4"), ("#C0522A #FF8A3C", ICE)])
    p.swap(["L4_Pas"], [("#8E8E8A #B8B6B0 #6E6E6A #D0CEC8", "#3E4F62"), ("#5A2018 #7A3226 #3A1410 #401A10", "#22303E"), ("#24211F #161413", "#18222C"),
                        ("#B07A2A #8A6A30 #5E4A20 #D0A040", "#A9BAC8"), ("#C0522A #FF8A3C #FFB35C #E06A20 #A2442F", ICE), ("#D8CFB0 #B8AE8C", "#C6D3DC")], g=0.9)
    book(p)
    # nothing warm is left of the ashen robe (the cuffs' red piping, the brown trousers with their sparks): the same shade, cold
    y = D.lum(p.c)
    warm = step(-0.06, 0.02, (p.c[..., 0] - p.c[..., 2]) / np.maximum(y, 1e-4)) * p.pl.on
    cold = L("#8295A8") / D.lum(L("#8295A8"))
    p.c = p.c * (1 - warm)[..., None] + cold * (y * warm)[..., None]


# ---------------------------------------------------------------------------------------------------------------

def sail(w, h):
    """The frill's skin: dark, thin ice, veins fanning up, its hollowed edge rimed white."""
    u, v, q = grid(w, h)
    c = L("#0A1D34") * step(0.55, 0.0, v)[..., None] + L("#22587F") * step(0.0, 0.75, v)[..., None]
    c = c * (0.55 + 0.9 * fbm(q * (16, 2, 1), 1.0, 2, 4))[..., None]
    k4 = np.clip(u * 4, 0, 3.999)
    i = k4.astype(int)
    at = np.array([1, 0.72, 0.62, 0.72, 1])
    edge = at[i] * (1 - k4 + i) + at[i + 1] * (k4 - i)  # where `mane` cuts it
    vein = np.min([np.abs(u - 0.5 - (x - 0.5) * (0.55 + 0.45 * v)) for x in (0.17, 0.39, 0.61, 0.83)], 0)
    k = np.maximum(step(0.10, 0.03, edge - v), 0.45 * step(0.016, 0.004, vein) * step(0.0, 0.4, v))
    return c * (1 - k)[..., None] + L("#D5F0FF") * k[..., None]


def mane(worn):
    o = Ornament()
    o.sharp = 28

    def foot(a, z, out=0.0):
        d = np.array([math.sin(a), math.cos(a), 0.0])
        q = worn._ray(d * 5 + (0, 0, z), -d, 0)
        return np.array(q) + d * out if q is not None else d * 0.8 + (0, 0, z)

    def blade(line, out, side, wide, thick, cuts=((0.0, 0.70), (0.30, 1.0), (0.68, 0.62))):
        """Ice of five facets along `line` (0..1), broad across `side`, its sharp ridge towards `out`; `cuts`: (at, share of the width)."""
        rings = []
        for t, k in cuts:
            ax = line(min(t + 0.05, 1)) - line(max(t - 0.05, 0))
            ax /= np.linalg.norm(ax)
            n = out - ax * out.dot(ax)
            n /= np.linalg.norm(n)
            s = np.cross(ax, n)
            s *= 1 if s.dot(side) > 0 else -1
            c, w, h = line(t), wide * k, thick * k
            rings.append([c + s * w, c + s * w * 0.30 + n * h, c - s * w * 0.42 + n * h * 0.72, c - s * w, c - n * h * 0.55])
        last = len(cuts) - 1
        for i in range(5):
            j = (i + 1) % 5
            u0, u1 = i / 5, (i + 1) / 5
            for k in range(last):
                v0, v1 = cuts[k][0], cuts[k + 1][0]
                o.face([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], "lod", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            o.face([rings[last][i], rings[last][j], line(1.0)], "lod", [(u0, cuts[last][0]), (u1, cuts[last][0]), ((u0 + u1) / 2, 1)])
        return line

    def spike(a, z, tip, wide, thick, bend, root=0.10):
        """A blade from the collar's foot, swept back and up again like the mane. Returns the line of its middle."""
        out, side = np.array([math.sin(a), math.cos(a), 0.0]), np.array([math.cos(a), -math.sin(a), 0.0])
        b, tip = foot(a, z, root), np.array(tip, float)
        return blade(lambda t: b + (tip - b) * t + out * bend * math.sin(math.pi * t) ** 0.8 - np.array([0, 0, 0.5 * bend]) * math.sin(math.pi * t),
                     out, side, wide, thick)

    def vertebra(z, long, wide, x=0.0):
        """One spike of the spine on its own scale: out of the cape, then swept down to the next one."""
        b = np.array(worn.back(x, z, -0.06))
        tip = b + (0.0, 0.62 * long, -0.88 * long)
        up = np.array([0.0, 0.55, 0.45]) * 0.34 * long
        slab(o, b + (0, 0.10, 0.06), wide * 1.75, wide * 1.9)
        blade(lambda t: b + (tip - b) * t + up * math.sin(math.pi * t) ** 0.9, np.array([0.0, 0.75, 0.66]), np.array([-1.0, 0, 0]),
              wide, wide * 0.85, ((0.0, 0.92), (0.22, 1.0), (0.48, 0.74), (0.76, 0.38)))

    r = math.radians
    # the great ones, uneven as grown ice; smaller between them and low at the sides
    great = {0: spike(r(4), 1.72, (0.10, 1.76, 3.84), 0.30, 0.21, 0.24)}
    for s, k in ((1, 1.0), (-1, 0.88)):
        great[s] = spike(s * r(40), 1.72, (1.16 * s * k, 1.56, 3.36 * (0.5 + 0.5 * k)), 0.25, 0.18, 0.24)
        great[2 * s] = spike(s * r(74), 1.74, (1.92 * s * k, 0.86, 3.02 * (0.55 + 0.45 * k)), 0.22, 0.16, 0.20)
        spike(s * r(100), 1.74, (1.50 * s, 0.02, 2.36), 0.12, 0.09, 0.06)
    # the frill: a skin of ice between the blades, hollowed at its edge
    for i in range(-2, 2):
        p, q = great[i], great[i + 1]
        hem = [p(0.80), p(0.58) * 0.62 + q(0.58) * 0.38, p(0.50) * 0.5 + q(0.50) * 0.5, p(0.58) * 0.38 + q(0.58) * 0.62, q(0.80)]
        low = [p(0.04) * (1 - t) + q(0.04) * t for t in (0, 0.33, 0.5, 0.67, 1)]
        for k in range(4):
            u0, u1 = k / 4, (k + 1) / 4
            v0, v1 = (1, 0.72, 0.62, 0.72, 1)[k:k + 2]
            o.both([low[k], low[k + 1], hem[k + 1], hem[k]], "zagiel", [(u0, 0), (u1, 0), (u1, v1), (u0, v0)])
    # the spine down the cape: four, single and large, each smaller than the one above
    for z, long, wide in ((1.54, 0.80, 0.25), (1.17, 0.68, 0.205), (0.83, 0.56, 0.165), (0.53, 0.45, 0.13)):
        vertebra(z, long, wide)
    # raised scales over their roots
    for i, a in enumerate((-66, -40, -14, 14, 40, 66)):
        plate(o, foot, r(a), i)
    eye(o, worn)
    tiles = {"lod": (120, 144, ice), "luska": (72, 88, scale), "luska_c": (48, 60, dark_scale), "stal": (32, 48, steel), "oko": (96, 64, pupil), "zagiel": (112, 112, sail)}
    return o, tiles


def slab(o, c, w, h):
    """The scale a spike of the spine grows from: a raised kite on the cape, its middle under the spike."""
    v = [c + q for q in ((-0.62 * w, -0.03, 0.50 * h), (0.62 * w, -0.03, 0.50 * h), (w, -0.07, -0.12 * h), (0, 0.02, -h), (-w, -0.07, -0.12 * h))]
    top = c + (0, 0.07, 0)
    uv = [(0.15, 1), (0.85, 1), (1, 0.45), (0.5, 0), (0, 0.45)]
    for k in range(5):
        j = (k + 1) % 5
        o.face([v[k], v[j], top], "luska", [uv[k], uv[j], (0.5, 0.5)])
        o.face([v[j], v[k], v[k] - (0, 0.09, 0), v[j] - (0, 0.09, 0)], "luska", [(0.3, 0.72), (0.7, 0.72), (0.7, 0.62), (0.3, 0.62)])


def plate(o, foot, a, i):
    """One large scale standing off the mantle: a ridge down its middle, its tip out and down."""
    out, side = np.array([math.sin(a), math.cos(a), 0.0]), np.array([math.cos(a), -math.sin(a), 0.0])
    w = 0.25
    top, low = foot(a, 1.92, 0.08), foot(a, 1.50, 0.05 + 0.03 * (i % 2))
    top[2], low[2] = 1.96, 1.47
    n = np.cross(side, low - top)
    n /= np.linalg.norm(n) * (1 if n.dot(out + (0, 0, 0.5)) > 0 else -1)
    m = top * 0.45 + low * 0.55 + n * 0.06
    v = [top - side * w * 0.7, top + side * w * 0.7, m + side * w, low, m - side * w]
    ridge = m + n * 0.10
    uv = [(0.15, 1), (0.85, 1), (1, 0.45), (0.5, 0), (0, 0.45)]
    for k in range(5):
        j = (k + 1) % 5
        o.face([v[k], v[j], ridge], "luska", [uv[k], uv[j], (0.5, 0.5)])
        q = [v[j], v[k], v[k] - n * 0.05, v[j] - n * 0.05]
        o.face(q, "luska", [(0.3, 0.72), (0.7, 0.72), (0.7, 0.62), (0.3, 0.62)])


def eye(o, worn):
    """The dragon's eye on the breast: an almond under two lids of steel, set in a shield of the same dark hide as the
    cape: a crest of scales standing over it, rows of them under it with their tips down, all lying on the breast."""
    c = np.array(worn.front(0, 1.27, 0.035))
    n = 14
    w, h = 0.255, 0.157

    def ring(kw, kh, y):
        q = []
        for k in range(n):
            t = 2 * math.pi * k / n
            x = math.cos(t)
            q.append(c + (w * kw * x, y, h * kh * math.sin(t) * (1 - 0.35 * abs(x) ** 3)))
        return q
    outer, lid, rim = ring(1.30, 1.42, 0.02), ring(1.18, 1.24, -0.065), ring(0.98, 0.92, -0.045)
    ball = ring(0.55, 0.60, -0.090)
    flat = lambda q: [(0.5 + (v[0] - c[0]) / (2 * w), 0.5 + (v[2] - c[2]) / (2 * h)) for v in q]  # noqa: E731
    for k in range(n):
        j = (k + 1) % n
        o.face([outer[k], outer[j], lid[j], lid[k]], "stal", [(0, 0), (1, 0), (1, 0.5), (0, 0.5)])
        o.face([lid[k], lid[j], rim[j], rim[k]], "stal", [(0, 0.5), (1, 0.5), (1, 1), (0, 1)])
        a, b = flat([rim[k], rim[j]]), flat([ball[k], ball[j]])
        o.face([rim[k], rim[j], ball[j], ball[k]], "oko", [a[0], a[1], b[1], b[0]])
    o.face([*ball], "oko", flat(ball))

    def on_breast(x, z, off):
        q = worn.front(c[0] + x, c[2] + z)
        y = c[1] + 0.035 if q is None else min(max(q[1], c[1] - 0.02), c[1] + 0.16)
        return np.array([c[0] + x, y - off, c[2] + z])

    uv = [(0.2, 1), (0.8, 1), (1, 0.62), (0.86, 0.25), (0.5, 0), (0.14, 0.25), (0, 0.62)]
    wide, long = 0.19, 0.20
    for z, places in ((0.10, (-1.25, 1.25)), (0.15, (-0.62, 0.62)), (0.19, (0,)), (0.11, (-1.5, -0.5, 0.5, 1.5)), (0.01, (-2, -1, 1, 2)), (-0.09, (-1.5, -0.5, 0.5, 1.5)),
                      (-0.19, (-1, 0, 1)), (-0.29, (-0.5, 0.5)), (-0.38, (0,))):
        way = 1 if z > 0.12 or 1.25 in places else -1
        for x in places:
            at = lambda u, v: on_breast((x + (u - 0.5) * 1.08) * wide, z + way * (1 - v) * long, 0.008 + 0.030 * (1 - v))  # noqa: B023,E731
            v, top = [at(*q) for q in uv], at(0.5, 0.55) - (0, 0.022, 0)
            for i in range(7):
                a, b = (i, (i + 1) % 7)[::way]
                o.face([v[a], v[b], top], "luska_c", [uv[a], uv[b], (0.5, 0.55)])
            for i in range(2, 6):  # its thickness
                a, b = (i + 1, i)[::way]
                o.face([v[a], v[b], v[b] + (0, 0.04, 0), v[a] + (0, 0.04, 0)], "luska_c", [(0.3, 0.1), (0.7, 0.1), (0.7, 0.02), (0.3, 0.02)])


def ice(w, h):
    """The mane's ice: five facets side by side, each with its own light; deep at the root, white at the tip and on the edges."""
    u, v, q = grid(w, h)
    side = np.floor(u * 5).astype(int)
    light = np.array([1.05, 1.45, 0.72, 0.62, 0.55])[np.clip(side, 0, 4)]
    n = fbm(q * (7, 5, 1), 1.0, 3, 4)
    t = np.clip(v + 0.16 * (n - 0.5), 0, 1)
    c = L("#0E3C70") * step(0.32, 0.0, t)[..., None] + L("#3C95D2") * (step(0.0, 0.32, t) * step(0.60, 0.32, t))[..., None]
    c = c + L("#B4E3F7") * (step(0.32, 0.60, t) * step(0.88, 0.62, t))[..., None] + L(WHITE) * step(0.62, 0.88, t)[..., None]
    c = c * (light * (0.75 + 0.5 * n))[..., None]
    edge = np.minimum((u * 5) % 1, 1 - (u * 5) % 1)
    c = c + L("#CDEEFF") * (0.55 * step(0.12, 0.02, edge) * step(0.05, 0.4, v))[..., None]
    crack = np.abs(((v * 6 + 1.2 * noise(q * (3, 3, 1), 1.0, 5) + 0.8 * np.sin(side * 2.1)) % 1) - 0.5)
    return c + L(WHITE) * (0.10 * step(0.06, 0.01, crack) * step(0.15, 0.4, v))[..., None]


def scale(w, h, body="#AEB8C0", edge=WHITE, crack=(4, 5)):
    """A cracked scale with a rimed tip."""
    u, v, q = grid(w, h)
    _, e, who = cells(q * (*crack, 1), 1.0, 3)
    n = fbm(q * (6, 6, 1), 1.0, 2, 4)
    c = L(body) * ((0.55 + 0.7 * n) * (0.82 + 0.36 * who) * (0.70 + 0.35 * step(0.45, 0.55, u)))[..., None]
    c = c * (1 - 0.6 * step(0.09, 0.02, e))[..., None]
    c = c * (1 - 0.45 * step(0.75, 1.0, v))[..., None]
    rim = np.maximum(step(0.30, 0.05, v), step(0.07, 0.0, np.minimum(u, 1 - u)))
    return c * (1 - 0.8 * rim)[..., None] + L(edge) * (0.8 * rim)[..., None]


def dark_scale(w, h):
    return scale(w, h, "#46586A", PALE, (1.6, 2))


def steel(w, h):
    _, v, q = grid(w, h)
    c = L("#4C5E70") * (0.45 + 0.9 * fbm(q * (3, 10, 1), 1.0, 7, 4))[..., None]
    return c + L("#BFD6E6") * (0.7 * step(0.12, 0.0, np.abs(v - 0.5)))[..., None]


def pupil(w, h):
    """The dragon's eye: a cold blue iris in rays, a black slit, one glint."""
    u, v, _ = grid(w, h)
    x, y = (u - 0.5) * w / h, v - 0.5
    r, t = np.hypot(x, y), np.arctan2(y, x)
    ray = noise(np.stack([np.cos(t) * 5, np.sin(t) * 5, r * 2], -1), 1.6, 2)
    c = L("#1E7FD8") * step(0.62, 0.20, r)[..., None] + L("#8FEBFF") * (step(0.42, 0.08, r) * (0.5 + 0.9 * ray))[..., None] + L("#06182C") * step(0.42, 0.66, r)[..., None]
    slit = step(0.0, 0.03, np.abs(x) - 0.095 * np.clip(1 - (np.abs(y) / 0.46) ** 2, 0, 1))
    c = c * slit[..., None] + L("#02060C") * (1 - slit)[..., None]
    return np.where((np.hypot(x + 0.17, y - 0.17) < 0.07)[..., None], L("#FFFFFF"), c)


OUTFIT = ("outfit_mage_frostpeak", {
    "look": "nag_smok_mag", "name": "Szept Lodowca", "base": "popielny_arcymag", "off": ["L5_Maska", "L5_Ozdoby"], "paint": paint, "ornament": mane,
    "gloss": {"lod": (0.0, 0.22), "luska": (0.0, 0.6), "luska_c": (0.0, 0.5), "stal": (0.75, 0.42), "oko": (0.0, 0.12)}})
