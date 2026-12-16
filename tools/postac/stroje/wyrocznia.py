"""Outfit "Wyrocznia" (postac.wyrocznia): the Priest's most expensive outfit, a veiled seer, on body B v3
(tools/postac/cialo_b.py).

Brief (Producent, R04): the signature is layered veils (on the block head as a stiff head ornament with falling
layers, the face and eyes visible; the veils at the back fall over the shoulders and the back) and necklaces of
coins (several rows of coins on the chest). Small things: an eye pendant, bracelets, bead fringes, a coin belt with
tassels, a layered robe (under-robe + over-robe + shawl), strapped sandals, a diadem. Palette: deep sea turquoise
(or desert ochre) + ivory + coin gold + one contrast (dusk plum). It must differ from the Dawn Priest (white + gold +
halo) and the Lamp Order: a mystic, moving fringes and veils, a lot of jewellery. 3+ layers, 3-5 materials, 5+
accessories, one painted 1024 atlas + normal map; no emission (Roblox layered clothing: colour, normal, MR only).

Layers (separate objects, one 1024 atlas; L5_Glowa is a rigid head accessory, the others layered clothing):
  L1_Spodnia  ivory linen under-robe: buttoned bodice, a coin-embroidered rolled collar, an ankle-length skirt with
              a woven hem band, beaded wrist cuffs, linen trousers
  L2_Szata    the over-robe (v1a turquoise, v1b ochre): V bodice, an A-line skirt open in front (plum lining), coin
              and chevron hem band, gold edge galloon with eyes, bell sleeves with a coin band and plum cuffs
  L3_Szal     the striped shawl round the neck and down the front to the knees (woven stripes, embroidered eyes,
              a coin band, bead fringe, tassels)
  L4_Pas      a wide plum sash with a knot and three bead tassels at the left hip, a row of hanging coins in front
  L5_Ozdoby   coin necklaces (2-3 rows of coins on chains over the chest), the eye pendant, stacked bangles, rings
  L5_Glowa    the head ornament (rigid, Head): the veil cap over the head (face open), a gold diadem with an eye
              crest rising over the head, a fringe of coins on the forehead, coin pendants at the temples
  L6_Welony   the falling veils (layered, Head -> UpperTorso -> bone "Cape"): a shoulder veil from the head over the
              shoulders with a coin fringe, and one or two long veils down the back with tassels
  L7_Sandaly  leather sandals over the body's boots, ankle wraps, crossed straps with brass buttons

Versions: v1a (turquoise robe, plum veils, three veils, three rows of coins, an almond crest) and v1b (ochre robe,
turquoise shoulder veil, two veils, two rows of coins, a crest of coin plates).
v2 = v1a chosen by the rubric (see WPISY.md) with the critic-style fixes of the self check.
v3 = v2 after the critic (R04, 3.8): three overlapping back veils with coin fringes (back_veils), a 1.5x crest with
thickness and an enamel inset, coin chains from the temples to the shoulders, hood coins past the shoulders, the hood
reworked (matte "velour" slot, folds, a wide edge band with coins, closer at the temples, a rounded jaw edge), the
alb's hidden back tinted robe-dark (no white shards in the stride), gold #C4A05A, five eyes, amber accents.
v4 = v3 after the critic (3.8): stepped back veils (+0.20 each lower, painted step shadows, 0.18 brighter coin
fringes), temple chains 0.3 out, veils hugging the back and bending on a 3-bone chain (Cape, Cape2, Cape3; 20 deg in
the run), no AO squares on the hood, corded shoulder coins, a cooler turquoise and a quieter plum, no gold galloon on
the cuffs and the hood's edge, the crest's back enamelled, sewn seams and a lozenge band, flared forearms, lighter
sandals.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/wyrocznia.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|v3|v4|both] [--no-render] [--fast]
"""

import json
import math
import os
import sys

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
import wyrocznia_geo as G  # noqa: E402
import wyrocznia_paint as P  # noqa: E402
import wyrocznia_kit as K  # noqa: E402
from wyrocznia_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402
from wyrocznia_kit import (w_trunk, w_arm, w_leg, w_foot, w_shoulders, w_fixed, head_bvh,  # noqa: E402
                           push_out_head, push_out_arms, fold_rows, gem, hull_radius, grid_bvh)

ATLAS = K.ATLAS
VARIANT = "v1a"
K.SLOTS.append("enamel")
K.SLOT_PROPS["enamel"] = (0.55, 0.0, 0.0, 0.0)
K.SLOT_PROPS["crystal"] = (0.12, 0.0, 0.0, 0.0)
K.SLOT_PROPS["gem"] = (0.12, 0.0, 0.0, 0.0)
K.SLOT_PROPS["linen"] = (0.9, 0.0, 0.1, 0.0)
K.SLOTS.append("coin")
K.SLOTS.append("velour")
K.SLOT_PROPS["velour"] = (0.86, 0.0, 0.12, 0.0)  # v3: the hood's plum wool-velvet, matte (no plastic gloss)
K.SLOT_PROPS["coin"] = (0.42, 0.55, 0.0, 0.0)

# palette (set per variant by set_palette): direction C, a cool robe, ivory, coin gold, one dusk-plum contrast
PALETTES = {
    "turkus": dict(ROBE="#1F5A5C", ROBE_D="#123A3D", ROBE_L="#3C8580", VEIL_OUT="#4E2A45", VEIL_OUT_L="#74405F",
                   VEIL_MID="#A8783C", SHAWL="#4A2843", SHAWL_ST="#B88A4A", CUFF="#4E2A45"),
    "ochra": dict(ROBE="#9A6B38", ROBE_D="#6A4622", ROBE_L="#C08F52", VEIL_OUT="#1F5A5C", VEIL_OUT_L="#3C8580",
                  VEIL_MID="#4E2A45", SHAWL="#4A2843", SHAWL_ST="#2D6D6A", CUFF="#1F5A5C"),
}
ROBE = ROBE_D = ROBE_L = VEIL_OUT = VEIL_OUT_L = VEIL_MID = SHAWL = SHAWL_ST = CUFF = "#000000"
ALB = "#E3D8C0"  # the under-robe linen (warm ivory, never white)
WHITE = ALB
IVORY = "#DCD0B4"  # the long inner veil, linings
PLUM = "#4E2A45"
PLUM_D = "#33192D"
GOLD_T = "#D9B45E"  # gold thread
GOLD_L = "#F0D58C"
GALLOON = "#C9A55A"
COIN = "#E2BC5C"  # coin gold (bright: the coins must read from the camera)
BRASS = "#B08A4A"
GOLD_M = "#D2AE5C"
AMBER = "#FFB35C"
LEATHER = "#5A3D28"
LEATHER_D = "#3B2A1F"
CORD = "#C9A55A"
TROUSERS = "#C9BFA8"
INK = "#3A2C1C"
DUSK = "#2F4652"

VCFG = {
    "v1a": dict(pal="turkus", top_veil=("veil_in", -0.55, 0.40), long_veils=((None, 0.34, 0.68, "veil_mid"),),
                shoulder_hem=(1.06, 1.22), necklaces=3, crest="almond"),
    "v1b": dict(pal="ochra", top_veil=("veil_mid", 0.45, 0.52), long_veils=(), shoulder_hem=(0.86, 1.16),
                necklaces=2, crest="coins"),
}
VCFG["v2"] = dict(VCFG["v1a"], top_veil=("veil_in", -0.55, 0.36), long_veils=((None, 0.34, 0.72, "veil_mid"),))
VCFG["v3"] = dict(VCFG["v2"])
VCFG["v4"] = dict(VCFG["v3"])


def cfg():
    return VCFG[VARIANT]


def set_palette(variant):
    globals().update(PALETTES[VCFG[variant]["pal"]])
    if variant == "v3":  # critic R04: an old, warmer gold (#C4A05A), not a bright yellow
        globals().update(COIN="#C4A05A", GOLD_T="#C4A05A", GOLD_M="#C09C58", GALLOON="#B39150", GOLD_L="#DCC284",
                         BRASS="#A88446", CORD="#B39150")
    if variant == "v4":  # critic R04 v3: the same old gold; turquoise ~10% toward dusk #2F4652, plum ~10% darker
        # and less saturated
        globals().update(COIN="#C4A05A", GOLD_T="#C4A05A", GOLD_M="#C09C58", GALLOON="#B39150", GOLD_L="#DCC284",
                         BRASS="#A88446", CORD="#B39150",
                         ROBE="#21585B", ROBE_D="#153B3F", ROBE_L="#3B7F7B", VEIL_OUT="#44283D", VEIL_OUT_L="#653D55",
                         SHAWL="#40263B", CUFF="#44283D", PLUM="#44283D", PLUM_D="#2C1828")


def v2():
    """v2 = v1a + the self-check fixes (budget, coins, veils' clearance and widths, crest, robe back)."""
    return VARIANT in ("v2", "v3", "v4")


def r3():
    """v3 (critic R04 3.8): back veils in layers, a bigger crest, coin chains at the temples, the hood reworked,
    the alb's split edges, gold #C4A05A, at most 5 eyes, a warm accent."""
    return VARIANT in ("v3", "v4")


def r4():
    """v4 (critic R04 v3 3.8): stepped back veils with dark gaps and bigger, brighter coin fringes, temple chains
    0.3 out, no AO squares on the hood, hung shoulder coins, veils hugging the back and bending in 3 segments
    (bone chain Cape, Cape2, Cape3), a cooler, quieter palette, less gold galloon, sewn seams and an embroidery band,
    flared forearm sleeves, lighter sandals."""
    return VARIANT == "v4"


def v3():
    return True


def v4():
    return True


# ---------------------------------------------------------------------------------------------------------------
# robe shape (body B v3: soles at -2.223, the hem 0.12 above them; from Kaplan Switu v4)

SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.76, -2.10]
SK_A = [0.700, 0.732, 0.772, 0.832, 0.882, 0.932, 0.979, 1.019, 1.059]
SK_B = [0.442, 0.462, 0.500, 0.550, 0.590, 0.630, 0.670, 0.708, 0.748]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07]
SK_G = [2.0, 5.0, 9.0, 13.0, 17.0, 20.0, 23.0, 25.0, 27.0]
SK_AMP = [0.0, 0.004, 0.012, 0.022, 0.032, 0.040, 0.047, 0.053, 0.058]
SK_N = 2.3
LOWER = 0.7



# ---------------------------------------------------------------------------------------------------------------
# helpers and painter layers (taken over from Kaplan Switu v4)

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


def draw_sun(cv, d, su, sv, r, col=GOLD_T, rays=16, core="#FFE9B8", shadow=True):
    x, y = cv.px(su, sv)
    R = r * cv.ppu
    if shadow:
        o = max(1, P.S) * 1.5
        P.sun_pts(d, x + o, y + o, R, rays, P.rgb8(P.hexf(col) * 0.3), core=None)
    P.sun_pts(d, x, y, R, rays, P.rgb8(P.hexf(col)), core=core, ring=P.rgb8(P.hexf(col) * 0.62))


def lay_suns(specs, col=GOLD_T, relief=1.0):
    """Big embroidered suns: [(su, sv, r, rays)] (sv < 0 counts from the top)."""
    def f(cv):
        def draw(d):
            for su, sv, r, rays in specs:
                draw_sun(cv, d, su, sv if sv >= 0 else cv.H + sv, r, col, rays)
        cv.overlay(draw, relief=relief)
    return f


def lay_sunburst(sv_top, r, ray_len, n_rays=15, spread=150.0, col=GOLD_T):
    """The cope's back: a big sun under the collar and long rays fanning down to the hem (couched gold thread,
    alternately a double line and a single one, tiny dots along the long ones)."""
    def f(cv):
        g = P.rgb8(P.hexf(col))
        gd = P.rgb8(P.hexf(col) * 0.7)
        dots = P.rgb8(P.hexf(GOLD_L))

        def draw(d):
            cx, cy = 0.0, cv.H - sv_top
            for k in range(n_rays):
                a = math.radians(-90 - spread / 2 + spread * k / (n_rays - 1))
                ca, sa = math.cos(a), math.sin(a)
                L = ray_len * (1.0 if k % 2 == 0 else 0.72)
                p0 = cv.px(cx + ca * r * 1.15, cy + sa * r * 1.15)
                p1 = cv.px(cx + ca * L, cy + sa * L)
                w = max(2, int((0.03 if k % 2 == 0 else 0.016) * cv.ppu))
                d.line((p0, p1), fill=g if k % 2 == 0 else gd, width=w)
                if k % 2 == 0:
                    n = int(L / 0.12)
                    for m in range(2, n):
                        t = m / n
                        x, y = cv.px(cx + ca * (r * 1.15 + (L - r * 1.15) * t), cy + sa * (r * 1.15 + (L - r * 1.15) * t))
                        e = 0.013 * cv.ppu
                        d.ellipse((x - e, y - e, x + e, y + e), fill=dots)
            draw_sun(cv, d, cx, cy, r, col, 24)
        cv.overlay(draw, relief=1.0)
    return f


def lay_ribbon_glyphs(specs, col=GOLD_T):
    """The stole's medallions along its length (sv from the end): ("sun" | "cross" | "rays", sv, size)."""
    def f(cv):
        g = P.rgb8(P.hexf(col))
        sh = P.rgb8(P.hexf(col) * 0.28)

        def cross(d, x, y, r, fill):
            w = r * 0.26
            d.polygon([(x - w, y - r), (x + w, y - r), (x + w * 0.7, y - w), (x + r, y - w), (x + r, y + w),
                       (x + w * 0.7, y + w), (x + w, y + r), (x - w, y + r), (x - w * 0.7, y + w), (x - r, y + w),
                       (x - r, y - w), (x - w * 0.7, y - w)], fill=fill)

        def draw(d):
            for kind, sv, size in specs:
                x, y = cv.px(0.0, sv)
                R = size / 2 * cv.ppu
                o = max(1, P.S) * 1.5
                if kind == "sun":
                    P.sun_pts(d, x + o, y + o, R, 12, sh, core=None)
                    P.sun_pts(d, x, y, R, 12, g, core="#FFE9B8", ring=P.rgb8(P.hexf(col) * 0.6))
                elif kind == "cross":
                    cross(d, x + o, y + o, R, sh)
                    cross(d, x, y, R, g)
                    e = R * 0.3
                    d.ellipse((x - e, y - e, x + e, y + e), outline=g, width=max(1, int(R * 0.12)),
                              fill=P.rgb8(P.hexf(AMBER)))
                elif kind == "rays":
                    for a in range(-60, 61, 30):
                        ca, sa = math.sin(math.radians(a)), -math.cos(math.radians(a))
                        d.line((x, y + R * 0.4, x + ca * R, y + R * 0.4 + sa * R), fill=g, width=max(1, int(R * 0.12)))
                    d.pieslice((x - R * 0.42, y, x + R * 0.42, y + R * 0.84), 180, 360, fill=g)
        cv.overlay(draw, relief=1.0)
    return f


