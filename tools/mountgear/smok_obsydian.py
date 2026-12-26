"""Obsydianowy Smok (postac.smok_obsydian, mountskin_drake_obsidian): volcanic royalty for the blue drake. Signature: a mantle of
three broad obsidian plates a side that fan from under the cantle over the whole croup like a folded wing, each edged with gold, and
three great knapped blades on the tail, turned left and right, each broken once and mended with gold. Up close: glassy flakes against
matt black leather, a mended plate on each haunch, a chamfron of one plate split and mended with gold, a gold torc on the neck, a crown of
shards on the flap, shards along the cantle.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I smok_obsydian.py --out DIR [--only raw,quick | measure | ...] [--fast]

The base is smok_baza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import smok_baza as B  # noqa: E402
import warg_cien  # noqa: E402,F401  (its exporter writes the emissive map into the GLB)
from kon_baza import lay_light_rim  # noqa: E402
from smok_baza import CX, DrakeSet, K, P, gold, lay_grain, leather  # noqa: E402

GOLD, GOLD_E, GOLD_D = "#CC9C40", "#FFEDBE", "#46300F"
METAL = "#B48C3C"
if "obsid" not in K.SLOTS:
    K.SLOTS.append("obsid")
K.SLOT_PROPS["obsid"] = (0.2, 0.0, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------------------- painters
def tag(cv, key, k):
    """A map beside the colour (`ObsidianDrake.maps`): "glass" = polished stone, "gold" = metal."""
    old = cv.__dict__.get(key)
    k = np.array(np.broadcast_to(k, cv.U.shape), np.float32)
    cv.__dict__[key] = k if old is None else np.maximum(old, k)


def lay_flakes(size=0.17, seed=1, ring=False, pale=1.0, rim=0.0, turned=0.03):
    """Knapped volcanic glass: shell-shaped flakes struck off from the edges, each with its own tone, faint ripples round the point
    of the blow, a sharp pale ridge where two of them meet; grey smoke where the edge gets thin."""
    def f(cv):
        r = np.random.default_rng(seed + 40)
        x, y = cv.su / size, cv.sv / (size * 1.25)
        wob = 0.10 * P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.07), r)
        x, y = x + wob, y - wob
        gx, gy = np.floor(x), np.floor(y)
        a, b = np.full(cv.U.shape, 9.0), np.full(cv.U.shape, 9.0)
        px, py, t1, t2, t3 = (np.zeros(cv.U.shape) for _ in range(5))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                p, q = gx + i, gy + j
                h = lambda m: np.modf(np.abs(np.sin(p * 127.1 + q * 311.7 + m * 74.7 + seed) * 43758.5))[0]  # noqa: B023,E731
                dx, dy = x - p - 0.5 - 0.8 * (h(1) - 0.5), y - q - 0.5 - 0.8 * (h(2) - 0.5)
                d = np.hypot(dx, dy)
                on = d < a
                b = np.where(on, a, np.minimum(b, d))
                px, py, t1, t2, t3 = np.where(on, dx, px), np.where(on, dy, py), np.where(on, h(3), t1), np.where(on, h(4), t2), np.where(on, h(5), t3)
                a = np.minimum(a, d)
        th = t2 * 2 * math.pi
        way = px * np.cos(th) + py * np.sin(th)  # across the flake, away from the blow
        tone = 0.030 + 0.085 * t1 ** 2 + 0.13 * np.clip(way + 0.25, 0, 1) ** 1.5
        lit = (t3 > 0.66) * np.clip(way + 0.40, 0, 1) * 0.36 * pale * (0.6 if rim else 1)  # one flake in four faces the sky
        rip = np.hypot(px + 1.2 * np.cos(th), py + 1.2 * np.sin(th))
        rip = np.sin(rip * 26) * np.clip(way + 0.5, 0, 1) * 0.018
        cv.img = ((tone + lit + rip)[..., None] * np.array([0.96, 0.97, 1.10])).astype(np.float32)
        edge = b - a
        ridge = np.exp(-(edge / 0.040) ** 2)
        cv.img = L.mix(cv.img, "#B4B6C0", ridge * np.clip(0.16 + 0.65 * t1, 0, 1) * 0.55 * pale)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.04), r)
        if ring:  # a closed blade: its two edges lie at U 0 and 0.5
            e = np.minimum(np.abs(cv.U - 0.5), np.minimum(cv.U, 1 - cv.U)) * cv.W
        else:
            e = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge) - turned
        cv.img = L.mix(cv.img, "#7E7A80", smooth(0.055, 0.0, e) * np.clip(0.45 + 0.5 * n, 0, 1) * 0.75 * pale)
        if ring:  # the blade's two broad halves: one faces the sky, one the ground
            side = np.modf(cv.U * 2)[0]
            half_ = smooth(0.49, 0.53, side + 0.03 * wob)
            bright = 1.25 if not rim else 0.75
            cv.mul(0.62 + bright * half_)
            cv.img = cv.img + ((0.075 if not rim else 0.085) * half_)[..., None] * np.array([0.95, 0.97, 1.12])
        cv.hgt = cv.hgt + 0.55 * np.clip(edge, 0, 0.6) + 0.35 * way - 0.3 * ridge
        if rim:  # the thin edge lets the light through: a clean pale line that holds the outline at 35 studs
            k = smooth(rim, rim * 0.45, e + 0.012 * n)
            if not ring:  # (the turned-in side of a plate stays dark: only its lip shines)
                cv.mul(1 - 0.75 * smooth(0.0, -0.012, e))
                k = k * smooth(-0.014, 0.0, e)
            cv.img = L.mix(cv.img, "#EAF0FF", k * 0.92)  # (at night this line alone holds the blade's outline)
            cv.img = L.mix(cv.img, "#6C7388", smooth(rim * 2.6, rim, e) * (1 - k) * (0.60 if ring else 0.25))
        tag(cv, "glass", 1.0)
    return f


def chips(cv, d, width, seed, bite=0.5):
    """The struck edge of a pane of volcanic glass, `d` studs from its rim: long slanted flakes, each its own length and depth. Returns
    (1 inside the bevel, 0-1 across it from the rim, a tone per bite)."""
    x = (cv.sv + 0.35 * cv.su) / (width * 3.4) + 0.45 * P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.10), np.random.default_rng(seed + 5))
    i = np.floor(x)
    h = np.modf(np.abs(np.sin(i * 127.1 + seed * 31.7) * 43758.5))[0]
    t, p = x - i, 0.2 + 0.6 * h
    ww = width * (1 - bite + bite * (0.5 + 0.9 * h) * np.where(t < p, t / p, (1 - t) / (1 - p)))
    return smooth(ww + 0.006, ww - 0.006, d) * (d > -0.004), np.clip(d / ww, 0, 1), h


def lay_chipped(width=0.11, seed=1, col="#C3CDDF", low="#7F8AA2", start=0.0, sides="lr", ring=False, amount=1.0, face=0.0):
    """The bevel that catches the moon: cold grey like freshly chipped glass, palest at the very rim, by its colour and a duller polish, not by glow."""
    def f(cv):
        if ring:
            d = np.minimum(np.abs(cv.U - 0.5), np.minimum(cv.U, 1 - cv.U)) * cv.W
        else:
            d = np.min([x for s, x in (("b", cv.sv), ("t", cv.H - cv.sv), ("l", cv.half + cv.su), ("r", cv.half - cv.su)) if s in sides], axis=0) - start
        if face:  # one broad facet of each face lies toward the sky: slate grey, so that the blade keeps a body at night, not an outline alone
            side = np.modf(cv.U * 2)[0]
            on = smooth(0.47, 0.50, side) * face * (0.75 + 0.25 * np.clip(cv.img.mean(-1) * 6, 0, 1))
            cv.img = L.mix(cv.img, "#59637A", on)
        k, q, h = chips(cv, d, width, seed)
        k = k * (1 - cv.__dict__.get("gold", np.zeros(cv.U.shape, np.float32))) * amount
        c = L.mix(np.broadcast_to(P.hexf(col), cv.img.shape), low, smooth(0.25, 1.0, q) * (0.45 + 0.55 * h))
        cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
        cv.hgt = cv.hgt + k * 0.9 * q
        tag(cv, "bevel", k)
    return f


def dist_line(cv, pts):
    """Studs from a broken line given in fractions (U, V) of the canvas."""
    d = np.full(cv.U.shape, 9.0)
    q = np.array(pts, float) * (cv.W, cv.H)
    x, y = cv.U * cv.W, cv.sv
    for a, b in zip(q[:-1], q[1:]):
        t = np.clip(((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / max(1e-9, ((b - a) ** 2).sum()), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1])))
    return d


def jag(a, b, seed, n=5, amp=0.05):
    r = np.random.default_rng(seed)
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 1, n + 1)[:, None]
    p = a + (b - a) * t
    s = np.array([-(b - a)[1], (b - a)[0]])
    p[1:-1] += s / (np.linalg.norm(s) + 1e-9) * r.uniform(-amp, amp, n - 1)[:, None]
    return p


def pour(cv, d, w, seed=1):
    """Gold in a crack or on a rim, `d` studs from its middle, `w` half its width: a raised round seam, dark along both sides, one
    hard reflection."""
    n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(seed + 9))
    ww = w * (1 + 0.28 * n)
    cv.mul(1 - 0.7 * np.exp(-((d - ww * 1.25) / (w * 0.5)) ** 2))
    k = smooth(ww, ww * 0.72, d)
    q = np.clip(d / ww, 0, 1)
    c = L.mix(np.broadcast_to(P.hexf(GOLD), cv.img.shape), GOLD_D, smooth(0.35, 1.0, q) * 0.75)
    c = L.mix(c, GOLD_E, np.exp(-(q / 0.34) ** 2) * np.clip(0.60 + 0.55 * n, 0.1, 1))
    cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
    cv.hgt = cv.hgt * (1 - k) + k * (1.0 + 1.6 * np.sqrt(np.clip(1 - q * q, 0, 1)))
    tag(cv, "gold", k)
    if "glass" in cv.__dict__:
        cv.glass = cv.glass * (1 - k)


def lay_mend(lines, seed=1, glow=0.0):
    """Kintsugi: [(points in fractions of the canvas, half width in studs)]. `glow`: how warm the seam stays at night (the emissive mask)."""
    def f(cv):
        for i, (pts, w) in enumerate(lines):
            d = dist_line(cv, pts)
            pour(cv, d, w, seed + i)
            if glow:
                tag(cv, "crack", smooth(w * 0.95, w * 0.45, d) * glow)
    return f


def lay_frame(width=0.045, sides="tblr", inset=0.04, seed=3, tip=0.0):
    """A round gold rim along the edges of an open plate (its first `inset` studs are the turned-in edge)."""
    def f(cv):
        d = [x for s, x in (("b", cv.sv), ("t", cv.H - cv.sv), ("l", cv.half + cv.su), ("r", cv.half - cv.su)) if s in sides]
        if tip:  # the left edge, too, but only round the point (its lowest `tip` of the plate)
            d.append(cv.half + cv.su + 9.0 * smooth(tip - 0.02, tip + 0.02, cv.sv / cv.H))
        d = np.min(d, axis=0)
        pour(cv, np.where(d < inset + width / 2, 0.0, d - inset - width / 2), width / 2, seed)
    return f


LIP, LIP_D = "#E2B253", "#7E5C26"  # the edges that frame the croup; the ribs down its middle, a tone darker (six equal bright ones look like a wasp from the player's camera)


def lay_lip(width=0.085, sides="lr", inset=0.0, seed=3, tip=0.0, col=LIP, shine=0.55):
    """A broad flat lip of gold along the edges of a plate or strap: one even tone right to its rim, so that it stays one unbroken line at 35 studs
    (`lay_frame`'s round seam is half shadow: there it falls apart into dots). `tip`: the left edge, too, but only the lowest `tip` of the plate."""
    def f(cv):
        d = [x for s, x in (("b", cv.sv), ("t", cv.H - cv.sv), ("l", cv.half + cv.su), ("r", cv.half - cv.su)) if s in sides]
        if tip:
            d.append(cv.half + cv.su + 9.0 * smooth(tip - 0.02, tip + 0.02, cv.sv / cv.H))
        d = np.min(d, axis=0) - inset
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.09), np.random.default_rng(seed + 9))
        ww = width * (1 + 0.07 * n)
        cv.mul(1 - 0.65 * np.exp(-((d - ww) / 0.018) ** 2) * (d > ww))
        k = smooth(ww + 0.004, ww - 0.004, d)
        c = np.broadcast_to(P.hexf(col), cv.img.shape) * (1 + 0.10 * n)[..., None]
        c = L.mix(c, GOLD_E, np.exp(-((d - ww * 0.72) / (width * 0.12)) ** 2) * shine)
        cv.img = cv.img * (1 - k[..., None]) + c * k[..., None]
        cv.hgt = cv.hgt * (1 - k) + k * (1.5 + 0.5 * smooth(0.0, 0.02, ww - d))
        for key in ("glass", "satin"):
            if key in cv.__dict__:
                cv.__dict__[key] = cv.__dict__[key] * (1 - k)
        tag(cv, "gold", k)
        tag(cv, "lip", k)
    return f


