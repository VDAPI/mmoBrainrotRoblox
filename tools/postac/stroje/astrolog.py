"""Outfit "Astrolog Zmierzchu" (postac.astrolog v2): a Mage's star-reader robe on body B v2 (tools/postac/cialo_b.py).

Owner 2026-12-15: the round-0 wizard was "proste kreski, jednokolorowy, mało oryginalności" and "boxy"; outfits must
be rich in details (bracelets, belts, pendants), each with its own signature. This one, readable from the player's
camera: a deep navy robe embroidered with gold stars in bands (hem, open edges, cuffs) and big gold-thread
constellations, and a large brass astrolabe (rings, rete, a glowing crystal) hanging on the chest from two chains.

v2 (critic of v1): fitted to body B v2; the fan collar 35 % lower and 25 % narrower with a brass binding; the mantelet
15 % narrower, rounder, a straight galloon hem; three cloths (navy, plum, cream linen) + brass; stars -60 % on plain
fields; silver moons on the sash; boot curl halved; the astrolabe +20 % with a stronger glow; one material per layer
(MR + emissive maps keep the brass, velvet and the crystal apart).

Layers (separate objects, each a future layered accessory, all on one 1024 atlas):
  L1_Tunika   linen under-tunic (embroidered stand collar, buttoned chest, hem band, ruffled wrist cuffs), trousers
  L2_Szata    the robe: V-necked bodice, ankle-length skirt split in front from the waist, plum lining, star hem band
              and edge bands, fitted sleeves with turned-back plum cuffs
  L3_Wierzch  v2a: navy mantelet with a brass galloon + the lowered fan collar (a star map inside);
              v2b: a long heavy dark-plum stole (gold constellations on the ends, fringe, tassels) + a narrow standing
              collar (~0.35 high, brass binding, star map inside)
  L4_Pas      plum sash with moon phases knotted at the left hip (two ends, gold tassels), a slanted leather belt
              (buckle, studs), a chained book, a sky-map tube at the back of the right hip
  L5_Ozdoby   the astrolabe and its chains, star clasps, brass bracers engraved with stars, rings, a brass circlet
              with a crescent moon
  L6_Buty     soft boots with gently turned-up toes and a brass bead, a turned plum cuff with stars, an ankle strap

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/astrolog.py --templates DIR --out DIR [--variant v2a|v2b|both]
     [--no-render] [--fast]   (prints triangles per layer and the clipping check: outfit vertices inside the body
     in the rest and walk poses)
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered"))

import bpy  # noqa: E402,I001
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import astrolog_geo as G  # noqa: E402
import astrolog_paint as P  # noqa: E402
from astrolog_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402

ATLAS = 1024
SLOTS = ["velvet", "silk", "linen", "leather", "metal", "crystal", "thread", "gem"]

# palette (direction C "cool dusk"); v2: three cloths (navy, plum, cream linen) + brass
NAVY, NIGHT, PLUM, LINEN = "#1E2A44", "#22304A", "#4B3A55", "#CFC7B6"
PLUM_DARK = "#2C1B34"
MOON_SILVER = "#868A94"  # v2: the sash's moon phases, silver at ~60 % brightness
BRASS, CANDLE, LEATHER = "#B08A4A", "#FFB35C", "#3B2A1F"
GOLD_T, SILVER_T = "#D9B45E", "#C9CED6"
INK = "#1A2034"
BRAID = "#A88545"


# ---------------------------------------------------------------------------------------------------------------
# skin weights (body B v2 joints: waist 0.46, shoulder z 1.37 x 0.98, elbow 0.80, wrist 0.08, hip -0.03 x 0.34,
# knee -1.02, ankle -1.85, soles -2.123)


def w_trunk(p, band=0.30, lower=0.5, hips=(-0.40, 0.10)):
    z, x = p.z, p.x
    w = {}
    up = ss(0.32, 0.64, z)
    if up > 0:
        w["UpperTorso"] = up
    hip = (1 - up) * ss(hips[0], hips[1], z)
    if hip > 0:
        w["LowerTorso"] = hip
    legs = 1 - up - hip
    if legs > 1e-4:
        left = ss(-band, band, x)
        lo = ss(-0.80, -1.45, z) * lower
        for side, k in (("Left", left), ("Right", 1 - left)):
            if k > 0:
                w[side + "UpperLeg"] = legs * k * (1 - lo)
                w[side + "LowerLeg"] = legs * k * lo
    return w


def w_arm(side):
    def f(p):
        lower = ss(0.98, 0.62, p.z)
        w = {side + "UpperArm": 1 - lower, side + "LowerArm": lower}
        sh = ss(1.44, 1.70, p.z) * (1 - ss(0.84, 1.06, abs(p.x))) * 0.45
        if sh > 0:
            w = {k: v * (1 - sh) for k, v in w.items()}
            w["UpperTorso"] = sh
        return w
    return f


def w_leg(side):
    def f(p):
        up = ss(-0.10, 0.18, p.z)
        lo = ss(-0.88, -1.16, p.z)
        w = {side + "UpperLeg": (1 - up) * (1 - lo), side + "LowerLeg": (1 - up) * lo}
        if up > 0:
            w["LowerTorso"] = up
        return w
    return f


def w_foot(side):
    def f(p):
        k = ss(-1.74, -1.90, p.z)
        return {side + "Foot": k, side + "LowerLeg": 1 - k}
    return f


def w_shoulders(share=0.6, z0=1.78, z1=1.38, x0=0.64, x1=1.08, base=None):
    """Mantelet / cowl / cloak: the UpperTorso, the sides over the arms partly with the upper arm."""
    def f(p):
        k = ss(x0, x1, abs(p.x)) * ss(z0, z1, p.z) * share
        w = dict(base(p)) if base else {"UpperTorso": 1.0}
        w = {b: v * (1 - k) for b, v in w.items()}
        if k > 0:
            w[("Left" if p.x > 0 else "Right") + "UpperArm"] = k
        return w
    return f


def w_head(p):
    k = ss(1.90, 2.10, p.z)
    return {"Head": k, "UpperTorso": 1 - k}


def w_fixed(w):
    return lambda p: w


# ---------------------------------------------------------------------------------------------------------------
# shapes of the robe (shared by accessories that sit on it)

SK_Z = [0.56, 0.20, -0.065, -0.38, -0.70, -1.02, -1.34, -1.65, -1.98]
SK_A = [0.695, 0.728, 0.768, 0.828, 0.878, 0.928, 0.975, 1.015, 1.055]
SK_B = [0.425, 0.457, 0.497, 0.547, 0.587, 0.627, 0.667, 0.705, 0.745]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07]
SK_G = [2.0, 6.0, 11.0, 16.0, 20.0, 23.0, 26.0, 28.0, 30.0]
SK_AMP = [0.0, 0.004, 0.012, 0.022, 0.032, 0.040, 0.047, 0.053, 0.058]
SK_N = 2.3


def skirt_at(z):
    zs = SK_Z[::-1]
    return tuple(interp(z, zs, L[::-1]) for L in (SK_A, SK_B, SK_CY, SK_AMP))


def on_skirt(t_deg, z, out=0.0):
    """A point on the robe's skirt (no folds) at angle t (degrees, 0 = left side +x, -90 = front) pushed out."""
    a, b, cy, amp = skirt_at(z)
    x, y = G.se(math.radians(t_deg), a + amp + out, b + amp + out, SK_N)
    return Vector((x, y + cy, z))


def outward(t_deg):
    return Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))


# ---------------------------------------------------------------------------------------------------------------
# styles (painter specs). Layers are closures over the painter.


def lay_stars(density, cols=(GOLD_T, SILVER_T, GOLD_T), size=(0.022, 0.055), **kw):
    return lambda cv: P.stars(cv, density, cols, size=size, **kw)


def lay_const(per_area, col=GOLD_T, **kw):
    return lambda cv: P.constellations(cv, max(1, int(cv.W * cv.H * per_area)), col, **kw)


def lay_band(*a, **kw):
    return lambda cv: P.band(cv, *a, **kw)


def lay_seams(at, col):
    return lambda cv: P.seams(cv, at, col)


def lay_moons_line(spacing=0.15, r=0.045, col=MOON_SILVER, across=False):
    def f(cv):
        def draw(d):
            if across:  # along sv at su = 0 (ribbons)
                n = max(1, int(cv.H / spacing))
                for k in range(n):
                    x, y = cv.px(0, (k + 0.5) * cv.H / n)
                    P.moon(d, x, y, r * cv.ppu, ((k + 2) % 8) / 8.0, P.rgb8(P.hexf(col)))
            else:
                sv = cv.H / 2
                half = cv.half_at(sv)
                n = max(1, int(2 * half / spacing))
                for k in range(n):
                    su = -half + (k + 0.5) * 2 * half / n
                    x, y = cv.px(su, sv)
                    P.moon(d, x, y, r * cv.ppu, (k % 8) / 8.0, P.rgb8(P.hexf(col)))
        cv.overlay(draw)
    return f


def lay_compass_ring(sv_frac, spacing, r, col=GOLD_T):
    """Big embroidered compass stars with thin rays on a row (the mantelet's shoulders)."""
    def f(cv):
        def draw(d):
            sv = cv.H * sv_frac
            half = cv.half_at(sv)
            n = max(1, int(2 * half / spacing))
            c = P.rgb8(P.hexf(col))
            for k in range(n):
                su = -half + (k + 0.5) * 2 * half / n
                x, y = cv.px(su, sv)
                rp = r * cv.ppu
                for a in range(0, 360, 30):
                    L = rp * (1.7 if a % 90 == 0 else 1.25)
                    d.line((x, y, x + L * math.cos(math.radians(a)), y + L * math.sin(math.radians(a))), fill=c,
                           width=max(1, int(0.006 * cv.ppu)))
                d.polygon(P.star_pts(x, y, rp, 8, 0.36, 0), fill=c)
                d.polygon(P.star_pts(x, y, rp * 0.55, 4, 0.3, -45), fill=P.rgb8(P.hexf("#F4E4B8")))
                d.ellipse((x - rp * 0.15, y - rp * 0.15, x + rp * 0.15, y + rp * 0.15), fill=P.rgb8(P.hexf(CANDLE)))
        cv.overlay(draw)
    return f


