"""Czaprak strazy latarn (postac.kon_latarnia, mountskin_lantern): the horse of the night watchman who lights the dusk lanterns.
Signature: a wrought iron yoke behind the saddle runs out on both sides into a pole like a shepherd's crook, bent round the widest cape and
up beside the rider's shoulder; from each hangs a tall lantern with cold blue glass. A short navy blanket with a row of embroidered silver
lanterns, only the last one lit ("the last light" of the quest). Small things: a rope ladder rolled up behind the saddle, a coil of rope, an oil
can, a wick trimmer in its sheath, spare wicks, the watchman's bell, his knitted scarf, a small lamp on the horse's brow, soot on the iron.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_latarnia.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

Glass glows by the emissive map only (`write_glow` -> `_emisja.png`, in the GLB too). Saddle, girth, stirrups: kon_baza.py; the cloth over the
old stirrup: kon_kupiec.Merchant.skirt; embroidery threads: kon_herold.stitched.
The boards show the bay horse, as the game does: `Mounts.coatTint` cannot lighten it to the ash grey in Data/Cosmetics."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import K, P, ZL, base_styles, lay_light_rim, lay_tooled, leather, run, steel  # noqa: E402
from kon_kupiec import Merchant, cloth, lay_bell, lay_road_dust, lay_rope, lay_wood, noise  # noqa: E402
from kon_laki import ClothMap  # noqa: E402
from kon_herold import pic, px, sample, stitched  # noqa: E402
import warg_cien  # noqa: E402,F401  (its export puts the emissive map in the GLB)
from PIL import Image, ImageDraw  # noqa: E402

NAVY, NAVY_D, NAVY_L = "#1E2742", "#101626", "#333D5C"
SILVER, SILVER_D, SILVER_E = "#B4BAC4", "#6C7480", "#DDE2E8"
BLUE, BLUE_L, BLUE_D = "#5AA4FF", "#BFE0FF", "#1B4C9C"
TACK, WORN = "#29221F", "#6F5A4A"
SLATE = "#363D4E"  # the scarf
THREAD, THREAD_D = "#8D9197", "#5C6169"  # embroidery: old silver
VARIANT = "v3"
for _s, _p in (("silver", (0.42, 0.62, 0.0, 0.0)), ("lampglass", (0.34, 0.0, 0.0, 0.0)), ("pewter", (0.46, 0.70, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
MAPS = {}


# ---------------------------------------------------------------------------------------------------------- paint
def glow(cv, k):
    """Marks what glows at this pixel, 0..1 (`write_glow` reads it)."""
    cv.em = np.maximum(cv.__dict__.get("em", np.zeros(cv.U.shape, np.float32)), np.asarray(k, np.float32))


def lay_lamppane(cv):
    """Six panes of cold blue glass between iron leads: a pale tall flame, blue round it, dark in the corners, soot under the hood."""
    t = np.modf(cv.U * 6 + 60)[0] - 0.5
    n = noise(cv, 0.05, 9)
    v = cv.V
    cv.img = np.broadcast_to(P.hexf(BLUE_D), cv.img.shape).copy()
    q = np.hypot(t / 0.42, (v - 0.42) / 0.50)
    cv.img = L.mix(cv.img, BLUE, 1 - smooth(0.55, 1.20, q + 0.08 * n))
    w = 0.20 * np.clip(np.clip(np.sin(np.clip((v - 0.12) / 0.66, 0, 1) * math.pi), 0, 1) ** 0.7 * (1.25 - 0.75 * v), 0, 1)
    f = 1 - smooth(w * 0.55, w * 1.25 + 0.02, np.abs(t))
    cv.img = L.mix(cv.img, BLUE_L, f * smooth(0.10, 0.16, v) * smooth(0.80, 0.74, v) * 0.85)
    cv.mul(1 - 0.35 * smooth(0.80, 1.0, v + 0.1 * n))
    fr = np.maximum(smooth(0.41, 0.44, np.abs(t)), np.maximum(smooth(0.045, 0.030, v), smooth(0.960, 0.975, v)))
    bar = np.exp(-((v - 0.74) / 0.016) ** 2)
    fr = np.maximum(fr, bar)
    cv.img = L.mix(cv.img, "#1B1D22", fr)
    cv.hgt = cv.hgt + 1.4 * fr
    glow(cv, (1 - fr) * (0.62 + 0.18 * f))


def lay_iron(seed=1, soot=0.0, bands=()):
    """Wrought iron: hammered, black in the pores, edges rubbed to bare metal, brown where rain sits; `soot` from the top."""
    def f(cv):
        n, m = noise(cv, 0.05, seed), noise(cv, 0.014, seed + 1)
        cv.mul(0.92 + 0.16 * n)
        cv.img = L.mix(cv.img, "#8D959E", np.clip(m * 1.5 - 0.55, 0, 1) * 0.45)
        cv.img = L.mix(cv.img, "#5A4030", np.clip(n * 1.6 - 0.75, 0, 1) * 0.55)
        cv.hgt = cv.hgt + 0.5 * n
        if soot:
            cv.img = L.mix(cv.img, "#0E0E10", smooth(1 - soot, 1.0, cv.V + 0.12 * n) * 0.9)
        for b in bands:
            e = np.exp(-((cv.V - b) / 0.02) ** 2)
            cv.img = L.mix(cv.img, SILVER_E, e * 0.8)
    return f


def rust(cv, k):
    """Rust in patches where `k` allows it: brown bloom, orange in its middle, rough."""
    n = 0.65 * noise(cv, 0.09, 31) + 0.5 * noise(cv, 0.022, 32)
    q = smooth(0.02, 0.40, n + 0.55 * k - 0.30) * smooth(0.0, 0.3, k)
    cv.img = L.mix(cv.img, "#3E2A20", q * 0.75)
    cv.img = L.mix(cv.img, "#63402B", smooth(0.35, 0.75, n + 0.55 * k - 0.30) * smooth(0.0, 0.3, k) * 0.45)
    cv.hgt = cv.hgt + 0.5 * q * noise(cv, 0.014, 33)


def lay_rusty(cv):
    """The yoke and its cuffs: rust creeps in from the edges, where the wet cloth lies."""
    e = np.minimum(np.minimum(cv.V, 1 - cv.V) * cv.H, 0.2) / 0.2
    rust(cv, 0.80 - 0.50 * smooth(0.0, 0.6, e))


def lay_collar_iron(cv):
    """A forged collar on the pole: hammer flats round it, its crown rubbed bright, dark in the grooves."""
    lay_iron(12)(cv)
    v = cv.V
    cv.mul(1 - 0.45 * np.exp(-((v - 0.30) / 0.05) ** 2) - 0.45 * np.exp(-((v - 0.70) / 0.05) ** 2))
    cv.img = L.mix(cv.img, "#9AA1A9", np.exp(-((v - 0.5) / 0.10) ** 2) * 0.45)


def lay_pole(cv):
    """The pole: a square bar twisted in two places, smooth between; soot near the lantern's end (V 1), rust near the yoke."""
    lay_iron(3)(cv)
    v = cv.V
    on = np.clip(smooth(0.30, 0.33, v) * smooth(0.52, 0.49, v) + smooth(0.02, 0.05, v) * smooth(0.14, 0.11, v), 0, 1)
    t = np.modf(cv.sv / 0.115 + cv.U + 50)[0]
    s = np.sin(math.pi * t)
    cv.mul(1 + on * (0.32 * s - 0.24))
    cv.img = L.mix(cv.img, "#7C848D", on * np.clip(s * 3 - 2.35, 0, 1) * 0.35)
    cv.hgt = cv.hgt + on * 1.2 * s
    rust(cv, smooth(0.11, 0.0, v) * 0.9)
    cv.img = L.mix(cv.img, "#0E0E10", smooth(0.90, 1.0, v) * 0.6)


