"""The base of the rich griffin sets (mount_royal): the griffin's shells, a narrow saddle that sits between the wings, a
saddle cloth, girth and stirrups that hide the blue and gold tack modelled into the animal, the sheaths and hoops for the
wings, their weights, styles and the command line. Small parts and stirrups come from lew_baza.py (the same rider seat,
BROAD_RIDE, 0.3 higher and 0.1 further forward). A set subclasses `GriffinSet` and writes `signature`.

Facts every griffin set must respect (model space of the mount, studs, x 0 = the middle of body and rider):
- the wings are one solid from the withers (z -1.2..0.2, |x| 0..0.6, y 3.7-4.2) up to the bend (|x| 0.8-1.6, y 5.4) and
  back to the tips (|x| 1.3-2.1, y 3.75-4.6, z 1.4-2.0). Between their roots there is a V, open upward: 0.2 wide each side
  at y 4.2. Pommel and seat stay inside it (`SEAT_W`), flaps start under the wings (y < 3.68), nothing crosses the roots;
- the wings have bones of their own (bone_29/30 on +X, 31/32 on -X). The game keeps them still today; armour on a wing takes
  only wing weights (`b_wing`), all the rest none of them, so a flap would carry it along (poses `lot_*` of the check);
- from the player's camera the rider's cape hides everything inside |x| 1.5 above y 3.4: what shows is the outer half of the
  wings, the haunches and the tail;
- the rider's thighs and shins (|x| 0.56-1.2, z -0.65..0.1) pass through the wings in the game's own seat, without any gear;
- his boots fill |x| 0.63-1.47, y 3.08-4.3, z -0.87..0.12: shoulder armour ends at z -0.97;
- the hackle hangs over the chest down to y 2.7: armour goes under it;
- the old blue harness ahead of the saddle (z -1.1..-0.6) hangs on the neck and foreleg bones and swings away from any stiff
  plate in a gallop: only pieces with its own weights hide it (`gusset`, `strap_ends`). In front of the girth the raised
  foreleg sweeps back to z -0.5 below y 2.6: cloth and flap are cut back there."""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
from kon_baza import lay_bow_rim, lay_light_rim, lay_pads, lay_quilt, lay_tooled, leather  # noqa: E402
from lew_baza import LionSet, lay_band, lay_holes  # noqa: E402

G, K, P, ZL, MG = L.G, L.K, L.P, L.ZL, L.MG
GOLD, GOLD_D, GOLD_E = "#C4922F", "#5E3F14", "#F3D98E"
CRIMSON, CRIMSON_D = "#5E1018", "#34080F"
LEATHER, LEATHER_D = "#4A2018", "#26120E"
FLAP = "#7E4A2E"  # two tones over the seat and the red inset, so that the three part

for _s, _p in (("goldp", (0.36, 0.86, 0.0, 0.0)), ("velvet", (0.95, 0.0, 0.0, 0.0)), ("glaze", (0.24, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def lay_sheen(axis="v", at=0.62, width=0.16, amount=0.55, dark=0.45, seed=1, glint=GOLD_E, hot="#FFF3C4"):
    """What makes gold read as metal and not as yellow paint: a sharp bright reflection with a dark one right under it,
    wavering like beaten sheet."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.16), np.random.default_rng(seed)) * 0.05
        q = (cv.V if axis == "v" else cv.U) + n
        cv.mul(1 - dark * np.exp(-((q - at + width * 1.7) / (width * 1.1)) ** 2))
        cv.img = L.mix(cv.img, glint, np.exp(-((q - at) / width) ** 2) * amount)
        cv.img = L.mix(cv.img, hot, np.exp(-((q - at) / (width * 0.28)) ** 2) * amount * 0.7)
    return f


def gold(seed, layers=(), rivets=None, dents=4, wear=16, col=GOLD, patina=0.28, dens=1.0, sheen=("v", 0.62, 0.16, 0.5)):
    """Old gilt: dark in the hollows, one hard reflection, dents, a bright rubbed edge."""
    lay = ([lay_sheen(*sheen, seed=seed)] if sheen else []) + [L.lay_dents(dents, seed, (0.05, 0.11), 0.24)] + list(layers)
    if rivets:
        lay.append(ZL.lay_rivets(**dict(dict(offset=0.055, spacing=0.13, size=(0.014, 0.022), col=GOLD_E, seed=seed,
                                             skip=0.05, jitter=0.25), **rivets)))
    lay.append(ZL.lay_plate_wear(seed + 30, wear, 0.32, 0))
    lay.append(L.lay_edge_wear(GOLD_E, 0.75, 0.016, seed))
    return dict(kind="brass", col=col, patina=patina, density=dens, layers=lay)


def lay_vane(rays=15, sweep=0.55, shaft=0.018, dark=0.55, tip=1, worn=0.0, seed=11, glint=GOLD_E):
    """A feather beaten in sheet: a raised shaft down the middle (U 0.5), barbs sweeping toward the tip (V 0), a few splits.
    `worn`: how far the barbs are rubbed smooth in broad patches (0..1), so that they never read as even stripes."""
    def f(cv):
        a = np.abs(cv.su)
        keep = 1.0
        if worn:
            q = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.22), np.random.default_rng(seed))
            keep = 1 - worn * smooth(-0.35, 0.25, q)
        ph = (cv.sv * tip + a * sweep * 2.0) / (cv.H / rays)
        g = np.abs(np.modf(ph + 50)[0] - 0.5) * 2
        r = np.sin(np.floor(ph) * 12.9898) * 43758.5
        split = (r - np.floor(r)) > 0.80
        out = smooth(shaft * 1.5, shaft * 3.0, a) * keep
        cv.mul(1 - out * dark * np.exp(-(g / np.where(split, 0.36, 0.20)) ** 2))
        cv.img = L.mix(cv.img, glint, out * np.exp(-((g - 0.62) / 0.18) ** 2) * 0.30 * min(1.0, dark / 0.55))
        k = 1 - smooth(shaft * 0.7, shaft, a)
        cv.img = L.mix(cv.img, glint, k * 0.75)
        cv.mul(1 - 0.5 * np.exp(-((a - shaft * 1.6) / (shaft * 0.5)) ** 2))
        cv.hgt = cv.hgt + 1.3 * k + out * 0.7 * g
    return f


def lay_enamel(y0, y1, col=CRIMSON, seed=2, chips=0.7, glint=GOLD_E):
    """A band of enamel let into the metal between two raised wires, a little chipped."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(seed))
        d = np.minimum(cv.sv - y0 * cv.H, y1 * cv.H - cv.sv)
        k = smooth(0.0, 0.006, d) * (n < chips)
        cv.img = L.mix(cv.img, P.hexf(col), k * 0.95)
        cv.mul(1 + 0.25 * k * n)
        w = np.exp(-(d / 0.009) ** 2)
        cv.img = L.mix(cv.img, glint, w * 0.8)
        cv.hgt = cv.hgt + 0.9 * w - 0.35 * k
    return f


def lay_border(width=0.16, col=GOLD, inset=0.05, lines=(0.0, 1.0), motif=True, seed=5, ends=True):
    """A woven gold border that runs along every edge with a small whole motif repeated in it: laurel leaves in pairs. The
    field inside stays empty, so no motif is ever cut."""
    def f(cv):
        d0 = np.minimum(cv.sv, cv.H - cv.sv) if ends else np.full_like(cv.sv, 9.0)
        d1 = cv.edge if not cv.closed else np.full_like(cv.sv, 9.0)
        d = np.minimum(d0, d1) - inset
        along = np.where(d0 < d1, cv.su, cv.sv)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.03), np.random.default_rng(seed))
        lum = cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean()))
        for q in lines:
            k = np.exp(-((d - q * width) / 0.012) ** 4) * np.clip(0.9 + 0.25 * n, 0, 1)
            cv.img = cv.img * (1 - k[..., None]) + P.hexf(GOLD_E) * 0.85 * lum ** 0.5 * k[..., None]
            cv.hgt = cv.hgt + 0.8 * k
        if motif:
            p = width * 0.62
            x = (np.modf(along / p + 100)[0] - 0.5) * p
            y = d - width / 2
            for s in (-1, 1):  # two leaves on a stalk
                u, v = x * 0.80 + s * y * 0.6, -s * x * 0.6 + y * 0.80
                m = 1 - smooth(0.85, 1.05, np.hypot((u) / (p * 0.42), (v - s * width * 0.15) / (width * 0.13)))
                m = m * (s * y > -0.004)
                cv.img = cv.img * (1 - m[..., None] * 0.95) + P.hexf(col) * 1.25 * lum ** 0.5 * m[..., None] * 0.95
                cv.hgt = cv.hgt + 0.6 * m
        cv.mul(1 - 0.35 * np.exp(-((d + 0.03) / 0.02) ** 2))
    return f


