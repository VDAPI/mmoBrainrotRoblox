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


SNOW_LIT, SNOW, SNOW_SHADE, SNOW_DEEP = (rgb(c) for c in ("#F6FAFF", "#D3E0EE", "#8FA9C8", "#4E6688"))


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


def snowy(out):
    """Clear pixels are snow too: a black one would show as a dark rim once the picture is filtered."""
    out.putdata([(*SNOW_LIT, a) if a < 6 else (r, g, b, a) for r, g, b, a in out.getdata()])
    return out


# The Blizzard: a trail seen at 35 studs is a sixth of these pictures' size, so all in them is coarse and soft: a hard edge or
# a thin line would make it paper or water there.
POWDER_DARK, POWDER_COLD, POWDER, POWDER_LIT = (rgb(c) for c in ("#647A9C", "#93A8C6", "#D2DEEC", "#FCFDFF"))
POWDER_SHADE = rgb("#4E668E")  # what it throws on the ground: on snow it shows by that


def powder_tone(light):
    """Blown powder from its steel-blue side away from the light (0) to the white one (1)."""
    if light < 0.3:
        return mixed(POWDER_DARK, POWDER_COLD, light / 0.3)
    if light < 0.6:
        return mixed(POWDER_COLD, POWDER, (light - 0.3) / 0.3)
    return mixed(POWDER, POWDER_LIT, (light - 0.6) / 0.3)


def over_shade(much, light, shade):
    """Powder `much` seen over its own shade on the ground."""
    a = much + shade * (1 - much)
    return a, mixed(powder_tone(clamp01(light)), POWDER_SHADE, shade * (1 - much) / max(a, 1e-4))


def draw_snow_band(key, w, h):
    """Powder the wind drives low over the ground, tiling along U: torn half clear patches with the ground between them, swept
    back from the middle as they go out."""
    rng = rng_for("d7")  # a pattern without gaps right across it
    lump, wisp = grain(rng, w, h, 4, 3), grain(rng, w, h, 12, 3)
    streak, hair = grain(rng, w, h, 6, 4, 1, 2), grain(rng, w, h, 10, 4, 1, 2.6)
    gap, sand = grain(rng, w, h, 3, 2), grain(rng, w, h, 48, 3, 1, 2)

    def at(u, v):
        q = v - 0.075 * math.sin(TAU * u + 0.6) - 0.035 * math.sin(TAU * u * 2 + 1) - 0.05 * (wisp(u, 0.3) - 0.5)
        out = abs(q - 0.5)
        near = 1 - (out / 0.40) ** 1.3
        back = u + 0.55 * out
        k = 0.6 * streak(back, q) + 0.4 * lump(u, q)
        fine = 0.6 * hair(back, q) + 0.4 * wisp(back, q)
        dust = sand(back, v) - 0.5
        torn = 0.9 * dust - 1.6 * max(0, 0.56 - gap(u, q))
        cloud = 0.40 * smoothstep(0.0, 1.5, 1.05 * near + 2.2 * (k - 0.5) + torn)
        much = 0.42 * smoothstep(0.0, 1.15, 0.6 * near + 2.6 * (fine - 0.5) + 1.2 * (k - 0.5) + torn)
        return cloud + much * (1 - cloud), (k + fine) / 2

    def fn(u, v):
        a, k = at(u, v)
        below = at(u + 0.004, v - 0.05)[0]
        return over_shade(a, 0.62 + 1.7 * (k - 0.5) + 0.6 * (a - below), 0.68 * below)

    out = painted(w, h, fn)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0, 0.08)))
    return snowy(out)


