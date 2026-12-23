# The painted textures of the trails with a shape of their own (Data/CosmeticStyles `walk`, 2026-12-23), drawn for
# make_textures.py: snow, spring flowers and shades have colours of their own, so these return RGBA, not a mask.
# A picture on the ground is laid with +U along the run; one that stands has its bottom on the ground and, where it has
# a side, +U away from the runner.
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from vfx_draw import (
    blur,
    canvas,
    clamp01,
    edge_window,
    field,
    lighter,
    multiply,
    noise_sampler,
    rng_for,
    rotate_point,
    smoothstep,
    value_noise,
    wrap_blur,
)

TAU = math.pi * 2
K = 4  # drawn that many times bigger


def rgb(hexa):
    return tuple(int(hexa[i : i + 2], 16) for i in (1, 3, 5))


def spline(points, steps=14, closed=False):
    """A smooth line through the points (Catmull-Rom)."""
    n, out = len(points), []
    for i in range(n if closed else n - 1):
        if closed:
            p = [points[(i + j) % n] for j in (-1, 0, 1, 2)]
        else:
            p = [points[max(0, min(n - 1, i + j))] for j in (-1, 0, 1, 2)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(
                0.5 * (2 * p[1][a] + (p[2][a] - p[0][a]) * t + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * t * t
                       + (3 * p[1][a] - p[0][a] - 3 * p[2][a] + p[3][a]) * t**3)
                for a in (0, 1)))
    if not closed:
        out.append(points[-1])
    return out


