"""Outfit "Żelazny Lord" (postac.zelazny_lord): the Warrior's most expensive outfit, a dark lord in blackened plate,
on body B v3 (tools/postac/cialo_b.py: chest 1.65, shoulders 1.69, arm axis x 0.955, ankle -1.95, soles -2.223).

Brief (Producent, R05): the signature is blackened plates with spikes on the collarbones / shoulders and a tattered
cape. Small things: chains, rivets, a horned helm (a rigid head ornament, removable in the wardrobe: its own layer
L7_Helm that can be left out), plate vambraces, a belt with a heavy buckle, tassets, mail in the gaps, sabatons.
Palette: blackened iron (oxidised, worn bright edges, dark graphite with a cool sheen, not a black blot), a deep dusk
burgundy on the cape / cloth, one warm accent (old brass). Must differ from the Dusk Knight (navy, steel, gold,
lantern), the Gate Warden (red, quilting) and the Northern Mercenary (fur, wolf): a menacing lord, a sharp silhouette.
Critics' lessons (R04): the signature reads from BEHIND in the 1x player camera; no even rows of identical elements
(spikes, rivets, teeth vary in size and spacing); no arm tubes, no box torso (A shape, waist); the cape's hem torn
unevenly, not teeth of one size; max 3 colours + metal; horns near the head = a hair collision risk.

Tooling taken over from Rycerz Zmierzchu v5 (zespol/postac/rycerz_zmierzchu-v5, itself from Kapłan Świtu v4):
painter, skinning, push_out_body, the clipping test, guillotine packing, cape bone chain, renders. The inherited
garment code runs in its "v5" mode (the predicates below are fixed); ZL variants are VARIANT v1a / v1b / v2.

Layers (separate objects, each a future layered accessory; one 1024 atlas + normal + MR 512):
  L1_Kolczuga      dark mail: sleeves, a hauberk body (shows in the armpit gaps), skirt to the knee, chausses
  L2_Szata         burgundy wool: front skirt flaps (v1b: a narrow front banner) and the back skirt, torn hems
  L3_Napiersnik    the cuirass: breastplate (keel, flutes, etched crown), backplate, two faulds, gorget, collarbone
                   spikes
  L3_Naramienniki  both pauldrons (three overlapping plates + lames), spikes of uneven size with brass collars
  L3_Rece          couters with a spike, vambraces, gauntlets
  L4_Pas           heavy belt, brass buckle with a crown, uneven studs, tassets (two lames per thigh), hip chain
  L5_Peleryna      the full tattered cape (Cape1..Cape4 bones), a dark crown-and-sword sigil with brass outline
  L5_Ozdoby        two uneven chains across the chest between brass bosses
  L6_Buty          poleyns with a spike, greaves, sabatons
  L7_Helm          horned iron crown-helm (open face): rigid on Head, optional in the wardrobe

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/zelazny_lord.py --templates DIR --out DIR
     [--variant v1a|v1b|v2] [--no-render] [--fast]   (ZL_ONLY=sheet,close,player,front,roblox picks renders)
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
import zelazny_lord_geo as G  # noqa: E402
import zelazny_lord_paint as P  # noqa: E402
import zelazny_lord_kit as K  # noqa: E402
from zelazny_lord_geo import Piece, X, Y, Z, ss, interp, lerp  # noqa: E402,F401
from zelazny_lord_kit import (w_trunk, w_arm, w_leg, w_foot, w_fixed, head_bvh,  # noqa: E402,F401
                              fold_rows, grid_bvh, hull_radius, push_out_head)

ATLAS = K.ATLAS
VARIANT = "v1a"
for _s, _p in (("steel", (0.46, 0.92, 0.0, 0.0)), ("mail", (0.55, 0.85, 0.0, 0.0)), ("wool", (0.9, 0.0, 0.35, 0.0)),
               ("horn", (0.55, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
K.SLOT_PROPS["metal"] = (0.40, 0.90, 0.0, 0.0)  # old brass
K.SLOT_PROPS["velvet"] = (0.88, 0.0, 0.5, 0.0)  # the cape's heavy wool

# the inherited Rycerz palette (default arguments of the shared painter layers)
NAVY, NAVY_L, NAVY_D, DUSK = "#1E2A44", "#2A3A5C", "#141C30", "#2F4652"
STEEL, STEEL_D, MAIL = "#8C9298", "#5E656D", "#98A0A8"
GOLD, GOLD_L, GOLD_D, BRASS, FLAME = "#C9A24E", "#E8C978", "#7A5C2C", "#B08A4A", "#FFB35C"
LEATHER, LEATHER_D = "#4A3326", "#2E2019"

# Żelazny Lord palette: blackened iron + dark mail (metal), burgundy, dark leather / horn, old brass (warm accent)
IRON = "#4A4F57"  # blackened iron: dark graphite, a cool sheen (not black)
IRON_D = "#2C3036"
IRON_EDGE = "#9097A0"  # worn bright edges
MAIL_D = "#6A7078"
BURG = "#5E1B26"  # deep dusk burgundy
BURG_L = "#7A2632"
BURG_D = "#3A0F17"
LINING = "#2C0D13"
LEATHER_Z = "#2E241F"
LEATHER_ZD = "#1C1613"
BRASS_O = "#A07C3E"  # old brass
BRASS_OL = "#C9A866"
BRASS_OD = "#5E4522"
HORN = "#2A2420"
HORN_TIP = "#8F8577"


def vb():
    return False


def v2():
    return True


def v3():
    return True


def v4():
    return True


def v5():
    return True


def zb():
    """The v1b variant ("Zdobywca"): asymmetric pauldrons, a front banner instead of flaps, a knee-length cape."""
    return VARIANT == "v1b"


def zv2():
    return VARIANT in ("v2", "v3")


def zv3():
    return VARIANT == "v3"


# ---------------------------------------------------------------------------------------------------------------
# weights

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
        prof = [(0.42, 0.220), (0.60, 0.228), (0.80, 0.234), (0.96, 0.238), (1.12, 0.240), (1.26, 0.240)]
        c = [Vector((sx * 0.957, 0.0, z)) for z, _ in prof]
        rows = [G.ring(cc, r, r * 0.97, 2.1, 10) for cc, (z, r) in zip(c, prof)]
        amps = [0.006, 0.010, 0.012, 0.008, 0.004, 0.0]
        # a rounded shoulder (Kapłan v4): the rows above the armpit follow an ellipse, the inner wall stays low
        for z in (1.36, 1.44, 1.51, 1.56):
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.30) / 0.30) ** 2))
            outer = 0.90 + 0.26 * e
            inner = interp(z, [1.36, 1.44, 1.51, 1.56], [0.74, 0.76, 0.78, 0.80])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.25 * e + 0.01, 2.1, 10))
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
    C = 18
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
              closed=True, fold=F, inside=Vector((0, 0, 0)))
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
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 8) for z, a, b, cy in prof]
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
        rows = [G.ring(Vector((0, 0.008, z)), a, b, 2.25, 16) for z, a, b in L]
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
        rows = [G.ring(Vector((c.x, -0.005, z)), r, r * 1.04, 2.3, 12) for z, r in prof]
        pcs.append(Piece("vambrace_" + side, "L3_Rece", "steel", "vambrace", side + "LowerArm", rows=rows,
                         closed=True, inside=Vector((c.x, 0, 0.4))))
        # couter: a cop on the elbow's back and outside, a fan wing
        ce = Vector((sx * 1.02, 0.12, 0.80))
        nrm = Vector((sx * 0.7, 0.7, 0.0)).normalized()
        rows = G.lathe(ce, nrm, [(0.17, -0.02), (0.16, 0.03), (0.11, 0.075), (0.05, 0.10)], 10)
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
        rows = [G.ring(Vector((c.x, cy, z)), a, b, 2.4, 12) for z, a, b, cy in prof]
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
        rows = [G.ring(Vector((x, cy, z)), a, b, 2.2, 12) for z, a, b, cy in prof]
        # a ridge down the shin
        for row in rows:
            for i, q in enumerate(row):
                ang = math.atan2(q.y - 0.02, q.x - x)
                q.y -= 0.03 * math.exp(-((ang + math.pi / 2) / 0.35) ** 2)
        p = Piece("greave_" + side, "L6_Buty", "steel", "greave", side + "LowerLeg", rows=rows, closed=True,
                  inside=Vector((x, 0.02, -1.4)))
        pcs.append(p)
        # poleyn: a cop on the knee with a heart-shaped side wing
        ck = Vector((x, -0.245, -1.02))
        rows = G.lathe(ck, Vector((0, -1, 0.0)), [(0.205, -0.03), (0.196, 0.03), (0.15, 0.085), (0.08, 0.115)], 12)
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



# ---------------------------------------------------------------------------------------------------------------
# Żelazny Lord painter layers


def nss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def draw_crown(d, x, y, w, h, fill, outline=None, lw=1, tips=(0.62, 0.86, 1.0, 0.78, 0.55)):
    """A spiked iron crown: a band (lower 32%) and len(tips) points of uneven height (fractions of h), the middle
    one tallest; the points' widths vary a little too."""
    band = h * 0.32
    n = len(tips)
    pts = [(x - w / 2, y + h / 2), (x + w / 2, y + h / 2), (x + w / 2, y + h / 2 - band)]
    for k in range(n - 1, -1, -1):
        cx = x - w / 2 + w * (k + 0.5) / n
        hw = w / n * (0.46 + 0.08 * ((k * 7) % 3) / 2)
        pts += [(cx + hw, y + h / 2 - band), (cx + hw * 0.18, y + h / 2 - h * tips[k]),
                (cx - hw * 0.18, y + h / 2 - h * tips[k]), (cx - hw, y + h / 2 - band)]
    pts.append((x - w / 2, y + h / 2 - band))
    d.polygon(pts, fill=fill, outline=outline)
    if outline is not None and lw > 1:
        d.line(pts + [pts[0]], fill=outline, width=lw)
    return pts


def lay_crown_rel(h_frac=0.62, col="#1A1C20", line=BRASS_OD):
    """A small crown centred on a plate (buckle, boss)."""
    def f(cv):
        x, y = cv.px(0.0, cv.H * 0.5)
        hh = h_frac * cv.H * cv.ppu

        def draw(d):
            draw_crown(d, x, y, hh * 1.25, hh, P.rgb8(P.hexf(col)), P.rgb8(P.hexf(line)), max(1, int(hh * 0.06)))
        cv.overlay(draw, relief=0.8)
    return f


