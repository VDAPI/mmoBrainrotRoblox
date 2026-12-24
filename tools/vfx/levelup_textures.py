"""The textures of the level-up scenes (src/shared/Logic/LevelUpScene.luau, 2026-12-23), drawn for make_textures.py.
A mask (L) is white with its alpha, tinted by the game; the moons and the wolf are RGBA, painted in greys of their own
and tinted over them (Data/VfxTextures `painted`). Pictures are described with x to the right and y up, 1 = a side."""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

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


# Carved signs of our own, as strokes: points, width. None may look like a letter of a real alphabet: some runes (odal,
# sig) are signs of hate and forbidden on Roblox
SIGNS = (
    (  # a lozenge on a stem, horns over it, a bar under it
        (((0, 0.36), (0, 0.17)), 0.07), (((0, 0.17), (0.15, 0), (0, -0.17), (-0.15, 0), (0, 0.17)), 0.065),
        (((0, -0.17), (0, -0.36)), 0.07), (((-0.17, 0.33), (0, 0.24), (0.17, 0.33)), 0.05), (((-0.12, -0.3), (0.12, -0.3)), 0.05),
    ),
    (  # a shell: one line winding inwards, two drops under it
        (tuple((0.21 * (1 - i / 46) * math.sin(i / 36 * 1.55 * TAU + 0.6), 0.1 + 0.21 * (1 - i / 46) * math.cos(i / 36 * 1.55 * TAU + 0.6)) for i in range(37)), 0.055),
        (((-0.08, -0.22), (-0.08, -0.32)), 0.062), (((0.08, -0.22), (0.08, -0.32)), 0.062),
    ),
    (  # three waves, a drop over them, a drop under them
        *((tuple((0.19 * (i / 12 - 1), y + 0.05 * math.sin(i / 24 * TAU)) for i in range(25)), 0.06) for y in (0.17, 0.0, -0.17)),
        (((0, 0.33), (0.002, 0.33)), 0.085), (((0, -0.33), (0.002, -0.33)), 0.085),
    ),
)


def rune_sign(w, h, strokes):
    def body(draw, img, k):
        u = w * k
        for points, width in strokes:
            pts = [((0.5 + x) * u, (0.5 - y) * u) for x, y in points]
            draw.line(pts, fill=255, width=int(width * u), joint="curve")
            for x, y in pts:
                r = width * u / 2
                draw.ellipse((x - r, y - r, x + r, y + r), fill=255)

    sign = supersample(body, w, h)
    halo = blur(sign, w * 0.045).point(lambda v: min(255, int(v * 1.1)))
    return multiply(ImageChops.lighter(sign, halo), edge_window(w, h, 0.03, 0.05))


def draw_rune_sign(key, w, h):
    return rune_sign(w, h, SIGNS[0])


def draw_rune_sign_b(key, w, h):
    return rune_sign(w, h, SIGNS[1])


