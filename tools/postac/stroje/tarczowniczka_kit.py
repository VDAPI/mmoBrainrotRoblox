"""Painters and small geometry of the outfit "Tarczowniczka Polnocy" (postac.tarczowniczka): raven feathers, woven
knotwork, scales, rune tablets, and the woman's preview (body, pivots and outfit under cialo_k's warp, with a head).
Canvas, base layers and renders: Pielgrzym's kit; metal, mail and skirt helpers: straz_switu.
"""

import importlib
import math
import os
import random
import sys

import bpy  # noqa: F401,I001
from mathutils import Matrix, Vector

import numpy as np

import cialo_k
import mag_szronu_paint as MP
import pielgrzym_kit as K
import pielgrzym_paint as P
from pielgrzym_geo import Piece, interp, lerp
from straz_switu import rim_dist, tint

BRONZE, BRONZE_L, BRONZE_D, PIT = "#A8703A", "#E0A868", "#5C3A1E", "#24190F"
AMBER, AMBER_L, AMBER_D = "#D8862A", "#FFCB6E", "#7A3A12"


# ---------------------------------------------------------------------------------------------------------------
# painters


def raven(seed=1, col="#12141A", sheen="#262D3A", rim="#8E9BAE", gloss="#29263A", splits=3, root=0.45, rim_k=0.55,
          tip_k=1.0, side_k=0.25):
    """One raven feather: near black, a blue sheen down one vane and a violet one down the other, slanted barbs, a
    pale thin rim (the feathers part from each other in the dusk), slits where the barbs came apart. tip_k = the size of the
    pale tip, side_k = how far the rim shows down the sides."""
    def f(cv):
        rg, rnd = np.random.default_rng(seed), random.Random(seed)
        x = cv.U - 0.5
        wd = cv.W / 2
        dist = np.abs(x) * 2 * wd
        cv.img[:] = P.hexf(col)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), rg)
        s = cv.sv - dist * 1.15
        cell = rg.random(2048).astype(np.float32)
        barb = cell[np.clip(((s + 0.006 * n) / 0.011 + 500).astype(int), 0, 2047)] * 2 - 1
        ph = np.sin(2 * math.pi * (s + 0.010 * n) / 0.036)
        band = np.exp(-((np.abs(x) * 2 - 0.45) / 0.30) ** 2) * (0.35 + 0.65 * cv.V)
        tint(cv, band * (x > 0) * (0.80 + 0.25 * barb), sheen)
        tint(cv, band * (x <= 0) * (0.62 + 0.25 * barb), gloss)
        tip = np.clip((cv.V - 0.80) / 0.2, 0, 1)
        tint(cv, tip * 0.35, sheen)
        edge = np.exp(-((1 - np.abs(x) * 2) / 0.10) ** 2)
        # the rim is light round the tip and hardly down the sides: the rows read as scales, not as stripes
        end = np.exp(-(np.clip((1 - cv.V) * cv.H - 0.030 * tip_k * (1 - 4 * x * x), 0, 9) / (0.022 * tip_k)) ** 2)
        tint(cv, np.maximum(edge * (side_k + 0.6 * np.clip(cv.V * 2.5 - 1.6, 0, 1)), end) * rim_k * (0.75 + 0.35 * barb), rim)
        cv.mul(1 + 0.10 * barb + 0.05 * ph)
        cv.hgt = 0.16 * ph + 0.10 * barb
        for _ in range(splits):
            s0, side, reach = rnd.uniform(0.35, 0.88) * cv.H, rnd.choice((-1, 1)), rnd.uniform(0.14, 0.30)
            m = (np.sign(x) == side) & (np.abs(x) > reach)
            g = np.exp(-((s - s0) / (0.006 + 0.028 * np.clip(np.abs(x) - reach, 0, 1))) ** 2) * m
            tint(cv, g * 0.85, "#07090F")
            cv.hgt = cv.hgt - 0.6 * g
        shaft = 0.011 * (1.25 - cv.V)
        tint(cv, np.exp(-((dist - shaft * 2.0) / 0.008) ** 2) * 0.6, "#080A12")
        on = np.clip(1.5 - dist / shaft, 0, 1) * (cv.V < 0.96)
        tint(cv, on * 0.55, "#6B7484")
        cv.hgt = np.maximum(cv.hgt, np.exp(-(dist / shaft / 1.4) ** 2) * 0.8)
        cv.mul(lerp(root, 1.0, np.clip(cv.V / 0.42, 0, 1)))
    return f


