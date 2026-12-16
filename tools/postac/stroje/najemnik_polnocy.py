"""Outfit "Najemnik Polnocy" (postac.najemnik_polnocy): the Warrior's northern mercenary kit on body B v3
(tools/postac/cialo_b.py).

Brief (Producent, R04): the signature from the player's camera (behind, above) is a heavy fur cloak on the
shoulders with a big standing fur collar (the outline: broad, shaggy shoulders), held in front by a clasp of a
stylised bone wolf skull (no blood). Details: leather lamellar (small leather plates laced with cord), braided
thongs, a necklace of fangs, wrapped forearms, a belt with a hatchet and a knife, fur boots / leg wraps, runic iron
fittings. Palette: grey-brown wolf fur (stripes, light tips, never one colour), dark leather, iron, bone, one warm
accent (rust wool and copper). Unlike the Strażnik Bramy (red, quilting, fur on a half-cloak): a northern
barbarian, a massive fur mantle as the outline, lamellar, bone.

Layers (separate objects, each a future layered accessory or rigid part, one 1024 atlas):
  L1_Spodnia   a rust wool tunic (knee-length skirt split front and back, a tablet-woven hem band), long rust
               sleeves, baggy dark wool trousers
  L2_Lamelka   the lamellar cuirass: 6 tiers of laced leather plates (v1b: iron plates) and a leather yoke over the
               shoulders; 6 lamellar tassets on the hips (gaps show the tunic)
  L3_Plaszcz   a long dark wool cloak to the calves with a rust tablet-woven border (v1b: a wolf-pelt cloak); the
               fur mantle over the shoulders and upper arms (ragged hem, locks of very different length) and a big
               standing fur collar
  L4_Pas       a wide leather belt with an iron buckle and runic iron plaques; a braided leather cord tied at the
               front (two braided ends, copper caps, bone beads); a hatchet tucked in at the front right (ash haft,
               leather grip, iron bearded head with runes); a knife in a leather sheath with copper fittings
  L5_Ozdoby    the wolf-skull clasp (bone skull on a runic iron disc, iron rings, chain), a necklace of fangs with
               copper beads on a braided thong, leather-wrapped forearms with runic iron plates, twisted iron arm
               rings
  L6_Buty      leather shoes, fur leg wraps (onuce) to mid-shin with a ragged fur cuff, crossed leather garters

Versions (renders art/zespol/postac/najemnik_polnocy/vN_*; later fixes apply to every variant, so the v1a / v1b
renders show those versions as they were made):
  v1a  wool cloak with a rust tablet-woven border + fur mantle and collar, leather lamellar, wolf-skull clasp
  v1b  the whole cloak a wolf pelt, iron lamellae (from the player's camera one fur blob) -> v1a chosen
  v2   (default) v1a + fur painted as clumps of long thin strands with light tips (v1 read as scales), a standing
       fur ruff behind the head, the skull with slanted eye sockets, brow and a long snout, a lighter grey collar,
       a stitched wolf emblem on the cloak's back, the cloak lining pushed out of the legs (0 clipping)
  v3   (the critic's R04 notes on v2) fur painted as big clumps (bundles of sub-locks, dark #3E3328
       roots, a warm #6C5844 mid front and back, #9C958A tips on about half), the mantle on a plain grid UV (no
       smear over the shoulders), a wolf pelt's head lying on the back of the collar with two ears standing ~0.3
       over it behind the head, a rust roundel emblem ~57% of the back with a bone wolf outline, an A-line kirtle
       (the skirt and the lowest tasset tier flare to ~2.0 below the hands' reach, the belt 1.53), the cloak wider
       below the hips with 5 deep folds, pleat lines, worn spots, a dried-mud hem and a 0.10 tablet border, the
       forearm wraps ~15% slimmer with skewed strips of different width and a loose end with a copper ring
  v4   (the critic's R04 notes on v3) the back's signature at 1x: the wolf pelt's head ~1.4x bigger with
       ears ~0.45 over the collar and a bone muzzle, the mantle ~0.3 shorter at the back with its hem broken into
       7 uneven clumps, the emblem higher and ~1.17x bigger (it shows under the fur from the player's camera), the
       fur a little lighter with ~60% fewer light tips and a softer relief (a smoother collar roll, more segments),
       iron without the light blotches, varied engraved runes (no OXOX), clean bone with a soft AO, the rust wool
       darker with seams, creases and worn spots on the big panels, slate-blue trousers (#2F4652), the wolf-skull
       clasp 1.3x bigger on a bigger iron disc with a copper rim
  v5   (the critic's R04 notes on v4: the back weaker than the front) v4's 7 boxy hem clumps gone: the
       back's hem cut in the mantle itself into 6 tapering locks (0.16-0.34 long, 2-3 columns wide, tips leaning,
       uneven gaps), 3 longer strands falling from the shoulders over the upper arms and 4 deep V notches at the
       sides (the trapezoid outline broken), the fur smooth-shaded with nearly no lump noise, true-length UVs round
       the collar; the pelt's head with a modelled muzzle standing ~0.22 out back and down, painted grey -> cream
       (no white mask), dark eye sockets as soft shadows, ears ~0.1 lower and laid 15 degrees back; the emblem
       woven into a lighter cloak (atlas mean ~#3E3933, was near black): faded rust #7E3626, no light outline, a
       dark wolf head cut out of it, worn edges, 1.25x bigger; broad painted cloak folds and hem wear; the rune
       plaques darker (#5A5E64) with ~30% less contrast; the tassets' names fixed (4 flaps, not 6)
  v6   (default; the critic's notes on v5, the last pass before the owner) the pelt's head light cream-grey
       (#B8B0A2 forehead and muzzle, the modelled muzzle kept) with dark outlined eye sockets and nose (at 1x
       behind: a light spot with two dark ears); the back's hem re-cut in the same mantle mesh (columns moved to the
       back, no new triangles) into 6 locks 0.08-0.30 long leaning -15..+15 degrees, two merged into one wider clump,
       one flat gap; the 3 flat arm strands removed, their triangles spent on 2 more mantle rows round the shoulders'
       curve and rounded side notches (no facets or sharp corners); the fur strokes fanning from the nape down and
       out, ~30% less stroke contrast, 3 lighter grizzled bands (#A39A8C) down the spine; the woven emblem as a rust
       (#A2442F) roundel shield ~25% bigger with a ~4 px light copper (#B0643A) rim (a warm accent at 1x)

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/najemnik_polnocy.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|v3|v4|v5|v6|both] [--no-render] [--fast]
The kit (najemnik_polnocy_geo / _kit / _paint) is the Mag Szronu v4 kit (zespol/postac/mag_szronu-v4, itself the
Kapłan Świtu v4 kit) with wolf fur, bone, wood and iron painters added.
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
import najemnik_polnocy_geo as G  # noqa: E402
import najemnik_polnocy_paint as P  # noqa: E402
import najemnik_polnocy_kit as K  # noqa: E402
from najemnik_polnocy_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402,F401
from najemnik_polnocy_kit import (w_trunk, w_arm, w_leg, w_foot, w_shoulders, w_fixed, head_bvh,  # noqa: E402,F401
                                  push_out_head, push_out_arms, fold_rows, gem, hull_radius, grid_bvh)

ATLAS = K.ATLAS
VARIANT = "v1a"
K.SLOTS += ["fur", "bone", "wood", "iron"]
K.SLOT_PROPS.update({
    "fur": (0.95, 0.0, 0.30, 0.0), "bone": (0.62, 0.0, 0.0, 0.0), "wood": (0.70, 0.0, 0.0, 0.0),
    "iron": (0.52, 0.85, 0.0, 0.0), "metal": (0.40, 0.95, 0.0, 0.0), "linen": (0.92, 0.0, 0.12, 0.0),
    "velvet": (0.90, 0.0, 0.40, 0.0), "silk": (0.80, 0.0, 0.20, 0.0), "leather": (0.66, 0.0, 0.0, 0.0)})

# palette: grey-brown wolf fur, dark leather, iron, bone; rust wool and copper as the one warm accent
RUST = "#8A3A26"  # the tunic (rust wool)
RUST_L = "#A2442F"  # the tablet-woven borders' ground
RUST_D = "#5E2719"
WOOL = "#4A443E"  # the cloak (dark warm grey wool)
WOOL_D = "#35302B"
TROUSERS = "#3E3832"
LAM = "#6A4A32"  # leather lamellae (medium brown: they stand off the dark belts)
LAM_D = "#3E2B1E"
LEATHER = "#2E2219"  # dark leather (belts, straps)
LEATHER_M = "#4A3526"
BOOT = "#3A2A1E"
IRON = "#70747A"
IRON_D = "#4E5258"
BONE = "#D3C5A4"
BONE_D = "#A8987A"
COPPER = "#B0643A"
RAWHIDE = "#C9B48E"
WOOD = "#6B4A2E"
SOCKET = "#1E1915"
CORD = LEATHER_M
FUR_FAMS = (("#4A3D30", "#8F7D66", "#DACDB2"), ("#3A2E22", "#6C5844", "#B09A78"), ("#4E4A44", "#9C958A", "#DCD6C8"))
FUR_UNDER = "#5A4C3E"
FUR_GREY = (("#46423C", "#8E887E", "#D0C9BB"), ("#3E3329", "#7E6E5C", "#C9BCA2"), ("#2E2A26", "#5A554E", "#A8A196"))


def iron_lam():
    """v1b: iron lamellae on dark leather instead of leather plates."""
    return VARIANT == "v1b"


def fur_cloak():
    """v1b: the cloak itself is a wolf pelt (the mantle and the cloak read as one mass of fur)."""
    return VARIANT == "v1b"


def v2():
    return VARIANT not in ("v1a", "v1b")


def v3():
    return VARIANT not in ("v1a", "v1b", "v2")


def v4():
    return VARIANT not in ("v1a", "v1b", "v2", "v3")


def v5():
    return VARIANT not in ("v1a", "v1b", "v2", "v3", "v4")


def v6():
    return VARIANT not in ("v1a", "v1b", "v2", "v3", "v4", "v5")


def apply_v4_palette():
    """v4 (the critic's R04 notes on v3): the rust wool ~1 tone darker (towards #7A3324), one cool element of
    direction C (the trousers #2F4652); the emblem keeps its own brighter rust (#A2442F)."""
    global RUST, RUST_L, RUST_D, TROUSERS
    RUST, RUST_L, RUST_D, TROUSERS = "#7A3324", "#8E3B29", "#4E1E14", "#2F4652"


def apply_v5_palette():
    """v5: the cloak's wool lighter (it rendered near black: the target is ~#3A3632 after the shading)."""
    global WOOL, WOOL_D
    WOOL, WOOL_D = V5_WOOL, "#45403B"


V5_WOOL = "#4C463F"


def outward(t_deg):
    return Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))


def ray_hull(bvh, z, t_deg, cy=0.0, fallback=0.6):
    """The distance from the axis (0, cy) to a grid BVH's outermost surface at height z in direction t (a ray cast
    from outside towards the axis)."""
    ar = math.radians(t_deg)
    o = Vector((3.0 * math.cos(ar), cy + 3.0 * math.sin(ar), z))
    h = bvh.ray_cast(o, Vector((-math.cos(ar), -math.sin(ar), 0)), 3.5)
    if h[0] is None:
        return fallback
    return math.hypot(h[0].x, h[0].y - cy)


def push_out_from(rows, bvh, margin, centre_fn):
    """Points closer to the axis than a BVH's surface + margin (along the ray from centre_fn(p)) are moved out."""
    moved = 0
    for row in rows:
        for k, p in enumerate(row):
            c = centre_fn(p)
            d = p - c
            if d.length < 1e-6:
                continue
            dn = d.normalized()
            o = c + dn * 3.0
            hit = bvh.ray_cast(o, -dn, 3.0)
            if hit[0] is None:
                continue
            h = (hit[0] - c).length
            if d.length < h + margin:
                row[k] = c + dn * (h + margin)
                moved += 1
    return moved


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
# Najemnik painter layers

TIERS = {}  # piece style -> [(sv_bottom, sv_top)] of the visible lamella tiers (filled when the pieces are built)


def lay_lamellae(key, plate_w=0.085, lace=RUST, iron=False, seed=3):
    """Lamellae: per tier a row of narrow plates (rounded lower corners, a dark gap between them, each a slightly
    different tone, the lower edge lit, the top under the tier above shaded), two lace holes per plate and a cord
    (rust wool; rawhide in the v1b iron variant) running across the plates through them; plates raised in the
    height map, gaps and holes sunk. Tier bands come from TIERS[key] (studs along the piece height)."""
    def f(cv):
        tiers = TIERS.get(key, [])
        if not tiers:
            return
        r = random.Random(seed)
        scale = cv.H / max(1e-3, TIERS.get(key + "_H", cv.H))
        k = np.ones((cv.h, cv.w), np.float32)
        hg = np.zeros((cv.h, cv.w), np.float32)
        lace_c = P.rgb8(P.hexf(lace))
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for ti, (s0, s1) in enumerate(tiers):
            s0, s1 = s0 * scale, s1 * scale
            th = s1 - s0
            m_t = (cv.sv >= s0) & (cv.sv < s1 + 0.02)
            if not m_t.any():
                continue
            # plates across the row (the row's length: the canvas width, half-offset every other tier)
            n = max(3, int(round(cv.W / plate_w)))
            pw = cv.W / n
            off = 0.5 * pw if ti % 2 else 0.0
            u = (cv.su + cv.W / 2 + off) / pw
            idx = np.floor(u)
            fu = u - idx
            tone = np.zeros_like(fu)
            for q in range(int(n) + 2):
                tone = np.where(idx == q, 1.0 + r.uniform(-0.10, 0.10), tone)
            # height within the tier: 0 at the lower edge, 1 at the top
            tv = np.clip((cv.sv - s0) / max(1e-3, th), 0, 1)
            gap = np.exp(-(np.minimum(fu, 1 - fu) / 0.07) ** 2)
            # rounded lower corners: near the lower edge the gap widens into a notch
            corner = np.exp(-((np.minimum(fu, 1 - fu)) / 0.22) ** 2) * np.clip(1 - tv / 0.16, 0, 1)
            shade = tone * (1 - 0.70 * gap) * (1 - 0.55 * corner)
            shade *= 1 + 0.16 * np.clip(1 - tv / 0.10, 0, 1)  # lit lower edge
            shade *= 1 - 0.28 * np.clip((tv - 0.78) / 0.22, 0, 1)  # the tier above's shadow
            shade *= 1 + 0.07 * (0.5 - fu)  # light from the left on each slightly curved plate
            k = np.where(m_t, shade, k)
            hg = np.where(m_t, 0.35 * (1 - gap) - 0.25 * corner - 0.2 * np.clip((tv - 0.8) / 0.2, 0, 1), hg)
            # lace holes and the cord through them (at 0.62 of the tier, a second row at 0.30 on every 2nd plate)
            for hv, every in ((0.62, 1), (0.30, 2)):
                sv = s0 + th * hv
                _, y = cv.px(0, sv)
                lw = max(2, int(0.016 * cv.ppu))
                d.line((0, y, cv.w, y), fill=lace_c + (235,), width=lw)
                for q in range(-1, int(n) + 2, every):
                    for side in (0.22, 0.78):
                        su = (q + side) * pw - off - cv.W / 2
                        x, yy = cv.px(su, sv)
                        e = max(1.5, 0.012 * cv.ppu)
                        d.ellipse((x - e, yy - e, x + e, yy + e), fill=(26, 20, 16, 255))
                # cord twist: short dark ticks along the cord
                step = max(3, int(0.03 * cv.ppu))
                for x in range(0, cv.w, step):
                    d.line((x, y - lw / 2, x + step * 0.5, y + lw / 2), fill=(40, 22, 14, 120), width=1)
        cv.img = cv.img * k[..., None]
        if iron:  # iron plates: a bright rolled rim on every plate edge
            cv.img = np.minimum(cv.img * (1 + 0.0), 1.0)
        cv.hgt = cv.hgt + hg
        a = np.asarray(lay, np.float32) / 255.0
        al = a[..., 3:4]
        cv.img = cv.img * (1 - al) + a[..., :3] * al
        cv.hgt = np.maximum(cv.hgt, al[..., 0] * 0.55)
        # scuffs on the plates
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), cv.rng)
        cv.mul(1 + 0.06 * n2)
    return f


def lay_yoke(key, col=LAM_D):
    """Above the last tier: the leather yoke over the shoulders, a darker leather with a stitched seam line."""
    def f(cv):
        tiers = TIERS.get(key, [])
        if not tiers:
            return
        scale = cv.H / max(1e-3, TIERS.get(key + "_H", cv.H))
        top = tiers[-1][1] * scale
        m = cv.sv > top + 0.01
        c = P.hexf(col)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), cv.rng)
        fill = c[None, None, :] * (1 + 0.10 * n)[..., None]
        cv.img = np.where(m[..., None], fill, cv.img)
        sc = P.rgb8(P.hexf(RAWHIDE))

        def draw(d):
            for s in (top + 0.04, top + 0.16):
                _, y = cv.px(0, s)
                step = max(4, int(0.035 * cv.ppu))
                for x in range(0, cv.w, step):
                    d.line((x, y, x + step * 0.5, y), fill=sc, width=max(1, int(0.008 * cv.ppu)))
        cv.overlay(draw, relief=0.3)
    return f


def lay_tablet(where, width, offset=0.0, ground=RUST_L, line=BONE, motif_col=BONE):
    """A tablet-woven border (rust ground, bone lines, a row of diamonds with a hooked rune between)."""
    return [lay_band(where, width, ground, line, motif="diamonds", motif_col=motif_col, spacing=width * 1.1,
                     offset=offset, motif_size=0.34),
            lay_band(where, width * 0.18, RUST_D, RUST_D, motif="dots", motif_col=line, lines=0, spacing=1,
                     offset=offset + width)]


def lay_patch(su, sv, w, h, col, seed=1, rot=0.0):
    """A sewn repair patch: a slightly different cloth, a dark outline, coarse stitches round it."""
    def f(cv):
        r = random.Random(seed)
        c = P.rgb8(P.hexf(col))
        x, y = cv.px(su, sv)
        W, H = w * cv.ppu / 2, h * cv.ppu / 2
        ca, sa = math.cos(rot), math.sin(rot)
        pts = []
        for k in range(10):
            a = 2 * math.pi * k / 10
            px, py = math.copysign(abs(math.cos(a)) ** 0.4, math.cos(a)) * W, \
                math.copysign(abs(math.sin(a)) ** 0.4, math.sin(a)) * H
            px *= r.uniform(0.92, 1.05)
            py *= r.uniform(0.92, 1.05)
            pts.append((x + ca * px - sa * py, y + sa * px + ca * py))

        def draw(d):
            d.polygon(pts, fill=c + (255,), outline=(24, 20, 16, 255))
            for k in range(len(pts)):
                x0, y0 = pts[k]
                x1, y1 = pts[(k + 1) % len(pts)]
                for t in np.linspace(0, 1, 5)[:-1]:
                    xm, ym = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    dx, dy = (x - xm), (y - ym)
                    L = math.hypot(dx, dy) or 1
                    e = 0.025 * cv.ppu
                    d.line((xm - dx / L * e, ym - dy / L * e, xm + dx / L * e, ym + dy / L * e),
                           fill=P.rgb8(P.hexf(RAWHIDE)) + (230,), width=max(1, int(0.008 * cv.ppu)))
        cv.overlay(draw, relief=0.35)
    return f


def lay_spiral(turns=3.0, period=0.11, gap=0.18, col=None):
    """Leather strips wound round a tube (forearm wraps, a grip): diagonal bands with a dark gap between turns, the
    upper edge of each strip lit (it overlaps the turn above)."""
    def f(cv):
        ph = (cv.U * turns + cv.sv / period) % 1.0
        g = np.exp(-(np.minimum(ph, 1 - ph) / (gap * 0.5)) ** 2)
        lit = np.exp(-((ph - 0.12) / 0.08) ** 2)
        cv.mul((1 - 0.55 * g) * (1 + 0.18 * lit))
        cv.hgt = cv.hgt + (0.3 - 0.6 * g).astype(np.float32)
    return f


