"""Outfit "Popielny Arcymag" (postac.popielny_arcymag): the Mage's most expensive robes, on body B v3
(tools/postac/cialo_b.py).

Brief (Producent, R04): the signature is the edge of every cloth smouldering like ash: glowing trims (a painted
ember gradient #FFB35C -> #A2442F -> ash on the hems, the sleeves' mouths and the mantle's tattered edges; burnt
ragged edges of irregular size). Details: a book on a chain at the hip, a bone half-mask (a rigid head accessory,
the eyes free, no blood), ash bandages, a tall stand collar, bracers, rings, a pendant with a glowing coal. Palette:
graphite and ash grey, soot black (with texture and wear, never a black blob), ember orange-red, bone, dark brass.
Unlike the Astrolog (navy + brass) and the Frost Mage (ice + plum): fire, ash and an archmage's majesty (a layered,
long robe with a strong silhouette). No emission in Roblox layered clothing: the embers are painted (albedo) and
the glow in the game is an optional Neon + PointLight (WPISY.md).

Layers (separate objects, each a future layered accessory or rigid part, one 1024 atlas):
  L1_Spodnia   the under-robe: v1a char-red wool (v1b pale ash) with a brass-buttoned plastron, a calf-length
               skirt with a smouldering hem, forearm sleeves painted as ash bandage wraps, soot trousers
  L2_Szata     the over-robe: V bodice, an ankle-length skirt open in front with a ragged burnt hem (tatters of
               irregular length), bell sleeves with burnt mouths; graphite (v1a) / ash grey (v1b) wool with a
               tonal flame damask, soot bands with ember-thread flame runes, scorch marks and burn holes
  L3_Plaszcz   v1a: a tattered ash mantle (to the waist at the back, a flame sigil there); v1b: a long soot cloak
               to the calves; + the tall stand collar (flaring behind the head, a jagged smouldering top edge)
  L4_Pas       a wide soot leather belt with a dark-brass buckle and an ember stone; a slanted hip belt; the book
               on a chain (leather cover, brass corners and clasp, an ember gem); two ember vials; a pouch;
               ash cloth strips hanging from the belt
  L5_Ozdoby    the coal pendant in a dark-brass cage, two brass clasps with ember stones on a chain, dark-brass
               bracers with ember runes, rings with ember stones
  L5_Maska     the bone half-mask (brow plate with small horns, a nose ridge and cheek guards, the eyes free) on a
               leather strap round the head: a rigid head accessory (weights: Head)
  L6_Buty      boots over the body's boots: leather shaft wrapped in ash bandages, a strap with a brass buckle

Versions (renders art/zespol/postac/popielny_arcymag/vN_*; the script applies the later fixes only to v2):
  v1a  graphite robe + tattered ash capelet with the flame sigil, char-red under-robe, stand collar, mask
  v1b  ash robe + a long soot cloak (hidden behind the arms from the front, the whole figure read pale) -> v1a chosen
  v2   (default) v1a + a short soot mantle tier over the shoulders (broader shoulders, one more layer), the sigil
       lower, a tonal three-tongue flame damask (a single tongue read as rain drops), a bigger book, a darker bone
       mask with a carved brow and fewer cracks, a black coal with glowing cracks (an amber egg read as a beetle),
       a graphite robe lining with ember only at the edges (a red lining showed through the back in the walk as a
       grid of red cells), a shorter under-skirt, the back hem 0.06 shorter (the running foot); 0 clipping
  v3   (default; critic 3.6 on v2: the cut 1:1 the Frost Mage's) its own cut: warm ash graphite (#3D3836-ish,
       recesses #2B2725, wear #6E6660) with the lower quarter of the robe and the capelet scorched to ash #8A827A;
       an asymmetric capelet (the right side ~0.4 longer at the back, the left shorter, burnt back into bays and
       holes); the back of the hem split into three burnt tongues of different length (denser columns at the back);
       the grimoire 1.5x behind the right hip on two chains 0.5 under the belt, a Neon ember stone on its cover; ash
       strips to the knees; the bone mask with 3 big + 2 small horns at their own angles, pores, yellowed hollows,
       light rims, one thin strap with a round buckle; the ember hierarchy (collar top and hem 0.24 deep and hot,
       cuffs and capelet edges ~45% narrower and broken), uneven collar teeth; the only PointLight in the collar,
       the pendant's coal Neon only; wool instead of velvet sheen (it read navy under the blue sky)
  v4   (default; critics 3.6 twice: the cut still the Frost Mage's, the mask a crown) the robe wrapped shut on a
       diagonal (left shoulder -> right hip, the flap's edge a thin smoulder) with three brass flame clasps along it
       and a fourth on the sash, the front slit moved to the right front; the capelet's left front swept back so the
       diagonal shows; one wide sash of ash bandages with a knot and two tails (no belts, studs, front vials); vials
       and pouch behind the left hip; the middle back tongue ~0.3 longer than its neighbours; the grimoire ~40%
       bigger, 0.3 lower, further out at the right back (out of the outline in the 1x camera), Neon stone 0.16; a
       symmetric bone mask over the upper face (shaped eye holes, brow and nose ridges, cracks and dark hollows, no
       pores) with two swept-back horns of different length (418 tris); the ember hierarchy (hot only on the collar
       top and the hem; capelets, fronts, cuffs a broken #A2442F smoulder), the collar's outside cracked ash, crisp
       ash grain + burnt holes instead of soft smears, damask ~15% lighter; no PointLight; trap UVs row-uniform
       (G.ROW_UNIFORM: the edge columns missed the painted trapezoid by up to 0.5), atlas fill pass (0.855)

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/popielny_arcymag.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|v3|v4|both] [--no-render] [--fast]   (default v4)
The kit (popielny_arcymag_geo / _kit / _paint) is the Mag Szronu v4 kit (zespol/postac/mag_szronu-v4, itself the
Kapłan Świtu v4 kit) with flame / ember motifs and the smouldering-edge painter added.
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
import popielny_arcymag_geo as G  # noqa: E402
import popielny_arcymag_paint as P  # noqa: E402
import popielny_arcymag_kit as K  # noqa: E402
from popielny_arcymag_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402,F401
from popielny_arcymag_kit import (w_trunk, w_arm, w_leg, w_foot, w_shoulders, w_fixed, head_bvh,  # noqa: E402,F401
                            push_out_head, push_out_arms, fold_rows, gem, hull_radius, grid_bvh)

ATLAS = K.ATLAS
VARIANT = "v1a"
K.SLOTS += ["fur", "ice", "glass", "bone"]
K.SLOT_PROPS.update({
    "fur": (0.95, 0.0, 0.35, 0.0), "ice": (0.12, 0.0, 0.0, 0.0), "glass": (0.08, 0.0, 0.0, 0.0),
    "gem": (0.25, 0.0, 0.0, 0.0), "metal": (0.42, 0.85, 0.0, 0.0), "linen": (0.9, 0.0, 0.12, 0.0),
    "velvet": (0.85, 0.0, 0.6, 0.0), "silk": (0.5, 0.0, 0.4, 0.0), "bone": (0.62, 0.0, 0.0, 0.0)})

# palette: graphite, ash grey, soot (never flat black), ember orange-red, bone, dark brass
GRAPHITE = "#46444A"  # over-robe v1a (a warm-neutral graphite, mid-dark: folds and damask read on it)
GRAPHITE_D = "#2F2E33"
GRAPHITE_L = "#5C5A61"
ASH = "#8D8782"  # ash grey (mantle v1a, robe v1b)
ASH_L = "#B4AEA6"
ASH_D = "#625D59"
ASH_PALE = "#C7C0B5"  # pale ash (under-robe v1b, bandages)
SOOT = "#262426"  # soot bands, cloak v1b (with dust and wear painted on)
SOOT_L = "#37343A"
CHAR_RED = "#4E2522"  # under-robe v1a: a char-red wool (a dark warm field in the opening)
CHAR_RED_L = "#6A302A"
EMBER = "#FFB35C"
EMBER_HOT = "#FFD58E"
EMBER_R = "#A2442F"
EMBER_D = "#5C2219"
BONE = "#C9BB9A"
BONE_D = "#9E9277"
BRASS = "#8A6D3E"  # dark brass (a step under the bible's #B08A4A: aged, smoked)
BRASS_L = "#B08A4A"
LEATHER = "#2E2724"  # warm soot leather (belts)
BOOT = "#332B27"
TROUSERS = "#2C2A2E"
CORD = BRASS
SILVER = BRASS_L  # (kit names: the "silver" painter is used with brass colours)
SILVER_T = "#C9A361"  # brass thread
SILVER_D = BRASS
NAVY = SOOT
ICE_D = ASH_D
ICE_SILK = EMBER_D
AMBER = EMBER
COPPER = "#B0643A"


def pal():
    """Per-variant colours of the under-robe, the over-robe and the outer layer."""
    if cut3():
        return {"under": CHAR_RED, "under_band": SOOT3, "robe": ASH_G, "robe_band": ASH_G_D, "damask": "#45403D",
                "outer": CAPE3, "outer_band": SOOT3, "outer_lining": EMBER_D, "thread": SILVER_T}
    if v2():
        return {"under": CHAR_RED, "under_band": SOOT, "robe": GRAPHITE, "robe_band": SOOT, "damask": "#3E3C43",
                "outer": "#827C77", "outer_band": SOOT, "outer_lining": EMBER_D, "thread": SILVER_T}
    if VARIANT == "v1b":
        return {"under": ASH_PALE, "under_band": SOOT, "robe": ASH, "robe_band": SOOT, "damask": ASH_L,
                "outer": SOOT_L, "outer_band": GRAPHITE_D, "outer_lining": EMBER_D, "thread": SILVER_T}
    return {"under": CHAR_RED, "under_band": SOOT, "robe": GRAPHITE, "robe_band": SOOT, "damask": "#535058",
            "outer": ASH, "outer_band": SOOT, "outer_lining": EMBER_D, "thread": SILVER_T}


def long_cloak():
    return VARIANT == "v1b"


def v3():
    return True


def v4():
    return True


def v4s():
    return True


def v2():
    return VARIANT not in ("v1a", "v1b")


def cut3():
    """v3: the Ashen Archmage's own cut (an asymmetric burnt capelet, a back hem split into three tongues, the book
    behind the right hip), the warm ash-graphite palette and the ember hierarchy (v4 builds on it)."""
    return VARIANT in ("v3", "v4")


def cut4():
    """v4 (critics 3.6 twice: the cut still the Frost Mage's, the mask read as a crown): a robe wrapped shut on a
    diagonal (left shoulder -> right hip) with a row of brass flame clasps, the front slit off to the right; one wide
    sash of ash bandages instead of the two belts; the vials behind the left hip; a symmetric bone mask over the
    upper face with two swept-back horns; the ember hierarchy (hot only on the collar top and the hem, the rest a
    thin broken smoulder); no PointLight."""
    return VARIANT == "v4"


# v3 palette: warm ash graphite (no navy cast), its recesses, its worn spots, the ashy scorch on the lower quarter
ASH_G = "#413833"  # ~#3D3836 pushed a touch warmer: the dusk key and rim lights are blue
ASH_G_D = "#2B2725"
ASH_G_W = "#6E6660"
ASH_BURN = "#8A827A"
CAPE3 = "#766B62"  # the capelet: a step lighter, warm charcoal-ash (the back reads grey-charcoal in the 1x camera)
SOOT3 = "#2E2A28"
SOOT3_L = "#4A4340"
NEON = "#FF8A3C"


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


def ring_w(c, a, b, n, count, t0, t1, k=0.4):
    """v3: an open superellipse ring whose columns crowd at the back (t = 90) and thin out at the front edges
    (u + k sin(2 pi u) / 2 pi): the back hem's tongues and slits get the columns."""
    pts = []
    for i in range(count):
        u = i / (count - 1)
        uu = u + k * math.sin(2 * math.pi * u) / (2 * math.pi)
        x, y = G.se(math.radians(t0 + (t1 - t0) * uu), a, b, n)
        pts.append(c + X * x + Y * y)
    return pts


def front_angle(a, b, n, x_target):
    """v4: the angle (deg, front half: -180..0) where the superellipse ring (a, b, n) reaches x = x_target."""
    lo, hi = -180.0, 0.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if G.se(math.radians(mid), a, b, n)[0] < x_target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


WRAP_EDGE = []  # v4: the flap's edge points per torso row (the clasps sit along it)
# v4: the wrap's visible edge: x across the front from the left shoulder (z 1.80) to the right hip (z 0.50)
WRAP_TOP, WRAP_BOT = (1.80, 0.34), (0.50, -0.60)


def wrap_x(z):
    k = min(1.0, max(0.0, (WRAP_TOP[0] - z) / (WRAP_TOP[0] - WRAP_BOT[0])))
    return lerp(WRAP_TOP[1], WRAP_BOT[1], k)


def wrap_ring(c, a, b, n, count, edge, over, crowd=0.0, inset=0.024):
    """v4: an open ring wrapped round the body: it starts `over` deg before the visible edge (the underlap, tucked
    `inset` studs in, hidden under the flap) and runs once round (through the left, the back, the right) to the
    visible edge `edge` (deg). over < 0 leaves a slit between the underlap's end and the edge. crowd: columns
    crowd at the back (t = 90) like ring_w."""
    t0, t1 = edge - 360.0 - over, edge
    uc = ((-270.0) - t0) / (t1 - t0)
    pts = []
    for i in range(count):
        u = i / (count - 1)
        uu = u + crowd * (math.sin(2 * math.pi * (u - uc + 0.5)) - math.sin(2 * math.pi * (-uc + 0.5))) / (2 * math.pi)
        t = t0 + (t1 - t0) * uu
        x, y = G.se(math.radians(t), a, b, n)
        q = Vector((x, y, 0))
        k = inset * (1.0 - ss(max(over, 0.0), max(over, 0.0) + 12.0, t - t0))
        if q.length > 1e-4:
            q -= q.normalized() * k
        pts.append(c + q)
    return pts


def back_tongues(row, cy):
    """v3: the back of the hem split into three burnt tongues of different length (tips -0.02 / +0.14 / +0.30 from
    the hem line) by two deep slits (0.58-0.62 up) and two shallower ones at the side panels; each tongue a rounded
    point, a little skewed. t = the angle round the skirt (90 = the back, > 90 = the wearer's right)."""
    edges = [(34.0, 0.26), (68.0, 0.78), (102.0, 0.72), (142.0, 0.30)]
    tips = [0.16, -0.03, 0.30]
    skew = [0.25, -0.15, 0.2]
    if cut4():  # v4: the middle tongue ~0.3 longer than its neighbours (they burnt back; its tip at the old line)
        edges = [(34.0, 0.40), (68.0, 0.86), (102.0, 0.80), (142.0, 0.44)]
        tips = [0.30, -0.04, 0.37]
    for p in row:
        t = math.degrees(math.atan2(p.y - cy, p.x))
        if t < -90:
            t += 360
        dz = 0.0
        if edges[0][0] - 14 <= t < edges[0][0]:
            dz = edges[0][1] * ss(edges[0][0] - 14, edges[0][0], t) ** 2
        elif edges[-1][0] < t <= edges[-1][0] + 14:
            dz = edges[-1][1] * ss(edges[-1][0] + 14, edges[-1][0], t) ** 2
        else:
            for k in range(3):
                (e0, l0), (e1, l1) = edges[k], edges[k + 1]
                if e0 <= t <= e1:
                    mid = (e0 + e1) / 2 + skew[k] * (e1 - e0) / 2 * 0.5
                    u = (t - mid) / ((mid - e0) if t < mid else (e1 - mid))
                    lift = l0 if u < 0 else l1
                    dz = tips[k] + (lift - tips[k]) * abs(u) ** 2.3
                    break
        p.z += dz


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
# Popielny Arcymag painter layers


def _stops(t, stops):
    """Colour ramp: t array, stops [(t, hex)] ascending -> RGB array."""
    out = np.zeros(t.shape + (3,), np.float32)
    cs = [(a, P.hexf(c)) for a, c in stops]
    out[:] = cs[0][1]
    for (t0, c0), (t1, c1) in zip(cs[:-1], cs[1:]):
        k = np.clip((t - t0) / max(1e-4, t1 - t0), 0, 1)[..., None]
        m = (t >= t0)[..., None]
        out = np.where(m, c0 * (1 - k) + c1 * k, out)
    return out


def lay_damask(col, spacing=0.24, size=0.05, relief=0.22, seed=4):
    """A tone-on-tone woven damask of small flame tongues in a jittered half-drop grid (size and lean vary)."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        r = random.Random(seed)

        def draw(d):
            ny = max(1, int(cv.H / spacing))
            for j in range(ny + 1):
                sv = (j + 0.5) * spacing + r.uniform(-0.2, 0.2) * spacing
                half = cv.half_at(min(max(sv, 0.0), cv.H))
                nx = max(1, int(2 * half / spacing))
                for i in range(nx + 1):
                    su = -half + (i + (0.5 if j % 2 else 0.0) + r.uniform(-0.18, 0.18)) * (2 * half / max(1, nx))
                    x, y = cv.px(su, sv)
                    rr = size * cv.ppu * r.uniform(0.75, 1.2)
                    if v2():  # a small three-tongue flame (a single tongue read as a rain drop)
                        for dx, sc, ln in ((-0.36, 0.62, 0.35), (0.36, 0.55, -0.35), (0.0, 1.0, 0.0)):
                            d.polygon(P.flame_pts(x + dx * rr, y + rr * (1 - sc) * 0.4, rr * sc, 0, lean=ln + r.uniform(-0.1, 0.1)), fill=c)
                    else:
                        P.flame(d, x, y, rr, c, r.randrange(7))
        cv.overlay(draw, relief=relief)
    return f


def lay_ember_edge(where="bottom", depth=0.15, seed=1, jag=0.55, crust=0.5, veins=1.0, sparks=1.0, holes=0,
                   hot=1.0, gaps=0.0, edge_k=1.0, holes_side=0.0, scorch_k=1.0):
    """The signature: a smouldering edge. From the edge in: a thin patchy ash crust, a hot orange band
    (#FFD58E -> #FFB35C), ember red (#A2442F), char (soot black with grain), then a scorched blend into the cloth.
    The boundary wanders (two noise octaves) so no band is a ruler line; glowing cracks (veins) run in from the
    ember into the char, sparks speckle the scorch, optional burn holes (char spot with a glowing rim) near the hem.
    where: bottom / top / edges (open edges) / both (bottom + edges).
    v3 (the ember hierarchy): edge_k > 1 makes the open edges' band narrower than the bottom's (distance scaled);
    gaps (0..1) breaks the band into runs: in the gaps the hot band cools to ember red / char; holes_side -1 / 1
    puts the burn holes only on the canvas' left / right half (su < 0 = the wearer's left on the open rings)."""
    def f(cv):
        rng = np.random.default_rng(seed)
        if where == "bottom":
            d = cv.sv.copy()
        elif where == "top":
            d = cv.H - cv.sv
        elif where == "edges":
            d = cv.edge.copy() * edge_k if not cv.closed else np.full_like(cv.sv, 9.0)
        else:
            d = np.minimum(cv.sv, cv.edge * edge_k if not cv.closed else 9.0)
        n1 = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.11), rng)
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.035), rng)
        n3 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), rng)
        de = d + depth * (jag * 0.5 * n1 + 0.16 * n2)
        t = de / depth
        if gaps > 0:  # runs and breaks along the edge (cells ~0.3 studs): the hot band cools in the breaks
            gn = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.30), np.random.default_rng(seed + 977))
            t = t + 0.55 * gaps * np.clip((gn + 0.05) / 0.35, 0, 1)
        ember = _stops(t, [(-0.2, "#8E8780"), (0.0, EMBER_HOT), (0.16, EMBER), (0.40, EMBER_R), (0.62, EMBER_D),
                           (0.80, "#1C1817"), (1.0, "#211D1C")])
        if hot != 1.0:
            ember = ember * hot
        # the char keeps a coarse grain (never a flat black)
        ember = ember * (1 + 0.18 * n2[..., None] * (t > 0.6)[..., None])
        blend = np.clip((t - 0.85) / 0.65, 0, 1) ** 1.2
        scorch = 1 - 0.45 * scorch_k * np.clip(1 - (t - 0.85) / 1.2, 0, 1) * (t > 0.85)
        cv.img = ember * (1 - blend[..., None]) + cv.img * (scorch * blend)[..., None]
        # the ash crust at the very edge: patchy pale grey flakes
        cr = (t < 0.05 + 0.12 * n3) & (t > -1.0) & (n3 > 0.05)
        crk = (crust * cr * (0.6 + 0.4 * n2))[..., None]
        cv.img = cv.img * (1 - crk) + P.hexf("#9C958D")[None, None, :] * crk
        cv.hgt = np.where(t < 0.85, np.minimum(cv.hgt, -0.18 * (1 - blend)), cv.hgt)
        cv.hgt = np.where(cr, np.maximum(cv.hgt, 0.3 * crust), cv.hgt)
        r = random.Random(seed * 13 + 1)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)

        def spot(su, sv):
            return cv.px(su, sv)
        # glowing cracks running into the char from the ember band
        if veins > 0 and where in ("bottom", "both", "top"):
            n = int(cv.W * 9 * veins)
            for _ in range(n):
                su = r.uniform(-cv.W / 2, cv.W / 2)
                sv = depth * r.uniform(0.25, 0.5)
                if where == "top":
                    sv = cv.H - sv
                pts = [spot(su, sv)]
                a = math.pi / 2 if where != "top" else -math.pi / 2
                ln = depth * r.uniform(0.5, 1.6)
                for k in range(5):
                    a += r.uniform(-0.6, 0.6)
                    su += math.cos(a) * ln / 5
                    sv += math.sin(a) * ln / 5
                    pts.append(spot(su, sv))
                w = max(1, int(0.016 * cv.ppu))
                dr.line(pts, fill=P.rgb8(P.hexf(EMBER_R)) + (200,), width=w + 2)
                dr.line(pts[:4], fill=P.rgb8(P.hexf(EMBER)) + (230,), width=max(1, w - 1))
        if veins > 0 and where in ("edges", "both") and not cv.closed:
            n = int(cv.H * 9 * veins)
            for _ in range(n):
                side = r.choice((-1, 1))
                sv = r.uniform(0, cv.H)
                e = depth * r.uniform(0.25, 0.5)
                pts = []
                ln = depth * r.uniform(0.5, 1.4)
                for k in range(6):
                    half = cv.half_at(min(max(sv, 0.0), cv.H))
                    pts.append(spot(side * (half - e), sv))
                    e += ln / 5 * r.uniform(0.6, 1.2)
                    sv += r.uniform(-0.6, 0.6) * ln / 5
                w = max(1, int(0.016 * cv.ppu))
                dr.line(pts, fill=P.rgb8(P.hexf(EMBER_R)) + (200,), width=w + 2)
                dr.line(pts[:4], fill=P.rgb8(P.hexf(EMBER)) + (230,), width=max(1, w - 1))
        # sparks in the scorch
        if sparks > 0:
            for _ in range(int(cv.W * cv.H * 60 * sparks)):
                su = r.uniform(-cv.W / 2, cv.W / 2)
                sv = r.uniform(0, cv.H)
                yy = min(cv.h - 1, max(0, int((1 - sv / cv.H) * cv.h)))
                xx = min(cv.w - 1, max(0, int((su / cv.W + 0.5) * cv.w)))
                tt = t[yy, xx]
                if not (0.55 < tt < 2.2) or r.random() > 1.0 / (0.6 + tt):
                    continue
                x, y = spot(su, sv)
                e = r.uniform(0.004, 0.011) * cv.ppu
                dr.ellipse((x - e, y - e, x + e, y + e), fill=P.rgb8(P.hexf(r.choice((EMBER, EMBER_HOT, EMBER_R))))
                           + (int(r.uniform(150, 240)),))
        # burn holes near the hem
        for _ in range(holes):
            su = r.uniform(-cv.W / 2 * 0.9, cv.W / 2 * 0.9)
            if holes_side:
                su = holes_side * abs(su) * r.uniform(0.25, 1.0) / 0.9 if abs(su) > 0.02 else holes_side * 0.2
            sv = depth * r.uniform(1.4, 3.2)
            if sv > cv.H * 0.9:
                continue
            x, y = spot(su, sv)
            R = r.uniform(0.02, 0.045) * cv.ppu
            pts = [(x + math.cos(2 * math.pi * q / 11) * R * r.uniform(0.7, 1.2),
                    y + math.sin(2 * math.pi * q / 11) * R * r.uniform(0.7, 1.2)) for q in range(11)]
            halo = [(x + (px - x) * 1.9, y + (py - y) * 1.9) for px, py in pts]
            dr.polygon(halo, fill=(28, 22, 20, 110))
            dr.polygon([(x + (px - x) * 1.25, y + (py - y) * 1.25) for px, py in pts], fill=P.rgb8(P.hexf(EMBER))
                       + (235,))
            dr.polygon([(x + (px - x) * 1.08, y + (py - y) * 1.08) for px, py in pts], fill=P.rgb8(P.hexf(EMBER_R))
                       + (255,))
            dr.polygon(pts, fill=(22, 18, 17, 255))
        a = np.asarray(lay, np.float32) / 255.0
        al = a[..., 3:4]
        cv.img = cv.img * (1 - al) + a[..., :3] * al
    return f


def _edge_dist(cv, where, edge_k=1.0):
    """v4: distance to the painted edge and the coordinate along it (studs)."""
    if where == "bottom":
        return cv.sv.copy(), cv.su.copy()
    if where == "top":
        return cv.H - cv.sv, cv.su.copy()
    if cv.closed:
        return (np.full_like(cv.sv, 9.0), cv.sv.copy()) if where == "edges" else (cv.sv.copy(), cv.su.copy())
    de = cv.edge * edge_k
    if where == "edges":
        return de, cv.sv.copy()
    d = np.minimum(cv.sv, de)
    return d, np.where(cv.sv < de, cv.su, cv.sv + 50.0 * np.sign(cv.su))


def lay_smoulder(where="edges", width=0.035, seed=1, run=(0.30, 0.50), gap=(0.05, 0.12), crust=0.5, holes=0,
                 holes_side=0.0, edge_k=1.0):
    """v4 (the ember hierarchy's quiet level): a thin smouldering line (#A2442F, no orange, no tongues, no veins)
    a char rim inside it and a short scorch; broken into runs of 0.3-0.5 studs by gaps of cold char; a patchy ash
    crust at the very edge. Optional burn holes with a dark rim (no glow)."""
    def f(cv):
        rng = np.random.default_rng(seed)
        d, al = _edge_dist(cv, where, edge_k)
        n1 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), rng)
        n2 = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.015), rng)
        t = (d + width * (0.22 * n1 + 0.08 * n2)) / width
        # runs and gaps along the edge
        r = random.Random(seed * 7 + 3)
        marks, c = [], -60.0
        while c < 60.0:
            ln = r.uniform(*run)
            g = r.uniform(*gap)
            marks.append((c + ln, c + ln + g))
            c += ln + g
        lit = np.ones_like(al)
        for a0, a1 in marks:
            if a1 < al.min() - 0.2 or a0 > al.max() + 0.2:
                continue
            soft = 0.02
            lit = lit * (1 - np.clip((al - a0) / soft, 0, 1) * np.clip((a1 - al) / soft, 0, 1))
        glow = _stops(t, [(-0.3, "#8E8780"), (0.0, "#B4573A"), (0.20, EMBER_R), (0.50, EMBER_D), (0.72, "#1E1A19"),
                          (1.0, "#242020")])
        cold = _stops(t, [(-0.3, "#8E8780"), (0.0, "#3A3230"), (0.5, "#221E1D"), (1.0, "#242020")])
        ember = glow * lit[..., None] + cold * (1 - lit[..., None])
        ember = ember * (1 + 0.14 * n2[..., None])
        blend = np.clip((t - 0.95) / 1.1, 0, 1)
        scorch = 1 - 0.30 * np.clip(1 - (t - 0.95) / 1.4, 0, 1) * (t > 0.95)
        cv.img = ember * (1 - blend[..., None]) + cv.img * (scorch * blend)[..., None]
        cr = (t < 0.10 + 0.10 * n1) & (n2 > 0.0)
        k = (crust * cr * (0.5 + 0.5 * np.abs(n1)))[..., None]
        cv.img = cv.img * (1 - k) + P.hexf("#9C958D")[None, None, :] * k
        cv.hgt = np.where(t < 0.95, np.minimum(cv.hgt, -0.12 * (1 - blend)), cv.hgt)
        if holes:
            burn_holes(cv, holes, seed * 5 + 1, (width * 3.0, width * 9.0), where, holes_side)
    return f


def burn_holes(cv, count, seed, band, where="bottom", side=0.0, size=(0.018, 0.04)):
    """v4: burnt holes: a char hole with a ragged dark-brown rim and a pale ash ring (no glow)."""
    r = random.Random(seed)
    lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)
    for _ in range(count):
        su = r.uniform(-cv.W / 2 * 0.9, cv.W / 2 * 0.9)
        if side:
            su = side * abs(su)
        sv = r.uniform(*band)
        if where == "top":
            sv = cv.H - sv
        if not (0 < sv < cv.H):
            continue
        x, y = cv.px(su, sv)
        R = r.uniform(*size) * cv.ppu
        pts = [(x + math.cos(2 * math.pi * q / 12) * R * r.uniform(0.65, 1.25),
                y + math.sin(2 * math.pi * q / 12) * R * r.uniform(0.65, 1.25)) for q in range(12)]
        sc = lambda k: [(x + (px - x) * k, y + (py - y) * k) for px, py in pts]  # noqa: E731
        dr.polygon(sc(2.1), fill=(150, 142, 132, 70))
        dr.polygon(sc(1.55), fill=(46, 32, 26, 200))
        dr.polygon(sc(1.2), fill=(92, 40, 28, 230))
        dr.polygon(pts, fill=(16, 13, 12, 255))
    a = np.asarray(lay, np.float32) / 255.0
    cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    cv.hgt = cv.hgt - 0.3 * a[..., 3]


def lay_ash_grain(frac=0.25, col=ASH_BURN, seed=11, strength=0.85, char=ASH_G_D, holes=6):
    """v4 (replaces lay_ash_burn: its soft mottle read as smears): the lower part burnt to ash with a crisp, wavy
    front (a thin char line), inside it a fine ash grain (pixel-scale speckle, flakes, no soft blotches) and burnt
    holes with dark rims."""
    def f(cv):
        rng = np.random.default_rng(seed)
        r = random.Random(seed)
        xs = (cv.U[0] - 0.5) * cv.W
        prof = np.zeros(cv.w, np.float32)
        for _ in range(int(cv.W * 2.5) + 2):
            c = r.uniform(-cv.W / 2, cv.W / 2)
            wd = r.uniform(0.06, 0.22)
            prof = np.maximum(prof, r.uniform(0.3, 1.0) * np.exp(-((xs - c) / wd) ** 2))
        n1 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), rng)
        front = cv.H * frac * (0.70 + 0.65 * prof)[None, :] * (1 + 0.06 * n1)
        dist = cv.sv - front
        inside = np.clip(-dist / 0.012, 0, 1)
        g1 = rng.random((cv.h, cv.w)).astype(np.float32)
        g2 = P.value_noise(cv.h, cv.w, max(1.5, cv.ppu * 0.008), rng)
        grain = 0.86 + 0.16 * g2 + 0.10 * (g1 - 0.5)
        a = P.hexf(col)[None, None, :] * grain[..., None]
        k = (strength * inside)[..., None]
        cv.img = cv.img * (1 - k) + a * k
        # pale flakes and dark cinders in the ash
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for _ in range(int(cv.W * cv.H * frac * 500)):
            su = r.uniform(-cv.W / 2, cv.W / 2)
            sv = r.uniform(0, cv.H * frac * 1.4)
            x, y = cv.px(su, sv)
            yy, xx = min(cv.h - 1, max(0, int(y))), min(cv.w - 1, max(0, int(x)))
            if inside[yy, xx] < 0.5:
                continue
            e = r.uniform(0.003, 0.009) * cv.ppu
            light = r.random() < 0.6
            dr.polygon([(x - e, y), (x, y - e * r.uniform(0.5, 1)), (x + e, y), (x, y + e * r.uniform(0.5, 1))],
                       fill=(176, 168, 158, 150) if light else (40, 34, 31, 170))
        a2 = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a2[..., 3:4]) + a2[..., :3] * a2[..., 3:4]
        line = np.exp(-(dist / 0.010) ** 2)
        kl = (0.80 * line)[..., None]
        cv.img = cv.img * (1 - kl) + P.hexf(char)[None, None, :] * kl
        cv.hgt = np.where(inside > 0.5, cv.hgt - 0.05 - 0.05 * g1, cv.hgt)
        if holes:
            burn_holes(cv, holes, seed + 17, (cv.H * frac * 0.35, cv.H * frac * 1.1))
    return f


def lay_cracked_ash(seed=5, col="#4E4844", cells=0.11, embers=0.6):
    """v4: the collar's outside as cracked ash (no painted flames): plates of slightly different grey split by a
    network of dark cracks (a jittered Voronoi), fine grain, and a few single ember points sitting in the cracks."""
    def f(cv):
        rng = np.random.default_rng(seed)
        r = random.Random(seed)
        nx = max(2, int(cv.W / cells))
        ny = max(2, int(cv.H / cells))
        pts = np.array([[(i + r.uniform(0.1, 0.9)) * cv.w / nx, (j + r.uniform(0.1, 0.9)) * cv.h / ny]
                        for j in range(ny) for i in range(nx)], np.float32)
        yy, xx = np.mgrid[0:cv.h, 0:cv.w].astype(np.float32)
        d1 = np.full((cv.h, cv.w), 1e9, np.float32)
        d2 = np.full((cv.h, cv.w), 1e9, np.float32)
        idx = np.zeros((cv.h, cv.w), np.int32)
        for k, (px, py) in enumerate(pts):
            dx = np.minimum(np.abs(xx - px), cv.w - np.abs(xx - px)) if cv.closed else xx - px
            d = np.hypot(dx, yy - py)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d))
            d1 = np.where(m, d, d1)
            idx = np.where(m, k, idx)
        tone = np.array([r.uniform(0.88, 1.12) for _ in range(len(pts))], np.float32)[idx]
        g = rng.random((cv.h, cv.w)).astype(np.float32)
        base_c = P.hexf(col)[None, None, :] * (tone * (0.94 + 0.10 * g))[..., None]
        edge = d2 - d1
        crack = np.clip(1 - edge / max(1.0, 0.010 * cv.ppu), 0, 1)
        cv.img = base_c * (1 - 0.75 * crack[..., None])
        cv.hgt = np.minimum(cv.hgt, -0.3 * crack)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for _ in range(int(cv.W * cv.H * 26 * embers) + 2):
            k_ = r.randrange(len(pts))
            px, py = pts[k_]
            a = r.uniform(0, 2 * math.pi)
            x, y = px + math.cos(a) * cv.w / nx * 0.5, py + math.sin(a) * cv.h / ny * 0.5
            e = r.uniform(0.006, 0.012) * cv.ppu
            dr.ellipse((x - 2 * e, y - 2 * e, x + 2 * e, y + 2 * e), fill=P.rgb8(P.hexf(EMBER_R)) + (110,))
            dr.ellipse((x - e, y - e, x + e, y + e), fill=P.rgb8(P.hexf(EMBER)) + (240,))
        a2 = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a2[..., 3:4]) + a2[..., :3] * a2[..., 3:4]
    return f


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


def lay_ash_burn(frac=0.25, col=ASH_BURN, seed=11, strength=0.75, char=ASH_G_D):
    """v3: the lower quarter of a cloth scorched to pale ash (#8A827A): an irregular front of tongues and bays
    (height varies 0.45..1.35 of frac across the width, two noise octaves), a thin dark char line along the front,
    mottled ash inside (lighter flakes, darker smudges) - not a straight band."""
    def f(cv):
        rng = np.random.default_rng(seed)
        r = random.Random(seed)
        xs = (cv.U[0] - 0.5) * cv.W
        prof = np.zeros(cv.w, np.float32)
        for _ in range(int(cv.W * 2.5) + 2):
            c = r.uniform(-cv.W / 2, cv.W / 2)
            wd = r.uniform(0.06, 0.22)
            prof = np.maximum(prof, r.uniform(0.3, 1.0) * np.exp(-((xs - c) / wd) ** 2))
        n1 = P.value_noise(cv.h, cv.w, max(5, cv.ppu * 0.10), rng)
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.03), rng)
        front = cv.H * frac * (0.70 + 0.65 * prof)[None, :] * (1 + 0.18 * n1)
        dist = cv.sv - front  # < 0 inside the burn
        inside = np.clip(-dist / 0.06, 0, 1)
        mott = 0.75 + 0.25 * n2 + 0.12 * n1
        a = P.hexf(col)[None, None, :] * mott[..., None]
        k = (strength * inside * (0.7 + 0.3 * np.clip(n1 + 0.5, 0, 1)))[..., None]
        cv.img = cv.img * (1 - k) + a * k
        line = np.exp(-(dist / 0.022) ** 2) * (0.65 + 0.35 * n2)
        kl = (0.75 * line)[..., None]
        cv.img = cv.img * (1 - kl) + P.hexf(char)[None, None, :] * kl
        cv.hgt = np.where(inside > 0.5, cv.hgt - 0.08 * (0.5 + 0.5 * n2), cv.hgt)
    return f


def lay_bandage(width=0.09, slope=0.55, col=ASH_PALE, seed=7, gap=0.01):
    """Ash bandage wraps round a tube: diagonal strips (each a slightly different ash tone, a shadowed lower edge,
    a lit upper edge, frayed threads, soot stains), u goes round, v along."""
    def f(cv):
        rng = np.random.default_rng(seed)
        coord = cv.sv + slope * cv.U * cv.W * 0.35
        k = np.floor(coord / width)
        fr = coord / width - k
        tone = 0.86 + 0.16 * np.sin(k * 2.3 + seed)
        base_c = P.hexf(col)[None, None, :] * tone[..., None]
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), rng)
        stain = np.clip((P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.1), rng) - 0.2) / 0.5, 0, 1)
        img = base_c * (1 + 0.06 * n)[..., None]
        img = img * (1 - 0.35 * stain[..., None]) + P.hexf("#4A4340")[None, None, :] * (0.35 * stain[..., None])
        shade = 1 - 0.38 * np.exp(-(fr / 0.14) ** 2) + 0.10 * np.exp(-((fr - 0.92) / 0.08) ** 2)
        gapm = fr < gap / width
        img = img * shade[..., None]
        img = np.where(gapm[..., None], img * 0.45, img)
        cv.img = img
        cv.hgt = cv.hgt + 0.35 * fr - 0.4 * np.exp(-(fr / 0.12) ** 2)
    return f


def lay_fire_sigil(sv_top, r, col=SILVER_T, ground=SOOT, su0=0.0):
    """The flame sigil on the back: a soot disc, a brass-thread double ring with eight flame runes between the
    rings, a big triple flame inside (ember red, orange, a pale-gold core), sparks round the outside."""
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            x, y = cv.px(su0, cv.H - sv_top)
            R = r * cv.ppu
            g = P.rgb8(P.hexf(ground))
            d.ellipse((x - R * 1.06, y - R * 1.06, x + R * 1.06, y + R * 1.06), fill=g)
            w = max(2, int(0.02 * cv.ppu))
            for rr in (1.0, 0.80):
                d.ellipse((x - R * rr, y - R * rr, x + R * rr, y + R * rr), outline=c, width=w)
            for k in range(8):
                a = 2 * math.pi * k / 8 - math.pi / 2 + math.pi / 8
                P.rune(d, x + math.cos(a) * R * 0.9, y + math.sin(a) * R * 0.9, R * 0.075, c, k)
            for dx, sc, k in ((-0.34, 0.42, 2), (0.34, 0.42, 5), (0.0, 0.66, 0)):
                fx, fy = x + dx * R, y + R * (0.16 if dx else 0.05)
                d.polygon(P.flame_pts(fx, fy, R * sc, 0, lean=-dx * 0.5), fill=P.rgb8(P.hexf(EMBER_R)))
                d.polygon(P.flame_pts(fx, fy + R * sc * 0.18, R * sc * 0.66, 0, lean=-dx * 0.5),
                          fill=P.rgb8(P.hexf(EMBER)))
                d.polygon(P.flame_pts(fx, fy + R * sc * 0.34, R * sc * 0.32, 0, lean=-dx * 0.3),
                          fill=P.rgb8(P.hexf(EMBER_HOT)))
            d.line((x - R * 0.6, y + R * 0.52, x + R * 0.6, y + R * 0.52), fill=c, width=w)
            for k in range(10):
                a = 2 * math.pi * k / 10 - math.pi / 2
                rr = R * (1.18 + 0.08 * (k % 3))
                P.motif_draw(d, "ember", x + math.cos(a) * rr, y + math.sin(a) * rr, R * 0.07, 0, EMBER, None)
        cv.overlay(draw, relief=0.8)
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


def engrave_bracer():
    """The bracer (rows up the forearm): brass rims, a char enamel band with glowing ember runes between."""
    def f(cv):
        v = cv.V
        m = ((v > 0.18) & (v < 0.82))[..., None]
        en = P.hexf("#2A1C18") * (0.85 + 0.25 * np.sin(np.clip((v - 0.18) / 0.64, 0, 1) * math.pi))[..., None]
        cv.img = np.where(m, en, cv.img)
        c = P.rgb8(P.hexf(SILVER_T))
        e = P.rgb8(P.hexf(EMBER))
        er = P.rgb8(P.hexf(EMBER_R))

        def draw(d):
            for y in (0.18, 0.82):
                d.line((0, cv.h * (1 - y), cv.w, cv.h * (1 - y)), fill=c, width=max(2, int(0.014 * cv.ppu)))
            n = 9
            for k in range(n):
                xx = (k + 0.5) * cv.w / n
                if k % 3 == 1:
                    P.flame(d, xx, cv.h * 0.52, cv.h * 0.24, er, k, inner=e)
                else:
                    P.rune(d, xx, cv.h * 0.5, cv.h * 0.2, e, k)
        cv.overlay(draw, relief=0.6)
    return f


def engrave_cage():
    """Dark brass with hammered dents and smoke darkening at the top."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.015), cv.rng)
        cv.mul(1 + 0.12 * n)
        cv.mul(1 - 0.25 * np.clip(cv.V - 0.5, 0, 1))
    return f


def lay_bone(seed=3):
    """Bone: a warm ivory with darker pores, hairline cracks (engraved), soot rubbed into the low spots and a
    charred brow edge (no blood, no red)."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), rng)
        n2 = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.012), rng)
        cv.mul(1 + 0.07 * n + 0.05 * n2)
        soot = np.clip((P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.09), rng) - 0.25) / 0.5, 0, 1)
        if cut3():  # v3: old bone: yellowed (#8E7F62) in the hollows instead of soot, a little soot only
            k = (0.70 * soot)[..., None]
            cv.img = cv.img * (1 - k) + P.hexf("#8E7F62")[None, None, :] * k
            k = (0.18 * np.clip(soot - 0.5, 0, 1))[..., None]
            cv.img = cv.img * (1 - k) + P.hexf("#3E3631")[None, None, :] * k
        else:
            k = (0.45 * soot)[..., None]
            cv.img = cv.img * (1 - k) + P.hexf("#3E3631")[None, None, :] * k
        r = random.Random(seed)
        lay = Image.new("L", (cv.w, cv.h), 0)
        d = ImageDraw.Draw(lay)
        for _ in range(int(cv.W * cv.H * (70 if cut3() else 30 if v2() else 140)) + 3):
            x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
            pts = [(x, y)]
            a = r.uniform(0, 2 * math.pi)
            for _ in range(4):
                a += r.uniform(-0.7, 0.7)
                x += math.cos(a) * r.uniform(0.01, 0.03) * cv.ppu
                y += math.sin(a) * r.uniform(0.01, 0.03) * cv.ppu
                pts.append((x, y))
            d.line(pts, fill=255, width=1)
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - (0.30 if v2() else 0.45) * a)[..., None]
        cv.hgt = np.minimum(cv.hgt, -(0.25 if v2() else 0.4) * a)
        # carved, soot-darkened lower edge (the brow ridge over the eyes) and side edges: the mask reads as a
        # shell with depth, not a flat white patch
        k = 1 - 0.45 * np.exp(-cv.sv / 0.035)
        if not cv.closed:
            k = k * (1 - 0.35 * np.exp(-np.maximum(cv.edge, 0) / 0.03))
        k = k * (1 - 0.18 * np.exp(-(cv.H - cv.sv) / 0.03))
        cv.mul(k.astype(np.float32))
        # a carved groove along the brow (two thirds up)
        cv.mul((1 - 0.30 * np.exp(-((cv.sv - 0.62 * cv.H) / 0.012) ** 2)).astype(np.float32))
        if cut3():
            # yellowing pooled in the groove and the lower carved edge (the hollows)
            hol = np.exp(-((cv.sv - 0.62 * cv.H) / 0.03) ** 2) + np.exp(-cv.sv / 0.05)
            k = (0.45 * np.clip(hol, 0, 1))[..., None]
            cv.img = cv.img * (1 - k) + P.hexf("#8E7F62")[None, None, :] * k
            # lighter worn rims: the top edge (the horns) and the open sides catch the light
            rim = np.exp(-np.maximum(cv.H - cv.sv, 0) / 0.022)
            if not cv.closed:
                rim = np.maximum(rim, np.exp(-np.maximum(cv.edge, 0) / 0.018))
            k = (0.55 * rim)[..., None]
            cv.img = cv.img * (1 - k) + P.hexf("#E6DCC2")[None, None, :] * k
            # pores: tiny dark pits with a lit lower lip
            lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            for _ in range(int(cv.W * cv.H * 900) + 20):
                x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
                e = r.uniform(0.0025, 0.006) * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=(92, 80, 60, int(r.uniform(90, 170))))
                d.point((x, y + e + 1), fill=(236, 226, 200, 90))
            a = np.asarray(lay, np.float32) / 255.0
            cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
            cv.hgt = cv.hgt - 0.2 * a[..., 3]
    return f


MASK4_UV = []  # v4: the eye holes' rectangles in the mask's (u, v) (filled by bone_mask4)


def _cracks(cv, seed, n, length, col=(70, 56, 42), width=0.008):
    r = random.Random(seed)
    lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    lit = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    d, dl = ImageDraw.Draw(lay), ImageDraw.Draw(lit)
    for _ in range(n):
        x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
        a = r.uniform(0, 2 * math.pi)
        pts = [(x, y)]
        for k in range(7):
            a += r.uniform(-0.55, 0.55)
            st = length / 7 * r.uniform(0.6, 1.3) * cv.ppu
            x += math.cos(a) * st
            y += math.sin(a) * st
            pts.append((x, y))
            if r.random() < 0.25:  # a short branch
                b = a + r.choice((-1, 1)) * r.uniform(0.6, 1.1)
                d.line([(x, y), (x + math.cos(b) * st * 0.8, y + math.sin(b) * st * 0.8)], fill=col + (200,),
                       width=max(1, int(width * cv.ppu * 0.7)))
        w = max(1, int(width * cv.ppu))
        d.line(pts, fill=col + (230,), width=w)
        dl.line([(px, py + w) for px, py in pts], fill=(240, 232, 212, 110), width=max(1, w // 2))
    for im in (lit, lay):
        a = np.asarray(im, np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    a = np.asarray(lay, np.float32)[..., 3] / 255.0
    cv.hgt = np.minimum(cv.hgt, -0.45 * a)


def lay_bone4(seed=3):
    """v4 bone (the v3 sponge-like pores read as a pumice): a smooth cream base with a slow ivory shift, a few long
    branching cracks (a dark line, a lit lower lip), dark hollows round the eye holes, under the brow ridge and
    along the edges, light worn rims; no grain."""
    def f(cv):
        rng = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.18), rng)
        cv.mul(1 + 0.05 * n)
        warm = np.clip((P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.22), rng) - 0.1) / 0.6, 0, 1)
        k = (0.35 * warm)[..., None]
        cv.img = cv.img * (1 - k) + P.hexf("#C2AE84")[None, None, :] * k
        # hollows: round the eye holes, the band under the brow ridge, the edges
        hol = np.zeros_like(cv.sv)
        for u0, u1, v0, v1 in MASK4_UV:
            du = np.maximum(np.maximum(u0 - cv.U, cv.U - u1), 0) * cv.W
            dv = np.maximum(np.maximum(v0 - cv.V, cv.V - v1), 0) * cv.H
            hol = np.maximum(hol, np.exp(-np.hypot(du, dv) / 0.035))
        hol = np.maximum(hol, 0.8 * np.exp(-np.minimum(cv.sv, cv.H - cv.sv) / 0.02))
        hol = np.maximum(hol, 0.8 * np.exp(-np.maximum(cv.edge, 0) / 0.025))
        k = (0.62 * hol)[..., None]
        cv.img = cv.img * (1 - k) + P.hexf("#5E4C38")[None, None, :] * k
        cv.hgt = cv.hgt - 0.25 * hol
        _cracks(cv, seed + 1, int(cv.W * cv.H * 22) + 5, 0.16)
        # light worn ridges (the brow, the nose)
        ridge = np.exp(-((cv.V - 0.60) / 0.05) ** 2) * (np.abs(cv.U - 0.5) < 0.42)
        ridge = np.maximum(ridge, np.exp(-((cv.U - 0.5) / 0.025) ** 2) * (cv.V < 0.5))
        k = (0.40 * ridge)[..., None]
        cv.img = cv.img * (1 - k) + P.hexf("#F0E6CC")[None, None, :] * k
    return f


def lay_horn4(seed=5):
    """v4 horns: cream at the root darkening to a smoked brown-grey tip, growth rings round the horn, a few cracks
    along it, a light ridge down one side."""
    def f(cv):
        t = cv.V  # 0 at the root, 1 at the tip
        img = _stops(t, [(0.0, "#D9CCAA"), (0.45, "#C3AF88"), (0.8, "#6E6152"), (1.0, "#3A332E")])
        rings = 0.5 + 0.5 * np.sin(cv.sv / 0.045 * 2 * math.pi + 0.8 * np.sin(cv.U * 2 * math.pi))
        img = img * (1 - 0.16 * rings ** 3)[..., None]
        cv.img = img * (1 + 0.04 * P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.08), np.random.default_rng(seed))
                        )[..., None]
        cv.hgt = cv.hgt - 0.2 * rings ** 3
        lt = np.exp(-((cv.U - 0.25) / 0.08) ** 2)
        k = (0.30 * lt * (1 - t))[..., None]
        cv.img = cv.img * (1 - k) + P.hexf("#F2E9D2")[None, None, :] * k
        _cracks(cv, seed + 2, 4, 0.10, width=0.006)
    return f


def lay_coal(seed=1):
    """A glowing coal: a black, faceted char lump split by a network of glowing cracks (an ember-red halo, an
    orange core line) and a hot patch low down; ash-grey dust on the top facets."""
    def f(cv):
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(9):
            x, y = r.uniform(0, cv.w), r.uniform(0, cv.h)
            pts = [(x, y)]
            a = r.uniform(0, 2 * math.pi)
            for _ in range(5):
                a += r.uniform(-0.9, 0.9)
                x += math.cos(a) * cv.w * 0.12
                y += math.sin(a) * cv.h * 0.12
                pts.append((x, y))
            w = max(2, int(0.018 * cv.ppu))
            d.line(pts, fill=P.rgb8(P.hexf(EMBER_R)) + (230,), width=w + 3)
            d.line(pts, fill=P.rgb8(P.hexf(EMBER)) + (255,), width=max(1, w - 1))
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
        hot = np.exp(-((cv.V - 0.25) / 0.2) ** 2) * (0.5 + 0.5 * P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.03),
                                                                               cv.rng))
        k = np.clip(hot, 0, 1)[..., None] * 0.55
        cv.img = cv.img * (1 - k) + P.hexf(EMBER_R)[None, None, :] * k
        dust = np.clip(cv.V - 0.75, 0, 1) * 2.0
        cv.img = cv.img * (1 - 0.4 * dust[..., None]) + P.hexf("#77706A")[None, None, :] * (0.4 * dust[..., None])
        cv.hgt = np.minimum(cv.hgt, -0.4 * a[..., 3])
    return f


def lay_pages():
    """The book's page block: cream paper with fine page lines and a darker, smoke-browned fore edge."""
    def f(cv):
        k = 1 - 0.10 * (np.sin(cv.sv * 2 * math.pi / 0.012) > 0.6)
        cv.mul(k.astype(np.float32))
        cv.mul(1 - 0.35 * np.clip(np.abs(cv.U - 0.5) * 2 - 0.6, 0, 1) / 0.4)
    return f


def lay_tooled_cover():
    """The book cover: tooled leather frame, a brass-thread flame in a ring on the face, scorched corners."""
    def f(cv):
        c = P.rgb8(P.hexf(SILVER_T))

        def draw(d):
            m = 0.10 * min(cv.w, cv.h)
            d.rectangle((m, m, cv.w - m, cv.h - m), outline=c, width=max(1, int(0.01 * cv.ppu)))
            x, y = cv.w / 2, cv.h / 2
            R = 0.28 * min(cv.w, cv.h)
            d.ellipse((x - R, y - R, x + R, y + R), outline=c, width=max(1, int(0.012 * cv.ppu)))
            P.flame(d, x, y + R * 0.1, R * 0.75, P.rgb8(P.hexf(EMBER_R)), 0, inner=P.rgb8(P.hexf(EMBER)))
        cv.overlay(draw, relief=-0.4)
        cv.mul(1 - 0.4 * np.clip((np.abs(cv.U - 0.5) + np.abs(cv.V - 0.5)) - 0.7, 0, 1) / 0.3)
    return f


def styles(variant):
    pl = pal()
    emb = 0.6
    st = {}
    cap = lay_highlight_cap(0.90)
    th = pl["thread"]
    dark_under = VARIANT != "v1b"
    st["under_torso"] = dict(col=pl["under"], weave=0.03, slub=0.04, mottle=0.06, relief=0.4, ridge=0.3, layers=[
        lay_linen_folds(0.3, 0.05), lay_damask(CHAR_RED_L if dark_under else ASH, 0.2, 0.035, 0.2, 11),
        lay_buttons(),
        lay_band("top", 0.06, pl["under_band"], th, motif="rune", motif_col=th, spacing=0.08), cap])
    st["under_skirt"] = dict(col=pl["under"], weave=0.03, slub=0.04, mottle=0.06, fold_amount=0.24, relief=0.5,
                             ridge=0.3, layers=[
        lay_linen_folds(0.26, 0.06), lay_scorch(0.5, 0.35, 21),
        lay_band("bottom", 0.12, pl["under_band"], th, motif="rune" if v2() else "flame",
                 motif_col=th if v2() else EMBER_R, spacing=0.12, motif_size=0.36 if v2() else 0.40, offset=0.10),
        lay_sewn_seams((-0.5, 0.0, 0.5)), lay_creases(7, 0.3, 5, 0.09),
        lay_ember_edge("bottom", 0.10, 31, holes=2), cap])
    st["under_sleeve"] = dict(col=ASH_PALE, weave=0.0, slub=0.0, mottle=0.04, fold_amount=0.0, relief=0.5, layers=[
        lay_bandage(0.085, 0.6, ASH_PALE, 7), lay_ember_edge("bottom", 0.05, 37, crust=0.3, veins=0.0, sparks=0.5)])
    st["trousers"] = dict(col=TROUSERS, weave=0.04, weave_period=0.03, slub=0.0, mottle=0.07, layers=[
        lay_sewn_seams((0.0,), 0.8, 1.08), lay_ash_dust(0.10, 41, 0.5)])
    # v2: the robe's lining graphite (its faces cross the cloth at the back in the walk: a red lining showed there
    # as a grid of red cells), a band of ember-red silk only along the front edges and the hem
    st["lining_robe"] = dict(col=GRAPHITE_D if v2() else EMBER_D, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.18,
                             density=0.4, edge_light=0.0, layers=(
        [lay_band("edges", 0.14, EMBER_D, EMBER_D, motif="dots", motif_col=EMBER_D, lines=0, spacing=1)]
        if v2() else []) + [lay_ember_edge("both" if v2() else "bottom", 0.10, 43, veins=0.0, sparks=0.3)])
    robe_edge = [lay_band("edges", 0.085, pl["robe_band"], th, motif="flamerune", motif_col=EMBER, spacing=0.11,
                          motif_size=0.36),
                 lay_band("edges", 0.014, BRASS_L, BRASS_L, motif="dots", motif_col=BRASS_L, lines=0, spacing=1)]
    soot_band_dust = lay_ash_dust(0.10, 45, 0.6)
    st["robe_torso"] = dict(col=pl["robe"], weave=0.0, slub=0.03, mottle=0.07, fold_amount=0.2, relief=emb,
                            ridge=0.5, layers=[
        lay_linen_folds(0.4, 0.05), lay_damask(pl["damask"], 0.36, 0.08), lay_sewn_seams((-0.45, 0.45), 0.8, 1.1),
        lay_side_fold((-0.45, 0.45), top_frac=0.24)]
        + robe_edge + [lay_band_shadows([], edges=0.10), lay_ember_edge("edges", 0.035, 47, veins=0.0,
                                                                         sparks=0.3, crust=0.2), cap])
    st["robe_skirt"] = dict(col=pl["robe"], weave=0.0, slub=0.03, mottle=0.07, fold_amount=0.32, relief=emb,
                            ridge=0.5, layers=[
        lay_linen_folds(0.42, 0.05), lay_damask(pl["damask"], 0.40, 0.09, 0.22, 9),
        lay_scorch(0.75, 0.38, 7),
        lay_band("bottom", 0.16, pl["robe_band"], th, motif="flame", motif_col=EMBER_R, spacing=0.16,
                 motif_size=0.42, offset=0.20),
        lay_band("bottom", 0.018, BRASS_L, BRASS_L, motif="dots", motif_col=BRASS, lines=0, spacing=0.05,
                 offset=0.36),
        lay_sewn_seams((-0.62, -0.18, 0.18, 0.62), 0.8, 1.1), lay_creases(9, 0.4, 3, 0.14),
        lay_side_fold((-0.62, 0.62), top_frac=0.0)]
        + robe_edge + [lay_band_shadows([(0.20, 0.38)], edges=0.10),
                       lay_ember_edge("both", 0.19, 49, holes=5), cap])
    st["sleeve"] = dict(col=pl["robe"], weave=0.0, slub=0.03, mottle=0.07, fold_amount=0.34, relief=emb, ridge=0.5,
                        layers=[
        lay_linen_folds(0.3, 0.05), lay_damask(pl["damask"], 0.34, 0.075, 0.22, 13), lay_scorch(0.35, 0.35, 15),
        lay_band("bottom", 0.09, pl["robe_band"], th, motif="flamerune", motif_col=EMBER, spacing=0.11,
                 offset=0.13, motif_size=0.40),
        lay_band("bottom", 0.06, pl["robe_band"], th, motif="rune", motif_col=th, spacing=0.07,
                 offset=0.62, motif_size=0.36),
        lay_sewn_seams((0.0,), 0.8, 1.1), lay_creases(5, 0.25, 11, 0.10),
        lay_band_shadows([(0.13, 0.22), (0.62, 0.68)]), lay_ember_edge("bottom", 0.12, 51, holes=1), cap])
    st["capelet"] = dict(col=pl["outer"], weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.28, relief=emb, ridge=0.4,
                         layers=[
        lay_linen_folds(0.36, 0.05), lay_ash_dust(0.10, 53, 0.4), lay_scorch(0.45, 0.30, 55, 1.4),
        lay_fire_sigil(0.78 if v2() else 0.40, 0.26 if v2() else 0.25, th, ground=SOOT),
        lay_band("edges", 0.07, pl["outer_band"], th, motif="rune", motif_col=th, spacing=0.09,
                 motif_size=0.34),
        lay_band_shadows([], edges=0.07), lay_ember_edge("both", 0.15, 57, holes=3), cap])
    st["tier"] = dict(col=SOOT_L, weave=0.0, slub=0.03, mottle=0.09, fold_amount=0.26, relief=emb, ridge=0.4,
                      layers=[
        lay_linen_folds(0.3, 0.05), lay_ash_dust(0.16, 103, 0.8), lay_lines_v(0.09, GRAPHITE, 0.005),
        lay_band("top", 0.05, GRAPHITE_D, th, motif="rune", motif_col=th, spacing=0.08, motif_size=0.36),
        lay_band("edges", 0.05, GRAPHITE_D, th, motif="flamerune", motif_col=EMBER, spacing=0.09, motif_size=0.36),
        lay_ember_edge("both", 0.13, 105, holes=2), cap])
    st["cloak"] = dict(col=pl["outer"], weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.30, relief=emb, ridge=0.5,
                       layers=[
        lay_linen_folds(0.5, 0.05), lay_damask(GRAPHITE_L, 0.34, 0.05, 0.2, 17), lay_ash_dust(0.14, 59, 0.6),
        lay_scorch(0.8, 0.30, 61, 1.2),
        lay_fire_sigil(0.62, 0.36, th, ground=SOOT),
        lay_band("edges", 0.10, GRAPHITE_D, th, motif="flamerune", motif_col=EMBER, spacing=0.14,
                 motif_size=0.36),
        lay_creases(10, 0.35, 13, 0.12),
        lay_band_shadows([], edges=0.11), lay_ember_edge("both", 0.20, 63, holes=5), cap])
    st["lining_outer"] = dict(col=pl["outer_lining"], weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.2,
                              density=0.4, edge_light=0.0, layers=[lay_ember_edge("both", 0.12, 65, veins=0.0)])
    st["collar"] = dict(col=SOOT_L, weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.0, relief=emb, layers=[
        lay_ash_dust(0.12, 67, 0.6), lay_lines_v(0.07, GRAPHITE, 0.006),
        lay_band("bottom", 0.06, GRAPHITE_D, th, motif="rune", motif_col=th, spacing=0.08, motif_size=0.36,
                 offset=0.02),
        lay_ember_edge("top", 0.16, 69, jag=0.7), cap])
    st["lining_collar"] = dict(col=EMBER_D, weave=0.0, slub=0.0, mottle=0.1, fold_amount=0.0, density=0.6,
                               edge_light=0.0, layers=[
        lay_lines_v(0.07, "#3E1812", 0.008), lay_ember_edge("top", 0.22, 71, jag=0.7, sparks=1.5)])
    st["strip"] = dict(col=ASH_D, weave=0.0, slub=0.04, mottle=0.08, fold_amount=0.0, layers=[
        lay_ash_dust(0.12, 73, 0.5), lay_band("top", 0.05, SOOT, th, motif="rune", motif_col=th, spacing=0.08),
        lay_ember_edge("bottom", 0.08, 75, jag=0.8)])
    st["bandage"] = dict(col=ASH_PALE, weave=0.0, slub=0.0, mottle=0.04, fold_amount=0.0, relief=0.5, layers=[
        lay_bandage(0.075, 0.6, ASH_PALE, 77)])
    st["bone"] = dict(col=BONE, weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.0, relief=0.0, edge_light=0.2,
                      density=1.4, layers=[lay_bone(79)])
    st["coal"] = dict(col="#1F1A19", weave=0.0, slub=0.0, mottle=0.15, fold_amount=0.0, edge_light=0.0,
                      layers=[lay_coal(111)])
    st["ember_gem"] = dict(kind="amber")
    st["silver"] = dict(kind="silver", col=BRASS, tarnish=0.35)
    st["silver_plain"] = dict(kind="silver", col=BRASS_L, tarnish=0.25)
    st["pauldron"] = dict(kind="silver", col=BRASS, tarnish=0.3, engrave=engrave_cage(), density=0.9)
    st["cage"] = dict(kind="silver", col=BRASS, tarnish=0.35, engrave=engrave_cage())
    st["bracer"] = dict(kind="silver", col=BRASS, tarnish=0.25, engrave=engrave_bracer(), density=1.3)
    st["amber"] = dict(kind="amber")
    st["vial"] = dict(kind="vial", liquid="#E8762E", glass="#9A8E84", cap=BRASS)
    st["belt"] = dict(kind="leather", col=LEATHER, stitch_rows=None)
    st["pouch"] = dict(kind="leather", col="#3A2E28", stitch_rows=None)
    st["boot"] = dict(kind="leather", col=BOOT, stitch_rows=None)
    st["strap"] = dict(kind="leather", col="#221C19", stitch_rows=None)
    st["book_cover"] = dict(col="#4A2A22", weave=0.0, slub=0.0, mottle=0.12, fold_amount=0.0, density=1.6,
                            layers=[lay_tooled_cover()])
    st["book_pages"] = dict(col="#D8C9A6", weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.0, layers=[lay_pages()])
    st["chainlinks"] = dict(kind="silver", col=BRASS, tarnish=0.1, engrave=engrave_links(), density=0.6)
    st["copper"] = dict(kind="brass", col=COPPER, patina=0.12)
    if cut3():
        st["book_cover"] = dict(col="#6E3A28", weave=0.0, slub=0.0, mottle=0.14, fold_amount=0.0, density=1.6,
                                layers=[lay_tooled_cover()])
        st.update(styles_v3(pl, th, emb, cap))
    if cut4():
        st.update(styles_v4(pl, th, emb, cap))
    return st


def styles_v3(pl, th, emb, cap):
    """v3: warm ash graphite (recesses #2B2725, worn #6E6660), the lower quarter of the robe and the capelet scorched
    to ash (#8A827A), the ember hierarchy: widest and hottest on the collar's top edge and the robe's hem (depth
    0.26), 40-50% narrower and broken into runs on the cuffs and the capelets' edges."""
    st = {}
    wear = lay_ash_dust(0.22, 145, 0.5, ASH_G_W)
    robe_edge = [lay_band("edges", 0.075, pl["robe_band"], th, motif="flamerune", motif_col=EMBER_R, spacing=0.12,
                          motif_size=0.34),
                 lay_band("edges", 0.012, BRASS, BRASS, motif="dots", motif_col=BRASS, lines=0, spacing=1)]
    st["lining_robe"] = dict(col=ASH_G_D, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.18, density=0.4,
                             edge_light=0.0, layers=[
        lay_band("edges", 0.10, EMBER_D, EMBER_D, motif="dots", motif_col=EMBER_D, lines=0, spacing=1),
        lay_ember_edge("both", 0.12, 143, veins=0.0, sparks=0.3, edge_k=2.0)])
    st["robe_torso"] = dict(col=ASH_G, weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.22, relief=emb,
                            ridge=0.5, layers=[
        lay_linen_folds(0.4, 0.06), lay_damask(pl["damask"], 0.36, 0.08), wear,
        lay_sewn_seams((-0.45, 0.45), 0.78, 1.12), lay_side_fold((-0.45, 0.45), top_frac=0.24)]
        + robe_edge + [lay_band_shadows([], edges=0.09),
                       lay_ember_edge("edges", 0.03, 147, veins=0.0, sparks=0.3, crust=0.2, gaps=0.6), cap])
    st["robe_skirt"] = dict(col=ASH_G, weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.34, relief=emb,
                            ridge=0.5, layers=[
        lay_linen_folds(0.42, 0.06), lay_damask(pl["damask"], 0.40, 0.09, 0.22, 9), wear,
        lay_sewn_seams((-0.62, -0.18, 0.18, 0.62), 0.78, 1.12), lay_creases(11, 0.45, 3, 0.18),
        lay_side_fold((-0.62, 0.62), top_frac=0.0),
        lay_ash_burn(0.25, ASH_BURN, 149, 0.92)]
        + robe_edge + [lay_band_shadows([], edges=0.09),
                       lay_ember_edge("both", 0.24, 151, holes=6, hot=1.06, edge_k=2.2, crust=0.6, veins=0.35,
                                      sparks=0.5, scorch_k=0.2), cap])
    st["sleeve"] = dict(col=ASH_G, weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.34, relief=emb, ridge=0.5,
                        layers=[
        lay_linen_folds(0.3, 0.06), lay_damask(pl["damask"], 0.34, 0.075, 0.22, 13), wear,
        lay_scorch(0.30, 0.25, 15),
        lay_band("bottom", 0.06, pl["robe_band"], th, motif="rune", motif_col=th, spacing=0.07,
                 offset=0.62, motif_size=0.36),
        lay_sewn_seams((0.0,), 0.78, 1.12), lay_creases(5, 0.25, 11, 0.12),
        lay_band_shadows([(0.62, 0.68)]),
        lay_ember_edge("bottom", 0.13, 153, holes=1, gaps=0.6, hot=0.92, veins=0.5), cap])
    st["capelet"] = dict(col=CAPE3, weave=0.0, slub=0.03, mottle=0.09, fold_amount=0.30, relief=emb, ridge=0.4,
                         layers=[
        lay_linen_folds(0.36, 0.06), lay_ash_dust(0.16, 155, 0.5, ASH_G_W), lay_creases(8, 0.5, 157, 0.14),
        lay_ash_burn(0.25, ASH_BURN, 159, 0.85),
        lay_fire_sigil(0.62, 0.17, th, ground=SOOT3, su0=0.30),
        lay_band("edges", 0.06, pl["outer_band"], th, motif="rune", motif_col=th, spacing=0.09,
                 motif_size=0.34),
        lay_band_shadows([], edges=0.06),
        lay_ember_edge("both", 0.13, 161, holes=9, holes_side=-1.0, gaps=0.55, edge_k=1.6, hot=0.92, veins=0.5,
                       scorch_k=0.3), cap])
    st["tier"] = dict(col=SOOT3_L, weave=0.0, slub=0.03, mottle=0.10, fold_amount=0.26, relief=emb, ridge=0.4,
                      layers=[
        lay_linen_folds(0.3, 0.06), lay_ash_dust(0.20, 163, 0.8, ASH_G_W), lay_lines_v(0.09, ASH_G_D, 0.005),
        lay_band("top", 0.05, ASH_G_D, th, motif="rune", motif_col=th, spacing=0.08, motif_size=0.36),
        lay_band("edges", 0.045, ASH_G_D, th, motif="flamerune", motif_col=EMBER_R, spacing=0.09, motif_size=0.36),
        lay_ember_edge("both", 0.12, 165, holes=2, holes_side=-1.0, gaps=0.6, edge_k=1.6, hot=0.92), cap])
    st["collar"] = dict(col=SOOT3_L, weave=0.0, slub=0.03, mottle=0.09, fold_amount=0.0, relief=emb, layers=[
        lay_ash_dust(0.14, 167, 0.6, ASH_G_W), lay_lines_v(0.07, ASH_G_D, 0.006),
        lay_band("bottom", 0.06, ASH_G_D, th, motif="rune", motif_col=th, spacing=0.08, motif_size=0.36,
                 offset=0.02),
        lay_ember_edge("top", 0.24, 169, jag=0.8, hot=1.08, crust=0.35), cap])
    st["lining_collar"] = dict(col=EMBER_D, weave=0.0, slub=0.0, mottle=0.1, fold_amount=0.0, density=0.6,
                               edge_light=0.0, layers=[
        lay_lines_v(0.07, "#3E1812", 0.008), lay_ember_edge("top", 0.32, 171, jag=0.8, sparks=1.5, hot=1.08)])
    st["strip"] = dict(col="#7A726B", weave=0.0, slub=0.05, mottle=0.10, fold_amount=0.0, layers=[
        lay_ash_dust(0.18, 173, 0.6, "#A59D94"), lay_scorch(0.45, 0.45, 175, 1.5),
        lay_band("top", 0.05, SOOT3, th, motif="rune", motif_col=th, spacing=0.08),
        lay_ember_edge("bottom", 0.09, 177, jag=1.0, holes=2, gaps=0.4)])
    st["trousers"] = dict(col="#2A2624", weave=0.04, weave_period=0.03, slub=0.0, mottle=0.07, layers=[
        lay_sewn_seams((0.0,), 0.8, 1.08), lay_ash_dust(0.10, 41, 0.5, ASH_G_W)])
    return st


def styles_v4(pl, th, emb, cap):
    """v4: the ember hierarchy (hot #FFB35C only on the collar's top edge and the robe's hem; every other edge a thin
    broken smoulder #A2442F), the collar's outside cracked ash, crisp ash grain instead of soft smears, a damask
    ~15% lighter, the bandage sash, the bone mask and horns."""
    st = {}
    wear = lay_ash_dust(0.16, 145, 0.5, ASH_G_W)
    dam = "#534D48"
    robe_edge = [lay_band("edges", 0.07, pl["robe_band"], th, motif="flamerune", motif_col=th, spacing=0.12,
                          motif_size=0.34),
                 lay_band("edges", 0.012, BRASS, BRASS, motif="dots", motif_col=BRASS, lines=0, spacing=1)]
    st["lining_robe"] = dict(col=ASH_G_D, weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.18, density=0.4,
                             edge_light=0.0, layers=[
        lay_ember_edge("bottom", 0.12, 143, veins=0.0, sparks=0.2), lay_smoulder("edges", 0.03, 144)])
    st["robe_torso"] = dict(col=ASH_G, weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.22, relief=emb,
                            ridge=0.5, layers=[
        lay_linen_folds(0.4, 0.06), lay_damask(dam, 0.36, 0.08, 0.26), wear,
        lay_sewn_seams((-0.45, 0.45), 0.78, 1.12), lay_side_fold((-0.45, 0.45), top_frac=0.24)]
        + robe_edge + [lay_band_shadows([], edges=0.09), lay_smoulder("edges", 0.03, 147), cap])
    st["robe_skirt"] = dict(col=ASH_G, weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.34, relief=emb,
                            ridge=0.5, layers=[
        lay_linen_folds(0.42, 0.06), lay_damask(dam, 0.40, 0.09, 0.26, 9), wear,
        lay_sewn_seams((-0.62, -0.18, 0.18, 0.62), 0.78, 1.12), lay_creases(11, 0.45, 3, 0.18),
        lay_side_fold((-0.62, 0.62), top_frac=0.0),
        lay_ash_grain(0.17, ASH_BURN, 149, 0.78, holes=9)]
        + robe_edge + [lay_band_shadows([], edges=0.09),
                       lay_ember_edge("bottom", 0.24, 151, holes=0, hot=1.06, crust=0.6, veins=0.30, sparks=0.4,
                                      scorch_k=0.2),
                       lay_smoulder("edges", 0.032, 152), cap])
    st["sleeve"] = dict(col=ASH_G, weave=0.0, slub=0.03, mottle=0.08, fold_amount=0.34, relief=emb, ridge=0.5,
                        layers=[
        lay_linen_folds(0.3, 0.06), lay_damask(dam, 0.34, 0.075, 0.26, 13), wear,
        lay_band("bottom", 0.06, pl["robe_band"], th, motif="rune", motif_col=th, spacing=0.07,
                 offset=0.62, motif_size=0.36),
        lay_sewn_seams((0.0,), 0.78, 1.12), lay_creases(5, 0.25, 11, 0.12),
        lay_band_shadows([(0.62, 0.68)]), lay_smoulder("bottom", 0.034, 153, holes=2), cap])
    st["capelet"] = dict(col=CAPE3, weave=0.0, slub=0.03, mottle=0.09, fold_amount=0.30, relief=emb, ridge=0.4,
                         layers=[
        lay_linen_folds(0.36, 0.06), lay_ash_dust(0.10, 155, 0.6, ASH_G_W), lay_creases(8, 0.5, 157, 0.14),
        lay_ash_grain(0.24, ASH_BURN, 159, 0.85, holes=8),
        lay_fire_sigil(0.62, 0.17, th, ground=SOOT3, su0=0.30),
        lay_band("edges", 0.06, pl["outer_band"], th, motif="rune", motif_col=th, spacing=0.09,
                 motif_size=0.34),
        lay_band_shadows([], edges=0.06),
        lay_smoulder("both", 0.034, 161, holes=3, holes_side=-1.0), cap])
    st["tier"] = dict(col=SOOT3_L, weave=0.0, slub=0.03, mottle=0.10, fold_amount=0.26, relief=emb, ridge=0.4,
                      layers=[
        lay_linen_folds(0.3, 0.06), lay_ash_dust(0.20, 163, 0.8, ASH_G_W), lay_lines_v(0.09, ASH_G_D, 0.005),
        lay_band("top", 0.05, ASH_G_D, th, motif="rune", motif_col=th, spacing=0.08, motif_size=0.36),
        lay_band("edges", 0.045, ASH_G_D, th, motif="flamerune", motif_col=th, spacing=0.09, motif_size=0.36),
        lay_smoulder("both", 0.03, 165, holes=2), cap])
    st["lining_outer"] = dict(col=pl["outer_lining"], weave=0.0, slub=0.0, mottle=0.08, fold_amount=0.2,
                              density=0.4, edge_light=0.0, layers=[lay_smoulder("both", 0.03, 65)])
    st["collar"] = dict(col=SOOT3_L, weave=0.0, slub=0.03, mottle=0.09, fold_amount=0.0, relief=emb, layers=[
        lay_cracked_ash(167, "#4E4844", 0.10, 0.7),
        lay_band("bottom", 0.06, ASH_G_D, th, motif="rune", motif_col=th, spacing=0.08, motif_size=0.36,
                 offset=0.02),
        lay_ember_edge("top", 0.12, 169, jag=0.35, hot=1.08, crust=0.35, veins=0.0, sparks=0.0, scorch_k=0.4),
        cap])
    st["lining_collar"] = dict(col=EMBER_D, weave=0.0, slub=0.0, mottle=0.1, fold_amount=0.0, density=0.6,
                               edge_light=0.0, layers=[
        lay_lines_v(0.07, "#3E1812", 0.008), lay_ember_edge("top", 0.20, 171, jag=0.4, veins=0.0, sparks=0.4,
                                                            hot=1.08)])
    st["under_skirt"] = dict(col=pl["under"], weave=0.03, slub=0.04, mottle=0.06, fold_amount=0.24, relief=0.5,
                             ridge=0.3, layers=[
        lay_linen_folds(0.26, 0.06),
        lay_band("bottom", 0.12, pl["under_band"], th, motif="rune", motif_col=th, spacing=0.12, motif_size=0.36,
                 offset=0.10),
        lay_sewn_seams((-0.5, 0.0, 0.5)), lay_creases(7, 0.3, 5, 0.09), lay_smoulder("bottom", 0.03, 31), cap])
    st["under_sleeve"] = dict(col=ASH_PALE, weave=0.0, slub=0.0, mottle=0.04, fold_amount=0.0, relief=0.5, layers=[
        lay_bandage(0.085, 0.6, ASH_PALE, 7), lay_smoulder("bottom", 0.025, 37, crust=0.2)])
    st["strip"] = dict(col="#7A726B", weave=0.0, slub=0.05, mottle=0.06, fold_amount=0.0, relief=0.3, layers=[
        lay_lines_v(0.045, "#5E5751", 0.006), lay_linen_folds(0.05, 0.10), lay_creases(4, 0.6, 175, 0.16),
        lay_ash_dust(0.10, 173, 0.6, "#A59D94"),
        lay_band("top", 0.05, SOOT3, th, motif="rune", motif_col=th, spacing=0.08),
        lay_frayed(176, 0.10), lay_ash_grain(0.18, "#5A524C", 177, 0.6, holes=2),
        lay_smoulder("bottom", 0.025, 178, crust=0.3)])
    st["sash"] = dict(col=ASH_PALE, weave=0.0, slub=0.0, mottle=0.04, fold_amount=0.0, relief=0.6, layers=[
        lay_bandage(0.075, 0.9, "#B8B0A4", 179, gap=0.012), lay_ash_dust(0.16, 181, 0.8, "#4A4340"),
        lay_frayed(183, 0.03), lambda cv: burn_holes(cv, 5, 185, (0.06, 0.24), size=(0.014, 0.026))])
    st["bandage_knot"] = dict(col=ASH_PALE, weave=0.0, slub=0.0, mottle=0.04, fold_amount=0.0, relief=0.5, layers=[
        lay_bandage(0.06, 0.7, "#B8B0A4", 187), lay_ash_dust(0.12, 189, 0.6, "#4A4340")])
    st["bone4"] = dict(col="#DDD0B0", weave=0.0, slub=0.0, mottle=0.0, fold_amount=0.0, relief=0.0, edge_light=0.0,
                       density=1.5, layers=[lay_bone4(79)])
    st["horn4"] = dict(col="#D9CCAA", weave=0.0, slub=0.0, mottle=0.0, fold_amount=0.0, relief=0.0, edge_light=0.0,
                       density=1.2, layers=[lay_horn4(81)])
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


def flame_outline(r, lean=0.12, count=18):
    """A flame tongue outline (x/z plane, counter-clockwise), base at -0.5r, tip at +1.0r bent by lean."""
    out = []
    for i in range(count):
        a = 2 * math.pi * i / count
        h = -math.cos(a)
        t = (h + 1) / 2
        w = -math.sin(a) * (0.46 * (1 - t) ** 0.7 + 0.05)
        out.append((w * r + lean * r * t * t, -0.5 * r + t * 1.5 * r))
    return out


def ember_clasp(c, normal, r, name, layer="L5_Ozdoby", weights="UpperTorso", gem_r=None):
    """A dark-brass flame brooch (a flat flame tongue with a raised rim) holding an ember stone at its base."""
    rot = G.mat_look(normal)
    v, f = G.prism(flame_outline(r), r * 0.18, c, rot, dome=r * 0.10)
    pcs = [Piece(name, layer, "metal", "pauldron", weights, verts=v, faces=f, inside=c)]
    g = gem_r or r * 0.30
    pcs.append(gem(c - normal.normalized() * g * 0.3 - rot @ Vector((0, 0, r * 0.12)), normal, g, name + "_gem",
                   layer, weights, share="amber"))
    pcs[-1].style = "amber"
    return pcs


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
    zs = [0.40, 0.20, -0.15, -0.45, -0.72, -0.98] if v2() else [0.40, 0.20, -0.15, -0.50, -0.85, -1.16]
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
    if v2():  # the back of the under-skirt a little flatter: it poked through the robe's back in the walk
        for row in rows:
            for q in row:
                if q.y > 0 and q.z < 0.2:
                    q.y *= 1.0 - 0.10 * ss(0.2, -0.6, q.z)
    ragged(rows[0], 0.06, 0.03, 23, edge_fade=0.04, spacing=(1.0, 2.6), width=(0.6, 1.4))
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
    if cut4():  # v4: wrapped shut, the flap's edge on a diagonal from the left shoulder to the right hip
        rows = []
        for z, a, b, cy, n, g in prof:
            e = front_angle(a, b, n, wrap_x(z))
            rows.append(wrap_ring(Vector((0, cy, z)), a, b, n, 31, e, 30.0))
        WRAP_EDGE[:] = [r_[-1].copy() for r_ in rows]
    else:
        rows = [G.ring(Vector((0, cy, z)), a, b, n, 29, -90 + g, 270 - g) for z, a, b, cy, n, g in prof]
    pcs.append(Piece("robe_torso", "L2_Szata", "linen", "robe_torso",
                     lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)},
                     rows=rows, closed=False, inside=Vector((0, 0, 1.1))))
    zs = SK_Z[::-1]
    rows, cents, amps = [], [], []
    for z in zs:
        a, b, cy, amp = skirt_at(z)
        g = interp(z, zs, SK_G[::-1])
        if cut4():  # v4: the wrap goes on down from the right hip; below the knee it opens into a slit there
            ah, bh = skirt_at(0.56)[:2]
            e = front_angle(ah, bh, SK_N, wrap_x(0.56)) - 10.0 * ss(0.0, -2.1, z)
            over = lerp(28.0, -26.0, ss(-0.2, -1.9, z))
            rows.append(wrap_ring(Vector((0, cy, z)), a, b, SK_N, 47, e, over, 0.42, 0.03))
        elif cut3():
            rows.append(ring_w(Vector((0, cy, z)), a, b, SK_N, 45, -90 + g, 270 - g, 0.42))
        else:
            rows.append(G.ring(Vector((0, cy, z)), a, b, SK_N, 45, -90 + g, 270 - g))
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

    # the burnt hem: tatters hang to the old hem line, the cloth between is burnt back up to 0.17
    ragged(rows[0], 0.15, -0.03 if v2() else 0.0, 29, edge_fade=0.03)
    if v2():  # the back hem a little shorter: the running foot kicked up into it (depth 0.013)
        for p in rows[0]:
            p.z += 0.06 * ss(0.3, 0.8, p.y)
    if cut3():
        back_tongues(rows[0], SK_CY[-1])
        for j in (1, 2, 3):
            for i, p in enumerate(rows[j]):
                p.z = max(p.z, rows[j - 1][i].z + (0.12 if j == 1 else 0.10))
    for i, p in enumerate(rows[1]):
        p.z = max(p.z, rows[0][i].z + 0.12)

    def skirt_w(p):  # v2: a wider left/right blend at the back (no crease folding the lining out in the run)
        if cut4():  # v4: the front is shut: in front the panel keeps the full leg weight (the stride carries it)
            r_ = math.hypot(p.x, p.y) or 1.0
            soft = (0.3 + 0.32 * ss(-0.5, -1.4, p.z)) * ss(-0.55, -0.15, p.y / r_)
            return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER, soft, True)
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
        rows = [G.ring(cc, min(r, sleeve_xa(z)), r * 0.97, 2.1, 14) for cc, (z, r) in zip(c, prof)]
        ragged(rows[0], 0.07, 0.05, 33 if sx > 0 else 35, closed=True, spacing=(1.3, 2.8), width=(0.7, 1.4))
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
    C = 40
    gl = 26.0 if cut4() else 0.0  # v4: the left front edge swept back: the wrap's diagonal shows under it
    rows = [G.ring(Vector((0, cy, z)), a, b, 2.15, C, -90 + g + gl, 270 - g) for z, a, b, cy, g in prof]
    for i, p in enumerate(rows[0]):
        t = math.atan2(p.y - 0.05, p.x)
        back = max(math.sin(t), 0.0)
        p.z = 1.08 - 0.50 * back ** 1.4 - 0.05 * max(math.cos(t) ** 2, 0.0) ** 6
        if back > 0.3:
            p.y = max(p.y, 0.62 * math.sin(t))
    if cut3():  # v3: asymmetric: the right shoulder ~0.4 longer (most at the back right), the left shorter
        for p in rows[0]:
            t = math.atan2(p.y - 0.05, p.x)
            back = max(math.sin(t), 0.0)
            rgt, lft = ss(0.15, -0.55, p.x), ss(-0.15, 0.55, p.x)
            p.z += -0.40 * rgt * (0.22 + 0.78 * back ** 0.8) + 0.13 * lft * (0.4 + 0.6 * back)
    for j in (1, 2):
        for i, p in enumerate(rows[j]):
            t = math.atan2(p.y - 0.05, p.x)
            back = max(math.sin(t), 0.0)
            p.z = lerp(p.z, rows[0][i].z + (prof[j][0] - prof[0][0]), 0.6 * back ** 1.4)
            if j == 1 and back > 0.3:
                p.y = max(p.y, 0.60 * math.sin(t))
    # burnt tatters: long tongues at the back and the sides, short at the front edges
    def along(p, dz):
        t = math.atan2(p.y - 0.05, p.x)
        p.z += dz * (0.55 + 0.45 * max(math.sin(t), 0.0))
    if cut3():  # the left side burnt back in deep bays (with the painted holes), long tatters on the right
        def along3(p, dz):
            t = math.atan2(p.y - 0.05, p.x)
            k = 0.55 + 0.45 * max(math.sin(t), 0.0)
            if dz > 0:
                k *= 0.6 + 1.8 * ss(-0.1, 0.5, p.x)
            else:
                k *= 0.8 + 0.5 * ss(0.1, -0.5, p.x)
            p.z += dz * k
        ragged(rows[0], 0.06, 0.16, 41, edge_fade=0.05, spacing=(1.0, 2.6), width=(0.6, 1.5), along=along3,
               depth=(0.25, 1.0))
        for i, p in enumerate(rows[1]):
            p.z = max(p.z, rows[0][i].z + 0.06)
    else:
        ragged(rows[0], 0.05, 0.16, 41, edge_fade=0.05, spacing=(1.3, 3.2), width=(0.8, 1.8), along=along)
    cents = [Vector((0, r[3], r[0])) for r in prof]
    rows, F = fold_rows(rows, cents, [0.02, 0.014, 0.008, 0.0, 0.0, 0.0, 0.0, 0.0], 13, edge_fade=0.06,
                        closed=False)
    push_out_arms(rows, 0.35, z1=1.28, x=0.955)
    wt = w_shoulders(0.75)
    pcs = [Piece("capelet", "L3_Plaszcz", "velvet", "capelet", wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.024, "style": "lining_outer", "slot": "silk", "density": 0.5},
                 inside=Vector((0, 0, 1.4)))]
    return pcs, wt


