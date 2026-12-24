# Vaelthorn effect texture generator (S112, DESIGN-16 §4, docs/ANIMACJE.md "Tekstury efektów").
# Draws the effect textures into art/vfx/ (white shapes on transparent, the shape only in alpha; the game tints them)
# and writes art/vfx/manifest.json. Deterministic: each texture has its own random.Random seeded from its key, and
# the manifest stores a hash of the pixels (not of the PNG file, which another Pillow may compress differently).
#
#   python tools/vfx/make_textures.py                 # all textures into art/vfx/ + manifest.json
#   python tools/vfx/make_textures.py --only glow,smoke
#   python tools/vfx/make_textures.py --check         # draws in memory, compares with the manifest; exit 1 on a diff
#   python tools/vfx/make_textures.py --preview build/vfx_preview.png
#
# A row with "custom": true in the manifest is the owner's own texture: never overwritten, skipped by --check's hash.
# Order of TEXTURES is fixed (new ones at the end): src/shared/Data/VfxTextures.luau has the same keys in this order.
import argparse
import json
import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vfx_draw import (  # noqa: E402
    alpha_to_rgba,
    blur,
    canvas,
    circle,
    clamp01,
    edge_window,
    field,
    grid,
    lighter,
    margin_ok,
    multiply,
    noise_sampler,
    pixel_hash,
    place,
    polyline,
    rng_for,
    rotate_point,
    scale,
    smoothstep,
    supersample,
    tile_check,
    value_noise,
    wrap_blur,
)

from levelup_textures import (  # noqa: E402
    draw_scorch,
    draw_aurora_ground,
    draw_aurora,
    draw_band_soft,
    draw_corona,
    draw_fire_tongue,
    draw_flower_petal,
    draw_frost_arm,
    draw_frost_star,
    draw_light_shaft,
    draw_moon_crescent,
    draw_moon_full,
    draw_moon_half,
    draw_oath_ring,
    draw_snow_streak,
    draw_snow_whirl,
    draw_snow_wind,
    draw_storm_flake,
    draw_rime,
    draw_rune_sign,
    draw_rune_sign_b,
    draw_rune_sign_c,
    draw_voice_arc,
    draw_wolf_howl,
    draw_wreath,
)
import trail_draw  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT_DIR = os.path.join(ROOT, "art", "vfx")
MANIFEST = os.path.join(OUT_DIR, "manifest.json")
MARGIN = 0.02  # nothing drawn within 2% of an edge (U edges of wrapping textures excepted)
TAU = math.pi * 2


# Particles ---------------------------------------------------------------------------------------------------------


def draw_glow(key, w, h):
    def fn(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5)
        a = math.exp(-((r / 0.32) ** 2) * 2.2)
        return a * (1 - smoothstep(0.42, 0.48, r))

    return field(w, h, fn)


def draw_spark(key, w, h):
    def fn(x, y):
        dx = abs(x / w - 0.5)
        yy = (y / h - 0.5) / 0.45  # -1..1 over 90% of the height
        if abs(yy) >= 1:
            return 0.0
        along = 1 - abs(yy) ** 1.6
        core = 1 - smoothstep(0.024, 0.036, dx)
        halo = 0.35 * (1 - smoothstep(0.03, 0.09, dx))
        return max(core, halo) * along

    return blur(field(w, h, fn), 1)


def draw_star(key, w, h):
    def rays(draw, img, k):
        cx, cy = w * k / 2, h * k / 2
        for i, (length, base) in enumerate([(0.48, 0.07)] * 4 + [(0.26, 0.05)] * 4):
            angle = (i % 4) * math.pi / 2 + (math.pi / 4 if i >= 4 else 0)
            L, half = length * w * k, base * w * k / 2
            pts = [(0, -half), (L, 0), (0, half)]
            c, s = math.cos(angle), math.sin(angle)
            draw.polygon([(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts], fill=255)

    ray_img = blur(supersample(rays, w, h), 1.5)

    def core(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5)
        return math.exp(-((r / 0.2) ** 2) * 2.2) * (1 - smoothstep(0.18, 0.22, r))

    out = lighter(ray_img, field(w, h, core))
    return multiply(out, edge_window(w, h, 0.025, 0.025))


SMOKE_FRAMES = 16


def draw_smoke(key, w, h):
    rng = rng_for(key)
    fs = w // 4
    blobs = []
    for _ in range(rng.randint(7, 9)):
        a = rng.uniform(0, TAU)
        d = rng.uniform(0.0, 0.07)
        blobs.append((math.cos(a) * d, math.sin(a) * d, rng.uniform(0.12, 0.22), rng.uniform(10, 18)))
    noise = noise_sampler(value_noise(rng, fs, fs, 6, 3), fs, fs)
    frames = []
    for i in range(SMOKE_FRAMES):
        t = i / (SMOKE_FRAMES - 1)
        spread = 1 + 0.9 * t
        cloud = canvas(fs, fs)
        for bx, by, r, b in blobs:
            layer = canvas(fs, fs)
            d = ImageDraw.Draw(layer)
            circle(d, fs * (0.5 + bx * spread), fs * (0.5 + by * spread), fs * r, fill=200)
            cloud = lighter(cloud, blur(layer, b))
        threshold = 0.25 + 0.35 * t
        fade = 0.85 * (1 - i / SMOKE_FRAMES)
        px = cloud.load()

        def fn(x, y, px=px, threshold=threshold, fade=fade):
            a = px[int(x), int(y)] / 200
            keep = clamp01((noise(x, y) + a * 0.6 - threshold) / 0.3)
            r = math.hypot(x / fs - 0.5, y / fs - 0.5)
            return a * keep * fade * (1 - smoothstep(0.42, 0.47, r))

        frames.append(field(fs, fs, fn))
    return grid(frames, 4, fs)


FIRE_FRAMES = 16


def draw_fire(key, w, h):
    rng = rng_for(key)
    fs = w // 4
    n1 = noise_sampler(value_noise(rng, fs, fs, 3, 2), fs, fs)
    n2 = noise_sampler(value_noise(rng, fs, fs, 5, 3), fs, fs)
    top, bottom = 0.06, 0.92

    def width_at(t):
        if t < 0.72:
            return 0.28 * (t / 0.72) ** 0.7
        u = (t - 0.72) / (1 - 0.72)
        return 0.28 * math.sqrt(max(0.0, 1 - u * u))

    frames = []
    for i in range(FIRE_FRAMES):
        shift = i * fs / FIRE_FRAMES  # the noise moves up 1/16 of the frame per frame and loops after 16

        def fn(x, y, shift=shift):
            v = y / fs
            t = (v - top) / (bottom - top)
            if t <= 0 or t >= 1:
                return 0.0
            wd = width_at(t)
            if wd <= 0.001:
                return 0.0
            sway = (n1(x, y + shift) - 0.5) * 0.16 * (1 - t)
            d = abs(x / fs - 0.5 - sway) / wd
            f = 1 - d - (n2(x, y + shift) - 0.5) * 0.7 * (1 - 0.5 * t)
            core = smoothstep(0.38, 0.5, f)
            edge = 0.55 * smoothstep(0.0, 0.08, f)
            return max(core, edge)

        frames.append(blur(field(fs, fs, fn), 3))
    return grid(frames, 4, fs)


def draw_dust(key, w, h):
    rng = rng_for(key)

    def blobs(draw, img, k):
        for _ in range(5):
            a = rng.uniform(0, TAU)
            d = rng.uniform(0, 0.1)
            circle(draw, w * k * (0.5 + math.cos(a) * d), h * k * (0.5 + math.sin(a) * d), w * k * rng.uniform(0.12, 0.2),
                   fill=255)

    cloud = blur(supersample(blobs, w, h, 2), 14)
    noise = noise_sampler(value_noise(rng, w, h, 4, 2), w, h)
    px = cloud.load()

    def fn(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5)
        return px[int(x), int(y)] / 255 * (0.55 + 0.45 * noise(x, y)) * 0.7 * (1 - smoothstep(0.42, 0.47, r))

    return field(w, h, fn)


def draw_ice_shard(key, w, h):
    rng = rng_for(key)
    n = rng.randint(5, 7)
    pts = []
    for i in range(n):
        a = i / n * TAU + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.75, 1.0)
        pts.append((math.cos(a) * r * 0.19, math.sin(a) * r * 0.45))  # 2.4 : 1, long along y
    pts[0] = (0.0, -0.45)

    def body(draw, img, k):
        cx, cy = w * k / 2, h * k / 2
        mid = (cx + rng.uniform(-0.02, 0.02) * w * k, cy + rng.uniform(-0.06, 0.06) * h * k)
        world = [(cx + x * w * k, cy + y * h * k) for x, y in pts]
        for i in range(n):
            a, b = world[i], world[(i + 1) % n]
            draw.polygon([mid, a, b], fill=int(255 * rng.uniform(0.55, 0.95)))
        draw.line(world + [world[0]], fill=255, width=max(1, int(0.012 * w * k)), joint="curve")

    return supersample(body, w, h)


BUBBLE_FRAMES = 16


def draw_poison_bubble(key, w, h):
    rng = rng_for(key)
    fs = w // 4
    drops = [(i / 6 * TAU + rng.uniform(-0.25, 0.25), rng.uniform(0.8, 1.1)) for i in range(6)]
    gaps = rng.uniform(0, TAU)
    frames = []
    for i in range(BUBBLE_FRAMES):

        def frame(draw, img, k, i=i):
            c = fs * k / 2
            unit = fs * k
            if i < 10:
                r = (0.15 + (0.38 - 0.15) * i / 9) * unit
                circle(draw, c, c, r, fill=70)
                circle(draw, c, c, r, outline=255, width=0.035 * unit)
                hx, hy = c - r * 0.42, c - r * 0.42
                circle(draw, hx, hy, r * 0.18, fill=255)
            elif i < 12:
                r = 0.4 * unit
                spread = 0.15 if i == 10 else 0.32
                for j in range(6):
                    a0 = math.degrees(gaps + j / 6 * TAU + spread)
                    a1 = math.degrees(gaps + (j + 1) / 6 * TAU - spread)
                    draw.arc((c - r, c - r, c + r, c + r), a0, a1, fill=255, width=int(0.03 * unit))
            else:
                u = (i - 11) / 5  # 0.2 .. 1
                for a, speed in drops:
                    d = (0.3 + 0.15 * u * speed) * unit
                    alpha = int(255 * (1 - (i - 12) / 4) * 0.9)
                    circle(draw, c + math.cos(a) * d, c + math.sin(a) * d, (0.05 - 0.02 * u) * unit, fill=alpha)

        frames.append(supersample(frame, fs, fs))
    return grid(frames, 4, fs)


