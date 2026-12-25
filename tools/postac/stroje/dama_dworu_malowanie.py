"""The painter of "Dama Dworu" (postac.dama_dworu): the house's mountain rose (eight petals round a garnet, as on the Nobleman's
lace and chain), the brocades, the enamel girdle. The cloths and trims shared with him come from szlachcic.py: one house, one
palette."""

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402,F401,I001
import numpy as np  # noqa: E402

import szlachcic as S  # noqa: E402
import uczen_akademii as U  # noqa: E402
from uczen_akademii import P  # noqa: E402

EMERALD, EMERALD_D, EMERALD_L, SILK, SILK_D = S.PALS["szmaragd"]
SILK, SILK_D, SILK_L = "#D9BE88", "#9C7B48", "#EBD9B0"
GARNET, GARNET_D, GARNET_L = "#8A2F28", "#4E1A19", "#B9503F"
LAWN, LAWN_D = "#DDD2BA", "#9F9176"
GOLD, GOLD_L, GOLD_D = S.GOLD, S.GOLD_L, S.GOLD_D
INK = "#1B2520"
S.PALS["dama"] = (EMERALD, EMERALD_D, EMERALD_L, SILK, SILK_D)
S.DYE = "dama"


def grey(k):
    return "#%02x%02x%02x" % ((max(0, min(255, int(k))),) * 3)


def dye(col):
    """A grey in place of the emerald (the dye mask is the difference of two paintings); None: the emerald again."""
    if col is None:
        S.PALS["dama"] = (EMERALD, EMERALD_D, EMERALD_L, SILK, SILK_D)
    else:
        v = int(col[1:3], 16)
        S.PALS["dama"] = (col, grey(v * 0.62), grey(v * 1.45), SILK, SILK_D)


def pal():
    m, d, l_, s, sd = S.PALS["dama"]
    return {"main": m, "main_d": d, "main_l": l_, "M": m, "MD": d, "ML": l_, "S": s, "SD": sd, "thread": GOLD_L, "acc": GARNET, "acc_d": GARNET_D, "acc_l": GARNET_L}


def c8(c, k=1.0):
    return P.rgb8(np.clip(P.hexf(c) * k, 0, 1))


# ---------------------------------------------------------------------------------------------------------------
# the rose


def petal(x, y, r0, r1, half, a, notch=0.10, n=9):
    """A heart-shaped petal between the radii r0 and r1 along the angle a."""
    pts = []
    for k in range(n):
        q = k / (n - 1) * 2 - 1
        e = r1 * (1 - notch * max(0.0, 1 - abs(q) / 0.35) - 0.16 * abs(q) ** 3)
        pts.append((e, a + half * q))
    pts = [(r0, a + half * 0.55)] + pts[::-1] + [(r0, a - half * 0.55)]
    return [(x + math.cos(t) * r, y + math.sin(t) * r) for r, t in pts]


def rose(d, x, y, r, petals, inner, line, vein, core=GARNET, bold=1.0):
    """Eight petals, eight smaller ones between them, sepals, a garnet in a pearled ring."""
    for k in range(8):  # the sepals look out between the petals
        a = math.pi / 8 + k * math.pi / 4
        d.polygon([(x + math.cos(a + s) * r * m, y + math.sin(a + s) * r * m) for s, m in ((-0.10, 0.70), (0.0, 1.08), (0.10, 0.70))], fill=c8(line))
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 2
        d.polygon(petal(x, y, r * 0.30, r * 1.0, 0.405, a), fill=c8(line))
        d.polygon(petal(x, y, r * 0.34, r * (1.0 - 0.055 * bold), 0.405 - 0.055 * bold, a), fill=c8(petals))
        for s in (-0.5, 0.0, 0.5):
            d.line([(x + math.cos(a + 0.24 * s * m) * r * m, y + math.sin(a + 0.24 * s * m) * r * m) for m in (0.45, 0.66, 0.84 - 0.10 * (s == 0))], fill=c8(vein), width=max(1, int(r * 0.022)))
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 2 + math.pi / 8
        d.polygon(petal(x, y, r * 0.18, r * 0.58, 0.36, a), fill=c8(line))
        d.polygon(petal(x, y, r * 0.20, r * (0.58 - 0.045 * bold), 0.36 - 0.06 * bold, a), fill=c8(inner))
    for m, c in ((0.335, GOLD_D), (0.305, GOLD_L), (0.245, GARNET_D), (0.215, core)):
        d.ellipse((x - r * m, y - r * m, x + r * m, y + r * m), fill=c8(c))
    d.ellipse((x - r * 0.12, y - r * 0.14, x - r * 0.01, y - r * 0.03), fill=c8(GARNET_L, 1.35))
    if r > 24:
        for k in range(16):
            a = k * math.pi / 8
            q, e = r * 0.275, r * 0.026
            d.ellipse((x + math.cos(a) * q - e, y + math.sin(a) * q - e, x + math.cos(a) * q + e, y + math.sin(a) * q + e), fill=c8(LAWN))


