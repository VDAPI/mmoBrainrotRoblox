"""Outfit "Mieszczanin" (postac.mieszczanin): the Burgher, a common outfit for every class, on body B v3
(tools/postac/cialo_b.py).

A prosperous master clothier of the town of the cold dusk. The signature, read from behind in the player's camera:
a big soft beret flopping over the left side of the head, with a long barred plume, over a waistcoat whose back
carries the second sign (the apron strings tied in a big bow).

Layers (separate objects, one 1024 atlas; every one but the beret is a layered accessory):
  L1_Spodnia    linen shirt with full sleeves rolled above the elbow, breeches gathered under the knee, stockings
  L2_Kamizelka  the waistcoat: buttons, a laced back, shoulder wings, a peplum split at the back over a warm lining
  L3_Fartuch    the apron (pocket, tape measure), its waistband, the bow at the back with long ends
  L4_Pas        belt, tailor's shears in a holster, the purse, (v1b) bolts of cloth
  L5_Ozdoby     the neckerchief, the guild chain with a medallion, the wrist pincushion, a wound tape
  L6_Buty       buckled shoes
  L7_Beret      the beret with its coif, plume and guild brooch: a rigid head accessory (weights: Head)

Versions:
  v1a  floppy beret + plume, laced back, linen apron tied in a big bow
  v1b  slashed beret with a brooch, half belt and brass buttons at the back, leather apron, two bolts of cloth
  v2+  see WPISY.md

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/mieszczanin.py --templates DIR --out DIR --variant v1a|v1b|v3
     [--fast] [--no-render]      env MS_SHEET_ONLY / MS_QUICK as in uczen_akademii.py
The kit and the generic painter layers are the ones of uczen_akademii (imported, not copied).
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
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, ss, interp, lerp, w_fixed, w_arm, w_leg, w_foot, fold_rows  # noqa: E402,F401
from uczen_akademii import (lay_ash_dust, lay_band, lay_creases, lay_hem_wear, lay_highlight_cap, lay_linen_folds,  # noqa: E402
                            lay_patch, lay_scuffs, lay_sewn_seams, lay_side_fold, lay_band_shadows, outward,
                            on_skirt, skirt_at, skirt_like, skirt_w, torso_w, waist_pt, cells)

ATLAS = K.ATLAS
VARIANT = "v1a"

LINEN, LINEN_D, LINEN_L = "#D3C6A6", "#A9986F", "#E6DCC2"
OCHRE, OCHRE_D = "#B5843A", "#7E5A28"
APRON, APRON_D, APRON_L = "#817867", "#5F5A50", "#A8A294"  # grey linen, 1.5 tones under the shirt
LEATHER, LEATHER_L, LEATHER_D = "#4A3222", "#6E4C32", "#2C1F17"
BREECH = "#3A3436"
BRASS, BRASS_D, BRASS_L = "#B08A4A", "#8A6D3E", "#CDA763"
STEEL = "#8C9298"
RED = "#A2442F"

# the four dyes: (waistcoat, its dark, its light), (beret, dark, light)
DYES = {
    "petrol": (("#294A54", "#182E36", "#4B7079"), ("#7C3B2A", "#4A2219", "#A2624A")),
    "sliwka": (("#4A2E41", "#2D1A27", "#6E4C62"), ("#3A586E", "#22384A", "#5A7C94")),
    "oliwka": (("#4B4F32", "#2C2F1D", "#6E7450"), ("#74402A", "#44241A", "#99644A")),
    "tyton": (("#6B482E", "#42291A", "#8F6B4B"), ("#2C5459", "#193337", "#4A777C")),
}
DYE = "petrol"


def pal():
    (m, md, ml), (h, hd, hl) = DYES[DYE]
    if VARIANT == "v1b" and DYE == "petrol":
        (m, md, ml), (h, hd, hl) = DYES["tyton"]
    return {"m": m, "md": md, "ml": ml, "h": h, "hd": hd, "hl": hl}


def is_b():
    return VARIANT == "v1b"


def vnum():
    return int("".join(c for c in VARIANT if c.isdigit()))


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def lay_damask(col, step=0.27, amount=0.62):
    """A woven tone-on-tone brocade: an ogee lattice with a pomegranate in every field; the thread worn away in
    places (value noise), so it never reads as a printed grid."""
    def f(cv):
        lay = Image.new("L", (cv.w, cv.h), 0)
        d = ImageDraw.Draw(lay)
        ph = step * 1.5  # the lattice's height
        n = int(cv.W / step) + 2
        lw = max(1, int(0.013 * cv.ppu))
        for i in range(-n, n + 1):
            for s in (-1, 1):
                d.line([cv.px((i + 0.25 * s * math.cos(2 * math.pi * sv / ph) + 0.25 * s) * step, sv)
                        for sv in np.linspace(0, cv.H, max(8, int(cv.H * 40)))], fill=235, width=lw)
        for j in range(-1, int(cv.H / ph * 2) + 2):
            for i in range(-n, n + 1):
                x, y = cv.px((i + 0.5 * (j % 2)) * step, j * ph / 2)
                e = step * 0.15 * cv.ppu
                d.polygon([(x, y - e * 1.5), (x + e * .75, y - e * .2), (x, y + e * .9), (x - e * .75, y - e * .2)], fill=255)
                for q in (-1, 1):
                    d.line((x, y + e * 1.4, x + q * e * 1.1, y + e * 0.3, x + q * e * 0.9, y - e * 0.6), fill=220, width=lw)
        wear = 0.65 + 0.45 * P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.3), np.random.default_rng(5))
        a = np.asarray(lay, np.float32) / 255.0 * amount * np.clip(wear, 0, 1)
        shade = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        cv.img = cv.img * (1 - a[..., None]) + P.hexf(col) * shade * a[..., None]
        cv.hgt = cv.hgt + 0.10 * a
    return f


def lay_stripes(col, fr, width=0.02, alpha=0.8):
    """Woven stripes across the piece (rows): sv positions in studs from the bottom."""
    def f(cv):
        k = np.zeros_like(cv.sv)
        for s in fr:
            k = np.maximum(k, (np.abs(cv.sv - s) < width / 2).astype(np.float32))
        k = (k * alpha)[..., None]
        shade = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        cv.img = cv.img * (1 - k) + P.hexf(col) * shade * k
    return f


def lay_vstripes(col, period, width, alpha=0.6):
    def f(cv):
        k = (np.abs(((cv.su / period) % 1.0) - 0.5) < width / period / 2).astype(np.float32) * alpha
        shade = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        cv.img = cv.img * (1 - k[..., None]) + P.hexf(col) * shade * k[..., None]
    return f


def lay_panels(n, amt, col, v0=0.0, alt=None, pipe=0.0):
    """The beret's crown sewn of n gores: alternate gores a step darker (or of the cloth `alt`), a seam with a lit
    ridge and stitches; pipe: corded piping of that width on the seams instead."""
    def f(cv):
        fr = (cv.su / np.maximum(cv.half, 1e-3) + 1) / 2 * n
        k = np.floor(fr)
        d = np.abs(fr - np.round(fr)) * 2 * cv.half / n
        on = (cv.V > v0).astype(np.float32)
        odd = (k % 2) * on
        if alt is not None:
            sh = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
            cv.img = cv.img * (1 - odd[..., None]) + P.hexf(alt) * sh * odd[..., None]
        else:
            cv.mul(1 - amt * odd)
        if pipe:
            m = np.clip(1.5 - d / (pipe / 2), 0, 1) * on
            sh = np.exp(-(d / pipe) ** 2 * 0.6) * on * (1 - m)
            tw = 0.80 + 0.32 * (np.sin(cv.sv * 2 * math.pi / 0.05) > 0)
            cv.mul(1 - 0.45 * sh)
            cv.img = cv.img * (1 - m[..., None]) + P.hexf(col) * tw[..., None] * m[..., None]
            cv.hgt = np.maximum(cv.hgt, 0.7 * m)
            return
        seam = np.exp(-(d / 0.014) ** 2) * on
        ridge = np.exp(-((d - 0.04) / 0.02) ** 2) * on
        dash = (np.sin(cv.sv * 2 * math.pi / 0.06) > 0) * np.exp(-((d - 0.045) / 0.008) ** 2) * on
        cv.mul((1 - 0.5 * seam) * (1 + 0.16 * ridge))
        cv.img = cv.img * (1 - 0.5 * dash[..., None]) + P.hexf(col) * 0.5 * dash[..., None]
        cv.hgt = cv.hgt - 0.7 * seam + 0.35 * ridge
    return f


def lay_net(col, step):
    """A knotted net: diagonal cords with a shadow, a bead on every crossing."""
    def f(cv):
        a, b = (cv.su + cv.sv) / step, (cv.su - cv.sv) / step
        da, db = np.abs(a - np.round(a)) * step * 0.7, np.abs(b - np.round(b)) * step * 0.7
        d = np.minimum(da, db)
        m = np.clip(1.5 - d / 0.010, 0, 1)
        sh = np.exp(-(d / 0.03) ** 2) * (1 - m)
        kn = np.clip(1.5 - np.sqrt(da ** 2 + db ** 2) / 0.022, 0, 1)
        cv.mul(1 - 0.45 * sh)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(col) * m[..., None]
        cv.img = cv.img * (1 - kn[..., None]) + P.hexf(BRASS_L) * kn[..., None]
        cv.hgt = np.maximum(cv.hgt, np.maximum(m * 0.5, kn))
    return f


def lay_felt(amount=0.10, seed=3):
    """Felted wool: short random fibres and rubbed lighter patches."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = rng.random((max(2, cv.h // 2), max(2, cv.w // 5))).astype(np.float32)
        im = Image.fromarray((n * 255).astype(np.uint8), "L").resize((cv.w, cv.h), Image.BICUBIC)
        a = np.asarray(im, np.float32) / 127.5 - 1
        big = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.22), rng)
        cv.mul(1 + amount * 0.7 * a + amount * 0.8 * big)
    return f


def lay_ring(v, width, col, relief=0.7):
    """Piping: a corded line round the piece at the fraction v of its height."""
    def f(cv):
        d = np.abs(cv.sv - v * cv.H) / (width / 2)
        m = np.clip(1.4 - d, 0, 1)
        tw = 0.82 + 0.3 * (np.sin((cv.su + cv.sv) * 2 * math.pi / 0.05) > 0)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(col) * tw[..., None] * m[..., None]
        cv.hgt = np.maximum(cv.hgt, m * relief)
        sh = np.exp(-((cv.sv - v * cv.H + width) / width) ** 2) * (1 - m)
        cv.mul(1 - 0.35 * sh)
    return f


def lay_slashes(v0, v1, n, col, edge, wild=0.0):
    """Renaissance slashes: lens-shaped cuts with the warm lining puffing through, a stitched rim. wild: uneven
    spacing, length, width and lean (v2: no even row of teeth)."""
    def f(cv):
        r = random.Random(23)

        def draw(d):
            for k in range(n):
                fr = (k + 0.5 + wild * r.uniform(-0.28, 0.28)) / n * 2 - 1
                a0 = v0 + wild * r.uniform(-0.015, 0.03)
                a1 = v1 + wild * r.uniform(-0.09, 0.05)
                wd, lean = 0.075 * (1 + wild * r.uniform(-0.25, 0.35)), wild * r.uniform(-0.09, 0.09)
                for col_, g in ((edge, 1.35), (col, 1.0)):
                    L, Rr = [], []
                    for q in range(13):
                        s = q / 12
                        sv = cv.H * lerp(a0 - (g - 1) * 0.03, a1 + (g - 1) * 0.03, s)
                        w = wd * g * math.sin(math.pi * s ** 0.8) ** 0.8
                        c = fr * cv.half_at(sv) + lean * s
                        L.append(cv.px(c - w, sv))
                        Rr.append(cv.px(c + w, sv))
                    d.polygon(L + Rr[::-1], fill=P.rgb8(P.hexf(col_)))
                for off in (-0.03, 0.0, 0.03):
                    a = [cv.px(fr * cv.half_at(cv.H * lerp(a0, a1, q)) + lean * q + off * 0.8, cv.H * lerp(a0, a1, q))
                         for q in (0.25, 0.75)]
                    d.line(a, fill=P.rgb8(P.hexf(col) * 0.72), width=max(1, int(0.008 * cv.ppu)))
        cv.overlay(draw, relief=0.4)
    return f