def lay_shade(k):
    def f(cv):
        cv.img = cv.img * k
    return f


def lay_tag(key):
    def f(cv):
        tag(cv, key, 1.0)
    return f


def lay_gold():
    def f(cv):
        tag(cv, "gold", 1.0)
    return f


def metal(seed, layers=(), rivets=None, dents=2, wear=10, col=METAL, sheen=("v", 0.62, 0.16, 0.55), **kw):
    return gold(seed, list(layers) + [lay_gold()], rivets, dents, wear, col=col, sheen=sheen, **kw)


def stone(seed, mend=(), frame=None, size=0.17, ring=False, pale=1.0, dens=1.0, extra=(), rim=0.0, turned=0.03, bevel=None, glow=0.0):
    lay = [lay_flakes(size, seed, ring, pale, rim, turned)] + ([lay_chipped(**bevel)] if bevel else []) + ([lay_mend(mend, seed, glow)] if mend else []) + ([lay_frame(**frame)] if frame else []) + list(extra)
    return dict(kind="cloth", col="#101014", weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=lay)


def cracked_blade(seed, w=0.070):
    """A blade that broke once, straight across: one bold seam of gold a face, nothing finer (thin ones melt into crumbs)."""
    r = np.random.default_rng(seed)
    out = []
    for u0 in (0.0, 0.5):
        a, b = r.uniform(0.26, 0.32), r.uniform(0.44, 0.52)
        out.append((jag((u0, a), (u0 + 0.5, b), seed + 1, 4, 0.03), w))
    return out


def lay_root(dark=0.40, light=2.1, gain=1.0):
    """A lapped plate: dark where the next one lies over it (its root and its upper, inner edge), lighter toward the point."""
    def f(cv):
        v = cv.sv / cv.H
        g = 1 - cv.__dict__.get("gold", np.zeros(cv.U.shape, np.float32))
        k = (light + (dark - light) * smooth(0.05, 0.95, v)) * (0.70 + 0.30 * smooth(0.0, 0.45, cv.U))
        cv.img = cv.img * (1 + (k - 1) * g)[..., None] + (0.085 * smooth(0.60, 0.0, v) * (0.35 + 0.65 * smooth(0.2, 0.9, cv.U)) * g)[..., None] * np.array([0.9, 0.95, 1.2])
        cv.img = L.mix(cv.img, "#A9B0C2", smooth(0.075, 0.045, v) * g * 0.5)
        cv.img = cv.img * (1 + (gain - 1) * g)[..., None]
        cv.hgt = cv.hgt * (1 - 0.5 * g)
        cv.glass = cv.glass * 0
        tag(cv, "satin", g)  # (less polished than the blades: a broad plate under the sky turns into one white blot)
    return f


FLAP = {}  # side -> the flap's own grid as (su, sv, z, y): its lower edge runs askew, so what is tooled in is drawn as the world sees it
CROWN = 0.19, 3.02, 0.24, 0.335  # the middle (z), the foot (y), half its width, its height


