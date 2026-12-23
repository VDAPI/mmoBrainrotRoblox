"""Outfit "Rekrut Straży" (postac.baza_wojownik): the Warrior's default outfit (free, from the first minute), on body
B v3 (tools/postac/cialo_b.py).

A man with a trade, not a hero: the richness is in the layers, seams and small things. The signature, read from behind
and from the front in the player's camera, is the asymmetry: a short faded red cape over the LEFT shoulder and arm,
pinned with a forged clasp, and one big hammered steel pauldron on the RIGHT one, over a cream-grey gambeson quilted
in vertical channels. (The Gate Warden has the pauldron on the left, a red panel down the right half of the back and
blue diamond quilting; the Iron Lord is blackened full plate.)

Layers (separate objects, one 1024 atlas, each a layered accessory):
  L1_Przeszywanica  the gambeson: body, skirt to mid-thigh, padded sleeves, standing collar, the linen shirt's edge
  L2_Spodnie        woollen trousers with knee patches, tucked into the boots
  L3_Napiersnik     the plain breastplate (rolled rim, rivets, a dent), its fauld lame, crossed straps on the back
  L3_Naramiennik    the big pauldron: dome, lames down the arm, its strap
  L4_Pas            wide belt, buckle, the weapon ring in a frog, pouch, waterskin
  L5_Karwasze       laced leather vambraces, the wrapped right palm
  L5_Peleryna       the cape (bones Cape1, Cape2), its rolled neck, the clasp, the recruit's token
  L6_Buty           boots with a turned cuff, a buckled strap

Directions:
  v1a "Warta"    a cape slung over the shoulder and arm, long tail at the outer back; a round pauldron with 3 lames
  v1b "Zaciag"   a narrow cape hanging straight down the left half of the back to the knee; a two-plate pauldron with
                 a neck guard; a short breastplate with a keel
  v4             v1a developed (the only variant kept up to date; as rendered: v2 commit 1d5318249, v3 469391803); see
                 art/zespol/postac/baza_wojownik/WPISY.md

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/baza_wojownik.py --templates DIR --out DIR --variant v4
     [--fast] [--no-render] [--no-check]   env BW_ONLY=sheet,close,player,front,roblox,sliders,hair picks the renders
The kit and generic painter layers come from uczen_akademii / zelazny_lord (imported, not copied).
"""

import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))

import bpy  # noqa: E402,I001
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
import zelazny_lord_paint as ZP  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, ss, interp, lerp, w_fixed, w_arm, w_leg, w_foot, fold_rows  # noqa: E402
from uczen_akademii import (lay_ash_dust, lay_band, lay_creases, lay_hem_wear, lay_highlight_cap,  # noqa: E402
                            lay_linen_folds, lay_patch, lay_scuffs, lay_sewn_seams, outward, on_skirt, skirt_at,
                            skirt_like, skirt_w, torso_w, cells)

ATLAS = K.ATLAS
VARIANT = "v1a"

CREAM, CREAM_D, CREAM_L = "#968E7D", "#5F594E", "#B5AD9B"
LINEN, LINEN_D = "#C9BD9F", "#968A6C"
RED, RED_D, RED_L = "#80342E", "#4C201C", "#96625A"
STEEL, STEEL_D, STEEL_L = "#8C9298", "#4B5058", "#B9BFC5"
LEATHER, LEATHER_D, LEATHER_L = "#5A3F2A", "#34241A", "#7D5B3E"
WOOL, WOOL_D = "#45413F", "#2C2A2A"
IRON = "#5C6066"
BRASS = "#A58445"

K.SLOTS.append("steel")
K.SLOT_PROPS["steel"] = (0.48, 0.45, 0.0, 0.0)
K.SLOT_PROPS["iron"] = (0.55, 0.60, 0.0, 0.0)
K.SLOTS.append("iron")
K.SLOT_PROPS["linen"] = (0.92, 0.0, 0.08, 0.0)
K.SLOT_PROPS["leather"] = (0.62, 0.0, 0.0, 0.0)

CAPE_CHAIN = [("Cape1", Vector((0.45, 0.46, 1.45)), Vector((0.55, 0.62, 0.60))),
              ("Cape2", Vector((0.55, 0.62, 0.60)), Vector((0.62, 0.78, -0.50)))]
CAPE_SWING = {"rest": (0.0, 0.0), "walk": (9.0, 8.0), "run": (15.0, 19.0)}


def is_b():
    return VARIANT == "v1b"


def vnum():
    return int("".join(c for c in VARIANT if c.isdigit()))


# ---------------------------------------------------------------------------------------------------------------
# painter layers


_paint_piece = P.paint_piece


def paint_piece(cv, st, fold=None, row_v=None):
    """The kit's painter plus kind "steel" (from the Iron Lord's paint module)."""
    if st.get("kind") != "steel":
        return _paint_piece(cv, st, fold, row_v)
    cv.relief = st.get("relief", 0.0)
    ZP.steel(cv, st["col"], st.get("rims", True), st.get("rim_col", STEEL_L), st.get("rim_w", 0.03),
             st.get("lames"), st.get("bright", 0.0), st.get("grime", 0.5), st.get("recess", 1.7))
    for layer in st.get("layers", []):
        layer(cv)


P.paint_piece = paint_piece


def noise(cv, cell, seed):
    return P.value_noise(cv.h, cv.w, max(3, cv.ppu * cell), np.random.default_rng(seed))


def mix(cv, m, col, shade=True):
    """Blends the image toward `col` by the mask m (0..1), keeping the painted light and dark."""
    c = P.hexf(col)[None, None, :]
    if shade:
        c = c * cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
    cv.img = cv.img * (1 - m[..., None]) + c * m[..., None]


CHANNELS = {}  # piece name -> the seams' positions (0..1 across the piece) taken from its modelled tubes


def lay_channels(n, seed=1, tack=0.0, depth=1.0, across=False, key=None):
    """Channel quilting: n padded tubes across the piece's full width, running with the cloth (they follow the flare),
    of slightly uneven width; a dark sunk seam between two, with a pale running stitch beside it; tack > 0: a row of
    short cross stitches every `tack` studs. across: the tubes run round the piece (a collar)."""
    def f(cv):
        if across:
            fr = cv.V
        else:
            fr = 0.5 + 0.5 * cv.su / np.maximum(cv.half, 1e-3)
        wob = noise(cv, 0.5, seed) * 0.09
        if key in CHANNELS:  # the seams lie where the modelled tubes meet
            pos = CHANNELS[key]
            a = np.interp(np.clip(fr, 0, 1), pos, np.arange(len(pos))) + 0.4 * wob
        else:
            a = fr * n + wob
        k = a - np.floor(a)
        r = np.random.default_rng(seed)
        idx = np.clip(np.floor(a).astype(int) + 2, 0, n + 4)
        tone = (1 + r.uniform(-0.055, 0.055, n + 5))[idx]
        puff = np.sin(np.pi * np.clip(k, 0, 1)) ** 0.62
        d = np.minimum(k, 1 - k)
        seam = np.exp(-(d / 0.075) ** 2)
        lit = np.exp(-((k - 0.34) / 0.20) ** 2)
        # pulled cloth: small creases running off the seams
        cr = np.sin(cv.sv * 2 * math.pi / 0.062 + noise(cv, 0.12, seed + 3) * 3.4) * np.exp(-(d / 0.17) ** 2)
        if across:
            cr = np.sin(cv.su * 2 * math.pi / 0.062 + noise(cv, 0.12, seed + 3) * 3.4) * np.exp(-(d / 0.17) ** 2)
        cv.mul(tone * (0.80 + 0.22 * puff * depth + 0.09 * lit) * (1 - 0.24 * seam) * (1 + 0.07 * cr))
        cv.hgt = cv.hgt + 1.1 * depth * puff - 0.35 * seam + 0.08 * cr
        along = cv.su if across else cv.sv
        dash = (np.sin(along * 2 * math.pi / 0.066) > -0.15) & (np.abs(k - 0.115) < 0.020 * max(1.0, 0.16 / (cv.W / n)))
        mix(cv, dash * 0.65, "#D9D0BA", False)
        if tack:
            v = cv.sv / tack + 0.5 * (np.floor(a) % 2) + noise(cv, 0.3, seed + 5) * 0.06  # tied down, staggered
            q = (v - np.floor(v) - 0.5) * tack
            t = np.exp(-(q / 0.030) ** 2) * np.exp(-((k - 0.5) / 0.24) ** 2)
            cv.mul(1 - 0.20 * t + 0.07 * np.exp(-((q - 0.05) / 0.03) ** 2) * np.exp(-((k - 0.5) / 0.24) ** 2))
            cv.hgt = cv.hgt - 0.7 * t
            mix(cv, (np.abs(q) < 0.008) * (np.abs(k - 0.5) < 0.13) * 0.75, "#D9D0BA", False)
    return f


def lay_grime(col="#4B4034", amount=0.4, height=0.5, seed=3, top=0.0):
    """Travel dirt climbing from the hem in tongues; top: sweat and rubbing at the upper edge."""
    def f(cv):
        n = noise(cv, 0.22, seed) * 0.6 + noise(cv, 0.07, seed + 1) * 0.4
        m = np.clip(1 - cv.sv / (height * (1 + 0.55 * n)), 0, 1) ** 1.3 * amount
        if top:
            m = np.maximum(m, np.clip(1 - (cv.H - cv.sv) / (0.16 * (1 + 0.5 * n)), 0, 1) * top)
        blot = np.clip((noise(cv, 0.35, seed + 2) - 0.45) * 2, 0, 1) * amount * 0.35
        mix(cv, np.clip(np.maximum(m, blot), 0, 1), col)
    return f


def lay_edge(col, width, amount=0.8, bottom=True, top=False, edges=True, stitch=None):
    """A bound edge: a strip of another cloth folded over it, with a shadow under it and a running stitch."""
    def f(cv):
        d = np.full_like(cv.sv, 9.0)
        if bottom:
            d = np.minimum(d, cv.sv)
        if top:
            d = np.minimum(d, cv.H - cv.sv)
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        m = (d < width).astype(np.float32)
        mix(cv, m * amount, col)
        cv.mul(1 - 0.30 * np.exp(-((d - width - 0.012) / 0.014) ** 2))
        cv.mul(1 + 0.16 * np.exp(-((d - width * 0.45) / (width * 0.3)) ** 2))
        cv.hgt = np.maximum(cv.hgt, m * 0.5)
        if stitch:
            run = np.where(cv.sv < width * 1.05, cv.su, cv.sv)
            s = (np.abs(d - width * 0.80) < 0.005) & (np.sin(run * 2 * math.pi / 0.050) > -0.1)
            mix(cv, s * 0.62, stitch, False)
    return f


def lay_fade(seed=5, amount=0.42, col=RED_L):
    """Sun-faded wool: only the ridges of the folds bleached toward a dusty rose, uneven."""
    def f(cv):
        lum = cv.img.mean(axis=2)
        r = lum / max(1e-3, float(lum.mean()))
        n = noise(cv, 0.4, seed) * 0.5 + noise(cv, 0.1, seed + 1) * 0.3
        m = np.clip((r - 1.05) * 3.0 + 0.20 * n, 0, 1) * amount
        mix(cv, m, col)
    return f


def lay_front_light(amount=0.1):
    """The cape's front flap (the first third of every row) a touch lighter: in the game's light it read as wine."""
    def f(cv):
        fr = np.clip((cv.su + cv.half) / np.maximum(1e-4, 2 * cv.half), 0, 1)
        cv.mul(1 + amount * np.clip((0.52 - fr) / 0.20, 0, 1))
    return f


def lay_side_seam(fracs, w=0.030):
    """The trousers' outer seam: a felled ridge with a dark ditch behind it and a pale running stitch on each side."""
    def f(cv):
        for fr in fracs:
            d = cv.su - fr * cv.half + 0.010 * noise(cv, 0.3, 7)
            cv.mul(1 + 0.30 * np.exp(-((d - 0.004) / (w * 0.42)) ** 2))
            cv.mul(1 - 0.52 * np.exp(-((d + w * 0.85) / 0.009) ** 2) - 0.20 * np.exp(-((d - w * 1.0) / 0.012) ** 2))
            cv.hgt = cv.hgt + 0.7 * np.exp(-(d / (w * 0.6)) ** 2)
            s = (np.abs(np.abs(d) - w * 1.75) < 0.0065) & (np.sin(cv.sv * 2 * math.pi / 0.070) > -0.1)
            mix(cv, s * 0.75, LINEN_D, False)
    return f


def lay_rubbed(spots, col="#857B6C", amount=0.72, seed=3):
    """Cloth rubbed thin: pale threadbare spots (su, sv, half width, half height), ragged, the weave showing."""
    def f(cv):
        n = noise(cv, 0.09, seed) * 0.6 + noise(cv, 0.03, seed + 1) * 0.5
        th = 0.75 + 0.25 * np.sin((cv.su + cv.sv) * 2 * math.pi / 0.030)
        for su, sv, a, b in spots:
            q = np.sqrt(((cv.su - su) / a) ** 2 + ((cv.sv - sv) / b) ** 2)
            m = np.clip((1.0 - q + 0.55 * n) * 1.6, 0, 1) * np.clip(1.25 - q, 0, 1) * th * amount
            mix(cv, m, col, False)
            cv.hgt = cv.hgt - 0.25 * m
    return f