class Paint:
    """A picture in the making: shapes in units of its side, x right, y UP from its bottom edge."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = Image.new("RGBA", (w * K, h * K), (255, 255, 255, 0))

    def at(self, p):
        return (p[0] * self.w * K, (1 - p[1]) * self.h * K)

    def mask(self, draw, soft=0.0):
        m = canvas(self.w * K, self.h * K)
        draw(ImageDraw.Draw(m))
        return blur(m, soft * self.w * K)

    def poly(self, points, soft=0.0):
        return self.mask(lambda d: d.polygon([self.at(p) for p in points], fill=255), soft)

    def stroke(self, points, wide, soft=0.0):
        """A line whose half width is wide(t), t = 0..1 along it."""
        n = len(points)

        def draw(d):
            left, right = [], []
            for i, p in enumerate(points):
                a, b = points[max(0, i - 1)], points[min(n - 1, i + 1)]
                dx, dy = b[0] - a[0], b[1] - a[1]
                size = math.hypot(dx, dy) or 1
                half = wide(i / (n - 1))
                left.append((p[0] - dy / size * half, p[1] + dx / size * half))
                right.append((p[0] + dy / size * half, p[1] - dx / size * half))
            d.polygon([self.at(p) for p in left + right[::-1]], fill=255)

        return self.mask(draw, soft)

    def oval(self, x, y, a, b, turn=0.0, soft=0.0):
        pts = []
        for i in range(40):
            dx, dy = rotate_point(a * math.cos(TAU * i / 40), b * math.sin(TAU * i / 40), turn)
            pts.append((x + dx, y + dy))
        return self.poly(pts, soft)

    def put(self, mask, color, much=1.0, inside=None):
        if inside is not None:
            mask = multiply(mask, inside)
        if much < 1:
            mask = mask.point(lambda v: int(v * much))
        layer = Image.new("RGBA", self.img.size, (*rgb(color), 0))
        layer.putalpha(mask)
        self.img = Image.alpha_composite(self.img, layer)

    def done(self, window=None):
        """The picture at its size; `window` = a mask over its alpha. Clear pixels take the picture's own mean colour,
        so nothing white shows at its edges when it is drawn small."""
        small = self.img.resize((self.w, self.h), Image.Resampling.LANCZOS)
        a = multiply(small.getchannel("A"), edge_window(self.w, self.h, 0.02, 0.02))
        if window:
            a = multiply(a, window)
        weight = Image.merge("RGB", (a, a, a))
        lit = ImageChops.multiply(small.convert("RGB"), weight).filter(ImageFilter.GaussianBlur(8))
        cover = a.filter(ImageFilter.GaussianBlur(8))
        lp, cp, sp, ap = lit.load(), cover.load(), small.load(), a.load()
        out = Image.new("RGBA", (self.w, self.h))
        px = out.load()
        for y in range(self.h):
            for x in range(self.w):
                if ap[x, y] > 8:
                    px[x, y] = (*sp[x, y][:3], ap[x, y])
                else:
                    c = max(1, cp[x, y])
                    px[x, y] = (*(min(255, v * 255 // c) for v in lp[x, y]), ap[x, y])
        return out


def ragged(rng, x, y, a, b, rough, n=22):
    """A closed uneven line round x, y."""
    pts = []
    for i in range(n):
        t = TAU * i / n
        r = 1 + rng.uniform(-rough, rough)
        pts.append((x + a * r * math.cos(t), y + b * r * math.sin(t)))
    return spline(pts, 6, True)


def grain(rng, w, h, cells, octaves, along=1, across=1):
    """Noise at u, v (0..1, v down) that tiles along U: `across` times finer over V than along it, so it lies in
    streaks."""
    at = noise_sampler(value_noise(rng, w, h, cells, octaves), w, h)
    return lambda u, v: at(u * w * along, v * h * across)


def mixed(a, b, t):
    t = clamp01(t)
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def painted(w, h, fn):
    """A picture from fn(u, v) -> (alpha 0..1, (r, g, b) 0..255), v down; every pixel has a colour of its own."""
    alpha, tint = [], []
    for y in range(h):
        for x in range(w):
            a, c = fn((x + 0.5) / w, (y + 0.5) / h)
            alpha.append(int(round(255 * clamp01(a))))
            tint.append(tuple(max(0, min(255, int(round(q)))) for q in c))
    rgb_, a_ = Image.new("RGB", (w, h)), canvas(w, h)
    rgb_.putdata(tint)
    a_.putdata(alpha)
    return Image.merge("RGBA", (*rgb_.split(), a_))


def looked(img, w, h, wrap):
    """The mask at u, v (0..1, v down); outside it nothing, along U round again when it `wrap`s."""
    px = img.load()

    def at(u, v):
        x, y = int(u * w // 1), int(v * h // 1)
        if wrap:
            x %= w
        return px[x, y] / 255 if 0 <= x < w and 0 <= y < h else 0.0

    return at


SNOW_LIT, SNOW, SNOW_SHADE, SNOW_DEEP = (rgb(c) for c in ("#FBFDFF", "#DCE7F2", "#8FA5BF", "#5F7895"))


def snow_tone(light):
    """Snow from its deepest shade (0) to where the light falls on it (1)."""
    if light < 0.35:
        return mixed(SNOW_DEEP, SNOW_SHADE, light / 0.35)
    if light < 0.7:
        return mixed(SNOW_SHADE, SNOW, (light - 0.35) / 0.35)
    return mixed(SNOW, SNOW_LIT, (light - 0.7) / 0.3)


# The ground ---------------------------------------------------------------------------------------------------------


def draw_hot_step(key, w, h):
    """The ground struck like a flint: seven uneven cracks run out from under the heel, wide and white-hot by it,
    hairlines that go out before the edge; some of them fork."""
    rng = rng_for(key)
    p = Paint(w, h)
    # turn (0 = along the run), length, half width at the heel, where it forks (0 = nowhere)
    cracks = ((0.10, 0.50, 0.027, 0.45), (0.95, 0.36, 0.019, 0), (1.75, 0.45, 0.024, 0.5), (2.72, 0.50, 0.022, 0.38),
              (3.55, 0.34, 0.025, 0), (4.30, 0.46, 0.020, 0.55), (5.32, 0.40, 0.024, 0.42))
    total = canvas(w * K, h * K)

    def crack(x, y, turn, long, wide):
        nonlocal total
        pts = [(x, y)]
        steps = max(4, int(long / 0.055))
        for i in range(steps):
            bend = turn + (1 if i % 2 else -1) * rng.uniform(0.1, 0.62)
            x, y = x + long / steps * math.cos(bend), y + long / steps * math.sin(bend) * 0.92
            pts.append((x, y))
        total = lighter(total, p.stroke(pts, lambda t: wide * (1 - t) ** 1.25 + 0.0022))
        return pts

    for turn, long, wide, fork in cracks:
        x, y = 0.5 + 0.03 * math.cos(turn), 0.5 + 0.03 * math.sin(turn)
        pts = crack(x, y, turn, long, wide)
        if fork:
            i = int(fork * (len(pts) - 1))
            side = 1 if rng.random() < 0.5 else -1
            crack(*pts[i], turn + side * 0.75, long * 0.45, wide * 0.5)
    total = lighter(total, p.poly(ragged(rng, 0.5, 0.5, 0.05, 0.042, 0.35, 9)))
    out = field(w, h, lambda x, y: 1 - smoothstep(0.16, 0.43, math.hypot(x / w - 0.5, y / h - 0.5)))
    sharp = multiply(total.resize((w, h), Image.Resampling.LANCZOS), out)
    heat = blur(sharp, 5).point(lambda v: min(255, int(v * 0.75)))  # the ground beside a crack glows
    return multiply(lighter(blur(sharp, 0.6), heat), edge_window(w, h, 0.03, 0.03))


def draw_snow_track(key, w, h):
    """The drift a boot broke: snow heaped round the step and torn off by the wind along the run, the print a hollow in
    it: no line round it, only the shade its near wall throws and the light on the far one."""
    rng = rng_for(key)
    height, tone = drift(rng, w, h)
    p = Paint(w, h)
    sole = [(0.45, 0.435), (0.54, 0.405), (0.66, 0.41), (0.745, 0.45), (0.765, 0.515), (0.73, 0.575), (0.64, 0.60),
            (0.54, 0.58), (0.455, 0.56), (0.44, 0.50)]
    heel = [(0.29, 0.445), (0.355, 0.43), (0.405, 0.445), (0.415, 0.50), (0.405, 0.555), (0.355, 0.57), (0.29, 0.555),
            (0.27, 0.50)]
    small = [spline([(0.5 + (x - 0.52) * 0.50, 0.5 + (y - 0.5) * 0.78) for x, y in part], 8, True) for part in (sole, heel)]
    foot = lighter(p.poly(small[0], 0.003), p.poly(small[1], 0.003)).resize((w, h), Image.Resampling.LANCZOS)
    hollow, dip = looked(blur(foot, 1.2), w, h, False), looked(blur(foot, 6), w, h, False)

    body = looked(field(w, h, lambda x, y: height(
        math.hypot((x / w - 0.5) / 0.41, (y / h - 0.5) / 0.38), x / w, y / h)), w, h, False)

    def fn(u, v):
        a = body(u, v)
        light = tone(body, u, v) + 0.6 * (dip(u, v - 0.03) - dip(u, v + 0.03)) * (1 - hollow(u, v))  # heaped round it
        inside = hollow(u, v)
        wall = clamp01(1 - hollow(u, v - 0.045)) + 0.35 * clamp01(1 - hollow(u - 0.02, v - 0.02))
        floor = 0.13 - 0.30 * clamp01(wall) + 0.24 * clamp01(1 - hollow(u, v + 0.03))
        light = light + (floor - light) * inside
        return max(a, inside * 0.96) * (0.99 if a > 0.6 or inside > 0.3 else 1), snow_tone(clamp01(light))

    out = painted(w, h, fn)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0.05, 0.05)))
    return out


def drift(rng, w, h):
    """Settled snow, not flowing water: how high it lies at u, v is rounded and slow; the wind has set shallow ripples
    across it, each with a lit back and a soft shaded lee, and frayed its edge into tongues along the run."""
    lump, wander, tongue = grain(rng, w, h, 5, 3, 1, 1.3), grain(rng, w, h, 3, 2), grain(rng, w, h, 6 if w > h else 4, 4, 1, 2.6)
    dust = grain(rng, w, h, 40, 2)
    count = 5  # ripples along it; whole, so they tile

    def height(r, u, v):  # r = 0 its middle, 1 its rim
        return smoothstep(0, 0.55, 1.08 - r + 0.35 * (lump(u, v) - 0.5) + 1.15 * (tongue(u, v) - 0.45) * smoothstep(0.3, 0.8, r))

    def light(at, u, v):  # `at` = the height, looked up; the light comes over the top edge, a little from behind
        q = (count * u + 2.2 * wander(u, v) + 1.6 * (v - 0.5) ** 2 * 4) % 1.0
        ripple = q / 0.72 if q < 0.72 else (1 - q) / 0.28  # a slow rise, a short drop
        slope = 0.55 * (at(u, v + 0.05) - at(u, v - 0.05)) + 0.30 * (at(u, v + 0.10) - at(u, v - 0.10))
        return 0.66 + slope + 0.17 * (ripple - 0.55) * at(u, v) + 0.60 * (lump(u, v) - 0.5) + 0.12 * (dust(u, v) - 0.5) + 0.35 * (tongue(u, v) - 0.5)

    return height, light


def draw_snow_band(key, w, h):
    """The snow between two steps, tiling along U: one low drift with the wind's ripples across it."""
    height, light = drift(rng_for(key), w, h)
    body = looked(field(w, h, lambda x, y: height(
        abs(y / h - 0.5 - 0.03 * math.sin(TAU * x / w)) / 0.38, x / w, y / h)), w, h, True)
    out = painted(w, h, lambda u, v: (0.97 * body(u, v), snow_tone(clamp01(light(body, u, v)))))
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0, 0.08)))
    return out