def shears(d, x, y, r, c, dark):
    """The clothiers' guild sign: crossed shears, points up."""
    w = max(2, int(r * 0.20))
    for s in (-1, 1):
        d.polygon([(x - s * r * 0.10, y + r * 0.15), (x + s * r * 0.10, y + r * 0.10), (x + s * r * 0.42, y - r * 0.95)],
                  fill=c)
        d.line((x, y + r * 0.10, x + s * r * 0.36, y + r * 0.48), fill=c, width=w)
        e = r * 0.27
        cx, cy = x + s * r * 0.42, y + r * 0.66
        d.ellipse((cx - e, cy - e, cx + e, cy + e), outline=c, width=max(2, int(r * 0.13)))
    e = r * 0.09
    d.ellipse((x - e, y + r * 0.05 - e, x + e, y + r * 0.05 + e), fill=dark)


def lay_guild(enamel):
    def f(cv):
        def fn(d, x, y, r):
            d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(enamel)))
            for a in range(0, 360, 30):
                e = r * 0.07
                cx, cy = x + math.cos(math.radians(a)) * r * 1.12, y + math.sin(math.radians(a)) * r * 1.12
                d.ellipse((cx - e, cy - e, cx + e, cy + e), fill=P.rgb8(P.hexf(BRASS_D) * 0.6))
            shears(d, x, y, r * 0.80, P.rgb8(P.hexf("#E9CB86")), P.rgb8(P.hexf(BRASS_D) * 0.5))
        cells(fn)(cv)
    return f


def lay_plume():
    """A pheasant's tail feather: cream, broad rust and dark bars bent along the barbs, a dark tip, a pale rachis."""
    def f(cv):
        s = cv.sv - np.abs(cv.su) * 0.9
        per = 0.155 if vnum() == 1 else 0.235
        ph = (s / per) % 1.0
        bar = np.clip(1.6 - np.abs(ph - 0.5) / 0.17, 0, 1)
        core = np.clip(1.4 - np.abs(ph - 0.5) / 0.09, 0, 1)
        cv.img = cv.img * (1 - bar[..., None]) + P.hexf("#8E4A28") * bar[..., None]
        cv.img = cv.img * (1 - core[..., None]) + P.hexf("#33231B") * core[..., None]
        tip = np.clip((cv.V - (0.90 if vnum() == 1 else 0.84)) / 0.05, 0, 1)
        cv.img = cv.img * (1 - tip[..., None]) + P.hexf("#33231B") * tip[..., None]
        barb = np.sin((cv.sv - np.abs(cv.su) * 1.3) * 2 * math.pi / 0.03)
        cv.mul(1 + 0.10 * barb)
        ra = np.exp(-((cv.U - 0.42) / 0.035) ** 2)
        cv.img = cv.img * (1 - 0.8 * ra[..., None]) + P.hexf("#EFE2C2") * 0.8 * ra[..., None]
        cv.hgt = cv.hgt + 0.12 * barb + 0.6 * ra
    return f


def lay_spiral():
    """The end of a bolt: the cloth's rolled layers (rows run from the rim to the middle)."""
    def f(cv):
        a = (cv.V * 5 + cv.U) % 1.0
        cv.mul(0.62 + 0.55 * np.abs(a - 0.5) * 2)
    return f


def lay_ticks(col=LEATHER_D):
    """The tape measure: short and long marks, every fifth long with a dot."""
    def f(cv):
        def draw(d):
            n = int(cv.W / 0.045) if cv.W > cv.H else int(cv.H / 0.045)
            for k in range(n):
                ln = 0.8 if k % 5 == 0 else 0.4
                if cv.W > cv.H:
                    x = (k + 0.5) * cv.w / n
                    d.line((x, cv.h, x, cv.h * (1 - ln)), fill=P.rgb8(P.hexf(col)), width=max(1, int(0.009 * cv.ppu)))
                else:
                    y = (k + 0.5) * cv.h / n
                    d.line((0, y, cv.w * ln, y), fill=P.rgb8(P.hexf(col)), width=max(1, int(0.009 * cv.ppu)))
        cv.overlay(draw)
    return f


def lay_dots(col, step=0.13, r=0.017, edge=None):
    """Resist-printed little flowers of four dots, staggered and jittered."""
    def f(cv):
        rnd = random.Random(9)

        def draw(d):
            for j in range(int(cv.H / step) + 2):
                for i in range(-int(cv.W / step), int(cv.W / step) + 1):
                    x, y = cv.px((i + 0.5 * (j % 2)) * step + rnd.uniform(-.01, .01), j * step + rnd.uniform(-.01, .01))
                    e = r * cv.ppu
                    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                        d.ellipse((x + dx * e * 1.1 - e * .7, y + dy * e * 1.1 - e * .7, x + dx * e * 1.1 + e * .7,
                                   y + dy * e * 1.1 + e * .7), fill=P.rgb8(P.hexf(col)))
        cv.overlay(draw, relief=0.0)
    return f


def lay_placket(width, col, stitch):
    """The laced opening down the middle of the back: a dark gap between two reinforced edges with eyelets."""
    def f(cv):
        a = np.abs(cv.su)
        lo = cv.sv < cv.H * 0.70
        gap = (a < 0.030) & lo
        strip = (a >= 0.030) & (a < width) & lo
        cv.img = np.where(gap[..., None], P.hexf(col) * 0.45, cv.img)
        cv.img = np.where(strip[..., None], P.hexf(col) * (0.95 + 0.05 * np.sin(cv.sv * 160))[..., None], cv.img)
        cv.hgt = np.where(strip, 0.5, np.where(gap, -0.4, cv.hgt))

        def draw(d):
            for s in (-1, 1):
                for k in range(0, int(cv.H * 0.70 / 0.05)):
                    d.line((*cv.px(s * (width - 0.012), k * 0.05), *cv.px(s * (width - 0.012), k * 0.05 + 0.03)),
                           fill=P.rgb8(P.hexf(stitch)), width=max(1, int(0.009 * cv.ppu)))
        cv.overlay(draw)
    return f


# ---------------------------------------------------------------------------------------------------------------
# helpers

WPROF = [(0.36, 0.734, 0.454, 0.00, 2.45), (0.62, 0.672, 0.436, 0.00, 2.45), (0.95, 0.784, 0.464, -0.012, 2.45),
         (1.18, 0.872, 0.474, -0.02, 2.5), (1.36, 0.906, 0.468, -0.015, 2.5), (1.52, 0.892, 0.446, -0.01, 2.5),
         (1.66, 0.800, 0.404, 0.00, 2.4), (1.76, 0.646, 0.354, 0.01, 2.3), (1.84, 0.500, 0.330, 0.01, 2.1),
         (1.93, 0.455, 0.375, 0.02, 2.1)]


