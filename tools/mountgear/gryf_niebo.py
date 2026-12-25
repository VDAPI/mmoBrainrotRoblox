"""Gryf Niebios (postac.gryf_niebo, mountskin_griffin_sky): a storm rider's scout, travelling light. Signature: two long
pennants of layered pale blue and white cloth that stream from a silver frame behind the saddle, out past the haunches and
the rider's cape, and a few thin silver vanes along the front edge of each wing. A quilted night-blue pad with stitched wind
lines, pale leather, a small crescent with a crystal on the chest; the white griffin itself stays in sight.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I gryf_niebo.py --variant v2 --out DIR [--only measure | sheet,close,...] [--fast]

Variants: v1a = pennants from outriggers at the hips (chosen, grown into v1); v1b = from the arch itself, beside the tail.
Saddle, girth, stirrups and the leather over the old harness come from gryf_baza.py."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import gryf_baza as B  # noqa: E402
from gryf_baza import GriffinSet, ZL, P, lay_enamel, lay_sheen, lay_vane  # noqa: E402
from kon_baza import lay_bow_rim, lay_light_rim, lay_pads, lay_quilt, lay_tooled, leather  # noqa: E402
from lew_baza import lay_band, lay_holes  # noqa: E402

SILVER, SILVER_D, SILVER_E = "#A9B5C1", "#46525F", "#F2F8FD"
NIGHT, NIGHT_L = "#1C3A66", "#3B6496"  # the quilted pad
SKY, SKY_L, CLOUD = "#4F93C8", "#A9D3EC", "#EDF3F8"  # the pennants
HIDE, HIDE_L, HIDE_D = "#87694C", "#C9AC84", "#4B3A2D"


if "silverp" not in L.K.SLOTS:  # what is thin and stands against the sky: less of a mirror, or it goes black from below
    L.K.SLOTS.append("silverp")
L.K.SLOT_PROPS["silverp"] = (0.34, 0.45, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------------------- painters
def silver(seed, layers=(), rivets=None, dents=2, wear=10, col=SILVER, dens=1.0, sheen=("v", 0.62, 0.16, 0.45)):
    """Old silver: blue-grey in the hollows, one hard white reflection, a rubbed edge."""
    lay = ([lay_sheen(*sheen, seed=seed, glint=SILVER_E, hot="#FFFFFF")] if sheen else []) + [L.lay_dents(dents, seed, (0.04, 0.09), 0.18)] + list(layers)
    if rivets:
        lay.append(ZL.lay_rivets(**dict(dict(offset=0.055, spacing=0.13, size=(0.014, 0.022), col=SILVER_E, seed=seed, skip=0.0, jitter=0.1), **rivets)))
    lay += [ZL.lay_plate_wear(seed + 30, wear, 0.26, 0), L.lay_edge_wear(SILVER_E, 0.75, 0.016, seed)]
    return dict(kind="steel", col=col, rims=False, grime=0.12, density=dens, layers=lay)


def gust(x, y, ln, r, up=1, back=1, wave=0.02):
    """The points of one wind line: a long soft wave that ends in a curl."""
    t = np.linspace(0, 1, 26)
    a = np.stack([x + back * ln * t, y + wave * np.sin(t * 2 * math.pi) * up], -1)
    q = np.linspace(0, 1, 34)
    th, rr = -math.pi / 2 + q * 2.9 * math.pi, r * (1 - 0.80 * q)
    c = np.array([a[-1, 0], a[-1, 1] + up * r])
    b = np.stack([c[0] + back * rr * np.cos(th), c[1] + up * rr * np.sin(th)], -1)
    return np.concatenate([a, b])


def lay_gusts(lines, col=SILVER_E, width=0.012, stitch=0.0, relief=0.8, shadow=0.45):
    """Wind lines over the piece: (x, y as fractions of the canvas from its lower middle, length, radius of the curl in
    studs, curl up / down, runs to + / -). `stitch`: the length of a thread stitch (0 = one engraved line)."""
    from PIL import Image, ImageDraw

    def f(cv):
        q = 4
        im = Image.new("L", (cv.w * q, cv.h * q), 0)
        d = ImageDraw.Draw(im)
        for x, y, ln, r, up, back in lines:
            p = gust(x * cv.W / 2, y * cv.H, ln, r, up, back)
            s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
            parts = [(0, s[-1])] if not stitch else [(a, min(a + stitch * 0.68, s[-1])) for a in np.arange(0, s[-1], stitch)]
            for a, b in parts:
                t = np.linspace(a, b, max(2, int((b - a) / 0.012) + 2))
                g = [tuple(v * q for v in cv.px(np.interp(k, s, p[:, 0]), np.interp(k, s, p[:, 1]))) for k in t]
                d.line(g, fill=255, width=max(2, int(width * cv.ppu * q)), joint="curve")
        k = np.asarray(im.resize((cv.w, cv.h), Image.BOX), np.float32) / 255
        cv.mul(1 - shadow * np.clip(L.K.blur(k, max(1.0, cv.ppu * 0.012)) * 2 - k, 0, 1))
        cv.img = L.mix(cv.img, col, k * 0.95)
        cv.hgt = cv.hgt + relief * k
    return f


def lay_stars(pts, links, col=SILVER_E, r=0.030):
    """A constellation in silver thread: stars (fractions as above, size) and the stitches that join them."""
    def f(cv):
        xy = np.array([(x * cv.W / 2, y * cv.H) for x, y, _ in pts])
        k = np.zeros_like(cv.su)
        for i, j in links:
            a, b = xy[i], xy[j]
            ln = np.linalg.norm(b - a)
            u = (b - a) / ln
            s, t = (cv.su - a[0]) * u[0] + (cv.sv - a[1]) * u[1], (cv.su - a[0]) * -u[1] + (cv.sv - a[1]) * u[0]
            on = (s > 1.6 * r) & (s < ln - 1.6 * r) & (np.modf(s / 0.045 + 50)[0] < 0.66)
            k = np.maximum(k, on * np.exp(-(t / 0.007) ** 2) * 0.85)
        for (x, y), (_, _, z) in zip(xy, pts):
            a, b = np.abs(cv.su - x) / (r * z * 1.8), np.abs(cv.sv - y) / (r * z * 1.8)
            k = np.maximum(k, 1 - smooth(0.85, 1.1, a ** 0.55 + b ** 0.55))
        cv.mul(1 - 0.4 * np.clip(L.K.blur(k.astype(np.float32), max(1.0, cv.ppu * 0.012)) * 2 - k, 0, 1))
        cv.img = L.mix(cv.img, col, k)
        cv.hgt = cv.hgt + 0.9 * k
    return f


def lay_channels(n=5, along="u", bow=0.10, line=0.5):
    """Quilting in long bowed channels, as the air runs, instead of diamonds."""
    def f(cv):
        a, b = (cv.V, cv.U) if along == "u" else (cv.U, cv.V)
        q = (a + bow * np.sin(b * math.pi)) * n
        g = np.abs(q - np.round(q))  # 0 on a seam .. 0.5
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)
        on = smooth(0.07, 0.085, d)
        puff = np.sqrt(np.clip(np.sin(np.pi * g), 0, 1))
        seam = np.exp(-(g * (cv.H if along == "u" else cv.W) / n / 0.010) ** 2)
        cv.mul(1 + on * (0.30 * puff - 0.16 - line * seam))
        cv.hgt = cv.hgt + on * (1.1 * puff - 0.8 * seam)
    return f


def lay_piping(col=SILVER_E, inset=0.05, w=0.014, ends=True, amount=0.9):
    """A silver cord sewn along the edge, its twist picked out."""
    def f(cv):
        d = cv.edge if not cv.closed else np.full_like(cv.sv, 9.0)
        d0 = np.minimum(cv.sv, cv.H - cv.sv)
        s = np.where(d0 < d, cv.su, cv.sv)
        d = np.minimum(d, d0) if ends else d
        k = np.exp(-((d - inset) / w) ** 4)
        tw = 0.72 + 0.28 * np.sin((s + d) / 0.028 * 2 * math.pi)
        cv.mul(1 - 0.45 * np.exp(-((d - inset - 1.7 * w) / (0.8 * w)) ** 2))
        cv.img = L.mix(cv.img, P.hexf(col), k * amount * tw)
        cv.hgt = cv.hgt + 1.2 * k * tw
    return f


def lay_winding(n=4, slope=0.10):
    """A cloth band wound round a leg: each turn lies over the one below."""
    def f(cv):
        g = np.modf(cv.V * n + slope * n * np.sin(cv.U * 2 * math.pi) + 10)[0]
        cv.mul(0.78 + 0.34 * g - 0.5 * np.exp(-(g / 0.10) ** 2))
        cv.img = L.mix(cv.img, SKY_L, np.exp(-((g - 0.93) / 0.05) ** 2) * 0.35)
        cv.hgt = cv.hgt + 0.9 * (1 - g)
    return f


def lay_streaks(tail, seed=1, base=None):
    """A pennant's dye: deep at the frame, paler toward the end, in long streaks like torn cloud."""
    def f(cv):
        r = np.random.default_rng(seed)
        lum = cv.img.mean(2, keepdims=True)
        lum = lum / max(1e-4, float(lum.mean()))
        n = np.zeros_like(cv.V)
        for m, a in ((5, 0.5), (11, 0.35), (23, 0.25)):
            ph = r.uniform(0, 1, m + 1)
            c = cv.U * m + 0.35 * np.sin(cv.V * 5 + m)
            i = np.clip(c.astype(int), 0, m)
            n += a * (ph[i] * (1 - (c - i)) + ph[np.clip(i + 1, 0, m)] * (c - i))
        t = np.clip((1 - cv.V) * 1.15 + (n - 0.55) * 0.75, 0, 1)
        c = np.array([P.hexf(h) for _, h in tail])
        cv.img = np.stack([np.interp(t, [x for x, _ in tail], c[:, k]) for k in range(3)], -1) * lum
    return f


