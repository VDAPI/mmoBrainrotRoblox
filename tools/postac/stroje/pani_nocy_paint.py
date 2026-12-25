"""Painter layers of the outfit "Pani Nocy" (postac.pani_nocy): the gothic tracery of the cloak (lancet windows between the
wing's ribs, the rose window), lace, the arcade on the hems. The blacks and the carmine are those of "Wladca Nocy"
(wladca_nocy.py); her metal is silver. The canvas (su, sv in studs) is uczen_akademii_paint.Canvas."""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402,F401,I001
import numpy as np  # noqa: E402

import uczen_akademii as U  # noqa: E402
import wedrowiec as W  # noqa: E402
import wladca_nocy as M  # noqa: E402
import wladca_nocy_kit as Q  # noqa: E402
from uczen_akademii import K, P  # noqa: E402
from wladca_nocy_kit import mix, noise  # noqa: E402

BLACK, BLACK_D, BLACK_L = "#36343B", M.BLACK_D, "#8B848C"  # his cloth, a colder light on its edges
RED, RED_D, RED_L = "#7E2A35", M.RED_D, "#A6535A"  # his carmine, a shade clearer: it is glass here
SILVER, SILVER_D, SILVER_L = "#B9BEC8", "#4A4E5A", "#E2E5EB"
GOLD = M.GOLD
SMOKE = "#565059"  # the lace's ground: a grey silk
override = None  # the dye mask is painted with two greys in place of the black


def black():
    return override or BLACK


def flat(cv, m, col, k=1.0):
    m = np.clip(m, 0, 1)[..., None]
    cv.img = cv.img * (1 - m) + P.hexf(col)[None, None, :] * k * m


def wire(cv, d, w, col=SILVER, seed=3, relief=0.9, dark=0.45):
    """A silver cord where the distance field |d| < w: round, twisted, tarnished in places, a pressed shadow beside it."""
    a = np.abs(d)
    m = np.clip((w - a) / (w * 0.35), 0, 1)
    cv.mul(1 - dark * np.exp(-np.clip(a - w, 0, None) / (w * 1.1)) * (1 - m))
    rnd = np.sqrt(np.clip(1 - (a / w) ** 2, 0, 1))
    tw = 0.90 + 0.14 * np.sin((cv.su + cv.sv) * 2 * math.pi / 0.030)
    n = noise(cv, 0.10, seed)
    c = P.hexf(col)[None, None, :] * ((0.62 + 0.46 * rnd) * tw * (1 + 0.10 * n - 0.25 * np.clip(n - 0.45, 0, 1)))[..., None]
    cv.img = cv.img * (1 - m[..., None]) + c * m[..., None]
    cv.hgt = np.maximum(cv.hgt, m * rnd * relief)


def glass(cv, m, x, y, cell=0.16, seed=5, tones=("#A03542", "#7A2636", "#B9525A", "#642B4C"), lead=0.005):
    """Stained glass where m > 0: lozenges leaded in black, every pane of another tone, a soft light from above."""
    a, b = (x / cell + y / (cell * 1.7)), (x / cell - y / (cell * 1.7))
    ia, ib = np.floor(a), np.floor(b)
    r = np.abs(np.sin(ia * 12.9898 + ib * 78.233 + seed) * 43758.5453) % 1.0
    img = np.zeros_like(cv.img)
    for k, t in enumerate(tones):
        img = np.where(((r * len(tones)).astype(int) == k)[..., None], P.hexf(t)[None, None, :], img)
    ln = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b))) * cell * 0.7
    k = np.clip((ln - lead) / 0.006, 0, 1)
    img = img * (0.30 + 0.70 * k)[..., None] * (1 + 0.14 * noise(cv, 0.12, seed))[..., None]
    m = np.clip(m, 0, 1)[..., None]
    cv.img = cv.img * (1 - m) + img * m
    cv.hgt = np.where(m[..., 0] > 0.5, -0.15 * k, cv.hgt)


