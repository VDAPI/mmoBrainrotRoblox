"""The textures of the level-up scenes (src/shared/Logic/LevelUpScene.luau, 2026-12-23), drawn for make_textures.py.
A mask (L) is white with its alpha, tinted by the game; the moons and the wolf are RGBA, painted in greys of their own
and tinted over them (Data/VfxTextures `painted`). Pictures are described with x to the right and y up, 1 = a side."""
import math

from PIL import Image, ImageChops, ImageDraw

from vfx_draw import (
    blur,
    clamp01,
    edge_window,
    field,
    multiply,
    noise_sampler,
    rng_for,
    smoothstep,
    supersample,
    value_noise,
)

TAU = math.pi * 2


def draw_band_soft(key, w, h):
    """An even ribbon of light: a bright thread in a soft halo, the same all along U."""

    def fn(x, y):
        v = abs(y / h - 0.5) * 2
        return max(0.95 * (1 - smoothstep(0.08, 0.26, v)), 0.6 * math.exp(-((v / 0.42) ** 2) * 1.6)) * (1 - smoothstep(0.7, 0.94, v))

    return field(w, h, fn)


def draw_aurora(key, w, h):
    """A curtain of the northern lights, one tile: a bright lower edge, uneven rays standing on it and dying upwards."""
    rng = rng_for(key)
    waves = [(rng.randint(2, 4), rng.uniform(0, TAU), 0.5), (rng.randint(5, 8), rng.uniform(0, TAU), 0.32),
             (rng.randint(11, 16), rng.uniform(0, TAU), 0.24), (rng.randint(24, 34), rng.uniform(0, TAU), 0.14)]
    hem = [(1, rng.uniform(0, TAU), 0.03), (3, rng.uniform(0, TAU), 0.018)]

    def fn(x, y):
        u, v = x / w, 1 - y / h  # v = 0 at the bottom
        ray = 0.5 + sum(a * math.sin(TAU * n * u + p) for n, p, a in waves) * 0.62
        ray = clamp01(ray)
        low = 0.15 + sum(a * math.sin(TAU * n * u + p) for n, p, a in hem)
        if v < low - 0.07:
            return 0.0
        rise = smoothstep(low - 0.07, low + 0.035, v)
        s = clamp01((v - low) / (0.86 - low))
        tall = 0.42 + 0.58 * ray
        body = (1 - smoothstep(0.1, 1.0, s / tall)) * (0.42 + 0.58 * ray)
        edge = 0.9 * math.exp(-(((v - low - 0.02) / 0.055) ** 2)) * (0.65 + 0.35 * ray)
        return clamp01(max(edge, 0.92 * body)) * rise

    return field(w, h, fn)


def draw_rune_sign(key, w, h):
    """A carved sign of our own (no real alphabet's letter): a lozenge on a stem, horns over it, a bar under it."""

    def body(draw, img, k):
        u = w * k

        def line(points, width):
            pts = [((0.5 + x) * u, (0.5 - y) * u) for x, y in points]
            draw.line(pts, fill=255, width=int(width * u), joint="curve")
            for x, y in pts:
                r = width * u / 2
                draw.ellipse((x - r, y - r, x + r, y + r), fill=255)

        line([(0, 0.36), (0, 0.17)], 0.07)
        line([(0, 0.17), (0.15, 0), (0, -0.17), (-0.15, 0), (0, 0.17)], 0.065)
        line([(0, -0.17), (0, -0.36)], 0.07)
        line([(-0.17, 0.33), (0, 0.24), (0.17, 0.33)], 0.05)
        line([(-0.12, -0.3), (0.12, -0.3)], 0.05)

    sign = supersample(body, w, h)
    halo = blur(sign, w * 0.045).point(lambda v: min(255, int(v * 1.1)))
    return multiply(ImageChops.lighter(sign, halo), edge_window(w, h, 0.03, 0.05))