def down(rows=6, w=0.11, seed=8, col="#343C4A", rim="#93A1B4", dark="#12151C"):
    """Round feathers in rows, like scales: the wing's shoulder. Lighter than the wing's back, each with a shaft, barbs
    and the shadow of the row over it, so they read from the front."""
    def f(cv):
        k = (1 - cv.V) * rows  # the rows run from the bone (top) in to the neck
        cnt = max(4, round(cv.W / w))
        rg = np.random.default_rng(seed)
        lut = rg.random((rows + 3, cnt + 2)).astype(np.float32)
        img = np.broadcast_to(P.hexf(col), cv.img.shape) * 0.25
        hgt, done = np.zeros_like(cv.V), np.zeros_like(cv.V, bool)
        for j in range(rows, -2, -1):
            y = k - j
            u = cv.U * cnt + 0.5 * (j % 2)
            i = np.floor(u).astype(int) % cnt
            cu = (u - np.floor(u) - 0.5) * 2
            edge = 0.72 + 0.62 * np.sqrt(np.clip(1 - cu * cu, 0, 1))
            on = (y > 0) & (y < edge) & ~done
            v = np.clip(y / np.maximum(edge, 0.1), 0, 1)
            c = P.hexf(col)[None, None, :] * ((0.55 + 0.75 * v) * (0.85 + 0.3 * lut[j + 1, i]))[..., None]
            c = c * (1 + 0.10 * np.sin(2 * math.pi * (v * 5.0 - np.abs(cu) * 1.6)))[..., None]
            c = c + (P.hexf(rim) - c) * np.clip(np.exp(-((1 - v) / 0.15) ** 2) * 0.80 + 0.35 * np.exp(-(cu / 0.07) ** 2) * (v < 0.9), 0, 1)[..., None]
            c = c + (P.hexf(dark) - c) * (0.60 * np.clip(1 - v / 0.30, 0, 1))[..., None]
            img = np.where(on[..., None], c, img)
            hgt = np.where(on, 0.6 * v, hgt)
            done |= on
        cv.img, cv.hgt = img, hgt
    return f


def braid(cv, along, across, half, period, cols, dark, width, strands=3):
    """Woven strands along one axis (studs), really over and under each other."""
    h_best = np.full_like(along, -9.0)
    img, hgt = cv.img, cv.hgt
    for k in range(strands):
        t = 2 * math.pi * (along / period + k / strands)
        y = half * np.sin(t)
        slope = half * np.cos(t) * 2 * math.pi / period
        d = np.abs(across - y) / np.sqrt(1 + slope ** 2)
        h = np.cos(2 * t + (math.pi / 2 if strands == 3 else 0)) if strands == 3 else np.cos(t) * np.sign(np.cos(2 * t))
        on = d < width * 1.45
        win = on & (h > h_best)
        body = np.clip(1 - (d / width) ** 2, 0, 1)
        c = P.hexf(cols[k % len(cols)])[None, None, :] * (0.55 + 0.60 * body)[..., None]
        c = np.where((d < width)[..., None], c, P.hexf(dark)[None, None, :])
        img = np.where(win[..., None], c, img)
        hgt = np.where(win, np.where(d < width, 0.3 + 0.5 * body, -0.3), hgt)
        h_best = np.where(win, h, h_best)
    cv.img, cv.hgt = img, hgt


def lay_braid(where, width, offset=0.0, ground="#1E2534", cols=("#C98A3E", "#E3B878", "#A8602E"), line="#C98A3E",
              period=0.30, strand=0.028, half=0.30, dark="#0F131D"):
    """A woven band: where "bottom" / "top" / "edges" / "ring" (the whole rectangle, along U)."""
    def f(cv):
        if where == "bottom":
            a = cv.sv - offset
        elif where == "top":
            a = cv.H - offset - cv.sv
        elif where == "edges":
            a = cv.edge - offset
        elif where == "mid":  # a stripe down the middle
            a = cv.su + width / 2
        else:
            a = cv.sv - cv.H / 2 + width / 2
        m = (a > 0) & (a < width) & (cv.inside | cv.closed)
        keep, kh = cv.img.copy(), cv.hgt.copy()
        grain = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        cv.img = P.hexf(ground)[None, None, :] * (0.7 + 0.3 * grain)
        along = cv.sv if where in ("edges", "mid") else cv.su
        length = cv.H if where in ("edges", "mid") else cv.W
        per = length / max(1, round(length / period))
        braid(cv, along, a - width / 2, width * half, per, cols, dark, strand)
        for q in (0.012, width - 0.012):
            g = np.exp(-((a - q) / 0.008) ** 2)
            tint(cv, g, line)
            cv.hgt = np.maximum(cv.hgt, 0.5 * g)
        cv.img = np.where(m[..., None], cv.img, keep)
        cv.hgt = np.where(m, cv.hgt, kh)
        out = np.exp(-np.clip(np.where(a < 0, -a, a - width), 0, 1) / 0.03) * ~m
        cv.mul(1 - 0.30 * out)
    return f