def lay_star_map(col=GOLD_T):
    """Inside of the fan collar (seen from the front behind the head): celestial circles round a pole, the
    ecliptic, a dashed meridian, stars and constellations."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        cs = P.rgb8(P.hexf(SILVER_T))

        def draw(d):
            cx, cy = cv.px(0, -0.15)
            for k, rr in enumerate((0.45, 0.68, 0.92, 1.12)):
                R = rr * cv.ppu
                d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=c if k % 2 == 0 else cs,
                          width=max(1, int(0.009 * cv.ppu)))
            for a in range(0, 181, 30):
                R0, R1 = 0.45 * cv.ppu, 1.2 * cv.ppu
                ca, sa = math.cos(math.radians(a)), -math.sin(math.radians(a))
                d.line((cx + R0 * ca, cy + R0 * sa, cx + R1 * ca, cy + R1 * sa), fill=cs, width=1)
            # the ecliptic: an off-centre circle
            ex, ey = cv.px(0.18, 0.1)
            R = 0.8 * cv.ppu
            d.ellipse((ex - R, ey - R, ex + R, ey + R), outline=P.rgb8(P.hexf(CANDLE)), width=max(1, int(0.012 * cv.ppu)))
        cv.overlay(draw)
        P.stars(cv, 10, (GOLD_T, SILVER_T, "#F2E6C8"), size=(0.015, 0.04), avoid_top=0.08)
        P.constellations(cv, max(2, int(cv.W * cv.H * 1.2)), SILVER_T, avoid_top=0.1)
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
            # the placket: two thin lines
            for s in (-0.035, 0.035):
                pts = [cv.px(s, cv.H * v) for v in (0.0, 1.0)]
                d.line(pts, fill=P.rgb8(P.hexf(LINEN) * 0.7), width=max(1, int(0.006 * cv.ppu)))
        cv.overlay(draw)
    return f


def lay_lines_v(spacing, col, width=0.004):
    """Vertical thread lines (tassels, pages)."""
    def f(cv):
        def draw(d):
            n = max(2, int(cv.W / spacing))
            for k in range(n):
                x = (k + 0.5) * cv.w / n
                d.line((x, 0, x, cv.h), fill=P.rgb8(P.hexf(col)), width=max(1, int(width * cv.ppu)))
        cv.overlay(draw)
    return f


def lay_lines_h(spacing, col, width=0.004):
    def f(cv):
        def draw(d):
            n = max(2, int(cv.H / spacing))
            for k in range(n):
                y = (k + 0.5) * cv.h / n
                d.line((0, y, cv.w, y), fill=P.rgb8(P.hexf(col)), width=max(1, int(width * cv.ppu)))
        cv.overlay(draw)
    return f


def engrave_stars(rows=(0.3, 0.7), spacing=0.12, r=0.03, col="#3E2E18", lines=(0.12, 0.88)):
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            for fr in lines:
                _, y = cv.px(0, cv.H * fr)
                d.line((0, y, cv.w, y), fill=c, width=max(1, int(0.008 * cv.ppu)))
            for j, fr in enumerate(rows):
                sv = cv.H * fr
                half = cv.half_at(sv)
                n = max(1, int(2 * half / spacing))
                for k in range(n):
                    su = -half + (k + 0.5 + 0.5 * (j % 2)) * 2 * half / n
                    x, y = cv.px(su, sv)
                    if k % 2 == 0:
                        d.polygon(P.star_pts(x, y, r * cv.ppu, 5, 0.45), outline=c, width=max(1, int(0.006 * cv.ppu)))
                    else:
                        rr = r * 0.35 * cv.ppu
                        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=c)
        cv.overlay(draw)
    return f


def engrave_ticks(n=72, col="#3E2E18", long_every=6):
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            for k in range(n):
                y = (k + 0.5) * cv.h / n
                L = cv.w * (0.9 if k % long_every == 0 else 0.45)
                d.line(((cv.w - L) / 2, y, (cv.w + L) / 2, y), fill=c, width=max(1, int(0.005 * cv.ppu)))
        cv.overlay(draw)
    return f


def engrave_plate(col="#3B2C16"):
    """The astrolabe's mater (polar UVs: across = angle, up = from the back pole to the front pole)."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        gold = P.rgb8(P.hexf("#E2C27A"))

        def draw(d):
            for v in (0.60, 0.66, 0.76, 0.86):
                y = (1 - v) * cv.h
                d.line((0, y, cv.w, y), fill=c, width=max(1, int(0.006 * cv.ppu)))
            for k in range(72):
                x = (k + 0.5) * cv.w / 72
                v0, v1 = (0.55, 0.66) if k % 6 == 0 else (0.58, 0.63)
                d.line((x, (1 - v1) * cv.h, x, (1 - v0) * cv.h), fill=c, width=1)
            for k in range(12):
                x = (k + 0.5) * cv.w / 12
                y = (1 - 0.71) * cv.h
                r = 0.012 * cv.ppu
                d.ellipse((x - r, y - r, x + r, y + r), fill=gold)
            for k in range(24):
                x = (k + 0.25) * cv.w / 24
                d.line((x, (1 - 0.97) * cv.h, x, (1 - 0.78) * cv.h), fill=c, width=1)
        cv.overlay(draw)
    return f


def corners_emblem(col=BRASS):
    """Book cover: brass corners in each box cell and a star in the middle."""
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            for cx in range(3):
                for cy in range(2):
                    x0, y0 = cx * cv.w / 3, cy * cv.h / 2
                    w, h = cv.w / 3, cv.h / 2
                    k = min(w, h) * 0.22
                    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                        px = x0 + w * (0.06 + 0.88 * sx)
                        py = y0 + h * (0.06 + 0.88 * sy)
                        dx = k if sx == 0 else -k
                        dy = k if sy == 0 else -k
                        d.polygon([(px, py), (px + dx, py), (px, py + dy)], fill=c)
                    mx, my = x0 + w / 2, y0 + h / 2
                    d.polygon(P.star_pts(mx, my, min(w, h) * 0.18, 8, 0.4, 0), fill=c)
                    r = min(w, h) * 0.07
                    d.ellipse((mx - r, my - r, mx + r, my + r), fill=P.rgb8(P.hexf(CANDLE)))
        cv.overlay(draw)
    return f


def lay_zone_stars(density, cols=(GOLD_T, SILVER_T, GOLD_T), size=(0.02, 0.045), **kw):
    return lambda cv: P.stars_zones(cv, density, cols, size=size, **kw)


def lay_big_const(specs, col=GOLD_T):
    """specs: [(name, su or ("edge", side, inset), sv fraction, size, rot)]; su 0 = the middle (the back)."""
    def f(cv):
        for name, su, svf, size, rot in specs:
            sv = cv.H * svf
            if isinstance(su, tuple):
                _, side, inset = su
                su = side * (cv.half_at(sv) - inset)
            P.big_constellation(cv, name, su, sv, size, col, rot)
    return f


def styles(variant="v2a"):
    hem_band = lay_band("bottom", 0.20, PLUM, GOLD_T, motif="stars", spacing=0.17)
    hem_moons = lay_band("bottom", 0.075, NAVY, GOLD_T, motif="moons", motif_col="#E3D9BF", spacing=0.13,
                         offset=0.215, lines=0, motif_size=0.5)
    torso_const = lay_big_const([("wielki_woz", 0.0, 0.50, 0.30, 10.0)]) if variant == "v2b" else (lambda cv: None)
    return {
        "robe_skirt": dict(col=NAVY, weave=0.045, mottle=0.08, fold_amount=0.30, layers=[
            lay_zone_stars(26, bottom=0.62, edges=0.24, sparse=2.6),
            lay_big_const([("wielki_woz", 0.0, 0.60, 0.40, -8.0), ("orion", ("edge", -1, 0.36), 0.56, 0.22, 4.0),
                           ("lira", ("edge", 1, 0.34), 0.62, 0.2, -8.0)]),
            lay_seams((-0.5, 0.5), NAVY),
            hem_band, hem_moons,
            lay_band("edges", 0.085, PLUM, GOLD_T, motif="stars", spacing=0.15, motif_size=0.38)]),
        "robe_torso": dict(col=NAVY, weave=0.045, mottle=0.08, fold_amount=0.2, layers=[
            lay_zone_stars(24, edges=0.2, sparse=2.2), torso_const,
            lay_band("edges", 0.065, PLUM, GOLD_T, motif="stars", spacing=0.11, motif_size=0.36)]),
        "lining": dict(col=PLUM, weave=0.06, mottle=0.08, weave_period=0.05, diag=True, fold_amount=0.25,
                       density=0.7),
        "sleeve": dict(col=NAVY, weave=0.045, mottle=0.08, fold_amount=0.25, layers=[
            lay_zone_stars(26, size=(0.018, 0.04), bottom=0.36, sparse=2.2)]),
        "robe_cuff": dict(col=PLUM, weave=0.05, mottle=0.06, layers=[
            lay_band("bottom", 0.06, BRAID, "#6B5226", motif="dots", spacing=0.07, lines=1),
            lay_stars(14, cols=(GOLD_T,), size=(0.018, 0.03), avoid_bottom=0.07)]),
        "mantle": dict(col=NIGHT, weave=0.05, mottle=0.09, fold_amount=0.28, layers=[
            lay_zone_stars(24, cols=(GOLD_T, SILVER_T), size=(0.018, 0.04), bottom=0.28, edges=0.16, sparse=2.0),
            lay_big_const([("wielki_woz", 0.0, 0.50, 0.26, 6.0), ("orion", ("edge", -1, 0.3), 0.48, 0.15, 10.0),
                           ("lira", ("edge", 1, 0.3), 0.45, 0.14, -6.0)]),
            lay_band("bottom", 0.10, BRAID, "#5C4524", motif="stars", motif_col="#3A2A16", spacing=0.13),
            lay_band("edges", 0.07, BRAID, "#5C4524", motif="stars", motif_col="#3A2A16", spacing=0.12),
            lay_band("top", 0.04, BRAID, "#5C4524", motif="dots", motif_col="#3A2A16", spacing=0.08, lines=1)]),
        "collar_out": dict(col=NAVY, weave=0.04, mottle=0.08, layers=[
            lay_zone_stars(26, top=0.16, sparse=2.0),
            lay_band("top", 0.06, BRAID, "#5C4524", motif="stars", motif_col="#3A2A16", spacing=0.12),
            lay_band("edges", 0.045, BRAID, "#5C4524", motif="dots", motif_col="#3A2A16", spacing=0.1)]),
        "collar_in": dict(col="#1A2238", weave=0.04, mottle=0.06, density=1.0, layers=[
            lay_star_map(),
            lay_band("top", 0.06, BRAID, "#5C4524", motif="stars", motif_col="#3A2A16", spacing=0.12),
            lay_band("edges", 0.045, BRAID, "#5C4524", motif="dots", motif_col="#3A2A16", spacing=0.1)]),
        "stole": dict(col=PLUM_DARK, weave=0.05, mottle=0.09, weave_period=0.04, fold_amount=0.2, layers=[
            lay_zone_stars(30, cols=(GOLD_T,), size=(0.014, 0.03), bottom=0.9),
            lay_big_const([("orion", 0.0, 0.10, 0.10, 0.0), ("lira", 0.0, 0.205, 0.075, 0.0)]),
            lay_band("bottom", 0.07, GOLD_T, "#7A5C2C", motif="stars", motif_col="#5C4524", spacing=0.09, lines=1),
            lay_band("edges", 0.012, "#8C6E3A", "#8C6E3A", motif="dots", motif_col="#8C6E3A", lines=0, spacing=1)]),
        "fringe": dict(col="#C9A55A", weave=0.0, mottle=0.08, fold_amount=0, density=0.5,
                       layers=[lay_lines_v(0.012, "#7E6330")]),
        "tunic": dict(col=LINEN, weave=0.04, mottle=0.06, weave_period=0.02, layers=[
            lay_buttons(), lay_band("top", 0.05, PLUM, GOLD_T, motif="diamonds", spacing=0.07)]),
        "tunic_collar": dict(col=LINEN, weave=0.07, mottle=0.05, weave_period=0.03, layers=[
            lay_band("bottom", 0.16, PLUM, GOLD_T, motif="diamonds", spacing=0.07, offset=0.02)]),
        "tunic_skirt": dict(col=LINEN, weave=0.07, mottle=0.06, weave_period=0.03, fold_amount=0.2, layers=[
            lay_band("bottom", 0.07, PLUM, GOLD_T, motif="diamonds", spacing=0.08)]),
        "tunic_cuff": dict(col=LINEN, weave=0.07, mottle=0.05, fold_amount=0.3, layers=[
            lay_band("bottom", 0.04, PLUM, GOLD_T, motif="dots", spacing=0.05, lines=1)]),
        "trousers": dict(col=INK, weave=0.06, mottle=0.07, weave_period=0.03, layers=[
            lay_lines_v(0.06, "#262E46", 0.006)]),
        "sash": dict(col=PLUM, weave=0.05, mottle=0.08, weave_period=0.04, diag=True, fold_amount=0.3, layers=[
            lay_moons_line(0.15, 0.05),
            lay_band("bottom", 0.025, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1),
            lay_band("top", 0.025, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1)]),
        "sash_end": dict(col=PLUM, weave=0.05, mottle=0.08, weave_period=0.04, diag=True, layers=[
            lay_moons_line(0.16, 0.045, across=True),
            lay_band("edges", 0.02, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1),
            lay_band("bottom", 0.05, GOLD_T, "#8A6A35", motif="dots", motif_col="#8A6A35", spacing=0.03, lines=1)]),
        "knot": dict(col=PLUM, weave=0.05, mottle=0.12, diag=True, layers=[lay_lines_v(0.05, "#3A2C44", 0.01)]),
        "belt": dict(kind="leather", col=LEATHER, stitch_rows=None),
        "book": dict(kind="leather", col="#4A2C26", layers=[corners_emblem()]),
        "pages": dict(col="#D9CFB6", weave=0.0, mottle=0.05, fold_amount=0, layers=[lay_lines_h(0.012, "#A89C80")]),
        "tube": dict(kind="leather", col="#4A3426"),
        "boot": dict(kind="leather", col=LEATHER, layers=[
            lay_band("edges", 0.05, "#1C1410", "#1C1410", motif="dots", motif_col="#1C1410", lines=0, spacing=1)]),
        "boot_cuff": dict(col=PLUM, weave=0.05, mottle=0.07, layers=[
            lay_stars(9, cols=(GOLD_T,), size=(0.015, 0.028), avoid_bottom=0.05),
            lay_band("bottom", 0.04, BRAID, "#5C4524", motif="dots", motif_col="#3A2A16", spacing=0.06, lines=1)]),
        "brass": dict(kind="brass", patina=0.5),
        "bracer": dict(kind="brass", patina=0.55, engrave=engrave_stars((0.32, 0.66), 0.1, 0.028)),
        "circlet": dict(kind="brass", patina=0.4, engrave=engrave_stars((0.5,), 0.08, 0.02, lines=(0.15, 0.85))),
        "limb": dict(kind="brass", patina=0.45, engrave=engrave_ticks(96)),
        "plate": dict(kind="brass", patina=0.5, engrave=engrave_plate()),
        "crystal": dict(kind="crystal"),
        "tassel": dict(col="#C9A55A", weave=0.0, mottle=0.08, fold_amount=0, layers=[lay_lines_v(0.01, "#7E6330")]),
    }