def lay_pelt_seams(n=4, seed=5):
    """v1b: the wolf-pelt cloak's panels: a few wavy vertical seams (dark, with stitches across them)."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for i in range(n):
                su = (-0.5 + (i + 0.5 + r.uniform(-0.15, 0.15)) / n) * cv.W
                pts = []
                for k in range(24):
                    sv = cv.H * k / 23
                    pts.append(cv.px(su + 0.05 * math.sin(sv * 4.0 + i), sv))
                d.line(pts, fill=(30, 24, 18, 230), width=max(2, int(0.02 * cv.ppu)))
                for x, y in pts[::2]:
                    e = 0.03 * cv.ppu
                    d.line((x - e, y - e * 0.3, x + e, y + e * 0.3), fill=(70, 54, 38, 220), width=1)
        cv.overlay(draw, relief=-0.4)
    return f


def engrave_runes(col="#2A2C30", rows=(0.5,), size=0.22, gap=1.6, border=True):
    """Runes engraved in iron: a row (or rows) of runes along the piece, a groove border."""
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            for rv in rows:
                y = cv.h * (1 - rv)
                rr = size * min(cv.h, cv.w) * 0.5
                n = max(1, int(cv.w / (rr * gap * 1.4)))
                for k in range(n):
                    P.rune(d, (k + 0.5) * cv.w / n, y, rr, c, k * 3 + int(rv * 10))
            if border:
                w = max(1, int(0.01 * cv.ppu))
                d.rectangle((w, w, cv.w - w, cv.h - w), outline=c, width=w)
        cv.overlay(draw, relief=-0.5)
    return f


def lay_emblem(su, sv, r, col=RUST_L, thread=BONE):
    """v2: a big stitched emblem on the cloak's back below the mantle: a ring of runes round a stylised wolf head
    (pointed ears, a long muzzle, slanted eyes) in rust wool appliqué with bone-coloured stitching."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        tc = P.rgb8(P.hexf(thread))
        dk = P.rgb8(P.hexf(RUST_D))

        def draw(d):
            x, y = cv.px(su, sv)
            R = r * cv.ppu
            w = max(2, int(0.022 * cv.ppu))
            d.ellipse((x - R, y - R, x + R, y + R), outline=c, width=int(w * 2.2))
            d.ellipse((x - R * 0.80, y - R * 0.80, x + R * 0.80, y + R * 0.80), outline=c, width=w)
            for k in range(12):
                a = 2 * math.pi * k / 12 - math.pi / 2
                P.rune(d, x + math.cos(a) * R * 0.90, y + math.sin(a) * R * 0.90, R * 0.07, tc, k)
            # the wolf head (front view): ears, brow, cheeks, muzzle to a point
            hp = [(-0.42, -0.62), (-0.26, -0.18), (0.0, -0.30), (0.26, -0.18), (0.42, -0.62), (0.46, -0.05),
                  (0.34, 0.22), (0.14, 0.40), (0.0, 0.62), (-0.14, 0.40), (-0.34, 0.22), (-0.46, -0.05)]
            pts = [(x + px * R * 0.86, y + py * R * 0.86) for px, py in hp]
            d.polygon(pts, fill=c)
            d.line(pts + [pts[0]], fill=tc, width=max(1, int(w * 0.6)))
            for sx in (-1, 1):
                e = [(x + sx * 0.10 * R, y - 0.02 * R), (x + sx * 0.26 * R, y - 0.10 * R), (x + sx * 0.22 * R,
                                                                                            y + 0.02 * R)]
                d.polygon(e, fill=dk)
                d.line((x + sx * 0.30 * R * 0.72, y - 0.55 * R * 0.72, x + sx * 0.16 * R * 0.72, y - 0.25 * R * 0.72),
                       fill=dk, width=w)
            d.polygon([(x - 0.07 * R, y + 0.34 * R), (x + 0.07 * R, y + 0.34 * R), (x, y + 0.44 * R)], fill=dk)
            d.line((x, y - 0.18 * R, x, y + 0.30 * R), fill=dk, width=max(1, int(w * 0.6)))
        cv.overlay(draw, relief=0.5)
    return f


def lay_sheath_tooling(col="#1E1712"):
    def f(cv):
        c = P.rgb8(P.hexf(col))

        def draw(d):
            w = max(1, int(0.008 * cv.ppu))
            for fr in (0.18, 0.82):
                d.line((cv.w * fr, 0, cv.w * fr, cv.h), fill=c, width=w)
            for k in range(6):
                y = cv.h * (0.1 + 0.8 * k / 5)
                d.line((cv.w * 0.18, y, cv.w * 0.5, y + cv.h * 0.05), fill=c, width=w)
                d.line((cv.w * 0.82, y, cv.w * 0.5, y + cv.h * 0.05), fill=c, width=w)
        cv.overlay(draw, relief=-0.4)
    return f



# v3 painter layers ------------------------------------------------------------------------------------------------


def lay_pelt_face():
    """v3: the wolf pelt's face (sv 0 = the muzzle's tip, sv H = the crown, su across): a light blaze up the muzzle,
    light cheeks and brows, big dark slanted eyes, a dark nose; a dark saddle stays at the crown."""
    def f(cv):
        lc = P.rgb8(P.hexf("#A79C8A"))
        cream = P.rgb8(P.hexf("#B8AC94"))
        dk = P.rgb8(P.hexf(SOCKET))
        sad = P.rgb8(P.hexf("#352B22"))

        def draw(d):
            W, H = cv.W, cv.H
            pt = lambda u, v: cv.px(u * W / 2, v * H)  # noqa: E731
            d.polygon([pt(-0.9, 0.86), pt(0.9, 0.86), pt(1.0, 1.0), pt(-1.0, 1.0)], fill=sad + (200,))
            d.polygon([pt(-0.30, 0.02), pt(0.30, 0.02), pt(0.38, 0.40), pt(0.16, 0.66), pt(0.0, 0.58),
                       pt(-0.16, 0.66), pt(-0.38, 0.40)], fill=lc + (235,))
            for sx in (-1, 1):
                d.polygon([pt(sx * 0.38, 0.34), pt(sx * 0.92, 0.46), pt(sx * 1.0, 0.68), pt(sx * 0.58, 0.60)],
                          fill=cream + (225,))
                d.polygon([pt(sx * 0.16, 0.70), pt(sx * 0.66, 0.80), pt(sx * 0.70, 0.86), pt(sx * 0.20, 0.79)],
                          fill=cream + (200,))
                d.polygon([pt(sx * 0.12, 0.60), pt(sx * 0.42, 0.70), pt(sx * 0.66, 0.70), pt(sx * 0.44, 0.60),
                           pt(sx * 0.20, 0.54)], fill=dk + (255,))
            d.polygon([pt(-0.26, 0.0), pt(0.26, 0.0), pt(0.30, 0.09), pt(0.0, 0.15), pt(-0.30, 0.09)],
                      fill=dk + (255,))
        cv.overlay(draw, relief=0.2)
    return f


def lay_ear_inner():
    """v3: the ear's inner face lighter (cream), the rims and the tip dark."""
    def f(cv):
        t = np.clip(cv.sv / max(1e-3, cv.H), 0, 1)
        m = (np.abs(cv.U - 0.25) < 0.20 * (1 - t)) & (t < 0.80)
        c = P.hexf("#A08A6C")
        cv.img = np.where(m[..., None], cv.img * 0.25 + c[None, None, :] * 0.75, cv.img)
    return f


def lay_fold_streaks(n=9, seed=41):
    """v3: long thin pleat lines down the cloak (a darker crease beside a lit ridge), random length and lean."""
    def f(cv):
        r = random.Random(seed)
        dk = (24, 21, 18)
        lt = P.rgb8(P.hexf("#6A625A"))

        def draw(d):
            for k in range(n):
                su = (-0.5 + (k + 0.5 + r.uniform(-0.3, 0.3)) / n) * cv.W * 0.9
                top = cv.H * r.uniform(0.55, 0.95)
                bot = cv.H * r.uniform(0.0, 0.2)
                lean = r.uniform(-0.06, 0.06)
                pts = [cv.px(su + lean * (1 - (sv - bot) / (top - bot)), sv) for sv in np.linspace(bot, top, 8)]
                d.line(pts, fill=dk + (120,), width=max(2, int(0.022 * cv.ppu)))
                d.line([(x + max(2, int(0.02 * cv.ppu)), y) for x, y in pts], fill=lt + (60,),
                       width=max(1, int(0.012 * cv.ppu)))
        cv.overlay(draw, relief=-0.3)
    return f


def lay_scuffs(n=14, seed=21):
    """v3: worn spots on the wool: lighter threadbare patches (elongated across, fibrous), more of them low down and
    at the open edges, a few darned with coarse stitches."""
    def f(cv):
        r = random.Random(seed)
        lt = P.rgb8(P.hexf("#6E665C"))
        st = P.rgb8(P.hexf(RAWHIDE))

        def draw(d):
            for k in range(n):
                sv = cv.H * (r.random() ** 1.8) * 0.8 + 0.25
                half = cv.half_at(sv)
                su = r.uniform(-1, 1) * half * (0.9 if r.random() < 0.6 else 0.5)
                w, h = r.uniform(0.06, 0.16) * cv.ppu, r.uniform(0.03, 0.06) * cv.ppu
                x, y = cv.px(su, sv)
                for q in range(9):
                    dx, dy = r.uniform(-w, w), r.uniform(-h, h)
                    d.line((x + dx - w * 0.5, y + dy, x + dx + w * 0.5, y + dy + r.uniform(-2, 2)),
                           fill=lt + (90,), width=max(1, int(0.008 * cv.ppu)))
                if k % 4 == 0:
                    for q in range(5):
                        xx = x - w * 0.5 + q * w / 4
                        d.line((xx, y - h, xx + 2, y + h), fill=st + (200,), width=max(1, int(0.007 * cv.ppu)))
        cv.overlay(draw, relief=0.15)
    return f


def lay_mud(height=0.22, seed=29):
    """v3: a muddy band along the hem: dried mud (a warm dark brown-grey) up to ~height with a ragged top edge,
    darkest at the hem, a few splashes above it."""
    def f(cv):
        r = random.Random(seed)
        n = (P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.08), cv.rng) + 1) / 2  # value_noise is -1..1
        n2 = (P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.025), cv.rng) + 1) / 2
        edge = height * (0.75 + 0.5 * n)
        k = np.clip((edge - cv.sv) / (height * 0.35), 0, 1) * (0.62 + 0.3 * np.clip(1 - cv.sv / height, 0, 1))
        k = np.clip(k * (0.8 + 0.4 * n2), 0, 1)
        mud = P.hexf("#6E604C")  # dried mud: lighter than the dark wool
        cv.img = cv.img * (1 - k[..., None] * 0.8) + mud[None, None, :] * (k[..., None] * 0.8)
        mc = P.rgb8(mud)

        def draw(d):
            for q in range(int(cv.W * 26)):
                su = r.uniform(-0.5, 0.5) * cv.W
                sv = height * (0.8 + r.random() ** 2 * 1.6)
                x, y = cv.px(su, sv)
                rr = r.uniform(0.006, 0.02) * cv.ppu
                d.ellipse((x - rr, y - rr * 0.8, x + rr, y + rr * 0.8), fill=mc + (r.randint(120, 200),))
        cv.overlay(draw, relief=0.1)
    return f


def lay_emblem3(su, sv, r, col=RUST_L, thread=BONE):
    """v3: the cloak's emblem ~57% of the back's width: a filled rust (#A2442F) roundel with a thick bone rim and a
    ring of bone runes round a big wolf head (dark rust fill, a thick bone #D3C5A4 outline, bone eyes and nose):
    it reads from the player's camera at 1x."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        tc = P.rgb8(P.hexf(thread))
        dk = P.rgb8(P.hexf(RUST_D))

        def draw(d):
            x, y = cv.px(su, sv)
            R = r * cv.ppu
            w = max(2, int(0.028 * cv.ppu))
            d.ellipse((x - R, y - R, x + R, y + R), fill=c + (255,))
            d.ellipse((x - R, y - R, x + R, y + R), outline=tc, width=int(w * 1.4))
            d.ellipse((x - R * 0.78, y - R * 0.78, x + R * 0.78, y + R * 0.78), outline=tc, width=max(1, w // 2))
            for k in range(16):
                a = 2 * math.pi * k / 16 - math.pi / 2
                P.rune(d, x + math.cos(a) * R * 0.89, y + math.sin(a) * R * 0.89, R * 0.065, tc, k)
            hp = [(-0.44, -0.66), (-0.24, -0.20), (0.0, -0.30), (0.24, -0.20), (0.44, -0.66), (0.50, -0.06),
                  (0.36, 0.22), (0.15, 0.42), (0.0, 0.66), (-0.15, 0.42), (-0.36, 0.22), (-0.50, -0.06)]
            pts = [(x + px * R * 0.92, y + py * R * 0.92) for px, py in hp]
            d.polygon(pts, fill=dk + (255,))
            d.line(pts + [pts[0], pts[1]], fill=tc, width=w, joint="curve")
            for sx in (-1, 1):
                e = [(x + sx * 0.09 * R, y - 0.02 * R), (x + sx * 0.30 * R, y - 0.13 * R),
                     (x + sx * 0.25 * R, y + 0.04 * R)]
                d.polygon(e, fill=tc)
                d.line((x + sx * 0.34 * R * 0.80, y - 0.58 * R * 0.80, x + sx * 0.18 * R * 0.80,
                        y - 0.27 * R * 0.80), fill=tc, width=max(1, w // 2))
            d.polygon([(x - 0.09 * R, y + 0.40 * R), (x + 0.09 * R, y + 0.40 * R), (x, y + 0.52 * R)], fill=tc)
            d.line((x, y - 0.20 * R, x, y + 0.34 * R), fill=tc, width=max(1, w // 2))
        cv.overlay(draw, relief=0.5)
    return f


def lay_wrap_strips(k=3, period=0.12, seed=13):
    """v3: forearm wraps as 4-5 skewed turns of leather strips of different width (a three-start helix, warped so the
    strips vary), each strip's lower edge in shadow under the next one, its top edge lit, a slight tone per strip."""
    def f(cv):
        rr = random.Random(seed)
        s_ = cv.U * k + cv.sv / period
        s2 = s_ + 0.24 * np.sin(2 * math.pi * cv.sv / (period * 4.6) + 0.7)  # continuous round the arm
        idx = np.floor(s2).astype(np.int32)
        fr = s2 - idx
        tones = np.array([rr.uniform(0.86, 1.12) for _ in range(64)], np.float32)
        tone = tones[np.mod(idx, 64)]
        g = np.exp(-(np.minimum(fr, 1 - fr) / 0.045) ** 2)
        lit = np.exp(-((fr - 0.16) / 0.10) ** 2)
        cv.mul(tone * (1 - 0.62 * g) * (1 + 0.20 * lit))
        cv.hgt = (0.45 * fr - 0.45 * g).astype(np.float32)
    return f


# v4 painter layers ------------------------------------------------------------------------------------------------

# 14 runes (Elder Futhark-like strokes, x -1..1 across, y -1..1 down): each plate gets its own random sequence
RUNES4 = [
    [(0, -1, 0, 1), (0, -1, 0.6, -0.5), (0, -0.3, 0.6, -0.8)],  # fehu
    [(-0.5, 1, -0.5, -1), (-0.5, -1, 0.5, -0.4), (0.5, -0.4, 0.5, 1)],  # uruz
    [(0, -1, 0, 1), (0, -0.6, 0.55, -0.1), (0.55, -0.1, 0, 0.4)],  # thurisaz
    [(0, -1, 0, 1), (0, -1, 0.55, -0.6), (0, -0.4, 0.55, 0.0)],  # ansuz
    [(0, -1, 0, 1), (0, -1, 0.55, -0.6), (0.55, -0.6, 0, -0.1), (0, -0.1, 0.55, 1)],  # raido
    [(0.5, -1, -0.3, 0), (-0.3, 0, 0.5, 1)],  # kaunan
    [(-0.6, -1, 0.6, 1), (0.6, -1, -0.6, 1)],  # gebo
    [(-0.5, -1, -0.5, 1), (0.5, -1, 0.5, 1), (-0.5, -0.4, 0.5, 0.4)],  # hagalaz
    [(0, -1, 0, 1), (-0.5, -0.3, 0.5, 0.3)],  # naudiz
    [(0, -1, 0, 1), (-0.5, -0.5, 0, 0), (0, 0, 0.5, -0.5)],  # algiz (inverted reads as the yew)
    [(0, -1, 0, 1), (0, -1, -0.5, -0.5), (0, -1, 0.5, -0.5)],  # tiwaz
    [(-0.5, -1, -0.5, 1), (-0.5, -1, 0.3, -0.5), (0.3, -0.5, -0.5, 0), (-0.5, 0, 0.3, 0.5), (0.3, 0.5, -0.5, 1)],
    [(-0.5, -1, -0.5, 1), (0.5, -1, 0.5, 1), (-0.5, -1, 0.5, 0), (0.5, -1, -0.5, 0)],  # mannaz
    [(-0.5, -1, 0.5, 0.2), (0.5, -1, -0.5, 0.2), (-0.5, 0.2, -0.5, 1), (0.5, 0.2, 0.5, 1)],  # othala-like
]


def rune4(d, x, y, r, c, k=0, width=None):
    w = width or max(1, int(r * 0.22))
    for x0, y0, x1, y1 in RUNES4[k % len(RUNES4)]:
        d.line((x + x0 * r * 0.7, y + y0 * r, x + x1 * r * 0.7, y + y1 * r), fill=c, width=w)


def engrave_runes4(col="#26282C", lit="#9A9EA4", size=0.30, seed=1, border_a=200):
    """v4: a row of different engraved runes (a random sequence, no OXOX repeat), each a dark groove with a 1 px
    lit lower lip, a groove border inset from the rim, two rivets at the ends."""
    def f(cv):
        r = random.Random(seed + cv.w * 7 + cv.h)
        c = P.rgb8(P.hexf(col))
        lc = P.rgb8(P.hexf(lit))

        def draw(d):
            y = cv.h * 0.5
            rr = size * min(cv.h, cv.w) * 0.5
            n = max(1, int(cv.w / (rr * 2.1)))
            ks = r.sample(range(len(RUNES4)), min(n, len(RUNES4))) if n <= len(RUNES4) else \
                [r.randrange(len(RUNES4)) for _ in range(n)]
            w = max(1, int(rr * 0.2))
            for k in range(n):
                x = (k + 0.5) * cv.w / n
                rune4(d, x + 1, y + 1, rr, lc + (120,), ks[k], w)
                rune4(d, x, y, rr, c + (255,), ks[k], w)
            b = max(2, int(0.06 * min(cv.w, cv.h)))
            bw = max(1, int(0.012 * cv.ppu))
            d.rectangle((b, b, cv.w - b, cv.h - b), outline=c + (border_a,), width=bw)
        cv.overlay(draw, relief=-0.5)
    return f


def lay_scuffs4(n=10, seed=21, col="#9A4E36", stitch=RAWHIDE, low=1.8):
    """v4: worn spots on the rust wool (lighter threadbare patches, fibrous, elongated across), more of them low
    down; every 4th darned with coarse stitches."""
    def f(cv):
        r = random.Random(seed)
        lt = P.rgb8(P.hexf(col))
        st = P.rgb8(P.hexf(stitch)) if stitch else None

        def draw(d):
            for k in range(n):
                sv = cv.H * (r.random() ** low) * 0.85 + 0.06 * cv.H
                half = cv.half_at(sv)
                su = r.uniform(-0.9, 0.9) * half
                w, h = r.uniform(0.05, 0.12) * cv.ppu, r.uniform(0.025, 0.05) * cv.ppu
                x, y = cv.px(su, sv)
                for q in range(9):
                    dx, dy = r.uniform(-w, w), r.uniform(-h, h)
                    d.line((x + dx - w * 0.5, y + dy, x + dx + w * 0.5, y + dy + r.uniform(-2, 2)),
                           fill=lt + (95,), width=max(1, int(0.008 * cv.ppu)))
                if st is not None and k % 4 == 0:
                    for q in range(5):
                        xx = x - w * 0.5 + q * w / 4
                        d.line((xx, y - h, xx + 2, y + h), fill=st + (190,), width=max(1, int(0.007 * cv.ppu)))
        cv.overlay(draw, relief=0.15)
    return f


def lay_pelt_face4():
    """v4: the pelt's face with a strong contrast from the player's camera: a bone (#D3C5A4) muzzle blaze from the
    nose up to the brow, bone cheeks, big dark slanted eyes, a black nose, a dark saddle at the crown."""
    def f(cv):
        lc = P.rgb8(P.hexf("#D3C5A4"))
        cream = P.rgb8(P.hexf("#C2B391"))
        dk = P.rgb8(P.hexf("#14100D"))
        sad = P.rgb8(P.hexf("#2E251D"))

        def draw(d):
            W, H = cv.W, cv.H
            pt = lambda u, v: cv.px(u * W / 2, v * H)  # noqa: E731
            d.polygon([pt(-0.9, 0.88), pt(0.9, 0.88), pt(1.0, 1.0), pt(-1.0, 1.0)], fill=sad + (220,))
            d.polygon([pt(-0.40, 0.0), pt(0.40, 0.0), pt(0.46, 0.38), pt(0.20, 0.70), pt(0.0, 0.62),
                       pt(-0.20, 0.70), pt(-0.46, 0.38)], fill=lc + (255,))
            for sx in (-1, 1):
                d.polygon([pt(sx * 0.40, 0.30), pt(sx * 0.94, 0.42), pt(sx * 1.0, 0.66), pt(sx * 0.56, 0.60)],
                          fill=cream + (240,))
                d.polygon([pt(sx * 0.18, 0.72), pt(sx * 0.66, 0.80), pt(sx * 0.70, 0.86), pt(sx * 0.22, 0.80)],
                          fill=cream + (220,))
                d.polygon([pt(sx * 0.12, 0.60), pt(sx * 0.44, 0.71), pt(sx * 0.70, 0.71), pt(sx * 0.46, 0.59),
                           pt(sx * 0.20, 0.53)], fill=dk + (255,))
            d.polygon([pt(-0.30, 0.0), pt(0.30, 0.0), pt(0.34, 0.10), pt(0.0, 0.17), pt(-0.34, 0.10)],
                      fill=dk + (255,))
            d.line([pt(0.0, 0.17), pt(0.0, 0.30)], fill=dk + (200,), width=max(1, int(0.012 * cv.ppu)))
        cv.overlay(draw, relief=0.15)
    return f