def draw_feather(key, w, h):
    rng = rng_for(key)
    barbs = rng.randint(22, 28)

    def body(draw, img, k):
        unit = w * k

        def shaft(t):  # quill (t = 0, bottom left) to tip (t = 1, top right), bending a little
            x = 0.16 + 0.68 * t
            y = 0.84 - 0.68 * t - 0.08 * math.sin(math.pi * t)
            return x * unit, y * unit

        pts = [shaft(i / 40) for i in range(41)]
        draw.line(pts, fill=230, width=max(1, int(0.014 * unit)), joint="curve")
        for i in range(barbs):
            t = 0.2 + 0.78 * i / (barbs - 1)
            x, y = shaft(t)
            x2, y2 = shaft(min(1, t + 0.01))
            ang = math.atan2(y2 - y, x2 - x)
            length = (0.2 * (1 - t) ** 0.6 + 0.04) * unit
            for side in (-1, 1):
                a = ang + side * math.radians(35)  # the barbs lean towards the tip
                end = (x + math.cos(a) * length, y + math.sin(a) * length)
                draw.line([(x, y), end], fill=217, width=max(1, int(0.006 * unit)))

    return multiply(supersample(body, w, h), edge_window(w, h, 0.025, 0.025))


def draw_dark_spark(key, w, h):
    def body(draw, img, k):
        unit = w * k
        cx, cy = unit / 2, unit * 0.62
        r = unit * 0.2
        circle(draw, cx, cy, r, fill=255)
        draw.polygon([(cx - r * 0.93, cy - r * 0.35), (cx, unit * 0.06), (cx + r * 0.93, cy - r * 0.35)], fill=255)

    return supersample(body, w, h)


# Slash arcs, rings, decals ------------------------------------------------------------------------------------------


def slash(w, h, span, inner, outer):
    half = math.radians(span / 2)

    def fn(x, y):
        dx, dy = x / w - 0.5, y / h - 0.5
        r = math.hypot(dx, dy)
        if r < inner - 0.01 or r > outer + 0.01:
            return 0.0
        # 0 = forward along +U (the beam runs from the caster forwards, Vfx/Library.slash), + = to the left drawn
        # towards -V; the blade sweeps left to right, so the leading edge is at the +V side (bottom of the image)
        phi = math.atan2(-dy, dx)
        if abs(phi) > half:
            return 0.0
        s = (half - phi) / (2 * half)  # 1 at the leading (right) edge, 0 at the tail
        along = s**1.8 * smoothstep(0, 0.03, 1 - s)
        px = 1 / w
        out_edge = 1 - smoothstep(outer - 2 * px, outer, r)
        in_edge = smoothstep(inner, inner + 0.3 * (outer - inner), r)
        across = out_edge * in_edge
        streak = 0.0
        for k in (0.38, 0.6, 0.82):
            rr = inner + k * (outer - inner)
            streak = max(streak, 0.2 * (1 - smoothstep(0, 2.5 * px, abs(r - rr))))
        return min(1.0, (across + streak * across) * along)

    return field(w, h, fn)


def draw_slash_wide(key, w, h):
    return slash(w, h, 200, 0.30, 0.48)


def draw_slash_narrow(key, w, h):
    return slash(w, h, 110, 0.34, 0.48)


def draw_ring(key, w, h):
    sigma = 0.05 / 2.355

    def fn(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5)
        band = math.exp(-0.5 * ((r - 0.44) / sigma) ** 2)
        inner = 0.15 * smoothstep(0.30, 0.44, r) if r < 0.44 else 0.0
        return max(band, inner) * (1 - smoothstep(0.47, 0.48, r))

    return field(w, h, fn)


def draw_cracks(key, w, h):
    rng = rng_for(key)
    arms = rng.randint(7, 9)

    def walk(points, angle, length_left, width, branched):
        x, y = points[-1]
        total = length_left
        while length_left > 0:
            step = rng.uniform(0.03, 0.06)
            angle += math.radians(rng.uniform(-25, 25))
            nx, ny = x + math.cos(angle) * step, y + math.sin(angle) * step
            if math.hypot(nx - 0.5, ny - 0.5) > 0.45:
                break
            points.append((nx, ny))
            x, y = nx, ny
            length_left -= step
            if not branched and length_left < total / 2:
                branched = True
                if rng.random() < 0.3:
                    yield from walk([(x, y)], angle + rng.choice((-1, 1)) * math.radians(rng.uniform(25, 45)),
                                    length_left * 0.7, width * 0.6, True)
        yield points, width

    paths = []
    for i in range(arms):
        a = i / arms * TAU + rng.uniform(-0.3, 0.3)
        start = (0.5 + math.cos(a) * 0.04, 0.5 + math.sin(a) * 0.04)
        paths.extend(walk([start], a, rng.uniform(0.3, 0.42), 0.022, False))

    def body(draw, img, k):
        unit = w * k
        for points, width in paths:
            n = len(points)
            for j in range(n - 1):
                t = j / max(1, n - 1)
                wd = (width + (0.004 - width) * t) * unit
                a, b = points[j], points[j + 1]
                polyline(draw, [(a[0] * unit, a[1] * unit), (b[0] * unit, b[1] * unit)], wd, fill=230)
        # the crater: an irregular blob
        blob = []
        for j in range(14):
            a = j / 14 * TAU
            r = 0.08 * rng.uniform(0.75, 1.15)
            blob.append(((0.5 + math.cos(a) * r) * unit, (0.5 + math.sin(a) * r) * unit))
        draw.polygon(blob, fill=230)

    return supersample(body, w, h)


# Rune circles --------------------------------------------------------------------------------------------------------

FUTHARK = [
    [[(0, -1), (0, 1)], [(0, -1), (0.6, -0.4)]],
    [[(0, -1), (0, 1)], [(0, -1), (0.6, -0.4)], [(0, -0.2), (0.6, 0.4)]],
    [[(0, -1), (0, 1)], [(-0.6, -0.4), (0.6, 0.4)]],
    [[(0, -1), (0, 1)], [(0, 0), (0.6, -0.6)], [(0, 0), (-0.6, -0.6)]],
    [[(0, -1), (0, 1)], [(0, -0.5), (0.6, 0)], [(0.6, 0), (0, 0.5)]],
    [[(-0.4, -1), (-0.4, 1)], [(0.4, -1), (0.4, 1)], [(-0.4, -0.6), (0.4, 0.2)]],
    [[(0, -1), (0, 1)], [(0, -0.3), (-0.6, 0.3)]],
    [[(0, -1), (0, 1)], [(-0.6, -1), (0.6, -0.2)], [(0.6, -1), (-0.6, -0.2)]],
]


def ring_line(draw, c, r, width):
    circle(draw, c, c, r, outline=255, width=width)


def draw_rune_warrior(key, w, h):
    rng = rng_for(key)

    def body(draw, img, k):
        u = w * k
        c = u / 2
        lw = 0.012 * u
        ring_line(draw, c, 0.47 * u, lw)
        ring_line(draw, c, 0.40 * u, lw)
        for i in range(12):
            a = i / 12 * TAU
            gx, gy = c + math.sin(a) * 0.435 * u, c - math.cos(a) * 0.435 * u
            for stroke in FUTHARK[rng.randrange(len(FUTHARK))]:
                polyline(draw, place(stroke, gx, gy, a, 0.024 * u), lw * 0.9)
        # (2026-12-09, Studio round 13: two crossed swords turning on the ground read as "a four-armed cross with
        # flared ends"; owner's rule: no real religious symbols) a round shield with a boss and rivets, three swords
        # standing out of it at thirds of a turn, points outward: no four-fold figure
        circle(draw, c, c, 0.135 * u, outline=255, width=lw * 1.6)
        circle(draw, c, c, 0.1 * u, outline=255, width=lw * 0.8)
        circle(draw, c, c, 0.045 * u, fill=255)
        for i in range(6):
            a = (i + 0.5) / 6 * TAU
            circle(draw, c + math.sin(a) * 0.118 * u, c - math.cos(a) * 0.118 * u, 0.009 * u, fill=255)
        for i in range(3):
            ang = i / 3 * TAU
            blade = [(-0.024, -0.17), (0.024, -0.17), (0.024, -0.31), (0, -0.345), (-0.024, -0.31)]
            draw.polygon(place(blade, c, c, ang, u), fill=255)
            polyline(draw, place([(-0.065, -0.162), (0.065, -0.162)], c, c, ang, u), lw * 1.5)
            polyline(draw, place([(0, -0.17), (0, -0.3)], c, c, ang, u), lw * 0.35, fill=0)  # the fuller

    return supersample(body, w, h)


def draw_rune_hunter(key, w, h):
    rng = rng_for(key)

    def body(draw, img, k):
        u = w * k
        c = u / 2
        lw = 0.012 * u
        ring_line(draw, c, 0.47 * u, lw)
        ring_line(draw, c, 0.36 * u, lw * 0.8)
        for i in range(16):
            a = i / 16 * TAU
            long = 0.06 if i % 4 == 0 else 0.035
            p0 = (c + math.sin(a) * 0.47 * u, c - math.cos(a) * 0.47 * u)
            p1 = (c + math.sin(a) * (0.47 - long) * u, c - math.cos(a) * (0.47 - long) * u)
            polyline(draw, [p0, p1], lw)
        for i in range(8):  # arrowheads and leaves in the band, alternating
            a = (i + 0.5) / 8 * TAU
            gx, gy = c + math.sin(a) * 0.405 * u, c - math.cos(a) * 0.405 * u
            if i % 2 == 0:
                draw.polygon(place([(0, -1), (0.7, 0.6), (0, 0.2), (-0.7, 0.6)], gx, gy, a + math.pi / 2, 0.028 * u),
                             fill=255)
            else:
                leaf = [(math.sin(t / 10 * math.pi) * 0.45, -1 + 2 * t / 10) for t in range(11)]
                leaf += [(-x, y) for x, y in reversed(leaf)]
                draw.polygon(place(leaf, gx, gy, a + math.pi / 2, 0.026 * u), fill=255)
        # crosshair with a gap and a small circle
        gap, arm = 0.05, 0.27
        for a in range(4):
            ang = a * math.pi / 2
            polyline(draw, place([(0, -gap), (0, -arm)], c, c, ang, u), lw * 1.1)
        circle(draw, c, c, 0.025 * u, outline=255, width=lw * 0.9)
        circle(draw, c, c, 0.16 * u, outline=255, width=lw * 0.7)
        _ = rng

    return supersample(body, w, h)


