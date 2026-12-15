"""Outfit "Astrolog Zmierzchu" (postac.astrolog v4): a Mage's star-reader robe on body B v2 (tools/postac/cialo_b.py).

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

v3 (default): v2b + a short half-cape to the shoulder blades (sky map with the ecliptic, brass galloon, arched hem),
the stole's back drop, a lighter stole with a wider gold edge, linen slubs instead of a woven checker, raised gold
embroidery (normal map v3_normal.png), fewer scattered stars, straight boot toes, belled sleeves with an elbow seam,
a blackened bronze astrolabe rim round a light dial; trimmed segment counts to fit 12000 triangles.

v4 (default; the director's list after v3's 3.4/5): a long half-cape to the hips (hem z 0.05 at the back, about
twice v3's), #1E2A44 a tone darker than the robe (#2A3A5E), a gold sky map over its whole outside, a plum facing and
lining showing at the edges, its side edges behind the arms (no flap over the shoulders: the shoulders ~10 %
narrower); the skirt an A-line (hem +15 %); the astrolabe's dial +20 % with a modelled faceted crystal painted amber
to brass (no emission: Roblox layered clothing has colour, normal, metalness and roughness only; the glow in the game
is a separate rigid Neon part + PointLight); smooth linen with painted folds and contact shadows of the chains;
tapered sleeves (-25 % at the wrist) with a laced elbow slit and one wide plum cuff with gold embroidery; sigils on
the stole (crescent, eight-point star, ringed planet) instead of Orion; no brass bands on the sleeves, a thin cape
edge, one hem band; the stole's back drop dropped (the cape carries the back); the sky-map tube moved under the hem.
Extra outputs: v4_roblox_mapy.png (only Roblox's maps, no sheen, no light), v4_pomiary.json with the silhouette widths.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/astrolog.py --templates DIR --out DIR [--variant v4|v3|v2a|v2b|both]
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
VARIANT = "v4"  # set by build_variant (v3 = v2b + the critic's fixes, v4 = v3 + the director's list)
SLOTS = ["velvet", "silk", "linen", "leather", "metal", "crystal", "thread", "gem"]

# palette (direction C "cool dusk"); v2: three cloths (navy, plum, cream linen) + brass
NAVY, NIGHT, PLUM, LINEN = "#1E2A44", "#22304A", "#4B3A55", "#CFC7B6"
PLUM_DARK = "#2C1B34"
STOLE = "#5A3D6A"  # v3: the stole two tones lighter than v2b's PLUM_DARK (readable on the navy from the camera)
SKY = "#18213A"  # v3: the half-cape's night sky (the navy, a tone deeper)
MOON_SILVER = "#868A94"  # v2: the sash's moon phases, silver at ~60 % brightness
BRASS, CANDLE, LEATHER = "#B08A4A", "#FFB35C", "#3B2A1F"
GOLD_T, SILVER_T = "#D9B45E", "#C9CED6"
INK = "#1A2034"
BRAID = "#A88545"
ROBE4 = "#2A3A5E"  # v4: the robe one tone lighter, so the half-cape (#1E2A44) reads darker on it
CAPE4 = "#1E2A44"  # v4: the long half-cape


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
    a, b, cy, amp = tuple(interp(z, zs, L[::-1]) for L in (SK_A, SK_B, SK_CY, SK_AMP))
    if VARIANT == "v4":
        # v4: an A-line from the waist down: the hem 15 % wider (front and back), the hips unchanged
        k = 1.0 + 0.15 * ss(0.20, -1.98, z)
        a, b = a * k, b * k
    return a, b, cy, amp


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


def lay_elbow_seam(sv_frac, col):
    """v3: the sleeve's elbow: a seam round the sleeve with stitches and soft crease shading on both sides."""
    def f(cv):
        sv0 = cv.H * sv_frac
        d0 = np.abs(cv.sv - sv0)
        crease = np.exp(-(d0 / 0.05) ** 2) * 0.22 + np.exp(-((cv.sv - sv0 - 0.09) / 0.03) ** 2) * 0.08 * \
            (0.5 + 0.5 * np.sin(cv.su * 40.0))
        cv.mul(1 - crease)
        c = P.rgb8(P.hexf(col) * 0.45)
        cs = P.rgb8(P.hexf(GOLD_T) * 0.8)

        def draw(d):
            _, y = cv.px(0, sv0)
            d.line((0, y, cv.w, y), fill=c, width=max(2, int(0.01 * cv.ppu)))
            step = max(4, int(0.03 * cv.ppu))
            for x in range(0, cv.w, step):
                d.line((x, y - 0.012 * cv.ppu, x + step * 0.5, y - 0.012 * cv.ppu), fill=cs, width=1)
        cv.overlay(draw, relief=0.0)
    return f


def lay_planisphere():
    """v3: the half-cape's sky map read from behind: declination circles round the celestial pole (at the neck),
    dashed meridians, the ecliptic as a bold off-centre candle-gold circle with twelve zodiac marks, two big
    constellations on the shoulder blades and a few stars."""
    def f(cv):
        gold = P.rgb8(P.hexf(GOLD_T))
        silver = P.rgb8(P.hexf(SILVER_T) * 0.8)
        candle = P.rgb8(P.hexf("#F0A24E"))
        pole = (0.0, cv.H + 0.12)

        def circle(d, c, rad, col, width, dash=0):
            cx, cy = cv.px(*c)
            R = rad * cv.ppu
            if not dash:
                d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=col, width=width)
                return
            n = max(12, int(2 * math.pi * rad / dash))
            for k in range(0, n, 2):
                d.arc((cx - R, cy - R, cx + R, cy + R), 360.0 * k / n, 360.0 * (k + 1) / n, fill=col, width=width)

        def draw(d):
            w1 = max(1, int(0.008 * cv.ppu))
            for rad, col, dash in ((0.42, silver, 0), (0.68, gold, 0), (0.95, silver, 0.035)):
                circle(d, pole, rad, col, w1, dash)
            px, py = cv.px(*pole)
            for a in range(195, 346, 15):
                ca, sa = math.cos(math.radians(a)), -math.sin(math.radians(a))
                for k in range(3, 26, 2):
                    r0, r1 = k * 0.05 * cv.ppu, (k + 1) * 0.05 * cv.ppu
                    d.line((px + r0 * ca, py + r0 * sa, px + r1 * ca, py + r1 * sa), fill=silver, width=1)
            # the ecliptic
            ec = (0.20, cv.H - 0.10)
            circle(d, ec, 0.66, candle, max(2, int(0.022 * cv.ppu)))
            ex, ey = cv.px(*ec)
            for k in range(12):
                a = math.radians(15 + 30 * k)
                x = ex + 0.66 * cv.ppu * math.cos(a)
                y = ey + 0.66 * cv.ppu * math.sin(a)
                r = 0.03 * cv.ppu
                d.polygon(P.star_pts(x, y, r, 4, 0.3, -90 + 45 * (k % 2)), fill=gold)
        cv.overlay(draw)
        P.stars_zones(cv, 10, (GOLD_T, GOLD_T, SILVER_T), size=(0.018, 0.04), sparse=3.0)
        for name, su, sv, size, rot in (("kasjopeja", -0.62, 0.40, 0.17, 12.0), ("labedz", 0.66, 0.36, 0.15, -10.0)):
            P.big_constellation(cv, name, su, sv, size, GOLD_T, rot)
    return f


def styles(variant="v2a"):
    hem_band = lay_band("bottom", 0.20, PLUM, GOLD_T, motif="stars", spacing=0.17)
    hem_moons = lay_band("bottom", 0.075, NAVY, GOLD_T, motif="moons", motif_col="#E3D9BF", spacing=0.13,
                         offset=0.215, lines=0, motif_size=0.5)
    torso_const = lay_big_const([("wielki_woz", 0.0, 0.50, 0.30, 10.0)]) if variant == "v2b" else (lambda cv: None)
    st = {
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
    if variant in ("v3", "v4"):
        st.update(styles_v3())
    if variant == "v4":
        st.update(styles_v4())
    return st


def lay_linen_folds():
    """v4: smooth linen (no weave, no slubs): soft vertical folds falling from the collar, gathered under the
    chain and the astrolabe, a light ridge on each and a darker valley, slow tonal variation."""
    def f(cv):
        warp = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.5), cv.rng) * 0.6
        ph = 2 * math.pi * cv.su / 0.36 + warp * 2.5
        fold = np.sin(ph) * 0.65 + np.sin(ph * 0.47 + 1.3) * 0.35
        env = 0.5 + 0.5 * P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.9), cv.rng)
        k = 1 + 0.06 * env * np.where(fold < 0, fold * 1.3, fold * 0.6)
        # a gentle shadow towards the hem (tucked under the robe) and at the open edges
        k *= 1 - 0.10 * (1 - np.clip(cv.sv / max(1e-3, 0.3 * cv.H), 0, 1))
        cv.mul(k)
    return f


