"""Outfit "Pielgrzym" (postac.pielgrzym): the Priest's starting outfit, a humble travelling pilgrim, on body B v3
(tools/postac/cialo_b.py).

Brief (Producent, R05): the signature is a travel hood (worn up, the face open, the hair hidden; a peak leaning back
reads from behind) and a rosary on a cord (big beads, seen from the front and the side). Small things: a bell, a
wooden symbol (pendant), patches on the cloak, a pilgrim's staff with a water gourd (rigid, up the back, out past the
silhouette), sandals and leg wraps, a travel bag, the pilgrim's scallop shell, a knotted rope belt. Palette: wool
(warm brown, v1b ash grey) + unbleached linen + one colour accent (a faded blue sash) + copper / wood. It must differ
from the Dawn Priest (white + gold, halo), the Lamp Order (mail, lantern) and the Oracle (turquoise, coins, veils):
a humble, dusty wanderer.

Layers (separate objects, one 1024 atlas; L5_Glowa and L5_Kij are rigid accessories, the others layered clothing):
  L1_Spodnia   unbleached linen under-tunic (rolled collar, a linen under-skirt showing under the habit's hem),
               linen leg wraps over the shins (painted spiral bands) with a leather thong wound round them
  L2_Habit     the wool habit: a fitted bodice with a V, an A-line skirt to mid-calf (a front split, sewn patches,
               a dusty hem), wide sleeves with turned-back linen cuffs and elbow patches
  L3_Pas       a faded blue wool sash wrapped round the waist (its ends hanging in front), the knotted rope belt over
               it (a knot, two hanging ends with knots, frayed tips), a copper bell, the second (short) rosary at the
               right hip, the bag's strap
  L4_Torba     the travel bag (scrip) at the right of the back: leather, a flap with a copper buckle
  L5_Ozdoby    the rosary round the neck (big wooden beads of different sizes, a cord, larger beads between the
               decades) ending in the carved wooden sun-wheel; the scallop shell on the cape's back
  L5_Glowa     the hood's crown (rigid, Head): a soft dome rising into a peak that leans back, a rolled front brim,
               a small shell badge on the brim
  L5_Kij       the pilgrim's staff (rigid, UpperTorso): ash, up the left of the back, a knob, copper bands, the
               water gourd tied under the knob, two blue ribbons
  L6_Kaptur    the hood and the shoulder cape (layered: Head above the jaw, the cape like a mozzetta), its inside in
               the blue lining, patches and wear on the shoulders
  L7_Sandaly   leather sandals over the body's boots, ankle wraps, straps with copper studs

v7 (R05, new signature): the hood thrown back, the head bare (no crown, L5_Glowa gone): a big soft roll of wool
round the nape and over the shoulders (wider than the cape, its blue lining on the inner top), the hood's bag on the
back with a carved wooden sun-wheel (0.30) on a dark blue roundel, the tail from the bag's point to the sash; the gourd
1.3x in ochre on a madder cord, the bell at the left of the back, bell sleeves, the cape ~12% lighter than the habit.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/pielgrzym.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|v3|v4|v5|v6|v7|both] [--no-render] [--fast] [--quick]
"""

import json
import math
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402

import numpy as np  # noqa: E402
import random  # noqa: E402

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import pielgrzym_geo as G  # noqa: E402
import pielgrzym_paint as P  # noqa: E402
import pielgrzym_kit as K  # noqa: E402
from pielgrzym_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402
from pielgrzym_kit import (w_trunk, w_arm, w_leg, w_foot, w_shoulders, w_fixed, head_bvh,  # noqa: E402
                           push_out_head, push_out_arms, fold_rows, gem, hull_radius, grid_bvh)

ATLAS = K.ATLAS
VARIANT = "v1a"
K.SLOTS.append("wool")
K.SLOT_PROPS["wool"] = (0.93, 0.0, 0.10, 0.0)  # matte felted wool (no plastic gloss)
K.SLOTS.append("wood")
K.SLOT_PROPS["wood"] = (0.72, 0.0, 0.0, 0.0)
K.SLOTS.append("copper")
K.SLOT_PROPS["copper"] = (0.40, 0.85, 0.0, 0.0)
K.SLOT_PROPS["linen"] = (0.92, 0.0, 0.08, 0.0)
K.SLOT_PROPS["leather"] = (0.62, 0.0, 0.0, 0.0)
K.SLOT_PROPS["thread"] = (0.85, 0.0, 0.05, 0.0)  # the rope and the cords (hemp, matte)

# palette (set per variant): wool (one hue in three tones), unbleached linen, one faded blue, copper and wood
PALETTES = {
    "braz": dict(WOOL="#6B5641", WOOL_D="#46372A", WOOL_L="#8E7859", CAPE="#776650", CAPE_D="#4E4234",
                 CAPE_L="#9A8668", PATCH_A="#937B5A", PATCH_B="#4F3E2E"),
    # v7: the cape and the hood ~12% lighter than the habit (they read as their own layer from behind in 1x)
    "braz7": dict(WOOL="#6B5641", WOOL_D="#46372A", WOOL_L="#8E7859", CAPE="#7E6B54", CAPE_D="#544636",
                  CAPE_L="#A08C6C", PATCH_A="#937B5A", PATCH_B="#4F3E2E"),
    "popiol": dict(WOOL="#6C6963", WOOL_D="#47453F", WOOL_L="#8E8A82", CAPE="#7B766C", CAPE_D="#504C45",
                   CAPE_L="#A09A8F", PATCH_A="#98928A", PATCH_B="#4F4C47"),
}
WOOL = WOOL_D = WOOL_L = CAPE = CAPE_D = CAPE_L = PATCH_A = PATCH_B = "#000000"
BRASS = "#A3653F"
LINEN = "#CDBF9F"  # unbleached linen (never white)
LINEN_D = "#A2937A"
LINEN_L = "#DDD1B6"
BLUE = "#526C85"  # the one colour accent: a faded, dusty blue
BLUE_D = "#36495C"
BLUE_L = "#7890A6"
COPPER = "#A3653F"
COPPER_L = "#C8895D"
COPPER_D = "#6A3F26"
VERDI = "#6F8C7A"  # verdigris in the copper's hollows
WOOD = "#6E4E33"
WOOD_L = "#A6825A"
WOOD_D = "#45301F"
GOURD = "#A07C4C"
GOURD7 = "#B98A4E"  # v7: the gourd an ochre (the warm accent from behind)
CORD7 = "#A2442F"  # v7: its cord a madder red
CORD7_D = "#6E2A1C"
LEATHER = "#5A3F2A"
LEATHER_D = "#3B2A1F"
ROPE = "#B39A70"
ROPE_D = "#7E6A48"
SHELL = "#D8C9A8"
SHELL_D = "#A8946E"
SHELL3 = "#B3A585"  # v3: the linen darkened a tone (never the brightest point of the figure)
SHELL3_D = "#6E5A40"  # v3: brown ribs and hollows
DUST = "#9C8C70"
# names used by the shared painter helpers taken over from the Oracle (Wyrocznia v4)
ALB = LINEN
GOLD_T = COPPER
GOLD_L = COPPER_L
CORD = ROPE
AMBER = COPPER_L
DUSK = BLUE_D
COIN = COPPER
ROBE = WOOL
ROBE_D = WOOL_D
PLUM = BLUE_D

# v3: patches 0.5-1.5x in size, turned up to 25 degrees either way, half of them darker than the wool
SKIRT_PATCHES3 = [(0.32, 0.70, 0.46, 0.38, -9.0, "#4F3E2E"), (-0.50, 1.05, 0.20, 0.26, 22.0, "#937B5A"),
                  (0.78, 0.40, 0.16, 0.14, -24.0, "#4F3E2E"), (-0.12, 0.36, 0.30, 0.22, 13.0, "#A2937A"),
                  (-0.84, 0.58, 0.40, 0.30, -17.0, "#4F3E2E"), (0.55, 1.15, 0.15, 0.18, 25.0, "#937B5A")]
SKIRT_PATCHES5 = [q if q[5] != "#A2937A" else q[:5] + ("#937B5A",) for q in SKIRT_PATCHES3]  # v5: no pale patch
SLEEVE_PATCHES3 = [(0.50, 0.95, 0.22, 0.19, 12.0, "#4F3E2E"), (-0.55, 0.55, 0.13, 0.11, -22.0, "#937B5A")]
CAPE_PATCHES3 = [(-0.44, 0.36, 0.40, 0.30, -21.0, "#4F3E2E"), (0.62, 0.62, 0.20, 0.26, 16.0, "#937B5A"),
                 (0.30, -0.50, 0.15, 0.13, -24.0, "#4F3E2E"), (-0.75, 0.75, 0.22, 0.18, 9.0, "#A2937A")]
TAIL4_COL = "#8B775E"
ALB4_IN = "#8A7A5E"  # v4: the underskirt's lining and its hidden back (a shaded linen, never black)
ALB_FAR3 = None  # v4: the tail ~17% lighter than the hood's wool (#776650), not near the linen
LINING_FAR3 = "#6A5440"  # v3: the hood's lining away from the edge a warm mid brown (no black hole round the face)

VCFG = {
    "v1a": dict(pal="braz", peak=(0.42, 0.28), tail=True),
    "v1b": dict(pal="popiol", peak=(0.28, 0.10), tail=False),
}
VCFG["v2"] = dict(VCFG["v1a"])
VCFG["v3"] = dict(VCFG["v1a"])
VCFG["v4"] = dict(VCFG["v1a"])
VCFG["v5"] = dict(VCFG["v1a"])
VCFG["v6"] = dict(VCFG["v1a"])
VCFG["v7"] = dict(VCFG["v1a"], pal="braz7")
VEIL_SV = {}


def cfg():
    return VCFG[VARIANT]


def set_palette(variant):
    globals().update(PALETTES[VCFG[variant]["pal"]])
    globals().update(ROBE=WOOL, ROBE_D=WOOL_D)


def V2():
    return VARIANT not in ("v1a", "v1b")


def V3():
    return VARIANT not in ("v1a", "v1b", "v2")


def V4():
    return VARIANT not in ("v1a", "v1b", "v2", "v3")


def V5():
    return VARIANT not in ("v1a", "v1b", "v2", "v3", "v4")


def V6():
    return VARIANT not in ("v1a", "v1b", "v2", "v3", "v4", "v5")


def V7():
    """v7: the hood thrown back (the head bare): a soft roll of wool round the nape and the shoulders, the hood's
    bag on the back with the wooden sun-wheel, its tail to the sash; no crown on the head."""
    return VARIANT not in ("v1a", "v1b", "v2", "v3", "v4", "v5", "v6")


# the shared helpers below come from the Oracle (Wyrocznia v4), where these switch its later fixes on
def v2():
    return True


def v3():
    return True


def v4():
    return True


def r3():
    return True


def r4():
    return True


# ---------------------------------------------------------------------------------------------------------------
# habit shape (body B v3: soles at -2.223, knee -1.02, ankle -1.95): an A-line to mid-calf (hem -1.30), so the
# linen under-skirt, the leg wraps and the sandals show under it (a traveller, not a floor-length priest's robe)

SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.02, -1.30]
SK_A = [0.700, 0.732, 0.772, 0.832, 0.882, 0.926, 0.962]
SK_B = [0.442, 0.462, 0.500, 0.550, 0.590, 0.626, 0.654]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.045]
SK_G = [2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0]
SK_AMP = [0.0, 0.004, 0.012, 0.022, 0.032, 0.040, 0.046]
SK_N = 2.3
LOWER = 0.7


# ---------------------------------------------------------------------------------------------------------------
# helpers and painter layers (taken over from Wyrocznia v4 / Kaplan Switu v4 / Zakon Lampy v5)

def w_skirt(p, band=0.3, lower=LOWER, soft=0.3, front_keep=False):
    """Skirts, the cope below the hips and the stole. v4: the thigh's pull on the front and side panels 30% lower
    (the rest goes to the LowerTorso; the back keeps it, it covers the kicking leg), the shin's share of the leg 30%
    lower there too, and a wider left/right blend (band 0.42): no sharp wedges and no torn-looking split edge at
    the run's +-46 deg thigh."""
    if not v4():
        return w_trunk(p, band, lower)
    r = math.hypot(p.x, p.y) or 1.0
    k = soft * (1.0 - ss(0.2, 0.7, p.y / r))
    if front_keep:  # the alb's front (seen in the split, over the striding foot) keeps the full leg weight
        k *= ss(0.40, 0.70, abs(p.x) / r)
    # the shin's share too (the knee's 62 deg bend folded the side panels into a hard wedge at the knee line)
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


def skirt_at(z):
    zs = SK_Z[::-1]
    a, b, cy, amp = tuple(interp(z, zs, L[::-1]) for L in (SK_A, SK_B, SK_CY, SK_AMP))
    # A-line; v3: a stronger flare (hem ~2.75 wide) so the figure reads as an A, not a tube
    k = 1.0 + (0.25 if v3() else 0.14) * ss(0.20, -2.10, z)
    return a * k, b * k, cy, amp


def on_skirt(t_deg, z, out=0.0):
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t_deg), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


def outward(t_deg):
    return Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))


# ---------------------------------------------------------------------------------------------------------------
# painter layers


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


def lay_step_shadow(k, inset=0.11, width=0.07, dark=0.34, hem_h=0.10):
    """v4: on back veil k, the shadow of the veil over it: a dark strip (about 2 tones darker) along that veil's
    edges (`inset` in from this veil's own edge) above that veil's hem (VEIL_SV[k], set by back_veils), and a soft
    shadow band just under its hem: the stacked veils read as separate steps from the player's camera."""
    def f(cv):
        sv0 = VEIL_SV.get(k)
        if sv0 is None:
            return
        x = cv.edge - inset  # distance in from the edge of the veil over this one
        strip = np.clip(1 - np.abs(x + width * 0.35) / width, 0, 1) ** 0.7
        strip = np.where(x > -width * 0.6, strip, 0.0)  # sharp on the outer (lit) side
        t = np.clip((cv.sv - (sv0 - 0.06)) / 0.08, 0, 1)
        above = t * t * (3 - 2 * t)
        under = np.exp(-np.clip(sv0 - cv.sv, 0, None) / hem_h) * (cv.sv < sv0) * (x > 0)
        k_ = (1 - (1 - dark) * strip * above) * (1 - 0.30 * under)
        cv.mul(k_.astype(np.float32))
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



def engrave_links(col="#3A2A12"):
    """Chain links painted on a thin tube: dark gaps across it every ~0.045 studs, alternate links turned (lighter)."""
    def f(cv):
        n = max(4, int(cv.H / 0.045))
        k = np.floor(cv.V * n)
        fr = cv.V * n - k
        gap = np.exp(-((fr - 0.5) / 0.12) ** 2)
        turned = np.where(k % 2 == 0, 1.12, 0.86)
        cv.mul(turned * (1 - 0.7 * gap))
    return f


def lay_buttons(col=BRASS, n=6, top=0.9, bottom=0.35):
    def f(cv):
        def draw(d):
            for k in range(n):
                sv = cv.H * (bottom + (top - bottom) * k / max(1, n - 1))
                x, y = cv.px(0, sv)
                r = 0.022 * cv.ppu
                d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(col)))
                d.ellipse((x - r * .4, y - r * .6, x, y - r * .1), fill=P.rgb8(P.hexf("#E8D49A")))
            for s in (-0.035, 0.035):
                pts = [cv.px(s, cv.H * v) for v in (0.0, 1.0)]
                d.line(pts, fill=P.rgb8(P.hexf(ALB) * 0.72), width=max(1, int(0.006 * cv.ppu)))
        cv.overlay(draw)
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




def chain_tube(p0, p2, sag, name, layer="L5_Ozdoby", weights="UpperTorso", wire=0.012, seg=12, link=0.05):
    """A light chain: a thin 3-sided tube along a quadratic curve, its links painted (budget: a modelled chain costs
    ~36 triangles a link)."""
    p1 = (p0 + p2) / 2 + sag
    pts = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / seg for i in range(seg + 1)]]
    pc = Piece(name, layer, "metal", "chainlinks", weights, rows=G.tube_rows(pts, wire, 3, closed_path=False),
               closed=True, uvmode="norm", inside=(p0 + p2) / 2)
    return [pc]




def tassel(top, name, layer, wt, length=0.17, r=0.05, sides=6):
    rows = G.lathe(top, Z, [(r, -length), (r * 0.88, -length * 0.58), (r * 0.44, -length * 0.24),
                            (r * 0.64, -length * 0.17), (r * 0.64, -length * 0.03), (r * 0.28, 0.0)], sides)
    return Piece(name, layer, "thread", "tassel", wt, rows=rows, closed=True,
                 caps=(top - Z * (length + 0.005), top + Z * 0.01), uvmode="norm", share="tassel")


# ---------------------------------------------------------------------------------------------------------------



def lay_stitch_edges(col="#C9A878", inset=0.022, dash=0.03):
    """Saddle stitching along both long edges of a strap (open grid) or along the top and bottom of a band."""
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            step = max(3, int(dash * cv.ppu))
            lw = max(1, int(0.008 * cv.ppu))
            if not cv.closed:
                for side in (-1, 1):
                    pts = []
                    for yy in range(0, cv.h, 1):
                        sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
                        pts.append(cv.px(side * (cv.half_at(sv) - inset), sv))
                    for k in range(0, len(pts) - step, 2 * step):
                        d.line((pts[k], pts[k + step]), fill=c, width=lw)
            else:
                for sv in (inset, cv.H - inset):
                    _, y = cv.px(0, sv)
                    for x in range(0, cv.w - step, 2 * step):
                        d.line((x, y, x + step, y), fill=c, width=lw)
        cv.overlay(draw, relief=-0.3)
    return f




def lay_stripes(bands, base_col):
    """Woven stripes across the piece: [(sv0, sv1, colour, motif or None, motif colour)] (sv from the hem)."""
    def f(cv):
        for sv0, sv1, col, motif, mcol in bands:
            m = (cv.sv >= sv0) & (cv.sv < sv1)
            g = P.hexf(col)
            grain = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
            cv.img = np.where(m[..., None], g[None, None, :] * (0.86 + 0.14 * grain), cv.img)

        def draw(d):
            for sv0, sv1, col, motif, mcol in bands:
                if motif is None:
                    continue
                s = (sv0 + sv1) / 2
                half = cv.half_at(s)
                w = sv1 - sv0
                n = max(1, int(2 * half / (w * 1.6)))
                for k in range(n):
                    su = -half + (k + 0.5) * 2 * half / n
                    x, y = cv.px(su, s)
                    P.motif_draw(d, motif, x, y, w * 0.42 * cv.ppu, k, mcol, cv.rand)
        cv.overlay(draw, relief=0.6)
    return f


def lay_scatter(count, motif, col, size=(0.025, 0.045), seed=5, top=0.0, bottom=0.0):
    """Small scattered embroidery (stars / coins / dots) with a spread of size and rotation (no even rows)."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for k in range(count):
                su = r.uniform(-0.48, 0.48) * cv.W
                sv = bottom + r.uniform(0, 1) * max(0.01, cv.H - top - bottom)
                if abs(su) > cv.half_at(sv) - 0.03:
                    continue
                x, y = cv.px(su, sv)
                rr = r.uniform(*size) * cv.ppu
                if motif == "star":
                    d.polygon(P.star_pts(x, y, rr, 4, 0.3, r.uniform(-90, 0)), fill=P.rgb8(P.hexf(col)))
                else:
                    P.motif_draw(d, motif, x, y, rr * 2, k, col, cv.rand)
        cv.overlay(draw, relief=0.7)
    return f


def engrave_coin(col="#6E5226"):
    """A coin solid (box-projected, 3 x 2 cells): a struck ring, a face dot and beads round the rim in every cell."""
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            cw, ch = cv.w / 3.0, cv.h / 2.0
            for cx in range(3):
                for cy in range(2):
                    x, y = (cx + 0.5) * cw, (cy + 0.5) * ch
                    R = min(cw, ch) * 0.36
                    d.ellipse((x - R, y - R, x + R, y + R), outline=c, width=max(1, int(R * 0.12)))
                    e = R * 0.38
                    d.ellipse((x - e, y - e, x + e, y + e), outline=c, width=max(1, int(R * 0.1)))
                    d.line((x - e * 0.5, y, x + e * 0.5, y), fill=c, width=max(1, int(R * 0.1)))
                    for k in range(12):
                        a = 2 * math.pi * k / 12
                        ex, ey = x + math.cos(a) * R * 0.72, y + math.sin(a) * R * 0.72
                        d.ellipse((ex - R * 0.06, ey - R * 0.06, ex + R * 0.06, ey + R * 0.06), fill=c)
        cv.overlay(draw, relief=-0.5)
    return f


def lay_iris(col):
    """The eye's iris (a lathe disc, rows from the centre out): dark pupil ring, the colour with radial streaks,
    a gold limbal ring."""
    def f(cv):
        r = np.clip(cv.V, 0, 1)
        c = P.hexf(col)
        streak = 0.85 + 0.15 * np.sin(cv.U * 2 * math.pi * 18)
        img = c[None, None, :] * (0.75 + 0.45 * r)[..., None] * streak[..., None]
        img = np.where((r > 0.86)[..., None], P.hexf(GOLD_T)[None, None, :], img)
        img = np.where((r < 0.32)[..., None], np.array([0.09, 0.07, 0.11], np.float32)[None, None, :], img)
        cv.img = img.astype(np.float32)
    return f


def lay_eye_white(cv):
    """The almond's front: warm ivory with a soft grey shadow at the lid line (box projection cells)."""
    cv.mul(1.0 - 0.18 * np.clip(np.abs(cv.V - 0.5) * 2, 0, 1) ** 2)


def lay_fringe_beads(col):
    """A bead fringe strip: vertical threads ending in beads, alternating lengths, beads in the colour and ivory."""
    def f(cv):
        cv.img[:] = cv.img * 0.35

        def draw(d):
            n = max(4, int(cv.W / 0.04))
            for k in range(n):
                x = (k + 0.5) * cv.w / n
                L = (0.55 + 0.4 * ((k * 7) % 3) / 2) * cv.h
                d.line((x, 0, x, L), fill=P.rgb8(P.hexf(GOLD_T) * 0.8), width=max(1, int(0.006 * cv.ppu)))
                for m in range(3):
                    y = L * (0.35 + 0.3 * m)
                    e = 0.012 * cv.ppu * (1.4 if m == 2 else 1.0)
                    cc = col if (k + m) % 2 == 0 else "#E9DFC8"
                    d.ellipse((x - e, y - e, x + e, y + e), fill=P.rgb8(P.hexf(cc)))
        cv.overlay(draw, relief=0.8)
    return f


def lay_far_tint(width, col, soft=0.12):
    """v3: everything farther than `width` from the open edges (the alb's back and sides, hidden under the robe)
    in `col`: if a fold of it shows past the robe in the stride it reads as the robe, not as a white shard."""
    def f(cv):
        k = np.clip((cv.edge - width) / soft, 0, 1)[..., None]
        c = np.array(P.hexf(col))[None, None, :]
        cv.img = cv.img * (1 - k) + c * k * (0.9 + 0.1 * cv.img.mean(axis=2, keepdims=True))
    return f


def lay_sheer_hem(amount=0.12):
    """The thin veils: a slightly lighter, sheer-looking band near the hem and soft vertical gathers."""
    def f(cv):
        k = 1 + amount * np.exp(-cv.sv / 0.12)
        ph = 2 * math.pi * cv.su / 0.11 + 1.3 * P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.4), cv.rng)
        k = k * (1 + 0.05 * np.sin(ph))
        cv.mul(k.astype(np.float32))
    return f


# ---------------------------------------------------------------------------------------------------------------
# styles




# ---------------------------------------------------------------------------------------------------------------
# Pielgrzym: painter layers


def lay_patches(items, seed=7):
    """Sewn-on patches, each its own size, tilt and cloth: items = [(su fraction of the half width, sv (< 0 from the
    top), w, h, tilt deg, colour)]. A darker frayed outline, a lit upper edge, coarse dashed stitches in linen thread
    just inside the edge, a soft shadow under the lower edge; raised in the normal map."""
    def f(cv):
        r = random.Random(seed)
        for fu, sv, w, h, rot, col in items:
            s = sv if sv >= 0 else cv.H + sv
            su = fu * cv.half_at(s)
            ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

            def corner(dx, dy):
                return cv.px(su + dx * ca - dy * sa, s + dx * sa + dy * ca)
            # a slightly irregular quad (hand-cut cloth)
            j = [(r.uniform(-0.12, 0.12) * w, r.uniform(-0.12, 0.12) * h) for _ in range(4)]
            pts = [corner(-w / 2 + j[0][0], -h / 2 + j[0][1]), corner(w / 2 + j[1][0], -h / 2 + j[1][1]),
                   corner(w / 2 + j[2][0], h / 2 + j[2][1]), corner(-w / 2 + j[3][0], h / 2 + j[3][1])]
            m = Image.new("L", (cv.w, cv.h), 0)
            ImageDraw.Draw(m).polygon(pts, fill=255)
            a = np.asarray(m, np.float32) / 255.0
            edge = np.asarray(m.filter(ImageFilter.MaxFilter(5)), np.float32) / 255.0 - \
                np.asarray(m.filter(ImageFilter.MinFilter(5)), np.float32) / 255.0
            grain = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
            c = P.hexf(col)
            n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.06), cv.rng)
            fill = c[None, None, :] * (0.88 + 0.12 * grain) * (1 + 0.06 * n)[..., None]
            cv.img = cv.img * (1 - a[..., None]) + fill * a[..., None]
            # shadow under the patch (below it on the cloth) and the frayed dark rim
            sh = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255.0
            sh = np.roll(sh, 3, axis=0) * (1 - a)
            cv.mul(1 - 0.28 * sh - 0.30 * edge)
            cv.hgt = np.maximum(cv.hgt, 0.35 * a)
            st_ = Image.new("L", (cv.w, cv.h), 0)
            ds = ImageDraw.Draw(st_)
            cx_ = sum(p[0] for p in pts) / 4
            cy_ = sum(p[1] for p in pts) / 4
            inner = [(cx_ + (x - cx_) * 0.84, cy_ + (y - cy_) * 0.84) for x, y in pts]
            step = max(3, int(0.03 * cv.ppu))
            for k in range(4):
                (x0, y0), (x1, y1) = inner[k], inner[(k + 1) % 4]
                L = math.hypot(x1 - x0, y1 - y0)
                nseg = max(1, int(L / (2 * step)))
                for q in range(nseg):
                    t0, t1 = q / nseg, (q + 0.55) / nseg
                    ds.line((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1),
                            fill=255, width=max(1, int(0.008 * cv.ppu)))
            b = np.asarray(st_, np.float32) / 255.0
            tc = P.hexf(LINEN_L)
            cv.img = cv.img * (1 - 0.8 * b[..., None]) + tc[None, None, :] * (0.8 * b[..., None])
    return f