def lay_sleeve_trim(sv0, sv1, width=0.085, us=(0.25, 0.75), col=GOLD_T):
    """v3: the upper sleeve's lamowka: a dusk-blue strip down the outer seam (ring U 0.75 on the left sleeve, 0.25 on
    the right; both are painted, the style is shared) from the bicep band to the shoulder, gold edge lines, small
    embroidered suns along it (the cuffs' motif)."""
    def f(cv):
        g = P.hexf(DUSK)
        for uc in us:
            sc = (2 * uc - 1) * cv.half
            m = (np.abs(cv.su - sc) < width / 2) & (cv.sv > sv0) & (cv.sv < sv1)
            cv.img = np.where(m[..., None], g[None, None, :] * (0.9 + 0.1 * cv.img.mean(axis=2, keepdims=True)),
                              cv.img)
        gl, sh = P.rgb8(P.hexf(col)), P.rgb8(P.hexf(col) * 0.3)

        def draw(d):
            lw = max(1, int(0.012 * cv.ppu))
            for uc in us:
                for side in (-1, 1):
                    pts = []
                    for yy in range(0, cv.h, 2):
                        sv = (1.0 - (yy + 0.5) / cv.h) * cv.H
                        if sv0 <= sv <= sv1:
                            su = (2 * uc - 1) * cv.half_at(sv) + side * (width / 2 - 0.012)
                            pts.append(cv.px(su, sv))
                    if len(pts) > 1:
                        d.line(pts, fill=gl, width=lw)
                n = max(1, int((sv1 - sv0) / 0.13))
                for k in range(n):
                    sv = sv0 + (k + 0.5) * (sv1 - sv0) / n
                    x, y = cv.px((2 * uc - 1) * cv.half_at(sv), sv)
                    R = width * 0.36 * cv.ppu
                    P.sun_pts(d, x + 1.5 * P.S, y + 1.5 * P.S, R, 12, sh, core=None)
                    P.sun_pts(d, x, y, R, 12, gl, core="#FFE9B8", ring=P.rgb8(P.hexf(col) * 0.62))
        cv.overlay(draw, relief=1.0)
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


def lay_enamel(rays=24, inner=0.42):
    """The halo's enamel plate (rows from the centre out): dusk blue darkening to the rim, gold wedge rays from the
    boss to the rim between fine cloisonne lines, a gold dot at each wedge's foot."""
    def f(cv):
        r = np.clip(cv.V, 0, 1)
        cv.mul(1.15 - 0.35 * r)
        g = P.rgb8(P.hexf(GOLD_T))
        gl = P.rgb8(P.hexf(GOLD_L))
        line = P.rgb8(P.hexf(GOLD_T) * 0.6)

        def at(fr, v):
            sv = v * cv.H
            half = cv.half_at(sv)
            return cv.px((fr - 0.5) * 2 * half, sv)

        def draw(d):
            for k in range(rays):
                c = (k + 0.5) / rays
                w = 0.5 / rays * (0.55 if k % 2 == 0 else 0.3)
                v1 = 1.0 if k % 2 == 0 else 0.86
                d.polygon([at(c - w, inner), at(c, v1), at(c + w, inner)], fill=g if k % 2 == 0 else gl)
                e = 0.016 * cv.ppu
                x, y = at(c, inner - 0.04)
                d.ellipse((x - e, y - e, x + e, y + e), fill=g)
                xa, ya = at(k / rays, inner)
                xb, yb = at(k / rays, 1.0)
                d.line((xa, ya, xb, yb), fill=line, width=max(1, int(0.005 * cv.ppu)))
        cv.overlay(draw, relief=0.8)
    return f


def engrave_rays(n=24, col="#6A4E22"):
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            for k in range(n):
                x = (k + 0.5) * cv.w / n
                d.line((x, 0, x, cv.h), fill=c, width=max(1, int(0.006 * cv.ppu)))
        cv.overlay(draw, relief=-0.5)
    return f