def lay_elbow_slit(su_frac, sv0, sv1, width=0.075):
    """v4: the sleeve's elbow: soft crease shading round the pinch and a laced slit on the outer side showing the
    plum lining, a thin gold edge and three gold cross-laces (the sleeve is no longer a plain tube)."""
    def f(cv):
        mid = (sv0 + sv1) / 2
        crease = np.exp(-((cv.sv - mid + 0.02) / 0.06) ** 2) * 0.16 * (0.6 + 0.4 * np.sin(cv.su * 34.0))
        cv.mul(1 - crease)
        su_c = su_frac * cv.W
        plum, deep = P.rgb8(P.hexf(PLUM)), P.rgb8(P.hexf(PLUM_DARK))
        gold = P.rgb8(P.hexf(GOLD_T))
        shade = P.rgb8(P.hexf(ROBE4) * 0.45)

        def lens(scale):
            pts = []
            n = 16
            for k in range(n + 1):
                v = sv0 + (sv1 - sv0) * k / n
                w = width * scale * math.sin(math.pi * k / n) ** 0.8 / 2
                pts.append(cv.px(su_c + w, v))
            for k in range(n, -1, -1):
                v = sv0 + (sv1 - sv0) * k / n
                w = width * scale * math.sin(math.pi * k / n) ** 0.8 / 2
                pts.append(cv.px(su_c - w, v))
            return pts

        def draw(d):
            o = max(1, P.S)
            d.polygon([(x + o, y + o) for x, y in lens(1.15)], fill=shade)
            d.polygon(lens(1.0), fill=plum)
            d.polygon(lens(0.45), fill=deep)
            d.line(lens(1.0) + [lens(1.0)[0]], fill=gold, width=max(1, int(0.008 * cv.ppu)))
            for k in range(3):
                v = sv0 + (sv1 - sv0) * (0.3 + 0.2 * k)
                w = width * 0.62
                a, b = cv.px(su_c - w / 2, v - 0.02), cv.px(su_c + w / 2, v + 0.02)
                c_, e = cv.px(su_c - w / 2, v + 0.02), cv.px(su_c + w / 2, v - 0.02)
                d.line((a, b), fill=gold, width=max(1, int(0.007 * cv.ppu)))
                d.line((c_, e), fill=gold, width=max(1, int(0.007 * cv.ppu)))
        cv.overlay(draw)
    return f


def lay_glyphs(specs, col=GOLD_T):
    """v4: the stole's sigils, large and sharp (no more Orion read as an X): ("moon" | "star" | "planet", sv
    from the end in studs, size in studs). Gold thread with a dark drop shadow and a light upper edge, raised (normal map)."""
    def f(cv):
        g, light = P.rgb8(P.hexf(col)), P.rgb8(np.minimum(P.hexf(col) * 1.4, 1.0))
        shade = P.rgb8(P.hexf(col) * 0.28)
        core = P.rgb8(P.hexf("#FFF1CF"))

        def shape(d, kind, x, y, r, fill, o=0.0, inner=True):
            x, y = x + o, y + o
            if kind == "moon":
                d.polygon(P.crescent_pts(x, y, r, -35.0, inner=0.80, off=0.40), fill=fill)
            elif kind == "star":
                d.polygon(P.star_pts(x, y, r, 8, 0.40, 0), fill=fill)
                if inner:
                    d.polygon(P.star_pts(x, y, r * 0.5, 4, 0.32, -45), fill=core)
            elif kind == "planet":
                # a ringed planet: the ring's back half, the globe, the ring's front half over it (outlined)
                rb = r * 0.44
                ca, sa = math.cos(math.radians(-24)), math.sin(math.radians(-24))

                def ring_half(a0, a1):
                    po, pi_ = [], []
                    for k in range(25):
                        a = a0 + (a1 - a0) * k / 24
                        for rr, store in ((1.0, po), (0.74, pi_)):
                            ex, ey = r * rr * math.cos(a), r * rr * 0.30 * math.sin(a)
                            store.append((x + ex * ca - ey * sa, y + ex * sa + ey * ca))
                    return po + pi_[::-1]
                d.polygon(ring_half(math.pi, 2 * math.pi), fill=fill)
                d.ellipse((x - rb, y - rb, x + rb, y + rb), fill=fill)
                if inner:
                    d.ellipse((x - rb * 0.55, y - rb * 0.75, x - rb * 0.05, y - rb * 0.25), fill=light)
                    d.polygon(ring_half(0.0, math.pi), fill=fill, outline=shade)
                else:
                    d.polygon(ring_half(0.0, math.pi), fill=fill)

        def draw_shadow(d):
            for kind, svf, size in specs:
                x, y = cv.px(0.0, svf)
                shape(d, kind, x, y, size / 2 * cv.ppu, shade, o=max(1, P.S) * 1.5, inner=False)

        def draw(d):
            for kind, svf, size in specs:
                x, y = cv.px(0.0, svf)
                shape(d, kind, x, y, size / 2 * cv.ppu, g)
                if kind != "planet":
                    shape(d, kind, x - P.S * 0.6, y - P.S * 0.6, size / 2 * cv.ppu * 0.6, light, inner=False)
        cv.overlay(draw_shadow, relief=0.0)
        cv.overlay(draw, relief=1.0)
    return f


def lay_sky_map():
    """v4: the long half-cape's sky map over its whole outside: declination circles round the pole (at the neck),
    dashed meridians to the hem, the ecliptic (a bold candle-gold circle with the zodiac marks), the Great Bear,
    Cassiopeia and Lyra across the back, scattered stars and a thin gold edge."""
    def f(cv):
        gold = P.rgb8(P.hexf(GOLD_T))
        gold_d = P.rgb8(P.hexf(GOLD_T) * 0.72)
        silver = P.rgb8(P.hexf(SILVER_T) * 0.75)
        candle = P.rgb8(P.hexf("#F0A24E"))
        pole = (0.0, cv.H + 0.10)

        def circle(d, c, rad, col, width, dash=0.0):
            cx, cy = cv.px(*c)
            R = rad * cv.ppu
            if not dash:
                d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=col, width=width)
                return
            n = max(12, int(2 * math.pi * rad / dash))
            for k in range(0, n, 2):
                d.arc((cx - R, cy - R, cx + R, cy + R), 360.0 * k / n, 360.0 * (k + 1) / n, fill=col, width=width)

        def draw(d):
            w1 = max(1, int(0.009 * cv.ppu))
            for rad, col, dash in ((0.40, gold_d, 0), (0.75, gold, 0), (1.10, silver, 0.045), (1.45, gold, 0),
                                   (1.80, silver, 0.045)):
                circle(d, pole, rad, col, w1 if col == silver else max(2, int(0.014 * cv.ppu)), dash)
            px, py = cv.px(*pole)
            for a in range(190, 351, 16):
                ca, sa = math.cos(math.radians(a)), -math.sin(math.radians(a))
                for k in range(4, 40, 2):
                    r0, r1 = k * 0.05 * cv.ppu, (k + 1) * 0.05 * cv.ppu
                    d.line((px + r0 * ca, py + r0 * sa, px + r1 * ca, py + r1 * sa), fill=silver, width=1)
            ec, er = (0.12, cv.H - 0.62), 0.46
            circle(d, ec, er, candle, max(3, int(0.026 * cv.ppu)))
            ex, ey = cv.px(*ec)
            for k in range(12):
                a = math.radians(15 + 30 * k)
                x = ex + er * cv.ppu * math.cos(a)
                y = ey + er * cv.ppu * math.sin(a)
                r = 0.04 * cv.ppu
                d.polygon(P.star_pts(x, y, r, 4, 0.3, -90 + 45 * (k % 2)), fill=gold)
        cv.overlay(draw)
        P.stars_zones(cv, 10, (GOLD_T, GOLD_T, SILVER_T), size=(0.018, 0.042), sparse=4.0)
        for name, su, sv, size, rot in (("wielki_woz", -0.04, 0.36, 0.30, -6.0), ("kasjopeja", -0.36, 0.98, 0.16, 12.0),
                                        ("lira", 0.40, 0.90, 0.14, -8.0)):
            sv_ = min(sv, cv.H - 0.2)
            P.big_constellation(cv, name, su, sv_, size, GOLD_T, rot)
    return f