GRASS = ("#4F6A38", "#64824A", "#7B9A58", "#94AC68", "#41562F", "#A8A268")  # wet, fresh, last year's


def blade(p, rng, x, y, turn, long, wide, color):
    """A blade of grass with the shade it throws on the earth."""
    bend = rng.uniform(-0.35, 0.35) * long
    tip = (x + long * math.cos(turn), y + long * math.sin(turn))
    mid = ((x + tip[0]) / 2 - bend * math.sin(turn), (y + tip[1]) / 2 + bend * math.cos(turn))
    line = spline([(x, y), mid, tip], 6)
    p.put(p.stroke([(q[0] + 0.004, q[1] - 0.007) for q in line], lambda t: wide * (1 - t) + 0.0008), "#14120D", 0.55)
    p.put(p.stroke(line, lambda t: wide * (1 - t) ** 0.8 + 0.0006), color)


EARTH, EARTH_WET, EARTH_DRY = (rgb(c) for c in ("#2B231B", "#17130F", "#4A3B2B"))
WATER, SKY = rgb("#22343C"), rgb("#A9C6D4")


def draw_melt_patch(key, w, h):
    """The snow thawed under a step: a torn, half melted rim with gaps in it and a blue-grey shade under it, dark wet
    earth, a small still pool with the sky in it, and grass, fresh and last year's, coming up."""
    rng = rng_for(key)
    n, m, f = grain(rng, w, h, 5, 4), grain(rng, w, h, 4, 4), grain(rng, w, h, 14, 3)

    def far(u, v):
        return math.hypot((u - 0.5) / 0.47, (v - 0.5) / 0.44)

    def rim(u, v):
        r = far(u, v)
        a = math.atan2(v - 0.5, u - 0.5)
        inner = 0.56 + 0.30 * (n(u, v) - 0.5) + 0.07 * math.sin(3 * a + 1)
        outer = 0.93 + 0.42 * (m(u, v) - 0.5) + 0.10 * (f(u, v) - 0.5)
        gap = smoothstep(0.22, 0.34, m(v, u) + 0.12 * (f(u, v) - 0.5))  # in places it has melted through
        return smoothstep(inner - 0.03, inner + 0.06, r) * (1 - smoothstep(outer - 0.12, outer + 0.02, r)) * gap

    snow = looked(field(w, h, lambda x, y: rim(x / w, y / h)), w, h, False)

    def fn(u, v):
        r = far(u, v)
        s = snow(u, v)
        bare = (1 - smoothstep(0.60, 0.86, r + 0.35 * (n(u, v) - 0.5))) * 0.97
        ground = mixed(mixed(EARTH_WET, EARTH, n(v, u) * 1.5 - 0.2), EARTH_DRY, 1.5 * (f(u, v) - 0.52))
        # the pool
        d = math.hypot((u - 0.53) / 0.19, (v - 0.53) / 0.13) + 0.8 * (m(u, v) - 0.5)
        pool = 1 - smoothstep(0.86, 0.98, d)
        water = mixed(WATER, SKY, 0.75 * smoothstep(0.35, 0.95, 1 - d + 0.9 * (n(u * 0.9, v) - 0.35)))
        ground = mixed(ground, rgb("#0F0D0B"), 0.7 * (1 - smoothstep(0.98, 1.2, d)))  # its wet edge
        ground = mixed(ground, water, pool)
        # the rim shades the earth on its lit side's far end
        ground = mixed(ground, rgb("#1A2028"), 0.75 * clamp01(snow(u, v - 0.035) - s))
        light = 0.66 + 0.60 * (snow(u, v + 0.03) - snow(u, v - 0.03)) + 0.55 * (f(u, v) - 0.5) + 0.35 * (m(u, v) - 0.5)
        light -= 0.35 * clamp01(1 - snow(u, v + 0.05)) * s  # its lower edge
        return max(bare, s), mixed(ground, snow_tone(clamp01(light)), s)

    p = Paint(w, h)
    p.img = painted(w, h, fn).resize((w * K, h * K), Image.Resampling.BICUBIC)
    for i in range(15):  # tufts, not a wreath
        a = rng.uniform(0, TAU)
        r = rng.uniform(0.17, 0.33)
        cx, cy = 0.5 + r * math.cos(a), 0.5 + 0.9 * r * math.sin(a)
        if math.hypot((cx - 0.53) / 0.2, (0.47 - cy) / 0.14) < 1:
            continue
        lean = rng.uniform(0.9, 2.2)
        for _ in range(rng.randint(5, 9)):
            blade(p, rng, cx + rng.uniform(-0.022, 0.022), cy + rng.uniform(-0.012, 0.012), lean + rng.uniform(-0.85, 0.85),
                  rng.uniform(0.07, 0.14), rng.uniform(0.005, 0.008), rng.choice(GRASS))
    out = p.img.resize((w, h), Image.Resampling.LANCZOS)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0.04, 0.04)))
    return out


