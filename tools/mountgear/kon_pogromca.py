"""Barwy Pogromcy Smoka (postac.kon_zbroja, mountskin_dragonslayer): the horse of a knight who killed a dragon and
wears it. Signature: a cloak of real dragon scale over the croup, edged with the beast's own back spines, behind a
ruff of overlapping steel plates on the neck. Small things: a chamfron with one broken dragon horn, a war saddle with a
high cantle, a bedroll, a satchel, a coiled chain, two fangs on thongs. The house blue shows only as lining and fringe.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_pogromca.py --variant v11 --out DIR [--only sheet,close,...] [--fast]

Saddle, girth, stirrups and flank skirt come from kon_baza.py; here is only what makes this set its own."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import (BRASS, HIDE_D, P, STEEL_D, ZL, HorseSet, base_styles, flank_plate, lay_flute_mid, lay_rib, lay_tooled,  # noqa: E402
                      leather, run, steel)

NAVY, NAVY_L = "#1E2A44", "#2A3650"
BONE, BONE_D = "#D8CBAE", "#6E5C42"
GREENS = ("#0B231A", "#10291C", "#091C17", "#163222", "#0D261F")
LIP = "#7F9C88"  # the worn, polished lip of a scale: this bright only along its bottom edge, a third darker up the sides
MIX = (0.23, 0.22, 0.22, 0.17, 0.16)  # how often each scale variant is used
WORN = (3, 4)  # the scale variants with scuffs; about a third of all scales use them


# ---------------------------------------------------------------------------------------------------------- styles
def styles():
    cols, rim = GREENS, "#7E927C"
    st = base_styles(NAVY, NAVY_L, motif=lambda front: lay_tooled(front, wyvern, wyvern_lines))
    none = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0)
    for i, c in enumerate(cols):
        st["scale%d" % i] = dict(none, col=c, mottle=0.16, layers=[lay_scale(LIP, i, worn=i in WORN)])
    st["scale_crack"] = dict(none, col=cols[1], mottle=0.16, layers=[lay_scale(LIP, 8), lay_crack()])
    st["scale_burnt"] = dict(none, col=cols[2], mottle=0.16, layers=[lay_scale("#6F7466", 9), lay_char()])
    st["hide"] = dict(kind="cloth", col="#1E352B", weave=0.0, mottle=0.2, fold_amount=0.0, edge_light=0.0, layers=[])
    st["spine"] = dict(kind="cloth", col="#3A3A32", weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#22261F"), (0.25, "#3D4234"), (0.6, "#8C8062"), (1, "#E2D6B8")]), L.lay_ridges(7, 4, 0.26, 4)])
    st["tusk"] = dict(none, col="#8A8066", mottle=0.12, layers=[  # the wings' long spines: pale, to tell from the riders
        L.lay_grad([(0, "#4A4636"), (0.10, "#9A8E6E"), (0.35, "#D8CBA8"), (1, "#F4ECD8")]), L.lay_ridges(7, 4, 0.12, 4)])
    st["horn"] = dict(kind="cloth", col="#4A4034", weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#1E1A16"), (0.3, "#4A3E30"), (0.75, "#8A7759"), (1, "#C2AF8A")]),
        L.lay_ridges(13, 8, 0.42, 5)])
    st["break"] = dict(kind="cloth", col="#E4D8BC", weave=0.0, mottle=0.25, fold_amount=0.0, edge_light=0.0,
                       layers=[L.lay_ridges(3, 5, 0.3, 9)])
    st["fang"] = dict(kind="cloth", col=BONE, weave=0.0, mottle=0.08, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#7C6848"), (0.25, "#BBA67C"), (1, "#EFE6CF")]), L.lay_ridges(4, 6, 0.18, 5)])
    inlay = dict(cols=cols[:3], rim=rim)
    for i in range(6):
        st["lame%d" % i] = steel(3 + i, soot=[(-0.55, 0.3, 0.30, 0.9)] if i in (1, 2) else (), dents=5,
                                 rivets=dict(where="bottom", offset=0.055), layers=[lay_flute_mid()])
    st["clamp"] = steel(10, dents=1, wear=12, rivets=dict(where="edges", offset=0.05, spacing=0.12))
    st["wingback"] = steel(9, dents=3, wear=14, col=STEEL_D)
    st["chamfron"] = steel(11, soot=[(0.70, 0.40, 0.30, 0.9)], dents=8, wear=40, dens=1.4,
                           rivets=dict(where="edges", offset=0.045, spacing=0.12), layers=[lay_flute_mid(0.05)])
    st["eye"] = steel(12, dents=0, wear=6)
    st["poll"] = steel(13, dents=3, rivets=dict(where="bottom", offset=0.045))
    st["collar"] = steel(14, dents=1, wear=8, rivets=dict(where="bottom", offset=0.04, spacing=0.08))
    for i in range(3):  # breastplate, from the throat down
        st["breast%d" % i] = steel(50 + i, soot=[((0.75, 0.35, 0.22, 0.6), (-0.6, 0.2, 0.22, 0.6), (0.45, 0.3, 0.2, 0.55))[i]],
                                   dents=4, wear=26, rivets=dict(where="bottom", offset=0.05), layers=[
                                       lay_flute_mid(0.05)] + ([L.lay_scales(L.box_region(-0.62, 0.62, 0.26, 0.80, 0.08), 0.14,
                                                                             0.11, seed=3, **inlay)] if i == 0 else []))
    st["shoulder"] = steel(16, dents=3, layers=[lay_fan()], rivets=dict(where="bottom", offset=0.05))
    st["cantle"] = steel(18, dents=5, wear=30, rivets=dict(where="top", offset=0.05, spacing=0.10, col=BRASS),
                         layers=[L.lay_scales(L.box_region(-0.72, 0.72, 0.22, 0.74, 0.07), 0.13, 0.10, seed=7, **inlay)])
    st["guard"] = flank_plate(L.lay_scales(lambda cv: np.full_like(cv.su, 9.0), 0.14, 0.11, seed=9, **inlay), "box",
                              lay_rib(), soot=[(-0.35, 0.3, 0.22, 0.55)], dents=4, wear=26)
    st["bag"] = leather("#5E4027", 5, rub=0.5)
    st["thong"] = dict(kind="leather", col=HIDE_D, layers=[])
    st["roll"] = dict(kind="cloth", col="#6A5C49", weave=0.05, weave_period=0.05, mottle=0.12, slub=0.05, fold_amount=0.3,
                      layers=[ZL.lay_wool_folds(0.12, 0.12), ZL.lay_wear(0.2, 0.2), lay_roll_folds()])
    st["rollend"] = dict(kind="cloth", col="#6A5C49", weave=0.08, mottle=0.1, fold_amount=0.0, layers=[lay_spiral()])
    st["cap"] = dict(kind="brass", col="#7E6435", patina=0.7)
    return st


def spline(pts, n=60):
    """Catmull-Rom through rows of numbers."""
    p = np.array(pts, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for q in np.linspace(0, len(p) - 3 - 1e-6, n):
        i, t = int(q), q % 1
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


# the wyvern tooled into the flaps, facing the horse's head: its spine (x, y, half thickness), wing bones, legs
WY_BODY = spline([(0.03, 0.62, 0.006), (0.00, 0.40, 0.016), (0.09, 0.19, 0.026), (0.25, 0.15, 0.042), (0.42, 0.27, 0.072),
                  (0.58, 0.40, 0.078), (0.69, 0.55, 0.054), (0.71, 0.73, 0.042), (0.80, 0.83, 0.044)])
WY_WING = ((0.44, 0.98), (0.21, 0.93), (0.10, 0.70), (0.27, 0.46))
WY_ROOT = (0.57, 0.46)


def wyvern(d, at):
    xy, r = WY_BODY[:, :2], WY_BODY[:, 2]
    for (x, y), k in zip(xy, r):
        a, b = at(x, y)
        k *= at.s
        d.ellipse((a - k, b - k, a + k, b + k), fill=255)
    fill = lambda *q: d.polygon([at(*p) for p in q], fill=255)  # noqa: E731
    fill((0.755, 0.86), (0.80, 0.92), (0.88, 0.89), (1.00, 0.83), (0.985, 0.785), (0.90, 0.80), (0.965, 0.72), (0.93, 0.695),
         (0.82, 0.76))  # head, jaws open
    fill((0.80, 0.90), (0.70, 1.00), (0.75, 0.85))  # horn
    fill((0.03, 0.58), (-0.03, 0.66), (0.04, 0.76), (0.08, 0.63))  # the spade of the tail
    w = [WY_ROOT, WY_WING[0]]  # wing: the membrane sags between its bones
    for p, q in zip(WY_WING, WY_WING[1:]):
        c = (np.array(p) + q) / 2 * 0.76 + np.array(WY_ROOT) * 0.24
        w += [tuple(c), q]
    fill(*w, (0.45, 0.36))
    for hip, knee, foot in (((0.60, 0.36), (0.70, 0.24), (0.66, 0.08)), ((0.40, 0.24), (0.50, 0.14), (0.44, 0.00))):
        d.line([at(*hip), at(*knee), at(*foot)], fill=255, width=int(0.052 * at.s), joint="curve")
        for t in (-0.05, 0.02, 0.08):
            d.line([at(*foot), at(foot[0] + t, foot[1] - 0.05)], fill=255, width=int(0.026 * at.s))


def wyvern_lines(d, at):
    w = int(0.013 * at.s)
    for p in WY_WING[:3]:
        d.line([at(*WY_ROOT), at(*p)], fill=255, width=w)
    d.line([at(*p) for p in ((0.45, 0.36), (0.53, 0.44), (0.585, 0.52))], fill=255, width=w)
    for i in range(10, 52, 4):  # the belly plates and the scale
        x, y, r = WY_BODY[i]
        t = unit(WY_BODY[i + 1, :2] - WY_BODY[i - 1, :2])
        n = np.array([t[1], -t[0]])
        d.line([at(x + n[0] * r * k + t[0] * 0.02 * (1 - k), y + n[1] * r * k + t[1] * 0.02 * (1 - k)) for k in (1.0, 0.4, -0.1)],
               fill=255, width=w)
    a, b = at(0.855, 0.845)
    d.ellipse((a - w * 0.9, b - w * 0.9, a + w * 0.9, b + w * 0.9), fill=255)


def lay_scale(rim, seed, worn=False):
    """One big scale (V 0 = the free lip .. 1 the root under its neighbour): bottle green, darkest at the root, one
    growth step, and a hard lip round the free edge: bright only along the bottom, where scales rub, dim up the sides.
    `worn` scales are scuffed to pale horn on the bulge. No keel: a line down the middle reads as a leaf."""
    def f(cv):
        r = np.random.default_rng(seed + 90)
        x, b = np.abs(cv.U * 2 - 1), cv.V
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.03), np.random.default_rng(seed + 40))
        gr = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.012), np.random.default_rng(seed + 7))
        cv.mul((1.45 - 1.05 * smooth(0.15, 0.70, b)) * (0.92 + 0.16 * gr))
        cv.mul(1 + 0.25 * np.exp(-((x - 0.1) / 0.45) ** 2) * np.exp(-((b - 0.34) / 0.13) ** 2))  # the bulge
        d = np.minimum((1 - x) * 0.9, b * 1.5) - 0.02 * n  # 0 at the free edge
        g = np.exp(-((d - 0.24) / 0.030) ** 2)
        cv.mul(1 - 0.30 * g)
        cv.hgt = cv.hgt - 0.5 * g
        lip = (1 - smooth(0.06, 0.105, d)) * (1 - smooth(0.50, 0.78, b))
        cv.mul(1 - 0.35 * np.exp(-((d - 0.135) / 0.022) ** 2))  # shade under the lip
        low = (1 - smooth(0.05, 0.11, b)) * smooth(0.95, 0.70, x)  # the bottom edge
        k = lip * np.clip(0.45 + 0.45 * n + 0.35 * low, 0, 1)
        side = P.hexf(rim) * 0.66
        cv.img = L.mix(cv.img, side, k)
        cv.img = L.mix(cv.img, rim, lip * low * np.clip(0.75 + 0.6 * n, 0, 1))
        cv.hgt = cv.hgt + 0.7 * lip
        if worn:
            for _ in range(7):  # short scuffs, all the way a branch or a boot would drag: down the scale
                u0, v0, ln, w = r.uniform(0.2, 0.8), r.uniform(0.12, 0.42), r.uniform(0.05, 0.16), r.uniform(0.008, 0.02)
                t = cv.U - u0 - (cv.V - v0) * r.uniform(-0.5, 0.5)
                m = np.exp(-(t / w) ** 2) * np.exp(-((cv.V - v0) / ln) ** 2)
                cv.img = L.mix(cv.img, side * 1.05, m * 0.7)
            m = np.exp(-((b - 0.16) / 0.10) ** 2) * (1 - x ** 2) * smooth(0.48, 0.66, gr)
            cv.img = L.mix(cv.img, side, m * 0.8)
    return f


def lay_crack():
    """A split scale: a dark forked crack from the lip up, its edges pale."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.03), np.random.default_rng(12)) * 0.5
        for x0, k, top in ((0.36, 0.20, 0.62), (0.44, -0.42, 0.36)):
            d = cv.U - x0 - k * (cv.V - 0.12) - 0.05 * n
            on = 1 - smooth(top - 0.08, top, cv.V)
            cv.img = L.mix(cv.img, "#A9B49E", on * np.exp(-((np.abs(d) - 0.035) / 0.014) ** 2) * 0.7)
            cv.img = L.mix(cv.img, "#050807", on * np.exp(-(d / 0.018) ** 2))
            cv.hgt = cv.hgt - 1.2 * on * np.exp(-(d / 0.02) ** 2)
    return f


