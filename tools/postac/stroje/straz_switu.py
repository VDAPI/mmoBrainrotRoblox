"""Outfit "Straz Switu" (postac.straz_switu, cosmetic outfit_cleric_dawnguard): the old Dawnguard on body B, a priest
in arms. A cheaper shop skin (600): no light, no moving bones, one strong signature.

Signature: a small wing of eagle feathers on each shoulder, raised slantwise, set in a gilded socket; a few feathers
are broken and bound with a thong. The wings stand in the plane of the shoulders (y < 0.35), so they read broadside from
the player's camera and leave the back free for a weapon.

Layers (one mesh each, one 1024 atlas for all):
  L1_Spodnia    linen collar, narrow slate sleeves, linen wraps on the forearms and hands, trousers
  L2_Tunika     white knee-length tunic slit at the sides, bell sleeves, the ochre band down the middle (front, back)
  L3_Kolczuga   mail under the arms, short mail sleeves
  L4_Zbroja     gilded breastplate and backplate with side straps, gorget, pauldrons
  L5_Skrzydla   the feathers, their sockets, the thongs
  L6_Pas        belt, oil lamp, prayer cord, pouch
  L7_Buty       leather boots, gilded greaves

Geometry kit, painter and render rig: Pielgrzym v7 (pielgrzym_geo / _paint / _kit); helpers: straz_switu_kit.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/straz_switu.py --templates DIR --out DIR [--variant v1a|v1b|v2|v3]
     [--no-render] [--fast] [--shots front,back,...] [--obok label=png|glb,...] [--hair]
"""

import argparse
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(os.path.dirname(HERE)), "layered")):
    sys.path.insert(0, _p)

import bpy  # noqa: E402,I001
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import pielgrzym as R  # noqa: E402
import pielgrzym_geo as G  # noqa: E402
import pielgrzym_kit as K  # noqa: E402
import pielgrzym_paint as P  # noqa: E402
import straz_switu_kit as T  # noqa: E402
import zelazny_lord_paint as ZP  # noqa: E402
from pielgrzym_geo import Piece, X, Y, Z, interp, lerp, ss  # noqa: E402

ATLAS = K.ATLAS
K.SLOTS += ["gold", "mail", "feather"]
K.SLOT_PROPS.update({"gold": (0.58, 0.55, 0.0, 0.0), "mail": (0.55, 0.65, 0.0, 0.0), "feather": (0.86, 0.0, 0.0, 0.0),
                     "wool": (0.92, 0.0, 0.0, 0.0)})
K.SLOTS.append("wool")
R.VARIANT = "v7"

WHITE, WHITE_L, WHITE_D = "#BFB49F", "#DDD4C2", "#8C8069"
OCHRE, OCHRE_L, OCHRE_D = "#9D7033", "#CBA35A", "#694619"
THREAD = "#E3D3AC"
GOLD, GOLD_L, GOLD_D, PIT = "#9C7941", "#CDB27A", "#5E472A", "#2C2115"
SLATE, SLATE_L, SLATE_D = "#5E6670", "#87909A", "#3E454E"
LINEN, LINEN_D = "#BBAE90", "#8F8266"
LEATHER, LEATHER_L, LEATHER_D = "#5A3D28", "#86603F", "#33231A"
CREAM, TAWNY, UMBER = "#D2C2A0", "#9C7C52", "#3A2A1C"

CFG = {
    "v1a": dict(wing="fan", fauld=False),
    "v1b": dict(wing="arm", fauld=True),
}
CFG["v2"] = dict(CFG["v1a"])
CFG["v3"] = dict(CFG["v1a"], pale=True)  # a pale wing with a dark fringe: v2's many dark tips read as gravel at 35 studs
CFG["v4"] = dict(CFG["v3"], polish=True)  # v3 (accepted) for the game: the backplate's low third, the hem in the run
VARIANT = "v4"
TITLES = {
    "v1a": "Straz Switu v1a - skrzydelka jak wachlarz z grzbietu naramiennika",
    "v1b": "Straz Switu v1b - skrzydelka na uniesionym zlotym ramieniu, fartuch z folg",
    "v2": "Straz Switu v2 - jak v1a: pelny napiersnik, haft i laty na tunice, pas bez zalaman w biegu",
    "v4": "Straz Switu v4 - jak v3: naplecznik z luskami i listwa z nitami, dol odsuniety od nog w biegu",
    "v3": "Straz Switu v3 - jasne, wieksze skrzydelka z ciemnym brzegiem, jasniejsze stare zloto, dol odsuniety od nog",
}


def pale():
    return cfg().get("pale", False)


def cfg():
    return CFG[VARIANT]


def v4():
    return cfg().get("polish", False)


# the tunic's skirt (R.skirt_at reads these)
R.SK_Z = [0.56, 0.20, -0.065, -0.40, -0.74, -1.02, -1.40]
R.SK_A = [0.680, 0.720, 0.770, 0.830, 0.885, 0.930, 0.960]
R.SK_B = [0.440, 0.462, 0.505, 0.556, 0.600, 0.632, 0.660]
HEM = -1.02


# ---------------------------------------------------------------------------------------------------------------
# weights


def skirt_w(p):
    """The tunic below the belt: the front hangs from the thighs, the back follows the shin a little."""
    front = ss(0.20, -0.40, p.y)
    # a wide turn from one leg to the other: the ochre band in the middle stays one straight cloth in a stride
    w = K.w_trunk(p, 0.64, lerp(1.0, 0.15, front))
    legs = sum(v for b, v in w.items() if "Leg" in b)
    if legs <= 0:
        return w
    k = 0.22 * ss(0.45, 1.0, abs(p.x) / (math.hypot(p.x, p.y) or 1.0))
    w = {b: v * (1 - k) if "Leg" in b else v for b, v in w.items()}
    w["LowerTorso"] = w.get("LowerTorso", 0.0) + legs * k
    return w


def shoulder_w(side):
    def f(p):
        k = ss(0.66, 1.10, abs(p.x)) * ss(1.60, 1.20, p.z) * 0.62
        return {"UpperTorso": 1 - k, side + "UpperArm": k}
    return f


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def tint(cv, k, col):
    k = np.clip(k, 0, 1)[..., None]
    cv.img = cv.img * (1 - k) + P.hexf(col)[None, None, :] * k


def rim_dist(cv, edges=True):
    d = np.minimum(cv.sv, cv.H - cv.sv)
    return np.minimum(d, np.clip(cv.edge, 0, None)) if edges and not cv.closed else d


def old_gold(rim=0.030, border=0.0, seed=1, scratches=26, dents=3, recess=0.5, engrave=None, rivets=None, wear=0.22,
             col=GOLD):
    """Gilding a hundred years old: brown in the hollows and under the rolled rim, rubbed paler on the ridges, thin
    dark scratches, shallow dents, copper showing at the edges. border: an engraved line that far from the rim."""
    def f(cv):
        rg, rnd = np.random.default_rng(seed), random.Random(seed)
        P.base(cv, col, weave=0.0, mottle=0.10)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.16), rg)
        n2 = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.035), rg)
        cv.mul(0.84 + 0.26 * np.clip(cv.V, 0, 1))
        tint(cv, np.clip(n * 0.8 + n2 * 0.45 - 0.05, 0, 1) * recess, GOLD_D)
        tint(cv, np.clip(-n * 0.7 + n2 * 0.6 - 0.35, 0, 1) * wear * 1.6, GOLD_L)
        for _ in range(dents):
            cx, cy = rnd.uniform(-0.8, 0.8) * cv.W / 2, rnd.uniform(0.2, 0.8) * cv.H
            r = rnd.uniform(0.04, 0.085)
            q = np.hypot(cv.su - cx, cv.sv - cy) / r
            g = np.exp(-q ** 2 * 1.4)
            cv.hgt = cv.hgt - 0.7 * g
            cv.mul(1 - 0.22 * g * np.clip(0.6 + (cv.sv - cy) / r, 0, 1.4) + 0.16 * np.exp(-((q - 1.1) / 0.3) ** 2)
                   * np.clip(-(cv.sv - cy) / r, 0, 1))
        if engrave:
            engrave(cv)
        d = rim_dist(cv)
        if border:
            for b, w in ((border, 0.008), (border + 0.045, 0.006)):
                g = np.exp(-((d - b) / w) ** 2)
                tint(cv, g * 0.8, PIT)
                cv.hgt = np.minimum(cv.hgt, -0.6 * g)
        if rim:
            t = np.clip(d / rim, 0, 1)
            m = d < rim
            roll = np.sin(math.pi * np.clip(t * 0.9 + 0.1, 0, 1))
            cv.img = np.where(m[..., None], P.hexf(GOLD)[None, None, :] * (0.62 + 0.62 * roll)[..., None]
                              * (1 + 0.12 * n2)[..., None], cv.img)
            cv.hgt = np.where(m, 0.9 * roll, cv.hgt)
            tint(cv, np.exp(-((d - rim - 0.004) / 0.009) ** 2) * 0.85, PIT)
            tint(cv, np.exp(-np.clip(d - rim, 0, None) / 0.045) * (d > rim) * (0.42 + 0.3 * n), GOLD_D)
            tint(cv, m * np.clip(n2 * 1.6 - 0.55, 0, 1) * 0.6, "#6E4A2C")

        def draw(dr):
            lw = max(1, int(cv.ppu * 0.005))
            for _ in range(scratches):
                x0, y0 = rnd.random() * cv.w, rnd.random() * cv.h
                a = rnd.uniform(-0.7, 0.7) + (math.pi / 2 if rnd.random() < 0.3 else 0)
                L = rnd.uniform(0.03, 0.15) * cv.ppu
                e = (x0 + math.cos(a) * L, y0 + math.sin(a) * L)
                dr.line((x0, y0, *e), fill=(52, 38, 20, 135), width=lw)
                if rnd.random() < 0.45:
                    dr.line((x0, y0 + lw, e[0], e[1] + lw), fill=(214, 184, 122, 95), width=lw)
        cv.overlay(draw, relief=0.0)
        if rivets:
            inset, gap = rivets

            def dots(dr):
                pts = []
                for sv in (inset, cv.H - inset):
                    h = cv.half_at(sv) - inset
                    m = max(2, int(2 * h / gap))
                    pts += [(lerp(-h, h, (k + 0.5) / m), sv) for k in range(m)]
                if not cv.closed:
                    m = max(1, int((cv.H - 2 * inset) / gap))
                    for k in range(m):
                        sv = inset + (cv.H - 2 * inset) * (k + 0.5) / m
                        pts += [(s * (cv.half_at(sv) - inset), sv) for s in (-1, 1)]
                r = 0.017 * cv.ppu
                for a, b in pts:
                    x, y = cv.px(a, b)
                    dr.ellipse((x - r * 1.6, y - r * 1.4, x + r * 1.6, y + r * 1.8), fill=(38, 28, 16, 210))
                    dr.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf("#A98648")))
                    dr.ellipse((x - r * .6, y - r * .7, x + r * .1, y), fill=P.rgb8(P.hexf("#DDC288")))
            cv.overlay(dots, relief=0.9)
    return f


