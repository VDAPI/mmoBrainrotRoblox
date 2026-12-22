"""Outfit "Szlachcic" (postac.szlachcic): a nobleman's court dress for every class, on body B v3 (cialo_b.py).

Brief (Producent, R06): the signature is the doublet with big paned puff sleeves (velvet strips over a bulging silk
lining in a contrasting colour, well past the shoulders, read from behind at 35 studs) and a livery chain with a
medallion; details: a lace fan collar, rings, a belt with a buckle. Not a half cape (Rycerz Zmierzchu), not a disc
behind the head (Kaplan Switu): the collar is two pleated lace wings with a dip behind the neck, van Dyck points and
round needle-lace rosettes (v3: painted openings, no cut holes).
No class marks, nothing on the back where the weapon lies.

Layers (each a layered accessory, one 1024 atlas; nothing rigid lies on a layer):
  L1_Spodnia   hose, tight forearm sleeves, lace wrist ruffles
  L2_Dublet    the doublet (V braids, brocade, buttons) and what hangs from the waist: v1a a short peplum over paned
               trunk hose, v1b and later a flared knee coat skirt with silk gores
  L3_Bufy      the paned puffs: the silk balloon, the velvet panes, the bands
  L4_Kolnierz  the lace wings and the neck band
  L5_Pas       belt, buckle, tongue, purse, gloves
  L6_Ozdoby    the livery chain round the shoulders with the medallion, the back pendant, rings
  L7_Buty      v1a low shoes with buckles, v1b and later bucket-top boots

Versions: v1a emerald + champagne silk, one melon puff, trunk hose; v1b black + scarlet silk, two-tier puffs, coat
skirt; v2 emerald on v1b's build; v3 (default): see WPISY.md.

CLI: /tmp/bpyenv/bin/python -I tools/postac/stroje/szlachcic.py --templates DIR --out DIR [--variant v1a|v1b|v2|v3]
     [--no-render] [--fast]     env SZ_LOOK=back,front,player,close (quick shots only)
The kit (geometry, painter, weights, renders) is Uczen Akademii's, imported, not copied.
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

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import cialo_b  # noqa: E402
import lclib  # noqa: E402
import uczen_akademii as U  # noqa: E402
import uczen_akademii_geo as G  # noqa: E402
import uczen_akademii_kit as K  # noqa: E402
import uczen_akademii_paint as P  # noqa: E402
from uczen_akademii_geo import Piece, Z, ss, interp, lerp  # noqa: E402
from uczen_akademii_kit import w_arm, w_leg, w_foot, w_fixed  # noqa: E402

ATLAS = K.ATLAS
VARIANT = "v3"

# main velvet (the dyed colour), its dark and light, the silk of the slashes, the silk's shadow
PALS = {
    # v3: the emerald 15% less saturated (v2: #1F5A45, #123A2D, #3C7F62)
    "szmaragd": ("#285A48", "#183A2F", "#467F67", "#DDBE82", "#A98449"),
    "czern": ("#312B2C", "#1D191A", "#5A4F4D", "#B23A2C", "#7A241D"),
    "granat": ("#243A62", "#16233F", "#43608F", "#E2D6BC", "#AE9E7E"),
    "sliwka": ("#56386C", "#352145", "#7B5A92", "#E0C27A", "#A6853F"),
}
DYE = "szmaragd"
LACE, LACE_D = "#E9E0CA", "#B7A888"
GOLD, GOLD_L, GOLD_D = "#C0924A", "#DDB568", "#7E5C2C"
LEATHER, LEATHER_L, LEATHER_D = "#4A3022", "#6B4931", "#2C1C14"
GEM = "#A2442F"
GEM_RING = "#2F8F68"
CHEST, CHEST_L, CHEST_D = "#7C5A2B", "#9A743A", "#463216"  # the doublet's braid: darker, so the chain stands out


def coat():
    return VARIANT != "v1a"


def pal():
    return dict(zip(("M", "MD", "ML", "S", "SD"), PALS[DYE]))


# --- the lining side of a holed shell: a piece with `flip` faces the other way than orient() decides
_build_piece = G.build_piece


def build_piece(p, size, slot_index):
    v, f, uv, sl = _build_piece(p, size, slot_index)
    if getattr(p, "flip", False):
        f = [tuple(reversed(q)) for q in f]
        uv = [list(reversed(q)) for q in uv]
    if p.kind == "grid" and p.double:  # the lining takes its outer point's weights, or it comes through when the leg moves
        n = len(p.rows) * len(p.rows[0])
        own = p.weights if callable(p.weights) else w_fixed({p.weights: 1.0})
        at = {id(v[len(v) - n + k]): v[k] for k in range(n)}
        p.weights = lambda q: own(at.get(id(q), q))
    if p.kind == "grid" and (p.double or p.holes):
        # both shells split along the same diagonal: a twisted quad cut the other way lets the lining through
        n = len(p.rows) * len(p.rows[0])
        base = len(v) - n if p.double else 0
        nf, nuv, ns = [], [], []
        for q, t, s_ in zip(f, uv, sl):
            key = [k - base if base and k >= base else k for k in q]
            if len(q) != 4:
                nf, nuv, ns = nf + [q], nuv + [t], ns + [s_]
                continue
            k = key.index(min(key))
            for a, b, c in ((k, k + 1, k + 2), (k, k + 2, k + 3)):
                nf.append((q[a % 4], q[b % 4], q[c % 4]))
                nuv.append([t[a % 4], t[b % 4], t[c % 4]])
                ns.append(s_)
        f, uv, sl = nf, nuv, ns
    return v, f, uv, sl


G.build_piece = build_piece
_grid_uv = G.grid_uv


def grid_uv(p, j, i, size, rect):
    if p.uvmode == "table":
        return G._uv(rect, float(p.u_col[i]), float(p.v_row[j]), size)
    return _grid_uv(p, j, i, size, rect)


G.grid_uv = grid_uv


def table_uv(p, j):
    """UVs as a table: one u per grid column (spaced as on row j), one v per grid row. For shells whose rows differ a
    lot in length: G's trapezoid shears everything away from the middle column there."""
    C = len(p.rows[0]) + (1 if p.closed else 0)
    cum = np.array(p.row_cum[j][:C])
    p.uvmode, p.u_col, p.v_row = "table", cum / cum[-1], np.array(p.row_v)
    p.squeeze = (p.row_v, [max(p.row_len) / r_ for r_ in p.row_len])
    return p


# ---------------------------------------------------------------------------------------------------------------
# painter layers


def lay_damask(period=0.34, amount=0.30, col=None, gold=0.0, cols=None, yper=None, y0=0.0):
    """Tone-on-tone brocade: an ogee lattice with a pomegranate in every cell (gold: that share in gold thread).
    cols: that many cells round a closed ring at every height, so the pattern meets itself at the back seam."""
    def f(cv):
        c = P.hexf(col or pal()["ML"])
        x = cv.su / np.maximum(cv.half, 1e-3) * cols / 2 if cols else cv.su / period
        y = (cv.sv - y0) / (yper or period * 1.55)
        a = np.cos(2 * math.pi * x) + np.cos(2 * math.pi * y) + 0.16 * np.sin(4 * math.pi * y) * np.sin(
            2 * math.pi * x)
        line = np.clip(1 - np.abs(a) / 0.17, 0, 1)
        fx = x - np.round(x)
        fy = (y - np.round(y)) * 1.55
        r, t = np.hypot(fx, fy), np.arctan2(fy, fx)
        petal = 0.25 * (0.72 + 0.28 * np.cos(6 * t))
        bud = np.clip((petal - r) / 0.03, 0, 1) - np.clip((petal * 0.62 - r) / 0.03, 0, 1) * 0.7
        k = np.clip(np.maximum(line * 0.8, bud), 0, 1)
        wear = 0.75 + 0.25 * P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.15), cv.rng)
        cv.img = cv.img * (1 - (k * wear * amount)[..., None]) + c * (k * wear * amount)[..., None]
        if gold:
            g = (np.clip((0.07 - r) / 0.02, 0, 1) * gold)[..., None]
            cv.img = cv.img * (1 - g) + P.hexf(GOLD_L) * g
        cv.hgt = np.maximum(cv.hgt, k * 0.25)
    return f


def braid(d, pts, w, col=GOLD, dark=GOLD_D, light=GOLD_L):
    """A gold braid along a pixel polyline: a dark bed, the gold, a twisted highlight."""
    d.line(pts, fill=P.rgb8(P.hexf(dark)), width=max(3, int(w * 1.5)), joint="curve")
    d.line(pts, fill=P.rgb8(P.hexf(col)), width=max(2, int(w)), joint="curve")
    acc = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(ln / max(2.0, w * 0.9)))
        ux, uy = (x1 - x0) / max(ln, 1e-6), (y1 - y0) / max(ln, 1e-6)
        for k in range(n):
            q = (k + 0.5) / n
            x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            e = w * 0.38
            d.line((x - (uy + ux) * e, y + (ux - uy) * e, x + (uy + ux) * e, y - (ux - uy) * e),
                   fill=P.rgb8(P.hexf(light)), width=max(1, int(w * 0.28)))
        acc += ln


def lay_braids(lines, width=0.035, knobs=False, wide=None, **kw):
    """Braids given as polylines of (fraction of the half width at that height, fraction of the height)."""
    def f(cv):
        def draw(d):
            for ln in lines:
                pts = []
                for (a0, b0), (a1, b1) in zip(ln, ln[1:]):
                    for q in np.linspace(0, 1, 16):
                        sv = cv.H * lerp(b0, b1, q)
                        pts.append(cv.px(lerp(a0, a1, q) * cv.half_at(sv), sv))
                if wide:
                    svs = [cv.H * (1 - y / cv.h) for _, y in pts]
                    # sheared rows: the width across a steep line grows with the row's stretch
                    for m in range(0, len(pts) - 1, 4):
                        braid(d, pts[m:m + 5], width * cv.ppu * wide(cv, svs[m]), **kw)
                else:
                    braid(d, pts, width * cv.ppu, **kw)
                if knobs:  # a button closes the braid's upper end
                    (x, y), e = pts[-1], width * cv.ppu
                    d.ellipse((x - e * 1.25, y - e * 1.25, x + e * 1.25, y + e * 1.25), fill=P.rgb8(P.hexf(GOLD_D)))
                    d.ellipse((x - e, y - e, x + e, y + e), fill=P.rgb8(P.hexf(GOLD_L)))
                    d.ellipse((x - e * .5, y - e * .6, x + e * .1, y), fill=P.rgb8(P.hexf("#F4DFA6")))
        cv.overlay(draw, relief=0.7)
    return f


def lay_edge_braid(width=0.028, inset=0.03, col=GOLD, light=GOLD_L):
    """Braid along both long edges of a strip (a pane): U edges."""
    def f(cv):
        def draw(d):
            for s in (-1, 1):
                pts = []
                for q in np.linspace(0, 1, 24):
                    sv = cv.H * q
                    pts.append(cv.px(s * max(0.02, cv.half_at(sv) - inset), sv))
                braid(d, pts, width * cv.ppu, col=col, light=light)
        cv.overlay(draw, relief=0.7)
    return f


def lay_silk(period=0.13, amount=0.20):
    """Gathered silk: tight vertical pulls, light on the ridges, the shadow colour in the valleys."""
    def f(cv):
        w = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.3), cv.rng)
        s = np.sin(2 * math.pi * cv.su / period + w * 2.2) * 0.7 + np.sin(2 * math.pi * cv.su / period * 0.43) * 0.3
        k = np.clip(-s, 0, 1)[..., None] * amount * 1.6
        cv.img = cv.img * (1 - k) + P.hexf(pal()["SD"]) * k
        cv.mul(1 + amount * 0.5 * np.clip(s, 0, 1))
        cv.hgt = cv.hgt + 0.25 * s
    return f