# ---------------------------------------------------------------------------------------------------------------
# helpers


def head_bvh(body):
    ob = body.parts["Head"]
    me = ob.data
    vs = [ob.matrix_world @ v.co for v in me.vertices]
    return BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])


def push_out_head(rows, bvh, margin, centre=Vector((0, 0, 2.54))):
    """Pushes points that are inside the head (or closer than margin) out along the ray from the head centre."""
    for row in rows:
        for k, p in enumerate(row):
            d = p - centre
            if d.length < 1e-6:
                continue
            dn = d.normalized()
            hit = bvh.ray_cast(centre, dn, 5.0)
            if hit[0] is None:
                continue
            h = (hit[0] - centre).length
            if d.length < h + margin:
                row[k] = centre + dn * (h + margin)
    return rows


def push_out_arms(rows, r=0.36, z0=0.10, z1=1.40, x=0.985):
    """Keeps points out of the sleeves (capsules round x = +-1.0)."""
    for row in rows:
        for k, p in enumerate(row):
            for sx in (x, -x):
                a = Vector((sx, 0, z0))
                b = Vector((sx, 0, z1))
                t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
                q = a + (b - a) * t
                d = p - q
                if d.length < r:
                    n = d.normalized() if d.length > 1e-6 else Vector((sx, 0, 0))
                    row[k] = q + n * r
                    p = row[k]
    return rows


def fold_rows(rows, centres, amps, count, phase=0.0, edge_fade=0.0, second=0.35, closed=True):
    """Radial folds: every point pushed out from its row centre by amp * f(angle); returns (rows, fold values)."""
    out, F = [], []
    for row, c, amp in zip(rows, centres, amps):
        n = len(row)
        r2, f2 = [], []
        for i, p in enumerate(row):
            d = Vector((p.x - c.x, p.y - c.y, 0))
            ang = math.atan2(d.y, d.x)
            f = math.sin(count * ang + phase) * (1 - second) + math.sin((count * 0.6) * ang + 1.7 + phase) * second
            if edge_fade > 0 and not closed:
                e = min(i, n - 1 - i) / max(1, n - 1)
                f *= ss(0.0, edge_fade, e)
            f2.append(f if amp > 0 else 0.0)
            r2.append(p + d.normalized() * (amp * f) if d.length > 1e-6 else p.copy())
        out.append(r2)
        F.append(f2)
    return out, F


def chain_links(p0, p2, sag, link=0.085, name="chain", layer="L5_Ozdoby", weights="UpperTorso", wire=0.011):
    """Links along a quadratic curve from p0 to p2 with control point mid + sag; alternate 90 degree turns."""
    p1 = (p0 + p2) / 2 + sag
    pts = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / 59.0 for i in range(60)]]
    length = sum((pts[k + 1] - pts[k]).length for k in range(59))
    n = max(2, int(round(length / link)))
    out = []
    cum = [0.0]
    for k in range(59):
        cum.append(cum[-1] + (pts[k + 1] - pts[k]).length)
    for m in range(n):
        s = (m + 0.5) * length / n
        k = int(np.searchsorted(cum, s)) - 1
        k = max(0, min(58, k))
        c = pts[k]
        t = (pts[k + 1] - pts[k]).normalized()
        u, v = G.frame(t)
        side = u if m % 2 == 0 else v
        path = []
        for q in range(6):
            a = 2 * math.pi * q / 6
            path.append(c + t * (math.cos(a) * link * 0.62) + side * (math.sin(a) * link * 0.36))
        rows = G.tube_rows(path, wire * 1.15, 3, True)
        out.append(Piece(f"{name}_{m}", layer, "metal", "brass", weights, rows=rows, closed=True, uvmode="norm",
                         share="chain_" + name.split("_")[0], inside=c))
    return out


def star_clasp(c, normal, r, name, layer="L5_Ozdoby", weights="UpperTorso", points=8):
    rot = G.mat_look(normal)
    v, f = G.prism(G.star_outline(points, r, r * 0.45), r * 0.35, c, rot, dome=r * 0.3)
    pcs = [Piece(name, layer, "metal", "brass", weights, verts=v, faces=f, inside=c)]
    # a crystal in the middle
    gem_rows = G.lathe(c - normal.normalized() * r * 0.2, normal, [(r * 0.26, 0.0), (r * 0.2, r * 0.18)], 6)
    pcs.append(Piece(name + "_gem", layer, "gem", "crystal", weights, rows=gem_rows, closed=True,
                     uvmode="norm", caps=(None, c - normal.normalized() * r * 0.2 + normal.normalized() * r * 0.3),
                     share="gems"))
    return pcs


def gem(c, axis, r, name, layer, weights, share="gems"):
    a = axis.normalized()
    rows = G.lathe(c, a, [(r, 0.0), (r * 0.8, r * 0.6)], 8)
    return Piece(name, layer, "gem", "crystal", weights, rows=rows, closed=True, uvmode="norm",
                 caps=(c - a * r * 0.7, c + a * r * 1.0), share=share)


# ---------------------------------------------------------------------------------------------------------------
# the garments