def dawn_flutes(n=13, foot=0.42, lo=0.10, hi=0.84, amount=0.30, step=8.0):
    """Fluting that fans up from a point under the belt over the chest like the first rays (no wheel, no disc).
    foot: how far under the plate that point lies (studs), step: degrees between two flutes."""
    def f(cv):
        ang = np.degrees(np.arctan2(cv.su, cv.sv + foot)) / step
        k = np.round(ang)
        q = np.abs(ang - k) * 2  # 1 in the groove between two rays
        top = np.where(k % 2 == 0, hi, hi - 0.17)
        on = np.clip((top + 0.05 * (1 - q) - cv.V) / 0.02, 0, 1) * np.clip((cv.V - lo) / 0.05, 0, 1) * (
            np.abs(ang) < n / 2) * np.clip((rim_dist(cv) - 0.13) / 0.02, 0, 1)
        g = np.exp(-((1 - q) / 0.13) ** 2) * on
        r = np.exp(-(q / 0.45) ** 2) * on
        tint(cv, g * 0.80, PIT)
        tint(cv, r * amount * 0.8, GOLD_L)
        cv.mul(1 - 0.20 * np.clip(q - 0.35, 0, 1) * on)
        cv.hgt = cv.hgt + 0.6 * r - 0.7 * g
    return f


def scale_feathers(rows=4, w=0.15, lo=0.20, hi=0.95):
    """Engraved down feathers, one row over the next, on the top plate of the pauldron and on the backplate."""
    def f(cv):
        h = cv.H * (hi - lo) / rows
        k = (cv.sv - cv.H * lo) / h
        on = (k > 0) & (k < rows)
        best = np.full_like(cv.V, 9.0)
        shade = np.zeros_like(cv.V)
        vein = np.zeros_like(cv.V)
        for j in range(rows, -1, -1):  # lower rows are drawn last: the upper row covers the root of the one below
            y = k - j  # 0 at this row's tip line
            u = cv.su / w + 0.5 * (j % 2)
            cu = (u - np.round(u)) * 2
            tip = -0.05 + 0.62 * np.abs(cu) ** 2.0
            inside = (y > tip) & (y < 1.25)
            dd = np.where(inside, y - tip, best)
            m = inside & (best > 8)
            best = np.where(m, dd, best)
            shade = np.where(m, np.clip(1 - (y - tip) / 0.9, 0, 1), shade)
            vein = np.where(m, np.exp(-(cu / 0.10) ** 2), vein)
        line = np.exp(-(best / 0.10) ** 2) * on
        tint(cv, line * 0.72, PIT)
        cv.mul(1 + on * (0.22 * shade - 0.07))
        tint(cv, vein * on * 0.22, PIT)
        cv.hgt = cv.hgt + on * (0.55 * shade - 0.8 * line)
    return f


def back_engrave(cv):
    """v4's backplate: the feathers down to a riveted belt of plate along the waist (v3's low third was bare, with dents)."""
    lo, hi = 0.150, 0.300  # the riveted band (studs over the lower edge)
    scale_feathers(7, 0.20, (hi + 0.035) / cv.H, 0.90)(cv)
    on = (cv.edge > 0.05).astype(np.float32)
    band = np.clip((cv.sv - lo) / 0.01, 0, 1) * np.clip((hi - cv.sv) / 0.01, 0, 1) * on
    cv.mul(1 + 0.10 * band)
    cv.hgt = cv.hgt + 0.5 * band
    for sv in (lo, hi):
        g = np.exp(-((cv.sv - sv) / 0.009) ** 2) * on
        tint(cv, g * 0.85, PIT)
        cv.hgt = np.minimum(cv.hgt, 0.4 - 1.0 * g)

    def dots(dr):
        sv = (lo + hi) / 2
        h = cv.half_at(sv) - 0.10
        m = max(2, int(2 * h / 0.17))
        r = 0.021 * cv.ppu
        for k in range(m):
            x, y = cv.px(lerp(-h, h, (k + 0.5) / m), sv)
            dr.ellipse((x - r * 1.6, y - r * 1.4, x + r * 1.6, y + r * 1.8), fill=(38, 28, 16, 210))
            dr.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf("#A98648")))
            dr.ellipse((x - r * .6, y - r * .7, x + r * .1, y), fill=P.rgb8(P.hexf("#DDC288")))
    cv.overlay(dots, relief=0.9)


def feather_paint(tip=0.66, col=CREAM, dark=UMBER, bars=3, splits=3, seed=1, streak=0.0):
    """One eagle feather, both faces (U 0..0.5 the front, 0.5..1 the back): fine barbs slanting to the tip, a thin
    shaft, a dark tip with an uneven border, a few tawny bars, dark slits where the barbs have come apart."""
    def f(cv):
        rg, rnd = np.random.default_rng(seed), random.Random(seed)
        x = (cv.U * 2) % 1.0 - 0.5
        wd = cv.W / 2
        dist = np.abs(x) * wd
        cv.img[:] = P.hexf(col)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), rg)
        s = cv.sv - dist * 1.35  # a barb is a line of constant s
        cell = rg.random(2048).astype(np.float32)
        idx = ((s + 0.006 * n) / 0.010 + 400).astype(int)
        barb = cell[np.clip(idx, 0, 2047)] * 2 - 1
        ph = np.sin(2 * math.pi * (s + 0.010 * n) / 0.030)
        for k in range(bars):
            c = lerp(0.24, tip - 0.10, k / max(1, bars - 1)) + rnd.uniform(-0.03, 0.03)
            g = np.exp(-((cv.V - c - 0.03 * n - 0.10 * np.abs(x)) / 0.024) ** 2)
            tint(cv, g * (0.55 + 0.25 * barb) * (0.45 + np.abs(x)), TAWNY)
        tint(cv, np.clip(np.abs(x) * 2 - 0.62, 0, 1) * (0.55 + 0.3 * n), TAWNY)
        edge = cv.V + 0.045 * n + 0.028 * barb - 0.16 * np.abs(x)
        k = np.clip((edge - tip + 0.075) / 0.08, 0, 1)
        tint(cv, k * 0.45, "#7A5836")
        tint(cv, np.clip((edge - tip) / 0.06, 0, 1) * 0.96, dark)
        if streak:
            tint(cv, np.exp(-(dist / 0.02) ** 2) * streak * np.clip(cv.V * 2, 0, 1), dark)
        cv.mul(1 + 0.060 * barb + 0.010 * ph)
        cv.hgt = 0.10 * ph + 0.10 * barb
        for _ in range(splits):
            s0, side = rnd.uniform(0.30, 0.86) * cv.H, rnd.choice((-1, 1))
            reach = rnd.uniform(0.10, 0.28)
            m = (np.sign(x) == side) & (np.abs(x) > reach)
            g = np.exp(-((s - s0) / (0.006 + 0.022 * np.clip(np.abs(x) - reach, 0, 1))) ** 2) * m
            tint(cv, g * (0.45 if pale() else 0.75), "#4A3826" if pale() else "#2A1F16")
            cv.hgt = cv.hgt - 0.6 * g
        shaft = 0.010 * (1.25 - cv.V)
        tint(cv, np.exp(-((dist - shaft * 1.9) / 0.006) ** 2) * 0.40, "#6B5236")
        on = np.clip(1.5 - dist / shaft, 0, 1) * (cv.V < 0.95)
        tint(cv, on * np.clip((tip - cv.V) / 0.10, 0, 1) * 0.65, "#C2AC82")
        tint(cv, on * np.clip((cv.V - tip) / 0.10 + 1, 0, 1) * 0.38, "#8A7250")
        cv.hgt = np.maximum(cv.hgt, np.exp(-(dist / shaft / 1.4) ** 2) * 0.8)
        cv.mul(lerp(0.72 if pale() else 0.55, 1.0, np.clip(cv.V / 0.30, 0, 1)))  # the shadow of the row above
        cv.mul(np.where(cv.U > 0.5, 0.95, 1.0))
    return f


def lay_star(items, col=THREAD):
    """The Dawnguard's eight-pointed star, embroidered: items = (height from the hem, radius)."""
    def f(cv):
        def draw(d):
            for sv, r in items:
                x, y = cv.px(0, sv)
                q = r * cv.ppu
                d.polygon(P.star_pts(x, y, q * 1.22, 8, 0.46, -90), fill=P.rgb8(P.hexf(OCHRE_D)))
                for k in range(8):  # long and short rays in turn, split down the middle (light / shade)
                    a = math.radians(-90 + 45 * k)
                    L = q * (1.0 if k % 2 == 0 else 0.66)
                    ca, sa = math.cos(a), math.sin(a)
                    b = q * 0.20
                    for sg, c in ((1, col), (-1, "#B99C64")):
                        d.polygon([(x, y), (x + ca * b * 1.3 - sa * b * sg, y + sa * b * 1.3 + ca * b * sg),
                                   (x + ca * L, y + sa * L)], fill=P.rgb8(P.hexf(c)))
        cv.overlay(draw, relief=0.4)
    return f


def lay_feather_stitch(sv0, sv1, gap=0.115, size=0.075):
    """A column of small embroidered feather barbs down the middle of the band."""
    def f(cv):
        def draw(d):
            lw = max(1, int(0.011 * cv.ppu))
            sv = sv0
            while sv < sv1:
                x, y = cv.px(0, sv)
                e = size * cv.ppu
                for sg in (-1, 1):
                    d.line((x, y, x + sg * e, y - e * 0.85), fill=P.rgb8(P.hexf(THREAD) * 0.92), width=lw)
                sv += gap
            d.line((*cv.px(0, sv0 - 0.03), *cv.px(0, sv1)), fill=P.rgb8(P.hexf(OCHRE_D)), width=max(1, lw))
        cv.overlay(draw, relief=0.3)
    return f


def lay_vine(fracs, sv0, col, amount=0.75, size=0.050, gap=0.105, seed=2):
    """Columns of embroidered down feathers beside the seams: the white cloth is never one empty field."""
    def f(cv):
        rnd = random.Random(seed)

        def draw(d):
            lw = max(1, int(0.009 * cv.ppu))
            c = (*P.rgb8(P.hexf(col)), int(255 * amount))
            for fr in fracs:
                sv, k = sv0, 0
                pts = []
                while sv < cv.H * 0.97:
                    x, y = cv.px(fr * cv.half_at(sv), sv)
                    pts.append((x, y))
                    e = size * cv.ppu * rnd.uniform(0.85, 1.15)
                    sg = 1 if k % 2 else -1
                    d.polygon([(x, y), (x + sg * e * 0.55, y - e * 0.95), (x + sg * e * 1.05, y - e * 1.25),
                               (x + sg * e * 0.95, y - e * 0.55)], fill=c)
                    sv += gap / 2
                    k += 1
                d.line(pts, fill=c, width=lw)
        cv.overlay(draw, relief=0.35)
    return f


def lay_mail(ring=0.052, col="#868B90", seed=3):
    def f(cv):
        ZP.mail(cv, col, ring, dark="#23262B")
        rg = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.25), rg)
        cv.mul(1 + 0.20 * n)
        tint(cv, np.clip(-n - 0.25, 0, 1) * 0.35, "#5A4030")
    return f


def lay_quilting(gap=0.13):
    def f(cv):
        P_ = np.abs(((cv.su / gap) % 1.0) - 0.5) * 2
        g = np.exp(-((1 - P_) / 0.12) ** 2)
        cv.mul((1 - 0.35 * g) * (0.92 + 0.12 * (1 - P_)))
        cv.hgt = cv.hgt - 0.5 * g
    return f


def lay_cord(pitch=0.05):
    return R.lay_rope(pitch)


# ---------------------------------------------------------------------------------------------------------------
# body clothes