def mantle_tier():
    """v2: a short soot mantle over the ash capelet's shoulders (a second, broader tier: the archmage's
    shoulders), open in front, its hem burnt into tatters (to the upper arm at the sides, the shoulder blades at the
    back), ember lining."""
    prof = [(1.88, 0.505, 0.415, 0.02, 15), (1.82, 0.695, 0.487, 0.03, 15), (1.75, 0.877, 0.547, 0.04, 16),
            (1.66, 1.035, 0.597, 0.05, 17), (1.54, 1.160, 0.640, 0.05, 18)]
    prof = prof[::-1]
    C = 36
    gl = 24.0 if cut4() else 0.0
    rows = [G.ring(Vector((0, cy, z)), a, b, 2.15, C, -90 + g + gl, 270 - g) for z, a, b, cy, g in prof]
    for i, p in enumerate(rows[0]):
        t = math.atan2(p.y - 0.05, p.x)
        back = max(math.sin(t), 0.0)
        side = abs(math.cos(t))
        p.z = 1.44 + 0.14 * back ** 1.2 - 0.05 * side ** 4
        r = math.hypot(p.x, p.y - 0.05)
        k = (r + 0.05 + 0.04 * side) / r
        p.x *= k
        p.y = 0.05 + (p.y - 0.05) * k
    ragged(rows[0], 0.04, 0.12, 101, edge_fade=0.05, spacing=(1.2, 3.0), width=(0.7, 1.6))
    cents = [Vector((0, r[3], r[0])) for r in prof]
    rows, F = fold_rows(rows, cents, [0.02, 0.012, 0.0, 0.0, 0.0], 11, edge_fade=0.06, closed=False)
    push_out_arms(rows, 0.40, z1=1.28, x=0.955)
    wt = w_shoulders(0.75)
    return [Piece("mantle_tier", "L3_Plaszcz", "velvet", "tier", wt, rows=rows, closed=False, fold=F,
                  double={"thick": 0.024, "style": "lining_outer", "slot": "silk", "density": 0.5},
                  inside=Vector((0, 0, 1.6)))]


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
    ragged(rows[0], 0.10, 0.06, 45, edge_fade=0.03)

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
    return pcs, rows, wt