def draw_melt_stream(key, w, h):
    """Between two steps, tiling along U: a trickle of melt water winds through wet earth, tufts of grass and what is
    left of the snow at its sides."""
    rng = rng_for(key)
    n, m, f = grain(rng, w, h, 5, 4, 1, 1), grain(rng, w, h, 6, 4, 1, 2), grain(rng, w, h, 22, 3)

    def middle(u):
        return 0.5 + 0.085 * math.sin(TAU * u) + 0.035 * math.sin(TAU * 2 * u + 1.1) + 0.012 * math.sin(TAU * 5 * u)

    def left(u, v):  # the last of the snow, in scraps along the edges
        r = abs(v - middle(u))
        return smoothstep(0.42, 0.54, m(u, v) + 0.10 * (f(u, v) - 0.5)) * smoothstep(0.13, 0.20, r) * (1 - smoothstep(0.27, 0.42, r + 0.25 * (f(u, v) - 0.5)))

    snow = looked(field(w, h, lambda x, y: left(x / w, y / h)), w, h, True)

    def fn(u, v):
        off = v - middle(u)
        r = abs(off) + 0.05 * (n(u, v) - 0.5)
        s = snow(u, v)
        half = 0.048 + 0.03 * n(u, 0.3) + 0.012 * math.sin(TAU * 3 * u)
        bare = 0.92 * (1 - smoothstep(0.13, 0.31, r + 0.22 * (m(u, v) - 0.5)))
        ground = mixed(mixed(EARTH_WET, EARTH, n(u, 1 - v) * 1.5 - 0.2), EARTH_DRY, 1.5 * (f(u, v) - 0.52))
        ground = mixed(rgb("#0F0D0B"), ground, smoothstep(half, half + 0.05, r))
        glint = smoothstep(0.50, 0.72, m(u, 0.5 + off * 1.5))  # the sky in it, drawn out along the flow
        water = mixed(WATER, SKY, 0.22 + 0.62 * glint + 0.15 * (n(u, v) - 0.5) + 0.3 * smoothstep(0, half, off))
        ground = mixed(ground, water, 1 - smoothstep(half - 0.012, half, r))
        ground = mixed(ground, rgb("#1A2028"), 0.7 * clamp01(snow(u, v - 0.04) - s))
        light = 0.66 + 0.6 * (snow(u, v + 0.03) - snow(u, v - 0.03)) + 0.6 * (f(u, v) - 0.5)
        return max(bare, s), mixed(ground, snow_tone(clamp01(light)), s)

    p = Paint(w, h)
    p.img = painted(w, h, fn).resize((w * K, h * K), Image.Resampling.BICUBIC)
    for i in range(14):
        u = (i + rng.uniform(0, 1)) / 14
        side = 1 if i % 2 else -1
        v = 1 - (middle(u) + side * rng.uniform(0.10, 0.21))
        lean, seed = rng.uniform(1.0, 2.1), rng.randrange(1 << 30)
        for shift in (-1, 0, 1):  # over the seam too
            if not -0.2 < u + shift < 1.2:
                continue
            own = random.Random(seed)
            for _ in range(own.randint(4, 6)):
                # the picture is twice as wide as high: a blade keeps its shape
                x, y, turn = u + shift + own.uniform(-0.012, 0.012), v + own.uniform(-0.015, 0.015), lean + own.uniform(-0.8, 0.8)
                blade(p, own, x, y, turn, own.uniform(0.06, 0.13), own.uniform(0.003, 0.005), own.choice(GRASS))
    out = p.img.resize((w, h), Image.Resampling.LANCZOS)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0, 0.05)))
    return out