def lay_flat_rivets(n=4, inset=0.050, r_=0.021):
    """n flat hammered rivets along the lower (back) edge: a disc with a dark ring and one soft light, no dome."""
    def f(cv):
        def draw(d):
            h = cv.half_at(inset)
            for k in range(n):
                x, y = cv.px(h * (2 * (k + 0.5) / n - 1) * 0.86, inset)
                q = r_ * cv.ppu
                d.ellipse((x - q * 1.35, y - q * 1.35, x + q * 1.35, y + q * 1.35), fill=(40, 40, 42, 170))
                d.ellipse((x - q, y - q, x + q, y + q), fill=P.rgb8(P.hexf("#858B92")))
                d.ellipse((x - q * .6, y - q * .7, x + q * .5, y + q * .2), fill=P.rgb8(P.hexf("#A3A9AF")))
        cv.overlay(draw, relief=0.25)
    return f


def lay_stripe(sv, width, col, alpha=0.75, seed=9):
    """The blanket stripe woven in above the hem, rubbed away in places."""
    def f(cv):
        n = noise(cv, 0.09, seed) * 0.6 + noise(cv, 0.3, seed + 1) * 0.4
        m = np.clip((width / 2 - np.abs(cv.sv - sv)) / 0.008, 0, 1)
        mix(cv, m * np.clip(alpha * (1.05 + 0.55 * n), 0, 1), col)
    return f


def lay_hammer(seed=1, amount=0.10, size=0.075):
    """Hammer marks left on the plate: shallow facets, each with a lit and a dark side."""
    def f(cv):
        r = random.Random(seed)
        h = np.zeros((cv.h, cv.w), np.float32)
        for _ in range(int(cv.W * cv.H / size ** 2 * 1.1)):
            x, y, e = r.uniform(0, cv.w), r.uniform(0, cv.h), size * r.uniform(0.6, 1.15) * cv.ppu
            x0, x1, y0, y1 = max(0, int(x - e)), min(cv.w, int(x + e) + 1), max(0, int(y - e)), min(cv.h, int(y + e) + 1)
            if x0 >= x1 or y0 >= y1:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            q = np.clip(1 - ((xx - x) ** 2 + (yy - y) ** 2) / (e * e), 0, 1)
            h[y0:y1, x0:x1] = np.minimum(h[y0:y1, x0:x1], -q)
        gy, gx = np.gradient(K.blur(h, 1.0))
        cv.mul(1 + np.clip((gx + gy) * cv.ppu * size * 0.35, -1, 1) * amount * 1.6)
        cv.hgt = cv.hgt + 2.2 * amount * h
    return f


def lay_rim(width=0.036, col="#A4AAB0"):
    """The rolled rim on the lower and open edges only (a dome has none at its top)."""
    def f(cv):
        d = np.minimum(cv.sv, np.clip(cv.edge, 0, None))
        t = np.clip(d / width, 0, 1)
        m = (d < width).astype(np.float32)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(col) * (0.72 + 0.5 * np.sin(np.pi * t))[..., None] * m[..., None]
        cv.mul(1 - 0.75 * np.exp(-((d - width) / 0.007) ** 2))
        cv.hgt = np.maximum(cv.hgt, m * 0.7 * np.sin(np.pi * t))
    return f


def lay_dent(su, sv, r, strength=1.0):
    """A dent hammered half back out: dark where it falls away from the light, a bright lower lip, a scratch."""
    def f(cv):
        dx, dy = (cv.su - su) / r, (cv.sv - sv) / (r * 0.85)
        q = np.sqrt(dx ** 2 + dy ** 2)
        inn = np.clip(1 - q, 0, 1)
        ring_ = np.exp(-((q - 0.95) / 0.16) ** 2)
        side = np.clip((dy + 0.3 * -dx) * 0.9, -1, 1)
        cv.mul(1 - strength * (0.34 * inn ** 0.7 + 0.30 * inn * np.clip(side + 0.4, 0, 1)))
        cv.mul(1 + strength * ring_ * np.where(side < 0, 0.17, 0.05) * (0.7 + 0.6 * noise(cv, 0.05, 3)))
        cv.hgt = cv.hgt - 0.8 * strength * inn ** 0.8

        def draw(d):
            a = cv.px(su - r * 1.5, sv + r * 0.9)
            b = cv.px(su + r * 0.9, sv - r * 0.5)
            w = max(1, int(cv.ppu * 0.010))
            d.line((*a, *b), fill=(52, 56, 62, 210), width=w)
            d.line((a[0], a[1] + w, b[0], b[1] + w), fill=(214, 220, 226, 220), width=w)
        cv.overlay(draw, relief=-0.5)
    return f


def lay_wear(seed=1, scratches=20, edge=0.7, dome=False):
    """Used steel: dirt settled inside the rims, thin scratches, bare bright metal worn on the edges, rust specks."""
    def f(cv):
        r = random.Random(seed)
        d = np.minimum(cv.sv, cv.H - cv.sv)
        if not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        n = noise(cv, 0.06, seed) * 0.6 + noise(cv, 0.2, seed + 1) * 0.4
        if dome:
            d = np.minimum(cv.sv, np.clip(cv.edge, 0, None))
        cv.mul(1 - 0.30 * np.exp(-np.clip(d - 0.03, 0, None) / 0.06) * (d > 0.03) * (0.8 + 0.4 * n))
        rust = np.clip((n - 0.30) * 2.0, 0, 1) * np.exp(-d / 0.09) * 0.45
        mix(cv, rust, "#6B4630")
        mix(cv, np.clip(n * 1.8, 0, 1) * (d < 0.022) * edge, "#CDD3D8", False)
        blue = np.clip(noise(cv, 0.35, seed + 2) - 0.1, 0, 1) * 0.22
        mix(cv, blue, "#6F7C8C")
        lw = max(1, int(cv.ppu * 0.006))

        def draw(dr):
            for _ in range(scratches):
                x, y = r.random() * cv.w, r.random() * cv.h
                a = r.uniform(-0.7, 0.7) + (math.pi / 2 if r.random() < 0.3 else 0)
                ln = r.uniform(0.05, 0.20) * cv.ppu
                e = (x + math.cos(a) * ln, y + math.sin(a) * ln)
                dr.line((x, y, *e), fill=(226, 231, 236, 110), width=lw)
                dr.line((x, y + lw, e[0], e[1] + lw), fill=(24, 26, 30, 80), width=lw)
        cv.overlay(draw, relief=0.0)
    return f


def lay_rivets(where="edges", offset=0.06, step=0.17, r_=0.022, seed=1, jitter=0.18):
    """Domed iron rivets inside the rim, each with its own dirt ring; hand-set, so the spacing wanders."""
    def f(cv):
        r = random.Random(seed)
        pts = []
        if where in ("edges", "all"):
            for s in (-1, 1):
                t = step * 0.5
                while t < cv.H - 0.04:
                    pts.append((s * (cv.half_at(t) - offset), t))
                    t += step * (1 + r.uniform(-jitter, jitter))
        if where in ("bottom", "top", "all"):
            for sv in ((offset,) if where != "top" else (cv.H - offset,)):
                h = cv.half_at(sv)
                n = max(2, int(2 * h / step))
                pts += [(-h + 2 * h * (k + 0.5 + r.uniform(-jitter, jitter)) / n, sv) for k in range(n)]

        def draw(d):
            for su, sv in pts:
                x, y = cv.px(su, sv)
                q = r_ * r.uniform(0.85, 1.15) * cv.ppu
                d.ellipse((x - q * 1.5, y - q * 1.3, x + q * 1.5, y + q * 1.9), fill=(34, 32, 32, 190))
                d.ellipse((x - q, y - q, x + q, y + q), fill=P.rgb8(P.hexf(IRON)))
                d.ellipse((x - q * .65, y - q * .75, x + q * .3, y + q * .15), fill=P.rgb8(P.hexf("#C3C9CF")))
        cv.overlay(draw, relief=0.8)
    return f


def lay_stitches(col=LINEN_D, inset=0.035, step=0.045, top=True, bottom=True, edges=True):
    """A saddle stitch along the borders of a leather piece."""
    def f(cv):
        m = np.zeros_like(cv.sv, dtype=bool)
        if bottom:
            m |= (np.abs(cv.sv - inset) < 0.0045) & (np.sin(cv.su * 2 * math.pi / step) > -0.2)
        if top:
            m |= (np.abs(cv.H - cv.sv - inset) < 0.0045) & (np.sin(cv.su * 2 * math.pi / step) > -0.2)
        if edges and not cv.closed:
            m |= (np.abs(cv.edge - inset) < 0.0045) & (np.sin(cv.sv * 2 * math.pi / step) > -0.2)
        mix(cv, m * 0.62, col, False)
        cv.hgt = np.where(m, 0.35, cv.hgt)
    return f


def lay_lacing(su, sv0, sv1, n=5, w=0.05, col=LINEN):
    """Criss-cross lacing with eyelets over a dark slit."""
    def f(cv):
        def draw(d):
            a, b = cv.px(su, sv0), cv.px(su, sv1)
            d.line((*a, *b), fill=(22, 15, 11, 255), width=max(2, int(0.03 * cv.ppu)))
            q = max(2, int(0.016 * cv.ppu))
            c = P.rgb8(P.hexf(col))
            for k in range(n):
                z0, z1 = lerp(sv0, sv1, k / n), lerp(sv0, sv1, (k + 1) / n)
                for s in (-1, 1):
                    p0, p1 = cv.px(su + s * w, z0), cv.px(su - s * w, z1)
                    d.line((p0[0], p0[1] + q, p1[0], p1[1] + q), fill=(26, 18, 13, 170), width=q)
                    d.line((*p0, *p1), fill=c, width=q)
            for k in range(n + 1):
                for s in (-1, 1):
                    x, y = cv.px(su + s * w, lerp(sv0, sv1, k / n))
                    d.ellipse((x - q * 1.5, y - q * 1.5, x + q * 1.5, y + q * 1.5), fill=P.rgb8(P.hexf(IRON)))
        cv.overlay(draw, relief=0.6)
    return f


def lay_patch_stitches(thread, seed=3):
    """A patch sewn on by hand: a turned-in edge, whip stitches over it, uneven, some of them long."""
    def f(cv):
        r = random.Random(seed)
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), np.clip(cv.edge, 0, None))
        cv.mul(1 - 0.35 * np.exp(-((d - 0.034) / 0.008) ** 2) + 0.12 * (d < 0.03))
        lw = max(1, int(0.011 * cv.ppu))

        def draw(dr):
            for horiz, n in ((True, int(cv.W / 0.048)), (False, int(cv.H / 0.048))):
                for k in range(n):
                    t = (k + 0.5 + r.uniform(-0.2, 0.2)) / n - 0.5
                    e = r.uniform(0.035, 0.055)
                    for s in (-1, 1):
                        sk = r.uniform(-0.012, 0.012)
                        if horiz:
                            p = [(t * cv.W, 0 if s < 0 else cv.H), (t * cv.W + sk, e if s < 0 else cv.H - e)]
                        else:
                            p = [(s * cv.W / 2, (t + 0.5) * cv.H), (s * (cv.W / 2 - e), (t + 0.5) * cv.H + sk)]
                        a, b = cv.px(*p[0]), cv.px(*p[1])
                        dr.line((a[0], a[1] + lw, b[0], b[1] + lw), fill=(38, 22, 16, 170), width=lw)
                        dr.line((*a, *b), fill=P.rgb8(P.hexf(thread)) + (235,), width=lw)
        cv.overlay(draw, relief=0.6)
    return f


def lay_threads(seed=7, amount=0.16):
    """Homespun wool: thick and thin threads across and along, and a worn paler edge."""
    def f(cv):
        r = np.random.default_rng(seed)
        a = np.interp(cv.sv, np.linspace(0, cv.H, max(8, int(cv.H / 0.016))), r.uniform(-1, 1, max(8, int(cv.H / 0.016))))
        b = np.interp(cv.su, np.linspace(-cv.W / 2, cv.W / 2, max(8, int(cv.W / 0.02))), r.uniform(-1, 1, max(8, int(cv.W / 0.02))))
        n = noise(cv, 0.15, seed + 1)
        cv.mul(1 + amount * (0.6 * a + 0.4 * b) * (0.7 + 0.6 * n))
        cv.hgt = cv.hgt + 0.18 * a
        d = np.minimum(cv.sv, np.clip(cv.edge, 0, None))
        mix(cv, np.clip(1 - d / 0.16, 0, 1) * np.clip(0.45 + 0.8 * n, 0, 1) * 0.45, "#A98072")
    return f


def lay_wrap(period=0.10, slant=0.35, col=LINEN_D):
    """Wound strips: overlapping bands on a slant, each with a shadow under its edge."""
    def f(cv):
        a = (cv.sv + slant * np.sin(cv.U * 2 * math.pi) * 0.12) / period
        k = a - np.floor(a)
        cv.mul(0.80 + 0.30 * k)
        cv.mul(1 - 0.35 * np.exp(-((k - 0.02) / 0.06) ** 2))
        cv.hgt = cv.hgt + 0.7 * k
        mix(cv, np.clip(noise(cv, 0.05, 8) - 0.2, 0, 1) * 0.35, col)
    return f


# ---------------------------------------------------------------------------------------------------------------
# geometry helpers