def stand_collar(hb):
    """The tall stand collar: rises from the mantle round the neck, open in front, flaring out and back behind the
    head; its top edge burnt into irregular flame-like points (taller at the back). Soot wool outside, ember-red
    inside, both edges painted smouldering. Rigid with the UpperTorso."""
    C, R = 31, 6
    g = 52.0
    rows = []
    for j in range(R):
        s_ = j / (R - 1)
        row = []
        for i in range(C):
            t = math.radians(-90 + g + (360 - 2 * g) * i / (C - 1))
            back = max(math.sin(t), 0.0)
            front = max(-math.sin(t), 0.0)
            z_top = 2.30 + 0.42 * back ** 1.1 - 0.12 * front
            z = lerp(1.80, z_top, s_)
            a = 0.62 + 0.36 * s_ ** 1.25
            b = 0.50 + 0.42 * s_ ** 1.25
            x, y = G.se(t, a, b, lerp(2.4, 3.0, min(1.0, s_ * 2)))
            row.append(Vector((x, y + 0.04 + 0.10 * s_ ** 1.5 * back, z)))
        rows.append(row)
    push_out_head(rows, hb, 0.06)
    if cut3():  # v3: flame teeth of very uneven height (0.07..0.25, +-50% round the mean) and spacing
        ragged(rows[-1], 0.05, 0.25, 83, edge_fade=0.08, spacing=(0.9, 2.9), width=(0.5, 1.4),
               along=lambda p, dz: setattr(p, "z", p.z - dz), depth=(0.28, 1.0))
    else:
        ragged(rows[-1], 0.05, 0.20, 81, edge_fade=0.08, spacing=(1.1, 2.6), width=(0.6, 1.3),
               along=lambda p, dz: setattr(p, "z", p.z - dz))
    for i, p in enumerate(rows[-2]):  # the row under the points keeps clear of them
        p.z = min(p.z, rows[-1][i].z - 0.08)
    return [Piece("stand_collar", "L3_Plaszcz", "velvet", "collar", "UpperTorso", rows=rows, closed=False,
                  double={"thick": 0.026, "style": "lining_collar", "slot": "silk"}, inside=Vector((0, 0.04, 2.1)))]