def draw_mist_pool(key, w, h):
    """A bank of mist seen from over it: it winds into itself in two loose arms, thick in the middle, torn at the rim."""
    rng = rng_for(key)
    n = noise_sampler(value_noise(rng, w, h, 5, 4), w, h)
    m = noise_sampler(value_noise(rng, w, h, 9, 3), w, h)

    def fn(px, py):
        x, y = px / w - 0.5, (py / h - 0.5) * 1.08
        x, y = x + 0.16 * (n(px, py) - 0.5), y + 0.16 * (m(px, py) - 0.5)
        r, a = math.hypot(x, y), math.atan2(y, x)
        arm = 0.5 + 0.5 * math.cos(2 * a - 13 * r + 1.0)
        body = (0.30 + 0.70 * arm**1.5) * (0.6 + 0.8 * (n(py, px) - 0.25))
        return 1.45 * body * (1 - smoothstep(0.12, 0.46, r))

    return multiply(blur(field(w, h, fn), 1.5), edge_window(w, h, 0.05, 0.05))


def draw_mist_river(key, w, h):
    """The mist that flows from one step to the next, tiling along U: long strands that part and join, no edge to it."""
    rng = rng_for(key)
    n, m = grain(rng, w, h, 3, 4, 1, 3), grain(rng, w, h, 4, 3, 1, 1)

    def fn(px, py):
        u, v = px / w, py / h
        v += 0.07 * math.sin(TAU * u + 0.6) + 0.12 * (m(u, v) - 0.5)
        r = abs(v - 0.5) / 0.44
        strand = smoothstep(0.30, 0.85, n(u, v))
        return (0.25 + 0.95 * strand) * (1 - smoothstep(0.05, 1.0, r))

    return multiply(wrap_blur(field(w, h, fn), 2), edge_window(w, h, 0, 0.06))


def draw_spark_shard(key, w, h):
    """A splinter struck off hot stone, +U = the way it flies: broken edges, a pale yellow heart behind its point, amber
    and thin to nothing at its end, a breath of heat round it."""
    def heat(u):  # end .. point
        a, b, c, d = (rgb(q) for q in ("#E8791E", "#FFA62E", "#FFDC72", "#FFFBE6"))
        return mixed(a, b, u / 0.4) if u < 0.4 else mixed(b, c, (u - 0.4) / 0.25) if u < 0.65 else mixed(c, d, (u - 0.65) / 0.15)

    p = Paint(w, h)
    chip = p.poly([(0.965, 0.52), (0.86, 0.70), (0.80, 0.665), (0.66, 0.735), (0.50, 0.62), (0.44, 0.63), (0.05, 0.505),
                   (0.40, 0.42), (0.47, 0.35), (0.60, 0.37), (0.72, 0.27), (0.83, 0.36), (0.90, 0.42)])
    face = p.poly([(0.945, 0.52), (0.80, 0.60), (0.62, 0.62), (0.30, 0.515), (0.62, 0.52), (0.78, 0.46)])
    small = chip.resize((w, h), Image.Resampling.LANCZOS)
    glow = looked(blur(small, 0.045 * w), w, h, False)
    body, lit = looked(small, w, h, False), looked(face.resize((w, h), Image.Resampling.LANCZOS), w, h, False)

    def fn(u, v):
        s = body(u, v)
        c = mixed(mixed(heat(u), rgb("#E8791E"), 0.35), rgb("#FFFDF0"), lit(u, v) * smoothstep(0.25, 0.6, u))
        return max(s * smoothstep(0.02, 0.35, u), 0.45 * glow(u, v)), mixed(rgb("#FF9A2A"), c, s)

    out = painted(w, h, fn)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0.01, 0.10)))
    return out


# Standing -----------------------------------------------------------------------------------------------------------


