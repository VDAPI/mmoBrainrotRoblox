"""Dziki Gryf (postac.gryf_dziki, mountskin_griffin_wild): tamed by mountain hunters, no metal. Signature: a mantle of layered
shaggy hides over the rump, and from its lashings a pair of dark antlers with fans of long rust-red feathers that open upward
and outward behind the wings, past the rider's cape on both sides. A carved wooden saddle bow, bone toggles, plaited cords, a
necklace of claws, hand-painted marks in rust red, feather bundles at the wing joints.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I gryf_dziki.py --variant v2 --out DIR [--only measure | sheet,close,...] [--fast]

Variants: v1a = two fans on antlers at the hips (chosen, grown into v1); v1b = one low arc of feathers along the mantle's rear.
Saddle, girth, stirrups and the leather over the old harness come from gryf_baza.py, the shoulder leaf from gryf_niebo.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import gryf_baza as B  # noqa: E402
import gryf_board as GB  # noqa: E402
from gryf_baza import ZL, P  # noqa: E402
from gryf_niebo import SkyGriffin  # noqa: E402
from kon_baza import lay_bow_rim, lay_light_rim, lay_pads, lay_tooled, leather  # noqa: E402
from kon_kupiec import lay_wood  # noqa: E402
from lew_baza import lay_band, lay_holes  # noqa: E402

HIDE, HIDE_L, HIDE_D = "#B08A5A", "#D9BD8E", "#5E4128"
UMBER, UMBER_D = "#4A3222", "#2A1B12"
RUST, RUST_L, RUST_D = "#A24D36", "#B56C4D", "#672A1F"  # rust, not coral
BONE, BONE_D = "#D8C7A0", "#7A6444"
WOOD = "#6B4528"

for _s, _p in (("fur", (0.95, 0.0, 0.0, 0.0)), ("bone", (0.55, 0.0, 0.0, 0.0)), ("wood", (0.70, 0.0, 0.0, 0.0)), ("quill", (0.72, 0.0, 0.0, 0.0))):
    if _s not in L.K.SLOTS:
        L.K.SLOTS.append(_s)
    L.K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def streaks(cv, along, across, seed):
    """Noise drawn out along V: hair, barbs, grain (-1..1)."""
    from scipy.ndimage import zoom
    a, b = max(2, int(math.ceil(cv.H / along)) + 2), max(3, int(math.ceil(cv.W / across)) + 2)
    r = np.random.default_rng(seed).uniform(-1, 1, (a, b))
    z = zoom(r, (cv.h / a, cv.w / b), order=1)
    return np.pad(z, ((0, max(0, cv.h - z.shape[0])), (0, max(0, cv.w - z.shape[1]))), mode="edge")[:cv.h, :cv.w]


def lay_fur(root, body, tip, seed=1, tip_at=0.30, tuft=0.24):
    """Soft fur along V (V 0 = the free ends): four tiers of broad painted tufts laid like thatch, each frayed into hairs at a
    paler tip, with a soft shadow under it. Hairs over that stay weak (strong ones read as splinters of wood) and the tufts
    big and frayed (small ones with a clean edge read as feathers)."""
    def f(cv):
        big, mid, fine = streaks(cv, 0.8, 0.20, seed), streaks(cv, 0.7, 0.055, seed + 1), streaks(cv, 0.5, 0.020, seed + 2)
        lum = cv.img.mean(2, keepdims=True)
        lum = lum / max(1e-4, float(lum.mean()))
        v = np.clip(cv.V + 0.09 * big + 0.03 * mid, 0, 1)
        c = np.array([P.hexf(h) for h in (tip, body, body, root)])
        img = np.stack([np.interp(v, (0.02, tip_at, 0.58, 1.0), c[:, k]) for k in range(3)], -1)
        g, tone, hgt = np.random.default_rng(seed + 9), np.ones(img.shape[:2]), np.zeros(img.shape[:2])
        pale = np.zeros(img.shape[:2])
        n, step = max(2, int(round(cv.W / tuft))), 0.25
        for k in range(5):  # from the hem up: every tier lies over the one below
            x = np.modf(cv.su / cv.W * n + 0.5 * (k % 2) + 0.10 * np.sin(cv.V * 9 + k) + 50)
            i, x = (x[1].astype(int) % (n + 1)), (x[0] - 0.5) * 2
            at = (k * step - 0.02 + g.uniform(-0.07, 0.07, n + 1))[i] + 0.16 * np.abs(x + g.uniform(-0.45, 0.45, n + 1)[i]) ** 1.5 + 0.055 * fine + 0.05 * mid
            d = cv.V - at  # > 0: on this tuft, counted from its tip
            on = smooth(-0.02, 0.04, d)
            tone = tone * (1 - 0.20 * np.exp(-np.clip(-d, 0, 1) / 0.07) * (1 - on))
            mine = 1.03 + g.uniform(-0.07, 0.07, n + 1)[i] - 0.12 * smooth(0.05, 0.32, d)
            tone, hgt = tone * (1 - on) + mine * on, hgt * (1 - on) + (1 - 0.5 * x * x) * on
            pale = pale * (1 - on) + on * np.exp(-np.clip(d, 0, 1) / 0.10)
        img = L.mix(img, tip, pale * (0.50 - 0.25 * smooth(0.5, 1.0, cv.V)))
        cv.img = img * (0.5 + 0.5 * lum)
        cv.mul(np.clip(tone * (1 + 0.08 * big + 0.10 * mid + 0.14 * fine), 0.35, 1.5))
        cv.hgt = cv.hgt + 0.8 * hgt + 0.5 * mid + 0.35 * fine
    return f


def lay_barbs(bands, seed=1, rays=32, shaft=0.035):
    """A painted feather, V 0 = the tip: `bands` = (V, colour) from tip to quill with hand-made edges, barbs that sweep toward
    the tip, a pale shaft."""
    def f(cv):
        x = cv.su / cv.W * 2
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(seed))
        v = cv.V + 0.10 * np.abs(x) + 0.016 * n
        img = np.zeros_like(cv.img) + P.hexf(bands[-1][1])
        for at, col in bands[::-1]:
            img = L.mix(img, col, 1 - smooth(at - 0.008, at + 0.008, v))
        cv.img = img
        ph = (cv.V + 0.12 * np.abs(x)) * rays
        g = np.abs(np.modf(ph + 50)[0] - 0.5) * 2
        cv.mul(0.89 + 0.17 * g + 0.10 * n)
        cv.mul(1 - 0.22 * smooth(0.0, 0.8, x))  # one half of the vane lies in the shade of the shaft
        k = 1 - smooth(shaft * 0.9, shaft * 1.8, np.abs(x) * (0.35 + 0.65 * smooth(0, 0.6, 1 - cv.V)))
        cv.img = L.mix(cv.img, "#E2CFA4", k * smooth(0.10, 0.45, cv.V) * 0.85)
        cv.hgt = cv.hgt + 0.6 * g + 1.2 * k
    return f


def lay_plait(p=0.075, dark="#20140C"):
    """A three-strand plait seen all round."""
    def f(cv):
        s = cv.sv / p
        a = np.modf(s + np.abs(np.modf(cv.U * 2 + 10)[0] - 0.5) * 2 + 50)[0]
        k = np.sin(math.pi * a)
        cv.mul(0.45 + 0.75 * k)
        cv.img = L.mix(cv.img, dark, (1 - smooth(0.05, 0.30, k)) * 0.8)
        cv.hgt = cv.hgt + 1.4 * k
    return f


def lay_marks(draw, col=RUST, relief=-0.15, alpha=0.92, ragged=0.9, seed=3, edge=None):
    """Paint put on by hand: `draw(d, q, s)` fills shapes on an ImageDraw, q(x, y) = a point in studs from the piece's lower
    middle, s = pixels a stud. The paint is thin in places and its rim is darker, as pigment dries."""
    from PIL import Image, ImageDraw

    def f(cv):
        z = 4
        im = Image.new("L", (cv.w * z, cv.h * z), 0)
        draw(ImageDraw.Draw(im), lambda x, y: tuple(c * z for c in cv.px(x, y)), cv.ppu * z, cv)
        k = np.asarray(im.resize((cv.w, cv.h), Image.BOX), np.float32) / 255
        n = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.022), np.random.default_rng(seed))
        soft = L.K.blur(k, max(0.8, cv.ppu * 0.008))
        m = smooth(0.42, 0.58, soft + 0.10 * n * ragged)
        rim = m * (1 - smooth(0.62, 0.92, soft))
        lum = cv.img.mean(2, keepdims=True)
        lum = lum / max(1e-4, float(lum.mean()))
        cv.img = cv.img * (1 - (m * alpha)[..., None]) + P.hexf(col) * lum ** 0.6 * (m * alpha)[..., None]
        cv.mul(1 - 0.35 * rim + 0.10 * m * n)
        if edge:
            cv.img = L.mix(cv.img, edge, rim * 0.7)
        cv.hgt = cv.hgt + relief * m
    return f


def line(d, q, s, pts, w):
    g = [q(*p) for p in pts]
    d.line(g, fill=255, width=max(1, int(w * s)), joint="curve")
    r = w * s / 2
    for a, b in (g[0], g[-1]):
        d.ellipse((a - r, b - r, a + r, b + r), fill=255)


def spiral(cx, cy, r, turns=1.6, start=0.0, turn=1, n=40, inner=0.16):
    t = np.linspace(0, 1, n)
    a = start + turn * t * turns * 2 * math.pi
    rr = r * (1 - (1 - inner) * t)
    return list(zip(cx + rr * np.cos(a), cy + rr * np.sin(a)))


def lay_hatch(inset=0.075, w=0.020, tooth=0.075, step=0.085, col=RUST):
    """A painted border along every edge: one line and short strokes standing on it, even all the way round."""
    def f(cv):
        d0 = np.minimum(cv.sv, cv.H - cv.sv)
        d1 = cv.edge if not cv.closed else np.full_like(cv.sv, 9.0)
        d = np.minimum(d0, d1)
        s = np.where(d0 < d1, cv.su, cv.sv - cv.H / 2)
        n = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), np.random.default_rng(4))
        k = 1 - smooth(w * 0.4, w * 0.6, np.abs(d - inset + 0.004 * n))
        g = np.abs(np.modf(s / step + 100)[0] - 0.5) * step
        u = (d - inset) / tooth  # small filled triangles, points inward
        k = np.maximum(k, (u > 0) * (1 - smooth(0.0, 0.006, g - step * 0.40 * (1 - u) - 0.002 * n)) * (u < 1))
        cv.img = L.mix(cv.img, col, k * (0.86 + 0.10 * n))
        cv.mul(1 - 0.18 * np.exp(-((d - inset + w) / 0.012) ** 2))
    return f


def stag(d, at):
    """Painted on the flap: a stag at full stretch, as on a cave wall."""
    d.polygon([at(x, y) for x, y in ((0.05, 0.50), (0.16, 0.58), (0.38, 0.57), (0.58, 0.62), (0.68, 0.74), (0.76, 0.84), (0.84, 0.85), (0.98, 0.76), (0.96, 0.71), (0.84, 0.72),
                                     (0.78, 0.60), (0.72, 0.44), (0.60, 0.38), (0.40, 0.42), (0.24, 0.36), (0.12, 0.40))], fill=255)
    for leg in (((0.68, 0.46), (0.86, 0.34), (0.99, 0.36)), ((0.63, 0.42), (0.74, 0.22), (0.90, 0.16)), ((0.18, 0.46), (0.12, 0.24), (-0.06, 0.12)), ((0.27, 0.42), (0.27, 0.20), (0.10, 0.04))):
        w = 0.062
        for a, b in zip(leg, leg[1:]):
            d.line([at(*a), at(*b)], fill=255, width=int(w * at.s))
            x, y = at(*b)
            d.ellipse((x - w * at.s / 2, y - w * at.s / 2, x + w * at.s / 2, y + w * at.s / 2), fill=255)
            w = 0.045
    w = int(0.036 * at.s)
    d.line([at(0.80, 0.83), at(0.72, 0.99), at(0.56, 1.10), at(0.38, 1.12)], fill=255, width=w, joint="curve")
    for a, b in (((0.72, 0.99), (0.80, 1.14)), ((0.62, 1.06), (0.66, 1.22)), ((0.50, 1.11), (0.50, 1.25))):
        d.line([at(*a), at(*b)], fill=255, width=w)


STAG = (-0.352, -0.115, 0.29, 0.65)  # behind the rider's heel


def stag_cut(d, at):
    pass


def lay_disc(cv):
    """Carved bone: a rim of notches, a three-armed whorl, the cuts rubbed with rust."""
    x, y = cv.su / cv.W * 2, (cv.V - 0.5) * 2
    r, a = np.hypot(x, y), np.arctan2(y, x)
    q = np.modf(a / (2 * math.pi) * 3 + r * 0.9 + 10)[0]
    arm = np.exp(-((q - 0.5) / (0.09 + 0.06 * r)) ** 2) * smooth(0.14, 0.22, r) * smooth(0.64, 0.58, r)
    ring = np.exp(-((r - 0.70) / 0.035) ** 2)
    n = np.modf(a / (2 * math.pi) * 18 + 10)[0]
    notch = np.exp(-((n - 0.5) / 0.14) ** 2) * smooth(0.76, 0.80, r) * smooth(1.0, 0.96, r)
    dot = 1 - smooth(0.09, 0.12, r)
    k = np.clip(np.maximum(np.maximum(arm, ring), np.maximum(notch, dot)), 0, 1)
    cv.img = L.mix(cv.img, RUST_D, k * 0.92)
    cv.hgt = cv.hgt - 1.3 * k


def wood(seed, layers=()):
    return dict(kind="cloth", col=WOOD, weave=0.0, mottle=0.06, fold_amount=0.0, edge_light=0.0, layers=[lay_wood(seed)] + list(layers) + [lay_light_rim(0.04, "#A87C4C"), L.lay_edge_wear("#B78B58", 0.5, 0.014, seed)])


def bone(seed, layers=(), col=BONE, dens=1.0):
    return dict(kind="cloth", col=col, weave=0.0, mottle=0.14, fold_amount=0.0, edge_light=0.0, density=dens, layers=list(layers) + [L.lay_edge_wear("#F4E8C8", 0.5, 0.014, seed)])


def fur(root, body, tip, seed, tip_at=0.30):
    return dict(kind="cloth", col=body, weave=0.0, mottle=0.05, fold_amount=0.34, edge_light=0.0, layers=[lay_fur(root, body, tip, seed, tip_at)])


def draw_cantle(d, q, s, cv):
    """Cut into the bow's back: two curling horns either side of the boss, notches below them; red pigment rubbed into the cuts."""
    for sg in (-1, 1):
        w = 0.036
        line(d, q, s, [(sg * 0.16, cv.H * 0.30), (sg * 0.24, cv.H * 0.24)] + spiral(sg * 0.33, cv.H * 0.50, 0.135, 1.35, -math.pi / 2, sg), w)
        for k in range(3):
            line(d, q, s, [(sg * (0.27 + 0.075 * k), cv.H * 0.12), (sg * (0.30 + 0.075 * k), cv.H * 0.20)], 0.022)