def head_pt(hb, theta, z, out):
    """A point on the head surface (ray from the head axis at height z, angle theta deg; -90 = the face) + out."""
    d = Vector((math.cos(math.radians(theta)), math.sin(math.radians(theta)), 0.0))
    o = Vector((0, 0, z))
    hit = hb.ray_cast(o, d, 3.0)
    h = (hit[0] - o).length if hit[0] is not None else 0.6
    return o + d * (h + out)


# v3 horns on the brow's top row: column -> (height, sideways lean, outward tilt) (fractions of the height)
HORNS3 = {2: (0.07, -0.55, 0.35), 4: (0.22, -0.45, 0.15), 7: (0.31, 0.12, 0.05), 9: (0.09, 0.6, 0.4),
          11: (0.19, 0.55, 0.28)}


def bone_mask(hb):
    """The bone half-mask: a brow plate with five small horns of uneven height, a nose ridge, two cheek guards
    wrapping round the face's front corners; the eyes stay free. A leather strap round the head with a brass buckle
    and two tails at the back. Rigid head accessory (weights: Head)."""
    pcs = []
    out = 0.055
    wt = "Head"
    # brow plate
    C = 15
    horns = {2: 0.08, 4: 0.15, 7: 0.25, 10: 0.13, 12: 0.07}
    rows = []
    for j, s_ in enumerate((0.0, 0.33, 0.66, 1.0)):
        row = []
        for i in range(C):
            f = i / (C - 1)
            th = -90 - 64 + 128 * f
            e = abs(2 * f - 1)
            zb = 2.80 + 0.05 * e ** 1.5 + 0.03 * (1 - math.exp(-(e / 0.08) ** 2)) * 0
            zt = 3.02 - 0.05 * e ** 2
            z = lerp(zb, zt, s_)
            p = head_pt(hb, th, z, out + 0.012 * (1 - e) + 0.01 * s_)
            if cut3() and j == 3 and i in HORNS3:  # v3: 3 big + 2 small horns, each at its own angle
                h, lean, tilt = HORNS3[i]
                rad = Vector((p.x, p.y, 0)).normalized()
                tang = Z.cross(rad).normalized()
                p.z += h
                p += tang * (lean * h) + rad * (tilt * h)
            elif cut3() and j == 2 and i in HORNS3 and HORNS3[i][0] > 0.15:  # a thicker base under a big horn
                p.z += 0.03
                p += Vector((p.x, p.y, 0)).normalized() * 0.008
            elif j == 3 and i in horns:
                h = horns[i]
                p.z += h
                p += (p - Vector((0, 0, p.z))).normalized() * (0.25 * h)
            row.append(p)
        rows.append(row)
    pcs.append(Piece("mask_brow", "L5_Maska", "bone", "bone", wt, rows=rows, closed=False,
                     double={"thick": 0.03, "style": "bone", "slot": "bone"}, inside=Vector((0, 0, 2.9))))
    # nose ridge (a pointed tongue down from the brow between the eyes)
    rows = []
    for z, w in ((2.86, 9.0), (2.72, 7.0), (2.60, 4.5), (2.50, 1.2)):
        rows.append([head_pt(hb, -90 + w * k, z, out + 0.03 * (1 - abs(k))) for k in (-1, 0, 1)])
    pcs.append(Piece("mask_nose", "L5_Maska", "bone", "bone", wt, rows=rows[::-1], closed=False,
                     double={"thick": 0.03, "style": "bone", "slot": "bone"}, inside=Vector((0, 0, 2.7))))
    # cheek guards
    for sx, nm in ((1.0, "L"), (-1.0, "R")):
        rows = []
        for s_ in (0.0, 0.25, 0.5, 0.75, 1.0):
            z = lerp(2.30, 2.84, s_)
            inner = lerp(64.0, 33.0, s_ ** 0.6)
            outer = lerp(76.0, 84.0, s_)
            row = []
            for k in range(5):
                th = -90 + sx * lerp(inner, outer, k / 4)
                row.append(head_pt(hb, th, z, out))
            rows.append(row if sx > 0 else row[::-1])
        pcs.append(Piece(f"mask_cheek_{nm}", "L5_Maska", "bone", "bone", wt, rows=rows, closed=False,
                         double={"thick": 0.03, "style": "bone", "slot": "bone"},
                         inside=Vector((0, 0, 2.6))))
    if cut3():  # v3: one thin strap round the back of the head and a small round buckle (no box, no tails)
        path = [head_pt(hb, -90 + 60 + 240 * k / 19, 2.90, 0.026) for k in range(20)]
        pcs.append(Piece("mask_strap", "L5_Maska", "leather", "strap", wt,
                         rows=G.tube_rows(path, 0.016, 4, closed_path=False), closed=True, uvmode="norm",
                         caps=(path[0], path[-1]), inside=Vector((0, 0, 2.90))))
        bk = head_pt(hb, 104, 2.90, 0.04)
        o = Vector((bk.x, bk.y, 0)).normalized()
        side = Z.cross(o).normalized()
        ring = [bk + side * (math.cos(2 * math.pi * q / 8) * 0.045) + Z * (math.sin(2 * math.pi * q / 8) * 0.04)
                for q in range(8)]
        pcs.append(Piece("mask_buckle", "L5_Maska", "metal", "silver", wt, rows=G.tube_rows(ring, 0.011, 3),
                         closed=True, uvmode="norm", inside=bk))
        tongue = [bk - side * 0.045, bk + side * 0.05]
        pcs.append(Piece("mask_prong", "L5_Maska", "metal", "silver", wt,
                         rows=G.tube_rows(tongue, 0.008, 3, closed_path=False), closed=True, uvmode="norm",
                         caps=(tongue[0], tongue[1]), inside=bk, share="mask_prong"))
        return pcs
    # the strap round the head (behind the brow plate's ends)
    path = [head_pt(hb, -90 + 60 + 240 * k / 19, 2.92, 0.03) for k in range(20)]
    pcs.append(Piece("mask_strap", "L5_Maska", "leather", "strap", wt,
                     rows=G.tube_rows(path, 0.03, 4, closed_path=False), closed=True, uvmode="norm",
                     caps=(path[0], path[-1]), inside=Vector((0, 0, 2.92))))
    bk = head_pt(hb, 90, 2.92, 0.07)
    v, f = G.prism([(-0.06, -0.05), (0.06, -0.05), (0.06, 0.05), (-0.06, 0.05)], 0.025, bk, G.mat_look(Y), dome=0.01)
    pcs.append(Piece("mask_buckle", "L5_Maska", "metal", "silver", wt, verts=v, faces=f, inside=bk))
    for k, (dx, ln) in enumerate(((-0.07, 0.34), (0.06, 0.26))):
        top = head_pt(hb, 90 + dx * 120, 2.89, 0.05)
        rows = []
        for q in range(4):
            c = top + Vector((dx * 0.4 * q / 3, 0.02 * q / 3, -ln * q / 3))
            rows.append([c - X * 0.03, c + X * 0.03])
        pcs.append(Piece(f"mask_tail_{k}", "L5_Maska", "leather", "strap", wt, rows=rows[::-1], closed=False,
                         double={"thick": 0.008, "style": "strap", "slot": "leather"},
                         inside=top + Y * 0.2))
    return pcs