def lay_emblem4(su, sv, r, col="#A2442F", thread=BONE):
    """v4: the emblem as v3 (filled rust roundel, thick bone rim, bone wolf outline) with varied runes in the ring."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        tc = P.rgb8(P.hexf(thread))
        dk = P.rgb8(P.hexf("#5E2719"))

        def draw(d):
            x, y = cv.px(su, sv)
            R = r * cv.ppu
            w = max(2, int(0.028 * cv.ppu))
            d.ellipse((x - R, y - R, x + R, y + R), fill=c + (255,))
            d.ellipse((x - R, y - R, x + R, y + R), outline=tc, width=int(w * 1.5))
            d.ellipse((x - R * 0.78, y - R * 0.78, x + R * 0.78, y + R * 0.78), outline=tc, width=max(1, w // 2))
            rr = random.Random(5)
            ks = [rr.randrange(len(RUNES4)) for _ in range(16)]
            for k in range(16):
                a = 2 * math.pi * k / 16 - math.pi / 2
                rune4(d, x + math.cos(a) * R * 0.89, y + math.sin(a) * R * 0.89, R * 0.065, tc, ks[k])
            hp = [(-0.44, -0.66), (-0.24, -0.20), (0.0, -0.30), (0.24, -0.20), (0.44, -0.66), (0.50, -0.06),
                  (0.36, 0.22), (0.15, 0.42), (0.0, 0.66), (-0.15, 0.42), (-0.36, 0.22), (-0.50, -0.06)]
            pts = [(x + px * R * 0.92, y + py * R * 0.92) for px, py in hp]
            d.polygon(pts, fill=dk + (255,))
            d.line(pts + [pts[0], pts[1]], fill=tc, width=w, joint="curve")
            for sx in (-1, 1):
                e = [(x + sx * 0.09 * R, y - 0.02 * R), (x + sx * 0.30 * R, y - 0.13 * R),
                     (x + sx * 0.25 * R, y + 0.04 * R)]
                d.polygon(e, fill=tc)
                d.line((x + sx * 0.34 * R * 0.80, y - 0.58 * R * 0.80, x + sx * 0.18 * R * 0.80,
                        y - 0.27 * R * 0.80), fill=tc, width=max(1, w // 2))
            d.polygon([(x - 0.09 * R, y + 0.40 * R), (x + 0.09 * R, y + 0.40 * R), (x, y + 0.52 * R)], fill=tc)
            d.line((x, y - 0.20 * R, x, y + 0.34 * R), fill=tc, width=max(1, w // 2))
        cv.overlay(draw, relief=0.5)
    return f


FUR4_ROOT = "#4A3C30"  # v4: the fur ~10% lighter (it must not sink into the dusk), the same warm family
FUR4_MIDS = (("#7A6550", 0.60), ("#8A725C", 0.25), ("#6A5644", 0.15))
FUR4_TIP = "#A39A8C"


def v4_styles(st):
    """v4: the lighter fur with ~60% fewer light tips (a softer relief: see fur_clumps' relief), clean iron with
    varied runes, clean bone, the rust wool's big panels with seams, creases and worn spots, the pelt's bone muzzle,
    the emblem with varied runes, a copper rim round the clasp's disc."""
    cap = lay_highlight_cap(0.86)
    common = dict(root=FUR4_ROOT, mids=FUR4_MIDS, tip=FUR4_TIP, relief_fur=0.4)
    st["mantle"] = dict(kind="fur_clumps", along="v", size=(0.30, 0.50), coverage=3.0, tip_share=0.24,
                        tip_len=0.24, density=1.0, layers=[cap], **common)
    st["mantle_in"] = dict(kind="fur_clumps", root="#30271F", mids=(("#56473A", 1.0),), tip="#66564A", along="v",
                           size=(0.20, 0.34), coverage=1.2, tip_share=0.12, density=0.4, relief_fur=0.3)
    st["fur_roll"] = dict(kind="fur_clumps", along="u", size=(0.22, 0.36), coverage=2.6, tip_share=0.24,
                          tip_len=0.26, turn=0.45, density=1.1, layers=[cap], **common)
    st["fur_tuft"] = dict(kind="fur_clumps", root=FUR4_ROOT, mids=FUR4_MIDS, tip="#958470", along="v", flip=True,
                          size=(0.07, 0.13), coverage=3.0, tip_share=0.16, turn=0.25, density=1.6, relief_fur=0.4)
    st["back_clump"] = dict(kind="fur_clumps", root=FUR4_ROOT, mids=FUR4_MIDS, tip=FUR4_TIP, along="v", flip=True,
                            size=(0.10, 0.18), coverage=3.0, tip_share=0.3, tip_len=0.3, turn=0.2, density=1.4,
                            relief_fur=0.4)
    st["fur_shaft"] = dict(kind="fur_clumps", along="v", size=(0.12, 0.22), coverage=2.6, tip_share=0.2,
                           density=1.1, layers=[cap], **common)
    st["pelt_head"] = dict(kind="fur_clumps", along="v", size=(0.10, 0.18), coverage=2.4, tip_share=0.18,
                           density=2.2, layers=[lay_pelt_face4(), cap], **common)
    st["pelt_ear"] = dict(kind="fur_lock", root="#221B15", mid="#4E3E30", tip="#1E1813", tip_from=0.70,
                          density=1.6, layers=[lay_ear_inner4()])
    st["cloak"]["layers"] = [lay_emblem4(0.0, 1.74, 0.55) if lay is EMBLEM3 else lay
                             for lay in st["cloak"]["layers"]]
    for key in ("iron", "iron_dark", "iron_rune"):
        st[key] = dict(st[key], kind="iron4")
    st["iron_rune"]["engrave"] = engrave_runes4()
    st["bone"] = dict(kind="bone", col=BONE, grime="#8E7E60", grime_k=0.12, cracks=0.18, density=2.0,
                      layers=[lay_highlight_cap(0.84)])
    st["fang"] = dict(kind="bone", col="#DCD0B2", grime="#9A8A6C", grime_k=0.10, cracks=0.15, density=1.2,
                      layers=[lay_highlight_cap(0.84)])
    st["tunic_torso"] = dict(col=RUST, weave=0.05, weave_period=0.03, diag=True, slub=0.03, mottle=0.08,
                             fold_amount=0.22, relief=0.4, ridge=0.5, layers=[
        lay_linen_folds(0.24, 0.07), lay_sewn_seams((-0.5, 0.0, 0.5), 0.78, 1.08), lay_creases(8, 0.5, 31, 0.14),
        lay_scuffs4(8, 33), lay_wear(0.12, 0.3), cap])
    st["tunic_skirt"]["layers"] = st["tunic_skirt"]["layers"][:-1] + [lay_scuffs4(12, 35), lay_creases(5, 0.6, 37,
                                                                                                     0.12), cap]
    st["tunic_skirt"]["fold_amount"] = 0.34
    st["sleeve"]["layers"] = st["sleeve"]["layers"][:-1] + [lay_scuffs4(7, 39, low=1.0), lay_wear(0.12, 0.3),
                                                            lay_patch(0.0, 0.55, 0.10, 0.12, "#5E2A1E", 11, 0.3), cap]
    st["sleeve"]["fold_amount"] = 0.38
    st["under_sleeve"]["layers"] = [lay_linen_folds(0.16, 0.06), lay_creases(4, 0.4, 41, 0.12), cap]
    st["trousers"]["layers"] = [lay_sewn_seams((0.0,), 0.78, 1.10), lay_creases(6, 0.5, 21, 0.14),
                                lay_wear(0.12, 0.4), lay_scuffs4(6, 43, col="#4A6270", stitch=None)]
    st["copper"] = dict(kind="brass", col=COPPER, patina=0.18)


def lay_ear_inner4():
    """v4: the ear's inner face a light bone-cream (#B8A786) against a near-black rim: it reads against the head."""
    def f(cv):
        t = np.clip(cv.sv / max(1e-3, cv.H), 0, 1)
        m = (np.abs(cv.U - 0.25) < 0.21 * (1 - t)) & (t < 0.82)
        c = P.hexf("#B8A786")
        cv.img = np.where(m[..., None], cv.img * 0.2 + c[None, None, :] * 0.8, cv.img)
    return f


# v5 painter layers ------------------------------------------------------------------------------------------------


def _lum(img):
    return img[..., 0] * 0.3 + img[..., 1] * 0.59 + img[..., 2] * 0.11


def _soft(a, sigma):
    return np.asarray(K.blur(a.astype(np.float32), sigma), np.float32)


def lay_emblem5(su, sv, r, col="#7E3626", wolf="#2C2724", seed=7):
    """v5: the wolf emblem woven into the cloak, not a badge on it: a faded rust (#8A3A28) roundel with no light
    outline, a big dark wolf head (a broad skull, short wide ears, a long muzzle with a jaw, slanted rust eyes) cut
    out of it in the cloak's own dark, a thin darker rust ring of runes; the wool's folds and weave show through
    (the colour takes the cloth's own light), the edges worn away in a ragged band, threadbare specks inside."""
    def f(cv):
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = P.rgb8(P.hexf(col))
        dk = P.rgb8(P.hexf("#5A2418"))
        wc = P.rgb8(P.hexf(wolf))
        x, y = cv.px(su, sv)
        R = r * cv.ppu
        d.ellipse((x - R, y - R, x + R, y + R), fill=c + (255,))
        w = max(2, int(0.022 * cv.ppu))
        d.ellipse((x - R * 0.84, y - R * 0.84, x + R * 0.84, y + R * 0.84), outline=dk + (255,), width=w)
        rr = random.Random(5)
        ks = [rr.randrange(len(RUNES4)) for _ in range(18)]
        for k in range(18):
            a = 2 * math.pi * k / 18 - math.pi / 2
            rune4(d, x + math.cos(a) * R * 0.92, y + math.sin(a) * R * 0.92, R * 0.045, dk + (255,), ks[k])
        half = [(-0.20, -0.42), (-0.40, -0.68), (-0.58, -0.28), (-0.66, -0.10), (-0.80, 0.04), (-0.64, 0.12),
                (-0.76, 0.25), (-0.52, 0.30), (-0.34, 0.40), (-0.22, 0.58), (-0.15, 0.72)]
        hp = half + [(-px, py) for px, py in half[::-1]] + [(0.0, -0.36)]
        S = 0.80
        d.polygon([(x + px * R * S, y + py * R * S) for px, py in hp], fill=wc + (255,))
        for sx in (-1, 1):  # the inner ears and the slanted eyes in rust, a rust cheek ruff notch
            d.polygon([(x + sx * 0.40 * R * S, y - 0.54 * R * S), (x + sx * 0.50 * R * S, y - 0.31 * R * S),
                       (x + sx * 0.29 * R * S, y - 0.40 * R * S)], fill=c + (255,))
            d.polygon([(x + sx * 0.10 * R * S, y + 0.02 * R * S), (x + sx * 0.36 * R * S, y - 0.10 * R * S),
                       (x + sx * 0.30 * R * S, y + 0.05 * R * S)], fill=c + (255,))
            d.line((x + sx * 0.60 * R * S, y + 0.10 * R * S, x + sx * 0.42 * R * S, y + 0.18 * R * S),
                   fill=dk + (255,), width=w)
        d.line((x, y - 0.18 * R * S, x, y + 0.46 * R * S), fill=dk + (255,), width=max(1, w // 2))
        a_ = np.asarray(lay, np.float32) / 255.0
        m = a_[..., 3]
        rng = np.random.default_rng(seed)
        n1 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), rng)
        n2 = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.015), rng)
        band = np.clip((1 - _soft(m, max(2.0, 0.06 * cv.ppu))) * 2.2, 0, 1) * m  # near the roundel's edge
        wear = np.clip((n1 * 0.7 + n2 * 0.5 + 0.15) * 2.0, 0, 1) * band
        speck = np.clip((n2 - 0.55) * 4.0, 0, 1) * 0.6
        m = np.clip(m * (1 - wear) * (1 - speck * m) * 0.92, 0, 1)
        lum = _lum(cv.img)
        ref = float(np.median(lum[m > 0.5])) if (m > 0.5).any() else float(lum.mean())
        shade = np.clip(lum / max(1e-3, ref), 0.78, 1.08)[..., None]  # the folds show, softly (no stripes)
        col_img = a_[..., :3] * shade
        cv.img = cv.img * (1 - m[..., None]) + col_img * m[..., None]
        cv.hgt = np.maximum(cv.hgt, m * 0.08)
    return f


def lay_cloak_folds5(n=7, seed=61):
    """v5: broad painted folds down the cloak (a soft lit ridge beside a soft shadow valley, uneven spacing and
    length), the dark wool no longer one flat field."""
    def f(cv):
        r = random.Random(seed)
        k = np.ones((cv.h, cv.w), np.float32)
        for q in range(n):
            fr = -0.85 + (q + 0.5 + r.uniform(-0.3, 0.3)) * 1.7 / n
            top = r.uniform(0.45, 0.85)
            wdt = r.uniform(0.05, 0.09)
            x0 = fr * cv.half + r.uniform(-0.03, 0.03)
            dx = (cv.su - x0 - 0.05 * (cv.sv / cv.H - top)) / wdt
            fade = np.clip((top * cv.H - cv.sv) / (0.25 * cv.H), 0, 1)
            k *= 1 + fade * (0.16 * np.exp(-(dx + 0.8) ** 2) - 0.20 * np.exp(-(dx - 0.8) ** 2))
        cv.img = cv.img * k[..., None]
    return f


def lay_pelt_face5():
    """v5: the pelt's face painted, not masked: a darker grey-brown crown (#57504A), light grey (#9A948A) round
    the eyes and down the muzzle's top, a soft transition to cream (#D0C3A4) on the muzzle's sides, the cheeks and the jaw,
    dark eye sockets as soft slanted shadows with a light brow above, a dark nose pad at the muzzle's tip; the fur
    strands kept (the colour takes the strands' own light)."""
    def f(cv):
        t = np.clip(cv.sv / max(1e-3, cv.H), 0, 1)
        x = cv.su / np.maximum(cv.half, 1e-3)
        lum = _lum(cv.img)
        sh = np.clip(lum / max(1e-3, float(lum.mean())), 0.75, 1.25)[..., None]
        crown = P.hexf("#57504A")[None, None, :] * sh
        grey = P.hexf("#9A948A")[None, None, :] * sh
        cream = P.hexf("#D8CCAE")[None, None, :] * sh
        g = np.clip((t - 0.45) / 0.3, 0, 1)[..., None]  # light grey round the eyes -> darker crown
        img = cv.img * 0.25 + (grey * (1 - g) + crown * g) * 0.75
        sides = np.clip((np.abs(x) - 0.50) / 0.25, 0, 1) * np.clip((0.62 - t) / 0.2, 0, 1)
        cheeks = np.exp(-((np.abs(x) - 0.75) / 0.25) ** 2) * np.exp(-((t - 0.52) / 0.12) ** 2)
        mc = _soft(np.clip(np.maximum(sides, cheeks), 0, 1), 2.5)[..., None] * 0.92
        img = img * (1 - mc) + cream * mc
        bridge = (np.exp(-(x / 0.40) ** 2) * np.clip((0.62 - t) / 0.1, 0, 1))[..., None] * 0.75
        img = img * (1 - bridge) + grey * bridge  # a light grey bridge: the face reads lighter than the crown
        eyes = np.zeros_like(t)
        brow = np.zeros_like(t)
        for sx in (-1, 1):
            xx, tt = x - sx * 0.42, (t - 0.60) * 2.0
            u = xx * math.cos(0.45) + sx * tt * math.sin(0.45)
            v = tt * math.cos(0.45) - sx * xx * math.sin(0.45)
            eyes = np.maximum(eyes, np.exp(-(u / 0.27) ** 2 - (v / 0.13) ** 2))
            brow = np.maximum(brow, np.exp(-(u / 0.28) ** 2 - ((v - 0.17) / 0.07) ** 2))
        nose = np.exp(-(x / 0.60) ** 4) * np.clip((0.21 - t) / 0.06, 0, 1)
        dk = P.hexf("#17120F")[None, None, :]
        img = img * (1 - brow[..., None] * 0.5) + cream * brow[..., None] * 0.5
        for m_, k_ in ((eyes, 0.88), (nose, 0.95)):
            mm = (m_ * k_)[..., None]
            img = img * (1 - mm) + dk * mm
        cv.img = img
    return f


def v5_styles(st):
    """v5: the hem locks in the mantle's fur, the pelt's head grey to cream, the woven emblem, lighter cloak
    wool with broad folds, darker low-contrast rune plaques."""
    st["arm_strand"] = dict(kind="fur_clumps", along="v", flip=True, size=(0.10, 0.18), coverage=3.4,
                          tip_share=0.15, tip_len=0.2, turn=0.10, density=1.6, root=FUR4_ROOT, mids=FUR4_MIDS,
                          tip=FUR4_TIP, relief_fur=0.3)
    st["mantle"] = dict(st["mantle"], relief_fur=0.3)
    st["fur_roll"] = dict(st["fur_roll"], relief_fur=0.3)
    st["pelt_head"] = dict(kind="fur_clumps", along="v", size=(0.08, 0.14), coverage=2.6, tip_share=0.1,
                           density=2.4, layers=[lay_pelt_face5()], root="#3E3934",
                           mids=(("#6E675F", 0.6), ("#7C746A", 0.25), ("#625B54", 0.15)), tip="#9C958A",
                           relief_fur=0.3)
    em = [lay for lay in st["cloak"]["layers"] if getattr(lay, "__qualname__", "").startswith("lay_emblem4")]
    st["cloak"]["layers"] = [lay for lay in st["cloak"]["layers"] if lay not in em]
    st["cloak"]["layers"].insert(4, lay_cloak_folds5())
    st["cloak"]["layers"].insert(5, lay_hem_wear(0.5, 0.10, 19))
    st["cloak"]["layers"].insert(6, lay_emblem5(0.0, 1.50, 0.69))
    st["cloak"]["col"] = WOOL
    st["cloak"]["fold_amount"] = 0.40
    st["iron_rune"] = dict(st["iron_rune"], col="#5A5E64", edge=0.12,
                           engrave=engrave_runes4(col="#3A3D42", lit="#6A6E74", border_a=120))


# v6 painter layers ------------------------------------------------------------------------------------------------


def lay_emblem6(su, sv, r, col="#A2442F", rim="#B0643A", wolf="#2C2724", rim_px=4, seed=7):
    """v6: the woven emblem as a rust shield (#A2442F, brighter than the v5 faded roundel) with a ~4 px light copper
    rim (#B0643A) in the atlas, so it reads at 1x and gives the back its warm accent; the dark wolf head and the
    darker rune ring as in v5; only light wear (threadbare specks inside, a few nicks in the rim)."""
    def f(cv):
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        rl = Image.new("L", (cv.w, cv.h), 0)
        d = ImageDraw.Draw(lay)
        c = P.rgb8(P.hexf(col))
        dk = P.rgb8(P.hexf("#62281B"))
        wc = P.rgb8(P.hexf(wolf))
        x, y = cv.px(su, sv)
        R = r * cv.ppu
        d.ellipse((x - R, y - R, x + R, y + R), fill=c + (255,))
        ImageDraw.Draw(rl).ellipse((x - R, y - R, x + R, y + R), outline=255, width=rim_px)
        w = max(2, int(0.022 * cv.ppu))
        d.ellipse((x - R * 0.84, y - R * 0.84, x + R * 0.84, y + R * 0.84), outline=dk + (255,), width=w)
        rr = random.Random(5)
        ks = [rr.randrange(len(RUNES4)) for _ in range(18)]
        for k in range(18):
            a = 2 * math.pi * k / 18 - math.pi / 2
            rune4(d, x + math.cos(a) * R * 0.92, y + math.sin(a) * R * 0.92, R * 0.045, dk + (255,), ks[k])
        half = [(-0.20, -0.42), (-0.40, -0.68), (-0.58, -0.28), (-0.66, -0.10), (-0.80, 0.04), (-0.64, 0.12),
                (-0.76, 0.25), (-0.52, 0.30), (-0.34, 0.40), (-0.22, 0.58), (-0.15, 0.72)]
        hp = half + [(-px, py) for px, py in half[::-1]] + [(0.0, -0.36)]
        S = 0.80
        d.polygon([(x + px * R * S, y + py * R * S) for px, py in hp], fill=wc + (255,))
        for sx in (-1, 1):
            d.polygon([(x + sx * 0.40 * R * S, y - 0.54 * R * S), (x + sx * 0.50 * R * S, y - 0.31 * R * S),
                       (x + sx * 0.29 * R * S, y - 0.40 * R * S)], fill=c + (255,))
            d.polygon([(x + sx * 0.10 * R * S, y + 0.02 * R * S), (x + sx * 0.36 * R * S, y - 0.10 * R * S),
                       (x + sx * 0.30 * R * S, y + 0.05 * R * S)], fill=c + (255,))
            d.line((x + sx * 0.60 * R * S, y + 0.10 * R * S, x + sx * 0.42 * R * S, y + 0.18 * R * S),
                   fill=dk + (255,), width=w)
        d.line((x, y - 0.18 * R * S, x, y + 0.46 * R * S), fill=dk + (255,), width=max(1, w // 2))
        a_ = np.asarray(lay, np.float32) / 255.0
        m = a_[..., 3]
        ring = np.asarray(rl, np.float32) / 255.0
        rng = np.random.default_rng(seed)
        n2 = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.015), rng)
        n3 = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.04), rng)
        speck = np.clip((n2 - 0.6) * 4.0, 0, 1) * 0.45
        m = np.clip(m * (1 - speck) * 0.95, 0, 1)
        ring = ring * np.clip(1.0 - np.clip((n3 - 0.72) * 6.0, 0, 1), 0, 1)  # a few nicks in the rim
        lum = _lum(cv.img)
        ref = float(np.median(lum[m > 0.5])) if (m > 0.5).any() else float(lum.mean())
        shade = np.clip(lum / max(1e-3, ref), 0.82, 1.08)[..., None]
        cv.img = cv.img * (1 - m[..., None]) + a_[..., :3] * shade * m[..., None]
        rc = P.hexf(rim)[None, None, :] * shade
        cv.img = cv.img * (1 - ring[..., None]) + rc * ring[..., None]
        cv.hgt = np.maximum(cv.hgt, m * 0.08 + ring * 0.12)
    return f