# The streamers of a gust in heights of its picture (x = the way it is blown, y up), each: its way, half width at its root and
# at its tip, how much of it there is, the share of its way where it starts to break up.
WISP = (
    (((0.10, -0.05), (0.24, 0.28), (0.55, 0.56), (0.98, 0.68), (1.42, 0.68), (1.90, 0.80)), 0.27, 0.20, 1.0, 0.62),
    (((0.20, -0.05), (0.42, 0.20), (0.80, 0.34), (1.25, 0.38), (1.76, 0.30)), 0.25, 0.17, 1.0, 0.50),
    (((0.30, -0.02), (0.60, 0.08), (1.05, 0.12), (1.50, 0.10)), 0.16, 0.12, 0.9, 0.40),
)
GUST = (
    (((0.10, -0.05), (0.36, 0.24), (0.74, 0.48), (1.20, 0.60), (1.90, 0.52)), 0.29, 0.20, 1.0, 0.62),
    (((0.24, -0.05), (0.55, 0.12), (1.0, 0.18), (1.70, 0.14)), 0.20, 0.16, 1.0, 0.50),
    (((0.15, 0.05), (0.28, 0.40), (0.58, 0.68), (1.05, 0.82), (1.55, 0.88)), 0.19, 0.14, 0.95, 0.45),
)


def blown(key, w, h, streamers, grains=130):
    """A torn gust of powder, twice as long as it is high: it comes up out of the ground with nothing hard at its root, bends
    over the way it is blown and goes apart into ragged streamers with holes between them and grains flying off."""
    rng = rng_for(key)
    lump, clot, sand = grain(rng, w, h, 7, 4), grain(rng, w, h, 14, 3), grain(rng, w, h, 80, 2)
    combs = [grain(rng, w, h, 14, 4) for _ in streamers]
    lines = [spline(s[0], 5) for s in streamers]
    boxes = [tuple(f(p[a] for p in line) + d for a in (0, 1) for f, d in ((min, -0.25), (max, 0.25))) for line in lines]

    def near(line, x, y):
        """How far from the line, how far along it, on which side (1 above)."""
        best, n = (9.0, 0.0, 1), len(line) - 1
        for i in range(n):
            (px, py), (qx, qy) = line[i], line[i + 1]
            dx, dy = qx - px, qy - py
            t = clamp01(((x - px) * dx + (y - py) * dy) / (dx * dx + dy * dy))
            ex, ey = x - px - dx * t, y - py - dy * t
            d = math.hypot(ex, ey)
            if d < best[0]:
                best = (d, (i + t) / n, 1 if dx * ey - dy * ex > 0 else -1)
        return best

    def fn(u, v):
        x, y = u * 2, 1 - v
        much, light, total = 0.0, 0.0, 1e-6
        bend = min(1, 3 * x)
        px, py = x + 0.10 * (lump(u, v) - 0.5) * bend, y + 0.13 * (lump(u + 0.31, v) - 0.5) * bend
        fine = sand(u, v) - 0.5
        for (_, w0, w1, strong, breaks), line, comb, box in zip(streamers, lines, combs, boxes):
            if not (box[0] < x < box[1] and box[2] < y < box[3]):
                continue
            d, t, side = near(line, px, py)
            aside = d / (w0 + (w1 - w0) * t)
            if aside > 1.6:
                continue
            k = 0.62 * comb(t * 0.55, 0.5 + side * d * 0.9) + 0.38 * clot(u, v)  # combed the way it flies
            worn = max(0.0, (t - breaks) / (1 - breaks)) ** 1.6
            a = smoothstep(0.0, 0.80 + 0.3 * t, 0.92 - aside + 1.5 * (k - 0.5) * (0.35 + 0.75 * t) + 0.6 * fine - 1.05 * worn)
            a *= strong * (1 - 0.35 * t) * smoothstep(0.04, 0.42, x)
            much = 1 - (1 - much) * (1 - a)
            light += a * (0.54 + 0.62 * side * aside + 0.9 * (k - 0.5) + 0.10 * t + 0.12 * fine)
            total += a
        light = light / total - 0.40 * (1 - smoothstep(0.0, 0.50, y))
        shade = 0.45 * math.exp(-(((x - 0.7) / 0.55) ** 2)) * smoothstep(0, 0.03, y)
        shade *= 1 - smoothstep(0.02, 0.15, y + 0.05 * (lump(u, 0.3) - 0.5))
        return over_shade(much, light, shade)

    out = painted(w, h, fn).resize((w * 2, h * 2), Image.Resampling.BICUBIC)
    draw = ImageDraw.Draw(out)
    for _ in range(grains):
        line, t = rng.choice(lines), rng.uniform(0.35, 1) ** 0.8
        x, y = line[int(t * (len(line) - 1))]
        x, y = x + rng.uniform(-0.08, 0.30) * t, y + rng.gauss(0, 0.17) * (0.4 + t)
        r = (0.005 + 0.017 * rng.random() ** 3) * h * 2
        wide = r * rng.uniform(0.6, 0.95)  # a gust is drawn out along its way
        if 0.07 < y < 0.95 and 0.1 < x < 1.93:
            cx, cy = x * w, (1 - y) * h * 2
            draw.ellipse((cx - wide, cy - r, cx + wide, cy + r), fill=(*POWDER_LIT, rng.randrange(110, 250)))
    out = out.resize((w, h), Image.Resampling.LANCZOS)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0.02, 0.03)))
    return snowy(out)