def crown(d, x, y, w, line=GOLD_D, body=GOLD, light=GOLD_L):
    """A crown of five points: bottom middle at (x, y), half width w."""
    h = w * 0.95
    pts = [(-0.80, 0.0), (-1.0, 0.86), (-0.62, 0.42), (-0.50, 1.02), (-0.22, 0.48), (0.0, 1.16), (0.22, 0.48), (0.50, 1.02), (0.62, 0.42), (1.0, 0.86), (0.80, 0.0)]
    d.polygon([(x + a * w * 1.10, y + 0.06 * h - b * h * 1.05) for a, b in pts], fill=c8(line))
    d.polygon([(x + a * w * 0.97, y - 0.04 * h - b * h * 0.90) for a, b in pts], fill=c8(body))
    d.rectangle((x - w * 0.78, y - h * 0.25, x + w * 0.78, y - h * 0.02), fill=c8(line))
    d.rectangle((x - w * 0.74, y - h * 0.21, x + w * 0.74, y - h * 0.06), fill=c8(light))
    for k in range(5):
        e, q = w * 0.065, x + (k - 2) * w * 0.33
        d.ellipse((q - e, y - h * 0.135 - e, q + e, y - h * 0.135 + e), fill=c8(GARNET if k % 2 == 0 else EMERALD_D))
    for a, b in pts[1:-1:2]:
        e = w * 0.115
        d.ellipse((x + a * w - e, y - b * h * 0.98 - e, x + a * w + e, y - b * h * 0.98 + e), fill=c8(line))
        e *= 0.70
        d.ellipse((x + a * w - e, y - b * h * 0.98 - e, x + a * w + e, y - b * h * 0.98 + e), fill=c8(LAWN))


def leaf(d, x, y, a, ln, w, fill, line, vein):
    """A pointed leaf from (x, y) along the angle a."""
    ux, uy = math.cos(a), math.sin(a)
    for k, c in ((1.0, line), (0.74, fill)):
        o = ln * (1 - k) * 0.5
        d.polygon([(x + ux * (o + ln * k * q) - uy * w * k * s, y + uy * (o + ln * k * q) + ux * w * k * s) for q, s in
                   ((0.0, 0.0), (0.22, 0.72), (0.45, 1.0), (0.72, 0.62), (1.0, 0.0), (0.72, -0.62), (0.45, -1.0), (0.22, -0.72))], fill=c8(c))
    d.line((x + ux * ln * 0.14, y + uy * ln * 0.14, x + ux * ln * 0.82, y + uy * ln * 0.82), fill=c8(vein), width=max(1, int(w * 0.16)))


def bud(d, x, y, a, r, col, line):
    leaf(d, x, y, a - 0.5, r * 1.9, r * 0.55, EMERALD_D if col != EMERALD else col, line, line)
    leaf(d, x, y, a + 0.5, r * 1.9, r * 0.55, EMERALD_D if col != EMERALD else col, line, line)
    leaf(d, x, y, a, r * 2.4, r * 0.85, col, line, line)


def branch(d, pts, w, line, n, ln, fill, vein, flip=1, budcol=None):
    """A stem along a smooth polyline with leaves on both sides and a bud at its end."""
    d.line(pts, fill=c8(line), width=max(2, int(w)), joint="curve")
    m = len(pts) - 1
    for k in range(n):
        f = (k + 0.7) / (n + 0.2) * m
        i = min(m - 1, int(f))
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        q = f - i
        x, y, a = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, math.atan2(y1 - y0, x1 - x0)
        s = 1 if k % 2 else -1
        e = ln * (1.0 - 0.35 * k / n)
        leaf(d, x, y, a + s * 0.85 * flip, e, e * 0.27, fill, line, vein)
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    if budcol:
        bud(d, x1, y1, math.atan2(y1 - y0, x1 - x0), ln * 0.36, budcol, line)


def arc(x, y, r, a0, a1, n=14, sx=1.0):
    return [(x + sx * r * math.cos(math.radians(a0 + (a1 - a0) * k / (n - 1))), y - r * math.sin(math.radians(a0 + (a1 - a0) * k / (n - 1)))) for k in range(n)]


