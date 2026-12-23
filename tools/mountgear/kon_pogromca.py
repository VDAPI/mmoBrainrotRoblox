"""Barwy Pogromcy Smoka (postac.kon_zbroja, mountskin_dragonslayer): the horse of a knight who killed a dragon and
wears it. Signature: a cloak of real dragon scale over the croup, edged with the beast's own back spines, behind a
ruff of overlapping steel plates on the neck. Small things: a chamfron with one broken dragon horn, a war saddle with a
high cantle, a bedroll, a satchel, a coiled chain, two fangs on thongs. The house blue shows only as lining and fringe.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_pogromca.py --variant v4 --out DIR [--only sheet,close,...] [--fast]

v4: the pattern for the next horse sets (see README, "How a set is built")."""

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402

G, K, P, ZL, MG = L.G, L.K, L.P, L.ZL, L.MG

STEEL, STEEL_D, STEEL_E = "#7F868D", "#565C64", "#C4CAD0"
NAVY, NAVY_L = "#1E2A44", "#2A3650"
HIDE = "#4A3022"
HIDE_D = "#2C1D15"
BRASS = "#A98648"
BONE, BONE_D = "#D8CBAE", "#6E5C42"
GREENS = ("#0B231A", "#10291C", "#091C17", "#163222", "#0D261F")
LIP = "#7F9C88"  # the worn, polished lip of a scale: this bright only along its bottom edge, a third darker up the sides
MIX = (0.23, 0.22, 0.22, 0.17, 0.16)  # how often each scale variant is used
WORN = (3, 4)  # the scale variants with scuffs; about a third of all scales use them


