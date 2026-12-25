"""The ready base of every rich horse set (kon_pogromca.py was the first; recipe in README, "The next horse set"): the
shells of the horse, the war saddle, girth, stirrups and flank skirt that hide the horse's own tack, their weights,
their styles and the command line. All of it is fitted to the two riders and to the 18 poses of `lux_board`: a new set
takes it as it is and adds only its signature (`HorseSet.signature`), its colours (`base_styles`) and its flap motif.

How a set makes the base its own (all in its own file, see kon_pogromca.py):
  colours    st = base_styles(cloth, cloth_l, motif=...); then replace any entry: st["cantle"], st["pommel"], st["lining"],
             st["guard"] = flank_plate(fill=..., window=..., rib=...): three choices that make the flank plate the set's own.
  plates     the flank plate's shape is the PLATE_* block of HorseSet, the stirrup's the BALL .. BOW_IN block; a subclass may
             set its own values there (class X(HorseSet): PLATE_TIP = 1.98), then `--only measure` must pass again.
  ornaments  signature() builds the set's own pieces; skirt_trim(sd, bind) hangs an edging under the flank plate: take its
             points from self.plate_low(degrees, up, off), so it follows the pointed edge whatever the PLATE_* values are."""

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402

G, K, P, ZL, MG = L.G, L.K, L.P, L.ZL, L.MG

STEEL, STEEL_D, STEEL_E = "#7F868D", "#565C64", "#C4CAD0"
HIDE = "#4A3022"
HIDE_D = "#2C1D15"
BRASS = "#A98648"


for _s, _p in (("scale", (0.52, 0.0, 0.0, 0.0)), ("bone", (0.55, 0.0, 0.0, 0.0)), ("felt", (0.92, 0.0, 0.0, 0.0)),
               ("hide", (0.62, 0.0, 0.0, 0.0)), ("plate", (0.58, 0.55, 0.0, 0.0)), ("nail", (0.40, 0.85, 0.0, 0.0)),
               ("chain", (0.86, 0.35, 0.0, 0.0)), ("tread", (0.80, 0.40, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p



# ---------------------------------------------------------------------------------------------------------- styles
def steel(seed, soot=(), dents=5, layers=(), rivets=None, rim_w=0.022, col=STEEL, dens=1.0, wear=26):
    lay = [ZL.lay_oxidation(seed, 0.20), L.lay_dents(dents, seed)] + list(layers)
    if rivets:
        lay.append(ZL.lay_rivets(**dict(dict(offset=0.05, spacing=0.13, size=(0.013, 0.021), col=STEEL_E, seed=seed,
                                             skip=0.06, jitter=0.35), **rivets)))
    lay.append(ZL.lay_plate_wear(seed + 30, wear, 0.34, 0))
    lay.append(L.lay_edge_wear(seed=seed))
    if soot:
        lay.append(L.lay_soot(soot, seed))
    return dict(kind="steel", col=col, rim_col="#A7AEB5", rim_w=rim_w, recess=1.6, grime=0.45, density=dens, layers=lay)


def leather(col=HIDE, seed=1, layers=(), stitch=True, rub=0.35, rub_col="#8E6A48"):
    lay = [L.lay_rub(rub, rub_col, seed)]
    if stitch:
        lay.append(L.lay_stitches((0.035,), seed=seed))
    return dict(kind="leather", col=col, layers=lay + list(layers))


def base_styles(cloth="#1E2A44", cloth_l="#2A3650", motif=None, guard=None):
    """Styles of every piece of the base. A set starts from this dict and overrides what it wants to look its own
    (`cantle`, `pommel`, `lining`, `fringe`); `motif` = a painter layer tooled into both flaps (`lay_tooled`);
    `guard` = the style of the flank plate from `flank_plate(...)`; without it the plate is bare steel, for tests only."""
    st = {}
    st["cantle"] = steel(18, dents=5, wear=30, rivets=dict(where="top", offset=0.05, spacing=0.10, col=BRASS))
    st["pommel"] = steel(19, dents=3, wear=16, rivets=dict(where="top", offset=0.045, spacing=0.09, col=BRASS))
    st["stirrup"] = steel(20, dents=1, wear=10, col="#5E646B")
    st["tread"] = steel(21, dents=0, wear=0, col="#4A5057", layers=[lay_grip()])
    # chains: old iron, dark and matt; polished links read as white crumbs from the player's camera
    st["iron"] = dict(kind="cloth", col="#2B2E32", weave=0.0, mottle=0.10, fold_amount=0.0, edge_light=0.0, layers=[lay_link()])
    st["seat"] = leather("#4A3426", 1, layers=[lay_pads()], rub=0.40, rub_col="#8A7054")
    st["padded"] = leather("#4A3426", 2, layers=[lay_quilt()], rub_col="#8A7054")
    st["flap"] = leather("#4C2F20", 3, layers=[L.lay_stitches((0.07,), seed=4)], rub=0.42)
    for sd in (-1, 1):  # the big flaps: the horse's front lies at su < 0 on the right side, > 0 on the left
        lay = [L.lay_stitches((0.15,), seed=4)] + ([motif(-sd)] if motif else []) + [lay_calf(-sd), lay_light_rim()]
        st["flap%d" % sd] = leather("#4C2F20", 3, layers=lay, stitch=False, rub=0.30)
    st["skirt"] = leather("#3A2418", 6, layers=[lay_plain()], stitch=False, rub=0.0)
    st["guard"] = guard or steel(56, dents=4, rivets=dict(where="top", offset=0.095, spacing=0.13), layers=[lay_rib()])
    st["strap"] = leather(HIDE_D, 4, rub=0.30)
    st["hanger"] = leather("#4C2F20", 8, layers=[lay_light_rim(0.038, "#8E6A48"), L.lay_stitches((0.052,), seed=8), lay_rivet(0.17),
                                                 lay_rivet(0.88)], stitch=False, rub=0.0)
    st["knee"] = leather("#4C2F20", 9, layers=[lay_light_rim(0.075), L.lay_stitches((0.105,), seed=9)], stitch=False, rub=0.35)
    st["leathers"] = leather("#5A3A28", 10, layers=[lay_light_rim(0.016, "#8E6A48")], stitch=False, rub=0.25)
    st["bowrim"] = leather(HIDE_D, 7, layers=[lay_bow_rim()], stitch=False, rub=0.0)
    st["lining"] = dict(kind="cloth", col=cloth, weave=0.09, weave_period=0.028, diag=True, mottle=0.12, slub=0.04,
                        fold_amount=0.42, layers=[ZL.lay_wool_folds(0.25, 0.06), ZL.lay_wear(0.25, 0.12)])
    st["fringe"] = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0, col=cloth_l, mottle=0.12,
                        layers=[lay_threads(), lay_singed()])
    st["nail"] = dict(kind="brass", col=BRASS, patina=0.45)
    return st


def lay_light_rim(width=0.105, col="#94714C"):
    """The turned and polished edge of thick leather: a paler rounded rim with a groove inside it. (The first 0.05 of a
    plate's canvas is its turned-in edge.)"""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(14))
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)
        k = 1 - smooth(width - 0.014, width, d)
        cv.img = L.mix(cv.img, col, k * np.clip(0.62 + 0.5 * n, 0.2, 0.9))
        g = np.exp(-((d - width - 0.010) / 0.010) ** 2)
        cv.mul(1 - 0.45 * g)
        cv.hgt = cv.hgt + 0.7 * k - 0.5 * g
    return f


def lay_bow_rim(col="#A07C58"):
    """The leather rolled over the edge of a bow: a sewn seam along both sides of it, the crown worn pale and smooth by hands
    and saddlecloths, the feet dark. (U goes round the roll, V along it, 0.5 = the top of the bow.)"""
    def f(cv):
        r = np.random.default_rng(53)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.09), r)
        g = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.018), r)
        top = np.exp(-((cv.V - 0.5) / 0.17) ** 2)
        cv.mul(1.10 + 0.14 * n - 0.22 * smooth(0.24, 0.46, np.abs(cv.V - 0.5)))
        cv.img = L.mix(cv.img, col, np.clip(top * (0.50 + 0.30 * n + 0.18 * g), 0, 0.62))
        cr = np.exp(-((np.modf(cv.V * 19 + 0.5 * n + 9)[0] - 0.5) / 0.045) ** 2) * np.clip(0.3 + n, 0, 1)
        cv.mul(1 - 0.22 * cr)  # creases where the leather was bent round the bow
        for u in SEAMS:
            d = (np.abs(cv.U - u) * cv.W) if cv.W else cv.U
            k = np.exp(-(d / 0.010) ** 2)
            on = np.modf(cv.sv / 0.045 + 50)[0]
            on = (on > 0.25) & (on < 0.80)
            cv.mul(1 - 0.45 * k)
            cv.img = L.mix(cv.img, "#A08A60", k * on * 0.95)
            cv.hgt = cv.hgt - 0.5 * k + 0.9 * k * on
    return f


SEAMS = (0.3, 0.7)


def lay_link(core="#17191C", edge="#868E96", width=0.15):
    """Iron links: the outer ridge of the wire rubbed pale (1-1.5 tones over the flanks), the inner side dark and matt, so
    each link draws its own ring. (U goes round the wire: 0 and 1 = the outer ridge, 0.5 = inside the ring.)"""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.02), np.random.default_rng(61))
        d = np.minimum(cv.U, 1 - cv.U)
        cv.img = L.mix(cv.img, core, smooth(0.20, 0.36, d) * 0.92)
        k = 1 - smooth(width * 0.55, width, d + 0.02 * n)
        cv.img = L.mix(cv.img, edge, k * np.clip(0.88 + 0.22 * n, 0, 1))
        cv.hgt = cv.hgt + 0.5 * k
    return f