def lay_arms(sv, r, on_light=True):
    """The arms of the house on the back panel: the rose under the crown between two branches of itself; sv: the rose's middle
    over the hem, r its radius (studs)."""
    def f(cv):
        pl = pal()
        petals, inner, line, vein, green = ("#A5372E", LAWN, INK, GARNET_D, pl["M"]) if on_light else (SILK, LAWN, GOLD_D, SILK_D, SILK_D)
        k = cv.ppu
        x, y = cv.px(0, sv)
        R = r * k
        rib = pl["M"] if on_light else GARNET

        def draw(d):
            for s in (-1, 1):
                branch(d, arc(x, y, R * 1.32, -84, 2, sx=s), R * 0.080, line, 5, R * 0.60, green, line if on_light else GOLD_D, flip=s, budcol=GARNET)
            # the ribbon that ties them
            for s in (-1, 1):
                q = y + R * 1.40
                d.polygon([(x, q - R * 0.06), (x + s * R * 0.30, q - R * 0.17), (x + s * R * 0.34, q + R * 0.10), (x, q + R * 0.06)], fill=c8(rib))
                d.polygon([(x + s * R * 0.02, q), (x + s * R * 0.12, q), (x + s * R * 0.30, q + R * 0.46), (x + s * R * 0.19, q + R * 0.40), (x + s * R * 0.12, q + R * 0.50)], fill=c8(rib, 0.85))
            e = R * 0.09
            d.ellipse((x - e, y + R * 1.40 - e, x + e, y + R * 1.40 + e), fill=c8(GOLD_L))
            rose(d, x, y, R * 1.06, petals, inner, line, vein)
            crown(d, x, y - R * 1.20, R * 0.72, INK if on_light else GOLD_D)
        cv.overlay(draw, relief=0.75)
    return f


def lay_climb(n=5, seed=4, top=0.62, size=0.115, col=None, dense=1.0):
    """The underskirt's embroidery: rose trees that climb from the hem, thinner upwards."""
    def f(cv):
        pl, r = pal(), random.Random(seed)
        k = cv.ppu

        def draw(d):
            for i in range(n):
                a = (i + 0.5) / n * 2 - 1
                h = cv.H * top * (1.0 - 0.45 * abs(a) ** 1.5) * r.uniform(0.92, 1.05)
                ph, pts = r.uniform(0, 6.28), []
                for q in np.linspace(0, 1, 26):
                    sv = 0.13 + h * q
                    x0, x1 = lip(sv, cv.H) + 0.09, cv.half_at(sv) * 0.93
                    pts.append(cv.px(math.copysign(x0 + (x1 - x0) * abs(a), a) + 0.050 * math.sin(ph + q * 7.0), sv))
                branch(d, pts, 0.018 * k, GOLD_D, int(8 * dense), 0.115 * k, pl["M"], pl["MD"], budcol=GARNET)
                for q, s in ((0.20, 1.0), (0.52, 0.80), (0.80, 0.55)):
                    x, y = pts[int(q * 25)]
                    rose(d, x, y, size * s * k, GARNET if (i + int(q * 5)) % 2 else pl["M"], LAWN, GOLD_D, GARNET_D, core=GOLD, bold=1.3)
        cv.overlay(draw, relief=0.6)
    return f


def lay_garland(where_sv, size=0.055, step=0.27, col=None):
    """A border along the hem: a running stem, a rose and two leaves by turns."""
    def f(cv):
        k = cv.ppu

        def draw(d):
            half = cv.half_at(where_sv)
            n = max(2, int(2 * half / step))
            pts = [cv.px(-half + 2 * half * q, where_sv + 0.022 * math.sin(q * n * math.pi)) for q in np.linspace(0, 1, n * 8)]
            d.line(pts, fill=c8(GOLD_L), width=max(2, int(0.013 * k)))
            for i in range(n):
                x, y = cv.px(-half + 2 * half * (i + 0.5) / n, where_sv)
                for s in (-1, 1):
                    leaf(d, x + s * size * k * 0.8, y, (0.35 if s > 0 else math.pi - 0.35), size * 1.7 * k, size * 0.48 * k, GOLD, GOLD_D, GOLD_D)
                rose(d, x, y, size * k, col or SILK, LAWN, GOLD_D, SILK_D, bold=1.4)
        cv.overlay(draw, relief=0.6)
    return f


# ---------------------------------------------------------------------------------------------------------------
# cloths


def lay_pleat_dark(fracs, w=0.035, amount=0.55):
    """The panel's box pleats: the cloth turns in here."""
    def f(cv):
        for fr in fracs:
            d = cv.su - fr * cv.half
            cv.mul(1 - amount * np.exp(-(d / w) ** 2) * np.clip(cv.sv / 0.2, 0.35, 1))
    return f


def lay_mid_fold(amount, w=0.034, top=0.7, tint=None):
    """A narrow deep fold down the middle: the stride pulls it out into the side of the cloth between the legs, which then lies
    in shadow (plain silk there looked like a board)."""
    def f(cv):
        k = amount * np.exp(-(cv.su / w) ** 2) * np.clip((top - cv.V) / 0.15, 0, 1)
        cv.img = cv.img * (1 - k[..., None]) + cv.img * P.hexf(tint or "#6A4A38")[None, None, :] * k[..., None]
        cv.hgt = cv.hgt - 0.4 * k
    return f


