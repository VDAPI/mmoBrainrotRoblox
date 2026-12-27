"""Popiol Azgora (postac.lew_popiol, mountskin_cinder): armour that cooled out of Azgor's fire. Signature: two great swept-back horns
that rise past the rider's head and a mantle of a few large slabs of cooling lava over the croup, the fire standing in the gaps between
them. Up close: chipped basalt, seams of ember under every shoulder plate, horned chanfron, slabs on the knees and on all
four paws, a scorched saddle with iron rivets.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I lew_popiol.py --variant v3 --out DIR [--only sheet,close,...] [--fast]

v1a = lyre horns, slabs like a jigsaw; v1b = bull horns, a river of fire down the spine with ribs; v2 = the river's slabs with horns between the two;
v3 = the same shapes, calmer stone, wider and longer fire on the horns, fewer cracks on chest and greaves.
Saddle, girth, stirrups come from lew_baza.py, the fit of shoulders and girth from lew_slonce.py. `crust` is the tool of this set: a slab of any
outline laid on any surface, its picture seen from above, so cracks and chips keep their true shape. The gaps are real: they show a bed
(`lava`) that lies under the slabs and goes with the same skin. Fire is orange to yellow on black stone, never red beside brown: it must not read as flesh.
The emissive map (`_emisja.png`) holds the bed, the feet of the slabs, the cracks; by day the colour alone carries them."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import lew_baza as B  # noqa: E402
import lew_board  # noqa: E402
import warg_cien  # noqa: E402,F401  (its exporter writes the emissive map into the GLB)
import warg_kosc  # noqa: E402,F401  (turns on pictures seen from above, `disc_uv`)
from warg_cien import tag  # noqa: E402
from lew_baza import CX, P, K, leather  # noqa: E402
from lew_pustynny import DesertLion  # noqa: E402
from lew_slonce import SunLion  # noqa: E402
from lew_wojna import WarLion  # noqa: E402

ASH, STONE, COAL, SOOT, CHIP = "#7D7770", "#55514C", "#2C2A29", "#151314", "#A9A198"
CALM = 0.32  # how much of the difference between pale and dark patches of the stone is left; only broken edges are pale
HOT, CORE, DEEP = "#F86C12", "#FFB648", "#B8440A"
IRON, IRON_E = "#3A3A3D", "#A3A29F"
BURNT, BURNT_D, SINGE = "#33251D", "#1E1714", "#7A5A40"

for _s, _p in (("basalt", (0.86, 0.0, 0.0, 0.0)), ("lava", (0.80, 0.0, 0.0, 0.0)), ("blackiron", (0.56, 0.55, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p


# ---------------------------------------------------------------------------------------------------------- painters
def noise(cv, size, seed):
    return P.value_noise(cv.h, cv.w, max(2, cv.ppu * size), np.random.default_rng(seed))


def lay_stone(seed=1, pale=1.0, facet=0.26):
    """Basalt under ash: broad broken faces, each with its own tone, a thin pale ridge here and there, pits of gas, ash in clouds."""
    def f(cv):
        n, q, g = noise(cv, 0.34, seed), noise(cv, 0.09, seed + 1), noise(cv, 0.025, seed + 2)
        x, y = cv.su / facet + 0.28 * n, cv.sv / facet + 0.28 * noise(cv, 0.3, seed + 3)
        gx, gy = np.floor(x), np.floor(y)
        d1, d2, tone = np.full(x.shape, 9.0), np.full(x.shape, 9.0), np.zeros(x.shape)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                a, b = gx + i, gy + j
                h = lambda k: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + k * 74.7 + seed * 3.1) * 43758.5))[0]  # noqa: B023,E731
                d = np.hypot(x - a - h(1), y - b - h(2))
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                tone, d1 = np.where(near, h(3), tone), np.where(near, d, d1)
        k = np.clip(0.42 + 0.30 * n + 0.55 * (tone - 0.5) + 0.10 * q, 0, 1) * pale
        cv.img = L.mix(np.broadcast_to(P.hexf(COAL), cv.img.shape).astype(np.float32), STONE, smooth(0.05, 0.45, k))
        cv.img = L.mix(cv.img, ASH, smooth(0.40, 0.80, k))
        calm = 0.45 * P.hexf(COAL) + 0.55 * P.hexf(STONE)  # the faces stay near one dark tone: strong pale patches on black read as camouflage
        cv.img = (calm + (cv.img - calm) * CALM).astype(np.float32)
        edge = np.exp(-((d2 - d1) / 0.05) ** 2)
        cv.img = L.mix(cv.img, CHIP, 0.20 * pale * edge * smooth(-0.1, 0.5, q))
        cv.mul(1 + 0.07 * g)
        pit = smooth(0.62, 0.80, noise(cv, 0.035, seed + 5) + 0.25 * q)
        cv.img = L.mix(cv.img, SOOT, 0.30 * pit)
        cv.hgt = 0.32 * tone - 0.25 * edge - 0.45 * pit + 0.10 * g
    return f


def fire(cv, k, heat, glow=1.0):
    """Molten colour where k; heat 0 (dark orange) .. 1 (yellow)."""
    c = L.mix(np.broadcast_to(P.hexf(DEEP), cv.img.shape).astype(np.float32), HOT, smooth(0.0, 0.40, heat))
    c = L.mix(c, CORE, 0.80 * smooth(0.62, 1.0, heat))
    cv.img = (cv.img * (1 - k[..., None]) + c * k[..., None]).astype(np.float32)
    if glow:
        tag(cv, "em", k * glow * (0.62 + 0.38 * smooth(0.0, 0.6, heat)))


def line_d(x, y, pts):
    """Distance to a broken line and how far along it (0..1)."""
    pts = np.asarray(pts, float)
    ln = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s0, best, at = np.concatenate([[0], np.cumsum(ln)]), np.full(x.shape, 9.0), np.zeros(x.shape)
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        t = np.clip(((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / max(1e-9, ln[i] ** 2), 0, 1)
        d = np.hypot(x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1]))
        near = d < best
        best, at = np.where(near, d, best), np.where(near, (s0[i] + t * ln[i]) / s0[-1], at)
    return best, at


def crack(cv, x, y, pts, w, glow=0.9, seed=1, taper=0.80, cool=0.6):
    """One deep crack, widest at its first point: glassy black lips, fire inside. w = half width in studs, `taper` and `cool` = how much of the
    width and of the heat is gone at its end."""
    d, s = line_d(x, y, pts)
    q = noise(cv, 0.05, seed + 60)
    ww = np.maximum(w * (1 - taper * s) * (1 + 0.30 * min(1.0, 0.045 / w) * q), 0.004)
    cv.img = L.mix(cv.img, SOOT, 0.92 * smooth(ww * 1.0 + 0.055, ww * 0.9, d))
    fire(cv, smooth(ww, ww * 0.55, d), 1.05 * (1 - cool * s) - 0.45 * d / ww, glow)
    cv.hgt = cv.hgt - 1.6 * smooth(ww + 0.03, ww * 0.5, d)


def jag(a, b, n, seed, amp=0.10):
    """A broken line from a to b."""
    r = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    s = np.array([-d[1], d[0]])
    return [a + d * t + s * (amp * r.uniform(-1, 1) if 0 < t < 1 else 0) for t in np.linspace(0, 1, n)]


def poly_d(x, y, poly):
    """Signed distance to a polygon, > 0 inside."""
    d, _ = line_d(x, y, np.vstack([poly, poly[:1]]))
    ins = np.zeros(x.shape, bool)
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        ins ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return np.where(ins, d, -d)


SLABS = {}  # style -> how `lay_slab` paints it: the outline and the cracks in the slab's own studs, seed, paleness, hot foot


def lay_slab(poly, cracks, seed, pale, foot, wall):
    """A cooled slab from above: ash-grey middle, dark toward its edge, a chipped lip, and beyond the lip its broken side, which goes from
    black to fire at the foot."""
    def f(cv):
        x, y = cv.su, cv.sv - cv.H / 2
        lay_stone(seed, pale)(cv)
        n, q = noise(cv, 0.12, seed + 7), noise(cv, 0.04, seed + 8)
        d = poly_d(x, y, poly)
        # the edge cooled first: a dark band with a broken inner border of its own, no soft shade (that made cushions of the slabs)
        cv.img = L.mix(cv.img, COAL, 0.42 * smooth(0.012, -0.012, d - 0.13 - 0.10 * n - 0.03 * q))
        cv.hgt = cv.hgt + 0.22 * smooth(-0.012, 0.012, d - 0.13 - 0.10 * n - 0.03 * q)
        for i, (pts, w) in enumerate(cracks):
            crack(cv, x, y, pts, w, 0.95 * (foot > 0), seed + i)
        lip = smooth(0.042, 0.026, d) * smooth(-0.012, 0.008, d) * np.clip(0.50 + 0.9 * n + 0.4 * q, 0, 0.85)
        cv.img = L.mix(cv.img, CHIP, lip)
        side = smooth(0.0, -0.014, d)
        cv.img = L.mix(cv.img, SOOT, 0.94 * side)
        if foot:
            h = np.clip(-d / wall, 0, 1.3)
            fire(cv, side * smooth(0.45, 0.80, h + 0.14 * n), 0.15 + 0.55 * smooth(0.6, 1.1, h), foot)
        cv.hgt = cv.hgt * (1 - side) + 0.7 * smooth(0.0, 0.05, d)
    return f


def lay_lava(cool=0.10, seed=3, sides=True, glow=0.95, top=0.0):
    """The bed under the slabs: fire with dark skins floating on it, going out toward the free edges."""
    def f(cv):
        n, q = noise(cv, 0.20, seed), noise(cv, 0.06, seed + 1)
        cv.img = np.broadcast_to(P.hexf(COAL), cv.img.shape).astype(np.float32).copy()
        d = cv.sv if not sides else np.minimum(cv.sv, cv.W / 2 - np.abs(cv.su))
        if top:
            d = np.minimum(d, cv.H - cv.sv + cool - top)
        k = smooth(cool, cool + 0.09, d + 0.05 * n)
        skin = smooth(0.50, 0.68, q * 0.6 + n * 0.6)
        fire(cv, k * (1 - 0.80 * skin), np.clip(0.42 + 0.45 * n + 0.18 * q, 0, 1), glow)
    return f


def lay_seam(near, far, seed=1, glow=0.9):
    """Fire that stands under the edge of the plate above: a band `near`..`far` studs from the plate's upper edge, ragged below."""
    def f(cv):
        n, q = noise(cv, 0.16, seed + 20), noise(cv, 0.05, seed + 21)
        d = cv.H - cv.sv
        w = noise(cv, 0.30, seed + 22)
        lo = far * (0.82 + 0.18 * smooth(-0.45, 0.35, w)) + 0.035 * n + 0.02 * q  # (it burns in places, not in one even stripe)
        cv.img = L.mix(cv.img, SOOT, 0.92 * smooth(lo + 0.13, lo, d))
        fire(cv, smooth(lo, lo - 0.018, d), 0.55 - 0.55 * smooth(lo - 0.16, lo, d), glow)
        cv.hgt = cv.hgt - 0.9 * smooth(lo + 0.03, lo - 0.03, d)
    return f