TORSO = [(0.36, 0.724, 0.450, 0.00, 2.45), (0.62, 0.684, 0.438, 0.00, 2.45), (0.95, 0.780, 0.462, -0.012, 2.45),
         (1.26, 0.890, 0.476, -0.02, 2.5), (1.47, 0.910, 0.456, -0.01, 2.5), (1.625, 0.826, 0.414, 0.00, 2.45),
         (1.745, 0.656, 0.356, 0.01, 2.3), (1.84, 0.486, 0.312, 0.01, 2.1), (1.93, 0.400, 0.300, 0.01, 2.0)]


def torso_at(z):
    zs = [t[0] for t in TORSO]
    return [interp(z, zs, [t[k] for t in TORSO]) for k in (1, 2, 3, 4)]


def under(body):
    pcs = []
    prof = [(1.72, 0.60, 0.345), (1.82, 0.470, 0.300), (1.90, 0.335, 0.284), (1.985, 0.326, 0.280), (2.02, 0.288, 0.252)]
    pcs.append(Piece("collar", "L1_Spodnia", "linen", "collar", "UpperTorso", closed=True,
                     rows=[G.ring(Vector((0, 0.01, z)), a, b, 2.05, 14) for z, a, b in prof]))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(0.045, 0.200), (0.07, 0.226), (0.15, 0.218), (0.34, 0.232), (0.60, 0.240), (0.86, 0.236)]
        rows = [G.ring(Vector((sx * (0.955 + 0.05 * ss(0.8, 0.15, z)), 0, z)), r * 0.98, r, 2.1, 10) for z, r in prof]
        p = Piece("under_sleeve_" + side, "L1_Spodnia", "linen", "under_sleeve", K.w_arm(side), rows=rows, closed=True,
                  uvmode="norm", inside=Vector((sx * 0.98, 0, 0.4)))
        pcs.append(p)
        # linen wound round the palm and the back of the hand, the fingers free
        prof = [(-0.205, 0.136, 0.222, -0.040), (-0.17, 0.158, 0.244, -0.040), (-0.06, 0.164, 0.248, -0.036),
                (0.02, 0.166, 0.222, -0.022), (0.075, 0.190, 0.208, -0.006)]
        rows = [G.ring(Vector((sx * (0.95 + 0.02 * ss(-0.1, 0.07, z)), cy, z)), a, b, 2.3, 10) for z, a, b, cy in prof]
        h = Piece("hand_wrap_" + side, "L1_Spodnia", "linen", "hand_wrap", K.w_fixed({side + "Hand": 1.0}), rows=rows, closed=True,
                  uvmode="norm", inside=Vector((sx * 0.95, 0, -0.08)))
        fr = K.pose_frames(body, (side + "Hand",), poses=("rest",))
        K.push_out_body(h.rows, fr, h.weights, lambda q, sx=sx: Vector((q.x - sx * 0.95, q.y + 0.02, 0)).normalized(),
                        reach=0.08, tol=0.004)
        h.measure()
        pcs.append(h)
        prof = [(z, a, b, cy) for z, a, b, cy in R.TROUSER_PROF if z > -1.2]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a * 0.985, b * 0.985, 2.1, 10) for z, a, b, cy in
                [(-1.24, 0.288, 0.298, 0.01)] + prof]
        t = Piece("trousers_" + side, "L1_Spodnia", "linen", "trousers", K.w_leg(side), rows=rows, closed=True,
                  uvmode="norm")
        fr = K.pose_frames(body, ("LowerTorso", side + "UpperLeg", side + "LowerLeg"))
        K.push_out_body(t.rows, fr, t.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(),
                        reach=0.06, tol=0.01)
        t.measure()
        pcs.append(t)
    return pcs


def mail(body):
    pcs = []
    rows = [G.ring(Vector((0, cy, z)), a - 0.012, b - 0.012, n, 18) for z, a, b, cy, n in
            [(z, *torso_at(z)) for z in (0.40, 0.62, 0.86, 1.08, 1.28, 1.47, 1.625, 1.745)]]
    m = Piece("mail_torso", "L3_Kolczuga", "mail", "mail", R.torso_w, rows=rows, closed=True)
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    K.push_out_body(m.rows, fr, m.weights, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.08, tol=0.01)
    m.measure()
    pcs.append(m)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        rows = []
        for j, (z, r) in enumerate(((0.905, 0.334), (0.985, 0.330), (1.10, 0.322), (1.24, 0.310))):
            tc = 0.0 if sx > 0 else 180.0
            row = G.ring(Vector((sx * 0.957, 0, z)), r, r * 1.03, 2.1, 13, tc - 118, tc + 118)
            if j == 0:  # a hem that hangs unevenly
                for i, q in enumerate(row):
                    q.z += 0.022 * math.sin(2.2 * i + sx) + (0.03 if i % 5 == 0 else 0.0)
            rows.append(row)
        pcs.append(Piece("mail_sleeve_" + side, "L3_Kolczuga", "mail", "mail_sleeve", side + "UpperArm", rows=rows,
                         closed=False, inside=Vector((sx * 0.957, 0, 1.0))))
    return pcs


def sleeve(side, sx):
    """A bell sleeve to the elbow; the grid turns in at the mouth and runs up inside (no black gap round the arm)."""
    prof = [(0.52, 0.372), (0.60, 0.366), (0.74, 0.336), (0.90, 0.304), (1.06, 0.288), (1.22, 0.284), (1.34, 0.274)]
    amps = [0.030, 0.030, 0.026, 0.018, 0.010, 0.004, 0.0]
    rows, c = [], []
    for z, r in prof:
        k = ss(0.95, 0.52, z)
        cc = Vector((sx * (0.955 + 0.045 * k), 0, z))
        rows.append(G.ring(cc, min(r, 0.285 + 0.05 * k), r, 2.1, 16))
        c.append(cc)
    m = c[0]
    inn = [G.ring(m + Vector((-sx * 0.03, 0, 0.20)), 0.238, 0.246, 2.1, 16),
           G.ring(m + Vector((-sx * 0.004, 0, 0.014)), 0.320, 0.352, 2.1, 16)]
    rows, F = K.fold_rows(inn + rows, [m, m] + c, [0.0, 0.026] + amps, 6, phase=1.0 * sx)
    for i in range(16):  # the mouth dips behind the elbow
        for j, k in ((1, 1.0), (2, 1.0), (3, 0.6)):
            rows[j][i].z -= 0.055 * k * ss(-0.1, 0.35, rows[j][i].y)
    return Piece("sleeve_" + side, "L2_Tunika", "wool", "sleeve", K.w_arm(side), rows=rows, closed=True, fold=F,
                 inside=Vector((sx * 0.95, 0, 0.95)))


def blend_w(rows, W):
    """Weights ready made for the points of `rows`; any other point (the lining, the band, the fringe) takes the
    mean of its four nearest by distance, so a cloth that lies on another moves with it and not in steps."""
    pts = [q.copy() for row in rows for q in row]
    ws = [w for row in W for w in row]
    tree = KDTree(len(pts))
    for k, q in enumerate(pts):
        tree.insert(q, k)
    tree.balance()

    def f(p):
        near = tree.find_n(p, 4)
        if near[0][2] < 1e-5:
            return ws[near[0][1]]
        out = {}
        tot = sum(1 / d ** 2 for _, _, d in near)
        for _, k, d in near:
            for b, v in ws[k].items():
                out[b] = out.get(b, 0.0) + v / d ** 2 / tot
        return out
    return f


def clear_legs(rows, body, sg, W=None, extra=0.0, most=0.20, rounds=16):
    """Pushes the skirt off the striding legs (walk and run, both strides): every point is posed, measured against
    the posed legs, and the push is turned back into the rest pose, forwards or backwards only (sg = the side the
    panel faces), then shared with the neighbours. Returns the points' weights (taken before they moved)."""
    W = W or [[skirt_w(q) for q in row] for row in rows]
    legs = [s + p for s in ("Left", "Right") for p in ("UpperLeg", "LowerLeg")]
    frames = K.pose_frames(body, legs, ("walk", "run"))
    start = [[q.y for q in row] for row in rows]
    flip = {"Left": "Right", "Right": "Left"}

    def swap(w):
        return {next((flip[k] + b[len(k):] for k in flip if b.startswith(k)), b): v for b, v in w.items()}
    top = 0.0
    for _ in range(rounds):
        push = [[0.0] * len(row) for row in rows]
        for j, row in enumerate(rows):
            if row[0].z > 0.05:
                continue
            clear = extra + 0.085 + 0.060 * ss(-0.75, -1.0, row[0].z)  # the boots' cuffs and the greaves
            for i, q in enumerate(row):
                for m in (1.0, -1.0):  # the other stride = the mirrored point
                    p = Vector((q.x * m, q.y, q.z))
                    w = W[j][i] if m > 0 else swap(W[j][i])
                    for bvhs, mats in frames:
                        c = K.deform(p, w, mats)
                        out = (K.deform(p + Y * sg * 0.1, w, mats) - c).normalized()
                        for b in bvhs.values():
                            h = b.ray_cast(c + out * 1.2, -out, 1.2 + clear)
                            if h[0] is not None:
                                push[j][i] = max(push[j][i], min(0.03, clear - (c - h[0]).dot(out)))
        for j, row in enumerate(rows):
            for i, q in enumerate(row):
                near = [push[j][k] for k in (i - 1, i + 1) if 0 <= k < len(row)]
                near += [push[k][i] for k in (j - 1, j + 1) if 0 <= k < len(rows)]
                a = max(push[j][i], 0.55 * max(near))
                d = max(0.0, min(most, (q.y - start[j][i]) * sg + a))
                q.y = start[j][i] + sg * d
                top = max(top, d)
    print("  legs: the skirt moved out", round(top, 3))
    return W


def tunic(body):
    pcs = []
    zs = [HEM, -0.93, -0.76, -0.50, -0.20, 0.08, 0.32, 0.50]
    for name, t0, t1 in (("back", 0.0, 180.0), ("front", 180.0, 360.0)):
        rows, cents, amps = [], [], []
        for z in zs:
            a, b, cy, amp = R.skirt_at(z)
            g = 1.0 + 7.0 * ss(-0.05, -1.0, z)
            rows.append(G.ring(Vector((0, cy, z)), a, b, R.SK_N, 19, t0 + g, t1 - g))
            cents.append(Vector((0, cy, z)))
            for p in rows[-1]:  # room for the thigh of the striding leg
                if p.y < 0:
                    p.y -= 0.050 * ss(0.62, 0.35, abs(p.x)) * ss(0.12, -0.25, z)
            amps.append(amp * 1.45)
        rows, F = K.fold_rows(rows, cents, amps, 11, phase=0.4, edge_fade=0.10, closed=False)
        for i, p in enumerate(rows[0]):
            p.z += 0.022 * F[0][i]
        for e in (0, -1):
            T.round_corners(rows, (e,), 0.15, 0.36)
        W = clear_legs(rows, body, -1.0 if name == "front" else 1.0, extra=0.030 if v4() else 0.0)
        pcs.append(Piece("tunic_" + name, "L2_Tunika", "wool", "tunic_" + name, blend_w(rows, W), rows=rows,
                         closed=False, fold=F, double={"thick": 0.020, "style": "lining", "slot": "wool", "density": 0.4},
                         inside=Vector((0, 0, -0.3))))
    skirts = list(pcs)
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        p = sleeve(side, sx)
        K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0)))
        p.measure()
        pcs.append(p)
    for p in skirts:
        pcs += band(p, body)
    return pcs, skirts