COLS, LIPS, FINGERS = {}, (0, 0), ()  # set before painting: {piece: (its rows' V, the su of every point)}, the pleat's lips, the glove's grooves


def columns(cv, name):
    """For every texel the column of the piece's grid it lies on (a fraction between two of them)."""
    vr, su = COLS[name]
    fj = np.interp(cv.V[:, 0], vr, np.arange(len(vr)))
    out = np.zeros_like(cv.su)
    for y, j in enumerate(fj):
        a = min(int(j), len(vr) - 2)
        out[y] = np.interp(cv.su[y], su[a] * (1 - j + a) + su[a + 1] * (j - a), np.arange(su.shape[1]))
    return out


def lip(sv, H):
    """Where the embroidered half begins at the height sv (su of the pleat's lip)."""
    vr, su = COLS["underskirt"]
    return float(np.interp(sv / H, vr, su[:, LIPS[1]]))


def lay_pleat(hem=0.0):
    """The modelled pleat between the embroidered halves and its narrow facings: the gown's emerald brocade, a quarter darker
    towards its middle, with the shadow of its folds, edged in gold. Under `hem` the skirt's own border runs on across it."""
    def f(cv):
        c = columns(cv, "underskirt")
        a, b = LIPS
        vr, su = COLS["underskirt"]
        far = np.maximum(np.interp(cv.V, vr, su[:, a]) - cv.su, cv.su - np.interp(cv.V, vr, su[:, b]))  # over 0: on the embroidered halves
        aa = 1.2 / cv.ppu
        m = np.clip(0.5 - far / aa, 0, 1)
        cord = np.exp(-((far - 0.010) / 0.010) ** 2)
        cv.img = cv.img * (1 - cord[..., None]) + P.hexf(GOLD)[None, None, :] * cord[..., None]
        old, hgt = cv.img.copy(), cv.hgt.copy()
        cv.img = np.broadcast_to(P.hexf(pal()["M"])[None, None, :], cv.img.shape).copy()
        S.lay_damask(0.30, 0.46, gold=0.0)(cv)  # no gold sprigs: over the knees they were pulled into streaks
        shade = np.interp(c - a - 1, [-1, 0, 0.12, 1.0, 1.9, 2.4, 3.0, 3.6, 4.1, 5.0, 5.88, 6.0, 7.0], [1.0, 1.0, 1.0, 1.04, 0.74, 0.84, 0.75, 0.84, 0.74, 1.04, 1.0, 1.0, 1.0])
        shade = shade * (0.78 + 0.22 * np.clip((0.95 - cv.V) / 0.55, 0, 1))  # and darker up between the thighs
        cv.mul(shade)
        k = m * np.clip((cv.sv - hem) / aa + 0.5, 0, 1)
        img = cv.img
        cv.img = old * np.where(m > 0.5, shade, 1.0)[..., None] * (1 - k[..., None]) + img * k[..., None]
        cv.hgt = hgt * (1 - k) + cv.hgt * k
    return f


def lay_partlet(neck=0.735, half=0.36, lawn=LAWN):
    """The high neck: a pleated lawn partlet over the breast up to the collar, a gold and pearl trim round the bodice's neckline."""
    def f(cv):
        v = cv.V
        a = np.abs(cv.su)
        edge = neck + 0.030 * np.clip(1 - (a / half) ** 2, 0, 1) * -1 + np.clip((a - half) / 0.09, 0, 9) * 0.6
        m = (v > edge) & (a < half + 0.16)
        c = P.hexf(lawn)[None, None, :] * (1 + 0.10 * np.cos(cv.su * 2 * math.pi / 0.052) - 0.05 * np.cos(cv.su * 2 * math.pi / 0.17))[..., None]
        c = c * (0.86 + 0.14 * np.clip((v - edge) / 0.06, 0, 1))[..., None]
        cv.img = np.where(m[..., None], c, cv.img)
        cv.hgt = np.where(m, 0.18 * np.cos(cv.su * 2 * math.pi / 0.052), cv.hgt)

        def draw(d):
            pts = []
            for q in np.linspace(-1, 1, 60):
                su = q * (half + 0.075)
                w = neck - 0.030 * max(0.0, 1 - (su / half) ** 2) + max(0.0, (abs(su) - half) / 0.09) * 0.6
                pts.append(cv.px(su, min(1.0, w) * cv.H))
            S.braid(d, pts, 0.040 * cv.ppu)
            for x, y in pts[2:-2:3]:
                e = 0.015 * cv.ppu
                d.ellipse((x - e, y - e, x + e, y + e), fill=c8(LAWN, 1.08))
        cv.overlay(draw, relief=0.7)
    return f


