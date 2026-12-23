"""Outfit "Pan Chorągwi" (postac.pan_choragwi, cosmetic outfit_warrior_bannerlord): the Warrior's old bannerlord skin
remade on body B v3 (tools/postac/cialo_b.py). Brief: docs/zespol/postac/BRIEFY-R11.md.

Kept from the old skin: gilded plate, the navy tabard with a chevron and a star, the gold-brown cape. New signature,
read from behind in the player's camera: the house banner on a short pole behind the right shoulder, navy with a gold
star and a torn edge. The gold is old: dark in the hollows, scratched, the gilding rubbed through to steel on the rims.

Layers (separate objects, one 1024 atlas):
  L1_Spod          mail sleeves, hauberk and its skirt, navy quilted hose
  L2_Napiersnik    breastplate, backplate, gorget, two fauld hoops
  L3_Naramienniki  both fluted pauldrons (lip plate, cap, lames), the shoulder cords with tassels
  L3_Rece          couters, vambraces, leather gauntlets with gilded knuckles
  L4_Tabard        chest panel (chevron + star), the hanging front panel, tassets
  L5_Pas           belt, buckle, rings, the signal horn, the sealed order
  L5_Peleryna      the gold-brown cape to mid-thigh (bones Cape1..Cape3), its rolled neck, two star bosses
  L6_Buty          poleyns, greaves, sabatons
  L7_Choragiew     the pole, its bucket and strap, the crossbar, the banner (bone Banner), two cords with tassels

Directions: v1a "Gonfalon" (the cloth hangs from a crossbar and faces back), v1b "Proporzec" (a swallow-tailed flag
flies sideways from the pole, one big pauldron). v2 = v1a developed (accepted); v3 = v2
polished for the game (darker navy and cape, a wider hem, the banner 0.15 further from the head on one bone, closed
heels); see art/zespol/postac/pan_choragwi/WPISY.md.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/pan_choragwi.py --templates DIR --out DIR --variant v3
     [--fast] [--no-render] [--no-check]   env PC_ONLY=sheet,close,player,front,roblox,sliders,hair picks the renders,
     PC_LOOK=rest:back,run:side renders single quick views
The kit and generic painter layers come from uczen_akademii / zelazny_lord (imported); some helpers follow the Guard
Recruit's (zespol/postac/baza_wojownik-v1).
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
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import numpy as np  # noqa: E402

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import zelazny_lord_kit as ZK  # noqa: E402
import zelazny_lord_paint as ZP  # noqa: E402
from uczen_akademii import G, K, P, Piece, X, Y, Z, ss, interp, lerp, w_fixed, w_arm, w_leg, w_foot, fold_rows  # noqa: E402
from uczen_akademii import (lay_ash_dust, lay_creases, lay_highlight_cap, lay_linen_folds, lay_scuffs,  # noqa: E402
                            lay_sewn_seams, outward, on_skirt, torso_w, cells)

ATLAS = K.ATLAS
VARIANT = "v3"

NAVY, NAVY_D, NAVY_L = "#272F54", "#171D38", "#434E7C"
OCHRE, OCHRE_D, OCHRE_L = "#74522A", "#4A3115", "#9C7A48"
GOLD, GOLD_D, GOLD_L = "#A8843C", "#4A3716", "#CDA95E"
THREAD, THREAD_D, THREAD_L = "#C39A48", "#6E5020", "#E6C67E"
STEEL = "#8E939A"
LINEN_D = "#968A6C"
LEATHER, LEATHER_D, LEATHER_L = "#54382A", "#30211A", "#7A573C"
RED_L = OCHRE_L

for _s, _p in (("gold", (0.47, 0.60, 0.0, 0.0)), ("mail", (0.55, 0.55, 0.0, 0.0)), ("iron", (0.5, 0.6, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p
K.SLOT_PROPS["linen"] = (0.90, 0.0, 0.06, 0.0)
K.SLOT_PROPS["leather"] = (0.62, 0.0, 0.0, 0.0)
K.SLOT_PROPS["thread"] = (0.62, 0.15, 0.0, 0.0)
K.SLOT_PROPS["bone"] = (0.48, 0.0, 0.0, 0.0)

CAPE_CHAIN = [("Cape1", Vector((0.0, 0.55, 1.28)), Vector((0.0, 0.62, 0.66))),
              ("Cape2", Vector((0.0, 0.62, 0.66)), Vector((0.0, 0.68, 0.02))),
              ("Cape3", Vector((0.0, 0.68, 0.02)), Vector((0.0, 0.82, -0.68)))]
CAPE_SWING = {"rest": (0.0, 0.0, 0.0), "walk": (12.0, 4.0, -4.0), "run": (36.0, 4.0, -26.0)}
BANNER_SWING = {"rest": 0.0, "walk": 9.0, "run": 24.0}


def is_b():
    return VARIANT == "v1b"


def vnum():
    return int("".join(c for c in VARIANT if c.isdigit()))


def v3():
    return vnum() >= 3


def polish():
    """v3's cloth: the navy and the gold-brown wool darker (the rest of the module reads these globals)."""
    global NAVY, NAVY_D, NAVY_L, OCHRE, OCHRE_L, RED_L, POLE1, BAN_C
    NAVY, NAVY_D, NAVY_L = "#222A4E", "#141A33", "#3A4470"
    OCHRE, OCHRE_L = "#5A3F26", "#7E6240"
    RED_L = OCHRE_L
    POLE1 = Vector((-1.160, 0.790, 4.020))
    BAN_C = -1.300


# ---------------------------------------------------------------------------------------------------------------
# painter


_paint_piece = P.paint_piece


def paint_piece(cv, st, fold=None, row_v=None):
    """The kit's painter plus kinds "gold" (old gilded plate, below) and "mail" (the Iron Lord's paint module)."""
    kind = st.get("kind")
    if kind not in ("gold", "mail"):
        return _paint_piece(cv, st, fold, row_v)
    cv.relief = st.get("relief", 0.0)
    if kind == "mail":
        ZP.mail(cv, st["col"], st.get("ring", 0.036))
        if fold is not None:
            P.fold_shade(cv, fold, st.get("fold_amount", 0.2), row_v, 0.5)
        for layer in st.get("layers", []):
            layer(cv)
        return
    gilt(cv, st.get("col", GOLD), st.get("seed", 1))
    for layer in st.get("layers", []):
        layer(cv)
    if st.get("rim", 0.032):
        gilt_rim(cv, st.get("rim", 0.032), st.get("rims", "all"))
    gilt_wear(cv, st.get("seed", 1), st.get("scratches", 22), st.get("rub", 0.8), st.get("rims", "all"))


P.paint_piece = paint_piece


def noise(cv, cell, seed):
    return P.value_noise(cv.h, cv.w, max(3, cv.ppu * cell), np.random.default_rng(seed))


def mix(cv, m, col, shade=True):
    """Blends the image toward `col` by the mask m (0..1), keeping the painted light and dark."""
    c = P.hexf(col)[None, None, :]
    if shade:
        c = c * cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
    cv.img = cv.img * (1 - m[..., None]) + c * m[..., None]


def lay_grime(col="#4B4034", amount=0.4, height=0.5, seed=3, top=0.0):
    """Travel dirt climbing from the hem in tongues; top: sweat and rubbing at the upper edge."""
    def f(cv):
        n = noise(cv, 0.22, seed) * 0.6 + noise(cv, 0.07, seed + 1) * 0.4
        m = np.clip(1 - cv.sv / (height * (1 + 0.55 * n)), 0, 1) ** 1.3 * amount
        if top:
            m = np.maximum(m, np.clip(1 - (cv.H - cv.sv) / (0.16 * (1 + 0.5 * n)), 0, 1) * top)
        blot = np.clip((noise(cv, 0.35, seed + 2) - 0.45) * 2, 0, 1) * amount * 0.35
        mix(cv, np.clip(np.maximum(m, blot), 0, 1), col)
    return f


def lay_edge(col, width, amount=0.8, bottom=True, top=False, edges=True, stitch=None):
    """A bound edge: a strip of another cloth folded over it, with a shadow under it and a running stitch."""
    def f(cv):
        d = np.full_like(cv.sv, 9.0)
        if bottom:
            d = np.minimum(d, cv.sv)
        if top:
            d = np.minimum(d, cv.H - cv.sv)
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        m = (d < width).astype(np.float32)
        mix(cv, m * amount, col)
        cv.mul(1 - 0.30 * np.exp(-((d - width - 0.012) / 0.014) ** 2))
        cv.mul(1 + 0.16 * np.exp(-((d - width * 0.45) / (width * 0.3)) ** 2))
        cv.hgt = np.maximum(cv.hgt, m * 0.5)
        if stitch:
            run = np.where(cv.sv < width * 1.05, cv.su, cv.sv)
            s = (np.abs(d - width * 0.80) < 0.005) & (np.sin(run * 2 * math.pi / 0.050) > -0.1)
            mix(cv, s * 0.62, stitch, False)
    return f


def lay_fade(seed=5, amount=0.42, col=RED_L):
    """Sun-faded wool: only the ridges of the folds bleached toward a dusty rose, uneven."""
    def f(cv):
        lum = cv.img.mean(axis=2)
        r = lum / max(1e-3, float(lum.mean()))
        n = noise(cv, 0.4, seed) * 0.5 + noise(cv, 0.1, seed + 1) * 0.3
        m = np.clip((r - 1.05) * 3.0 + 0.20 * n, 0, 1) * amount
        mix(cv, m, col)
    return f


def lay_stitches(col=LINEN_D, inset=0.035, step=0.045, top=True, bottom=True, edges=True):
    """A saddle stitch along the borders of a leather piece."""
    def f(cv):
        m = np.zeros_like(cv.sv, dtype=bool)
        if bottom:
            m |= (np.abs(cv.sv - inset) < 0.0045) & (np.sin(cv.su * 2 * math.pi / step) > -0.2)
        if top:
            m |= (np.abs(cv.H - cv.sv - inset) < 0.0045) & (np.sin(cv.su * 2 * math.pi / step) > -0.2)
        if edges and not cv.closed:
            m |= (np.abs(cv.edge - inset) < 0.0045) & (np.sin(cv.sv * 2 * math.pi / step) > -0.2)
        mix(cv, m * 0.62, col, False)
        cv.hgt = np.where(m, 0.35, cv.hgt)
    return f


def lay_threads(seed=7, amount=0.16):
    """Homespun wool: thick and thin threads across and along, and a worn paler edge."""
    def f(cv):
        r = np.random.default_rng(seed)
        a = np.interp(cv.sv, np.linspace(0, cv.H, max(8, int(cv.H / 0.016))), r.uniform(-1, 1, max(8, int(cv.H / 0.016))))
        b = np.interp(cv.su, np.linspace(-cv.W / 2, cv.W / 2, max(8, int(cv.W / 0.02))), r.uniform(-1, 1, max(8, int(cv.W / 0.02))))
        n = noise(cv, 0.15, seed + 1)
        cv.mul(1 + amount * (0.6 * a + 0.4 * b) * (0.7 + 0.6 * n))
        cv.hgt = cv.hgt + 0.18 * a
        d = np.minimum(cv.sv, np.clip(cv.edge, 0, None))
        mix(cv, np.clip(1 - d / 0.16, 0, 1) * np.clip(0.45 + 0.8 * n, 0, 1) * 0.45, "#A98072")
    return f


def edge_dist(cv, rims="all"):
    """Distance (studs) to the piece's rims: "all", "low" (no rim at the top: a dome) or "ends" (closed rings)."""
    d = np.minimum(cv.sv, cv.H - cv.sv) if rims != "low" else cv.sv.copy()
    if not cv.closed:
        d = np.minimum(d, np.clip(cv.edge, 0, None))
    return d