def band(skirt, body):
    """The ochre band down the middle, a hand longer than the tunic, with a fringe; it lies on the skirt's folds."""
    back = skirt.name.endswith("back")
    sg = 1.0 if back else -1.0
    bvh = K.grid_bvh([skirt])
    zs = [-1.09, -1.00, -0.88, -0.66, -0.42, -0.16, 0.10, 0.32, 0.43]
    cols = (-1.0, -0.55, 0.0, 0.55, 1.0)
    rows, last = [], None
    for z in reversed(zs):
        w = lerp(0.185, 0.245, ss(0.4, -1.1, z))
        row, ys = [], []
        for c in cols:
            best = None
            for dx in (-0.05, 0.0, 0.05):
                for dz in (-0.04, 0.0, 0.04):
                    h = bvh.ray_cast(Vector((c * w + dx, sg * 3, z + dz)), Vector((0, -sg, 0)), 3.0)
                    if h[0] is not None:
                        best = h[0].y * sg if best is None else max(best, h[0].y * sg)
            ys.append(best)
        if any(v is None for v in ys):
            ys = [v + 0.022 for v in last]
        top = max(ys)
        ys = [max(v, top - 0.03) for v in ys]
        last = ys
        lift = (0.020, 0.032, 0.034, 0.032, 0.020)
        row = [Vector((c * w, sg * (v + lf), z)) for c, v, lf in zip(cols, ys, lift)]
        rows.append(row)
    rows = rows[::-1]
    n = "back" if back else "front"
    W = clear_legs(rows, body, sg, [[skirt.weights(q) for q in row] for row in rows],
                   *((0.045 if back else 0.010, 0.190 if back else 0.140) if v4() else (-0.040, 0.085)))
    for row in rows:  # one straight strip across
        far = max(q.y * sg for q in row)
        for q in row:
            q.y = sg * max(q.y * sg, far - 0.045)
    wt = blend_w(rows, W)
    F = [[-0.2, 0.1, 0.2, 0.1, -0.2] for _ in rows]
    b = Piece("band_" + n, "L2_Tunika", "wool", "band", wt, rows=rows, closed=False, fold=F, inside=Vector((0, 0, 0)),
              double={"thick": 0.014, "style": "lining_ochre", "slot": "wool", "density": 0.3}, share="band")
    e = rows[0]
    cut = [q.copy() for q in e]
    out = Vector((0, sg, 0))
    ln, off = (0.070, 0.060) if v4() and back else (0.10, 0.010)  # v4: off the shin that swings up behind in the run
    fr = [[q - Z * (ln + 0.018 * (k % 2)) + out * off for k, q in enumerate(cut)], [q + out * 0.004 for q in cut]]
    f = Piece("band_fringe_" + n, "L2_Tunika", "thread", "fringe", wt, rows=fr, closed=False, share="fringe",
              double={"thick": 0.012, "style": "fringe", "slot": "thread", "density": 0.5}, inside=Vector((0, 0, -1.1)))
    return [b, f]


# ---------------------------------------------------------------------------------------------------------------
# armour


def plate_arc(z, mid, span, out, cols):
    a, b, cy, n = torso_at(z)
    return G.ring(Vector((0, cy, z)), a + out, b + out, n, cols, mid - span, mid + span)


def cuirass(body):
    zs = [0.40, 0.445, 0.62, 0.82, 1.02, 1.22, 1.40, 1.55, 1.68, 1.78]
    spans = [82, 82, 82, 80, 74, 64, 56, 53, 54, 58]
    pcs = []
    for name, mid, sg, cols in (("breastplate", -90.0, -1.0, 17), ("backplate", 90.0, 1.0, 15)):
        rows = []
        for z, sp in zip(zs, spans):
            row = plate_arc(z, mid, sp, 0.036, cols)
            for i, q in enumerate(row):
                k = 1 - abs(i - (cols - 1) / 2) / ((cols - 1) / 2)
                if sg < 0:  # a deep chest and a soft keel
                    q.y -= 0.060 * ss(0.0, 0.8, k) * ss(0.55, 1.12, q.z) * (1 - ss(1.35, 1.72, q.z))
                    q.y -= 0.022 * k ** 6 * ss(0.5, 0.8, q.z) * (1 - ss(1.45, 1.7, q.z))
                else:  # two blades and the hollow of the spine
                    u = abs(i - (cols - 1) / 2) / ((cols - 1) / 2)
                    q.y += 0.034 * math.exp(-((u - 0.45) / 0.25) ** 2) * ss(0.75, 1.2, q.z) * (1 - ss(1.4, 1.7, q.z))
            for i in (0, -1):
                row[i] -= Vector((row[i].x, row[i].y, 0)).normalized() * 0.040
            rows.append(row)
        p = Piece(name, "L4_Zbroja", "gold", name, R.torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.1)))
        fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
        K.push_out_body(p.rows, fr, p.weights, lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.12, tol=0.006)
        p.measure()
        pcs.append(p)
    rows = [G.ring(Vector((0, 0.008, z)), a, b, 2.15, 16) for z, a, b in
            ((1.735, 0.690, 0.400), (1.765, 0.668, 0.392), (1.83, 0.530, 0.348), (1.90, 0.412, 0.318),
             (1.925, 0.416, 0.324))]
    pcs.append(Piece("gorget", "L4_Zbroja", "gold", "gorget", "UpperTorso", rows=rows, closed=True, uvmode="norm"))
    # the side straps: breastplate to backplate over the mail, a small buckle on each
    for side, sx in (("L", 1.0), ("R", -1.0)):
        for k, z in enumerate((0.60, 0.84)):
            strap = []
            for t in (-32.0, -12.0, 12.0, 32.0):
                a, b, cy, n = torso_at(z)
                o = 0.050 if abs(t) > 20 else 0.034
                x, y = G.se(math.radians(t), a + o, b + o, n)
                strap.append(Vector((sx * x, y + cy, z)))
            rows = [[q - Z * 0.036 for q in strap], [q + Z * 0.036 for q in strap]]
            pcs.append(Piece(f"side_strap_{side}{k}", "L4_Zbroja", "leather", "strap", R.torso_w, rows=rows, closed=False,
                             inside=Vector((0, 0, z)), share="side_strap"))
            c = strap[1].lerp(strap[0], 0.6) + Vector((sx * 0.010, -0.012, 0))
            d = Vector((sx * 1.0, -0.55, 0)).normalized()
            pcs += [buckle(f"side_buckle_{side}{k}", "L4_Zbroja", c, d, 0.050, 0.050, R.torso_w, "side_buckle")]
    if cfg()["fauld"]:
        for k, (z1, z0, out) in enumerate(((0.30, 0.13, 0.085), (0.16, -0.02, 0.070))):
            for nm, mid in (("front", -90.0), ("back", 90.0)):
                rows = []
                for z in (z0, z0 + 0.03, z1):
                    a, b, cy, _ = R.skirt_at(z)
                    rows.append(G.ring(Vector((0, cy, z)), a + out, b + out, R.SK_N, 13, mid - 72, mid + 72))
                pcs.append(Piece(f"fauld_{nm}{k}", "L4_Zbroja", "gold", "lame", "LowerTorso", rows=rows, closed=False,
                                 inside=Vector((0, 0, z0)), share="fauld",
                                 double={"thick": 0.018, "style": "plate_in", "slot": "leather", "density": 0.25}))
    return pcs


def buckle(name, layer, c, d, hw, hh, wt, share):
    """A small square frame buckle (four bars as one closed tube)."""
    side = Vector((-d.y, d.x, 0))
    path = [c + side * hw + Z * hh, c - side * hw + Z * hh, c - side * hw - Z * hh, c + side * hw - Z * hh]
    return Piece(name, layer, "gold", "brass", wt, rows=G.tube_rows(path, 0.013, 4, True), closed=True, uvmode="norm",
                 share=share, inside=c)


PC = Vector((0.86, 0.0, 1.30))  # the left pauldron's ellipsoid: centre, half axes
PRX, PRY, PRZ = 0.455, 0.465, 0.520


def pauldrons(body):
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        c = Vector((sx * PC.x, 0, PC.z))
        tc = 0.0 if sx > 0 else 180.0
        wt = shoulder_w(side)
        own = []
        for k, (z0, z1) in enumerate(((1.15, 1.45), (1.40, 1.70))):
            off = 0.026 * k
            rows = []
            spec = [(z0, 0.016 + off), (z0 + 0.03, 0.026 + off), (lerp(z0, z1, 0.5), 0.010 + off), (z1, off)]
            if k:
                spec += [(1.765, off), (1.803, off)]
            for z, o in spec:
                e = math.sqrt(max(0.02, 1 - ((z - c.z) / PRZ) ** 2))
                fl = 0.040 if k == 0 and z < z0 + 0.04 else 0.0
                half = 112.0 + 48.0 * ss(1.42, 1.78, z)
                rows.append(G.ring(Vector((c.x + sx * fl * 0.4, 0, z)), PRX * e + o + fl, PRY * e + o + fl * 0.5, 2.15,
                                   13, tc - half, tc + half))
            top = Vector((c.x, 0, c.z + PRZ + 0.012)) if k else None
            own.append(Piece(f"pauldron_{side}_{k}", "L4_Zbroja", "gold", "pauldron_top" if k else "pauldron_low", wt,
                             rows=rows, closed=False, caps=(None, top), inside=c - Vector((sx * 0.1, 0, 0.15)),
                             double={"thick": 0.020, "style": "plate_in", "slot": "leather", "density": 0.25}))
        z1, r1 = 1.205, 0.352
        L = [G.ring(Vector((sx * 0.957, 0, z)), r, r * 1.03, 2.15, 11, tc - 112, tc + 112)
             for z, r in ((z1 - 0.18, r1 + 0.028), (z1 - 0.15, r1 + 0.030), (z1, r1))]
        own.append(Piece(f"pauldron_{side}_lame", "L4_Zbroja", "gold", "lame", K.w_fixed({side + "UpperArm": 1.0}), rows=L, closed=False,
                         inside=Vector((sx * 0.957, 0, 1.1)), share="lame",
                         double={"thick": 0.018, "style": "plate_in", "slot": "leather", "density": 0.25}))
        fr = K.pose_frames(body, ("UpperTorso", side + "UpperArm"))
        for p in own:
            K.push_out_body(p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.3, q.y, 0.5)).normalized(),
                            reach=0.14, tol=0.01)
            p.measure()
        pcs += own
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# wings


