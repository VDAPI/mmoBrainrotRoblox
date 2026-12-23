"""The painted 512 atlas of the Silver Crescent (numpy): colour, height (for the normal map), metal, roughness. No bpy.

The crescent lies in three rows of the atlas: along a row = along the arc, across it = from the outer edge (0) to the
inner one (1). The front and the back share them.
"""
import numpy as np

N = 512
ROWS, ROW_H = 3, 108
BELLS = (0, 330, 300, 118)  # x, y, w, h: around the bell, from its crown to its lip
WIRE = (304, 330, 100, 118)
PLATE = (408, 330, 104, 118)


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


def noise(rng, h, w, cy, cx, octaves=4):
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((int(cy) + 2, int(cx) + 2)).astype(np.float32)
        y, x = np.linspace(0, int(cy) + 0.999, h), np.linspace(0, int(cx) + 0.999, w)
        yi, xi = y.astype(int), x.astype(int)
        fy, fx = (y - yi)[:, None], (x - xi)[None]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        out += amp * ((g[yi][:, xi] * (1 - fx) + g[yi][:, xi + 1] * fx) * (1 - fy)
                      + (g[yi + 1][:, xi] * (1 - fx) + g[yi + 1][:, xi + 1] * fx) * fy)
        tot, amp, cy, cx = tot + amp, amp * 0.5, cy * 2, cx * 2
    return out / tot