def lay_silver(seed=1):
    def f(cv):
        n, m = noise(cv, 0.05, seed), noise(cv, 0.014, seed + 1)
        cv.mul(0.90 + 0.16 * n)
        cv.img = L.mix(cv.img, "#3B4048", np.clip(m - 0.35, 0, 1) * 0.6)
        cv.img = L.mix(cv.img, SILVER_E, np.exp(-((cv.V - 0.5) / 0.14) ** 2) * 0.30)
    return f


def lay_wool(cv, x, y, seed=1):
    """Fulled navy wool, x and y in studs on the cloth: a twill just seen, a nap rubbed pale, darker where the dye pooled."""
    n, m, g = noise(cv, 0.26, seed), noise(cv, 0.06, seed + 1), noise(cv, 0.015, seed + 2)
    tw = np.sin((x + y * 1.2) / 0.017 * math.pi)
    cv.mul(0.96 + 0.018 * tw + 0.08 * g + 0.07 * m)
    cv.img = L.mix(cv.img, NAVY_L, np.clip(0.18 + 0.55 * n + 0.2 * m, 0, 0.42))
    cv.img = L.mix(cv.img, NAVY_D, np.clip(-0.1 - 0.7 * n, 0, 0.5))
    cv.hgt = cv.hgt + 0.05 * tw + 0.18 * g


def lamp_tile(lit, w=300, h=440):
    """An embroidered lantern: ring, hood, two posts, foot. Lit: pale glass and rays round it; else dull glass and a cold black wick."""
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    at = lambda x, y: ((0.5 + x) * 2 * w, (1 - y) * 2 * h)  # noqa: E731
    asp = w / h

    def poly(col, *q):
        d.polygon([at(*p) for p in q], fill=px(col))
    if lit:
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            r0, r1 = 0.33, 0.49 if k % 2 else 0.43
            u, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]) * 0.032
            c = np.array([0, 0.42 / asp])
            q = [c + u * r0 + n, c + u * r1, c + u * r0 - n]
            poly(BLUE, *[(x, y * asp) for x, y in q])
    line = THREAD
    d.ellipse((*at(-0.075, 0.965), *at(0.075, 0.865)), outline=px(line), width=int(0.030 * 2 * w))
    poly(line, (-0.055, 0.87), (0.055, 0.87), (0.075, 0.80), (0.27, 0.695), (0.27, 0.655), (-0.27, 0.655), (-0.27, 0.695), (-0.075, 0.80))
    poly(line, (-0.215, 0.665), (0.215, 0.665), (0.175, 0.215), (-0.175, 0.215))
    poly(THREAD_D, (-0.27, 0.672), (0.27, 0.672), (0.27, 0.655), (-0.27, 0.655))
    poly(BLUE if lit else "#232B3E", (-0.168, 0.63), (0.168, 0.63), (0.134, 0.25), (-0.134, 0.25))
    if lit:
        poly(BLUE_L, (0, 0.61), (0.060, 0.42), (0.04, 0.29), (-0.04, 0.29), (-0.060, 0.42))
        for x in (-1, 1):
            poly(THREAD, (x * 0.103, 0.63), (x * 0.120, 0.63), (x * 0.096, 0.25), (x * 0.080, 0.25))
    else:
        poly("#36415A", (-0.150, 0.61), (-0.105, 0.61), (-0.090, 0.40), (-0.125, 0.40))  # a cold gleam on the glass
        ink = "#07080C"
        poly(ink, (-0.080, 0.25), (0.080, 0.25), (0.055, 0.315), (-0.055, 0.315))
        poly(ink, (-0.022, 0.31), (0.022, 0.31), (0.024, 0.41), (0.056, 0.475), (0.028, 0.495), (-0.016, 0.43))
    poly(line, (-0.235, 0.225), (0.235, 0.225), (0.265, 0.155), (-0.265, 0.155))
    poly(line, (-0.20, 0.158), (0.20, 0.158), (0.20, 0.110), (-0.20, 0.110))
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def satin(cv, rgb, a, x, y, across, up=0.9):
    """Satin stitch with a direction: threads run along y, or along x where `across` is 1; every thread its own tone, the seam between two
    directions dark, one dark couching thread round the figure."""
    sh = np.clip(L.K.blur(a.astype(np.float32), cv.ppu * 0.016) * 1.7, 0, 1) * (1 - a)
    cv.mul(1 - 0.45 * sh)
    n = noise(cv, 0.03, 71)
    th = np.zeros(a.shape)
    for q, k in ((x + 0.10 * y, 1 - across), (y + 0.10 * x, across)):
        t = q / 0.031 + 0.25 * n
        tone = np.modf(np.abs(np.sin(np.floor(t) * 12.9898) * 43758.5453))[0]
        th = th + k * (0.70 * np.sin(math.pi * (t - np.floor(t))) + 0.30 * tone)
    st = 0.70 + 0.42 * th
    soft = L.K.blur(a.astype(np.float32), cv.ppu * 0.014)
    st = st * (0.72 + 0.28 * smooth(0.55, 0.95, soft))
    seam = 4 * across * (1 - across)
    st = st * (1 - 0.30 * seam)
    cv.img = cv.img * (1 - a[..., None]) + np.clip(rgb * st[..., None], 0, 1) * a[..., None]
    cv.hgt = cv.hgt * (1 - 0.7 * a) + up * 1.1 * soft + 0.45 * a * th


def lay_hem(cv, d, s, band=0.17):
    """The silver braid along an edge: two cords and small flames between them."""
    k = 1 - smooth(band - 0.004, band + 0.004, d)
    cv.img = L.mix(cv.img, NAVY_D, k * 0.8)
    x = (np.modf(s / 0.135 + 50)[0] - 0.5) * 0.135
    y = (d - band * 0.26) / (band * 0.56)  # 0 the flame's foot .. 1 its tip
    w = 0.034 * np.clip(np.sin(np.clip(y, 0, 1) ** 0.62 * math.pi), 0, 1)
    f = (1 - smooth(w - 0.004, w + 0.004, np.abs(x))) * (y > 0.02) * (y < 0.98)
    stitched(cv, np.broadcast_to(P.hexf(THREAD), cv.img.shape), f, d, s, 0.8)
    for o in (0.022, band - 0.006):
        c = np.exp(-((d - o) / 0.0125) ** 2)
        cv.img = L.mix(cv.img, "#9DA2A8", np.clip(c * 1.15, 0, 1) * (0.68 + 0.25 * np.sin((s + d) / 0.020 * 2 * math.pi)))
        cv.hgt = cv.hgt + 0.9 * c


LAMPS, LAMP_W = 5, 0.50  # the row on the blanket; how wide one is with its rays