def lay_grizzle(bands=((0.468, 0.016), (0.512, 0.024), (0.552, 0.014)), col="#A39A8C", amount=0.62, seed=83):
    """v6: 2-3 lighter grizzled bands (#A39A8C) down the mantle's spine (U 0.5), wavy, broken into strands (a
    noise stretched along the hair), fading in at the nape and out at the hem's very edge; the fur's own light
    and dark stay (the grey takes the strokes' shading)."""
    def f(cv):
        rng = np.random.default_rng(seed)
        hs = max(4, cv.h // 10)
        nz = P.value_noise(hs, cv.w, max(2.0, cv.w * 0.006), rng)
        nz = np.asarray(Image.fromarray(((nz * 0.5 + 0.5) * 255).astype(np.uint8)).resize((cv.w, cv.h),
                                                                                          Image.BILINEAR),
                        np.float32) / 255.0
        wob = P.value_noise(cv.h, 8, max(2.0, cv.h * 0.2), rng)[:, :1]
        m = np.zeros((cv.h, cv.w), np.float32)
        for k, (u0, wd) in enumerate(bands):
            uu = cv.U - u0 - 0.010 * wob * (1 + k * 0.5)
            m = np.maximum(m, np.exp(-(uu / wd) ** 2))
        m *= np.clip(0.35 + 0.9 * nz, 0, 1) * np.clip(cv.V / 0.12, 0.3, 1.0) * amount
        lum = _lum(cv.img)
        shade = np.clip(lum / max(1e-3, float(lum.mean())), 0.75, 1.2)[..., None]
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(col)[None, None, :] * shade * m[..., None]
    return f


def lay_pelt_face6():
    """v6: the pelt's head light, so it reads from the player's camera as a light spot between two dark ears:
    forehead and muzzle cream-grey (#B8B0A2), the crown behind a touch darker (#A39A8C), the muzzle's sides and
    cheeks a lighter cream (#C8BFAE); the eye sockets slanted dark almonds with a darker outline, a dark line
    round the nose pad and down the muzzle's middle; the fur strokes kept at a low contrast."""
    def f(cv):
        t = np.clip(cv.sv / max(1e-3, cv.H), 0, 1)
        x = cv.su / np.maximum(cv.half, 1e-3)
        lum = _lum(cv.img)
        sh = np.clip(lum / max(1e-3, float(lum.mean())), 0.80, 1.18)[..., None]
        # albedo a tone under the target: the lit render lands on ~#B8B0A2 (v6 first try rendered bone-white)
        face = P.hexf("#AA9E8A")[None, None, :] * sh
        crown = P.hexf("#7C7266")[None, None, :] * sh
        cream = P.hexf("#B6AA94")[None, None, :] * sh
        g = np.clip((t - 0.64) / 0.26, 0, 1)[..., None]
        img = cv.img * 0.25 + (face * (1 - g) + crown * g) * 0.75
        sides = np.clip((np.abs(x) - 0.55) / 0.3, 0, 1) * np.clip((0.62 - t) / 0.2, 0, 1)
        cheeks = np.exp(-((np.abs(x) - 0.75) / 0.25) ** 2) * np.exp(-((t - 0.50) / 0.12) ** 2)
        mc = _soft(np.clip(np.maximum(sides, cheeks), 0, 1), 2.5)[..., None] * 0.8
        img = img * (1 - mc) + cream * mc
        eyes = np.zeros_like(t)
        rim = np.zeros_like(t)
        for sx in (-1, 1):
            xx, tt = x - sx * 0.42, (t - 0.60) * 2.0
            u = xx * math.cos(0.45) + sx * tt * math.sin(0.45)
            v = tt * math.cos(0.45) - sx * xx * math.sin(0.45)
            e = (u / 0.19) ** 2 + (v / 0.075) ** 2
            eyes = np.maximum(eyes, np.clip((1.0 - e) * 3.0, 0, 1))
            rim = np.maximum(rim, np.exp(-((np.sqrt(e) - 1.5) / 0.45) ** 2) * np.clip(1.0 - (v / 0.2), 0, 1))
        nose = np.exp(-(x / 0.62) ** 4) * np.clip((0.34 - t) / 0.05, 0, 1)
        nrim = np.exp(-(x / 0.75) ** 4) * np.exp(-((t - 0.37) / 0.05) ** 2)
        mid = np.exp(-(x / 0.05) ** 2) * np.clip((0.50 - t) / 0.1, 0, 1) * np.clip((t - 0.3) / 0.05, 0, 1)
        dk = P.hexf("#1C1613")[None, None, :]
        dg = P.hexf("#4A423A")[None, None, :]
        for m_, k_, cc in ((rim, 0.6, dg), (nrim, 0.6, dg), (mid, 0.3, dg), (eyes, 0.95, dk), (nose, 0.95, dk)):
            mm = (_soft(m_, 1.0) * k_)[..., None]
            img = img * (1 - mm) + cc * mm
        cv.img = img
    return f


def v6_styles(st):
    """v6: the light pelt head, the mantle's fur fanning from the nape with less stroke contrast and grizzled
    bands down the spine, the emblem as a rust shield with a copper rim."""
    cap = lay_highlight_cap(0.86)
    st["pelt_head"] = dict(kind="fur_clumps", along="v", size=(0.08, 0.14), coverage=2.6, tip_share=0.05,
                           density=2.4, layers=[lay_pelt_face6()], root="#8E877C",
                           mids=(("#B8B0A2", 0.6), ("#C0B8AA", 0.25), ("#AEA698", 0.15)), tip="#CCC4B6",
                           relief_fur=0.3, contrast=0.8)
    st["mantle"] = dict(st["mantle"], fan=0.55, contrast=0.7, turn=0.3, layers=[lay_grizzle(), cap])
    st["fur_roll"] = dict(st["fur_roll"], contrast=0.75)
    st["fur_tuft"] = dict(st["fur_tuft"], contrast=0.75)
    st["cloak"]["layers"] = [lay_emblem6(0.0, 1.47, 0.86) if getattr(lay, "__qualname__", "").startswith(
        "lay_emblem5") else lay for lay in st["cloak"]["layers"]]


def styles(variant):
    st = {}
    cap = lay_highlight_cap(0.86)
    st["tunic_torso"] = dict(col=RUST, weave=0.05, weave_period=0.03, diag=True, slub=0.03, mottle=0.08,
                             fold_amount=0.1, relief=0.4, layers=[lay_linen_folds(0.3, 0.05), cap])
    st["tunic_skirt"] = dict(col=RUST, weave=0.05, weave_period=0.03, diag=True, slub=0.03, mottle=0.08,
                             fold_amount=0.26, relief=0.5, ridge=0.4, layers=[
        lay_linen_folds(0.26, 0.06), lay_wear(0.12, 0.25)] + lay_tablet("bottom", 0.10, 0.02, ground=LAM_D,
                                                                           line=BONE, motif_col=RUST_L) + [
        lay_sewn_seams((-0.55, 0.0, 0.55), 0.8, 1.06), lay_creases(7, 0.35, 5, 0.12), lay_hem_wear(0.35, 0.08, 9),
        lay_band_shadows([(0.0, 0.14)]), cap])
    st["sleeve"] = dict(col=RUST, weave=0.05, weave_period=0.03, diag=True, slub=0.03, mottle=0.08,
                        fold_amount=0.3, relief=0.5, ridge=0.4, layers=[
        lay_linen_folds(0.2, 0.06), lay_sewn_seams((0.0,), 0.8, 1.06), lay_creases(5, 0.3, 11, 0.12),
        lay_band("bottom", 0.05, LAM_D, BONE, motif="dots", motif_col=BONE, lines=1, spacing=0.05), cap])
    st["under_sleeve"] = dict(col=RUST, weave=0.05, weave_period=0.03, diag=True, slub=0.03, mottle=0.08,
                              fold_amount=0.2, layers=[lay_linen_folds(0.2, 0.05), cap])
    st["trousers"] = dict(col=TROUSERS, weave=0.05, weave_period=0.03, diag=True, slub=0.04, mottle=0.08,
                          layers=[lay_sewn_seams((0.0,), 0.78, 1.08), lay_creases(6, 0.5, 21, 0.12),
                                  lay_wear(0.10, 0.4)])
    lam_col = IRON if iron_lam() else LAM
    lace = RAWHIDE if iron_lam() else RUST
    for key in ("lam_torso", "lam_tasset"):
        st[key] = dict(col=lam_col, weave=0.0, slub=0.0, mottle=0.10, fold_amount=0.0, relief=0.3, edge_light=0.2,
                       layers=[lay_lamellae(key, 0.11 if key == "lam_torso" else 0.10, lace, iron_lam(),
                                            seed=3 if key == "lam_torso" else 7)]
                       + ([lay_yoke(key)] if key == "lam_torso" else [])
                       + [lay_band("edges", 0.03, LAM_D, LAM_D, motif="dots", motif_col=RAWHIDE, lines=0,
                                   spacing=0.06)] + [cap])
    if fur_cloak():
        st["cloak"] = dict(kind="fur_wolf", under=FUR_UNDER, fams=FUR_FAMS, along="v", lock_density=150.0,
                           lock_size=(0.16, 0.30), stripes=0.7, density=0.7,
                           layers=[lay_pelt_seams(5, 5), lay_highlight_cap(0.84)])
        st["lining_cloak"] = dict(col=LEATHER_M, weave=0.0, slub=0.0, mottle=0.10, fold_amount=0.15, density=0.35,
                                  edge_light=0.0)
    else:
        st["cloak"] = dict(col=WOOL, weave=0.05, weave_period=0.04, diag=True, slub=0.04, mottle=0.08,
                           fold_amount=0.32, relief=0.5, ridge=0.45, density=0.85, layers=[
            lay_linen_folds(0.5, 0.06), lay_wear(0.12, 0.35)]
            + lay_tablet("bottom", 0.16, 0.03) + lay_tablet("edges", 0.12, 0.02)
            + [lay_band("bottom", 0.03, WOOL_D, WOOL_D, motif="dots", motif_col=RAWHIDE, lines=0, spacing=0.05),
               lay_emblem(0.0, 1.42, 0.34) if v2() else (lambda cv: None),
               lay_patch(0.72, 0.85, 0.26, 0.20, "#5A5048", 3, 0.2), lay_patch(-0.6, 1.9, 0.18, 0.22, "#3F3934", 7, -0.3),
               lay_sewn_seams((-0.55, 0.0, 0.55), 0.82, 1.06), lay_creases(10, 0.45, 13, 0.14),
               lay_hem_wear(0.55, 0.09, 17), lay_band_shadows([(0.0, 0.21)], below=0.10, above=0.10, edges=0.14),
               cap])
        st["lining_cloak"] = dict(col=RUST_D, weave=0.04, weave_period=0.03, slub=0.0, mottle=0.06,
                                  fold_amount=0.18, density=0.35, edge_light=0.0)
    st["mantle"] = dict(kind="fur_wolf", under=FUR_UNDER, fams=FUR_FAMS, along="v", lock_density=300.0,
                        lock_size=(0.16, 0.32), stripes=0.45, density=1.1, layers=[lay_highlight_cap(0.86)])
    st["mantle_in"] = dict(kind="fur_wolf", under="#261F1A", fams=(("#3A3028", "#5E4E3E", "#8C7A62"),),
                           weights=(1.0,), along="v", lock_density=200.0, lock_size=(0.10, 0.18), stripes=0.3,
                           density=0.4)
    st["fur_roll"] = dict(kind="fur_wolf", under="#57524B", fams=FUR_GREY, along="u", lock_density=520.0,
                          lock_size=(0.08, 0.17), stripes=0.6, density=1.2, layers=[lay_highlight_cap(0.86)])
    st["fur_tuft"] = dict(kind="fur_wolf", under="#57524B", fams=FUR_GREY, along="v", lock_density=1100.0,
                          lock_size=(0.05, 0.10), stripes=0.3, density=1.4, band=0.45)
    st["fur_shaft"] = dict(kind="fur_wolf", under=FUR_UNDER, fams=FUR_FAMS, along="v", lock_density=460.0,
                           lock_size=(0.07, 0.15), stripes=0.6, density=1.1, layers=[lay_highlight_cap(0.86)])
    st["iron"] = dict(kind="iron", col=IRON, tarnish=0.45, rust=0.2)
    st["iron_dark"] = dict(kind="iron", col=IRON_D, tarnish=0.35, rust=0.15)
    st["iron_rune"] = dict(kind="iron", col=IRON, tarnish=0.4, rust=0.15, engrave=engrave_runes(), density=1.4)
    st["iron_twist"] = dict(kind="iron", col=IRON, tarnish=0.4, rust=0.12, layers=[lay_cord_twist(0.035)],
                            density=0.8)
    st["bone"] = dict(kind="bone", col=BONE, density=2.0, layers=[lay_highlight_cap(0.84)])
    st["fang"] = dict(kind="bone", col="#DCD0B2", grime="#7A6A4E", density=1.2, layers=[lay_highlight_cap(0.84)])
    st["socket"] = dict(kind="flat", col=SOCKET, mottle=0.05)
    st["copper"] = dict(kind="brass", col=COPPER, patina=0.25)
    st["wood"] = dict(kind="wood", col=WOOD, along="v", density=1.2)
    st["grip"] = dict(kind="leather", col=LEATHER_M, layers=[lay_spiral(1.0, 0.045, 0.22)], density=1.2)
    st["wrap"] = dict(kind="leather", col=LEATHER_M, layers=[lay_spiral(2.0, 0.10, 0.16)], density=1.2)
    st["belt"] = dict(kind="leather", col=LEATHER, stitch_rows=None)
    st["cord"] = dict(kind="leather", col="#5A4030", layers=[lay_cord_twist(0.03, CORD)], density=0.8)
    st["strap"] = dict(kind="leather", col="#2A1F17", stitch_rows=None)
    st["sheath"] = dict(kind="leather", col="#4A3324", layers=[lay_sheath_tooling()], density=1.3)
    st["boot"] = dict(kind="leather", col=BOOT, stitch_rows=None)
    if v3():
        v3_styles(st)
    if v4():
        v4_styles(st)
    if v5():
        v5_styles(st)
    if v6():
        v6_styles(st)
    return st


EMBLEM3 = None  # v3's emblem layer (v4 swaps it for lay_emblem4)
FUR3_ROOT = "#3E3328"  # v3: one warm fur family front and back (the critic: the back read cold grey)
FUR3_MIDS = (("#6C5844", 0.60), ("#7A6450", 0.25), ("#5C4A3A", 0.15))
FUR3_TIP = "#9C958A"


def v3_styles(st):
    """v3: big painted fur clumps everywhere (mantle, collar, onuce), hanging locks as single painted locks, the
    cloak's back with 5 deep folds, wear, a muddy hem and a 0.10 tablet border, the forearm wraps as skewed strips,
    the wolf pelt's head and a bigger rust emblem with a bone outline."""
    global EMBLEM3
    cap = lay_highlight_cap(0.86)
    EMBLEM3 = lay_emblem3(0.0, 1.50, 0.47)
    st["mantle"] = dict(kind="fur_clumps", root=FUR3_ROOT, mids=FUR3_MIDS, tip=FUR3_TIP, along="v",
                        size=(0.30, 0.50), coverage=3.0, tip_share=0.6, tip_len=0.30, density=1.0, layers=[cap])
    st["mantle_in"] = dict(kind="fur_clumps", root="#2A221B", mids=(("#4E4034", 1.0),), tip="#5E4E3E", along="v",
                           size=(0.20, 0.34), coverage=1.2, tip_share=0.3, density=0.4)
    st["fur_roll"] = dict(kind="fur_clumps", root=FUR3_ROOT, mids=(("#6C5844", 0.5), ("#7A6450", 0.35),
                                                                   ("#5C4A3A", 0.15)), tip=FUR3_TIP, along="u",
                          size=(0.20, 0.34), coverage=2.6, tip_share=0.6, tip_len=0.32, turn=0.5, density=1.1,
                          layers=[cap])
    st["fur_tuft"] = dict(kind="fur_clumps", root=FUR3_ROOT, mids=FUR3_MIDS, tip="#857560", along="v", flip=True,
                          size=(0.07, 0.13), coverage=3.0, tip_share=0.4, turn=0.25, density=1.6)
    st["fur_shaft"] = dict(kind="fur_clumps", root=FUR3_ROOT, mids=FUR3_MIDS, tip=FUR3_TIP, along="v",
                           size=(0.12, 0.22), coverage=2.6, tip_share=0.5, density=1.1, layers=[cap])
    st["pelt_head"] = dict(kind="fur_clumps", root=FUR3_ROOT, mids=FUR3_MIDS, tip=FUR3_TIP, along="v",
                           size=(0.10, 0.18), coverage=2.4, tip_share=0.45, density=2.2,
                           layers=[lay_pelt_face(), cap])
    st["pelt_ear"] = dict(kind="fur_lock", root="#2E261F", mid="#5C4A3A", tip="#3A2F26", tip_from=0.75,
                          density=1.6, layers=[lay_ear_inner()])
    st["cloak"] = dict(col=WOOL, weave=0.05, weave_period=0.04, diag=True, slub=0.04, mottle=0.08,
                       fold_amount=0.55, relief=0.5, ridge=0.6, density=0.9, layers=[
        lay_linen_folds(0.5, 0.05), lay_wear(0.14, 0.35), lay_fold_streaks(),
        lay_scuffs(14, 21)]
        + lay_tablet("bottom", 0.10, 0.07) + lay_tablet("edges", 0.10, 0.02)
        + [lay_band("bottom", 0.07, WOOL_D, WOOL_D, motif="dots", motif_col=RAWHIDE, lines=0, spacing=0.05),
           EMBLEM3,
           lay_patch(0.70, 0.95, 0.24, 0.20, "#5A5048", 3, 0.2), lay_patch(-0.62, 2.0, 0.18, 0.22, "#3F3934", 7, -0.3),
           lay_sewn_seams((-0.55, 0.0, 0.55), 0.82, 1.06), lay_creases(6, 0.40, 13, 0.10),
           lay_mud(0.22, 29), lay_band_shadows([(0.07, 0.17)], below=0.08, above=0.08, edges=0.14), cap])
    st["wrap"] = dict(kind="leather", col=LEATHER_M, layers=[lay_wrap_strips()], density=1.4)
    st["wrap_end"] = dict(kind="leather", col="#55402F", stitch_rows=None, density=1.2)


# ---------------------------------------------------------------------------------------------------------------
# small parts


def chain_tube(p0, p2, sag, name, layer="L5_Ozdoby", weights="UpperTorso", wire=0.012, seg=10, style="iron_dark",
               slot="iron", sides=3):
    p1 = (p0 + p2) / 2 + sag
    pts = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / seg for i in range(seg + 1)]]
    return [Piece(name, layer, slot, style, weights, rows=G.tube_rows(pts, wire, sides, closed_path=False),
                  closed=True, uvmode="norm", inside=(p0 + p2) / 2)]


def fur_tube(path, rad, sides, closed_path, seed, lump=0.16, up=Z, jitter=0.012):
    """A lumpy fur roll along a path (rings of `sides` points, half axes rad(f) -> (a, b), noise pushed)."""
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


def fur_tufts(specs, name, layer, wt, out_fn, style="fur_tuft", up=False):
    """Locks of fur hanging from a roll / hem: specs [(root, length, width, lean)]: leaf-shaped (narrow root,
    widest at 0.4, a soft point curling outward), flat diamond section; random length and lean (no teeth row)."""
    pcs = []
    for k, (p0, ln, wd, lean) in enumerate(specs):
        out = out_fn(p0)
        side = Z.cross(out).normalized()
        d = ((Z * 0.62 + out * 0.78) if up else (-Z * 0.85 + out * 0.40)) + side * (0.25 * lean)
        d.normalize()
        if up:  # standing locks curl back and down at the tip
            out = (out - Z * 0.6).normalized()
        pts = [p0, p0 + d * (ln * 0.4) + out * 0.012, p0 + d * (ln * 0.75) + out * 0.03, p0 + d * ln + out * 0.055]
        rads = [(wd * 0.22, wd * 0.55), (wd * 0.26, wd), (wd * 0.18, wd * 0.72), (0.012, wd * 0.28)]
        rows = []
        for q, (a, b) in zip(pts, rads):
            rows.append([q + out * (math.cos(2 * math.pi * i / 4) * a) + side * (math.sin(2 * math.pi * i / 4) * b)
                         for i in range(4)])
        pcs.append(Piece(f"{name}_{k}", layer, "fur", style, wt, rows=rows, closed=True, uvmode="norm",
                         caps=(None, pts[-1] + d * 0.025 + out * 0.01), share=name, inside=pts[1]))
    return pcs


def cone_piece(base, d, L, r, name, layer, wt, style, slot, sides=6, share=None, curve=None):
    """A fang / claw: a curved cone from base along d (bent towards `curve` at the tip)."""
    d = d.normalized()
    pts = [base - d * 0.01, base + d * (L * 0.35), base + d * (L * 0.7), base + d * L]
    if curve is not None:
        for k, t in enumerate((0.0, 0.35, 0.7, 1.0)):
            pts[k] = pts[k] + curve * (L * 0.25 * t * t)
    rads = [r, r * 0.92, r * 0.6, r * 0.12]
    rows = G.tube_rows(pts, lambda f: interp(f, [0.0, 0.33, 0.66, 1.0], rads), sides, closed_path=False)
    return Piece(name, layer, slot, style, wt, rows=rows, closed=True, uvmode="norm",
                 caps=(pts[0] - d * 0.005, pts[-1] + d * 0.012), share=share, inside=pts[1])


# ---------------------------------------------------------------------------------------------------------------
# L1 tunic, sleeves, trousers

TUNIC = [(0.36, 0.700, 0.420, 0.0, 2.5), (0.62, 0.660, 0.408, 0.0, 2.45), (0.95, 0.752, 0.432, -0.012, 2.4),
         (1.26, 0.862, 0.448, -0.02, 2.4), (1.47, 0.882, 0.426, -0.01, 2.4), (1.625, 0.798, 0.386, 0.0, 2.35),
         (1.745, 0.628, 0.328, 0.01, 2.25), (1.84, 0.458, 0.286, 0.01, 2.1), (1.90, 0.304, 0.260, 0.01, 2.0)]


def tunic_ab(z, off=0.0):
    zs = [p[0] for p in TUNIC]
    return (interp(z, zs, [p[1] for p in TUNIC]) + off, interp(z, zs, [p[2] for p in TUNIC]) + off,
            interp(z, zs, [p[3] for p in TUNIC]), interp(z, zs, [p[4] for p in TUNIC]))


def w_skirt(p, band=0.42, lower=0.6, soft=0.3):
    """Skirts and flaps below the hips: the thigh's pull on the front and side panels lowered (the rest goes to the
    LowerTorso; the back keeps it), a wide left/right blend (no sharp wedges at the run's thigh)."""
    r = math.hypot(p.x, p.y) or 1.0
    k = soft * (1.0 - ss(0.2, 0.7, p.y / r))
    w = w_trunk(p, band, lower * (1 - k))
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


SKIRT = [(0.40, 0.712, 0.436), (0.15, 0.742, 0.470), (-0.15, 0.782, 0.512), (-0.45, 0.832, 0.556),
         (-0.74, 0.880, 0.598)]