def lay_broken(start=0.10, sides=True, foot=0.0, w=0.055):
    """The lower edge of a plate: its thickness first (`start` studs of the canvas, black, fire on it when `foot`), then a chipped pale
    lip, then coal."""
    def f(cv):
        n, q = noise(cv, 0.12, 31), noise(cv, 0.04, 32)
        x = cv.sv - start
        if sides and not cv.closed:
            x = np.minimum(x, cv.edge - start)
        cv.img = L.mix(cv.img, COAL, 0.42 * smooth(0.24, 0.05, x + 0.06 * n))
        cv.img = L.mix(cv.img, CHIP, smooth(w, w * 0.6, x + 0.02 * n) * np.clip(0.55 + 0.9 * n + 0.3 * q, 0.05, 0.9))
        side = smooth(0.004, -0.010, x)
        cv.img = L.mix(cv.img, SOOT, 0.92 * side)
        if foot:
            fire(cv, smooth(start * 0.55, start * 0.2, cv.sv) * side, np.full(cv.U.shape, 0.4), foot)
        cv.hgt = cv.hgt * (1 - side) + 0.5 * smooth(0.0, 0.04, x)
    return f


def lay_cracks(lines, glow=0.9, seed=1):
    """Cracks on an ordinary canvas: [(points in fractions: x -1..1, y 0..1, half width in studs)]."""
    def f(cv):
        for i, (pts, w) in enumerate(lines):
            crack(cv, cv.su, cv.sv, [(a * cv.W / 2, b * cv.H) for a, b in pts], w, glow, seed + i)
    return f


