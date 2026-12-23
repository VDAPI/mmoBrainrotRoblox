"""The painted 512 atlas of the candles (numpy): wax, soot, brass, prayer strips. No bpy."""
import numpy as np

N = 512
BODY = [(0, 0, 170, 208), (170, 0, 171, 208), (341, 0, 171, 208), (0, 208, 170, 208), (170, 208, 170, 208)]
PAPER = [(342 + 57 * k, 210, 55, 146) for k in range(3)]
BRASS = (342, 358, 170, 58)
POOL = [(37 + 74 * k, 416 + 37, 35) for k in range(5)]
DRIP = (372, 418, 96, 92)
WICK = (470, 418, 24, 92)
FIRE = (496, 418, 14, 92)


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def noise(rng, h, w, cy, cx, octaves=4, wrap=True):
    """Value noise 0..1, seamless sideways."""
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        gy, gx = max(2, int(cy) + 1), max(1, int(cx))
        g = rng.random((gy + 1, gx + 1)).astype(np.float32)
        if wrap:
            g[:, -1] = g[:, 0]
        y, x = np.linspace(0, gy - 0.001, h), np.linspace(0, gx - 0.001, w)
        yi, xi = y.astype(int), x.astype(int)
        fy, fx = (y - yi)[:, None], (x - xi)[None]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a, b = g[yi][:, xi], g[yi][:, xi + 1]
        c, d = g[yi + 1][:, xi], g[yi + 1][:, xi + 1]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp *= 0.5
        cy, cx = cy * 2, cx * 2
    return out / tot


def mix(a, b, t):
    t = np.clip(t, 0, 1)
    return a * (1 - t[..., None]) + b * t[..., None]


