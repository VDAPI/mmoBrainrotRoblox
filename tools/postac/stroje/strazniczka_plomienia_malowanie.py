"""The paint of the outfit "Strażniczka Płomienia" (postac.strazniczka_plomienia): the dyed mantle, the wool, the woven bands,
bronze and the keeper's tools. Painter layers work on uczen_akademii_paint.Canvas (su across, sv up from the hem, studs)."""

import math
import random

import bpy  # noqa: F401,I001 (first: bpy as a module brings mathutils)
import numpy as np
from PIL import Image, ImageDraw

import gwiezdna_suknia as S
import gwiezdna_suknia_haft as N
import gwiezdna_suknia_kit as Q
import uczen_akademii as U
import wedrowiec as W
from gwiezdna_suknia_kit import mix, noise
from uczen_akademii import G, K, P

VARIANT = "v4"
override = None  # the dye mask: the mantle painted in a plain grey

# --- palette: a fire's colours on the cloth, cream wool, bronze --------------------------------------------------
#        V (0 the hem .. 1 the nape), colour
FIRE = [(0.00, "#D09243"), (0.10, "#C8803A"), (0.22, "#B9652E"), (0.36, "#9E472A"), (0.54, "#802F28"), (0.75, "#662127"), (1.00, "#4C1720")]
CARMINE, RUST, AMBER, EMBER = "#64191F", "#A2442F", "#D98A32", "#F0B45A"
CREAM, CREAM_D = "#DAC6A0", "#8C7A62"
BRONZE, BRONZE_L, BRONZE_D, BRONZE_H = "#96683F", "#C08F5A", "#4E3322", "#E6BC7E"
IRON = "#6A625C"
HOSE, BOOT, BOOT_TOP, GLOVE = "#5E4636", "#4A2E20", "#6E452C", "#5A3826"
SOOT = "#3A2A22"
MATERIALS = {"plisowana welna plaszcza (barwiona)": "gradient #54161F > #A2442F > #E39A35", "kremowa welna sukni": CREAM, "tkany pas i lamowki": CARMINE, "braz kuty": BRONZE,
             "stal szczypiec i krzesiwa": IRON, "skora": BOOT, "wosk swiec": "#E2CFA0"}