GP = [(0.30, 0.752, 0.488, 0.00, 2.40), (0.50, 0.722, 0.468, 0.00, 2.40), (0.72, 0.722, 0.468, 0.00, 2.40),
      (0.95, 0.798, 0.486, -0.010, 2.40), (1.18, 0.880, 0.498, -0.018, 2.45), (1.36, 0.915, 0.492, -0.015, 2.45),
      (1.52, 0.900, 0.468, -0.010, 2.45), (1.66, 0.806, 0.424, 0.00, 2.40), (1.76, 0.656, 0.372, 0.01, 2.30),
      (1.85, 0.500, 0.340, 0.01, 2.10)]


def on_gam(t, z, out=0.0):
    zs = [q[0] for q in GP]
    a, b, cy, n = (interp(z, zs, [q[k] for q in GP]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def strip(name, layer, slot, style, wt, path, side, width, thick=0.012, inside=None, density=0.4, share=None):
    """A ribbon along `path`; side(k) = the unit vector across it."""
    rows = [[], []]
    m = len(path)
    for k, q in enumerate(path):
        w = width(k / (m - 1)) if callable(width) else width
        sd = side(k) if callable(side) else side
        for j, r in enumerate(rows):
            r.append(q + sd * (w * (j - 0.5)))
    return Piece(name, layer, slot, style, wt, rows=rows, closed=False,
                 double={"thick": thick, "style": style, "slot": slot, "density": density}, inside=inside, share=share)


def stud(c, o, r, name, layer, wt, style="iron", slot="iron", n=6, share="stud"):
    o = o.normalized()
    return Piece(name, layer, slot, style, wt, rows=G.lathe(c - o * 0.01, o, [(r, 0.0), (r * 0.8, r * 0.55)], n),
                 closed=True, uvmode="norm", caps=(None, c + o * r * 0.75), share=share, inside=c - o * 0.01)


def tube(path, r, sides, name, layer, slot, style, wt, closed=False, share=None, inside=None, ends=True):
    return Piece(name, layer, slot, style, wt, rows=G.tube_rows(path, r, sides, closed_path=closed), closed=True,
                 uvmode="norm", caps=(None, None) if closed or not ends else (path[0], path[-1]),
                 inside=inside or path[len(path) // 2], share=share)


def buckle(c, o, w, h, name, layer, wt, r=0.016, up=Z, big=False):
    """A forged frame buckle: a square iron frame and its tongue."""
    o = o.normalized()
    xa = up.cross(o).normalized()
    ya = o.cross(xa).normalized()
    k = 0.72
    pts = [c + xa * (sx * w / 2) + ya * (sy * h / 2) + o * 0.012 for sx, sy in
           (((-1, -k), (-k, -1), (k, -1), (1, -k), (1, k), (k, 1), (-k, 1), (-1, k)) if big else
            ((-1, -1), (1, -1), (1, 1), (-1, 1)))]
    return [tube(pts, r, 4, name, layer, "iron", "iron", wt, closed=True, inside=c, share="frame_big" if big else "frame"),
            tube([c - xa * w * 0.5 + o * 0.03, c + xa * w * 0.52 + o * 0.035], r * 0.75, 4, name + "_pin", layer, "iron",
                 "iron", wt, inside=c, share="pin")]


# ---------------------------------------------------------------------------------------------------------------
# L1 the gambeson


def skirt_hem(t):
    """To mid-thigh, slit in front and (higher) at the back."""
    z = -0.60 - 0.03 * math.sin(math.radians(t))
    z += 0.40 * max(0.0, 1.0 - abs(t - 90.0) / 9.0) ** 0.8
    z += 0.17 * max(0.0, 1.0 - (178.0 - abs(t - 90.0)) / 17.0) ** 2.2  # the front corners cut round
    return z


def gam_w(p):
    """The skirt on the LowerTorso and the thighs: one long bend from the belt to mid-thigh, every front panel on its
    own leg up to the slit, the sides a little looser, the back shared by both legs. All blends are wide, so the
    padded tubes bow over the striding thigh instead of folding into triangles."""
    c = p.y / (math.hypot(p.x, p.y) or 1.0)
    leg = ss(0.24, -0.50, p.z) * (interp(c, [-1.0, -0.75, -0.2, 0.35, 0.8, 1.0], [0.76, 0.75, 0.55, 0.56, 0.88, 0.90]))
    left = ss(-1, 1, p.x / lerp(0.45, 0.07, ss(-0.05, -0.80, c)))
    return {b: v for b, v in {"LowerTorso": 1 - leg, "LeftUpperLeg": leg * left,
                              "RightUpperLeg": leg * (1 - left)}.items() if v > 1e-4}


def gambeson():
    L = "L1_Przeszywanica"
    pcs = []
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 26) for z, a, b, cy, n in GP if z != 0.50]
    pcs.append(Piece("gam_torso", L, "linen", "gam_torso", torso_w, rows=rows, closed=True))
    C, R = 49, 6
    rows, F = [], []
    ts = [90 + (-1 + 2 * i / (C - 1)) * (180 - 4.0) for i in range(C)]
    for j in range(R):
        s_ = j / (R - 1)
        row, f2 = [], []
        for i, t in enumerate(ts):
            z = lerp(skirt_hem(t), 0.34, s_)
            slit = 7.5 * ss(0.30, -0.6, z)
            tt = 90 + (t - 90) * (1 - slit / 176.0)
            f = math.sin(math.radians(tt) * 8 + 0.4) * 0.6 + math.sin(math.radians(tt) * 5.0 + 1.9) * 0.4
            base = on_gam(tt, max(z, 0.30), 0.012)
            q = on_skirt(tt, z, 0.030 + skirt_at(z)[3] * f + 0.035 * ss(0.3, -0.6, z))
            q = base.lerp(q, ss(0.36, 0.04, z))
            q.z = z
            q += outward(tt) * ((0.012 if i % 2 else -0.008) * ss(0.22, 0.0, z) * lerp(0.45, 1.0, ss(-0.60, -0.40, z)))  # the padded tubes
            q.x = math.copysign(min(abs(q.x), 0.80 + 0.14 * ss(-0.22, -0.5, z)), q.x)
            row.append(q)
            f2.append(f * ss(0.40, -0.1, z))
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("gam_skirt", L, "linen", "gam_skirt", gam_w, rows=rows, closed=False, fold=F,
                     double={"thick": 0.045, "style": "gam_lining", "slot": "linen", "density": 0.4},
                     inside=Vector((0, 0, 0))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(0.118, 0.130), (0.105, 0.198), (0.12, 0.222), (0.36, 0.240), (0.70, 0.268), (0.80, 0.262),
                (0.92, 0.284), (1.08, 0.300), (1.24, 0.300)]
        rows, c = [], []
        for z, r in prof:
            rx = min(r, 0.285)
            cc = Vector((sx * (0.700 + rx if z > 0.85 else 0.96 + (r - 0.24) * 0.3), 0.0, z))
            if z > 0.85:
                cc.x = sx * lerp(0.965, 0.700 + rx, ss(0.8, 1.1, z))
            rows.append(G.ring(cc, rx, r * 0.98, 2.1, 18))
            c.append(cc)
        for z in (1.40, 1.51, 1.595, 1.645) if sx > 0 else (1.40, 1.56, 1.645):  # the right one is under the dome
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.32) / 0.355) ** 2))
            outer, inner = 0.89 + 0.31 * e, interp(z, [1.40, 1.51, 1.595, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.29 * e, 2.1, 18))
            c.append(cc)
        pcs.append(Piece("gam_sleeve_" + side, L, "linen", "gam_sleeve", w_arm(side), rows=[
            [q + Vector((q.x - cc.x, q.y, 0)).normalized() * (0.010 if i % 2 else -0.007) for i, q in enumerate(row)]
            for row, cc in zip(rows, c)], closed=True,
                         caps=(None, Vector((sx * 0.83, 0, 1.68)))))
    # the standing collar, open at the throat, and the shirt's edge inside it
    rows = []
    for z, a, b, g in ((1.76, 0.575, 0.420, 10.0), (1.84, 0.525, 0.412, 11.0), (1.93, 0.485, 0.405, 14.0),
                       (1.985, 0.480, 0.405, 18.0)):
        rows.append([p for p in G.ring(Vector((0, 0.012, z)), a, b, 2.15, 17, -90 + g, 270 - g)])
    for i, q in enumerate(rows[-1]):
        q.z += 0.03 * math.sin(math.radians(-90 + 360 * i / 16)) - 0.0
    pcs.append(Piece("gam_collar", L, "linen", "gam_collar", w_fixed({"UpperTorso": 1.0}),
                     rows=rows, closed=False, double={"thick": 0.036, "style": "gam_lining", "slot": "linen",
                                                      "density": 0.35}, inside=Vector((0, 0, 1.9))))
    rows = [G.ring(Vector((0, 0.0, z)), a, b, 2.1, 16) for z, a, b in ((1.80, 0.43, 0.352), (1.92, 0.405, 0.345),
                                                                    (1.965, 0.402, 0.342))]
    pcs.append(Piece("shirt_neck", L, "linen", "shirt", w_fixed({"UpperTorso": 1.0}), rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 trousers


def trousers():
    rows = [G.ring(Vector((0, 0, z)), a, b, 2.4, 16) for z, a, b in
            ((-0.17, 0.655, 0.355), (0.04, 0.700, 0.430), (0.20, 0.680, 0.430), (0.36, 0.665, 0.412))]
    pcs = [Piece("trousers_seat", "L2_Spodnie", "linen", "trousers_seat", U.w_trunk, rows=rows, closed=True,
                 caps=(Vector((0, 0, -0.14)), None))]
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(-1.52, 0.268, 0.274, 0.025), (-1.40, 0.292, 0.300, 0.02), (-1.28, 0.318, 0.326, 0.015),
                (-1.12, 0.326, 0.336, 0.005), (-0.96, 0.330, 0.342, -0.005), (-0.74, 0.338, 0.346, 0.0),
                (-0.50, 0.338, 0.342, 0.0), (-0.26, 0.336, 0.338, 0.0), (-0.14, 0.314, 0.328, 0.0)]
        c = [Vector((sx * 0.342, cy, z)) for z, a, b, cy in prof]
        rows = [G.ring(cc, a, b, 2.1, 12) for cc, (z, a, b, cy) in zip(c, prof)]
        for q in rows[-1]:  # the tops of the legs stay on their own side
            q.x = sx * max(abs(q.x) if q.x * sx > 0 else 0.0, 0.055)
        rows, F = fold_rows(rows, c, [0.0, 0.012, 0.018, 0.014, 0.004, 0.008, 0.004, 0, 0], 5, phase=0.7 * sx)
        pcs.append(Piece("trousers_" + side, "L2_Spodnie", "linen", "trousers" if sx > 0 else "trousers_r", w_leg(side), rows=rows, closed=True,
                         fold=F))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the breastplate and its straps


DENT = Vector((-0.30, 0.0, 0.98))


def breastplate():
    L = "L3_Napiersnik"
    pcs = []
    if is_b():
        spec = [(0.62, 60.0), (0.66, 61.0), (0.80, 65.0), (0.96, 68.0), (1.12, 65.0), (1.28, 57.0), (1.42, 52.0),
                (1.54, 48.0)]
    else:
        spec = [(0.50, 72.0), (0.54, 73.0), (0.70, 75.0), (0.88, 75.0), (1.06, 70.0), (1.22, 60.0), (1.38, 53.0),
                (1.52, 50.0), (1.60, 48.0)]
    C = 15
    rows = []
    zt = spec[-1][0]
    for j, (z, half) in enumerate(spec):
        row = []
        for i in range(C):
            q = 2 * i / (C - 1) - 1
            up = ss(1.2, zt, z)
            zz = z - 0.17 * up * (1 - min(1.0, abs(q) / 0.62) ** 2)  # the neck's scoop
            globe = 0.055 * math.cos(q * math.pi / 2) * math.sin(math.pi * min(1.0, max(0.0, (z - 0.45) / 1.15))) ** 0.7
            lip = 0.022 if j in (0,) else 0.0
            p = on_gam(-90 + q * half, zz, 0.034 + lip)
            p.y -= globe
            if is_b():  # a keel down the middle
                p.y -= 0.045 * max(0.0, 1 - abs(q) / 0.22) * ss(0.6, 0.85, z) * (1 - ss(1.25, 1.5, z))
            d = Vector((p.x - DENT.x, 0, p.z - DENT.z)).length
            p.y += 0.060 * max(0.0, 1 - (d / 0.20) ** 2)
            row.append(p)
        rows.append(row)
    pcs.append(Piece("breast", L, "steel", "breast", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.0)),
                     double={"thick": 0.028, "style": "steel_in", "slot": "steel", "density": 0.05, "rim_only": True}))
    if not is_b():
        rows = []  # the fauld: one hoop over the belt's top
        for z, o in ((0.395, 0.080), (0.42, 0.090), (0.50, 0.070), (0.56, 0.046)):
            rows.append([on_gam(-90 + 74.0 * (2 * i / 14 - 1), z, o) for i in range(15)])
        pcs.append(Piece("fauld", L, "steel", "fauld", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 0.5)),
                         double={"thick": 0.022, "style": "steel_in", "slot": "steel", "density": 0.05, "rim_only": True}))
    # straps: from the plate's shoulders over the back, crossed, to its sides
    for s in (1, -1):
        path = []
        n = 11
        for k in range(n):
            u = k / (n - 1)
            # the straps run: front of the shoulder, over it, across the back to the other side's waist
            ks = [0.0, 0.14, 0.28, 0.42, 0.70, 1.0]
            t = interp(u, ks, [-58.0, -38.0, 38.0, 58.0, 92.0, 152.0])
            z = interp(u, ks, [1.50, 1.64, 1.68, 1.60, 1.16, 0.64])
            if s < 0:
                t = 180 - t
            p = on_gam(t, z, 0.018 + (0.010 if s > 0 else 0.0) * ss(0.45, 0.6, u) * ss(0.95, 0.8, u))
            path.append(p)

        def side(k, path=path):
            t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
            nrm = Vector((path[k].x * 0.55, path[k].y * 1.4, 0.0 if path[k].z < 1.5 else 0.7)).normalized()
            return t.cross(nrm).normalized()
        pcs.append(strip(f"strap_{s}", L, "leather", "strap", torso_w, path, side, 0.105, 0.016, Vector((0, 0, 1.1))))
        c = path[8]
        o = Vector((c.x * 0.5, c.y * 1.3, 0)).normalized()
        d = (path[9] - path[7]).normalized()
        pcs += buckle(c + o * 0.012, o, 0.13, 0.15, f"strap_buckle_{s}", L, torso_w, 0.014, up=d.cross(o))
    for k, (t, z) in enumerate(((-130, 1.45), (-50, 1.45))):
        p = on_gam(t, z, 0.05)
        pcs.append(stud(p, Vector((p.x, p.y * 1.5, 0.2)), 0.034, f"plate_stud_{k}", L, torso_w))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the pauldron (right shoulder)


