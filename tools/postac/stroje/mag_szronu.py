"""Outfit "Mag Szronu" (postac.mag_szronu): the Mage's frost robes on body B v3 (tools/postac/cialo_b.py).

Brief (Producent, R03): the signature from the player's camera (behind, above) is ice crystals on the shoulders
(irregular clusters, not symmetric spikes) plus fur trim; details: a pendant with an ice shard, crystal bracers,
silver clasps, a layered robe (under-robe + over-robe + a fur capelet / collar), a belt with buckles, vials and frost
runes, fur-topped boots. Palette: ice blue, snow white, deep navy / twilight plum + silver; one warm accent (amber
stones, copper vial caps). Unlike the Astrolog (navy + brass + stars): cold, crystal, fur, silver. No transparency
or emission in Roblox layered clothing: the crystals are painted as ice (a gradient from a deep root to a white tip,
facets, cut edges, cracks, a glint) and their glow in the game is an optional Neon core + PointLight (WPISY.md).

Layers (separate objects, each a future layered accessory or rigid part, one 1024 atlas):
  L1_Spodnia   the under-robe: a pale ice wool tunic with a silver-buttoned plastron, a calf-length skirt (frost
               hem band), fitted forearm sleeves out of the bell sleeves, navy wool trousers
  L2_Szata     the over-robe: V bodice, an ankle-length skirt open in front, bell sleeves to mid-forearm lined in
               ice silk; v1a twilight plum with a tone-on-tone snowflake damask and navy / silver frost bands,
               v1b ice blue with plum bands; frost ferns creeping up from the hem
  L3_Plaszcz   v1a: a short ice-blue capelet with an icicle-dagged hem and a frost sigil on the back;
               v1b: a long plum cloak to the calves with a big frost sigil, ice-silk lining;
               + a thick snow-fur collar with hanging tufts (ermine tails) and snow-fur cuffs on the bell sleeves
  L4_Pas       a wide navy leather belt with a silver snowflake buckle (amber stone), studs and a tongue; a slanted
               hip belt with three ice vials (copper caps) in loops and a leather pouch with a silver button
  L5_Ozdoby    the ice-shard pendant in a silver cage on a chain, two silver snowflake clasps (amber) on a chain,
               crystal bracers (silver bands with ice shards)
  L5_Krysztaly the shoulder crystals: a silver frost plate on each shoulder (fitted to the capelet) with an
               irregular cluster of hexagonal ice crystals; the left cluster bigger than the right
  L6_Buty      boots over the body's boots: leather shaft to mid-shin, a snow-fur roll at the top, a strap with a
               silver buckle

Versions (renders art/zespol/postac/mag_szronu/vN_*; the script applies the later fixes to every variant, so the
v1a / v1b / v2 renders show those versions as they were made):
  v1a  plum over-robe + short ice-blue capelet with icicle dags + fur collar, crystals on the shoulders (small)
  v1b  ice-blue over-robe + long plum cloak with a big frost sigil + a big fur collar (front reads as one pale
       colour, the cloak's front edges sit behind the arms: the clasp chain crossed the chest) -> v1a chosen
  v2   v1a + crystal clusters 1.6-1.75x (the main crystal ~1.1 stud, leaning out past the shoulders), a deeper
       ice capelet, fur painted as locks with 42 leaf-shaped tufts round the roll, enamelled frost plates and
       bracers with runes, the sigil lower and larger, a bigger pendant, the vials clear of the hand
  v3   brighter ice, bigger fur locks, frost-fern and snowflake embroidery on the capelet, the robe's back
       blend softer and its lining a darker plum (the ice lining showed as light patches at the back in the walk),
       the under-skirt without a lining and following the robe's back blend; 0 clipping in rest / walk / run
  v4   (default) critic R03 polish: shoulder crystals ~1.45x longer, 12 deg more outward lean, less back lean, the
       right cluster's main crystals as tall as the left's; clasps and belt buckle as six-armed snowflakes with a
       0.12 stud amber stone; the fur collar thinner in front, lighter under-coat, half the ermine, ragged locks;
       the robe's front panels follow the legs about half as much and have rounded corners, the lining lighter;
       the damask half as dense and a tone darker; a fold down each side of the robe

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/mag_szronu.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|v3|v4|both] [--no-render] [--fast]
     (prints triangles per layer and the clipping check in rest, walk and run)
The kit (mag_szronu_geo / _kit / _paint) is the Kapłan Świtu v4 kit (zespol/postac/kaplan_switu-v4) with silver,
fur, ice, vial painters and snowflake / icicle / rune motifs added.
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
import mag_szronu_geo as G  # noqa: E402
import mag_szronu_paint as P  # noqa: E402
import mag_szronu_kit as K  # noqa: E402
from mag_szronu_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402,F401
from mag_szronu_kit import (w_trunk, w_arm, w_leg, w_foot, w_shoulders, w_fixed, head_bvh,  # noqa: E402,F401
                            push_out_head, push_out_arms, fold_rows, gem, hull_radius, grid_bvh)

ATLAS = K.ATLAS
VARIANT = "v1a"
K.SLOTS += ["fur", "ice", "glass"]
K.SLOT_PROPS.update({
    "fur": (0.95, 0.0, 0.35, 0.0), "ice": (0.12, 0.0, 0.0, 0.0), "glass": (0.08, 0.0, 0.0, 0.0),
    "gem": (0.15, 0.0, 0.0, 0.0), "metal": (0.30, 0.95, 0.0, 0.0), "linen": (0.9, 0.0, 0.12, 0.0),
    "velvet": (0.85, 0.0, 0.7, 0.0), "silk": (0.45, 0.0, 0.45, 0.0)})

# palette: ice blue, snow white, deep navy / twilight plum, silver; amber and copper as the one warm accent
SNOW_ICE = "#C3D5E0"  # the under-robe wool (a pale ice, never pure white)
ICE = "#8FB6CC"  # ice blue (capelet v1a, robe v1b)
ICE_L = "#B9D3E1"
ICE_CAPE = "#6E9CB8"  # v2: the capelet a step deeper (the white fur and the crystals stand out on it)
ICE_D = "#4F7C9A"
ICE_SILK = "#A7C6D8"  # linings
PLUM = "#3E2F52"  # twilight plum (robe v1a, cloak v1b)
PLUM_D = "#2A1F3A"
PLUM_L = "#5A4872"
DAMASK4 = "#4D3D64"  # v4: the damask one tone darker than v3 (PLUM_L): a tonal weave, not a sweater print
LINING4 = "#3A2B4F"  # v4: the over-robe lining ~2 tones under the robe in the light (v3 PLUM_D read near black)
NAVY = "#1F2742"
NAVY_D = "#151B30"
SILVER = "#C9CED6"
SILVER_T = "#D8DEE6"  # silver thread
SILVER_D = "#8C9298"
FROST = "#E4EEF4"  # frost-fern embroidery (white-ice thread)
AMBER = "#FFB35C"
COPPER = "#B0643A"
LEATHER = "#2C2838"  # cool dark leather (belts)
BOOT = "#3A3346"
TROUSERS = "#2B3150"
CORD = SILVER_D
FUR_ROOT, FUR_MID, FUR_TIP = "#7D8FA3", "#D2DBE1", "#F4F7F8"


def pal():
    """Per-variant colours of the over-robe and the outer layer."""
    if VARIANT == "v1b":  # noqa: SIM114
        return {"robe": ICE, "robe_band": PLUM, "robe_line": SILVER_T, "damask": ICE_L, "outer": PLUM,
                "outer_band": NAVY, "outer_lining": ICE_SILK, "fern": FROST}
    return {"robe": PLUM, "robe_band": NAVY, "robe_line": SILVER_T, "damask": DAMASK4 if VARIANT == "v4" else PLUM_L,
            "outer": ICE if VARIANT == "v1a" else ICE_CAPE,
            "outer_band": NAVY, "outer_lining": ICE_SILK, "fern": FROST}


def long_cloak():
    return VARIANT == "v1b"


def v3():
    return True


def v4():
    return True


def v4s():
    """The v4 polish (critic R03): taller shoulder crystals leaning out, 6-armed amber clasps, a lighter ragged fur
    collar, a softer front flap, a tonal damask, side folds."""
    return VARIANT == "v4"


# ---------------------------------------------------------------------------------------------------------------
# robe shape (body B v3: soles at -2.223, the hem 0.12 above them); the over-robe's front opening is wider than the
# Kaplan's (SK_G) so the under-robe and the boots show

SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.08, -1.42, -1.76, -2.10]
SK_A = [0.700, 0.732, 0.772, 0.832, 0.882, 0.932, 0.979, 1.019, 1.059]
SK_B = [0.442, 0.462, 0.500, 0.550, 0.590, 0.630, 0.670, 0.708, 0.748]
SK_CY = [0.0, 0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07]
SK_G = [3.0, 7.0, 12.0, 18.0, 24.0, 29.0, 33.0, 36.0, 39.0]
SK_AMP = [0.0, 0.004, 0.012, 0.022, 0.032, 0.040, 0.047, 0.053, 0.058]
SK_N = 2.3
LOWER = 0.7  # share of the shin in the long skirts below the knee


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
# Mag Szronu painter layers


def lay_damask(col, spacing=0.24, size=0.05, relief=0.22):
    """A tone-on-tone woven damask: small snowflakes in a half-drop grid, a shade lighter than the cloth (it breaks
    the big plum / ice fields without a loud print)."""
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            ny = max(1, int(cv.H / spacing))
            for j in range(ny + 1):
                sv = (j + 0.5) * spacing
                half = cv.half_at(min(sv, cv.H))
                nx = max(1, int(2 * half / spacing))
                for i in range(nx + 1):
                    su = -half + (i + (0.5 if j % 2 else 0.0)) * (2 * half / max(1, nx))
                    x, y = cv.px(su, sv)
                    P.flake(d, x, y, size * cv.ppu, c, i + j)
        cv.overlay(draw, relief=relief)
    return f


def lay_frost_ferns(height=0.7, col=FROST, density=2.2, seed=5, alpha=150, width=0.012, sv0=0.0, relief=0.3):
    """Frost ferns creeping up the cloth from the hem band (white-ice thread): curved stems with alternate side
    branches, two levels deep, thinner and fainter towards the tips."""
    def f(cv):
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = P.rgb8(P.hexf(col))

        def branch(su, sv, ang, length, depth, wd, al):
            pts = [(su, sv)]
            a = ang
            n = 6
            for _ in range(n):
                a += r.uniform(-0.22, 0.22)
                su += math.cos(a) * length / n
                sv += math.sin(a) * length / n
                pts.append((su, sv))
            d.line([cv.px(*p) for p in pts], fill=c + (int(al),), width=max(1, int(wd * cv.ppu)))
            if depth > 0:
                for k in range(1, n):
                    for sg in (-1, 1):
                        if r.random() < 0.8:
                            bl = length * (0.46 - 0.06 * k) * r.uniform(0.7, 1.1)
                            if bl > 0.025:
                                branch(pts[k][0], pts[k][1], a + sg * r.uniform(0.75, 1.05), bl, depth - 1, wd * 0.7,
                                       al * 0.85)
        n = max(1, int(cv.W * density))
        for i in range(n):
            su = -cv.W / 2 + (i + r.uniform(0.15, 0.85)) * cv.W / n
            L = height * r.uniform(0.45, 1.0)
            branch(su, sv0, math.pi / 2 + r.uniform(-0.35, 0.35), L, 2, width, alpha)
        a = np.asarray(lay, np.float32) / 255.0
        al = a[..., 3:4]
        cv.img = cv.img * (1 - al) + a[..., :3] * al
        cv.hgt = np.maximum(cv.hgt, al[..., 0] * relief)
    return f


def lay_sigil(sv_top, r, col=SILVER_T, ground=None, rune_col=None):
    """The frost sigil on the back: a disc (optional ground), a double ring with twelve frost runes between the
    rings, a big six-armed snowflake inside, six small snowflakes round the outside."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        rc = P.rgb8(P.hexf(rune_col or col))

        def draw(d):
            x, y = cv.px(0.0, cv.H - sv_top)
            R = r * cv.ppu
            if ground:
                g = P.rgb8(P.hexf(ground))
                d.ellipse((x - R * 1.06, y - R * 1.06, x + R * 1.06, y + R * 1.06), fill=g)
            w = max(2, int(0.02 * cv.ppu))
            for rr in (1.0, 0.80):
                d.ellipse((x - R * rr, y - R * rr, x + R * rr, y + R * rr), outline=c, width=w)
            for k in range(12):
                a = 2 * math.pi * k / 12 - math.pi / 2
                P.rune(d, x + math.cos(a) * R * 0.9, y + math.sin(a) * R * 0.9, R * 0.075, rc, k)
            P.flake(d, x, y, R * 0.70, c, 0, width=max(2, int(0.026 * cv.ppu)))
            for k in range(6):
                a = 2 * math.pi * k / 6 - math.pi / 2 + math.pi / 6
                P.flake(d, x + math.cos(a) * R * 1.24, y + math.sin(a) * R * 1.24, R * 0.13, c, k)
        cv.overlay(draw, relief=0.9)
    return f