def feather(name, root, d, n, L, w, style, wt, rows_n=6, bend=0.10, arch=0.05, broken=None, notch=None, sx=1.0):
    """A closed lens of four points a row (edge, shaft in front, edge, shaft behind): narrow at the root, parallel
    sides, a round tip, one vane narrower than the other. bend: how far the tip leans outward; notch: (row, side)
    where the barbs have parted; broken: (t, new direction) the shaft snapped there and the rest hangs."""
    d, n = d.normalized(), n.normalized()
    s = d.cross(n).normalized() * sx  # points outward / down for both shoulders
    ts = [0.0, 0.16, 0.36, 0.56, 0.75, 0.90, 0.975] if rows_n >= 7 else (
        [0.0, 0.24, 0.55, 0.84, 0.965] if rows_n == 6 else [0.0, 0.40, 0.80, 0.955])
    ws = [interp(t, [0.0, 0.16, 0.40, 0.70, 0.90, 0.975], [0.40, 0.80, 1.0, 0.96, 0.74, 0.40]) for t in ts]
    rows, cents = [], []

    def centre(t):
        if broken and t > broken[0]:
            t0, d2 = broken
            b = root + d * (L * t0) + s * (bend * L * t0 * t0)
            return b + d2.normalized() * (L * (t - t0)), d2.normalized()
        c = root + d * (L * t) + s * (bend * L * t * t) + n * (arch * L * math.sin(math.pi * min(1, t * 1.1)))
        return c, (d + s * (2 * bend * t)).normalized()
    if broken:
        ts = sorted(ts + [broken[0] - 0.02, broken[0] + 0.03])
        ws = [interp(t, [0.0, 0.16, broken[0] - 0.12, broken[0], broken[0] + 0.12, 0.90, 0.975],
                     [0.40, 0.80, 1.0, 0.55, 0.95, 0.74, 0.40]) for t in ts]
    for j, (t, k) in enumerate(zip(ts, ws)):
        c, dd = centre(t)
        nn = (n - dd * n.dot(dd)).normalized()
        sd = dd.cross(nn).normalized() * sx
        a, b = w * 0.42 * k, w * 0.58 * k
        if notch and j == notch[0]:
            if notch[1] > 0:
                b *= 0.62
            else:
                a *= 0.55
        th = 0.013 * (1.15 - 0.6 * t)
        rows.append([c - sd * a - nn * 0.10 * a, c + nn * th, c + sd * b - nn * 0.10 * b, c - nn * th])
        cents.append(c)
    tip, dd = centre(1.0)
    return Piece(name, "L5_Skrzydla", "feather", style, wt, rows=rows, closed=True, uvmode="norm",
                 caps=(None, tip), share=style, inside=sum(cents, Vector()) / len(cents)), centre


def thong(name, c, axis, n, w, wt, tail):
    """Three turns of leather round a broken shaft and two loose ends."""
    axis = axis.normalized()
    s = axis.cross(n).normalized()
    rows = []
    for t, k in ((-0.050, 0.70), (-0.036, 1.0), (-0.014, 0.78), (0.002, 1.0), (0.018, 0.78), (0.038, 1.0), (0.052, 0.70)):
        rows.append([c + axis * t + s * (math.cos(a) * w * k) + n * (math.sin(a) * 0.036 * k)
                     for a in [2 * math.pi * i / 6 for i in range(6)]])
    pcs = [Piece(name, "L5_Skrzydla", "leather", "thong_wrap", wt, rows=rows, closed=True, uvmode="norm",
                 share="thong_wrap", inside=c)]
    for m, (dx, L) in enumerate(tail):
        p0 = c + s * (w * 0.7)
        p1 = p0 + Vector((dx, 0.02 - 0.05 * m, -L * 0.55))
        p2 = p1 + Vector((dx * 0.3, 0.01, -L * 0.45))
        pcs.append(Piece(f"{name}_end{m}", "L5_Skrzydla", "leather", "thong", wt, closed=True, uvmode="norm",
                         rows=G.tube_rows([p0, p1, p2], 0.013, 3, closed_path=False), caps=(None, p2), share="thong"))
    return pcs


def wing_plan():
    """Roots, angles (degrees from outward to up) and lengths of the long feathers, for the left shoulder; the
    socket's path. "fan": the feathers rise from the crest of the pauldron; "arm": from a gilded arm raised off it."""
    out = []
    if cfg()["wing"] == "fan":
        L = [1.00, 1.12, 1.16, 1.12, 1.03, 0.93, 0.82, 0.70, 0.58]
        if pale():
            L = [1.02, 1.22, 1.33, 1.32, 1.23, 1.10, 0.95, 0.80, 0.64]
        n = len(L)
        for i, ln in enumerate(L):
            u = i / (n - 1)
            f = math.radians(lerp(76.0, 14.0, u))
            r = Vector((PC.x + (PRX + 0.03) * math.cos(f), 0, PC.z + (PRZ + 0.03) * math.sin(f)))
            out.append((r, lerp(79.0, 4.0, u ** 0.95), ln))
        path = []
        for k in range(9):
            f = math.radians(lerp(86.0, 4.0, k / 8))
            path.append((Vector((PC.x + (PRX + 0.055) * math.cos(f), 0, PC.z + (PRZ + 0.050) * math.sin(f))),
                         Vector((math.cos(f), 0, math.sin(f)))))
        return out, path
    a, b = Vector((0.92, 0, 1.78)), Vector((1.44, 0, 2.24))
    L = [1.02, 1.04, 1.00, 0.94, 0.86, 0.78, 0.70, 0.62, 0.54]
    n = len(L)
    for i, ln in enumerate(L):
        u = i / (n - 1)
        out.append((b.lerp(a, u ** 1.1), lerp(56.0, -22.0, u), ln))
    d = (b - a).normalized()
    up = Vector((-d.z, 0, d.x))
    path = [(a.lerp(b, k / 8 * 1.06 - 0.10) + up * 0.05 * math.sin(math.pi * k / 8), -up) for k in range(9)]
    return out, path


def wings(body):
    pcs = []
    plan, path = wing_plan()
    fan = cfg()["wing"] == "fan"
    n = len(plan)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        rnd = random.Random(11 if sx > 0 else 29)
        wt = "UpperTorso"
        broken = {3: 0.60} if sx > 0 else {5: 0.52, 1: 0.70}
        y0 = 0.02

        def dirv(ang, back):
            a = math.radians(ang)
            return Vector((sx * math.cos(a), back, math.sin(a))).normalized()

        def add(nm, root, ang, back, y, L, w, style, rows_n, tilt, brk=None, notch=None, bend=0.10):
            ang += rnd.uniform(-2.5, 2.5)
            d = dirv(ang, back)
            nn = Vector((0, 1, 0)) - d * d.y
            nn = (Matrix.Rotation(math.radians(rnd.uniform(-7, 7) + 9.0), 3, d) @ nn).normalized()
            d = (d + nn * tilt).normalized()
            r = Vector((sx * root.x, y0 + y, root.z))
            b = None
            if brk:
                b = (brk, (dirv(ang - 78.0, back + 0.22)))
            p, cen = feather(f"{nm}_{side}", r, d, nn, L * rnd.uniform(0.96, 1.05), w, style, wt, rows_n, bend, 0.035, b,
                             notch, sx)
            pcs.append(p)
            if brk:
                c, dd = cen(brk)
                pcs.extend(thong(f"thong_{nm}_{side}", c, dd, nn, w * 0.36, wt, ((0.03, 0.17), (-0.05, 0.12))))
        for i, (root, ang, L) in enumerate(plan):
            u = i / (n - 1)
            back = lerp(0.10, 0.30, u)
            y = 0.052 * (0.5 - u)
            nt = (rnd.choice((2, 3, 4)), rnd.choice((-1, 1, 1))) if rnd.random() < 0.55 else None
            add(f"prim{i}", root, ang, back, y, L, 0.262 if pale() else 0.235, "prim_" + "abc"[(i + (sx < 0)) % 3], 7, 0.0,
                broken.get(i), nt, 0.19 if pale() else 0.12)
        for f, fy in (("b", 1.0), ("f", -1.0)):  # the coverts on both faces: middle row, then the small ones
            for i in range(n - 1):
                (r0, a0, l0), (r1, a1, l1) = plan[i], plan[i + 1]
                u = (i + 0.5) / (n - 1)
                L = (l0 + l1) / 2
                add(f"cov{f}{i}", r0.lerp(r1, 0.5), (a0 + a1) / 2, lerp(0.10, 0.30, u), fy * 0.050, L * (0.58 if pale() else 0.62), 0.225 if pale() else 0.205,
                    "cov_" + "ab"[i % 2], 6, 0.05 * fy, None, None, 0.10)
            for i in (0, 2, 3, 5, 6, 7) if fan else range(0, n - 1, 2):
                (r0, a0, l0), (r1, a1, l1) = plan[i], plan[i + 1]
                u = (i + 0.5) / (n - 1)
                add(f"less{f}{i}", r0.lerp(r1, 0.3), lerp(a0, a1, 0.3), lerp(0.10, 0.30, u), fy * 0.072,
                    0.31 + 0.09 * (1 - u), 0.215, "less_a", 4, 0.10 * fy, None, None, 0.06)
        # the socket: a gilded crest the roots sit in
        rows, m = [], len(path)
        for k, (c, rad) in enumerate(path):
            e = math.sin(math.pi * (0.10 + 0.80 * k / (m - 1))) ** 0.45
            cc = Vector((sx * c.x, y0, c.z))
            rr = Vector((sx * rad.x, 0, rad.z))
            rows.append([cc + rr * (math.cos(a) * 0.088 * e) + Y * (math.sin(a) * (0.108 if fan else 0.112) * e)
                         for a in [2 * math.pi * i / 8 for i in range(8)]])
        ends = [sum(rows[k], Vector()) / 8 for k in (0, -1)]
        pcs.append(Piece("cuff_" + side, "L5_Skrzydla", "gold", "cuff", wt, rows=rows, closed=True, uvmode="norm",
                         caps=tuple(ends), share="cuff", inside=sum(ends, Vector()) / 2))
        # two clasps that hold it on the plate, front and back
        for f, sg in (("f", -1.0), ("b", 1.0)):
            c0, rad = path[4]
            c = Vector((sx * c0.x, y0, c0.z)) + Y * sg * 0.105 - Vector((sx * rad.x, 0, rad.z)) * 0.015
            nn = Vector((sx * 0.25, sg, 0.15)).normalized()
            r = 0.092
            rows = G.lathe(c, nn, [(r, -0.03), (r, 0.012), (r * 0.80, 0.026), (r * 0.62, 0.014), (r * 0.30, 0.036)], 10)
            pcs.append(Piece(f"boss_{f}_{side}", "L5_Skrzydla", "gold", "boss", wt, rows=rows, closed=True, uvmode="norm",
                             caps=(None, c + nn * 0.040), share="boss", inside=c - nn * 0.05))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# belt and small things


def belt(under_pcs):
    bvh = K.grid_bvh(under_pcs)
    N = 26
    rows, path = [], []
    for z, o in ((0.325, 0.016), (0.345, 0.034), (0.455, 0.034), (0.475, 0.016)):
        rad = []
        for i in range(N):
            t = 90 + 360 * i / N
            best = 0.0
            for dz in (-0.03, 0.0, 0.03):
                p, d = T.around(bvh, t, z + dz, 0.0)
                best = max(best, Vector((p.x, p.y - 0.02, 0)).length)
            rad.append(best)
        for _ in range(4):
            rad = [max(rad[i], (rad[i - 1] + rad[(i + 1) % N]) / 2) for i in range(N)]
        rows.append([Vector((0, 0.02, z)) + R.outward(90 + 360 * i / N) * (rad[i] + o) for i in range(N)])
    path = [(a + b) / 2 for a, b in zip(rows[1], rows[2])]
    pcs = [Piece("belt", "L6_Pas", "leather", "belt", R.torso_w, rows=rows, closed=True, inside=Vector((0, 0, 0.4)))]
    f = min(path, key=lambda q: q.y)
    c = Vector((0, f.y - 0.030, 0.40))
    # the buckle: a plate with rounded corners, a frame and a tongue
    pcs.append(T.boxed("buckle_plate", c + Y * 0.012, (0.30, 0.03, 0.23), Matrix.Identity(3), "gold", "buckle_plate",
                       R.torso_w, 0.012))
    pcs[-1].layer = "L6_Pas"
    pcs.append(buckle("buckle_frame", "L6_Pas", c - Y * 0.012, Vector((0, -1, 0)), 0.135, 0.100, R.torso_w, "frame"))
    pcs.append(Piece("buckle_tongue", "L6_Pas", "gold", "brass", R.torso_w, closed=True, uvmode="norm", share="tongue",
                     rows=G.tube_rows([c + Vector((-0.12, -0.02, 0)), c + Vector((0.0, -0.045, 0)),
                                       c + Vector((0.13, -0.022, 0))], 0.015, 4, closed_path=False)))
    return pcs, path