def arch_field(x, y, h, foot, spring):
    """Signed distance (roughly) to an equilateral lancet: half width h, from `foot` up, arcs from `spring`."""
    dy = np.clip(y - spring, 0, None)
    g = np.where(y < spring, h, np.sqrt(np.clip(4 * h * h - dy * dy, 0, None)) - h)
    slope = np.sqrt(1 + np.clip(dy / np.maximum(np.sqrt(np.clip(4 * h * h - dy * dy, 1e-6, None)), 1e-3), 0, 1.8) ** 2)
    d = np.minimum((g - np.abs(x)) / slope, y - foot)
    return np.where(dy > 1.74 * h, np.minimum(d, 1.74 * h - dy - 0.02), d)


def lay_lancets(ribs, tops, foot=0.17, inset=0.045, w=0.017, fill=True, mull=(0.16,), seed=3):
    """A lancet window in every panel of the wing, from the hem's band up to `tops` (fractions of the height), as wide as the
    ribs let it be: a silver frame, a thinner one inside, a mullion with two small lancets, an oculus over them."""
    def f(cv):
        for k, (a, b) in enumerate(zip(ribs, ribs[1:])):
            xa, xb = (np.interp(cv.sv, [q[1] for q in ln], [q[0] for q in ln]) for ln in (a, b))
            cx, h = (xa + xb) / 2, np.abs(xb - xa) / 2 - inset
            top = tops[k] * cv.H
            ha = float(np.interp(top, [q[1] for q in a], [q[0] for q in a]))
            hb = float(np.interp(top, [q[1] for q in b], [q[0] for q in b]))
            ht = abs(hb - ha) / 2 - inset
            spring = top - 1.55 * ht
            x = cv.su - cx
            hh = np.where(cv.sv > spring, ht + (h - ht) * np.clip(1 - (cv.sv - spring) / max(ht, 1e-3), 0, 1), h)
            d = arch_field(x, cv.sv, hh, foot * cv.H, spring)
            if fill:
                glass(cv, np.clip(d / 0.01, 0, 1), x, cv.sv, 0.185, seed + k)
                cv.mul(np.where(d > 0, 0.80 + 0.45 * np.clip((cv.sv / cv.H - foot) / max(0.05, tops[k] - foot), 0, 1), 1.0))
            # inside: an oculus under the point, two lancets on a mullion
            yo = spring + 0.10 * ht
            ro = 0.44 * ht
            wire(cv, np.where(d > 0, np.hypot(x, cv.sv - yo) - ro, 9.0), w * 0.62, SILVER, seed + 7)
            s2 = yo - ro - 1.05 * ht
            d2 = arch_field(np.abs(x) - hh / 2, cv.sv, hh / 2 - w, foot * cv.H, s2)
            wire(cv, np.where((d > 0) & (cv.sv < yo - ro), np.where(d2 > -0.05, d2, 9.0), 9.0), w * 0.55, SILVER, seed + 8)
            wire(cv, d, w, SILVER, seed)
    return f


def lay_veil(ribs, amount=0.10):
    """The panels between the ribs: the nap brushed another way in every other one."""
    return M.lay_panels(ribs, amount)


def lay_arcade(y0=0.075, h=0.215, period=0.150, w=0.0085, fill=True, seed=4, rails=True):
    """A row of small lancets along the hem, silver over carmine glass, between two rails."""
    def f(cv):
        n = max(1, round(cv.W / period))
        p = cv.W / n
        x = (cv.su / p - np.round(cv.su / p)) * p
        hh = p * 0.40
        d = arch_field(x, cv.sv, hh, y0, y0 + h - 1.75 * hh)
        band = (cv.sv > y0 - 0.02) & (cv.sv < y0 + h + 0.02)
        if fill:
            m = np.clip(d / 0.008, 0, 1)
            mix(cv, m, RED, False)
            cv.mul(1 - 0.30 * m * np.clip(1 - (cv.sv - y0) / h, 0, 1))
        wire(cv, np.where(band, d, 9.0), w, SILVER, seed, 0.8)
        if rails:
            for yy, ww in ((y0 - 0.022, 0.0095), (y0 + h + 0.030, 0.0075)):
                wire(cv, cv.sv - yy, ww, SILVER, seed + 1, 0.8)
    return f


