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
    lay = [lay_beaten(col, seed), L.lay_dents(dents, seed, (0.05, 0.11), 0.22)] + list(layers)
    if rivets:
        lay.append(ZL.lay_rivets(**dict(dict(offset=0.05, spacing=0.13, size=(0.012, 0.020), col=BRASS_E, seed=seed,
                                             skip=0.05, jitter=0.3), **rivets)))
    lay.append(ZL.lay_plate_wear(seed + 30, wear, 0.32, 0))
    lay.append(lay_worn_rim(seed))
    return dict(kind="brass", col=col, patina=patina, density=dens, layers=lay)


def lay_beaten(col=BRASS, seed=1, size=0.085):
    """Takes the brushed streaks of the outfits' brass out (on plates this wide they read as wood grain) and beats the sheet
    instead: shallow hammer marks lit from above, wide clouds of tarnish that go nearly black in the hollows."""
    def f(cv):
        r = np.random.default_rng(seed + 500)
        n = P.value_noise(cv.h, cv.w, max(6, cv.ppu * 0.26), r)
        q = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), r)
        gx, gy = np.floor(cv.su / size), np.floor(cv.sv / size)
        best, bx, by, bt = np.full(cv.img.shape[:2], 9.0), 0.0, 0.0, 0.0
        for i in (-1, 0, 1):  # the nearest hammer mark
            for j in (-1, 0, 1):
                a, b = gx + i, gy + j
                h = lambda k: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + k * 74.7 + seed) * 43758.5))[0]  # noqa: B023,E731
                x, y = cv.su / size - (a + 0.5 + 0.7 * (h(1) - 0.5)), cv.sv / size - (b + 0.5 + 0.7 * (h(2) - 0.5))
                d = np.hypot(x, y)
                on = d < best
                best, bx, by, bt = np.where(on, d, best), np.where(on, x, bx), np.where(on, y, by), np.where(on, h(3), bt)
        c = np.broadcast_to(P.hexf(col), cv.img.shape) * (1.0 + 0.10 * (bt - 0.5) - 0.26 * by * np.clip(best * 1.6, 0, 1) - 0.05 * bx)[..., None]
        cv.img = c.astype(np.float32)
        dark = np.clip(0.48 * smooth(0.05, 0.75, n + 0.35 * q) + 0.18 * smooth(0.55, 0.85, best), 0, 1)
        cv.img = L.mix(cv.img, "#4A3214", dark * float(np.clip(min(cv.W, cv.H) / 0.5, 0.45, 1.0)))
        cv.hgt = 0.55 * np.clip(best, 0, 0.8) ** 2
    return f


def lay_worn_rim(seed=1, glow="#F3DDA2", soot="#22160A"):
    """The edge of a plate: rubbed to pale metal on the lip, black grime caught right behind it."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(seed + 90))
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge if not cv.closed else 9.0)
        k = float(np.clip(min(cv.W, cv.H) / 0.8, 0.35, 1.0))  # (a small disc is not all rim)
        g = smooth(0.030, 0.052, d) * smooth(0.055 + 0.080 * k, 0.055, d) * np.clip(0.62 + 0.4 * n, 0.2, 1)
        cv.img = L.mix(cv.img, soot, g * 0.62 * k)
        cv.img = L.mix(cv.img, glow, smooth(0.040, 0.012, d) * np.clip(0.80 + 0.5 * n, 0.25, 1) * 0.85)
    return f


def lay_bead(bottom=None, top=None, w=0.040, glow="#F3DDA2"):
    """Paint of a rolled rim that is there in the mesh (`beaded`): a bright round, a black crease beside it. The centre of the
    round in studs from the piece's edge."""
    def f(cv):
        for c, x in ((bottom, cv.sv), (top, cv.H - cv.sv)):
            if c is None:
                continue
            n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.07), np.random.default_rng(7))
            d = x - c
            cv.img = L.mix(cv.img, "#1A1007", np.exp(-((d - w * 1.15) / 0.016) ** 2) * 0.80)
            cv.img = L.mix(cv.img, BRASS, smooth(w * 0.95, w * 0.75, np.abs(d)))
            cv.img = L.mix(cv.img, glow, np.exp(-((d - 0.004) / (w * 0.42)) ** 2) * np.clip(0.72 + 0.45 * n, 0.2, 1))
            cv.hgt = cv.hgt + 0.9 * np.sqrt(np.clip(1 - (d / w) ** 2, 0, 1)) - 0.8 * np.exp(-((d - w * 1.15) / 0.014) ** 2)
    return f