def lay_blanket(cv):
    """The croup blanket: the row of lanterns stands upright for the camera behind, the last one (on the right) lit."""
    M = MAPS["rugc"]
    d, s = M.read(cv, M.top), M.read(cv, M.along)
    lay_wool(cv, s, d, 5)
    lay_hem(cv, d, s)
    side = np.minimum(s, M.read(cv, M.right))
    e = np.exp(-((side - 0.022) / 0.0125) ** 2)
    cv.img = L.mix(cv.img, THREAD, e * 0.8)
    A = np.stack([M.read(cv, k) for k in (M.X, M.Y, M.Z)], -1)
    tot = float(M.along[-2].max())
    halo = np.zeros(cv.U.shape)
    for i in range(LAMPS):
        lit = i == LAMPS - 1
        g = LAMP_W * (1.12 if lit else 1.0)
        h = g * 440 / 300
        q = (i - (LAMPS - 1) / 2) / ((LAMPS - 1) / 2)
        c = tot * (0.5 + 0.335 * q)
        k = np.unravel_index(np.argmin((s - c) ** 2 + (d - 0.20 - h * (0.47 - 0.04 * abs(q))) ** 2), s.shape)
        o = A - A[k]
        r = np.linalg.norm(o, axis=-1)
        w = np.exp(-(r / 0.14) ** 2)[..., None]
        n = np.linalg.eigh((o * w).reshape(-1, 3).T @ (o * w).reshape(-1, 3))[1][:, 0]
        up = V(0, 1, -0.75)
        up = unit(up - n * (up @ n))
        t = np.cross(up, n)
        t = t * np.sign(t[0] if abs(t[0]) > 0.3 else -t[2] * np.sign(A[k][0]))
        x, y = o @ t, o @ up
        z = r / np.maximum(np.hypot(x, y), 1e-4)
        q = sample(pic(f"lamp{lit}", lambda lit=lit: lamp_tile(lit)), x * z / g + 0.5, y * z / h + 0.47) * (r < 0.46)[..., None]
        if lit:
            halo = np.exp(-(r / 0.26) ** 2) * (r < 0.6)
            cv.img = L.mix(cv.img, "#3C6CC0", halo * 0.75)
        rgb = q[..., :3] / np.maximum(q[..., 3:], 1e-3)
        t = y / h + 0.47  # (the hood and the foot are sewn across, posts and glass upright)
        satin(cv, rgb, q[..., 3], x, y, np.maximum(smooth(0.645, 0.665, t), smooth(0.235, 0.215, t)))
        if lit:
            glow(cv, q[..., 3] * smooth(0.10, 0.28, rgb[..., 2] - rgb[..., 0]) * 0.75 + 0.10 * halo)


def lay_front(sd):
    def f(cv):
        M = MAPS.get(("rug", sd))
        if M is None or cv.H < 0.9:
            cv.mul(np.full(cv.U.shape, 0.55))
            return
        d, s = M.read(cv, M.up), M.read(cv, M.along)
        lay_wool(cv, s, d, 15)
        lay_hem(cv, d, s)
    return f


def lay_knit(cv):
    """Knitted wool: columns of stitches like small Vs, two silver-grey stripes at the ends (V 0 and 1 on the free ends)."""
    n = noise(cv, 0.06, 4)
    x, y = cv.U * cv.W / 0.040, cv.sv / 0.030
    a = np.abs(np.modf(x + 50)[0] - 0.5) * 2
    s = np.modf(y + a * 0.9 + 50)[0]
    k = np.sin(math.pi * s) ** 0.7 * (0.55 + 0.45 * np.sin(math.pi * np.modf(x * 2 + 50)[0]))
    cv.mul(0.70 + 0.42 * k + 0.10 * n)
    cv.hgt = cv.hgt + 1.1 * k


def lay_folds(cv):
    """The scarf's long folds: U runs across it, its ends are the turned-in edges; dark in the creases between the ridges `scarf` models, pale on their crowns."""
    lay_knit(cv)
    f = 0.5 - 0.5 * np.cos(np.clip((cv.U - 0.14) / 0.72, 0, 1) * 4 * math.pi + 0.9 * np.sin(cv.V * 9) + 0.5 * noise(cv, 0.12, 6))
    cv.mul(0.62 + 0.50 * f)
    cv.img = L.mix(cv.img, "#59627A", np.clip(f - 0.72, 0, 1) * 0.7)


def lay_scarfend(cv):
    lay_knit(cv)
    d = cv.sv
    for a, b in ((0.10, 0.15), (0.19, 0.24)):
        k = smooth(a - 0.004, a + 0.004, d) * (1 - smooth(b - 0.004, b + 0.004, d))
        cv.img = cv.img * (1 - k[..., None]) + np.clip(cv.img * 1.65, 0, 0.86) * k[..., None]
    r = np.random.default_rng(3)
    c = r.uniform(0.6, 1.1, 24)[np.clip((cv.U * 24).astype(int), 0, 23)]
    cv.mul(np.where(d < 0.065, c, 1.0))


def lay_rungs(cv):
    lay_wood(8, along=True)(cv)
    for v in (0.13, 0.87):  # dark where the rope sat
        cv.mul(1 - 0.5 * np.exp(-((cv.V - v) / 0.05) ** 2))


def lay_pewter(cv):
    """The oil can: tinned sheet, a seam, drips of oil run down dark from its neck. (V 0 = the bottom.)"""
    n, m = noise(cv, 0.07, 5), noise(cv, 0.02, 6)
    cv.mul(0.90 + 0.18 * n)
    cv.img = L.mix(cv.img, "#D3D8DD", np.exp(-((cv.V - 0.55) / 0.09) ** 2) * 0.45)
    drip = np.clip(np.sin(cv.U * 37 + 3 * n) - 0.55, 0, 1) * 2.0 * smooth(0.25, 0.75, cv.V + 0.25 * m)
    cv.img = L.mix(cv.img, "#1A1814", np.clip(drip, 0, 1) * 0.6)
    e = np.exp(-(np.minimum(cv.U, 1 - cv.U) * cv.W / 0.010) ** 2)
    cv.mul(1 - 0.4 * e)
    for v in (0.12, 0.80):
        cv.mul(1 - 0.45 * np.exp(-((cv.V - v) / 0.02) ** 2))


def lay_ashen(cv):
    """Black tack: the base's brown wear turned to a dusty grey-brown."""
    g = cv.img.mean(-1, keepdims=True) * np.array([1.05, 0.99, 0.95], np.float32)
    k = 0.62 * smooth(-0.01, 0.02, cv.img[..., 0] - cv.img[..., 2])[..., None]
    cv.img = (cv.img * (1 - k) + np.clip(g, 0, 1) * k).astype(cv.img.dtype)


def lay_collar(cv):
    """Black harness leather: a raised middle with a double seam in grey thread, edges worn brown."""
    lay_light_rim(0.030, WORN)(cv)
    L.lay_stitches((0.050,), seed=4)(cv)


# the lantern tooled and silvered on the flaps and the rear bow (x 0..1 toward the head, y 0..1 up)
def lampsign(d, at):
    def fill(*q):
        d.polygon([at(*p) for p in q], fill=255)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        u, n = np.array([math.cos(a), math.sin(a) * 0.72]), np.array([-math.sin(a), math.cos(a) * 0.72]) * 0.022
        c = np.array([0.5, 0.44])
        fill(c + u * 0.36 + n, c + u * (0.54 if k % 2 else 0.47), c + u * 0.36 - n)
    fill((0.43, 0.92), (0.57, 0.92), (0.57, 0.84), (0.78, 0.70), (0.78, 0.65), (0.22, 0.65), (0.22, 0.70), (0.43, 0.84))
    fill((0.28, 0.66), (0.72, 0.66), (0.67, 0.18), (0.33, 0.18))
    fill((0.24, 0.19), (0.76, 0.19), (0.79, 0.11), (0.21, 0.11))