def on_vest(t, z, out=0.0):
    zs = [q[0] for q in WPROF]
    a, b, cy, n = (interp(z, zs, [q[k] for q in WPROF]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def strip(name, layer, slot, style, wt, path, side, width, thick=0.01, inside=None, density=0.5, mid=False, share=None):
    """A ribbon along `path`; side(k) = the unit vector across it, width a number or a function of 0..1."""
    m = len(path)
    rows = [[], [], []] if mid else [[], []]
    for k, q in enumerate(path):
        w = width(k / (m - 1)) if callable(width) else width
        sd = side(k) if callable(side) else side
        for j, r in enumerate(rows):
            r.append(q + sd * (w * (j / (len(rows) - 1) - 0.5)))
    return Piece(name, layer, slot, style, wt, rows=rows, closed=False,
                 double={"thick": thick, "style": style, "slot": slot, "density": density}, inside=inside, share=share)


def button(c, o, r, name, layer, wt, share="button", style="brass_plain", n=7):
    rows = G.lathe(c, o, [(r, 0.0), (r * 1.05, r * 0.3), (r * 0.6, r * 0.7)], n)
    return Piece(name, layer, "metal", style, wt, rows=rows, closed=True, uvmode="norm",
                 caps=(None, c + o.normalized() * r * 0.8), share=share, inside=c)


# ---------------------------------------------------------------------------------------------------------------
# L1


def underwear():
    pcs = []
    rows = [G.ring(Vector((0, cy, z)), a - 0.034, b - 0.034, n, 16) for z, a, b, cy, n in WPROF[:3] + WPROF[4:]]
    pcs.append(Piece("shirt_torso", "L1_Spodnia", "linen", "shirt", torso_w, rows=rows, closed=True))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # the full sleeve: gathered into the shoulder and into a thick roll above the elbow; its inner edge stays off
        # the torso, all the fullness goes outwards
        prof = [(0.70, 0.250), (0.76, 0.300), (0.86, 0.338), (1.00, 0.352), (1.16, 0.345), (1.30, 0.322)]
        rows, c, amps = [], [], []
        for z, r in prof:
            rx = min(r, 0.300)
            cc = Vector((sx * (0.705 + rx + 0.02 * ss(0.7, 1.0, z)), 0.0, z))
            rows.append(G.ring(cc, rx, r * 0.97, 2.1, 16))
            c.append(cc)
            amps.append(0.022 if z < 1.2 else 0.014)
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.90 + 0.34 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.29 * e, 2.1, 16))
            c.append(cc)
            amps.append(0.010)
        cap = Vector((sx * 0.84, 0, 1.685))
        rows, F = fold_rows(rows, c, amps, 7, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L1_Spodnia", "linen", "sleeve", w_arm(side), rows=rows, closed=True, fold=F,
                         caps=(None, cap)))
        cc = Vector((sx * 0.965, 0, 0))
        rows = []
        for q, (z, r) in enumerate(((0.695, 0.212), (0.600, 0.246), (0.585, 0.276), (0.63, 0.296), (0.70, 0.296),
                                    (0.745, 0.276), (0.752, 0.244))):
            row = G.ring(cc + Z * z, r * 0.95, r, 2.1, 14)
            for k, p in enumerate(row):
                p.z += 0.012 * math.sin(k * 1.9 + q + sx)
            rows.append(row)
        pcs.append(Piece("sleeve_roll_" + side, "L1_Spodnia", "linen", "sleeve_roll", w_arm(side), rows=rows,
                         closed=True, inside=cc + Z * 0.66))
        # breeches: gathered under the knee into a buttoned band
        prof = [(-1.255, 0.322, 0.326, 0.02), (-1.24, 0.340, 0.344, 0.02), (-1.16, 0.340, 0.344, 0.02),
                (-1.145, 0.326, 0.330, 0.01), (-1.08, 0.366, 0.372, 0.0), (-0.95, 0.380, 0.388, 0.0),
                (-0.74, 0.364, 0.372, 0.0), (-0.52, 0.340, 0.345, 0.0), (-0.30, 0.330, 0.330, 0.0)]
        c = [Vector((sx * (0.345 + 0.6 * max(0, a - 0.34)), cy, z)) for z, a, b, cy in prof]
        rows = [G.ring(cc, a, b, 2.1, 14) for cc, (z, a, b, cy) in zip(c, prof)]
        rows, F = fold_rows(rows, c, [0, 0, 0, 0.006, 0.016, 0.014, 0.008, 0, 0], 7, phase=0.5 * sx)
        pcs.append(Piece("breeches_" + side, "L1_Spodnia", "linen", "breeches", w_leg(side), rows=rows, closed=True,
                         fold=F))
        o = Vector((sx * 0.94, -0.34, 0)).normalized()
        pcs.append(button(Vector((sx * 0.35, 0.02, -1.20)) + o * 0.345, o, 0.034, "breech_button_" + side,
                          "L1_Spodnia", side + "LowerLeg"))
        prof = [(-1.755, 0.296, 0.302), (-1.66, 0.300, 0.306), (-1.48, 0.314, 0.322),
                (-1.32, 0.312, 0.318), (-1.22, 0.306, 0.310)]
        a = cialo_b.J("LeftAnkle")
        c = [Vector((sx * a.x, a.y + 0.025, z)) for z, _, _ in prof]
        rows = [G.ring(cc, p[1], p[2], 2.0, 12) for cc, p in zip(c, prof)]
        pcs.append(Piece("stocking_" + side, "L1_Spodnia", "linen", "stocking", w_foot(side), rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the waistcoat


def pep_hem(t):
    """The peplum's hem: cut away in front, long at the back in two swallow tails with a notch between them."""
    back = max(math.sin(math.radians(t)), 0.0)
    d = abs(t - 90.0)
    z = -0.30 - 0.36 * back ** 1.3
    z += 0.52 * max(0.0, 1.0 - d / 17.0) ** 0.8  # the notch
    f = min(t + 90.0, 270.0 - t)
    return z + 0.20 * max(0.0, 1.0 - (f - 38.0) / 30.0) ** 1.5


def peplum():
    C, R = 45, 6
    rows, F, cents = [], [], []
    ts = []
    for i in range(C):
        t = -90 + 38.0 + (360 - 76.0) * i / (C - 1)
        ts.append(t)
    # more columns where the notch is
    ts = [90 + (t - 90) * (0.72 + 0.28 * abs(t - 90) / 142.0) for t in ts]
    for j in range(R):
        s_ = j / (R - 1)
        row, f2 = [], []
        for i, t in enumerate(ts):
            z = lerp(pep_hem(t), 0.475, s_)
            f = math.sin(math.radians(t) * 9 + 0.6) * 0.65 + math.sin(math.radians(t) * 5.0 + 1.7) * 0.35
            amp = skirt_at(z)[3]
            q = on_vest(t, z, 0.004)
            if z < 0.5:
                q = on_skirt(t, z, 0.012 + amp * f + 0.06 * ss(0.3, -0.5, z) * max(0, math.sin(math.radians(t))))
                q.x = math.copysign(min(abs(q.x), 0.785 + 0.12 * ss(-0.25, -0.5, z)), q.x)  # clear of the hands
            row.append(q)
            f2.append(f * ss(0.45, 0.0, z))
        rows.append(row)
        F.append(f2)
    return Piece("peplum", "L2_Kamizelka", "linen", "peplum", skirt_w, rows=rows, closed=False, fold=F,
                 double={"thick": 0.022, "style": "lining", "slot": "silk", "density": 0.55}, inside=Vector((0, 0, 0)))


def w_wing(side):
    arm = w_arm(side)

    def f(p):
        k = ss(0.76, 0.67, abs(p.x)) * ss(1.60, 1.70, p.z)
        w = {b: v * (1 - k) for b, v in arm(p).items()}
        w["UpperTorso"] = w.get("UpperTorso", 0.0) + k
        return w
    return f


def waistcoat():
    pcs = []
    gaps = [2.0, 2.0, 2.0, 2.5, 7.0, 15.0, 26.0, 34.0, 40.0]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 33, -90 + g, 270 - g) for (z, a, b, cy, n), g in zip(WPROF[:9], gaps)]
    pcs.append(Piece("vest_torso", "L2_Kamizelka", "linen", "vest", torso_w, rows=rows, closed=False,
                     inside=Vector((0, 0, 1.1))))
    pcs.append(peplum())
    for side, sx in (("Left", 1.0), ("Right", -1.0)):  # the shoulder wing: a flared cap over the sleeve's head
        rows = []
        for z, r, cx in ((1.355, 0.435, 0.905), (1.40, 0.432, 0.900), (1.535, 0.402, 0.870), (1.655, 0.300, 0.81),
                         (1.745, 0.120, 0.745)):
            row = []
            for i in range(15):
                a = math.radians(-112 + 224 * i / 14)
                p = Vector((sx * (cx + math.cos(a) * r * 0.98), math.sin(a) * r, z + 0.05 * (1 - math.cos(a)) * (z < 1.5)))
                if z < 1.37:
                    p.z += 0.012 * math.sin(i * 2.6)
                row.append(p)
            rows.append(row)
        # the cap's root: under the waistcoat's shoulder and held by the torso, so a raised arm opens no hole
        rows.append([Vector((sx * (0.615 + 0.045 * math.cos(a)), 0.17 * math.sin(a), 1.705))
                     for a in [math.radians(-112 + 224 * i / 14) for i in range(15)]])
        pcs.append(Piece("wing_" + side, "L2_Kamizelka", "linen", "wing", w_wing(side), rows=rows, closed=False,
                         double={"thick": 0.02, "style": "lining", "slot": "silk", "density": 0.4},
                         inside=Vector((sx * 0.8, 0, 1.4))))
    # two rows of brass buttons
    for k, z in enumerate((0.555, 0.715, 0.875, 1.035, 1.195, 1.355)):
        for s in (-1, 1):
            t = -90 + s * (11.0 + 1.35 * k)
            p = on_vest(t, z, 0.0)
            o = (Vector((p.x * 0.4, p.y, 0))).normalized()
            pcs.append(button(p, o, 0.049, f"vbutton_{k}_{s}", "L2_Kamizelka", torso_w))
    # pocket flaps on the peplum
    for s in (-1, 1):
        t0 = -90 + s * 66
        rows = []
        for z, w in ((0.015, 10.5), (0.05, 11.5), (0.17, 11.5)):
            rows.append([on_skirt(t0 + w * q, z - (0.02 if abs(q) < 0.4 and z < 0.03 else 0), 0.075)
                         for q in (-1, -0.33, 0.33, 1)])
        pcs.append(Piece(f"flap_{s}", "L2_Kamizelka", "linen", "flap", skirt_w, rows=rows, closed=False,
                         double={"thick": 0.018, "style": "flap", "slot": "linen", "density": 0.4},
                         inside=Vector((0, 0, 0.2)), share="flap"))
        p = on_skirt(t0, 0.05, 0.08)
        pcs.append(button(p, outward(t0), 0.030, f"flap_button_{s}", "L2_Kamizelka", w_fixed(skirt_w(p))))
    pcs += back_lacing()
    return pcs


def back_lacing():
    """Real cords criss-crossing down the back over the painted placket, a little bow at the bottom."""
    pcs = []
    zs = [1.34, 1.215, 1.09, 0.965, 0.84, 0.715]
    if is_b():
        zs = [1.52, 1.39, 1.26, 1.13, 1.00, 0.87]
    w = 7.2
    for k in range(len(zs) - 1):
        for s in (-1, 1):
            path = [on_vest(90 + s * w * q, lerp(zs[k], zs[k + 1], (1 - q) / 2), 0.014 + 0.012 * (1 - abs(q)) + 0.004 * s)
                    for q in (1, 0, -1)]
            pcs.append(Piece(f"lace_{k}_{s}", "L2_Kamizelka", "leather", "lace", torso_w,
                             rows=G.tube_rows(path, 0.017, 4, closed_path=False), closed=True, uvmode="norm",
                             caps=(path[0], path[-1]), inside=path[1], share="lace"))
    for k, z in enumerate(zs):
        for s in (-1, 1):
            p = on_vest(90 + s * w, z, 0.004)
            pcs.append(button(p, Y, 0.022, f"eyelet_{k}_{s}", "L2_Kamizelka", torso_w, n=5))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the apron and the bow


def band_h(t):
    """The apron's band: low on the belly (the waistcoat's buttons stay clear), a little higher at the back."""
    return 0.455 + 0.03 * math.sin(math.radians(t))


def apron():
    pcs = []
    half, C, R = 47.0, 17, 9
    sty = "apron_l" if is_b() else "apron"
    slot = "leather" if is_b() else "linen"
    rows, F = [], []
    for j in range(R):
        s_ = j / (R - 1)
        row, f2 = [], []
        for i in range(C):
            q = 2 * i / (C - 1) - 1
            hem = -0.96 + 0.16 * max(0.0, abs(q) - 0.55) ** 2 / 0.2
            z = lerp(hem, 0.385, s_)
            f = math.sin(q * 7.0 + 0.7) * 0.7 + math.sin(q * 12.0) * 0.3
            amp = skirt_at(z)[3]
            row.append(on_skirt(-90 + q * half, z, 0.050 + amp * (1.0 + 0.7 * f)))
            f2.append(f * (1 - 0.5 * s_))
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("apron", "L3_Fartuch", slot, sty, skirt_w, rows=rows, closed=False, fold=F,
                     double={"thick": 0.018, "style": "apron_back", "slot": slot, "density": 0.35},
                     inside=Vector((0, 0, 0))))
    # the pocket with the tools of the trade: chalk, a bone folder, a tape measure hanging out
    rows = [[on_skirt(-90 + q * 25, z, 0.098 + 2 * skirt_at(z)[3]) for q in (-1, -0.5, 0, 0.5, 1)]
            for z in (-0.42, -0.24, -0.06)]
    pcs.append(Piece("pocket", "L3_Fartuch", slot, sty + "_pocket", skirt_w, rows=rows, closed=False,
                     double={"thick": 0.02, "style": "apron_back", "slot": slot, "density": 0.3}, inside=Vector((0, 0, -.2))))
    for nm, t, h, r, st, slot2, ln in (("chalk", -103, 0.09, 0.030, "chalk", "linen", 0.2),
                                       ("folder", -97, 0.15, 0.022, "bone", "bone", 0.3)):
        c = on_skirt(t, -0.18, 0.085 + 2 * skirt_at(-0.18)[3])
        d = (Z + X * (0.12 if nm == "chalk" else -0.10)).normalized()
        rows = G.lathe(c, d, [(r, 0), (r, ln), (r * 0.6, ln + 0.03)], 6)
        pcs.append(Piece(nm, "L3_Fartuch", slot2, st, skirt_w, rows=rows, closed=True, uvmode="norm",
                         caps=(None, c + d * (ln + 0.035)), inside=c + d * 0.1))
    path = []
    for q in range(8):
        u = q / 7
        t = -76 + 7 * math.sin(u * 3.0)
        z = lerp(-0.02, -0.72, u)
        path.append(on_skirt(t, z, 0.108 + 2 * skirt_at(z)[3] + 0.012 * math.sin(u * 9)))
    pcs.append(strip("tape", "L3_Fartuch", "linen", "tape", skirt_w, path, X, 0.075, 0.006, Vector((0, 0, -.3))))
    # the waistband round the waist, tied at the back
    rows = [[], [], [], []]
    for i in range(30):
        t = 90 + 360 * i / 30
        for k, (dr, dz) in enumerate(((-0.02, -0.055), (0.0, -0.060), (0.0, 0.060), (-0.02, 0.055))):
            p = waist_pt(t, dr + 0.034 - 0.045 * math.cos(math.radians(t)) ** 2, band_h(t) + dz)
            rows[k].append(p)
    pcs.append(Piece("waistband", "L3_Fartuch", "linen", "band_l", torso_w, rows=rows, closed=True,
                     inside=Vector((0, 0, 0.45))))
    if is_b():
        return pcs
    return pcs + bow()