def swift(d, at):
    """Tooled into the flap: a swift in full flight."""
    up = ((1.0, 0.50), (0.88, 0.57), (0.73, 0.60), (0.62, 0.79), (0.42, 0.94), (0.10, 1.0), (0.33, 0.83), (0.45, 0.67), (0.47, 0.57), (0.25, 0.56), (-0.04, 0.68))
    d.polygon([at(x, y) for x, y in up] + [at(0.12, 0.50)] + [at(x, 1 - y) for x, y in up[::-1]], fill=255)


def swift_cut(d, at):
    w = int(0.018 * at.s)
    for s in (1, -1):
        y = lambda q, s=s: 0.5 + s * q  # noqa: E731
        d.line([at(0.70, y(0.07)), at(0.55, y(0.25)), at(0.26, y(0.44))], fill=255, width=w)
        d.line([at(0.60, y(0.05)), at(0.20, y(0.04))], fill=255, width=w)
    a, b = at(0.90, 0.5)
    r = 0.018 * at.s
    d.ellipse((a - r, b - r, a + r, b + r), fill=255)


def lay_windrose():
    """The boss of the rear bow: three gusts turning round a pale crystal."""
    def f(cv):
        x, y = cv.su / cv.W * 2, (cv.V - 0.5) * 2
        r, a = np.hypot(x, y), np.arctan2(y, x)
        q = np.modf((a / (2 * math.pi) * 3 + r * 0.95) + 10)[0]
        arm = np.exp(-((q - 0.5) / (0.10 + 0.10 * r)) ** 2) * smooth(0.28, 0.36, r) * smooth(0.90, 0.82, r)
        cv.mul(np.where(r < 0.92, 0.50, 1.0))
        cv.img = L.mix(cv.img, SILVER_E, arm * 0.95)
        cv.hgt = cv.hgt + 1.4 * arm
        k = 1 - smooth(0.20, 0.25, r)
        cv.img = L.mix(cv.img, "#8CC4E8", k)
        cv.img = L.mix(cv.img, "#F4FBFF", np.exp(-(((x + 0.06) ** 2 + (y - 0.07) ** 2) / 0.008)) * k)
        cv.img = L.mix(cv.img, SILVER_E, np.exp(-((r - 0.26) / 0.03) ** 2) * 0.9)
    return f