def draw_frost_star(key, w, h):
    """A great snowflake of hoarfrost: six feathered arms on a plate of ice, finer than `snowflake`."""
    rng = rng_for(key)
    pairs = [(0.12, 0.1), (0.18, 0.15), (0.245, 0.165), (0.31, 0.12), (0.365, 0.075), (0.405, 0.04)]
    pairs = [(at + rng.uniform(-0.006, 0.006), arm) for at, arm in pairs]

    def body(draw, img, k):
        u = w * k
        c = u / 2

        def place(x, y, a):
            return c + (x * math.cos(a) + y * math.sin(a)) * u, c + (x * math.sin(a) - y * math.cos(a)) * u

        def needle(x0, y0, x1, y1, wide, a, fill=255):
            """A tapering splinter from (x0, y0) to a point."""
            dx, dy = x1 - x0, y1 - y0
            n = math.hypot(dx, dy)
            nx, ny = -dy / n * wide / 2, dx / n * wide / 2
            mx, my = x0 + dx * 0.35, y0 + dy * 0.35
            draw.polygon([place(*p, a) for p in ((x0 + nx * 0.6, y0 + ny * 0.6), (mx + nx, my + ny), (x1, y1), (mx - nx, my - ny),
                                                 (x0 - nx * 0.6, y0 - ny * 0.6))], fill=fill)

        for i in range(6):
            a = i / 6 * TAU
            needle(0, 0.02, 0, 0.462, 0.034, a)
            for at, arm in pairs:
                for side in (-1, 1):
                    x1, y1 = side * arm * math.sin(TAU / 6), at + arm * math.cos(TAU / 6)
                    needle(0, at, x1, y1, 0.02, a, 240)
                    if arm > 0.11:  # its own barbs
                        for share in (0.45, 0.7):
                            bx, by = x1 * share, at + (y1 - at) * share
                            needle(bx, by, bx, by + arm * 0.36, 0.013, a, 215)
                            needle(bx, by, bx + side * arm * 0.33, by - arm * 0.02, 0.012, a, 200)
        for r, fill in ((0.105, 235), (0.088, 95), (0.055, 245), (0.036, 130)):
            draw.polygon([place(r * math.sin(i / 6 * TAU), r * math.cos(i / 6 * TAU), 0) for i in range(6)], fill=fill)

    sharp = supersample(body, w, h)
    halo = blur(sharp, w * 0.012).point(lambda v: int(v * 0.75))
    return multiply(ImageChops.lighter(sharp, halo), edge_window(w, h, 0.02, 0.03))


# --- the moon ---------------------------------------------------------------------------------------------------------
DISC = 0.4  # the radius of the moon's disc


def moon(key, w, h, phase):
    """The same moon in one of its phases: -1 nothing lit .. 0 half .. 1 full, lit from the right. The night side stays
    faintly there."""
    rng = rng_for("moon")  # one face under every phase
    rough = noise_sampler(value_noise(rng, w, h, 5, 4), w, h)
    fine = noise_sampler(value_noise(rng, w, h, 22, 3), w, h)
    craters = []
    for _ in range(17):
        a, d = rng.uniform(0, TAU), math.sqrt(rng.uniform(0, 1)) * 0.36
        craters.append((d * math.cos(a), d * math.sin(a), rng.choice((0.012, 0.018, 0.024, 0.034, 0.052)), rng.uniform(0.5, 1)))
    dark = 0.0 if phase < 0 else 0.2
    out = Image.new("RGBA", (w, h))
    px = out.load()
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w - 0.5, 0.5 - (j + 0.5) / h
            r = math.hypot(x, y)
            q = r / DISC
            face = 1 - smoothstep(DISC - 0.006, DISC + 0.004, r)
            glow = 0.5 * (1 - smoothstep(DISC - 0.01, 0.485, r)) ** 1.8
            if r < DISC - 0.01:
                glow = 0.0
            lit = 1.0
            if phase < 1:
                edge = -phase * math.sqrt(max(0, 1 - min(1, y / DISC) ** 2)) * DISC
                lit = smoothstep(edge - 0.035, edge + 0.05, x)
                if x > 0:  # the glow only by the lit rim
                    glow *= smoothstep(0.1, 0.6, x / r)
                else:
                    glow *= 0.0 if phase < 0 else 0.12
            shade = 0.9
            if q < 1.02:
                sea = smoothstep(0.42, 0.72, rough(i, j))
                shade = 0.98 - 0.26 * sea + 0.1 * (fine(i, j) - 0.5)
                for cx, cy, size, deep in craters:
                    dx, dy = x - cx, y - cy
                    d = math.hypot(dx, dy) / size
                    if d < 1.35:
                        rim = math.exp(-(((d - 1) / 0.16) ** 2))
                        side = (dx + dy) / (abs(dx) + abs(dy) + 1e-6)
                        shade += deep * (0.12 * rim * (0.4 - 0.9 * side) - 0.09 * (1 - smoothstep(0.5, 0.95, d)))
                shade *= 0.8 + 0.2 * math.sqrt(max(0, 1 - q * q * 0.96))
                shade += 0.12 * smoothstep(0.93, 0.995, q)
            alpha = max(face * (dark + (1 - dark) * lit), glow)
            v = int(255 * clamp01(shade if q < 1.02 else 0.92))
            px[i, j] = (v, v, min(255, v + 4), int(255 * alpha))
    return out