def lay_ends_dark(amount=0.35, reach=0.12):
    """Both ends of a puff darken into the band."""
    def f(cv):
        k = np.exp(-cv.sv / reach) + np.exp(-(cv.H - cv.sv) / reach)
        cv.mul(1 - amount * np.clip(k, 0, 1))
    return f


def lay_oval_grid(cols, yper, y0, lines, w=0.022, h=0.080, clear=0.045):
    """Gold-rimmed silk slashes on lay_damask's lattice (every other cell, same `cols` and `yper`): one even grid; a
    slash that a braid of `lines` would cut in half is left out."""
    def f(cv):
        way = [(lerp(a0, a1, q) * cv.half_at(cv.H * lerp(b0, b1, q)), cv.H * lerp(b0, b1, q))
               for ln in lines for (a0, b0), (a1, b1) in zip(ln, ln[1:]) for q in np.linspace(0, 1, 40)]

        def draw(d):
            for j in range(int((cv.H * 0.90 - y0) / yper)):
                sv = y0 + (j + 0.5) * yper
                half = cv.half_at(sv)
                for i in range(cols):
                    su = -half + (i + 0.5) * 2 * half / cols
                    if min(math.hypot((su - a) * 1.3, sv - b) for a, b in way) < clear or abs(su) < 0.13:
                        continue
                    x, y = cv.px(su, sv)
                    for k, c in ((1.75, P.hexf(pal()["MD"]) * 0.7), (1.40, P.hexf(GOLD)), (0.90, P.hexf(pal()["S"]))):
                        a, b = w * cv.ppu * k * dub_wide(cv, sv), h / 2 * cv.ppu * (0.45 + 0.55 * k)
                        d.polygon([(x + math.cos(t) * a * abs(math.cos(t)) ** 0.2, y + math.sin(t) * b)
                                   for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)], fill=P.rgb8(c))
        cv.overlay(draw, relief=0.5)
    return f


def lay_slashes(rows, n, w=0.022, h=0.075, tilt=0.35):
    """Small pinked slashes: a leaf-shaped cut showing the silk, a gold-stitched rim; rows = height fractions."""
    def f(cv):
        def leaf(x, y, a, b, t):
            pts = []
            for k in range(14):
                q = 2 * math.pi * k / 14
                u, v = math.cos(q) * a * abs(math.sin(q / 1.0)) ** 0.0, math.sin(q) * b
                u *= math.sqrt(max(0.0, 1 - (v / b) ** 2)) ** 0.6
                pts.append((x + u + v * t, y + v))
            return pts

        def draw(d):
            for j, fr in enumerate(rows):
                sv = cv.H * fr
                half = cv.half_at(sv)
                for i in range(n):
                    su = -half + (i + (0.75 if j % 2 else 0.25)) * 2 * half / n
                    x, y = cv.px(su, sv)
                    a, b = w * cv.ppu, h * cv.ppu / 2
                    t = tilt * (1 if (i + j) % 2 else -1) * 0.5
                    d.polygon(leaf(x, y, a * 1.6, b * 1.25, t), fill=P.rgb8(P.hexf(pal()["MD"]) * 0.75))
                    d.polygon(leaf(x, y, a, b, t), fill=P.rgb8(P.hexf(pal()["S"])))
        cv.overlay(draw, relief=-0.4)
    return f


def lay_gore_silk(fracs, width=0.17, top=0.86):
    """The coat skirt's silk gores: wedges widening from the hip to the hem, gathered, a gold braid on both sides."""
    def f(cv):
        s_, sd = P.hexf(pal()["S"]), P.hexf(pal()["SD"])
        for fr in fracs:
            q = np.clip(1.0 - cv.sv / (cv.H * top), 0, 1)
            w = width * q ** 0.9
            d = (cv.su - fr * cv.half) / np.maximum(w, 1e-3)
            m = (np.abs(d) < 1) & (q > 0.01)
            sh = np.clip(np.cos(d * math.pi * 2.5) * 0.5 + 0.5, 0, 1)[..., None]
            grain = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
            c = (sd * (1 - sh) + s_ * sh) * (0.8 + 0.2 * grain) * (1 - 0.35 * np.abs(d) ** 4)[..., None]
            cv.img = np.where(m[..., None], c, cv.img)

        def draw(dr):
            for fr in fracs:
                for s in (-1, 1):
                    pts = []
                    for sv in np.linspace(0, cv.H * top, 30):
                        w = width * (1 - sv / (cv.H * top)) ** 0.9
                        pts.append(cv.px(fr * cv.half_at(sv) + s * w, sv))
                    braid(dr, pts, 0.024 * cv.ppu)
        cv.overlay(draw, relief=0.7)
    return f


def lay_buttons(n=7, lo=0.06, hi=0.93, su0=0.0, r_=0.030):
    def f(cv):
        def draw(d):
            for k in range(n):
                sv = cv.H * lerp(lo, hi, k / max(1, n - 1))
                x, y = cv.px(su0, sv)
                r = r_ * cv.ppu
                w = 0.10 * cv.ppu
                braid(d, [(x - w, y - w * 0.2), (x, y), (x + w, y - w * 0.2)], 0.016 * cv.ppu)
                d.ellipse((x - r * 1.25, y - r * 1.25, x + r * 1.25, y + r * 1.25), fill=P.rgb8(P.hexf(GOLD_D) * .6))
                d.ellipse((x - r, y - r, x + r, y + r), fill=P.rgb8(P.hexf(GOLD)))
                d.ellipse((x - r * .55, y - r * .65, x + r * .05, y - r * .1), fill=P.rgb8(P.hexf("#F4DFA6")))
        cv.overlay(draw, relief=0.8)
    return f


def lay_lace(n, dark=None, band_=0.34, points=True):
    """Needle lace over n scallops: a fine net, pleat shading, a flower in every scallop with openings (the dark
    cloth seen through), arcs and picots along the edge (sv = H is the outer edge)."""
    def f(cv):
        dk = P.hexf(LACE) * 0.30 + P.hexf(dark or pal()["MD"]) * 0.70  # the cloth seen through thin thread
        frac = (cv.su + cv.half) / np.maximum(2 * cv.half, 1e-3)
        ph = frac * n
        u = ph - np.floor(ph) - 0.5
        cv.mul(1 - 0.17 * (np.abs(u) * 2) ** 2.0)  # the pleat's valley between the scallops
        s = cv.sv / cv.H
        # the net: small diamonds, thinned towards the neck where the lace is gathered
        cell = 0.045
        g = np.abs(np.sin(math.pi * (cv.su + cv.sv) / cell)) * np.abs(np.sin(math.pi * (cv.su - cv.sv) / cell))
        net = np.clip((g - 0.30) / 0.3, 0, 1) * np.clip((s - 0.18) / 0.2, 0, 1) * (s < 1 - band_)
        k = (net * 0.24)[..., None]
        cv.img = cv.img * (1 - k) + dk * k
        thread = P.rgb8(np.clip(P.hexf(LACE) * 1.04, 0, 1))
        hole = P.rgb8(dk)

        def at(k_, a, b):
            sv = cv.H * b
            half = cv.half_at(sv)
            return cv.px(-half + 2 * half * (k_ + 0.5 + a) / n, sv)

        def draw(d):
            lw = max(2, int(0.014 * cv.ppu))
            for q in range(n):
                wd = 2 * cv.half_at(cv.H * 0.8) / n * cv.ppu
                x, y = at(q, 0, 1 - band_ * 0.52)
                R = wd * 0.27
                # eight petal openings round a rosette
                for m in range(8):
                    t = 2 * math.pi * (m + 0.5) / 8
                    ct, st_ = math.cos(t), math.sin(t)
                    d.polygon([(x + ct * R * a_ - st_ * R * b_, y + st_ * R * a_ + ct * R * b_) for a_, b_ in (
                        (0.62, 0.0), (0.90, 0.13), (1.12, 0.12), (1.34, 0.0), (1.12, -0.12), (0.90, -0.13))],
                        fill=hole)
                d.ellipse((x - R * .45, y - R * .45, x + R * .45, y + R * .45), fill=thread, outline=hole, width=1)
                # side openings between the scallops
                for sd in (-1, 1):
                    for b, e_ in ((1 - band_ * 0.95, 0.055), (1 - band_ * 0.22, 0.045)):
                        px_, py_ = at(q, sd * 0.40, b)
                        e = wd * e_
                        d.polygon([(px_, py_ - e * 1.5), (px_ + e, py_), (px_, py_ + e * 1.5), (px_ - e, py_)],
                                  fill=hole)
                # the arcs that bound the scallop, thick thread
                for rr, w_ in ((1.52, lw + 1), (1.85, lw)):
                    d.ellipse((x - R * rr, y - R * rr, x + R * rr, y + R * rr), outline=thread, width=w_)
            for b, w_ in ((1 - band_ * 1.12, lw + 1), (0.30, lw), (0.12, lw)):
                _, y = cv.px(0, cv.H * b)
                d.line((0, y, cv.w, y), fill=thread, width=w_)
            m = n * 7
            for k_ in range(m):  # picots: small holes just inside the edge
                sv = cv.H * 0.965
                half = cv.half_at(sv)
                x, y = cv.px(-half + 2 * half * (k_ + 0.5) / m, sv)
                e = 0.008 * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=hole)
        cv.overlay(draw, relief=0.45)
        cv.mul(1 - 0.30 * np.exp(-s / 0.10))
    return f


LACE_MAP = {}  # the collar's points and their UV table, set by lace_collar(): the painter measures on the cloth itself