def styles_v4():
    """v4 (critic of v3): smooth cloths (no weave, no slubs), the robe a tone lighter than the half-cape, the
    half-cape's sky map, a tapered sleeve with a laced elbow slit, one wide plum cuff with gold embroidery and a
    thin gold edge, sigils on the stole, one hem band, a painted crystal."""
    emb = 0.7
    st = {}
    st["robe_skirt"] = dict(col=ROBE4, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.32, relief=emb, layers=[
        lay_zone_stars(10, cols=(GOLD_T, GOLD_T, SILVER_T), bottom=0.5, edges=0.2, sparse=0.8),
        lay_big_const([("wielki_woz", 0.0, 0.62, 0.40, -8.0), ("kasjopeja", ("edge", -1, 0.36), 0.58, 0.18, 4.0),
                       ("lira", ("edge", 1, 0.34), 0.62, 0.2, -8.0)]),
        lay_seams((-0.5, 0.5), ROBE4),
        lay_band("bottom", 0.19, PLUM, GOLD_T, motif="moonstar", spacing=0.17, motif_size=0.36),
        lay_band("edges", 0.085, PLUM, GOLD_T, motif="stars", spacing=0.15, motif_size=0.38)])
    st["robe_torso"] = dict(col=ROBE4, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.2, relief=emb, layers=[
        lay_zone_stars(10, cols=(GOLD_T, GOLD_T, SILVER_T), edges=0.2, sparse=0.6),
        lay_band("edges", 0.065, PLUM, GOLD_T, motif="stars", spacing=0.11, motif_size=0.36)])
    for side, su in (("Left", 0.25), ("Right", -0.25)):
        st["sleeve_" + side] = dict(col=ROBE4, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.34, relief=emb, layers=[
            lay_zone_stars(8, cols=(GOLD_T, GOLD_T, SILVER_T), size=(0.018, 0.036), sparse=0.6),
            lay_elbow_slit(su, 0.44, 0.84, width=0.11)])
    st["robe_cuff"] = dict(col=PLUM, weave=0.0, slub=0.0, mottle=0.06, relief=emb, layers=[
        lay_band("bottom", 0.15, PLUM, GOLD_T, motif="moonstar", spacing=0.11, offset=0.075, lines=0,
                 motif_size=0.34),
        lay_band("top", 0.02, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1)])
    st["lining"] = dict(col=PLUM, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.25, density=0.7)
    st["capelet"] = dict(col=CAPE4, weave=0.0, slub=0.0, mottle=0.06, fold_amount=0.30, relief=emb, layers=[
        lay_sky_map(),
        # the plum lining turned over the edges (a facing), then a thin gold edge
        lay_band("bottom", 0.075, PLUM, PLUM, motif="dots", motif_col=PLUM, lines=0, spacing=1),
        lay_band("edges", 0.07, PLUM, PLUM, motif="dots", motif_col=PLUM, lines=0, spacing=1),
        lay_band("bottom", 0.018, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1),
        lay_band("edges", 0.018, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1),
        lay_band("bottom", 0.012, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1,
                 offset=0.075),
        lay_band("edges", 0.012, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1,
                 offset=0.07)])
    glyphs = lay_glyphs([("planet", 0.25, 0.21), ("star", 0.50, 0.20), ("moon", 0.75, 0.20)])
    st["stole"] = dict(col=STOLE, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.22, relief=emb, layers=[
        lay_band("bottom", 0.06, GOLD_T, "#7A5C2C", motif="dots", motif_col="#5C4524", spacing=0.06, lines=1),
        glyphs,
        lay_band("edges", 0.024, "#C9A55A", "#7A5C2C", motif="dots", motif_col="#7A5C2C", lines=0,
                 spacing=1, motif_size=0.2)])
    st["tunic"] = dict(col=LINEN, weave=0.0, slub=0.0, mottle=0.035, relief=0.4, layers=[
        lay_linen_folds(), lay_buttons(), lay_band("top", 0.05, PLUM, GOLD_T, motif="diamonds", spacing=0.07)])
    st["tunic_collar"] = dict(col=LINEN, weave=0.0, slub=0.0, mottle=0.035, relief=0.4, layers=[
        lay_band("bottom", 0.16, PLUM, GOLD_T, motif="diamonds", spacing=0.07, offset=0.02)])
    st["tunic_skirt"] = dict(col=LINEN, weave=0.0, slub=0.0, mottle=0.035, fold_amount=0.24, relief=0.4, layers=[
        lay_linen_folds(), lay_band("bottom", 0.07, PLUM, GOLD_T, motif="diamonds", spacing=0.08)])
    st["tunic_cuff"] = dict(col=LINEN, weave=0.0, slub=0.0, mottle=0.035, fold_amount=0.3, layers=[
        lay_band("bottom", 0.04, PLUM, GOLD_T, motif="dots", spacing=0.05, lines=1)])
    st["trousers"] = dict(col=INK, weave=0.0, slub=0.0, mottle=0.06, layers=[])
    st["sash"] = dict(col=PLUM, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.3, relief=0.5, layers=[
        lay_moons_line(0.15, 0.05),
        lay_band("bottom", 0.02, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1),
        lay_band("top", 0.02, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1)])
    st["sash_end"] = dict(col=PLUM, weave=0.0, slub=0.0, mottle=0.08, layers=[
        lay_moons_line(0.16, 0.045, across=True),
        lay_band("edges", 0.02, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1),
        lay_band("bottom", 0.05, GOLD_T, "#8A6A35", motif="dots", motif_col="#8A6A35", spacing=0.03, lines=1)])
    st["knot"] = dict(col=PLUM, weave=0.0, mottle=0.12, layers=[lay_lines_v(0.05, "#3A2C44", 0.01)])
    st["collar_out"] = dict(col=ROBE4, weave=0.0, mottle=0.07, layers=[
        lay_zone_stars(16, top=0.16, sparse=1.0),
        lay_band("top", 0.03, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1)])
    st["boot_cuff"] = dict(col=PLUM, weave=0.0, slub=0.0, mottle=0.07, relief=emb, layers=[
        lay_stars(5, cols=(GOLD_T,), size=(0.015, 0.028), avoid_bottom=0.05)])
    st["collar_in"] = dict(col="#1A2238", weave=0.0, mottle=0.06, density=1.0, layers=[
        lay_star_map(),
        lay_band("top", 0.03, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1)])
    st["crystal4"] = dict(kind="crystal4", foot=0.22)
    # the dial's rim: dark bronze, but not a black wedge at the larger size; fewer ticks
    st["limb"] = dict(kind="brass", col="#4E3A22", patina=0.2, engrave=engrave_ticks(60, "#E9CF8C"), relief=0.4)
    return st