def stone(seed, layers=(), pale=1.0, facet=0.26, dens=1.0):
    return dict(kind="cloth", col=STONE, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=[lay_stone(seed, pale, facet)] + list(layers))


def lay_horn():
    """A horn (V 0 the root, U round it, U 0.5 its outer side): coal with rings of growth worn pale, a crack of fire that climbs
    its outer side from the root to three quarters (with a long cape at night the horns carry the whole look), a grey worn point."""
    def f(cv):
        n, q = (0.7 * (a + a[:, ::-1]) for a in (noise(cv, 0.14, 5), noise(cv, 0.04, 6)))  # (both halves alike, so that the seam closes)
        r = cv.V * 15 + 0.25 * n
        t = np.modf(r)[0]
        cv.img = np.broadcast_to(P.hexf("#3B3836"), cv.img.shape).astype(np.float32) * (1 + 0.10 * q)[..., None]
        cv.img = L.mix(cv.img, SOOT, 0.75 * smooth(0.30, 0.0, t) * smooth(0.95, 0.75, cv.V))
        cv.img = L.mix(cv.img, ASH, 0.75 * np.exp(-((t - 0.62) / 0.22) ** 2) * smooth(0.98, 0.7, cv.V) * np.clip(0.55 + 0.6 * n, 0, 1))
        cv.img = L.mix(cv.img, CHIP, 0.80 * smooth(0.66, 0.92, cv.V + 0.04 * n))
        cv.hgt = 0.9 * np.sin(np.pi * t) ** 0.7
        x = (cv.U - 0.5) * 0.62
        for side, end, w, taper in ((0.0, 0.78, 0.090, 0.58), (0.235, 0.40, 0.050, 0.80), (-0.235, 0.56, 0.050, 0.80)):
            pts = jag((side, 0.0), (side * 0.7, end * 2.6), 9, 40 + int(side * 100), 0.022)
            if not side:  # where the horn rises, its fire turns to the back, toward the player's camera
                pts = [q + np.array([0.095 * smooth(0.40, 0.65, q[1] / (end * 2.6)), 0]) for q in pts]
            crack(cv, x, cv.V * 2.6, pts, w, 1.0, 9, taper, 0.35)
        fire(cv, smooth(0.045, 0.015, cv.V + 0.012 * n), np.full(cv.U.shape, 0.55), 0.8)
    return f


def lay_iron(seed=1):
    """Black forged iron, its edges rubbed."""
    def f(cv):
        n, q = noise(cv, 0.12, seed), noise(cv, 0.04, seed + 1)
        cv.img = np.broadcast_to(P.hexf(IRON), cv.img.shape).astype(np.float32) * (1 + 0.14 * n + 0.06 * q)[..., None]
        cv.img = L.mix(cv.img, "#5A4030", 0.30 * smooth(0.35, 0.9, n))
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge if not cv.closed else 9.0)
        cv.img = L.mix(cv.img, IRON_E, 0.65 * smooth(0.034, 0.016, d) * np.clip(0.55 + 0.7 * n, 0.05, 1))
        cv.hgt = 0.25 * n
    return f


def lay_rivets(offset, step, where="bottom", r=0.026, seed=1):
    """Round iron nails along an edge."""
    def f(cv):
        g = np.random.default_rng(seed)
        y = {"bottom": cv.sv, "top": cv.H - cv.sv}[where]
        n = max(2, int(round((cv.W - 0.14) / step)))
        for i in range(n):
            at = -cv.W / 2 + 0.07 + (i + 0.5) * (cv.W - 0.14) / n + g.uniform(-0.008, 0.008)
            d = np.hypot(cv.su - at, y - offset)
            cv.img = L.mix(cv.img, SOOT, 0.8 * np.exp(-((d - r - 0.004) / 0.010) ** 2))
            m = smooth(r, r - 0.006, d)
            cv.img = L.mix(cv.img, "#6E6D6C", m)
            cv.img = L.mix(cv.img, "#D2CEC6", 0.9 * m * np.exp(-(np.hypot(cv.su - at + r * 0.25, y - offset - r * 0.3) / (r * 0.45)) ** 2))
            cv.hgt = cv.hgt + 1.3 * m
            tag(cv, "iron", m)
    return f


def lay_scorched(up=0.34, seed=4, edges=False):
    """Leather that stood too close: charred black toward the free edge with a singed brown border, fine crazing in the char."""
    def f(cv):
        n, q = noise(cv, 0.14, seed), noise(cv, 0.04, seed + 1)
        d = np.minimum(cv.sv, cv.W / 2 - np.abs(cv.su)) if edges else cv.sv
        s = d + 0.10 * n + 0.04 * q - up
        cv.img = L.mix(cv.img, SINGE, 0.55 * np.exp(-((s - 0.015) / 0.030) ** 2))
        k = smooth(0.0, -0.05, s)
        cv.img = L.mix(cv.img, "#1A1615", 0.90 * k)
        cv.img = L.mix(cv.img, "#5F5751", 0.40 * k * smooth(0.35, 0.65, q))
    return f


CREST = ([(0.44, 0.02), (0.56, 0.02), (0.72, 0.22), (0.68, 0.40), (0.60, 0.30), (0.56, 0.56), (0.47, 0.72), (0.47, 0.46), (0.38, 0.34), (0.33, 0.46), (0.27, 0.26)],
         [(0.24, 0.20), (0.06, 0.34), (0.00, 0.62), (0.10, 0.98), (0.12, 0.66), (0.20, 0.48), (0.31, 0.50)],
         [(0.76, 0.20), (0.94, 0.34), (1.00, 0.62), (0.90, 0.98), (0.88, 0.66), (0.80, 0.48), (0.69, 0.50)])


def crest_fig(d, at):
    """Azgor's brand: a flame between two horns."""
    for p in CREST:
        d.polygon([at(x, y) for x, y in p], fill=255)