def lay_lace_collar():
    """The collar's needle lace. Every texel knows its place in space (LACE_MAP), so a rosette is a circle on the cloth
    itself, whatever the slant or the length of the wing there."""
    def f(cv):
        m = LACE_MAP
        pos, uc, vr = m["pos"], m["u"], m["v"]
        n = LACE_N
        dk = P.hexf(LACE) * 0.30 + P.hexf(pal()["MD"]) * 0.70
        fi = np.interp(cv.U[0], uc, np.arange(len(uc)))
        fj = np.interp(cv.V[:, 0], vr, np.arange(len(vr)))
        i0, j0 = np.clip(fi.astype(int), 0, len(uc) - 2), np.clip(fj.astype(int), 0, len(vr) - 2)
        a, b = (fi - i0)[None, :, None], (fj - j0)[:, None, None]
        q = (pos[j0][:, i0] * (1 - a) + pos[j0][:, i0 + 1] * a) * (1 - b) + (
            pos[j0 + 1][:, i0] * (1 - a) + pos[j0 + 1][:, i0 + 1] * a) * b
        s = cv.V
        ph = fi[None, :] / LACE_SUB
        u = ph - np.floor(ph) - 0.5
        aa = 1.2 / cv.ppu

        def step(x):
            return np.clip(x / aa + 0.5, 0, 1)
        thread, hole = np.zeros_like(s), np.zeros_like(s)
        near = np.zeros_like(s)
        for k in range(n):
            col = pos[:, k * LACE_SUB + LACE_SUB // 2]
            seg = np.linalg.norm(np.diff(col, axis=0), axis=1)
            cum = np.concatenate([[0], np.cumsum(seg)])
            left, right = pos[:, k * LACE_SUB], pos[:, (k + 1) * LACE_SUB]
            ax, sp = col[5] - col[3], right[4] - left[4]
            ax = ax / np.linalg.norm(ax)
            wd = float(np.linalg.norm(sp - ax * sp.dot(ax)))  # across the scallop, not along its slanted edge
            R = min(0.415 * wd, 0.29 * cum[-1])
            at = cum[-1] - 1.42 * R
            c = np.array([np.interp(at, cum, col[:, x]) for x in range(3)])
            e1 = np.array([np.interp(at + R, cum, col[:, x]) for x in range(3)]) - np.array(
                [np.interp(at - R, cum, col[:, x]) for x in range(3)])
            e1 /= np.linalg.norm(e1)
            jj = int(np.clip(np.searchsorted(cum, at), 1, len(cum) - 1))
            e2 = right[jj] - left[jj]
            e2 = e2 - e1 * e2.dot(e1)
            e2 /= np.linalg.norm(e2)
            d = q - c
            y, x = d @ e1, d @ e2
            r = np.sqrt((d ** 2).sum(-1)) / R
            mine = (np.abs(ph - k - 0.5) < 0.9)
            t = np.arctan2(y, x)
            # eight petal openings
            pt = np.abs(((t / (2 * math.pi) * 8) % 1.0) - 0.5) * 2 * math.pi / 8  # angle from the petal's axis
            wide = 0.150 * np.sqrt(np.clip(1 - ((r - 0.60) / 0.235) ** 2, 0, 1))
            hole = np.maximum(hole, step((wide - r * np.abs(np.sin(pt))) * R) * (np.abs(r - 0.60) < 0.235) * mine)
            hole = np.maximum(hole, step((0.13 - r) * R) * mine)  # the eye
            for r0, w in ((1.0, 0.085), (0.28, 0.05)):
                thread = np.maximum(thread, step((w - np.abs(r - r0)) * R) * mine)
            near = np.maximum(near, step((1.06 - r) * R) * mine)
            # picots: a row of small holes outside the ring, only towards the scallop's edge
            pp = np.abs(((t / (2 * math.pi) * 18) % 1.0) - 0.5) * 2 * math.pi / 18
            pic = step((0.055 - np.hypot(r - 1.20, 1.2 * np.sin(pp))) * R)
            hole = np.maximum(hole, pic * mine * (y > -0.2 * R) * (np.abs(ph - k - 0.5) < 0.47))
        # the net under the rosettes: diamonds that narrow towards the neck, five columns to a scallop
        g = np.abs(np.sin(math.pi * (ph * 5 + s * 9))) * np.abs(np.sin(math.pi * (ph * 5 - s * 9)))
        net = np.clip((g - 0.38) / 0.22, 0, 1) * np.clip((s - 0.20) / 0.12, 0, 1) * (s < 0.86) * (1 - near)
        cv.mul(1 - 0.16 * (np.abs(u) * 2) ** 2.0)
        cv.mul(1 - 0.30 * np.exp(-s / 0.10))
        k = np.maximum(net * 0.42, hole)[..., None]
        cv.img = cv.img * (1 - k) + dk * k
        cord = np.zeros_like(s)
        for v_, w in ((0.13, 0.010), (0.20, 0.006), (0.985, 0.012)):
            cord = np.maximum(cord, np.clip((w - np.abs(s - v_)) * cv.h + 0.5, 0, 1))
        k = np.maximum(thread, cord * (1 - near))[..., None]
        cv.img = cv.img * (1 - k) + np.clip(P.hexf(LACE) * 1.05, 0, 1) * k
        cv.hgt = np.maximum(cv.hgt, k[..., 0] * 0.5) - hole * 0.25
    return f


def lay_gem(col, rim=GOLD):
    """A cabochon in a gold setting on every cell of a solid (the livery chain's plates)."""
    def fn(d, x, y, r):
        d.ellipse((x - r * .74, y - r * .74, x + r * .74, y + r * .74), fill=P.rgb8(P.hexf(GOLD_D)))
        d.ellipse((x - r * .58, y - r * .58, x + r * .58, y + r * .58), fill=P.rgb8(P.hexf(col)))
        d.ellipse((x - r * .34, y - r * .40, x - r * .02, y - r * .10), fill=P.rgb8(np.clip(P.hexf(col) * 2.0 + .15,
                                                                                         0, 1)))
    return U.cells(fn)


def engrave_medallion():
    """The medallion (norm lathe: U round, V outwards): rims, a beaded ring, rays."""
    def f(cv):
        v = cv.V
        cv.mul(np.where((v > 0.30) & (v < 0.62), 0.78 + 0.22 * np.cos(cv.U * 2 * math.pi * 16), 1.0))

        def draw(d):
            for b in (0.30, 0.62, 0.88):
                y = cv.h * (1 - b)
                d.line((0, y, cv.w, y), fill=P.rgb8(P.hexf(GOLD_D)), width=max(2, int(0.012 * cv.ppu)))
            for k in range(28):
                x, y = (k + 0.5) * cv.w / 28, cv.h * (1 - 0.75)
                e = 0.017 * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=P.rgb8(P.hexf("#F0D594")))
        cv.overlay(draw, relief=0.6)
    return f


# ---------------------------------------------------------------------------------------------------------------
# geometry

DUB = [(0.36, 0.700, 0.440, 0.00, 2.4), (0.52, 0.652, 0.412, 0.00, 2.35), (0.68, 0.672, 0.420, -0.004, 2.35),
       (0.95, 0.772, 0.460, -0.014, 2.35), (1.18, 0.862, 0.478, -0.022, 2.4), (1.36, 0.900, 0.468, -0.016, 2.45),
       (1.52, 0.886, 0.444, -0.01, 2.45), (1.66, 0.792, 0.402, 0.00, 2.35), (1.76, 0.640, 0.352, 0.01, 2.25),
       (1.86, 0.470, 0.318, 0.01, 2.1)]


def torso_w(p):
    return U.torso_w(p)


DUB_SQ = {}


def doublet():
    rows = [G.ring(Vector((0, cy, z)), a, b, n, 30) for z, a, b, cy, n in DUB]
    p = table_uv(Piece("doublet", "L2_Dublet", "linen", "doublet", torso_w, rows=rows, closed=True,
                       inside=Vector((0, 0, 1.1))), 5)
    DUB_SQ["at"] = p.squeeze
    return [p]


def dub_wide(cv, sv):
    """How much wider a shape on the doublet is drawn at height sv, so that it keeps its shape on the shorter rows."""
    return float(np.interp(sv / cv.H, *DUB_SQ["at"]))


def puff(name, layer, centre, prof, n, wt, share=0.60, bulge=0.05, skip=(), seed=1, phase=0.0, fine=0):
    """A paned puff round a vertical axis: prof rows (z, cx, a, b) bottom to top; the silk balloon swells between the
    panes; every pane is an arched velvet strip whose long edges sink into the silk (it reads as thick cloth)."""
    r = random.Random(seed)
    if fine:  # a rounder outline: the profile resampled on a Catmull-Rom curve
        pts = [Vector((q[0], q[1], q[2])) for q in prof]
        bs = [Vector((q[0], q[3], 0)) for q in prof]
        m = len(prof)
        prof = []
        for k in range(fine):
            x = k / (fine - 1) * (m - 1)
            i = min(m - 2, int(x))
            q = x - i

            def cr(a):
                p0, p1, p2, p3 = a[max(0, i - 1)], a[i], a[i + 1], a[min(m - 1, i + 2)]
                return 0.5 * ((2 * p1) + (p2 - p0) * q + (2 * p0 - 5 * p1 + 4 * p2 - p3) * q * q +
                              (3 * p1 - p0 - 3 * p2 + p3) * q ** 3)
            a_, b_ = cr(pts), cr(bs)
            prof.append((a_.x, a_.y, a_.z, b_.y))
    pcs = []
    N = 2 * n
    rows = []
    zs = [q[0] for q in prof]
    zm0, zm1 = zs[0], zs[-1]

    def pt(j, t, out=0.0):
        z, cx, a, b = prof[j]
        x, y = G.se(t, a + out, b + out, 2.1)
        return Vector((cx + x, centre[1] + y, z))
    for j in range(len(prof)):
        k = math.sin(math.pi * (zs[j] - zm0) / (zm1 - zm0))
        row = []
        for i in range(N):
            t = phase + 2 * math.pi * i / N
            row.append(pt(j, t, (0.050 if i % 2 else -0.015) * k))
        rows.append(row)
    top = Vector((prof[-1][1], centre[1], zm1 + 0.02))
    F = [[1.0 if i % 2 else -1.0 for i in range(N)] for _ in prof]
    pcs.append(Piece(name + "_silk", layer, "silk", "silk", wt, rows=rows, closed=True, fold=F, caps=(None, top)))
    for m in range(n):
        if m in skip:
            continue
        t0 = phase + 2 * math.pi * m / n
        hw = math.pi / n * share * r.uniform(0.95, 1.06)
        dt = r.uniform(-0.03, 0.03)
        rows = []
        for j in range(len(prof)):
            k = math.sin(math.pi * (zs[j] - zm0) / (zm1 - zm0)) ** 0.7
            e = 0.012 + bulge * k
            row = []
            for q, o in ((-1.0, -0.012), (-0.72, e), (0.72, e), (1.0, -0.012)):
                row.append(pt(j, t0 + dt * k + hw * q, o))
            rows.append(row)
        c = Vector((sum(q[1] for q in prof) / len(prof), centre[1], (zm0 + zm1) / 2))
        pcs.append(Piece(f"{name}_pane{m}", layer, "linen", "pane", wt, rows=rows, closed=False, inside=c,
                         share=name.split("_")[0] + "_pane"))
    return pcs


def ringband(name, layer, c, z, a, b, h, style, wt, slot="linen", count=16, out=0.02):
    rows = [G.ring(Vector((c[0], c[1], z + dz)), a + o, b + o, 2.1, count)
            for dz, o in ((-h / 2, 0.0), (-h / 2 + 0.012, out), (h / 2 - 0.012, out), (h / 2, 0.0))]
    return Piece(name, layer, slot, style, wt, rows=rows, closed=True, inside=Vector((c[0], c[1], z)))