def draw_snow_crest(key, w, h):
    """A low plume of snow torn off the drift: a broken lip close to the ground, the wind strips it into powder that
    streams off to +U, thinner and more ragged the further it goes."""
    rng = rng_for(key)
    flow, tear, lump = grain(rng, w, h, 5, 4, 1, 2), grain(rng, w, h, 9, 3, 1, 3), grain(rng, w, h, 11, 4)

    def thick(u, up):
        rough = lump(u, up)
        lip = 0.46 * math.exp(-(((u - 0.25) / 0.10) ** 2)) + 0.22 * math.exp(-(((u - 0.42) / 0.22) ** 2)) - 0.02
        mound = smoothstep(-0.06, 0.06, lip + 0.22 * (rough - 0.5) - up)
        s = (u - 0.17) / 0.78
        if s <= 0:
            return mound
        middle = 0.27 + 0.50 * s**0.8 - 0.10 * s * s
        n = (up - middle) / (0.20 + 0.24 * s)
        torn = 1.25 * (flow(u, 0.5 + (up - middle) * 0.9) - 0.42) + 0.8 * (tear(u, 0.5 + (up - middle)) - 0.5)
        plume = 1.35 - n * n - 0.80 * s**1.6 + torn * (0.55 + 0.55 * s)
        return max(mound, smoothstep(0.08, 0.85, plume) * smoothstep(0, 0.10, s) * (1 - smoothstep(0.55, 1.0, s)))

    body = looked(field(w, h, lambda x, y: thick(x / w, 1 - y / h)), w, h, False)

    def fn(u, v):
        a = body(u, v)
        over = 0.5 * body(u - 0.012, v - 0.05) + 0.5 * body(u - 0.02, v - 0.11)  # what lies between it and the light
        light = 1.02 - 0.62 * over + 0.55 * (lump(u, 1 - v) - 0.5) + 0.5 * (tear(u, v) - 0.5) - 0.25 * smoothstep(0.70, 0.98, v)
        # it stands in the drift: no edge at its foot
        foot = 1 - smoothstep(0.84 - 0.12 * abs(u - 0.4), 0.975 - 0.06 * abs(u - 0.4), v + 0.10 * (lump(u, v) - 0.5))
        return a * foot * (0.62 + 0.38 * a), snow_tone(clamp01(light))

    out = painted(w, h, fn)
    p = Paint(w, h)
    p.img = out.resize((w * K, h * K), Image.Resampling.BICUBIC)
    for _ in range(60):  # grains the wind has let go of
        s = rng.random() ** 0.8
        x, y = 0.24 + 0.70 * s, 0.42 + 0.40 * s**0.8 + rng.gauss(0, 0.05 + 0.10 * s)
        r = rng.uniform(0.0014, 0.0038)
        p.put(p.oval(x, y, r * 1.5, r * 2, 0.4), "#F4F9FF" if rng.random() < 0.7 else "#A9BDD3", rng.uniform(0.5, 0.95))
    out = p.img.resize((w, h), Image.Resampling.LANCZOS)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0.03, 0.03)))
    return out


def weathered(img, key, green=0.70):
    """A drawn flower made to stand outdoors: greens `green` as strong as drawn, uneven colour, light from over it and
    shade by the ground, no hard cut-out edge."""
    w, h = img.size
    rng = rng_for(key + "-light")
    n, m = grain(rng, w, h, 6, 4), grain(rng, w, h, 16, 3)
    px, soft = img.load(), blur(img.getchannel("A"), 5).load()
    out = Image.new("RGBA", (w, h))
    to = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            u, v = (x + 0.5) / w, (y + 0.5) / h
            grey = 0.35 * r + 0.5 * g + 0.15 * b
            leafy = clamp01((g - max(r, b)) / 40)
            keep = 1 - (1 - green) * leafy
            c = [grey + (q - grey) * keep for q in (r, g, b)]
            c = [q * (1 - 0.16 * leafy) + e * leafy for q, e in zip(c, (12, 4, 0))]
            light = 1.10 - 0.55 * v * v + 0.30 * (n(u, v) - 0.5) + 0.20 * (m(u, v) - 0.5)
            light *= 0.80 + 0.20 * smoothstep(0.35, 1.0, soft[x, y] / 255) + 0.08  # rounder towards its edges
            base = 1 - smoothstep(0.84, 0.975, v + 0.10 * (n(v, u) - 0.5))  # it goes down into the grass
            to[x, y] = (*(max(0, min(255, int(q * light))) for q in c), int(a * base))
    return out


def leaf(p, x, y, turn, long, wide, dark, light, bend=0.25):
    """A blade from x, y: the half away from the light darker."""
    c, s = math.cos(turn), math.sin(turn)
    mid = (x + long * 0.55 * c - bend * long * 0.3 * s, y + long * 0.55 * s + bend * long * 0.3 * c)
    tip = (x + long * math.cos(turn - bend), y + long * math.sin(turn - bend))
    line = spline([(x, y), mid, tip], 10)
    p.put(p.stroke(line, lambda t: wide * math.sin(math.pi * (0.22 + 0.78 * t)) + 0.001), dark)
    p.put(p.stroke([(q[0] - wide * 0.35, q[1]) for q in line], lambda t: 0.5 * wide * math.sin(math.pi * (0.22 + 0.78 * t))), light)