def tunic():
    pcs = []
    # body B v2 torso: lip 0.668 x 0.388 at 0.41, waist 0.635 at 0.62, chest 0.80 at 1.26, shoulders 0.835 at 1.47,
    # slope 0.76 at 1.625, 0.59 at 1.745, collar 0.42 at 1.84, neck 0.262 at 1.90
    prof = [(0.36, 0.700, 0.420, 0.0, 2.5), (0.62, 0.668, 0.405, 0.0, 2.45), (1.00, 0.770, 0.432, -0.015, 2.45),
            (1.26, 0.832, 0.442, -0.02, 2.45), (1.47, 0.866, 0.422, -0.01, 2.45), (1.625, 0.792, 0.382, 0.0, 2.4),
            (1.745, 0.622, 0.322, 0.01, 2.3), (1.84, 0.452, 0.280, 0.01, 2.1), (1.90, 0.300, 0.256, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("tunic_torso", "L1_Tunika", "linen", "tunic",
                     lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)},
                     rows=rows, closed=True))
    prof = [(1.84, 0.372, 0.305), (1.90, 0.300, 0.268), (2.00, 0.298, 0.264), (2.05, 0.270, 0.245)]
    rows = [G.ring(Vector((0, 0.01, z)), a, b, 2.1, 20) for z, a, b in prof]
    pcs.append(Piece("tunic_collar", "L1_Tunika", "linen", "tunic_collar", "UpperTorso", rows=rows, closed=True))
    prof = [(-0.64, 0.800, 0.520), (-0.22, 0.760, 0.485), (0.15, 0.722, 0.452), (0.40, 0.700, 0.425)]
    rows = [G.ring(Vector((0, 0.0, z)), a, b, 2.4, 20) for z, a, b in prof]
    rows, F = fold_rows(rows, [Vector((0, 0, 0))] * 4, [0.014, 0.006, 0.0, 0.0], 14)
    pcs.append(Piece("tunic_skirt", "L1_Tunika", "linen", "tunic_skirt", lambda p: w_trunk(p, 0.3, 0.0),
                     rows=rows, closed=True, fold=F))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # ruffled linen cuff round the wrist (pivot 0.08), out of the robe's cuff
        prof = [(-0.07, 0.178, 0.226), (0.02, 0.172, 0.218), (0.12, 0.168, 0.212)]
        c = [Vector((sx * 0.99, -0.01, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.2, 18) for cc, (z, a, b) in zip(c, prof)]
        rows, F = fold_rows(rows, c, [0.016, 0.006, 0.0], 9)
        pcs.append(Piece("tunic_cuff_" + side, "L1_Tunika", "linen", "tunic_cuff", side + "LowerArm", rows=rows,
                         closed=True, fold=F))
        # trousers (over the body's knee-length ones), tucked into the boots
        prof = [(-1.58, 0.232, 0.244, 0.015), (-1.30, 0.272, 0.282, 0.02), (-1.02, 0.282, 0.282, 0.0),
                (-0.78, 0.300, 0.300, 0.0), (-0.52, 0.318, 0.318, 0.0), (-0.24, 0.330, 0.330, 0.0),
                (0.22, 0.322, 0.322, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Tunika", "linen", "trousers", w_leg(side), rows=rows, closed=True))
    return pcs


def robe():
    pcs = []
    # bodice: open V in front, lined (z, half width, half depth, centre y, exponent, half gap at the front deg)
    prof = [(0.36, 0.728, 0.448, 0.00, 2.45, 1.5), (0.62, 0.698, 0.432, 0.00, 2.45, 1.5),
            (0.85, 0.752, 0.452, -0.01, 2.45, 2.0), (1.06, 0.806, 0.466, -0.015, 2.45, 3.0),
            (1.26, 0.862, 0.472, -0.02, 2.5, 7.0), (1.47, 0.898, 0.452, -0.01, 2.5, 15.0),
            (1.625, 0.826, 0.412, 0.00, 2.45, 25.0), (1.745, 0.656, 0.352, 0.01, 2.3, 33.0),
            (1.84, 0.480, 0.308, 0.01, 2.1, 40.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 29, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("robe_torso", "L2_Szata", "velvet", "robe_torso",
                     lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)},
                     rows=rows, closed=False, inside=Vector((0, 0, 1.1))))
    # skirt: open in front from the waist, folds deepening to the hem, the hem waving with the folds
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 45, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = fold_rows(rows, cents, amps, 12, phase=0.4, edge_fade=0.08, closed=False)
    for i, p in enumerate(rows[0]):
        p.z += 0.03 * F[0][i]
    pcs.append(Piece("robe_skirt", "L2_Szata", "velvet", "robe_skirt", lambda p: w_trunk(p),
                     rows=rows, closed=False, fold=F, double={"thick": 0.022, "style": "lining", "slot": "silk"},
                     inside=Vector((0, 0, -0.6))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # sleeve over body B v2's arm (sleeve dome 0.224 under the shoulder slope, skin 0.185, forearm 0.18 -> 0.14)
        prof = [(0.14, 0.236), (0.32, 0.246), (0.52, 0.256), (0.76, 0.266), (1.00, 0.272), (1.24, 0.280),
                (1.42, 0.276), (1.54, 0.232), (1.62, 0.15)]
        c = [Vector((sx * (0.985 - 0.55 * max(0.0, z - 1.37)), 0.0, z)) for z, _ in prof]
        rows = [G.ring(cc, r, r * 0.97, 2.1, 12) for cc, (z, r) in zip(c, prof)]
        rows, F = fold_rows(rows, c, [0.0, 0.006, 0.012, 0.014, 0.01, 0.0, 0, 0, 0], 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L2_Szata", "velvet", "sleeve", w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, Vector((sx * 0.80, 0, 1.66)))))
        # turned-back cuff: the hem rolls in (a lip under the cuff gives it thickness)
        prof = [(0.05, 0.252), (0.02, 0.290), (0.12, 0.276), (0.21, 0.262)]
        rows = [G.ring(Vector((sx * 0.99, 0, z)), r, r * 0.98, 2.1, 16) for z, r in prof]
        pcs.append(Piece("robe_cuff_" + side, "L2_Szata", "velvet", "robe_cuff", side + "LowerArm", rows=rows,
                         closed=True, inside=Vector((sx * 0.99, 0, 0.12))))
    return pcs


def mantelet():
    """v2a: navy shoulder cape (v1's was 15 % narrower than v1's, no scallops): a straight hem that dips to shallow
    points over the arms and at the back, a brass galloon along it, open in front over the astrolabe."""
    prof = [(1.86, 0.455, 0.372, 0.02, 15), (1.80, 0.640, 0.440, 0.03, 15), (1.73, 0.820, 0.500, 0.04, 16),
            (1.64, 0.975, 0.548, 0.05, 17), (1.52, 1.095, 0.588, 0.05, 18), (1.37, 1.185, 0.618, 0.05, 19),
            (1.22, 1.245, 0.638, 0.05, 20), (1.13, 1.270, 0.648, 0.05, 21)]
    prof = prof[::-1]
    C = 33
    rows = [G.ring(Vector((0, cy, z)), a, b, 2.15, C, -90 + g, 270 - g) for z, a, b, cy, g in prof]
    # the hem: straight, dipping 0.08 to soft points over each arm and at the centre back
    for i, p in enumerate(rows[0]):
        t = math.atan2(p.y - 0.05, p.x)
        dip = max(math.cos(t) ** 2, 0.0) ** 6 + max(math.sin(t), 0.0) ** 14
        p.z = 1.14 - 0.08 * min(1.0, dip)
    cents = [Vector((0, r[3], r[0])) for r in prof]
    rows, F = fold_rows(rows, cents, [0.016, 0.012, 0.006, 0.0, 0.0, 0.0, 0.0, 0.0], 12, edge_fade=0.06,
                        closed=False)
    push_out_arms(rows, 0.34, z1=1.28)
    pcs = [Piece("mantelet", "L3_Wierzch", "velvet", "mantle", w_shoulders(0.75), rows=rows, closed=False, fold=F,
                 double={"thick": 0.022, "style": "lining", "slot": "silk"}, inside=Vector((0, 0, 1.4)))]
    # the brass galloon: a flat cord along the hem and up the open front edges
    hem = rows[0]
    path = [rows[j][0] for j in range(len(rows) - 2, 0, -1)] + hem + [rows[j][-1] for j in range(1, len(rows) - 1)]
    path = [q + (q - Vector((0, 0.05, q.z))).normalized() * 0.006 for q in path]
    pcs.append(Piece("mantelet_galloon", "L3_Wierzch", "metal", "brass", w_shoulders(0.75),
                     rows=G.tube_rows(path, 0.016, 4, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, 0.05, 1.3))))
    return pcs


def collar(hbvh, z_top, flare_a, flare_b, lean, t0, t1, name="collar", rim=0.035, top_wave=0.03, n_rows=6):
    """A stiff collar rising behind the head from the neckline (z 1.84), open in front, a star map inside, a
    brass binding along its top and front edges. z_top: the top edge at the back; flare_a/b: the top's half width and
    depth; lean: how far back the top sits; t0/t1: the arc (degrees, front -90)."""
    S = [k / (n_rows - 1) for k in range(n_rows)]
    C = 31
    rows = []
    for s in S:
        e_s = s ** 0.85
        a = lerp(0.47, flare_a, e_s)
        b = lerp(0.40, flare_b, e_s)
        cy = lerp(0.03, lean, s ** 1.3)
        row = []
        for i in range(C):
            f = i / (C - 1)
            t = t0 + (t1 - t0) * f
            e = min(f, 1 - f) * 2
            # the front corners lower than the back (the top edge sweeps up to the back)
            ztop = 1.95 + (z_top - 1.95) * ss(0.0, 0.55, e) + top_wave * math.cos(i * math.pi / 2) * ss(0.15, 0.35, e)
            z = 1.84 + (ztop - 1.84) * s
            x, y = G.se(math.radians(t), a, b, 2.2)
            row.append(Vector((x, y + cy, z)))
        rows.append(row)
    push_out_head(rows, hbvh, 0.06)
    pcs = [Piece(name, "L3_Wierzch", "velvet", "collar_out", "UpperTorso", rows=rows, closed=False,
                 double={"thick": rim, "style": "collar_in", "slot": "velvet", "density": 1.0},
                 inside=Vector((0, 0.0, 2.3)))]
    # brass binding: up the left front edge, along the top, down the right front edge (on the rim's middle)
    path = [rows[j][0] for j in range(1, len(rows))] + rows[-1][1:-1] + [rows[j][-1] for j in range(len(rows) - 1, 0, -1)]
    pcs.append(Piece(name + "_binding", "L3_Wierzch", "metal", "brass", "UpperTorso",
                     rows=G.tube_rows(path, rim * 0.5 + 0.012, 4, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, 0.1, 2.2))))
    return pcs


def grid_bvh(pcs):
    """A BVH of the grid pieces' surfaces (quads between their rows)."""
    vs, fs = [], []
    for p in pcs:
        if p.kind != "grid":
            continue
        R, C = len(p.rows), len(p.rows[0])
        base = len(vs)
        vs.extend(q for row in p.rows for q in row)
        segs = C if p.closed else C - 1
        for j in range(R - 1):
            for i in range(segs):
                fs.append((base + j * C + i, base + j * C + (i + 1) % C, base + (j + 1) * C + (i + 1) % C,
                           base + (j + 1) * C + i))
    return BVHTree.FromPolygons(vs, fs)


def stole(under):
    """v2b: a long heavy stole of dark plum velvet round the back of the neck, over both shoulders and down the
    front to above the knees, the ends embroidered with gold constellations and finished with a gold fringe.
    `under`: the pieces it lies on (robe, sash, belt)."""
    bvh = grid_bvh(under)
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cs, ns = [], []
        # down the front: rays from the front, the stole never goes back in below the chest (it hangs)
        y_min = None
        front = []
        for z in (1.50, 1.30, 1.05, 0.80, 0.55, 0.30, 0.05, -0.20, -0.45, -0.70, -0.86):
            x = sx * interp(z, [-0.9, 0.3, 1.5], [0.64, 0.59, 0.53])
            hit = bvh.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)), 6.0)
            y = hit[0].y if hit[0] is not None else -0.5
            n = hit[1].normalized() if hit[0] is not None else Vector((0, -1, 0))
            if z < 1.2:
                y = min(y, y_min) if y_min is not None else y
                y_min = y if y_min is None else min(y_min, y)
                n = (n * 0.4 + Vector((0, -1, 0))).normalized()
            hang = 0.02 * ss(0.3, -0.9, z)
            front.append((Vector((x, y - 0.035 - hang, z)), n))
        front = front[::-1]  # ascending: the end first
        cs += [c for c, _ in front]
        ns += [n for _, n in front]
        # round the neck: rays from above onto the shoulders, from the side front to the centre back
        for th in (-50, -25, 0, 25, 50, 72, 90):
            x = sx * 0.62 * math.cos(math.radians(th))
            y = 0.03 + 0.38 * math.sin(math.radians(th))
            hit = bvh.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)), 6.0)
            z = hit[0].z if hit[0] is not None else 1.76
            n = hit[1].normalized() if hit[0] is not None else Z
            if n.z < 0:
                n = -n
            cs.append(Vector((x, y, z)) + n * 0.035)
            ns.append(n)
        rows, folds = [], []
        L = len(cs)
        for k in range(L):
            tg = (cs[min(k + 1, L - 1)] - cs[max(k - 1, 0)]).normalized()
            n = (ns[k] - tg * ns[k].dot(tg)).normalized()
            across = tg.cross(n).normalized() * sx
            w = interp(cs[k].z, [-0.6, 0.2, 1.4, 1.7], [0.34, 0.27, 0.25, 0.21]) if k < L - 7 else 0.21
            c = cs[k]
            # the hanging part twists a little and ripples (heavy cloth, not a board)
            hang = ss(0.6, -0.4, c.z)
            q = Matrix.Rotation(math.radians(7.0 * hang * math.sin(k * 1.3 + sx)), 3, tg)
            across, n = q @ across, q @ n
            rip = 0.014 * hang
            rows.append([c - across * (w / 2) - n * 0.005, c - across * (w / 4) + n * (0.008 + rip), c + n * 0.012,
                         c + across * (w / 4) + n * (0.008 + rip), c + across * (w / 2) - n * 0.005])
            folds.append([0.0, 0.6 * hang, -0.3 * hang, 0.6 * hang, 0.0])
        wt = lambda p: w_trunk(p, 0.3)  # noqa: E731
        pcs.append(Piece("stole_" + side, "L3_Wierzch", "velvet", "stole", wt, rows=rows, closed=False, fold=folds,
                         double={"thick": 0.03, "style": "lining", "slot": "silk", "density": 0.5},
                         inside=Vector((sx * 0.3, 0.2, 0.6))))
        # the fringe: a short gold curtain under the end
        e = rows[0]
        fr = [[q + Vector((0, 0, -0.10)) for q in e], [q.copy() for q in e]]
        pcs.append(Piece("stole_fringe_" + side, "L3_Wierzch", "thread", "fringe", wt, rows=fr, closed=False,
                         double={"thick": 0.012, "style": "fringe", "slot": "thread", "density": 0.5},
                         inside=e[2] + Vector((0, 0.3, -0.05))))
        # two gold tassels on the end's corners (they weigh it down)
        for m, q in enumerate((e[0], e[-1])):
            top = q + Vector((0, 0, -0.03))
            trows = G.lathe(top, Z, [(0.05, -0.16), (0.044, -0.095), (0.022, -0.04), (0.032, -0.028),
                                     (0.032, -0.004), (0.014, 0.0)], 8)
            pcs.append(Piece(f"stole_tassel_{side}_{m}", "L3_Wierzch", "thread", "tassel", wt, rows=trows,
                             closed=True, caps=(top - Z * 0.165, top + Z * 0.01), uvmode="norm", share="tassel"))
    return pcs