def tunic():
    pcs = []
    torso_w = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 16) for z, a, b, cy, n in TUNIC]
    pcs.append(Piece("tunic_torso", "L1_Spodnia", "linen", "tunic_torso", torso_w, rows=rows, closed=True))
    # the knee-length skirt, split in front (and a short split at the back) for the stride
    rows, cents, amps = [], [], []
    for (z, a, b), gf in zip(SKIRT, (1.0, 3.0, 7.0, 11.0, 14.0)):
        if v3():  # v3: an A-line hem (below the hands' reach, z < -0.25): the side flares to ~1.0
            a += 0.16 * ss(-0.25, -0.74, z)
            b += 0.05 * ss(-0.25, -0.74, z)
        rows.append(G.ring(Vector((0, 0.0, z)), a, b, 2.3, 23, -90 + gf, 270 - gf))
        cents.append(Vector((0, 0, z)))
        amps.append(0.0 if z > 0.3 else 0.03 * ss(0.3, -0.7, z))
    rows = rows[::-1]
    cents, amps = cents[::-1], amps[::-1]
    rows, F = fold_rows(rows, cents, amps, 9, phase=0.7, edge_fade=0.06, closed=False)
    pcs.append(Piece("tunic_skirt", "L1_Spodnia", "linen", "tunic_skirt", lambda p: w_skirt(p, 0.42, 0.6, 0.3),
                     rows=rows, closed=False, fold=F, inside=Vector((0, 0, -0.2))))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        # the forearm sleeve (under the wraps) to the wrist
        prof = [(-0.05, 0.172, 0.240), (0.02, 0.168, 0.226), (0.16, 0.196, 0.214), (0.34, 0.208, 0.208),
                (0.52, 0.212, 0.206), (0.66, 0.222, 0.214)]
        if v3():  # v3: slimmer under the slimmer wraps (pushed out of the forearm below)
            prof = [(-0.05, 0.172, 0.240), (0.02, 0.168, 0.226), (0.16, 0.176, 0.184), (0.34, 0.182, 0.178),
                    (0.52, 0.190, 0.186), (0.66, 0.210, 0.204)]
        c = [Vector((sx * 0.96, -0.01, z)) for z, _, _ in prof]
        rows = [G.ring(cc, a, b, 2.2, 12) for cc, (z, a, b) in zip(c, prof)]
        pcs.append(Piece("under_sleeve_" + side, "L1_Spodnia", "linen", "under_sleeve", side + "LowerArm",
                         rows=rows, closed=True))
        # the upper sleeve: a slightly loose rust sleeve from the elbow to the shoulder (Mag Szronu's cap)
        prof = [(0.56, 0.236), (0.66, 0.240), (0.76, 0.246), (0.86, 0.252), (1.00, 0.262), (1.16, 0.266),
                (1.30, 0.262)]
        amps = [0.008, 0.010, 0.012, 0.008, 0.010, 0.008, 0.004]
        c = [sleeve_centre(sx, z) for z, _ in prof]
        rows = [G.ring(cc, min(r, sleeve_xa(z)), r * 0.97, 2.1, 12) for cc, (z, r) in zip(c, prof)]
        for z in (1.43, 1.53, 1.60, 1.645):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.36) / 0.33) ** 2))
            outer, inner = 0.87 + 0.30 * e, interp(z, [1.43, 1.53, 1.60, 1.645], [0.80, 0.79, 0.75, 0.71])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.255 * e, 2.1, 12))
            c.append(cc)
            amps.append(0.0)
        capp = Vector((sx * 0.84, 0, 1.685))
        rows, F = fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        pcs.append(Piece("sleeve_" + side, "L1_Spodnia", "linen", "sleeve", w_arm(side), rows=rows, closed=True,
                         fold=F, caps=(None, capp)))
        # baggy trousers tucked into the leg wraps
        prof = [(-1.40, 0.276, 0.286, 0.02), (-1.20, 0.300, 0.310, 0.02), (-1.02, 0.312, 0.312, 0.0),
                (-0.78, 0.318, 0.318, 0.0), (-0.52, 0.330, 0.330, 0.0), (-0.32, 0.336, 0.336, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("trousers_" + side, "L1_Spodnia", "linen", "trousers", w_leg(side), rows=rows, closed=True))
    return pcs


def sleeve_centre(sx, z):
    return Vector((sx * (0.955 - 0.55 * max(0.0, z - 1.37) + 0.05 * ss(0.8, 0.15, z)), 0.0, z))


def sleeve_xa(z):
    return 0.215 + 0.055 * ss(0.85, 1.1, z) + 0.035 * ss(0.66, 0.44, z)


# ---------------------------------------------------------------------------------------------------------------
# L2 lamellar

LAM_TIERS = [0.30, 0.52, 0.74, 0.96, 1.18, 1.40, 1.60]  # tier boundaries (z): 6 tiers
LAM_OFF = 0.050  # over the tunic
LAM_FLARE = 0.030  # each tier's lower edge stands off by this much
LAM_TOP = [(1.70, 0.0), (1.80, 0.0), (1.87, 0.0)]  # the yoke rows over the shoulders (z, extra)


def lam_ring(z, extra, C=28):
    a, b, cy, n = tunic_ab(z, LAM_OFF + extra)
    return G.ring(Vector((0, cy, z)), a, b, n, C)


def record_tiers(p, key, tier_rows):
    """The visible tier bands of a stepped grid in studs along its middle column (the painter's sv)."""
    mid = p.col_cum[len(p.rows[0]) // 2]
    TIERS[key] = [(mid[j0], mid[j1]) for j0, j1 in tier_rows]
    TIERS[key + "_H"] = mid[-1]


def lamellar():
    pcs = []
    rows, tier_rows = [], []
    for k in range(len(LAM_TIERS) - 1):
        z0, z1 = LAM_TIERS[k], LAM_TIERS[k + 1]
        lo = z0 - (0.0 if k == 0 else 0.035)
        rows.append(lam_ring(lo, LAM_FLARE))
        rows.append(lam_ring(z1, 0.0))
        tier_rows.append((len(rows) - 2, len(rows) - 1))
    for z, ex in LAM_TOP:
        rows.append(lam_ring(z, ex))
    torso_w = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    p = Piece("lam_torso", "L2_Lamelka", "iron" if iron_lam() else "leather", "lam_torso", torso_w, rows=rows,
              closed=True, inside=Vector((0, 0, 1.0)))
    record_tiers(p, "lam_torso", tier_rows)
    pcs.append(p)
    return pcs


TASSETS = [(-62.0, 52.0), (-118.0, 52.0), (60.0, 56.0), (120.0, 56.0)]  # front and back pairs (the sides free
# for the hands: the rust tunic shows there)
TASSET_Z = [0.40, 0.10, -0.20, -0.50]


def tassets(belt_ab):
    """Four lamellar flaps (TASSETS: a front and a back pair) from under the belt to mid-thigh (3 tiers each), an A-line flare, gaps between them."""
    pcs = []
    ba, bb = belt_ab
    first = None
    for k, (tc, span) in enumerate(TASSETS):
        rows, tier_rows = [], []
        for ti in range(len(TASSET_Z) - 2, -1, -1):  # from the bottom tier up: (lower edge flared, top) each
            z0, z1 = TASSET_Z[ti], TASSET_Z[ti + 1]
            for z, ex in ((z1, LAM_FLARE), (z0 + (0.0 if ti == 0 else -0.03), 0.0)):
                fl = 0.105 * (0.40 - z)
                a, b = ba - 0.02 + fl + ex, bb - 0.02 + fl * 1.05 + ex
                t0, t1 = tc - span / 2, tc + span / 2
                if v3():  # v3: the lowest tier flares out and round to the side (A-line; the hands end at -0.25)
                    kf = ss(-0.22, -0.50, z)  # v5: was `k` (it overwrote the flap's index: all named tasset_0.0)
                    a += 0.13 * kf
                    b += 0.05 * kf
                    if abs(math.cos(math.radians(t0))) > abs(math.cos(math.radians(t1))):
                        t0 -= math.copysign(17.0 * kf, t1 - t0)
                    else:
                        t1 += math.copysign(17.0 * kf, t1 - t0)
                rows.append(G.ring(Vector((0, 0.0, z)), a, b, 2.4, 7, t0, t1))
        n = len(rows)
        tier_rows = [(j, j + 1) for j in range(0, n, 2)]
        p = Piece(f"tasset_{k}", "L2_Lamelka", "iron" if iron_lam() else "leather", "lam_tasset",
                  lambda q: w_skirt(q, 0.42, 0.6, 0.30), rows=rows, closed=False,
                  double={"thick": 0.014, "style": "belt", "slot": "leather", "density": 0.3},
                  inside=Vector((0, 0, 0.0)))
        if first is None:
            record_tiers(p, "lam_tasset", tier_rows)
            first = p
        pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 cloak, fur mantle, collar


def cloak(under_all, under_trunk, hem_back=-1.58):
    """A long cloak from the collar to the calves, hanging behind the arms, widening over the skirt below the hands;
    below the hips it is skinned like a skirt (it follows the legs). Mag Szronu v1b's cloak."""
    bvh_all, bvh_trunk = grid_bvh(under_all), grid_bvh(under_trunk)
    C, R = 21, 12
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
        if v3():
            return interp(z, [-2.0, -1.0, -0.55, 0.0, 0.8, 1.2, 1.40], [1.30, 1.16, 1.04, 0.80, 0.70, 0.74, 0.86])
        return interp(z, [-2.0, -1.0, -0.55, 0.0, 0.8, 1.2, 1.40], [1.20, 1.02, 0.86, 0.76, 0.70, 0.74, 0.86])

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
            z_hem = hem_back + 0.50 * e ** 1.7
            z_top = 1.86 - 0.05 * e ** 2
            z = lerp(z_hem, z_top, s_ ** 0.9)
            k_all = ss(1.28, 1.46, z)
            r = hull_r(bvh_trunk, z, t) * (1 - k_all) + hull_r(bvh_all, z, t) * k_all if 0 < k_all < 1 else \
                hull_r(bvh_all if k_all >= 1 else bvh_trunk, z, t)
            r += lerp(0.09, 0.04, s_)
            p = Vector((r * math.cos(t), cy + r * math.sin(t), z))
            if rows and z < 1.5:
                above = rows[-1][i]
                p.y = max(p.y, above.y - 0.012)
                p.y += 0.07 * (1 - s_) ** 1.5 * max(0.0, math.sin(t))
            xmax = interp(z, [-2.0, -1.0, -0.55, 0.0, 0.8, 1.2, 1.40, 1.56], [1.22, 1.04, 0.88, 0.78, 0.72, 0.76,
                                                                              0.90, 1.4])
            if v3():
                xmax = interp(z, [-2.0, -1.0, -0.55, 0.0, 0.8, 1.2, 1.40, 1.56], [1.32, 1.18, 1.06, 0.82, 0.72,
                                                                                  0.76, 0.90, 1.4])
            if abs(p.x) > xmax:
                p.x = math.copysign(xmax, p.x)
            row.append(p)
        rows.append(row)
    rows = rows[::-1]
    cents = [Vector((0, cy, sum(q.z for q in r_) / len(r_))) for r_ in rows]
    amps = [0.055, 0.05, 0.044, 0.037, 0.030, 0.022, 0.015, 0.009, 0.004, 0.0, 0.0, 0.0]
    if v3():  # v3: 5 deep vertical folds across the back (not 17 ripples), running up under the mantle
        amps = [0.085, 0.080, 0.074, 0.067, 0.060, 0.052, 0.044, 0.036, 0.026, 0.016, 0.008, 0.0]
        rows, F = fold_rows(rows, cents, amps, 12, phase=1.2, edge_fade=0.05, second=0.15, closed=False)
    else:
        rows, F = fold_rows(rows, cents, amps, 17, phase=0.3, edge_fade=0.05, closed=False)
    for i, q in enumerate(rows[0]):
        q.z += 0.04 * F[0][i]

    def torso(p):
        up = ss(0.20, 0.70, p.z)
        base = {"UpperTorso": up, "LowerTorso": 1 - up} if up < 1 else {"UpperTorso": 1.0}
        k = ss(0.30, -0.40, p.z)
        if k <= 0:
            return base
        wl = w_skirt(p, 0.6, 0.6, 0.3)
        out = {b: v * (1 - k) for b, v in base.items()}
        for b, v in wl.items():
            out[b] = out.get(b, 0.0) + v * k
        return out
    wt = w_shoulders(0.55, z0=1.80, z1=1.40, x0=0.70, x1=1.10, base=torso)
    pcs = [Piece("cloak", "L3_Plaszcz", "fur" if fur_cloak() else "velvet", "cloak", wt, rows=rows, closed=False,
                 fold=F, double={"thick": 0.032, "style": "lining_cloak", "slot": "velvet", "density": 0.35},
                 inside=Vector((0, cy, 0.6)))]
    return pcs, rows, wt


def mantle(cloak_bvh):
    """The fur mantle over the shoulders: to the chest in front, over the elbows at the sides, to mid-back behind;
    open in front; a ragged hem (random dags of very different depth, a few long points), thick (a fur lining).
    Pushed out of the cloak and the sleeves."""
    prof = [(1.88, 0.50, 0.41, 0.03, 15), (1.82, 0.70, 0.48, 0.04, 15), (1.74, 0.90, 0.55, 0.05, 16),
            (1.64, 1.07, 0.61, 0.06, 17), (1.51, 1.20, 0.66, 0.07, 18), (1.36, 1.29, 0.70, 0.07, 19),
            (1.20, 1.34, 0.73, 0.07, 20), (1.06, 1.36, 0.75, 0.07, 21)]
    if v6():  # v6: 2 more rows round the shoulders' curve (v5 read faceted there), a little outside the chord
        prof = prof[:3] + [(1.695, 0.995, 0.58, 0.055, 16.5)] + prof[3:4] + [(1.578, 1.152, 0.635, 0.065, 17.5)] \
            + prof[4:]
    prof = prof[::-1]
    C = 36
    conc = 0.65 if v6() else 0.45  # v6: more of the 36 columns across the back (the hem's locks), none added
    if v4():  # v4: the columns ~1.8x denser across the back (the hem's clumps need the vertices there)
        def wring(c, a, b, g):
            out = []
            for i in range(C):
                f = i / (C - 1)
                f = f + conc * math.sin(2 * math.pi * f) / (2 * math.pi)
                x, y = G.se(math.radians(-90 + g + (360 - 2 * g) * f), a, b, 2.1)
                out.append(c + X * x + Y * y)
            return out
        rows = [wring(Vector((0, cy, z)), a, b, g) for z, a, b, cy, g in prof]
    else:
        rows = [G.ring(Vector((0, cy, z)), a, b, 2.1, C, -90 + g, 270 - g) for z, a, b, cy, g in prof]
    r = random.Random(17)
    dags = [0.0] * C
    for i in range(C):
        dags[i] = r.choice((0.0, 0.03, 0.06, 0.10, 0.16)) * r.uniform(0.7, 1.2)
    for i in (5, 12, 17, 21, 27, 31):  # a few long points
        dags[i] += r.uniform(0.10, 0.18)
    lobes = None
    cut, tips = (back_lock_cut6(rows[0]) if v6() else back_lock_cut(rows[0])) if v5() else ({}, {})
    if v4() and not v5():  # v4: the back's hem ~0.3 higher (the emblem shows under it), broken into 7 uneven scallops
        lr = random.Random(29)
        nl = 7
        cuts = sorted(lr.uniform(-0.35, 0.35) / nl + k / nl for k in range(1, nl))
        lobes = ([0.0] + cuts + [1.0], [0.11 * lr.uniform(0.7, 1.3) for _ in range(nl)])
        MANTLE_LOBES[:] = [33.0 + 114.0 * (lobes[0][k] + lobes[0][k + 1]) / 2 for k in range(nl)]
    for i, p in enumerate(rows[0]):
        t = math.atan2(p.y - 0.07, p.x)
        back = max(math.sin(t), 0.0)
        p.z = 1.00 - 0.40 * back ** 1.3 - 0.05 * max(math.cos(t) ** 2, 0.0) ** 6
        e = min(i, C - 1 - i) / (C - 1)
        if v5():  # v5: the back's hem as high as v4's, cut into tapering locks below it (see back_lock_cut)
            p.z = 1.00 - 0.10 * back ** 1.3 - 0.05 * max(math.cos(t) ** 2, 0.0) ** 6
            if back > 0.55:
                dags[i] = cut[i] if i in cut else r.uniform(0.0, 0.03)
            elif v6() and i in cut:
                dags[i] = cut[i]
        if lobes is not None:
            p.z = 1.00 - 0.10 * back ** 1.3 - 0.05 * max(math.cos(t) ** 2, 0.0) ** 6
            if back > 0.55:
                dags[i] = 0.0
                f = (math.degrees(math.atan2(p.y - 0.07, p.x)) - 33.0) / 114.0  # 33..147 deg across the back
                if 0.0 <= f <= 1.0:
                    ed, dp = lobes
                    k = max(0, min(len(dp) - 1, int(np.searchsorted(ed, f)) - 1))
                    lf = (f - ed[k]) / max(1e-4, ed[k + 1] - ed[k])
                    dags[i] = dp[k] * math.sin(math.pi * lf) ** 0.7
        p.z -= dags[i] * ss(0.0, 0.06, e)
        if back > 0.3:
            p.y = max(p.y, 0.74 * math.sin(t))
    for i, (shift, out) in tips.items():  # v5: the lock tips lean sideways (along the hem) and curl out a little
        p = rows[0][i]
        o = Vector((p.x, p.y - 0.07, 0)).normalized()
        nb = rows[0][i + 1] - rows[0][i - 1]
        nb.z = 0
        rows[0][i] = p + nb.normalized() * shift * nb.length * 0.5 + o * out
    for j in (1, 2):
        for i, p in enumerate(rows[j]):
            t = math.atan2(p.y - 0.07, p.x)
            back = max(math.sin(t), 0.0)
            p.z = lerp(p.z, rows[0][i].z + dags[i] + (prof[j][0] - prof[0][0]), 0.6 * back ** 1.3)
            if j == 1 and back > 0.3:
                p.y = max(p.y, 0.72 * math.sin(t))
    if v5():  # v5: 4 deep V notches in the hem at the sides (they break the trapezoid's straight flanks)
        for a_n, hw, dep in MANTLE_NOTCHES:
            if v6():  # v6: rounded scallops, a little shallower and wider (the V's sharp corners read as facets)
                hw, dep = hw * 1.35, dep * 0.8
            for i in range(C):
                t = math.degrees(math.atan2(rows[0][i].y - 0.07, rows[0][i].x))
                dd = abs((t - a_n + 180.0) % 360.0 - 180.0)
                if dd < hw:
                    k = dep * ((0.5 + 0.5 * math.cos(math.pi * dd / hw)) if v6() else (1 - dd / hw) ** 1.2)
                    rows[0][i].z += k
                    rows[1][i].z += 0.55 * k
                    rows[2][i].z += 0.18 * k
    cents = [Vector((0, rr[3], rr[0])) for rr in prof]
    amps = [0.035, 0.026, 0.016, 0.008] + [0.0] * (len(rows) - 4)
    rows, F = fold_rows(rows, cents, amps, 11, edge_fade=0.06, closed=False)
    # lumpy fur: noise on every point (a pelt, not a cloth)
    for j, row in enumerate(rows):
        for i, p in enumerate(row):
            d = Vector((p.x, p.y - 0.06, 0))
            if d.length > 1e-4:
                lump = r.uniform(-0.012, 0.022)
                lk = 0.15 if v5() else (0.45 if v4() else 1.0)  # v5: nearly smooth (the critic: facets)
                row[i] = p + d.normalized() * (lump * lk * (1 - 0.6 * j / len(rows)))
    push_out_arms(rows, 0.38, z1=1.28, x=0.955)
    print("  mantle: points out of the cloak", push_out_from(rows, cloak_bvh, 0.05,
                                                            lambda q: Vector((0, 0.03, q.z))))
    wt = w_shoulders(0.75)
    # v3: a plain grid UV (the trapezoid's sheared columns at the open front edges smeared the fur over the
    # shoulders' tops); the clumps now run down the columns, from the collar to the hem
    pcs = [Piece("mantle", "L3_Plaszcz", "fur", "mantle", wt, rows=rows, closed=False, fold=F,
                 double={"thick": 0.05, "style": "mantle_in", "slot": "fur", "density": 0.4},
                 inside=Vector((0, 0, 1.4)), uvmode="norm" if v3() else "trap")]
    return pcs, wt, rows


def mantle_locks(rows, wt):
    """Long locks hanging from the mantle's hem (back and front; not over the arms), random length and lean."""
    r = random.Random(23)
    hem = rows[0]
    specs = []
    C = len(hem)
    for i in range(1, C - 1):
        p = hem[i]
        t = math.atan2(p.y - 0.07, p.x)
        if abs(math.cos(t)) > 0.80:  # over the arms: no locks (they would hang into the sleeve)
            continue
        if r.random() < 0.25:
            continue
        ln = r.choice((0.08, 0.12, 0.16, 0.22, 0.28)) * r.uniform(0.85, 1.15)
        wd = r.uniform(0.09, 0.14)
        if v4() and math.sin(t) > 0.55:  # v4: the back's hem gets 7 uneven clumps below instead
            r.uniform(-0.9, 0.9)
            continue
        if v3():  # v3: no lock reaching below the chest (the waist reads clean)
            if p.z < 0.74:
                r.uniform(-0.9, 0.9)
                continue
            ln = min(ln, p.z - 0.66)
        q = p + Vector((p.x, p.y - 0.07, 0)).normalized() * 0.02 + Z * 0.02
        specs.append((q, ln, wd, r.uniform(-0.9, 0.9)))
    pcs = fur_tufts(specs, "mantle_lock", "L3_Plaszcz", wt, lambda q: Vector((q.x, q.y - 0.07, 0)).normalized())
    if v4() and not v5():
        pcs += back_clumps(hem, wt)
    return pcs


def back_lock_cut(hem):
    """v5: the back's hem (40..140 degrees round the mantle) cut into 6 tapering locks in the mantle itself (the
    critic: v4's 7 separate clumps read as boxy lumps): each lock 2 or 3 columns wide (~0.14-0.2 studs), 0.15-0.35
    long (2-3x its width), its tip on one side of the middle and leaning +-20 degrees (shift along the hem), short
    uneven gaps between (0-2 columns of a slightly ragged edge), lengths out of order. Returns ({column: drop},
    {tip column: (sideways shift in half-steps, outward curl)})."""
    r = random.Random(67)
    cols = [i for i, p in enumerate(hem) if 40.0 <= math.degrees(math.atan2(p.y - 0.07, p.x)) <= 140.0]
    cols.sort(key=lambda i: math.degrees(math.atan2(hem[i].y - 0.07, hem[i].x)))
    lengths = [0.27, 0.18, 0.34, 0.21, 0.31, 0.16]
    widths = [3, 2, 3, 2, 3, 2]
    gaps = [1, 0, 2, 1, 0, 1, 1]
    while sum(widths) + sum(gaps) > len(cols) - 1 and max(gaps) > 0:
        gaps[gaps.index(max(gaps))] -= 1
    while sum(widths) + sum(gaps) > len(cols) - 1 and 3 in widths:
        widths[widths.index(3)] = 2
    cut, tips = {}, {}
    k = gaps[0]
    for n, (L, w) in enumerate(zip(lengths, widths)):
        if k + w >= len(cols):
            break
        span = cols[k:k + w + 1]  # bases at both ends
        ti = 1 if w == 2 else r.choice((1, 2))
        for q, c in enumerate(span):
            if q == 0 or q == w:
                cut[c] = r.uniform(0.0, 0.02)
            elif q == ti:
                cut[c] = L
                tips[c] = (r.uniform(-0.7, 0.7), 0.035)
            else:
                cut[c] = L * r.uniform(0.45, 0.6)
                tips[c] = (0.0, 0.02)
        k += w + gaps[n + 1]
    return cut, tips


def back_lock_cut6(hem):
    """v6: the back's hem (35..145 degrees; the mantle's columns now denser there) cut into 6 locks of very
    different length (0.08-0.30), each leaning its own way (-15..+15 degrees: the tip shifted along the hem by
    L * tan(angle)); locks 2 and 3 share a half-deep base, so they read as one wider forked clump; one flat gap
    (2 columns of plain hem) between the clump and the next lock; the other locks share their bases (a V between
    them), the lengths out of order: no row of teeth."""
    r = random.Random(71)
    cols = [i for i, p in enumerate(hem) if 35.0 <= math.degrees(math.atan2(p.y - 0.07, p.x)) <= 145.0]
    cols.sort(key=lambda i: math.degrees(math.atan2(hem[i].y - 0.07, hem[i].x)))
    # (length, width in columns, lean in degrees, columns of flat gap after it, merged with the next lock)
    locks = [(0.19, 2, -12.0, 0, False), (0.30, 2, -7.0, 0, True), (0.24, 2, 6.0, 2, False),
             (0.08, 2, 15.0, 0, False), (0.27, 3, -15.0, 0, False), (0.12, 2, 9.0, 0, False)]
    need = sum(w + g for _, w, _, g, _ in locks) + 1
    off = max(0, (len(cols) - need) // 2)
    cut, tips = {}, {}
    k = off
    for n, (L, w, lean, gap, merged) in enumerate(locks):
        if k + w >= len(cols):
            break
        span = cols[k:k + w + 1]
        ti = 1 if w == 2 else 2 if lean < 0 else 1
        for q, c in enumerate(span):
            if q == 0 or q == w:
                if c not in cut:
                    cut[c] = r.uniform(0.0, 0.02)
                if q == w and merged:  # a shallow fork between two locks of one clump
                    cut[c] = 0.45 * min(L, locks[n + 1][0])
            elif q == ti:
                cut[c] = L
                step = 0.5 * (hem[min(c + 1, len(hem) - 1)] - hem[max(c - 1, 0)]).length
                tips[c] = (max(-0.9, min(0.9, L * math.tan(math.radians(lean)) / max(1e-3, step))), 0.035)
            else:
                cut[c] = L * r.uniform(0.5, 0.62)
                tips[c] = (0.0, 0.02)
        for g in range(gap):
            gc = cols[min(len(cols) - 1, k + w + 1 + g)]
            cut[gc] = 0.005
        k += w + gap
    return cut, tips


# v5: (angle round the mantle in degrees: 90 = the middle of the back, 0 = over the left arm; half width; depth)
MANTLE_NOTCHES = [(9.0, 9.0, 0.17), (171.0, 8.0, 0.16), (-24.0, 9.0, 0.14), (203.0, 9.0, 0.15)]
# v5: the strands falling from the shoulders over the upper arms: (angle, length, side)
ARM_STRANDS = [(21.0, 0.38, "Left"), (33.0, 0.30, "Left"), (153.0, 0.37, "Right")]


def arm_strands(rows, wt, cloak_bvh):
    """v5: 3 longer strands of fur (0.30-0.38) falling from the shoulders' back over the upper arms (two on the
    left, one on the right: the mantle's trapezoid outline broken). Each a slightly convex lock (4 rows x 3
    columns, 2.2-2.6x longer than wide) continuing the mantle's surface, bending down under its weight, tapering to
    a point and turned a little; as thick as a thin pelt, its root tucked 0.06 up over the hem so it reads as part
    of the mantle; skinned like the mantle at the root, blending half-way to the upper arm towards the tip."""
    r = random.Random(53)
    hem, up1 = rows[0], rows[1]
    C = len(hem)
    angs = [math.degrees(math.atan2(p.y - 0.07, p.x)) for p in hem]
    specs = []
    for a, L, side in ARM_STRANDS:
        specs.append((a, L, L / r.uniform(2.2, 2.6), r.uniform(-12.0, 12.0), side))
    pcs = []
    for k, (a, L, w, lean, arm) in enumerate(specs):
        i = min(range(C - 1), key=lambda ii: abs(((angs[ii] + angs[ii + 1]) / 2 - a + 180.0) % 360.0 - 180.0))
        a0, a1 = angs[i], angs[i + 1]
        f = 0.0 if abs(a1 - a0) < 1e-4 else max(0.0, min(1.0, (a - a0) / (a1 - a0)))
        q = hem[i].lerp(hem[i + 1], f)
        qu = up1[i].lerp(up1[i + 1], f)
        dv = (q - qu).normalized()
        tdir = hem[i + 1] - hem[i]  # in the mantle's own surface (a radial frame twisted the strands edge-on)
        tdir = (tdir - dv * tdir.dot(dv)).normalized()
        o = dv.cross(tdir).normalized()
        if o.dot(Vector((q.x, q.y - 0.07, 0))) < 0:
            o = -o
        o = (o + Y * 0.9).normalized()  # the flat side turned towards the player's camera (behind)
        tdir = o.cross(dv).normalized()
        dn = (dv * 0.75 - Z * 0.25).normalized() if arm is None else dv
        la = math.radians(lean)
        dl = (dn * math.cos(la) + tdir * math.sin(la)).normalized()
        across = (tdir - dl * tdir.dot(dl)).normalized()
        root = q - dv * 0.06 + o * 0.012
        g = (dl - Z * 0.6).normalized()  # bends down under its weight
        m1 = q + dl * (L * 0.35) + o * 0.022
        m2 = m1 + (dl + g).normalized() * (L * 0.35) + o * 0.012
        tip = m2 + g * (L * 0.30) + o * 0.025 + across * (0.15 * w * math.copysign(1.0, lean))
        nrm = o
        rws = [[c + across * (x * hw) + nrm * (0.18 * hw * (1 - abs(x))) for x in (-1.0, 0.0, 1.0)]
               for c, hw in ((root, w * 0.5), (m1, w * 0.48), (m2, w * 0.34), (tip, w * 0.08))]
        if arm is not None:
            push_out_arms(rws, 0.40, z1=1.28, x=0.955)
        push_out_from(rws, cloak_bvh, 0.04, lambda p: Vector((0, 0.03, p.z)))
        if arm is None:
            wk = wt
        else:
            def wk(p, z0=q.z, L=L, arm=arm):
                base_w = wt(p)
                kk = ss(0.0, L * 0.8, z0 - p.z) * 0.5
                out = {b: v * (1 - kk) for b, v in base_w.items()}
                out[arm + "UpperArm"] = out.get(arm + "UpperArm", 0.0) + kk
                return out
        pcs.append(Piece(f"arm_strand_{k}", "L3_Plaszcz", "fur", "arm_strand", wk, rows=rws, closed=False,
                         uvmode="norm", double={"thick": 0.025, "style": "mantle_in", "slot": "fur",
                                                "density": 0.3},
                         share="arm_strand", inside=root - o * 0.3))
    return pcs


MANTLE_LOBES = []  # v4: the back hem's lobe centres (degrees round the mantle), set by mantle()


def back_clumps(hem, wt):
    """v4: the back's hem broken into 7 uneven fur clumps (size +-30%, each turned differently, a few overlapping):
    wide flat locks hanging from the hem over the cloak's top, so the hem reads as kepy, not a straight edge."""
    r = random.Random(31)
    angs = [(p, math.degrees(math.atan2(p.y - 0.07, p.x))) for p in hem]
    specs = []
    n = 7
    for k in range(n):
        a = MANTLE_LOBES[k] + r.uniform(-3.0, 3.0) if len(MANTLE_LOBES) == n else \
            38.0 + (k + 0.5 + r.uniform(-0.3, 0.3)) * (104.0 / n)
        best = min(range(len(angs) - 1), key=lambda i: abs((angs[i][1] + angs[i + 1][1]) / 2 - a))
        p0, a0 = angs[best]
        p1, a1 = angs[best + 1]
        f = 0.0 if abs(a1 - a0) < 1e-4 else max(0.0, min(1.0, (a - a0) / (a1 - a0)))
        q = p0.lerp(p1, f)
        o = Vector((q.x, q.y - 0.07, 0)).normalized()
        sc = r.uniform(0.7, 1.3)
        q = q + o * 0.015 + Z * 0.07
        specs.append((q, 0.24 * sc, 0.13 * sc, r.uniform(-1.3, 1.3)))
    return fur_tufts(specs, "back_clump", "L3_Plaszcz", wt, lambda q: Vector((q.x, q.y - 0.07, 0)).normalized(),
                     style="back_clump")


def fur_collar(hb, mantle_bvh, body=None):
    """The big standing fur collar: a lumpy roll round the neck on the mantle, high and full behind the head (the
    outline from behind), lower and thinner in front; tufts round its lower edge."""
    n = 28 if v4() else 22  # v4: more segments and a smaller lump (v3's roll read as crumpled paper)
    A, B = 0.70, 0.56

    def at(t):
        front = max(0.0, -math.sin(t))
        back = max(0.0, math.sin(t))
        return Vector((A * math.cos(t), 0.08 + (B + 0.06 * back) * math.sin(t), 1.86 - 0.18 * front ** 1.6 + 0.24 * back ** 2)), front
    ts = [math.pi / 2 + 2 * math.pi * k / n for k in range(n)]
    path = [at(t)[0] for t in ts]

    def rad(f):
        t = math.pi / 2 + 2 * math.pi * f * (n - 1) / n
        front = max(0.0, -math.sin(t))
        back = max(0.0, math.sin(t))
        return 0.24 * (1 - 0.42 * front) * (1 + 0.15 * back), 0.19 * (1 - 0.40 * front) * (1 + 0.75 * back)
    rows = fur_tube(path, rad, 11, True, 7, lump=0.14, jitter=0.006) if v4() else fur_tube(path, rad, 9, True, 7,
                                                                                         lump=0.30)
    push_out_head(rows, hb, 0.035)
    print("  collar: points out of the mantle", push_out_from(rows, mantle_bvh, 0.02,
                                                             lambda q: Vector((0, 0.05, q.z - 0.6))))
    if body is not None:
        fr = K.pose_frames(body, ("UpperTorso",), poses=("rest",))
        print("  fur_collar: points moved", K.push_out_body(
            rows, fr, w_fixed({"UpperTorso": 1.0}), lambda q: Vector((q.x, q.y - 0.03, 0.4)).normalized(),
            reach=0.12, tol=0.006))
    # v5: true-length UVs round the roll (the plain grid squeezed the thinner front's fur into streaks)
    pcs = [Piece("fur_collar", "L3_Plaszcz", "fur", "fur_roll", "UpperTorso", rows=rows, closed=True,
                 uvmode="trap" if v5() else "norm", inside=Vector((0, 0.05, 1.86)))]
    r = random.Random(11)
    specs = []
    for k in range(26):
        t = math.pi / 2 + 2 * math.pi * (k + r.uniform(-0.3, 0.3)) / 26
        c, front = at(t)
        if front > 0.85:
            continue
        if v3() and (abs(math.sin(t) - 1.0) < (0.30 if v4() else 0.16) or k % 3 == 1 or (v4() and k % 3 == 2)):  # v3: none over the pelt; fewer (no teeth row)
            r.choice((0, 1)), r.uniform(0.85, 1.15), r.uniform(0.11, 0.16), r.uniform(-0.9, 0.9)
            continue
        o = Vector((math.cos(t), math.sin(t), 0)).normalized()
        a, b = rad(((t - math.pi / 2) / (2 * math.pi)) % 1.0)
        root = c + o * (a * 0.85) - Z * (b * 0.3)
        ln = r.choice((0.07, 0.11, 0.15, 0.20, 0.26)) * r.uniform(0.85, 1.15) * (1 - 0.4 * front)
        wd = r.uniform(0.11, 0.16) * (1 - 0.3 * front)
        specs.append((root, ln, wd, r.uniform(-0.9, 0.9)))
    pcs += fur_tufts(specs, "collar_tuft", "L3_Plaszcz", "UpperTorso",
                     lambda p: Vector((p.x, p.y - 0.05, 0)).normalized())
    # the standing ruff: locks rising from the collar's top behind the head (the outline from the player's camera)
    specs = []
    for k in range(11):
        if v3() and (3 if not v4() else 2) <= k <= (7 if not v4() else 8):  # v3: the middle is the wolf pelt's head and ears
            r.uniform(-5, 5), r.uniform(0.8, 1.2), r.uniform(0.12, 0.17), r.uniform(-0.7, 0.7)
            continue
        t = math.pi / 2 + math.radians(lerp(-62, 62, k / 10) + r.uniform(-5, 5))
        c, front = at(t)
        o = Vector((math.cos(t), math.sin(t), 0)).normalized()
        a, b = rad(((t - math.pi / 2) / (2 * math.pi)) % 1.0)
        root = c + Z * (b * 0.55) + o * (a * 0.35)
        mid = 1.0 - abs(k - 5) / 5.0
        specs.append((root, (0.16 + 0.14 * mid) * r.uniform(0.8, 1.2), r.uniform(0.12, 0.17), r.uniform(-0.7, 0.7)))
    ruff = fur_tufts(specs, "ruff", "L3_Plaszcz", "UpperTorso", lambda p: Vector((p.x, p.y - 0.05, 0)).normalized(),
                     up=True)
    for p in ruff:
        push_out_head(p.rows, hb, 0.04)
    pcs += ruff
    if v3():
        pcs += pelt_head(pcs[0], hb)
    return pcs


def pelt_head(collar, hb):
    """v3: the wolf pelt's head lying on the back of the fur collar (crown on the roll's top, the muzzle down its
    outer face: it faces the player's camera), two dark ears standing ~0.27 above the roll behind the head (the
    signature from behind at 1x); the face painted (light blaze and cheeks, dark eyes and nose)."""
    bvh = grid_bvh([collar])
    O = Vector((0.0, 0.70, 2.10))
    R, C = 9, 7
    widths = [0.060, 0.095, 0.120, 0.140, 0.180, 0.225, 0.265, 0.280, 0.255]
    k4 = 1.0
    phis = (-28.0, 84.0)
    if v4():  # v4: ~1.4x bigger (wider, longer down the roll, a higher crown); more rows for a smooth face
        k4 = 1.4
        R, C = 11, 9
        widths = [0.075, 0.115, 0.150, 0.175, 0.200, 0.235, 0.280, 0.330, 0.375, 0.395, 0.360]
        phis = (-52.0, 90.0)
    if v5():  # v5: a blunter, broader muzzle (v4's narrow tip read as a beak once it stood out)
        widths = [0.120, 0.130, 0.140, 0.150, 0.170, 0.215, 0.285, 0.335, 0.375, 0.395, 0.360]
    rows = []
    for j in range(R):
        s_ = j / (R - 1)
        phi = math.radians(lerp(phis[0], phis[1], s_))
        d = Vector((0.0, math.cos(phi), math.sin(phi)))
        w = widths[j]
        row = []
        for i in range(C):
            f = 2 * i / (C - 1) - 1
            x = f * w
            o = O + Vector((x, 0, 0))
            h = bvh.ray_cast(o + d * 1.5, -d, 2.0)
            base_p = h[0] if h[0] is not None else o + d * 0.33
            bulge = (0.040 + 0.035 * ss(0.3, 0.8, s_)) * (1 - f * f) + (0.03 * (1 - s_) * (1 - abs(f)) ** 2)
            row.append(base_p + d * (0.028 + bulge * k4))
        rows.append(row)
    if v5():  # v5: a modelled muzzle standing ~0.23 out, back and down, from the lower face; a nose row closes it
        p0 = math.radians(phis[0])
        d0 = Vector((0.0, math.cos(p0), math.sin(p0)))
        down = Vector((0.0, math.sin(p0), -math.cos(p0)))  # down the collar's surface, away from the crown
        nose = [q - d0 * 0.015 + down * 0.035 for q in rows[0]]
        for j in range(R):
            s_ = j / (R - 1)
            if s_ >= 0.5:
                continue
            phi = math.radians(lerp(phis[0], phis[1], s_))
            d = (Vector((0.0, math.cos(phi), math.sin(phi))) + Y * 0.35 - Z * 0.15).normalized()
            amt = 0.22 * (1 - s_ / 0.5) ** 0.6
            for i in range(C):
                f = 2 * i / (C - 1) - 1
                rows[j][i] = rows[j][i] + d * (amt * max(0.0, 1 - f ** 4) ** 0.8)  # a flat-topped muzzle
        rows = [nose] + rows
    push_out_head(rows, hb, 0.04)
    pcs = [Piece("pelt_head", "L3_Plaszcz", "fur", "pelt_head", "UpperTorso", rows=rows, closed=False,
                 uvmode="norm", inside=O)]
    # the ears: flat, wide at the root, standing up and a little back and out from the crown
    top = rows[-2]
    for k in (1, C - 2):
        root = top[k] - Vector((0, 0.01, 0))
        sx = math.copysign(1.0, root.x)
        up = (Z * 0.92 + Y * 0.16 + X * (0.24 * sx)).normalized()
        if v5():  # v5: the ears laid 15 degrees further back (a wolf's, not a fox's alert ears)
            up = (Matrix.Rotation(math.radians(-15.0), 3, "X") @ up).normalized()
        face = (Y - up * Y.dot(up)).normalized()  # the ear's flat face looks back
        across = up.cross(face).normalized()
        L = 0.40
        wds = [(0.150, 0.038), (0.110, 0.032), (0.054, 0.022), (0.008, 0.006)]
        if v4():  # v4: taller and wider ears: the tips ~0.45 over the collar's top
            L = 0.56
            wds = [(0.195, 0.045), (0.145, 0.038), (0.072, 0.026), (0.010, 0.007)]
        if v5():  # v5: the tips ~0.1 lower (shorter and laid back)
            L = 0.47
            wds = [(0.185, 0.045), (0.135, 0.038), (0.066, 0.026), (0.010, 0.007)]
        pts = [root, root + up * (L * 0.40), root + up * (L * 0.76), root + up * L]
        er = [[q + across * (math.cos(2 * math.pi * i / 4) * a) + face * (math.sin(2 * math.pi * i / 4) * b)
               for i in range(4)] for q, (a, b) in zip(pts, wds)]
        push_out_head(er, hb, 0.04)
        pcs.append(Piece(f"pelt_ear_{'L' if sx > 0 else 'R'}", "L3_Plaszcz", "fur", "pelt_ear", "UpperTorso",
                         rows=er, closed=True, uvmode="norm", caps=(root - up * 0.02, pts[-1] + up * 0.012),
                         inside=pts[1], share="pelt_ear"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 wolf-skull clasp, necklace, wraps, arm rings


def wolf_skull(c, axis, s, name, layer="L5_Ozdoby", wt="UpperTorso"):
    """A stylised wolf skull (bone, no blood): a wide cranium with a domed top and brow, cheekbones, a narrowing
    snout bent down at the tip; dark eye sockets and nose, two upper fangs. axis: from the back of the skull to the
    snout (pointing down-forward on the chest); s: scale (1 = 0.36 long)."""
    axis = axis.normalized()
    u, v = G.frame(axis)  # u across (width), v: the top of the skull
    # (half width, distance along the axis): a wide cranium, the cheekbones' bulge, a long narrow snout
    prof = [(0.020, 0.000), (0.095, 0.028), (0.132, 0.070), (0.142, 0.115), (0.122, 0.150), (0.082, 0.180),
            (0.060, 0.220), (0.052, 0.270), (0.046, 0.320), (0.034, 0.360), (0.010, 0.375)]
    rows = []
    for r_, d in prof:
        row = []
        for i in range(12):
            a = 2 * math.pi * i / 12
            ca, sa = math.cos(a), math.sin(a)
            hx = r_ * s
            hy = r_ * s * (0.74 if d < 0.17 else 0.66)
            if sa > 0 and d < 0.17:
                hy *= 1.15  # domed cranium
            if d > 0.17 and sa > 0:
                hy *= 0.80  # flat snout top
            drop = -0.05 * s * ss(0.16, 0.37, d)
            q = c + axis * (d * s) + u * (ca * hx) + v * (sa * hy + drop)
            row.append(q)
        rows.append(row)
    pcs = [Piece(name, layer, "bone", "bone", wt, rows=rows, closed=True, uvmode="norm",
                 caps=(c - axis * 0.005, c + axis * (0.38 * s) + v * (-0.05 * s)), inside=c + axis * 0.12 * s)]
    for sx in (1, -1):
        # the zygomatic arch: a flattened lump flaring out behind the eye
        cc = c + axis * (0.115 * s) + u * (sx * 0.13 * s) - v * (0.005 * s)
        rr = G.lathe(cc, u * sx, [(0.036 * s, -0.04 * s), (0.046 * s, 0.0), (0.03 * s, 0.03 * s),
                                  (0.008 * s, 0.045 * s)], 6, squash=0.55)
        pcs.append(Piece(f"{name}_cheek{sx}", layer, "bone", "bone", wt, rows=rr, closed=True, uvmode="norm",
                         caps=(cc - u * sx * 0.045 * s, cc + u * sx * 0.05 * s), share="skull_cheek", inside=cc))
        # the eye socket: a big dark slanted almond on the skull's top-front (inner corner lower: a hard look)
        nrm = (v * 0.85 + axis * 0.25 + u * (sx * 0.40)).normalized()
        ec = c + axis * (0.165 * s) + u * (sx * 0.066 * s) + v * (0.062 * s)
        rot = math.radians(-28 * sx)
        ov = []
        for k in range(10):
            a = 2 * math.pi * k / 10
            x_, z_ = 0.050 * s * math.cos(a), 0.030 * s * math.sin(a) * (1.0 if math.sin(a) > 0 else 0.7)
            ov.append((x_ * math.cos(rot) - z_ * math.sin(rot), x_ * math.sin(rot) + z_ * math.cos(rot)))
        vv, ff = G.prism(ov, 0.024 * s, ec, G.mat_look(nrm, up=axis), dome=0.0)
        pcs.append(Piece(f"{name}_eye{sx}", layer, "bone", "socket", wt, verts=vv, faces=ff, inside=ec - nrm * 0.01))
        # the brow ridge over the socket
        bc = ec - axis * (0.03 * s) + v * (0.012 * s)
        rr = G.tube_rows([bc - u * (sx * 0.03 * s), bc + u * (sx * 0.035 * s) + axis * (0.012 * s),
                          bc + u * (sx * 0.07 * s) + axis * (0.035 * s)], 0.011 * s, 4, closed_path=False)
        pcs.append(Piece(f"{name}_brow{sx}", layer, "bone", "bone", wt, rows=rr, closed=True, uvmode="norm",
                         share="skull_brow", inside=bc))
        # upper fang
        fb = c + axis * (0.33 * s) + u * (sx * 0.040 * s) - v * (0.07 * s)
        pcs.append(cone_piece(fb, -v + axis * 0.25, 0.10 * s, 0.017 * s, f"{name}_fang{sx}", layer, wt, "fang",
                              "bone", sides=5, share="skull_fang", curve=-axis * 0.3))
    # the nose: a dark heart-shaped hole at the snout's tip
    nc = c + axis * (0.36 * s) + v * (-0.035 * s)
    nrm = (axis * 0.75 + v * 0.65).normalized()
    ov = [(0.0, -0.02 * s), (0.022 * s, -0.004 * s), (0.026 * s, 0.012 * s), (0.012 * s, 0.02 * s), (0.0, 0.01 * s),
          (-0.012 * s, 0.02 * s), (-0.026 * s, 0.012 * s), (-0.022 * s, -0.004 * s)]
    vv, ff = G.prism(ov[::-1], 0.016 * s, nc, G.mat_look(nrm, up=axis), dome=0.0)
    pcs.append(Piece(f"{name}_nose", layer, "bone", "socket", wt, verts=vv, faces=ff, inside=nc - nrm * 0.01))
    return pcs


def skull_clasp(lft, rgt, nl, nr):
    """The wolf skull on a runic iron disc between the mantle's front edges, iron rings at the edges, chains."""
    pcs = []
    c = (lft + rgt) / 2
    c.y = min(lft.y, rgt.y) - 0.03
    c.z += 0.02
    nrm = Vector((0, -1, 0.15)).normalized()
    dr, ss_, sz = (0.27, 1.69, 0.19) if v4() else (0.20, 1.30, 0.15)  # v4: the skull 1.3x, a bigger disc
    disc = [(dr * math.cos(2 * math.pi * k / 14), dr * math.sin(2 * math.pi * k / 14)) for k in range(14)]
    v, f = G.prism(disc, 0.035, c, G.mat_look(nrm), dome=0.015)
    pcs.append(Piece("clasp_disc", "L5_Ozdoby", "iron", "iron_rune", "UpperTorso", verts=v, faces=f, inside=c))
    if v4():  # v4: a copper rim round the disc (the warm accent frames the bone skull from the front camera)
        u_, w_ = G.frame(nrm)
        rim = [c + nrm * 0.022 + u_ * (math.cos(2 * math.pi * k / 16) * (dr + 0.004)) +
               w_ * (math.sin(2 * math.pi * k / 16) * (dr + 0.004)) for k in range(16)]
        pcs.append(Piece("clasp_rim", "L5_Ozdoby", "metal", "copper", "UpperTorso",
                         rows=G.tube_rows(rim, 0.024, 5), closed=True, uvmode="norm", inside=c))
    axis = Vector((0, -0.55, -0.83))
    sc = c + nrm * 0.035 + Z * sz
    pcs += wolf_skull(sc, axis, ss_, "skull")
    for side, p, n in (("L", lft, nl), ("R", rgt, nr)):
        ring = [p + G.frame(n)[0] * (math.cos(2 * math.pi * q / 8) * 0.045) +
                G.frame(n)[1] * (math.sin(2 * math.pi * q / 8) * 0.045) for q in range(8)]
        pcs.append(Piece(f"clasp_ring_{side}", "L5_Ozdoby", "iron", "iron", "UpperTorso",
                         rows=G.tube_rows(ring, 0.014, 4), closed=True, uvmode="norm", inside=p, share="clasp_ring"))
        tgt = c + Vector((0.12 if side == "L" else -0.12, 0.0, 0.04))
        pcs += chain_tube(p + n * 0.01, tgt, Vector((0, -0.03, -0.05)), f"chain_clasp_{side}", wire=0.016)
    return pcs


def necklace(lam_bvh):
    """A necklace of fangs on a braided thong: from under the collar's sides down to the chest (below the skull),
    9 fangs of different sizes pointing down, copper beads between some of them."""
    pcs = []
    ctr = lambda q: Vector((0, 0.0, q.z))  # noqa: E731
    pts = []
    for k in range(15):
        t = k / 14
        x = 0.34 * math.cos(math.pi * t)
        z = 1.70 - 0.46 * math.sin(math.pi * t) ** 1.3
        y = -0.42 - 0.20 * math.sin(math.pi * t)
        pts.append(Vector((x, y, z)))
    rows = [pts]
    push_out_from(rows, lam_bvh, 0.03, ctr)
    pts = rows[0]
    pcs.append(Piece("neck_thong", "L5_Ozdoby", "leather", "cord", "UpperTorso",
                     rows=G.tube_rows(pts, 0.016, 4, closed_path=False), closed=True, uvmode="norm",
                     inside=pts[7]))
    r = random.Random(31)
    for k in range(3, 12):
        p = pts[k]
        mid = abs(k - 7)
        L = (0.17 - 0.018 * mid) * r.uniform(0.85, 1.1)
        rr = 0.028 - 0.0025 * mid
        out = Vector((p.x, p.y, 0)).normalized()
        d = (-Z + out * 0.25 + Vector((r.uniform(-0.15, 0.15), 0, 0))).normalized()
        base = p - Z * 0.012 + out * 0.008
        q = [base]
        push_out_from([q], lam_bvh, 0.03 + rr, ctr)
        pcs.append(cone_piece(q[0], d, L, rr, f"fang_{k}", "L5_Ozdoby", "UpperTorso", "fang", "bone", sides=6,
                              share=f"fang{k % 2}", curve=out * 0.6))
        if k in (4, 6, 8, 10):
            bc = (pts[k] + pts[k + 1]) / 2
            rowsb = G.lathe(bc, (pts[k + 1] - pts[k]).normalized(), [(0.022, -0.02), (0.03, 0.0), (0.022, 0.02)], 6)
            pcs.append(Piece(f"bead_{k}", "L5_Ozdoby", "metal", "copper", "UpperTorso", rows=rowsb, closed=True,
                             uvmode="norm", caps=(bc - Z * 0.0, bc), share="bead", inside=bc))
    return pcs


def wraps():
    """Leather strips wound over the forearm sleeves (wrist to below the elbow), a copper ring at the top, a runic
    iron plate on the outside; a twisted iron arm ring above the elbow."""
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cc = Vector((sx * 0.96, -0.01, 0.0))
        prof = [(0.03, 0.196, 0.238), (0.08, 0.204, 0.236), (0.20, 0.222, 0.234), (0.34, 0.232, 0.232),
                (0.48, 0.236, 0.232), (0.58, 0.240, 0.236)]
        if v3():  # v3: ~15% slimmer over the forearm (the sleeve under it slimmed too)
            prof = [(0.03, 0.190, 0.238), (0.08, 0.190, 0.226), (0.20, 0.194, 0.200), (0.34, 0.200, 0.196),
                    (0.48, 0.208, 0.204), (0.58, 0.218, 0.214)]
        WR = {z: (a, b) for z, a, b in prof}
        rows = [G.ring(cc + Z * z, a, b, 2.3, 14) for z, a, b in prof]
        pcs.append(Piece("wrap_" + side, "L5_Ozdoby", "leather", "wrap", side + "LowerArm", rows=rows, closed=True,
                         inside=cc + Z * 0.3))
        ra, rb = (0.250, 0.246) if not v3() else (WR[0.58][0] + 0.012, WR[0.58][1] + 0.012)
        ring = [cc + Vector((math.cos(2 * math.pi * q / 12) * ra, math.sin(2 * math.pi * q / 12) * rb, 0.585))
                for q in range(12)]
        pcs.append(Piece("wrap_ring_" + side, "L5_Ozdoby", "metal", "copper", side + "LowerArm",
                         rows=G.tube_rows(ring, 0.016, 4), closed=True, uvmode="norm", inside=cc + Z * 0.585,
                         share="wrap_ring"))
        o = Vector((sx, -0.35, 0)).normalized()
        pc = cc + Z * 0.32 + o * (0.245 if not v3() else 0.212)
        v, f = G.prism([(-0.07, -0.11), (0.07, -0.11), (0.075, 0.0), (0.07, 0.11), (-0.07, 0.11), (-0.075, 0.0)],
                       0.022, pc, G.mat_look(o), dome=0.008)
        pcs.append(Piece("wrap_plate_" + side, "L5_Ozdoby", "iron", "iron_rune", side + "LowerArm", verts=v, faces=f,
                         inside=pc))
        if v3():
            pcs += wrap_end(side, sx, cc, WR)
        # the arm ring above the elbow (over the sleeve)
        z = 0.94
        sc_ = sleeve_centre(sx, z)
        a = min(0.262, sleeve_xa(z)) + 0.024
        b = 0.262 * 0.97 + 0.024
        ring = [sc_ + Vector((math.cos(2 * math.pi * q / 14) * a, math.sin(2 * math.pi * q / 14) * b, 0))
                for q in range(14)]
        pcs.append(Piece("arm_ring_" + side, "L5_Ozdoby", "iron", "iron_twist", side + "UpperArm",
                         rows=G.tube_rows(ring, 0.022, 5), closed=True, uvmode="norm", inside=sc_,
                         share="arm_ring"))
    return pcs


def wrap_end(side, sx, cc, WR):
    """v3: the wrap's loose end: a flat leather strip ~0.2 long slipping out at the top on the back-outer side and
    hanging down off the wrap, a copper ring near its tip."""
    pcs = []
    t = math.radians(28.0 if sx > 0 else 152.0)  # outer side, a little to the back (+y)
    o = Vector((math.cos(t), math.sin(t), 0))
    a, b = WR[0.48]
    r0 = math.hypot(a * o.x, b * o.y) + 0.006
    root = cc + Z * 0.52 + o * r0
    side_v = Z.cross(o).normalized()
    pts = [root, root + o * 0.022 - Z * 0.07, root + o * 0.045 - Z * 0.14, root + o * 0.058 - Z * 0.21]
    wds = [0.034, 0.036, 0.033, 0.026]
    rows = []
    for q, w in zip(pts, wds):
        rows.append([q + side_v * (math.cos(2 * math.pi * i / 4) * w) + o * (math.sin(2 * math.pi * i / 4) * 0.007)
                     for i in range(4)])
    pcs.append(Piece("wrap_end_" + side, "L5_Ozdoby", "leather", "wrap_end", side + "LowerArm", rows=rows,
                     closed=True, uvmode="norm", caps=(None, pts[-1] - Z * 0.012), inside=pts[1], share="wrap_end"))
    rc = pts[2] - Z * 0.02
    d = (pts[3] - pts[2]).normalized()
    u = (side_v - d * side_v.dot(d)).normalized()
    v = d.cross(u).normalized()
    ring = [rc + u * (math.cos(2 * math.pi * q / 6) * 0.046) + v * (math.sin(2 * math.pi * q / 6) * 0.020)
            for q in range(6)]
    pcs.append(Piece("wrap_end_ring_" + side, "L5_Ozdoby", "metal", "copper", side + "LowerArm",
                     rows=G.tube_rows(ring, 0.010, 3), closed=True, uvmode="norm", inside=rc, share="wrap_end_ring"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 belt, cord, hatchet, knife


def belt_ring(lam_pcs, z, off, C=28):
    bvh = grid_bvh(lam_pcs)
    pts = []
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        rr = ray_hull(bvh, z, t) + off
        pts.append(Vector((rr * math.cos(math.radians(t)), rr * math.sin(math.radians(t)), z)))
    return pts


def belt(lam_pcs):
    pcs = []
    tw = lambda p: {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}  # noqa: E731
    zc, hh = 0.40, 0.085
    rows = []
    for dz, dr in ((-hh, 0.004), (-hh + 0.004, 0.018), (hh - 0.004, 0.018), (hh, 0.004)):
        rows.append(belt_ring(lam_pcs, zc + dz, dr))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", tw, rows=rows, closed=True, inside=Vector((0, 0, zc))))
    ring_mid = belt_ring(lam_pcs, zc, 0.018, 72)

    def at(t, out=0.0, dz=0.0):
        i = int(round(((t - 90.0) % 360.0) / 5.0)) % 72
        q = ring_mid[i]
        return q + outward(t) * out + Z * dz
    # the iron buckle: a heavy rectangular frame with a rune bar
    c = at(-90, 0.02)
    o = outward(-90)
    v, f = G.prism([(-0.13, -0.11), (0.13, -0.11), (0.15, -0.08), (0.15, 0.08), (0.13, 0.11), (-0.13, 0.11),
                    (-0.15, 0.08), (-0.15, -0.08)], 0.035, c, G.mat_look(o), dome=0.012)
    pcs.append(Piece("belt_buckle", "L4_Pas", "iron", "iron_rune", tw, verts=v, faces=f, inside=c))
    # runic plaques round the belt (not under the arms at the sides)
    for k, t in enumerate((-140, -40, 40, 80, 100, 140)):
        cc = at(t, 0.006)
        v, f = G.prism([(-0.05, -0.06), (0.05, -0.06), (0.05, 0.06), (-0.05, 0.06)], 0.018, cc, G.mat_look(outward(t)),
                       dome=0.005)
        pcs.append(Piece(f"plaque_{k}", "L4_Pas", "iron", "iron_rune", tw, verts=v, faces=f, inside=cc,
                         share="plaque"))
    # the braided cord over the belt (a little lower), tied at the front left; two braided ends with copper caps and
    # bone beads
    def cord_off(t):  # proud of the belt in front, tucked in at the sides and the back (the hands pass there)
        return lerp(-0.03, 0.022, ss(-0.35, -0.75, math.sin(math.radians(t))))
    path = [at(t, cord_off(t), -0.05) for t in (90.0 + 360.0 * i / 24 for i in range(24))]
    pcs.append(Piece("belt_cord", "L4_Pas", "leather", "cord", "LowerTorso",
                     rows=G.tube_rows(path, 0.02, 4), closed=True, uvmode="norm", inside=Vector((0, 0, zc - 0.05))))
    knot = at(-62, 0.05, -0.05)
    rowsk = G.lathe(knot, outward(-62), [(0.04, -0.03), (0.055, 0.0), (0.04, 0.03)], 6)
    pcs.append(Piece("cord_knot", "L4_Pas", "leather", "cord", "LowerTorso", rows=rowsk, closed=True, uvmode="norm",
                     caps=(knot - outward(-62) * 0.03, knot + outward(-62) * 0.035), inside=knot))
    for k, (dx, L) in enumerate(((0.035, 0.34), (-0.04, 0.27))):
        top = knot + Vector((dx, -0.02, -0.03))
        pts = [top, top + Vector((dx * 0.6, -0.02, -L * 0.5)), top + Vector((dx * 1.2, -0.035, -L))]
        wl = lambda q: w_skirt(q, 0.42, 0.6, 0.30)  # noqa: E731
        pcs.append(Piece(f"cord_end_{k}", "L4_Pas", "leather", "cord", wl,
                         rows=G.tube_rows(pts, 0.016, 4, closed_path=False), closed=True, uvmode="norm",
                         caps=(pts[0], None), inside=pts[1], share="cord_end"))
        bc = pts[1]
        rowsb = G.lathe(bc, Z, [(0.022, -0.03), (0.032, 0.0), (0.022, 0.03)], 6)
        pcs.append(Piece(f"cord_bead_{k}", "L4_Pas", "bone", "bone", wl, rows=rowsb, closed=True, uvmode="norm",
                         caps=(bc - Z * 0.03, bc + Z * 0.03), share="cord_bead", inside=bc))
        tc = pts[2]
        rowsc = G.lathe(tc - Z * 0.02, Z, [(0.012, -0.05), (0.024, -0.035), (0.024, 0.02), (0.018, 0.035)], 6)
        pcs.append(Piece(f"cord_cap_{k}", "L4_Pas", "metal", "copper", wl, rows=rowsc, closed=True, uvmode="norm",
                         caps=(tc - Z * 0.075, tc + Z * 0.02), share="cord_cap", inside=tc - Z * 0.02))
    return pcs, at


def hatchet(at, front_bvh):
    """A hatchet tucked in the belt at the front right: an ash haft from below the belt up past it, a leather grip,
    a copper ferrule, an iron bearded head with runes (the blade towards the middle)."""
    pcs = []
    wt = {"UpperTorso": 0.3, "LowerTorso": 0.7}
    bot = Vector((-0.56, 0.0, 0.12))
    top = Vector((-0.40, 0.0, 0.98))

    def front_y(x, z, margin):
        h = front_bvh.ray_cast(Vector((x, -3.0, z)), Vector((0, 1, 0)), 4.0)
        return (h[0].y if h[0] is not None else -0.55) - margin
    pts = []
    for k in range(7):
        t = k / 6
        q = bot.lerp(top, t)
        q.y = front_y(q.x, q.z, 0.055)
        pts.append(q)
    for k in range(1, 7):  # a straight haft: the y of the deepest point along it (no bend over the belt)
        pass
    ymin = min(q.y for q in pts)
    pts = [Vector((q.x, ymin + (q.y - ymin) * 0.25, q.z)) for q in pts]
    rad = lambda f: 0.030 * (1.0 + 0.15 * (1 - f))  # noqa: E731
    pcs.append(Piece("axe_haft", "L4_Pas", "wood", "wood", w_fixed(wt), rows=G.tube_rows(pts, rad, 6, closed_path=False),
                     closed=True, uvmode="norm", caps=(pts[0] - (pts[1] - pts[0]).normalized() * 0.02,
                                                       pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.02),
                     inside=pts[3]))
    axis = (pts[-1] - pts[0]).normalized()
    g0 = pts[0] + axis * 0.03
    grip = [g0 + axis * (0.06 * k) for k in range(5)]
    pcs.append(Piece("axe_grip", "L4_Pas", "leather", "grip", w_fixed(wt),
                     rows=G.tube_rows(grip, 0.037, 6, closed_path=False), closed=True, uvmode="norm",
                     inside=grip[2]))
    fc = pts[0] + axis * 0.30
    rowsf = G.lathe(fc, axis, [(0.036, -0.025), (0.040, -0.015), (0.040, 0.015), (0.036, 0.025)], 6)
    pcs.append(Piece("axe_ferrule", "L4_Pas", "metal", "copper", w_fixed(wt), rows=rowsf, closed=True, uvmode="norm",
                     inside=fc))
    # the head: a bearded axe outline in the plane of the haft and the body's x (blade towards +x)
    hc = pts[-1] - axis * 0.10
    side = Vector((1, 0, 0))
    side = (side - axis * side.dot(axis)).normalized()
    up = axis
    outline = [(-0.035, 0.07), (0.05, 0.065), (0.15, 0.10), (0.22, 0.12), (0.235, 0.05), (0.225, -0.06),
               (0.20, -0.16), (0.16, -0.22), (0.12, -0.12), (0.06, -0.06), (-0.035, -0.05)]
    outline = [(x * 1.3, z * 1.3) for x, z in outline]
    nrm = side.cross(up).normalized()
    if nrm.y > 0:
        nrm = -nrm
    rot = Matrix((side, -nrm, up)).transposed()
    v, f = G.prism(outline, 0.045, hc, rot)
    pcs.append(Piece("axe_head", "L4_Pas", "iron", "iron_rune", w_fixed(wt), verts=v, faces=f, inside=hc + side * 0.05))
    # a leather loop round the haft at the belt
    lc = pts[0].lerp(pts[-1], (at(-118).z - pts[0].z) / max(1e-3, pts[-1].z - pts[0].z))
    loop = [lc + G.frame(axis)[0] * (math.cos(2 * math.pi * q / 8) * 0.05) +
            G.frame(axis)[1] * (math.sin(2 * math.pi * q / 8) * 0.05) for q in range(8)]
    pcs.append(Piece("axe_loop", "L4_Pas", "leather", "strap", w_fixed(wt), rows=G.tube_rows(loop, 0.016, 4),
                     closed=True, uvmode="norm", inside=lc))
    return pcs


def knife(at, front_bvh):
    """A knife in a leather sheath hanging from the belt at the front left (tooled sheath, copper throat and chape,
    a bone handle with an iron pommel)."""
    pcs = []
    wt = {"LowerTorso": 1.0}
    top = at(-50, 0.03, -0.02)
    d = Vector((0.30, -0.04, -1.0)).normalized()
    L = 0.42
    c = top + d * (L / 2)
    side = d.cross(outward(-50)).normalized()
    nrm = outward(-50)
    rot = Matrix((side, -nrm, d * -1)).transposed()
    outline = [(-0.05, -0.21), (0.05, -0.21), (0.055, 0.12), (0.03, 0.19), (0.0, 0.215), (-0.03, 0.19),
               (-0.055, 0.12)]
    outline = [(x, -z) for x, z in outline]
    outline = outline[::-1]
    v, f = G.prism(outline, 0.045, c + nrm * 0.03, rot)
    pcs.append(Piece("knife_sheath", "L4_Pas", "leather", "sheath", w_fixed(wt), verts=v, faces=f,
                     inside=c + nrm * 0.03))
    for k, (zz, h) in enumerate(((-0.17, 0.05), (0.17, 0.06))):
        cc = c + nrm * 0.03 + d * zz
        rows = G.lathe(cc - d * (h / 2), d, [(0.062, 0.0), (0.066, h * 0.5), (0.060, h)], 6, squash=0.55)
        pcs.append(Piece(f"knife_fit_{k}", "L4_Pas", "metal", "copper", w_fixed(wt), rows=rows, closed=True,
                         uvmode="norm", inside=cc, share="knife_fit"))
    hb = c + nrm * 0.03 - d * (L / 2)
    rows = G.lathe(hb, -d, [(0.03, 0.0), (0.034, 0.05), (0.032, 0.12), (0.03, 0.15)], 6)
    pcs.append(Piece("knife_handle", "L4_Pas", "bone", "bone", w_fixed(wt), rows=rows, closed=True, uvmode="norm",
                     inside=hb - d * 0.07))
    pc = hb - d * 0.17
    rows = G.lathe(pc - d * 0.0, -d, [(0.03, -0.02), (0.045, 0.0), (0.04, 0.03), (0.01, 0.045)], 6)
    pcs.append(Piece("knife_pommel", "L4_Pas", "iron", "iron", w_fixed(wt), rows=rows, closed=True, uvmode="norm",
                     caps=(pc - d * 0.0, pc - d * 0.05), inside=pc - d * 0.02))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L6 shoes, fur leg wraps, garters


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
        # the fur leg wrap (onuce) from the ankle to mid-shin: lumpy rings, fur hanging down
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        r = random.Random(61 if sx > 0 else 67)
        prof = [(g + 0.24, 0.272, 0.282), (a.z + 0.10, 0.300, 0.306), (a.z + 0.24, 0.330, 0.336),
                (-1.62, 0.342, 0.348), (-1.48, 0.348, 0.352), (-1.36, 0.350, 0.354)]
        rows = []
        for z, hx, hy in prof:
            row = G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 14)
            for i, q in enumerate(row):
                dd = Vector((q.x - sc.x, q.y - sc.y, 0))
                row[i] = q + dd.normalized() * r.uniform(-0.006, 0.02) + Z * r.uniform(-0.01, 0.01)
            rows.append(row)
        pcs.append(Piece("fur_shaft_" + side, "L6_Buty", "fur", "fur_shaft", w_foot(side), rows=rows, closed=True,
                         inside=Vector((sc.x, sc.y, -1.6))))
        # the ragged fur cuff on top
        path = [Vector((sc.x + math.cos(2 * math.pi * k / 12) * 0.364, sc.y + math.sin(2 * math.pi * k / 12) * 0.368,
                        -1.33 + 0.02 * math.sin(3 * k))) for k in range(12)]
        rows = fur_tube(path, lambda f: (0.07, 0.062), 7, True, 51 if sx > 0 else 53, lump=0.22)
        pcs.append(Piece("fur_cuff_" + side, "L6_Buty", "fur", "fur_roll", side + "LowerLeg", rows=rows, closed=True,
                         uvmode="norm", inside=Vector((sc.x, sc.y, -1.33))))
        # crossed leather garters: two helices round the fur wrap, crossing at the front
        for k, ph in enumerate((0.0, math.pi)):
            pts = []
            for q in range(19):
                t = q / 18
                z = lerp(a.z + 0.06, -1.42, t)
                ang = ph + (1 if k == 0 else -1) * 2.0 * math.pi * 1.25 * t - math.pi / 2
                rr = interp(z, [g + 0.24, a.z + 0.10, a.z + 0.24, -1.62, -1.42], [0.29, 0.318, 0.35, 0.362, 0.366])
                pts.append(Vector((sc.x + math.cos(ang) * rr, sc.y + math.sin(ang) * rr, z)))
            pcs.append(Piece(f"garter_{side}_{k}", "L6_Buty", "leather", "strap", w_foot(side),
                             rows=G.tube_rows(pts, 0.018, 3, closed_path=False), closed=True, uvmode="norm",
                             inside=Vector((sc.x, sc.y, -1.7)), share="garter"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(variant, body):
    K.CFG["glow"] = []
    TIERS.clear()
    hb = head_bvh(body)
    pcs = tunic()
    al = {p.name: p for p in pcs}
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        p = al["sleeve_" + sd]
        fr = K.pose_frames(body, ("UpperTorso", sd + "UpperArm"))
        print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    p = al["tunic_torso"]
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
            lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y + 0.01, 0)).normalized(), reach=0.06, tol=0.01))
    fr_legs = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"))
    p = al["tunic_skirt"]
    print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr_legs, p.weights,
                                                       lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.12,
                                                       tol=0.01))
    lam = lamellar()
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    print("  lam_torso: points moved", K.push_out_body(lam[0].rows, fr, lam[0].weights,
                                                         lambda q: Vector((-math.copysign(1, q.x), 0, 0)),
                                                         reach=0.16, tol=0.01))
    bl, at = belt(lam)
    bring = bl[0].rows[1]
    ba = max(abs(q.x) for q in bring)
    bb = max(abs(q.y) for q in bring)
    tas = tassets((ba, bb))
    for p in tas:
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr_legs, p.weights,
                                                           lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.14,
                                                           tol=0.01))
    pcs += lam + tas + bl
    front = grid_bvh(lam + tas + [bl[0]])
    pcs += hatchet(at, front)
    pcs += knife(at, front)
    bt = boots()
    for p in bt:
        if p.name.startswith("fur_shaft_"):
            sd = p.name.split("_")[-1]
            sx = 1.0 if sd == "Left" else -1.0
            fr = K.pose_frames(body, (sd + "LowerLeg", sd + "Foot"))
            print(f"  {p.name}: points moved", K.push_out_body(
                p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y - 0.025, 0.3)).normalized(),
                reach=0.1, tol=0.006))
    pcs += bt
    wr = wraps()
    for p in wr:
        if p.name.startswith("arm_ring_"):
            sd = p.name.split("_")[-1]
            sx = 1.0 if sd == "Left" else -1.0
            fr = K.pose_frames(body, ("UpperTorso", "LowerTorso", sd + "UpperArm"))
            print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, w_fixed({sd + "UpperArm": 1.0}),
                                                               Vector((sx, 0, 0)), reach=0.08, tol=0.006))
    pcs += wr
    sleeves = [p for p in pcs if p.name.startswith("sleeve_")]
    trunk = lam + tas + [bl[0]]
    if v3():  # v3: the flared skirt hem is under the cloak too
        trunk = trunk + [al["tunic_skirt"]]
    outer, orows, owt = cloak(trunk + sleeves, trunk)
    # the cloak's lining lies 0.032 inside it: test the lining's points (shifted in) and move the pair out
    odir = lambda q: Vector((q.x, q.y - 0.03, 0)).normalized()  # noqa: E731
    inner = [[q - odir(q) * 0.036 for q in row] for row in outer[0].rows]
    print("  cloak: points moved", K.push_out_body(inner, fr_legs, outer[0].weights, odir, z_max=-0.2, reach=0.12,
                                                   tol=0.004))
    for j, row in enumerate(inner):
        for i, q in enumerate(row):
            outer[0].rows[j][i] = q + odir(q) * 0.036
    outer[0].measure()
    pcs += outer
    cl_bvh = grid_bvh(outer + sleeves)
    man, mwt, mrows = mantle(cl_bvh)
    pcs += man
    pcs += mantle_locks(mrows, mwt)
    if v5() and not v6():  # v6: the flat strands removed (their triangles went to the mantle's shoulder rows)
        pcs += arm_strands(mrows, mwt, cl_bvh)
    pcs += fur_collar(hb, grid_bvh(man), body=body)
    pcs += necklace(grid_bvh(lam))
    j = min(range(len(mrows)), key=lambda jj: abs(mrows[jj][0].z - 1.50))
    lft, rgt = mrows[j][0], mrows[j][-1]
    nl = (Vector((lft.x, lft.y, 0)).normalized() * 0.4 + Vector((0, -1, 0))).normalized()
    nr = (Vector((rgt.x, rgt.y, 0)).normalized() * 0.4 + Vector((0, -1, 0))).normalized()
    pcs += skull_clasp(lft + nl * 0.03, rgt + nr * 0.03, nl, nr)
    return pcs