def bow():
    """The strings tied in a big bow: two loops standing off the back, a knot and two long flaring ends."""
    pcs = []
    big = 1.12 if vnum() == 1 else 1.22
    kn = Vector((0.02, 0.575, 0.485))
    for s in (-1, 1):
        path, m = [], 11
        L = (0.58 if s > 0 else 0.60) * big
        for k in range(m):
            u = k / (m - 1)
            a = 2 * math.pi * u
            x = L * (1 - math.cos(a)) / 2
            y = 0.10 * math.sin(a) * (0.7 + 0.3 * math.sin(math.pi * u)) + 0.06 * math.sin(math.pi * u)
            z = 0.05 * math.sin(math.pi * u) - 0.30 * (x / L) ** 2 * (1.0 if s > 0 else 0.8) * L
            path.append(kn + Vector((s * x, y + 0.03 - 0.16 * (x / L) ** 2, z)))
        up = (Z + X * (s * 0.35)).normalized()
        pcs.append(strip(f"bow_loop_{s}", "L3_Fartuch", "linen", "bow", torso_w, path, up,
                         lambda u: (0.10 + 0.33 * math.sin(math.pi * u) ** 0.75) * big, 0.016, kn, 0.7, mid=True))
        path = []
        for k in range(8):
            u = k / 7
            t = 90 - s * (3 + 15 * u + (4 * math.sin(u * 5)))
            z = lerp(0.47, -0.74 if s > 0 else -0.90, u)
            q = on_skirt(t, min(z, 0.5), 0.085 + 2 * skirt_at(z)[3] + 0.03 * math.sin(u * 7 + s) + 0.05 * u)
            q.z = z
            path.append(q)
        def across(k, s=s):  # the end turns by 18 degrees on its way down: never a paper edge from the side
            a = math.radians(18.0) * ss(0.15, 0.9, k / 7)
            return (X * math.cos(a) - Y * (s * math.sin(a)) + Z * (0.12 * s)).normalized()
        pcs.append(strip(f"bow_end_{s}", "L3_Fartuch", "linen", "bow_end", skirt_like, path,
                         across, lambda u: 0.11 + 0.17 * u, 0.040,
                         Vector((0, 0, -0.1)), 0.6, mid=True))
    v, f = G.rounded_box(kn + Vector((0, 0.05, 0)), (0.17, 0.16, 0.19), 0.055, None, 2)
    pcs.append(Piece("bow_knot", "L3_Fartuch", "linen", "bow_knot", torso_w, verts=v, faces=f, inside=kn))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 belt, shears, purse, bolts


def belt_z(t):
    return 0.262 + 0.06 * math.cos(math.radians(t) - 0.5)


def belt():
    pcs = []
    C = 30
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        for k, (dr, dz) in enumerate(((-0.03, -0.055), (0.0, -0.060), (0.0, 0.060), (-0.03, 0.055))):
            rows[k].append(waist_pt(t, dr + 0.072 - 0.03 * math.cos(math.radians(t)) ** 2, belt_z(t) + dz))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.4))))
    t = -76.0
    c = waist_pt(t, 0.087, belt_z(t))
    v, f = G.prism([(-0.095, -0.085), (0.095, -0.085), (0.095, 0.085), (-0.095, 0.085)], 0.026, c, G.mat_look(outward(t)),
                   dome=0.008)
    pcs.append(Piece("buckle", "L4_Pas", "metal", "buckle", torso_w, verts=v, faces=f, inside=c))
    path = [waist_pt(a, 0.095, belt_z(a) - 0.035 * k * k * 0.5) for k, a in enumerate((-90.0, -99.0, -107.0, -113.0))]
    pcs.append(strip("belt_tongue", "L4_Pas", "leather", "belt", torso_w, path, Z, 0.10, 0.01, Vector((0, 0, 0.4))))
    return pcs


def shears_set():
    """Big tailor's shears in a leather holster on the left back hip, the brass rings standing out over the belt."""
    pcs = []
    t = 44.0
    o = outward(t)
    sd = Z.cross(o).normalized()
    top = waist_pt(t, 0.13, belt_z(t) - 0.02)
    d = (-Z + o * 0.24 + sd * 0.10).normalized()  # down, away from the leg
    wt = w_fixed(torso_w(top))
    n = (o - d * o.dot(d)).normalized()
    s = d.cross(n).normalized()
    pr = [(0.0, 0.125, 0.052), (0.16, 0.115, 0.050), (0.42, 0.075, 0.040), (0.60, 0.040, 0.030)]
    rows = [[top + d * q + s * (math.cos(a) * w) + n * (math.sin(a) * h) for a in [2 * math.pi * i / 10 for i in range(10)]]
            for q, w, h in pr]
    pcs.append(Piece("holster", "L4_Pas", "leather", "holster", wt, rows=rows[::-1], closed=True,
                     caps=(top + d * 0.63, None), inside=top + d * 0.3))
    for e in (-1, 1):  # blade shank and ring
        a = top + d * 0.05 + s * (e * 0.03) + n * 0.008 * e
        b = top - d * 0.20 + s * (e * 0.075) + n * 0.008 * e
        pcs.append(Piece(f"shear_shank_{e}", "L4_Pas", "metal", "steel", wt,
                         rows=G.tube_rows([a, (a + b) / 2, b], 0.024, 5, closed_path=False), closed=True, uvmode="norm",
                         inside=(a + b) / 2, share="shank"))
        c = top - d * 0.32 + s * (e * 0.125) + n * 0.008 * e
        ring = [c + s * (math.cos(2 * math.pi * q / 10) * 0.095) - d * (math.sin(2 * math.pi * q / 10) * 0.130)
                for q in range(10)]
        pcs.append(Piece(f"shear_ring_{e}", "L4_Pas", "metal", "brass_plain", wt, rows=G.tube_rows(ring, 0.028, 5),
                         closed=True, uvmode="norm", inside=c, share="ring"))
    path = [top + n * 0.055 - s * 0.10 + d * 0.06, top + n * 0.075 + d * 0.06, top + n * 0.055 + s * 0.10 + d * 0.06]
    pcs.append(strip("holster_strap", "L4_Pas", "leather", "belt", wt, path, d, 0.05, 0.01, top))
    p = path[1] + n * 0.004
    pcs.append(button(p, n, 0.026, "holster_stud", "L4_Pas", wt))
    # the loop over the belt
    path = [top + n * 0.05 + d * 0.03 + s * 0.07, waist_pt(t + 5, 0.10, belt_z(t) + 0.02), waist_pt(t + 5, 0.045, belt_z(t) + 0.09)]
    pcs.append(strip("holster_loop", "L4_Pas", "leather", "belt", wt, path, s, 0.07, 0.01, Vector((0, 0, 0.4))))
    return pcs


def purse():
    """A drawstring purse of the beret's cloth on the right hip, a brass toggle and a tassel."""
    t = -141.0
    o = outward(t)
    c = waist_pt(t, 0.23, belt_z(t) - 0.29)
    wt = w_fixed(skirt_like(c + Z * 0.1))
    prof = [(0.05, -0.155), (0.120, -0.125), (0.158, -0.05), (0.150, 0.03), (0.095, 0.11), (0.056, 0.145),
            (0.085, 0.185), (0.105, 0.215)]
    rows = G.lathe(c, Z, prof, 12)
    cc = [c + Z * p[1] for p in prof]
    rows, F = fold_rows(rows, cc, [0, 0.004, 0.006, 0.008, 0.010, 0.006, 0.012, 0.016], 6)
    pcs = [Piece("purse", "L4_Pas", "linen", "purse", wt, rows=rows, closed=True, fold=F, caps=(c - Z * 0.165, None),
                 inside=c)]
    ring = [c + Z * 0.145 + (X * math.cos(a) + Y * math.sin(a)) * 0.066 for a in [2 * math.pi * q / 10 for q in range(10)]]
    pcs.append(Piece("purse_cord", "L4_Pas", "leather", "cord", wt, rows=G.tube_rows(ring, 0.017, 4), closed=True,
                     uvmode="norm", inside=c + Z * 0.145))
    path = [c + Z * 0.145 + o * 0.07, c + Z * 0.05 + o * 0.165, c - Z * 0.06 + o * 0.175]
    pcs.append(Piece("purse_string", "L4_Pas", "leather", "cord", wt, rows=G.tube_rows(path, 0.012, 4, closed_path=False),
                     closed=True, uvmode="norm", inside=path[1], share="string"))
    rows = G.lathe(path[-1], -Z, [(0.018, 0.0), (0.030, 0.03), (0.024, 0.05), (0.046, 0.15)], 7)
    pcs.append(Piece("purse_tassel", "L4_Pas", "linen", "cord", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(path[-1], path[-1] - Z * 0.15), inside=path[-1] - Z * 0.08, share="tassel"))
    for s in (-1, 1):
        a = c + Z * 0.15 + Z.cross(o) * (0.055 * s)
        b = waist_pt(t + s * 5, 0.09, belt_z(t) + 0.03)
        pcs.append(Piece(f"purse_hang_{s}", "L4_Pas", "leather", "cord", wt,
                         rows=G.tube_rows([a, (a + b) / 2 + o * 0.02, b], 0.013, 4, closed_path=False), closed=True,
                         uvmode="norm", inside=(a + b) / 2, share="string"))
    return pcs


def bolts():
    """v1b: two bolts of cloth strapped across the small of the back, their rolled ends past the hips."""
    pcs = []
    wt = w_fixed({"LowerTorso": 1.0})
    for k, (z, y, r, L, tilt, st) in enumerate(((0.10, 0.80, 0.165, 0.80, 0.10, "bolt_a"),
                                                (0.36, 0.73, 0.115, 0.70, 0.10, "bolt_b"))):
        c = Vector((0.0, y, z))
        d = (X + Z * tilt).normalized()
        prof = [(r * 0.96, -L), (r, -L + 0.02), (r, 0), (r, L - 0.02), (r * 0.96, L)]
        rows = G.lathe(c, d, prof, 14)
        pcs.append(Piece(f"bolt_{k}", "L4_Pas", "linen", st, wt, rows=rows, closed=True, inside=c))
        for s in (-1, 1):
            e = c + d * (s * (L - 0.004))
            rows = G.lathe(e, d * s, [(r * 0.95, 0.0), (r * 0.5, -0.02)], 14)
            pcs.append(Piece(f"bolt_end_{k}_{s}", "L4_Pas", "linen", st + "_end", wt, rows=rows, closed=True,
                             uvmode="norm", caps=(None, e - d * s * 0.025), inside=c, share=f"bend{k}"))
    for x in (-0.38, 0.38):
        path = []
        for a in range(-150, 151, 25):
            aa = math.radians(a)
            path.append(Vector((x, 0.775 + 0.215 * math.cos(aa), 0.20 + x * 0.10 + 0.325 * math.sin(aa))))
        pcs.append(strip(f"bolt_strap_{'a' if x < 0 else 'b'}", "L4_Pas", "leather", "belt", wt, path, X, 0.075, 0.012,
                         Vector((x, 0.775, 0.2)), share="bstrap"))
    # the half belt over the lacing's lower end with two brass buttons
    rows = [[on_vest(90 + q * 34, z + 0.02 * abs(q), 0.03) for q in (-1, -0.6, -0.2, 0.2, 0.6, 1)] for z in (0.70, 0.84)]
    pcs.append(Piece("half_belt", "L4_Pas", "linen", "flap", torso_w, rows=rows, closed=False,
                     double={"thick": 0.02, "style": "flap", "slot": "linen", "density": 0.3}, inside=Vector((0, 0, 0.8))))
    for s in (-1, 1):
        p = on_vest(90 + s * 27, 0.785, 0.034)
        pcs.append(button(p, (Y + X * 0.3 * -s * -1).normalized(), 0.045, f"half_belt_button_{s}", "L4_Pas", torso_w))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 kerchief, chain, wrists