def lay_sides(dark=0.58, x0=0.45, x1=0.93):
    """A ring's flanks sink into shadow (U runs from the back round): the waist reads narrower from the front."""
    def f(cv):
        x = np.abs(np.sin(2 * math.pi * cv.U))
        t = np.clip((x - x0) / (x1 - x0), 0, 1)
        k = 1 - dark * t * t * (3 - 2 * t)
        cv.img = cv.img * np.stack([k, k ** 0.96, k ** 0.88], axis=-1)
    return f


def lay_twill(period=0.056, strength=0.105, relief=0.5, seed=2):
    """Heavy woven wool: herringbone twill in upright stripes, uneven yarn, soft folds that fall straight down and open
    towards the hem. The relief is turned down to `relief`: wool, no carved stone."""
    def f(cv):
        rg = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), rg)
        stripe = 0.21
        t = np.abs(((cv.su / stripe) % 1.0) - 0.5) * stripe * 2  # the slant turns round at every stripe
        w = np.sin(2 * math.pi * (cv.sv + t * 1.1 + 0.004 * n) / period)
        yarn = np.repeat(rg.normal(0, 1, (cv.h + 1) // 2), 2)[:cv.h, None] * 0.5
        cv.mul(1 + strength * w * (0.8 + 0.4 * n) + 0.018 * yarn)
        x = cv.su / (0.80 + 0.20 * np.clip(1.4 - cv.sv / 1.2, 0, 1))
        sway = 0.25 * P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.9), rg)
        fold = 0.62 * np.sin(2 * math.pi * x / 0.37 + sway + 0.6) + 0.38 * np.sin(2 * math.pi * x / 0.23 + 2.0 - sway)
        cv.mul(1 + 0.13 * fold * (0.45 + 0.55 * np.clip(1.6 - cv.sv / 1.1, 0, 1)))
        cv.hgt = (cv.hgt + 0.70 * w) * relief
    return f


def lay_tooled(at=0.42, half=0.070, period=0.25):
    """Leather tooled by hand: a chain of loops, two cut lines that cross over and under, on a beaten ground."""
    def f(cv):
        n = max(4, round(cv.W / period))
        a = 2 * math.pi * n * (cv.su / cv.W + 0.5)
        v = cv.sv - at
        cut, up = np.zeros_like(v), np.zeros_like(v)
        for sg in (1, -1):
            c = sg * half * np.sin(a / 2)
            d = np.abs(v - c) / np.sqrt(1 + (half * math.pi * n / cv.W * np.cos(a / 2)) ** 2)
            strap = np.clip(1.5 - d / 0.017, 0, 1)
            line = np.exp(-((d - 0.026) / 0.0085) ** 2)
            over = np.cos(a / 2) * sg * np.where(np.sin(a / 4) > 0, 1, -1) > 0
            cut = np.where(over, cut * (1 - strap), cut)
            cut, up = np.maximum(cut, line * np.where(over, 1.0, 1 - up)), np.maximum(up, strap)
        for q in (half + 0.050, -half - 0.050):
            cut = np.maximum(cut, 0.8 * np.exp(-((v - q) / 0.006) ** 2))
        inside = np.abs(v) < half + 0.045
        cv.mul(np.where(inside & (up < 0.3), 0.84, 1.0))  # the ground beaten down
        tint(cv, up * 0.45, "#8A6040")
        tint(cv, cut * 0.80, PIT)
        cv.hgt = cv.hgt + 0.35 * up - 0.6 * cut
    return f