def draw_rune_mage(key, w, h):
    rng = rng_for(key)

    def body(draw, img, k):
        u = w * k
        c = u / 2
        lw = 0.011 * u
        # (2026-12-09, owner's rule: no real religious symbols; two triangles crossed made a hexagram) one triangle in
        # the circle with a node at each corner, the circle inside it touching its sides at three more nodes, a ring of
        # six motes in the middle (no single dot there: a circle with a pupil in a triangle would read as an eye)
        for r in (0.47, 0.41, 0.205):
            ring_line(draw, c, r * u, lw)
        corners, mids = [], []
        for i in range(3):
            a = i / 3 * TAU
            corners.append((c + math.sin(a) * 0.41 * u, c - math.cos(a) * 0.41 * u))
            m = a + math.pi  # the inscribed circle touches each side opposite a corner
            mids.append((c + math.sin(m) * 0.205 * u, c - math.cos(m) * 0.205 * u))
        polyline(draw, corners + [corners[0]], lw)
        for x, y in corners:
            circle(draw, x, y, 0.024 * u, fill=0)
            circle(draw, x, y, 0.024 * u, outline=255, width=lw * 0.8)
        for x, y in mids:
            circle(draw, x, y, 0.016 * u, fill=255)
        for i in range(6):
            a = (i + 0.5) / 6 * TAU
            circle(draw, c + math.sin(a) * 0.105 * u, c - math.cos(a) * 0.105 * u, 0.014 * u, fill=255)
        for i in range(18):
            a = (i + 0.5) / 18 * TAU
            gx, gy = c + math.sin(a) * 0.44 * u, c - math.cos(a) * 0.44 * u
            kind = rng.randrange(3)
            if kind == 0:  # an arc
                r = 0.012 * u
                ang = math.degrees(a)
                draw.arc((gx - r, gy - r, gx + r, gy + r), ang, ang + 180, fill=255, width=int(lw * 0.8))
            elif kind == 1:  # a dot and a dash
                circle(draw, *place([(0, -0.6)], gx, gy, a, 0.02 * u)[0], 0.005 * u, fill=255)
                polyline(draw, place([(-0.6, 0.5), (0.6, 0.5)], gx, gy, a, 0.02 * u), lw * 0.7)
            else:  # two short strokes
                polyline(draw, place([(-0.5, -0.7), (-0.5, 0.7)], gx, gy, a, 0.02 * u), lw * 0.7)
                polyline(draw, place([(0.4, -0.7), (0.4, 0.2)], gx, gy, a, 0.02 * u), lw * 0.7)

    return supersample(body, w, h)


def draw_rune_cleric(key, w, h):
    def body(draw, img, k):
        u = w * k
        c = u / 2
        lw = 0.012 * u
        ring_line(draw, c, 0.47 * u, lw)
        for i in range(24):
            a = i / 24 * TAU
            inner = 0.36 if i % 2 == 0 else 0.41
            p0 = (c + math.sin(a) * 0.462 * u, c - math.cos(a) * 0.462 * u)  # the round cap ends on 0.47
            p1 = (c + math.sin(a) * inner * u, c - math.cos(a) * inner * u)
            polyline(draw, [p0, p1], lw * (1.2 if i % 2 == 0 else 0.9))
        # (2026-12-09, owner's rule: no real religious symbols; the flared cross went) a sun: a disc in a ring, twelve
        # long rays and twelve short ones between them, all alike so that no four of them stand out
        ring_line(draw, c, 0.3 * u, lw * 0.8)
        circle(draw, c, c, 0.075 * u, fill=255)
        ring_line(draw, c, 0.1 * u, lw * 0.8)
        for i in range(24):
            a = i / 24 * TAU
            if i % 2 == 0:
                ray = [(-0.018, -0.12), (0, -0.265), (0.018, -0.12)]
            else:
                ray = [(-0.01, -0.12), (0, -0.2), (0.01, -0.12)]
            draw.polygon(place(ray, c, c, a, u), fill=255)

    return supersample(body, w, h)


def draw_magic_circle(key, w, h):
    rng = rng_for(key)

    def body(draw, img, k):
        u = w * k
        c = u / 2
        thick, thin = 0.012 * u, 0.006 * u
        for r, lw in ((0.47, thick), (0.445, thin), (0.36, thick), (0.2, thin)):
            ring_line(draw, c, r * u, lw)
        squares = []
        for s in range(2):
            pts = []
            for i in range(4):
                a = i / 4 * TAU + s * math.pi / 4 + math.pi / 4
                pts.append((c + math.sin(a) * 0.36 * u, c - math.cos(a) * 0.36 * u))
            squares.append(pts)
            polyline(draw, pts + [pts[0]], thin * 1.4)
        # points where the two squares cross (an eight-pointed star): on the circle 0.36 * cos(45°/2) / cos(...)
        rin = 0.36 * math.cos(math.pi / 4) / math.cos(math.pi / 8)
        for i in range(8):
            a = (i + 0.5) / 8 * TAU
            circle(draw, c + math.sin(a) * rin * u, c - math.cos(a) * rin * u, 0.009 * u, fill=255)
        for i in range(4):
            a = i / 4 * TAU
            circle(draw, c + math.sin(a) * 0.36 * u, c - math.cos(a) * 0.36 * u, 0.012 * u, fill=255)
        for i in range(32):
            a = (i + 0.5) / 32 * TAU
            gx, gy = c + math.sin(a) * 0.4025 * u, c - math.cos(a) * 0.4025 * u
            stroke = FUTHARK[rng.randrange(len(FUTHARK))]
            for line in stroke:
                polyline(draw, place(line, gx, gy, a, 0.016 * u), thin)
        circle(draw, c, c, 0.05 * u, outline=255, width=thin)

    return supersample(body, w, h, 2)


# Beams and trails (U along the beam) ----------------------------------------------------------------------------------


def wrap_draw(w, h, k, fn):
    """Draws fn(draw, offset_x, k) three times side by side (offsets -w, 0, w in supersampled pixels) on a 3w canvas
    and returns the middle third scaled down: a texture that tiles along U."""
    big = canvas(w * k * 3, h * k)
    draw = ImageDraw.Draw(big)
    for i in range(3):
        fn(draw, i * w * k, k)
    small = big.resize((w * 3, h), Image.Resampling.LANCZOS)
    return small


def middle(img3):
    w3, h = img3.size
    w = w3 // 3
    return img3.crop((w, 0, 2 * w, h))


def wrap_glow(img3, radius):
    return blur(img3, radius)


def draw_beam_lightning(key, w, h):
    rng = rng_for(key)
    steps = rng.randint(12, 16)
    pts = [(0.0, 0.5)]
    for i in range(1, steps):
        pts.append((i / steps, 0.5 + rng.uniform(-0.28, 0.28)))
    pts.append((1.0, 0.5))
    branches = []
    for _ in range(rng.randint(1, 2)):
        j = rng.randrange(2, steps - 2)
        x, y = pts[j]
        branch = [(x, y)]
        ang = rng.uniform(-0.9, 0.9)
        for _ in range(3):
            x += 0.05
            y += math.sin(ang) * 0.08 + rng.uniform(-0.04, 0.04)
            branch.append((x, max(0.14, min(0.86, y))))
        branches.append(branch)

    def lines(width, alpha):
        def fn(draw, off, k):
            for line, wd in [(pts, width)] + [(b, width * 0.6) for b in branches]:
                polyline(draw, [(off + x * w * k, y * h * k) for x, y in line], wd * k, fill=alpha)

        return wrap_draw(w, h, 4, fn)

    core = lines(3, 255)
    halo = blur(lines(10, 102), 4)
    return multiply(middle(lighter(core, halo)), edge_window(w, h, 0, 0.03))


def draw_beam_holy(key, w, h):
    rng = rng_for(key)
    sigma = 0.18
    streaks = []
    for _ in range(rng.randint(10, 14)):
        streaks.append((rng.uniform(0, 1), rng.uniform(0.3, 0.9), rng.uniform(0.3, 0.7), rng.uniform(0.2, 0.6),
                        rng.uniform(0.6, 1.4)))

    def fn(x, y):
        u, v = x / w, y / h
        a = 0.6 * math.exp(-0.5 * ((v - 0.5) / sigma) ** 2)
        for start, length, row, bright, thick in streaks:
            du = (u - start) % 1.0
            if du < length:
                fade = math.sin(math.pi * du / length)
                a += bright * fade * (1 - smoothstep(0, thick / h, abs(v - row) - 0.5 / h))
        return min(1.0, a) * smoothstep(0.02, 0.1, min(v, 1 - v))

    return field(w, h, fn)


def draw_beam_arcane(key, w, h):
    amp = 0.25

    def fn(draw, off, k):
        for phase in (0, math.pi):
            pts = []
            for i in range(129):
                u = i / 128
                pts.append((off + u * w * k, (0.5 + amp * math.sin(u * TAU * 2 + phase)) * h * k))
            polyline(draw, pts, 4 * k)
        for i in range(8):
            u = i / 8
            circle(draw, off + u * w * k, 0.5 * h * k, 3 * k, fill=255)

    core = wrap_draw(w, h, 4, fn)
    halo = scale(blur(core, 5), 0.6)
    return multiply(middle(lighter(core, halo)), edge_window(w, h, 0, 0.03))


def draw_beam_poison(key, w, h):
    rng = rng_for(key)
    noise = noise_sampler(value_noise(rng, w, h, 8, 3), w, h)
    bubbles = [(rng.uniform(0, 1), rng.uniform(0.38, 0.62), rng.uniform(4, 9)) for _ in range(rng.randint(8, 12))]

    def band(x, y):
        u, v = x / w, y / h
        centre = 0.5 + 0.1 * math.sin(u * TAU)
        half = 0.2 + 0.08 * (noise(x, y) - 0.5) * 2
        d = abs(v - centre) / half
        return 0.55 * (1 - smoothstep(0.75, 1.0, d))

    base = field(w, h, band)

    def bub(draw, off, k):
        for u, v, r in bubbles:
            circle(draw, off + u * w * k, v * h * k, r * k, fill=60)
            circle(draw, off + u * w * k, v * h * k, r * k, outline=255, width=1.5 * k)

    rings = middle(wrap_draw(w, h, 4, bub))
    return multiply(lighter(base, rings), edge_window(w, h, 0, 0.03))


def draw_trail_soft(key, w, h):
    def fn(x, y):
        u, v = x / w, y / h
        across = math.exp(-0.5 * ((v - 0.5) / 0.17) ** 2) * smoothstep(0.02, 0.08, min(v, 1 - v))
        return across * (1 - u**1.3)

    return field(w, h, fn)