MASK4_HOLES = {(2, 3), (2, 4), (3, 3), (3, 4), (2, 7), (2, 8), (3, 7), (3, 8)}


def bone_mask4(hb):
    """v4: a symmetric bone mask over the upper half of the face (both sides, the eyes seen through two holes),
    a brow ridge over the holes, a ridge down the nose, the lower edge dipping at the nose and rising to the
    cheekbones; two horns grow from the temples, sweeping back and up, each its own length and angle (the left long
    and steep, the right shorter and lower); one thin strap round the back of the head. A shell with rims but no
    inner faces (they face the head). Rigid head accessory (weights: Head), under 450 triangles."""
    pcs = []
    wt = "Head"
    C, span = 13, 78.0
    zr = [None, None, 2.61, 2.69, 2.77, 2.86, 2.95, 3.02]
    rows = []
    for j in range(len(zr)):
        row = []
        for i in range(C):
            f = i / (C - 1)
            th = -90 - span + 2 * span * f
            e = abs(2 * f - 1)
            # the lower edge: a point at the nose, two cheekbone points, rising to the temples
            z0 = 2.44 + 0.15 * e ** 1.5 - 0.05 * max(0.0, 1 - e / 0.12) - 0.035 * math.exp(-((e - 0.62) / 0.1) ** 2)
            if j == 0:
                z = z0
            elif j == 1:
                z = lerp(z0, 2.61, 0.5)
            elif j == 7:  # the top edge: a widow's peak over the nose
                z = 3.02 - 0.05 * e ** 2 + 0.05 * max(0.0, 1 - e / 0.2)
            else:
                z = zr[j]
            # shaped eye holes (slanted, a frown): the inner top corners down, the outer bottom corners up,
            # the top arched (cols 3..5 the wearer's right hole, 7..9 the left; 5 / 7 next to the nose)
            if j == 4 and i in (5, 7):
                z -= 0.04
            elif j == 4 and i in (4, 8):
                z += 0.015
            elif j == 2 and i in (3, 9):
                z += 0.035
            elif j == 2 and i in (4, 8):
                z -= 0.012
            out = 0.05 + 0.014 * (1 - e)
            if j == 4:  # the brow ridge over the eye holes
                out += 0.022 * (1 - e ** 3)
            if i == C // 2 and j <= 3:  # the nose ridge
                out += 0.035 - 0.008 * j
            if j in (2, 3) and 0.1 < e < 0.7:  # the holes' rims sink a little (the eye sockets)
                out -= 0.008
            row.append(head_pt(hb, th, z, out))
        rows.append(row)
    p = Piece("mask_face", "L5_Maska", "bone", "bone4", wt, rows=rows, closed=False, uvmode="norm",
              double={"thick": 0.03, "style": "bone4", "slot": "bone", "rim_only": True},
              inside=Vector((0, 0, 2.7)))
    p.holes = set(MASK4_HOLES)
    MASK4_UV[:] = []
    for j, i in MASK4_HOLES:
        cc = p.col_cum[i]
        MASK4_UV.append((i / (C - 1), (i + 1) / (C - 1), cc[j] / cc[-1], cc[j + 1] / cc[-1]))
    pcs.append(p)
    # the horns: from the temples, back and up (left: long and steep; right: shorter, flatter, more to the back)
    for nm, th, ln, up, back, outw, r0 in (("L", -90 + 72, 0.86, 0.70, 0.55, 0.34, 0.095),
                                           ("R", -90 - 72, 0.64, 0.40, 0.80, 0.42, 0.085)):
        base = head_pt(hb, th, 2.92, 0.035)
        rad = Vector((base.x, base.y, 0)).normalized()
        d_end = (rad * outw + Y * back + Z * up).normalized()
        d_mid = (rad * 0.9 + Y * 0.25 + Z * 0.35).normalized()
        m = 6
        path = []
        for k in range(m):
            s_ = k / (m - 1)
            # a quadratic curve: out of the temple first, then sweeping back and up
            p1 = base + d_mid * (ln * 0.45)
            p2 = base + d_mid * (ln * 0.30) + d_end * (ln * 0.80)
            path.append(base * (1 - s_) ** 2 + p1 * (2 * s_ * (1 - s_)) + p2 * s_ ** 2)
        rows = G.tube_rows(path, lambda s_, r0=r0: r0 * (1.0 - 0.86 * s_ ** 0.9), 5, closed_path=False)
        tip = path[-1] + (path[-1] - path[-2]).normalized() * 0.04
        pcs.append(Piece(f"mask_horn_{nm}", "L5_Maska", "bone", "horn4", wt, rows=rows, closed=True,
                         uvmode="norm", caps=(None, tip), inside=path[2]))
    # one thin strap round the back of the head
    path = [head_pt(hb, -90 + 80 + 200 * k / 8, 2.84, 0.022) for k in range(9)]
    pcs.append(Piece("mask_strap", "L5_Maska", "leather", "strap", wt,
                     rows=G.tube_rows(path, 0.016, 3, closed_path=False), closed=True, uvmode="norm",
                     inside=Vector((0, 0, 2.84))))
    return pcs