def lay_piping(w=0.030, col=SILVER, bottom=True, edges=True, top=False, seed=5, inset=0.0, k=1.0):
    """A rolled binding along the borders: the light edge that draws a black cloth on a dark ground."""
    def f(cv):
        d = np.full_like(cv.sv, 9.0)
        if bottom:
            d = np.minimum(d, cv.sv)
        if top:
            d = np.minimum(d, cv.H - cv.sv)
        if edges and not cv.closed:
            d = np.minimum(d, np.clip(cv.edge, 0, None))
        wire(cv, d - w * 0.9 - inset, w, col, seed, 0.8)
        flat(cv, (d < w * 0.6 + inset) * 0.85, BLACK_D if inset else col, k * 0.75)
    return f


def lay_lace(thread="#A8A3AE", cell=0.052, rose=0.26, k=0.85, seed=6, scallop=0.0, top=False):
    """Needle lace over the ground: a fine net, roses with leaves, a scalloped, thicker edge."""
    def f(cv):
        a, b = (cv.su + cv.sv) / cell, (cv.su - cv.sv) / cell
        net = np.maximum(np.clip(1 - np.abs(a - np.round(a)) / 0.13, 0, 1), np.clip(1 - np.abs(b - np.round(b)) / 0.13, 0, 1)) * 0.42
        r_ = rose
        col = np.floor(cv.su / r_ + 0.5)
        x = cv.su - col * r_
        y0 = cv.sv / (r_ * 1.05) + 0.5 * (np.abs(col) % 2)
        y = (y0 - np.floor(y0) - 0.5) * r_ * 1.05
        r, t = np.hypot(x, y) / r_, np.arctan2(y, x)
        pet = 0.26 * (0.80 + 0.20 * np.cos(5 * t + 0.4))
        fl = np.clip((pet - r) / 0.03, 0, 1) * (0.55 + 0.45 * (np.abs(np.sin(5 * t / 2 + 0.2)) > 0.22))
        fl = fl * (0.6 + 0.4 * (np.abs(r - 0.13) > 0.018)) * (r > 0.035)
        leaf = np.clip((0.060 - np.hypot((r - 0.36) * 0.62, np.sin((t - 0.55) * 2) * 0.16 * r * 2)) / 0.02, 0, 1)
        m = np.maximum(net, np.maximum(fl, leaf * 0.85))
        if scallop:
            s = cv.sv if not top else cv.H - cv.sv
            m = np.maximum(m, np.clip(1 - np.abs(s - scallop * (0.55 + 0.45 * np.abs(np.sin(cv.su * math.pi / (scallop * 1.5))))) / 0.012, 0, 1))
            m = np.maximum(m, np.clip(1 - s / 0.016, 0, 1))
        m = np.clip(m, 0, 1) * k * (0.9 + 0.2 * noise(cv, 0.05, seed))
        flat(cv, m, thread)
        cv.hgt = np.maximum(cv.hgt, m * 0.5)
    return f


def lay_rose_window(cv):
    """The rose window in polar form (V: 0 the rim .. 1 the middle, U round it): eight petals of glass between stone spokes, a
    ring of small foils, a silver boss."""
    r, t = 1 - cv.V, cv.U * 2 * math.pi
    n = 8
    a = (t / (2 * math.pi) * n + 0.5) % 1.0 - 0.5  # across one petal, -0.5 .. 0.5
    rad = np.maximum(r, 0.02) * 0.5
    x = a * 2 * math.pi / n * rad * 2  # width at the radius
    img = P.hexf(SILVER)[None, None, :] * (0.80 + 0.12 * noise(cv, 0.05, 3))[..., None]
    red = P.hexf(RED)[None, None, :] * (1.15 - 0.55 * np.clip((r - 0.2) / 0.6, 0, 1) + 0.10 * noise(cv, 0.06, 5))[..., None]
    # petals: a pointed leaf from the hub to the ring
    s = np.clip((r - 0.24) / 0.46, 0, 1)
    wide = 0.44 * np.clip(np.sin(np.pi * s ** 0.8), 0, 1) ** 0.7
    pet = (np.abs(a) < wide * 0.92) & (r > 0.24) & (r < 0.70)
    vein = pet & (np.abs(a) < 0.018)
    foil = np.hypot((((t / (2 * math.pi) * n * 2) % 1.0) - 0.5) * 2 * math.pi / (n * 2) * 0.80, r - 0.80) < 0.052
    img = np.where((pet & ~vein)[..., None], red, img)
    img = np.where(foil[..., None], red * 0.9, img)
    e = np.exp(-((r - 0.725) / 0.012) ** 2) + np.exp(-((r - 0.885) / 0.012) ** 2) + np.exp(-((r - 0.215) / 0.014) ** 2)
    img = img * (1 - 0.65 * np.clip(e, 0, 1))[..., None]
    img = np.where((r > 0.91)[..., None], img * (0.86 + 0.24 * (np.sin(t * 40) > 0))[..., None], img)
    cv.img = img
    m = pet | foil
    cv.hgt = np.where(m, -0.6, 0.35)
    _ = x