def draw_trail_streak(key, w, h):
    rng = rng_for(key)
    lines = []
    for _ in range(rng.randint(14, 20)):
        v = 0.1 + 0.8 * rng.random() ** 1.8  # denser near V = 0 (the weapon's tip)
        lines.append((v, rng.uniform(0.3, 1.0), rng.uniform(1, 3)))

    def body(draw, img, k):
        for v, length, thick in lines:
            steps = 24
            for i in range(steps):
                u0, u1 = i / steps * length, (i + 1) / steps * length
                alpha = int(255 * (1 - u0 / length) * (1 - 0.5 * v))
                draw.line([(u0 * w * k, v * h * k), (u1 * w * k, v * h * k)], fill=alpha, width=max(1, int(thick * k)))

    return multiply(supersample(body, w, h), edge_window(w, h, 0, 0.03))


# The list (fixed order; new textures at the end) ----------------------------------------------------------------------

# key, file, w, h, kind, grid, frames, wrap, draw

# W05-W07: the class pass (bolder arcs, debris, dust rings, impact stars, rays, a whirl, leaves) -------------------


def slash_bold(key, w, h, span, inner, outer):
    """A painted swoosh: a thick hot leading edge, a body fading to the tail with wispy streaks broken by noise."""
    rng = rng_for(key)
    half = math.radians(span / 2)
    noise = noise_sampler(value_noise(rng, w, h, 5, 3), w, h)
    wisps = [(rng.uniform(0.15, 0.95), rng.uniform(0.25, 0.75), rng.uniform(0.006, 0.014)) for _ in range(9)]

    def fn(x, y):
        dx, dy = x / w - 0.5, y / h - 0.5
        r = math.hypot(dx, dy)
        if r < inner - 0.02 or r > outer + 0.01:
            return 0.0
        # the same frame as slash(): 0 = forward along +U, the leading edge at the +V side
        phi = math.atan2(-dy, dx)
        if abs(phi) > half:
            return 0.0
        s = (half - phi) / (2 * half)  # 1 at the leading edge, 0 at the tail
        band = (r - inner) / (outer - inner)  # 0 inner, 1 outer
        px = 1 / w
        # the blade's edge: bright and thick on the outside, thinning towards the tail
        thick = 0.18 + 0.55 * s**1.5
        rim = 1 - smoothstep(1 - 1.5 * px / (outer - inner), 1.0, band)
        edge = smoothstep(1 - thick, 1 - thick * 0.35, band) * rim
        body = (0.25 + 0.45 * band) * s**1.2 * rim
        streak = 0.0
        for start, pos, width in wisps:
            if s > start:
                continue
            streak = max(streak, 0.5 * (1 - smoothstep(0, width, abs(band - pos))) * (s / start) ** 0.6)
        n = noise(x, y)
        tail_break = smoothstep(0.0, 0.35, s + (n - 0.5) * 0.35)
        lead = smoothstep(0, 0.025, 1 - s)
        inner_soft = smoothstep(-0.05, 0.25, band)
        a = max(edge * (0.55 + 0.45 * s), body * (0.6 + 0.4 * n), streak * (0.5 + 0.5 * n))
        return a * tail_break * lead * inner_soft

    return blur(field(w, h, fn), 0.8)


def draw_slash_bold(key, w, h):
    return slash_bold(key, w, h, 190, 0.22, 0.465)


def draw_slash_bold_narrow(key, w, h):
    return slash_bold(key, w, h, 120, 0.28, 0.465)


DEBRIS_FRAMES = 16


def draw_debris(key, w, h):
    """16 different rock chips (a random frame per particle): jagged polygons with a lighter and a darker facet."""
    rng = rng_for(key)
    fs = w // 4
    frames = []
    for _ in range(DEBRIS_FRAMES):
        n = rng.randint(5, 8)
        pts = []
        for j in range(n):
            a = j / n * TAU + rng.uniform(-0.25, 0.25)
            r = rng.uniform(0.22, 0.38)
            pts.append((0.5 + math.cos(a) * r * rng.uniform(0.8, 1.1), 0.5 + math.sin(a) * r * 0.85))
        facet = rng.randint(0, n - 1)
        off = rng.uniform(-0.05, 0.05)

        def body(draw, img, k, pts=pts, facet=facet, off=off):
            unit = fs * k
            world = [(x * unit, y * unit) for x, y in pts]
            m = len(world)
            draw.polygon(world, fill=185)
            c = ((0.5 + off) * unit, 0.5 * unit)
            draw.polygon([c, world[facet], world[(facet + 1) % m]], fill=255)
            draw.polygon([c, world[(facet + 2) % m], world[(facet + 3) % m]], fill=140)

        frames.append(supersample(body, fs, fs))
    return grid(frames, 4, fs)


def draw_dust_ring(key, w, h):
    """A ring of dust rolling outwards (a ground image): a soft noisy band, thicker inside, lumpy in tufts."""
    rng = rng_for(key)
    noise = noise_sampler(value_noise(rng, w, h, 7, 4), w, h)
    tufts = rng.randint(9, 13)
    phase = rng.uniform(0, TAU)
    rim_noise = value_noise(rng, 256, 1, 9, 3)

    def rim(a):
        return rim_noise[int((a % TAU) / TAU * 256) % 256]

    def fn(x, y):
        dx, dy = x / w - 0.5, y / h - 0.5
        r = math.hypot(dx, dy)
        if r > 0.47:
            return 0.0
        a = math.atan2(dy, dx)
        # irregular tufts: two waves and the noise along the rim
        lump = clamp01(0.5 + 0.3 * math.sin(a * tufts + phase) + 0.25 * math.sin(a * 5 - phase * 2)
                       + 0.35 * (rim(a) - 0.5))
        outer = 0.4 + 0.035 * lump
        band = smoothstep(0.22, outer - 0.06, r) * (1 - smoothstep(outer - 0.03, outer + 0.015, r))
        return band * (0.35 + 0.65 * noise(x, y)) * (0.7 + 0.3 * lump) * (1 - smoothstep(0.44, 0.47, r))

    return blur(field(w, h, fn), 1.5)


def draw_hit_star(key, w, h):
    """An impact burst: 7 uneven spikes round a small soft core (less white than the star)."""
    rng = rng_for(key)
    spikes = [(i / 7 * TAU + rng.uniform(-0.25, 0.25), rng.uniform(0.3, 0.46), rng.uniform(0.05, 0.085))
              for i in range(7)]

    def rays(draw, img, k):
        cx, cy = w * k / 2, h * k / 2
        for angle, length, base in spikes:
            L, half = length * w * k, base * w * k / 2
            pts = [(0, -half), (L, 0), (0, half), (-half * 0.6, 0)]
            c, s_ = math.cos(angle), math.sin(angle)
            draw.polygon([(cx + x * c - y * s_, cy + x * s_ + y * c) for x, y in pts], fill=235)

    ray_img = blur(supersample(rays, w, h), 1.2)

    def core(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5)
        return 0.9 * math.exp(-((r / 0.12) ** 2) * 2.0)

    def fade(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5)
        return 1 - smoothstep(0.12, 0.47, r) * 0.65

    out = multiply(lighter(ray_img, field(w, h, core)), field(w, h, fade))
    return multiply(out, edge_window(w, h, 0.025, 0.025))


def draw_rays(key, w, h):
    """Rays of light from a centre (holy light, a war cry): many thin rays of uneven length round a soft core."""
    rng = rng_for(key)
    count = 22
    spokes = [(i / count * TAU + rng.uniform(-0.08, 0.08), rng.uniform(0.25, 0.46), rng.uniform(0.012, 0.03),
               rng.uniform(0.5, 1)) for i in range(count)]

    def body(draw, img, k):
        cx, cy = w * k / 2, h * k / 2
        for angle, length, base, bright in spokes:
            L, half = length * w * k, base * w * k / 2
            pts = [(0.04 * w * k, -half), (L, 0), (0.04 * w * k, half)]
            c, s_ = math.cos(angle), math.sin(angle)
            draw.polygon([(cx + x * c - y * s_, cy + x * s_ + y * c) for x, y in pts], fill=int(255 * bright))

    ray_img = blur(supersample(body, w, h, 2), 2)

    def fade(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5)
        return (1 - smoothstep(0.08, 0.47, r)) ** 1.2

    def core(x, y):
        r = math.hypot(x / w - 0.5, y / h - 0.5)
        return 0.7 * math.exp(-((r / 0.1) ** 2) * 2.0)

    out = lighter(multiply(ray_img, field(w, h, fade)), field(w, h, core))
    return multiply(out, edge_window(w, h, 0.025, 0.025))


def draw_swirl(key, w, h):
    """A whirlwind seen from above (a ground image): five streaks spiralling round the centre, bright at the head."""
    rng = rng_for(key)
    noise = noise_sampler(value_noise(rng, w, h, 6, 3), w, h)

    def fn(x, y):
        dx, dy = x / w - 0.5, y / h - 0.5
        r = math.hypot(dx, dy)
        if r > 0.47 or r < 0.12:
            return 0.0
        a = math.atan2(dy, dx)
        best = 0.0
        for arm in range(5):
            target = arm / 5 * TAU + (r - 0.12) * 7.0
            d = (a - target) % TAU
            if d < 0.95:
                best = max(best, (1 - d / 0.95) ** 2.2)
        band = smoothstep(0.12, 0.2, r) * (1 - smoothstep(0.4, 0.47, r))
        return best * band * (0.55 + 0.45 * noise(x, y))

    return blur(field(w, h, fn), 1.2)


LEAF_FRAMES = 4


def draw_leaf(key, w, h):
    """Four leaves (a random frame per particle): a pointed leaf with a midrib, some a little curled."""
    rng = rng_for(key)
    fs = w // 2
    frames = []
    for _ in range(LEAF_FRAMES):
        bend = rng.uniform(-0.08, 0.08)
        width = rng.uniform(0.13, 0.2)

        def body(draw, img, k, bend=bend, width=width):
            unit = fs * k
            left, right = [], []
            for j in range(21):
                t = j / 20
                y = 0.1 + 0.8 * t
                x = 0.5 + bend * math.sin(math.pi * t)
                half = width * math.sin(math.pi * t) ** 0.8
                left.append(((x - half) * unit, y * unit))
                right.append(((x + half) * unit, y * unit))
            draw.polygon(left + list(reversed(right)), fill=215)
            rib = [((0.5 + bend * math.sin(math.pi * j / 20)) * unit, (0.1 + 0.8 * j / 20) * unit) for j in range(21)]
            draw.line(rib, fill=255, width=max(1, int(0.02 * unit)))

        frames.append(supersample(body, fs, fs))
    return grid(frames, 2, fs)