def sash_and_belt():
    pcs = []
    prof = [(0.30, 0.735, 0.470), (0.37, 0.752, 0.487), (0.44, 0.758, 0.492), (0.51, 0.752, 0.487),
            (0.58, 0.725, 0.460)]
    rows = [G.ring(Vector((0, 0.0, z)), a, b, 2.4, 28) for z, a, b in prof]
    rows, F = fold_rows(rows, [Vector((0, 0, z)) for z, _, _ in prof], [0.004, 0.009, 0.011, 0.009, 0.004], 17)
    pcs.append(Piece("sash", "L4_Pas", "silk", "sash",
                     lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)},
                     rows=rows, closed=True, fold=F))
    # the knot at the left front hip
    tk = -52.0
    o = outward(tk)
    kx, ky = G.se(math.radians(tk), 0.758, 0.492, 2.4)
    K = Vector((kx, ky, 0.43)) + o * 0.03
    rows = G.lathe(K, o, [(0.07, -0.03), (0.125, 0.0), (0.13, 0.025), (0.105, 0.045), (0.05, 0.056)], 12,
                   squash=0.55)
    pcs.append(Piece("sash_knot", "L4_Pas", "silk", "knot", "LowerTorso", rows=rows, closed=True,
                     caps=(K - o * 0.04, K + o * 0.062), uvmode="norm"))
    # the two hanging ends with tassels, over the left thigh
    def end(name, ts, zs, widths, twist):
        path = []
        for t, z in zip(ts, zs):
            path.append(on_skirt(t, z, 0.05))
        path[0] = K + Vector((0, 0, -0.06)) + o * 0.02
        rows = []
        for k, (c, w) in enumerate(zip(path, widths)):
            tg = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
            t = ts[k]
            n = outward(t)
            n = (n - tg * n.dot(tg)).normalized()
            across = tg.cross(n).normalized()
            q = Matrix.Rotation(math.radians(twist * k / len(path)), 3, tg)
            across = q @ across
            rows.append([c - across * (w / 2), c + n * 0.012, c + across * (w / 2)])
        rows = rows[::-1]  # ascending
        pc = Piece(name, "L4_Pas", "silk", "sash_end",
                   lambda p: {"LowerTorso": 1 - 0.85 * ss(0.35, -0.2, p.z),
                              "LeftUpperLeg": 0.85 * ss(0.35, -0.2, p.z)},
                   rows=rows, closed=False, double={"thick": 0.012, "style": "sash_end", "slot": "silk",
                                                    "density": 0.6},
                   inside=path[len(path) // 2] - outward(ts[2]) * 0.2)
        # tassel under the end
        e = path[-1]
        trows = G.lathe(e, Z, [(0.058, -0.17), (0.05, -0.10), (0.024, -0.045), (0.036, -0.03), (0.036, -0.005),
                               (0.016, 0.0)], 10)
        tas = Piece(name + "_tassel", "L4_Pas", "thread", "tassel", pc.weights, rows=trows, closed=True,
                    caps=(e - Z * 0.175, e + Z * 0.01), uvmode="norm", share="tassel")
        return [pc, tas]

    pcs += end("sash_endA", [-50, -46, -42, -40, -40], [0.37, 0.10, -0.20, -0.48, -0.66],
               [0.19, 0.19, 0.18, 0.16, 0.15], 14)
    pcs += end("sash_endB", [-60, -62, -64, -66], [0.36, 0.12, -0.12, -0.32], [0.17, 0.17, 0.155, 0.14], -18)
    # the slanted belt (high on the left), leather
    C = 28
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        zc = 0.15 + 0.10 * math.cos(math.radians(t))
        for k, (dr, dz) in enumerate(((-0.018, -0.042), (0.0, -0.046), (0.0, 0.046), (-0.018, 0.042))):
            x, y = G.se(math.radians(t), 0.785 + dr, 0.518 + dr, 2.4)
            rows[k].append(Vector((x, y + 0.01, zc + dz)))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", "LowerTorso", rows=rows, closed=True,
                     inside=Vector((0, 0, 0.15))))

    def belt_pt(t, out=0.0):
        zc = 0.15 + 0.10 * math.cos(math.radians(t))
        x, y = G.se(math.radians(t), 0.785 + out, 0.518 + out, 2.4)
        return Vector((x, y + 0.01, zc))

    # buckle (front right)
    tb = -112.0
    c = belt_pt(tb, 0.02)
    n = outward(tb)
    up = Z
    side = up.cross(n).normalized()
    path = []
    for q in range(12):
        a = 2 * math.pi * q / 12
        x, y = G.se(a, 0.072, 0.062, 4.0)
        path.append(c + side * x + up * y)
    pcs.append(Piece("buckle", "L4_Pas", "metal", "brass", "LowerTorso", rows=G.tube_rows(path, 0.016, 4),
                     closed=True, uvmode="norm", inside=c))
    v, f = G.rounded_box(c + n * 0.012, (0.016, 0.012, 0.11), 0.004, rot=G.mat_look(n))
    pcs.append(Piece("buckle_pin", "L4_Pas", "metal", "brass", "LowerTorso", verts=v, faces=f, inside=c))
    for k, t in enumerate((30, 80, 140, 210, 265)):
        c = belt_pt(t, 0.0)
        rows = G.lathe(c, outward(t), [(0.026, 0.0), (0.022, 0.012)], 6)
        pcs.append(Piece(f"stud_{k}", "L4_Pas", "metal", "brass", "LowerTorso", rows=rows, closed=True,
                         uvmode="norm", caps=(None, c + outward(t) * 0.022), share="studs"))
    # the book on a chain (left front hip)
    tbk = -36.0
    top = belt_pt(tbk, 0.02) + Vector((0, 0, -0.045))
    bc = on_skirt(tbk, -0.17, 0.075)
    bw = w_trunk(bc)
    pcs += chain_links(top, bc + Vector((0, 0, 0.185)), Vector((0, 0, -0.01)), name="bookchain", layer="L4_Pas",
                       weights=w_fixed(bw), link=0.055, wire=0.010)
    n = outward(tbk)
    tg = Z.cross(n).normalized()
    rot = Matrix((tg, n, Z)).transposed() @ Matrix.Rotation(math.radians(7), 3, "Y")
    book = []
    for nm, off, size, sl in (("board_f", (0, 0.04, 0), (0.27, 0.018, 0.35), "leather"),
                              ("board_b", (0, -0.04, 0), (0.27, 0.018, 0.35), "leather"),
                              ("spine", (-0.125, 0, 0), (0.03, 0.095, 0.35), "leather"),
                              ("strap", (0.12, 0, 0.0), (0.04, 0.10, 0.05), "leather")):
        v, f = G.rounded_box(bc + rot @ Vector(off), size, 0.006, rot=rot)
        book.append(Piece("book_" + nm, "L4_Pas", sl, "book", w_fixed(bw), verts=v, faces=f,
                          inside=bc + rot @ Vector(off)))
    v, f = G.rounded_box(bc + rot @ Vector((0.01, 0, 0)), (0.25, 0.064, 0.33), 0.004, rot=rot)
    book.append(Piece("book_pages", "L4_Pas", "linen", "pages", w_fixed(bw), verts=v, faces=f, inside=bc))
    pcs += book
    # the sky-map tube on a belt loop (right hip)
    T, Bt = Vector((-0.62, 0.46, 0.34)), Vector((-0.70, 0.58, -0.40))
    ax = (T - Bt).normalized()
    L = (T - Bt).length
    prof = [(0.070, 0.0), (0.096, 0.012), (0.098, 0.07), (0.088, 0.08), (0.086, 0.30), (0.094, 0.31),
            (0.094, 0.36), (0.086, 0.37), (0.086, 0.60), (0.097, 0.61), (0.099, 0.70), (0.092, 0.735),
            (0.060, L)]
    rows = G.lathe(Bt, ax, prof, 10)
    sl = ["metal", "metal", "metal", "leather", "metal", "metal", "metal", "leather", "metal", "metal", "metal",
          "metal"]
    tw = w_trunk((T + Bt) / 2)
    pcs.append(Piece("tube", "L4_Pas", "leather", "tube", w_fixed(tw), rows=rows, closed=True, uvmode="norm",
                     caps=(Bt - ax * 0.005, Bt + ax * (L + 0.012)), slots=sl))
    rows = G.lathe(Bt, ax, [(0.103, 0.44), (0.112, 0.45), (0.112, 0.51), (0.103, 0.52)], 10)
    pcs.append(Piece("tube_loop", "L4_Pas", "leather", "belt", w_fixed(tw), rows=rows, closed=True,
                     inside=Bt + ax * 0.48))
    return pcs