def tube(name, pts, r, sides, slot, style, wt, share=None, caps=False):
    return Piece(name, "L6_Pas", slot, style, wt, closed=True, uvmode="norm", share=share,
                 rows=G.tube_rows(pts, r, sides, closed_path=False), caps=(pts[0], pts[-1]) if caps else (None, None))


def belt_things(path, under_pcs):
    pcs = []
    bvh = K.grid_bvh(under_pcs)
    # the oil lamp: a brass bowl with a spout and a ring handle, on three chains, at the left hip in front
    tb = -38.0
    wt = K.w_fixed({"LowerTorso": 0.72, "LeftUpperLeg": 0.28})
    d = R.outward(tb)
    s = Vector((-d.y, d.x, 0))
    c, _ = T.around(bvh, tb, -0.13, 0.150)
    r = 0.125
    prof = [(r * 0.50, -0.090), (r * 0.56, -0.074), (r * 0.42, -0.060), (r * 0.92, -0.020), (r, 0.018), (r * 0.80, 0.050),
            (r * 0.62, 0.056), (r * 0.40, 0.085), (r * 0.14, 0.098), (r * 0.20, 0.118)]
    pcs.append(Piece("lamp_bowl", "L6_Pas", "gold", "lamp", wt, rows=G.lathe(c, Z, prof, 10), closed=True, uvmode="norm",
                     caps=(c - Z * 0.088, c + Z * 0.128), inside=c))
    sp = [c - s * 0.06 + Z * 0.0, c - s * 0.150 + Z * 0.018, c - s * 0.215 + Z * 0.058]
    pcs.append(Piece("lamp_spout", "L6_Pas", "gold", "brass", wt, closed=True, uvmode="norm", share="lamp_small",
                     rows=G.tube_rows(sp, lambda f: lerp(0.062, 0.032, f), 6, closed_path=False),
                     caps=(None, sp[-1] - Z * 0.012)))
    pcs.append(tube("lamp_wick", [sp[-1] - Z * 0.01, sp[-1] + Z * 0.035 - s * 0.01], 0.013, 4, "linen", "wick", wt,
                    caps=True))
    h = [c + s * (0.115 + 0.055 * math.sin(a)) + Z * (0.012 - 0.052 * math.cos(a)) for a in
         [math.pi * q / 4 for q in range(5)]]
    pcs.append(tube("lamp_handle", h, 0.014, 4, "gold", "brass", wt, "lamp_small2"))
    top = Vector((c.x, c.y, 0.20)) - d * 0.01
    for k, a in enumerate((90, 210, 330)):
        q = c + (s * math.cos(math.radians(a)) + d * math.sin(math.radians(a))) * r * 0.95 + Z * 0.03
        pcs.append(tube(f"lamp_chain_{k}", [q, top], 0.010, 3, "gold", "chain", wt, "lamp_chain"))
    belt_p = R.rope_at(path, tb) + d * 0.045
    pcs.append(strap("lamp_strap", [top - Z * 0.02, top + d * 0.012 + Z * 0.05, belt_p + Z * 0.08, belt_p - d * 0.06
                                    + Z * 0.09], s, 0.030, wt))
    # the prayer cord: a loop of cord with wooden beads and a tassel, at the right hip in front
    tb = -140.0
    wt = K.w_fixed({"LowerTorso": 0.70, "RightUpperLeg": 0.30})
    d = R.outward(tb)
    s = Vector((-d.y, d.x, 0))
    top = R.rope_at(path, tb) + d * 0.050 - Z * 0.03
    lowz = -0.42
    pts = []
    for q in range(15):
        a = 2 * math.pi * q / 14
        z = lerp(top.z, lowz, (1 - math.cos(a)) / 2)
        p, _ = T.around(bvh, tb, min(z, 0.30), 0.040)
        pts.append(Vector((p.x, p.y, z)) + s * (0.085 * math.sin(a) * (0.6 + 0.4 * (top.z - z))))
    pcs.append(tube("cord_loop", pts, 0.014, 4, "thread", "cord", wt))
    for q in range(1, 14):
        big = q in (4, 10)
        pcs.append(R.bead(pts[q] + d * 0.006, 0.040 if big else 0.030, f"cord_bead_{q}", "L6_Pas", wt,
                          share="beads_big" if big else "beads", style="brass" if big else "bead", sides=5))
        pcs[-1].slot = "gold" if big else "leather"
    t = R.tassel(pts[7] - Z * 0.03 + d * 0.004, "cord_tassel", "L6_Pas", wt, 0.17, 0.048, 6)
    t.style = t.share = "tassel"
    pcs.append(t)
    # a flapped pouch at the back of the right hip
    tb = 148.0
    wt = K.w_fixed({"LowerTorso": 0.80, "RightUpperLeg": 0.20})
    d = R.outward(tb)
    s = Vector((-d.y, d.x, 0))
    rot = Matrix((s, d, Z)).transposed()
    c, _ = T.around(bvh, tb, 0.12, 0.080)
    pcs.append(T.boxed("pouch", c, (0.27, 0.125, 0.27), rot, "leather", "pouch", wt, 0.035))
    pcs[-1].layer = "L6_Pas"
    flap = [[c + s * x + d * dy + Z * z for x in (-w, 0.0, w)] for z, dy, w in
            ((-0.050, 0.078, 0.075), (0.02, 0.084, 0.142), (0.120, 0.076, 0.146), (0.150, 0.0, 0.140))]
    pcs.append(Piece("pouch_flap", "L6_Pas", "leather", "flap", wt, rows=flap, closed=False, inside=c - Z * 0.1,
                     double={"thick": 0.012, "style": "strap", "slot": "leather", "density": 0.4}))
    pcs.append(R.bead(c + d * 0.096 - Z * 0.018, 0.026, "pouch_stud", "L6_Pas", wt, share="beads_big", style="brass"))
    pcs[-1].slot = "gold"
    for k, x in enumerate((-0.08, 0.08)):
        a = c + s * x + d * 0.030 + Z * 0.13
        bp = R.rope_at(path, tb) + s * x + d * 0.045
        pcs.append(strap(f"pouch_strap_{k}", [a, a + Z * 0.05 + d * 0.01, bp + Z * 0.08, bp - d * 0.06 + Z * 0.09], s,
                         0.024, wt))
    return pcs


def strap(name, pts, s, hw, wt):
    c = sum(pts, Vector()) / len(pts)
    return Piece(name, "L6_Pas", "leather", "strap", wt, rows=[[q - s * hw, q + s * hw] for q in pts], closed=False,
                 double={"thick": 0.012, "style": "strap", "slot": "leather", "density": 0.5}, share="strap",
                 inside=Vector((0, 0, c.z)))