def lay_buttons(col=SILVER, n=6, top=0.92, bottom=0.30, line=None):
    def f(cv):
        def draw(d):
            for s in (-0.04, 0.04):
                pts = [cv.px(s, cv.H * v) for v in (0.0, 1.0)]
                d.line(pts, fill=P.rgb8(P.hexf(line or SILVER_D)), width=max(1, int(0.008 * cv.ppu)))
            for k in range(n):
                sv = cv.H * (bottom + (top - bottom) * k / max(1, n - 1))
                x, y = cv.px(0, sv)
                r = 0.026 * cv.ppu
                d.ellipse((x - r * 1.2, y - r * 1.2, x + r * 1.2, y + r * 1.2), fill=P.rgb8(P.hexf("#2A3040")))
                d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(col)))
                d.ellipse((x - r * .45, y - r * .6, x, y - r * .1), fill=P.rgb8(P.hexf("#F4F8FC")))
        cv.overlay(draw, relief=0.6)
    return f


def lay_flakes_scatter(col, density=6.0, size=(0.025, 0.05), top=0.0, bottom=0.0, seed=3, relief=0.5):
    """Small embroidered snowflakes scattered (more near the bottom)."""
    def f(cv):
        r = random.Random(seed)
        c = P.rgb8(P.hexf(col))

        def draw(d):
            n = int(cv.W * cv.H * density)
            for k in range(n):
                sv = bottom + (cv.H - top - bottom) * (r.random() ** 1.6)
                half = cv.half_at(sv)
                su = r.uniform(-half * 0.95, half * 0.95)
                x, y = cv.px(su, sv)
                P.flake(d, x, y, r.uniform(*size) * cv.ppu, c, k)
        cv.overlay(draw, relief=relief)
    return f