def lay_rose_flower(cv):
    """A cast silver rose: dark between the petals, bright on their lips."""
    t = cv.U * 2 * math.pi
    cv.mul(0.72 + 0.38 * np.abs(np.sin(t * 2.5)) ** 0.6)
    for v in (0.34, 0.66):
        cv.mul(1 - 0.60 * np.exp(-((cv.V - v) / 0.045) ** 2) + 0.25 * np.exp(-((cv.V - v + 0.10) / 0.05) ** 2))


def lay_mirror(cv):
    """The glass of the hand mirror: a dim evening sky with a slanting gleam."""
    g = np.clip(cv.V, 0, 1)
    x = np.cos(cv.U * 2 * math.pi) * (1 - g)
    y = np.sin(cv.U * 2 * math.pi) * (1 - g)
    m = g > 0.02
    sky = P.hexf("#7C8AA0")[None, None, :] * (0.85 + 0.35 * y)[..., None] + 0.35 * np.exp(-((x + y * 0.6 + 0.15) / 0.12) ** 2)[..., None]
    cv.img = np.where(m[..., None], sky, cv.img)


def lay_lacing(n=9, half=0.085, w=0.0105):
    """Silver laces crossed over the carmine stomacher, eyelets on both sides."""
    def f(cv):
        ys = [cv.H * (0.10 + 0.82 * k / (n - 1)) for k in range(n)]
        lines = []
        for a, b in zip(ys, ys[1:]):
            ha, hb = min(half * 1.6, cv.half_at(a) * 0.70), min(half * 1.6, cv.half_at(b) * 0.70)
            lines += [[(-ha, a), (hb, b)], [(ha, a), (-hb, b)]]
        for ln in lines:
            _, _, d = M.cord_mask(cv, ln, w)
            wire(cv, d, w, SILVER, 3, 0.8)
        for y in ys:
            for s in (-1, 1):
                h = min(half * 1.6, cv.half_at(y) * 0.70)
                r = np.hypot(cv.su - s * h, cv.sv - y)
                flat(cv, np.clip((0.026 - r) / 0.006, 0, 1), SILVER)
                flat(cv, np.clip((0.011 - r) / 0.005, 0, 1), "#15131A")
    return f


def lay_bones(lines, w=0.0115):
    """The bodice's boning: silver cords along lines given as (fraction of the half width, fraction of the height)."""
    def f(cv):
        for ln in lines:
            pts = [(a * cv.half_at(b * cv.H), b * cv.H) for a, b in ln]
            _, _, d = M.cord_mask(cv, pts, w)
            wire(cv, d, w, SILVER, 9, 0.9, 0.5)
    return f


def lay_links(cv):
    a = (cv.V * cv.H / 0.105) % 1.0
    cv.mul(0.62 + 0.55 * np.clip(np.sin(a * math.pi) * 1.3, 0, 1) * (0.8 + 0.2 * np.cos(cv.U * 4 * math.pi)))
    cv.hgt = np.sin(a * math.pi) * 0.8