def draw_snow_wisp(key, w, h):
    """A gust that is highest at its end."""
    return blown("a1", w, h, WISP)


def draw_snow_gust(key, w, h):
    """One that breaks over early and flattens."""
    return blown("b1", w, h, GUST)


def draw_snow_clot(key, w, h):
    """What a torn gust goes to: a few uneven clumps of powder and three splinters of ice."""
    rng = rng_for("c1")
    lump, sand = grain(rng, w, h, 8, 4), grain(rng, w, h, 60, 2)
    clumps = ((0.42, 0.50, 0.23, 0.17, 0.3), (0.62, 0.38, 0.13, 0.10, -0.4), (0.70, 0.62, 0.10, 0.07, 0.2), (0.26, 0.30, 0.07, 0.05, 0.6),
              (0.30, 0.74, 0.08, 0.055, -0.3))

    def fn(u, v):
        best = -9.0
        for x, y, a, b, turn in clumps:
            dx, dy = rotate_point(u - x, v - y, turn)
            best = max(best, 1 - math.hypot(dx / a, dy / b))
        k = lump(u, v) - 0.5
        a = 0.96 * smoothstep(0, 0.75, best + 1.1 * k + 0.5 * (sand(u, v) - 0.5))
        return a, powder_tone(clamp01(0.53 + 1.5 * (0.5 - v) + 0.9 * k + 0.3 * best))

    out = painted(w, h, fn).resize((w * K, h * K), Image.Resampling.BICUBIC)
    draw = ImageDraw.Draw(out)
    for x, y, turn, long, wide in ((0.80, 0.28, 0.7, 0.13, 0.035), (0.16, 0.56, -0.5, 0.11, 0.03), (0.56, 0.84, 0.2, 0.10, 0.03)):
        corners = []
        for a, b in ((-1, 0.1), (-0.2, -1), (1, -0.2), (0.35, 0.9)):
            dx, dy = rotate_point(a * long, b * wide, turn)
            corners.append(((x + dx) * w * K, (y + dy) * h * K))
        draw.polygon(corners, fill=(*POWDER_COLD, 255))
        draw.polygon(corners[:3], fill=(*POWDER_LIT, 255))
    out = out.resize((w, h), Image.Resampling.LANCZOS)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0.03, 0.03)))
    return snowy(out)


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
        return smoothstep(inner - 0.03, inner + 0.06, r) * (1 - smoothstep(outer - 0.24, outer + 0.07, r)) * gap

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
        # wet spring snow, #DCE6F0 where it is lightest
        return max(bare, s), mixed(ground, tuple(q * k for q, k in zip(snow_tone(clamp01(light)), (0.894, 0.920, 0.941))), s)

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
        return smoothstep(0.50, 0.70, m(u, v) + 0.03 * (f(u, v) - 0.5)) * smoothstep(0.17, 0.25, r) * (1 - smoothstep(0.27, 0.42, r + 0.08 * (f(u, v) - 0.5)))

    snow = looked(field(w, h, lambda x, y: left(x / w, y / h)), w, h, True)

    def fn(u, v):
        off = v - middle(u)
        r = abs(off) + 0.05 * (n(u, v) - 0.5)
        s = snow(u, v)
        half = 0.074 + 0.045 * n(u, 0.3) + 0.016 * math.sin(TAU * 3 * u)
        bare = 0.92 * (1 - smoothstep(0.17, 0.33, r + 0.22 * (m(u, v) - 0.5)))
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
    for i in range(7):
        u = (i + rng.uniform(0, 1)) / 7
        side = 1 if i % 2 else -1
        v = 1 - (middle(u) + side * rng.uniform(0.15, 0.24))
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
        return (0.30 + 1.05 * strand) * (1 - smoothstep(0.10, 1.0, r))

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