def lay_velvet(seed=7):
    """Pile: light at the turning folds, crushed patches."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.11), np.random.default_rng(seed))
        cv.mul(1 + 0.16 * n)
        cv.img = L.mix(cv.img, "#94303A", np.clip(n - 0.35, 0, 1) * 0.30)
    return f


def crown(d, at):
    """Tooled into the flap: one bold crown."""
    d.polygon([at(x, y) for x, y in ((0.14, 0.10), (0.03, 0.84), (0.29, 0.44), (0.50, 0.92), (0.71, 0.44), (0.97, 0.84), (0.86, 0.10))], fill=255)
    for x, y in ((0.06, 0.86), (0.50, 0.93), (0.94, 0.86)):
        a, b = at(x, y)
        r = 0.055 * at.s
        d.ellipse((a - r, b - r, a + r, b + r), fill=255)


def crown_cut(d, at):
    w = int(0.020 * at.s)
    d.line([at(0.13, 0.32), at(0.87, 0.32)], fill=255, width=w)
    for x in (0.28, 0.5, 0.72):
        a, b = at(x, 0.23)
        r = 0.026 * at.s
        d.ellipse((a - r, b - r, a + r, b + r), fill=255)


def base_styles(cloth=CRIMSON, hide=LEATHER, figure=(crown, crown_cut)):
    """Styles of every piece of the base; a set overrides what makes it its own."""
    st = {}
    st["cantle"] = gold(18, [lay_vane(9, 0.9, 0.022, 0.28, worn=0.9, seed=18)], dict(where="top", offset=0.05, spacing=0.10), 4, 22, sheen=("v", 0.55, 0.2, 0.4))
    st["pommel"] = gold(19, [], None, 1, 10)
    st["stirrup"] = gold(20, [lay_enamel(0.16, 0.24, seed=6)], dict(where="edges", offset=0.035, spacing=0.09), 2, 14)
    st["tread"] = gold(21, [], None, 1, 20, col="#7D5A20", sheen=None)
    st["seat"] = leather(hide, 1, layers=[lay_pads()], rub=0.36, rub_col="#96604A")
    st["padded"] = leather(hide, 2, layers=[lay_quilt()], rub_col="#96604A")
    for sd in (-1, 1):
        st["flap%d" % sd] = leather(FLAP, 3, layers=[
            L.lay_stitches((0.15,), seed=4, col="#C9A45A"), lay_tooled(-sd, *figure, box=(-0.355, -0.04, 0.31, 0.68), ground="#2E140C", raised="#C8924C"),
            lay_light_rim(col="#B98250")], stitch=False, rub=0.28, rub_col="#A5694A")
    st["strap"] = leather(LEATHER_D, 4, rub=0.30)
    st["girth"] = leather("#3A1B14", 14, rub=0.25, stitch=False, layers=[lay_band()])
    st["stirrupstrap"] = leather("#6A3222", 15, rub=0.45, rub_col="#B07A50", stitch=False, layers=[L.lay_stitches((0.026,), ends=False, col="#D8BE8A", seed=8), lay_holes()])
    st["fender"] = leather(hide, 16, layers=[L.lay_stitches((0.045,), col="#C9A45A", seed=9), lay_light_rim(col="#A6713F")], stitch=False, rub=0.35)
    st["bowrim"] = leather(LEATHER_D, 7, layers=[lay_bow_rim()], stitch=False, rub=0.0)
    st["under"] = dict(kind="cloth", col=CRIMSON_D, weave=0.05, mottle=0.12, fold_amount=0.0, layers=[lay_velvet(8)])
    st["gusset"] = leather("#43131A", 26, layers=[lay_light_rim(col="#7E2E34")], rub=0.30, rub_col="#8A3A3C")
    st["tonguepad"] = leather(hide, 5, layers=[lay_pads()], rub=0.3, rub_col="#96604A")
    st["cloth"] = dict(kind="cloth", col=cloth, weave=0.05, weave_period=0.028, mottle=0.12, slub=0.03, fold_amount=0.0, layers=[
        lay_velvet(8), lay_border(0.17), ZL.lay_wear(0.20, 0.10)])
    st["nail"] = gold(22, [], None, 0, 3, sheen=None)
    st["sheath"] = gold(23, [lay_vane(9, 1.0, 0.016, 0.24, worn=0.8, seed=23)], None, 1, 10, sheen=None, dens=1.3)
    st["collar"] = gold(24, [lay_enamel(0.30, 0.70, seed=3)], None, 0, 6, sheen=None)
    st["tassel"] = dict(kind="cloth", col=GOLD, weave=0.0, mottle=0.10, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#7A5A22"), (0.45, "#D0A650"), (0.62, "#3A2410"), (0.70, CRIMSON), (1, CRIMSON)])])
    return st


# ---------------------------------------------------------------------------------------------------------- the griffin
class GriffinSet(LionSet):
    TREAD = V(1.105, 3.072, -0.335)  # the lion's stirrup under this rider's sole
    BARREL = 184
    YC = 2.90
    # the five long feathers of the +X wing: tip, how far back from it the blade starts, how far past it the blade runs
    # (the two low ones stay short: the longest capes end just beside them)
    # and roughly how it lies
    FEATHERS = ((V(1.87, 5.00, 0.70), 0.44, 0.40, (0.55, 0.05, 0.83)), (V(2.10, 4.63, 1.38), 0.52, 0.46, (0.56, -0.03, 0.83)),
                (V(2.05, 4.29, 1.84), 0.52, 0.46, (0.42, -0.12, 0.90)), (V(1.75, 3.89, 1.95), 0.46, 0.24, (0.41, -0.33, 0.85)),
                (V(1.31, 3.77, 1.50), 0.42, 0.18, (0.10, -0.50, 0.86)))

    def __init__(self):
        st = self.st = L.Set("mount_royal")
        self.blades = {}  # blade -> the points of its feather (for the check)
        m = st.m
        p, gr = m.pos, m.vgroup
        x = p[:, 0]
        lab = self.lab = L.components(m)
        ids = [c for c in np.unique(lab) if (lab == c).sum() > 25]
        wing_c = min(ids, key=lambda c: -np.abs(p[lab == c, 0]).max())
        body_c = max(ids, key=lambda c: (lab == c).sum())
        main = lab == body_c
        self.wings = (lab == wing_c)
        self.tail = main & (np.isin(gr, ["tail"]) | (p[:, 2] > 2.02) & (p[:, 1] > 2.9) & (np.abs(x) < 0.3) | (np.abs(x) < 0.14) & (p[:, 2] > 1.75) & (p[:, 1] > 3.0))
        rosette = np.zeros(len(p), bool)
        for c in ids:
            if p[lab == c, 2].min() > 0.4 and (lab == c).sum() > 200:
                rosette |= lab == c
        self.rosette = rosette
        self.tack = ~self.wings & ~main  # everything loose: blue saddle, stirrups, breast straps, the rosette on the rump
        t = m.d["tex"].astype(float) / 255
        uv = np.clip((m.d["uv"] * 128).astype(int), 0, 127)
        self.colour = t[uv[:, 1], uv[:, 0]]
        blue = self.colour[:, 2] > self.colour[:, 0] * 1.25
        self.hidden = self.tack & ~rosette & blue  # `check` counts how much of it still shows
        self.strap = self.tack & (p[:, 2] < -0.9)
        self.mane = main & np.isin(gr, ["head"])  # the hackle: feathers over armour are feathers
        feather = np.isin(m.dom, [m.em_bones.index(b) for b in ("bone_30", "bone_32")])

        def shell(mask, org, d, **kw):
            return L.Shell(m, L.face_mask(m, mask), org, d, **kw)
        ring = lambda th, nv, nu: np.stack([np.broadcast_to(np.cos(th), (nv, nu)), np.broadcast_to(np.sin(th), (nv, nu)),  # noqa: E731
                                            np.zeros((nv, nu))], -1)
        # croup: rays fan back toward the tail
        nv, nu = 46, 72
        vv = np.linspace(0, 1, nv)
        th = np.radians(np.linspace(-42, 222, nu))
        z0 = 0.72 + 0.60 * np.clip(vv / 0.62, 0, 1)
        al = np.tan(np.radians(46 * smooth(0.45, 1.0, vv)))
        org = np.stack([np.zeros((nv, nu)), np.full((nv, nu), 2.62), np.repeat(z0[:, None], nu, 1)], -1)
        body = (main | rosette) & np.isin(gr, ["torso", "limb"]) & ~self.tail
        self.croup = shell(body, org, ring(th, nv, nu) + al[:, None, None] * V(0, 0, 1), soft=1.6)
        self.croup_skin = main & body & (p[:, 2] > 0.55) & (p[:, 1] > 1.6)
        # barrel, all the way round, with the old saddle and stirrups inside it
        nv, nu = 52, 74
        zz = np.linspace(-1.15, 1.30, nv)
        th = np.radians(np.linspace(90 - self.BARREL, 90 + self.BARREL, nu))
        org = np.stack([np.zeros((nv, nu)), np.full((nv, nu), self.YC), np.repeat(zz[:, None], nu, 1)], -1)
        self.barrel = shell((body | (self.tack & ~self.strap)) & ~((p[:, 1] > 3.72) & (np.abs(x) < 0.5)), org, ring(th, nv, nu), soft=1.2)
        # the same, close over the old saddle to its very top: for what lies between it and the feathers
        self.over = shell(body | (self.tack & ~self.strap), org, ring(th, nv, nu), grow=2, soft=0.8, tight=1.0)
        self.barrel_skin = main & np.isin(gr, ["torso", "limb"]) & (p[:, 2] > -0.95) & (p[:, 2] < 1.3) & (p[:, 1] > 1.6)
        # the sides, seen straight from the side
        self.sides = {}
        nv, nu = 50, 44
        yy, zz = np.linspace(1.7, 4.2, nv), np.linspace(-2.5, -0.5, nu)
        for sd in (-1, 1):
            org = np.stack([np.zeros((nv, nu)), np.repeat(yy[:, None], nu, 1), np.repeat(zz[None], nv, 0)], -1)
            self.sides[sd] = shell(~self.wings & ~self.mane, org, np.broadcast_to(V(sd, 0, 0), (nv, nu, 3)), soft=1.2)
        self.shoulder_skin = main & np.isin(gr, ["neck", "limb", "torso"]) & (p[:, 2] < -0.8) & (p[:, 1] > 1.2) & (p[:, 1] < 3.6) & (np.abs(x) > 0.5)

        def b_strap(sd):  # the top shoulder lame goes with the straps it hides, bending a little: the mean of many
            return L.surface_bind(st, self.strap & (x * sd > 0.5) & (p[:, 1] > 3.1), 220)
        self.b_strap = {sd: b_strap(sd) for sd in (-1, 1)}
        # chest from the front, under the hackle
        nv, nu = 36, 50
        yy, ps = np.linspace(1.65, 3.4, nv), np.radians(np.linspace(-95, 95, nu))
        org = np.stack([np.zeros((nv, nu)), np.repeat(yy[:, None], nu, 1), np.full((nv, nu), -1.60)], -1)
        d = np.stack([np.broadcast_to(np.sin(ps), (nv, nu)), np.zeros((nv, nu)), np.broadcast_to(-np.cos(ps), (nv, nu))], -1)
        self.chest = shell(main & (p[:, 2] < -1.0) & ~self.mane, org, d, soft=1.6)
        self.chest_skin = main & (p[:, 2] < -1.5) & (p[:, 1] > 1.55) & (p[:, 1] < 3.4) & np.isin(gr, ["neck"])
        # the hackle, all round the neck (a collar lies on it)
        nv, nu = 40, 60
        yy, ps = np.linspace(2.6, 4.9, nv), np.radians(np.linspace(-180, 180, nu))
        org = np.stack([np.zeros((nv, nu)), np.repeat(yy[:, None], nu, 1), np.repeat((-1.75 - 0.12 * (yy - 2.6))[:, None], nu, 1)], -1)
        d = np.stack([np.broadcast_to(np.sin(ps), (nv, nu)), np.zeros((nv, nu)), np.broadcast_to(-np.cos(ps), (nv, nu))], -1)
        self.ruff = shell(main & (p[:, 2] < -0.9), org, d, soft=2.0)
        self.neck_skin = self.mane & (p[:, 1] > 2.6) & (p[:, 1] < 4.6)
        # the brow, all round the head
        nv = 24
        yy = np.linspace(5.30, 5.75, nv)
        org = np.stack([np.zeros((nv, nu)), np.repeat(yy[:, None], nu, 1), np.full((nv, nu), -2.05)], -1)
        self.brow = shell(main & (p[:, 1] > 5.1) & (p[:, 2] < -1.4), org, np.broadcast_to(d[0], (nv, nu, 3)), soft=2.0)
        # the coat: what may not come out through the gear (not wings, hackle, tail, paws; the old tack is counted by `hidden`)
        elbow = (p[:, 1] < 2.30) & (p[:, 2] < -0.55) & (p[:, 2] > -1.25)
        self.pads = np.zeros(len(p), bool)
        self.coat = ~self.wings & (gr != "wing") & ~self.mane & ~self.tail & ~self.tack & (p[:, 1] > 0.62) & ~elbow
        self.stride = main & (gr == "limb") & (p[:, 2] < -0.95)  # the forelegs swing back into any saddle cloth: `settle` lets them
        self.b_croup = L.surface_bind(st, self.croup_skin, 8)
        self.b_chest = L.surface_bind(st, self.chest_skin, 12)
        self.b_saddle = L.point_bind(st, V(0, 3.6, 0.45), self.barrel_skin & (np.abs(x) < 0.5) & (p[:, 1] > 3.0), 40)
        self.b_barrel = L.surface_bind(st, self.barrel_skin, 8)
        side = (self.barrel_skin & (gr == "torso") | self.tack & ~self.strap) & (p[:, 1] < 3.75) & (p[:, 1] > 1.8)
        near, wide = L.surface_bind(st, side, 10), L.surface_bind(st, side, 120)

        def b_cloth(pos):  # quilted in front, where the elbow swings past it; behind the girth it goes with the skin
            f = smooth(0.05, -0.45, np.asarray(pos, float)[:, 2])[:, None]
            return near(pos) * (1 - f) + wide(pos) * f
        b_cloth.keep = side
        self.b_cloth = b_cloth
        self.b_flap = L.surface_bind(st, side, 120)  # stiff leather: the average of a wide patch
        self.wing_tree = L.BVHTree.FromPolygons([L.Vector(q) for q in p.tolist()], m.faces[self.wings[m.faces].all(1)].tolist())
        self.b_neck = L.surface_bind(st, self.neck_skin, 12)
        self.b_head = L.bone_bind(st, "Head_3")
        self.wing_skin = {sd: self.wings & feather & (x * sd > 0.6) for sd in (-1, 1)}
        self.b_wing = {1: L.bone_bind(st, "bone_30"), -1: L.bone_bind(st, "bone_32")}

    # ------------------------------------------------------------------------------------------------ surfaces
    def br(self, z, a, off=0.0):
        """Barrel at z, a = degrees down from the back (+ to +X)."""
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        u = (self.BARREL - a) / (2 * self.BARREL)
        return self.barrel.at((z + 1.15) / 2.45, u, off), self.barrel.n((z + 1.15) / 2.45, u)

    def ov(self, z, a, off=0.0):
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        u = (self.BARREL - a) / (2 * self.BARREL)
        return self.over.at((z + 1.15) / 2.45, u, off), self.over.n((z + 1.15) / 2.45, u)

    def sh(self, sd, y, z, off=0.0):
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        v, u = (y - 1.7) / 2.5, (z + 2.5) / 2.0
        return self.sides[sd].at(v, u, off), self.sides[sd].n(v, u)

    def ch(self, y, a, off=0.0):
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        return self.chest.at((y - 1.65) / 1.75, (a + 95) / 190, off), self.chest.n((y - 1.65) / 1.75, (a + 95) / 190)

    def rf(self, y, a, off=0.0):
        """Round the hackle: a = 0 forward, + to +X."""
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        return self.ruff.at((y - 2.6) / 2.3, (a + 180) / 360, off), self.ruff.n((y - 2.6) / 2.3, (a + 180) / 360)

    def bw(self, y, a, off=0.0):
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        return self.brow.at((y - 5.30) / 0.45, (a + 180) / 360, off), self.brow.n((y - 5.30) / 0.45, (a + 180) / 360)

    def at_y(self, z, y, sd, off=0.0):
        a = np.linspace(40, 165, 60)
        off = np.reshape(off, (-1, 1))
        g = self.br(np.asarray(z)[:, None], a[None] * sd, off)[0]
        y = np.broadcast_to(np.asarray(y, float), len(g))
        return np.array([[np.interp(-yy, -np.minimum.accumulate(r[:, 1]), r[:, k]) for k in range(3)] for yy, r in zip(y, g)])

    def clear(self, pts, gap=0.02):
        """Which points stay out of the wings (and `gap` away from them)."""
        out = []
        for q in np.asarray(pts, float).reshape(-1, 3):
            v = L.Vector(q.tolist())
            out.append(self.wing_tree.find_nearest(v)[3] > gap and not L.parity_inside(self.wing_tree, v))
        return np.array(out).reshape(np.asarray(pts).shape[:-1])

    def limb(self, sd, front):
        """The shin and what lies round it: a shell (v 0 the ankle .. 1 the knee, u 0 forward) and its skin."""
        m, p = self.st.m, self.st.m.pos
        a, b = ((V(0.59, 0.42, -1.67), V(0.66, 1.42, -1.42)) if front else (V(1.09, 0.42, 1.64), V(0.90, 1.32, 1.86)))
        a, b = a * [sd, 1, 1], b * [sd, 1, 1]
        mask = (np.sign(p[:, 0]) == sd) & (p[:, 1] < 1.9) & ((p[:, 2] < 0) == front) & ~self.tail
        nv, nu = 24, 32
        s, t = np.linspace(0, 1, nv), np.linspace(0, 2 * math.pi, nu)
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.stack([np.sin(t), 0 * t, -np.cos(t)], -1), (nv, nu, 3))
        return L.Shell(m, L.face_mask(m, mask), org, d, reach=0.7, soft=1.4), mask & (p[:, 1] > 0.4)

    # ------------------------------------------------------------------------------------------------ wings
    def _wing_graph(self):
        if not hasattr(self, "_wg"):
            from scipy.sparse import coo_matrix
            m = self.st.m
            u, inv = np.unique(np.round(m.pos * 500).astype(int), axis=0, return_inverse=True)
            q, F = u / 500, inv.ravel()[m.faces[self.wings[m.faces].all(1)]]
            e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
            w = np.linalg.norm(q[e[:, 0]] - q[e[:, 1]], axis=1) + 1e-6
            self._wg = q, coo_matrix((w, (e[:, 0], e[:, 1])), shape=(len(q),) * 2).tocsr(), np.unique(F)
        return self._wg

    def feather(self, tip, back, sd, lie=(0.42, -0.15, 0.88)):
        """One long feather, followed over the wing's own mesh from its tip (never the feathers beside it): (tip, straight
        direction toward the tip, across, normal, its points relative to the tip, their distance back from it)."""
        from scipy.sparse.csgraph import dijkstra
        q, A, on = self._wing_graph()
        q = q * [sd, 1, 1]
        i = on[np.argmin(((q[on] - tip) ** 2).sum(1))]
        far = dijkstra(A, directed=False, indices=i, limit=back + 0.1)
        near = np.isfinite(far) & (far > 0)
        tip = q[i]
        w0, d = q[near] - tip, unit(V(*lie))
        for _ in range(8):  # its own body only: what lies round its line (at the root the next feather is welded to it)
            s = -(w0 @ d)
            w = w0 + s[:, None] * d
            on = np.linalg.norm(w, axis=1) < 0.17
            k = on & (s > 0.10) & (s < 0.46)
            mid = (w[k].max(0) + w[k].min(0)) / 2
            d = unit(d - 0.5 * mid / s[k].mean())
        w, s = w[on & (s < back + 0.05)], s[on & (s < back + 0.05)]
        k = s > 0.08
        e = np.linalg.eigh(np.cov(w[k].T))[1]
        ax = unit(e[:, 2] - d * (e[:, 2] @ d))
        n = unit(np.cross(d, ax))
        if n[0] + n[1] < 0:
            n = -n
        return tip, d, np.cross(n, d), n, w, s

    # a blade's section: a flat hexagon, two sharp edges and a bevelled flat on each face
    BLADE = np.array([(1, 0), (0.28, 1), (-0.28, 1), (-1, 0), (-0.28, -1), (0.28, -1)], float)

    def sheaths(self, slot="goldp", style="sheath"):
        """A gilt blade slid over the end of every long feather: one straight, flat, bevelled blade along the feather's own axis,
        just wide enough to hold all of its free end, that runs on past the tip into a point; a collar at its mouth. Moves
        with the wing."""
        st = self.st
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            for i, (tip, back, reach, lie) in enumerate(self.FEATHERS):
                t, d, ax, n, w, s = self.feather(tip, back, sd, lie)
                a, b = w @ ax, w @ n
                ca, cb = (a.max() + a.min()) / 2 * 0.5, (b.max() + b.min()) / 2 * 0.5  # (half way: the tip stays inside too)
                taper = lambda h: 0.82 + 0.18 * np.clip(h / back, 0, 1)  # noqa: E731
                a, b, k = np.abs(a - ca) / taper(s), np.abs(b - cb) / taper(s), s < back + 0.02
                thick = np.clip(b[k].max() + 0.045, 0.070, 0.135)
                half = np.clip((a[k] / (1 - 0.72 * np.clip(b[k] / thick, 0, 0.95))).max() + 0.028, 0.110, 0.190)
                rows = []
                for h, g, f in ((back, 1.0, 1.0), (0.02, 0.82, 0.86), (-0.42 * reach, 0.50, 0.55)):
                    c = t - d * h + ax * ca + n * cb
                    rows.append([c + ax * half * g * x + n * thick * f * y for x, y in self.BLADE])
                rows = np.array(rows)
                point = t + d * reach + ax * ca + n * cb
                st.grid(f"sheath{i}{sd}", rows * m, slot, style, self.b_wing[sd], "Skrzydla", closed=True, uv="norm",
                        share="sheath%d" % (i % 3), inside=rows.reshape(-1, 3).mean(0) * m, caps=(None, point * m), dens=1.25)
                m0 = rows[0].mean(0)
                r0 = rows[0] - m0
                g = np.array([m0 - d * e + r0 * k + unit(r0) * o for e, k, o in ((0.055, 0.9, -0.02), (0.045, 1, 0.022), (-0.045, 1, 0.022), (-0.055, 0.98, 0))])
                st.grid(f"sheathring{i}{sd}", g * m, slot, "collar", self.b_wing[sd], "Skrzydla", closed=True, uv="norm", share="sheathring",
                        inside=g.reshape(-1, 3).mean(0) * m, dens=1.2)
                self.blades[f"sheath{i}{sd}"] = (w + t) * m

    # ------------------------------------------------------------------------------------------------ saddle
    # half width of the seat along z: it lies in the V between the wing roots
    SEAT_W = ((-0.20, 0.13), (0.0, 0.17), (0.20, 0.25), (0.40, 0.44), (0.65, 0.52), (1.05, 0.56))

    @staticmethod
    def flap_low(z):
        z = np.asarray(z, float)
        q = (z - 0.20) / 0.66
        return 100 - 12 * np.clip(q, 0, 1.2) ** 3 - 34 * smooth(-0.35, -1.05, z)  # (its front corner is cut off, clear of the elbow)

    def cloth(self, z0=-0.95, z1=0.98):
        """The saddle cloth: velvet with a laurel border, over all of the gold blanket modelled into the griffin."""
        for sd in (-1, 1):
            q = np.linspace(0, 1, 12)
            h = np.linspace(0, 1, 6)
            hang = []
            for a in h:  # the front edge runs back toward the hem: the foreleg swings through where a corner would hang
                z = z0 + 0.58 * (1 - a) ** 0.6 + (z1 - z0 - 0.58 * (1 - a) ** 0.6) * q
                low = np.interp(z, (-1.05, -0.72, -0.45, -0.2, 0.2, 0.6, 0.98), (2.62, 2.40, 2.28, 2.28, 2.50, 2.62, 2.72))
                swell = 0.065 * smooth(-0.45, -0.70, z)
                hang.append(self.at_y(z, low + (3.10 - low) * a, sd, 0.030 + 1.3 * swell + 0.022 * max(0, 1 - 2.5 * a) * np.cos(q * 5 * 2 * math.pi)))
            hang = np.array(hang)
            N = L.grid_normals(hang, V(sd, 0, 0))
            self.st.plate(f"shabrack{sd}", hang[:, ::sd], "velvet", "cloth", self.b_cloth, "Czaprak", N[:, ::sd], thick=0.035, sides="blr", dens=0.95)

    def gusset(self):
        """Dark red leather laid close over the whole of the old blue harness ahead of the saddle (buckles, girth strap, breast
        strap, the band between the wing roots): from under the flaps to well under the shoulder plates, in one piece over the
        withers. Every point takes the weights of what lies right under it, so no stride opens a gap."""
        st, m = self.st, self.st.m
        p = m.pos
        under = (self.tack | (m.vgroup == "torso") | (m.vgroup == "limb")) & ~self.wings & ~self.mane & ~self.rosette
        nv, nu = 56, 90
        zz, th = np.linspace(-1.80, -0.05, nv), np.radians(np.linspace(-140, 140, nu))
        org = np.stack([np.zeros((nv, nu)), np.full((nv, nu), 2.95), np.repeat(zz[:, None], nu, 1)], -1)
        d = np.broadcast_to(np.stack([np.sin(th), np.cos(th), 0 * th], -1), (nv, nu, 3))
        sh = L.Shell(m, L.face_mask(m, under), org, d, grow=3, soft=1.0, tight=1.0)
        a = np.concatenate([-np.array(self.GUSSET_A)[::-1], self.GUSSET_A[1:]])
        q = np.linspace(0, 1, 9)
        front = np.interp(np.abs(a), (0, 30, 45, 66, 88, 115), (-1.28, -1.34, -1.66, -1.62, -1.16, -1.00))
        back = np.interp(np.abs(a), (0, 18, 36, 46, 58, 85, 98, 115), (-0.12, -0.16, -0.40, -0.80, -0.62, -0.62, -0.62, -0.56))
        z = front[None] + (back - front)[None] * q[:, None]
        v, u = (z + 1.80) / 1.75, (a[None] + 140) / 280
        P0, N = sh.at(v, u, 0.028 - 0.026 * smooth(0.6, 1.0, q)[:, None] * smooth(70, 90, np.abs(a))[None] - 0.018 * smooth(-1.15, -1.30, z)), sh.n(v, u)  # (its rear hem goes under the cloth)
        near = under & (p[:, 2] < 0.2) & (p[:, 2] > -1.95) & (p[:, 1] > 1.9)
        from scipy.spatial import cKDTree
        near &= self.hidden | (cKDTree(p[self.hidden]).query(p)[0] > 0.26) & (p[:, 1] > 3.2)  # beside a strap: the strap's weights, not the leg's
        st.plate("gusset", P0, "hide", "gusset", L.surface_bind(st, near, self.GUSSET_K), "Czaprak", N, thick=0.02, sides="b", dens=0.6)

    GUSSET_K = 3  # how many points of the harness move each point of it: more = a calmer cloth, for a set as blue as that harness
    GUSSET_A = (0, 9, 18, 27, 36, 46, 56, 66, 77, 88, 98, 107, 115)

    def skin_of(self, mask, off, clip=()):
        """The animal's own faces with every corner in `mask`, lifted by `off` (a number or f(points)) and cut along the planes
        `clip` [(normal, distance)], with their own weights: (points, faces, bind). Nothing under such a skin ever shows."""
        from scipy.spatial import cKDTree
        m, p = self.st.m, self.st.m.pos
        F = m.faces[mask[m.faces].any(1)]
        _, first, inv = np.unique(np.round(p[F.ravel()] * 500).astype(int), axis=0, return_index=True, return_inverse=True)
        src, F = F.ravel()[first], inv.reshape(-1, 3)
        q = p[src]
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        fn = unit(np.cross(q[F[:, 1]] - q[F[:, 0]], q[F[:, 2]] - q[F[:, 0]]))
        n = np.zeros_like(q)
        for i, f in enumerate(F):
            for k in range(3):  # weighted by the corner's angle
                a, b = unit(q[f[k - 2]] - q[f[k]]), unit(q[f[k - 1]] - q[f[k]])
                n[f[k]] += fn[i] * math.acos(float(np.clip(a @ b, -1, 1)))
        off = np.broadcast_to(off(q) if callable(off) else off, len(q))
        rest, pts, W = list(q), list(q + unit(n) * off[:, None]), list(m.W[src])
        F = [tuple(int(i) for i in f) for f in F]
        for nrm, dist in clip:
            cut, out = {}, []
            for f in F:
                d = [float(rest[i] @ nrm) - dist for i in f]
                g = []
                for i, j, a, b in zip(f, f[1:] + f[:1], d, d[1:] + d[:1]):
                    if a >= 0:
                        g.append(i)
                    if (a >= 0) != (b >= 0):
                        key = (min(i, j), max(i, j))
                        if key not in cut:
                            t = a / (a - b)
                            cut[key] = len(pts)
                            for x in (rest, pts, W):
                                x.append(x[i] * (1 - t) + x[j] * t)
                        g.append(cut[key])
                g = [i for k, i in enumerate(g) if i != g[k - 1]]
                out += [(g[0], g[k], g[k + 1]) for k in range(1, len(g) - 1)]
            F = out
        used = np.unique(np.array(F))
        new = np.full(len(pts), -1)
        new[used] = np.arange(len(used))
        P0, W = np.array(pts)[used], np.array(W)[used]
        tree = cKDTree(P0)

        def bind(pos):
            return W[tree.query(np.asarray(pos, float))[1]]
        bind.keep = mask
        return P0, [tuple(int(new[i]) for i in f) for f in F], bind

    # where the foreleg folds under the shoulder plates in a gallop: |x| from, y from, z from .. to (the lower edge climbs 0.12 a stud forward)
    ARMPIT = (0.70, 2.10, -2.12, -0.86)

    def armpit(self):
        """The coat in the gap between the gusset and the shoulder plates folds up through any cover laid over it when the
        foreleg reaches out: it gets a skin of its own faces, in the gusset's leather."""
        p = self.st.m.pos
        x0, y0, z0, z1 = self.ARMPIT
        for sd in (-1, 1):
            x = p[:, 0] * sd
            near = (x > x0 - 0.2) & (p[:, 1] > y0 - 0.3) & (p[:, 1] < 3.25) & (p[:, 2] > z0 - 0.3) & (p[:, 2] < z1 + 0.3) & ~self.wings & ~self.mane & ~self.tack
            P0, F, b = self.skin_of(near, 0.030, ((V(sd, 0, 0), x0), (V(0, 1, 0.12), y0), (V(0, -1, 0), -3.2), (V(0, 0, 1), z0), (V(0, 0, -1), -z1)))
            self.st.solid(f"armpit{sd}", P0, F, "hide", "gusset", b, "Czaprak", dens=0.5)

    def strap_ends(self):
        """The old blue girth strap runs back from the shoulder over a knot and ends in a tip that swings with the foreleg. It
        gets a leather skin of its very own shape, as thin as it can be, point by point with its own weights: anything stiffer
        (or with the girth's weights) lets the blue out in a gallop. One flat gilt chape on the tip."""
        st, m, p = self.st, self.st.m, self.st.m.pos
        for sd in (-1, 1):
            old = self.tack & (p[:, 0] * sd > 0.8) & (p[:, 1] < 2.65) & (p[:, 2] < -0.55) & (p[:, 2] > -1.15)
            P0, F, b = self.skin_of(old, lambda q: np.where(q[:, 1] < 2.34, 0.038, 0.026))
            if self.STRAP_CUT is None:
                st.solid(f"strapend{sd}", P0, F, "hide", "girth", b, "Popreg")
            else:
                for name, style, up in (("strapend", "girth", 1), ("strapendlow", "strapcoat", -1)):
                    cut = ((V(0, up, 0), up * self.STRAP_CUT),)
                    P0, F, b = self.skin_of(old, lambda q: np.where(q[:, 1] < 2.34, 0.038, 0.026), cut)
                    # in three frames of the gallop the strap turns inside out (the animal's weights do): it needs an inner side, too
                    P1 = self.skin_of(old, lambda q: np.where(q[:, 1] < 2.34, 0.030, 0.018), cut)[0]
                    F = F + [tuple(i + len(P0) for i in f[::-1]) for f in F]
                    st.solid(f"{name}{sd}", np.concatenate([P0, P1]), F, "hide", style, b, "Popreg").two_sided = True
            y0 = p[old, 1].min()
            near = old & (p[:, 1] < y0 + 0.17)
            leg = m.W[near & (p[:, 1] < y0 + 0.05)].mean(0)
            mine = np.abs(m.W - leg).sum(1) < 0.7
            box = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
            # the tip swings with the leg, the ring above it stays with the body: a flat loop of the same leather over the tear
            for name, slot, style, on, up, down in (("chape",) + (("goldp", "nail") if self.STRAP_CUT is None else ("hide", "strapcoat")) + (near & mine, None, 0.022), ("keeper", "hide", "girth" if self.STRAP_CUT is None else "strapcoat", near & ~mine, 0.015, 0.015)):
                lo, hi = p[on].min(0), p[on].max(0)
                c, r = (lo + hi) / 2, (hi - lo) / 2 + 0.024
                top = lo[1] + 0.075 if up is None else hi[1] + up
                g = np.array([[V(c[0] + x * r[0] * k, y, c[2] + z * r[2] * k) for x, z in box] for y, k in ((top, 0.85), (top - 0.010, 1.0), (lo[1] - down + 0.015, 1.0), (lo[1] - down, 0.75))])
                w = m.W[on].mean(0)
                st.grid(f"{name}{sd}", g, slot, style, lambda pos, w=w: np.repeat(w[None], len(pos), 0), "Popreg", closed=True, uv="norm", inside=c,
                        caps=(g[0].mean(0), g[-1].mean(0) - V(0, 0.008, 0)), share=name, dens=1.2)

    STRAP_CUT = None  # a height: below it the strap's end wears the coat's own colour (style `strapcoat`), so that it reads shorter

    TREAD_W = 0.385
    BUCKLE = 0.145
    EYE = (0.36, -0.16, 0.50)

    def leather_path(self, sd, o, fw):
        """Straight up from the eye in front of the shin, then in under the small skirt high on the flap."""
        z = o[2] - 0.055  # (clear of the shin)
        up = self.ov(z, self.SKIRT[0] * 1.15 * sd, 0.10)[0]
        low = self.ov(z, (self.SKIRT[1] - 3) * sd, 0.19)[0]
        c0 = o + V(0, 0.055, 0)
        c1 = V(c0[0] - 0.02 * sd, max(low[1], c0[1] + 0.20), z)
        h = np.linspace(0, 1, 5)[:, None]
        return np.concatenate([(1 - h) ** 2 * c0 + 2 * h * (1 - h) * c1 + h ** 2 * low, [up]])

    def saddle(self):
        """A narrow court saddle: a seat in the V of the wings, a gilt shell behind, a slim gilt horn in front, flaps that
        come out from under the wings."""
        st, b = self.st, self.b_saddle
        self.cloth()
        self.gusset()
        self.armpit()
        self.strap_ends()
        for sd in (-1, 1):
            z = np.linspace(-1.07, 0.80, 11)
            h = np.linspace(1, 0, 6)[:, None]
            off = 0.045 + 0.055 * smooth(-0.45, -0.70, z)
            tries = np.arange(12, 60, 2.0)  # as high under the wing as it can go without touching a feather
            free = self.clear(self.ov(z[None], tries[:, None] * sd, off[None])[0], 0.03)
            top = np.array([next((t for i, t in enumerate(tries) if free[i:, j].all()), 60) for j in range(len(z))])
            top = np.maximum(top, np.interp(z, (-1.07, -0.75), (42, 18)))
            top = np.array([top[max(0, j - 1):j + 2].max() for j in range(len(z))])
            a = top[None] + (self.flap_low(z) - top)[None] * h
            P0, N = self.ov(z[None], a * sd, off[None])
            st.plate(f"flap{sd}", P0[:, ::sd], "hide", "flap%d" % sd, self.b_flap, "Siodlo", N[:, ::sd], thick=0.045, dens=1.5)
            # under the flap's upper edge, up to the feathers: a velvet strip over the old blue seat
            zu = np.linspace(-1.13, 0.80, 12)
            fr = self.clear(self.ov(zu[None], tries[:, None] * sd, 0.022)[0], 0.002)
            hi = np.array([next((t for i, t in enumerate(tries) if fr[i:, j].all()), 60) for j in range(len(zu))])
            lo = np.interp(zu, z, top) + 9
            P0, N = self.ov(zu[None], np.stack([lo, (lo + hi) / 2, hi]) * sd, 0.022)
            st.grid(f"under{sd}", P0[:, ::sd], "velvet", "under", self.b_flap, "Czaprak", inside=V(0, self.YC, 0), dens=0.6)
            # and on toward the seat, where the small feathers lie on the saddle: behind the wing roots only
            zi = np.linspace(-0.24, 0.80, 7)
            P0, N = self.ov(zi[None], np.array([[46.0], [34.0], [22.0], [8.0]]) * sd, 0.016)
            st.grid(f"underin{sd}", P0[:, ::sd], "velvet", "under", self.b_flap, "Czaprak", inside=V(0, self.YC, 0), dens=0.4)
        # a padded tongue from the seat to the hackle, in the V between the wing roots, over the old blue saddle bow
        zz, u = np.linspace(-1.08, -0.10, 10), np.linspace(-1, 1, 5)
        rows = []
        for z1 in zz:
            w = 16.0
            while w > 2 and not self.clear(self.ov(np.full(5, z1), u * w, 0.10)[0], 0.022).all():
                w -= 0.5
            rows.append(self.ov(np.full(5, z1), u * w, 0.10)[0])
        rows = np.array(rows)
        print("tongue half widths", rows[:, -1, 0].round(2), "heights", rows[:, 2, 1].round(2))
        st.plate("tongue", rows, "hide", "tonguepad", L.surface_bind(st, self.tack & (np.abs(st.m.pos[:, 0]) < 0.4), 12), "Siodlo", V(0, 1, 0), thick=0.02, sides="blr", dens=0.8)
        self.girth()
        lean = math.tan(math.radians(self.CANTLE[1]))
        ph = np.radians(np.linspace(-84, 84, 11))
        co, si = np.cos(ph), np.sin(ph)
        y = 4.14 + self.CANTLE[0] * co ** 0.7 + 0.08 * np.exp(-(ph / 0.22) ** 2)
        cb = self.br(0.98 + 0.10 * co, np.degrees(ph) * 0.52, 0.03)[0]
        ct = np.stack([0.56 * si, y, 0.96 + 0.14 * co + (y - 4.0) * lean], -1)
        out = unit(np.stack([si, 0 * si - lean, co * 0.8], -1))

        def bow(name, base, top, out, half, far):
            m = base * 0.45 + top * 0.55
            st.grid(name, np.stack([base + out * half, m + out * (half + 0.025), top + out * half]), "goldp", name, b, "Siodlo", inside=V(0, 4.0, -far), dens=1.2)
            st.grid(name + "_in", np.stack([base - out * half, m - out * (half + 0.01), top - out * half]), "hide", "padded", b, "Siodlo", inside=V(0, 4.0, far), dens=0.7)
            st.tube(name + "_rim", np.concatenate([base[:1], top, base[-1:]]), half + 0.018, "hide", "bowrim", b, "Siodlo", sides=5)
        bow("cantle", cb, ct, out, 0.045, 6.0)
        n = unit(V(0, -0.15, 1))
        c = (cb[5] * (1 - self.BOSS[0]) + ct[5] * self.BOSS[0]) + out[5] * 0.075
        self.disc("cantleboss", c, n, self.BOSS[1], "medal", b, "Siodlo", dome=0.03)
        st.pieces[-1].share = "medal"
        # the horn: a gilt stem that ends in a curled-back beak, slim enough for the thighs and the wing roots
        path = [V(0, 3.84, -0.20), V(0, 4.02, -0.23), V(0, 4.26, -0.27), V(0, 4.42, -0.30), V(0, 4.50, -0.26)]
        rad = ((0.09, 0.09), (0.08, 0.075), (0.075, 0.07), (0.10, 0.10), (0.06, 0.06))
        rows = [[p + V(rx * math.cos(t), 0, rz * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]] for p, (rx, rz) in zip(path, rad)]
        st.grid("pommel", np.array(rows), "goldp", "pommel", b, "Siodlo", closed=True, uv="norm", inside=V(0, 4.1, -0.25), caps=(None, V(0, 4.53, -0.24)))
        u, z = np.linspace(-1, 1, 11), np.linspace(-0.20, 1.03, 9)
        w = np.interp(z, *zip(*self.SEAT_W))
        crown_ = 4.20 + 0.10 * smooth(0.15, -0.2, z) + 0.16 * smooth(0.55, 1.03, z)
        crown_ += 0.05 * smooth(0.25, 0.5, z)  # over the old seat, which is highest here
        low = 3.66 + 0.10 * smooth(0.3, -0.1, z)
        y = crown_[:, None] - (crown_ - low)[:, None] * np.abs(u)[None] ** 3.0
        for i in range(len(z)):  # drawn in, row by row, until it clears both wings
            while w[i] > 0.09 and not self.clear(np.stack([w[i] * np.sin(u * 1.35) / math.sin(1.35), y[i], np.full(len(u), z[i])], -1), 0.03).all():
                w[i] -= 0.01
        print("seat half widths", w.round(2))
        w = w[:, None]
        rows = np.stack([w * np.sin(np.abs(u) * 1.35)[None] / math.sin(1.35) * np.sign(u)[None], y, z[:, None] + 0.06 * (1 - u[None] ** 2) * (z[:, None] > 0.9)], -1)
        st.plate("seat", rows, "hide", "seat", b, "Siodlo", L.grid_normals(rows, V(0, 1, 0)), thick=0.05, sides="b")
        # the lion's stirrups, fender and leather, on this back
        br = GriffinSet.br
        self.br = lambda z, a, off=0.0: br(self, np.asarray(z) - 0.07, a, np.asarray(off) + 0.085)
        self.stirrups()
        del self.br
        st.pieces = [q for q in st.pieces if not q.name.startswith("fender")]
        for sd in (-1, 1):  # instead: a small skirt on the flap, up under the wing; the stirrup leather comes out from under it
            z, u = np.linspace(-0.93, -0.42, 6), np.linspace(-1, 1, 6)
            a = self.SKIRT[0] + (self.SKIRT[1] - 7 * np.abs(u)[None] ** 2.5 - self.SKIRT[0]) * np.linspace(1, 0, 4)[:, None]
            P0, N = self.ov(z[None], a * sd, 0.165)
            st.plate(f"skirt{sd}", P0[:, ::sd], "hide", "fender", self.b_flap, "Siodlo", N[:, ::sd], thick=0.05, dens=1.3)

    SKIRT = (24, 42)
    CANTLE = (0.62, 11)  # the rear bow: its rise over the seat, degrees it leans back
    BOSS = (0.58, 0.20)  # its boss: how high on the bow, its radius

    GIRTH_Z = -0.30

    def girth(self):
        """One closed band from flap to flap round the belly, over the saddle cloth: flat, its long edges tucked down."""
        st = self.st
        a = np.concatenate([np.linspace(92, 140, 9), np.linspace(149, 211, 9), np.linspace(220, 268, 9)])
        s = (a + 180) % 360 - 180
        h = 0.145
        over = 0.07 * (1 - smooth(118, 138, np.abs(s))) * smooth(96, 104, np.abs(s)) - 0.02 * (np.abs(s) < 98)  # over the cloth, then on the bare belly
        rows, nn = [], []
        for dz, o in ((-1.0, -0.05), (-0.96, 0.030), (0, 0.042), (0.96, 0.030), (1.0, -0.05)):
            p, n = self.br(self.GIRTH_Z + dz * h, s, o + over)
            rows.append(p)
            nn.append(n)
        rows, nn = np.array(rows), np.array(nn)
        st.grid("girth", rows, "hide", "girth", self.b_barrel, "Popreg", uv="trap", dens=0.85)
        st.pieces[-1].tube_path = [L.vec(V(0, self.YC, z)) for z in np.linspace(-0.9, 0.3, 9)]
        for sd in (-1, 1):
            i = min((k for k in range(len(a)) if s[k] * sd > 0), key=lambda k: abs(rows[2, k, 1] - 2.36))
            self.buckle(f"girthb{sd}", rows[2, i] + nn[2, i] * 0.01, nn[2, i], V(0, 1, 0), 0.24, L.point_bind(st, rows[2, i], self.barrel_skin, 12), "Popreg")

    def harness(self):
        """(the lion's; the griffin's own tack is under the cloth and the shoulder plates)"""