def sleeves():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        wt = w_arm(side)
        ph = 0.0 if sx > 0 else math.pi  # pane 0 on the outer side

        def pr(rows):
            """(z, inner |x|, outer |x|, half depth) -> the puff's profile"""
            return [(z, sx * (i + o) / 2, (o - i) / 2, b) for z, i, o, b in rows]
        if not coat():
            pcs += puff("bufa_" + side, "L3_Bufy", (0, 0), pr([
                (0.74, 0.745, 1.175, 0.225), (0.84, 0.690, 1.335, 0.330), (0.98, 0.665, 1.480, 0.415),
                (1.16, 0.660, 1.575, 0.465), (1.34, 0.665, 1.590, 0.470), (1.52, 0.660, 1.500, 0.415),
                (1.66, 0.640, 1.300, 0.310), (1.75, 0.640, 1.060, 0.180)]), 9, wt, skip=(4, 5),
                seed=3 if sx > 0 else 5, phase=ph)
            pcs.append(ringband("opaska_" + side, "L3_Bufy", (sx * 0.96, 0), 0.735, 0.222, 0.232, 0.10, "band", wt))
        else:
            pcs += puff("bufa_" + side, "L3_Bufy", (0, 0), pr([
                (1.03, 0.790, 1.270, 0.285), (1.12, 0.800, 1.455, 0.395), (1.26, 0.840, 1.590, 0.465),
                (1.42, 0.855, 1.625, 0.475), (1.58, 0.810, 1.540, 0.420), (1.71, 0.720, 1.330, 0.310),
                (1.80, 0.690, 1.060, 0.170)]), 9, wt, skip=(4, 5), fine=11, seed=3 if sx > 0 else 5, phase=ph)
            pcs.append(ringband("opaska_" + side, "L3_Bufy", (sx * 1.03, 0), 1.03, 0.240, 0.285, 0.085, "band", wt))
            c = Vector((sx * 0.875, 0, 1.775))  # a velvet cap with a gold button over the gathered top
            ax = Vector((sx * 0.35, 0, 1)).normalized()
            u_, v_ = Vector((ax.z, 0, -ax.x)), Vector((0, 1, 0))
            rows = [[c + ax * h + u_ * (math.cos(2 * math.pi * i / 12) * q) + v_ * (math.sin(2 * math.pi * i / 12) *
                                                                                 q * 0.95) for i in range(12)]
                    for q, h in ((0.225, -0.045), (0.235, 0.0), (0.150, 0.048))]
            pcs.append(Piece("czapeczka_" + side, "L3_Bufy", "linen", "cap", wt, rows=rows, closed=True,
                             uvmode="norm", caps=(None, c + ax * 0.066), share="czapeczka"))
            q = c + ax * 0.058
            pcs.append(Piece("guz_" + side, "L3_Bufy", "metal", "gold", wt, rows=G.lathe(q, ax, [(0.055, 0.0),
                             (0.042, 0.030)], 8), closed=True, uvmode="norm", caps=(None, q + ax * 0.042),
                             share="cwiek"))
            pcs += puff("bufka_" + side, "L3_Bufy", (0, 0), pr([
                (0.62, 0.765, 1.170, 0.222), (0.69, 0.762, 1.270, 0.290), (0.80, 0.768, 1.335, 0.330),
                (0.91, 0.765, 1.315, 0.320), (1.00, 0.785, 1.240, 0.275)]), 7, wt, skip=(3, 4), bulge=0.035, fine=7,
                seed=7 if sx > 0 else 9, phase=ph)
            pcs.append(ringband("opaskd_" + side, "L3_Bufy", (sx * 0.96, 0), 0.61, 0.218, 0.232, 0.08, "band", wt))
        # the tight forearm sleeve and the lace ruffle over the hand
        zt = 0.70 if not coat() else 0.60
        prof = [(0.06, 0.186, 0.212), (0.14, 0.196, 0.214), (0.30, 0.208, 0.220), (0.48, 0.214, 0.224),
                (zt, 0.218, 0.226)]
        rows = [G.ring(Vector((sx * 0.96, -0.005, z)), a, b, 2.2, 14) for z, a, b in prof]
        pcs.append(Piece("przedramie_" + side, "L1_Spodnia", "linen", "forearm", wt, rows=rows, closed=True))
        N = 28
        rows = []
        for j, (z, r_, amp) in enumerate(((-0.07, 0.330, 0.030), (0.00, 0.290, 0.022), (0.07, 0.235, 0.010),
                                          (0.12, 0.196, 0.0))):
            row = []
            for i in range(N):
                t = math.pi / 2 + 2 * math.pi * i / N
                w = math.cos(math.pi * i)  # 14 pleats
                x, y = G.se(t, r_ - 0.018 + amp * w, r_ + amp * w, 2.1)
                if x * sx < 0:
                    x *= lerp(0.72, 1.0, min(1.0, max(0.0, (z + 0.07) / 0.19)))
                row.append(Vector((sx * 0.96 + x, -0.01 + y, z - (0.035 * (w * 0.5 + 0.5) if j == 0 else 0.0))))
            rows.append(row)
        rows = rows[::-1]  # the painter's sv = H is the lace's edge
        pcs.append(table_uv(Piece("mankiet_" + side, "L1_Spodnia", "linen", "lace_cuff",
                                    w_fixed({side + "LowerArm": 1.0}),
                         rows=rows, closed=True, share="mankiet",
                         double={"thick": 0.010, "style": "lace_in", "slot": "linen", "density": 0.4},
                         inside=Vector((sx * 0.96, 0, 0.10))), 2))
    return pcs


def hose():
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        prof = [(-1.68, 0.254, 0.262, 0.02), (-1.36, 0.284, 0.294, 0.02), (-1.14, 0.306, 0.310, 0.01),
                (-1.00, 0.316, 0.318, 0.0), (-0.86, 0.316, 0.318, 0.0), (-0.52, 0.324, 0.326, 0.0),
                (-0.22, 0.330, 0.340, 0.0)]
        rows = [G.ring(Vector((sx * 0.34, cy, z)), a, b, 2.1, 10) for z, a, b, cy in prof]
        pcs.append(Piece("nogawica_" + side, "L1_Spodnia", "linen", "hose", w_leg(side), rows=rows, closed=True,
                         share="nogawica"))
    rows = [G.ring(Vector((0, 0, z)), a, b, 2.4, 18) for z, a, b in (
        (-0.08, 0.668, 0.402), (0.0, 0.670, 0.404), (0.08, 0.674, 0.408), (0.24, 0.680, 0.412), (0.42, 0.682, 0.402))]
    pcs.append(Piece("nogawice_gora", "L1_Spodnia", "linen", "hose", "LowerTorso", rows=rows, closed=True))
    return pcs


def trunk_hose():
    """v1a: paned trunk hose, a puff round each thigh, the garter band above the knee; a short peplum of tabs."""
    pcs = []
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        rows = [(-0.66, 0.030, 0.655, 0.325), (-0.58, 0.020, 0.760, 0.415), (-0.42, 0.012, 0.850, 0.480),
                (-0.22, 0.010, 0.880, 0.500), (-0.02, 0.010, 0.845, 0.480), (0.16, 0.010, 0.760, 0.420)]
        prof = [(z, sx * (i + o) / 2, (o - i) / 2, b) for z, i, o, b in rows]
        pcs += puff("portki_" + side, "L2_Dublet", (0, 0), prof, 9, w_leg(side), skip=(4, 5), bulge=0.04,
                    seed=11 if sx > 0 else 13, phase=0.0 if sx > 0 else math.pi)
        pcs.append(ringband("podwiazka_" + side, "L2_Dublet", (sx * 0.342, 0), -0.68, 0.318, 0.326, 0.11, "band",
                            w_leg(side)))
    C = 48
    rows = []
    for z, a, b, tab in ((0.06, 0.930, 0.610, 1.0), (0.24, 0.855, 0.555, 0.0), (0.38, 0.755, 0.485, 0.0),
                         (0.50, 0.672, 0.428, 0.0)):
        row = G.ring(Vector((0, 0, z)), a, b, 2.3, C)
        for i, q in enumerate(row):  # tabs with cut corners, 6 columns each
            k = i % 6
            q.z += tab * (0.10 if k == 0 else 0.015 if k in (1, 5) else 0.0)
        rows.append(row)
    pcs.append(Piece("baskina", "L2_Dublet", "linen", "peplum", lambda p: K.w_trunk(p, 0.4, 0.0), rows=rows,
                     closed=True, double={"thick": 0.02, "style": "lining", "slot": "silk", "density": 0.35},
                     inside=Vector((0, 0, 0.3))))
    return pcs


SK_Z = [0.52, 0.34, 0.08, -0.22, -0.54, -0.86, -1.08]
SK_A = [0.668, 0.728, 0.775, 0.812, 0.945, 1.100, 1.190]  # narrow by the hands (inner x 0.81), then flaring
SK_B = [0.424, 0.476, 0.540, 0.612, 0.692, 0.765, 0.812]
SK_G = [2.0, 4.0, 9.0, 15.0, 21.0, 27.0, 31.0]
SK_AMP = [0.0, 0.004, 0.008, 0.012, 0.036, 0.054, 0.060]


def coat_skirt():
    rows, cents = [], []
    C = 45
    for z, a, b, g in list(zip(SK_Z, SK_A, SK_B, SK_G))[::-1]:
        rows.append(G.ring(Vector((0, 0.01, z)), a, b, 2.25, C, -90 + g, 270 - g))
        cents.append(Vector((0, 0.01, z)))
    rows, F = K.fold_rows(rows, cents, SK_AMP[::-1], 10, phase=0.5, edge_fade=0.06, closed=False)
    for i, p in enumerate(rows[0]):
        p.z += 0.035 * F[0][i] - 0.07 * ss(0.2, 0.9, p.y / max(1e-3, math.hypot(p.x, p.y)))
        e = min(i, C - 1 - i) / (C - 1)
        p.z += 0.16 * max(0.0, 1.0 - e / 0.09) ** 2
    return [Piece("poly", "L2_Dublet", "linen", "skirt", U.skirt_w, rows=rows, closed=False, fold=F,
                  double={"thick": 0.024, "style": "lining", "slot": "silk", "density": 0.45},
                  inside=Vector((0, 0, -0.3)))]


# --- the lace collar: two wings -------------------------------------------------------------------------------------
LACE_N = 13  # scallops
LACE_SUB = 4  # columns per scallop


def wing(t):
    """(radius, height) of the collar's edge at angle t: high wings at the back sides, a dip behind the neck, low at
    the front ends."""
    c = abs(((t - 90.0) + 180) % 360 - 180)  # 0 = the back, 180 = the front
    r = interp(c, [0, 14, 34, 56, 80, 105, 130, 150], [0.78, 0.87, 1.12, 1.20, 1.10, 0.96, 0.84, 0.74])
    z = interp(c, [0, 14, 34, 56, 80, 105, 130, 150], [2.08, 2.17, 2.46, 2.56, 2.42, 2.20, 2.04, 1.96])
    return r, z