def styles_v3():
    """v3 (critic of v2b): no woven checker on the cream linen and the plum cuffs (linen slubs only), 60 % fewer
    scattered stars on the sleeves and the hem, raised gold embroidery (relief -> normal map), the stole two tones
    lighter with a 50 % wider gold edge, the half-cape's sky map, a darker astrolabe rim round a lighter dial."""
    hem_band = lay_band("bottom", 0.20, PLUM, GOLD_T, motif="stars", spacing=0.17)
    hem_moons = lay_band("bottom", 0.075, NAVY, GOLD_T, motif="moons", motif_col="#E3D9BF", spacing=0.13,
                         offset=0.215, lines=0, motif_size=0.5)
    emb = 0.7  # relief of the embroidery
    return {
        "robe_skirt": dict(col=NAVY, weave=0.0, slub=0.05, mottle=0.08, fold_amount=0.30, relief=emb, layers=[
            lay_zone_stars(10, cols=(GOLD_T, GOLD_T, SILVER_T), bottom=0.55, edges=0.2, sparse=1.0),
            lay_big_const([("wielki_woz", 0.0, 0.60, 0.40, -8.0), ("orion", ("edge", -1, 0.36), 0.56, 0.22, 4.0),
                           ("lira", ("edge", 1, 0.34), 0.62, 0.2, -8.0)]),
            lay_seams((-0.5, 0.5), NAVY),
            hem_band, hem_moons,
            lay_band("edges", 0.085, PLUM, GOLD_T, motif="stars", spacing=0.15, motif_size=0.38)]),
        "robe_torso": dict(col=NAVY, weave=0.0, slub=0.05, mottle=0.08, fold_amount=0.2, relief=emb, layers=[
            lay_zone_stars(10, cols=(GOLD_T, GOLD_T, SILVER_T), edges=0.2, sparse=0.9),
            lay_band("edges", 0.065, PLUM, GOLD_T, motif="stars", spacing=0.11, motif_size=0.36)]),
        "sleeve": dict(col=NAVY, weave=0.0, slub=0.05, mottle=0.08, fold_amount=0.3, relief=emb, layers=[
            lay_zone_stars(10, cols=(GOLD_T, GOLD_T, SILVER_T), size=(0.018, 0.04), bottom=0.3, sparse=0.9),
            lay_elbow_seam(0.45, NAVY)]),
        "robe_cuff": dict(col=PLUM, weave=0.0, slub=0.07, mottle=0.06, relief=emb, layers=[
            lay_band("bottom", 0.06, BRAID, "#6B5226", motif="dots", spacing=0.07, lines=1),
            lay_stars(6, cols=(GOLD_T,), size=(0.018, 0.03), avoid_bottom=0.07)]),
        "lining": dict(col=PLUM, weave=0.0, slub=0.06, mottle=0.08, fold_amount=0.25, density=0.7),
        "stole": dict(col=STOLE, weave=0.0, slub=0.05, mottle=0.08, fold_amount=0.22, relief=emb, layers=[
            lay_zone_stars(22, cols=(GOLD_T,), size=(0.016, 0.032), bottom=0.9),
            lay_big_const([("orion", 0.0, 0.10, 0.10, 0.0), ("lira", 0.0, 0.205, 0.075, 0.0)]),
            lay_band("bottom", 0.07, GOLD_T, "#7A5C2C", motif="stars", motif_col="#5C4524", spacing=0.09, lines=1),
            lay_band("edges", 0.027, "#C9A55A", "#7A5C2C", motif="dots", motif_col="#7A5C2C", lines=1,
                     spacing=0.05, motif_size=0.25)]),
        "stole_back": dict(col=STOLE, weave=0.0, slub=0.05, mottle=0.08, fold_amount=0.22, relief=emb, layers=[
            lay_big_const([("labedz", 0.0, 0.42, 0.085, 0.0)]),
            lay_zone_stars(22, cols=(GOLD_T,), size=(0.016, 0.03), bottom=0.25, top=0.12),
            lay_band("bottom", 0.06, GOLD_T, "#7A5C2C", motif="stars", motif_col="#5C4524", spacing=0.09, lines=1),
            lay_band("edges", 0.027, "#C9A55A", "#7A5C2C", motif="dots", motif_col="#7A5C2C", lines=1,
                     spacing=0.05, motif_size=0.25)]),
        "capelet": dict(col=SKY, weave=0.0, slub=0.04, mottle=0.07, fold_amount=0.24, relief=emb, layers=[
            lay_planisphere(),
            lay_band("bottom", 0.085, BRAID, "#5C4524", motif="stars", motif_col="#3A2A16", spacing=0.12),
            lay_band("edges", 0.05, BRAID, "#5C4524", motif="dots", motif_col="#3A2A16", spacing=0.09, lines=1)]),
        "tunic": dict(col=LINEN, weave=0.0, slub=0.07, mottle=0.05, relief=0.4, layers=[
            lay_buttons(), lay_band("top", 0.05, PLUM, GOLD_T, motif="diamonds", spacing=0.07)]),
        "tunic_collar": dict(col=LINEN, weave=0.0, slub=0.07, mottle=0.05, relief=0.4, layers=[
            lay_band("bottom", 0.16, PLUM, GOLD_T, motif="diamonds", spacing=0.07, offset=0.02)]),
        "tunic_skirt": dict(col=LINEN, weave=0.0, slub=0.07, mottle=0.06, fold_amount=0.2, relief=0.4, layers=[
            lay_band("bottom", 0.07, PLUM, GOLD_T, motif="diamonds", spacing=0.08)]),
        "tunic_cuff": dict(col=LINEN, weave=0.0, slub=0.07, mottle=0.05, fold_amount=0.3, layers=[
            lay_band("bottom", 0.04, PLUM, GOLD_T, motif="dots", spacing=0.05, lines=1)]),
        "boot_cuff": dict(col=PLUM, weave=0.0, slub=0.06, mottle=0.07, relief=emb, layers=[
            lay_stars(5, cols=(GOLD_T,), size=(0.015, 0.028), avoid_bottom=0.05),
            lay_band("bottom", 0.04, BRAID, "#5C4524", motif="dots", motif_col="#3A2A16", spacing=0.06, lines=1)]),
        "sash": dict(col=PLUM, weave=0.0, slub=0.06, mottle=0.08, fold_amount=0.3, relief=0.5, layers=[
            lay_moons_line(0.15, 0.05),
            lay_band("bottom", 0.025, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1),
            lay_band("top", 0.025, GOLD_T, GOLD_T, motif="dots", motif_col=GOLD_T, lines=0, spacing=1)]),
        # the astrolabe: a dark bronze rim (bright ticks) round a light polished dial, a bright rete
        "plate": dict(kind="brass", col="#E6CA86", patina=0.12, engrave=engrave_plate("#5A4220"), relief=-0.5),
        "limb": dict(kind="brass", col="#2E2112", patina=0.25, engrave=engrave_ticks(96, "#E9CF8C"), relief=0.4),
        "rete": dict(kind="brass", col="#E2C27C", patina=0.12),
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
        rows = [G.ring(cc, a, b, 2.2, 14 if VARIANT in ("v3", "v4") else 18) for cc, (z, a, b) in zip(c, prof)]
        rows, F = fold_rows(rows, c, [0.016, 0.006, 0.0], 7 if VARIANT in ("v3", "v4") else 9)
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
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 41 if VARIANT in ("v3", "v4") else 45, -90 + g, 270 - g))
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
        amps = [0.0, 0.006, 0.012, 0.014, 0.01, 0.0, 0, 0, 0]
        if VARIANT in ("v3", "v4"):
            # a light bell: +20 % at the cuff (0.27 -> 0.325), a pinch and deeper folds at the elbow (pivot 0.80)
            prof = [(0.14, 0.325), (0.32, 0.312), (0.52, 0.298), (0.68, 0.284), (0.80, 0.266), (0.92, 0.274),
                    (1.08, 0.276), (1.24, 0.280), (1.42, 0.276), (1.54, 0.232), (1.62, 0.15)]
            amps = [0.004, 0.010, 0.014, 0.016, 0.006, 0.014, 0.010, 0.0, 0, 0, 0]
        if VARIANT == "v4":
            # v4: tapered, not a tube: 25 % narrower at the wrist than v3 (0.325 -> 0.244), a soft fullness over
            # the forearm and above the elbow, a pinch and a deep fold at the elbow (pivot 0.80), a slimmer cap
            prof = [(0.14, 0.244), (0.30, 0.258), (0.48, 0.276), (0.64, 0.284), (0.76, 0.262), (0.84, 0.268),
                    (0.98, 0.290), (1.14, 0.288), (1.30, 0.276), (1.44, 0.258), (1.55, 0.218), (1.62, 0.14)]
            amps = [0.0, 0.006, 0.012, 0.016, 0.004, 0.022, 0.016, 0.010, 0.0, 0, 0, 0]
        c = [Vector((sx * (0.985 - 0.55 * max(0.0, z - 1.37)), 0.0, z)) for z, _ in prof]
        rows = [G.ring(cc, r, r * 0.97, 2.1, 12) for cc, (z, r) in zip(c, prof)]
        rows, F = fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L2_Szata", "velvet", "sleeve_" + side if VARIANT == "v4" else "sleeve",
                         w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, Vector((sx * 0.80, 0, 1.66)))))
        # turned-back cuff: the hem rolls in (a lip under the cuff gives it thickness)
        prof = [(0.05, 0.252), (0.02, 0.290), (0.12, 0.276), (0.21, 0.262)]
        if VARIANT == "v3":
            prof = [(0.05, 0.300), (0.02, 0.352), (0.12, 0.346), (0.21, 0.338)]
        elif VARIANT == "v4":
            # v4: one wide turned-back plum cuff (0.30 high), flaring a little to its top edge
            prof = [(0.05, 0.252), (0.008, 0.282), (0.10, 0.284), (0.20, 0.290), (0.31, 0.300)]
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


def hull_radius(pts2, t):
    """The radius of the convex hull of 2D points pts2 along the ray from the origin at angle t (radians)."""
    import itertools  # noqa: F401
    P2 = sorted(set((round(a, 5), round(b, 5)) for a, b in pts2))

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
    d = (math.cos(t), math.sin(t))
    best = 0.0
    for k in range(len(hull)):
        a, b = hull[k], hull[(k + 1) % len(hull)]
        e = (b[0] - a[0], b[1] - a[1])
        den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-9:
            continue
        r = (a[0] * e[1] - a[1] * e[0]) / den
        s_ = (a[0] * d[1] - a[1] * d[0]) / den
        if r > 0 and -1e-6 <= s_ <= 1 + 1e-6:
            best = max(best, r)
    return best


def capelet(under):
    """v3: a short half-cape to the shoulder blades (the back read from the player's camera): it rises from the
    neckline round the standing collar, lies over the shoulders and the tops of the sleeves (the cross-section is
    the convex hull of the robe and the sleeves, so the shoulders round over the arm instead of a flat shelf), open
    in front; the hem is an arc that drops 0.15 to the middle of the back. Outside a navy sky map (planisphere,
    ecliptic), plum lining, a brass galloon along the hem and the front edges."""
    bvh = grid_bvh(under)
    C, R = 29, 6
    cy = 0.03
    rows = []
    for j in range(R):
        s_ = j / (R - 1)  # 0 = the hem, 1 = the neck
        row = []
        for i in range(C):
            f = i / (C - 1)
            t0 = lerp(-44.0, -30.0, s_)
            t = math.radians(lerp(t0, 180.0 - t0, f))
            back = max(0.0, math.sin(t))
            z_hem = 1.30 - 0.15 * back ** 1.4 + 0.02 * max(0.0, -math.sin(t))
            z = lerp(z_hem, 1.87, s_ ** 0.8)
            row.append((t, z))
        rows.append(row)
    # radius per point: the hull of the outer surfaces hit by rays from outside at that height
    out = []
    folds = []
    for j, row in enumerate(rows):
        s_ = j / (R - 1)
        pts = []
        for i, (t, z) in enumerate(row):
            hits = []
            for a in range(0, 360, 8):
                ar = math.radians(a)
                o = Vector((3.0 * math.cos(ar), cy + 3.0 * math.sin(ar), z))
                h = bvh.ray_cast(o, Vector((-math.cos(ar), -math.sin(ar), 0)), 3.5)
                if h[0] is not None:
                    hits.append((h[0].x, h[0].y - cy))
            if len(hits) < 3:
                hits = [(0.5 * math.cos(math.radians(a)), 0.4 * math.sin(math.radians(a))) for a in range(0, 360, 30)]
            margin = lerp(0.075, 0.04, s_)
            r = hull_radius(hits, t) + margin
            pts.append(Vector((r * math.cos(t), cy + r * math.sin(t), z)))
        out.append(pts)
    cents = [Vector((0, cy, sum(q.z for q in r) / len(r))) for r in out]
    out, F = fold_rows(out, cents, [0.026, 0.018, 0.008, 0.0, 0.0, 0.0], 13, phase=0.3, edge_fade=0.05,
                       closed=False)
    # the hem waves with the folds
    for i, q in enumerate(out[0]):
        q.z += 0.02 * F[0][i]
    wt = w_shoulders(0.55, z0=1.80, z1=1.40, x0=0.70, x1=1.10)
    pcs = [Piece("capelet", "L3_Wierzch", "velvet", "capelet", wt, rows=out, closed=False, fold=F,
                 double={"thick": 0.024, "style": "lining", "slot": "silk", "density": 0.45},
                 inside=Vector((0, cy, 1.45)))]
    hem = out[0]
    path = [out[j][0] for j in range(R - 2, 0, -1)] + hem + [out[j][-1] for j in range(1, R - 1)]
    path = [q + (q - Vector((0, cy, q.z))).normalized() * 0.008 for q in path]
    pcs.append(Piece("capelet_galloon", "L3_Wierzch", "metal", "brass", wt,
                     rows=G.tube_rows(path, 0.026, 3, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, cy, 1.4))))
    return pcs