for _s, _q in (("bronze", (0.50, 0.55, 0.0, 0.0)), ("iron", (0.50, 0.70, 0.0, 0.0)), ("silk", (0.60, 0.0, 0.0, 0.0)), ("linen", (0.93, 0.0, 0.0, 0.0)), ("leather", (0.58, 0.0, 0.0, 0.0)),
               ("metal", (0.50, 0.72, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _q


def pal():
    return {"main": CARMINE, "main_d": "#3A1014", "main_l": RUST, "thread": CREAM, "acc": RUST, "acc_d": CARMINE, "acc_l": AMBER}


U.pal = W.pal = S.pal = pal


def _flip(build):
    def f(p, size, slot_index):
        v, fc, uv, sl = build(p, size, slot_index)
        if getattr(p, "flip", False):  # a facing: seen from the inside
            fc, uv = [tuple(reversed(q)) for q in fc], [list(reversed(q)) for q in uv]
        return v, fc, uv, sl
    return f


G.build_piece = _flip(G.build_piece)


# ---------------------------------------------------------------------------------------------------------------


def frac(cv):
    return np.clip(cv.su / np.maximum(cv.half, 0.02), -1, 1)


def streaks(cv, across, down, seed):
    """Noise drawn out down the cloth: -1..1, cells across x down studs."""
    r = np.random.default_rng(seed)
    g = r.random((max(2, int(cv.H / down) + 2), max(2, int(cv.W / across) + 2))).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8), "L").resize((cv.w, cv.h), Image.BICUBIC)
    return np.asarray(im, np.float32) / 127.5 - 1


def ramp(stops, v):
    xs = [q[0] for q in stops]
    c = np.array([P.hexf(q[1]) for q in stops])
    return np.stack([np.interp(v, xs, c[:, k]) for k in range(3)], -1).astype(np.float32)


def tongue_field(cv, n, seed, lean=0.05):
    """0..1 over the width: pointed tongues, uneven in place, breadth and height; they sway as they climb."""
    r = random.Random(seed)
    f = frac(cv)
    out = np.zeros_like(f)
    for i in range(n):
        c, w, h = -1 + 2 * (i + r.uniform(0.2, 0.8)) / n, r.uniform(0.85, 1.45) / n, r.uniform(0.35, 1.0)
        ph, am = r.uniform(0, 6.28), r.uniform(0.5, 1.0) * lean
        x = np.abs(f - c - am * np.sin(cv.V * 11 + ph) - am * cv.V)
        out = np.maximum(out, h * np.clip(1 - x / w, 0, 1) ** 1.35)
    return out


def lay_fire(seed=5):
    """The dyed cloth: from the ember of the hem to the dark of the nape; every tone climbs into the next in long tongues."""
    def f(cv):
        lum = cv.img.mean(axis=2, keepdims=True) / max(1e-3, float(cv.img.mean()))
        if override:
            cv.img = P.hexf(override)[None, None, :] * lum
            return
        v = cv.V + 0.035 * streaks(cv, 0.10, 0.9, seed) + 0.045 * streaks(cv, 0.34, 1.6, seed + 1)
        smooth = ramp(FIRE, np.clip(v - 0.05, 0, 1))
        img = smooth
        #      from this height the lower tone climbs: (height, how far, tongues, colour below, colour above)
        for k, (at, reach, n) in enumerate(((0.12, 0.17, 12), (0.27, 0.22, 10), (0.46, 0.24, 8))):
            edge = at + reach * tongue_field(cv, n, seed + 7 * k) + 0.012 * streaks(cv, 0.05, 0.4, seed + 30 + k)
            m = np.clip((edge - cv.V) / 0.014, 0, 1) * np.clip((cv.V - at + 0.12) / 0.12, 0, 1)
            low = ramp(FIRE, np.clip(np.full_like(cv.V, at - 0.10) + 0.35 * (cv.V - at), 0, 1))
            img = img * (1 - 0.92 * m[..., None]) + low * 0.92 * m[..., None]
            rim = np.exp(-((edge - cv.V) / 0.010) ** 2) * np.clip((cv.V - at) / 0.05, 0, 1)  # the dye dried darker at its edge
            img = img * (1 - 0.34 * rim[..., None])
        cv.img = (img * lum).astype(np.float32)
    return f


def flame_line(x, y, w, h, lean, n=16):
    """The outline of a flame tongue from its left foot over the tip to its right foot: (su, sv) points."""
    pts = []
    for s in (-1, 1):
        half = []
        for i in range(n + 1):
            t = i / n
            q = (1 - t) ** 0.75 * (0.62 + 0.75 * math.sin(math.pi * min(1.0, t * 1.25)) ** 1.0 * (1 - t))
            c = lean * h * (t * t - 0.45 * t) + 0.07 * h * math.sin(t * 5.5)
            half.append((x + s * w * q + c, y + h * t))
        pts += half if s < 0 else half[::-1]
    return pts


def lay_flame_work(items, col=BRONZE_L, dark=CARMINE, inner=EMBER, w=0.016, relief=0.8, xk=None):
    """Couched flames: a cord round every tongue, a second small tongue inside; items: (fraction of the half width, sv, w, h, lean)."""
    def f(cv):
        kx = 1.0

        def draw(d, sh):
            for e, y, bw, h, ln in items:
                hw = cv.half_at(min(max(y, 0.0), cv.H))
                kx_ = xk(cv, y) if xk else kx
                o = 0.010 * sh
                for k, (sc, c, wd) in enumerate(((1.0, col, w), (0.52, inner, w * 0.75))):
                    pts = [cv.px(e * hw + px * kx_ + o, py - o) for px, py in flame_line(0.0, y + 0.015 * k, bw * sc, h * sc, ln)]
                    d.line(pts, fill=P.rgb8(P.hexf(dark if sh else c)) + ((170,) if sh else (255,)), width=max(2, int(wd * (1.5 if sh else 1.0) * cv.ppu)), joint="curve")
        cv.overlay(lambda d: draw(d, 1), relief=0.0)
        cv.overlay(lambda d: draw(d, 0), relief=relief)
    return f


def lay_flame_fill(items, stops, amount=0.9, xk=None):
    """Flames woven into the cloth as solid shapes: dark at the foot, dying into the ground at the tip."""
    def f(cv):
        lay = Image.new("L", (cv.w, cv.h), 0)
        d = ImageDraw.Draw(lay)
        tip = max(y + h for _, y, _, h, _ in items)
        for e, y, bw, h, ln in items:
            kx = xk(cv, y) if xk else 1.0
            d.polygon([cv.px(e * cv.half_at(min(max(y, 0.0), cv.H)) + px * kx, py) for px, py in flame_line(0.0, y, bw, h, ln)], fill=255)
        m = np.asarray(lay, np.float32) / 255 * amount
        c = ramp(stops, np.clip(cv.sv / tip, 0, 1)) * (cv.img.mean(axis=2) / np.maximum(K.blur(cv.img.mean(axis=2), 6), 0.05))[..., None]
        cv.img = (cv.img * (1 - m[..., None]) + c * m[..., None]).astype(np.float32)
        cv.hgt = np.maximum(cv.hgt, m * 0.3)
    return f


def wide_at(name):
    """How much wider than on the cloth a widened piece (N.widen) is painted at the height sv."""
    def f(cv, sv):
        p = N.SEWN[name]
        return float(np.interp(sv / cv.H, p.row_v, p.wide))
    return f


def lay_sparks(n, seed, top=0.6, cols=(EMBER, "#E8913A", BRONZE_L), name=None, size=(0.018, 0.040)):
    """Sparks over the flames: slim stitched lozenges, fewer the higher."""
    def f(cv):
        r = random.Random(seed)

        def draw(d):
            for _ in range(n):
                v = 0.07 + top * r.random() ** 1.8
                sv = v * cv.H
                hw = cv.half_at(sv)
                x, y = cv.px(r.uniform(-0.94, 0.94) * hw, sv)
                q = r.uniform(*size) * (1 - 0.5 * v) * cv.ppu
                kx = wide_at(name)(cv, sv) if name else 1.0
                ln = r.uniform(-0.5, 0.5)
                d.polygon([(x + ln * q, y - q * 1.9), (x + q * 0.62 * kx, y), (x - ln * q * 0.4, y + q * 1.2), (x - q * 0.62 * kx, y)], fill=P.rgb8(P.hexf(r.choice(cols))))
        cv.overlay(draw, relief=0.5)
    return f


def lay_woven(at, width, ground=CARMINE, thread=AMBER, line=BRONZE_L, step=0.125, seed=3, xk=None, edge=False):
    """A tablet-woven band: a ground, two corded edges, a running row of small flames that change size and lean, little lozenges
    between them. at: its lower edge over the hem (or, edge = True, in from the open edges)."""
    def f(cv):
        d = np.clip(cv.edge, 0, None) if edge else cv.sv
        run = cv.sv if edge else cv.su
        m = ((d >= at) & (d < at + width)).astype(np.float32)
        if edge:
            m *= cv.sv > 0
        th = 0.90 + 0.12 * np.sin(run * 2 * math.pi / 0.016) + 0.05 * np.sin(d * 2 * math.pi / 0.020)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(ground)[None, None, :] * (th * (0.90 + 0.12 * noise(cv, 0.2, seed)))[..., None] * m[..., None]
        kx = 1.0
        if xk and not edge:
            kx = xk(cv, at + width / 2)
        x = run / (step * kx)
        i = np.floor(x)
        a, b = x - i - 0.5, np.clip((d - at) / width, 0, 1)
        big = 0.70 + 0.30 * np.sin(i * 2.4 + seed) ** 2
        lean = 0.16 * np.sin(i * 1.7)
        t = np.clip((b - 0.16) / (0.66 * big), 0, 1)
        half = 0.34 * (1 - t) ** 0.8 * (0.75 + 0.9 * t * (1 - t) * 2) * big
        fl = (np.abs(a - lean * t * t) < half) & (b > 0.16) & (t < 1)
        core = (np.abs(a - lean * t * t) < half * 0.40) & (b > 0.22) & (t < 0.55)
        a2 = x - np.round(x)
        loz = (np.abs(a2) * 2.6 + np.abs(b - 0.70) * 4.2) < 0.42
        for q, c in ((fl | loz, thread), (core, ground)):
            q = q * m
            cv.img = cv.img * (1 - q[..., None]) + (P.hexf(c) * 1.0)[None, None, :] * th[..., None] * q[..., None]
        cv.hgt = np.where(m > 0, 0.35 + 0.35 * fl, cv.hgt)
        for e in (at, at + width):
            q = np.exp(-((d - e) / 0.011) ** 2)
            tw = 0.72 + 0.45 * (np.sin((run / kx + d) * 2 * math.pi / 0.032) > 0)
            cv.img = cv.img * (1 - q[..., None]) + P.hexf(line)[None, None, :] * tw[..., None] * q[..., None]
            cv.hgt = np.maximum(cv.hgt, q * 0.8)
        cv.mul(1 - 0.28 * np.exp(-((d - at - width - 0.030) / 0.016) ** 2))
    return f


def lay_singe(height=0.16, amount=0.55, seed=4):
    """Hot ash has browned the hem."""
    def f(cv):
        n, n2 = noise(cv, 0.16, seed), noise(cv, 0.05, seed + 1)
        m = np.clip(1 - cv.sv / (height * (1 + 0.9 * n)), 0, 1) ** 1.2 * amount
        mix(cv, np.clip(m + 0.10 * n2 * (m > 0.02), 0, 1), SOOT)
    return f


def lay_hammered(cell=0.050, amount=0.20, seed=6, relief=0.5):
    """Bronze under the hammer: shallow round dents, dark brown in the hollows, a few verdigris specks. relief: v3 halved it,
    the plates read as crumpled foil."""
    def f(cv):
        n, n2, n3 = noise(cv, cell, seed), noise(cv, cell * 0.45, seed + 1), noise(cv, 0.16, seed + 2)
        cv.mul(1 + amount * (0.8 * n + 0.35 * n2))
        mix(cv, np.clip(-0.15 - 0.9 * n3 - 0.4 * n, 0, 1) * 0.45, BRONZE_D)
        mix(cv, np.clip(n2 * n3 * 3 - 0.75, 0, 1) * 0.40, "#5F7A62")
        cv.hgt = cv.hgt + relief * (0.30 * n + 0.12 * n2)
    return f


def lay_rays(cv):
    """The gorget: every ray a clean plate: one ridge down its middle, its two flanks a tone apart (the light falls from the
    left), a groove between it and the next, a rubbed bright edge; two rings of beading at the neck."""
    x = (cv.U * 12 + 0.5) % 1.0
    tooth = 1 - np.abs(x - 0.5) * 2  # 1 on a ray's middle
    v_ = 1 - cv.V  # the grid begins at the neck
    low = np.clip((0.80 - v_) / 0.06, 0, 1)
    cv.mul(1 + low * np.where(x < 0.5, 0.07, -0.13) * np.clip((1 - tooth) / 0.10, 0, 1))
    g = np.exp(-(tooth / 0.10) ** 2) * low
    cv.mul(1 - 0.50 * g)
    ridge = np.exp(-((1 - tooth) / 0.055) ** 2) * low
    mix(cv, ridge * 0.62, BRONZE_H, False)
    cv.hgt = cv.hgt + 0.32 * ridge - 0.22 * g
    cv.mul(1 + 0.16 * (0.5 - v_) * low)
    mix(cv, np.exp(-(v_ * cv.H / 0.020) ** 2) * 0.75, BRONZE_H, False)  # the rubbed edge
    cv.mul(1 - 0.30 * np.exp(-((v_ * cv.H - 0.050) / 0.012) ** 2))
    for v in (0.83, 0.93):
        d = np.abs(v_ - v) * cv.H
        b = np.clip((0.024 - np.hypot(d, (((cv.su / 0.052) % 1) - 0.5) * 0.052)) / 0.010, 0, 1)
        cv.mul(1 - 0.42 * (d < 0.030) * (1 - b) + 0.30 * b)
        cv.hgt = np.maximum(cv.hgt, 0.5 * b)


def lay_flame_metal(marks=True):
    """A forged tongue: brown at its root, dark only where the bowl's rim cuts it, bright at the tip; a ridge rubbed bright down each face with its
    flanks a tone apart, thin light edges, a few broad flats of the hammer (marks: on the shoulders' great flames)."""
    def f(cv):
        v = np.clip(cv.V, 0, 1)
        n = noise(cv, 0.05, 4)
        root = [(0.0, "#3E251B"), (0.09, "#4E2F20"), (0.14, "#85532E"), (0.36, "#AB6C39")] if marks else [(0.0, "#6E4526"), (0.3, "#9A6636")]
        cv.img = ramp(root + [(0.56, "#CB8946"), (0.78, "#F0B76E"), (1.0, "#FFE4B0")], v + 0.02 * n)
        x = (cv.U * 2) % 1.0  # 0 and 1 its edges, 0.5 the ridge
        r = np.abs(x - 0.5) * 2
        soft = np.clip((x - 0.5) / 0.10, -1, 1)
        cv.mul(0.97 - 0.12 * soft)
        if marks:  # broad flats, uneven, one beside the other down each flank
            g = random.Random(8)
            for side in (0.27, 0.73):
                y = 0.10
                while y < 0.80:
                    h = g.uniform(0.050, 0.080)
                    q = ((v - y) / h) ** 2 + ((x - side - g.uniform(-0.04, 0.04)) / 0.17) ** 2
                    m = np.exp(-1.6 * q)
                    cv.mul(1 + 0.20 * m * np.clip((v - y) / h, -1, 1))
                    cv.hgt = cv.hgt - 0.06 * m
                    y += h * g.uniform(1.7, 2.3)
        else:
            cv.mul(1 + 0.05 * n)
        mix(cv, np.exp(-(r / 0.09) ** 2) * (0.22 + 0.55 * v), "#F6D59A", False)
        mix(cv, np.exp(-((1 - r) / 0.07) ** 2) * (0.10 + 0.35 * v), "#E8BC7C", False)
        cv.hgt = cv.hgt + 0.22 * np.exp(-(r / 0.10) ** 2)
    return f


def lay_soft(k, below=1.1):
    """The relief under the height `below` weakened k times: the foot of a bowl read as crumpled foil."""
    def f(cv):
        m = np.clip((below - cv.V) / 0.03, 0, 1)
        cv.hgt = cv.hgt * (1 - (1 - k) * m)
    return f


def lay_bowl(cv):
    """The bowl: a beaten belly, a row of small graved flames, coal ash inside."""
    mix(cv, (cv.V > 0.80) * 0.88, "#2A201C")
    x = cv.U * 11
    a, b = (x % 1) - 0.5, np.clip((cv.V - 0.36) / 0.24, 0, 1)
    fl = (np.abs(a - 0.1 * b) < 0.30 * (1 - b)) & (cv.V > 0.36) & (cv.V < 0.60)
    cv.mul(1 - 0.46 * fl)
    for v in (0.33, 0.63):
        cv.mul(1 - 0.45 * np.exp(-((cv.V - v) / 0.012) ** 2))
    cv.mul(1 + 0.30 * np.exp(-((cv.V - 0.72) / 0.05) ** 2))
    cv.hgt = cv.hgt - 0.5 * fl


def lay_censer(cv):
    """The censer: two rows of pierced flames with the glow of coals behind them (paint only), rings between."""
    for v0, v1, n, o in ((0.30, 0.47, 9, 0.0), (0.60, 0.74, 9, 0.5)):
        b = np.clip((cv.V - v0) / (v1 - v0), 0, 1)
        a = ((cv.U * n + o) % 1) - 0.5
        fl = (np.abs(a) < 0.30 * (1 - b) ** 0.8) & (cv.V > v0) & (cv.V < v1)
        glow = (np.abs(a) < 0.16 * (1 - b) ** 0.8) & (cv.V > v0 + 0.02) & (cv.V < v1 - 0.05)
        mix(cv, fl * 0.95, "#2A1712", False)
        mix(cv, glow * 0.85, "#D06A24", False)
    for v in (0.25, 0.52, 0.56, 0.80):
        cv.mul(1 - 0.5 * np.exp(-((cv.V - v) / 0.012) ** 2) + 0.2 * np.exp(-((cv.V - v - 0.025) / 0.012) ** 2))


def lay_knife_pleats(n, soft=0.5, amount=0.20, draw=0.0):
    """Fine pressed lines between the modelled pleats. draw: in front they run together towards the waist (a closed ring whose
    middle is the front; behind, under the mantle, they spread by as much)."""
    def f(cv):
        x = frac(cv)
        x = x + draw * (1 - np.clip((cv.V - 0.18) / 0.60, 0, 1)) * np.sin(math.pi * x) / math.pi
        a = ((x + 1) / 2 * n) % 1.0
        cv.mul(1 + amount * (0.45 * np.clip(1 - np.abs(a - 0.30) / 0.30, 0, 1) - np.exp(-((a - 0.86) / 0.07) ** 2)))
        cv.hgt = cv.hgt + soft * (np.clip(1 - np.abs(a - 0.4) / 0.4, 0, 1) - 0.8 * np.exp(-((a - 0.86) / 0.08) ** 2))
    return f


def lay_front_strip(top=0.120, low=0.078):
    """The embroidered strip from the collar to the buckle: carmine, corded with gold, a stem of flames climbing it; it narrows
    towards the waist."""
    def f(cv):
        w = low + (top - low) * np.clip((cv.V - 0.18) / 0.62, 0, 1)
        d = np.abs(cv.su)
        cv.mul(1 - 0.30 * np.exp(-((d - w - 0.020) / 0.016) ** 2))
        m = (d < w).astype(np.float32)
        th = 0.92 + 0.10 * np.sin(cv.sv * 2 * math.pi / 0.016)
        cv.img = cv.img * (1 - m[..., None]) + P.hexf(CARMINE)[None, None, :] * th[..., None] * m[..., None]
        cv.hgt = np.where(m > 0, 0.30, cv.hgt)
        n, h = 9, cv.H / 9
        for col, sc in ((AMBER, 1.0), (CARMINE, 0.50)):
            y = cv.sv / h
            t = (y % 1.0) - 0.10
            side = np.where(np.floor(y) % 2 > 0, 1.0, -1.0)
            tt = np.clip(t / (0.80 * (0.6 + 0.4 * sc)), 0, 1)
            half = w * 0.52 * sc * (1 - tt) ** 0.75 * (0.62 + 1.5 * tt * (1 - tt))
            q = ((np.abs(cv.su - side * w * (0.30 * tt * tt - 0.10)) < half) & (t > 0.0) & (tt < 1)).astype(np.float32) * m
            cv.img = cv.img * (1 - q[..., None]) + P.hexf(col)[None, None, :] * th[..., None] * q[..., None]
            cv.hgt = cv.hgt + 0.25 * q * (1 if sc == 1.0 else -1)
        q = np.exp(-((d - w) / 0.012) ** 2)
        tw = 0.74 + 0.42 * (np.sin((cv.sv + cv.su) * 2 * math.pi / 0.034) > 0)
        cv.img = cv.img * (1 - q[..., None]) + P.hexf(BRONZE_H)[None, None, :] * tw[..., None] * q[..., None]
        cv.hgt = np.maximum(cv.hgt, 0.7 * q)
    return f


def lay_belt(cv):
    """The broad belt: three woven bands of a different ground and figure, whipped edges."""
    H = cv.H
    lay_woven(0.045 * H / 0.45, 0.075, "#7E2A22", EMBER, BRONZE_L, 0.075, 2)(cv)
    lay_woven(0.150, H - 0.300, CARMINE, AMBER, BRONZE_L, 0.150, 5)(cv)
    lay_woven(H - 0.125, 0.075, "#7E2A22", EMBER, BRONZE_L, 0.075, 8)(cv)
    cv.mul(1 + 0.10 * noise(cv, 0.15, 3))


def hem_flames(seed, n, y, w=(0.075, 0.13), h=(0.28, 0.72), span=0.95):
    """Flames side by side along a hem, small between great, none like the next."""
    r = random.Random(seed)
    out = []
    for i in range(n):
        big = r.random() < 0.42
        out.append((-span + 2 * span * (i + 0.5 + r.uniform(-0.18, 0.18)) / n, y + r.uniform(-0.01, 0.03), r.uniform(w[0], lerp(w, 0.6)) if not big else r.uniform(lerp(w, 0.6), w[1]),
                    r.uniform(h[0], lerp(h, 0.45)) if not big else r.uniform(lerp(h, 0.6), h[1]), r.uniform(-0.30, 0.30)))
    return out


def lerp(q, t):
    return q[0] + (q[1] - q[0]) * t


PANEL_FLAMES = hem_flames(37, 7, 0.205, (0.040, 0.062), (0.12, 0.28), 0.86)  # small: a tall one smeared over the stride's folds
MANTLE_FLAMES = hem_flames(7, 13, 0.16, (0.085, 0.165), (0.30, 1.00))


def styles():
    cap = U.lay_highlight_cap(0.88)
    st = {}
    wool = dict(weave=0.05, weave_period=0.026, diag=True, slub=0.03, mottle=0.06, relief=0.5, edge_light=0.06)
    #  the mantle
    st["mantle"] = dict(wool, col=override or "#8E2F20", fold_amount=0.34, ridge=0.75, density=1.15, layers=[
        N.lay_true_edge("mantle"), S.lay_nap(0.09, 11), U.lay_linen_folds(0.30, 0.05), lay_fire(5), U.lay_sewn_seams((-0.44, 0.0, 0.44), 0.70, 1.10), U.lay_creases(10, 0.35, 41, 0.12),
        lay_sparks(46, 19, 0.45, name="mantle", size=(0.014, 0.030)),
        lay_flame_fill(MANTLE_FLAMES, [(0.0, "#5C1A1E"), (0.45, "#7E2A22"), (1.0, "#A2482A")], 0.92, wide_at("mantle")),
        lay_flame_work(MANTLE_FLAMES, BRONZE_L, "#3A0E12", EMBER, 0.017, xk=wide_at("mantle")),
        lay_singe(0.10, 0.45, 9), lay_woven(0.035, 0.125, CARMINE, AMBER, BRONZE_L, 0.150, 5, wide_at("mantle")), lay_woven(0.028, 0.080, CARMINE, AMBER, BRONZE_L, 0.110, 6, edge=True),
        N.lay_threadbare(71, 0.05, 0.5, "#C89058"), cap])
    st["mantle_in"] = dict(col="#8A3A1E", weave=0.0, mottle=0.10, relief=0.3, fold_amount=0.36, ridge=0.6, edge_light=0.05, layers=[
        lambda cv: cv.mul(1.25 - 0.55 * cv.V), U.lay_linen_folds(0.30, 0.10), W.lay_road_dust(0.3, 0.15, 51, SOOT), cap])
    #  the gown
    crm = dict(wool, col=CREAM, weave=0.025, diag=False, mottle=0.03, slub=0.02)
    st["bodice"] = dict(crm, density=0.75, layers=[S.lay_nap(0.03, 3), U.lay_linen_folds(0.22, 0.08), lay_knife_pleats(34, 0.5, 0.22, 0.85), U.lay_sewn_seams((-0.5, 0.5), 0.70, 1.1), lay_front_strip(), cap])
    st["collar"] = dict(crm, density=1.0, layers=[S.lay_nap(0.03, 25), lay_woven(0.115, 0.070, CARMINE, AMBER, BRONZE_L, 0.080, 4), cap])
    for k, sd in enumerate(("Left", "Right")):
        nm = "skirt_" + sd
        st[nm] = dict(crm, fold_amount=0.30, ridge=0.35, density=0.98, layers=[
            N.lay_true_edge(nm), S.lay_nap(0.03, 17 + k), U.lay_linen_folds(0.30, 0.07), U.lay_creases(8, 0.4, 43 + k, 0.12), lay_singe(0.34, 0.62, 21 + k),
            lay_flame_work(hem_flames(31 + k, 7, 0.345, (0.055, 0.09), (0.16, 0.42)), RUST, CREAM_D, AMBER, 0.017, 0.7, wide_at(nm)),
            lay_woven(0.075, 0.170, CARMINE, AMBER, BRONZE_L, 0.180, 9 + k, wide_at(nm)), lay_woven(0.0, 0.050, RUST, EMBER, BRONZE_L, 0.070, 10, edge=True), N.lay_threadbare(73 + k, 0.06, 0.5, "#B7A283"), cap])
    st["skirt_in"] = dict(crm, col="#A8977C", layers=[W.lay_road_dust(0.5, 0.35, 49, SOOT), cap])
    st["panel"] = dict(crm, fold_amount=0.32, ridge=0.4, density=1.15, layers=[
        U.lay_linen_folds(0.18, 0.08), U.lay_creases(6, 0.3, 53, 0.10), lay_singe(0.20, 0.45, 27),
        lay_flame_work(PANEL_FLAMES, RUST, CREAM_D, AMBER, 0.015, 0.7),
        lay_sparks(9, 23, 0.40, (RUST, AMBER), size=(0.014, 0.022)), lay_woven(0.030, 0.135, CARMINE, AMBER, BRONZE_L, 0.150, 12), cap])
    st["panel_in"] = dict(crm, col="#A8977C", layers=[])
    st["bell"] = dict(crm, fold_amount=0.32, ridge=0.35, density=0.95, layers=[
        S.lay_nap(0.03, 21), U.lay_linen_folds(0.12, 0.06), lay_singe(0.16, 0.30, 33), lay_flame_work(hem_flames(41, 9, 0.215, (0.045, 0.07), (0.12, 0.28)), RUST, CREAM_D, AMBER, 0.016, 0.7),
        lay_woven(0.030, 0.140, CARMINE, AMBER, BRONZE_L, 0.140, 14), cap])
    st["facing"] = dict(col="#B0502A", weave=0.0, mottle=0.10, relief=0.3, fold_amount=0.4, density=0.5, layers=[])
    st["undersleeve"] = dict(wool, col="#7E2F22", density=0.8, layers=[
        U.lay_linen_folds(0.11, 0.08), S.lay_cross_folds((0.20, 0.34, 0.47)), lay_woven(0.020, 0.100, CARMINE, EMBER, BRONZE_L, 0.095, 15), cap])
    hose = dict(col=HOSE, weave=0.06, weave_period=0.028, diag=True, mottle=0.09, relief=0.4)
    st["trousers"] = dict(hose, density=0.45, layers=[U.lay_linen_folds(0.16, 0.10), U.lay_creases(8, 0.5, 21, 0.18), cap])
    st["trousers_seat"] = dict(hose, density=0.30, layers=[U.lay_linen_folds(0.16, 0.08)])
    #  the belt
    st["belt"] = dict(wool, col="#7E2A22", density=1.25, layers=[lay_belt, cap])
    st["belt_end"] = dict(wool, col=CARMINE, density=1.5, layers=[lay_flame_work([(0.0, 0.05 + 0.170 * i, 0.044, 0.140, 0.2 if i % 2 else -0.2) for i in range(6)], AMBER, "#3A0E12", EMBER, 0.013, 0.7),
                                                                 lay_woven(0.0, 0.026, RUST, EMBER, BRONZE_L, 0.04, 3, edge=True), cap])
    st["fringe"] = dict(col=AMBER, weave=0.0, mottle=0.10, density=1.2, layers=[lambda cv: cv.mul(0.72 + 0.35 * np.sin(cv.V * 40 + cv.U * 6) * 0.5 + 0.35 * (cv.V > 0.2))])
    #  bronze
    br = dict(kind="brass", col=BRONZE, patina=0.10)
    st["gorget"] = dict(col="#96653B", weave=0.0, mottle=0.03, relief=0.2, edge_light=0.0, density=1.35, layers=[lay_hammered(0.070, 0.06), lay_rays])
    st["flame"] = dict(br, col="#B97F4C", density=1.6, layers=[lay_flame_metal()])
    st["flame_small"] = dict(br, col="#B97F4C", density=1.6, layers=[lay_flame_metal(False)])
    st["bowl"] = dict(br, density=1.35, layers=[lay_hammered(0.050, 0.18, 8), lay_bowl, lay_soft(0.5, 0.34)])
    st["plate"] = dict(br, density=1.5, layers=[lay_hammered(0.040, 0.20, 9)])
    st["diadem"] = dict(br, col="#A87848", density=1.8, layers=[lay_hammered(0.030, 0.14, 12), lambda cv: cv.mul(1 - 0.42 * np.exp(-((np.abs(cv.V - 0.5) - 0.30) / 0.05) ** 2)), lay_soft(0.5)])
    st["bracelet"] = dict(br, density=1.3, layers=[lay_hammered(0.035, 0.18, 13), lambda cv: cv.mul(1 - 0.45 * np.exp(-((np.abs(cv.V - 0.5) - 0.24) / 0.04) ** 2))])
    st["censer"] = dict(br, col="#A27145", density=1.6, layers=[lay_hammered(0.035, 0.14, 14), lay_censer])
    st["chainlinks"] = dict(br, col=BRONZE_L, layers=[U.engrave_links()])
    st["rivet"] = dict(br, col=BRONZE_L, density=1.3, layers=[lambda cv: cv.mul(1 - 0.4 * np.exp(-((cv.V - 0.5) / 0.06) ** 2))])
    st["garnet"] = dict(col="#7E1E22", weave=0.0, mottle=0.1, density=1.8, layers=[lambda cv: mix(cv, np.exp(-(((cv.U - 0.3) / 0.12) ** 2 + ((cv.V - 0.7) / 0.2) ** 2)) * 0.7, "#E8A080", False)])
    #  tools
    st["steel"] = dict(kind="brass", col=IRON, patina=0.0, density=1.3, layers=[lambda cv: mix(cv, np.clip(noise(cv, 0.04, 6), 0, 1) * 0.55, "#7A4A30"), lambda cv: cv.mul(1 + 0.25 * np.exp(-((cv.U - 0.25) / 0.1) ** 2))])
    st["coal"] = dict(col="#33231F", weave=0.0, mottle=0.25, density=1.8, layers=[lambda cv: mix(cv, np.clip(noise(cv, 0.035, 5) * 2.2 - 0.3, 0, 1) * 0.95, "#D8662A", False)])
    lt = dict(kind="leather")
    st["strap"] = dict(lt, col="#5A3826", density=1.0, layers=[])
    st["case"] = dict(lt, col="#6E4128", density=1.4, layers=[U.lay_scuffs(0.22, 65, "#A07850"), lambda cv: cv.mul(1 - 0.45 * np.exp(-((np.abs(cv.V - 0.30)) / 0.02) ** 2) - 0.45 * np.exp(-((np.abs(cv.V - 0.68)) / 0.02) ** 2)),
                                                          lambda cv: mix(cv, ((cv.V > 0.70) & (cv.V < 0.88)) * 0.8, BRONZE)])
    st["candle"] = dict(col="#E2CFA0", weave=0.0, mottle=0.06, density=1.4, layers=[lambda cv: cv.mul(0.80 + 0.25 * cv.V), lambda cv: mix(cv, (cv.V > 0.90) * 1.0, "#2A2018", False),
                                                                                 lambda cv: cv.mul(1 + 0.12 * np.sin(cv.U * 2 * math.pi * 3 + 3 * np.sin(cv.V * 9)))])
    st["bead"] = dict(col="#8A5A34", weave=0.0, mottle=0.15, density=1.6, layers=[lambda cv: cv.mul(0.75 + 0.45 * np.sin(cv.V * math.pi)), lambda cv: cv.mul(1 + 0.12 * np.sin(cv.U * 40))])
    st["bead_big"] = dict(col="#A03A28", weave=0.0, mottle=0.12, density=1.6, layers=[lambda cv: cv.mul(0.75 + 0.45 * np.sin(cv.V * math.pi))])
    st["boot"] = dict(lt, col=BOOT, density=0.8, layers=[U.lay_scuffs(0.24, 65, "#8A6448"), W.lay_road_dust(0.40, 0.42, 81, "#6E6058")])
    st["boot_shaft"] = dict(lt, col=BOOT, density=0.7, layers=[U.lay_scuffs(0.22, 67, "#8A6448"), U.lay_creases(9, 0.6, 68, 0.2)])
    st["boot_cuff"] = dict(lt, col=BOOT_TOP, density=0.8, layers=[U.lay_scuffs(0.20, 70, "#A07850"), Q.lay_stitches("#C9A06A", 0.030)])
    st["glove"] = dict(lt, col=GLOVE, density=0.9, layers=[
        U.lay_scuffs(0.16, 45, "#8E6444"), U.lay_creases(10, 0.6, 46, 0.18), lambda cv: mix(cv, np.clip(1 - cv.V / 0.30, 0, 1) * 0.6, "#2A1E18"), Q.lay_edge(BRONZE, 0.020, 0.8, bottom=False, top=True), Q.lay_stitches("#C9A06A", 0.05, bottom=False)])
    for v in st.values():
        v.setdefault("layers", [])
    return st