def lampsign_cut(d, at):
    def fill(*q):
        d.polygon([at(*p) for p in q], fill=255)
    k = lambda x: 0.5 + (x - 0.5) * 0.80  # noqa: E731
    fill((0.335, 0.62), (0.665, 0.62), (k(0.665), 0.22), (k(0.335), 0.22))
    for q in (((0.425, 0.21), (0.575, 0.21), (0.545, 0.29), (0.455, 0.29)), ((0.480, 0.28), (0.520, 0.28), (0.525, 0.39), (0.560, 0.46), (0.530, 0.48), (0.483, 0.41))):
        d.polygon([at(*p) for p in q], fill=0)
    d.line([at(0.24, 0.655), at(0.76, 0.655)], fill=255, width=int(0.012 * at.s))


def styles():
    st = base_styles(NAVY, NAVY_L, motif=lambda front: lay_tooled(front, lampsign, lampsign_cut, box=(-0.29, 0.13, 0.10, 0.80), raised="#8A9097", ground="#0F0D0D"))
    for k in ("flap-1", "flap1", "flap", "knee", "leathers", "hanger", "strap"):
        st[k]["col"] = TACK
    for sd in (-1, 1):
        st[f"flap{sd}"]["layers"][-1] = lay_light_rim(0.085, WORN)
    st["seat"]["col"], st["padded"]["col"] = "#332B29", "#26304E"
    st["cantle"] = leather("#2C2422", 31, layers=[lay_tooled(1, lampsign, lampsign_cut, box=(-0.17, 0.17, 0.10, 0.88), raised="#8A9097", ground="#0F0D0D"),
                                                  lay_light_rim(0.055, WORN)], stitch=False, rub=0.12)
    st["pommel"] = leather("#2C2422", 33, layers=[lay_light_rim(0.055, WORN)], stitch=False, rub=0.15)
    st["bowrim"]["col"] = "#1D1918"
    st["stirrup"] = steel(20, dents=1, wear=10, col="#5A6069")
    st["nail"] = dict(kind="steel", col=SILVER, rim_col=SILVER_E, rim_w=0.01, recess=0.5, grime=0.4, density=1.0, layers=[lay_silver(4)])
    plain = dict(weave=0.0, fold_amount=0.0, mottle=0.0, slub=0.0)
    for sd in (-1, 1):
        st[f"rug{sd}"] = cloth(NAVY, [lay_front(sd), lay_road_dust(0.16, col="#6B6A66"), ZL.lay_wear(0.12, 0.10)], **dict(plain, fold_amount=0.42))
    st["rug"] = cloth("#141B31", [], **plain)
    st["rugc"] = cloth(NAVY, [lay_blanket, ZL.lay_wear(0.10, 0.10)], **dict(plain, fold_amount=0.30))
    st["scarf"] = cloth(SLATE, [lay_folds], **plain)
    st["knot"] = cloth(SLATE, [lay_knit], **plain)
    st["scarfend"] = cloth(SLATE, [lay_scarfend], **plain)
    st["pole"] = cloth("#43484F", [lay_pole], **plain)
    st["rusty"] = cloth("#3A3E45", [lay_iron(17), lay_rusty], **plain)
    st["collar"] = cloth("#4A5058", [lay_collar_iron], **plain)
    st["iron"] = cloth("#3A3E45", [lay_iron(7)], **plain)
    st["ironlamp"] = cloth("#40454D", [lay_iron(8, soot=0.0, bands=(0.5,))], **plain)
    st["hood"] = cloth("#40454D", [lay_iron(9, soot=0.45, bands=(0.10,))], **plain)
    st["lampglass"] = cloth(BLUE, [lay_lamppane], **plain)
    st["silver"] = cloth(SILVER, [lay_silver(2)], **plain)
    st["bell"] = cloth("#A7AEB8", [lay_bell(), lay_silver(3)], **plain)
    st["rung"] = cloth("#7B6248", [lay_rungs], **plain)
    st["rope"] = cloth("#9A8B6C", [lay_rope()], **plain)
    st["can"] = cloth("#8E959C", [lay_pewter], **plain)
    st["breast"] = leather(TACK, 5, layers=[lay_collar], stitch=False, rub=0.25, rub_col=WORN)
    st["pouch"] = leather("#3A2D26", 6, rub=0.40, rub_col="#7A604A", layers=[lay_light_rim(0.05, WORN)])
    for k in ("flap-1", "flap1", "flap", "knee", "leathers", "hanger", "strap", "seat", "padded", "cantle", "pommel", "bowrim", "breast", "skirt"):
        st[k]["layers"] = list(st[k]["layers"]) + [lay_ashen]
    st["wick"] = cloth("#C9C0A8", [lay_rope()], **plain)
    return st


# ---------------------------------------------------------------------------------------------------------- the set
POLE3 = ((1.20, 3.03, 0.66), (1.48, 2.95, 0.80), (1.74, 3.08, 0.95), (1.87, 3.46, 1.04), (1.78, 3.90, 1.08), (1.56, 4.36, 1.09), (1.42, 4.88, 1.08),
         (1.36, 5.42, 1.06), (1.41, 5.84, 1.06), (1.59, 6.05, 1.07), (1.78, 5.97, 1.08), (1.86, 5.80, 1.08), (1.81, 5.65, 1.08), (1.70, 5.65, 1.07), (1.66, 5.76, 1.06), (1.73, 5.82, 1.06))