def lay_sigil(su, sv, h, line=None, dark="#1B1C20", brass=BRASS_OL):
    """The cape's back sigil, the signature from behind: a spiked crown over a downward sword, embroidered in near
    black thread with an old-brass outline (no disc: nothing like a halo). Mapped upright into the tile along
    `line` (emblem_line) like the Rycerz signet."""
    def f(cv):
        Hp = h * cv.ppu
        N = int(Hp * 1.1) + 8
        c = N / 2.0
        lay = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        dk = P.rgb8(P.hexf(dark)) + (255,)
        br = P.rgb8(P.hexf(brass)) + (255,)
        sh = (20, 6, 10, 150)
        lw = max(2, int(Hp * (0.032 if zv3() else 0.022)))
        for o, fill, outl in ((max(2, Hp * 0.014), sh, sh), (0, dk, br)):
            # the sword: pommel, grip, cross-guard, a long tapering blade pointing down
            sx, top = c + o, c - Hp * 0.10 + o
            d.ellipse((sx - Hp * 0.05, top - Hp * 0.05, sx + Hp * 0.05, top + Hp * 0.05), fill=fill, outline=outl,
                      width=lw)
            d.rectangle((sx - Hp * 0.025, top + Hp * 0.04, sx + Hp * 0.025, top + Hp * 0.15), fill=fill, outline=outl,
                        width=max(1, lw - 1))
            d.polygon([(sx - Hp * 0.20, top + Hp * 0.15), (sx + Hp * 0.20, top + Hp * 0.15),
                       (sx + Hp * 0.16, top + Hp * 0.20), (sx - Hp * 0.16, top + Hp * 0.20)], fill=fill, outline=outl)
            d.line([(sx - Hp * 0.20, top + Hp * 0.15), (sx + Hp * 0.20, top + Hp * 0.15),
                    (sx + Hp * 0.16, top + Hp * 0.20), (sx - Hp * 0.16, top + Hp * 0.20),
                    (sx - Hp * 0.20, top + Hp * 0.15)], fill=outl, width=lw)
            blade = [(sx - Hp * 0.055, top + Hp * 0.20), (sx + Hp * 0.055, top + Hp * 0.20),
                     (sx + Hp * 0.035, top + Hp * 0.56), (sx, top + Hp * 0.62), (sx - Hp * 0.035, top + Hp * 0.56)]
            d.polygon(blade, fill=fill, outline=outl)
            d.line(blade + [blade[0]], fill=outl, width=lw)
            # the crown over the pommel (v3: old brass, the warm accent seen from behind)
            cf = fill if (o or not zv3()) else P.rgb8(P.hexf(BRASS_O)) + (255,)
            co = outl if (o or not zv3()) else P.rgb8(P.hexf(BRASS_OD)) + (255,)
            draw_crown(d, c + o, c - Hp * 0.30 + o, Hp * 0.56, Hp * 0.34, cf, co, lw)
        d.line([(c, c - Hp * 0.10 + Hp * 0.22), (c, c - Hp * 0.10 + Hp * 0.55)], fill=br, width=max(1, lw // 2))
        em = np.asarray(lay, dtype=np.float32) / 255.0
        smp, bx, by = map_upright(cv, em, su, sv, line)
        al = smp[..., 3:4]
        cv.img = cv.img * (1 - al) + smp[..., :3] * al
        cv.hgt = np.maximum(cv.hgt, al[..., 0] * 0.7)
    return f


def lay_rivets(where="edges", offset=0.05, spacing=0.11, jitter=0.6, size=(0.010, 0.024), col=IRON_EDGE, seed=1,
               skip=0.22):
    """Domed rivets along an edge with uneven spacing and size (no even rows): where "edges" / "bottom" / "top",
    offset studs in from it; some are missing (skip), a few are brass."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            pts = []
            if where in ("bottom", "top"):
                sv = offset if where == "bottom" else cv.H - offset
                half = cv.half_at(sv)
                t = -half + spacing * r.uniform(0.3, 0.8)
                while t < half - 0.02:
                    pts.append((t, sv + r.uniform(-0.008, 0.008)))
                    t += spacing * (1 + r.uniform(-jitter, jitter))
            else:
                if cv.closed:
                    return
                for side in (-1, 1):
                    t = spacing * r.uniform(0.3, 0.8)
                    while t < cv.H - 0.03:
                        pts.append((side * (cv.half_at(t) - offset), t))
                        t += spacing * (1 + r.uniform(-jitter, jitter))
            for su, sv in pts:
                if r.random() < skip:
                    continue
                x, y = cv.px(su, sv)
                rr = r.uniform(*size) * cv.ppu
                c = P.hexf(BRASS_O if r.random() < 0.12 else col)
                d.ellipse((x - rr * 1.25, y - rr * 1.05, x + rr * 1.25, y + rr * 1.45), fill=(12, 12, 14))
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=P.rgb8(c * 0.75))
                d.ellipse((x - rr * 0.55, y - rr * 0.65, x + rr * 0.25, y + rr * 0.15), fill=P.rgb8(np.clip(c * 1.25, 0, 1)))
        cv.overlay(draw, relief=0.7)
    return f


def lay_oxidation(seed=3, amount=0.22):
    """Blackened iron is not one flat colour: soft patches of brown oxide and blue-grey temper colour, darker and
    browner low down, rubbed lighter spots high up."""
    def f(cv):
        rg = np.random.default_rng(seed)
        n1 = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.22), rg)
        n2 = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.08), rg)
        brown = np.clip(n1 - 0.15, 0, 1) * amount * (0.6 + 0.6 * np.clip(1 - cv.V, 0, 1))
        blue = np.clip(-n1 - 0.25, 0, 1) * amount * 0.9
        cv.img = cv.img * (1 - brown[..., None]) + P.hexf("#5A4232")[None, None, :] * brown[..., None]
        cv.img = cv.img * (1 - blue[..., None]) + P.hexf("#46536A")[None, None, :] * blue[..., None]
        rub = np.clip((n2 - 0.55) * 3, 0, 1) * np.clip(cv.V, 0, 1) * 0.16
        cv.img = cv.img * (1 + rub[..., None])
    return f


def lay_keel(width=0.05, amount=0.22):
    """A breastplate's central keel: a lit ridge down the middle with a shaded flank either side."""
    def f(cv):
        d = cv.su
        ridge = np.exp(-(d / (width * 0.45)) ** 2)
        flank = np.exp(-((np.abs(d) - width) / (width * 0.7)) ** 2)
        k = nss(0.2, 0.5, cv.V)
        cv.mul(1 + amount * ridge * k - amount * 0.5 * flank * k)
        cv.hgt = np.maximum(cv.hgt, ridge * 0.6 * k)
    return f


def lay_flutes(n=5, seed=5, amount=0.18, top=0.85, bottom=0.10):
    """Fluted plate: grooves fanning up from the waist, uneven spacing and length (Gothic / Maximilian work)."""
    def f(cv):
        r = random.Random(seed)
        lay = Image.new("L", (cv.w, cv.h), 0)
        lit = Image.new("L", (cv.w, cv.h), 0)
        dd, dl = ImageDraw.Draw(lay), ImageDraw.Draw(lit)
        lw = max(1, int(0.012 * cv.ppu))
        for side in (-1, 1):
            for k in range(n):
                t = (k + 0.6 + r.uniform(-0.25, 0.25)) / (n + 0.5)
                sv0 = cv.H * bottom * r.uniform(0.6, 1.4)
                sv1 = cv.H * top * r.uniform(0.72, 1.0)
                pts = []
                for m in range(12):
                    u = m / 11
                    sv = lerp(sv0, sv1, u)
                    half = cv.half_at(sv)
                    su = side * (0.07 + t * (half - 0.12) * (0.55 + 0.45 * u)) if not zv3() else \
                        side * (0.06 + t * 0.30 * (0.7 + 0.3 * u))
                    pts.append(cv.px(su, sv))
                dd.line(pts, fill=255, width=lw)
                dl.line([(x + lw * side, y) for x, y in pts], fill=200, width=max(1, lw // 2 + 1))
        a = np.asarray(lay.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255.0
        b = np.asarray(lit.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255.0
        cv.mul((1 - amount * 1.6 * a) * (1 + amount * b))
        cv.hgt = np.minimum(cv.hgt, -0.5 * a)
    return f


def lay_etched_crown(su, sv, h, line=BRASS_O):
    """An etched crown on the breastplate (dark etching with a thin brass inlay): the warm accent on the chest."""
    def f(cv):
        x, y = cv.px(su, sv if sv >= 0 else cv.H + sv)
        hh = h * cv.ppu

        def draw(d):
            o = max(1, int(hh * 0.04))
            draw_crown(d, x + o, y + o, hh * 1.3, hh, (14, 14, 16), (14, 14, 16), 1)
            draw_crown(d, x, y, hh * 1.3, hh, (30, 32, 36), P.rgb8(P.hexf(line)), max(2, int(hh * 0.07)))
        cv.overlay(draw, relief=0.6)
    return f


def lay_frayed(height=0.16, seed=9, amount=0.45):
    """Torn wool: the last few cm darker and ash-brown, uneven (noise), with lighter frayed threads hanging."""
    def f(cv):
        rg = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), rg)
        hgt = height * (0.6 + 0.5 * (n + 1) / 2)
        k = np.clip(1 - cv.sv / np.maximum(hgt, 1e-3), 0, 1) ** 1.3
        ash = P.hexf("#3B2A26")
        cv.img = cv.img * (1 - amount * k[..., None]) + ash[None, None, :] * (amount * 0.55 * k[..., None])
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        r = random.Random(seed)
        for _ in range(int(cv.W * 90)):
            su = r.uniform(-cv.W / 2, cv.W / 2)
            sv0 = r.uniform(0.0, 0.03)
            L = r.uniform(0.02, 0.07)
            x0, y0 = cv.px(su, sv0)
            x1, y1 = cv.px(su + r.uniform(-0.01, 0.01), sv0 + L)
            d.line((x0, y0, x1, y1), fill=(150, 90, 90, int(r.uniform(50, 110))), width=1)
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return f


def lay_repairs(n=3, seed=4, col="#2A0B10"):
    """Old repairs on the cape: short darker patches with coarse cross stitches (a lord's cape that saw wars)."""
    def f(cv):
        r = random.Random(seed)
        lay = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = P.rgb8(P.hexf(col))
        st_ = P.rgb8(P.hexf(BRASS_OD))
        for _ in range(n):
            sv = r.uniform(0.25, cv.H * 0.55)
            half = cv.half_at(sv)
            su = r.uniform(-half * 0.8, half * 0.8)
            w, h = r.uniform(0.08, 0.16), r.uniform(0.06, 0.14)
            x0, y0 = cv.px(su - w / 2, sv + h / 2)
            x1, y1 = cv.px(su + w / 2, sv - h / 2)
            d.polygon([(x0, y0 + r.uniform(-3, 3)), (x1, y0), (x1 + r.uniform(-3, 3), y1), (x0, y1)], fill=c + (150,))
            m = int(w / 0.025)
            for k in range(m):
                xx = x0 + (x1 - x0) * (k + 0.5) / m
                d.line((xx - 2, y0 - 3, xx + 2, y0 + 3), fill=st_ + (200,), width=1)
                d.line((xx - 2, y1 - 3, xx + 2, y1 + 3), fill=st_ + (200,), width=1)
        a = np.asarray(lay, np.float32) / 255.0
        cv.img = cv.img * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]
    return f


def lay_horn(rings=9, seed=2):
    """A horn: dark at the root, lighter bone-grey toward the tip (V), growth rings of uneven spacing."""
    def f(cv):
        c0, c1 = P.hexf(HORN), P.hexf(HORN_TIP)
        t = np.clip(cv.V, 0, 1) ** 1.6
        cv.img = c0[None, None, :] * (1 - t[..., None]) + c1[None, None, :] * t[..., None]
        r = random.Random(seed)
        pos, v = [], 0.04
        while v < 0.8:
            pos.append(v)
            v += r.uniform(0.04, 0.11)
        for p in pos:
            g = np.exp(-((cv.V - p) / 0.012) ** 2)
            cv.mul(1 - 0.30 * g)
            cv.hgt = np.minimum(cv.hgt, -0.6 * g)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), cv.rng)
        cv.mul(1 + 0.08 * n)
    return f


def lay_spike():
    """A spike: darker iron at the root, worn bright toward the tip (catches the light from the camera)."""
    def f(cv):
        t = np.clip(cv.V, 0, 1)
        cv.mul(0.80 + 0.55 * t ** 2)
        if zv3():  # v3: the upper half rubbed to bare steel (a light point above the shoulder line from far away)
            k = np.clip((t - 0.35) / 0.65, 0, 1) ** 1.4
            cv.img = cv.img * (1 - 0.6 * k[..., None]) + P.hexf("#B9C0C8")[None, None, :] * (0.6 * k[..., None])
        e = np.exp(-((cv.U * 5 - np.round(cv.U * 5)) / 0.08) ** 2)
        cv.mul(1 + 0.25 * e * t)
    return f


def iron(col=IRON, rim=IRON_EDGE, rim_w=0.022, seed=1, layers=(), rivets=None, lames=None, density=1.0, wear=18,
         bright=0.0):
    lay = [lay_oxidation(seed)] + list(layers)
    if rivets:
        lay.append(lay_rivets(**rivets))
    lay.append(lay_plate_wear(seed + 30, wear, 0.30, 8))
    return dict(kind="steel", col=col, rim_col=rim, rim_w=rim_w, recess=1.6, grime=0.35, lames=lames,
                density=density, bright=bright, layers=lay)


def styles(variant):
    st = {}
    wool = dict(kind="cloth", col=BURG, weave=0.06, weave_period=0.03, diag=True, mottle=0.10, fold_amount=0.32,
                relief=0.6, edge_light=0.16)
    border = [lay_band("bottom", 0.07, BURG_D, BRASS_OD, motif="dots", motif_col=BRASS_OD, spacing=0.09,
                       offset=0.20, lines=1)]
    st["skirt_flap"] = dict(wool, layers=[
        lay_wool_folds(0.30, 0.07), lay_side_shade(0.22, 0.2), lay_wear(0.16, 0.40),
        lay_creases(4, 0.4, 7, from_top=False)] + border + [
        lay_frayed(0.16, 13), lay_edge_ao(0.10, 0.35, ("bottom",), 5), lay_highlight_cap()])
    st["skirt_back"] = dict(wool, layers=[
        lay_wool_folds(0.40, 0.07), lay_side_shade(0.22, 0.2), lay_wear(0.16, 0.40),
        lay_creases(6, 0.4, 5, from_top=False)] + border + [lay_frayed(0.16, 14), lay_highlight_cap()])
    st["banner"] = dict(wool, layers=[
        lay_wool_folds(0.20, 0.06), lay_wear(0.16, 0.40),
        lay_band("edges", 0.03, BURG_D, BRASS_OD, motif="dots", motif_col=BRASS_OD, spacing=0.07, lines=1),
        lay_etched_crown(0.0, -0.32, 0.16, BRASS_OL), lay_frayed(0.18, 15), lay_highlight_cap()])
    st["skirt_lining"] = dict(kind="cloth", col=LINING, weave=0.03, mottle=0.06, fold_amount=0.2, density=0.45,
                              edge_light=0.0)
    mail_c = dict(kind="mail", col=MAIL_D, ring=0.034, fold_amount=0.2)
    st["mail"] = dict(mail_c, ring=0.036, layers=[lay_mail_patches(21, 0.20, 0.14),
                                                    lay_mail_ao((0.25, 0.75), 0.34, 0.46, 0.09)])
    for side, inner in (("L", 0.25), ("R", 0.75)):
        st["mail_sleeve_" + side] = dict(mail_c, layers=[lay_mail_patches(22, 0.2, 0.12),
                                                          lay_mail_ao((inner,), 0.30, 0.48, 0.12, 5)])
        st["mail_leg_" + side] = dict(mail_c, ring=0.036, layers=[lay_mail_patches(23, 0.2, 0.12),
                                                                  lay_mail_ao((inner,), 0.26, 0.34, 0.11, 7)])
    st["mail_in"] = dict(kind="cloth", col="#24272C", weave=0.0, mottle=0.1, fold_amount=0.0, density=0.35,
                         edge_light=0.0)
    st["steel_in"] = dict(kind="steel", col="#24272B", rims=False, grime=0.5, density=0.3, layers=[])
    st["steel_plain"] = iron(seed=2, density=0.8)
    st["gorget"] = iron(seed=3, lames=[0.4, 0.7], rivets=dict(where="bottom", offset=0.05, spacing=0.12, seed=3))
    st["breast"] = iron(seed=4, rim_w=0.03, density=1.2, bright=0.03, layers=[
        lay_keel(0.05, 0.25), lay_flutes(3, 5, 0.10) if zv3() else lay_flutes(4, 5, 0.16),
        lay_etched_crown(0.0, -0.62, 0.24 if zv3() else 0.20)],
        rivets=dict(where="edges", offset=0.05, spacing=0.12, seed=4))
    st["backplate"] = iron(seed=5, rim_w=0.03, layers=[lay_keel(0.04, 0.18), lay_flutes(3, 8, 0.14)],
                           rivets=dict(where="edges", offset=0.05, spacing=0.14, seed=5))
    st["fauld"] = iron(seed=6, rivets=dict(where="bottom", offset=0.045, spacing=0.13, seed=6), density=0.9)
    st["tasset"] = iron(seed=7, lames=[0.5], rivets=dict(where="top", offset=0.045, spacing=0.10, seed=7),
                        density=0.9)
    st["pauldron_plate"] = iron(seed=8, rim_w=0.026, density=1.1,
                                rivets=dict(where="bottom", offset=0.055, spacing=0.12, seed=8))
    st["pauldron_cap"] = iron(seed=9, rim=BRASS_O, rim_w=0.022, density=1.2, layers=[lay_flutes(3, 9, 0.15, 0.9, 0.2)],
                              rivets=dict(where="bottom", offset=0.06, spacing=0.10, seed=9, col=BRASS_O))
    st["lame"] = iron(seed=10, density=0.9, rivets=dict(where="bottom", offset=0.05, spacing=0.13, seed=10))
    st["vambrace"] = iron(seed=11, layers=[lay_keel(0.03, 0.2)],
                          rivets=dict(where="top", offset=0.05, spacing=0.11, seed=11))
    st["gauntlet"] = iron(seed=12, lames=[0.25, 0.43, 0.62, 0.80], wear=10)
    st["greave"] = iron(seed=13, layers=[lay_keel(0.035, 0.22)],
                        rivets=dict(where="top", offset=0.05, spacing=0.12, seed=13))
    st["poleyn"] = iron(seed=14, wear=8)
    st["sabaton"] = iron(col=IRON_D, seed=15, lames=[0.2, 0.36, 0.5, 0.66, 0.8], wear=8)
    st["spike"] = dict(kind="steel", col=IRON, rims=False, recess=1.0, grime=0.2, density=0.5,
                       layers=[lay_spike(), lay_oxidation(17, 0.18)])
    st["helm"] = iron(seed=18, rim_w=0.024, layers=[lay_flutes(4, 18, 0.15, 0.95, 0.15)], density=1.1)
    st["helm_guard"] = iron(seed=19, lames=[0.35, 0.66], rivets=dict(where="bottom", offset=0.05, spacing=0.10,
                                                                     seed=19))
    st["helm_band"] = iron(seed=20, rim=BRASS_O, rim_w=0.016,
                           rivets=dict(where="bottom", offset=0.05, spacing=0.09, seed=20, col=BRASS_O), density=0.9)
    st["horn"] = dict(kind="cloth", col=HORN, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=0.7,
                      layers=[lay_horn()])
    cape_layers = [
        lay_wool_folds(0.30, 0.08), lay_wear(0.14, 0.35), lay_repairs(3, 4),
        lay_sigil(CAPE_EMBLEM[0], CAPE_EMBLEM[1], CAPE_EMBLEM[2], CAPE_EMBLEM[3]),
        lay_band("edges", 0.05, BURG_D, BRASS_OD, motif="dots", motif_col=BRASS_OD, spacing=0.12, lines=1),
        lay_frayed(0.22, 9, 0.5), lay_edge_ao(0.10, 0.30, ("bottom",), 7),
        lay_band_shadows([], edges=0.05), lay_highlight_cap(0.95)]
    st["cape"] = dict(kind="cloth", col=BURG, weave=0.04, weave_period=0.03, diag=True, mottle=0.10,
                      fold_amount=0.45, relief=0.6, edge_light=0.2, density=1.1, layers=cape_layers)
    st["cape_lining"] = dict(kind="cloth", col=LINING, weave=0.0, mottle=0.1, fold_amount=0.45, density=0.45,
                             edge_light=0.0, layers=[lay_frayed(0.15, 10, 0.4)])
    st["belt"] = dict(kind="leather", col=LEATHER_Z, stitch_rows=None, layers=[])
    st["strap"] = dict(kind="leather", col=LEATHER_ZD, stitch_rows=None)
    st["brass"] = dict(kind="brass", col=BRASS_O, patina=0.25)
    st["brass_l"] = dict(kind="brass", col=BRASS_OL, patina=0.10)
    st["buckle_plate"] = dict(kind="brass", col=BRASS_O, patina=0.3, layers=[lay_crown_rel(0.55)])
    st["boss"] = dict(kind="brass", col=BRASS_O, patina=0.3, layers=[lay_crown_rel(0.5)])
    st["chainlinks"] = dict(kind="brass", col="#7E858E", patina=0.0, engrave=engrave_links("#15171A"), density=0.6)
    st["chain_brass"] = dict(kind="brass", col=BRASS_O, patina=0.2, engrave=engrave_links("#2A1C0C"), density=0.6)
    st["stud_iron"] = dict(kind="brass", col="#6B7179", patina=0.0)
    return st



# ---------------------------------------------------------------------------------------------------------------
# Żelazny Lord garments

FLAT_AO_STYLES = ("mail", "mail_sleeve_L", "mail_sleeve_R", "mail_leg_L", "mail_leg_R", "skirt_flap", "skirt_back",
                  "banner")


def dag_row(row, lift=None):
    """A torn wool hem (overrides the inherited dagged hem): each column lifted by its own amount (mostly a little,
    some a lot, never alternating), so the edge reads ragged, not like a saw."""
    rnd = random.Random(int(abs(row[0].x) * 997 + abs(row[-1].y) * 311) + len(row))
    for i, q in enumerate(row):
        r = rnd.random()
        q.z += 0.012 if r < 0.35 else (rnd.uniform(0.03, 0.08) if r < 0.8 else rnd.uniform(0.10, 0.17))


def spike(base, d, length, r, name, layer, wt, sides=5, collar=None, collar_wt=None):
    """A forged spike: a 5-sided cone from `base` along d (slightly convex flanks, sharp tip); optional brass collar
    ring at its root. All spikes share one atlas rectangle."""
    d = d.normalized()
    prof = [(r, -0.03), (r * 0.92, length * 0.18), (r * 0.62, length * 0.52), (r * 0.26, length * 0.84),
            (0.004, length)]
    rows = G.lathe(base, d, prof, sides, phase=11.0 * len(name))
    pcs = [Piece(name, layer, "steel", "spike", wt, rows=rows, closed=True, uvmode="norm",
                 caps=(base - d * 0.03, None), share="spike")]
    if collar:
        pcs.append(ring_tube(base + d * 0.01, d, r * 1.02, collar, name + "_collar", layer, "metal", "brass",
                             collar_wt or wt, n=6, sides=3, share="collar"))
    return pcs


def rect_plate(c, normal, up, w, h, name, layer, slot, style, wt, rows=4, cols=5, dome=0.02, thick=0.02,
               lining="brass", lslot="metal"):
    n = normal.normalized()
    xa = up.cross(n).normalized()
    ya = n.cross(xa).normalized()
    out = []
    for j in range(rows):
        v = -1 + 2 * j / (rows - 1)
        row = []
        for i in range(cols):
            u = -1 + 2 * i / (cols - 1)
            row.append(c + xa * (u * w / 2) + ya * (v * h / 2) + n * (dome * (1 - 0.5 * (u * u + v * v))))
        out.append(row)
    return Piece(name, layer, slot, style, wt, rows=out, closed=False, inside=c - n * 0.2,
                 double={"thick": thick, "style": lining, "slot": lslot, "density": 0.3})


def skirt_ab(z):
    zs = [s[0] for s in SKIRT_V4]
    return interp(z, zs, [s[1] for s in SKIRT_V4]), interp(z, zs, [s[2] for s in SKIRT_V4])


def w_flap(q):
    return w_skirt(q, soft=0.18)


# --- L2 burgundy skirt -------------------------------------------------------------------------------------------


def skirt(body):
    pcs = []
    if zb() or zv2():
        pcs.append(banner())
    if not zb():
        for s in (1.0, -1.0):
            p = flap(s)
            p.layer, p.style = "L2_Szata", "skirt_flap"
            p.double = dict(p.double, style="skirt_lining")
            pcs.append(p)
    zs = [s[0] for s in SKIRT_V4]
    pb = panel(False, zs, [0.36], "skirt_back", "skirt_back", layer="L2_Szata", lining="skirt_lining", cols=11)
    pb.double = None  # under the cape
    pcs.append(pb)
    fr = K.pose_frames(body, ("UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm", "LeftUpperLeg",
                              "RightUpperLeg"))
    for p in pcs:
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                           lambda q: Vector((q.x, q.y, 0)).normalized(),
                                                           reach=0.08, tol=0.006))
        p.measure()
    return pcs