def gilt(cv, col, seed):
    """Old gilding over steel: uneven tone, brown bloom and greenish tarnish in patches, brushed streaks, dark low down."""
    P.base(cv, col, weave=0.0, mottle=0.05)
    n1, n2 = noise(cv, 0.30, seed), noise(cv, 0.09, seed + 1)
    st = P.value_noise(max(4, cv.h // 8), cv.w, 2, cv.rng)
    st = np.asarray(Image.fromarray(((st + 1) * 127).astype(np.uint8)).resize((cv.w, cv.h), Image.BILINEAR), np.float32) / 127 - 1
    cv.mul((0.84 + 0.24 * np.clip(cv.V, 0, 1)) * (1 + 0.05 * st + 0.05 * n1))
    mix(cv, np.clip(n1 * 0.8 + n2 * 0.4 - 0.05, 0, 1) * 0.50, "#5A4726")
    mix(cv, np.clip(-n1 * 0.8 + n2 * 0.5 - 0.25, 0, 1) * 0.50, "#6A6748")
    mix(cv, np.full_like(n1, 0.16), "#7A7362")  # thin gilding: the steel under it takes the orange away
    cv.hgt = cv.hgt + 0.06 * n2


def gilt_rim(cv, w, rims):
    """A rolled rim, brighter, a black-brown ditch where it meets the plate, soot settled beside it."""
    d = edge_dist(cv, rims)
    t = np.clip(d / w, 0, 1)
    m = (d < w).astype(np.float32)
    cv.mul(1 - 0.34 * np.exp(-np.clip(d - w, 0, None) / 0.050) * (d >= w))
    c = P.hexf(GOLD_L)[None, None, :] * (0.62 + 0.50 * np.sin(np.pi * t))[..., None]
    cv.img = cv.img * (1 - m[..., None]) + c * m[..., None]
    line = np.exp(-((d - w) / 0.0075) ** 2)
    mix(cv, line * 0.85, "#22170A", False)
    cv.hgt = np.maximum(cv.hgt, m * 0.8 * np.sin(np.pi * t)) - 0.5 * line


def gilt_wear(cv, seed, scratches, rub, rims):
    """The gilding rubbed through to grey steel on the rims and in a few spots; long and short scratches, dings."""
    d = edge_dist(cv, rims)
    n = noise(cv, 0.055, seed + 7) * 0.6 + noise(cv, 0.18, seed + 8) * 0.55
    bare = np.clip((n - 0.10) * 3.2, 0, 1) * np.exp(-d / 0.030) * rub
    spots = np.clip((noise(cv, 0.12, seed + 9) * 0.7 + noise(cv, 0.035, seed + 10) * 0.5 - 0.62) * 5, 0, 1) * 0.55 * rub
    mix(cv, np.clip(np.maximum(bare, spots), 0, 1), STEEL, False)
    r = random.Random(seed)
    lw = max(1, int(cv.ppu * 0.0065))

    def draw(dr):
        for k in range(int(scratches * max(0.25, min(2.0, cv.W * cv.H)))):
            x, y = r.random() * cv.w, r.random() * cv.h
            a = r.gauss(-0.6, 0.45) if r.random() < 0.7 else r.uniform(0, math.pi)
            ln = (r.uniform(0.18, 0.42) if k % 5 == 0 else r.uniform(0.04, 0.15)) * cv.ppu
            e = (x + math.cos(a) * ln, y + math.sin(a) * ln)
            dr.line((x, y + lw, e[0], e[1] + lw), fill=(248, 226, 170, 120), width=lw)
            dr.line((x, y, *e), fill=(46, 32, 14, 190), width=lw)
        for _ in range(int(5 * cv.W * cv.H)):  # dings
            x, y, q = r.random() * cv.w, r.random() * cv.h, r.uniform(0.010, 0.022) * cv.ppu
            dr.ellipse((x - q, y - q, x + q, y + q), fill=(70, 50, 22, 150))
            dr.arc((x - q, y - q, x + q, y + q), 20, 160, fill=(240, 216, 160, 170), width=lw)
    cv.overlay(draw, relief=-0.25)


def lay_vine(where="low", offset=0.10, amp=0.028, period=0.20, seed=1):
    """An engraved runner along a rim: a wavy stem with a curl and a leaf in every bend, cut dark, one lit side."""
    def f(cv):
        def paths():
            out = []
            if where in ("low", "top", "both"):
                for sv0 in ([offset] if where != "top" else []) + ([cv.H - offset] if where != "low" else []):
                    h = cv.half_at(sv0)
                    out.append((lambda t, a, sv0=sv0, h=h: cv.px(-h + t, sv0 + a), 2 * h))
            if where == "edges":
                for s in (-1, 1):
                    out.append((lambda t, a, s=s: cv.px(s * (cv.half_at(t) - offset + a), t), cv.H))
            return out

        def ink(d, dx, dy, col, w):
            for at, L in paths():
                pts = [at(t, amp * math.sin(2 * math.pi * t / period)) for t in np.arange(0.02, L - 0.02, period / 14)]
                d.line([(x + dx, y + dy) for x, y in pts], fill=col, width=w, joint="curve")
                for k in range(int(L / period * 2)):
                    t0 = (k + 0.5) * period / 2
                    s = 1 if k % 2 == 0 else -1
                    if t0 > L - 0.05:
                        continue
                    curl = [at(t0 + period * 0.17 * q * math.cos(3.6 * q), -s * amp * 0.2 + s * amp * 0.9 * math.sin(3.6 * q))
                            for q in np.linspace(0, 1, 9)]
                    d.line([(x + dx, y + dy) for x, y in curl], fill=col, width=w)
                    x, y = at(t0 + period * 0.23, s * amp * 0.15)
                    e = amp * 0.32 * cv.ppu
                    d.ellipse((x - e + dx, y - e + dy, x + e + dx, y + e + dy), fill=col)
        w = max(2, int(0.0095 * cv.ppu))
        cv.overlay(lambda d: ink(d, w * 0.7, w * 0.7, (232, 204, 140, 150), w), relief=0.0)
        cv.overlay(lambda d: ink(d, 0, 0, (52, 36, 14, 225), w), relief=-0.6)
    return f


def lay_grooves(fracs, v0=0.0, v1=1.0, w=0.012, depth=0.30):
    """Engraved lines running up the plate at fractions of the half width, each with one lit lip."""
    def f(cv):
        k = np.clip((cv.V - v0) / 0.08, 0, 1) * np.clip((v1 - cv.V) / 0.08, 0, 1)
        for fr in fracs:
            d = cv.su - fr * cv.half
            cv.mul(1 - depth * 1.5 * np.exp(-(d / w) ** 2) * k + depth * 0.8 * np.exp(-((d - w * 1.9) / w) ** 2) * k)
            cv.hgt = cv.hgt - 0.7 * np.exp(-(d / w) ** 2) * k
    return f


def lay_flute_shade(n, depth=0.22):
    """The flutes modelled in the dome, deepened: dark valleys on the odd columns, a lit crest beside them."""
    def f(cv):
        fr = np.clip((cv.su + cv.half) / np.maximum(1e-4, 2 * cv.half), 0, 1) * n
        c = np.cos(2 * math.pi * fr)
        k = np.clip((cv.V - 0.16) / 0.10, 0, 1) * np.clip((1.02 - cv.V) / 0.25, 0, 1)
        cv.mul(1 - depth * k * np.clip(-c, 0, 1) ** 1.6 + 0.10 * k * np.clip(c, 0, 1) ** 3)
        cv.hgt = cv.hgt + 0.35 * k * c
    return f


def lay_studs(where="low", offset=0.07, step=0.15, r_=0.019, seed=1):
    """Hand-set rivets with a dirt ring each."""
    def f(cv):
        r = random.Random(seed)
        pts = []
        if where in ("edges", "all"):
            for s in (-1, 1):
                t = step * 0.6
                while t < cv.H - 0.05:
                    pts.append((s * (cv.half_at(t) - offset), t))
                    t += step * r.uniform(0.85, 1.15)
        if where in ("low", "top", "all"):
            sv = offset if where != "top" else cv.H - offset
            h = cv.half_at(sv) - 0.04
            n = max(2, int(2 * h / step))
            pts += [(-h + 2 * h * (k + 0.5 + r.uniform(-0.1, 0.1)) / n, sv) for k in range(n)]

        def draw(d):
            for su, sv in pts:
                x, y = cv.px(su, sv)
                q = r_ * r.uniform(0.9, 1.1) * cv.ppu
                d.ellipse((x - q * 1.5, y - q * 1.35, x + q * 1.5, y + q * 1.8), fill=(30, 20, 9, 210))
                d.ellipse((x - q, y - q, x + q, y + q), fill=P.rgb8(P.hexf(GOLD)))
                d.ellipse((x - q * .6, y - q * .7, x + q * .2, y + q * .1), fill=P.rgb8(P.hexf("#EBCB88")))
        cv.overlay(draw, relief=0.8)
    return f


def star_shape(d, x, y, R, light, dark, line, w, diag=0.62, inner=0.27):
    """The house star: eight rays (the four long ones straight), every ray split into a lit and a shaded half."""
    pts = []
    for k in range(16):
        q = R * ((1.0 if k % 4 == 0 else diag) if k % 2 == 0 else inner * 1.18)
        a = math.pi * k / 8 - math.pi / 2
        pts.append((x + q * math.cos(a), y + q * math.sin(a)))
    d.polygon(pts, fill=line)
    d.line(pts + pts[:2], fill=line, width=max(1, int(w * 2)), joint="curve")
    for k in range(0, 16, 2):
        first = k in (0, 2, 4, 6, 14)  # lit from the upper left
        d.polygon([(x, y), pts[k - 1], pts[k]], fill=light if first else dark)
        d.polygon([(x, y), pts[k], pts[(k + 1) % 16]], fill=dark if first else light)


def lay_star(su, sv, R, light=THREAD_L, dark="#A37B34", line=NAVY_D, rows=True, relief=0.8):
    """The star sewn on in gold thread: couching lines across the rays."""
    def f(cv):
        y0 = sv if sv >= 0 else cv.H + sv
        cv.overlay(lambda d: star_shape(d, *cv.px(su, y0), R * cv.ppu, P.rgb8(P.hexf(light)), P.rgb8(P.hexf(dark)),
                                        P.rgb8(P.hexf(line)), 0.016 * cv.ppu), relief=relief)
        if rows:  # the thread's grain, only on the star
            r = np.hypot(cv.su - su, cv.sv - y0) / R
            g = np.sin((cv.su - su + 0.35 * (cv.sv - y0)) * 2 * math.pi / 0.022) * (r < 1.0)
            lum = cv.img[..., 0] > P.hexf(dark)[0] * 0.85
            cv.mul(1 + 0.10 * g * lum)
            mix(cv, np.clip(noise(cv, 0.06, 77) - 0.25, 0, 1) * lum * (r < 1.0) * 0.55, THREAD_D)
    return f


def lay_chevron(su, sv, half, rise, w, col=THREAD, line=NAVY_D):
    """A chevron (point up) in gold braid: outline, two borders and a herringbone between them."""
    def f(cv):
        y0 = sv if sv >= 0 else cv.H + sv

        def band(o0, o1):
            return [cv.px(su - half, y0 - rise + o0), cv.px(su, y0 + o0), cv.px(su + half, y0 - rise + o0),
                    cv.px(su + half, y0 - rise + o1), cv.px(su, y0 + o1), cv.px(su - half, y0 - rise + o1)]

        def draw(d):
            e = 0.016
            d.polygon(band(e, -w - e), fill=P.rgb8(P.hexf(line)))
            d.polygon(band(0, -w), fill=P.rgb8(P.hexf(col)))
            d.polygon(band(-w * 0.22, -w * 0.78), fill=P.rgb8(P.hexf(col) * 0.72))
            n = max(4, int(half / 0.030))
            q = max(1, int(0.007 * cv.ppu))
            for s in (-1, 1):
                for k in range(n):
                    t = (k + 0.5) / n
                    x0, z0 = su + s * half * t, y0 - rise * t
                    a, b = cv.px(x0 - 0.010 * s, z0 - w * 0.22), cv.px(x0 + 0.014 * s, z0 - w * 0.78)
                    d.line((*a, *b), fill=P.rgb8(P.hexf(THREAD_L)), width=q)
        cv.overlay(draw, relief=0.75)
    return f


def lay_braid(width=0.030, inset=0.040, bottom=True, top=False, edges=True, col=THREAD):
    """A gold cord sewn along the borders: dark bed, twisted strands."""
    def f(cv):
        d = np.full_like(cv.sv, 9.0)
        run = cv.su.copy()
        if bottom:
            d = np.abs(cv.sv - inset)
        if top:
            q = np.abs(cv.H - cv.sv - inset)
            d = np.minimum(d, q)
        if edges and not cv.closed:
            q = np.abs(cv.edge - inset)
            run = np.where(q < d, cv.sv, run)
            d = np.where((cv.sv > inset - width) | (not bottom), np.minimum(d, q), d)
        m = np.clip((width / 2 - d) / 0.004, 0, 1)
        bed = np.exp(-((d - width * 0.62) / 0.009) ** 2)
        cv.mul(1 - 0.45 * bed)
        tw = np.sin((run + d * 0.9) * 2 * math.pi / 0.040)
        c = P.hexf(col)[None, None, :] * (0.88 + 0.26 * tw - 0.25 * (d / (width / 2)) ** 2)[..., None]
        wear = np.clip(noise(cv, 0.10, 21) - 0.55, 0, 1)[..., None]
        c = c * (1 - wear) + P.hexf(THREAD_D) * wear
        cv.img = cv.img * (1 - m[..., None]) + c * m[..., None]
        cv.hgt = np.maximum(cv.hgt, m * (0.7 + 0.2 * tw))
    return f


def lay_hem_band(width, col, n_chev=0, line=THREAD):
    """A band of the other cloth along the hem, gold lines on both sides, small chevrons in it."""
    def f(cv):
        m = np.clip((width - cv.sv) / 0.006, 0, 1)
        mix(cv, m, col)
        cv.mul(1 - 0.30 * np.exp(-((cv.sv - width - 0.016) / 0.014) ** 2))

        def draw(d):
            for sv, w in ((width, 0.020), (0.030, 0.014)):
                d.line((*cv.px(-cv.W, sv), *cv.px(cv.W, sv)), fill=P.rgb8(P.hexf(line)), width=max(2, int(w * cv.ppu)))
            h = cv.half_at(width / 2)
            for k in range(n_chev):
                su = -h + 2 * h * (k + 0.5) / n_chev
                a, r = h / n_chev * 0.52, width * 0.26
                pts = [cv.px(su - a, width * 0.42 - r * 0.5), cv.px(su, width * 0.42 + r), cv.px(su + a, width * 0.42 - r * 0.5)]
                d.line(pts, fill=P.rgb8(P.hexf(line)), width=max(2, int(0.020 * cv.ppu)), joint="curve")
                x, y = cv.px(su, width * 0.30)
                e = 0.013 * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=P.rgb8(P.hexf(line)))
        cv.overlay(draw, relief=0.5)
    return f


def lay_diaper(cell=0.20, amount=0.20, col=OCHRE_L):
    """Woven tone on tone: a diamond lattice with a small star in every cell."""
    def f(cv):
        x, y = cv.su / cell, cv.sv / (cell * 1.25)
        a, b = x + y, x - y
        line = np.exp(-((np.abs(a - np.round(a))) / 0.045) ** 2) + np.exp(-((np.abs(b - np.round(b))) / 0.045) ** 2)
        fa, fb = a - np.floor(a) - 0.5, b - np.floor(b) - 0.5
        u, v = (fa + fb) * 0.5, (fa - fb) * 0.5
        r, t = np.hypot(u, v), np.arctan2(v, u)
        st_ = np.clip((0.17 * (0.55 + 0.45 * np.cos(4 * t)) - r) / 0.02, 0, 1)
        k = np.clip(line * 0.6 + st_, 0, 1) * (0.65 + 0.5 * noise(cv, 0.2, 31))
        mix(cv, np.clip(k, 0, 1) * amount, col)
        cv.hgt = cv.hgt + 0.22 * k
    return f


def lay_quilt(n=7, step=0.16):
    """Padded hose: diamond stitching, the pads lit in the middle."""
    def f(cv):
        x = cv.su / np.maximum(cv.half, 1e-3) * n / 2
        a, b = x + cv.sv / step / 2, x - cv.sv / step / 2
        m = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
        cv.mul((0.80 + 0.34 * np.clip(m / 0.5, 0, 1) ** 0.6) * (1 - 0.42 * np.exp(-(m / 0.05) ** 2)))
        cv.hgt = cv.hgt + 0.9 * np.clip(m / 0.5, 0, 1) ** 0.5
    return f


def lay_frayed(height=0.14, seed=9, amount=0.5, col="#6E6A70", threads=70):
    """A torn end: darker, bleached in tongues, loose threads."""
    def f(cv):
        n = noise(cv, 0.06, seed) * 0.6 + noise(cv, 0.20, seed + 1) * 0.5
        k = np.clip(1 - cv.sv / (height * (1 + 0.6 * n)), 0, 1) ** 1.2 * amount
        mix(cv, k, col)
        r = random.Random(seed)

        def draw(d):
            for _ in range(int(cv.W * threads)):
                su, s0, L = r.uniform(-cv.W / 2, cv.W / 2), r.uniform(0.0, 0.05), r.uniform(0.03, 0.11)
                c = P.rgb8(P.hexf(col) * r.uniform(0.8, 1.5))
                d.line((*cv.px(su, s0), *cv.px(su + r.uniform(-0.015, 0.015), s0 + L)), fill=c + (150,), width=max(1, int(0.005 * cv.ppu)))
        cv.overlay(draw, relief=0.2)
    return f


def lay_mends(spots, thread=LINEN_D):
    """Cuts in the cloth sewn up by hand: a dark slit and whip stitches; (su, sv, length, degrees)."""
    def f(cv):
        def draw(d):
            w = max(1, int(0.009 * cv.ppu))
            for su, sv, L, deg in spots:
                ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
                a, b = cv.px(su - ca * L / 2, sv - sa * L / 2), cv.px(su + ca * L / 2, sv + sa * L / 2)
                d.line((*a, *b), fill=(12, 12, 20, 255), width=w * 2)
                n = max(3, int(L / 0.035))
                for k in range(n):
                    t = (k + 0.5) / n - 0.5
                    c = (su + ca * L * t, sv + sa * L * t)
                    p0, p1 = cv.px(c[0] - sa * 0.026 + 0.008, c[1] + ca * 0.026), cv.px(c[0] + sa * 0.026, c[1] - ca * 0.026)
                    d.line((*p0, *p1), fill=P.rgb8(P.hexf(thread)), width=w)
        cv.overlay(draw, relief=0.5)
    return f


def lay_horn():
    """The horn: dark at the bell, amber and cream towards the mouthpiece, streaks along it, worn polish."""
    def f(cv):
        c0, c1, c2 = P.hexf("#2C211B"), P.hexf("#8A6540"), P.hexf("#D8C39A")
        n = P.value_noise(max(4, cv.h // 14), cv.w, 3, cv.rng)
        n = np.asarray(Image.fromarray(((n + 1) * 127).astype(np.uint8)).resize((cv.w, cv.h), Image.BILINEAR), np.float32) / 127 - 1
        t = np.clip(cv.V + 0.14 * n, 0, 1)[..., None]
        cv.img = np.where(t < 0.45, c0 + (c1 - c0) * t / 0.45, c1 + (c2 - c1) * (t - 0.45) / 0.55).astype(np.float32)
        cv.mul(1 + 0.16 * n)
        cv.hgt = cv.hgt + 0.2 * n
    return f


# ---------------------------------------------------------------------------------------------------------------
# geometry helpers


# the hauberk's body: (z, half width, half depth, centre y, exponent)
GP = [(0.30, 0.752, 0.488, 0.00, 2.40), (0.50, 0.700, 0.452, 0.00, 2.40), (0.72, 0.706, 0.452, 0.00, 2.40),
      (0.95, 0.790, 0.478, -0.010, 2.40), (1.18, 0.878, 0.496, -0.018, 2.45), (1.36, 0.915, 0.492, -0.015, 2.45),
      (1.52, 0.900, 0.468, -0.010, 2.45), (1.66, 0.806, 0.424, 0.00, 2.40), (1.76, 0.656, 0.372, 0.01, 2.30),
      (1.85, 0.500, 0.340, 0.01, 2.10)]


def on_gam(t, z, out=0.0):
    zs = [q[0] for q in GP]
    a, b, cy, n = (interp(z, zs, [q[k] for q in GP]) for k in (1, 2, 3, 4))
    x, y = G.se(math.radians(t), a + out, b + out, n)
    return Vector((x, y + cy, z))


def low_pt(t, z, out=0.0):
    """The skirt's surface under the belt (mail 0, faulds, tassets and the panel further out), narrow by the hands."""
    q = on_gam(t, max(z, 0.30), 0.012 + out).lerp(on_skirt(t, z, 0.012 + out), ss(0.36, 0.04, z))
    q.z = z
    q.x = math.copysign(min(abs(q.x), 0.775 + 0.55 * out + 0.13 * ss(-0.22, -0.55, z)), q.x)
    return q


def low_w(band=0.45):
    """Skirt, hoops, tassets: from the LowerTorso to the thighs in one long bend."""
    def f(p):
        c = p.y / (math.hypot(p.x, p.y) or 1.0)
        leg = ss(0.24, -0.50, p.z) * interp(c, [-1.0, -0.75, -0.2, 0.35, 0.8, 1.0], [0.76, 0.75, 0.60, 0.60, 0.86, 0.88])
        left = ss(-1, 1, p.x / band)
        return {b: v for b, v in {"LowerTorso": 1 - leg, "LeftUpperLeg": leg * left,
                                  "RightUpperLeg": leg * (1 - left)}.items() if v > 1e-4}
    return f


gam_w = low_w()


def trunk_w(p):
    return torso_w(p) if p.z > 0.30 else gam_w(p)


def strip(name, layer, slot, style, wt, path, side, width, thick=0.012, inside=None, density=0.4, share=None):
    """A ribbon along `path`; side(k) = the unit vector across it."""
    rows = [[], []]
    m = len(path)
    for k, q in enumerate(path):
        w = width(k / (m - 1)) if callable(width) else width
        sd = side(k) if callable(side) else side
        for j, r in enumerate(rows):
            r.append(q + sd * (w * (j - 0.5)))
    return Piece(name, layer, slot, style, wt, rows=rows, closed=False,
                 double={"thick": thick, "style": style, "slot": slot, "density": density}, inside=inside, share=share)


def stud(c, o, r, name, layer, wt, style="iron", slot="iron", n=6, share="stud"):
    o = o.normalized()
    return Piece(name, layer, slot, style, wt, rows=G.lathe(c - o * 0.01, o, [(r, 0.0), (r * 0.8, r * 0.55)], n),
                 closed=True, uvmode="norm", caps=(None, c + o * r * 0.75), share=share, inside=c - o * 0.01)


def tube(path, r, sides, name, layer, slot, style, wt, closed=False, share=None, inside=None, ends=True):
    return Piece(name, layer, slot, style, wt, rows=G.tube_rows(path, r, sides, closed_path=closed), closed=True,
                 uvmode="norm", caps=(None, None) if closed or not ends else (path[0], path[-1]),
                 inside=inside or path[len(path) // 2], share=share)


def smooth_interp(x, xs, ys):
    """interp() with rounded corners: the mean over a window, or the shoulder's outline broke at every profile row."""
    return sum(interp(x + d, xs, ys) for d in (-0.09, -0.06, -0.03, 0.0, 0.03, 0.06, 0.09)) / 7


def mir(rows, sx):
    """Open arcs run from the front on the left side; the right side's reversed, so both can share one tile."""
    return rows if sx > 0 else [row[::-1] for row in rows]


def lined(thick=0.022, style="gold_in", slot="gold", density=0.2, rim=False):
    d = {"thick": thick, "style": style, "slot": slot, "density": density}
    if rim:
        d["rim_only"] = True
    return d


def tassel(c, d, L, r, name, layer, wt, share="tassel"):
    """A thread tassel: a bound head and a skirt of threads, hanging along d."""
    d = d.normalized()
    rows = G.lathe(c, d, [(r * 0.55, 0.0), (r * 0.80, L * 0.16), (r * 0.48, L * 0.30), (r * 0.95, L * 0.62), (r * 1.10, L)], 6)
    return Piece(name, layer, "thread", "tassel", wt, rows=rows, closed=True, uvmode="norm",
                 caps=(c - d * r * 0.3, c + d * L * 0.94), inside=c + d * L * 0.5, share=share)


def star_boss(c, o, R, name, layer, wt, share="boss"):
    v, f = G.prism(G.star_outline(8, R, R * 0.52), 0.028, c, G.mat_look(o), dome=R * 0.30)
    return Piece(name, layer, "gold", "boss", wt, verts=v, faces=f, inside=c, share=share)


def front_hit(bvh, x, z, out):
    h = bvh.ray_cast(Vector((x, -3.0, z)), Y, 4.0)
    q = h[0] if h[0] is not None else Vector((x, -0.5, z))
    return Vector((x, q.y - out, z))


# ---------------------------------------------------------------------------------------------------------------
# L1 mail and hose


def under(body):
    L = "L1_Spod"
    pcs = []
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 20) for z, a, b, cy, n in GP if z not in (0.50, 1.36, 1.85)]
    pcs.append(Piece("mail_body", L, "mail", "mail", torso_w, rows=rows, closed=True))
    C = 24
    zs = (-0.62, -0.42, -0.16, 0.10, 0.34)
    rows, F = [], []
    for j, z in enumerate(zs):
        row, f2 = [], []
        for i in range(C):
            t = 90 + 360 * i / C
            f = math.sin(math.radians(t) * 7 + 0.6) * 0.7 + math.sin(math.radians(t) * 5) * 0.3
            row.append(low_pt(t, z, 0.026 * f * ss(0.2, -0.5, z)) + (Z * (0.025 * f) if j == 0 else Vector()))
            f2.append(f * ss(0.3, -0.2, z))
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("mail_skirt", L, "mail", "mail_skirt", gam_w, rows=rows, closed=True, fold=F, inside=Vector((0, 0, 0)),
                     double={"thick": 0.030, "style": "mail_in", "slot": "linen", "density": 0.18}))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(0.62, 0.228), (0.80, 0.240), (0.98, 0.248), (1.14, 0.250), (1.26, 0.250)]
        rows, c = [], []
        for z, r in prof:
            cc = Vector((sx * 0.957, 0.0, z))
            rows.append(G.ring(cc, r, r * 0.97, 2.1, 12))
            c.append(cc)
        for z in (1.38, 1.50, 1.57):  # under the domes
            e = math.sqrt(max(0.0, 1.0 - ((z - 1.30) / 0.31) ** 2))
            outer, inner = 0.90 + 0.27 * e, interp(z, [1.38, 1.50, 1.57], [0.76, 0.78, 0.80])
            cc = Vector((sx * (outer + inner) / 2, 0.0, z))
            rows.append(G.ring(cc, (outer - inner) / 2, 0.26 * e + 0.01, 2.1, 12))
            c.append(cc)
        rows, F = fold_rows(rows, c, [0.004, 0.010, 0.012, 0.008, 0.004, 0, 0, 0], 5, phase=sx)
        pcs.append(Piece("mail_sleeve_" + side, L, "mail", "mail_sleeve", w_arm(side), rows=rows, closed=True, fold=F,
                         caps=(None, Vector((sx * 0.86, 0, 1.585)))))
    rows = [G.ring(Vector((0, 0, z)), a, b, 2.4, 14) for z, a, b in ((-0.17, 0.655, 0.355), (0.04, 0.690, 0.420), (0.30, 0.665, 0.412))]
    pcs.append(Piece("hose_seat", L, "linen", "hose_seat", U.w_trunk, rows=rows, closed=True, caps=(Vector((0, 0, -0.14)), None)))
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(-1.24, 0.290, 0.298, 0.010), (-1.04, 0.318, 0.326, 0.0), (-0.84, 0.334, 0.342, 0.0), (-0.62, 0.340, 0.345, 0.0),
                (-0.38, 0.338, 0.340, 0.0), (-0.14, 0.314, 0.328, 0.0)]
        rows = [G.ring(Vector((sx * 0.342, cy, z)), a, b, 2.1, 12) for z, a, b, cy in prof]
        for q in rows[-1]:
            q.x = sx * max(abs(q.x) if q.x * sx > 0 else 0.0, 0.055)
        pcs.append(Piece("hose_" + side, L, "linen", "hose", w_leg(side), rows=rows, closed=True))
    al = {p.name: p for p in pcs}
    rad = lambda q: Vector((q.x, q.y, 0)).normalized()  # noqa: E731
    for sd, sx in (("Left", 1.0), ("Right", -1.0)):
        p = al["mail_sleeve_" + sd]
        K.push_out_body(p.rows, K.pose_frames(body, ("UpperTorso", sd + "UpperArm", sd + "LowerArm")), p.weights, Vector((sx, 0, 0)))
        p = al["hose_" + sd]
        K.push_out_body(p.rows, K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg")), p.weights,
                        lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(), reach=0.12, tol=0.01)
    fr = K.pose_frames(body, ("UpperTorso", "LowerTorso", "LeftUpperArm", "RightUpperArm"))
    K.push_out_body(al["mail_body"].rows, fr, torso_w, lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01)
    fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"))
    K.push_out_body(al["hose_seat"].rows, fr, U.w_trunk, rad, reach=0.12, tol=0.008)
    print("  mail skirt: moved", K.push_out_body(al["mail_skirt"].rows, fr, gam_w, rad, reach=0.24, tol=0.0))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L2 the cuirass