def pendant():
    """A glowing coal in a dark-brass cage (cap + four bent claws) on a chain from under the collar."""
    top = Vector((0.40, -0.565, 1.44)) if cut4() else Vector((0, -0.60, 1.48))  # v4: on the left chest, clear
    r = random.Random(17)                                                     # of the wrap's diagonal edge
    prof = [(0.03, -0.02), (0.095, 0.05), (0.115, 0.13), (0.095, 0.21), (0.04, 0.26)]
    rows = G.lathe(top - Z * 0.27, Z, prof, 7)
    for row in rows:
        for q in row:
            d = Vector((q.x - top.x, q.y - top.y, 0))
            if d.length > 1e-4:
                q += d.normalized() * r.uniform(-0.016, 0.016)
    pcs = [Piece("pendant_coal", "L5_Ozdoby", "bone", "coal", "UpperTorso", rows=rows, closed=True, uvmode="norm",
                 caps=(top - Z * 0.30, top - Z * 0.01), inside=top - Z * 0.15)]
    rows = G.lathe(top, Z, [(0.075, -0.03), (0.088, 0.0), (0.088, 0.03), (0.05, 0.06), (0.02, 0.075)], 8)
    pcs.append(Piece("pendant_cap", "L5_Ozdoby", "metal", "cage", "UpperTorso", rows=rows, closed=True,
                     uvmode="norm", caps=(None, top + Z * 0.08)))
    for k in range(3):
        a = math.radians(-90 + 120 * k + 60)
        o = Vector((math.cos(a), math.sin(a) * 0.9, 0))
        path = [top + o * 0.086, top + o * 0.132 - Z * 0.13, top + o * 0.10 - Z * 0.24]
        pcs.append(Piece(f"pendant_claw_{k}", "L5_Ozdoby", "metal", "silver_plain", "UpperTorso",
                         rows=G.tube_rows(path, 0.011, 3, closed_path=False), closed=True, uvmode="norm",
                         caps=(path[0], path[-1]), share="claws", inside=path[1]))
    bail = top + Z * 0.11
    pcs.append(Piece("pendant_bail", "L5_Ozdoby", "metal", "silver_plain", "UpperTorso",
                     rows=G.tube_rows([bail + Vector((0, math.sin(2 * math.pi * q / 8) * 0.03,
                                                          math.cos(2 * math.pi * q / 8) * 0.03)) for q in range(8)],
                                      0.01, 3), closed=True, uvmode="norm", inside=bail, share="claws"))
    for sx in (1, -1):
        a0 = Vector((sx * 0.32, -0.46, 1.70))
        if cut4():
            a0 = Vector((0.66, -0.36, 1.72)) if sx > 0 else Vector((0.16, -0.47, 1.77))
        pcs += chain_tube(a0, bail + Vector((0, 0, 0.02)),
                          Vector((sx * 0.04, -0.06, -0.03)), f"chain_pend{'L' if sx > 0 else 'R'}", wire=0.011)
    if cut3():  # v3: the coal is a Neon part (no light); the only PointLight is in the collar
        K.CFG["neon"].append((top - Z * 0.17 + Vector((0, -0.05, 0)), 0.07, "UpperTorso"))
    else:
        K.CFG["glow"].append((top - Z * 0.15 + Vector((0, -0.18, 0)), 0.6))
    return pcs