def draw_star_thread(key, w, h):
    """The thread between two stars: a hair half way, thicker and white where the light of a star falls on it, a breath of
    lilac round it."""
    def fn(u, v):
        near = abs(2 * u - 1) ** 1.6  # 1 by a star
        r = abs(v - 0.5) * 2
        core = 1 - smoothstep(0.09 + 0.09 * near, 0.17 + 0.13 * near, r)
        glow = (0.14 + 0.36 * near) * (1 - smoothstep(0.05, 0.90, r)) ** 1.5
        ends = smoothstep(0.02, 0.06, min(u, 1 - u))
        much = max(core * (0.66 + 0.34 * near), glow) * ends
        return much, mixed(rgb("#B476DC"), mixed(rgb("#CE98EA"), rgb("#FFF4FF"), near), core)

    out = painted(w, h, fn)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0, 0.06)))
    return out


# Standing -----------------------------------------------------------------------------------------------------------


def weathered(img, key):
    """A painted flower made to stand outdoors: uneven colour, light from over it and shade by the ground, no hard cut-out
    edge."""
    w, h = img.size
    rng = rng_for(key + "-light")
    n, m = grain(rng, w, h, 6, 4), grain(rng, w, h, 16, 3)
    px, soft = img.load(), blur(img.getchannel("A"), 4).load()
    out = Image.new("RGBA", (w, h))
    to = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            u, v = (x + 0.5) / w, (y + 0.5) / h
            light = 1.08 - 0.50 * v * v + 0.40 * (n(u, v) - 0.5) + 0.34 * (m(u, v) - 0.5)
            light *= 0.78 + 0.26 * smoothstep(0.35, 1.0, soft[x, y] / 255)  # rounder towards its edges
            base = 1 - smoothstep(0.86, 0.975, v + 0.10 * (n(v, u) - 0.5))  # it goes down into the grass
            to[x, y] = (*(max(0, min(255, int(q * light))) for q in (r, g, b)), int(a * base))
    return out