def capelet_v4(under_all, under_trunk):
    """v4: a long half-cape to the hips (about twice v3's), darker than the robe, its whole outside a gold sky map,
    plum lining. It no longer folds over the shoulders: from the clasps at the collar its side edges run over the
    tops of the shoulders and down behind the arms (|x| <= 0.8 below the shoulders, out of the arms' swing), so the
    back reads as a wide yoke narrowing to the hips and the front loses the shoulder shelf. Below the shoulder blades
    it hangs (never goes back in towards the waist) and stands a little off the robe at the hem, showing the lining
    from the side. The hem is an arc: lowest (z 0.32) at the middle of the back."""
    bvh_all, bvh_trunk = grid_bvh(under_all), grid_bvh(under_trunk)
    C, R = 25, 10
    cy = 0.03

    def hull_r(bvh, z, t):
        hits = []
        for a in range(0, 360, 8):
            ar = math.radians(a)
            o = Vector((3.0 * math.cos(ar), cy + 3.0 * math.sin(ar), z))
            h = bvh.ray_cast(o, Vector((-math.cos(ar), -math.sin(ar), 0)), 3.5)
            if h[0] is not None:
                hits.append((h[0].x, h[0].y - cy))
        if len(hits) < 3:
            return 0.6
        return hull_radius(hits, t)

    rows = []
    for j in range(R - 1, -1, -1):  # from the neck down (the hanging needs the row above)
        s_ = j / (R - 1)  # 0 = the hem, 1 = the neck
        ta = interp(s_, [0.0, 0.55, 0.70, 0.84, 1.0], [24.0, 24.0, 14.0, -6.0, -30.0])
        zc = lerp(0.05, 1.86, s_ ** 0.9)
        if zc < 1.40:
            # below the shoulders the side edges sit at |x| = xw (out of the arms' swing): find that angle
            xw = interp(zc, [0.0, 0.8, 1.2, 1.40], [0.70, 0.70, 0.72, 0.84])
            lo_, hi_ = 0.0, 80.0
            for _ in range(18):
                mid = (lo_ + hi_) / 2
                rr = hull_r(bvh_trunk, zc, math.radians(mid)) + lerp(0.05, 0.034, s_)
                if rr * math.cos(math.radians(mid)) > xw:
                    lo_ = mid
                else:
                    hi_ = mid
            ta = max(ta, (lo_ + hi_) / 2)
        row = []
        for i in range(C):
            f = i / (C - 1)
            e = abs(2 * f - 1)
            t = math.radians(lerp(ta, 180.0 - ta, f))
            z_hem = 0.05 + 0.28 * e ** 1.6
            z_top = 1.86 - 0.05 * e ** 2
            z = lerp(z_hem, z_top, s_ ** 0.9)
            k_all = ss(1.28, 1.46, z)
            r = hull_r(bvh_trunk, z, t) * (1 - k_all) + hull_r(bvh_all, z, t) * k_all if 0 < k_all < 1 else \
                hull_r(bvh_all if k_all >= 1 else bvh_trunk, z, t)
            r += lerp(0.05, 0.034, s_)
            p = Vector((r * math.cos(t), cy + r * math.sin(t), z))
            if rows and z < 1.5:
                above = rows[-1][i]
                p.y = max(p.y, above.y - 0.012)  # it hangs from the shoulder blades
                p.y += 0.09 * (1 - s_) ** 1.5 * max(0.0, math.sin(t))  # and stands off at the hem
            xmax = interp(z, [0.0, 0.8, 1.2, 1.40, 1.56], [0.72, 0.72, 0.74, 0.90, 1.4])
            if abs(p.x) > xmax:
                p.x = math.copysign(xmax, p.x)
            row.append(p)
        rows.append(row)
    rows = rows[::-1]  # ascending
    cents = [Vector((0, cy, sum(q.z for q in r_) / len(r_))) for r_ in rows]
    amps = [0.036, 0.034, 0.030, 0.025, 0.019, 0.012, 0.006, 0.0, 0.0, 0.0]
    rows, F = fold_rows(rows, cents, amps, 21, phase=0.3, edge_fade=0.06, closed=False)
    for i, q in enumerate(rows[0]):
        q.z += 0.03 * F[0][i]

    def torso(p):
        up = ss(0.20, 0.70, p.z)
        return {"UpperTorso": up, "LowerTorso": 1 - up} if up < 1 else {"UpperTorso": 1.0}
    wt = w_shoulders(0.55, z0=1.80, z1=1.40, x0=0.70, x1=1.10, base=torso)
    pcs = [Piece("capelet", "L3_Wierzch", "velvet", "capelet", wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.024, "style": "lining", "slot": "silk", "density": 0.45},
                 inside=Vector((0, cy, 1.2)))]
    hem = rows[0]
    path = [rows[j][0] for j in range(R - 2, 0, -1)] + hem + [rows[j][-1] for j in range(1, R - 1)]
    path = [q + (q - Vector((0, cy, q.z))).normalized() * 0.006 for q in path]
    pcs.append(Piece("capelet_galloon", "L3_Wierzch", "metal", "brass", wt,
                     rows=G.tube_rows(path, 0.011, 3, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, cy, 1.2))))
    return pcs