def engrave_pierced(rows=3, n=10, col="#1E140A"):
    """The censer's pierced lid: rows of small holes (dark), each with a lit lower lip."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        lip = P.rgb8(P.hexf(GOLD_L))

        def draw(d):
            for j in range(rows):
                y = cv.h * (0.62 + 0.11 * j)
                for k in range(n):
                    x = (k + 0.5 + 0.5 * (j % 2)) * cv.w / n
                    e = 0.012 * cv.ppu * (1.2 - 0.25 * j)
                    d.ellipse((x - e, y - e + 1, x + e, y + e + 1), fill=lip)
                    d.ellipse((x - e, y - e, x + e, y + e), fill=c)
        cv.overlay(draw, relief=-0.6)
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


def alb():
    pcs = []
    torso_w = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    # body B v3 torso + 0.032 (chest 0.825 -> 0.857)
    prof = [(0.36, 0.700, 0.420, 0.0, 2.5), (0.62, 0.656, 0.405, 0.0, 2.45), (0.95, 0.748, 0.430, -0.012, 2.4),
            (1.26, 0.858, 0.446, -0.02, 2.4), (1.47, 0.878, 0.424, -0.01, 2.4), (1.625, 0.794, 0.384, 0.0, 2.35),
            (1.745, 0.624, 0.326, 0.01, 2.25), (1.84, 0.454, 0.284, 0.01, 2.1), (1.90, 0.300, 0.258, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("tunic_torso", "L1_Spodnia", "linen", "tunic", torso_w, rows=rows, closed=True))
    # the amice: a rolled embroidered collar round the neck
    prof = [(1.84, 0.384, 0.312), (1.90, 0.312, 0.276), (1.99, 0.310, 0.272), (2.05, 0.282, 0.252)]
    rows = [G.ring(Vector((0, 0.01, z)), a, b, 2.1, 20) for z, a, b in prof]
    pcs.append(Piece("tunic_collar", "L1_Spodnia", "linen", "tunic_collar", "UpperTorso", rows=rows, closed=True))
    # the ankle-length under-skirt (inside the robe's skirt, 0.06 longer, a narrower front split)
    zs = [0.40, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.76, -2.19]
    gaps = [1.0, 2.0, 3.0, 5.0, 7.0, 8.5, 10.0, 11.0, 12.0]
    cols, nfold = 25, 14
    if v4():  # v4: lined (ivory silk, no see-through hole in the run from behind); fewer rows / columns pay for it
        zs = [0.40, 0.20, -0.15, -0.70, -1.25, -1.76, -2.19]
        gaps = [1.0, 2.0, 4.0, 7.0, 9.5, 11.0, 12.0]
        cols, nfold = 19, 9
    rows, cents, amps = [], [], []
    for z, g in zip(zs[::-1], gaps[::-1]):
        a, b, cy, amp = skirt_at(max(z, -2.10))
        d = 0.045 if z > 0.3 else 0.04
        a, b = a - d - (0.012 if z < -2.0 else 0.0), b - d - (0.012 if z < -2.0 else 0.0)
        if z > 0.3:
            a, b = 0.700, 0.420
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, cols, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp * 0.6)
    rows, F = fold_rows(rows, cents, amps, nfold, phase=1.1, edge_fade=0.06, closed=False)
    if r3():  # the hem only longer than the robe's in front (in the split); at the back and sides inside it
        for q in rows[0]:
            q.z += 0.13 * ss(-0.35, 0.25, q.y / max(1e-3, math.hypot(q.x, q.y)))
    pcs.append(Piece("alb_skirt", "L1_Spodnia", "linen", "alb_skirt",
                     lambda p: w_skirt(p, 0.3, LOWER, 0.3, True),
                     rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.6)),
                     double={"thick": 0.016, "style": "lining_silk", "slot": "silk", "density": 0.4} if v4() else None))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # narrow lace cuff at the wrist (pivot 0.08), out of the bell sleeve
        prof = [(-0.045, 0.188, 0.234), (0.02, 0.180, 0.224), (0.16, 0.176, 0.218)]
        if v4():  # v4: the lace cuff hugs the wrist (body B: forearm 0.144 x 0.134 at z 0.05-0.10, hand 0.12 x 0.20)
            prof = [(-0.045, 0.168, 0.238), (0.02, 0.160, 0.220), (0.16, 0.158, 0.212)]
        c = [Vector((sx * 0.96, -0.01, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.2, 12) for cc, (z, a, b) in zip(c, prof)]
        rows, F = fold_rows(rows, c, [0.014, 0.005, 0.0], 6)
        pcs.append(Piece("tunic_cuff_" + side, "L1_Spodnia", "linen", "tunic_cuff", side + "LowerArm", rows=rows,
                         closed=True, fold=F))
        # trousers over the body's knee breeches, into the shoes (shin v3: 0.216 at -1.60)
        prof = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.288, 0.288, 0.0),
                (-0.78, 0.304, 0.304, 0.0), (-0.52, 0.322, 0.322, 0.0), (-0.24, 0.334, 0.334, 0.0)]
        if r3():  # the body's dark breeches showed through at the thigh's front in the stride
            prof = [(z, a + (0.025 if z > -1.1 else 0.0), b + (0.03 if z > -1.1 else 0.0), cy - (0.012 if z > -1.1
                     else 0.0)) for z, a, b, cy in prof]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Spodnia", "linen", "trousers", w_leg(side), rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 robe


def robe():
    pcs = []
    # body B v3 torso + 0.065 at the chest (over the alb), a V opening in front
    prof = [(0.36, 0.734, 0.454, 0.00, 2.45, 1.5), (0.62, 0.690, 0.440, 0.00, 2.45, 1.5),
            (0.95, 0.784, 0.464, -0.012, 2.45, 2.5), (1.26, 0.892, 0.478, -0.02, 2.5, 7.0),
            (1.47, 0.912, 0.458, -0.01, 2.5, 15.0), (1.625, 0.828, 0.416, 0.00, 2.45, 25.0),
            (1.745, 0.658, 0.358, 0.01, 2.3, 33.0), (1.84, 0.488, 0.314, 0.01, 2.1, 40.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 29, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("robe_torso", "L2_Szata", "linen", "robe_torso",
                     lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)},
                     rows=rows, closed=False, inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 29, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = fold_rows(rows, cents, amps, 12, phase=0.4, edge_fade=0.08, closed=False)
    for i, p in enumerate(rows[0]):
        p.z += 0.03 * F[0][i]
    pcs.append(Piece("robe_skirt", "L2_Szata", "linen", "robe_skirt", lambda p: w_skirt(p, 0.3, LOWER),
                     rows=rows, closed=False, fold=F,
                     double={"thick": 0.022, "style": "lining_robe", "slot": "silk"},
                     inside=Vector((0, 0, -0.6))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # a bell sleeve: fitted cap, a soft elbow, widening to 0.35 at the cuff (shoulder pivot x 0.95, z 1.37)
        prof = [(0.10, 0.350), (0.24, 0.334), (0.42, 0.312), (0.60, 0.292), (0.76, 0.272), (0.86, 0.274),
                (1.00, 0.288), (1.16, 0.288), (1.30, 0.278), (1.44, 0.258), (1.55, 0.218), (1.62, 0.14)]
        amps = [0.010, 0.016, 0.018, 0.016, 0.006, 0.016, 0.012, 0.008, 0.0, 0, 0, 0]
        if v3():  # the upper-arm puff 15% smaller (never under the body's arm + 0.05)
            prof = [(z, max(0.235, r * (1.0 - 0.15 * ss(0.80, 1.05, z))) if z < 1.5 else r) for z, r in prof]
        c = [Vector((sx * (0.955 - 0.55 * max(0.0, z - 1.37) + 0.05 * ss(0.8, 0.15, z)), 0.0, z)) for z, _ in prof]
        # the bell flares front-back, not into the hips: x half axis at most 0.235 (v3: 0.215, the waist shows
        # between the arm and the robe)
        xa, xb = (0.215, 0.055) if v3() else (0.235, 0.15)
        if r4():  # v4: the bell 20% wider from the elbow down, the extra width going out (the waist stays clear)
            ex = [0.2 * ss(0.80, 0.35, z) for z, _ in prof]
            rows = [G.ring(cc + Vector((sx * 0.8 * 0.215 * e, 0, 0)), min(r, xa + xb * ss(0.85, 1.1, z)) * (1 + e),
                           r * 0.97 * (1 + e), 2.1, 12) for cc, (z, r), e in zip(c, prof, ex)]
        else:
            rows = [G.ring(cc, min(r, xa + xb * ss(0.85, 1.1, z)), r * 0.97, 2.1, 12) for cc, (z, r) in zip(c, prof)]
        cap = Vector((sx * 0.77, 0, 1.66))
        if v4():
            # v4: a rounded shoulder (no square box from the front): the rows above the armpit follow an ellipse
            # (outer edge x 0.87 + 0.30, height 0.33 over z 1.36, depth 0.255), the inner wall stays under the robe
            prof, c, amps, rows = prof[:9], c[:9], amps[:9], rows[:9]
            for z in (1.43, 1.53, 1.60, 1.645):
                e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
                outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
                cc = Vector((sx * (outer + inner) / 2, 0.0, z))
                rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 12))
                prof.append((z, 0.255 * e))
                c.append(cc)
                amps.append(0.0)
            cap = Vector((sx * 0.84, 0, 1.685))
        rows, F = fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L2_Szata", "linen", "sleeve", w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, cap)))
        # the turned-back dusk-blue cuff round the bell's mouth
        prof = [(0.07, 0.330), (0.085, 0.372), (0.18, 0.366), (0.27, 0.352), (0.285, 0.330)]
        ce, kx = (0.8 * 0.215 * 0.2, 1.2) if r4() else (0.0, 1.0)  # v4: round the 20% wider bell's mouth
        rows = [G.ring(Vector((sx * (1.005 + ce), 0, z)), (r * xa / 0.33 + (0.02 if 0.08 < z < 0.28 else 0.0)
                       + (0.012 if v3() else 0.0)) * kx, r * 0.98 * kx,
                       2.1, 12) for z, r in prof]
        pcs.append(Piece("robe_cuff_" + side, "L2_Szata", "velvet", "robe_cuff", side + "LowerArm", rows=rows,
                         closed=True, inside=Vector((sx * (1.005 + ce), 0, 0.18))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------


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
        for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
            sec = cialo_b.boot_section(0.0, a.y + y, g + zb - 0.012, g + zs + 0.01, g + zt + 0.024, w + 0.022)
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
            rows = [G.ring(Vector((sc.x, sc.y, zz)), rr, rr + 0.006, 2.0, nr) for zz, rr in
                    ((z - 0.03, r0), (z - 0.026, r0 + 0.016), (z + 0.026, r0 + 0.016), (z + 0.03, r0))]
            pcs.append(Piece(f"shoe_strap_{side}_{k}", "L7_Sandaly", "leather", "strap", side + "LowerLeg" if k else
                             w_foot(side), rows=rows, closed=True, inside=Vector((sc.x, sc.y, z))))
            o = Vector((sx, -0.25, 0)).normalized()
            bc = Vector((sc.x, sc.y, z)) + o * (r0 + 0.012)
            rows = G.lathe(bc, o, [(0.042, 0.0), (0.036, 0.016), (0.02, 0.026)], 6 if r4() else 8)
            pcs.append(Piece(f"shoe_button_{side}_{k}", "L7_Sandaly", "metal", "gold", side + "LowerLeg" if k else
                             side + "Foot", rows=rows, closed=True, uvmode="norm", caps=(None, bc + o * 0.03),
                             share="studs"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------


# ---------------------------------------------------------------------------------------------------------------
# Wyrocznia: painter layers


def lay_coin_rows(rows, col=None, r=0.035, gap=0.085):
    """Rows of embroidered / sewn coins across the piece at heights sv (studs from the hem; < 0 from the top)."""
    def f(cv):
        c = col or COIN

        def draw(d):
            for sv in rows:
                s = sv if sv >= 0 else cv.H + sv
                half = cv.half_at(s)
                n = max(1, int(2 * half / gap))
                for k in range(n):
                    su = -half + (k + 0.5) * 2 * half / n
                    x, y = cv.px(su, s)
                    P.motif_draw(d, "coin", x, y, r * 2 * cv.ppu, k, c, cv.rand)
        cv.overlay(draw, relief=0.9)
    return f


def lay_coin_rows_edges(at, col, r, gap):
    """v3: a row of embroidered coins along both open edges, `at` studs in from the edge."""
    def f(cv):
        def draw(d):
            s_ = 0.04
            while s_ < cv.H - 0.02:
                half = cv.half_at(s_)
                for sg in (-1, 1):
                    x, y = cv.px(sg * (half - at), s_)
                    P.motif_draw(d, "coin", x, y, r * 2 * cv.ppu, int(s_ / gap), col, cv.rand)
                s_ += gap
        cv.overlay(draw, relief=0.9)
    return f


def lay_big_eye(sv, size, col=GOLD_T, iris=None):
    """A big embroidered eye (the seer's sign) at height sv (< 0 from the top) on the centre line, with rays."""
    def f(cv):
        s = sv if sv >= 0 else cv.H + sv
        x, y = cv.px(0.0, s)
        R = size / 2 * cv.ppu
        g = P.rgb8(P.hexf(col))
        sh = P.rgb8(P.hexf(col) * 0.3)

        def draw(d):
            for a in range(-160, -15, 16):
                ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                L = R * (1.25 if (a // 16) % 2 == 0 else 1.0)
                d.line((x + ca * R * 0.62, y + sa * R * 0.42, x + ca * L, y + sa * L * 0.8), fill=g,
                       width=max(1, int(R * 0.05)))
            o = max(1, P.S) * 1.5
            e = R * 0.55
            d.ellipse((x - R + o, y - e + o, x + R + o, y + e + o), fill=sh)
            P.motif_draw(d, "eye", x, y, R, 0, iris or col, cv.rand)
        cv.overlay(draw, relief=1.0)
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


def styles(variant):
    emb = 0.7
    st = {}
    hem_band = [lay_band("bottom", 0.20, ROBE_D, GOLD_T, motif="coin", motif_col=COIN, spacing=0.11, motif_size=0.42,
                         offset=0.05),
                lay_band("bottom", 0.05, GALLOON, GALLOON, motif="chevron", motif_col="#7A5C2C", lines=0,
                         spacing=0.06, motif_size=0.5)]
    st["robe_skirt"] = dict(col=ROBE, weave=0.03, weave_period=0.03, slub=0.03, mottle=0.06, fold_amount=0.32,
                            relief=emb, ridge=0.35, edge_light=0.06, layers=[
                                lay_linen_folds(0.42, 0.06),
                                lay_band("bottom", 0.07, ROBE_D, GOLD_T, motif="chevron", motif_col=GOLD_T,
                                         spacing=0.07, offset=0.31, motif_size=0.45),
                                lay_sewn_seams((-0.62, -0.18, 0.18, 0.62), 0.82, 1.06), lay_creases(9, 0.4, 3, 0.14),
                                lay_hem_wear(0.6, 0.08, 7)] + hem_band + [
                                lay_band("edges", 0.085, GALLOON, "#8A6A35", motif="diamonds" if r3() else "eye",
                                         motif_col=ROBE, spacing=0.12 if r3() else 0.17, motif_size=0.40),
                                lay_band_shadows([(0.0, 0.25), (0.31, 0.38)], edges=0.085)] + (
                                [lay_big_eye(0.66, 0.34, GOLD_T, ROBE_L), lay_coin_rows([0.47], COIN, 0.024, 0.065)]
                                if variant == "v2" else [lay_coin_rows([0.47, 0.56], COIN, 0.022, 0.06)]
                                if r3() else []))
    st["robe_torso"] = dict(col=ROBE, weave=0.03, weave_period=0.03, slub=0.03, mottle=0.06, fold_amount=0.2,
                            relief=emb, ridge=0.35, edge_light=0.06, layers=[
                                lay_linen_folds(0.4, 0.05),
                                lay_sewn_seams((-0.45, 0.45), 0.82, 1.06),
                                lay_band("edges", 0.075, GALLOON, "#8A6A35", motif="diamonds" if r3() else "eye",
                                         motif_col=ROBE, spacing=0.11 if r3() else 0.15, motif_size=0.40),
                                lay_band_shadows([], edges=0.075)])
    st["sleeve"] = dict(col=ROBE, weave=0.03, weave_period=0.03, slub=0.03, mottle=0.06, fold_amount=0.34,
                        relief=emb, ridge=0.35, edge_light=0.06, layers=[
                            lay_linen_folds(0.3, 0.06),
                            lay_band("bottom", 0.13, ROBE_D, GOLD_T, motif="coin", motif_col=COIN, spacing=0.09,
                                     offset=0.18, motif_size=0.42),
                            lay_band("bottom", 0.03, GALLOON, GALLOON, motif="dots", motif_col="#7A5C2C", lines=0,
                                     spacing=0.05, offset=0.14),
                            lay_band("bottom", 0.10, ROBE_D, GOLD_T, motif="chevron", motif_col=GOLD_T, spacing=0.09,
                                     offset=1.0, lines=2, motif_size=0.42),
                            lay_sewn_seams((0.0,), 0.82, 1.06), lay_creases(5, 0.25, 11, 0.1),
                            lay_band_shadows([(0.14, 0.31), (1.0, 1.10)])])
    st["robe_cuff"] = dict(col=CUFF, weave=0.0, slub=0.0, mottle=0.06, relief=emb, layers=[
        lay_band("bottom", 0.17, CUFF, GOLD_T, motif="coin" if r3() else "eye", motif_col=GOLD_T,
                 spacing=0.1 if r3() else 0.13, offset=0.05, lines=1, motif_size=0.36),
        lay_band("top", 0.022, GALLOON, GALLOON, motif="dots", motif_col=GALLOON, lines=0, spacing=1)])
    st["lining"] = dict(col=IVORY, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.18, density=0.5, edge_light=0.0)
    st["lining_silk"] = dict(col=IVORY, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.18, density=0.5,
                             edge_light=0.0, layers=[lay_far_tint(0.5, ROBE_D)] if r3() else [])
    st["lining_robe"] = dict(col=PLUM, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.2, density=0.5,
                             edge_light=0.0)
    st["tunic"] = dict(col=ALB, weave=0.0, slub=0.04, mottle=0.035, relief=0.4, ridge=0.25, edge_light=0.08, layers=[
        lay_linen_folds(0.3, 0.05), lay_buttons(), lay_sewn_seams((-0.5, 0.5)),
        lay_band("top", 0.06, ROBE, GOLD_T, motif="chevron", motif_col=GOLD_T, spacing=0.07),
        lay_highlight_cap(0.90)])
    st["tunic_collar"] = dict(col=ALB, weave=0.0, slub=0.04, mottle=0.035, relief=0.5, layers=[
        lay_band("bottom", 0.13, ROBE, GOLD_T, motif="coin", motif_col=COIN, spacing=0.085, offset=0.025,
                 motif_size=0.42), lay_highlight_cap(0.90)])
    st["alb_skirt"] = dict(col=ALB, weave=0.0, slub=0.04, mottle=0.035, fold_amount=0.24, relief=0.5, ridge=0.25,
                           edge_light=0.08, layers=[
                               lay_linen_folds(0.26, 0.06), lay_sewn_seams((-0.5, 0.0, 0.5)),
                               lay_creases(7, 0.3, 5, 0.09), lay_hem_wear(0.5, 0.06, 9),
                               lay_stripes([(0.04, 0.16, ROBE, "chevron", GOLD_T), (0.18, 0.21, PLUM, None, None),
                                            (0.23, 0.29, SHAWL_ST, "beads", ROBE)], ALB),
                               lay_band_shadows([(0.0, 0.29)]), lay_highlight_cap(0.90)] + (
                               [lay_band("edges", 0.035, GALLOON, GALLOON, motif="dots", motif_col="#7A5C2C",
                                         lines=0, spacing=0.05), lay_far_tint(0.48, ROBE_D)] if r3() else []))
    st["tunic_cuff"] = dict(col=ALB, weave=0.0, slub=0.04, mottle=0.035, fold_amount=0.3, layers=[
        lay_band("bottom", 0.06, ROBE, GOLD_T, motif="beads", motif_col=AMBER, spacing=0.03, lines=1,
                 motif_size=0.45)])
    st["trousers"] = dict(col=TROUSERS, weave=0.0, slub=0.04, mottle=0.06, layers=[])
    # the striped shawl: plum ground, woven stripes, embroidered eyes, a coin band and a bead fringe at the ends
    eyes = [("eye", 0.62), ("eye", 1.25), ("eye", 1.9)]
    if r3():  # at most five eyes on the whole outfit: one on each stole end
        eyes = [("eye", 0.95)]
    st["shawl"] = dict(col=SHAWL, weave=0.05, weave_period=0.026, diag=True, slub=0.02, mottle=0.07, fold_amount=0.2,
                       relief=emb, layers=[
                           lay_stripes([(0.0, 0.10, GOLD_T, "coin", "#7A5C2C"), (0.13, 0.17, SHAWL_ST, None, None),
                                        (0.19, 0.31, ALB, "chevron", PLUM), (0.33, 0.37, SHAWL_ST, None, None),
                                        (0.40, 0.43, GOLD_T, None, None)], SHAWL),
                           lambda cv: [lay_big_eye(sv, 0.2, GOLD_T, ROBE_L)(cv) for _, sv in eyes if sv < cv.H - 0.4],
                           lay_scatter(60, "star", GOLD_T, (0.010, 0.018), 9, top=0.3, bottom=0.5),
                           lay_band("edges", 0.035, GOLD_T, "#5C4524", motif="dots", motif_col="#8A6A35", lines=1,
                                    spacing=1, motif_size=0.2)])
    st["fringe"] = dict(col="#A8783C" if r3() else PLUM_D, weave=0.0, mottle=0.1, edge_light=0.0, layers=[lay_fringe_beads(ROBE_L)])
    st["tassel"] = dict(col=GOLD_T, weave=0.0, mottle=0.12, layers=[lay_lines_v(0.03, "#7A5C2C", 0.008)])
    st["tassel_plum"] = dict(col=VEIL_OUT_L, weave=0.0, mottle=0.12, layers=[lay_lines_v(0.03, PLUM_D, 0.008)])
    st["sash"] = dict(col=PLUM, weave=0.05, weave_period=0.024, diag=True, mottle=0.07, relief=emb, layers=[
        lay_stripes([(0.0, 0.03, GOLD_T, None, None), (0.05, 0.075, ROBE_L, None, None)], PLUM),
        lay_coin_rows([0.14], COIN, 0.03, 0.075),
        lay_stripes([(0.205, 0.23, ROBE_L, None, None), (0.25, 0.30, GOLD_T, None, None)], PLUM)])
    st["knot"] = dict(col=PLUM, weave=0.0, mottle=0.1, layers=[lay_lines_v(0.04, PLUM_D, 0.01)])
    st["cord"] = dict(col=CORD, weave=0.0, mottle=0.08, layers=[lay_cord_twist(), lay_band(
        "bottom", 0.02, AMBER, AMBER, motif="beads", motif_col=ROBE_L, lines=0, spacing=0.03)])
    st["shoe"] = dict(kind="leather", col=LEATHER, stitch_rows=None)
    st["strap"] = dict(kind="leather", col=LEATHER_D, stitch_rows=None)
    st["brass"] = dict(kind="brass", col=BRASS, patina=0.18)
    st["gold"] = dict(kind="brass", col=GOLD_M, patina=0.06, engrave=engrave_rays(24))
    st["gold_plain"] = dict(kind="brass", col=GOLD_M, patina=0.05)
    st["coin"] = dict(kind="brass", col=COIN, patina=0.10, engrave=engrave_coin(), density=0.5)
    st["enamel"] = dict(col=ROBE_L, weave=0.0, mottle=0.08, layers=[lay_enamel(16, 0.5)], edge_light=0.0)
    st["bangle_enamel"] = dict(col=ROBE_L, weave=0.0, mottle=0.06, layers=[lay_band(
        "bottom", 0.02, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1, offset=0.0),
        lay_coin_rows([0.03], COIN, 0.008, 0.03)], edge_light=0.2)
    st["iris"] = dict(col=ROBE_L, weave=0.0, mottle=0.0, edge_light=0.0, layers=[lay_iris("#2E8C86")])
    st["eye_white"] = dict(col="#E9DFC8", weave=0.0, mottle=0.04, edge_light=0.0, layers=[lay_eye_white])
    st["pupil"] = dict(col="#1A1420", weave=0.0, mottle=0.05, edge_light=0.3)
    st["crystal"] = dict(kind="crystal4", foot=0.22)
    # v3: amber that stays amber from the front (crystal4's pale tip read white): deep orange to honey, a glint ring
    st["amber"] = dict(col="#D98A2E", weave=0.0, mottle=0.10, gradient=(0.72, 1.18), edge_light=0.25, fold_amount=0)
    st["chainlinks"] = dict(kind="brass", col=GOLD_M, patina=0.05, engrave=engrave_links(), density=0.6)
    # the veils: the cap and the shoulder veil (velvet-silk, a gold coin border), the long ones thinner
    veil_border = [lay_band("bottom", 0.11, VEIL_OUT, GOLD_T, motif="coin", motif_col=COIN, spacing=0.08,
                            motif_size=0.40, offset=0.03),
                   lay_band("bottom", 0.03, GALLOON, GALLOON, motif="dots", motif_col="#7A5C2C", lines=0,
                            spacing=0.05)]
    st["veil_cap"] = dict(col=VEIL_OUT, weave=0.03, weave_period=0.02, mottle=0.06, fold_amount=0.2, relief=emb,
                          ridge=0.4, layers=[
                              lay_lines_v(0.16, VEIL_OUT_L, 0.008),
                              lay_band("edges", 0.08, VEIL_OUT_L, GOLD_T, motif="coin", motif_col=COIN,
                                       spacing=0.08, motif_size=0.40),
                              lay_band("bottom", 0.06, VEIL_OUT_L, GOLD_T, motif="dots", motif_col=GOLD_T,
                                       spacing=0.06)])
    st["veil_out"] = dict(col=VEIL_OUT, weave=0.03, weave_period=0.02, mottle=0.06, fold_amount=0.3, relief=emb,
                          ridge=0.4, layers=[
                              lay_linen_folds(0.32, 0.05),
                              lay_sewn_seams((-0.66, -0.33, 0.0, 0.33, 0.66), 0.84, 1.08),
                              lay_band("bottom", 0.05, VEIL_OUT_L, GOLD_T, motif="chevron" if r3() else "eye",
                                       motif_col=GOLD_T, spacing=0.1 if r3() else 0.14, offset=0.17,
                                       motif_size=0.5)] + veil_border + ([
                              lay_creases(16, 0.75, 21, 0.16), lay_hem_wear(0.35, 0.05, 15),
                              lay_band("edges", 0.13, PLUM_D, GOLD_T, motif="dots", motif_col=PLUM_D, spacing=1, lines=2),
                              lay_coin_rows_edges(0.065, COIN, 0.032, 0.085),
                              lay_band("edges", 0.022, GALLOON, GALLOON, motif="dots", motif_col="#7A5C2C", lines=0,
                                       spacing=0.05, offset=0.13),
                              lay_band_shadows([(0.0, 0.14)], edges=0.15)] if r3() else [
                              lay_band("edges", 0.06, VEIL_OUT_L, GOLD_T, motif="dots", motif_col=GOLD_T,
                                       spacing=0.07),
                              lay_band_shadows([(0.0, 0.14)], edges=0.06), lay_hem_wear(0.3, 0.05, 15)]))
    st["veil_out_in"] = dict(col=("#3A1F34" if r3() else SHAWL if v2() else IVORY), weave=0.0, mottle=0.05, fold_amount=0.2, density=0.5, edge_light=0.0)
    st["veil_in"] = dict(col=IVORY, weave=0.0, slub=0.04, mottle=0.04, fold_amount=0.3, relief=emb, ridge=0.25,
                         edge_light=0.08, layers=[
                             lay_sheer_hem(0.08), lay_linen_folds(0.22, 0.07),
                             lay_stripes([(0.02, 0.14, ROBE, "coin", COIN), (0.16, 0.19, PLUM, None, None),
                                          (0.21, 0.24, GOLD_T, None, None)], IVORY),
                             ] + ([lay_band("top", 0.09, PLUM, GOLD_T, motif="coin", motif_col=COIN, spacing=0.08,
                                            motif_size=0.42),
                                   lay_scatter(26, "star", GOLD_T, (0.012, 0.02), 17, top=0.5, bottom=0.4),
                                   lay_big_eye(-1.12, 0.44, GOLD_T, ROBE_L),
                                   lay_coin_rows([-0.62], COIN, 0.026, 0.07)] if r3() else [
                                  lay_scatter(40, "eye", ROBE, (0.02, 0.03), 17, top=1.3, bottom=0.4),
                                  lay_big_eye(-0.62, 0.36, GOLD_T, ROBE_L),
                                  lay_coin_rows([-1.05], COIN, 0.026, 0.07)]) + [
                             lay_band("edges", 0.035, GOLD_T, "#7A5C2C", motif="dots", motif_col="#7A5C2C", lines=0,
                                      spacing=1), lay_hem_wear(0.4, 0.05, 19), lay_highlight_cap(0.9)])
    st["veil_mid"] = dict(col=VEIL_MID, weave=0.0, slub=0.02, mottle=0.05, fold_amount=0.32, relief=emb, ridge=0.4,
                          edge_light=0.1, layers=[
                              lay_sheer_hem(0.12), lay_linen_folds(0.2, 0.07),
                              lay_stripes([(0.03, 0.13, VEIL_OUT, "chevron", GOLD_T),
                                           (0.15, 0.18, ROBE_L, None, None), (0.20, 0.215, GOLD_T, None, None)],
                                          VEIL_MID),
                              lay_scatter(120, "star", GOLD_T, (0.01, 0.02), 23, top=0.4, bottom=0.25),
                              lay_band("edges", 0.03, GOLD_T, "#7A5C2C", motif="dots", motif_col="#7A5C2C", lines=0,
                                       spacing=1)])
    st["veil_plum"] = dict(col=VEIL_OUT, weave=0.03, weave_period=0.02, mottle=0.06, fold_amount=0.32, relief=emb,
                           ridge=0.4, edge_light=0.08, layers=[
                               lay_linen_folds(0.24, 0.06),
                               lay_stripes([(0.02, 0.13, GOLD_T, "coin", "#6E5226"),
                                            (0.15, 0.175, VEIL_MID, None, None)], VEIL_OUT),
                               lay_scatter(90, "star", GOLD_T, (0.012, 0.024), 29, top=0.6, bottom=0.25),
                               lay_creases(7, 0.5, 33, 0.12),
                               lay_band("edges", 0.04, GOLD_T, "#6E5226", motif="dots", motif_col="#6E5226", lines=0,
                                        spacing=1), lay_hem_wear(0.5, 0.06, 31)])
    st["veil_lining"] = dict(col=IVORY, weave=0.0, mottle=0.05, fold_amount=0.2, density=0.45, edge_light=0.0)
    st["veil_mid_lining"] = dict(col=VEIL_MID, weave=0.0, mottle=0.05, fold_amount=0.2, density=0.45,
                                 edge_light=0.0)
    if VARIANT == "v4":
        st["lining_silk"] = dict(col=PLUM, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.2, density=0.5,
                                 edge_light=0.0)  # v4: the alb's inside in the robe's plum lining (run from behind)
        styles_v4(st, emb, hem_band, veil_border)
    return st


def styles_v4(st, emb, hem_band, veil_border):
    """v4 (critic R04 v3): gold only on the coins, the diadem and the eyes (no galloon on the cuffs and the hood's
    edge); sewn seams that read on the linen and the turquoise, an embroidered band of lozenges under the sash; the
    back veils' step shadows; the back fringe's coins a brighter gold."""
    seam_d, seam_l = 0.70, 1.12
    tq_line = "#8FB9AE"  # pale turquoise thread (embroidery without gold)
    st["coin_bright"] = dict(kind="brass", col="#DDBF72", patina=0.05, engrave=engrave_coin(), density=0.5)
    st["robe_skirt"] = dict(st["robe_skirt"], layers=[
        lay_linen_folds(0.42, 0.06),
        lay_band("bottom", 0.07, ROBE_D, GOLD_T, motif="chevron", motif_col=GOLD_T, spacing=0.07, offset=0.31,
                 motif_size=0.45),
        lay_sewn_seams((-0.62, -0.18, 0.18, 0.62), seam_d, seam_l), lay_creases(9, 0.4, 3, 0.14),
        lay_hem_wear(0.6, 0.08, 7)] + hem_band + [
        # the embroidered band under the sash (z ~0.12-0.25): lozenges in pale turquoise and ivory thread
        lay_band("top", 0.13, ROBE_D, tq_line, motif="diamonds", motif_col="#D8CBA8", spacing=0.11, offset=0.31,
                 lines=2, motif_size=0.40),
        lay_band("edges", 0.085, GALLOON, "#8A6A35", motif="diamonds", motif_col=ROBE, spacing=0.12,
                 motif_size=0.40),
        lay_band_shadows([(0.0, 0.25), (0.31, 0.38)], edges=0.085),
        lay_coin_rows([0.47, 0.56], COIN, 0.022, 0.06)])
    st["robe_torso"] = dict(st["robe_torso"], layers=[
        lay_linen_folds(0.4, 0.05), lay_sewn_seams((-0.45, 0.0, 0.45), seam_d, seam_l),
        lay_band("bottom", 0.10, ROBE_D, tq_line, motif="diamonds", motif_col="#D8CBA8", spacing=0.11,
                 offset=0.0, lines=1, motif_size=0.40),
        lay_band("edges", 0.075, GALLOON, "#8A6A35", motif="diamonds", motif_col=ROBE, spacing=0.11,
                 motif_size=0.40),
        lay_band_shadows([], edges=0.075)])
    st["sleeve"] = dict(st["sleeve"], layers=[
        lay_linen_folds(0.3, 0.06),
        lay_band("bottom", 0.13, ROBE_D, tq_line, motif="coin", motif_col=COIN, spacing=0.09, offset=0.18,
                 motif_size=0.42, lines=1),
        lay_band("bottom", 0.10, ROBE_D, tq_line, motif="diamonds", motif_col="#D8CBA8", spacing=0.09, offset=1.0,
                 lines=2, motif_size=0.42),
        lay_sewn_seams((0.0, 0.5), seam_d, seam_l), lay_creases(5, 0.25, 11, 0.1),
        lay_band_shadows([(0.18, 0.31), (1.0, 1.10)])])
    st["robe_cuff"] = dict(st["robe_cuff"], layers=[
        lay_band("bottom", 0.17, CUFF, VEIL_OUT_L, motif="coin", motif_col=COIN, spacing=0.1, offset=0.05,
                 lines=1, motif_size=0.36)])
    st["tunic"] = dict(st["tunic"], layers=[
        lay_linen_folds(0.3, 0.05), lay_buttons(), lay_sewn_seams((-0.5, -0.25, 0.25, 0.5), 0.74, 1.05),
        lay_band("top", 0.06, ROBE, tq_line, motif="chevron", motif_col=tq_line, spacing=0.07),
        lay_highlight_cap(0.90)])
    st["alb_skirt"] = dict(st["alb_skirt"], layers=[
        lay_linen_folds(0.26, 0.06), lay_sewn_seams((-0.82, -0.5, 0.0, 0.5, 0.82), 0.74, 1.05),
        lay_creases(7, 0.3, 5, 0.09), lay_hem_wear(0.5, 0.06, 9),
        lay_stripes([(0.04, 0.16, ROBE, "chevron", tq_line), (0.18, 0.21, PLUM, None, None),
                     (0.23, 0.29, SHAWL_ST, "beads", ROBE)], ALB),
        lay_band_shadows([(0.0, 0.29)]),
        # one embroidered band down the split's edges (seen between the robe's front edges): turquoise lozenges
        lay_band("edges", 0.09, ALB, ROBE, motif="diamonds", motif_col=ROBE, spacing=0.10, offset=0.06, lines=2,
                 motif_size=0.42),
        lay_far_tint(0.48, ROBE_D), lay_highlight_cap(0.90)])
    # the hood: no gold galloon on the edges (the coins on it stay); plum-on-plum lines instead of gold
    st["veil_out"] = dict(st["veil_out"], layers=[
        lay_linen_folds(0.32, 0.05),
        lay_sewn_seams((-0.66, -0.33, 0.0, 0.33, 0.66), 0.78, 1.10),
        lay_band("bottom", 0.05, VEIL_OUT_L, VEIL_OUT_L, motif="chevron", motif_col="#9C7A8E", spacing=0.1,
                 offset=0.17, motif_size=0.5),
        lay_band("bottom", 0.11, VEIL_OUT, VEIL_OUT_L, motif="coin", motif_col=COIN, spacing=0.08, motif_size=0.40,
                 offset=0.03),
        lay_creases(16, 0.75, 21, 0.16), lay_hem_wear(0.35, 0.05, 15),
        lay_band("edges", 0.13, PLUM_D, VEIL_OUT_L, motif="dots", motif_col=PLUM_D, spacing=1, lines=1),
        lay_coin_rows_edges(0.065, COIN, 0.032, 0.085),
        lay_band_shadows([(0.0, 0.14)], edges=0.15)])
    # the back veils: thinner gold edges, the step shadow of the veil over each
    for name, k in (("veil_plum", 0), ("veil_mid", 1)):
        lay = [f for f in st[name]["layers"]]
        lay.insert(len(lay) - 1, lay_step_shadow(k))
        st[name] = dict(st[name], layers=lay)


# ---------------------------------------------------------------------------------------------------------------
# small parts


def coin(c, nrm, r, name, layer, wt, up=Z, spin=0.0, sides=6):
    """A coin: a thin hexagonal prism (20 triangles) facing nrm; all coins share one atlas rectangle."""
    rot = G.mat_look(nrm, up)
    if spin:
        rot = rot @ Matrix.Rotation(math.radians(spin), 3, Y)
    outl = [(r * math.cos(math.radians(90 + 360.0 * k / sides)), r * math.sin(math.radians(90 + 360.0 * k / sides)))
            for k in range(sides)]
    v, f = G.prism(outl, max(0.012, r * 0.22), c, rot)
    return Piece(name, layer, "coin", "coin", wt, verts=v, faces=f, inside=c, share="coins")


def almond_outline(w, h, n=8):
    pts = []
    for k in range(n + 1):
        a = math.pi * k / n
        pts.append((-w * math.cos(a), h * math.sin(a) ** 0.9))
    for k in range(1, n):
        a = math.pi * k / n
        pts.append((w * math.cos(a), -h * math.sin(a) ** 0.9))
    return pts


def eye_ornament(c, nrm, r, name, layer, wt, up=Z, plate=True):
    """The seer's eye: a gold almond plate, an ivory almond in front, a turquoise iris disc, a dark pupil stone."""
    nrm = nrm.normalized()
    rot = G.mat_look(nrm, up)
    pcs = []
    if plate:
        v, f = G.prism(almond_outline(r * 1.25, r * 0.78), 0.035, c + nrm * 0.0, rot)
        pcs.append(Piece(name + "_plate", layer, "metal", "gold", wt, verts=v, faces=f, inside=c))
    v, f = G.prism(almond_outline(r * 1.02, r * 0.56), 0.02, c + nrm * 0.026, rot)
    pcs.append(Piece(name + "_white", layer, "linen", "eye_white", wt, verts=v, faces=f, inside=c + nrm * 0.026))
    ic = c + nrm * 0.036
    rows = G.lathe(ic, nrm, [(r * 0.50, 0.0), (r * 0.44, 0.018), (r * 0.30, 0.028)], 12)
    pcs.append(Piece(name + "_iris", layer, "enamel", "iris", wt, rows=rows, closed=True, uvmode="norm",
                     caps=(None, ic + nrm * 0.032)))
    pc = gem(ic + nrm * 0.03, nrm, r * 0.17, name + "_pupil", layer, wt, share="pupils")
    pc.style = "pupil"
    pcs.append(pc)
    return pcs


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


def shawl(under):
    """The striped shawl: round the back of the neck (under the veils), over both shoulders and down the front to
    the knees (-0.62), widening to the ends; a bead fringe and two tassels at each end."""
    bvh = grid_bvh(under)
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        front = []
        y_min = None
        for z in (1.50, 1.24, 0.92, 0.60, 0.30, 0.0, -0.25, -0.45, -0.62):
            x = sx * interp(z, [-0.6, 0.3, 1.5], [0.50, 0.47, 0.49])
            hit = bvh.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)), 6.0)
            y = hit[0].y if hit[0] is not None else -0.5
            n = hit[1].normalized() if hit[0] is not None else Vector((0, -1, 0))
            if z < 1.2:
                y = min(y, y_min) if y_min is not None else y
                y_min = y if y_min is None else min(y_min, y)
                n = (n * 0.4 + Vector((0, -1, 0))).normalized()
            hang = 0.02 * ss(0.3, -0.6, z)
            front.append((Vector((x, y - 0.035 - hang, z)), n))
        front = front[::-1]
        cs = [c for c, _ in front]
        ns = [n for _, n in front]
        c2, n2 = neck_points(bvh, sx, 0.58, 0.38)
        cs += c2
        ns += n2
        widths = [interp(c.z, [-0.6, 0.2, 1.4, 1.7], [0.40, 0.33, 0.28, 0.24]) for c in cs[:-7]] + [0.24] * 7
        rows, folds = ribbon_rows(cs, ns, widths, sx)
        if v2():  # in front of the flaring skirt everywhere (the band's outer edge cut into the A-line)
            for row in rows:
                for k, q in enumerate(row):
                    if q.z > 1.2:
                        continue
                    yb = None
                    for dz in (-0.1, -0.05, 0.0, 0.05):
                        hh = bvh.ray_cast(Vector((q.x, -3.0, q.z + dz)), Vector((0, 1, 0)), 6.0)
                        if hh[0] is not None:
                            yb = hh[0].y if yb is None else min(yb, hh[0].y)
                    if yb is not None and q.y > yb - 0.03:
                        row[k] = Vector((q.x, yb - 0.03, q.z))
        wt = lambda p: w_skirt(p, 0.3, 0.5)  # noqa: E731
        pcs.append(Piece("shawl_" + side, "L3_Szal", "velvet", "shawl", wt, rows=rows, closed=False, fold=folds,
                         double={"thick": 0.03, "style": "lining_robe", "slot": "silk", "density": 0.45},
                         inside=Vector((sx * 0.3, 0.2, 0.6))))
        e = rows[0]
        fr = [[q + Vector((0, -0.01, -0.16)) for q in e], [q.copy() for q in e]]
        pcs.append(Piece("shawl_fringe_" + side, "L3_Szal", "thread", "fringe", wt, rows=fr, closed=False,
                         double={"thick": 0.012, "style": "fringe", "slot": "thread", "density": 0.5},
                         inside=e[2] + Vector((0, 0.3, -0.05))))
        for m, q in enumerate((e[0], e[-1])):
            pcs.append(tassel(q + Vector((0, -0.045 if v2() else 0.0, -0.03)), f"shawl_tassel_{side}_{m}", "L3_Szal",
                              wt, 0.22, 0.05))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 sash with coins and tassels