def styles():
    st = B.base_styles(NIGHT, HIDE, (swift, swift_cut))
    st["cantle"] = silver(18, [lay_gusts(((-0.50, 0.68, 0.16, 0.06, -1, 1), (0.50, 0.68, 0.16, 0.06, -1, -1)), SILVER_D, 0.014, relief=-0.8, shadow=0.1)],
                          None, 2, 14, sheen=("v", 0.55, 0.2, 0.3))
    st["pommel"] = silver(19, [], None, 1, 8)
    st["stirrup"] = silver(20, [lay_enamel(0.16, 0.24, NIGHT, seed=6, glint=SILVER_E)], None, 1, 10)
    st["tread"] = silver(21, [], None, 1, 14, col="#6E7A86", sheen=None)
    st["seat"] = leather(HIDE, 1, layers=[lay_pads()], rub=0.36, rub_col=HIDE_L)
    st["padded"] = leather(HIDE, 2, layers=[lay_quilt()], rub_col=HIDE_L)
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#9A7A58", 3, layers=[
            L.lay_stitches((0.12,), seed=4, col="#E4EBF0"), lay_tooled(-sd, swift, swift_cut, box=(-0.385, -0.095, 0.335, 0.685), ground="#4A3524", raised="#DDC7A2"),
            lay_light_rim(col=HIDE_L)], stitch=False, rub=0.28, rub_col=HIDE_L)
    st["strap"] = leather(HIDE_D, 4, rub=0.30, rub_col="#8A7058")
    st["girth"] = leather("#5B4634", 14, rub=0.25, rub_col=HIDE_L, stitch=False, layers=[lay_band()])
    st["stirrupstrap"] = leather(HIDE, 15, rub=0.45, rub_col=HIDE_L, stitch=False, layers=[L.lay_stitches((0.026,), ends=False, col="#E8E2D2", seed=8), lay_holes()])
    st["fender"] = leather(HIDE, 16, layers=[L.lay_stitches((0.045,), col="#E4EBF0", seed=9), lay_light_rim(col=HIDE_L)], stitch=False, rub=0.35, rub_col=HIDE_L)
    st["bowrim"] = leather(HIDE_D, 7, layers=[lay_bow_rim(col=HIDE_L)], stitch=False, rub=0.0)
    st["under"] = dict(kind="cloth", col="#13294A", weave=0.05, mottle=0.12, fold_amount=0.0, layers=[])
    st["gusset"] = leather("#1D3557", 26, layers=[lay_light_rim(col="#4C6F98")], stitch=False, rub=0.22, rub_col="#45658C")
    st["tonguepad"] = leather(HIDE, 5, layers=[lay_pads()], rub=0.3, rub_col=HIDE_L)
    st["cloth"] = dict(kind="cloth", col=NIGHT, weave=0.05, weave_period=0.028, mottle=0.10, slub=0.03, fold_amount=0.0, layers=[
        lay_channels(5), lay_gusts(((-0.95, 0.34, 0.45, 0.075, 1, 1), (0.95, 0.34, 0.45, 0.075, 1, -1)), SILVER_E, 0.013, 0.05), lay_piping(), ZL.lay_wear(0.12, 0.10, "#6D8FB5")])
    st["nail"] = silver(22, [], None, 0, 3, sheen=None)
    st["coin"] = silver(56, [], None, 0, 2, dens=1.4)
    st["medal"] = silver(52, [lay_windrose()], None, 0, 3, dens=1.6, sheen=None)
    stars = ((-0.62, 0.62, 0.8), (-0.44, 0.40, 1.2), (-0.20, 0.52, 0.8), (0.0, 0.30, 1.5), (0.22, 0.50, 0.8), (0.46, 0.36, 1.1), (0.64, 0.60, 0.8))
    st["croup"] = dict(kind="cloth", col=NIGHT, weave=0.05, weave_period=0.028, mottle=0.10, slub=0.03, fold_amount=0.0, layers=[
        lay_channels(4), lay_stars(stars, [(i, i + 1) for i in range(6)]), lay_piping(), ZL.lay_wear(0.12, 0.10, "#6D8FB5")])
    sky = dict(kind="cloth", weave=0.04, weave_period=0.024, mottle=0.05, slub=0.05, fold_amount=0.55, edge_light=0.10)
    st["pennant"] = dict(sky, col=SKY, layers=[lay_streaks(((0, "#1B4F88"), (0.45, "#2B73B1"), (1, "#418DC8")), 3), lay_piping(CLOUD, 0.026, 0.016, amount=0.95)])
    st["cloudp"] = dict(sky, col=SKY, layers=[lay_streaks(((0, "#2B6BA6"), (0.45, "#4890C8"), (1, "#62A6D6")), 5), lay_piping(CLOUD, 0.026, 0.016, amount=0.95)])
    st["streamer"] = dict(sky, col=NIGHT_L, layers=[lay_streaks(((0, NIGHT), (0.5, NIGHT_L), (1, SKY)), 8)])
    st["pennantin"] = dict(sky, col=SKY_L, layers=[lay_streaks(((0, "#2C5F92"), (1, "#4B8BBF")), 4)])
    st["cloudin"] = dict(sky, col="#5E9CCB", layers=[])
    st["frame"] = silver(60, [], None, 1, 14, sheen=("u", 0.5, 0.16, 0.35))
    st["rail"] = silver(61, [], None, 1, 14, sheen=("u", 0.5, 0.18, 0.4))
    st["wrail"] = silver(64, [], None, 1, 10, col="#6C7A88", sheen=("u", 0.5, 0.12, 0.25))  # darker: they lie on white plumage
    st["vane"] = silver(62, [lay_vane(9, 0.9, 0.018, 0.34, worn=0.6, seed=62, glint=SILVER_E)], None, 0, 4, col="#74838F", dens=1.4, sheen=None)
    st["crescent"] = silver(63, [lay_gusts(((-0.80, 0.56, 0.24, 0.055, -1, 1), (0.80, 0.56, 0.24, 0.055, -1, -1)), SILVER_D, 0.013, relief=-0.8, shadow=0.1)], None, 2, 14, dens=1.4)
    st["crystal"] = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0, col="#BFE2F4", mottle=0.15, layers=[
        L.lay_grad([(0, "#5FA0CC"), (0.55, "#A8D6EF"), (0.85, "#E3F5FD"), (1, "#FFFFFF")])])
    st["shoulder"] = dict(kind="cloth", col=NIGHT, weave=0.05, weave_period=0.028, mottle=0.10, slub=0.03, fold_amount=0.0, layers=[
        lay_channels(5, "u", -0.16, 0.45), lay_stars(((-0.52, 0.42, 1.0), (-0.22, 0.60, 1.5), (0.06, 0.44, 0.9), (0.34, 0.56, 1.1), (0.14, 0.26, 0.8)), [(0, 1), (1, 2), (2, 3), (2, 4)], r=0.034), lay_piping(inset=0.045, w=0.018), ZL.lay_wear(0.12, 0.10, "#6D8FB5")])
    st["shoulderlow"] = leather(HIDE, 40, layers=[L.lay_stitches((0.06,), col="#E4EBF0", seed=41), lay_light_rim(col=HIDE_L)], stitch=False, rub=0.3, rub_col=HIDE_L)
    st["strapcoat"] = dict(kind="cloth", col="#B8924F", weave=0.0, mottle=0.10, fold_amount=0.0, edge_light=0.0, layers=[])  # the griffin's own belly
    st["cuff"] = dict(kind="cloth", col=NIGHT_L, weave=0.05, weave_period=0.024, mottle=0.10, slub=0.04, fold_amount=0.0, layers=[lay_winding(), ZL.lay_wear(0.15, 0.10, "#8FB0D0")])
    return st