def pauldron(body):
    L = "L3_Naramiennik"
    sx, side = -1.0, "Right"
    pcs = []
    b = is_b()
    C0 = Vector((-0.90, 0.0, 1.34))
    rx, ry, rz = (0.50, 0.53, 0.52) if b else (0.58, 0.575, 0.57)

    def w_cap(p):
        k = ss(0.60, 1.05, abs(p.x)) * ss(1.80, 1.25, p.z) * 0.70
        return {"UpperTorso": 1 - k, side + "UpperArm": k}

    def shell(zs, off, half, dz=0.0):
        """Rows of an open dome (the gap faces the neck), each (z, extra radius)."""
        rows = []
        for z, o in zs:
            e = math.sqrt(max(0.004, 1.0 - ((z - C0.z) / rz) ** 2)) if z > C0.z else 1.0
            hf = half + 34.0 * ss(1.45, 1.85, z)  # closing over the top of the shoulder
            rows.append(G.ring(Vector((C0.x, 0, z)), rx * e + off + o, ry * e + off + o, 2.1, 15, 180 - hf, 180 + hf))
        return rows
    if b:
        bands = [([(1.16, 0.03), (1.185, 0.045), (1.32, 0.02), (1.46, 0.0)], 0.0, 112.0),
                 ([(1.40, 0.02), (1.425, 0.035), (1.58, 0.012), (1.72, 0.004), (1.81, 0.0)], 0.018, 122.0)]
    else:
        bands = [([(1.20, 0.045), (1.225, 0.062), (1.34, 0.030), (1.48, 0.014), (1.62, 0.006), (1.74, 0.002),
                   (1.83, 0.0), (1.885, 0.0)], 0.0, 121.0)]
    for k, (zs, off, half) in enumerate(bands):
        rows = shell(zs, off, half)
        last = k == len(bands) - 1
        pcs.append(Piece(f"pauldron_{k}", L, "steel", "pauldron", w_cap, rows=rows, closed=False,
                         caps=(None, Vector((C0.x + 0.03, 0, C0.z + rz * 0.985))) if last else (None, None),
                         inside=C0 - Vector((-0.1, 0, 0.15)),
                         double={"thick": 0.030, "style": "steel_in", "slot": "steel", "density": 0.25}))
    n = 2 if b else 3
    for k in range(n):  # lames down to the elbow, each under the one above
        z1 = (1.22 if not b else 1.18) - 0.150 * k
        z0 = z1 - 0.19
        r1 = 0.392 - 0.022 * k
        rows = []
        for z, r in ((z0, r1 + 0.030), (z0 + 0.022, r1 + 0.042), (z1, r1)):
            rows.append(G.ring(Vector((sx * 0.975, 0, z)), r * 0.97, r, 2.1, 12, 180 - 108, 180 + 108))
        pcs.append(Piece(f"lame_{k}", L, "steel", "lame", side + "UpperArm", rows=rows, closed=False,
                         inside=Vector((sx * 0.95, 0, z0)),
                         double={"thick": 0.022, "style": "steel_in", "slot": "steel", "density": 0.2}))
    if b:  # the neck guard: a raised plate standing on the shoulder
        rows = []
        for h, o in ((0.0, 0.0), (0.10, 0.015), (0.20, 0.05), (0.225, 0.06)):
            row = []
            for i in range(11):
                a = math.radians(-62 + 124 * i / 10)
                row.append(Vector((-0.70 + o * 0.6 + 0.14 * (1 - math.cos(a)) * -1, 0.40 * math.sin(a),
                                   1.70 + h * (0.55 + 0.45 * math.cos(a)))))
            rows.append(row)
        pcs.append(Piece("neck_guard", L, "steel", "lame", w_cap, rows=rows, closed=False, inside=Vector((-1.2, 0, 1.7)),
                         double={"thick": 0.024, "style": "steel_in", "slot": "steel", "density": 0.3}))
    # its strap: from the dome's front and back edge to the breastplate and the back strap, a buckle in front
    bvh = K.grid_bvh(pcs[:len(bands)])
    dome_w = surf_weights(pcs[len(bands) - 1])
    for s in (-1, 1):
        def on_dome(ang, z):
            d = Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0))
            h = bvh.ray_cast(Vector((C0.x, 0, z)) + d * 2, -d, 3)
            return (h[0] if h[0] is not None else Vector((C0.x, 0, z)) + d * rx) + d * 0.032
        t1, t2 = (-122.0, -108.0) if s < 0 else (124.0, 112.0)
        ang = 180 - s * 72.0
        ends = [on_dome(ang, 1.50), on_dome(ang - s * 14.0, 1.475), on_gam(t2, 1.41, 0.112 if s < 0 else 0.05)]
        mid = ends[1].lerp(ends[2], 0.45) + Vector((0, s * 0.03, 0))
        d0, d1 = (ends[0] - ends[1]).normalized(), (ends[2] - mid).normalized()
        # both ends riveted down: a cut point past the rivet, its tip pressed into the plate
        path = [ends[0] + d0 * 0.055 - Vector((0, s * 0.012, 0)), ends[0], ends[1], mid, ends[2],
                ends[2] + d1 * 0.055 - Vector((0, s * 0.014, 0))]
        x1, x2 = abs(ends[1].x), abs(ends[2].x)

        def strap_w(p, x1=x1, x2=x2):
            """The outer end lies on the dome and goes with it, the inner end with the chest."""
            k = dome_w(p).get(side + "UpperArm", 0.0) * min(1.0, max(0.0, (abs(p.x) - x2 - 0.03) / (x1 - x2 - 0.03)))
            return {"UpperTorso": 1 - k, side + "UpperArm": k}
        # flat on the dome's slope, turning upright towards the chest
        sides = [(on_dome(g_, 1.55) - on_dome(g_, 1.45)).normalized() for g_ in (ang, ang, ang - s * 14.0)]
        sides += [(sides[2] + Z).normalized(), Z, Z]
        ws = [0.042, 0.10, 0.10, 0.10, 0.10, 0.042]
        pcs.append(strip(f"pauldron_strap_{s}", L, "leather", "strap",
                         lambda p, path=path, sw=strap_w: sw(min(path, key=lambda q: (q - p).length)), path,
                         lambda k: sides[k],
                         lambda u: ws[round(u * 5)], 0.014, Vector((-0.6, 0, 1.4)), share="pstrap"))
        for k, q in enumerate((ends[0], ends[2])):
            pcs.append(stud(q + Vector((0, s * 0.008, 0)), Vector((-0.2 if k == 0 else 0.1, s, 0)), 0.034,
                            f"pauldron_stud_{s}_{k}", L, w_fixed(strap_w(q))))
        if s < 0:
            pcs += buckle(path[3] + Vector((0, -0.012, 0)), -Y, 0.10, 0.125, "pauldron_buckle", L, w_fixed(strap_w(path[3])), 0.012)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 the belt and what hangs on it


BZ = 0.27


def belt_pt(t, out=0.0, z=0.0):
    zz = BZ + z
    p = on_gam(t, 0.30, 0.055 + out - 0.018 * math.cos(math.radians(t)) ** 2)
    p.z = zz - 0.015 * math.cos(math.radians(t))
    return p