TITLES = {
    "v1a": "Najemnik Polnocy v1a - futrzana narzutka z kolnierzem, plaszcz welniany z rdzawa krajka, lamelka skorzana, "
           "czaszka wilka",
    "v1b": "Najemnik Polnocy v1b - caly plaszcz z wilczej skory, lamelka z zelaznych plytek, czaszka wilka",
    "v2": "Najemnik Polnocy v2 - v1a + futro z dlugich pasm (jasniejsze konce), postawiona kryza za glowa, czaszka "
          "wilka z oczodolami, wilczy znak na plecach plaszcza",
    "v3": "Najemnik Polnocy v3 - futro z duzych kep (cieple, jasne konce), leb wilczej skory z uszami za glowa, "
          "duzy rdzawy znak wilka, kaftan w ksztalcie A, 5 fald i bloto na plaszczu, skosne owijacze z koncem",
    "v4": "Najemnik Polnocy v4 - wiekszy leb wilka z kostnym pyskiem i wysokimi uszami, krotsze futro na plecach "
          "(7 kep), wyzszy znak wilka, jasniejsze gladkie futro, runy, ciemniejsza rdza ze szwami, lupkowe spodnie, "
          "wieksza czaszka na tarczy z miedzianym rantem",
    "v5": "Najemnik Polnocy v5 - postrzepiony brzeg narzutki (6 kosmykow) i 3 pasma na ramionach, wciecia po "
          "bokach, wilczy pysk wymodelowany (szary -> kremowy), uszy nizej i do tylu, znak wtopiony w jasniejszy "
          "plaszcz, ciemne plakietki z runami",
    "v6": "Najemnik Polnocy v6 - jasny leb wilka (kremowo-szary pysk i czolo, ciemne oczodoly), 6 kosmykow roznej "
          "dlugosci z kepa i luka, gladsze barki bez pasm, futro od karku z siwizna na grzbiecie, rdzawa tarcza z "
          "miedzianym obrysem",
}