def clasps(left, right, nl, nr):
    pcs = ember_clasp(left, nl, 0.13, "clasp_L", gem_r=0.05) + ember_clasp(right, nr, 0.13, "clasp_R", gem_r=0.05)
    pcs += chain_tube(left + Vector((0, -0.01, -0.03)), right + Vector((0, -0.01, -0.03)),
                      Vector((0, -0.05, -0.14)), "chain_clasp", wire=0.013)
    return pcs


def wrap_clasps():
    """v4: three brass flame clasps with ember stones down the wrap's diagonal edge (the fourth, the sash's, sits
    where the edge meets the sash at the right hip): each a little in from the edge, on the flap."""
    pcs = []
    zs = [q.z for q in WRAP_EDGE]
    for k, z in enumerate((1.60, 1.27, 0.93)):
        j = max(i for i in range(len(zs) - 1) if zs[i] <= z)
        f = (z - zs[j]) / (zs[j + 1] - zs[j])
        e = WRAP_EDGE[j].lerp(WRAP_EDGE[j + 1], f)
        rad = Vector((e.x, e.y, 0)).normalized()
        tang = Z.cross(rad).normalized()  # counter-clockwise: from the flap's body towards its edge
        n = (rad + Vector((0, -0.35, 0))).normalized()
        c = e - tang * 0.07 + n * 0.035
        wt = {"UpperTorso": ss(0.32, 0.64, z), "LowerTorso": 1 - ss(0.32, 0.64, z)}
        pcs += ember_clasp(c, n, (0.17, 0.155, 0.15)[k], f"wrap_clasp_{k}", "L5_Ozdoby", w_fixed(wt),
                           gem_r=0.042)
    return pcs


def belt_pt(t, out=0.0):
    zc = 0.15 + 0.10 * math.cos(math.radians(t))
    x, y = G.se(math.radians(t), 0.792 + out, 0.528 + out, 2.4)
    return Vector((x, y + 0.01, zc))


def waist_pt(t, out=0.0, z=0.48):
    x, y = G.se(math.radians(t), 0.762 + out, 0.492 + out, 2.4)
    return Vector((x, y, z))


SASH_Z = (0.33, 0.63)  # v4: the bandage sash's bottom / top


def sash_pt(t, out=0.0, z=None):
    """v4: a point on the sash's lower edge (or at height z) at angle t, `out` studs off it."""
    z = SASH_Z[0] if z is None else z
    x, y = G.se(math.radians(t), 0.774 + out, 0.506 + out, 2.4)
    return Vector((x, y, z))


def sash():
    """v4: one wide sash of ash bandages (0.30 high, a slight bulge, the wraps drawn on a slant) instead of the two
    belts; a lumpy knot at the left front with two long ragged tails; the last flame clasp of the wrap's row on it
    at the right hip, where the diagonal edge meets it."""
    pcs = []
    tw = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    C = 30
    lo, hi = SASH_Z
    prof = ((lo, -0.014), (lo + 0.02, 0.004), ((lo + hi) / 2 - 0.04, 0.020), ((lo + hi) / 2 + 0.05, 0.016),
            (hi - 0.02, 0.002), (hi, -0.016))
    rows = [[] for _ in prof]
    rr = random.Random(211)
    wob = [rr.uniform(-0.006, 0.006) for _ in range(C)]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        tilt = 0.025 * math.sin(math.radians(t) + 0.7)  # the sash sits a touch lower over the right hip
        for k, (z, dr) in enumerate(prof):
            rows[k].append(sash_pt(t, dr + wob[i] * (0 < k < len(prof) - 1), z + tilt))
    pcs.append(Piece("sash", "L4_Pas", "linen", "sash", tw, rows=rows, closed=True, inside=Vector((0, 0, 0.48))))
    # the knot (left front) and its two tails
    kt = -52.0
    kc = sash_pt(kt, 0.05, (lo + hi) / 2 - 0.02)
    o = outward(kt)
    sd = Z.cross(o).normalized()
    path = [kc + sd * (math.cos(2 * math.pi * q / 8) * 0.085) + Z * (math.sin(2 * math.pi * q / 8) * 0.075)
            + o * (0.02 * math.sin(4 * math.pi * q / 8)) for q in range(8)]
    rows = fur_tube(path, lambda f_: (0.050, 0.046), 6, True, 213, lump=0.16)
    pcs.append(Piece("sash_knot", "L4_Pas", "linen", "bandage_knot", tw, rows=rows, closed=True, uvmode="norm",
                     inside=kc))
    c = sash_pt(-136.0, 0.03, (lo + hi) / 2 + 0.01)
    n = (outward(-136.0) + Vector((0, -0.3, 0))).normalized()
    pcs += ember_clasp(c, n, 0.13, "sash_flame", "L4_Pas", tw, gem_r=0.045)
    pcs += vials()
    pcs += pouch()
    pcs += book3()
    pcs += ash_strips()
    return pcs


def belts():
    if cut4():
        return sash()
    pcs = []
    tw = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    C = 28
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        for k, (dr, dz) in enumerate(((-0.016, -0.07), (0.0, -0.075), (0.0, 0.075), (-0.016, 0.07))):
            rows[k].append(waist_pt(t, dr, 0.48 + dz))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", tw, rows=rows, closed=True, inside=Vector((0, 0, 0.48))))
    # the buckle: a dark-brass hexagon plate, a brass flame with an ember stone on it
    o = outward(-90)
    c = waist_pt(-90, 0.025)
    hexo = [(0.15 * math.cos(math.radians(60 * k + 30)), 0.15 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
    v, f = G.prism(hexo, 0.03, c, G.mat_look(o), dome=0.01)
    pcs.append(Piece("belt_buckle", "L4_Pas", "metal", "pauldron", tw, verts=v, faces=f, inside=c))
    pcs += ember_clasp(c + o * 0.035, o, 0.12, "belt_flame", "L4_Pas", tw, gem_r=0.05)
    for k, t in enumerate((-40, 0, 40, 90, 140, 180, 220)):
        cc = waist_pt(t, 0.0)
        rows = G.lathe(cc, outward(t), [(0.024, 0.0), (0.02, 0.012)], 6)
        pcs.append(Piece(f"stud_{k}", "L4_Pas", "metal", "silver_plain", tw, rows=rows, closed=True, uvmode="norm",
                         caps=(None, cc + outward(t) * 0.022), share="studs"))
    # the belt's tongue hanging down the front left of the buckle, a brass tip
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
    # the slanted hip belt (high on the left), a small brass buckle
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
    pcs += book3() if cut3() else book()
    pcs += ash_strips()
    return pcs


def vials():
    """Two ember vials on the left front hip in leather loops: smoked glass, a glowing orange liquid, brass caps."""
    pcs = []
    specs = ((-52.0, 0.24), (-64.0, 0.29))
    if cut4():  # v4: behind the left hip (the front stays clean for the wrap's clasps)
        specs = ((34.0, 0.24), (47.0, 0.29))
    for k, (t, h) in enumerate(specs):
        top = (sash_pt(t, 0.085) + Z * 0.01) if cut4() else belt_pt(t, 0.085) - Z * 0.03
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
    """A leather pouch at the left back hip with a flap and a small brass flame button."""
    t = 72.0
    o = outward(t)
    c = (sash_pt(t, 0.10) - Z * 0.10) if cut4() else belt_pt(t, 0.10) - Z * 0.12
    rot = G.mat_look(o)
    wt = w_fixed(w_trunk(c))
    v, f = G.rounded_box(c, (0.24, 0.11, 0.20), 0.03, rot, 1)
    pcs = [Piece("pouch", "L4_Pas", "leather", "pouch", wt, verts=v, faces=f, inside=c)]
    fc = c + o * 0.062 + Z * 0.04
    v, f = G.rounded_box(fc, (0.25, 0.02, 0.13), 0.008, rot, 1)
    pcs.append(Piece("pouch_flap", "L4_Pas", "leather", "belt", wt, verts=v, faces=f, inside=fc))
    pcs += ember_clasp(fc + o * 0.02 - Z * 0.03, o, 0.05, "pouch_button", "L4_Pas", wt, gem_r=0.018)
    return pcs


BOOK_T = -118.0


def skirt_like(p):
    """The weights of the over-robe's skirt (v4 softened) at p: what hangs on the skirt moves with it."""
    return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER, 0.3 + 0.32 * ss(-0.5, -1.4, p.z))


BOOK3_T = 124.0
BOOK4_T = 152.0


def book3():
    """v3: the grimoire behind the right hip (seen from the player's camera behind): 1.5x the v2 book, hanging on two
    chains ~0.5 studs under the hip belt, lying on the skirt's flare; tooled leather covers, brass corners and
    clasp, a big ember stone on the cover (a Neon part in the game)."""
    t = BOOK3_T
    W, H, T = 0.51, 0.66, 0.18
    ztop = belt_pt(t).z - 0.50
    lift = 0.07
    if cut4():  # v4: ~40% more area, 0.3 lower, further out from the hip, more to the side (out of the outline)
        t = BOOK4_T
        W, H, T = 0.61, 0.79, 0.20
        ztop = belt_pt(BOOK3_T).z - 0.80
        lift = 0.24
    zc = ztop - 0.03 - H / 2
    up = (on_skirt(t, ztop) - on_skirt(t, ztop - H)).normalized()
    side = Vector((-math.sin(math.radians(t)), math.cos(math.radians(t)), 0))
    o = side.cross(up).normalized()
    if o.dot(outward(t)) < 0:
        o = -o
    c = on_skirt(t, zc, 0.0) + o * (T / 2 + lift)
    rot = G.mat_look(o, up)
    ax = rot @ X
    upr = rot @ Z
    wt = w_fixed(skirt_like(c))
    pcs = []
    v, f = G.rounded_box(c, (W - 0.04, T - 0.045, H - 0.04), 0.008, rot, 1)
    pcs.append(Piece("book_pages", "L4_Pas", "linen", "book_pages", wt, verts=v, faces=f, inside=c))
    for k, sg in enumerate((1, -1)):
        cc = c + o * (sg * (T / 2 - 0.012))
        v, f = G.rounded_box(cc, (W, 0.024, H), 0.008, rot, 1)
        pcs.append(Piece(f"book_cover_{k}", "L4_Pas", "leather", "book_cover", wt, verts=v, faces=f, inside=cc,
                         share="book_cover"))
    sc = c - ax * (W / 2 - 0.006)
    v, f = G.rounded_box(sc, (0.04, T, H), 0.014, rot, 1)
    pcs.append(Piece("book_spine", "L4_Pas", "leather", "belt", wt, verts=v, faces=f, inside=sc))
    for k, (sx_, sz_) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        cc = c + o * (T / 2 + 0.005) + ax * (sx_ * (W / 2 - 0.05)) + upr * (sz_ * (H / 2 - 0.05))
        tri = [(sx_ * 0.06, sz_ * 0.06), (sx_ * -0.06, sz_ * 0.06), (sx_ * 0.06, sz_ * -0.06)]
        if sx_ * sz_ < 0:
            tri = tri[::-1]
        v, f = G.prism(tri, 0.016, cc, rot)
        pcs.append(Piece(f"book_corner_{k}", "L4_Pas", "metal", "silver_plain", wt, verts=v, faces=f, inside=cc,
                         share="book_corner"))
    cl = c + ax * (W / 2 + 0.008)
    v, f = G.rounded_box(cl, (0.04, T + 0.04, 0.09), 0.008, rot, 1)
    pcs.append(Piece("book_clasp", "L4_Pas", "metal", "silver", wt, verts=v, faces=f, inside=cl))
    gc = c + o * (T / 2 + 0.006)
    if cut4():  # v4: the Neon stone 0.16 across on a bigger flame
        pcs += ember_clasp(gc + upr * 0.01, o, 0.19, "book_flame", "L4_Pas", wt, gem_r=0.085)
        K.CFG["neon"].append((gc + o * 0.05 - upr * 0.014, 0.08, wt))
    else:
        pcs += ember_clasp(gc + upr * 0.01, o, 0.15, "book_flame", "L4_Pas", wt, gem_r=0.07)
        K.CFG["neon"].append((gc + o * 0.035 - upr * 0.012, 0.05, wt))
    rt = c + upr * (H / 2 + 0.035)
    ring = [rt + ax * (math.cos(2 * math.pi * q / 8) * 0.04) + upr * (math.sin(2 * math.pi * q / 8) * 0.04)
            for q in range(8)]
    pcs.append(Piece("book_ring", "L4_Pas", "metal", "silver_plain", wt, rows=G.tube_rows(ring, 0.011, 3),
                     closed=True, uvmode="norm", inside=rt, share="claws"))
    for k, dt in enumerate((-7.0, 9.0)):
        a = sash_pt(t + dt * 0.8, 0.02) if cut4() else belt_pt(t + dt, 0.035)
        b = rt + upr * 0.035
        cw = w_fixed(skirt_like((a + b) / 2))
        pcs += chain_tube(a, b, o * 0.03 + Vector((0, 0, -0.02)), f"chain_book{k or ''}", layer="L4_Pas", weights=cw,
                          wire=0.013, seg=9)
    return pcs


def book():
    """The grimoire on a chain at the right front hip: a page block, tooled leather covers and spine, brass
    corners, a brass clasp strap over the fore edge, an ember stone on the cover, a ring and chain to the hip belt."""
    t = BOOK_T
    o = outward(t)
    c = belt_pt(t, 0.15) - Z * 0.36
    rot = G.mat_look(o)
    ax = rot @ X  # across the cover
    wt = w_fixed(w_trunk(c + Z * 0.12))
    W, H, T = 0.34, 0.44, 0.13
    pcs = []
    v, f = G.rounded_box(c, (W - 0.03, T - 0.035, H - 0.03), 0.006, rot, 1)
    pcs.append(Piece("book_pages", "L4_Pas", "linen", "book_pages", wt, verts=v, faces=f, inside=c))
    for k, sg in enumerate((1, -1)):
        cc = c + o * (sg * (T / 2 - 0.009))
        v, f = G.rounded_box(cc, (W, 0.018, H), 0.006, rot, 1)
        pcs.append(Piece(f"book_cover_{k}", "L4_Pas", "leather", "book_cover", wt, verts=v, faces=f, inside=cc,
                         share="book_cover"))
    sc = c - ax * (W / 2 - 0.005)
    v, f = G.rounded_box(sc, (0.03, T, H), 0.01, rot, 1)
    pcs.append(Piece("book_spine", "L4_Pas", "leather", "belt", wt, verts=v, faces=f, inside=sc))
    up = rot @ Z
    for k, (sx_, sz_) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        cc = c + o * (T / 2 + 0.004) + ax * (sx_ * (W / 2 - 0.035)) + up * (sz_ * (H / 2 - 0.035))
        tri = [(sx_ * 0.04, sz_ * 0.04), (sx_ * -0.04, sz_ * 0.04), (sx_ * 0.04, sz_ * -0.04)]
        if sx_ * sz_ < 0:
            tri = tri[::-1]
        v, f = G.prism(tri, 0.012, cc, rot)
        pcs.append(Piece(f"book_corner_{k}", "L4_Pas", "metal", "silver_plain", wt, verts=v, faces=f, inside=cc,
                         share="book_corner"))
    cl = c + ax * (W / 2 + 0.006)
    v, f = G.rounded_box(cl, (0.03, T + 0.03, 0.06), 0.006, rot, 1)
    pcs.append(Piece("book_clasp", "L4_Pas", "metal", "silver", wt, verts=v, faces=f, inside=cl))
    pcs.append(gem(c + o * (T / 2 + 0.004), o, 0.035, "book_gem", "L4_Pas", wt, share="amber"))
    pcs[-1].style = "amber"
    rt = c + up * (H / 2 + 0.03)
    ring = [rt + ax * (math.cos(2 * math.pi * q / 8) * 0.03) + up * (math.sin(2 * math.pi * q / 8) * 0.03)
            for q in range(8)]
    pcs.append(Piece("book_ring", "L4_Pas", "metal", "silver_plain", wt, rows=G.tube_rows(ring, 0.009, 3),
                     closed=True, uvmode="norm", inside=rt, share="claws"))
    pcs += chain_tube(belt_pt(t - 6, 0.03), rt + up * 0.03, Vector((0, 0, -0.02)) + o * 0.02, "chain_book",
                      layer="L4_Pas", weights=wt, wire=0.012, seg=8)
    pcs += chain_tube(belt_pt(t + 8, 0.03), rt + up * 0.03, Vector((0, 0, -0.03)) + o * 0.02, "chain_book2",
                      layer="L4_Pas", weights=wt, wire=0.012, seg=8)
    return pcs


def ash_strips():
    """Ash cloth strips hanging from the belt (two at the back, one at the front left), burnt at the ends; they
    move with the skirt under them."""
    pcs = []
    specs = ((112.0, 1.25, 0.15), (138.0, 0.95, 0.12), (-34.0, 0.70, 0.12))
    if cut3():  # v3: to the knees (z -0.6 .. -1.0), each its own length and width, clear of the book
        specs = ((58.0, 1.42, 0.17), (90.0, 1.10, 0.13), (-34.0, 0.98, 0.14), (242.0, 1.22, 0.12))
    if cut4():  # v4: the knot's two tails at the left front, two at the back (clear of the vials, pouch, book)
        specs = ((-46.0, 1.02, 0.15), (-60.0, 0.74, 0.12), (94.0, 1.16, 0.13), (114.0, 1.44, 0.17))
    for k, (t, ln, wd) in enumerate(specs):
        rows = []
        n = 4 if cut3() else 3
        z0 = 0.40 if cut4() else 0.46
        zs = [z0 - ln * q / 6 for q in range(7)]
        for z in zs:
            mid = on_skirt(t, min(z, z0 - 0.02), 0.05 + 0.004 * (z0 - z))
            side = Vector((-math.sin(math.radians(t)), math.cos(math.radians(t)), 0))
            rows.append([mid + side * (wd * (q / (n - 1) - 0.5)) for q in range(n)])
        rows = rows[::-1]
        if cut3():
            ragged(rows[0], 0.10, 0.08, 191 + k, spacing=(0.7, 1.6), width=(0.5, 1.1), depth=(0.3, 1.0))
            for i, q in enumerate(rows[1]):
                q.z = max(q.z, rows[0][i].z + 0.05)
        else:
            ragged(rows[0], 0.04, 0.06, 91 + k, spacing=(0.8, 1.6), width=(0.6, 1.0))

        def wt(p, t=t):
            return w_skirt(p, 0.3 + 0.18 * skirt_back(p), LOWER, 0.3 + 0.32 * ss(-0.5, -1.4, p.z))
        pcs.append(Piece(f"ash_strip_{k}", "L4_Pas", "linen", "strip", wt, rows=rows, closed=False,
                         double={"thick": 0.008, "style": "strip", "slot": "linen"},
                         inside=on_skirt(t, 0.0, -0.3)))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 bracers, rings


def bracers():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cc = Vector((sx * 0.96, -0.01, 0.0))
        prof = [(0.09, 0.212, 0.240), (0.10, 0.232, 0.256), (0.32, 0.244, 0.250), (0.33, 0.228, 0.234)]
        rows = [G.ring(cc + Z * z, a, b, 2.4, 14) for z, a, b in prof]
        pcs.append(Piece("bracer_" + side, "L5_Ozdoby", "metal", "bracer", side + "LowerArm", rows=rows,
                         closed=True, inside=cc + Z * 0.2))
        o = Vector((sx, 0, 0))
        st = cc + o * 0.245 + Z * 0.21
        pcs += ember_clasp(st, o, 0.07, f"bracer_flame_{side}", "L5_Ozdoby", side + "LowerArm", gem_r=0.025)
    return pcs


def rings(body):
    """A brass ring with an ember stone on each hand (the left a heavier signet), fitted round the hand."""
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cc = Vector((sx * 0.958, -0.015, -0.20))
        hw = 0.026 if sx > 0 else 0.018
        rows = [G.ring(cc + Z * dz, 0.122 + dr, 0.205 + dr, 2.6, 14) for dz, dr in
                ((-hw, 0.0), (-hw * 0.8, 0.014), (hw * 0.8, 0.014), (hw, 0.0))]
        fr = K.pose_frames(body, (side + "Hand",))
        K.push_out_body(rows, fr, w_fixed({side + "Hand": 1.0}),
                        lambda q, cc=cc: Vector((q.x - cc.x, q.y - cc.y, 0)).normalized(), reach=0.08, tol=0.01)
        pcs.append(Piece("ring_" + side, "L5_Ozdoby", "metal", "silver_plain", side + "Hand", rows=rows,
                         closed=True, inside=cc, share="ring_band"))
        o = Vector((0, -1, 0))
        front = max(rows[1], key=lambda q: -q.y)
        pcs.append(gem(front + o * 0.01, o, 0.032 if sx > 0 else 0.024, "ring_gem_" + side, "L5_Ozdoby",
                       side + "Hand", share="amber"))
        pcs[-1].style = "amber"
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
        # the shaft to mid-shin wrapped in ash bandages, a loose bandage roll on top with a hanging end
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.274, 0.280), (a.z + 0.14, 0.300, 0.306),
                (-1.66, 0.302, 0.308), (-1.52, 0.308, 0.314)]
        rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
        pcs.append(Piece("boot_shaft_" + side, "L6_Buty", "linen", "bandage", w_foot(side), rows=rows, closed=True,
                         inside=Vector((sc.x, sc.y, a.z + 0.2))))
        path = [Vector((sc.x + math.cos(2 * math.pi * k / 12) * 0.318, sc.y + math.sin(2 * math.pi * k / 12) * 0.324,
                        -1.50 - 0.025 * math.sin(2 * math.pi * k / 12 + sx))) for k in range(12)]
        rows = fur_tube(path, lambda f: (0.045, 0.040), 6, True, 51 if sx > 0 else 53, lump=0.12)
        pcs.append(Piece("wrap_boot_" + side, "L6_Buty", "linen", "bandage", side + "LowerLeg", rows=rows,
                         closed=True, uvmode="norm", inside=Vector((sc.x, sc.y, -1.50))))
        o = Vector((sx * 0.6, -0.8, 0)).normalized()
        top = Vector((sc.x, sc.y, -1.50)) + o * 0.35
        rows = []
        for q in range(4):
            cc = top + Vector((0, 0, -0.22 * q / 3)) + o * (0.012 * q)
            sd = Z.cross(o).normalized()
            rows.append([cc - sd * 0.035, cc + sd * 0.035])
        pcs.append(Piece("wrap_tail_" + side, "L6_Buty", "linen", "strip", side + "LowerLeg", rows=rows[::-1],
                         closed=False, double={"thick": 0.008, "style": "strip", "slot": "linen"},
                         inside=top - o * 0.2))
        for k, (z, r0) in enumerate(((a.z + 0.03, 0.262), (a.z + 0.21, 0.312))):
            rows = [G.ring(Vector((sc.x, sc.y, zz)), rr, rr + 0.006, 2.0, 12) for zz, rr in
                    ((z - 0.03, r0), (z - 0.026, r0 + 0.016), (z + 0.026, r0 + 0.016), (z + 0.03, r0))]
            wt = side + "LowerLeg" if k else w_foot(side)
            pcs.append(Piece(f"boot_strap_{side}_{k}", "L6_Buty", "leather", "strap", wt, rows=rows, closed=True,
                             inside=Vector((sc.x, sc.y, z))))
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
    K.CFG["neon"] = []
    if cut3() and not cut4():  # v3: the outfit's only PointLight, inside the collar behind the head (WPISY.md)
        K.CFG["glow"].append((Vector((0, 0.40, 2.12)), 5.0))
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
    pcs += rings(body)
    pcs += pendant()
    belt_like = [p for p in bl if p.kind == "grid" and p.name in ("belt", "hip_belt")]
    if long_cloak():
        trunk = [p for p in rb + belt_like if p.kind == "grid" and not p.name.startswith("sleeve")]
        outer, orows, owt = cloak(rb, trunk)
        j = min(range(len(orows)), key=lambda jj: abs(orows[jj][0].z - 1.50))
        lft, rgt = orows[j][0], orows[j][-1]
    else:
        outer, owt = capelet()
        lft, rgt = outer[0].rows[2][0], outer[0].rows[2][-1]
        if v2():
            outer = outer + mantle_tier()
    pcs += outer
    pcs += stand_collar(hb)
    pcs += bone_mask4(hb) if cut4() else bone_mask(hb)
    if cut4():
        pcs += wrap_clasps()
        return pcs
    nl = (Vector((lft.x, lft.y, 0)).normalized() * 0.4 + Vector((0, -1, 0))).normalized()
    nr = (Vector((rgt.x, rgt.y, 0)).normalized() * 0.4 + Vector((0, -1, 0))).normalized()
    pcs += clasps(lft + nl * 0.03, rgt + nr * 0.03, nl, nr)
    return pcs


