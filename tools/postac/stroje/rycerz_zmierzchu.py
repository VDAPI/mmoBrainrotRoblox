"""Outfit "Rycerz Zmierzchu" (postac.rycerz_zmierzchu): the Warrior's dusk-knight armour on body B v3
(tools/postac/cialo_b.py: chest 1.65, shoulders 1.69, arm axis x 0.955, ankle -1.95, soles at -2.223).

Brief (Producent, R03): the signature from the player's camera (behind, above) is a half-cape on one shoulder and a
tabard with the order's lantern (direction C: dusk and lanterns). Small things: engraved gold filigree on the plates,
a mail skirt (painted rings + normal), the order's medal, plate pauldron / breastplate, a belt with a buckle, plate
vambraces and gauntlets, greaves. Dusk palette: navy / steel + gold + one warm accent (the lantern flame #FFB35C; in
the game a Neon part + PointLight, see WPISY.md: layered clothing has no emission). It must differ clearly from the
Gate Warden (red, quilting, fur): steel, navy, gold, knighthood.

Layers (separate objects, each a future layered accessory or rigid part, one 1024 atlas + normal + MR):
  L1_Kolczuga   chainmail: sleeves with a rounded shoulder, the mail skirt (kolczy fartuch) to mid-thigh with a
                brass ring hem, mail chausses on the legs
  L2_Tabard     the navy wool tabard: front and back panels (sleeveless, armholes, split at the sides below the hip),
                gold filigree lamowka, the lantern emblem on the chest (v1a); v1b: only the skirt panels under the belt
  L3_Plyty      steel plates with gold rims and engraved filigree: gorget (three lames), the right pauldron (a domed
                cop and three lames), couters, vambraces, mitten gauntlets, poleyns, greaves; v1b also the
                breastplate (a gold lantern on the chest) and a small left pauldron under the cape
  L4_Pas        a sword belt with a gold buckle and studs, the hanging strap end with a gold chape, the order's small
                lantern on a chain at the right back hip (warm glass)
  L5_Peleryna   the half-cape over the left shoulder: navy velvet, steel-blue lining, gold filigree border, a big
                lantern embroidered on the back; skinned to a chain of three bones (Cape1..Cape3) that bend in walk and
                run; a lantern brooch on the left collarbone and a chain across the chest to the right
  L5_Ozdoby     the order's medal (a gold lantern on a navy enamel disc) hanging from the cape chain
  L6_Buty       steel sabatons over the boots (lames, gold rivets)

Versions: v1a = "tabard": the long tabard is the main mass, a short half-cape to the hips, one big pauldron.
v1b = "plate": a visible steel breastplate, the tabard only from the belt down, a longer cape, two pauldrons.
v2 = v1a chosen by the rubric (the brief's signature is the tabard with the lantern; v1b's front was a grey
steel field, close to "one colour") + from v1b the longer cape (to mid-thigh) with a big lantern on its back, a gold
fringe along the cape's hem, deeper cape folds and a wider hem, the mail skirt to just above the knee showing in the
tabard's wider side splits, a 1.25x lantern at the hip, mitten gauntlets that take the thumb in (v1's thumb guard
clipped the hand), silver tips on the gauntlets; 0 clipping vertices in rest, walk and run. The v1a / v1b renders in
art/zespol/postac/rycerz_zmierzchu/ were made before these fixes (the script now applies some of them to v1a/v1b too:
the gauntlet, the pauldron's inner edge, the armholes).
v4 = v3 + the second critic (from the camera a navy rectangle): the navy back panel replaced by a steel
backplate (gold rim, painted fauld lames, worn edges), so the back reads light steel beside the dark cape; the cape's
lining light steel-blue (#4A6A7A) turned back 0.26 studs with a 2x gold cord, a 2x gold hem band; the cape to
mid-calf on its inner edge (hem -1.40 -> -0.72 across, a fourth bone Cape4), flaring 0.32 past the body; the back
emblem's field a painted warm glow (#FFB35C core) with a dark lantern silhouette, mapped into the tile along a
vertical line on the body (upright on the back) and the cape's atlas rows level (grid_v vrow); the hip lantern 1.5x
across (glass 1.3x taller); the tabard hem 1.16 -> 1.51 studs, dagged into points (the trim follows them); the
gauntlet cuffs ~17% narrower; worn plate edges (AO band, scratches, rim chips), patchy chainmail, darker hems; the
chausses cut under the greaves.
v5 (default) = v4 + the third critic (the round warm back emblem read as the Dawn Priest's halo, the hip lantern a few pixels
from the camera, a boxy mass): the lantern ~1.6x (glass r 0.30, h 0.56, depth squashed to 0.72) hung on a chain from
the cape's inner edge at the shoulder blade, rigid on Cape1, glass #FFD08A with a bright core; the back emblem a tall
gold lancet signet with the lantern (no disc, no rays, ~60%+ less warm area); the cape lining #3A5868 with the fold
shading carried into it; the free shoulder's cop as three overlapping plates with rolled edges, 0.15 taller; greaves,
vambraces and gauntlets ~10% narrower at the bottom; uneven tabard teeth (+-30%); the tabard front and the backplate
convex with a waist break; painted AO on the chainmail (sides, under the arms), grime and rubbed spots.
v3 = v2 + the critic's notes: the half-cape two tones darker and violet-navy (#15182E) with the lining turned back
along both open edges (#2F4652, 0.17 studs) and a 2x gold cord, the back lantern 1.5x; the tabard cinched at the
waist (panel 1.358 -> 1.178 studs at z 0.62, a mail hauberk body shows at the sides) and its front skirt split into
two wedge flaps with rounded corners (the slit shows the mail skirt); a small left pauldron (cop + 2 lames) under the
cape; plates 0.2 rougher with ~1 tone darker recesses, filigree as continuous running vines (no scattered dots), the
greaves with half the raised work; the hip lantern 1.3x further out on the free right hip, glass #FFC77A; the baked
AO flattened per tile row on the mail, tabard, cape and plates (no round / triangular blots).

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/rycerz_zmierzchu.py --templates DIR --out DIR
     [--variant v1a|v1b|v2|v3|v4|v5] [--no-render] [--fast]
     (prints triangles per layer and the clipping check in rest, walk and run)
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
import lclib  # noqa: E402,F401
import rycerz_zmierzchu_geo as G  # noqa: E402
import rycerz_zmierzchu_paint as P  # noqa: E402
import rycerz_zmierzchu_kit as K  # noqa: E402
from rycerz_zmierzchu_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402,F401
from rycerz_zmierzchu_kit import (w_trunk, w_arm, w_leg, w_foot, w_fixed, head_bvh,  # noqa: E402,F401
                                   fold_rows, grid_bvh, hull_radius)

ATLAS = K.ATLAS
VARIANT = "v1a"
for _s, _p in (("steel", (0.36, 0.95, 0.0, 0.0)), ("mail", (0.52, 0.85, 0.0, 0.0)), ("wool", (0.9, 0.0, 0.35, 0.0)),
               ("glass", (0.15, 0.0, 0.0, 0.0)), ("enamel", (0.55, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
K.SLOT_PROPS["metal"] = (0.30, 0.95, 0.0, 0.0)  # gold
K.SLOT_PROPS["velvet"] = (0.85, 0.0, 0.7, 0.0)

# palette: navy and steel, gold, one warm accent (the lantern's flame)
NAVY = "#1E2A44"  # tabard wool, cape velvet
NAVY_L = "#2A3A5C"
NAVY_D = "#141C30"
DUSK = "#2F4652"  # cape lining, enamel
STEEL = "#8C9298"
STEEL_D = "#5E656D"
MAIL = "#98A0A8"
GOLD = "#C9A24E"  # filigree, rims
GOLD_L = "#E8C978"
GOLD_D = "#7A5C2C"
BRASS = "#B08A4A"
FLAME = "#FFB35C"
GLASS_V3 = "#FFC77A"  # v3: the hip lantern's glass, lighter
CAPE_V3 = "#15182E"  # v3: the half-cape two tones darker than the tabard and a touch violet (reads apart from it)
CAPE_V3_D = "#0D0F20"
LINING_V4 = "#4A6A7A"  # v4: the cape's lining, light steel-blue (reads against the dark velvet from the camera)
LEATHER = "#4A3326"
LEATHER_D = "#2E2019"


def vb():
    return VARIANT == "v1b"


def v2():
    return VARIANT in ("v2", "v3", "v4", "v5")


def v3():
    return VARIANT in ("v3", "v4", "v5")


def v4():
    return VARIANT in ("v4", "v5")


def v5():
    return VARIANT == "v5"


# ---------------------------------------------------------------------------------------------------------------
# weights


def w_skirt(p, band=0.42, lower=0.7, soft=0.3):
    """Skirts and tabard panels (Kapłan Świtu v4): the thigh's pull on the front and side panels 30% lower (the rest
    goes to the LowerTorso; the back keeps it), a wide left/right blend (no wedge at the run's +-46 deg thigh)."""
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


def w_torso(p):
    return {"UpperTorso": ss(0.32, 0.64, p.z), "LowerTorso": 1 - ss(0.32, 0.64, p.z)}


def w_knee(side):
    return lambda p: {side + "UpperLeg": 0.5, side + "LowerLeg": 0.5}


def w_elbow(side):
    return lambda p: {side + "UpperArm": 0.5, side + "LowerArm": 0.5}


def outward(t_deg):
    return Vector((math.cos(math.radians(t_deg)), math.sin(math.radians(t_deg)), 0))


# ---------------------------------------------------------------------------------------------------------------
# painter layers (the cloth ones from Kapłan Świtu v4)


def lay_band(*a, **kw):
    return lambda cv: P.band(cv, *a, **kw)


def lay_wool_folds(period=0.36, amount=0.07):
    def f(cv):
        warp = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.5), cv.rng) * 0.6
        ph = 2 * math.pi * cv.su / period + warp * 2.5
        fold = np.sin(ph) * 0.65 + np.sin(ph * 0.47 + 1.3) * 0.35
        env = 0.5 + 0.5 * P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.9), cv.rng)
        cv.mul(1 + amount * env * np.where(fold < 0, fold * 1.3, fold * 0.6))
    return f


def lay_wear(amount=0.10, hem=0.25, tint="#5E5648"):
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.05), cv.rng)
        dust = np.clip(1 - cv.sv / hem, 0, 1) ** 2.0 * (0.7 + 0.3 * n) * 0.3
        t = P.hexf(tint)
        cv.img = cv.img * (1 - amount * dust[..., None]) + t[None, None, :] * (amount * 0.6 * dust[..., None])
    return f