def lay_side_dark(amount=0.34, x0=0.20, x1=0.36):
    """Under the arms the trunk sinks into shadow: the waist reads narrower."""
    def f(cv):
        q = np.abs(np.abs(cv.su / np.maximum(cv.half, 1e-3)) - 0.5)
        cv.mul(1 - amount * np.clip((x1 - q) / (x1 - x0), 0, 1) ** 1.5 * np.clip((0.72 - cv.V) / 0.2, 0.25, 1))
    return f


def lay_lattice(cell=0.235, gem=0.024):
    """The stomacher: a gold lattice, a pearl on every crossing and a small garnet or emerald sprig in the cells."""
    def f(cv):
        pl, k = pal(), cv.ppu

        def draw(d):
            for s in (-1, 1):
                for i in range(-12, 24):
                    S.braid(d, [cv.px(s * (-1.0 + 0.0), i * cell * 1.3 - 1.0 * 1.3), cv.px(s * 1.0, i * cell * 1.3 + 1.0 * 1.3)], 0.013 * k, light=GOLD_L)
            for j in range(0, int(cv.H / (cell * 0.65)) + 1):
                for i in range(-4, 5):
                    su, sv = (i + 0.5 * (j % 2)) * cell, j * cell * 0.65
                    x, y = cv.px(su, sv)
                    if j % 2 == 0:
                        e = gem * k
                        d.ellipse((x - e * 1.3, y - e * 1.3, x + e * 1.3, y + e * 1.3), fill=c8(GOLD_D))
                        d.ellipse((x - e, y - e, x + e, y + e), fill=c8(LAWN, 1.08))
            for j in range(0, int(cv.H / (cell * 1.3)) + 1):
                for i in range(-4, 5):
                    for o in (0, 1):
                        x, y = cv.px((i + 0.5 * o) * cell, (j + 0.5 + 0.5 * o) * cell * 1.3)
                        rose(d, x, y, 0.052 * k, pl["M"] if o else GARNET, LAWN, GOLD_D, GOLD_D, bold=1.4)
        cv.overlay(draw, relief=0.6)
    return f


HOLE = "#0E1A16"  # what is seen through the lace: the dark behind it


def lay_openings(full="#FBF0D8"):
    """The openings of the needle lace, cut deep: S.lay_lace_collar() paints them as a greenish grey a little darker than the
    thread, and from the player's camera they read as dots. Every texel darker than the thread by more than the shading of the
    pleats is an opening: it goes down to the dark behind, and the thread round it up to a full warm white."""
    def f(cv):
        thread = P.hexf(S.LACE)
        green = P.hexf(S.LACE) * 0.30 + P.hexf(pal()["MD"]) * 0.70
        # how far along the way from the thread to the green, whatever the shading: by the ratio red / green
        q = cv.img[..., 0] / np.maximum(cv.img[..., 1], 1e-3)
        a, b = thread[0] / thread[1], green[0] / green[1]
        k = np.clip((a - q) / max(1e-3, a - b), 0, 1)
        k = np.clip((k - 0.25) / 0.05, 0, 1)  # small and dark: larger, they greyed the collar from the player's camera
        lum = cv.img.mean(axis=2) / thread.mean()
        lit = P.hexf(full)[None, None, :] * np.clip(0.30 + 0.72 * np.maximum(lum, 0.62), 0, 1.03)[..., None]
        cv.img = lit * (1 - k[..., None]) + P.hexf(HOLE)[None, None, :] * k[..., None]
        cv.hgt = cv.hgt - 0.35 * k
    return f


def lay_fan_wires():
    """The gilded wires of the collar: one between two scallops, from the neck to the notch, and a wire along the edge."""
    def f(cv):
        uc = S.LACE_MAP["u"]
        n, sub = S.LACE_N, S.LACE_SUB

        def draw(d):
            for i in range(n + 1):
                x = uc[min(len(uc) - 1, i * sub)] * cv.w
                x = min(cv.w - 3, max(3, x))
                S.braid(d, [(x, cv.h * (1 - q)) for q in np.linspace(0.04, 0.985, 24)], 0.030 * cv.ppu)
            S.braid(d, [(q, cv.h * 0.012) for q in np.linspace(0, cv.w, 80)], 0.050 * cv.ppu)
        cv.overlay(draw, relief=0.7)
    return f


