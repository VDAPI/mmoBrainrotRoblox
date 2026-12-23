"""Barwy Pogromcy Smoka (postac.kon_zbroja, mountskin_dragonslayer): the horse of a knight who killed a dragon and
wears it. Signature: a cloak of real dragon scale over the croup, edged with the beast's own back spines, behind a
ruff of overlapping steel plates on the neck. Small things: a chamfron with one broken dragon horn, a war saddle with a
high cantle, a bedroll, a satchel, a coiled chain, two fangs on thongs. The house blue shows only as lining and fringe.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I kon_pogromca.py --variant v2 --out DIR [--only sheet,close,...] [--fast]

v1a: scale cloak, bottle green. v1b: a steel crupper of articulated plates with graphite scale let in. v2: the choice."""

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
BLUE, BLUE_L, BLUE_D = "#34507E", "#4C6A9C", "#1B2E52"
HIDE = "#4A3022"
HIDE_D = "#2C1D15"
BRASS = "#A98648"
BONE, BONE_D = "#D8CBAE", "#6E5C42"
GREENS = ("#122620", "#1C3826", "#0D1D1B", "#2A4C31", "#162C27")
GRAPH = ("#30363D", "#3B434B", "#282D34", "#434B50", "#333B3F")

for _s, _p in (("scale", (0.56, 0.0, 0.0, 0.0)), ("bone", (0.55, 0.0, 0.0, 0.0)), ("felt", (0.92, 0.0, 0.0, 0.0)),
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


def styles(v):
    cols = GRAPH if v == "v1b" else GREENS
    rim = "#8C989E" if v == "v1b" else "#869A84"
    st = {}
    for i, c in enumerate(cols):
        st["scale%d" % i] = dict(kind="cloth", col=c, weave=0.0, mottle=0.16, fold_amount=0.0, edge_light=0.0, layers=[
            lay_scale(rim, i), lay_nothing])
    st["hide"] = dict(kind="cloth", col="#1E352B", weave=0.0, mottle=0.2, fold_amount=0.0, edge_light=0.0, layers=[])
    st["spine"] = dict(kind="cloth", col="#3A3A32", weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#22261F"), (0.25, "#3D4234"), (0.6, "#8C8062"), (1, "#E2D6B8")]), L.lay_ridges(7, 4, 0.26, 4)])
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
    st["chamfron"] = steel(11, soot=[(0.70, 0.40, 0.30, 0.9)], dents=8, wear=40, dens=1.4,
                           rivets=dict(where="edges", offset=0.045, spacing=0.12), layers=[lay_flute_mid(0.05)])
    st["eye"] = steel(12, dents=0, wear=6)
    st["poll"] = steel(13, dents=3, rivets=dict(where="bottom", offset=0.045))
    st["collar"] = steel(14, dents=1, wear=8, rivets=dict(where="bottom", offset=0.04, spacing=0.08))
    st["peytral"] = steel(15, soot=[(0.6, 0.15, 0.32, 0.9)], dents=6, wear=40,
                          rivets=dict(where="edges", offset=0.05),
                          layers=[L.lay_scales(L.box_region(-0.62, 0.62, 0.20, 0.80, 0.09), 0.14, 0.11, seed=3, **inlay)])
    st["shoulder"] = steel(16, dents=3, layers=[lay_fan()], rivets=dict(where="bottom", offset=0.05), soot=[(-0.6, 0.3, 0.25, 0.8)])
    st["crup"] = steel(17, dents=5, rivets=dict(where="bottom", offset=0.05),
                       layers=[L.lay_scales(L.inset_region(0.10), 0.15, 0.12, seed=5, **inlay)])
    st["cantle"] = steel(18, dents=5, wear=30, rivets=dict(where="top", offset=0.05, spacing=0.10, col=BRASS),
                         layers=[L.lay_scales(L.box_region(-0.72, 0.72, 0.22, 0.74, 0.07), 0.13, 0.10, seed=7, **inlay)])
    st["pommel"] = steel(19, dents=3, wear=16, rivets=dict(where="top", offset=0.045, spacing=0.09, col=BRASS))
    st["stirrup"] = steel(20, dents=1, wear=10, col="#5E646B")
    st["iron"] = steel(21, dents=0, wear=6, col=STEEL_D)
    st["links"] = dict(kind="steel", col="#7A8087", rims=False, recess=1.4, grime=0.5, layers=[lay_chain()])
    st["seat"] = leather("#5A3826", 1, layers=[lay_pads()], rub=0.45)
    st["padded"] = leather("#5A3826", 2)
    st["flap"] = leather("#4C2F20", 3, layers=[L.lay_stitches((0.07,), seed=4)], rub=0.42)
    st["strap"] = leather(HIDE_D, 4, rub=0.30)
    st["bag"] = leather("#5E4027", 5, rub=0.5)
    st["thong"] = dict(kind="leather", col=HIDE_D, layers=[])
    st["roll"] = dict(kind="cloth", col="#6A5C49", weave=0.05, weave_period=0.05, mottle=0.12, slub=0.05, fold_amount=0.3,
                      layers=[ZL.lay_wool_folds(0.18, 0.12), ZL.lay_wear(0.2, 0.2)])
    st["rollend"] = dict(kind="cloth", col="#5C4F3E", weave=0.08, mottle=0.1, fold_amount=0.0, layers=[lay_spiral()])
    st["lining"] = dict(kind="cloth", col=BLUE, weave=0.09, weave_period=0.028, diag=True, mottle=0.12, slub=0.04,
                        fold_amount=0.42, layers=[ZL.lay_wool_folds(0.25, 0.06), ZL.lay_wear(0.25, 0.12),
                                                  ZL.lay_band("bottom", 0.025, BLUE_D, BLUE_L, motif=None, lines=1,
                                                              offset=0.02)])
    st["fringe"] = dict(kind="cloth", col=BLUE_L, weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0,
                        layers=[lay_threads()])
    st["cap"] = dict(kind="brass", col="#7E6435", patina=0.7)
    st["nail"] = dict(kind="brass", col=BRASS, patina=0.45)
    return st


def lay_nothing(cv):
    pass


def lay_scale(rim, seed):
    """One big scale (rows: 0 = tip, up to the root under its neighbour): dark at the root, a keel that catches light,
    a pale worn rim, fine growth lines round the tip."""
    def f(cv):
        a = np.abs(cv.U * 2 - 1)
        b = cv.V
        rg = np.random.default_rng(seed + 40)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.03), rg)
        gr = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.012), np.random.default_rng(seed + 7))
        cv.mul((1.48 - 1.18 * smooth(0.08, 0.62, b)) * (0.94 + 0.12 * gr))
        # horn grown in plates: a few hard steps parallel to the free edge, the outer band polished
        rim_d = np.minimum(1 - a, b * 1.6)
        for o, k in ((0.10, 0.55), (0.24, 0.32), (0.40, 0.20)):
            d = rim_d - o - 0.02 * n
            cv.mul(1 - k * np.exp(-(d / 0.022) ** 2))
            cv.img = L.mix(cv.img, rim, k * 0.35 * np.exp(-((d + 0.05) / 0.03) ** 2))
            cv.hgt = cv.hgt - 0.5 * k * np.exp(-(d / 0.022) ** 2)
        # a sharp keel: lit on one side, dark on the other, gone before the root
        x = cv.U * 2 - 1
        kl = (1 - smooth(0.45, 0.75, b)) * smooth(0.12, 0.25, b)
        cv.img = L.mix(cv.img, rim, 0.42 * kl * np.exp(-((x + 0.035) / 0.035) ** 2))
        cv.mul(1 - 0.45 * kl * np.exp(-((x - 0.05) / 0.045) ** 2))
        edge = np.maximum(np.exp(-(1 - a) / 0.035), np.exp(-b / 0.05)) * np.clip(0.65 + 0.6 * n, 0, 1)
        cv.img = L.mix(cv.img, rim, edge * 0.85)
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
    def __init__(self, v):
        self.v = v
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
        nv, nu = 40, 60
        zz = np.linspace(-1.0, 0.7, nv)
        th = np.radians(np.linspace(-60, 240, nu))
        org = np.stack([np.zeros((nv, nu)), np.full((nv, nu), 3.0), np.repeat(zz[:, None], nu, 1)], -1)
        d = np.stack([np.broadcast_to(np.cos(th), (nv, nu)), np.broadcast_to(np.sin(th), (nv, nu)), np.zeros((nv, nu))], -1)
        sad = ~tail & np.isin(gr, ["torso", "limb", "head"]) & ~stir & ~lea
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

    def add_scale(self, i, p, n, d, w, ln, lift, bind, part, k=None):
        """A big keeled scale: root at p, tip along d. Four rows, rounded to a blunt point."""
        n = unit(n)
        d = unit(d - n * (d @ n))
        s = np.cross(n, d)
        rows = []
        for a, hw, h, kh in ((1.0, 0.07, -0.018, 0.0), (0.80, 0.34, 0.0, 0.040), (0.46, 0.51, 0.0, 0.065),
                             (-0.34, 0.50, -0.03, 0.02)):
            c = p + d * ln * a + n * (lift * (a + 0.12) + h)
            rows.append([c - s * w * hw, c + n * kh, c + s * w * hw])
        k = i % 5 if k is None else k
        self.st.grid(f"scale{i}", np.array(rows), "scale", "scale%d" % k, bind, part, uv="norm", share="scale%d" % k,
                     inside=p - n * 3, dens=3.0)

    def spine_blade(self, i, p, n, back, h, w, bind, part, th=0.05):
        """One back spine: a flat hooked blade, thick at the root."""
        n, b = unit(n), None
        b = unit(back - n * (back @ n))
        s = np.cross(n, b)
        rows = []
        for a, ww, tt in ((-0.10, 1.0, 1.25), (0.22, 0.86, 1.0), (0.62, 0.50, 0.7), (0.90, 0.20, 0.4)):
            c = p + n * h * a + b * h * 0.55 * a * a
            rows.append([c - b * w * ww * 0.5, c + s * th * tt, c + b * w * ww * 0.5, c - s * th * tt])
        tip = p + n * h * 1.02 + b * h * 0.62
        self.st.grid(f"spine{i}", np.array(rows), "bone", "spine", bind, part, closed=True, uv="norm", share="spine",
                     inside=p + n * h * 0.3, caps=(None, tip), dens=1.6)

    def cloak(self):
        st, r = self.st, np.random.default_rng(5)
        vs = np.concatenate([[0.0], np.linspace(0.08, 1.0, 11)])
        ts = np.linspace(-1, 1, 21)
        P0, N = self.cr(vs[:, None], ts[None, :], 0.018)
        st.plate("hide", P0, "hide", "hide", self.b_croup, "Plaszcz", N, thick=0.02, dens=0.35, uv="norm")
        # scales: rows across, laid from the tail forward, so every row covers the roots of the one behind it
        i = 0
        nrow = 10
        for j in range(nrow):
            v = 0.955 - j * (0.93 / nrow)
            c, _ = self.cr(v, np.linspace(-1, 1, 41))
            arc = np.linalg.norm(np.diff(c, axis=0), axis=1).sum()
            n = 9 + j % 2  # one count all the way down: an even stagger leaves no gaps between the tips
            for q in range(n):
                t = -1 + 2 * (q + 0.5) / n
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
                self.add_scale(i, pt, nn, d, 1.24 * arc / n * r.uniform(0.97, 1.05), 0.54 * big * r.uniform(0.97, 1.08),
                               0.095, self.rigid(pt, self.croup_skin), "Plaszcz", int(r.integers(0, 5)))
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
                self.add_scale(i, pt, nn, unit(a - b2) + unit(a3 - b3) * 0.45, 0.36, 0.34, 0.06,
                               self.rigid(pt, self.croup_skin), "Plaszcz", int(r.integers(0, 5)))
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
                h = (0.25 + 0.20 * math.sin(math.pi * v) ** 1.5) * r.uniform(0.82, 1.18)
                self.spine_blade(k, p, n * 0.9 + down * 0.25, bk * 0.8 + down * 0.6, h, 0.20 * (0.75 + h),
                                 self.rigid(p, self.croup_skin), "Kolce", 0.045)
                k += 1

    def hem(self, name, path, nrm, out, bind, part, drop=0.20, amp=0.05, waves=9, seed=1, fr=0.10):
        """Cloth that shows under an edge: `path` its upper line (hidden), `out` the way it leaves the edge; folds are
        real, pushed only outward, deeper toward the hem; a short thread fringe follows them."""
        n = len(path)
        r = np.random.default_rng(seed)
        q = np.linspace(0, 1, n)
        ph = q * waves * 2 * math.pi + 1.1 * np.sin(q * 9 + seed)
        w = (0.5 + 0.5 * np.sin(ph)) * (0.7 + 0.3 * np.sin(q * 17 + seed))
        rows, fold = [], []
        dn = unit(out + V(0, -0.35, 0))
        for a in (1.0, 0.62, 0.30, 0.0):
            rows.append(path + dn * drop * a + nrm * (0.012 + amp * a * w)[:, None])
            fold.append(np.clip((w - 0.45) * 1.8 * a, -1, 1))
        self.st.grid(name, np.array(rows), "felt", "lining", bind, part, inside=path.mean(0) - nrm.mean(0) * 5,
                     fold=np.array(fold), dens=0.9)
        # back of the hem, seen from low cameras
        self.st.grid(name + "_in", np.array([rows[0] - nrm * 0.012, rows[2] - nrm * 0.02])[:, ::2], "felt", "lining",
                     bind, part, inside=path.mean(0) + nrm.mean(0) * 5, dens=0.4)
        top = np.repeat(rows[0], 2, 0)[1:-1] - nrm.repeat(2, 0)[1:-1] * 0.004
        dn2 = dn.repeat(2, 0)[1:-1]
        ln = fr * r.uniform(0.75, 1.2, len(top))
        ln[::2] *= 0.45
        self.st.grid(name + "_fr", np.array([top + dn2 * ln[:, None], top - dn2 * 0.012]), "felt", "fringe", bind, part,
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
            self.hem(f"hem{sd}", p + out * shift, n, out, self.b_croup, "Podszycie", 0.32, 0.06, 9, 3 + sd, 0.13)

    def crupper_plates(self):
        """v1b: the croup under articulated steel, scale let into every plate."""
        for k in range(5):
            v0, v1 = 0.98 - k * 0.19, 0.98 - k * 0.19 - 0.25
            vs = np.linspace(v0, max(v1, 0.0), 3)
            ts = np.linspace(-1, 1, 17) * 0.94
            P0, N = self.cr(vs[:, None], ts[None], 0.07)
            P0 = P0 + N * np.array([0.055, 0.03, 0.0])[:, None, None]
            self.st.plate(f"crup{k}", P0, "plate", "crup", self.b_croup, "Plaszcz", N, thick=0.045, sides="blr")
        for sd in (-1, 1):
            r = np.random.default_rng(4)
            for j, v in enumerate(np.linspace(0.06, 0.94, 11)):
                pt, nn = self.cr(v, sd * 0.90, 0.06)
                a = self.cr(v, sd * 1.0)[0] - self.cr(v, sd * 0.9)[0]
                self.add_scale(200 + j + 20 * sd, pt, nn, unit(a) + V(0, 0, 0.35), 0.40, 0.42, 0.05,
                               self.rigid(pt, self.croup_skin), "Plaszcz", int(r.integers(0, 5)))
            for j, v in enumerate(np.linspace(0.30, 0.92, 6)):
                p, n = self.cr(v, sd * 0.30, 0.10)
                bk = unit(self.cr(min(v + .03, 1), sd * .3)[0] - self.cr(v - .03, sd * .3)[0])
                h = 0.30 + 0.14 * math.sin(math.pi * v)
                self.spine_blade(50 + j + 20 * sd, p, n, bk, h, 0.2, self.rigid(p, self.croup_skin), "Kolce")

    # ------------------------------------------------------------------------------------------------ neck
    def nk(self, s, t, off=0.0):
        """Neck point: s 0 withers .. 1 poll, t -1..1 round the crest (1 = 100 degrees)."""
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        u = (t * 100 + 105) / 210
        v = (s + 0.04) / 1.10
        return self.neck.at(v, u, off), self.neck.n(v, u)

    def crinet(self):
        st = self.st
        n = 6
        r = np.random.default_rng(2)
        ts = np.linspace(-1, 1, 15)
        for k in range(n):
            s0 = 0.06 + k * 0.152
            s1 = s0 + 0.225
            wd = 0.80 - 0.10 * k / n
            cusp = 0.045 * (1 - np.abs(ts) ** 1.5) - 0.03 * np.abs(ts) ** 2
            rows, nn = [], []
            for a, off in ((0.0, 0.15), (0.35, 0.095), (1.0, 0.055)):
                s = s0 + (s1 - s0) * a - cusp * (1 - a) * 1.2
                p, q = self.nk(s, ts * wd, off)
                rows.append(p)
                nn.append(q)
            mid = self.nk((s0 + s1) / 2, np.linspace(-0.6, 0.6, 7))[0]
            w = st.m.weights_for(mid, "neck", self.neck_skin, k=10).mean(0)

            def bind(pos, w=w):
                return np.repeat(w[None], len(pos), 0)
            bind.keep = self.neck_skin
            st.plate(f"lame{k}", np.array(rows), "plate", "lame%d" % k, bind, "Kryza", np.array(nn), thick=0.05,
                     roll=0.012, sides="blr")
            # scale showing from under the plate, the ruff's second layer
            if self.v != "v1b":
                for j, t in enumerate(np.linspace(-0.88, 0.88, 8) * wd):
                    if k == 0 and abs(t) < 0.0:
                        continue
                    c = 0.045 * (1 - abs(t / wd) ** 1.5) - 0.03 * abs(t / wd) ** 2
                    p, q = self.nk(s0 + 0.05 - c * 1.2, t, 0.085)
                    p2, _ = self.nk(s0 - 0.03 - c * 1.2, t, 0.085)
                    self.add_scale(400 + k * 10 + j, p, q, p2 - p, 0.25, 0.24, 0.02, bind, "Kryza", int(r.integers(0, 5)))
            # the crest: a spine on every plate
            p, q = self.nk(s0 + 0.09, 0.0, 0.07)
            dn = unit(self.nk(s0, 0.0)[0] - self.nk(s0 + 0.1, 0.0)[0])
            self.spine_blade(80 + k, p, q + dn * 0.1, dn, 0.36 - 0.035 * k, 0.22, bind, "Kryza", 0.04)

    # ------------------------------------------------------------------------------------------------ chest
    def ch(self, y, a, off=0.0):
        """Chest point at height y (studs), a = degrees round from the front (+ the horse's +X side)."""
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        return self.chest.at((y - 2.3) / 1.65, (a + 100) / 200, off), self.chest.n((y - 2.3) / 1.65, (a + 100) / 200)

    def peytral(self):
        st, r = self.st, np.random.default_rng(3)
        for sd in (-1, 1):  # shoulder plates, tucked under the breastplate
            a = np.linspace(30, 82, 7)
            f = (a - 30) / 52
            rows, nn = [], []
            for h, off in ((0, 0.11), (0.4, 0.075), (0.75, 0.06), (1, 0.05)):
                lo, hi = 2.62 + 0.10 * f + 0.22 * f ** 4, 3.42 + 0.05 * f - 0.26 * f ** 4
                p, q = self.ch(lo + (hi - lo) * h, a * sd, off)
                rows.append(p)
                nn.append(q)
            st.plate(f"shoulder{sd}", np.array(rows)[:, ::sd], "plate", "shoulder", self.b_chest, "Napiersnik",
                     np.array(nn)[:, ::sd], thick=0.05, roll=0.012)
            for j, aa in enumerate(np.linspace(38, 78, 5)):
                p, q = self.ch(2.70 + 0.16 * (aa - 30) / 52, aa * sd, 0.07)
                self.add_scale(500 + j + 10 * sd, p, q, V(0, -1, 0.15), 0.30, 0.30, 0.05,
                               self.rigid(p, self.chest_skin), "Napiersnik", int(r.integers(0, 5)))
            y = np.linspace(3.42, 3.22, 6)
            p, q = self.ch(y, np.linspace(100, 74, 6) * sd, 0.085)  # back to the saddle
            rows = np.stack([p - V(0, 0.055, 0), p + V(0, 0.055, 0)])
            st.plate(f"breaststrap{sd}", rows[:, ::sd], "hide", "strap", self.b_chest, "Napiersnik",
                     np.stack([q, q])[:, ::sd], thick=0.03, sides="tb")
            p, q = self.ch(3.24, 80 * sd, 0.12)
            self.buckle(f"breastb{sd}", p, q, V(0, 0, 1), 0.15, self.b_chest, "Napiersnik")
        a = np.linspace(-40, 40, 11)
        f = np.abs(a / 40)
        rows, nn = [], []
        for h, off in ((0, 0.18), (0.3, 0.13), (0.7, 0.11), (1, 0.10)):
            lo, hi = 2.54 + 0.22 * f ** 2, 3.44 - 0.12 * (1 - f) ** 2 - 0.10 * f ** 4
            p, q = self.ch(lo + (hi - lo) * h, a, off + 0.045 * (1 - f) ** 1.5)
            rows.append(p)
            nn.append(q)
        st.plate("breast", np.array(rows), "plate", "peytral", self.b_chest, "Napiersnik", np.array(nn), thick=0.06,
                 roll=0.015, dens=1.15)
        for j, aa in enumerate(np.linspace(-34, 34, 7)):
            p, q = self.ch(2.60 + 0.20 * (aa / 40) ** 2, aa, 0.12)
            self.add_scale(530 + j, p, q, V(0, -1, 0.1), 0.30, 0.36, 0.05, self.rigid(p, self.chest_skin), "Napiersnik",
                           int(r.integers(0, 5)))
        a = np.linspace(-76, 76, 40)
        p, q = self.ch(2.66 + 0.10 * np.abs(a / 76) ** 1.5, a, 0.04)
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
        return self.barrel.at((z + 1.0) / 1.7, (90 - a + 60) / 300, off), self.barrel.n((z + 1.0) / 1.7, (90 - a + 60) / 300)

    def saddle(self):
        st, b = self.st, self.b_saddle
        # flaps: long skirts of leather over the horse's old pad
        for sd in (-1, 1):
            a = np.linspace(38, 104, 6)
            z = np.linspace(-0.95, 0.42, 8)
            lo = 104 - 16 * np.abs((z + 0.26) / 0.69) ** 2.5
            A = 38 + (lo - 38)[None, :] * ((a - 38) / 66)[:, None]
            P0, N = self.br(z[None, :], A * sd, 0.05 + 0.07 * smooth(-0.65, -0.95, z)[None, :])
            P0, N = P0[::-1], N[::-1]
            st.plate(f"flap{sd}", P0[:, ::sd], "hide", "flap", b, "Siodlo", N[:, ::sd], thick=0.05)
            # girth strap and buckle over the flap
            for z0 in (0.06,):
                a = np.linspace(58, 172, 11) * sd
                c, nn = self.br(z0, a, 0.0)
                off = np.where(np.abs(a) < 106, 0.085, 0.045)
                c = c + nn * off[:, None]
                rows = np.stack([c - V(0, 0, 0.065), c + V(0, 0, 0.065)])
                st.plate(f"girth{sd}", rows, "hide", "strap", self.b_barrel if sd else b, "Siodlo", np.stack([nn, nn]),
                         thick=0.03, sides="tb")
                p, nn = self.br(z0, 84 * sd, 0.105)
                self.buckle(f"girthb{sd}", p, nn, V(0, 1, 0), 0.17, b, "Siodlo")
        # the seat
        zs = np.linspace(-0.86, 0.16, 8)
        u = np.linspace(-1, 1, 9)
        y0 = 4.10 + 0.18 * smooth(-0.55, -0.92, zs) + 0.22 * smooth(-0.15, 0.20, zs)
        hw = 0.40 + 0.08 * smooth(-0.8, 0.0, zs)
        rows = np.stack([np.stack([hw[j] * np.sin(u * 1.45) / math.sin(1.45), y0[j] - 0.50 * np.abs(u) ** 2.6,
                                   np.full(9, zs[j])], -1) for j in range(len(zs))])
        st.grid("seat", rows, "hide", "seat", b, "Siodlo", inside=V(0, 3.0, -0.3))
        # cantle: a high back that wraps round the rider, steel outside with scale let in
        ph = np.radians(np.linspace(-80, 80, 11))
        x, z = 0.54 * np.sin(ph), 0.02 + 0.25 * np.cos(ph)
        top = 4.24 + 0.52 * np.cos(ph) ** 0.8
        ot = np.stack([np.sin(ph), 0 * ph, np.cos(ph) * 0.8], -1)
        ot = unit(ot)
        base = np.stack([x, 3.56 + 0 * ph, z], -1)
        up = np.stack([x * 1.08, top, z + 0.13 * np.cos(ph)], -1)
        rows = np.stack([base + ot * 0.05, base * 0.55 + up * 0.45 + ot * 0.075, up + ot * 0.05])
        st.grid("cantle", rows, "plate", "cantle", b, "Siodlo", inside=V(0, 4.1, -0.5))
        rows = np.stack([base * 0.8 + up * 0.2 - ot * 0.03, base * 0.4 + up * 0.6 - ot * 0.06, up - ot * 0.02])
        st.grid("cantle_in", rows, "hide", "padded", b, "Siodlo", inside=V(0, 4.1, 1.5))
        st.tube("cantle_rim", up + V(0, 0.01, 0), lambda q: 0.052, "hide", "strap", b, "Siodlo", sides=6)
        # pommel
        ph = np.radians(np.linspace(-76, 76, 9))
        x = 0.36 * np.sin(ph)
        top = 4.10 + 0.40 * np.cos(ph) ** 0.8
        base = np.stack([x * 1.42, 3.56 + 0.10 * np.cos(ph), -1.00 - 0.15 * np.cos(ph)], -1)
        up = np.stack([x, top, -0.93 - 0.19 * np.cos(ph)], -1)
        ot = unit(np.stack([np.sin(ph) * 0.8, 0 * ph, -np.cos(ph)], -1))
        st.grid("pommel", np.stack([base + ot * 0.05, base * 0.5 + up * 0.5 + ot * 0.07, up + ot * 0.045]), "plate",
                "pommel", b, "Siodlo", inside=V(0, 4.0, 1.0))
        st.grid("pommel_in", np.stack([base - ot * 0.0, up - ot * 0.02]), "hide", "padded", b, "Siodlo",
                inside=V(0, 4.0, -3.0), dens=0.8)
        st.tube("pommel_rim", up + V(0, 0.01, 0), 0.045, "hide", "strap", b, "Siodlo", sides=6)
        self.stirrups()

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
        """Broad knight's stirrups built round the horse's own (they hang on its leathers and swing with them)."""
        st, p = self.st, self.st.m.pos
        for sd in (-1, 1):
            s = self.stir & (np.sign(p[:, 0]) == sd)
            lo, hi = p[s].min(0), p[s].max(0)
            c = (lo + hi) / 2
            bind = L.point_bind(st, c, s, 20)
            hx, hz = (hi[0] - lo[0]) / 2 + 0.02, (hi[2] - lo[2]) / 2 + 0.02
            y0 = lo[1] - 0.03
            # tread: a flared dish
            rows = []
            for k, y in ((0.88, y0), (1.04, y0 + 0.03), (1.0, y0 + 0.165), (0.80, y0 + 0.165)):
                rows.append([V(c[0] + hx * k * x, y, c[2] + hz * k * z) for x, z in
                             ((-1, -0.7), (-0.7, -1), (0.7, -1), (1, -0.7), (1, 0.7), (0.7, 1), (-0.7, 1), (-1, 0.7))])
            st.grid(f"tread{sd}", np.array(rows), "plate", "stirrup", bind, "Strzemiona", closed=True, inside=c,
                    caps=(V(c[0], y0, c[2]), None), share="tread")
            # bow
            t = np.linspace(-0.15, math.pi + 0.15, 9)
            path = np.stack([np.full(9, c[0]), y0 + 0.13 + 0.25 * np.clip(np.sin(t), 0, 1) ** 0.7,
                             c[2] + (hz + 0.012) * np.cos(t)], -1)
            rows = [[q - V(0.075, 0, 0) for q in path], [q - V(0.06, 0, 0) + unit(q - c) * 0.04 for q in path],
                    [q + V(0.06, 0, 0) + unit(q - c) * 0.04 for q in path], [q + V(0.075, 0, 0) for q in path]]
            st.grid(f"bow{sd}", np.array(rows), "plate", "stirrup", bind, "Strzemiona", inside=c, share="bow")

    # ------------------------------------------------------------------------------------------------ baggage
    def ringed(self, name, c, ax, radii, slot, style, bind, part, cols=12, share=None, y=1.0):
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
        top = self.cr(np.full(9, 0.16), x * 0.0)[0]
        c = np.stack([x, np.full(9, top[0][1] + 0.27) - 0.30 * np.abs(x) ** 2.2, np.full(9, 0.56)], -1)
        rad = np.array([0.155, 0.185, 0.175, 0.19, 0.182, 0.19, 0.175, 0.185, 0.155])
        self.ringed("roll", c, None, rad, "felt", "roll", b, "Juki")
        for sd, i in ((-1, 0), (1, 8)):
            e = c[i]
            a = unit(c[i] - c[i + sd * -1])
            u = unit(np.cross(V(0, 0, 1), a))
            w = np.cross(a, u)
            ring = [e + (u * math.cos(t) + w * math.sin(t)) * 0.155 for t in np.linspace(0, 2 * math.pi, 13)[:-1]]
            ring2 = [e + a * 0.02 + (u * math.cos(t) + w * math.sin(t)) * 0.12 for t in np.linspace(0, 2 * math.pi, 13)[:-1]]
            p = st.grid(f"rollend{sd}", np.array([ring, ring2]), "felt", "rollend", b, "Juki", closed=True, uv="norm",
                        inside=e - a * 2, caps=(None, e + a * 0.012), share="rollend")
            del p
        for sd in (-1, 1):
            j = 2 if sd < 0 else 6
            a = V(1, -0.25 * sd, 0)
            a = unit(a)
            u = unit(np.cross(V(0, 0, 1), a))
            w = np.cross(a, u)
            rows = [[c[j] + a * o + (u * math.cos(t) + w * math.sin(t)) * rr for t in np.linspace(0, 2 * math.pi, 13)[:-1]]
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

    def link(self, name, p, d, n, s, bind, part, share="link"):
        """A real chain link: a stretched ring of square wire."""
        d = unit(d)
        n = unit(n - d * (n @ d))
        x = np.cross(d, n)
        rows = []
        for t in np.linspace(0, 2 * math.pi, 9):
            e = d * math.cos(t) * s * 0.80 + x * math.sin(t) * s * 0.5
            o = unit(d * math.cos(t) * 0.8 + x * math.sin(t))
            w = s * 0.17
            rows.append([p + e + o * w, p + e + n * w, p + e - o * w, p + e - n * w])
        self.st.grid(name, np.array(rows), "plate", "iron", bind, part, closed=True, uv="norm", inside=p, share=share)
        self.st.pieces[-1].tube_path = [L.vec(np.mean(r, 0)) for r in rows]

    def chain(self):
        """The chain that held the beast: a coil on a hook on the left flank, its end hanging loose."""
        st, b = self.st, self.rigid(V(-0.7, 3.2, 0.62), self.croup_skin)
        p, n = self.cr(0.20, -0.50, 0.20)
        self.hook = p
        dn = unit(V(0, -1, 0) - n * (V(0, -1, 0) @ n))
        x = np.cross(dn, n)
        for k, (rx, ry, tl, o) in enumerate(((0.21, 0.31, 0.1, 0.02), (0.17, 0.27, -0.25, 0.085), (0.23, 0.33, 0.32, 0.055))):
            t = np.linspace(0, 2 * math.pi, 13)[:-1]
            dx, dd = x * math.cos(tl) + dn * math.sin(tl), dn * math.cos(tl) - x * math.sin(tl)
            path = [p + n * (o + 0.02 * math.sin(3 * q)) + dd * ry + dx * rx * math.cos(q) + dd * ry * math.sin(q) for q in t]
            st.tube(f"coil{k}", path, 0.052, "plate", "links", b, "Lancuch", sides=5, closed_path=True, share="coil")
        q = p + n * 0.12 + dn * 0.60 - x * 0.05
        for k in range(5):
            self.link(f"link{k}", q, dn + x * 0.12 * (-1) ** k, n if k % 2 else x, 0.088, b, "Lancuch")
            q = q + dn * 0.105 + x * 0.008
        self.link("hook", p + n * 0.04 - dn * 0.02, dn, x, 0.10, b, "Lancuch")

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
        if self.v == "v1b":
            self.crupper_plates()
        else:
            self.cloak()
            self.spines()
        return self.st


GEAR = "gear_mountskin_dragonslayer"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--variant", default="v2")
    a.add_argument("--out", default="/tmp/kz/out")
    a.add_argument("--only", default="")
    a.add_argument("--fast", action="store_true")
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import lux_board as B
    MG.reset()
    h = Horse(a.variant)
    st = h.build()
    st.density = G.pack(st.pieces, L.ATLAS, 4, mode="guillotine")
    baked = L.Baked(st, GEAR)
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1))
    paths = L.texture(st, baked, styles(a.variant), a.out, a.variant, ao=8 if a.fast else 24)
    glb = os.path.join(a.out, f"{a.variant}_{GEAR}.glb")
    tris, verts = baked.export(glb, paths)
    B.run(h, baked, paths, a, dict(glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts,
                                   czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1)))


if __name__ == "__main__":
    main()