def lay_grip(pitch=0.062, dark="#23272B", pale="#8A929A"):
    """The top of a stirrup's tread: rows of raised lozenges that hold the sole, a plain raised border, dirt between them, the
    middle (where the ball of the foot turns) rubbed flat and a little paler. Dark: it faces the sky and must not shine."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(83))
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)
        y = cv.sv / (pitch * 0.62)
        i = np.floor(y)
        x = cv.su / pitch + 0.5 * (i % 2)
        q = np.abs(x - np.round(x)) * 2 + np.abs(y - i - 0.5) * 1.5
        on = smooth(0.030, 0.036, d)
        k = (1 - smooth(0.55, 0.78, q)) * on
        worn = np.exp(-(cv.su / 0.13) ** 2 - ((cv.sv - cv.H * 0.52) / 0.12) ** 2) * np.clip(0.8 + 0.5 * n, 0, 1)
        cv.img = L.mix(cv.img, dark, on * (1 - k) * (0.85 - 0.45 * worn))
        cv.img = L.mix(cv.img, pale, k * np.clip(0.25 + 0.45 * worn + 0.2 * n, 0, 0.8))
        cv.img = L.mix(cv.img, pale, np.exp(-((d - 0.014) / 0.010) ** 2) * np.clip(0.30 + 0.35 * n, 0, 0.6))
        cv.hgt = cv.hgt + 1.1 * k * (1 - 0.5 * worn) + 0.6 * (1 - on)
    return f


def lay_plain(edge="#6E4E36"):
    """The leather behind the flank plate's straps: smooth and dark, a soft sheen on its round shoulder, no lines. What shows
    between sole and plate is the front strap (`hangers`); this only closes the pocket behind it."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), np.random.default_rng(41))
        cv.mul(0.92 + 0.10 * n)
        cv.img = L.mix(cv.img, edge, np.exp(-((cv.V - 0.80) / 0.10) ** 2) * np.clip(0.30 + 0.25 * n, 0, 0.5))
    return f


def lay_calf(front):
    """Where the rider's calf and heel rub: a polished pale patch at the front of the flap with fine creases, grime round it."""
    def f(cv):
        r = np.random.default_rng(23)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), r)
        m = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.02), r)
        x, y = cv.su * front / cv.W, cv.sv / cv.H
        d = np.hypot((x - 0.27 - 0.10 * (y - 0.4)) / 0.15, (y - 0.40) / 0.34) + 0.22 * n
        k = 1 - smooth(0.55, 1.05, d)
        cv.mul(1 - 0.22 * np.exp(-((d - 1.15) / 0.18) ** 2))
        cv.img = L.mix(cv.img, "#8B6446", k * np.clip(0.52 + 0.10 * m, 0, 0.7))
        cr = np.exp(-(np.sin((y * 34 + 5 * n + x * 8)) / 0.16) ** 2) * k * np.clip(n, 0, 1)
        cv.mul(1 - 0.20 * cr)
        cv.hgt = cv.hgt * (1 - 0.6 * k) - 0.25 * cr
    return f


def lay_tooled(front, figure, cut, box=(-0.29, 0.25, 0.09, 0.66), ground="#2B1910", raised="#7A5236"):
    """A figure tooled into the flap: the ground round it is beaten down dark and pricked, the figure stands up paler,
    its lines are cut. `figure(d, at)` fills polygons, `cut(d, at)` draws lines on an ImageDraw; `at(x, y)` takes the
    figure's own frame (x 0..1 toward the horse's head, y 0..1 up) and gives pixels, `at.s` is pixels a unit.
    box: x from the middle (+ forward), y from the bottom edge, in fractions of the flap; about two fifths of it."""
    from PIL import Image, ImageDraw

    def f(cv):
        q = 6
        x0, x1, y0, y1 = box[0] * cv.W, box[1] * cv.W, box[2] * cv.H, box[3] * cv.H

        def at(x, y):
            su, sv = (x0 + x * (x1 - x0)) * front, y0 + y * (y1 - y0)
            a, b = cv.px(su, sv)
            return a * q, b * q
        at.s = (x1 - x0) * cv.ppu * q

        def mask(fn):
            im = Image.new("L", (cv.w * q, cv.h * q), 0)
            fn(ImageDraw.Draw(im), at)
            return np.asarray(im.resize((cv.w, cv.h), Image.BOX), np.float32) / 255
        fig, line = mask(figure), mask(cut)
        px = max(1.0, cv.ppu * 0.012)
        soft = K.blur(fig, px * 1.6)
        near = np.clip(K.blur(fig, cv.ppu * 0.035) * 3.2, 0, 1) * (1 - fig)  # beaten down close to the figure only
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.018), np.random.default_rng(31))
        cv.img = L.mix(cv.img, ground, near * (0.72 + 0.25 * (n > 0.2)))
        lit = np.clip(0.55 + 0.45 * soft + 0.22 * n, 0, 1)
        cv.img = L.mix(cv.img, raised, fig * 0.80 * lit)
        up = np.clip(soft - np.roll(soft, int(round(px * 2)), 0), -1, 1)  # light from above on the rounded edge
        cv.mul(1 - 0.55 * up * fig)
        cv.img = L.mix(cv.img, ground, line * 0.85)
        cv.hgt = cv.hgt + 1.2 * soft - 0.8 * near - 0.7 * line
    return f


def lay_singed():
    """Cloth burnt from its free end (V 0): black, a brown scorch line, then the clean colour."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.03), np.random.default_rng(17))
        v = cv.V + 0.16 * n
        cv.img = L.mix(cv.img, "#6B4526", np.exp(-((v - 0.52) / 0.12) ** 2) * 0.6)
        cv.img = L.mix(cv.img, "#0D0B0A", 1 - smooth(0.25, 0.52, v))
    return f


def lay_flute_mid(width=0.045):
    def f(cv):
        d = np.abs(cv.su)
        cv.mul(1 + 0.30 * np.exp(-(d / (width * 0.4)) ** 2) - 0.22 * np.exp(-((d - width) / (width * 0.5)) ** 2))
        cv.hgt = cv.hgt + 0.9 * np.exp(-(d / (width * 0.6)) ** 2)
    return f


def lay_rib(width=0.055, col=STEEL, crest="#D3D9DE"):
    """The ridge down the flank plate: a band of the plate's own metal over whatever is let into it, a worn bright crest, one
    side in the light and one in the shade, a dark groove along both edges. (`skirt` keeps su 0 on the fold.)"""
    def f(cv):
        d = np.abs(cv.su)
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(71))
        k = 1 - smooth(width - 0.008, width + 0.004, d)
        cv.img = L.mix(cv.img, col, k)
        cv.mul(1 + k * (0.10 * n - 0.16 * smooth(0, 0.02, d)))
        cv.img = L.mix(cv.img, crest, np.exp(-(d / 0.011) ** 2) * np.clip(0.75 + 0.4 * n, 0, 1))
        g = np.exp(-((d - width - 0.012) / 0.010) ** 2)
        cv.mul(1 - 0.60 * g)
        cv.hgt = cv.hgt * (1 - k) + k * 1.1 + 0.6 * np.exp(-(d / 0.014) ** 2) - 0.6 * g
    return f


# ---- the face of the flank plate, set per set: flank_plate(window=, fill=, rib=) and nothing else has to be painted
WINDOWS = {  # signed distance (studs, > 0 inside) of what is let into the plate; the ridge runs down su 0
    "box": lambda: L.box_region(-0.62, 0.62, 0.25, 0.70, 0.07),  # one wide window, the breastplate's frame
    "halves": lambda: _both(0.31, 0.23, 0.47, 0.23),  # an almond on each side of the rib
    "band": lambda: L.box_region(-0.70, 0.70, 0.36, 0.60, 0.03),  # a low girdle, more metal
    "lozenge": lambda: _lozenge(0.50, 0.47, 0.30)}  # a diamond behind the rib


def _both(x, rx, y, ry):
    def f(cv):
        a = (np.abs(cv.su) / cv.W - x) / rx
        b = (cv.sv / cv.H - y) / ry
        return (1 - (np.abs(a) ** 1.6 + np.abs(b) ** 1.6) ** (1 / 1.6)) * min(rx * cv.W, ry * cv.H)
    return f


def _lozenge(rx, y, ry):
    def f(cv):
        return (1 - np.abs(cv.su) / cv.W / (rx * 0.62) - np.abs(cv.sv / cv.H - y) / ry) * ry * cv.H * 0.8
    return f


def lay_window(region, fill, frame="#A9B0B6", fw=0.020):
    """Cut the plate out inside `region` and let `fill` (any painter layer) in a little deeper, in a raised `frame`."""
    def f(cv):
        d = region(cv)
        img, hgt = cv.img.copy(), cv.hgt.copy()
        cv.hgt = np.zeros_like(cv.hgt)
        fill(cv)
        k = (d > 0)[..., None]
        cv.img = np.where(k, cv.img * (1 - 0.6 * np.exp(-np.clip(d, 0, None) / 0.03))[..., None], img)
        cv.hgt = np.where(d > 0, cv.hgt - 0.5, hgt)
        fr = np.abs(d + fw / 2) < fw / 2
        lit = 0.8 + 0.4 * np.sin(np.clip(-d / fw, 0, 1) * math.pi)
        cv.img = np.where(fr[..., None], P.hexf(frame)[None, None, :] * lit[..., None], cv.img)
        cv.hgt = np.where(fr, 0.8, cv.hgt)
        cv.mul(1 - 0.4 * np.exp(-((d + fw + 0.008) / 0.008) ** 2))
    return f


def fill_mail(col="#5B6168", dark="#15171A", size=0.052):
    """Riveted mail: rows of rings, every other row half a ring on."""
    def f(cv):
        y = cv.sv / (size * 0.72)
        i = np.floor(y)
        x = cv.su / size + 0.5 * (i % 2)
        a, b = x - np.round(x), y - i - 0.5
        q = np.hypot(a, b * 0.85)
        k = np.exp(-((q - 0.36) / 0.11) ** 2)
        cv.img = L.mix(np.broadcast_to(P.hexf(dark), cv.img.shape).copy(), col, k * (0.75 + 0.5 * b))
        cv.hgt = cv.hgt + 0.9 * k
    return f


def fill_quilt(col="#5A3423", period=0.13):
    """Padded leather or cloth, quilted in diamonds."""
    def f(cv):
        cv.img = np.broadcast_to(P.hexf(col), cv.img.shape).copy()
        a, b = (cv.su + 0.8 * cv.sv) / period, (cv.su - 0.8 * cv.sv) / period
        da, db = np.abs(a - np.round(a)), np.abs(b - np.round(b))
        puff = np.sqrt(np.clip(np.sin(np.pi * da) * np.sin(np.pi * db), 0, 1))
        cv.mul(0.55 + 0.75 * puff)
        k = 1 - smooth(0.09, 0.13, np.hypot(da, db))
        cv.img = L.mix(cv.img, BRASS, k * 0.9)
        cv.hgt = cv.hgt + 1.4 * puff + 0.8 * k
    return f


def fill_engraved(ground="#1F2A36", line="#C9A45A", turns=3.2):
    """Blued (or browned, or blackened) metal with an inlaid scroll: a running wave with a curl in every bend."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.08), np.random.default_rng(77))
        cv.img = np.broadcast_to(P.hexf(ground), cv.img.shape).copy()
        cv.mul(1 + 0.18 * n)
        x, y = np.abs(cv.su) / cv.W * turns * 2, (cv.sv / cv.H - 0.47) * cv.H / 0.11
        w = np.exp(-((y - np.sin(x * math.pi)) / 0.20) ** 2)
        c = np.floor(x) + 0.5  # the bends
        up = np.where(np.floor(x) % 2 == 0, -0.25, 0.25)
        px, py = (x - c) * cv.W / (turns * 2) / 0.11, y - up
        q, a = np.hypot(px, py), np.arctan2(py, px) / (2 * math.pi)
        m = np.modf(q * 1.6 - a * np.sign(up) + 4)[0]
        curl = np.exp(-((m - 0.5) / 0.16) ** 2) * (q < 0.95)
        k = np.clip(np.maximum(w, curl), 0, 1)
        cv.img = L.mix(cv.img, line, k * np.clip(0.8 + 0.3 * n, 0, 1))
        cv.hgt = cv.hgt + 0.6 * k
    return f