def engrave_frost(col="#3A4150", n=14):
    """Engraved frost on the shoulder plates: cracks radiating from the centre with forks, small flakes."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        r = cv.rand

        def draw(d):
            for k in range(n):
                x = (k + r.uniform(0.2, 0.8)) * cv.w / n
                pts = [(x, cv.h)]
                y = cv.h
                while y > cv.h * 0.12:
                    y -= r.uniform(0.04, 0.08) * cv.h
                    x += r.uniform(-0.02, 0.02) * cv.w
                    pts.append((x, y))
                d.line(pts, fill=c, width=max(1, int(0.006 * cv.ppu)))
                if k % 3 == 0:
                    xx, yy = pts[len(pts) // 2]
                    P.flake(d, xx, yy, 0.035 * cv.ppu, c, k)
        cv.overlay(draw, relief=-0.5)
    return f


def engrave_links(col="#2A2F3A"):
    """Chain links painted on a thin tube: dark gaps across it every ~0.045 studs, alternate links turned."""
    def f(cv):
        n = max(4, int(cv.H / 0.045))
        k = np.floor(cv.V * n)
        fr = cv.V * n - k
        gap = np.exp(-((fr - 0.5) / 0.12) ** 2)
        turned = np.where(k % 2 == 0, 1.12, 0.86)
        cv.mul(turned * (1 - 0.7 * gap))
    return f


def engrave_plate():
    """The frost plate (rows from the rim to the top): a bright rolled silver rim, then a navy-to-ice enamel field
    with silver frost veins running to the centre and a small silver snowflake boss."""
    def f(cv):
        v = cv.V
        t = np.clip((v - 0.30) / 0.70, 0, 1)
        en = P.hexf(NAVY) * (1 - t[..., None]) + P.hexf(ICE_D) * t[..., None]
        m = (v > 0.30)[..., None]
        cv.img = np.where(m, en * (0.9 + 0.15 * P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), cv.rng))[..., None],
                          cv.img)
        c = P.rgb8(P.hexf(SILVER_T))
        r = cv.rand

        def draw(d):
            for k in range(14):
                x = (k + 0.5) * cv.w / 14
                pts, xx = [], x
                for j in range(8):
                    yy = cv.h * (0.70 - 0.68 * j / 7)
                    pts.append((xx, yy))
                    xx += r.uniform(-0.012, 0.012) * cv.w
                d.line(pts, fill=c, width=max(1, int(0.008 * cv.ppu)))
                if k % 2 == 0:
                    xm, ym = pts[3]
                    d.line((xm, ym, xm + 0.03 * cv.w, ym - 0.06 * cv.h), fill=c, width=max(1, int(0.006 * cv.ppu)))
                    d.line((xm, ym, xm - 0.03 * cv.w, ym - 0.06 * cv.h), fill=c, width=max(1, int(0.006 * cv.ppu)))
            d.line((0, cv.h * 0.70, cv.w, cv.h * 0.70), fill=c, width=max(2, int(0.014 * cv.ppu)))
        cv.overlay(draw, relief=0.6)
    return f


def engrave_bracer():
    """The bracer (rows up the forearm): silver rims, an ice-blue enamel band with silver frost runes between."""
    def f(cv):
        v = cv.V
        m = ((v > 0.18) & (v < 0.82))[..., None]
        en = P.hexf(ICE_D) * (0.85 + 0.25 * np.sin(np.clip((v - 0.18) / 0.64, 0, 1) * math.pi))[..., None]
        cv.img = np.where(m, en, cv.img)
        c = P.rgb8(P.hexf(SILVER_T))

        def draw(d):
            for y in (0.18, 0.82):
                d.line((0, cv.h * (1 - y), cv.w, cv.h * (1 - y)), fill=c, width=max(2, int(0.012 * cv.ppu)))
            n = 10
            for k in range(n):
                P.rune(d, (k + 0.5) * cv.w / n, cv.h * 0.5, cv.h * 0.2, c, k)
        cv.overlay(draw, relief=0.6)
    return f


def dsp(spacing):
    """v4: the damask half as dense (spacing x sqrt 2)."""
    return spacing * (1.414 if v4s() else 1.0)


def styles(variant):
    pl = pal()
    emb = 0.6
    st = {}
    cap = lay_highlight_cap(0.90)
    st["under_torso"] = dict(col=SNOW_ICE, weave=0.0, slub=0.04, mottle=0.04, relief=0.4, ridge=0.3, layers=[
        lay_linen_folds(0.3, 0.05), lay_flakes_scatter(ICE_D, 3.0, (0.02, 0.035), seed=11),
        lay_buttons(),
        lay_band("top", 0.06, NAVY, SILVER_T, motif="rune", motif_col=SILVER_T, spacing=0.08), cap])
    st["under_skirt"] = dict(col=SNOW_ICE, weave=0.0, slub=0.04, mottle=0.04, fold_amount=0.24, relief=0.5,
                             ridge=0.3, layers=[
        lay_linen_folds(0.26, 0.06), lay_wear(0.08, 0.2),
        lay_frost_ferns(0.42, ICE_D, 2.4, 21, 120, 0.010, 0.17),
        lay_band("bottom", 0.15, ICE_D, SILVER_T, motif="flake", motif_col=SILVER_T, spacing=0.17,
                 motif_size=0.40, offset=0.015),
        lay_band("bottom", 0.015, SILVER, SILVER, motif="dots", motif_col=SILVER, lines=0, spacing=1),
        lay_sewn_seams((-0.5, 0.0, 0.5)), lay_creases(7, 0.3, 5, 0.09), lay_hem_wear(0.4, 0.05, 9),
        lay_band_shadows([(0.0, 0.165)]), cap])
    st["under_sleeve"] = dict(col=SNOW_ICE, weave=0.0, slub=0.04, mottle=0.04, fold_amount=0.3, ridge=0.3,
                              relief=0.5, layers=[
        lay_linen_folds(0.2, 0.05),
        lay_band("bottom", 0.07, ICE_D, SILVER_T, motif="rune", motif_col=SILVER_T, spacing=0.06, lines=2), cap])
    st["trousers"] = dict(col=TROUSERS, weave=0.04, weave_period=0.03, slub=0.0, mottle=0.07, layers=[
        lay_sewn_seams((0.0,), 0.8, 1.08)])
    # v3: the over-robe skirt's lining a shade darker than the robe (the lining's faces cross the cloth at the back
    # in the walk / run, where an ice lining showed as light patches)
    st["lining_robe"] = dict(col=(LINING4 if v4s() else PLUM_D) if VARIANT != "v1b" else ICE_D, weave=0.0, slub=0.0, mottle=0.05,
                             fold_amount=0.18, density=0.4, edge_light=0.0)
    st["lining_ice"] = dict(col=ICE_SILK, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.18, density=0.5,
                            edge_light=0.0)
    robe_edge = [lay_band("edges", 0.085, pl["robe_band"], SILVER_T, motif="rune", motif_col=SILVER_T, spacing=0.10,
                          motif_size=0.36),
                 lay_band("edges", 0.016, SILVER, SILVER, motif="dots", motif_col=SILVER, lines=0, spacing=1)]
    st["robe_torso"] = dict(col=pl["robe"], weave=0.0, slub=0.03, mottle=0.06, fold_amount=0.2, relief=emb,
                            ridge=0.5, layers=[
        lay_linen_folds(0.4, 0.05), lay_damask(pl["damask"], dsp(0.2), 0.04), lay_sewn_seams((-0.45, 0.45), 0.8, 1.1)]
        + ([lay_side_fold((-0.45, 0.45), top_frac=0.24)] if v4s() else [])
        + robe_edge + [lay_band_shadows([], edges=0.10), cap])
    st["robe_skirt"] = dict(col=pl["robe"], weave=0.0, slub=0.03, mottle=0.06, fold_amount=0.32, relief=emb,
                            ridge=0.5, layers=[
        lay_linen_folds(0.42, 0.05), lay_damask(pl["damask"], dsp(0.24), 0.045),
        lay_frost_ferns(0.85, pl["fern"], 2.0, 7, 140, 0.013, 0.30),
        lay_wear(0.10, 0.3),
        lay_band("bottom", 0.20, pl["robe_band"], SILVER_T, motif="flake", motif_col=SILVER_T, spacing=0.2,
                 motif_size=0.40, offset=0.025),
        lay_band("bottom", 0.025, SILVER, SILVER, motif="dots", motif_col=SILVER_D, lines=0, spacing=0.05),
        lay_band("bottom", 0.07, pl["robe"], SILVER_T, motif="icicle", motif_col=SILVER_T, spacing=0.06, lines=0,
                 motif_size=0.40, offset=0.225),
        lay_sewn_seams((-0.62, -0.18, 0.18, 0.62), 0.8, 1.1), lay_creases(9, 0.4, 3, 0.14), lay_hem_wear(0.5, 0.07, 7)]
        + ([lay_side_fold((-0.62, 0.62), top_frac=0.0)] if v4s() else [])
        + robe_edge + [lay_band_shadows([(0.0, 0.225)], edges=0.10), cap])
    st["sleeve"] = dict(col=pl["robe"], weave=0.0, slub=0.03, mottle=0.06, fold_amount=0.34, relief=emb, ridge=0.5,
                        layers=[
        lay_linen_folds(0.3, 0.05), lay_damask(pl["damask"], dsp(0.2), 0.04),
        lay_band("bottom", 0.10, pl["robe_band"], SILVER_T, motif="flake", motif_col=SILVER_T, spacing=0.12,
                 offset=0.05, motif_size=0.40),
        lay_band("bottom", 0.016, SILVER, SILVER, motif="dots", motif_col=SILVER, lines=0, spacing=1, offset=0.15),
        lay_band("bottom", 0.06, pl["robe_band"], SILVER_T, motif="rune", motif_col=SILVER_T, spacing=0.07,
                 offset=0.62, motif_size=0.36),
        lay_sewn_seams((0.0,), 0.8, 1.1), lay_creases(5, 0.25, 11, 0.10),
        lay_band_shadows([(0.05, 0.166), (0.62, 0.68)]), cap])
    st["capelet"] = dict(col=pl["outer"], weave=0.0, slub=0.02, mottle=0.06, fold_amount=0.28, relief=emb, ridge=0.4,
                         layers=[
        lay_linen_folds(0.36, 0.05), lay_frost_ferns(0.42, FROST, 3.4, 13, 190, 0.012, 0.10),
        lay_flakes_scatter(SILVER_T, 5.0, (0.018, 0.034), top=0.15, bottom=0.12, seed=23),
        lay_sigil(0.50, 0.26, SILVER_T, ground=NAVY),
        lay_band("bottom", 0.10, pl["outer_band"], SILVER_T, motif="icicle", motif_col=SILVER_T, spacing=0.07,
                 lines=1, motif_size=0.42),
        lay_band("edges", 0.07, pl["outer_band"], SILVER_T, motif="rune", motif_col=SILVER_T, spacing=0.09,
                 motif_size=0.34),
        lay_band("bottom", 0.014, SILVER, SILVER, motif="dots", motif_col=SILVER, lines=0, spacing=1, offset=0.10),
        lay_band_shadows([(0.0, 0.114)], below=0.0, above=0.12, edges=0.07), cap])
    st["cloak"] = dict(col=pl["outer"], weave=0.0, slub=0.02, mottle=0.06, fold_amount=0.30, relief=emb, ridge=0.5,
                       layers=[
        lay_linen_folds(0.5, 0.05), lay_damask(PLUM_L, 0.26, 0.05),
        lay_frost_ferns(1.0, FROST, 1.6, 17, 150, 0.014, 0.25),
        lay_sigil(0.62, 0.40, SILVER_T, ground=NAVY),
        lay_band("bottom", 0.20, pl["outer_band"], SILVER_T, motif="flake", motif_col=SILVER_T, spacing=0.2,
                 motif_size=0.40),
        lay_band("bottom", 0.07, pl["outer"], SILVER_T, motif="icicle", motif_col=SILVER_T, spacing=0.06, lines=0,
                 motif_size=0.40, offset=0.20),
        lay_band("edges", 0.12, pl["outer_band"], SILVER_T, motif="rune", motif_col=SILVER_T, spacing=0.14,
                 motif_size=0.36),
        lay_band("edges", 0.016, SILVER, SILVER, motif="dots", motif_col=SILVER, lines=0, spacing=1, offset=0.12),
        lay_creases(10, 0.35, 13, 0.12), lay_hem_wear(0.5, 0.06, 17),
        lay_band_shadows([(0.0, 0.27)], below=0.10, above=0.10, edges=0.136), cap])
    st["lining_outer"] = dict(col=pl["outer_lining"], weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.2,
                              density=0.4, edge_light=0.0)
    st["fur"] = dict(kind="fur_locks", root="#5E7086", mid=FUR_MID, tip=FUR_TIP, along="u", ermine=1.6,
                     density=1.3, lock_density=260.0, lock_size=(0.12, 0.22))
    if v4s():  # a tone lighter under-coat, denser locks and half the ermine tails: ~half the grey patches
        st["fur"].update(root="#8395A9", ermine=0.8, lock_density=340.0)
    st["fur_tuft"] = dict(kind="fur_locks", root=FUR_ROOT, mid=FUR_MID, tip=FUR_TIP, along="v", ermine=0.0,
                          lock_density=900.0, lock_size=(0.05, 0.10), density=1.4)
    st["silver"] = dict(kind="silver", col=SILVER, tarnish=0.30)
    st["silver_plain"] = dict(kind="silver", col=SILVER, tarnish=0.12)
    st["pauldron"] = dict(kind="silver", col="#BCC3CD", tarnish=0.18, engrave=engrave_frost(), density=0.9)
    st["frost_plate"] = dict(kind="silver", col="#C4CBD4", tarnish=0.12, engrave=engrave_plate(), density=1.2)
    st["bracer"] = dict(kind="silver", col="#C4CBD4", tarnish=0.15, engrave=engrave_bracer(), density=1.3)
    st["ice"] = dict(kind="ice", root="#1A3C6C", mid="#4E9ED6", light="#AEE2F8", tip="#F0FAFF", density=1.4)
    st["ice_b"] = dict(kind="ice", root="#204678", mid="#62B0E0", light="#C0EAFA", tip="#F4FCFF", density=1.4)
    st["amber"] = dict(kind="amber" if v4s() else "crystal")
    st["vial"] = dict(kind="vial", liquid="#5AB4DC", glass="#9DB4C2", cap=COPPER)
    st["belt"] = dict(kind="leather", col=LEATHER, stitch_rows=None)
    st["pouch"] = dict(kind="leather", col="#3A3048", stitch_rows=None)
    st["boot"] = dict(kind="leather", col=BOOT, stitch_rows=None)
    st["strap"] = dict(kind="leather", col="#221F2B", stitch_rows=None)
    st["chainlinks"] = dict(kind="silver", col=SILVER, tarnish=0.1, engrave=engrave_links(), density=0.6)
    st["copper"] = dict(kind="brass", col=COPPER, patina=0.12)
    return st


# ---------------------------------------------------------------------------------------------------------------
# small parts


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


def snowflake_outline(r, w=0.13, barb=(0.52, 0.66, 0.78, 0.30)):
    """v4: a six-armed snowflake outline (counter-clockwise, x/z plane): straight arms of half width w*r, one pair
    of side barbs per arm (from b0*r along the arm out to a tip at b2*r, b3*r off the arm, back at b1*r), pointed
    tips, the hub where the arms meet (the valleys at 2*w*r). Concave: extruded flat (no dome)."""
    b0, b1, b2, b3 = barb
    hw = w * r
    out = []
    for k in range(6):
        a = math.radians(90.0 + 60.0 * k)
        ca, sa = math.cos(a), math.sin(a)

        def pt(along, off):  # off > 0 = counter-clockwise side of the arm
            return (ca * along - sa * off, sa * along + ca * off)
        out.append(pt(2 * hw * math.cos(math.radians(30)), -2 * hw * math.sin(math.radians(30))))  # valley before
        out += [pt(b0 * r, -hw), pt(b2 * r, -b3 * r), pt(b1 * r, -hw), pt(0.86 * r, -hw * 0.8), pt(r, 0.0),
                pt(0.86 * r, hw * 0.8), pt(b1 * r, hw), pt(b2 * r, b3 * r), pt(b0 * r, hw)]
    return out


def flake_clasp(c, normal, r, name, layer="L5_Ozdoby", weights="UpperTorso", gem_r=None):
    """A silver snowflake brooch (six points) with an amber stone (the warm accent). v4: a real six-armed snowflake
    with barbs (the v3 six-point star read as a four-point star, the Astrolog's motif) and a bigger amber stone
    (gem_r, ~0.06 = 0.12 stud across)."""
    rot = G.mat_look(normal)
    if v4s() and gem_r:
        v, f = G.prism(snowflake_outline(r), r * 0.16, c, rot)
        pcs = [Piece(name, layer, "metal", "silver_plain", weights, verts=v, faces=f, inside=c)]
        pcs.append(gem(c - normal.normalized() * gem_r * 0.25, normal, gem_r, name + "_gem", layer, weights,
                       share="amber"))
        pcs[-1].style = "amber"
        return pcs
    v, f = G.prism(G.star_outline(6, r, r * 0.38), r * 0.28, c, rot, dome=r * 0.18)
    pcs = [Piece(name, layer, "metal", "silver_plain", weights, verts=v, faces=f, inside=c)]
    pcs.append(gem(c - normal.normalized() * r * 0.16, normal, r * 0.30, name + "_gem", layer, weights,
                   share="amber"))
    pcs[-1].style = "amber"
    return pcs


def ice_crystal_piece(base, d, L, r, name, layer, wt, phase=0.0, style="ice", share=None):
    """A hexagonal ice crystal from `base` along d: a buried foot, a slight bulge, a pointed tip (6 sides)."""
    d = d.normalized()
    prof = [(r * 0.85, -0.04), (r, L * 0.14), (r * 0.93, L * 0.70), (r * 0.28, L * 0.93)]
    rows = G.lathe(base, d, prof, 6, phase=phase)
    return Piece(name, layer, "ice", style, wt, rows=rows, closed=True, uvmode="norm",
                 caps=(base - d * 0.045, base + d * L), share=share, inside=base + d * (L * 0.4))


# ---------------------------------------------------------------------------------------------------------------
# L1 under-robe


def skirt_back(p):
    return ss(0.0, 0.6, p.y / max(1e-3, math.hypot(p.x, p.y)))


def under_skirt_w(p):
    """The same left/right blend as the over-robe's skirt at the back (v3: v2's under-skirt followed the legs harder
    and showed through the robe's back in the walk), the full leg weight in front."""
    if v4s():  # v4: below the knee, under the over-robe's panels (which lag the legs more there now), the same
        # softer pull; the strip seen in the opening keeps the full leg weight (front_keep)
        r = math.hypot(p.x, p.y) or 1.0
        soft = 0.3 + 0.32 * ss(-0.5, -1.4, p.z) * ss(0.45, 0.65, abs(p.x) / r)
        return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER, soft, True)
    return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER, 0.3, True)