def step(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


WAX = [rgb("#E6D8B8"), rgb("#D9C59B"), rgb("#E3C88E")]  # cream, old tallow, honey
DEEP = [rgb("#B99F73"), rgb("#A08558"), rgb("#B08A4C")]


def body(rng, c, h, w):
    v = np.linspace(1, 0, h)[:, None] * np.ones((1, w))  # height, 1 = rim
    u = np.linspace(0, 1, w)[None] * np.ones((h, 1))
    base, deep = WAX[c["tone"]], DEEP[c["tone"]]
    img = np.ones((h, w, 3), np.float32) * base
    blotch = noise(rng, h, w, 4, 4, 5)
    img = mix(img, deep, step(0.45, 0.85, blotch) * 0.5)
    img = mix(img, deep, (1 - v) ** 2 * 0.6)
    # light in the wax under the flame
    img = mix(img, rgb("#FFD79A"), step(0.45, 1.0, v) * 0.5)
    img = mix(img, rgb("#FFEFD0"), step(0.86, 1.0, v) * 0.5)
    # layers of dipping and old runs
    runs = noise(rng, h, w, 2, 14, 3)
    img *= (0.88 + 0.24 * runs)[..., None]
    for _ in range(9):
        cx, ln, wd = rng.random(), rng.uniform(0.25, 0.8), rng.uniform(0.012, 0.028)
        d = np.abs((u - cx - 0.012 * np.sin(v * 14 + cx * 9) + 0.5) % 1 - 0.5)
        on = step(1 - ln - 0.02, 1 - ln + 0.02, v)
        bulb = np.exp(-((v - (1 - ln)) / 0.03) ** 2)
        wide = wd * (0.7 + 0.8 * bulb)
        img = mix(img, deep * 0.72, on * step(wide * 2.0, wide, d) * 0.55)
        img = mix(img, base * 1.10 + 0.03, on * step(wide * 1.05, wide * 0.4, d) * 0.8)
    if c["mark"] == "godziny":  # an hour candle: a burnt line for every hour
        for k, z in enumerate((0.14, 0.27, 0.40, 0.53, 0.66)):
            wob = 0.006 * np.sin(u * 12.6 + k)
            img = mix(img, rgb("#5A3A20"), step(0.013, 0.006, np.abs(v - z + wob)) * (0.55 + 0.4 * blotch))
    if c["mark"] == "slonce":  # a sun pressed in with a warm seal, twice, for the front and the back
        for cu in (0.25, 0.75):
            x, y = (u - cu) * w / h * 1.18, v - 0.40
            r, a = np.hypot(x, y), np.arctan2(y, x)
            ray = 0.088 + 0.03 * np.cos(8 * a)
            inside = step(ray, ray - 0.014, r) * step(0.045, 0.055, r) + step(0.036, 0.028, r)
            img = mix(img, rgb("#8A6432"), inside * 0.8)
            img = mix(img, rgb("#FFF0CE"), step(0.012, 0.004, np.abs(r - ray - 0.008)) * 0.5)
    # soot licking down from the molten side, dust at the foot
    side = np.cos((u - c["melt"] / 360) * 2 * np.pi)
    soot = step(0.90, 1.0, v + 0.05 * runs) * (0.25 + 0.6 * np.clip(side, 0, 1))
    img = mix(img, rgb("#4A3524"), soot * 0.55)
    img = mix(img, rgb("#6E5636"), step(0.13, 0.0, v + 0.06 * blotch) * 0.6)
    speck = noise(rng, h, w, 60, 50, 1)
    img = mix(img, rgb("#7B6440"), step(0.93, 0.98, speck) * 0.5)
    return img


def paper(rng, k, h, w):
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    v, u = v / h, u / w
    n = noise(rng, h, w, 7, 4, 4, False)
    img = np.ones((h, w, 3), np.float32) * rgb(("#E9DDBF", "#DFCFA8", "#E4D8BC")[k])
    img = mix(img, rgb("#B99A62"), step(0.5, 0.85, n) * 0.55)
    edge = np.minimum(np.minimum(u, 1 - u) * 0.38, 1 - v)
    img = mix(img, rgb("#7A5A34"), step(0.05, 0.0, edge + 0.02 * n) * 0.7)
    # columns of hand-written prayer: strokes no one can read, an initial and a small sign
    ink = rgb("#33261C")
    row = 0.24
    img = mix(img, rgb("#8C3A1E") * 0.9, step(0.07, 0.05, np.hypot((u - 0.27) * 0.38, v - row - 0.005) * 2) * 0.85)
    while row < 0.86:
        x = 0.42 if row < 0.26 else 0.15
        while x < 0.82:
            ln = rng.uniform(0.06, 0.2)
            wave = row + 0.006 * np.sin(u * 60 + row * 90) + rng.uniform(-.002, .002)
            on = (u > x) & (u < min(0.86, x + ln)) & (np.abs(v - wave) < 0.0075)
            img = mix(img, ink, on * 0.85)
            if rng.random() < 0.5:
                on = (np.abs(u - x - 0.02) < 0.018) & (np.abs(v - row + 0.01) < 0.018)
                img = mix(img, ink, on * 0.8)
            x += ln + 0.05
        row += 0.055
    for z in (0.33, 0.66):  # folds
        img = mix(img, rgb("#8F7448"), step(0.012, 0.0, np.abs(v - z)) * 0.5)
        img = mix(img, rgb("#FFF6DC"), step(0.012, 0.0, np.abs(v - z - 0.014)) * 0.4)
    # the seal of dark wax it hangs from
    r = np.hypot((u - 0.5) * 0.38, v - 0.11)
    seal = step(0.075, 0.068, r + 0.006 * np.sin(6 * np.arctan2(v - 0.11, (u - 0.5) * 0.38)))
    img = mix(img, rgb("#3D4A66"), seal)
    img = mix(img, rgb("#6E7FA3"), seal * step(0.008, 0.003, np.abs(r - 0.045)))
    img = mix(img, rgb("#6E7FA3"), seal * step(0.02, 0.014, r))
    return img, seal


def brass(rng, h, w):
    v = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    u = np.linspace(0, 1, w)[None] * np.ones((h, 1))
    n = noise(rng, h, w, 5, 9, 5)
    img = np.ones((h, w, 3), np.float32) * rgb("#A9803F")
    img = mix(img, rgb("#5E4524"), step(0.42, 0.75, n) * 0.75)
    img = mix(img, rgb("#4F6A55"), step(0.68, 0.85, noise(rng, h, w, 8, 14, 3)) * 0.5)  # verdigris
    img = mix(img, rgb("#4A3520"), step(0.35, 0.0, v) * 0.5)
    img = mix(img, rgb("#E9C67C"), step(0.07, 0.02, np.abs(v - 0.585)) * 0.9)  # the worn lip
    beads = step(0.3, 0.1, np.abs((u * 26) % 1 - 0.5)) * step(0.06, 0.03, np.abs(v - 0.44))
    img = mix(img, rgb("#D9B264"), beads * 0.8)
    wax = step(0.80, 0.9, v + 0.14 * n)  # wax run into the dish
    img = mix(img, WAX[1] * 0.92, wax)
    metal = 1 - wax
    return img, metal, 0.38 + 0.3 * n


def paint(candles, variant, ao):
    rng = np.random.default_rng(7 if variant == "b" else 5)
    img = np.ones((N, N, 3), np.float32) * WAX[0]
    rough, metal = np.full((N, N), 0.46, np.float32), np.zeros((N, N), np.float32)
    for c, (x, y, w, h) in zip(candles, BODY):
        img[y:y + h, x:x + w] = body(rng, c, h, w)
        rough[y:y + h, x:x + w] = 0.40 + 0.2 * noise(rng, h, w, 5, 5, 3)
    for k, (x, y, w, h) in enumerate(PAPER):
        img[y:y + h, x:x + w], seal = paper(rng, k, h, w)
        rough[y:y + h, x:x + w] = 0.92 - 0.5 * seal
    x, y, w, h = BRASS
    img[y:y + h, x:x + w], metal[y:y + h, x:x + w], rough[y:y + h, x:x + w] = brass(rng, h, w)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    for c, (px, py, pr) in zip(candles, POOL):
        r = np.hypot(xx - px, yy - py) / pr
        on = r < 1.06
        n = noise(rng, N, N, 40, 40, 3)
        disc = np.ones((N, N, 3), np.float32) * rgb("#FFE2AC")
        disc = mix(disc, rgb("#F0B45E"), step(0.62, 0.3, r) * 0.8)  # molten, lit through
        disc = mix(disc, WAX[c["tone"]], step(0.68, 0.85, r))
        disc = mix(disc, rgb("#5A3F28"), step(0.26, 0.08, r + 0.12 * n) * 0.85)
        disc = mix(disc, rgb("#4A3524"), step(0.62, 0.8, n) * step(0.5, 0.9, r) * 0.4)
        img[on] = disc[on]
        rough[on & (r < 0.66)] = 0.12
    x, y, w, h = DRIP
    v = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    u = (np.linspace(0, 3, w, endpoint=False)[None] % 1) * np.ones((h, 1))
    d = np.ones((h, w, 3), np.float32) * rgb("#E4D3AC")
    d = mix(d, rgb("#A98D5E"), step(0.2, 0.5, np.abs(u - 0.5)) * 0.8)
    d = mix(d, rgb("#FFF3D8"), step(0.12, 0.03, np.abs(u - 0.42)) * step(0.45, 0.8, v) * 0.8)
    d = mix(d, rgb("#FFDD9F"), step(0.4, 0.0, v) * 0.6)
    d = mix(d, rgb("#A88C5E"), step(0.92, 1.0, v) * 0.6)
    img[y:y + h, x:x + w] = d
    rough[y:y + h, x:x + w] = 0.3
    x, y, w, h = WICK
    v = np.linspace(1, 0, h)[:, None] * np.ones((1, w))
    k = np.ones((h, w, 3), np.float32) * rgb("#1D1713")
    k *= (0.7 + 0.8 * noise(rng, h, w, 14, 5, 3))[..., None]
    k = mix(k, rgb("#D8662A"), step(0.90, 1.0, v))  # the ember at its tip
    k = mix(k, rgb("#6A5238"), step(0.16, 0.0, v) * 0.7)
    img[y:y + h, x:x + w] = k
    rough[y:y + h, x:x + w] = 0.9
    v = np.linspace(1, 0, FIRE[3])[:, None] * np.ones((1, FIRE[2]))
    k = mix(np.ones((FIRE[3], FIRE[2], 3), np.float32) * rgb("#FFF0BC"), rgb("#FFC868"), step(0.12, 0.5, v))
    fire = mix(k, rgb("#FF9A3C"), step(0.55, 1.0, v))
    # the baked shade, warm rather than grey, never black
    s = np.clip(ao, 0, 1)
    for x, y, w, h in PAPER:  # a sheet has no thickness to shade
        s[y:y + h, x:x + w] = 0.55 + 0.45 * np.clip(np.linspace(0, 6, h), 0, 1)[:, None]
    s = s[..., None]
    img = img * (0.5 + 0.5 * s) + (1 - s) * rgb("#3A1E08") * 0.18
    fx, fy, fw, fh = FIRE
    img[fy:fy + fh, fx:fx + fw] = fire
    mr = np.stack([np.ones((N, N)), rough, metal], -1).astype(np.float32)
    return np.clip(img, 0, 1).astype(np.float32), np.clip(mr, 0, 1)
