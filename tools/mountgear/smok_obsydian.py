"""Obsydianowy Smok (postac.smok_obsydian, mountskin_drake_obsidian): volcanic royalty for the blue drake. Signature: a ridge of
knapped obsidian blades from the saddle to the tail (three low ones that grow behind the cantle, three great ones on the tail, turned left
and right, each broken once and mended with gold) over slates of the same glass down both sides of the croup. Up close: glassy flakes
against matt black leather, a chamfron of one plate split and mended with gold, a gold torc on the neck, a crown of shards on the flap.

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
            cv.img = L.mix(cv.img, "#C3C9D8", k * 0.88)
            cv.img = L.mix(cv.img, "#6C7388", smooth(rim * 2.6, rim, e) * (1 - k) * (0.55 if ring else 0.25))
        tag(cv, "glass", 1.0)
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


def lay_mend(lines, seed=1):
    """Kintsugi: [(points in fractions of the canvas, half width in studs)]."""
    def f(cv):
        for i, (pts, w) in enumerate(lines):
            pour(cv, dist_line(cv, pts), w, seed + i)
    return f


def lay_frame(width=0.045, sides="tblr", inset=0.04, seed=3):
    """A round gold rim along the edges of an open plate (its first `inset` studs are the turned-in edge)."""
    def f(cv):
        d = [x for s, x in (("b", cv.sv), ("t", cv.H - cv.sv), ("l", cv.half + cv.su), ("r", cv.half - cv.su)) if s in sides]
        d = np.min(d, axis=0)
        pour(cv, np.where(d < inset + width / 2, 0.0, d - inset - width / 2), width / 2, seed)
    return f


def lay_gold():
    def f(cv):
        tag(cv, "gold", 1.0)
    return f


def metal(seed, layers=(), rivets=None, dents=2, wear=10, col=METAL, sheen=("v", 0.62, 0.16, 0.55), **kw):
    return gold(seed, list(layers) + [lay_gold()], rivets, dents, wear, col=col, sheen=sheen, **kw)


def stone(seed, mend=(), frame=None, size=0.17, ring=False, pale=1.0, dens=1.0, extra=(), rim=0.0, turned=0.03):
    lay = [lay_flakes(size, seed, ring, pale, rim, turned)] + ([lay_mend(mend, seed)] if mend else []) + ([lay_frame(**frame)] if frame else []) + list(extra)
    return dict(kind="cloth", col="#101014", weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=lay)


def cracked_blade(seed):
    """A blade that broke once, straight across: one bold seam of gold a face, nothing finer (thin ones melt into crumbs)."""
    r = np.random.default_rng(seed)
    out = []
    for u0 in (0.0, 0.5):
        a, b = r.uniform(0.26, 0.32), r.uniform(0.44, 0.52)
        out.append((jag((u0, a), (u0 + 0.5, b), seed + 1, 4, 0.03), 0.036))
    return out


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
        st["blade%d" % k] = stone(10 + k, cracked_blade(20 + 7 * k), None, 0.30 + 0.03 * k, True, pale=0.45, dens=1.0, rim=0.055)
    for k in range(2):
        st["low%d" % k] = stone(60 + k, [], None, 0.20, True, pale=0.45, rim=0.036)
    for k in range(3):
        st["shard%d" % k] = stone(70 + k, [(jag((0.0, 0.55 - 0.1 * k), (1.0, 0.72), 50 + k, 4, 0.05), 0.024)] if k == 1 else [], None, 0.22, False, pale=0.45, rim=0.020, turned=0.080)
    st["chip"] = stone(17, [], None, 0.12, True)
    st["spine"] = leather("#1A1616", 21, layers=[lay_grain(k=0.20, col=rub), L.lay_stitches((0.085,), seed=6, col="#8C7440"), lay_light_rim(col="#A08A62")], stitch=False, rub=0.22, rub_col=rub)
    st["socket"] = metal(43, [], None, 0, 5, sheen=None)
    st["hipstrap"] = leather("#1E1919", 24, layers=[lay_grain(k=0.18, col=rub), lay_frame(0.030, "lr", 0.05)], stitch=False, rub=0.3, rub_col=rub)
    st["hip"] = stone(25, [(jag((0.10, 0.62), (0.88, 0.36), 9, 6, 0.05), 0.028), (jag((0.46, 0.50), (0.62, 0.95), 4, 4, 0.04), 0.020)], dict(width=0.055, inset=0.045), 0.17)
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
    CUTS = ((0.00, 0.66, 0.62), (0.13, 0.96, 0.82), (0.29, 1.00, 1.04), (0.46, 0.76, 0.86), (0.63, 0.54, 0.55), (0.80, 0.27, 0.30), (0.92, 0.09, 0.11))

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
            t = th * (1.0 - 0.25 * h - 0.58 * h ** 3) * r.uniform(0.85, 1.15)
            c = root + d * (ln * h - bury * (i == 0)) + x * w * 0.10 * math.sin(5 * h + k)
            pt = ((-a, 0), (m1, 1), (m2, 0.80), (b, 0), (m2, -1), (m1, -0.95))
            rows.append([c + x * w * u + n * t * v + d * ln * q for (u, v), q in zip(pt, j)])
        tip = root + d * ln + x * w * (0.10 if k % 2 else -0.08)
        style = style or ("chip" if small else "blade%d" % (k % 4))
        p = self.st.grid(name, np.array(rows), "obsid", style, bind, part, closed=True, uv="norm", share=style, inside=root + d * ln * 0.4, caps=(None, tip), dens=1.9)
        p.flat = True
        return p

    def socket(self, name, root, d, face, w, th, bind, part, h=0.075, bury=0.05):
        """The gold setting at a blade's foot."""
        d = unit(d)
        x = unit(np.cross(d, face))
        n = np.cross(x, d)
        rows = []
        for q, k in ((-bury, 1.18), (h * 0.6, 1.16), (h, 1.02)):
            rows.append([root + d * q + x * (w * u * k) + n * (th * v * k * 1.04 + 0.012 * v) for u, v in ((-0.95, 0), (-0.5, 1), (0.5, 1), (0.95, 0), (0.5, -1), (-0.5, -1))])
        self.st.grid(name, np.array(rows), "goldp", "socket", bind, part, closed=True, uv="norm", share="socket", inside=root + d * h * 0.4, dens=1.0)

    # ------------------------------------------------------------------------------------------------ the ridge
    # place along the spine, height of the blade, its half width, how far it leans back (0 = straight up). Seen from the player's camera each
    # stands clear of the next one: about its own height apart
    RIDGE = (1.78, 1.10, 0.45, 0.14), (2.38, 1.44, 0.50, 0.02), (2.98, 1.34, 0.44, 0.02)
    # behind the saddle it is low: Wladca Nocy's cape hangs 0.47 over the spine at s 0.65, 0.27 at 0.8 and lies on the hide itself from 0.95 to 1.25
    LOW = (0.13, 0.31, 0.135, 0.10), (0.36, 0.41, 0.17, 0.10), (0.60, 0.45, 0.200, 0.0)
    STRAP = 0.04, 3.60  # where the strap that carries them starts and ends

    def ridge(self):
        """Black leather down the spine, over the drake's own white spikes. Blades from the saddle on: three low ones that grow toward the
        tail, a flat stretch where the longest cape lies, then three great ones on the tail, leaning left and right."""
        st = self.st
        s = np.linspace(*self.STRAP, 26)
        half = np.interp(s, (0.0, 1.2, 2.2, 3.0, 3.60), (0.20, 0.19, 0.20, 0.17, 0.08))
        q = np.linspace(-1, 1, 5)
        mid = np.array([self.tl(x, 0, 0)[0] for x in s])
        rows, nn = [], []
        for x, w, m in zip(s, half, mid):
            r = np.linalg.norm(m - self.along(x)[0])
            low = 0.021 * float(smooth(0.72, 0.90, x) * smooth(1.5, 1.3, x))
            p, n = self.tl(np.full(5, x), np.degrees(q * w / r), 0.030 - low + (0.015 - low * 0.6) * (np.abs(q) < 0.9))
            rows.append(p)
            nn.append(n)
        rows, nn = np.array(rows), np.array(nn)
        b = L.surface_bind(st, self.back, 60)
        st.plate("spinestrap", rows, "hide", "spine", b, "Grzbiet", nn, thick=0.07, sides="tblr", dens=0.9)
        for i, (x, ln, w, lean) in enumerate(self.RIDGE):
            root, _ = self.tl(x, 0, 0.035)
            bb = L.point_bind(st, root - self.along(x)[2] * 0.1, self.back, 60)
            th = 0.17 * w / 0.36 + 0.03
            sd = 1 if i % 2 else -1
            # (they lean so far apart that their points stand clear of the tail on both sides: that is what is seen from 35 studs)
            d, face = unit(V(0, math.cos(lean), math.sin(lean)) + V(sd * 0.62, 0, 0)), V(sd * 0.30, 0.30, 1.0)
            self.blade(f"blade{i}", root, d, face, ln, w, th, bb, "Ostrza", k=i, bury=0.16)
            self.socket(f"socket{i}", root, d, face, w * 0.70, th * 0.88, bb, "Ostrza", h=0.06, bury=0.12)
        for i, (x, ln, w, lean) in enumerate(self.LOW):
            root, _ = self.tl(x, 0, 0.030)
            bb = L.point_bind(st, root - self.along(x)[2] * 0.1, self.back, 60)
            d, face = unit(V((1 if i % 2 else -1) * 0.36, math.cos(lean), math.sin(lean))), V(0, 0.35, 1.0)
            self.blade(f"bladelow{i}", root, d, face, ln, w, 0.05 + 0.24 * w, bb, "Ostrza", k=40 + i, bury=0.10, style="low%d" % (i % 2))

    # ------------------------------------------------------------------------------------------------ the sides of the croup
    SHARDS = ((0.075, 0.125, 0.50, 0.088), (0.24, 0.125, 0.52, 0.095), (0.41, 0.125, 0.53, 0.105), (0.575, 0.135, 0.51, 0.090)), \
             ((0.155, 0.43, 0.70, 0.095), (0.325, 0.44, 0.73, 0.105), (0.50, 0.44, 0.72, 0.100))

    def shards(self):
        """Knapped plates down both sides of the croup, lapped like slates in two rows, each its own shape: points down, the row above over the
        row below. (rows of: v along the back, t from the spine to its point, half its width in v)"""
        st = self.st
        for sd in (-1, 1):
            for k, row in reversed(list(enumerate(self.SHARDS))):
                for j, (v, t0, t1, w) in enumerate(row):
                    r = np.random.default_rng(500 + 10 * k + j)
                    f = np.linspace(0, 1, 6)[:, None]
                    q = np.linspace(-1, 1, 5)[None]
                    half = np.interp(f, (0, 0.2, 0.45, 0.68, 0.86, 1.0), (0.78, 1.0, 1.06, 0.88, 0.50, 0.12)) * w
                    jit = r.uniform(-0.10, 0.10, (6, 5)) * w * (np.abs(q) > 0.9)
                    vv = v + q * half + jit + 0.10 * f ** 1.4 * (0.6 + 0.4 * j)  # (their points sweep back toward the tail)
                    tt = (t0 + (t1 - t0) * f) * np.ones_like(q)
                    ridge = np.array([0.0, 0.035, 0.055, 0.028, 0.0])[None] * (1 - 0.4 * f)
                    P0, N = self.cr(np.clip(vv, 0, 1), tt * sd, 0.055 + 0.065 * f + 0.045 * (1 - k) + ridge + 0.012 * (j % 2))
                    b = self.rigid(P0[2, 2], self.croup_skin, 80)
                    style = "shard%d" % ((j + 2 * k) % 3)
                    p = st.plate(f"shard{k}{j}{sd}", P0[::-1, ::sd], "obsid", style, b, "Lupki", N[::-1, ::sd], thick=0.075, uv="norm", share=style, dens=1.3)
                    p.flat = True
            # beside the root of the tail, where the longest cape lies on the spine: two flat ones a side, low down
            for j, (s0, w, t1) in enumerate(((0.92, 0.155, 92), (1.24, 0.150, 88))):
                f = np.linspace(0, 1, 6)[:, None]
                q = np.linspace(-1, 1, 5)[None]
                half = np.interp(f, (0, 0.2, 0.45, 0.68, 0.86, 1.0), (0.78, 1.0, 1.06, 0.88, 0.50, 0.12)) * w
                P0, N = self.tl(s0 + q * half + 0.20 * f ** 1.4, (34 + (t1 - 34) * f) * sd, 0.025 + 0.055 * f + np.array([0.0, 0.03, 0.045, 0.02, 0.0])[None] * f + 0.012 * j)
                p = st.plate(f"shardt{j}{sd}", P0[::-1, ::sd], "obsid", "shard%d" % (2 * j), L.point_bind(st, P0[2, 2], self.back | self.croup_skin, 80), "Lupki", N[::-1, ::sd], thick=0.07, uv="norm",
                             share="shard%d" % (2 * j), dens=1.3)
                p.flat = True

    # ------------------------------------------------------------------------------------------------ croup
    def hipstraps(self):
        """What holds the hip plates: a gold-edged strap a side, out from under the cantle."""
        for sd in (-1, 1):
            v = np.linspace(-0.02, 0.36, 5)
            t = 0.50 + 0.10 * np.linspace(0, 1, 5)
            P0, N = self.cr(np.clip(v, 0, 1)[:, None], (t[:, None] + np.array([-0.075, -0.03, 0.03, 0.075])[None]) * sd, 0.045)
            P0[0] -= N[0] * 0.05
            self.st.plate(f"hipstrap{sd}", P0[:, ::-sd], "hide", "hipstrap", self.b_croup, "Paski", N[:, ::-sd], thick=0.05, sides="lr", share="hipstrap", dens=1.0)

    def hips(self):
        """A plate of glass on each haunch with three blades that stand out past any cape."""
        for sd in (-1, 1):
            p, n = self.cr(0.40, 0.60 * sd, 0.05)
            b = self.rigid(p, self.croup_skin, 60)
            u = unit(V(0, 1, 0) - n * n[1])
            x = np.cross(u, n)  # (+ = toward the head on one side, the tail on the other)
            back = x * np.sign(x[2])
            q = np.linspace(-1, 1, 7)
            rows = []
            for y in (-0.42, -0.22, 0.0, 0.2, 0.36):
                half = 0.34 * math.sqrt(max(0.05, 1 - (abs(y + 0.02) / 0.46) ** 1.6))
                r = [p + u * y + back * half * e - n * (0.55 * (half * e) ** 2 + 0.35 * y ** 2) + n * 0.06 for e in q]
                rows.append(r)
            rows = np.array(rows)
            nn = L.grid_normals(rows, n)
            self.st.plate(f"hipplate{sd}", rows[:, ::int(np.sign((np.cross(back, u) @ n)) or 1)], "obsid", "hip", b, "Biodra", nn, thick=0.05, uv="norm", share="hip", dens=1.4)
            for j, (a, h, ln, d) in enumerate(((0.02, 0.13, 0.74, (0.80, 0.36, 0.45)), (0.05, -0.10, 0.62, (0.86, 0.02, 0.48)))):
                root = p + back * a + u * h + n * 0.06
                d = unit(V(*d) * [sd, 1, 1])
                face = V(0.0, 0.45, 1.0)
                w, th = 0.04 + 0.27 * ln, 0.05 + 0.12 * ln
                self.blade(f"bladeh{sd}{j}", root, d, face, ln, w, th, b, "Ostrza", k=j + (sd > 0))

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

    def signature(self):
        self.ridge()
        self.shards()
        self.hipstraps()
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
            for key in ("glass", "gold"):
                if key in cv.__dict__:
                    a = cv.__dict__[key].astype(np.float32).reshape(h, 2, w, 2).mean((1, 3))
                    y0, x0 = max(0, y - 3), max(0, x - 3)  # (with a bleed, like the colour)
                    a = np.pad(a, 3, mode="edge")[y0 - y + 3:, x0 - x + 3:]
                    m = out.setdefault(key, np.zeros((L.ATLAS, L.ATLAS), np.float32))
                    s = m[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                    s[:] = a[:s.shape[0], :s.shape[1]]
        return out

    def finish(self, paths):
        """Glass is smooth and no metal; gold is metal wherever it lies, on leather and in the cracks, too."""
        from PIL import Image
        m = {k: v[..., None] for k, v in self.maps().items()}
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        lum = np.asarray(Image.open(paths[0]).convert("L"), np.float32)[..., None] / 255
        put = lambda a, k, rough, met: a * (1 - k) + np.concatenate([0 * k, rough + 0 * k, met + 0 * k], -1) * k  # noqa: E731
        mr = put(mr, m["glass"], 0.17, 0.0)
        mr = put(mr, m["gold"], 0.42 - 0.16 * smooth(0.25, 0.75, lum), 0.92)
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])