def lay_salt(at=0.40, col="#DAD5C9", strength=0.42, seed=6):
    """Sea salt dried into the wool: a pale bloom over the hem, its upper rim a little lighter."""
    def f(cv):
        rg = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.32), rg) + 0.35 * P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.07), rg)
        g = np.clip(0.75 + 0.5 * P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), rg), 0, 1)
        z = at + 0.075 * n - cv.sv
        tint(cv, np.exp(-(z / 0.045) ** 2) * strength * 0.30 * g, col)
        tint(cv, np.clip(z / 0.16, 0, 1) * strength * 0.70 * g, col)
    return f


def shield_face(cv):
    """The little round shield: rust-red boards (the Northern Mercenary's #A2442F), four pale rays, wear at the rim."""
    n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng)
    cv.img[:] = P.hexf("#A2442F")
    cv.mul(1 + 0.12 * n)
    q = np.abs(((cv.U * 4) % 1.0) - 0.5) * 2  # 1 on a ray, 0 between two
    ray = np.clip((q - 0.86) / 0.05, 0, 1)
    tint(cv, ray * 0.85, "#D9C49A")
    tint(cv, np.exp(-((q - 0.83) / 0.03) ** 2) * 0.55, "#3A1510")
    tint(cv, np.clip(1 - cv.V / 0.16, 0, 1) * 0.55, "#3A1510")
    tint(cv, np.clip((cv.V - 0.80) / 0.2, 0, 1) * 0.60, "#2A100C")


def lay_scales(rows, w=0.13, steel="#7E868F", light="#B9C0C6", dark="#1C1D22", warm=0.16, seed=4, lo=0.0, hi=1.0):
    """Overlapping scales of steel, one in six of bronze, each with a rivet, a bright lower rim and the shadow of the
    row over it; dark leather between them."""
    def f(cv):
        rg = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.14), rg)
        k = (cv.V - lo) / (hi - lo) * rows
        cnt = max(4, round(cv.W / w))
        lut = rg.random((rows + 3, cnt + 2)).astype(np.float32)
        img = np.broadcast_to(P.hexf(dark), cv.img.shape).copy()
        hgt = np.full_like(cv.V, -0.6)
        done = np.zeros_like(cv.V, bool)
        for j in range(rows, -1, -1):  # the upper row lies over the one below
            y = k - j
            u = cv.U * cnt + 0.5 * (j % 2)
            i = np.floor(u).astype(int) % cnt
            cu = (u - np.floor(u) - 0.5) * 2
            low = -0.20 + 0.42 * np.abs(cu) ** 2.4
            inside = (y > low) & (y < 1.02) & (np.abs(cu) < 0.93) & ~done
            q = lut[j, i]
            c = np.where((q < warm)[..., None], P.hexf(BRONZE)[None, None, :], P.hexf(steel)[None, None, :])
            tone = 0.80 + 0.30 * ((q * 7.3) % 1.0)
            dep = np.clip((y - low) / 1.1, 0, 1)
            c = c * (tone * (1.12 - 0.62 * dep ** 1.3) * (1 + 0.14 * n))[..., None]
            rim = np.exp(-((y - low - 0.05) / 0.045) ** 2)
            c = c + (np.where((q < warm)[..., None], P.hexf(BRONZE_L), P.hexf(light)) - c) * (rim * 0.55)[..., None]
            rv = np.hypot(cu * w / 2, (y - 0.42) * (cv.H * (hi - lo) / rows))
            c = np.where((rv < 0.013)[..., None], P.hexf(BRONZE_L)[None, None, :], c)
            c = np.where(((rv >= 0.013) & (rv < 0.021))[..., None], c * 0.45, c)
            img = np.where(inside[..., None], c, img)
            hgt = np.where(inside, 0.75 * (1 - dep) - 0.1 * cu ** 2, hgt)
            done |= inside
        m = (cv.V >= lo) & (cv.V <= hi)
        cv.img = np.where(m[..., None], img, cv.img)
        cv.hgt = np.where(m, hgt, cv.hgt)
        tint(cv, np.clip(n * 0.9 - 0.35, 0, 1) * m * 0.30, "#4A3A2C")
    return f


def lay_rune(k=0, col="#B8662A", size=0.34):
    """One rune cut into a tablet and rubbed with ochre, a hole for the thong."""
    def f(cv):
        def draw(d):
            x, y = cv.px(0, cv.H * 0.44)
            MP.rune(d, x, y, cv.H * size * cv.ppu, P.rgb8(P.hexf(col)), k)
            x, y = cv.px(0, cv.H * 0.90)
            r = 0.012 * cv.ppu
            d.ellipse((x - r, y - r, x + r, y + r), fill=(26, 18, 12))
        cv.overlay(draw, relief=-0.6)
    return f