def belt():
    L = "L4_Pas"
    pcs = []
    rows = [[], [], [], []]
    for i in range(28):
        t = 90.0 + 360.0 * i / 28
        for k, (dr, dz) in enumerate(((-0.03, -0.098), (0.0, -0.092), (0.0, 0.092), (-0.03, 0.098))):
            rows[k].append(belt_pt(t, dr, dz))
    pcs.append(Piece("belt", L, "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, BZ))))
    c = belt_pt(-90, 0.018)
    pcs += buckle(c, -Y, 0.27, 0.255, "belt_buckle", L, torso_w, 0.026, big=True)
    # the belt's long tongue, passed through and hanging
    path = [belt_pt(-93, 0.020), belt_pt(-100, 0.034), belt_pt(-106, 0.045, -0.06), belt_pt(-107.5, 0.055, -0.22),
            belt_pt(-108, 0.075, -0.40), belt_pt(-107, 0.095, -0.53)]
    sides = [Z, (Z + X * 0.2).normalized(), (Z * 0.55 + X * 0.8).normalized(), X, X, X]
    pcs.append(strip("belt_tongue", L, "leather", "tongue", gam_w, path, lambda k: sides[k],
                     lambda u: 0.125 if u < 0.95 else 0.06, 0.014, Vector((0, 0, 0.1))))
    # the weapon ring on a leather frog (left front, clear of the cape and the hand)
    t = -49.0
    o = outward(t)
    a = [belt_pt(t, 0.022, dz) for dz in (0.115, 0.0, -0.13)]
    pcs.append(strip("frog", L, "leather", "strap", gam_w, a, Z.cross(o).normalized() * -1, 0.115, 0.014,
                     Vector((0, 0, 0.1))))
    rc = belt_pt(t, 0.055, -0.225)
    u = Z.cross(o).normalized()
    ring_ = [rc + (u * math.cos(2 * math.pi * k / 10) + Z * math.sin(2 * math.pi * k / 10)) * 0.100 for k in range(10)]
    wt = w_fixed(gam_w(rc + Z * 0.03))
    pcs.append(tube(ring_, 0.022, 4, "weapon_ring", L, "iron", "iron", wt, closed=True, inside=rc))
    pcs.append(stud(a[1] + o * 0.012, o, 0.030, "frog_stud", L, torso_w))
    # the pouch: right front hip
    t = -139.0
    o = outward(t)
    u = Z.cross(o).normalized()
    c = belt_pt(t, 0.085, -0.195)
    wt = w_fixed(gam_w(c + Z * 0.03))
    v, f = G.rounded_box(c, (0.285, 0.145, 0.285), 0.045, None, 1)
    v = [c + u * (q.x - c.x) * (1 + 0.10 * ss(0.1, -0.15, q.z - c.z)) + o * -(q.y - c.y) + Z * (q.z - c.z) for q in v]
    pcs.append(Piece("pouch", L, "leather", "pouch", wt, verts=v, faces=f, inside=c))
    rows = []
    for q, (h, d) in enumerate(((-0.075, 0.092), (0.04, 0.095), (0.140, 0.080), (0.152, -0.05))):
        rows.append([c + u * (0.150 * k * (1 - 0.18 * (q == 0) * abs(k))) + o * d + Z * (h - (0.035 * (1 - abs(k))
                     if q == 0 else 0)) for k in (-1, -0.5, 0, 0.5, 1)])
    pcs.append(Piece("pouch_flap", L, "leather", "pouch_flap", wt, rows=rows, closed=False, inside=c - o * 0.1,
                     double={"thick": 0.018, "style": "pouch", "slot": "leather", "density": 0.25}))
    pcs.append(stud(c + o * 0.10 - Z * 0.055, o, 0.026, "pouch_stud", L, wt, style="brass", slot="metal", share="bstud"))
    # the waterskin: right back hip, seen from behind
    t = 126.0
    o = outward(t)
    u = Z.cross(o).normalized()
    c = belt_pt(t, 0.105, -0.33)
    wt = w_fixed(gam_w(c + o * 0.05))
    # a long skin, bowed like the hide it was cut from: a rounded bottom, a sloping shoulder, a stiff neck and a cork
    line = [c + Z * dz + u * du for dz, du in ((-0.300, -0.075), (-0.270, -0.072), (-0.17, -0.050), (-0.04, -0.020),
                                              (0.09, 0.010), (0.18, 0.045), (0.235, 0.078), (0.335, 0.140), (0.350, 0.150))]
    rad = [(0.060, 0.050), (0.112, 0.078), (0.146, 0.098), (0.138, 0.094), (0.108, 0.078), (0.068, 0.056), (0.043, 0.041),
           (0.040, 0.038), (0.052, 0.049)]
    rows = []
    for k, (q, (ra, rb)) in enumerate(zip(line, rad)):
        ax = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        ua = o.cross(ax).normalized()
        rows.append([q + ua * math.cos(2 * math.pi * j / 10) * ra + o * math.sin(2 * math.pi * j / 10) * rb for j in range(10)])
    pcs.append(Piece("skin", L, "leather", "skin", wt, rows=rows, closed=True, caps=(line[0] - Z * 0.012, line[-1]), inside=c))
    ax = (line[-1] - line[-3]).normalized()
    m = line[-1]
    pcs.append(Piece("skin_cork", L, "wood", "cork", wt, rows=G.lathe(m, ax, [(0.034, 0), (0.040, 0.050)], 7),
                     closed=True, uvmode="norm", caps=(None, m + ax * 0.056), inside=m))
    # two straps round it and the loop that hangs it from the belt
    for n_, (k, f) in enumerate(((2, 0.35), (4, 0.25))):
        q = line[k].lerp(line[k + 1], f)
        ra, rb = (lerp(rad[k][j], rad[k + 1][j], f) for j in (0, 1))
        ax_ = (line[k + 1] - line[k]).normalized()
        ua = o.cross(ax_).normalized()
        rows = [[q + ax_ * dz + ua * math.cos(2 * math.pi * j / 10) * (ra + dr) + o * math.sin(2 * math.pi * j / 10) * (rb + dr)
                 for j in range(10)] for dz, dr in ((-0.026, 0.002), (-0.022, 0.014), (0.022, 0.014), (0.026, 0.002))]
        pcs.append(Piece(f"skin_strap_{n_}", L, "leather", "vstrap", wt, rows=rows, closed=True, inside=q, share="skstrap"))
    lo, mid_ = line[2] + o * (rad[2][1] + 0.010), line[4] + o * (rad[4][1] + 0.018)
    path = [lo, line[3] + o * (rad[3][1] + 0.014), mid_, belt_pt(t - 3, 0.075, -0.105), belt_pt(t - 3, 0.024, 0.0),
            belt_pt(t - 3, 0.020, 0.105)]
    pcs.append(strip("skin_hanger", L, "leather", "strap",
                     lambda p: gam_w(p) if p.z > 0.10 else gam_w(c + o * 0.05), path, u, 0.062, 0.012, Vector((0, 0, 0.1))))
    pcs.append(stud(line[3].lerp(line[2], 0.65) + o * (0.112), o, 0.024, "skin_stud", L, wt, style="brass", slot="metal", share="bstud"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 vambraces


def vambraces():
    L = "L5_Karwasze"
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = side + "LowerArm"
        cc = Vector((sx * 0.962, 0, 0))
        rows = []
        for z, r in ((0.178, 0.205), (0.168, 0.262), (0.38, 0.276), (0.60, 0.300), (0.625, 0.304),
                     (0.63, 0.284)):
            row = G.ring(cc + Z * z, r * 0.97, r, 2.1, 14)
            for q in row:  # a point over the outside of the forearm at the elbow end
                if z > 0.55:
                    q.z += 0.075 * max(0.0, (q.x - cc.x) * sx / r) ** 2
            rows.append(row)
        pcs.append(Piece("vambrace_" + side, L, "leather", "vambrace", wt, rows=rows, closed=True, inside=cc + Z * 0.4))
        for k, z in enumerate((0.265, 0.505)):
            r = interp(z, [0.17, 0.60], [0.272, 0.304])
            ring_ = [cc + Z * z + Vector((math.cos(a) * r * 0.97, math.sin(a) * r, 0)) for a in
                     [2 * math.pi * q / 14 for q in range(15)]]
            rows = [[q + Z * dz + (q - cc - Z * z).normalized() * dr for q in ring_[:-1]]
                    for dz, dr in ((-0.036, 0.004), (0.0, 0.019), (0.036, 0.004))]
            pcs.append(Piece(f"vam_strap_{side}_{k}", L, "leather", "vstrap", wt, rows=rows, closed=True,
                             inside=cc + Z * z, share="vstrap"))
            o = Vector((sx * 0.72, -0.70, 0)).normalized()
            pcs += buckle(cc + Z * z + Vector((o.x * r * 0.97, o.y * r, 0)) - o * 0.004, o, 0.075, 0.088,
                          f"vam_buckle_{side}_{k}", L, wt, 0.010)
    # the right palm wrapped in linen under the grip
    h = cialo_b.J("RightWrist")
    rows = [G.ring(Vector((h.x, h.y - 0.005, h.z + dz)), a, b, 2.4, 12) for dz, a, b in
            ((-0.185, 0.090, 0.140), (-0.205, 0.128, 0.182), (-0.16, 0.148, 0.204), (-0.07, 0.176, 0.224),
             (0.03, 0.194, 0.228), (0.080, 0.150, 0.180))]
    pcs.append(Piece("palm_wrap", L, "linen", "palm", "RightHand", rows=rows, closed=True, inside=h - Z * 0.1))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the cape


CP = [(-1.20, 1.18, 1.02, 0.06), (-0.60, 1.22, 0.90, 0.06), (0.00, 1.30, 0.80, 0.06), (0.50, 1.355, 0.725, 0.06),
      (0.90, 1.360, 0.690, 0.06), (1.16, 1.330, 0.675, 0.05), (1.30, 1.300, 0.665, 0.05), (1.44, 1.235, 0.640, 0.045),
      (1.56, 1.150, 0.605, 0.04), (1.68, 1.000, 0.560, 0.035), (1.77, 0.830, 0.510, 0.03), (1.84, 0.665, 0.465, 0.02),
      (1.91, 0.545, 0.430, 0.02)]


def cape_pt(t, z, off=0.0):
    zs = [q[0] for q in CP]
    a, b, cy = (smooth_interp(z, zs, [q[k] for q in CP]) for k in (1, 2, 3))
    x, y = G.se(math.radians(t), a + off, b + off, 2.15)
    return Vector((x, y + cy, z))


def cape_cfg():
    if is_b():
        return dict(C=17, top=(-66.0, 100.0), hem=(12.0, 98.0), z_top=1.90, folds=6.0, amp=0.085, swing=0.35,
                    hem_ts=[12.0, 50.0, 98.0], hem_zs=[-0.70, -0.86, -0.80])
    if vnum() >= 2:  # ends at the spine (the cream back and the crossed straps show), a pointed tail at the outer back
        return dict(C=27, top=(-93.0, 98.0), hem=(-84.0, 87.0), z_top=1.90, folds=7.0, amp=0.125, swing=1.0,
                    hem_ts=[-84.0, -68.0, -44.0, -10.0, 14.0, 28.0, 40.0, 50.0, 60.0, 70.0, 87.0],
                    hem_zs=[1.02, 0.86, 0.74, 0.65, 0.54, 0.24, -0.12, -0.33, -0.39, -0.24, 0.12])
    return dict(C=25, top=(-88.0, 112.0), hem=(-66.0, 104.0), z_top=1.90, folds=7.0, amp=0.080, swing=1.0,
                hem_ts=[-66.0, -40.0, -8.0, 14.0, 34.0, 52.0, 68.0, 84.0, 104.0],
                hem_zs=[1.12, 0.94, 0.80, 0.70, 0.36, -0.14, -0.44, -0.34, 0.02])


def cape_w(p):
    """The torso, the part on the shoulder with the arm, the back tail on Cape1 / Cape2."""
    back = ss(0.20, 0.42, p.y)
    arm = ss(0.62, 1.02, p.x) * ss(1.80, 1.38, p.z) * 0.78 * (1 - back * ss(1.15, 0.70, p.z))
    # what hangs behind the arm goes back with it (or the elbow came through the cloth), the tail less
    arm = max(arm, 0.80 * back * ss(0.42, 0.86, p.x) * ss(1.55, 1.25, p.z) * ss(-0.45, 0.45, p.z))
    # long blends round the two joints, so the running cape hangs in one arc instead of two straight boards
    c1 = back * ss(1.50, 0.80, p.z)
    c2 = back * ss(0.95, -0.20, p.z)
    k = 1 - arm
    return {b: v for b, v in {"LeftUpperArm": arm, "UpperTorso": k * (1 - c1), "Cape1": k * (c1 - c2 * c1),
                              "Cape2": k * c1 * c2}.items() if v > 1e-4}


def smooth_interp(x, xs, ys):
    """interp() with rounded corners: the mean over a window, or the shoulder's outline broke at every profile row."""
    return sum(interp(x + d, xs, ys) for d in (-0.09, -0.06, -0.03, 0.0, 0.03, 0.06, 0.09)) / 7


CAPE_FOLDS = 2.5  # deep folds across the back tail at the hem


def cape_fold(t, z):
    """-1 (valley) .. 1 (ridge): two and a half deep folds in the tail, one shallow in the front flap. They lean as they
    climb, so the edge seen from the side runs in a wave too."""
    ub = (t - 2.0) / 85.0
    f = math.cos(2 * math.pi * (CAPE_FOLDS * ub + 0.42 * (z + 0.3)) + math.pi) * ss(-0.06, 0.14, ub)
    return f + 0.45 * math.sin(math.radians(t) * 4.2 + 0.6) * ss(0.06, -0.12, ub)


def cape_flap(t, z):
    """v5: the front flap's lower corner on the arm stands off it (0.09 at the hem) with two creases, not a straight
    board down the sleeve."""
    if vnum() < 5:
        return 0.0
    k = ss(-50.0, -22.0, t) * ss(24.0, 4.0, t) * ss(1.40, 0.78, z)
    return k * (0.085 + 0.034 * math.sin(math.radians(t + 34.0) * 13.0))


# height of every row, 0 hem .. 1 neck: closer together over the shoulder's arc, where they make the outline
CAPE_ROWS = [0.0, 0.10, 0.22, 0.33, 0.425, 0.51, 0.59, 0.66, 0.725, 0.785, 0.845, 0.91, 1.0]


def cape(body):
    L = "L5_Peleryna"
    cfg = cape_cfg()
    C = cfg["C"]
    rows, F = [], []
    r = random.Random(17)
    jit = [r.uniform(-1, 1) for _ in range(C)]
    for v_ in CAPE_ROWS:
        s_ = v_ ** (1 / 0.86)
        row, f2 = [], []
        for i in range(C):
            u = (i / (C - 1)) ** 0.86  # more columns in the folded tail than in the flat front flap
            th = lerp(*cfg["hem"], u)
            t = lerp(th, lerp(*cfg["top"], u), s_ ** cfg["swing"] if cfg["swing"] < 1 else s_)
            z = lerp(interp(th, cfg["hem_ts"], cfg["hem_zs"]), cfg["z_top"], v_)
            low = 1 - ss(0.35, 1.55, z)
            f = cape_fold(th, z)
            amp = cfg["amp"] * (0.10 + 0.90 * low) * ss(1.70, 1.10, z)
            q = cape_pt(t, z, amp * f + 0.006 * jit[i] * low + cape_flap(th, z))
            row.append(q)
            f2.append(f * ss(1.75, 1.2, z))
        rows.append(row)
        F.append(f2)
    for i, q in enumerate(rows[0]):
        q.z += 0.045 * F[0][i] + 0.010 * jit[i]
    p = Piece("cape", L, "linen", "cape", cape_w, rows=rows, closed=False, fold=F, inside=Vector((0.2, 0, 1.0)),
              double={"thick": 0.030, "style": "cape_lining", "slot": "linen", "density": 0.45})
    for row in rows:  # clear of the padded sleeve
        for q in row:
            if 0.05 < q.z < 1.30 and q.x > 0.4:
                d = Vector((q.x - 0.965, q.y, 0))
                if d.length < 0.36:
                    d = d.normalized() if d.length > 1e-4 else X
                    q.x, q.y = 0.965 + d.x * 0.36, d.y * 0.36
    pcs = [p]
    # the patch, a real piece of other cloth (laid on the finished cape in outfit(), see lay_patch_on)
    pcs.append(Piece("cape_patch", L, "linen", "patch", cape_w, rows=[[q.copy() for q in row[:5]] for row in rows[:4]],
                     closed=False, inside=Vector((0.3, 0, 0.5))))
    # the rolled neck: the cape's top turned over into a thick fold round the left of the collar
    t0, t1 = cfg["top"]
    path, n = [], 13
    for k in range(n):
        u = k / (n - 1)
        t = lerp(t0 - 4, t1 + 2, u)
        fr = ss(0.30, 0.0, u)
        z = 1.875 - 0.27 * fr ** 1.4 - 0.05 * ss(0.8, 1.0, u)
        q = cape_pt(t, z, 0.0)
        path.append(q)
    rad = lambda u: 0.052 + 0.040 * math.sin(math.pi * min(1, max(0, u))) ** 0.6 + 0.008 * math.sin(u * 23)  # noqa: E731
    pcs.append(Piece("cape_roll", L, "linen", "cape_roll", w_fixed({"UpperTorso": 1.0}),
                     rows=G.tube_rows(path, rad, 7, closed_path=False), closed=True, uvmode="norm",
                     caps=(path[0], path[-1]), inside=path[6]))
    # a strap round the right side of the collar holds the cape's back corner to the clasp
    pth = [path[-1]] + [on_gam(t, z, o) for t, z, o in ((128, 1.80, 0.05), (150, 1.83, 0.055), (180, 1.84, 0.06),
                                                      (212, 1.82, 0.055), (238, 1.74, 0.06))] + [path[0] + Vector((-0.02, 0, 0))]
    pcs.append(strip("cape_strap", L, "leather", "strap", w_fixed({"UpperTorso": 1.0}), pth,
                     lambda k: (Z * 0.75 - Vector((pth[k].x, pth[k].y, 0)).normalized() * 0.65).normalized(), 0.085, 0.014,
                     Vector((0, 0, 1.7))))
    # the clasp: a forged penannular ring with a pin, on a small plate
    c = path[0] + Vector((0.055, -0.055, -0.045)) if not is_b() else path[0] + Vector((0.02, -0.06, -0.03))
    o = Vector((c.x * 0.5, c.y, 0.10)).normalized()
    u = Z.cross(o).normalized()
    v = o.cross(u).normalized()
    c = c + o * 0.030
    wt = w_fixed({"UpperTorso": 1.0})
    big = 0.150
    pts = [c + o * 0.02 + (u * math.cos(a) + v * math.sin(a)) * big for a in
           [math.radians(-60 + 300 * k / 12) for k in range(13)]]
    pcs.append(tube(pts, 0.031, 6, "clasp_ring", L, "iron", "clasp", wt, inside=c))
    for k, q in enumerate((pts[0], pts[-1])):
        vv, ff = G.rounded_box(q, (0.085, 0.085, 0.085), 0.02, None, 1)
        pcs.append(Piece(f"clasp_knob_{k}", L, "iron", "clasp", wt, verts=vv, faces=ff, inside=q, share="knob"))
    d = (u * 0.92 + v * 0.40).normalized()
    pcs.append(tube([c - d * 0.24 + o * 0.03, c + o * 0.055, c + d * 0.27 + o * 0.03], lambda k: 0.022 - 0.010 * k, 5,
                    "clasp_pin", L, "iron", "clasp", wt, inside=c + o * 0.05))
    # the recruit's token: a stamped brass tag on a cord under the clasp
    a0 = c - v * big * 1.0 + o * 0.03
    t = a0 - Z * 0.165 + o * 0.02
    pcs.append(tube([a0, (a0 + t) / 2 + u * 0.012, t + Z * 0.05], 0.011, 4, "token_cord", L, "leather", "cord", wt,
                    share="cord"))
    out = [(0.070 * math.cos(a), 0.070 * math.sin(a)) for a in [2 * math.pi * k / 10 for k in range(10)]]
    vv, ff = G.prism(out, 0.022, t, G.mat_look(o), dome=0.004)
    pcs.append(Piece("token", L, "metal" if vnum() >= 5 else "iron", "token", wt, verts=vv, faces=ff, inside=t))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 boots


# (y from the ankle, half width, top, lower edge) over the ground: the cap's plan is a half ellipse, its lower edge the lip
TOE = [(-0.352, 0.248, 0.250, 0.066), (-0.354, 0.268, 0.272, 0.066), (-0.450, 0.262, 0.250, 0.066),
       (-0.560, 0.226, 0.218, 0.074), (-0.645, 0.163, 0.182, 0.082), (-0.698, 0.088, 0.142, 0.090)]
TOE_TIP = (-0.722, 0.100)
# v5: a quarter shorter and blunt like the boot under it, its lower edge down on the sole's lip
TOE5 = [(-0.400, 0.250, 0.243, 0.036), (-0.402, 0.270, 0.265, 0.036), (-0.475, 0.262, 0.247, 0.036),
        (-0.560, 0.234, 0.218, 0.036), (-0.628, 0.176, 0.184, 0.040), (-0.664, 0.100, 0.142, 0.048)]
TOE5_TIP = (-0.680, 0.052)


def boots():
    pcs = []
    a = cialo_b.J("LeftAnkle")
    g = cialo_b.GROUND
    for p in U.boots():
        if p.name.startswith("lace_"):
            continue
        if p.name.startswith("boot_Left") or p.name.startswith("boot_Right"):
            # what the shaft covers stays inside it: a clean line where the shaft meets the foot, not a zigzag
            sx = 1.0 if p.name.endswith("Left") else -1.0
            for row in p.rows:
                for q in row:
                    dx, dy = q.x - sx * a.x, q.y - (a.y + 0.025)
                    dd = math.hypot(dx, dy)
                    if q.z > g + 0.30 and 0.248 < dd < 0.36:
                        q.x, q.y = sx * a.x + dx * 0.248 / dd, a.y + 0.025 + dy * 0.248 / dd
        pcs.append(p)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        z = a.z + 0.20
        rows = [G.ring(sc + Z * (z + dz), 0.302 + dr, 0.310 + dr, 2.0, 12) for dz, dr in
                ((-0.044, 0.004), (0.0, 0.024), (0.044, 0.004))]
        pcs.append(Piece("boot_strap_" + side, "L6_Buty", "leather", "vstrap", side + "LowerLeg", rows=rows, closed=True,
                         inside=sc + Z * z, share="bstrap"))
        o = Vector((sx * 0.80, -0.60, 0)).normalized()
        pcs += buckle(sc + Z * z + o * 0.303, o, 0.105, 0.110, "boot_buckle_" + side, "L6_Buty", side + "LowerLeg", 0.014)
    # toe caps: one smooth forged plate each, bent round the toe over the sole's lip, flat rivets along its back edge
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cx = sx * (a.x + 0.01)
        tip = TOE5_TIP if vnum() >= 5 else TOE_TIP
        rows = []
        for y, w, zt, zb in (TOE5 if vnum() >= 5 else TOE):
            row = []
            for i in range(9):
                t = math.pi * i / 8
                c, s = math.cos(t), math.sin(t)
                e = 2 / 2.5
                row.append(Vector((cx + math.copysign(abs(c) ** e, c) * w, a.y + y, g + zb + (zt - zb) * s ** e)))
            rows.append(row)
        pcs.append(Piece("toe_cap_" + side, "L6_Buty", "iron", "toe", side + "Foot", rows=rows, closed=False,
                         caps=(None, Vector((cx, a.y + tip[0], g + tip[1]))), inside=Vector((cx, a.y - 0.45, g + 0.08)),
                         share="toe"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    cap = lay_highlight_cap(0.88)
    pad = dict(col=CREAM, weave=0.035, weave_period=0.028, slub=0.05, mottle=0.07, relief=0.4, ridge=0.45)
    st = {}
    st["gam_torso"] = dict(pad, layers=[lay_channels(24, 3, 0.27), lay_ash_dust(0.10, 5, 0.2, CREAM_L),
                                        lay_grime("#574B3C", 0.25, 0.35, 7, 0.35), cap])
    st["gam_skirt"] = dict(pad, fold_amount=0.26, density=1.05, layers=[
        lay_channels(24, 4, 0.27, key="gam_skirt"), lay_ash_dust(0.10, 6, 0.2, CREAM_L), lay_grime("#4B4034", 0.55, 0.42, 9),
        lay_patch(0.86, 0.36, 0.20, 0.17, "#7A6A55", 12, 8.0, LINEN),
        lay_edge(LEATHER, 0.045, 0.85, stitch=LINEN), cap])
    st["gam_sleeve"] = dict(pad, layers=[
        lay_channels(9, 5, 0.27, key="gam_sleeve_Left"), lay_ash_dust(0.10, 8, 0.2, CREAM_L), lay_grime("#574B3C", 0.35, 0.25, 11, 0.2),
        lay_creases(7, 0.5, 13, 0.14), cap])
    st["gam_collar"] = dict(pad, density=1.2, layers=[
        lay_channels(4, 6, across=True), lay_grime("#4B4034", 0.3, 0.05, 13, 0.35),
        lay_edge(LEATHER, 0.035, 0.85, bottom=False, top=True, stitch=LINEN), cap])
    st["gam_lining"] = dict(col="#5E5648", weave=0.05, slub=0.05, mottle=0.08, edge_light=0.0)
    st["shirt"] = dict(col=LINEN, weave=0.02, slub=0.05, mottle=0.06, density=0.7, layers=[lay_linen_folds(0.12, 0.10), cap])
    st["trousers"] = dict(col=WOOL, weave=0.07, weave_period=0.03, diag=True, mottle=0.09, fold_amount=0.32, layers=[
        lay_linen_folds(0.2, 0.09), lay_creases(8, 0.4, 21, 0.18),
        lay_patch(0.0, 0.55, 0.36, 0.30, "#5B4C3C", 5, -4.0, LINEN_D), lay_ash_dust(0.18, 23, 0.0, "#6E655A"),
        lay_grime("#5A4A38", 0.5, 0.35, 25), lay_side_seam((SEAM,)), lay_rubbed(((-0.02, 0.93, 0.17, 0.17), (0.20, 0.62, 0.10, 0.20)), seed=5)])
    st["trousers_r"] = dict(st["trousers"], layers=[q for k, q in enumerate(st["trousers"]["layers"]) if k != 2][:-2]
                            + [lay_side_seam((-SEAM,)), lay_rubbed(((0.0, 0.66, 0.17, 0.26), (-0.18, 0.95, 0.10, 0.12)), seed=8)])
    st["trousers_seat"] = dict(st["trousers"], layers=st["trousers"]["layers"][:2])
    pl = dict(kind="steel", col=STEEL, rim_col="#A4AAB0")
    st["breast"] = dict(pl, rim_w=0.034, density=1.2, bright=0.0, layers=[
        lay_hammer(3, 0.035, 0.17), lay_wear(4, 26), lay_dent(DENT_UV[0], DENT_UV[1], 0.17),
        lay_rivets("all", 0.075, 0.19, 0.021, 5)])
    st["fauld"] = dict(pl, rim_w=0.024, layers=[lay_hammer(6, 0.09, 0.08), lay_wear(7, 8), lay_rivets("bottom", 0.055, 0.22, 0.018, 8)])
    st["pauldron"] = dict(pl, rims=False, density=1.15, bright=0.02, layers=[lay_rim(),
        lay_hammer(9, 0.075, 0.12), lay_wear(10, 34, dome=True), lay_dent(0.42, 0.40, 0.11, 0.6), lay_rivets("all", 0.080, 0.20, 0.023, 11)])
    st["lame"] = dict(pl, rim_w=0.022, layers=[lay_hammer(12, 0.09, 0.08), lay_wear(13, 8), lay_rivets("edges", 0.055, 0.09, 0.018, 14)])
    st["steel_in"] = dict(kind="steel", col="#3A3D42", rims=False, grime=0.5, density=0.3)
    lea = dict(kind="leather", col=LEATHER)
    st["strap"] = dict(lea, density=0.9, layers=[lay_scuffs(0.16, 31), lay_stitches()])
    st["belt"] = dict(lea, density=1.1, layers=[lay_scuffs(0.20, 33), lay_stitches(LINEN_D, 0.030), lay_creases(12, 0.3, 34, 0.12)])
    st["tongue"] = dict(lea, density=1.1, layers=[lay_scuffs(0.18, 35), lay_stitches(LINEN_D, 0.026)])
    st["pouch"] = dict(kind="leather", col=LEATHER_L, layers=[lay_scuffs(0.2, 37)])
    st["pouch_flap"] = dict(kind="leather", col=LEATHER_L, density=1.3, layers=[lay_scuffs(0.22, 38), lay_stitches(LINEN, 0.028)])
    st["skin"] = dict(kind="leather", col="#74512F", density=1.2, layers=[
        lay_scuffs(0.25, 39), lay_creases(9, 0.4, 40, 0.22), lay_sewn_seams((0.0,), 0.55, 1.2),
        lay_grime(LEATHER_D, 0.5, 0.18, 41, 0.4)])
    st["cork"] = dict(col="#A98C5E", weave=0.0, mottle=0.18, layers=[])
    st["cord"] = dict(col="#A89268", weave=0.0, slub=0.0, mottle=0.06, layers=[U.lay_cord_twist(0.05, "#5C4A30")])
    st["vambrace"] = dict(lea, density=1.1, layers=[
        lay_scuffs(0.24, 43), lay_creases(6, 0.4, 44, 0.12), lay_grime(LEATHER_D, 0.4, 0.1, 45, 0.3),
        lay_stitches(LINEN_D, 0.045), lay_lacing(0.0, 0.08, 0.46, 5, 0.055)])
    st["vstrap"] = dict(kind="leather", col="#422E20", layers=[lay_scuffs(0.14, 46)])
    st["palm"] = dict(col=LINEN, weave=0.03, slub=0.05, mottle=0.08, layers=[lay_wrap(0.075), lay_grime("#6C5B45", 0.4, 0.12, 47), cap])
    st["cape"] = dict(col=RED, weave=0.09, weave_period=0.03, diag=True, slub=0.02, mottle=0.13, fold_amount=0.20, ridge=0.6,
                      relief=0.5, density=1.15, layers=[
        lay_linen_folds(0.28, 0.035), lay_creases(8, 0.4, 51, 0.09), lay_fade(53, 0.36), lay_front_light(0.03),
        lay_stripe(0.155, 0.060, "#B7A88C", 0.62), lay_ash_dust(0.14, 55, 0.0, "#A5806F"),
        lay_threads(), lay_grime("#4A2A22", 0.5, 0.30, 59),
        lay_edge(RED_D, 0.040, 0.7, stitch="#C9A98C"), cap])
    st["patch"] = dict(col="#76543F", weave=0.13, weave_period=0.030, slub=0.08, mottle=0.12, density=1.5, relief=0.5, layers=[
        lay_ash_dust(0.2, 58, 0.0, "#94795F"), lay_patch_stitches("#D2C3A0"), cap])
    st["cape_lining"] = dict(col="#54221F", weave=0.05, slub=0.03, mottle=0.1, fold_amount=0.4, edge_light=0.0)
    st["cape_roll"] = dict(col=RED, weave=0.05, diag=True, mottle=0.08, density=2.0, layers=[lay_roll(), lay_fade(61, 0.25)])
    st["iron"] = dict(kind="silver", col="#7F858C", tarnish=0.45)
    st["clasp"] = dict(kind="silver", col="#767C84", tarnish=0.40, density=1.4)
    st["toe"] = dict(kind="steel", col="#6A6F75", rims=False, grime=0.5, density=1.3, layers=[lay_hammer(63, 0.05, 0.10), lay_wear(64, 5, 0.3), lay_flat_rivets()])
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.25)

    def stamp(d, x, y, q):
        c = P.rgb8(P.hexf("#4A3514"))
        w = max(1, int(q * 0.13))
        d.ellipse((x - q * .82, y - q * .82, x + q * .82, y + q * .82), outline=c, width=w)
        for k in (-0.34, 0.0, 0.34):  # a tally: recruit no. three
            d.line((x + q * k, y - q * .38, x + q * k, y + q * .42), fill=c, width=w)
    st["token"] = dict(kind="brass", col="#7D6A48", patina=0.42, density=2.2, engrave=cells(stamp),
                       layers=[lambda cv: mix(cv, np.full_like(cv.sv, 0.85), "#99835A")])
    if vnum() >= 5:  # v3's bright token again
        st["token"] = dict(kind="brass", col="#B58F4B", patina=0.18, density=2.2, engrave=cells(stamp))
    st["boot"] = dict(kind="leather", col="#4A3323", layers=[lay_scuffs(0.24, 65)])
    st["boot_shaft"] = dict(kind="leather", col="#4F3725", layers=[lay_scuffs(0.22, 67), lay_creases(9, 0.6, 68, 0.2),
                                                                 lay_grime("#3A2A1C", 0.5, 0.2, 69)])
    st["boot_cuff"] = dict(kind="leather", col="#553C29", layers=[lay_scuffs(0.14, 70, "#7D5B3E"), lay_stitches(LINEN_D, 0.03)])
    st["wood"] = st["cork"]
    return st


def lay_roll():
    """The rolled neck of the cape: twisting folds along the roll."""
    def f(cv):
        s = np.sin((cv.U * 2 + cv.sv / 0.42) * 2 * math.pi + noise(cv, 0.2, 5) * 1.6)
        cv.mul(1 + 0.22 * np.where(s > 0, s * 0.6, s * 1.2))
        cv.hgt = cv.hgt + 0.5 * s
    return f


DENT_UV = [0.0, 0.5]
SEAM = 0.5  # the leg ring starts at the back and runs counter-clockwise: its quarter points are the sides


# ---------------------------------------------------------------------------------------------------------------
# outfit


_build_piece = G.build_piece


def build_piece_tri(p, size, slot_index):
    """Quads of double-sided pieces split along the same diagonal outside and inside."""
    v, f, uv, sl = _build_piece(p, size, slot_index)
    if p.kind != "grid" or not (p.double or p.name == "cape_patch"):  # the patch bends like the cape under it
        return v, f, uv, sl
    nv = len(p.rows) * len(p.rows[0])
    f2, uv2, sl2 = [], [], []
    for q, u, s in zip(f, uv, sl):
        if len(q) == 4:
            k = min(range(4), key=lambda i: (q[i] % nv, q[i]))
            for t in ((k, (k + 1) % 4, (k + 2) % 4), (k, (k + 2) % 4, (k + 3) % 4)):
                f2.append(tuple(q[i] for i in t))
                uv2.append([u[i] for i in t])
                sl2.append(s)
        else:
            f2.append(q)
            uv2.append(u)
            sl2.append(s)
    return v, f2, uv2, sl2


G.build_piece = build_piece_tri


def shell_weights(p):
    """The lining takes the weights of the outer point it hangs on."""
    from mathutils.kdtree import KDTree
    pts = [q.copy() for row in p.rows for q in row]
    kd = KDTree(len(pts))
    for i, q in enumerate(pts):
        kd.insert(q, i)
    kd.balance()
    wt = [p.weights(q) for q in pts]
    return lambda q: wt[kd.find(q)[1]]


def grid_su_sv(p, q):
    """The painter's coordinates (su, sv) of the grid point nearest to q."""
    p.measure()
    j, i = min(((j, i) for j in range(len(p.rows)) for i in range(len(p.rows[0]))),
               key=lambda k: (p.rows[k[0]][k[1]] - q).length)
    return p.row_cum[j][i] - p.row_len[j] / 2, p.row_v[j] * p.H


def surf_weights(cloth):
    """The skinning of a grid piece at the spot nearest to q (blended over its triangle), for things that lie on it:
    with their own weight function they sank between its points."""
    C = len(cloth.rows[0])
    vs = [q.copy() for row in cloth.rows for q in row]
    tris = []
    for j in range(len(cloth.rows) - 1):
        for i in range(C - 1):
            a, b, c, d = j * C + i, j * C + i + 1, (j + 1) * C + i + 1, (j + 1) * C + i
            tris += [(a, b, c), (a, c, d)]
    bvh = BVHTree.FromPolygons(vs, tris)
    vw = [cloth.weights(q) for q in vs]

    def f(q):
        h, _, t, _ = bvh.find_nearest(q)
        a, b, c = tris[t]
        u, v, n = vs[b] - vs[a], vs[c] - vs[a], h - vs[a]
        uu, uv, vv, nu, nv = u.dot(u), u.dot(v), v.dot(v), n.dot(u), n.dot(v)
        den = uu * vv - uv * uv or 1e-9
        kb, kc = (vv * nu - uv * nv) / den, (uu * nv - uv * nu) / den
        w = {}
        for k, x in ((a, 1 - kb - kc), (b, kb), (c, kc)):
            for bone, y in vw[k].items():
                w[bone] = w.get(bone, 0.0) + max(0.0, x) * y
        return w
    f.bvh = bvh
    return f


def lay_patch_on(patch, cloth, centre=(0.36, 0.42), size=(0.36, 0.33), lift=0.017):
    """Cuts the patch from the cloth's own cells, lifted off it: with the same points and the same skinning the cloth's
    folds cannot come through it in any pose."""
    rows, R, C = cloth.rows, len(cloth.rows), len(cloth.rows[0])
    best = None
    for j in range(1, R - 4):
        for i in range(1, C - 6):
            for h in (2, 3):
                for w in (3, 4, 5):
                    if j + h > R - 2 or i + w > C - 2:
                        continue
                    a, b, c, d = rows[j][i], rows[j][i + w], rows[j + h][i], rows[j + h][i + w]
                    m = (a + b + c + d) / 4
                    e = (2 * math.hypot(m.x - centre[0], m.z - centre[1]) + abs((a - b).length - size[0])
                         + abs((c - d).length - size[0]) + abs((a - c).length - size[1]) + abs((b - d).length - size[1]))
                    if m.y > 0 and (best is None or e < best[0]):
                        best = (e, j, i, h, w)
    _, j0, i0, h, w = best
    out, wt = [], []
    for j in range(j0, j0 + h + 1):
        row = []
        for i in range(i0, i0 + w + 1):
            n = (rows[j][i + 1] - rows[j][i - 1]).cross(rows[j + 1][i] - rows[j - 1][i]).normalized()
            row.append(rows[j][i] + n * (lift if n.y > 0 else -lift))
            wt.append(cloth.weights(rows[j][i]))
        out.append(row)
    patch.rows = out
    pts = [q for row in out for q in row]
    patch.weights = lambda q: wt[min(range(len(pts)), key=lambda k: (pts[k] - q).length)]


def clear_of(rows, weights, under, frames, centre, margin=0.05, reach=0.16, step=0.01):
    """Pushes the cloth's points away from `centre` until, in every pose, they lie `margin` outside the pieces `under`
    (both skinned like in the game): the swung arm came through the cape's shoulder."""
    bvhs = []
    for _, mats in frames:
        for u in under:
            C = len(u.rows[0])
            vs = [K.deform(q, u.weights(q), mats) for row in u.rows for q in row]
            fs = [(j * C + i, j * C + (i + 1) % C, (j + 1) * C + (i + 1) % C, (j + 1) * C + i)
                  for j in range(len(u.rows) - 1) for i in range(C)]
            ax = [sum((vs[j * C + i] for i in range(C)), Vector()) / C for j in range(len(u.rows))]
            bvhs.append((BVHTree.FromPolygons(vs, fs), ax, C, mats))

    def ok(q):
        w = weights(q)
        for bvh, ax, C, mats in bvhs:
            d = K.deform(q, w, mats)
            h, _, f, dist = bvh.find_nearest(d, 0.5)
            if h is None:
                continue
            c = ax[f // C]
            if (d - c).length < (h - c).length + margin * 0.7 and (dist < margin or (d - c).length < (h - c).length):
                return False
        return True
    push = np.zeros((len(rows), len(rows[0])))
    for j, row in enumerate(rows):
        for k, q in enumerate(row):
            if q.x < 0.45 or q.z < 0.5:
                continue
            o = (q - centre).normalized()
            a = 0
            while a * step < reach and not ok(q + o * (a * step)):
                a += 1
            push[j, k] = a * step
    # single points pushed out dented the outline: the push fades out over the neighbours instead
    need = push.copy()
    for _ in range(6):
        p = np.pad(push, 1, mode="edge")
        push = np.maximum(need, (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)
    for j, row in enumerate(rows):
        for k, q in enumerate(row):
            if push[j, k] > 1e-4:
                row[k] = q + (q - centre).normalized() * float(push[j, k])
    return int((need > 0).sum())


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    pcs = gambeson() + trousers()
    al = {p.name: p for p in pcs}
    rad = lambda q: Vector((q.x, q.y, 0)).normalized()  # noqa: E731
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        p = al["gam_sleeve_" + sd]
        fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm", sd + "LowerArm"))
        K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0)))
        p = al["trousers_" + sd]
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        K.push_out_body(p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(),
                        reach=0.12, tol=0.01)
    fr = K.pose_frames(body, ("UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm"))
    K.push_out_body(al["gam_torso"].rows, fr, torso_w, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16,
                    tol=0.01)
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"))
    K.push_out_body(al["trousers_seat"].rows, fr, U.w_trunk, rad, reach=0.12, tol=0.008)
    p = al["gam_skirt"]
    K.push_out_body(p.rows, fr, p.weights, rad, reach=0.24, tol=0.0)
    br = breastplate()
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    K.push_out_body(br[0].rows, fr, torso_w, lambda q: Vector((-math.copysign(1, q.x), -0.3, 0)).normalized(), reach=0.10,
                    tol=0.008)
    fr = K.pose_frames(body, ("UpperTorso", ), ("rest",))
    for nm in ("gam_collar", "shirt_neck"):
        K.push_out_body(al[nm].rows, fr, al[nm].weights, rad, reach=0.2, tol=0.0)
    pcs += br + pauldron(body) + belt() + vambraces() + cape(body) + boots()
    al = {p.name: p for p in pcs}
    fr = K.pose_frames(body, ())
    n = clear_of(al["cape"].rows, cape_w, [al["gam_sleeve_Left"]], fr, Vector((0.85, 0.0, 1.25)))
    print("cape points moved off the sleeve:", n)
    lay_patch_on(al["cape_patch"], al["cape"])
    fr = K.pose_frames(body, ("RightHand", "RightLowerArm"), ("rest",))
    h = cialo_b.J("RightWrist")
    K.push_out_body(al["palm_wrap"].rows, fr, w_fixed({"RightHand": 1.0}),
                    lambda q: Vector((q.x - h.x, q.y - h.y, 0)).normalized(), reach=0.1, tol=0.0)
    for row in al["palm_wrap"].rows[1:5]:  # the wound linen's own thickness over the skin
        for k, q in enumerate(row):
            row[k] = q + Vector((q.x - h.x, q.y - h.y, 0)).normalized() * 0.016
    DENT_UV[:] = grid_su_sv(al["breast"], on_gam(-115, 0.98, 0.08))
    b = al["breast"]
    q = min((q for row in b.rows for q in row), key=lambda q: (q.x - DENT.x) ** 2 + (q.z - DENT.z) ** 2)
    DENT_UV[:] = grid_su_sv(b, q)
    for nm in ("gam_skirt", "gam_sleeve_Left"):
        p = al[nm]
        p.measure()
        m = len(p.rows) // 2
        CHANNELS[nm] = [c / p.row_len[m] for c in p.row_cum[m][::2]]
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights):
            p.weights = shell_weights(p)
    return pcs


TITLES = {
    "v4": "Rekrut Strazy v4 - faldy peleryny w geometrii, gladkie okucia butow, jasniejsza czerwien",
    "v3": "Rekrut Strazy v3 - peleryna do kregoslupa z ogonem na zewnatrz, szersza klapa na piersi",
    "v2": "Rekrut Strazy v2 - kierunek 'Warta': peleryna do kregoslupa z ogonem na zewnatrz, widac kremowe plecy i paski",
    "v1a": "Rekrut Strazy v1a 'Warta' - krotka peleryna przez lewy bark i ramie, ogon na zewnatrz; okragly naramiennik z 3 folgami",
    "v1b": "Rekrut Strazy v1b 'Zaciag' - waska peleryna prosto w dol do kolan; naramiennik z 2 plyt z oslona szyi, krotki napiersnik",
}

LAYER_NAMES = {
    "L1_Przeszywanica": "przeszywanica pikowana w pionowe kanaly do pol uda (rozciecie z przodu i z tylu), rekawy, stojka, "
                        "brzeg lnianej koszuli",
    "L2_Spodnie": "welniane spodnie z latami na kolanach",
    "L3_Napiersnik": "prosty napiersnik (walcowany brzeg, nity, wgniecenie), folga, paski na krzyz na plecach z klamrami",
    "L3_Naramiennik": "duzy naramiennik na prawym barku (slady mlotka), folgi do lokcia, pasek",
    "L4_Pas": "szeroki pas z klamra i jezykiem, kolko na bron, sakwa, buklak",
    "L5_Karwasze": "skorzane karwasze ze sznurowaniem i klamerkami, owinieta prawa dlon",
    "L5_Peleryna": "czerwona peleryna na lewym barku z lata i pasem przy rabku, walek przy szyi, kuta klamra, zeton rekruta",
    "L6_Buty": "buty z wywinieta cholewa, pasek z klamra, okute noski"}


# ---------------------------------------------------------------------------------------------------------------
# build


_render_to = ZK.render_to


def make_render_to(fast):
    def f(path):
        sc = bpy.context.scene
        sc.render.threads_mode = "FIXED"
        sc.render.threads = 1
        if fast:
            sc.cycles.samples = 10
        return _render_to(path)
    return f


def scaled_copies(body, objs, sx, sy):
    """The game's body sliders: everything but the head widened in place (evaluated copies)."""
    dg = bpy.context.evaluated_depsgraph_get()
    tmp = []
    for ob in list(body.parts.values()) + objs:
        if ob.name == body.parts["Head"].name:
            continue
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        mw = ob.matrix_world.copy()
        for v in me.vertices:
            q = mw @ v.co
            v.co = Vector((q.x * sx, q.y * sy, q.z))
        c = lclib.link(bpy.data.objects.new("scaled_" + ob.name, me))
        ob.hide_render = True
        tmp.append((c, ob))
    return tmp


def sliders_render(body, objs, out, name):
    cam = K.setup_scene((340, 500), 24)
    shots = []
    for lab, sx, sy in (("1,0 x 1,0", 1, 1), ("szer. 1,1 / gleb. 1,2", 1.1, 1.2)):
        tmp = scaled_copies(body, objs, sx, sy)
        for v in ("three", "side", "back"):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), lab))
        for c, ob in tmp:
            ob.hide_render = False
            lclib.remove([c])
    sheet = Image.new("RGB", (340 * 6, 500))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 340, 0))
    sheet.save(os.path.join(out, name))