def daub(p, rng, root, tip, wide, dark, mid, light, inside=0.0):
    """A petal in brush strokes from `root` to `tip`, `wide` at its broadest: no two edges alike, dark where it comes out
    of the flower, streaks along it, light on its left edge, shade on its right one."""
    dx, dy = tip[0] - root[0], tip[1] - root[1]
    long = math.hypot(dx, dy)
    ax, ay, nx, ny = dx / long, dy / long, -dy / long, dx / long

    def on(t, o):
        return (root[0] + ax * long * t + nx * o, root[1] + ay * long * t + ny * o)

    left, right = [], []
    for t, share in ((0.02, 0.22), (0.25, 0.68), (0.50, 0.98), (0.72, 0.94), (0.89, 0.60)):
        left.append(on(t, wide * share * rng.uniform(0.84, 1.14)))
        right.append(on(t, -wide * share * rng.uniform(0.84, 1.14)))
    notch = on(1.0 + rng.uniform(-0.03, 0.03), wide * rng.uniform(-0.25, 0.25))
    body = p.poly(spline([*left, notch, *right[::-1]], 8, True), 0.0015)
    p.put(body, mid)
    for _ in range(9):  # strokes
        o = rng.uniform(-0.8, 0.8)
        a, b = rng.uniform(0.0, 0.35), rng.uniform(0.6, 1.0)
        line = spline([on(a, o * wide * 0.45), on((a + b) / 2, o * wide), on(b, o * wide * 0.55)], 8)
        p.put(p.stroke(line, lambda t: wide * 0.10 * math.sin(math.pi * (0.06 + 0.9 * t)) + 0.0006, 0.0012),
              light if rng.random() < 0.5 else dark, rng.uniform(0.20, 0.50), body)
    p.put(p.oval(*on(0.02 + inside, 0), long * 0.42, wide * 1.3, math.atan2(dy, dx), 0.020), dark, 0.90, body)
    k = p.w * K
    side = ImageChops.offset(body, int(0.010 * k * (1 if nx > 0 else -1) * abs(nx) + 0.5), int(-0.006 * k))
    p.put(blur(ImageChops.subtract(body, side), 0.002 * k), dark, 0.45, body)
    side = ImageChops.offset(body, int(-0.006 * k), int(0.008 * k))
    p.put(blur(ImageChops.subtract(body, side), 0.0015 * k), light, 0.75, body)


def tuft(p, rng, count, spread, long, wide):
    """The leaves of a flower and the shade they throw round their foot."""
    p.put(p.oval(0.5, 0.115, spread + 0.20, 0.055, 0, 0.03), "#10120B", 0.75)
    for i in range(count):
        o = (i + 0.5) / count * 2 - 1
        a = 1.57 - 1.05 * o + rng.uniform(-0.14, 0.14)
        dark, light = rng.choice((("#2F4428", "#6E8C4C"), ("#3A5230", "#86A05C"), ("#4A4C2C", "#97935A")))
        leaf(p, 0.5 + o * spread, 0.05 + rng.uniform(0, 0.02), a, long * rng.uniform(0.65, 1.1), wide * rng.uniform(0.8, 1.15), dark, light,
             (0.35 if a > 1.57 else -0.35) * rng.uniform(0.5, 1.4))
    p.put(p.oval(0.5, 0.085, spread + 0.05, 0.05, 0, 0.022), "#14170E", 0.7)


def leaf(p, x, y, turn, long, wide, dark, light, bend=0.25):
    """A blade from x, y: the half away from the light darker."""
    c, s = math.cos(turn), math.sin(turn)
    mid = (x + long * 0.55 * c - bend * long * 0.3 * s, y + long * 0.55 * s + bend * long * 0.3 * c)
    tip = (x + long * math.cos(turn - bend), y + long * math.sin(turn - bend))
    line = spline([(x, y), mid, tip], 10)
    p.put(p.stroke(line, lambda t: wide * math.sin(math.pi * (0.22 + 0.78 * t)) + 0.001), dark)
    p.put(p.stroke([(q[0] - wide * 0.35, q[1]) for q in line], lambda t: 0.5 * wide * math.sin(math.pi * (0.22 + 0.78 * t))), light)