def boots():
    pcs = []
    g = cialo_b.GROUND
    # (y, half width, top, bottom above the sole, exponent); the toe turns up gently (v1's curl halved)
    BF = [(0.41, 0.170, 0.40, 0.05, 2.4), (0.33, 0.225, 0.50, 0.0, 2.8), (0.18, 0.258, 0.56, -0.006, 3.0),
          (-0.08, 0.272, 0.47, -0.006, 3.2), (-0.34, 0.266, 0.31, -0.006, 3.0), (-0.52, 0.232, 0.27, 0.004, 2.6),
          (-0.66, 0.166, 0.245, 0.026, 2.3), (-0.75, 0.108, 0.245, 0.062, 2.1), (-0.80, 0.064, 0.268, 0.118, 2.0)]
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        x = sx * 0.34
        rows = []
        for y, hw, top, bot, n in BF:
            c = Vector((x, y, g + (top + bot) / 2))
            rows.append(G.ring(c, hw, (top - bot) / 2, n, 12, u=X, v=-Z))
        tip = Vector((x, -0.818, g + 0.30))
        pcs.append(Piece("boot_" + side, "L6_Buty", "leather", "boot", w_foot(side), rows=rows, closed=True,
                         caps=(Vector((x, 0.445, g + 0.22)), tip), inside=Vector((x, 0, g + 0.25))))
        bead = gem(tip + Vector((0, -0.004, 0.012)), Vector((0, -0.7, 1)), 0.03, "boot_bead_" + side,
                   "L6_Buty", side + "Foot", share="beads")
        bead.slot, bead.style = "metal", "brass"
        pcs.append(bead)
        # the shaft up the shin (body: 0.178 at the ankle -1.85, 0.205 at -1.54, 0.248 at -1.26, knee -1.02)
        prof = [(-1.92, 0.275, 0.290), (-1.74, 0.272, 0.287), (-1.54, 0.282, 0.295), (-1.34, 0.298, 0.310),
                (-1.18, 0.300, 0.312)]
        c = [Vector((x, 0.03, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.1, 14) for cc, (z, a, b) in zip(c, prof)]
        rows, F = fold_rows(rows, c, [0.0, 0.012, 0.014, 0.01, 0.0], 5, phase=0.7 * sx)
        pcs.append(Piece("boot_shaft_" + side, "L6_Buty", "leather", "boot", w_foot(side), rows=rows, closed=True,
                         fold=F))
        prof = [(-1.26, 0.350, 0.360), (-1.18, 0.334, 0.344), (-1.11, 0.320, 0.330)]
        rows = [G.ring(Vector((x, 0.03, z)), a, b, 2.1, 18) for z, a, b in prof]
        for i, p in enumerate(rows[0]):
            p.z += -0.035 * math.sin(math.pi * (i % 3) / 3.0) ** 0.7
        pcs.append(Piece("boot_cuff_" + side, "L6_Buty", "velvet", "boot_cuff", side + "LowerLeg", rows=rows,
                         closed=True, double={"thick": 0.014, "style": "lining", "slot": "silk", "density": 0.6},
                         inside=Vector((x, 0.03, -1.18))))
        # ankle strap with a little buckle
        rows = [G.ring(Vector((x, 0.03, z)), a, b, 2.1, 14) for z, a, b in
                ((-1.72, 0.280, 0.295), (-1.715, 0.294, 0.309), (-1.655, 0.296, 0.311), (-1.65, 0.282, 0.297))]
        pcs.append(Piece("boot_strap_" + side, "L6_Buty", "leather", "belt", side + "LowerLeg", rows=rows,
                         closed=True, inside=Vector((x, 0.03, -1.685))))
        c = Vector((x + sx * 0.292, 0.0, -1.685))
        v, f = G.rounded_box(c, (0.02, 0.07, 0.07), 0.006)
        pcs.append(Piece("boot_buckle_" + side, "L6_Buty", "metal", "brass", side + "LowerLeg", verts=v, faces=f,
                         inside=c))
    return pcs


def bracers_rings():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(0.28, 0.268, 0.264), (0.292, 0.284, 0.280), (0.31, 0.279, 0.275), (0.40, 0.276, 0.272),
                (0.49, 0.279, 0.275), (0.508, 0.285, 0.281), (0.52, 0.268, 0.264)]
        rows = [G.ring(Vector((sx * 0.99, 0, z)), a, b, 2.2, 18) for z, a, b in prof]
        pcs.append(Piece("bracer_" + side, "L5_Ozdoby", "metal", "bracer", side + "LowerArm", rows=rows,
                         closed=True, inside=Vector((sx * 0.99, 0, 0.40))))
        # a ring on the hand with a crystal (hand: wrist 0.08, mitten 0.12 x 0.20)
        z = -0.20 if sx > 0 else -0.26
        path = []
        for q in range(16):
            a = 2 * math.pi * q / 16
            px, py = G.se(a, 0.134, 0.222, 2.4)
            path.append(Vector((sx * 0.997 + px, -0.015 + py, z)))
        pcs.append(Piece("ring_" + side, "L5_Ozdoby", "metal", "brass", side + "Hand",
                         rows=G.tube_rows(path, 0.016, 4), closed=True, uvmode="norm",
                         inside=Vector((sx * 0.997, -0.015, z)), share="rings"))
        pcs.append(gem(Vector((sx * 0.997, -0.245, z)), Vector((0, -1, 0)), 0.032, "ring_gem_" + side,
                       "L5_Ozdoby", side + "Hand"))
    return pcs


def scale_pieces(pcs, c, k):
    """Scales pieces about c by k (geometry, caps, inside points) and re-measures them."""
    def sc(q):
        return c + (q - c) * k if q is not None else None
    for p in pcs:
        if p.kind == "grid":
            p.rows = [[sc(q) for q in row] for row in p.rows]
            p.caps = tuple(sc(q) for q in p.caps)
        else:
            p.verts = [sc(q) for q in p.verts]
        p.inside = sc(p.inside)
        p.measure()
    return pcs


CRYSTAL_GLOW = None  # where the crystal's light sits (a PointLight on the astrolabe's attachment in the game)
ASTRO_SCALE = 1.2  # v2: +20 % (from the player's camera v1's was a gold dot)


def astrolabe():
    pcs = []
    f = Vector((0, -1, -0.13)).normalized()
    r = X.copy()
    up = f.cross(r).normalized()
    C = Vector((0, -0.60, 1.03))
    W = "UpperTorso"
    prof = [(0.20, -0.03), (0.315, -0.025), (0.315, 0.02), (0.262, 0.026), (0.17, 0.028), (0.08, 0.030)]
    rows = G.lathe(C, f, prof, 24)
    pcs.append(Piece("astro_plate", "L5_Ozdoby", "metal", "plate", W, rows=rows, closed=True, uvmode="norm",
                     caps=(C - f * 0.03, C + f * 0.03)))

    def circle(c, rad, n):
        return [c + (r * math.cos(2 * math.pi * k / n) + up * math.sin(2 * math.pi * k / n)) * rad for k in range(n)]

    pcs.append(Piece("astro_limb", "L5_Ozdoby", "metal", "limb", W,
                     rows=G.tube_rows(circle(C + f * 0.004, 0.335, 24), 0.038, 5), closed=True, uvmode="norm",
                     inside=C))
    rc = C + up * 0.05 + f * 0.045
    pcs.append(Piece("astro_rete", "L5_Ozdoby", "metal", "brass", W,
                     rows=G.tube_rows(circle(rc, 0.195, 20), 0.015, 4), closed=True, uvmode="norm", inside=rc))
    # rete pointers: flame-like spikes from the rete ring outward
    rot = G.mat_look(f)
    for k, a in enumerate((20, 75, 140, 200, 250, 315)):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        base0 = 0.18
        tip = 0.29 if k % 2 == 0 else 0.255
        outl = [(base0 * ca - 0.025 * sa, base0 * sa + 0.025 * ca), (tip * ca, tip * sa),
                (base0 * ca + 0.025 * sa, base0 * sa - 0.025 * ca)]
        # outline in the prism's x/z plane, around rc (rc is above C by 0.05 along up)
        outl = [(x, z + 0.0) for x, z in outl]
        v, fc = G.prism(outl, 0.012, rc, rot)
        pcs.append(Piece(f"astro_pointer_{k}", "L5_Ozdoby", "metal", "brass", W, verts=v, faces=fc, inside=rc))
    v, fc = G.rounded_box(C + f * 0.062, (0.66, 0.018, 0.048), 0.006, rot=rot @ Matrix.Rotation(math.radians(35), 3, "Y"))
    pcs.append(Piece("astro_rule", "L5_Ozdoby", "metal", "brass", W, verts=v, faces=fc, inside=C))
    hub = C + f * 0.06
    pcs.append(Piece("astro_hub", "L5_Ozdoby", "metal", "brass", W,
                     rows=G.tube_rows(circle(hub, 0.085, 12), 0.017, 3), closed=True, uvmode="norm", inside=hub))
    grows = G.lathe(C + f * 0.03, f, [(0.088, 0.0), (0.094, 0.035), (0.074, 0.08), (0.034, 0.112)], 10)
    pcs.append(Piece("astro_crystal", "L5_Ozdoby", "crystal", "crystal", W, rows=grows, closed=True, uvmode="norm",
                     caps=(C + f * 0.025, C + f * 0.125)))
    # throne: knob + ring at the top
    kn = C + up * 0.36
    pcs.append(Piece("astro_knob", "L5_Ozdoby", "metal", "brass", W,
                     rows=G.lathe(kn - up * 0.03, up, [(0.03, 0.0), (0.045, 0.025), (0.03, 0.05)], 8),
                     closed=True, uvmode="norm", caps=(kn - up * 0.035, kn + up * 0.055), share="knobs"))
    tc = C + up * 0.445
    path = [tc + (up * math.cos(2 * math.pi * k / 12) + f * math.sin(2 * math.pi * k / 12)) * 0.05 for k in range(12)]
    pcs.append(Piece("astro_shackle", "L5_Ozdoby", "metal", "brass", W, rows=G.tube_rows(path, 0.014, 4),
                     closed=True, uvmode="norm", inside=tc, share="rings"))
    scale_pieces(pcs, C, ASTRO_SCALE)
    global CRYSTAL_GLOW
    CRYSTAL_GLOW = C + f * (0.125 * ASTRO_SCALE + 0.12)
    return pcs, C + (tc + up * 0.05 - C) * ASTRO_SCALE