def banner():
    """v1b: a narrow burgundy banner hanging from the belt in front, down to below the knee, torn at the end."""
    rows = []
    zs = [-1.34, -1.10, -0.80, -0.50, -0.22, 0.10, 0.30]
    for j, z in enumerate(zs):
        a, b = skirt_ab(max(z, -1.02))
        half = interp(z, [-1.34, 0.30], [17.0, 13.0])
        row = G.ring(Vector((0, 0, z)), a + 0.07, b + 0.07, 2.3, 5, -90 - half, -90 + half)
        if j == 0:
            for i, q in enumerate(row):
                q.z += (0.0, 0.11, 0.03, 0.16, 0.05)[i]
        rows.append(row)
    return Piece("banner", "L2_Szata", "wool", "banner", w_flap, rows=rows, closed=False,
                 inside=Vector((0, 0, 0.0)), double={"thick": 0.016, "style": "skirt_lining", "slot": "wool",
                                                     "density": 0.45})


# --- L3 cuirass ---------------------------------------------------------------------------------------------------


def cuirass(body):
    tz = [t[0] for t in TORSO]
    front = panel(True, [], tz, "breastplate", "breast", slot="steel", out=0.035, cols=15, layer="L3_Napiersnik",
                  lining="steel_in", fold_amp=0.0, halves={1.10: 72.0} if zv2() else None)
    back = panel(False, [], tz, "backplate", "backplate", slot="steel", out=0.03, cols=13, layer="L3_Napiersnik",
                 lining="steel_in", fold_amp=0.0, halves={0.95: 70.0, 1.10: 61.0 if zv2() else 66.0, 1.26: 60.0})
    back.double = None  # under the cape: single sided
    for p in (front, back):
        p.weights = w_torso
    # the breastplate: a keel ridge, a convex chest with a waist break (an A shape: wide chest, narrow waist)
    for row in front.rows:
        n = len(row)
        for i, q in enumerate(row):
            k = 1 - abs(i - (n - 1) / 2) / ((n - 1) / 2)
            q.y -= 0.03 * k ** 6 * ss(0.5, 0.9, q.z) * (1 - ss(1.55, 1.8, q.z))
    bulge(front, -1.0, 0.04)
    bulge(back, 1.0, 0.024)
    pcs = [front, back]
    fr = K.pose_frames(body, ("UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm"))
    for p in pcs:
        print(f"  {p.name}: points moved", K.push_out_body(p.rows, fr, p.weights,
                                                           lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.16,
                                                           tol=0.006))
        p.measure()
    return pcs