def kerchief():
    """A printed kerchief: a rolled collar round the neck, a triangle down the back, knotted in front."""
    pcs = []
    C, R = 33, 6
    drop = 0.44 if not is_b() else 0.20
    rows = []
    for j in range(R):
        s_ = j / (R - 1)
        row = []
        for i in range(C):
            t = -90 + 16 + (360 - 32) * i / (C - 1)
            tri = max(0.0, 1 - abs(t - 90) / 62.0)
            hem = 1.735 - drop * (tri ** 1.15) - 0.10 * max(0.0, -math.sin(math.radians(t))) ** 2
            row.append(on_vest(t, lerp(hem, 1.92, s_), 0.040 + 0.02 * s_ + 0.012 * math.sin(i * 1.3) * (1 - s_)))
        rows.append(row)
    pcs.append(Piece("kerchief", "L5_Ozdoby", "linen", "kerchief", "UpperTorso", rows=rows, closed=False,
                     double={"thick": 0.02, "style": "kerchief_back", "slot": "linen", "rim_only": True},
                     inside=Vector((0, 0, 1.6))))
    rnd = random.Random(4)
    path = []
    for q in range(22):
        a = math.radians(90 + 360 * q / 22)
        path.append(Vector((math.cos(a) * 0.485, 0.02 + math.sin(a) * 0.405, 1.905 - 0.05 * max(0, -math.sin(a)) +
                            rnd.uniform(-0.01, 0.01))))
    rows = G.tube_rows(path, 0.075, 7)
    pcs.append(Piece("kerchief_roll", "L5_Ozdoby", "linen", "kerchief_roll", "UpperTorso", rows=rows, closed=True,
                     uvmode="norm", inside=None))
    k = Vector((0.03, -0.455, 1.80))
    v, f = G.rounded_box(k, (0.15, 0.11, 0.13), 0.04, None, 1)
    pcs.append(Piece("kerchief_knot", "L5_Ozdoby", "linen", "kerchief_tail", "UpperTorso", verts=v, faces=f, inside=k))
    for s, L in ((-1, 0.27), (1, 0.33)):
        path = []
        for q in range(4):
            u = q / 3
            z = 1.78 - L * u
            path.append(Vector((0.03 + s * (0.03 + 0.10 * u), on_vest(-90, z).y - 0.045 - 0.02 * math.sin(3 * u), z)))
        pcs.append(strip(f"kerchief_tail_{s}", "L5_Ozdoby", "linen", "kerchief_tail", "UpperTorso", path,
                         (X + Z * 0.3 * s).normalized(), lambda u: 0.06 + 0.13 * u, 0.012, Vector((0, 0, 1.6)), 0.4))
    return pcs


def guild_chain():
    pcs = []
    c = on_vest(-90, 1.12, 0.055)
    a, b = on_vest(-90 - 58, 1.60, 0.02), on_vest(-90 + 58, 1.60, 0.02)
    for nm, p in (("l", a), ("r", b)):
        # real links: flat ovals and links seen on edge by turns, each over the end of the last
        n = 8
        for q in range(n):
            u = (q + 0.5) / n
            z = lerp(p.z, c.z + 0.10, u ** 0.8)
            t = lerp(-142 if nm == "l" else -38, -90, u)
            m = on_vest(t, z, 0.036)
            u2 = u + 0.03
            tg = (on_vest(lerp(-142 if nm == "l" else -38, -90, u2), lerp(p.z, c.z + 0.10, u2 ** 0.8), 0.036) - m)
            o = Vector((m.x * 0.5, m.y, 0)).normalized()
            tg = (tg - o * tg.dot(o)).normalized()
            rot = Matrix((tg, -o, tg.cross(-o))).transposed()
            hl, hw = (0.082, 0.056) if q % 2 == 0 else (0.070, 0.024)
            v, f = G.prism([(hl * math.cos(math.pi * i / 3), hw * math.sin(math.pi * i / 3) * 1.15) for i in range(6)],
                           0.022 if q % 2 == 0 else 0.040, m, rot)
            pcs.append(Piece(f"chain_{nm}_{q}", "L5_Ozdoby", "metal", "link" if q % 2 == 0 else "brass_plain", torso_w,
                             verts=v, faces=f, inside=m, share="link_" + "ab"[q % 2]))
    out = [(0.145 * math.cos(2 * math.pi * q / 14), 0.145 * math.sin(2 * math.pi * q / 14)) for q in range(14)]
    v, f = G.prism(out, 0.026, c, G.mat_look(-Y), dome=0.0)
    pcs.append(Piece("medallion", "L5_Ozdoby", "metal", "guild", torso_w, verts=v, faces=f, inside=c))
    return pcs