class SkyGriffin(GriffinSet):
    GUSSET_K = 30
    STRAP_CUT = 2.30
    ARMPIT = (0.70, 2.30, -1.86, -0.86)  # only what the leaf leaves bare behind it; ahead and below the leg stays white
    BOSS = (0.47, 0.165)
    CANTLE = (0.44, 3)  # low and upright: a short cloak (Straznik Lasu) hangs right behind it

    def __init__(self, variant):
        super().__init__()
        self.b = variant == "v1b"
        self.rough = variant in ("v1a", "v1b")
        self.b_frame = self.rigid(V(0, 3.75, 1.15), self.croup_skin & (self.st.m.pos[:, 1] > 3.0) & (np.abs(self.st.m.pos[:, 0]) < 0.75), 60)
        self.b_tail = {b: L.bone_bind(self.st, b) for b in ("Tail_1", "Tail_2", "Tail_3")}

    # ------------------------------------------------------------------------------------------------ small parts
    def gem(self, name, p, n, r, bind, part, long=1.0):
        n = unit(n)
        x = unit(np.cross(V(0, 1, 0.01), n))
        u = np.cross(n, x)
        rows = [[p + (x * math.cos(q) + u * math.sin(q) * long) * r * k + n * h for q in np.linspace(0, 2 * math.pi, 7)[:-1] + math.pi / 2] for k, h in ((1, 0), (0.70, r * 0.60))]
        self.st.grid(name, np.array(rows), "glaze", "crystal", bind, part, closed=True, uv="norm", share="gem", inside=p, caps=(None, p + n * r * 0.85), dens=1.5)

    def vane(self, name, p, d, side, ln, w, bind, part, bend=None):
        """A thin silver feather that stands on its quill: seen from both sides, bowed back, a real point."""
        d, bend = unit(d), V(0, 0, 0) if bend is None else np.asarray(bend, float)
        side = unit(side - d * (side @ d))
        n = np.cross(side, d)
        for f in (1, -1):  # two faces that meet in a sharp edge, each with its keel
            rows = []
            for a, half in ((0.0, 0.34), (0.22, 0.84), (0.48, 1.0), (0.76, 0.66), (1.0, 0.04)):
                c = p + d * ln * a + bend * a * a
                rows.append([c + side * w / 2 * half * q + n * 0.018 * f * (1 - abs(q)) for q in (-1, 0, 1)])
            self.st.grid(f"{name}{f}", np.array(rows)[::-1], "silverp", "vane", bind, part, inside=p + d * ln * 0.5 - n * 5 * f, uv="norm", share="vane", dens=1.3)

    # ------------------------------------------------------------------------------------------------ the signature
    def pennant(self, name, path, width, side, style, inner, cut=0.30, wave=(0.05, 1.5, 0.0), rows=15, cols=7, sway=0.45, part="Proporce"):
        """A long pennant along `path` (its middle line): gathered at the frame, wide in the wind, a swallow tail at the end.
        Rigid with the frame at its root (the croup), toward its end it goes partly with the tail: it streams up when the
        tail lifts in a gallop, always away from the haunch."""
        x = np.linspace(0, 1, len(path))
        t = np.linspace(0, 1, 60)
        c = np.stack([np.interp(t, x, np.array(path)[:, k]) for k in range(3)], -1)
        for _ in range(60):
            c[1:-1] = (c[:-2] + c[2:] + 2 * c[1:-1]) / 4
        u, v = np.linspace(-1, 1, cols), np.linspace(0, 1, rows)
        s = v[:, None] * (1 - cut * (1 - np.abs(u))[None] * v[:, None] ** 6)
        at = lambda A: np.stack([np.interp(s, t, A[:, k]) for k in range(3)], -1)  # noqa: E731
        ax = unit(np.gradient(c, axis=0))
        sv = np.array([unit((1 - q) * np.asarray(side[0]) + q * np.asarray(side[1])) for q in t])
        sv = unit(sv - ax * (sv * ax).sum(-1, keepdims=True))
        nn = np.cross(ax, sv)
        nn *= np.sign(nn[:, 1:2])
        w = np.interp(s, *zip(*width))
        amp, turns, ph = wave
        z = amp * smooth(0.0, 0.35, s) * np.sin((s * turns + ph + 0.10 * u[None]) * 2 * math.pi)
        z = z + 0.035 * np.cos(u[None] * 2.5 * math.pi) * smooth(0.55, 0.0, s) * w / 0.5  # the gathers run out from the frame
        P0 = at(c) + at(sv) * (w / 2 * u[None])[..., None] + at(nn) * z[..., None]
        a0 = V(*path[0])

        def bind(pos):
            q = np.clip(np.linalg.norm(np.asarray(pos, float) - a0, axis=1) / np.linalg.norm(c[-1] - a0), 0, 1)
            k = (sway * smooth(0.25, 1.0, q))[:, None]
            return self.b_frame(pos) * (1 - k) + self.b_tail["Tail_1"](pos) * k
        N = at(nn)
        self.st.grid(name, P0[::-1], "velvet", style, bind, part, inside=P0.reshape(-1, 3).mean(0) - N.reshape(-1, 3).mean(0) * 6, fold=np.clip(0.5 - z[::-1] / 0.12, 0, 1), dens=0.8,
                     lining=dict(thick=0.018, style=inner, slot="velvet", density=0.35))

    def streamers(self):
        st, b = self.st, self.b_frame
        # the pad between the rear bow and the frame, over the old rosette
        v, t = np.linspace(0.12, 0.66, 8), np.linspace(-1, 1, 17)
        q = np.abs(t)[None]
        U = v[:, None] - 0.16 * q ** 2 * (v[:, None] / 0.66)
        P0, N = self.cr(U, t[None] * 0.60, 0.050 + 0.02 * smooth(0.0, 0.15, v)[:, None])
        st.plate("croup", P0[::-1], "velvet", "croup", self.b_croup, "Poduszka", L.grid_normals(P0, V(0, 1, 0.2))[::-1], thick=0.06, dens=1.1)
        # the frame: a flat silver arch right behind the pad
        a = np.linspace(-1, 1, 17) * (0.50 if not self.b else 0.42)
        mid, n = self.cr(0.54 - 0.45 * a ** 2, a, 0.105)
        for k in range(2):
            mid[1:-1] = (mid[:-2] + mid[2:] + 2 * mid[1:-1]) / 4
        fwd = unit(np.cross(np.gradient(mid, axis=0), n))
        fwd *= np.sign(fwd[:, 2:3])
        rows = np.array([mid - fwd * 0.055 - n * 0.02, mid - fwd * 0.045 + n * 0.035, mid + n * 0.055, mid + fwd * 0.045 + n * 0.035, mid + fwd * 0.055 - n * 0.02])
        st.plate("frame", rows[::-1], "silverp", "frame", b, "Rama", np.broadcast_to(n, rows.shape), thick=0.05, sides="tb", dens=1.0)
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            e = mid[-1 if sd > 0 else 0] * m
            if self.b:
                root = V(0.50, 3.56, 1.38)
                arm = [e, (e + root) / 2 + V(0, 0.05, 0.02), root]
                p1 = [root, V(0.62, 3.40, 1.9), V(0.86, 3.14, 2.7), V(1.12, 2.92, 3.7)]
                p2 = [root + V(0.10, -0.06, 0), V(0.86, 3.20, 1.9), V(1.20, 2.92, 2.6), V(1.45, 2.66, 3.3)]
                s1, s2 = (V(1, -0.35, 0), V(1, -0.25, 0)), (V(0.9, -0.6, 0), V(0.9, -0.5, 0))
            else:
                root, r0 = V(1.36, 3.02, 1.50), V(0.6, -0.75, 0)
                arm = [e, e + V(0.13, -0.02, 0.07), (e + root) / 2 + V(0.10, 0.06, 0.03), root]
                p1 = [root, V(1.50, 3.14, 2.0), V(1.74, 3.12, 3.2), V(2.02, 2.92, 4.6)]
                p2 = [root + V(0.0, -0.07, 0.0), V(1.37, 2.98, 1.9), V(1.42, 2.72, 2.8), V(1.60, 2.44, 3.8)]
                p3 = [root + r0 * 0.17, V(1.70, 2.84, 2.0), V(2.08, 2.66, 2.9), V(2.36, 2.46, 3.7)]
                s1, s2 = (V(1, -0.75, 0), V(1, -0.10, 0)), (V(0.8, -1.0, 0), V(1, -0.45, 0))
            st.tube(f"arm{sd}", [q * m for q in arm], 0.042, "silverp", "frame", b, "Rama", sides=6)
            r = unit(V(0.6, -0.75, 0))
            st.tube(f"spar{sd}", [(root - r * 0.17) * m, root * m, (root + r * 0.17) * m], 0.036, "silverp", "frame", b, "Rama", sides=6, share="spar")
            for i, h in enumerate((-0.19, 0.19)):
                self.coin(f"sparball{sd}{i}", (root + r * h) * m, r * m, 0.055, b, "Rama")
            self.pennant(f"cloud{sd}", [q * m for q in p2], ((0, 0.24), (0.25, 0.46), (0.7, 0.50), (1, 0.40)), [q * m for q in s2], "cloudp", "cloudin", 0.32, (0.06, 1.4, 0.45))
            self.pennant(f"pennant{sd}", [q * m for q in p1], ((0, 0.26), (0.18, 0.54), (0.65, 0.62), (1, 0.44)), [q * m for q in s1], "pennant", "pennantin", 0.28, (0.085, 1.9, 0.1), rows=18)
            if not self.b:
                self.pennant(f"streamer{sd}", [q * m for q in p3], ((0, 0.07), (0.3, 0.16), (1, 0.13)), [V(1, -0.6, 0) * m, V(1, -0.2, 0) * m], "streamer", "streamer", 0.10, (0.07, 1.6, 0.7), rows=13, cols=3)

    VANES = ((0.22, 0.45), (0.47, 0.60), (0.72, 0.78), (0.96, 0.98))

    def wingvanes(self):
        """A slim silver rail laid along the front edge of the wing, with four thin feathers of sheet silver standing on it,
        swept back like the wing itself, longer toward its bend, where they stand out past any rider. All on the wing's own bone."""
        st = self.st
        path = np.array([V(0.92, 4.95, -0.62), V(1.12, 5.22, -0.50), V(1.36, 5.24, -0.24), V(1.58, 5.12, 0.08), V(1.72, 4.98, 0.38)])
        s = np.linspace(0, 1, 26)
        c = np.stack([np.interp(s, np.linspace(0, 1, 5), path[:, k]) for k in range(3)], -1)
        for _ in range(6):
            c[1:-1] = (c[:-2] + c[2:] + 2 * c[1:-1]) / 4
        ax = unit(np.gradient(c, axis=0))
        up = V(0.30, 0.90, -0.55)
        e1 = unit(up - ax * (ax @ up)[:, None])
        e2 = np.cross(ax, e1)
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            th = np.radians(np.linspace(-40, 40, 17))
            d = (np.cos(th)[None, :, None] * e1[:, None] + np.sin(th)[None, :, None] * e2[:, None]) * m
            sh = L.Shell(st.m, L.face_mask(st.m, self.wings), np.repeat((c * m)[:, None], 17, 1), d, reach=0.9, soft=1.0)
            top = sh.R[:, 5:12].max(1)  # over the highest feather under the rail, in one smooth line
            fit = np.polyval(np.polyfit(s, top, 4), s)
            fit = fit + max(0.0, np.percentile(top - fit, 90))
            mid = c + e1 * (fit + 0.012)[:, None]
            i = np.linspace(0, 25, 11).round().astype(int)
            g, w = mid[i], 0.062 * np.sin(np.linspace(0.12, math.pi - 0.12, 11)) ** 0.5
            rows = np.array([g + e2[i] * (q * w)[:, None] + e1[i] * h for q, h in ((-1, -0.03), (0, 0.035), (1, -0.03))]) * m
            st.plate(f"rail{sd}", rows, "silverp", "wrail", self.b_wing[sd], "Skrzydla", np.broadcast_to(e1[i] * m, rows.shape), thick=0.06, sides="tblr", dens=1.0, share="rail")
            for k, (a, ln) in enumerate(self.VANES):
                q = lambda A: np.array([np.interp(a, s, A[:, j]) for j in range(3)])  # noqa: E731,B023
                p, x, y = q(mid), unit(q(ax)), unit(q(e1))
                self.vane(f"wvane{k}{sd}", (p + y * 0.01) * m, (y * (0.62 - 0.22 * a) + x * 0.80) * m, (x * 0.6 - y * 0.8) * m, ln, 0.16 + 0.12 * ln, self.b_wing[sd], "Skrzydla", (x * 0.10 - y * 0.03) * m)

    # ------------------------------------------------------------------------------------------------ chest and shoulders
    def on_chest(self, y, a, off):
        """The chest with its feather ends ironed out along each row: points and outward directions."""
        org, full = V(0, 0, -1.60), np.linspace(-80, 80, 33)
        r = np.zeros(np.broadcast(y, a).shape)
        y, a = np.broadcast_arrays(y, a)
        for i in np.ndindex(y.shape):
            f, _ = self.ch(np.full(33, y[i]), full)
            rr = np.linalg.norm((f - org)[:, [0, 2]], axis=1)
            c = np.polyfit((full / 80) ** 2, rr, 3)
            r[i] = np.polyval(c, (a[i] / 80) ** 2) + max(0, np.percentile(rr - np.polyval(c, (full / 80) ** 2), 85))
        t = np.radians(a)
        n = np.stack([np.sin(t), 0 * t, -np.cos(t)], -1)
        return np.stack([np.sin(t) * r, y, org[2] - np.cos(t) * r], -1) + n * np.asarray(off, float)[..., None], n

    def crescent(self):
        """A small silver crescent under the hackle, a pale crystal in its hollow; hung on a light leather breast strap."""
        st, b = self.st, self.b_chest
        for sd in (-1, 1):
            a = np.linspace(23.5, 78, 8)  # (its end lies under the horn of the crescent)
            y = 2.60 + 0.30 * ((a - 23.5) / 54.5) ** 1.3
            P0, N = self.on_chest(y[None] + np.array([[-0.065], [0.0], [0.065]]), a[None] * sd, np.array([[0.02], [0.035], [0.02]]) + 0 * a[None])
            st.plate(f"breaststrap{sd}", P0[:, ::-sd], "hide", "stirrupstrap", b, "Paski", N[:, ::-sd], thick=0.05, sides="tb", dens=1.0)
        q = np.linspace(-1, 1, 15)
        f = np.array([0.0, 0.5, 1.0])[:, None]
        hi, lo = 2.44 + 0.30 * np.abs(q) ** 1.7, 2.04 + 0.62 * np.abs(q) ** 1.45
        y = lo + (hi - lo) * f
        rows, nn = self.on_chest(y, q[None] * 28 * np.ones((3, 1)), np.broadcast_to(np.array([[0.06], [0.105], [0.075]]), y.shape))
        st.plate("crescent", rows, "silverp", "crescent", b, "Napiersnik", nn, thick=0.05, roll=0.014, sides="tb", dens=1.3)
        p, n = self.on_chest(np.array([2.58]), np.array([0.0]), np.array([0.075]))
        self.gem("crystal", p[0], n[0], 0.085, b, "Napiersnik", 1.45)
        rr = [[p[0] - n[0] * 0.05 + (V(1, 0, 0) * math.cos(t) + V(0, 1, 0) * math.sin(t) * 1.42) * r + n[0] * h for t in np.linspace(0, 2 * math.pi, 9)[:-1]] for r, h in ((0.13, 0), (0.125, 0.055), (0.085, 0.060))]
        st.grid("setting", np.array(rr), "goldp", "nail", b, "Napiersnik", closed=True, uv="norm", inside=p[0], dens=1.2)

    # the pad: rows of (height, |x| in the middle, at the front edge, at the rear edge), the middle and half length along z
    PAD = (((2.76, 1.22, 0.95, 1.18), (3.16, 1.30, 0.95, 1.17), (3.62, 1.24, 0.88, 1.03), (4.00, 0.92, 0.66, 0.76)), -1.55, 0.56)
    # the leaf under it: z, its lower edge, its upper edge, |x| low / in the middle / high
    LEAF = ((-2.08, 2.60, 2.98, 1.08, 1.08, 1.00), (-1.94, 2.46, 3.06, 1.20, 1.20, 1.08), (-1.76, 2.36, 3.08, 1.26, 1.24, 1.13), (-1.56, 2.31, 3.08, 1.29, 1.26, 1.15),
            (-1.36, 2.28, 3.08, 1.28, 1.26, 1.15), (-1.18, 2.26, 3.08, 1.25, 1.24, 1.14), (-1.04, 2.27, 3.04, 1.21, 1.21, 1.12), (-0.94, 2.34, 2.94, 1.17, 1.17, 1.11),
            (-0.86, 2.48, 2.80, 1.14, 1.14, 1.10))

    def shoulders(self):
        """Two light layers over each shoulder, quilted cloth over a leaf of leather: they hide the old blue breast straps and
        end clear of the boots. The leaf goes half with the leg and runs back past the pad: the coat of the leg, which folds up
        behind the pad in a gallop, stays under its smooth face in every pose (measured in the leaf's own frame)."""
        st, q = self.st, np.linspace(-1, 1, 9)
        for sd in (-1, 1):
            prof, zm, zl = self.PAD
            rows = []
            for i, (y, xm, xf, xb) in enumerate(prof):
                edge = np.where(q < 0, xf, xb)
                z = zm + zl * q * (0.80 if i == 3 else 1.0)
                dip = 0.32 * np.abs(q) ** 1.5 if i == 0 else -0.14 * np.abs(q) ** 2 * (i / 3)
                rows.append(np.stack([sd * (edge + (xm - edge) * (1 - np.abs(q) ** 2.8)), y + dip, z], -1))
            pad = np.array(rows)
            t = np.array(self.LEAF)
            leaf = np.array([np.stack([sd * np.array([np.interp(k, (0, 0.5, 1), r[3:]) for r in t]), t[:, 1] * (1 - k) + t[:, 2] * k, t[:, 0]], -1)
                             for k in (0, 0.33, 0.67, 1)])
            leg, top = self.rigid(V(1.21 * sd, 2.68, -1.56), self.shoulder_skin, 40), self.b_strap[sd]
            half = lambda pos, leg=leg, top=top: leg(pos) * 0.50 + top(pos).mean(0) * 0.50  # noqa: E731
            for k, rows, b in ((0, pad, top), (1, leaf, half)):
                nn = L.grid_normals(rows, V(sd, 0.2, 0))
                st.plate(f"lame{k}{sd}", rows[:, ::-sd], "hide" if k else "velvet", "shoulderlow" if k else "shoulder", b, "Naramienniki", nn[:, ::-sd], thick=0.05, roll=0.012,
                         sides="tblr", dens=1.1)

    # ------------------------------------------------------------------------------------------------ head
    def browband(self):
        """A thin silver band round the brow, two small vanes behind each eye."""
        st, b = self.st, self.b_head
        a = np.linspace(-180, 180, 21)[:-1]
        y0 = 5.50 - 0.05 * np.cos(np.radians(a))
        lo, _ = self.bw(y0, a, -0.055)  # drawn in among the feathers, not a hoop round them
        out = unit((lo - lo.mean(0)) * [1, 0, 1])
        rows = np.array([lo - out * 0.03 + V(0, -0.01, 0), lo + out * 0.012, lo + V(0, 0.05, 0) + out * 0.022, lo + V(0, 0.10, 0) + out * 0.004, lo + V(0, 0.105, 0) - out * 0.04, lo + V(0, -0.01, 0) - out * 0.03])
        st.grid("browband", rows, "silverp", "rail", b, "Korona", closed=True, uv="norm", inside=rows.reshape(-1, 3).mean(0), dens=1.2)
        self.gem("browgem", rows[2, 10], out[10], 0.055, b, "Korona", 1.3)
        for sd in (-1, 1):
            for k, (deg, ln, rise) in enumerate(((98, 0.44, 0.28), (122, 0.34, 0.08))):
                i = int(np.argmin(np.abs(a - deg * sd)))
                self.vane(f"bvane{k}{sd}", rows[2, i] - out[i] * 0.01, unit(V(0.30 * sd, rise, 0.85)), V(0, 1, -0.3), ln, 0.12, b, "Korona", V(0.05 * sd, 0.02, 0))

    def cuffs(self):
        """A cloth band wound round every ankle, a thin silver ring over its end and one small vane that lies back along the leg."""
        st = self.st
        for sd in (-1, 1):
            for front in (True, False):
                sh, skin = self.limb(sd, front)
                t = np.linspace(0, 1, 13)[:-1]
                g = np.array([sh.at(h, t, o) for h, o in ((0.16, 0.0), (0.17, 0.028), (0.62, 0.028), (0.63, 0.0))])
                c = g.reshape(-1, 3).mean(0)
                b = self.rigid(c, skin, 60)
                st.grid(f"greave{sd}{front}", g, "velvet", "cuff", b, "Nagolenniki", closed=True, uv="norm", inside=c, share="cuff", dens=0.9)
                g = np.array([sh.at(h, t, o) for h, o in ((0.55, 0.025), (0.555, 0.068), (0.635, 0.068), (0.64, 0.0))])
                st.grid(f"greaver{sd}{front}", g, "silverp", "rail", b, "Nagolenniki", closed=True, uv="norm", inside=c + V(0, 0.15, 0), share="cuffring", dens=1.0)
                p = sh.at(0.58, (0.25 * sd) % 1.0, 0.05)
                self.vane(f"greavev{sd}{front}", p, V(0.20 * sd, 0.55, 0.80), V(0, 0.8, -0.55), 0.34, 0.12, b, "Nagolenniki", V(0.05 * sd, 0.02, 0.02))

    def signature(self):
        self.streamers()
        self.wingvanes()
        self.crescent()
        self.shoulders()
        self.browband()
        self.cuffs()

    def build(self):
        st = super().build()
        for p in st.pieces:  # these unfold when a leg swings: shade baked at rest would show there as black patches
            p.no_ao = p.name.startswith(("strapend", "armpit", "chape", "keeper"))
        return st


CLOSE = [("rama i proporce", 150, 28, (0.2, 3.3, 1.9), 4.4), ("listki na skrzydle", 60, 14, (1.2, 5.2, -0.1), 2.4), ("poduszka na zadzie", 178, 36, (0, 3.6, 1.0), 2.6),
         ("siodlo i strzemie", 90, 10, (0.8, 3.2, 0.0), 2.6), ("polksiezyc na piersi", 12, 4, (0, 2.6, -2.4), 2.4), ("opaska", 48, 14, (0, 5.4, -2.2), 2.0),
         ("naramiennik", 60, 8, (1.0, 2.9, -1.4), 2.4), ("strzemie od przodu", 38, 12, (1.05, 3.4, -0.4), 1.9)]


if __name__ == "__main__":
    B.run(SkyGriffin, styles, "gear_mountskin_griffin_sky", "Gryf Niebios", "art/mounts/gear/gear_mountskin_griffin_sky.glb", "v2", CLOSE)
