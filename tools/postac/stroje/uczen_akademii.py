"""Outfit "Uczeń Akademii" (postac.uczen_akademii): the Mage's starting outfit, on body B v3
(tools/postac/cialo_b.py).

Brief (Producent, R05): a young academy student: humbler cloth than the Astrolog or the Archmage, as detailed.
The signature: a layered academic collar (three tiers, the lowest a short cape well past the shoulders) and a
leather bag full of scrolls worn on a slant across the back, the scrolls sticking up over the left shoulder (read
from behind in the player's camera). Details: an inkpot at the belt, a runic bracelet, a quill behind the ear (a
rigid head accessory), buttons, a belt with a buckle, notes pinned to the belt and the cape, ink-stained cuffs,
laced boots, the academy badge. Palette (3 colours + metal): v1a deep academy bordeaux, v1b bottle green; both with
parchment linen, dark brown leather and brass. A short tunic to the knee (lightness), an A silhouette (wide cape,
belted waist, flared skirt), no tube sleeves (a bell sleeve to the elbow with a turned cuff over a gathered shirt
sleeve).

Layers (separate objects, each a future layered accessory or rigid part, one 1024 atlas):
  L1_Spodnia   parchment linen shirt (laced at the throat), gathered shirt sleeves with ink-stained cuffs, brown
               wool trousers (a darned knee)
  L2_Szata     the knee-length tunic: a V neck, a placket of buttons, an A-line skirt with gores and a small front
               slit, elbow bell sleeves with turned parchment cuffs; painted seams, folds, wear, a patch, ink stains
  L3_Plaszcz   the collar in three tiers: A a short cape well past the shoulders (longer at the back), B a
               parchment falling collar (v1a/v2 a square academic flap down the back with the academy emblem; v1b a
               rounded point), C a small stand collar; a brass clasp pair with a chain at the throat
  L4_Pas       the belt with a brass buckle and a tongue, the inkpot in a leather holder, two pinned notes, the
               bag's strap over the left shoulder to the belt, the leather bag on the back with six scrolls, a
               half-unrolled map and two wax seals
  L5_Ozdoby    the academy badge (a brass shield with an enamelled book), the runic bracelet, a note pinned to
               the cape
  L5_Pioro     the quill behind the right ear: a rigid head accessory (weights: Head)
  L6_Buty      laced leather boots to mid-calf with a turned cuff and a bow

Versions (renders art/zespol/postac/uczen_akademii/vN_*):
  v1a  bordeaux tunic and cape, parchment collar with a square back flap (emblem), the scroll bag
  v1b  bottle-green tunic and cape, parchment collar with a rounded point at the back
  v2   (default) the chosen v1 refined after the self-review (see WPISY.md)

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/uczen_akademii.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|both] [--no-render] [--fast]   (default v2)
The kit (uczen_akademii_geo / _kit / _paint) is the Popielny Arcymag v4 kit (zespol/postac/popielny_arcymag-v4,
itself the Mag Szronu / Kapłan Świtu kit); the generic painter layers below are copied from popielny_arcymag.py.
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
from mathutils import Matrix, Vector  # noqa: E402,F401

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii_geo as G  # noqa: E402
import uczen_akademii_paint as P  # noqa: E402
import uczen_akademii_kit as K  # noqa: E402
from uczen_akademii_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402,F401
from uczen_akademii_kit import (w_trunk, w_arm, w_leg, w_foot, w_shoulders, w_fixed, head_bvh,  # noqa: E402,F401
                                push_out_head, push_out_arms, fold_rows, gem, hull_radius, grid_bvh)

ATLAS = K.ATLAS
VARIANT = "v2"
K.SLOTS += ["fur", "ice", "glass", "bone", "paper", "wood"]
K.SLOT_PROPS.update({
    "fur": (0.95, 0.0, 0.35, 0.0), "ice": (0.12, 0.0, 0.0, 0.0), "glass": (0.08, 0.0, 0.0, 0.0),
    "gem": (0.25, 0.0, 0.0, 0.0), "metal": (0.40, 0.85, 0.0, 0.0), "linen": (0.9, 0.0, 0.12, 0.0),
    "velvet": (0.85, 0.0, 0.6, 0.0), "silk": (0.5, 0.0, 0.1, 0.0), "bone": (0.62, 0.0, 0.0, 0.0),
    "paper": (0.85, 0.0, 0.0, 0.0), "wood": (0.7, 0.0, 0.0, 0.0)})

# --- palette: 3 colours (academy cloth, parchment linen, dark brown leather) + brass -------------------------------
BORDO = "#5C2430"
BORDO_D = "#3D1820"
BORDO_L = "#7A3542"
GREEN = "#2E4C3D"
GREEN_D = "#1E3329"
GREEN_L = "#426651"
PARCH = "#D5C7A4"
PARCH_D = "#B09E76"
PARCH_L = "#E6DCC2"
LEATHER = "#3E2C20"
LEATHER_L = "#5A3F2C"
LEATHER_D = "#2A1E16"
TROUSER = "#4A3A2E"  # brown wool (the leather family, a step lighter and greyer)
BRASS = "#B08A4A"
BRASS_D = "#8A6D3E"
BRASS_L = "#C9A361"
INK = "#1D2130"
WAX = "#A2442F"  # the warm accent: wax seals (and the seals' ribbons)
SILVER_T = BRASS_L
CORD = BRASS
EMBER = "#FFB35C"
EMBER_R = WAX
ASH_PALE = PARCH
ASH_G_D = LEATHER_D
SOOT = LEATHER_D


def green():
    return VARIANT == "v1b"


def v2():
    return VARIANT == "v2"


def pal():
    if green():
        return {"main": GREEN, "main_d": GREEN_D, "main_l": GREEN_L, "thread": PARCH_L}
    return {"main": BORDO, "main_d": BORDO_D, "main_l": BORDO_L, "thread": PARCH_L}


def outward(t_deg):
    return Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))


# ---------------------------------------------------------------------------------------------------------------
# painter layers (generic ones copied from popielny_arcymag.py)

def lay_band(*a, **kw):
    return lambda cv: P.band(cv, *a, **kw)


def lay_seams(at, col):
    return lambda cv: P.seams(cv, at, col)


def lay_linen_folds(period=0.36, amount=0.06):
    """Smooth linen: soft vertical folds, a light ridge and a darker valley, slow tonal variation, a shadow at the
    bottom (tucked under the next layer)."""
    def f(cv):
        warp = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.5), cv.rng) * 0.6
        ph = 2 * math.pi * cv.su / period + warp * 2.5
        fold = np.sin(ph) * 0.65 + np.sin(ph * 0.47 + 1.3) * 0.35
        env = 0.5 + 0.5 * P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.9), cv.rng)
        k = 1 + amount * env * np.where(fold < 0, fold * 1.3, fold * 0.6)
        k *= 1 - 0.08 * (1 - np.clip(cv.sv / max(1e-3, 0.3 * cv.H), 0, 1))
        cv.mul(k)
    return f


def lay_wear(amount=0.10, hem=0.25):
    """Wear: a dusty, slightly darker hem (the robe sweeps the road) and faint scuffs; no tears."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.05), cv.rng)
        dust = np.clip(1 - cv.sv / hem, 0, 1) ** 2.0 * (0.7 + 0.3 * n) * 0.3
        tint = P.hexf("#8C7A5E")
        cv.img = cv.img * (1 - amount * dust[..., None]) + tint[None, None, :] * (amount * 0.6 * dust[..., None])
    return f