def hammer(rng, h, w, count, r):
    """Overlapping round dents, 0 (deep) .. 1 (between them)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.full((h, w), 9.0, np.float32)
    for cy, cx, k in zip(rng.uniform(0, h, count), rng.uniform(0, w, count), rng.uniform(0.7, 1.3, count)):
        d = np.minimum(d, np.hypot(y - cy, x - cx) / (r * k))
    return np.clip(d, 0, 1) ** 2


SILVER, BRIGHT, SHADE, NIELLO, WARM = (rgb(h) for h in ("#B9BEC6", "#E4E6E9", "#6A6D75", "#1F1F24", "#A08F78"))
BRASS, BRASS_HI, BRASS_LO = rgb("#C49A54"), rgb("#F6DDA6"), rgb("#6A5230")


def star(x, y, r, n=4, turn=0.0):
    a, d = np.arctan2(y, x) + turn, np.hypot(x, y)
    k = np.abs((a * n / (2 * np.pi)) % 1 - 0.5) * 2  # 1 on a ray, 0 between
    return step(1.12, 0.88, d / (r * (0.24 + 0.76 * k ** 3.2)))


def moon(rng, length, width, cut, broken, cuts=None, dark=None):
    """The whole strip, unrolled: `length` px along the arc, ROW_H across. width(u) = its real width in studs, so the
    engraving keeps its shape towards the horns. Returns colour, height, roughness, metal."""
    h, L = ROW_H, length
    v = ((np.arange(h) + 0.5) / h)[:, None] * np.ones((1, L), np.float32)
    u = ((np.arange(L) + 0.5) / L)[None] * np.ones((h, 1), np.float32)
    w = np.array([max(0.03, width(q)) for q in (np.arange(L) + 0.5) / L])[None] * np.ones((h, 1))
    px = cut  # studs per pixel along
    s = v * w  # studs from the outer edge
    big, fine = noise(rng, h, L, 3, 26, 4), noise(rng, h, L, 14, 120, 3)
    dents = hammer(rng, h, L, 900, 13)
    col = np.ones((h, L, 3), np.float32) * SILVER
    col = mix(col, SHADE, step(0.42, 0.70, big) * 0.85)
    col = mix(col, BRIGHT, step(0.46, 0.28, big) * 0.35)
    col *= (0.86 + 0.2 * dents)[..., None]
    height = dents * 0.5 + 0.25 * fine
    # the inner third falls away to a knife edge: ground bright, nicked
    knife = step(0.80, 0.90, v)
    col = mix(col, BRIGHT, knife * 0.4)
    height = height * (1 - 0.8 * knife)
    # a band of black niello along the lit limb, with a row of beads left in silver
    band = step(0.425, 0.44, v) * step(0.56, 0.545, v)
    col, height = mix(col, NIELLO, band * 0.94), height - band * 0.5
    pitch = 0.105
    along = (u - 0.5) * L * px
    q = np.abs((along / pitch) % 1 - 0.5) * pitch
    bead = step(0.034, 0.024, np.hypot(q, (v - 0.4925) * w)) * step(0.2, 0.3, w)
    col, height = mix(col, BRIGHT, bead), height + bead * 0.9
    # engraved stars and their lines on the face, cut in and blackened
    k = 0
    pts = []
    for at in np.arange(-0.43, 0.44, 0.0655):
        k += 1
        wm = width(at + 0.5)
        if wm < 0.2:
            continue
        r = min(0.165, wm * 0.25) * (1.0 if k % 2 else 0.66)
        vc = 0.685 + (0.045 if k % 2 else -0.045)
        pts.append((at, vc, r, k))
    ink = np.zeros((h, L), np.float32)
    for (a0, v0, r0, _), (a1, v1, r1, _) in zip(pts, pts[1:]):
        t = np.clip((u - 0.5 - a0) / (a1 - a0), 0, 1)
        d = np.abs(v - (v0 + (v1 - v0) * t)) * w
        gap = (along - a0 * L * px > r0 * 0.95) & (a1 * L * px - along > r1 * 0.95)
        ink = np.maximum(ink, step(0.012, 0.005, d) * gap * 0.8)
    for a0, v0, r, k in pts:
        x, y = along - a0 * L * px, (v - v0) * w
        ink = np.maximum(ink, star(x, y, r, 4 if k % 2 else 6, 0 if k % 2 else np.pi / 6))
    col, height = mix(col, NIELLO, ink * 0.9), height - ink * 0.8
    # tarnish: black in the dents by the band and the rim, brown where the silver is oldest
    soil = step(0.60, 0.44, v) * step(0.40, 0.7, big) * (1 - band)
    col = mix(col, NIELLO, np.clip(soil, 0, 1) * 0.45)
    col = mix(col, WARM, step(0.62, 0.82, noise(rng, h, L, 3, 40, 4)) * 0.55 * (1 - band))
    if dark is not None:  # tarnished round the place of the flash, for it to be seen
        col = mix(col, SHADE * 0.8, np.exp(-((u - dark) / 0.05) ** 2) * step(0.40, 0.5, v) * step(1.02, 0.7, v) * (0.35 + 0.4 * big))
    # the outer rim: a raised roll, worn bright on its top
    rim = step(0.17, 0.15, v)
    top = np.exp(-((v - 0.115) / 0.035) ** 2) * (0.55 + 0.45 * step(0.35, 0.6, fine))
    col = mix(col, SHADE * 0.62, rim * 0.85)
    col, height = mix(col, BRIGHT, top * rim * 0.95), height + rim * 0.6
    # the channel the light lies in
    ch = step(0.155, 0.175, v) * step(0.425, 0.405, v)
    col = mix(col, NIELLO * 1.4, ch * 0.9)
    # scratches: long, a few deep ones across the face, bright lip beside a black line
    for i in range(70):
        x0, y0 = rng.uniform(0, L), rng.uniform(0.44 * h, h)
        a, ln = rng.normal(0.42, 0.2) * (1 if rng.random() < 0.8 else -1.4), rng.uniform(18, 75) * (1.8 if i < 14 else 1)
        x1, y1 = x0 + ln * np.cos(a), y0 + ln * np.sin(a) * 0.8
        lo, hi = int(max(0, min(x0, x1) - 4)), int(min(L, max(x0, x1) + 4))
        if hi - lo < 6:
            continue
        yy, xx = np.mgrid[0:h, lo:hi].astype(np.float32)
        t = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        off = (yy - y0 - t * (y1 - y0)) * np.cos(a) - (xx - x0 - t * (x1 - x0)) * np.sin(a)
        far = np.hypot(yy - y0 - t * (y1 - y0), xx - x0 - t * (x1 - x0))
        wide = (1.9 if i < 14 else 0.8) * (1 - 0.7 * np.abs(2 * t - 1))
        line = step(wide + 0.8, wide * 0.4, far)
        lip = step(wide + 0.8, wide * 0.4, np.abs(off - wide - 0.8) + np.maximum(0, far - np.abs(off))) * 0.8
        part = col[:, lo:hi]
        col[:, lo:hi] = mix(mix(part, BRIGHT * 1.02, lip), NIELLO * 1.6, line * (0.85 if i < 14 else 0.55))
        height[:, lo:hi] -= line * (0.9 if i < 14 else 0.4)
    for at, (slant, v0, v1) in (cuts or {}).items():  # the deep ones that cross the lit limb too, thin at their ends
        x = ((u - at - slant * (v - 0.283)) * L + 1.3 * np.sin(v * 23 + at * 60)) / np.hypot(1, slant * L / h)
        thin = step(v0 - 0.02, v0 + 0.2, v) * step(v1, v1 - 0.4, v)
        line = step(2.6, 0.9, np.abs(x) + 2.2 * (1 - thin)) * (thin > 0)
        lip = step(1.8, 0.4, np.abs(x - 3.2)) * thin
        col = mix(mix(col, BRIGHT, lip * 0.8), NIELLO * 0.8, line)
        height -= line * 1.1
    if broken is not None:  # the horn broke here once
        z = v * h + 5 * np.sin(v * 17) + 3 * np.sin(v * 41)
        d = np.abs((u - broken) * L - (z - h / 2) * 0.35)
        crack = step(3.4, 1.6, d)
        col = mix(mix(col, WARM * 0.8, step(16, 3, d) * 0.6), NIELLO * 0.6, crack)
        height -= crack * 1.2
    # the ends of the horns are too thin for a pattern: plain worn silver, only their outer edge dark
    end = step(0.30, 0.16, w) * np.maximum(step(0.86, 0.92, u), step(0.14, 0.08, u))
    plainly = mix(mix(np.ones((h, L, 3), np.float32) * SILVER, SHADE, step(0.5, 0.8, big) * 0.4), SHADE * 0.8, step(0.12, 0.04, v))
    col, height = mix(col, plainly, end), height * (1 - end) + 0.4 * end
    band, ink, ch = band * (1 - end), ink * (1 - end), ch * (1 - end)
    rough = 0.55 + 0.3 * step(0.45, 0.75, big) + 0.25 * np.maximum(band, ink) - 0.12 * knife
    metal = 0.4 * (1 - 0.85 * np.maximum(band, np.maximum(ink, ch)))
    return np.clip(col, 0, 1), height, rough, metal


def bell(rng, h, w):
    v = ((np.arange(h) + 0.5) / h)[:, None] * np.ones((1, w), np.float32)
    u = ((np.arange(w) + 0.5) / w)[None] * np.ones((h, 1), np.float32)
    big, d = noise(rng, h, w, 5, 8), hammer(rng, h, w, 160, 11)
    col = np.ones((h, w, 3), np.float32) * BRASS
    col = mix(col, BRASS_LO, step(0.45, 0.8, big) * 0.7)
    col *= (0.82 + 0.3 * d)[..., None]
    col = mix(col, rgb("#5C7466"), step(0.7, 0.85, noise(rng, h, w, 8, 14, 3)) * 0.45)
    for z, wd in ((0.30, 0.02), (0.37, 0.012), (0.80, 0.02)):
        col = mix(col, BRASS_LO * 0.6, step(wd, wd * 0.4, np.abs(v - z)))
        col = mix(col, BRASS_HI, step(wd * 0.9, wd * 0.3, np.abs(v - z - wd * 1.6)) * 0.8)
    for k in range(6):  # small crescents round the waist
        x, y = ((u - (k + 0.5) / 6) * w) / 15, (v - 0.585) * h / 15
        sick = step(1.05, 0.9, np.hypot(x, y)) * step(0.72, 0.86, np.hypot(x - 0.1, y + 0.42))
        col = mix(col, BRASS_LO * 0.5, sick * 0.9)
    col = mix(col, BRASS_HI, step(0.9, 0.98, v) * 0.85)
    col = mix(col, BRASS_LO, step(0.16, 0.0, v) * 0.6)
    return np.clip(col, 0, 1), d * 0.5, 0.42 + 0.25 * big, np.full((h, w), 0.55)


def flat(rng, h, w, base, dark, light):
    big, fine = noise(rng, h, w, 5, 5), noise(rng, h, w, 20, 20, 2)
    col = np.ones((h, w, 3), np.float32) * base
    col = mix(col, dark, step(0.42, 0.75, big) * 0.7)
    col = mix(col, light, step(0.58, 0.72, fine) * 0.5)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    col = mix(col, light, step(9, 4, e) * 0.7)
    return np.clip(col, 0, 1), fine * 0.6, 0.45 + 0.25 * big, np.full((h, w), 0.5)


def paint(arc, width, broken=None, cuts=None, dark=None, seed=11):
    """arc = the strip's length in studs. Returns colour, normal, metal, rough: N x N."""
    rng = np.random.default_rng(seed)
    col = np.ones((N, N, 3), np.float32) * SHADE
    hgt, rough, metal = (np.full((N, N), k, np.float32) for k in (0.3, 0.5, 0.5))
    scale = np.zeros((N, N, 2), np.float32) + 1

    def put(x, y, part):
        c, h, r, m = part
        s = np.s_[y:y + c.shape[0], x:x + c.shape[1]]
        col[s], hgt[s], rough[s], metal[s] = c, h, r, m

    L = ROWS * (N - 8)
    c, h, r, m = moon(rng, L, width, arc / L, broken, cuts, dark)
    for k in range(ROWS):
        i = np.clip(np.arange(-4, N - 4) + k * (N - 8), 0, L - 1)
        put(0, k * (ROW_H + 2), (c[:, i], h[:, i], r[:, i], m[:, i]))
    put(BELLS[0], BELLS[1], bell(rng, BELLS[3], BELLS[2]))
    put(WIRE[0], WIRE[1], flat(rng, WIRE[3], WIRE[2], rgb("#5D626E"), NIELLO, SILVER))
    put(PLATE[0], PLATE[1], flat(rng, PLATE[3], PLATE[2], BRASS, BRASS_LO, BRASS_HI))
    for cx in (0.2, 0.8):  # the plate's rivets
        x, y, w, h = PLATE
        yy, xx = np.mgrid[y:y + h, x:x + w].astype(np.float32)
        d = np.hypot((xx - x - cx * w) * 1.4, yy - y - h / 2) / 15
        s = np.s_[y:y + h, x:x + w]
        lit = step(1, 0.2, np.hypot((xx - x - cx * w) * 1.4 + 3, yy - y - h / 2 + 4) / 13)
        col[s] = mix(mix(col[s], BRASS_LO * 0.5, step(1.35, 1.0, d)), mix(np.ones((h, w, 3), np.float32) * BRASS, BRASS_HI, lit), step(1.0, 0.88, d))
        hgt[s] += 4 * np.sqrt(np.clip(1 - d * d, 0, 1))
    gy, gx = np.gradient(hgt)
    nx, ny, nz = -gx * 2.2, gy * 2.2, np.ones_like(gx)
    k = 1 / np.sqrt(nx * nx + ny * ny + nz)
    normal = np.stack((nx * k, ny * k, nz * k), -1) * 0.5 + 0.5
    return col, normal, np.clip(metal, 0, 1), np.clip(rough, 0.2, 0.95)


def row_uv(u, v):
    """Atlas pixel of the strip's point (u along 0..1, v across 0..1), for the row `k` chosen by the caller."""
    x = u * ROWS * (N - 8)
    return lambda k: (x - k * (N - 8) + 4, k * (ROW_H + 2) + 0.5 + v * (ROW_H - 1))