def draw_moon_crescent(key, w, h):
    return moon(key, w, h, -0.42)


def draw_moon_half(key, w, h):
    return moon(key, w, h, 0.12)


def draw_moon_full(key, w, h):
    return moon(key, w, h, 1)


# --- the wolf ---------------------------------------------------------------------------------------------------------
# The head looks to the right, its muzzle level, the ears laid back. The lines of LevelUpScene.WOLF run over it.
OUTLINE = [
    (0.438, 0.1), (0.43, 0.13), (0.4, 0.146), (0.34, 0.152), (0.27, 0.165), (0.215, 0.188), (0.175, 0.222), (0.13, 0.252),
    (0.075, 0.272), (0.02, 0.28),
    (0.0, 0.335), (-0.035, 0.405), (-0.075, 0.44), (-0.085, 0.38), (-0.09, 0.325),  # the far ear, then the near one
    (-0.12, 0.38), (-0.2, 0.455), (-0.212, 0.38), (-0.205, 0.3), (-0.228, 0.255),
    # the back of the head, the mane in a few long tufts
    (-0.262, 0.225), (-0.29, 0.175), (-0.345, 0.14), (-0.332, 0.09), (-0.37, 0.03), (-0.43, -0.02), (-0.4, -0.06),
    (-0.415, -0.13), (-0.465, -0.19), (-0.43, -0.225), (-0.428, -0.3), (-0.462, -0.37), (-0.4, -0.38), (-0.37, -0.46),
    (-0.3, -0.42), (-0.24, -0.472), (-0.18, -0.42), (-0.1, -0.47), (-0.04, -0.42), (0.03, -0.45), (0.06, -0.39),
    (0.125, -0.38), (0.115, -0.31), (0.155, -0.265), (0.125, -0.21), (0.148, -0.165), (0.118, -0.12),
    # the cheek and the jaw
    (0.165, -0.1), (0.2, -0.078), (0.25, -0.07), (0.32, -0.058), (0.375, -0.034), (0.392, -0.008), (0.375, 0.008),
    (0.3, -0.002), (0.23, 0.006), (0.175, 0.03), (0.24, 0.045), (0.32, 0.047), (0.4, 0.05), (0.432, 0.066),
]
MOUTH = [(0.385, -0.004), (0.3, -0.008), (0.23, 0.0), (0.165, 0.03), (0.24, 0.05), (0.32, 0.052), (0.4, 0.055)]