BR = [(0.44, 74.0), (0.50, 74.0), (0.66, 76.0), (0.86, 76.0), (1.05, 70.0), (1.22, 60.0), (1.38, 53.0), (1.52, 50.0), (1.62, 48.0)]


def chest_pt(t, z, out=0.0):
    """The breastplate's surface: a full chest over a drawn-in waist, a soft keel."""
    p = on_gam(t, z, 0.032 + out)
    q = (t + 90.0) / 75.0
    p.y -= (0.075 * math.cos(max(-1.0, min(1.0, q)) * math.pi / 2)
            * math.sin(math.pi * min(1.0, max(0.0, (z - 0.42) / 1.20))) ** 0.7)
    p.y -= 0.020 * max(0.0, 1 - abs(q) / 0.22) * ss(0.5, 0.8, z) * (1 - ss(1.35, 1.6, z))
    return p


def cuirass(body):
    L = "L2_Napiersnik"
    pcs = []
    C = 15
    rows = []
    for j, (z, half) in enumerate(BR):
        row = []
        for i in range(C):
            q = 2 * i / (C - 1) - 1
            zz = z - 0.17 * ss(1.2, 1.62, z) * (1 - min(1.0, abs(q) / 0.62) ** 2)
            row.append(chest_pt(-90 + q * half, zz, 0.022 if j == 0 else 0.0))
        rows.append(row)
    pcs.append(Piece("breast", L, "gold", "breast", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.0)), double=lined(rim=True)))
    rows = []
    for z, half in ((0.46, 74.0), (0.66, 76.0), (0.90, 74.0), (1.14, 64.0), (1.36, 56.0), (1.56, 52.0), (1.70, 56.0)):
        rows.append([on_gam(90 + half * (2 * i / 12 - 1), z, 0.030) for i in range(13)])
    pcs.append(Piece("back", L, "gold", "back", torso_w, rows=rows, closed=False, inside=Vector((0, 0, 1.0))))
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    for p, y in zip(pcs, (-0.3, 0.3)):
        K.push_out_body(p.rows, fr, torso_w, lambda q, y=y: Vector((-math.copysign(1, q.x), y, 0)).normalized(), reach=0.10, tol=0.008)
    for k, (z1, z0, out) in enumerate(((0.30, 0.06, 0.036), (0.10, -0.13, 0.030))):  # two hoops under the belt
        rows = [[low_pt(90 + 360 * i / 26, z, out + o) for i in range(26)] for z, o in ((z0, 0.014), (z0 + 0.026, 0.026), (z1, 0.0))]
        pcs.append(Piece(f"fauld_{k}", L, "gold", "fauld", gam_w, rows=rows, closed=True, inside=Vector((0, 0, z0)), double=lined(rim=True)))
    lames = [[(1.60, 0.845, 0.462), (1.615, 0.850, 0.470), (1.68, 0.765, 0.428), (1.74, 0.690, 0.395)],
             [(1.72, 0.712, 0.412), (1.735, 0.712, 0.415), (1.82, 0.560, 0.365), (1.90, 0.455, 0.345), (1.99, 0.452, 0.350)]]
    for k, prof in enumerate(lames):
        rows = [G.ring(Vector((0, 0.008, z)), a, b, 2.25, 18) for z, a, b in prof]
        if k:  # the collar's edge dips in front, stands higher behind
            for q in rows[-1]:
                q.z += 0.028 * q.y / 0.35
        pcs.append(Piece(f"gorget_{k}", L, "gold", "gorget", w_fixed({"UpperTorso": 1.0}), rows=rows, closed=True,
                         inside=Vector((0, 0, prof[0][0] + 0.05)), double=lined(0.018, rim=True)))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 pauldrons