def lay_wear_spots(spots, amount=0.14, seed=11):
    """Threadbare, sun-bleached rubbing (shoulders under the strap, elbows, knees): lighter, greyer, a little dust;
    spots = [(su fraction, sv (< 0 from the top), radius)]."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng)
        k = np.zeros_like(cv.sv)
        for fu, sv, rr in spots:
            s = sv if sv >= 0 else cv.H + sv
            su = fu * cv.half_at(s)
            d = np.hypot(cv.su - su, cv.sv - s) / rr
            k = np.maximum(k, np.clip(1 - d, 0, 1) ** 1.3)
        k = k * np.clip(0.55 + 0.6 * n, 0, 1)
        grey = cv.img.mean(axis=2, keepdims=True)
        dust = P.hexf(DUST)[None, None, :]
        cv.img = cv.img * (1 - amount * k[..., None]) + (0.6 * grey * 1.25 + 0.4 * dust) * (amount * k[..., None])
    return f


def lay_dust(height=0.45, amount=0.22, seed=13):
    """Road dust: a pale, warm-grey haze rising from the hem, patchy, with a few darker splash specks."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), cv.rng)
        k = np.clip(1 - cv.sv / height, 0, 1) ** 1.6 * np.clip(0.6 + 0.6 * n, 0, 1) * amount
        dust = P.hexf(DUST)[None, None, :]
        cv.img = cv.img * (1 - k[..., None]) + dust * k[..., None]
        r = random.Random(seed)

        def draw(d):
            for _ in range(int(cv.W * height * 90)):
                su = r.uniform(-cv.W / 2, cv.W / 2)
                sv = height * r.random() ** 2.0
                x, y = cv.px(su, sv)
                e = r.uniform(0.003, 0.008) * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=(84, 70, 52, int(r.uniform(50, 110))))
        cv.overlay(draw, relief=0.0)
    return f


def lay_frayed_hem(depth=0.035, col=None):
    """A frayed, uneven hem: short threads and nicks along the bottom edge (darker), no tears."""
    def f(cv):
        r = random.Random(17)
        c = P.rgb8(P.hexf(col or WOOL_D))

        def draw(d):
            x = 0.0
            while x < cv.w:
                ln = r.uniform(0.3, 1.0) * depth * cv.ppu
                _, y = cv.px(0, 0.0)
                d.line((x, y, x + r.uniform(-2, 2), y - ln), fill=c, width=1)
                x += r.uniform(1.5, 4.0)
        cv.overlay(draw, relief=-0.2)
    return f


def lay_wraps(sv0, sv1, pitch=0.11, col=None, tilt=0.35):
    """Linen leg wraps: overlapping diagonal bands spiralling up the shin (a shadow line under each band's edge, a
    lit ridge over it) between heights sv0 and sv1 (from the bottom)."""
    def f(cv):
        c = P.hexf(col or LINEN)
        m = (cv.sv >= sv0) & (cv.sv <= sv1)
        ph = ((cv.sv + tilt * cv.U * cv.W) / pitch) % 1.0
        k = 0.92 + 0.10 * ph - 0.30 * np.exp(-((ph - 0.0) / 0.06) ** 2) - 0.30 * np.exp(-((ph - 1.0) / 0.06) ** 2)
        grain = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        fill = c[None, None, :] * (0.85 + 0.15 * grain) * k[..., None]
        cv.img = np.where(m[..., None], fill, cv.img)
        cv.hgt = np.where(m, np.maximum(cv.hgt, 0.4 * ph), cv.hgt)
    return f


def lay_wood_grain(col_d=None, n_lines=14, seed=21):
    """Wood: long wavy grain lines along the piece, a few knots."""
    def f(cv):
        r = random.Random(seed)
        c = P.rgb8(P.hexf(col_d or WOOD_D))

        def draw(d):
            for k in range(n_lines):
                x0 = (k + r.uniform(0.1, 0.9)) * cv.w / n_lines
                pts = []
                amp = r.uniform(0.5, 2.0)
                ph = r.uniform(0, 6)
                for yy in range(0, cv.h + 4, 4):
                    pts.append((x0 + amp * math.sin(yy / max(4, cv.h) * 9 + ph), yy))
                d.line(pts, fill=c + (int(r.uniform(70, 140)),), width=1)
            for _ in range(2):
                x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
                e = r.uniform(1.5, 3.5)
                d.ellipse((x - e, y - e * 1.8, x + e, y + e * 1.8), outline=c + (180,), width=1)
        cv.overlay(draw, relief=-0.3)
    return f


def lay_rope(period=0.06, col_d=None):
    """Twisted hemp rope: diagonal strands with a dark groove, slub variation along the strands."""
    def f(cv):
        ph = 2 * math.pi * (cv.U * 3 + cv.sv / period)
        s = np.sin(ph)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), cv.rng)
        cv.mul(1 + 0.30 * np.where(s > 0, s * 0.6, s * 1.4) + 0.06 * n)
        cv.hgt = np.maximum(cv.hgt, 0.3 * (s > 0))
    return f


def lay_copper_patina(amount=0.35):
    """Old copper: verdigris in the hollows (low, noisy), warm rubbed highlights."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng)
        k = np.clip((n - 0.15) * 1.6, 0, 1) * amount
        g = P.hexf(VERDI)[None, None, :]
        cv.img = cv.img * (1 - k[..., None]) + g * k[..., None]
    return f


def lay_shell_ribs(n=13):
    """The scallop: radial ribs (columns) shaded light / dark, growth lines across them, a pale rim."""
    def f(cv):
        ph = np.cos(2 * math.pi * cv.U * n)
        cv.mul(1 + 0.16 * ph)
        gl = np.sin(2 * math.pi * cv.V * 7 + 2.0 * P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.1), cv.rng))
        cv.mul(1 - 0.06 * (gl > 0.85))
        cv.mul(0.80 + 0.28 * np.clip(cv.V, 0, 1))
    return f


def lay_tail_piping():
    """v3: the tail's outer face (U 0.125-0.375 of its section faces back) lighter, blue piping along both its
    edges, a darker seam just inside each piping."""
    def f(cv):
        face = np.clip(1 - np.abs(cv.U - 0.25) / 0.17, 0, 1) ** 0.5
        cv.mul(1 + 0.30 * face)
        k = np.zeros_like(cv.U)
        for u0 in (0.075, 0.425):
            k = np.maximum(k, np.clip(1 - np.abs(cv.U - u0) / 0.035, 0, 1) ** 0.6)
        c = P.hexf(BLUE)[None, None, :]
        cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
        for u0 in (0.13, 0.37):
            cv.mul(1 - 0.22 * np.clip(1 - np.abs(cv.U - u0) / 0.01, 0, 1))
    return f


HOOD5_BACK = "#7A6449"  # v5: the cape's #776650 a touch more saturated (the back sits in the cool sky light)
HOOD5_HOLLOW = "#5F4C37"  # ... its folds' hollows (the brief's #5F4E3A, warm, never grey)
HOOD5 = {}  # v5: filled in outfit(): the hood's row V, row lengths and folds (its back is repainted warm)


def _tint(img, col, ref, k):
    """Recolours img towards col where k (0..1), keeping its shading relative to the reference colour ref."""
    sh = img.mean(axis=2, keepdims=True) / max(1e-4, float(P.hexf(ref).mean()))
    c = P.hexf(col)[None, None, :] * sh
    return img * (1 - k[..., None]) + c * k[..., None]


def lay_tail_band5():
    """v5: the tail as v3's light band: its back face (arc 0..0.5 of the ten-sided section) a little lighter, the
    faded blue piping ~0.035 along both edges (wrapping a hair over the edge), a dark sewn line just inside each."""
    def f(cv):
        half = np.maximum(cv.half, 1e-4)
        frac = np.clip((cv.su + half) / (2 * half), 0, 1)
        arc = 2 * half
        face = np.clip(1 - np.abs(frac - 0.25) / 0.22, 0, 1) ** 0.6
        cv.mul(1 + 0.28 * face)  # as v3 (its band read in 1x): the face lit, the edges in the base #9C866A
        d0 = np.minimum(frac, 1 - frac) * arc  # arc distance to the edge at frac 0
        d1 = np.abs(frac - 0.5) * arc  # ... and to the edge at frac 0.5
        back = frac < 0.5
        k = np.zeros_like(frac)
        pipe = TAIL6_PIPE if V6() else 0.036
        for d in (d0, d1):
            reach = np.where(back, pipe, 0.012)
            k = np.maximum(k, np.clip((reach + 0.006 - d) / 0.008, 0, 1))
        cv.img = _tint(cv.img, BLUE, tail_col(), k * 0.95)
        for d in (d0, d1):
            line = np.clip(1 - np.abs(d - (pipe + 0.014)) / 0.007, 0, 1) * back
            cv.mul(1 - 0.20 * line)
    return f


def lay_peak_band5():
    """v5: the light band starts on the peak (the crown's front column runs over the dome into the peak's outer
    side): from the peak's root it fades in and widens to the tail's 0.26 at the end, with the same blue piping."""
    def f(cv):
        rv = CROWN4.get("row_v")
        if not rv or V6():  # v6: the tail's band itself lies along the horn
            return
        v0 = rv[CROWN4["neck_row"]]
        t = np.clip((cv.V - v0) / max(1e-4, 1 - v0), 0, 1)
        if V6():  # v6: 0.30 at the root (the band's width under the horn) .. 0.24 at the horn's blunt end
            hw = (0.30 - 0.06 * t) / 2
        else:
            hw = (0.17 + 0.09 * t) / 2  # 0.17 at the root .. 0.26 at the end
        pipe = TAIL6_PIPE if V6() else 0.036
        fade = np.clip((cv.V - v0) * cv.H / 0.12, 0, 1) ** 0.8
        dist = np.abs(cv.su)
        k = np.clip((hw - dist) / 0.012, 0, 1) * fade
        cv.img = _tint(cv.img, tail_col(), CAPE, k)
        cv.mul(1 + 0.22 * k * np.clip(1 - dist / np.maximum(hw, 1e-3), 0, 1) ** 0.5)
        pip = np.clip((dist - (hw - pipe)) / 0.006, 0, 1) * np.clip((hw + 0.004 - dist) / 0.006, 0, 1) * fade
        cv.img = _tint(cv.img, BLUE, CAPE, pip * 0.95)
        line = np.clip(1 - np.abs(dist - (hw - pipe - 0.014)) / 0.007, 0, 1) * fade
        cv.mul(1 - 0.18 * line)
    return f


def lay_soft_brim5(dark=0.90, height=0.06, blur=0.08):
    """v5: the brim over the forehead only a tone darker than the hood (x0.90), fading out over ~0.08 (no hard
    level edge at the temples), a faint running stitch in the hood's own light tone."""
    def f(cv):
        k = 1 - np.clip((cv.sv - height) / blur, 0, 1)
        k = k * k * (3 - 2 * k)
        cv.mul(1 - (1 - dark) * k)
        dots = (np.abs(cv.sv - 0.03) < 0.006) & ((cv.su * 20.0) % 1.0 < 0.5)
        cv.img = np.where(dots[..., None], cv.img * 1.12, cv.img)
    return f


def lay_front_piping6(height=0.055, half=0.66):
    """v6: the crown's edge over the forehead piped in the hood's blue (it continues the piping down the cheeks):
    the face opening reads as the hood's one edge, not as a cap's brim over a hood. Front arc only (no hoop)."""
    def f(cv):
        k = np.clip((height - cv.sv) / 0.008, 0, 1) * np.clip((half - np.abs(cv.su)) / 0.10, 0, 1)
        cv.img = _tint(cv.img, BLUE, CAPE, k * 0.95)
        dots = (np.abs(cv.sv - height * 0.5) < 0.006) & ((cv.su * 20.0) % 1.0 < 0.45) & (k > 0.5)
        cv.img = np.where(dots[..., None], cv.img * 1.25, cv.img)
    return f


def hood_back_mask5(V, su, H):
    """v5: the back of the hood (above the cape's top row, the middle ~1.2 of the row): 0..1."""
    rv = HOOD5["rv"]
    v0 = rv[HOOD5["row0"]]
    return np.clip((V - v0) * H / 0.10 + 0.5, 0, 1) * np.clip((0.72 - np.abs(su)) / 0.16, 0, 1)


def lay_hood_back5():
    """v5: the back of the hood repainted warm: the cape's tone #776650 with its folds' hollows a warm #5F4E3A (no
    grey, flat shadow), one sewn seam down the middle and one small dark patch #4F3E2E."""
    def f(cv):
        if not HOOD5:
            return
        m = hood_back_mask5(cv.V, cv.su, cv.H)
        tmp = P.Canvas(cv.w, cv.h, cv.W, cv.H, row_v=HOOD5["rv"], row_len=HOOD5["row_len"], closed=False, seed=77)
        P.base(tmp, HOOD5_BACK, weave=0.045, mottle=0.08, weave_period=0.028, diag=True, slub=0.05)
        P.fold_shade(tmp, HOOD5["F"], 0.34, HOOD5["rv"], 0.35)
        c, hol = P.hexf(HOOD5_BACK), P.hexf(HOOD5_HOLLOW)
        d = tmp.img.mean(axis=2, keepdims=True) / float(c.mean())
        t = np.clip((d - 0.70) / 0.30, 0, 1)
        low = hol[None, None, :] * (d / 0.80) ** 0.5 * (1 - t) + c[None, None, :] * t
        tmp.img = np.where(d < 1.0, low, c[None, None, :] * d)
        sv0 = HOOD5["rv"][HOOD5["row0"]] * cv.H
        seam = np.clip(1 - np.abs(cv.su) / 0.009, 0, 1) * (cv.sv > sv0 - 0.05)
        tmp.mul(1 - 0.30 * seam)
        st = ((np.abs(np.abs(cv.su) - 0.026) < 0.005) & ((cv.sv * 18.0) % 1.0 < 0.5)) & (cv.sv > sv0 - 0.05)
        tmp.img = np.where(st[..., None], tmp.img * 1.14, tmp.img)
        tmp.half = cv.half
        lay_patches([(0.38 / max(1e-3, cv.half_at(sv0 + 0.30)), sv0 + 0.30, 0.15, 0.12, 17.0, PATCH_B)],
                    seed=91)(tmp)
        cv.img = cv.img * (1 - m[..., None]) + tmp.img * m[..., None]
    return f


def lay_shell_ribs3(n=11):
    """v3: the scallop in a darkened linen: brown furrows between the ribs (and darker towards the hinge, the AO
    of the grooves), lighter only along the ribs' crests, growth lines across, a brown rim."""
    def f(cv):
        ph = np.cos(2 * math.pi * cv.U * n)
        groove = np.clip(-ph, 0, 1) ** 1.5
        brown = P.hexf(SHELL3_D)[None, None, :]
        k = (0.55 * groove * (0.75 + 0.25 * (1 - np.clip(cv.V, 0, 1))))[..., None]
        cv.img = cv.img * (1 - k) + brown * k
        cv.mul(1 + 0.06 * np.clip(ph, 0, 1))
        gl = np.sin(2 * math.pi * cv.V * 7 + 2.0 * P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.1), cv.rng))
        cv.mul(1 - 0.10 * (gl > 0.8))
        cv.mul(0.72 + 0.22 * np.clip(cv.V, 0, 1))
        rim = np.clip((cv.V - 0.93) / 0.07, 0, 1)[..., None]
        cv.img = cv.img * (1 - 0.5 * rim) + brown * (0.5 * rim)
    return f


def lay_symbol_carving():
    """The wooden sun-wheel (box-projected solid): a carved ring and spokes in every cell (darker, engraved)."""
    def f(cv):
        c = P.rgb8(P.hexf(WOOD_D))

        def draw(d):
            cw, ch = cv.w / 3.0, cv.h / 2.0
            for cx in range(3):
                for cy in range(2):
                    x, y = (cx + 0.5) * cw, (cy + 0.5) * ch
                    R = min(cw, ch) * 0.34
                    d.ellipse((x - R, y - R, x + R, y + R), outline=c, width=max(1, int(R * 0.10)))
                    for k in range(8):
                        a = 2 * math.pi * k / 8 + 0.2
                        d.line((x + math.cos(a) * R * 0.25, y + math.sin(a) * R * 0.25, x + math.cos(a) * R * 0.95,
                                y + math.sin(a) * R * 0.95), fill=c, width=max(1, int(R * 0.07)))
        cv.overlay(draw, relief=-0.6)
    return f


def lay_bead_wood():
    """Turned wooden beads (one shared rectangle): rings of grain round the bead, a darker hole rim at the poles."""
    def f(cv):
        cv.mul(0.92 + 0.12 * np.sin(2 * math.pi * cv.V * 5 + 1.3 * np.sin(cv.U * 12)))
        cv.mul(1 - 0.35 * np.exp(-((cv.V - 0.0) / 0.12) ** 2) - 0.35 * np.exp(-((cv.V - 1.0) / 0.12) ** 2))
    return f


def ribbon_rows(cs, ns, widths, sx, hang_from=0.6, twist=7.0):
    rows, folds = [], []
    L = len(cs)
    for k in range(L):
        tg = (cs[min(k + 1, L - 1)] - cs[max(k - 1, 0)]).normalized()
        n = (ns[k] - tg * ns[k].dot(tg)).normalized()
        across = tg.cross(n).normalized() * sx
        w = widths[k]
        c = cs[k]
        hang = ss(hang_from, hang_from - 1.0, c.z)
        q = Matrix.Rotation(math.radians(twist * hang * math.sin(k * 1.3 + sx)), 3, tg)
        across, n = q @ across, q @ n
        rip = 0.014 * hang
        rows.append([c - across * (w / 2) - n * 0.005, c - across * (w / 4) + n * (0.008 + rip), c + n * 0.012,
                     c + across * (w / 4) + n * (0.008 + rip), c + across * (w / 2) - n * 0.005])
        folds.append([0.0, 0.6 * hang, -0.3 * hang, 0.6 * hang, 0.0])
    return rows, folds


def stole_end_trims(rows, side, wt, layer="L3_Szal"):
    pcs = []
    e = rows[0]
    fr = [[q + Vector((0, 0, -0.11)) for q in e], [q.copy() for q in e]]
    pcs.append(Piece("stole_fringe_" + side, layer, "thread", "fringe", wt, rows=fr, closed=False,
                     double={"thick": 0.012, "style": "fringe", "slot": "thread", "density": 0.5},
                     inside=e[2] + Vector((0, 0.3, -0.05))))
    for m, q in enumerate((e[0], e[-1])):
        pcs.append(tassel(q + Vector((0, 0, -0.03)), f"stole_tassel_{side}_{m}", layer, wt, 0.17, 0.05))
    return pcs


def neck_points(bvh, sx, x0=0.62, depth=0.38):
    cs, ns = [], []
    for th in (-50, -25, 0, 25, 50, 72, 90):
        x = sx * x0 * math.cos(math.radians(th))
        y = 0.03 + depth * math.sin(math.radians(th))
        hit = bvh.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)), 6.0)
        z = hit[0].z if hit[0] is not None else 1.76
        n = hit[1].normalized() if hit[0] is not None else Z
        if n.z < 0:
            n = -n
        cs.append(Vector((x, y, z)) + n * 0.035)
        ns.append(n)
    return cs, ns






def shoes():
    pcs = []
    g = cialo_b.GROUND
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cx = sx * (a.x + 0.01)
        rows = []
        secs = cialo_b.BOOT_SECTIONS
        if V5():  # v5: the arch's section out (the sole runs straight under it, outside the boot)
            secs = [sc_ for k_, sc_ in enumerate(secs) if k_ != 3]
        for y, zb, zs, zt, w in secs:
            sec = cialo_b.boot_section(0.0, a.y + y, g + zb - 0.012, g + zs + 0.01, g + zt + 0.024,
                                       w + (0.032 if V5() else 0.022))
            if V5():  # 9 points round the section: the sole's lip and the welt's corner dropped (a little wider)
                sec = [q for k_, q in enumerate(sec) if k_ not in (1, 3, 9, 11)]
            row = [Vector((cx + q.x, q.y, q.z)) for q in sec]
            for q in row:  # the instep under the ankle wrap stays out of the boot's shaft (pushed out round it)
                dx, dy = q.x - sx * a.x, q.y - (a.y + 0.025)
                dd = math.hypot(dx, dy)
                rb = interp(q.z, [g + 0.2, a.z + 0.12, a.z + 0.135, a.z + 0.235], [0.215, 0.25, 0.28, 0.287]) + 0.016
                if q.z > g + 0.17 and dd < rb:
                    k = rb / max(dd, 1e-3)
                    q.x, q.y = sx * a.x + dx * k, a.y + 0.025 + dy * k
            rows.append(row)
        tip = Vector((cx, a.y + cialo_b.BOOT_TIP[0] - 0.024, g + cialo_b.BOOT_TIP[1] + 0.01))
        heel = Vector((cx, a.y + 0.275 + 0.024, g + 0.13))
        rows = rows[::-1]  # toe first? keep heel->toe order reversed so rows ascend toward the heel
        pcs.append(Piece("shoe_" + side, "L7_Sandaly", "leather", "shoe", w_foot(side), rows=rows[::-1], closed=True,
                         caps=(heel, tip), inside=Vector((cx, a.y - 0.1, g + 0.15))))
        # the ankle wrap over the boot's shaft and two straps with brass sun buttons
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.274, 0.280), (a.z + 0.14, 0.302, 0.308),
                (a.z + 0.25, 0.308, 0.314), (a.z + 0.30, 0.270, 0.276)]
        nr = 12
        if r4():  # v4: the sandals hardly show under the robe: 8-sided rings, one row less (budget for the veils)
            prof, nr = [(z, hx * 1.06, hy * 1.06) for z, hx, hy in prof[:2] + prof[3:]], 8  # the flats out
        rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, nr) for z, hx, hy in prof]
        pcs.append(Piece("shoe_wrap_" + side, "L7_Sandaly", "leather", "shoe", w_foot(side), rows=rows, closed=True,
                         inside=Vector((sc.x, sc.y, a.z + 0.1))))
        for k, z in enumerate((a.z + 0.03, a.z + 0.19)):
            if r4() and k == 0:  # v4: the lower strap (under the hem) dropped
                continue
            r0 = 0.262 if k == 0 else (0.336 if r4() else 0.318)
            prof_s = ((z - 0.03, r0), (z - 0.026, r0 + 0.016), (z + 0.026, r0 + 0.016), (z + 0.03, r0))
            if V5():
                prof_s = ((z - 0.03, r0), (z, r0 + 0.018), (z + 0.03, r0))
            rows = [G.ring(Vector((sc.x, sc.y, zz)), rr, rr + 0.006, 2.0, nr) for zz, rr in prof_s]
            pcs.append(Piece(f"shoe_strap_{side}_{k}", "L7_Sandaly", "leather", "strap", side + "LowerLeg" if k else
                             w_foot(side), rows=rows, closed=True, inside=Vector((sc.x, sc.y, z))))
            o = Vector((sx, -0.25, 0)).normalized()
            bc = Vector((sc.x, sc.y, z)) + o * (r0 + 0.012)
            rows = G.lathe(bc, o, [(0.042, 0.0), (0.036, 0.016), (0.02, 0.026)], 5 if V5() else (6 if r4() else 8))
            pcs.append(Piece(f"shoe_button_{side}_{k}", "L7_Sandaly", "metal", "gold", side + "LowerLeg" if k else
                             side + "Foot", rows=rows, closed=True, uvmode="norm", caps=(None, bc + o * 0.03),
                             share="studs"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------


# ---------------------------------------------------------------------------------------------------------------
# Wyrocznia: painter layers



def ray_out(bvh, c, d, reach=3.0):
    """The outermost surface point of bvh along the horizontal ray from c in direction d (cast from outside)."""
    d = d.normalized()
    h = bvh.ray_cast(c + d * reach, -d, reach)
    return h


def push_out_bvh(rows, bvh, clear, centre_fn, z_min=-9.0, z_max=9.0, spread=(0.0,)):
    """Every point closer to the axis than the outermost surface of bvh (+ clear) along its horizontal ray from
    centre_fn(z) is moved out to it."""
    n = 0
    for row in rows:
        for k, p in enumerate(row):
            if not (z_min <= p.z <= z_max):
                continue
            c = centre_fn(p.z)
            d = Vector((p.x - c.x, p.y - c.y, 0))
            if d.length < 1e-6:
                continue
            r_s = None
            for a in spread:  # v2: neighbouring rays too (a sparse row's chord must clear a bulge between columns)
                da = Matrix.Rotation(math.radians(a), 3, Z) @ d
                h = ray_out(bvh, Vector((c.x, c.y, p.z)), da)
                if h[0] is None:
                    continue
                r_ = (Vector((h[0].x, h[0].y, 0)) - Vector((c.x, c.y, 0))).length / max(0.5, math.cos(math.radians(a)))
                r_s = r_ if r_s is None else max(r_s, r_)
            if r_s is None:
                continue
            r_s += clear
            if d.length < r_s:
                row[k] = Vector((c.x, c.y, p.z)) + d.normalized() * r_s
                n += 1
    return n


# ---------------------------------------------------------------------------------------------------------------
# L3 shawl


# ---------------------------------------------------------------------------------------------------------------
# L1 linen: under-tunic, under-skirt, leg wraps


def torso_w(p):
    return {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}


ALB_HEM = -1.44
TROUSER_PROF = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.313, 0.318, -0.012),
                (-0.78, 0.329, 0.334, -0.012), (-0.52, 0.347, 0.352, -0.012), (-0.24, 0.359, 0.364, -0.012)]