def flat_mat(name, col, metal=0.0, rough=0.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = [(int(col[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] + [1]
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


def hair_weapon_render(body, objs, out, name):
    """Long hair and a weapon on the back, plain solids: the hair to the shoulder blades, the weapon with the sizes of
    Data/WeaponLooks (sword1h, axe). The weapon lies flat on whatever sticks out most under it."""
    hair = flat_mat("hair", "#4A2F1E", 0.0, 0.6)
    rows = []
    for z, a, b, cy, half in ((0.98, 0.42, 0.10, 0.70, 180.0), (1.30, 0.56, 0.13, 0.69, 180.0), (1.62, 0.62, 0.17, 0.62, 180.0),
                              (1.86, 0.66, 0.24, 0.52, 180.0), (2.10, 0.70, 0.40, 0.33, 180.0), (2.50, 0.71, 0.52, 0.20, 180.0),
                              (2.90, 0.71, 0.60, 0.10, 180.0), (3.10, 0.67, 0.62, 0.04, 180.0), (3.24, 0.52, 0.50, 0.02, 180.0)):
        rows.append(G.ring(Vector((0, cy, z)), a, b, 2.6, 24))
    n = len(rows[0])
    vs = [q for row in rows for q in row] + [Vector((0, 0.72, 0.93)), Vector((0, 0.02, 3.28))]
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n)]
    fs += [((i + 1) % n, i, len(vs) - 2) for i in range(n)] + [((len(rows) - 1) * n + i, (len(rows) - 1) * n + (i + 1) % n, len(vs) - 1) for i in range(n)]
    me = bpy.data.meshes.new("hair")
    me.from_pydata(vs, [], fs)
    me.materials.append(hair)
    for q in me.polygons:
        q.use_smooth = True
    h_ob = lclib.link(bpy.data.objects.new("hair", me))
    steel, grip, wood = flat_mat("w_steel", "#C9CED6", 0.7, 0.35), flat_mat("w_grip", "#4A3324"), flat_mat("w_wood", "#5A4632")
    # (size, position) in WeaponLooks' frame: x across the flat, y towards the edge, -z towards the tip
    looks = {"miecz": ([((0.12, 0.32, 2.6), (0, 0, -1.75), steel), ((0.22, 0.9, 0.16), (0, 0, -0.42), steel),
                        ((0.18, 0.18, 0.7), (0, 0, 0), grip), ((0.24, 0.24, 0.24), (0, 0, 0.42), steel)],
                       Vector((0.62, 0, -0.78)).normalized(), Vector((-0.62, 0, 1.98))),
             "topor": ([((0.1, 0.9, 0.75), (0, 0.4, -1.75), steel), ((0.12, 0.12, 0.85), (0, 0.85, -1.75), steel),
                        ((0.18, 0.18, 2.4), (0, 0, -0.8), wood)],
                       Vector((-0.50, 0, 0.87)).normalized(), Vector((0.30, 0, 0.62)))}
    cam = K.setup_scene((420, 560), 24)
    shots, info = [], {}
    for wname, (parts, ax, at) in looks.items():
        side = Vector((ax.z, 0, -ax.x)) * (1 if wname == "miecz" else -1)
        for pose in ("rest", "run"):
            K.set_pose(body, pose)
            dg = bpy.context.evaluated_depsgraph_get()
            top = 0.0
            for size, pos, _ in parts:
                for a in (-0.5, -0.25, 0, 0.25, 0.5):
                    for b in (-0.5, 0, 0.5):
                        q = at + ax * (-pos[2] + a * size[2]) + side * (pos[1] + b * size[1])
                        hit = bpy.context.scene.ray_cast(dg, Vector((q.x, 6, q.z)), -Y, distance=6.0)
                        if hit[0]:
                            top = max(top, hit[1].y + size[0] / 2)
            info[f"{wname}:{pose}"] = round(top, 3)
        K.set_pose(body, "rest")
        y = info[wname + ":rest"] + 0.02
        tmp = []
        for size, pos, mat in parts:
            c = at + ax * -pos[2] + side * pos[1] + Y * y
            vv = [c + ax * (sz * size[2] / 2) + side * (sy * size[1] / 2) + Y * (sx * size[0] / 2)
                  for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
            m = bpy.data.meshes.new(wname)
            m.from_pydata(vv, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            m.materials.append(mat)
            tmp.append(lclib.link(bpy.data.objects.new(wname, m)))
        for v, lab in (("back", "tyl"), ("side", "bok")):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), f"{lab}: dlugie wlosy + {wname}"))
        lclib.remove(tmp)
    lclib.remove([h_ob])
    sheet = Image.new("RGB", (420 * len(shots), 560))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 420, 0))
    sheet.save(os.path.join(out, name))
    print("weapon depth behind the body (y):", info)