def faulds(body):
    """Two hooped lames below the breastplate in front (each over the next), riveted."""
    pcs = []
    for k, (z1, z0, out) in enumerate(((0.32, 0.12, 0.062), (0.16, -0.05, 0.05))):
        rows = []
        for z in (z0, z0 + 0.025, (z0 + z1) / 2, z1):
            if z >= 0.36:
                a, b = 0.722, 0.442
            else:
                t = (0.36 - z) / 0.26
                a, b = lerp(0.722, 0.800, t), lerp(0.442, 0.505, t)
            o = out + (0.014 if z == z0 + 0.025 else 0.0)
            rows.append(G.ring(Vector((0, 0, z)), a + o, b + o, 2.35, 13, -90 - 68, -90 + 68))
        pcs.append(Piece(f"fauld_{k}", "L3_Napiersnik", "steel", "fauld", w_flap, rows=rows, closed=False,
                         inside=Vector((0, 0, z0)), double={"thick": 0.016, "style": "steel_in", "slot": "steel",
                                                            "density": 0.3}))
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "UpperTorso"))
    for p in pcs:
        K.push_out_body(p.rows, fr, p.weights, lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.1, tol=0.008)
        p.measure()
    return pcs


def collar_spikes(body, gorget_pcs):
    """Spikes on the collarbones (the brief's signature): two per side, different lengths and angles, rising up
    and out from the gorget's lowest lame beside the shoulders, clear of the head (x > 0.6 where they reach up)."""
    pcs = []
    spec = [(1.0, Vector((0.60, -0.22, 1.66)), Vector((0.75, -0.40, 0.75)), 0.30, 0.052),
            (1.0, Vector((0.70, -0.05, 1.70)), Vector((0.55, -0.05, 0.95)), 0.22, 0.044),
            (-1.0, Vector((-0.62, -0.20, 1.66)), Vector((-0.70, -0.45, 0.70)), 0.25, 0.048),
            (-1.0, Vector((-0.71, -0.02, 1.71)), Vector((-0.60, 0.05, 0.95)), 0.33, 0.05)]
    if zv2():  # v2: bigger, three on the left collarbone, two on the right, all different (brass collars)
        spec = [(1.0, Vector((0.52, -0.30, 1.64)), Vector((0.70, -0.55, 0.62)), 0.40, 0.062),
                (1.0, Vector((0.66, -0.14, 1.69)), Vector((0.62, -0.20, 0.90)), 0.30, 0.052),
                (1.0, Vector((0.36, -0.38, 1.62)), Vector((0.55, -0.80, 0.45)), 0.20, 0.042),
                (-1.0, Vector((-0.56, -0.28, 1.65)), Vector((-0.62, -0.50, 0.72)), 0.46, 0.066),
                (-1.0, Vector((-0.70, -0.08, 1.70)), Vector((-0.70, -0.05, 0.85)), 0.26, 0.048)]
    bvh = grid_bvh(gorget_pcs)
    for k, (sx, c, d, L, r) in enumerate(spec):
        h = Vector((c.x, c.y, 0.0)).normalized()
        hit = bvh.ray_cast(Vector((0, 0, c.z)) + h * 2.0, -h, 2.5)
        if hit[0] is not None:
            c = hit[0] - d.normalized() * 0.012
        pcs += spike(c, d, L, r, f"collar_spike_{k}", "L3_Napiersnik", "UpperTorso",
                     collar=0.014 if zv2() else None)
    return pcs