def beaded(rows, nn, bottom=True, top=False, r=0.022):
    """Two more rows along an edge of a plate (row 0 = its lower edge): the sheet rolled over a wire, which stands out from
    the plate by `r` and shows its thickness against the body."""
    rows, nn = np.asarray(rows, float), np.asarray(nn, float)

    def edge(a, b, n):
        d = unit(b - a)  # into the plate
        return [a + d * r * 0.3 + n * r * 1.1, a + d * r * 2.0 + n * r * 1.0, a + d * r * 2.7]
    if bottom:
        e = edge(rows[0], rows[1], nn[0])
        rows, nn = np.concatenate([np.array(e), rows[1:]]), np.concatenate([nn[:1], nn[:1], nn[:1], nn[1:]])
    if top:
        e = edge(rows[-1], rows[-2], nn[-1])[::-1]
        rows, nn = np.concatenate([rows[:-1], np.array(e)]), np.concatenate([nn[:-1], nn[-1:], nn[-1:], nn[-1:]])
    return rows, nn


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


def lay_band():
    """Across a girth: tucked edges in shade, a stitched line along each side of the flat."""
    def f(cv):
        d = np.minimum(cv.sv, cv.H - cv.sv)
        cv.mul(0.55 + 0.45 * smooth(0.05, 0.17, d))
        g = np.exp(-((d - 0.205) / 0.008) ** 2)
        cv.img = L.mix(cv.img, "#A88A5A", g * (np.modf(cv.su / 0.05 + 50)[0] > 0.35) * 0.9)
        cv.hgt = cv.hgt + 0.6 * smooth(0.10, 0.17, d) + 0.5 * g
    return f