def alb():
    pcs = []
    # body B v3 torso + 0.032 (chest 0.825 -> 0.857)
    prof = [(0.36, 0.700, 0.420, 0.0, 2.5), (0.62, 0.656, 0.405, 0.0, 2.45), (0.95, 0.748, 0.430, -0.012, 2.4),
            (1.26, 0.858, 0.446, -0.02, 2.4), (1.47, 0.878, 0.424, -0.01, 2.4), (1.625, 0.794, 0.384, 0.0, 2.35),
            (1.745, 0.624, 0.326, 0.01, 2.25), (1.84, 0.454, 0.284, 0.01, 2.1), (1.90, 0.300, 0.258, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("tunic_torso", "L1_Spodnia", "linen", "tunic", torso_w, rows=rows, closed=True))
    # a soft rolled linen collar round the neck (seen in the habit's V and the hood's opening)
    prof = [(1.84, 0.384, 0.312), (1.90, 0.318, 0.282), (1.97, 0.314, 0.276), (2.02, 0.288, 0.256)]
    rows = [G.ring(Vector((0, 0.01, z)), a, b, 2.1, 16) for z, a, b in prof]
    pcs.append(Piece("tunic_collar", "L1_Spodnia", "linen", "tunic_collar", "UpperTorso", rows=rows, closed=True))
    # the linen under-skirt: 0.14 longer than the habit all round (a band of linen under the wool hem)
    zs = [0.40, 0.20, -0.15, -0.60, -1.02, ALB_HEM]
    gaps = [1.0, 2.0, 4.0, 6.0, 8.0, 9.0]
    cols, nfold = 21, 10
    rows, cents, amps = [], [], []
    for z, g in zip(zs[::-1], gaps[::-1]):
        a, b, cy, amp = skirt_at(max(z, -1.30))
        d = 0.045 if z > 0.3 else 0.04
        if z < -1.32:  # under the hem: as wide as the habit's hem (it hangs straight on below it)
            d = 0.012
        a, b = a - d, b - d
        if z > 0.3:
            a, b = 0.700, 0.420
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, cols, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp * 0.6)
    rows, F = fold_rows(rows, cents, amps, nfold, phase=1.1, edge_fade=0.06, closed=False)
    for i, q in enumerate(rows[0]):  # an uneven, hand-hemmed edge
        q.z += 0.018 * math.sin(i * 2.3) + 0.01 * math.sin(i * 5.1)
    pcs.append(Piece("alb_skirt", "L1_Spodnia", "linen", "alb_skirt", lambda p: w_skirt(p, 0.3, LOWER, 0.3, True),
                     rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.6)),
                     double={"thick": 0.016, "style": "lining_alb", "slot": "linen", "density": 0.4}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # trousers over the body's knee breeches into the sandals; the shins painted as linen leg wraps
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in TROUSER_PROF]
        pcs.append(Piece("trousers_" + side, "L1_Spodnia", "linen", "trousers", w_leg(side), rows=rows,
                         closed=True))
        # a leather thong criss-crossing the wraps up the shin (two opposite spirals), tied under the knee
        for m, sense in enumerate((1.0, -1.0)):
            path = []
            n = 20
            for k in range(n + 1):
                t = k / n
                z = lerp(-1.60, -1.17, t)
                ang = math.radians(-90 + sense * 360.0 * 1.25 * t + (40 if m else 0))
                a = interp(z, [p[0] for p in TROUSER_PROF], [p[1] for p in TROUSER_PROF]) + 0.016
                b = interp(z, [p[0] for p in TROUSER_PROF], [p[2] for p in TROUSER_PROF]) + 0.016
                cy = interp(z, [p[0] for p in TROUSER_PROF], [p[3] for p in TROUSER_PROF])
                x, y = G.se(ang, a, b, 2.1)
                path.append(Vector((sx * 0.34 + x, cy + y, z)))
            pcs.append(Piece(f"thong_{side}_{m}", "L1_Spodnia", "leather", "thong", side + "LowerLeg",
                             rows=G.tube_rows(path, 0.012, 3, closed_path=False), closed=True, uvmode="norm",
                             caps=(path[0], path[-1]), share="thong"))
        # the tie under the knee: a thong ring and a small knot with two short ends
        z = -1.17
        a = interp(z, [p[0] for p in TROUSER_PROF], [p[1] for p in TROUSER_PROF]) + 0.018
        ring = [Vector((sx * 0.34 + math.cos(2 * math.pi * k / 10) * a, -0.012 + math.sin(2 * math.pi * k / 10) * a,
                        z)) for k in range(10)]
        pcs.append(Piece(f"thong_tie_{side}", "L1_Spodnia", "leather", "thong", side + "LowerLeg",
                         rows=G.tube_rows(ring, 0.016, 3), closed=True, uvmode="norm",
                         inside=Vector((sx * 0.34, -0.012, z)), share="thong"))
        kc = Vector((sx * (0.34 + a * 0.6), -0.012 - a * 0.8, z))
        for e, (dx, dz) in enumerate(((0.03, -0.11), (-0.02, -0.15))):
            path = [kc, kc + Vector((sx * dx * 0.5, -0.02, dz * 0.5)), kc + Vector((sx * dx, -0.025, dz))]
            pcs.append(Piece(f"thong_end_{side}_{e}", "L1_Spodnia", "leather", "thong", side + "LowerLeg",
                             rows=G.tube_rows(path, 0.011, 3, closed_path=False), closed=True, uvmode="norm",
                             caps=(path[0], path[-1]), share="thong"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the wool habit


def robe():
    pcs = []
    # body B v3 torso + 0.065 at the chest (over the tunic), a V opening in front
    prof = [(0.36, 0.734, 0.454, 0.00, 2.45, 1.5), (0.62, 0.690, 0.440, 0.00, 2.45, 1.5),
            (0.95, 0.784, 0.464, -0.012, 2.45, 2.5), (1.26, 0.892, 0.478, -0.02, 2.5, 6.0),
            (1.47, 0.912, 0.458, -0.01, 2.5, 12.0), (1.625, 0.828, 0.416, 0.00, 2.45, 20.0),
            (1.745, 0.658, 0.358, 0.01, 2.3, 28.0), (1.84, 0.488, 0.314, 0.01, 2.1, 34.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 25, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("robe_torso", "L2_Habit", "wool", "robe_torso", torso_w, rows=rows, closed=False,
                     inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 29, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = fold_rows(rows, cents, amps, 11, phase=0.4, edge_fade=0.08, closed=False)
    for i, p in enumerate(rows[0]):  # a worn, uneven hem (deeper folds dip lower)
        p.z += 0.035 * F[0][i] + 0.012 * math.sin(i * 3.7)
    pcs.append(Piece("robe_skirt", "L2_Habit", "wool", "robe_skirt", lambda p: w_skirt(p, 0.3, LOWER),
                     rows=rows, closed=False, fold=F,
                     double={"thick": 0.022, "style": "lining_robe", "slot": "wool"},
                     inside=Vector((0, 0, -0.4))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # a wide travelling sleeve: rounded shoulder, a soft elbow, flaring from the elbow to the turned-back cuff
        prof = [(0.10, 0.350), (0.24, 0.334), (0.42, 0.312), (0.60, 0.292), (0.76, 0.272), (0.86, 0.274),
                (1.00, 0.288), (1.16, 0.288), (1.30, 0.278)]
        amps = [0.010, 0.018, 0.020, 0.016, 0.008, 0.018, 0.012, 0.008, 0.0]
        prof = [(z, max(0.235, r * (1.0 - 0.15 * ss(0.80, 1.05, z)))) for z, r in prof]
        c = [Vector((sx * (0.955 - 0.55 * max(0.0, z - 1.37) + 0.05 * ss(0.8, 0.15, z)), 0.0, z)) for z, _ in prof]
        xa, xb = 0.215, 0.055
        ex = [0.18 * ss(0.80, 0.35, z) for z, _ in prof]
        rows = [G.ring(cc + Vector((sx * 0.8 * 0.215 * e, 0, 0)), min(r, xa + xb * ss(0.85, 1.1, z)) * (1 + e),
                       r * 0.97 * (1 + e), 2.1, 12) for cc, (z, r), e in zip(c, prof, ex)]
        if V7():
            # v7: a bell sleeve: from the elbow (0.215) it flares to 0.33 at the cuff (no tube), the growth going
            # outward and to the front and back (the inner edge stays clear of the skirt as in v6)
            rows = []
            for cc, (z, r), e in zip(c, prof, ex):
                xh = min(r, xa + xb * ss(0.85, 1.1, z)) * (1 + e)
                k = ss(0.88, 0.30, z)
                x7 = max(xh, interp(z, [0.10, 0.30, 0.50, 0.70, 0.88], [0.330, 0.330, 0.300, 0.255, xh]))
                rows.append(G.ring(cc + Vector((sx * (0.8 * 0.215 * e + 0.92 * (x7 - xh)), 0, 0)), x7,
                                   r * 0.97 * (1 + e) * (1 + 0.10 * k), 2.1, 12))
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 12))
            c.append(cc)
            amps.append(0.0)
        cap = Vector((sx * 0.84, 0, 1.685))
        rows, F = fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L2_Habit", "wool", "sleeve", w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, cap)))
        # the turned-back cuff: the sleeve's linen lining rolled out over the wool (rolled up for the road)
        prof = [(0.07, 0.330), (0.085, 0.372), (0.16, 0.368), (0.23, 0.356), (0.245, 0.330)]
        ce, kx = 0.8 * 0.215 * 0.18, 1.18
        fx, fy = (1.30, 1.10) if V7() else (1.0, 1.0)  # v7: the cuff 1.3x across (bell sleeve), shifted outward
        ce += 0.92 * 0.322 * (fx - 1.0)
        rows = [G.ring(Vector((sx * (1.005 + ce), 0, z)), (r * xa / 0.33 + (0.02 if 0.08 < z < 0.24 else 0.0)
                       + 0.012) * kx * fx, r * 0.98 * kx * fy, 2.1, 12) for z, r in prof]
        rows, F = fold_rows(rows, [Vector((sx * (1.005 + ce), 0, z)) for z, _ in prof], [0.0, 0.012, 0.016, 0.01,
                                                                                            0.0], 4, phase=0.7)
        pcs.append(Piece("robe_cuff_" + side, "L2_Habit", "linen", "cuff_roll", side + "LowerArm", rows=rows,
                         closed=True, fold=F, inside=Vector((sx * (1.005 + ce), 0, 0.16)),
                         ))
        if V5():
            # v5: a shaded linen liner inside the sleeve's mouth (faces turned inward after the build, see
            # flip_liners): in the run the raised hand showed a black hole in the sleeve
            # a funnel from the cuff's mouth in to the wrist: it closes the sleeve's dark gap round the forearm
            lc = [Vector((sx * x_, 0.0, z)) for x_, z in ((1.036, 0.075), (1.012, 0.17), (0.962, 0.27))]
            la, lb = (0.262, 0.236, 0.182), (0.372, 0.300, 0.172)
            if V7():  # v7: the liner's mouth follows the wider cuff
                lc = [lc[0] + Vector((sx * 0.92 * 0.262 * 0.30, 0, 0)), lc[1] + Vector((sx * 0.92 * 0.236 * 0.15, 0, 0)),
                      lc[2]]
                la, lb = (0.262 * 1.30, 0.236 * 1.15, 0.182), (0.372 * 1.10, 0.300 * 1.05, 0.172)
            rows = [G.ring(cc, a_, b_, 2.1, 12) for cc, a_, b_ in zip(lc, la, lb)]
            pcs.append(Piece("liner_sleeve_" + side, "L2_Habit", "linen", "cuff_in", w_arm(side), rows=rows,
                             closed=True, inside=Vector((sx * 1.15, 0, 0.26))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 the hood and the shoulder cape (layered), L5_Glowa the hood's crown (rigid)

HEAD_C = Vector((0, 0, 2.54))
CAPE_HEM = (1.12, 0.96)  # (side, back): to the elbows, dipping at the back


def cape_wt(p):
    hd = ss(1.96, 2.20, p.z)
    base = K.w_shoulders(0.7, z0=1.72, z1=1.30, x0=0.62, x1=1.05)(p)
    out = {b: v * (1 - hd) for b, v in base.items()}
    if hd > 0:
        out["Head"] = hd
    return out


def hood_cape(under, under_shoulders, hb):
    """The pilgrim's hood worn up and its shoulder cape in one piece of wool: from the crown's brim round the back
    of the head, down the sides to the cheeks (the face open, the hair hidden), falling loose round the neck and on
    over the shoulders to the elbows (open a hand's width at the chest), its hem dipping at the back. Head above the
    jaw, then like a mozzetta (the sides over the arms partly with the upper arm). Lined in the faded blue."""
    hem_side, hem_back = CAPE_HEM
    bvh = grid_bvh(under)
    bvs = grid_bvh(under_shoulders)
    C = 35 if V4() else (31 if V3() else 25)

    def col_u(i):
        u = 2 * i / (C - 1) - 1
        if V3():  # denser columns at the face's sides (room for the gathered folds), sparser at the back
            u = 0.5 * u + 0.5 * math.sin(math.pi * u / 2)
        return u
    zs_top = [2.90, 2.62, 2.28, 1.98]
    spans = (111.0, 113.5, 118.0, 126.0)
    if V6():  # v6: two more rows over the head (room for the side panels' breaks); the face edge comes forward to
        # the head's front corners (the hood frames the face: no crown overhanging a face set back between curtains)
        zs_top = [2.90, 2.62, 2.45, 2.28, 2.13, 1.98]
        spans = tuple(interp(z, [1.98, 2.28, 2.62, 2.90], [136.0, 141.0, 141.0, 136.0]) for z in zs_top)
    if V7():  # v7: the hood is down: the cape rises only to a neckline round the collar (see neck rows below)
        zs_top, spans = [], ()
    rows = []
    for j, ztop in enumerate(zs_top):
        row = []
        for i in range(C):
            u = col_u(i)
            t = math.radians(90 - spans[j] * u)
            a = interp(ztop, [1.98, 2.28, 2.62, 2.90], [0.92, 0.86, 0.80, 0.715 if V4() else 0.735])
            side = abs(math.cos(t)) ** 2
            a -= interp(ztop, [1.98, 2.28, 2.62, 2.90], [0.01, 0.04, 0.045, 0.0]) * side
            back = max(0.0, math.sin(t))
            a += 0.04 * back * ss(2.95, 2.3, ztop)  # the hood sags into a soft bag at the back of the head
            n = interp(ztop, [1.98, 2.90], [2.4, 2.9])
            x, y = G.se(t, a, a * 0.98, n)
            if V4():  # v4: the back of the hood gathered in at the nape, a further 20-25% narrower there (the
                # sides too, so the outline from behind narrows between the head and the shoulders)
                wb = ss(-0.35, 1.0, math.sin(t))
                x *= 1.0 - (0.15 * back + 0.22 * wb) * ss(2.62, 1.98, ztop)
                y = 0.02 + (y - 0.02) * (1.0 - 0.06 * back * ss(2.62, 1.98, ztop))
            elif V3():  # the back of the hood 15% narrower low down (the cape's shoulder line shows from behind)
                x *= 1.0 - 0.15 * back * ss(2.75, 2.2, ztop)
            row.append(Vector((x, y, ztop)))
        rows.append(row)
    zs = [1.76, 1.64, 1.50, 1.36, 1.22, 1.08]
    for j, z in enumerate(zs):
        f = (j + 1) / len(zs)
        row = []
        for i in range(C):
            u = col_u(i)
            t = math.radians(90 - lerp(134.0, 158.0, f ** 0.8) * u)
            back = max(0.0, math.sin(t))
            zz = z
            if j == len(zs) - 1:
                zz = lerp(hem_side, hem_back, back ** 1.3) - 0.035 * math.sin(11.3 * i) - 0.02 * math.sin(4.1 * i)
            elif f > 0.5:
                zz = z - (1.08 - lerp(hem_side, hem_back, back ** 1.3)) * ((f - 0.5) / 0.5) ** 1.5 * 0.9
            d = Vector((math.cos(t), math.sin(t), 0))
            best = 0.0
            for dz in (-0.05, 0.0, 0.05):
                hh = ray_out(bvs if zz > 1.18 else bvh, Vector((0, 0.02, zz + dz)), d)
                if hh[0] is not None:
                    best = max(best, (Vector((hh[0].x, hh[0].y - 0.02, 0))).length)
            r = (best or 0.8) + 0.05 + 0.11 * f ** 1.3
            row.append(Vector((0, 0.02, zz)) + d * r)
        rows.append(row)
    n_top = len(zs_top)
    if V7():
        # v7: two rows of a soft neckline over the collar, open at the chest (the hood's roll lies over their back
        # and sides): 0.045 off the habit's collar, the opening as the cape's
        neck = []
        for z, span in ((1.915, 126.0), (1.85, 130.0)):
            row = []
            for i in range(C):
                u = col_u(i)
                t = math.radians(90 - span * u)
                d = Vector((math.cos(t), math.sin(t), 0))
                hh = ray_out(bvs, Vector((0, 0.02, z)), d)
                r = (Vector((hh[0].x, hh[0].y - 0.02, 0)).length if hh[0] is not None else 0.5) + 0.045
                row.append(Vector((0, 0.02, z)) + d * r)
            neck.append(row)
        rows = neck + rows
        n_top = len(neck)
    for j in range(n_top, len(rows)):  # a cape falls, it does not hug: the radius never shrinks going down
        for i in range(C):
            pa, p = rows[j - 1][i], rows[j][i]
            ra = Vector((pa.x, pa.y - 0.02, 0)).length
            rp = Vector((p.x, p.y - 0.02, 0)).length
            if rp < ra - 0.02 and (pa.y > 0.1 or rows[j][i].z < 1.4):
                d = Vector((p.x, p.y - 0.02, 0)).normalized()
                rows[j][i] = Vector((0, 0.02, p.z)) + d * (ra - 0.02)
    rows = rows[::-1]  # hem first
    cents = [Vector((0, 0.02, sum(q.z for q in r) / len(r))) for r in rows]
    amps = [0.042, 0.036, 0.026, 0.016, 0.008, 0.004, 0.014, 0.024, 0.018, 0.0]
    if V6():
        amps = [0.042, 0.036, 0.026, 0.016, 0.008, 0.004, 0.014, 0.019, 0.024, 0.021, 0.018, 0.0]
    if V7():
        amps = [0.042, 0.036, 0.026, 0.016, 0.008, 0.004, 0.003, 0.0]
    rows, F = fold_rows(rows, cents, amps, 13, phase=0.9, edge_fade=0.06, closed=False)
    if V3() and not V7():
        # the hood's sides by the face gathered into 2-3 soft folds (outward only, so never into the head); rows are
        # hem first: the hood rows are the last four (z 1.98, 2.28, 2.62, 2.90), the first cape row under them
        famp = {1.76: 0.016, 1.98: 0.034, 2.28: 0.042, 2.62: 0.030, 2.90: 0.0}
        if V6():  # v6: the gathered strands at the face halved (they read as straight locks of hair)
            famp = {1.76: 0.008, 1.98: 0.016, 2.13: 0.018, 2.28: 0.020, 2.45: 0.018, 2.62: 0.014, 2.90: 0.0}
        for j, row in enumerate(rows):
            z0 = round(sum(q.z for q in row) / len(row), 2)
            amp = next((v for zk, v in famp.items() if abs(zk - z0) < 0.06), 0.0)
            if amp <= 0:
                continue
            for i, q in enumerate(row):
                au = abs(col_u(i))
                if au < 0.56:
                    continue
                w = (au - 0.56) / 0.44
                g = 0.5 * (1 - math.cos(2 * math.pi * 2.5 * w)) * ss(0.0, 0.12, w)
                d = Vector((q.x, q.y - 0.02, 0)).normalized()
                row[i] = q + d * (amp * g)
                F[j][i] = max(F[j][i], 2 * g - 1) if g > 0.5 else min(F[j][i], 2 * g - 1)
    if V4() and not V7():
        # v4: two soft vertical folds down the back of the hood, from the crown to the shoulder blades (outward only)
        famp = {1.50: 0.012, 1.64: 0.030, 1.76: 0.040, 1.98: 0.046, 2.28: 0.040, 2.62: 0.026, 2.90: 0.008}
        if V6():
            famp.update({2.13: 0.044, 2.45: 0.033})
        for j, row in enumerate(rows):
            z0 = round(sum(q.z for q in row) / len(row), 2)
            amp = next((v for zk, v in famp.items() if abs(zk - z0) < 0.06), 0.0)
            if amp <= 0:
                continue
            for i, q in enumerate(row):
                u = col_u(i)
                g = math.exp(-((u - 0.18) / 0.09) ** 2) + 0.85 * math.exp(-((u + 0.21) / 0.085) ** 2)
                g -= 0.35 * math.exp(-(u / 0.08) ** 2)  # a shallow hollow between them
                d = Vector((q.x, q.y - 0.02, 0)).normalized()
                row[i] = q + d * (amp * max(g, -0.3))
                F[j][i] = max(-1.0, min(1.0, F[j][i] + 1.6 * g))
    if V6() and not V7():
        # v6: the side panels by the cheeks broken by folds, not straight locks: the face edge zigzags forward and
        # back (a kink every row, two breaks down the cheek) and a fold ridge runs slantwise from the temple down
        # and back across the panel (outward only)
        kink = {2.62: 5.5, 2.45: 1.0, 2.28: -4.5, 2.13: 0.0, 1.98: 3.5}
        lip = {2.62: 0.0, 2.45: 0.012, 2.28: 0.034, 2.13: 0.014, 1.98: 0.0}
        for j, row in enumerate(rows):
            z0 = round(sum(q.z for q in row) / len(row), 2)
            key = next((zk for zk in kink if abs(zk - z0) < 0.05), None)
            if key is None:
                continue
            uc = interp(key, [1.98, 2.90], [0.64, 0.90])
            for i, q in enumerate(row):
                au = abs(col_u(i))
                d = Vector((q.x, q.y - 0.02, 0)).normalized()
                g = math.exp(-((au - uc) / 0.075) ** 2)
                k = ss(0.80, 1.0, au)
                q = q + d * (0.036 * g + lip[key] * k)
                phi = -math.copysign(1.0, q.x) * math.radians(kink[key]) * k
                c0 = Vector((0, 0.02, q.z))
                row[i] = c0 + Matrix.Rotation(phi, 3, Z) @ (q - c0)
                F[j][i] = max(-1.0, min(1.0, F[j][i] + 1.4 * g + 0.8 * k * (1 if lip[key] > 0.02 else 0)))
    push_out_head(rows, hb, 0.075, HEAD_C)
    if V3():  # the face edge hugs the cheeks (0.03): no deep black slot between the face and the hood's side
        for row in rows:
            if row[0].z < 1.95:
                continue
            for i, q in enumerate(row):
                au = abs(col_u(i))
                if au < 0.90:
                    continue
                k = ss(0.90, 0.99, au)
                d = q - HEAD_C
                dn = d.normalized()
                hit = hb.ray_cast(HEAD_C, dn, 5.0)
                if hit[0] is not None:
                    h = (hit[0] - HEAD_C).length
                    row[i] = HEAD_C + dn * lerp(d.length, h + 0.03, k)
    push_out_bvh(rows, bvs, 0.065, lambda z: Vector((0, 0.02, z)), z_max=1.95, spread=(-8.0, 0.0, 8.0))
    for row in rows:  # pushed points smoothed into their row (the radius only grows)
        if row[0].z > 1.9:
            continue
        for _ in range(3):
            rr = [Vector((q.x, q.y - 0.02, 0)).length for q in row]
            for i in range(1, len(row) - 1):
                m = 0.5 * (rr[i - 1] + rr[i + 1])
                if m > rr[i]:
                    q = row[i]
                    d = Vector((q.x, q.y - 0.02, 0)).normalized()
                    row[i] = Vector((0, 0.02, q.z)) + d * (0.5 * (m + rr[i]))
    pcs = [Piece("hood_cape", "L6_Kaptur", "wool", "cape", cape_wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.014, "style": "cape_lining", "slot": "wool", "density": 0.45},
                 inside=Vector((0, 0.0, 1.9)))]
    return pcs, rows


def crown(hb, hood=None):
    """The hood's crown (rigid, Head): a rolled brim over the forehead where the hood's front edge is turned back
    (it covers the seam to the layered hood), then a soft dome rising into a peak that leans back (the outline
    over the head that reads from behind), a small scallop badge pinned to the brim."""
    if V4():
        return crown_v4(hb, hood)
    if V3():
        return crown_v3(hb)
    pk_back, pk_lean = cfg()["peak"]
    prof = [(2.84, 0.746, 0.0), (2.865, 0.752, 0.0), (2.925, 0.754, 0.0), (2.96, 0.750, 0.0), (3.06, 0.738, 0.01),
            (3.17, 0.716, 0.03), (3.27, 0.660, 0.07), (3.35, 0.560, 0.13), (3.42, 0.420, 0.21),
            (3.47, 0.260, 0.30), (3.50, 0.110, 0.38)]
    rows = []
    for z, a, lean in prof:
        h = ss(2.96, 3.6, z)
        zz = z + pk_back * h ** 1.6
        cy = lean * (pk_lean / 0.20) * 1.0
        rows.append(G.ring(Vector((0, cy, zz)), a, a * 0.97, 3.0 if z < 3.2 else 2.6, 22))
    push_out_head(rows, hb, 0.03, HEAD_C)
    cents = [r_[0] * 0 + Vector((0, sum(q.y for q in r_) / len(r_), r_[0].z)) for r_ in rows]
    rows, F = fold_rows(rows, cents, [0.0, 0.004, 0.008, 0.012, 0.020, 0.028, 0.030, 0.026, 0.018, 0.008, 0.0], 5,
                        phase=0.4, second=0.5)
    tip = rows[-1][0] * 0 + Vector((0, sum(q.y for q in rows[-1]) / len(rows[-1]) + 0.04, rows[-1][0].z + 0.05))
    pcs = [Piece("hood_crown", "L5_Glowa", "wool", "crown", "Head", rows=rows, closed=True, fold=F,
                 caps=(None, tip), inside=HEAD_C)]
    # the scallop badge on the brim, over the forehead's left
    c = Vector((0.26, -0.80, 2.905))
    pcs += shell(c, Vector((0.2, -1, 0.15)), 0.16, "badge_shell", "L5_Glowa", "Head", ribs=9, rows_n=3)
    return pcs


def crown_v3(hb):
    """v3: the crown as soft cloth, not a helmet: 30 columns and 15 rows, a rounder section (superellipse 2.4-2.2),
    the brim's rolled edge rounded, and the peak bent a further 22 degrees back (a curved spine, every row turned
    round a pivot over the back of the head by its share of the bend)."""
    pk_back, pk_lean = cfg()["peak"]
    prof = [(2.84, 0.742, 0.0), (2.855, 0.752, 0.0), (2.885, 0.757, 0.0), (2.925, 0.756, 0.0), (2.96, 0.752, 0.0),
            (3.01, 0.746, 0.004), (3.06, 0.737, 0.01), (3.115, 0.726, 0.018), (3.17, 0.708, 0.03),
            (3.22, 0.684, 0.048), (3.27, 0.646, 0.07), (3.32, 0.586, 0.10), (3.37, 0.505, 0.14),
            (3.42, 0.400, 0.20), (3.465, 0.270, 0.28), (3.50, 0.130, 0.37)]
    extra = math.radians(22.0)
    pivot_z = 3.06
    rows = []
    for z, a, lean in prof:
        h = ss(2.96, 3.6, z)
        zz = z + pk_back * h ** 1.6
        cy = lean * (pk_lean / 0.20) * 1.0
        n = interp(z, [2.84, 3.0, 3.3, 3.5], [2.7, 2.6, 2.35, 2.2])
        ring = G.ring(Vector((0, cy, zz)), a, a * 0.97, n, 30)
        bend = extra * ss(3.0, 3.5, z) ** 1.3
        if bend > 0:
            rot = Matrix.Rotation(-bend, 3, X)
            pv = Vector((0, 0.04, pivot_z))
            ring = [pv + rot @ (q - pv) for q in ring]
        rows.append(ring)
    push_out_head(rows, hb, 0.03, HEAD_C)
    cents = [Vector((0, sum(q.y for q in r_) / len(r_), sum(q.z for q in r_) / len(r_))) for r_ in rows]
    amps = [0.0, 0.003, 0.005, 0.007, 0.009, 0.012, 0.016, 0.020, 0.024, 0.027, 0.028, 0.026, 0.021, 0.015, 0.008,
            0.0]
    rows, F = fold_rows(rows, cents, amps, 5, phase=0.4, second=0.5)
    last = rows[-1]
    lc = sum(last, Vector()) / len(last)
    axis = (lc - sum(rows[-3], Vector()) / len(rows[-3])).normalized()
    tip = lc + axis * 0.06
    pcs = [Piece("hood_crown", "L5_Glowa", "wool", "crown", "Head", rows=rows, closed=True, fold=F,
                 caps=(None, tip), inside=HEAD_C)]
    c = Vector((0.27, -0.80, 2.905))
    pcs += shell(c, Vector((0.2, -1, 0.15)), 0.16, "badge_shell", "L5_Glowa", "Head", ribs=7, rows_n=2)
    return pcs


def liripipe(crown_pc, hood_pc, under=None):
    """The hood's tail (liripipe): from the crown's peak it falls back over the hood and down the back to the
    shoulder blades, tapering, a knotted end with a short tassel: the hood's outline from behind. Layered with the
    hood (Head above the jaw, then the UpperTorso)."""
    if V5():
        return liripipe_v5(crown_pc, hood_pc, under)
    if V4():
        return liripipe_v4(crown_pc, hood_pc, under)
    if V3():
        return liripipe_v3(crown_pc, hood_pc, under)
    bvh = grid_bvh([crown_pc, hood_pc])
    top = crown_pc.caps[1]
    pts = []
    n = 13
    for k in range(n + 1):
        f = k / n
        z = lerp(top.z - 0.05, 1.80, f)
        r = lerp(0.12, 0.05, f ** 0.8)
        hit = bvh.ray_cast(Vector((0, 4.0, z)), Vector((0, -1, 0)), 8.0)
        y = (hit[0].y if hit[0] is not None else 0.8) + r + 0.03
        y = max(y, top.y + 0.04 * (1 - f))
        pts.append(Vector((0.03 * math.sin(f * 3.0), y, z)))
    for k in range(1, n):  # smooth (no kinks over the brim's step)
        pts[k].y = max(pts[k].y, 0.5 * (pts[k - 1].y + pts[k + 1].y))
    pts = pts[::-1]  # bottom first
    rad = lambda f: lerp(0.05, 0.12, (f) ** 1.25)  # noqa: E731
    pcs = [Piece("hood_tail", "L6_Kaptur", "wool", "tail", cape_wt,
                 rows=G.tube_rows(pts, rad, 6, closed_path=False), closed=True,
                 caps=(None, pts[-1] + Vector((0, -0.05, 0.06))), inside=pts[len(pts) // 2] - Vector((0, 0.02, 0)))]
    end = pts[0]
    rows = G.lathe(end, Z, [(0.035, -0.02), (0.065, 0.0), (0.07, 0.04), (0.045, 0.07)], 6)
    pcs.append(Piece("hood_tail_knot", "L6_Kaptur", "wool", "tail", w_fixed(cape_wt(end)), rows=rows, closed=True,
                     uvmode="norm", inside=end + Vector((0, 0, 0.03))))
    pcs.append(tassel(end + Vector((0, 0, -0.015)), "hood_tail_tassel", "L6_Kaptur", w_fixed(cape_wt(end)), 0.13,
                      0.045, 6))
    pcs[-1].style = "tassel_blue"
    pcs[-1].share = None
    return pcs


TAIL_X = -0.15  # v3: the tail a little right of the spine (the staff crosses the back from the left shoulder)
TAIL_END = 0.40  # v3: the tail's knot on the sash


def tail_wt(p):
    """The tail: the hood's weights to the cape's hem, then the UpperTorso (it hangs off the back, not on it)."""
    if p.z > 1.3:
        return cape_wt(p)
    return {"UpperTorso": 1.0}


def liripipe_v3(crown_pc, hood_pc, under):
    """v3: the hood's tail as the outfit's signature from behind: from the bent peak over the back of the hood, then
    a wide flat band of wool (0.27 at the top, 0.19 at the knot) hanging free 0.12 off the cape and the back down to
    the sash, a knot and a big blue tassel. It hangs: going down it may come closer to the back only slowly."""
    bvh = grid_bvh([crown_pc, hood_pc] + list(under or []))
    top = crown_pc.caps[1]
    gap = 0.12
    n = 22
    zs = [lerp(top.z - 0.02, TAIL_END, (k / n) ** 1.15) for k in range(n + 1)]
    pts = []
    for k, z in enumerate(zs):
        f = k / n
        x = lerp(0.0, TAIL_X, ss(0.0, 0.35, f))
        best = None
        for dx in (-0.12, 0.0, 0.12):
            hit = bvh.ray_cast(Vector((x + dx, 4.0, z)), Vector((0, -1, 0)), 8.0)
            if hit[0] is not None:
                best = hit[0].y if best is None else max(best, hit[0].y)
        y = (best if best is not None else 0.6) + lerp(0.02, gap, ss(0.0, 0.3, f)) + 0.05
        if k == 0:
            y = max(y, top.y)
        pts.append(Vector((x, y, z)))
    for k in range(1, len(pts)):  # hanging: going down it moves in at most 0.3 per stud
        dz = pts[k - 1].z - pts[k].z
        pts[k].y = max(pts[k].y, pts[k - 1].y - 0.3 * dz)
    for _ in range(2):  # smooth
        for k in range(1, len(pts) - 1):
            pts[k].y = max(pts[k].y, 0.5 * (pts[k - 1].y + pts[k + 1].y))
    pts = pts[::-1]  # bottom first
    rows = []
    m = len(pts)
    for k, c in enumerate(pts):
        f = k / (m - 1)  # 0 bottom, 1 top
        t = (pts[min(k + 1, m - 1)] - pts[max(k - 1, 0)]).normalized()
        across = X.copy()
        dep = t.cross(across).normalized()
        if dep.y < 0:
            dep = -dep
        hw = lerp(0.095, 0.135, ss(0.0, 0.55, f)) * (1.0 - 0.55 * ss(0.85, 1.0, f))
        hd = lerp(0.06, 0.08, f) * (1.0 - 0.4 * ss(0.85, 1.0, f))
        ring = []
        for i in range(8):
            a = 2 * math.pi * i / 8
            sx = math.cos(a)
            sy = math.sin(a)
            ring.append(c + across * (hw * sx) + dep * (hd * sy))
        rows.append(ring)
    tipc = pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.05
    pcs = [Piece("hood_tail", "L6_Kaptur", "wool", "tail", tail_wt, rows=rows, closed=True,
                 caps=(None, tipc), inside=pts[m // 2] - Vector((0, 0.01, 0)))]
    end = pts[0]
    wend = w_fixed(tail_wt(end))
    kr = G.lathe(end, Z, [(0.06, -0.035), (0.10, 0.0), (0.105, 0.05), (0.07, 0.09)], 8, squash=0.7)
    pcs.append(Piece("hood_tail_knot", "L6_Kaptur", "wool", "tail", wend, rows=kr, closed=True, uvmode="norm",
                     caps=(end - Z * 0.035, end + Z * 0.09), inside=end + Vector((0, 0, 0.03))))
    pcs.append(tassel(end + Vector((0, 0, -0.025)), "hood_tail_tassel", "L6_Kaptur", wend, 0.26, 0.09, 8))
    pcs[-1].style = "tassel_blue"
    pcs[-1].share = None
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# v4: the hood as soft wool with a long peak (liripipe) pulled back and down over the nape, its tail a tapering
# rope of cloth with folds and an S bend, the end and its tassel on their own bone (it swings in the walk and run)
CROWN4_O = Vector((0, 0.04, 2.76))  # a point inside the dome (the columns' rays start here)
CROWN4_P = Vector((0, math.cos(math.radians(22.0)), math.sin(math.radians(22.0))))  # where the peak leaves it
CROWN4_TIP = Vector((-0.27, 1.27, 2.27))  # the peak's end: >= 0.3 behind the hood's back, lower than its root
CROWN4_TIP_DIR = Vector((-0.22, 0.12, -0.97)).normalized()
CROWN4_TOP = 3.30  # v3's dome stood ~0.15 higher (and rose straight into an upright peak)
CROWN5_TIP = Vector((0.0, 1.36, 2.20))  # v5: nearer the spine (the light tail hangs from it as the back's axis)
CROWN5_TIP_DIR = Vector((0.0, 0.16, -0.985)).normalized()
# v6: the peak's end over the crown and back (a horn that breaks the outline over the head), leaning a little to the
# right (the player camera looks from behind the left shoulder: the lean carries it out past the dome's edge); the
# tail only starts there. Its root is higher on the dome (P at 50 degrees), so no fin fills the nape under it.
CROWN6_TIP = Vector((-0.48, 0.86, 3.74))
CROWN6_TIP_DIR = Vector((-0.55, 0.30, 0.78)).normalized()
CROWN6_P = Vector((-0.10, math.cos(math.radians(50.0)), math.sin(math.radians(50.0)))).normalized()
CROWN4 = {}  # filled by crown_v4: the peak's spine and radius (the tail starts inside its end)


def crown4_rh(z, top=None):
    """The dome's horizontal radius at height z: the brim's 0.756 up to z 2.96, then a soft superellipse to the
    top (lowered 0.15 against v3)."""
    if z <= 2.87:
        # below the forehead's brim only the back reaches: there the crown laps over the hood's back (its seam runs
        # down from the forehead to behind the ears, no level ledge round the head)
        return max(0.735, interp(z, [2.30, 2.62, 2.87], [0.93, 0.89, 0.80]))
    t = (z - 2.87) / ((top or CROWN4_TOP) - 2.87)
    if t >= 1.0:
        return 0.0
    return 0.735 * (1.0 - t ** 1.85) ** (1 / 1.85)


def crown4_hit(d):
    """The dome's surface along the unit direction d from CROWN4_O (bisection on the radius)."""
    lo, hi = 0.05, 2.0
    for _ in range(40):
        m = 0.5 * (lo + hi)
        q = CROWN4_O + d * m
        yy = q.y - 0.02
        top = CROWN4_TOP
        if V5():  # v5: the dome's front 0.05 higher (a rounder soft hood rising from the forehead, not a flat beret)
            top += 0.05 * min(1.0, max(0.0, -yy / 0.55))
        rho = math.hypot(q.x, yy / (0.985 if yy > 0 else 0.875))  # flatter over the forehead (no cap brim)
        if rho < crown4_rh(q.z, top):
            lo = m
        else:
            hi = m
    return CROWN4_O + d * lo


def bezier3(a, b, c, d, t):
    u = 1 - t
    return a * u ** 3 + b * (3 * u * u * t) + c * (3 * u * t * t) + d * t ** 3


def crown_v4(hb, hood=None):
    """v4: no helmet. A rolled brim in the wool (no blue hoop, no sewn meridians), a low soft dome 0.15 under v3's
    with a sag in the cloth over the left brow and folds running up into the peak, and the peak itself pulled out of
    the back of the dome, curling back and down past the hood's outline (>= 0.3) to a blunt end over the nape: the
    beak the tail hangs from. Columns run from the brim to the peak's end (every column ends in the peak)."""
    C = 28
    ts = [math.radians(90.0 + 360.0 * i / C) for i in range(C)]  # from the back, counter-clockwise (as G.ring)
    brim = [(2.80, -0.013), (2.82, 0.0), (2.85, 0.004), (2.88, -0.001)]
    if V5():  # v5: hardly any roll (the roll's lip made a hard level step at the temples)
        brim = [(2.80, -0.05), (2.82, -0.018), (2.85, -0.004), (2.88, 0.0)]  # the edge tucked in to the head
    rows = []
    for z, da in brim:
        row = []
        for t in ts:
            bk = max(0.0, math.sin(t)) ** 1.4
            sd = math.cos(t) ** 2 * ss(-0.75, 0.0, math.sin(t))
            if V6():  # v6: the face opening an arch: the edge drops at the face's corners onto the hood's edge
                sd = ss(-0.98, -0.70, math.sin(t)) if math.sin(t) < 0 else math.cos(t) ** 2
            zz = z - 0.32 * bk - 0.13 * sd  # the edge drops over the ears and to z ~2.5 at the back, over the hood
            a = lerp(0.735, crown4_rh(zz), bk) + da
            row.append(Vector((0, 0.02, zz)) + Vector((math.cos(t), math.sin(t) * (0.985 if math.sin(t) > 0
                                                                                   else 0.875), 0)) * a)
        rows.append(row)
    P = CROWN6_P if V6() else CROWN4_P
    psi_n = math.radians(27.0 if V6() else 33.0)  # the peak's root: 40 degrees round P, but never below the brim (at the back the
    # root is the brim itself, so the peak's underside starts at the back of the head: no hairpin there)
    ND = 9
    dome_cols, tans = [], []
    for i, t in enumerate(ts):
        b = rows[-1][i]
        db = (b - CROWN4_O).normalized()
        psi_b = math.acos(max(-1.0, min(1.0, db.dot(P))))
        ax = P.cross(db)
        ax = ax.normalized() if ax.length > 1e-6 else X.copy()
        pe = min(psi_b, psi_n)
        col = []
        for k in range(1, ND + 1):
            s = k / ND
            psi = lerp(psi_b, pe, s)
            d = Matrix.Rotation(psi, 3, ax) @ P
            col.append(crown4_hit(d.normalized()) if psi_b > pe + 1e-4 else b.copy())
        dome_cols.append(col)
        tans.append((col[-1] - col[-2]).normalized() if psi_b > pe + 0.05 else None)
    for k in range(ND):
        rows.append([dome_cols[i][k] for i in range(C)])
    neck = rows[-1]
    N = sum(neck, Vector()) / C
    T = CROWN6_TIP if V6() else (CROWN5_TIP if V5() else CROWN4_TIP)
    td = CROWN6_TIP_DIR if V6() else (CROWN5_TIP_DIR if V5() else CROWN4_TIP_DIR)
    r_end = 0.10 if V6() else (0.135 if V5() else 0.10)  # v5: the end as wide as the light tail (0.26)
    u0, v0 = G.frame(P)
    q_rot = P.rotation_difference(td).to_matrix()
    u1, v1 = q_rot @ u0, q_rot @ v0
    tips = []
    for i, q in enumerate(neck):
        dq = q - N
        ph = math.atan2(dq.dot(v0), dq.dot(u0))
        tips.append(T + (u1 * math.cos(ph) + v1 * math.sin(ph)) * r_end)
    NP = 9 if V6() else 10  # v6: one row less in the peak, one more for its rounded end
    curves = []
    for i, q in enumerate(neck):
        ti = tips[i]
        L = (ti - q).length
        tg = tans[i] if tans[i] is not None else (ti - q).normalized()
        if V6():  # v6: the columns leave the dome along the horn's axis too (no pinched neck: a full horn)
            tg = (tg * 0.45 + (T - N).normalized() * 0.55).normalized()
        curves.append((q, q + tg * (0.38 * L), ti - td * (0.36 * L), ti))
    spine = []
    for k in range(1, NP + 1):
        w = k / NP
        row = [bezier3(*cv, w) for cv in curves]
        if V6():  # v6: a full horn, not a spout: the middle of the peak 15-20% fuller than a straight taper
            c0 = sum(row, Vector()) / C
            sc = 1.0 + 1.2 * w * (1.0 - w) ** 1.5
            row = [c0 + (x_ - c0) * sc for x_ in row]
        rows.append(row)
        c = sum(row, Vector()) / C
        spine.append((c, None, sum((x_ - c).length for x_ in row) / C))
    if V6():  # v6: the horn's end rounded (a blunt felt tip, not a cut pipe)
        rows.append([T + td * 0.05 + (x_ - T) * 0.62 for x_ in rows[-1]])
    CROWN4.update(spine=spine, end=T, end_dir=td, r_end=r_end, neck_row=len(rows) - NP - 1 - (1 if V6() else 0),
                  brim_rows=len(brim))
    # folds running up the dome into the peak (irregular: 5 ridges of different width and height, none at the
    # front), and a soft sag where the cloth slumps over the left brow
    ridges = [(18.0, 0.030, 16.0), (58.0, 0.036, 20.0), (103.0, 0.026, 14.0), (138.0, 0.034, 18.0),
              (172.0, 0.022, 15.0), (-38.0, 0.028, 17.0)]
    if V5():  # v5: one soft fold from the forehead over the dome into the peak (the front column), the sides calmer
        ridges = [(18.0, 0.026, 16.0), (58.0, 0.030, 20.0), (103.0, 0.022, 14.0), (138.0, 0.028, 18.0),
                  (-38.0, 0.024, 17.0), (180.0, 0.030, 15.0)]
    R = len(rows)
    F = [[0.0] * C for _ in range(R)]
    nb = len(brim)
    for j in range(nb, R):
        s = (j - nb + 1) / (R - nb)
        env = ss(0.0, 0.25, s) * (1.0 - ss(0.75, 1.0, s))
        cen = sum(rows[j], Vector()) / C
        for i, t in enumerate(ts):
            tdeg = math.degrees(t) - 90.0  # 0 = back, +- 180 = front
            g = 0.0
            for rc, amp, wd in ridges:
                dd = (tdeg - rc + 180.0) % 360.0 - 180.0
                g += amp * math.exp(-(dd / wd) ** 2)
            q = rows[j][i]
            nrm = (q - cen).normalized()
            rows[j][i] = q + nrm * (g * env)
            F[j][i] = min(1.0, g / 0.03) * env * 2 - 0.4
    sag_c = Vector((0.30, -0.32, 3.16)) if not os.environ.get("PG_NOSAG") else Vector((9, 9, 9))
    for j in range(nb, nb + ND):
        for i in range(C):
            q = rows[j][i]
            k = math.exp(-((q - sag_c).length / 0.32) ** 2)
            if k > 0.02:
                rows[j][i] = q - (q - Vector((0, 0.04, 2.70))).normalized() * ((0.022 if V5() else 0.035) * k)
    push_out_head(rows, hb, 0.03, HEAD_C)
    if hood is not None:  # the lapped back over the hood (and its folds): 0.02 clear
        push_out_bvh(rows, grid_bvh([hood]), 0.025, lambda z: Vector((0, 0.02, z)), z_max=2.95,
                     spread=(-6.0, 0.0, 6.0))
        if V6():  # v6: the crown's lower edge laid down onto the hood (0.010 at the edge, graded over 6 rows):
            # the brim sinks into the hood, no ledge round the head
            hbv = grid_bvh([hood])
            for j in range(min(6, len(rows))):
                tgt = 0.010 + 0.008 * j
                for i, q in enumerate(rows[j]):
                    loc, _n, _ix, d = hbv.find_nearest(q)
                    if loc is not None and tgt < d < 0.15:
                        rows[j][i] = loc + (q - loc).normalized() * tgt
    tip = T + td * (0.085 if V6() else 0.07)
    pcs = [Piece("hood_crown", "L5_Glowa", "wool", "crown", "Head", rows=rows, closed=True, fold=F,
                 caps=(None, tip), inside=HEAD_C)]
    c = Vector((0.27, -0.695, 2.845))
    pcs += shell(c, Vector((0.2, -1, 0.15)), 0.16, "badge_shell", "L5_Glowa", "Head", ribs=7, rows_n=2)
    return pcs


TAIL4_END = 0.46  # the knot over the sash
TAIL4_HINGE_Z = 1.62  # bone HoodTail (parent UpperTorso), across the shoulder blades
TAIL4 = {}


def tail_wt4(p):
    """The tail: Head at the peak, the hood's weights to the shoulder blades, then the bone HoodTail and the knot's
    span the bone HoodTailEnd (both swing back like ClothSway)."""
    if p.z > TAIL4_HINGE_Z:
        return cape_wt(p)
    k = ss(TAIL4_HINGE_Z, TAIL4_HINGE_Z - 0.38, p.z)
    e = ss(TAIL4_END + 0.16, TAIL4_END + 0.02, p.z)
    w = {}
    if 1 - k > 1e-3:
        w["UpperTorso"] = 1 - k
    if k * (1 - e) > 1e-3:
        w["HoodTail"] = k * (1 - e)
    if k * e > 1e-3:
        w["HoodTailEnd"] = k * e
    return w


def liripipe_v4(crown_pc, hood_pc, under):
    """v4: the tail as a shape, not a board: out of the peak's blunt end (inside it), turning from the peak's
    back-and-down to hanging, it settles 0.07-0.10 off the cape and the back and tapers 0.19 -> 0.08 to the knot,
    with an S bend (side to side and in and out) and three lengthwise folds that twist a little going down. Wool
    only a tone lighter than the hood. The knot and a blue tassel 1.5x on the bone HoodTailEnd."""
    bvh = grid_bvh([hood_pc] + list(under or []))
    T, td, r_end = CROWN4["end"], CROWN4["end_dir"], CROWN4["r_end"]
    start = T - td * 0.10 + Vector((0, -0.02, 0.0))
    n = 26
    z_top = start.z
    pts = []
    for k in range(n + 1):
        f = k / n
        z = lerp(z_top, TAIL4_END, f ** 1.08)
        x = lerp(start.x, -0.13, ss(0.0, 0.45, f)) - 0.07 * math.sin(math.pi * 1.7 * f) * ss(0.0, 0.15, f)
        best = None
        for dx in (-0.10, 0.0, 0.10):
            hit = bvh.ray_cast(Vector((x + dx, 4.0, z)), Vector((0, -1, 0)), 8.0)
            if hit[0] is not None:
                best = hit[0].y if best is None else max(best, hit[0].y)
        hw = lerp(0.095, 0.04, f ** 1.5)
        rest = (best if best is not None else 0.6) + 0.025 + 0.55 * hw + 0.02 * math.sin(math.pi * 2.0 * f)
        y = rest
        if k == 0:
            y = start.y
        pts.append(Vector((x, y, z)))
    # from the peak's end it swings in towards the back like a hanging cloth (an arc, never a kink)
    y0 = pts[0].y
    for k in range(1, len(pts)):
        f = k / n
        lim = y0 - (pts[0].z - pts[k].z) * lerp(0.35, 1.6, ss(0.0, 0.22, f))
        pts[k].y = max(pts[k].y, lim)
    for _ in range(3):
        for k in range(1, len(pts) - 1):
            pts[k].y = 0.5 * pts[k].y + 0.25 * (pts[k - 1].y + pts[k + 1].y)
    for k in range(len(pts)):  # never closer than the clearance after smoothing
        f = k / n
        hit = bvh.ray_cast(Vector((pts[k].x, 4.0, pts[k].z)), Vector((0, -1, 0)), 8.0)
        if hit[0] is not None and k > 0:
            pts[k].y = max(pts[k].y, hit[0].y + 0.02 + 0.55 * lerp(0.095, 0.04, f ** 1.5))
    pts = pts[::-1]  # bottom first
    m = len(pts)
    rows, F = [], []
    S = 12
    for k, c in enumerate(pts):
        f = 1 - k / (m - 1)  # 0 at the top, 1 at the knot
        tg = (pts[min(k + 1, m - 1)] - pts[max(k - 1, 0)]).normalized()
        across = (X - tg * X.dot(tg)).normalized()
        dep = tg.cross(across).normalized()
        if dep.y < 0:
            dep = -dep
        hw = lerp(0.095, 0.04, f ** 1.5)
        hd = 0.55 * hw + 0.012
        ring, fr = [], []
        for i in range(S):
            a = 2 * math.pi * i / S
            fold = math.sin(3 * a + 2.4 * f + 0.6)
            amp = 1.0 + 0.20 * fold * ss(0.0, 0.12, f)
            ring.append(c + across * (hw * amp * math.cos(a)) + dep * (hd * amp * math.sin(a)))
            fr.append(fold)
        rows.append(ring)
        F.append(fr)
    pcs = [Piece("hood_tail", "L6_Kaptur", "wool", "tail", tail_wt4, rows=rows, closed=True, fold=F,
                 caps=(None, pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.03),
                 inside=pts[m // 2] - Vector((0, 0.005, 0)))]
    end = pts[0]
    TAIL4.update(top=pts[-1], end=end.copy(), hinge=None)
    hz = TAIL4_HINGE_Z
    hp = min(pts, key=lambda q: abs(q.z - hz))
    TAIL4["hinge"] = Vector((hp.x, hp.y, hz))
    wend = w_fixed({"HoodTailEnd": 1.0})
    kr = G.lathe(end, Z, [(0.04, -0.03), (0.07, 0.0), (0.072, 0.04), (0.05, 0.075)], 8, squash=0.75)
    pcs.append(Piece("hood_tail_knot", "L6_Kaptur", "wool", "tail", wend, rows=kr, closed=True, uvmode="norm",
                     caps=(end - Z * 0.03, end + Z * 0.075), inside=end + Vector((0, 0, 0.02))))
    pcs.append(tassel(end + Vector((0, 0, -0.02)), "hood_tail_tassel", "L6_Kaptur", wend, 0.30, 0.085, 8))
    pcs[-1].style = "tassel_blue"
    pcs[-1].share = None
    return pcs


TAIL5_COL = "#9C866A"  # v5: the light band (v3's readable axis), a warm sand two tones over the hood's #776650
TAIL5_W = (0.26, 0.13)  # v5: width at the peak's end and at the knot (never under 0.12)


TAIL6_COL = "#8A765C"  # v6: the band a tone lower (v5's #9C866A read as an overexposed seam)
TAIL6_W = (0.20, 0.30, 0.13)  # v6: out of the horn's end (0.20), 0.30 a hand under it, 0.13 at the knot
TAIL6_PIPE = 0.06  # v6: the blue piping (v5 0.035)


def tail_col():
    return TAIL6_COL if V6() else TAIL5_COL


def tail5_hw(f):
    """v5: the tail's half width, f 0 at the peak's end .. 1 at the knot (v6: flaring out of the horn first)."""
    if V6():
        if f < 0.10:
            return lerp(TAIL6_W[0], TAIL6_W[1], ss(0.0, 0.10, f)) / 2
        return lerp(TAIL6_W[1], TAIL6_W[2], ((f - 0.10) / 0.90) ** 1.15) / 2
    return lerp(TAIL5_W[0], TAIL5_W[1], f ** 1.15) / 2


def liripipe_v5(crown_pc, hood_pc, under):
    """v5: v3's readable light band on v4's soft peak. Out of the peak's blunt end (0.27 wide), the tail turns to
    hang as a flat band of wool 0.26 -> 0.13 wide, nearly straight down the back (a vertical axis, only a slight S),
    0.03-0.06 off the cape and the back, to the knot over the sash. Ten-sided flattened section: the back face wide
    and flat so the blue piping along both edges reads in 1x. Bones and weights as v4 (HoodTail, HoodTailEnd)."""
    extra = []
    if V6():  # v6: the tail falls from the horn past the crown's back (its dome only, not the horn it starts in)
        extra = [types.SimpleNamespace(kind="grid", closed=True, rows=crown_pc.rows[:CROWN4["neck_row"] + 1])]
    bvh = grid_bvh([hood_pc] + list(under or []) + extra)
    T, td = CROWN4["end"], CROWN4["end_dir"]
    start = T - td * 0.10 + Vector((0, -0.015, 0.0))
    n = 20
    pts = []

    def hd_of(hw):
        return 0.30 * hw + 0.016

    FH = 0.24 if V6() else 0.0  # v6: the share of the band that lies along the horn

    def fl(f):
        return FH + (1.0 - FH) * f

    horn = []
    if V6():
        # v6: the band comes out of the horn's blunt end and runs back down along the horn's back (the side the
        # player camera sees) to its root, one shape with it (no gap between a horn and a separate strap), then
        # down over the crown and the back as v5
        sp = CROWN4["spine"]
        ns = len(sp)
        k_lo = 3
        horn.append(T + td * 0.02 + Y * 0.03)
        for k in range(ns - 1, k_lo - 1, -1):
            c, _, r = sp[k]
            tg = (sp[min(k + 1, ns - 1)][0] - sp[k - 1][0]).normalized()
            dv = Y * 0.75 + (c - CROWN4_O).normalized() * 0.25
            dv = (dv - tg * dv.dot(tg)).normalized()
            f0 = FH * (ns - 1 - k + 1) / (ns - k_lo)
            horn.append(c + dv * (r + hd_of(tail5_hw(f0)) + 0.02))
        start = horn[-1]
    z_top = start.z

    for k in range(n + 1):
        f = k / n
        z = lerp(z_top, TAIL4_END, f ** 1.05)
        # from the spine to the right of the staff's foot (the staff crosses the back from the left shoulder to the
        # middle of the back: the tail's lower half must not hide behind it in the player camera)
        x = lerp(start.x, -0.20, ss(0.05, 0.75, f)) - 0.015 * math.sin(math.pi * 1.6 * f) * ss(0.0, 0.2, f)
        if V6():  # from the horn's end (right of the spine) in towards the spine over the crown, then as v5
            x = lerp(lerp(start.x, -0.10, ss(0.0, 0.32, f)), -0.20, ss(0.40, 0.85, f))
        best = None
        hw = tail5_hw(fl(f))
        for dx in (-hw, 0.0, hw):
            hit = bvh.ray_cast(Vector((x + dx, 4.0, z)), Vector((0, -1, 0)), 8.0)
            if hit[0] is not None:
                best = hit[0].y if best is None else max(best, hit[0].y)
        y = (best if best is not None else 0.6) + 0.065 + hd_of(hw) + 0.012 * math.sin(math.pi * 2.0 * f)
        if k == 0:
            y = start.y
        pts.append(Vector((x, y, z)))
    y0 = pts[0].y
    for k in range(1, len(pts)):  # from the peak's end it swings in towards the back in an arc (never a kink)
        f = k / n
        lim = y0 - (pts[0].z - pts[k].z) * (lerp(1.0, 2.0, ss(0.0, 0.15, f)) if V6() else
                                            lerp(0.35, 1.6, ss(0.0, 0.22, f)))
        pts[k].y = max(pts[k].y, lim)
    for _ in range(3):
        for k in range(1, len(pts) - 1):
            pts[k].y = 0.5 * pts[k].y + 0.25 * (pts[k - 1].y + pts[k + 1].y)
    for k in range(1, len(pts)):  # never closer than the clearance after smoothing (across the band's width)
        f = k / n
        hw = tail5_hw(fl(f))
        for dx in (-hw, 0.0, hw):
            hit = bvh.ray_cast(Vector((pts[k].x + dx, 4.0, pts[k].z)), Vector((0, -1, 0)), 8.0)
            if hit[0] is not None:
                pts[k].y = max(pts[k].y, hit[0].y + 0.045 + hd_of(hw))
    if horn:
        pts = horn[:-1] + pts
    pts = pts[::-1]  # bottom first
    m = len(pts)
    rows, F = [], []
    S = 10
    for k, c in enumerate(pts):
        f = 1 - k / (m - 1)  # 0 at the top, 1 at the knot
        tg = (pts[min(k + 1, m - 1)] - pts[max(k - 1, 0)]).normalized()
        across = (X - tg * X.dot(tg)).normalized()
        dep = tg.cross(across).normalized()
        if dep.y < 0:
            dep = -dep
        hw = tail5_hw(f)
        hd = hd_of(hw)
        ring, fr = [], []
        for i in range(S):
            a = 2 * math.pi * i / S
            fold = math.sin(2 * a + 2.0 * f + 0.4)
            amp = 1.0 + 0.05 * fold * ss(0.0, 0.12, f)
            ring.append(c + across * (hw * amp * math.cos(a)) + dep * (hd * amp * math.sin(a)))
            fr.append(0.5 * fold)
        rows.append(ring)
        F.append(fr)
    pcs = [Piece("hood_tail", "L6_Kaptur", "wool", "tail", tail_wt4, rows=rows, closed=True, fold=F,
                 caps=(None, pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.03),
                 inside=pts[m // 2] - Vector((0, 0.005, 0)))]
    end = pts[0]
    TAIL4.update(top=pts[-1], end=end.copy(), hinge=None)
    hz = TAIL4_HINGE_Z
    hp = min(pts, key=lambda q: abs(q.z - hz))
    TAIL4["hinge"] = Vector((hp.x, hp.y, hz))
    wend = w_fixed({"HoodTailEnd": 1.0})
    kr = G.lathe(end, Z, [(0.05, -0.03), (0.085, 0.0), (0.088, 0.04), (0.06, 0.075)], 8, squash=0.65)
    pcs.append(Piece("hood_tail_knot", "L6_Kaptur", "wool", "tail_knot", wend, rows=kr, closed=True, uvmode="norm",
                     caps=(end - Z * 0.03, end + Z * 0.075), inside=end + Vector((0, 0, 0.02))))
    pcs.append(tassel(end + Vector((0, 0, -0.02)), "hood_tail_tassel", "L6_Kaptur", wend, 0.30, 0.085, 8))
    pcs[-1].style = "tassel_blue"
    pcs[-1].share = None
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# v7: the hood thrown back (the head bare): a soft roll of wool round the nape and over the shoulders (the hood's
# face edge, its blue lining showing on the roll's inner top), the hood's bag lying on the back with the wooden
# sun-wheel, its tail (liripipe) from the bag's point down to the sash

ROLL7 = dict(t0=-40.0, t1=220.0, n=30, sides=14)
BAG7 = {}  # filled by hood_down7: the bag's rows, its point, the wheel's place (and its V in the bag's atlas rect)
TAIL7_END = 0.46  # the knot over the sash (as v4-v6)
TAIL7_HINGE_Z = 1.02  # bone HoodTail (parent UpperTorso), just under the bag's point
TAIL7_W = (0.22, 0.28, 0.15)  # the tail out of the bag's point, a hand under it, at the knot


def roll_wt(p):
    """The roll lies on the cape: the cape's weights a little under it (the UpperTorso over the back and the neck,
    a share of the upper arm only far out on the shoulder)."""
    return cape_wt(p - Z * 0.12)


def hood_down7(cape_pc, under, hb):
    """v7: the hood down. A horseshoe roll of wool from the front of the left shoulder round the nape to the front
    of the right one: thickest behind the neck (0.44 x 0.42), flatter and wider on the shoulders (its outer edge
    past x 1.0), tapering to the collarbones; lumpy (two folds round its section that wander along it), its
    underside flattened onto the cape. Then the hood's bag: a soft cone of wool hanging from under the roll down the
    back (0.58 wide at the top, a point at z 1.10), bulging off the cape with three slack folds."""
    cb = grid_bvh([cape_pc] + list(under))
    S, N = ROLL7["sides"], ROLL7["n"]
    O = Vector((0, 0.02, 0))
    rows, F, cents = [], [], []
    for k in range(N):
        s = k / (N - 1)
        t = math.radians(lerp(ROLL7["t0"], ROLL7["t1"], s))
        n = Vector((math.cos(t), math.sin(t), 0))
        back = max(0.0, math.sin(t))
        side = abs(math.cos(t))
        front = max(0.0, -math.sin(t))
        e = ss(0.0, 0.17, s) * ss(1.0, 0.83, s)  # tapering ends
        # lumps along it (the wool bunched unevenly: never a tube of one thickness)
        lum = 1.0 + 0.10 * math.sin(7.0 * s + 0.8) + 0.06 * math.sin(17.0 * s + 2.1)
        rn = lerp(0.31, 0.29, back) * (0.30 + 0.70 * e) * lum
        rz = lerp(0.23, 0.29, back) * (0.30 + 0.70 * e) * lum
        rho = 0.66 + 0.32 * side ** 1.4 - 0.12 * front
        zc = 1.88 + 0.05 * back - 0.16 * front
        hit = ray_out(cb, Vector((0, 0.02, zc)), n)
        if hit[0] is not None:
            rho = max(rho, (Vector((hit[0].x, hit[0].y, 0)) - O).length + 0.40 * rn)
        c = O + n * rho + Z * zc
        ring, fr = [], []
        for i in range(S):
            ph = 2 * math.pi * i / S
            lump = 0.11 * math.sin(3 * ph + 9.0 * s + 0.5) + 0.06 * math.sin(2 * ph - 13.0 * s + 1.3)
            sag = 0.10 * max(0.0, -math.sin(ph))  # the underside spreads (it lies on the cloth)
            q = c + n * (rn * (1 + lump + sag) * math.cos(ph)) + Z * (rz * (1 + lump) * math.sin(ph))
            # flattened onto the cape (never through it): the point stays outside the cloth seen from the centre
            d = q - c
            h = cb.ray_cast(c, d.normalized(), d.length + 0.03)
            if h[0] is not None and (h[0] - c).length < d.length + 0.025:
                q = c + d.normalized() * max(0.02, (h[0] - c).length - 0.025)
            ring.append(q)
            fr.append(max(-1.0, min(1.0, 4.0 * lump)))
        rows.append(ring)
        F.append(fr)
        cents.append(c)
    push_out_head(rows, hb, 0.05, HEAD_C)
    mid = cents[N // 2]
    pcs = [Piece("hood_roll", "L6_Kaptur", "wool", "hood_roll", roll_wt, rows=rows, closed=True, fold=F,
                 uvmode="norm", caps=(cents[0] - (cents[1] - cents[0]).normalized() * 0.03,
                                      cents[-1] + (cents[-1] - cents[-2]).normalized() * 0.03), inside=mid)]
    # the bag: rows bottom (the point) first
    R, C = 11, 15
    z_top, z_bot = 1.96, 1.04
    brows, BF = [], []
    for j in range(R):
        f = 1 - j / (R - 1)  # 0 at the top, 1 at the point (rows ascend)
        z = lerp(z_top, z_bot, f)
        hw = 0.05 + 0.70 * max(0.0, 1 - f ** 2.0) ** 0.65  # a pouch: wide, rounding to its point at the bottom
        xc = lerp(0.0, -0.05, f)
        prof = 1.55 * math.sin(math.pi * (0.10 + 0.78 * f)) ** 0.8
        row, fr = [], []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            x = xc + hw * u
            best = None
            for dz in (-0.04, 0.0, 0.04):
                h = cb.ray_cast(Vector((x, 4.0, z + dz)), Vector((0, -1, 0)), 8.0)
                if h[0] is not None:
                    best = h[0].y if best is None else max(best, h[0].y)
            y0 = best if best is not None else 0.6
            fold = math.sin(2.6 * math.pi * u + 2.5 * f + 0.7)
            bul = 0.035 + 0.19 * (1 - u * u) ** 0.7 * prof + 0.040 * fold * (1 - u * u) * ss(0.0, 0.25, f)
            row.append(Vector((x, y0 + bul, z)))
            fr.append(fold * (1 - u * u) * 0.8)
        brows.append(row)
        BF.append(fr)
    push_out_head(brows, hb, 0.05, HEAD_C)
    bag = Piece("hood_bag", "L6_Kaptur", "wool", "hood_bag", cape_wt, rows=brows, closed=False, fold=BF,
                double={"thick": 0.014, "style": "cape_lining", "slot": "wool", "density": 0.35},
                inside=Vector((0, 0.2, 1.5)))
    pcs.append(bag)
    # the sun-wheel's place on the bag's middle column (z 1.50) and its normal
    mc = C // 2
    zs_ = [r_[mc].z for r_ in brows]
    zw = 1.42
    j = max(k for k in range(R - 1) if zs_[k] <= zw)
    a = (zw - zs_[j]) / (zs_[j + 1] - zs_[j])
    wc = brows[j][mc].lerp(brows[j + 1][mc], a)
    du = brows[j][mc + 1] - brows[j][mc - 1]
    dv = brows[j + 1][mc] - brows[j][mc]
    nrm = du.cross(dv).normalized()
    if nrm.y < 0:
        nrm = -nrm
    BAG7.clear()
    BAG7.update(point=brows[0][mc].copy(), wheel=wc, wheel_n=nrm, wheel_v=bag.row_v[j] + a * (bag.row_v[j + 1] -
                                                                                              bag.row_v[j]))
    return pcs


def tail_wt7(p):
    """v7: the tail: the bag's weights down to the hinge, then the bone HoodTail and the knot's span HoodTailEnd."""
    if p.z > TAIL7_HINGE_Z + 0.05:
        return cape_wt(p)
    k = ss(TAIL7_HINGE_Z + 0.05, TAIL7_HINGE_Z - 0.30, p.z)
    e = ss(TAIL7_END + 0.16, TAIL7_END + 0.02, p.z)
    w = {}
    if 1 - k > 1e-3:
        w["UpperTorso"] = 1 - k
    if k * (1 - e) > 1e-3:
        w["HoodTail"] = k * (1 - e)
    if k * e > 1e-3:
        w["HoodTailEnd"] = k * e
    return w


def tail7_hw(f):
    if f < 0.15:
        return lerp(TAIL7_W[0], TAIL7_W[1], ss(0.0, 0.15, f)) / 2
    return lerp(TAIL7_W[1], TAIL7_W[2], ((f - 0.15) / 0.85) ** 1.1) / 2


def liripipe_v7(under):
    """v7: the hood's tail out of the bag's point: a flat band of the light wool with the blue piping (v6's band),
    hanging 0.05 off the cape and the back, drifting right of the spine (the staff crosses from the left), to the
    knot over the sash and a big blue tassel."""
    bvh = grid_bvh(list(under))
    pt = BAG7["point"]
    start = pt + Vector((0, -0.05, 0.10))  # it comes out from under the bag's point
    n = 16

    def hd_of(hw):
        return 0.30 * hw + 0.016
    pts = []
    for k in range(n + 1):
        f = k / n
        z = lerp(start.z, TAIL7_END, f ** 1.05)
        x = lerp(start.x, -0.18, ss(0.05, 0.80, f)) - 0.015 * math.sin(math.pi * 1.6 * f)
        hw = tail7_hw(f)
        best = None
        for dx in (-hw, 0.0, hw):
            h = bvh.ray_cast(Vector((x + dx, 4.0, z)), Vector((0, -1, 0)), 8.0)
            if h[0] is not None:
                best = h[0].y if best is None else max(best, h[0].y)
        y = (best if best is not None else 0.6) + 0.05 + hd_of(hw) + 0.010 * math.sin(math.pi * 2.0 * f)
        pts.append(Vector((x, y, z)))
    for _ in range(3):
        for k in range(1, len(pts) - 1):
            pts[k].y = 0.5 * pts[k].y + 0.25 * (pts[k - 1].y + pts[k + 1].y)
    for k in range(1, len(pts)):
        f = k / n
        hw = tail7_hw(f)
        for dx in (-hw, 0.0, hw):
            h = bvh.ray_cast(Vector((pts[k].x + dx, 4.0, pts[k].z)), Vector((0, -1, 0)), 8.0)
            if h[0] is not None:
                pts[k].y = max(pts[k].y, h[0].y + 0.04 + hd_of(hw))
    pts = pts[::-1]  # bottom first
    m = len(pts)
    rows, F = [], []
    S = 10
    for k, c in enumerate(pts):
        f = 1 - k / (m - 1)
        tg = (pts[min(k + 1, m - 1)] - pts[max(k - 1, 0)]).normalized()
        across = (X - tg * X.dot(tg)).normalized()
        dep = tg.cross(across).normalized()
        if dep.y < 0:
            dep = -dep
        hw = tail7_hw(f)
        hd = hd_of(hw)
        ring, fr = [], []
        for i in range(S):
            a = 2 * math.pi * i / S
            fold = math.sin(2 * a + 2.0 * f + 0.4)
            amp = 1.0 + 0.05 * fold * ss(0.0, 0.12, f)
            ring.append(c + across * (hw * amp * math.cos(a)) + dep * (hd * amp * math.sin(a)))
            fr.append(0.5 * fold)
        rows.append(ring)
        F.append(fr)
    pcs = [Piece("hood_tail", "L6_Kaptur", "wool", "tail", tail_wt7, rows=rows, closed=True, fold=F,
                 caps=(None, pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.03),
                 inside=pts[m // 2] - Vector((0, 0.005, 0)))]
    end = pts[0]
    TAIL4.update(top=pts[-1], end=end.copy(), hinge=None)
    hp = min(pts, key=lambda q: abs(q.z - TAIL7_HINGE_Z))
    TAIL4["hinge"] = Vector((hp.x, hp.y, TAIL7_HINGE_Z))
    wend = w_fixed({"HoodTailEnd": 1.0})
    kr = G.lathe(end, Z, [(0.05, -0.03), (0.085, 0.0), (0.088, 0.04), (0.06, 0.075)], 8, squash=0.65)
    pcs.append(Piece("hood_tail_knot", "L6_Kaptur", "wool", "tail_knot", wend, rows=kr, closed=True, uvmode="norm",
                     caps=(end - Z * 0.03, end + Z * 0.075), inside=end + Vector((0, 0, 0.02))))
    pcs.append(tassel(end + Vector((0, 0, -0.02)), "hood_tail_tassel", "L6_Kaptur", wend, 0.30, 0.085, 8))
    pcs[-1].style = "tassel_blue"
    pcs[-1].share = None
    return pcs


def back_sun7():
    """v7: the Priest's sign on the back: a carved wooden sun-wheel (0.30 across) sewn on the hood's bag, on a
    darker blue roundel painted on the bag (it reads as a light wheel on blue from the player camera)."""
    c = BAG7["wheel"] + BAG7["wheel_n"] * 0.03
    pcs = sun_wheel(c, BAG7["wheel_n"], 0.15, "back_sun", "L5_Ozdoby", w_fixed(cape_wt(c)))
    for p in pcs:  # a lighter ash than the rosary's symbol (light wood on the dark blue roundel)
        p.style = {"symbol_wood": "sun7_wood", "symbol_boss": "sun7_boss"}.get(p.style, p.style)
    return pcs


def lay_roll_lining7():
    """v7: the roll's inner top (U 0.27-0.50 of its section: up and towards the neck) the hood's blue lining, a
    piping of the light blue with a running stitch at its edge, the folds' hollows a shade darker."""
    def f(cv):
        top = np.clip(1 - np.abs(cv.U - 0.14) / 0.12, 0, 1) ** 0.8  # the outer top catches the sky light
        cv.img = _tint(cv.img, CAPE_L, CAPE, top * 0.45)
        k = np.clip(1 - np.abs(cv.U - 0.36) / 0.11, 0, 1)
        k = np.clip(k * 3.0, 0, 1)
        cv.img = _tint(cv.img, BLUE, CAPE, k * 0.95)
        for u0 in (0.25, 0.47):
            line = np.clip(1 - np.abs(cv.U - u0) / 0.012, 0, 1)
            cv.img = _tint(cv.img, BLUE_L, CAPE, line * 0.8)
        dots = (np.abs(cv.U - 0.23) < 0.006) & ((cv.V * 60.0) % 1.0 < 0.5)
        cv.img = np.where(dots[..., None], cv.img * 1.18, cv.img)
    return f


def lay_bag_roundel7():
    """v7: the bag's back: a sewn seam down the middle (broken by the roundel), the dark blue roundel (0.52 across)
    under the sun-wheel with a light running stitch round it, one small patch and wear."""
    def f(cv):
        if not BAG7:
            return
        sv0 = BAG7["wheel_v"] * cv.H
        d = np.sqrt(cv.su ** 2 + (cv.sv - sv0) ** 2)
        k = np.clip((0.26 - d) / 0.01, 0, 1)
        seam = np.clip(1 - np.abs(cv.su) / 0.009, 0, 1) * (1 - k)
        cv.mul(1 - 0.28 * seam)
        cv.img = _tint(cv.img, BLUE_D, CAPE, k * 0.95)
        ring = np.clip(1 - np.abs(d - 0.235) / 0.009, 0, 1)
        ang = np.arctan2(cv.sv - sv0, cv.su)
        dash = (np.mod(ang * 0.235 / 0.03, 1.0) < 0.55)
        cv.img = np.where((ring > 0.4)[..., None] & dash[..., None], _tint(cv.img, BLUE_L, CAPE, np.ones_like(d)),
                          cv.img)
        lay_patches([(0.55, sv0 + 0.25, 0.13, 0.11, -14.0, PATCH_B)], seed=93)(cv)
        # the bag's sides tuck under (a soft dark edge), its belly catches the light
        edge = np.clip(1 - cv.edge / 0.10, 0, 1) ** 1.5
        cv.mul((1 - 0.30 * edge) * (1 + 0.08 * np.clip(1 - np.abs(cv.su) / np.maximum(cv.half, 1e-3), 0, 1)))
    return f


def tail4_bones():
    """The chain for the tail (kit CAPE_CHAIN): HoodTail across the shoulder blades, HoodTailEnd at the knot."""
    h = TAIL4["hinge"]
    e = TAIL4["end"]
    return [("HoodTail", tuple(h), "UpperTorso", {"walk": 9.0, "run": 24.0}),
            ("HoodTailEnd", (e.x, e.y, e.z + 0.02), "HoodTail", {"walk": 8.0, "run": 16.0})]


def shell(c, nrm, size, name, layer, wt, ribs=13, rows_n=4, up=Z):
    """The pilgrim's scallop: a fan of ribs (alternate columns raised) from the hinge up to a scalloped rim, two
    small 'ears' at the hinge, thickness from a lining. Returns pieces."""
    rot = G.mat_look(nrm, up)
    n_ = nrm.normalized()
    hinge = c + rot @ Vector((0, 0, -size * 0.45))
    rows, fold = [], []
    C = ribs * 2 + 1
    for j in range(rows_n + 1):
        f = (j + 0.35) / (rows_n + 0.35)
        row, fr = [], []
        for i in range(C):
            a = math.radians(-62 + 124 * i / (C - 1))
            rib = 1.0 if i % 2 == 0 else -1.0
            rad = size * f * (1.0 + 0.04 * rib * f)
            lift = size * (0.10 * math.sin(math.pi * min(1.0, f * 1.05)) * math.cos(a * 0.9) + 0.03 * rib * f)
            q = hinge + rot @ Vector((rad * math.sin(a), -lift, rad * math.cos(a)))
            row.append(q)
            fr.append(rib * f)
        rows.append(row)
        fold.append(fr)
    pcs = [Piece(name, layer, "linen", "shell", wt, rows=rows, closed=False, fold=fold, uvmode="trap",
                 double={"thick": size * 0.06, "style": "shell_back", "slot": "linen", "density": 0.4},
                 inside=c + n_ * (-0.3), share=None)]
    # the ears at the hinge (a small flat trapezoid)
    w = size * 0.42
    outl = [(-w, -size * 0.06), (w, -size * 0.06), (w * 0.55, size * 0.12), (-w * 0.55, size * 0.12)]
    v, f = G.prism(outl, size * 0.06, hinge + n_ * size * 0.02, rot)
    pcs.append(Piece(name + "_ears", layer, "linen", "shell_back", wt, verts=v, faces=f, inside=hinge))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# small parts


def bead(c, r, name, layer, wt, share="beads", style="bead", sides=6, axis=Z):
    """A turned wooden bead: a 6-sided lathe (36 triangles)."""
    a = axis.normalized()
    rows = G.lathe(c, a, [(r * 0.62, -r * 0.78), (r, 0.0), (r * 0.62, r * 0.78)], sides)
    return Piece(name, layer, "wood", style, wt, rows=rows, closed=True, uvmode="norm",
                 caps=(c - a * r * 0.92, c + a * r * 0.92), share=share)


def surface_point(bvh, x, z, out, default_y=-0.6, dirn=Vector((0, 1, 0))):
    """The outermost point of bvh on the line through (x, ., z) cast from the front, plus `out` along its normal."""
    hit = bvh.ray_cast(Vector((x, -4.0, z)), dirn, 8.0)
    if hit[0] is None:
        return Vector((x, default_y, z)), Vector((0, -1, 0))
    n = hit[1].normalized()
    if n.y > 0:
        n = -n
    return hit[0] + n * out, n


def around_point(bvh, t_deg, z, out, cy=0.02):
    """The outermost point of bvh on the horizontal ray at angle t (90 = back, -90 = front, 0 = the left side)."""
    d = Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))
    h = ray_out(bvh, Vector((0, cy, z)), d)
    if h[0] is None:
        return Vector((0, cy, z)) + d * 0.8, d
    n = h[1].normalized()
    if n.dot(d) < 0:
        n = -n
    return h[0] + n * out, n


def resample(pts, n):
    cum = [0.0]
    for k in range(len(pts) - 1):
        cum.append(cum[-1] + (pts[k + 1] - pts[k]).length)
    out = []
    for m in range(n):
        s = cum[-1] * m / (n - 1)
        k = max(0, min(len(pts) - 2, int(np.searchsorted(cum, s)) - 1))
        t = (s - cum[k]) / max(1e-6, cum[k + 1] - cum[k])
        out.append(pts[k].lerp(pts[k + 1], max(0.0, min(1.0, t))))
    return out, cum[-1]


def beads_along(path, specs, name, layer, wt, start=0.0, sides=None):
    """Beads along a polyline: specs = [(radius, gap after it)], laid from `start` studs along the path; every bead
    sits on the cord. Returns pieces and the arc length used."""
    pts, L = resample(path, 80)
    cum = [0.0]
    for k in range(len(pts) - 1):
        cum.append(cum[-1] + (pts[k + 1] - pts[k]).length)
    s = start
    pcs = []
    for m, (r, gap) in enumerate(specs):
        s += r
        if s > L:
            break
        k = max(0, min(len(pts) - 2, int(np.searchsorted(cum, s)) - 1))
        t = (s - cum[k]) / max(1e-6, cum[k + 1] - cum[k])
        c = pts[k].lerp(pts[k + 1], t)
        ax = (pts[k + 1] - pts[k]).normalized()
        w = wt(c) if callable(wt) else wt
        pcs.append(bead(c, r, f"{name}_{m}", layer, w_fixed(w) if callable(wt) else wt, axis=ax,
                        style="bead_big" if r > 0.07 else "bead",
                        sides=sides or (8 if (r > 0.07 and V2()) else 6)))
        if r > 0.07:
            pcs[-1].share = "beads_big"
        s += r + gap
    return pcs, s


def rosary_specs(n, seed, big_every=(5, 7), r_small=(0.046, 0.060), r_big=0.078):
    """Bead sizes and gaps with a spread: small beads of different sizes, a big 'decade' bead every 5-7 (not an
    even rhythm), gaps from touching to a visible bit of cord."""
    r = random.Random(seed)
    out = []
    next_big = r.randint(*big_every)
    for k in range(n):
        if k == next_big:
            out.append((r_big * r.uniform(0.95, 1.08), r.uniform(0.02, 0.05)))
            next_big = k + r.randint(*big_every)
        else:
            out.append((r.uniform(*r_small), r.choice((0.0, 0.004, 0.01, 0.018, 0.03))))
    return out


def rosary_neck(under):
    """The rosary round the neck, over the cape: big turned beads on a hemp cord sagging to the belly (z ~0.95),
    then a short drop of three beads to the carved wooden sun-wheel (z ~0.6)."""
    bvh = grid_bvh(under)
    pcs = []
    cord = []
    for i in range(17):
        t = i / 16
        x = lerp(-0.40, 0.40, t)
        sag = math.sin(math.pi * t) ** 1.15
        z = 1.80 - (1.80 - 0.98) * sag
        x = x * (1 - 0.18 * sag)
        p, n = surface_point(bvh, x, z, 0.07)
        cord.append(p)
    for k in range(1, len(cord) - 1):  # hang free: never deeper than the neighbours' chord (no dips into gaps)
        cord[k].y = min(cord[k].y, 0.5 * (cord[k - 1].y + cord[k + 1].y))
    # the cord goes on round the neck under the hood (hidden): the ends tucked in at the collar
    ends = [cord[0] + Vector((0.02, 0.10, 0.12)), cord[-1] + Vector((-0.02, 0.10, 0.12))]
    path = [ends[0]] + cord + [ends[1]]
    if V7():  # v7: the head is bare: the cord goes on round the neck (its back under the hood's roll)
        def nk(td):
            d = Vector((math.cos(math.radians(td)), math.sin(math.radians(td)), 0))
            h = ray_out(bvh, Vector((0, 0.02, 1.90)), d)
            r = (Vector((h[0].x, h[0].y - 0.02, 0)).length if h[0] is not None else 0.5) + 0.025
            return Vector((0, 0.02, 1.90)) + d * r
        path = [nk(t_) for t_ in (92.0, 125.0, 160.0, 200.0)] + cord + [nk(t_) for t_ in (-20.0, 20.0, 55.0, 88.0)]
    cpath = [path[0]] + path[1:-1:2] + [path[-1]] if V5() else path  # v5: every other point
    pcs.append(Piece("cord_rosary", "L5_Ozdoby", "thread", "cord", "UpperTorso",
                     rows=G.tube_rows(cpath, 0.012, 3, closed_path=False), closed=True, uvmode="norm",
                     caps=(path[0], path[-1]), inside=sum(path, Vector()) / len(path), share="cord"))
    left, right = cord[:9][::-1], cord[8:]  # from the middle up each side
    specs = rosary_specs(14, 5)
    pl, _ = beads_along(right, specs, "rosary_r", "L5_Ozdoby", "UpperTorso", start=0.07)
    pcs += pl
    specs = rosary_specs(14, 9)
    pl, _ = beads_along(left, specs, "rosary_l", "L5_Ozdoby", "UpperTorso", start=0.05)
    pcs += pl
    # the drop: a big bead, two small ones, the sun-wheel
    mid = cord[8]
    top, n = surface_point(bvh, 0.0, mid.z - 0.04, 0.075)
    bot, n2 = surface_point(bvh, 0.0, 0.74, 0.08)
    drop = [mid, top.lerp(bot, 0.33), top.lerp(bot, 0.66), bot]
    pcs.append(Piece("cord_drop", "L5_Ozdoby", "thread", "cord", "UpperTorso",
                     rows=G.tube_rows(drop, 0.012, 3, closed_path=False), closed=True, uvmode="norm",
                     caps=(drop[0], drop[-1]), share="cord"))
    for m, (f, r) in enumerate(((0.18, 0.082), (0.48, 0.052), (0.70, 0.058))):
        c = mid.lerp(bot, f)
        pcs.append(bead(c, r, f"rosary_drop_{m}", "L5_Ozdoby", "UpperTorso", axis=Z,
                        style="bead_big" if r > 0.07 else "bead", sides=8 if (r > 0.07 and V2()) else 6))
        if r > 0.07:
            pcs[-1].share = "beads_big"
    sc = bot + Vector((0, -0.01, -0.13))
    pcs += sun_wheel(sc, (n2 + Vector((0, -1.0, 0.1))).normalized(), 0.155, "symbol", "L5_Ozdoby", "UpperTorso")
    return pcs


def sun_wheel(c, nrm, r, name, layer, wt):
    """The carved wooden symbol of the faith: an eight-rayed wheel (a star prism), a raised boss with a copper
    stud; a hole at the top for the cord."""
    rot = G.mat_look(nrm)
    pcs = []
    v, f = G.prism(G.star_outline(8, r, r * 0.72, rot=90.0), r * 0.28, c, rot, dome=r * 0.12)
    pcs.append(Piece(name, layer, "wood", "symbol_wood", wt, verts=v, faces=f, inside=c))
    outl = [(r * 0.42 * math.cos(2 * math.pi * k / 8), r * 0.42 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    n_ = nrm.normalized()
    v, f = G.prism(outl, r * 0.16, c + n_ * r * 0.2, rot, dome=r * 0.06)
    pcs.append(Piece(name + "_boss", layer, "wood", "symbol_boss", wt, verts=v, faces=f, inside=c + n_ * r * 0.2))
    rows = G.lathe(c + n_ * r * 0.32, n_, [(r * 0.16, 0.0), (r * 0.12, r * 0.06)], 6)
    pcs.append(Piece(name + "_stud", layer, "copper", "copper", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(None, c + n_ * r * 0.42), share="copper_small"))
    return pcs


def sash(under):
    """The one colour: a faded blue wool sash wrapped round the waist (z 0.32-0.60, lower in front), knotted in
    front left of the middle, two ends with a woven stripe and a fringe hanging to mid-thigh."""
    bvh = grid_bvh(under)
    C = 28

    def zc(t):
        return -0.05 * max(0.0, -math.sin(t))

    prof = [(0.32, 0.004), (0.34, 0.022), (0.58, 0.022), (0.60, 0.004)]
    rows = []
    for z0, off in prof:
        row = []
        for i in range(C):
            t = math.radians(90 + 360.0 * i / C)
            d = Vector((math.cos(t), math.sin(t), 0))
            z = z0 + zc(t)
            best = 0.0
            for dz in (-0.08, -0.04, 0.0, 0.04, 0.08):
                for da in (-6.0, 0.0, 6.0):
                    h = ray_out(bvh, Vector((0, 0, z + dz)), Matrix.Rotation(math.radians(da), 3, Z) @ d)
                    if h[0] is not None:
                        best = max(best, Vector((h[0].x, h[0].y, 0)).length / math.cos(math.radians(da)))
            r = (best or 0.75) + 0.027 + off
            p = d * r
            p.z = z + 0.008 * math.sin(i * 1.9)  # wrapped by hand: an uneven edge
            p.x = math.copysign(min(abs(p.x), 0.74), p.x)
            row.append(p)
        rows.append(row)
    pcs = [Piece("sash", "L3_Pas", "wool", "sash", torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.46)))]
    tk = -76.0
    o = Vector((math.cos(math.radians(tk)), math.sin(math.radians(tk)), 0))
    kp = rows[2][int(round((tk - 90) % 360 / 360 * C)) % C]
    Kc = Vector((kp.x, kp.y, 0.40)) + o * 0.04
    rows_k = G.lathe(Kc, o, [(0.05, -0.03), (0.085, 0.0), (0.09, 0.03), (0.065, 0.055), (0.03, 0.07)],
                     6 if V3() else 8, squash=0.8)
    pcs.append(Piece("sash_knot", "L3_Pas", "wool", "sash_knot", "LowerTorso", rows=rows_k, closed=True,
                     caps=(Kc - o * 0.04, Kc + o * 0.075), uvmode="norm"))
    # two hanging ends (ribbons on the skirt's surface), different lengths, slightly apart
    for m, (dt, z_end, w0) in enumerate(((-5.0, -0.34, 0.16), (9.0, -0.16, 0.14))):
        cs, ns = [], []
        for z in (z_end, (z_end + 0.0) / 2, 0.0, 0.18, 0.34):
            pnt = on_skirt(tk + dt, z, 0.045 + 0.012 * m)
            cs.append(pnt)
            ns.append(outward(tk + dt))
        widths = [w0 * 1.15, w0 * 1.08, w0, w0 * 0.9, w0 * 0.8]
        rr, ff = ribbon_rows(cs, ns, widths, 1.0, hang_from=0.4, twist=6.0)
        wt = (lambda p: w_skirt(p, 0.3, LOWER))
        pcs.append(Piece(f"sash_end_{m}", "L3_Pas", "wool", "sash_end", wt, rows=rr, closed=False, fold=ff,
                         double={"thick": 0.014, "style": "sash_end", "slot": "wool", "density": 0.5},
                         inside=cs[2] - outward(tk + dt) * 0.3))
        e = rr[0]
        fr = [[q + Vector((0, 0, -0.07)) for q in e], [q.copy() for q in e]]
        pcs.append(Piece(f"sash_fringe_{m}", "L3_Pas", "thread", "fringe_blue", wt, rows=fr, closed=False,
                         double={"thick": 0.01, "style": "fringe_blue", "slot": "thread", "density": 0.5},
                         inside=e[2] - outward(tk + dt) * 0.3 + Vector((0, 0, -0.03))))
    return pcs, rows


def rope_belt(sash_rows):
    """The knotted hemp rope belt over the sash (z ~0.47): a twisted cord round the waist, a knot front left, two
    hanging ends of different lengths with three and two knots and frayed tips; a copper bell on a thong at the left
    front and the short rosary at the right hip hang from it."""
    C = 18 if V3() else 24
    row = sash_rows[2]
    path = []
    for i in range(C):
        q = row[int(i * len(row) / C)]
        d = Vector((q.x, q.y, 0)).normalized()
        pp = Vector((q.x, q.y, 0.0)) + d * 0.03 + Vector((0, 0, 0.46 - 0.05 * max(0.0, -d.y)))
        pp.x = math.copysign(min(abs(pp.x), 0.78), pp.x)
        path.append(pp)
    rs = 4 if V3() else 6
    pcs = [Piece("rope", "L3_Pas", "thread", "rope", torso_w, rows=G.tube_rows(path, 0.03, rs, True), closed=True,
                 uvmode="norm", inside=Vector((0, 0, 0.45)))]
    tk = -58.0
    o = outward(tk)
    base = on_skirt(tk, 0.41, 0.0)
    base = Vector((base.x, base.y, 0)).normalized() * (Vector((path[0].x, path[0].y, 0)).length * 0.0) + base
    kc = rope_at(path, tk) + o * 0.03
    rows_k = G.lathe(kc, o, [(0.045, -0.03), (0.07, 0.0), (0.072, 0.03), (0.05, 0.05), (0.02, 0.06)], 7)
    pcs.append(Piece("rope_knot", "L3_Pas", "thread", "rope_knot", "LowerTorso", rows=rows_k, closed=True,
                     caps=(kc - o * 0.035, kc + o * 0.065), uvmode="norm"))
    for m, (dt, z_end, knots) in enumerate(((-4.0, -0.72, (-0.05, -0.32, -0.56)), (6.0, -0.48, (-0.15, -0.36)))):
        pts = [kc + Vector((0, 0, -0.04))]
        for z in (0.20, 0.0, -0.2, -0.4, -0.6, z_end):
            if z < z_end:
                continue
            pts.append(on_skirt(tk + dt, z, 0.05 + 0.012 * m))
        if pts[-1].z > z_end + 0.01:
            pts.append(on_skirt(tk + dt, z_end, 0.05 + 0.012 * m))
        pts, L = resample(pts, 12 if V3() else 16)

        def rad(f, pts=pts, knots=knots):
            z = pts[0].z + (pts[-1].z - pts[0].z) * f
            k = sum(math.exp(-((z - kz) / 0.03) ** 2) for kz in knots)
            return 0.024 + 0.022 * k
        pts = pts[::-1]  # bottom first (rows ascend)
        wt = (lambda p: w_skirt(p, 0.3, LOWER))
        pcs.append(Piece(f"rope_end_{m}", "L3_Pas", "thread", "rope", wt,
                         rows=G.tube_rows(pts, lambda f, r_=rad: r_(1 - f), rs if V3() else 5, closed_path=False),
                         closed=True,
                         uvmode="norm", caps=(None, pts[-1]), share="rope_end"))
        pcs.append(tassel(pts[0] + Vector((0, 0, 0.01)), f"rope_tassel_{m}", "L3_Pas", wt, 0.10, 0.032,
                          4 if V3() else 6))
        pcs[-1].style = "rope_frayed"
        pcs[-1].share = "rope_frayed"
    # the copper bell on a short thong at the left front (v7: at the left of the back, 1.2x, seen from behind)
    tb = 40.0 if V7() else -32.0
    bk = 1.2 if V7() else 1.0
    top = rope_at(path, tb) + outward(tb) * 0.025
    bc = on_skirt(tb, 0.16, 0.10)
    wtb = w_fixed({"LowerTorso": 0.75, "LeftUpperLeg": 0.25})
    if V7():
        bc = on_skirt(tb, 0.20, 0.10)
        wtb = w_fixed({"LowerTorso": 0.85, "LeftUpperLeg": 0.15})
    pcs.append(Piece("bell_thong", "L3_Pas", "leather", "thong", wtb,
                     rows=G.tube_rows([top, (top + bc) / 2 + outward(tb) * 0.02, bc + Vector((0, 0, 0.09))], 0.012, 3,
                                      closed_path=False), closed=True, uvmode="norm", share="thong"))
    rows_b = G.lathe(bc, Z, [(0.112 * bk, -0.10 * bk), (0.104 * bk, -0.085 * bk), (0.078 * bk, -0.03 * bk),
                             (0.066 * bk, 0.02 * bk), (0.055 * bk, 0.05 * bk), (0.03 * bk, 0.072 * bk),
                             (0.016 * bk, 0.082 * bk)], 8 if V7() else (6 if V3() else 8))
    pcs.append(Piece("bell", "L3_Pas", "copper", "copper_bell", wtb, rows=rows_b, closed=True, uvmode="norm",
                     caps=(None, bc + Vector((0, 0, 0.088 * bk))), inside=bc))
    pcs.append(bead(bc + Vector((0, 0, -0.105 * bk)), 0.03 * bk, "bell_clapper", "L3_Pas", wtb, share="copper_small",
                    style="copper"))
    pcs[-1].slot = "copper"
    if V4():  # v4: no second rosary at the belt (it doubled the one round the neck; its triangles went to the hood)
        return pcs, path
    # the short rosary at the right hip: a loop of beads down the right thigh, a wooden token at its tail
    ta, tb2 = -128.0, -146.0
    pa, pb = rope_at(path, ta) + outward(ta) * 0.04, rope_at(path, tb2) + outward(tb2) * 0.04
    loop_l, loop_r = [pa], [pb]
    for z in (0.20, 0.0, -0.16):
        loop_l.append(on_skirt(lerp(ta, -137.0, ss(0.4, -0.2, z)), z, 0.07))
        loop_r.append(on_skirt(lerp(tb2, -137.0, ss(0.4, -0.2, z)), z, 0.07))
    bot = on_skirt(-137.0, -0.26, 0.075)
    loop = loop_l + [bot] + loop_r[::-1]
    wtr = (lambda p: {"LowerTorso": 1 - 0.8 * ss(0.35, -0.2, p.z), "RightUpperLeg": 0.8 * ss(0.35, -0.2, p.z)})
    pcs.append(Piece("cord_belt_rosary", "L3_Pas", "thread", "cord", wtr,
                     rows=G.tube_rows(loop, 0.011, 3, closed_path=False), closed=True, uvmode="norm",
                     caps=(loop[0], loop[-1]), share="cord"))
    if V3():  # fewer, five-sided beads (L3 under 1900 triangles)
        pl, _ = beads_along(loop, rosary_specs(12, 23, (3, 5), (0.044, 0.056), 0.068), "rosary_belt", "L3_Pas",
                            wtr, start=0.06, sides=5)
    else:
        pl, _ = beads_along(loop, rosary_specs(16, 23, (4, 6), (0.040, 0.052), 0.066), "rosary_belt", "L3_Pas",
                            wtr, start=0.06)
    pcs += pl
    tail = [bot, bot + Vector((0, -0.01, -0.12)), bot + Vector((0.01, -0.02, -0.22))]
    pcs.append(Piece("cord_belt_tail", "L3_Pas", "thread", "cord", wtr,
                     rows=G.tube_rows(tail, 0.011, 3, closed_path=False), closed=True, uvmode="norm", share="cord"))
    pcs.append(bead(tail[1], 0.05, "rosary_belt_tail", "L3_Pas", w_fixed(wtr(tail[1])), axis=Z))
    tc = tail[2] + Vector((0, -0.005, -0.07))
    n_t = (outward(-137.0) + Vector((0, 0, 0.05))).normalized()
    outl = [(-0.022, -0.075), (0.022, -0.075), (0.022, 0.02), (0.07, 0.02), (0.07, 0.055), (0.022, 0.055),
            (0.022, 0.085), (-0.022, 0.085), (-0.022, 0.055), (-0.07, 0.055), (-0.07, 0.02), (-0.022, 0.02)]
    v, f = G.prism(outl, 0.03, tc, G.mat_look(n_t))
    pcs.append(Piece("rosary_belt_token", "L3_Pas", "wood", "symbol_wood", w_fixed(wtr(tc)), verts=v, faces=f,
                     inside=tc))
    return pcs, path


def rope_at(path, t_deg):
    """The rope's point nearest the direction t."""
    d = outward(t_deg)
    return max(path, key=lambda q: Vector((q.x, q.y, 0)).normalized().dot(d)).copy()


def bag_and_strap(under, cape):
    """The travel bag (scrip) on the right of the back: a soft leather pouch with a rounded flap, a copper buckle and
    a stitched edge; its strap from the bag over the back to the left shoulder and down the front to the belt."""
    bvh = grid_bvh(under)
    bvc = grid_bvh(under + cape)
    pcs = []
    tb = 122.0
    d = outward(tb)
    side = Vector((-d.y, d.x, 0))
    surf, n = around_point(bvh, tb, 0.10, 0.0)
    w, h, dep = 0.42, 0.40, 0.15
    c = surf + d * (dep / 2 + 0.035) + Vector((0, 0, -0.02))
    rot = Matrix((side, d, Z)).transposed()
    v, f = G.rounded_box(c, (w, dep, h), 0.05, rot, 2)
    # sag: the bottom bulges, the top pinched under the flap
    v = [q + d * (0.03 * ss(c.z + 0.1, c.z - 0.2, q.z) * (1 if (q - c).dot(d) > 0 else 0)) for q in v]
    wt_bag = w_fixed({"LowerTorso": 0.8, "UpperTorso": 0.2})
    pcs.append(Piece("bag", "L4_Torba", "leather", "bag", wt_bag, verts=v, faces=f, inside=c))
    # the flap: an open grid over the top and down the outer face, rounded at its bottom edge
    rows = []
    Cf = 9
    for j, (dz, out) in enumerate(((-0.13, 0.0), (-0.06, 0.004), (0.04, 0.010), (0.16, 0.012), (0.205, -0.02))):
        row = []
        for i in range(Cf):
            u = 2 * i / (Cf - 1) - 1
            zz = c.z + dz - (0.05 * u * u if j == 0 else 0.0)
            depth = dep / 2 + 0.012 + out
            if j == 4:
                depth = 0.0
            row.append(c + side * (u * (w / 2 + 0.012)) + d * depth + Vector((0, 0, zz - c.z)))
        rows.append(row)
    pcs.append(Piece("bag_flap", "L4_Torba", "leather", "bag_flap", wt_bag, rows=rows, closed=False,
                     double={"thick": 0.012, "style": "bag", "slot": "leather", "density": 0.4},
                     inside=c - d * 0.1))
    bk = c + d * (dep / 2 + 0.03) + Vector((0, 0, -0.10))
    outl = [(-0.045, -0.035), (0.045, -0.035), (0.045, 0.035), (-0.045, 0.035)]
    v, f = G.prism(outl, 0.018, bk, G.mat_look(d))
    pcs.append(Piece("bag_buckle", "L4_Torba", "copper", "copper", wt_bag, verts=v, faces=f, inside=bk,
                     share="buckle"))
    # the strap: from the bag's top corners up the back to the left shoulder, down the front to under the belt
    route = [(tb + 12, c.z + 0.16), (104.0, 0.62), (86.0, 0.95), (64.0, 1.28), (40.0, 1.56), (18.0, 1.70),
             (-6.0, 1.70), (-30.0, 1.54), (-58.0, 1.26), (-88.0, 0.98), (-112.0, 0.72), (-124.0, 0.58)]
    cs, ns = [], []
    for t, z in route:
        p, nn = around_point(bvc if z > 0.95 else bvh, t, z, 0.022)
        cs.append(p)
        ns.append(nn)
    cs, _ = resample(cs, 14 if V3() else 26)
    ns2 = []
    for q in cs:
        t = math.degrees(math.atan2(q.y - 0.02, q.x))
        p, nn = around_point(bvc if q.z > 0.95 else bvh, t, q.z, 0.022)
        ns2.append(nn)
        q.x, q.y = p.x, p.y
    cs = cs[::-1]
    ns2 = ns2[::-1]
    rr, ff = ribbon_rows(cs, ns2, [0.085] * len(cs), 1.0, hang_from=-5.0, twist=0.0)

    def wt_strap(p):
        if p.z > 1.0:
            return cape_wt(p)
        return torso_w(p)
    pcs.append(Piece("bag_strap", "L3_Pas", "leather", "strap_bag", wt_strap, rows=rr, closed=False, fold=ff,
                     double={"thick": 0.01, "style": "strap_bag", "slot": "leather", "density": 0.4},
                     inside=Vector((0, 0.02, 1.0))))
    return pcs


STAFF = {"bottom": Vector((0.30, 0.86, -0.42)), "top": Vector((0.86, 0.90, 3.62)), "r": 0.068}
# v3: the top 0.4 further out to the left and the staff 10 degrees more aslant (17.9 against 7.9: the knob no longer
# pairs with the hood's peak), the shaft 1.4x thicker, the gourd hung lower, at the shoulder
STAFF3 = {"bottom": Vector((-0.05, 0.88, -0.42)), "top": Vector((1.26, 0.94, 3.62)), "r": 0.095, "tie": 0.68,
          "drop": 0.30}


def staff():
    """The pilgrim's staff (rigid, UpperTorso): ash, up the left of the back past the head; a turned knob, copper
    bands under it, the gourd tied below the knob beside the head, two faded blue ribbons, a copper ferrule."""
    wt = "UpperTorso"
    L = "L5_Kij"
    sd = STAFF3 if V3() else STAFF
    b, t, r = sd["bottom"], sd["top"], sd["r"]
    kk = 0.80 if V3() else 1.0  # the knob and bands keep their size on the thicker shaft
    ax = (t - b).normalized()
    pcs = []
    path = [b + (t - b) * f for f in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    # a slightly crooked natural shaft
    path = [q + Vector((0.012 * math.sin(k * 2.1), 0.008 * math.cos(k * 1.7), 0)) for k, q in enumerate(path)]
    pcs.append(Piece("staff_shaft", L, "wood", "staff_wood", wt,
                     rows=G.tube_rows(path, lambda f: r * (1.0 - 0.15 * f), 6, closed_path=False), closed=True,
                     caps=(b - ax * 0.005, None)))
    kn = t
    rows = G.lathe(kn, ax, [(r * 0.86, -0.01), (r * 1.5 * kk, 0.05), (r * 1.75 * kk, 0.11), (r * 1.55 * kk, 0.17),
                            (r * 0.9 * kk, 0.21), (r * 0.4, 0.23)], 7)
    pcs.append(Piece("staff_knob", L, "wood", "staff_wood", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(None, kn + ax * 0.235)))
    for m, f in enumerate((0.955, 0.93)):
        c = b + (t - b) * f
        rows = G.lathe(c, ax, [(r * 0.95, -0.012), (r * (1.0 + 0.22 * kk), 0.0), (r * (1.0 + 0.22 * kk), 0.026),
                               (r * 0.95, 0.038)], 6)
        pcs.append(Piece(f"staff_band{m}", L, "copper", "copper", wt, rows=rows, closed=True, uvmode="norm",
                         share="staff_band"))
    rows = G.lathe(b, ax, [(r * 0.3, -0.09), (r * 1.1, -0.02), (r * 1.12, 0.07), (r * 1.0, 0.09)], 6)
    pcs.append(Piece("staff_ferrule", L, "copper", "copper", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(b - ax * 0.095, None)))
    # the gourd: a bottle gourd hung under the bands on a cord, beside the head, out from the staff
    tie = b + (t - b) * (sd["tie"] if V3() else 0.90)
    if V7():  # v7: tied higher (the gourd 1.3x hangs over the shoulder, clear of the hood's roll)
        tie = b + (t - b) * 0.775
    out = Vector((1.0, 0.25 if not V3() else 0.45, 0)).normalized()
    gc = tie + out * 0.15 + Vector((0, 0, -(sd["drop"] if V3() else 0.40)))
    gprof = [(0.02, -0.25), (0.10, -0.235), (0.150, -0.17), (0.158, -0.10), (0.13, -0.035), (0.085, 0.0),
             (0.068, 0.04), (0.090, 0.095), (0.088, 0.15), (0.055, 0.19), (0.032, 0.21)]
    gk = 1.35 * (1.3 if V7() else 1.0)
    gc = gc + out * (0.13 if V7() else 0.06)
    gprof = [(rr_ * gk, zz * gk) for rr_, zz in gprof]
    rows = G.lathe(gc, Z, [(rr_, zz) for rr_, zz in gprof], 8)
    pcs.append(Piece("gourd", L, "wood", "gourd", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(gc + Vector((0, 0, -0.255 * gk)), None), inside=gc))
    st = gc + Vector((0, 0, 0.205 * gk))
    rows = G.lathe(st, Z, [(0.036, 0.0), (0.04, 0.03), (0.034, 0.06)], 6)
    pcs.append(Piece("gourd_stopper", L, "wood", "staff_wood", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(None, st + Vector((0, 0, 0.065)))))
    cord = [st + Vector((0, 0, 0.035)), (st + tie) / 2 + Vector((0.02, 0, 0.06)), tie + out * r]
    pcs.append(Piece("gourd_cord", L, "thread", "cord_red" if V7() else "cord", wt,
                     rows=G.tube_rows(cord, 0.020 if V7() else 0.014, 4 if V7() else 3, closed_path=False),
                     closed=True, uvmode="norm", share="cord_red" if V7() else "cord"))
    ring = [tie + (out * math.cos(2 * math.pi * k / 6) + Vector((-out.y, out.x, 0)) * math.sin(2 * math.pi * k / 6))
            * (r + 0.018) for k in range(6)]
    pcs.append(Piece("gourd_lash", L, "thread", "cord_red" if V7() else "cord", wt,
                     rows=G.tube_rows(ring, 0.020 if V7() else 0.016, 3), closed=True,
                     uvmode="norm", inside=tie, share="cord_red" if V7() else "cord"))
    # the gourd's copper wire band round its waist (painted on the gourd), a cross-tied band at the neck
    # two faded blue ribbons tied under the knob, fluttering out and down
    tr = b + (t - b) * 0.975
    for m, (dx, dy, ln) in enumerate(((-0.14, 0.06, 0.40), (-0.03, 0.12, 0.30))):
        cs = []
        ns = []
        for k in range(5):
            f = k / 4
            cs.append(tr + Vector((dx * f + 0.03 * math.sin(f * 4 + m), dy * f, -ln * f)))
            ns.append(Vector((0.3, 1.0, 0)).normalized())
        cs = cs[::-1]
        ns = ns[::-1]
        rr, ff = ribbon_rows(cs, ns, [0.06, 0.065, 0.065, 0.06, 0.05], 1.0, hang_from=9.0, twist=0.0)
        pcs.append(Piece(f"staff_ribbon_{m}", L, "wool", "ribbon_blue", wt, rows=rr, closed=False, fold=ff,
                         double={"thick": 0.008, "style": "ribbon_blue", "slot": "wool", "density": 0.5},
                         inside=tr + Vector((0, -0.3, 0))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles(variant):
    global ALB_FAR3
    ALB_FAR3 = lay_far_tint(0.45, WOOL_D)
    emb = 0.6
    wool = dict(weave=0.045, weave_period=0.028, diag=True, slub=0.05, mottle=0.09, relief=emb, ridge=0.4,
                edge_light=0.05)
    st = {}
    seam_d, seam_l = 0.74, 1.10
    st["robe_skirt"] = dict(wool, col=WOOL, fold_amount=0.36, layers=[
        lay_linen_folds(0.40, 0.07),
        lay_sewn_seams((-0.66, -0.2, 0.24, 0.7), seam_d, seam_l),
        lay_creases(10, 0.45, 3, 0.16),
        # a darker woven band a hand over the hem (self-colour, no gold): two lines of coarse running stitch
        lay_band("bottom", 0.10, WOOL_D, WOOL_L, motif="dots", motif_col=WOOL_L, spacing=0.05, offset=0.12, lines=2,
                 motif_size=0.16),
        lay_patches((SKIRT_PATCHES5 if V5() else SKIRT_PATCHES3) if V3() else [
            (0.30, 0.66, 0.44, 0.36, 7.0, PATCH_A), (-0.52, 1.02, 0.30, 0.40, -11.0, PATCH_B),
            (0.76, 0.42, 0.24, 0.19, 18.0, LINEN_D), (-0.10, 0.34, 0.17, 0.22, -4.0, PATCH_B),
            (-0.82, 0.56, 0.32, 0.25, 24.0, PATCH_A)], seed=7),
        lay_wear_spots([(0.38, 1.05, 0.30), (-0.38, 1.0, 0.28), (0.0, 1.35, 0.25)], 0.10),
        lay_hem_wear(0.55, 0.10, 7), lay_dust(0.62, 0.30, 13), lay_frayed_hem(0.04, WOOL_D),
        lay_band_shadows([(0.12, 0.22)], edges=0.0)])
    st["robe_torso"] = dict(wool, col=WOOL, fold_amount=0.22, layers=[
        lay_linen_folds(0.38, 0.05), lay_sewn_seams((0.0,) if V3() else (-0.48, 0.0, 0.48), seam_d, seam_l),
        lay_band("edges", 0.05, WOOL_D, WOOL_L, motif="dots", motif_col=WOOL_L, spacing=0.04, lines=1,
                 motif_size=0.18),
        lay_wear_spots([(0.0, 0.6, 0.3)], 0.08), lay_band_shadows([], edges=0.05)])
    st["sleeve"] = dict(wool, col=WOOL, fold_amount=0.36, layers=[
        lay_linen_folds(0.28, 0.07), lay_sewn_seams((0.0,), seam_d, seam_l), lay_creases(6, 0.3, 11, 0.12),
        # the elbow patch (sleeve rows: the outer side is round su 0, the elbow about 1.0 up)
        lay_patches(SLEEVE_PATCHES3 if V3() else [(0.08, 0.98, 0.34, 0.28, 9.0, PATCH_B),
                                                  (-0.6, 0.55, 0.16, 0.13, -15.0, LINEN_D)], seed=19),
        lay_wear_spots([(0.0, 0.95, 0.22)], 0.12), lay_dust(0.3, 0.12, 31)])
    st["cuff_roll"] = dict(col=LINEN, weave=0.0, slub=0.05, mottle=0.05, fold_amount=0.3, relief=0.5, layers=[
        lay_band("bottom", 0.022, LINEN_D, LINEN_D, motif="dots", motif_col=LINEN_D, lines=0, spacing=1),
        lay_stitch_edges(WOOL_D, 0.03, 0.025), lay_dust(0.12, 0.15, 33), lay_highlight_cap(0.86)])
    st["lining_robe"] = dict(col=WOOL if V2() else WOOL_D, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.2, density=0.5,
                             edge_light=0.0)
    st["tunic"] = dict(col=LINEN, weave=0.0, slub=0.06, mottle=0.04, relief=0.4, ridge=0.25, edge_light=0.06,
                       layers=[lay_linen_folds(0.3, 0.05), lay_sewn_seams((-0.5, 0.0, 0.5), 0.78, 1.05),
                               lay_highlight_cap(0.86)])
    st["tunic_collar"] = dict(col=LINEN, weave=0.0, slub=0.06, mottle=0.04, relief=0.5, fold_amount=0.2, layers=[
        lay_lines_v(0.06, LINEN_D, 0.006), lay_stitch_edges(WOOL_D, 0.02, 0.02), lay_highlight_cap(0.86)])
    st["alb_skirt"] = dict(col=LINEN, weave=0.0, slub=0.06, mottle=0.04, fold_amount=0.26, relief=0.5, ridge=0.25,
                           edge_light=0.06, layers=[
                               lay_linen_folds(0.24, 0.07), lay_sewn_seams((-0.6, 0.0, 0.6), 0.78, 1.05),
                               lay_band("bottom", 0.035, LINEN_D, LINEN_D, motif="dots", motif_col=LINEN_D, lines=1,
                                        spacing=0.05, offset=0.03),
                               lay_dust(0.35, 0.40, 9), lay_hem_wear(0.3, 0.08, 9), lay_frayed_hem(0.03, LINEN_D),
                               ALB_FAR3, lay_highlight_cap(0.86)])
    st["lining_alb"] = dict(col=WOOL_D, weave=0.0, mottle=0.06, fold_amount=0.18, density=0.5, edge_light=0.0)
    if V4():  # v4: the underskirt's inside and its hidden back a mid linen-brown, not near black (it showed as a black
        # patch round the leg kicked back in the run)
        st["lining_alb"] = dict(col=ALB4_IN, weave=0.0, mottle=0.06, fold_amount=0.18, density=0.5, edge_light=0.0)
        st["alb_skirt"]["layers"] = [ly for ly in st["alb_skirt"]["layers"] if ly is not ALB_FAR3] + [
            lay_far_tint(0.45, ALB4_IN), lay_highlight_cap(0.86)]
    # the trousers: plain linen above the knee (hidden), the shins wrapped in linen bands, dusty at the foot
    st["trousers"] = dict(col=LINEN_D, weave=0.0, slub=0.05, mottle=0.06, layers=[
        lay_wraps(0.0, 0.70, 0.10, LINEN, 0.32), lay_dust(0.45, 0.45, 41)])
    st["thong"] = dict(kind="leather", col=LEATHER, stitch_rows=None)
    # the hood and the cape: felted wool, a sewn back seam, wear on the shoulders, two patches, a blanket-stitched
    # hem; the lining the faded blue (it shows round the face and at the cape's open front)
    st["cape"] = dict(wool, col=CAPE, fold_amount=0.34, layers=[
        lay_linen_folds(0.34, 0.06),
        lay_sewn_seams((-0.42, 0.0, 0.42), 0.72, 1.10),
        lay_creases(14, 0.55, 21, 0.15),
        lay_band("bottom", 0.06, CAPE_D, CAPE_L, motif="dots", motif_col=CAPE_L, spacing=0.045, offset=0.0, lines=1,
                 motif_size=0.2),
        lay_band("edges", 0.075, BLUE, BLUE_D, motif="dots", motif_col=BLUE_L, spacing=0.05, lines=1,
                 motif_size=0.16),
        lay_patches(CAPE_PATCHES3 if V3() else [(-0.42, 0.34, 0.36, 0.30, -8.0, PATCH_B),
                                                (0.60, 0.66, 0.26, 0.32, 14.0, PATCH_A),
                                                (0.30, -0.50, 0.17, 0.14, -20.0, LINEN_D)], seed=29),
        lay_wear_spots([(0.55, 0.85, 0.28), (-0.55, 0.85, 0.28), (0.0, -0.3, 0.3)], 0.12),
        lay_hem_wear(0.3, 0.07, 15), lay_dust(0.25, 0.14, 17), lay_frayed_hem(0.03, CAPE_D),
        lay_band_shadows([(0.0, 0.06)], edges=0.05)])
    st["cape_lining"] = dict(col=BLUE, weave=0.04, weave_period=0.026, diag=True, mottle=0.07, fold_amount=0.2,
                             density=0.45, edge_light=0.0, layers=[lay_wear_spots([(0.0, 1.0, 0.6)], 0.08),
                                                                   lay_far_tint(0.30, LINING_FAR3 if V3()
                                                                                else CAPE_D)])
    st["crown"] = dict(wool, col=CAPE, fold_amount=0.28, layers=[
        lay_linen_folds(0.26, 0.05),
        # the rolled brim (the bottom rows): the hood's edge turned back, its blue lining showing, a running stitch
        lay_band("bottom", 0.06, BLUE, BLUE_D, motif="dots", motif_col=BLUE_L, spacing=0.05, offset=0.0, lines=1,
                 motif_size=0.16),
        lay_creases(10, 0.7, 41, 0.14),
        lay_sewn_seams((0.0,), 0.80, 1.06),
        lay_wear_spots([(0.0, -0.15, 0.22)], 0.12)])
    st["tail"] = dict(wool, col=CAPE, fold_amount=0.0, layers=[
        lay_lines_v(0.09, CAPE_D, 0.01), lay_band("bottom", 0.06, BLUE, BLUE_D, motif="dots", motif_col=BLUE_L,
                                                  lines=1, spacing=0.05, offset=0.10, motif_size=0.2),
        lay_wear_spots([(0.0, 0.6, 0.3)], 0.10)])
    if V3():  # the tail: a lighter wool than the hood, blue piping down both edges, a sewn seam (reads in 1x)
        st["tail"] = dict(wool, col=CAPE_L, fold_amount=0.0, layers=[
            lay_lines_v(0.11, CAPE, 0.008), lay_tail_piping(),
            lay_band("bottom", 0.07, BLUE, BLUE_D, motif="dots", motif_col=BLUE_L, lines=1, spacing=0.05,
                     offset=0.10, motif_size=0.2),
            lay_wear_spots([(0.0, 0.6, 0.3), (0.4, 1.4, 0.25)], 0.10)])
    if V4():
        # v4: the crown without the blue hoop and without sewn meridians: a rolled brim in a darker tone of the same
        # wool, felted mottle, soft creases (the folds and the sag are in the mesh)
        st["crown"] = dict(wool, col=CAPE, fold_amount=0.42, layers=[
            lay_linen_folds(0.30, 0.05),
            lay_band("bottom", 0.05, CAPE_D, CAPE, motif="dots", motif_col=CAPE_L, spacing=0.05, offset=0.0,
                     lines=1, motif_size=0.14),
            lay_creases(7, 0.8, 43, 0.12),
            lay_wear_spots([(0.0, -0.15, 0.22), (0.5, 0.5, 0.3)], 0.10)])
        # the tail: the hood's wool only ~17% lighter (#8B775E), its folds shaded from the mesh, a blue band at the knot
        st["tail"] = dict(wool, col=TAIL4_COL, fold_amount=0.40, layers=[
            lay_creases(5, 0.9, 47, 0.10),
            lay_band("bottom", 0.06, BLUE, BLUE_D, motif="dots", motif_col=BLUE_L, lines=1, spacing=0.05,
                     offset=0.05, motif_size=0.2),
            lay_wear_spots([(0.0, 0.6, 0.3), (0.4, 1.4, 0.25)], 0.10)])
        # the cape's hem piped in the faded blue all round (the one colour shows from behind in 1x)
        st["cape"]["layers"][3] = lay_band("bottom", 0.075, BLUE, BLUE_D, motif="dots", motif_col=BLUE_L,
                                           spacing=0.045, offset=0.0, lines=1, motif_size=0.2)
    if V5():
        # v5: the crown's brim only a tone darker, fading out (no beret band); the light band on the peak
        st["crown"] = dict(wool, col=CAPE, fold_amount=0.42, layers=[
            lay_linen_folds(0.30, 0.05), lay_soft_brim5(0.90, 0.06, 0.08), lay_creases(6, 0.8, 43, 0.10),
            lay_wear_spots([(0.0, -0.15, 0.22), (0.5, 0.5, 0.3)], 0.08), lay_peak_band5()])
        st["tail"] = dict(wool, col=TAIL5_COL, fold_amount=0.12, ridge=0.3, layers=[
            lay_tail_band5(),
            lay_band("bottom", 0.06, BLUE, BLUE_D, motif="dots", motif_col=BLUE_L, lines=1, spacing=0.05,
                     offset=0.05, motif_size=0.2),
            lay_wear_spots([(0.0, 0.6, 0.3), (0.4, 1.4, 0.25)], 0.06)])
        st["tail_knot"] = dict(wool, col=TAIL5_COL, fold_amount=0.0, layers=[lay_creases(4, 0.9, 49, 0.12)])
        st["cape"]["layers"].append(lay_hood_back5())
        if V6():
            # v6: the band a tone lower (#8A765C), wider piping (in the painters); the brim hardly darker; the cape's
            # hem piped 0.12 (the cape and the robe no longer one brown mass from behind in 1x)
            st["tail"]["col"] = TAIL6_COL
            st["tail_knot"]["col"] = TAIL6_COL
            st["crown"]["layers"][1] = lay_soft_brim5(0.95, 0.05, 0.08)
            st["crown"]["layers"].append(lay_front_piping6())
            st["cape"]["layers"][3] = lay_band("bottom", 0.12, BLUE, BLUE_D, motif="dots", motif_col=BLUE_L,
                                               spacing=0.045, offset=0.0, lines=1, motif_size=0.2)
        # the sleeves' inside: the cuff's lining a shaded linen (it showed as a black ring round the raised hand)
        st["cuff_in"] = dict(col=ALB4_IN, weave=0.0, slub=0.04, mottle=0.06, fold_amount=0.0, density=0.5,
                             edge_light=0.0)
    if V7():
        # v7: the hood down: the roll (the hood's face edge, its blue lining on the inner top), the bag on the back
        st["hood_roll"] = dict(wool, col=CAPE, fold_amount=0.45, layers=[
            lay_linen_folds(0.22, 0.05), lay_roll_lining7(), lay_wear_spots([(0.0, 0.5, 0.3)], 0.08),
            lay_dust(0.2, 0.08, 71)])
        st["hood_bag"] = dict(wool, col=CAPE, fold_amount=0.40, layers=[
            lay_linen_folds(0.30, 0.05), lay_creases(6, 0.8, 73, 0.10), lay_bag_roundel7(),
            lay_wear_spots([(0.4, 0.6, 0.25), (-0.5, 0.3, 0.2)], 0.08),
            lay_band("bottom", 0.05, CAPE_D, CAPE, motif="dots", motif_col=CAPE_L, spacing=0.05, lines=0,
                     motif_size=0.14)])
        st["sun7_wood"] = dict(col="#C29A66", weave=0.0, mottle=0.08, edge_light=0.25, fold_amount=0,
                               layers=[lay_wood_grain(WOOD, 10, 5), lay_symbol_carving()])
        st["sun7_boss"] = dict(col="#A9834F", weave=0.0, mottle=0.08, edge_light=0.3, fold_amount=0,
                               layers=[lay_wood_grain(WOOD, 6, 7)])
        st["cord_red"] = dict(col=CORD7, weave=0.0, mottle=0.08, layers=[lay_rope(0.03, CORD7_D)])
    st["tassel_blue"] = dict(col=BLUE, weave=0.0, mottle=0.12, layers=[lay_lines_v(0.015, BLUE_D, 0.006)])
    st["shell"] = dict(col=SHELL, weave=0.0, mottle=0.06, fold_amount=0.45, ridge=1.0, relief=0.0, edge_light=0.2,
                       layers=[lay_shell_ribs(13)])
    st["shell_back"] = dict(col=SHELL_D, weave=0.0, mottle=0.08, fold_amount=0.0, edge_light=0.1)
    if V3():  # the linen darkened a tone, brown ribs, dark hollows (no longer the figure's brightest point)
        st["shell"] = dict(col=SHELL3, weave=0.0, mottle=0.08, fold_amount=0.55, ridge=0.6, relief=0.0,
                           edge_light=0.04, layers=[lay_shell_ribs3(11)])
        st["shell_back"] = dict(col=SHELL3_D, weave=0.0, mottle=0.08, fold_amount=0.0, edge_light=0.0)
    st["bead"] = dict(col=WOOD, weave=0.0, mottle=0.10, fold_amount=0, edge_light=0.25, layers=[lay_bead_wood()])
    st["bead_big"] = dict(col=WOOD_D, weave=0.0, mottle=0.10, fold_amount=0, edge_light=0.3, layers=[lay_bead_wood()])
    st["cord"] = dict(col=ROPE, weave=0.0, mottle=0.08, layers=[lay_rope(0.03)])
    st["symbol_wood"] = dict(col=WOOD_L, weave=0.0, mottle=0.10, edge_light=0.25, fold_amount=0,
                             layers=[lay_wood_grain(WOOD_D, 10, 5), lay_symbol_carving()])
    st["symbol_boss"] = dict(col=WOOD, weave=0.0, mottle=0.08, edge_light=0.3, fold_amount=0,
                             layers=[lay_wood_grain(WOOD_D, 6, 7)])
    st["copper"] = dict(kind="brass", col=COPPER, patina=0.0, layers=[lay_copper_patina(0.3)], density=0.6)
    st["gold"] = dict(kind="brass", col=COPPER, patina=0.0, layers=[lay_copper_patina(0.25)])
    st["copper_bell"] = dict(kind="brass", col=COPPER_L, patina=0.0, layers=[lay_copper_patina(0.35), lay_band(
        "bottom", 0.02, COPPER_D, COPPER_D, motif="dots", motif_col=COPPER_D, lines=0, spacing=1, offset=0.02)])
    st["sash"] = dict(col=BLUE, weave=0.05, weave_period=0.022, diag=True, slub=0.04, mottle=0.08, relief=emb,
                      layers=[lay_stripes([(0.025, 0.045, BLUE_L, None, None), (0.235, 0.255, BLUE_L, None, None)],
                                          BLUE), lay_linen_folds(0.12, 0.08), lay_dust(0.1, 0.12, 51),
                              lay_wear_spots([(0.0, 0.14, 0.25), (0.7, 0.14, 0.2)], 0.10)])
    st["sash_knot"] = dict(col=BLUE, weave=0.0, mottle=0.1, layers=[lay_lines_v(0.04, BLUE_D, 0.012)])
    st["sash_end"] = dict(col=BLUE, weave=0.05, weave_period=0.022, diag=True, mottle=0.08, fold_amount=0.3,
                          relief=emb, layers=[
                              lay_stripes([(0.04, 0.07, LINEN, None, None), (0.09, 0.105, BLUE_L, None, None)], BLUE),
                              lay_dust(0.25, 0.25, 53)])
    st["fringe_blue"] = dict(col=BLUE_D, weave=0.0, mottle=0.1, edge_light=0.0, layers=[
        lay_lines_v(0.018, BLUE_L, 0.006)])
    st["rope"] = dict(col=ROPE, weave=0.0, mottle=0.08, layers=[lay_rope(0.07)])
    st["rope_knot"] = dict(col=ROPE, weave=0.0, mottle=0.12, layers=[lay_rope(0.05)])
    st["rope_frayed"] = dict(col=ROPE, weave=0.0, mottle=0.14, layers=[lay_lines_v(0.015, ROPE_D, 0.006)])
    st["tassel"] = st["rope_frayed"]
    st["bag"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[lay_wear_spots([(0.0, 0.3, 0.3)], 0.1)])
    st["bag_flap"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[
        lay_stitch_edges("#B89A70", 0.03, 0.03), lay_wear_spots([(0.0, 0.1, 0.25)], 0.15)])
    st["strap_bag"] = dict(kind="leather", col=LEATHER_D, stitch_rows=None, layers=[
        lay_stitch_edges("#A88A62", 0.016, 0.025)])
    st["staff_wood"] = dict(col=WOOD_L, weave=0.0, mottle=0.12, fold_amount=0, edge_light=0.1, layers=[
        lay_wood_grain(WOOD_D, 16, 3), lay_wear_spots([(0.0, 0.5, 0.3)], 0.1)])
    st["gourd"] = dict(col=GOURD7 if V7() else GOURD, weave=0.0, mottle=0.14, fold_amount=0, edge_light=0.2, gradient=(0.78, 1.1),
                       layers=[lay_band("bottom", 0.03, COPPER, COPPER_D, motif="dots", motif_col=COPPER_L, lines=1,
                                        spacing=0.05, offset=0.20),
                               lay_lines_v(0.07, "#7A5A34", 0.008)])
    st["ribbon_blue"] = dict(col=BLUE, weave=0.04, weave_period=0.02, mottle=0.08, fold_amount=0.3, layers=[
        lay_stripes([(0.02, 0.035, LINEN, None, None)], BLUE)])
    st["shoe"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[lay_dust(0.12, 0.3, 61)])
    st["strap"] = dict(kind="leather", col=LEATHER_D, stitch_rows=None)
    return st


DEBUG_SHOTS = {
    # name: (pose, yaw, centre z, ortho scale)
    "w3": ("walk", -38.0, -1.0, 3.2), "ws": ("walk", -90.0, -1.0, 3.2), "r3": ("run", -38.0, -1.0, 3.2),
    "rs": ("run", -90.0, -1.0, 3.2), "back": ("rest", 180.0, 0.85, 6.8), "side": ("rest", -90.0, 0.85, 6.8),
    "front": ("rest", 0.0, 0.85, 6.8), "three": ("rest", -38.0, 0.85, 6.8), "head": ("rest", -30.0, 2.2, 2.6),
    "headb": ("rest", 150.0, 2.0, 3.0), "wback": ("walk", 180.0, 0.65, 6.6), "rside": ("run", -90.0, 0.65, 6.6),
    "headf": ("rest", 0.0, 2.2, 2.6), "side2": ("rest", 90.0, 0.85, 6.8), "heads": ("rest", 90.0, 2.2, 3.0), "htop": ("rest", 120.0, 2.6, 2.4), "hs2": ("rest", -90.0, 2.2, 3.0), "rback": ("run", 180.0, -1.0, 3.2), "rback2": ("run", 160.0, -1.0, 3.2), "rsb": ("run", 90.0, -0.6, 3.6), "rsidef": ("run", 90.0, 0.65, 6.6), "rb3": ("run", 140.0, 0.65, 6.6), "hb180": ("rest", 180.0, 2.0, 3.0), "pcam": ("walk", 160.0, 1.0, 5.4), "rf": ("run", 0.0, 0.65, 6.6), "b3": ("rest", 140.0, 0.65, 6.6),
}


def debug_render(body, out, spec):
    """PG_DEBUG=name,name,...: quick ortho shots (see DEBUG_SHOTS) and `player` (the 1x player camera)."""
    names = spec.split(",")
    cam = setup = K.setup_scene((420, 520), 20)
    del setup
    tmp = os.path.join(out, "_d.png")
    ims = []
    for nm in names:
        if nm == "player":
            K.player_render(body, out, "dbg_player.png", 160.0, "debug")
            cam = bpy.context.scene.camera
            cam.data.type = "ORTHO"
            bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 420, 520
            bpy.context.scene.cycles.samples = 20
            continue
        pose, yaw, cz, osc = DEBUG_SHOTS[nm]
        K.set_pose(body, pose)
        if os.environ.get("PG_PROBE2"):
            from mathutils.bvhtree import BVHTree
            dg = bpy.context.evaluated_depsgraph_get()
            ev = bpy.data.objects["L6_Welony"].evaluated_get(dg)
            me = ev.to_mesh()
            bvh = BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices], [tuple(pl.vertices) for pl in me.polygons])
            ev.to_mesh_clear()
            for part in ("RightFoot", "RightLowerLeg", "L7_Sandaly", "L2_Szata", "L1_Spodnia"):
                ob = body.parts[part] if part in body.parts else bpy.data.objects[part]
                e2 = ob.evaluated_get(dg)
                m2 = e2.to_mesh()
                worst = []
                for v in m2.vertices:
                    q = e2.matrix_world @ v.co
                    h = bvh.ray_cast(q + Vector((0, 3, 0)), Vector((0, -1, 0)), 3.0)
                    if h[0] is not None and h[0].y < q.y:
                        worst.append((round(q.y - h[0].y, 3), tuple(round(c, 2) for c in q)))
                e2.to_mesh_clear()
                worst.sort(reverse=True)
                print("  PROBE2", nm, part, len(worst), worst[:4])
        if os.environ.get("PG_PROBE"):
            ob = bpy.data.objects.get("L6_Welony")
            dg = bpy.context.evaluated_depsgraph_get()
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            vs = [ev.matrix_world @ v.co for v in me.vertices]
            low = sorted(vs, key=lambda q: q.z)[:5]
            print("  PROBE", nm, pose, [tuple(round(c, 2) for c in q) for q in low],
                  {b_.name: round(math.degrees(b_.matrix_basis.to_euler().x), 1) for b_ in body.arm.pose.bones
                   if b_.name.startswith("Cape")})
            ev.to_mesh_clear()
        cam.data.ortho_scale = osc
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), 1.2 if nm == "htop" else (0.70 if nm == "pcam" else 0.18))).normalized()
        cam.location = Vector((0, 0, cz)) + d * 12
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        ims.append(K.label(K.render_to(tmp), nm))
    K.set_pose(body, "rest")
    if ims:
        w, h = ims[0].size
        sheet = Image.new("RGB", (w * len(ims), h))
        for i, im in enumerate(ims):
            sheet.paste(im, (i * w, 0))
        sheet.save(os.path.join(out, "dbg.png"))


def clip_groups(report):
    def group(piece, part):
        if piece.startswith("sleeve"):
            return "rekaw>tulow" if part in ("UpperTorso", "LowerTorso") else "rekaw>reka"
        if piece in ("robe_torso", "tunic_torso"):
            return "tulow_stroju>ramie" if "Arm" in part else "tulow_stroju>tulow"
        if piece.startswith("veil"):
            return "welony"
        if "coin" in piece:
            return "monety"
        if "Leg" in part or "Foot" in part or piece.startswith(("trousers", "robe_skirt", "alb_skirt")):
            return "nogi_poly"
        return "inne"
    out = {}
    for (pose, piece, part), n in report.items():
        g = out.setdefault(pose, {})
        key = group(piece, part)
        g[key] = g.get(key, 0) + n
    return out


def flip_liners(objs, prefix="liner_sleeve_"):
    """v5: the sleeve liners face inward (the builder orients every piece outward)."""
    import bmesh
    for ob in objs:
        rng = [r_.split(",") for r_ in ob.get("piece_ranges", "").split(";") if r_]
        spans = [(int(a), int(b)) for nm, a, b in rng if nm.startswith(prefix)]
        if not spans:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.verts.ensure_lookup_table()
        fs = [f for f in bm.faces if any(a <= f.verts[0].index < b for a, b in spans)]
        bmesh.ops.reverse_faces(bm, faces=fs)
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
        print(f"  {ob.name}: liner faces turned inward", len(fs))


def peak_protrusion(pcs, yaw_deg=160.0, pitch_deg=35.0):
    """v5: how far the peak's end stands out of the hood's outline in the player camera (zza plecow, 35 deg): the
    distance in the image plane (studs at the figure) from the end to the 2D convex hull of the hood's head part
    (hood_cape over z 2.0 and the crown without the peak), and the side view's gap behind the hood's back."""
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    up = (Z - d * Z.dot(d)).normalized()
    rt = up.cross(d).normalized()
    pts = []
    for p in pcs:
        if p.name == "hood_cape":
            pts += [q for row in p.rows for q in row if q.z > 2.0]
        elif p.name == "hood_crown":
            pts += [q for row in p.rows[:CROWN4["neck_row"] + 1] for q in row]
    tip = CROWN4["end"] + CROWN4["end_dir"] * 0.07
    P2 = sorted({(round(q.dot(rt), 4), round(q.dot(up), 4)) for q in pts})

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for q in P2:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(P2):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    hull = lo[:-1] + hi[:-1]
    t2 = (tip.dot(rt), tip.dot(up))
    inside = all(cross(hull[k], hull[(k + 1) % len(hull)], t2) >= 0 for k in range(len(hull)))
    best = 1e9
    for k in range(len(hull)):
        a, b = hull[k], hull[(k + 1) % len(hull)]
        ab = (b[0] - a[0], b[1] - a[1])
        L2 = ab[0] ** 2 + ab[1] ** 2
        t = max(0.0, min(1.0, ((t2[0] - a[0]) * ab[0] + (t2[1] - a[1]) * ab[1]) / max(L2, 1e-9)))
        best = min(best, math.hypot(t2[0] - a[0] - t * ab[0], t2[1] - a[1] - t * ab[1]))
    back = max((q.y for p in pcs if p.name == "hood_cape" for row in p.rows for q in row
                if abs(q.z - tip.z) < 0.2 and abs(q.x - tip.x) < 0.3), default=0.0)
    res = {"kamera_gracza_poza_obrysem": round(-best if inside else best, 3),
           "bok_za_tylem_kaptura": round(tip.y - back, 3), "koniec": [round(c, 3) for c in tip]}
    if V6():  # v6: the horn's end against the dome's top (z 3.30) and the back of the head (y 0.599)
        res["koniec_nad_szczytem_kopuly"] = round(tip.z - CROWN4_TOP, 3)
        res["koniec_za_tylem_glowy"] = round(tip.y - 0.599, 3)
        res["promien_konca"] = CROWN4["r_end"]
    return res


def hood7_metrics(pcs):
    """v7: the roll against the shoulders: its width (x) against the cape's at the shoulders and the habit's
    shoulders, its top over the cape, the wheel's size and place, the tail's length."""
    roll = next(p for p in pcs if p.name == "hood_roll")
    cape = next(p for p in pcs if p.name == "hood_cape")
    rv = [q for row in roll.rows for q in row]
    cv = [q for row in cape.rows for q in row if q.z > 1.55]
    tail = TAIL4.get("top"), TAIL4.get("end")
    return {"zwal_szerokosc": round(2 * max(abs(q.x) for q in rv), 3),
            "pelerynka_szerokosc_nad_1.55": round(2 * max(abs(q.x) for q in cv), 3),
            "zwal_gora_z": round(max(q.z for q in rv), 3), "zwal_dol_z": round(min(q.z for q in rv), 3),
            "zwal_tyl_y": round(max(q.y for q in rv), 3),
            "kolo_srednica": 0.30, "kolo_srodek": [round(c, 3) for c in BAG7["wheel"]],
            "worek_czubek_z": round(BAG7["point"].z, 3),
            "ogon_od_do_z": [round(tail[0].z, 3), round(tail[1].z, 3)] if tail[0] is not None else None}


def trunk_widths(objs):
    """The front silhouette without the arms (vertices mostly skinned to an arm or a hand are skipped)."""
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
# the outfit


def outfit(variant, body):
    hb = head_bvh(body)
    pcs = []
    pcs += alb()
    rb = robe()
    for p in rb:  # the sleeves' armpit out of the UpperTorso in every pose
        if p.name.startswith("sleeve_"):
            sd = p.name.split("_")[1]
            fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
            sx = 1.0 if sd == "Left" else -1.0
            print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
    al = {p.name: p for p in pcs}
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for p in (al["tunic_torso"], rb[0]):
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                           lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
                                                           reach=0.08, tol=0.01))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        p = al["trousers_" + sd]
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        print(f"  {p.name}: points moved", K.push_out_body(
            p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.06,
            tol=0.01))
    pcs += rb
    robe_grids = [p for p in rb if p.kind == "grid" and not p.name.startswith(("robe_cuff", "sleeve"))]
    collar = [p for p in pcs if p.name == "tunic_collar"]
    sleeves = [p for p in rb if p.name.startswith("sleeve_")]
    sa, sash_rows = sash(robe_grids)
    pcs += sa
    rope, rope_path = rope_belt(sash_rows)
    pcs += rope
    pcs += shoes()
    torso_grids = [p for p in rb if p.name == "robe_torso"] + [al["tunic_torso"]] + collar
    hc, hc_rows = hood_cape(torso_grids, torso_grids + sleeves, hb)
    pcs += hc
    HOOD5.clear()
    if V5() and not V7():  # the hood's back repainted warm (rows hem first: index 6 is the hood's first row, z 1.98)
        HOOD5.update(rv=hc[0].row_v, row_len=hc[0].row_len, F=hc[0].fold, row0=6)
    if V7():  # v7: the hood down on the back (no crown on the head)
        CROWN4.clear()
        hd = hood_down7(hc[0], torso_grids + robe_grids, hb)
        pcs += hd
        pcs += liripipe_v7([hc[0]] + torso_grids + robe_grids + [sa[0]])
        pcs += back_sun7()
    else:
        cr = crown(hb, hc[0])
        pcs += cr
        CROWN4["row_v"] = cr[0].row_v if V5() else None
        if cfg()["tail"]:
            pcs += liripipe(cr[0], hc[0], torso_grids + robe_grids + [sa[0]])
    cb = grid_bvh([hc[0]])
    if V3():
        # v3: the back belongs to the hood's tail and the staff; the shell moves to the cape's right front (the
        # bag strap crosses the left), pinned where a pilgrim shows it, out of the rosary's way
        sp, sn = around_point(cb, -126.0, 1.40, 0.03)
        pcs += shell(sp, (sn + Vector((0, 0, 0.30))).normalized(), 0.30, "back_shell", "L5_Ozdoby",
                     w_fixed(cape_wt(sp)), ribs=9 if V5() else 11, rows_n=3 if V5() else 4)
    else:
        # the shell on the cape's back, between the shoulder blades
        sp, sn = around_point(cb, 90.0, 1.34, 0.035)
        pcs += shell(sp, (sn + Vector((0, 0, 0.25))).normalized(), 0.42 if V2() else 0.36, "back_shell",
                     "L5_Ozdoby", w_fixed(cape_wt(sp)), ribs=13, rows_n=4)
    pcs += bag_and_strap(robe_grids + [sa[0]], [hc[0]])
    pcs += rosary_neck(torso_grids + [hc[0]] + robe_grids)
    pcs += staff()
    return pcs


TITLES = {
    "v1a": "Pielgrzym v1a - welna brazowa, kaptur ze szpicem, rozaniec, kij z tykwa, muszla na plecach",
    "v1b": "Pielgrzym v1b - welna popielata, nizszy szpic kaptura, rozaniec, kij z tykwa, muszla na plecach",
    "v2": "Pielgrzym v2 - v1a + bez ciemnych plam podszewki w chodzie, wieksza muszla, okragle duze paciorki",
    "v3": "Pielgrzym v3 - ogon kaptura do pasa, miekka korona, len na muszli, kij po skosie, rozne latki",
    "v4": "Pielgrzym v4 - miekki kaptur z dlugim szpicem do tylu, zwezajacy sie ogon z chwostem na kosci",
    "v5": "Pielgrzym v5 - miekka korona v4 + jasny pas ogona z blekitna lamowka (jak v3) od szpica do szarfy",
    "v6": "Pielgrzym v6 - rog kaptura nad korona i do tylu, ogon dopiero od rogu, kaptur obejmuje twarz, bez beretu",
    "v7": "Pielgrzym v7 - kaptur opuszczony na plecy (zwal na barkach), kolo sloneczne na worku kaptura, tykwa 1.3x, "
          "rekawy dzwonowe",
}

LAYER_NAMES = {"L1_Spodnia": "len: koszula, spodnia spodnica pod habitem, owijacze na lydkach z rzemieniem",
               "L2_Habit": "habit z welny (stan, spodnica A do pol lydki, szerokie rekawy z wywinietym lnem, latki)",
               "L3_Pas": "szarfa blekitna z koncami, sznur z wezlami, dzwonek, krotki rozaniec, pasek torby",
               "L4_Torba": "torba podrozna (skora, klapa, miedziana sprzaczka)",
               "L5_Ozdoby": "rozaniec na szyi (duze paciorki, drewniany symbol), muszla na plecach",
               "L5_Glowa": "korona kaptura ze szpicem (sztywna), muszelka na rondzie",
               "L5_Kij": "kij pielgrzymi z tykwa i wstazkami (sztywny, UpperTorso)",
               "L6_Kaptur": "kaptur zalozony + pelerynka do lokci (welna, podszewka blekitna)",
               "L7_Sandaly": "sandaly z rzemieniami (skora, miedz)"}


def layer_names():
    if not V4():
        return LAYER_NAMES
    d = dict(LAYER_NAMES)
    d["L3_Pas"] = "szarfa blekitna z koncami, sznur z wezlami, dzwonek, pasek torby"
    d["L5_Ozdoby"] = "rozaniec na szyi (duze paciorki, drewniany symbol), muszla na pelerynie z przodu"
    d["L5_Glowa"] = "korona kaptura: miekka kopula z dlugim szpicem do tylu i w dol (sztywna), muszelka"
    d["L6_Kaptur"] = ("kaptur zalozony + pelerynka do lokci (welna, blekitna lamowka), ogon kaptura zwezajacy sie "
                      "z chwostem (kosci HoodTail, HoodTailEnd)")
    if V6():
        d["L5_Glowa"] = "korona kaptura: miekka kopula z rogiem nad glowa (do tylu, lekko w prawo), muszelka"
        d["L6_Kaptur"] = ("kaptur obejmujacy twarz + pelerynka do lokci (welna, blekitna lamowka 0.12), jasny pas "
                          "ogona od konca rogu do szarfy z chwostem (kosci HoodTail, HoodTailEnd)")
    if V7():
        d.pop("L5_Glowa", None)
        d["L2_Habit"] = "habit z welny (stan, spodnica A do pol lydki, rekawy dzwonowe od lokcia z wywinietym lnem, latki)"
        d["L3_Pas"] = "szarfa blekitna z koncami, sznur z wezlami, dzwonek miedziany z lewej z tylu, pasek torby"
        d["L5_Ozdoby"] = ("rozaniec na szyi (duze paciorki, drewniany symbol), drewniane kolo sloneczne na worku kaptura "
                          "na plecach, muszla na pelerynie z przodu")
        d["L5_Kij"] = "kij pielgrzymi z tykwa 1.3x (ochra) na czerwonym sznurze i wstazkami (sztywny, UpperTorso)"
        d["L6_Kaptur"] = ("kaptur opuszczony: miekki zwal welny na karku i barkach (blekitna podszewka na wierzchu "
                          "zwalu), worek kaptura na plecach, jasny pas ogona od czubka worka do szarfy z chwostem "
                          "(kosci HoodTail, HoodTailEnd); pelerynka do lokci (lamowka 0.12)")
    return d


def build_variant(variant, templates, out, render=True, fast=False, check=True, quick=False):
    global VARIANT
    VARIANT = variant
    set_palette(variant)
    lclib.clear()
    K.CAPE_CHAIN[:] = []
    K.CAPE_SWING.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    if V4() and TAIL4.get("hinge") is not None:  # the tail's chain (HoodTail, HoodTailEnd), swung like ClothSway
        K.CAPE_CHAIN[:] = tail4_bones()
        K.add_cape_bone(body, None)
    if os.environ.get("PG_HIDE"):
        pcs = [p for p in pcs if not p.name.startswith(tuple(os.environ["PG_HIDE"].split(",")))]
    sty = styles(variant)
    K.CFG.update({"bg": LINEN, "glow": [], "close_tgt": Vector((0, -0.2, 1.75)), "close_dist": 8.2,
                  "shadow_prefixes": ("rosary_", "cord_", "symbol", "rope_end", "sash_end"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Habit", "L6_Kaptur"),
                  "title_roblox": f"Pielgrzym {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine")
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    mx = albedo.max(axis=2, keepdims=True)
    albedo = albedo * np.where(mx > 0.90, (0.90 + (mx - 0.90) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"pg_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"pg_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"pg_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"pg_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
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
    if V5():
        flip_liners(objs)
    total = sum(tris.values())
    print(f"[{variant}] triangles per layer {tris}  total {total}")
    if os.environ.get("PG_TRIS"):
        per = []
        for ob in objs:
            rng = [r_.split(",") for r_ in ob["piece_ranges"].split(";")]
            cnt = {}
            for poly in ob.data.polygons:
                v0 = poly.vertices[0]
                for nm, a, b in rng:
                    if int(a) <= v0 < int(b):
                        cnt[nm] = cnt.get(nm, 0) + len(poly.vertices) - 2
                        break
            per += [(ob.name, nm, n) for nm, n in cnt.items()]
        for ln, nm, n in sorted(per, key=lambda t: -t[2])[:60]:
            print(f"   TRIS {ln:12s} {nm:28s} {n}")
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
    for p in pcs:  # the hood: texels fully occluded where its thin lining crossed out in a deep fold (dark squares)
        if p.name == "hood_cape" and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            sl = (slice(y, y + h), slice(x, x + w))
            a_ = ao[sl]
            ok = (a_ > 0.22).astype(np.float32)
            fill = K.blur(a_ * ok, 7.0) / np.maximum(K.blur(ok, 7.0), 1e-3)
            for _ in range(3):
                ok2 = (K.blur(ok, 7.0) > 0.05).astype(np.float32)
                fill = np.where(ok2 > 0, fill, K.blur(fill * ok2, 12.0) / np.maximum(K.blur(ok2, 12.0), 1e-3))
                ok = np.maximum(ok, ok2 * 0.999)
            ao[sl] = np.where(a_ > 0.22, a_, np.clip(fill, 0.55, 1.0))
    if os.environ.get("PG_SAVE_AO"):
        Image.fromarray((np.clip(ao, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(out, "_ao.png"))
        Image.fromarray((np.clip(albedo, 0, 1) * 255).astype(np.uint8), "RGB").save(os.path.join(out, "_albedo.png"))
    covered = ao < 0.999
    aoa = np.where(covered, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    soft = np.zeros_like(shade, dtype=bool)
    for p in pcs:  # light cloth (linen): a softer AO (or it reads as grey dirt); v3: the habit's torso too (its
        # AO under the cape baked dark arcs like shoulder blades)
        if (p.slot in ("linen",) or (V3() and p.name in ("robe_torso", "hood_tail"))) and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            soft[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = True
    shade = np.where(soft, 0.70 + 0.30 * np.clip(K.blur(aoa, 2.0), 0, 1) ** 0.8, shade)
    ab = np.clip(K.blur(aoa, 3.0), 0, 1)
    if V4():  # v4: the crown's 'trap' footprint baked patchy AO on its sides (dark blotches): a flat light shade
        # there (it sits on top in full light; its folds and creases are painted and in the normal map)
        for p in pcs:
            if p.name in ("hood_crown",) and p.rect is not None:
                x, y, w, h = [int(v) for v in p.rect]
                shade[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2] = 0.93
    if V5() and HOOD5:  # v5: the hood's back under the crown's lap and the peak: a soft AO (it baked a flat grey)
        for p in pcs:
            if p.name == "hood_cape" and p.rect is not None:
                x, y, w, h = [int(v) for v in p.rect]
                yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
                Vv = 1.0 - (yy + 0.5) / h
                su = ((xx + 0.5) / w - 0.5) * p.W
                mk = hood_back_mask5(Vv, su, p.H)
                sl = (slice(y, y + h), slice(x, x + w))
                shade[sl] = shade[sl] * (1 - mk) + (0.70 + 0.30 * ab[sl] ** 0.8) * mk
    for p in pcs:  # v5: the sleeve liners sit inside a tube (their baked AO is near black): a flat light shade
        if p.name.startswith("liner_sleeve_") and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            shade[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2] = 0.95
    for p in pcs:  # linings: light AO only
        if p.double and p.rect_in is not None:
            x, y, w, h = [int(v) for v in p.rect_in]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = 0.80 + 0.20 * ab[sl]
    for p in pcs:  # shared small parts (beads, copper): no AO (their neighbours' AO made them dark nuts)
        if p.share and p.rect is not None and p.kind == "grid" and p.uvmode == "norm":
            x, y, w, h = [int(v) for v in p.rect]
            shade[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = 1.0
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"pg_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # GLB without the template head (the repo is public: no Roblox template meshes in it)
    glb = os.path.join(out, f"{variant}_pielgrzym.glb")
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
    if V7():
        result["hood7"] = hood7_metrics(pcs)
        print(f"[{variant}] hood7", result["hood7"])
    if V4() and CROWN4.get("end") is not None:
        result["peak"] = peak_protrusion(pcs)
        print(f"[{variant}] peak", result["peak"])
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
    if os.environ.get("PG_DEBUG"):
        debug_render(body, out, os.environ["PG_DEBUG"])
        return result
    if render:
        result["sheet"] = K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        result["close"] = K.closeup_render(out, f"{variant}_zblizenie.png")
        if quick:
            return result
        result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                           "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        result["player_front"] = K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                 "kamera gracza: z przodu, 35 st., 35 studow, chod")
        result["roblox"] = K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def measurements(variant, r):
    m = measurements0(variant, r)
    if V7():
        ak = m["akcesoria"]
        for k in ("kaptur zalozony ze szpicem", "muszelka na kapturze"):
            ak.pop(k, None)
        ak = {"kaptur opuszczony: zwal na karku i barkach + worek na plecach": 1,
              "drewniane kolo sloneczne na plecach (0.30, na blekitnym krazku 0.52)": 1, **ak}
        ak["kij z tykwa (1.3x, ochra, czerwony sznur) i wstazkami"] = ak.pop("kij z tykwa i wstazkami")
        ak["dzwonek miedziany (lewy tyl pasa)"] = ak.pop("dzwonek miedziany")
        m["akcesoria"] = ak
        m["materialy"]["welna jasniejsza (pelerynka, kaptur) ~12% nad habitem"] = CAPE
        m["materialy"]["tykwa (ochra) i sznur (marzana)"] = f"{GOURD7} / {CORD7}"
        m["limity"].pop("ozdoba_glowy", None)
    return m


def measurements0(variant, r):
    def count(sub):
        return sum(1 for n in r["pieces"] if sub in n)
    head = r["tris"].get("L5_Glowa", 0)
    return {
        "rzecz": "postac.pielgrzym", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 11700, "warstwa": 4000, "ozdoba_glowy": 1500},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000 and head <= 1500,
        "warstwy": layer_names(),
        "materialy": {"welna (habit, kaptur, pelerynka)": WOOL, "len niebielony (koszula, spodnica, owijacze)": LINEN,
                      "welna blekitna (szarfa, podszewka kaptura, wstazki) - jedyny kolor": BLUE,
                      "drewno (paciorki, symbol, kij, tykwa)": WOOD, "skora (torba, pasek, sandaly, rzemienie)": LEATHER,
                      "konopie (sznur, sznurki)": ROPE, "miedz (dzwonek, okucia, sprzaczka)": COPPER},
        "akcesoria": {"kaptur zalozony ze szpicem": 1, "pelerynka do lokci": 1,
                      "rozaniec na szyi (paciorki)": count("rosary_l_") + count("rosary_r_") + count("rosary_drop"),
                      "drewniany symbol (wisior)": 1,
                      **({} if V4() else {"rozaniec przy pasie (paciorki)": count("rosary_belt_") - 2}),
                      **({"ogon kaptura z chwostem (kosci HoodTail, HoodTailEnd)": 1} if V4() else {}),
                      "dzwonek miedziany": 1, ("muszla na pelerynie z przodu" if V3() else "muszla na plecach"): 1,
                      "muszelka na kapturze": 1,
                      "kij z tykwa i wstazkami": 1, "torba z klapa i paskiem": 1, "sznur z wezlami": 1,
                      "szarfa z koncami": 1, "owijacze z rzemieniem": 2, "sandaly": 2,
                      "latki (malowane)": 12},
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak (Roblox: tylko kolor, normal, MR)",
                     "wykorzystanie_atlasu": r.get("atlas_use")},
        "szerokosci_studs": r["widths"],
        **({"szpic_kaptura": r["peak"]} if r.get("peak") else {}),
        **({"kaptur_opuszczony": r["hood7"]} if r.get("hood7") else {}),
        "szerokosci_bez_rak_studs": r.get("widths_trunk"),
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz 0.012 "
                                "studa), pozy rest, walk i run; glowa pominieta (korona kaptura odsunieta o 0.03)",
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
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--quick", action="store_true", help="only the views sheet and the close-up")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    templates = args.templates.rstrip("/") + "/"
    vs = ["v1a", "v1b"] if args.variant == "both" else [args.variant]
    for v in vs:
        r = build_variant(v, templates, args.out, render=not args.no_render, fast=args.fast, quick=args.quick)
        print(v, {k: r[k] for k in r if k not in ("pieces", "clip_pieces")})
        with open(os.path.join(args.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