# 2026-12-12 (owner: every aura, trail and weapon effect distinctive): single images for the cosmetic effects (Data/
# CosmeticStyles). The wardrobe's preview draws particles as still decals, so a flipbook cannot stand in there.
def draw_snowflake(key, w, h):
    """A six-armed snowflake with two pairs of side branches on every arm."""
    _ = rng_for(key)

    def body(draw, img, k):
        u = w * k
        c = u / 2
        lw = 0.045 * u
        for i in range(6):
            a = i / 6 * TAU
            polyline(draw, place([(0, 0), (0, -0.42)], c, c, a, u), lw)
            for at, arm in ((-0.2, 0.13), (-0.31, 0.09)):
                for side in (-1, 1):
                    polyline(draw, place([(0, at), (side * arm * 0.8, at - arm)], c, c, a, u), lw * 0.8)
        circle(draw, c, c, 0.07 * u, fill=255)

    return supersample(body, w, h)


def draw_petal(key, w, h):
    """One rose petal: round at the top narrowing to a point, a faint crease down the middle."""
    _ = rng_for(key)

    def body(draw, img, k):
        u = w * k
        draw.ellipse((0.2 * u, 0.1 * u, 0.8 * u, 0.62 * u), fill=235)
        draw.polygon([(0.23 * u, 0.48 * u), (0.77 * u, 0.48 * u), (0.5 * u, 0.92 * u)], fill=235)
        draw.line([(0.5 * u, 0.3 * u), (0.5 * u, 0.8 * u)], fill=190, width=max(1, int(0.015 * u)))

    return blur(supersample(body, w, h), 1)


def draw_leaf_one(key, w, h):
    """One pointed leaf with a midrib (a single image of the leaf flipbook)."""
    _ = rng_for(key)

    def body(draw, img, k):
        unit = w * k
        left, right = [], []
        for j in range(25):
            t = j / 24
            y = 0.08 + 0.84 * t
            x = 0.5 + 0.05 * math.sin(math.pi * t)
            half = 0.2 * math.sin(math.pi * t) ** 0.8
            left.append(((x - half) * unit, y * unit))
            right.append(((x + half) * unit, y * unit))
        draw.polygon(left + list(reversed(right)), fill=215)
        rib = [((0.5 + 0.05 * math.sin(math.pi * j / 24)) * unit, (0.08 + 0.84 * j / 24) * unit) for j in range(25)]
        draw.line(rib, fill=255, width=max(1, int(0.022 * unit)))
        for j in range(3, 21, 4):
            t = j / 24
            x0, y0 = rib[j]
            half = 0.16 * math.sin(math.pi * t) ** 0.8 * unit
            for side in (-1, 1):
                draw.line([(x0, y0), (x0 + side * half, y0 - 0.06 * unit)], fill=255, width=max(1, int(0.01 * unit)))

    return supersample(body, w, h)


def draw_flame(key, w, h):
    """One flame tongue pointing up with a bright core (a still of the fire flipbook)."""
    rng = rng_for(key)
    n = noise_sampler(value_noise(rng, w, h, 4, 2), w, h)

    def fn(x, y):
        u, v = x / w - 0.5, y / h
        t = (v - 0.06) / 0.86
        if t <= 0 or t >= 1:
            return 0.0
        half = 0.3 * (t ** 0.75 if t < 0.74 else math.sqrt(max(0.0, 1 - ((t - 0.74) / 0.26) ** 2)) * 0.8 ** 0.75)
        sway = 0.06 * (1 - t) * math.sin(t * 7)
        d = abs(u - sway) / max(0.001, half)
        f = 1 - d - (n(x, y) - 0.5) * 0.5 * (1 - 0.5 * t)
        return max(smoothstep(0.35, 0.5, f), 0.55 * smoothstep(0.0, 0.1, f))

    return blur(field(w, h, fn), 2)


def draw_laurel(key, w, h):
    """A laurel sprig: a gently bent stem with pairs of narrow leaves and one at the tip."""
    _ = rng_for(key)

    def body(draw, img, k):
        u = w * k
        stem = [((0.5 + 0.1 * math.sin(math.pi * t)) * u, (0.88 - 0.68 * t) * u) for t in [j / 20 for j in range(21)]]
        draw.line(stem, fill=255, width=max(1, int(0.025 * u)))
        leaf = [(math.sin(t / 10 * math.pi) * 0.22, -t / 10) for t in range(11)]
        leaf += [(-x, y) for x, y in reversed(leaf)]
        for j in (4, 8, 12, 16):
            x0, y0 = stem[j]
            for side in (-1, 1):
                draw.polygon(place(leaf, x0, y0, side * 0.85, 0.19 * u), fill=230)
        x0, y0 = stem[-1]
        draw.polygon(place(leaf, x0, y0 + 0.02 * u, 0.15, 0.15 * u), fill=230)

    return supersample(body, w, h)


# 2026-12-23: the shadow ribbons (Data/CosmeticStyles `ribbons`): half a ribbon, whole at U = 0 (its middle, where the
# other half is laid the other way round) and torn to strands towards U = 1 (its end); +V = the side away from the feet.
SHADOW_STRANDS = (  # its middle at U = 0 and at its end, half its width, how far it goes, how dense
    (0.66, 0.80, 0.17, 0.99, 1.0),
    (0.50, 0.52, 0.19, 0.84, 1.0),
    (0.35, 0.24, 0.15, 0.95, 0.9),
    (0.57, 0.67, 0.12, 0.94, 0.85),
)


def draw_mist(key, w, h):
    """Cold breath pouring down: torn strands hanging from a soft top, thinner and more ragged to the bottom."""
    rng = rng_for(key)
    torn = noise_sampler(value_noise(rng, w, h, 14, 3), w, h)
    fine = noise_sampler(value_noise(rng, w, h, 34, 2), w, h)
    # (centre at the top, at the bottom, half width, where it ends, density)
    strands = [(0.5, 0.44, 0.13, 0.97, 0.8), (0.37, 0.24, 0.085, 0.8, 0.7), (0.64, 0.7, 0.095, 0.88, 0.75),
               (0.45, 0.58, 0.07, 0.72, 0.6), (0.74, 0.86, 0.05, 0.62, 0.5), (0.28, 0.12, 0.045, 0.58, 0.5)]

    def fn(x, y):
        u, v, clear = x / w, y / h, 1.0
        for i, (c0, c1, half, reach, dense) in enumerate(strands):
            s = (v - 0.05) / (reach - 0.05)
            if not 0 < s < 1:
                continue
            c = c0 + (c1 - c0) * s**1.3 + 0.03 * math.sin(6 * s + 1.9 * i) * s
            wide = half * (0.5 + 0.9 * smoothstep(0, 0.35, s)) * (1 - s**2) ** 0.8
            rag = (torn(x * 1.6 % w, (y * 0.45 + 60 * i) % h) - 0.5) * 0.16 * smoothstep(0.05, 0.6, s)
            deep = wide + rag - abs(u - c)
            hole = smoothstep(0.2, 0.55, fine(x, (y * 0.5 + 40 * i) % h) + 0.25 * (1 - s))
            clear *= 1 - smoothstep(0, 0.07, deep) * dense * hole * smoothstep(0, 0.22, s) * (1 - 0.65 * s)
        return 1 - clear

    return multiply(blur(field(w, h, fn), 1.6), edge_window(w, h, 0.05, 0.03))


def stretched(noise, times):
    """The noise drawn out along U `times` over, without its steps."""

    def at(x, y):
        x = x / times
        near, part = math.floor(x), x - math.floor(x)
        low, high = math.floor(y), y - math.floor(y)
        a, b = (noise(near, low + i) * (1 - part) + noise(near + 1, low + i) * part for i in (0, 1))
        return a + (b - a) * high

    return at


def shadow_strands(w, h):
    rng = rng_for("shadowBody")  # one shape under both textures
    streak = stretched(noise_sampler(value_noise(rng, w, h, 24, 3), w, h), 4.5)
    fine = stretched(noise_sampler(value_noise(rng, w, h, 40, 2), w, h), 3)

    def strands(x, y):
        """Every strand here: (how deep inside it, its half width, its density)."""
        u, v = x / w, y / h
        out = []
        for i, (c0, c1, half, reach, dense) in enumerate(SHADOW_STRANDS):
            if u >= reach:
                continue
            s = u / reach
            c = c0 + (c1 - c0) * smoothstep(0.15, 1.1, u) + 0.022 * math.sin(5.5 * u + 2.1 * i) * smoothstep(0, 0.4, u)
            wide = half * (1 - s**2.4) ** 0.8
            ragged = (fine(x + 110 * i, y * 0.6) - 0.5) * 0.1 * smoothstep(0.05, 0.5, u) * min(1, wide / 0.05)
            out.append((wide + ragged - abs(v - c), wide, dense, v - c, s))
        return out

    return streak, strands


def draw_shadow_body(key, w, h):
    streak, strands = shadow_strands(w, h)

    def fn(x, y):
        a = 0.0
        n = streak(x, y)
        for deep, wide, dense, side, s in strands(x, y):
            soft = 0.035 if side > 0 else 0.1  # the side at the legs melts away
            edge = smoothstep(0, min(soft, 0.9 * wide + 1e-4), deep)
            a = max(a, edge * dense * (1 - 0.6 * s**2.2) * (0.76 + 0.46 * n))
        return min(a, 0.93)

    return multiply(blur(field(w, h, fn), 0.7), edge_window(w, h, 0, 0.03))


def draw_shadow_rim(key, w, h):
    _streak, strands = shadow_strands(w, h)
    rng = rng_for(key)
    along = noise_sampler(value_noise(rng, w, h, 14, 2), w, h)
    smoke = stretched(noise_sampler(value_noise(rng, w, h, 40, 2), w, h), 6)

    def fn(x, y):
        a = 0.0
        n = smoke(x, y + 5 * math.sin(x / w * 7))
        for i, (deep, wide, _dense, side, s) in enumerate(strands(x, y)):
            here, gap = along(x * 1.3, 11 + 40 * i), along(x + 200, 23 + 40 * i)
            whole = smoothstep(0.32, 0.55, gap)  # broken where it is low
            inside = smoothstep(0, 0.05, deep)
            # a paler smoke through the dark: the third tone
            a = max(a, 0.34 * inside * smoothstep(0.55, 0.75, n) * (1 - 0.8 * s))
            power = (1.0, 0, 0, 0.3)[i] if side > 0 else (0, 0, 0.2, 0)[i]
            if power == 0 or deep < -0.03:
                continue
            thick = (0.04 + 0.13 * here**1.5) * (1 - 0.5 * s)
            line = smoothstep(-0.012, 0.008, deep) * (1 - smoothstep(0.1 * thick, thick, deep)) ** 1.4
            glow = 0.3 * math.exp(-((deep / 0.03) ** 2))
            a = max(a, power * whole * (1 - 0.55 * s**2) * max(line, glow))
        return a

    return multiply(blur(field(w, h, fn), 0.6), edge_window(w, h, 0, 0.03))