def draw_pad(d, q, s, cv):
    """On the shoulder: a big whorl, three claw strokes under it."""
    line(d, q, s, spiral(0, cv.H * 0.60, 0.27, 2.1, math.pi / 2, 1, 70, 0.10), 0.050)
    for k in (-1, 0, 1):
        line(d, q, s, [(k * 0.13 - 0.02, cv.H * 0.285), (k * 0.13 + 0.03, cv.H * 0.15)], 0.044)


def styles():
    st = B.base_styles(HIDE, HIDE_D, (stag, stag_cut))
    st["cantle"] = wood(18, [lay_marks(draw_cantle, "#994432", -1.3, 0.92, 0.4, edge="#24150B")])
    st["pommel"] = wood(19)
    st["stirrup"] = wood(20)
    st["tread"] = wood(21)
    st["seat"] = leather("#6E4B2E", 1, layers=[lay_pads()], rub=0.36, rub_col="#A67C4E")
    st["padded"] = leather("#6E4B2E", 2, layers=[L.lay_stitches((0.07,), col=HIDE_L, seed=6)], rub_col="#A67C4E")
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#8A6440", 3, layers=[
            L.lay_stitches((0.12,), seed=4, col=HIDE_L), lay_tooled(-sd, stag, stag_cut, box=STAG, ground="#5A3D25", raised=RUST),
            lay_light_rim(col=HIDE_L)], stitch=False, rub=0.24, rub_col="#B58D5C")
    st["strap"] = leather(UMBER, 4, rub=0.30, rub_col="#8A6440")
    st["girth"] = leather(UMBER, 14, rub=0.25, rub_col="#8A6440", stitch=False, layers=[lay_band()])
    st["stirrupstrap"] = leather("#5E4128", 15, rub=0.45, rub_col="#A67C4E", stitch=False, layers=[L.lay_stitches((0.026,), ends=False, col=HIDE_L, seed=8), lay_holes()])
    st["fender"] = leather("#6E4B2E", 16, layers=[L.lay_stitches((0.045,), col=HIDE_L, seed=9), lay_light_rim(col=HIDE_L)], stitch=False, rub=0.35, rub_col="#A67C4E")
    st["bowrim"] = leather(UMBER, 7, layers=[lay_bow_rim(col=HIDE)], stitch=False, rub=0.0)
    st["under"] = leather(UMBER_D, 8, stitch=False, rub=0.1)
    st["gusset"] = leather("#3E2A1D", 26, stitch=False, rub=0.10, rub_col="#523726")
    st["tonguepad"] = leather("#6E4B2E", 5, layers=[lay_pads()], rub=0.3, rub_col="#A67C4E")
    st["cloth"] = leather(HIDE, 6, layers=[lay_hatch()], stitch=False, rub=0.25, rub_col=HIDE_L)
    st["nail"] = bone(22)
    st["coin"] = bone(56, dens=1.4)
    st["medal"] = bone(52, [lay_disc], dens=1.6)
    st["pelt0"] = fur(UMBER_D, UMBER, "#8A6844", 31)
    st["pelt1"] = fur("#4E3420", "#7E5C39", "#94714A", 34)
    st["pelt2"] = fur("#6B4A2C", "#A9845A", "#C4A373", 37)
    st["cuff"] = fur(UMBER_D, "#5C3F28", HIDE, 44)
    st["breastband"] = leather("#8A6440", 45, layers=[lay_hatch(0.040, 0.018, 0.085, 0.10), lay_light_rim(0.02, HIDE_L)], stitch=False, rub=0.2, rub_col="#B58D5C")
    st["plait"] = dict(kind="cloth", col="#7A5232", weave=0.0, mottle=0.08, fold_amount=0.0, edge_light=0.0, layers=[lay_plait()])
    st["binding"] = dict(kind="cloth", col="#893F30", weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[lay_plait(0.055, "#3A130D")])
    st["antler"] = dict(kind="cloth", col="#503624", weave=0.0, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[lay_antler])
    st["tine"] = dict(kind="cloth", col="#573B26", weave=0.0, mottle=0.10, fold_amount=0.0, edge_light=0.0, layers=[lay_antler])
    st["claw"] = dict(kind="cloth", col="#3A2A1E", weave=0.0, mottle=0.10, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#1C1410"), (0.6, "#4A3524"), (1, "#8A6C48")])])
    st["toggle"] = bone(63, [lay_toggle], dens=1.5)
    st["quill0"] = dict(kind="cloth", col=RUST, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=1.3, layers=[
        lay_barbs(((0.17, "#24130E"), (0.23, HIDE_L), (0.60, RUST), (0.66, "#24130E"), (1.1, RUST_D)), 71)])
    st["quill1"] = dict(kind="cloth", col=RUST, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=1.3, layers=[
        lay_barbs(((0.12, "#24130E"), (0.34, RUST), (0.38, "#24130E"), (0.52, RUST), (0.56, "#24130E"), (1.1, "#8F4030")), 73)])
    st["quill2"] = dict(kind="cloth", col=UMBER, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=1.2, layers=[
        lay_barbs(((0.20, "#1C110B"), (0.26, RUST_L), (1.1, "#5A3822")), 75)])
    st["shoulder"] = leather("#A98254", 40, layers=[L.lay_stitches((0.05,), col=UMBER_D, seed=41), lay_marks(draw_pad, RUST), lay_light_rim(col=HIDE_L)], stitch=False, rub=0.22, rub_col=HIDE_L)
    st["shoulderlow"] = leather("#6E4B2E", 43, layers=[L.lay_stitches((0.06,), col=HIDE_L, seed=42), lay_light_rim(col="#A67C4E")], stitch=False, rub=0.3, rub_col="#A67C4E")
    st["strapcoat"] = leather(UMBER, 27, stitch=False, rub=0.1, rub_col="#6E4B2E")  # the loose end of the animal's own strap: dark as the girth
    return st


def lay_antler(cv):
    """Dark ridged horn, rubbed a little paler toward the point (V 1), never light: it stands before white plumage."""
    n, m = streaks(cv, 0.5, 0.03, 5), streaks(cv, 0.12, 0.05, 6)
    cv.mul(np.clip(1 + 0.30 * n + 0.18 * m, 0.4, 1.5))
    cv.img = L.mix(cv.img, "#8E683F", smooth(0.45, 1.0, cv.V) * (0.62 + 0.25 * n))
    cv.hgt = cv.hgt + 1.0 * n + 0.6 * m


def lay_toggle(cv):
    k = np.exp(-((cv.V - 0.5) / 0.09) ** 2)
    cv.img = L.mix(cv.img, UMBER_D, k * 0.95)
    for v in (0.25, 0.75):
        cv.img = L.mix(cv.img, BONE_D, np.exp(-((cv.V - v) / 0.025) ** 2) * 0.9)


class WildGriffin(SkyGriffin):
    CANTLE = (0.44, 3)
    BOSS = (0.47, 0.165)
    ARMPIT = (0.70, 2.25, -1.86, -0.76)  # 0.1 further back than the sky set: pale coat showed there in the gallop
    # the sky griffin's leaf, its rear upper corner cut off: in the trot and gallop that corner rose to 0.024 from the stirrup
    LEAF = SkyGriffin.LEAF[:2] + tuple((r[0], r[1], r[2] + 0.15, r[3], r[4] - 0.045, r[5]) for r in SkyGriffin.LEAF[2:6]) + ((-1.05, 2.27, 3.02, 1.21, 1.21, 1.12), (-0.97, 2.34, 2.86, 1.17, 1.17, 1.12), (-0.91, 2.46, 2.66, 1.14, 1.14, 1.12))
    # its pad, the front of the upper rows 0.07 further out: the old blue strap came through there in the first gallop frame
    PAD = (((2.76, 1.24, 0.99, 1.18), (3.16, 1.30, 0.97, 1.17), (3.62, 1.26, 0.96, 1.03), (4.00, 0.95, 0.74, 0.76)), -1.55, 0.56)

    def __init__(self, variant):
        super().__init__(variant)
        self.b = variant == "v1b"
        self.rough = variant in ("v1a", "v1b")

    # ------------------------------------------------------------------------------------------------ small parts
    def quill(self, name, p, d, face, ln, w, bind, part, k=0, bend=None, sag=0.10):
        """A long stiff feather: a bare quill, a broad vane, a blunt end, bowed; two faces that meet in a sharp edge."""
        d, bend = unit(d), V(0, 0, 0) if bend is None else np.asarray(bend, float)
        side = unit(np.cross(face, d))
        n = np.cross(d, side)
        for f in (1, -1):
            rows = []
            for a, half in ((0.0, 0.16), (0.13, 0.30), (0.26, 0.86), (0.55, 1.0), (0.80, 0.90), (0.94, 0.52), (1.0, 0.06)):
                c = p + d * ln * a + bend * a * a
                rows.append([c + side * w / 2 * half * q + n * (0.024 * f * (1 - abs(q)) - sag * w * abs(q)) for q in (-1, 0, 1)])
            self.st.grid(f"{name}{f}", np.array(rows)[::-1], "quill", "quill%d" % k, bind, part, inside=p + d * ln * 0.5 - n * 5 * f, uv="norm", share="quill%d" % k, dens=1.3)

    def rod(self, name, pts, radius, slot, style, bind, part, sides=5, caps=(True, True), share=None, dens=1.0):
        """A bent rod whose rings follow each other without a twist (Set.tube turns a ring over where the path passes a pole, and
        the rod pinches there)."""
        p = np.array([np.asarray(q, float) for q in pts])
        t = unit(np.concatenate([p[1:2] - p[:1], p[2:] - p[:-2], p[-1:] - p[-2:-1]]))
        x = unit(np.cross(t[0], V(0.21, 0.93, 0.31)))
        th = np.linspace(0, 2 * math.pi, sides + 1)[:-1]
        rows = []
        for i, (c, d) in enumerate(zip(p, t)):
            x = unit(x - d * (x @ d))
            y = np.cross(d, x)
            r = radius(i / (len(p) - 1)) if callable(radius) else radius
            rows.append(c + (np.cos(th)[:, None] * x + np.sin(th)[:, None] * y) * r)
        self.st.grid(name, np.array(rows), slot, style, bind, part, closed=True, uv="norm", share=share, dens=dens, caps=(p[0] if caps[0] else None, p[-1] if caps[1] else None))
        self.st.pieces[-1].tube_path = [L.vec(q) for q in p]

    def spike(self, name, pts, r0, r1, style, bind, part, slot="bone", sides=4, share=None, dens=1.0):
        """A horn: tine, claw. Round at the root, a real point."""
        self.rod(name, pts, lambda t: r0 + (r1 - r0) * t ** 0.85, slot, style, bind, part, sides=sides, share=share, dens=dens)

    def cord(self, name, pts, r, bind, part, style="plait", sides=4, share=None):
        self.rod(name, pts, r, "hide", style, bind, part, sides=sides, caps=(False, False), share=share)

    def toggle(self, name, p, d, bind, part, ln=0.20, r=0.034):
        d = unit(d)
        self.st.tube(name, [p - d * ln / 2, p - d * ln * 0.22, p, p + d * ln * 0.22, p + d * ln / 2], lambda t: r * (0.62 + 0.55 * abs(math.sin(2 * math.pi * t)) if 0.02 < t < 0.98 else 0.5),
                     "bone", "toggle", bind, part, sides=5, share="toggle", dens=1.4)

    # ------------------------------------------------------------------------------------------------ the signature
    def mt(self, r, a, off=0.0):
        """The mantle's own frame on the croup: a = -90..90 degrees round the saddle's back (0 toward the tail), r 0..1 out."""
        r, a = np.broadcast_arrays(np.asarray(r, float), np.radians(np.asarray(a, float)))
        c, s = np.cos(a), np.sin(a)
        k = (np.abs(c) ** 2.6 + np.abs(s) ** 2.6) ** (-1 / 2.6)
        t = r * k * s * 0.80
        v = 0.085 * np.clip(1.2 - r, 0, 1) + r * k * c * 0.90 - 0.30 * np.exp(-(t / 0.16) ** 2) * r ** 3
        return self.cr(np.clip(v, 0, 1), t, off)

    # from, to (r), locks, lift at the root, thickness of a lock, how far the hem stands off at the back / at the sides
    PELTS = ((0.60, 1.16, 19, 0.050, 0.065, 0.06, 0.24), (0.38, 0.94, 17, 0.095, 0.075, 0.07, 0.24), (0.10, 0.70, 15, 0.105, 0.070, 0.06, 0.18))

    def mantle(self):
        """Three pelts, each laid over the hem of the one below. A pelt is one sheet of heavy locks: every lock has its own width,
        length (+-30%), and thickness and ends in one long point with a shorter one beside it. Two or three neighbours lean together
        into a clump, a deep gap parts the clumps; toward the flanks the tips bend down along the thigh."""
        st = self.st
        for k, (r0, r1, n, base, thick, back, flank) in enumerate(self.PELTS):
            g = np.random.default_rng(60 + k)
            w = g.uniform(0.55, 1.6, n)
            e = np.concatenate([[0], np.cumsum(w)]) / w.sum() * 2 - 1
            a, tip, up, lean = [], [], [], []
            left, size = 0, 1
            for i in range(n):
                if left == 0:
                    left = size = int(g.integers(2, 4))
                mate = (size - left) / (size - 1) * 2 - 1  # -1 the first of its clump .. 1 the last
                left -= 1
                ln = (g.uniform(-0.30, 0.22) - 0.08 * abs(mate)) * (r1 - r0)
                big = 0.35 + 0.65 * (w[i] - 0.55) / 1.05
                q, x = g.random() < 0.5, lambda t, i=i: e[i] + (e[i + 1] - e[i]) * t  # noqa: E731
                split = big > 0.6
                a += [x(0), x(0.40 if q else 0.26)] + ([x(0.64 if q else 0.44), x(0.82 if q else 0.70)] if split else [])
                long, short = ln + 0.03 * big, ln - g.uniform(0.05, 0.10)
                tip += [ln - (0.24 if mate == -1 else 0.09), long] + ([ln - 0.13, short] if split else [])
                if split and not q:
                    tip[-3], tip[-1] = tip[-1], tip[-3]
                up += [0.0, 0.5 + 0.6 * big] + ([0.45 + 0.4 * big, 0.45 + 0.5 * big] if split else [])
                ll = -4.5 * mate + g.uniform(-1.5, 1.5)
                lean += [ll * 0.3, ll] + ([ll, ll * 0.7] if split else [])
            a, tip, up, lean = np.array(a + [1.0]) * 90, np.array(tip + [-0.10]), np.array(up + [0.0]), np.array(lean + [0.0])
            tip = np.minimum(tip, 0.06 - 0.42 * smooth(58, 88, np.abs(a)))
            tip[0] = tip[-1] = -0.26  # the front corners are worn away: no strip hangs there by itself
            f = np.array([0.0, 0.20, 0.55, 1.0])[:, None]  # 0 = the hem
            r = r0 + (r1 + tip[None] - r0) * (1 - f)
            s = smooth(25, 75, np.abs(a))[None]
            h = (1 - f)
            off = base + (back + (flank - back) * s) * h ** 1.5 + up[None] * thick * np.array([0.25, 0.95, 1.05, 0.3])[:, None]
            off = off - (up == 0)[None] * np.array([0.03, 0.035, 0.02, 0.0])[:, None]
            P0, N = self.mt(r, a[None] + lean[None] * h ** 2, off)
            P0[..., 1] -= (0.03 + 0.13 * s) * h ** 2.2  # hair hangs
            st.plate(f"pelt{k}", P0, "fur", f"pelt{k}", self.b_croup, "Futro", N, thick=0.018, sides="b", inside=V(0, 2.7, 1.0), uv="norm", dens=0.85,
                     fold=np.pad(np.broadcast_to(np.where(up > 0, 0.3, -0.8), P0.shape[:2]), ((1, 0), (0, 0)), mode="edge"))
            st.pieces[-1].soft = True
        # three short locks over the root of the tail, from under the bow, over the hem of the top pelt: a black hole gaped there
        u = np.linspace(-1, 1, 7)
        ridge = np.arange(7) % 2 == 1
        rows = []
        for v, w, o in (((0.70, 0.86), 1.25, 0.075), ((0.63, 0.70), 1.15, 0.14), ((0.46, 0.46), 1.05, 0.205), ((0.16, 0.16), 0.9, 0.19)):
            rows.append(self.cr(np.where(ridge, v[1], v[0]), 0.21 * w * u, o + 0.03 * ridge)[0])
        rows = np.array(rows)
        rows[0, 3], rows[1, 3] = V(0.03, 3.70, 2.05), V(0.01, 3.83, 1.72)  # the middle one lies on the tail itself
        rows[0, (2, 4)] += V(0, 0.05, 0.02)
        st.plate("tailtuft", rows, "fur", "pelt2", self.b_croup, "Futro", L.grid_normals(rows, V(0, 1, 0.6)), thick=0.03, sides="b", uv="norm", dens=0.9,
                 fold=np.pad(np.broadcast_to(np.where(ridge, 0.3, -0.5), rows.shape[:2]), ((1, 0), (0, 0)), mode="edge"))
        st.pieces[-1].soft = True

    HUB = V(1.46, 3.07, 1.74)
    # degrees round the vertical axis, the outer edge back (a fan square to the rear camera is a line from the side), and every other
    # feather that much to and fro: a flat fan is a line from somewhere
    TURN, CUP = 25, 9
    # the feathers of a fan: how far round it stands (degrees up from level), how far back it leans, length, pattern
    FAN = ((44, 0.32, 1.18, 0), (31, 0.30, 1.32, 1), (13, 0.30, 1.30, 0), (-5, 0.28, 1.24, 1), (-24, 0.26, 1.10, 0), (-44, 0.24, 0.90, 1))

    def fans(self):
        """v1a: from the middle of the back an antler runs out over each hip, then climbs behind the wing: dark horn against white
        plumage, past any cape. A fan of long feathers is lashed to it at the hip, square to the player's camera."""
        st, b = self.st, self.b_frame
        t = np.array([0.03, 0.17, 0.32, 0.46])

        def turn(v, more=0.0):
            c, s = math.cos(math.radians(self.TURN + more)), math.sin(math.radians(self.TURN + more))
            return V(v[0] * c - v[2] * s, v[1], v[0] * s + v[2] * c)
        face = V(-0.10, 0.45, 0.90)
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            o, _ = self.cr(0.25 - 0.03 * sd + 0.0 * t, t, np.array([0.36, 0.36, 0.35, 0.33]))
            beam = [q for q in o] + [self.HUB + V(-0.16, 0.0, -0.16), self.HUB + V(0.12, 0.06, 0.12), V(1.76, 3.42, 2.16), V(2.10, 3.66, 2.36), V(2.36, 4.06, 2.46), V(2.44, 4.54, 2.46), V(2.34, 4.98, 2.42)]
            beam = np.array(beam)
            beam[1:-1] = (beam[:-2] + beam[2:] + 6 * beam[1:-1]) / 8
            self.rod(f"beam{sd}", [q * m for q in beam], lambda u: 0.130 * (1 - 0.80 * max(0, u - 0.45) / 0.55), "wood", "antler", b, "Poroze", sides=6, share="beam")
            for k, (i, d, ln) in enumerate(((6, V(-0.05, 0.98, 0.25), 0.66), (7, V(0.10, 0.98, 0.10), 0.74), (8, V(0.92, 0.42, 0.05), 0.44), (9, V(0.80, 0.70, 0.0), 0.40))):
                p, d = beam[i], unit(d)
                self.spike(f"tine{k}{sd}", [q * m for q in (p, p + d * ln * 0.55 + V(0.05, -0.02, 0.02), p + d * ln + V(-0.02, 0.05, 0.0))], 0.096, 0.017, "tine", b, "Poroze", slot="wood", share="tine")
            hub = self.HUB
            for k, (deg, z, ln, q) in enumerate(self.FAN):
                d, c = V(math.cos(math.radians(deg)), math.sin(math.radians(deg)), z), self.CUP * (1 if k % 2 else -1)
                self.quill(f"plume{k}{sd}", (hub + turn(unit(d) * 0.05 + V(0, 0.01, 0.025 * (k % 2)), c)) * m, turn(d, c) * m, turn(face, c) * m, ln, 0.35, b, "Piora", q, turn(V(0.02, -0.03, 0.07), c) * m)
            for k, (deg, ln) in enumerate(((38, 0.66), (4, 0.70), (-30, 0.58))):  # short dark coverts over the quills
                d = V(math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0.34)
                self.quill(f"plumec{k}{sd}", (hub + turn(V(0.0, 0.0, 0.085))) * m, turn(d) * m, turn(face) * m, ln, 0.26, b, "Piora", 2, turn(V(0.02, 0.0, 0.06)) * m)
            q = unit(beam[3] - beam[2])
            self.lash(f"lashb{sd}", (beam[2] + beam[3]) / 2 * m, q * m, 0.152, b)  # tied down to the saddle, a bone toggle in the knot
            self.toggle(f"toggle{sd}", ((beam[2] + beam[3]) / 2 + V(0.02, 0.125, 0.11)) * m, (q + V(0, 0.2, 0.5)) * m, b, "Poroze", 0.26, 0.046)
            self.lash(f"lash{sd}", (hub + V(-0.02, 0.02, 0.0)) * m, (beam[5] - beam[4]) * m, 0.158, b)

    def lash(self, name, p, d, r, bind, part="Poroze"):
        d = unit(d)
        self.st.tube(name, [p - d * 0.12, p - d * 0.08, p + d * 0.08, p + d * 0.12], lambda u: r * (1.0 if 0.1 < u < 0.9 else 0.72), "hide", "binding", bind, part, sides=7, share="lash", dens=1.3)

    def arc(self):
        """v1b: one low arc of feathers from hip to hip along the rear of the mantle, antlers lying outward under it."""
        b = self.b_frame
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            for k, a in enumerate((14, 30, 46, 62, 78, 94)):
                x = math.radians(a)
                p, n = self.mt(0.42, min(a, 88), 0.24)
                ln = 0.70 + 0.75 * smooth(10, 70, a)
                d = V(0.95 * math.sin(x), 0.34 - 0.16 * math.sin(x), 0.95 * math.cos(x) + 0.35)
                self.quill(f"plume{k}{sd}", p * m, d * m, V(0.1, 0.9, 0.35) * m, ln, 0.34, b, "Piora", k % 2, V(0, 0.10, 0.05) * m)
            p0, _ = self.cr(0.22, 0.05, 0.25)
            beam = [p0, self.cr(0.22, 0.30, 0.25)[0], V(1.25, 3.25, 1.15), V(1.80, 3.10, 1.35), V(2.20, 3.25, 1.75)]
            self.st.tube(f"beam{sd}", [q * m for q in beam], lambda u: 0.07 * (1 - 0.8 * u), "bone", "antler", b, "Poroze", sides=6)
            for k, i in enumerate((2, 3)):
                self.spike(f"tine{k}{sd}", [np.array(beam[i]) * m, (beam[i] + V(0.10, -0.05, 0.35)) * m, (beam[i] + V(0.22, 0.15, 0.62)) * m], 0.045, 0.006, "tine", b, "Poroze")

    LEAF_LEG = 0.26  # the share of the leaf that goes with the leg (half in the sky set: there it slid out behind the pad)

    def shoulders(self):
        """The sky set's two layers; the leaf hangs more on the pad's straps and reaches 0.15 further up under it."""
        n = len(self.st.pieces)
        super().shoulders()
        for p in self.st.pieces[n:]:
            if p.name.startswith("lame1"):
                sd = -1 if p.name.endswith("-1") else 1
                leg, top, k = self.rigid(V(1.21 * sd, 2.68, -1.56), self.shoulder_skin, 40), self.b_strap[sd], self.LEAF_LEG
                self.st.binds[id(p)] = lambda pos, leg=leg, top=top, k=k: leg(pos) * k + top(pos).mean(0) * (1 - k)

    def signature(self):
        self.mantle()
        (self.arc if self.b else self.fans)()
        self.shoulders()
        if not self.rough:
            self.details()

    def ragged(self, name, top, down, out, ln, style, bind, part, n=8, seed=1, close=False, share=None):
        """A short fringe of fur along a line of points: wedge-shaped locks that hang from it."""
        g = np.random.default_rng(seed)
        top = np.asarray(top, float)
        q = np.linspace(0, 1, len(top))
        u = np.linspace(0, 1, 2 * n + 1)[:-1 if close else None]
        at = lambda A: np.stack([np.interp(u, q, np.asarray(A)[:, k]) for k in range(3)], -1)  # noqa: E731
        T, O = at(top), unit(at(np.broadcast_to(out, top.shape)))
        D = unit(at(np.broadcast_to(down, top.shape)))
        ridge = np.arange(len(u)) % 2 == 1
        far = np.where(ridge, g.uniform(0.85, 1.15, len(u)), g.uniform(0.40, 0.60, len(u))) * ln
        up = np.where(ridge, 0.045, 0.0)
        rows = np.array([T + D * far[:, None] + O * (0.045 + up * 0.4)[:, None], T + D * (far * 0.55)[:, None] + O * (0.03 + up)[:, None], T - D * 0.03])
        fold = np.broadcast_to(np.where(ridge, 0.4, -0.7), rows.shape[:2])
        if close:
            self.st.grid(name, rows, "fur", style, bind, part, closed=True, uv="norm", inside=T.mean(0) + D.mean(0) * ln * 0.5, share=share, fold=fold, dens=0.9)
        else:
            self.st.plate(name, rows, "fur", style, bind, part, np.broadcast_to(O, rows.shape), thick=0.03, sides="b", uv="norm", share=share, dens=0.9, fold=np.pad(fold, ((1, 0), (0, 0)), mode="edge"))
        self.st.pieces[-1].soft = True

    def necklace(self):
        """A painted leather breastband from shoulder to shoulder, claws on a plaited cord along its lower edge, a carved bone disc
        in the middle. The band is broad for a reason: in a gallop the griffin's own chest folds open right behind it."""
        b = self.b_chest
        a = np.linspace(-78, 78, 15)
        mid = lambda q: 2.35 + 0.50 * np.abs(np.asarray(q, float) / 74) ** 1.25  # noqa: E731
        y = mid(a)
        P0, N = self.on_chest(y[None] + np.array([[-0.14], [0.0], [0.14]]), a[None] * np.ones((3, 1)), np.array([[0.025], [0.045], [0.025]]) + 0 * a[None])
        self.st.plate("breastband", P0, "hide", "breastband", b, "Naszyjnik", N, thick=0.05, sides="tb", dens=1.2)
        a = np.linspace(-72, 72, 13)  # (its ends stay under the shoulder leaf, longer ones come through it)
        p, _ = self.on_chest(mid(a) - 0.13, a, 0.060 - 0.050 * smooth(62, 72, np.abs(a)))
        self.cord("necklace", p, 0.034, b, "Naszyjnik")
        for j, x in enumerate((-45, -32, -20, 20, 32, 45, -8.5, 8.5)):
            y = float(mid(x)) - 0.13
            p, n = self.on_chest(np.array([y]), np.array([float(x)]), np.array([0.075]))
            p, n, ln = p[0], n[0], 0.36 - 0.0022 * abs(x)
            rb = L.point_bind(self.st, p, self.chest_skin, 12)
            self.spike(f"claw{j}", [p + V(0, 0.03, 0), p + V(0, -ln * 0.45, 0) + n * 0.05, p + V(0, -ln * 0.8, 0) + n * 0.035, p + V(0, -ln, 0) - n * 0.01], 0.056, 0.006, "claw", rb, "Naszyjnik", sides=4, share="claw", dens=1.3)
        p, n = self.on_chest(np.array([2.36]), np.array([0.0]), np.array([0.07]))
        self.disc("chestboss", p[0], n[0], 0.17, "medal", L.point_bind(self.st, p[0], self.chest_skin, 12), "Naszyjnik", dome=0.03)
        self.st.pieces[-1].share = "medal"

    def wingties(self):
        """A plaited cord bound round the bend of each wing, a small bundle of feathers and a bone toggle at its knot."""
        st = self.st
        path = np.array([V(0.92, 4.95, -0.62), V(1.12, 5.22, -0.50), V(1.36, 5.24, -0.24), V(1.58, 5.12, 0.08), V(1.72, 4.98, 0.38)])
        s = np.linspace(0, 1, 26)
        c = np.stack([np.interp(s, np.linspace(0, 1, 5), path[:, k]) for k in range(3)], -1)
        for _ in range(6):
            c[1:-1] = (c[:-2] + c[2:] + 2 * c[1:-1]) / 4
        ax = unit(np.gradient(c, axis=0))
        up = V(0.35, 0.80, -0.75)
        e1 = unit(up - ax * (ax @ up)[:, None])
        e2 = np.cross(ax, e1)
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            th = np.radians(np.linspace(-120, 120, 40))
            d = (np.cos(th)[None, :, None] * e1[:, None] + np.sin(th)[None, :, None] * e2[:, None]) * m
            sh = L.Shell(st.m, L.face_mask(st.m, self.wings), np.repeat((c * m)[:, None], 40, 1), d, reach=0.9, soft=1.6)
            for k, v in enumerate((0.40, 0.47)):
                u = np.linspace(0.10, 0.90, 11)
                self.cord(f"wingcord{k}{sd}", sh.at(np.full(11, v), u, 0.012), 0.030, self.b_wing[sd], "Skrzydla", "plait", share="wingcord")
            j = int(round(0.435 * 25))
            q = np.linspace(0.2, 0.8, 13)
            side = max((0.30, 0.70), key=lambda t: float(sh.at(np.array([0.435]), np.array([t]), 0.0)[0][0] * sd))  # the outer face of the wing
            p = sh.at(np.array([0.435]), np.array([side]), 0.07)[0] * m
            n = unit(sh.n(np.array([0.435]), np.array([side]))[0] * m)
            for k, (d, ln, st_) in enumerate(((V(0.45, -0.05, 0.90), 0.72, 0), (V(0.35, -0.55, 0.75), 0.66, 1), (V(0.60, 0.40, 0.70), 0.60, 1))):
                self.quill(f"wingquill{k}{sd}", (p + n * 0.02 * k) * m, (d + n * 0.25) * m, n * m, ln, 0.19, self.b_wing[sd], "Skrzydla", st_, -n * 0.05 * m)
            self.toggle(f"wingtoggle{sd}", (p + n * 0.05) * m, ax[j] * m, self.b_wing[sd], "Skrzydla", 0.24, 0.045)

    def cuffs(self):
        """Fur round every ankle, tied with a red cord."""
        st = self.st
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                t = np.linspace(0, 1, 13)[:-1]
                top, low = sh.at(0.62, t, 0.03), sh.at(0.20, t, 0.03)
                c = (top.mean(0) + low.mean(0)) / 2
                b = self.rigid(c, skin, 60)
                loop = lambda A: np.concatenate([A, A[:1]])  # noqa: E731
                self.ragged(f"greave{sd}{front}", loop(top), loop(low - top), loop(top - top.mean(0)), 0.50, "cuff", b, "Nagolenniki", n=8, seed=5, close=True, share="cuff")
                g = np.array([sh.at(h, t, o) for h, o in ((0.555, 0.03), (0.565, 0.072), (0.625, 0.072), (0.635, 0.0))])
                st.grid(f"greaver{sd}{front}", g, "hide", "binding", b, "Nagolenniki", closed=True, uv="norm", inside=g.reshape(-1, 3).mean(0), share="cuffring", dens=0.9)

    def browcord(self):
        """A plaited cord round the brow, two feathers and a claw behind each eye."""
        st, b = self.st, self.b_head
        a = np.linspace(-180, 180, 17)[:-1]
        lo, _ = self.bw(5.53 - 0.05 * np.cos(np.radians(a)), a, -0.025)
        st.tube("browcord", list(lo), 0.032, "hide", "plait", b, "Korona", sides=4, closed_path=True)
        out = unit((lo - lo.mean(0)) * [1, 0, 1])
        for sd in (-1, 1):
            for k, (deg, ln, rise) in enumerate(((100, 0.52, 0.22), (124, 0.44, -0.20))):
                i = int(np.argmin(np.abs(a - deg * sd)))
                self.quill(f"browquill{k}{sd}", lo[i] + out[i] * 0.01, V(0.32 * sd, rise, 0.85), out[i], ln, 0.15, b, "Korona", k, V(0.05 * sd, 0.02, 0))

    def details(self):
        self.necklace()
        self.wingties()
        self.cuffs()
        self.browcord()

    def build(self):
        st = super().build()
        swap = {"goldp": "wood", "nail": "bone", "brassp": "bone", "silverp": "bone", "brass": "bone"}
        for p in st.pieces:  # hunters' gear: nothing here is metal
            p.slot = swap.get(p.slot, p.slot)
            if p.name.startswith(("gusset", "armpit", "strapend", "keeper", "chape")):
                p.slot = "fur"  # rough hide: with any sheen its folds catch the sky and flash pale pink in the gallop
            if p.name.startswith("lame0"):
                p.slot = "hide"
        return st


CLOSE = [("futro i wachlarze", 150, 28, (0.2, 3.3, 1.7), 5.2), ("piora przy skrzydle", 60, 14, (1.2, 5.0, 0.1), 2.6), ("skory na zadzie", 178, 36, (0, 3.5, 1.2), 3.0),
         ("siodlo i strzemie", 90, 10, (0.8, 3.2, 0.0), 2.6), ("naszyjnik", 12, 4, (0, 2.6, -2.4), 2.6), ("opaska", 48, 14, (0, 5.4, -2.2), 2.0),
         ("naramiennik", 60, 8, (1.0, 2.9, -1.4), 2.4), ("wachlarz z bliska", 165, 20, (1.7, 3.4, 2.0), 2.6)]


if __name__ == "__main__":
    GB.NOT_WORN = GB.NOT_WORN + ("Poroze", "Naszyjnik")
    GB.LB.CFG.update(icon_at=(-0.05, 3.05, 0.55), icon_size=7.7)  # the antlers and fans reach further back than any other set
    B.run(WildGriffin, styles, "gear_mountskin_griffin_wild", "Dziki Gryf", "art/mounts/gear/gear_mountskin_griffin_wild.glb", "v2", CLOSE)