def under_robe():
    pcs = []
    torso_w = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    prof = [(0.36, 0.700, 0.420, 0.0, 2.5), (0.62, 0.656, 0.405, 0.0, 2.45), (0.95, 0.748, 0.430, -0.012, 2.4),
            (1.26, 0.858, 0.446, -0.02, 2.4), (1.47, 0.878, 0.424, -0.01, 2.4), (1.625, 0.794, 0.384, 0.0, 2.35),
            (1.745, 0.624, 0.326, 0.01, 2.25), (1.84, 0.454, 0.284, 0.01, 2.1), (1.90, 0.300, 0.258, 0.01, 2.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in prof]
    pcs.append(Piece("under_torso", "L1_Spodnia", "linen", "under_torso", torso_w, rows=rows, closed=True))
    # the calf-length under-skirt (inside the over-robe's skirt, a narrow front split)
    zs = [0.40, 0.20, -0.15, -0.55, -0.95, -1.32]
    gaps = [1.0, 1.5, 2.5, 4.0, 5.0, 6.0]
    rows, cents, amps = [], [], []
    for z, g in zip(zs[::-1], gaps[::-1]):
        a, b, cy, amp = skirt_at(z)
        d = 0.045 if z > 0.3 else 0.04
        if z > 0.3:
            a, b = 0.700, 0.420
        else:
            a, b = a - d - 0.02, b - d - 0.02 - 0.03 * ss(-0.1, -0.9, z)
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 19, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp * 0.6)
    rows, F = fold_rows(rows, cents, amps, 9, phase=1.1, edge_fade=0.06, closed=False)
    pcs.append(Piece("under_skirt", "L1_Spodnia", "linen", "under_skirt",
                     under_skirt_w, rows=rows, closed=False, fold=F,
                     inside=Vector((0, 0, -0.4))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # fitted forearm sleeve (out of the bell sleeve, mouth 0.40) to the wrist (pivot 0.08); body B forearm
        # 0.19 x 0.18, hand 0.14 x 0.22 at the wrist
        prof = [(-0.05, 0.172, 0.240), (0.02, 0.168, 0.226), (0.16, 0.196, 0.214), (0.34, 0.208, 0.208),
                (0.52, 0.212, 0.206)]
        c = [Vector((sx * 0.96, -0.01, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.2, 12) for cc, (z, a, b) in zip(c, prof)]
        rows, F = fold_rows(rows, c, [0.012, 0.006, 0.004, 0.0, 0.0], 6)
        pcs.append(Piece("under_sleeve_" + side, "L1_Spodnia", "linen", "under_sleeve", side + "LowerArm",
                         rows=rows, closed=True, fold=F))
        prof = [(-1.66, 0.250, 0.258, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.288, 0.288, 0.0),
                (-0.78, 0.304, 0.304, 0.0), (-0.52, 0.322, 0.322, 0.0), (-0.32, 0.330, 0.330, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Spodnia", "linen", "trousers", w_leg(side), rows=rows, closed=True))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 over-robe

SLEEVE_MOUTH = 0.40


def sleeve_centre(sx, z):
    return Vector((sx * (0.955 - 0.55 * max(0.0, z - 1.37) + 0.05 * ss(0.8, 0.15, z)), 0.0, z))


def sleeve_xa(z):
    return 0.215 + 0.055 * ss(0.85, 1.1, z) + 0.035 * ss(0.66, 0.44, z)


def over_robe():
    pcs = []
    prof = [(0.36, 0.734, 0.454, 0.00, 2.45, 1.5), (0.62, 0.690, 0.440, 0.00, 2.45, 2.0),
            (0.95, 0.784, 0.464, -0.012, 2.45, 3.0), (1.26, 0.892, 0.478, -0.02, 2.5, 9.0),
            (1.47, 0.912, 0.458, -0.01, 2.5, 18.0), (1.625, 0.828, 0.416, 0.00, 2.45, 27.0),
            (1.745, 0.658, 0.358, 0.01, 2.3, 35.0), (1.84, 0.488, 0.314, 0.01, 2.1, 42.0)]
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 29, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("robe_torso", "L2_Szata", "linen", "robe_torso",
                     lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)},
                     rows=rows, closed=False, inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 33, -90 + g, 270 - g))
        cents.append(Vector((0, cy, z)))
        amps.append(amp)
    rows, F = fold_rows(rows, cents, amps, 12, phase=0.4, edge_fade=0.08, closed=False)
    for i, p in enumerate(rows[0]):
        p.z += 0.03 * F[0][i]
    if v4s():  # v4: the front panels' bottom corners rounded (a soft curve up into the opening, not a sharp plate)
        n_ = len(rows[0])
        for j, lift in ((0, 0.17), (1, 0.035)):
            for i, p in enumerate(rows[j]):
                e = min(i, n_ - 1 - i) / (n_ - 1)
                p.z += lift * max(0.0, 1.0 - e / 0.10) ** 2

    def skirt_w(p):  # v2: a wider left/right blend at the back (no crease folding the lining out in the run)
        if v4s():  # v4: below the knee the front and side panels follow the thigh / shin about half as much (they
            # swung out ~45 deg like a rigid plate in the 3/4 walk / run); over the thigh as in v3 (the leg is close)
            return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER, 0.3 + 0.32 * ss(-0.5, -1.4, p.z))
        return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER)
    pcs.append(Piece("robe_skirt", "L2_Szata", "linen", "robe_skirt", skirt_w, rows=rows, closed=False, fold=F,
                     double=None if os.environ.get("MS_NOLINING") else
                     {"thick": 0.014, "style": "lining_robe", "slot": "silk"}, inside=Vector((0, 0, -0.6))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # a bell sleeve to mid-forearm: fitted cap, a soft elbow, widening to the mouth (front-back more than
        # into the hips), a rounded shoulder (Kaplan v4)
        prof = [(SLEEVE_MOUTH, 0.330), (0.52, 0.314), (0.64, 0.294), (0.76, 0.272), (0.86, 0.274), (1.00, 0.288),
                (1.16, 0.288), (1.30, 0.278)]
        prof = [(z, max(0.235, r * (1.0 - 0.15 * ss(0.80, 1.05, z)))) for z, r in prof]
        amps = [0.014, 0.016, 0.016, 0.010, 0.006, 0.014, 0.010, 0.006]
        c = [sleeve_centre(sx, z) for z, _ in prof]
        rows = [G.ring(cc, min(r, sleeve_xa(z)), r * 0.97, 2.1, 12) for cc, (z, r) in zip(c, prof)]
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 12))
            c.append(cc)
            amps.append(0.0)
        cap = Vector((sx * 0.84, 0, 1.685))
        rows, F = fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L2_Szata", "linen", "sleeve", w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, cap)))
    return pcs