class Lantern(Merchant):
    CANTLE, POMMEL, BOW_SLOT = (3.94, 0.54, 9), (3.94, 0.40, 10), "hide"
    # the pole of the right side from the yoke's end on the hip to the tip of the crook. It passes under and outside the widest cape
    # (|x| 1.75 at y 3.8, z 0.6-1.0), comes back in above it and hooks outward. (README, "What hangs under a cape")
    POLES = {"v1a": ((1.20, 3.03, 0.66), (1.52, 2.98, 0.74), (1.80, 3.16, 0.80), (1.95, 3.55, 0.84), (1.84, 3.98, 0.87), (1.62, 4.42, 0.88), (1.51, 4.92, 0.88),
                     (1.50, 5.42, 0.87), (1.57, 5.84, 0.88), (1.77, 6.07, 0.90), (1.97, 5.99, 0.92), (2.04, 5.80, 0.93),
                     (1.98, 5.65, 0.93), (1.86, 5.65, 0.92), (1.82, 5.76, 0.91), (1.89, 5.82, 0.91)),
             # v3: farther back, where the capes are narrow, and 0.24 a side closer in
             "v3": POLE3,
             "v1b": ((1.20, 3.03, 0.66), (1.42, 3.02, 0.95), (1.55, 3.25, 1.30), (1.60, 3.62, 1.58), (1.63, 3.98, 1.72), (1.70, 4.18, 1.82), (1.80, 4.16, 1.92),
                     (1.86, 4.02, 1.96), (1.82, 3.90, 1.96), (1.73, 3.90, 1.95), (1.71, 3.98, 1.94))}
    LAMP = 1.05

    # ------------------------------------------------------------------------------------------------ the poles
    def spline(self, pts, n):
        from scipy.interpolate import CubicSpline
        pts = np.asarray(pts, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        return CubicSpline(s, pts)(np.linspace(0, s[-1], n))

    def crooks(self):
        """The yoke: a flat iron band over the pad behind the saddle, riveted to it; at both hips a cuff, from which the pole grows."""
        st, b = self.st, self.b_iron
        t = np.linspace(-0.80, 0.80, 13)
        P0, N = self.cr(np.array([0.225, 0.290])[:, None], t[None], 0.105)
        st.plate("yoke", P0, "blackiron", "rusty", b, "Jarzmo", N, thick=0.045, dens=0.9)
        for i, q in enumerate(np.linspace(-0.66, 0.66, 8)):
            p, n = self.cr(0.258, q, 0.105)
            self.lathe(f"rivet{i}", p, ((-0.01, 0.036), (0.012, 0.032), (0.028, 0.014)), "silver", "silver", b, "Jarzmo", 6, axis=n, caps=(None, 0.031), share="rivet", inside=p - n)
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            hip, hn = self.cr(0.258, 0.76, 0.125)
            path = self.spline(np.vstack([hip, np.array(self.POLES.get(VARIANT, self.POLES["v1a"])) + V(0, 0, 0.05)]), 400)
            k = np.concatenate([np.linspace(0, 0.84, 28), np.linspace(0.84, 1, 15)[1:]])  # (denser round the curl)
            path = path[(k * 399).round().astype(int)]
            rad = np.interp(k, (0, 0.80, 0.90, 1.0), (0.056, 0.053, 0.040, 0.022))
            t = unit(np.gradient(path, axis=0))
            w = unit(np.cross(t, V(0, 0, 1)))  # (one steady frame: `Set.tube` picks its own at every point and tears in the curl)
            c = np.cross(w, t)
            q = np.linspace(0, 2 * math.pi, 8)[:-1]
            rows = path[:, None] + (w[:, None] * np.cos(q)[None, :, None] + c[:, None] * np.sin(q)[None, :, None]) * rad[:, None, None]
            st.grid(f"pole{sd}", rows * m, "blackiron", "pole", b, "Latarnie", closed=True, uv="norm", share="pole", dens=1.1, caps=(None, (path[-1] + t[-1] * 0.02) * m))
            st.pieces[-1].tube_path = [L.vec(p) for p in path * m]
            # the cuff on the hip, a bolt through it, a knob on the crook's crown
            a = unit(path[1] - path[0])
            self.lathe(f"cuff{sd}", (path[0] + a * 0.06) * m, ((-0.11, 0.07), (-0.10, 0.095), (0.07, 0.085), (0.09, 0.060)), "blackiron", "rusty", b, "Jarzmo", 8, axis=a * m,
                       share="cuff")
            for i, q in enumerate((4, 10, 17)):
                a = unit(path[q + 1] - path[q - 1])
                self.lathe(f"ring{sd}{i}", path[q] * m, ((-0.085, 0.056), (-0.070, 0.078), (-0.030, 0.074), (-0.022, 0.095), (0.022, 0.095), (0.030, 0.074), (0.070, 0.078), (0.085, 0.056)), "blackiron", "collar", b, "Latarnie", 7, axis=a * m, share="ring")
            i = 32 + int(np.argmin(path[32:, 1]))  # the lowest place of the curl: the ring rides there
            hook = path[i] - V(0, 0.02, 0)
            foot = self.lamp(sd, hook, b)
            # the stay: a thin rod from the pole to the lantern's foot, so it does not swing on the ride
            j = 10 + int(np.argmin(np.abs(path[10:26, 1] - (foot[1] - 0.16))))
            o = path[j]
            st.tube(f"stay{sd}", np.array([o, o * 0.6 + foot * 0.4 - V(0, 0.09, 0), o * 0.2 + foot * 0.8 - V(0, 0.05, 0), foot]) * m, 0.022, "blackiron", "iron", b, "Latarnie", sides=5, cap=False,
                    share="stay")

    def lamp(self, sd, hook, b):
        """A tall dusk lantern: a silver ring, a hood drawn up like a bell tent with a vent, six blue panes wider at the top, a foot that
        ends in a drop."""
        k, g, m = "Latarnie", self.LAMP, V(sd, 1, 1)
        c = hook + V(0.0, -0.05 - 0.56 * g, 0)

        def la(name, prof, slot, style, caps=(None, None), **kw):
            return self.lathe(f"{name}{sd}", c * m, [(y * g, r * g) for y, r in prof], slot, style, b, k, 6, caps=tuple(None if q is None else q * g for q in caps),
                              share=name, **kw)
        la("ldrop", ((-0.56, 0.030), (-0.52, 0.055), (-0.47, 0.030), (-0.44, 0.10), (-0.405, 0.245), (-0.355, 0.255), (-0.345, 0.205)), "blackiron", "ironlamp", caps=(-0.585, None), dens=1.2)
        la("lglass", ((-0.350, 0.212), (0.215, 0.165)), "lampglass", "lampglass", dens=2.2)
        self.st.pieces[-1].flat = True
        la("lrim", ((0.185, 0.175), (0.190, 0.215), (0.225, 0.220), (0.230, 0.19)), "silver", "silver", dens=1.0)
        la("lhood", ((0.225, 0.205), (0.290, 0.125), (0.345, 0.090), (0.355, 0.120), (0.385, 0.120), (0.430, 0.055), (0.470, 0.030)), "blackiron", "hood", caps=(None, 0.475), dens=1.2)
        w = np.cross(V(0, 1, 0), unit(np.cross(V(0, 1, 0), V(0, 0, 1))))
        x = unit(np.cross(V(0, 1, 0), V(0, 0, 1)))
        for i in range(6):  # the corner bars, proud of the glass
            a = 2 * math.pi * i / 6 + 0.26
            d = x * math.cos(a) + w * math.sin(a)
            self.st.tube(f"lbar{sd}{i}", [c * m + d * 0.222 * g - V(0, 0.352 * g, 0), c * m + d * 0.176 * g + V(0, 0.205 * g, 0)], 0.020 * g, "blackiron", "iron", b, k, sides=3, cap=False,
                         share="lbar")
        t = np.linspace(0, 2 * math.pi, 9)[:-1]
        self.st.tube(f"lring{sd}", (c + np.stack([0.02 * np.sin(t), 0.50 * g + 0.095 * np.cos(t), 0.080 * np.sin(t)], -1)) * m, 0.018, "silver", "silver", b, k, sides=4, closed_path=True,
                     share="lring")
        return c - V(0, 0.54 * g, 0)

    # ------------------------------------------------------------------------------------------------ cloth
    def blanket(self):
        """A short wool blanket over the croup; its hem is cut up over the tail, its corners round."""
        st = self.st
        vs, ts = np.linspace(0.0, 1.0, 11), np.concatenate([np.linspace(-0.96, -0.5, 6), np.linspace(-0.36, 0.36, 5), np.linspace(0.5, 0.96, 6)])
        end = 0.80 - 0.10 * np.exp(-(ts / 0.22) ** 2) - 0.10 * smooth(0.80, 0.98, np.abs(ts)) ** 1.5
        v = 0.02 + (end[None] - 0.02) * vs[:, None]
        P0, N = self.cr(v, np.broadcast_to(ts, v.shape), 0.022)
        ph = v * 26 + 0.8 * np.sin(v * 9)
        F = (0.5 + 0.5 * np.sin(ph)) * smooth(0.55, 1.0, np.abs(ts))[None]
        P0 = P0 + N * (0.050 * F)[..., None]
        for sd, sl in ((-1, np.s_[:, 0]), (1, np.s_[:, -1])):
            P0[sl][:, 0] = sd * np.maximum(np.abs(P0[sl][:, 0]), np.abs(P0[:, 1 if sd < 0 else -2, 0]) - 0.01)
        st.plate("rugc", P0, "felt", "rugc", self.b_croup, "Plaszcz", N, thick=0.035, sides="tlr", uv="norm", dens=1.55, fold=None)
        for sd in (-1, 1):  # a bell on each rear corner
            p, n = self.cr(0.70, 0.93 * sd, 0.05)
            self.bell(f"cb{sd}", p - V(0, 0.09, 0) + n * 0.02, 0.85, self.rigid(p, self.croup_skin), "Dzwonki")

    def bell(self, name, p, g, bind, part):
        self.lathe(name, p, [(y * g, r * g) for y, r in ((-0.055, 0.04), (-0.02, 0.066), (0.02, 0.066), (0.05, 0.045), (0.075, 0.018))], "silver", "bell", bind, part, 7,
                   caps=(-0.066 * g, None), share="bell", dens=2.0)

    def tassels(self, *a, **k):
        """(No tassels on the watch's cloth: a flat braid.)"""

    # ------------------------------------------------------------------------------------------------ small things
    def on_rug(self, y, z, o, sd):
        t = float(self.out(z + 0.03) - self.out(z - 0.03)) / 0.06
        n = unit(V(1, 0, -t))
        return (V(float(self.out(z)), y, z) + n * o) * V(sd, 1, 1), n * V(sd, 1, 1)

    def bag(self, sd, bind):
        """Left: a leather sheath with the wick trimmer, its two rings and handles out at the top. Right: a pouch of spare wicks, three
        coils of white cord under its flap."""
        st, k = self.st, "Sakwa"
        on = lambda y, z, o: self.on_rug(y, z, o, sd)[0]  # noqa: E731
        n = self.on_rug(2.4, -1.22, 0, sd)[1]
        if sd < 0:
            z0 = -1.20
            rows = np.array([[on(y, z0 + w * q, 0.075 - 0.03 * abs(q)) for q in (-1, -0.5, 0.5, 1)] for y, w in ((2.02, 0.035), (2.16, 0.10), (2.38, 0.125), (2.50, 0.13))])
            st.plate("sheath", rows[:, ::-1], "hide", "pouch", bind, k, n, thick=0.06, dens=1.3)
            st.pieces[-1].turned[:] = True
            for s in (-1, 1):  # handles and finger rings
                st.tube(f"trimh{s}", [on(2.46, z0 + s * 0.02, 0.07), on(2.56, z0 + s * 0.045, 0.085), on(2.63, z0 + s * 0.055, 0.085)], 0.022, "silver", "silver", bind, k, sides=5, share="trimh")
                t = np.linspace(0, 2 * math.pi, 9)[:-1]
                st.tube(f"trimr{s}", [on(2.685 + 0.055 * math.sin(a), z0 + s * 0.072 + 0.055 * math.cos(a), 0.085) for a in t], 0.018, "silver", "silver", bind, k, sides=4, closed_path=True,
                        share="trimr")
            c = np.array([[on(y, z0 + 0.15 * q, 0.092 - 0.035 * abs(q)) for q in (-1, -0.4, 0.4, 1)] for y in (2.30, 2.36)])
            st.plate("sheathband", c[:, ::-1], "hide", "strap", bind, k, n, thick=0.03, dens=1.0)
            st.pieces[-1].turned[:] = True
            self.buckle("sheathb", on(2.33, z0, 0.105), n, V(0, 1, 0), 0.12, bind, k)
        else:
            z0 = -1.24
            rows = np.array([[on(y, z0 + w * q, 0.115 - 0.045 * abs(q) ** 2) for q in (-1, -0.5, 0.5, 1)] for y, w in ((2.10, 0.13), (2.18, 0.17), (2.42, 0.18), (2.50, 0.17))])
            st.plate("pouch", rows, "hide", "pouch", bind, k, n, thick=0.10, dens=1.3)
            st.pieces[-1].turned[:] = True
            for i, q in enumerate((-0.105, 0.0, 0.105)):
                t = np.linspace(0, 2 * math.pi, 8)[:-1]
                p = on(2.535, z0 + q, 0.065)
                st.tube(f"wick{i}", [p + V(0, 0.060 * math.sin(a), 0.052 * math.cos(a)) for a in t], 0.024, "felt", "wick", bind, k, sides=4, closed_path=True, share="wick")
            self.buckle("pouchb", on(2.30, z0, 0.130), n, V(0, 1, 0), 0.13, bind, k)

    def stores(self):
        """Behind the saddle: the rope ladder rolled up across the back, a coil of rope on the left, the oil can on the right."""
        st = self.st
        b = self.b_iron
        p, n = self.cr(0.075, 0.0, 0.0)
        o = p + V(0, 0.085, 0)
        for i, (dy, dz, ln) in enumerate(((0.0, -0.075, 0.56), (0.0, 0.075, 0.60), (0.115, 0.0, 0.58), (0.0, 0.0, 0.50))[:3]):
            c = o + V(0, dy, dz)
            st.tube(f"rung{i}", [c + V(x * ln, 0, 0.01 * (i - 1) * x) for x in (-1, 0, 1)], 0.058, "felt", "rung", b, "Sprzet", sides=6, share="rung", dens=1.2)
        for i, x in enumerate((-0.43, -0.36, 0.36, 0.43)):
            t = np.linspace(0, 2 * math.pi, 9)[:-1]
            path = o + V(x, 0.045, 0) + np.stack([0 * t, 0.118 * np.sin(t), 0.150 * np.cos(t)], -1)
            st.tube(f"ladder{i}", path, 0.030, "felt", "rope", b, "Sprzet", sides=4, closed_path=True, share="ladder")
        p, n = self.cr(0.08, -0.66, 0.105)
        up = unit(V(0, 1, 0) - n * n[1])
        x = np.cross(up, n)
        bb = b
        for i, (r, q, dy) in enumerate(((0.185, 0.0, 0.0), (0.165, 0.045, -0.015), (0.195, 0.03, -0.03))):
            t = np.linspace(0, 2 * math.pi, 12)[:-1]
            path = p + n * (q + 0.02 * np.sin(t * 2 + i))[:, None] + (x * np.cos(t)[:, None] * 0.82 + up * np.sin(t)[:, None] * 1.12) * r + up * dy
            st.tube(f"coil{i}", path, 0.032, "felt", "rope", bb, "Sprzet", sides=4, closed_path=True, share="coil")
        q = p + up * 0.19 + n * 0.03
        st.tube("coilt", [q - n * 0.07 + up * 0.10, q + n * 0.055 + up * 0.03, q + n * 0.055 - up * 0.06, q - n * 0.05 - up * 0.09], 0.030, "hide", "strap", bb, "Sprzet", sides=4)
        p, n = self.cr(0.055, 0.70, 0.185)
        up = unit(V(0, 1, 0) - n * n[1])
        x = np.cross(up, n)
        x = x * np.sign(x[2])
        self.lathe("can", p, ((-0.22, 0.125), (-0.205, 0.150), (-0.02, 0.150), (0.07, 0.075), (0.13, 0.045), (0.15, 0.060), (0.185, 0.045)), "pewter", "can", bb, "Sprzet", 10, axis=up,
                   caps=(-0.22, 0.20), dens=1.4)
        s = p + up * -0.10 + x * 0.13
        st.tube("spout", [s, s + x * 0.09 + up * 0.09, s + x * 0.12 + up * 0.23, s + x * 0.19 + up * 0.33], 0.024, "pewter", "can", bb, "Sprzet", sides=5)
        s = p - x * 0.14 + up * 0.0
        st.tube("canh", [s + up * 0.04, s - x * 0.075 + up * 0.0, s - x * 0.075 - up * 0.11, s - up * 0.15], 0.018, "pewter", "can", bb, "Sprzet", sides=4)
        c = p - up * 0.085
        self.lathe("canband", c, ((-0.030, 0.152), (-0.025, 0.166), (0.025, 0.166), (0.030, 0.152)), "hide", "strap", bb, "Sprzet", 10, axis=up)

    def front(self):
        """The breast collar with the watchman's bell and two silver studs a side; the brow band with a small lit lamp."""
        st = self.st
        a = np.linspace(-64, 64, 15)
        line = lambda q: 2.86 + 0.86 * (np.abs(q) / 80) ** 1.5  # noqa: E731
        rows, nn = zip(*[self.ch(line(a) + d, a, o) for d, o in ((-0.080, 0.055), (0, 0.080), (0.080, 0.050))])
        st.plate("breast", np.array(rows), "hide", "breast", self.b_chest, "Napiersnik", np.array(nn), thick=0.045, dens=1.2)
        for i, q in enumerate((-46, -24, 24, 46)):
            p, n = self.ch(line(q), q, 0.088)
            self.lathe(f"stud{i}", p, ((-0.02, 0.060), (0.012, 0.056), (0.035, 0.030), (0.045, 0.004)), "silver", "silver", self.rigid(p, self.chest_skin), "Napiersnik", 8, axis=n, share="stud",
                       inside=p - n)
        p, n = self.ch(line(0) - 0.09, 0.0, 0.110)
        bb = self.rigid(p, self.chest_skin)
        self.lathe("watch", p - V(0, 0.13, 0) + n * 0.03, ((-0.150, 0.118), (-0.135, 0.128), (-0.10, 0.100), (0.0, 0.078), (0.060, 0.055), (0.080, 0.012)), "silver", "bell", bb, "Dzwonki", 10,
                   caps=(-0.120, None), dens=1.8)
        t = np.linspace(0, 2 * math.pi, 8)[:-1]
        st.tube("watchr", p + V(0, -0.025, 0) + n * 0.03 + np.stack([0.045 * np.cos(t), 0.045 * np.sin(t), 0 * t], -1), 0.015, "silver", "silver", bb, "Dzwonki", sides=4, closed_path=True)
        self.lathe("clapper", p - V(0, 0.285, 0) + n * 0.03, ((-0.035, 0.012), (0.0, 0.036), (0.035, 0.012)), "blackiron", "iron", bb, "Dzwonki", 6, caps=(-0.042, None))
        ts = np.linspace(-0.86, 0.86, 11)
        rows, nn = zip(*[self.fc(s, ts, o) for s, o in ((0.80, 0.045), (0.87, 0.055), (0.94, 0.045))])
        st.plate("brow", np.array(rows), "hide", "breast", self.b_head, "Naczolek", np.array(nn), thick=0.035, dens=1.2)
        p, n = self.fc(0.745, 0.0, 0.085)
        up = unit(V(0, 1, 0.35) - n * (V(0, 1, 0.35) @ n))
        for nm, prof, slot, sty, cap in (("bfoot", ((-0.125, 0.012), (-0.095, 0.060), (-0.080, 0.045)), "blackiron", "ironlamp", (-0.135, None)),
                                         ("bglass", ((-0.085, 0.045), (0.040, 0.064)), "lampglass", "lampglass", (None, None)),
                                         ("bhood", ((0.030, 0.082), (0.050, 0.084), (0.095, 0.030), (0.125, 0.012)), "silver", "silver", (None, 0.13))):
            self.lathe(nm, p, [(y * 1.15, r * 1.15) for y, r in prof], slot, sty, self.b_head, "Naczolek", 6, axis=up, caps=cap, share="lglass" if nm == "bglass" else nm, dens=1.2)
        st.pieces[-2].flat = True

    def scarf(self):
        """The watchman's knitted scarf round the horse's neck, knotted on the left of the breast, two ends hanging."""
        st, m = self.st, self.st.m
        T, B = self.nk(0.62, 0.0)[0], self.ch(3.32, 0.0)[0]
        O, u = (T + B) / 2, unit(T - B)
        w = unit(np.cross(V(1, 0, 0), u))
        w = w * np.sign(-w[2])
        hair = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], L.face_mask(m, (m.vgroup != "tail") & ~self.rein & ~self.hidden).tolist())
        n, wide = 30, np.linspace(-0.42, 0.72, 20)
        th = np.linspace(0, 2 * math.pi, n + 1)[:-1]
        d = u[None] * np.cos(th)[:, None] + V(1, 0, 0)[None] * np.sin(th)[:, None]
        # the coat's (and the mane's) distance from the loop's middle, for every step round the neck and across the cloth
        R0 = np.array([[2.4 - min(hair.ray_cast(L.Vector((O + w * o + q * 2.4).tolist()), L.Vector((-q).tolist()), 2.4)[3] or 2.0 for o in (a - 0.04, a + 0.04)) for a in wide] for q in d])
        k, raw = np.array([0.25, 0.5, 0.25]), R0
        for _ in range(2):  # (cloth bridges the hollows, but lies on what stands out)
            R0 = np.maximum(R0, np.stack([np.convolve(np.pad(c, 1, mode="wrap"), k, "valid") for c in R0.T], 1))
            R0 = np.maximum(R0, np.stack([np.convolve(np.pad(c, 1, mode="edge"), k, "valid") for c in R0]))
        bind = L.surface_bind(st, self.neck_skin | self.chest_skin, 14)
        i0 = int(np.argmin(np.abs(th - math.radians(202))))  # (its seam lies under the knot)
        lean = 0.26 * np.sin(th) ** 2 + 0.085 * np.clip(np.cos(th), 0, 1)  # (forward on the crest too: clear of the rider's belly)
        # two turns of a flat folded cloth; the second crosses over the first on the breast and the crest. Across: two ridges and a crease
        cut = ((-0.98, -0.060), (-1.0, 0.016), (-0.62, 0.066), (-0.02, 0.030), (0.58, 0.070), (1.0, 0.018), (0.98, -0.060))
        for t, (mid, half, lift) in enumerate(((lean - 0.075 + 0.030 * np.sin(2 * th), 0.150 + 0.020 * np.sin(3 * th + 1), 0 * th),
                                               (lean + 0.115 + 0.085 * np.cos(th + 0.5), 0.125 + 0.020 * np.sin(2 * th + 2), 0.020 + 0.022 * np.cos(2 * th + 0.4)))):
            rows = []
            for i in range(n):
                o = np.array([mid[i] + q * half[i] for q, _ in cut])
                hgt = np.array([y + (lift[i] if y > 0 else 0) + (0.012 * math.sin(th[i] * 5 + q * 2 + t) if y > 0.02 else 0) for q, y in cut])
                far = np.where(hgt < 0, np.minimum(np.interp(o, wide, raw[i]), np.interp(o, wide, R0[i])), np.interp(o, wide, R0[i]))
                rows.append(O + d[i] * (far + hgt)[:, None] + w * o[:, None])
            rows = np.array(rows)
            c = rows[:, 3] - d * 0.6  # (deep in the neck: every face looks out of it)
            if t == 0:
                path = rows[:, 3]
            rows, c = np.concatenate([rows[i0:], rows[:i0 + 1]]), np.concatenate([c[i0:], c[:i0 + 1]])
            st.grid(f"scarf{t}", rows, "felt", "scarf", bind, "Szal", closed=False, uv="norm", inside=c[0], dens=0.9)
            st.pieces[-1].tube_path = [L.vec(p) for p in c]
            st.pieces[-1].turned = np.tile(np.array([y <= 0.02 for _, y in cut]), n + 1)  # (its inner side lies in the coat on purpose)
        i = i0
        c, out = path[i] + d[i] * 0.07, d[i]
        out = unit(out * [1, 0.2, 1])
        bb = self.rigid(c, self.chest_skin)
        x = unit(np.cross(V(0, 1, 0), out))
        self.lathe("knot", c, ((-0.095, 0.045), (-0.055, 0.085), (0.045, 0.090), (0.095, 0.045)), "felt", "knot", bb, "Szal", 8, caps=(-0.105, 0.105), dens=1.0, axis=unit(x + V(0, 0.35, 0)))
        for j, (dx, ln) in enumerate(((-0.075, 0.44), (0.085, 0.56))):
            mid = [c + x * (dx + 0.10 * (1 - q) * np.sign(dx)) + V(0, -ln * (1 - q) - 0.03, 0) + out * (0.02 + 0.03 * j + 0.05 * math.sin(math.pi * (1 - q))) for q in (0.0, 0.25, 0.5, 0.75, 1.0)]
            for y, p in enumerate(mid):  # clear of the breast collar
                at, nm, _, dd = self.skin_bvh.find_nearest(L.Vector(p.tolist()))
                s = (p - np.array(at)) @ out
                if s < 0.15:
                    mid[y] = p + out * (0.15 - s)
            wd = np.array([0.105, 0.10, 0.092, 0.085, 0.060])
            g = np.array([[p + x * q * h + out * (0.02 if q == 0 else 0) for q in (-1, 0, 1)] for p, h in zip(mid, wd)])
            st.plate(f"scarfend{j}", g, "felt", "scarfend", bb, "Szal", out, thick=0.045, sides="blr", dens=1.3)
            st.pieces[-1].turned[:] = True

    def signature(self):
        p = self.st.m.pos
        self.b_load = L.point_bind(self.st, V(0, 3.6, 0.95), self.croup_skin & (np.abs(p[:, 0]) < 0.45), 60)
        a, c = self.b_saddle, self.b_load

        def b_iron(pos):  # (half with the saddle, half with the croup under it: the yoke neither sinks into the back nor leaves the rider)
            return a(pos) * 0.5 + c(pos) * 0.5
        b_iron.keep = self.croup_skin
        self.b_iron = b_iron
        self.blanket()
        self.crooks()
        self.stores()
        self.front()
        self.scarf()

    last = None

    def build(self):
        Lantern.last = self
        self.signature()
        self.saddle()
        for q in self.st.pieces:
            if q.name in ("rug-1", "rug1"):
                sd = int(q.name[3:])
                q.style, q.soft = f"rug{sd}", True
                MAPS["rug", sd] = Place(q, level=True)
            elif q.name == "rugc":
                MAPS["rugc"] = Place(q)
        return self.st