def draw_wolf_howl(key, w, h):
    rng = rng_for(key)
    K = 3
    W, H = w * K, h * K

    def at(p):
        return (0.5 + p[0]) * W, (0.5 - p[1]) * H

    def poly(img, pts, fill):
        ImageDraw.Draw(img).polygon([at(p) for p in pts], fill=fill)

    shape = Image.new("L", (W, H), 0)
    poly(shape, OUTLINE, 255)
    tone = Image.new("L", (W, H), 118)
    # big planes: the brow and the bridge catch the light, the cheek and the throat are in shade
    for pts, v in (
        ([(0.44, 0.1), (0.4, 0.15), (0.27, 0.17), (0.17, 0.23), (0.05, 0.28), (-0.06, 0.25), (0.05, 0.2), (0.18, 0.14), (0.34, 0.11)], 214),
        ([(0.35, 0.108), (0.18, 0.13), (0.1, 0.07), (0.17, 0.035), (0.3, 0.05), (0.41, 0.055)], 140),
        ([(0.13, 0.08), (0.05, 0.1), (-0.07, 0.05), (-0.05, -0.09), (0.08, -0.1), (0.18, 0.02)], 186),
        ([(0.39, 0.0), (0.23, 0.0), (0.12, -0.02), (0.11, -0.12), (0.25, -0.07)], 88),
        ([(0.11, -0.12), (-0.04, -0.13), (-0.08, -0.3), (0.04, -0.46), (0.16, -0.34), (0.14, -0.2)], 176),
        ([(-0.22, 0.27), (-0.1, 0.23), (-0.2, 0.05), (-0.3, -0.12), (-0.42, -0.02), (-0.32, 0.16)], 92),
    ):
        poly(tone, pts, v)
    tone = blur(tone, 9 * K)
    for pts, v in (
        ([(0.02, 0.28), (0.0, 0.335), (-0.075, 0.44), (-0.09, 0.32), (-0.05, 0.27)], 84),
        ([(-0.02, 0.262), (-0.12, 0.38), (-0.2, 0.455), (-0.21, 0.36), (-0.2, 0.26), (-0.11, 0.2)], 178),
        ([(-0.09, 0.285), (-0.135, 0.36), (-0.185, 0.41), (-0.185, 0.32), (-0.15, 0.255)], 60),
    ):
        poly(tone, pts, v)
    tone = blur(tone, 1.5 * K)
    draw = ImageDraw.Draw(tone)

    def flow(x, y):
        """Which way the fur lies: back along the head, then down the neck."""
        down = clamp01((0.14 - y) / 0.34)
        back = clamp01((0.2 - x) / 0.35)
        a = math.pi + 0.15 + (1.15 + 0.35 * back) * down + 0.35 * (x < -0.15) * (1 - down)
        return a

    # the coat: tapering strokes, light over dark, long in the mane and short on the face
    for pass_, (count, light) in enumerate(((4200, -1), (4600, 1), (1300, 2))):
        for _ in range(count):
            x, y = rng.uniform(-0.46, 0.4), rng.uniform(-0.47, 0.42)
            if (x > 0.15 and y > -0.09 and rng.random() < 0.8) or (y > 0.27 and x > -0.21):
                continue
            face = smoothstep(-0.12, 0.12, x) * smoothstep(-0.12, 0.02, y)
            n = (0.082 - 0.055 * face) * rng.uniform(0.6, 1.25)
            wide = (0.0036 - 0.0016 * face) * rng.uniform(0.6, 1.3)
            a = flow(x, y) + rng.uniform(-0.28, 0.28)
            dx, dy = math.cos(a), math.sin(a)
            bend = rng.uniform(-0.25, 0.25) * n
            i, j = at((x, y))
            if not (0 <= i < W and 0 <= j < H):
                continue
            base = tone.getpixel((int(i), int(j)))
            v = base + (-46 if light < 0 else 32 if light == 1 else 74) * rng.uniform(0.5, 1)
            p = [(x - dy * wide, y + dx * wide), (x + dx * n * 0.5 - dy * bend, y + dy * n * 0.5 + dx * bend), (x + dx * n, y + dy * n),
                 (x + dy * wide, y - dx * wide)]
            draw.polygon([at(q) for q in p], fill=int(max(20, min(250, v))))
    # what the fur does not cover: the mouth, the nose, the eye and its socket, the ear's edge
    poly(tone, MOUTH, 26)
    for x, y, d in ((0.375, 0.054, 0.03), (0.33, 0.052, 0.016), (0.295, 0.051, 0.014), (0.26, 0.05, 0.014)):  # the upper teeth
        poly(tone, [(x - 0.009, y + 0.004), (x + 0.009, y + 0.004), (x + 0.002, y - d)], 245)
    poly(tone, [(0.345, -0.008), (0.361, -0.006), (0.356, 0.022)], 238)
    poly(tone, [(0.438, 0.1), (0.43, 0.131), (0.398, 0.134), (0.395, 0.1), (0.415, 0.078), (0.434, 0.08)], 30)
    poly(tone, [(0.152, 0.165), (0.1, 0.182), (0.045, 0.16), (0.055, 0.122), (0.11, 0.112), (0.15, 0.13)], 46)
    poly(tone, [(0.138, 0.152), (0.1, 0.16), (0.066, 0.136), (0.1, 0.124)], 255)
    poly(tone, [(0.185, 0.2), (0.11, 0.21), (0.035, 0.186), (0.1, 0.186)], 240)
    tone = blur(tone, 0.6 * K)
    # a rim of light along the whole outline, brighter above
    inner = blur(shape, 3.2 * K)
    rim = ImageChops.multiply(shape, inner.point(lambda v: 255 - max(0, min(255, int((v - 128) * 2.6)))))
    slope = Image.new("L", (1, H))
    slope.putdata([int(255 * (0.95 - 0.55 * j / H)) for j in range(H)])
    tone = ImageChops.screen(tone, ImageChops.multiply(rim, slope.resize((W, H))))
    # a spirit: it thins out towards the chest, a soft light round it
    thin = noise_sampler(value_noise(rng, w, h, 9, 3), w, h)
    veil = field(w, h, lambda x, y: 0.96 * (1 - 0.95 * smoothstep(0.6, 0.97, y / h + 0.22 * (thin(x, y) - 0.5) + 0.1 * (0.5 - x / w))))
    small = shape.resize((w, h), Image.Resampling.LANCZOS)
    body = multiply(small, veil)
    halo = multiply(blur(small, w * 0.02).point(lambda v: int(v * 0.5)), veil)
    alpha = multiply(ImageChops.lighter(body, halo), edge_window(w, h, 0.02, 0.03))
    grey = tone.resize((w, h), Image.Resampling.LANCZOS)
    # outside the shape the halo is light, not the coat's dark
    grey = Image.composite(grey, Image.new("L", (w, h), 215), small.point(lambda v: min(255, v * 2)))
    return Image.merge("RGBA", (grey, grey, grey.point(lambda v: min(255, int(v * 1.06 + 6))), alpha))