# --- L3 pauldrons -------------------------------------------------------------------------------------------------


PAULDRONS = {
    # (scale, bands, spikes: [(u round the cap 0 = front .. 1 = back, height on the cap 0..1, out tilt, length, r)])
    "sym": {1.0: (1.12, [(1.18, 1.44), (1.38, 1.65), (1.58, 1.90)],
                  [(0.42, 0.95, 0.45, 0.56, 0.075), (0.70, 0.78, 0.65, 0.38, 0.062), (0.20, 0.74, 0.70, 0.27, 0.052)]),
            -1.0: (1.12, [(1.18, 1.44), (1.38, 1.65), (1.58, 1.90)],
                   [(0.50, 0.95, 0.40, 0.50, 0.072), (0.24, 0.80, 0.62, 0.33, 0.058), (0.78, 0.70, 0.75, 0.22, 0.048)])},
    # v2: mild asymmetry, taller spikes standing up and leaning back (above the shoulder line from behind)
    "v2": {1.0: (1.20, [(1.17, 1.44), (1.38, 1.66), (1.60, 1.93)],
                 [(0.46, 0.96, 0.22, 0.74, 0.085), (0.74, 0.84, 0.40, 0.52, 0.07), (0.22, 0.80, 0.55, 0.36, 0.058),
                  (0.92, 0.64, 0.75, 0.24, 0.046)]),
           -1.0: (1.10, [(1.18, 1.44), (1.38, 1.65), (1.59, 1.90)],
                  [(0.55, 0.95, 0.26, 0.62, 0.078), (0.82, 0.78, 0.45, 0.42, 0.064), (0.26, 0.76, 0.6, 0.28, 0.052)])},
    "asym": {1.0: (1.30, [(1.16, 1.44), (1.38, 1.68), (1.62, 1.96)],
                   [(0.45, 0.96, 0.30, 0.70, 0.085), (0.72, 0.84, 0.55, 0.50, 0.07), (0.20, 0.80, 0.62, 0.36, 0.058),
                    (0.90, 0.62, 0.85, 0.22, 0.048)]),
             -1.0: (1.0, [(1.20, 1.44), (1.40, 1.64), (1.58, 1.84)],
                    [(0.55, 0.92, 0.55, 0.30, 0.058)])},
}


def pauldron_zl(body, sx):
    """A big pauldron: three overlapping plates with rolled edges over the shoulder (each upper one over the lower),
    two lames round the upper arm, spikes of uneven size and tilt with brass collars (from behind they stand above
    the shoulder line next to the head: the signature)."""
    side = "Left" if sx > 0 else "Right"
    scale, bands, spikes = PAULDRONS["asym" if zb() else ("v2" if zv2() else "sym")][sx]
    C = Vector((sx * (0.86 + 0.04 * (scale - 1.0)), 0.0, 1.30))
    rx, ry = 0.46 * scale, 0.50 * scale
    rz = 0.59 * (0.5 + 0.5 * scale)
    tc = 0.0 if sx > 0 else 180.0
    pcs = []

    def w_cap(p):
        k = ss(0.62, 1.02, abs(p.x)) * ss(1.70, 1.25, p.z) * 0.75
        return {"UpperTorso": 1 - k, side + "UpperArm": k}
    top = None
    for k, (z0, z1) in enumerate(bands):
        off = 0.018 * k
        half_b = interp(z0, [1.16, 1.62], [118.0, 126.0])
        spec = [(z0, off + 0.012), (z0 + 0.028, off + 0.026)]
        for t in (0.45, 1.0):
            spec.append((lerp(z0 + 0.05, z1, t), off + 0.006 * (1 - t)))
        rows = []
        for z, o in spec:
            e = math.sqrt(max(0.02, 1.0 - ((z - C.z) / rz) ** 2))
            half = half_b + 4.0 * (z - z0) / max(0.01, z1 - z0)
            # a flared lower edge: the lowest plate stands out from the arm (a sharper, wider shoulder line)
            fl = 0.05 * scale if k == 0 and z < z0 + 0.03 else 0.0
            rows.append(G.ring(Vector((C.x + sx * fl * 0.5, C.y, z)), rx * e + o + fl, ry * e + o + fl * 0.6, 2.2,
                               11, tc - half, tc + half))
        if k == len(bands) - 1:
            top = Vector((C.x, C.y, C.z + rz * 0.99))
        pcs.append(Piece(f"pauldron_{side[0]}_plate{k}", "L3_Naramienniki", "steel",
                         "pauldron_cap" if k == len(bands) - 1 else "pauldron_plate", w_cap, rows=rows,
                         closed=False, caps=(None, top if k == len(bands) - 1 else None),
                         inside=C - Vector((sx * 0.1, 0, 0.1)),
                         double={"thick": 0.018, "style": "steel_in", "slot": "steel", "density": 0.3}))
    z_top = bands[0][0] + 0.05
    for k in range(2):
        h = 0.15 * scale
        z1 = z_top - k * 0.12 * scale
        z0 = z1 - h
        r1 = (0.335 - 0.012 * k) * min(scale, 1.12)
        r0 = r1 + 0.02
        L = []
        for z, r in ((z0, r0), (z0 + h * 0.5, (r0 + r1) / 2 + 0.006), (z1, r1)):
            L.append(G.ring(Vector((sx * 0.957, 0.0, z)), r, r * 1.02, 2.2, 10, tc - 112.0, tc + 112.0))
        pcs.append(Piece(f"pauldron_{side[0]}_lame{k}", "L3_Naramienniki", "steel", "lame", side + "UpperArm",
                         rows=L, closed=False, inside=Vector((sx * 0.957, 0, z0)),
                         double={"thick": 0.018, "style": "steel_in", "slot": "steel", "density": 0.3}))
    fr = K.pose_frames(body, ("UpperTorso", side + "UpperArm"))
    for p in pcs:
        K.push_out_body(p.rows, fr, p.weights, lambda q: Vector((q.x - sx * 0.3, q.y, 0.5)).normalized(), reach=0.16,
                        tol=0.01)
        p.measure()
    # spikes on the top plate's surface (ray from the cap's centre)
    cap = pcs[len(bands) - 1]
    bvh = grid_bvh([cap])
    for m, (u, hgt, tilt, L, r) in enumerate(spikes):
        # u 0 = front (-y), 0.5 = outside, 1 = back (+y); hgt 0 = the cap's equator .. 1 = its top
        phi = math.radians(-90.0 + 180.0 * u)  # -90 = front, 0 = outside, +90 = back
        horiz = Vector((sx * math.cos(phi), math.sin(phi), 0.0))
        el = math.radians(90.0 * hgt)
        ray = (horiz * math.cos(el) + Vector((0, 0, 1)) * math.sin(el)).normalized()
        o = C + Vector((0, 0, 0.05))
        hit = bvh.ray_cast(o + ray * 2.0, -ray, 3.0)
        base = hit[0] if hit[0] is not None else o + ray * rx
        d = (Vector((0, 0, 1)) * (1 - tilt) + (horiz + Vector((0, 0, 0.2))).normalized() * tilt).normalized()
        pcs += spike(base - d * 0.01, d, L, r, f"pauldron_{side[0]}_spike{m}", "L3_Naramienniki", w_cap,
                     collar=0.016)
    return pcs


# --- L3 arms extras -----------------------------------------------------------------------------------------------


def couter_spikes():
    pcs = []
    for side, sx, L in (("Left", 1.0, 0.20), ("Right", -1.0, 0.15)):
        ce = Vector((sx * 1.02, 0.12, 0.80))
        nrm = Vector((sx * 0.7, 0.7, -0.15)).normalized()
        pcs += spike(ce + nrm * 0.10, nrm, L, 0.04, f"couter_spike_{side}", "L3_Rece", w_elbow(side))
    return pcs


# --- L4 belt, tassets, chain --------------------------------------------------------------------------------------


def bout(t):
    """The belt's offset: 0.075 in front and behind, 0.02 at the sides (clear of the hanging forearms)."""
    return 0.02 + 0.055 * abs(math.sin(math.radians(t)))