def wrists(body):
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cc = Vector((sx * 0.96, -0.01, 0.14 if side == "Left" else 0.10))
        h = 0.085 if side == "Left" else 0.05
        rows = [G.ring(cc + Z * dz, a, b, 2.3, 14) for dz, a, b in
                ((-h, 0.186, 0.226), (-h + 0.008, 0.200, 0.240), (h - 0.008, 0.204, 0.244), (h, 0.188, 0.228))]
        fr = K.pose_frames(body, (side + "LowerArm", side + "Hand"))
        K.push_out_body(rows, fr, w_fixed({side + "LowerArm": 1.0}),
                        lambda q, cc=cc: Vector((q.x - cc.x, q.y - cc.y, 0)).normalized(), reach=0.06, tol=0.01)
        pcs.append(Piece("wrist_" + side, "L5_Ozdoby", "leather" if side == "Left" else "linen",
                         "wristband" if side == "Left" else "tape_wound", side + "LowerArm", rows=rows, closed=True,
                         inside=cc))
        if side == "Left":  # the pincushion: a stuffed dome with brass-headed pins
            o = Vector((0.92, 0.38, 0.10)).normalized()
            c = cc + Vector((o.x * 0.195, o.y * 0.225, 0))
            rows = G.lathe(c, o, [(0.105, 0.0), (0.112, 0.03), (0.090, 0.075), (0.045, 0.10)], 10)
            pcs.append(Piece("pincushion", "L5_Ozdoby", "linen", "pincushion", side + "LowerArm", rows=rows, closed=True,
                             uvmode="norm", caps=(None, c + o * 0.108), inside=c))
            u, v = G.frame(o)
            for k, (a, r) in enumerate(((20, .05), (140, .06), (235, .035), (300, .07))):
                p = c + (u * math.cos(math.radians(a)) + v * math.sin(math.radians(a))) * r + o * 0.085
                e = p + (o + u * 0.3 * math.cos(a)).normalized() * 0.055
                pcs.append(button(e, o, 0.014, f"pin_{k}", "L5_Ozdoby", side + "LowerArm", n=4))
                pcs.append(Piece(f"pin_s_{k}", "L5_Ozdoby", "metal", "steel", side + "LowerArm",
                                 rows=G.tube_rows([p, e], 0.004, 3, closed_path=False), closed=True, uvmode="norm",
                                 inside=(p + e) / 2, share="shank"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 shoes


def shoes():
    pcs = []
    g = cialo_b.GROUND
    a = cialo_b.J("LeftAnkle")
    base = [p for p in U.boots() if p.name.startswith("boot_") and "shaft" not in p.name and "cuff" not in p.name]
    for p in base:
        p.layer, p.style = "L6_Buty", "shoe"
        pcs.append(p)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        prof = [(g + 0.26, 0.268, 0.280), (a.z + 0.12, 0.286, 0.296), (a.z + 0.15, 0.306, 0.314),
                (a.z + 0.20, 0.330, 0.338), (a.z + 0.235, 0.328, 0.336), (a.z + 0.24, 0.30, 0.306)]
        rows = [G.ring(sc + Z * z, hx, hy, 2.0, 14) for z, hx, hy in prof]
        for r_ in rows[2:]:
            for q in r_:
                q.z += 0.05 * ((q.y - sc.y) / 0.33) ** 2
        pcs.append(Piece("shoe_top_" + side, "L6_Buty", "leather", "shoe_top", w_foot(side), rows=rows, closed=True,
                         inside=sc + Z * a.z))
        # the strap over the instep with a big brass buckle
        path = []
        for q in range(9):
            u = -1 + 2 * q / 8
            path.append(Vector((sc.x + sx * 0.01 + u * 0.297, a.y - 0.245 + 0.10 * u * u,
                                g + 0.10 + 0.255 * (1 - abs(u) ** 2.6))))
        nd = Vector((0, -0.75, 0.66))
        pcs.append(strip("shoe_strap_" + side, "L6_Buty", "leather", "belt", side + "Foot", [p + nd * 0.055 for p in path],
                         Vector((0, 0.66, 0.75)), 0.10, 0.012, Vector((sc.x, a.y + 0.05, g + 0.1)), share="sstrap"))
        c = path[4] + nd * 0.075
        v, f = G.prism([(-0.095, -0.08), (0.095, -0.08), (0.095, 0.08), (-0.095, 0.08)], 0.024, c, G.mat_look(nd), dome=0.008)
        pcs.append(Piece("shoe_buckle_" + side, "L6_Buty", "metal", "buckle", side + "Foot", verts=v, faces=f, inside=c,
                         share="sbuckle"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 the beret


def head_r(hb, t, z):
    d = Vector((math.cos(math.radians(t)), math.sin(math.radians(t)), 0))
    o = Vector((0, 0, z))
    h = hb.ray_cast(o, d, 3.0)
    return (h[0] - o).length if h[0] is not None else 0.55


def band_z(t):
    """The beret's band: low over the left ear and the nape, high over the right brow."""
    ct, st = math.cos(math.radians(t)), math.sin(math.radians(t))
    k = 1.0 if vnum() == 1 else 1.5
    return 2.745 - 0.085 * k * ct - 0.10 * st


def beret(hb):
    pcs = []
    L = "L7_Beret"
    C = 32
    ts = [90 + 360 * i / C for i in range(C)]
    big = 1.0 if vnum() == 1 else 1.06
    cen, rx, ry = Vector((0.23, 0.13, 0)), 1.00 * big, 0.95 * big
    fa, fb = 0.52, 1.35
    if vnum() >= 2:  # tight over the right brow, all the fullness hanging on the left
        cen, rx, ry, fa, fb = Vector((0.30, 0.15, 0)), 0.99, 0.97, 0.56, 1.10
    b0, b1 = [], []
    for t in ts:
        z = band_z(t)
        r = max(head_r(hb, t, z), head_r(hb, t, z + 0.08))
        d = outward(t)
        b0.append(d * (r + 0.035) + Z * z)
        b1.append(d * (r + 0.055) + Z * (z + 0.125))

    def droop(p):
        """The empty side falls over the left ear and a little down the back."""
        p.z -= fa * max(0.0, p.x - 0.42) ** fb + 0.20 * max(0.0, p.y - 0.55) ** 1.3
        return p
    rnd = random.Random(12)
    rim = []
    for i, t in enumerate(ts):
        x, y = G.se(math.radians(t), rx, ry, 2.1)
        lump = 1 + 0.030 * math.sin(math.radians(t) * 3 + 0.8) + 0.020 * math.sin(math.radians(t) * 7) + rnd.uniform(-.01, .01)
        rim.append(Vector((cen.x + x * lump, cen.y + y * lump, 0)))
        if vnum() >= 2 and rim[-1].x > 1.02:  # blunt: the hanging end is a round bag
            rim[-1].x = 1.02 + 0.6 * (rim[-1].x - 1.02)
    rows = [b0, b1]
    for f, dz in ((0.35, 0.05), (0.78, 0.075), (0.96, 0.125)):  # the underside out to the rim
        row = []
        for i, t in enumerate(ts):
            q = b1[i].lerp(Vector((rim[i].x, rim[i].y, band_z(t) + 0.125)), f - (0.10 * ss(0.5, 1.1, rim[i].x) if f == 0.96 else 0.0))
            q.z += dz + 0.02 * math.sin(i * math.pi / 2) * (f < 0.5)
            q.z -= {0.35: 0.02, 0.78: 0.10, 0.96: 0.08}[f] * ss(0.35, 1.0, q.x)  # a full, round bag, not a brim
            row.append(droop(q))
        rows.append(row)
    H, pw = (0.36, 2.6) if vnum() == 1 else (0.38, 3.8)
    FF = [[0.0] * C for _ in rows]
    for f in (1.0, 0.95, 0.82, 0.64, 0.44, 0.22):
        row, fr2 = [], []
        for i, t in enumerate(ts):
            q = Vector((cen.x, cen.y, 0)).lerp(rim[i], f - (0.08 * ss(0.5, 1.1, rim[i].x) if f == 0.95 else 0.0))
            zb = band_z(t) * f + 2.76 * (1 - f)
            q.z = zb + 0.125 + 0.21 + H * (1 - f ** pw)
            fv = 0.0
            if vnum() >= 2:  # drapery: folds fanning out of the brooch over the crown, the bag full on the left
                th = math.atan2(q.y + 0.62, q.x + 0.35)
                dist = math.hypot(q.y + 0.62, q.x + 0.35)
                fv = 0.22 * math.sin(th * 5.0 + 0.4)
                for t0, wd in ((0.72, 0.13), (0.22, 0.11)):  # two soft folds towards the hanging side
                    fv -= math.exp(-((th - t0) / wd) ** 2) * ss(0.35, 0.8, dist)
                q.z += 0.085 * fv * (1 - ss(0.90, 1.0, f) * 0.8) + 0.13 * ss(0.4, 1.0, q.x) * math.sin(math.pi * min(1.0, f)) ** 0.5
            fr2.append(fv)
            a = math.radians(t)
            q.z -= 0.06 * ss(0.85, 1.25, q.x) * ss(0.90, 1.0, f)  # the bag hangs, its end round
            q.z += 0.045 * math.sin(a * 5 + 0.4) * f * (1 - f) * 4 * 0.5  # soft lumps of the empty crown
            q.z -= 0.07 * math.exp(-((q.x - 0.62) / 0.16) ** 2)  # the crease where it folds over
            row.append(droop(q))
        rows.append(row)
        FF.append(fr2)
    K.push_out_head(rows[2:], hb, 0.035)
    rows_b = [list(q) for q in rows]
    apex = Vector((cen.x, cen.y, 2.76 + 0.125 + 0.21 + H - 0.01))
    pcs.append(Piece("beret", L, "linen", "beret", "Head", rows=rows, closed=True, caps=(None, apex), fold=FF,
                     inside=Vector((0.1, 0.05, 2.95))))
    # the stalk in the middle
    d = Vector((0.25, 0.1, 1)).normalized()
    rs = G.lathe(apex - Z * 0.01, d, [(0.036, 0.0), (0.026, 0.03), (0.032, 0.07)], 6)
    pcs.append(Piece("beret_stalk", L, "linen", "piping", "Head", rows=rs, closed=True, uvmode="norm",
                     caps=(None, apex + d * 0.072), inside=apex))
    # the crespine under it: a net of gold cord over dark cloth, full at the nape (the game hides the hair)
    CC = 23
    rows = []
    for s_, puff in ((0.0, 0.0), (0.07, 0.065), (0.22, 0.12), (0.48, 0.095), (0.75, 0.03), (1.0, 0.0)):
        row = []
        for i in range(CC):
            # the front edge sweeps back in a round corner under the ear
            cut = 74 + 52 * (1 - math.sqrt(max(0.0, 1 - (1 - min(1.0, s_ / 0.9)) ** 2)))
            t = -90 + cut + (360 - 2 * cut) * i / (CC - 1)
            back = max(0.0, math.sin(math.radians(t)))
            z = lerp(2.22 - 0.12 * back, band_z(t) + 0.10, s_)
            r = head_r(hb, t, max(z, 2.24)) + 0.024 + puff * back ** 1.5 + 0.006 * math.sin(i * 2.4) * (0 < s_ < 0.8)
            row.append(outward(t) * r + Z * z)
        rows.append(row)
    pcs.append(Piece("coif", L, "linen", "coif", "Head", rows=rows, closed=False,
                     double={"thick": 0.02, "style": "coif", "slot": "linen", "rim_only": True}, inside=Vector((0, 0, 2.5))))
    # the guild brooch on the band over the right brow
    t = -128.0 if vnum() == 1 else -112.0
    zc = band_z(t) + (0.12 if vnum() == 1 else 0.075)
    o = (outward(t) + Z * 0.12).normalized()
    c = outward(t) * (head_r(hb, t, zc) + (0.10 if vnum() == 1 else 0.145)) + Z * zc
    R = 0.135 if not is_b() else 0.17
    out = [(R * math.cos(2 * math.pi * q / 14), R * math.sin(2 * math.pi * q / 14)) for q in range(14)]
    v, f = G.prism(out, 0.04, c, G.mat_look(o), dome=0.0)
    pcs.append(Piece("brooch", L, "metal", "guild", "Head", verts=v, faces=f, inside=c))
    # the plumes grow out of the crown's right side, from a cockade with a brass ferrule: seen from behind as well
    p, q = rows_b[7][9], rows_b[8][9]
    e = rows_b[7][10] - rows_b[7][8]
    n = e.cross(q - p).normalized()
    n = n if n.z > 0 else -n
    n = (n + Vector((-0.25, 0.1, 0.1))).normalized()
    rs = G.lathe(p - n * 0.01, n, [(0.150, 0.0), (0.125, 0.045), (0.05, 0.05)], 8)
    pcs.append(Piece("cockade", L, "linen", "cockade", "Head", rows=rs, closed=True, uvmode="norm", inside=p))
    rs = G.lathe(p + n * 0.03, n, [(0.060, 0.0), (0.042, 0.10), (0.052, 0.13)], 6)
    pcs.append(Piece("ferrule", L, "metal", "brass_plain", "Head", rows=rs, closed=True, uvmode="norm",
                     caps=(None, p + n * 0.14), inside=p + n * 0.05))
    pcs += plume(p + n * 0.13, n, L)
    return pcs


def plume(c, o, L):
    """Barred feathers from behind the brooch, sweeping back over the right rim and up past the outline."""
    pcs = []
    specs = [((-0.62, 0.20, 0.95), (-0.98, 1.12, 0.38), 0.23, 0)]
    if is_b():
        specs = [((-0.50, 0.10, 0.70), (-0.80, 0.75, 0.35), 0.16, 0)]
    else:
        specs.append(((-0.66, 0.05, 0.62), (-1.10, 0.62, 0.12), 0.15, 1))
    if vnum() >= 2:
        specs = [((-0.26, 0.26, 0.60), (-0.92, 0.84, 0.24), 0.225, 0), ((-0.38, 0.04, 0.36), (-0.88, 0.34, -0.06), 0.16, 1)]
    for p1, p2, wd, k in specs:
        p0 = c - o * 0.03
        a, b = p0 + Vector(p1), p0 + Vector(p2)
        m = 13
        path = [p0 * (1 - u) ** 2 + a * 2 * u * (1 - u) + b * u * u for u in [q / (m - 1) for q in range(m)]]
        face = Vector((-0.10, 0.75, 0.66)).normalized()
        rows = [[], [], []]
        for q in range(m):
            u = q / (m - 1)
            tg = (path[min(q + 1, m - 1)] - path[max(q - 1, 0)]).normalized()
            sd = tg.cross(face).normalized()
            nn = sd.cross(tg).normalized()
            w = wd * ss(-0.04, 0.30, u) ** 0.8 * (1 - 0.55 * max(0, (u - 0.80) / 0.2) ** 2) + 0.012
            jag = 1 - 0.16 * (q % 3 == 2)
            back = tg * (0.0 if u < 0.95 else -0.05)
            rows[0].append(path[q] - sd * w * 0.85 * jag - nn * 0.03 * w / wd + back)
            rows[1].append(path[q])
            rows[2].append(path[q] + sd * w * 1.1 * (1 - 0.13 * (q % 4 == 1)) - nn * 0.03 * w / wd + back)
        # rows run along the feather so that V is the length
        rws = [[rows[j][q] for j in range(3)] for q in range(m)]
        pcs.append(Piece(f"plume_{k}", L, "linen", "plume", "Head", rows=rws, closed=False,
                         double={"thick": 0.012, "style": "plume", "slot": "linen", "density": 0.8},
                         inside=c - face * 2))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    p = pal()
    M, MD, ML, H, HD, HL = (p[k] for k in ("m", "md", "ml", "h", "hd", "hl"))
    cap = lay_highlight_cap(0.90)
    lin = dict(col=LINEN, weave=0.018, slub=0.06, mottle=0.06, relief=0.4, ridge=0.4)
    cloth = dict(col=M, weave=0.03, slub=0.03, mottle=0.08, relief=0.5, ridge=0.5)
    pipe = [lay_band("edges", 0.045, MD, OCHRE, motif="dots", motif_col=OCHRE, spacing=0.06, motif_size=0.3, lines=1),
            lay_band("edges", 0.016, OCHRE, OCHRE, motif="dots", motif_col=OCHRE, lines=0, spacing=1)]
    st = {}
    st["shirt"] = dict(lin, density=0.35, layers=[lay_linen_folds(0.2, 0.08), cap])
    st["sleeve"] = dict(lin, fold_amount=0.34, layers=[
        lay_linen_folds(0.13, 0.10), lay_creases(16, 0.55, 21, 0.16), lay_sewn_seams((0.0,), 0.82, 1.05),
        lay_ash_dust(0.10, 8, 0.15, LINEN_D), cap])
    st["sleeve_roll"] = dict(lin, fold_amount=0.0, density=0.8, layers=[
        lay_linen_folds(0.09, 0.12), lay_ring(0.50, 0.018, LINEN_D, -0.4), lay_ring(0.72, 0.014, LINEN_D, -0.3), cap])
    st["breeches"] = dict(col=BREECH, weave=0.05, weave_period=0.03, diag=True, slub=0.0, mottle=0.08, fold_amount=0.34,
                          layers=[lay_linen_folds(0.16, 0.10), lay_vstripes("#5B5052", 0.14, 0.018, 0.55),
                                  lay_sewn_seams((0.0,), 0.75, 1.12), lay_ring(0.10, 0.02, OCHRE_D, 0.4),
                                  lay_hem_wear(0.5, 0.10, 29)])
    st["stocking"] = dict(col="#B7A98B", weave=0.10, weave_period=0.024, slub=0.03, mottle=0.08, layers=[
        lay_vstripes("#8F8266", 0.045, 0.012, 0.6), lay_creases(7, 0.6, 31, 0.14),
        lay_band("top", 0.05, H, HD, motif="dots", motif_col=HL, spacing=0.06, offset=0.06),
        lay_ash_dust(0.22, 33, 0.4, "#6F634E"), cap])
    dam = lay_damask(ML)
    st["vest"] = dict(cloth, layers=[
        dam, lay_linen_folds(0.34, 0.06), lay_ash_dust(0.09, 11, 0.2, ML), lay_sewn_seams((-0.48, 0.48), 0.72, 1.15),
        lay_sewn_seams((-0.17, 0.17), 0.80, 1.12), lay_side_fold((-0.48, 0.48), top_frac=0.24),
        lay_creases(9, 0.35, 35, 0.14), lay_placket(0.085, MD, OCHRE)] + pipe + [lay_band_shadows([], edges=0.05), cap])
    st["peplum"] = dict(cloth, fold_amount=0.40, layers=[
        dam, lay_linen_folds(0.3, 0.07), lay_ash_dust(0.10, 13, 0.3, ML), lay_sewn_seams((-0.52, 0.52), 0.72, 1.15),
        lay_creases(16, 0.5, 39, 0.18),
        lay_band("bottom", 0.070, MD, OCHRE, motif="diamonds", motif_col=OCHRE, spacing=0.12, offset=0.02, motif_size=0.34),
        lay_band("bottom", 0.022, OCHRE, OCHRE, motif="dots", motif_col=OCHRE, lines=0, spacing=1),
        lay_hem_wear(0.35, 0.10, 43)] + pipe + [lay_band_shadows([(0.0, 0.09)], edges=0.05), cap])
    st["lining"] = dict(col=OCHRE_D, weave=0.03, slub=0.04, mottle=0.08, fold_amount=0.2, edge_light=0.0,
                        layers=[lay_linen_folds(0.2, 0.06)])
    st["wing"] = dict(cloth, density=1.1, layers=[
        lay_vstripes(OCHRE, 0.115, 0.036, 0.95), lay_vstripes(MD, 0.115, 0.012, 0.8),
        lay_band("bottom", 0.05, MD, OCHRE, motif="dots", motif_col=OCHRE, spacing=0.06, lines=2),
        lay_band("top", 0.06, M, OCHRE, motif="dots", motif_col=ML, spacing=0.1, lines=1), lay_ash_dust(0.1, 14, 0.2, ML),
        cap])
    st["flap"] = dict(cloth, layers=[dam, lay_band("bottom", 0.03, OCHRE, OCHRE_D, motif="dots", motif_col=OCHRE_D, lines=0),
                                     lay_band("edges", 0.022, OCHRE, OCHRE_D, motif="dots", motif_col=OCHRE_D, lines=0)])
    ap = [lay_linen_folds(0.24, 0.09), lay_creases(10, 0.4, 51, 0.15),
          lay_stripes(M, (0.10, 0.16, 0.19, 0.22, 0.28), 0.022, 0.85), lay_stripes(RED, (0.13, 0.25), 0.012, 0.8),
          lay_ash_dust(0.16, 53, 0.4, "#4E463B"), lay_patch(0.42, 0.55, 0.17, 0.15, "#9C8F73", 41, 9.0, RED),
          lay_band("edges", 0.030, APRON_D, APRON_L, motif="dots", motif_col=APRON_L, spacing=0.05, lines=1),
          lay_hem_wear(0.5, 0.14, 55), cap]
    st["apron"] = dict(lin, col=APRON, fold_amount=0.30, density=1.0, layers=ap)
    st["apron_pocket"] = dict(lin, col=APRON, layers=[
        lay_vstripes(M, 0.10, 0.02, 0.8), lay_ash_dust(0.14, 57, 0.4, "#4E463B"),
        lay_band("top", 0.05, M, APRON_L, motif="dots", motif_col=APRON_L, spacing=0.06),
        lay_band("edges", 0.02, APRON_D, APRON_D, lines=0, motif="dots", motif_col=APRON_D), cap])
    st["apron_l"] = dict(kind="leather", col=LEATHER_L, layers=[
        lay_scuffs(0.22, 61), lay_creases(9, 0.4, 51, 0.18),
        lay_band("edges", 0.03, LEATHER_L, LINEN_D, motif="dots", motif_col=LINEN_D, spacing=0.05, lines=1),
        lay_band("bottom", 0.05, LEATHER, OCHRE, motif="dots", motif_col=OCHRE, spacing=0.07, lines=2)])
    st["apron_l_pocket"] = dict(kind="leather", col=LEATHER, layers=[
        lay_scuffs(0.2, 63), lay_band("top", 0.05, LEATHER_D, OCHRE, motif="dots", motif_col=OCHRE, spacing=0.06)])
    st["apron_back"] = dict(col=APRON_D if not is_b() else LEATHER, weave=0.04, slub=0.05, mottle=0.08, edge_light=0.0)
    st["band_l"] = dict(lin, col=APRON, layers=[lay_ring(0.25, 0.012, APRON_L, 0.2), lay_ring(0.75, 0.012, APRON_L, 0.2),
                                     lay_linen_folds(0.12, 0.10), cap])
    st["bow"] = dict(lin, density=1.0, layers=[lay_pinch(), lay_linen_folds(0.16, 0.08),
                                               lay_stripes(M, (0.045, 0.085), 0.016, 0.8), cap])
    st["bow_end"] = dict(lin, layers=[lay_linen_folds(0.3, 0.06), lay_wide_stripes(M, RED), lay_ash_dust(0.1, 5, 0.3, "#8C7A5E"),
                                      cap])
    st["bow_knot"] = dict(lin, layers=[lay_vstripes(LINEN_D, 0.06, 0.012, 0.8), cap])
    st["belt"] = dict(kind="leather", col=LEATHER_L, layers=[
        lay_scuffs(0.14, 69), lay_ring(0.26, 0.010, LINEN_D, 0.3), lay_ring(0.74, 0.010, LINEN_D, 0.3)])
    st["holster"] = dict(kind="leather", col=LEATHER, layers=[
        lay_scuffs(0.18, 70), lay_ring(0.86, 0.022, OCHRE, 0.5), lay_ring(0.70, 0.012, OCHRE_D, 0.4),
        lay_sewn_seams((0.0,), 0.6, 1.2)])
    st["cord"] = dict(col=OCHRE, weave=0.0, slub=0.0, mottle=0.06, layers=[U.lay_cord_twist(0.05)])
    st["lace"] = dict(col="#D9A94F", weave=0.0, slub=0.0, mottle=0.06, layers=[U.lay_cord_twist(0.06)])
    st["purse"] = dict(cloth, col=H, fold_amount=0.4, density=1.3, layers=[
        lay_damask(HL, 0.17, 0.6), lay_linen_folds(0.12, 0.10), lay_ring(0.90, 0.02, OCHRE), cap])
    st["kerchief"] = dict(col=OCHRE, weave=0.04, slub=0.05, mottle=0.07, relief=0.2, density=1.1, layers=[
        lay_linen_folds(0.2, 0.10), lay_creases(10, 0.6, 71, 0.14), lay_dots(LINEN_L),
        lay_band("bottom", 0.055, HD, LINEN_L, motif="diamonds", motif_col=LINEN_L, spacing=0.08, offset=0.012, lines=2), cap])
    st["kerchief_roll"] = dict(col=OCHRE, weave=0.04, slub=0.05, mottle=0.07, density=2.4, layers=[
        lay_dots(LINEN_L, 0.12), lay_twist_folds(), cap])
    st["kerchief_back"] = dict(col=OCHRE_D, weave=0.04, slub=0.05, mottle=0.08, density=0.6, layers=[])
    st["kerchief_tail"] = dict(col=OCHRE, weave=0.04, slub=0.05, mottle=0.07, layers=[lay_dots(LINEN_L, 0.11)])
    st["tape"] = dict(col="#D9B65E", weave=0.02, slub=0.0, mottle=0.05, density=1.6, layers=[lay_ticks()])
    st["tape_wound"] = dict(col="#D9B65E", weave=0.02, slub=0.0, mottle=0.05, density=1.3, layers=[
        lay_ticks(), lay_ring(0.35, 0.012, OCHRE_D, -0.4), lay_ring(0.66, 0.012, OCHRE_D, -0.4)])
    st["chalk"] = dict(col="#C9CFD2", weave=0.0, slub=0.0, mottle=0.1, layers=[])
    st["bone"] = dict(col=LINEN_L, weave=0.0, slub=0.0, mottle=0.06, layers=[])
    st["wristband"] = dict(kind="leather", col=LEATHER, density=1.2, layers=[
        lay_scuffs(0.14, 73), lay_ring(0.2, 0.012, OCHRE, 0.4), lay_ring(0.8, 0.012, OCHRE, 0.4)])
    st["pincushion"] = dict(col=RED, weave=0.04, slub=0.0, mottle=0.08, density=1.4, layers=[
        lay_vstripes("#6C2A20", 0.13, 0.014, 0.8)])
    st["shoe"] = dict(kind="leather", col=LEATHER, layers=[lay_scuffs(0.16, 79)])
    st["shoe_top"] = dict(kind="leather", col=LEATHER, layers=[
        lay_scuffs(0.14, 81), lay_ring(0.60, 0.014, LINEN_D, 0.4), lay_band("top", 0.14, LEATHER_L, OCHRE_D, motif="dots",
                                                                           motif_col=OCHRE_D, spacing=0.07, lines=1)])
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.18)
    st["brass_plain"] = dict(kind="brass", col=BRASS_L, patina=0.10)
    def frame(cv):
        cells(lambda d, x, y, q: (d.rectangle((x - q * .55, y - q * .5, x + q * .55, y + q * .5), fill=P.rgb8(P.hexf(LEATHER_D))),
                                  d.line((x - q * .8, y, x + q * .8, y), fill=P.rgb8(P.hexf(BRASS_L)),
                                         width=max(2, int(q * .16)))))(cv)
    st["buckle"] = dict(kind="brass", col=BRASS_L, patina=0.12, density=1.8, engrave=frame)
    st["steel"] = dict(kind="silver", col=STEEL, tarnish=0.35)
    st["guild"] = dict(kind="brass", col=BRASS, patina=0.10, density=2.4, engrave=lay_guild(MD))
    st["link"] = dict(kind="brass", col=BRASS_L, patina=0.05, density=2.2, engrave=cells(
        lambda d, x, y, q: d.ellipse((x - q * .42, y - q * .42, x + q * .42, y + q * .42), fill=P.rgb8(P.hexf(MD) * 0.7))))
    st["chainlinks"] = dict(kind="brass", col=BRASS_L, patina=0.08, engrave=U.engrave_links(), density=0.7)
    slash = [lay_slashes(0.36, 0.56, 14, OCHRE, HD)] if is_b() else []
    if vnum() >= 2:
        slash = []
    gores = lay_panels(8, 0.16, OCHRE, 0.46) if vnum() == 1 else lay_panels(6, 0.07, HD, RIM_V)
    st["beret"] = dict(col=H, fold_amount=0.0 if vnum() == 1 else 0.42, ridge=0.55, weave=0.0, slub=0.0, mottle=0.08, relief=0.5, density=1.15, edge_light=0.0, layers=[
        lay_felt(0.13), gores, lay_gather(0.46, HD), lay_ash_dust(0.12, 77, 0.2, HL)]
        + slash + [lay_ring(RIM_V, 0.030, HD, 0.5), lay_ring(0.93, 0.03, OCHRE_D, 0.5),
        lay_band("bottom", 0.125, HD, OCHRE, motif="diamonds", motif_col=OCHRE, spacing=0.13, motif_size=0.32, lines=2), cap])
    st["cockade"] = dict(col=OCHRE, weave=0.03, slub=0.0, mottle=0.06, layers=[lay_vstripes(OCHRE_D, 0.06, 0.02, 0.8)])
    st["piping"] = dict(col=OCHRE, weave=0.0, slub=0.0, mottle=0.06, layers=[])
    st["coif"] = dict(col="#40291F", weave=0.0, slub=0.0, mottle=0.12, relief=0.5, density=1.0, layers=[
        lay_linen_folds(0.09, 0.16), lay_net(OCHRE, 0.155),
        lay_band("bottom", 0.05, HD, OCHRE, motif="dots", motif_col=BRASS_L, spacing=0.055, lines=2),
        lay_band("edges", 0.05, HD, OCHRE, motif="dots", motif_col=BRASS_L, spacing=0.055, lines=2), cap])
    st["plume"] = dict(col="#D3BC8E", weave=0.0, slub=0.0, mottle=0.05, density=1.6, edge_light=0.1, layers=[lay_plume()])
    st["bolt_a"] = dict(cloth, col=H, layers=[lay_damask(HL, 0.2, 0.6), lay_felt(0.08), lay_sewn_seams((0.6,), 0.5, 1.2), cap])
    st["bolt_b"] = dict(cloth, col="#B5843A", layers=[lay_vstripes("#7E5A28", 0.1, 0.02, 0.8), lay_felt(0.08), cap])
    st["bolt_a_end"] = dict(cloth, col=HL, layers=[lay_spiral()])
    st["bolt_b_end"] = dict(cloth, col="#C9994C", layers=[lay_spiral()])
    return st


RIM_V = 0.52


def lay_gather(v1, dark):
    """The underside gathered into the band: tapering pleats, shaded."""
    def f(cv):
        fr = cv.su / np.maximum(cv.half, 1e-3)
        g = np.sin(fr * math.pi * 30) * 0.6 + np.sin(fr * math.pi * 19 + 1) * 0.4
        fade = np.clip(1 - cv.V / v1, 0, 1)
        cv.mul(1 + 0.28 * g * fade)
        cv.mul(1 - 0.30 * np.clip(fade * 1.4, 0, 1))
        cv.hgt = cv.hgt + 0.5 * g * fade
    return f


def lay_pinch():
    """The bow's loop: pleats running out from the knot, dark where the loop is pinched and inside the turn."""
    def f(cv):
        u = cv.su / np.maximum(cv.half, 1e-3)
        near = np.clip((np.abs(u) - 0.45) / 0.55, 0, 1)
        v = (cv.V - 0.5) * 2
        pl = np.sin(v * 11 + np.sin(u * 4) * 0.8)
        cv.mul((1 - 0.26 * near) * (1 + 0.17 * pl * (0.25 + 0.75 * near)))
        cv.hgt = cv.hgt + 0.5 * pl * near
    return f


def lay_wide_stripes(a, b):
    """The strings' ends: woven bands of the waistcoat's colour near the end (rows run along the string)."""
    def f(cv):
        u = 1 - cv.U  # the strip's length runs along u; the end is at one side
        for lo, hi, c in ((0.06, 0.10, a), (0.125, 0.14, b), (0.16, 0.21, a)):
            for k in ((cv.U > 1 - hi) & (cv.U < 1 - lo),):
                sh = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
                cv.img = np.where(k[..., None], P.hexf(c) * sh, cv.img)
        del u
    return f


def lay_twist_folds():
    def f(cv):
        s = np.sin((cv.U * 2 + cv.sv / 0.22) * 2 * math.pi)
        cv.mul(1 + 0.20 * np.where(s > 0, s * 0.6, s * 1.2))
        cv.hgt = cv.hgt + 0.4 * s
    return f


# ---------------------------------------------------------------------------------------------------------------
# outfit


_build_piece = G.build_piece


def build_piece_tri(p, size, slot_index):
    """Quads of double-sided pieces split along the same diagonal outside and inside (left to the exporter, a bent
    quad and its reversed lining are cut across and the lining shows through)."""
    v, f, uv, sl = _build_piece(p, size, slot_index)
    if not p.double or p.kind != "grid":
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
    """The lining takes the weights of the outer point it hangs on: weighted by its own position it came through the
    apron over the striding thigh."""
    from mathutils.kdtree import KDTree
    pts = [q.copy() for row in p.rows for q in row]
    kd = KDTree(len(pts))
    for i, q in enumerate(pts):
        kd.insert(q, i)
    kd.balance()
    wt = [p.weights(q) for q in pts]
    return lambda q: wt[kd.find(q)[1]]


def outfit(body):
    global RIM_V
    K.CFG["glow"], K.CFG["neon"] = [], []
    hb = K.head_bvh(body)
    pcs = underwear()
    vest = waistcoat()
    al = {p.name: p for p in pcs + vest}
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        p = al["sleeve_" + sd]
        fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
        K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0)))
        p = al["sleeve_roll_" + sd]
        fr = K.pose_frames(body, (sd + "UpperArm", sd + "LowerArm"))
        K.push_out_body(p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y, 0)).normalized(), reach=0.08)
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        for nm in ("breeches_", "stocking_"):
            p = al[nm + sd]
            K.push_out_body(p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(),
                            reach=0.12, tol=0.01)
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for p in (al["shirt_torso"], al["vest_torso"]):
        K.push_out_body(p.rows, fr, p.weights, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01)
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"))
    ap = apron()
    rad = lambda q: Vector((q.x, q.y, 0)).normalized()  # noqa: E731
    for p in [al["peplum"]] + [q for q in ap if q.name in ("apron", "pocket", "bow_end_1", "bow_end_-1")]:
        K.push_out_body(p.rows, fr, p.weights, rad, reach=0.24, tol=0.036)
    pcs += vest + ap + belt() + shears_set() + purse()
    if is_b():
        pcs += bolts()
    pcs += kerchief() + guild_chain() + wrists(body) + shoes()
    ber = beret(hb)
    b = ber[0]
    b.measure()
    RIM_V = b.row_v[5]
    pcs += ber
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights):
            p.weights = shell_weights(p)
    return pcs