# --- fire, the eclipse's crown and the flower (v2) ----------------------------------------------------------------------
def draw_fire_tongue(key, w, h):
    """A tongue of fire in three tones: a bright heart, a middle, a dark sharp edge; two licks at its sides. It stands where
    `flame` does in its picture, so the one can stand in for the other."""
    rng = rng_for(key)
    n = noise_sampler(value_noise(rng, w, h, 5, 3), w, h)
    # where it is rooted, how high, how wide, which way it bends
    tongues = [(0.0, 0.90, 0.25, 0.055, 7.0), (-0.06, 0.6, 0.2, -0.075, 5.0), (0.07, 0.47, 0.2, 0.06, 5.5)]

    def fn(x, y):
        u, up = x / w - 0.5, (0.945 - y / h)
        best = -1.0
        for root, tall, wide, bend, freq in tongues:
            t = up / tall
            if not 0 < t < 1:
                continue
            half = wide * (1 - t) ** 0.8 * 1.12 * math.sin(math.pi / 2 * min(1, (t + 0.002) / 0.24)) ** 0.6
            mid = root + bend * math.sin(t * freq) * t ** 0.7 + 0.1 * root * t
            best = max(best, 1 - abs(u - mid) / max(0.004, half))
        if best <= 0:
            return 0.0, 0.0
        f = best + (n(x, y) - 0.5) * 0.22
        alpha = smoothstep(0.02, 0.14, f)
        low = 1 - clamp01(up / 0.75)
        v = 0.5 + 0.24 * smoothstep(0.24, 0.32, f) + 0.26 * smoothstep(0.62 - 0.14 * low, 0.74 - 0.14 * low, f)
        return v, alpha

    return two(w, h, fn)


def two(w, h, fn):
    """A grey picture from fn(x, y) -> (value, alpha), drawn at twice its size."""
    grey, alpha = Image.new("L", (2 * w, 2 * h)), Image.new("L", (2 * w, 2 * h))
    a, b = grey.load(), alpha.load()
    for j in range(2 * h):
        for i in range(2 * w):
            v, k = fn((i + 0.5) / 2, (j + 0.5) / 2)
            a[i, j], b[i, j] = int(255 * clamp01(v)), int(255 * clamp01(k))
    grey, alpha = (m.resize((w, h), Image.Resampling.BOX) for m in (grey, alpha))
    # the colour runs on under the clear edge, so no dark seam shows when the picture is drawn small
    solid = alpha.point(lambda v: 255 if v > 8 else 0)
    spread = blur(Image.composite(grey, Image.new("L", (w, h), 140), solid), 2)
    grey = Image.composite(grey, spread, solid)
    return Image.merge("RGBA", (grey, grey, grey, alpha))