def lay_char():
    """A scale scorched by its own fire: a black dull lip, ash-grey flakes above it."""
    def f(cv):
        r = np.random.default_rng(21)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.05), r)
        m = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.014), r)
        k = 1 - smooth(0.25, 0.60, cv.V + 0.12 * n)
        cv.img = L.mix(cv.img, "#0C0A08", k * 0.93)
        cv.img = L.mix(cv.img, "#5A554B", np.exp(-((k - 0.5) / 0.2) ** 2) * (m > 0.55) * 0.6)
    return f


def lay_fan(n=5):
    """Flutes fanning over a plate from its lower inner corner."""
    def f(cv):
        x, y = cv.su / cv.W, cv.sv / cv.H
        a = np.arctan2(y + 0.35, x + 0.02) / math.pi * n * 2.2
        g = np.abs(a - np.round(a))
        k = np.exp(-(g / 0.07) ** 2) * smooth(0.08, 0.25, y) * (1 - smooth(0.70, 0.88, y))
        lit = np.exp(-((g - 0.13) / 0.06) ** 2) * smooth(0.08, 0.25, y) * (1 - smooth(0.70, 0.88, y))
        cv.mul((1 - 0.28 * k) * (1 + 0.14 * lit))
        cv.hgt = cv.hgt - 0.35 * k
    return f