def crest_cut(d, at):
    w = max(1, int(0.022 * at.s))
    d.line([at(x, y) for x, y in ((0.50, 0.06), (0.54, 0.22), (0.49, 0.36), (0.51, 0.52))], fill=255, width=w)


def styles():
    st = B.base_styles()
    for k, (poly, cracks, seed, pale, foot, wall) in SLABS.items():
        st[k] = stone(seed, [])
        st[k]["layers"] = [lay_slab(poly, cracks, seed, pale, foot, wall)]
    st["bed"] = dict(kind="cloth", col=COAL, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_lava(0.13, 3)])
    st["chestbed"] = dict(st["bed"], layers=[lay_lava(0.13, 6, top=0.05)])
    st["horn"] = dict(st["bed"], layers=[lay_horn()])
    st["socket"] = stone(61, [lay_broken(0.0, False)], 0.85, 0.12)
    for k in range(4):
        st["pauld%d" % k] = stone(40 + k, ([lay_seam(0.10, (0, 0.21, 0.255, 0.245)[k], k)] if k else [
            lay_cracks([(jag((-0.35, 0.16), (0.22, 0.86), 6, 4, 0.10), 0.050), (jag((0.02, 0.50), (0.62, 0.42), 4, 8, 0.10), 0.034)], seed=3)]) + [lay_broken(0.11, True, 0.0)], 1.0)
    st["face"] = stone(53, [lay_cracks([(jag((0.05, 0.98), (-0.10, 0.18), 7, 5, 0.03), 0.040), (jag((0.02, 0.70), (0.52, 0.80), 4, 6, 0.12), 0.026)], seed=5), lay_broken(0.055)], 0.95, 0.16)
    st["greave"] = stone(54, [lay_cracks([(jag((0.03, 0.92), (-0.06, 0.20), 6, 9, 0.05), 0.056)], seed=7), lay_broken(0.115, False)], 0.95, 0.20)
    iron = dict(kind="cloth", col=IRON, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, layers=[lay_iron(2)])
    st["cantle"] = stone(18, [lay_cracks([(jag((-0.18, 0.98), (0.10, 0.25), 6, 14, 0.06), 0.045), (jag((-0.03, 0.62), (0.48, 0.50), 4, 15, 0.10), 0.030)], seed=9)], 0.9, 0.20)
    st["pommel"] = dict(iron, layers=[lay_iron(5), lay_rivets(0.07, 0.10, "top", 0.018)])
    st["stirrup"], st["tread"], st["nail"], st["boss"] = iron, iron, iron, dict(iron, layers=[lay_iron(6)])
    st["stud"] = st["boss"]
    st["seat"] = leather(BURNT, 1, layers=[B.lay_pads()], rub=0.42, rub_col="#755A45")
    st["padded"] = leather(BURNT, 2, layers=[B.lay_quilt()], rub_col="#755A45")
    st["bowrim"] = leather(BURNT_D, 7, layers=[B.lay_bow_rim()], stitch=False, rub=0.0)
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#3B2A20", 3, layers=[
            B.lay_tooled(-sd, crest_fig, crest_cut, box=(-0.36, 0.12, 0.24, 0.84), raised="#8A6446", ground="#17110E"), lay_scorched(0.17, 5, True), lay_rivets(0.085, 0.16, seed=3)], stitch=False, rub=0.30)
    st["fender"] = leather("#3B2A20", 16, layers=[lay_scorched(0.09, 6, True), lay_rivets(0.10, 0.13, seed=4, r=0.020)], stitch=False, rub=0.35, rub_col="#755A45")
    st["apron"] = leather(BURNT_D, 18, rub=0.35, rub_col="#6A5140", stitch=False, layers=[L.lay_stitches((0.085,), col="#6E5A46", seed=11)])
    st["girth"] = leather(BURNT_D, 14, rub=0.25, stitch=False, layers=[B.lay_band()])
    st["harness"] = leather(BURNT_D, 17, rub=0.30, rub_col="#6A5140", stitch=False, layers=[L.lay_stitches((0.05,), col="#6E5A46", seed=10)])
    st["strap"] = leather(BURNT_D, 4, rub=0.30, rub_col="#6A5140")
    st["stirrupstrap"] = leather("#4A3224", 15, rub=0.45, rub_col="#8A6A4E", stitch=False, layers=[L.lay_stitches((0.026,), ends=False, col="#8E765A", seed=8), B.lay_holes()])
    st["rug"] = leather("#2A201B", 9, stitch=False, rub=0.15, layers=[lay_scorched(0.20, 7)])
    st["skirt"] = leather(BURNT, 12, stitch=False, rub=0.20, rub_col="#6A5140", layers=[lay_scorched(0.22, 8, True)])
    st["lappet"] = leather("#2A201B", 13, stitch=False, rub=0.15, layers=[lay_scorched(0.14, 9)])
    return st


# ---------------------------------------------------------------------------------------------------------- outlines
def simplified(ring, eps):
    """The corners of a closed outline (Douglas-Peucker from its two farthest points)."""
    i = int(np.argmax(np.linalg.norm(ring - ring.mean(0), axis=1)))
    ring = np.roll(ring, -i, 0)
    k = int(np.argmax(np.linalg.norm(ring - ring[0], axis=1)))

    def cut(p):
        if len(p) < 3:
            return [p[0]]
        d = line_d(p[:, 0], p[:, 1], p[[0, -1]])[0]
        m = int(d.argmax())
        return cut(p[:m + 1]) + cut(p[m:]) if d[m] > eps else [p[0]]
    return np.array(cut(ring[:k + 1]) + cut(np.vstack([ring[k:], ring[:1]])))


def chipped(poly, n, seed, chip=0.045):
    """n points round an outline: its corners stay (a little blunted), the runs between them wander inward."""
    r = np.random.default_rng(seed)
    ln = np.linalg.norm(np.roll(poly, -1, 0) - poly, axis=1)
    per = np.maximum(1, np.round(ln / ln.sum() * n)).astype(int)
    while per.sum() != n:
        per[np.argmax(per) if per.sum() > n else np.argmax(ln / per)] += -1 if per.sum() > n else 1
    c, out = poly.mean(0), []
    for a, b, m in zip(poly, np.roll(poly, -1, 0), per):
        for k in range(m):
            q = a + (b - a) * (k + (0.18 * r.uniform(-1, 1) if k else 0)) / m
            out.append(q + (c - q) / np.linalg.norm(c - q) * (r.uniform(0.0, chip) if k else 0.35 * chip))
    return np.array(out)