def amber(cv):
    """A polished lump of amber: a dark rim, a glowing middle, cloudy threads."""
    n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng)
    v = np.clip(cv.V + 0.10 * n, 0, 1)
    cv.img[:] = P.hexf(AMBER)
    tint(cv, np.clip(1 - v * 2.4, 0, 1) * 0.8, AMBER_D)
    tint(cv, np.clip((v - 0.45) * 1.7, 0, 1) * 0.9, AMBER_L)
    tint(cv, np.clip(n * 1.5 - 0.7, 0, 1) * 0.5, "#A04A14")


def horn_paint(cv):
    P.base(cv, "#8E7350", weave=0.0, mottle=0.12)
    n = P.slub_noise(cv, 0.9)
    tint(cv, np.clip(1.15 - cv.V * 1.6, 0, 1) * 0.55, "#D2BC90")
    tint(cv, np.clip((cv.V - 0.45) * 2.0, 0, 1), "#2A211B")
    tint(cv, np.clip(n * 0.8, 0, 1) * 0.35, "#5A432C")


def fur(seed=1, root="#33302E", mid="#7E7468", tip="#C9BEAA", density=900.0):
    """Hair hanging down in locks."""
    def f(cv):
        cv.img[:] = P.hexf(root)
        rnd = random.Random(seed)
        n = int(density * cv.W * cv.H)
        items = sorted(((rnd.random() * 1.06 - 0.03) for _ in range(n)))

        def draw(d):
            for sv in items:
                x, y = cv.px((rnd.random() - 0.5) * cv.W, sv * cv.H + 0.05)
                L = rnd.uniform(0.07, 0.14) * cv.ppu
                a = math.pi / 2 + rnd.gauss(0, 0.22)
                w = max(1, int(0.012 * cv.ppu))
                c = P.hexf(mid) * rnd.uniform(0.65, 1.15)
                m = (x + math.cos(a) * L * 0.55, y + math.sin(a) * L * 0.55)
                d.line((x, y, *m), fill=P.rgb8(c), width=w + 1)
                d.line((*m, m[0] + math.cos(a + 0.2) * L * 0.45, m[1] + math.sin(a + 0.2) * L * 0.45),
                       fill=P.rgb8(lerp(c, P.hexf(tip), rnd.uniform(0.3, 0.9))), width=w)
        cv.overlay(draw, relief=0.25)
    return f


def leather_plates(rows=(0.10,), seed=3):
    """Tooled leather: two sunk lines round the rim, a row of bronze studs."""
    def f(cv):
        d = rim_dist(cv)
        for b in (0.035, 0.055):
            g = np.exp(-((d - b) / 0.006) ** 2)
            tint(cv, g * 0.7, PIT)
            cv.hgt = cv.hgt - 0.5 * g

        def dots(dr):
            for sv in rows:
                h = cv.half_at(sv) if not cv.closed else cv.W / 2
                m = max(4, int(2 * h / 0.13))
                r = 0.019 * cv.ppu
                for k in range(m):
                    x, y = cv.px(lerp(-h, h, (k + 0.5) / m), sv)
                    dr.ellipse((x - r * 1.6, y - r * 1.4, x + r * 1.6, y + r * 1.8), fill=(24, 16, 10, 220))
                    dr.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(BRONZE)))
                    dr.ellipse((x - r * .6, y - r * .7, x + r * .1, y), fill=P.rgb8(P.hexf(BRONZE_L)))
        cv.overlay(dots, relief=0.8)
    return f


# ---------------------------------------------------------------------------------------------------------------
# geometry


def catmull(pts, u):
    """The curve through pts at u 0..1."""
    n = len(pts) - 1
    t = min(max(u, 0.0), 1.0) * n
    i = min(n - 1, int(t))
    t -= i
    p = [pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n, i + 2)]]
    return ((p[1] * 2) + (p[2] - p[0]) * t + (p[0] * 2 - p[1] * 5 + p[2] * 4 - p[3]) * t * t
            + (p[1] * 3 - p[0] - p[2] * 3 + p[3]) * t ** 3) * 0.5


# a feather's width: fullest in the middle, then it tapers into a round tip
WIDTH = (0.0, 0.18, 0.42, 0.62, 0.76, 0.87, 0.94, 0.98), (0.55, 0.86, 1.0, 0.97, 0.87, 0.67, 0.44, 0.24)