def lace_collar(hb):
    C = LACE_N * LACE_SUB + 1
    R = 7
    gap = 27.0
    rnd = random.Random(4)
    size = [rnd.uniform(0.85, 1.15) for _ in range(LACE_N)]
    rows = [[] for _ in range(R)]
    for i in range(C):
        q = i % LACE_SUB
        t = -90 + gap + (360 - 2 * gap) * (i - q + LACE_SUB * (0.0, 0.33, 0.5, 0.67)[q]) / (C - 1)
        sc = (0.0, 0.72, 1.0, 0.72)[q]
        ks = size[min(LACE_N - 1, i // LACE_SUB)]
        rr, zz = wing(t)
        d = U.outward(t)
        base = Vector((d.x * 0.47, 0.02 + d.y * 0.385, 1.86))
        edge = Vector((d.x * rr, 0.03 + d.y * rr * 0.90, zz))
        mid = Vector((d.x * lerp(0.47, rr, 0.62), 0.03 + d.y * lerp(0.385, rr * 0.9, 0.62), lerp(1.86, zz, 0.30)))
        tip = (edge - mid).normalized()
        nrm = Vector((d.x * 0.7, d.y * 0.7, -0.7)).normalized()
        for j, s in enumerate((0.0, 0.26, 0.50, 0.665, 0.725, 0.88, 1.0)):
            p = base * ((1 - s) ** 2) + mid * (2 * s * (1 - s)) + edge * (s * s)
            p = p + nrm * ((0.052 * sc - 0.026) * ss(0.05, 0.7, s))
            if j == R - 1:
                p = p + tip * (0.155 * ks * sc)
            elif j == R - 2:
                p = p + tip * (0.05 * ks * sc)
            rows[j].append(p)
    K.push_out_head(rows, hb, 0.07)
    head_c = Vector((0, 0.0, 2.7))
    out = Piece("koronka", "L4_Kolnierz", "linen", "lace", "UpperTorso", rows=rows, closed=False, inside=head_c,
                share="koronka", double={"thick": 0.014, "rim_only": True})
    v, f = [q for r_ in rows for q in r_], []
    for a in range(R - 1):
        for b in range(C - 1):
            f.append((a * C + b, a * C + b + 1, (a + 1) * C + b + 1, (a + 1) * C + b))
    nr = G.vertex_normals(v, f)
    if sum(nr[k].dot(v[k] - head_c) for k in range(len(v))) < 0:
        nr = [-q for q in nr]
    irows = [[v[a * C + b] - nr[a * C + b] * 0.014 for b in range(C)] for a in range(R)]
    inn = Piece("koronka_in", "L4_Kolnierz", "linen", "lace", "UpperTorso", rows=irows, closed=False, inside=head_c,
                share="koronka")
    inn.double = None
    inn.flip = True
    # v3: one UV column per grid column and one UV row per grid row (v2 centred every row by its own length, so the
    # rosettes sheared into streaks away from the middle of the back); painted by position, see lay_lace_collar
    cum = np.concatenate([[0], np.cumsum([(rows[4][i + 1] - rows[4][i]).length for i in range(C - 1)])])
    hgt = np.concatenate([[0], np.cumsum([sum((rows[a + 1][i] - rows[a][i]).length for i in range(C)) / C
                                          for a in range(R - 1)])])
    for p in (out, inn):
        p.uvmode = "table"
        p.u_col, p.v_row = cum / cum[-1], hgt / hgt[-1]
        p.W, p.H = float(cum[-1]), float(hgt[-1])
    LACE_MAP.update(pos=np.array([[tuple(q) for q in r_] for r_ in rows]), u=out.u_col, v=out.v_row)
    # the velvet neck band that holds the lace
    band_ = []
    for z, a, b in ((1.80, 0.560, 0.390), (1.86, 0.500, 0.390), (1.915, 0.482, 0.392), (1.93, 0.455, 0.370)):
        band_.append(G.ring(Vector((0, 0.02, z)), a, b, 2.2, 24))
    return [out, inn, Piece("stojka", "L4_Kolnierz", "linen", "band", "UpperTorso", rows=band_, closed=True,
                            inside=Vector((0, 0.02, 1.86)))]


# --- belt -----------------------------------------------------------------------------------------------------------


def waist_pt(t, out=0.0, z=0.50):
    x, y = G.se(math.radians(t), 0.690 + out, 0.446 + out, 2.35)
    return Vector((x, y, z))


def prism_piece(name, layer, outline, depth, c, o, style, wt, slot="metal", dome=0.0, share=None):
    v, f = G.prism(outline, depth, c, G.mat_look(o), dome=dome)
    return Piece(name, layer, slot, style, wt, verts=v, faces=f, inside=c, share=share)


def belt():
    pcs = []
    rows = [[], [], [], []]
    for i in range(26):
        t = 90 + 360 * i / 26
        for k, (dr, dz) in enumerate(((-0.02, -0.066), (0.030, -0.070), (0.030, 0.070), (-0.02, 0.066))):
            rows[k].append(waist_pt(t, dr, 0.50 + dz - 0.03 * max(0.0, -math.sin(math.radians(t))) ** 2))
    pcs.append(Piece("pas", "L5_Pas", "leather", "belt", torso_w, rows=rows, closed=True, inside=Vector((0, 0, .5))))
    c = waist_pt(-90, 0.044, 0.47)
    o = Vector((0, -1, 0))
    frame_ = [(-0.115, -0.07), (-0.075, -0.105), (0.075, -0.105), (0.115, -0.07), (0.115, 0.07), (0.075, 0.105),
              (-0.075, 0.105), (-0.115, 0.07)]
    pcs.append(prism_piece("klamra", "L5_Pas", frame_, 0.03, c, o, "gold", torso_w, dome=0.0))
    pcs.append(prism_piece("klamra_srodek", "L5_Pas", [(x * 0.62, z * 0.62) for x, z in frame_], 0.02,
                           c + o * 0.02, o, "gem_plate", torso_w, dome=0.018))
    # studs: small domes on the belt, seen from behind too
    for k, t in enumerate((-52, -14, 22, 56, 90, 124, 158, 194, 232)):
        o = U.outward(t)
        q = waist_pt(t, 0.030, 0.50 - 0.03 * max(0.0, -math.sin(math.radians(t))) ** 2)
        r_ = 0.040 if k % 2 == 0 else 0.028
        pcs.append(Piece(f"cwiek_{k}", "L5_Pas", "metal", "gold", torso_w, rows=G.lathe(q, o, [(r_, 0.0),
                         (r_ * 0.7, 0.018)], 6), closed=True, uvmode="norm", caps=(None, q + o * 0.026),
                         share="cwiek"))
    # the purse on the left hip: a gathered velvet pouch, a gold frame, a tassel
    t = -28.0
    o = U.outward(t)
    s = Z.cross(o).normalized()
    top = waist_pt(t, 0.105, 0.40)
    if not coat():
        top = waist_pt(t, 0.235, 0.36)
    wt = w_fixed({"LowerTorso": 0.8, "LeftUpperLeg": 0.2})
    rows = []
    for z, a, b in ((-0.33, 0.045, 0.030), (-0.29, 0.120, 0.060), (-0.20, 0.158, 0.082), (-0.10, 0.140, 0.078),
                    (-0.02, 0.095, 0.050), (0.02, 0.105, 0.052)):
        row = []
        for i in range(12):
            q = 2 * math.pi * i / 12
            k = 1 + (0.09 if i % 2 else -0.05)
            row.append(top + s * (math.cos(q) * a * k) + o * (math.sin(q) * b * k) + Z * z)
        rows.append(row)
    pcs.append(Piece("sakiewka", "L5_Pas", "linen", "purse", wt, rows=rows, closed=True,
                     caps=(rows[0][0].lerp(rows[0][6], .5) - Z * 0.02, None)))
    pcs.append(Piece("sakiewka_rama", "L5_Pas", "metal", "gold", wt, rows=[
        [top + s * (math.cos(2 * math.pi * i / 12) * a) + o * (math.sin(2 * math.pi * i / 12) * b) + Z * z
         for i in range(12)] for z, a, b in ((-0.030, 0.108, 0.060), (0.0, 0.122, 0.070), (0.030, 0.108, 0.060))],
        closed=True, uvmode="norm", caps=(None, top + Z * 0.035)))
    for k in (-1, 1):
        path = [top + s * (0.07 * k) + Z * 0.02, waist_pt(t + 4 * k, 0.03, 0.50)]
        pcs.append(Piece(f"sakiewka_pasek{k}", "L5_Pas", "leather", "strap", wt, rows=G.tube_rows(path, 0.014, 4,
                         closed_path=False), closed=True, uvmode="norm", share="paski"))
    q = top - Z * 0.35
    pcs.append(Piece("sakiewka_chwost", "L5_Pas", "thread", "tassel", wt, rows=G.lathe(q, -Z, [(0.018, 0.0),
                     (0.034, 0.02), (0.022, 0.045), (0.040, 0.13)], 6), closed=True, uvmode="norm",
                     caps=(None, q - Z * 0.13), share="chwost"))
    # a pair of gloves hung on the belt on the right: v3 real volume (a flared cuff, a palm, five stuffed fingers)
    wt = w_fixed({"LowerTorso": 0.8, "RightUpperLeg": 0.2})
    for k, (t, rot, off) in enumerate(((-152.0, 9.0, 0.070), (-143.0, -9.0, 0.118))):
        o = U.outward(t)
        up = (Z + o * -0.34 + Z.cross(o) * math.tan(math.radians(rot))).normalized()
        s = up.cross(o).normalized()
        n = s.cross(up).normalized()
        if n.dot(o) < 0:
            n = -n
        c = waist_pt(t, off, 0.30)

        def at(x, y, z, s=s, n=n, up=up, c=c):
            return c + s * x + n * y + up * z
        rows = []
        for z, a_, b_, y in ((-0.115, 0.074, 0.030, 0.0), (-0.03, 0.082, 0.040, 0.004), (0.05, 0.060, 0.032, 0.0),
                             (0.075, 0.066, 0.036, 0.0), (0.20, 0.108, 0.050, 0.006), (0.215, 0.092, 0.036, 0.006)):
            rows.append([at(math.cos(q) * a_, y + math.sin(q) * b_, z)
                         for q in np.linspace(0, 2 * math.pi, 10, endpoint=False)])
        pcs.append(Piece(f"rekawiczka_{k}", "L5_Pas", "leather", "glove", wt, rows=rows, closed=True, inside=c,
                         caps=(at(0, 0, -0.125), at(0, 0, 0.17)), share="rekawiczka"))
        for m, (x, dx, ln, r_) in enumerate(((-0.056, -0.018, 0.105, 0.020), (-0.019, -0.004, 0.135, 0.022),
                                             (0.019, 0.006, 0.128, 0.022), (0.056, 0.020, 0.100, 0.020),
                                             (0.074, 0.045, 0.085, 0.022))):
            z0 = -0.10 if m < 4 else -0.015
            curl = 0.012 + 0.006 * ((m + k) % 3)
            ax = (at(x + dx, curl, z0 - ln) - at(x, 0, z0)).normalized()
            pcs.append(Piece(f"rekawiczka_{k}_palec{m}", "L5_Pas", "leather", "glove_finger", wt, rows=G.lathe(
                at(x, 0, z0), ax, [(r_ * 0.95, 0.0), (r_ * 1.12, ln * 0.55), (r_ * 0.85, ln * 0.9)], 6), closed=True,
                uvmode="norm", caps=(None, at(x, 0, z0) + ax * ln * 1.06), share="palec"))
    return pcs


# --- jewels ---------------------------------------------------------------------------------------------------------


def on_surface(bvh, p, off):
    loc, n, _, _ = bvh.find_nearest(p, 3.0)
    if n.dot(p - Vector((0, 0, 1.2))) < 0 and n.dot(loc - Vector((0, 0, 1.2))) < 0:
        n = -n
    return loc + n * off, n


def smooth_path(ctrl, n):
    """Catmull-Rom through ctrl, resampled to n points of equal spacing."""
    pts = []
    m = len(ctrl)
    for k in range(m - 1):
        p0, p1, p2, p3 = ctrl[max(0, k - 1)], ctrl[k], ctrl[k + 1], ctrl[min(m - 1, k + 2)]
        for q in np.linspace(0, 1, 16, endpoint=False):
            q = float(q)
            pts.append(0.5 * ((2 * p1) + (p2 - p0) * q + (2 * p0 - 5 * p1 + 4 * p2 - p3) * q * q +
                              (3 * p1 - p0 - 3 * p2 + p3) * q ** 3))
    pts.append(ctrl[-1].copy())
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + (b - a).length)
    out = []
    for k in range(n):
        s = cum[-1] * k / (n - 1)
        i = max(1, min(len(cum) - 1, int(np.searchsorted(cum, s))))
        q = (s - cum[i - 1]) / max(1e-6, cum[i] - cum[i - 1])
        out.append(pts[i - 1].lerp(pts[i], q))
    return out


def livery_chain(under):
    """The livery chain: plates (gem rosettes and gold lozenges by turns) on a cord, over both shoulders, low on the
    back; the medallion on the chest, a small pendant between the shoulder blades."""
    bvh = K.grid_bvh(under)
    half = [Vector((0.03, -0.60, 1.02)), Vector((0.23, -0.60, 1.17)), Vector((0.42, -0.52, 1.38)),
            Vector((0.565, -0.32, 1.66)), Vector((0.61, 0.0, 1.82)), Vector((0.55, 0.30, 1.70)),
            Vector((0.40, 0.52, 1.46)), Vector((0.20, 0.60, 1.28)), Vector((0.02, 0.60, 1.20))]
    pcs = []
    for side, sx in (("L", 1.0), ("P", -1.0)):
        path = smooth_path([Vector((q.x * sx, q.y, q.z)) for q in half], 14)
        fit = [on_surface(bvh, q, 0.026) for q in path]
        cord = [q for q, _ in fit]
        pcs.append(Piece("lancuch_sznur_" + side, "L6_Ozdoby", "metal", "chainlinks", "UpperTorso",
                         rows=G.tube_rows(cord, 0.025, 4, closed_path=False), closed=True, uvmode="norm",
                         inside=cord[6], share="sznur"))
        for k, (q, n) in enumerate(fit):
            if k in (0, len(fit) - 1):
                continue
            tg = (cord[k + 1] - cord[k - 1]).normalized()
            rose = k % 2 == 1
            if rose:
                shape = [(0.0925 * math.cos(math.radians(a)), 0.0925 * math.sin(math.radians(a)))
                         for a in range(22, 382, 45)]
            else:
                shape = [(-0.050, 0.0), (0.0, -0.0825), (0.050, 0.0), (0.0, 0.0825)]
            v, f = G.prism(shape, 0.036, q + n * 0.010, G.mat_look(n, tg), dome=0.018)
            pcs.append(Piece(f"lancuch_{side}{k}", "L6_Ozdoby", "metal", "gem_plate" if rose else "gold",
                             "UpperTorso", verts=v, faces=f, inside=q, share="rozeta" if rose else "romb"))
    for nm, c, r_, o in (("medalion", Vector((0, -0.60, 0.89)), 0.221, Vector((0, -1, 0.10))),
                         ("medalion_tyl", Vector((0, 0.60, 1.10)), 0.1365, Vector((0, 1, 0.12)))):
        o.normalize()
        q, n = on_surface(bvh, c, 0.012)
        rows = G.lathe(q, o, [(r_ * 0.96, -0.01), (r_, 0.018), (r_ * 0.90, 0.036), (r_ * 0.62, 0.030),
                              (r_ * 0.44, 0.052)], 16)
        rows = rows[::-1]
        pcs.append(Piece(nm, "L6_Ozdoby", "metal", "medallion", "UpperTorso", rows=rows, closed=True, uvmode="norm",
                         inside=q - o * 0.05, share="medalion"))
        gm = G.lathe(q + o * 0.040, o, [(r_ * 0.46, 0.0), (r_ * 0.36, 0.030)], 10)
        pcs.append(Piece(nm + "_kamien", "L6_Ozdoby", "gem", "stone", "UpperTorso", rows=gm, closed=True,
                         uvmode="norm", caps=(None, q + o * 0.088), share="kamien"))
        for m in range(3 if nm == "medalion" else 1):  # drops under the medallion
            a = math.radians(-90 + (m - 1) * 32 if nm == "medalion" else -90)
            s = Vector((1, 0, 0))
            p0 = q + s * (math.cos(a) * r_ * 1.02) + Z * (math.sin(a) * r_ * 1.02) + o * 0.012
            pcs.append(Piece(f"{nm}_kropla{m}", "L6_Ozdoby", "bone", "pearl", "UpperTorso", rows=G.lathe(
                p0, -Z, [(0.008, 0.0), (0.034, 0.050), (0.029, 0.076)], 6), closed=True, uvmode="norm",
                caps=(None, p0 - Z * 0.095), share="perla"))
    return pcs


def rings(body):
    """Signet rings (v3): a gold hoop right round the hand, standing 0.036 off it, a stone in a gold bezel on the back
    of the hand (v2's flat half hoops with red stones read as a cut)."""
    from mathutils.bvhtree import BVHTree
    pcs = []
    N = 18
    for side, sx, specs in (("Left", 1.0, ((-0.170, "stone_ring", 1.0), (-0.252, "pearl", 0.8))),
                            ("Right", -1.0, ((-0.180, "stone_ring", 1.0),))):
        ob = body.parts[side + "Hand"]
        pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
        bvh = BVHTree.FromPolygons(pts, [tuple(p.vertices) for p in ob.data.polygons])
        cx, cy = ((min(q[a] for q in pts) + max(q[a] for q in pts)) / 2 for a in (0, 1))
        for k, (z, stone, big) in enumerate(specs):
            hw = 0.026 * big
            rows = [[] for _ in range(4)]
            for m in range(N):
                t = 2 * math.pi * m / N
                d = Vector((math.cos(t) * sx, math.sin(t), 0))
                for row, dz, off in zip(rows, (-hw, -hw * 0.75, hw * 0.75, hw), (-0.006, 0.036, 0.036, -0.006)):
                    hit = bvh.ray_cast(Vector((cx, cy, z + dz)) + d * 2.0, -d)[0]
                    row.append(hit + d * off)
            pcs.append(Piece(f"pierscien_{side}{k}", "L6_Ozdoby", "metal", "ring", side + "Hand", rows=rows,
                             closed=True, inside=Vector((cx, cy, z)), share="pierscien"))
            q = rows[1][0].lerp(rows[2][0], 0.5)
            n = Vector((sx, 0, 0))
            pcs.append(Piece(f"oprawa_{side}{k}", "L6_Ozdoby", "metal", "ring", side + "Hand", rows=G.lathe(
                q - n * 0.012, n, [(0.050 * big, 0.0), (0.056 * big, 0.024), (0.040 * big, 0.030)], 10), closed=True,
                uvmode="norm", share="oprawa"))
            pcs.append(Piece(f"oczko_{side}{k}", "L6_Ozdoby", "gem", stone, side + "Hand", rows=G.lathe(
                q + n * 0.014, n, [(0.043 * big, 0.0), (0.032 * big, 0.022)], 8), closed=True, uvmode="norm",
                caps=(None, q + n * 0.044), share="oczko_" + stone))
    return pcs


# --- footwear -------------------------------------------------------------------------------------------------------


def boots():
    pcs = [p for p in U.boots() if p.name.startswith("boot_") and not p.name.startswith(("boot_shaft", "boot_cuff"))]
    g = cialo_b.GROUND
    a = cialo_b.J("LeftAnkle")
    for p in pcs:
        p.layer = "L7_Buty"
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        sc = Vector((sx * a.x, a.y + 0.025, 0))
        if coat():
            prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.276, 0.284), (a.z + 0.14, 0.298, 0.306),
                    (-1.62, 0.300, 0.306), (-1.42, 0.318, 0.326), (-1.26, 0.326, 0.336)]
            cuff = [(-1.43, 0.372), (-1.418, 0.390), (-1.27, 0.416), (-1.215, 0.408), (-1.205, 0.350), (-1.26, 0.322)]
            wt = w_foot(side)
        else:
            prof = [(g + 0.26, 0.262, 0.272), (a.z + 0.12, 0.274, 0.282), (a.z + 0.14, 0.298, 0.306),
                    (-1.72, 0.302, 0.308), (-1.64, 0.302, 0.308)]
            cuff = [(-1.755, 0.322), (-1.745, 0.338), (-1.66, 0.345), (-1.635, 0.330), (-1.63, 0.290)]
            wt = w_foot(side)
        rows = [G.ring(Vector((sc.x, sc.y, z)), hx, hy, 2.0, 12) for z, hx, hy in prof]
        pcs.append(Piece("cholewa_" + side, "L7_Buty", "leather", "boot_shaft", wt, rows=rows, closed=True,
                         inside=Vector((sc.x, sc.y, a.z + 0.2)), share="cholewa"))
        rows = []
        for j, (z, r_) in enumerate(cuff):
            row = []
            for i in range(14):
                t = math.pi / 2 + 2 * math.pi * i / 14
                w = 0.010 * math.sin(3 * t + sx) if coat() else 0.0
                dz = -0.05 * max(0.0, -math.sin(t)) ** 2 if coat() and j < 2 else 0.0
                row.append(Vector((sc.x + math.cos(t) * (r_ + w), sc.y + math.sin(t) * (r_ + 0.008 + w), z + dz)))
            rows.append(row)
        pcs.append(Piece("mankiet_buta_" + side, "L7_Buty", "leather", "boot_cuff", side + "LowerLeg", rows=rows,
                         closed=True, inside=Vector((sc.x, sc.y, (cuff[0][0] + cuff[2][0]) / 2)),
                         share="mankiet_buta"))
        # a gold buckle on the instep strap
        c = Vector((sx * (a.x + 0.01), a.y - 0.315, g + 0.335))
        o = Vector((0, -0.75, 0.66)).normalized()
        pcs.append(prism_piece("sprzaczka_" + side, "L7_Buty", [(-0.075, -0.055), (0.075, -0.055), (0.075, 0.055),
                                                                (-0.075, 0.055)], 0.035, c, o, "buckle",
                               w_fixed({side + "Foot": 1.0}), share="sprzaczka"))
    return pcs


