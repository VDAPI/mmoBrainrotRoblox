# Icons of the effect cosmetics (owner 2026-12-12: "some are the same, every one must be distinctive"): every aura,
# trail and weapon effect drawn from its own layers (Data/CosmeticStyles, dumped by tools/icons/cosmetic_styles.luau)
# with the game's own effect textures (art/vfx), so an icon shows what the effect looks like in the game:
#   aura    a dark figure with the aura's particles round it (behind and in front of it), its rings on the ground
#           (an aura of turning scraps, `turns`: one big scrap across the tile, the figure only behind it)
#   trail   a running figure leaving the trail's particles on the ground behind it
#   weapon  a sword glowing in the effect's glow (Neon, Glass, Ice, ForceField) with its particles
# Opaque 512 px tiles (tools/icons/import_ui.py takes them as tiles, "kosmetyki" folder). Deterministic (seeded by id).
#   lune run tools/icons/cosmetic_styles.luau build/icons/cosmetic_styles.json
#   python3 tools/icons/make_cosmetic_icons.py build/icons/cosmetic_styles.json <out_dir> [--sheet preview.png]
import argparse
import json
import math
import os
import random
import sys
import zlib

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
VFX = os.path.join(ROOT, "art", "vfx")
sys.path.insert(0, os.path.join(ROOT, "tools", "vfx"))
from make_textures import FOIL_LIGHT, foil_frame  # noqa: E402
SIZE = 512
FILES = {
    "glow": "glow.png", "spark": "spark.png", "star": "star.png", "dust": "dust.png", "iceShard": "ice_shard.png",
    "feather": "feather.png", "dustRing": "dust_ring.png", "hitStar": "hit_star.png", "rays": "rays.png",
    "swirl": "swirl.png", "ring": "ring.png", "snowflake": "snowflake.png", "petal": "petal.png",
    "leafOne": "leaf_one.png", "flame": "flame.png", "laurel": "laurel.png",
}
STILL = {"fire": "flame", "smoke": "dust", "leaf": "leafOne", "debris": "dust"}
_cache = {}


def texture(key):
    key = STILL.get(key, key)
    if key not in _cache:
        img = Image.open(os.path.join(VFX, FILES.get(key, "glow.png"))).convert("RGBA")
        _cache[key] = img
    return _cache[key]


def rgb(hex_):
    h = hex_.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], dtype=np.float32)


class Canvas:
    def __init__(self, size):
        self.size = size
        self.img = np.zeros((size, size, 3), dtype=np.float32)

    def stamp(self, key, x, y, w, h, color, opacity, add, angle=0.0):
        """The texture `key` centred at (x, y) pixels, w x h big, tinted, additive or over."""
        if opacity <= 0.01 or w < 1.5 or h < 1.5:
            return
        tex = texture(key)
        iw, ih = max(2, int(w)), max(2, int(h))
        t = tex.resize((iw, ih), Image.Resampling.BILINEAR)
        if angle:
            t = t.rotate(math.degrees(angle), resample=Image.Resampling.BILINEAR, expand=True)
        a = np.asarray(t, dtype=np.float32)
        mask = a[:, :, 3] / 255 * (a[:, :, 0] / 255 * 0.5 + 0.5) * opacity
        th, tw = mask.shape
        x0, y0 = int(x - tw / 2), int(y - th / 2)
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        dx1, dy1 = min(self.size, x0 + tw), min(self.size, y0 + th)
        if dx1 <= dx0 or dy1 <= dy0:
            return
        m = mask[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0][:, :, None]
        region = self.img[dy0:dy1, dx0:dx1]
        if add:
            region += m * color[None, None, :] * 1.15
        else:
            region[:] = region * (1 - m) + m * color[None, None, :]

    def over(self, layer_rgb, alpha):
        a = alpha[:, :, None]
        self.img = self.img * (1 - a) + layer_rgb * a

    def add(self, layer_rgb, amount):
        self.img = self.img + layer_rgb * amount[:, :, None]

    def image(self):
        x = self.img
        # a soft shoulder instead of clipping: bright effects stay coloured
        x = 1 - np.exp(-x * 1.25)
        x = np.clip(x / (1 - math.exp(-1.25)), 0, 1)
        return Image.fromarray((x * 255 + 0.5).astype(np.uint8), "RGB")