def draw_rune_sign_c(key, w, h):
    return rune_sign(w, h, SIGNS[2])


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
    # the cheek, the jaw and the closed lips
    (0.165, -0.1), (0.2, -0.075), (0.25, -0.052), (0.32, -0.03), (0.375, -0.008), (0.41, 0.022), (0.418, 0.05), (0.432, 0.066),
]
LIPS = [(0.42, 0.054), (0.385, 0.036), (0.33, 0.03), (0.27, 0.024), (0.22, 0.012), (0.185, -0.008)]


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
        ([(0.41, 0.03), (0.3, 0.02), (0.2, -0.01), (0.12, -0.03), (0.11, -0.12), (0.25, -0.06)], 104),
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
    # what the fur does not cover: the lips, the nose, the eye and its socket, the ear's edge
    # the lips: one dark line, thicker towards its corner, the lower lip's light under it
    for n, ((x0, y0), (x1, y1)) in enumerate(zip(LIPS, LIPS[1:])):
        draw.line([at((x0, y0 - 0.013)), at((x1, y1 - 0.013))], fill=168, width=int(0.008 * W))
        draw.line([at((x0, y0)), at((x1, y1))], fill=22, width=int((0.009 + 0.0016 * n) * W))
        i, j = at((x1, y1))
        r = (0.0045 + 0.0008 * n) * W
        draw.ellipse((i - r, j - r, i + r, j + r), fill=22)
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
    """A tongue of fire in three tones: a bright heart, a middle, a dark sharp edge; two licks at its sides, its foot fading. It stands where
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
            half = wide * (1 - t) ** 0.8 * 1.12 * math.sin(math.pi / 2 * min(1, (t + 0.002) / 0.5)) ** 1.2
            mid = root + bend * math.sin(t * freq) * t ** 0.7 + 0.1 * root * t
            best = max(best, 1 - abs(u - mid) / max(0.004, half))
        if best <= 0:
            return 0.0, 0.0
        f = best + (n(x, y) - 0.5) * 0.22
        alpha = smoothstep(0.02, 0.14, f) * smoothstep(0.15, 0.52, up)  # its lowest third is clear: no round bottom, no flat one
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


# --- v3: one arm of a snowflake, hoarfrost on the ground, a shaft of light, a voice, a wreath ---------------------------
def draw_frost_arm(key, w, h):
    """One arm of a great snowflake, its root at the bottom: a ridge, feathered barbs, a plate at two thirds."""
    rng = rng_for(key)
    pairs = [(0.16, 0.07), (0.24, 0.13), (0.32, 0.2), (0.4, 0.27), (0.49, 0.24), (0.57, 0.28), (0.66, 0.2), (0.74, 0.15), (0.81, 0.1), (0.87, 0.06)]
    pairs = [(at + rng.uniform(-0.008, 0.008), arm) for at, arm in pairs]

    def body(draw, img, k):
        H = h * k

        def place(x, y):
            return w * k / 2 + x * H, H * 0.985 - y * H

        def needle(x0, y0, x1, y1, wide, fill=255):
            dx, dy = x1 - x0, y1 - y0
            n = math.hypot(dx, dy)
            nx, ny = -dy / n * wide / 2, dx / n * wide / 2
            mx, my = x0 + dx * 0.35, y0 + dy * 0.35
            draw.polygon([place(*q) for q in ((x0 + nx * 0.6, y0 + ny * 0.6), (mx + nx, my + ny), (x1, y1), (mx - nx, my - ny),
                                              (x0 - nx * 0.6, y0 - ny * 0.6))], fill=fill)

        # the plate, then the barbs over it, then the ridge
        draw.polygon([place(*q) for q in ((0, 0.3), (0.075, 0.4), (0.055, 0.56), (0, 0.66), (-0.055, 0.56), (-0.075, 0.4))], fill=78)
        for at, arm in pairs:
            for side in (-1, 1):
                x1, y1 = side * arm * math.sin(TAU / 6), at + arm * math.cos(TAU / 6)
                needle(0, at, x1, y1, 0.02, 235)
                if arm > 0.12:
                    for share in (0.3, 0.47, 0.64, 0.8):
                        bx, by = x1 * share, at + (y1 - at) * share
                        size = arm * 0.42 * (1.15 - share)
                        needle(bx, by, bx, by + size * 1.15, 0.011, 195)
                        needle(bx, by, bx + side * size * 1.05, by - size * 0.08, 0.011, 175)
        needle(0, 0.0, 0, 0.965, 0.03)
        # a small crystal by the root and one at the point
        for y, r in ((0.1, 0.034), (0.925, 0.026)):
            draw.polygon([place(*q) for q in ((0, y + r * 1.7), (r, y + r * 0.5), (r, y - r * 0.5), (0, y - r * 1.7), (-r, y - r * 0.5), (-r, y + r * 0.5))], fill=245)

    sharp = supersample(body, w, h)
    halo = blur(sharp, h * 0.012).point(lambda v: int(v * 0.7))
    return multiply(ImageChops.lighter(sharp, halo), edge_window(w, h, 0.012, 0.02))


def draw_rime(key, w, h):
    """Hoarfrost creeping over the ground: feathers of ice from the middle outwards, uneven, thickest halfway."""
    rng = rng_for(key)

    def body(draw, img, k):
        u = w * k

        def stroke(x, y, a, long, wide, fill):
            x1, y1 = x + math.cos(a) * long, y + math.sin(a) * long
            nx, ny = -math.sin(a) * wide / 2, math.cos(a) * wide / 2
            draw.polygon([(x * u - nx * u, y * u - ny * u), (x * u + nx * u, y * u + ny * u), (x1 * u, y1 * u)], fill=fill)
            return x1, y1

        def feather(x, y, a, long, wide, fill):
            """A bent quill with barbs both ways."""
            n = max(4, int(long / 0.017))
            bend = rng.uniform(-0.9, 0.9)
            step = long / n
            for i in range(n):
                t = i / n
                b = a + bend * t
                stroke(x, y, b, step * 1.9, wide * (1 - 0.75 * t), fill)
                for side in (-1, 1):
                    stroke(x, y, b + side * rng.uniform(0.75, 1.05), long * 0.3 * math.sin(math.pi * (0.12 + 0.88 * (1 - t))) ** 0.8 + 0.006,
                           wide * 0.62, int(fill * rng.uniform(0.55, 0.9)))
                x, y = x + math.cos(b) * step, y + math.sin(b) * step

        for ring, (count, start, lo, hi, fill) in enumerate(
            ((14, 0.03, 0.07, 0.12, 120), (26, 0.12, 0.07, 0.13, 165), (34, 0.2, 0.07, 0.15, 215))):
            for i in range(count):
                a = (i + rng.uniform(-0.4, 0.4)) / count * TAU + ring
                r = start + rng.uniform(-0.035, 0.035)
                feather(0.5 + math.cos(a) * r, 0.5 + math.sin(a) * r, a + rng.uniform(-0.8, 0.8), rng.uniform(lo, hi), 0.006, fill)

        # the rim: long strong twigs reaching out of the white
        for i in range(30):
            a = (i + rng.uniform(-0.35, 0.35)) / 30 * TAU
            r = 0.265 + rng.uniform(-0.03, 0.03)
            feather(0.5 + math.cos(a) * r, 0.5 + math.sin(a) * r, a + rng.uniform(-0.45, 0.45), rng.uniform(0.12, 0.215), 0.0105, 255)

    sharp = supersample(body, w, h)
    halo = blur(sharp, w * 0.014).point(lambda v: int(v * 0.62))
    # the ground between them is white too, in patches with an uneven edge
    n = noise_sampler(value_noise(rng, w, h, 9, 4), w, h)
    grain = noise_sampler(value_noise(rng, w, h, 60, 2), w, h)

    def patch(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5) + 0.16 * (n(x, y) - 0.5)
        return 0.5 * (1 - smoothstep(0.26, 0.36, r)) * (0.45 + 0.9 * grain(x, y)) * (0.6 + 0.4 * smoothstep(0.05, 0.25, r))

    white = ImageChops.lighter(ImageChops.lighter(sharp, halo), field(w, h, patch))
    return multiply(white, field(w, h, lambda x, y: 1 - smoothstep(0.455, 0.492, math.hypot(x / w - 0.5, y / h - 0.5))))


def draw_light_shaft(key, w, h):
    """Light falling from above: narrow at the top, wide and soft below, even all the way, both its ends dying away."""

    def fn(x, y):
        t = y / h
        half = 0.13 + 0.29 * t
        s = abs(x / w - 0.5) / half
        across = 0.62 * math.exp(-((s / 0.52) ** 2) * 1.3) + 0.38 * math.exp(-((s / 0.22) ** 2))
        return across * (1 - smoothstep(0.62, 1.04, s)) * smoothstep(0.02, 0.16, t) * (1 - 0.45 * t) * (1 - smoothstep(0.78, 0.96, t))

    return field(w, h, fn)


def draw_voice_arc(key, w, h):
    """One wave of a voice going to the right: an open arc, thick in its middle, its ends running out to nothing."""

    def fn(x, y):
        dx, dy = x / w, y / h - 0.5
        r, a = math.hypot(dx, dy), abs(math.atan2(dy, dx))
        ends = 1 - smoothstep(0.2, 0.6, a)
        off = (r - 0.8) / (0.01 + 0.034 * ends)
        line = math.exp(-(off ** 2)) if off > 0 else math.exp(-((off / 2.4) ** 2))
        return line * ends * (1 - smoothstep(0.88, 0.95, x / w))

    return field(w, h, fn)


def draw_wreath(key, w, h):
    """A wreath lying on the ground: a wound stem, leaves both ways along it, a few small flowers."""
    rng = rng_for(key)
    K = 3
    W = w * K
    grey, alpha = Image.new("L", (W, W), 200), Image.new("L", (W, W), 0)
    g, a_ = ImageDraw.Draw(grey), ImageDraw.Draw(alpha)
    R = 0.36

    def at(r, a):
        return (0.5 + r * math.cos(a)) * W, (0.5 + r * math.sin(a)) * W

    def leaf(x, y, way, long, wide, tone):
        c, s = math.cos(way), math.sin(way)
        edge = lambda k, side: (x + (c * k * long - s * side * wide * math.sin(math.pi * k ** 0.8)) * W,
                                y + (s * k * long + c * side * wide * math.sin(math.pi * k ** 0.8)) * W)
        ks = [i / 14 for i in range(15)]
        one, two_ = [edge(k, 1) for k in ks], [edge(k, -1) for k in ks]
        spine = [edge(k, 0) for k in ks]
        a_.polygon(one + two_[::-1], fill=255)
        g.polygon(one + spine[::-1], fill=tone)
        g.polygon(two_ + spine[::-1], fill=int(tone * 0.72))
        g.line(spine[:-2], fill=min(255, int(tone * 1.25)), width=int(0.0035 * W))

    for phase in (0, math.pi):  # two stems wound round each other
        pts = [at(R + 0.012 * math.sin(9 * t + phase), t) for t in (i / 240 * TAU for i in range(241))]
        a_.line(pts, fill=255, width=int(0.011 * W))
        g.line(pts, fill=120, width=int(0.011 * W))
    n = 40
    for i in range(n):
        t = (i + rng.uniform(-0.2, 0.2)) / n * TAU
        side = 1 if i % 2 else -1
        x, y = at(R + 0.01 * side, t)
        way = t + math.pi / 2 + side * rng.uniform(-1.05, -0.65)
        leaf(x, y, way, rng.uniform(0.085, 0.118), rng.uniform(0.017, 0.023), rng.randint(150, 225))
    for i in range(7):
        t = (i + rng.uniform(-0.15, 0.15)) / 7 * TAU
        x, y = at(R, t)
        for p in range(5):
            b = p / 5 * TAU + t
            q = (x + math.cos(b) * 0.017 * W, y + math.sin(b) * 0.017 * W)
            r = 0.0145 * W
            for d in (a_, g):
                d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=255)
        r = 0.009 * W
        g.ellipse((x - r, y - r, x + r, y + r), fill=130)
    grey, alpha = (m.resize((w, h), Image.Resampling.LANCZOS) for m in (grey, alpha))
    halo = blur(alpha, w * 0.012).point(lambda v: int(v * 0.4))
    grey = Image.composite(grey, Image.new("L", (w, h), 215), alpha)
    alpha = multiply(ImageChops.lighter(alpha, halo), edge_window(w, h, 0.02, 0.02))
    return Image.merge("RGBA", (grey, grey, grey, alpha))


# --- v4: a burnt ring, the northern lights on the ground ----------------------------------------------------------------
def draw_scorch(key, w, h):
    """A ring burnt into the ground: ragged char, embers glowing in its cracks, hottest halfway across."""
    rng = rng_for(key)
    edge = noise_sampler(value_noise(rng, w, h, 11, 4), w, h)
    grain = noise_sampler(value_noise(rng, w, h, 40, 3), w, h)
    heat = noise_sampler(value_noise(rng, w, h, 6, 2), w, h)
    # the char is broken in plates; the cracks run between the nearest two of these
    plates = []
    for ring, (count, at) in enumerate(((13, 0.2), (19, 0.28), (25, 0.36), (30, 0.44))):
        for i in range(count):
            a = (i + rng.uniform(-0.32, 0.32)) / count * TAU + ring * 0.7
            r = at + rng.uniform(-0.022, 0.022)
            plates.append((0.5 + r * math.cos(a), 0.5 + r * math.sin(a)))
    out = Image.new("RGBA", (w, h))
    px = out.load()
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w, (j + 0.5) / h
            r = math.hypot(x - 0.5, y - 0.5)
            if r > 0.49 or r < 0.1:
                px[i, j] = (40, 24, 18, 0)
                continue
            q = r + 0.13 * (edge(i, j) - 0.5)
            char = smoothstep(0.17, 0.25, q) * (1 - smoothstep(0.4, 0.46, q)) * (1 - smoothstep(0.43, 0.468, r))
            one, two_ = 9.0, 9.0
            for cx, cy in plates:
                d = (x - cx) ** 2 + (y - cy) ** 2
                if d < one:
                    one, two_ = d, one
                elif d < two_:
                    two_ = d
            gap = math.sqrt(two_) - math.sqrt(one)
            hot = clamp01(1.5 * heat(i, j) - 0.12) * (1 - smoothstep(0.07, 0.15, abs(q - 0.315)))
            crack = (1 - smoothstep(0.003, 0.012 + 0.008 * hot, gap)) * hot
            glow = (1 - smoothstep(0.0, 0.05, gap)) * hot * 0.55
            v = 0.55 + 0.9 * (grain(i, j) - 0.5) + 0.35 * smoothstep(0.01, 0.05, gap)
            c = [38 * v, 25 * v, 21 * v]
            c = [c[k] + ((214, 66, 18)[k] - c[k]) * glow for k in range(3)]
            c = [c[k] + ((255, 184, 78)[k] - c[k]) * crack for k in range(3)]
            px[i, j] = (*(int(max(0, min(255, k))) for k in c), int(255 * max(0.86 * char, crack * char)))
    return out


def draw_aurora_ground(key, w, h):
    """The northern lights mirrored in the ground: two long folds from side to side, violet on the left to green on the
    right, a bright edge towards the viewer, rays running back from it."""
    rng = rng_for(key)
    waves = [(n, rng.uniform(0, TAU), k) for n, k in ((3, 0.3), (7, 0.26), (13, 0.22), (23, 0.16), (37, 0.1))]
    hues = ((0.0, (0x9A, 0x70, 0xF4)), (0.35, (0x7E, 0xB4, 0xF0)), (0.68, (0x4C, 0xE8, 0xB0)), (1.0, (0x3C, 0xDC, 0x94)))
    folds = ((0.6, 0.055, 0.3, 0.6, 1.0, 0.03, 0.97), (0.43, 0.04, 0.2, 2.6, 0.6, 0.12, 0.86))  # y, sway, deep, phase, strength, ends
    out = Image.new("RGBA", (w, h))
    px = out.load()
    for j in range(h):
        for i in range(w):
            x, y = (i + 0.5) / w, (j + 0.5) / h
            total = 0.0
            for at, sway, deep, phase, strong, a, b in folds:
                if not a < x < b:
                    continue
                ray = clamp01(0.5 + 0.75 * sum(k * math.sin(TAU * n * x + p + phase) for n, p, k in waves))
                off = at + sway * math.sin(TAU * 1.15 * x + phase) + 0.012 * math.sin(TAU * 4 * x + phase) - y  # > 0 behind the edge
                ends = smoothstep(a, a + 0.17, x) * (1 - smoothstep(b - 0.17, b, x))
                body = (1 - smoothstep(0.0, deep * (0.45 + 0.55 * ray), off)) * (0.35 + 0.65 * ray) if off > 0 else 0.0
                line = math.exp(-((off / (0.018 if off > 0 else 0.022)) ** 2)) * (0.6 + 0.4 * ray)
                rise = smoothstep(-0.05, 0.012, off)
                total = max(total, strong * ends * max(0.8 * body * rise, line))
            k = next(n for n in range(1, len(hues)) if x <= hues[n][0])
            (x0, c0), (x1, c1) = hues[k - 1], hues[k]
            u = (x - x0) / (x1 - x0)
            px[i, j] = (*(int(c0[n] + (c1[n] - c0[n]) * u) for n in range(3)), int(255 * clamp01(1.2 * total)))
    alpha = blur(out.getchannel("A"), 2.2)
    out.putalpha(alpha)
    return out


# --- v5: the ring a sword is raised from --------------------------------------------------------------------------------
def draw_oath_ring(key, w, h):
    """A ring cut in the ground: a thin double line with a scale on it, twelve uneven blades of light standing out of it."""
    rng = rng_for(key)
    blades = [(i / 12 * TAU + rng.uniform(-0.07, 0.07), long, wide) for i, (long, wide) in enumerate(
        ((0.17, 0.03), (0.07, 0.018), (0.12, 0.024), (0.15, 0.026), (0.06, 0.018), (0.13, 0.028),
         (0.165, 0.03), (0.08, 0.02), (0.1, 0.022), (0.175, 0.028), (0.065, 0.018), (0.14, 0.026)))]

    def body(draw, img, k):
        u = w * k
        at = lambda r, a: ((0.5 + r * math.sin(a)) * u, (0.5 - r * math.cos(a)) * u)

        def circle(r, wide, fill):
            draw.ellipse((*(u * (0.5 - r - wide / 2),) * 2, *(u * (0.5 + r + wide / 2),) * 2), outline=fill, width=max(1, int(wide * u)))

        circle(0.3, 0.0085, 255)
        circle(0.247, 0.004, 190)
        for i in range(72):  # the scale: every sixth stroke whole
            a = i / 72 * TAU
            whole = i % 6 == 0
            draw.line((at(0.253 if whole else 0.276, a), at(0.296, a)), fill=235 if whole else 150, width=int((0.0055 if whole else 0.003) * u))
        for a, long, wide in blades:
            foot = 0.312
            draw.polygon([at(foot, a), at(foot + long * 0.22, a + wide / 2 / 0.33), at(foot + long, a), at(foot + long * 0.22, a - wide / 2 / 0.33)], fill=250)

    sharp = supersample(body, w, h)
    # the blades fade towards their points, light lies on the ground round the ring
    fade = field(w, h, lambda x, y: 1 - 0.75 * smoothstep(0.36, 0.49, math.hypot(x / w - 0.5, y / h - 0.5)))
    body_ = multiply(sharp, fade)
    # v7: a dark edge under every line, so gold holds on bright grass; the tint makes it bronze
    under = blur(sharp.filter(ImageFilter.MaxFilter(5)), 2.6).point(lambda v: min(255, int(v * 0.85)))
    alpha = multiply(ImageChops.lighter(body_, multiply(under, fade)), edge_window(w, h, 0.012, 0.02))
    out = Image.composite(Image.new("RGB", (w, h), (255, 255, 255)), Image.new("RGB", (w, h), (118, 96, 70)), blur(sharp, 0.6).point(lambda v: min(255, int(v * 1.3))))
    out.putalpha(alpha)
    return out


# --- v7: the snowstorm ----------------------------------------------------------------------------------------------------
SHADE = (0x4C / 255, 0x7C / 255, 0xBA / 255)  # the cold blue snow is edged with: white is lost on bright grass without it


def snow(w, h, fn, shade=SHADE):
    """A picture of snow from fn(x, y) -> (how white 0..1, alpha), drawn at twice its size."""
    parts = [Image.new("L", (2 * w, 2 * h)) for _ in range(4)]
    px = [p.load() for p in parts]
    for j in range(2 * h):
        for i in range(2 * w):
            v, k = fn((i + 0.5) / 2, (j + 0.5) / 2)
            v = clamp01(v)
            for c in range(3):
                px[c][i, j] = int(255 * (shade[c] + (1 - shade[c]) * v))
            px[3][i, j] = int(255 * clamp01(k))
    return Image.merge("RGBA", [p.resize((w, h), Image.Resampling.BOX) for p in parts])


def reader(mask):
    """A mask read at any place, its left and right sides joined."""
    px, (w, h) = mask.load(), mask.size
    return lambda x, y: px[int(x) % w, min(h - 1, max(0, int(y)))] / 255


def draw_snow_wind(key, w, h):
    """A gust full of snow, one tile along U: a bright thread with finer ones winding round it, grains torn off both
    sides, all of it on an uneven blue shade."""
    rng = rng_for(key)
    drift = noise_sampler(value_noise(rng, w, h, 4, 4), w, h)

    def grains(draw, img, k):  # specks and short dashes along the wind, denser by the thread
        for _ in range(230):
            x, y = rng.uniform(0, w), h * (0.5 + rng.gauss(0, 0.17))
            size, long, light = rng.uniform(0.8, 2.1), rng.choice((0, 0, 4, 9)), rng.randint(120, 255)
            for side in (-w, 0, w):
                draw.line(((x + side) * k, y * k, (x + long + side) * k, y * k), fill=light, width=int(size * k))
                draw.ellipse(((x + side - size / 2) * k, (y - size / 2) * k, (x + side + size / 2) * k, (y + size / 2) * k), fill=light)

    grain = reader(blur(supersample(grains, w, h), 0.5))
    threads = [(0.0, 0.05, 1, 0.13, 1.0)]
    threads += [(rng.uniform(-0.42, 0.42), rng.uniform(0.05, 0.12), rng.randint(1, 2), rng.uniform(0.03, 0.075), rng.uniform(0.55, 0.95)) for _ in range(9)]
    phases = [rng.uniform(0, TAU) for _ in threads]

    def fn(x, y):
        u, v = x / w, (y / h - 0.5) * 2
        edge = 1 - smoothstep(0.6, 0.9, abs(v) + 0.22 * (drift(x, y) - 0.5))
        white = 0.0
        for (mid, sway, n, wide, light), p in zip(threads, phases):
            d = (v - mid - sway * math.sin(TAU * n * u + p)) / wide
            torn = 0.65 + 0.35 * math.sin(TAU * n * u + 2 * p) if mid else 1
            white = max(white, light * torn * math.exp(-d * d))
        white = max(white, 0.95 * grain(x, y) * (1 - smoothstep(0.55, 0.82, abs(v))))
        haze = 0.66 * edge * (1 - 0.4 * smoothstep(0.25, 0.8, abs(v)))
        return white ** 0.8, max(white, haze) * edge

    return snow(w, h, fn)


def draw_snow_whirl(key, w, h):
    """Snow swept round over the ground: five uneven arms with a sharp windward side, breaking up outwards into drifting
    streaks; no even edge anywhere."""
    rng = rng_for(key)
    rough = noise_sampler(value_noise(rng, w, h, 5, 4), w, h)
    fine = noise_sampler(value_noise(rng, w, h, 20, 3), w, h)

    def grains(draw, img, k):  # flakes and dashes torn off the arms, blown the way they turn
        for _ in range(620):
            r, a = 0.47 * math.sqrt(rng.uniform(0.06, 1)), rng.uniform(0, TAU)
            x, y = w * (0.5 + r * math.sin(a)), h * (0.5 - r * math.cos(a))
            if rough(x, y) < 0.47 - 0.1 * r:
                continue
            size, long, light = rng.uniform(0.9, 3.0) * rng.uniform(0.6, 1), rng.choice((0, 0, 5, 12)), rng.randint(110, 255)
            c, s = math.cos(a + 0.45), math.sin(a + 0.45)
            draw.line((x * k, y * k, (x + long * c) * k, (y + long * s) * k), fill=light, width=max(1, int(size * k)))
            draw.ellipse(((x - size / 2) * k, (y - size / 2) * k, (x + size / 2) * k, (y + size / 2) * k), fill=light)

    grain = reader(blur(supersample(grains, w, h), 0.5))
    arms = [(i * TAU / 5 + rng.uniform(-0.22, 0.22), rng.uniform(0.38, 0.475), rng.uniform(0.75, 1.0), rng.uniform(0.75, 1.15)) for i in range(5)]

    def fn(x, y):
        dx, dy = x / w - 0.5, 0.5 - y / h
        r = math.hypot(dx, dy) + 1e-6
        a = math.atan2(dx, dy)
        turn = (a - 2.1 * math.log(r / 0.5)) % TAU  # the same all along an arm
        across, along = turn / TAU * w, math.log(r / 0.05) / 2.4 * h
        streak = fine(across * 1.0, along * 0.35)
        big = rough(x, y)
        best, blue = 0.0, 0.0
        for at, reach, light, wide in arms:
            d = (turn - at + math.pi) % TAU - math.pi  # behind the edge: positive
            d += 0.28 * (big - 0.5)
            body = (smoothstep(-0.09, 0.03, d) * math.exp(-max(0, d) / (0.42 * wide)))
            end = 1 - smoothstep(reach * 0.62, reach, r + 0.1 * (big - 0.5))
            broken = smoothstep(0.12, 0.42, r)  # outwards only its streaks are left
            body *= end * (1 - broken * (1 - smoothstep(0.4, 0.62, streak)))
            best = max(best, light * body)
            shade = smoothstep(-0.3, -0.05, d) * math.exp(-max(0, d) / (0.75 * wide)) * end
            blue = max(blue, shade)
        best *= 0.72 + 0.4 * streak
        edge = 1 - smoothstep(0.4, 0.475, r)
        best = max(best, 0.95 * grain(x, y) * edge) * smoothstep(0.03, 0.12, r)
        return clamp01(best) ** 0.7, max(best, 0.6 * blue * smoothstep(0.03, 0.12, r)) * (1 - smoothstep(0.45, 0.48, r))

    return snow(w, h, fn)


def draw_storm_flake(key, w, h):
    """The great snowflake of `frost_star` with its edge in a deep blue, so one picture is enough on any ground."""
    star = draw_frost_star("frostStar", w, h)
    small = star.resize((int(w * 0.94), int(h * 0.94)), Image.Resampling.LANCZOS)
    body = Image.new("L", (w, h), 0)
    body.paste(small, ((w - small.width) // 2, (h - small.height) // 2))
    edge = blur(body.filter(ImageFilter.MaxFilter(9)), 2.2).point(lambda v: min(255, int(v * 1.15)))
    edge = multiply(edge, edge_window(w, h, 0.01, 0.01))
    deep = Image.new("RGB", (w, h), (0x2A, 0x68, 0xAE))
    out = Image.composite(Image.new("RGB", (w, h), (255, 255, 255)), deep, body)
    out.putalpha(ImageChops.lighter(edge, body))
    return out


def draw_snow_streak(key, w, h):
    """A dash of snow driven by the wind: thick at its head, drawn out behind, blue underneath."""
    rng = rng_for(key)
    grain = noise_sampler(value_noise(rng, w, h, 40, 2), w, h)

    def fn(x, y):
        u, v = x / w, (y / h - 0.5) * 2
        long = smoothstep(0.04, 0.6, u) * (1 - smoothstep(0.86, 0.965, u))
        core = math.exp(-((v / (0.05 + 0.2 * long)) ** 2)) * long
        core = max(core, 0.7 * math.exp(-(((v + 0.42) / 0.07) ** 2)) * smoothstep(0.1, 0.4, u) * (1 - smoothstep(0.5, 0.75, u)))
        core = max(core, 0.6 * math.exp(-(((v - 0.45) / 0.06) ** 2)) * smoothstep(0.3, 0.55, u) * (1 - smoothstep(0.65, 0.9, u)))
        core *= 0.75 + 0.5 * grain(x, y)
        halo = 0.5 * long * math.exp(-((v / 0.5) ** 2) * 1.4) * (1 - smoothstep(0.7, 0.92, abs(v)))
        return clamp01(core) ** 0.7, max(core, halo) * (1 - smoothstep(0.8, 0.94, abs(v)))

    return snow(w, h, fn)