LAYER_NAMES = {"L1_Spodnia": "tunika (rdzawa welna) z krajka, rekawy, spodnie (welna)",
               "L2_Lamelka": "lamelka: 6 rzedow plytek wiazanych sznurem + 4 nabiodrki lamelkowe (para z przodu, para z tylu)",
               "L3_Plaszcz": "plaszcz (welna z krajka / wilcza skora) + futrzana narzutka i kolnierz; v3: leb wilczej "
                             "skory z uszami na kolnierzu z tylu; v5: postrzepiony brzeg narzutki, 3 pasma futra na "
                             "ramionach, wymodelowany pysk; v6: jasny leb, kosmyki z kepa i luka, bez pasm, 2 rzedy wiecej na barkach",
               "L4_Pas": "pas (skora) z zelazna klamra i runicznymi okuciami, pleciony rzemien, toporek, noz w pochwie",
               "L5_Ozdoby": "zapinka - czaszka wilka (kosc) na zelaznej tarczy, naszyjnik z klow, owijacze przedramion "
                            "(v3: skosne pasy, luzny koniec z miedzianym pierscieniem), zelazne naramienniki skrecane",
               "L6_Buty": "buty (skora), futrzane onuce, krzyzowane rzemienie"}

def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    if v4():
        apply_v4_palette()
    if v5():
        apply_v5_palette()
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    sty = styles(variant)
    K.CFG.update({"bg": RUST_D, "shadow_prefixes": ("chain_", "clasp_", "skull", "fang", "neck_", "axe", "knife", "cord"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Lamelka", "L3_Plaszcz"),
                                    "title_roblox": f"Najemnik Polnocy {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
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
    atlas_img = K.to_image(f"np_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"np_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"np_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"np_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    os.makedirs(out, exist_ok=True)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm_img = bpy.data.images.load(npath)
    nrm_img.colorspace_settings.name = "Non-Color"
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for lname in sorted(layers):
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        if v5() and "sharp_edge" in ob.data.attributes:  # v5: the fur pieces smooth-shaded (no facets)
            fur_v = np.zeros(len(ob.data.vertices), bool)
            slot_of = {p.name: p.slot for p in layers[lname]}
            for rr in ob["piece_ranges"].split(";"):
                nm, a0, a1 = rr.rsplit(",", 2)
                if slot_of.get(nm) == "fur":
                    fur_v[int(a0):int(a1)] = True
            ev = np.zeros(len(ob.data.edges) * 2, np.int32)
            ob.data.edges.foreach_get("vertices", ev)
            ev = ev.reshape(-1, 2)
            att = ob.data.attributes["sharp_edge"]
            sh = np.zeros(len(ob.data.edges), bool)
            att.data.foreach_get("value", sh)
            sh &= ~(fur_v[ev[:, 0]] & fur_v[ev[:, 1]])
            att.data.foreach_set("value", sh)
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
        if (p.slot in ("linen", "silk", "fur", "velvet") or (v4() and p.style in ("bone", "fang"))) \
                and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            soft[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4] = True
    shade = np.where(soft, 0.72 + 0.28 * np.clip(K.blur(aoa, 2.0), 0, 1) ** 0.8, shade)
    if True:  # the silk linings: light AO only (a full AO inside the skirts reads as a grey hole)
        ab = np.clip(K.blur(aoa, 3.0), 0, 1)
        for p in pcs:
            if p.double and p.double.get("style") in ("lining_cloak", "mantle_in") and p.rect_in is not None:
                x, y, w, h = [int(v) for v in p.rect_in]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.84 + 0.16 * ab[sl]
    if v4():  # v4: the solid pieces (box-projected UVs: the faces overlap in the atlas, their AO mixed into pale
        # blotches like hand prints on the iron plates) and the bone get an even light shade instead of the bake
        for p in pcs:
            if p.rect is None:
                continue
            if p.kind != "grid" or p.style in ("bone", "fang"):
                x, y, w, h = [int(v) for v in p.rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.92 if p.kind != "grid" else 0.86 + 0.14 * np.clip(K.blur(aoa, 3.0)[sl], 0, 1)
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    cloak_mean = None
    for p in pcs:  # v5: the cloak's mean colour in the final atlas (the critic: it read near black)
        if p.name == "cloak" and p.rect is not None:
            x, y, w, h = [int(v) for v in p.rect]
            m = final[y + int(h * 0.80):y + int(h * 0.90), x + int(w * 0.3):x + int(w * 0.7)].reshape(-1, 3).mean(axis=0)
            cloak_mean = "#%02X%02X%02X" % tuple(int(round(c * 255)) for c in np.clip(m, 0, 1))
            print(f"[{variant}] cloak mean colour {cloak_mean}")
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"np_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    # GLB without the template head (the repo is public: no Roblox template meshes in it)
    glb = os.path.join(out, f"{variant}_najemnik_polnocy.glb")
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
              "widths": K.silhouette_widths(objs), "widths_trunk": trunk_widths(objs), "cloak_mean": cloak_mean}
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
    if os.environ.get("NP_RECTS"):  # debugging: where each piece sits in the atlas
        with open(os.path.join(out, f"{variant}_rects.json"), "w") as fh:
            json.dump({p.name: p.rect for p in pcs}, fh)
    if render and os.environ.get("NP_QUICK"):  # quick look while iterating: the close-ups and the player camera
        K.setup_scene((340, 500), 28)
        K.crystal_light()
        K.set_pose(body, "rest")
        result["close"] = K.closeup_render(out, f"{variant}_zblizenie.png")
        result["close_back"] = K.closeup_render(out, f"{variant}_zblizenie_tyl.png", yaw=180.0 + 30.0)
        result["close_top"] = closeup_above(out, f"{variant}_zblizenie_gora.png")
        result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                           "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        return result
    if render:
        result["sheet"] = K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        if os.environ.get("NP_SHEET_ONLY"):  # quick look while iterating
            return result
        result["close"] = K.closeup_render(out, f"{variant}_zblizenie.png")
        if v3():
            result["close_back"] = K.closeup_render(out, f"{variant}_zblizenie_tyl.png", yaw=180.0 + 30.0)
            result["close_top"] = closeup_above(out, f"{variant}_zblizenie_gora.png")
        result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                           "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        result["player_front"] = K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                 "kamera gracza: z przodu, 35 st., 35 studow, chod")
        result["roblox"] = K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def closeup_above(out, name, yaw=200.0, pitch=35.0, dist=7.5):
    """v3: a close-up from the player camera's direction (behind, 35 degrees above): the back's signature
    (the pelt's head and ears, the emblem, the cloak's folds and mud) seen the way the player sees it, larger."""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 900, 1000
    sc.cycles.samples = 32
    cam = sc.camera
    cam.data.type = "PERSP"
    cam.data.lens = 50
    tgt = Vector((0, 0.2, 0.75))
    y, p_ = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(y) * math.cos(p_), -math.cos(y) * math.cos(p_), math.sin(p_)))
    cam.location = tgt + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(out, name)
    K.render_to(path + ".tmp.png").save(path)
    return path


def clip_groups(report):
    """v4: the clipping count split per pose into groups: the sleeve into the torso (the critic's v3 finding), the
    sleeve into its own arm, the garment torsos into the arms (armpit, under the sleeve), legs, the rest."""
    def group(piece, part):
        if piece.startswith("sleeve"):
            return "rekaw>tulow" if part in ("UpperTorso", "LowerTorso") else "rekaw>reka"
        if piece in ("tunic_torso", "lam_torso"):
            return "tulow_stroju>ramie" if "Arm" in part else "tulow_stroju>tulow"
        if "Leg" in part or "Foot" in part or piece.startswith(("trousers", "tunic_skirt", "tasset", "cloak", "boot", "fur_", "garter")):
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
    bands = {"barki": (1.30, 1.75), "talia": (0.40, 0.60), "dol": (-2.2, -1.6), "dol_nabiodrkow": (-0.62, -0.30)}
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
        "rzecz": "postac.najemnik_polnocy", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000,
        "warstwy": LAYER_NAMES,
        "materialy": {"futro wilcze (narzutka, kolnierz, onuce)": (
                      ([FUR4_ROOT] + [m[0] for m in FUR4_MIDS] + [FUR4_TIP]) if v4() else
                      ([FUR3_ROOT] + [m[0] for m in FUR3_MIDS] + [FUR3_TIP]))
                      if v3() else [FUR_UNDER] + [f[1] for f in FUR_FAMS],
                      "welna (tunika rdzawa, plaszcz, spodnie)": [RUST, WOOL, TROUSERS],
                      "skora (lamelka, pasy, owijacze, buty, pochwa)": [LAM, LEATHER, LEATHER_M],
                      "zelazo (klamra, okucia runiczne, tarcza zapinki, glowica toporka)": IRON,
                      "kosc (czaszka wilka, kly, paciorki, rekojesc noza)": BONE,
                      "drewno (stylisko)": WOOD, "miedz (cieply akcent: paciorki, okucia, pierscienie)": COPPER},
        "akcesoria": {"zapinka - czaszka wilka na zelaznej tarczy z runami": 1, "kolka i lancuszki zapinki": 2,
                      "naszyjnik z klow (kly)": count(("fang_",)), "miedziane paciorki naszyjnika": count(("bead_",)),
                      "toporek (stylisko, owijka, okucie, glowica, petla)": 1, "noz w pochwie z okuciami": 1,
                      "klamra pasa z runami": 1, "okucia runiczne pasa": count(("plaque_",)),
                      "pleciony rzemien z wezlem i 2 koncami (paciorki, skuwki)": 1,
                      "owijacze przedramion z runicznymi plytkami i miedzianym pierscieniem": 2,
                      "skrecane zelazne naramienniki": 2, "kosmyki futra (narzutka + kolnierz)":
                          count(("mantle_lock", "collar_tuft")),
                      "krzyzowane rzemienie onuc": count(("garter_",)),
                      "leb wilczej skory na kolnierzu z uszami (v3)": count(("pelt_head",)),
                      "uszy wilka (v3)": count(("pelt_ear",)),
                      "miedziany rant tarczy zapinki (v4)": count(("clasp_rim",)),
                      "kepy futra na dolnej krawedzi narzutki z tylu (v4; v5: brak)": count(("back_clump",)),
                      "pasma futra z barkow na ramiona (v5; v6: usuniete)": count(("arm_strand",)),
                      "kosmyki wyciete w brzegu narzutki z tylu (v5; v6: 6 kosmykow 0.08-0.30, kepa z dwoch, luka, w siatce narzutki)": 6 if v5() else 0,
                      "nabiodrki lamelkowe": count(("tasset_",)),
                      "luzne konce owijaczy z miedzianym pierscieniem (v3)": count(("wrap_end_ring",))},
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak (Roblox: tylko kolor, normal, MR)",
                     "wykorzystanie_atlasu": r.get("atlas_use")},
        "plaszcz_sredni_kolor_atlas": r.get("cloak_mean"),
        "szerokosci_studs": r["widths"],
        "szerokosci_bez_rak_studs": r.get("widths_trunk"),
        "szerokosci_uwaga": "bez rak: talia z 0.40-0.60 (pas), dol_nabiodrkow z -0.62..-0.30 (dol nabiodrkow i "
                            "tuniki, ksztalt A), dol z -2.2..-1.6 (onuce, nie kaftan)",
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
    ap.add_argument("--variant", default="v6")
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