NOT_WORN = ("Ostrza", "Strzemiona", "Naczolek", "Obroza", "Biodra", "Nagolenniki", "Wodze", "Lupki")
GAPS = tuple((f"{lab}", y, p, t, o) for lab, y, p, t, o in (("bok", 90, 4, (0, 2.8, -0.5), 2.6), ("drugi bok", 270, 4, (0, 2.8, -0.5), 2.6), ("obroza", 40, 18, (0.3, 3.4, -1.3), 2.6), ("obroza z tylu", 215, 35, (-0.3, 3.6, -1.0), 2.6)))
CLOSE = [("grzbiet od tylu", 172, 30, (0, 2.6, 2.4), 3.4), ("ostrza ze zlotymi peknieciami", 140, 18, (0, 2.6, 2.6), 2.2), ("naczolek", 32, 18, (-0.05, 4.95, -2.5), 2.0),
         ("obroza i piers", 12, 4, (0, 3.2, -1.9), 2.6), ("siodlo i strzemie", 90, 14, (0.6, 3.1, -0.1), 2.6), ("tron siodla", 160, 30, (0, 3.7, 0.7), 2.4),
         ("naramiennik", 70, 8, (0.9, 2.9, -1.4), 2.2), ("biodro", 120, 16, (0.9, 2.9, 1.2), 2.4)]
QUICK = ((90, 5, (0, 3.0, 0.8), 6.6, None), (150, 26, (0, 2.9, 1.2), 5.6, None), (180, 35, (0, 2.9, 1.4), 4.6, None), (90, 12, (0.6, 3.1, 0.0), 2.4, None), (270, 12, (-0.6, 3.1, 0.0), 2.4, None),
         (270, 8, (-0.6, 2.8, -0.4), 2.6, None), (40, 25, (0.5, 3.5, -1.0), 1.8, None), (120, 25, (0.3, 3.4, 1.2), 3.0, None),
         (180, 35, (0, 3.0, 1.4), 5.0, "wladca_nocy"), (215, 35, (-0.3, 3.6, -1.0), 2.6, None), (30, 30, (0, 3.6, -1.0), 2.6, None))

if __name__ == "__main__":
    B.run(ObsidianDrake, styles, "gear_mountskin_drake_obsidian", "Obsydianowy Smok", "art/mounts/gear/gear_mountskin_drake_obsidian.glb", "v3", gaps=GAPS, quick=QUICK, close=CLOSE, not_worn=NOT_WORN, beside="nad grzbietem")