RIGID = ("buckle", "tread", "wall", "eye", "sleeve", "coin", "tassel", "greave", "boss", "plume", "sheath", "hoop", "crown", "lame")


def fit(h, baked, frames, rounds=6):
    """Off the coat and off the old blue harness, in every pose."""
    import gryf_board as B
    f = [f for _, f in frames]
    name = np.array([p.name for p in baked.st.pieces])
    own = ("gusset", "armpit", "strapend", "chape", "keeper")
    for mask, on, most in ((h.coat & ~h.stride, lambda n: not n.startswith(own), 0.22),
                           (h.hidden, lambda n: n.startswith("gusset"), 0.05)):  # these lie on the old harness only: a leg may pass over them
        c = L.Clash(h.st.m, baked, mask, B.NOT_WORN)
        k = np.array([on(n) for n in name[baked.piece[c.tri[:, 0]]]])
        c.tri, c.part, c.edge = c.tri[k], c.part[k], c.edge[k]
        L.settle(c, f, rounds=rounds, rigid=RIGID, most=most)


def run(make, styles, gear, title, old, variant, close=None, boards=None):
    """Build, fit in every pose, paint, export, boards. `make(variant)` gives the set."""
    a = argparse.ArgumentParser()
    a.add_argument("--variant", default=variant)
    a.add_argument("--out", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--prev", default="")  # the GLB of the version before: a middle row on the board `before`
    a.add_argument("--fast", action="store_true")
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import gryf_board as B
    B.setup(title=title, old=old, close=close)
    MG.reset()
    h = make(a.variant)
    st = h.build()
    st.density = G.pack(st.pieces, L.ATLAS, 4, mode="guillotine")
    baked = L.Baked(st, gear)
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1), flush=True)
    if a.only == "tris":
        return None
    frames = B.poses(h, a.out)
    fit(h, baked, frames, 2 if a.fast else 6)
    info = dict(trojkaty=baked.total(), wierzcholki=0, czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1))
    if a.only == "measure":
        return B.run(h, baked, None, a, frames, info)
    paths = L.texture(st, baked, styles(), a.out, a.variant, ao=8 if a.fast else 24)
    glb = os.path.join(a.out, f"{gear}.glb")  # the file name becomes the mesh name the game looks up
    tris, verts = baked.export(glb, paths)
    B.run(h, baked, paths, a, frames, dict(info, glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts))