def crown_masks(z, y):
    """An upright crown of five shards on a band, level and symmetric: (figure, cut lines) at the points (z, y) of the world."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import map_coordinates
    q = 700
    cz, y0, w, ht = CROWN
    fig, cut = Image.new("L", (q, q), 0), Image.new("L", (q, q), 0)
    a, b = ImageDraw.Draw(fig), ImageDraw.Draw(cut)
    at = lambda x, v: ((x * 0.5 + 0.5) * q * 0.9 + q * 0.05, q * 0.95 - v * q * 0.9)  # noqa: E731  (x -1..1, v 0..1)
    a.polygon([at(*c) for c in ((-0.86, 0.0), (0.86, 0.0), (0.92, 0.15), (-0.92, 0.15))], fill=255)
    for x, half, top in ((-0.74, 0.17, 0.58), (-0.38, 0.17, 0.78), (0.0, 0.20, 1.0), (0.38, 0.17, 0.78), (0.74, 0.17, 0.58)):
        lean = x * 0.16
        a.polygon([at(*c) for c in ((x - half * 0.72, 0.20), (x - half + lean * 0.5, 0.20 + (top - 0.2) * 0.52), (x + lean, top),
                                    (x + half + lean * 0.5, 0.20 + (top - 0.2) * 0.52), (x + half * 0.72, 0.20))], fill=255)
        b.line([at(x, 0.22), at(x + lean * 0.5, 0.20 + (top - 0.2) * 0.5), at(x + lean, top - 0.05)], fill=255, width=11)
    u, v = (z - cz) / w * 0.45 + 0.5, 0.95 - (y - y0) / ht * 0.9
    return [map_coordinates(np.asarray(im, np.float32) / 255, [v * q, u * q], order=1, mode="constant") for im in (fig, cut)]


def lay_crown(sd):
    def f(cv):
        from scipy.interpolate import griddata
        su, sv, z, y = FLAP[sd]
        zz, yy = (griddata((su, sv), k, (cv.su, cv.sv), method="linear", fill_value=-9.0) for k in (z, y))
        fig, line = crown_masks(zz, yy)
        near = np.clip(K.blur(fig, cv.ppu * 0.035) * 3.2, 0, 1) * (1 - fig)
        soft = K.blur(fig, max(1.0, cv.ppu * 0.016))
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.02), np.random.default_rng(31))
        cv.img = L.mix(cv.img, "#0D0A0A", near * 0.9)
        cv.img = L.mix(cv.img, "#B08A46", fig * np.clip(0.78 + 0.18 * n, 0, 1))
        cv.img = L.mix(cv.img, GOLD_E, fig * np.clip(soft - np.roll(soft, -max(1, int(cv.ppu * 0.016)), 0), 0, 1) * 1.4)
        cv.img = L.mix(cv.img, "#2A1C0C", line * 0.85)
        cv.hgt = cv.hgt + 1.2 * soft - 0.8 * near - 0.7 * line
        tag(cv, "gold", fig * (1 - line) * 0.8)
    return f


def styles():
    st = B.base_styles(metal=METAL)
    for k in ("pommel", "stirrup", "nail"):
        st[k] = metal(30 + len(k), [], None, 1, 10)
    st["cantle"] = stone(5, [(jag((0.60, 0.05), (0.54, 0.98), 3, 6, 0.05), 0.030), (jag((0.565, 0.45), (0.22, 0.92), 4, 5, 0.05), 0.022), (jag((0.57, 0.55), (0.86, 0.80), 6, 4, 0.05), 0.020)], None, 0.20)
    st["seatrim"] = leather("#5A4A42", 6, layers=[], stitch=False, rub=0.55, rub_col="#A98F78")
    st["bowrim"] = metal(41, [], None, 0, 6, sheen=None)
    st["tread"] = metal(42, [], None, 1, 20, col="#5E4418", sheen=None)
    rub = "#6E5F55"
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#2B2524", 3, layers=[lay_grain(k=0.16, col=rub), lay_crown(sd),
                                                      lay_frame(0.034, "blr", 0.045)], stitch=False, rub=0.30, rub_col=rub)
    for k in range(4):
        st["blade%d" % k] = stone(10 + k, cracked_blade(20 + 7 * k), None, 0.30 + 0.03 * k, True, pale=0.55, dens=1.0, rim=0.055, bevel=dict(width=0.165, seed=10 + k, ring=True, face=0.75), glow=0.42)
    for k in range(3):  # broad flakes, one seam across, a broad gold lip down the lower edge and round the point; each row a step lighter than the one above
        st["mantle%d" % k] = stone(70 + k, [(jag((0.0, 0.30), (1.0, 0.44), 50 + k, 5, 0.035), 0.036)] if k != 1 else [], None, 0.34, False, pale=0.22, glow=0.24,
                                   extra=[lay_root(gain=(1.0, 1.12, 1.34)[k]), lay_lip((0.029, 0.050, 0.088)[k], "lr" if k == 0 else "r", 0.055, 70 + k, tip=0.30 if k else 0.0,
                                                                               **({} if k == 2 else dict(col=LIP_D, shine=0.25))),
                                          lay_chipped((0.055, 0.095, 0.110)[k], 70 + k, *(("#5F6A80", "#363D4C"), ("#7F8BA3", "#454E61"), ("#8E9AB2", "#464F62"))[k], 0.055 + (0.029, 0.050, 0.088)[k] + 0.004, "r")])
    st["bead"] = metal(48, [lay_tag("lip")], None, 0, 3, sheen=None, col=LIP)
    st["rib"] = metal(49, [lay_tag("lip")], None, 0, 3, sheen=None, col=LIP_D)
    st["scute"] = stone(60, [], dict(width=0.032, sides="lr", inset=0.045), 0.26, False, pale=0.2, extra=[lay_root()])
    st["chip"] = stone(17, [], None, 0.12, True)
    st["cap"] = stone(18, [], None, 0.16, False, pale=0.2, extra=[lay_shade(1.3), lay_tag("satin")])
    st["spine"] = leather("#1A1616", 21, layers=[lay_grain(k=0.20, col=rub)], stitch=False, rub=0.22, rub_col=rub)
    st["socket"] = metal(43, [], None, 0, 5, sheen=None)
    st["hip"] = stone(25, [(jag((0.0, 0.62), (1.0, 0.40), 58, 5, 0.04), 0.034)], dict(width=0.045, inset=0.045), 0.30, pale=0.15)
    st["breast"] = stone(26, [(jag((0.36, 0.03), (0.60, 0.97), 12, 7, 0.06), 0.034), (jag((0.46, 0.42), (0.92, 0.66), 5, 4, 0.05), 0.024), (jag((0.52, 0.66), (0.14, 0.86), 6, 4, 0.05), 0.020)], dict(width=0.060, sides="blr", inset=0.045), 0.22)
    st["breastside"] = stone(27, [(jag((0.10, 0.40), (0.92, 0.62), 15, 5, 0.05), 0.024)], dict(width=0.055, sides="blr", inset=0.045), 0.19)
    for k in range(2):
        st["lame%d" % k] = stone(28 + k, [(jag((0.62 - 0.3 * k, 0.05), (0.40 + 0.2 * k, 0.95), 16 + k, 6, 0.05), 0.026), (jag((0.5, 0.5), (0.95 - 0.9 * k, 0.70), 7, 4, 0.05), 0.018)], dict(width=0.055, inset=0.045), 0.19)
    st["torc"] = metal(44, [lay_twist()], None, 0, 4, sheen=None)
    st["knob"] = metal(45, [], None, 0, 4)
    st["front-1"] = stone(31, [], None, 0.13)
    st["front1"] = stone(32, [], None, 0.14)
    st["seam"] = metal(46, [], None, 0, 3, sheen=None, col="#C9962F")
    st["hornring"] = metal(47, [], None, 0, 4, sheen=None)
    st["greave"] = stone(33, [(jag((0.25, 0.05), (0.70, 0.95), 18, 6, 0.04), 0.022)], dict(width=0.050, inset=0.045), 0.14)
    st["gem"] = stone(34, [], None, 0.10)
    return st


def lay_twist(n=9):
    """Two bars wound round each other: slanted grooves round a heavy ring (V runs along it)."""
    def f(cv):
        ph = cv.sv / 0.16 + cv.U * 2
        g = np.abs(np.modf(ph + 50)[0] - 0.5) * 2
        cv.mul(1.15 - 0.80 * np.exp(-((1 - g) / 0.22) ** 2))
        cv.img = L.mix(cv.img, GOLD_E, np.exp(-((g - 0.25) / 0.16) ** 2) * 0.55)
        cv.hgt = cv.hgt + 1.8 * (1 - g ** 2.5)
    return f


# ---------------------------------------------------------------------------------------------------------- the set
class ObsidianDrake(DrakeSet):
    CANTLE = 0.26, 8

    def __init__(self, variant):
        super().__init__()

    # one knapped blade: height along it, half width left and right, the ridges' place and height; rows are never level, so every flake
    # catches the light on its own
    CUTS = ((0.00, 0.66, 0.62), (0.13, 0.96, 0.82), (0.29, 1.00, 1.04), (0.46, 0.70, 0.79), (0.63, 0.41, 0.43), (0.82, 0.16, 0.18), (0.97, 0.025, 0.03))

    def blade(self, name, root, d, face, ln, w, th, bind, part, k=0, bury=0.05, small=False, style=None):
        """A blade of volcanic glass from `root` along d, its broad face toward `face`; w = its half width. Leaf-shaped, askew, each
        facet flat."""
        r = np.random.default_rng(300 + k * 11)
        d = unit(d)
        x = unit(np.cross(d, face))
        n = np.cross(x, d)
        n = n * np.sign(n @ np.asarray(face, float))
        rows = []
        cuts = self.CUTS if not small else self.CUTS[:6:2]
        for i, (h, a, b) in enumerate(cuts):
            j = r.uniform(-0.022, 0.022, 6) * (i > 0)
            m1, m2 = -0.17 + r.uniform(-0.12, 0.08), 0.15 + r.uniform(-0.08, 0.12)
            m1, m2 = m1 * min(1, a * 1.7), m2 * min(1, b * 1.7)  # (the ridges close with the edges: left apart they cut the point off square)
            t = th * max(0.04, 1.0 - 0.16 * h - 0.94 * h * h) * r.uniform(0.85, 1.15)
            c = root + d * (ln * h - bury * (i == 0)) + x * w * 0.10 * math.sin(5 * h + k)
            pt = ((-a, 0), (m1, 1), (m2, 0.80), (b, 0), (m2, -1), (m1, -0.95))
            rows.append([c + x * w * u + n * t * v + d * ln * q for (u, v), q in zip(pt, j)])
        tip = root + d * ln + x * w * ((0.10 if k % 2 else -0.08) if small else 0.10 * math.sin(5 + k))  # (on the line of the blade: a point beside it looks chopped off)
        style = style or ("chip" if small else "blade%d" % (k % 4))
        p = self.st.grid(name, np.array(rows), "obsid", style, bind, part, closed=True, uv="norm", share=style, inside=root + d * ln * 0.4, caps=(None, tip), dens=1.9)
        p.flat = True
        return p

    def socket(self, name, root, d, face, w, th, bind, part, h=0.075, bury=0.05, foot=1.18):
        """The gold setting at a blade's foot."""
        d = unit(d)
        x = unit(np.cross(d, face))
        n = np.cross(x, d)
        rows = []
        for q, k in ((-bury, foot), (h * 0.6, 1.16), (h, 1.02)):
            rows.append([root + d * q + x * (w * u * k) + n * (th * v * k * 1.04 + 0.012 * v) for u, v in ((-0.95, 0), (-0.5, 1), (0.5, 1), (0.95, 0), (0.5, -1), (-0.5, -1))])
        self.st.grid(name, np.array(rows), "goldp", "socket", bind, part, closed=True, uv="norm", share="socket", inside=root + d * h * 0.4, dens=1.0)

    # ------------------------------------------------------------------------------------------------ the ridge
    # place along the spine, height of the blade, its half width, how far it leans back (0 = straight up). Seen from the player's camera each
    # stands clear of the next one: about its own height apart
    RIDGE = (1.97, 1.30, 0.51, 0.28), (2.54, 1.72, 0.56, 0.0), (3.32, 1.36, 0.39, 0.0)
    # from the saddle to the first great blade three scutes lie flat on the strap: (from s, to s, half width, height of the keel). Nothing stands here:
    # Straznik Lasu's cloak hangs into the bare back at s 0.25-0.7, Wladca Nocy's cape lies on it from 0.95 to 1.25
    SCUTES = (0.02, 0.44, 0.23, 0.022), (0.34, 0.80, 0.21, 0.020), (1.42, 1.80, 0.19, 0.045)
    STRAP = 0.04, 3.60  # where the strap that carries them starts and ends

    def ridge(self):
        """Black leather down the spine between the drake's own white spikes, three flat scutes on it, then the three great blades on the tail,
        leaning left and right."""
        st = self.st
        s = np.linspace(*self.STRAP, 40)
        half = np.interp(s, (0.0, 1.2, 2.2, 3.0, 3.60), (0.39, 0.36, 0.29, 0.20, 0.08))
        q = np.linspace(-1, 1, 7)
        from scipy.ndimage import gaussian_filter
        far = np.array([np.linalg.norm(self.tl(x, 0, 0)[0] - self.along(x)[0]) for x in s])
        a, sv = np.degrees(q[None] * (half / far)[:, None]), np.repeat(s[:, None], 7, 1)
        up = 0.054 * (smooth(0.95, 0.80, sv) + smooth(1.30, 1.45, sv)) + 0.010 * smooth(1.5, 1.7, sv)
        drop = self.low(sv, a, 0.0)
        # one soft wave: raised over each spike, but never more than the cape allows
        off = gaussian_filter(np.maximum(-0.014 + up, 0.034 * smooth(0.06, 0.02, drop) - 0.014) - drop, (1.0, 0.8), mode="nearest")
        off = off - 0.050 * smooth(0.55, 0.85, np.abs(q)) * smooth(1.62, 1.45, sv)  # (its edges run down under the gold lip of the plates)
        rows, nn = self.tl(sv, a, off + 0.008 * (np.abs(q) < 0.9))
        b = L.surface_bind(st, self.back, 60)
        st.plate("spinestrap", rows, "hide", "spine", b, "Grzbiet", nn, thick=0.05, sides="tblr", dens=0.9)
        for i, (x, ln, w, lean) in enumerate(self.RIDGE):
            root, _ = self.tl(x, 0, 0.035)
            bb = L.point_bind(st, root - self.along(x)[2] * 0.1, self.back, 60)
            th = 0.17 * w / 0.36 + 0.03
            sd = 1 if i % 2 else -1
            # (they lean so far apart that their points stand clear of the tail on both sides: that is what is seen from 35 studs)
            d, face = unit(V(0, math.cos(lean), math.sin(lean)) + V(sd * 0.78, 0, 0)), V(sd * 0.30, 0.30, 1.0)
            self.blade(f"blade{i}", root, d, face, ln, w, th, bb, "Ostrza", k=i, bury=0.16)
            self.socket(f"socket{i}", root, d, face, w * 0.70, th * 0.88, bb, "Ostrza", h=0.06, bury=0.12)
        for i, (s0, s1, w, keel) in enumerate(self.SCUTES):
            f, q = np.linspace(0, 1, 5)[:, None], np.linspace(-1, 1, 5)[None]
            ss = s0 + (s1 - s0) * f
            half = np.interp(f, (0, 0.3, 0.6, 0.85, 1), (0.85, 1.0, 0.92, 0.50, 0.08)) * w
            sv, a = ss - 0.05 * np.abs(q) * (1 - f), np.degrees(q * half / self.girth_at(ss))
            P0, N = self.tl(sv, a, 0.056 + 0.014 * f + keel * (1 - np.abs(q)) * (0.6 + 0.4 * f) - self.low(sv, a))
            p = st.plate(f"scute{i}", P0[::-1], "obsid", "scute", L.surface_bind(st, self.back, 60), "Grzbiet", N[::-1], thick=0.05, uv="norm", share="scute", dens=1.3)
            p.flat = True

    # the drake's own white spikes that come up through the strap and the edge beside it (their tips in the model): the thin leather cannot swallow them
    # without cutting Wladca Nocy's cape, so a low flat scale of glass lies over each, laid like the scutes
    SPIKES = (-0.265, 3.415, 1.845), (0.14, 3.34, 1.965), (-0.19, 3.06, 2.19), (0.19, 3.02, 2.29)

    def thorns(self):
        for i, tip in enumerate(self.SPIKES):
            tip = V(*tip)
            S, A = np.arange(0.4, 1.8, 0.05)[:, None], np.arange(-40, 41, 4.0)[None]
            q, n = self.tl(S, A)
            n = n.reshape(-1, 3)[np.linalg.norm(q - tip, axis=2).argmin()]
            root, b = tip - n * 0.13, L.point_bind(self.st, tip - n * 0.13, self.back, 12)
            y = self.along(S[np.linalg.norm(q - tip, axis=2).min(1).argmin(), 0])[1]
            y = unit(y - n * (y @ n))
            x = np.cross(n, y)
            kite = (0, 0.30), (0.75, 0.10), (1.0, -0.28), (0.55, -0.72), (0, -0.85), (-0.55, -0.72), (-1.0, -0.28), (-0.75, 0.10)
            rows = [[root + n * h + x * u * 0.150 * k + y * -(v if v < 0.2 else 1.35) * 0.235 * k for u, v in kite] for h, k in ((-0.05, 1.0), (0.055, 0.84), (0.125, 0.30))]
            self.st.grid(f"scutecap{i}", np.array(rows), "obsid", "cap", b, "Grzbiet", closed=True, uv="norm", share="cap", inside=root, caps=(None, root + n * 0.145), dens=0.9).flat = True

    # ------------------------------------------------------------------------------------------------ the sides of the croup
    # the mantle, a folded wing of glass a side: (degrees from the spine at the root, at the point; where the point lies along the spine; half its
    # width in studs; height over the hide at the root, at the point). The first runs along the tail's root, the last hangs down the haunch
    MANTLE = (29, 42, 1.58, 0.285, 0.060, 0.012), (50, 78, 1.13, 0.280, 0.040, 0.060), (72, 96, 0.92, 0.280, 0.030, 0.060)

    SINK, LAP = 0.11, 0.043  # how far the front may go down, how high a lower edge stands over the next plate
    BEADS = 0.019, 0.027, 0.054  # the radius of the gold bead on each plate, from the spine out: only the outline of the croup is bold

    def girth_at(self, s):
        """How far the skin of the back lies from the spine's middle at s: studs across = radians times this."""
        if not hasattr(self, "_far"):
            x = np.linspace(0, 3.6, 25)
            self._far = x, np.array([np.linalg.norm(self.tl(np.full(5, v), (-60, -30, 0, 30, 60))[0] - self.along(v)[0], axis=1).mean() for v in x])
        return np.interp(s, *self._far)

    def low(self, s, f, keep=0.02):
        """How far below the smooth hull of `tl` a plate may lie at (s, f) without baring a spike: the hull runs over the tips of the spikes, 0.1-0.27 above
        the hide between them, just where the capes come down."""
        if not hasattr(self, "_low"):
            from scipy.ndimage import gaussian_filter, map_coordinates, minimum_filter
            m = self.st.m
            bv = L.BVHTree.FromPolygons([L.Vector(q) for q in m.pos.tolist()], m.faces.tolist())
            S, A = np.arange(0, 2.41, 0.03), np.arange(-120, 121, 4.0)
            P, N = self.tl(S[:, None], A[None], 0.03)
            d = np.array([[(bv.ray_cast(L.Vector(p.tolist()), L.Vector((-n).tolist()), 0.33)[3] or 0.33) - 0.03 for p, n in zip(a, b)] for a, b in zip(P, N)])
            wide, tight = (minimum_filter(np.maximum(d, -0.04), n, mode="nearest") for n in ((7, 7), (5, 3)))
            wide, tight = (np.minimum(x, gaussian_filter(x, 0.8, mode="nearest")) for x in (wide, tight))
            # (where Wladca Nocy's cape lies on the hide itself it goes down closer round the spikes)
            k = (smooth(0.86, 0.95, S) * smooth(1.40, 1.30, S))[:, None]
            self._low = wide * (1 - k) + tight * k, map_coordinates
        d, at = self._low
        s, f = np.broadcast_arrays(np.asarray(s, float), np.asarray(f, float))
        return smooth(1.75, 1.50, s) * np.maximum(at(d, [np.clip(s, 0, 2.4) / 0.03, (np.clip(f, -120, 120) + 120) / 4], order=1) - keep, -0.035)

    def mantle(self):
        """Three broad plates a side that fan from under the cantle, each lapped over the one below: one shape, dark, with a gold lip down each lower
        edge and a pale point."""
        st = self.st
        f, q = np.linspace(0, 1, 15)[:, None], np.linspace(-1, 1, 7)[None]
        for sd in (-1, 1):
            for k, (a0, a1, s1, w, o0, o1) in enumerate(self.MANTLE):
                r = np.random.default_rng(500 + k)
                half = np.interp(f, (0, 0.2, 0.45, 0.65, 0.80, 0.92, 1.0), (0.82, 0.98, 1.05, 0.93, 0.66, 0.32, 0.04)) * w
                ss = -0.10 + (s1 + 0.10) * f
                mid = a0 + (a1 - a0) * f ** 1.25
                chip = r.uniform(-0.03, 0.02, (15, 7)) * w * (q > 0.9) * (f > 0.1) * (f < 0.95)
                # (across the plate, square to its own middle line, not to the spine)
                far = self.girth_at(ss)
                run = np.gradient(np.radians(mid[:, 0]) * far[:, 0], ss[:, 0])[:, None]
                c = 1 / np.hypot(1, run)
                across = q * half + np.sign(q) * chip
                sv, off = ss - across * run * c, np.radians(mid) * far + across * c
                keel = np.array([0, 0.018, 0.034, 0.058, 0.036, 0.018, 0.0])[None] * (1 - 0.5 * f)
                keel = keel + 0.010 * r.uniform(-1, 1, (15, 7)) * (np.abs(q) < 0.9)
                a = np.degrees(off / self.girth_at(np.clip(sv, 0, None))) * sd
                deep = np.clip(self.low(sv, a, 0.0) - 0.03, 0, 0.016) * smooth(0.75, 0.95, sv) * smooth(1.45, 1.25, sv) * smooth(0.9, 0.0, q)
                drop = self.low(sv, a) * smooth(0.2, -0.8, q) + deep if k == 0 else 0
                # in front, where Straznik Lasu's cloak hangs into the back, all three lie on the hide itself, not on the hull over its spikes
                front = np.clip(self.low(sv, a, 0.035), 0, self.SINK) * smooth(1.05, 0.70, sv)
                lap = self.LAP * (q + 1) * (0.55 + 0.45 * smooth(0.35, 0.75, sv))
                P0, N = self.tl(np.clip(sv, 0, None), a, o0 + (o1 - o0) * f + keel * (1 - 0.5 * smooth(0.9, 0.6, sv)) + lap - np.maximum(drop, front))
                P0[..., 2] += np.minimum(sv, 0)  # (its root runs in under the cantle)
                b = L.surface_bind(st, self.back | self.croup_skin, 160)
                p = st.plate(f"mantle{k}{sd}", P0[::-1], "obsid", "mantle%d" % k, b, "Lupki", N[::-1], thick=0.065, uv="norm", share="mantle%d" % k, dens=1.35)
                p.flat = True
                # the lip itself: a round bead of gold on the lower edge, round the point and up the inner edge as far as that is bare
                rows = (0, 2, 4, 6, 8, 10, 12, 13, 14)
                up = rows[::-1][1:] if k == 0 else (12, 10)
                path = np.array([P0[i, 6] for i in rows] + [P0[i, 0] for i in up]) - np.array([N[i, 6] for i in rows] + [N[i, 0] for i in up]) * np.array([-0.007] * len(rows) + [(-0.014, -0.007, 0.025)[k]] * len(up))[:, None]
                st.tube(f"bead{k}{sd}", path, self.BEADS[k], "goldp", "bead" if k == 2 else "rib", b, "Lupki", sides=4, share="bead" if k == 2 else "rib", dens=0.8)

    # ------------------------------------------------------------------------------------------------ croup
    def hips(self):
        """A plate of glass on each haunch, tucked under the mantle, split once and mended."""
        for sd in (-1, 1):
            p, n = self.tl(0.06, 100 * sd, 0.045)
            b = self.rigid(p, self.croup_skin, 60)
            u = unit(V(0, 1, 0) - n * n[1])
            x = np.cross(u, n)
            back = x * np.sign(x[2])
            y, q = np.array([-0.40, -0.24, 0.0, 0.2, 0.36])[:, None], np.linspace(-1, 1, 7)[None]
            sv = 0.06 + 0.36 * np.sqrt(np.maximum(0.05, 1 - (np.abs(y + 0.02) / 0.46) ** 1.6)) * q
            a = (100 - np.degrees(y / 1.12)) * np.ones_like(q)
            rows, nn = self.tl(np.clip(sv, 0, None), a * sd, 0.050 + 0.03 * (1 - q ** 2) - 0.060 * smooth(-0.05, 0.20, y))  # (it follows the haunch, and its upper half dives under the gold lip of the mantle)
            rows[..., 2] += np.minimum(sv, 0)
            self.st.plate(f"hipplate{sd}", rows, "obsid", "hip", b, "Biodra", nn, thick=0.05, uv="norm", share="hip", dens=1.4)

    # ------------------------------------------------------------------------------------------------ neck and breast
    def torc(self):
        """A heavy twisted torc round the root of the neck, its two knobs over the breast."""
        st = self.st
        f = np.linspace(-164, 164, 25)
        s = 0.31 + 0.03 * np.cos(np.radians(f))
        p, n = self.nk(s, f, 0.095 + 0.055 * np.exp(-((np.abs(f) - 55) / 30) ** 2))
        for _ in range(3):
            p[1:-1] = (p[:-2] + p[2:] + 2 * p[1:-1]) / 4 + n[1:-1] * 0.004
        b = L.surface_bind(st, self.neck_skin, 160)
        t = st.tube("torc", p, 0.082, "goldp", "torc", b, "Obroza", sides=7, dens=0.7)
        t.soft = True
        for sd, i, j in ((-1, 0, 1), (1, -1, -2)):
            d = unit(p[i] - p[j])
            x = unit(np.cross(d, V(0, 1, 0.1)))
            y = np.cross(d, x)
            rows = [[p[i] + d * h + (x * math.cos(a) + y * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 9)[:-1]] for h, r in ((-0.03, 0.085), (0.0, 0.125), (0.09, 0.135), (0.15, 0.085))]
            st.grid(f"torcknob{sd}", np.array(rows), "goldp", "knob", b, "Obroza", closed=True, uv="norm", share="knob", inside=p[i] + d * 0.06, caps=(None, p[i] + d * 0.17))

    def breast(self):
        """Three plates of glass hung from the torc: the great one was split from top to bottom and poured shut."""
        st = self.st
        q = np.linspace(-1, 1, 9)
        for name, a0, a1, y1, y0, off, style in (("lameb1", 22, 62, 3.30, 2.62, 0.055, "breastside"), ("lameb-1", -62, -22, 3.30, 2.62, 0.055, "breastside"), ("lamebreast", -36, 36, 3.42, 2.28, 0.105, "breast")):
            f = np.linspace(0, 1, 5)[:, None]
            mid, half = (a0 + a1) / 2, (a1 - a0) / 2
            shape = (0.62 + 0.55 * f - 0.17 * f ** 2) if style == "breast" else (0.80 + 0.2 * f)
            y = y0 + (y1 - y0) * f + (0.30 if style == "breast" else 0.14) * np.abs(q[None]) ** 1.5 * (1 - f)
            if style == "breast":  # its upper edge dips between the knobs of the torc
                y = y - 0.24 * (1 - np.abs(q[None])) * f ** 2
            P0, N = self.ch(y, mid + q[None] * half * shape, off - 0.05 * f)
            st.plate(name, P0, "obsid", style, self.b_chest, "Napiersnik", N, thick=0.055, sides="blr", uv="norm", share=style, dens=1.4)

    def shoulders(self):
        """Two lapped plates of glass a shoulder, clear of the boots; half with the leg, half with the body."""
        st = self.st
        q = np.linspace(-1, 1, 8)
        for sd in (-1, 1):
            for k, (y1, y0, z0, z1) in enumerate(((3.42, 2.66, -1.98, -1.12), (2.80, 2.16, -1.92, -1.16))):
                f = np.linspace(0, 1, 5)[:, None]
                y = y0 + (y1 - y0) * f + 0.22 * np.abs(q[None]) ** 2 * (1 - f) - 0.16 * np.abs(q[None]) ** 2.2 * f * (k == 0)
                z = (z0 + z1) / 2 + q[None] * (z1 - z0) / 2 * (0.94 + 0.06 * f)
                P0, N = self.sh(sd, y, z, 0.095 - 0.055 * f - 0.030 * k)
                at = P0[2, 4]
                leg, body = self.rigid(at, self.shoulder_skin, 80), self.b_chest(np.repeat(P0[4, 2:6], 1, 0)).mean(0)
                mix = 0.55 - 0.15 * k

                def b(pos, leg=leg, body=body, mix=mix):
                    return leg(pos) * (1 - mix) + body * mix
                st.plate(f"lame{k}{sd}", P0[:, ::-sd], "obsid", "lame%d" % k, b, "Naramienniki", N[:, ::-sd], thick=0.055, sides="tblr", uv="norm", share="lame%d" % k, dens=1.3)

    # ------------------------------------------------------------------------------------------------ head
    def chamfron(self):
        """One plate of glass over the face, split from the brow to the nose; its halves stand a little apart in height, the gold holds them."""
        st, b = self.st, self.b_head
        s = np.linspace(0.12, 0.88, 9)
        wide = np.interp(s, (0.12, 0.3, 0.5, 0.7, 0.88), (30, 44, 40, 44, 26))
        crack = 9 * np.array([0.1, -0.8, 0.5, 1.2, -0.4, 0.7, -0.9, 0.3, 0.0])
        for sd in (-1, 1):
            q = np.linspace(0, 1, 6)
            t = crack[:, None] + (sd * wide - crack)[:, None] * q[None]
            P0, N = self.fc(s[:, None], t, 0.055 + (0.022 if sd > 0 else 0.0) + 0.015 * (1 - q[None]))
            st.plate(f"front{sd}", P0[:, ::sd], "obsid", "front%d" % sd, b, "Naczolek", N[:, ::sd], thick=0.06, uv="norm", dens=1.7).flat = True
        p, _ = self.fc(s, crack, 0.085)
        ends = [self.fc(s[0] - 0.03, crack[0], 0.02)[0], self.fc(s[-1] + 0.03, crack[-1], 0.02)[0]]
        st.tube("seam", np.concatenate([[ends[0]], p, [ends[1]]]), 0.034, "goldp", "seam", b, "Naczolek", sides=5, dens=1.2)

    def horns(self):
        """Two gold rings on each horn and a cap on its tip."""
        st, m, b = self.st, self.st.m, self.b_head
        for sd in (-1, 1):
            p = m.pos[self.main & (m.vgroup == "head") & ((m.pos[:, 0] - self.HEAD) * sd > 0.30) & (m.pos[:, 1] > 5.42) & (m.pos[:, 2] > -2.3)]
            c = p.mean(0)
            ax = np.linalg.svd(p - c, full_matrices=False)[2][0]
            ax = ax * np.sign(ax[1])
            t = (p - c) @ ax
            self.horn_axis = c, ax, t.min(), t.max()

            def cut(h):  # its middle and thickness there: the mean of its outline, spikes at its foot left out
                k = np.abs(t - h) < 0.06
                q = p[k] - (t[k] - h)[:, None] * ax
                o = np.median(q, 0)
                for _ in range(8):
                    d = np.linalg.norm(q - o, axis=1)
                    q1 = q[d < np.percentile(d, 85)]
                    o = (q1.min(0) + q1.max(0)) / 2
                    o = o - ax * ((o - c) @ ax - h)
                return o, float(np.percentile(np.linalg.norm(q1 - o, axis=1), 90)) + 0.012
            x = unit(np.cross(ax, V(0, 0, 1)))
            y = np.cross(ax, x)
            ring = lambda o, r: [o + (x * math.cos(a) + y * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 9)[:-1]]  # noqa: B023,E731
            lo, hi = t.min(), t.max()
            for k, h in enumerate((lo + 0.40 * (hi - lo), lo + 0.56 * (hi - lo))):
                o, r = cut(h)
                print("horn", sd, k, o.round(2), round(r, 3))
                g = np.array([ring(o - ax * 0.045, r * 0.9), ring(o - ax * 0.035, r * 1.12), ring(o + ax * 0.035, r * 1.08), ring(o + ax * 0.045, r * 0.85)])
                st.grid(f"hornring{sd}{k}", g, "goldp", "hornring", b, "Naczolek", closed=True, uv="norm", share="hornring", inside=o)
            (o0, r0), (o1, r1) = cut(hi - 0.26), cut(hi - 0.10)
            g = np.array([ring(o0 - ax * 0.02, r0 * 0.9), ring(o0, r0 * 1.15), ring(o1, r1 * 1.05)])
            st.grid(f"hornringcap{sd}", g, "goldp", "hornring", b, "Naczolek", closed=True, uv="norm", share="hornring", inside=o0, caps=(None, p[t.argmax()] + ax * 0.05))

    # ------------------------------------------------------------------------------------------------ legs
    def greaves(self):
        """Splints of glass on the four shins, held by a gold ring at the ankle."""
        st = self.st
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                t = np.linspace(-0.27, 0.27, 7) + (0.0 if front else 0.0)
                pt = np.clip(np.cos(t * 2 * math.pi), 0, 1)
                rows = np.array([sh.at(h + (0.13 * pt ** 3 if h > 0.7 else 0), t % 1.0, o) for h, o in ((0.20, 0.050), (0.50, 0.050), (0.80, 0.060))])
                c = rows.reshape(-1, 3).mean(0) + V(0, 0, 0.12)
                b = self.rigid(c, skin, 60)
                nn = unit((rows - rows.mean(1, keepdims=True) + V(0, 0, -0.10)) * [1, 0, 1])
                st.plate(f"greave{sd}{front}", rows, "obsid", "greave", b, "Nagolenniki", nn, thick=0.06, uv="norm", share="greave", dens=1.0)
                a = np.linspace(0, 1, 11)[:-1]
                g = np.array([sh.at(h, a, o) for h, o in ((0.13, 0.0), (0.145, 0.055), (0.235, 0.055), (0.25, 0.0))])
                st.grid(f"ringleg{sd}{front}", g, "goldp", "hornring", b, "Nagolenniki", closed=True, uv="norm", share="legring", inside=g.reshape(-1, 3).mean(0))

    def crest(self):
        """Seven short shards along the top of the cantle: the back of a throne."""
        b = self.b_saddle
        ct = self.cantle_top
        for j, i in enumerate((2, 3, 4, 5, 6, 7, 8)):
            e = abs(i - 5)
            p = ct[i]
            d = unit(V((p[0]) * 0.75, 1.0, 0.22))
            self.blade(f"bladet{j}", p + V(0, 0.01, 0), d, V(0, 0.1, 1), 0.22 - 0.028 * e, 0.062, 0.036, b, "Siodlo", k=30 + j, small=True)

    # the strap down the spine is laid between the spikes by hand (`low`): lifted off every one of them it cut the longest cape
    FIRM = ("spinestrap", "scute")

    def signature(self):
        self.ridge()
        self.thorns()
        self.mantle()
        self.hips()
        self.torc()
        self.breast()
        self.shoulders()
        self.chamfron()
        self.horns()
        self.greaves()

    def saddle(self):
        super().saddle()
        for p in self.st.pieces:
            if p.name in ("flap1", "flap-1"):
                g = [(p.row_cum[j][i] - p.row_len[j] / 2, L.G.grid_v(p, j, i) * p.H, *L.br(np.array([tuple(q)]))[0][[2, 1]]) for j, row in enumerate(p.rows) for i, q in enumerate(row)]
                FLAP[int(p.name[4:])] = np.array(g).T
        self.seat_piece = next(p for p in self.st.pieces if p.name == "seat")
        self.rim_from = [L.br(np.array([tuple(sum(r, L.Vector()) / len(r))]))[0] for r in next(p for p in self.st.pieces if p.name == "seatrim").rows]
        self.crest()

    def clear_torc(self, baked, frames, sides=7, most=0.17):
        """Bends the torc outward, in a broad curve, wherever a spike of the neck comes out through it in any pose."""
        names = np.array([p.name for p in self.st.pieces])[baked.piece]
        own = np.nonzero(names == "torc")[0]
        n = (len(own) - 2) // sides
        mid = lambda: baked.rest[own[:n * sides]].reshape(n, sides, 3).mean(1)  # noqa: E731
        c0, tot = mid(), np.zeros(n)
        a, b = self.NECK
        axis = unit(b - a)
        out = unit((c0 - a) - ((c0 - a) @ axis)[:, None] * axis)
        out = unit(out * (out[:, 2:] < 0) + out * [1, 0.6, 0.15] * (out[:, 2:] >= 0))  # (aside, not back into the pommel)
        cl = L.Clash(self.st.m, baked, self.coat)
        keep = names[cl.tri[:, 0]] == "torc"
        cl.tri, cl.part, cl.edge = cl.tri[keep], cl.part[keep], cl.edge[keep]
        base = baked.rest.copy()
        ends = smooth(-1, 5, np.minimum(np.arange(n), n - 1 - np.arange(n)))  # (its two knobs stay on the breast)
        for r in range(5):
            need = np.zeros(n)
            for f in frames:
                for _, d, t, _, _ in cl.find(f):
                    k = [int(np.nonzero(own == v)[0][0]) // sides for v in cl.tri[t]]
                    for i in k:
                        if i < n:
                            need[i] = max(need[i], d + 0.01)
            print("torc", r, round(need.max(), 3), flush=True)
            if need.max() < 0.02:
                break
            wide = np.array([(need * np.exp(-((np.arange(n) - i) / 1.6) ** 2)).max() for i in range(n)])
            tot = np.minimum(tot + wide * 0.8, most)
            sm = np.convolve(np.pad(tot, 1, mode="edge"), (0.2, 0.6, 0.2), "valid") * ends
            baked.rest[own[:n * sides]] = base[own[:n * sides]] + np.repeat(out * sm[:, None], sides, 0)
            baked.rest[own[n * sides]] = base[own[n * sides]] + out[0] * sm[0]
            baked.rest[own[n * sides + 1]] = base[own[n * sides + 1]] + out[-1] * sm[-1]
        for sd, i in ((-1, 0), (1, -1)):
            baked.rest[names == f"torcknob{sd}"] += out[i] * sm[i] if tot.any() else 0
        L.set_points(baked.ob, baked.rest)

    def lift_out(self, baked, frames, on, keep=0.035, most=0.09, rounds=4):
        """Points of the gear `on` that sink into the hide in some pose are moved out until none lies deeper than `keep`."""
        m, own = self.st.m, np.nonzero(on)[0]
        start = baked.rest[own].copy()
        limb = np.isin(np.arange(len(m.pos)), np.unique(m.faces[(m.vgroup[m.faces] == "limb").all(1)]))
        trunk = m.faces[~limb[m.faces].all(1)].tolist()  # (a foreleg that swings past the band is no dent in it)
        rest = L.BVHTree.FromPolygons([L.Vector(x) for x in m.pos.tolist()], m.faces.tolist())
        way = []
        for x in start:
            c = np.array(rest.find_nearest(L.Vector(x))[0])
            r = unit((x - V(CX, self.YC, x[2])) * [1, 1, 0])
            way.append(unit((x - c) * np.sign((x - c) @ r) * 2 + r * np.linalg.norm(x - c)) if np.linalg.norm(x - c) > 1e-4 else r)
        tot = np.zeros(len(own))
        for r in range(rounds):
            need = np.zeros(len(own))
            for f in frames:
                body = m.pos if f is None else L.pose_points(m, f, m.pos, m.W)
                gear = baked.rest[own] if f is None else L.pose_points(m, f, baked.rest[own], baked.W[own])
                bv = L.BVHTree.FromPolygons([L.Vector(x) for x in body.tolist()], trunk)
                for i, x in enumerate(gear):
                    d = bv.find_nearest(L.Vector(x))[3]
                    if d > max(keep, need[i]) and L.parity_inside(bv, L.Vector(x)):
                        need[i] = d
            print("lift", r, round(need.max(), 3), flush=True)
            if need.max() <= keep:
                break
            tot = np.minimum(tot + np.maximum(need - keep * 0.7, 0) * (need > 0), most)
            baked.rest[own] = start + np.array(way) * tot[:, None]
        L.set_points(baked.ob, baked.rest)

    def seat_buckles(self, baked):
        """Each buckle of the girth moves with the band under it, not with the upper arm beside it. (The arms themselves swing across the band in
        frames 4-6 of the gallop, up to 0.3 thick: no place, width, height or weights of the band avoid that, all were tried.)"""
        names = np.array([p.name for p in self.st.pieces])[baked.piece].astype(str)
        band = np.nonzero((names == "girth") & ~baked.turned)[0]
        for n in ("girthb1", "girthb-1"):
            own = np.nonzero(np.char.startswith(names, n))[0]
            near = band[np.argsort(np.linalg.norm(baked.rest[band] - baked.rest[own].mean(0), axis=1))[:6]]
            baked.W[own] = baked.W[near].mean(0)
            w = np.argsort(-baked.W[own[0]])[4:]
            baked.W[np.ix_(own, w)] = 0
            baked.W[own] /= baked.W[own].sum(1, keepdims=True)

    def fitted(self, baked, frames):
        """The flaps end under the seat: wherever the fit lifted their upper part over its edge a black slit stood open above the crown."""
        super().fitted(baked, frames)
        F = [f for _, f in frames]
        self.clear_torc(baked, F)
        # the elbows' spikes come up behind the front of the flaps in the gallop: the flaps give way there
        elbow = self.main & (self.st.m.pos[:, 1] < 2.8) & (self.st.m.pos[:, 2] < -0.3) & (self.st.m.pos[:, 2] > -1.5)
        cl = L.Clash(self.st.m, baked, elbow)
        keep = np.char.startswith(np.array([p.name for p in self.st.pieces])[baked.piece[cl.tri[:, 0]]].astype(str), "flap")
        cl.tri, cl.part, cl.edge = cl.tri[keep], cl.part[keep], cl.edge[keep]
        flat = baked.rest.copy()
        L.settle(cl, F, rounds=5, rigid=("-",), gap=0.012, most=0.12)
        moved = np.nonzero(np.linalg.norm(baked.rest - flat, axis=1) > 1e-4)[0]
        size = np.linalg.norm(baked.rest[moved] - flat[moved], axis=1)
        baked.rest = flat.copy()  # (straight out in one broad swell: moved along the elbow's own normals the corner grew a beak)
        for i in np.unique(baked.piece[moved]):
            v, k = np.nonzero(baked.piece == i)[0], baked.piece[moved] == i
            d = np.linalg.norm(flat[v][:, None] - flat[moved[k]][None], axis=2)
            baked.rest[v, 0] += np.sign(flat[v].mean(0)[0]) * (size[k] * np.exp(-(d / 0.24) ** 2)).max(1)
        names = np.array([p.name for p in self.st.pieces])[baked.piece]
        self.lift_out(baked, F, np.char.startswith(names.astype(str), "girth") & ~baked.turned)
        self.seat_buckles(baked)
        seat = baked.rest[(names == "seat") & ~baked.turned]
        for sd in (-1, 1):
            i = np.nonzero(names == f"flap{sd}")[0]
            q = baked.rest[i]
            d2 = ((q[:, None, [0, 2]] - seat[None][:, :, [0, 2]]) ** 2).sum(2)
            w = 1 / (d2 + 1e-4) ** 2
            top = (w * seat[None, :, 1]).sum(1) / w.sum(1)
            k = smooth(0.20, 0.07, np.sqrt(d2.min(1)))
            q[:, 1] -= np.maximum(q[:, 1] - (top - 0.050), 0) * k
            baked.rest[i] = q
        # the rolled edge follows the seat where the fit left it, and stands proud: it closes the seam
        i, e = np.nonzero(names == "seatrim")[0], self.rim_from
        k = np.nonzero(names == "seat")[0]
        old = np.array([L.br(np.array([tuple(x)]))[0] for r in self.seat_piece.rows for x in r])
        moved = baked.rest[k][:len(old)] - old
        for a in range(len(e)):
            j = i[a * 5:a * 5 + 5]
            n = ((old - e[a]) ** 2).sum(1).argmin()
            baked.rest[j] += moved[n]
            c = baked.rest[j].mean(0)
            baked.rest[j] = c + (baked.rest[j] - c) * 1.45 + V(0.022 * np.sign(c[0] - CX) * (abs(c[0] - CX) > 0.4), -0.004, 0)
        L.set_points(baked.ob, baked.rest)

    # ------------------------------------------------------------------------------------------------ maps
    def maps(self):
        """What the painters tagged, as maps of the atlas: every piece is painted once more, only the tags are kept."""
        sty, out, done = styles(), {}, set()
        for k, p in enumerate(self.st.pieces):
            if p.kind != "grid" or p.rect in done:
                continue
            done.add(p.rect)
            x, y, w, h = [int(q) for q in p.rect]
            cv = P.Canvas(w * 2, h * 2, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None, row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
            P.paint_piece(cv, sty[p.style], p.fold, p.row_v)
            for key in ("glass", "gold", "satin", "bevel", "lip", "crack"):
                if key in cv.__dict__:
                    a = cv.__dict__[key].astype(np.float32).reshape(h, 2, w, 2).mean((1, 3))
                    y0, x0 = max(0, y - 3), max(0, x - 3)  # (with a bleed, like the colour)
                    a = np.pad(a, 3, mode="edge")[y0 - y + 3:, x0 - x + 3:]
                    m = out.setdefault(key, np.zeros((L.ATLAS, L.ATLAS), np.float32))
                    s = m[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                    s[:] = a[:s.shape[0], :s.shape[1]]
        return out

    def finish(self, paths):
        """Glass is smooth and no metal; gold is metal wherever it lies, on leather and in the cracks, too. Writes `_emisja.png`: the cracks of the tail blades
        and the croup, nothing else (without it the black glass is lost at night under a cape)."""
        from PIL import Image
        m = {k: v[..., None] for k, v in self.maps().items()}
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        lum = np.asarray(Image.open(paths[0]).convert("L"), np.float32)[..., None] / 255
        put = lambda a, k, rough, met: a * (1 - k) + np.concatenate([0 * k, rough + 0 * k, met + 0 * k], -1) * k  # noqa: E731
        mr = put(mr, m["glass"], 0.17, 0.0)
        mr = put(mr, m["satin"], 0.40, 0.0)
        mr = put(mr, m["bevel"], 0.48, 0.0)  # (chipped glass is dull: it takes the cool light from all round, a polished edge only mirrors the dark sky)
        mr = put(mr, m["gold"], 0.42 - 0.16 * smooth(0.25, 0.75, lum), 0.92)
        mr = put(mr, m["lip"], 0.46, 0.45)  # (half a metal: pure metal shows the ground and the dark sky at 35 studs, not gold)
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])
        em = m["crack"][..., 0]  # (colour x mask, strength 1)
        Image.fromarray((np.clip(em, 0, 1) * 255 + 0.5).astype(np.uint8), "L").save(paths[0].replace("_atlas", "_emisja"))


NOT_WORN = ("Ostrza", "Strzemiona", "Naczolek", "Obroza", "Biodra", "Nagolenniki", "Wodze", "Lupki")
GAPS = tuple((f"{lab}", y, p, t, o) for lab, y, p, t, o in (("bok", 90, 4, (0, 2.8, -0.5), 2.6), ("drugi bok", 270, 4, (0, 2.8, -0.5), 2.6), ("obroza", 40, 18, (0.3, 3.4, -1.3), 2.6), ("obroza z tylu", 215, 35, (-0.3, 3.6, -1.0), 2.6)))
CLOSE = [("grzbiet od tylu", 172, 30, (0, 2.6, 2.4), 3.4), ("ostrza ze zlotymi peknieciami", 140, 18, (0, 2.6, 2.6), 2.2), ("naczolek", 32, 18, (-0.05, 4.95, -2.5), 2.0),
         ("obroza i piers", 12, 4, (0, 3.2, -1.9), 2.6), ("siodlo i strzemie", 90, 14, (0.6, 3.1, -0.1), 2.6), ("tron siodla", 160, 30, (0, 3.7, 0.7), 2.4),
         ("naramiennik", 70, 8, (0.9, 2.9, -1.4), 2.2), ("biodro", 100, 14, (0.9, 2.9, 1.0), 2.6)]
QUICK = ((90, 5, (0, 3.0, 0.8), 6.6, None), (150, 26, (0, 2.9, 1.2), 5.0, None), (180, 35, (0, 2.9, 1.4), 4.6, None), (105, 14, (0.6, 3.0, 1.1), 3.0, None), (145, 40, (0.3, 3.2, 1.2), 3.0, None),
         (180, 24, (0, 3.4, 0.9), 5.0, "straznik_lasu"), (180, 35, (0, 3.0, 1.4), 5.0, "wladca_nocy"), (158, 35, (0, 3.4, 1.0), 5.6, "tropiciel"))


def game_model():
    """The model that is in the game today, for the before / after board: the file in art/ is already this set."""
    import subprocess
    import tempfile
    out = os.path.join(tempfile.gettempdir(), "drake_obsidian_w_grze.glb")
    with open(out, "wb") as f:
        subprocess.run(["git", "show", "b842a9bd5:art/mounts/gear/gear_mountskin_drake_obsidian.glb"], cwd=os.path.dirname(os.path.abspath(__file__)), stdout=f, check=True)
    return out


if __name__ == "__main__":
    B.run(ObsidianDrake, styles, "gear_mountskin_drake_obsidian", "Obsydianowy Smok", game_model(), "v7", gaps=GAPS, quick=QUICK, close=CLOSE, not_worn=NOT_WORN, beside="nad grzbietem")