def styles(ribs, mids, v):
    """v: {"tops": the lancets' heights, ...} of the variant."""
    cap = U.lay_highlight_cap(0.90)
    main = black()
    st = {}
    vel = dict(col=main, weave=0.0, slub=0.0, mottle=0.08, relief=0.5, ridge=1.1, edge_light=0.06)
    silk = dict(col="#6F2B35", weave=0.0, mottle=0.08, fold_amount=0.42, ridge=0.5, edge_light=0.0)
    st["cloak"] = dict(vel, fold_amount=0.40, density=v.get("cloak_density", 1.62), layers=[
        M.lay_velvet(0, 0, 0.09, 21), M.lay_smooth, U.lay_creases(5, 0.3, 43, 0.07), lay_veil(ribs), M.lay_depth(0.10, 0.20), M.lay_sheen(None, 0.14),
        lay_lancets(ribs, v["tops"], v.get("foot", 0.17)), M.lay_ribs(ribs[1:-1], 0.030, SILVER, SILVER_L, 0.5), W.lay_road_dust(0.22, 0.14, 45, "#6A625E"),
        lay_hem_line(0.040), cap])
    st["cloak_lining"] = dict(silk, density=0.8, layers=[M.lay_silk(0.12, 7), M.lay_ribs(ribs[1:-1], 0.016, RED_D, M.RED), lay_shadow_bats(ribs), W.lay_road_dust(0.3, 0.30, 53, "#6A625E"), cap])
    st["skirt"] = dict(vel, fold_amount=0.46, density=1.15, layers=[
        M.lay_velvet(0.130, 0.30, seed=11), U.lay_linen_folds(0.30, 0.07), U.lay_creases(6, 0.4, 41, 0.11), W.lay_road_dust(0.30, 0.18, 45, "#6A625E"),
        lay_arcade(0.080, 0.235, 0.165), lay_piping(0.017, SILVER), M.lay_sheen(None, 0.14), cap])
    st["skirt_lining"] = dict(silk, layers=[M.lay_silk(), cap])
    st["under"] = dict(silk, fold_amount=0.52, density=1.05, layers=[M.lay_silk(0.12, 9), U.lay_linen_folds(0.20, 0.10), lay_flounce(0.30), cap])
    st["bodice"] = dict(vel, density=1.35, layers=[
        lay_brocade(0.27, seed=5), U.lay_creases(6, 0.25, 35, 0.08),
        lay_bones([[(s * 0.500, 0.02), (s * 0.505, 0.45), (s * 0.575, 0.99)] for s in (-1, 1)] + [[(s * 0.700, 0.02), (s * 0.685, 0.45), (s * 0.735, 0.985)] for s in (-1, 1)]
                  + [[(s * 0.33, 0.02), (s * 0.32, 0.45), (s * 0.40, 0.99)] for s in (-1, 1)] + [[(s * 0.88, 0.02), (s * 0.87, 0.45), (s * 0.90, 0.99)] for s in (-1, 1)]),
        lay_piping(0.016, SILVER, True, False, True), M.lay_sheen(None, 0.12), cap])
    st["stomacher"] = dict(col="#6F2B35", weave=0.0, mottle=0.08, relief=0.5, density=1.7, edge_light=0.0, layers=[M.lay_silk(0.10, 5), lay_lacing(), lay_piping(0.015, SILVER, True, True, True), cap])
    lace = dict(col=SMOKE, weave=0.0, mottle=0.06, relief=0.4, edge_light=0.05)
    st["yoke"] = dict(lace, col="#3E383F", density=1.35, layers=[lay_lace("#847F8C", 0.032, 0.150, 0.46), cap])
    st["sleeve"] = dict(vel, fold_amount=0.36, density=1.0, layers=[M.lay_velvet(0.110, 0.24, seed=17), U.lay_creases(7, 0.4, 49, 0.12), M.lay_sheen(None, 0.14), lay_lace_below(0.42), cap])
    st["bell"] = dict(vel, fold_amount=0.44, density=1.15, layers=[M.lay_velvet(0.130, 0.30, seed=13), U.lay_linen_folds(0.30, 0.07), M.lay_sheen(None, 0.14), lay_lace_edge(0.235), cap])
    st["bell_lining"] = dict(silk, density=0.7, layers=[M.lay_silk(0.12, 7), cap])
    st["collar"] = dict(lace, col="#3A343B", fold_amount=0.24, density=1.55, layers=[lay_lace("#8E8996", 0.032, 0.150, 0.50), M.lay_ribs(COLLAR_RIBS, 0.016, SILVER, SILVER_L, 0.45), lay_piping(0.020, SILVER, False, True, True), cap])
    st["collar_lining"] = dict(silk, col=RED, fold_amount=0.22, density=1.25, layers=[M.lay_silk(0.10, 9), lay_lace("#2A1720", 0.045, 0.22, 0.75), M.lay_ribs(COLLAR_RIBS, 0.015, SILVER, SILVER_L, 0.45), lay_piping(0.020, SILVER, False, True, True), cap])
    st["choker"] = dict(vel, density=1.5, layers=[M.lay_velvet(0, 0, 0.12, 31), lay_piping(0.014, SILVER, True, False, True), cap])
    st["glove"] = dict(lace, col="#3E383F", density=0.95, layers=[lay_lace("#837E8A", 0.032, 0.140, 0.48), cap])
    st["trousers"] = dict(col="#3A363A", weave=0.05, weave_period=0.028, diag=True, mottle=0.08, relief=0.4, density=0.70, layers=[U.lay_linen_folds(0.16, 0.10), U.lay_creases(6, 0.5, 57, 0.14), cap])
    st["trousers_seat"] = dict(col="#3A363A", weave=0.05, weave_period=0.028, diag=True, mottle=0.08, density=0.40, layers=[])
    # silver
    sil = dict(kind="silver", col=SILVER, tarnish=0.35)
    st["silver"] = dict(sil, density=1.2)
    st["rosette"] = dict(sil, density=1.75, layers=[lay_rose_window])
    st["rose"] = dict(sil, density=2.0, col="#C6CAD3", layers=[lay_rose_flower])
    st["links"] = dict(sil, density=0.9, layers=[lay_links])
    st["frame"] = dict(sil, density=1.3, layers=[lambda cv: cv.mul(0.80 + 0.30 * np.abs(np.sin(cv.V * math.pi * 14)))])
    st["mirror"] = dict(sil, density=1.6, layers=[lay_mirror])
    st["key"] = dict(kind="brass", col=GOLD, patina=0.30, density=1.1, layers=[lambda cv: cv.mul(1 + 0.25 * noise(cv, 0.03, 5))])
    st["gem"] = dict(kind="brass", col="#B9BEC8", patina=0.0, density=1.8, layers=[M.lay_garnet, lambda cv: cv.mul(np.where(cv.V > 0.6, 1.25, 1.0))])
    # leather
    boot = dict(kind="leather", col="#332D31")
    st["boot"] = dict(boot, layers=[U.lay_scuffs(0.20, 65, "#6E656A"), W.lay_road_dust(0.30, 0.30, 81, "#6A625E")])
    st["boot_shaft"] = dict(boot, density=1.0, layers=[U.lay_scuffs(0.16, 67, "#6E656A"), U.lay_creases(7, 0.6, 68, 0.16), lay_boot_lacing(), lay_piping(0.011, "#8A8692", False, False, True)])
    for q in st.values():
        q.setdefault("layers", [])
    return st


