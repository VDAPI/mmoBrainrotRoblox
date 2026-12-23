"""The painted brass of the Star Sphere: colour, normal, metalness and roughness, 512 x 512, by numpy (no baking: every
face of a ring is a straight strip of the atlas that runs twice round it)."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N = 512
TONES = {  # base, light (worn edge), dark (grooves), verdigris share
    "mosiadz": ("#B4803A", "#EBC273", "#33220F", 0.75),
    "braz": ("#855A30", "#D9A25C", "#24170D", 0.7),
    "zloto": ("#CFA358", "#FFE3A4", "#4A3218", 0.12),
}
PATINA = "#5F8F7C"
CRACK_AT = 208  # x of the crack in the strips of the broken band
# strips from the top: (ring, face) -> (top, height)
FACES = ("out", "in", "side")
H = {"out": 44, "in": 36, "side": 32}
STRIPS, _y = {}, 4
for _i in range(3):
    for _f in FACES:
        STRIPS[_i, _f] = (_y, H[_f])
        _y += H[_f] + 6
SMALL = {"metal": (4, _y, 120, N - _y - 4), "wire": (132, _y, 120, N - _y - 4), "raw": (260, _y, 60, N - _y - 4)}  # x, y, w, h


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def noise(rng, h, w, cell):
    """Smooth noise that repeats across."""
    gw, gh = max(2, round(w / cell)), max(2, round(h / cell) + 2)
    g = rng.random((gh, gw))
    x, y = np.arange(w) / w * gw, np.arange(h) / cell
    x0, y0 = x.astype(int), y.astype(int)
    f = lambda t: t * t * (3 - 2 * t)
    fx, fy = f(x - x0)[None], f(y - y0)[:, None]
    a, b = g[y0][:, x0 % gw], g[y0][:, (x0 + 1) % gw]
    c, d = g[y0 + 1][:, x0 % gw], g[y0 + 1][:, (x0 + 1) % gw]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def glyph(dr, k, x, y, r, fill):
    """Signs of the sky, three pixels thick: a sun, a crescent, a star, a cross of a planet, a wave, a pair of horns."""
    w = 2
    if k == 0:
        dr.ellipse((x - r * .55, y - r * .55, x + r * .55, y + r * .55), outline=fill, width=w)
        dr.point((x, y), fill)
        for a in range(0, 360, 45):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            dr.line((x + c * r * .75, y + s * r * .75, x + c * r, y + s * r), fill, w)
    elif k == 1:
        dr.arc((x - r, y - r, x + r, y + r), 50, 310, fill, w)
        dr.arc((x - r * .35, y - r * .8, x + r * 1.2, y + r * .8), 90, 270, fill, w)
    elif k == 2:
        for a in range(0, 180, 60):
            c, s = math.cos(math.radians(a + 90)), math.sin(math.radians(a + 90))
            dr.line((x - c * r, y - s * r, x + c * r, y + s * r), fill, w)
    elif k == 3:
        dr.ellipse((x - r * .5, y - r, x + r * .5, y), outline=fill, width=w)
        dr.line((x, y, x, y + r), fill, w)
        dr.line((x - r * .5, y + r * .5, x + r * .5, y + r * .5), fill, w)
    elif k == 4:
        for o in (-r * .4, r * .4):
            dr.line([(x - r + i * r / 2, y + o + (-1) ** i * r * .3) for i in range(5)], fill, w)
    else:
        dr.arc((x - r, y - r, x, y + r * .6), 180, 360, fill, w)
        dr.arc((x, y - r, x + r, y + r * .6), 180, 360, fill, w)
        dr.line((x, y - r * .2, x, y + r), fill, w)


def strip(rng, ring, face, w, h):
    """(height 0..1, engraved 0..1) of one strip."""
    im = Image.new("L", (w * 2, h * 2), 0)
    dr = ImageDraw.Draw(im)
    W, HH = w * 2, h * 2
    if face == "out":
        for o in (7, HH - 9):
            dr.line((0, o, W, o), 255, 3)
        for i in range(48):
            x = (i + .5) * W / 48
            long = i % 4 == 0
            dr.line((x, 10, x, 34 if long else 22), 255, 4 if long else 3)
        for i in range(12):
            glyph(dr, (i * 5 + ring) % 6, (i + .5 + .5 / 4) * W / 12, HH - 32, 14, 255)
    elif face == "side":
        for i in range(36):
            x = (i + .5) * W / 36
            dr.line((x, HH * .5, x, HH - 8) if i % 3 == 0 else (x, HH * .72, x, HH - 8), 255, 4)
        dr.line((0, HH * .42, W, HH * .42), 255, 3)
        for i in range(9):
            x = (i + .5) * W / 9
            dr.ellipse((x - 5, HH * .22 - 5, x + 5, HH * .22 + 5), fill=255)
    else:
        for o in (HH * .2, HH * .8):
            dr.line((0, o, W, o), 255, 4)
    cut = np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255
    y = (np.arange(h) + .5)[:, None]
    edge = np.clip(np.minimum(y, h - y) / 4.0, 0, 1)  # a rounded rim
    dents = noise(rng, h, w, 9) * .5 + noise(rng, h, w, 21) * .5
    if ring == 1:  # cracked: hairs that run on from the break (and a trace of it on the other side)
        x = CRACK_AT * 2
        dr = ImageDraw.Draw(im)
        dr.line([(x + dx, HH * i / 6) for i, dx in enumerate((0, 7, -3, 6, -6, 3, -2))], 255, 4)
        dr.line([(x, HH * .62), (x + 14, HH * .7), (x + 24, HH * .64), (x + 38, HH * .8)], 255, 3)
        dr.line([(x, HH * .4), (x - 13, HH * .3), (x - 22, HH * .36), (x - 34, HH * .22)], 255, 3)
        cut = np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255
    return np.sin(edge * math.pi / 2) * .9 + dents * .22 - cut * .5, cut, edge


def paint(tones):
    rng = np.random.default_rng(7)
    col, hgt = np.zeros((N, N, 3)), np.zeros((N, N))
    metal, rough = np.full((N, N), .8), np.full((N, N), .45)
    col[:] = rgb(TONES["mosiadz"][0])
    for (ring, face), (top, h) in STRIPS.items():
        base, light, dark, green = TONES[tones[ring]]
        height, cut, edge = strip(rng, ring, face, N, h)
        big, fine = noise(rng, h, N, 30), noise(rng, h, N, 4)
        c = rgb(base) * (.80 + .4 * big)[..., None]
        put = lambda c, m, to: c * (1 - m[..., None]) + to * m[..., None]
        if face == "in":  # lit by the seed, brightest along the middle
            y = np.abs((np.arange(h) + .5) / h - .5)[:, None] * 2
            c = put(c, np.broadcast_to(.75 - .45 * y, c.shape[:2]), rgb("#F6BC68"))
            green *= .3
        crust = np.clip((noise(rng, h, N, 9) * .5 + noise(rng, h, N, 3) * .5 + (1 - edge) * .2 + cut * .22 - .66) / .12, 0, 1) * green
        c = put(c, np.clip((cut * 1.25), 0, 1) * .85, rgb(dark))
        c = put(c, crust * .7, rgb(PATINA) * .85)
        worn = np.clip((1 - edge) * 1.3 - .1, 0, 1) * np.clip((fine - .25) / .3, .25, 1)
        c = put(c, worn * (1 - crust * .6), rgb(light))
        # the outline: the edges on the ring's outer rim are darker, not worn bright
        y = (np.arange(h) + .5)[:, None]
        far = np.minimum(y, h - y) if face == "out" else h - y if face == "side" else np.full((h, 1), 99.0)
        rim = np.broadcast_to(np.clip((5.5 - far) / 2, 0, 1), c.shape[:2]) * (.8 + .2 * fine)
        c = put(c, rim * .78, rgb(base) * .42)
        if ring == 0:  # the dial faces the sun: a deeper colour, less gloss
            c = c * .74
        for _ in range(26):  # scratches
            x, y, L, a = rng.integers(N), rng.integers(3, h - 3), rng.integers(8, 34), rng.uniform(-.35, .35)
            for i in range(L):
                yy = int(y + a * i)
                if 0 <= yy < h:
                    c[yy, (x + i) % N] = c[yy, (x + i) % N] * .55 + rgb(light) * .45
        s = slice(top, top + h)
        col[s], hgt[s] = c, height
        metal[s] = np.clip(.8 - crust * .7 - cut * .3, .05, 1)
        rough[s] = np.clip(.46 - worn * .18 + crust * .35 + cut * .25 + (fine - .5) * .1 + rim * .2 + (.15 if ring == 0 else 0), .2, 1)
        for pad in (1, 2, 3):  # bleed
            for m in (col, hgt, metal, rough):
                m[max(0, top - pad)], m[min(N - 1, top + h - 1 + pad)] = m[top], m[top + h - 1]
    for name, tone in (("metal", "zloto"), ("wire", None), ("raw", None)):
        x, y, w, h = SMALL[name]
        s = np.s_[y - 2:y + h + 2, x - 2:x + w + 2]
        n = noise(rng, h + 4, w + 4, 12)
        base = rgb({"metal": "#A87E40", "wire": "#7F8486", "raw": "#3A2413"}[name])
        col[s] = base * (.75 + .5 * n)[..., None]
        metal[s], rough[s] = .7, .55
    gx, gy = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) / 2, (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) / 2
    nrm = np.stack([-gx * 1.7, gy * 1.7, np.ones_like(gx)], -1)
    nrm = nrm / np.linalg.norm(nrm, axis=-1, keepdims=True) * .5 + .5
    im = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    return dict(atlas=im(col), normal=im(nrm), metal=im(metal), rough=im(rough),
                mr=im(np.stack([np.zeros_like(metal), rough, metal], -1)))