TITLES = {
    "v2": "Mieszczanin v2 - ceglasty beret z piorami i przypinka cechu, siatka na wlosy, petrolowa kamizelka, duza kokarda fartucha",
    "v3": "Mieszczanin v3 - okragly beret z kokarda i piorami, szary fartuch nizej, wieksze guziki, lancuch z ogniw",
    "v1a": "Mieszczanin v1a - ceglasty beret z piorem, petrolowa kamizelka, fartuch wiazany w duza kokarde",
    "v1b": "Mieszczanin v1b - turkusowy beret z rozcieciami, tytoniowa kamizelka, bele sukna przy pasie",
}

LAYER_NAMES = {
    "L1_Spodnia": "lniana koszula z podwinietymi rekawami, bryczesy pod kolano, ponczochy z podwiazka",
    "L2_Kamizelka": "kamizelka we wzor adamaszku: 2 rzedy guzikow, sznurowane plecy, skrzydelka na barkach, baskinka "
                    "rozcieta z tylu na 2 poly z cieplym podszyciem, patki kieszeni",
    "L3_Fartuch": "fartuch z kieszenia (kreda, koscianka, miara), pas fartucha, kokarda z tylu",
    "L4_Pas": "pas z klamra, nozyce krawieckie w pochwie, sakiewka",
    "L5_Ozdoby": "drukowana chustka, lancuch cechu z medalionem, poduszeczka na szpilki, miara na nadgarstku",
    "L6_Buty": "trzewiki z klamra",
    "L7_Beret": "beret z czepcem, piorami i przypinka cechu (sztywna ozdoba glowy)"}


