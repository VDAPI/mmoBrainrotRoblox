# The painted textures of the trails with a shape of their own (Data/CosmeticStyles `walk`, 2026-12-23), drawn for
# make_textures.py: snow, spring flowers and shades have colours of their own, so these return RGBA, not a mask.
# A picture on the ground is laid with +U along the run; one that stands has its bottom on the ground and, where it has
# a side, +U away from the runner.
import math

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
    """A drift the boot broke into: an uneven patch of snow combed by the wind, the print in it blue and deep, its far
    edge lit."""
    rng = rng_for(key)
    p = Paint(w, h)
    rim = ragged(rng, 0.5, 0.5, 0.46, 0.41, 0.10, 17)
    patch = p.poly(rim, 0.02)
    p.put(p.poly([(x, y - 0.015) for x, y in rim], 0.012), "#86AFD4", 0.8)
    p.put(patch, "#EAF6FF")
    for i in range(6):  # the wind's furrows
        y = 0.17 + 0.13 * i + rng.uniform(-0.015, 0.015)
        x = 0.12 + rng.uniform(0, 0.25)
        line = spline([(x + 0.1 * j, y + 0.018 * math.sin(j * 1.3 + i)) for j in range(6)])
        p.put(p.stroke(line, lambda t: 0.009 * math.sin(math.pi * t) + 0.0005, 0.005), "#B4D6EE", 0.75, patch)
    sole = spline([(0.43, 0.42), (0.53, 0.385), (0.66, 0.39), (0.76, 0.44), (0.785, 0.52), (0.74, 0.595), (0.63, 0.625),
                   (0.52, 0.60), (0.43, 0.575), (0.415, 0.50)], 8, True)
    heel = spline([(0.24, 0.425), (0.32, 0.41), (0.375, 0.43), (0.385, 0.50), (0.375, 0.57), (0.32, 0.59), (0.24, 0.575),
                   (0.215, 0.50)], 8, True)
    sole, heel = ([(0.5 + (x - 0.5) * 0.66, 0.5 + (y - 0.5) * 0.9) for x, y in part] for part in (sole, heel))
    print_ = lighter(p.poly(sole), p.poly(heel))
    p.put(lighter(p.poly([(x + 0.014, y + 0.016) for x, y in sole], 0.004),
                  p.poly([(x + 0.014, y + 0.016) for x, y in heel], 0.004)), "#FFFFFF")
    p.put(print_, "#5C8FC2")
    p.put(p.poly([(x, y - 0.03) for x, y in sole], 0.02), "#8DB9DF", 0.8, print_)
    for i in range(6):  # the tread
        x = 0.475 + 0.035 * i
        p.put(p.stroke([(x, 0.40), (x + 0.015, 0.50), (x, 0.61)], lambda t: 0.008), "#7FAEDA", 0.7, print_)
    for x in (0.348, 0.385):
        p.put(p.stroke([(x, 0.42), (x, 0.58)], lambda t: 0.008), "#7FAEDA", 0.7, print_)
    for _ in range(16):  # lumps thrown out round it
        a, r = rng.uniform(0, TAU), rng.uniform(0.33, 0.45)
        s = rng.uniform(0.005, 0.012)
        x, y = 0.5 + r * math.cos(a), 0.5 + 0.92 * r * math.sin(a)
        p.put(p.oval(x, y - s * 0.4, s, s * 0.8), "#7FB2DC")
        p.put(p.oval(x, y, s, s * 0.8), "#FFFFFF")
    n = noise_sampler(value_noise(rng, w, h, 7, 4), w, h)

    def torn(x, y):  # the wind eats at its edge in tongues
        r = math.hypot((x / w - 0.5) / 0.47, (y / h - 0.5) / 0.43)
        return 1 - smoothstep(0.62, 0.86, r + 0.75 * (n(x * 0.55, y) - 0.5))

    return p.done(field(w, h, torn))