def sleeve_cuffs():
    """Snow-fur rolls round the bell sleeves' mouths (L3 with the collar: the fur pieces share one layer)."""
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cc = sleeve_centre(sx, SLEEVE_MOUTH + 0.01)
        a, b = sleeve_xa(SLEEVE_MOUTH) + 0.012, 0.330 * 0.97 + 0.012
        path = [cc + Vector((math.cos(2 * math.pi * k / 14) * a, math.sin(2 * math.pi * k / 14) * b, 0.0))
                for k in range(14)]
        rows = fur_tube(path, lambda f: (0.062, 0.058), 7, True, 31 if sx > 0 else 37, lump=0.15)
        pcs.append(Piece("fur_cuff_" + side, "L3_Plaszcz", "fur", "fur", side + "LowerArm", rows=rows, closed=True,
                         uvmode="norm", inside=cc))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 capelet / cloak, fur collar


def capelet():
    """v1a: a short ice-blue capelet: the hem at the chest in front (1.05), over the elbows' tops at the sides,
    dipping to 0.66 at the back (the frost sigil there), open in front, an icicle-dagged hem (11 points)."""
    prof = [(1.86, 0.475, 0.385, 0.02, 15), (1.80, 0.660, 0.452, 0.03, 15), (1.73, 0.842, 0.512, 0.04, 16),
            (1.64, 0.998, 0.560, 0.05, 17), (1.52, 1.118, 0.598, 0.05, 18), (1.37, 1.205, 0.628, 0.05, 19),
            (1.22, 1.262, 0.648, 0.05, 20), (1.10, 1.288, 0.660, 0.05, 21)]
    prof = prof[::-1]
    C = 34
    rows = [G.ring(Vector((0, cy, z)), a, b, 2.15, C, -90 + g, 270 - g) for z, a, b, cy, g in prof]
    for i, p in enumerate(rows[0]):
        t = math.atan2(p.y - 0.05, p.x)
        back = max(math.sin(t), 0.0)
        p.z = 1.08 - 0.42 * back ** 1.4 - 0.05 * max(math.cos(t) ** 2, 0.0) ** 6
        if back > 0.3:
            p.y = max(p.y, 0.62 * math.sin(t))
    for j in (1, 2):
        for i, p in enumerate(rows[j]):
            t = math.atan2(p.y - 0.05, p.x)
            back = max(math.sin(t), 0.0)
            p.z = lerp(p.z, rows[0][i].z + (prof[j][0] - prof[0][0]), 0.6 * back ** 1.4)
            if j == 1 and back > 0.3:
                p.y = max(p.y, 0.60 * math.sin(t))
    # icicle dags: every third column of the hem 0.09 lower (the points), fading out at the front edges
    for i, p in enumerate(rows[0]):
        e = min(i, C - 1 - i) / (C - 1)
        if i % 3 == 1:
            p.z -= 0.09 * ss(0.0, 0.08, e)
        elif i % 3 == 0:
            p.z += 0.015 * ss(0.0, 0.08, e)
    cents = [Vector((0, r[3], r[0])) for r in prof]
    rows, F = fold_rows(rows, cents, [0.02, 0.014, 0.008, 0.0, 0.0, 0.0, 0.0, 0.0], 13, edge_fade=0.06,
                        closed=False)
    push_out_arms(rows, 0.35, z1=1.28, x=0.955)
    wt = w_shoulders(0.75)
    pcs = [Piece("capelet", "L3_Plaszcz", "velvet", "capelet", wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.024, "style": "lining_outer", "slot": "silk", "density": 0.5},
                 inside=Vector((0, 0, 1.4)))]
    hem = rows[0]
    path = [rows[j][0] for j in range(len(rows) - 2, 0, -1)] + hem + [rows[j][-1] for j in range(1, len(rows) - 1)]
    path = [q + (q - Vector((0, 0.05, q.z))).normalized() * 0.006 for q in path]
    pcs.append(Piece("capelet_galloon", "L3_Plaszcz", "metal", "silver_plain", wt,
                     rows=G.tube_rows(path, 0.012, 3, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, 0.05, 1.3))))
    return pcs, wt


def cloak(under_all, under_trunk, hem_back=-1.50):
    """v1b: a long plum cloak from the collar to the calves, hanging behind the arms (|x| <= 0.72 at the hips,
    out of the arms' swing), widening over the skirt below the hands; ice-silk lining, a navy border, the frost sigil
    over the back. Below the hips it is skinned like the skirt (it follows the legs with it)."""
    bvh_all, bvh_trunk = grid_bvh(under_all), grid_bvh(under_trunk)
    C, R = (21 if v3() else 23), 12  # v3: 2 columns fewer (triangle reserve for the halo's thick rim)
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

    def xw_of(z):
        if v3():  # narrower at the waist, flaring with the robe to the hem (an A from behind)
            return interp(z, [-2.0, -1.0, -0.55, 0.0, 0.8, 1.2, 1.40], [1.16, 0.98, 0.76, 0.66, 0.66, 0.72, 0.84])
        return interp(z, [-2.0, -1.0, -0.55, 0.8, 1.2, 1.40], [0.98, 0.88, 0.72, 0.70, 0.72, 0.84])

    rows = []
    for j in range(R - 1, -1, -1):
        s_ = j / (R - 1)
        ta = interp(s_, [0.0, 0.55, 0.78, 0.9, 1.0], [24.0, 24.0, 14.0, -6.0, -30.0])
        zc = lerp(hem_back + 0.3, 1.86, s_ ** 0.9)
        if zc < 1.40:
            xw = xw_of(zc)
            lo_, hi_ = 0.0, 80.0
            for _ in range(18):
                mid = (lo_ + hi_) / 2
                rr = hull_r(bvh_trunk, zc, math.radians(mid)) + lerp(0.06, 0.034, s_)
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
            z_hem = hem_back + 0.55 * e ** 1.7
            z_top = 1.86 - 0.05 * e ** 2
            z = lerp(z_hem, z_top, s_ ** 0.9)
            k_all = ss(1.28, 1.46, z)
            r = hull_r(bvh_trunk, z, t) * (1 - k_all) + hull_r(bvh_all, z, t) * k_all if 0 < k_all < 1 else \
                hull_r(bvh_all if k_all >= 1 else bvh_trunk, z, t)
            r += lerp(0.085 if v4() else 0.06, 0.034, s_)
            p = Vector((r * math.cos(t), cy + r * math.sin(t), z))
            if rows and z < 1.5:
                above = rows[-1][i]
                p.y = max(p.y, above.y - 0.012)
                p.y += 0.06 * (1 - s_) ** 1.5 * max(0.0, math.sin(t))
            if v3():
                xmax = interp(z, [-2.0, -1.0, -0.55, 0.0, 0.8, 1.2, 1.40, 1.56],
                              [1.18, 1.0, 0.78, 0.68, 0.68, 0.74, 0.90, 1.4])
            else:
                xmax = interp(z, [-2.0, -1.0, -0.55, 0.8, 1.2, 1.40, 1.56], [1.0, 0.9, 0.74, 0.72, 0.74, 0.90, 1.4])
            if abs(p.x) > xmax:
                p.x = math.copysign(xmax, p.x)
            row.append(p)
        rows.append(row)
    rows = rows[::-1]
    cents = [Vector((0, cy, sum(q.z for q in r_) / len(r_))) for r_ in rows]
    amps = [0.05, 0.046, 0.041, 0.035, 0.029, 0.022, 0.015, 0.009, 0.004, 0.0, 0.0, 0.0]
    rows, F = fold_rows(rows, cents, amps, 19, phase=0.3, edge_fade=0.05, closed=False)
    for i, q in enumerate(rows[0]):
        q.z += 0.035 * F[0][i]

    def torso(p):
        up = ss(0.20, 0.70, p.z)
        base = {"UpperTorso": up, "LowerTorso": 1 - up} if up < 1 else {"UpperTorso": 1.0}
        k = ss(0.30, -0.40, p.z)  # below the hips: like the skirt under it
        if k <= 0:
            return base
        wl = w_skirt(p, 0.6 if v4() else 0.3, LOWER)  # v4: a softer crease down the back in the run
        out = {b: v * (1 - k) for b, v in base.items()}
        for b, v in wl.items():
            out[b] = out.get(b, 0.0) + v * k
        return out
    wt = w_shoulders(0.55, z0=1.80, z1=1.40, x0=0.70, x1=1.10, base=torso)
    pcs = [Piece("cloak", "L3_Plaszcz", "velvet", "cloak", wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.032 if v4() else 0.024, "style": "lining_outer", "slot": "silk", "density": 0.4},
                 inside=Vector((0, cy, 0.6)))]
    hem = rows[0]
    path = [rows[j][0] for j in range(R - 2, 0, -1)] + hem + [rows[j][-1] for j in range(1, R - 1)]
    path = [q + (q - Vector((0, cy, q.z))).normalized() * 0.006 for q in path]
    pcs.append(Piece("cloak_galloon", "L3_Plaszcz", "metal", "silver_plain", wt,
                     rows=G.tube_rows(path, 0.012, 3, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, cy, 0.6))))
    return pcs, rows, wt