def background(c, color, color2):
    s = c.size
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) / s
    r = np.sqrt((xx - 0.5) ** 2 + (yy - 0.45) ** 2)
    tint = (color * 0.6 + color2 * 0.4)
    base = np.array([0.045, 0.04, 0.055], dtype=np.float32)
    glow = np.clip(1 - r / 0.62, 0, 1) ** 1.6
    c.img[:] = base[None, None, :] + tint[None, None, :] * (0.2 * glow)[:, :, None]


def mask_image(draw_fn, s, k=3):
    big = Image.new("L", (s * k, s * k), 0)
    draw_fn(ImageDraw.Draw(big), k)
    return big.resize((s, s), Image.Resampling.LANCZOS)


# Figures and the sword (pixel coordinates of a 512 tile) ------------------------------------------------------------
def standing_figure(d, k, cx, top, scale):
    """A cloaked standing figure (head, shoulders, cloak to the ground), `scale` px per stud."""
    u = scale * k
    x = cx * k
    y = top * k
    d.ellipse((x - 0.42 * u, y, x + 0.42 * u, y + 0.84 * u), fill=255)
    body = [(x - 0.35 * u, y + 0.95 * u), (x + 0.35 * u, y + 0.95 * u), (x + 1.0 * u, y + 1.35 * u),
            (x + 1.12 * u, y + 2.9 * u), (x + 1.0 * u, y + 5.3 * u), (x - 1.0 * u, y + 5.3 * u),
            (x - 1.12 * u, y + 2.9 * u), (x - 1.0 * u, y + 1.35 * u)]
    d.polygon(body, fill=255)


def running_figure(d, k, cx, top, scale):
    """A figure running to the right: leaning forward, one leg out back, one forward, arms swinging."""
    u = scale * k
    x = cx * k
    y = top * k

    def p(a, b):
        return (x + a * u, y + b * u)

    d.ellipse((x - 0.38 * u + 0.35 * u, y, x + 0.38 * u + 0.35 * u, y + 0.78 * u), fill=255)
    d.polygon([p(-0.25, 0.95), p(0.6, 0.85), p(0.55, 2.7), p(-0.45, 2.75)], fill=255)
    lw = int(0.42 * u)
    d.line([p(0.1, 2.6), p(0.85, 3.6), p(1.3, 5.0)], fill=255, width=lw, joint="curve")
    d.line([p(-0.1, 2.6), p(-0.95, 3.7), p(-1.9, 4.6)], fill=255, width=lw, joint="curve")
    d.line([p(0.4, 1.1), p(1.05, 1.9), p(1.5, 1.5)], fill=255, width=int(0.3 * u), joint="curve")
    d.line([p(-0.1, 1.1), p(-0.75, 1.95), p(-1.15, 2.6)], fill=255, width=int(0.3 * u), joint="curve")


def sword_mask(s, k=3):
    """A long sword from the lower left to the upper right: blade, guard, grip, pommel."""
    def draw(d, kk):
        def rot(px, py):
            # sword along its own y (0 = guard, + towards the tip), turned 45 degrees, guard at (0.36, 0.64)
            a = math.radians(45)
            gx, gy = 0.36 * s * kk, 0.64 * s * kk
            u = s * kk
            return (gx + (px * math.cos(a) + py * math.sin(a)) * u, gy + (px * math.sin(a) - py * math.cos(a)) * u)

        blade = [rot(-0.045, 0.02), rot(0.045, 0.02), rot(0.04, 0.5), rot(0, 0.6), rot(-0.04, 0.5)]
        d.polygon(blade, fill=255)
        d.polygon([rot(-0.15, -0.015), rot(0.15, -0.015), rot(0.16, 0.035), rot(-0.16, 0.035)], fill=255)
        d.polygon([rot(-0.025, -0.17), rot(0.025, -0.17), rot(0.025, -0.01), rot(-0.025, -0.01)], fill=255)
        cx, cy = rot(0, -0.2)
        r = 0.045 * s * kk
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)

    return mask_image(draw, s, k)


def blade_points(s):
    a = math.radians(45)
    gx, gy = 0.36 * s, 0.64 * s
    return (gx, gy), (gx + math.sin(a) * 0.6 * s, gy - math.cos(a) * 0.6 * s)