# ---------------------------------------------------------------------------------------------------------------
# styles


def _bow(ln, n=8):
    """A quadratic curve through three (fraction, height) points as a polyline."""
    (x0, y0), (x1, y1), (x2, y2) = ln
    out = []
    for y in np.linspace(y0, y2, n):
        out.append((x0 * (y - y1) * (y - y2) / ((y0 - y1) * (y0 - y2)) + x1 * (y - y0) * (y - y2) / (
            (y1 - y0) * (y1 - y2)) + x2 * (y - y0) * (y - y1) / ((y2 - y0) * (y2 - y1)), float(y)))
    return out


def styles():
    pl = pal()
    M, MD, ML, S, SD = (pl[k] for k in ("M", "MD", "ML", "S", "SD"))
    cap = U.lay_highlight_cap(0.90)
    velvet = dict(col=M, weave=0.02, slub=0.0, mottle=0.09, relief=0.5, ridge=0.5)
    st = {}
    # doublet: su 0 = the front? (rings start at the back, so su 0 is the front and +-1 the back seam)
    # v3: the back braids run without a break from the belt into the collar band; the outer pair to the shoulder seam
    # (the curves pass between the ovals of lay_oval_grid)
    v_back = [[(0.985, 0.0), (0.898, 0.44), (0.840, 1.0)], [(0.855, 0.0), (0.745, 0.44), (0.600, 0.93)]]
    v_front = [[(0.030, 0.0), (0.150, 0.44), (0.335, 1.0)], [(0.110, 0.0), (0.285, 0.42), (0.430, 0.80)]]
    lines = []
    for ln in v_back + v_front:
        lines += [_bow(ln)]
    lines += [[(-x, y) for x, y in ln] for ln in lines]
    gold_ = dict(col=CHEST, dark=CHEST_D, light=CHEST_L)
    st["doublet"] = dict(velvet, layers=[
        lay_damask(0.30, 0.50, gold=0.5, cols=14, yper=0.40, y0=0.10), U.lay_sewn_seams((-0.5, 0.5), 0.76, 1.12),
        U.lay_creases(9, 0.2, 5, 0.14), lay_oval_grid(14, 0.40, 0.10, lines),
        lay_braids(lines, 0.030, wide=dub_wide, **gold_),
        lay_buttons(8, 0.10, 0.90), U.lay_ash_dust(0.07, 7, 0.15, ML), cap])
    st["pane"] = dict(velvet, density=1.5, layers=[
        lay_damask(0.20, 0.45), lay_edge_braid(0.026, 0.045), lay_ends_dark(0.30, 0.08), cap])
    st["silk"] = dict(col=S, weave=0.0, slub=0.0, mottle=0.06, fold_amount=0.26, ridge=0.35, density=0.8, layers=[
        lay_silk(), lay_ends_dark(0.45, 0.10), cap])
    st["band"] = dict(col=MD, weave=0.02, mottle=0.08, fold_amount=0.0, relief=0.6, layers=[
        U.lay_band("bottom", 0.024, GOLD, GOLD_L, motif="dots", motif_col=GOLD, lines=1, spacing=1),
        U.lay_band("top", 0.024, GOLD, GOLD_L, motif="dots", motif_col=GOLD, lines=1, spacing=1),
        lambda cv: cv.overlay(lambda d: [d.ellipse((*[c - 0.014 * cv.ppu for c in cv.px(su, cv.H / 2)],
                                                    *[c + 0.014 * cv.ppu for c in cv.px(su, cv.H / 2)]),
                                                   fill=P.rgb8(P.hexf(LACE)))
                                         for su in np.arange(-cv.W / 2, cv.W / 2, 0.075)], relief=0.8)])
    st["cap"] = dict(velvet, col=M, fold_amount=0.0, density=1.4, layers=[
        lay_braids([[(-1, 0.30), (1, 0.30)], [(-1, 0.62), (1, 0.62)]], 0.024), cap])
    st["forearm"] = dict(velvet, col=M, fold_amount=0.0, density=0.9, layers=[
        lay_damask(0.17, 0.26), lay_slashes((0.18, 0.36, 0.54, 0.72), 8, 0.020, 0.070),
        lay_braids([[(0.55, 0.0), (0.55, 1.0)], [(-0.55, 0.0), (-0.55, 1.0)]], 0.022),
        U.lay_creases(6, 0.4, 23, 0.10), cap])
    st["hose"] = dict(col=SD if coat() else S, weave=0.05, weave_period=0.03, diag=True, mottle=0.07, density=0.7,
                      layers=[U.lay_sewn_seams((0.0,), 0.8, 1.08), U.lay_creases(5, 0.4, 25, 0.10)])
    if coat():
        st["hose"]["col"] = MD
    edge = [U.lay_band("edges", 0.085, S, GOLD, motif="diamonds", motif_col=SD, spacing=0.12, motif_size=0.26)]
    st["skirt"] = dict(velvet, fold_amount=0.32, layers=[
        lay_damask(0.32, 0.52, gold=0.7), U.lay_creases(12, 0.35, 39, 0.16),
        lay_gore_silk((-0.64, -0.32, 0.0, 0.32, 0.64), 0.165, 0.84),
        U.lay_band("bottom", 0.085, MD, GOLD, motif="diamonds", motif_col=GOLD_L, spacing=0.13, offset=0.025,
                   motif_size=0.30)] + edge + [
        U.lay_band_shadows([(0.025, 0.11)], edges=0.085), U.lay_hem_wear(0.3, 0.06, 43), cap])
    st["peplum"] = dict(velvet, fold_amount=0.0, layers=[
        lay_damask(0.24, 0.30, gold=0.5),
        U.lay_band("bottom", 0.05, MD, GOLD, motif="dots", motif_col=GOLD_L, spacing=0.09, offset=0.02),
        lay_braids([[(-1 + k / 4, 0.0), (-1 + k / 4, 0.82)] for k in range(9)], 0.026), cap])
    st["lining"] = dict(col=S, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.2, edge_light=0.0,
                        layers=[lay_silk(0.2, 0.12)])
    st["lace"] = dict(col=LACE, weave=0.0, slub=0.0, mottle=0.03, fold_amount=0.0, density=1.15, edge_light=0.0,
                      layers=[lay_lace_collar(), cap])
    st["lace_cuff"] = dict(col=LACE, weave=0.0, slub=0.03, mottle=0.03, fold_amount=0.0, edge_light=0.0,
                           density=0.9, layers=[lay_lace(14, band_=0.5), cap])
    st["lace_in"] = dict(col=LACE_D, weave=0.02, slub=0.03, mottle=0.04, fold_amount=0.0, edge_light=0.0, layers=[])
    st["belt"] = dict(kind="leather", col=LEATHER_D, layers=[
        lay_braids([[(-1, 0.09), (1, 0.09)], [(-1, 0.91), (1, 0.91)]], 0.016), U.lay_scuffs(0.10, 69)])
    st["strap"] = dict(kind="leather", col=LEATHER, layers=[U.lay_scuffs(0.08, 71)])
    st["glove"] = dict(kind="leather", col="#8E6238", density=1.3, layers=[
        U.lay_scuffs(0.10, 73), lay_braids([[(-1, 0.60), (1, 0.60)], [(-1, 0.93), (1, 0.93)]], 0.016),
        lambda cv: cv.overlay(lambda d: [d.line((*cv.px(su, cv.H * 0.12), *cv.px(su * 0.8, cv.H * 0.36)),
                                                fill=(92, 62, 36), width=max(2, int(0.008 * cv.ppu)))
                                         for su in np.arange(-cv.W / 2, cv.W / 2, 0.040)], relief=-0.4)])
    st["glove_finger"] = dict(kind="leather", col="#8E6238", density=1.2, layers=[U.lay_scuffs(0.10, 75)])
    st["purse"] = dict(velvet, col=S, density=1.2, layers=[lay_silk(0.06, 0.25), lay_damask(0.12, 0.3, SD), cap])
    st["tassel"] = dict(col=GOLD, weave=0.0, mottle=0.05, fold_amount=0.0, layers=[U.lay_lines_v(0.012, GOLD_D)])
    st["gold"] = dict(kind="brass", col=GOLD, patina=0.12, density=1.2)
    st["gem_plate"] = dict(kind="brass", col=GOLD_L, patina=0.06, density=1.6, layers=[lay_gem(GEM)])
    st["buckle"] = dict(kind="brass", col=GOLD_L, patina=0.08, layers=[U.cells(
        lambda d, x, y, r: d.rectangle((x - r * .5, y - r * .32, x + r * .5, y + r * .32), fill=(38, 26, 20)))])
    st["medallion"] = dict(kind="brass", col=GOLD_L, patina=0.08, density=1.5, engrave=engrave_medallion())
    st["stone"] = dict(col=GEM, weave=0.0, slub=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0, density=1.4, layers=[
        lambda cv: cv.mul(0.75 + 0.85 * np.clip(np.sin(cv.U * 2 * math.pi + 0.8), 0, 1) ** 3 * cv.V)])
    st["ring"] = dict(kind="brass", col=GOLD_L, patina=0.0, density=1.3)
    st["stone_ring"] = dict(st["stone"], col=GEM_RING)
    st["pearl"] = dict(col="#EFE7D8", weave=0.0, slub=0.0, mottle=0.03, fold_amount=0.0, layers=[])
    st["chainlinks"] = dict(kind="brass", col=GOLD, patina=0.08, engrave=U.engrave_links(), density=0.6)
    st["boot"] = dict(kind="leather", col=LEATHER if coat() else LEATHER_D, layers=[
        U.lay_scuffs(0.14, 79)])
    st["boot_shaft"] = dict(col=LEATHER if coat() else LEATHER_D, weave=0.0, mottle=0.10, fold_amount=0.0, relief=0.4,
                            layers=[U.lay_scuffs(0.12, 81), U.lay_creases(6, 0.8, 83, 0.14),
                                    U.lay_sewn_seams((-0.5, 0.5), 0.72, 1.12)])
    st["boot_cuff"] = dict(kind="leather", col=LEATHER_L if coat() else LEATHER, layers=[
        U.lay_scuffs(0.12, 85), lay_braids([[(-1, 0.20), (1, 0.20)]], 0.026)])
    return st


