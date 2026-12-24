"""The base of the rich lion sets (mount_azgor): the lion's shells, the desert saddle, girth and stirrups that hide the
lion's own grey tack, their weights and styles, and the command line. The horse has its own (kon_baza.py); what does not
depend on the body (painters, buckles, links) is taken from there. A set subclasses `LionSet` and writes `signature`.

Facts of the lion every set must respect (model space of the mount, studs):
- the body stands at x 0.08, the rider at x 0: saddle and stirrups follow the rider, armour follows the body;
- the rider (BROAD_RIDE, hips 30 degrees apart): boots fill |x| 0.60-1.47, y 2.78-4.0, z -0.77..0.22, knees reach z -0.55;
- the mane reaches back to z -0.35 (y 3.8) and hangs down the chest to y 1.9: armour starts under it, never over it;
- the shoulders are free for armour at z -2.05..-0.95, y 2.1-3.45: nothing there may pass z -0.92 (the toes);
- a long cape lies over the croup: y 4.9 at z 1.4, 4.4 at 1.7, 3.8 at 2.3 in the middle; half a stud lower at |x| 0.8-1.3."""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import (HorseSet, lay_bow_rim, lay_light_rim, lay_pads, lay_quilt, lay_threads, leather,  # noqa: E402
                      lay_tooled)

G, K, P, ZL, MG = L.G, L.K, L.P, L.ZL, L.MG
CX = 0.08  # the middle of the lion's body
BRASS, BRASS_D, BRASS_E = "#AE8340", "#6F5226", "#E3C481"
CANVAS, TURQ, TURQ_D = "#D4BE8E", "#2F7F7A", "#1C4B4A"
LEATHER, LEATHER_D = "#5A3620", "#2E1C12"
CORD = "#8E7146"