def belt_zl(body):
    pcs = []
    C = 22
    out = 0.075
    rows = [[], [], [], []]
    for i in range(C):
        t = 90.0 + 360.0 * i / C
        for k, (dr, dz) in enumerate(((-0.016, -0.105), (0.0, -0.096), (0.0, 0.096), (-0.016, 0.105))):
            q = belt_pt(t, bout(t) + dr)
            rows[k].append(Vector((q.x, q.y, q.z + dz)))
    pcs.append(Piece("belt", "L4_Pas", "leather", "belt", "LowerTorso", rows=rows, closed=True,
                     inside=Vector((0, 0, BELT_Z))))
    c = belt_pt(-90.0, out + 0.026)
    pcs.append(rect_plate(c, Vector((0, -1, 0)), Z, 0.30, 0.25, "buckle", "L4_Pas", "metal", "buckle_plate",
                          "LowerTorso", rows=4, cols=5, dome=0.03, thick=0.02))
    fr = [c + Vector((x, -0.018, z)) for x, z in ((-0.17, -0.14), (0.17, -0.14), (0.17, 0.14), (-0.17, 0.14))]
    pcs.append(Piece("buckle_frame", "L4_Pas", "metal", "brass_l", "LowerTorso",
                     rows=G.tube_rows(fr, 0.024, 4, closed_path=True), closed=True, uvmode="norm", inside=c))
    pcs.append(Piece("buckle_tongue", "L4_Pas", "metal", "brass_l", "LowerTorso",
                     rows=G.tube_rows([c + Vector((-0.17, -0.03, 0.0)), c + Vector((0.05, -0.045, 0.0))], 0.016, 4,
                                      closed_path=False), closed=True, uvmode="norm", inside=c))
    # studs with uneven spacing, iron and brass
    for k, t in enumerate((-50, -21, 16, 52, 118, 137, 205, 251)):
        q = belt_pt(t, bout(t))
        rr = 0.024 + 0.008 * ((k * 5) % 3) / 2
        rows = G.lathe(q, outward(t), [(rr, 0.0), (rr * 0.8, 0.014)], 6)
        pcs.append(Piece(f"stud_{k}", "L4_Pas", "metal", "brass" if k in (2, 6) else "stud_iron", "LowerTorso",
                         rows=rows, closed=True, uvmode="norm", caps=(None, q + outward(t) * 0.022),
                         share="studs" if k not in (2, 6) else "studs_b"))
    # a heavy chain swagged on the left hip from the belt's front to its back
    p0, p2 = belt_pt(-74, bout(-74) + 0.03) + Vector((0, 0, -0.07)), belt_pt(-22, bout(-22) + 0.03) + Vector((0, 0, -0.07))
    pcs += chain_tube(p0, p2, Vector((0.02, -0.10, -0.34)), "chain_hip", "L4_Pas", w_flap, 0.024, 12)
    pcs[-1].style = "chainlinks"
    return pcs


def tassets(body):
    """Two riveted lames per thigh hanging from the faulds over the burgundy skirt (the lower one tucked under the
    upper); weighted like the skirt flaps under them."""
    pcs = []
    for side, sx, (t0, t1) in (("L", 1.0, (-86.0, -18.0)), ("R", -1.0, (-162.0, -94.0))):
        for k in range(2):
            z1 = 0.04 - k * 0.27
            z0 = z1 - 0.38
            out = 0.085 - 0.012 * k
            rows = []
            for z in (z0, z0 + 0.03, (z0 + z1) / 2, z1):
                a, b = skirt_ab(z)
                o = out + (0.012 if abs(z - z0 - 0.03) < 1e-6 else 0.0) + 0.03 * ss(0.0, -0.7, z)
                rows.append(G.ring(Vector((0, 0, z)), a + o, b + o, 2.3, 9, t0, t1))
            pcs.append(Piece(f"tasset_{side}{k}", "L4_Pas", "steel", "tasset", w_flap, rows=rows, closed=False,
                             inside=Vector((0, 0, z0)), double={"thick": 0.016, "style": "steel_in", "slot": "steel",
                                                                "density": 0.3}))
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg"))
    for p in pcs:
        K.push_out_body(p.rows, fr, p.weights, lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.1, tol=0.008)
        p.measure()
    return pcs


# --- L5 cape --------------------------------------------------------------------------------------------------------

CAPE_EMBLEM = [0.0, 1.0, 1.0, None]
CAPE_CHAIN_ZL = [("Cape1", Vector((0.0, 0.58, 1.40)), Vector((0.0, 0.64, 0.70))),
                 ("Cape2", Vector((0.0, 0.64, 0.70)), Vector((0.0, 0.68, 0.02))),
                 ("Cape3", Vector((0.0, 0.68, 0.02)), Vector((0.0, 0.74, -0.68))),
                 ("Cape4", Vector((0.0, 0.74, -0.68)), Vector((0.0, 0.82, -1.50)))]
CAPE_SWING_ZL = {"rest": (0.0, 0.0, 0.0, 0.0), "walk": (8.0, 6.0, 6.0, 7.0), "run": (22.0, 14.0, 12.0, 14.0)}


def cape_chain():
    return CAPE_CHAIN_ZL


def cape_cfg():
    if zb():
        return dict(rows=13, cols=21, hem_c=-1.08, hem_s=-0.80, top=(36.0, 144.0), hem=(12.0, 168.0), flare=0.40,
                    folds=4.5, fold=0.10, emblem_z=0.95, emblem_h=1.02, seed=21)
    return dict(rows=14, cols=21, hem_c=-1.62, hem_s=-1.18, top=(36.0, 144.0), hem=(14.0, 166.0), flare=0.34,
                folds=4.5, fold=0.10, emblem_z=0.92, emblem_h=1.08, seed=11)


def cape_w_full(p):
    phi = math.degrees(math.atan2(p.y, p.x))
    z = p.z
    c1 = ss(1.42, 1.12, z)
    c2 = ss(0.72, 0.48, z)
    c3 = ss(0.12, -0.08, z)
    c4 = ss(-0.56, -0.78, z)
    w = {"UpperTorso": 1 - c1, "Cape1": c1 - c2, "Cape2": c2 - c3, "Cape3": c3 - c4, "Cape4": c4}
    band = ss(1.60, 1.25, z) * ss(0.25, 0.75, z)
    kl = 0.85 * ss(52.0, 24.0, phi) * band
    kr = 0.85 * ss(128.0, 156.0, phi) * band
    tl = 0.5 * ss(0.50, 0.80, p.x) * ss(1.40, 1.60, z)
    tr = 0.5 * ss(-0.50, -0.80, p.x) * ss(1.40, 1.60, z)
    kL, kR = max(kl, tl), max(kr, tr)
    k = kL + kR
    w = {b: v * (1 - k) for b, v in w.items() if v * (1 - k) > 1e-4}
    if kL > 0:
        w["LeftUpperArm"] = kL
    if kR > 0:
        w["RightUpperArm"] = kR
    return w


def tear_hem(rows, seed):
    """Tears the cape's hem: each column lifted by its own amount (mostly short, some medium, two or three deep rips
    that cut into the row above), with neighbours sharing part of a rip (a ragged run, not single teeth)."""
    r = random.Random(seed)
    C = len(rows[0])
    lift = []
    for i in range(C):
        x = r.random()
        lift.append(r.uniform(0.0, 0.07) if x < 0.5 else (r.uniform(0.10, 0.26) if x < 0.85 else r.uniform(0.30, 0.52)))
    deep = r.sample(range(2, C - 2), 3)
    for i in deep:
        lift[i] = max(lift[i], r.uniform(0.42, 0.62) * (1.3 if zv2() else 1.0))
    sm = [lift[i] * 0.8 + 0.1 * (lift[max(0, i - 1)] + lift[min(C - 1, i + 1)]) for i in range(C)]
    sm[0], sm[-1] = min(sm[0], 0.12), min(sm[-1], 0.12)
    for i in range(C):
        gap = rows[1][i].z - rows[0][i].z
        rows[0][i].z += sm[i]
        if sm[i] > gap * 0.6:
            rows[1][i].z += sm[i] - gap * 0.6
            rows[1][i] = rows[1][i].lerp(rows[2][i], 0.0)
        if rows[0][i].z > rows[1][i].z - 0.04:
            rows[0][i].z = rows[1][i].z - 0.04
    return sm


def cape_fold(u, cfg, ph):
    """Uneven folds: two waves of incommensurate frequency (no even pleats), in -1..1."""
    a = math.cos(2 * math.pi * cfg["folds"] * (u - 0.08) + ph)
    b = math.cos(2 * math.pi * cfg["folds"] * 1.71 * u + 1.3)
    return max(-1.0, min(1.0, 0.62 * a + 0.48 * b))


def cape_full(body, under):
    cfg = cape_cfg()
    bvh = grid_bvh(under)
    R, C = cfg["rows"], cfg["cols"]
    fs = [0.0, 0.025, 0.06, 0.10, 0.15, 0.21, 0.28, 0.36, 0.45, 0.55, 0.66, 0.77, 0.88, 1.0]
    if R == 13:
        fs = [0.0, 0.03, 0.07, 0.12, 0.18, 0.26, 0.35, 0.45, 0.56, 0.68, 0.80, 0.90, 1.0]
    rows = []

    def hull(phi, z):
        best = 0.0
        for dz in (0.0, 0.06, 0.12):
            for dp in (-0.06, 0.0, 0.06):
                dd = Vector((math.cos(phi + dp), math.sin(phi + dp), 0))
                h = bvh.ray_cast(Vector((0, 0, z + dz)) + dd * 3.0, -dd, 3.0)
                if h[0] is not None:
                    best = max(best, Vector((h[0].x, h[0].y, 0)).length)
        return best if best > 0 else 0.5

    prev = None
    rnd = random.Random(cfg["seed"])
    phase = [rnd.uniform(-0.25, 0.25) for _ in range(C)]
    for j, f in enumerate(fs):
        row, base = [], []
        for i in range(C):
            u = i / (C - 1)
            p0 = lerp(cfg["top"][0], cfg["hem"][0], ss(0.0, 0.35, f))
            p1 = lerp(cfg["top"][1], cfg["hem"][1], ss(0.0, 0.35, f))
            ph = math.radians(lerp(p0, p1, u))
            z_top = interp(u, [0.0, 0.22, 0.5, 0.78, 1.0], [1.60, 1.76, 1.86, 1.76, 1.60])
            z_hem = cfg["hem_s"] + (cfg["hem_c"] - cfg["hem_s"]) * math.sin(math.pi * u) ** 0.7
            z = lerp(z_top, z_hem, f)
            r = hull(ph, z) + 0.04 + 0.02 * f
            if prev is not None:
                r = max(r, prev[i] - 0.22 * (rows[-1][i].z - z))
            base.append(r)
            # uneven folds: the fold count varies a little across (no even pleats)
            fold = cape_fold(u, cfg, phase[i] * f)
            ro = r + cfg["flare"] * f ** 1.2 + cfg["fold"] * (0.5 + 0.5 * fold) * f ** 1.1
            row.append(Vector((math.cos(ph) * ro, math.sin(ph) * ro, z)))
        prev = base
        rows.append(row)
    rows.reverse()  # hem first
    F = [[cape_fold(i / (C - 1), cfg, 0.0) * ss(0.0, 0.6, 1 - j / (R - 1))
          for i in range(C)] for j in range(len(rows))]
    tear_hem(rows, cfg["seed"])
    p0 = Piece("tmp", "x", "velvet", "cape", cape_w_full, rows=rows, closed=False)
    p0.vrow = True
    i = C // 2
    j = min(range(len(rows)), key=lambda k: abs(rows[k][i].z - cfg["emblem_z"]))
    su = 0.0
    sv = G.grid_v(p0, j, i) * p0.H
    CAPE_EMBLEM[:] = [su, sv, cfg["emblem_h"], None]  # symmetric cape: the middle column is su 0 on every row
    p = Piece("cape", "L5_Peleryna", "velvet", "cape", cape_w_full, rows=rows, closed=False, fold=F,
              inside=Vector((0.0, 0.0, 0.8)),
              double={"thick": 0.02, "style": "cape_lining", "slot": "velvet", "density": 0.45})
    p.vrow = True
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm",
                              "RightLowerArm", "RightHand", "RightUpperLeg", "RightLowerLeg", "LeftUpperLeg",
                              "LeftLowerLeg"))
    before = [[q.copy() for q in row] for row in p.rows]
    od = lambda q: Vector((q.x * 0.6, q.y + 0.3, 0.0)).normalized()  # noqa: E731
    print("  cape: points moved", K.push_out_body(p.rows, fr, p.weights, od, reach=0.5, tol=0.004))
    for row, row0 in zip(p.rows, before):  # moved points: one lining thickness more (the lining sits inside)
        for k, (q, q0) in enumerate(zip(row, row0)):
            if (q - q0).length > 1e-6:
                row[k] = q + (q - q0).normalized() * 0.026
    p.measure()
    return [p]