def lay_rib_rope(col="#8C8F92", dark="#26282B", width=0.050, pitch=0.095):
    """The ridge as a twisted cable of steel, bronze or thick cord."""
    def f(cv):
        d = np.abs(cv.su)
        k = 1 - smooth(width - 0.006, width + 0.004, d)
        t = np.modf(cv.sv / pitch + cv.su / width * 0.45 + 20)[0]
        s = np.sin(math.pi * t)
        cv.img = L.mix(cv.img, col, k)
        cv.mul(1 + k * (0.75 * s - 0.55 - 0.35 * (d / width) ** 2))
        cv.img = L.mix(cv.img, dark, k * np.exp(-(np.minimum(t, 1 - t) / 0.10) ** 2))
        cv.mul(1 - 0.6 * np.exp(-((d - width - 0.012) / 0.010) ** 2))
        cv.hgt = cv.hgt * (1 - k) + k * (0.4 + 1.1 * s)
    return f


def lay_rib_studs(band=HIDE_D, col=BRASS, width=0.058, pitch=0.105):
    """The ridge as a leather band under a row of big domed nails."""
    def f(cv):
        d = np.abs(cv.su)
        k = 1 - smooth(width - 0.006, width + 0.004, d)
        cv.img = L.mix(cv.img, band, k)
        cv.mul(1 - 0.5 * np.exp(-((d - width - 0.010) / 0.010) ** 2))
        t = (cv.sv / pitch - np.floor(cv.sv / pitch) - 0.5) * pitch
        q = np.hypot(cv.su, t)
        n = 1 - smooth(0.032, 0.037, q)
        cv.img = L.mix(cv.img, col, n)
        cv.mul(1 + n * (0.35 - 0.9 * (np.hypot(cv.su + 0.008, t - 0.012) / 0.037) ** 2))
        cv.hgt = cv.hgt * (1 - k) + 0.3 * k + 1.5 * n * np.sqrt(np.clip(1 - (q / 0.037) ** 2, 0, 1))
    return f


def lay_rib_blade(col="#B9C0C6", dark="#4A5057", width=0.13):
    """The ridge as a spearhead laid point down on the plate: broad at the top third, a bright edge, a dark socket above it."""
    def f(cv):
        v = cv.sv / cv.H
        w = width * np.interp(v, (0.02, 0.50, 0.66, 0.72, 1.0), (0.05, 0.92, 1.0, 0.40, 0.34))
        d = np.abs(cv.su)
        k = 1 - smooth(w - 0.006, w + 0.003, d)
        side = np.where(cv.su > 0, 1.12, 0.78)
        cv.img = L.mix(cv.img, col, k * (v < 0.72))
        cv.img = L.mix(cv.img, dark, k * (v >= 0.72))
        cv.mul(1 + k * (side - 1))
        cv.img = L.mix(cv.img, "#E8ECEF", k * (v < 0.70) * np.exp(-((d - w + 0.012) / 0.008) ** 2) * 0.8)
        cv.mul(1 - 0.6 * np.exp(-((d - w - 0.012) / 0.011) ** 2))
        cv.hgt = cv.hgt * (1 - k) + k * (0.6 + 1.0 * (1 - d / np.maximum(w, 0.02)))
    return f


def flank_plate(fill, window="box", rib=None, metal=STEEL, frame="#A9B0B6", rivets=STEEL_E, **kw):
    """The style `guard` of a set. `fill`: a painter layer let into the window (fill_mail, fill_quilt, fill_engraved, an
    L.lay_scales over the whole field, or your own); `window`: a name in WINDOWS or your own region; `rib`: the ornament on
    the ridge (lay_rib, lay_rib_rope, lay_rib_studs, lay_rib_blade); the rest goes to `steel` (soot, dents, wear)."""
    region = WINDOWS[window]() if isinstance(window, str) else window
    return steel(kw.pop("seed", 56), layers=[lay_window(region, fill, frame), rib or lay_rib(col=metal)], col=metal,
                 rivets=dict(where="top", offset=0.095, spacing=0.13, col=rivets), **kw)


def lay_rivet(v=0.24, size=0.024, col=BRASS):
    """One brass rivet in the middle of a strap, `v` of its length up."""
    def f(cv):
        d = np.hypot(cv.su, cv.sv - v * cv.H)
        k = 1 - smooth(size - 0.004, size, d)
        cv.mul(1 - 0.5 * np.exp(-((d - size - 0.006) / 0.008) ** 2))
        cv.img = L.mix(cv.img, col, k)
        cv.img = L.mix(cv.img, "#F0DCA0", k * np.exp(-(np.hypot(cv.su + 0.006, cv.sv - v * cv.H - 0.008) / 0.008) ** 2))
        cv.hgt = cv.hgt + 1.4 * k
    return f


def lay_pads():
    """The quilted seat: stitched channels."""
    def f(cv):
        a = cv.sv / 0.17
        m = np.abs(a - np.round(a))
        k = np.exp(-(m / 0.06) ** 2) * (np.abs(cv.su) < cv.half * 0.62)
        cv.mul((0.86 + 0.32 * np.clip(m * 2, 0, 1)) * (1 - 0.45 * k))
        cv.hgt = cv.hgt - 0.9 * k
    return f