def fur_collar(hb, big=False, body=None):
    """A thick snow-fur collar round the neck over the outer layer: lumpy roll, higher and fuller at the back, dipping
    in front to a cowl (over the pendant's chain), tufts hanging from its lower edge (ermine tails painted)."""
    n = 22
    A, B = (0.69, 0.55) if big else (0.66, 0.52)
    ra, rb_ = (0.21, 0.15) if big else (0.19, 0.14)

    def at(t):
        front = max(0.0, -math.sin(t))
        return Vector((A * math.cos(t), 0.03 + B * math.sin(t), 1.78 - 0.16 * front ** 1.6)), front
    ts = [math.pi / 2 + 2 * math.pi * k / n for k in range(n)]
    path = [at(t)[0] for t in ts]

    def rad(f):
        t = math.pi / 2 + 2 * math.pi * f * (n - 1) / n
        front = max(0.0, -math.sin(t))
        if v4s():  # v4: ~25% thinner in front (it read as a tube round the throat)
            return ra * (1 - 0.30 * front) * (1 - 0.25 * front), rb_ * (1 - 0.22 * front) * (1 - 0.25 * front)
        return ra * (1 - 0.30 * front), rb_ * (1 - 0.22 * front)
    rows = fur_tube(path, rad, 9, True, 7, lump=0.30 if v4s() else 0.22)
    push_out_head(rows, hb, 0.03)
    if body is not None:  # the roll's inner underside out of the torso's shoulder slope (rigid: one pose)
        fr = K.pose_frames(body, ("UpperTorso",), poses=("rest",))
        print("  fur_collar: points moved", K.push_out_body(
            rows, fr, w_fixed({"UpperTorso": 1.0}), lambda q: Vector((q.x, q.y - 0.03, 0.4)).normalized(),
            reach=0.12, tol=0.006))
    pcs = [Piece("fur_collar", "L3_Plaszcz", "fur", "fur", "UpperTorso", rows=rows, closed=True, uvmode="norm",
                 inside=Vector((0, 0.03, 1.80)))]
    r = random.Random(11)
    specs = []
    for ring_k, (count, up_, out_, lmul) in enumerate(((22, -0.50, 0.80, 1.0), (20, 0.30, 0.95, 0.80))):
        for k in range(count):
            t = math.pi / 2 + 2 * math.pi * (k + 0.5 * ring_k + r.uniform(-0.3, 0.3)) / count
            c, front = at(t)
            if front > (0.75 if ring_k else 0.55) and not (v4s() and front <= 0.92 and ring_k == 0):
                continue
            o = Vector((math.cos(t), math.sin(t), 0)).normalized()
            a, b = rad(((t - math.pi / 2) / (2 * math.pi)) % 1.0)
            root = c + o * (a * out_) + Z * (b * up_)
            ln = r.uniform(0.13, 0.19) * (1.25 if big else 1.0) * lmul
            wd = r.uniform(0.11, 0.15)
            if v4s():  # v4: a ragged edge: locks of very different length (short stubs to long tails), thinner in
                # front where the roll is thinner
                ln = r.choice((0.07, 0.10, 0.14, 0.19, 0.25)) * r.uniform(0.85, 1.15) * lmul * (1 - 0.45 * front)
                wd *= 1 - 0.35 * front
            specs.append((root, ln, wd, r.uniform(-0.9, 0.9)))
    pcs += fur_tufts(specs, "fur_tuft", "L3_Plaszcz", "UpperTorso",
                     lambda p: Vector((p.x, p.y - 0.03, 0)).normalized())
    return pcs


def pendant():
    """An ice shard in a silver cage (cap + three claws) on a chain from under the fur collar."""
    top = Vector((0, -0.60, 1.50))
    pcs = [ice_crystal_piece(top + Z * 0.02, -Z, 0.46, 0.082, "pendant_shard", "L5_Ozdoby", "UpperTorso",
                             phase=30.0, style="ice_b")]
    rows = G.lathe(top, Z, [(0.088, -0.03), (0.100, 0.0), (0.100, 0.03), (0.06, 0.06), (0.024, 0.075)], 8)
    pcs.append(Piece("pendant_cap", "L5_Ozdoby", "metal", "silver", "UpperTorso", rows=rows, closed=True,
                     uvmode="norm", caps=(None, top + Z * 0.08)))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        o = Vector((math.cos(a), math.sin(a) * 0.9, 0))
        path = [top + o * 0.094, top + o * 0.090 - Z * 0.11, top + o * 0.072 - Z * 0.21]
        pcs.append(Piece(f"pendant_claw_{k}", "L5_Ozdoby", "metal", "silver_plain", "UpperTorso",
                         rows=G.tube_rows(path, 0.012, 3, closed_path=False), closed=True, uvmode="norm",
                         caps=(path[0], path[-1]), share="claws", inside=path[1]))
    bail = top + Z * 0.11
    pcs.append(Piece("pendant_bail", "L5_Ozdoby", "metal", "silver_plain", "UpperTorso",
                     rows=G.tube_rows([bail + Vector((0, math.sin(2 * math.pi * q / 8) * 0.03,
                                                          math.cos(2 * math.pi * q / 8) * 0.03)) for q in range(8)],
                                      0.01, 3), closed=True, uvmode="norm", inside=bail, share="claws"))
    for sx in (1, -1):
        pcs += chain_tube(Vector((sx * 0.30, -0.44, 1.66)), bail + Vector((0, 0, 0.02)),
                          Vector((sx * 0.04, -0.06, -0.03)), f"chain_pend{'L' if sx > 0 else 'R'}", wire=0.011)
    return pcs


def clasps(left, right, nl, nr):
    r_, g_ = (0.15, 0.06) if v4s() else (0.085, None)
    pcs = flake_clasp(left, nl, r_, "clasp_L", gem_r=g_) + flake_clasp(right, nr, r_, "clasp_R", gem_r=g_)
    pcs += chain_tube(left + Vector((0, -0.01, 0.0)), right + Vector((0, -0.01, 0.0)),
                      Vector((0, -0.05, -0.12)), "chain_clasp", wire=0.013)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 belts, vials, pouch


def belt_pt(t, out=0.0):
    zc = 0.15 + 0.10 * math.cos(math.radians(t))
    x, y = G.se(math.radians(t), 0.792 + out, 0.528 + out, 2.4)
    return Vector((x, y + 0.01, zc))


def waist_pt(t, out=0.0, z=0.48):
    x, y = G.se(math.radians(t), 0.762 + out, 0.492 + out, 2.4)
    return Vector((x, y, z))


def belts():
    pcs = []
    tw = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    C = 28
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        for k, (dr, dz) in enumerate(((-0.016, -0.07), (0.0, -0.075), (0.0, 0.075), (-0.016, 0.07))):
            rows[k].append(waist_pt(t, dr, 0.48 + dz))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", tw, rows=rows, closed=True, inside=Vector((0, 0, 0.48))))
    # the buckle: a silver plate with a snowflake and an amber stone
    o = outward(-90)
    c = waist_pt(-90, 0.025)
    if v4s():  # v4: a hexagonal plate under the bigger snowflake
        hexo = [(0.165 * math.cos(math.radians(60 * k)), 0.165 * math.sin(math.radians(60 * k))) for k in range(6)]
        v, f = G.prism(hexo, 0.03, c, G.mat_look(o), dome=0.01)
    else:
        v, f = G.prism([(-0.12, -0.095), (0.12, -0.095), (0.14, -0.07), (0.14, 0.07), (0.12, 0.095),
                        (-0.12, 0.095), (-0.14, 0.07), (-0.14, -0.07)], 0.03, c, G.mat_look(o), dome=0.012)
    pcs.append(Piece("belt_buckle", "L4_Pas", "metal", "pauldron", tw, verts=v, faces=f, inside=c))
    pcs += flake_clasp(c + o * 0.03, o, 0.14 if v4s() else 0.085, "belt_flake", "L4_Pas", tw,
                       gem_r=0.06 if v4s() else None)
    for k, t in enumerate((-40, 0, 40, 90, 140, 180, 220)):
        cc = waist_pt(t, 0.0)
        rows = G.lathe(cc, outward(t), [(0.024, 0.0), (0.02, 0.012)], 6)
        pcs.append(Piece(f"stud_{k}", "L4_Pas", "metal", "silver_plain", tw, rows=rows, closed=True, uvmode="norm",
                         caps=(None, cc + outward(t) * 0.022), share="studs"))
    # the belt's tongue hanging down the front left of the buckle, a silver tip
    rows = []
    for z in (0.42, 0.30, 0.18, 0.07):
        mid = on_skirt(-72.0, z, 0.03 + (0.01 if z > 0.38 else 0.0))
        side = Vector((1, 0, 0))
        rows.append([mid - side * 0.034, mid + Vector((0, -0.004, 0)), mid + side * 0.034])
    pcs.append(Piece("belt_tongue", "L4_Pas", "leather", "belt", "LowerTorso", rows=rows[::-1], closed=False,
                     double={"thick": 0.01, "style": "belt", "slot": "leather", "density": 0.5},
                     inside=on_skirt(-72.0, 0.25, -0.2)))
    tip = on_skirt(-72.0, 0.05, 0.045)
    v, f = G.prism([(-0.04, -0.03), (0.04, -0.03), (0.04, 0.03), (0.0, 0.05), (-0.04, 0.03)], 0.02, tip,
                   G.mat_look(outward(-72)))
    pcs.append(Piece("belt_tip", "L4_Pas", "metal", "silver_plain", "LowerTorso", verts=v, faces=f, inside=tip))
    # the slanted hip belt (high on the left), a small silver buckle
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        zc = 0.15 + 0.10 * math.cos(math.radians(t))
        for k, (dr, dz) in enumerate(((-0.016, -0.036), (0.0, -0.04), (0.0, 0.04), (-0.016, 0.036))):
            x, y = G.se(math.radians(t), 0.792 + dr, 0.528 + dr, 2.4)
            rows[k].append(Vector((x, y + 0.01, zc + dz)))
    pcs.append(Piece("hip_belt", "L4_Pas", "leather", "belt", "LowerTorso", rows=rows, closed=True,
                     inside=Vector((0, 0, 0.15))))
    tb = -30.0
    c = belt_pt(tb, 0.02)
    v, f = G.prism([(-0.05, -0.045), (0.05, -0.045), (0.05, 0.045), (-0.05, 0.045)], 0.025, c,
                   G.mat_look(outward(tb)))
    pcs.append(Piece("hip_buckle", "L4_Pas", "metal", "silver", "LowerTorso", verts=v, faces=f, inside=c))
    pcs += vials()
    pcs += pouch()
    return pcs