# ---------------------------------------------------------------------------------------------------------- the set
class CinderLion(WarLion):
    def __init__(self, variant):
        super().__init__(variant)
        self.river, self.bull = variant != "v1a", variant == "v1b"
        SLABS.clear()

    def crust(self, name, poly, surf, bind, part, base=0.045, th=0.15, seed=1, cracks=(), pale=1.0, foot=0.75, n=16, tilt=(0, 0), chip=0.045, dens=1.1, flare=0.03, share=None):
        """One slab. poly: its outline in the surface's own flat studs; surf(x, y, off) -> points (and lays them on the animal).
        Rows: the foot of its broken side, its lip, a bevel, the ash-grey face. tilt: how it leans, height per stud along x and y."""
        poly = chipped(np.asarray(poly, float), n, seed, chip)
        c = poly.mean(0)
        o = poly - c
        r = np.linalg.norm(o, axis=1, keepdims=True)
        rng = np.random.default_rng(seed + 9)
        wall = 0.085  # (how wide its side is on the picture)
        lean = lambda q: th + q @ np.asarray(tilt, float)  # noqa: E731
        inn = lambda d: o * (1 - np.minimum(d / r, 0.75))  # noqa: E731
        rings = [(o * (1 + flare / r), np.full(n, base - 0.02), o * (1 + wall / r)), (o, base + lean(o) - 0.030 + rng.uniform(-0.012, 0.012, n), o)]
        for d, up in ((0.075, 0.004), (0.24, 0.028)):
            q = inn(d)
            rings.append((q, base + lean(q) + up + rng.uniform(-0.008, 0.008, n) * (d > 0.1), q))
        rings.append((o * 0, np.full(n, base + th + 0.036), o * 0))
        pts = np.array([surf(q[:, 0] + c[0], q[:, 1] + c[1], h) for q, h, _ in rings])
        half = np.abs(o).max(0) + wall + 0.03  # (of the picture, both ways)
        inside = pts[0].mean(0) * 2 - pts[-1, 0]
        style = share or name
        if style not in SLABS:
            SLABS[style] = (o, [([np.asarray(p) - c for p in q], w) for q, w in cracks], seed, pale, foot, wall)
        p = self.st.grid(name, pts, "basalt", style, bind, part, closed=True, uv="norm", inside=inside - (pts[-1, 0] - pts[0].mean(0)) * 6, dens=dens, share=share)
        p.disc = [[(float(a / half[0]), float(b / half[1])) for a, b in q] for _, _, q in rings]
        p.W, p.H = 2 * float(half[0]), 2 * float(half[1])
        p.flat = True
        p.turned = np.arange(len(rings) * n) < n  # its foot stands in the coat on purpose
        return p

    # ------------------------------------------------------------------------------------------------ the mantle
    def crupper(self):
        """A scorched skirt, on it the bed of fire, on that a few great slabs with the gaps left open."""
        st = self.st
        nv, t = 11, np.linspace(-1, 1, 25)
        r = np.random.default_rng(5)
        cut = lambda t, k=1.0: 0.24 * k * np.exp(-(t / 0.22) ** 2)  # noqa: E731  (round the root of the tail)

        def sheet(name, slot, style, wide, off, v1, thick, rag, dens, v0=0.0):
            rows, nn = [], []
            for a in np.linspace(1, 0, nv):
                vv = np.clip(a * (v1 + rag * r.uniform(-1, 1, 25) * (a == 1) - cut(t) * smooth(0.5, 1, a)), v0, 1)
                ww = wide(a) * (1 + 0.5 * rag * r.uniform(-1, 1) * (np.abs(t) == 1))
                p, n = self.cr(vv, t * ww, off)
                rows.append(p)
                nn.append(n)
            return st.plate(name, np.array(rows), slot, style, self.b_croup, "Zad", np.array(nn), thick=thick, sides="blr", uv="norm", dens=dens)
        sheet("skirt", "hide", "skirt", lambda a: 1.02 - 0.05 * a, 0.026, 1.0, 0.05, 0.05, 0.75)
        sheet("bed", "lava", "bed", lambda a: 0.955 - 0.05 * a, 0.050, 0.955, 0.03, 0.03, 0.75, 0.09).no_ao = True
        self.slabs()

    # where the slabs sit (`cr`: v, t of the seed), the river's four a side and the jigsaw of v1a
    RIVER = ((0.34, 0.27), (0.27, 0.74), (0.84, 0.42), (0.66, 0.80))
    JIGSAW = ((0.12, 0.02), (0.62, -0.05), (0.20, 0.50), (0.72, 0.46), (0.52, 0.86), (0.25, -0.55), (0.80, -0.50), (0.50, -0.84))

    def slabs(self):
        """The mantle: every slab is the part of the croup nearer to its seed than to any other, less half the gap. It is drawn on the plane that
        touches the croup at the seed and laid down along that plane's normal, so nothing of its picture is stretched."""
        vv, tt = np.linspace(0, 1, 41), np.linspace(-1, 1, 61)
        G, N = self.cr(vv[:, None], tt[None], 0.0)
        idx = np.arange(41 * 61).reshape(41, 61)
        F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
        bv = L.BVHTree.FromPolygons(G.reshape(-1, 3).tolist(), F.tolist())
        P0, N0 = G.reshape(-1, 3), unit(N.reshape(-1, 3))
        VT = np.stack(np.broadcast_arrays(vv[:, None], tt[None]), -1).reshape(-1, 2)
        if self.river:
            r = np.random.default_rng(12)
            seeds = [(v + r.uniform(-0.035, 0.035), s * (t + r.uniform(-0.025, 0.025))) for s in (1, -1) for v, t in self.RIVER]
        else:
            seeds = self.JIGSAW
        S = np.array([self.cr(v, t, 0.0)[0] for v, t in seeds])
        side = np.array([np.sign(t) for _, t in seeds])

        def gap(i, j):
            if self.river:
                return 0.10 if side[i] != side[j] else (0.0 if (i % 4 < 2) != (j % 4 < 2) else 0.085)  # (over the bend of the rump the lips part by themselves, 0.15 more)
            return 0.15 + 0.05 * ((i * 7 + j * 7) % 3 - 1)
        for i, (s, (v, t)) in enumerate(zip(S, seeds)):
            n = unit(self.cr(v, t, 0.0)[1])
            y = unit(V(0, -1, 0.3) - n * (V(0, -1, 0.3) @ n))  # down the croup
            x = np.cross(y, n)

            def lay(a, b, off=0.0, full=False):
                """Plane to croup: along n, or to the nearest point where the croup turns away."""
                p = s + x * a + y * b  # noqa: B023
                hit = bv.ray_cast(L.Vector(p + n * 0.8), L.Vector(-n), 2.2)  # noqa: B023
                if hit[0] is None:
                    hit = bv.find_nearest(L.Vector(p))
                q, f = np.array(hit[0]), F[hit[2]]
                w = 1 / (np.linalg.norm(P0[f] - q, axis=1) + 1e-4)
                w /= w.sum()
                m = unit(w @ N0[f])
                return (q + m * off, w @ VT[f]) if full else q + m * off

            def free(a, b):
                q, (v1, t1) = lay(a, b, 0.0, True)
                if v1 > 0.965 or v1 < 0.015 or abs(t1) > 0.965 or (v1 < 0.07 and abs(t1) > 0.35) or (v1 > 0.74 - 0.10 and abs(q[0] - CX) < 0.17 + 0.10 * smooth(0.7, 1.0, v1)):
                    return False
                for j, o in enumerate(S):
                    if j != i:  # noqa: B023
                        m = s - o  # noqa: B023
                        if (q - (s + o) / 2) @ unit(m) < gap(i, j) / 2:  # noqa: B023
                            return False
                return True
            ring = []
            for a in np.linspace(0, 2 * math.pi, 73)[:-1]:
                h = np.arange(0.06, 1.0, 0.01)
                far = next((q for q in h if not free(q * math.cos(a), q * math.sin(a))), 1.0) - 0.01
                ring.append((far * math.cos(a), far * math.sin(a)))
            poly = simplified(np.array(ring), 0.035)
            rng = np.random.default_rng(60 + i)
            start = poly[np.argmin(np.linalg.norm(poly - rng.uniform(-0.6, 0.6, 2), axis=1))]
            tip = start + (poly.mean(0) - start) * 1.45
            cr = [(jag(start, tip, 6, 70 + i, 0.09), 0.050)] if i in (3, 6) else []
            surf = lambda a, b, off: np.array([lay(p, q, o) for p, q, o in zip(a, b, np.broadcast_to(off, np.shape(a)))])  # noqa: B023,E731
            self.crust(f"bossslab{i}", poly, surf, self.b_croup, "Plyty", 0.055, 0.12 + 0.025 * rng.uniform(-1, 1), 60 + i, cr, 1.18, 0.65,
                       tilt=(rng.uniform(-0.05, 0.05), rng.uniform(-0.03, 0.05)), n=18, dens=1.2, chip=0.030, flare=0.015)

    # ------------------------------------------------------------------------------------------------ chanfron and horns
    LYRE = ((0.31, 4.60, -2.62), (0.62, 5.08, -2.72), (1.16, 5.48, -2.50), (1.60, 5.94, -2.04), (1.70, 6.44, -1.55), (1.56, 6.90, -1.16))
    BULL = ((0.31, 4.60, -2.62), (0.80, 4.95, -2.76), (1.42, 5.12, -2.50), (1.84, 5.52, -2.00), (1.94, 6.08, -1.55), (1.76, 6.66, -1.30))
    SWEPT = ((0.31, 4.60, -2.62), (0.76, 5.00, -2.76), (1.32, 5.24, -2.52), (1.72, 5.66, -2.04), (1.84, 6.24, -1.54), (1.68, 6.92, -1.20))  # v2: between the two
    HORN_R = 0.265

    def horns(self):
        from scipy.interpolate import CubicSpline
        b = self.b_head
        for sd in (-1, 1):
            c = np.array(self.BULL if self.bull else self.SWEPT if self.river else self.LYRE)
            c = c * [sd, 1, 1] + V(CX, 0, 0)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
            sp = CubicSpline(s / s[-1], c)
            u = np.array([0.0, 0.06, 0.13, 0.20, 0.28, 0.36, 0.44, 0.52, 0.60, 0.68, 0.76, 0.84, 0.91, 0.96, 1.0])
            rad = self.HORN_R * (1 - u) ** 0.55 * (1 - 0.18 * u) + 0.012
            rows, mid = [], sp(u)
            for i, (p, q) in enumerate(zip(mid, u)):
                d = unit(sp(q, 1))
                out = V(sd, 0.10, 0.75)  # its outer side, toward the player's camera: the seam of the canvas lies opposite
                x = unit(out - d * (out @ d))
                y = np.cross(d, x) * sd
                k = 1 + 0.07 * (-1) ** i * (i < 12)  # rings of growth
                rows.append([p + (x * -math.cos(a) * 1.0 + y * math.sin(a) * 0.80) * rad[i] * k for a in np.linspace(0, 2 * math.pi, 9)[:-1]])
            p = self.st.grid(f"horn{sd}", np.array(rows), "basalt", "horn", b, "Rogi", closed=True, uv="norm", share="horn", inside=None, caps=(None, mid[-1] + unit(sp(1.0, 1)) * 0.02), dens=1.15)
            p.tube_path = [L.vec(q) for q in mid]
            p.soft = True
            # the collar of broken stone it grows out of
            d = unit(sp(0.05, 1))
            x = unit(np.cross(d, V(0, 0, 1)))
            y = np.cross(d, x)
            g = np.random.default_rng(3)
            o = sp(0.03)
            rows = [[o + d * h + (x * math.cos(a) + y * math.sin(a)) * R * g.uniform(0.92, 1.08) for a in np.linspace(0, 2 * math.pi, 9)[:-1]] for h, R in ((-0.16, 0.32), (0.05, 0.355), (0.14, 0.31), (0.10, 0.22))]
            self.st.grid(f"socket{sd}", np.array(rows), "basalt", "socket", b, "Naczolek", closed=True, uv="norm", share="socket", inside=o, dens=0.9).flat = True

    def mask(self):
        """The veteran's browband and cheek straps in stone, a crack of fire down the nose, two horns out of its corners, a ridge between them."""
        super().mask()
        self.drop("spikem")
        for p in self.st.pieces:
            if p.part == "Maska":
                p.part = "Naczolek"
            if p.name == "mask":
                p.flat = True
        self.horns()
        surf = lambda x, y, off: self.fc(0.80 + y / 0.95, x / 0.55, off)[0]  # noqa: E731
        poly = [(-0.17, -0.13), (0.0, -0.21), (0.17, -0.13), (0.15, 0.08), (0.0, 0.15), (-0.15, 0.08)]
        self.crust("brow", poly, surf, self.b_head, "Naczolek", 0.055, 0.12, 21, [], 1.1, 0.6, n=9, chip=0.02, dens=1.1)

    # ------------------------------------------------------------------------------------------------ shoulders, chest, legs
    def pauldrons(self):
        """Four plates of crust a shoulder, broken off below, each with fire under the edge of the one above it."""
        SunLion.pauldrons(self)
        r = np.random.default_rng(17)
        for p in self.st.pieces:
            if p.name.startswith("lame"):
                p.flat, k = True, int(p.name[4])
                sd = -1 if p.name.endswith("-1") else 1
                R, C = len(p.rows), len(p.rows[0])
                rag = np.array([0.0, 0.085, 0.0, 0.055, 0.0, 0.10, 0.02, 0.07, 0.0, 0.05, 0.0])[::1 if k % 2 else -1]
                for j in range(1, 4):  # the free edge (the rolled rim of the sun set beaten flat, broken into teeth of all sizes)
                    for i in range(1, C - 1):
                        p.rows[j][i].z += rag[i] * (1.0 - 0.25 * (j - 1)) + r.uniform(-0.008, 0.008)
                for i in range(C):
                    p.rows[0][i].z += rag[i]
                for j in range(4, R):
                    for i in range(1, C - 1):
                        p.rows[j][i].x += sd * r.uniform(-0.012, 0.012)

    def breast(self):
        """Three slabs on a bed of fire under the beard of the mane; one crack, the gaps are the drawing."""
        SunLion.breast(self)
        self.drop("disc")
        bed = next(p for p in self.st.pieces if p.name == "breastplate")
        bed.slot, bed.style, bed.uvmode, bed.no_ao = "lava", "chestbed", "norm", True
        bed.measure()
        rows = np.array([[(v.x, v.z, -v.y) for v in row] for row in bed.rows[1:-1]])[:, 1:-1]
        w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows[1], axis=0), axis=1))])
        w -= w[-1] / 2
        nn = L.grid_normals(rows, V(0, 0, -1))

        def surf(x, y, off):
            from scipy.interpolate import RegularGridInterpolator
            u = np.interp(x, w, np.linspace(0, 1, rows.shape[1]))
            v = np.clip(y, 0, 1)
            ax = (np.linspace(0, 1, rows.shape[0]), np.linspace(0, 1, rows.shape[1]))
            q = np.stack([v, u], -1)
            return RegularGridInterpolator(ax, rows)(q) + unit(RegularGridInterpolator(ax, nn)(q)) * np.asarray(off)[..., None]
        W = w[-1]
        H = 0.62
        flat = lambda x, y, off: surf(x, y / H, off)  # noqa: E731
        b = self.st.binds[id(bed)]
        for i, (poly, c) in enumerate((
                ([(-W * 0.93, 0.62), (-W * 0.97, 0.36), (-0.52, 0.16), (-0.24, 0.10), (-0.33, 0.64)], []),
                ([(-0.21, 0.62), (-0.11, 0.05), (0.10, 0.03), (0.30, 0.62)], [(jag((0.03, 0.60), (-0.02, 0.20), 5, 4, 0.1), 0.054)]),
                ([(0.42, 0.64), (0.23, 0.10), (0.55, 0.17), (W * 0.97, 0.36), (W * 0.93, 0.62)], []))):
            self.crust(f"chest{i}", poly, flat, b, "Napiersnik", -0.01, 0.10, 80 + i, c, 1.05, 0.7, n=12, chip=0.035, dens=1.0)

    def greaves(self):
        """Greaves of crust on all four legs, a broken slab over each front knee, a slab over the toes of every paw."""
        DesertLion.greaves(self)
        st = self.st
        for sd in (-1, 1):
            for front in (True, False):
                b = next(st.binds[id(p)] for p in st.pieces if p.name == f"greave{sd}{front}")
                sh, _ = self.limb(sd, front)
                if front:
                    surf = lambda x, y, off: sh.at(0.80 + y / 1.12, (x / 2.35) % 1.0, off)  # noqa: B023,E731
                    self.crust(f"knee{sd}", [(-0.30, -0.12), (0.02, -0.26), (0.30, -0.10), (0.25, 0.06), (0.04, 0.13), (-0.25, 0.05)], surf, b, "Nagolenniki", 0.075, 0.09, 90,
                               [(jag((0.02, -0.24), (0.05, 0.05), 5, 6, 0.1), 0.034)], 1.1, 0.6, n=11, chip=0.03, share="kneeslab")
                self.paw(sd, front)
        for p in st.pieces:
            if p.name.startswith("greave"):
                p.flat = True

    PAW = {True: (0.95, -1.90, 0.31, 0.20), False: (1.28, 1.02, 0.25, 0.17)}  # middle x, z; half width, half length

    def paw(self, sd, front):
        m, (x0, z0, hw, hl) = self.st.m, self.PAW[front]
        p = m.pos
        skin = (np.sign(p[:, 0] - CX) == sd) & (p[:, 1] < 0.62) & ((p[:, 2] < 0) == front) & (np.abs(p[:, 0]) > 0.3)
        cx = CX + sd * (x0 - CX)
        x, z = np.linspace(cx - hw * 1.25, cx + hw * 1.25, 13), np.linspace(z0 - hl * 1.4, z0 + hl * 1.4, 11)
        bv = L.BVHTree.FromPolygons(p.tolist(), m.faces[skin[m.faces].all(1)].tolist())
        H = np.full((11, 13), np.nan)
        for i, a in enumerate(z):
            for j, c in enumerate(x):
                hit = bv.ray_cast(L.Vector((c, 1.2, a)), L.Vector((0, -1, 0)), 1.2)
                if hit[0] is not None:
                    H[i, j] = hit[0].y
        H = np.where(np.isnan(H), np.nanpercentile(H, 20), H)
        from scipy.ndimage import gaussian_filter, maximum_filter
        from scipy.interpolate import RegularGridInterpolator
        H = np.minimum(gaussian_filter(maximum_filter(H, 3), 1.0), 0.60)
        h = RegularGridInterpolator((z, x), H, bounds_error=False, fill_value=None)

        def surf(a, c, off):
            X, Z = cx + np.asarray(a), z0 - np.asarray(c)
            n = 0.45 * np.asarray(a) / hw  # it bends down over the sides
            return np.stack([X + n * off, h(np.stack([Z, X], -1)) + off, Z - 0.35 * off], -1)
        # rigid on the skin of the toes: the lion's right front paw is bound half to its hind leg (a fault of the mount's own mesh) and swings off its
        # shin in the trot and the gallop; with these weights the slab at least stays on it
        c = V(cx, float(h([[z0, cx]])[0]), z0)
        poly = [(-hw, -hl * 0.75), (-hw * 0.35, -hl * 1.05), (hw * 0.45, -hl), (hw, -hl * 0.6), (hw * 0.85, hl * 0.55), (hw * 0.10, hl), (-hw * 0.80, hl * 0.60)]
        self.crust(f"paw{sd}{front}", poly, surf, self.rigid(c, skin, 14), "Lapy", 0.02, 0.10, 95 + front, [(jag((0.02, hl * 0.9), (-0.04, -hl * 0.5), 4, 7, 0.1), 0.030)], 1.1, 0.5,
                   n=11, chip=0.03, dens=0.9, share=f"paw{front}")

    # ------------------------------------------------------------------------------------------------ the rest
    def fitted(self, baked, frames):
        SunLion.fitted(self, baked, frames)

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
            for key in ("em", "iron"):
                if key in cv.__dict__:
                    a = cv.__dict__[key].astype(np.float32).reshape(h, 2, w, 2).mean((1, 3))
                    y0, x0 = max(0, y - 3), max(0, x - 3)  # (with a bleed, like the colour)
                    a = np.pad(a, 3, mode="edge")[y0 - y + 3:, x0 - x + 3:]
                    m = out.setdefault(key, np.zeros((L.ATLAS, L.ATLAS), np.float32))
                    s = m[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                    s[:] = a[:s.shape[0], :s.shape[1]]
        return out

    GLOW = 0.85  # the strongest value of the emissive mask

    def finish(self, paths):
        """Iron nails get their metal; writes `_emisja.png`, the emissive mask (colour x mask, strength 1)."""
        from PIL import Image
        m = self.maps()
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        k = m["iron"][..., None]
        mr = mr * (1 - k) + np.array([0, 0.45, 0.70], np.float32) * k
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])
        Image.fromarray((np.clip(m["em"] * self.GLOW, 0, 1) * 255 + 0.5).astype(np.uint8), "L").save(paths[0].replace("_atlas", "_emisja"))

    def signature(self):
        self.crupper()
        self.mask()
        self.pauldrons()
        self.breast()
        self.greaves()

    def build(self):
        st = SunLion.build(self)
        for p in st.pieces:
            if p.slot in ("ivory",):
                p.slot = "basalt"
            elif p.slot in ("sungold", "brassp", "nail", "warsteel"):
                p.slot = "blackiron"
            if p.style in ("face", "cantle", "greave"):
                p.slot = "basalt"
            if p.name.startswith("rug"):
                p.slot = "hide"
                for row in p.rows:  # its lower front corner is cut back, as on the war set: the elbow came out through it in the gallop
                    for q in row:
                        q.y -= 0.22 * smooth(0.0, -0.30, -q.y) * smooth(2.75, 2.60, q.z)
        return st