def pauldron(sx, scale=1.0, small=False):
    L = "L3_Naramienniki"
    side = "Left" if sx > 0 else "Right"
    tc = 0.0 if sx > 0 else 180.0
    pcs = []
    C0 = Vector((sx * 0.90, 0.0, 1.34))
    rx, ry, rz = 0.555 * scale, 0.560 * scale, 0.555 * scale

    def w_cap(p):
        k = ss(0.60, 1.05, abs(p.x)) * ss(1.80, 1.25, p.z) * 0.70
        return {"UpperTorso": 1 - k, side + "UpperArm": k}
    N = 17
    if not small:
        for nm, zs, off, half in (
                ("lip", [(1.15, 0.050), (1.175, 0.068), (1.27, 0.030), (1.40, 0.006)], 0.0, 114.0),
                ("cap", [(1.33, 0.022), (1.352, 0.038), (1.46, 0.016), (1.60, 0.010), (1.72, 0.008), (1.81, 0.004), (1.868, 0.0)], 0.024, 122.0)):
            rows = []
            for j, (z, o) in enumerate(zs):
                e = math.sqrt(max(0.004, 1.0 - ((z - C0.z) / rz) ** 2)) if z > C0.z else 1.0
                hf = half + 30.0 * ss(1.45, 1.85, z)
                row = G.ring(Vector((C0.x, 0, z)), rx * e + off + o, ry * e + off + o, 2.1, N, tc - hf, tc + hf)
                if nm == "cap" and j >= 2:  # flutes: the even columns stand out
                    c = Vector((C0.x, 0, z))
                    row = [c + (q - c) * (1 + (0.040 if i % 2 == 0 else -0.040) * e ** 0.5) for i, q in enumerate(row)]
                rows.append(row)
            top = Vector((C0.x - sx * 0.03, 0, C0.z + rz * 0.985)) if nm == "cap" else None
            pcs.append(Piece(f"pauldron_{side}_{nm}", L, "gold", "pauldron_" + nm, w_cap, rows=mir(rows, sx), closed=False, caps=(None, top),
                             inside=C0 - Vector((sx * 0.1, 0, 0.15)), share="pauldron_" + nm,
                             double=lined(0.026, rim=nm == "cap")))
    n = 2 if not small else 2
    for k in range(n):
        z1 = (1.18 if not small else 1.42) - 0.150 * k
        z0 = z1 - 0.19
        r1 = 0.392 - 0.022 * k if not small else 0.330
        rows = [G.ring(Vector((sx * 0.975, 0, z)), r * 0.97, r, 2.1, 12, tc - 108, tc + 108)
                for z, r in ((z0, r1 + 0.030), (z0 + 0.022, r1 + 0.042), (z1, r1))]
        pcs.append(Piece(f"lame_{side}_{k}", L, "gold", "lame", side + "UpperArm", rows=mir(rows, sx), closed=False,
                         inside=Vector((sx * 0.95, 0, z0)), double=lined(0.022), share="lame"))
    if not small:  # the star on the front of the cap
        d = Vector((sx * 0.30, -0.92, 0.26)).normalized()
        bvh = K.grid_bvh(pcs[:2])
        h = bvh.ray_cast(C0 + d * 2, -d, 3)
        if h[0] is not None:
            pcs.append(star_boss(h[0] + d * 0.008, d, 0.105, f"boss_{side}", L, w_fixed(surf_weights(pcs[1])(h[0]))))
    return pcs


def shoulder_cords(front):
    """Two gold cords looped from the left shoulder to the collar, a tassel at the outer knot."""
    L = "L3_Naramienniki"
    bvh = K.grid_bvh(front)
    wt = w_fixed({"UpperTorso": 1.0})
    pcs = []
    a, b = Vector((0.565, 0, 1.47)), Vector((0.235, 0, 1.63))
    for k, (dip, r) in enumerate(((0.26, 0.019), (0.42, 0.019))):
        path = []
        for i in range(9):
            u = i / 8
            z = lerp(a.z, b.z, u) - dip * math.sin(math.pi * u) ** 0.9
            path.append(front_hit(bvh, lerp(a.x, b.x, u), z, r * 0.85))
        pcs.append(tube(path, r, 5, f"cord_chest_{k}", L, "thread", "cord", wt, share="cordc"))
    q = front_hit(bvh, a.x - 0.01, a.z - 0.02, 0.030)
    vv, ff = G.rounded_box(q, (0.085, 0.07, 0.085), 0.022, None, 1)
    pcs.append(Piece("cord_knot", L, "thread", "knot", wt, verts=vv, faces=ff, inside=q, share="knot"))
    for k, (dx, ln) in enumerate(((-0.030, 0.20), (0.045, 0.14))):
        e = front_hit(bvh, q.x + dx, q.z - 0.09 - 0.05 * (1 - k), 0.030)
        pcs.append(tube([q + X * dx * 0.5, e], 0.012, 4, f"cord_drop_{k}", L, "thread", "cord", wt, share="cordd"))
        pcs.append(tassel(e, Vector((0.02, -0.10, -1)), ln, 0.040, f"tassel_chest_{k}", L, wt))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L3 arms, L6 legs


def arms(body):
    L = "L3_Rece"
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        c = Vector((sx * 0.96, 0.0, 0.0))
        prof = [(0.12, 0.212), (0.145, 0.222), (0.30, 0.224), (0.46, 0.242), (0.62, 0.262), (0.66, 0.276), (0.68, 0.268)]
        rows = [G.ring(Vector((c.x, -0.005, z)), r, r * 1.04, 2.3, 12) for z, r in prof]
        pcs.append(Piece("vambrace_" + side, L, "gold", "vambrace", side + "LowerArm", rows=rows, closed=True,
                         inside=c + Z * 0.4, share="vambrace"))
        ce = Vector((sx * 1.03, 0.12, 0.80))
        nrm = Vector((sx * 0.75, 0.66, 0.0)).normalized()
        wt = w_fixed({side + "UpperArm": 0.5, side + "LowerArm": 0.5})
        rows = G.lathe(ce, nrm, [(0.185, -0.02), (0.180, 0.022), (0.12, 0.070), (0.05, 0.100)], 10)
        p = Piece("couter_" + side, L, "gold", "cop", wt, rows=rows, closed=True, uvmode="norm", caps=(None, ce + nrm * 0.118), share="couter")
        K.push_out_body(p.rows, K.pose_frames(body, (side + "UpperArm", side + "LowerArm")), wt, nrm, reach=0.1, tol=0.008)
        pcs.append(p)
        # a leather glove; the plate over the knuckles is its own shell
        prof = [(-0.355, 0.092, 0.142, -0.012), (-0.28, 0.130, 0.205, -0.03), (-0.14, 0.149, 0.255, -0.045),
                (-0.02, 0.152, 0.235, -0.035), (0.05, 0.172, 0.212, -0.014), (0.13, 0.205, 0.226, -0.010), (0.155, 0.196, 0.214, -0.010)]
        rows = [G.ring(Vector((c.x, cy, z)), a, b, 2.4, 12) for z, a, b, cy in prof]
        p = Piece("glove_" + side, L, "leather", "glove", side + "Hand", rows=rows, closed=True,
                  caps=(Vector((c.x, -0.012, -0.385)), None), inside=Vector((c.x, -0.01, -0.1)), share="glove")
        fr = K.pose_frames(body, (side + "Hand",), poses=("rest",))
        K.push_out_body(p.rows, fr, w_fixed({side + "Hand": 1.0}),
                        lambda q, cx=c.x: Vector((q.x - cx, q.y + 0.012, 0)).normalized(), reach=0.06, tol=0.006)
        pcs.append(p)
        rows = []
        tc = 0.0 if sx > 0 else 180.0
        for z, o in ((-0.235, 0.026), (-0.215, 0.034), (-0.10, 0.030), (0.04, 0.030)):
            a, b, cy = (interp(z, [q[0] for q in prof], [q[k] for q in prof]) for k in (1, 2, 3))
            rows.append(G.ring(Vector((c.x, cy, z)), a + o, b + o, 2.4, 7, tc - 62, tc + 62))
        pcs.append(Piece("handplate_" + side, L, "gold", "handplate", side + "Hand", rows=mir(rows, sx), closed=False,
                         inside=c - Z * 0.1, double=lined(0.018, rim=True), share="handplate"))
    return pcs


# (y from the ankle, half width, top, lower edge) over the ground
TOE = [(-0.425, 0.262, 0.275, 0.066), (-0.440, 0.275, 0.292, 0.066), (-0.500, 0.262, 0.262, 0.068), (-0.575, 0.226, 0.226, 0.074),
       (-0.650, 0.163, 0.184, 0.082), (-0.698, 0.088, 0.142, 0.090)]
LAME_1 = [(-0.270, 0.262, 0.400, 0.066), (-0.285, 0.278, 0.420, 0.066), (-0.450, 0.268, 0.300, 0.066)]
LAME_2 = [(-0.170, 0.290, 0.482, 0.070), (-0.300, 0.272, 0.415, 0.070)]