# cloth that takes the dye (R of the mask) and silk that takes the second colour (G)
DYED = {"doublet", "pane", "cap", "band", "forearm", "skirt", "peplum", "hose"}
SILKED = {"silk", "lining", "purse"}

TITLES = {
    "v1a": "Szlachcic v1a - szmaragd + szampanski jedwab: jedna wielka bufa, bufiaste portki, skrzydla koronki",
    "v1b": "Szlachcic v1b - czern + szkarlatny jedwab: bufy w 2 pietrach, poly do kolan z klinami, buty z wywinieciem",
    "v3": "Szlachcic v3 - stonowany szmaragd: okragle rozety koronki, galony do stojki, wiekszy lancuch, zlote obraczki",
    "v2": "Szlachcic v2 - szmaragdowy aksamit + szampanski jedwab: bufy w 2 pietrach, skrzydla koronki, poly z klinami, "
          "lancuch z medalionem",
}


def outfit(body):
    hb = K.head_bvh(body)
    dub = doublet()
    fr = K.pose_frames(body, ("UpperTorso", "LeftUpperArm", "RightUpperArm"))
    print("  doublet: moved", K.push_out_body(dub[0].rows, fr, dub[0].weights,
                                              lambda q: Vector((-math.copysign(1, q.x), 0, 0)), reach=0.16, tol=0.01))
    sl = sleeves()
    arm_frames = {}
    for p in sl:
        sd = "Left" if "Left" in p.name else "Right"
        sx = 1.0 if sd == "Left" else -1.0
        if p.name.startswith("przedramie"):
            fr = K.pose_frames(body, (sd + "UpperArm", sd + "LowerArm", sd + "Hand"))
            print(f"  {p.name}: moved", K.push_out_body(
                p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.96, q.y, 0)).normalized(), reach=0.08,
                tol=0.01))
        elif p.name.startswith(("bufa", "bufk", "opask")):
            fr = arm_frames.setdefault(sd, K.pose_frames(body, ("UpperTorso", sd + "UpperArm", sd + "LowerArm")))
            K.push_out_body(p.rows, fr, p.weights, Vector((sx, 0, 0)), reach=0.14, tol=0.01, step=0.007)
        p.measure()
    hs = hose()
    for p in hs:
        if p.name == "nogawice_gora":
            continue
        sd = "Left" if "Left" in p.name else "Right"
        sx = 1.0 if sd == "Left" else -1.0
        fr = K.pose_frames(body, ("LowerTorso", sd + "UpperLeg", sd + "LowerLeg"))
        K.push_out_body(p.rows, fr, p.weights, lambda q, sx=sx: Vector((q.x - sx * 0.34, q.y, 0)).normalized(),
                        reach=0.12, tol=0.01)
    low = coat_skirt() if coat() else trunk_hose()
    if coat():
        fr = K.pose_frames(body, ("LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"))
        print("  poly: moved", K.push_out_body(low[0].rows, fr, low[0].weights,
                                               lambda q: Vector((q.x, q.y, 0)).normalized(), reach=0.2, tol=0.038))
    pcs = hs + sl + dub + low + lace_collar(hb) + belt()
    pcs += livery_chain(dub)
    pcs += rings(body)
    pcs += boots()
    return pcs


def mask_image(pcs, final):
    """The dye mask (1024): R = the main velvet, G = the silk; gold, lace, leather and slashes stay out: a texel counts
    by how near its hue is to the main colour against the gold and the silk."""
    pl = pal()
    img = np.zeros((ATLAS, ATLAS, 3), np.float32)

    def chroma(c):
        return c / np.maximum(c.sum(axis=-1, keepdims=True), 1e-3)
    ch = chroma(final)
    others = [P.hexf(c) for c in (GOLD, GOLD_L, GOLD_D, LACE)]

    def near(cs):
        return np.min([np.abs(ch - chroma(np.asarray(c, np.float32))).sum(-1) for c in cs], axis=0)
    dm, ds, do = near([P.hexf(pl[k]) for k in ("M", "MD", "ML")]), near([P.hexf(pl["S"]), P.hexf(pl["SD"])]), \
        near(others)
    for p in pcs:
        for rect, sty in ((p.rect, p.style), (p.rect_in, (p.double or {}).get("style"))):
            if rect is None or sty is None or (sty not in DYED and sty not in SILKED):
                continue
            x, y, w, h = [int(v) for v in rect]
            sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
            if sty in SILKED:
                img[sl][..., 1] = 1.0
                continue
            k = np.clip((np.minimum(ds[sl], do[sl]) - dm[sl]) * 12 + 0.5, 0, 1)
            img[sl][..., 0] = np.maximum(img[sl][..., 0], k)
            g = np.clip((np.minimum(dm[sl], do[sl]) - ds[sl]) * 12 + 0.5, 0, 1) * (1 - k)
            img[sl][..., 1] = np.maximum(img[sl][..., 1], g)
    return img


def recolour(final, mask, dye):
    """How a dye is applied: the texel's brightness against the base colour kept, the base colour replaced."""
    base, new = PALS[DYE], PALS[dye]
    out = final.copy()
    for ch, (a, b) in ((0, (base[0], new[0])), (1, (base[3], new[3]))):
        ca, cb = P.hexf(a), P.hexf(b)
        lum = final.mean(-1) / float(ca.mean())
        tint = np.clip(cb * lum[..., None], 0, 1)
        m = mask[..., ch:ch + 1]
        out = out * (1 - m) + tint * m
    return out


def clip_groups(report):
    out = {}
    for (pose, piece, part), n in report.items():
        d = out.setdefault(pose, {})
        k = piece.rsplit("_", 1)[0] + ">" + part
        d[k] = d.get(k, 0) + n
    return out