# --- L5 chest chains --------------------------------------------------------------------------------------------------


def chest_chains(breast):
    """Two brass bosses (a crown in each) on the upper chest, two iron chains of different sag between them."""
    pcs = []
    bvh = grid_bvh([breast])
    pts = []
    for sx, z in (((1.0, 1.40), (-1.0, 1.33)) if zv3() else ((1.0, 1.52), (-1.0, 1.47))):
        o = Vector((sx * 0.50, -2.0, z))
        h = bvh.ray_cast(o, Vector((0, 1, 0)), 4.0)
        c = (h[0] if h[0] is not None else Vector((sx * 0.5, -0.5, z))) + Vector((0, -0.012, 0))
        n = (h[1] if h[0] is not None else Vector((0, -1, 0))).normalized()
        pts.append((c, n))
        pcs.append(disc_grid(c + n * 0.01, n, Z, 0.085, f"boss_{'L' if sx > 0 else 'R'}", "L5_Ozdoby", "metal",
                             "boss", "UpperTorso", rows=5, cols=6, dome=0.03, thick=0.02, lining="brass",
                             lslot="metal"))
    (a, na), (b, nb) = pts

    def draped(p0, p2, sag, name, wire, seg, style):
        p1 = (p0 + p2) / 2 + sag
        path = []
        for k in range(seg + 1):
            t_ = k / seg
            q = ((1 - t_) ** 2) * p0 + 2 * (1 - t_) * t_ * p1 + t_ * t_ * p2
            h = bvh.ray_cast(Vector((q.x, -2.0, q.z)), Vector((0, 1, 0)), 4.0)
            if h[0] is not None:
                q.y = min(q.y, h[0].y - wire - 0.022)
            path.append(q)
        return Piece(name, "L5_Ozdoby", "metal", style, "UpperTorso",
                     rows=G.tube_rows(path, wire, 3, closed_path=False), closed=True, uvmode="norm",
                     inside=(p0 + p2) / 2)
    pcs.append(draped(a + na * 0.03, b + nb * 0.03, Vector((0, -0.04, -0.34)), "chain_chest0", 0.022, 14,
                      "chain_brass" if zv2() else "chainlinks"))
    pcs.append(draped(a + na * 0.03 + Vector((0, 0, -0.03)), b + nb * 0.03 + Vector((0, 0, -0.02)),
                      Vector((0, -0.03, -0.15)), "chain_chest1", 0.016, 10, "chainlinks"))
    return pcs


# --- L6 extras ------------------------------------------------------------------------------------------------------


def poleyn_spikes():
    pcs = []
    for side, sx, L in (("Left", 1.0, 0.15), ("Right", -1.0, 0.11)):
        ck = Vector((sx * 0.34, -0.245, -1.02))
        pcs += spike(ck + Vector((0, -0.11, 0.0)), Vector((sx * 0.15, -1.0, 0.25)), L, 0.035, f"poleyn_spike_{side}",
                     "L6_Buty", w_knee(side))
    return pcs


# --- L7 helm ----------------------------------------------------------------------------------------------------------

HEAD_C = Vector((0.0, 0.0, 2.54))
HORNS = {
    # tapering horns from the temples: out, then up and back (v1a, "tyrant"); v1b sweeps forward like a bull's
    "up": [(0.60, 0.06, 2.92), (0.86, 0.10, 2.98), (1.08, 0.12, 3.12), (1.20, 0.10, 3.34), (1.22, 0.06, 3.56),
           (1.16, 0.02, 3.74), (1.06, 0.00, 3.86)],
    "bull": [(0.60, 0.04, 2.92), (0.88, 0.06, 2.96), (1.12, 0.02, 3.06), (1.28, -0.10, 3.22), (1.32, -0.24, 3.40),
             (1.26, -0.36, 3.54), (1.14, -0.44, 3.62)],
}


def helm(body):
    """The horned iron crown-helm, open face (the face decal stays visible): a domed crown with fluting, a neck and
    cheek guard round the back and sides, a brass-rimmed brow band with five uneven crown spikes in front, two horns.
    Rigid on Head (a head accessory, removable in the wardrobe)."""
    hb = head_bvh(body)
    wt = w_fixed({"Head": 1.0})
    pcs = []
    crown = [(2.84, 0.660), (2.92, 0.664), (3.00, 0.648), (3.09, 0.610), (3.17, 0.535), (3.235, 0.420),
             (3.275, 0.27)]
    rows = [G.ring(Vector((0, 0, z)), a, a, 3.0, 20) for z, a in crown]
    push_out_head(rows, hb, 0.03, HEAD_C)
    pcs.append(Piece("helm_crown", "L7_Helm", "steel", "helm", wt, rows=rows, closed=True,
                     caps=(None, Vector((0, 0, 3.30))), inside=HEAD_C))
    guard = [(2.30, 0.690), (2.40, 0.676), (2.56, 0.668), (2.72, 0.664), (2.86, 0.660)]
    op = 32.0 if zv3() else 38.0  # v3: the cheek guards further to the sides (more face, no blinders)
    rows = [G.ring(Vector((0, 0.01, z)), a, a, 3.0, 15, -op, 180.0 + op) for z, a in guard]
    push_out_head(rows, hb, 0.025, HEAD_C)
    pcs.append(Piece("helm_guard", "L7_Helm", "steel", "helm_guard", wt, rows=rows, closed=False, inside=HEAD_C,
                     double={"thick": 0.02, "style": "steel_in", "slot": "steel", "density": 0.3}))
    band = [(2.79, 0.686), (2.825, 0.700), (2.90, 0.700), (2.935, 0.684)]
    rows = [G.ring(Vector((0, 0, z)), a, a, 3.0, 20) for z, a in band]
    push_out_head(rows, hb, 0.05, HEAD_C)
    pcs.append(Piece("helm_band", "L7_Helm", "steel", "helm_band", wt, rows=rows, closed=True, inside=HEAD_C))
    # five crown spikes on the brow band's front, uneven heights and lean
    for k, (ang, L, r, lean) in enumerate(((-90.0, 0.50, 0.06, 0.0), (-63.0, 0.33, 0.05, 0.14),
                                           (-116.0, 0.38, 0.052, -0.16), (-37.0, 0.22, 0.044, 0.26),
                                           (-141.0, 0.18, 0.04, -0.3))):
        x, y = G.se(math.radians(ang), 0.70, 0.70, 3.0)
        base = Vector((x, y, 2.90))
        d = Vector((lean + 0.18 * x, -0.28, 1.0))
        pcs += spike(base, d, L, r, f"helm_spike_{k}", "L7_Helm", wt)
    path0 = HORNS["bull" if zb() else "up"]
    for sx in (1.0, -1.0):
        path = [Vector((sx * x, y, z)) for x, y, z in path0]
        rad = lambda t: 0.105 * (1 - t) ** 0.9 + 0.012  # noqa: E731
        rows = G.tube_rows(path, rad, 5, closed_path=False)
        pcs.append(Piece(f"horn_{'L' if sx > 0 else 'R'}", "L7_Helm", "horn", "horn", wt, rows=rows, closed=True,
                         uvmode="norm", caps=(path[0] - (path[1] - path[0]).normalized() * 0.02,
                                              path[-1] + (path[-1] - path[-2]).normalized() * 0.05),
                         share="horn"))
        pcs.append(ring_tube(path[1] - (path[1] - path[0]) * 0.55, path[1] - path[0], 0.112, 0.022,
                             f"horn_ring_{'L' if sx > 0 else 'R'}", "L7_Helm", "metal", "brass", wt, n=8, sides=3,
                             share="horn_ring"))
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
    sk = skirt(body)
    pcs += sk
    cu = cuirass(body)
    pcs += cu
    pcs += faulds(body)
    gg = gorget(body)
    for p in gg:
        p.layer = "L3_Napiersnik"
    pcs += gg
    pcs += collar_spikes(body, gg)
    pl = pauldron_zl(body, 1.0)
    pr = pauldron_zl(body, -1.0)
    pcs += pl + pr
    ap = arm_plates(body)
    pcs += ap
    pcs += couter_spikes()
    pcs += leg_plates(body)
    if not zv2():  # v2: none (seen from the front the cone's lit tip read as an eye on the knee)
        pcs += poleyn_spikes()
    pcs += sabatons(body)
    bl = belt_zl(body)
    pcs += bl
    pcs += tassets(body)
    under = [cu[1]] + list(gg) + [p for p in sl] + [p for p in ap if p.name.startswith(("vambrace", "couter"))] + [p for p in bl if p.name == "belt"] + \
        [p for p in sk if p.name == "skirt_back"]
    pcs += cape_full(body, [p for p in under if p.kind == "grid"])
    pcs += chest_chains(cu[0])
    pcs += helm(body)
    return pcs