def boots(body):
    pcs = []
    for p in R.shoes():
        if p.name.startswith(("shoe_button", "shoe_strap", "shoe_wrap")):
            continue
        p.layer, p.style = "L7_Buty", "boot_foot"
        pcs.append(p)
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        x = sx * 0.34
        prof = [(-1.90, 0.285, 0.300, 0.03), (-1.80, 0.272, 0.285, 0.03), (-1.62, 0.278, 0.290, 0.025),
                (-1.42, 0.300, 0.316, 0.022), (-1.22, 0.318, 0.332, 0.012), (-1.14, 0.326, 0.338, 0.006),
                (-1.12, 0.352, 0.362, 0.006), (-1.20, 0.362, 0.372, 0.008), (-1.27, 0.356, 0.366, 0.010)]
        rows = [G.ring(Vector((x, cy, z)), a, b, 2.15, 12) for z, a, b, cy in prof]
        b = Piece("boot_shaft_" + side, "L7_Buty", "leather", "boot", K.w_leg(side), rows=rows, closed=True,
                  inside=Vector((x, 0.02, -1.4)))
        fr = K.pose_frames(body, (side + "UpperLeg", side + "LowerLeg", side + "Foot"))
        K.push_out_body(b.rows, fr, b.weights, lambda v, x=x: Vector((v.x - x, v.y, 0)).normalized(), reach=0.08, tol=0.008)
        b.measure()
        pcs.append(b)
        rows = []
        for z, a, bb, cy, h in ((-1.86, 0.330, 0.352, 0.02, 70), (-1.82, 0.322, 0.344, 0.02, 74), (-1.60, 0.312, 0.332, 0.02, 78),
                                (-1.40, 0.328, 0.350, 0.02, 76), (-1.29, 0.352, 0.372, 0.012, 66),
                                (-1.12, 0.390, 0.402, 0.006, 46), (-1.02, 0.382, 0.396, 0.004, 24)):
            row = G.ring(Vector((x, cy, z)), a, bb, 2.1, 9, -90 - h, -90 + h)
            row[4].y -= 0.030
            row[3].y -= 0.008
            row[5].y -= 0.008
            rows.append(row)
        g = Piece("greave_" + side, "L7_Buty", "gold", "greave", side + "LowerLeg", rows=rows, closed=False,
                  inside=Vector((x, 0.05, -1.4)), double={"thick": 0.016, "style": "plate_in", "slot": "leather",
                                                          "density": 0.25}, share="greave")
        pcs.append(g)
        for k, z in enumerate((-1.70, -1.46)):
            a = interp(z, [-1.70, -1.46], [0.300, 0.322])
            rows = [G.ring(Vector((x, 0.022, zz)), a + 0.012, a + 0.026, 2.1, 7, -20, 200) for zz in (z - 0.032, z + 0.032)]
            pcs.append(Piece(f"boot_strap_{side}{k}", "L7_Buty", "leather", "strap", side + "LowerLeg", rows=rows,
                             closed=False, inside=Vector((x, 0, z)), share="boot_strap"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    wool = dict(weave=0.035, weave_period=0.028, diag=True, slub=0.05, mottle=0.05, relief=0.6, ridge=0.20,
                edge_light=0.03)
    linen = dict(weave=0.0, slub=0.08, mottle=0.07, relief=0.4, ridge=0.35, edge_light=0.05)
    cap = R.lay_highlight_cap(0.84)
    raw = dict(col=GOLD, weave=0.0, mottle=0.0, edge_light=0.0, fold_amount=0.0)
    st = {}

    def hem(cv):
        R.lay_band("bottom", 0.115, OCHRE_D, OCHRE_L, motif="diamonds", motif_col=THREAD, spacing=0.13, offset=0.055,
                   lines=2, motif_size=0.30)(cv)
    for nm, sd in (("front", 5), ("back", 6)):
        st["tunic_" + nm] = dict(wool, col=WHITE, fold_amount=0.58, layers=[
            T.lay_uneven(WHITE_D, 0.34, 0.45), R.lay_linen_folds(0.34, 0.09), R.lay_sewn_seams((-0.52, 0.52), 0.70, 1.04),
            R.lay_creases(9, 0.40, 3 + sd, 0.17), lay_vine((-0.40, 0.40), 0.26, "#9A7640"), hem,
            R.lay_band("edges", 0.045, OCHRE_D, OCHRE_L, motif="dots", motif_col=OCHRE_L, spacing=0.05, lines=1,
                       motif_size=0.2),
            R.lay_patches([(0.68 if nm == "back" else -0.70, 0.46, 0.20, 0.19, 9.0, "#8F7F5E" if v4() else "#B3A78F")], seed=7),
            T.lay_mud(0.42, 0.62, sd), R.lay_hem_wear(0.4, 0.12, 7), R.lay_frayed_hem(0.035, T.MUD),
            R.lay_band_shadows([(0.055, 0.17)], edges=0.045), cap])
    st["sleeve"] = dict(wool, col=WHITE, fold_amount=0.60, layers=[
        T.lay_uneven(WHITE_D, 0.24, 0.5), R.lay_linen_folds(0.26, 0.09), R.lay_sewn_seams((0.0,), 0.72, 1.04),
        R.lay_creases(6, 0.3, 11, 0.16),
        R.lay_band("bottom", 0.205, "#8F8571", "#8F8571", motif="dots", motif_col="#8F8571", lines=0, spacing=1.0),
        R.lay_band("bottom", 0.105, OCHRE_D, OCHRE_L, motif="diamonds", motif_col=THREAD, spacing=0.12, offset=0.225,
                   lines=2, motif_size=0.30),
        R.lay_band_shadows([(0.225, 0.33)]), cap])
    st["lining"] = dict(col="#9A8F7A", weave=0.03, mottle=0.09, fold_amount=0.25, edge_light=0.0)
    st["lining_ochre"] = dict(col=OCHRE_D, weave=0.03, mottle=0.09, edge_light=0.0)
    st["band"] = dict(wool, col=OCHRE, mottle=0.10, ridge=0.35, fold_amount=0.10, layers=[
        T.lay_uneven("#8A5E22", 0.42, 0.35), R.lay_linen_folds(0.20, 0.06),
        R.lay_band("edges", 0.036, OCHRE_D, THREAD, motif="dots", motif_col=THREAD, spacing=0.05, lines=1, motif_size=0.2),
        R.lay_band("bottom", 0.10, OCHRE_D, THREAD, motif="diamonds", motif_col=THREAD, spacing=0.10, offset=0.02, lines=2,
                   motif_size=0.32),
        lay_feather_stitch(0.66, 1.22), lay_star([(0.40, 0.155), (1.34, 0.085)]),
        R.lay_wear_spots([(0.2, 0.9, 0.2), (-0.3, 0.3, 0.2)], 0.14), R.lay_dust(0.35, 0.20, 29), cap])
    st["fringe"] = dict(col=OCHRE_L, weave=0.0, mottle=0.1, edge_light=0.0, layers=[R.lay_lines_v(0.022, OCHRE_D, 0.009)])
    st["tassel"] = st["fringe"]
    # armour
    st["breastplate"] = dict(raw, layers=[old_gold(0.032, 0.070, 3, 34, 4, engrave=dawn_flutes(), rivets=None)])
    if v4():
        st["backplate"] = dict(raw, layers=[old_gold(0.032, 0.0, 4, 26, 0, engrave=back_engrave)])
    else:
        st["backplate"] = dict(raw, layers=[old_gold(0.032, 0.070, 4, 34, 3, engrave=scale_feathers(6, 0.20, 0.34, 0.90))])
    st["gorget"] = dict(raw, layers=[old_gold(0.028, 0.0, 5, 18, 0, rivets=(0.055, 0.17))])
    st["pauldron_low"] = dict(raw, layers=[old_gold(0.034, 0.0, 6, 22, 2, rivets=(0.068, 0.15))])
    st["pauldron_top"] = dict(raw, layers=[old_gold(0.034, 0.0, 7, 22, 1, engrave=scale_feathers(3, 0.24, 0.14, 0.94))])
    st["lame"] = dict(raw, layers=[old_gold(0.030, 0.0, 8, 14, 1, rivets=(0.060, 0.16))])
    st["greave"] = dict(raw, layers=[old_gold(0.028, 0.0, 9, 20, 1, engrave=dawn_flutes(5, 0.55, 0.16, 0.86, 0.3, 7.5))])
    st["cuff"] = dict(raw, layers=[old_gold(0.0, 0.0, 10, 12, 0, recess=0.65, engrave=cuff_engrave), ])
    st["boss"] = dict(raw, density=1.4, layers=[old_gold(0.0, 0.0, 11, 4, 0, recess=0.4, engrave=boss_engrave)])
    st["plate_in"] = dict(col="#4A3B28", weave=0.0, mottle=0.12, edge_light=0.0, fold_amount=0.0)
    st["brass"] = dict(raw, layers=[old_gold(0.0, 0.0, 12, 3, 0, recess=0.55)])
    st["buckle_plate"] = dict(raw, layers=[old_gold(0.0, 0.0, 13, 8, 0, recess=0.7, col=GOLD_D)])
    st["lamp"] = dict(raw, density=1.3, layers=[old_gold(0.0, 0.0, 14, 10, 0, recess=0.7, engrave=lamp_engrave)])
    st["chain"] = dict(raw, layers=[old_gold(0.0, 0.0, 15, 0, 0), R.engrave_links("#2A1E10")])
    st["wick"] = dict(col="#4A4034", weave=0.0, mottle=0.2)
    st["mail"] = dict(raw, layers=[lay_mail(0.055)])
    st["mail_sleeve"] = dict(raw, layers=[lay_mail(0.055, seed=5), R.lay_dust(0.12, 0.25, 3)])
    # feathers
    big = dict(col=CREAM, weave=0.0, mottle=0.0, edge_light=0.0, fold_amount=0.0, density=2.0)
    for k, (s, tip) in enumerate((("a", 0.79), ("b", 0.75), ("c", 0.83)) if pale() else (
            ("a", 0.66), ("b", 0.61), ("c", 0.70))):
        st["prim_" + s] = dict(big, layers=[feather_paint(tip, col="#D8CAAA" if pale() else CREAM, bars=3, splits=4,
                                                          seed=21 + k)])
    for k, (s, tip) in enumerate((("a", 0.93), ("b", 0.89))):
        if pale():
            st["cov_" + s] = dict(big, layers=[feather_paint(tip, col="#DACDB0", dark="#8E6C44", bars=2, splits=2,
                                                             seed=31 + k)])
    if pale():
        st["less_a"] = dict(big, layers=[feather_paint(0.90, col="#CDB88E", dark="#8A6438", bars=1, splits=1, seed=41,
                                                       streak=0.25)])
        return st | small_styles(linen, cap)
    for k, (s, tip) in enumerate((("a", 0.72), ("b", 0.66))):
        st["cov_" + s] = dict(big, layers=[feather_paint(tip, col="#CDBB97", dark="#54402A", bars=2, splits=2, seed=31 + k)])
    st["less_a"] = dict(big, layers=[feather_paint(0.74, col="#C2A97C", dark="#6B4F31", bars=1, splits=1, seed=41,
                                                   streak=0.5)])
    return st | small_styles(linen, cap)


def small_styles(linen, cap):
    """Linen, leather, cord."""
    st = {}
    st["collar"] = dict(linen, col=SLATE, layers=[T.lay_uneven(SLATE_D, 0.3, 0.2), R.lay_linen_folds(0.12, 0.10)])
    st["under_sleeve"] = dict(linen, col=SLATE, density=0.8, layers=[
        T.lay_uneven(SLATE_D, 0.28, 0.3), R.lay_linen_folds(0.16, 0.10), T.lay_wraps(0.0, 0.40, 0.088, LINEN, 3), cap])
    st["hand_wrap"] = dict(linen, col=LINEN, layers=[T.lay_wraps(0.0, 1.0, 0.085, LINEN, 2), R.lay_dust(0.3, 0.2, 9)])
    st["trousers"] = dict(linen, col=SLATE, density=0.6, layers=[T.lay_uneven(SLATE_D, 0.35, 0.3), lay_quilting(0.17),
                                                                R.lay_linen_folds(0.2, 0.08)])
    st["belt"] = dict(kind="leather", col=LEATHER, stitch_rows=[0.030, 0.135], layers=[R.lay_dust(0.1, 0.1, 3)])
    st["strap"] = dict(kind="leather", col="#4A3222")
    st["thong"] = dict(kind="leather", col="#6B4629")
    st["thong_wrap"] = dict(kind="leather", col="#6B4629", layers=[R.lay_lines_v(0.05, LEATHER_D, 0.004)])
    st["pouch"] = dict(kind="leather", col=LEATHER, layers=[R.lay_dust(0.2, 0.2, 5)])
    st["flap"] = dict(kind="leather", col="#6A4930", layers=[R.lay_stitch_edges("#B99868", 0.020, 0.03)])
    st["bead"] = dict(kind="leather", col="#6E3F26")
    st["cord"] = dict(col="#A98F62", weave=0.0, mottle=0.1, layers=[lay_cord(0.05)])
    st["boot"] = dict(kind="leather", col=LEATHER, layers=[T.lay_uneven(LEATHER_D, 0.45, 0.25), R.lay_creases(7, 0.5, 5, 0.25),
                                                           R.lay_dust(0.35, 0.30, 41)])
    st["boot_foot"] = dict(kind="leather", col="#50361F", layers=[T.lay_uneven(LEATHER_D, 0.5, 0.2), boot_sole,
                                                                  R.lay_dust(0.5, 0.18, 42)])
    return st


def boot_sole(cv):
    fr = (cv.su + cv.half) / np.maximum(2 * cv.half, 1e-3)
    sole = (fr < 0.075) | (fr > 0.635)
    cv.img = np.where(sole[..., None], P.hexf("#241912")[None, None, :], cv.img)
    lip = ((fr >= 0.075) & (fr < 0.10)) | ((fr <= 0.635) & (fr > 0.61))
    cv.img = np.where(lip[..., None], P.hexf("#8A6A48")[None, None, :], cv.img)


def cuff_engrave(cv):
    """U round the crest (0 / 1 its top, where the feathers come out), V along it: scallops, a rope edge, a dark lip."""
    a = np.minimum(cv.U, 1 - cv.U) * 2  # 0 at the top, 1 underneath
    q = (cv.V * 9.0) % 1.0
    sc = 0.46 + 0.16 * np.sqrt(np.clip(1 - (2 * q - 1) ** 2, 0, 1))
    g = np.exp(-((a - sc) / 0.030) ** 2)
    tint(cv, g * 0.85, PIT)
    tint(cv, ((a > 0.30) & (a < sc)) * 0.30, GOLD_L)
    vein = np.exp(-((q - 0.5) / 0.05) ** 2) * ((a > 0.32) & (a < sc))
    tint(cv, vein * 0.6, PIT)
    rope = (a > 0.17) & (a < 0.27)
    tw = np.sin(2 * math.pi * (cv.V * 34 + a * 6))
    cv.img = np.where(rope[..., None], P.hexf("#A98648")[None, None, :] * (0.72 + 0.36 * tw)[..., None], cv.img)
    tint(cv, np.clip((0.165 - a) / 0.03, 0, 1) * 0.9, PIT)
    tint(cv, np.exp(-((a - 0.285) / 0.014) ** 2) * 0.8, PIT)
    cv.hgt = np.where(rope, 0.6 + 0.3 * tw, cv.hgt - 0.6 * g)


def boss_engrave(cv):
    """A lathe seen face on (V from the rim to the middle): an eight-rayed star between the rim and the button."""
    fr = np.abs(((cv.U * 8.0) % 1.0) - 0.5) * 2
    v = np.clip((cv.V - 0.40) / 0.36, 0, 1)
    ray = (fr < 0.85 * v + 0.08) & (cv.V > 0.40)
    field = (cv.V > 0.38) & (cv.V < 0.80)
    tint(cv, (field & ~ray) * 0.75, PIT)
    tint(cv, (field & ray) * 0.45, GOLD_L)
    cv.hgt = np.where(field & ~ray, -0.6, cv.hgt)


def lamp_engrave(cv):
    for v0, w in ((0.30, 0.02), (0.52, 0.015), (0.62, 0.02)):
        g = np.exp(-((cv.V - v0) / w) ** 2)
        tint(cv, g * 0.8, PIT)
        cv.hgt = cv.hgt - 0.5 * g
    q = np.abs(((cv.U * 10) % 1.0) - 0.5) * 2
    m = (cv.V > 0.32) & (cv.V < 0.50)
    tint(cv, np.exp(-((q - 0.9) / 0.10) ** 2) * m * 0.7, PIT)
    tint(cv, np.clip(0.12 - cv.V, 0, 1) * 5, "#2A2018")


# ---------------------------------------------------------------------------------------------------------------
# assembly


LAYER_NAMES = {
    "L1_Spodnia": "lniany kolnierz, waskie rekawy i spodnie, lniane owijki na przedramionach i dloniach",
    "L2_Tunika": "biala tunika do kolan z rozcieciami po bokach, rekawy dzwonowe, ochrowy pas z gwiazda i fredzlami",
    "L3_Kolczuga": "kolczuga pod pachami i krotkie rekawy kolczugi",
    "L4_Zbroja": "zlocony napiersnik i plyta plecow na skorzanych paskach, obojczyk, naramienniki",
    "L5_Skrzydla": "dwa skrzydelka z orlich pior w zlotej oprawie, zlamane piora zwiazane rzemykiem",
    "L6_Pas": "pas z klamra, lampka oliwna, sznur modlitewny z paciorkami, sakiewka",
    "L7_Buty": "skorzane buty z wywinieta cholewa, zlocone nagolenniki na paskach",
}
MASK_R = ("tunic_", "sleeve_")
MASK_G = ("band_front", "band_back")


def outfit(body):
    lo = under(body)
    ml = mail(body)
    tn, skirts = tunic(body)
    ar = cuirass(body)
    shell = skirts + [p for p in ar if p.name in ("breastplate", "backplate")] + [p for p in tn if p.name.startswith(
        "band_") and "fringe" not in p.name] + [p for p in ar if p.name.startswith("fauld")]
    bl, path = belt(shell)
    return lo + ml + tn + ar + pauldrons(body) + wings(body) + bl + belt_things(path, shell) + boots(body)


def shaded(pcs, albedo, ao):
    """The baked AO multiplied into the colour: full on wool and plates, soft on linen and linings, none on shared
    rectangles (the feathers and the small parts carry their own painted shadow)."""
    aoa = np.where(ao < 0.999, ao, 1.0)
    near, far = np.clip(K.blur(aoa, 2.0), 0, 1), np.clip(K.blur(aoa, 3.0), 0, 1)
    out = 0.52 + 0.48 * near ** 0.9

    def cut(rect, g=4):
        x, y, w, h = [int(v) for v in rect]
        return slice(max(0, y - g), y + h + g), slice(max(0, x - g), x + w + g)
    for p in pcs:
        if p.rect_in is not None and p.double:
            out[cut(p.rect_in)] = 0.78 + 0.22 * far[cut(p.rect_in)]
        if p.share:
            out[cut(p.rect)] = 1.0
        elif p.slot == "linen":
            out[cut(p.rect)] = 0.66 + 0.34 * far[cut(p.rect)] ** 0.8
    return albedo * np.stack([out ** 0.88, out ** 1.0, out ** 1.12], axis=-1)  # a warm shadow, not a grey one


def dye_mask(pcs, path):
    """R = the white cloth, G = the ochre band (the dye's main colours)."""
    m = np.zeros((ATLAS, ATLAS, 3), np.uint8)
    for p in pcs:
        for ch, keys in ((0, MASK_R), (1, MASK_G)):
            if p.name.startswith(keys) and p.rect is not None:
                x, y, w, h = [int(v) for v in p.rect]
                m[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2, ch] = 255
    Image.fromarray(m, "RGB").save(path)


def build(variant, templates, out, args):
    global VARIANT
    VARIANT = variant
    lclib.clear()
    K.CAPE_CHAIN[:] = []
    K.CAPE_SWING.clear()
    body = cialo_b.build(templates)
    pcs = outfit(body)
    sty = styles()
    K.CFG.update({"bg": WHITE_D, "glow": [], "close_tgt": Vector((0, -0.1, 1.35)), "close_dist": 8.6,
                  "shadow_prefixes": ("buckle_plate", "boss_"), "shadow_rims": (),
                  "receivers": ("L2_Tunika", "L4_Zbroja", "L6_Pas"),
                  "title_roblox": f"Straz Switu {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W and p.slot != "feather":
            p.dens *= 0.4
    next(p for p in pcs if p.name == "mail_torso").dens = 0.62
    density = G.pack(pcs, ATLAS, mode="guillotine")
    linings = {p.share: p.rect_in for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:  # the pieces that share a rectangle share its lining too
        if p.share and p.double and p.rect_in is None:
            p.rect_in = linings[p.share]
    albedo, height = K.paint_atlas(pcs, sty, density)
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    os.makedirs(out, exist_ok=True)

    def path(s):
        return os.path.join(out, f"{variant}_{s}")
    dye_mask(pcs, path("maska.png"))
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(path("normal.png"))
    nrm = bpy.data.images.load(path("normal.png"))
    nrm.colorspace_settings.name = "Non-Color"
    atlas = K.to_image(f"ss_{variant}_albedo", albedo)
    ao_img = bpy.data.images.new("ss_ao", ATLAS, ATLAS, alpha=False)
    ao_img.colorspace_settings.name = "Non-Color"
    mr_img = bpy.data.images.new("ss_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new("ss_em", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    mats = K.make_layer_materials(sorted(layers), atlas, mr_img, em_img, ao_img, nrm)
    objs, tris = [], {}
    for lname in sorted(layers):
        mats[lname].name = "StrazSwitu_" + lname
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        T.split_quads(ob, [(p.name, (len(p.rows), len(p.rows[0]))) for p in layers[lname]
                           if p.name.startswith(("tunic_", "band_")) and "fringe" not in p.name])
        objs.append(ob)
        tris[lname] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris} total {total}, density {density:.1f} px/stud")
    mr, _ = K.property_maps(pcs, objs)
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(path("mr.png"))
    mr2 = bpy.data.images.load(path("mr.png"))
    mr2.colorspace_settings.name = "Non-Color"
    clip = cuts = {}
    if not args.shots or args.check:
        clip = K.check_clipping(body, objs)
        cuts = T.check_layers(body, objs)
    K.bake_ao(objs, ao_img, 10 if args.fast else 32)
    final = shaded(pcs, albedo, K.read_image(ao_img)[..., 0])
    final = final * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    Image.fromarray((np.clip(final, 0, 1) * 255).astype(np.uint8), "RGB").save(path("atlas.png"))
    atlas2 = bpy.data.images.load(path("atlas.png"))
    for m in mats.values():
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "TEX_IMAGE":
                continue
            if n.image is atlas:
                n.image = atlas2
            elif n.image is mr_img:
                n.image = mr2
            elif n.image in (ao_img, em_img):
                nt.nodes.remove(n)
        nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    if args.shots:
        T.shots(body, path("dbg.png"), args.shots.split(","))
        return {}
    glb = path("straz_switu.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [o for n, o in body.parts.items() if n != "Head"] + objs + [body.arm]:
        ob.select_set(True)  # without the template head: the repo is public
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    rects = {r for p in pcs for r in (p.rect, p.rect_in if p.double else None) if r is not None}
    res = {
        "rzecz": "postac.straz_switu", "kosmetyk": "outfit_cleric_dawnguard", "wersja": variant,
        "cialo": "postac.cialo_b v3", "trojkaty_warstwy": tris, "trojkaty_razem": total,
        "limity": {"stroj": 12000, "warstwa": 4000},
        "w_limicie": total <= 12000 and max(tris.values()) <= 4000, "warstwy": LAYER_NAMES,
        "piora": sum(p.slot == "feather" for p in pcs),
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": K.PROP_SIZE, "maska": 1024, "emisja": "brak",
                     "wykorzystanie_atlasu": round(sum(r[2] * r[3] for r in rects) / ATLAS ** 2, 3)},
        "gestosc_tekseli_px_na_stud": round(density, 1),
        "szerokosci_studs": K.silhouette_widths(objs), "skrzydla": wing_room(body, pcs),
        "przebicia": {
            "metoda": "wierzcholki stroju w czesci ciala glebiej niz 0.012 studa; spoczynek, chod, bieg",
            **{q: sum(v for k, v in clip.items() if k[0] == q) for q in ("rest", "walk", "run")},
            "elementy": {f"{a}:{b}>{c}": v for (a, b, c), v in sorted(clip.items(), key=lambda kv: -kv[1])}},
        "warstwa_w_warstwe": {
            "metoda": "pary przecinajacych sie trojkatow roznych czesci stroju (bez przypietych)",
            **{q: sum(v for k, v in cuts.items() if k.startswith(q)) for q in ("rest", "walk", "run")},
            "pary": cuts},
    }
    if args.hair or not args.no_render:
        res["wlosy_bron_przeciecia"] = T.hair_weapon(body, objs, path("wlosy_bron.png"))
    with open(path("pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
    print({k: res[k] for k in ("w_limicie", "skrzydla", "tekstury", "gestosc_tekseli_px_na_stud")})
    if args.obok:
        T.beside(body, objs, args.obok.split(","), path("obok.png"))
        for ob in [q for q in bpy.data.objects if q.type in ("LIGHT", "CAMERA")]:
            bpy.data.objects.remove(ob, do_unlink=True)
    if not args.no_render:
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES[variant])
        K.closeup_render(out, f"{variant}_zblizenie.png")
        T.closeup_back(out, path("zblizenie.png"))
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0, "kamera gracza: zza plecow, 35 st., 35 studow")
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow")
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
        for f in os.listdir(out):
            if f.endswith((".t.png", ".tmp.png")) or f == "_t.png":
                os.remove(os.path.join(out, f))
    return res


def wing_room(body, pcs):
    """How far the feathers stay from a head scaled 1.2 (hair and helmets) and how far back they reach (the weapon)."""
    c = Vector((0, 0, 2.54))
    pts = [q for p in pcs if p.layer == "L5_Skrzydla" and p.kind == "grid" for row in p.rows for q in row]
    head = min(max(abs(q.x) - 0.72, abs(q.y) - 0.72, abs(q.z - c.z) - 0.72) for q in pts)
    return {"odstep_od_glowy_1_2": round(head, 3), "najdalej_do_tylu_y": round(max(q.y for q in pts), 3),
            "rozpietosc": round(max(q.x for q in pts) - min(q.x for q in pts), 2),
            "czubek_z": round(max(q.z for q in pts), 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v4", choices=sorted(CFG))
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--shots")
    ap.add_argument("--obok")
    ap.add_argument("--hair", action="store_true")
    args = ap.parse_args()
    build(args.variant, args.templates.rstrip("/") + "/", args.out, args)


if __name__ == "__main__":
    main()