def waist_ease(p, shape="k3", sigma=0.42):
    """The woman's warp draws the torso's cloth in at the waist with sharp turns in height; a long feather over it would
    break there. This moves the point the other way, so that on her the waist's draw is one soft bow."""
    s = cialo_k.SHAPES[shape]
    k = []
    for key in ("width", "depth"):
        hs = [(math.exp(-(d / sigma) ** 2 / 2), cialo_k.table(s[key], p.z + d)) for d in (q * sigma / 3 for q in range(-6, 7))]
        k.append(sum(a * b for a, b in hs) / sum(a for a, _ in hs) / cialo_k.table(s[key], p.z))
    return Vector((p.x * k[0], p.y * k[1], p.z))


def plume(name, a, b, c, w, nfun, style, wt, layer, ts=(0.0, 0.30, 0.62, 0.80, 0.94), lens=False, fix=None, bow=0.010, ease=False):
    """One feather along the curve a - b - c (b pulls it): a strip of three points a row (edge, shaft, edge), or with
    `lens` a closed one with a back. fix(point) moves a finished point (off the cloth, off the arms): the
    moves become one bow along the shaft, so the feather never breaks."""
    rows = []

    def at(t):
        return a * (1 - t) ** 2 + b * (2 * t * (1 - t)) + c * (t * t)

    us = [*ts, 1.0]
    move = [(fix(at(t)) - at(t)).y if fix else 0.0 for t in us]
    na, nc = (nfun(at(0.25)) + nfun(a)).normalized(), (nfun(at(0.75)) + nfun(c)).normalized()
    norm = [na.lerp(nc, t).normalized() for t in us]  # one even turn from the root to the tip
    end = (move[0], move[-1])
    bow_y = max(max(0.0, m - lerp(*end, t)) / (4 * t * (1 - t)) for t, m in zip(us[1:-1], move[1:-1]))
    move = [lerp(*end, t) + bow_y * 4 * t * (1 - t) for t in us]
    pts = [at(t) + Vector((0, m, 0)) for t, m in zip(us, move)]
    for j, t in enumerate(ts):
        p, d = pts[j], (pts[j + 1] - pts[max(0, j - 1)]).normalized()
        n = norm[j]
        n = (n - d * n.dot(d)).normalized()
        s = d.cross(n).normalized()
        k = interp(t, WIDTH[0], WIDTH[1]) * w / 2
        row = [p - s * k - n * bow, p + n * bow, p + s * k - n * bow]
        if lens:
            row.append(p - n * bow * 1.4)
        rows.append(row)
    tip = pts[-1]
    if ease:
        rows, tip = [[waist_ease(q) for q in row] for row in rows], waist_ease(tip)
    return Piece(name, layer, "feather", style, wt, rows=rows, closed=lens, uvmode="norm", caps=(None, tip), share=style,
                 inside=sum((q for row in rows for q in row), Vector()) / (len(rows) * len(rows[0])) if lens
                 else at(0.5) - nfun(at(0.5)) * 0.4)


# ---------------------------------------------------------------------------------------------------------------
# the woman


def to_woman(body, objs, shape="k3"):
    """The body, its pivots and the outfit under the woman's warp (all skinned, so she walks and runs)."""
    warp = cialo_k.Warp(shape)
    K.set_pose(body, "rest")
    for part, ob in body.parts.items():
        warp.mesh(ob, part)
    for ob in objs:
        ren = {}
        for g in ob.vertex_groups:  # the cloak's bones hang from the torso
            if g.name.startswith("Cape"):
                ren[g.name], g.name = "UpperTorso_" + g.name, "UpperTorso_" + g.name
        point = warp.point
        warp.point = lambda part, p, point=point: point("UpperTorso" if part.startswith("UpperTorso") else part, p)
        warp.mesh(ob)
        warp.point = point
        for old, new in ren.items():
            ob.vertex_groups[new].name = old
    moved = warp.joints()
    arm = body.arm
    import cialo_b
    near = {tuple(round(c, 3) for c in Vector(v)): moved[k] for k, v in cialo_b.JOINTS.items()}
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    mw, inv = arm.matrix_world.copy(), arm.matrix_world.inverted()
    for b in arm.data.edit_bones:
        b.use_connect = False
    for b in arm.data.edit_bones:
        h = mw @ b.head
        to = near.get(tuple(round(c, 3) for c in h))
        if to is not None and (to - h).length > 1e-5:
            b.head += inv.to_3x3() @ (to - h)
            b.tail += inv.to_3x3() @ (to - h)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def her_head(body, hair="hair_k_halfup", face="face_k_runa", color="#B98A4A", skin="#E3B48E", eyes="#4F6F8F"):
    """A woman's head on the Head bone in place of the template's block (GLOWA_LIB: where scipy is)."""
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "glowa")
    for q in (here, os.environ.get("GLOWA_LIB", "/tmp/r21py")):
        if q not in sys.path:
            sys.path.append(q)
    sys.path.insert(0, here)
    import rzezba as rz
    import scena
    import twarze
    import wlosy
    shape, look = twarze.FACES[face]
    s = rz.Sculpt(shape)
    obs = list(scena.head(s, look, skin, eyes).values())
    obs.append(scena.brows(s, twarze.BROWS.get(face, "brows_k1"), color))
    if hair:
        obs += list(wlosy.to_blender(importlib.import_module("fryzury." + hair).build(), hair, color).values())
    for ob in obs:
        ob.data.transform(Matrix.Translation((0, 0, scena.HEAD_AT)) @ Matrix.Rotation(math.pi, 4, "Z"))
        ob.vertex_groups.new(name="Head").add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
        ob.modifiers.new("arm", "ARMATURE").object = body.arm
    m = bpy.data.materials.get("B_Skin")
    if m and m.use_nodes:
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(skin), 1)
    body.parts["Head"].hide_render = True
    return obs