def lay_girdle(n=15):
    """Enamel plates in gold frames, garnet and green by turns, three pearls between two of them."""
    def f(cv):
        pl, k = pal(), cv.ppu

        def draw(d):
            for b in (0.10, 0.90):
                S.braid(d, [cv.px(q, cv.H * b) for q in np.linspace(-cv.half_at(cv.H / 2), cv.half_at(cv.H / 2), 90)], 0.016 * k)
            half = cv.half_at(cv.H / 2)
            st = 2 * half / n
            for i in range(n):
                x, y = cv.px(-half + (i + 0.5) * st, cv.H / 2)
                w, h = st * 0.30 * k, cv.H * 0.30 * k
                for m, c in ((1.22, GOLD_D), (1.10, GOLD_L), (0.86, GARNET_D if i % 2 else pl["MD"]), (0.72, GARNET if i % 2 else pl["M"])):
                    e = 0.35 * min(w, h) * m
                    d.polygon([(x - w * m, y - h * m + e), (x - w * m + e, y - h * m), (x + w * m - e, y - h * m), (x + w * m, y - h * m + e), (x + w * m, y + h * m - e), (x + w * m - e, y + h * m),
                               (x - w * m + e, y + h * m), (x - w * m, y + h * m - e)], fill=c8(c))
                rose(d, x, y, min(w, h) * 0.62, GOLD_L, LAWN, GOLD_D, GOLD_D, core=GOLD, bold=1.5)
                x += st * 0.5 * k
                for o in (-0.27, 0.0, 0.27):
                    e, q = 0.0175 * k, y + o * cv.H * k
                    d.ellipse((x - e * 1.25, q - e * 1.25, x + e * 1.25, q + e * 1.25), fill=c8(GOLD_D, 0.8))
                    d.ellipse((x - e, q - e, x + e, q + e), fill=c8(LAWN, 1.06))
                    d.ellipse((x - e * .5, q - e * .6, x, q - e * .1), fill=(255, 252, 244))
        cv.overlay(draw, relief=0.7)
    return f


def lay_pearls(cv):
    n = max(3, int(cv.H / 0.055))
    q = np.abs(((cv.V * n) % 1.0) - 0.5) * 2
    cv.mul(1.08 - 0.62 * q ** 3)
    cv.hgt = cv.hgt + 0.8 * np.sqrt(np.clip(1 - q ** 2, 0, 1))


def lay_fan(cv):
    """The folded fan seen on its leaves: thin gilded sticks, a strip of the painted leaf."""
    s = np.cos(cv.U * 2 * math.pi * 11)
    cv.mul(1 + 0.22 * s)
    m = ((cv.V > 0.12) & (cv.V < 0.17)) | ((cv.V > 0.60) & (cv.V < 0.66))
    cv.img = np.where(m[..., None], P.hexf(GARNET)[None, None, :] * (1 + 0.2 * s)[..., None], cv.img)
    top = cv.V > 0.66
    cv.img = np.where(top[..., None], P.hexf(GOLD)[None, None, :] * (0.9 + 0.35 * s)[..., None], cv.img)


def lay_pages(cv):
    cv.mul(1 + 0.12 * np.sin(cv.U * 2 * math.pi * 42) + 0.10 * np.sin(cv.V * 2 * math.pi * 40))


def cell_book(d, x, y, r):
    d.rectangle((x - r * .62, y - r * .84, x + r * .62, y + r * .84), outline=c8(GOLD), width=max(2, int(r * 0.07)))
    rose(d, x, y, r * 0.42, GOLD_L, LAWN, GOLD_D, GOLD_D, bold=1.4)


def cell_rose(d, x, y, r):
    rose(d, x, y, r * 0.90, GOLD_L, LAWN, GOLD_D, GOLD_D, bold=1.2)


def lay_fingers(knuckle=0.40):
    """A kid glove: soft smooth skin, the grooves between the fingers up to the knuckles, a crease over each knuckle and the
    three stitched points on the back of the hand."""
    def f(cv):
        c = columns(cv, "glove_Left")
        up = np.clip((knuckle - cv.V) / 0.10, 0, 1)
        g, lit = np.zeros_like(c), np.zeros_like(c)
        for k in FINGERS:
            g = np.maximum(g, np.exp(-((c - k) / 0.17) ** 2))
            lit = np.maximum(lit, np.exp(-((np.abs(c - k) - 0.75) / 0.35) ** 2))
        palm = np.exp(-((np.minimum(c, len(COLS["glove_Left"][1][0]) - 1 - c)) / 0.10) ** 2)
        cv.mul((1 - 0.66 * g * up) * (1 + 0.10 * lit * up) * (1 - 0.30 * palm * up))
        cv.hgt = cv.hgt - 0.9 * g * up
        back = (c > 3.7) & (c < 10.3)
        for v, w, x in ((0.205, 0.011, 0.16), (knuckle + 0.015, 0.020, 0.12)):  # the joints
            cv.mul(1 - x * np.exp(-((cv.V - v - 0.012 * np.cos((c - 6) * math.pi)) / w) ** 2) * back)
        k_ = cv.ppu
        vr, su = COLS["glove_Left"]

        def draw(d):
            for k in FINGERS:
                x = [cv.px(float(np.interp(v, vr, su[:, k])), v * cv.H) for v in np.linspace(knuckle + 0.05, knuckle + 0.24, 7)]
                d.line(x, fill=c8("#8C7650"), width=max(2, int(0.016 * k_)))
                for a, b in zip(x[::2], x[1::2]):
                    d.line((*a, *b), fill=c8(GARNET), width=max(1, int(0.010 * k_)))
        cv.overlay(draw, relief=0.3)
    return f