def draw_melt_patch(key, w, h):
    """The snow thawed under a step: a torn white rim, dark wet earth and melt water with a piece of sky in it, and the
    first grass coming up from under the snow."""
    rng = rng_for(key)
    p = Paint(w, h)
    outer = ragged(rng, 0.5, 0.5, 0.445, 0.40, 0.09)
    inner = ragged(rng, 0.5, 0.5, 0.31, 0.27, 0.16)
    p.put(p.poly([(x, y - 0.014) for x, y in outer], 0.008), "#7FAAC8", 0.9)
    snow = p.poly(outer, 0.006)
    p.put(snow, "#F4FBFF")
    p.put(p.poly([(0.5 + (x - 0.5) * 1.13, 0.5 + (y - 0.5) * 1.13) for x, y in inner], 0.012), "#A9CDE4", 0.9, snow)
    hole = p.poly(inner, 0.003)
    p.put(hole, "#33452C")
    pool = ragged(rng, 0.52, 0.48, 0.19, 0.15, 0.15)
    p.put(p.poly(pool, 0.004), "#3E7F92", 1, hole)
    p.put(p.poly([(0.52 + (x - 0.52) * 0.72, 0.49 + (y - 0.48) * 0.66) for x, y in pool], 0.012), "#8FD6E4", 0.9, hole)
    p.put(p.oval(0.56, 0.53, 0.055, 0.018, 0.3, 0.004), "#F2FFFF", 1, hole)
    p.put(p.oval(0.47, 0.44, 0.028, 0.009, 0.3, 0.003), "#F2FFFF", 0.9, hole)
    for i in range(78):  # the grass leans in from the rim
        a = TAU * i / 78 + rng.uniform(-0.05, 0.05)
        r0 = rng.uniform(0.24, 0.33)
        x, y = 0.5 + r0 * math.cos(a), 0.5 + r0 * 0.88 * math.sin(a)
        turn, long = a + math.pi + rng.uniform(-0.8, 0.8), rng.uniform(0.07, 0.13)
        bend = rng.uniform(-0.03, 0.03)
        tip = (x + long * math.cos(turn), y + long * math.sin(turn))
        mid = ((x + tip[0]) / 2 - bend * math.sin(turn), (y + tip[1]) / 2 + bend * math.cos(turn))
        color = rng.choice(("#4F9A3C", "#6FC04C", "#9BE062", "#3C7A38"))
        p.put(p.stroke(spline([(x, y), mid, tip], 6), lambda t: 0.0095 * (1 - t) + 0.001), color)
    return p.done()


def draw_mist_pool(key, w, h):
    """A bank of mist seen from over it: it winds into itself in two arms, thick in the middle, torn at the rim."""
    rng = rng_for(key)
    n = noise_sampler(value_noise(rng, w, h, 5, 4), w, h)
    m = noise_sampler(value_noise(rng, w, h, 9, 3), w, h)

    def fn(px, py):
        x, y = px / w - 0.5, (py / h - 0.5) * 1.08
        x, y = x + 0.10 * (n(px, py) - 0.5), y + 0.10 * (m(px, py) - 0.5)
        r, a = math.hypot(x, y), math.atan2(y, x)
        arm = 0.5 + 0.5 * math.cos(2 * a - 15 * r + 1.0)
        body = (0.32 + 0.68 * arm**1.6) * (0.6 + 0.8 * (n(py, px) - 0.25))
        return 1.5 * body * (1 - smoothstep(0.16, 0.45, r))

    return multiply(blur(field(w, h, fn), 1.5), edge_window(w, h, 0.05, 0.05))


# Standing -----------------------------------------------------------------------------------------------------------