def draw_corona(key, w, h):
    """The fire round an eclipsed moon: an uneven crown bent one way, three long tongues in it, its middle empty."""
    rng = rng_for(key)
    waves = [(n, rng.uniform(0, TAU), rng.uniform(0.7, 1)) for n in (3, 5, 8, 13, 21)]
    fine = [(n, rng.uniform(0, TAU)) for n in (34, 47, 61)]
    long = [(0.5, 0.235, 0.3), (2.45, 0.27, 0.27), (4.35, 0.19, 0.24)]  # where, how far out, how wide

    def fn(x, y):
        dx, dy = x / w - 0.5, 0.5 - y / h
        r = math.hypot(dx, dy)
        base = 0.178
        if r < base - 0.03 or r > 0.485:
            return 0.0, 0.0
        out = max(0, r - base)
        a = math.atan2(dx, dy) + 3.0 * out  # bent as it goes out
        reach = 0.045 + 0.03 * sum(k * math.sin(n * a + p) for n, p, k in waves) / 2 * 1.6
        reach = max(0.018, reach)
        for at, far, wide in long:
            d = abs((a - at + math.pi) % TAU - math.pi) / wide
            if d < 1:
                reach = max(reach, 0.04 + far * (1 - d) ** 1.6)
        q = out / reach
        thread = sum(math.sin(n * a + p) for n, p in fine) / 3
        alpha = (1 - smoothstep(0.72, 1.0, q)) * smoothstep(base - 0.03, base - 0.01, r)
        v = 1.0 - 0.42 * smoothstep(0.1, 0.95, q) + 0.1 * thread * smoothstep(0.1, 0.5, q)
        return v, alpha

    return two(w, h, fn)


def draw_flower_petal(key, w, h):
    """A pointed petal in its own colours: a burnt orange foot, a pale gold point, veins, a thin bright rim. Its foot is at
    the bottom."""
    _ = rng_for(key)
    foot, tip, vein = (0xC8, 0x64, 0x1E), (0xFF, 0xD9, 0x8A), (0x8E, 0x3A, 0x10)

    def half(t):
        return 0.44 * math.sin(math.pi * clamp01(t) ** 0.86) ** 0.82 * (1 - 0.35 * smoothstep(0.62, 1.0, t))

    W, H = 2 * w, 2 * h
    out = Image.new("RGBA", (W, H))
    px = out.load()
    for j in range(H):
        t = (0.965 - (j + 0.5) / H) / 0.93
        wide = half(t) if 0 < t < 1 else 0
        for i in range(W):
            x = (i + 0.5) / W - 0.5 - 0.012 * math.sin(3 * t)
            s = x / wide if wide > 1e-4 else 9
            shown = 1 - smoothstep(0.95, 1.0, abs(s)) if wide > 1e-4 else 0
            c = [foot[k] + (tip[k] - foot[k]) * smoothstep(0.02, 0.92, t) for k in range(3)]
            # veins run from the foot to the point, side by side; the middle one is the strongest
            dark = 0.75 * math.exp(-((s / 0.05) ** 2)) * (1 - smoothstep(0.75, 0.95, t))
            for at, k in ((0.3, 0.45), (0.56, 0.4), (0.78, 0.3)):
                dark = max(dark, k * math.exp(-(((abs(s) - at) / 0.035) ** 2)) * smoothstep(0.05, 0.25, t) * (1 - smoothstep(0.6, 0.9, t)))
            shade = 1 - 0.2 * smoothstep(0.55, 0.92, abs(s)) + 0.06 * (1 - abs(min(1, abs(s) - 0.18)))
            rim = smoothstep(0.88, 0.96, abs(s)) * smoothstep(0.2, 0.5, t)
            c = [(c[k] + (vein[k] - c[k]) * dark) * shade for k in range(3)]
            c = [c[k] + ((0xFF, 0xF0, 0xC8)[k] - c[k]) * 0.75 * rim for k in range(3)]
            px[i, j] = (*(int(max(0, min(255, v))) for v in c), int(255 * shown))
    # shrunk with its colour weighed by alpha
    a = out.getchannel("A")
    solid = a.point(lambda v: 255 if v > 0 else 0)
    under = Image.new("RGB", (W, H), tip)
    under.paste(out.convert("RGB"), (0, 0), solid)
    rgb = under.resize((w, h), Image.Resampling.BOX)
    return Image.merge("RGBA", (*rgb.split(), a.resize((w, h), Image.Resampling.BOX)))