# ---------------------------------------------------------------------------------------------------------------
# build


def soft_cap(a):
    mx = a.max(axis=2, keepdims=True)
    return a * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)


def paint(pcs, density, dye):
    global DYE
    old, DYE = DYE, dye
    K.CFG["bg"] = "#3B3436"
    a, h = K.paint_atlas(pcs, styles(), density)
    DYE = old
    return soft_cap(a), h


def dye_mask(pcs, density):
    """R = the waistcoat's cloth, G = the beret's: the atlas painted with each colour group swapped for a test colour,
    the difference is the share of that colour in every pixel."""
    base_, _ = paint(pcs, density, "petrol")
    keep = DYES["petrol"]
    out = np.zeros((ATLAS, ATLAS, 3), np.float32)
    for g in (0, 1):
        m = [tuple(q) for q in keep]
        m[g] = ("#000000", "#000000", "#000000")
        DYES["petrol"] = tuple(m)
        a, _ = paint(pcs, density, "petrol")
        d = np.clip(1 - a.max(axis=2) / np.maximum(base_.max(axis=2), 1e-3), 0, 1)
        out[..., g] = np.clip((d - 0.12) / 0.6, 0, 1)
    DYES["petrol"] = keep
    return out


def scaled_copies(body, objs, sx, sy):
    """The game's body sliders: everything but the head and the head accessory widened in place (evaluated copies)."""
    dg = bpy.context.evaluated_depsgraph_get()
    tmp = []
    for ob in list(body.parts.values()) + objs:
        if ob.name in (body.parts["Head"].name, "L7_Beret"):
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


def strip_lights():
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)


def set_atlas(mats, img):
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is not None and n.get("role") == "albedo":
                n.image = img


_render_to = K.render_to


def quick_render(path):
    bpy.context.scene.cycles.samples = 10
    return _render_to(path)


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    K.render_to = quick_render if fast else _render_to
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    pcs = outfit(body)
    K.SLOT_PROPS["silk"] = (0.5, 0.0, 0.1, 0.0)
    K.CFG.update({"shadow_prefixes": ("vbutton", "medallion", "chain_", "buckle", "purse_string", "brooch", "eyelet"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Kamizelka", "L3_Fartuch", "L4_Pas"),
                  "title_roblox": f"Mieszczanin {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
    sty = styles()
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    twins = {p.share: p for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:  # the kit shares only the outer rectangle
        if p.share in twins and p.double and p.rect_in is None:
            p.rect_in = twins[p.share].rect_in
    print(f"[{variant}] pieces {len(pcs)}  density {density:.1f} px/stud")
    albedo, height = paint(pcs, density, DYE)
    atlas_img = K.to_image("mz_albedo", albedo)
    ao_img = bpy.data.images.new("mz_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm_img = bpy.data.images.load(npath)
    nrm_img.colorspace_settings.name = "Non-Color"
    mr_img = bpy.data.images.new("mz_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new("mz_em", 8, 8, alpha=False)
    em_img.pixels.foreach_set([0.0, 0.0, 0.0, 1.0] * 64)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    for ln, m in mats.items():
        m.name = "Mieszczanin_" + ln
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
                  for p in pcs), reverse=True)[:14]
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
            if rect is not None and slot in ("linen", "silk"):
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.66 + 0.34 * np.clip(K.blur(aoa, 2.0)[sl], 0, 1) ** 0.8
    shade = shade * (1 - K.contact_shadows(pcs, objs, density))

    def save_atlas(alb, name):
        path = os.path.join(out, name)
        Image.fromarray((np.clip(alb * shade[..., None], 0, 1) * 255).astype(np.uint8), "RGB").save(path)
        return bpy.data.images.load(path)
    final_img = save_atlas(albedo, f"{variant}_atlas.png")
    set_atlas(mats, final_img)
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    glb = os.path.join(out, f"{variant}_mieszczanin.glb")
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
              "widths": K.silhouette_widths(objs), "widths_trunk": U.trunk_widths(objs),
              "clip": {pose: sum(v for k, v in clip.items() if k[0] == pose) for pose in ("rest", "walk", "run")},
              "clip_pieces": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda kv: -kv[1])}}
    dyes = []
    if variant not in ("v1a", "v1b") and not fast:
        Image.fromarray((dye_mask(pcs, density) * 255).astype(np.uint8), "RGB").save(os.path.join(out, f"{variant}_maska.png"))
        for d in DYES:
            if d != DYE:
                dyes.append((d, save_atlas(paint(pcs, density, d)[0], f"{variant}_atlas_{d}.png")))
    if not render:
        return result
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES.get(variant, f"Mieszczanin {variant}"))
    if os.environ.get("MS_SHEET_ONLY"):
        return result
    K.set_pose(body, "rest")
    K.closeup_render(out, f"{variant}_zblizenie_tyl.png", 158.0, Vector((0, 0.2, 1.45)), 8.2)
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if os.environ.get("MS_QUICK"):
        return result
    # the front close-up again needs a full image size (closeup_render sets it)
    K.closeup_render(out, f"{variant}_zblizenie.png", -38.0, Vector((0, -0.1, 1.72)), 8.6)
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    strip_lights()
    sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if dyes:
        shots = []
        cam = bpy.context.scene.camera
        for d, img in [(DYE, final_img)] + dyes:
            set_atlas(mats, img)
            for v in ("back", "three"):
                shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), d))
        sheet = Image.new("RGB", (340 * 4, 1000))
        for i, im in enumerate(shots):
            sheet.paste(im, ((i % 4) * 340, (i // 4) * 500))
        sheet.save(os.path.join(out, f"{variant}_barwienia.png"))
        set_atlas(mats, final_img)
    strip_lights()
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def measurements(variant, r):
    return {
        "rzecz": "postac.mieszczanin", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES,
        "materialy": ["sukno adamaszkowe (kamizelka)", "filc (beret)", "len (koszula, fartuch, kokarda, czepiec)",
                      "skora (pas, pochwa, trzewiki)", "mosiadz i stal"],
        "akcesoria": ["beret z przypinka cechu", "piora", "kokarda fartucha", "nozyce w pochwie", "sakiewka z fredzlem",
                      "chustka", "lancuch z medalionem", "poduszeczka na szpilki", "miara krawiecka (2)", "kreda i koscianka",
                      "klamry trzewikow"],
        "neon_poza_warstwami": [], "pointlight": "brak",
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": "R kamizelka, G beret",
                     "wykorzystanie_atlasu": r["atlas_use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"],
        "szerokosci_bez_rak_studs": r["widths_trunk"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele (3 promienie, glebiej niz 0.012)", **r["clip"],
                      "elementy": r["clip_pieces"]}}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v3")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    for v in a.variant.split(","):
        r = build_variant(v, a.templates.rstrip("/") + "/", a.out, not a.no_render, a.fast, not a.no_check)
        print(v, r["total"], r["clip"], r["widths_trunk"])
        with open(os.path.join(a.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