def draw_spring_drops(key, w, h):
    """Three snowdrops and their blades: big nodding bells, blue-grey in the cup, their outer petals uneven."""
    rng = rng_for(key)
    p = Paint(w, h)
    tuft(p, rng, 8, 0.13, 0.46, 0.024)
    # root, over the top, where the bell hangs, its size, its turn
    for line, size, tilt in ((((0.58, 0.05), (0.69, 0.24), (0.735, 0.44), (0.775, 0.50), (0.81, 0.45)), 0.90, 0.22),
                             (((0.42, 0.05), (0.33, 0.34), (0.28, 0.62), (0.235, 0.685), (0.195, 0.635)), 1.08, -0.2),
                             (((0.49, 0.05), (0.47, 0.45), (0.49, 0.82), (0.565, 0.93), (0.635, 0.875)), 1.25, 0.14)):
        stem = spline(list(line), 10)
        p.put(p.stroke(stem, lambda t: 0.013 - 0.005 * t), "#36502C")
        p.put(p.stroke([(q[0] - 0.004, q[1]) for q in stem], lambda t: 0.004), "#8FA966", 0.8)
        x, y = line[-1]

        def on(dx, dy, x=x, y=y, size=size, tilt=tilt):
            u, v = rotate_point(dx * size, dy * size, tilt)
            return (x + u, y + v)

        daub(p, rng, on(0, -0.03), on(0.005, -0.205), 0.045 * size, "#5F7488", "#94A9BA", "#B9C9D4")
        daub(p, rng, on(0, -0.05), on(0.0, -0.155), 0.040 * size, "#7E8F86", "#D9E2D6", "#EFF4EA")
        for k in (-1, 1):  # the green mark of the inner cup
            p.put(p.oval(*on(0.015 * k, -0.13), 0.014 * size, 0.018 * size, tilt, 0.003), "#5D7F45", 0.9)
        daub(p, rng, on(-0.004, -0.02), on(-0.112, -0.225), 0.048 * size, "#7F93A6", "#CBD6DE", "#F1F5F6")
        daub(p, rng, on(0.004, -0.02), on(0.106, -0.232), 0.050 * size, "#8397AA", "#DAE2E7", "#FAFBF9")
        cap = [on(-0.022, 0.0), on(0, 0.024), on(0.022, 0.0), on(0.030, -0.045), on(0, -0.060), on(-0.030, -0.045)]
        body = p.poly(spline(cap, 6, True))
        p.put(body, "#50703A")
        p.put(p.oval(*on(-0.010, -0.008), 0.010, 0.022, tilt, 0.004), "#9DB56E", 0.7, body)
    return weathered(p.done(), key)


def draw_spring_crocus(key, w, h):
    """Three crocuses, one still closing: dusky violet and a pale one, streaked, dark in the throat, saffron in the cup."""
    rng = rng_for(key)
    p = Paint(w, h)
    tuft(p, rng, 13, 0.12, 0.40, 0.012)

    def cup(x, y, size, turn, wide, tones, back, heart=True):
        dark, mid, light = tones

        def on(dx, dy):
            u, v = rotate_point(dx * size, dy * size, turn)
            return (x + u, y + v)

        def petal(lean, long, broad, tones):
            daub(p, rng, on(0.012 * math.sin(lean), 0), on(long * math.sin(lean) * wide, long * math.cos(lean)), broad * size, *tones)

        stem = spline([(x + (0.5 - x) * 0.55, 0.06), (x + (0.5 - x) * 0.15, y * 0.5), (x, y + 0.01)], 8)
        p.put(p.stroke(stem, lambda t: 0.011 + 0.006 * t), "#5C6450")
        p.put(p.stroke([(q[0] - 0.005, q[1]) for q in stem], lambda t: 0.004), "#B9BFA4", 0.8)
        for lean, long in ((-0.34, 0.285), (0.31, 0.30), (0.02, 0.315)):  # the far ones, in their own shade
            petal(lean + rng.uniform(-0.05, 0.05), long, 0.058, back)
        p.put(p.oval(*on(0, 0.075), 0.055 * size, 0.045 * size, turn, 0.014), dark, 0.75)
        if heart:
            for k in (-1, 0, 1):
                p.put(p.stroke([on(0, 0.06), on(0.034 * k, 0.215 + 0.012 * k)], lambda t: 0.010 * size), "#B4691E")
                p.put(p.oval(*on(0.036 * k, 0.215 + 0.012 * k), 0.015 * size, 0.024 * size, 0.2 * k), "#DFA63C")
        petal(-0.66 + rng.uniform(-0.06, 0.06), 0.275, 0.054, tones)
        petal(0.60 + rng.uniform(-0.06, 0.06), 0.285, 0.056, tones)
        petal(0.20, 0.185, 0.050, tones)
        petal(-0.17, 0.205, 0.052, (dark, mid, light))
        # the light that comes through them low down, the shade where they leave the stalk
        p.put(p.oval(*on(0, 0.005), 0.034 * size, 0.026 * size, turn, 0.010), "#2E2540", 0.7)

    violet, deep = ("#4A3A74", "#7E68B0", "#B9A8D8"), ("#372B5A", "#5B4890", "#8672B4")
    pale, dim = ("#7C7698", "#BDB6CC", "#E8E3EA"), ("#5F5A7C", "#918AAA", "#B9B2CA")
    cup(0.75, 0.27, 0.90, -0.34, 0.95, pale, dim)
    cup(0.225, 0.33, 0.98, 0.27, 0.55, violet, deep, False)
    cup(0.50, 0.50, 1.34, 0.05, 1.08, violet, deep)
    return weathered(p.done(), key)