for _s, _p in (("scale", (0.52, 0.0, 0.0, 0.0)), ("bone", (0.55, 0.0, 0.0, 0.0)), ("felt", (0.92, 0.0, 0.0, 0.0)),
               ("hide", (0.62, 0.0, 0.0, 0.0)), ("plate", (0.58, 0.55, 0.0, 0.0)), ("nail", (0.40, 0.85, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- styles
def steel(seed, soot=(), dents=5, layers=(), rivets=None, rim_w=0.022, col=STEEL, dens=1.0, wear=26):
    lay = [ZL.lay_oxidation(seed, 0.20), L.lay_dents(dents, seed)] + list(layers)
    if rivets:
        lay.append(ZL.lay_rivets(**dict(dict(offset=0.05, spacing=0.13, size=(0.013, 0.021), col=STEEL_E, seed=seed,
                                             skip=0.06, jitter=0.35), **rivets)))
    lay.append(ZL.lay_plate_wear(seed + 30, wear, 0.34, 0))
    lay.append(L.lay_edge_wear(seed=seed))
    if soot:
        lay.append(L.lay_soot(soot, seed))
    return dict(kind="steel", col=col, rim_col="#A7AEB5", rim_w=rim_w, recess=1.6, grime=0.45, density=dens, layers=lay)


def leather(col=HIDE, seed=1, layers=(), stitch=True, rub=0.35, rub_col="#8E6A48"):
    lay = [L.lay_rub(rub, rub_col, seed)]
    if stitch:
        lay.append(L.lay_stitches((0.035,), seed=seed))
    return dict(kind="leather", col=col, layers=lay + list(layers))


def styles():
    cols, rim = GREENS, "#7E927C"
    st = {}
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
    st["pommel"] = steel(19, dents=3, wear=16, rivets=dict(where="top", offset=0.045, spacing=0.09, col=BRASS))
    st["stirrup"] = steel(20, dents=1, wear=10, col="#5E646B")
    st["iron"] = steel(21, dents=0, wear=6, col=STEEL_D)
    st["links"] = dict(kind="steel", col="#7A8087", rims=False, recess=1.4, grime=0.5, layers=[lay_chain()])
    st["seat"] = leather("#4A3426", 1, layers=[lay_pads()], rub=0.40, rub_col="#8A7054")
    st["padded"] = leather("#4A3426", 2, rub_col="#8A7054")
    st["flap"] = leather("#4C2F20", 3, layers=[L.lay_stitches((0.07,), seed=4)], rub=0.42)
    st["strap"] = leather(HIDE_D, 4, rub=0.30)
    st["bag"] = leather("#5E4027", 5, rub=0.5)
    st["thong"] = dict(kind="leather", col=HIDE_D, layers=[])
    st["roll"] = dict(kind="cloth", col="#6A5C49", weave=0.05, weave_period=0.05, mottle=0.12, slub=0.05, fold_amount=0.3,
                      layers=[ZL.lay_wool_folds(0.18, 0.12), ZL.lay_wear(0.2, 0.2)])
    st["rollend"] = dict(kind="cloth", col="#5C4F3E", weave=0.08, mottle=0.1, fold_amount=0.0, layers=[lay_spiral()])
    st["lining"] = dict(kind="cloth", col=NAVY, weave=0.09, weave_period=0.028, diag=True, mottle=0.12, slub=0.04,
                        fold_amount=0.42, layers=[ZL.lay_wool_folds(0.25, 0.06), ZL.lay_wear(0.25, 0.12)])
    st["fringe"] = dict(none, col=NAVY_L, mottle=0.12, layers=[lay_threads(), lay_singed()])
    st["cap"] = dict(kind="brass", col="#7E6435", patina=0.7)
    st["nail"] = dict(kind="brass", col=BRASS, patina=0.45)
    return st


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


def lay_singed():
    """Cloth burnt from its free end (V 0): black, a brown scorch line, then the clean colour."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.03), np.random.default_rng(17))
        v = cv.V + 0.16 * n
        cv.img = L.mix(cv.img, "#6B4526", np.exp(-((v - 0.52) / 0.12) ** 2) * 0.6)
        cv.img = L.mix(cv.img, "#0D0B0A", 1 - smooth(0.25, 0.52, v))
    return f


def lay_flute_mid(width=0.045):
    def f(cv):
        d = np.abs(cv.su)
        cv.mul(1 + 0.30 * np.exp(-(d / (width * 0.4)) ** 2) - 0.22 * np.exp(-((d - width) / (width * 0.5)) ** 2))
        cv.hgt = cv.hgt + 0.9 * np.exp(-(d / (width * 0.6)) ** 2)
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


def lay_pads():
    """The quilted seat: stitched channels."""
    def f(cv):
        a = cv.sv / 0.17
        m = np.abs(a - np.round(a))
        k = np.exp(-(m / 0.06) ** 2) * (np.abs(cv.su) < cv.half * 0.62)
        cv.mul((0.86 + 0.32 * np.clip(m * 2, 0, 1)) * (1 - 0.45 * k))
        cv.hgt = cv.hgt - 0.9 * k
    return f


def lay_chain():
    """Chain links seen along a rope of chain (norm UV: V along, U round)."""
    def f(cv):
        s = cv.V * cv.H / 0.12
        ph = s - np.floor(s)
        u = np.abs(((cv.U * 2 + 0.5 * (np.floor(s) % 2)) % 1) - 0.5) * 2
        r = np.hypot((ph - 0.5) * 2 * 0.85, u * 1.1)
        k = np.exp(-((r - 0.72) / 0.18) ** 2)
        cv.mul(0.32 + 0.68 * k)
        cv.hgt = cv.hgt + 0.9 * k
    return f


def lay_spiral():
    def f(cv):
        d = np.hypot(cv.U - 0.5, cv.V - 0.5) * 2
        a = np.arctan2(cv.V - 0.5, cv.U - 0.5) / (2 * math.pi)
        k = np.modf(d * 4 + a + 2)[0]
        cv.mul(0.55 + 0.6 * np.sin(np.pi * k))
        cv.hgt = cv.hgt + 0.6 * np.sin(np.pi * k)
    return f


def lay_threads():
    def f(cv):
        r = np.random.default_rng(3)
        n = max(4, int(cv.w / 3))
        c = r.uniform(0.62, 1.25, n)[np.clip((cv.U * n).astype(int), 0, n - 1)]
        cv.mul(c * (0.7 + 0.5 * cv.V))
        cv.img = L.mix(cv.img, "#0F1830", np.exp(-((cv.V - 0.92) / 0.05) ** 2) * 0.6)
        cv.hgt = cv.hgt + (c - 0.9)
    return f


# ---------------------------------------------------------------------------------------------------------- the horse
class Horse:
    def __init__(self):
        st = self.st = L.Set("mount_horse")
        m = st.m
        p, gr = m.pos, m.vgroup
        self.lab = L.components(m)
        main = self.lab == np.bincount(self.lab).argmax()
        tail = gr == "tail"
        stir = (np.abs(p[:, 0]) > 0.80) & (p[:, 1] < 2.56) & (p[:, 1] > 2.24) & (p[:, 2] < -0.9) & (p[:, 2] > -1.3) & ~main
        lea = (p[:, 2] < -0.88) & (p[:, 2] > -1.16) & (np.abs(p[:, 0]) > 0.72) & (p[:, 1] < 3.5) & (p[:, 1] > 2.5)
        self.stir, self.leather = stir, lea
        t = m.d["tex"].astype(float) / 255
        uv = np.clip((m.d["uv"] * 128).astype(int), 0, 127)
        c = t[uv[:, 1], uv[:, 0]]
        self.mane = (c[:, 0] < c[:, 2] + 0.06) & (p[:, 1] > 3.3) & (p[:, 2] < -0.9)
        self.skin = main & ~tail
        # croup: rays fan backward toward the tail
        nv, nu = 46, 72
        vv = np.linspace(0, 1, nv)
        th = np.radians(np.linspace(-42, 222, nu))
        z0 = 0.30 + 0.92 * np.clip(vv / 0.62, 0, 1)
        al = np.tan(np.radians(62 * smooth(0.45, 1.0, vv)))
        org = np.stack([np.zeros((nv, nu)), np.full((nv, nu), 2.92), np.repeat(z0[:, None], nu, 1)], -1)
        d = np.stack([np.broadcast_to(np.cos(th), (nv, nu)), np.broadcast_to(np.sin(th), (nv, nu)),
                      np.repeat(al[:, None], nu, 1)], -1)
        body = main & np.isin(gr, ["torso", "limb"])
        self.croup = L.Shell(m, L.face_mask(m, body), org, d, soft=1.6)
        self.croup_skin = body & (p[:, 2] > 0.05) & (p[:, 1] > 1.9)
        # barrel under the saddle (its pad and flaps counted in, stirrups and their leathers not)
        nv, nu = 48, 60
        zz = np.linspace(-1.35, 0.7, nv)
        th = np.radians(np.linspace(-60, 240, nu))
        org = np.stack([np.zeros((nv, nu)), np.full((nv, nu), 3.0), np.repeat(zz[:, None], nu, 1)], -1)
        d = np.stack([np.broadcast_to(np.cos(th), (nv, nu)), np.broadcast_to(np.sin(th), (nv, nu)), np.zeros((nv, nu))], -1)
        # (the old stirrup leather counts too: the new flap hides it)
        sad = ~tail & np.isin(gr, ["torso", "limb", "head"]) & ~stir & ~self.mane & (p[:, 1] > 2.0)
        sad &= ~((np.abs(p[:, 0]) > 0.35) & (p[:, 2] < -1.3) & (p[:, 1] > 3.4)) & ~(lea & (p[:, 1] < 2.75))
        self.barrel = L.Shell(m, L.face_mask(m, sad), org, d, soft=1.2)
        self.barrel_skin = main & np.isin(gr, ["torso", "limb"]) & (p[:, 2] > -1.1) & (p[:, 2] < 0.9)
        # chest: v up, u across (left to right of the horse's own chest seen from the front)
        nv, nu = 40, 60
        yy = np.linspace(2.3, 3.95, nv)
        ps = np.radians(np.linspace(-100, 100, nu))
        org = np.stack([np.zeros((nv, nu)), np.repeat(yy[:, None], nu, 1), np.full((nv, nu), -1.42)], -1)
        d = np.stack([np.broadcast_to(np.sin(ps), (nv, nu)), np.zeros((nv, nu)), np.broadcast_to(-np.cos(ps), (nv, nu))], -1)
        rein = np.zeros(len(p), bool)
        for c in np.unique(self.lab):
            s = self.lab == c
            if not main[s][0] and p[s, 1].min() > 3.38 and p[s, 2].min() < -1.8 and np.abs(p[s, 0]).max() > 0.3:
                rein |= s
        for c in np.unique(self.lab):  # the bridle stays: it lies on the head
            s = self.lab == c
            if p[s, 1].min() > 4.3:
                rein &= ~s
        self.rein = rein
        chest = np.isin(gr, ["torso", "limb", "head"]) & ~stir & ~rein & ~tail
        self.chest = L.Shell(m, L.face_mask(m, chest), org, d, soft=1.2)
        self.chest_skin = main & ~tail & (p[:, 2] < -0.7) & (p[:, 1] < 4.1)
        # neck: v from the withers to the poll, u round the crest (0.5 = the crest)
        nv, nu = 44, 56
        a, b = V(0, 3.62, -1.18), V(0, 5.02, -2.18)
        ax = unit(b - a)
        up = unit(V(0, 0.60, 0.80) - ax * (V(0, 0.60, 0.80) @ ax))
        s = np.linspace(-0.04, 1.06, nv)
        t = np.radians(np.linspace(-105, 105, nu))
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.sin(t)[None, :, None] * V(1, 0, 0) + np.cos(t)[None, :, None] * up
        d = np.broadcast_to(d, (nv, nu, 3))
        neck = np.isin(gr, ["torso", "head"]) & (p[:, 1] > 3.3) & (p[:, 2] < -0.8) & ~(p[:, 2] < -2.62)
        ear = (p[:, 1] > 5.02) & (np.abs(p[:, 0]) > 0.17) & (p[:, 2] < -2.25)
        self.ear = ear
        self.neck = L.Shell(m, L.face_mask(m, neck & ~ear), org, d, soft=1.5, tight=0.8)
        self.neck_skin = main & neck & ~ear
        self.neck_up = up
        # face: v from the nose to the poll, u across
        nv, nu = 44, 40
        a, b = V(0, 4.38, -3.22), V(0, 5.0, -2.42)
        ax = unit(b - a)
        up = unit(V(0, 0.8, -0.6) - ax * (V(0, 0.8, -0.6) @ ax))
        s = np.linspace(-0.05, 1.12, nv)
        t = np.radians(np.linspace(-95, 95, nu))
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.sin(t)[None, :, None] * V(1, 0, 0) + np.cos(t)[None, :, None] * up, (nv, nu, 3))
        face = (gr == "head") & (p[:, 2] < -2.2) & ~ear & ~rein
        self.face = L.Shell(m, L.face_mask(m, face), org, d, soft=1.0)
        self.head_skin = main & (m.dom == m.em_bones.index("tripo::Head_2")) & (p[:, 2] < -2.4)
        # what the gear must cover or clear: the coat and the horse's own saddle; not its stirrups, bridle, ears and mane
        ow = (gr == "head") & (p[:, 2] < -2.35) & (p[:, 1] > 3.7)  # the head: only the chamfron rests on it
        loose = np.zeros(len(p), bool)
        for c in np.unique(self.lab):
            s = self.lab == c
            if not main[s][0] and gr[s][0] == "head":
                loose |= s
        self.coat = ~tail & ~stir & ~self.mane & ~ear & ~rein & ~loose & ~(lea & (p[:, 1] < 2.95) & (np.abs(p[:, 0]) > 0.84)) & ~ow
        # (the flank skirt hides the old stirrups and the ends of their leathers: lux_board.old_stirrups checks that)
        self.hidden = stir | (lea & (p[:, 1] < 2.85) & (np.abs(p[:, 0]) > 0.84))
        self.b_croup = L.surface_bind(st, self.croup_skin, 8)
        self.b_chest = L.surface_bind(st, self.chest_skin, 8)
        self.b_saddle = L.point_bind(st, V(0, 3.6, -0.35), self.barrel_skin & (np.abs(p[:, 0]) < 0.4), 40)
        self.b_barrel = L.surface_bind(st, self.barrel_skin, 8)
        self.b_head = L.bone_bind(st, "Head_2")

    def rigid(self, at, skin):
        return L.point_bind(self.st, np.asarray(at, float), skin, 10)

    # ------------------------------------------------------------------------------------------------ croup
    def cr(self, v, t, off=0.0):
        """Croup point: v 0 behind the saddle .. 1 the tail; t -1 left hem .. 0 the back .. 1 right hem."""
        v, t = np.broadcast_arrays(np.asarray(v, float), np.asarray(t, float))
        reach = 88 + 32 * smooth(0.0, 0.55, v) - 10 * smooth(0.8, 1.0, v)  # degrees down from the back
        u = (np.degrees(np.radians(90 - t * reach)) + 42) / 264
        return self.croup.at(v, u, off), self.croup.n(v, u)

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
                pt, nn = self.cr(v, t, 0.05)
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
                               0.085, self.rigid(pt, self.croup_skin), "Plaszcz", HURT.get((j, q), int(r.choice(5, p=MIX))),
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
        r = np.random.default_rng(9)
        # the ridge down the croup
        for k, v in enumerate(np.linspace(0.34, 0.82, 7)):
            p, n = self.cr(v, 0.0, 0.05)
            a, _ = self.cr(min(v + 0.03, 1), 0.0)
            back = unit(a - self.cr(v - 0.03, 0.0)[0])
            h = (0.34, 0.46, 0.52, 0.48, 0.42, 0.33, 0.25)[k]
            self.spine_blade(k, p, n + back * 0.15, back, h, 0.24 * (0.7 + h), self.rigid(p, self.croup_skin), "Kolce", 0.05)
        # the edge: spines stand out along the hem, uneven, longest at the hip
        k = 10
        for sd in (-1, 1):
            for v in np.linspace(0.36, 0.95, 8):
                v = v + r.uniform(-0.015, 0.015)
                p, n = self.cr(v, sd * 0.80, 0.07)
                a, _ = self.cr(v, sd * 0.9)
                down = unit(a - self.cr(v, sd * 0.7)[0])
                bk = unit(self.cr(min(v + .03, 1), sd * .8)[0] - self.cr(v - .03, sd * .8)[0])
                h = (0.42 + 0.24 * math.sin(math.pi * v) ** 1.5) * r.uniform(0.85, 1.15)
                # they stand out sideways, past the edge of a long cape, and only then hook back
                self.spine_blade(k, p, n * 0.5 + V(sd * 0.95, 0.12, 0), bk * 0.8 + down * 0.35, h, 0.20 * (0.70 + h),
                                 self.rigid(p, self.croup_skin), "Kolce", 0.045)
                k += 1

    def hem(self, name, path, nrm, out, bind, part, drop=0.20, amp=0.05, waves=9, seed=1, fr=0.10):
        """Cloth that shows under an edge: `path` its upper line (hidden), `out` the way it leaves the edge; folds are
        real, pushed only outward, deeper toward the hem; torn and singed tatters hang from them."""
        n = len(path)
        r = np.random.default_rng(seed)
        q = np.linspace(0, 1, n)
        ph = q * waves * 2 * math.pi + 1.1 * np.sin(q * 9 + seed)
        w = (0.5 + 0.5 * np.sin(ph)) * (0.7 + 0.3 * np.sin(q * 17 + seed))
        rows, fold = [], []
        dn = unit(out + V(0, -0.35, 0))
        for a in (1.0, 0.5, 0.0):
            rows.append(path + dn * drop * a + nrm * (0.012 + amp * a * w)[:, None])
            fold.append(np.clip((w - 0.45) * 1.8 * a, -1, 1))
        self.st.grid(name, np.array(rows), "felt", "lining", bind, part, inside=path.mean(0) - nrm.mean(0) * 5,
                     fold=np.array(fold), dens=0.9)
        # back of the hem, seen from low cameras
        self.st.grid(name + "_in", np.array([rows[0] - nrm * 0.012, rows[1] - nrm * 0.02])[:, ::3], "felt", "lining",
                     bind, part, inside=path.mean(0) + nrm.mean(0) * 5, dens=0.4)
        # torn, burnt tatters: strips of uneven width and length, some of them gone
        x = [0.0]
        while x[-1] < n - 1:
            x.append(x[-1] + r.uniform(0.20, 0.75))
        x = np.clip(np.array(x), 0, n - 1)
        at = lambda A: np.stack([np.interp(x, np.arange(n), A[:, k]) for k in range(3)], -1)  # noqa: E731
        top, dn2, nn = at(rows[0]), at(dn), at(nrm)
        env = 0.35 + 0.65 * np.abs(np.sin(np.arange(len(x)) * 0.37 + seed)) * r.uniform(0.6, 1.1, len(x))
        ln = fr * np.where(r.uniform(0, 1, len(x)) < 0.45, r.uniform(0.0, 0.25, len(x)), env * r.uniform(0.7, 1.5, len(x)))
        side = np.roll(top, -1, 0) - top
        side[-1] = 0
        tip = top + dn2 * ln[:, None] + side * r.uniform(-0.5, 0.5, len(x))[:, None] - nn * 0.01
        self.st.grid(name + "_fr", np.array([tip, top - dn2 * 0.03 + nn * 0.004]), "felt", "fringe", bind, part,
                     inside=path.mean(0) - nrm.mean(0) * 5, uv="norm", dens=0.8)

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

    # ------------------------------------------------------------------------------------------------ neck
    def nk(self, s, t, off=0.0):
        """Neck point: s 0 withers .. 1 poll, t -1..1 round the crest (1 = 100 degrees)."""
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        u = (t * 100 + 105) / 210
        v = (s + 0.04) / 1.10
        return self.neck.at(v, u, off), self.neck.n(v, u)

    # the ruff's wings by plate: tip of the lower edge (x, y, z); its spines from the lower corner up: how far out the tip
    # goes (|x|, never past 1.8: the whole set stays within 3.6 studs), the angle above level, the hook
    WINGS = {1: ((1.13, 3.76, -2.00), ((1.78, 7, 0.36),)),
             2: ((1.14, 4.00, -1.98), ((1.79, 13, 0.36), (1.77, 25, 0.34))),
             3: ((1.04, 4.33, -2.02), ((1.70, 33, 0.32), (1.44, 48, 0.28)))}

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
                    p, q = self.nk(s, ts * wd, off)
                else:  # 11 points on the neck, then 4 a side down the wing
                    core = np.linspace(-0.62, 0.62, 11)
                    p, q = self.nk(np.interp(core, ts, s), core, off + 0.03 * np.abs(core / 0.62) ** 2)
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
    def ch(self, y, a, off=0.0):
        """Chest point at height y (studs), a = degrees round from the front (+ the horse's +X side)."""
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        return self.chest.at((y - 2.3) / 1.65, (a + 100) / 200, off), self.chest.n((y - 2.3) / 1.65, (a + 100) / 200)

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
            p, q = self.ch(np.linspace(3.34, 3.90, 5), np.linspace(50, 62, 5) * sd, 0.075)
            u = V(0, 0, 1) * 0.06
            rows = np.stack([p + u, p - u])
            st.plate(f"breaststrap{sd}", rows[:, ::sd], "hide", "strap", self.b_chest, "Napiersnik",
                     np.stack([q, q])[:, ::sd], thick=0.03, sides="tb")
            p, q = self.ch(3.56, 54.5 * sd, 0.105)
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
    def fc(self, s, t, off=0.0):
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        return self.face.at((s + 0.05) / 1.17, (t * 95 + 95) / 190, off), self.face.n((s + 0.05) / 1.17, (t * 95 + 95) / 190)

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

    # ------------------------------------------------------------------------------------------------ saddle
    def br(self, z, a, off=0.0):
        """Barrel point at z, a = degrees down from the top (+ to +X)."""
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        return self.barrel.at((z + 1.35) / 2.05, (150 - a) / 300, off), self.barrel.n((z + 1.35) / 2.05, (150 - a) / 300)

    def saddle(self):
        """The war saddle swallows the horse's own: flaps from under the seat down past the old flap and forward over the
        old stirrup leather, a seat whose skirt lies on the flaps, bows that grow out of the seat, a pad under the roll."""
        st, b = self.st, self.b_saddle
        for sd in (-1, 1):
            z = np.linspace(-1.30, 0.40, 9)
            lo = 107 - 15 * np.abs((z + 0.45) / 0.85) ** 3
            h = np.linspace(0, 1, 5)[::-1, None]
            P0, N = self.br(z[None, :], (34 + (lo - 34)[None, :] * h) * sd, 0.055)
            st.plate(f"flap{sd}", P0[:, ::sd], "hide", "flap", b, "Siodlo", N[:, ::sd], thick=0.05)
            # girth strap and buckle over the flap
            z0 = 0.10
            a = np.linspace(58, 172, 11) * sd
            c, nn = self.br(z0, a, 0.0)
            c = c + nn * np.where(np.abs(a) < 108, 0.090, 0.045)[:, None]
            st.plate(f"girth{sd}", np.stack([c - V(0, 0, 0.065), c + V(0, 0, 0.065)]), "hide", "strap", self.b_barrel,
                     "Siodlo", np.stack([nn, nn]), thick=0.03, sides="tb")
            p, nn = self.br(z0, 84 * sd, 0.110)
            self.buckle(f"girthb{sd}", p, nn, V(0, 1, 0), 0.17, b, "Siodlo")
        # the two bows: a line of base points on the horse and of rim points, leaning away from the rider
        lean = math.tan(math.radians(13))
        ph = np.radians(np.linspace(-82, 82, 11))
        co, si = np.cos(ph), np.sin(ph)
        y = 4.22 + 0.54 * co ** 0.8
        # (the feet of both bows stand on the horse's old saddle, not in it)
        cb = self.br(0.02 + 0.24 * co, np.degrees(ph) * 0.72, 0.045)[0]
        ct = np.stack([0.60 * si, y, 0.02 + 0.26 * co + (y - 3.62) * lean], -1)
        co_ = unit(np.stack([si, 0 * si - lean, co * 0.8], -1))
        y = 4.10 + 0.40 * co ** 0.8
        pb = self.br(-1.06 - 0.13 * co, np.degrees(ph) * 0.68, 0.055)[0]
        pt = np.stack([0.46 * si, y + 0.06, -1.00 - 0.15 * co - (y - 3.6) * lean * 0.5], -1)
        po = unit(np.stack([si * 0.8, 0 * si, -co], -1))

        def bow(name, base, top, out, half, far):
            """A bent board `half` * 2 thick: outer face, padded inner face, a rolled leather edge up, over and down."""
            m = base * 0.45 + top * 0.55
            st.grid(name, np.stack([base + out * half, m + out * (half + 0.025), top + out * half]), "plate", name, b,
                    "Siodlo", inside=V(0, 4.1, -far))
            st.grid(name + "_in", np.stack([base - out * half, m - out * (half + 0.01), top - out * half]), "hide", "padded",
                    b, "Siodlo", inside=V(0, 4.1, far), dens=0.8)
            path = np.concatenate([base[:1], m[:1], top, m[-1:], base[-1:]])
            st.tube(name + "_rim", path, half + 0.018, "hide", "strap", b, "Siodlo", sides=5)
        bow("cantle", cb, ct, co_, 0.052, 4.0)
        bow("pommel", pb, pt, po, 0.045, -4.0)
        # the seat runs from bow to bow; its skirt comes down on the flaps
        u = np.linspace(-1, 1, 11)
        q = np.linspace(0, 1, 9)
        f = np.abs(u)
        z1 = np.interp(u * 0.56, 0.56 * si, 0.02 + 0.26 * co) - 0.02 + 0.10 * (1 - f ** 2)
        z0 = np.interp(u * 0.50, 0.50 * si, -1.04 - 0.14 * co) + 0.03
        z = z0[None] * (1 - q[:, None]) + z1[None] * q[:, None]
        crown = 4.09 + 0.19 * smooth(0.22, 0.0, q) + 0.21 * smooth(0.62, 1.0, q)
        edge, _ = self.br(z, 50 * np.sign(u)[None], 0.10)
        x = edge[..., 0] * np.sin(f * 1.35) / math.sin(1.35)
        rows = np.stack([x, crown[:, None] - (crown[:, None] - edge[..., 1]) * f[None] ** 2.4, z], -1)
        st.plate("seat", rows, "hide", "seat", b, "Siodlo", L.grid_normals(rows, V(0, 1, 0)), thick=0.05, sides="lr")
        # the pad behind: from under the cantle to the first scales, so nothing gapes below the roll
        z = np.linspace(0.02, 0.62, 4)
        P0, N = self.br(z[:, None], np.linspace(-78, 78, 9)[None], np.array([0.03, 0.03, 0.05, 0.05])[:, None])
        st.plate("pad", P0, "hide", "flap", b, "Siodlo", N, thick=0.05, sides="tlr", dens=0.6)
        self.stirrups()
        self.skirt()

    def buckle(self, name, p, n, up, s, bind, part):
        n = unit(n)
        u = unit(up - n * (up @ n))
        x = np.cross(u, n)
        ring = [(-0.5, -0.42), (0.5, -0.42), (0.5, 0.42), (-0.5, 0.42)]
        out = [p + x * a * s + u * b * s for a, b in ring]
        inn = [p + x * a * s * 0.62 + u * b * s * 0.62 for a, b in ring]
        rows = [[q for q in out], [q + n * 0.035 for q in out], [q + n * 0.035 for q in inn], [q for q in inn]]
        self.st.grid(name, np.array(rows), "nail", "nail", bind, part, closed=True, uv="norm", inside=p - n * 0.5,
                     share="buckle", dens=1.2)
        rows = [[p - u * 0.05 * s - x * s * 0.3 + n * 0.05, p + u * 0.05 * s - x * s * 0.3 + n * 0.05],
                [p - u * 0.05 * s + x * s * 0.5 + n * 0.045, p + u * 0.05 * s + x * s * 0.5 + n * 0.045]]
        self.st.grid(name + "t", np.array(rows), "nail", "nail", bind, part, uv="norm", inside=p - n * 2, share="buckle")

    def stirrups(self):
        """Knight's stirrups under the rider's soles. They go with the saddle, as the rider does, not with the horse's
        shoulder; the horse's own ones hang half a stud lower and swing with its legs: `skirt` hides them."""
        st, b = self.st, self.b_saddle
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            # tread: a flat dish just under the sole (2.87 standing), as wide as the boot; it turns out with the foot
            rows = []
            for k, y in ((0.80, 2.725), (1.0, 2.75), (1.0, 2.825), (0.84, 2.81)):
                rows.append([V(0.93 + 0.42 * k * x - 0.10 * z, y, -1.48 + 0.23 * k * z) * m for x, z in
                             ((-1, -0.6), (-0.7, -1), (0.7, -1), (1, -0.6), (1, 0.6), (0.7, 1), (-0.7, 1), (-1, 0.6))])
            c = V(0.93, 2.77, -1.48) * m
            st.grid(f"tread{sd}", np.array(rows), "plate", "stirrup", b, "Strzemiona", closed=True, inside=c,
                    caps=(V(c[0], 2.725, c[2]), V(c[0], 2.81, c[2])), share="tread")
            # bow: over the toes, in front of the shin
            t = np.linspace(0.0, math.pi, 10)
            path = np.stack([0.94 + 0.425 * np.cos(t), 2.79 + 0.58 * np.sin(t) ** 0.75, np.full(10, -1.60) + 0.03 * np.sin(t)], -1)
            o = np.stack([np.cos(t), np.sin(t) * 0.8, 0 * t], -1)
            w = V(0, 0, 0.055)
            rows = [(path + w - o * 0.0), (path + w * 0.7 + o * 0.045), (path - w * 0.7 + o * 0.045), (path - w)]
            rows = np.array(rows).transpose(1, 0, 2) * m
            st.grid(f"bow{sd}", rows, "plate", "stirrup", b, "Strzemiona", closed=True, share="bow")
            st.pieces[-1].tube_path = [L.vec(np.mean(r, 0)) for r in rows]
            # the leather: from the top of the bow in to the shoulder and back under the flap
            p1, p2 = self.ch(3.62, 84, 0.04)[0], self.ch(3.84, 98, 0.02)[0]
            path = np.array([V(0.93, 3.36, -1.57), V(0.80, 3.50, -1.55), p1, p2])
            rows = np.array([[q + V(x, 0.02 * x, z) for x, z in ((-0.02, -0.065), (0.02, -0.065), (0.02, 0.065), (-0.02, 0.065))]
                             for q in path]) * m
            st.grid(f"sleeve{sd}", rows, "hide", "strap", b, "Strzemiona", closed=True, share="sleeve",
                    caps=(rows[0].mean(0), None))
            st.pieces[-1].tube_path = [L.vec(np.mean(r, 0)) for r in rows]

    def sk(self, y, z, off=0.0):
        """Flank skirt point (the +X side): x by height, bulging over the horse's own stirrup, closed fore and aft."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        x = np.interp(y, [2.12, 2.45, 2.60, 2.70, 2.77, 2.81], [1.25, 1.22, 1.15, 1.06, 1.03, 0.60])
        g = smooth(-1.58, -1.32, z) * smooth(-0.55, -0.85, z)
        g = g * np.where(y > 2.73, smooth(-0.84, -0.92, z), 1.0)  # near the flap only the old leather's own width
        a = np.arange(60.0, 140.0, 4.0)
        base = np.zeros(y.shape)
        for i in np.ndindex(y.shape):  # the horse's side at this height
            w = self.br(max(z[i], -1.33), a)[0]
            base[i] = np.interp(-y[i], -w[:, 1], w[:, 0]) + (0.025 if y[i] < 2.73 else -0.01 if y[i] < 2.8 else -0.05)
        return np.stack([base + (np.maximum(x + off, base + off) - base) * g, y, z], -1)

    def skirt(self):
        """The flank skirt between the breastplate and the girth: a leather panel hung from under the flap, with a row of
        scale and torn lining like the breastplate's. It hides the horse's own stirrup, so its lower half moves with that
        one and never lets it out."""
        st, r = self.st, np.random.default_rng(8)
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            s = self.stir & (np.sign(st.m.pos[:, 0]) == sd)
            hang = L.point_bind(st, st.m.pos[s].mean(0), s, 600)

            def bind(pos, hang=hang):
                k = smooth(2.86, 2.60, pos[:, 1])[:, None]
                return self.b_barrel(pos) * (1 - k) + hang(pos) * k
            y = np.array([2.20, 2.34, 2.48, 2.60, 2.69, 2.77, 2.83])
            z = np.array([-1.58, -1.45, -1.32, -1.09, -0.85, -0.70, -0.55])
            P0 = self.sk(y[:, None], z[None])
            N = L.grid_normals(P0, V(1, 0.2, 0))
            st.plate(f"skirt{sd}", (P0 * m)[:, ::sd], "hide", "flap", bind, "Fartuch", (N * m)[:, ::sd], thick=0.03, sides="blr",
                     dens=0.8)
            for j, (y0, zs) in enumerate(((2.25, (-1.42, -1.20, -0.98, -0.76)),)):
                for q, z0 in enumerate(zs):
                    p = self.sk(y0, z0, -0.05)
                    n = unit(np.cross(self.sk(y0, z0 + 0.04) - self.sk(y0, z0 - 0.04), self.sk(y0 - 0.04, z0) - self.sk(y0 + 0.04, z0)))
                    n = n * np.sign(n[0])
                    w = bind((p * m)[None])
                    self.add_scale(560 + j * 10 + q + 50 * (sd > 0), p * m, n * m, V(0, -1, 0), 0.30, 0.27, 0.0,
                                   lambda pos, w=w: np.repeat(w, len(pos), 0), "Fartuch", int(r.choice(5, p=MIX)))
            z = np.linspace(-1.50, -0.66, 8)
            p = self.sk(2.20, z, -0.07)
            n = unit(self.sk(2.20, z, 0.1) - p + V(1e-3, 0, 0))
            self.hem(f"skirthem{sd}", p * m, n * m, np.broadcast_to(V(0, -1, 0), p.shape), bind, "Fartuch", 0.16, 0.02, 4, 11 + sd, 0.16)

    # ------------------------------------------------------------------------------------------------ baggage
    def ringed(self, name, c, ax, radii, slot, style, bind, part, cols=10, share=None, y=1.0):
        """A short barrel along a curved line of centres."""
        rows = []
        for q, (p, r) in enumerate(zip(c, radii)):
            a = unit(c[min(q + 1, len(c) - 1)] - c[max(q - 1, 0)])
            u = unit(np.cross(V(0, 0, 1), a))
            w = np.cross(a, u)
            rows.append([p + (u * math.cos(t) * y + w * math.sin(t)) * r for t in np.linspace(0, 2 * math.pi, cols + 1)[:-1]])
        return self.st.grid(name, np.array(rows), slot, style, bind, part, closed=True, uv="norm", share=share,
                            inside=c[len(c) // 2])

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
            ring2 = [e + a * 0.02 + (u * math.cos(t) + w * math.sin(t)) * 0.12 for t in np.linspace(0, 2 * math.pi, 11)[:-1]]
            p = st.grid(f"rollend{sd}", np.array([ring, ring2]), "felt", "rollend", b, "Juki", closed=True, uv="norm",
                        inside=e - a * 2, caps=(None, e + a * 0.012), share="rollend")
            del p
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

    def link(self, name, p, d, n, s, bind, part, share="link", m=5, wire=0.17):
        """A real chain link: a stretched ring of three-sided wire."""
        d = unit(d)
        n = unit(n - d * (n @ d))
        x = np.cross(d, n)
        rows = []
        for t in np.linspace(0, 2 * math.pi, m + 1) + math.pi / m:
            e = d * math.cos(t) * s * 0.80 + x * math.sin(t) * s * 0.5
            o = unit(d * math.cos(t) * 0.8 + x * math.sin(t))
            w = s * wire
            rows.append([p + e + o * w, p + e - o * w * 0.6 + n * w, p + e - o * w * 0.6 - n * w])
        self.st.grid(name, np.array(rows), "plate", "iron", bind, part, closed=True, uv="norm", inside=p, share=share)
        self.st.pieces[-1].tube_path = [L.vec(np.mean(r, 0)) for r in rows]

    def chain(self):
        """The chain that held the beast: a coil on a hook on the left flank, its end hanging loose. Two turns
        of real links, every other one edge-on, nothing filled in behind them."""
        st, b = self.st, self.rigid(V(-0.7, 3.2, 0.62), self.croup_skin)
        p, n = self.cr(0.20, -0.50, 0.14)
        self.hook = p
        dn = unit(V(0, -1, 0) - n * (V(0, -1, 0) @ n))
        x = np.cross(dn, n)
        for k, (rx, ry, tl, o, m, v) in enumerate(((0.155, 0.245, -0.25, 0.035, 8, 4), (0.235, 0.34, 0.26, 0.060, 11, 5))):
            t = np.linspace(0, 2 * math.pi, 200)
            dx, dd = x * math.cos(tl) + dn * math.sin(tl), dn * math.cos(tl) - x * math.sin(tl)

            def turn(q):
                return p + n * (o + 0.02 * math.sin(3 * q)) + dd * ry + dx * rx * math.cos(q) + dd * ry * math.sin(q)
            pts = np.array([turn(q) for q in t])  # links at even steps of the turn's length
            ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
            for j in range(m):
                q = np.interp((j + 0.5) / m * ln[-1], ln, t)
                tan = unit(turn(q + 0.02) - turn(q - 0.02))
                side = np.cross(tan, n)
                self.link(f"turn{k}_{j}", turn(q), tan, n + side * 0.35 if j % 2 else side + n * 0.35,
                          ln[-1] / m * 0.86, b, "Lancuch", m=v, wire=0.20)
        q = p + n * 0.12 + dn * 0.66 - x * 0.05
        for k in range(3):
            self.link(f"link{k}", q, dn + x * 0.12 * (-1) ** k, n if k % 2 else x, 0.100, b, "Lancuch", m=4)
            q = q + dn * 0.120 + x * 0.008
        self.link("hook", p + n * 0.04 - dn * 0.02, dn, x, 0.10, b, "Lancuch", m=4)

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
            mid = (e + p) / 2 + n * 0.10
            self.st.tube(f"thong{sd}", [e, mid, p - dn * 0.04], 0.022, "hide", "thong", b, "Kly", sides=4, share="thong",
                         cap=False)

    def build(self):
        self.crinet()
        self.chamfron()
        self.peytral()
        self.saddle()
        self.baggage()
        self.lining()
        self.cloak()
        self.spines()
        return self.st


# the scales the lance and the dragon's own fire spoiled (row from the tail, place across)
HURT = {(7, 6): "scale_crack", (4, 2): "scale_crack", (5, 7): "scale_burnt", (6, 7): "scale_burnt", (8, 2): "scale_burnt"}
GEAR = "gear_mountskin_dragonslayer"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--variant", default="v4")
    a.add_argument("--out", default="/tmp/kz4/out")
    a.add_argument("--only", default="")
    a.add_argument("--fast", action="store_true")
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import lux_board as B
    MG.reset()
    h = Horse()
    st = h.build()
    st.density = G.pack(st.pieces, L.ATLAS, 4, mode="guillotine")
    baked = L.Baked(st, GEAR)
    frames = B.poses(h, a.out)
    L.settle(L.Clash(st.m, baked, h.coat, B.NOT_WORN), [f for _, f in frames])
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1))
    paths = L.texture(st, baked, styles(), a.out, a.variant, ao=8 if a.fast else 24)
    glb = os.path.join(a.out, f"{a.variant}_{GEAR}.glb")
    tris, verts = baked.export(glb, paths)
    B.run(h, baked, paths, a, frames, dict(glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts,
                                   czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1)))


if __name__ == "__main__":
    main()