# Particles ----------------------------------------------------------------------------------------------------------
def direction(rng, dir_, spread):
    if dir_ == "any" or spread >= 180:
        a = rng.uniform(0, math.tau)
        return math.cos(a), math.sin(a), rng.uniform(-1, 1)
    base = {"up": math.pi / 2, "down": -math.pi / 2, "back": math.pi}.get(dir_, math.pi / 2)
    a = base + math.radians(rng.uniform(-spread, spread))
    return math.cos(a), math.sin(a), rng.uniform(-0.3, 0.3)


def particles(rng, layer, spawn, richness=1.6, cap=70):
    """Particles of a layer frozen at random ages: (x, y, z, size, opacity, colour share, angle) in studs."""
    life_avg = (layer["life"][0] + layer["life"][1]) / 2
    n = int(min(cap, max(3, layer["rate"] * life_avg * richness)))
    out = []
    for _ in range(n):
        u = rng.random()
        life = rng.uniform(layer["life"][0], layer["life"][1])
        t = u * life
        x, y, z, vx, vy, vz = spawn(rng)
        speed = rng.uniform(layer["speed"] * 0.5, layer["speed"])
        if vx is None:
            vx, vy, vz = direction(rng, layer["dir"], layer["spread"])
        drag = layer.get("drag") or 0
        f = t if drag <= 0 else (1 - math.exp(-drag * t)) / drag
        x += vx * speed * f
        y += vy * speed * f + 0.5 * layer["rise"] * t * t
        z += vz * speed * f
        size = layer["size"][0] + (layer["size"][1] - layer["size"][0]) * u
        alpha = layer["alpha"][0] + (layer["alpha"][1] - layer["alpha"][0]) * u
        fade_in = min(1.0, u / 0.12)
        out.append((x, y, z, size, (1 - alpha) * fade_in, u, rng.uniform(0, math.tau) if layer.get("spin") else 0.0))
    return out


def layer_color(layer, c1, c2, share):
    which = layer["color"]
    if which == 1:
        return c1
    if which == 2:
        return c2
    return c1 * (1 - share) + c2 * share


def draw_layer(c, rng, layer, c1, c2, spawn, to_px, scale, front=None, richness=1.6):
    """Draws a layer's particles; `front` True/False keeps only those in front of / behind the figure (z < 0 front)."""
    add = layer["light"] >= 0.5
    for x, y, z, size, op, share, angle in particles(rng, layer, spawn, richness):
        if front is not None and (z < 0) != front:
            continue
        px, py = to_px(x, y)
        # an icon is small: small particles a little bigger and every one a little stronger than in the game
        size = size * 1.6 if size < 1 else size
        op = min(1.0, op * 1.7)
        w = size * scale * (1.0 if layer["texture"] not in ("rays", "swirl") else 0.8)
        col = layer_color(layer, c1, c2, share)
        if layer.get("flat"):
            c.stamp(layer["texture"], px, py, w, w * 0.3, col, op * 0.9, add)
        else:
            squash = 1.0
            if layer["texture"] == "spark" and layer["speed"] > 2:
                squash = 1.8
            c.stamp(layer["texture"], px, py, w, w * squash, col, op, add, angle)


def spawner(layer, H, weapon_line=None, path=None):
    at = layer["at"]
    ring = layer.get("ring") or 0

    def spawn(rng):
        if at == "shell":
            a = rng.uniform(0, math.tau)
            r = ring * rng.uniform(0.92, 1.05)
            lo, hi = layer["span"]
            return math.cos(a) * r, rng.uniform(lo, hi), math.sin(a) * r, math.cos(a) * 0.6, 0.0, math.sin(a)
        if at == "back":
            b = H["back"]
            return b[0], b[1], b[2], None, None, None
        if at == "above":
            return rng.uniform(-ring, ring), H["above"], rng.uniform(-ring, ring), None, None, None
        if at in ("head", "feet"):
            y = H["head"] if at == "head" else H["feet"]
            a = rng.uniform(0, math.tau)
            d = ring if layer.get("edge") else ring * math.sqrt(rng.random())
            if ring > 0:
                return math.cos(a) * d, y, math.sin(a) * d, 0.0, 1.0, 0.0
            return 0.0, y, 0.0, None, None, None
        if at == "heels":
            x, y = path(rng)
            return x, y, rng.uniform(-0.5, 0.5), None, None, None
        if at == "blade":
            x, y = weapon_line(rng)
            return x, y, rng.uniform(-0.2, 0.2), None, None, None
        return rng.uniform(-0.8, 0.8), rng.uniform(-0.9, 0.9), rng.uniform(-0.5, 0.5), None, None, None

    return spawn