def lay_holes(step=0.10, r=0.007):
    """Punched holes down the middle of a strap."""
    def f(cv):
        d = np.hypot(cv.su, (np.modf(cv.sv / step)[0] - 0.5) * step)
        k = 1 - smooth(r, r + 0.004, d)
        cv.mul(1 - 0.8 * k)
        cv.img = L.mix(cv.img, "#A67C50", np.exp(-((d - r - 0.006) / 0.003) ** 2) * 0.4)
        cv.hgt = cv.hgt - k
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
    st["girth"] = leather("#452A1A", 14, rub=0.25, stitch=False, layers=[lay_band()])
    st["stirrupstrap"] = leather("#6A4024", 15, rub=0.45, rub_col="#A67C50", stitch=False, layers=[L.lay_stitches((0.026,), ends=False, col="#D8BE8A", seed=8), lay_holes()])
    st["fender"] = leather(LEATHER, 16, layers=[L.lay_stitches((0.045,), col="#B99A66", seed=9), lay_light_rim(col="#A67C50")], stitch=False, rub=0.35)
    st["apron"] = leather("#452A1A", 18, rub=0.35, rub_col="#9A7650", stitch=False, layers=[L.lay_stitches((0.085, 0.12), col="#B99A66", seed=11)])
    st["harness"] = leather("#3B2417", 17, rub=0.30, stitch=False, layers=[L.lay_stitches((0.05, 0.085), seed=10)])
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
        self.side_skin = (np.abs(x) > 0.55) & (p[:, 2] < -0.45) & (p[:, 2] > -1.75) & (p[:, 1] > 2.6) & (p[:, 1] < 4.0)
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
        # (nor the lion's own strap where my girth runs behind it and leaves it bare)
        self.bare = self.strap & (p[:, 1] < self.GIRTH_LOW[0] - 0.05)
        self.coat &= ~self.bare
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
        rows = [[p + dn * r * a + (x * math.cos(t) + y * math.sin(t)) * r * q for t in np.linspace(0, 2 * math.pi, 6)[:-1]]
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
        self.girth()
        self.apron()
        lean = math.tan(math.radians(9))
        ph = np.radians(np.linspace(-82, 82, 11))
        co, si = np.cos(ph), np.sin(ph)
        y = 3.92 + 0.46 * co ** 0.8
        cb = self.br(0.98 + 0.12 * co, np.degrees(ph) * 0.68, 0.04)[0]
        ct = np.stack([0.02 + 0.60 * si, y, 0.98 + 0.14 * co + (y - 3.4) * lean], -1)
        co_ = unit(np.stack([si, 0 * si - lean, co * 0.8], -1))
        y = 3.92 + 0.34 * co ** 0.8
        pb = self.br(-0.19 - 0.09 * co, np.degrees(ph) * 0.34, 0.075 - 0.10 * co ** 6)[0]
        pt = np.stack([0.02 + 0.27 * si, y,  # (narrow: the thighs come within 0.42 of the middle)
                       -0.17 - 0.13 * co - (y - 3.5) * lean * 0.5], -1)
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

    GIRTH = ((-1.0, -0.055, -0.12), (-1.0, 0, 0.035), (0, 0, 0.045), (1.0, 0, 0.035), (1.0, 0.055, -0.12))  # across: half widths, + z, height over the strap

    GIRTH_BACK, GIRTH_THIN, GIRTH_LOW = 0.20, 0.30, (2.40, 1.95)  # low on the sides: how far back the band goes, how much narrower

    GIRTH_BUCKLE = (2.48, 0.22, 0.0)  # its height, its size, how deep it is let into the band (the sun set: lower and flat, off the boot)

    def girth(self):
        """One closed band over the lion's own strap, from flap to flap round the belly: flat on top, its long edges tucked down
        into the fur. Every point takes the weights of the strap right under it (`snug` then finishes them pose by pose):
        the lion's strap is skinned to its elbows as well, and any smoother band lets it through in the gallop."""
        from scipy.ndimage import gaussian_filter1d
        st = self.st
        q = st.m.pos[self.strap] - V(CX, 2.75, 0)
        ang = np.degrees(np.arctan2(q[:, 0], q[:, 1])) % 360
        r = np.hypot(q[:, 0], q[:, 1])
        a = np.linspace(50, 310, 67)
        R, Z, H = [], [], []
        for x in a:
            s = np.abs((ang - x + 180) % 360 - 180) < 7
            R.append(np.percentile(r[s], 95) if s.any() else np.nan)
            Z.append((q[s, 2].min() + q[s, 2].max()) / 2 if s.any() else np.nan)
            H.append((q[s, 2].max() - q[s, 2].min()) / 2 if s.any() else np.nan)
        R, Z, H = (np.interp(a, a[~np.isnan(A)], np.asarray(A)[~np.isnan(A)]) for A in (np.array(R), np.array(Z), np.array(H)))
        R, Z = np.maximum(gaussian_filter1d(R, 1.0, mode="nearest"), R - 0.01), gaussian_filter1d(Z, 2.0, mode="nearest")
        H = gaussian_filter1d(np.maximum(H + 0.02, 0.17), 1.5, mode="nearest")
        # low on the sides the elbow folds back over the lion's strap in the gallop: there the band leaves the strap and runs behind it
        low = smooth(*self.GIRTH_LOW, 2.75 + np.cos(np.radians(a)) * R)
        Z, H = Z + self.GIRTH_BACK * low, H * (1 - self.GIRTH_THIN * low)
        i = np.arange(0, 67, 2)
        a, R, Z, H, low = a[i], R[i], Z[i], H[i], low[i]
        way = np.stack([np.sin(np.radians(a)), np.cos(np.radians(a)), 0 * a], -1)
        lie = 4 * low * (1 - low)  # where it leaves the strap its front edge lies on it
        rows = []
        for k, w, o in self.GIRTH:
            z = Z + H * k + w
            shell = np.hypot(*(self.br(z, (a + 180) % 360 - 180)[0] - V(CX, 2.75, 0))[:, :2].T)
            r = R * (1 - low) + shell * low + o + (0.006 - o) * lie * (k < 0) * (o < 0)
            r = r + 0.05 * np.exp(-((a - 180) / 32) ** 2) * (o > 0)  # the tufts of the belly
            rows.append(V(CX, 2.75, 0) + way * r[:, None] + z[:, None] * V(0, 0, 1))
        rows = np.array(rows)
        on_strap, on_fur = L.surface_bind(st, self.strap, k=3), L.surface_bind(st, self.barrel_skin & ~self.strap, k=8)

        def bind(pos):
            k = smooth(*self.GIRTH_LOW, pos[:, 1])[:, None]
            return on_strap(pos) * (1 - k) + on_fur(pos) * k
        bind.keep = on_strap.keep
        st.grid("girth", rows, "hide", "girth", bind, "Popreg", uv="trap", dens=0.85)
        st.pieces[-1].tube_path = [L.vec(V(CX, 2.75, z)) for z in np.linspace(-0.8, 0.2, 9)]  # the faces look away from the belly's axis
        mid = rows[2]
        for sd in (-1, 1):
            i = min((k for k in range(len(a)) if way[k, 0] * sd > 0), key=lambda k: abs(mid[k, 1] - self.GIRTH_BUCKLE[0]))
            self.buckle(f"girthb{sd}", mid[i] - way[i] * self.GIRTH_BUCKLE[2], way[i], V(0, 1, 0), self.GIRTH_BUCKLE[1], L.point_bind(st, mid[i], self.strap, 12), "Popreg")

    def snug(self, baked, frames, name="girth", rounds=40, lift=0.07, near=None):
        """Finishes the weights of a band that lies on badly torn skin: where a pose pushes the skin through a face, the
        nearest corner (later the whole face) takes over more of that very point's weights and is lifted a little (never
        more than `lift`). Keeps the best round."""
        b, m = baked, self.st.m
        pi = [p.name for p in b.st.pieces].index(name)
        own = np.nonzero(b.piece == pi)[0]
        start = b.rest.copy()
        if near is None:
            near = self.coat & (m.pos[:, 2] > -1.0) & (m.pos[:, 2] < 0.3) & (m.pos[:, 1] < 3.3)
        cl = L.Clash(m, b, near)
        keep = b.piece[cl.tri[:, 0]] == pi
        cl.tri, cl.part, cl.edge = cl.tri[keep], cl.part[keep], cl.edge[keep]

        def look():
            hits, deep = {}, [0.0]
            for f in frames:
                for i, d, t, n, edge in cl.find(f):
                    q = (m.pos[cl.idx[i]] * cl.w[i][:, None]).sum(0)
                    if np.linalg.norm(b.rest[cl.tri[t]].mean(0) - q) > 0.9 or edge:
                        continue  # an elbow passing by
                    deep.append(d)
                    hits.setdefault(int(t), []).append((d, (m.W[cl.idx[i]] * cl.w[i][:, None]).sum(0), n, q))
            return hits, (4 * max(max(deep) - 0.045, 0) + sum(max(0, d - 0.03) for d in deep), max(deep))

        def move(hits, step, whole):
            per = {}
            for t, x in hits.items():
                for e in x:
                    c = cl.tri[t]
                    for v in c if whole else c[[np.argmin(((b.rest[c] - e[3]) ** 2).sum(1))]]:
                        per.setdefault(int(v), []).append(e)
            for v, x in per.items():
                d = np.array([e[0] for e in x])
                k = min(0.5, 2.5 * d.max()) * step
                w = (np.array([e[1] for e in x]) * d[:, None]).sum(0) / d.sum()
                same = own[np.linalg.norm(b.rest[own] - b.rest[v], axis=1) < 1e-4]
                b.W[same] = b.W[same] * (1 - k) + w * k
                b.rest[same] += unit((np.array([e[2] for e in x]) * d[:, None]).sum(0)) * min(0.02, d.max() * 0.4) * step
            idx = np.argsort(-b.W[own], 1)[:, :4]
            w = np.take_along_axis(b.W[own], idx, 1)
            full = np.zeros((len(own), b.W.shape[1]))
            np.put_along_axis(full, idx, w / w.sum(1, keepdims=True), 1)
            b.W[own] = full
            off = b.rest - start
            ln = np.linalg.norm(off, axis=1)
            b.rest = start + off * np.minimum(1, lift / np.maximum(ln, 1e-9))[:, None]
        hits, cost = look()
        first, best, step = cost[1], (cost, b.W.copy(), b.rest.copy(), hits), 1.0
        for r in range(rounds):
            if best[0][1] <= 0.04:
                break
            late = r >= 7  # from here on: small steps from the best state, the deep ones only
            if late:
                b.W, b.rest = best[1].copy(), best[2].copy()
                hits = {t: [e for e in x if e[0] > 0.035] for t, x in best[3].items()}
                hits = {t: x for t, x in hits.items() if x}
            move(hits, step, late and r % 2 == 1)
            hits, cost = look()
            if cost[0] < best[0][0]:
                best = (cost, b.W.copy(), b.rest.copy(), hits)
            elif late:
                step *= 0.8
        print(f"snug {name}: deepest %.3f -> %.3f, rest %.2f" % (first, best[0][1], best[0][0]), flush=True)
        b.W, b.rest = best[1], best[2]
        L.set_points(b.ob, b.rest)

    TREAD_W = 0.325  # half the width of the stirrup
    EYE = (0.30, -0.08, 0.54)  # where the leather hangs from: forward of the middle of the sole, outward, up

    def stirrups(self):
        """Broad desert stirrups: a sole plate with two side walls that rise to one eye over the instep. The whole foot stands
        in them, so nothing hangs beside it. The leather comes out from under a fender in front of the flap and passes in
        front of the rider's shin (z -0.55): stitched, buckled, looped round the eye."""
        st, b = self.st, self.b_saddle
        fw = self.TOES
        ac = V(-fw[2], 0, fw[0])  # across, outward
        w = self.TREAD_W
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            c = self.TREAD + ac * 0.035
            pt = lambda a, s, y: (c + fw * a + ac * s + V(0, y, 0)) * m  # noqa: E731
            rows = []
            for a, y in ((-0.24, 0.03), (-0.10, 0.0), (0.12, 0.0), (0.29, 0.0), (0.375, 0.03)):
                k = 0.90 if a in (-0.24, 0.375) else 1.0
                rows.append([pt(a, s * w * k, y + h) for s, h in ((-1, 0), (1, 0), (1, -0.05), (-1, -0.05))])
            rows = np.array(rows)
            st.grid(f"tread{sd}", rows, "brassp", "tread", b, "Strzemiona", closed=True, inside=c * m, share="tread",
                    caps=(rows[0].mean(0), rows[-1].mean(0)))
            ea, es, top = self.EYE
            for e in (-1, 1):  # side walls: broad at the sole, drawn up to the eye
                g = []
                for a0, a1, y, s in ((-0.10, 0.345, -0.02, e * w), (0.07, 0.342, 0.11, e * (w + 0.018)), (0.165, 0.350, 0.34, es * 0.35 + e * w * 0.86),
                                     (ea - 0.045, ea + 0.045, top - 0.05, es + e * w * 0.42)):
                    g.append([pt(a0 + (a1 - a0) * q, s, y) for q in (0, 0.5, 1)])
                g = np.array(g)
                n = np.broadcast_to(ac * e * m, g.shape)
                st.plate(f"wall{sd}{e}", g, "brassp", "stirrup", b, "Strzemiona", n, thick=0.03, sides="lr", uv="norm",
                         share="wall", dens=1.3)
                st.grid(f"wallin{sd}{e}", g - n * 0.03, "brassp", "tread", b, "Strzemiona", inside=c * m + ac * e * m * 5 + V(0, 0.3, 0),
                        uv="norm", share="wallin", dens=0.5)
            # the eye: a short bar over the instep
            rows = np.array([[pt(ea + dx, es + s, top - 0.05 + dy) for dx, dy in ((-0.045, -0.02), (0.045, -0.02), (0.045, 0.05), (-0.045, 0.05))]
                             for s in (-w * 0.46, w * 0.46)])
            st.grid(f"eye{sd}", rows, "brassp", "stirrup", b, "Strzemiona", closed=True, share="eye", inside=rows.mean((0, 1)),
                    caps=(rows[0].mean(0), rows[1].mean(0)))
            # the fender: a lobe of the saddle laid on the apron, its edges turned down to it; the leather comes out under it
            z = np.linspace(-0.73, -0.24, 6)
            q = np.linspace(-1, 1, 6)
            off = np.interp(z, (-0.73, -0.52, -0.24), self.LOBE)
            P0, N = self.br(z[None], (13 + np.linspace(1, 0, 4)[:, None] * (24 - 5 * np.abs(q)[None] ** 2.5)) * sd, off[None])
            st.plate(f"fender{sd}", P0[:, ::sd], "hide", "fender", b, "Siodlo", N[:, ::sd], thick=0.06, dens=1.3)
            # the leather
            o = pt(ea, es, top)
            path = self.leather_path(sd, o, fw * m)
            rows, nn = [], []
            for i, q in enumerate(path):
                d = unit(path[min(i + 1, 5)] - path[max(i - 1, 0)])
                x = ac * m * (1 - i / 5) + V(0, 0, 1) * i / 5
                x = unit(x - d * (x @ d))
                n = np.cross(d, x)
                n = n * np.sign(n @ (V(sd, 0.3, -0.9)))
                rows.append([q - x * self.LEATHER_W, q + x * self.LEATHER_W])
                nn.append([n, n])
            rows, nn = np.array(rows), np.array(nn)
            st.plate(f"sleeve{sd}", rows, "hide", "stirrupstrap", b, "Strzemiona", nn, thick=0.030, sides="lr", dens=1.9)
            st.grid(f"sleevein{sd}", rows - nn * 0.030, "hide", "strap", b, "Strzemiona", inside=(rows + nn * 3).reshape(-1, 3).mean(0), share="sleevein", dens=0.7)
            q = path[3]
            self.buckle(f"sleeveb{sd}", q + nn[3, 0] * 0.012, nn[3, 0], path[4] - path[2], self.BUCKLE, b, "Strzemiona")
            x = ac * m  # the loop round the eye
            f = fw * m
            rows = np.array([[o + V(0, y, 0) + x * a * self.LEATHER_W + f * e * h for a, e in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
                             for y, h in ((-0.082, 0.036), (-0.03, 0.058), (0.02, 0.056), (0.085, 0.022))])
            st.grid(f"sleeveloop{sd}", rows, "hide", "stirrupstrap", b, "Strzemiona", closed=True, share="sleeveloop",
                    caps=(rows[0].mean(0), rows[-1].mean(0)), inside=o)

    def leather_path(self, sd, o, fw):
        """Six points of the stirrup leather's middle line, from the eye `o` up to where it is gone under the fender."""
        low = self.br(-0.725, 38 * sd, 0.085)[0]  # where it leaves the shoulder
        up = self.br(-0.67, 25 * sd, 0.050)[0]  # its end, under the lobe
        c0, c1 = o + V(0, 0.055, 0) + fw * 0.015, (o + low) / 2 + V(sd * 0.045, 0.02, -0.055)
        h = np.linspace(0, 1, 5)[:, None]
        return np.concatenate([(1 - h) ** 2 * c0 + 2 * h * (1 - h) * c1 + h ** 2 * low, [up]])

    LEATHER_W = 0.066
    BUCKLE = 0.165
    LOBE = (0.090, 0.066, 0.080)

    def apron(self):
        """The front of the saddle: one hide over the withers from the pommel down both shoulders to the gussets and the girth,
        close to the body, so that nothing between the seat and the shoulder plates stands open. Its rear edge goes with the
        saddle, its front edge with the shoulders."""
        t = np.linspace(-1, 1, 13)
        a = self.APRON_SPAN * t
        front = self.APRON_FRONT + 0.24 * np.exp(-(a / 24) ** 2)
        s = np.linspace(0, 1, 5)[:, None]
        z = front[None] * (1 - s) - 0.19 * s
        off = np.interp(z, (-0.74, -0.55, -0.30, -0.19), self.APRON) - 0.02 * smooth(30, 0, np.abs(a))[None] * smooth(-0.35, -0.2, z)
        P0, N = self.br(z, a[None], off)
        skin = L.surface_bind(self.st, self.barrel_skin | self.side_skin, 12)
        rear = self.b_saddle

        def bind(pos):
            k = smooth(-0.62, -0.30, pos[:, 2])[:, None]
            return rear(pos) * k + skin(pos) * (1 - k)
        bind.keep = skin.keep
        self.st.plate("apron", P0, "hide", "apron", bind, "Fartuch", N, thick=0.05, sides="blr", dens=0.9)

    APRON = (0.045, 0.030, 0.028, 0.025)
    APRON_SPAN, APRON_FRONT = 73, -0.735  # degrees down each side, how far forward

    CHEST_RISE = 0.0  # how much higher the flap beside the breast strap goes up under the mane, toward the shoulder

    def harness(self):
        """Leather over the grey tack modelled into the lion: a flap beside the breast strap and a gusset behind the shoulder
        plate. Each point goes with the body right under it."""
        st = self.st
        for sd in (-1, 1):
            u, v = np.linspace(0, 1, 7), np.linspace(0, 1, 6)[:, None]
            low = 2.36 + 0.50 * ((34 + 48 * u) / 80) ** 1.5  # along the breast strap, its upper edge rising under the mane
            y = low + v * (0.36 + 0.42 * smooth(0, 0.7, u) - 0.12 * u + self.CHEST_RISE * smooth(0.3, 0.8, u))
            P0, N = self.ch(y, (34 + 48 * u[None]) * sd, 0.018 + 0.026 * np.minimum(1, 3 * v))
            st.plate(f"chestflap{sd}", P0[:, ::-sd], "hide", "harness", L.surface_bind(st, self.chest_skin, 4), "Napiersnik", N[:, ::-sd],
                     thick=0.06, sides="tlr", dens=1.0)
            t = np.linspace(0, 1, 7)
            front = -1.04 - 0.38 * smooth(0.45, 0.80, t)  # at the top it runs on under the plate, over the grey pad
            back = -0.65 - 0.02 * t
            z = front[:, None] + (back - front)[:, None] * np.linspace(0, 1, 7)[None]
            y = 2.84 + (1.02 - 0.08 * smooth(-0.92, -1.12, z)) * t[:, None]
            P0, N = self.sh(sd, y, z, 0.022)
            st.plate(f"gusset{sd}", P0[:, ::-sd], "hide", "harness", L.surface_bind(st, self.side_skin, 4), "Naramienniki", N[:, ::-sd],
                     thick=0.05, sides="br", dens=0.9)

    def signature(self):
        """The set's own pieces."""

    def fitted(self, baked, frames):
        """After the fit: a set's own last corrections (nothing here)."""

    def finish(self, paths):
        """After the painting: a set's own corrections of the maps (nothing here)."""

    def build(self):
        self.signature()
        self.harness()
        self.saddle()
        return self.st


def fit(h, baked, frames, not_worn, rounds=6):
    """Lifts the gear off the coat in every pose, then finishes the bands on torn skin and what the set itself asks for."""
    st, F = h.st, [f for _, f in frames]
    L.settle(L.Clash(st.m, baked, h.coat, not_worn + ("Popreg", "Nagolenniki", "Fartuch")), F, rounds=rounds,
             rigid=("lame", "buckle", "tread", "wall", "eye", "sleeve", "coin", "tassel", "bell", "greave", "boss", "disc", "roll", "spike"))
    h.snug(baked, F)
    q, all_ = st.m.pos, h.coat | h.pads
    h.snug(baked, F, "apron", 26, 0.03, all_ & (q[:, 1] > 2.7) & (q[:, 2] > -1.1) & (q[:, 2] < 0.1))
    for sd in (-1, 1):  # the leather over the lion's grey tack: skin just as torn
        side = all_ & ((q[:, 0] - CX) * sd > 0.3) & (q[:, 1] > 2.2) & (q[:, 1] < 4.0)
        h.snug(baked, F, f"gusset{sd}", 26, 0.03, side & (q[:, 2] > -1.75) & (q[:, 2] < -0.40))
        h.snug(baked, F, f"chestflap{sd}", 26, 0.05, side & (q[:, 2] < -1.45))
    h.fitted(baked, frames)


def run(make, styles, gear, title, old, variant, **cfg):
    """Build, fit in every pose, paint, export, boards. `make(variant)` gives the set."""
    a = argparse.ArgumentParser()
    a.add_argument("--variant", default=variant)
    a.add_argument("--out", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--prev", default="", help="GLB of the version before, for the before / after board")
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
    fit(h, baked, frames, B.NOT_WORN, 3 if a.fast else 6)
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1), flush=True)
    info = dict(trojkaty=baked.total(), wierzcholki=0, czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1))
    if a.only == "measure":
        return B.run(h, baked, None, a, frames, info)
    paths = L.texture(st, baked, styles(), a.out, a.variant, ao=8 if a.fast else 24)
    h.finish(paths)
    glb = os.path.join(a.out, f"{gear}.glb")  # the file name becomes the mesh name the game looks up
    tris, verts = baked.export(glb, paths)
    # per part as exported: without the collapsed triangles at the tips, so that the parts add up to the total
    me = baked.ob.data
    me.calc_loop_triangles()
    t = np.array([tuple(q.vertices) for q in me.loop_triangles])
    p = baked.rest[t]
    t = t[np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-9]
    part = np.array([q.part for q in st.pieces])[baked.piece[t[:, 0]]]
    info["czesci"] = {str(k): int((part == k).sum()) for k in dict.fromkeys(part)}
    B.run(h, baked, paths, a, frames, dict(info, glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts))