def lay_velvet_nap(amount=0.10, seed=6):
    def f(cv):
        cv.mul(1 + amount * P.value_noise(cv.h, cv.w, max(5, cv.ppu * 0.22), cv.rng))
    return f


# ---------------------------------------------------------------------------------------------------------------
# styles


def styles(first=False):
    pl = pal()
    M, MD, ML = pl["M"], pl["MD"], pl["ML"]
    st = S.styles()
    cap = U.lay_highlight_cap(0.90)
    velvet = dict(col=M, weave=0.02, slub=0.0, mottle=0.08, relief=0.5, ridge=0.5)
    silk = dict(col=SILK, weave=0.015, slub=0.0, mottle=0.06, relief=0.5, ridge=0.30)
    gold_ = dict(col=GOLD, dark=GOLD_D, light=GOLD_L)
    seams = [[(a, 0.0), (a * 1.02, 0.45), (b, 1.0)] for a, b in ((0.52, 0.48), (0.72, 0.60), (0.27, 0.40))]
    lines = [S._bow(q) for q in seams]
    lines += [[(-x, y) for x, y in q] for q in lines]
    st["bodice"] = dict(velvet, density=0.92, layers=[S.lay_damask(0.30, 0.42, gold=0.5, cols=14, yper=0.40, y0=0.10), U.lay_creases(9, 0.2, 5, 0.12), lay_side_dark(),
                                        S.lay_braids(lines, 0.022, **gold_), lay_partlet(), cap])
    st["stomacher"] = dict(silk, density=1.25, layers=[lay_lattice(), S.lay_edge_braid(0.036, 0.020), cap])
    hem = 0.155
    st["gown"] = dict(velvet, fold_amount=0.36, layers=[
        S.lay_damask(0.40, 0.46, gold=0.65), U.lay_creases(12, 0.35, 39, 0.14),
        U.lay_band("bottom", hem, GARNET_D, GOLD, motif="dots", motif_col=GOLD_D, lines=2, spacing=9.0, offset=0.022), lay_garland(0.022 + hem / 2, 0.055, 0.30),
        U.lay_band("edges", 0.10, SILK, GOLD, motif="diamonds", motif_col=GARNET, spacing=0.13, motif_size=0.24), U.lay_band_shadows([(0.022, hem)], edges=0.10), U.lay_hem_wear(0.3, 0.05, 43), cap])
    st["underskirt"] = dict(silk, fold_amount=0.20, density=1.05, layers=[
        S.lay_damask(0.24, 0.20, col=SILK_L), S.lay_silk(0.30, 0.07), lay_climb(6, 4, 0.60, 0.100),
        U.lay_band("bottom", 0.085, GARNET, GOLD, motif="diamonds", motif_col=GOLD_L, spacing=0.12, motif_size=0.26, offset=0.02), U.lay_hem_wear(0.25, 0.05, 47), lay_pleat(hem=0.112), cap])
    pan = dict(velvet, col=MD) if first else dict(silk)
    st["panel"] = dict(pan, fold_amount=0.20, density=1.0, layers=[
        S.lay_damask(0.36, 0.40, col=ML if first else "#B89558", gold=0.0 if first else 0.55), S.lay_silk(0.42, 0.06) if not first else lay_velvet_nap(), lay_pleat_dark((-0.50, 0.50)),
        U.lay_band("bottom", 0.150, M if not first else GARNET_D, GOLD, motif="dots", motif_col=GOLD_D, lines=2, spacing=9.0, offset=0.02), lay_garland(0.095, 0.052, 0.27),
        U.lay_band("edges", 0.075, M if not first else SILK, GOLD, motif="dots", motif_col=GOLD_L, spacing=0.11, motif_size=0.20),
        U.lay_band_shadows([(0.02, 0.15)], edges=0.075), lay_arms(1.24 if first else 1.78, 0.40 if first else 0.414, not first), U.lay_hem_wear(0.25, 0.05, 49), lay_mid_fold(0.60, 0.030, 0.36), cap])
    st["lining"] = dict(col=SILK_D, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.24, edge_light=0.0, layers=[S.lay_silk(0.22, 0.10)])
    st["panel_in"] = dict(col=GARNET_D, weave=0.0, slub=0.0, mottle=0.07, fold_amount=0.2, edge_light=0.0, layers=[S.lay_damask(0.24, 0.25, col=GARNET)])
    st["under_in"] = dict(col=LAWN_D, weave=0.04, slub=0.03, mottle=0.06, fold_amount=0.2, edge_light=0.0, layers=[
        U.lay_band("bottom", 0.085, GARNET, GOLD, motif="diamonds", motif_col=GOLD_L, spacing=0.12, motif_size=0.26, offset=0.02), lay_pleat(hem=0.112)])  # in the pleat both sides are seen: the same
    st["lace"]["layers"] = st["lace"]["layers"][:-1] + [lay_openings(), lay_fan_wires(), cap]
    st["lace_cuff"] = dict(st["lace_cuff"], layers=[S.lay_lace(12, dark="#040A08", band_=0.5), cap])
    st["stand"] = st["band"]
    st["ribbon"] = dict(col=GARNET, weave=0.02, mottle=0.08, fold_amount=0.0, relief=0.6, density=0.9, layers=[
        S.lay_braids([[(-1, 0.13), (1, 0.13)], [(-1, 0.87), (1, 0.87)]], 0.018),
        lambda cv: cv.overlay(lambda d: [d.ellipse((*[c - 0.013 * cv.ppu for c in cv.px(su, cv.H / 2)], *[c + 0.013 * cv.ppu for c in cv.px(su, cv.H / 2)]), fill=c8(LAWN))
                                         for su in np.arange(-cv.W / 2, cv.W / 2, 0.075)], relief=0.8)])
    st["ribbon_plain"] = dict(col=GARNET, weave=0.0, mottle=0.12, fold_amount=0.0, layers=[S.lay_silk(0.05, 0.10)])
    st["hose_seat"] = dict(st["hose"], density=0.35)
    st["hose"] = dict(st["hose"], density=0.55)
    st["girdle"] = dict(kind="brass", col=GOLD, patina=0.10, density=1.55, layers=[lay_girdle()])
    st["rose_plate"] = dict(kind="brass", col=GOLD_L, patina=0.06, density=1.8, layers=[U.cells(cell_rose)])
    st["stone"] = dict(st["stone"], col=GARNET_L)
    st["pearl"] = dict(col="#EDE5D4", weave=0.0, slub=0.0, mottle=0.03, fold_amount=0.0, layers=[lambda cv: cv.mul(0.80 + 0.28 * cv.V)])
    st["pearl_string"] = dict(col="#EDE5D4", weave=0.0, slub=0.0, mottle=0.03, fold_amount=0.0, density=1.2, layers=[lay_pearls])
    st["pomander"] = dict(kind="brass", col=GOLD_L, patina=0.10, density=1.3, engrave=S.engrave_medallion())
    st["tassel_garnet"] = dict(col=GARNET, weave=0.0, mottle=0.05, fold_amount=0.0, layers=[U.lay_lines_v(0.012, GARNET_D)])
    st["book"] = dict(kind="leather", col=GARNET, density=1.5, layers=[U.lay_scuffs(0.08, 71), U.cells(cell_book)])
    st["book_spine"] = dict(kind="leather", col=GARNET, density=1.2, layers=[U.lay_scuffs(0.08, 73)])
    st["pages"] = dict(col=LAWN, weave=0.0, mottle=0.05, fold_amount=0.0, density=0.9, layers=[lay_pages])
    st["fan"] = dict(col=LAWN, weave=0.0, mottle=0.04, fold_amount=0.0, density=1.4, layers=[lay_fan])
    kid = dict(col="#C8BA9A", weave=0.0, slub=0.0, mottle=0.05, fold_amount=0.0, relief=0.5, edge_light=0.0)
    st["glove_thumb"] = dict(kid, density=0.8, layers=[lambda cv: cv.mul(0.82 + 0.20 * np.clip((1 - cv.V) / 0.8, 0, 1))])
    st["glove"] = dict(kid, density=1.0, layers=[lay_fingers(), S.lay_braids([[(-1, 0.93), (1, 0.93)], [(-1, 0.80), (1, 0.80)]], 0.018)])
    boot = "#4B3325"
    st["boot"] = dict(kind="leather", col=boot, layers=[U.lay_scuffs(0.14, 79)])
    st["boot_shaft"] = dict(col=boot, weave=0.0, mottle=0.10, fold_amount=0.0, relief=0.4, layers=[U.lay_scuffs(0.12, 81), U.lay_creases(6, 0.8, 83, 0.14), U.lay_sewn_seams((-0.5, 0.5), 0.72, 1.12)])
    st["boot_cuff"] = dict(kind="leather", col="#6B4931", layers=[U.lay_scuffs(0.12, 85), S.lay_braids([[(-1, 0.24), (1, 0.24)]], 0.026)])
    return st