def clasps_and_chains(left, right, throne, normal_l, normal_r, between=True):
    pcs = []
    pcs += star_clasp(left, normal_l, 0.095, "clasp_L")
    pcs += star_clasp(right, normal_r, 0.095, "clasp_R")
    pcs += chain_links(left + Vector((0, -0.02, -0.04)), throne, Vector((0.03 * (-1 if left.x > 0 else 1), -0.04,
                                                                        -0.05)), name="astrochain_L")
    pcs += chain_links(right + Vector((0, -0.02, -0.04)), throne, Vector((0.03, -0.04, -0.05)), name="astrochain_R")
    if between:
        pcs += chain_links(left + Vector((0, -0.01, 0.0)), right + Vector((0, -0.01, 0.0)),
                           Vector((0, -0.05, -0.10)), name="clasps_chain", link=0.055, wire=0.009)
    return pcs


def circlet(hbvh):
    rows = []
    for z, off in ((2.80, 0.018), (2.815, 0.036), (2.875, 0.036), (2.89, 0.018)):
        row = []
        c = Vector((0, 0, z))
        for i in range(32):
            t = math.radians(90 + 360 * i / 32)
            d = Vector((math.cos(t), math.sin(t), 0))
            hit = hbvh.ray_cast(c, d, 3.0)
            h = (hit[0] - c).length if hit[0] is not None else 0.6
            row.append(c + d * (h + off))
        rows.append(row)
    pcs = [Piece("circlet", "L5_Ozdoby", "metal", "circlet", "Head", rows=rows, closed=True,
                 inside=Vector((0, 0, 2.85)))]
    hit = hbvh.ray_cast(Vector((0, 0, 2.93)), Vector((0, -1, 0)), 3.0)
    fy = hit[0].y if hit[0] is not None else -0.6
    c = Vector((0, fy - 0.03, 2.95))
    v, f = G.prism(G.crescent_outline(0.115, 0.05, 0.088), 0.03, c, G.mat_look(Vector((0, -1, 0))))
    pcs.append(Piece("crescent", "L5_Ozdoby", "metal", "brass", "Head", verts=v, faces=f, inside=c))
    pcs.append(gem(c + Vector((0, -0.02, -0.01)), Vector((0, -1, 0.1)), 0.04, "circlet_gem", "L5_Ozdoby", "Head"))
    return pcs