def draw_snow_crest(key, w, h):
    """A wave of snow torn off the ground, curling over away from the runner: white on its back, blue in its hollow,
    its lip broken into claws of spray."""
    rng = rng_for(key)
    p = Paint(w, h)
    back = [(0.03, 0.035), (0.16, 0.07), (0.29, 0.19), (0.38, 0.38), (0.45, 0.59), (0.55, 0.76), (0.68, 0.84), (0.80, 0.81),
            (0.885, 0.70)]
    front = [(0.95, 0.035), (0.80, 0.07), (0.69, 0.17), (0.635, 0.32), (0.635, 0.47), (0.68, 0.60), (0.76, 0.665),
             (0.83, 0.67), (0.885, 0.70)]
    b, f = spline(back, 10), spline(front, 10)
    body = p.poly(b + f[::-1], 0.002)
    p.put(body, "#CFE8FA")

    def between(s):  # a line that runs up the wave, 0 its back, 1 its hollow
        return [(x + (u - x) * s, y + (v - y) * s) for (x, y), (u, v) in zip(b, f)]

    p.put(p.poly(between(0.62) + f[::-1], 0.012), "#93C0E6", 0.95, body)
    p.put(p.poly(between(0.86) + f[::-1], 0.008), "#5C93CC", 0.9, body)
    for i in range(12):
        s = 0.06 + 0.08 * i + rng.uniform(-0.015, 0.015)
        line = between(min(0.97, s))
        first = rng.randint(4, 22)
        color = "#FFFFFF" if i % 2 == 0 else "#A9D0EE"
        p.put(p.stroke(line[first:], lambda t: (0.017 if i % 2 == 0 else 0.010) * math.sin(math.pi * min(1, 0.12 + t)) + 0.001, 0.003), color, 0.95, body)
    p.put(p.stroke(b, lambda t: 0.008 + 0.012 * t), "#FFFFFF")
    # the lip breaks into claws, each hooked down and back
    lip = b[46:] + f[::-1][1:22]
    for i in range(13):
        x, y = lip[int(i / 12 * (len(lip) - 1))]
        t = i / 12
        turn = 0.75 - 2.35 * t + rng.uniform(-0.18, 0.18)
        long = (0.055 + 0.06 * math.sin(math.pi * t)) * rng.uniform(0.85, 1.2)
        hook = turn - 0.95
        mid = (x + long * 0.55 * math.cos(turn), y + long * 0.55 * math.sin(turn))
        tip = (mid[0] + long * 0.6 * math.cos(hook), mid[1] + long * 0.6 * math.sin(hook))
        claw = spline([(x, y), mid, tip], 8)
        p.put(p.stroke([(q[0] - 0.006, q[1] - 0.012) for q in claw], lambda t: 0.021 * (1 - t) ** 0.8 + 0.001), "#79AEDC")
        p.put(p.stroke(claw, lambda t: 0.021 * (1 - t) ** 0.8 + 0.001), "#FFFFFF")
        for _ in range(3):  # and those into drops
            r = rng.uniform(0.003, 0.010)
            q = (tip[0] + rng.uniform(-0.01, 0.075), tip[1] + rng.uniform(-0.045, 0.055))
            p.put(p.oval(*q, r, r), "#FFFFFF")
    for i in range(15):  # it stands in a drift, not on a point
        t = i / 14
        r = rng.uniform(0.045, 0.075) * (0.75 + 0.6 * math.sin(math.pi * t))
        x, y = 0.09 + 0.82 * t, 0.06 + 0.04 * math.sin(math.pi * t)
        p.put(p.oval(x + 0.008, y - 0.012, r * 1.25, r, 0, 0.004), "#9CC6E8")
        p.put(p.oval(x, y + 0.006, r * 1.2, r * 0.95, 0, 0.006), "#F6FBFF")
    for _ in range(16):  # powder over the crest and lumps at its foot
        r = rng.uniform(0.003, 0.008)
        p.put(p.oval(rng.uniform(0.4, 0.75), rng.uniform(0.84, 0.95), r, r), "#FFFFFF", 0.9)
    n = noise_sampler(value_noise(rng, w, h, 6, 3), w, h)

    def ground(x, y):  # it thins out into the drift, most at its two ends
        end = abs(x / w - 0.5) * 2
        return 1 - smoothstep(0.86 - 0.10 * end, 1.0 - 0.10 * end, y / h + 0.16 * (n(x, y) - 0.5))

    foot = field(w, h, ground)
    return p.done(foot)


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
    return p.done()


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
        p.put(p.stroke(stem, lambda t: 0.016), "#CFE8C8")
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
    return p.done()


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
    p.put(blur(cloth, 0.02 * w * K), "#8A80D8", 0.5)
    p.put(cloth, "#5E5796", 0.75)
    p.put(rim, "#DCD6F8", 0.9, cloth)
    folds = (((0.42, 0.72), (0.36, 0.50), (0.385, 0.26)), ((0.50, 0.70), (0.47, 0.46), (0.475, 0.24)), ((0.58, 0.70), (0.62, 0.48), (0.60, 0.24)),
             ((0.46, 0.60), (0.425, 0.42), (0.43, 0.30)), ((0.64, 0.63), (0.75, 0.61), (0.84, 0.68)))
    for line in folds:
        p.put(p.stroke(spline(list(line), 10), lambda t: 0.013 * math.sin(math.pi * (0.1 + 0.9 * t)) + 0.001, 0.006), "#CFC6FF", 0.6, cloth)
        p.put(p.stroke(spline([(x + 0.024, y) for x, y in line], 10), lambda t: 0.014 * math.sin(math.pi * (0.1 + 0.9 * t)) + 0.001, 0.004), "#2A2170", 0.75, cloth)
    # the hand: four long fingers
    for dx, dy, long in ((0.0, 0.012, 0.085), (0.006, -0.004, 0.10), (0.004, -0.022, 0.09), (-0.012, -0.042, 0.06)):
        x, y = 0.868 + dx, 0.700 + dy
        p.put(p.stroke(spline([(x, y), (x + long * 0.6, y + 0.018), (x + long, y - 0.02)], 8), lambda t: 0.0085 * (1 - t) + 0.002), "#F2EEFF")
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