STYLES = ("hair_k_bob", "hair_k_crown", "hair_k_halfup", "hair_k_highpony", "hair_k_waves", "hair_k_sidebraid", "hair_k_lowpony",
          "hair_k_chignon", "hair_k_twinbraids", "hair_k_pixie")


def ortho(cam, yaw, centre, scale, up=0.18):
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), up)).normalized()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    cam.location = Vector(centre) + d * 14
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def through(a, b, tol=0.02):
    """How many vertices of mesh a lie behind the outer face of b (seen from behind): hair sunk into the feathers."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    tr = []
    for ob in b:
        me = ob.evaluated_get(dg).to_mesh()
        tr.append(BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        ob.evaluated_get(dg).to_mesh_clear()
    sunk = seen = 0
    deep = 0.0
    for ob in a:
        me = ob.evaluated_get(dg).to_mesh()
        for v, n in ((ob.matrix_world @ v.co, v.normal) for v in me.vertices):
            if v.z < 1.95 and n.y > 0.2 and v.y > 0:  # the hair's visible back
                seen += 1
                ys = [h[0].y for t in tr for h in [t.ray_cast(Vector((v.x, 3, v.z)), Vector((0, -1, 0)), 3.0)] if h[0] is not None]
                if ys and max(ys) > v.y + tol:
                    sunk += 1
                    deep = max(deep, max(ys) - v.y)
        ob.evaluated_get(dg).to_mesh_clear()
    return {"wlosy_z_tylu": seen, "schowane": sunk, "najglebiej": round(deep, 3)}


def through_cloak(body, objs, poses=("rest", "walk", "run"), tol=0.012):
    """What comes out through the cloak and the wings from the inside: points of the legs, boots, skirts
    and arms that lie behind the outer face of layer L5 (seen from behind; a boot kicked out under the hem counts too when some of the
    cloak hangs farther in), how many and how deep (studs), and the faces that really cut the cloth."""
    from mathutils.bvhtree import BVHTree
    from pielgrzym_geo import Y
    back = next(ob for ob in objs if ob.name.startswith("L5_"))
    ranges = [(a, int(b), int(c)) for a, b, c in (r.split(",") for r in back["piece_ranges"].split(";"))]
    lo, hi = next((b, c) for a, b, c in ranges if a == "cloak")
    sets = {"nogi": ("UpperLeg", "LowerLeg", "Foot", "L7_"), "spodnica": ("L2_", "L3_", "L6_"), "rece": ("LowerArm", "Hand")}
    out = {}
    for pose in poses:
        K.set_pose(body, pose)
        dg = bpy.context.evaluated_depsgraph_get()

        def mesh(ob):
            me = ob.evaluated_get(dg).to_mesh()
            v, f = [ob.matrix_world @ q.co for q in me.vertices], [tuple(p.vertices) for p in me.polygons]
            ob.evaluated_get(dg).to_mesh_clear()
            return v, f
        v, f = mesh(back)
        cloth = BVHTree.FromPolygons(v, [p for p in f if all(lo <= i < hi for i in p)])
        whole = BVHTree.FromPolygons(v, f)
        for key, names in sets.items():
            tree = whole if key == "rece" else cloth
            bad, deep, cut, zs = 0, 0.0, set(), []
            for ob in list(body.parts.values()) + list(objs):
                if ob is back or not any(n in ob.name for n in names):
                    continue
                v, f = mesh(ob)
                cut |= {(ob.name, i) for i, _ in BVHTree.FromPolygons(v, f).overlap(tree)}
                for p in v:
                    h = tree.ray_cast(Vector((p.x, 4.0, p.z)), -Y, 8.0)
                    if p.y > -0.1 and h[0] is not None and p.y > h[0].y + tol:
                        bad, deep = bad + 1, max(deep, p.y - h[0].y)
                        zs.append(p.z)
            out[f"{pose}:{key}"] = {"punkty": bad, "najglebiej": round(deep, 3), "przeciete_scianki": len(cut), **({"co": sorted({n for n, _ in cut})} if cut else {}),
                                    **({"z": [round(min(zs), 2), round(max(zs), 2)]} if zs else {})}
    K.set_pose(body, "rest")
    return out


def hair_board(body, objs, path, styles=STYLES):
    """The outfit with the women's hairstyles, from behind and 3/4 from the front."""
    from PIL import Image
    cam = K.setup_scene((300, 330), 20)
    back = [ob for ob in objs if ob.name in ("L5_Plaszcz", "L4_Zbroja")]
    ims, rep = [], {}
    for k, st in enumerate(styles):
        obs = her_head(body, st, color=("#B98A4A", "#3A2A20", "#8E3F22", "#5A3A24", "#1C1A1E")[k % 5])
        rep[st] = through([ob for ob in obs if ob.name.startswith(st)], back)
        pair = []
        for yaw in (180.0, -35.0):
            ortho(cam, yaw, (0, 0, 1.75), 3.5)
            pair.append(K.label(K.render_to(path + ".t.png"), st.replace("hair_k_", "") if yaw == 180 else ""))
        ims.append(pair)
        for ob in obs:
            bpy.data.objects.remove(ob, do_unlink=True)
    w, h = ims[0][0].size
    n = len(ims) // 2
    sheet = Image.new("RGB", (w * n, h * 4))
    for k, (a, b) in enumerate(ims):
        sheet.paste(a, ((k % n) * w, (k // n) * 2 * h))
        sheet.paste(b, ((k % n) * w, (k // n) * 2 * h + h))
    sheet.save(path)
    print("  HAIR", rep)
    return rep


def pair_board(body, glb, path):
    """She beside the man in the Northern Mercenary (his GLB on body B), from the front and from behind."""
    from PIL import Image
    import scena
    import rzezba as rz
    import twarze
    import wlosy
    had = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    root = bpy.data.objects.new("man", None)
    bpy.context.scene.collection.objects.link(root)
    new = [ob for ob in bpy.data.objects if ob not in had and ob is not root]
    for ob in new:
        if ob.name.startswith("Icosphere"):
            ob.hide_render = True
        if ob.parent is None:
            ob.parent = root
    for m in bpy.data.materials:
        if m.name.startswith("B_Skin.") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin("#D6A57C"), 1)
    shape, look = twarze.FACES["face_stern"]
    s = rz.Sculpt(shape)
    obs = list(scena.head(s, look, "#D6A57C", "#6B4A2E").values()) + [scena.brows(s, "brows_1", "#3A2A20")]
    obs += list(wlosy.to_blender(importlib.import_module("fryzury.hair_short").build(), "man_hair", "#3A2A20").values())
    for ob in obs:
        ob.data.transform(Matrix.Translation((0, 0, scena.HEAD_AT)) @ Matrix.Rotation(math.pi, 4, "Z"))
        ob.parent = root
    cam = K.setup_scene((900, 760), 28)
    ims = []
    for yaw in (-14.0, 180.0):
        root.location = (-2.9 if yaw < 90 else -2.9, 0, 0)
        ortho(cam, yaw, (-1.45, 0, 0.55), 6.9)
        ims.append(K.render_to(path + ".t.png"))
    sheet = Image.new("RGB", (ims[0].width * 2, ims[0].height))
    for k, im in enumerate(ims):
        sheet.paste(im, (k * im.width, 0))
    sheet.save(path)
    for ob in new + obs + [root]:
        bpy.data.objects.remove(ob, do_unlink=True)