def draw_mist_shade(key, w, h):
    """A shade risen out of the mist: a deep hood with two pale eyes, a long hand held out after the runner (+U), a worn
    shroud the colour of dusk whose hem is torn into four strips, no two alike, and goes over into mist from the knees
    down. The light catches only its hood, a shoulder and the hand."""
    rng = rng_for(key)
    p = Paint(w, h)
    outline = [(0.46, 0.965), (0.555, 0.935), (0.605, 0.84), (0.595, 0.745), (0.675, 0.675), (0.715, 0.54), (0.665, 0.40), (0.70, 0.27),
               (0.665, 0.13), (0.615, 0.25), (0.585, 0.33), (0.555, 0.22), (0.50, 0.02), (0.455, 0.16), (0.435, 0.31), (0.395, 0.27),
               (0.335, 0.20), (0.325, 0.33), (0.255, 0.23), (0.165, 0.10), (0.205, 0.30), (0.265, 0.47), (0.295, 0.64), (0.385, 0.74),
               (0.345, 0.83), (0.375, 0.925)]
    arm = [(0.62, 0.66), (0.74, 0.665), (0.845, 0.71), (0.885, 0.70), (0.83, 0.615), (0.795, 0.50), (0.80, 0.37), (0.745, 0.47), (0.715, 0.41),
           (0.69, 0.54), (0.64, 0.54)]
    cloth = lighter(p.poly(spline(outline, 10, True), 0.004), p.poly(spline(arm, 8, True), 0.004))
    small = blur(cloth, 0.028 * w * K)
    rim = ImageChops.subtract(cloth, small.point(lambda v: min(255, max(0, int((v - 112) * 2.3)))))
    # where the light catches it: the hood, the arm; elsewhere the line breaks off again and again
    gaps, worn = grain(rng, w, h, 7, 3), grain(rng, w, h, 5, 4)

    def caught(x, y):
        u, v = x / w, y / h
        hood = 1 - smoothstep(0.20, 0.36, v)
        hand = smoothstep(0.66, 0.78, u) * (1 - smoothstep(0.38, 0.50, v))
        return max(hood, hand, 0.55 * smoothstep(0.50, 0.62, gaps(u, v)) * (1 - smoothstep(0.45, 0.70, v)))

    lit = field(w, h, caught).resize((w * K, h * K), Image.Resampling.BICUBIC)
    p.put(blur(cloth, 0.02 * w * K), "#625D88", 0.35)
    p.put(cloth, "#5A5488", 1.0)
    stain = field(w, h, lambda x, y: smoothstep(0.45, 0.75, worn(x / w, 0.5 * y / h))).resize((w * K, h * K), Image.Resampling.BICUBIC)
    p.put(multiply(stain, cloth), "#3F3A68", 0.6)
    folds = (((0.42, 0.72), (0.36, 0.50), (0.30, 0.24)), ((0.50, 0.70), (0.47, 0.46), (0.485, 0.14)), ((0.58, 0.70), (0.62, 0.48), (0.655, 0.22)),
             ((0.46, 0.60), (0.425, 0.42), (0.40, 0.30)), ((0.64, 0.63), (0.75, 0.61), (0.84, 0.68)), ((0.55, 0.62), (0.555, 0.44), (0.60, 0.30)))
    for line in folds:
        far = rng.uniform(0.75, 1.2)
        p.put(p.stroke(spline([(x + 0.024, y) for x, y in line], 10), lambda t: 0.017 * far * math.sin(math.pi * (0.1 + 0.9 * t)) + 0.001, 0.005), "#2A2549", 0.85, cloth)
        p.put(p.stroke(spline(list(line), 10), lambda t: 0.012 * far * math.sin(math.pi * (0.1 + 0.9 * t)) + 0.001, 0.006), "#8983B0", 0.55, cloth)
    p.put(multiply(rim, lit), "#D6D2EA", 0.9, cloth)
    # the hand: four long fingers
    for dx, dy, long in ((0.0, 0.012, 0.085), (0.006, -0.004, 0.10), (0.004, -0.022, 0.09), (-0.012, -0.042, 0.06)):
        x, y = 0.868 + dx, 0.700 + dy
        p.put(p.stroke(spline([(x, y), (x + long * 0.6, y + 0.018), (x + long, y - 0.02)], 8), lambda t: 0.0085 * (1 - t) + 0.002), "#CFCAE6")
    # the hollow of the hood
    face = spline([(0.485, 0.905), (0.545, 0.875), (0.562, 0.80), (0.535, 0.725), (0.485, 0.70), (0.435, 0.73), (0.412, 0.80), (0.43, 0.87)], 8, True)
    p.put(p.poly(face, 0.004), "#13101F", 1.0)
    for side in (-1, 1):
        p.put(p.oval(0.492 + side * 0.032, 0.807, 0.022, 0.018, 0, 0.012), "#A39BD6", 0.75)
        p.put(p.oval(0.492 + side * 0.032, 0.807, 0.0125, 0.0055, side * 0.45), "#F4F2FF")
    figure = looked(p.done().getchannel("A"), w, h, False)
    tint = p.done().convert("RGB")
    px = tint.load()
    n, m = grain(rng, w, h, 6, 4), grain(rng, w, h, 10, 3)

    def fn(u, v):  # from the knees down the cloth is eaten by the mist it came from
        low = smoothstep(0.42, 0.86, v + 0.12 * (m(u, v) - 0.5))
        su = clamp01(u + 0.12 * low * (n(u, v) - 0.5))
        body = figure(su, v) * (1 - 0.84 * low) * (1 - 0.8 * low * smoothstep(0.42, 0.62, n(u, 0.4 * v)))
        r = math.hypot((u - 0.46) / 0.46, (v - 0.80) / 0.19) + 0.8 * (n(v, u) - 0.5)
        mist = 0.50 * (1 - smoothstep(0.10, 1.0, r)) * (0.35 + 1.1 * smoothstep(0.3, 0.7, m(0.5 * u, 1.6 * v)))
        c = px[min(w - 1, int(su * w)), min(h - 1, int(v * h))]
        c = mixed(c, rgb("#A9A3CE"), 0.65 * low)
        a = 1 - (1 - body) * (1 - mist)
        return a, mixed(rgb("#B7B0DC"), c, body / max(1e-3, a))

    out = painted(w, h, fn)
    out.putalpha(multiply(out.getchannel("A"), edge_window(w, h, 0.03, 0.03)))
    return out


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
            a[x, y] = int(round(255 * clamp01(1.3 * (body + crest) * top * (1 - smoothstep(0.62, 0.93, v)))))
            t = smoothstep(0.0, 0.85, up)
            c[x, y] = tuple(int(round(255 * (1 + (q - 1) * t))) for q in (0.62, 0.55, 1.0))
    return Image.merge("RGBA", (*tint.split(), multiply(mask, edge_window(w, h, 0, 0.03))))