def figure_layer(c, mask, rim_color):
    """The figure: almost black with a thin rim of the effect's light round it."""
    m = np.asarray(mask, dtype=np.float32) / 255
    edge = np.asarray(mask.filter(ImageFilter.GaussianBlur(5)), dtype=np.float32) / 255
    rim = np.clip(edge - m * 0.85, 0, 1)
    c.add(np.broadcast_to(rim_color, c.img.shape), rim * 0.9)
    c.over(np.broadcast_to(np.array([0.03, 0.028, 0.04], dtype=np.float32), c.img.shape), m)


# The three kinds ----------------------------------------------------------------------------------------------------
# The scraps of the foil icon: flake, its turn, x and y of the tile (0..1), size, roll in degrees, flash
FOIL_SCRAPS = (
    (2, 0.3, 0.13, 0.2, 0.2, 30, 0.6),
    (0, 0.2, 0.84, 0.15, 0.2, -30, 0.7),
    (3, 0.35, 0.91, 0.69, 0.15, 15, 1.0),
    (3, -0.6, 0.1, 0.76, 0.2, 64, 0.0),
    (2, 0.25, 0.74, 0.89, 0.2, -70, 0.8),
)


def icon_foil(entry):
    """One big scrap of foil across the tile, folded and flashing, a few small ones, the figure a dim shape behind."""
    c1, c2 = rgb(entry["color"]), rgb(entry["color2"])
    c = Canvas(SIZE)
    background(c, c1, c2)
    fig = mask_image(lambda d, k: standing_figure(d, k, SIZE / 2, 58, 74), SIZE)
    figure_layer(c, fig, c1 * 0.7)
    img = c.image()

    def lay(index, theta, x, y, size, roll, flash):
        px = int(size * SIZE)
        scrap = foil_frame(index, theta, px, flash, 3)
        tint = Image.new("RGB", scrap.size, FOIL_LIGHT)
        out = ImageChops.multiply(scrap.convert("RGB"), tint)
        out.putalpha(scrap.getchannel("A"))
        out = out.rotate(roll, resample=Image.Resampling.BICUBIC, expand=True)
        at = (int(x * SIZE - out.width / 2), int(y * SIZE - out.height / 2))
        shade = Image.new("L", (SIZE, SIZE), 0)
        shade.paste(out.getchannel("A"), (at[0] + px // 40, at[1] + px // 22))
        shade = shade.filter(ImageFilter.GaussianBlur(px / 40)).point(lambda v: int(v * 0.6))
        img.paste((6, 5, 8), (0, 0), shade)
        img.paste(out, at, out)

    for scrap in FOIL_SCRAPS:
        lay(*scrap)
    lay(1, 0.22, 0.5, 0.52, 0.98, -58, 1.0)
    return img


def icon_aura(entry, H):
    if any(layer.get("turns") for layer in entry["style"]["layers"]):
        return icon_foil(entry)
    c1, c2 = rgb(entry["color"]), rgb(entry["color2"])
    c = Canvas(SIZE)
    background(c, c1, c2)
    scale = 44.0  # px per stud
    feet_px = 440

    def to_px(x, y):
        return SIZE / 2 + x * scale, feet_px - (y - H["feet"]) * scale

    rng = random.Random(zlib.crc32(entry["id"].encode()))
    layers = entry["style"]["layers"]
    # behind the figure: flat layers, the back, and the far half of the rest
    for layer in layers:
        sp = spawner(layer, H)
        if layer.get("flat") or layer["at"] == "back":
            draw_layer(c, rng, layer, c1, c2, sp, to_px, scale, richness=2.2)
        else:
            draw_layer(c, rng, layer, c1, c2, sp, to_px, scale, front=False, richness=2.4)
    top = to_px(0, H["feet"] + 5.55)[1]
    fig = mask_image(lambda d, k: standing_figure(d, k, SIZE / 2, top, scale), SIZE)
    figure_layer(c, fig, (c1 * 0.7 + c2 * 0.3))
    for layer in layers:
        if layer.get("flat") or layer["at"] == "back":
            continue
        draw_layer(c, rng, layer, c1, c2, spawner(layer, H), to_px, scale, front=True, richness=2.4)
    return c.image()


def icon_trail(entry, H):
    c1, c2 = rgb(entry["color"]), rgb(entry["color2"])
    c = Canvas(SIZE)
    background(c, c1, c2)
    scale = 44.0
    ground = 430

    def to_px(x, y):
        return 330 + x * scale, ground - (y - H["feet"]) * scale

    def path(rng):
        # behind the runner, the older the farther: a gentle bend over the ground
        u = rng.random()
        x = -0.4 - u * 6.2
        return x, H["feet"] + 0.25 + 0.25 * math.sin(u * 3)

    rng = random.Random(zlib.crc32(entry["id"].encode()))
    layers = entry["style"]["layers"]
    for layer in layers:
        if layer.get("flat"):
            draw_layer(c, rng, layer, c1, c2, spawner(layer, H, path=path), to_px, scale, richness=3.0)
    for layer in layers:
        if not layer.get("flat"):
            draw_layer(c, rng, layer, c1, c2, spawner(layer, H, path=path), to_px, scale, richness=2.4)
    top = to_px(0, H["feet"] + 5.3)[1]
    fig = mask_image(lambda d, k: running_figure(d, k, 330, top, scale * 0.98), SIZE)
    figure_layer(c, fig, (c1 * 0.7 + c2 * 0.3))
    return c.image()


def icon_weapon(entry, H):
    c1, c2 = rgb(entry["color"]), rgb(entry["color2"])
    style = entry["style"]
    glow = style["glow"]
    c = Canvas(SIZE)
    background(c, c1, c2)
    mask = sword_mask(SIZE)
    m = np.asarray(mask, dtype=np.float32) / 255
    gc = c1 if glow["color"] == 1 else c2
    (gx, gy), (tx, ty) = blade_points(SIZE)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    along = np.clip(((xx - gx) * (tx - gx) + (yy - gy) * (ty - gy)) / ((tx - gx) ** 2 + (ty - gy) ** 2), 0, 1)
    if glow["pulse"] == "shift":
        col = gc[None, None, :] * (1 - along[:, :, None]) + c2[None, None, :] * along[:, :, None]
    else:
        col = np.broadcast_to(gc, c.img.shape)
    steel = np.array([0.42, 0.44, 0.48], dtype=np.float32)
    halo1 = np.asarray(mask.filter(ImageFilter.GaussianBlur(22)), dtype=np.float32) / 255
    halo2 = np.asarray(mask.filter(ImageFilter.GaussianBlur(7)), dtype=np.float32) / 255
    material = glow["material"]
    if material == "Neon":
        pulse = glow["pulse"]
        if pulse == "flicker":
            # a flickering, flame-like halo
            rng = np.random.default_rng(zlib.crc32(entry["id"].encode()))
            nz = np.asarray(Image.fromarray((rng.random((SIZE // 16, SIZE // 16)) * 255).astype(np.uint8)).resize(
                (SIZE, SIZE), Image.Resampling.BICUBIC), dtype=np.float32) / 255
            c.add(col, halo1 * (1.0 + 1.4 * nz) + halo2 * 1.2)
            core = col * 0.5 + np.array([0.75, 0.55, 0.3], dtype=np.float32)
        elif pulse == "beat":
            # waves of heat going out from the blade, a red-hot core
            for i, r in enumerate((10, 20, 32)):
                ring = np.asarray(mask.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.GaussianBlur(3)),
                                  dtype=np.float32) / 255
                inner = np.asarray(mask.filter(ImageFilter.MaxFilter(2 * r - 7)).filter(ImageFilter.GaussianBlur(3)),
                                   dtype=np.float32) / 255
                c.add(col, np.clip(ring - inner, 0, 1) * (0.9 - 0.25 * i))
            c.add(col, halo2 * 1.2)
            core = col * 0.8 + np.array([0.35, 0.12, 0.0], dtype=np.float32) * (1 - along[:, :, None])
        elif pulse == "breathe":
            # a wide soft holy light
            wide = np.asarray(mask.filter(ImageFilter.GaussianBlur(48)), dtype=np.float32) / 255
            c.add(col, wide * 2.4 + halo1 * 1.2 + halo2 * 1.0)
            core = col * 0.3 + 0.8
        else:
            c.add(col, halo1 * 1.6 + halo2 * 1.2)
            core = col * 0.55 + 0.6
        c.over(core, m)
    elif material == "Glass":
        c.add(col, halo1 * 0.7)
        c.over(col * 0.5 + 0.15, m * 0.85)
        edge = np.clip(halo2 * 1.4 - m * 0.9, 0, 1)
        c.add(np.broadcast_to(np.array([1, 1, 1], dtype=np.float32), c.img.shape), edge * 0.9)
        streak = np.clip(1 - np.abs(((xx + yy) % 46) - 23) / 4, 0, 1) * m
        c.add(np.broadcast_to(np.array([1, 1, 1], dtype=np.float32), c.img.shape), streak * 0.5)
    elif material == "Ice":
        rng = np.random.default_rng(zlib.crc32(entry["id"].encode()))
        noise = Image.fromarray((rng.random((SIZE // 8, SIZE // 8)) * 255).astype(np.uint8)).resize(
            (SIZE, SIZE), Image.Resampling.BICUBIC)
        nz = np.asarray(noise, dtype=np.float32) / 255
        c.add(col, halo1 * 0.6)
        frost = (col * 0.35 + 0.62) * (0.8 + 0.25 * nz[:, :, None])
        c.over(frost, m)
        rime = np.clip(halo2 * 1.6 - m * 0.6, 0, 1) * (0.5 + 0.5 * nz)
        c.add(np.broadcast_to(np.array([0.9, 0.95, 1.0], dtype=np.float32), c.img.shape), rime * 0.8)
    else:  # ForceField: a shimmer of fine diagonal lines over a dark blade
        c.add(col, halo1 * 1.0)
        c.over(np.broadcast_to(steel * 0.35, c.img.shape), m)
        lines = (np.clip(1 - np.abs(((xx - yy) % 14) - 7) / 2.2, 0, 1)
                 * (0.6 + 0.4 * np.sin(along * 18)))
        c.add(col * 0.6 + 0.35, lines * np.clip(halo2 * 1.3, 0, 1))
    scale = 70.0

    def to_px(x, y):
        return x, y

    def line(rng):
        u = rng.uniform(0.05, 1)
        return gx + (tx - gx) * u + rng.uniform(-8, 8), gy + (ty - gy) * u + rng.uniform(-8, 8)

    rng = random.Random(zlib.crc32(entry["id"].encode()))
    for layer in style["layers"]:
        flip = dict(layer)
        flip["rise"] = -layer["rise"] * scale  # pixel space: y grows down
        flip["speed"] = layer["speed"] * scale
        flip["size"] = [v * 1.4 for v in layer["size"]]
        if layer["dir"] in ("up", "down"):
            flip["dir"] = "down" if layer["dir"] == "up" else "up"

        def sp(r, _line=line):
            x, y = _line(r)
            return x, y, 0.0, None, None, None

        draw_layer(c, rng, flip, c1, c2, sp, to_px, scale, richness=2.4)
    return c.image()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("styles")
    parser.add_argument("out")
    parser.add_argument("--sheet")
    args = parser.parse_args()
    with open(args.styles, encoding="utf-8") as f:
        data = json.load(f)
    H = data["heights"]
    os.makedirs(args.out, exist_ok=True)
    made = []
    for entry in data["cosmetics"]:
        fn = {"aura": icon_aura, "trail": icon_trail, "weapon": icon_weapon}[entry["kind"]]
        img = fn(entry, H)
        path = os.path.join(args.out, entry["id"] + ".png")
        img.save(path, "PNG")
        made.append((entry["id"], img))
    print(f"{len(made)} icons -> {args.out}")
    if args.sheet:
        cell, per = 160, 6
        rows = (len(made) + per - 1) // per
        sheet = Image.new("RGB", (per * cell, rows * (cell + 16)), (20, 18, 16))
        d = ImageDraw.Draw(sheet)
        for i, (id_, img) in enumerate(made):
            x, y = (i % per) * cell, (i // per) * (cell + 16)
            sheet.paste(img.resize((cell - 6, cell - 6), Image.Resampling.LANCZOS), (x + 3, y + 3))
            d.text((x + 4, y + cell - 2), id_[:26], fill=(220, 220, 220))
        sheet.save(args.sheet)
        print(f"sheet: {args.sheet}")


if __name__ == "__main__":
    main()