COLLAR_RIBS = []


def lay_hem_line(w=0.040):
    """The wing's edge: a broad pale binding on the hem, narrower up the front edge; not on the seam in the middle."""
    def f(cv):
        wire(cv, cv.sv - w * 0.62, w * 0.62, SILVER, 5, 0.8)
        d = cv.half - cv.su * SEAM_SIDE[0]
        wire(cv, d - 0.022, 0.020, SILVER, 6, 0.8)
    return f


SEAM_SIDE = [1.0]


def lay_shadow_bats(ribs):
    """His bats, once in every panel of her lining: the pair's sign."""
    return M.lay_big_bats(ribs, 13, 0.24, 3, 0.12, 0.80, "#481A24", "#54202A")


def lay_flounce(h=0.30):
    """The black lace flounce on the hem of the carmine underskirt."""
    lace = lay_lace("#8D8894", 0.034, 0.150, 0.58, scallop=0.045)

    def f(cv):
        old, hg = cv.img.copy(), cv.hgt.copy()
        up = h + 0.030 * np.abs(np.sin(cv.su * math.pi / 0.16))
        m = np.clip((up - cv.sv) / 0.012, 0, 1)
        lum = np.clip(cv.img.mean(axis=2) / max(1e-3, float(cv.img.mean())), 0.5, 1.5)
        cv.img = P.hexf("#2C272D")[None, None, :] * lum[..., None]
        lace(cv)
        cv.img = old * (1 - m[..., None]) + cv.img * m[..., None]
        cv.hgt = hg * (1 - m) + cv.hgt * m
        cv.mul(1 - 0.35 * np.exp(-np.clip(cv.sv - up, 0, None) / 0.03) * (cv.sv > up))
        wire(cv, cv.sv - up, 0.010, SILVER, 7)
    return f