def legs(body):
    L = "L6_Buty"
    pcs = []
    g = cialo_b.GROUND
    a = cialo_b.J("LeftAnkle")
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        x = sx * 0.34
        prof = [(-1.76, 0.296, 0.304, 0.025), (-1.735, 0.308, 0.316, 0.025), (-1.60, 0.284, 0.296, 0.022), (-1.42, 0.312, 0.330, 0.020),
                (-1.25, 0.326, 0.342, 0.014), (-1.19, 0.330, 0.344, 0.010), (-1.165, 0.316, 0.330, 0.008)]
        rows = [G.ring(Vector((x, cy, z)), p, q, 2.2, 12) for z, p, q, cy in prof]
        for row in rows:  # a ridge down the shin
            for q in row:
                ang = math.atan2(q.y - 0.02, q.x - x)
                q.y -= 0.030 * math.exp(-((ang + math.pi / 2) / 0.35) ** 2)
        gr = Piece("greave_" + side, L, "gold", "greave", side + "LowerLeg", rows=rows, closed=True, inside=Vector((x, 0.02, -1.4)), share="greave")
        ck = Vector((x, -0.262, -1.00))
        wt = w_fixed({side + "UpperLeg": 0.5, side + "LowerLeg": 0.5})
        rows = G.lathe(ck, -Y, [(0.222, -0.05), (0.226, 0.010), (0.205, 0.026), (0.14, 0.085), (0.06, 0.110)], 12)
        po = Piece("poleyn_" + side, L, "gold", "cop", wt, rows=rows, closed=True, uvmode="norm", caps=(None, ck - Y * 0.122), share="poleyn")
        pcs += [gr, po]
        fr = K.pose_frames(body, (side + "UpperLeg", side + "LowerLeg", side + "Foot"))
        for q in (gr, po):
            K.push_out_body(q.rows, fr, q.weights if callable(q.weights) else w_fixed({q.weights: 1.0}),
                            lambda v, x=x: Vector((v.x - x, v.y, 0)).normalized(), reach=0.08, tol=0.008)
        cx = sx * (a.x + 0.01)
        rows = []
        for y, zb, zs, zt, w in cialo_b.BOOT_SECTIONS:
            sec = cialo_b.boot_section(0.0, a.y + y, g + zb - 0.012, g + zs + 0.01, g + zt + 0.018, w + 0.014)
            row = [Vector((cx + q.x, q.y, q.z)) for q in sec]
            for q in row:
                dx, dy = q.x - sx * a.x, q.y - (a.y + 0.025)
                dd = math.hypot(dx, dy)
                rb = interp(q.z, [g + 0.2, a.z + 0.12, a.z + 0.135, a.z + 0.235], [0.215, 0.25, 0.28, 0.287]) + 0.008
                if q.z > g + 0.17 and dd < rb:
                    k = rb / max(dd, 1e-3)
                    q.x, q.y = sx * a.x + dx * k, a.y + 0.025 + dy * k
            rows.append(row)
        tip = Vector((cx, a.y + cialo_b.BOOT_TIP[0] - 0.018, g + cialo_b.BOOT_TIP[1] + 0.01))
        pcs.append(Piece("boot_" + side, L, "leather", "boot", w_foot(side), rows=rows, closed=True,
                         caps=(Vector((cx, a.y + 0.293, g + 0.13)), tip), inside=Vector((cx, a.y - 0.1, g + 0.15)), share="boot"))
        # gilded lames over the instep, each lying on the one in front of it, and a toe cap bent round the lip
        for k, spec in enumerate((TOE, LAME_1, LAME_2)):
            rows = []
            for y, w, zt, zb in spec:
                row = []
                for i in range(7):
                    t = math.pi * i / 6
                    c, q = math.cos(t), math.sin(t)
                    row.append(Vector((cx + math.copysign(abs(c) ** 0.8, c) * w, a.y + y, g + zb + (zt - zb) * q ** 0.8)))
                rows.append(row)
            pcs.append(Piece(f"sabaton_{side}_{k}", L, "gold", "sabaton", side + "Foot", rows=rows, closed=False,
                             caps=(None, Vector((cx, a.y - 0.722, g + 0.100)) if k == 0 else None), inside=Vector((cx, a.y - 0.40, g + 0.08)),
                             share=f"sabaton_{k}"))
            if v3() and k == 2:  # a flange from its rear edge in to the boot: from behind one saw into it beside the heel
                low = [q.lerp(Vector((cx, q.y, g + 0.10)), 0.36) + Y * 0.004 for q in rows[0]]
                pcs.append(Piece(f"sabaton_{side}_back", L, "gold", "band", side + "Foot", rows=[low, [q.copy() for q in rows[0]]], closed=False,
                                 inside=Vector((cx, a.y - 0.40, g + 0.15)), share="sabaton_back"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L4 tabard and tassets


HEM_PANEL = -1.02


def panel_pt(q, z, out=0.0):
    half = interp(z, [-1.10, -0.60, 0.10, 0.30], [0.440, 0.405, 0.315, 0.300])
    p = low_pt(-90.0, z, 0.078 + 0.062 * ss(0.1, -0.7, z) + out)
    # the panel lies round the front: the ends fall back with the skirt under it
    x = q * half
    back = 0.10 * abs(q) ** 2.2
    return Vector((x, p.y + back, z))


def tabard(body):
    L = "L4_Tabard"
    pcs = []
    C = 11
    rows, F = [], []
    for z in (0.36, 0.46, 0.60, 0.80, 1.02, 1.24, 1.44, 1.60):
        half = interp(z, [0.36, 0.60, 1.10, 1.60], [0.30, 0.31, 0.45, 0.43])
        row, f2 = [], []
        for i in range(C):
            q = 2 * i / (C - 1) - 1
            zz = z - 0.15 * ss(1.2, 1.60, z) * (1 - min(1.0, abs(q) / 0.8) ** 2)
            # find the angle of the chest surface with this x
            lo, hi = -90.0, -90.0 + math.copysign(62.0, q)
            for _ in range(18):
                m = (lo + hi) / 2
                if abs(chest_pt(m, zz).x) < abs(q * half):
                    lo = m
                else:
                    hi = m
            f = math.cos(q * 3.0 * math.pi) * ss(0.95, 0.45, z)  # gathers above the belt
            row.append(chest_pt(lo, zz, 0.020) - Y * (0.004 + 0.016 * max(0.0, f)))
            f2.append(f * 0.9)
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("tabard_chest", L, "linen", "tabard_chest", torso_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0.2, 1.0)),
                     double={"thick": 0.016, "style": "navy_in", "slot": "linen", "density": 0.2, "rim_only": True}))
    C = 13
    r = random.Random(4)
    rows, F = [], []
    zs = (0.0, 0.10, 0.24, 0.42, 0.62, 0.82, 1.0)
    for j, v in enumerate(zs):
        row, f2 = [], []
        for i in range(C):
            q = 2 * i / (C - 1) - 1
            hem = HEM_PANEL + 0.17 * abs(q) ** 1.1 + r.uniform(-0.018, 0.022)  # a point, a little torn
            z = lerp(hem, 0.36, v)
            f = math.cos(q * 2.5 * math.pi + 0.4) * 0.75 + math.sin(q * 4.1 + 1) * 0.25
            k = ss(0.20, -0.55, z)
            row.append(panel_pt(q, z) - Y * (0.034 * f * k))
            f2.append(f * (0.25 + 0.75 * k))
        rows.append(row)
        F.append(f2)
    pcs.append(Piece("tabard_hang", L, "linen", "tabard_hang", low_w(0.62), rows=rows, closed=False, fold=F, inside=Vector((0, 0.3, 0)),
                     double={"thick": 0.020, "style": "navy_in", "slot": "linen", "density": 0.40}))
    for side, s in (("L", 1.0), ("R", -1.0)):  # one long tasset on each hip
        rows = []
        for z, o in ((-0.56, 0.010), (-0.535, 0.022), (-0.34, 0.006), (-0.06, 0.0)):
            t0, t1 = -62.0 + 8 * ss(-0.1, -0.5, z), -14.0 - 2 * ss(-0.1, -0.5, z)
            row = []
            for i in range(8):
                u = i / 7
                t = lerp(t0, t1, u)
                p = low_pt(t, z - (0.07 * math.sin(math.pi * u) if z < -0.5 else 0.0), 0.058 + o + 0.020 * math.sin(math.pi * u))
                row.append(Vector((p.x * s, p.y, p.z)))
            rows.append(row)
        pcs.append(Piece("tasset_" + side, L, "gold", "tasset", gam_w, rows=rows, closed=False, inside=Vector((0, 0, -0.3)),
                         double=lined(0.024, rim=True), share="tasset"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the belt


BZ = 0.335


def belt_pt(t, out=0.0, dz=0.0):
    p = on_gam(t, 0.34, 0.070 + out - 0.034 * math.cos(math.radians(t)) ** 2)
    k = max(0.0, 1 - abs(((t + 90 + 180) % 360) - 180) / 40.0)  # over the panel's gathers in front
    p.y -= 0.050 * ss(0, 1, k)
    p.z = BZ + dz - 0.012 * math.cos(math.radians(t))
    return p


def belt():
    L = "L5_Pas"
    pcs = []
    rows = [[belt_pt(90.0 + 360.0 * i / 26, dr, dz) for i in range(26)] for dr, dz in ((-0.03, -0.088), (0.0, -0.080), (0.0, 0.080), (-0.03, 0.088))]
    pcs.append(Piece("belt", L, "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, BZ))))
    c = belt_pt(-90, 0.022)
    vv, ff = G.rounded_box(c, (0.30, 0.030, 0.235), 0.012, None, 1)
    pcs.append(Piece("buckle", L, "gold", "buckle", torso_w, verts=vv, faces=ff, inside=c))
    pcs.append(star_boss(c - Y * 0.024, -Y, 0.088, "buckle_star", L, torso_w))
    # the tongue
    path = [belt_pt(-104, 0.016), belt_pt(-110, 0.030, -0.03), belt_pt(-112.5, 0.045, -0.16), belt_pt(-113, 0.080, -0.34), belt_pt(-112, 0.105, -0.46)]
    sides = [Z, (Z + X * 0.4).normalized(), X, X, X]
    pcs.append(strip("belt_tongue", L, "leather", "strap", gam_w, path, lambda k: sides[k], lambda u: 0.105 if u < 0.95 else 0.05, 0.014, Vector((0, 0, 0.1))))
    # rings on leather loops
    for k, (t, r) in enumerate(((-58.0, 0.075), (-152.0, 0.075), (-20.0, 0.060))):
        o = outward(t)
        u = Z.cross(o).normalized()
        q = belt_pt(t, 0.034, -0.105)
        wt = w_fixed(gam_w(q))
        a = [belt_pt(t, 0.016, dz) for dz in (0.088, 0.0, -0.105)]
        pcs.append(strip(f"loop_{k}", L, "leather", "strap", wt, a, u, 0.060, 0.012, Vector((0, 0, 0.1)), share="loop"))
        rc = q - Z * r * 0.92 + o * 0.022
        pcs.append(tube([rc + (u * math.cos(2 * math.pi * m / 9) + Z * math.sin(2 * math.pi * m / 9)) * r for m in range(9)],
                        0.016, 4, f"ring_{k}", L, "gold", "ring", wt, closed=True, inside=rc, share="ring"))
    return pcs + horn() + order()


def horn():
    """The signal horn on the left hip: a curved horn with gilded bands, slung on a cord from the first ring."""
    L = "L5_Pas"
    t = -47.0
    o = outward(t)
    u = Z.cross(o).normalized()
    c = belt_pt(t, 0.150, -0.40)
    wt = w_fixed(gam_w(c + Z * 0.10))
    n = 9
    path, rad = [], []
    for k in range(n):  # a third of a circle, bell down and out, the mouthpiece up towards the buckle
        s = k / (n - 1)
        a = math.radians(-20 - 128 * s)
        path.append(c + u * (0.260 * math.cos(a) + 0.02) + Z * (0.270 * math.sin(a) + 0.20) + o * 0.020 * math.sin(math.pi * s))
        rad.append(lerp(0.112, 0.030, s ** 0.75))
    path[0] += u * 0.02 + Z * 0.05
    pcs = [Piece("horn", L, "bone", "horn", wt, rows=G.tube_rows(path, lambda q: rad[min(n - 1, round(q * (n - 1)))], 9, closed_path=False),
                 closed=True, uvmode="norm", caps=(path[0] - (path[0] - path[1]).normalized() * 0.07, path[-1]), inside=path[3])]
    for k, i in enumerate((0, 3, 7)):
        ax = (path[min(i + 1, n - 1)] - path[max(0, i - 1)]).normalized()
        q, r = path[i], rad[i]
        pcs.append(Piece(f"horn_band_{k}", L, "gold", "band", wt, rows=G.lathe(q, ax, [(r + 0.002, -0.034), (r + 0.017, -0.026), (r + 0.015, 0.026), (r - 0.004, 0.034)], 9),
                         closed=True, uvmode="norm", inside=q, share="hornband"))
    top = belt_pt(t, 0.045, -0.10)
    for k, i in enumerate((2, 6)):
        q = path[i] + o * 0.02
        pcs.append(tube([q + (path[i] - c).normalized() * rad[i] * 0.8, (q + top) / 2 + o * 0.02, top + u * (0.03 if k == 0 else -0.03)], 0.013, 4,
                        f"horn_cord_{k}", L, "thread", "cord", wt, share="cordd"))
    return pcs


def order():
    """A rolled order pushed under a strap on the right hip, its ribbon and wax seal hanging."""
    L = "L5_Pas"
    t = -134.0
    o = outward(t)
    u = Z.cross(o).normalized()
    c = belt_pt(t, 0.085, -0.205)
    wt = w_fixed(gam_w(c))
    ax = (u * 0.94 + Z * 0.34).normalized()
    path = [c + ax * d for d in (-0.235, -0.225, 0.0, 0.225, 0.235)]
    rad = [0.046, 0.058, 0.055, 0.058, 0.046]
    pcs = [Piece("order", L, "paper", "order", wt, rows=G.tube_rows(path, lambda q: rad[round(q * 4)], 8, closed_path=False), closed=True,
                 uvmode="norm", caps=(path[0] + ax * 0.02, path[-1] - ax * 0.02), inside=c)]
    ring_ = [c + (Z.cross(ax).normalized() * math.cos(2 * math.pi * k / 8) + ax.cross(Z.cross(ax)).normalized() * math.sin(2 * math.pi * k / 8)) * 0.066 for k in range(8)]
    pcs.append(tube(ring_, 0.016, 4, "order_tie", L, "linen", "ribbon", wt, closed=True, inside=c, share="tie"))
    s = c + o * 0.074 - Z * 0.045
    out = [(0.066 * (1 + 0.10 * math.sin(k * 2.3)) * math.cos(2 * math.pi * k / 11), 0.066 * (1 + 0.10 * math.sin(k * 2.3)) * math.sin(2 * math.pi * k / 11)) for k in range(11)]
    for k, dx in enumerate((-0.030, 0.034)):
        pcs.append(strip(f"order_ribbon_{k}", L, "linen", "ribbon", wt, [s + u * dx * 0.4, s + u * dx - Z * 0.09 + o * 0.004, s + u * dx * 1.6 - Z * (0.17 + 0.03 * k)],
                         u, 0.042, 0.008, c, share="ribbon"))
    vv, ff = G.prism(out, 0.026, s + o * 0.012, G.mat_look(o), dome=0.006)
    pcs.append(Piece("order_seal", L, "bone", "wax", wt, verts=vv, faces=ff, inside=s))
    top = belt_pt(t, 0.018, 0.0)
    pcs.append(strip("order_strap", L, "leather", "strap", wt, [top + Z * 0.085, top - Z * 0.08, c + o * 0.068, c - Z * 0.075 + o * 0.01], u, 0.075, 0.012, Vector((0, 0, 0.1)), share="loop"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L5 the cape


def cape_fold(u, z):
    """-1 .. 1: three and a half deep folds, uneven, leaning a little as they climb."""
    a = math.cos(2 * math.pi * (1.75 * u + 0.10 * (z + 0.6)) + 0.5)
    b = math.cos(2 * math.pi * (2.9 * u - 0.12 * (z + 0.6)) + 2.1)
    return max(-1.0, min(1.0, 0.72 * a + 0.42 * b))


def cape_w(p):
    z, ax = p.z, abs(p.x)
    c1, c2, c3 = ss(1.36, 0.80, z), ss(0.95, 0.20, z), ss(0.35, -0.45, z)
    arm = 0.70 * ss(0.60, 0.94, ax) * ss(1.50, 1.20, z) * ss(-0.30, 0.40, z)
    k = 1 - arm
    w = {"UpperTorso": k * (1 - c1), "Cape1": k * c1 * (1 - c2), "Cape2": k * c1 * c2 * (1 - c3), "Cape3": k * c1 * c2 * c3,
         ("Left" if p.x > 0 else "Right") + "UpperArm": arm}
    return {b: v for b, v in w.items() if v > 1e-4}


CAPE_V = [0.0, 0.045, 0.12, 0.22, 0.33, 0.44, 0.55, 0.65, 0.75, 0.84, 0.92, 1.0]


def cape(body, under_):
    L = "L5_Peleryna"
    C = 25
    r = random.Random(12)
    jit = [r.uniform(-1, 1) for _ in range(C)]
    bvh = K.grid_bvh(under_)
    rows, F = [], []
    for v in CAPE_V:
        row, f2 = [], []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            z = lerp(-0.68 + 0.09 * u * u + 0.022 * jit[i], 1.84 - 0.13 * u * u, v)
            W = smooth_interp(z, [-0.70, 0.0, 0.60, 1.10, 1.45, 1.65, 1.84], [1.00, 0.86, 0.76, 0.72, 0.66, 0.60, 0.44])
            f = cape_fold(u, z)
            low = ss(1.55, -0.10, z)
            y = smooth_interp(z, [-0.7, -0.1, 0.4, 0.9, 1.2, 1.5, 1.7, 1.84], [0.80, 0.715, 0.650, 0.615, 0.605, 0.560, 0.485, 0.405])
            y -= lerp(0.10, 0.20, ss(1.7, 0.6, z)) * abs(u) ** 2.4
            y += (0.030 + 0.085 * low) * f * ss(1.80, 1.35, z) + 0.05 * low
            x = u * W + 0.022 * low * math.sin(2 * math.pi * (1.75 * u) + 0.5)
            h = bvh.ray_cast(Vector((x, 3.0, z)), -Y, 3.0)
            if h[0] is not None and h[0].y > 0:
                y = max(y, h[0].y + 0.045)
            row.append(Vector((x, y, z)))
            f2.append(f * ss(1.75, 1.0, z))
        rows.append(row)
        F.append(f2)
    for row in rows:  # one pass over the pushed points, or the pauldron's edge dents the cloth
        ys = [q.y for q in row]
        for i in range(1, C - 1):
            row[i].y = max(row[i].y, (ys[i - 1] + ys[i + 1]) / 2 - 0.05)
    p = Piece("cape", L, "linen", "cape", cape_w, rows=rows, closed=False, fold=F, inside=Vector((0, 0, 0.6)),
              double={"thick": 0.026, "style": "cape_lining", "slot": "linen", "density": 0.42})
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand",
                              "RightUpperLeg", "RightLowerLeg", "LeftUpperLeg", "LeftLowerLeg"))
    print("  cape: points moved", K.push_out_body(p.rows, fr, cape_w, lambda q: Vector((q.x * 0.4, 1.0, 0)).normalized(), reach=0.4, tol=0.0))
    pcs = [p]
    # the neck turned over into a roll that runs on over the shoulders to two star bosses on the collarbones
    wt = w_fixed({"UpperTorso": 1.0})
    top = [q.copy() for q in rows[-1]]
    path = [Vector((-0.395, -0.440, 1.600)), Vector((-0.555, -0.330, 1.690)), Vector((-0.600, -0.050, 1.790)), Vector((-0.560, 0.200, 1.815))]
    path += [top[i] + Vector((0, 0.010, 0.0)) for i in (1, 5, 9, 12, 15, 19, 23)]
    path += [Vector((-q.x, q.y, q.z)) for q in reversed(path[:4])]
    m = len(path)
    pcs.append(Piece("cape_roll", L, "linen", "cape_roll", wt, rows=G.tube_rows(path, lambda q: 0.046 + 0.022 * math.sin(math.pi * q) + 0.006 * math.sin(q * 31), 7, closed_path=False),
                     closed=True, uvmode="norm", caps=(path[0], path[-1]), inside=path[m // 2]))
    for s, q in ((-1, path[0]), (1, path[-1])):
        d = Vector((s * 0.35, -0.85, 0.35)).normalized()
        pcs.append(star_boss(q + d * 0.045, d, 0.115, f"clasp_{'R' if s < 0 else 'L'}", L, wt))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# L7 the banner


POLE0, POLE1 = Vector((-0.640, 0.700, 1.300)), Vector((-1.010, 0.790, 4.020))
BAR_Z = 3.80
BAN_C = -1.15  # the cloth's middle
BAN_HALF = 0.67


def pole_at(z):
    return POLE0.lerp(POLE1, (z - POLE0.z) / (POLE1.z - POLE0.z))


def banner_chain():
    if is_b():
        q = pole_at(3.1)
        return [("Banner", q, q + Vector((-1.2, 0.2, 0)))]
    q = pole_at(BAR_Z)
    return [("Banner", Vector((BAN_C, q.y + 0.07, BAR_Z)), Vector((BAN_C, q.y + 0.10, BAR_Z - 1.6)))]


def banner_w(p):
    if is_b():
        k = ss(-0.95, -1.6, p.x)
        return {"UpperTorso": 1 - k, "Banner": k} if 0 < k < 1 else {("Banner" if k >= 1 else "UpperTorso"): 1.0}
    if v3():  # one rigid piece on one bone: it swings from the bar
        return {"Banner": 1.0}
    k = ss(BAR_Z - 0.05, BAR_Z - 1.05, p.z)
    return {b: v for b, v in {"UpperTorso": 1 - k, "Banner": k}.items() if v > 1e-4}


def torn(n, seed, small=0.07, rips=((0.27, 0.32), (0.71, 0.25), (0.90, 0.14))):
    """Lift of every hem column: a ragged run with three deeper rips (a neighbour shares part of each)."""
    r = random.Random(seed)
    lift = [r.uniform(0.0, small) for _ in range(n)]
    for u, d in rips:
        i = round(u * (n - 1))
        lift[i] += d
        lift[min(n - 1, i + 1)] += d * r.uniform(0.35, 0.6)
    return lift


def banner_cloth():
    L = "L7_Choragiew"
    r = random.Random(8)
    if is_b():
        rows, F = [], []
        C = 15
        for j in range(9):
            v = j / 8
            row, f2 = [], []
            for i in range(C):
                u = i / (C - 1)
                z0 = lerp(2.42, 3.72, v)
                e = 1.0 - 0.38 * (1 - abs(2 * v - 1)) ** 1.0 * ss(0.4, 1.0, u)  # a swallow tail
                q = pole_at(z0)
                f = math.sin(2 * math.pi * 1.3 * u - 0.5 + v)
                x = q.x - 0.03 - 1.45 * u * e
                row.append(Vector((x + (0.03 * r.uniform(-1, 1) if i == C - 1 else 0), q.y + 0.10 * f * u ** 0.7 + 0.20 * u,
                                   z0 + (0.5 - v) * 0.18 * u - 0.16 * u * u)))
                f2.append(f * u ** 0.6)
            rows.append(row)
            F.append(f2)
        return Piece("banner", L, "linen", "banner", banner_w, rows=rows, closed=False, fold=F, inside=Vector((-1.5, -1, 3)),
                     double={"thick": 0.018, "style": "banner_in", "slot": "linen", "density": 0.8})
    C = 19
    lift = torn(C, 23)
    y0 = pole_at(BAR_Z).y + 0.062
    rows, F = [], []
    vs = (0.0, 0.10, 0.19, 0.28, 0.38, 0.49, 0.61, 0.73, 0.85, 0.94, 1.0)
    for j, v in enumerate(vs):
        row, f2 = [], []
        for i in range(C):
            u = 2 * i / (C - 1) - 1
            z = lerp(2.12, BAR_Z + 0.035, v)
            if j < 3:  # the rows above stay level, so the star keeps its shape
                z = lerp(2.12 + 0.03 * abs(u) + lift[i], lerp(2.12, BAR_Z + 0.035, vs[3]), v / vs[3])
            f = math.cos(2 * math.pi * 1.35 * u + 0.6 + 0.5 * v) * 0.8 + math.sin(5.1 * u + 1.2) * 0.2
            k = ss(1.0, 0.25, v)
            sag = 0.018 * math.cos(u * math.pi * 3) * ss(0.7, 1.0, v)  # it hangs from its loops
            row.append(Vector((BAN_C + u * BAN_HALF * (1 - 0.035 * k) + 0.03 * k * f, y0 + 0.020 + (0.075 * f + 0.05) * k, z - sag)))
            f2.append(f * (0.2 + 0.8 * k))
        rows.append(row)
        F.append(f2)
    return Piece("banner", L, "linen", "banner", banner_w, rows=rows, closed=False, fold=F, inside=Vector((BAN_C, 0, 3)),
                 double={"thick": 0.020, "style": "banner_in", "slot": "linen", "density": 0.72})


def banner():
    L = "L7_Choragiew"
    wt = w_fixed({"UpperTorso": 1.0})
    pcs = [banner_cloth()]
    path = [POLE0.lerp(POLE1, k / 2) for k in range(3)]
    pcs.append(tube(path, 0.036, 6, "pole", L, "wood", "pole", wt, inside=path[1]))
    d = (POLE1 - POLE0).normalized()
    # a leaf-shaped spearhead on a gilded socket
    pcs.append(Piece("spear_socket", L, "gold", "band", wt, rows=G.lathe(POLE1 - d * 0.10, d, [(0.040, 0.0), (0.052, 0.015), (0.045, 0.10), (0.060, 0.125), (0.030, 0.15)], 7),
                     closed=True, uvmode="norm", inside=POLE1 - d * 0.03))
    b = POLE1 + d * 0.04
    vs = [b, b + d * 0.10 + X * 0.075, b + d * 0.10 - X * 0.075, b + d * 0.10 + Y * 0.028, b + d * 0.10 - Y * 0.028, b + d * 0.32]
    pcs.append(Piece("spear", L, "gold", "spear", wt, verts=vs, faces=[(0, 1, 3), (0, 3, 2), (0, 2, 4), (0, 4, 1), (5, 3, 1), (5, 2, 3), (5, 4, 2), (5, 1, 4)], inside=b + d * 0.12))
    for k, z in enumerate((2.12, 2.96)):  # gilded rings on the pole
        q = pole_at(z)
        pcs.append(Piece(f"pole_ring_{k}", L, "gold", "band", wt, rows=G.lathe(q, d, [(0.036, -0.030), (0.052, -0.020), (0.052, 0.020), (0.036, 0.030)], 7),
                         closed=True, uvmode="norm", inside=q, share="polering"))
    # the leather bucket on the back, its strap over the shoulder and under the cape's roll
    q = POLE0
    pcs.append(Piece("bucket", L, "leather", "bucket", wt, rows=G.lathe(q - d * 0.06, d, [(0.040, 0.0), (0.066, 0.02), (0.072, 0.30), (0.078, 0.36), (0.060, 0.365)], 8),
                     closed=True, caps=(q - d * 0.075, None), inside=q + d * 0.1))
    if is_b():
        for k, z in enumerate((2.50, 3.64)):
            q = pole_at(z)
            pcs.append(Piece(f"flag_ring_{k}", L, "gold", "band", wt, rows=G.lathe(q, d, [(0.036, -0.030), (0.056, -0.020), (0.056, 0.020), (0.036, 0.030)], 7),
                             closed=True, uvmode="norm", inside=q, share="polering"))
        return pcs
    q = pole_at(BAR_Z)
    y = q.y + 0.062
    ends = [Vector((BAN_C - BAN_HALF - 0.09, y, BAR_Z)), Vector((BAN_C + BAN_HALF + 0.09, y, BAR_Z))]
    pcs.append(tube([ends[0], (ends[0] + ends[1]) / 2, ends[1]], 0.030, 6, "crossbar", L, "wood", "pole", wt, inside=(ends[0] + ends[1]) / 2))
    for k, e in enumerate(ends):
        s = -1 if k == 0 else 1
        pcs.append(Piece(f"bar_knob_{k}", L, "gold", "band", wt, rows=G.lathe(e, X * s, [(0.030, -0.02), (0.048, -0.005), (0.054, 0.035), (0.036, 0.062)], 7),
                         closed=True, uvmode="norm", caps=(None, e + X * s * 0.074), inside=e, share="knob"))
        # a cord from the knob, two tassels at uneven heights; it swings with the cloth
        ln = 0.52 if k == 0 else 0.38
        p0, p1 = e - X * s * 0.035 + Y * 0.02, e - X * s * 0.030 + Y * 0.075 - Z * ln
        pcs.append(tube([p0 + Z * 0.03, p0.lerp(p1, 0.5) + X * s * 0.02, p1], 0.014, 4, f"ban_cord_{k}", L, "thread", "cord", banner_w, share="cordd"))
        w_ = banner_w(p1)
        pcs.append(tassel(p1, -Z, 0.24, 0.056, f"ban_tassel_{k}", L, w_fixed(w_), share="tassel_big"))
    # the lashing where the bar crosses the pole
    rows = G.lathe(q + Y * 0.030, X, [(0.055, -0.055), (0.074, -0.045), (0.074, 0.045), (0.055, 0.055)], 7)
    pcs.append(Piece("lashing", L, "leather", "lash", wt, rows=rows, closed=True, uvmode="norm", inside=q))
    # and the loops that hold the cloth: leather tabs over the bar
    for k in range(4):
        x = BAN_C + BAN_HALF * (-0.86 + 1.72 * k / 3)
        a = [Vector((x, y - 0.045, BAR_Z - 0.10)), Vector((x, y - 0.040, BAR_Z + 0.02)), Vector((x, y, BAR_Z + 0.052)), Vector((x, y + 0.045, BAR_Z + 0.02)),
             Vector((x, y + 0.052, BAR_Z - 0.12))]
        pcs.append(strip(f"tab_{k}", L, "leather", "strap", banner_w if v3() else wt, a, X, 0.085, 0.010, Vector((x, y, BAR_Z)), share="tab"))
    return pcs


def bucket_strap(under_):
    """The strap that carries the bucket: over the right shoulder beside the collar, down to the back plate."""
    bvh = K.grid_bvh(under_)
    wt = w_fixed({"UpperTorso": 1.0})
    c = Vector((0, 0, 1.45))
    path = []
    for a in (40, 62, 84, 106, 128, 150):  # degrees over the shoulder, from the back to the front
        d = Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a))))
        o = Vector((-0.50, 0, 1.40))
        h = bvh.ray_cast(o + d * 1.5, -d, 1.5)
        path.append((h[0] if h[0] is not None else o + d * 0.42) + d * 0.022)
    path.insert(0, Vector((-0.600, 0.705, 1.40)))
    del c
    return [strip("bucket_strap", "L7_Choragiew", "leather", "strap", wt, path, X, 0.100, 0.014, Vector((-0.5, 0, 1.3)))]


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles():
    cap = lay_highlight_cap(0.90)
    faded = "#3E4A78" if v3() else "#4F5E92"
    st = {}

    def au(seed, layers=(), **kw):
        return dict(dict(kind="gold", col=GOLD, seed=seed, layers=list(layers)), **kw)
    st["breast"] = au(3, [lay_grooves((-0.80, -0.62, 0.62, 0.80), 0.08, 0.86), lay_vine("low", 0.085, 0.024, 0.18, 3), lay_studs("edges", 0.075, 0.19, 0.018, 4)], density=1.05)
    st["back"] = au(5, [lay_grooves((-0.6, -0.3, 0.0, 0.3, 0.6), 0.1, 0.9)], density=0.55)
    st["fauld"] = au(7, [lay_vine("low", 0.085, 0.020, 0.16, 7)], rim=0.024, density=0.95)
    st["gorget"] = au(9, [lay_vine("low", 0.075, 0.018, 0.15, 9)], rim=0.022)
    st["pauldron_lip"] = au(11, [lay_vine("low", 0.120, 0.030, 0.20, 11), lay_studs("low", 0.060, 0.17, 0.018, 12)], rims="low", rim=0.036, density=1.15)
    st["pauldron_cap"] = au(13, [lay_flute_shade(8, 0.29 if v3() else 0.42), lay_vine("low", 0.085, 0.022, 0.17, 13)], rims="low", rim=0.036, density=1.15, scratches=30)
    st["lame"] = au(15, [lay_studs("edges", 0.05, 0.10, 0.016, 15)], rims="low", rim=0.026)
    st["vambrace"] = au(17, [lay_grooves((-0.5, -0.12, 0.12, 0.5), 0.2, 0.86), lay_vine("both", 0.075, 0.018, 0.15, 17)], rim=0.026)
    st["cop"] = au(19, [lay_grooves([k / 6 for k in range(-5, 7)], 0.10, 0.95, 0.012, 0.22)], rim=0.020)
    st["handplate"] = au(21, [lay_studs("low", 0.05, 0.075, 0.014, 21)], rim=0.018)
    st["greave"] = au(23, [lay_grooves((-0.62, -0.38, 0.38, 0.62), 0.12, 0.9), lay_vine("both", 0.080, 0.020, 0.16, 23)], rim=0.026)

    st["sabaton"] = au(25, [lay_studs("low", 0.055, 0.12, 0.016, 25)], rims="low", rim=0.030)
    st["boot"] = dict(kind="leather", col="#3E2A1F", layers=[lay_scuffs(0.24, 26), lay_grime("#2A2018", 0.5, 0.2, 26)])
    st["tasset"] = au(27, [lay_grooves((-0.45, 0.0, 0.45), 0.22, 0.9), lay_vine("low", 0.090, 0.022, 0.16, 27), lay_studs("top", 0.045, 0.12, 0.018, 28)], rim=0.028)
    st["band"] = au(29, rim=0.012, scratches=8, density=1.1)
    st["ring"] = au(31, rim=0.0, scratches=10)
    st["buckle"] = au(33, rim=0.0, scratches=12, density=1.2, layers=[
        cells(lambda d, x, y, r: d.rectangle((x - r * .98, y - r * .70, x + r * .98, y + r * .70), outline=(40, 27, 10), width=max(2, int(r * .10))))])
    st["boss"] = au(35, rim=0.0, scratches=8, density=1.5, col="#BE9648")
    st["spear"] = au(37, rim=0.0, scratches=20, density=1.3, col="#B08A40")
    st["gold_in"] = dict(kind="gold", col="#4E3B1C", rim=0.0, scratches=4, rub=0.2, density=0.3)
    ml = dict(kind="mail", col="#8A9097")
    st["mail"] = dict(ml, density=0.75, layers=[lay_grime("#3A3028", 0.35, 0.3, 41)])
    st["mail_sleeve"] = dict(ml, layers=[lay_grime("#3A3028", 0.35, 0.2, 42)])
    st["mail_skirt"] = dict(ml, fold_amount=0.34, layers=[lay_grime("#3A3028", 0.45, 0.22, 43)])
    st["mail_in"] = dict(col="#23252B", weave=0.04, mottle=0.1, fold_amount=0.0, edge_light=0.0)
    navy = dict(col=NAVY, weave=0.07, weave_period=0.030, diag=True, slub=0.02, mottle=0.10, relief=0.5, ridge=0.75)
    st["hose"] = dict(navy, col="#262B47", density=0.8, layers=[lay_quilt(8, 0.17), lay_ash_dust(0.14, 45, 0.0, "#4C5270"), lay_grime("#2A2420", 0.45, 0.35, 46)])
    st["hose_seat"] = dict(navy, col="#262B47", density=0.4)
    cloth = [lay_linen_folds(0.26, 0.04), lay_threads(47, 0.10)]
    st["tabard_chest"] = dict(navy, fold_amount=0.34, density=1.35, layers=cloth + [
        lay_creases(7, 0.35, 48, 0.16), lay_fade(49, 0.34, faded), lay_grime("#1A1A22", 0.30, 0.14, 50),
        lay_braid(0.030, 0.034, bottom=False, top=False), lay_chevron(0.0, -0.225, 0.330, 0.175, 0.092), lay_star(0.0, -0.700, 0.205), cap])
    st["tabard_hang"] = dict(navy, fold_amount=0.34, density=1.25, layers=cloth + [
        lay_creases(7, 0.35, 51, 0.14), lay_fade(52, 0.38, faded), lay_braid(0.028, 0.034, bottom=False),
        lay_star(0.0, 0.86, 0.180), lay_chevron(0.0, 0.52, 0.28, 0.13, 0.060), lay_chevron(0.0, 0.40, 0.28, 0.13, 0.034),
        lay_mends([(-0.18, 0.72, 0.13, 70)]), lay_grime("#3A3028", 0.55, 0.26, 53), lay_frayed(0.10, 54, 0.4), cap])
    st["navy_in"] = dict(col="#1C223C", weave=0.05, mottle=0.1, fold_amount=0.3, edge_light=0.0)
    ban = cloth + [lay_creases(8, 0.35, 55, 0.12), lay_fade(56, 0.40, "#414C7C" if v3() else "#5563A0")]
    if is_b():
        ban_ = ban + [lay_braid(0.036, 0.045), lay_star(-0.10, 0.62, 0.40), lay_mends([(0.40, 0.90, 0.2, 40)]), cap]
    else:
        ban_ = ban + [lay_hem_band(0.0, NAVY), lay_braid(0.040, 0.052, bottom=False, top=True), lay_star(0.0, 0.98, 0.455),
                      lay_mends([(0.36, 1.42, 0.20, 62), (-0.40, 0.44, 0.15, -50)]), lay_grime("#2A2622", 0.35, 0.30, 57),
                      lay_frayed(0.20, 58, 0.55, "#6C6F8A"), cap]
    st["banner"] = dict(navy, fold_amount=0.40, density=1.25, layers=ban_)
    st["banner_in"] = dict(navy, col="#212A50", fold_amount=0.40, layers=[lay_threads(59, 0.10)] + ([lay_star(0.0, 0.98, 0.40, THREAD, "#7E5E28")] if not is_b() else
                                                                        [lay_star(-0.10, 0.62, 0.36, THREAD, "#7E5E28")]) + [lay_frayed(0.2, 60, 0.5, "#6C6F8A")])
    st["cape"] = dict(col=OCHRE, weave=0.08, weave_period=0.030, diag=True, slub=0.03, mottle=0.12, relief=0.5, ridge=0.7, fold_amount=0.36, density=1.05, layers=[
        lay_diaper(0.23, 0.42), lay_linen_folds(0.28, 0.04), lay_creases(9, 0.4, 61, 0.12), lay_fade(62, 0.40, "#80623C" if v3() else "#B28C54"), lay_threads(63, 0.13),
        lay_hem_band(0.290 if v3() else 0.200, NAVY, 13), lay_braid(0.030, 0.036, bottom=False), lay_mends([(0.42, 0.72, 0.16, 35), (-0.30, 1.15, 0.12, -60)]),
        lay_grime("#33261A", 0.60, 0.30, 64), cap])
    st["cape_lining"] = dict(col="#3C2A17", weave=0.05, slub=0.03, mottle=0.10, fold_amount=0.4, edge_light=0.0, layers=[lay_threads(65, 0.12)])

    def roll(cv):
        s = np.sin((cv.U * 2 + cv.sv / 0.40) * 2 * math.pi + noise(cv, 0.2, 5) * 1.6)
        cv.mul(1 + 0.24 * np.where(s > 0, s * 0.6, s * 1.2))
        cv.hgt = cv.hgt + 0.5 * s
    st["cape_roll"] = dict(col=OCHRE, weave=0.05, diag=True, mottle=0.08, density=1.6, layers=[roll, lay_fade(66, 0.3, "#80623C" if v3() else "#B28C54")])
    lea = dict(kind="leather", col=LEATHER)
    st["belt"] = dict(lea, density=1.1, layers=[lay_scuffs(0.22, 67), lay_stitches(LINEN_D, 0.028), lay_creases(12, 0.3, 68, 0.12),
                                                lay_studs("low", 0.080, 0.16, 0.022, 69)])
    st["strap"] = dict(lea, density=0.9, layers=[lay_scuffs(0.18, 70), lay_stitches(LINEN_D, 0.020)])
    st["bucket"] = dict(lea, col=LEATHER_D, layers=[lay_scuffs(0.24, 71), lay_stitches(LINEN_D, 0.030)])
    st["glove"] = dict(kind="leather", col=LEATHER, density=0.95, layers=[lay_scuffs(0.24, 72), lay_creases(8, 0.5, 73, 0.18), lay_stitches(LINEN_D, 0.035)])

    def lash(cv):
        a = cv.U * 0 + cv.sv / 0.022
        cv.mul(0.72 + 0.45 * np.abs(np.sin(a * math.pi)))
        cv.hgt = cv.hgt + np.abs(np.sin(a * math.pi))
    st["lash"] = dict(lea, col=LEATHER_L, layers=[lash])
    st["pole"] = dict(col="#5A4230", weave=0.0, mottle=0.16, layers=[U.lay_lines_v(0.022, "#33241A", 0.004), lay_ash_dust(0.2, 74, 0.0, "#8A6A4C")])
    st["cord"] = dict(col=THREAD, weave=0.0, slub=0.0, mottle=0.06, layers=[U.lay_cord_twist(0.05, THREAD_D)])
    st["knot"] = dict(col=THREAD, weave=0.0, mottle=0.10, density=1.2, layers=[cells(
        lambda d, x, y, r: [d.arc((x - r * q, y - r * q, x + r * q, y + r * q), 30 * k, 30 * k + 200, fill=P.rgb8(P.hexf(THREAD_D)), width=max(1, int(r * .10)))
                            for k, q in enumerate((0.9, 0.62, 0.34))])])

    def threads(cv):
        g = np.sin(cv.U * 2 * math.pi * 16 + 2 * noise(cv, 0.05, 75))
        cv.mul((0.86 + 0.22 * g) * (0.86 + 0.24 * (1 - cv.V)))
        band = (cv.V > 0.24) & (cv.V < 0.34)
        mix(cv, band * 0.85, NAVY, False)
        cv.hgt = cv.hgt + 0.4 * g
    st["tassel"] = dict(col=THREAD, weave=0.0, mottle=0.08, density=1.1, layers=[threads])
    st["horn"] = dict(col="#8A6540", weave=0.0, mottle=0.0, edge_light=0.0, density=1.1, layers=[lay_horn()])
    st["order"] = dict(col="#CDB98C", weave=0.0, slub=0.04, mottle=0.10, density=1.1, layers=[U.lay_lines_v(0.045, "#9A8458", 0.005), lay_grime("#6C5636", 0.4, 0.05, 76, 0.3)])
    st["ribbon"] = dict(col="#7C2A24", weave=0.04, mottle=0.08, layers=[lay_edge("#4C1814", 0.007, 0.8)])
    st["wax"] = dict(col="#8E3226", weave=0.0, mottle=0.10, density=1.8, layers=[cells(
        lambda d, x, y, r: star_shape(d, x, y, r * 0.62, (176, 78, 60), (104, 32, 24), (72, 20, 16), r * 0.03))])
    return st


# ---------------------------------------------------------------------------------------------------------------
# outfit


_build_piece = G.build_piece


def build_piece_tri(p, size, slot_index):
    """Quads of double-sided pieces split along the same diagonal outside and inside."""
    v, f, uv, sl = _build_piece(p, size, slot_index)
    if p.kind != "grid" or not (p.double):
        return v, f, uv, sl
    nv = len(p.rows) * len(p.rows[0])
    f2, uv2, sl2 = [], [], []
    for q, u, s in zip(f, uv, sl):
        if len(q) == 4:
            k = min(range(4), key=lambda i: (q[i] % nv, q[i]))
            for t in ((k, (k + 1) % 4, (k + 2) % 4), (k, (k + 2) % 4, (k + 3) % 4)):
                f2.append(tuple(q[i] for i in t))
                uv2.append([u[i] for i in t])
                sl2.append(s)
        else:
            f2.append(q)
            uv2.append(u)
            sl2.append(s)
    return v, f2, uv2, sl2


G.build_piece = build_piece_tri


def shell_weights(p):
    """The lining takes the weights of the outer point it hangs on."""
    from mathutils.kdtree import KDTree
    pts = [q.copy() for row in p.rows for q in row]
    kd = KDTree(len(pts))
    for i, q in enumerate(pts):
        kd.insert(q, i)
    kd.balance()
    wt = [p.weights(q) for q in pts]
    return lambda q: wt[kd.find(q)[1]]


def surf_weights(cloth):
    """The skinning of a grid piece at the spot nearest to q (blended over its triangle), for things that lie on it:
    with their own weight function they sank between its points."""
    C = len(cloth.rows[0])
    vs = [q.copy() for row in cloth.rows for q in row]
    tris = []
    for j in range(len(cloth.rows) - 1):
        for i in range(C - 1):
            a, b, c, d = j * C + i, j * C + i + 1, (j + 1) * C + i + 1, (j + 1) * C + i
            tris += [(a, b, c), (a, c, d)]
    bvh = BVHTree.FromPolygons(vs, tris)
    vw = [cloth.weights(q) for q in vs]

    def f(q):
        h, _, t, _ = bvh.find_nearest(q)
        a, b, c = tris[t]
        u, v, n = vs[b] - vs[a], vs[c] - vs[a], h - vs[a]
        uu, uv, vv, nu, nv = u.dot(u), u.dot(v), v.dot(v), n.dot(u), n.dot(v)
        den = uu * vv - uv * uv or 1e-9
        kb, kc = (vv * nu - uv * nv) / den, (uu * nv - uv * nu) / den
        w = {}
        for k, x in ((a, 1 - kb - kc), (b, kb), (c, kc)):
            for bone, y in vw[k].items():
                w[bone] = w.get(bone, 0.0) + max(0.0, x) * y
        return w
    f.bvh = bvh
    return f


def outfit(body):
    K.CFG["glow"], K.CFG["neon"] = [], []
    cu = cuirass(body)
    tb = tabard(body)
    pd = pauldron(1.0, 1.10 if is_b() else 1.0) + pauldron(-1.0, small=is_b())
    un = under(body)
    be = belt()
    sleeves_ = [p for p in un if p.name.startswith("mail_sleeve")]
    cp = cape(body, [p for p in cu if p.name in ("back", "gorget_0", "gorget_1", "fauld_0", "fauld_1")] + [p for p in un if p.name == "mail_skirt"]
              + [p for p in pd if p.name.endswith(("cap", "lip"))] + sleeves_ + [p for p in be if p.name == "belt"])
    pcs = un + cu + pd + shoulder_cords([cu[0], tb[0]]) + arms(body) + tb + be + cp + legs(body) + banner()
    pcs += bucket_strap([p for p in cu if p.name in ("breast", "back", "gorget_0")] + [cp[0], cp[1]])
    for p in pcs:
        p.measure()
        if p.double and callable(p.weights):
            p.weights = shell_weights(p)
    return pcs


def set_pose(body, name):
    """The kit's poses with the cape's three bones, plus the banner's bone (it trails behind in the run)."""
    ZK.set_pose(body, name)
    from mathutils import Matrix
    b = body.arm.data.bones.get("Banner")
    if b is not None:
        axis = (0, 0, 1) if is_b() else (1, 0, 0)
        ax = (b.matrix_local.to_3x3().inverted() @ Vector(axis)).normalized()
        body.arm.pose.bones["Banner"].matrix_basis = Matrix.Rotation(math.radians(BANNER_SWING.get(name, 0.0)), 4, ax)
        bpy.context.view_layer.update()


def add_bones(body):
    ZK.add_cape_bones(body, banner_chain())
    ZK.add_cape_bones(body, CAPE_CHAIN)
    ZK.CAPE_SWING.clear()
    ZK.CAPE_SWING.update(CAPE_SWING)


TITLES = {
    "v1a": "Pan Choragwi v1a 'Gonfalon' - choragiew na poprzeczce za prawym barkiem, dwa zlobkowane naramienniki",
    "v1b": "Pan Choragwi v1b 'Proporzec' - flaga z boku drzewca, jeden duzy naramiennik",
    "v2": "Pan Choragwi v2 - choragiew rodu, stare zloto, tabard z szewronem i gwiazda",
    "v3": "Pan Choragwi v3 - jak v2, ciemniejszy granat i peleryna, choragiew dalej od glowy",
}

LAYER_NAMES = {
    "L1_Spod": "kolczuga (rekawy, korpus, fartuch), granatowe pikowane nogawice",
    "L2_Napiersnik": "zlocony napiersnik i naplecznik, obojczyk, dwie folgi",
    "L3_Naramienniki": "dwa zlobkowane naramienniki z gwiazda, folgi, sznury z chwostami",
    "L3_Rece": "nalokietniki, karwasze, skorzane rekawice ze zlocona plytka",
    "L4_Tabard": "tabard z szewronem i gwiazda, zwisajacy pas z przodu, nabiodrki",
    "L5_Pas": "pas z klamra i kolkami, rog sygnalowy, zwiniety rozkaz z pieczecia",
    "L5_Peleryna": "zlotobrazowa peleryna do pol uda z granatowym rabkiem, walek przy szyi, dwie zapinki",
    "L6_Buty": "nakolanniki, nagolenniki, trzewiki plytowe",
    "L7_Choragiew": "drzewce w skorzanym gniezdzie, poprzeczka, choragiew ze zlota gwiazda, dwa chwosty"}


# ---------------------------------------------------------------------------------------------------------------
# build


_render_to = ZK.render_to


def make_render_to(fast):
    def f(path):
        sc = bpy.context.scene
        sc.render.threads_mode = "FIXED"
        sc.render.threads = 1
        if fast:
            sc.cycles.samples = 10
        return _render_to(path)
    return f


def scaled_copies(body, objs, sx, sy):
    """The game's body sliders: everything but the head widened in place (evaluated copies)."""
    dg = bpy.context.evaluated_depsgraph_get()
    tmp = []
    for ob in list(body.parts.values()) + objs:
        if ob.name == body.parts["Head"].name:
            continue
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        mw = ob.matrix_world.copy()
        for v in me.vertices:
            q = mw @ v.co
            v.co = Vector((q.x * sx, q.y * sy, q.z))
        c = lclib.link(bpy.data.objects.new("scaled_" + ob.name, me))
        ob.hide_render = True
        tmp.append((c, ob))
    return tmp


def sliders_render(body, objs, out, name):
    cam = K.setup_scene((340, 500), 24)
    shots = []
    for lab, sx, sy in (("1,0 x 1,0", 1, 1), ("szer. 1,1 / gleb. 1,2", 1.1, 1.2)):
        tmp = scaled_copies(body, objs, sx, sy)
        for v in ("three", "side", "back"):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), lab))
        for c, ob in tmp:
            ob.hide_render = False
            lclib.remove([c])
    sheet = Image.new("RGB", (340 * 6, 500))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 340, 0))
    sheet.save(os.path.join(out, name))