def vials():
    """Three ice vials on the right hip, hanging from the hip belt in leather loops: glass, a frost-blue liquid, a
    copper cap (the warm accent)."""
    pcs = []
    for k, (t, h) in enumerate(((-112.0, 0.25), (-125.0, 0.30), (-138.0, 0.23))):
        top = belt_pt(t, 0.085) - Z * 0.03
        base = top - Z * h
        wt = w_fixed(w_trunk(base + Z * (h * 0.5)))
        prof = [(0.040, 0.0), (0.052, 0.02), (0.054, h * 0.62), (0.030, h * 0.78), (0.024, h * 0.84),
                (0.032, h * 0.86), (0.032, h * 0.97)]
        rows = G.lathe(base, Z, prof, 8)
        pcs.append(Piece(f"vial_{k}", "L4_Pas", "glass", "vial", wt, rows=rows, closed=True, uvmode="norm",
                         caps=(base - Z * 0.004, base + Z * (h + 0.01)), share=f"vial{k % 2}"))
        ring = [base + Z * (h * 0.80) + Vector((math.cos(2 * math.pi * q / 8) * 0.036,
                                               math.sin(2 * math.pi * q / 8) * 0.036, 0)) for q in range(8)]
        pcs.append(Piece(f"vial_loop_{k}", "L4_Pas", "leather", "strap", wt, rows=G.tube_rows(ring, 0.012, 4),
                         closed=True, uvmode="norm", inside=base + Z * (h * 0.8), share="vial_loop"))
        strap = [base + Z * (h * 0.80) + outward(t) * 0.04, top + Z * 0.035 + outward(t) * 0.012]
        strap = [strap[0], (strap[0] + strap[1]) / 2 + outward(t) * 0.01, strap[1]]
        pcs.append(Piece(f"vial_strap_{k}", "L4_Pas", "leather", "strap", wt,
                         rows=G.tube_rows(strap, 0.014, 4, closed_path=False), closed=True, uvmode="norm",
                         caps=(strap[0], strap[-1]), inside=strap[1], share="vial_loop"))
    return pcs


def pouch():
    """A leather pouch at the left back hip with a flap and a silver snowflake button."""
    t = 70.0
    o = outward(t)
    c = belt_pt(t, 0.10) - Z * 0.12
    rot = G.mat_look(o)
    wt = w_fixed(w_trunk(c))
    v, f = G.rounded_box(c, (0.24, 0.11, 0.20), 0.03, rot, 1)
    pcs = [Piece("pouch", "L4_Pas", "leather", "pouch", wt, verts=v, faces=f, inside=c)]
    fc = c + o * 0.062 + Z * 0.04
    v, f = G.rounded_box(fc, (0.25, 0.02, 0.13), 0.008, rot, 1)
    pcs.append(Piece("pouch_flap", "L4_Pas", "leather", "belt", wt, verts=v, faces=f, inside=fc))
    pcs += flake_clasp(fc + o * 0.02 - Z * 0.03, o, 0.04, "pouch_button", "L4_Pas", wt)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 bracers, shoulder crystals


def bracers():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cc = Vector((sx * 0.96, -0.01, 0.0))
        prof = [(0.09, 0.212, 0.240), (0.10, 0.230, 0.254), (0.32, 0.240, 0.246), (0.33, 0.226, 0.232)]
        rows = [G.ring(cc + Z * z, a, b, 2.4, 14) for z, a, b in prof]
        pcs.append(Piece("bracer_" + side, "L5_Ozdoby", "metal", "bracer", side + "LowerArm", rows=rows,
                         closed=True, inside=cc + Z * 0.2))
        r = random.Random(41 if sx > 0 else 43)
        for k, (z, dy, L, rr) in enumerate(((0.14, -0.07, 0.18, 0.042), (0.22, 0.04, 0.26, 0.052),
                                            (0.28, -0.03, 0.15, 0.036), (0.17, 0.13, 0.13, 0.032))):
            base = Vector((sx * (0.96 + 0.215), -0.01 + dy, z))
            d = Vector((sx * 0.82, dy * 1.2 + r.uniform(-0.1, 0.1), 0.30 + r.uniform(-0.08, 0.12)))
            pcs.append(ice_crystal_piece(base, d, L, rr, f"bracer_ice_{side}_{k}", "L5_Ozdoby", side + "LowerArm",
                                         phase=r.uniform(0, 60), style="ice_b" if k % 2 else "ice",
                                         share=f"bice{k % 2}"))
    return pcs


CLUSTERS = {
    # (fraction of the plate radius, angle round the plate deg (0 = outward, 90 = back), length, radius,
    #  lean outward deg, lean back deg)
    "big": [(0.22, 110, 0.64, 0.088, 30, 20), (0.46, 25, 0.40, 0.066, 52, -4), (0.52, 165, 0.37, 0.062, 12, 40),
            (0.50, 300, 0.23, 0.046, 44, -24), (0.62, 62, 0.19, 0.040, 58, 18), (0.36, 215, 0.29, 0.052, -12, 30),
            (0.72, 128, 0.15, 0.034, 30, 52), (0.70, 250, 0.12, 0.030, 20, -40), (0.28, 340, 0.31, 0.054, 24, -18),
            (0.64, 195, 0.17, 0.036, -4, 58)],
    "small": [(0.30, 140, 0.44, 0.074, 32, 26), (0.50, 40, 0.27, 0.054, 58, 6), (0.55, 200, 0.24, 0.050, 8, 46),
              (0.56, 320, 0.16, 0.038, 50, -28), (0.68, 95, 0.13, 0.032, 34, 50), (0.40, 260, 0.20, 0.044, -8, 14),
              (0.72, 10, 0.10, 0.028, 62, 0)],
}


def shoulder_crystals(under, wt_fn, side, kind, seed):
    """A silver frost plate fitted over the shoulder (rays cast down onto the outer layer and the sleeve), and an
    irregular cluster of hexagonal ice crystals growing from it. Rigid (the outer layer's weights at its centre)."""
    sx = 1.0 if side == "Left" else -1.0
    bvh = grid_bvh(under)
    cx, cy = sx * 0.93, 0.05
    rx, ry = 0.25, 0.30
    h = 0.09

    def surf(x, y):
        hit = bvh.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)), 4.0)
        return hit[0].z if hit[0] is not None else 1.5

    def plate_pt(f, ang, lift=0.04):
        a = math.radians(ang)
        x = cx + sx * math.cos(a) * rx * f
        y = cy + math.sin(a) * ry * f
        return Vector((x, y, surf(x, y) + lift + h * max(0.0, 1 - f * f) ** 0.6))
    centre = plate_pt(0.0, 0.0)
    wt = w_fixed(wt_fn(centre))
    rows = []
    for f, lift in ((1.0, 0.004), (1.0, 0.040), (0.82, 0.045), (0.56, 0.042), (0.28, 0.04)):
        rows.append([plate_pt(f, 360.0 * i / 14, lift) for i in range(14)])
    pcs = [Piece(f"frost_plate_{side}", "L5_Krysztaly", "metal", "frost_plate", wt, rows=rows, closed=True,
                 caps=(None, plate_pt(0.0, 0.0, 0.045)), inside=centre - Z * 0.05)]
    r = random.Random(seed)
    sc = 1.75 if kind == "big" else 1.6  # v2: the signature reads from the player's camera
    cl = list(CLUSTERS[kind])
    if v4s():
        # v4 (critic R03): the v3 "outward" lean was applied with the wrong sign (the crystals leaned in, towards
        # the head: they read as growing out of its sides); now they lean out (0.45 lo + 8: the main ~21 deg), 40%
        # less lean back, ~1.1x longer (with the lean fixed the clusters stand ~35% taller and clear the capelet's
        # outline from the front); the right cluster's main crystals as tall as the left's (from behind it was half)
        if kind == "small":
            cl[0] = (0.26, 120, 0.60, 0.084, 30, 22)
            cl[1] = (0.48, 35, 0.36, 0.060, 54, 0)
            cl[2] = (0.55, 200, 0.30, 0.054, 10, 40)
        cl = [(f, ang, L * 1.1, rr * 1.06, -(0.45 * lo + 8.0), lb * 0.6)
              for f, ang, L, rr, lo, lb in cl]
        sc = 1.75
    for k, (f, ang, L, rr, lo, lb) in enumerate(cl):
        L, rr = L * sc, rr * (1.0 + 0.6 * (sc - 1.0))
        base = plate_pt(f, ang + r.uniform(-8, 8)) - Z * 0.01
        d = Vector((0, 0, 1))
        d = Matrix.Rotation(math.radians(-sx * (lo + r.uniform(-6, 6))), 3, Y) @ d
        d = Matrix.Rotation(math.radians(-(lb + r.uniform(-6, 6))), 3, X) @ d
        pcs.append(ice_crystal_piece(base, d, L * r.uniform(0.92, 1.08), rr, f"crystal_{side}_{k}", "L5_Krysztaly",
                                     wt, phase=r.uniform(0, 60), style="ice" if k % 3 else "ice_b",
                                     share=f"ice_{'a' if L > 0.5 else 'b'}{k % 2}"))
    K.CFG["glow"].append((centre + Z * 0.3 + Vector((sx * 0.05, 0.05, 0)), 2.0 if kind == "big" else 1.2))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 boots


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
        # the shaft to mid-shin over the trousers, a snow-fur roll on top, a strap with a silver buckle
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.274, 0.280), (a.z + 0.14, 0.300, 0.306),
                (-1.66, 0.302, 0.308), (-1.52, 0.308, 0.314)]
        rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
        pcs.append(Piece("boot_shaft_" + side, "L6_Buty", "leather", "boot", w_foot(side), rows=rows, closed=True,
                         inside=Vector((sc.x, sc.y, a.z + 0.2))))
        path = [Vector((sc.x + math.cos(2 * math.pi * k / 12) * 0.318, sc.y + math.sin(2 * math.pi * k / 12) * 0.324,
                        -1.50)) for k in range(12)]
        rows = fur_tube(path, lambda f: (0.072, 0.066), 7, True, 51 if sx > 0 else 53, lump=0.15)
        pcs.append(Piece("fur_boot_" + side, "L6_Buty", "fur", "fur", side + "LowerLeg", rows=rows, closed=True,
                         uvmode="norm", inside=Vector((sc.x, sc.y, -1.50))))
        for k, (z, r0) in enumerate(((a.z + 0.03, 0.262), (a.z + 0.21, 0.312))):
            rows = [G.ring(Vector((sc.x, sc.y, zz)), rr, rr + 0.006, 2.0, 12) for zz, rr in
                    ((z - 0.03, r0), (z - 0.026, r0 + 0.016), (z + 0.026, r0 + 0.016), (z + 0.03, r0))]
            wt = side + "LowerLeg" if k else w_foot(side)
            pcs.append(Piece(f"boot_strap_{side}_{k}", "L6_Buty", "leather", "strap", wt, rows=rows, closed=True,
                             inside=Vector((sc.x, sc.y, z))))
            o = Vector((sx, -0.25, 0)).normalized()
            bc = Vector((sc.x, sc.y, z)) + o * (r0 + 0.018)
            v, f = G.prism([(-0.035, -0.035), (0.035, -0.035), (0.035, 0.035), (-0.035, 0.035)], 0.018, bc,
                           G.mat_look(o), dome=0.006)
            pcs.append(Piece(f"boot_buckle_{side}_{k}", "L6_Buty", "metal", "silver", side + "LowerLeg" if k else
                             side + "Foot", verts=v, faces=f, inside=bc))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(variant, body):
    K.CFG["glow"] = []
    hb = head_bvh(body)
    pcs = under_robe()
    rb = over_robe()
    for p in rb:  # the sleeves' armpit out of the UpperTorso in every pose (Kaplan v4)
        if p.name.startswith("sleeve_"):
            sd = p.name.split("_")[1]
            fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
            sx = 1.0 if sd == "Left" else -1.0
            print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
    al = {p.name: p for p in pcs}
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for p in (al["under_torso"], rb[0]):
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                           lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
                                                           reach=0.16, tol=0.01))
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        p = al["trousers_" + sd]
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        print(f"  {p.name}: points moved", K.push_out_body(
            p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12,
            tol=0.01))
        p = al["under_sleeve_" + sd]
        fr = K.pose_frames(body, (sd + "LowerArm", sd + "Hand"))
        print(f"  {p.name}: points moved", K.push_out_body(
            p.rows, fr, w_fixed({sd + "LowerArm": 1.0}),
            lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(),
            reach=0.06, tol=0.01))
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"))
    p = al["under_skirt"]
    print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                       lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.12,
                                                       tol=0.01))
    pcs += rb
    bl = belts()
    pcs += bl
    pcs += boots()
    pcs += bracers()
    pcs += pendant()
    belt_like = [p for p in bl if p.kind == "grid" and p.name in ("belt", "hip_belt")]
    sleeves = [p for p in rb if p.name.startswith("sleeve_")]
    if long_cloak():
        trunk = [p for p in rb + belt_like if p.kind == "grid" and not p.name.startswith("sleeve")]
        outer, orows, owt = cloak(rb, trunk)
        top = orows[-1]
        j = min(range(len(orows)), key=lambda jj: abs(orows[jj][0].z - 1.50))
        lft, rgt = orows[j][0], orows[j][-1]
    else:
        outer, owt = capelet()
        lft, rgt = outer[0].rows[2][0], outer[0].rows[2][-1]
        top = None
    pcs += outer
    pcs += fur_collar(hb, big=long_cloak(), body=body)
    pcs += sleeve_cuffs()
    under = outer[:1] + sleeves + rb[:1]
    pcs += shoulder_crystals(under, owt, "Left", "big", 5)
    pcs += shoulder_crystals(under, owt, "Right", "small", 9)
    del top
    nl = (Vector((lft.x, lft.y, 0)).normalized() * 0.4 + Vector((0, -1, 0))).normalized()
    nr = (Vector((rgt.x, rgt.y, 0)).normalized() * 0.4 + Vector((0, -1, 0))).normalized()
    pcs += clasps(lft + nl * 0.03, rgt + nr * 0.03, nl, nr)
    return pcs