TITLES = {
    "v1a": "Popielny Arcymag v1a - grafitowa szata z tlacym sie rabkiem, postrzepiona popielna kapa z pieczecia ognia, "
           "wysoki kolnierz, maska z kosci",
    "v1b": "Popielny Arcymag v1b - popielna szata, dlugi plaszcz sadzy z pieczecia ognia, wysoki kolnierz, maska z kosci",
    "v2": "Popielny Arcymag v2 - v1a + druga warstwa kapy z sadzy (szersze barki), pieczec nizej, adamaszek tonalny, "
          "wieksza ksiega, ciemniejsza kosc maski",
    "v3": "Popielny Arcymag v3 - popielaty grafit, asymetryczna wypalona kapa, tyl szaty w 3 jezykach, ksiega za prawym "
          "biodrem (Neon), maska z kosci z rogami, hierarchia zaru",
    "v4": "Popielny Arcymag v4 - szata zapinana na skos (lewy bark - prawe biodro, 4 zapinki-plomienie), pas z bandazy, "
          "maska z kosci z 2 rogami, zar tylko na kolnierzu i rabku, wieksza ksiega",
}

LAYER_NAMES = {"L1_Spodnia": "szata spodnia (welna) + rekawy-bandaze + spodnie",
               "L2_Szata": "szata wierzchnia (welna z adamaszkiem plomieni, tlacy sie postrzepiony rabek)",
               "L3_Plaszcz": "kapa / plaszcz (welna, wypalone brzegi) + wysoki kolnierz (sadza, podszewka zaru)",
               "L4_Pas": "pas (skora) z klamra-plomieniem, pas biodrowy, ksiega na lancuchu, 2 fiolki, sakwa, "
                         "popielne pasy",
               "L5_Ozdoby": "wisior z weglem w klatce, zapinki-plomienie, karwasze z runami zaru, pierscienie",
               "L5_Maska": "polmaska z kosci na rzemieniu (sztywna ozdoba glowy)",
               "L6_Buty": "buty (skora) z bandazami, mosiezne klamry"}


LAYER_NAMES_V4 = {"L4_Pas": "szeroki pas z popielnych bandazy z wezlem, ksiega na lancuchach, 2 fiolki i sakwa za lewym "
                            "biodrem, popielne pasy",
                  "L5_Ozdoby": "wisior z weglem, 3 zapinki-plomienie na skosie szaty, karwasze z runami zaru, "
                               "pierscienie",
                  "L5_Maska": "symetryczna maska z kosci (gorna polowa twarzy, 2 rogi, rzemien; sztywna ozdoba glowy)",
                  "L2_Szata": "szata wierzchnia zapinana na skos (lewy bark - prawe biodro), rozciecie z prawego "
                              "przodu, tyl w 3 jezykach, adamaszek plomieni, tlacy sie rabek"}


def make_neon(body, specs):
    """Render stand-ins for the game's Neon parts (not layered clothing, not in the GLB, not counted): small emissive
    icospheres skinned like the part they sit on. specs [(centre, radius, weights)]."""
    import bmesh
    mat = bpy.data.materials.new("neon")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = tuple(P.hexf(NEON)) + (1.0,)
    em.inputs["Strength"].default_value = 3.5
    outn = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    obs = []
    for k, (c, r, wt) in enumerate(specs):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        me = bpy.data.meshes.new(f"neon_{k}")
        bm.to_mesh(me)
        bm.free()
        ob = lclib.link(bpy.data.objects.new(f"neon_{k}", me))
        ob.location = (0, 0, 0)
        for v in me.vertices:
            v.co = v.co + c
        me.materials.append(mat)
        w = wt(c) if callable(wt) else {wt: 1.0}
        for b, x in w.items():
            if x > 1e-3:
                ob.vertex_groups.new(name=b).add(list(range(len(me.vertices))), x, "REPLACE")
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = body.arm
        ob.parent = body.arm
        obs.append(ob)
    return obs


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    G.ROW_UNIFORM = cut4()
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    sty = styles(variant)
    if cut3():  # v3: wool, not velvet: the render's sheen caught the blue sky and read navy (Roblox has no sheen)
        for p in pcs:
            if p.slot == "velvet":
                p.slot = "linen"
        K.SLOT_PROPS["silk"] = (0.5, 0.0, 0.1, 0.0)
    K.CFG.update({"bg": GRAPHITE, "shadow_prefixes": ("chain_", "clasp_", "pendant", "vial", "book", "mask"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Szata", "L3_Plaszcz", "L4_Pas"),
                  "glow_col": (1.0, 0.62, 0.30),
                  "title_roblox": f"Popielny Arcymag {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, "
                                  "bez sheen, bez swiatla zaru"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4 if cut4() else 6, fill=0.05 if cut4() else 0.0)
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    if True:  # embroidery light can push a channel past 1: the cloth's soft knee
        mx = albedo.max(axis=2, keepdims=True)
        albedo = albedo * np.where(mx > 0.92, (0.92 + (mx - 0.92) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"pa_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"pa_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"pa_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"pa_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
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
    atlas_img.name = f"pa_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # GLB without the template head (the repo is public: no Roblox template meshes in it)
    glb = os.path.join(out, f"{variant}_popielny_arcymag.glb")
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
    neon = make_neon(body, K.CFG.get("neon", []))
    if render:
        result["sheet"] = K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        if os.environ.get("MS_SHEET_ONLY"):  # quick look while iterating
            return result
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
    out = measurements_base(variant, r, count)
    if cut4():
        out["akcesoria"] = {
            "wysoki kolnierz (spekany popiol, zar na gornej krawedzi)": 1,
            "maska z kosci (symetryczna, 2 otwory na oczy, 2 rogi, rzemien)": 1,
            "ksiega na 2 lancuchach (okladki, narozniki, klamra, plomien z kamieniem Neon)": 1,
            "wisior z weglem (klatka, lancuszek) na lewej piersi": 1,
            "zapinki-plomienie na skosie szaty": count(("wrap_clasp_",)) // 2 + 1,
            "pas z popielnych bandazy + wezel z 2 koncami": 1,
            "karwasze z runami zaru (+ plomien)": 2, "pierscienie z kamieniem": 2,
            "fiolki zaru (tyl lewego biodra)": count(("vial_",)) // 3, "sakwa z guzikiem": 1,
            "popielne pasy": count(("ash_strip",)), "bandaze butow (walek + koniec)": 2,
            "klamry butow": count(("boot_buckle",))}
        out["pointlight"] = "brak (tylko Neon: wegiel wisiora, kamien ksiegi; zar malowany)"
        out["materialy"]["kosc (maska)"] = "#DDD0B0"
        out["materialy"]["len (pas z bandazy, popielne pasy)"] = "#B8B0A4"
    return out


def measurements_base(variant, r, count):
    return {
        "rzecz": "postac.popielny_arcymag", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000,
        "warstwy": dict(LAYER_NAMES, **LAYER_NAMES_V4) if cut4() else LAYER_NAMES,
        "materialy": {"welna (szaty, kapa/plaszcz, kolnierz)": [pal()["under"], pal()["robe"], pal()["outer"],
                                                                 SOOT3_L if cut3() else SOOT_L]
                      + ([ASH_G_D, ASH_G_W, ASH_BURN] if cut3() else []),
                      "jedwab (podszewki zaru)": EMBER_D, "len (bandaze, popielne pasy)": ASH_PALE,
                      "kosc (maska)": BONE, "mosiadz ciemny (klamry, zapinki, karwasze, klatka, okucia)": BRASS,
                      "skora (pasy, buty, okladka ksiegi, rzemien maski)": LEATHER,
                      "zar (wegiel, kamienie, fiolki) - cieply akcent": [EMBER, EMBER_R]},
        "akcesoria": {"wysoki kolnierz z tlacymi sie zebami": 1, "maska z kosci (czolo, nos, policzki, rzemien)": 1,
                      "ksiega na lancuchu (okladki, narozniki, klamra, kamien)": 1,
                      "wisior z weglem (klatka, lancuszek)": 1, "zapinki-plomienie z kamieniem zaru": 2,
                      "karwasze z runami zaru (+ plomien)": 2, "pierscienie z kamieniem": 2,
                      "klamra pasa (plomien, kamien) + jezyk z okuciem": 1, "cwieki pasa": count(("stud_",)),
                      "fiolki zaru": count(("vial_",)) // 3, "sakwa z guzikiem": 1,
                      "popielne pasy przy pasie": count(("ash_strip",)), "bandaze butow (wałek + koniec)": 2,
                      "klamry butow": count(("boot_buckle",))},
        "neon_poza_warstwami": ["kamien na okladce ksiegi (Neon)", "wegiel wisiora (Neon)"] if cut3() else [],
        "pointlight": "1, w kolnierzu za glowa" if cut3() else "wisior",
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