def strip_lights():
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    ZK.add_cape_bones(body, CAPE_CHAIN)
    ZK.CAPE_SWING.clear()
    ZK.CAPE_SWING.update(CAPE_SWING)
    K.set_pose = ZK.set_pose
    K.render_to = make_render_to(fast)
    pcs = outfit(body)
    K.CFG.update({"bg": "#4A4238", "shadow_prefixes": ("strap_buckle", "clasp", "token", "weapon_ring", "skin_c"),
                  "shadow_rims": (), "receivers": ("L1_Przeszywanica", "L3_Napiersnik", "L4_Pas", "L5_Peleryna"),
                  "title_roblox": f"Rekrut Strazy {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
    sty = styles()
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.4
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    twins = {p.share: p for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:
        if p.share in twins and p.double and p.rect_in is None:
            p.rect_in = twins[p.share].rect_in
    print(f"[{variant}] pieces {len(pcs)}  density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    atlas_img = K.to_image("bw_albedo", albedo)
    ao_img = bpy.data.images.new("bw_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm_img = bpy.data.images.load(npath)
    nrm_img.colorspace_settings.name = "Non-Color"
    mr_img = bpy.data.images.new("bw_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new("bw_em", 8, 8, alpha=False)
    em_img.pixels.foreach_set([0.0, 0.0, 0.0, 1.0] * 64)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    for ln, m in mats.items():
        m.name = "BazaWojownik_" + ln
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is atlas_img:
                n["role"] = "albedo"
    objs, tris = [], {}
    for lname in sorted(layers):
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    print(f"[{variant}] triangles {tris}  total {sum(tris.values())}")
    big = sorted(((sum(len(f) - 2 for f in G.build_piece(p, ATLAS, {s: k for k, s in enumerate(K.SLOTS)})[1]), p.name)
                  for p in pcs), reverse=True)[:16]
    print("   biggest", big)
    mr, _ = K.property_maps(pcs, objs)
    mrpath = os.path.join(out, f"{variant}_mr.png")
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(mrpath)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is mr_img:
                n.image = bpy.data.images.load(mrpath)
                n.image.colorspace_settings.name = "Non-Color"
    clip = K.check_clipping(body, objs) if check else {}
    K.bake_ao(objs, ao_img, 12 if fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    for p in pcs:
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is not None and slot == "linen":
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.66 + 0.34 * np.clip(K.blur(aoa, 2.0)[sl], 0, 1) ** 0.8
    shade = shade * (1 - K.contact_shadows(pcs, objs, density))
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(albedo * shade[..., None], 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    final = bpy.data.images.load(apath)
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
            elif n.type == "TEX_IMAGE" and n.get("role") == "albedo":
                n.image = final
    glb = os.path.join(out, f"{variant}_baza_wojownik.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        if name != "Head":  # the repo is public: no Roblox template mesh
            ob.select_set(True)
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": sum(tris.values()), "density": density, "pieces": [p.name for p in pcs],
              "atlas_use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3),
              "widths": K.silhouette_widths(objs),
              "clip": {pose: sum(v for k, v in clip.items() if k[0] == pose) for pose in ("rest", "walk", "run")},
              "clip_pieces": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda kv: -kv[1])}}
    if os.environ.get("BW_BLEND"):
        bpy.ops.wm.save_as_mainfile(filepath=os.environ["BW_BLEND"])
    if not render:
        return result
    only = os.environ.get("BW_ONLY", "sheet,close,player,front,sliders,hair,roblox").split(",")
    K.setup_scene((340, 500), 28)
    strip_lights()
    if "sheet" in only:
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES.get(variant, f"Rekrut Strazy {variant}"))
    else:
        K.setup_scene((340, 500), 28)
    K.set_pose(body, "rest")
    if "close" in only:
        shots = []
        for nm, yaw, tgt in (("_a.png", -26.0, Vector((0, -0.1, 1.12))), ("_b.png", 158.0, Vector((0, 0.2, 1.02)))):
            K.closeup_render(out, nm, yaw, tgt, 7.6)
            shots.append(Image.open(os.path.join(out, nm)).convert("RGB"))
            os.remove(os.path.join(out, nm))
        sheet = Image.new("RGB", (1800, 1000))
        for i, im in enumerate(shots):
            sheet.paste(im, (900 * i, 0))
        sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    if "player" in only:
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if "front" in only:
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if "sliders" in only:
        strip_lights()
        sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if "hair" in only:
        strip_lights()
        hair_weapon_render(body, objs, out, f"{variant}_wlosy_bron.png")
    if "roblox" in only:
        strip_lights()
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def measurements(variant, r):
    return {
        "rzecz": "postac.baza_wojownik", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 12000, "cel": "9000-10000", "warstwa": 4000},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES,
        "materialy": {"pikowany len (przeszywanica)": CREAM, "welna czerwona (peleryna)": RED, "stal": STEEL,
                      "skora": LEATHER, "welna spodni": WOOL, "kute zelazo i mosiezny zeton": IRON},
        "akcesoria": ["kuta klamra", "zeton rekruta", "kolko na bron", "sakwa", "buklak", "karwasze (2)",
                      "owinieta dlon", "paski napiersnika z klamrami", "lata na pelerynie, polach i kolanach",
                      "okute noski butow"],
        "neon_poza_warstwami": [], "pointlight": "brak", "kosci_peleryny": [b[0] for b in CAPE_CHAIN],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "wykorzystanie_atlasu": r["atlas_use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele (3 promienie, glebiej niz 0.012), rest / walk / run", **r["clip"],
                      "elementy": r["clip_pieces"]}}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v5")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    for v in a.variant.split(","):
        r = build_variant(v, a.templates.rstrip("/") + "/", a.out, not a.no_render, a.fast, not a.no_check)
        print(v, r["total"], r["clip"], r["widths"])
        with open(os.path.join(a.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