def sash(under):
    """A wide plum sash over the robe and the shawl at the waist (z 0.36-0.62), lower in front; a knot at the left
    hip with three bead cords and tassels; a row of coins hanging from its lower edge in front (two staggered
    heights, out of the arms' way)."""
    bvh = grid_bvh(under)
    C = 30
    tw = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731

    def zc(t):  # lower in front by 0.05
        return -0.05 * max(0.0, -math.sin(t))

    prof = [(0.34, 0.004), (0.36, 0.022), (0.60, 0.022), (0.62, 0.004)]
    rows = []
    for z0, off in prof:
        row = []
        for i in range(C):
            t = math.radians(90 + 360.0 * i / C)
            d = Vector((math.cos(t), math.sin(t), 0))
            z = z0 + zc(t)
            best = 0.0
            for dz in ((-0.08, -0.04, 0.0, 0.04, 0.08) if v2() else (-0.04, 0.0, 0.04)):
                for da in ((-6.0, 0.0, 6.0) if v2() else (0.0,)):  # v2: the chord must clear the shawl's edge
                    h = ray_out(bvh, Vector((0, 0, z + dz)), Matrix.Rotation(math.radians(da), 3, Z) @ d)
                    if h[0] is not None:
                        best = max(best, Vector((h[0].x, h[0].y, 0)).length / math.cos(math.radians(da)))
            r = (best or 0.75) + (0.027 if v2() else 0.012) + off
            p = d * r
            p.z = z
            p.x = math.copysign(min(abs(p.x), 0.79), p.x)
            row.append(p)
        rows.append(row)
    pcs = [Piece("sash", "L4_Pas", "velvet", "sash", tw, rows=rows, closed=True, inside=Vector((0, 0, 0.48)))]
    # the knot at the left front hip
    tk = -82.0 if v2() else -40.0  # v2: the knot left of the front split (at -40 the cords went through the shawl)
    o = Vector((math.cos(math.radians(tk)), math.sin(math.radians(tk)), 0))
    kp = rows[2][int(round((tk - 90) % 360 / 360 * C)) % C]
    Kc = Vector((kp.x, kp.y, 0.44)) + o * 0.04
    rows_k = G.lathe(Kc, o, [(0.06, -0.035), (0.10, 0.0), (0.105, 0.035), (0.08, 0.06), (0.035, 0.075)], 10,
                     squash=0.8)
    pcs.append(Piece("sash_knot", "L4_Pas", "velvet", "knot", "LowerTorso", rows=rows_k, closed=True,
                     caps=(Kc - o * 0.045, Kc + o * 0.08), uvmode="norm"))
    # three bead cords with tassels down the left thigh
    cords = ((4.0, -0.42, 0.02), (-6.0, -0.62, -0.02), (12.0, -0.30, 0.03))
    if v2():
        cords = ((-2.0, -0.42, 0.0), (-10.0, -0.62, -0.01), (5.0, -0.30, 0.005))
    for m, (dt, z_end, sway) in enumerate(cords):
        path = [Kc + o * 0.03 + Vector((0, 0, -0.06))]
        for z in (0.22, 0.0, z_end + 0.2, z_end):
            path.append(on_skirt(tk + dt, z, 0.06 + 0.01 * m) + Vector((sway * (0.44 - z), 0, 0)))
        path = path[::-1]
        wt = (lambda p: {"LowerTorso": 1 - 0.85 * ss(0.35, -0.2, p.z), "LeftUpperLeg": 0.85 * ss(0.35, -0.2, p.z)})
        pcs.append(Piece(f"sash_cord_{m}", "L4_Pas", "thread", "cord", wt,
                         rows=G.tube_rows(path, 0.018, 4, closed_path=False), closed=True, uvmode="norm",
                         caps=(path[0], path[-1]), share="cord"))
        pcs.append(tassel(path[0] + Vector((0, 0, -0.01)), f"sash_tassel_{m}", "L4_Pas", wt, 0.2, 0.055, 8))
        pcs[-1].style = "tassel_plum" if m == 1 else "tassel"
        pcs[-1].share = "tassel_plum" if m == 1 else "tassel"
    # coins hanging from the lower edge in front (t -148 .. -32), staggered heights, slight spin spread
    k = 0
    for i in range(C):
        t = 90 + 360.0 * i / C
        tt = ((t + 180) % 360) - 180
        if not (-148 <= tt <= -32) or abs(tt - tk) < 14:
            continue
        for half in ((0.0,) if v2() else (0.0, 0.5)):
            ta = math.radians(t + half * 360.0 / C)
            d = Vector((math.cos(ta), math.sin(ta), 0))
            zb = 0.34 + zc(ta)
            drop = 0.055 if half == 0.0 else 0.10
            h = ray_out(bvh, Vector((0, 0, zb - drop)), d)
            r0 = Vector((h[0].x, h[0].y, 0)).length if h[0] is not None else 0.75
            c = d * (max(r0, rows[0][i].to_2d().length - 0.01) + 0.03)
            c.z = zb - drop
            nrm = (d + Vector((0, 0, 0.15))).normalized()
            spin = ((k * 37) % 23) - 11
            wtc = w_fixed(w_skirt(c, 0.3, LOWER))
            pcs.append(coin(c, nrm, 0.046 if half == 0.0 else 0.04, f"sash_coin_{k}", "L4_Pas", wtc, spin=spin))
            k += 1
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 ornaments: coin necklaces, the eye pendant, bangles