TITLES = {
    "v1a": "Zelazny Lord v1a 'Tyran' - pelna poszarpana peleryna, symetryczne naramienniki z kolcami, rogaty helm, "
           "bordowe poly z przodu",
    "v1b": "Zelazny Lord v1b 'Zdobywca' - asymetryczne naramienniki (lewy ogromny), peleryna do kolan, waska bordowa "
           "szarfa z przodu, helm z rogami byka",
    "v3": "Zelazny Lord v3 - v2 + jasne starte czubki kolcow, mosiezna korona w znaku na pelerynie, lancuch nizej, "
          "spokojniejszy napiersnik, nierowne nity, szersze otwarcie helmu",
    "v2": "Zelazny Lord v2 - v1a + szarfa z v1b, wyzsze kolce (lekka asymetria), wieksze kolce na obojczykach, "
          "mosiezny lancuch na piersi, glebsze rozdarcia peleryny",
}

LAYER_NAMES = {"L1_Kolczuga": "kolczuga: rekawy, korpus w szczelinach pod pachami, fartuch kolczy, nogawice (ciemna)",
               "L2_Szata": "bordowa welna: poly z przodu (v1b szarfa) i tyl spodnicy, poszarpane dolne brzegi",
               "L3_Napiersnik": "czernione zelazo: napiersnik (grzbiet, zlobienia, trawiona korona z mosiadzem), "
                                "naplecznik, 2 faldy, obojczyk (3 lamy), 4 kolce na obojczykach",
               "L3_Naramienniki": "dwa naramienniki: 3 zachodzace plyty + 2 lamy, kolce rozne (mosiezne kolnierze)",
               "L3_Rece": "nalokietniki z kolcem, karwasze, rekawice plytowe",
               "L4_Pas": "pas (skora) z ciezka mosiezna klamra z korona, cwieki nierowno, nabiodrki 2x2, lancuch "
                         "na biodrze",
               "L5_Peleryna": "pelna poszarpana peleryna (bordo, podszewka ciemna), znak korony i miecza z tylu",
               "L5_Ozdoby": "dwa lancuchy przez piers miedzy mosieznymi guzami z korona",
               "L6_Buty": "nakolanniki z kolcem, nagolenniki, trzewiki plytowe",
               "L7_Helm": "rogaty helm-korona (sztywny na Head, do zdjecia w garderobie, osobne akcesorium)"}


LAYER_NAMES_V2 = {
    "L2_Szata": "bordowa welna: waska szarfa z przodu z korona + poszarpane poly pod nabiodrkami, tyl spodnicy",
    "L3_Napiersnik": "czernione zelazo: napiersnik (grzbiet, zlobienia, trawiona korona z mosiadzem), naplecznik, "
                     "2 faldy, obojczyk (3 lamy), 5 kolcow na obojczykach (3 lewe, 2 prawe, mosiezne kolnierze)",
    "L3_Naramienniki": "dwa naramienniki (lewy 1.2x, prawy 1.1x): 3 zachodzace plyty + 2 lamy, 4 + 3 kolce roznej "
                       "dlugosci (0.24-0.74) z mosieznymi kolnierzami",
    "L5_Ozdoby": "mosiezny i zelazny lancuch przez piers (rozny zwis) miedzy mosieznymi guzami z korona",
    "L6_Buty": "nakolanniki, nagolenniki, trzewiki plytowe"}


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    K.CAPE_SWING.update(CAPE_SWING_ZL)
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(variant, body)
    sty = styles(variant)
    K.CFG.update({"bg": BURG_D, "glow": [], "shadow_prefixes": ("chain_",), "shadow_rims": (),
                  "receivers": ("L2_Szata", "L3_Napiersnik"),
                  "title_roblox": f"Zelazny Lord {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.3
    if os.environ.get("ZL_TRIS"):
        est = []
        for p in pcs:
            if p.kind == "grid":
                R, C = len(p.rows), len(p.rows[0])
                t = (R - 1) * (C if p.closed else C - 1) * 2 * (2 if p.double else 1)
                t += sum(C for c in (p.caps or ()) if c is not None)
            else:
                t = len(p.faces) * 2
            est.append((t, p.layer, p.name))
        for t, l, n in sorted(est, reverse=True):
            print(f"   tris~ {t:5d} {l:16s} {n}")
    density = G.pack(pcs, ATLAS, mode="guillotine")
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    mx = albedo.max(axis=2, keepdims=True)
    albedo = albedo * np.where(mx > 0.94, (0.94 + (mx - 0.94) * 0.3) / np.maximum(mx, 1e-4), 1.0)
    atlas_img = K.to_image(f"zl_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new(f"zl_{variant}_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mr_img = bpy.data.images.new(f"zl_{variant}_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new(f"zl_{variant}_emtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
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
    result_clip = K.check_clipping(body, [o for o in objs if o.name != "L7_Helm"]) if check else {}
    helm_in = helm_inside_head(body, [o for o in objs if o.name == "L7_Helm"]) if check else 0
    K.bake_ao(objs, ao_img, 8 if fast else 24)
    ao = K.read_image(ao_img)[..., 0]
    covered = ao < 0.999
    aoa = np.where(covered, ao, 1.0)
    shade = 0.42 + 0.58 * np.clip(K.blur(aoa, 1.2), 0, 1) ** 0.9
    for p in pcs:
        if p.double and p.rect_in is not None and p.double.get("style") in ("cape_lining", "skirt_lining"):
            x, y, w, h = [int(v) for v in p.rect_in]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            shade[sl] = 0.80 + 0.20 * np.clip(K.blur(aoa, 3.0), 0, 1)[sl]
    flatten_ao(pcs, shade)
    final = albedo * shade[..., None]
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    atlas_img = bpy.data.images.load(apath)
    atlas_img.name = f"zl_{variant}_atlas"
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.name.endswith("_albedo"):
                n.image = atlas_img
            elif n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
    glb = os.path.join(out, f"{variant}_zelazny_lord.glb")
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
              "atlas_use": round(used / float(ATLAS * ATLAS), 3), "widths": K.silhouette_widths(objs)}
    if os.path.exists(empath):
        os.remove(empath)
    if check:
        result["clip"] = sum(result_clip.values())
        result["clip_by_pose"] = {pose: sum(v for k, v in result_clip.items() if k[0] == pose)
                                  for pose in ("rest", "walk", "run")}
        result["clip_pieces"] = {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in
                                 sorted(result_clip.items(), key=lambda kv: -kv[1])}
        result["helm_in_head"] = helm_in
    if render:
        only = os.environ.get("ZL_ONLY", "sheet,close,player,front,roblox").split(",")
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


def helm_inside_head(body, objs):
    """The helm is rigid on the head: counts its vertices inside the head (rest pose, the same parity test)."""
    if not objs:
        return 0
    bv = K.body_part_bvhs(body, ("Head",))["Head"]
    n = 0
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            if K.depth_inside(bv, ev.matrix_world @ v.co) > 0.012:
                n += 1
        ev.to_mesh_clear()
    print("  helm vertices inside the head:", n)
    return n


def measurements(variant, r):
    def count(prefix):
        return sum(1 for n in r["pieces"] if n.startswith(prefix) and not n.endswith("_collar"))
    tris = r["tris"]
    no_helm = sum(v for k, v in tris.items() if k != "L7_Helm")
    return {
        "rzecz": "postac.zelazny_lord", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": tris, "trojkaty_razem": r["total"], "trojkaty_bez_helmu": no_helm,
        "trojkaty_helm": tris.get("L7_Helm", 0),
        "limity": {"stroj": 12000, "stroj_brief": 11700, "warstwa": 4000, "ozdoba_glowy": 1500},
        "w_limicie": r["total"] <= 11700 and max(tris.values()) <= 4000 and tris.get("L7_Helm", 0) <= 1500,
        "warstwy": dict(LAYER_NAMES, **(LAYER_NAMES_V2 if variant in ("v2", "v3") else {})),
        "warstwy_eksport": "kazda warstwa to osobny obiekt w GLB; L7_Helm to akcesorium glowy (sztywne, Head), "
                           "mozna je pominac bez zmiany reszty",
        "materialy": {"czernione zelazo (grafit, chlodny polysk, wytarte krawedzie)": IRON,
                      "kolczuga ciemna": MAIL_D, "welna bordowa (peleryna, poly)": BURG,
                      "podszewka": LINING, "skora pasa": LEATHER_Z, "rog (helm)": HORN,
                      "stary mosiadz (cieply akcent)": BRASS_O},
        "akcesoria": {"rogaty helm-korona (do zdjecia)": 1, "kolce naramiennikow": count("pauldron_L_spike") +
                      count("pauldron_R_spike"), "kolce na obojczykach": count("collar_spike"),
                      "kolce nalokietnikow i nakolannikow": count("couter_spike") + count("poleyn_spike"),
                      "lancuchy przez piers": 2, "lancuch na biodrze": 1, "mosiezne guzy z korona": 2,
                      "klamra z korona": 1, "cwieki pasa": count("stud_"), "nabiodrki": count("tasset_")},
        "kosci_peleryny": [b[0] for b in cape_chain()],
        "tekstury": {"atlas": f"1024 ({variant}_atlas.png)", "normal": f"1024 ({variant}_normal.png)",
                     "mr": f"512 ({variant}_mr.png)", "emisja": "brak (Roblox: kolor, normal, MR)",
                     "wykorzystanie_atlasu": r.get("atlas_use")},
        "szerokosci_studs": r["widths"],
        "gestosc_tekseli_px_na_stud": round(r["density"], 1),
        "przebicia": {"metoda": "wierzcholki stroju wewnatrz czesci ciala (parzystosc 3 promieni, glebiej niz 0.012 "
                                "studa), pozy rest, walk i run (udo +-46, kolano 62), peleryna z wychyleniem "
                                "segmentow Cape1..4 (chod 8/6/6/7 st., bieg 22/14/12/14 st.); helm osobno w glowie "
                                "(sztywny)",
                      "rest": r.get("clip_by_pose", {}).get("rest"), "walk": r.get("clip_by_pose", {}).get("walk"),
                      "run": r.get("clip_by_pose", {}).get("run"), "helm_w_glowie": r.get("helm_in_head"),
                      "elementy": r.get("clip_pieces", {})},
    }


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v3")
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