FOIL_SHAPES, FOIL_STEPS = 4, 16  # the flakes of the sheet; the steps of one half-turn (edge-on, face-on, edge-on)
FOIL_LIGHT = (0xFF, 0xF6, 0xD0)  # the flash; the game tints the painted sheet with it (Data/VfxTextures `painted`)
FOIL_RAMP = (  # the metal from its shaded folds to its lit planes
    (0.0, (0x8A, 0x64, 0x20)),
    (0.35, (0xB8, 0x8C, 0x3C)),
    (0.6, (0xD9, 0xB2, 0x5A)),
    (1.0, (0xE8, 0xC4, 0x68)),
)
# Scraps torn from a leaf of foil, in units of the half length, counter-clockwise: the first side is the leaf's own
# straight edge, the rest is torn, with two or three deep tears (never even teeth: that reads as a maple leaf). `folds`:
# a point, the direction of the crease in degrees, its height; `curl` bends the length.
FOIL_FLAKES = (
    {
        "edge": ((-0.44, 0.8), (-0.52, -0.62), (-0.2, -0.93), (0.1, -0.86), (0.06, -0.42), (0.36, -0.74), (0.58, -0.36),
                 (0.5, 0.1), (0.24, 0.16), (0.62, 0.4), (0.46, 0.78), (0.1, 0.94)),
        "folds": ((0.05, 0.1, 62, 0.42), (-0.2, -0.35, 8, -0.3), (0.2, 0.5, 140, 0.26)),
        "curl": 0.3,
    },
    {
        "edge": ((0.3, -0.9), (0.56, 0.7), (0.2, 0.95), (0.08, 0.5), (-0.16, 0.84), (-0.5, 0.52), (-0.42, 0.02),
                 (-0.6, -0.3), (-0.34, -0.8), (-0.04, -0.72)),
        "folds": ((0.0, 0.0, 105, 0.4), (0.1, 0.35, 28, 0.3), (-0.1, -0.45, 165, -0.28)),
        "curl": -0.32,
    },
    {
        "edge": ((-0.5, -0.76), (0.42, -0.9), (0.5, -0.5), (0.16, -0.26), (0.56, -0.12), (0.52, 0.42), (0.3, 0.92),
                 (-0.02, 0.86), (-0.08, 0.42), (-0.36, 0.7), (-0.56, 0.24), (-0.46, -0.2)),
        "folds": ((0.0, 0.1, 78, -0.42), (0.1, -0.3, 150, 0.46), (-0.1, 0.4, 20, 0.4)),
        "curl": 0.26,
    },
    {
        "edge": ((-0.34, 0.9), (-0.5, -0.5), (-0.3, -0.92), (0.02, -0.6), (0.2, -0.94), (0.5, -0.66), (0.44, -0.1),
                 (0.6, 0.3), (0.36, 0.56), (0.14, 0.38), (0.2, 0.86)),
        "folds": ((0.0, -0.05, 48, 0.38), (0.15, -0.4, 100, -0.32), (-0.15, 0.45, 160, 0.3)),
        "curl": -0.28,
    },
)


def foil_edge(rng, corners, fine):
    """The outline as short steps: the first side straight, the torn ones frayed (a slow wander and fine crumbs)."""
    out = []
    for i, (x, y) in enumerate(corners):
        x2, y2 = corners[(i + 1) % len(corners)]
        length = math.hypot(x2 - x, y2 - y)
        n = max(2, int(length / 0.045))
        drift = 0.0
        for j in range(n):
            t = j / n
            drift = 0.0 if i == 0 or j == 0 else 0.6 * drift + rng.uniform(-0.028, 0.028)
            out.append((x + (x2 - x) * t + (y2 - y) / length * drift, y + (y2 - y) * t - (x2 - x) / length * drift))
    for _ in range(fine):  # a bigger picture: the same outline in shorter steps
        out = [q for a, b in zip(out, out[1:] + out[:1]) for q in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))]
    return out


def foil_height(flake, x, y):
    z = flake["curl"] * (y * y - 0.35) + 0.026 * math.sin(9 * x + 4 * y) + 0.022 * math.sin(5 * x - 11 * y)
    for px, py, angle, lift in flake["folds"]:
        a = math.radians(angle)
        z -= lift * (math.sqrt(((x - px) * math.sin(a) - (y - py) * math.cos(a)) ** 2 + 0.0006) - 0.2)
    return z


def foil_ramp(v):
    for (a, low), (b, high) in zip(FOIL_RAMP, FOIL_RAMP[1:]):
        if v <= b:
            return mixed(low, high, (v - a) / (b - a))
    return FOIL_RAMP[-1][1]


def mixed(a, b, t):
    t = clamp01(t)
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def foil_flash(u):
    """How strongly a scrap catches the light at `u` of a half-turn: CosmeticStyles FLASH, just past face-on."""
    return max(0.0, min((u - 0.36) / 0.2, (0.76 - u) / 0.2))


def foil_frame(index, theta, size, flash, k=4):
    """The scrap `index` turned by `theta` round its long axis, `size` pixels, in the metal's own colours (divided by
    FOIL_LIGHT, the tint that brings them back). `flash` (0..1): the planes that face the light best go to FOIL_LIGHT,
    never more than 30% of what is seen; the rest stays gold. No outline: a lit torn rim, a shaded one opposite."""
    flake = FOIL_FLAKES[index]
    edge = foil_edge(rng_for(f"foil{index}"), flake["edge"], 0 if size <= 128 else 1 if size <= 256 else 2)
    u, rings = size * k, 16 if size <= 128 else 48 if size <= 256 else 120
    c, s = math.cos(theta), math.sin(theta)
    soft = 0.035 if size <= 256 else 0.1  # how gently the flash runs out
    light, half = (-0.42, 0.52, 0.74), (-0.226, 0.279, 0.933)

    def turned(x, y):
        z = foil_height(flake, x, y)
        return x * c + z * s, y, z * c - x * s

    def at(p):
        return (0.5 + p[0] * 0.45) * u, (0.5 - p[1] * 0.45) * u

    n = len(edge)
    mesh = [[turned(x * r / rings, y * r / rings) for x, y in edge] for r in range(rings + 1)]
    quads = []
    for r in range(rings):
        for i in range(n):
            j = (i + 1) % n
            p = (mesh[r][i], mesh[r + 1][i], mesh[r + 1][j], mesh[r][j])
            e, f = [p[2][m] - p[0][m] for m in range(3)], [p[3][m] - p[1][m] for m in range(3)]
            nx, ny, nz = e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]
            seen = abs(nz)
            side = (1 if nz >= 0 else -1) / (math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0)  # both sides shine
            nx, ny, nz = nx * side, ny * side, nz * side
            lit = nx * light[0] + ny * light[1] + nz * light[2]
            gloss = nx * half[0] + ny * half[1] + nz * half[2]
            quads.append((sum(q[2] for q in p), p, lit, gloss, seen))
    # the gloss from which a plane flashes: the best-turned 24% of the seen surface at the full flash
    total, room, level = sum(q[4] for q in quads), 0.0, 1.0
    for q in sorted(quads, key=lambda q: -q[3]):
        room += q[4]
        if room > 0.24 * flash * total:
            break
        level = q[3]
    quads.sort(key=lambda q: q[0])
    paint, alpha = Image.new("RGB", (u, u), (190, 150, 74)), canvas(u, u)
    dp, da = ImageDraw.Draw(paint), ImageDraw.Draw(alpha)

    def painted(col):
        return tuple(min(255, int(v / t * 255 + 0.5)) for v, t in zip(col, FOIL_LIGHT))

    for _, p, lit, gloss, _ in quads:
        col = foil_ramp(smoothstep(0.06, 0.8, lit))
        if flash > 0:
            col = mixed(col, FOIL_LIGHT, smoothstep(level - soft, level + 0.012, gloss) * min(1.0, 0.45 + 0.6 * flash))
        points = [at(q) for q in p]
        dp.polygon(points, fill=painted(col), outline=painted(col))
        da.polygon(points, fill=255)
    rng, ragged = rng_for(f"foil{index}rim"), 0.7
    for i in range(n):
        a, b = at(mesh[rings][i]), at(mesh[rings][(i + 1) % n])
        dx, dy = b[0] - a[0], b[1] - a[1]
        long = math.hypot(dx, dy) or 1.0
        # the outline runs counter-clockwise, so on the screen (y down) its outer side is (-dy, dx)
        toward = (-dy * light[0] - dx * light[1]) / long * (1 if c >= 0 else -1)
        ragged = min(1.0, max(0.35, ragged + rng.uniform(-0.25, 0.25)))
        if toward > 0.12:
            dp.line((a, b), fill=painted(mixed((0xE8, 0xC4, 0x68), FOIL_LIGHT, 0.35 + 0.5 * ragged)),
                    width=max(1, int(0.022 * u * ragged)))
        elif toward < -0.3:
            dp.line((a, b), fill=painted((0x8A, 0x64, 0x20)), width=max(1, int(0.012 * u * ragged)))
    small = (size, size)
    out = paint.resize(small, Image.Resampling.LANCZOS)
    out.putalpha(alpha.resize(small, Image.Resampling.LANCZOS))
    return out