def draw_spring_drops(key, w, h):
    """Three snowdrops and their blades."""
    p = Paint(w, h)
    for x, turn, long, wide in ((0.40, 2.05, 0.46, 0.030), (0.62, 1.05, 0.44, 0.030), (0.47, 1.80, 0.62, 0.027),
                                (0.55, 1.32, 0.58, 0.028), (0.34, 2.45, 0.30, 0.024), (0.68, 0.68, 0.30, 0.024)):
        leaf(p, x, 0.03, turn, long, wide, "#2F7A3E", "#7ED062", 0.22 if turn > 1.57 else -0.22)
    # root, over the top, where the bell hangs, its size, its turn
    for line, size, tilt in ((((0.49, 0.04), (0.47, 0.45), (0.50, 0.80), (0.58, 0.90), (0.655, 0.84)), 1.0, 0.16),
                             (((0.42, 0.04), (0.33, 0.34), (0.27, 0.60), (0.215, 0.655), (0.17, 0.60)), 0.88, -0.2),
                             (((0.58, 0.04), (0.68, 0.24), (0.74, 0.42), (0.79, 0.47), (0.835, 0.42)), 0.76, 0.2)):
        stem = spline(list(line), 10)
        p.put(p.stroke(stem, lambda t: 0.013 - 0.004 * t), "#2F7A3E")
        p.put(p.stroke([(q[0] - 0.004, q[1]) for q in stem], lambda t: 0.005), "#A6E27C")
        x, y = line[-1]

        def on(dx, dy, x=x, y=y, size=size, tilt=tilt):
            u, v = rotate_point(dx * size, dy * size, tilt)
            return (x + u, y + v)

        def petal(sign, spread, long, wide, color, on=on):
            pts = [on(0, -0.02), on(sign * (spread * 0.55 + wide), -long * 0.45), on(sign * (spread + wide * 0.7), -long * 0.82),
                   on(sign * spread, -long), on(sign * (spread - wide * 0.9), -long * 0.75), on(sign * (spread * 0.2 - wide * 0.5), -long * 0.4)]
            p.put(p.poly(spline(pts, 8, True)), color)

        petal(-1, 0.010, 0.17, 0.045, "#A9C8DC")
        petal(-1, 0.105, 0.225, 0.045, "#E4F1FA")
        petal(1, 0.105, 0.225, 0.045, "#FFFFFF")
        inner = [on(-0.035, -0.05), on(-0.045, -0.13), on(-0.02, -0.165), on(0, -0.145), on(0.02, -0.165), on(0.045, -0.13), on(0.035, -0.05)]
        p.put(p.poly(spline(inner, 6, True)), "#F6FFF0")
        p.put(p.poly(spline([on(-0.032, -0.125), on(0, -0.10), on(0.032, -0.125), on(0.018, -0.152), on(0, -0.13), on(-0.018, -0.152)], 6, True)), "#4FB04A")
        cap = [on(-0.022, 0.0), on(0, 0.022), on(0.022, 0.0), on(0.032, -0.045), on(0, -0.062), on(-0.032, -0.045)]
        p.put(p.poly(spline(cap, 6, True)), "#58A844")
    return weathered(p.done(), key)


def draw_spring_crocus(key, w, h):
    """Three crocuses open to the sun: violet with pale veins, saffron in the cup."""
    p = Paint(w, h)
    for i in range(11):
        a = 1.57 + (i - 5) * 0.21
        leaf(p, 0.5 - (i - 5) * 0.022, 0.03, a, 0.34 + 0.16 * math.cos((i - 5) * 0.5), 0.014, "#2F7A3E", "#8CDA68",
             0.3 if a > 1.57 else -0.3)

    def cup(x, y, size, turn, dark, mid, light):
        def on(dx, dy):
            u, v = rotate_point(dx * size, dy * size, turn)
            return (x + u, y + v)

        def petal(lean, long, wide, color, veins=True):
            tip = (long * math.sin(lean), long * math.cos(lean))
            nx, ny = math.cos(lean), -math.sin(lean)
            pts = [(0, 0), (tip[0] * 0.45 + nx * wide, tip[1] * 0.45 + ny * wide), (tip[0] * 0.8 + nx * wide * 0.8, tip[1] * 0.8 + ny * wide * 0.8),
                   tip, (tip[0] * 0.8 - nx * wide * 0.8, tip[1] * 0.8 - ny * wide * 0.8), (tip[0] * 0.45 - nx * wide, tip[1] * 0.45 - ny * wide)]
            m = p.poly([on(*q) for q in spline(pts, 8, True)])
            p.put(m, color)
            if veins:
                for k in (-0.5, 0, 0.5):
                    line = spline([on(0, 0.01), on(tip[0] * 0.5 + nx * wide * k, tip[1] * 0.5 + ny * wide * k), on(tip[0] * 0.93 + nx * wide * k * 0.4, tip[1] * 0.93 + ny * wide * k * 0.4)], 8)
                    p.put(p.stroke(line, lambda t: 0.0045 * size * math.sin(math.pi * (0.1 + 0.9 * t))), light, 0.9, m)

        stem = spline([(x + (0.5 - x) * 0.55, 0.04), (x + (0.5 - x) * 0.15, y * 0.5), (x, y + 0.01)], 8)
        p.put(p.stroke(stem, lambda t: 0.012), "#8FA97A")
        p.put(p.stroke([(q[0] - 0.004, q[1]) for q in stem], lambda t: 0.004), "#DCE8CC")
        petal(-0.30, 0.30, 0.060, dark, False)
        petal(0.30, 0.30, 0.060, dark, False)
        petal(0, 0.31, 0.062, dark, False)
        for k in (-1, 0, 1):
            p.put(p.stroke([on(0, 0.06), on(0.035 * k, 0.235)], lambda t: 0.011 * size), "#FF9A1E")
            p.put(p.oval(*on(0.037 * k, 0.235), 0.017 * size, 0.024 * size), "#FFD24A")
        petal(-0.62, 0.285, 0.056, mid)
        petal(0.62, 0.285, 0.056, mid)
        petal(-0.16, 0.20, 0.050, light, False)
        petal(0.18, 0.19, 0.050, mid)

    cup(0.24, 0.30, 0.95, 0.30, "#6A3FC0", "#9C6CF0", "#D8C2FF")
    cup(0.77, 0.25, 0.85, -0.32, "#B8C4E8", "#F4F0FF", "#C9B2FF")
    cup(0.50, 0.50, 1.28, 0.0, "#6A3FC0", "#A578F8", "#E0CCFF")
    return weathered(p.done(), key)