def lay_lace_edge(h):
    lace = lay_lace("#9A95A2", 0.034, 0.150, 0.60, scallop=0.045)

    def f(cv):
        old, hg = cv.img.copy(), cv.hgt.copy()
        m = np.clip((h - cv.sv) / 0.012, 0, 1)
        cv.img = P.hexf("#3A343B")[None, None, :] * np.clip(cv.img.mean(axis=2) / max(1e-3, float(cv.img.mean())), 0.5, 1.5)[..., None]
        lace(cv)
        cv.img = old * (1 - m[..., None]) + cv.img * m[..., None]
        cv.hgt = hg * (1 - m) + cv.hgt * m
        wire(cv, cv.sv - h, 0.014, SILVER, 7)
    return f


def lay_lace_below(v):
    """The sleeve under the bell: lace from the elbow to the wrist."""
    lace = lay_lace("#8D8894", 0.034, 0.150, 0.50)

    def f(cv):
        old = cv.img.copy()
        cv.img = P.hexf("#3E383F")[None, None, :] * np.clip(cv.img.mean(axis=2) / max(1e-3, float(cv.img.mean())), 0.5, 1.5)[..., None]
        lace(cv)
        m = np.clip((v * cv.H - cv.sv) / 0.01, 0, 1)[..., None]
        cv.img = old * (1 - m) + cv.img * m
    return f


def lay_brocade(cell=0.30, seed=5, amount=0.34):
    """Tone on tone: pomegranates in ogees, like the hangings of a chapel."""
    def f(cv):
        n = noise(cv, 0.10, seed)
        col = np.floor(cv.su / cell + 0.5)
        x = (cv.su / cell - col)
        y = cv.sv / (cell * 1.5) + 0.5 * (np.abs(col) % 2)
        y = y - np.floor(y) - 0.5
        og = np.abs(np.abs(x) - 0.25 - 0.23 * np.cos(2 * math.pi * y))
        m = np.clip((0.035 - og) / 0.02, 0, 1)
        r, t = np.hypot(x, y * 1.5), np.arctan2(y * 1.5, x)
        m = np.maximum(m, np.clip((0.20 * (0.7 + 0.3 * np.cos(6 * t)) - r) / 0.03, 0, 1) * (np.abs(r - 0.09) > 0.02))
        cv.mul(1 + amount * m * (0.8 + 0.4 * n))
        cv.hgt = np.maximum(cv.hgt, 0.45 * m)
    return f


def lay_boot_lacing(n=8):
    def f(cv):
        x = ((cv.U - 0.75 + 0.5) % 1.0 - 0.5) * cv.W  # the front of the shaft
        for k in range(n):
            y = cv.H * (0.14 + 0.72 * k / (n - 1))
            step = cv.H * 0.72 / (n - 1)
            for s in (-1, 1):
                d = (cv.sv - y) - s * x * step / 0.12
                wire(cv, np.where(np.abs(x) < 0.060, d * 0.8, 9.0), 0.008, "#8F8A94", 4)
                r = np.hypot(x - s * 0.064, cv.sv - y)
                flat(cv, np.clip((0.018 - r) / 0.006, 0, 1), SILVER)
    return f


_ = (K, Q)