def lay_spiral(turns=3.6):
    """The end of a rolled blanket: layers wound round each other, a dark gap between them, pale cut edges."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), np.random.default_rng(91))
        q = (1 - cv.V) * turns + cv.U + 0.10 * n
        t = np.modf(q + 5)[0]
        g = np.exp(-(np.minimum(t, 1 - t) / 0.15) ** 2)
        cv.img = L.mix(cv.img, "#93826A", (1 - g) * np.clip(0.55 + 0.4 * n, 0, 0.9))
        cv.img = L.mix(cv.img, "#241C15", g * 0.85)
        cv.mul(1 - 0.35 * smooth(0.75, 1.0, cv.V))
        cv.hgt = cv.hgt + 1.3 * (1 - g)
    return f


def lay_roll_folds(straps=(0.25, 0.75), turn=0.0):
    """A blanket pulled together by two straps: creases that run out from under each strap and die away, sag folds across the
    middle, the free edge of the cloth along the roll. (U goes round, V along.)"""
    def f(cv):
        r = np.random.default_rng(47)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), r)
        h = np.zeros_like(cv.U)
        for v in straps:
            d = np.abs(cv.V - v)
            cv.mul(1 - 0.38 * np.exp(-((d - 0.035) / 0.030) ** 2))  # shade beside the strap
            for i in range(7):
                u, ln, w = (i + r.uniform(0.2, 0.8)) / 7, r.uniform(0.07, 0.17), r.uniform(0.014, 0.024)
                x = cv.U - u - (cv.V - v) * r.uniform(-0.35, 0.35)
                x = x - np.round(x)
                k = np.exp(-(d / ln) ** 2)
                h += k * (np.exp(-((x - w * 1.5) / w) ** 2) * 0.8 - np.exp(-(x / w) ** 2))
        for i in range(3):  # long soft folds
            v, u, a = r.uniform(0.05, 0.95), r.uniform(0, 1), r.uniform(-0.12, 0.12)
            x = cv.V - v - a * np.sin((cv.U - u) * 2 * math.pi) - 0.015 * n
            h += 0.55 * np.exp(-((x - 0.02) / 0.016) ** 2) - 0.7 * np.exp(-(x / 0.012) ** 2)
        cv.mul(1 + 0.24 * np.clip(h, -1, 0.8))
        x = cv.U - turn - 0.012 * n  # the free edge: a pale hem over a dark line
        x = x - np.round(x)
        cv.img = L.mix(cv.img, "#93826A", np.exp(-((x - 0.022) / 0.012) ** 2) * 0.7)
        cv.mul(1 - 0.6 * np.exp(-(x / 0.008) ** 2))
        cv.hgt = cv.hgt + 0.7 * h
    return f


# ---------------------------------------------------------------------------------------------------------- the set
class Dragonslayer(HorseSet):
    def add_scale(self, i, p, n, d, w, ln, lift, bind, part, k=None, chip=0.0):
        """A big scale, broad as a shield: root at p, blunt tip along d. The last row turns under the tip: a thick edge
        that catches light. `chip` breaks one corner off."""
        n = unit(n)
        d = unit(d - n * (d @ n))
        s = np.cross(n, d)
        rows = []
        f = min(1.0, ln / 0.41)  # small scales are flatter
        prof = ((0.98, 0.27, -0.050, 0.0), (1.0, 0.30, 0.0, 0.022), (0.74, 0.47, 0.012, 0.045), (0.30, 0.52, 0.0, 0.055),
                (-0.42, 0.50, -0.03, 0.02))
        for a, hw, h, kh in prof if ln > 0.25 else (prof[0], prof[1], prof[3], prof[4]):
            h, kh = h * f, kh * f * f
            c = p + d * ln * a + n * (lift * (a + 0.12) + h)
            cut = d * ln * chip * (a > 0.7) * (1 if a > 0.8 else 0.4)
            rows.append([c - s * w * hw - cut, c + n * kh - cut * 0.45, c + s * w * hw])
        k = "scale%d" % (i % 5) if k is None else k if isinstance(k, str) else "scale%d" % k
        self.st.grid(f"scale{i}", np.array(rows), "scale", k, bind, part, uv="norm", share=k, inside=p - n * 3, dens=3.0)

    def spine_blade(self, i, p, n, back, h, w, bind, part, th=0.05, hook=0.55, style="spine"):
        """One back spine: a flat hooked blade, thick at the root."""
        n, b = unit(n), None
        b = unit(back - n * (back @ n))
        s = np.cross(n, b)
        rows = []
        for a, ww, tt in ((-0.04 if style == "tusk" else -0.10, 1.0, 1.25), (0.22, 0.86, 1.0), (0.62, 0.50, 0.7), (0.90, 0.20, 0.4)):
            c = p + n * h * a + b * h * hook * a * a
            e = c - b * w * ww * 0.5
            # three-sided: a sharp outer edge, a flat inner one
            rows.append([e, c + b * w * ww * 0.42 + s * th * tt, c + b * w * ww * 0.42 - s * th * tt])
        tip = p + n * h * 1.02 + b * h * hook * 1.12
        self.st.grid(f"spine{i}", np.array(rows), "bone", style, bind, part, closed=True, uv="norm", share=style,
                     inside=p + n * h * 0.3, caps=(None, tip), dens=1.6)

    def cloak(self):
        st, r = self.st, np.random.default_rng(5)
        vs = np.concatenate([[0.0], np.linspace(0.12, 1.0, 7)])
        ts = np.linspace(-1, 1, 13)
        P0, N = self.cr(vs[:, None], ts[None, :], 0.018)
        st.plate("hide", P0, "hide", "hide", self.b_croup, "Plaszcz", N, thick=0.02, dens=0.35, uv="norm")
        # scales: rows across, laid from the tail forward, so every row covers the roots of the one behind it
        i = 0
        nrow = 11
        for j in range(nrow):
            v = 0.965 - j * (0.90 / nrow)
            c, _ = self.cr(v, np.linspace(-1, 1, 41))
            arc = np.linalg.norm(np.diff(c, axis=0), axis=1).sum()
            n = 9 + j % 2  # one count all the way down: an even stagger leaves no gaps between the tips
            for q in range(n):
                t = -1 + 2 * (q + 0.5) / n
                if v < 0.12 and abs(t) < 0.42 or v < 0.25 and 0.45 < t < 0.85:  # under the roll, behind the satchel
                    continue
                if abs(t) < 0.5 / n:
                    continue
                t += r.uniform(-0.006, 0.006)
                # a long cape rests here (z 0.9-1.7, |x| to 1.0): the scales lie flatter under it
                low = smooth(0.78, 1.00, z0 := self.cr(v, t)[0][2]) * smooth(1.95, 1.72, z0) * smooth(1.2, 0.95, abs(self.cr(v, t)[0][0]))
                pt, nn = self.cr(v, t, 0.05 - 0.03 * low)
                e = 0.03
                a, _ = self.cr(min(v + e, 1), t)
                b2, _ = self.cr(max(v - e, 0), t)
                dv = unit(a - b2)
                a, _ = self.cr(v, t + 0.03 * np.sign(t))
                b2, _ = self.cr(v, t - 0.03 * np.sign(t))
                dt = unit(a - b2)
                d = unit(dv + dt * (0.15 + 0.85 * abs(t)))
                big = 1.12 - 0.22 * abs(t)
                self.add_scale(i, pt, nn, d, 1.24 * arc / n * r.uniform(0.97, 1.05), 0.435 * big * r.uniform(0.96, 1.08),
                               0.085 - 0.075 * low, self.rigid(pt, self.croup_skin), "Plaszcz", HURT.get((j, q), int(r.choice(5, p=MIX))),
                               chip=0.55 if HURT.get((j, q)) == "scale_crack" else 0.0)
                i += 1
        # hem: a last row of longer scales hanging over the lining
        self.n_scale = i
        for sd in (-1, 1):
            for v in np.linspace(0.05, 0.93, 11):
                pt, nn = self.cr(v, sd * 0.93, 0.06)
                a, _ = self.cr(v, sd * 1.0)
                b2, _ = self.cr(v, sd * 0.9)
                a3, _ = self.cr(min(v + 0.03, 1), sd * 0.95)
                b3, _ = self.cr(max(v - 0.03, 0), sd * 0.95)
                self.add_scale(i, pt, nn, unit(a - b2) + unit(a3 - b3) * 0.45, 0.38, 0.30, 0.06,
                               self.rigid(pt, self.croup_skin), "Plaszcz", int(r.choice(5, p=MIX)))
                i += 1

    def spines(self):
        r, r2 = np.random.default_rng(9), np.random.default_rng(31)
        # the ridge down the croup. A long cape lies here: 0.7 studs over the hide behind the roll, 0.2 at its hem:
        # the spines lie back under it, the lower the nearer the hem
        for k, (v, h, up) in enumerate(((0.34, 0.36, 0.75), (0.42, 0.36, 0.62), (0.50, 0.34, 0.50), (0.58, 0.30, 0.38),
                                        (0.66, 0.26, 0.26), (0.74, 0.24, 0.20), (0.82, 0.22, 0.18))):
            p, n = self.cr(v, 0.0, 0.03)
            a, _ = self.cr(min(v + 0.03, 1), 0.0)
            back = unit(a - self.cr(v - 0.03, 0.0)[0])
            ax = unit(n * up + back * (1 - up * 0.6))
            self.spine_blade(k, p, ax, back - n * 0.2, h, 0.24 * (0.7 + h), self.rigid(p, self.croup_skin), "Kolce", 0.05,
                             0.35)
        # the edge: spines stand out along the hem, uneven, longest at the hip
        k = 10
        for sd in (-1, 1):
            for q, v in enumerate(np.linspace(0.36, 0.95, 8)):
                v = v + r.uniform(-0.015, 0.015)
                p, n = self.cr(v, sd * 0.80, 0.07)
                a, _ = self.cr(v, sd * 0.9)
                down = unit(a - self.cr(v, sd * 0.7)[0])
                bk = unit(self.cr(min(v + .03, 1), sd * .8)[0] - self.cr(v - .03, sd * .8)[0])
                h = (0.42 + 0.24 * math.sin(math.pi * v) ** 1.5) * r.uniform(0.85, 1.15)
                # a beast's spines, not a comb: long and short ones by turns, each with a lean of its own, fanned from
                # the saddle (forward) to the tail (back)
                h *= 1 + (0.17 if (q + (sd > 0)) % 2 else -0.17) + r2.uniform(-0.05, 0.05)
                fan = bk * ((q - 3.5) * 0.085 + r2.uniform(-0.12, 0.12)) + V(0, r2.uniform(-0.15, 0.17), 0)
                # they stand out sideways, past the edge of a long cape, and only then hook back
                out, side = unit(n * 0.5 + V(sd * 0.95, 0.12, 0) + fan), bk * 0.8 + down * 0.35
                e = abs(out[0]) * 1.02 + sd * unit(side - out * (side @ out))[0] * 0.55 * 1.12
                h = min(h, (r2.uniform(1.72, 1.79) - abs(p[0])) / e)  # the whole set stays within 3.6 studs
                self.spine_blade(k, p, out, side, h, 0.20 * (0.70 + h),
                                 self.rigid(p, self.croup_skin), "Kolce", 0.045)
                k += 1

    def lining(self):
        # one run a side: along the flank from the saddle to the hip, round the corner and up the back edge
        for sd in (-1, 1):
            v = np.concatenate([np.linspace(0.03, 1.0, 22), np.full(7, 1.0)])
            t = np.concatenate([np.full(22, 0.90), np.linspace(0.84, 0.26, 7)]) * sd
            p, n = self.cr(v, t, 0.02)
            a = self.cr(v, t + 0.05 * sd)[0] - self.cr(v, t - 0.05 * sd)[0]
            b = self.cr(np.minimum(v, 1), t)[0] - self.cr(v - 0.05, t)[0]
            k = np.concatenate([np.zeros(18), np.linspace(0, 1, 11)])[:, None]
            out = unit(unit(a) * (1 - k) + unit(b) * k)
            shift = np.concatenate([np.full(22, 0.10), np.linspace(0.06, -0.02, 7)])[:, None]
            self.hem(f"hem{sd}", p + out * shift, n, out, self.b_croup, "Podszycie", 0.30, 0.06, 9, 3 + sd, 0.22)

    # the ruff's wings by plate: tip of the lower edge (x, y, z); its spines from the lower corner up: how far out the tip
    # goes (|x|, never past 1.8: the whole set stays within 3.6 studs), the angle above level, the hook
    WINGS = {1: ((1.13, 3.76, -2.00), ((1.78, 7, 0.36),)),
             2: ((1.14, 4.00, -1.98), ((1.79, 13, 0.36), (1.77, 25, 0.34))),
             3: ((1.04, 4.33, -2.02), ((1.70, 33, 0.32), (1.44, 48, 0.28)))}

    @staticmethod
    def thigh(k, t):
        """The two lowest plates are cut back at the flanks, over the rider's thighs: 0.19 studs along the neck, and
        they lie closer to it there."""
        return (0.11 if k < 2 else 0.0) * smooth(0.27, 0.45, np.abs(t))

    def spike(self, i, root, out, up, h, bind, part):
        """A long spine set in a socket: a riveted iron ferrule grips it where it leaves the edge of the plate."""
        a = unit(out)
        b = unit(up - a * (up @ a))
        s = np.cross(a, b)
        w, th, hook = 0.24, 0.045, i[2]
        self.spine_blade(i[0], root, a, b, h, w, bind, part, th, hook, "tusk")
        rows = []
        for o, k in ((-0.11, 0.86), (0.075, 1.0)):
            c = root + a * o + b * hook * h * max(o / h, 0) ** 2
            rows.append([c + b * math.cos(t) * 0.145 * k + s * math.sin(t) * 0.082 * k
                         for t in np.linspace(0, 2 * math.pi, 6)[:-1]])
        self.st.grid(f"socket{i[0]}", np.array(rows), "plate", "clamp", bind, part, closed=True, inside=root, share="clamp",
                     caps=(root - a * 0.15, None))
        for f in (-1, 1):  # the rivet, front and back
            c = root - a * 0.005 + s * f * 0.062
            v = [c + (a * x + b * y) * 0.042 for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1))] + [c + s * f * 0.034]
            self.st.solid(f"rivet{i[0]}{f}", v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "nail", "nail", bind, part,
                          inside=root - s * f * 0.2, share="rivet")

    def crinet(self):
        """Six plates round the crest. The three that a rider's back does not hide end in wings: they leave the neck at
        about 60 degrees, turn outward and forward (in front of the knees and hands), narrow to a rounded end in a rolled rim
        and carry the beast's spines. A wing is sheet metal: front, back 0.05 behind it, nothing thicker but the sockets."""
        st = self.st
        n = 6
        r = np.random.default_rng(2)
        for k in range(n):
            s0 = 0.06 + k * 0.152
            s1 = s0 + 0.225
            wing = self.WINGS.get(k)
            wd = 0.60 if k == 0 else 0.80 - 0.10 * k / n
            ts = np.linspace(-1, 1, 15)
            cusp = 0.045 * (1 - np.abs(ts) ** 1.5) - 0.03 * np.abs(ts) ** 2
            rows, nn = [], []
            for a, off in ((0.0, 0.15), (0.35, 0.095), (1.0, 0.055)):
                s = s0 + (s1 - s0) * a - cusp * (1 - a) * 1.2
                if not wing:
                    p, q = self.nk(s + self.thigh(k, ts * wd) * (1 - a), ts * wd, off - 0.6 * self.thigh(k, ts * wd) * (1 - a))
                else:  # 11 points on the neck, then 4 a side down the wing
                    core = np.linspace(-0.62, 0.62, 11)
                    p, q = self.nk(np.interp(core, ts, s) + self.thigh(k, core) * (1 - a), core,
                                   off + 0.03 * np.abs(core / 0.62) ** 2 - 0.6 * self.thigh(k, core) * (1 - a))
                    up = (self.nk(s1, 0.0)[0] - self.nk(s0, 0.0)[0]) * a
                    sides = []
                    for e, sd in ((0, -1), (-1, 1)):
                        tip = np.array(wing[0]) * [sd, 1, 1] + up * (0.12 + 0.62 * a) + V((0.02 - 0.12 * a) * sd, 0, 0)
                        t0 = unit(p[e] - p[e + (1 if e == 0 else -1)])
                        ln = np.linalg.norm(tip - p[e])
                        t1 = unit(V(sd, 0.28, -0.10))
                        h = np.linspace(0, 1, 6)[1:, None]
                        sides.append(p[e] * (2 * h ** 3 - 3 * h ** 2 + 1) + t0 * ln * 0.9 * (h ** 3 - 2 * h ** 2 + h)
                                     + tip * (-2 * h ** 3 + 3 * h ** 2) + t1 * ln * 0.8 * (h ** 3 - h ** 2))
                    p = np.concatenate([sides[0][::-1], p, sides[1]])
                rows.append(p)
                nn.append(q)
            rows = np.array(rows)
            nn = L.grid_normals(rows, V(0, 0.6, 0.8)) if wing else np.array(nn)
            mid = self.nk((s0 + s1) / 2, np.linspace(-0.6, 0.6, 7))[0]
            w = st.m.weights_for(mid, "neck", self.neck_skin, k=10).mean(0)

            def bind(pos, w=w):
                return np.repeat(w[None], len(pos), 0)
            bind.keep = self.neck_skin
            st.plate(f"lame{k}", rows, "plate", "lame%d" % k, bind, "Kryza", nn, thick=0.05, roll=0.012, sides="blr")
            if wing:  # the wings are seen from the front too
                for e, sl in ((-1, np.s_[:, 3::-1]), (1, np.s_[:, -4:])):
                    st.grid(f"lameback{k}{e}", (rows - nn * 0.035)[sl][:, ::-1], "plate", "wingback", bind, "Kryza",
                            inside=rows[sl].reshape(-1, 3).mean(0) + V(0, 3, 4), share="wingback", dens=0.7)
            # scale showing from under the plate, the ruff's second layer
            for j, t in enumerate(np.linspace(-0.62, 0.62, 5) * min(wd, 0.70)):
                c = 0.045 * (1 - abs(t / wd) ** 1.5) - 0.03 * abs(t / wd) ** 2
                c -= self.thigh(k, t) / 1.2
                p, q = self.nk(s0 + 0.03 - c * 1.2, t, 0.060)
                p2, _ = self.nk(s0 - 0.05 - c * 1.2, t, 0.060)
                self.add_scale(400 + k * 10 + j, p, q, p2 - p, 0.28, 0.21, 0.02, bind, "Kryza", int(r.choice(5, p=MIX)))
            # the crest: a spine on every plate
            p, q = self.nk(s0 + 0.09, 0.0, 0.07)
            dn = unit(self.nk(s0, 0.0)[0] - self.nk(s0 + 0.1, 0.0)[0])
            self.spine_blade(80 + k, p, q + dn * 0.1, dn, (0.27, 0.22, 0.18, 0.22, 0.22, 0.18)[k], 0.20, bind, "Kryza", 0.04)
            if wing:
                for e, sd in ((0, -1), (-1, 1)):
                    a, b = rows[0][e], rows[-1][e]
                    # the rolled rim: up the lower edge of the wing, round its end, back along the top
                    c = [1, 2, 3] if e == 0 else [-2, -3, -4]
                    path = np.concatenate([rows[0][c[::-1]], rows[:, e], rows[-1][c[:2]]]) - np.concatenate(
                        [nn[0][c[::-1]], nn[:, e], nn[-1][c[:2]]]) * 0.022
                    st.tube(f"rim{k}{sd}", path, 0.036, "plate", "clamp", bind, "Kryza", sides=3, share="rim")
                    m = len(wing[1])
                    for j, (x, el, hook) in enumerate(wing[1]):
                        q = 0.42 if m == 1 else (0.06, 0.94)[j]
                        root = a * (1 - q) + b * q - nn[1, e] * 0.022 - V(0.02 * sd, 0, 0)
                        el = math.radians(el)
                        out = V(sd * math.cos(el), math.sin(el), 0.05)
                        h = (x - abs(root[0])) / (1.02 * math.cos(el) - 1.12 * hook * math.sin(el))
                        self.spike((700 + k * 20 + j + 10 * (sd > 0), 0, hook), root, out, V(-sd * math.sin(el), math.cos(el), 0.10),
                                   h, bind, "Kryza")

    # ------------------------------------------------------------------------------------------------ chest
    def peytral(self):
        st, r = self.st, np.random.default_rng(3)
        for sd in (-1, 1):  # shoulder plates, tucked under the breastplate
            # the rider's foot stands here (z back of -1.8, 2.7-3.4 up): the plate's rear edge is cut in an arc round
            # it and only a low tail runs back under the sole
            f = np.linspace(0, 1, 7)
            rows, nn = [], []
            for lo, hi, back, off in ((2.62, 2.42, 74, 0.09), (2.84, 2.60, 69, 0.07), (3.12, 2.96, 57, 0.06), (3.42, 3.38, 54, 0.05)):
                p, q = self.ch(lo + (hi - lo) * f ** 1.5, (30 + (back - 30) * f) * sd, off)
                rows.append(p)
                nn.append(q)
            st.plate(f"shoulder{sd}", np.array(rows)[:, ::sd], "plate", "shoulder", self.b_chest, "Napiersnik",
                     np.array(nn)[:, ::sd], thick=0.05, roll=0.012)
            for j, aa in enumerate(np.linspace(56, 80, 3)):
                p, q = self.ch(2.50, aa * sd, 0.05)
                self.add_scale(500 + j + 10 * sd, p, q, V(0, -1, 0.15), 0.30, 0.30, 0.05,
                               self.rigid(p, self.chest_skin), "Napiersnik", int(r.choice(5, p=MIX)))
            # the breastplate hangs from a strap that goes up under the ruff, clear of the rider's shin
            p, q = self.ch(np.linspace(3.34, 3.86, 5), np.linspace(49, 51, 5) * sd, 0.06)
            u = V(0, 0, 1) * 0.06
            rows = np.stack([p + u, p - u])
            st.plate(f"breaststrap{sd}", rows[:, ::sd], "hide", "strap", self.b_chest, "Napiersnik",
                     np.stack([q, q])[:, ::sd], thick=0.03, sides="tb")
            p, q = self.ch(3.56, 49.8 * sd, 0.09)
            self.buckle(f"breastb{sd}", p, q, V(0, 1, 0), 0.15, self.b_chest, "Napiersnik")
        # three plates from the throat down, each over the one below; the top one fits close round the base of the neck
        for k, (lo, hi, wd) in enumerate(((3.12, 3.72, 57), (2.82, 3.24, 55), (2.52, 2.94, 53))):
            a = np.linspace(-wd, wd, 11)
            f = np.abs(a / wd)
            base = 0.115 - 0.012 * k
            rows, nn = [], []
            for h, off in ((0, base + 0.045), (0.35, base), (1, 0.035 if k == 0 else 0.055)):
                y0 = lo + (0.20, 0.17, 0.14)[k] * f ** 1.7
                y1 = hi - (0.16 * f ** 2 if k == 0 else 0.02 * f)
                p, q = self.ch(y0 + (y1 - y0) * h, a, (off + 0.035 * (1 - f) ** 1.5 * (1 - h)) * (1 - 0.35 * f ** 3))
                rows.append(p)
                nn.append(q)
            st.plate(f"breast{k}", np.array(rows), "plate", "breast%d" % k, self.b_chest, "Napiersnik", np.array(nn),
                     thick=0.05, roll=0.014, dens=1.1, sides="btlr" if k == 0 else "blr")
        for j, aa in enumerate(np.linspace(-46, 46, 9)):
            p, q = self.ch(2.55 + 0.14 * (abs(aa) / 54) ** 1.7, aa, 0.065)
            # (the chest is hollow in the middle: the scale there swings out to show before the cloth)
            self.add_scale(530 + j, p, q, V(0, -1, 0.1), 0.30, 0.30, 0.05 + 0.10 * max(0, 1 - abs(aa) / 12), self.rigid(p, self.chest_skin), "Napiersnik",
                           int(r.choice(5, p=MIX)))
        a = np.linspace(-80, 80, 32)
        p, q = self.ch(2.66 - 0.10 * np.abs(a / 80) ** 1.5, a, 0.025)
        self.hem("breasthem", p, q, np.broadcast_to(V(0, -1, 0), p.shape), self.b_chest, "Podszycie", 0.36, 0.05, 11, 5)

    # ------------------------------------------------------------------------------------------------ head
    def chamfron(self):
        st, b = self.st, self.b_head
        # half width by height: nose, cheek, narrowed for the eye, wide brow, poll
        ss_ = np.array([0.05, 0.15, 0.30, 0.46, 0.60, 0.72, 0.84, 0.96, 1.06])
        hw = np.array([0.26, 0.36, 0.44, 0.44, 0.40, 0.42, 0.52, 0.52, 0.34])
        ts = np.linspace(-1, 1, 11)
        cusp = np.exp(-((ss_ - 0.05) / 0.10) ** 2)[:, None] * (np.abs(ts)[None] ** 1.5 * 0.12 - 0.06)
        P0, N = self.fc(ss_[:, None] + cusp, hw[:, None] * ts[None], 0.05)
        P0 = P0 + N * (0.035 * np.exp(-(ts / 0.22) ** 2))[None, :, None]
        st.plate("chamfron", P0, "plate", "chamfron", b, "Naczolek", N, thick=0.045, roll=0.012, dens=1.5)
        for sd in (-1, 1):  # brow guards: a curved flange over each eye
            q = np.linspace(0, 1, 7)
            s = 0.40 + 0.42 * q
            t0 = np.interp(s, ss_, hw) * sd * 0.93
            rows, nn = [], []
            for a, off in ((0.0, 0.055), (0.5, 0.10), (1.0, 0.118)):
                p, n = self.fc(s, t0 + sd * a * 0.16 * np.sin(np.pi * q) ** 0.6, off * (0.55 + 0.45 * np.sin(np.pi * q)))
                rows.append(p)
                nn.append(n)
            st.plate(f"brow{sd}", np.array(rows)[::-1][:, ::sd], "plate", "eye", b, "Naczolek", np.array(nn)[::-1][:, ::sd],
                     thick=0.03, sides="blr")
        # poll plate, hinged behind the ears' line
        ts = np.linspace(-0.40, 0.40, 7)
        rows, nn = [], []
        for s, off in ((0.88, 0.115), (0.98, 0.10), (1.10, 0.09)):
            p, n = self.fc(s, ts * (1.0 if s < 1 else 0.8), off)
            rows.append(p)
            nn.append(n)
        st.plate("poll", np.array(rows), "plate", "poll", b, "Naczolek", np.array(nn), thick=0.04, roll=0.01)
        self.horn()

    def horn(self):
        """One dragon horn on the brow in an iron collar, broken off short; the break is pale and jagged."""
        st, b = self.st, self.b_head
        p, n = self.fc(0.70, 0.0, 0.07)
        ax0, ax1 = unit(n + V(0, 0.05, 0)), unit(V(0, 0.70, 0.80))
        s = V(1, 0, 0)
        pts, d = [p - ax0 * 0.05], ax0
        ln, m = 0.42, 6
        for k in range(m):
            d = unit(ax0 * (1 - (k + 1) / m) + ax1 * (k + 1) / m)
            pts.append(pts[-1] + d * (ln + 0.05) / m)
        pts = np.array(pts)
        r = np.random.default_rng(6)
        rows = []
        cols = 9
        for k, c in enumerate(pts):
            q = k / (len(pts) - 1)
            t = unit(pts[min(k + 1, m)] - pts[max(k - 1, 0)])
            v = np.cross(t, s)
            rad = 0.150 - 0.040 * q + (0.010 if k % 2 else 0)
            ring = []
            for i in range(cols):
                a = 2 * math.pi * i / cols
                jag = t * (r.uniform(-0.06, 0.10) + 0.09 * math.cos(a)) if k == m else 0
                ring.append(c + (s * math.cos(a) + v * math.sin(a) * 1.1) * rad + jag)
            rows.append(ring)
        st.grid("horn", np.array(rows), "bone", "horn", b, "Naczolek", closed=True, uv="norm", inside=pts[3], dens=1.7)
        top = np.array(rows[-1])
        c = pts[-1]
        ins = [top, c + (top - c) * 0.55 - d * 0.02 + unit(d) * r.uniform(-0.05, 0.05, cols)[:, None]]
        st.grid("break", np.array(ins), "bone", "break", b, "Naczolek", closed=True, uv="norm", inside=c - d * 3,
                caps=(None, c - d * 0.09), dens=2.2)
        # collar: a riveted ring gripping the root
        rows = []
        for q, rad in ((-0.02, 0.215), (0.06, 0.19), (0.11, 0.170), (0.11, 0.13)):
            c = p + ax0 * q
            v = np.cross(ax0, s)
            rows.append([c + (s * math.cos(a) + v * math.sin(a)) * rad for a in np.linspace(0, 2 * math.pi, 11)[:-1]])
        st.grid("horncollar", np.array(rows), "plate", "collar", b, "Naczolek", closed=True, inside=p, dens=1.4)

    # ------------------------------------------------------------------------------------------------ baggage
    def baggage(self):
        st, b = self.st, self.b_saddle
        # bedroll behind the cantle, sagging over the croup
        x = np.linspace(-0.66, 0.66, 9)
        top = self.cr(np.full(9, 0.22), x * 0.0)[0]
        c = np.stack([x, np.full(9, top[0][1] + 0.235) - 0.30 * np.abs(x) ** 2.2, np.full(9, 0.69)], -1)
        rad = np.array([0.155, 0.185, 0.175, 0.19, 0.182, 0.19, 0.175, 0.185, 0.155])
        self.ringed("roll", c, None, rad, "felt", "roll", b, "Juki")
        for sd, i in ((-1, 0), (1, 8)):
            e = c[i]
            a = unit(c[i] - c[i + sd * -1])
            u = unit(np.cross(V(0, 0, 1), a))
            w = np.cross(a, u)
            ring = [e + (u * math.cos(t) + w * math.sin(t)) * 0.155 for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
            ring2 = [e + a * 0.016 + (u * math.cos(t) + w * math.sin(t)) * 0.006 for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
            # (U goes round, V from the rim to the middle: `lay_spiral` winds along both; a cap would show one line of it)
            st.grid(f"rollend{sd}", np.array([ring, ring2]), "felt", "rollend", b, "Juki", closed=True, uv="norm",
                        inside=e - a * 2, share="rollend", dens=1.6)
        for sd in (-1, 1):
            j = 2 if sd < 0 else 6
            a = V(1, -0.25 * sd, 0)
            a = unit(a)
            u = unit(np.cross(V(0, 0, 1), a))
            w = np.cross(a, u)
            rows = [[c[j] + a * o + (u * math.cos(t) + w * math.sin(t)) * rr for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
                    for o, rr in ((-0.045, 0.19), (-0.04, 0.212), (0.04, 0.212), (0.045, 0.19))]
            st.grid(f"rollstrap{sd}", np.array(rows), "hide", "strap", b, "Juki", closed=True, uv="norm", inside=c[j],
                    share="rollstrap")
            self.buckle(f"rollb{sd}", c[j] + V(0, 0.10, 0.19), V(0, 0.5, 0.85), V(0, 1, -0.5), 0.12, b, "Juki")
        self.satchel()
        self.chain()
        self.fangs(c)

    def satchel(self):
        """A flat satchel on the right behind the flap."""
        st, b = self.st, self.rigid(V(0.7, 3.2, 0.62), self.croup_skin)
        z, a = np.linspace(0.40, 0.92, 5), np.linspace(96, 52, 6)
        v = (z - 0.30) / 1.48
        P0, N = self.cr(v, a[:, None] / (88 + 32 * smooth(0, 0.55, v)), 0.0)
        bul = np.sin(np.linspace(0, math.pi, 5))[None] ** 0.5 * np.sin(np.linspace(0.12, math.pi - 0.12, 6))[:, None] ** 0.5
        nn = unit(N.reshape(-1, 3).mean(0))
        P1 = P0 + nn * (0.20 + 0.17 * bul)[..., None]
        NN = np.broadcast_to(nn, P1.shape)
        st.plate("satchel", P1, "hide", "bag", b, "Juki", NN, thick=0.20)
        fl = P1[2:] + nn * 0.02
        fl[0] = fl[0] + nn * 0.015
        fl[-1] = P1[-1] - nn * 0.05
        st.plate("satchelflap", fl, "hide", "flap", b, "Juki", NN[2:], thick=0.03, sides="blr")
        self.buckle("satchelb", fl[0][2] + nn * 0.02, nn, V(0, 1, 0), 0.14, b, "Juki")

    def chain(self):
        """The chain that held the beast: five big links hanging from an iron ring behind the saddle, down the left flank
        over the scales. Few and large: a coil of small ones was a black tangle of bars from any distance."""
        a, b, w = 0.170, 0.098, 0.034
        ts = np.linspace(-0.40, -1.20, 80)
        vs = 0.25 + 0.05 * smooth(-0.75, -1.15, ts)  # it swings back a little toward its end
        P0, N = self.cr(vs, ts, 0.20)
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P0, axis=0), axis=1))])
        for k in range(5):
            x = 0.12 + k * 2 * (a - w) * 0.98
            p, q, n = [np.array([np.interp(x + o, ln, A[:, j]) for j in range(3)]) for o, A in ((0, P0), (0.03, P0), (0, N))]
            t = unit(q - p)
            s = np.cross(t, n)

            def bind(pos, k=k / 4, low=self.rigid(p, self.croup_skin)):
                # the first link goes with the saddle and the roll it hangs under, the last with the flank
                return self.b_saddle(pos[:1]).repeat(len(pos), 0) * (1 - k) + low(pos) * k
            bind.keep = self.croup_skin
            self.link(f"link{k}", p, t, n + s * (0.75 if k % 2 else -0.75), a, b, w, bind, "Lancuch")

    def fangs(self, c):
        """Two fangs on thongs from the ends of the roll: long, pale, uneven."""
        for sd, ln, t, v in ((-1, 0.52, -0.52, 0.52), (1, 0.44, 0.54, 0.54)):
            p, n = self.cr(v, t, 0.27)
            b = self.rigid(p, self.croup_skin)
            dn = unit(V(0, -1, 0.22) - n * (V(0, -1, 0.22) @ n))
            x = np.cross(dn, n)
            rows = []
            for q, r in ((0, 0.062), (0.18, 0.078), (0.48, 0.060), (0.78, 0.034)):
                cc = p + dn * ln * q + x * 0.16 * ln * math.sin(q * 2.2) * sd
                rows.append([cc + (x * math.cos(a) + n * math.sin(a) * 0.85) * r for a in np.linspace(0, 2 * math.pi, 7)[:-1]])
            self.st.grid(f"fang{sd}", np.array(rows), "bone", "fang", b, "Kly", closed=True, uv="norm",
                         inside=p + dn * ln * 0.4, caps=(None, p + dn * ln + x * 0.16 * ln * math.sin(2.2) * sd),
                         share="fang", dens=2.0)
            rows = [[p + dn * q + (x * math.cos(a) + n * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 7)[:-1]]
                    for q, r in ((-0.05, 0.03), (-0.045, 0.078), (0.075, 0.088), (0.075, 0.06))]
            self.st.grid(f"fangcap{sd}", np.array(rows), "nail", "cap", b, "Kly", closed=True, uv="norm", inside=p,
                         share="cap")
            e = c[1 if sd < 0 else 7] + V(0, -0.10, 0.17)
            mid = (e + p) / 2 + n * 0.05
            self.st.tube(f"thong{sd}", [e, mid, p - dn * 0.04], 0.022, "hide", "thong", b, "Kly", sides=4, share="thong",
                         cap=False)

    def skirt_trim(self, sd, bind):
        """A row of small scales along the lower edge of the flank plate."""
        r = np.random.default_rng(8 + sd)
        m = V(sd, 1, 1)
        for q, a in enumerate((-58, -33, -11, 11, 33, 58)):
            p = self.plate_low([a], 0.0, -0.035)[0]
            t = self.sk(0.93, a + 6) - self.sk(0.93, a - 6)
            n = unit(np.cross(V(0, 1, 0), t))
            n = n * np.sign(n[0])
            w = bind((p * m)[None])
            self.add_scale(560 + q + 50 * (sd > 0), p * m, n * m, V(0, -1, 0), 0.30, 0.27, 0.0,
                           lambda pos, w=w: np.repeat(w, len(pos), 0), "Fartuch", int(r.choice(5, p=MIX)))

    def signature(self):
        self.crinet()
        self.chamfron()
        self.peytral()
        self.baggage()
        self.lining()
        self.cloak()
        self.spines()


# the scales the lance and the dragon's own fire spoiled (row from the tail, place across)
HURT = {(4, 2): "scale_crack", (5, 7): "scale_burnt", (6, 7): "scale_burnt", (8, 2): "scale_burnt"}


if __name__ == "__main__":
    run(Dragonslayer, styles, "gear_mountskin_dragonslayer", "Barwy Pogromcy Smoka",
        "art/mounts/gear/gear_mountskin_dragonslayer.glb", "v11")