CLOSE = [("plyty na zadzie", 165, 32, (0.08, 3.0, 1.3), 3.0), ("plyty z boku", 110, 18, (0.6, 2.9, 1.1), 2.8), ("rogi i naczolek", 28, 14, (0.08, 5.3, -2.1), 4.2), ("rogi od tylu", 170, 24, (0.08, 5.4, -1.8), 4.6),
         ("naramiennik", 75, 10, (1.0, 2.8, -1.5), 2.3), ("siodlo i strzemie", 90, 14, (0.6, 3.5, 0.2), 2.8), ("napiersnik", 10, 4, (0.08, 2.5, -2.4), 2.4), ("nagolennik i lapa", 45, 16, (0.9, 0.75, -1.7), 2.0)]
QUICK = ((180, 35, (0, 3.6, 0.6), 6.4, None), (145, 24, (0.05, 3.2, 0.0), 7.6, None), (38, 14, (0.05, 3.2, 0.0), 7.6, None), (90, 5, (0, 3.2, 0.0), 7.6, None), (170, 32, (0.08, 3.0, 1.3), 3.0, None), (180, 30, (0, 4.4, 0.4), 7.4, "zelazny_lord"))


def game_model():
    """The model that is in the game today, for the before / after board: the file in art/ is already this set."""
    import subprocess
    import tempfile
    out = os.path.join(tempfile.gettempdir(), "mountskin_cinder_w_grze.glb")
    with open(out, "wb") as f:
        subprocess.run(["git", "show", "cc3929bbb:art/mounts/gear/gear_mountskin_cinder.glb"], cwd=os.path.dirname(os.path.abspath(__file__)), stdout=f, check=True)
    return out


if __name__ == "__main__":
    lew_board.rays_clear.__defaults__ = ("Rogi",)
    lew_board.NOT_WORN += ("Rogi", "Lapy")
    B.run(CinderLion, styles, "gear_mountskin_cinder", "Popiol Azgora", game_model(), "v3", icon=8.0, icon_mid=(0.05, 3.3, 0.0), mid=(0.05, 3.2, 0.0), wide=7.8, close=CLOSE, quick=QUICK, beside="nad plytami i przy rogach")