def lay_quilt(period=0.155, border=0.085):
    """The padded inner face of a bow: diamonds quilted down to a button at every crossing, inside a plain sewn border."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.07), np.random.default_rng(37))
        a, b = (cv.su + 0.8 * cv.sv) / period, (cv.su - 0.8 * cv.sv) / period
        da, db = np.abs(a - np.round(a)), np.abs(b - np.round(b))  # 0 on a seam .. 0.5 in the middle of a diamond
        d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)
        on = smooth(border, border + 0.012, d)
        puff = np.sqrt(np.clip(np.sin(np.pi * da) * np.sin(np.pi * db), 0, 1))
        seam = np.exp(-(np.minimum(da, db) / 0.045) ** 2)
        cv.mul(1 + on * (0.32 * puff - 0.12 + 0.10 * n))
        cv.img = L.mix(cv.img, "#8B6446", on * smooth(0.55, 1.0, puff) * np.clip(0.25 + 0.4 * n, 0, 0.5))
        cv.mul(1 - 0.55 * seam * on)
        k = np.hypot(da, db)
        knob = (1 - smooth(0.075, 0.105, k)) * on
        cv.mul(1 - 0.45 * np.exp(-((k - 0.13) / 0.04) ** 2) * on)
        cv.img = L.mix(cv.img, BRASS, knob * 0.85)
        g = np.exp(-((d - border) / 0.010) ** 2)
        cv.mul(1 - 0.45 * g)
        cv.hgt = cv.hgt + on * (1.5 * puff - 0.9 * seam) + 1.0 * knob - 0.6 * g
    return f


def lay_threads():
    def f(cv):
        r = np.random.default_rng(3)
        n = max(4, int(cv.w / 3))
        c = r.uniform(0.62, 1.25, n)[np.clip((cv.U * n).astype(int), 0, n - 1)]
        cv.mul(c * (0.7 + 0.5 * cv.V))
        cv.img = L.mix(cv.img, "#0F1830", np.exp(-((cv.V - 0.92) / 0.05) ** 2) * 0.6)
        cv.hgt = cv.hgt + (c - 0.9)
    return f


# ---------------------------------------------------------------------------------------------------------- the horse
class HorseSet:
    """The horse's shells and the common tack. A set subclasses it and writes `signature` (and `skirt_trim`)."""

    def __init__(self):
        st = self.st = L.Set("mount_horse")
        m = st.m
        p, gr = m.pos, m.vgroup
        self.lab = L.components(m)
        main = self.lab == np.bincount(self.lab).argmax()
        tail = gr == "tail"
        stir = (np.abs(p[:, 0]) > 0.80) & (p[:, 1] < 2.56) & (p[:, 1] > 2.24) & (p[:, 2] < -0.9) & (p[:, 2] > -1.3) & ~main
        lea = (p[:, 2] < -0.88) & (p[:, 2] > -1.16) & (np.abs(p[:, 0]) > 0.72) & (p[:, 1] < 3.5) & (p[:, 1] > 2.5)
        self.stir, self.leather = stir, lea
        t = m.d["tex"].astype(float) / 255
        uv = np.clip((m.d["uv"] * 128).astype(int), 0, 127)
        c = t[uv[:, 1], uv[:, 0]]
        self.mane = (c[:, 0] < c[:, 2] + 0.06) & (p[:, 1] > 3.3) & (p[:, 2] < -0.9)
        self.skin = main & ~tail
        # croup: rays fan backward toward the tail
        nv, nu = 46, 72
        vv = np.linspace(0, 1, nv)
        th = np.radians(np.linspace(-42, 222, nu))
        z0 = 0.30 + 0.92 * np.clip(vv / 0.62, 0, 1)
        al = np.tan(np.radians(62 * smooth(0.45, 1.0, vv)))
        org = np.stack([np.zeros((nv, nu)), np.full((nv, nu), 2.92), np.repeat(z0[:, None], nu, 1)], -1)
        d = np.stack([np.broadcast_to(np.cos(th), (nv, nu)), np.broadcast_to(np.sin(th), (nv, nu)),
                      np.repeat(al[:, None], nu, 1)], -1)
        body = main & np.isin(gr, ["torso", "limb"])
        self.croup = L.Shell(m, L.face_mask(m, body), org, d, soft=1.6)
        self.croup_skin = body & (p[:, 2] > 0.05) & (p[:, 1] > 1.9)
        # barrel under the saddle (its pad and flaps counted in, stirrups and their leathers not)
        # (it goes all the way round under the belly and a little past the middle, for the girth)
        nv, nu = 48, 74
        zz = np.linspace(-1.35, 0.7, nv)
        th = np.radians(np.linspace(90 - self.BARREL, 90 + self.BARREL, nu))
        org = np.stack([np.zeros((nv, nu)), np.full((nv, nu), 3.0), np.repeat(zz[:, None], nu, 1)], -1)
        d = np.stack([np.broadcast_to(np.cos(th), (nv, nu)), np.broadcast_to(np.sin(th), (nv, nu)), np.zeros((nv, nu))], -1)
        # (the old stirrup leather counts too: the new flap hides it)
        sad = ~tail & np.isin(gr, ["torso", "limb", "head"]) & ~stir & ~self.mane & (p[:, 1] > 2.0)
        sad &= ~((np.abs(p[:, 0]) > 0.35) & (p[:, 2] < -1.3) & (p[:, 1] > 3.4)) & ~(lea & (p[:, 1] < 2.75))
        self.barrel = L.Shell(m, L.face_mask(m, sad), org, d, soft=1.2)
        self.skin_bvh = L.BVHTree.FromPolygons([L.Vector(q) for q in p.tolist()], L.face_mask(m, main & ~tail).tolist())
        self.barrel_skin = main & np.isin(gr, ["torso", "limb"]) & (p[:, 2] > -1.1) & (p[:, 2] < 0.9)
        # chest: v up, u across (left to right of the horse's own chest seen from the front)
        nv, nu = 40, 60
        yy = np.linspace(2.3, 3.95, nv)
        ps = np.radians(np.linspace(-100, 100, nu))
        org = np.stack([np.zeros((nv, nu)), np.repeat(yy[:, None], nu, 1), np.full((nv, nu), -1.42)], -1)
        d = np.stack([np.broadcast_to(np.sin(ps), (nv, nu)), np.zeros((nv, nu)), np.broadcast_to(-np.cos(ps), (nv, nu))], -1)
        rein = np.zeros(len(p), bool)
        for c in np.unique(self.lab):
            s = self.lab == c
            if not main[s][0] and p[s, 1].min() > 3.38 and p[s, 2].min() < -1.8 and np.abs(p[s, 0]).max() > 0.3:
                rein |= s
        for c in np.unique(self.lab):  # the bridle stays: it lies on the head
            s = self.lab == c
            if p[s, 1].min() > 4.3:
                rein &= ~s
        self.rein = rein
        chest = np.isin(gr, ["torso", "limb", "head"]) & ~stir & ~rein & ~tail
        self.chest = L.Shell(m, L.face_mask(m, chest), org, d, soft=1.2)
        self.chest_skin = main & ~tail & (p[:, 2] < -0.7) & (p[:, 1] < 4.1)
        # neck: v from the withers to the poll, u round the crest (0.5 = the crest)
        nv, nu = 44, 56
        a, b = V(0, 3.62, -1.18), V(0, 5.02, -2.18)
        ax = unit(b - a)
        up = unit(V(0, 0.60, 0.80) - ax * (V(0, 0.60, 0.80) @ ax))
        s = np.linspace(-0.04, 1.06, nv)
        t = np.radians(np.linspace(-105, 105, nu))
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.sin(t)[None, :, None] * V(1, 0, 0) + np.cos(t)[None, :, None] * up
        d = np.broadcast_to(d, (nv, nu, 3))
        neck = np.isin(gr, ["torso", "head"]) & (p[:, 1] > 3.3) & (p[:, 2] < -0.8) & ~(p[:, 2] < -2.62)
        ear = (p[:, 1] > 5.02) & (np.abs(p[:, 0]) > 0.17) & (p[:, 2] < -2.25)
        self.ear = ear
        self.neck = L.Shell(m, L.face_mask(m, neck & ~ear), org, d, soft=1.5, tight=0.8)
        self.neck_skin = main & neck & ~ear
        self.neck_up = up
        # face: v from the nose to the poll, u across
        nv, nu = 44, 40
        a, b = V(0, 4.38, -3.22), V(0, 5.0, -2.42)
        ax = unit(b - a)
        up = unit(V(0, 0.8, -0.6) - ax * (V(0, 0.8, -0.6) @ ax))
        s = np.linspace(-0.05, 1.12, nv)
        t = np.radians(np.linspace(-95, 95, nu))
        org = np.repeat((a + s[:, None] * (b - a))[:, None], nu, 1)
        d = np.broadcast_to(np.sin(t)[None, :, None] * V(1, 0, 0) + np.cos(t)[None, :, None] * up, (nv, nu, 3))
        face = (gr == "head") & (p[:, 2] < -2.2) & ~ear & ~rein
        self.face = L.Shell(m, L.face_mask(m, face), org, d, soft=1.0)
        self.head_skin = main & (m.dom == m.em_bones.index("tripo::Head_2")) & (p[:, 2] < -2.4)
        # what the gear must cover or clear: the coat and the horse's own saddle; not its stirrups, bridle, ears and mane
        ow = (gr == "head") & (p[:, 2] < -2.35) & (p[:, 1] > 3.7)  # the head: only the chamfron rests on it
        loose = np.zeros(len(p), bool)
        for c in np.unique(self.lab):
            s = self.lab == c
            if not main[s][0] and gr[s][0] == "head":
                loose |= s
        self.coat = ~tail & ~stir & ~self.mane & ~ear & ~rein & ~loose & ~(lea & (p[:, 1] < 2.95) & (np.abs(p[:, 0]) > 0.84)) & ~ow
        # (the flank skirt hides the old stirrups and the ends of their leathers: lux_board.old_stirrups checks that)
        self.hidden = stir | (lea & (p[:, 1] < 2.85) & (np.abs(p[:, 0]) > 0.84))
        self.b_croup = L.surface_bind(st, self.croup_skin, 8)
        self.b_chest = L.surface_bind(st, self.chest_skin, 8)
        self.b_saddle = L.point_bind(st, V(0, 3.6, -0.35), self.barrel_skin & (np.abs(p[:, 0]) < 0.4), 40)
        self.b_barrel = L.surface_bind(st, self.barrel_skin, 8)
        self.b_head = L.bone_bind(st, "Head_2")

    def rigid(self, at, skin):
        return L.point_bind(self.st, np.asarray(at, float), skin, 10)

    # ------------------------------------------------------------------------------------------------ croup
    def cr(self, v, t, off=0.0):
        """Croup point: v 0 behind the saddle .. 1 the tail; t -1 left hem .. 0 the back .. 1 right hem."""
        v, t = np.broadcast_arrays(np.asarray(v, float), np.asarray(t, float))
        reach = 88 + 32 * smooth(0.0, 0.55, v) - 10 * smooth(0.8, 1.0, v)  # degrees down from the back
        u = (np.degrees(np.radians(90 - t * reach)) + 42) / 264
        return self.croup.at(v, u, off), self.croup.n(v, u)

    def hem(self, name, path, nrm, out, bind, part, drop=0.20, amp=0.05, waves=9, seed=1, fr=0.10):
        """Cloth that shows under an edge: `path` its upper line (hidden), `out` the way it leaves the edge; folds are
        real, pushed only outward, deeper toward the hem; torn and singed tatters hang from them."""
        n = len(path)
        r = np.random.default_rng(seed)
        q = np.linspace(0, 1, n)
        ph = q * waves * 2 * math.pi + 1.1 * np.sin(q * 9 + seed)
        w = (0.5 + 0.5 * np.sin(ph)) * (0.7 + 0.3 * np.sin(q * 17 + seed))
        rows, fold = [], []
        dn = unit(out + V(0, -0.35, 0))
        for a in (1.0, 0.5, 0.0):
            rows.append(path + dn * drop * a + nrm * (0.012 + amp * a * w)[:, None])
            fold.append(np.clip((w - 0.45) * 1.8 * a, -1, 1))
        self.st.grid(name, np.array(rows), "felt", "lining", bind, part, inside=path.mean(0) - nrm.mean(0) * 5,
                     fold=np.array(fold), dens=0.9)
        # back of the hem, seen from low cameras
        self.st.grid(name + "_in", np.array([rows[0] - nrm * 0.012, rows[1] - nrm * 0.02])[:, ::3], "felt", "lining",
                     bind, part, inside=path.mean(0) + nrm.mean(0) * 5, dens=0.4)
        # torn, burnt tatters: strips of uneven width and length, some of them gone
        x = [0.0]
        while x[-1] < n - 1:
            x.append(x[-1] + r.uniform(0.20, 0.75))
        x = np.clip(np.array(x), 0, n - 1)
        at = lambda A: np.stack([np.interp(x, np.arange(n), A[:, k]) for k in range(3)], -1)  # noqa: E731
        top, dn2, nn = at(rows[0]), at(dn), at(nrm)
        env = 0.35 + 0.65 * np.abs(np.sin(np.arange(len(x)) * 0.37 + seed)) * r.uniform(0.6, 1.1, len(x))
        ln = fr * np.where(r.uniform(0, 1, len(x)) < 0.45, r.uniform(0.0, 0.25, len(x)), env * r.uniform(0.7, 1.5, len(x)))
        side = np.roll(top, -1, 0) - top
        side[-1] = 0
        tip = top + dn2 * ln[:, None] + side * r.uniform(-0.5, 0.5, len(x))[:, None] - nn * 0.01
        self.st.grid(name + "_fr", np.array([tip, top - dn2 * 0.03 + nn * 0.004]), "felt", "fringe", bind, part,
                     inside=path.mean(0) - nrm.mean(0) * 5, uv="norm", dens=0.8)

    # ------------------------------------------------------------------------------------------------ neck
    def nk(self, s, t, off=0.0):
        """Neck point: s 0 withers .. 1 poll, t -1..1 round the crest (1 = 100 degrees)."""
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        u = (t * 100 + 105) / 210
        v = (s + 0.04) / 1.10
        return self.neck.at(v, u, off), self.neck.n(v, u)

    def ch(self, y, a, off=0.0):
        """Chest point at height y (studs), a = degrees round from the front (+ the horse's +X side)."""
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float))
        return self.chest.at((y - 2.3) / 1.65, (a + 100) / 200, off), self.chest.n((y - 2.3) / 1.65, (a + 100) / 200)

    def fc(self, s, t, off=0.0):
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        return self.face.at((s + 0.05) / 1.17, (t * 95 + 95) / 190, off), self.face.n((s + 0.05) / 1.17, (t * 95 + 95) / 190)

    # ------------------------------------------------------------------------------------------------ saddle
    BARREL = 150 * 73 / 59  # the barrel shell's reach, degrees down from the top a side (185.6)

    def br(self, z, a, off=0.0):
        """Barrel point at z, a = degrees down from the top (+ to +X)."""
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        u = (self.BARREL - a) / (2 * self.BARREL)
        return self.barrel.at((z + 1.35) / 2.05, u, off), self.barrel.n((z + 1.35) / 2.05, u)

    @staticmethod
    def flap_low(z):
        """The flap's lower edge, degrees down from the top."""
        q = (np.asarray(z, float) + 0.45) / 0.85
        return 107 - np.where(q < 0, 8, 15) * np.abs(q) ** 3

    @staticmethod
    def flap_off(z, h):
        """The flap's lift off the horse (h 1 = its lower edge): the lower front swells over the old stirrup leather and its
        corner flares over the top of the old stirrup, so the skirt can start under it."""
        z, h = np.asarray(z, float), np.clip(h, 0, 1)
        return (0.055 + 0.12 * h ** 2 * np.exp(-((z + 1.02) / 0.30) ** 2)
                + HorseSet.FLARE * h ** 4 * np.exp(-((z + 1.22) / 0.15) ** 2))

    def flap(self, z, y):
        """The flap's outer face at (z, height), the +X side."""
        z = min(max(z, -1.30), 0.40)
        lo = self.flap_low(z)
        a = np.linspace(60, lo, 12)
        p = self.br(z, a, self.flap_off(z, (a - 34) / (lo - 34)))[0]
        return np.array([np.interp(-y, -p[:, 1], p[:, 0]), y, z])

    # the bows, per set: height of the rim at its feet over the horse, how much its middle rises above that, how far it leans
    # back (degrees); the slot (metal or hide) their outer face is made of. The war saddle's by default.
    CANTLE, POMMEL, BOW_SLOT = (4.22, 0.54, 13), (4.10, 0.40, 13), "plate"
    GIRTH_OVER = 0.0, 0.0  # a cloth that hangs under the flap: how far out the girth goes over it, the height of its lower edge

    def saddle(self):
        """The war saddle swallows the horse's own: flaps from under the seat down past the old flap and forward over the
        old stirrup leather, a seat whose skirt lies on the flaps, bows that grow out of the seat, a pad under the roll."""
        st, b = self.st, self.b_saddle
        for sd in (-1, 1):
            z = np.array([-1.30, -1.20, -1.09, -0.95, -0.74, -0.48, -0.20, 0.10, 0.40])  # denser over the swell in front
            lo = self.flap_low(z)
            h = np.linspace(0, 1, 5)[::-1, None]
            a = 34 + (lo - 34)[None, :] * h
            P0, N = self.br(z[None, :], a * sd, self.flap_off(z, h))
            st.plate(f"flap{sd}", P0[:, ::sd], "hide", "flap%d" % sd, b, "Siodlo", N[:, ::sd], thick=0.05, dens=1.5)
            # girth strap and buckle over the flap
            z0 = 0.10
            # both halves run on past the middle of the belly (180) and lap there, one over the other
            a = np.concatenate([np.linspace(58, 172, 11), [178, 184]]) * sd
            c, nn = self.br(z0, a, 0.0)
            c = c + nn * np.where(np.abs(a) < 108, 0.090, 0.045)[:, None]
            c = np.stack([c - V(0, 0, 0.065), c + V(0, 0, 0.065)])
            # under the flap the strap lies on the skin itself: the smoothed shell stands a tenth of a stud off the narrow belly
            lap = 0.032 + (0.024 * smooth(160, 176, np.abs(a)) if sd > 0 else np.zeros(len(a)))
            for i in np.ndindex(c.shape[:2]):
                k = float(smooth(108, 126, abs(a[i[1]])))
                o = V(0, 3.0, c[i][2])
                d = unit(c[i] - o)
                hit = self.skin_bvh.ray_cast(L.Vector((o + d * 2.6).tolist()), L.Vector((-d).tolist()), 2.6)
                if k and hit[0] is not None:
                    over = self.GIRTH_OVER[0] * float(smooth(self.GIRTH_OVER[1] - 0.10, self.GIRTH_OVER[1] + 0.02, hit[0][1]))
                    c[i] = c[i] * (1 - k) + (np.array(hit[0]) + d * (lap[i[1]] + over)) * k
                    nn[i[1]] = unit(nn[i[1]] * (1 - k) + d * k)
            # below the flap the strap takes the weights of the coat's own ring of points at z 0.1, both edges nearly the same: it
            # keeps its width and stays on the skin when the flank stretches in the gallop
            near = L.surface_bind(st, self.barrel_skin, k=2)

            def bg(pos, z=float(z0)):  # (bound late, when z0 is something else)
                q = np.column_stack([pos[:, :2], (pos[:, 2] + z) / 2])
                k = smooth(2.75, 2.55, pos[:, 1])[:, None]
                return self.b_barrel(q) * (1 - k) + near(q) * k
            st.plate(f"girth{sd}", c, "hide", "strap", bg,
                     "Siodlo", np.stack([nn, nn]), thick=0.03, sides="tb")
            p, nn = self.br(z0, 84 * sd, 0.110)
            self.buckle(f"girthb{sd}", p, nn, V(0, 1, 0), 0.17, b, "Siodlo")
        # the two bows: a line of base points on the horse and of rim points, leaning away from the rider
        lean = math.tan(math.radians(self.CANTLE[2]))
        ph = np.radians(np.linspace(-82, 82, 11))
        co, si = np.cos(ph), np.sin(ph)
        y = self.CANTLE[0] + self.CANTLE[1] * co ** 0.8
        # (the feet of both bows stand on the horse's old saddle, not in it)
        cb = self.br(0.02 + 0.24 * co, np.degrees(ph) * 0.72, 0.045)[0]
        ct = np.stack([0.60 * si, y, 0.02 + 0.26 * co + (y - 3.62) * lean], -1)
        co_ = unit(np.stack([si, 0 * si - lean, co * 0.8], -1))
        lean = math.tan(math.radians(self.POMMEL[2]))
        y = self.POMMEL[0] + self.POMMEL[1] * co ** 0.8
        pb = self.br(-1.06 - 0.13 * co, np.degrees(ph) * 0.68, 0.055 - 0.13 * co ** 6)[0]
        pt = np.stack([0.46 * si, y + 0.06, -1.00 - 0.15 * co - (y - 3.6) * lean * 0.5], -1)
        po = unit(np.stack([si * 0.8, 0 * si, -co], -1))

        def bow(name, base, top, out, half, far):
            """A bent board `half` * 2 thick: outer face, padded inner face, a rolled leather edge up, over and down."""
            m = base * 0.45 + top * 0.55
            st.grid(name, np.stack([base + out * half, m + out * (half + 0.025), top + out * half]), self.BOW_SLOT, name, b,
                    "Siodlo", inside=V(0, 4.1, -far))
            st.grid(name + "_in", np.stack([base - out * half, m - out * (half + 0.01), top - out * half]), "hide", "padded",
                    b, "Siodlo", inside=V(0, 4.1, far), dens=0.8)
            path = np.concatenate([base[:1], top, base[-1:]])
            st.tube(name + "_rim", path, half + 0.018, "hide", "bowrim", b, "Siodlo", sides=5)
        bow("cantle", cb, ct, co_, 0.052, 4.0)
        bow("pommel", pb, pt, po, 0.045, -4.0)
        # the seat runs from bow to bow; its skirt comes down on the flaps
        u = np.linspace(-1, 1, 11)
        q = np.linspace(0, 1, 9)
        f = np.abs(u)
        z1 = np.interp(u * 0.56, 0.56 * si, 0.02 + 0.26 * co) - 0.02 + 0.10 * (1 - f ** 2)
        z0 = np.interp(u * 0.50, 0.50 * si, -1.04 - 0.14 * co) + 0.03
        z = z0[None] * (1 - q[:, None]) + z1[None] * q[:, None]
        crown = 4.09 + 0.19 * smooth(0.22, 0.0, q) + 0.21 * smooth(0.62, 1.0, q)
        edge, _ = self.br(z, 50 * np.sign(u)[None], 0.10)
        x = edge[..., 0] * np.sin(f * 1.35) / math.sin(1.35)
        rows = np.stack([x, crown[:, None] - (crown[:, None] - edge[..., 1]) * f[None] ** 2.4, z], -1)
        st.plate("seat", rows, "hide", "seat", b, "Siodlo", L.grid_normals(rows, V(0, 1, 0)), thick=0.05, sides="lr")
        # the pad behind: from under the cantle to the first scales, so nothing gapes below the roll
        # (ahead of the flaps' rear edge it is only as wide as the gap between them: two leathers in one place cut each other jagged)
        z = np.array([0.02, 0.29, 0.355, 0.62])
        P0, N = self.br(z[:, None], np.linspace(-1, 1, 9)[None] * np.array([38, 38, 78, 78])[:, None], np.array([0.03, 0.03, 0.03, 0.05])[:, None])
        st.plate("pad", P0, "hide", "flap", b, "Siodlo", N, thick=0.05, sides="tlr", dens=0.6)
        self.stirrups()
        self.skirt()

    def buckle(self, name, p, n, up, s, bind, part):
        n = unit(n)
        u = unit(up - n * (up @ n))
        x = np.cross(u, n)
        ring = [(-0.5, -0.42), (0.5, -0.42), (0.5, 0.42), (-0.5, 0.42)]
        out = [p + x * a * s + u * b * s for a, b in ring]
        inn = [p + x * a * s * 0.62 + u * b * s * 0.62 for a, b in ring]
        rows = [[q for q in out], [q + n * 0.035 for q in out], [q + n * 0.035 for q in inn], [q for q in inn]]
        self.st.grid(name, np.array(rows), "nail", "nail", bind, part, closed=True, uv="norm", inside=p - n * 0.5,
                     share="buckle", dens=1.2)
        rows = [[p - u * 0.05 * s - x * s * 0.3 + n * 0.05, p + u * 0.05 * s - x * s * 0.3 + n * 0.05],
                [p - u * 0.05 * s + x * s * 0.5 + n * 0.045, p + u * 0.05 * s + x * s * 0.5 + n * 0.045]]
        self.st.grid(name + "t", np.array(rows), "nail", "nail", bind, part, uv="norm", inside=p - n * 2, share="buckle")

    # the ball of the rider's boot (+X side) and how far the foot turns out
    BALL, TURN, HALF = (0.98, 2.815, -1.52), 15, 0.275
    TREAD_FORE, TREAD_BACK = 0.19, 0.19  # the tread's reach ahead of its middle and behind it
    TREAD_TOP = 0.034  # its top over the ball's height
    BOW_TOP = 0.50  # the crown of the bow over the ball
    BOW_AHEAD = 0.18  # how far the bow stands ahead of the ball: its crown is right under LEATHER_TOP, so the leather hangs plumb
    EYE = 0.085, 0.085  # the bow's eye, a slot forged on its crown: half its length along the horse, its bar over the crown
    BOW_IN = 0.07  # how far the bow's inner arm is bent out, off the horse's shoulder
    BOW_WIDE = 0.07  # how far both arms swell out past the ends of the tread, round the boot
    BOW_LEAN = 0.17  # how far the bow's crown leans in toward the horse, so its leather hangs nearly plumb
    LEATHER_HALF = 0.066
    LEATHER_FREE = 4.3  # the height where the leather would go wholly with the saddle's skin: its buckle still follows the shin
    KNEE_Z, KNEE_Y, KNEE_OUT = (-1.24, -1.40, -1.62, -1.83), (3.36, 3.52, 3.76, 3.96), 0.13
    LEATHER_TOP = 3.70, -1.70  # where the leather is buckled to the knee roll (height, place along the horse)
    # the bones the stirrup hangs on: fitted to the way the rider's foot goes in the trot and the gallop (he rides the
    # saddle's own spring, not the horse's skin). Its leather goes from these to the saddle's weights at its top.
    STIRRUP_BONES = {"Root": 0.88, "Spine_1": 0.12}

    def stirrups(self):
        """Knight's stirrups under the rider's soles, as wide as the boot plus 0.05-0.08 a side: a wider one stands out past
        the foot like a shelf. They go with the saddle, as the rider does, not with the horse's shoulder; the
        horse's own ones hang half a stud lower and swing with its legs: `skirt` hides them."""
        st = self.st
        w = np.zeros(len(st.m.em_bones))
        for k, x in self.STIRRUP_BONES.items():
            w[st.m.em_bones.index("tripo::" + k)] = x

        def b(pos, w=w / w.sum()):
            k = smooth(self.BALL[1] + self.BOW_TOP + 0.05, self.LEATHER_FREE, pos[:, 1])[:, None]
            return w[None] * (1 - k) + self.b_saddle(pos) * k
        b.keep = self.b_saddle.keep
        c, t = V(*self.BALL), math.radians(self.TURN)
        fw, ac, w = V(math.sin(t), 0, -math.cos(t)), V(math.cos(t), 0, math.sin(t)), self.HALF
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            # tread: a flat dish just under the sole (2.87 standing)
            def tr(x, z, y, k=1.0):
                return (c + ac * w * k * x + fw * (self.TREAD_FORE if z > 0 else self.TREAD_BACK) * k * z + V(0, y, 0)) * m
            rows = [[tr(x, z, y, k) for x, z in
                     ((-1, 0.6), (-0.6, 1), (0.6, 1), (1, 0.6), (1, -0.6), (0.6, -1), (-0.6, -1), (-1, -0.6))]
                    for k, y in ((0.80, -0.045), (1.0, -0.02), (1.0, self.TREAD_TOP))]
            st.grid(f"tread{sd}", np.array(rows), "plate", "stirrup", b, "Strzemiona", closed=True, inside=c * m,
                    caps=((c - V(0, 0.045, 0)) * m, None), share="tread")
            # its top is a canvas of its own: grip and wear (`lay_grip`); as a cap it was one bright smear of the rim's paint
            rows = [[tr(x * k, z, self.TREAD_TOP) for x in (-1, 1)] for z, k in ((-1, 0.6), (-0.6, 1), (0.6, 1), (1, 0.6))]
            st.grid(f"treadtop{sd}", np.array(rows), "tread", "tread", b, "Strzemiona", inside=(c - V(0, 1, 0)) * m,
                    share="treadtop", dens=1.3)
            # bow: close over the toes, in front of the shin
            t = np.linspace(0.0, math.pi, 9)[:, None]
            o = ac * np.cos(t) + V(0, 1, 0) * np.sin(t) * 0.8
            path = c + ac * (w + 0.005) * np.cos(t) + V(0, 1, 0) * (0.02 + (self.BOW_TOP - 0.02) * np.sin(t) ** 0.72) + fw * self.BOW_AHEAD
            # the inner arm stands clear of the horse's shoulder (|x| to 0.79 at the sole, 0.74 a quarter stud above it)
            path = path + ac * (self.BOW_IN * smooth(0.0, -0.95, np.cos(t)) + self.BOW_WIDE * np.cos(t) ** 3 * smooth(-0.02, 0.35, np.sin(t))
                                - self.BOW_LEAN * np.sin(t) ** 4)
            rows = np.array([path - fw * 0.05, path - fw * 0.035 + o * 0.032, path + fw * 0.035 + o * 0.032, path + fw * 0.05])
            rows = rows.transpose(1, 0, 2) * m
            st.grid(f"bow{sd}", rows, "plate", "stirrup", b, "Strzemiona", closed=True, share="bow")
            st.pieces[-1].tube_path = [L.vec(np.mean(r, 0)) for r in rows]
            # the leather: looped round the bar of the eye on the bow's crown (counted from BALL, so it goes where the stirrup
            # goes), then straight up to the knee roll at the flap's front edge, where it is buckled. Its width runs along the
            # horse from end to end: no twist
            crown = c + V(0, self.BOW_TOP, 0) + fw * self.BOW_AHEAD - ac * self.BOW_LEAN
            ez, ey = self.EYE
            path = [(crown + V(0, k, j * ez)) * m for j, k in ((-1, -0.02), (-1, ey), (1, ey), (1, -0.02))]
            st.tube(f"eye{sd}", path, 0.021, "plate", "stirrup", b, "Strzemiona", sides=4, share="eye", cap=False)
            y, z = self.LEATHER_TOP
            lw = self.LEATHER_HALF
            bar, top = crown + V(0, ey, 0), self.knee(y, z, 0.03)
            up = lambda k: bar * (1 - k) + V(top[0], y, bar[2] * 0.5 + top[2] * 0.5) * k  # noqa: E731
            rows = []
            for q, th in ((bar - V(0, 0.040, 0), 0.020), (bar - V(0, 0.012, 0), 0.042), (bar + V(0, 0.022, 0), 0.040),
                          (up(0.30), 0.019), (up(1.0), 0.019), (self.knee(y + 0.15, z, 0.02), 0.019)):
                q = V(q[0], q[1], up(1.0)[2])
                rows.append([q + V(x * th, 0, k * lw) for x, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            rows = np.array(rows) * m
            st.grid(f"sleeve{sd}", rows, "hide", "leathers", b, "Strzemiona", closed=True, share="sleeve",
                    caps=(rows[0].mean(0), rows[-1].mean(0)))
            st.pieces[-1].tube_path = [L.vec(np.mean(r, 0)) for r in rows]
            q = self.knee(y + 0.02, z, 0.05)
            n = np.cross(self.knee(y + 0.05, z) - self.knee(y - 0.05, z), self.knee(y, z + 0.05) - self.knee(y, z - 0.05))
            self.buckle(f"leatherb{sd}", q * m, unit(n * np.sign(n[0])) * m, V(0, 1, 0), 0.175, b, "Strzemiona")
            # the knee roll: a padded leaf that grows out from under the flap's front edge

            def bk(pos):  # its front goes with the leather buckled to it, its rear with the flap
                k = smooth(-1.62, -1.34, pos[:, 2])[:, None]
                return b(pos) * (1 - k) + self.b_saddle(pos) * k
            bk.keep = self.b_saddle.keep
            yy, zz = np.array(self.KNEE_Y), np.array(self.KNEE_Z)
            P0 = np.array([[self.knee(y, z) for z in zz] for y in yy])
            P0[0, -2:] = self.knee(yy[0] + 0.05, zz[-2]), self.knee(yy[0] + 0.13, zz[-1] + 0.09)  # its free corners are cut round
            P0[-1, -1] = self.knee(yy[-1] - 0.06, zz[-1] + 0.05)
            N = L.grid_normals(P0, V(1, 0.1, 0))
            st.plate(f"knee{sd}", (P0 * m)[:, ::sd], "hide", "knee", bk, "Siodlo", (N * m)[:, ::sd], thick=0.06,
                     sides="tbl" if sd > 0 else "tbr", share="knee")

    def knee(self, y, z, off=0.0):
        """The knee roll's outer face (+X side): under the flap's edge at its rear, on the horse's shoulder in front, padded between."""
        hit = self.skin_bvh.ray_cast(L.Vector((2.5, y, z)), L.Vector((-1, 0, 0)), 2.5)[0]
        q = min(max(z, -1.30), 0.40)
        a = np.linspace(34, self.flap_low(q), 14)
        p = self.br(q, a, self.flap_off(q, (a - 34) / (self.flap_low(q) - 34)))[0]
        flap = float(np.interp(-y, -p[:, 1], p[:, 0])) - 0.035 + 0.075 * float(smooth(-1.26, -1.38, z))  # (clear of the mane's lowest strands)
        k = float(smooth(-1.24, -1.48, z))
        t = (y - self.KNEE_Y[0]) / (self.KNEE_Y[-1] - self.KNEE_Y[0])
        pad = 0.05 + self.KNEE_OUT * math.sin(math.pi * min(max(t, 0.05), 0.95)) ** 0.7 * float(smooth(-1.87, -1.71, z))
        return V(flap * (1 - k) + max(hit[0] + pad, 0) * k + off, y, z)

    # the skirt by height: how far out its middle stands, where that middle is along the horse, half its length
    SK_Y = (2.10, 2.25, 2.42, 2.60, 2.72, 2.84, 3.00)
    SK_X = (1.16, 1.20, 1.215, 1.215, 1.21, 1.18, 0.96)
    SK_Z = (-1.21, -1.25, -1.265, -1.26, -1.23, -1.16, -1.05)
    SK_H = (0.46, 0.53, 0.560, 0.56, 0.53, 0.44, 0.34)
    SK_LOW = 2.01  # the lower edge
    SK_DOME, SK_AHEAD = 0.17, 0.12  # the height of the skirt's round shoulder: under the flap, ahead of it
    SK_REAR = 0.25  # softer still toward the rear, where the old stirrup never comes
    SK_FRONT = 2.768  # the top of the skirt under the tread
    SK_RISE = -1.48  # where that rise begins
    SK_TOP = 0.09  # the skirt rises this much between the tread (it must stay under that) and the flap
    FLARE = 0.10  # how far the flap's front corner stands out over the old stirrup
    SKIRT_TOP = 0.17  # studs of the skirt hidden under the flap
    SKIRT_SWING = 0.10  # how much of the old stirrup's swing the lower edge takes, for life; more folds the leather up

    def sk(self, h, a, off=0.0):
        """Flank skirt point (the +X side): h 0 at the top (under the flap; ahead of the flap just under the sole, folded in to
        the horse) .. 1 the lower edge; a = degrees round its bulge, -90 the front edge on the horse's side, 90 the rear one,
        past them = inside the horse."""
        h, a, off = np.broadcast_arrays(np.asarray(h, float), np.radians(np.asarray(a, float)), np.asarray(off, float))
        s, c = np.sin(a), np.clip(np.cos(a), 0, 1)
        out = np.zeros(h.shape + (3,))
        ang = np.arange(60.0, 150.0, 4.0)

        def round_(d, k, e):
            return (1 - (1 - min(max(d, 0) / k, 1)) ** 2) ** e
        for i in np.ndindex(h.shape):
            y = 2.62
            for _ in range(6):  # (the place along the horse depends on the height and the other way round)
                z = np.interp(y, self.SK_Y, self.SK_Z) + np.interp(y, self.SK_Y, self.SK_H) * s[i]
                q = min(max(z, -1.30), 0.40)
                e = self.br(q, self.flap_low(q), self.flap_off(q, 1.0))[0][1]
                ahead = smooth(-1.02, -1.42, z)
                top = (e + self.SKIRT_TOP) * (1 - ahead) + (self.SK_FRONT + self.SK_TOP * smooth(self.SK_RISE, self.SK_RISE + 0.12, z)) * ahead
                y = 0.5 * y + 0.5 * (top * (1 - h[i]) + (self.SK_LOW + (0.17 if s[i] < 0 else 0.05) * abs(s[i]) ** 3) * h[i])
            w = self.br(max(z, -1.33), ang)[0]
            base = np.interp(-y, -w[:, 1], w[:, 0]) + 0.02
            # never outside the flap: just under its edge the skirt starts inside it and swells out under the rider's sole
            x = np.interp(y, self.SK_Y, self.SK_X)
            # it swells to its full width in a round shoulder, under the flap's edge as well as ahead of the flap; the two
            # blend over three columns, so no corner shows
            x0 = min(x, self.flap(q, e)[0] - 0.045)
            under = x0 + (x - x0) * round_(e - y, self.SK_DOME + self.SK_REAR * smooth(-1.08, -0.80, z), 1.0)
            dome = base + (x - base) * round_(top - y, self.SK_AHEAD, 0.5)
            x = under * (1 - ahead) + dome * ahead
            # behind the flap nothing of the skirt comes through it; the limit fades out at the flap's front edge
            lim = self.flap(q, max(y, e))[0] - 0.03 - 0.6 * max(0, y - e) + 8 * max(0, e - y)
            x = min(x, lim + 0.5 * smooth(-1.25, -1.36, z))
            x += off[i]
            out[i] = base + (max(x, base + off[i]) - base) * c[i] ** 0.36, y, z
            if abs(a[i]) > 1.6:
                out[i][0] = base - 0.24
        return out

    # the flank plate, a pointed shield of steel hung from the flap (studs up; its place round the skirt runs -1 the front
    # end .. 0 the ridge .. 1 the rear end, toward the girth):
    PLATE_END, PLATE_TIP = 2.25, 1.92  # its lower edge: at both ends; the point in the middle
    PLATE_TOP = 2.62, 2.71  # its upper edge at the front (low, clear of the tread) and at the rear (right under the flap)
    PLATE_TUCK = 0.12  # how far the point leans in toward the horse: upright walls all round read as a tub
    PLATE_REAR = 0.045, 0.05  # its rear top corner: how far it is pulled in toward the horse, how much lower it ends (no loose point)
    PLATE_RIDGE = 0.055  # how far the fold down its middle stands out
    PLATE_COLS = (-95, -86, -62, -38, -15, 0, 15, 40, 66, 95)  # degrees round the skirt; the ridge needs 0 and both 15s

    def GUARD(self, a):
        """The plate's lower edge, middle and upper edge (studs up), by degrees round the skirt."""
        t = np.sin(np.radians(np.clip(a, -90, 90)))
        lo = self.PLATE_END - (self.PLATE_END - self.PLATE_TIP) * (1 - np.abs(t) ** 1.15)
        hi = self.PLATE_TOP[0] + (self.PLATE_TOP[1] - self.PLATE_TOP[0]) * smooth(-0.95, 0.75, t)
        hi = hi - self.PLATE_REAR[1] * smooth(0.80, 1.0, t)
        return lo, lo * 0.42 + hi * 0.58, hi

    def plate_low(self, a, up=0.0, off=0.0):
        """Points of the plate's lower edge (+X side), `up` studs higher: what hangs from it (`skirt_trim`) starts here."""
        a = np.asarray(a, float)
        t = np.sin(np.radians(np.clip(a, -90, 90)))
        return self.sk_y(self.GUARD(a)[0] + up, a, off - self.PLATE_TUCK * (1 - np.abs(t)))

    def sk_y(self, y, a, off=0.0):
        """Flank skirt points at given heights y (not fractions of the leaf): its edges run even whatever the flap does.
        Below the leaf's own edge it goes on straight down."""
        h = np.linspace(0, 1, 15)
        g = self.sk(h[:, None], np.asarray(a)[None], off)
        p = np.array([[np.interp(-yy, -g[:, i, 1], g[:, i, k]) for k in range(3)] for i, yy in enumerate(y)])
        p[:, 1] = np.minimum(p[:, 1], y)
        return p

    def skirt(self):
        """The flank skirt between the breastplate and the girth: a second, lower leaf of the flap that hides the horse's own
        stirrup. That one is skinned to the upper leg: in the gallop it turns round the elbow (y 2.3, z -1.5) by up to 74
        degrees, half a stud up and forward. A leaf that went with it would fold up, so this one stays with the saddle and is a
        pocket big enough for the whole swing (z -1.8..-0.7, up to the sole). Its plan is a half ellipse closed on the
        horse's side fore and aft: no corner to crumple, no slot to look into."""
        st = self.st
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            s = self.stir & (np.sign(st.m.pos[:, 0]) == sd)
            hang = L.point_bind(st, st.m.pos[s].mean(0), s, 600)

            def bind(pos, hang=hang):
                k = self.SKIRT_SWING * smooth(2.75, 2.15, pos[:, 1])[:, None]
                return self.b_saddle(pos) * (1 - k) + hang(pos) * k
            # the leather it hangs on: from under the flap and the sole down behind the plate
            h = np.array([0.60, 0.40, 0.21, 0.08, 0.0])
            a = np.array([-95.0, -86, -62, -40, -21, -3, 15, 40, 66, 95])  # (denser under the flap's front corner)
            # (behind the plate it keeps clear of it, at the sides as well as in the middle: nothing brown comes through the steel)
            P0 = self.sk(h[:, None], a[None], np.array([-0.06, -0.050, -0.008, 0, 0])[:, None])
            P0[:2, :, 2] -= np.sign(a) * 0.045 * smooth(50, 86, np.abs(a))
            N = L.grid_normals(P0, V(1, 0.2, 0))
            st.plate(f"skirt{sd}", (P0 * m)[:, ::sd], "felt", "skirt", bind, "Fartuch", (N * m)[:, ::sd], thick=0.03,
                     sides="", dens=0.8)
            st.pieces[-1].turned.reshape(-1, len(a))[:, [0, -1]] = True  # (these columns lie inside the horse on purpose)
            a = np.array(self.PLATE_COLS, float)
            ridge = self.PLATE_RIDGE * np.exp(-(a / 9.0) ** 2)
            _, mid, top = self.GUARD(a)
            P0 = np.array([self.plate_low(a, 0.0, 0.035 + 0.8 * ridge), self.sk_y(mid, a, 0.030 + ridge),
                           self.sk_y(top, a, 0.035 + 0.8 * ridge - self.PLATE_REAR[0] * smooth(20, 62, a))])
            for row in P0:  # the hidden ends reach into the horse just so far that the ridge is the middle of the canvas (`lay_rib`)
                ln = np.linalg.norm(np.diff(row, axis=0), axis=1)
                i = self.PLATE_COLS.index(0)
                d = ln[:i].sum() - ln[i:].sum()
                row[-1 if d > 0 else 0, 0] -= abs(d)
            N = L.grid_normals(P0, V(1, 0.1, 0))
            st.plate(f"guard{sd}", (P0 * m)[:, ::sd], "plate", "guard", bind, "Fartuch", (N * m)[:, ::sd], thick=0.05,
                     roll=0.014, sides="tb", dens=1.2)
            st.pieces[-1].turned.reshape(-1, len(a))[:, [0, -1]] = True
            # a burnt cloth behind the lower edge: without it the old stirrup shows between the trim's scales in the trot
            r = np.random.default_rng(15 + sd)
            q = np.array([-95, -84, -58, -30, 0, 30, 58, 84, 95])
            lo = self.plate_low(q, 0.04, -0.08)
            hem = lo * [1, 0, 1] + (lo[:, 1] - 0.29)[:, None] * V(0, 1, 0) + r.uniform(-0.03, 0.03, len(q))[:, None] * V(0, 1, 0)
            st.grid(f"skirthem{sd}", (np.array([hem, lo]) * m)[:, ::sd], "felt", "fringe", bind, "Fartuch",
                    inside=V(0, 2, -1.2), uv="norm", dens=0.8)
            st.pieces[-1].turned = np.ones(2 * len(q), bool)  # (it swings free: `settle` leaves it alone)
            self.hangers(sd, bind)
            self.guard_strap(sd, bind)
            self.skirt_trim(sd, bind)

    # the plate's two straps: degrees round the skirt where they are riveted to it, place along the horse on the flap above
    # (-37 and 37 degrees = 20% and 80% of its width; the front one runs under the sole back to the flap's front corner)
    HANGERS = ((-37, -1.235), (37, -0.93))
    HANGER_HALF = 0.078  # half their width

    def hangers(self, sd, bind):
        """Two broad stitched straps that carry the plate: riveted to the band under its rim at a fifth and four fifths of its
        width, over the rim, up to the saddle's flap and riveted there. The front one starts under the rider's sole, where no
        flap is above it: it runs back to the flap's front corner in one smooth curve, a finger under the tread."""
        m = V(sd, 1, 1)
        g = self.sk(np.linspace(0, 1, 25)[:, None], np.linspace(-80, 80, 41)[None]).reshape(-1, 3)
        from scipy.interpolate import LinearNDInterpolator
        leaf = LinearNDInterpolator(g[:, 1:], g[:, 0], fill_value=0.0)  # how far out the leather stands at (y, z)
        for i, (a, z) in enumerate(self.HANGERS):
            hi = float(self.GUARD(np.array([a]))[2][0])
            lo = self.flap_low(z)

            def fl(up, off, z=z, lo=lo):
                return self.br(z, lo - up, self.flap_off(z, (lo - up - 34) / (lo - 34)) + off)[0]
            p0, p1 = (self.sk_y([y], [a], off)[0] for y, off in ((hi - 0.13, 0.052), (hi - 0.005, 0.070)))
            p4, p5 = fl(1.0 if i == 0 else 3.0, 0.042), fl(6.5 if i == 0 else 9.0, 0.026)
            q = np.array([0.33, 0.67] if i == 0 else [])[:, None]
            t0, t1 = (V(0, 0.8, 0.25), V(0, 0.9, 0.35)) if i == 0 else (V(0, 1, 0), V(0, 1, 0))
            ln = np.linalg.norm(p4 - p1) * 0.8
            mid = (p1 * (2 * q ** 3 - 3 * q ** 2 + 1) + t0 * ln * (q ** 3 - 2 * q ** 2 + q) + p4 * (3 * q ** 2 - 2 * q ** 3)
                   + t1 * ln * (q ** 3 - q ** 2))
            c = np.vstack([p0, p1, mid, p4, p5])
            t = unit(np.gradient(c, axis=0))
            w = unit(np.cross(V(1, 0, 0), t))
            w = w * np.sign(w[:, 2:])
            w = unit(w * 0.5 + np.roll(w, 1, 0) * 0.25 + np.roll(w, -1, 0) * 0.25)
            P0 = np.stack([c - w * self.HANGER_HALF, c + w * self.HANGER_HALF], 1)
            for r in P0[1:-1]:  # flat across, on top of whatever leather is under it
                r[:, 0] = max(r[:, 0].max(), max(float(leaf(p[1], p[2])) for p in (*r, r.mean(0))) + 0.022)
            N = L.grid_normals(P0, V(1, 0.1, 0))
            self.st.plate(f"hanger{sd}{i}", (P0 * m)[:, ::sd], "hide", "hanger", bind, "Fartuch", (N * m)[:, ::sd], thick=0.024,
                          sides="blr", share="hanger%d" % i, dens=1.4)
            self.st.pieces[-1].turned[:] = True  # (it lies on the plate, not on the horse)

    def guard_strap(self, sd, bind):
        """The strap that holds the plate back to the girth, along the horse's side, with a buckle."""
        st, m = self.st, V(sd, 1, 1)
        z = np.array([-0.86, -0.54, -0.20, 0.13])
        y = np.interp(z, (-0.86, 0.13), (2.42, 2.50))
        rows, nn = [], []
        for dy in (-0.055, 0.055):
            for q, h in zip(z, y):
                hit = self.skin_bvh.ray_cast(L.Vector((2.5 * sd, h + dy, q)), L.Vector((-sd, 0, 0)), 2.6)
                rows.append(np.array(hit[0]))
                nn.append(unit(np.array(hit[1]) * np.sign(hit[1][0] * sd)))
        rows, nn = np.array(rows).reshape(2, len(z), 3), np.array(nn).reshape(2, len(z), 3)
        nn = np.broadcast_to(unit(nn.mean(0)), rows.shape)
        rows = rows.mean(0) + (rows - rows.mean(0)) * [0, 1, 0] + nn * np.array([0.03, 0.035, 0.035, 0.062])[None, :, None]

        def b(pos):
            k = smooth(-0.70, -0.30, pos[:, 2])[:, None]
            return bind(pos) * (1 - k) + self.b_barrel(pos) * k
        st.plate(f"guardstrap{sd}", rows[:, ::-sd], "hide", "strap", b, "Siodlo", nn[:, ::-sd], thick=0.03, sides="tb")
        p, n = rows[:, 2].mean(0) + nn[0, 2] * 0.02, nn[0, 2]
        self.buckle(f"guardb{sd}", p, n, V(0, 0, 1), 0.15, b, "Siodlo")

    def skirt_trim(self, sd, bind):
        """The set's own edging on the lower edge of the plate (sd = side), if any."""

    def signature(self):
        """The set's own pieces."""

    def build(self):
        self.signature()
        self.saddle()
        return self.st

    def ringed(self, name, c, ax, radii, slot, style, bind, part, cols=10, share=None, y=1.0):
        """A short barrel along a curved line of centres."""
        rows = []
        for q, (p, r) in enumerate(zip(c, radii)):
            a = unit(c[min(q + 1, len(c) - 1)] - c[max(q - 1, 0)])
            u = unit(np.cross(V(0, 0, 1), a))
            w = np.cross(a, u)
            rows.append([p + (u * math.cos(t) * y + w * math.sin(t)) * r for t in np.linspace(0, 2 * math.pi, cols + 1)[:-1]])
        return self.st.grid(name, np.array(rows), slot, style, bind, part, closed=True, uv="norm", share=share,
                            inside=c[len(c) // 2])

    def link(self, name, p, d, n, a, b, wire, bind, part, share="link", m=9):
        """A real chain link: an oval of round wire. `d` its length, `n` its face; `a`, `b` half its length and width (to the
        middle of the wire), `wire` the wire's radius. Two links in a row overlap when they stand 2 * (a - wire) apart, one turned."""
        d = unit(d)
        n = unit(n - d * (n @ d))
        x = np.cross(d, n)
        rows = []
        for t in np.linspace(0, 2 * math.pi, m + 1) + math.pi / m:
            c, s = math.cos(t), math.sin(t)
            e = d * a * np.sign(c) * abs(c) ** 0.75 + x * b * np.sign(s) * abs(s) ** 0.75  # (straight sides, round ends)
            o = unit(d * c * b + x * s * a)
            rows.append([p + e + o * wire, p + e + n * wire, p + e - o * wire, p + e - n * wire])
        self.st.grid(name, np.array(rows), "chain", "iron", bind, part, closed=True, uv="norm", inside=p, share=share, dens=2.0)
        self.st.pieces[-1].tube_path = [L.vec(np.mean(r, 0)) for r in rows]
        self.st.pieces[-1].soft = True  # four sides shaded round


def run(make, styles, gear, title, old, variant, **cfg):
    """The command line of a set: build, fit in every pose, paint, export, boards. `make` = its class, `styles` = its
    styles function, `gear` = the mesh name the game looks for, `old` = the model it replaces (for the before / after),
    `cfg` = more of lux_board.CFG (e.g. `close`, the close-ups)."""
    a = argparse.ArgumentParser()
    a.add_argument("--variant", default=variant)
    a.add_argument("--out", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--fast", action="store_true")
    a.add_argument("--old", default=old, help="the GLB on the left of the before / after board (e.g. the last version)")
    a = a.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import lux_board as B
    B.CFG.update(title=title, old=a.old, **cfg)
    MG.reset()
    h = make()
    st = h.build()
    st.density = G.pack(st.pieces, L.ATLAS, 4, mode="guillotine")
    baked = L.Baked(st, gear)
    frames = B.poses(h, a.out)
    L.settle(L.Clash(st.m, baked, h.coat, B.NOT_WORN), [f for _, f in frames])
    print("tris", baked.total(), baked.tris, "density", round(st.density, 1))
    info = dict(trojkaty=baked.total(), wierzcholki=0, czesci=baked.tris, gestosc_px_na_stud=round(st.density, 1))
    if a.only == "measure":  # only the numbers: no maps, no renders (half a minute)
        return B.run(h, baked, None, a, frames, info)
    paths = L.texture(st, baked, styles(), a.out, a.variant, ao=8 if a.fast else 24)
    glb = os.path.join(a.out, f"{a.variant}_{gear}.glb")
    tris, verts = baked.export(glb, paths)
    B.run(h, baked, paths, a, frames, dict(info, glb=os.path.basename(glb), trojkaty=tris, wierzcholki=verts))