def flat_mat(name, col, metal=0.0, rough=0.7):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = [(int(col[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] + [1]
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


def hair_weapon_render(body, objs, out, name):
    """Long hair and a weapon on the back (over the left shoulder: the banner has the right one), plain solids: the hair to the shoulder blades, the weapon with the sizes of
    Data/WeaponLooks (sword1h, axe). The weapon lies flat on whatever sticks out most under it."""
    hair = flat_mat("hair", "#4A2F1E", 0.0, 0.6)
    rows = []
    for z, a, b, cy, half in ((0.98, 0.42, 0.10, 0.70, 180.0), (1.30, 0.56, 0.13, 0.69, 180.0), (1.62, 0.62, 0.17, 0.62, 180.0),
                              (1.86, 0.66, 0.24, 0.52, 180.0), (2.10, 0.70, 0.40, 0.33, 180.0), (2.50, 0.71, 0.52, 0.20, 180.0),
                              (2.90, 0.71, 0.60, 0.10, 180.0), (3.10, 0.67, 0.62, 0.04, 180.0), (3.24, 0.52, 0.50, 0.02, 180.0)):
        rows.append(G.ring(Vector((0, cy, z)), a, b, 2.6, 24))
    n = len(rows[0])
    vs = [q for row in rows for q in row] + [Vector((0, 0.72, 0.93)), Vector((0, 0.02, 3.28))]
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n)]
    fs += [((i + 1) % n, i, len(vs) - 2) for i in range(n)] + [((len(rows) - 1) * n + i, (len(rows) - 1) * n + (i + 1) % n, len(vs) - 1) for i in range(n)]
    me = bpy.data.meshes.new("hair")
    me.from_pydata(vs, [], fs)
    me.materials.append(hair)
    for q in me.polygons:
        q.use_smooth = True
    h_ob = lclib.link(bpy.data.objects.new("hair", me))
    steel, grip, wood = flat_mat("w_steel", "#C9CED6", 0.7, 0.35), flat_mat("w_grip", "#4A3324"), flat_mat("w_wood", "#5A4632")
    # (size, position) in WeaponLooks' frame: x across the flat, y towards the edge, -z towards the tip
    looks = {"miecz": ([((0.12, 0.32, 2.6), (0, 0, -1.75), steel), ((0.22, 0.9, 0.16), (0, 0, -0.42), steel),
                        ((0.18, 0.18, 0.7), (0, 0, 0), grip), ((0.24, 0.24, 0.24), (0, 0, 0.42), steel)],
                       Vector((-0.62, 0, -0.78)).normalized(), Vector((0.62, 0, 1.98))),
             "topor": ([((0.1, 0.9, 0.75), (0, 0.4, -1.75), steel), ((0.12, 0.12, 0.85), (0, 0.85, -1.75), steel),
                        ((0.18, 0.18, 2.4), (0, 0, -0.8), wood)],
                       Vector((0.50, 0, 0.87)).normalized(), Vector((-0.30, 0, 0.62)))}
    cam = K.setup_scene((420, 560), 24)
    shots, info = [], {}
    for wname, (parts, ax, at) in looks.items():
        side = Vector((ax.z, 0, -ax.x)) * (1 if wname == "miecz" else -1)
        for pose in ("rest", "run"):
            K.set_pose(body, pose)
            dg = bpy.context.evaluated_depsgraph_get()
            top = 0.0
            for size, pos, _ in parts:
                for a in (-0.5, -0.25, 0, 0.25, 0.5):
                    for b in (-0.5, 0, 0.5):
                        q = at + ax * (-pos[2] + a * size[2]) + side * (pos[1] + b * size[1])
                        hit = bpy.context.scene.ray_cast(dg, Vector((q.x, 6, q.z)), -Y, distance=6.0)
                        if hit[0]:
                            top = max(top, hit[1].y + size[0] / 2)
            info[f"{wname}:{pose}"] = round(top, 3)
        K.set_pose(body, "rest")
        y = info[wname + ":rest"] + 0.02
        tmp = []
        for size, pos, mat in parts:
            c = at + ax * -pos[2] + side * pos[1] + Y * y
            vv = [c + ax * (sz * size[2] / 2) + side * (sy * size[1] / 2) + Y * (sx * size[0] / 2)
                  for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
            m = bpy.data.meshes.new(wname)
            m.from_pydata(vv, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
            m.materials.append(mat)
            tmp.append(lclib.link(bpy.data.objects.new(wname, m)))
        for v, lab in (("back", "tyl"), ("side", "bok")):
            shots.append(K.label(K.shoot(cam, v, os.path.join(out, "_t.png")), f"{lab}: dlugie wlosy + {wname}"))
        lclib.remove(tmp)
    lclib.remove([h_ob])
    sheet = Image.new("RGB", (420 * len(shots), 560))
    for i, im in enumerate(shots):
        sheet.paste(im, (i * 420, 0))
    sheet.save(os.path.join(out, name))
    print("weapon depth behind the body (y):", info)


def strip_lights():
    for ob in list(bpy.data.objects):
        if ob.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(ob, do_unlink=True)


_setup_scene, _shoot = K.setup_scene, K.shoot


def setup_scene(res, samples=28):
    """The kit's scene, a wider frame: the banner stands a stud over the head."""
    cam = _setup_scene(res, samples)
    cam.data.ortho_scale = 7.5
    return cam


def shoot(cam, view, tmp, centre=Vector((0, 0, 1.02))):
    return _shoot(cam, view, tmp, centre)


K.setup_scene, K.shoot = setup_scene, shoot


def quick_looks(body, out, variant, looks):
    """rest:back, run:side... (ortho); close:<yaw>:<z>:<dist>[:<x>[:<pose>]] (perspective); player."""
    for n, lk in enumerate(looks):
        strip_lights()
        cam = K.setup_scene((620, 900), 16)
        p = lk.split(":")
        dst = f"{variant}_look_{n}.png"
        if p[0] == "player":
            K.player_render(body, out, dst, 160.0)
        elif p[0] == "close":
            K.set_pose(body, p[5] if len(p) > 5 else "rest")
            K.closeup_render(out, dst, float(p[1]), Vector((float(p[4]) if len(p) > 4 else 0.0, 0, float(p[2]))), float(p[3]))
        else:
            K.set_pose(body, p[0])
            K.shoot(cam, p[1], os.path.join(out, "_t.png")).save(os.path.join(out, dst))
    K.set_pose(body, "rest")


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT
    VARIANT = variant
    if v3():
        polish()
    G.ROW_UNIFORM = True
    lclib.clear()
    os.makedirs(out, exist_ok=True)
    body = cialo_b.build(templates)
    add_bones(body)
    K.set_pose = set_pose
    K.render_to = make_render_to(fast)
    pcs = outfit(body)
    K.CFG.update({"bg": "#3A3226", "shadow_prefixes": ("boss", "clasp", "ring_", "order_seal", "buckle_star", "cord_knot"),
                  "shadow_rims": (), "receivers": ("L1_Spod", "L2_Napiersnik", "L4_Tabard", "L5_Peleryna"),
                  "title_roblox": f"Pan Choragwi {variant} - tylko mapy Roblox (kolor, normal, MR): bez emisji, bez sheen"})
    sty = styles()
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.4
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    twins = {p.share: p for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:
        if p.share in twins and p.double and p.rect_in is None:
            p.rect_in = twins[p.share].rect_in
    print(f"[{variant}] pieces {len(pcs)}  density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    atlas_img = K.to_image("pc_albedo", albedo)
    ao_img = bpy.data.images.new("pc_ao", ATLAS, ATLAS, alpha=False, float_buffer=False)
    ao_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    npath = os.path.join(out, f"{variant}_normal.png")
    Image.fromarray((np.clip(K.normal_map(height), 0, 1) * 255).astype(np.uint8), "RGB").save(npath)
    nrm_img = bpy.data.images.load(npath)
    nrm_img.colorspace_settings.name = "Non-Color"
    mr_img = bpy.data.images.new("pc_mrtmp", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new("pc_em", 8, 8, alpha=False)
    em_img.pixels.foreach_set([0.0, 0.0, 0.0, 1.0] * 64)
    mats = K.make_layer_materials(sorted(layers), atlas_img, mr_img, em_img, ao_img, nrm_img)
    for ln, m in mats.items():
        m.name = "PanChoragwi_" + ln
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is atlas_img:
                n["role"] = "albedo"
    objs, tris = [], {}
    for lname in sorted(layers):
        ob, t = G.make_object(lname, layers[lname], ATLAS, K.SLOTS, [mats[lname]], body.arm)
        objs.append(ob)
        tris[lname] = t
    print(f"[{variant}] triangles {tris}  total {sum(tris.values())}")
    big = sorted(((sum(len(f) - 2 for f in G.build_piece(p, ATLAS, {s: k for k, s in enumerate(K.SLOTS)})[1]), p.name)
                  for p in pcs), reverse=True)[:16]
    print("   biggest", big)
    mr, _ = K.property_maps(pcs, objs)
    mrpath = os.path.join(out, f"{variant}_mr.png")
    Image.fromarray((mr * 255).astype(np.uint8), "RGB").save(mrpath)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is mr_img:
                n.image = bpy.data.images.load(mrpath)
                n.image.colorspace_settings.name = "Non-Color"
    clip = K.check_clipping(body, objs) if check else {}
    K.bake_ao(objs, ao_img, 12 if fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    aoa = np.where(ao < 0.999, ao, 1.0)
    shade = 0.45 + 0.55 * np.clip(aoa, 0, 1) ** 0.9
    for p in pcs:
        for rect, slot in ((p.rect, p.slot), (p.rect_in, (p.double or {}).get("slot"))):
            if rect is not None and slot == "linen":
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.66 + 0.34 * np.clip(K.blur(aoa, 2.0)[sl], 0, 1) ** 0.8
    shade = shade * (1 - K.contact_shadows(pcs, objs, density))
    apath = os.path.join(out, f"{variant}_atlas.png")
    Image.fromarray((np.clip(albedo * shade[..., None], 0, 1) * 255).astype(np.uint8), "RGB").save(apath)
    mask = dye_mask(pcs, np.clip(albedo * shade[..., None], 0, 1))
    Image.fromarray((mask * 255).astype(np.uint8), "RGB").save(os.path.join(out, f"{variant}_maska.png"))
    final = bpy.data.images.load(apath)
    for m in mats.values():
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image is ao_img:
                m.node_tree.nodes.remove(n)
            elif n.type == "TEX_IMAGE" and n.get("role") == "albedo":
                n.image = final
    glb = os.path.join(out, f"{variant}_pan_choragwi.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        if name != "Head":  # the repo is public: no Roblox template mesh
            ob.select_set(True)
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in if p.double else None) if r_ is not None}
    result = {"tris": tris, "total": sum(tris.values()), "density": density, "pieces": [p.name for p in pcs],
              "atlas_use": round(sum(r_[2] * r_[3] for r_ in rects) / float(ATLAS * ATLAS), 3),
              "widths": K.silhouette_widths(objs),
              "clip": {pose: sum(v for k, v in clip.items() if k[0] == pose) for pose in ("rest", "walk", "run")},
              "clip_pieces": {f"{k[0]}:{k[1]}>{k[2]}": v for k, v in sorted(clip.items(), key=lambda kv: -kv[1])}}
    if os.environ.get("PC_BLEND"):
        bpy.ops.wm.save_as_mainfile(filepath=os.environ["PC_BLEND"])
    if not render:
        return result
    if os.environ.get("PC_LOOK"):
        quick_looks(body, out, variant, os.environ["PC_LOOK"].split(","))
        return result
    only = os.environ.get("PC_ONLY", "sheet,close,player,front,sliders,hair,roblox").split(",")
    K.setup_scene((340, 500), 28)
    strip_lights()
    if "sheet" in only:
        K.sheet_render(body, out, f"{variant}_widoki.png", TITLES.get(variant, f"Pan Choragwi {variant}"))
    else:
        K.setup_scene((340, 500), 28)
    K.set_pose(body, "rest")
    if "close" in only:
        shots = []
        for nm, yaw, tgt in (("_a.png", -26.0, Vector((0, -0.1, 1.12))), ("_b.png", 158.0, Vector((0, 0.2, 1.02)))):
            K.closeup_render(out, nm, yaw, tgt, 7.6)
            shots.append(Image.open(os.path.join(out, nm)).convert("RGB"))
            os.remove(os.path.join(out, nm))
        sheet = Image.new("RGB", (1800, 1000))
        for i, im in enumerate(shots):
            sheet.paste(im, (900 * i, 0))
        sheet.save(os.path.join(out, f"{variant}_zblizenie.png"))
    if "player" in only:
        K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0, "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    if "front" in only:
        K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if "sliders" in only:
        strip_lights()
        sliders_render(body, objs, out, f"{variant}_suwaki.png")
    if "hair" in only:
        strip_lights()
        hair_weapon_render(body, objs, out, f"{variant}_wlosy_bron.png")
    if "roblox" in only:
        strip_lights()
        K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return result


def dye_mask(pcs, final):
    """R = navy cloth (tabard, banner, hose), G = the gold-brown cape; gold thread, dirt and leather stay out (by hue)."""
    img = np.zeros((ATLAS, ATLAS, 3), np.float32)
    ch = final / np.maximum(final.sum(-1, keepdims=True), 1e-3)

    def near(cs):
        out = []
        for c in cs:
            c = P.hexf(c)
            out.append(np.abs(ch - c / c.sum()).sum(-1))
        return np.min(out, axis=0)
    dn, dt = near((NAVY, NAVY_L)), near((THREAD, THREAD_L, "#A37B34"))
    for p in pcs:
        for rect, sty in ((p.rect, p.style), (p.rect_in, (p.double or {}).get("style"))):
            if rect is None or sty is None:
                continue
            navy = sty in ("tabard_chest", "tabard_hang", "banner", "banner_in", "navy_in", "hose", "hose_seat")
            if not navy and sty not in ("cape", "cape_roll", "cape_lining"):
                continue
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            if navy:
                img[sl][..., 0] = np.clip((dt[sl] - dn[sl]) * 9 + 0.5, 0, 1)
            else:
                nv = np.clip((dt[sl] - dn[sl]) * 9, 0, 1)
                img[sl][..., 0] = nv
                img[sl][..., 1] = 1 - nv
    return img


def measurements(variant, r):
    return {
        "rzecz": "postac.pan_choragwi", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 12000, "cel": "9000-11000", "warstwa": 4000},
        "w_limicie": r["total"] <= 12000 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES,
        "materialy": {"stare zloto na stali": GOLD, "granatowe sukno": NAVY, "zlotobrazowa welna": OCHRE, "kolczuga": "#8A9097",
                      "skora": LEATHER, "zlota nic": THREAD, "rog i pergamin": "#8A6540"},
        "akcesoria": ["choragiew na drzewcu", "rog sygnalowy", "zwiniety rozkaz z pieczecia", "sznury z chwostami (bark i poprzeczka)",
                      "3 kolka przy pasie", "klamra z gwiazda", "2 zapinki-gwiazdy", "gwiazdy na naramiennikach"],
        "neon_poza_warstwami": [], "pointlight": "brak", "kosci": [b[0] for b in CAPE_CHAIN] + ["Banner"],
        "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024, "wykorzystanie_atlasu": r["atlas_use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"],
        "przebicia": {"metoda": "wierzcholki stroju w ciele (3 promienie, glebiej niz 0.012), rest / walk / run", **r["clip"], "elementy": r["clip_pieces"]}}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--variant", default="v3")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--fast", action="store_true")
    a = ap.parse_args()
    for v in a.variant.split(","):
        r = build_variant(v, a.templates.rstrip("/") + "/", a.out, not a.no_render, a.fast, not a.no_check)
        print(v, r["total"], r["clip"], r["widths"])
        with open(os.path.join(a.out, f"{v}_pomiary.json"), "w", encoding="utf-8") as fh:
            json.dump(measurements(v, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