class Place(ClothMap):
    """`ClothMap` and the place of every point on the horse."""

    def __init__(self, p, level=False):
        super().__init__(p, level)
        A = np.array([[L.br(np.array(tuple(q))[None])[0] for q in row] for row in p.rows])
        self.X, self.Y, self.Z = A[..., 0], A[..., 1], A[..., 2]
        self.along = np.repeat(self.left[-2 if not level else 1][None], self.R, 0)
        self.right = self.along.max() - self.along


# ---------------------------------------------------------------------------------------------------------- the glow, the coat, the boards
def write_glow(st, sty, paths, most=1.0):
    """`_emisja.png` from what the layers marked with `glow`; glass that glows is no mirror."""
    em, done = np.zeros((L.ATLAS, L.ATLAS), np.float32), set()
    for k, p in enumerate(st.pieces):
        if p.kind != "grid" or p.rect in done or p.style not in ("lampglass", "rugc"):
            continue
        done.add(p.rect)
        x, y, w, h = [int(q) for q in p.rect]
        trap = p.uvmode == "trap"
        cv = P.Canvas(w, h, p.W, p.H, row_v=p.row_v if trap else None, row_len=p.row_len if trap else None, closed=p.closed, seed=k * 7 + 1)
        P.paint_piece(cv, sty[p.style], p.fold, p.row_v)
        if "em" in cv.__dict__:
            em[y:y + h, x:x + w] = cv.__dict__["em"]
    Image.fromarray((np.clip(em * most, 0, 1) * 255 + 0.5).astype(np.uint8), "L").save(paths[0].replace("_atlas", "_emisja"))