def draw_mist_shade(key, w, h):
    """A shade risen out of the mist: a deep hood with two pale eyes, a long hand held out after the runner (+U), the
    shroud torn into wisps below. Its rim is bright, its middle thin."""
    rng = rng_for(key)
    p = Paint(w, h)
    outline = [(0.47, 0.965), (0.56, 0.925), (0.605, 0.83), (0.60, 0.735), (0.69, 0.665), (0.73, 0.52), (0.695, 0.36), (0.655, 0.20),
               (0.62, 0.05), (0.565, 0.17), (0.525, 0.03), (0.47, 0.19), (0.40, 0.04), (0.365, 0.21), (0.27, 0.10), (0.30, 0.30),
               (0.265, 0.48), (0.29, 0.64), (0.375, 0.735), (0.35, 0.83), (0.385, 0.92)]
    arm = [(0.62, 0.66), (0.74, 0.665), (0.845, 0.71), (0.885, 0.70), (0.83, 0.615), (0.79, 0.53), (0.765, 0.44), (0.72, 0.52), (0.65, 0.54)]
    cloth = lighter(p.poly(spline(outline, 10, True), 0.004), p.poly(spline(arm, 8, True), 0.004))
    small = blur(cloth, 0.05 * w * K)
    # thin in the middle, thick at its rim
    rim = ImageChops.subtract(cloth, small.point(lambda v: min(255, max(0, int((v - 118) * 2.1)))))
    p.put(blur(cloth, 0.02 * w * K), "#6F64BE", 0.5)
    p.put(cloth, "#352E62", 0.86)
    p.put(rim, "#CFC7F4", 0.85, cloth)
    folds = (((0.42, 0.72), (0.36, 0.50), (0.385, 0.26)), ((0.50, 0.70), (0.47, 0.46), (0.475, 0.24)), ((0.58, 0.70), (0.62, 0.48), (0.60, 0.24)),
             ((0.46, 0.60), (0.425, 0.42), (0.43, 0.30)), ((0.64, 0.63), (0.75, 0.61), (0.84, 0.68)))
    for line in folds:
        p.put(p.stroke(spline(list(line), 10), lambda t: 0.013 * math.sin(math.pi * (0.1 + 0.9 * t)) + 0.001, 0.006), "#9A8EDC", 0.55, cloth)
        p.put(p.stroke(spline([(x + 0.024, y) for x, y in line], 10), lambda t: 0.014 * math.sin(math.pi * (0.1 + 0.9 * t)) + 0.001, 0.004), "#17113F", 0.8, cloth)
    # the hand: four long fingers
    for dx, dy, long in ((0.0, 0.012, 0.085), (0.006, -0.004, 0.10), (0.004, -0.022, 0.09), (-0.012, -0.042, 0.06)):
        x, y = 0.868 + dx, 0.700 + dy
        p.put(p.stroke(spline([(x, y), (x + long * 0.6, y + 0.018), (x + long, y - 0.02)], 8), lambda t: 0.0085 * (1 - t) + 0.002), "#B5A4EC")
    # the hollow of the hood
    face = spline([(0.485, 0.905), (0.545, 0.875), (0.562, 0.80), (0.535, 0.725), (0.485, 0.70), (0.435, 0.73), (0.412, 0.80), (0.43, 0.87)], 8, True)
    p.put(p.poly(face, 0.004), "#140C34", 1.0)
    for side in (-1, 1):
        p.put(p.oval(0.492 + side * 0.032, 0.807, 0.024, 0.02, 0, 0.012), "#9C8CFF", 0.9)
        p.put(p.oval(0.492 + side * 0.032, 0.807, 0.0135, 0.007, side * 0.45), "#FFFFFF")
    n = noise_sampler(value_noise(rng, w, h, 7, 3), w, h)
    fade = field(w, h, lambda x, y: (1 - smoothstep(0.55, 0.97, y / h + 0.30 * (n(x, y) - 0.5)))
                 * (1 - 0.75 * smoothstep(0.34, 0.6, y / h) * smoothstep(0.42, 0.68, n(y, x))))
    return p.done(fade)


def draw_night_veil(key, w, h):
    """The low veil of the night aurora, tiling along U: soft at its hem, so the line of the constellation stays thin;
    close-set rays that all end at one waving edge."""
    rng = rng_for(key)
    waves = [(f, rng.uniform(0.5, 1) / f**0.3, rng.uniform(0, TAU)) for f in (3, 5, 9, 13, 19, 29)]
    ray = [clamp01(0.5 + 0.95 * sum(a * math.cos(TAU * f * (x + 0.5) / w + q) for f, a, q in waves) / sum(a for _, a, _ in waves)) for x in range(w)]
    edge = [0.25 + 0.085 * math.sin(TAU * 2 * (x + 0.5) / w) + 0.045 * math.sin(TAU * 5 * (x + 0.5) / w + 1) for x in range(w)]
    mask, tint = canvas(w, h), Image.new("RGB", (w, h))
    a, c = mask.load(), tint.load()
    for y in range(h):
        v = (y + 0.5) / h
        for x in range(w):
            up = clamp01((0.9 - v) / (0.9 - edge[x]))  # 0 at the hem, 1 at the waving edge
            top = smoothstep(edge[x] - 0.10, edge[x] + 0.07, v)
            body = (0.42 + 0.58 * ray[x]) * (0.92 - 0.42 * up)
            crest = 0.2 * math.exp(-(((v - edge[x] - 0.03) / 0.035) ** 2))
            a[x, y] = int(round(255 * clamp01((body + crest) * top * (1 - smoothstep(0.60, 0.93, v)))))
            t = smoothstep(0.0, 0.85, up)
            c[x, y] = tuple(int(round(255 * (1 + (q - 1) * t))) for q in (0.62, 0.55, 1.0))
    return Image.merge("RGBA", (*tint.split(), multiply(mask, edge_window(w, h, 0, 0.03))))