def build_variant(variant, templates, out, render=True, fast=False, check=True):
    global VARIANT, DYE
    VARIANT = variant
    DYE = "czern" if variant == "v1b" else "szmaragd"
    G.ROW_UNIFORM = True
    lclib.clear()
    body = cialo_b.build(templates)
    pcs = outfit(body)
    sty = styles()
    K.SLOT_PROPS.update({"linen": (0.82, 0.0, 0.0, 0.0), "silk": (0.45, 0.0, 0.0, 0.0),
                         "metal": (0.36, 0.85, 0.0, 0.0), "thread": (0.5, 0.4, 0.0, 0.0)})
    K.CFG.update({"bg": pal()["MD"], "glow": [], "neon": [],
                  "shadow_prefixes": ("lancuch_L", "lancuch_P", "klamra", "sakiewka", "rekaw", "medalion"),
                  "shadow_rims": (), "receivers": ("L1_Spodnia", "L2_Dublet"),
                  "title_roblox": f"Szlachcic {variant} - tylko mapy Roblox (kolor, normal, MR)"})
    for p in pcs:
        p.dens = sty[p.style].get("density", 1.0)
        if p.kind == "grid" and p.uvmode == "norm" and p.H > 4 * p.W:
            p.dens *= 0.4
    density = G.pack(pcs, ATLAS, mode="guillotine", pad=4, fill=0.05)
    inner = {p.share: p.rect_in for p in pcs if p.share and p.rect_in is not None}
    for p in pcs:  # G.pack shares only the outer rectangle
        if p.double and p.rect_in is None and p.share:
            p.rect_in = inner.get(p.share)
    print(f"[{variant}] pieces {len(pcs)}  texel density {density:.1f} px/stud")
    albedo, height = K.paint_atlas(pcs, sty, density)
    albedo_img = K.to_image("sz_albedo", albedo)
    ao_img = bpy.data.images.new("sz_ao", ATLAS, ATLAS, alpha=False)
    ao_img.colorspace_settings.name = "Non-Color"
    mr_img = bpy.data.images.new("sz_mr", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    em_img = bpy.data.images.new("sz_em", K.PROP_SIZE, K.PROP_SIZE, alpha=False)
    os.makedirs(out, exist_ok=True)

    def path(n):
        return os.path.join(out, f"{variant}_{n}")

    def save(n, arr):
        Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB").save(path(n))
        return path(n)
    nrm_img = bpy.data.images.load(save("normal.png", K.normal_map(height)))
    nrm_img.colorspace_settings.name = "Non-Color"
    layers = {}
    for p in pcs:
        layers.setdefault(p.layer, []).append(p)
    mats = K.make_layer_materials(sorted(layers), albedo_img, mr_img, em_img, ao_img, nrm_img)
    objs, tris = [], {}
    for ln in sorted(layers):
        ob, t = G.make_object(ln, layers[ln], ATLAS, K.SLOTS, [mats[ln]], body.arm)
        objs.append(ob)
        tris[ln] = t
    total = sum(tris.values())
    print(f"[{variant}] triangles {tris}  total {total}")
    mr, _ = K.property_maps(pcs, objs)
    mr_new = bpy.data.images.load(save("mr.png", mr))
    mr_new.colorspace_settings.name = "Non-Color"
    clip = K.check_clipping(body, objs) if check else {}
    K.bake_ao(objs, ao_img, 12 if fast else 32)
    ao = K.read_image(ao_img)[..., 0]
    ao = np.where(ao < 0.999, ao, 1.0)
    shade = 0.62 + 0.38 * np.clip(K.blur(ao, 1.6), 0, 1) ** 0.85
    for p in pcs:  # linings and lace: light AO only, or they go grey
        for rect, s_ in ((p.rect, p.style), (p.rect_in, (p.double or {}).get("style"))):
            if rect is not None and s_ in ("lining", "lace", "lace_in", "lace_cuff", "silk"):
                x, y, w, h = [int(v) for v in rect]
                sl = (slice(max(0, y - 4), y + h + 4), slice(max(0, x - 4), x + w + 4))
                shade[sl] = 0.80 + 0.20 * np.clip(K.blur(ao, 2.5)[sl], 0, 1)
    final = albedo * shade[..., None] * (1 - K.contact_shadows(pcs, objs, density))[..., None]
    apath = save("atlas.png", final)
    mask = mask_image(pcs, np.clip(final, 0, 1))
    save("maska.png", mask)

    def use_atlas(p_):
        img = bpy.data.images.load(p_, check_existing=False)
        for m in mats.values():
            for n in list(m.node_tree.nodes):
                if n.type != "TEX_IMAGE" or n.image is None:
                    continue
                if n.image is ao_img:
                    m.node_tree.nodes.remove(n)
                elif n.image is mr_img:
                    n.image = mr_new
                elif n.get("albedo") or n.image is albedo_img:
                    n["albedo"] = 1
                    n.image = img
    use_atlas(apath)
    glb = path("szlachcic.glb")
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in body.parts.items():
        ob.select_set(name != "Head")
    for ob in objs + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    rects = {r_ for p in pcs for r_ in (p.rect, p.rect_in) if r_ is not None}
    res = {"tris": tris, "total": total, "density": density, "pieces": [p.name for p in pcs],
           "atlas_use": round(sum(r_[2] * r_[3] for r_ in rects) / ATLAS ** 2, 3),
           "widths": K.silhouette_widths(objs), "widths_trunk": U.trunk_widths(objs), "clip": sum(clip.values()),
           "clip_by_pose": {q: sum(v for k, v in clip.items() if k[0] == q) for q in ("rest", "walk", "run")},
           "clip_groups": clip_groups(clip)}
    print(res["clip_by_pose"], res["clip_groups"], res["widths"])
    if not render:
        return res
    look = os.environ.get("SZ_LOOK")
    if look:
        quick(look.split(","), body, out, path)
        return res
    K.sheet_render(body, out, f"{variant}_widoki.png", TITLES.get(variant, f"Szlachcic {variant}"))
    K.closeup_render(out, f"{variant}_zblizenie.png", dist=6.6, tgt=Vector((0, -0.2, 1.30)))
    K.closeup_render(out, f"{variant}_zblizenie_tyl.png", 156.0, Vector((0, 0.2, 1.20)), 7.2)
    K.player_render(body, out, f"{variant}_kamera_gracza.png", 160.0,
                    "kamera gracza: zza plecow, 35 st., 35 studow, chod")
    K.player_render(body, out, f"{variant}_kamera_przod.png", -30.0, "kamera gracza: z przodu, 35 st., 35 studow, chod")
    if variant not in ("v1a", "v1b"):
        sliders_render(body, out, path("suwaki.png"))
        dyes_render(body, out, path("barwienia.png"), final, mask, use_atlas, save)
        use_atlas(apath)
    K.roblox_render(body, out, mats, f"{variant}_roblox_mapy.png")
    return res


def strip(shots, title, dst):
    w, h = shots[0].size
    im = Image.new("RGB", (w * len(shots), h + 34), (34, 38, 48))
    for i, s in enumerate(shots):
        im.paste(s, (i * w, 34))
    ImageDraw.Draw(im).text((10, 10), title, fill=(230, 226, 214))
    im.save(dst)


def ortho():
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 340, 500
    sc.cycles.samples = 28
    cam = sc.camera
    cam.data.type = "ORTHO"
    cam.data.sensor_fit = "AUTO"
    cam.data.ortho_scale = 6.6
    return cam


def sliders_render(body, out, dst):
    """Body sliders: width 1.1, depth 1.2 on the body and the clothes, the head unscaled (its own slider)."""
    cam = ortho()
    head = body.parts["Head"]
    old = [v.co.copy() for v in head.data.vertices]
    mw = head.matrix_world.copy()
    inv = mw.inverted()
    for v in head.data.vertices:
        q = mw @ v.co
        v.co = inv @ Vector((q.x / 1.1, q.y / 1.2, q.z))
    body.arm.scale = (1.1, 1.2, 1.0)
    shots = []
    for pose, view in (("rest", "front"), ("rest", "side"), ("rest", "back"), ("walk", "three")):
        K.set_pose(body, pose)
        shots.append(K.label(K.shoot(cam, view, os.path.join(out, "_t.png")), f"{pose} {view}"))
    strip(shots, "suwaki ciala: szerokosc 1.1, glebokosc 1.2", dst)
    body.arm.scale = (1, 1, 1)
    for v, c in zip(head.data.vertices, old):
        v.co = c
    K.set_pose(body, "rest")


def dyes_render(body, out, dst, final, mask, use_atlas, save):
    cam = ortho()
    shots = []
    for dye in PALS:
        p_ = save("_dye.png", recolour(np.clip(final, 0, 1), mask, dye))
        use_atlas(p_)
        shots.append(K.label(K.shoot(cam, "back", os.path.join(out, "_t.png")), dye + " tyl"))
        shots.append(K.label(K.shoot(cam, "three", os.path.join(out, "_t.png")), dye))
        os.remove(p_)
    strip(shots, "4 barwienia z maski (R = aksamit, G = jedwab)", dst)


def quick(looks, body, out, path):
    cam = K.setup_scene((500, 720), 14)
    for lk in looks:
        if lk == "player":
            K.player_render(body, out, os.path.basename(path("look_player.png")), 160.0)
            continue
        if lk in ("close", "closeback", "hand", "handr", "neck", "neckback", "chest"):
            a = {"close": (-38.0, Vector((0, -0.2, 1.3)), 6.4), "closeback": (156.0, Vector((0, 0.2, 1.2)), 7.0),
                 "hand": (62.0, Vector((0.96, 0.0, -0.10)), 2.0),
                 "handr": (-50.0, Vector((-0.96, -0.1, 0.05)), 2.2),
                 "neck": (-62.0, Vector((0, 0, 2.1)), 4.2), "neckback": (180.0, Vector((0, 0.2, 1.75)), 4.6),
                 "chest": (0.0, Vector((0, -0.3, 1.1)), 4.0)}[lk]
            K.closeup_render(out, os.path.basename(path(f"look_{lk}.png")), a[0], a[1], a[2])
            continue
        pose, view = lk.split(":") if ":" in lk else ("rest", lk)
        K.set_pose(body, pose)
        sc = bpy.context.scene
        sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = 500, 720, 14
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 6.4
        K.shoot(cam, view, path("_t.png")).save(path(f"look_{pose}_{view}.png"))
    K.set_pose(body, "rest")


LAYER_NAMES = {"L1_Spodnia": "nogawice, obcisle rekawy przedramion, koronkowe mankiety",
               "L2_Dublet": "dublet z galonem i brokatem oraz to, co wisi od pasa",
               "L3_Bufy": "rozcinane bufy: jedwabny balon, aksamitne panele, opaski z perlami",
               "L4_Kolnierz": "koronkowe skrzydla z okraglymi rozetami i stojka",
               "L5_Pas": "pas z klamra i cwiekami, sakiewka, rekawiczki",
               "L6_Ozdoby": "lancuch z medalionem (przod i tyl), pierscienie",
               "L7_Buty": "buty ze sprzaczka"}


def measurements(variant, r):
    return {
        "rzecz": "postac.szlachcic", "wersja": variant, "cialo": "postac.cialo_b v3",
        "trojkaty_warstwy": r["tris"], "trojkaty_razem": r["total"], "limity": {"stroj": 11700, "warstwa": 4000},
        "w_limicie": r["total"] <= 11700 and max(r["tris"].values()) <= 4000, "warstwy": LAYER_NAMES,
        "materialy": ["aksamit (kolor glowny)", "jedwab (podszewka buf)", "koronka", "skora", "zloto + kamienie"],
        "akcesoria": ["koronkowy kolnierz", "lancuch z medalionem", "wisior na plecach", "pas z klamra", "sakiewka",
                      "rekawiczki", "3 pierscienie", "koronkowe mankiety", "sprzaczki butow"],
        "sztywne": [], "neon": [], "tekstury": {"atlas": 1024, "normal": 1024, "mr": 512, "maska": 1024,
                                              "wykorzystanie_atlasu": r["atlas_use"]},
        "gestosc_px_na_stud": round(r["density"], 1), "szerokosci_studs": r["widths"],
        "szerokosci_bez_rak_studs": r["widths_trunk"],
        "przebicia": {"metoda": "wierzcholki wewnatrz czesci ciala, 3 promienie, glebiej niz 0.012",
                      **r["clip_by_pose"], "grupy": r["clip_groups"]},
    }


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
    r = build_variant(a.variant, a.templates.rstrip("/") + "/", a.out, not a.no_render, a.fast, not a.no_check)
    with open(os.path.join(a.out, f"{a.variant}_pomiary.json"), "w", encoding="utf-8") as fh:
        json.dump(measurements(a.variant, r), fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