def draw_foil(key, w, h):
    """Torn foil flakes tumbling: every half-turn starts and ends edge-on, where the next flake takes over unseen, so
    the sheet played over a particle's life is one flake turning (Data/CosmeticStyles `turns` = FOIL_SHAPES). The flash
    runs over a fold or two for 6-7 frames of each 16, every other one weaker."""
    fs = w // 8
    out = Image.new("RGBA", (w, h))
    for i in range(FOIL_SHAPES):
        for j in range(FOIL_STEPS):
            turn = (j + 0.5) / FOIL_STEPS
            f = i * FOIL_STEPS + j
            flash = foil_flash(turn) * (1 if i % 2 == 0 else 0.5)
            out.paste(foil_frame(i, (turn - 0.5) * math.pi, fs, flash), (f % 8 * fs, f // 8 * fs))
    return out


def draw_foil_one(key, w, h):
    """One foil flake face-on, its fold lit: the still of the foil flipbook (the wardrobe turns and dims it itself)."""
    return foil_frame(0, 0.19, w, 1.0)


# 2026-12-23: the trails with a shape of their own (Data/CosmeticStyles `walk`). A mark on the ground is a flat Beam laid
# along the run: +U = the way the character runs, so the toes of the paw look right.
PAW_PADS = (  # along the run, across it, half length, half width, turn: the four toes of a wolf, the inner two ahead
    (0.70, 0.385, 0.125, 0.073, -0.10),
    (0.70, 0.615, 0.125, 0.073, 0.10),
    (0.545, 0.215, 0.115, 0.070, -0.34),
    (0.545, 0.785, 0.115, 0.070, 0.34),
)
PAW_HEEL = ((0.30, 0.5, 0.150, 0.150), (0.215, 0.365, 0.095, 0.100), (0.215, 0.635, 0.095, 0.100), (0.38, 0.5, 0.115, 0.095))


def draw_paw(key, w, h):
    """A wolf's print pressed into the ground: a three-lobed pad, four long toes, claws ahead of them; the rim of every
    pad is brighter than its middle, so it reads as pressed in, not painted."""
    n = noise_sampler(value_noise(rng_for(key), w, h, 14, 3), w, h)

    def pad(x, y, cx, cy, a, b, turn=0.0):
        """How deep inside an oval: 1 in its middle, 0 on its edge."""
        dx, dy = rotate_point(x - cx, y - cy, -turn)
        return 1 - math.hypot(dx / a, dy / b * (1 + 0.35 * dx / a))  # a toe narrows ahead

    def fn(px, py):
        x, y = px / w, py / h
        best = 0.0
        heel = max(pad(x, y, *p) for p in PAW_HEEL)
        deeps = [(heel, 0.13)] + [(pad(x, y, *p), 0.075) for p in PAW_PADS]
        rough = (n(px, py) - 0.5) * 0.16
        for deep, unit in deeps:
            d = (deep + rough) * unit
            inside = smoothstep(-0.004, 0.012, d)
            rim = 1 - smoothstep(0.012, 0.045, d)
            best = max(best, inside * (0.42 + 0.58 * rim))
        for cx, cy, a, _b, turn in PAW_PADS:  # the claws: a short stroke ahead of every toe
            dx, dy = rotate_point(x - cx, y - cy, -turn)
            t = (dx - a - 0.014) / 0.105
            if 0 <= t <= 1:
                best = max(best, smoothstep(0, 0.008, 0.024 * (1 - t) ** 0.8 - abs(dy)))
        return best

    return multiply(blur(field(w, h, fn), 0.8), edge_window(w, h, 0.01, 0.01))


def draw_paw_shade(key, w, h):
    """The soft shadow a print lies in."""
    return scale(blur(draw_paw("paw", w, h), w * 0.022), 1.35)


def draw_aurora_curtain(key, w, h):
    """The curtain of an aurora, tiling along U: a sharp bright hem at the bottom, rays of light of uneven height rising
    from it and going out; the hem is white, the rays turn towards blue, so one tint gives two colours."""
    rng = rng_for("aurora")  # its key until 2026-12-24: the picture of the reviews
    waves = [(f, rng.uniform(0.5, 1) / f**0.35, rng.uniform(0, TAU)) for f in (2, 3, 5, 7, 11, 17, 23, 31)]
    slow = [(f, rng.uniform(0.6, 1), rng.uniform(0, TAU)) for f in (1, 2, 3, 5)]

    def mix(parts, u):
        return 0.5 + 0.5 * sum(a * math.cos(TAU * f * u + p) for f, a, p in parts) / sum(a for _, a, _ in parts) * 1.9

    ray = [clamp01(mix(waves, (x + 0.5) / w)) for x in range(w)]
    tall = [clamp01(mix(slow, (x + 0.5) / w)) for x in range(w)]
    mask, tint = canvas(w, h), Image.new("RGB", (w, h))
    a, c = mask.load(), tint.load()
    for y in range(h):
        v = (y + 0.5) / h
        for x in range(w):
            hem = 0.88 - 0.035 * math.sin(TAU * 2 * (x + 0.5) / w) * tall[x]
            up = (hem - v) / hem  # 0 at the hem, 1 at the top
            if up < 0:
                value = 1 - smoothstep(0, 0.07, -up)
            else:
                reach = 0.35 + 0.65 * tall[x]
                body = math.exp(-1.7 * up / reach) * (0.2 + 0.8 * ray[x] ** 1.5)
                line = math.exp(-((up / 0.045) ** 2))
                value = max(0.92 * body, line) * (1 - smoothstep(0.45, 0.97, up))
            a[x, y] = int(round(255 * clamp01(value)))
            t = smoothstep(0.02, 0.6, up)
            c[x, y] = tuple(int(round(255 * (1 + (q - 1) * t))) for q in (0.5, 0.62, 1.0))
    mask = multiply(wrap_blur(mask, 0.7), edge_window(w, h, 0, 0.04))
    return Image.merge("RGBA", (*tint.split(), mask))


TEXTURES = [
    ("glow", "glow.png", 256, 256, "particle", None, None, False, draw_glow),
    ("spark", "spark.png", 128, 128, "particle", None, None, False, draw_spark),
    ("star", "star.png", 256, 256, "particle", None, None, False, draw_star),
    ("smoke", "smoke.png", 1024, 1024, "particle", "4x4", 16, False, draw_smoke),
    ("fire", "fire.png", 1024, 1024, "particle", "4x4", 16, False, draw_fire),
    ("dust", "dust.png", 256, 256, "particle", None, None, False, draw_dust),
    ("slashWide", "slash_wide.png", 512, 512, "beam", None, None, False, draw_slash_wide),
    ("slashNarrow", "slash_narrow.png", 512, 512, "beam", None, None, False, draw_slash_narrow),
    ("ring", "ring.png", 512, 512, "beam", None, None, False, draw_ring),
    ("cracks", "cracks.png", 512, 512, "decal", None, None, False, draw_cracks),
    ("runeWarrior", "rune_warrior.png", 512, 512, "beam", None, None, False, draw_rune_warrior),
    ("runeHunter", "rune_hunter.png", 512, 512, "beam", None, None, False, draw_rune_hunter),
    ("runeMage", "rune_mage.png", 512, 512, "beam", None, None, False, draw_rune_mage),
    ("runeCleric", "rune_cleric.png", 512, 512, "beam", None, None, False, draw_rune_cleric),
    ("magicCircle", "magic_circle.png", 1024, 1024, "beam", None, None, False, draw_magic_circle),
    ("beamLightning", "beam_lightning.png", 256, 128, "beam", None, None, True, draw_beam_lightning),
    ("beamHoly", "beam_holy.png", 256, 128, "beam", None, None, True, draw_beam_holy),
    ("beamArcane", "beam_arcane.png", 256, 128, "beam", None, None, True, draw_beam_arcane),
    ("beamPoison", "beam_poison.png", 256, 128, "beam", None, None, True, draw_beam_poison),
    ("trailSoft", "trail_soft.png", 256, 64, "trail", None, None, False, draw_trail_soft),
    ("trailStreak", "trail_streak.png", 256, 64, "trail", None, None, False, draw_trail_streak),
    ("iceShard", "ice_shard.png", 256, 256, "particle", None, None, False, draw_ice_shard),
    ("poisonBubble", "poison_bubble.png", 1024, 1024, "particle", "4x4", 16, False, draw_poison_bubble),
    ("feather", "feather.png", 256, 256, "particle", None, None, False, draw_feather),
    ("darkSpark", "dark_spark.png", 128, 128, "particle", None, None, False, draw_dark_spark),
    # W05-W07
    ("slashBold", "slash_bold.png", 512, 512, "beam", None, None, False, draw_slash_bold),
    ("slashBoldNarrow", "slash_bold_narrow.png", 512, 512, "beam", None, None, False, draw_slash_bold_narrow),
    ("debris", "debris.png", 1024, 1024, "particle", "4x4", 16, False, draw_debris),
    ("dustRing", "dust_ring.png", 512, 512, "beam", None, None, False, draw_dust_ring),
    ("hitStar", "hit_star.png", 256, 256, "particle", None, None, False, draw_hit_star),
    ("rays", "rays.png", 512, 512, "particle", None, None, False, draw_rays),
    ("swirl", "swirl.png", 512, 512, "beam", None, None, False, draw_swirl),
    ("leaf", "leaf.png", 1024, 1024, "particle", "2x2", 4, False, draw_leaf),
    # 2026-12-12 cosmetic effects
    ("snowflake", "snowflake.png", 256, 256, "particle", None, None, False, draw_snowflake),
    ("petal", "petal.png", 256, 256, "particle", None, None, False, draw_petal),
    ("leafOne", "leaf_one.png", 256, 256, "particle", None, None, False, draw_leaf_one),
    ("flame", "flame.png", 256, 256, "particle", None, None, False, draw_flame),
    ("laurel", "laurel.png", 256, 256, "particle", None, None, False, draw_laurel),
    ("shadowBody", "shadow_body.png", 512, 128, "trail", None, None, False, draw_shadow_body),
    ("shadowRim", "shadow_rim.png", 512, 128, "trail", None, None, False, draw_shadow_rim),
    # 2026-12-23 the Golden Aura: painted in its own colours (folds, glints), tinted only by the light of its flash
    ("foil", "foil.png", 1024, 1024, "particle", "8x8", 64, False, draw_foil),
    ("foilOne", "foil_one.png", 256, 256, "particle", None, None, False, draw_foil_one),
    # 2026-12-23 the Ice Edge: mist pouring off the weapon
    ("mist", "mist.png", 256, 256, "particle", None, None, False, draw_mist),
    # 2026-12-23 the level-up scenes (Logic/LevelUpScene, levelup_textures.py)
    ("bandSoft", "band_soft.png", 128, 64, "beam", None, None, True, draw_band_soft),
    ("aurora", "aurora.png", 512, 256, "beam", None, None, True, draw_aurora),
    ("runeSign", "rune_sign.png", 256, 256, "particle", None, None, False, draw_rune_sign),
    ("frostStar", "frost_star.png", 512, 512, "particle", None, None, False, draw_frost_star),
    ("moonCrescent", "moon_crescent.png", 512, 512, "particle", None, None, False, draw_moon_crescent),
    ("moonHalf", "moon_half.png", 512, 512, "particle", None, None, False, draw_moon_half),
    ("moonFull", "moon_full.png", 512, 512, "particle", None, None, False, draw_moon_full),
    ("wolfHowl", "wolf_howl.png", 512, 512, "particle", None, None, False, draw_wolf_howl),
    ("fireTongue", "fire_tongue.png", 256, 256, "particle", None, None, False, draw_fire_tongue),
    ("corona", "corona.png", 512, 512, "beam", None, None, False, draw_corona),
    ("flowerPetal", "flower_petal.png", 256, 512, "particle", None, None, False, draw_flower_petal),
    ("runeSignB", "rune_sign_b.png", 256, 256, "particle", None, None, False, draw_rune_sign_b),
    ("runeSignC", "rune_sign_c.png", 256, 256, "particle", None, None, False, draw_rune_sign_c),
    ("frostArm", "frost_arm.png", 256, 512, "particle", None, None, False, draw_frost_arm),
    ("rime", "rime.png", 512, 512, "beam", None, None, False, draw_rime),
    ("lightShaft", "light_shaft.png", 256, 512, "particle", None, None, False, draw_light_shaft),
    ("voiceArc", "voice_arc.png", 256, 256, "beam", None, None, False, draw_voice_arc),
    ("wreath", "wreath.png", 512, 512, "beam", None, None, False, draw_wreath),
    ("scorch", "scorch.png", 512, 512, "beam", None, None, False, draw_scorch),
    ("auroraGround", "aurora_ground.png", 512, 512, "beam", None, None, False, draw_aurora_ground),
    ("oathRing", "oath_ring.png", 512, 512, "beam", None, None, False, draw_oath_ring),
    ("snowWind", "snow_wind.png", 512, 128, "beam", None, None, True, draw_snow_wind),
    ("snowWhirl", "snow_whirl.png", 512, 512, "beam", None, None, False, draw_snow_whirl),
    ("stormFlake", "storm_flake.png", 512, 512, "particle", None, None, False, draw_storm_flake),
    ("snowStreak", "snow_streak.png", 256, 64, "particle", None, None, False, draw_snow_streak),
    # 2026-12-23 the trails (Data/CosmeticStyles `walk`)
    ("paw", "paw.png", 256, 256, "beam", None, None, False, draw_paw),
    ("hotStep", "hot_step.png", 256, 256, "beam", None, None, False, trail_draw.draw_hot_step),
    ("auroraCurtain", "aurora_curtain.png", 512, 256, "beam", None, None, True, draw_aurora_curtain),
    ("pawShade", "paw_shade.png", 128, 128, "beam", None, None, False, draw_paw_shade),
    ("nightVeil", "night_veil.png", 512, 256, "beam", None, None, True, trail_draw.draw_night_veil),
    ("snowClot", "snow_clot.png", 128, 128, "particle", None, None, False, trail_draw.draw_snow_clot),
    ("meltPatch", "melt_patch.png", 256, 256, "beam", None, None, False, trail_draw.draw_melt_patch),
    ("springDrops", "spring_drops.png", 256, 256, "beam", None, None, False, trail_draw.draw_spring_drops),
    ("springCrocus", "spring_crocus.png", 256, 256, "beam", None, None, False, trail_draw.draw_spring_crocus),
    ("mistPool", "mist_pool.png", 256, 256, "beam", None, None, False, trail_draw.draw_mist_pool),
    ("mistShade", "mist_shade.png", 256, 256, "beam", None, None, False, trail_draw.draw_mist_shade),
    ("snowBand", "snow_band.png", 512, 256, "beam", None, None, True, trail_draw.draw_snow_band),
    ("snowWisp", "snow_wisp.png", 512, 256, "beam", None, None, False, trail_draw.draw_snow_wisp),
    ("snowGust", "snow_gust.png", 512, 256, "beam", None, None, False, trail_draw.draw_snow_gust),
    ("meltStream", "melt_stream.png", 512, 256, "beam", None, None, True, trail_draw.draw_melt_stream),
    ("mistRiver", "mist_river.png", 512, 256, "beam", None, None, True, trail_draw.draw_mist_river),
    ("sparkShard", "spark_shard.png", 256, 64, "beam", None, None, False, trail_draw.draw_spark_shard),
    ("starThread", "star_thread.png", 256, 64, "beam", None, None, False, trail_draw.draw_star_thread),
]


def render(entry):
    key, _file, w, h, _kind, _grid, _frames, _wrap, fn = entry
    mask = fn(key, w, h)
    assert mask.size == (w, h), f"{key}: drawn {mask.size}, expected {(w, h)}"
    return mask if mask.mode == "RGBA" else alpha_to_rgba(mask)


def frames_of(img, grid_name):
    n = int(grid_name.split("x")[0])
    fs = img.size[0] // n
    return [img.crop(((i % n) * fs, (i // n) * fs, (i % n + 1) * fs, (i // n + 1) * fs)) for i in range(n * n)]


def quality(entry, img):
    """Problems of a drawn texture (margin, seam, flipbook frames): a list of texts, empty when fine."""
    key, _file, _w, _h, kind, grid_name, _frames, wrap, _fn = entry
    problems = []
    parts = frames_of(img, grid_name) if grid_name else [img]
    along_u = wrap or kind == "trail"  # a trail starts at U = 0 by design
    for i, part in enumerate(parts):
        if not margin_ok(part, MARGIN, along_u):
            problems.append(f"{key}: touches the edge" + (f" (frame {i + 1})" if grid_name else ""))
    if wrap and not tile_check(img):
        problems.append(f"{key}: seam along U")
    return problems


def manifest_row(entry, img, custom=False, hash_value=None):
    key, file, w, h, kind, grid_name, frames, _wrap, _fn = entry
    return {
        "key": key,
        "file": file,
        "w": w,
        "h": h,
        "kind": kind,
        "grid": grid_name,
        "frames": frames,
        "hash": hash_value or pixel_hash(img),
        "custom": custom,
    }


def load_manifest():
    if not os.path.exists(MANIFEST):
        return None
    with open(MANIFEST, encoding="utf-8") as f:
        return json.load(f)


def write_manifest(rows):
    data = {"version": 1, "generator": "tools/vfx/make_textures.py", "textures": rows}
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def build(only):
    os.makedirs(OUT_DIR, exist_ok=True)
    old = load_manifest()
    old_rows = {r["key"]: r for r in (old or {}).get("textures", [])}
    rows = []
    problems = []
    for entry in TEXTURES:
        key, file = entry[0], entry[1]
        prev = old_rows.get(key)
        path = os.path.join(OUT_DIR, file)
        if prev and prev.get("custom"):
            rows.append(prev)
            print(f"  {key}: custom, kept")
            continue
        if only and key not in only:
            if prev:
                rows.append(prev)
                continue
        img = render(entry)
        problems += quality(entry, img)
        img.save(path, "PNG")
        rows.append(manifest_row(entry, img))
        print(f"  {key}: {file} {entry[2]}x{entry[3]}")
    write_manifest(rows)
    for p in problems:
        print("WARNING", p)
    return 0


def check():
    data = load_manifest()
    if not data:
        print("art/vfx/manifest.json is missing")
        return 1
    rows = {r["key"]: r for r in data.get("textures", [])}
    diffs = []
    keys = [r["key"] for r in data.get("textures", [])]
    if keys != [e[0] for e in TEXTURES]:
        diffs.append("manifest keys / order differ from TEXTURES")
    for entry in TEXTURES:
        key, file, w, h = entry[0], entry[1], entry[2], entry[3]
        row = rows.get(key)
        path = os.path.join(OUT_DIR, file)
        if not row:
            diffs.append(f"{key}: no manifest row")
            continue
        if not os.path.exists(path):
            diffs.append(f"{key}: {file} is missing")
            continue
        with Image.open(path) as f:
            on_disk = f.convert("RGBA")
        if on_disk.size != (w, h) or (row["w"], row["h"]) != (w, h):
            diffs.append(f"{key}: size {on_disk.size}, manifest {(row['w'], row['h'])}, generator {(w, h)}")
            continue
        if row.get("custom"):
            continue
        drawn = pixel_hash(render(entry))
        if drawn != row["hash"]:
            diffs.append(f"{key}: drawn hash {drawn} != manifest {row['hash']}")
        if pixel_hash(on_disk) != row["hash"]:
            diffs.append(f"{key}: {file} pixels differ from the manifest (rebuild, or mark it custom)")
    for d in diffs:
        print("DIFF", d)
    print(f"{len(TEXTURES)} textures, {len(diffs)} differences")
    return 1 if diffs else 0


TINTS = [(0xFF, 0x7A, 0x1A), (0x7F, 0xD4, 0xFF), (0xE8, 0xC2, 0x5A)]
CELL = 256


def checker(size):
    img = Image.new("RGB", (size, size), (24, 24, 28))
    d = ImageDraw.Draw(img)
    step = 16
    for y in range(0, size, step):
        for x in range(0, size, step):
            if (x // step + y // step) % 2:
                d.rectangle((x, y, x + step - 1, y + step - 1), fill=(34, 34, 40))
    return img


def fit(img, size):
    w, h = img.size
    f = min(size / w, size / h)
    return img.resize((max(1, int(w * f)), max(1, int(h * f))), Image.Resampling.LANCZOS)


def tinted(img, rgb):
    r, g, b = rgb
    a = img.getchannel("A")
    return Image.merge("RGBA", (Image.new("L", img.size, r), Image.new("L", img.size, g), Image.new("L", img.size, b), a))


def preview(path):
    blocks = []
    for i, entry in enumerate(TEXTURES):
        img = render(entry)
        cells = [img, tinted(img, TINTS[i % len(TINTS)])]
        if entry[5]:
            frames = frames_of(img, entry[5])
            cells += [frames[0], frames[len(frames) // 2 - 1], frames[-1]]
        blocks.append((entry[0], cells))
    per_row, block_cells, label = 2, 5, 18
    rows = (len(blocks) + per_row - 1) // per_row
    sheet = Image.new("RGB", (per_row * block_cells * CELL, rows * (CELL + label)), (12, 12, 14))
    d = ImageDraw.Draw(sheet)
    for i, (key, cells) in enumerate(blocks):
        bx = (i % per_row) * block_cells * CELL
        by = (i // per_row) * (CELL + label)
        d.text((bx + 4, by + 3), key, fill=(230, 230, 230))
        for j, cell in enumerate(cells):
            bg = checker(CELL)
            small = fit(cell, CELL)
            bg.paste(small, ((CELL - small.size[0]) // 2, (CELL - small.size[1]) // 2), small)
            sheet.paste(bg, (bx + j * CELL, by + label))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    sheet.save(path, "PNG")
    print(f"preview: {path}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Vaelthorn effect textures (S112)")
    parser.add_argument("--only", help="comma-separated keys to redraw")
    parser.add_argument("--check", action="store_true", help="compare drawn pixels with the manifest")
    parser.add_argument("--preview", help="write a preview sheet to this path")
    args = parser.parse_args()
    if args.check:
        return check()
    if args.preview:
        return preview(args.preview)
    only = set(args.only.split(",")) if args.only else None
    return build(only)


if __name__ == "__main__":
    sys.exit(main())