def lay_sewn_seams(fracs, dark=0.78, light=1.08):
    def f(cv):
        lw = max(2, int(0.02 * cv.ppu))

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
            dh.line(path(fr, 0.022), fill=255, width=max(1, lw // 2))
            pts = path(fr, -0.028)
            step = max(3, int(0.05 * cv.ppu))
            for k in range(0, len(pts) - 2, step):
                ds.line((pts[k], pts[min(len(pts) - 1, k + max(1, step // 3))]), fill=255, width=1)
        a = np.asarray(m, np.float32) / 255.0
        b = np.asarray(hl, np.float32) / 255.0
        c = np.asarray(st_, np.float32) / 255.0
        cv.img = cv.img * ((1 - (1 - dark) * a) * (1 + (light - 1) * b) * (1 + 0.25 * c))[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.35 * a)
    return f


def lay_band_shadows(bands, below=0.18, above=0.08, reach=0.035, edges=None):
    def f(cv):
        k = np.ones_like(cv.sv)
        for lo, hi in bands:
            lo_ = lo if lo >= 0 else cv.H + lo
            hi_ = hi if hi >= 0 else cv.H + hi
            d_below = lo_ - cv.sv
            d_above = cv.sv - hi_
            k *= 1 - below * np.where(d_below > 0, np.exp(-d_below / reach), 0.0)
            k *= 1 - above * np.where(d_above > 0, np.exp(-d_above / reach), 0.0)
        if edges is not None and not cv.closed:
            d = cv.edge - edges
            k *= 1 - below * np.where(d > 0, np.exp(-d / reach), 0.0)
        cv.mul(k.astype(np.float32))
    return f


def lay_hem_wear(height=0.45, amount=0.08, seed=7):
    def f(cv):
        rng = np.random.default_rng(seed)
        fade = np.clip(1 - cv.sv / height, 0, 1) ** 1.4
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.09), rng)
        patch = np.clip((n - 0.25) / 0.5, 0, 1) * fade
        grey = cv.img.mean(axis=2, keepdims=True)
        cv.img = cv.img * (1 - 0.5 * amount * patch[..., None]) + (grey * 1.1) * (0.5 * amount * patch[..., None])
        cv.img = cv.img * (1 + 0.8 * amount * patch[..., None])
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        r = random.Random(seed)
        for _ in range(int(cv.W * height * 50)):
            su = r.uniform(-cv.W / 2, cv.W / 2)
            sv = height * r.random() ** 2.2
            x, y = cv.px(su, sv)
            e = r.uniform(0.004, 0.009) * cv.ppu
            d.ellipse((x - e, y - e, x + e, y + e), fill=(70, 64, 56, int(r.uniform(40, 90))))
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return f


def lay_creases(n=8, top_frac=0.35, seed=3, strength=0.16, from_top=True):
    def f(cv):
        r = random.Random(seed)
        dark = Image.new("L", (cv.w, cv.h), 0)
        lit = Image.new("L", (cv.w, cv.h), 0)
        dd, dl = ImageDraw.Draw(dark), ImageDraw.Draw(lit)
        for i in range(n):
            su = (-0.9 + 1.8 * (i + r.uniform(0.2, 0.8)) / n) * cv.W / 2
            if from_top:
                sv0, sv1 = cv.H * r.uniform(0.92, 1.0), cv.H * (1 - top_frac * r.uniform(0.6, 1.2))
            else:
                sv0, sv1 = cv.H * r.uniform(0.0, 0.05), cv.H * top_frac * r.uniform(0.6, 1.2)
            bend = r.uniform(-0.05, 0.05)
            pts = [(su + bend * math.sin(math.pi * t), sv0 + (sv1 - sv0) * t) for t in np.linspace(0, 1, 14)]
            for k in range(len(pts) - 1):
                w = max(1, int((0.03 * (1 - k / len(pts))) * cv.ppu))
                (x0, y0), (x1, y1) = cv.px(*pts[k]), cv.px(*pts[k + 1])
                dd.line((x0, y0, x1, y1), fill=255, width=w)
                dl.line((x0 + w, y0, x1 + w, y1), fill=160, width=max(1, w // 2))
        a = np.asarray(dark.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
        b = np.asarray(lit.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
        cv.img = cv.img * ((1 - strength * a) * (1 + 0.10 * b))[..., None]
        cv.hgt = np.minimum(cv.hgt, -0.25 * a)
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


def engrave_links(col="#3A2A12"):
    def f(cv):
        n = max(4, int(cv.H / 0.045))
        k = np.floor(cv.V * n)
        fr = cv.V * n - k
        gap = np.exp(-((fr - 0.5) / 0.12) ** 2)
        turned = np.where(k % 2 == 0, 1.12, 0.86)
        cv.mul(turned * (1 - 0.7 * gap))
    return f


def lay_scrolls(where, offset, size, spacing, col=GOLD, relief=0.6, shadow=True):
    """Gold filigree scrolls along an edge without a ground fill (engraved / couched over the plate or cloth):
    where "bottom" / "top" (sv from the hem / the top, offset studs in) or "edges" (both open edges)."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        sh = P.rgb8(P.hexf(col) * 0.25)

        def draw(d):
            for colr, o in ((sh, 1.5 * P.S), (c, 0.0)) if shadow else ((c, 0.0),):
                if where in ("bottom", "top"):
                    sv = offset if where == "bottom" else cv.H - offset
                    half = cv.half_at(sv)
                    n = max(1, int(2 * half / spacing))
                    for k in range(n):
                        x, y = cv.px(-half + (k + 0.5) * 2 * half / n, sv)
                        P.motif_draw(d, "scroll", x + o, y + o, size * cv.ppu, k, "#%02x%02x%02x" % colr, cv.rand)
                elif where == "edges":
                    n = max(1, int(cv.H / spacing))
                    for side in (-1, 1):
                        for k in range(n):
                            sv = (k + 0.5) * cv.H / n
                            x, y = cv.px(side * (cv.half_at(sv) - offset), sv)
                            P.motif_draw(d, "scroll", x + o, y + o, size * cv.ppu, k, "#%02x%02x%02x" % colr,
                                         cv.rand)
        cv.overlay(draw, relief=relief)
    return f


def lay_vines(su0, su1, sv0, sv1, col=GOLD, width=0.010, seed=5, curls=6, relief=0.5, dots=True):
    """An engraved gold vine across a plate's field: a wavy stem from (su0, sv0) to (su1, sv1) with spiral curls
    and small leaves alternating on both sides. dots=False (v3): no knobs and no leaf blobs, each curl a continuous
    double spiral with a thin tendril (one unbroken line)."""
    def f(cv):
        r = random.Random(seed)
        c = P.rgb8(P.hexf(col))
        sh = P.rgb8(P.hexf(col) * 0.3)

        def draw(d):
            for colr, o in ((sh, 1.2 * P.S), (c, 0.0)):
                lw = max(1, int(width * cv.ppu))
                pts = []
                for k in range(41):
                    t = k / 40
                    su = lerp(su0, su1, t)
                    sv = lerp(sv0, sv1, t)
                    nx, ny = -(sv1 - sv0), (su1 - su0)
                    ln = math.hypot(nx, ny) or 1
                    a = 0.06 * math.sin(t * math.pi * curls * 0.5)
                    pts.append(cv.px(su + nx / ln * a, sv + ny / ln * a))
                pts = [(x + o, y + o) for x, y in pts]
                d.line(pts, fill=colr, width=lw)
                for k in range(curls):
                    i = int((k + 0.5) / curls * 40)
                    x, y = pts[i]
                    rr = (0.035 + 0.015 * r.random()) * cv.ppu
                    side = 1 if k % 2 == 0 else -1
                    cx_, cy_ = x + side * rr * 0.9, y - rr * 0.3
                    d.arc((cx_ - rr, cy_ - rr, cx_ + rr, cy_ + rr), 90 if side > 0 else -90,
                          360 if side > 0 else 180, fill=colr, width=lw)
                    if not dots:
                        r2 = rr * 0.55
                        c2x = cx_ + side * (rr - r2)
                        d.arc((c2x - r2, cy_ - r2, c2x + r2, cy_ + r2), 0 if side > 0 else 180,
                              270 if side > 0 else 90, fill=colr, width=max(1, lw - 1))
                        tx, ty = x - side * rr * 1.1, y + rr * 0.7
                        d.line([(x, y), ((x + tx) / 2 - side * rr * 0.15, (y + ty) / 2), (tx, ty)], fill=colr,
                               width=max(1, lw - 1))
                        continue
                    e = rr * 0.28
                    d.ellipse((cx_ - e, cy_ - e, cx_ + e, cy_ + e), fill=colr)
                    lx, ly = x - side * rr * 0.8, y + rr * 0.4
                    d.polygon([(x, y), (lx - side * rr * 0.4, ly - rr * 0.5), (lx, ly + rr * 0.3)], fill=colr)
        cv.overlay(draw, relief=relief)
    return f


def lay_runner(where, offset, amp, period, col=GOLD, width=0.009, relief=0.45, shadow=True):
    """v3 filigree: one continuous running vine along a band (a sine stem with a spiral curl rolling out of every
    crest, alternating up / down), instead of separate scroll motifs: where "bottom" / "top" (offset studs from the
    hem / the top) or "edges" (along both open edges, offset in from them)."""
    def f(cv):
        c = P.rgb8(P.hexf(col))
        sh = P.rgb8(P.hexf(col) * 0.28)
        lw = max(1, int(width * cv.ppu))

        def stem(n_pts, at):
            return [at(k / (n_pts - 1)) for k in range(n_pts)]

        def draw(d):
            for colr, o in ((sh, 1.2 * P.S), (c, 0.0)) if shadow else ((c, 0.0),):
                paths = []
                if where in ("bottom", "top"):
                    sv = offset if where == "bottom" else cv.H - offset
                    half = cv.half_at(sv)
                    n = max(2, int(round(2 * half / period)))
                    per = 2 * half / n
                    paths.append((stem(n * 16 + 1, lambda t: (-half + 2 * half * t, sv + amp * math.sin(
                        2 * math.pi * (2 * half * t) / per))), n, per, "h"))
                else:
                    n = max(2, int(round(cv.H / period)))
                    per = cv.H / n
                    for side in (-1, 1):
                        paths.append((stem(n * 16 + 1, lambda t, side=side: (side * (cv.half_at(cv.H * t) - offset)
                                     + amp * math.sin(2 * math.pi * cv.H * t / per), cv.H * t)), n, per, "v"))
                for pts, n, per, ax in paths:
                    pp = [cv.px(a, b) for a, b in pts]
                    pp = [(x + o, y + o) for x, y in pp]
                    d.line(pp, fill=colr, width=lw)
                    for k in range(n * 2):
                        i = int((k + 0.25) / (n * 2) * (len(pp) - 1))
                        x, y = pp[i]
                        sgn = 1 if k % 2 == 0 else -1
                        rr = amp * 0.85 * cv.ppu
                        if ax == "h":
                            cx_, cy_ = x + rr * 0.6, y + sgn * rr * 0.9
                        else:
                            cx_, cy_ = x + sgn * rr * 0.9, y - rr * 0.6
                        d.arc((cx_ - rr, cy_ - rr, cx_ + rr, cy_ + rr), 0, 300, fill=colr, width=lw)
                        r2 = rr * 0.5
                        d.arc((cx_ - r2, cy_ - r2, cx_ + r2, cy_ + r2), 120, 400, fill=colr, width=max(1, lw - 1))
        cv.overlay(draw, relief=relief)
    return f


def lay_lantern(su, sv, h, gold=GOLD, rays=True, relief=0.8):
    """The order's lantern emblem (couched gold thread / gold inlay), sv < 0 counts from the top."""
    def f(cv):
        x, y = cv.px(su, sv if sv >= 0 else cv.H + sv)

        def draw(d):
            P.lantern(d, x, y, h * cv.ppu, P.rgb8(P.hexf(gold)), flame=P.rgb8(P.hexf(FLAME)),
                      core=(255, 236, 196), shadow=(12, 14, 22), rays=rays)
        cv.overlay(draw, relief=relief)
    return f


def lay_lantern_rel(h_frac=0.8, gold=GOLD_L, rays=True):
    """The lantern centred on a small round plate (medal, buckle, brooch): h = h_frac of the plate's height."""
    def f(cv):
        x, y = cv.px(0.0, cv.H * 0.5)

        def draw(d):
            P.lantern(d, x, y, h_frac * cv.H * cv.ppu, P.rgb8(P.hexf(gold)), flame=P.rgb8(P.hexf(FLAME)),
                      core=(255, 236, 196), shadow=(12, 14, 22), rays=rays)
        cv.overlay(draw, relief=0.8)
    return f


def lay_cross_band(width=0.10, col=GOLD):
    """The tabard back: a vertical gold-edged navy stripe with small lanterns (the order's colours)."""
    def f(cv):
        g = P.rgb8(P.hexf(col))

        def draw(d):
            for side in (-1, 1):
                pts = [cv.px(side * width / 2, sv) for sv in (0.25, cv.H - 0.05)]
                d.line(pts, fill=g, width=max(1, int(0.014 * cv.ppu)))
            n = max(1, int((cv.H - 0.6) / 0.42))
            for k in range(n):
                x, y = cv.px(0, 0.55 + k * 0.42)
                P.motif_draw(d, "stars", x, y, width * 0.38 * cv.ppu, 0, col, cv.rand)
        cv.overlay(draw, relief=0.6)
    return f


def lay_stars(density=6.0, col=GOLD, size=(0.018, 0.03), bottom=0.3, top=0.3, seed=11):
    def f(cv):
        r = random.Random(seed)
        c = P.rgb8(P.hexf(col))
        n = int(cv.W * cv.H * density)

        def draw(d):
            for _ in range(n):
                sv = r.uniform(bottom, max(bottom + 0.01, cv.H - top))
                half = cv.half_at(sv)
                su = r.uniform(-half + 0.12, half - 0.12)
                x, y = cv.px(su, sv)
                rp = r.uniform(*size) * cv.ppu
                d.polygon(P.star_pts(x, y, rp, 4, 0.3, -90), fill=c)
        cv.overlay(draw, relief=0.4)
    return f


def lay_turnback(width=0.17, gold_w=0.032, col=DUSK):
    """v3: the cape's lining turned back along both open edges: a steel-blue silk strip `width` wide (darker at the
    fold, a lit roll on the outer edge, a soft shadow cast onto the velvet) and a gold cord (gold_w) where it ends."""
    def f(cv):
        if cv.closed:
            return
        e = cv.edge
        m = (e < width) & cv.inside
        t = np.clip(e / width, 0, 1)
        lc = P.hexf(col)
        grain = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        gk = 0.38 if v5() else 0.1  # v5: the cape's fold shading carries into the turned-back silk
        shade = (0.78 + 0.34 * np.sin(np.pi * np.clip(1 - t, 0, 1) * 0.5 + 0.2))[..., None] * (1 - gk + gk * grain)
        cv.img = np.where(m[..., None], lc[None, None, :] * shade, cv.img)
        g = (e >= width) & (e < width + gold_w) & cv.inside
        tg = np.clip((e - width) / gold_w, 0, 1)
        gc = P.hexf(GOLD)
        roll = 0.72 + 0.5 * np.sin(np.pi * tg)
        cv.img = np.where(g[..., None], gc[None, None, :] * roll[..., None], cv.img)
        cv.hgt = np.maximum(cv.hgt, np.where(g, 0.8 * np.sin(np.pi * tg), np.where(m, 0.25, 0.0)))
        d = e - width - gold_w
        cv.mul(1 - 0.22 * np.where(d > 0, np.exp(-d / 0.03), 0.0))
    return f


def lay_side_shade(amount=0.18, reach=0.22):
    """v3: the tabard darker toward its side edges (the cloth turns away), so the lit front reads narrower."""
    def f(cv):
        if cv.closed:
            return
        cv.mul(1 - amount * np.exp(-np.clip(cv.edge, 0, None) / reach))
    return f


def lay_highlight_cap(cap=0.92):
    def f(cv):
        mx = cv.img.max(axis=2, keepdims=True)
        cv.img = cv.img * np.where(mx > cap, (cap + (mx - cap) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    return f


def lay_glass(bars=6, col=FLAME):
    """The lantern's glass (a 6-sided lathe, U round it): warm amber, lighter in the middle of each pane, a flame
    shape in the panes facing out, dark lead bars between the panes."""
    def f(cv):
        fl, core = P.hexf(col), P.hexf("#FFF1D6" if col != FLAME else "#FFE6B8")
        pane = cv.U * bars - np.floor(cv.U * bars)
        mid = 1 - np.abs(pane - 0.5) * 2
        t = np.clip(mid * (1 - np.abs(cv.V - 0.45) * 1.6), 0, 1)
        cv.img = fl[None, None, :] * (0.75 + 0.25 * cv.V[..., None]) * (1 - t[..., None]) + \
            core[None, None, :] * t[..., None]
        bar = np.exp(-((np.minimum(pane, 1 - pane)) / 0.06) ** 2)
        cv.mul(1 - 0.8 * bar)
    return f


def lay_lantern_glow(su, sv, h, line=None, gold=GOLD_L, core=FLAME):
    """v4: the cape's emblem as the signature seen from the camera: the ring's field a warm glow (a bright core
    round the glass fading to burnt amber at the ring), the lantern a dark iron silhouette with a bright glass over
    it, gold rays, and a soft painted halo on the velvet round it. Drawn upright and mapped into the tile row by row
    along `line` ([(sv, su)], a vertical line on the body, see emblem_line), so it stands upright on the back."""
    def f(cv):
        Hp = h * cv.ppu
        R = Hp * 0.5
        N = int(Hp * 1.15) + 4
        c = N / 2.0
        lay = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        P.lantern(d, c, c, Hp, P.rgb8(P.hexf(gold)), flame=P.rgb8(P.hexf(core)), core=(255, 240, 205),
                  shadow=(10, 10, 18), rays=True, field=(70, 40, 22))
        em = np.asarray(lay, dtype=np.float32) / 255.0
        yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
        r = np.hypot(xx - c, yy - (c + 0.03 * Hp))
        t = np.clip(r / (R * 0.655), 0, 1)
        c0, c1, c2 = P.hexf("#FFE9C4"), P.hexf(core), P.hexf("#9A4E1E")
        t0 = 0.62
        tt = t[..., None]
        glow = np.where(tt < t0, c0 * (1 - tt / t0) + c1 * (tt / t0),
                        c1 * (1 - (tt - t0) / (1 - t0)) + c2 * ((tt - t0) / (1 - t0)))
        base_f = np.array([70, 40, 22], np.float32) / 255.0
        is_field = (np.abs(em[..., :3] - base_f).sum(axis=2) < 0.05) & (em[..., 3] > 0.5)
        em[..., :3] = np.where(is_field[..., None], glow, em[..., :3])
        lay = Image.fromarray((np.clip(em, 0, 1) * 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(lay)
        P.lantern(d, c, c, Hp * 0.62, (34, 28, 34), flame=(255, 214, 150), core=(255, 248, 230), dark=(14, 10, 14),
                  rays=False)
        em = np.asarray(lay, dtype=np.float32) / 255.0
        # tile pixel -> body coordinates (X along the row from the vertical line, Y up) -> emblem pixel
        gy, gx = np.mgrid[0:cv.h, 0:cv.w].astype(np.float32)
        sv_px = (1.0 - (gy + 0.5) / cv.h) * cv.H
        su_px = ((gx + 0.5) / cv.w - 0.5) * cv.W
        if line:
            ls = sorted(line)
            shift = np.interp(sv_px, [a for a, _ in ls], [b for _, b in ls]).astype(np.float32)
            shift -= float(np.interp(sv if sv >= 0 else cv.H + sv, [a for a, _ in ls], [b for _, b in ls]))
        else:
            shift = 0.0
        bx = (su_px - shift - su) * cv.ppu
        by = (sv_px - (sv if sv >= 0 else cv.H + sv)) * cv.ppu
        ex, ey = c + bx - 0.5, c - by - 0.5
        inside = (ex >= 0) & (ex < N - 1) & (ey >= 0) & (ey < N - 1)
        exc, eyc = np.clip(ex, 0, N - 1.001), np.clip(ey, 0, N - 1.001)
        ix, iy = exc.astype(np.int32), eyc.astype(np.int32)
        fx, fy = (exc - ix)[..., None], (eyc - iy)[..., None]
        smp = (em[iy, ix] * (1 - fx) * (1 - fy) + em[iy, ix + 1] * fx * (1 - fy) +
               em[iy + 1, ix] * (1 - fx) * fy + em[iy + 1, ix + 1] * fx * fy)
        smp = np.where(inside[..., None], smp, 0.0)
        rr = np.hypot(bx, by + 0.03 * Hp)
        halo = np.exp(-((rr / (R * 1.1)) ** 2)) * (rr > R * 0.7)
        cv.img = cv.img + P.hexf("#C8742E")[None, None, :] * (0.45 * halo)[..., None]
        al = smp[..., 3:4]
        cv.img = cv.img * (1 - al) + smp[..., :3] * al
        cv.hgt = np.maximum(cv.hgt, al[..., 0] * 0.7)
    return f


def map_upright(cv, em, su, sv, line):
    """v4/v5: samples an upright emblem image `em` (N x N RGBA, centred on (su, sv), cv.ppu px per stud) into the tile,
    each tile row shifted along `line` (see emblem_line), so it stands upright on the body. Returns (rgba, bx, by)."""
    N = em.shape[0]
    c = N / 2.0
    gy, gx = np.mgrid[0:cv.h, 0:cv.w].astype(np.float32)
    sv_px = (1.0 - (gy + 0.5) / cv.h) * cv.H
    su_px = ((gx + 0.5) / cv.w - 0.5) * cv.W
    sv0 = sv if sv >= 0 else cv.H + sv
    if line:
        ls = sorted(line)
        shift = np.interp(sv_px, [a for a, _ in ls], [b for _, b in ls]).astype(np.float32)
        shift -= float(np.interp(sv0, [a for a, _ in ls], [b for _, b in ls]))
    else:
        shift = 0.0
    bx = (su_px - shift - su) * cv.ppu
    by = (sv_px - sv0) * cv.ppu
    ex, ey = c + bx - 0.5, c - by - 0.5
    inside = (ex >= 0) & (ex < N - 1) & (ey >= 0) & (ey < N - 1)
    exc, eyc = np.clip(ex, 0, N - 1.001), np.clip(ey, 0, N - 1.001)
    ix, iy = exc.astype(np.int32), eyc.astype(np.int32)
    fx, fy = (exc - ix)[..., None], (eyc - iy)[..., None]
    smp = (em[iy, ix] * (1 - fx) * (1 - fy) + em[iy, ix + 1] * fx * (1 - fy) +
           em[iy + 1, ix] * (1 - fx) * fy + em[iy + 1, ix + 1] * fx * fy)
    return np.where(inside[..., None], smp, 0.0), bx, by


def lay_signet(su, sv, h, line=None, gold=GOLD_L, glass="#D8893C"):
    """v5: the cape's back emblem as a tall gold signet of the order's lantern on the navy velvet (no filled disc, no
    rays: v4's round warm field read as the Dawn Priest's halo): a pointed lancet frame in gold cord, the lantern
    hanging in it from a short chain, a small fleur under it; only the lantern's narrow glass is warm (~1/5 of v4's
    warm area). Mapped upright into the tile along `line` like v4's emblem."""
    def f(cv):
        Hp = h * cv.ppu
        N = int(Hp * 1.1) + 6
        c = N / 2.0
        lay = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        g8, dk = P.rgb8(P.hexf(gold)), (12, 12, 22, 255)
        sh = (8, 8, 16, 150)
        W2, H2 = Hp * 0.215, Hp * 0.5  # the lancet: half width, half height

        def lancet(o, scale=1.0):
            pts = []
            for k in range(41):  # an ogee-pointed arch on top, a pointed base (a tall vesica)
                t = k / 40.0
                yy = -H2 * scale + 2 * H2 * scale * t
                ww = W2 * scale * math.sin(math.pi * t) ** 0.62
                pts.append((c + ww + o, c + yy + o))
            for k in range(40, -1, -1):
                t = k / 40.0
                yy = -H2 * scale + 2 * H2 * scale * t
                ww = W2 * scale * math.sin(math.pi * t) ** 0.62
                pts.append((c - ww + o, c + yy + o))
            return pts
        lw = max(2, int(Hp * 0.034))
        o = max(2, Hp * 0.012)
        d.line(lancet(o) + [lancet(o)[0]], fill=sh, width=lw + 2)
        d.line(lancet(0) + [lancet(0)[0]], fill=dk, width=lw + 2)
        d.line(lancet(0) + [lancet(0)[0]], fill=g8 + (255,), width=lw)
        d.line(lancet(0, 0.86) + [lancet(0, 0.86)[0]], fill=P.rgb8(P.hexf(GOLD_D)) + (255,), width=max(1, lw // 2))
        # the chain from the arch's tip to the lantern's ring, a fleur below
        lh = Hp * 0.50
        ly = c - Hp * 0.04
        top = ly - lh * 0.5
        for k in range(5):
            yy = c - H2 * 0.86 + (top - (c - H2 * 0.86)) * (k + 0.5) / 5
            d.ellipse((c - lw, yy - lw * 1.2, c + lw, yy + lw * 1.2), outline=g8, width=max(1, lw // 2))
        fy = ly + lh * 0.5 + Hp * 0.07
        for dx, dy, rr in ((0, 0, 0.040), (-0.05, -0.025, 0.026), (0.05, -0.025, 0.026), (0, 0.06, 0.02)):
            d.ellipse((c + dx * Hp - rr * Hp, fy + dy * Hp - rr * Hp, c + dx * Hp + rr * Hp, fy + dy * Hp + rr * Hp),
                      fill=g8, outline=dk)
        fl = P.rgb8(P.hexf(glass))
        P.lantern(d, c + o, ly + o, lh, sh[:3], flame=sh[:3], core=sh[:3], dark=sh[:3], rays=False, field=sh[:3])
        P.lantern(d, c, ly, lh, g8, flame=fl, core=(255, 214, 160), dark=dk[:3], rays=False)
        em = np.asarray(lay, dtype=np.float32) / 255.0
        smp, bx, by = map_upright(cv, em, su, sv, line)
        al = smp[..., 3:4]
        cv.img = cv.img * (1 - al) + smp[..., :3] * al
        cv.hgt = np.maximum(cv.hgt, al[..., 0] * 0.75)
    return f


def lay_mail_ao(inner=None, amount=0.34, pit=0.44, width=0.085, seed=4):
    """v5: painted AO on chainmail (the baked AO is flattened per row, so it has no shade across): ~2 tones darker
    toward the hidden sides of a closed ring (`inner`: ring fractions 0..1 from the back, counter-clockwise; 0.25 =
    the body's right, 0.75 its left), darkest at the top rows (under the arms), with rust-dark grime and a few lighter
    rubbed spots."""
    def f(cv):
        frac = 0.5 + cv.su / (2 * np.maximum(cv.half, 1e-3))
        dk = np.zeros_like(cv.su)
        for c0 in (inner or (0.25, 0.75)):
            d = np.abs(frac - c0)
            d = np.minimum(d, 1 - d)
            dk = np.maximum(dk, np.exp(-(d / width) ** 2))
        top = np.clip((cv.sv - (cv.H - 0.42)) / 0.42, 0, 1)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.08), np.random.default_rng(seed))
        a = dk * (amount + (pit - amount) * top) * (0.8 + 0.4 * n)
        cv.mul(1 - a)
        rust = (n > 0.72) * dk * 0.5
        cv.img = cv.img * (1 - rust[..., None] * 0.35) + P.hexf("#5A3A22")[None, None, :] * rust[..., None] * 0.35
        rub = np.clip((P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(seed + 9)) - 0.8)
                      * 5, 0, 1) * (1 - dk)
        cv.img = cv.img * (1 + 0.18 * rub[..., None])
    return f


def lay_edge_ao(width=0.06, amount=0.35, where=("bottom",), seed=3):
    """v4: wear on cloth / plate edges: a darker, uneven band toward the given edges (grime, use), broken by noise."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(seed))
        d = np.full_like(cv.sv, 9.0)
        if "bottom" in where:
            d = np.minimum(d, cv.sv)
        if "top" in where:
            d = np.minimum(d, cv.H - cv.sv)
        if "edges" in where and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        k = np.exp(-d / width) * (0.75 + 0.25 * n)
        cv.mul(1 - amount * np.clip(k, 0, 1))
    return f


def lay_plate_wear(seed=1, scratches=28, ao=0.30, chips=10):
    """v4: used steel: the plate darker (AO, grime) just inside its rims, thin light scratches across the face, and
    small dark chips on the gold rim (the rim worn to the steel)."""
    def f(cv):
        rng = random.Random(seed)
        dist = np.minimum(cv.sv, cv.H - cv.sv)
        if not cv.closed:
            dist = np.minimum(dist, np.clip(cv.edge, 0, None))
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(seed))
        band = np.exp(-np.clip(dist - 0.03, 0, None) / 0.05) * (dist > 0.03)
        cv.mul(1 - ao * band * (0.7 + 0.3 * n))
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        lw = max(1, int(cv.ppu * 0.006))
        for _ in range(scratches):
            x0, y0 = rng.random() * cv.w, rng.random() * cv.h
            a = rng.uniform(-0.6, 0.6) + (math.pi / 2 if rng.random() < 0.3 else 0.0)
            L = rng.uniform(0.04, 0.14) * cv.ppu
            d.line((x0, y0, x0 + math.cos(a) * L, y0 + math.sin(a) * L), fill=(235, 240, 245, 120), width=lw)
            d.line((x0, y0 + lw, x0 + math.cos(a) * L, y0 + lw + math.sin(a) * L), fill=(20, 22, 26, 70), width=lw)
        for _ in range(chips):
            x0 = rng.random() * cv.w
            y0 = rng.choice((rng.uniform(0, 0.03), rng.uniform(cv.H - 0.03, cv.H))) * cv.ppu
            rr = rng.uniform(0.008, 0.02) * cv.ppu
            d.ellipse((x0 - rr * 1.6, y0 - rr, x0 + rr * 1.6, y0 + rr), fill=(70, 74, 80, 200))
        a = np.asarray(lay, dtype=np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return f


def lay_mail_patches(seed=2, amount=0.22, rust=0.10):
    """v4: chainmail of uneven brightness: big soft patches lighter (oiled, polished by use) and darker (old, dull),
    a faint rust-brown in the darkest ones and toward the hem."""
    def f(cv):
        rg = np.random.default_rng(seed)
        n1 = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.30), rg)
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.10), rg)
        k = n1 * 0.75 + n2 * 0.25
        cv.mul(1 + amount * k)
        r = np.clip(-k - 0.2, 0, 1) * rust + np.clip(0.25 - cv.sv, 0, 1) * rust
        cv.img = cv.img * (1 - r[..., None]) + P.hexf("#5A4030")[None, None, :] * r[..., None]
    return f


def styles(variant):
    st = {}
    trim = [lay_band("edges", 0.085, NAVY_D, GOLD, motif="scroll", motif_col=GOLD, spacing=0.12, motif_size=0.40),
            lay_band("bottom", 0.13, NAVY_D, GOLD, motif="scroll", motif_col=GOLD, spacing=0.15, motif_size=0.42,
                     offset=0.02),
            lay_band("bottom", 0.02, GOLD, GOLD, motif="dots", motif_col=GOLD_D, lines=0, spacing=0.05)]
    wool = dict(kind="cloth", col=NAVY, weave=0.06, weave_period=0.03, diag=True, mottle=0.08, fold_amount=0.30,
                relief=0.6, edge_light=0.18)
    lantern_z = 0.90  # the emblem's centre (z) on the front: chest, above the belt
    st["tabard_front"] = dict(wool, layers=[
        lay_wool_folds(0.40, 0.06), lay_sewn_seams((-0.55, 0.55)), lay_wear(0.14, 0.35),
        lay_creases(7, 0.30, 3, from_top=False), lay_lantern(0.0, -(1.84 - lantern_z) * 1.04, 0.80),
        lay_hem_wear(0.4, 0.08)] + trim + [lay_band_shadows([(0.0, 0.15)], edges=0.085), lay_highlight_cap()])
    st["tabard_back"] = dict(wool, layers=[
        lay_wool_folds(0.40, 0.06), lay_sewn_seams((-0.55, 0.55)), lay_wear(0.14, 0.35),
        lay_creases(7, 0.30, 5, from_top=False), lay_stars(3.0, bottom=0.4, top=0.5, seed=21),
        lay_cross_band(), lay_hem_wear(0.4, 0.08, 9)] + trim + [
        lay_band_shadows([(0.0, 0.15)], edges=0.085), lay_highlight_cap()])
    st["tabard_skirt_front"] = dict(wool, layers=[
        lay_wool_folds(0.40, 0.06), lay_wear(0.14, 0.35), lay_creases(6, 0.4, 3, from_top=False),
        lay_lantern(0.0, -0.55, 0.52), lay_hem_wear(0.4, 0.08)] + trim + [
        lay_band_shadows([(0.0, 0.15)], edges=0.085), lay_highlight_cap()])
    st["tabard_skirt_back"] = dict(wool, layers=[
        lay_wool_folds(0.40, 0.06), lay_wear(0.14, 0.35), lay_creases(6, 0.4, 5, from_top=False),
        lay_cross_band(), lay_hem_wear(0.4, 0.08, 9)] + trim + [
        lay_band_shadows([(0.0, 0.15)], edges=0.085), lay_highlight_cap()])
    st["tabard_lining"] = dict(kind="cloth", col="#24324A", weave=0.03, mottle=0.06, fold_amount=0.2, density=0.45,
                               edge_light=0.0)
    st["mail"] = dict(kind="mail", col=MAIL, ring=0.036, fold_amount=0.18, layers=[
        lay_band("bottom", 0.05, BRASS, GOLD_D, motif="rivets", motif_col=BRASS, spacing=0.036, lines=1,
                 motif_size=0.7)])
    st["mail_sleeve"] = dict(kind="mail", col=MAIL, ring=0.034, fold_amount=0.2, layers=[
        lay_band("bottom", 0.04, BRASS, GOLD_D, motif="rivets", motif_col=BRASS, spacing=0.034, lines=1,
                 motif_size=0.7)])
    st["mail_leg"] = dict(kind="mail", col="#8A9199", ring=0.036, layers=[])
    st["mail_in"] = dict(kind="cloth", col="#3A3F46", weave=0.0, mottle=0.1, fold_amount=0.0, density=0.35,
                         edge_light=0.0)
    fil = [lay_scrolls("bottom", 0.075, 0.05, 0.14), lay_scrolls("top", 0.075, 0.05, 0.14)]
    st["steel"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.03, layers=fil)
    st["steel_plain"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.025, layers=[])
    st["steel_in"] = dict(kind="steel", col="#4A5058", rims=False, grime=0.5, density=0.35, layers=[])
    st["gorget"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.028, lames=[0.33, 0.66],
                        layers=[lay_scrolls("bottom", 0.07, 0.045, 0.13)])
    st["pauldron_cap"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.035, density=1.25, layers=[
        lay_scrolls("bottom", 0.085, 0.055, 0.15), lay_vines(-0.35, 0.35, 0.22, 0.30, curls=7),
        lay_vines(-0.25, 0.25, 0.40, 0.46, curls=5, seed=8)])
    st["lame"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.026, density=1.1, layers=[
        lay_band("bottom", 0.001, STEEL, STEEL, motif="rivets", motif_col=GOLD, spacing=0.12, lines=0,
                 offset=0.07, motif_size=22.0)])
    st["vambrace"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.028, layers=[
        lay_scrolls("bottom", 0.07, 0.045, 0.13), lay_scrolls("top", 0.07, 0.045, 0.13),
        lay_vines(0.0, 0.0, 0.14, 0.42, curls=5, seed=4)])
    st["gauntlet"] = dict(kind="steel", col=STEEL, rim_col="#C4C9CF" if v2() else GOLD, rim_w=0.022,
                          lames=[0.25, 0.45, 0.65, 0.82],
                          layers=[])
    st["greave"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.03, layers=[
        lay_scrolls("bottom", 0.07, 0.05, 0.14), lay_scrolls("top", 0.07, 0.05, 0.14),
        lay_vines(0.0, 0.0, 0.16, 0.50, curls=6, seed=6)])
    st["poleyn"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.03, layers=[])
    st["sabaton"] = dict(kind="steel", col=STEEL_D, rim_col=GOLD_D, rim_w=0.02, lames=[0.2, 0.35, 0.5, 0.65, 0.8],
                         grime=0.5, layers=[])
    st["breast"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.04, bright=0.04, density=1.2, layers=[
        lay_scrolls("edges", 0.08, 0.05, 0.15), lay_scrolls("top", 0.085, 0.05, 0.14),
        lay_lantern(0.0, -0.92, 0.48, gold=GOLD_L), lay_vines(-0.42, -0.12, 0.25, 0.55, seed=2),
        lay_vines(0.42, 0.12, 0.25, 0.55, seed=3)])
    st["backplate"] = dict(kind="steel", col=STEEL, rim_col=GOLD, rim_w=0.04, layers=[
        lay_scrolls("edges", 0.08, 0.05, 0.15), lay_vines(0.0, 0.0, 0.2, 1.1, curls=8, seed=9)])
    cape_layers = [
        lay_wool_folds(0.34, 0.05), lay_wear(0.10, 0.25), lay_stars(4.0),
        lay_lantern(CAPE_EMBLEM[0], CAPE_EMBLEM[1], CAPE_EMBLEM[2] * 1.0),
        lay_band("edges", 0.09, NAVY_D, GOLD, motif="scroll", motif_col=GOLD, spacing=0.12, motif_size=0.42),
        lay_band("bottom", 0.12, NAVY_D, GOLD, motif="scroll", motif_col=GOLD, spacing=0.14, motif_size=0.42),
        lay_band("bottom", 0.018, GOLD, GOLD, motif="dots", motif_col=GOLD_D, lines=0, spacing=1, offset=0.12),
        lay_band("edges", 0.016, GOLD, GOLD, motif="dots", motif_col=GOLD_D, lines=0, spacing=1, offset=0.09),
        lay_band_shadows([(0.0, 0.14)], edges=0.11), lay_highlight_cap()]
    st["cape"] = dict(kind="cloth", col=NAVY, weave=0.0, mottle=0.07, fold_amount=0.34, relief=0.6, edge_light=0.2,
                      density=1.15, layers=cape_layers)
    st["cape_lining"] = dict(kind="cloth", col=DUSK, weave=0.0, mottle=0.08, fold_amount=0.25, density=0.5,
                             edge_light=0.0)
    st["fringe"] = dict(kind="cloth", col=GOLD, weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0,
                        layers=[lay_lines_v(0.022, GOLD_D, 0.007), lay_band("top", 0.012, GOLD_D, GOLD_D,
                                                                             motif="dots", lines=0, spacing=1)])
    st["belt"] = dict(kind="leather", col=LEATHER, stitch_rows=None, layers=[
        lay_band("bottom", 0.001, LEATHER, LEATHER, motif="studs", motif_col=GOLD, spacing=0.16, lines=0,
                 offset=0.07, motif_size=20.0)])
    st["strap"] = dict(kind="leather", col=LEATHER_D, stitch_rows=None)
    st["gold"] = dict(kind="brass", col=GOLD, patina=0.08)
    st["gold_l"] = dict(kind="brass", col=GOLD_L, patina=0.0)
    st["chainlinks"] = dict(kind="brass", col=GOLD, patina=0.05, engrave=engrave_links(), density=0.6)
    st["glass"] = dict(kind="cloth", col=FLAME, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0,
                       layers=[lay_glass()])
    st["lantern_metal"] = dict(kind="brass", col="#3E4248", patina=0.0)
    st["medal"] = dict(kind="cloth", col=DUSK, weave=0.0, mottle=0.06, fold_amount=0.0, edge_light=0.0,
                       layers=[lay_lantern_rel(0.62)])
    st["medal_disc"] = dict(kind="cloth", col=DUSK, weave=0.0, mottle=0.06, fold_amount=0.0, edge_light=0.0,
                            layers=[])
    st["buckle"] = dict(kind="brass", col=GOLD, patina=0.04)
    if v3():
        styles_v3(st, trim, wool, lantern_z)
    if v4():
        styles_v4(st, trim, wool)
    if v5():
        styles_v5(st)
    return st


LINING_V5 = "#3A5868"  # v5: the cape's lining, a tone deeper (reads as silk with fold shadows, not a pale stripe)
GLASS_V5 = "#FFD08A"  # v5: the back lantern's glass (bright core)


def styles_v5(st):
    """v5 (third critic: the round warm back emblem read as the Dawn Priest's halo, the lantern a few pixels at the
    hip): the cape's emblem a tall gold signet on the navy (no disc, no rays, ~60% less warm area), the lantern 1.6x
    hung from the cape's inner edge at the shoulder blade (glass #FFD08A, bright core), the lining #3A5868 with fold
    shadow, painted AO on the chainmail (sides, under the arms) with grime and rubbed spots."""
    cape_layers = [
        lay_wool_folds(0.34, 0.07), lay_wear(0.12, 0.30), lay_stars(1.2),
        lay_turnback(0.26, 0.064, LINING_V5),
        lay_signet(CAPE_EMBLEM[0], CAPE_EMBLEM[1], CAPE_EMBLEM[2], CAPE_EMBLEM[3]),
        lay_band("bottom", 0.16, CAPE_V3_D, GOLD, motif="scroll", motif_col=GOLD, spacing=0.16, motif_size=0.42),
        lay_band("bottom", 0.06, GOLD, GOLD, motif="dots", motif_col=GOLD_D, lines=0, spacing=1, offset=0.16),
        lay_edge_ao(0.08, 0.25, ("bottom",), 7),
        lay_band_shadows([(0.0, 0.22)], edges=0.324), lay_highlight_cap(0.97)]
    st["cape"] = dict(st["cape"], col=CAPE_V3, fold_amount=0.42, layers=cape_layers)
    st["cape_lining"] = dict(st["cape_lining"], col=LINING_V5, fold_amount=0.5, mottle=0.1)
    st["glass"] = dict(st["glass"], col=GLASS_V5, layers=[lay_glass(col=GLASS_V5)])
    st["pauldron_plate"] = dict(st["pauldron_cap"], layers=[lay_runner("bottom", 0.075, 0.024, 0.17),
                                                            lay_plate_wear(14, 12)])
    st["pauldron_cap"] = dict(st["pauldron_cap"], layers=[
        lay_runner("bottom", 0.075, 0.024, 0.17), lay_vines(-0.25, 0.25, 0.14, 0.24, curls=5, dots=False),
        lay_plate_wear(4, 14)])
    st["mail"] = dict(st["mail"], layers=list(st["mail"]["layers"]) + [lay_mail_ao((0.25, 0.75), 0.34, 0.46, 0.09)])
    for side, inner in (("L", 0.25), ("R", 0.75)):
        st["mail_sleeve_" + side] = dict(st["mail_sleeve"], layers=list(st["mail_sleeve"]["layers"]) + [
            lay_mail_ao((inner,), 0.30, 0.48, 0.12, 5 if side == "L" else 6)])
        st["mail_leg_" + side] = dict(st["mail_leg"], layers=list(st["mail_leg"]["layers"]) + [
            lay_mail_ao((inner,), 0.26, 0.34, 0.11, 7 if side == "L" else 8)])


def styles_v4(st, trim, wool):
    """v4 (second critic: from the camera a navy rectangle): a steel backplate, the cape's light lining turned back
    0.28 studs with a 2x gold cord, a 2x gold hem band, the back lantern 1.3x with a glowing field; worn edges on
    plates and cloth, chainmail of uneven brightness; dagged tabard hem (the trim follows the points)."""
    for k, sd in (("steel", 1), ("steel_plain", 2), ("gorget", 3), ("pauldron_cap", 4), ("pauldron_small", 5),
                  ("lame", 6), ("vambrace", 7), ("gauntlet", 8), ("greave", 9), ("poleyn", 10), ("sabaton", 11)):
        st[k] = dict(st[k], layers=list(st[k].get("layers", [])) + [lay_plate_wear(sd, 18 if k != "lame" else 6)])
    st["backplate_v4"] = dict(kind="steel", col="#9AA0A6", rim_col=GOLD, rim_w=0.045, bright=0.05, recess=1.6,
                              lames=[0.10, 0.19], layers=[
                                  lay_runner("top", 0.08, 0.022, 0.17), lay_runner("edges", 0.08, 0.022, 0.17),
                                  lay_vines(0.0, 0.0, 0.30, 0.85, curls=6, seed=9, dots=False),
                                  lay_plate_wear(12, 40, 0.34, 16)])
    for k, sd in (("mail", 21), ("mail_sleeve", 22), ("mail_leg", 23)):
        st[k] = dict(st[k], layers=[lay_mail_patches(sd)] + list(st[k].get("layers", [])))
    side = lay_side_shade(0.2, 0.2)
    st["tabard_flap"] = dict(wool, layers=[
        lay_wool_folds(0.30, 0.06), side, lay_wear(0.16, 0.40), lay_creases(4, 0.4, 7, from_top=False),
        lay_hem_wear(0.45, 0.12, 13)] + trim + [lay_edge_ao(0.10, 0.40, ("bottom",), 5),
                                                 lay_band_shadows([(0.0, 0.15)], edges=0.085), lay_highlight_cap()])
    st["tabard_back_skirt"] = dict(wool, layers=[
        lay_wool_folds(0.40, 0.06), side, lay_wear(0.16, 0.40), lay_creases(6, 0.4, 5, from_top=False),
        lay_cross_band(), lay_hem_wear(0.45, 0.12, 9)] + trim + [
        lay_edge_ao(0.10, 0.40, ("bottom",), 6), lay_band_shadows([(0.0, 0.15)], edges=0.085), lay_highlight_cap()])
    cape_layers = [
        lay_wool_folds(0.34, 0.05), lay_wear(0.12, 0.30), lay_stars(1.2),
        lay_turnback(0.26, 0.064, LINING_V4),
        lay_lantern_glow(CAPE_EMBLEM[0], CAPE_EMBLEM[1], CAPE_EMBLEM[2], CAPE_EMBLEM[3]),
        lay_band("bottom", 0.16, CAPE_V3_D, GOLD, motif="scroll", motif_col=GOLD, spacing=0.16, motif_size=0.42),
        lay_band("bottom", 0.06, GOLD, GOLD, motif="dots", motif_col=GOLD_D, lines=0, spacing=1, offset=0.16),
        lay_edge_ao(0.08, 0.25, ("bottom",), 7),
        lay_band_shadows([(0.0, 0.22)], edges=0.324), lay_highlight_cap(0.97)]
    st["cape"] = dict(st["cape"], col=CAPE_V3, layers=cape_layers)
    st["cape_lining"] = dict(st["cape_lining"], col=LINING_V4)


def styles_v3(st, trim, wool, lantern_z):
    """v3 (the critic's notes on v2): darker violet-navy cape with a turned-back lining and a 2x gold cord, a 1.5x
    lantern on its back; the tabard shaded toward the sides, split front flaps; plates rougher with darker recesses
    and continuous running vines instead of scattered scrolls / dots; greaves with half the raised filigree; a
    lighter lantern glass."""
    run = [lay_runner("bottom", 0.075, 0.022, 0.17), lay_runner("top", 0.075, 0.022, 0.17)]
    for k in ("steel", "steel_plain", "gorget", "pauldron_cap", "lame", "vambrace", "gauntlet", "greave", "poleyn",
              "sabaton", "breast", "backplate"):
        st[k]["recess"] = 1.6
    st["steel_in"]["col"] = "#3C4249"
    st["steel"]["layers"] = list(run)
    st["gorget"]["layers"] = [lay_runner("bottom", 0.07, 0.02, 0.15)]
    st["pauldron_cap"]["layers"] = [
        lay_runner("bottom", 0.085, 0.026, 0.18), lay_vines(-0.35, 0.35, 0.22, 0.30, curls=7, dots=False),
        lay_vines(-0.25, 0.25, 0.40, 0.46, curls=5, seed=8, dots=False)]
    st["pauldron_small"] = dict(st["pauldron_cap"], layers=[lay_runner("bottom", 0.07, 0.022, 0.16),
                                                            lay_vines(-0.25, 0.25, 0.20, 0.26, curls=5, dots=False)])
    st["vambrace"]["layers"] = list(run) + [lay_vines(0.0, 0.0, 0.14, 0.42, curls=5, seed=4, dots=False)]
    # greaves: about half the raised work of v2 (one vine, the top runner only, lower relief; no bottom scrolls)
    st["greave"]["layers"] = [lay_runner("top", 0.07, 0.02, 0.17, relief=0.25),
                              lay_vines(0.0, 0.0, 0.18, 0.46, curls=4, seed=6, dots=False, relief=0.25)]
    st["glass"] = dict(st["glass"], col=GLASS_V3, layers=[lay_glass(col=GLASS_V3)])
    # tabard: sides darker (narrower read), the front torso keeps the emblem, the flaps get the trim
    side = lay_side_shade(0.2, 0.2)
    st["tabard_front"] = dict(wool, layers=[
        lay_wool_folds(0.40, 0.06), lay_sewn_seams((-0.55, 0.55)), side,
        lay_creases(5, 0.30, 3, from_top=False), lay_lantern(0.0, -(1.84 - lantern_z) * 1.04, 0.80)] +
        trim[:1] + [lay_band_shadows([], edges=0.085), lay_highlight_cap()])
    st["tabard_back"]["layers"] = [side] + st["tabard_back"]["layers"]
    st["tabard_flap"] = dict(wool, layers=[
        lay_wool_folds(0.30, 0.06), side, lay_wear(0.14, 0.35), lay_creases(4, 0.4, 7, from_top=False),
        lay_hem_wear(0.4, 0.08, 13)] + trim + [lay_band_shadows([(0.0, 0.15)], edges=0.085), lay_highlight_cap()])
    cape_layers = [
        lay_wool_folds(0.34, 0.05), lay_wear(0.10, 0.25), lay_stars(1.6),
        lay_lantern(CAPE_EMBLEM[0], CAPE_EMBLEM[1], CAPE_EMBLEM[2] * 1.5),
        lay_turnback(0.17, 0.032),
        lay_band("bottom", 0.12, CAPE_V3_D, GOLD, motif="scroll", motif_col=GOLD, spacing=0.14, motif_size=0.42),
        lay_band("bottom", 0.036, GOLD, GOLD, motif="dots", motif_col=GOLD_D, lines=0, spacing=1, offset=0.12),
        lay_band_shadows([(0.0, 0.16)], edges=0.20), lay_highlight_cap()]
    st["cape"] = dict(st["cape"], col=CAPE_V3, layers=cape_layers)


# ---------------------------------------------------------------------------------------------------------------
# small helpers


def chain_tube(p0, p2, sag, name, layer="L5_Ozdoby", weights="UpperTorso", wire=0.012, seg=12):
    p1 = (p0 + p2) / 2 + sag
    pts = [((1 - t) ** 2) * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in [i / seg for i in range(seg + 1)]]
    return [Piece(name, layer, "metal", "chainlinks", weights, rows=G.tube_rows(pts, wire, 3, closed_path=False),
                  closed=True, uvmode="norm", inside=(p0 + p2) / 2)]


def disc_grid(c, normal, up, r, name, layer, slot, style, wt, rows=6, cols=7, dome=0.02, thick=0.02,
              lining="steel_in", lslot=None):
    """A round plate as an open grid of chords (row j a horizontal chord of the circle), domed toward `normal`;
    trap UVs keep it round in the atlas, so a painted emblem sits centred and undistorted. Lined (double)."""
    n = normal.normalized()
    xa = up.cross(n).normalized()
    ya = n.cross(xa).normalized()
    out = []
    for j in range(rows):
        v = -1 + 2 * (j + 0.5) / rows if rows > 1 else 0.0
        v = -0.999 + 1.998 * j / (rows - 1)
        hw = math.sqrt(max(1e-4, 1 - v * v))
        row = []
        for i in range(cols):
            u = (-1 + 2 * i / (cols - 1)) * hw
            d = dome * (1 - (u * u + v * v))
            row.append(c + xa * (u * r) + ya * (v * r) + n * d)
        out.append(row)
    return Piece(name, layer, slot, style, wt, rows=out, closed=False, inside=c - n * 0.2,
                 double={"thick": thick, "style": lining, "slot": lslot or slot, "density": 0.3})


def hex_lathe(c, prof, name, layer, slot, style, wt, caps=(None, None), count=6, share=None):
    rows = G.lathe(c, Z, prof, count, phase=30.0)
    return Piece(name, layer, slot, style, wt, rows=rows, closed=True, uvmode="norm", caps=caps, share=share)


def ring_tube(c, axis, R, r, name, layer, slot, style, wt, n=8, sides=4, share=None):
    u, v = G.frame(axis)
    path = [c + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * R for k in range(n)]
    return Piece(name, layer, slot, style, wt, rows=G.tube_rows(path, r, sides), closed=True, uvmode="norm",
                 inside=c, share=share)


# ---------------------------------------------------------------------------------------------------------------
# L1 chainmail


def mail_sleeves(body):
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(0.10, 0.200), (0.24, 0.212), (0.42, 0.220), (0.60, 0.228), (0.80, 0.234), (0.96, 0.238),
                (1.12, 0.240), (1.26, 0.240)]
        c = [Vector((sx * 0.957, 0.0, z)) for z, _ in prof]
        rows = [G.ring(cc, r, r * 0.97, 2.1, 12) for cc, (z, r) in zip(c, prof)]
        amps = [0.004, 0.008, 0.006, 0.010, 0.012, 0.008, 0.004, 0.0]
        # a rounded shoulder (Kapłan v4): the rows above the armpit follow an ellipse, the inner wall stays low
        for z in (1.36, 1.44, 1.51, 1.56):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.30) / 0.30) ** 2))
            outer = 0.90 + 0.26 * e
            inner = interp(z, [1.36, 1.44, 1.51, 1.56], [0.74, 0.76, 0.78, 0.80])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.25 * e + 0.01, 2.1, 12))
            c.append(cc)
            amps.append(0.0)
        rows, F = fold_rows(rows, c, amps, 5, phase=1.0 * sx)
        cap = Vector((sx * 0.86, 0, 1.585))
        p = Piece("mail_sleeve_" + side, "L1_Kolczuga", "mail", "mail_sleeve_" + side[0] if v5() else "mail_sleeve",
                  w_arm(side), rows=rows, closed=True,
                  fold=F, caps=(None, cap))
        fr = K.pose_frames(body, ("UpperTorso", side + "UpperArm", side + "LowerArm"))
        print(f"  {p.name}: armpit points moved", K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0))))
        p.measure()
        pcs.append(p)
    return pcs


def mail_skirt(body):
    prof = [(-0.56, 0.810, 0.530), (-0.32, 0.790, 0.512), (-0.08, 0.768, 0.492), (0.16, 0.735, 0.468),
            (0.40, 0.708, 0.448)]
    C = 26
    if v2():  # v2: to just above the knee, it shows in the tabard's wider side splits
        prof = [(-0.84, 0.838, 0.556)] + prof
    if v3():  # v3: a hauberk body up under the arms (it shows where the cinched tabard leaves the waist's sides)
        prof = prof[:-1] + [(0.40, 0.700, 0.436), (0.62, 0.650, 0.398), (0.95, 0.742, 0.424), (1.06, 0.775, 0.428)]
    rows, cents, amps = [], [], []
    for z, a, b in prof:
        rows.append(G.ring(Vector((0, 0, z)), a, b, 2.3, C))
        cents.append(Vector((0, 0, z)))
        amps.append(0.022 * ss(0.3, -0.5, z))
    if v3():
        for k, (z, a, b) in enumerate(prof):
            if z > 0.5:
                cy = interp(z, [0.62, 0.95, 1.06], [0.0, -0.012, -0.015])
                rows[k] = G.ring(Vector((0, cy, z)), a, b, 2.4, C)
                cents[k] = Vector((0, cy, z))
    rows, F = fold_rows(rows, cents, amps, 11, phase=0.3)
    soft = 0.18 if v2() else 0.3
    p = Piece("mail_skirt", "L1_Kolczuga", "mail", "mail", lambda q: w_skirt(q, 0.42, 0.7, soft), rows=rows,
              closed=True, fold=F, inside=Vector((0, 0, 0)),
              double={"thick": 0.012, "style": "mail_in", "slot": "mail", "density": 0.35})
    if v2():
        names = ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg")
        if v3():
            names += ("UpperTorso", "LeftUpperArm", "RightUpperArm")
        fr = K.pose_frames(body, names)
        print("  mail_skirt: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                         lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.1,
                                                         tol=0.006))
        p.measure()
    return [p]


def chausses(body):
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(-1.62, 0.262, 0.272, 0.02), (-1.36, 0.282, 0.292, 0.02), (-1.02, 0.292, 0.292, 0.0),
                (-0.78, 0.306, 0.306, 0.0), (-0.50, 0.324, 0.324, 0.0), (-0.30, 0.334, 0.334, 0.0)]
        if v4():  # the shin part hidden under the greave is cut (its edge tucked inside the greave's top)
            prof = [(-1.22, 0.284, 0.290, 0.012)] + prof[2:]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        p = Piece("chausses_" + side, "L1_Kolczuga", "mail", "mail_leg_" + side[0] if v5() else "mail_leg", w_leg(side), rows=rows, closed=True)
        fr = K.pose_frames(body, ("LowerTorso", side + "UpperLeg", side + "LowerLeg"))
        print(f"  {p.name}: points moved", K.push_out_body(
            p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.06,
            tol=0.01))
        p.measure()
        pcs.append(p)
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 tabard (and v1b's breastplate: the same panels in steel)

# torso: body B v3 + 0.05 (z, a, b, cy, n)
TORSO = [(0.36, 0.722, 0.442, 0.0, 2.45), (0.62, 0.676, 0.424, 0.0, 2.4), (0.95, 0.768, 0.450, -0.012, 2.4),
         (1.10, 0.825, 0.458, -0.016, 2.4), (1.26, 0.878, 0.464, -0.02, 2.4), (1.47, 0.898, 0.444, -0.01, 2.4),
         (1.625, 0.812, 0.402, 0.0, 2.35), (1.745, 0.642, 0.344, 0.01, 2.25), (1.84, 0.474, 0.302, 0.01, 2.1)]
# the half-angle of a panel (deg from its centre line) per torso row: 90 = to the side seam; less = an armhole
TORSO_HALF = {0.36: 90.0, 0.62: 90.0, 0.95: 90.0, 1.10: 78.0, 1.26: 62.0, 1.47: 57.0, 1.625: 55.0, 1.745: 60.0,
              1.84: 72.0}
SKIRT = [(-1.02, 0.925, 0.625), (-0.78, 0.895, 0.598), (-0.50, 0.866, 0.570), (-0.22, 0.838, 0.540),
         (0.10, 0.800, 0.505)]
SKIRT_HALF = {-1.02: 52.0, -0.78: 53.0, -0.50: 54.0, -0.22: 57.0, 0.10: 72.0}
# v4: the skirt flares harder to the hem (1.16 -> ~1.5 studs across at z -1.02), the hem dagged into points
SKIRT_V4 = [(-1.02, 0.965, 0.665), (-0.78, 0.925, 0.625), (-0.50, 0.884, 0.584), (-0.22, 0.842, 0.544),
            (0.10, 0.800, 0.505)]
DAG = 0.10  # v4: the notch depth between two hem points (studs)


def skirt_rows():
    return SKIRT_V4 if v4() else SKIRT


# v3: the tabard cinched at the waist (the panels narrower round the belt, the mail hauberk shows at the sides), so
# the navy reads wide at the chest, narrow at the waist, flaring to the hem (not a box)
TORSO_HALF_V3 = {0.36: 62.0, 0.62: 58.0, 0.95: 72.0, 1.10: 78.0}
SKIRT_HALF_V3 = {0.10: 64.0}


def torso_half(z):
    if v3() and z in TORSO_HALF_V3:
        return TORSO_HALF_V3[z]
    return TORSO_HALF[z]


def skirt_half(z):
    h = SKIRT_HALF[z]
    if v3() and z in SKIRT_HALF_V3:
        h = SKIRT_HALF_V3[z]
    if v4() and z < 0.0:  # the side splits close toward the hem (a wide bell, the dags carry the edge)
        h -= interp(z, [-1.02, -0.22], [3.0, 2.0])
    elif v2() and z < 0.0:  # wider side splits (the mail skirt shows)
        h -= interp(z, [-1.02, -0.22], [8.0, 3.0])
    return h


def dag_row(row, lift=None):
    """v4: the hem row cut into points: every other column lifted by DAG (the outer columns stay points)."""
    if v5():  # v5: uneven teeth (notch depth +-30%, the points' tips a touch ragged): worn wool, not a saw blade
        rnd = random.Random(int(abs(row[0].x) * 1000) + len(row))
        for i, q in enumerate(row):
            if i % 2 == 1:
                q.z += (DAG if lift is None else lift) * (1.0 + rnd.uniform(-0.3, 0.3))
            elif 0 < i < len(row) - 1:
                q.z += rnd.uniform(-0.025, 0.02)
        return
    for i, q in enumerate(row):
        if i % 2 == 1:
            q.z += DAG if lift is None else lift


def panel(front, zs_skirt, torso_rows, name, style, slot="wool", out=0.0, cols=17, layer="L2_Tabard",
          lining="tabard_lining", fold_amp=0.024, halves=None):
    c0 = -90.0 if front else 90.0
    rows, cents, amps = [], [], []
    for z, a, b in [s for s in skirt_rows() if s[0] in zs_skirt]:
        h = skirt_half(z)
        rows.append(G.ring(Vector((0, 0, z)), a + out, b + out, 2.3, cols, c0 - h, c0 + h))
        if v4() and len(rows) == 1 and z < -0.9:
            dag_row(rows[0])
        cents.append(Vector((0, 0, z)))
        amps.append(fold_amp * ss(0.2, -0.9, z))
    for z, a, b, cy, n in [t for t in TORSO if t[0] in torso_rows]:
        h = (halves or {}).get(z, torso_half(z))
        ex = 0.003 if not front else 0.0  # the back overlaps the front at the side seams
        rows.append(G.ring(Vector((0, cy, z)), a + out + ex, b + out + ex, n, cols, c0 - h, c0 + h))
        cents.append(Vector((0, cy, z)))
        amps.append(0.0)
    rows, F = fold_rows(rows, cents, amps, 6, phase=0.6 if front else 2.1, edge_fade=0.12, closed=False)
    soft = 0.18 if v2() else 0.3
    return Piece(name, layer, slot, style, lambda q: w_skirt(q, soft=soft), rows=rows, closed=False, fold=F,
                 inside=Vector((0, 0, 0.4)), double={"thick": 0.018, "style": lining, "slot": slot, "density": 0.45})


# v3: the front skirt split up the middle into two wedge flaps (a slit widening to the hem, rounded bottom corners);
# their top row tucks under the belt, over the front torso panel's lowest row
FLAP_GAP = {-1.02: 11.0, -0.78: 8.0, -0.50: 5.0, -0.22: 2.5, 0.10: 0.3}


def flap(side, cols=9):
    """One front flap (side +1 = the left, toward +x): skirt rows from the hem to the belt, angular range from the
    slit (c0 + side * gap) to the side split (c0 + side * half)."""
    c0 = -90.0
    rows, cents, amps = [], [], []
    spec = [(z, a, b, skirt_half(z), FLAP_GAP[z]) for z, a, b in skirt_rows()]
    z, a, b, _, _ = TORSO[0]
    spec.append((z, a + 0.012, b + 0.012, torso_half(z), -2.0))
    for j, (z, a, b, h, g) in enumerate(spec):
        t0, t1 = (c0 + g, c0 + h) if side > 0 else (c0 - h, c0 - g)
        row = G.ring(Vector((0, 0, z)), a, b, 2.3 if z < 0.3 else 2.45, cols, t0, t1)
        if v4() and j == 0:  # dagged hem (points at both corners), the slit's corner a touch rounded
            dag_row(row)
            q = row[0] if side > 0 else row[-1]
            q.z += 0.05
        elif j <= 1 and not v4():  # rounded bottom corners
            k = 1.0 if j == 0 else 0.35
            for i, q in enumerate(row):
                u = 2 * i / (cols - 1) - 1
                q.z += 0.17 * k * u ** 4
        rows.append(row)
        cents.append(Vector((0, 0, z)))
        amps.append(0.024 * ss(0.2, -0.9, z))
    rows, F = fold_rows(rows, cents, amps, 3, phase=0.6 + side, edge_fade=0.2, closed=False)
    return Piece("tabard_flap_" + ("L" if side > 0 else "R"), "L2_Tabard", "wool", "tabard_flap",
                 lambda q: w_skirt(q, soft=0.18), rows=rows, closed=False, fold=F, inside=Vector((0, 0, 0.0)),
                 double={"thick": 0.018, "style": "tabard_lining", "slot": "wool", "density": 0.45})


def tabard(body):
    pcs = []
    zs = [s[0] for s in SKIRT]
    if v4():  # front torso + two flaps (navy), the back only a skirt from the belt down; the back is a steel plate
        tz = [t[0] for t in TORSO]
        pcs.append(panel(True, [], tz, "tabard_front", "tabard_front"))
        pcs.append(flap(1.0))
        pcs.append(flap(-1.0))
        pcs.append(panel(False, zs, [0.36], "tabard_back", "tabard_back_skirt"))
    elif v3():
        tz = [t[0] for t in TORSO]
        pcs.append(panel(True, [], tz, "tabard_front", "tabard_front"))
        pcs.append(flap(1.0))
        pcs.append(flap(-1.0))
        pcs.append(panel(False, zs, tz, "tabard_back", "tabard_back"))
    elif not vb():
        tz = [t[0] for t in TORSO]
        pcs.append(panel(True, zs, tz, "tabard_front", "tabard_front"))
        pcs.append(panel(False, zs, tz, "tabard_back", "tabard_back"))
    else:
        pcs.append(panel(True, zs, [0.36, 0.62], "tabard_front", "tabard_skirt_front"))
        pcs.append(panel(False, zs, [0.36, 0.62], "tabard_back", "tabard_skirt_back"))
    if v5():
        bulge(pcs[0], -1.0, 0.034)
    fr = K.pose_frames(body, ("UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm", "LeftUpperLeg",
                              "RightUpperLeg"))
    for p in pcs:
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                           lambda q: Vector((q.x, q.y, 0)).normalized(),
                                                           reach=0.08, tol=0.006))
        p.measure()
    return pcs


def bulge(p, sy, amt):
    """v5: the torso panel rounded out (not a flat slab): the middle columns pushed out by `amt` over the chest /
    shoulder blades, easing off to the sides, with a break at the waist (z 0.62): below it a lower, separate swell
    (a fauld), so the front reads as a convex plate with a waist line, not a rectangle. sy -1 = front, +1 = back."""
    for row in p.rows:
        n = len(row)
        for i, q in enumerate(row):
            k = max(0.0, 1 - abs(i - (n - 1) / 2) / ((n - 1) / 2))
            up = ss(0.64, 0.98, q.z) * (1 - ss(1.50, 1.80, q.z))
            low = 0.38 * ss(0.30, 0.44, q.z) * (1 - ss(0.52, 0.62, q.z))
            q.y += sy * amt * (k ** 1.4) * (up + low)
    p.measure()


def backplate_v4(body):
    """v4: a steel backplate (gold rim, painted fauld lames) instead of the navy back panel: from the player's
    camera (behind, above) the back reads light steel beside the dark half-cape, not one navy block."""
    tz = [t[0] for t in TORSO]
    p = panel(False, [], tz, "backplate", "backplate_v4", slot="steel", out=0.022, cols=15, layer="L3_Plyty",
              lining="steel_in", fold_amp=0.0, halves={0.95: 66.0, 1.10: 63.0, 1.26: 57.0})
    p.weights = w_torso
    if v5():
        bulge(p, 1.0, 0.026)
    fr = K.pose_frames(body, ("UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm"))
    print("  backplate: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                       lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.16,
                                                       tol=0.014))
    p.measure()
    return p


def breastplate(body):
    tz = [0.36, 0.62, 0.95, 1.10, 1.26, 1.47, 1.625, 1.745, 1.84]
    pcs = [panel(True, [], tz, "breastplate", "breast", slot="steel", out=0.035, cols=17, layer="L3_Plyty",
                 lining="steel_in", fold_amp=0.0),
           panel(False, [], tz, "backplate", "backplate", slot="steel", out=0.035, cols=15, layer="L3_Plyty",
                 lining="steel_in", fold_amp=0.0)]
    for p in pcs:
        p.weights = w_torso
        # a breastplate is rounder in front: the middle column pushed forward (a central ridge)
        for row in p.rows:
            n = len(row)
            for i, q in enumerate(row):
                k = 1 - abs(i - (n - 1) / 2) / ((n - 1) / 2)
                if q.z > 0.5 and p.name == "breastplate":
                    q.y -= 0.035 * k ** 1.5 * ss(0.5, 0.95, q.z) * (1 - ss(1.5, 1.8, q.z))
        p.measure()
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 plates


def gorget(body):
    """Three overlapping lames round the neck over the tabard's shoulders (the top one flares under the head)."""
    pcs = []
    lames = [[(1.585, 0.870, 0.468), (1.64, 0.805, 0.440), (1.70, 0.735, 0.405)],
             [(1.69, 0.742, 0.410), (1.745, 0.668, 0.374), (1.80, 0.585, 0.345)],
             [(1.79, 0.596, 0.352), (1.85, 0.478, 0.320), (1.92, 0.376, 0.300), (1.975, 0.362, 0.294)]]
    if vb():  # over the breastplate (+0.035)
        lames = [[(z, a + 0.03, b + 0.03) for z, a, b in L] for L in lames]
    for k, L in enumerate(lames):
        rows = [G.ring(Vector((0, 0.008, z)), a, b, 2.25, 22) for z, a, b in L]
        pcs.append(Piece(f"gorget_{k}", "L3_Plyty", "steel", "gorget" if k == 2 else "steel_plain", "UpperTorso",
                         rows=rows, closed=True, inside=Vector((0, 0, L[0][0] + 0.05)),
                         double={"thick": 0.016, "style": "steel_in", "slot": "steel", "density": 0.3}))
    return pcs


def pauldron(body, sx, scale=1.0, lames=3, name="R", cap_style="pauldron_cap"):
    """A domed cop over the shoulder (an ellipsoid's outer part, open towards the neck) and lames round the upper
    arm below it, each tucked under the one above; gold rims, rivets, filigree."""
    pcs = []
    side = "Left" if sx > 0 else "Right"
    C = Vector((sx * 0.86, 0.0, 1.30))
    rx, ry, rz = 0.46 * scale, 0.50 * scale, 0.44 * scale
    tc = 0.0 if sx > 0 else 180.0
    rows = []
    zs = [1.20, 1.28, 1.37, 1.46, 1.55, 1.63, 1.69]
    zs = [C.z + (z - 1.30) * scale for z in zs]
    for z in zs:
        e = math.sqrt(max(0.02, 1.0 - ((z - C.z) / rz) ** 2))
        half = interp(z, [zs[0], zs[3], zs[-1]], [118.0, 124.0, 126.0])
        rows.append(G.ring(Vector((C.x, C.y, z)), rx * e, ry * e, 2.2, 15, tc - half, tc + half))
    top = Vector((C.x, C.y, C.z + rz * 0.985))

    def w_cap(p):
        k = ss(0.62, 1.02, abs(p.x)) * ss(1.70, 1.25, p.z) * 0.75
        return {"UpperTorso": 1 - k, side + "UpperArm": k}
    if v5() and name == "R":
        pcs += pauldron_bands(C, rx, ry, tc, w_cap, sx)
        lames = 2
    else:
        cap = Piece(f"pauldron_{name}_cap", "L3_Plyty", "steel", cap_style, w_cap, rows=rows, closed=False,
                    caps=(None, top), inside=C - Vector((sx * 0.1, 0, 0.1)),
                    double={"thick": 0.02, "style": "steel_in", "slot": "steel", "density": 0.3})
        pcs.append(cap)
    # lames round the upper arm (arm axis x 0.957), open on the inner side
    z_top = zs[0] + 0.05
    for k in range(lames):
        h = 0.15 * scale
        z1 = z_top - k * 0.12 * scale
        z0 = z1 - h
        r1 = (0.335 - 0.012 * k) * scale
        r0 = r1 + 0.02
        L = []
        for z, r in ((z0, r0), (z0 + h * 0.5, (r0 + r1) / 2 + 0.006), (z1, r1)):
            L.append(G.ring(Vector((sx * 0.957, 0.0, z)), r, r * 1.02, 2.2, 13, tc - 112.0, tc + 112.0))
        pcs.append(Piece(f"pauldron_{name}_lame{k}", "L3_Plyty", "steel", "lame", side + "UpperArm", rows=L,
                         closed=False, inside=Vector((sx * 0.957, 0, z0)),
                         double={"thick": 0.018, "style": "steel_in", "slot": "steel", "density": 0.3}))
    fr = K.pose_frames(body, ("UpperTorso", side + "UpperArm"))
    for p in pcs:
        print(f"  {p.name}: points moved", K.push_out_body(
            p.rows, fr, p.weights, lambda q: Vector((q.x - sx * 0.3, q.y, 0.5)).normalized(), reach=0.16, tol=0.01))
        p.measure()
    return pcs


# v5: the free shoulder's cop as three overlapping plates (each upper one over the lower, a rolled rounded edge),
# 0.15 taller than v4's single dome (top 1.73 -> 1.88): from the camera a stepped, rounded shoulder, not a bowl
PAULDRON_BANDS_V5 = [(1.20, 1.44), (1.40, 1.64), (1.60, 1.86)]
PAULDRON_RZ_V5 = 0.59


def pauldron_bands(C, rx, ry, tc, w_cap, sx):
    pcs = []
    for k, (z0, z1) in enumerate(PAULDRON_BANDS_V5):
        off = 0.016 * k  # the upper plate lies over the lower one where they overlap
        half_b = interp(z0, [1.20, 1.60], [118.0, 126.0])
        spec = [(z0, off + 0.010), (z0 + 0.024, off + 0.022)]  # the rolled edge (the lining closes it underneath)
        for t in (0.45, 1.0):
            spec.append((lerp(z0 + 0.05, z1, t), off + 0.006 * (1 - t)))
        rows = []
        for z, o in spec:
            e = math.sqrt(max(0.02, 1.0 - ((z - C.z) / PAULDRON_RZ_V5) ** 2))
            half = half_b + 4.0 * (z - z0) / max(0.01, z1 - z0)
            rows.append(G.ring(Vector((C.x, C.y, z)), rx * e + o, ry * e + o, 2.2, 13, tc - half, tc + half))
        top = None
        if k == len(PAULDRON_BANDS_V5) - 1:
            top = Vector((C.x, C.y, C.z + PAULDRON_RZ_V5 * 0.99))
        pcs.append(Piece(f"pauldron_R_plate{k}", "L3_Plyty", "steel", "pauldron_cap" if k == 2 else "pauldron_plate",
                         w_cap, rows=rows, closed=False, caps=(None, top),
                         inside=C - Vector((sx * 0.1, 0, 0.1)),
                         double={"thick": 0.018, "style": "steel_in", "slot": "steel", "density": 0.3}))
    return pcs


def arm_plates(body):
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        c = Vector((sx * 0.96, 0.0, 0.0))
        # vambrace (forearm 0.195 at 0.62 -> 0.149 at the wrist; over the mail +0.03)
        prof = [(0.12, 0.218), (0.16, 0.208), (0.30, 0.222), (0.45, 0.238), (0.60, 0.252), (0.70, 0.258)]
        if v5():  # v5: tapered to the wrist (~10% at the bottom), a touch fuller at the top
            prof = [(z, r * interp(z, [0.12, 0.45, 0.70], [0.90, 0.99, 1.02])) for z, r in prof]
        rows = [G.ring(Vector((c.x, -0.005, z)), r, r * 1.04, 2.3, 14) for z, r in prof]
        pcs.append(Piece("vambrace_" + side, "L3_Rece", "steel", "vambrace", side + "LowerArm", rows=rows,
                         closed=True, inside=Vector((c.x, 0, 0.4)),
                         double={"thick": 0.014, "style": "steel_in", "slot": "steel", "density": 0.25}))
        # couter: a cop on the elbow's back and outside, a fan wing
        ce = Vector((sx * 1.02, 0.12, 0.80))
        nrm = Vector((sx * 0.7, 0.7, 0.0)).normalized()
        rows = G.lathe(ce, nrm, [(0.17, -0.02), (0.16, 0.03), (0.11, 0.075), (0.05, 0.10)], 12)
        cp = Piece("couter_" + side, "L3_Rece", "steel", "poleyn", w_elbow(side), rows=rows, closed=True,
                   uvmode="norm", caps=(None, ce + nrm * 0.115), share="couter")
        fr = K.pose_frames(body, (side + "UpperArm", side + "LowerArm"))
        K.push_out_body(cp.rows, fr, cp.weights, nrm, reach=0.1, tol=0.008)
        cp.measure()
        pcs.append(cp)
        # gauntlet: a flared cuff and a shell over the mitten (lames painted), a thumb guard
        # v2: the shell takes the thumb in (a mitten gauntlet, wider in front): no separate thumb guard
        prof = [(-0.355, 0.10, 0.155, -0.012), (-0.28, 0.135, 0.215, -0.03), (-0.14, 0.152, 0.262, -0.045),
                (-0.04, 0.154, 0.262, -0.045), (0.02, 0.166, 0.24, -0.025), (0.06, 0.205, 0.25, -0.01),
                (0.12, 0.235, 0.262, -0.012), (0.15, 0.24, 0.265, -0.012)]
        if v4():  # the cuff ~17% narrower at the wrist and shorter (it ends under the vambrace's lower edge)
            prof = prof[:4] + [(0.02, 0.150, 0.212, -0.025), (0.06, 0.176, 0.214, -0.014),
                               (0.105, 0.196, 0.218, -0.012)]
        if v5():  # v5: the shell narrows ~10% toward the fingertips (push-out keeps it off the hand)
            prof = [(z, a * interp(z, [-0.355, -0.14, 0.0], [0.88, 0.95, 1.0]),
                     b * interp(z, [-0.355, -0.14, 0.0], [0.90, 0.96, 1.0]), cy) for z, a, b, cy in prof]
        rows = [G.ring(Vector((c.x, cy, z)), a, b, 2.4, 14) for z, a, b, cy in prof]
        p = Piece("gauntlet_" + side, "L3_Rece", "steel", "gauntlet", side + "Hand", rows=rows, closed=True,
                  caps=(Vector((c.x, -0.012, -0.39)), None), inside=Vector((c.x, -0.01, -0.1)),
                  double=None)
        pcs.append(p)
        # hand plates fitted round the mitten (no clipping)
        fr = K.pose_frames(body, (side + "Hand",), poses=("rest",))
        K.push_out_body(p.rows, fr, p.weights, lambda q, cx=c.x: Vector((q.x - cx, q.y + 0.012, 0)).normalized(),
                        reach=0.06, tol=0.006)
        p.measure()
    return pcs


def leg_plates(body):
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        x = sx * 0.34
        # greave over the mail and the boot's cuff (cuff top -1.675 r 0.257; turned cuff r 0.29 at -1.715)
        prof = [(-1.74, 0.322, 0.330, 0.025), (-1.70, 0.315, 0.322, 0.025), (-1.62, 0.296, 0.306, 0.02),
                (-1.46, 0.302, 0.316, 0.02), (-1.30, 0.318, 0.336, 0.02), (-1.20, 0.312, 0.326, 0.012),
                (-1.15, 0.302, 0.312, 0.008)]
        if v5():  # v5: a calf swell and ~10% narrower at the ankle (push-out keeps it off the boot's cuff)
            prof = [(z, a * interp(z, [-1.74, -1.55, -1.30, -1.15], [0.90, 0.93, 1.04, 1.0]),
                     b * interp(z, [-1.74, -1.55, -1.30, -1.15], [0.90, 0.93, 1.04, 1.0]), cy) for z, a, b, cy in prof]
        rows = [G.ring(Vector((x, cy, z)), a, b, 2.2, 14) for z, a, b, cy in prof]
        # a ridge down the shin
        for row in rows:
            for i, q in enumerate(row):
                ang = math.atan2(q.y - 0.02, q.x - x)
                q.y -= 0.03 * math.exp(-((ang + math.pi / 2) / 0.35) ** 2)
        p = Piece("greave_" + side, "L6_Buty", "steel", "greave", side + "LowerLeg", rows=rows, closed=True,
                  inside=Vector((x, 0.02, -1.4)),
                  double={"thick": 0.014, "style": "steel_in", "slot": "steel", "density": 0.25})
        pcs.append(p)
        # poleyn: a cop on the knee with a heart-shaped side wing
        ck = Vector((x, -0.245, -1.02))
        rows = G.lathe(ck, Vector((0, -1, 0.0)), [(0.205, -0.03), (0.196, 0.03), (0.15, 0.085), (0.08, 0.115)], 14)
        pcs.append(Piece("poleyn_" + side, "L6_Buty", "steel", "poleyn", w_knee(side), rows=rows, closed=True,
                         uvmode="norm", caps=(None, ck + Vector((0, -0.125, 0))), share="poleyn"))
        fr = K.pose_frames(body, (side + "UpperLeg", side + "LowerLeg", side + "Foot"))
        for q in pcs[-2:]:
            K.push_out_body(q.rows, fr, q.weights, lambda v, x=x: Vector((v.x - x, v.y, 0)).normalized(),
                            reach=0.08, tol=0.008)
            q.measure()
    return pcs


def sabatons(body):
    pcs = []
    g = cialo_b.GROUND
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        cx = sx * (a.x + 0.01)
        rows = []
        for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
            sec = cialo_b.boot_section(0.0, a.y + y, g + zb - 0.012, g + zs + 0.01, g + zt + 0.03, w + 0.026)
            row = [Vector((cx + q.x, q.y, q.z)) for q in sec]
            for q in row:
                dx, dy = q.x - sx * a.x, q.y - (a.y + 0.025)
                dd = math.hypot(dx, dy)
                rb = interp(q.z, [g + 0.2, a.z + 0.12, a.z + 0.135, a.z + 0.235], [0.215, 0.25, 0.28, 0.287]) + 0.02
                if q.z > g + 0.17 and dd < rb:
                    k = rb / max(dd, 1e-3)
                    q.x, q.y = sx * a.x + dx * k, a.y + 0.025 + dy * k
            rows.append(row)
        tip = Vector((cx, a.y + cialo_b.BOOT_TIP[0] - 0.03, g + cialo_b.BOOT_TIP[1] + 0.01))
        heel = Vector((cx, a.y + 0.275 + 0.03, g + 0.13))
        pcs.append(Piece("sabaton_" + side, "L6_Buty", "steel", "sabaton", w_foot(side), rows=rows, closed=True,
                         caps=(heel, tip), inside=Vector((cx, a.y - 0.1, g + 0.15))))
        # an ankle plate over the boot's cuff (between the greave and the sabaton)
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        prof = [(a.z + 0.02, 0.302, 0.31), (a.z + 0.10, 0.31, 0.318), (a.z + 0.16, 0.322, 0.33)]
        rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
        pcs.append(Piece("ankle_" + side, "L6_Buty", "steel", "steel_plain", w_foot(side), rows=rows, closed=True,
                         inside=Vector((sc.x, sc.y, a.z))))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 belt, lantern

BELT_Z = 0.37


def belt_pt(t, out=0.0, z=BELT_Z):
    zc = z - 0.035 * math.cos(math.radians(t + 90))  # a touch lower in front... and on the right hip
    x, y = G.se(math.radians(t), 0.770 + out, 0.492 + out, 2.4)
    return Vector((x, y, zc))


def belt(body):
    pcs = []
    C = 26
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        for k, (dr, dz) in enumerate(((-0.014, -0.075), (0.0, -0.068), (0.0, 0.068), (-0.014, 0.075))):
            q = belt_pt(t, dr)
            rows[k].append(Vector((q.x, q.y, q.z + dz)))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", "LowerTorso", rows=rows, closed=True,
                     inside=Vector((0, 0, BELT_Z))))
    # the buckle: a gold plate with a lantern, a frame
    tb = -90.0
    c = belt_pt(tb, 0.024)
    pcs.append(disc_grid(c, Vector((0, -1, 0)), Z, 0.11, "buckle", "L4_Pas", "metal", "medal", "LowerTorso",
                         rows=6, cols=7, dome=0.025, thick=0.02, lining="gold", lslot="metal"))
    pcs.append(ring_tube(c + Vector((0, -0.012, 0)), Vector((0, -1, 0)), 0.118, 0.018, "buckle_ring", "L4_Pas",
                         "metal", "buckle", "LowerTorso", n=12, sides=4))
    # the strap end hanging from the buckle to the right, a gold chape
    path = [c + Vector((-0.12, -0.02, -0.02)), belt_pt(-118, 0.03) + Vector((0, 0, -0.10)),
            belt_pt(-122, 0.04) + Vector((0, 0, -0.30))]
    rows = []
    for k, q in enumerate(path):
        n = outward(-118 if k else -100)
        u = Z.cross(n).normalized()
        rows.append([q - u * 0.05, q + u * 0.05])
    rows = [[r_[0] + n * 0.0, r_[1]] for r_ in rows]
    strap = Piece("belt_strap", "L4_Pas", "leather", "strap", w_skirt, rows=[rows[2], rows[1], rows[0]],
                  closed=False, double={"thick": 0.01, "style": "strap", "slot": "leather", "density": 0.5})
    strap.rows = [[a, (a + b) / 2, b] for a, b in strap.rows]
    strap.measure()
    pcs.append(strap)
    ce = path[2] + Vector((0, -0.012, -0.045))
    pcs.append(hex_lathe(ce, [(0.035, -0.05), (0.06, -0.035), (0.062, 0.03), (0.055, 0.05)], "belt_chape",
                         "L4_Pas", "metal", "gold", w_skirt, caps=(ce + Vector((0, 0, -0.07)), None), count=4))
    for k, t in enumerate((-30, 20, 60, 120, 160, 210, 250)):
        q = belt_pt(t, 0.0)
        rows = G.lathe(q, outward(t), [(0.026, 0.0), (0.022, 0.012)], 6)
        pcs.append(Piece(f"stud_{k}", "L4_Pas", "metal", "gold", "LowerTorso", rows=rows, closed=True,
                         uvmode="norm", caps=(None, q + outward(t) * 0.022), share="studs"))
    if not v5():  # v5: the lantern hangs from the cape's edge at the shoulder blade (lantern_back)
        pcs += lantern_piece()
    return pcs


LANTERN_GLOW = []
LANTERN_V3 = (-0.64, 0.60)
LANTERN_V4 = (-0.70, 0.70)


def lantern_piece():
    """The order's small lantern on a short chain at the right back hip: a ring, a pointed roof, six-sided warm
    glass with lead bars, a base and a drop finial. Rigid on the LowerTorso. In the game: Neon + PointLight."""
    LANTERN_GLOW.clear()
    k = 1.25 if v2() else 1.0
    tl = 126.0
    top = belt_pt(tl, 0.02) + Vector((0, 0, -0.06))
    b = Vector((-0.50, 0.64, -0.16 - 0.06 * (k - 1) / 0.25))
    if v3():  # 1.3x v2's, further out on the free (right) hip, beside the cape's edge: seen from behind
        k = 1.25 * 1.3
        tl = 136.0
        top = belt_pt(tl, 0.02) + Vector((0, 0, -0.05))
        b = Vector((LANTERN_V3[0], LANTERN_V3[1], top.z - 0.425 * k))
    kh = kr = k  # height scale of the glass body / scale of the roof and ring
    if v4():  # 1.5x v3's across, the glass 1.3x taller, the roof kept (it must not reach the swinging thigh)
        kh, kr = k * 1.3, k * 1.05
        k = k * 1.5
        top = belt_pt(140.0, 0.02) + Vector((0, 0, -0.04))
        b = Vector((LANTERN_V4[0], LANTERN_V4[1], top.z - 0.21 * kh - 0.20 * kr - 0.03))
    wt = "LowerTorso"
    pcs = []

    def pr(lst, kz=None):
        return [(r * k, h * (k if kz is None else kz)) for r, h in lst]
    pcs.append(hex_lathe(b, pr([(0.040, 0.0), (0.098, 0.012), (0.104, 0.035), (0.094, 0.045)], kh), "lantern_base",
                         "L4_Pas", "metal", "lantern_metal", wt, caps=(b + Vector((0, 0, -0.06 * kh)), None)))
    g0 = b + Vector((0, 0, 0.045 * kh))
    pcs.append(hex_lathe(g0, pr([(0.084, 0.0), (0.090, 0.08), (0.086, 0.165)], kh), "lantern_glass", "L4_Pas",
                         "glass", "glass", wt))
    r0 = b + Vector((0, 0, 0.21 * kh))
    pcs.append(hex_lathe(r0, [(r * k, h * kr) for r, h in
                              [(0.105, 0.0), (0.112, 0.012), (0.07, 0.06), (0.03, 0.10), (0.018, 0.12)]],
                         "lantern_roof", "L4_Pas", "metal", "gold", wt, caps=(None, r0 + Vector((0, 0, 0.13 * kr)))))
    pcs.append(ring_tube(r0 + Vector((0, 0, 0.17 * kr)), Vector((0, 1, 0)), 0.04 * kr, 0.010 * kr, "lantern_ring",
                         "L4_Pas", "metal", "gold", wt, n=8, sides=3))
    for m in range(6):  # frame bars at the six corners
        a = math.radians(30 + 60 * m)
        q0 = g0 + Vector((math.cos(a) * 0.092 * k, math.sin(a) * 0.092 * k, 0.0))
        q1 = g0 + Vector((math.cos(a) * 0.092 * k, math.sin(a) * 0.092 * k, 0.165 * kh))
        pcs.append(Piece(f"lantern_bar_{m}", "L4_Pas", "metal", "lantern_metal", wt,
                         rows=G.tube_rows([q0, q1], 0.009 * k, 3, closed_path=False), closed=True, uvmode="norm",
                         inside=(q0 + q1) / 2, share="lantern_bar"))
    pcs += chain_tube(r0 + Vector((0, 0, 0.20 * kr)), top, Vector((0.0, 0.0, -0.01)), "chain_lantern", "L4_Pas", wt,
                      0.011, 6)
    LANTERN_GLOW.append((g0 + Vector((0, 0, 0.08 * kh)), 14.0 * (1.6 if v4() else 1.0)))
    return pcs


# v5: the order's lantern hung on a chain from the cape's inner (spine-side) edge at the shoulder blade, so it shows
# from the player's camera (behind, above) against the light backplate and the dark cape: ~1.6x v4's (glass r 0.22 ->
# 0.30, h 0.35 -> 0.56), its depth squashed to 0.72 (it does not stick out like a backpack). Rigid on Cape1 (it swings
# with the cape and never cuts it); its roof sits at Cape1's hinge height, its base just below Cape2's hinge (both move
# with the cape there). In the game: Neon + PointLight welded to the cape (see WPISY.md).
LANTERN_V5 = dict(base_z=0.59, depth=0.72, gap=0.035, bone="Cape1")


def lantern_back(cape_piece, back_pcs):
    LANTERN_GLOW.clear()
    rows = cape_piece.rows
    col = [row[0] for row in rows]  # the inner edge, hem -> top

    def edge_at(z):
        for a_, b_ in zip(col, col[1:]):
            if (a_.z - z) * (b_.z - z) <= 0:
                t = (z - a_.z) / ((b_.z - a_.z) or 1e-6)
                return a_.lerp(b_, t)
        return col[-1]
    e = edge_at(1.05)
    ax = e.x - 0.03
    b = Vector((ax, 0.0, LANTERN_V5["base_z"]))
    g0 = b + Vector((0, 0, 0.11))
    r0 = g0 + Vector((0, 0, 0.56))
    segs = [(b.z - 0.07, g0.z, 0.31), (g0.z, r0.z, 0.30), (r0.z, r0.z + 0.13, 0.36), (r0.z + 0.13, r0.z + 0.30, 0.16)]
    bvh = grid_bvh([cape_piece] + list(back_pcs))
    cy = 0.0
    for z0, z1, rr in segs:  # the lantern's front clears the cape / backplate under its footprint
        for zz in [lerp(z0, z1, t / 4) for t in range(5)]:
            for xx in [ax + rr * (t / 4 - 0.5) * 2 for t in range(5)]:
                h = bvh.ray_cast(Vector((xx, 3.0, zz)), Vector((0, -1, 0)), 4.0)
                if h[0] is not None:
                    cy = max(cy, h[0].y + rr * LANTERN_V5["depth"] + LANTERN_V5["gap"])
    for q in (b, g0, r0):
        q.y = cy
    wt = LANTERN_V5["bone"]
    pcs = []
    pcs.append(hex_lathe(b, [(0.10, 0.0), (0.29, 0.03), (0.31, 0.075), (0.28, 0.11)], "lantern_base", "L5_Ozdoby",
                         "metal", "lantern_metal", wt, caps=(b + Vector((0, 0, -0.07)), None)))
    pcs.append(hex_lathe(g0, [(0.28, 0.0), (0.30, 0.28), (0.28, 0.56)], "lantern_glass", "L5_Ozdoby", "glass",
                         "glass", wt))
    pcs.append(hex_lathe(r0, [(0.33, 0.0), (0.36, 0.03), (0.25, 0.12), (0.11, 0.21), (0.06, 0.25)], "lantern_roof",
                         "L5_Ozdoby", "metal", "gold", wt, caps=(None, r0 + Vector((0, 0, 0.27)))))
    ring_c = r0 + Vector((0, 0, 0.33))
    pcs.append(ring_tube(ring_c, Vector((1, 0, 0)), 0.065, 0.016, "lantern_ring", "L5_Ozdoby", "metal", "gold", wt,
                         n=8, sides=3))
    for m in range(6):  # frame bars at the six corners
        a = math.radians(30 + 60 * m)
        d = Vector((math.cos(a), math.sin(a), 0.0)) * 0.30
        pts = [g0 + d * (0.28 / 0.30), g0 + d + Vector((0, 0, 0.28)), g0 + d * (0.28 / 0.30) + Vector((0, 0, 0.56))]
        pcs.append(Piece(f"lantern_bar_{m}", "L5_Ozdoby", "metal", "lantern_metal", wt,
                         rows=G.tube_rows(pts, 0.022, 3, closed_path=False), closed=True, uvmode="norm",
                         inside=g0 + Vector((0, 0, 0.28)), share="lantern_bar"))
    for p in pcs:  # the depth squashed round the lantern's axis
        for row in p.rows:
            for q in row:
                q.y = cy + (q.y - cy) * LANTERN_V5["depth"]
        if p.caps:
            p.caps = tuple(None if c is None else Vector((c.x, cy + (c.y - cy) * LANTERN_V5["depth"], c.z))
                           for c in p.caps)
        p.measure()
    # the chain from the ring up to a hook on the cape's edge (its top end goes with the torso, like the cape there)
    hook = edge_at(1.80) + Vector((0, 0.03, 0))

    def w_chain(q):
        k = ss(1.66, 1.80, q.z)
        return {"UpperTorso": k, wt: 1 - k} if k > 1e-3 else {wt: 1.0}
    pcs += chain_tube(ring_c + Vector((0, 0, 0.06)), hook, Vector((0.0, 0.02, 0.0)), "chain_lantern", "L5_Ozdoby",
                      w_chain, 0.014, 6)
    glow = g0 + Vector((0, 0, 0.28))
    glow.y = cy
    LANTERN_GLOW.append((glow, 24.0, wt))
    print(f"  lantern_back: axis x {ax:.3f}, centre y {cy:.3f}, glass {g0.z:.2f}..{r0.z:.2f}, hook {hook}")
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the half-cape over the left shoulder


def cape_cfg():
    if vb():
        return dict(rows=14, cols=17, hem_in=-0.78, hem_out=-0.40, phi_in=(118.0, 108.0), phi_out=(-52.0, 30.0),
                    folds=3.5, fold=0.075, flare=0.16, emblem=(0.36, 0.85, 0.86))
    if v4():  # to mid-calf on the inner (back) edge, a steep diagonal hem, flaring ~0.3 studs past the body
        return dict(rows=14, cols=19, hem_in=-1.40, hem_out=-0.72, phi_in=(112.0, 100.0), phi_out=(-52.0, 32.0),
                    folds=3.5, fold=0.10, flare=0.32, emblem=(0.5, 0.74, 0.86 * 1.95))
    if v2():  # v1a's cape lengthened to mid-thigh (v1b read better from behind), deeper folds, a wider hem
        return dict(rows=14, cols=19, hem_in=-0.62, hem_out=-0.34, phi_in=(118.0, 108.0), phi_out=(-52.0, 38.0),
                    folds=3.5, fold=0.085, flare=0.17, emblem=(0.62, 0.80, 0.86) if v3() else (0.47, 0.85, 0.86))
    return dict(rows=13, cols=17, hem_in=-0.42, hem_out=-0.22, phi_in=(118.0, 110.0), phi_out=(-52.0, 30.0),
                folds=3.5, fold=0.07, flare=0.14, emblem=(0.36, 0.95, 0.80))


CAPE_EMBLEM = [-0.4, 1.2, 0.56]
CAPE_CHAIN = [("Cape1", Vector((0.32, 0.56, 1.32)), Vector((0.32, 0.60, 0.62))),
              ("Cape2", Vector((0.32, 0.60, 0.62)), Vector((0.30, 0.64, 0.02))),
              ("Cape3", Vector((0.30, 0.64, 0.02)), Vector((0.28, 0.68, -0.60)))]
# v4: the cape to mid-calf needs a fourth segment (knee down)
CAPE_CHAIN_V4 = CAPE_CHAIN[:2] + [("Cape3", Vector((0.30, 0.64, 0.02)), Vector((0.28, 0.72, -0.66))),
                                  ("Cape4", Vector((0.28, 0.72, -0.66)), Vector((0.26, 0.80, -1.42)))]
CAPE_SWING_V4 = {"rest": (0.0, 0.0, 0.0, 0.0), "walk": (8.0, 6.0, 6.0, 7.0), "run": (22.0, 14.0, 12.0, 14.0)}


def cape_chain():
    return CAPE_CHAIN_V4 if v4() else CAPE_CHAIN


def cape_w(p):
    phi = math.degrees(math.atan2(p.y, p.x))
    z = p.z
    c1 = ss(1.42, 1.12, z)
    c2 = ss(0.72, 0.48, z)
    c3 = ss(0.12, -0.08, z)
    w = {"UpperTorso": 1 - c1, "Cape1": c1 - c2, "Cape2": c2 - c3, "Cape3": c3}
    if v4():
        c4 = ss(-0.56, -0.78, z)
        w = {"UpperTorso": 1 - c1, "Cape1": c1 - c2, "Cape2": c2 - c3, "Cape3": c3 - c4, "Cape4": c4}
    # the strip behind the left arm and the part over the shoulder go with the arm
    arm = 0.85 * ss(50.0, 20.0, phi) * ss(1.55, 1.25, z) * ss(0.30, 0.75, z)
    top = 0.55 * ss(0.74, 1.02, p.x) * ss(1.35, 1.55, z)
    k = max(arm, top)
    w = {b: v * (1 - k) for b, v in w.items() if v * (1 - k) > 1e-4}
    if k > 0:
        w["LeftUpperArm"] = k
    return w


def cape(body, under):
    cfg = cape_cfg()
    bvh = grid_bvh(under)
    R, C = cfg["rows"], cfg["cols"]
    fs = [0.0, 0.025, 0.06, 0.10, 0.15, 0.21, 0.29, 0.38, 0.48, 0.59, 0.71, 0.85, 1.0]
    if R != len(fs):
        fs = [0.0, 0.025, 0.06, 0.10, 0.15, 0.21, 0.28, 0.36, 0.45, 0.55, 0.66, 0.77, 0.88, 1.0]
    rows, cents = [], []

    def hull(phi, z):
        d = Vector((math.cos(phi), math.sin(phi), 0))
        best = 0.0
        for dz in (0.0, 0.06, 0.12):
            for dp in (-0.06, 0.0, 0.06):
                dd = Vector((math.cos(phi + dp), math.sin(phi + dp), 0))
                h = bvh.ray_cast(Vector((0, 0, z + dz)) + dd * 3.0, -dd, 3.0)
                if h[0] is not None:
                    best = max(best, Vector((h[0].x, h[0].y, 0)).length)
        del d
        return best if best > 0 else 0.5

    prev = None
    for j, f in enumerate(fs):
        row = []
        base = []
        for i in range(C):
            u = i / (C - 1)
            ph_in = lerp(cfg["phi_in"][0], cfg["phi_in"][1], ss(0, 1, f))
            ph_out = lerp(cfg["phi_out"][0], cfg["phi_out"][1], ss(0.0, 0.32, f))
            ph = math.radians(lerp(ph_in, ph_out, u))
            # the top edge: high at the nape, down over the shoulder to the brooch on the collarbone
            z_top = interp(u, [0.0, 0.45, 0.75, 1.0], [1.90, 1.86, 1.78, 1.64])
            z_hem = lerp(cfg["hem_in"], cfg["hem_out"], u ** 1.3)
            z = lerp(z_top, z_hem, f)
            r = hull(ph, z) + 0.035 + 0.02 * f
            if prev is not None:  # hangs from the shoulder blades instead of following the waist in
                r = max(r, prev[i] - 0.22 * (rows[-1][i].z - z))
            base.append(r)
            fold = math.cos(2 * math.pi * cfg["folds"] * (u - 0.1))
            ro = r + cfg["flare"] * f ** 1.2 + cfg["fold"] * (0.5 + 0.5 * fold) * f ** 1.1
            if j == len(fs) - 1:
                z -= 0.03 * math.sin(11.3 * i + 0.4)
            row.append(Vector((math.cos(ph) * ro, math.sin(ph) * ro, z)))
        prev = base
        rows.append(row)
        cents.append(Vector((0, 0, row[C // 2].z)))
    rows.reverse()  # hem first
    F = [[math.cos(2 * math.pi * cfg["folds"] * (i / (C - 1) - 0.1)) * ss(0.0, 0.6, 1 - j / (R - 1))
          for i in range(C)] for j in range(len(rows))]
    # where the big lantern goes on the cape (su, sv in the piece's atlas coordinates): column u ~ emblem[0],
    # height z ~ emblem[1]
    eu, ez, eh = cfg["emblem"]
    i = int(round(eu * (C - 1)))
    zc = [row[i].z for row in rows]
    j = min(range(len(rows)), key=lambda k: abs(zc[k] - ez))
    p0 = Piece("tmp", "x", "velvet", "cape", cape_w, rows=rows, closed=False)
    if v4():
        p0.vrow = True
    su = p0.row_cum[j][i] - p0.row_len[j] / 2
    if v4():  # centred between the turned-back linings, as big as fits between them (rays may touch the cord)
        su = -0.07  # a touch toward the spine, where the cape faces the camera (not round the shoulder blade)
        zc_ = zc[j]
        while eh > 0.6:  # the gold ring (0.74 h across) must sit between the turned-back linings on every row
            rr = 0.37 * eh
            ok = all(2 * math.sqrt(max(0.0, rr * rr - (zc[k] - zc_) ** 2)) <=
                     p0.row_len[k] - 2 * (0.22 + abs(su)) for k in range(len(rows)))
            if ok:
                break
            eh *= 0.98
        print(f"  cape emblem: row length {p0.row_len[j]:.3f}, emblem {eh:.3f} studs")
    sv = G.grid_v(p0, j, i) * p0.H
    CAPE_EMBLEM[:] = [su, sv, eh]
    if v4():
        CAPE_EMBLEM.append(emblem_line(p0, j, su))
    p = Piece("cape", "L5_Peleryna", "velvet", "cape", cape_w, rows=rows, closed=False, fold=F,
              inside=Vector((0.2, 0.0, 0.8)),
              double={"thick": 0.02, "style": "cape_lining", "slot": "velvet", "density": 0.5})
    if v4():
        p.vrow = True
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperLeg",
                              "RightLowerLeg", "LeftUpperLeg"))
    print("  cape: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                   lambda q: Vector((q.x * 0.3, 1.0, 0.0)).normalized(), reach=0.2,
                                                   tol=0.01))
    p.measure()
    out = [p]
    if v2():  # a gold fringe hanging from the hem (a two-row strip, lines painted)
        hem = p.rows[0]
        top = [q + Vector((q.x, q.y, 0)).normalized() * 0.004 + Vector((0, 0, 0.012)) for q in hem]
        bot = [q + Vector((q.x, q.y, 0)).normalized() * 0.018 - Vector((0, 0, 0.075)) for q in hem]
        out.append(Piece("cape_fringe", "L5_Peleryna", "thread", "fringe", cape_w, rows=[bot, top], closed=False,
                         inside=Vector((0.2, 0.0, -0.3)),
                         double={"thick": 0.006, "style": "fringe", "slot": "thread", "density": 0.6}))
    return out, rows


def emblem_line(p, j0, su0):
    """v4: the cape's rows get longer toward the top (they wrap round the shoulder) and every atlas row is centred,
    so a vertical line on the back (one angle round the body) drifts sideways in the tile, and an emblem painted
    upright there stands tilted on the back. Returns that line through the emblem's centre as [(sv, su)] per row;
    the painter shifts every tile row by it (the emblem stands upright on the body)."""
    def at(j, su):
        cum, L = p.row_cum[j], p.row_len[j]
        t = min(max(su + L / 2, 0.0), L - 1e-6)
        i = max(k for k in range(len(cum) - 1) if cum[k] <= t)
        f = (t - cum[i]) / max(1e-6, cum[i + 1] - cum[i])
        q = p.rows[j][i].lerp(p.rows[j][i + 1], f)
        v = lerp(G.grid_v(p, j, i), G.grid_v(p, j, i + 1), f) * p.H
        return math.atan2(q.y, q.x), v

    phi0 = at(j0, su0)[0]
    out = []
    for j in range(len(p.rows)):
        lo, hi = -p.row_len[j] / 2, p.row_len[j] / 2
        for _ in range(40):  # phi falls from the inner edge (su -) to the outer edge (su +)
            mid = (lo + hi) / 2
            if at(j, mid)[0] > phi0:
                lo = mid
            else:
                hi = mid
        su = (lo + hi) / 2
        out.append((at(j, su)[1], su))
    return out


def brooch_and_chain(cape_rows):
    """A lantern brooch where the cape's front corner sits on the left collarbone, a gold chain across the chest
    to a rosette on the right; the order's medal hangs from the chain's lowest point."""
    pcs = []
    top = cape_rows[-1]
    corner = top[-1]
    n = Vector((corner.x * 0.3, -1.0, 0.25)).normalized()
    bc = corner + n * 0.02 + Vector((0, 0, -0.04))
    pcs.append(disc_grid(bc, n, Z, 0.10, "brooch", "L5_Peleryna", "metal", "medal", "UpperTorso", rows=6, cols=7,
                         dome=0.03, thick=0.02, lining="gold", lslot="metal"))
    pcs.append(ring_tube(bc + n * 0.006, n, 0.105, 0.016, "brooch_ring", "L5_Peleryna", "metal", "gold",
                         "UpperTorso", n=12, sides=4))
    rc = Vector((-0.44, -0.40, 1.64))
    if vb():
        rc = Vector((-0.44, -0.44, 1.64))
    rn = Vector((-0.2, -1, 0.2)).normalized()
    pcs.append(disc_grid(rc, rn, Z, 0.055, "rosette", "L5_Ozdoby", "metal", "gold", "UpperTorso", rows=4, cols=5,
                         dome=0.02, thick=0.015, lining="gold", lslot="metal"))
    low = Vector((0.0, -0.53 if not vb() else -0.58, 1.56))
    pcs += chain_tube(bc + Vector((-0.06, -0.01, -0.02)), low, Vector((0, -0.01, -0.02)), "chain_capeL",
                      "L5_Ozdoby", "UpperTorso", 0.012, 8)
    pcs += chain_tube(low, rc + Vector((0.04, -0.01, -0.01)), Vector((0, -0.01, -0.02)), "chain_capeR",
                      "L5_Ozdoby", "UpperTorso", 0.012, 8)
    # the medal: a navy enamel disc with a gold lantern, a gold rim, hanging from a ring
    mc = low + Vector((0, -0.02, -0.14))
    mn = Vector((0, -1, 0.1)).normalized()
    pcs.append(disc_grid(mc, mn, Z, 0.11, "medal", "L5_Ozdoby", "enamel", "medal", "UpperTorso", rows=7, cols=7,
                         dome=0.02, thick=0.02, lining="gold", lslot="metal"))
    pcs.append(ring_tube(mc + mn * 0.006, mn, 0.115, 0.018, "medal_rim", "L5_Ozdoby", "metal", "gold_l",
                         "UpperTorso", n=14, sides=4))
    pcs.append(ring_tube(low + Vector((0, -0.01, -0.03)), Vector((1, 0, 0)), 0.03, 0.009, "medal_bail",
                         "L5_Ozdoby", "metal", "gold_l", "UpperTorso", n=8, sides=3))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# outfit


def outfit(variant, body):
    K.add_cape_bones(body, cape_chain())
    pcs = []
    sl = mail_sleeves(body)
    pcs += sl
    pcs += mail_skirt(body)
    pcs += chausses(body)
    tb = tabard(body)
    pcs += tb
    under_cape = list(tb)
    if v4():
        bk = backplate_v4(body)
        pcs.append(bk)
        under_cape.append(bk)
    if vb():
        bp = breastplate(body)
        pcs += bp
        under_cape += bp
    gg = gorget(body)
    pcs += gg
    pr = pauldron(body, -1.0, 1.0, 3, "R")
    pcs += pr
    if vb() or v3():  # v3: a small one (cop + 2 lames) under the cape, so the arm is not a bare mail tube in front
        pl = pauldron(body, 1.0, 0.82, 2, "L") if vb() else pauldron(body, 1.0, 0.80, 2, "L", "pauldron_small")
        pcs += pl
        under_cape += pl
    pcs += arm_plates(body)
    pcs += leg_plates(body)
    pcs += sabatons(body)
    bl = belt(body)
    pcs += bl
    under_cape += [p for p in gg] + [p for p in sl if p.name.endswith("Left")] + [p for p in bl if p.name == "belt"]
    cp, crows = cape(body, [p for p in under_cape if p.kind == "grid"])
    pcs += cp
    if v5():
        pcs += lantern_back(cp[0], [p for p in pcs if p.name == "backplate" or p.name.startswith("gorget")])
    pcs += brooch_and_chain(crows)
    return pcs


TITLES = {
    "v5": "Rycerz Zmierzchu v5 - latarnia 1.6x na lancuchu u krawedzi peleryny (lopatka), zloty sygnet latarni "
          "zamiast dysku, naramiennik z 3 plyt, zwezone nagolenniki i rekawice, nierowne zeby tabardu, AO kolczugi",
    "v4": "Rycerz Zmierzchu v4 - stalowy naplecznik, jasna podszewka peleryny, peleryna do polowy lydki, swiecaca "
          "latarnia na plecach, zebaty dol tabardu, zuzycie",
    "v3": "Rycerz Zmierzchu v3 - ciemniejsza peleryna z wywinieta podszewka, tabard wciety w pasie z dwoma polami, "
          "maly naramiennik pod peleryna, wieksza latarnia, ciagly filigran",
    "v2": "Rycerz Zmierzchu v2 - v1a + dluzsza polpeleryna z latarnia i zlota fredzla, fartuch kolczy w rozcieciach, "
          "wieksza latarnia przy pasie",
    "v1a": "Rycerz Zmierzchu v1a - dlugi tabard z latarnia, polpeleryna do bioder, jeden naramiennik",
    "v1b": "Rycerz Zmierzchu v1b - napiersnik ze zlota latarnia, tabard od pasa, dluzsza polpeleryna, dwa naramienniki",
}

LAYER_NAMES = {"L1_Kolczuga": "kolczuga: rekawy, fartuch kolczy, nogawice (stal kolcza)",
               "L2_Tabard": "tabard (welna granatowa, lamowka ze zlota nicia)",
               "L3_Plyty": "plyty tulowia (stal, zlote obrzeza i filigran): obojczyk, naramiennik(i), v1b napiersnik",
               "L3_Rece": "plyty rak: nalokietniki, karwasze, rekawice z oslona kciuka",
               "L4_Pas": "pas (skora, zlota klamra, cwieki) + latarnia zakonu (szklo, mosiadz)",
               "L5_Peleryna": "polpeleryna (aksamit, podszewka jedwab) + zapinka-latarnia",
               "L5_Ozdoby": "medal zakonu na lancuchu, rozeta",
               "L6_Buty": "nakolanniki, nagolenniki, trzewiki plytowe (stal)"}


def tabard_widths(objs):
    """The tabard alone, front silhouette in rest: full width (studs) at the chest row (z 1.26), the waist row (z 0.62,
    above the belt) and the hem (z -1.02)."""
    out = {"piers": 0.0, "talia": 0.0, "dol": 0.0}
    rows = {"piers": 1.26, "talia": 0.62, "dol": -1.02}
    for ob in objs:
        if ob.name != "L2_Tabard":
            continue
        for v in ob.data.vertices:
            q = ob.matrix_world @ v.co
            for k, z in rows.items():
                if abs(q.z - z) < 0.03 and q.y < 0.1:
                    out[k] = max(out[k], abs(q.x))
    return {k: round(2 * v, 3) for k, v in out.items()}


FLAT_AO_STYLES = ("mail", "mail_sleeve", "mail_leg", "mail_sleeve_L", "mail_sleeve_R", "mail_leg_L", "mail_leg_R", "tabard_front", "tabard_back", "tabard_flap",
                  "tabard_back_skirt")


def flatten_ao(pcs, shade):
    """v3: the baked AO on the mail (sleeves, skirt, chausses), the tabard, the cape and the plates left round /
    triangular dark blots where the arms, legs and head crossed the bake; there each tile row (one height on the
    piece) takes its row's upper median, so the shade only changes with height: an even shadow in the recesses
    (under the belt, under each plate's edge), no blots. On the plates that profile is deepened (^1.35: recesses
    ~1 tone darker)."""
    done = set()
    for p in pcs:
        for rect, stname in ((p.rect, p.style), (p.rect_in, (p.double or {}).get("style"))):
            if rect is None or tuple(rect) in done:
                continue
            done.add(tuple(rect))
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 3), y + h + 3), slice(max(0, x - 3), x + w + 3))
            sub = shade[sl]
            if stname is None:
                continue
            steel = p.slot == "steel" and stname not in ("steel_in",)
            if stname in FLAT_AO_STYLES or stname in ("mail_in", "cape") or steel:
                prof = np.percentile(sub, 60 if steel else 70, axis=1)
                prof = K.blur(np.repeat(prof[:, None], 3, axis=1), 2.0)[:, 1]
                prof = np.clip(prof, 0.62 if steel else 0.70, 1.0)
                if steel:  # recesses ~1 tone darker on the plates
                    prof = prof ** 1.35
                shade[sl] = prof[:, None] * np.ones_like(sub)


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    K.CAPE_SWING.update(CAPE_SWING_V4 if v4() else {"rest": (0.0, 0.0, 0.0), "walk": (8.0, 6.0, 6.0),
                                                     "run": (22.0, 14.0, 12.0)})
    K.SLOT_PROPS["steel"] = (0.56 if v3() else 0.36, 0.95, 0.0, 0.0)  # v3: plates 0.2 rougher
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    sty = styles(variant)
    K.CFG.update({"bg": NAVY, "glow": list(LANTERN_GLOW), "shadow_prefixes": ("chain_",), "shadow_rims": (),
                  "receivers": ("L2_Tabard", "L3_Plyty"),
                  "title_roblox": f"Rycerz Zmierzchu {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, "
                                  "bez swiatla latarni"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    density = G.pack(pcs, ATLAS, mode="guillotine")
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    mx = albedo.max(axis=2, keepdims=True)
    albedo = albedo * np.where(mx > 0.94, (0.94 + (mx - 0.94) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"rz_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"rz_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"rz_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"rz_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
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
    K.bake_ao(objs, ao_img, 8 if fast else 24)
    ao = K.read_image(ao_img)[..., 0]
    covered = ao < 0.999
    aoa = np.where(covered, ao, 1.0)
    shade = 0.42 + 0.58 * np.clip(K.blur(aoa, 1.2), 0, 1) ** 0.9
    for p in pcs:  # the linings: a light AO only (no grey hole inside the cape / tabard)
        if p.double and p.rect_in is not None and p.double.get("style") in ("cape_lining", "tabard_lining"):
            x, y, w, h = [int(v) for v in p.rect_in]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = 0.80 + 0.20 * np.clip(K.blur(aoa, 3.0), 0, 1)[sl]
    if v3():
        flatten_ao(pcs, shade)
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"rz_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    glb = os.path.join(out, f"{variant}_rycerz_zmierzchu.glb")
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
              "atlas_use": round(used / float(ATLAS * ATLAS), 3), "widths": K.silhouette_widths(objs),
              "widths_tabard": tabard_widths(objs)}
    if os.path.exists(empath):
        os.remove(empath)
    if check:
        result["clip"] = sum(result_clip.values())
        result["clip_by_pose"] = {pose: sum(v for k, v in result_clip.items() if k[0] == pose)
                                  for pose in ("rest", "walk", "run")}
        result["clip_pieces"] = {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in
                                 sorted(result_clip.items(), key=lambda kv: -kv[1])}
    if render:
        only = os.environ.get("RZ_ONLY", "sheet,close,player,front,roblox").split(",")
        if "sheet" in only:
            result["sheet"] = K.sheet_render(body, out, f"{variant}_widoki.png", TITLES.get(variant, variant))
        if "close" in only:
            result["close"] = K.closeup_render(out, f"{variant}_zblizenie.png")
        if "player" in only:
            result["player"] = K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                                               "kamera gracza: zza plecow, 35 st., 35 studow, chod")
        if "front" in only:
            result["player_front"] = K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0,
                                                     "kamera gracza: z przodu, 35 st., 35 studow, chod")
        if "roblox" in only:
            result["roblox"] = K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def measurements(variant, r):
    def count(prefixes):
        return sum(1 for n in r["pieces"] if n.startswith(prefixes))
    return {
        "rzecz": "postac.rycerz_zmierzchu", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"],
        "limity": {"stroj": 12000, "stroj_brief": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000,
        "warstwy": dict(LAYER_NAMES, **({
            "L4_Pas": "pas (skora, zlota klamra, cwieki, koniec pasa)",
            "L5_Ozdoby": "medal zakonu na lancuchu, rozeta, latarnia zakonu na lancuchu u krawedzi peleryny "
                         "(sztywna na Cape1)"} if variant == "v5" else {})),
        "warstwy_eksport": "kazda warstwa to osobny obiekt w GLB i osobne akcesorium warstwowe: L3_Plyty (tulow, "
                           "naramienniki) i L3_Rece (nalokietniki, karwasze, rekawice) sa rozdzielone jawnie, kazda "
                           "<= 4000",
        "materialy": {"stal plyt (szczotkowana, zlote obrzeza i filigran)": STEEL, "kolczuga (malowane kolka + "
                      "normal)": MAIL, "welna tabardu / aksamit peleryny": NAVY, "zloto (filigran, klamra, medal, "
                      "zapinka)": GOLD, "skora (pas)": LEATHER, "jedwab podszewki peleryny": DUSK,
                      "szklo latarni (cieply akcent)": FLAME,
                      **({"aksamit peleryny (v3+)": CAPE_V3, "podszewka peleryny v4 (jasna, wywinieta 0.26)": LINING_V4,
                          "naplecznik v4 (stal)": "#9AA0A6"} if variant in ("v4", "v5") else {}),
                      **({"podszewka peleryny v5 (cien faldow)": LINING_V5, "szklo latarni v5 (jasny rdzen)": GLASS_V5}
                         if variant == "v5" else {})},
        "akcesoria": {"latarnia zakonu na lancuchu": 1, "medal zakonu (emalia + zloto)": 1,
                      "zapinka-latarnia peleryny": 1, "lancuch przez piers": 2, "rozeta": 1,
                      "klamra pasa z latarnia": 1, "cwieki pasa": count(("stud_",)),
                      "koniec pasa ze zlotym okuciem": 1},
        "kosci_peleryny": [b[0] for b in cape_chain()],
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak (Roblox: kolor, normal, MR)",
                     "wykorzystanie_atlasu": r.get("atlas_use")},
        "szerokosci_studs": r["widths"],
        "szerokosci_tabardu_studs": r["widths_tabard"],
        "uwaga_szerokosci": "szerokosci_studs mierza caly stroj z rekami (talia 0.40-0.60 = rekawy i karwasze przy "
                            "osi ramion ciala x 0.955); szerokosci_tabardu_studs = sam tabard",
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz 0.012 "
                                "studa), pozy rest, walk i run (udo +-46, kolano 62), peleryna z wychyleniem "
                                + ("segmentow Cape1..4 (chod 8/6/6/7 st., bieg 22/14/12/14 st.)" if variant in ("v4", "v5")
                                   else "segmentow Cape1..3 (chod 8/6/6 st., bieg 22/14/12 st.)"),
                      "rest": r.get("clip_by_pose", {}).get("rest"), "walk": r.get("clip_by_pose", {}).get("walk"),
                      "run": r.get("clip_by_pose", {}).get("run"), "elementy": r.get("clip_pieces", {})},
    }


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v5")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    templates = args.templates.rstrip("/") + "/"
    vs = ["v1a", "v1b"] if args.variant == "both" else [args.variant]
    for v in vs:
        r = build_variant(v, templates, args.out, render=not args.no_render, fast=args.fast)
        print(v, {k: r[k] for k in r if k not in ("pieces", "clip_pieces")})
        with open(os.path.join(args.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