TITLES = {
    "v1a": "Mag Szronu v1a - krotka kapa z soplami, futrzany kolnierz, krysztaly na barkach, szata sliwkowa",
    "v1b": "Mag Szronu v1b - dlugi plaszcz sliwkowy z pieczecia szronu, gruby kolnierz z futra, szata lodowa",
    "v2": "Mag Szronu v2 - v1a + duze klastry krysztalow, futro z kosmykow, emaliowane plyty i karwasze, pieczec na plecach",
    "v3": "Mag Szronu v3 - jasniejszy lod krysztalow, wieksze kosmyki futra, haft szronu na kapie, bez przeswitow szaty z tylu",
    "v4": "Mag Szronu v4 - wyzsze krysztaly odchylone na zewnatrz, sniezynki z bursztynem, lzejszy postrzepiony kolnierz, "
          "miekka pola, adamaszek tonalny",
}

LAYER_NAMES = {"L1_Spodnia": "szata spodnia (welna lodowa) + spodnie (welna)",
               "L2_Szata": "szata wierzchnia (welna z adamaszkiem, podszewka jedwab lodowy)",
               "L3_Plaszcz": "kapa / plaszcz (welna) + kolnierz i mankiety z futra",
               "L4_Pas": "pas (skora) z klamra, pas biodrowy, 3 fiolki (szklo, miedz), sakwa",
               "L5_Ozdoby": "wisior z odlamkiem lodu, zapinki-sniezynki (srebro, bursztyn), krysztalowe karwasze",
               "L5_Krysztaly": "krysztaly lodu na barkach (lod, srebrne plyty szronu)",
               "L6_Buty": "buty (skora) z futrem, srebrne klamry"}


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    sty = styles(variant)
    K.CFG.update({"bg": SNOW_ICE, "shadow_prefixes": ("chain_", "clasp_", "pendant", "vial"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Szata", "L3_Plaszcz"),
                  "glow_col": (0.62, 0.84, 1.0),
                  "title_roblox": f"Mag Szronu {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez "
                                  "sheen, bez swiatla krysztalow"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine")
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    if True:  # embroidery light can push a channel past 1: the cloth's soft knee
        mx = albedo.max(axis=2, keepdims=True)
        albedo = albedo * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"ms_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"ms_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"ms_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"ms_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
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
            if p.double and p.double.get("style") in ("lining_ice", "lining_outer", "lining_robe") and p.rect_in is not None:
                x, y, w, h = [int(v) for v in p.rect_in]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.84 + 0.16 * ab[sl]
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"ms_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # GLB without the template head (the repo is public: no Roblox template meshes in it)
    glb = os.path.join(out, f"{variant}_mag_szronu.glb")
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
    if render:
        result["sheet"] = K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        if os.environ.get("MS_SHEET_ONLY"):  # quick look while iterating
            return result
        result["close"] = K.closeup_render(out, f"{variant}_zblizenie.png")
        result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                           "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        result["player_front"] = K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                 "kamera gracza: z przodu, 35 st., 35 studow, chod")
        result["roblox"] = K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def clip_groups(report):
    """v4: the clipping count split per pose into groups: the sleeve into the torso (the critic's v3 finding), the
    sleeve into its own arm, the garment torsos into the arms (armpit, under the sleeve), legs, the rest."""
    def group(piece, part):
        if piece.startswith("sleeve"):
            return "rekaw>tulow" if part in ("UpperTorso", "LowerTorso") else "rekaw>reka"
        if piece in ("robe_torso", "under_torso"):
            return "tulow_stroju>ramie" if "Arm" in part else "tulow_stroju>tulow"
        if "Leg" in part or "Foot" in part or piece.startswith(("trousers", "robe_skirt", "under_skirt", "cloak", "boot", "fur_boot")):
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


def measurements(variant, r):
    def count(prefixes):
        return sum(1 for n in r["pieces"] if n.startswith(prefixes))
    return {
        "rzecz": "postac.mag_szronu", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"welna (szaty, kapa/plaszcz)": [SNOW_ICE, pal()["robe"], pal()["outer"]],
                      "jedwab (podszewki)": ICE_SILK, "futro sniezne (kolnierz, mankiety, buty)": FUR_MID,
                      "lod (krysztaly, odlamek, karwasze)": "#4F8DBE -> #EEF9FE",
                      "srebro (plyty, klamry, zapinki, lancuszki)": SILVER, "skora (pasy, buty, sakwa)": LEATHER,
                      "szklo + miedz (fiolki) / bursztyn (zapinki) - cieply akcent": [COPPER, AMBER]},
        "akcesoria": {"klastry krysztalow na barkach (plyta + krysztaly)": 2,
                      "krysztaly w klastrach": count(("crystal_",)),
                      "wisior z odlamkiem lodu (klatka, lancuszek)": 1, "zapinki-sniezynki z bursztynem": 2,
                      "krysztalowe karwasze": 2, "krysztaly karwaszy": count(("bracer_ice",)),
                      "klamra pasa (sniezynka, bursztyn) + jezyk z okuciem": 1, "cwieki pasa": count(("stud_",)),
                      "fiolki szronu": count(("vial_",)) // 3, "sakwa z guzikiem": 1,
                      "futrzane mankiety": 2, "kepki futra przy kolnierzu": count(("fur_tuft",)),
                      "klamry butow": count(("boot_buckle",))},
        "elementy_lancuchow": count(("chain_",)),
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak (Roblox: tylko kolor, normal, MR)",
                     "wykorzystanie_atlasu": r.get("atlas_use")},
        "szerokosci_studs": r["widths"],
        "szerokosci_bez_rak_studs": r.get("widths_trunk"),
        "materialy_na_warstwe": 1,
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz 0.012 "
                                "studa), pozy rest, walk (klatka chodu cialo_b) i run (bieg: udo +-46, kolano 62)",
                      "rest": r.get("clip_by_pose", {}).get("rest"), "walk": r.get("clip_by_pose", {}).get("walk"),
                      "run": r.get("clip_by_pose", {}).get("run"), "grupy": r.get("clip_groups", {}),
                      "elementy": r.get("clip_pieces", {})},
    }


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v4")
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