def tuck_rug(b, h):
    """After the common fit: under the flap the blanket stays under it."""
    for i, p in enumerate(b.st.pieces):
        if p.name in ("rug-1", "rug1"):
            for v in np.nonzero(b.piece == i)[0]:
                x, y, z = b.rest[v]
                if -1.30 < z < 0.40 and y > h.br(z, h.flap_low(z), h.flap_off(z, 1.0))[0][1] + 0.015:
                    b.rest[v, 0] = math.copysign(min(abs(x), h.flap(z, y)[0] - 0.075), x)
    L.set_points(b.ob, b.rest)


CLOSE = [("latarnia na pastorale", 160, 12, (1.75, 5.0, 0.9), 2.7),
         ("derka z rzedem latarn", 168, 40, (0.1, 3.3, 1.1), 3.4),
         ("drabinka, banka na oliwe, jarzmo", 118, 32, (0.5, 3.5, 0.6), 2.4),
         ("lina i jarzmo z lewej", 245, 24, (-0.7, 3.3, 0.6), 2.2),
         ("siodlo i latarnia na tybince", 76, 18, (0.3, 3.6, -0.4), 2.9),
         ("szczypce do knotow w pochwie", 292, 10, (-0.95, 2.5, -1.2), 2.0),
         ("knoty w sakwie", 66, 12, (0.9, 2.65, -1.1), 2.4),
         ("szal, dzwon, lampka na czole", 336, 8, (0, 3.9, -2.2), 3.4)]
CFG = dict(riders=("zelazny_lord", "straznik_lasu", "wladca_nocy"), hangs=("Latarnie", "Jarzmo", "Sprzet"), close=CLOSE, mid=(0, 3.35, -0.35), big=1.1,
           icon=((0, 3.35, -0.2), 6.9))

if __name__ == "__main__":
    import lux_board as B
    B.NOT_WORN = (*B.NOT_WORN, "Latarnie", "Jarzmo", "Sprzet", "Dzwonki", "Sakwa")
    if "--variant" in sys.argv:
        VARIANT = sys.argv[sys.argv.index("--variant") + 1]
    _texture = L.texture

    def texture(st, baked, sty, out, tag, **kw):
        paths = _texture(st, baked, sty, out, tag, **kw)
        write_glow(st, sty, paths)
        return paths
    L.texture = texture
    _settle = L.settle

    def settle(clash, frames, **kw):
        _settle(clash, frames, **kw)
        tuck_rug(clash.b, Lantern.last)
    L.settle = settle
    run(Lantern, styles, "gear_mountskin_lantern", "Czaprak strazy latarn", "art/mounts/gear/gear_mountskin_lantern.glb", "v3", **CFG)