def necklaces(under, n_rows):
    """Rows of coins on thin gold chains over the chest (each row from the collar at the neck down over the chest,
    sagging lower), the eye pendant from the lowest row's middle."""
    bvh = grid_bvh(under)
    specs = [(0.30, 1.88, 1.64, 8, 0.046), (0.37, 1.84, 1.45, 10, 0.051), (0.44, 1.78, 1.27, 12, 0.056)][:n_rows]
    if v2():  # fewer, a touch smaller coins: separate discs, not a lump
        specs = [(0.30, 1.88, 1.64, 7, 0.045), (0.37, 1.84, 1.45, 9, 0.049), (0.44, 1.78, 1.27, 11, 0.053)]
    if n_rows == 2:
        specs = [(0.32, 1.86, 1.56, 10, 0.05), (0.42, 1.80, 1.30, 12, 0.056)]
    pcs = []
    bottom = None
    for j, (x0, z_top, z_bot, n, cr) in enumerate(specs):
        pts, nrms = [], []
        for i in range(13):
            t = i / 12
            x = lerp(-x0, x0, t)
            z = z_top - (z_top - z_bot) * math.sin(math.pi * t) ** 1.3
            hit = bvh.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)), 6.0)
            if hit[0] is None:
                continue
            nn = hit[1].normalized()
            if nn.y > 0:
                nn = -nn
            pts.append(hit[0] + nn * 0.028)
            nrms.append(nn)
        # the chain: a thin tube along the points (links painted)
        pcs.append(Piece(f"chain_neck{j}", "L5_Ozdoby", "metal", "chainlinks", "UpperTorso",
                         rows=G.tube_rows(pts, 0.011, 3, closed_path=False), closed=True, uvmode="norm",
                         inside=sum(pts, Vector()) / len(pts)))
        m = len(pts)
        for k in range(n):
            f = 0.16 + 0.68 * k / (n - 1)
            q = f * (m - 1)
            a = int(q)
            b = min(m - 1, a + 1)
            p = pts[a].lerp(pts[b], q - a)
            nn = nrms[a].lerp(nrms[b], q - a).normalized()
            hang = (nn * 0.45 + Vector((0, -1, 0))).normalized()
            c = p + Vector((0, 0, -cr * 0.95)) + hang * 0.012
            spin = ((k * 41 + j * 13) % 21) - 10
            r = cr * (1.12 if k == n // 2 else 1.0)
            pcs.append(coin(c, hang, r, f"neck_coin_{j}_{k}", "L5_Ozdoby", "UpperTorso", spin=spin,
                            sides=6 if r3() else 8))
        bottom = pts[m // 2]
    # the eye pendant hanging from the lowest row's middle
    C = bottom + Vector((0, -0.03, -0.25))
    hit = bvh.ray_cast(Vector((0, -3.0, C.z)), Vector((0, 1, 0)), 6.0)
    if hit[0] is not None:
        C.y = min(C.y, hit[0].y - 0.06)
    nrm = Vector((0, -1, 0.1)).normalized()
    pcs += eye_ornament(C, nrm, 0.15, "pendant_eye", "L5_Ozdoby", "UpperTorso")
    pcs.append(Piece("chain_pendant", "L5_Ozdoby", "metal", "chainlinks", "UpperTorso",
                     rows=G.tube_rows([bottom, (bottom + C) / 2 + Vector((0, -0.02, 0.06)), C + Vector((0, 0, 0.1))],
                                      0.012, 3, closed_path=False), closed=True, uvmode="norm", inside=C))
    # three coins dangling under the eye
    for k, dx in enumerate((-0.11, 0.0, 0.11)):
        cc = C + Vector((dx, -0.005, -0.15 - (0.04 if k == 1 else 0.0)))
        if r3() and k == 1:  # v3: the warm accent: a big amber drop in the middle and an amber over the eye
            pcs.append(gem(cc + Vector((0, -0.01, -0.02)), nrm, 0.062, "pendant_amber", "L5_Ozdoby", "UpperTorso",
                           share="amber"))
            pcs[-1].style = "amber"
            pcs.append(gem(C + Vector((0, -0.03, 0.15)), nrm, 0.052, "pendant_amber_top", "L5_Ozdoby",
                           "UpperTorso", share="amber"))
            pcs[-1].style = "amber"
            continue
        pcs.append(coin(cc, nrm, 0.045, f"pendant_coin_{k}", "L5_Ozdoby", "UpperTorso", spin=(k - 1) * 8))
    return pcs


def bangles():
    """Three stacked bangles on each wrist (gold, turquoise enamel with gold dots, gold) over the beaded cuff, an
    amber stone on the outer one; a ring on each hand."""
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        for k, (z0, style, slot) in enumerate(((-0.035, "gold", "metal"), (0.012, "bangle_enamel", "enamel"),
                                               (0.058, "gold", "metal"))):
            a0 = 0.176 + 0.006 * k
            prof = [(z0, a0), (z0 + 0.021, a0 + 0.016), (z0 + 0.042, a0)]
            rows = [G.ring(Vector((sx * 0.96, -0.01, z)), a, a * 1.34, 2.2, 12) for z, a in prof]
            pcs.append(Piece(f"bangle_{side}_{k}", "L5_Ozdoby", slot, style, side + "LowerArm", rows=rows,
                             closed=True, inside=Vector((sx * 0.96, -0.01, z0 + 0.02)),
                             share=None if style != "gold" else "bangle_gold"))
        pcs.append(gem(Vector((sx * 1.165, -0.02, -0.014)), Vector((sx, 0, 0)), 0.032, "bangle_gem_" + side,
                       "L5_Ozdoby", side + "LowerArm"))
        pcs[-1].style = "crystal"
        z = -0.20 if sx > 0 else -0.26
        path = []
        for q in range(10):
            a = 2 * math.pi * q / 10
            px, py = G.se(a, 0.134, 0.222, 2.4)
            path.append(Vector((sx * 0.967 + px, -0.015 + py, z)))
        pcs.append(Piece("ring_" + side, "L5_Ozdoby", "metal", "gold_plain", side + "Hand",
                         rows=G.tube_rows(path, 0.016, 3), closed=True, uvmode="norm",
                         inside=Vector((sx * 0.967, -0.015, z)), share="rings"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5_Glowa: the veil cap, the diadem, the crest, coins (a rigid head accessory)

CAP_N = 3.2
HEAD_C = Vector((0, 0, 2.54))


def cap_a(z):
    """The cap's half size at height z (the head is a rounded 1.2 box, 1.936-3.139)."""
    return interp(z, [2.0, 2.92, 3.0, 3.09, 3.16, 3.205], [0.655, 0.655, 0.652, 0.62, 0.53, 0.36])


def head_cap(hb):
    """The crown dome (rigid, Head): a soft rounded cap over the crown from the diadem up (no flat sides: the veil
    that frames the face is the layered shoulder veil); it rises a little over the block head into a rounded peak."""
    prof = [(2.86, 0.700), (2.95, 0.705), (3.06, 0.695), (3.16, 0.645), (3.25, 0.535), (3.31, 0.36), (3.345, 0.18)]
    rows = [G.ring(Vector((0, 0.0, z)), a, a * 0.98, 3.0, 24) for z, a in prof]
    push_out_head(rows, hb, 0.03, HEAD_C)
    cents = [Vector((0, 0, z)) for z, _ in prof]
    rows, F = fold_rows(rows, cents, [0.0, 0.006, 0.012, 0.014, 0.01, 0.004, 0.0], 7, phase=0.4)
    pcs = [Piece("veil_cap", "L5_Glowa", "velour" if r3() else "silk", "veil_cap", "Head", rows=rows, closed=True, fold=F,
                 caps=(None, Vector((0, 0, 3.36))), inside=HEAD_C)]
    return pcs, rows


def diadem(hb, crest):
    """A gold band round the head over the cap's edge at the brow (z 2.90-3.0), the crest at the forehead, a fringe
    of coins under the band in front (above the eyes), three coins on chains at each temple, a gold disc at the back
    where the veils gather."""
    pcs = []
    prof = [(2.888, 0.725), (2.90, 0.748), (2.99, 0.748), (3.002, 0.725)]
    if v2():  # clear of the hood's top row everywhere
        prof = [(2.886, 0.738), (2.898, 0.764), (2.99, 0.764), (3.002, 0.738)]
    rows = [G.ring(Vector((0, 0, z)), a, a, CAP_N, 32) for z, a in prof]
    push_out_head(rows, hb, 0.03, HEAD_C)
    pcs.append(Piece("diadem_band", "L5_Glowa", "metal", "gold", "Head", rows=rows, closed=True, inside=HEAD_C))
    yf = min(q.y for q in rows[1]) - 0.005  # the band's front face
    if crest == "almond":
        # a tall pointed-arch (almond) plate standing on the band, the eye on it, two small side flames
        outl = []
        for k in range(15):
            a = math.pi * k / 14
            x = -0.25 * math.cos(a)
            z = 0.64 * math.sin(a) ** 1.6 * (1.0 if abs(math.cos(a)) < 0.999 else 0.0)
            outl.append((x * (1 - 0.15 * math.sin(a)), z))
        outl = [(x, z - 0.02) for x, z in outl] + [(0.0, -0.06)]
        rot = G.mat_look(Vector((0, -1, 0.12)))
        cc = Vector((0, yf - 0.02, 2.99))
        sc_x, sc_z, th = (1.5, 1.42, 0.085) if r3() else (1.0, 1.0, 0.04)
        outl = [(x * sc_x, z * sc_z) for x, z in outl]
        v, f = G.prism(outl, th, cc, rot)
        pcs.append(Piece("crest", "L5_Glowa", "metal", "gold_plain" if v2() else "gold", "Head", verts=v, faces=f,
                         inside=cc + Vector((0, 0, 0.18))))
        nf = Vector((0, -1, 0.12)).normalized()
        if r3():  # an inset turquoise enamel plate on the front face (depth, and the plate reads as a jewel)
            inner = [(x * 0.74, z * 0.80 + 0.07) for x, z in outl]
            v, f = G.prism(inner, 0.02, cc + nf * (th / 2 + 0.008), rot)
            pcs.append(Piece("crest_enamel", "L5_Glowa", "enamel", "enamel", "Head", verts=v, faces=f,
                             inside=cc + nf * (th / 2 + 0.008) + Vector((0, 0, 0.25)),
                             share="crest_enamel" if r4() else None))
            if r4():  # v4: the crest's back painted too (seen from the player's camera): the same enamel inset
                v, f = G.prism(inner, 0.02, cc - nf * (th / 2 + 0.008), rot)
                pcs.append(Piece("crest_enamel_back", "L5_Glowa", "enamel", "enamel", "Head", verts=v, faces=f,
                                 inside=cc - nf * (th / 2 + 0.008) + Vector((0, 0, 0.25)), share="crest_enamel"))
        if v2():  # two amber stones at the crest's foot (v3: twice as big, the warm accent)
            for sx in (1, -1):
                pcs.append(gem(cc + (Vector((sx * 0.24, -0.06, 0.09)) if r3() else
                                     Vector((sx * 0.15, -0.035, 0.05))), Vector((0, -1, 0.12)),
                               0.07 if r3() else 0.035, f"crest_gem_{sx}", "L5_Glowa", "Head",
                               share="amber" if r3() else "gems"))
                pcs[-1].style = "amber" if r3() else "crystal"
        if r3():
            pcs += eye_ornament(cc + nf * 0.05 + Vector((0, 0, 0.36)), nf, 0.16, "crest_eye", "L5_Glowa", "Head",
                                plate=False)
        else:
            pcs += eye_ornament(cc + Vector((0, -0.035, 0.22)), Vector((0, -1, 0.12)), 0.11, "crest_eye",
                                "L5_Glowa", "Head", plate=False)
        for sx in (1, -1):
            o2 = [(0.0, 0.0), (0.06, 0.06), (0.03, 0.22), (-0.02, 0.10), (-0.05, 0.05)]
            o2 = [(x * sx * (1.45 if r3() else 1.0), z * (1.45 if r3() else 1.0)) for x, z in o2]
            if sx < 0:
                o2 = o2[::-1]
            cs = Vector((sx * (0.42 if r3() else 0.30), yf + 0.01, 2.96))
            v, f = G.prism(o2, 0.03, cs, G.mat_look(Vector((sx * 0.35, -1, 0.1))))
            pcs.append(Piece(f"crest_side_{sx}", "L5_Glowa", "metal", "gold", "Head", verts=v, faces=f,
                             inside=cs + Vector((0, 0, 0.08))))
    else:
        # v1b: a fan of five coin plates on short stems round the forehead
        for k, (ang, r, h) in enumerate(((-44, 0.075, 0.13), (-22, 0.09, 0.2), (0, 0.11, 0.28), (22, 0.09, 0.2),
                                         (44, 0.075, 0.13))):
            t = math.radians(-90 + ang)
            d = Vector((math.cos(t), math.sin(t), 0))
            base = d * 0.70
            base.z = 2.99
            c = base + Vector((0, 0, h)) + d * 0.02
            nrm = (d + Vector((0, 0, 0.15))).normalized()
            pcs.append(coin(c, nrm, r, f"crest_coin_{k}", "L5_Glowa", "Head", sides=8))
            sp = [base + Vector((0, 0, -0.01)), c - Vector((0, 0, r * 0.8))]
            pcs.append(Piece(f"crest_stem_{k}", "L5_Glowa", "metal", "gold_plain", "Head",
                             rows=G.tube_rows(sp, 0.014, 4, closed_path=False), closed=True, uvmode="norm",
                             inside=(sp[0] + sp[1]) / 2))
        pcs += eye_ornament(Vector((0, yf - 0.03, 2.945)), Vector((0, -1, 0.0)), 0.075, "crest_eye", "L5_Glowa",
                            "Head", plate=True)
    # the forehead fringe: small coins under the band, longer in the middle (rozrzut), none over the eye ornament
    for k, xx in enumerate((-0.44, -0.31, -0.18, 0.18, 0.31, 0.44)):
        drop = 0.045 + 0.02 * (1 - abs(xx) / 0.5) + 0.008 * ((k * 5) % 3)
        c = Vector((xx, -0.645, 2.888 - drop))
        nrm = Vector((xx * 0.3, -1, 0.05)).normalized()
        pcs.append(coin(c, nrm, 0.04, f"brow_coin_{k}", "L5_Glowa", "Head", spin=((k * 29) % 17) - 8,
                        sides=6 if r3() else 8))
    # temple pendants: a short chain and three coins at each side of the head (v3: long coin chains to the
    # shoulders instead, in L6 with the hood)
    for sx in (() if r3() else (1, -1)):
        top = Vector((sx * 0.668, -0.34, 2.89))
        pcs.append(Piece(f"chain_temple_{sx}", "L5_Glowa", "metal", "chainlinks", "Head",
                         rows=G.tube_rows([top, top + Vector((sx * 0.006, 0, -0.12)), top + Vector((sx * 0.01, 0, -0.22))],
                                          0.010, 3, closed_path=False), closed=True, uvmode="norm", inside=top))
        for k, dz in enumerate((-0.13, -0.27)):
            c = top + Vector((sx * 0.01, -0.02, dz))
            pcs.append(coin(c, Vector((sx * 0.3, -1, 0)), 0.05 - 0.005 * k, f"temple_coin_{sx}_{k}", "L5_Glowa",
                            "Head", up=Z, spin=(k - 1) * 9 * sx, sides=8))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 veils (layered: Head at the top, UpperTorso, bone "Cape" below the shoulder blades)

CAPE_HINGE = Vector((0.0, 0.62, 1.32))


def veil_w_long(p):
    """The long veils: Head above the jaw, the chest down to the shoulder blades, then bone "Cape"."""
    h = ss(1.86, 2.08, p.z)
    c = ss(1.30, 0.90, p.z)
    w = {}
    if h > 0:
        w["Head"] = h
    rest = 1 - h
    if rest > 0:
        if rest * (1 - c) > 0:
            w["UpperTorso"] = rest * (1 - c)
        if rest * c > 0:
            if r4():  # v4: three segments (Cape, Cape2, Cape3) bend the veils down their length
                c2, c3 = ss(0.70, 0.25, p.z), ss(-0.10, -0.55, p.z)
                for bn, v in (("Cape", 1 - c2), ("Cape2", c2 * (1 - c3)), ("Cape3", c2 * c3)):
                    if v > 0:
                        w[bn] = w.get(bn, 0.0) + rest * c * v
            else:
                w["Cape"] = rest * c
    if VEIL_FOLLOW and r4() and p.z < 0.3:  # v4: below the hips the veils lie on the robe's back and go with it over the run's
        # kicking leg (the robe's own skirt weights), the bone chain's bend on top
        m = 0.75 * ss(0.3, -0.7, p.z)
        sk = w_skirt(p, 0.3, LOWER)
        w = {b_: v * (1 - m) for b_, v in w.items()}
        for b_, v in sk.items():
            w[b_] = w.get(b_, 0.0) + v * m
    return w


def long_veil(k, under, col_style, z_bot, x_bot, top_z, off, hb):
    """A long veil from the back of the head (under the shoulder veil) down the back to z_bot, hem pointed in the
    middle; columns from one side of the head round the back to the other."""
    bvh = grid_bvh(under)
    R, C = 9, 11
    theta = 62.0
    rows = []
    zs = [lerp(top_z, z_bot, (j / (R - 1)) ** 1.15) for j in range(R)]
    prev = None
    for j, z0 in enumerate(zs):
        row = []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            z = z0 - (0.16 * (1 - u * u) if j == R - 1 else 0.16 * (1 - u * u) * (j / (R - 1)) ** 3)
            # on the head: an arc round the back
            t = math.radians(90 - theta * u)
            a = 0.62 + off + 0.06 * ss(2.4, 2.0, z)
            hx, hy = G.se(t, a, a, CAP_N)
            ph = Vector((hx, hy, z))
            # below: a sheet hanging behind the back
            w = interp(z, [0.0, 0.6, 1.2, 1.55, 1.86, 2.1], [x_bot, x_bot - 0.02, x_bot - 0.06, 0.60, 0.50, 0.52])
            x = w * math.sin(u * math.pi / 2)
            hh = bvh.ray_cast(Vector((x, 3.0, z)), Vector((0, -1, 0)), 6.0)
            ys = hh[0].y if hh[0] is not None else 0.45
            y = ys + 0.08 + 0.02 * k + 0.07 * (1 - u * u) * ss(1.7, 0.4, z)
            pb = Vector((x, y, z))
            m = ss(2.05, 1.72, z)
            p = ph.lerp(pb, m)
            if prev is not None:
                p.y = max(p.y, prev[i].y - 0.32 * (prev[i].z - p.z))
            row.append(p)
        prev = row
        rows.append(row)
    rows = rows[::-1]  # hem first
    push_out_head(rows, hb, off + 0.04, HEAD_C)
    cents = [Vector((0, -1.2, sum(q.z for q in r) / len(r))) for r in rows]
    amps = [0.05 * ss(1.8, 0.2, c.z) for c in cents]
    rows, F = fold_rows(rows, cents, amps, 7, phase=0.6 + k, edge_fade=0.15, closed=False)
    clear_back(rows, bvh, 0.045 + 0.02 * k, z_max=1.9)
    lst = "veil_lining" if col_style == "veil_in" else "veil_mid_lining"
    pcs = [Piece(f"veil_long_{k}", "L6_Welony", "silk", col_style, veil_w_long, rows=rows, closed=False, fold=F,
                 double={"thick": 0.014, "style": lst, "slot": "silk", "density": 0.35},
                 inside=Vector((0, -0.5, 1.2)))]
    # a tassel at the point and a bead fringe along the hem
    hem = rows[0]
    tip = hem[C // 2]
    pcs.append(tassel(tip + Vector((0, 0.0, -0.01)), f"veil_tassel_{k}", "L6_Welony", w_fixed(veil_w_long(tip)),
                      0.2, 0.05, 8))
    fr = [[q + Vector((0, 0.005, -0.1)) for q in hem], [q.copy() for q in hem]]
    pcs.append(Piece(f"veil_fringe_{k}", "L6_Welony", "thread", "fringe", veil_w_long, rows=fr, closed=False,
                     double={"thick": 0.01, "style": "fringe", "slot": "thread", "density": 0.5},
                     inside=tip + Vector((0, -0.3, 0.05))))
    return pcs, rows


# v3: three overlapping veils of different lengths from the hood's seam under the diadem down the back, each
# widening downwards (0.5 at the nape, 1.0-1.1 at its hem) and ending in a fringe of big coins; the shortest on top
# (ivory, the one big eye), then ochre, then plum (the longest). They hug the hood and the back (no plank from the side).
BACK_VEILS = (  # (style, lining, hem z, width at the top, width at the hem, coins, x shift at the hem)
    ("veil_plum", "veil_out_in", -1.02, 0.46, 1.14, 7, -0.04),
    ("veil_mid", "veil_mid_lining", -0.05, 0.42, 1.06, 6, 0.045),
    ("veil_in", "veil_lining", 0.86, 0.38, 0.96, 5, 0.0),
)


VEIL_FOLLOW = bool(os.environ.get("WY_FOLLOW"))
VEIL_GAP = {}
VEIL_SV = {}  # v4: back veil k -> the sv on it where the veil over it ends (its painter's step shadow starts)
VEIL_STEP = 0.20  # v4: each lower back veil this much wider than the one over it


def veil_width(z):
    """v4: the top (ivory) back veil's width at height z; the lower ones add VEIL_STEP each."""
    return interp(z, [-1.3, 0.0, 0.8, 1.5, 2.0, 2.5, 2.95], [1.00, 0.95, 0.88, 0.76, 0.56, 0.44, 0.40])


def back_veils(under, hb):
    pcs = []
    grids = []
    R = 10
    z_top = 2.93
    for k, (style, lining, z_bot, w_top, w_bot, n_coins, shift) in enumerate(BACK_VEILS):
        bvh = grid_bvh(under + grids)
        clear = 0.022 if k == 0 else 0.016
        C = 7 if k == 2 else 9
        point = (0.20, 0.13, 0.16)[k]
        rows = []
        prev = None
        if r4():  # v4: shared width profile + 0.18 per layer below: the sides read as steps from the camera
            clear = 0.016 if k == 0 else 0.012
            shift = 0.0
        for j in range(R):
            f = j / (R - 1)
            z0 = lerp(z_top - 0.01 * k, z_bot, f ** 1.08)
            fw = (z_top - z0) / (z_top - z_bot)
            w = lerp(w_top, w_bot, fw ** 1.25) / 2
            if r4():
                w = (veil_width(z0) + VEIL_STEP * (2 - k) * ss(2.88, 2.35, z0)) / 2
            row = []
            for i in range(C):
                u = 2 * i / (C - 1) - 1
                z = z0 - point * (1 - abs(u) ** 1.4) * f ** 3  # a point at the hem (each veil its own)
                x = w * u + shift * fw ** 2
                hh = bvh.ray_cast(Vector((x, 3.0, z)), Vector((0, -1, 0)), 6.0)
                ys = hh[0].y if hh[0] is not None else 0.5
                for dz in (-0.07, 0.07):  # the sparse rows: the surface just above and below too
                    h2 = bvh.ray_cast(Vector((x, 3.0, z + dz)), Vector((0, -1, 0)), 6.0)
                    if h2[0] is not None:
                        ys = max(ys, h2[0].y)
                y = ys + clear + 0.022 * (1 - u * u) * ss(2.5, 1.5, z)
                if prev is not None:  # it hangs: it bridges a step in (the hood's hem) instead of dropping into it
                    # (v4: below the hood's hem it falls in to the back fast: no plank from the side)
                    slope = 0.55 if not r4() else (0.55 if z > 1.15 else 1.8)
                    y = max(y, prev[i].y - slope * (prev[i].z - z))
                row.append(Vector((x, y, z)))
            prev = row
            rows.append(row)
        rows = rows[::-1]  # hem first
        push_out_head(rows, hb, 0.10, HEAD_C)
        cents = [Vector((0, -1.2, sum(q.z for q in r) / len(r))) for r in rows]
        amps = [0.05 * ss(2.4, 0.6, c.z) + 0.012 * ss(2.7, 2.9, c.z) for c in cents]
        if r4():
            amps = [a * 0.6 for a in amps]
        rows, F = fold_rows(rows, cents, amps, (6, 5, 4)[k], phase=0.7 + 1.3 * k, edge_fade=0.1, closed=False)
        if r4():  # the folds' inward dips out of the layer below again
            clear_back(rows, bvh, clear * 0.7, dzs=(-0.07, 0.0, 0.07))
            if k == 0:  # the side gap to the robe under the shoulder blades (critic: at most 0.08)
                bv0 = grid_bvh(under)
                gaps = []
                for row in rows:
                    for q in row:
                        if -1.0 < q.z < 1.0:
                            hh = bv0.ray_cast(Vector((q.x, 3.0, q.z)), Vector((0, -1, 0)), 6.0)
                            if hh[0] is not None:
                                gaps.append(q.y - hh[0].y)
                VEIL_GAP[0] = (round(max(gaps), 3), round(sum(gaps) / len(gaps), 3)) if gaps else None
                print("  back veil 0: gap to the robe z -1..1 (max, mean)", VEIL_GAP[0])
        pc = Piece(f"veil_back_{k}", "L6_Welony", "silk", style, veil_w_long, rows=rows, closed=False, fold=F,
                   double={"thick": 0.012, "style": lining, "slot": "silk", "density": 0.35},
                   inside=Vector((0, -0.5, 1.2)))
        pcs.append(pc)
        grids.append(pc)
        if r4() and k > 0:  # where veil k ends on the veil under it (by the middle column, the painter's sv)
            lo = grids[k - 1]
            mid = [r_[len(r_) // 2] for r_ in lo.rows]
            z_e = z_bot  # this veil's edge hem (the point only dips the middle)
            for j in range(len(mid) - 1):
                if mid[j].z <= z_e <= mid[j + 1].z:
                    t = (z_e - mid[j].z) / max(1e-6, mid[j + 1].z - mid[j].z)
                    VEIL_SV[k - 1] = lerp(lo.row_v[j], lo.row_v[j + 1], t) * lo.H
                    break
        # the coin fringe along the hem: big coins, alternating drops, facing back
        hem = rows[0]
        for m in range(n_coins):
            t = (m + 0.5) / n_coins * (C - 1)
            a = int(t)
            b = min(C - 1, a + 1)
            q = hem[a].lerp(hem[b], t - a)
            r = 0.064 if m not in (0, n_coins - 1) else 0.056
            drop = 0.045 if m % 2 else 0.0
            if r4():  # v4: 0.18 coins (from 0.12), a brighter gold of their own
                r, drop = (0.09 if m not in (0, n_coins - 1) else 0.08), (0.05 if m % 2 else 0.0)
            c = q + Vector((0, 0.014, -r - 0.012 - drop))
            nrm = Vector((0.12 * (t / (C - 1) * 2 - 1), 1.0, 0.18)).normalized()
            pcs.append(coin(c, nrm, r, f"veil_back_coin_{k}_{m}", "L6_Welony", w_fixed(veil_w_long(q)),
                            spin=((m * 37 + k * 11) % 23) - 11, sides=6))
            if r4():
                pcs[-1].style = "coin_bright"
                pcs[-1].share = "coins_bright"
    return pcs, grids


def clear_back(rows, bvh, clear, z_max=9.0, z_min=-9.0, dzs=(0.0,)):
    """Every point of a sheet behind the figure at least `clear` behind the outermost back surface of bvh (a ray
    from behind at the point's x, z)."""
    n = 0
    for row in rows:
        for k, p in enumerate(row):
            if not (z_min <= p.z <= z_max):
                continue
            ys = None
            for dz in dzs:  # v2: the surface just above and below too (the rows are far apart)
                hh = bvh.ray_cast(Vector((p.x, 3.0, p.z + dz)), Vector((0, -1, 0)), 6.0)
                if hh[0] is not None:
                    ys = hh[0].y if ys is None else max(ys, hh[0].y)
            if ys is not None and p.y < ys + clear:
                row[k] = Vector((p.x, ys + clear, p.z))
                n += 1
    return n


def top_veil(under, col_style, z_bot, w_bot, name="veil_top"):
    """The outermost veil: pinned at the crown, over the back of the dome and the hood, then hanging down the back
    to z_bot (a pointed hem with a tassel and a bead fringe): from behind a long pale panel over the dark hood."""
    bvh = grid_bvh(under)
    R, C = 11, 11
    rows = []
    prev = None
    for j in range(R):
        f = j / (R - 1)
        z0 = lerp(3.30, z_bot, f ** 1.1)
        row = []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            z = z0 - 0.18 * (1 - u * u) * f ** 3
            w = interp(z, [0.0, 1.0, 1.9, 2.5, 3.0, 3.30], [w_bot, w_bot - 0.03, 0.34 if v2() else 0.36, 0.44, 0.40,
                                                            0.28])
            x = w * math.sin(u * math.pi / 2)
            hh = bvh.ray_cast(Vector((x, 3.0, z)), Vector((0, -1, 0)), 6.0)
            ys = hh[0].y if hh[0] is not None else 0.5
            y = ys + 0.035 + 0.05 * (1 - u * u) * ss(1.9, 0.6, z)
            if prev is not None:  # it hangs: never pulled in faster than the drape
                y = max(y, prev[i].y - 0.30 * (prev[i].z - z))
            row.append(Vector((x, y, z)))
        prev = row
        rows.append(row)
    rows = rows[::-1]
    cents = [Vector((0, -1.2, sum(q.z for q in r) / len(r))) for r in rows]
    amps = [0.04 * ss(1.9, 0.3, c.z) for c in cents]
    rows, F = fold_rows(rows, cents, amps, 6, phase=1.3, edge_fade=0.18, closed=False)
    clear_back(rows, bvh, 0.03, dzs=(-0.12, -0.06, 0.0, 0.06, 0.12) if v2() else (0.0,))
    pcs = [Piece(name, "L6_Welony", "silk", col_style, veil_w_long, rows=rows, closed=False, fold=F,
                 double={"thick": 0.014, "style": "veil_lining" if col_style == "veil_in" else "veil_mid_lining",
                         "slot": "silk", "density": 0.35},
                 inside=Vector((0, -0.5, 1.2)))]
    hem = rows[0]
    tip = hem[C // 2]
    pcs.append(tassel(tip + Vector((0, 0.06 if v2() else 0.0, -0.01)), name + "_tassel", "L6_Welony",
                      w_fixed(veil_w_long(tip)),
                      0.22, 0.055, 8))
    fr = [[q + Vector((0, 0.005, -0.11)) for q in hem], [q.copy() for q in hem]]
    pcs.append(Piece(name + "_fringe", "L6_Welony", "thread", "fringe", veil_w_long, rows=fr, closed=False,
                     double={"thick": 0.01, "style": "fringe", "slot": "thread", "density": 0.5},
                     inside=tip + Vector((0, -0.3, 0.05))))
    # a gold clasp with a stone where it is pinned at the crown
    top = rows[-1][C // 2]
    cc = top + Vector((0, 0.02, -0.06))
    nrm = Vector((0, 1, 0.9)).normalized()
    v, f_ = G.prism(G.star_outline(8, 0.09, 0.05), 0.03, cc, G.mat_look(nrm, Vector((0, -1, 1))))
    pcs.append(Piece(name + "_clasp", "L6_Welony", "metal", "gold", "Head", verts=v, faces=f_, inside=cc))
    pcs.append(gem(cc + nrm * 0.02, nrm, 0.04, name + "_stone", "L6_Welony", "Head"))
    pcs[-1].style = "crystal"
    return pcs


def shoulder_veil(under, under_shoulders, hb, hem):
    """The shoulder veil: from the diadem round the back of the head, down the head's sides and over the shoulders
    like a short cape (open in front at the chest), its hem dipping at the back; gold coin fringe along the back of
    the hem. Head above the jaw, then like a mozzetta (the sides over the arms partly with the upper arm)."""
    hem_back, hem_side = hem
    bvh = grid_bvh(under)
    bvs = grid_bvh(under_shoulders)
    C = 25
    # the head part: from under the diadem round the back and the sides to the cheeks (the face open), falling
    # loose and flaring a little (cloth, not a box): radius 0.715 under the band to 0.88 at the jaw
    zs_top = [2.93, 2.62, 2.28, 1.98]
    spans = (112.0, 114.5, 119.0, 126.0) if r3() else (116.0,) * 4  # v3: the face opening rounds into the cape
    rows = []
    for j, ztop in enumerate(zs_top):
        row = []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            t = math.radians(90 - spans[j] * u)
            a = interp(ztop, [1.98, 2.28, 2.62, 2.93], [0.90, 0.86, 0.80, 0.718])
            if r3():  # the shell at the temples 0.05 closer to the head (no helmet), the back keeps its fall
                side = abs(math.cos(t)) ** 2
                a -= interp(ztop, [1.98, 2.28, 2.62, 2.93], [0.01, 0.045, 0.05, 0.0]) * side
            n = interp(ztop, [1.98, 2.93], [2.4, 3.0])
            x, y = G.se(t, a, a * 0.98, n)
            row.append(Vector((x, y + 0.02 * (1 - math.cos(t)) * 0, ztop)))
        rows.append(row)
    # the shoulder part: rows from the neck to the hem, around the robe + shawl + sleeves
    zs = [1.76, 1.64, 1.50, 1.36, 1.22, 1.08]
    for j, z in enumerate(zs):
        f = (j + 1) / len(zs)
        row = []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            t = math.radians(90 - (lerp(133.0, 161.0, f ** 0.8) if r3() else lerp(130.0, 160.0, f)) * u)
            back = max(0.0, math.sin(t))
            zz = z
            if j == len(zs) - 1:
                zz = lerp(hem_side, hem_back, back ** 1.3) - 0.03 * math.sin(11.3 * i)
            elif f > 0.5:
                zz = z - (1.08 - lerp(hem_side, hem_back, back ** 1.3)) * ((f - 0.5) / 0.5) ** 1.5 * 0.9
            d = Vector((math.cos(t), math.sin(t), 0))
            best = 0.0
            for dz in (-0.05, 0.0, 0.05):
                hh = ray_out(bvs if zz > 1.18 else bvh, Vector((0, 0.02, zz + dz)), d)
                if hh[0] is not None:
                    best = max(best, (Vector((hh[0].x, hh[0].y - 0.02, 0))).length)
            r = (best or 0.8) + 0.045 + 0.10 * f ** 1.3
            p = Vector((0, 0.02, zz)) + d * r
            row.append(p)
        rows.append(row)
    # radius never shrinks going down (a cape falls, it does not hug), and smooth columns
    for j in range(len(zs_top), len(rows)):
        for i in range(C):
            pa, p = rows[j - 1][i], rows[j][i]
            ra = Vector((pa.x, pa.y - 0.02, 0)).length
            rp = Vector((p.x, p.y - 0.02, 0)).length
            if rp < ra - 0.02 and (pa.y > 0.1 or rows[j][i].z < 1.4):
                d = Vector((p.x, p.y - 0.02, 0)).normalized()
                rows[j][i] = Vector((0, 0.02, p.z)) + d * (ra - 0.02)
    rows = rows[::-1]  # hem first
    cents = [Vector((0, 0.02, sum(q.z for q in r) / len(r))) for r in rows]
    amps = [0.035, 0.03, 0.022, 0.014, 0.008, 0.004, 0.012, 0.022, 0.016, 0.0]
    if r3():  # deeper folds on the head's sides and the cape
        amps = [0.040, 0.034, 0.026, 0.016, 0.008, 0.004, 0.012, 0.022, 0.016, 0.0]
    rows, F = fold_rows(rows, cents, amps, 15 if r3() else 13, phase=0.2, edge_fade=0.06, closed=False)
    push_out_head(rows, hb, 0.075 if r3() else 0.10, HEAD_C)
    push_out_bvh(rows, bvs, 0.065 if v2() else 0.035, lambda z: Vector((0, 0.02, z)), z_max=1.95,
                 spread=(-8.0, 0.0, 8.0) if v2() else (0.0,))
    if v2():  # the pushed points smoothed into their row (radius only grows): no creases where the lining showed
        for row in rows:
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

    def wt(p):
        hd = ss(1.96, 2.20, p.z)
        base = K.w_shoulders(0.7, z0=1.72, z1=1.30, x0=0.62, x1=1.05)(p)
        out = {b: v * (1 - hd) for b, v in base.items()}
        if hd > 0:
            out["Head"] = hd
        return out
    pcs = [Piece("veil_shoulder", "L6_Welony", "velour" if r3() else "silk", "veil_out", wt, rows=rows,
                 closed=False, fold=F,
                 double={"thick": 0.011 if r3() else 0.015 if v2() else 0.022, "style": "veil_out_in", "slot": "velour" if r3() else "silk", "density": 0.4},
                 inside=Vector((0, 0.0, 1.9)))]
    # gold coin fringe on the hem behind the arms (the back), every other column, staggered drops
    hem_row = rows[0]
    k = 0
    for i in range(1, C - 1):
        t = math.radians(90 - 160.0 * (2 * i / (C - 1) - 1))
        if math.sin(t) < 0.40 or i % 2:
            continue
        q = hem_row[i]
        if v2() and abs(q.x) < (0.52 if r3() else 0.45):  # under the long top veil: no coin there (it pierced the veil)
            continue
        d = Vector((q.x, q.y - 0.02, 0)).normalized()
        c = q + Vector((0, 0, -0.06 - (0.035 if (i // 2) % 2 else 0.0))) + d * 0.02
        pcs.append(coin(c, (d + Vector((0, 0, 0.1))).normalized(), 0.058, f"veil_coin_{k}", "L6_Welony",
                        w_fixed(wt(q)), spin=((i * 31) % 19) - 9, sides=6 if r3() else 8))
        k += 1
    if r3():
        pcs += hood_side_coins(rows, wt)
        pcs += temple_chains(pcs[0], wt)
    return pcs, rows


def hood_side_coins(rows, wt):
    """v3: big coins on the hood's hem over the shoulders, hanging ~0.15 out past the shoulder line (the silhouette
    breaks at the shoulders from behind and from the front)."""
    pcs = []
    hem_row = rows[0]
    C = len(hem_row)
    k = 0
    for i in range(C):
        q = hem_row[i]
        d = Vector((q.x, q.y - 0.02, 0)).normalized()
        if abs(d.x) < 0.80 or d.y < -0.55:
            continue
        c = q + d * 0.075 + Vector((0, 0, -0.07 - 0.03 * (i % 2)))
        nrm = (d + Vector((0, 0.35 * (1 if i % 2 else -1), 0.12))).normalized()
        pcs.append(coin(c, nrm, 0.062, f"hood_coin_{k}", "L6_Welony", w_fixed(wt(q)), spin=((i * 23) % 17) - 8))
        if r4():  # v4: a gold cord from the hood's edge (just under it) to an eyelet at the coin's top
            sp = [q - d * 0.012 + Vector((0, 0, 0.012)), q + d * 0.05 + Vector((0, 0, -0.02)),
                  c + Vector((0, 0, 0.062 * 0.92))]
            pcs.append(Piece(f"hood_coin_cord_{k}", "L6_Welony", "metal", "chainlinks", w_fixed(wt(q)),
                             rows=G.tube_rows(sp, 0.011, 3, closed_path=False), closed=True, uvmode="norm",
                             inside=sp[1], share="cords"))
            ey = c + Vector((0, 0, 0.062 * 0.92))
            rows_e = G.lathe(ey - nrm * 0.008, nrm, [(0.018, 0.0), (0.018, 0.016)], 5)
            pcs.append(Piece(f"hood_coin_eye_{k}", "L6_Welony", "metal", "gold_plain", w_fixed(wt(q)), rows=rows_e,
                             closed=True, uvmode="norm", inside=ey, share="eyelets"))
        k += 1
    return pcs


def temple_chains(hood, wt):
    """v3: a chain of coins at each side of the hood from the diadem at the temple out and down to the shoulder,
    standing 0.17 out of the hood's outline (the head's silhouette breaks at the sides, read from the player's camera)."""
    bvh = grid_bvh([hood])
    pcs = []
    for sx in (1, -1):
        pts = []
        prof = ((2.90, -0.30, 0.02), (2.66, -0.22, 0.13), (2.40, -0.16, 0.18), (2.12, -0.10, 0.19),
                (1.90, -0.05, 0.13), (1.74, -0.01, 0.035))
        if r4():  # v4: ~0.3 out of the hood (from behind: two gold strokes beside the head), slightly back
            prof = ((2.90, -0.26, 0.03), (2.68, -0.16, 0.20), (2.42, -0.08, 0.30), (2.14, -0.02, 0.30),
                    (1.92, 0.02, 0.20), (1.74, 0.04, 0.05))
        for z, y, out in prof:
            h = ray_out(bvh, Vector((0, y, z)), Vector((sx, 0, 0)))
            x = (abs(h[0].x) if h[0] is not None else 0.8) + out
            pts.append(Vector((sx * x, y, z)))
        pts[0].x = sx * max(abs(pts[0].x), 0.79)
        pcs.append(Piece(f"chain_temple_{sx}", "L6_Welony", "metal", "chainlinks", wt,
                         rows=G.tube_rows(pts, 0.034 if r4() else 0.026, 3, closed_path=False), closed=True,
                         uvmode="norm", inside=pts[2]))
        for m, t in enumerate((0.75, 1.55, 2.35, 3.15, 3.95)):
            a = int(t)
            q = pts[a].lerp(pts[a + 1], t - a)
            r = 0.072 + 0.004 * m
            c = q + Vector((0, 0, -r - 0.012))
            ang = math.radians(42 if m % 2 else -25)
            nrm = Vector((sx * math.cos(ang), math.sin(ang), 0.05)).normalized()
            pcs.append(coin(c, nrm, r, f"temple_coin_{sx}_{m}", "L6_Welony", w_fixed(wt(q)),
                            spin=((m * 29) % 15) - 7))
    return pcs



# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(variant, body):
    c = cfg()
    hb = head_bvh(body)
    pcs = []
    pcs += alb()
    rb = robe()
    for p in rb:  # the sleeves' armpit out of the UpperTorso in every pose (Kaplan v4)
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
    sh = shawl(robe_grids + collar)
    pcs += sh
    sh_grids = [p for p in sh if p.kind == "grid" and p.name.startswith("shawl_") and "fringe" not in p.name]
    sa = sash(robe_grids + sh_grids)
    pcs += sa
    sash_grids = [sa[0]]
    pcs += shoes()
    pcs += bangles()
    torso_grids = [p for p in rb if p.name == "robe_torso"] + [al["tunic_torso"]] + collar
    # the veils: the long ones first (under), then the shoulder veil over them
    longs = []
    long_grids = []
    for k, (col, z_bot, x_bot, style) in enumerate(() if r3() else c["long_veils"]):
        st_name = style
        pl, rows_ = long_veil(k, robe_grids + collar + sh_grids + sash_grids, st_name, z_bot, x_bot, 2.40 - 0.03 * k, 0.04 + 0.03 * k, hb)
        longs += pl
        long_grids.append(pl[0])
    pcs += longs
    sleeves = [p for p in rb if p.name.startswith("sleeve_")]
    under_sh = torso_grids + sh_grids + long_grids
    sv, sv_rows = shoulder_veil(under_sh, under_sh + sleeves, hb, c["shoulder_hem"])
    pcs += sv
    cap, cap_rows = head_cap(hb)
    pcs += cap
    dd = diadem(hb, c["crest"])
    pcs += dd
    st_, zb_, wb_ = c["top_veil"]
    band = [p for p in dd if p.name == "diadem_band"]
    if r3():
        bv, _ = back_veils([sv[0], cap[0]] + band + under_sh + robe_grids + sash_grids, hb)
        pcs += bv
    else:
        pcs += top_veil([sv[0], cap[0]] + band + under_sh + robe_grids + sash_grids, st_, zb_, wb_)
    pcs += necklaces(torso_grids + sh_grids + [sv[0]], c["necklaces"])
    return pcs


TITLES = {
    "v4": "Wyrocznia v4 - welony schodkami z monetami, lancuchy u skroni, chlodniejszy turkus i sliwka, mniej galonu",
    "v3": "Wyrocznia v3 - turkus i sliwka: trzy welony z monetami na plecach, lancuchy monet u skroni, oko",
    "v1a": "Wyrocznia v1a - turkus, sliwkowe welony z glowy na barki, dwa dlugie welony, 3 rzedy monet, oko",
    "v1b": "Wyrocznia v1b - ochra, turkusowy welon na barki, jeden dlugi welon, 2 rzedy monet, korona z monet",
    "v2": "Wyrocznia v2 - turkus i sliwka: welony warstwami, naszyjniki z monet, oko (poprawki po v1a)",
}

LAYER_NAMES = {"L1_Spodnia": "szata spodnia (len)", "L2_Szata": "szata wierzchnia (welna, podszewka jedwab)",
               "L3_Szal": "szal w pasy (tkany, fredzle z koralikow)",
               "L4_Pas": "pas-szarfa z wezlem, sznury z chwostami, monety",
               "L5_Ozdoby": "naszyjniki z monet, wisior-oko, bransolety, pierscienie (zloto, emalia)",
               "L5_Glowa": "ozdoba glowy (sztywna): czepiec-welon, diadem z okiem, monety na czole i skroniach",
               "L6_Welony": "welony: na barki (z monetami) + dlugie na plecy (kosc Cape)",
               "L7_Sandaly": "sandaly z rzemieniami (skora, mosiadz)"}


def build_variant(variant, templates, out, render=True, fast=False, check=True, quick=False):
    global VARIANT
    VARIANT = variant
    set_palette(variant)
    lclib.clear()
    # v4: the back veils bend in three segments, 20 deg in all in the run (v3: one bone, 30 deg)
    K.CAPE_CHAIN[:] = [("Cape", (0.0, 0.62, 1.32), "UpperTorso", {"walk": 7.0, "run": 10.0}),
                       ("Cape2", (0.0, 0.56, 0.72), "Cape", {"walk": 5.0, "run": 6.0}),
                       ("Cape3", (0.0, 0.64, -0.08), "Cape2", {"walk": 4.0, "run": 4.0})] if r4() else []
    body = cialo_b.build(templates)
    K.add_cape_bone(body, CAPE_HINGE)
    pcs = outfit(variant, body)
    if os.environ.get("WY_HIDE"):
        pcs = [p for p in pcs if not p.name.startswith(tuple(os.environ["WY_HIDE"].split(",")))]
    sty = styles(variant)
    K.CFG.update({"bg": ALB, "glow": [], "close_tgt": Vector((0, -0.2, 2.05)), "close_dist": 7.4, "shadow_prefixes": ("chain_", "neck_coin", "pendant"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Szata", "L3_Szal"),
                  "title_roblox": f"Wyrocznia {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine")
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    mx = albedo.max(axis=2, keepdims=True)
    albedo = albedo * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"wy_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"wy_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"wy_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"wy_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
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
    if os.environ.get("WY_TRIS"):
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
        for ln, nm, n in sorted(per, key=lambda t: -t[2])[:70]:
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
    if os.environ.get("WY_AO"):
        Image.fromarray((np.clip(ao, 0, 1) * 255).astype(np.uint8), "L").save(os.path.join(out, "_ao.png"))
        Image.fromarray((np.clip(albedo, 0, 1) * 255).astype(np.uint8), "RGB").save(os.path.join(out, "_albedo.png"))
    if r4():  # v4: the hood's faces where its thin lining crossed out in a deep fold baked pitch black (the dark
        # squares on the hood): fully occluded texels there are filled from their neighbours (normalised blur)
        for p in pcs:
            if p.name == "veil_shoulder" and p.rect is not None:
                x, y, w, h = [int(v) for v in p.rect]
                sl = (slice(y, y + h), slice(x, x + w))
                a_ = ao[sl]
                ok = (a_ > 0.22).astype(np.float32)
                fill = K.blur(a_ * ok, 7.0) / np.maximum(K.blur(ok, 7.0), 1e-3)
                for _ in range(3):  # wider holes: grow the fill
                    ok2 = (K.blur(ok, 7.0) > 0.05).astype(np.float32)
                    fill = np.where(ok2 > 0, fill, K.blur(fill * ok2, 12.0) / np.maximum(K.blur(ok2, 12.0), 1e-3))
                    ok = np.maximum(ok, ok2 * 0.999)
                ao[sl] = np.where(a_ > 0.22, a_, np.clip(fill, 0.55, 1.0))
    covered = ao < 0.999
    aoa = np.where(covered, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    soft = np.zeros_like(shade, dtype=bool)
    for p in pcs:  # light cloth (linen, ivory silk): a softer AO (or it reads as grey dirt)
        if p.slot in ("linen", "silk") and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            soft[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = True
    shade = np.where(soft, 0.70 + 0.30 * np.clip(K.blur(aoa, 2.0), 0, 1) ** 0.8, shade)
    ab = np.clip(K.blur(aoa, 3.0), 0, 1)
    for p in pcs:  # linings: light AO only
        if p.double and p.rect_in is not None:
            x, y, w, h = [int(v) for v in p.rect_in]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = 0.80 + 0.20 * ab[sl]
    for p in pcs:  # coins (one shared rectangle): no AO (their neighbours' AO made them read as dark nuts)
        if p.style in ("coin", "coin_bright") and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            shade[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = 1.0
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"wy_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # GLB without the template head (the repo is public: no Roblox template meshes in it)
    glb = os.path.join(out, f"{variant}_wyrocznia.glb")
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
    if os.environ.get("WY_DEBUG"):
        debug_render(body, out, os.environ["WY_DEBUG"])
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


DEBUG_SHOTS = {
    # name: (pose, yaw, centre z, ortho scale)
    "w3": ("walk", -38.0, -1.0, 3.2), "ws": ("walk", -90.0, -1.0, 3.2), "r3": ("run", -38.0, -1.0, 3.2),
    "rs": ("run", -90.0, -1.0, 3.2), "back": ("rest", 180.0, 0.65, 6.6), "side": ("rest", -90.0, 0.65, 6.6),
    "front": ("rest", 0.0, 0.65, 6.6), "three": ("rest", -38.0, 0.65, 6.6), "head": ("rest", -30.0, 2.2, 2.6),
    "headb": ("rest", 150.0, 2.0, 3.0), "wback": ("walk", 180.0, 0.65, 6.6), "rside": ("run", -90.0, 0.65, 6.6),
    "headf": ("rest", 0.0, 2.2, 2.6), "rback": ("run", 180.0, -1.0, 3.2), "rback2": ("run", 160.0, -1.0, 3.2), "rsb": ("run", 90.0, -0.6, 3.6), "rsidef": ("run", 90.0, 0.65, 6.6), "rb3": ("run", 140.0, 0.65, 6.6), "b3": ("rest", 140.0, 0.65, 6.6),
}


def debug_render(body, out, spec):
    """WY_DEBUG=name,name,...: quick ortho shots (see DEBUG_SHOTS) and `player` (the 1x player camera)."""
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
        if os.environ.get("WY_PROBE2"):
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
        if os.environ.get("WY_PROBE"):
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
        d = Vector((math.sin(y), -math.cos(y), 0.18)).normalized()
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


def measurements(variant, r):
    def count(sub):
        return sum(1 for n in r["pieces"] if sub in n)
    head = r["tris"].get("L5_Glowa", 0)
    return {
        "rzecz": "postac.wyrocznia", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 11700, "warstwa": 4000, "ozdoba_glowy": 1500},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000 and head <= 1500,
        "warstwy": LAYER_NAMES,
        "materialy": {"len (szata spodnia, welon dlugi)": ALB, "welna (szata wierzchnia)": ROBE,
                      "aksamit/jedwab (welony, szal, szarfa) - kontrast sliwka": PLUM,
                      "zloto (monety, diadem, oko, bransolety)": COIN, "emalia turkus (teczowka, bransoleta)": ROBE_L,
                      "skora (sandaly)": LEATHER, "nici i koraliki (fredzle, chwosty)": GOLD_T},
        "akcesoria": {"diadem z okiem (grzebien nad glowa)": 1, "czepiec-welon": 1, "welon na barki z monetami": 1,
                      "welony dlugie z chwostem i fredzlem": 1 + len(cfg()["long_veils"]),
                      "naszyjniki z monet (rzedy)": cfg()["necklaces"], "wisior-oko z 3 monetami": 1,
                      "monety na czole": count("brow_coin"), "wisiory z monet na skroniach": 2,
                      "bransolety (po 3 na reke)": 6, "pierscienie": 2, "szarfa z wezlem i 3 chwostami": 1,
                      "szal z fredzlem z koralikow i chwostami": 2, "sandaly z rzemieniami": 2},
        "monety_razem": sum(1 for n in r["pieces"] if "coin" in n and "cord" not in n and "eye" not in n),
        "monety_wg_grup": {g: sum(1 for n in r["pieces"] if n.startswith(g) and "coin" in n and "cord" not in n
                                  and "eye" not in n)
                           for g in ("veil_back_coin", "veil_coin", "hood_coin", "temple_coin", "brow_coin",
                                     "neck_coin", "pendant_coin", "sash_coin", "crest_coin")},
        "odstep_welonu_od_szaty_z_-1_do_1": VEIL_GAP.get(0),
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak (Roblox: tylko kolor, normal, MR)",
                     "wykorzystanie_atlasu": r.get("atlas_use")},
        "szerokosci_studs": r["widths"],
        "szerokosci_bez_rak_studs": r.get("widths_trunk"),
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz 0.012 "
                                "studa), pozy rest, walk i run; glowa pominieta (czepiec odsuniety od glowy o 0.035)",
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