def lay_sewn_seams(fracs, dark=0.80, light=1.05):
    """v4: readable sewn seams on the big white fields: a 2 px darker seam line (slightly engraved in the normal
    map) with a 1 px lit ridge beside it and dashed stitches, at fractions of the half width (-1..1)."""
    def f(cv):
        lw = max(2, int(0.022 * cv.ppu))

        def path(fr, off):
            pts = []
            for yy in range(0, cv.h, 2):
                sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
                pts.append(cv.px(fr * cv.half_at(sv) + off, sv))
            return pts
        m = Image.new("L", (cv.w, cv.h), 0)
        hl = Image.new("L", (cv.w, cv.h), 0)
        st_ = Image.new("L", (cv.w, cv.h), 0)
        dm, dh, ds = ImageDraw.Draw(m), ImageDraw.Draw(hl), ImageDraw.Draw(st_)
        for fr in fracs:
            dm.line(path(fr, 0.0), fill=255, width=lw)
            dh.line(path(fr, 0.024), fill=255, width=max(1, lw // 2))
            pts = path(fr, -0.03)
            step = max(3, int(0.05 * cv.ppu))
            for k in range(0, len(pts) - 2, step):
                ds.line((pts[k], pts[min(len(pts) - 1, k + max(1, step // 3))]), fill=255, width=1)
        a = np.asarray(m, np.float32) / 255.0
        b = np.asarray(hl, np.float32) / 255.0
        c = np.asarray(st_, np.float32) / 255.0
        k = (1 - (1 - dark) * a) * (1 + (light - 1) * b) * (1 - 0.12 * c)
        cv.img = cv.img * k[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.35 * a)
    return f


def lay_side_fold(fracs, width=0.10, depth=0.20, top_frac=0.12):
    """v4: one soft fold down each side of the robe (armpit to hem) over the seam there: a shadowed valley on the
    seam with a lit ridge in front of it, raised / sunk in the height map; it fades in below top_frac of the height
    (the armpit) and widens a little to the hem."""
    def f(cv):
        k = np.ones((cv.h, cv.w), np.float32)
        hg = np.zeros((cv.h, cv.w), np.float32)
        for yy in range(cv.h):
            sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
            half = cv.half_at(sv)
            fade = float(np.clip((1.0 - sv / max(1e-3, cv.H) - top_frac) / 0.12, 0.0, 1.0))
            if fade <= 0:
                continue
            wd = width * (1.0 + 0.6 * (1.0 - sv / max(1e-3, cv.H)))
            for fr in fracs:
                d = (cv.su[yy] - fr * half) / wd
                sgn = 1.0 if fr > 0 else -1.0
                valley = np.exp(-d * d * 2.0)
                ridge = np.exp(-((d + sgn * 0.9) ** 2) * 3.0)  # the ridge on the front side of the valley
                k[yy] *= 1.0 - fade * (depth * valley - 0.5 * depth * ridge)
                hg[yy] += fade * (0.4 * ridge - 0.5 * valley)
        cv.img = cv.img * k[..., None]
        cv.hgt = cv.hgt + hg
    return f


def lay_band_shadows(bands, below=0.16, above=0.07, reach=0.035, edges=None):
    """v4: the cloth just outside each trim band darkens (the band is thicker cloth lying on top): bands are
    (sv_lo, sv_hi) intervals; edges = width of the open-edge lamowka (the shadow runs inside it)."""
    def f(cv):
        k = np.ones_like(cv.sv)
        for lo, hi in bands:
            d_below = lo - cv.sv
            d_above = cv.sv - hi
            k *= 1 - below * np.where(d_below > 0, np.exp(-d_below / reach), 0.0)
            k *= 1 - above * np.where(d_above > 0, np.exp(-d_above / reach), 0.0)
        if edges is not None and not cv.closed:
            d = cv.edge - edges
            k *= 1 - below * np.where(d > 0, np.exp(-d / reach), 0.0)
        cv.mul(k.astype(np.float32))
    return f


def lay_hem_wear(height=0.55, amount=0.07, seed=7):
    """v4: light wear along the hem: threadbare patches (a touch lighter and greyer), small dirt specks and short
    frayed threads at the very edge; fading out by `height` over the hem."""
    def f(cv):
        rng = np.random.default_rng(seed)
        fade = np.clip(1 - cv.sv / height, 0, 1) ** 1.4
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.09), rng)
        patch = np.clip((n - 0.25) / 0.5, 0, 1) * fade
        grey = cv.img.mean(axis=2, keepdims=True)
        cv.img = cv.img * (1 - 0.5 * amount * patch[..., None]) + (grey * 1.04) * (0.5 * amount * patch[..., None])
        cv.img = cv.img * (1 + 0.6 * amount * patch[..., None])
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        r = random.Random(seed)
        area = cv.W * height
        for _ in range(int(area * 60)):
            su = r.uniform(-cv.W / 2, cv.W / 2)
            sv = height * r.random() ** 2.2
            x, y = cv.px(su, sv)
            e = r.uniform(0.004, 0.009) * cv.ppu
            d.ellipse((x - e, y - e, x + e, y + e), fill=(92, 78, 58, int(r.uniform(40, 90))))
        for _ in range(int(cv.W * 30)):
            su = r.uniform(-cv.W / 2, cv.W / 2)
            x, y = cv.px(su, 0.0)
            ln = r.uniform(0.015, 0.05) * cv.ppu
            d.line((x, y, x + r.uniform(-0.3, 0.3) * ln, y - ln), fill=(120, 104, 80, 110), width=1)
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return f


def lay_creases(n=8, top_frac=0.35, seed=3, strength=0.12):
    """v4: crisp painted creases instead of only soft fold smudges: tapered dark strokes falling from the belt
    (gathered cloth), each with a lit edge, engraved in the normal map (no V creases at the hem: they read as tears)."""
    def f(cv):
        r = random.Random(seed)
        dark = Image.new("L", (cv.w, cv.h), 0)
        lit = Image.new("L", (cv.w, cv.h), 0)
        dd, dl = ImageDraw.Draw(dark), ImageDraw.Draw(lit)
        for i in range(n):
            su = (-0.9 + 1.8 * (i + r.uniform(0.2, 0.8)) / n) * cv.W / 2
            sv0 = cv.H * r.uniform(0.92, 1.0)
            sv1 = cv.H * (1 - top_frac * r.uniform(0.6, 1.2))
            bend = r.uniform(-0.05, 0.05)
            pts = [(su + bend * math.sin(math.pi * t), sv0 + (sv1 - sv0) * t) for t in np.linspace(0, 1, 14)]
            for k in range(len(pts) - 1):
                w = max(1, int((0.03 * (1 - k / len(pts))) * cv.ppu))
                (x0, y0), (x1, y1) = cv.px(*pts[k]), cv.px(*pts[k + 1])
                dd.line((x0, y0, x1, y1), fill=255, width=w)
                dl.line((x0 + w, y0, x1 + w, y1), fill=160, width=max(1, w // 2))
        a = np.asarray(dark.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
        b = np.asarray(lit.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
        cv.img = cv.img * ((1 - strength * a) * (1 + 0.05 * b))[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.25 * a)
    return f


def lay_highlight_cap(cap=0.90):
    """v3: no burnt-out white in the colour map: a soft knee on the brightest channel above `cap` (gloss lives in
    the MR map; the colour keeps only AO, folds and lit edges)."""
    def f(cv):
        mx = cv.img.max(axis=2, keepdims=True)
        k = np.where(mx > cap, (cap + (mx - cap) * 0.3) / np.maximum(mx, 1e-4), 1.0)
        cv.img = cv.img * k
    return f


def lay_cord_twist(period=0.05, col=CORD):
    """A twisted cord: diagonal strands (light ridge, dark groove) along the tube."""
    def f(cv):
        ph = 2 * math.pi * (cv.U * 3 + cv.sv / period)
        s = np.sin(ph)
        cv.mul(1 + 0.32 * np.where(s > 0, s * 0.7, s * 1.3))
    return f



def lay_lines_v(spacing, col, width=0.004):
    def f(cv):
        def draw(d):
            n = max(2, int(cv.W / spacing))
            for k in range(n):
                x = (k + 0.5) * cv.w / n
                d.line((x, 0, x, cv.h), fill=P.rgb8(P.hexf(col)), width=max(1, int(width * cv.ppu)))
        cv.overlay(draw)
    return f





# ---------------------------------------------------------------------------------------------------------------
# Popielny Arcymag painter layers


def lay_frayed(seed=3, height=0.10):
    """v4: frayed threads at a torn end: short pale and dark threads running up from the bottom edge."""
    def f(cv):
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for _ in range(int(cv.W * 140)):
            su = r.uniform(-cv.W / 2, cv.W / 2)
            ln = height * r.uniform(0.3, 1.0)
            x0, y0 = cv.px(su, r.uniform(0.0, 0.03))
            x1, y1 = cv.px(su + r.uniform(-0.01, 0.01), ln)
            light = r.random() < 0.55
            dr.line([(x0, y0), (x1, y1)], fill=(190, 182, 170, 170) if light else (38, 32, 29, 170),
                    width=max(1, int(0.006 * cv.ppu)))
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return f


def lay_scorch(height=0.6, amount=0.35, seed=3, tongues=1.0):
    """Smoke stains rising from the hem: a soft darkening with flame-shaped tongues reaching up irregularly."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.25), rng)
        prof = np.zeros(cv.w, np.float32)
        r = random.Random(seed)
        xs = (cv.U[0] - 0.5) * cv.W
        for _ in range(int(cv.W * 3 * tongues) + 1):
            c = r.uniform(-cv.W / 2, cv.W / 2)
            wd = r.uniform(0.05, 0.16)
            prof = np.maximum(prof, r.uniform(0.4, 1.0) * np.exp(-((xs - c) / wd) ** 2))
        reach = height * (0.35 + 0.65 * prof)[None, :] * (1 + 0.25 * n)
        k = np.clip(1 - cv.sv / np.maximum(reach, 1e-3), 0, 1) ** 1.6
        cv.mul(1 - amount * k)
    return f


def lay_ash_dust(amount=0.12, seed=5, specks=1.0, col="#8C8680"):
    """Ash dust on dark cloth: lighter grey worn patches and fine specks (a soot field never reads as a flat
    black hole)."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(5, cv.ppu * 0.12), rng)
        n2 = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.02), rng)
        patch = np.clip((n - 0.15) / 0.6, 0, 1) * (0.6 + 0.4 * n2)
        ash = P.hexf(col)
        k = (amount * patch)[..., None]
        cv.img = cv.img * (1 - k) + ash[None, None, :] * k
        if specks > 0:
            r = random.Random(seed)
            lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            for _ in range(int(cv.W * cv.H * 120 * specks)):
                x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
                e = r.uniform(0.003, 0.007) * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=(150, 144, 136, int(r.uniform(40, 110))))
            a = np.asarray(lay, np.float32) / 255.0
            cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return f


def lay_buttons(col=BRASS_L, n=6, top=0.92, bottom=0.30, line=None):
    def f(cv):
        def draw(d):
            for s in (-0.04, 0.04):
                pts = [cv.px(s, cv.H * v) for v in (0.0, 1.0)]
                d.line(pts, fill=P.rgb8(P.hexf(line or BRASS)), width=max(1, int(0.008 * cv.ppu)))
            for k in range(n):
                sv = cv.H * (bottom + (top - bottom) * k / max(1, n - 1))
                x, y = cv.px(0, sv)
                r = 0.026 * cv.ppu
                d.ellipse((x - r * 1.2, y - r * 1.2, x + r * 1.2, y + r * 1.2), fill=P.rgb8(P.hexf("#2A2220")))
                d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(col)))
                d.ellipse((x - r * .45, y - r * .6, x, y - r * .1), fill=P.rgb8(P.hexf("#F2DDA0")))
        cv.overlay(draw, relief=0.6)
    return f


def engrave_links(col="#231C18"):
    """Chain links painted on a thin tube: dark gaps across it every ~0.045 studs, alternate links turned."""
    def f(cv):
        n = max(4, int(cv.H / 0.045))
        k = np.floor(cv.V * n)
        fr = cv.V * n - k
        gap = np.exp(-((fr - 0.5) / 0.12) ** 2)
        turned = np.where(k % 2 == 0, 1.12, 0.86)
        cv.mul(turned * (1 - 0.7 * gap))
    return f


def chain_tube(p0, p2, sag, name, layer="L5_Ozdoby", weights="UpperTorso", wire=0.012, seg=12):
    """A light chain: a thin 3-sided tube along a quadratic curve, its links painted."""
    p1 = (p0 + p2) / 2 + sag
    pts = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / seg for i in range(seg + 1)]]
    return [Piece(name, layer, "metal", "chainlinks", weights, rows=G.tube_rows(pts, wire, 3, closed_path=False),
                  closed=True, uvmode="norm", inside=(p0 + p2) / 2)]



def fur_tube(path, rad, sides, closed_path, seed, lump=0.16, up=Z, jitter=0.012):
    """A lumpy fur roll along a path: rings of `sides` points (u across the path, horizontal-ish; v up), half axes
    rad(k) -> (a, b) per path point, every point pushed by noise (clumps round and along)."""
    r = random.Random(seed)
    m = len(path)
    rows = []
    for k in range(m):
        p = path[k]
        if closed_path:
            t = (path[(k + 1) % m] - path[(k - 1) % m]).normalized()
        else:
            t = (path[min(k + 1, m - 1)] - path[max(k - 1, 0)]).normalized()
        u = t.cross(up)
        if u.length < 1e-4:
            u = G.frame(t)[0]
        u.normalize()
        v = u.cross(t).normalized()
        if v.dot(up) < 0:
            v = -v
        a, b = rad(k / max(1, m - 1))
        row = []
        for i in range(sides):
            ang = 2 * math.pi * i / sides
            mm = 1 + lump * (r.random() - 0.5) * 2 + 0.08 * math.sin(3 * ang + k * 1.7)
            q = p + (u * (math.cos(ang) * a) + v * (math.sin(ang) * b)) * mm
            q += Vector((r.uniform(-jitter, jitter), r.uniform(-jitter, jitter), r.uniform(-jitter, jitter)))
            row.append(q)
        rows.append(row)
    if closed_path:
        rows.append([q.copy() for q in rows[0]])
    return rows


def fur_tufts(specs, name, layer, wt, out_fn):
    """Flat tongues of fur hanging from a roll: specs [(root point, length, width, lean)]; out_fn(p) -> outward."""
    pcs = []
    for k, (p0, ln, wd, lean) in enumerate(specs):
        out = out_fn(p0)
        side = Z.cross(out).normalized()
        d = (-Z * 0.85 + out * 0.45 + side * (0.25 * lean)).normalized()
        # v2: a leaf-shaped lock (narrow root, widest at 0.4, a soft point), curling outward at the tip, a flat
        # diamond cross-section (no row of teeth)
        pts = [p0, p0 + d * (ln * 0.4) + out * 0.012, p0 + d * (ln * 0.75) + out * 0.03, p0 + d * ln + out * 0.055]
        rads = [(wd * 0.22, wd * 0.55), (wd * 0.26, wd), (wd * 0.18, wd * 0.72), (0.012, wd * 0.28)]
        rows = []
        for q, (a, b) in zip(pts, rads):
            rows.append([q + out * (math.cos(2 * math.pi * i / 4) * a) + side * (math.sin(2 * math.pi * i / 4) * b)
                         for i in range(4)])
        pcs.append(Piece(f"{name}_{k}", layer, "fur", "fur_tuft", wt, rows=rows, closed=True, uvmode="norm",
                         caps=(None, pts[-1] + d * 0.025 + out * 0.01), share=name, inside=pts[1]))
    return pcs


def ragged(row, up, down, seed, closed=False, edge_fade=0.0, spacing=(1.2, 3.4), width=(0.7, 1.9), along=None,
           depth=(0.35, 1.0)):
    """Burnt tatters on a hem row (in place): tongues of irregular width, depth and spacing hang down (by up to
    `down`), the cloth between them is burnt back up (by up to `up`); no even row of teeth. along(p, dz) applies the
    offset (default: z). Returns the per-point tatter profile (1 = a tongue's tip)."""
    r = random.Random(seed)
    n = len(row)
    peaks = []
    c = r.uniform(0, spacing[0])
    while c < n + (0 if not closed else 0):
        peaks.append((c, r.uniform(*width), r.uniform(*depth)))
        c += r.uniform(*spacing)
    prof = []
    for i in range(n):
        v = 0.0
        for pc, w, dpt in peaks:
            dd = abs(i - pc)
            if closed:
                dd = min(dd, n - dd)
            v = max(v, dpt * max(0.0, 1.0 - dd / w))
        prof.append(v)
    for i, p in enumerate(row):
        k = 1.0
        if edge_fade > 0 and not closed:
            e = min(i, n - 1 - i) / max(1, n - 1)
            k = ss(0.0, edge_fade, e)
        dz = (up * (1 - prof[i]) * r.uniform(0.6, 1.0) - down * prof[i]) * k
        if along is None:
            p.z += dz
        else:
            along(p, dz)
    return prof




# ---------------------------------------------------------------------------------------------------------------
# Uczeń Akademii painter layers


def _composite(cv, lay):
    a = np.asarray(lay, np.float32) / 255.0
    cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]


def lay_ink(n=6, height=0.35, seed=1, size=(0.02, 0.055), where="bottom", spread=1.0, alpha=(150, 215),
            smear=0.5):
    """Ink stains: irregular blots with satellite drops and a finger smear, blue-black (#1D2130); where="bottom"
    keeps them in the lowest `height` studs (a cuff dipped in the inkpot), "any" anywhere on the piece."""
    def f(cv):
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        ink = P.rgb8(P.hexf(INK))
        for _ in range(n):
            su = r.uniform(-cv.W / 2, cv.W / 2) * spread
            sv = height * r.random() ** 1.4 if where == "bottom" else r.uniform(0.12, 0.88) * cv.H
            R = r.uniform(*size) * cv.ppu
            x, y = cv.px(su, sv)
            a = int(r.uniform(*alpha))
            m = r.randint(9, 13)
            pts = []
            for k in range(m):
                t = 2 * math.pi * k / m
                rr = R * (0.6 + 0.6 * r.random())
                pts.append((x + math.cos(t) * rr, y + math.sin(t) * rr * r.uniform(0.7, 1.0)))
            d.polygon(pts, fill=ink + (a,))
            d.ellipse((x - R * 0.45, y - R * 0.45, x + R * 0.3, y + R * 0.3), fill=ink + (min(255, a + 30),))
            for _ in range(r.randint(2, 6)):
                t = r.uniform(0, 2 * math.pi)
                dd = R * r.uniform(1.2, 2.8)
                e = R * r.uniform(0.10, 0.28)
                cx, cy = x + math.cos(t) * dd, y + math.sin(t) * dd
                d.ellipse((cx - e, cy - e, cx + e, cy + e), fill=ink + (int(a * 0.85),))
            if r.random() < smear:
                t = r.uniform(-0.6, 0.6) + (math.pi / 2 if r.random() < 0.5 else 0)
                ln = R * r.uniform(2.0, 4.0)
                d.line((x, y, x + math.cos(t) * ln, y + math.sin(t) * ln), fill=ink + (int(a * 0.45),),
                       width=max(1, int(R * 0.7)))
        lay = lay.filter(ImageFilter.GaussianBlur(0.6))
        _composite(cv, lay)
    return f


def lay_patch(su, sv, w, h, col, seed=1, rot=6.0, thread=None):
    """A darned patch: a slightly rotated rectangle of another tone with a dark rim, dashed running stitches in
    a pale thread round it and two cross-darn lines; su/sv in studs (su from the middle, sv from the bottom)."""
    def f(cv):
        r = random.Random(seed)
        th = P.rgb8(P.hexf(thread or PARCH_D))
        c = P.hexf(col)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        cx, cy = cv.px(su, sv)
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        hw, hh = w / 2 * cv.ppu, h / 2 * cv.ppu

        def pt(u, v):
            return (cx + u * ca - v * sa, cy + u * sa + v * ca)
        quad = [pt(-hw, -hh), pt(hw, -hh * 0.92), pt(hw * 0.96, hh), pt(-hw, hh * 1.04)]
        d.polygon(quad, fill=P.rgb8(c * 0.62) + (255,))
        inner = [pt(-hw * 0.93, -hh * 0.90), pt(hw * 0.93, -hh * 0.84), pt(hw * 0.90, hh * 0.92),
                 pt(-hw * 0.93, hh * 0.95)]
        d.polygon(inner, fill=P.rgb8(c) + (235,))
        st = max(3, int(0.03 * cv.ppu))
        for k in range(4):
            p0, p1 = inner[k], inner[(k + 1) % 4]
            ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            m = max(2, int(ln / st))
            for q in range(0, m, 2):
                a0, a1 = q / m, min(1.0, (q + 1) / m)
                d.line((p0[0] + (p1[0] - p0[0]) * a0, p0[1] + (p1[1] - p0[1]) * a0,
                        p0[0] + (p1[0] - p0[0]) * a1, p0[1] + (p1[1] - p0[1]) * a1), fill=th + (230,),
                       width=max(1, int(0.008 * cv.ppu)))
        for k in range(r.randint(3, 5)):
            v = -hh * 0.6 + 1.2 * hh * (k + r.uniform(0.2, 0.8)) / 5
            d.line((*pt(-hw * 0.7, v), *pt(hw * 0.7, v + r.uniform(-2, 2))), fill=P.rgb8(c * 0.8) + (150,),
                   width=1)
        _composite(cv, lay)
        m = Image.new("L", (cv.w, cv.h), 0)
        ImageDraw.Draw(m).polygon(quad, fill=255)
        cv.hgt = np.maximum(cv.hgt, np.asarray(m, np.float32) / 255.0 * 0.35)
    return f


def lay_lacing(sv0, sv1, width, col, n=5, eyelet=BRASS, su0=0.0, cord=0.012):
    """Criss-cross lacing between two eyelet rows (su0 +- width/2) from sv0 to sv1 (studs from the bottom)."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        e = P.rgb8(P.hexf(eyelet))

        def draw(d):
            ys = [sv0 + (sv1 - sv0) * k / n for k in range(n + 1)]
            lw = max(2, int(cord * cv.ppu))
            for k in range(n):
                for s in (-1, 1):
                    d.line((*cv.px(su0 + s * width / 2, ys[k]), *cv.px(su0 - s * width / 2, ys[k + 1])),
                           fill=P.rgb8(P.hexf(col) * 0.55), width=lw + 2)
                    d.line((*cv.px(su0 + s * width / 2, ys[k]), *cv.px(su0 - s * width / 2, ys[k + 1])),
                           fill=c, width=lw)
            for y in ys:
                for s in (-1, 1):
                    x, yy = cv.px(su0 + s * width / 2, y)
                    rr = 0.014 * cv.ppu
                    d.ellipse((x - rr, yy - rr, x + rr, yy + rr), fill=e)
                    d.ellipse((x - rr * 0.45, yy - rr * 0.45, x + rr * 0.45, yy + rr * 0.45), fill=(30, 22, 16))
        cv.overlay(draw, relief=0.5)
    return f


def emblem(d, x, y, r, col, dark, star=True):
    """The academy emblem: an open book (two curved pages, a spine, text lines) under a four-point star."""
    lw = max(1, int(r * 0.07))
    for s in (-1, 1):
        pts = [(x, y + r * 0.10), (x + s * r * 0.95, y - r * 0.05), (x + s * r * 0.95, y + r * 0.62),
               (x, y + r * 0.72)]
        d.polygon(pts, fill=col)
        d.line(pts + [pts[0]], fill=dark, width=lw)
        for k in range(3):
            yy = y + r * (0.22 + 0.14 * k)
            d.line((x + s * r * 0.18, yy + r * 0.02, x + s * r * 0.75, yy - r * 0.04), fill=dark,
                   width=max(1, lw // 2))
    d.line((x, y + r * 0.08, x, y + r * 0.74), fill=dark, width=lw)
    if star:
        d.polygon(P.star_pts(x, y - r * 0.48, r * 0.42, 4, 0.30, -90), fill=col)
        d.polygon(P.star_pts(x, y - r * 0.48, r * 0.42, 4, 0.30, -90), outline=dark)


def lay_emblem(su, sv, r, col, dark, ground=None, ring=None):
    def f(cv):
        c, dk = P.rgb8(P.hexf(col)), P.rgb8(P.hexf(dark))

        def draw(d):
            x, y = cv.px(su, sv)
            R = r * cv.ppu
            if ground:
                d.ellipse((x - R * 1.25, y - R * 1.25, x + R * 1.25, y + R * 1.25), fill=P.rgb8(P.hexf(ground)))
            if ring:
                w = max(2, int(R * 0.08))
                d.ellipse((x - R * 1.18, y - R * 1.18, x + R * 1.18, y + R * 1.18), outline=P.rgb8(P.hexf(ring)),
                          width=w)
            emblem(d, x, y + R * 0.05, R * 0.85, c, dk)
        cv.overlay(draw, relief=0.6)
    return f


def cells(fn):
    """Draws fn(d, x, y, r) centred in each of a solid's 6 box-projection cells (3 x 2)."""
    def f(cv):
        def draw(d):
            cw, ch = cv.w / 3.0, cv.h / 2.0
            for k in range(6):
                fn(d, (k % 3 + 0.5) * cw, (k // 3 + 0.5) * ch, 0.40 * min(cw, ch))
        cv.overlay(draw, relief=0.5)
    return f


def lay_scroll(seed=1, ribbon=None, ribbon_col=WAX, text=0.5):
    """A rolled sheet: the outer edge of the sheet running along the roll (a dark line with a shadow), faint
    writing showing through near it, darker aged ends, an optional ribbon band (sv fraction) with a bow."""
    def f(cv):
        r = random.Random(seed)
        cv.mul(1 - 0.22 * (np.clip(np.abs(cv.V - 0.5) * 2 - 0.75, 0, 1) / 0.25))
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng)
        cv.mul(1 + 0.06 * n)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        ex = r.uniform(0.2, 0.8) * cv.w
        d.line((ex, 0, ex + r.uniform(-4, 4), cv.h), fill=(70, 52, 34, 200), width=max(1, int(0.008 * cv.ppu)))
        for k in range(6):
            d.line((ex + k, 0, ex + k, cv.h), fill=(60, 44, 30, int(70 * (1 - k / 6))), width=1)
        ink = P.rgb8(P.hexf(INK))
        for k in range(int(cv.H / 0.035)):
            if r.random() > text:
                continue
            y = (k + 0.5) * cv.h / max(1, int(cv.H / 0.035))
            x0 = ex - r.uniform(0.25, 0.6) * cv.w * 0.25
            d.line((x0, y, ex - 3, y + r.uniform(-1, 1)), fill=ink + (55,), width=1)
        if ribbon is not None:
            rc = P.rgb8(P.hexf(ribbon_col))
            y = (1 - ribbon) * cv.h
            bw = max(3, int(0.05 * cv.ppu))
            d.rectangle((0, y - bw / 2, cv.w, y + bw / 2), fill=rc + (255,))
            d.line((0, y - bw / 2, cv.w, y - bw / 2), fill=P.rgb8(P.hexf(ribbon_col) * 0.6) + (255,), width=1)
            bx = ex + cv.w * 0.25
            for s in (-1, 1):
                d.polygon([(bx, y), (bx + s * bw * 1.6, y - bw * 1.1), (bx + s * bw * 1.6, y + bw * 1.1)],
                          fill=rc + (255,))
            d.line((bx, y, bx + bw * 0.6, y + bw * 3.0), fill=rc + (255,), width=max(1, bw // 2))
        _composite(cv, lay)
    return f


def lay_hand(seed=1, step=0.045, margin=0.08, doodle=True, cross=1, col=INK, alpha=190):
    """Handwriting: rows of wobbly ink lines of varied length (a ragged right edge), a struck-out word, a small
    diagram (a circle with a star) and an ink blot."""
    def f(cv):
        r = random.Random(seed)
        ink = P.rgb8(P.hexf(col))
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        rows = int((cv.H - 2 * margin) / step)
        for k in range(rows):
            sv = cv.H - margin - k * step
            x0 = -cv.W / 2 + margin + (0.04 if k == 0 else 0.0)
            x1 = cv.W / 2 - margin - r.uniform(0.0, 0.35) * cv.W * 0.5
            pts = []
            su = x0
            while su < x1:
                pts.append(cv.px(su, sv + r.uniform(-0.004, 0.004)))
                su += 0.012
            if len(pts) > 1:
                gap = r.randint(3, 8)
                for q in range(0, len(pts) - 1):
                    if (q // gap) % 4 != 3:
                        d.line((*pts[q], *pts[q + 1]), fill=ink + (alpha,), width=max(1, int(0.006 * cv.ppu)))
            if cross and k == rows // 2:
                a, b = cv.px(x0 + 0.1, sv + 0.004), cv.px(x0 + 0.3, sv - 0.004)
                d.line((*a, *b), fill=ink + (alpha,), width=max(1, int(0.01 * cv.ppu)))
        if doodle:
            x, y = cv.px(cv.W * 0.22, cv.H * 0.28)
            R = 0.07 * cv.ppu
            d.ellipse((x - R, y - R, x + R, y + R), outline=ink + (alpha,), width=max(1, int(0.006 * cv.ppu)))
            d.polygon(P.star_pts(x, y, R * 0.8, 5, 0.42), outline=ink + (alpha,))
        _composite(cv, lay)
    return f


def lay_wax_seal():
    def f(cv):
        def fn(d, x, y, r):
            d.ellipse((x - r * 0.82, y - r * 0.82, x + r * 0.82, y + r * 0.82), outline=(96, 30, 22), width=max(1, int(r * 0.12)))
            emblem(d, x, y, r * 0.45, (190, 92, 66), (90, 28, 20), star=False)
        cells(fn)(cv)
    return f


def engrave_runes(enamel=BORDO_D):
    """The runic bracelet (rows round the wrist): brass rims, an enamel band with brass runes of varied size."""
    def f(cv):
        v = cv.V
        m = ((v > 0.22) & (v < 0.78))[..., None]
        en = P.hexf(enamel) * (0.85 + 0.25 * np.sin(np.clip((v - 0.22) / 0.56, 0, 1) * math.pi))[..., None]
        cv.img = np.where(m, en, cv.img)
        c = P.rgb8(P.hexf(BRASS_L))
        r = random.Random(5)

        def draw(d):
            for y in (0.22, 0.78):
                d.line((0, cv.h * (1 - y), cv.w, cv.h * (1 - y)), fill=c, width=max(2, int(0.012 * cv.ppu)))
            x = r.uniform(0.02, 0.06) * cv.w
            k = 0
            while x < cv.w * 0.97:
                s = r.uniform(0.15, 0.24)
                P.rune(d, x, cv.h * 0.5, cv.h * s, c, r.randint(0, 5))
                x += cv.w * r.uniform(0.07, 0.12)
                k += 1
        cv.overlay(draw, relief=0.6)
    return f


def lay_badge(enamel):
    def f(cv):
        def fn(d, x, y, r):
            d.ellipse((x - r, y - r * 1.05, x + r, y + r * 0.95), fill=P.rgb8(P.hexf(enamel)))
            emblem(d, x, y + r * 0.08, r * 0.68, P.rgb8(P.hexf(BRASS_L)), P.rgb8(P.hexf(BRASS_D) * 0.6))
        cells(fn)(cv)
    return f


def lay_quill():
    """The quill's vane: a darker barred feather (brown-grey bars, a pale tip), the rachis down the middle."""
    def f(cv):
        u = cv.U
        bars = np.sin(cv.sv * 2 * math.pi / 0.06 + 3 * np.abs(cv.su)) * 0.5 + 0.5
        cv.mul(0.82 + 0.25 * bars)
        tip = np.clip((cv.V - 0.75) / 0.25, 0, 1)
        cv.img = cv.img * (1 - 0.5 * tip[..., None]) + P.hexf(PARCH_L)[None, None, :] * 0.5 * tip[..., None]
        rach = np.exp(-((u - 0.5) / 0.03) ** 2)
        cv.img = cv.img * (1 - 0.6 * rach[..., None]) + P.hexf(PARCH_L)[None, None, :] * 0.6 * rach[..., None]
        bar = np.sin((cv.sv + np.abs(cv.su) * 1.2) * 2 * math.pi / 0.025)
        cv.mul(1 + 0.08 * bar)
    return f


def lay_scuffs(amount=0.12, seed=3, col=None):
    """Leather scuffs: lighter rubbed patches and short scratches."""
    def f(cv):
        lay_ash_dust(amount, seed, 0.3, col or LEATHER_L)(cv)
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(int(cv.W * cv.H * 40) + 2):
            x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
            ln = r.uniform(0.02, 0.06) * cv.ppu
            t = r.uniform(0, math.pi)
            d.line((x, y, x + math.cos(t) * ln, y + math.sin(t) * ln), fill=(150, 120, 92, 90), width=1)
        _composite(cv, lay)
    return f


# ---------------------------------------------------------------------------------------------------------------
# tunic skirt shape (body B v3: knee -1.02; the hem at the knee, an A-line flare)

SK_Z = [0.56, 0.24, -0.08, -0.40, -0.70, -0.98]
SK_A = [0.700, 0.742, 0.806, 0.884, 0.960, 1.030]
SK_B = [0.442, 0.472, 0.520, 0.578, 0.632, 0.680]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04]
SK_G = [2.0, 2.5, 3.5, 6.0, 10.0, 14.0]  # the small front slit (degrees each side)
SK_AMP = [0.0, 0.006, 0.014, 0.024, 0.034, 0.042]
SK_N = 2.3
LOWER = 0.7


def skirt_at(z):
    zs = SK_Z[::-1]
    return tuple(interp(z, zs, L[::-1]) for L in (SK_A, SK_B, SK_CY, SK_AMP))


def on_skirt(t_deg, z, out=0.0):
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t_deg), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


def w_skirt(p, band=0.3, lower=LOWER, soft=0.3, front_keep=False):
    """Popielny v4's skirt weights: the thigh's pull on the front and side panels softened (the rest goes to the
    LowerTorso), a wide left/right blend; front_keep: the strip over the striding foot keeps the full leg weight."""
    r = math.hypot(p.x, p.y) or 1.0
    k = soft * (1.0 - ss(0.2, 0.7, p.y / r))
    if front_keep:
        k *= ss(0.55, 0.85, abs(p.x) / r)
    w = w_trunk(p, max(band, 0.42), lower * (1 - k))
    out, moved = {}, 0.0
    for b, v in w.items():
        if "Leg" in b:
            out[b] = v * (1 - k)
            moved += v * k
        else:
            out[b] = v
    if moved > 0:
        out["LowerTorso"] = out.get("LowerTorso", 0.0) + moved
    return out


def skirt_back(p):
    return ss(0.0, 0.6, p.y / max(1e-3, math.hypot(p.x, p.y)))


def skirt_like(p):
    return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER, 0.3 + 0.32 * ss(-0.5, -1.4, p.z))


def skirt_w(p):
    """The tunic's skirt: like skirt_like, but the front strip keeps the full thigh weight (the short skirt lies on
    the striding thigh; with the softened pull the run's +46 deg thigh came through it)."""
    return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER, 0.3 + 0.32 * ss(-0.5, -1.4, p.z), True)


def torso_w(p):
    return {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}


# ---------------------------------------------------------------------------------------------------------------
# L1 shirt, shirt sleeves, trousers


def shirt():
    pcs = []
    prof = [(0.36, 0.700, 0.420, 0.0, 2.5), (0.62, 0.656, 0.405, 0.0, 2.45), (0.95, 0.748, 0.430, -0.012, 2.4),
            (1.26, 0.858, 0.446, -0.02, 2.4), (1.47, 0.878, 0.424, -0.01, 2.4), (1.625, 0.794, 0.384, 0.0, 2.35),
            (1.745, 0.624, 0.326, 0.01, 2.25), (1.84, 0.454, 0.284, 0.01, 2.1), (1.90, 0.300, 0.258, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("shirt_torso", "L1_Spodnia", "linen", "shirt", torso_w, rows=rows, closed=True))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # a gathered shirt sleeve from inside the tunic's bell sleeve to a buttoned cuff at the wrist (pivot 0.08)
        # with a small ruffle; puffed over the forearm (not a tube)
        prof = [(-0.07, 0.200, 0.262), (-0.035, 0.176, 0.236), (0.0, 0.168, 0.226), (0.06, 0.170, 0.226),
                (0.11, 0.192, 0.232), (0.22, 0.208, 0.236), (0.36, 0.214, 0.232), (0.50, 0.210, 0.222)]
        c = [Vector((sx * 0.96, -0.01, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.2, 12) for cc, (z, a, b) in zip(c, prof)]
        ragged(rows[0], 0.0, 0.025, 61 if sx > 0 else 63, closed=True, spacing=(1.2, 2.2), width=(0.6, 1.2))
        rows, F = fold_rows(rows, c, [0.012, 0.004, 0.0, 0.0, 0.014, 0.016, 0.010, 0.0], 7,
                            phase=0.7 * sx)
        pcs.append(Piece("shirt_sleeve_" + side, "L1_Spodnia", "linen", "shirt_sleeve", w_arm(side),
                         rows=rows, closed=True, fold=F))
        prof = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.292, 0.292, 0.0),
                (-0.78, 0.306, 0.306, 0.0), (-0.52, 0.322, 0.322, 0.0), (-0.32, 0.330, 0.330, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Spodnia", "linen", "trousers_" + side, w_leg(side), rows=rows,
                         closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 tunic

SLEEVE_MOUTH = 0.40


def sleeve_centre(sx, z):
    return Vector((sx * (0.955 - 0.55 * max(0.0, z - 1.37) + 0.05 * ss(0.8, 0.15, z)), 0.0, z))


def sleeve_xa(z):
    return 0.215 + 0.055 * ss(0.85, 1.1, z) + 0.035 * ss(0.66, 0.44, z)


SLEEVE_PROF = [(SLEEVE_MOUTH, 0.334), (0.52, 0.316), (0.64, 0.294), (0.76, 0.272), (0.86, 0.274), (1.00, 0.288),
               (1.16, 0.288), (1.30, 0.278)]


def tunic():
    pcs = []
    # V neck: the front gap closes from 48 deg at the neck to a seam at the chest (the shirt's lacing shows)
    prof = [(0.36, 0.734, 0.454, 0.00, 2.45, 1.5), (0.62, 0.690, 0.440, 0.00, 2.45, 1.5),
            (0.95, 0.784, 0.464, -0.012, 2.45, 1.5), (1.18, 0.872, 0.474, -0.02, 2.5, 2.0),
            (1.36, 0.906, 0.468, -0.015, 2.5, 7.0), (1.52, 0.892, 0.446, -0.01, 2.5, 16.0),
            (1.66, 0.800, 0.404, 0.00, 2.4, 27.0), (1.76, 0.646, 0.354, 0.01, 2.3, 36.0),
            (1.84, 0.488, 0.314, 0.01, 2.1, 44.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 29, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("tunic_torso", "L2_Szata", "linen", "tunic_torso", torso_w, rows=rows, closed=False,
                     inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 41, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = fold_rows(rows, cents, amps, 11, phase=0.4, edge_fade=0.06, closed=False)
    # the hem: a touch longer at the back, a soft wave from the folds; the front corners rounded up
    n_ = len(rows[0])
    for i, p in enumerate(rows[0]):
        p.z += 0.03 * F[0][i] - 0.05 * ss(0.2, 0.8, p.y / max(1e-3, math.hypot(p.x, p.y)))
        e = min(i, n_ - 1 - i) / (n_ - 1)
        p.z += 0.10 * max(0.0, 1.0 - e / 0.08) ** 2
    pcs.append(Piece("tunic_skirt", "L2_Szata", "linen", "tunic_skirt", skirt_w, rows=rows, closed=False,
                     fold=F, double={"thick": 0.022, "style": "lining_tunic", "slot": "silk"},
                     inside=Vector((0, 0, -0.3))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(z, max(0.235, r * (1.0 - 0.15 * ss(0.80, 1.05, z)))) for z, r in SLEEVE_PROF]
        amps = [0.016, 0.016, 0.016, 0.010, 0.006, 0.014, 0.010, 0.006]
        c = [sleeve_centre(sx, z) for z, _ in prof]
        rows = [G.ring(cc, min(r, sleeve_xa(z)), r * 0.97, 2.1, 14) for cc, (z, r) in zip(c, prof)]
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 14))
            c.append(cc)
            amps.append(0.0)
        cap = Vector((sx * 0.84, 0, 1.685))
        rows, F = fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L2_Szata", "linen", "sleeve", w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, cap)))
        # the turned-back parchment cuff round the mouth (a little wider, so it lies on the sleeve)
        z0 = SLEEVE_MOUTH
        r0 = max(0.235, SLEEVE_PROF[0][1])
        cprof = [(z0 - 0.025, 0.020), (z0 - 0.018, 0.036), (z0 + 0.09, 0.032), (z0 + 0.12, 0.012)]
        rows = []
        for z, dr in cprof:
            cc = sleeve_centre(sx, z)
            r = r0 + dr - 0.012 * (z - z0) / 0.12
            rows.append(G.ring(cc, min(r, sleeve_xa(z0) + dr), r * 0.97, 2.1, 14))
        pcs.append(Piece("cuff_" + side, "L2_Szata", "linen", "cuff", w_arm(side), rows=rows, closed=True,
                         inside=sleeve_centre(sx, z0 + 0.05)))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 the three-tier academic collar

CAPE_PROF = [(0.90, 1.380, 0.700, 0.06), (1.16, 1.345, 0.690, 0.05), (1.28, 1.320, 0.686, 0.05),
             (1.42, 1.262, 0.668, 0.05), (1.56, 1.170, 0.640, 0.05), (1.68, 1.040, 0.598, 0.045),
             (1.77, 0.870, 0.548, 0.04), (1.84, 0.690, 0.488, 0.03), (1.90, 0.500, 0.420, 0.02),
             (1.96, 0.470, 0.405, 0.02)]
CAPE_N = 2.15


def cape_pt(t_deg, z, off=0.0):
    zs = [q[0] for q in CAPE_PROF]
    a = interp(z, zs, [q[1] for q in CAPE_PROF])
    b = interp(z, zs, [q[2] for q in CAPE_PROF])
    cy = interp(z, zs, [q[3] for q in CAPE_PROF])
    x, y = G.se(math.radians(t_deg), a + off, b + off, CAPE_N)
    return Vector((x, y + cy, z))


def tier_rows(C, R, g_top, g_hem, z_top, hem, off, spread=0.85):
    """Rows (ascending, rows[0] the hem) of a collar tier on the cape surface (+ off): columns from the left front
    edge round the back to the right front edge; each column runs from hem(t) up to z_top."""
    rows = []
    for j in range(R):
        s_ = j / (R - 1)
        g = lerp(g_hem, g_top, s_)
        row = []
        for i in range(C):
            t = -90.0 + g + (360.0 - 2 * g) * i / (C - 1)
            z = lerp(hem(t), z_top, s_ ** spread)
            row.append(cape_pt(t, z, off(s_) if callable(off) else off))
        rows.append(row)
    return rows


def hem_a(t):
    """Tier A (the short cape): at the chest in front, mid upper arm at the sides, longer at the back."""
    back = max(math.sin(math.radians(t)), 0.0)
    side = abs(math.cos(math.radians(t)))
    return 1.20 - 0.07 * side ** 2 - 0.20 * back ** 1.6


def hem_b(t):
    """Tier B (the parchment falling collar): to the upper chest; v1a/v2 a square academic flap down the back
    (|x| < ~0.52), v1b a rounded point."""
    back = math.sin(math.radians(t))
    side = abs(math.cos(math.radians(t)))
    z = 1.58 - 0.04 * side ** 2
    if green():
        return z - 0.30 * max(back, 0.0) ** 5
    x = abs(cape_pt(t, 1.45)[0])
    k = ss(0.66, 0.48, x) * ss(0.2, 0.5, back)
    return lerp(z, 1.26, k)


def cape_w():
    return w_shoulders(0.75)


def collar_tiers(hb):
    pcs = []
    wt = cape_w()
    # A: the short cape, well past the shoulders, open in front
    rows = tier_rows(41, 8, 26.0, 34.0, 1.92, hem_a, 0.0)
    cents = [Vector((0, 0.05, sum(q.z for q in r_) / len(r_))) for r_ in rows]
    rows, F = fold_rows(rows, cents, [0.026, 0.020, 0.012, 0.006, 0.0, 0.0, 0.0, 0.0], 9, phase=0.5,
                        edge_fade=0.06, closed=False)
    for i, q in enumerate(rows[0]):
        q.z += 0.02 * F[0][i]
    push_out_arms(rows, 0.35, z1=1.28, x=0.955)
    pcs.append(Piece("cape_a", "L3_Plaszcz", "velvet", "cape_a", wt, rows=rows, closed=False, fold=F,
                     double={"thick": 0.022, "style": "lining_cape", "slot": "silk", "density": 0.5},
                     inside=Vector((0, 0, 1.3))))
    # B: the parchment falling collar on top of A (0.04 out, a touch more at its hem)
    rows = tier_rows(45, 7, 30.0, 36.0, 1.95, hem_b, lambda s_: 0.05 - 0.012 * s_)
    push_out_arms(rows, 0.39, z1=1.28, x=0.955)
    cents = [Vector((0, 0.05, sum(q.z for q in r_) / len(r_))) for r_ in rows]
    rows, F = fold_rows(rows, cents, [0.010, 0.006, 0.0, 0.0, 0.0, 0.0, 0.0], 7, phase=1.3, edge_fade=0.08,
                        closed=False)
    pcs.append(Piece("cape_b", "L3_Plaszcz", "linen", "cape_b", wt, rows=rows, closed=False, fold=F,
                     double={"thick": 0.016, "style": "lining_b", "slot": "linen", "density": 0.4},
                     inside=Vector((0, 0, 1.4))))
    # C: a small stand collar round the neck, rolled a little outward at the top
    C, R = 25, 4
    rows = []
    for j, (z, a, b, flare) in enumerate(((1.90, 0.560, 0.470, 0.0), (1.95, 0.548, 0.462, 0.0),
                                          (2.01, 0.552, 0.468, 0.01), (2.05, 0.585, 0.500, 0.03))):
        rows.append(G.ring(Vector((0, 0.03, z)), a, b, 2.3, C, -90 + 30, 270 - 30))
    push_out_head(rows, hb, 0.05)
    pcs.append(Piece("collar_c", "L3_Plaszcz", "velvet", "collar_c", "UpperTorso", rows=rows, closed=False,
                     double={"thick": 0.018, "style": "lining_c", "slot": "silk"}, inside=Vector((0, 0.03, 1.98))))
    # the brass clasp pair on A's front edges with a short chain
    j = 5
    lft, rgt = pcs[0].rows[j][0], pcs[0].rows[j][-1]
    for nm, q in (("L", lft), ("R", rgt)):
        o = (Vector((q.x, q.y, 0)).normalized() * 0.4 + Vector((0, -1, 0))).normalized()
        c = q + o * 0.03
        prof = [(0.07, 0.0), (0.075, 0.012), (0.05, 0.026), (0.018, 0.034)]
        rws = G.lathe(c, o, prof, 10)
        pcs.append(Piece("clasp_" + nm, "L3_Plaszcz", "metal", "brass_plain", "UpperTorso", rows=rws, closed=True,
                         uvmode="norm", caps=(None, c + o * 0.036), share="clasp"))
    pcs += chain_tube(lft + Vector((0, -0.05, 0.0)), rgt + Vector((0, -0.05, 0.0)), Vector((0, -0.04, -0.10)),
                      "chain_clasp", layer="L3_Plaszcz", wire=0.012)
    return pcs, wt


# ---------------------------------------------------------------------------------------------------------------
# L4 belt, inkpot, notes, the strap and the scroll bag


def waist_pt(t, out=0.0, z=0.48):
    x, y = G.se(math.radians(t), 0.762 + out, 0.492 + out, 2.4)
    return Vector((x, y, z))


BUCKLE_T = -78.0


def belt():
    pcs = []
    C = 28
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        tilt = 0.02 * math.sin(math.radians(t) + 0.4)
        for k, (dr, dz) in enumerate(((-0.014, -0.062), (0.0, -0.066), (0.0, 0.066), (-0.014, 0.062))):
            rows[k].append(waist_pt(t, dr, 0.48 + dz + tilt))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", torso_w, rows=rows, closed=True,
                     inside=Vector((0, 0, 0.48))))
    o = outward(BUCKLE_T)
    c = waist_pt(BUCKLE_T, 0.022, 0.48 + 0.02 * math.sin(math.radians(BUCKLE_T) + 0.4))
    rot = G.mat_look(o)
    frame_ = [(-0.085, -0.075), (0.085, -0.075), (0.085, 0.075), (-0.085, 0.075)]
    v, f = G.prism(frame_, 0.024, c, rot, dome=0.008)
    pcs.append(Piece("buckle", "L4_Pas", "metal", "brass", torso_w, verts=v, faces=f, inside=c))
    # the tongue: past the buckle to the wearer's right, hanging down a little, a brass tip
    rows = []
    for k, t in enumerate((-92.0, -100.0, -107.0, -112.0)):
        mid = waist_pt(t, 0.03 - 0.004 * k, 0.48 - 0.035 * k * k * 0.5)
        rows.append([mid - Z * 0.045, mid + Z * 0.045])
    pcs.append(Piece("belt_tongue", "L4_Pas", "leather", "belt", torso_w,
                 rows=[[r_[0] for r_ in rows], [r_[1] for r_ in rows]], closed=False,
                 double={"thick": 0.01, "style": "belt", "slot": "leather", "density": 0.5},
                 inside=Vector((0, 0, 0.45))))
    return pcs


def inkpot():
    """A squat glass inkpot (dark ink) with a brass collar and cap in a leather cup hanging from the belt on the
    left front hip; a short quill stands in it."""
    t = -42.0
    o = outward(t)
    top = waist_pt(t, 0.12, 0.36)
    base = top - Z * 0.21
    wt = w_fixed(skirt_like(base + Z * 0.08))
    pcs = []
    prof = [(0.064, 0.0), (0.092, 0.025), (0.100, 0.10), (0.078, 0.15), (0.042, 0.168), (0.042, 0.185)]
    rows = G.lathe(base, Z, prof, 8)
    pcs.append(Piece("ink_glass", "L4_Pas", "glass", "ink_glass", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(base - Z * 0.004, None)))
    rows = G.lathe(base + Z * 0.185, Z, [(0.050, 0.0), (0.056, 0.012), (0.056, 0.045), (0.036, 0.058)], 8)
    pcs.append(Piece("ink_cap", "L4_Pas", "metal", "brass_plain", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(None, base + Z * 0.248)))
    rows = G.lathe(base - Z * 0.01, Z, [(0.076, 0.0), (0.106, 0.025), (0.110, 0.09), (0.108, 0.10)], 8)
    pcs.append(Piece("ink_cup", "L4_Pas", "leather", "strap", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(base - Z * 0.012, None), inside=base + Z * 0.04))
    for s in (-1, 1):
        sd = Z.cross(o).normalized() * s
        path = [base + Z * 0.085 + sd * 0.105 + o * 0.01, top + Z * 0.06 + sd * 0.05 + o * 0.03,
                waist_pt(t + s * 6, 0.02, 0.50)]
        pcs.append(Piece(f"ink_strap_{'a' if s > 0 else 'b'}", "L4_Pas", "leather", "strap", wt,
                         rows=G.tube_rows(path, 0.011, 4, closed_path=False), closed=True, uvmode="norm",
                         caps=(path[0], path[-1]), inside=path[1], share="ink_strap"))
    # the quill in the pot: a short shaft and a narrow vane leaning out
    d = (Z + o * 0.35 + Z.cross(o) * 0.15).normalized()
    q0 = base + Z * 0.23
    path = [q0, q0 + d * 0.12]
    pcs.append(Piece("ink_quill_shaft", "L4_Pas", "bone", "quill_shaft", wt,
                     rows=G.tube_rows(path, 0.008, 3, closed_path=False), closed=True, uvmode="norm",
                     caps=(None, None), inside=q0 + d * 0.06))
    pcs.append(feather(q0 + d * 0.10, d, o, 0.30, 0.055, "ink_quill", "L4_Pas", wt))
    return pcs


def feather(base, d, facing, ln, wd, name, layer, wt, curve=0.08):
    """A flat feather vane: an elongated leaf outline, curved a little, thickness 0.012."""
    side = d.cross(facing).normalized()
    nrm = side.cross(d).normalized()
    rows = []
    for k in range(7):
        s_ = k / 6
        w = wd * (math.sin(math.pi * min(1.0, s_ * 1.05)) ** 0.7) * (1.0 - 0.35 * s_) + 0.004
        c = base + d * (ln * s_) + nrm * (curve * ln * s_ * s_)
        rows.append([c - side * w * 0.6, c + nrm * 0.004, c + side * w])
    return Piece(name, layer, "linen", "quill", wt, rows=rows, closed=False,
                 double={"thick": 0.01, "style": "quill", "slot": "linen"}, inside=base - nrm * 0.1)


def note(c, up, facing, w, h, name, layer, wt, curl=0.02, rot=0.0, style="note"):
    """A sheet of paper: 3 x 4 grid, a soft curl at the free corners, double sided."""
    up = (Matrix.Rotation(math.radians(rot), 3, facing) @ up).normalized()
    side = up.cross(facing).normalized()
    rows = []
    for j in range(4):
        v = j / 3
        row = []
        for i in range(3):
            u = i / 2 - 0.5
            q = c + side * (u * w) + up * ((v - 0.5) * h) + facing * (curl * (abs(u) * 2) ** 2 * (1 - v) + 0.004)
            row.append(q)
        rows.append(row)
    return Piece(name, layer, "paper", style, wt, rows=rows, closed=False,
                 double={"thick": 0.006, "style": style + "_back", "slot": "paper", "density": 0.5},
                 inside=c - facing * 0.2)


def belt_notes():
    pcs = []
    for k, (t, rot, h, z) in enumerate(((-118.0, -7.0, 0.30, 0.30), (-130.0, 9.0, 0.26, 0.27))):
        o = outward(t)
        c = on_skirt(t, z, 0.025 + 0.012 * k)
        wt = w_fixed(skirt_like(c))
        pcs.append(note(c, Z, o, 0.20, h, f"note_belt_{k}", "L4_Pas", wt, 0.03, rot,
                        style="note" if k == 0 else "note2"))
    c = waist_pt(-124.0, 0.03, 0.47)
    o = outward(-124.0)
    rows = G.lathe(c, o, [(0.022, 0.0), (0.018, 0.012)], 6)
    pcs.append(Piece("note_pin", "L4_Pas", "metal", "brass_plain", torso_w, rows=rows, closed=True,
                     uvmode="norm", caps=(None, c + o * 0.018)))
    return pcs


# --- the bag on the back ------------------------------------------------------------------------------------------

BAG = {}


def bag_frame(off):
    """The bag's frame: bottom over the right back hip, top behind the left shoulder blade, leaning out at the
    top (the cape's back), pushed `off` studs out along its normal."""
    bot = Vector((0.18, 0.60, 0.50))
    top = Vector((0.42, 0.86, 1.34))
    u = (top - bot).normalized()
    n0 = Vector((0, 1, 0))
    s = u.cross(n0).normalized()
    n = s.cross(u).normalized()
    if n.y < 0:
        n, s = -n, -s
    c = (bot + top) / 2 + n * off
    return c, u, n, s, (top - bot).length


def bag(under):
    """A leather satchel on the back (0.50 x 0.20 x ~0.94), its flap thrown back down the outside with a brass
    buckle, six scrolls of different length, thickness and lean fanning out of the top past the left shoulder (two
    with wooden knobs, two tied with ribbons and wax seals), a half-unrolled map between them."""
    bvh = grid_bvh(under)
    W, D = 0.54, 0.24
    off = 0.0
    for _ in range(60):  # out along n until no bag corner is under the cloth (a ray outwards finds nothing)
        c, u, n, s, L = bag_frame(off)
        ok = True
        for a in (-0.5, 0.0, 0.5):
            for b in (-0.5, -0.25, 0.0, 0.25, 0.5):
                q = c + s * (a * W) + u * (b * L) - n * (D / 2)
                if bvh.ray_cast(q, n, 1.5)[0] is not None:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            break
        off += 0.01
    off += 0.015
    c, u, n, s, L = bag_frame(off)
    BAG.update(c=c, u=u, n=n, s=s, L=L, W=W, D=D)
    rot = G.mat_look(-n, u)  # local -y faces the body? no: the box is symmetric; up = u
    wt = "UpperTorso"
    pcs = []
    v, f = G.rounded_box(c, (W, D, L), 0.045, rot, 2)
    pcs.append(Piece("bag", "L4_Pas", "leather", "bag", wt, verts=v, faces=f, inside=c))
    # the flap thrown back over the outside, a little wider than the bag, rounded lower corners, the buckle
    fc = c + n * (D / 2 + 0.012) + u * (L * 0.18)
    v, f = G.rounded_box(fc, (W + 0.03, 0.022, L * 0.52), 0.012, rot, 1)
    pcs.append(Piece("bag_flap", "L4_Pas", "leather", "bag_flap", wt, verts=v, faces=f, inside=fc))
    bc = fc + n * 0.02 - u * (L * 0.18)
    v, f = G.prism([(-0.06, -0.05), (0.06, -0.05), (0.06, 0.05), (-0.06, 0.05)], 0.018, bc, G.mat_look(n, u),
                   dome=0.006)
    pcs.append(Piece("bag_buckle", "L4_Pas", "metal", "brass", wt, verts=v, faces=f, inside=bc))
    # a strap down the flap through the buckle
    rows = []
    for k in range(4):
        q = fc + n * 0.016 + u * (L * (0.26 - 0.22 * k))
        rows.append([q - s * 0.03, q + s * 0.03])
    pcs.append(Piece("bag_strap", "L4_Pas", "leather", "strap", wt,
                     rows=[[r_[0] for r_ in rows], [r_[1] for r_ in rows]], closed=False,
                     double={"thick": 0.008, "style": "strap", "slot": "leather", "density": 0.5}, inside=fc))
    top = c + u * (L / 2)
    # scrolls: (offset across s, offset along n, lean in the s-u plane deg (+ = to the wearer's left, out of the
    # outline), lean out deg, radius, length above the bag top, style, knobs)
    specs = [(-0.17, -0.04, -22.0, -16.0, 0.098, 1.22, "scroll_a", False),
             (-0.07, 0.05, -12.0, -14.0, 0.116, 1.66, "scroll_b", True),
             (0.02, -0.05, -4.0, -9.0, 0.094, 1.88, "map_case", False),
             (0.10, 0.04, 5.0, -1.0, 0.124, 1.30, "scroll_d", False),
             (0.18, -0.03, 12.0, 6.0, 0.090, 1.50, "scroll_e", True),
             (-0.22, 0.04, -34.0, -11.0, 0.100, 1.00, "scroll_f", False)]
    BAG["tips"] = []
    for k, (a, b, lean, out, r, ln, sty, knobs) in enumerate(specs):
        d = (Matrix.Rotation(math.radians(-lean), 3, n) @ u)
        d = (Matrix.Rotation(math.radians(out), 3, d.cross(n).normalized()) @ d).normalized()
        base = top + s * a + n * b - u * 0.22
        total = ln + 0.22
        prof = [(r * 0.97, 0.0), (r, 0.02), (r, total - 0.02), (r * 0.94, total)]
        rows = G.lathe(base, d, prof, 9 if r > 0.06 else 8, phase=17 * k)
        cap_top = base + d * total
        pcs.append(Piece(f"scroll_{k}", "L4_Pas", "leather" if sty == "map_case" else "paper", sty, wt, rows=rows,
                         closed=True, uvmode="norm", caps=(None, cap_top), inside=base + d * (total / 2)))
        if sty == "map_case":  # the map case's brass lid
            rws = G.lathe(cap_top - d * 0.06, d, [(r + 0.012, 0.0), (r + 0.016, 0.01), (r + 0.016, 0.07),
                                                  (r * 0.6, 0.085)], 9)
            pcs.append(Piece(f"scroll_lid_{k}", "L4_Pas", "metal", "brass", wt, rows=rws, closed=True,
                             uvmode="norm", caps=(None, cap_top + d * 0.09)))
        BAG["tips"].append(cap_top)
        if knobs:  # the roller's wooden knobs standing out of the paper at the top
            kb = cap_top
            rws = G.lathe(kb, d, [(0.022, -0.01), (0.026, 0.02), (0.036, 0.05), (0.03, 0.075), (0.012, 0.085)], 6)
            pcs.append(Piece(f"scroll_knob_{k}", "L4_Pas", "wood", "wood", wt, rows=rws, closed=True,
                             uvmode="norm", caps=(None, kb + d * 0.09), share="knob"))
        if sty in ("scroll_b", "scroll_d"):  # a wax seal hanging on the ribbon (the warm accent from behind)
            rv = 0.55 if sty == "scroll_b" else 0.62
            sp = base + d * (0.22 + ln * rv) + n * (r + 0.012) - u * 0.0
            sc = sp - u * 0.10 + n * 0.014
            o = (n + s * 0.15).normalized()
            outline = [(0.052 * math.cos(2 * math.pi * q / 10) * (1 + 0.08 * math.sin(3 * q)),
                        0.052 * math.sin(2 * math.pi * q / 10)) for q in range(10)]
            v, f = G.prism(outline, 0.016, sc, G.mat_look(o, u), dome=0.004)
            pcs.append(Piece(f"wax_{k}", "L4_Pas", "gem", "wax", wt, verts=v, faces=f, inside=sc, share="wax"))
            rows = [[sp - s * 0.012, sp + s * 0.012], [sc + u * 0.03 - s * 0.01, sc + u * 0.03 + s * 0.01]]
            pcs.append(Piece(f"wax_ribbon_{k}", "L4_Pas", "silk", "ribbon", wt, rows=rows[::-1], closed=False,
                             double={"thick": 0.004, "style": "ribbon", "slot": "silk", "density": 0.4},
                             inside=sp - n * 0.1, share=None))
    # the half-unrolled map: a curved sheet standing out of the bag between the scrolls
    mb = top + s * 0.02 + n * 0.0 - u * 0.15
    d = (Matrix.Rotation(math.radians(-8.0), 3, n) @ u).normalized()
    rows = []
    for j in range(5):
        v_ = j / 4
        row = []
        for i in range(4):
            uu = i / 3 - 0.5
            q = mb + d * (0.15 + 0.48 * v_) + s * (uu * 0.30) + n * (0.05 * math.cos(uu * math.pi) - 0.02
                                                                   + 0.04 * v_ * uu)
            row.append(q)
        rows.append(row)
    pcs.append(Piece("map", "L4_Pas", "paper", "map", wt, rows=rows, closed=False,
                     double={"thick": 0.006, "style": "map_back", "slot": "paper", "density": 0.5},
                     inside=mb - n * 0.3))
    return pcs


def strap_path(under, bag_top_l):
    """The bag's strap: from the bag's top left corner up the back, over the left shoulder (an arc of rays round
    the shoulder) and in a straight diagonal (seen from the front) across the chest to a brass ring on the belt at
    the right front hip. Every point is cast onto the outermost cloth and lifted 0.03; over the front panel's edge
    the strap stays taut (a running envelope, no step into the opening)."""
    bvh = grid_bvh(under)
    cs = Vector((0.58, 0.02, 1.40))

    def cast(p, d, lift=0.032):
        h = bvh.ray_cast(p + d * 2.0, -d, 4.0)
        return (h[0] + d * lift) if h[0] is not None else p

    pts = []
    # the arc over the shoulder: phi 25 (behind) .. 155 (in front), direction (0, cos, sin)
    arc = []
    for k in range(10):
        ph = math.radians(25 + 130 * k / 9)
        d = Vector((0.0, math.cos(ph), math.sin(ph)))
        x = 0.60 - 0.06 * math.sin(ph)
        arc.append(cast(Vector((x, cs.y, cs.z)) + d * 0.3, d))
    # back: from the bag's corner to the arc's start, cast from behind
    p0 = bag_top_l
    for k in range(4):
        t = k / 4
        q = p0.lerp(arc[0], t)
        pts.append(q if k == 0 else Vector((q.x, max(q.y, cast(q, Y).y), q.z)))
    pts += arc
    # front: a straight diagonal in x/z from the arc's end to the belt ring, cast from the front
    end = waist_pt(-118.0, 0.03, 0.53)
    f0 = arc[-1]
    front = []
    for k in range(1, 13):
        t = k / 12
        q = f0.lerp(end, t)
        front.append(cast(Vector((q.x, -0.2, q.z)), -Y))
    ys = [q.y for q in front]
    env = [min(ys[max(0, i - 2):i + 3]) for i in range(len(ys))]
    env = [(env[max(0, i - 1)] + env[i] + env[min(len(env) - 1, i + 1)]) / 3 for i in range(len(env))]
    for i, q in enumerate(front):
        q.y = min(env[i], ys[i])
    pts += front
    # one smoothing pass (positions), then make sure nothing sank under the cloth
    sm = [pts[0]] + [(pts[i - 1] + pts[i] * 2 + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
    return sm


def strap(under):
    pcs = []
    c, u, n, s, L = BAG["c"], BAG["u"], BAG["n"], BAG["s"], BAG["L"]
    tl = c + u * (L / 2 - 0.06) - s * (BAG["W"] / 2 + 0.01)
    path = strap_path(under, tl)
    rows = [[], []]
    for k, q in enumerate(path):
        tg = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        nrm = Vector((q.x, q.y, 0.35 if q.z > 1.7 else 0.0)).normalized()
        sd = tg.cross(nrm).normalized()
        rows[0].append(q - sd * 0.052)
        rows[1].append(q + sd * 0.052)

    def wt(p):
        if p.z > 1.0 or p.y > 0.3:
            return {"UpperTorso": 1.0}
        return torso_w(p)
    pcs.append(Piece("strap_main", "L4_Pas", "leather", "strap_wide", wt, rows=rows, closed=False,
                     double={"thick": 0.01, "style": "strap_wide", "slot": "leather", "density": 0.5},
                     inside=Vector((0, 0, 1.2))))
    # the brass ring on the belt and the short strap from the bag's bottom to the belt at the right back
    rc = waist_pt(-118.0, 0.04, 0.53)
    o = outward(-118.0)
    sd = Z.cross(o).normalized()
    ring = [rc + sd * (math.cos(2 * math.pi * q / 8) * 0.04) + Z * (math.sin(2 * math.pi * q / 8) * 0.04)
            for q in range(8)]
    pcs.append(Piece("strap_ring", "L4_Pas", "metal", "brass_plain", torso_w, rows=G.tube_rows(ring, 0.011, 4),
                     closed=True, uvmode="norm", inside=rc))
    bb = c - u * (L / 2 - 0.05)
    wb = waist_pt(78.0, 0.02, 0.50)
    mid = (bb + wb) / 2 + Vector((-0.06, 0.06, 0))
    rows = [[], []]
    for q in (wb, mid, bb):
        rows[0].append(q - Z * 0.035)
        rows[1].append(q + Z * 0.035)
    pcs.append(Piece("strap_back", "L4_Pas", "leather", "strap", "UpperTorso", rows=rows, closed=False,
                     double={"thick": 0.008, "style": "strap", "slot": "leather", "density": 0.5},
                     inside=Vector((0, 0, 0.5))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 badge, bracelet, cape note, quill


def badge():
    t = -66.0
    q = cape_pt(t, 1.34, 0.03)
    o = (Vector((q.x, q.y, 0)).normalized() * 0.5 + Vector((0, -1, 0.15))).normalized()
    if o.y > -0.7:
        o = Vector((o.x * 0.6, -0.8, o.z)).normalized()
    shield = [(-0.10, 0.08), (0.10, 0.08), (0.10, -0.02), (0.06, -0.09), (0.0, -0.125), (-0.06, -0.09),
              (-0.10, -0.02)]
    shield = [(x * 1.4, z * 1.4) for x, z in shield]
    c = q + o * 0.022
    v, f = G.prism(shield, 0.022, c, G.mat_look(o), dome=0.010)
    return [Piece("badge", "L5_Ozdoby", "metal", "badge", w_fixed({"UpperTorso": 1.0}), verts=v, faces=f,
                  inside=c)]


def cape_note():
    """A note pinned on the cape's right front, a little crooked, with a brass pin."""
    t = -118.0
    q = cape_pt(t, 1.34, 0.032)
    o = (Vector((q.x, q.y, 0)).normalized() * 0.4 + Vector((0, -1, 0.2))).normalized()
    pcs = [note(q, Z, o, 0.17, 0.21, "note_cape", "L5_Ozdoby", "UpperTorso", 0.02, 11.0, style="note3")]
    pc = q + o * 0.012 + Z * 0.08
    rows = G.lathe(pc, o, [(0.02, 0.0), (0.016, 0.01)], 6)
    pcs.append(Piece("note_cape_pin", "L5_Ozdoby", "metal", "brass_plain", "UpperTorso", rows=rows, closed=True,
                     uvmode="norm", caps=(None, pc + o * 0.016), share="pin"))
    return pcs


def bracelet(body):
    sd, sx = "Right", -1.0
    cc = Vector((sx * 0.96, -0.01, 0.02))
    rows = [G.ring(cc + Z * dz, a, b, 2.4, 14) for dz, a, b in
            ((-0.035, 0.186, 0.244), (-0.03, 0.198, 0.256), (0.03, 0.198, 0.256), (0.035, 0.186, 0.244))]
    fr = K.pose_frames(body, (sd + "LowerArm", sd + "Hand"))
    K.push_out_body(rows, fr, w_fixed({sd + "LowerArm": 1.0}),
                    lambda q: Vector((q.x - cc.x, q.y - cc.y, 0)).normalized(), reach=0.06, tol=0.01)
    return [Piece("bracelet", "L5_Ozdoby", "metal", "bracelet", sd + "LowerArm", rows=rows, closed=True,
                  inside=cc)]


def quill(hb):
    """The quill behind the right ear: a rigid head accessory (weights Head), the shaft tucked against the head
    over the ear, the vane rising up and back past the head's outline (seen from behind)."""
    th = 165.0  # -90 = the face; 180 = the wearer's right; > 180 behind
    z = 2.40
    d0 = Vector((math.cos(math.radians(th)), math.sin(math.radians(th)), 0.0))
    hit = hb.ray_cast(Vector((0, 0, z)), d0, 3.0)
    hr = (hit[0] - Vector((0, 0, z))).length if hit[0] is not None else 0.62
    base = Vector((0, 0, z)) + d0 * (hr + 0.03)
    d = (Z * 0.86 + d0 * 0.22 + Vector((0, 0.42, 0))).normalized()
    facing = d0
    pcs = []
    path = [base - d * 0.16, base, base + d * 0.12]
    pcs.append(Piece("quill_shaft", "L5_Pioro", "bone", "quill_shaft", "Head",
                     rows=G.tube_rows(path, 0.012, 4, closed_path=False), closed=True, uvmode="norm",
                     caps=(path[0], None), inside=base))
    pcs.append(feather(base + d * 0.08, d, facing, 0.70, 0.085, "quill_vane", "L5_Pioro", "Head", 0.10))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 laced boots


def boots():
    pcs = []
    g = cialo_b.GROUND
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cx = sx * (a.x + 0.01)
        rows = []
        for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
            sec = cialo_b.boot_section(0.0, a.y + y, g + zb - 0.012, g + zs + 0.01, g + zt + 0.024, w + 0.022)
            row = [Vector((cx + q.x, q.y, q.z)) for q in sec]
            for q in row:
                dx, dy = q.x - sx * a.x, q.y - (a.y + 0.025)
                dd = math.hypot(dx, dy)
                rb = interp(q.z, [g + 0.2, a.z + 0.12, a.z + 0.135, a.z + 0.235], [0.215, 0.25, 0.28, 0.287]) + 0.016
                if q.z > g + 0.17 and dd < rb:
                    k = rb / max(dd, 1e-3)
                    q.x, q.y = sx * a.x + dx * k, a.y + 0.025 + dy * k
            rows.append(row)
        tip = Vector((cx, a.y + cialo_b.BOOT_TIP[0] - 0.024, g + cialo_b.BOOT_TIP[1] + 0.01))
        heel = Vector((cx, a.y + 0.275 + 0.024, g + 0.13))
        pcs.append(Piece("boot_" + side, "L6_Buty", "leather", "boot", w_foot(side), rows=rows, closed=True,
                         caps=(heel, tip), inside=Vector((cx, a.y - 0.1, g + 0.15))))
        # the laced shaft to mid-calf (laces painted down the front), a soft turned cuff on top
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.274, 0.282), (a.z + 0.14, 0.296, 0.304),
                (-1.66, 0.300, 0.306), (-1.50, 0.306, 0.312), (-1.42, 0.310, 0.316)]
        rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
        pcs.append(Piece("boot_shaft_" + side, "L6_Buty", "leather", "boot_shaft", w_foot(side), rows=rows,
                         closed=True, inside=Vector((sc.x, sc.y, a.z + 0.2))))
        r = random.Random(71 if sx > 0 else 73)
        rows = []
        for z, dr in ((-1.47, 0.018), (-1.462, 0.034), (-1.36, 0.032), (-1.345, 0.012)):
            rw = []
            for q in range(12):
                t = 2 * math.pi * q / 12 + math.pi / 2
                w = 0.006 * math.sin(3 * t + sx) + (r.uniform(-0.006, 0.006) if 0 < dr < 0.03 else 0.0)
                zz = z - (0.03 * max(0.0, math.cos(t - math.pi * 1.5)) ** 3 if z < -1.4 else
                          0.02 * max(0.0, math.cos(t - math.pi * 1.5)) ** 3)
                rw.append(Vector((sc.x + math.cos(t) * (0.310 + dr + w), sc.y + math.sin(t) * (0.316 + dr + w), zz)))
            rows.append(rw)
        pcs.append(Piece("boot_cuff_" + side, "L6_Buty", "leather", "boot_cuff", side + "LowerLeg", rows=rows,
                         closed=True, inside=Vector((sc.x, sc.y, -1.41))))
        # the bow at the top of the lacing (front): two loops and two hanging ends
        fr = Vector((sc.x, sc.y - 0.33, -1.50))
        for k, s_ in enumerate((-1, 1)):
            loop = [fr + Vector((s_ * (0.035 + 0.03 * math.cos(2 * math.pi * q / 6)), -0.008,
                                 0.012 + 0.025 * math.sin(2 * math.pi * q / 6))) for q in range(6)]
            pcs.append(Piece(f"lace_loop_{side}_{k}", "L6_Buty", "leather", "lace", side + "LowerLeg",
                             rows=G.tube_rows(loop, 0.008, 3), closed=True, uvmode="norm",
                             inside=fr + Vector((s_ * 0.035, 0, 0.012)), share="lace"))
            end = [fr, fr + Vector((s_ * 0.025, -0.012, -0.07)), fr + Vector((s_ * 0.03 + 0.01, -0.006, -0.12))]
            pcs.append(Piece(f"lace_end_{side}_{k}", "L6_Buty", "leather", "lace", side + "LowerLeg",
                             rows=G.tube_rows(end, 0.007, 3, closed_path=False), closed=True, uvmode="norm",
                             caps=(None, end[-1]), inside=end[1], share="lace"))
    return pcs
def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = True
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    sty = styles(variant)
    if True:  # wool, not velvet: the render's sheen caught the blue sky and read navy (Roblox has no sheen)
        for p in pcs:
            if p.slot == "velvet":
                p.slot = "linen"
        K.SLOT_PROPS["silk"] = (0.5, 0.0, 0.1, 0.0)
    K.CFG.update({"bg": pal()["main_d"], "shadow_prefixes": ("chain_", "clasp_", "badge", "ink", "note", "quill", "buckle"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Szata", "L3_Plaszcz", "L4_Pas"),
                  "glow_col": (1.0, 0.62, 0.30),
                  "title_roblox": f"Uczen Akademii {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    if True:  # embroidery light can push a channel past 1: the cloth's soft knee
        mx = albedo.max(axis=2, keepdims=True)
        albedo = albedo * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"ua_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"ua_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"ua_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"ua_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    os.makedirs(out, exist_ok=True)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm_img = bpy.data.images.load(npath)
    nrm_img.colorspace_settings.name = "Non-Color"
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles per layer {tris}  total {total}")
    mr, em = K.property_maps(pcs, objs)
    mrpath = os.path.join(out, f"{variant}_mr.png")
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(mrpath)
    empath = os.path.join(out, "_em_black.png")
    Image.new("RGB", (K.PROP_SIZE, K.PROP_SIZE), (0, 0, 0)).save(empath)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is mr_img:
                n.image = bpy.data.images.load(mrpath)
                n.image.colorspace_settings.name = "Non-Color"
            elif n.type == "TEX_IMAGE" and n.image is em_img:
                n.image = bpy.data.images.load(empath)
    result_clip = K.check_clipping(body, objs) if check else {}
    K.bake_ao(objs, ao_img, 12 if fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    covered = ao < 0.999
    aoa = np.where(covered, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    soft = np.zeros_like(shade, dtype=bool)
    for p in pcs:  # the pale wool and the linings: a lighter AO (or it reads grey)
        if p.slot in ("linen", "silk", "fur") and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            soft[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = True
    shade = np.where(soft, 0.72 + 0.28 * np.clip(K.blur(aoa, 2.0), 0, 1) ** 0.8, shade)
    if True:  # the silk linings: light AO only (a full AO inside the skirts reads as a grey hole)
        ab = np.clip(K.blur(aoa, 3.0), 0, 1)
        for p in pcs:
            if p.double and p.double.get("style") in ("lining_tunic", "lining_cape", "lining_b", "lining_c") and p.rect_in is not None:
                x, y, w, h = [int(v) for v in p.rect_in]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.84 + 0.16 * ab[sl]
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"ua_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # GLB without the template head (the repo is public: no Roblox template meshes in it)
    glb = os.path.join(out, f"{variant}_uczen_akademii.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        if name != "Head":
            ob.select_set(True)
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    print(f"[{variant}] GLB {glb} {os.path.getsize(glb) / 1024:.0f} KB")
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    used = sum(r_[2] * r_[3] for r_ in rects)
    result = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs],
              "atlas_use": round(used / float(ATLAS * ATLAS), 3),
              "widths": K.silhouette_widths(objs), "widths_trunk": trunk_widths(objs)}
    if os.path.exists(empath):
        os.remove(empath)
    if check:
        result["clip"] = sum(result_clip.values())
        result["clip_by_pose"] = {pose: sum(v for k, v in result_clip.items() if k[0] == pose)
                                  for pose in ("rest", "walk", "run")}
        result["clip_groups"] = clip_groups(result_clip)
        print(f"[{variant}] clipping by group", result["clip_groups"])
        result["clip_pieces"] = {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in
                                 sorted(result_clip.items(), key=lambda kv: -kv[1])}
    neon = []
    if render:
        result["sheet"] = K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        if os.environ.get("MS_SHEET_ONLY"):  # quick look while iterating
            return result
        K.set_pose(body, "walk")
        result["close_back"] = K.closeup_render(out, f"{variant}_zblizenie_tyl.png", 160.0,
                                                 Vector((0, 0.3, 1.05)), 8.6)
        K.set_pose(body, "rest")
        if os.environ.get("MS_QUICK"):  # the sheet and the player's camera only
            result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                               "kamera gracza: zza plecow, 35 st., 35 studow, chod")
            return result
        result["close"] = K.closeup_render(out, f"{variant}_zblizenie.png")
        result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                           "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        result["player_front"] = K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                 "kamera gracza: z przodu, 35 st., 35 studow, chod")
        for ob in neon:  # only what a SurfaceAppearance has
            ob.hide_render = True
        result["roblox"] = K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def clip_groups(report):
    """v4: the clipping count split per pose into groups: the sleeve into the torso (the critic's v3 finding), the
    sleeve into its own arm, the garment torsos into the arms (armpit, under the sleeve), legs, the rest."""
    def group(piece, part):
        if piece.startswith("sleeve"):
            return "rekaw>tulow" if part in ("UpperTorso", "LowerTorso") else "rekaw>reka"
        if piece in ("tunic_torso", "shirt_torso"):
            return "tulow_stroju>ramie" if "Arm" in part else "tulow_stroju>tulow"
        if "Leg" in part or "Foot" in part or piece.startswith(("trousers", "tunic_skirt", "boot")):
            return "nogi_poly"
        return "inne"
    out = {}
    for (pose, piece, part), n in report.items():
        g = out.setdefault(pose, {})
        key = group(piece, part)
        g[key] = g.get(key, 0) + n
    return out


def trunk_widths(objs):
    """v3: the front silhouette without the arms (vertices mostly skinned to an arm or a hand are skipped): barki
    1.30-1.75, talia 0.40-0.60, dol below -1.6 (studs)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bands = {"barki": (1.30, 1.75), "talia": (0.40, 0.60), "dol": (-2.2, -1.6)}
    wmax = {k: 0.0 for k in bands}
    for ob in objs:
        arm_groups = {g.index for g in ob.vertex_groups if "Arm" in g.name or "Hand" in g.name}
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        src = ob.data.vertices
        for v in me.vertices:
            w_arm_ = sum(g.weight for g in src[v.index].groups if g.group in arm_groups) if v.index < len(src) else 0
            if w_arm_ > 0.5:
                continue
            q = ev.matrix_world @ v.co
            for k, (z0, z1) in bands.items():
                if z0 <= q.z <= z1:
                    wmax[k] = max(wmax[k], abs(q.x))
        ev.to_mesh_clear()
    return {k: round(2 * v, 3) for k, v in wmax.items()}




# ---------------------------------------------------------------------------------------------------------------
# styles


def styles(variant):
    pl = pal()
    M, MD, ML, th = pl["main"], pl["main_d"], pl["main_l"], pl["thread"]
    cap = lay_highlight_cap(0.90)
    st = {}
    wear_m = lay_ash_dust(0.10, 11, 0.3, ML)
    st["shirt"] = dict(col=PARCH, weave=0.04, slub=0.06, mottle=0.06, relief=0.4, density=0.55, layers=[
        lay_linen_folds(0.22, 0.07), lay_sewn_seams((-0.5, 0.5), 0.84, 1.04),
        lay_lacing(0.92 * 1.0, 1.42, 0.07, LEATHER_L, n=5, cord=0.010), cap])
    st["shirt_sleeve"] = dict(col=PARCH, weave=0.04, slub=0.06, mottle=0.06, fold_amount=0.30, relief=0.4,
                              ridge=0.4, layers=[
        lay_linen_folds(0.12, 0.08), lay_creases(6, 0.6, 21, 0.10),
        lay_band("bottom", 0.075, PARCH_D, LEATHER_L, motif="dots", motif_col=LEATHER, spacing=0.09, offset=0.02,
                 motif_size=0.30),
        lay_ink(5, 0.16, 23, (0.018, 0.04), alpha=(170, 225)), lay_ink(3, 0.5, 24, (0.012, 0.026), "bottom",
                                                                         alpha=(90, 140), smear=0.8), cap])
    st["trousers_Left"] = dict(col=TROUSER, weave=0.05, weave_period=0.028, diag=True, slub=0.0, mottle=0.07,
                               layers=[lay_sewn_seams((0.0,), 0.8, 1.08), lay_creases(4, 0.4, 25, 0.10),
                                       lay_patch(0.05, 0.62, 0.16, 0.15, "#5A4838", 27, -8.0),
                                       lay_hem_wear(0.4, 0.08, 29)])
    st["trousers_Right"] = dict(st["trousers_Left"], layers=[lay_sewn_seams((0.0,), 0.8, 1.08),
                                                             lay_creases(4, 0.4, 31, 0.10),
                                                             lay_hem_wear(0.4, 0.08, 33)])
    edge = [lay_band("edges", 0.05, MD, th, motif="dots", motif_col=th, spacing=0.07, motif_size=0.22, lines=1),
            lay_band("edges", 0.012, PARCH_D, PARCH_D, motif="dots", motif_col=PARCH_D, lines=0, spacing=1,
                     offset=0.055)]
    st["tunic_torso"] = dict(col=M, weave=0.03, slub=0.04, mottle=0.08, fold_amount=0.2, relief=0.5, ridge=0.5,
                             layers=[
        lay_linen_folds(0.34, 0.07), wear_m, lay_sewn_seams((-0.48, 0.48), 0.76, 1.12),
        lay_side_fold((-0.48, 0.48), top_frac=0.24), lay_creases(5, 0.3, 35, 0.12)] + edge + [
        lay_buttons_edge(BRASS, (0.30, 0.47, 0.66, 0.79), side=-1),
        lay_ink(2, 0.0, 37, (0.012, 0.03), "any", 0.6, alpha=(80, 130)),
        lay_band_shadows([], edges=0.06), cap])
    st["tunic_skirt"] = dict(col=M, weave=0.03, slub=0.04, mottle=0.08, fold_amount=0.34, relief=0.5, ridge=0.5,
                             layers=[
        lay_linen_folds(0.34, 0.07), wear_m,
        lay_gores(MD, (-0.62, -0.22, 0.22, 0.62)),
        lay_sewn_seams((-0.62, -0.22, 0.22, 0.62), 0.76, 1.12), lay_creases(9, 0.45, 39, 0.16),
        lay_side_fold((-0.62, 0.62), top_frac=0.0),
        lay_band("bottom", 0.09, MD, th, motif="diamonds", motif_col=th, spacing=0.13, offset=0.03,
                 motif_size=0.30),
        lay_band("bottom", 0.014, PARCH_D, PARCH_D, motif="dots", motif_col=PARCH_D, lines=0, spacing=1,
                 offset=0.135),
        lay_patch(-0.95, 0.30, 0.17, 0.14, ML, 41, 7.0, PARCH_L),
        lay_hem_wear(0.45, 0.10, 43), lay_frayed(45, 0.03)] + edge + [
        lay_band_shadows([(0.03, 0.12)], edges=0.06), cap])
    st["lining_tunic"] = dict(col=M, weave=0.02, slub=0.0, mottle=0.07, fold_amount=0.18, density=0.4,
                              edge_light=0.0, layers=[lay_hem_wear(0.3, 0.08, 47)])
    st["sleeve"] = dict(col=M, weave=0.03, slub=0.04, mottle=0.08, fold_amount=0.34, relief=0.5, ridge=0.5,
                        layers=[
        lay_linen_folds(0.26, 0.07), wear_m, lay_sewn_seams((0.0,), 0.76, 1.12), lay_creases(5, 0.35, 49, 0.12),
        lay_ink(2, 0.14, 51, (0.014, 0.03), alpha=(110, 170)), cap])
    st["cuff"] = dict(col=MD, weave=0.03, slub=0.04, mottle=0.08, fold_amount=0.0, relief=0.5, layers=[
        lay_band("top", 0.018, PARCH_D, PARCH_D, motif="dots", motif_col=PARCH_D, lines=0, spacing=1),
        lay_band("bottom", 0.026, PARCH, PARCH_D, motif="dots", motif_col=PARCH_D, lines=1, spacing=1),
        lay_ash_dust(0.10, 52, 0.2, ML),
        lay_sewn_seams((-0.7, 0.7), 0.86, 1.04), lay_ink(4, 0.12, 53, (0.012, 0.03), "any", alpha=(150, 210)),
        cap])
    st["cape_a"] = dict(col=M, weave=0.03, slub=0.04, mottle=0.09, fold_amount=0.30, relief=0.5, ridge=0.45,
                        layers=[
        lay_linen_folds(0.30, 0.07), lay_ash_dust(0.12, 55, 0.3, ML), lay_creases(10, 0.55, 57, 0.15),
        lay_sewn_seams((-0.55, 0.0, 0.55), 0.78, 1.1),
        lay_band("bottom", 0.075, MD, th, motif="diamonds", motif_col=th, spacing=0.12, offset=0.025,
                 motif_size=0.28),
        lay_band("bottom", 0.012, PARCH_D, PARCH_D, motif="dots", motif_col=PARCH_D, lines=0, spacing=1,
                 offset=0.105)] + edge + [lay_hem_wear(0.25, 0.08, 59),
                                          lay_band_shadows([(0.025, 0.10)], edges=0.06), cap])
    st["lining_cape"] = dict(col=PARCH_D, weave=0.03, slub=0.05, mottle=0.07, fold_amount=0.2, density=0.5,
                             edge_light=0.0, layers=[lay_linen_folds(0.2, 0.05)])
    b_layers = [lay_linen_folds(0.18, 0.06), lay_creases(7, 0.5, 61, 0.10),
                lay_band("bottom", 0.05, M, M, motif="dots", motif_col=M, lines=0, spacing=1, offset=0.03),
                lay_band("bottom", 0.012, M, M, motif="dots", motif_col=M, lines=0, spacing=1, offset=0.10),
                lay_band("edges", 0.04, M, M, motif="dots", motif_col=M, lines=0, spacing=1, offset=0.03),
                lay_sewn_seams((-0.8, 0.8), 0.86, 1.04), lay_ink(3, 0.0, 63, (0.012, 0.025), "any", 1.0,
                                                                alpha=(90, 150))]
    if not green():  # the academy emblem on the square back flap (su 0 = the middle of the back)
        b_layers.append(lay_emblem(0.13, 0.20, 0.15, BRASS_L, BRASS_D, ground=M, ring=BRASS))
    st["cape_b"] = dict(col=PARCH, weave=0.03, slub=0.06, mottle=0.06, fold_amount=0.2, relief=0.5, ridge=0.35,
                        layers=b_layers + [lay_hem_wear(0.12, 0.06, 65), cap])
    st["lining_b"] = dict(col=PARCH_D, weave=0.03, slub=0.05, mottle=0.06, fold_amount=0.0, density=0.4,
                          edge_light=0.0, layers=[])
    st["collar_c"] = dict(col=MD, weave=0.03, slub=0.03, mottle=0.08, fold_amount=0.0, relief=0.4, layers=[
        lay_band("top", 0.02, PARCH_D, PARCH_D, motif="dots", motif_col=PARCH_D, lines=0, spacing=1),
        lay_sewn_seams((-0.5, 0.5), 0.8, 1.08), lay_ash_dust(0.08, 67, 0.2, ML), cap])
    st["lining_c"] = dict(col=PARCH_D, weave=0.03, slub=0.0, mottle=0.06, fold_amount=0.0, edge_light=0.0,
                          layers=[])
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.18)
    st["brass_plain"] = dict(kind="brass", col=BRASS_L, patina=0.10)
    st["belt"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[lay_scuffs(0.10, 69)])
    st["strap"] = dict(kind="leather", col=LEATHER_D, stitch_rows=None, layers=[lay_scuffs(0.08, 71)])
    st["strap_wide"] = dict(kind="leather", col=LEATHER_L, stitch_rows=None, layers=[
        lay_scuffs(0.10, 73), lay_sewn_seams((-0.7, 0.7), 0.7, 1.15)])
    st["bag"] = dict(kind="leather", col=LEATHER_L, stitch_rows=None, density=1.1, layers=[
        lay_scuffs(0.16, 75), cells(lambda d, x, y, r: d.rectangle((x - r * 1.05, y - r * 1.05, x + r * 1.05,
                                                                       y + r * 1.05), outline=(30, 22, 16),
                                                                      width=max(1, int(r * 0.03))))])
    st["bag_flap"] = dict(kind="leather", col=LEATHER, stitch_rows=None, density=1.1, layers=[
        lay_scuffs(0.14, 77),
        cells(lambda d, x, y, r: d.rounded_rectangle((x - r * 1.0, y - r * 1.0, x + r * 1.0, y + r * 1.0),
                                                     radius=r * 0.25, outline=(150, 118, 84),
                                                     width=max(1, int(r * 0.025))))])
    st["boot"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[lay_scuffs(0.14, 79)])
    st["boot_shaft"] = dict(col=LEATHER, weave=0.0, slub=0.0, mottle=0.10, fold_amount=0.0, relief=0.4, layers=[
        lay_scuffs(0.12, 81), lay_creases(4, 0.25, 83, 0.12),
        lay_lacing(0.04, 0.62, 0.10, PARCH_D, n=6, eyelet=BRASS, cord=0.012),
        lay_sewn_seams((-0.35, 0.35), 0.72, 1.12)])
    st["boot_cuff"] = dict(kind="leather", col=LEATHER_L, stitch_rows=None, layers=[lay_scuffs(0.12, 85)])
    st["lace"] = dict(col=PARCH_D, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.0, layers=[])
    st["ink_glass"] = dict(kind="vial", liquid=INK, glass="#3A4048", cap=BRASS)
    st["wood"] = dict(col="#5A3D27", weave=0.0, slub=0.0, mottle=0.12, fold_amount=0.0, layers=[
        lay_lines_v(0.02, "#43301F", 0.004)])
    st["quill"] = dict(col="#6E6255", weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.0, edge_light=0.25,
                       density=1.4, layers=[lay_quill()])
    st["quill_shaft"] = dict(col=PARCH_L, weave=0.0, slub=0.0, mottle=0.04, fold_amount=0.0, layers=[])
    for k, (rib, col, txt) in enumerate(((None, WAX, 0.4), (0.55, WAX, 0.6), (0.4, M, 0.3), (0.62, WAX, 0.5),
                                         (0.7, PARCH_D, 0.4), (None, WAX, 0.6))):
        tint = ("#CDB98E", "#E2D5B4", "#C4AE82", "#D2BF95", "#E0D2AE", "#C2AA7C")[k]
        st["scroll_" + "abcdef"[k]] = dict(col=tint, weave=0.0, slub=0.02, mottle=0.06, fold_amount=0.0,
                                           edge_light=0.0, layers=[lay_scroll(91 + k, rib, col, txt)])
    st["map_case"] = dict(col=LEATHER_D, weave=0.0, slub=0.0, mottle=0.12, fold_amount=0.0, relief=0.4,
                          layers=[lay_scuffs(0.12, 89),
                                  lay_band("bottom", 0.05, BRASS_D, BRASS, motif="dots", motif_col=BRASS, lines=1,
                                           spacing=1, offset=0.30),
                                  lay_band("top", 0.05, BRASS_D, BRASS, motif="dots", motif_col=BRASS, lines=1,
                                           spacing=1, offset=0.30)])
    st["map"] = dict(col=PARCH_L, weave=0.0, slub=0.02, mottle=0.07, fold_amount=0.0, density=1.2, layers=[
        lay_map(93), lay_hand(95, 0.05, 0.06, False, 0, alpha=120)])
    st["map_back"] = dict(col=PARCH, weave=0.0, slub=0.02, mottle=0.07, fold_amount=0.0, density=0.6, layers=[])
    st["note"] = dict(col=PARCH_L, weave=0.0, slub=0.02, mottle=0.06, fold_amount=0.0, density=1.6, layers=[
        lay_hand(97), lay_ink(1, 0.0, 99, (0.012, 0.02), "any", 0.5, alpha=(170, 200))])
    st["note2"] = dict(col="#E0D3B0", weave=0.0, slub=0.02, mottle=0.06, fold_amount=0.0, density=1.6, layers=[
        lay_hand(101, 0.05, 0.05, False, 1)])
    st["note3"] = dict(col=PARCH_L, weave=0.0, slub=0.02, mottle=0.06, fold_amount=0.0, density=1.6, layers=[
        lay_hand(103, 0.04, 0.04, True, 0)])
    for k in ("note", "note2", "note3"):
        st[k + "_back"] = dict(col="#CFC2A0", weave=0.0, slub=0.02, mottle=0.06, fold_amount=0.0, density=0.5,
                               layers=[])
    st["wax"] = dict(col=WAX, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.0, edge_light=0.3, density=2.0,
                     layers=[lay_wax_seal()])
    st["ribbon"] = dict(col=WAX, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.0, layers=[])
    st["badge"] = dict(kind="brass", col=BRASS, patina=0.12, density=2.2, engrave=lay_badge(MD))
    st["bracelet"] = dict(kind="brass", col=BRASS, patina=0.15, density=1.4, engrave=engrave_runes(MD))
    st["chainlinks"] = dict(kind="brass", col=BRASS, patina=0.08, engrave=engrave_links(), density=0.6)
    return st


def lay_buttons_edge(col, svs, side=-1, inset=0.10):
    """Brass buttons along one front edge of the tunic's V (open arc: the edges are its ends), at irregular
    heights (fractions of the height), each with thread loops; button holes on the other edge."""
    def f(cv):
        def draw(d):
            for k, fv in enumerate(svs):
                sv = cv.H * fv
                half = cv.half_at(sv)
                for s, hole in ((side, False), (-side, True)):
                    x, y = cv.px(s * (half - inset), sv)
                    r = (0.028 + 0.004 * ((k * 7) % 3 - 1)) * cv.ppu
                    if hole:
                        d.line((x - r * 1.3, y, x + r * 1.3, y), fill=P.rgb8(P.hexf(LEATHER_D)),
                               width=max(2, int(r * 0.5)))
                        continue
                    d.ellipse((x - r * 1.2, y - r * 1.2, x + r * 1.2, y + r * 1.2), fill=P.rgb8(P.hexf(LEATHER_D)))
                    d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(col)))
                    d.ellipse((x - r * .45, y - r * .6, x, y - r * .1), fill=P.rgb8(P.hexf(BRASS_L) * 1.15))
        cv.overlay(draw, relief=0.6)
    return f


def lay_gores(col, fracs, width=0.18):
    """The skirt's gores: a wedge of the darker tone widening from the hip to the hem at each seam."""
    def f(cv):
        c = P.hexf(col)
        k = np.zeros((cv.h, cv.w), np.float32)
        for fr in fracs:
            w = width * (1.0 - cv.sv / max(1e-3, cv.H)) ** 1.2
            d = np.abs(cv.su - fr * cv.half) / np.maximum(w, 1e-3)
            k = np.maximum(k, np.clip(1.0 - d, 0, 1) > 0)
        k = k.astype(np.float32) * 0.7
        cv.img = cv.img * (1 - k[..., None]) + (cv.img * c / np.maximum(P.hexf(pal()["main"]), 1e-3)) * k[..., None]
    return f


def lay_map(seed=1):
    """The map: a coast line, two rivers, a few hill marks and a compass star in faded ink."""
    def f(cv):
        r = random.Random(seed)
        ink = P.rgb8(P.hexf(INK))
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        pts = []
        x = 0.0
        while x <= cv.w:
            pts.append((x, cv.h * (0.35 + 0.15 * math.sin(x / cv.w * 6.0)) + r.uniform(-4, 4)))
            x += cv.w / 30
        d.line(pts, fill=ink + (170,), width=max(1, int(0.008 * cv.ppu)))
        for k in range(2):
            x0 = cv.w * r.uniform(0.2, 0.8)
            q = [(x0 + r.uniform(-6, 6) + 8 * math.sin(t * 5), cv.h * (0.38 + t * 0.55)) for t in np.linspace(0, 1, 12)]
            d.line(q, fill=ink + (120,), width=1)
        for k in range(6):
            x, y = r.uniform(0.1, 0.9) * cv.w, r.uniform(0.5, 0.9) * cv.h
            s = 0.02 * cv.ppu
            d.line((x - s, y, x, y - s, x + s, y), fill=ink + (140,), width=1)
        x, y = cv.w * 0.78, cv.h * 0.2
        d.polygon(P.star_pts(x, y, 0.05 * cv.ppu, 4, 0.3), outline=ink + (180,))
        _composite(cv, lay)
    return f


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(variant, body):
    K.CFG["glow"] = []
    K.CFG["neon"] = []
    hb = head_bvh(body)
    pcs = shirt()
    tu = tunic()
    for p in tu:  # the sleeves' armpit out of the UpperTorso in every pose (Kaplan v4)
        if p.name.startswith("sleeve_"):
            sd = p.name.split("_")[1]
            fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
            sx = 1.0 if sd == "Left" else -1.0
            print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
    al = {p.name: p for p in pcs}
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for p in (al["shirt_torso"], tu[0]):
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                           lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
                                                           reach=0.16, tol=0.01))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        p = al["trousers_" + sd]
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        print(f"  {p.name}: points moved", K.push_out_body(
            p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12,
            tol=0.01))
        p = al["shirt_sleeve_" + sd]
        fr = K.pose_frames(body, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"))
        print(f"  {p.name}: points moved", K.push_out_body(
            p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(),
            reach=0.08, tol=0.01))
    sk = next(p for p in tu if p.name == "tunic_skirt")
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"))
    print(f"  {sk.name}: points moved", K.push_out_body(sk.rows, fr, sk.weights,
                                                        lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.2,
                                                        tol=0.036))  # the lining sits 0.022 inside
    pcs += tu
    bl = belt()
    pcs += bl
    tiers, wt = collar_tiers(hb)
    pcs += tiers
    pcs += inkpot()
    pcs += belt_notes()
    under = [p for p in tu + tiers + bl if p.kind == "grid" and not p.name.startswith(("sleeve", "cuff"))]
    pcs += bag(under)
    pcs += strap(under)
    pcs += boots()
    pcs += badge()
    pcs += cape_note()
    pcs += bracelet(body)
    pcs += quill(hb)
    return pcs


TITLES = {
    "v1a": "Uczen Akademii v1a - bordowa tunika do kolan, kolnierz w 3 warstwach (kapa, pergaminowy kolnierz z "
           "kwadratowa klapa i herbem, stojka), torba zwojow na plecach",
    "v1b": "Uczen Akademii v1b - butelkowa zielen, pergaminowy kolnierz z zaokraglonym szpicem, torba zwojow",
    "v2": "Uczen Akademii v2 - bordo + pergamin + braz + mosiadz; kolnierz 3 warstwy, torba zwojow nad lewym barkiem",
}

LAYER_NAMES = {"L1_Spodnia": "koszula lniana (sznurowanie), bufiaste rekawy z mankietem poplamionym atramentem, "
                             "welniane spodnie (cera na kolanie)",
               "L2_Szata": "tunika do kolan: dekolt V, guziki, spodnica w kształcie A z klinami, rekawy do lokcia "
                           "z wywinietym mankietem",
               "L3_Plaszcz": "kolnierz w 3 warstwach: krotka kapa poza barki, pergaminowy kolnierz (klapa z herbem "
                             "na plecach), stojka; mosiezna zapinka z lancuszkiem",
               "L4_Pas": "pas z klamra, kalamarz z piorem, 2 przypiete notatki, pas torby przez bark, torba ze "
                         "zwojami (6 zwojow, mapa, 2 pieczecie)",
               "L5_Ozdoby": "plakietka akademii, runiczna bransoleta, notatka przypieta do kapy",
               "L5_Pioro": "pioro za uchem (sztywna ozdoba glowy)",
               "L6_Buty": "sznurowane buty do pol lydki z wywinieciem i kokarda"}


def measurements(variant, r):
    def count(prefixes):
        return sum(1 for n in r["pieces"] if n.startswith(prefixes))
    return {
        "rzecz": "postac.uczen_akademii", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"welna akademii (tunika, kapa, stojka)": [pal()["main"], pal()["main_d"]],
                      "len pergaminowy (koszula, kolnierz, mankiety)": [PARCH, PARCH_D],
                      "skora ciemny braz (pas, torba, buty, pasek)": [LEATHER, LEATHER_L],
                      "welna spodni (braz)": TROUSER, "mosiadz (klamry, guziki, plakietka, bransoleta)": BRASS,
                      "papier (zwoje, notatki, mapa)": PARCH_L, "lak pieczeci (cieply akcent)": WAX},
        "akcesoria": {"torba ze zwojami na plecach": 1, "zwoje": count(("scroll_",)) - count(("scroll_knob",)),
                      "galki zwojow": count(("scroll_knob",)), "mapa w torbie": 1,
                      "pieczecie lakowe na wstazce": count(("wax_",)) - count(("wax_ribbon",)),
                      "kalamarz z piorem": 1, "pioro za uchem": 1, "runiczna bransoleta": 1,
                      "plakietka akademii": 1, "notatki przypiete": count(("note_belt", "note_cape")) - 1,
                      "pas z klamra i jezykiem": 1, "pas torby przez bark z kolkiem": 1,
                      "zapinka kapy z lancuszkiem": 1, "kokardy butow": 2,
                      "guziki (malowane)": 4},
        "neon_poza_warstwami": [], "pointlight": "brak",
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak", "wykorzystanie_atlasu": r.get("atlas_use")},
        "szerokosci_studs": r["widths"], "szerokosci_bez_rak_studs": r.get("widths_trunk"),
        "materialy_na_warstwe": 1, "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz 0.012 "
                                "studa), pozy rest, walk i run",
                      "rest": r.get("clip_by_pose", {}).get("rest"), "walk": r.get("clip_by_pose", {}).get("walk"),
                      "run": r.get("clip_by_pose", {}).get("run"), "grupy": r.get("clip_groups", {}),
                      "elementy": r.get("clip_pieces", {})},
    }


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v2")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    templates = args.templates.rstrip("/") + "/"
    vs = ["v1a", "v1b"] if args.variant == "both" else [args.variant]
    for v in vs:
        r = build_variant(v, templates, args.out, render=not args.no_render, fast=args.fast, check=not args.no_check)
        print(v, {k: r[k] for k in r if k not in ("pieces", "clip_pieces")})
        with open(os.path.join(args.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