def outfit(variant, body):
    hb = head_bvh(body)
    pcs = []
    pcs += tunic()
    rb = robe()
    pcs += rb
    sb = sash_and_belt()
    pcs += sb
    pcs += boots()
    pcs += bracers_rings()
    ast, throne = astrolabe()
    pcs += ast
    pcs += circlet(hb)
    if variant == "v2a":
        mant = mantelet()
        pcs += mant
        pcs += collar(hb, z_top=2.50, flare_a=0.98, flare_b=0.90, lean=0.18, t0=-28.0, t1=208.0)
        top = mant[0].rows[-2]  # the row under the neckline
    else:
        pcs += stole([p for p in rb + sb if p.kind == "grid"])
        col = collar(hb, z_top=2.22, flare_a=0.74, flare_b=0.64, lean=0.08, t0=-24.0, t1=204.0, rim=0.035,
                     top_wave=0.0, n_rows=4)
        pcs += col
        top = col[0].rows[0]
    lft, rgt = top[0], top[-1]
    nl = (Vector((lft.x, lft.y, 0)) * 0.4 + Vector((0, -1, 0))).normalized()
    nr = (Vector((rgt.x, rgt.y, 0)) * 0.4 + Vector((0, -1, 0))).normalized()
    pcs += clasps_and_chains(lft + nl * 0.03, rgt + nr * 0.03, throne, nl, nr, between=(variant == "v2a"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# atlas: paint, bake AO, combine


SLOT_STYLE = {"metal": "brass", "leather": "tube", "crystal": "crystal"}


def paint_atlas(pcs, sty, density):
    """Paints every piece's rectangle(s) into a 2048 canvas (2x) and returns a 1024 RGB float array."""
    big = np.zeros((ATLAS * P.S, ATLAS * P.S, 3), np.float32)
    big[:] = P.hexf(NAVY)
    done = set()
    for k, p in enumerate(pcs):
        for which in ("out", "in"):
            rect = p.rect if which == "out" else p.rect_in
            if rect is None or (which == "in" and not p.double):
                continue
            key = (rect, which)
            if key in done:
                continue
            done.add(key)
            x, y, w, h = [int(v * P.S) for v in rect]
            stname = p.style if which == "out" else p.double["style"]
            st = sty[stname]
            if p.kind == "grid":
                cv = P.Canvas(w, h, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None,
                              row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
                if p.slots:
                    # banded piece (tube): each band painted with its own slot's style
                    layers = {}
                    for sl in set(p.slots):
                        c2 = P.Canvas(w, h, p.W, p.H, closed=p.closed, seed=k * 7 + 3)
                        P.paint_piece(c2, sty[SLOT_STYLE.get(sl, stname)] if sl != p.slot else st)
                        layers[sl] = c2.img
                    v_rows = [c / max(1e-6, p.col_cum[0][-1]) for c in p.col_cum[0]]
                    img = np.zeros_like(cv.img)
                    for j, sl in enumerate(p.slots):
                        m = (cv.V >= v_rows[j] - 1e-4) & (cv.V <= v_rows[j + 1] + 1e-4)
                        img = np.where(m[..., None], layers[sl], img)
                    cv.img = img
                    P.edge_light(cv, 0.15, 0.02)
                else:
                    P.paint_piece(cv, st, p.fold, p.row_v)
            else:
                cv = P.Canvas(w, h, p.W, p.H, closed=True, seed=k * 7 + 1)
                P.paint_piece(cv, st)
            big[y:y + h, x:x + w] = cv.img
            # bleed: extend the rectangle's border by a few pixels (mip/bake margin)
            for b in range(1, 5 * P.S):
                if y - b >= 0:
                    big[y - b, x:x + w] = cv.img[0]
                if y + h - 1 + b < big.shape[0]:
                    big[y + h - 1 + b, x:x + w] = cv.img[-1]
            for b in range(1, 5 * P.S):
                if x - b >= 0:
                    big[max(0, y - 5 * P.S):y + h + 5 * P.S, x - b] = big[max(0, y - 5 * P.S):y + h + 5 * P.S, x]
                if x + w - 1 + b < big.shape[1]:
                    big[max(0, y - 5 * P.S):y + h + 5 * P.S, x + w - 1 + b] = \
                        big[max(0, y - 5 * P.S):y + h + 5 * P.S, x + w - 1]
    im = Image.fromarray((np.clip(big, 0, 1) * 255).astype(np.uint8), "RGB").resize((ATLAS, ATLAS), Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0


def to_image(name, arr, colorspace="sRGB"):
    h, w = arr.shape[:2]
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=False)
    if img.size[0] != w:
        img.scale(w, h)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr[::-1]
    img.pixels.foreach_set(rgba.ravel())
    img.colorspace_settings.name = colorspace
    img.update()
    return img


# per slot: (roughness, metallic, sheen, emissive)
SLOT_PROPS = {"velvet": (0.88, 0.0, 0.9, 0.0), "silk": (0.42, 0.0, 0.5, 0.0), "linen": (0.92, 0.0, 0.15, 0.0),
              "leather": (0.55, 0.0, 0.0, 0.0), "metal": (0.33, 0.92, 0.0, 0.0), "crystal": (0.08, 0.0, 0.0, 1.0),
              "thread": (0.45, 0.5, 0.2, 0.0), "gem": (0.1, 0.0, 0.0, 0.12)}
PROP_SIZE = 512
EMISSION = 16.0


def property_maps(pcs, objs):
    """The slots as maps (one material per layer): MR image (R sheen, G roughness, B metallic) and an emissive mask.
    Every piece's rectangle is filled with its slot (with a bleed), then every face is drawn in UV space with its own
    slot (banded pieces)."""
    S = PROP_SIZE
    k = S / ATLAS
    mr = Image.new("RGB", (S, S), (0, int(0.8 * 255), 0))
    em = Image.new("L", (S, S), 0)
    dm, de = ImageDraw.Draw(mr), ImageDraw.Draw(em)

    def col(slot):
        r, m, sh, e = SLOT_PROPS[slot]
        return (int(sh * 255), int(r * 255), int(m * 255)), int(e * 255)

    for p in pcs:
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot", p.slot))):
            if rect is None:
                continue
            x, y, w, h = rect
            c, e = col(slot)
            box = (int(x * k) - 2, int(y * k) - 2, int((x + w) * k) + 2, int((y + h) * k) + 2)
            dm.rectangle(box, fill=c)
            de.rectangle(box, fill=e)
    names = list(SLOT_PROPS)
    order = SLOTS
    for ob in objs:
        me = ob.data
        sl = [0] * len(me.polygons)
        me.attributes["slot"].data.foreach_get("value", sl)
        uv = me.uv_layers[0].data
        for poly, s_i in zip(me.polygons, sl):
            pts = [(uv[li].uv[0] * S, (1 - uv[li].uv[1]) * S) for li in poly.loop_indices]
            c, e = col(order[s_i])
            dm.polygon(pts, fill=c, outline=c)
            de.polygon(pts, fill=e, outline=e)
    del names
    return np.asarray(mr, dtype=np.float32) / 255.0, np.asarray(em, dtype=np.float32) / 255.0


def make_layer_materials(layers, atlas_img, mr_img, em_img, ao_img=None):
    """One material per layer: base colour = the atlas, roughness/metallic/sheen from the MR map, emission from the
    emissive map (the astrolabe's crystal and the gems)."""
    mats = {}
    for lname in layers:
        m = bpy.data.materials.new("Astro_" + lname)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = atlas_img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        mt = nt.nodes.new("ShaderNodeTexImage")
        mt.image = mr_img
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(mt.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
        nt.links.new(sep.outputs["Red"], bsdf.inputs["Sheen Weight"])
        bsdf.inputs["Sheen Roughness"].default_value = 0.35
        bsdf.inputs["Sheen Tint"].default_value = (0.6, 0.66, 0.95, 1)
        et = nt.nodes.new("ShaderNodeTexImage")
        et.image = em_img
        nt.links.new(et.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = EMISSION
        if ao_img is not None:
            ao = nt.nodes.new("ShaderNodeTexImage")
            ao.image = ao_img
            nt.nodes.active = ao
        m.diffuse_color = (0.2, 0.25, 0.4, 1)
        mats[lname] = m
    return mats


def bake_ao(objs, ao_img, samples=24):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.render.bake.margin = 6
    sc.render.bake.use_clear = True
    if sc.world is None:
        sc.world = bpy.data.worlds.new("bakeworld")
    sc.world.light_settings.distance = 0.35
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type="AO")


def read_image(img):
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, :3]


# ---------------------------------------------------------------------------------------------------------------
# renders


def setup_scene(res, samples=28):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75
    sc.world = world

    def sun(name, d, col, energy, angle=0.05):
        ob = lclib.link(bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN")))
        ob.data.energy = energy
        ob.data.color = col
        ob.data.angle = angle
        ob.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
        return ob

    # cool key from the front left above, warm candle-coloured light from the right side, cool rim from behind
    sun("Key", (0.55, -0.75, 0.75), (0.80, 0.87, 1.0), 3.4)
    sun("Warm", (-1.0, -0.15, 0.25), (1.0, 0.62, 0.32), 2.2)
    sun("Rim", (0.2, 1.0, 0.5), (0.6, 0.7, 1.0), 1.6)
    cam = lclib.link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.6
    sc.camera = cam
    return cam


def render_to(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


def shoot(cam, view, tmp, centre=Vector((0, 0, 0.65))):
    yaw = math.radians(lclib.VIEWS[view][0])
    d = Vector((math.sin(yaw), -math.cos(yaw), 0.18)).normalized()
    cam.location = centre + d * 12
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return render_to(tmp)


def label(im, text):
    d = ImageDraw.Draw(im)
    d.text((8, 6), text, fill=(20, 24, 34))
    return im


def crystal_light():
    """The crystal's warm light (in the game: a PointLight, range ~4 studs, on the astrolabe's attachment)."""
    if CRYSTAL_GLOW is None:
        return
    ob = lclib.link(bpy.data.objects.new("crystal_glow", bpy.data.lights.new("crystal_glow", "POINT")))
    ob.data.energy = 9.0
    ob.data.color = (1.0, 0.68, 0.32)
    ob.data.shadow_soft_size = 0.05
    ob.location = CRYSTAL_GLOW


def sheet_render(body, out, name, title):
    cam = setup_scene((340, 500), 28)
    crystal_light()
    tmp = os.path.join(out, "_t.png")
    rows = []
    names = {"front": "przod", "three": "3/4", "side": "bok", "back": "tyl"}
    for pose in ("rest", "walk"):
        body.pose(pose)
        row = []
        for v in ("front", "three", "side", "back"):
            row.append(label(shoot(cam, v, tmp), ("spoczynek " if pose == "rest" else "chod ") + names[v]))
        rows.append(row)
    body.pose("rest")
    w, h = rows[0][0].size
    sheet = Image.new("RGB", (w * 4, h * 2 + 34), (34, 38, 48))
    for j, row in enumerate(rows):
        for i, im in enumerate(row):
            sheet.paste(im, (i * w, 34 + j * h))
    ImageDraw.Draw(sheet).text((10, 10), title, fill=(230, 226, 214))
    path = os.path.join(out, name)
    sheet.save(path)
    return path


def closeup_render(out, name, yaw=-38.0):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 900, 1000
    sc.cycles.samples = 32
    cam = sc.camera
    cam.data.type = "PERSP"
    cam.data.lens = 50
    tgt = Vector((0, -0.25, 1.35))
    y = math.radians(yaw)
    d = Vector((math.sin(y), -math.cos(y), 0.16)).normalized()
    cam.location = tgt + d * 6.3
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(out, name)
    render_to(path + ".tmp.png").save(path)
    return path


def player_render(body, out, name):
    """Roblox-like camera: FOV 70, 35 studs from the character, pitched 35 degrees down, on cobbles at dusk."""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.cycles.samples = 24
    # ground
    me = bpy.data.meshes.new("ground")
    s = 90
    g = cialo_b.GROUND
    me.from_pydata([(-s, -s, g), (s, -s, g), (s, s, g), (-s, s, g)], [], [(0, 1, 2, 3)])
    gr = lclib.link(bpy.data.objects.new("ground", me))
    m = bpy.data.materials.new("cobble")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 0.3
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    vor.feature = "DISTANCE_TO_EDGE"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.034, 1)
    ramp.color_ramp.elements[1].position = 0.06
    ramp.color_ramp.elements[1].color = (0.07, 0.068, 0.066, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    gr.data.materials.append(m)
    # a lantern's warm light nearby
    lamp = lclib.link(bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT")))
    lamp.data.energy = 900
    lamp.data.color = (1.0, 0.7, 0.36)
    lamp.location = (-9, -4, 6)
    cam = sc.camera
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(70)
    tgt = Vector((0, 0, 1.0))
    yaw, pitch = math.radians(-30), math.radians(35)
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    cam.location = tgt + d * 35
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    body.pose("walk")
    path = os.path.join(out, name)
    im = render_to(path + ".tmp.png")
    body.pose("rest")
    # an inset: the figure's crop 3x (nearest, how big it is on screen)
    W, H = im.size
    cx, cy = W // 2, H // 2
    crop = im.crop((cx - 60, cy - 70, cx + 60, cy + 70)).resize((240, 280), Image.NEAREST)
    im.paste(crop, (W - 250, 10))
    ImageDraw.Draw(im).rectangle((W - 251, 9, W - 9, 291), outline=(230, 226, 214))
    ImageDraw.Draw(im).text((W - 246, 294), "wycinek x2", fill=(230, 226, 214))
    im.save(path)
    lclib.remove([gr, lamp])
    return path


# ---------------------------------------------------------------------------------------------------------------


def check_clipping(body, objs, poses=("rest", "walk"), tol=0.012):
    """Counts outfit vertices inside the body's parts (deformed, per pose) and prints the worst pieces. A vertex is
    inside a part when it lies behind the nearest face of that part by more than tol."""
    report = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for pose in poses:
        body.pose(pose)
        dg = bpy.context.evaluated_depsgraph_get()
        parts = {}
        for name, ob in body.parts.items():
            if name == "Head":
                continue
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.transform(ev.matrix_world)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            parts[name] = (BVHTree.FromBMesh(bm), 1.0)
            bm.free()
            ev.to_mesh_clear()
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            ranges = [(a, int(b), int(c)) for a, b, c in (r.split(",") for r in ob["piece_ranges"].split(";"))]
            for k, v in enumerate(me.vertices):
                p = ev.matrix_world @ v.co
                for pname, (bvh, sign) in parts.items():
                    loc, nrm, _, dist = bvh.find_nearest(p, 0.3)
                    if loc is None:
                        continue
                    if sign * (p - loc).dot(nrm) < -tol:
                        piece = next((a for a, b, c in ranges if b <= k < c), "?")
                        key = (pose, piece, pname)
                        report[key] = report.get(key, 0) + 1
            ev.to_mesh_clear()
    body.pose("rest")
    for key in sorted(report, key=lambda k: -report[k])[:40]:
        print("  CLIP", key, report[key])
    print("  CLIP total", sum(report.values()))
    return report


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    sty = styles(variant)
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3  # long thin cords (galloon, binding): a short strip is enough, no tall shelf in the atlas
    density = G.pack(pcs, ATLAS)
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo = paint_atlas(pcs, sty, density)
    atlas_img = to_image(f"astro_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"astro_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"astro_{variant}_mrtmp", PROP_SIZE, PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"astro_{variant}_emtmp", PROP_SIZE, PROP_SIZE, alpha=False)
    mats = make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        ob, t = G.make_object(lname, layers[lname], ATLAS, SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles per layer {tris}  total {total}")
    os.makedirs(out, exist_ok=True)
    mr, em = property_maps(pcs, objs)
    small = np.asarray(Image.fromarray((np.clip(albedo, 0, 1) * 255).astype(np.uint8)).resize(
        (PROP_SIZE, PROP_SIZE), Image.LANCZOS), dtype=np.float32) / 255.0
    mrpath = os.path.join(out, f"{variant}_mr.png")
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(mrpath)
    empath = os.path.join(out, f"{variant}_emisja.png")
    Image.fromarray((np.clip(small * em[..., None], 0, 1) * 255).astype(np.uint8), "RGB").save(empath)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is mr_img:
                n.image = bpy.data.images.load(mrpath)
                n.image.colorspace_settings.name = "Non-Color"
            elif n.type == "TEX_IMAGE" and n.image is em_img:
                n.image = bpy.data.images.load(empath)
    if check:
        result_clip = check_clipping(body, objs)
    # AO bake in the rest pose (the body occludes too), then multiply it into the painted albedo
    bake_ao(objs, ao_img, 12 if fast else 32)
    ao = read_image(ao_img)[..., 0]
    covered = ao < 0.999
    aoa = np.where(covered, ao, 1.0)
    shade = 0.42 + 0.58 * np.clip(aoa, 0, 1) ** 0.9
    final = albedo * shade[..., None]
    os.makedirs(out, exist_ok=True)
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    print(f"[{variant}] atlas {apath}")
    # the atlas as a file image (a generated image would be regenerated blank by the exporter)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"astro_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # GLB
    glb = os.path.join(out, f"{variant}_astrolog.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in list(body.parts.values()) + objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    print(f"[{variant}] GLB {glb} {os.path.getsize(glb) / 1024:.0f} KB")
    result = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs]}
    if check:
        result["clip"] = sum(result_clip.values())
    if render:
        title = ("Astrolog Zmierzchu %s - %s" % (variant, "mantolet + nizszy kolnierz-wachlarz" if variant == "v2a"
                                                  else "stula + wysoki stojacy kolnierz"))
        result["sheet"] = sheet_render(body, out, f"{variant}_arkusz.png", title)
        result["close"] = closeup_render(out, f"{variant}_zblizenie.png")
        result["player"] = player_render(body, out, f"{variant}_kamera_gracza.png")
    return result


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="both")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    templates = args.templates.rstrip("/") + "/"
    vs = ["v2a", "v2b"] if args.variant == "both" else [args.variant]
    for v in vs:
        r = build_variant(v, templates, args.out, render=not args.no_render, fast=args.fast)
        print(v, {k: r[k] for k in r if k != "pieces"})


if __name__ == "__main__":
    main()