for _s, _p in (("brassp", (0.50, 0.60, 0.0, 0.0)), ("canvas", (0.93, 0.0, 0.0, 0.0)), ("glaze", (0.28, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def brass(seed, layers=(), rivets=None, dents=4, wear=18, col=BRASS, patina=0.30, dens=1.0):
    """Hammered brass: tarnish in the hollows, dents, scratches, a bright rubbed edge."""
    lay = [L.lay_dents(dents, seed, (0.05, 0.11), 0.16)] + list(layers)
    if rivets:
        lay.append(ZL.lay_rivets(**dict(dict(offset=0.05, spacing=0.13, size=(0.012, 0.020), col=BRASS_E, seed=seed,
                                             skip=0.05, jitter=0.3), **rivets)))
    lay.append(ZL.lay_plate_wear(seed + 30, wear, 0.32, 0))
    lay.append(L.lay_edge_wear(BRASS_E, 0.6, 0.016, seed))
    return dict(kind="brass", col=col, patina=patina, density=dens, layers=lay)


def lay_lamellae(w=0.15, y0=0.10, y1=0.86, cord=TURQ, seed=1):
    """A lame made of narrow laced plates: each bulges, has a dark gap and a rounded foot; two holes with a cord over the
    joint at the top and one at the foot. y0, y1 = fractions of the height."""
    def f(cv):
        r = np.random.default_rng(seed)
        n = max(3, int(round(cv.W / w)))
        x = cv.U * n
        c = np.floor(x)
        a = (x - c - 0.5) * 2
        t = r.uniform(0.80, 1.16, n + 1)[np.clip(c.astype(int), 0, n)]
        v = cv.sv / cv.H
        on = smooth(y0 - 0.02, y0, v) * smooth(y1 + 0.02, y1, v)
        ww = cv.W / n
        foot = y0 + 0.13 * a ** 2  # rounded feet: the band under them is in shade
        low = 0.75 * smooth(foot + 0.015, foot - 0.015, v) * on
        cv.mul(1 + on * (t * (1.10 - 0.42 * a ** 2 - 0.16 * a) - 1))
        gap = np.exp(-((1 - np.abs(a)) * ww / 2 / 0.008) ** 2) * on
        cv.img = L.mix(cv.img, "#1A130B", np.clip(gap * 0.7 + low * 0.70, 0, 0.8))
        cv.hgt = cv.hgt + on * (0.9 * (1 - a ** 2) - 1.0 * gap - 1.0 * low)
        lip = np.exp(-((v - foot - 0.035) / 0.018) ** 2) * on
        cv.img = L.mix(cv.img, BRASS_E, lip * 0.55)
        for q, k in ((y1 - 0.12, 1.0), (y1 - 0.24, 1.0)):  # the lacing, across every gap
            d = np.hypot((1 - np.abs(a)) * ww / 2 / 0.034, (v - q) * cv.H / 0.014)
            m = (1 - smooth(0.75, 1.0, d)) * k
            cv.mul(1 - 0.5 * np.exp(-((d - 1.2) / 0.25) ** 2) * on)
            cv.img = L.mix(cv.img, cord, m * 0.95)
            cv.hgt = cv.hgt + 1.1 * m
    return f


def lay_enamel(y0, y1, col=TURQ, seed=2, chips=0.62):
    """A band of turquoise enamel let into the metal between two raised wires, chipped to the bare metal."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(seed))
        a, b = y0 * cv.H, y1 * cv.H
        d = np.minimum(np.minimum(cv.sv - a, b - cv.sv), cv.edge - 0.045 if not cv.closed else 9.0)
        k = smooth(0.0, 0.006, d) * (n < chips)
        cv.img = L.mix(cv.img, P.hexf(col), k * 0.93)
        cv.mul(1 + 0.22 * k * n)
        w = np.exp(-(d / 0.009) ** 2)
        cv.img = L.mix(cv.img, BRASS_E, w * 0.75)
        cv.hgt = cv.hgt + 0.9 * w - 0.35 * k
    return f


def lay_sun(cx=0.0, cy=0.5, r=0.16, rays=16, reach=0.42, core=TURQ, scale=None):
    """A beaten sun: a boss with a turquoise eye and tapering rays raised from the sheet. cx: -1..1, cy: 0..1; studs."""
    def f(cv):
        x, y = cv.su - cx * cv.W / 2, cv.sv - cy * cv.H
        d = np.hypot(x, y)
        a = np.arctan2(y, x) / (2 * math.pi) * rays
        g = np.abs(a - np.round(a)) * 2
        long = np.where(np.mod(np.round(a), 2) == 0, reach, reach * 0.72)
        t = np.clip((d - r * 1.25) / (long - r * 1.25), 0, 1)
        ray = (1 - smooth(0.62 * (1 - t) - 0.05, 0.62 * (1 - t) + 0.05, g)) * (d > r * 1.25) * (d < long)
        cv.mul(1 - 0.34 * np.exp(-((g - 0.70 * (1 - t)) / 0.12) ** 2) * (d > r * 1.2) * (d < long * 1.05))
        cv.img = L.mix(cv.img, BRASS_E, ray * 0.42)
        ring = np.exp(-((d - r) / 0.014) ** 2)
        cv.mul(1 - 0.45 * np.exp(-((d - r * 1.18) / 0.012) ** 2))
        cv.img = L.mix(cv.img, BRASS_E, ring * 0.75)
        eye = 1 - smooth(r * 0.60, r * 0.66, d)
        cv.img = L.mix(cv.img, core, eye * 0.95)
        cv.mul(1 + 0.5 * eye * np.exp(-(((x + r * 0.2) / (r * 0.3)) ** 2 + ((y - r * 0.25) / (r * 0.2)) ** 2)))
        cv.hgt = cv.hgt + 1.0 * ray * (1 - g) + 1.2 * ring + 0.8 * eye * (1 - (d / r) ** 2)
    return f


def lay_kilim(bands=("#8F3B2A", CANVAS, TURQ, "#C08A3C", "#3A2A20"), period=0.62, along="v", seed=3, fade=0.30):
    """A woven rug: bands of stepped lozenges and teeth in few faded colours. along = the way the bands follow each other."""
    def f(cv):
        r = np.random.default_rng(seed)
        q, p = (cv.sv, cv.su) if along == "v" else (cv.su, cv.sv)
        step = 0.022
        q, p = np.round(q / step) * step, np.round(p / step) * step  # knots
        t = np.mod(q / period, 1.0)
        c = [P.hexf(b) for b in bands]
        img = np.broadcast_to(c[0], cv.img.shape).copy()

        def put(m, col):
            img[m] = col
        put((t > 0.00) & (t < 0.06), c[4])
        put((t > 0.06) & (t < 0.12), c[1])
        put((t > 0.12) & (t < 0.17), c[4])
        big = (t > 0.17) & (t < 0.66)
        put(big, c[0])
        y = (t - 0.415) * period
        x = np.mod(p + 0.13, 0.26) - 0.13
        d = np.abs(x) + np.abs(y) * 0.95
        put(big & (d < 0.135), c[4])
        put(big & (d < 0.115), c[1])
        put(big & (d < 0.075), c[2])
        put(big & (d < 0.032), c[3])
        put((t > 0.66) & (t < 0.71), c[4])
        teeth = (t > 0.71) & (t < 0.92)
        put(teeth, c[2])
        put(teeth & (np.abs(np.mod(p, 0.12) - 0.06) < (t - 0.71) * 0.30), c[1])
        put(t > 0.92, c[3])
        lum = cv.img.mean(2, keepdims=True)
        lum = lum / max(1e-4, float(lum.mean()))
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), r)
        k = np.clip(fade + 0.35 * n, 0, 0.6)[..., None]
        img = img * (1 - k) + P.hexf("#B79F78")[None, None] * k * (0.55 + 0.45 * img.mean(2, keepdims=True) * 2)
        thread = 1 + 0.10 * np.sin(q / step * math.pi) * 0.5 + 0.07 * np.sin(p / step * math.pi * 2)
        cv.img = img * lum * thread[..., None]
        cv.hgt = cv.hgt + 0.12 * np.sin(q / step * 2 * math.pi)
    return f


def lay_stripes(cols=(TURQ,), period=0.42, share=0.36, along="u", seed=4, fade=0.35):
    """Wide woven stripes on canvas, bleached by the sun."""
    def f(cv):
        x = cv.su if along == "u" else cv.sv
        t = np.mod(x / period + 0.5, 1.0)
        i = np.floor(x / period + 0.5).astype(int) % len(cols)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.16), np.random.default_rng(seed))
        k = smooth(0.5 - share / 2 - 0.02, 0.5 - share / 2, t) * smooth(0.5 + share / 2 + 0.02, 0.5 + share / 2, t)
        thin = np.exp(-((np.abs(t - 0.5) - share / 2 - 0.07) / 0.015) ** 2)
        c = np.array([P.hexf(q) for q in cols])[i]
        a = np.clip(k * (0.92 - fade * np.clip(0.4 + n, 0, 1)) + thin * 0.6, 0, 1)[..., None]
        lum = cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean()))
        cv.img = cv.img * (1 - a) + c * lum * a
    return f


def lay_patches(spots, seed=5):
    """Sewn patches: (x -1..1, y 0..1, half width, half height studs, turn degrees, colour)."""
    def f(cv):
        for i, (px, py, hw, hh, turn, col) in enumerate(spots):
            x, y = cv.su - px * cv.W / 2, cv.sv - py * cv.H
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            a, b = x * c + y * s, -x * s + y * c
            d = np.minimum(hw - np.abs(a), hh - np.abs(b))
            k = smooth(0, 0.006, d)
            lum = cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean()))
            cv.mul(1 - 0.45 * np.exp(-((d + 0.012) / 0.012) ** 2))
            m = k[..., None]
            cv.img = cv.img * (1 - m) + P.hexf(col)[None, None] * lum ** 0.5 * m
            st = np.exp(-((d - 0.022) / 0.006) ** 2) * (np.modf(np.where(np.abs(hw - np.abs(a)) < np.abs(hh - np.abs(b)), b, a) / 0.05 + 50)[0] > 0.4)
            cv.img = L.mix(cv.img, "#4A3320", st * 0.85)
            cv.hgt = cv.hgt + 0.6 * k
    return f


def lay_dust(amount=0.35, up=0.45, seed=6, col="#B99B6A"):
    """Desert dust, thicker toward the lower edge."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), np.random.default_rng(seed))
        cv.img = L.mix(cv.img, col, amount * np.clip(1 - cv.V / up + 0.5 * n, 0, 1))
    return f


def lay_spiral(cols=(CANVAS, "#8F3B2A", TURQ), turns=4.5):
    """The end of a rolled rug."""
    def f(cv):
        d = np.hypot(cv.U - 0.5, cv.V - 0.5) * 2
        a = np.arctan2(cv.V - 0.5, cv.U - 0.5) / (2 * math.pi)
        q = d * turns + a + 9
        k = np.modf(q)[0]
        c = np.array([P.hexf(x) for x in cols])[np.floor(q).astype(int) % len(cols)]
        cv.img = c * (0.30 + 0.85 * np.sin(np.pi * k) ** 0.6)[..., None]
        cv.hgt = cv.hgt + 0.8 * np.sin(np.pi * k)
    return f


def palm_sun(d, at):
    """Tooled into the flap: half a sun over a dune with a palm, one bold picture."""
    a, b = at(0.56, 0.36)
    r = 0.20 * at.s
    d.pieslice((a - r, b - r, a + r, b + r), 180, 360, fill=255)
    for k in range(9):
        t = math.pi * k / 8
        p = [at(0.56 + math.cos(t + e) * q, 0.36 + math.sin(t + e) * q * 1.0) for e, q in ((-0.10, 0.25), (0, 0.44 if k % 2 == 0 else 0.36), (0.10, 0.25))]
        d.polygon(p, fill=255)
    d.polygon([at(x, y) for x, y in ((0.0, 0.10), (0.22, 0.27), (0.45, 0.31), (0.75, 0.24), (1.0, 0.31), (1.0, 0.20), (0.75, 0.13), (0.45, 0.20), (0.22, 0.15))], fill=255)


def palm_cut(d, at):
    w = int(0.014 * at.s)
    a, b = at(0.56, 0.36)
    for r in (0.15, 0.09):
        q = r * at.s
        d.arc((a - q, b - q, a + q, b + q), 180, 360, fill=255, width=w)
    d.line([at(x, y) for x, y in ((0.12, 0.17), (0.45, 0.255), (0.75, 0.185), (0.95, 0.25))], fill=255, width=w)


def base_styles():
    st = {}
    st["cantle"] = brass(18, [lay_sun(0, 0.60, 0.115, 16, 0.42)], dict(where="top", offset=0.05, spacing=0.10), 4, 26)
    st["pommel"] = brass(19, [lay_enamel(0.42, 0.72, seed=5)], dict(where="top", offset=0.045, spacing=0.09), 2, 14)
    st["stirrup"] = brass(20, [lay_enamel(0.16, 0.25, seed=6), lay_sun(0, 0.42, 0.030, 10, 0.085)], dict(where="edges", offset=0.035, spacing=0.09), 2, 16, col="#8D6A34")
    st["tread"] = brass(21, [], None, 1, 20, col=BRASS_D)
    st["seat"] = leather("#4F3120", 1, layers=[lay_pads()], rub=0.40, rub_col="#9A7650")
    st["padded"] = leather("#4F3120", 2, layers=[lay_quilt()], rub_col="#9A7650")
    for sd in (-1, 1):
        st["flap%d" % sd] = leather(LEATHER, 3, layers=[
            L.lay_stitches((0.15,), seed=4), lay_tooled(-sd, palm_sun, palm_cut, box=(-0.42, 0.10, 0.16, 0.86), raised="#8E5F3A"),
            lay_light_rim(col="#A67C50")], stitch=False, rub=0.30)
    st["strap"] = leather(LEATHER_D, 4, rub=0.30)
    st["bowrim"] = leather(LEATHER_D, 7, layers=[lay_bow_rim()], stitch=False, rub=0.0)
    st["pad"] = leather("#3E2718", 8, rub=0.3)
    st["rug"] = dict(kind="cloth", col="#C8B48C", weave=0.05, mottle=0.10, fold_amount=0.0, layers=[
        lay_kilim(period=0.52), lay_dust(0.25, 0.35)])
    st["tassel"] = dict(kind="cloth", col=CANVAS, weave=0.0, mottle=0.10, fold_amount=0.0, edge_light=0.0, layers=[
        lay_threads(), L.lay_grad([(0, "#7C6640"), (0.45, "#C7AE7A"), (0.62, "#2E1C12"), (0.70, TURQ), (1, TURQ)])])
    st["nail"] = dict(kind="brass", col=BRASS, patina=0.35, layers=[])
    st["cord"] = dict(kind="cloth", col=CORD, weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[])
    return st


# ---------------------------------------------------------------------------------------------------------- the lion
class LionSet:
    TREAD = V(1.055, 2.772, -0.315)  # under the middle of the rider's sole (+X side); its top must stay under y 2.784
    TOES = unit(V(0.57, 0, -0.82))  # where the foot points
    BARREL = 184

    buckle, link, ringed = HorseSet.buckle, HorseSet.link, HorseSet.ringed

    def __init__(self):
        st = self.st = L.Set("mount_azgor")
        m = st.m
        p, gr = m.pos, m.vgroup
        x = p[:, 0] - CX
        lab = self.lab = L.components(m)
        self.tail = (p[:, 2] > 1.86) | ((np.abs(x) < 0.13) & (p[:, 2] > 1.66) & (p[:, 1] > 2.9))
        own = np.zeros(len(p), bool)  # the lion's own saddle and rump studs: mine must hide them
        for c in np.unique(lab):
            s = lab == c
            if gr[s][0] == "torso" and 100 < s.sum() < 2000:
                own |= s
        self.hidden = own
        around = [c for c in np.unique(lab) if 800 < (lab == c).sum() < 3000]
        self.strap = np.isin(lab, around)  # its girth
        t = m.d["tex"].astype(float) / 255
        uv = np.clip((m.d["uv"] * 128).astype(int), 0, 127)
        c = t[uv[:, 1], uv[:, 0]]
        orange = (c[:, 0] > 0.62) & (c[:, 1] < c[:, 0] * 0.72)
        black = c.max(1) < 0.24
        self.mane = np.isin(gr, ["neck", "head"]) & (orange | black) & (p[:, 1] > 3.35) & (p[:, 2] < -0.3)

        def shell(mask, org, d, **kw):
            return L.Shell(m, L.face_mask(m, mask), org, d, **kw)
        # croup: rays fan back toward the tail
        nv, nu = 46, 72
        vv = np.linspace(0, 1, nv)
        th = np.radians(np.linspace(-42, 222, nu))
        z0 = 0.62 + 0.62 * np.clip(vv / 0.62, 0, 1)
        al = np.tan(np.radians(46 * smooth(0.45, 1.0, vv)))
        org = np.stack([np.full((nv, nu), CX), np.full((nv, nu), 2.62), np.repeat(z0[:, None], nu, 1)], -1)
        ring = lambda th, nv, nu: np.stack([np.broadcast_to(np.cos(th), (nv, nu)), np.broadcast_to(np.sin(th), (nv, nu)),  # noqa: E731
                                            np.zeros((nv, nu))], -1)
        body = np.isin(gr, ["torso", "limb"]) & ~self.tail
        self.croup = shell(body, org, ring(th, nv, nu) + al[:, None, None] * V(0, 0, 1), soft=1.6)
        self.croup_skin = body & (p[:, 2] > 0.35) & (p[:, 1] > 1.7)
        # barrel, all the way round
        nv, nu = 44, 74
        zz = np.linspace(-0.80, 1.20, nv)
        th = np.radians(np.linspace(90 - self.BARREL, 90 + self.BARREL, nu))
        org = np.stack([np.full((nv, nu), CX), np.full((nv, nu), 2.75), np.repeat(zz[:, None], nu, 1)], -1)
        self.barrel = shell(~self.tail & ~((p[:, 1] > 4.05)), org, ring(th, nv, nu), soft=1.2)
        self.barrel_skin = np.isin(gr, ["torso", "limb"]) & (p[:, 2] > -0.75) & (p[:, 2] < 1.2) & (p[:, 1] > 1.6)
        # the sides, seen straight from the side: shoulders, elbows, flanks
        self.sides = {}
        nv, nu = 44, 40
        yy, zz = np.linspace(1.9, 4.1, nv), np.linspace(-2.4, -0.4, nu)
        for sd in (-1, 1):
            org = np.stack([np.full((nv, nu), CX), np.repeat(yy[:, None], nu, 1), np.repeat(zz[None], nv, 0)], -1)
            self.sides[sd] = shell(np.ones(len(p), bool), org, np.broadcast_to(V(sd, 0, 0), (nv, nu, 3)), soft=1.2)
        self.shoulder_skin = np.isin(gr, ["neck", "limb"]) & (p[:, 2] < -0.6) & (p[:, 1] > 1.2) & (p[:, 1] < 3.5) & (np.abs(x) > 0.5)
        # the lion's own grey shoulder pads, which the top lame hides and follows
        self.pads = (gr == "neck") & (np.abs(x) > 0.92) & (p[:, 1] > 3.0) & (p[:, 1] < 3.72) & (p[:, 2] > -1.75) & (p[:, 2] < -0.75)
        # chest from the front, over the mane's beard
        nv, nu = 36, 50
        yy, ps = np.linspace(1.85, 3.4, nv), np.radians(np.linspace(-85, 85, nu))
        org = np.stack([np.full((nv, nu), CX), np.repeat(yy[:, None], nu, 1), np.full((nv, nu), -1.55)], -1)
        d = np.stack([np.broadcast_to(np.sin(ps), (nv, nu)), np.zeros((nv, nu)), np.broadcast_to(-np.cos(ps), (nv, nu))], -1)
        self.chest = shell((p[:, 2] < -1.2) & (gr != "head"), org, d, soft=1.4)
        self.chest_skin = (p[:, 2] < -1.4) & (p[:, 1] > 1.6) & (p[:, 1] < 3.4) & np.isin(gr, ["neck"])
        # nape: v from the withers to the crown, u round the mane
        nv, nu = 44, 56
        a, b = V(CX, 3.35, -0.75), V(CX, 4.15, -1.95)
        ax = unit(b - a)
        up = unit(V(0, 0.8, 0.6) - ax * (V(0, 0.8, 0.6) @ ax))
        s = np.linspace(-0.05, 1.05, nv)
        t = np.radians(np.linspace(-110, 110, nu))
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.sin(t)[None, :, None] * V(1, 0, 0) + np.cos(t)[None, :, None] * up, (nv, nu, 3))
        neck = (p[:, 2] < -0.3) & np.isin(gr, ["neck", "head", "torso"])
        self.neck = shell(neck, org, d, soft=1.6, tight=0.85)
        self.neck_skin = neck & (p[:, 1] > 3.3)
        # face from the front: v from the nose up to the brow
        nv, nu = 40, 40
        a, b = V(CX, 3.80, -2.35), V(CX, 4.72, -2.20)
        up = unit(V(0, 0.16, -1.0))
        s = np.linspace(-0.05, 1.05, nv)
        t = np.radians(np.linspace(-75, 75, nu))
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.sin(t)[None, :, None] * V(1, 0, 0) + np.cos(t)[None, :, None] * up, (nv, nu, 3))
        self.face = shell((p[:, 2] < -2.05) & (p[:, 1] > 3.5), org, d, soft=0.8)
        self.face_skin = (gr == "head") & (p[:, 2] < -2.3)
        # what may not come out through the gear: the coat. The mane may (hair over a strap is hair)
        # (nor count the paws, which fold up past the chest in the gallop, and the inside of the elbows, which slide over any girth)
        hair = (gr != "torso") & (gr != "limb") & (((p[:, 1] > 3.72) & (p[:, 2] < -0.3)) | ((p[:, 2] < -1.95) & (p[:, 1] > 3.3)))
        elbow = (p[:, 1] < 2.35) & (p[:, 2] < -0.45) & (p[:, 2] > -1.25) & ~self.strap
        self.coat = ~self.tail & ~self.mane & ~hair & (p[:, 1] > 0.62) & ~elbow & ~self.pads
        self.b_croup = L.surface_bind(st, self.croup_skin, 8)
        self.b_chest = L.surface_bind(st, self.chest_skin, 12)
        self.b_saddle = L.point_bind(st, V(CX, 3.5, 0.45), self.barrel_skin & (np.abs(x) < 0.45) & (p[:, 1] > 3.0), 40)
        self.b_barrel = L.surface_bind(st, self.barrel_skin, 8)
        self.b_neck = L.surface_bind(st, self.neck_skin, 12)
        self.b_head = L.bone_bind(st, "Head_2")

    def rigid(self, at, skin, k=12):
        return L.point_bind(self.st, np.asarray(at, float), skin, k)

    # ------------------------------------------------------------------------------------------------ surfaces
    def cr(self, v, t, off=0.0):
        """Croup: v 0 behind the saddle .. 1 over the tail; t -1 .. 0 the back .. 1 down the thigh."""
        v, t = np.broadcast_arrays(np.asarray(v, float), np.asarray(t, float))
        reach = 104 + 12 * smooth(0.0, 0.55, v)
        u = (90 - t * reach + 42) / 264
        return self.croup.at(v, u, off), self.croup.n(v, u)

    def br(self, z, a, off=0.0):
        """Barrel at z, a = degrees down from the back (+ to +X)."""
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        u = (self.BARREL - a) / (2 * self.BARREL)
        return self.barrel.at((z + 0.80) / 2.0, u, off), self.barrel.n((z + 0.80) / 2.0, u)

    def sh(self, sd, y, z, off=0.0):
        """The side of the lion at height y and z, from outside."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        v, u = (y - 1.9) / 2.2, (z + 2.4) / 2.0
        return self.sides[sd].at(v, u, off), self.sides[sd].n(v, u)

    def ch(self, y, a, off=0.0):
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        return self.chest.at((y - 1.85) / 1.55, (a + 85) / 170, off), self.chest.n((y - 1.85) / 1.55, (a + 85) / 170)

    def nk(self, s, t, off=0.0):
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        return self.neck.at((s + 0.05) / 1.1, (t * 110 + 110) / 220, off), self.neck.n((s + 0.05) / 1.1, (t * 110 + 110) / 220)

    def fc(self, s, t, off=0.0):
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        return self.face.at((s + 0.05) / 1.1, (t * 75 + 75) / 150, off), self.face.n((s + 0.05) / 1.1, (t * 75 + 75) / 150)

    def at_y(self, z, y, sd, off=0.0):
        """Barrel points at given heights (not angles): an edge that runs level whatever the belly does."""
        a = np.linspace(40, 150, 45)
        g = self.br(np.asarray(z)[:, None], a[None] * sd, off)[0]
        return np.array([[np.interp(-yy, -r[:, 1], r[:, k]) for k in range(3)] for yy, r in zip(y, g)])

    # ------------------------------------------------------------------------------------------------ small parts
    def tassel(self, name, p, dn, size, bind, part, sides=4):
        """A tassel: a knot, a wrapped neck, a skirt of threads."""
        dn = unit(dn)
        x = unit(np.cross(dn, V(0.3, 0.1, 1)))
        y = np.cross(dn, x)
        rows = [[p + dn * size * a + (x * math.cos(t) + y * math.sin(t)) * size * r for t in np.linspace(0, 2 * math.pi, sides + 1)[:-1]]
                for a, r in ((1.0, 0.24), (0.38, 0.17), (0.30, 0.09), (0.12, 0.17), (0.0, 0.05))]
        self.st.grid(name, np.array(rows), "canvas", "tassel", bind, part, closed=True, uv="norm", share="tassel",
                     inside=p + dn * size * 0.5, caps=(p + dn * size * 0.98, None), dens=2.0)

    def coin(self, name, p, n, r, bind, part, up=V(0, 1, 0)):
        """A brass coin: a thin six-sided lens, so it shows from both sides and catches light."""
        n = unit(n)
        u = unit(np.asarray(up) - n * (np.asarray(up) @ n))
        x = np.cross(u, n)
        e = [p + (x * math.sin(t) + u * math.cos(t)) * r for t in np.linspace(0, 2 * math.pi, 7)[:-1]]
        rows = np.array([e, e])
        self.st.grid(name, rows + np.array([-n * 0.006, n * 0.006])[:, None], "brassp", "coin", bind, part, closed=True,
                     uv="norm", share="coin", inside=p, caps=(p - n * 0.022, p + n * 0.022), dens=2.2)

    def disc(self, name, p, n, r, style, bind, part, up=V(0, 1, 0), seg=14, dome=0.06, th=0.05, dens=1.4):
        """A dished round plate with a real edge, painted as one picture (`style`)."""
        n = unit(n)
        u = unit(np.asarray(up) - n * (np.asarray(up) @ n))
        x = np.cross(u, n)
        g = np.linspace(-1, 1, 7)
        rows = []
        for b in g:
            row = []
            for a in g:
                # square to disc
                q = V(a * math.sqrt(1 - b * b / 2), b * math.sqrt(1 - a * a / 2), 0)
                d = np.hypot(q[0], q[1])
                row.append(p + (x * q[0] + u * q[1]) * r + n * (th + dome * (1 - d ** 2)))
            rows.append(row)
        nn = np.broadcast_to(n, (7, 7, 3))
        self.st.plate(name, np.array(rows), "brassp", style, bind, part, nn, thick=th, uv="norm", dens=dens)

    def bell(self, name, p, dn, r, bind, part):
        dn = unit(dn)
        x = unit(np.cross(dn, V(0.2, 0.1, 1)))
        y = np.cross(dn, x)
        rows = [[p + dn * r * a + (x * math.cos(t) + y * math.sin(t)) * r * q for t in np.linspace(0, 2 * math.pi, 7)[:-1]]
                for a, q in ((1.9, 0.55), (1.25, 1.0), (0.45, 0.72))]
        self.st.grid(name, np.array(rows), "nail", "bell", bind, part, closed=True, uv="norm", share="bell",
                     inside=p + dn * r, caps=(p + dn * r * 2.05, p), dens=1.8)

    # ------------------------------------------------------------------------------------------------ saddle
    @staticmethod
    def flap_low(z):
        q = (np.asarray(z, float) - 0.34) / 0.66
        return 101 - 13 * np.abs(q) ** 3

    def saddle(self):
        """A desert saddle: thin flaps close to the narrow waist (the rider's calves lie on them), a rug under them, a brass
        cantle low enough to leave the croup in view, a pommel with a cross as on a camel saddle."""
        st, b = self.st, self.b_saddle
        for sd in (-1, 1):
            z = np.linspace(-0.34, 1.02, 9)
            q = (z - 0.34) / 0.68
            rows = []
            for y, off in ((2.52 + 0.10 * np.abs(q) ** 3, 0.03), (2.64 + 0.10 * np.abs(q) ** 3, 0.015), (2.84 + 0.10 * np.abs(q) ** 3, -0.03)):
                p = self.at_y(z, y, sd, off)
                if off > 0:
                    p[:, 0] = sd * np.polyval(np.polyfit(q, p[:, 0] * sd, 3), q)
                rows.append(p)
            P0 = np.array(rows)
            N = L.grid_normals(P0, V(sd, 0, 0))
            st.plate(f"rug{sd}", P0[:, ::sd], "canvas", "rug", b, "Siodlo", N[:, ::sd], thick=0.03, sides="blr", uv="norm", share="rug", dens=1.2)
            z = np.linspace(-0.29, 0.94, 8)
            h = np.linspace(1, 0, 5)[:, None]
            a = 34 + (self.flap_low(z) - 34)[None] * h
            # (a soft swell over the lion's own girth buckle at the front, or `settle` pulls a spike out of the flap)
            P0, N = self.br(z[None], a * sd, 0.050 + 0.05 * np.exp(-((z[None] + 0.22) / 0.22) ** 2) * smooth(95, 70, a))
            st.plate(f"flap{sd}", P0[:, ::sd], "hide", "flap%d" % sd, b, "Siodlo", N[:, ::sd], thick=0.04, dens=1.5)
            self.girth(sd)
        lean = math.tan(math.radians(9))
        ph = np.radians(np.linspace(-82, 82, 11))
        co, si = np.cos(ph), np.sin(ph)
        y = 3.92 + 0.46 * co ** 0.8
        cb = self.br(0.98 + 0.12 * co, np.degrees(ph) * 0.68, 0.04)[0]
        ct = np.stack([0.02 + 0.60 * si, y, 0.98 + 0.14 * co + (y - 3.4) * lean], -1)
        co_ = unit(np.stack([si, 0 * si - lean, co * 0.8], -1))
        y = 3.92 + 0.34 * co ** 0.8
        pb = self.br(-0.19 - 0.09 * co, np.degrees(ph) * 0.50, 0.075 - 0.10 * co ** 6)[0]
        pt = np.stack([0.02 + 0.40 * si, y, -0.17 - 0.13 * co - (y - 3.5) * lean * 0.5], -1)
        po = unit(np.stack([si * 0.8, 0 * si, -co], -1))

        def bow(name, base, top, out, half, far):
            m = base * 0.45 + top * 0.55
            st.grid(name, np.stack([base + out * half, m + out * (half + 0.025), top + out * half]), "brassp", name, b,
                    "Siodlo", inside=V(0, 3.9, -far), dens=1.2)
            st.grid(name + "_in", np.stack([base - out * half, m - out * (half + 0.01), top - out * half]), "hide", "padded",
                    b, "Siodlo", inside=V(0, 3.9, far), dens=0.7)
            path = np.concatenate([base[:1], top, base[-1:]])
            st.tube(name + "_rim", path, half + 0.018, "hide", "bowrim", b, "Siodlo", sides=5)
        bow("cantle", cb, ct, co_, 0.045, 6.0)
        bow("pommel", pb, pt, po, 0.040, -4.0)
        self.cantle_top = ct
        # the cross of the pommel: a post and two arms with brass knobs
        c = pt[5] + V(0, -0.02, -0.01)
        for k, (d, ln) in enumerate(((V(0, 1, -0.12), 0.27), (V(0.92, 0.42, -0.05), 0.24), (V(-0.92, 0.42, -0.05), 0.24))):
            q = c + unit(d) * ln
            x, w = unit(np.cross(d, V(0, 0, 1))), V(0, 0, 1)
            rows = [[c + unit(d) * ln * a + x * r * math.cos(t) + w * r * 0.7 * math.sin(t) for t in np.linspace(0, 2 * math.pi, 7)[:-1]]
                    for a, r in ((0.0, 0.055), (0.55, 0.036), (0.72, 0.075), (1.0, 0.070))]
            st.grid(f"cross{k}", np.array(rows), "nail", "nail", b, "Siodlo", closed=True, uv="norm", share="cross",
                    inside=c + unit(d) * ln * 0.6, caps=(None, q + unit(d) * 0.05))
        u = np.linspace(-1, 1, 11)
        q = np.linspace(0, 1, 7)
        f = np.abs(u)
        z1 = np.interp(u * 0.56, 0.56 * si, 0.98 + 0.12 * co) - 0.01 + 0.06 * (1 - f ** 2)
        z0 = np.interp(u * 0.44, 0.44 * si, -0.18 - 0.10 * co) + 0.02
        z = z0[None] * (1 - q[:, None]) + z1[None] * q[:, None]
        crown = 3.93 + 0.12 * smooth(0.25, 0.0, q) + 0.13 * smooth(0.62, 1.0, q)
        edge, _ = self.br(z, 50 * np.sign(u)[None], 0.085)
        x = 0.02 + (edge[..., 0] - 0.02) * np.sin(f * 1.35) / math.sin(1.35)
        rows = np.stack([x, crown[:, None] - (crown[:, None] - edge[..., 1]) * f[None] ** 2.4, z], -1)
        st.plate("seat", rows, "hide", "seat", b, "Siodlo", L.grid_normals(rows, V(0, 1, 0)), thick=0.05, sides="lr")
        self.stirrups()

    def girth(self, sd):
        """The girth is laid on the lion's own strap (a ring from the saddle round the belly), a little wider, and hides it;
        both halves lap under the belly."""
        from scipy.ndimage import gaussian_filter1d
        st = self.st
        q = st.m.pos[self.strap] - V(CX, 2.75, 0)
        ang = np.degrees(np.arctan2(q[:, 0] * sd, q[:, 1]))
        r = np.hypot(q[:, 0], q[:, 1])
        a = np.linspace(50, 186, 35)
        R, Z = [], []
        for x in a:
            d = np.abs((ang - x + 180) % 360 - 180)
            s = d < 7
            R.append(np.percentile(r[s], 92) if s.any() else np.nan)
            Z.append((q[s, 2].min() + q[s, 2].max()) / 2 if s.any() else np.nan)
        R, Z = (np.interp(a, a[~np.isnan(A)], np.asarray(A)[~np.isnan(A)]) for A in (np.array(R), np.array(Z)))
        R, Z = gaussian_filter1d(R, 1.2, mode="nearest"), gaussian_filter1d(Z, 2.0, mode="nearest")
        i = np.arange(0, 35, 2)
        a, R, Z = a[i], R[i] + 0.035 + (0.02 * smooth(160, 176, a[i]) if sd > 0 else 0), Z[i]
        way = np.stack([np.sin(np.radians(a)) * sd, np.cos(np.radians(a)), 0 * a], -1)
        mid = V(CX, 2.75, 0) + way * R[:, None] + Z[:, None] * V(0, 0, 1)
        nn = L.grid_normals(np.stack([mid - V(0, 0, 0.17), mid + V(0, 0, 0.17)]), V(0, 0, 0) + way)
        rows = np.stack([mid - V(0, 0, 0.17), mid + V(0, 0, 0.17)])
        near = L.surface_bind(st, self.strap, k=6)
        legs = [i for i, n in enumerate(st.m.em_bones) if "Limb" in n or n.startswith("bone_")]

        def bind(pos, z=Z, mid=mid):  # both edges take the weights of the strap's middle: it keeps its width
            j = np.argmin(((pos[:, None, :2] - mid[None, :, :2]) ** 2).sum(-1), 1)
            w = near(mid[j])
            w[:, legs] *= 0.40  # the lion's own strap is skinned to its elbows and flaps like a board in the gallop: mine stays
            return w / w.sum(1, keepdims=True)
        st.plate(f"girth{sd}", rows[:, ::sd], "hide", "strap", bind, "Popreg", nn[:, ::sd], thick=0.03, sides="tb")
        i = int(np.argmin(np.abs(mid[:, 1] - 2.48)))
        self.buckle(f"girthb{sd}", mid[i] + nn[0, i] * 0.03, nn[0, i], V(0, 1, 0), 0.20, bind, "Popreg")

    def stirrups(self):
        """Broad desert stirrups: a sole plate with two side walls that rise to one eye over the instep. The whole foot stands
        in them, so nothing hangs beside it; the leather goes in front of the knee up under the pommel."""
        st, b = self.st, self.b_saddle
        fw = self.TOES
        ac = V(-fw[2], 0, fw[0])  # across, outward
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            c = self.TREAD + ac * 0.035
            pt = lambda a, s, y: (c + fw * a + ac * s + V(0, y, 0)) * m  # noqa: E731
            w = 0.325
            rows = []
            for a, y in ((-0.22, 0.03), (-0.08, 0.0), (0.12, 0.0), (0.33, 0.0), (0.44, 0.035)):
                k = 0.90 if a in (-0.22, 0.44) else 1.0
                rows.append([pt(a, s * w * k, y + h) for s, h in ((-1, 0), (1, 0), (1, -0.05), (-1, -0.05))])
            rows = np.array(rows)
            st.grid(f"tread{sd}", rows, "brassp", "tread", b, "Strzemiona", closed=True, inside=c * m, share="tread",
                    caps=(rows[0].mean(0), rows[-1].mean(0)))
            top = 0.68
            for e in (-1, 1):  # side walls: broad at the sole, drawn up to the eye
                g = []
                for a0, a1, y, s in ((-0.13, 0.43, -0.02, w), (0.05, 0.41, 0.12, w + 0.014), (0.20, 0.41, 0.36, w * 0.90), (0.285, 0.375, top - 0.06, w * 0.40)):
                    g.append([pt(a0 + (a1 - a0) * q, e * s, y) for q in (0, 0.5, 1)])
                g = np.array(g)
                n = np.broadcast_to(ac * e * m, g.shape)
                st.plate(f"wall{sd}{e}", g, "brassp", "stirrup", b, "Strzemiona", n, thick=0.03, sides="lr", uv="norm",
                         share="wall", dens=1.3)
                st.grid(f"wallin{sd}{e}", g - n * 0.03, "brassp", "tread", b, "Strzemiona", inside=c * m + ac * e * m * 5 + V(0, 0.3, 0),
                        uv="norm", share="wallin", dens=0.5)
            # the eye: a short bar over the instep, the leather looped round it
            rows = np.array([[pt(0.33 + dx, s, top - 0.06 + dy) for dx, dy in ((-0.045, -0.02), (0.045, -0.02), (0.045, 0.05), (-0.045, 0.05))]
                             for s in (-w * 0.42, w * 0.42)])
            st.grid(f"eye{sd}", rows, "brassp", "stirrup", b, "Strzemiona", closed=True, share="eye", inside=rows.mean((0, 1)),
                    caps=(rows[0].mean(0), rows[1].mean(0)))
            o = pt(0.33, 0, top)
            path = np.array([o - V(0, 0.09, 0), o + V(0, 0.06, 0), V(1.13, 3.53, -0.73) * m, V(0.86, 3.73, -0.75) * m, V(0.62, 3.91, -0.66) * m, V(0.36, 3.96, -0.24) * m])
            out = [ac * m, ac * m, V(sd * 0.6, 0.2, -0.8), V(sd * 0.7, 0.5, -0.5), V(sd * 0.7, 0.7, -0.2), V(sd * 0.6, 0.8, 0)]
            path[3] = self.at_y([-0.70], [3.66], sd, 0.06)[0]
            path[4] = self.at_y([-0.52], [3.70], sd, 0.05)[0]
            path[5] = self.br(-0.20, 40 * sd, 0.07)[0]
            path[2] = path[1] * 0.42 + path[3] * 0.58 + V(sd * 0.03, 0, -0.06)
            rows = []
            for i, q in enumerate(path):
                d = unit(path[min(i + 1, 5)] - path[max(i - 1, 0)])
                n = unit(out[i] - d * (out[i] @ d))
                if i < 2:
                    n = unit(fw * m)
                s = np.cross(d, n)
                hw, ht = (0.070, 0.055) if i < 2 else (0.055, 0.016)
                rows.append([q + s * hw + n * ht, q - s * hw + n * ht, q - s * hw - n * ht, q + s * hw - n * ht])
            rows = np.array(rows)
            st.grid(f"sleeve{sd}", rows, "hide", "strap", b, "Strzemiona", closed=True, share="sleeve", caps=(rows[0].mean(0), None))
            st.pieces[-1].tube_path = [L.vec(np.mean(r, 0)) for r in rows]

    def signature(self):
        """The set's own pieces."""

    def build(self):
        self.signature()
        self.saddle()
        return self.st


def run(make, styles, gear, title, old, variant, **cfg):
    """Build, fit in every pose, paint, export, boards. `make(variant)` gives the set."""
    a = argparse.ArgumentParser()
    a.add_argument("--variant", default=variant)
    a.add_argument("--out", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--fast", action="store_true")
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import lew_board as B
    B.setup(title=title, old=old, **cfg)
    MG.reset()
    h = make(a.variant)
    st = h.build()
    st.density = G.pack(st.pieces, L.ATLAS, 4, mode="guillotine")
    baked = L.Baked(st, gear)
    frames = B.poses(h, a.out)
    L.settle(L.Clash(st.m, baked, h.coat, B.NOT_WORN + ("Popreg", "Nagolenniki")), [f for _, f in frames], rounds=3 if a.fast else 6,
             rigid=("lame", "buckle", "tread", "wall", "eye", "sleeve", "coin", "tassel", "bell", "greave", "boss", "disc", "roll", "spike"))
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1), flush=True)
    info = dict(trojkaty=baked.total(), wierzcholki=0, czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1))
    if a.only == "measure":
        return B.run(h, baked, None, a, frames, info)
    paths = L.texture(st, baked, styles(), a.out, a.variant, ao=8 if a.fast else 24)
    glb = os.path.join(a.out, f"{gear}.glb")  # the file name becomes the mesh name the game looks up
    tris, verts = baked.export(glb, paths)
    B.run(h, baked, paths, a, frames, dict(info, glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts))