def stole_back(under, top):
    """v3: the stole's back drop: a strip from the back of the neck down over the half-cape to below its hem
    (~0.8 studs, the Swan embroidered on it), gold fringe and a tassel; a brass star where it leaves the neck."""
    bvh = grid_bvh(under)
    cs = []
    y_prev = None
    # it runs on below the cape's hem to just above the belt (~0.45 studs of the stole visible under the cape)
    for z in (top.z - 0.02, 1.70, 1.55, 1.40, 1.27, 1.16, 1.06, 0.96, 0.86, 0.76):
        h = bvh.ray_cast(Vector((0, 3.0, z)), Vector((0, -1, 0)), 6.0)
        y = (h[0].y if h[0] is not None else 0.5) + 0.03
        if y_prev is not None and z < 1.45:
            y = max(y, y_prev - 0.02)  # it hangs: below the cape's hem it does not go back in
        y_prev = y
        cs.append(Vector((0, y, z)))
    cs = cs[::-1]
    rows, folds = [], []
    L = len(cs)
    for k, c in enumerate(cs):
        tg = (cs[min(k + 1, L - 1)] - cs[max(k - 1, 0)]).normalized()
        n = Vector((0, 1, 0))
        n = (n - tg * n.dot(tg)).normalized()
        across = tg.cross(n).normalized()
        w = interp(c.z, [0.95, 1.3, 1.85], [0.32, 0.30, 0.23])
        hang = ss(1.25, 1.0, c.z)
        rows.append([c - across * (w / 2) - n * 0.004, c - across * (w / 4) + n * 0.008, c + n * 0.011,
                     c + across * (w / 4) + n * 0.008, c + across * (w / 2) - n * 0.004])
        folds.append([0.0, 0.5 * hang, -0.3 * hang, 0.5 * hang, 0.0])
    wt = w_fixed({"UpperTorso": 1.0})
    pcs = [Piece("stole_back", "L3_Wierzch", "velvet", "stole_back", wt, rows=rows, closed=False, fold=folds,
                 double={"thick": 0.026, "style": "lining", "slot": "silk", "density": 0.4},
                 inside=cs[L // 2] + Vector((0, -0.3, 0)))]
    e = rows[0]
    fr = [[q + Vector((0, 0, -0.09)) for q in e], [q.copy() for q in e]]
    pcs.append(Piece("stole_back_fringe", "L3_Wierzch", "thread", "fringe", wt, rows=fr, closed=False,
                     double={"thick": 0.012, "style": "fringe", "slot": "thread", "density": 0.5},
                     inside=e[2] + Vector((0, -0.3, -0.05))))
    tp = e[2] + Vector((0, 0.01, -0.09))
    trows = G.lathe(tp, Z, [(0.05, -0.15), (0.044, -0.09), (0.022, -0.04), (0.032, -0.028), (0.032, -0.004),
                            (0.014, 0.0)], 6 if VARIANT in ("v3", "v4") else 8)
    pcs.append(Piece("stole_back_tassel", "L3_Wierzch", "thread", "tassel", wt, rows=trows, closed=True,
                     caps=(tp - Z * 0.155, tp + Z * 0.01), uvmode="norm", share="tassel"))
    sc = rows[-2][2] + Vector((0, 0.02, 0))
    pcs += star_clasp(sc, Vector((0, 1, 0.25)), 0.085, "stole_back_star", layer="L3_Wierzch")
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
                                     (0.032, -0.004), (0.014, 0.0)], 6 if VARIANT in ("v3", "v4") else 8)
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
                               (0.016, 0.0)], 8 if VARIANT in ("v3", "v4") else 10)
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
    if VARIANT == "v4":  # v4: lower, under the long half-cape's hem, on a leather tab from the belt
        T, Bt = Vector((-0.64, 0.55, 0.02)), Vector((-0.72, 0.68, -0.70))
        top = belt_pt(126.0, 0.012)
        mid = (top + T) / 2 + Vector((0, 0.02, 0))
        axs = (top - T).normalized()
        rot = Matrix((Z.cross(axs).normalized() if abs(axs.z) < 0.99 else X, (axs.cross(Z.cross(axs))).normalized()
                      if abs(axs.z) < 0.99 else Y, axs)).transposed()
        v, f = G.rounded_box(mid, (0.07, 0.016, (top - T).length + 0.08), 0.005, rot=rot)
        pcs.append(Piece("tube_tab", "L4_Pas", "leather", "belt", "LowerTorso", verts=v, faces=f, inside=mid))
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
    tip_y, tip_z = -0.818, 0.30
    if VARIANT in ("v3", "v4"):
        # v3: a straight toe (no curl), 0.06 shorter: it no longer peeps out under the hem in profile
        BF = [(0.41, 0.170, 0.40, 0.05, 2.4), (0.33, 0.225, 0.50, 0.0, 2.8), (0.18, 0.258, 0.56, -0.006, 3.0),
              (-0.08, 0.272, 0.47, -0.006, 3.2), (-0.32, 0.266, 0.32, -0.006, 3.0), (-0.48, 0.236, 0.27, -0.006, 2.7),
              (-0.60, 0.180, 0.235, -0.004, 2.4), (-0.68, 0.120, 0.205, 0.004, 2.2), (-0.73, 0.070, 0.18, 0.02, 2.0)]
        tip_y, tip_z = -0.748, 0.10
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        x = sx * 0.34
        rows = []
        for y, hw, top, bot, n in BF:
            c = Vector((x, y, g + (top + bot) / 2))
            rows.append(G.ring(c, hw, (top - bot) / 2, n, 12, u=X, v=-Z))
        tip = Vector((x, tip_y, g + tip_z))
        pcs.append(Piece("boot_" + side, "L6_Buty", "leather", "boot", w_foot(side), rows=rows, closed=True,
                         caps=(Vector((x, 0.445, g + 0.22)), tip), inside=Vector((x, 0, g + 0.25))))
        bead = gem(tip + (Vector((0, 0.03, 0.07)) if VARIANT in ("v3", "v4") else Vector((0, -0.004, 0.012))),
                   Vector((0, -0.7, 1)), 0.03, "boot_bead_" + side,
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
        rows = [G.ring(Vector((x, 0.03, z)), a, b, 2.1, 15 if VARIANT in ("v3", "v4") else 18) for z, a, b in prof]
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
        if VARIANT in ("v3", "v4"):  # over the sleeve's bell (0.31 at 0.3 .. 0.30 at 0.5): a wide band gathering it
            prof = [(z, a + 0.064 - 0.03 * (z - 0.28), b + 0.064 - 0.03 * (z - 0.28)) for z, a, b in prof]
        rows = [G.ring(Vector((sx * 0.99, 0, z)), a, b, 2.2, 12 if VARIANT in ("v3", "v4") else 18) for z, a, b in prof]
        if VARIANT != "v4":  # v4: no brass band on the sleeve (only the cuff's thin gold edge: fewer stripes)
            pcs.append(Piece("bracer_" + side, "L5_Ozdoby", "metal", "bracer", side + "LowerArm", rows=rows,
                             closed=True, inside=Vector((sx * 0.99, 0, 0.40))))
        # a ring on the hand with a crystal (hand: wrist 0.08, mitten 0.12 x 0.20)
        z = -0.20 if sx > 0 else -0.26
        path = []
        nq = 10 if VARIANT in ("v3", "v4") else 16  # v3: budget (a finger ring, small from any camera)
        for q in range(nq):
            a = 2 * math.pi * q / nq
            px, py = G.se(a, 0.134, 0.222, 2.4)
            path.append(Vector((sx * 0.997 + px, -0.015 + py, z)))
        pcs.append(Piece("ring_" + side, "L5_Ozdoby", "metal", "brass", side + "Hand",
                         rows=G.tube_rows(path, 0.016, 3 if VARIANT in ("v3", "v4") else 4), closed=True, uvmode="norm",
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
    C = Vector((0, -0.64, 1.12)) if VARIANT == "v4" else Vector((0, -0.60, 1.03))
    W = "UpperTorso"
    RB = "rete" if VARIANT in ("v3", "v4") else "brass"  # v3: a bright rete over the light dial, inside the dark rim
    prof = [(0.20, -0.03), (0.315, -0.025), (0.315, 0.02), (0.262, 0.026), (0.17, 0.028), (0.08, 0.030)]
    rows = G.lathe(C, f, prof, 24)
    pcs.append(Piece("astro_plate", "L5_Ozdoby", "metal", "plate", W, rows=rows, closed=True, uvmode="norm",
                     caps=(C - f * 0.03, C + f * 0.03)))

    def circle(c, rad, n):
        return [c + (r * math.cos(2 * math.pi * k / n) + up * math.sin(2 * math.pi * k / n)) * rad for k in range(n)]

    # v3: the rim is blackened bronze (a matte slot, so it stays dark under the key light) round the light dial
    pcs.append(Piece("astro_limb", "L5_Ozdoby", "leather" if VARIANT in ("v3", "v4") else "metal", "limb", W,
                     rows=G.tube_rows(circle(C + f * 0.004, 0.335, 24), 0.038, 5), closed=True, uvmode="norm",
                     inside=C))
    rc = C + up * 0.05 + f * 0.045
    pcs.append(Piece("astro_rete", "L5_Ozdoby", "metal", RB, W,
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
        pcs.append(Piece(f"astro_pointer_{k}", "L5_Ozdoby", "metal", RB, W, verts=v, faces=fc, inside=rc))
    v, fc = G.rounded_box(C + f * 0.062, (0.66, 0.018, 0.048), 0.006, rot=rot @ Matrix.Rotation(math.radians(35), 3, "Y"))
    pcs.append(Piece("astro_rule", "L5_Ozdoby", "metal", RB, W, verts=v, faces=fc, inside=C))
    hub = C + f * 0.06
    pcs.append(Piece("astro_hub", "L5_Ozdoby", "metal", RB, W,
                     rows=G.tube_rows(circle(hub, 0.085, 12), 0.017, 3), closed=True, uvmode="norm", inside=hub))
    if VARIANT == "v4":
        # v4: no emission in Roblox: a modelled faceted crystal dome in a brass cup, its gradient painted (amber
        # #FFB35C core, a pale glint, brass at the foot); glossy (MR) so it catches the light by itself
        grows = G.lathe(C + f * 0.02, f, [(0.112, 0.0), (0.118, 0.022), (0.100, 0.026), (0.104, 0.05),
                                         (0.090, 0.085), (0.062, 0.115), (0.026, 0.135)], 8, phase=22.5)
        pcs.append(Piece("astro_crystal", "L5_Ozdoby", "crystal", "crystal4", W, rows=grows, closed=True,
                         uvmode="norm", caps=(C + f * 0.015, C + f * 0.142)))
    else:
        grows = G.lathe(C + f * 0.03, f, [(0.088, 0.0), (0.094, 0.035), (0.074, 0.08), (0.034, 0.112)], 10)
        pcs.append(Piece("astro_crystal", "L5_Ozdoby", "crystal", "crystal", W, rows=grows, closed=True,
                         uvmode="norm", caps=(C + f * 0.025, C + f * 0.125)))
    # throne: knob + ring at the top
    kn = C + up * 0.36
    pcs.append(Piece("astro_knob", "L5_Ozdoby", "metal", RB, W,
                     rows=G.lathe(kn - up * 0.03, up, [(0.03, 0.0), (0.045, 0.025), (0.03, 0.05)], 8),
                     closed=True, uvmode="norm", caps=(kn - up * 0.035, kn + up * 0.055), share="knobs"))
    tc = C + up * 0.445
    path = [tc + (up * math.cos(2 * math.pi * k / 12) + f * math.sin(2 * math.pi * k / 12)) * 0.05 for k in range(12)]
    pcs.append(Piece("astro_shackle", "L5_Ozdoby", "metal", RB, W, rows=G.tube_rows(path, 0.014, 4),
                     closed=True, uvmode="norm", inside=tc, share="rings"))
    k = ASTRO_SCALE * (1.2 if VARIANT == "v4" else 1.0)  # v4: the dial another +20 %
    scale_pieces(pcs, C, k)
    global CRYSTAL_GLOW
    CRYSTAL_GLOW = C + f * (0.125 * k + 0.12)
    return pcs, C + (tc + up * 0.05 - C) * k


def clasps_and_chains(left, right, throne, normal_l, normal_r, between=True):
    pcs = []
    LINK = 0.115 if VARIANT in ("v3", "v4") else 0.085  # v3: fewer, larger links (budget; they read better from afar)
    pcs += star_clasp(left, normal_l, 0.095, "clasp_L")
    pcs += star_clasp(right, normal_r, 0.095, "clasp_R")
    pcs += chain_links(left + Vector((0, -0.02, -0.04)), throne, Vector((0.03 * (-1 if left.x > 0 else 1), -0.04,
                                                                        -0.05)), name="astrochain_L", link=LINK)
    pcs += chain_links(right + Vector((0, -0.02, -0.04)), throne, Vector((0.03, -0.04, -0.05)), name="astrochain_R",
                       link=LINK)
    if between:
        pcs += chain_links(left + Vector((0, -0.01, 0.0)), right + Vector((0, -0.01, 0.0)),
                           Vector((0, -0.05, -0.10)), name="clasps_chain", link=0.055, wire=0.009)
    return pcs


def circlet(hbvh):
    rows = []
    for z, off in ((2.80, 0.018), (2.815, 0.036), (2.875, 0.036), (2.89, 0.018)):
        row = []
        c = Vector((0, 0, z))
        nc = 24 if VARIANT in ("v3", "v4") else 32
        for i in range(nc):
            t = math.radians(90 + 360 * i / nc)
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
    elif variant in ("v3", "v4"):
        col = collar(hb, z_top=2.22, flare_a=0.74, flare_b=0.64, lean=0.08, t0=-24.0, t1=204.0, rim=0.035,
                     top_wave=0.0, n_rows=4)
        pcs += col
        if variant == "v4":
            trunk = [p for p in rb + sb + col if p.kind == "grid"
                     and not p.name.startswith(("robe_cuff", "sleeve", "tube", "book"))]
            cap = capelet_v4([p for p in rb + col if p.kind == "grid" and not p.name.startswith("robe_cuff")], trunk)
        else:
            cap = capelet([p for p in rb + col if p.kind == "grid" and not p.name.startswith("robe_cuff")])
        pcs += cap
        under = [p for p in rb + sb + cap[:1] if p.kind == "grid"]
        st_pcs = stole(under)
        pcs += st_pcs
        if variant == "v3":  # v4: no back drop (the long half-cape carries the back)
            neck_back = max((q for p in st_pcs if p.name.startswith("stole_L") or p.name.startswith("stole_R")
                             for q in p.rows[-1]), key=lambda q: q.y)
            pcs += stole_back(under, neck_back)
        # the clasps pin the half-cape's front corners (v3: one row under the neck; v4: at the collar)
        top = cap[0].rows[-1] if variant == "v4" else cap[0].rows[-2]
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
    big = np.zeros((ATLAS * P.S, ATLAS * P.S, 4), np.float32)
    big[..., :3] = P.hexf(NAVY)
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
            tile = np.dstack([cv.img, cv.hgt])
            big[y:y + h, x:x + w] = tile
            # bleed: extend the rectangle's border by a few pixels (mip/bake margin)
            for b in range(1, 5 * P.S):
                if y - b >= 0:
                    big[y - b, x:x + w] = tile[0]
                if y + h - 1 + b < big.shape[0]:
                    big[y + h - 1 + b, x:x + w] = tile[-1]
            for b in range(1, 5 * P.S):
                if x - b >= 0:
                    big[max(0, y - 5 * P.S):y + h + 5 * P.S, x - b] = big[max(0, y - 5 * P.S):y + h + 5 * P.S, x]
                if x + w - 1 + b < big.shape[1]:
                    big[max(0, y - 5 * P.S):y + h + 5 * P.S, x + w - 1 + b] = \
                        big[max(0, y - 5 * P.S):y + h + 5 * P.S, x + w - 1]
    col, hgt = big[..., :3], big[..., 3]
    if np.abs(hgt).max() > 0:
        # v3: raised embroidery: light from the upper left on the soft height (a lit edge, a 1 px shadow)
        hs = blur(hgt, 1.6 * P.S / 2)
        gy, gx = np.gradient(hs)
        lit = np.clip(-(gx + gy) * 2.2, -0.45, 0.45)
        col = col * (1 + lit[..., None])
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8), "RGB").resize((ATLAS, ATLAS), Image.LANCZOS)
    h1 = np.asarray(Image.fromarray(hgt.astype(np.float32), "F").resize((ATLAS, ATLAS), Image.BILINEAR))
    return np.asarray(im, dtype=np.float32) / 255.0, h1


def blur(a, sigma):
    """Separable Gaussian blur of a 2D float array."""
    r = max(1, int(math.ceil(sigma * 3)))
    x = np.arange(-r, r + 1, dtype=np.float32)
    k = np.exp(-(x / max(1e-3, sigma)) ** 2 / 2)
    k /= k.sum()
    pad = np.pad(a, r, mode="edge")
    t = sum(k[i] * pad[r:pad.shape[0] - r, i:i + a.shape[1]] for i in range(2 * r + 1))
    tp = np.pad(t, ((r, r), (0, 0)), mode="edge")
    return sum(k[i] * tp[i:i + a.shape[0], :] for i in range(2 * r + 1))


def normal_map(h, strength=6.0):
    """Tangent-space normal map (OpenGL, +Y up the UV v) from a height array in image rows (y down)."""
    hs = blur(h, 0.9)
    gy, gx = np.gradient(hs)
    nx, ny = -gx * strength, gy * strength  # image y runs down, v runs up
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5], axis=-1)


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


def make_layer_materials(layers, atlas_img, mr_img, em_img, ao_img=None, nrm_img=None):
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
        if nrm_img is not None:
            nt_ = nt.nodes.new("ShaderNodeTexImage")
            nt_.image = nrm_img
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.uv_map = "UVMap"
            nt.links.new(nt_.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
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


def contact_shadows(pcs, objs, density, size=ATLAS):
    """v4: painted contact shadows of the chains and the astrolabe on the linen and the robe: every chain link (and
    the dial's rim) casts along the key light (from the front, above) onto the L1/L2 layers; a soft dark blob is
    drawn at the hit's UV (sigma grows with the distance). Returns a 0..1 shadow map (multiply by 1 - map)."""
    dg = bpy.context.evaluated_depsgraph_get()
    recv = []
    for ob in objs:
        if ob.name not in ("L1_Tunika", "L2_Szata"):
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        polys = [tuple(pl.vertices) for pl in me.polygons]
        uvl = me.uv_layers[0].data
        puv = [[Vector((uvl[li].uv[0], uvl[li].uv[1], 0.0)) for li in pl.loop_indices] for pl in me.polygons]
        recv.append((BVHTree.FromPolygons(vs, polys), vs, polys, puv))
        ev.to_mesh_clear()
    from mathutils.geometry import barycentric_transform, closest_point_on_tri

    def uv_at(rc, fi, q):
        _, vs, polys, puv = rc
        pv = [vs[k] for k in polys[fi]]
        best = None
        for t in range(1, len(pv) - 1):
            a, b, c = pv[0], pv[t], pv[t + 1]
            dd = (closest_point_on_tri(q, a, b, c) - q).length
            if best is None or dd < best[0]:
                best = (dd, barycentric_transform(q, a, b, c, puv[fi][0], puv[fi][t], puv[fi][t + 1]))
        return best[1]

    srcs = []  # (point, sigma studs, strength)
    for p in pcs:
        if p.name.startswith(("astrochain_", "clasps_chain", "clasp_")) and p.inside is not None:
            srcs.append((p.inside, 0.024, 0.5))
        elif p.name == "astro_limb":
            for row in p.rows[::2]:
                srcs.append((sum(row, Vector()) / len(row), 0.05, 0.3))
    sh = np.zeros((size, size), np.float32)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = Vector((0, 1, -0.5)).normalized()
    for q, sig, k in srcs:
        best = None
        for rc in recv:
            hit = rc[0].ray_cast(q, d, 0.6)
            if hit[0] is not None and (best is None or hit[3] < best[2]):
                best = (rc, hit, hit[3])
        if best is None:
            continue
        rc, hit, dist = best
        uv = uv_at(rc, hit[2], hit[0])
        cx, cy = uv.x * size, (1 - uv.y) * size
        sp = max(1.5, (sig + 0.25 * dist) * density)
        r = int(sp * 3) + 1
        x0, x1 = max(0, int(cx) - r), min(size, int(cx) + r + 1)
        y0, y1 = max(0, int(cy) - r), min(size, int(cy) + r + 1)
        if x0 >= x1 or y0 >= y1:
            continue
        g = np.exp(-(((xx[y0:y1, x0:x1] - cx) ** 2 + (yy[y0:y1, x0:x1] - cy) ** 2) / (2 * sp * sp)))
        g *= k * max(0.0, 1 - dist / 0.6)
        sh[y0:y1, x0:x1] = np.maximum(sh[y0:y1, x0:x1], g)
    print(f"  contact shadows: {len(srcs)} sources")
    return sh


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


def player_render(body, out, name, yaw_deg=-30.0, label_text=None):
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
    yaw, pitch = math.radians(yaw_deg), math.radians(35)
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
    if label_text:
        ImageDraw.Draw(im).text((12, 10), label_text, fill=(230, 226, 214))
    im.save(path)
    lclib.remove([gr, lamp])
    return path


# ---------------------------------------------------------------------------------------------------------------


def silhouette_widths(objs):
    """Rest pose, front silhouette: the outfit's full width (studs) at the shoulders (z 1.30-1.75), the waist
    (0.40-0.60) and the hem (below -1.6)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bands = {"barki": (1.30, 1.75), "talia": (0.40, 0.60), "dol": (-2.2, -1.6)}
    wmax = {k: 0.0 for k in bands}
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            q = ev.matrix_world @ v.co
            for k, (z0, z1) in bands.items():
                if z0 <= q.z <= z1:
                    wmax[k] = max(wmax[k], abs(q.x))
        ev.to_mesh_clear()
    return {k: round(2 * v, 3) for k, v in wmax.items()}


def roblox_render(body, out, mats, name):
    """A check with only what a Roblox SurfaceAppearance has: colour, normal, roughness, metalness (no emission, no
    sheen, no crystal light), a plain sun + sky: front, 3/4, back at rest and 3/4 walking."""
    for m in mats.values():
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        for l in list(bsdf.inputs["Sheen Weight"].links) + list(bsdf.inputs["Emission Color"].links):
            nt.links.remove(l)
        bsdf.inputs["Sheen Weight"].default_value = 0.0
        bsdf.inputs["Emission Strength"].default_value = 0.0
    for ob in list(bpy.data.objects):
        if ob.type == "LIGHT":
            bpy.data.objects.remove(ob, do_unlink=True)
    cam = setup_scene((340, 500), 28)
    tmp = os.path.join(out, "_t.png")
    shots = []
    for pose, v, lab in (("rest", "front", "spoczynek przod"), ("rest", "three", "spoczynek 3/4"),
                         ("rest", "back", "spoczynek tyl"), ("walk", "three", "chod 3/4")):
        body.pose(pose)
        shots.append(label(shoot(cam, v, tmp), lab))
    body.pose("rest")
    w, h = shots[0].size
    sheet = Image.new("RGB", (w * 4, h + 34), (34, 38, 48))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * w, 34))
    ImageDraw.Draw(sheet).text((10, 10), "Astrolog v4 - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez "
                               "sheen, bez swiatla krysztalu", fill=(230, 226, 214))
    path = os.path.join(out, name)
    sheet.save(path)
    return path


def check_clipping(body, objs, poses=("rest", "walk"), tol=0.012):
    """Counts outfit vertices inside the body (deformed, per pose) and prints the worst pieces. v3: a vertex is
    inside a body part when rays in 3 directions cross that part's surface an odd number of times (majority) and
    it lies deeper than tol under the surface (v2's nearest-face sign test counted false hits next to the body's
    open shells, e.g. the knee-length trouser hem)."""
    dirs = [Vector((0.31, 0.27, 0.91)).normalized(), Vector((-0.83, 0.42, -0.36)).normalized(),
            Vector((0.12, -0.95, 0.29)).normalized()]
    report = {}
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
            lo = Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
            hi = Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
            parts[name] = (BVHTree.FromBMesh(bm), lo, hi)
            bm.free()
            ev.to_mesh_clear()

        def crossings(bvh, p, d):
            n, o = 0, p.copy()
            for _ in range(16):
                hit = bvh.ray_cast(o, d, 8.0)
                if hit[0] is None:
                    break
                n += 1
                o = hit[0] + d * 1e-4
            return n

        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            ranges = [(a, int(b), int(c)) for a, b, c in (r.split(",") for r in ob["piece_ranges"].split(";"))]
            for k, v in enumerate(me.vertices):
                p = ev.matrix_world @ v.co
                for pname, (bvh, lo, hi) in parts.items():
                    if any(p[i] < lo[i] - 1e-3 or p[i] > hi[i] + 1e-3 for i in range(3)):
                        continue
                    odd = sum(crossings(bvh, p, d) % 2 for d in dirs)
                    if odd < 2:
                        continue
                    loc, nrm, _, dist = bvh.find_nearest(p, 1.0)
                    if loc is None or dist < tol:
                        continue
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
    global VARIANT, EMISSION
    VARIANT = variant
    if variant == "v3":
        EMISSION = 5.0  # v3: the crystal glows, but no longer drowns the dial
    elif variant == "v4":
        EMISSION = 0.0  # v4: Roblox layered clothing has no emissive map: the crystal is painted
        SLOT_PROPS["crystal"] = (0.12, 0.0, 0.0, 0.0)
        SLOT_PROPS["gem"] = (0.12, 0.0, 0.0, 0.0)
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
    if os.environ.get("ASTRO_RECTS"):
        for p in pcs:
            if p.rect and p.rect[2] * p.rect[3] > 3000:
                print("  RECT", p.name, [int(v) for v in p.rect], p.rect_in and [int(v) for v in p.rect_in],
                      round(p.W, 2), round(p.H, 2))
    albedo, height = paint_atlas(pcs, sty, density)
    atlas_img = to_image(f"astro_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"astro_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"astro_{variant}_mrtmp", PROP_SIZE, PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"astro_{variant}_emtmp", PROP_SIZE, PROP_SIZE, alpha=False)
    nrm_img = None
    if variant in ("v3", "v4"):
        os.makedirs(out, exist_ok=True)
        npath = os.path.join(out, f"{variant}_normal.png")
        Image.fromarray((np.clip(normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
        nrm_img = bpy.data.images.load(npath)
        nrm_img.colorspace_settings.name = "Non-Color"
    mats = make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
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
    empath = os.path.join(out, f"{variant}_emisja.png" if variant != "v4" else "_em_black.png")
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
    if variant == "v4":
        # v4: the cream linen is seen deep inside the robe's V: a lighter AO there, or it reads grey
        soft = np.zeros_like(shade, dtype=bool)
        for p in pcs:
            if p.slot == "linen" and p.rect is not None and p.name.startswith("tunic"):
                x, y, w, h = [int(v) for v in p.rect]
                soft[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = True
        shade = np.where(soft, 0.66 + 0.34 * np.clip(aoa, 0, 1) ** 0.9, shade)
    final = albedo * shade[..., None]
    if variant == "v4":
        final = final * (1 - contact_shadows(pcs, objs, density))[..., None]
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
    result = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs],
              "widths": silhouette_widths(objs)}
    print(f"[{variant}] widths {result['widths']}")
    if variant == "v4" and os.path.exists(empath):
        os.remove(empath)
    if check:
        result["clip"] = sum(result_clip.values())
        result["clip_by_pose"] = {pose: sum(v for k, v in result_clip.items() if k[0] == pose) for pose in ("rest", "walk")}
        result["clip_pieces"] = {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(result_clip.items(), key=lambda kv: -kv[1])}
    if render:
        title = ("Astrolog Zmierzchu %s - %s" % (variant, {
            "v2a": "mantolet + nizszy kolnierz-wachlarz", "v2b": "stula + wysoki stojacy kolnierz",
            "v3": "stula + kolnierz + polpeleryna z mapa nieba",
            "v4": "dluga polpeleryna z mapa nieba, szata w ksztalcie A, krysztal bez emisji"}[variant]))
        result["sheet"] = sheet_render(body, out, f"{variant}_arkusz.png", title)
        result["close"] = closeup_render(out, f"{variant}_zblizenie.png")
        if variant in ("v3", "v4"):
            result["player"] = player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                             "kamera gracza: zza plecow, 35 st., 35 studow, chod")
            result["player_front"] = player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                   "kamera gracza: z przodu, 35 st., 35 studow, chod")
        else:
            result["player"] = player_render(body, out, f"{variant}_kamera_gracza.png")
        if variant == "v4":  # last: it strips the sheen and the lights
            result["roblox"] = roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v4")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    templates = args.templates.rstrip("/") + "/"
    vs = ["v2a", "v2b"] if args.variant == "both" else [args.variant]
    for v in vs:
        r = build_variant(v, templates, args.out, render=not args.no_render, fast=args.fast)
        print(v, {k: r[k] for k in r if k not in ("pieces", "clip_pieces")})
        if v in ("v3", "v4"):
            import json
            meas = {
                "rzecz": "postac.astrolog", "wersja": v,
                "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
                "limity": {"stroj": 12000, "warstwa": 4000},
                "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000,
                "tekstury": {"atlas": f"1024 ({v}_atlas.png)", "normal": f"1024 ({v}_normal.png)",
                             "mr": f"512 ({v}_mr.png)"} | ({"emisja": "512 (v3_emisja.png)"} if v == "v3" else
                                                            {"emisja": "brak (Roblox: tylko kolor, normal, MR)"}),
                "szerokosci_studs": r["widths"],
                "materialy_na_warstwe": 1,
                "gestosc_tekseli_px_na_stud": round(r["density"], 1),
                "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz "
                                        "0.012 studa), pozy rest i walk (klatka chodu z cialo_b)",
                              "rest": r.get("clip_by_pose", {}).get("rest"),
                              "walk": r.get("clip_by_pose", {}).get("walk"),
                              "elementy": r.get("clip_pieces", {})},
            }
            with open(os.path.join(args.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
                json.dump(meas, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
