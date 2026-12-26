"""Calun Morvane (postac.jelen_calun, mountskin_shade): the shroud of a necromancer queen, the rare drop of Morvane. Signature: a torn veil in three tiers
over the croup, charcoal over ash violet over bone grey, only the lowest with a bright frayed hem, a green thread that glows along the middle one, and two large grave lanterns with a sickly green flame that hang
from the outer tines on both sides of the rider. Up close: funeral script sewn along the hems, a yoke of old silver ribs that holds the cloth, black candles
burnt down on the antlers, a mourning veil over the brow, the keys of a crypt on the breast strap. Bones only as clean carved silver.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I jelen_calun.py --variant v2 --out DIR [--only sheet,close,...] [--fast]

v1a = lanterns on the antlers; v1b = lanterns on two silver crooks behind the saddle (kept for comparison); v2, v3 = the set. All tiers share the same folds
(`cols`), so they nest and never cut each other; the folds are in the mesh and painted from the same parity. What lies on the cloth or the collar names its
`host` (jelen_wiosna.fitted). Saddle, girth, stirrups and the leather over the old tack come from jelen_baza.py. The look keeps its two `wisp` effects."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import jelen_baza as J  # noqa: E402
from jelen_baza import CX, K, P, lay_grain, lay_panel, lay_seat_rim, leather  # noqa: E402
import jelen_ksiezyc as M  # noqa: E402  (links, bands round a tine, bridle skin, `put` and `flat`)
from jelen_ksiezyc import flat, noise, put, lay_coat, lay_silver_edge  # noqa: E402
import jelen_wiosna as S  # noqa: E402  (`half`, `on`, `fitted`, the skeleton of the antlers)
from warg_cien import segs, spline, tag, lay_tint  # noqa: E402
from kon_baza import lay_pads, lay_quilt  # noqa: E402

#  cloth: base, ridge of a fold, valley
CHAR = "#2F2C36", "#4D4858", "#1C1A22"
ASHV = "#665779", "#8C7BA0", "#41374F"
BONE = "#716B63", "#938B7F", "#4A4541"
FRAY = "#E2DACA"
FRAY_C, FRAY_A = "#8A8390", "#A498AE"  # the torn edge of the charcoal and of the violet: three bright hems one over another read as feathers from 35 studs
SILV, SILV_L, SILV_D = "#96989A", "#DDDDD6", "#3E4148"
HIDE, HIDE_D, HIDE_L, THREAD = "#35313C", "#211F27", "#77707F", "#B5AC9E"
FLAME, FLAME_M, FLAME_D = "#DDFFB4", "#6FE27C", "#1F6B47"
NC = 19  # columns of a tier, front .. rear
FOLDS = np.array([-.6, .5, 1, -.2, -1, -.3, .7, .9, -.7, -.9, .2, 1, .3, -.8, -.1, .9, .4, -1, -.2])  # how high each column stands: broad soft folds, no two alike


def fold_at(u, nc=NC):
    """The height of the folds at u 0 .. 1 of a piece with nc columns, -1 .. 1, the same for the mesh and for the painter."""
    k = u * (nc - 1)
    i = np.clip(np.floor(k).astype(int), 0, nc - 2)
    t = smooth(0, 1, k - i)
    return FOLDS[i % NC] * (1 - t) + FOLDS[(i + 1) % NC] * t


# ---------------------------------------------------------------------------------------------------------- painters
GLYPHS = ([[(0, 0), (0, 1), (.45, 1.25)], [(.45, 0), (.45, .8)]], [[(0, 0), (0, 1.6)], [(0, 1), (.5, .8), (.5, 0), (.1, -.1)]], [[(.5, 1), (0, .75), (0, .2), (.5, 0)], [(0, .5), (.45, .6)]],
          [[(0, 0), (0, 1)], [(.4, 0), (.4, 1)], [(.8, -.4), (.8, 1)], [(0, 1), (.4, .85), (.8, 1)]], [[(.2, 0), (.2, 1.5), (.6, 1.6)], [(-.05, .95), (.5, .95)]],
          [[(0, 1), (0, .1), (.5, 0), (.5, 1), (.5, -.45), (.05, -.5)]], [[(0, 0), (.5, .3), (0, .7), (.5, 1)], [(.25, 1.25), (.25, 1.4)]])


def script(x, y, x0, x1, h, seed=1, pen=0.011):
    """Funeral script (no real alphabet): narrow broken letters with diamond feet in a row from x0 to x1, x-height h, on the line y = 0."""
    r = np.random.default_rng(seed)
    k = np.zeros_like(x)
    at, n = x0, 0
    while at < x1 - 0.9 * h:
        g = GLYPHS[int(r.integers(len(GLYPHS)))]
        w = max(q[0] for pl in g for q in pl)
        lines = [[(at + a * h, b * h) for a, b in pl] for pl in g]
        box = (x > at - 0.4 * h) & (x < at + (w + 0.4) * h) & (y > -0.9 * h) & (y < 2.0 * h)
        if box.any():
            d = segs(x[box], y[box], lines)
            foot = np.full(d.shape, 9.0)
            for pl in lines:
                foot = np.minimum(foot, np.abs(x[box] - pl[0][0]) + np.abs(y[box] - pl[0][1]))
            k[box] = np.maximum(k[box], np.maximum(smooth(pen * 1.35, pen * 0.6, d), smooth(pen * 2.6, pen * 1.9, foot)))
        n += 1
        at += (w + 0.42) * h + (0.55 * h if n % 5 == 0 else 0)
    return k


def lay_shroud(tones, seed, words=0.0, size=0.075, hem=0.16, over=0.0, folds=1.0, calm=0.0, nc=NC, thread="#CFC6B6", fray=FRAY, glow=0.0):
    """One tier of grave cloth. U from the front to the rear in steps of the mesh's columns (odd ones are ridges), V 0 the torn hem .. 1 the top. Threads,
    long folds in three tones, a pale hem of loose fibres, script above it, a few mended rents, the shadow of the tier above.
    `fray`: the colour of the hem; `glow`: a green thread couched along it, so strong in the emissive map."""
    base, ridge, valley = tones

    def f(cv):
        n, m, q = noise(cv, 0.24, seed), noise(cv, 0.07, seed + 1), noise(cv, 0.014, seed + 2)
        fo = np.clip(fold_at(np.clip(cv.U + 0.010 * m, 0, 1), nc) + 0.10 * n, -1, 1)
        top = 1 - calm * smooth(0.45, 0.85, cv.V)
        cv.img = np.broadcast_to(P.hexf(base), cv.img.shape).astype(np.float32).copy()
        cv.img = L.mix(cv.img, ridge, folds * top * 0.80 * smooth(0.1, 1.0, fo))
        cv.img = L.mix(cv.img, valley, folds * top * 0.80 * smooth(0.0, -0.95, fo))
        cv.img = L.mix(cv.img, ridge, 0.22 * smooth(0.1, 0.8, m) + 0.30 * smooth(0.55, 0.05, cv.V))
        cv.img = L.mix(cv.img, valley, 0.35 * smooth(0.15, 0.8, -n))
        w = 0.024  # an open weave
        we = np.abs(np.sin(cv.su / w * math.pi)) * 0.5 + np.abs(np.sin(cv.sv / w * math.pi)) * 0.5
        cv.mul(0.84 + 0.20 * we + 0.07 * q)
        cv.hgt = 0.5 * fo * folds * top + 0.25 * we
        rg = np.random.default_rng(seed + 9)
        for _ in range(4):  # rents, sewn up with coarse stitches
            u, v, ln = rg.uniform(-0.42, 0.42) * cv.W, rg.uniform(0.40, 0.72) * cv.H, rg.uniform(0.10, 0.18)
            a, b = cv.su - u - 0.25 * (cv.sv - v), (cv.sv - v) / ln
            r = 0.020 * np.sqrt(np.clip(1 - b * b, 0, None))
            put(cv, smooth(r + 0.016, r + 0.006, np.abs(a)) * (np.abs(b) < 1.05), fray, 0.2, 0.2)
            cv.img = L.mix(cv.img, valley, smooth(r + 0.002, r - 0.004, np.abs(a)) * (np.abs(b) < 1))
            cv.img = L.mix(cv.img, thread, 0.9 * (np.abs(np.modf(b * 2.5 + 5)[0] - 0.5) < 0.09) * (np.abs(a) < 0.045) * (np.abs(b) < 0.9))
        if words:
            y = cv.sv - words * cv.H - 0.012 * fo
            k = script(cv.su, y, -cv.W / 2 + 0.06, cv.W / 2 - 0.02, size, seed, size * 0.15)
            line = np.maximum(np.exp(-((y + size * 0.85) / 0.007) ** 2), np.exp(-((y - size * 1.95) / 0.007) ** 2)) * (0.6 + 0.4 * np.sign(np.sin(cv.su * 150)))
            put(cv, np.maximum(k, 0.6 * line) * (0.45 + 0.25 * smooth(-0.6, 0.4, m)), thread, 0.8, 0.25)
        if over:
            cv.mul(1 - over * smooth(0.55, 0.95, cv.V))
        fib = np.abs(np.modf(cv.su / 0.021 + 0.8 * q + 40)[0] - 0.5) * 2  # loose fibres
        v = cv.V + 0.018 * q + (0.022 if glow else 0.055) * m  # (its width wanders: an even line reads as a zigzag border)
        cv.img = L.mix(cv.img, fray, 0.40 * smooth(hem * 1.5, hem * 0.8, v) * smooth(0.35, 0.8, fib))
        cv.img = L.mix(cv.img, fray, (0.80 + 0.15 * smooth(-0.4, 0.4, n)) * smooth(hem * 0.92, hem * 0.72, v))
        cv.img = L.mix(cv.img, valley, 0.22 * smooth(hem, hem * 0.3, v) * smooth(0.35, 0.1, fib))
        cv.hgt = cv.hgt + 0.5 * smooth(hem * 1.2, hem * 0.5, v) * fib
        if glow:
            y = (cv.V + 0.010 * n - hem * 1.22) * cv.H  # studs from the thread; it runs with the torn edge, laid down with small dark stitches
            k = smooth(0.034, 0.022, np.abs(y))
            tie = 0.35 * (np.abs(np.modf(cv.su / 0.09 + 40)[0] - 0.5) < 0.07)
            cv.img = L.mix(cv.img, valley, 0.6 * smooth(0.055, 0.035, np.abs(y)))
            cv.img = L.mix(cv.img, FLAME_M, k * (1 - tie))
            cv.hgt = cv.hgt + 0.6 * k
            tag(cv, "em", glow * k * (1 - tie))
    return f


def lay_inside(cv):
    """The wrong side of the longest tier: grey bone cloth, folds, shade toward the top."""
    fo = -fold_at(cv.U)
    cv.img = L.mix(np.broadcast_to(P.hexf("#7A7369"), cv.img.shape).astype(np.float32), "#A39B8C", 0.6 * smooth(0, 1, fo))
    cv.img = L.mix(cv.img, "#4B4551", 0.75 * smooth(0.25, 0.95, cv.V))
    cv.img = L.mix(cv.img, FRAY, 0.7 * smooth(0.12, 0.08, cv.V))


def lay_old(seed=1, dark=0.45):
    """Old silver: black in the hollows, warm grey, rubbed bright on its ridges."""
    def f(cv):
        n, q = noise(cv, 0.07, seed), noise(cv, 0.02, seed + 1)
        cv.img = L.mix(cv.img, SILV_D, dark * smooth(0.0, 0.9, n) + 0.10 * q)
        cv.img = L.mix(cv.img, SILV_L, 0.50 * smooth(0.25, 0.9, q - 0.5 * n))
    return f


def old(seed=1, layers=(), dens=1.0, dark=0.45):
    return dict(kind="cloth", col=SILV, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=[lay_old(seed, dark), *layers])


def lay_ribbone(cv):
    """A carved rib: a bright ridge down its middle, cut grooves beside it, black where it meets the cloth, a notched collar at its head."""
    a = np.abs(cv.U - 0.5) * 2
    cv.img = L.mix(cv.img, SILV_L, 0.85 * smooth(0.34, 0.10, a))
    cv.img = L.mix(cv.img, SILV_D, 0.75 * np.exp(-((a - 0.52) / 0.07) ** 2) + 0.8 * smooth(0.80, 1.0, a))
    for v in (0.86, 0.91, 0.96):
        cv.img = L.mix(cv.img, SILV_D, 0.8 * np.exp(-((cv.V - v) / 0.008) ** 2))
    k = (np.abs(np.modf(cv.V * 9)[0] - 0.5) < 0.05) * smooth(0.6, 0.7, a) * (cv.V < 0.8)
    cv.img = L.mix(cv.img, SILV_D, 0.7 * k)
    cv.hgt = smooth(0.7, 0.1, a) - 0.6 * np.exp(-((a - 0.52) / 0.07) ** 2)


def lay_spineplate(cv):
    """The strap down the spine: black leather under a row of carved silver plaques, one to a rib, each a pointed quatrefoil."""
    cv.img = L.mix(np.broadcast_to(P.hexf(HIDE_D), cv.img.shape).astype(np.float32), HIDE_L, 0.25 * smooth(0.1, 0.8, noise(cv, 0.05, 3)))
    n = 6
    y = (np.modf(cv.V * n)[0] - 0.5) * cv.H / n
    x = cv.su
    d = np.maximum(np.abs(x) / 0.085 + np.abs(y) / 0.095, 0.55 * np.hypot(x, y) / 0.045)
    k = smooth(1.05, 0.98, d)
    put(cv, k, SILV, 0.9, 0.6)
    cv.img = L.mix(cv.img, SILV_L, 0.8 * k * smooth(0.72, 0.85, d))
    cv.img = L.mix(cv.img, SILV_D, 0.9 * k * smooth(0.55, 0.45, d) * smooth(0.20, 0.30, d))
    put(cv, smooth(0.028, 0.02, np.abs(np.abs(x) - 0.5 * cv.W + 0.03)), "#8D8579", 0.5, 0.3)


def flame_shape(x, y, w, h):
    """How deep in a flame (1 the heart .. 0 its edge): foot at y 0, tip at h, w = half its width."""
    t = np.clip(y / h, 0, 1)
    r = w * np.sqrt(np.clip(t * 5.0, 0, 1)) * (1 - t) ** 0.72 * 1.25
    return np.where((y > 0) & (y < h), np.clip(1 - np.abs(x - 0.12 * w * np.sin(t * 5)) / np.maximum(r, 1e-4), 0, 1), 0)


def lay_pane(cv):
    """A pane of the grave lantern: old glass full of green light, the flame of a stub of candle behind it, a pointed tracery of lead above."""
    x, y = cv.U - 0.5, cv.V
    n = noise(cv, 0.12, 5)
    r = np.hypot(x / 0.62, (y - 0.40) / 0.62)
    cv.img = L.mix(np.broadcast_to(P.hexf("#45C46C"), cv.img.shape).astype(np.float32), "#8FF08C", smooth(0.75, 0.15, r + 0.10 * n))
    cv.img = L.mix(cv.img, "#2C8A58", 0.85 * smooth(0.62, 1.05, r + 0.12 * n))
    e = 0.40 + 0.40 * smooth(1.0, 0.2, r)
    d = flame_shape(x, y - 0.17, 0.25, 0.60)
    cv.img = L.mix(cv.img, "#B2FF9A", smooth(0.0, 0.25, d))
    cv.img = L.mix(cv.img, FLAME, smooth(0.25, 0.60, d))
    e = np.maximum(e, 0.80 * smooth(0.0, 0.2, d) + 0.20 * smooth(0.3, 0.6, d))
    wax = (np.abs(x) < 0.15 + 0.02 * np.sin(y * 60)) & (y < 0.17)
    cv.img = L.mix(cv.img, "#15231D", 0.9 * wax)
    arch = np.abs(np.hypot(np.abs(x) + 0.12, np.maximum(y - 0.62, 0)) - 0.50)  # two arcs that meet in a point
    lead = np.maximum(smooth(0.032, 0.018, arch) * (y > 0.5), smooth(0.050, 0.036, np.minimum(0.5 - np.abs(x), np.minimum(y, 1 - y) * 1.5)))
    top = (np.hypot(np.abs(x) + 0.12, np.maximum(y - 0.62, 0)) > 0.50) & (y > 0.62)
    cv.img = L.mix(cv.img, "#1D5C41", 0.75 * top)
    lead = np.maximum(lead, 0.0 * top)
    cv.img = L.mix(cv.img, "#1B2420", 0.95 * lead)
    tag(cv, "em", np.clip(e, 0, 1) * (1 - 0.95 * lead) * (1 - wax) * (1 - 0.5 * top))
    cv.hgt = lead


def lay_roof(cv):
    """The lantern's roof: hammered silver, black ribs of soot over each pane, a pierced row that glows."""
    u = np.modf(cv.U * 6)[0] - 0.5
    cv.mul(np.full_like(cv.V, 0.62))
    cv.img = L.mix(cv.img, SILV_D, 0.6 * smooth(0.34, 0.0, np.abs(u)) * smooth(0.9, 0.1, cv.V))
    k = smooth(0.13, 0.09, np.hypot(u, (cv.V - 0.24) * 2.2))
    cv.img = L.mix(cv.img, FLAME_M, k)
    cv.img = L.mix(cv.img, SILV_L, 0.7 * smooth(0.44, 0.49, np.abs(u)))
    tag(cv, "em", 0.8 * k)


def lay_wax(cv):
    """Black candle: soot-black wax with a dull violet light on it, runs down to its foot, a grey rim where it was last alight."""
    n = noise(cv, 0.05, 17)
    run = np.abs(np.modf(cv.U * 5 + 0.4 * n)[0] - 0.5) * 2
    cv.img = L.mix(np.broadcast_to(P.hexf("#25212B"), cv.img.shape).astype(np.float32), "#5D5568", 0.65 * smooth(0.45, 0.9, run) * smooth(1.0, 0.5, cv.V))
    cv.img = L.mix(cv.img, "#8B8296", 0.6 * np.exp(-((cv.V - 0.80) / 0.05) ** 2))
    cv.hgt = 0.6 * run


def lay_flame(cv):
    cv.img = L.mix(np.broadcast_to(P.hexf(FLAME_M), cv.img.shape).astype(np.float32), FLAME, smooth(0.75, 0.25, cv.V))
    tag(cv, "em", 0.75 + 0 * cv.U)


def lay_gothic(cv):
    """The rear bow: an arcade of pointed arches in old silver on dark violet, a candle in every other one."""
    n = noise(cv, 0.08, 41)
    cv.img = L.mix(np.broadcast_to(P.hexf("#3A3348"), cv.img.shape).astype(np.float32), "#5A4F70", 0.6 * smooth(-0.3, 0.8, n))
    w = cv.W / 9
    i = np.floor(cv.su / w + 0.5).astype(int)
    x, y = cv.su - i * w, cv.sv
    h = 0.42 * cv.H
    a = np.hypot(np.abs(x) + 0.30 * w, np.maximum(y - h, 0))
    inside = a < 0.74 * w
    cv.img = L.mix(cv.img, "#1B1822", 0.85 * inside)
    k = np.maximum(smooth(0.13 * w, 0.07 * w, np.abs(a - 0.76 * w)), smooth(0.030, 0.022, cv.sv))
    k = np.maximum(k, smooth(0.10 * w, 0.05 * w, np.abs(np.hypot(np.abs(x) - 0.5 * w, y - h - 1.05 * w) - 0.17 * w)))
    put(cv, k, SILV, 0.9, 0.5)
    c = (i % 2 == 0) & (np.abs(x) < 0.12 * w) & (y < 0.30 * cv.H)
    cv.img = L.mix(cv.img, "#8D8579", 0.9 * c)
    d = flame_shape(x, y - 0.31 * cv.H, 0.13 * w, 0.24 * cv.H) * (i % 2 == 0)
    cv.img = L.mix(cv.img, "#A8E8A0", smooth(0.05, 0.4, d))
    tag(cv, "em", 0.35 * smooth(0.1, 0.5, d))


def lay_knob(cv):
    """The front knob: black leather, a silver band of script, a carved silver rose of eight petals on its crown."""
    n = noise(cv, 0.06, 51)
    cv.img = L.mix(np.broadcast_to(P.hexf(HIDE), cv.img.shape).astype(np.float32), HIDE_L, 0.30 * smooth(0.2, 0.9, n))
    b = smooth(0.56, 0.58, cv.V)
    cv.img = L.mix(cv.img, SILV, b)
    cv.img = L.mix(cv.img, SILV_D, 0.5 * b * smooth(0.0, 0.8, n))
    k = script(cv.su, cv.sv - 0.655 * cv.H, -cv.W / 2, cv.W / 2 + 0.05, 0.055, 6, 0.010)
    cv.img = L.mix(cv.img, "#1F1D26", 0.9 * k)
    p = np.abs(np.modf(cv.U * 8)[0] - 0.5) * 2
    t = smooth(0.80, 0.84, cv.V)
    cv.img = L.mix(cv.img, SILV_L, 0.7 * t * smooth(0.7, 0.2, p))
    cv.img = L.mix(cv.img, SILV_D, 0.85 * t * smooth(0.84, 0.97, p) + 0.8 * np.exp(-((cv.V - 0.82) / 0.012) ** 2))
    cv.hgt = 0.6 * b + t * (1 - p) - 0.7 * k


def lay_window(front):
    """Tooled on the flap, behind the rider's calf: a pointed window with a lantern in it, two wilted lilies, a line of script at the foot."""
    def f(cv):
        x, y = (cv.su + 0.20 * cv.W * front) * front, cv.sv - 0.20 * cv.H
        H = 0.52 * cv.H
        hw = 0.20 * H / 0.52
        a = np.where(y < 0.42 * H, np.abs(x), np.hypot(np.abs(x) + 0.45 * hw, y - 0.42 * H) - 0.45 * hw)
        d = np.maximum(a - hw, -y)
        cv.img = L.mix(cv.img, "#1F1B28", 0.85 * smooth(0.004, -0.004, d))
        k = np.maximum(smooth(0.014, 0.007, np.abs(d)), 0.7 * smooth(0.008, 0.003, np.abs(d + 0.035)))
        ly = y - 0.20 * H  # the lantern
        body = [[(-.055, 0), (.055, 0), (.068, .15), (-.068, .15), (-.055, 0)], [(-.085, .15), (0, .235), (.085, .15)], [(0, .235), (0, .32)], [(0, 0), (0, -.04)], [(-.03, -.04), (.03, -.04)]]
        k = np.maximum(k, smooth(0.012, 0.006, segs(x, ly, body)))
        fl = flame_shape(x, ly - 0.02, 0.034, 0.12)
        for sd in (-1, 1):  # lilies: a bowed stem, a hanging cup
            st = [(sd * (hw + 0.05), -0.02), (sd * (hw + 0.06), 0.16), (sd * (hw + 0.09), 0.27), (sd * (hw + 0.145), 0.29), (sd * (hw + 0.17), 0.235)]
            k = np.maximum(k, smooth(0.010, 0.005, segs(x, y, [st, [(sd * (hw + 0.17), 0.235), (sd * (hw + 0.135), 0.15), (sd * (hw + 0.17), 0.17), (sd * (hw + 0.205), 0.15), (sd * (hw + 0.17), 0.235)],
                                                                  [(sd * (hw + 0.055), 0.08), (sd * (hw + 0.115), 0.13)]])))
        k = np.maximum(k, script(cv.su, cv.sv - 0.105 * cv.H, -0.44 * cv.W, 0.44 * cv.W, 0.055, 8, 0.0085))
        put(cv, k, "#BDB4A6", 0.8, 0.4)
        cv.img = L.mix(cv.img, "#A9E3A0", smooth(0.05, 0.4, fl))
    return f


def lay_shield(cv):
    """The breast plate: a carved frame, a pointed window of green glass in lead."""
    x, y = cv.su, cv.sv - 0.50 * cv.H
    d = np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge) - 0.05
    cv.img = L.mix(cv.img, SILV_D, 0.8 * np.exp(-((d - 0.055) / 0.008) ** 2))
    cv.img = L.mix(cv.img, SILV_L, 0.6 * smooth(0.045, 0.02, d))
    r = np.where(y < 0.06, np.maximum(np.abs(x), -y + 0.0), np.hypot(np.abs(x) + 0.045, y - 0.06) - 0.045)
    k = smooth(0.062, 0.056, np.where(y < 0, np.hypot(x, y) , r))
    cv.img = L.mix(cv.img, "#19221E", smooth(0.078, 0.070, np.where(y < 0, np.hypot(x, y), r)))
    cv.img = L.mix(cv.img, "#6FCB86", k)
    cv.img = L.mix(cv.img, "#DDFBC8", 0.8 * k * np.exp(-(((x + 0.015) / 0.02) ** 2 + ((y - 0.03) / 0.045) ** 2)))
    tag(cv, "em", 0.35 * k)


def styles():
    st = J.base_styles()
    st["t_char"] = flat(CHAR[0], [lay_shroud(CHAR, 3, words=0.32, size=0.060, hem=0.10, calm=0.9, thread="#8F8890", fray=FRAY_C)])
    st["t_ash"] = flat(ASHV[0], [lay_shroud(ASHV, 13, words=0.37, size=0.055, hem=0.115, over=0.35, thread="#B3A6BC", fray=FRAY_A, glow=0.75)])
    st["t_bone"] = flat(BONE[0], [lay_shroud(BONE, 23, words=0.0, hem=0.20, over=0.55, folds=0.9)])
    st["r_ash"] = flat(ASHV[0], [lay_shroud(ASHV, 33, words=0.0, hem=0.09, nc=7, fray=FRAY_A, glow=0.75)])
    st["r_bone"] = flat(BONE[0], [lay_shroud(BONE, 43, words=0.0, hem=0.14, over=0.35, nc=7)])
    st["f_char"] = flat(CHAR[0], [lay_shroud(CHAR, 53, words=0.45, size=0.060, hem=0.12, nc=11, fray=FRAY_C)])
    st["f_ash"] = flat(ASHV[0], [lay_shroud(ASHV, 63, words=0.0, hem=0.18, over=0.35, nc=11)])
    st["v_char"] = flat(CHAR[0], [lay_shroud(CHAR, 73, words=0.0, hem=0.20, nc=9)])
    st["shred"] = flat(ASHV[0], [lay_shroud(ASHV, 83, words=0.0, hem=0.16, folds=0.5, nc=3, fray=FRAY_A)])
    st["shredb"] = flat(BONE[0], [lay_shroud(BONE, 93, words=0.0, hem=0.16, folds=0.5, nc=3)])
    st["inside"] = flat("#7A7369", [lay_inside], density=0.5)
    st["ribbone"] = old(4, [lay_ribbone])
    st["croupbone"] = old(4, [lay_ribbone, lambda cv: cv.mul(np.full_like(cv.V, 0.60))], dark=0.6)  # (bright, six of them read as grey stripes from behind)
    st["spineplate"] = flat(HIDE_D, [lay_spineplate], density=1.5)
    st["shield"] = old(10, [lay_shield], dark=0.35)
    st["pane"] = flat("#5CD07C", [lay_pane])
    st["roof"] = old(6, [lay_roof], dark=0.55)
    st["post"], st["iron"], st["silver"] = old(7), old(8, dark=0.7), old(9)
    st["buckle"], st["nail"] = old(14), old(15, dark=0.6)
    st["wax"], st["flame"] = flat("#25212B", [lay_wax]), flat(FLAME_M, [lay_flame])
    st["wick"] = flat("#9A948C", [])
    st["coat"] = flat(M.COAT, [lay_coat()], density=0.4)
    lea = lambda c, s, lay=(), rub=0.35, **kw: leather(c, s, layers=list(lay), rub=rub, rub_col=HIDE_L, stitch=False, **kw)  # noqa: E731
    grain = dict(col=HIDE_L)
    edge = lambda at, w, **k: lay_silver_edge(at, w, col="#A79F92", **k)  # noqa: E731
    st["strap"] = lea(HIDE_D, 4, [L.lay_stitches((0.02,), ends=False, col=THREAD, seed=9)])
    st["rein"] = lea("#3A3444", 5, [L.lay_stitches((0.02,), ends=False, col=THREAD, seed=4)])
    st["collar"] = lea("#443C52", 52, [lay_grain(0.042, 2, **grain), edge(0.055, 0.018, top=True)])
    st["apron"] = lea(HIDE, 53, [lay_grain(seed=3, **grain), edge(0.08, 0.014)])
    for sd in (-1, 1):
        st["flap%d" % sd] = lea("#433D4C", 3, [lay_grain(seed=4, **grain), lay_window(-sd), lay_panel(-sd, box=(0.215, 0.425, 0.13, 0.76), col="#28242F", rub="#7D7686"), edge(0.055, 0.016)], 0.25)
    st["seat"] = lea("#453D55", 1, [lay_pads(), lay_grain(0.03, 8, 0.25, col="#6F6584")])
    st["padded"] = lea("#453D55", 2, [lay_quilt()])
    st["seatrim"] = leather(HIDE_D, 6, layers=[lay_seat_rim("#A79F92")], stitch=False, rub=0.0)
    st["girth"] = lea("#2C2833", 14, [J.B.lay_band(), lay_tint("#A79F92")], 0.25)
    st["stirrupstrap"] = lea("#4A4356", 15, [L.lay_stitches((0.026,), ends=False, col=THREAD, seed=8), J.B.lay_holes()], 0.45)
    st["fender"] = lea("#3D3746", 16, [edge(0.05, 0.014)])
    st["bowrim"] = old(4, dens=1.3)
    st["cantle"] = flat("#3A3348", [lay_gothic], density=1.5)
    st["pommel"] = flat(HIDE, [lay_knob])
    st["stirrup"] = old(12, [lambda cv: cv.mul(np.full_like(cv.V, 0.80))], dark=0.6)
    st["tread"] = old(13, [lambda cv: cv.mul(np.full_like(cv.V, 0.5))], dark=0.6)
    return st


# ---------------------------------------------------------------------------------------------------------- the set
class ShroudStag(J.StagSet):
    CARRIED = ("Zebra", "Piers", "Strzepy", "Welon")
    PATCHES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jelen_calun_laty.json")
    LOW = 0.075  # how much lower the shroud lies on top of the croup than the spring cape: Straznik Lasu's cape comes down there
    bridle, link3, chain, tine, wrap = M.MoonStag.bridle, M.MoonStag.link3, M.MoonStag.chain, M.MoonStag.tine, M.MoonStag.wrap
    whole, note, half, skeleton, reins, hosted = (getattr(S.SpringStag, k) for k in ("whole", "note", "half", "skeleton", "reins", "fitted"))
    NQ = 7
    CUT = ((0.00, 0, 0.78, 1.84), (0.10, 17, 0.77, 1.95), (0.20, 34, 0.74, 2.12), (0.31, 51, 0.72, 2.26), (0.42, 68, 0.74, 2.34), (0.53, 2.78, 0.80, 2.36), (0.64, 2.46, 0.94, 2.36),
           (0.75, 2.15, 1.12, 2.42), (0.86, 1.86, 1.34, 2.48), (0.94, 1.62, 1.50, 2.52), (1.00, 1.42, 1.64, 2.55))

    def __init__(self, variant):
        super().__init__()
        self.variant = variant
        self.rg = np.random.default_rng(12)
        self.k = 0

    def yk(self, s, f, off=0.0):
        """Round the neck, past the breast as well (the shell only knows -190 .. 190 degrees)."""
        f = np.asarray(f, float)
        return super().yk(s, np.where(f > 185, f - 360, f), off)

    def on(self, sd, s, q, off=0.0):
        return S.SpringStag.on(self, sd, s, q, off - (self.LOW + 0.035 * float(smooth(0, 0.14, q) * smooth(0.32, 0.18, q))) * float(smooth(0.66, 0.30, s)))

    # ------------------------------------------------------------------------------------------------ the shroud
    def bind_cloth(self):
        st = self.st
        low = L.surface_bind(st, self.croup_skin & (st.m.pos[:, 1] > 2.7) & (np.abs(st.m.pos[:, 0] - CX) > 0.4), 60)
        surf = self.b_croup

        def bind(pos):
            k = smooth(3.2, 2.7, pos[:, 1])[:, None]
            q = pos.copy()
            q[:, 1] = np.maximum(q[:, 1], 2.95)
            return surf(pos) * (1 - k) + low(q) * k
        bind.keep = self.croup_skin
        return bind

    @staticmethod
    def ragged(n, seed, big, small):
        """How much longer each column of a torn hem is: broad waves and single shreds, no even row of teeth."""
        r = np.random.default_rng(seed)
        out, k = np.zeros(n), 0
        while k < n:  # a shred is three to five columns wide with a blunt, slanting end (single points read as feathers), a cut goes up between two of them
            w = int(r.integers(3, 6))
            lean, ln = r.uniform(-0.45, 0.45), r.uniform(0.35, 1.0) * big
            for i in range(w + 1):
                if k + i < n:
                    out[k + i] = -small * r.uniform(0.6, 1.4) if i in (0, w) else ln * (0.75 + lean * (2 * i / w - 1) + r.uniform(-0.12, 0.12))
            k += w
        cut = int(r.integers(3, n - 3))  # one deep tear in every hem
        out[cut] -= 1.6 * big
        out[cut + 1] -= 0.5 * big
        return out + np.interp(np.arange(n), np.linspace(0, n - 1, 4), r.uniform(-1, 1, 4)) * 0.6 * big

    #  name, style, from s, hem s at the front and the rear, its lift there, share of the length per row
    TIERS = (("t_bone", 0.56, 1.02, 1.05, 0.000, (1, 0.92, 0.78, 0.60, 0.35, 0)), ("t_ash", 0.26, 0.76, 0.80, 0.036, (1, 0.92, 0.76, 0.50, 0.24, 0)), ("t_char", 0.0, 0.47, 0.50, 0.074, (1, 0.90, 0.74, 0.55, 0.36, 0.18, 0)))

    def fold(self, s):
        return np.interp(s, (0, 0.24, 0.42, 1.0), (0.0, 0.006, 0.036, 0.080))

    def shroud(self):
        from scipy.interpolate import RectBivariateSpline
        st, rg = self.st, self.rg
        self.b_mantle = bind = self.bind_cloth()
        self.sheet = {}
        for sd in (-1, 1):
            P0 = self.half(sd)
            self.sheet[sd] = [RectBivariateSpline(np.linspace(0, 1, self.NQ), [c[0] for c in self.CUT], P0[..., k], kx=1, ky=2) for k in range(3)]
        q = np.linspace(0, 1, NC)
        self.cols = q + np.concatenate([[0], rg.uniform(-0.30, 0.30, NC - 2) / (NC - 1), [0]])
        par = FOLDS
        for i, (style, s0, h0, h1, off, part) in enumerate(self.TIERS):
            for sd in (-1, 1):
                rag = self.ragged(NC, 5 + 3 * i + (sd > 0), 0.085, 0.050)
                hem = h0 + (h1 - h0) * self.cols + rag
                hem[0] = min(hem[0], h0)
                rows, inn = [], []
                for j, t in enumerate(part):
                    row, back = [], []
                    for k, qq in enumerate(self.cols):
                        s = s0 + (hem[k] - s0) * t
                        lift = off * smooth(s0 - 0.02, s0 + 0.30, s) if i else 0.0
                        lift = (0.004 if i == 2 else 0.0) + lift + self.fold(s) * (par[k] * (0.5 + 0.5 * (j > 0)) + 0.6)
                        dq = 0.012 * par[k] if j == 0 else 0  # shreds lean
                        p, n = self.on(sd, s, float(qq + dq), lift)
                        row.append(p)
                        back.append(p - n * (0.016 + 0.016 * (0 < j) * (0 < k < NC - 1)))
                    rows.append(row)
                    inn.append(back)
                rows, inn = np.array(rows), np.array(inn)
                mid = V(CX, 2.4, 1.2)
                name = f"{style}{sd}"
                c = rows.reshape(-1, 3).mean(0)
                p = st.grid(name, rows, "shroud", style, bind, "Calun", uv="norm", inside=c - V(sd * 4, 2.5, 0.6), share=style, dens=1.25)
                p.soft = True
                if i == 0:
                    b = st.grid(f"in{sd}", inn, "shroud", "inside", bind, "Calun", uv="norm", inside=c + V(sd * 5, 2, 0), share="inside", dens=0.5)
                    b.turned, b.soft = np.ones(rows.shape[0] * NC, bool), True
        del mid

    def ribs(self):
        """The yoke over the croup: a strap down the spine with plaques, from it three carved ribs a side that hold the first tier."""
        st = self.st
        z = np.linspace(0.90, 1.56, 7)
        rows, nn = self.rp(z[:, None], np.array([-9, -4.5, 4.5, 9])[None], np.interp(z, (0.9, 1.05), (0.050, 0.030))[:, None])
        self.note(st.plate("spine", rows, "night", "spineplate", self.b_croup, "Zebra", nn, thick=0.03, dens=1.0), "t_char1")
        for sd in (-1, 1):
            for i, (q0, s1, w) in enumerate(((0.22, 0.38, 0.080), (0.53, 0.41, 0.086), (0.84, 0.37, 0.074))):
                rows = []
                for t in np.linspace(0, 1, 7):
                    s, q = self.RIB0 + (s1 - self.RIB0) * t, q0 + 0.10 * math.sin(t * 2.2) - 0.02
                    k = w * (1.15 if t == 0 else 1 - 0.25 * t if t < 0.99 else 0.08)
                    wide = np.linalg.norm(self.on(sd, s, 1)[0] - self.on(sd, s, 0)[0])
                    rows.append([self.on(sd, s, q + e * k / wide, 0.020 + self.fold(s) * 1.6 + (0.024 if e == 0 and t < 0.99 else 0) - 0.012 * abs(e))[0] for e in (-1, 0, 1)])
                self.rib(f"rib{sd}{i}", np.array(rows)[::-1], self.b_mantle, f"t_char{sd}", self.on(sd, 0.2, q0)[1], "croupbone")

    def rib(self, name, rows, bind, host, n, style="ribbone"):
        p = self.st.grid(name, rows, "moon", style, bind, "Zebra", uv="norm", inside=rows.reshape(-1, 3).mean(0) - unit(n) * 4, share=style, dens=1.6)
        return self.note(p, host)

    def rear(self):
        """Two torn falls beside the tail, over the back of the thighs: what a rider's camera sees between the tiers."""
        m = self.st.m
        nx, ny = 9, 26
        xs, ys = np.linspace(0.18, 0.90, nx), np.linspace(1.9, 3.5, ny)
        on = self.croup_skin & (m.pos[:, 2] > 1.2)
        low = L.surface_bind(self.st, self.croup_skin & (m.pos[:, 1] > 2.1) & (m.pos[:, 2] > 1.3), 14)
        for sd in (-1, 1):
            org = np.stack([np.repeat((CX + sd * xs)[None], ny, 0), np.repeat(ys[:, None], nx, 1), np.full((ny, nx), 1.0)], -1)
            sh = L.Shell(m, L.face_mask(m, on), org, np.broadcast_to(V(0, 0, 1), (ny, nx, 3)), reach=2.2, grow=3, soft=1.2)
            for i, (style, top, hem, off) in enumerate((("r_bone", 2.95, 2.16, 0.110), ("r_ash", 3.16, 2.52, 0.165))):
                n = 7
                rag = self.ragged(n, 31 + i * 2 + (sd > 0), 0.10, 0.12)
                rows = []
                for j, t in enumerate((1, 0.86, 0.55, 0.25, 0)):
                    row = []
                    for k in range(n):
                        x = 0.24 + 0.58 * k / (n - 1)
                        tp = top - 0.10 * abs(k - 3) / 3 - 0.30 * smooth(0.45, 0.24, x)
                        y = tp + (hem + rag[k] - tp) * t
                        v, u = (y - 1.9) / 1.6, (x - 0.18) / 0.72
                        q = sh.at(np.clip(v, 0, 1), np.clip(u, 0, 1), 0.0)
                        f = 0.028 * (1 if k % 2 else -1) * min(1, 0.3 + t)
                        row.append(V(CX + sd * x, y, q[2] + off + f - (0.16 if t == 0 else 0.05 * smooth(0.45, 0.8, x) * (t < 0.3))))
                    rows.append(row)
                rows = np.array(rows)
                #  it hangs: nowhere further in than the cloth above it
                for j in range(len(rows) - 2, -1, -1):
                    rows[j, :, 2] = np.maximum(rows[j, :, 2], rows[j + 1, :, 2] - 0.05)
                p = self.st.grid(f"{style}{sd}", rows, "shroud", style, low, "Calun", uv="norm", inside=rows.reshape(-1, 3).mean(0) - V(0, 0, 4), share=style, dens=1.1)
                p.soft = True

    def shreds(self):
        """Long single strips that have come loose from the hems and trail behind."""
        for sd in (-1, 1):
            for i, (s, q, ln, w) in enumerate(((0.96, 0.94, 0.50, 0.075), (0.72, 1.0, 0.55, 0.070), (0.97, 0.30, 0.38, 0.065))):
                p, n = self.on(sd, s, q, 0.10)
                rows = []
                a = unit(V(sd * 0.15, 0, 1.0) - n * n[2] * 0.6)
                for t, k in ((1, 0.10), (0.66, 0.85), (0.33, 1.0), (0, 0.8)):
                    c = p + V(sd * 0.10 * t, -ln * t, 0.16 * t * t) + a * 0.05 * math.sin(4.5 * t + i) + n * 0.02 * math.sin(5 * t)
                    rows.append([c + a * w * k * e + n * (0.018 if e == 0 else 0) for e in (-1, 0, 1)])
                for f in (1, -1):  # (it hangs free: cloth on both sides)
                    g = self.st.grid(f"shred{sd}{i}{f}", np.array(rows) + n * 0.010 * f, "shroud", "shred", self.whole(self.b_mantle, p), "Strzepy", uv="norm", inside=p - n * 4 * f - V(0, 0.3, 0), share="shred", dens=1.2)
                    g.soft = True
                    self.note(g, f"t_bone{sd}" if s > 0.9 else f"t_ash{sd}", p)

    # ------------------------------------------------------------------------------------------------ lanterns
    def lantern(self, sd, p, b, R=0.40, turn=0.0, z=1.0):
        """A grave lantern of old silver under the point p: six panes of green light between posts, a spired roof, a point below."""
        up = V(0, 1, 0)
        hexa = lambda r, y, n=6: [p + up * y * z + V(math.sin(t), 0, math.cos(t)) * r * z for t in np.linspace(0, 2 * math.pi, n + 1)[:-1] + turn]  # noqa: E731
        y1, y0 = -0.50, -1.16  # top and foot of the glass
        for i in range(6):
            a, c = hexa(R * 1.0, y0), hexa(R * 1.12, y1)
            j = (i + 1) % 6
            q = self.st.grid(f"pane{sd}{i}", np.array([[a[i], a[j]], [c[i], c[j]]]), "glow", "pane", b, "Latarnie", uv="norm", inside=p + up * (y0 + y1) / 2 * z, share="pane", dens=2.0)
            q.W, q.H = 0.36, 0.66
            self.st.tube(f"post{sd}{i}", [a[i] * 1.0, c[i] * 1.0], 0.034 * z, "moon", "post", b, "Latarnie", sides=3, share="post", cap=False, dens=1.2)
        self.st.grid(f"roof{sd}", np.array([hexa(R * 1.08, y1 - 0.02), hexa(R * 1.42, y1 + 0.00), hexa(R * 1.30, y1 + 0.06), hexa(R * 0.62, y1 + 0.24), hexa(R * 0.22, y1 + 0.34)]), "moon", "roof", b, "Latarnie",
                     closed=True, uv="norm", inside=p + up * (y1 + 0.1) * z, share="roof", caps=(None, p + up * (y1 + 0.50) * z), dens=1.5)
        self.st.grid(f"foot{sd}", np.array([hexa(R * 0.30, y0 - 0.17), hexa(R * 0.95, y0 - 0.07), hexa(R * 1.22, y0 - 0.03), hexa(R * 1.12, y0 + 0.03)]), "moon", "silver", b, "Latarnie", closed=True, uv="norm",
                     inside=p + up * y0 * z, share="foot", caps=(p + up * (y0 - 0.32) * z, None), dens=1.2)
        for i in range(0, 6):  # spikes on the corners of the roof
            e = V(math.sin(turn + i * math.pi / 3), 0, math.cos(turn + i * math.pi / 3))
            c = p + up * (y1 + 0.02) * z + e * R * 1.34 * z
            rows = np.array([[c + e * 0.04 * math.cos(t) * z + np.cross(e, up) * 0.04 * math.sin(t) * z for t in (0, 2.1, 4.2)]])
            rows = np.concatenate([rows, rows * 0.35 + (c + up * 0.10 * z + e * 0.05) * 0.65])
            self.st.grid(f"spike{sd}{i}", rows, "moon", "post", b, "Latarnie", closed=True, uv="norm", share="post", inside=c, caps=(None, c + up * 0.17 * z + e * 0.06), dens=1.2).soft = True

    def lanterns(self):
        for sd in (-1, 1):
            if self.variant == "v1b":
                b = self.b_saddle
                q = [V(CX + sd * 0.62, 3.75, 0.86), V(CX + sd * 0.95, 4.35, 1.00), V(CX + sd * 1.35, 5.05, 1.08), V(CX + sd * 1.72, 5.20, 1.04), V(CX + sd * 1.86, 4.98, 1.00)]
                self.st.tube(f"crook{sd}", spline(q, 12), lambda i: 0.075 - 0.0035 * i, "moon", "silver", b, "Latarnie", sides=5, share="crook")
                p = q[-1]
                self.link3(f"hook{sd}", p - V(0, 0.08, 0), V(0, 1, 0), V(1, 0, 0), b, "Latarnie")
                self.lantern(sd, p - V(0, -0.02, 0), b, turn=0.3)
                continue
            b = self.b_antler
            c, r = self.tine(sd, 5.93, -1.86, 1.3)
            self.wrap(f"wrapout{sd}", c, V(0, 1, 0), max(r, 0.05) + 0.02, b, "Latarnie")
            p = c + V(sd * (r + 0.06), -0.05, r + 0.10)
            self.chain(f"drop{sd}", [p, p + V(0, -0.16, 0), p + V(0, -0.33, 0)], b, "Latarnie")
            self.lantern(sd, p + V(0, -0.27, 0), b, turn=0.26 * sd)

    # ------------------------------------------------------------------------------------------------ candles
    def candle(self, name, p, h, r, b, lit):
        """A stub of black wax: melted skirt, runs of different length, a hollow top, a wick; a small flame on some."""
        rg, up = self.rg, V(0, 1, 0)
        t = np.linspace(0, 2 * math.pi, 7)[:-1] + rg.uniform(0, 1)
        ring = lambda k, y, jag=0.0: [p + V(math.cos(a) * k, y + jag * rg.uniform(-1, 1), math.sin(a) * k) for a in t]  # noqa: E731
        self.st.grid(name, np.array([ring(r * 1.75, -0.07, 0.05), ring(r * 1.12, 0.05), ring(r, h, 0.025), ring(r * 0.62, h - 0.02)]), "wax", "wax", b, "Swiece", closed=True, uv="norm", inside=p + up * h / 2, share="wax",
                     caps=(None, p + up * (h - 0.05)), dens=1.0).soft = True
        for _ in range(2):
            a = rg.uniform(0, 6.28)
            c = p + V(math.cos(a), 0, math.sin(a)) * r * 1.45 + up * -0.05
            d = np.array([[c + V(math.cos(g), 0, math.sin(g)) * 0.026 + up * 0.05 for g in (0, 2.1, 4.2)]])
            self.st.grid(f"{name}d{_}", d.repeat(1, 0) if False else np.concatenate([d, d - up * 0.10]), "wax", "wax", b, "Swiece", closed=True, uv="norm", inside=c, share="wax",
                         caps=(None, c - up * rg.uniform(0.12, 0.20)), dens=1.0).soft = True
        if lit:
            k = [[p + up * (h - 0.02 + y) + V(math.cos(g), 0, math.sin(g)) * w for g in (0.4, 1.97, 3.54, 5.11)] for y, w in ((0.05, 0.052), (0.13, 0.045))]
            self.st.grid(name + "f", np.array(k), "glow", "flame", b, "Swiece", closed=True, uv="norm", inside=p + up * (h + 0.08), share="flame", caps=(p + up * (h - 0.02), p + up * (h + 0.27)), dens=1.5).soft = True
        else:
            self.st.tube(name + "w", [p + up * (h - 0.05), p + up * (h + 0.06) + V(0.012, 0, 0)], 0.012, "wax", "wick", b, "Swiece", sides=3, share="wick")

    def weepers(self):
        """Mourning bands: narrow torn strips tied to the antlers, cloth on both sides."""
        b = self.b_antler
        for sd in (-1, 1):
            sk = self.skeleton(sd)
            beam = spline(sk[0][0], 40)
            for i, (u, ln, w, sty) in enumerate(((0.50, 0.85, 0.075, "r_ash"), (0.90, 0.80, 0.065, "r_bone"))):
                k = int(u * 39)
                p, d = beam[k] + V(0, 0.02, 0), unit(beam[k + 1] - beam[k - 1])
                a = unit(V(1, 0, -0.35 * sd))
                n = V(0, 0, 1.0)
                rows = []
                for t, g in ((1, 0.15), (0.80, 1.0), (0.45, 0.9), (0.12, 0.7), (0, 0.8)):
                    c = p + V(sd * 0.05 * math.sin(4 * t + i), -ln * t, 0.10 + 0.06 * math.sin(5 * t + sd + i) - 0.12 * (t == 0))
                    rows.append([c + a * w * g * e + n * 0.02 * (e == 0) - V(0, 0.05 * e * (t == 0.80), 0) for e in (-1, 0, 1)])
                rows = np.array(rows)
                for f, s in ((0.012, 1), (-0.012, -1)):
                    self.st.grid(f"weeper{sd}{i}{s}", rows + n * f, "shroud", "shred" if i == 0 else "shredb", b, "Latarnie", uv="norm", inside=p - n * 4 * s, share="shred" if i == 0 else "shredb", dens=1.2).soft = True
                r = 0.13
                x = unit(np.cross(d, V(0, 1, 0)))
                y = np.cross(x, d)
                ring = [beam[k] + d * e + (x * math.cos(q) + y * math.sin(q)) * r for e in (-0.05, 0.05) for q in np.linspace(0, 2 * math.pi, 9)[:-1]]
                self.st.grid(f"knot{sd}{i}", np.array(ring).reshape(2, 8, 3), "shroud", "shred", b, "Latarnie", closed=True, uv="norm", inside=beam[k], share="shred", dens=1.2)
                del sty

    def candles(self):
        b = self.b_antler
        for sd in (-1, 1):
            sk = self.skeleton(sd)
            beam, rad = spline(sk[0][0], 40), sk[0][1]
            rad = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(rad)), rad)
            for i, (u, h, r, lit) in enumerate(((0.13, 0.14, 0.085, 0), (0.24, 0.22, 0.080, 1), (0.35, 0.34, 0.090, 0), (0.45, 0.16, 0.095, 1), (0.54, 0.26, 0.085, 1))):
                k = int(u * 39)
                self.candle(f"candle{sd}{i}", beam[k] + V(0, self.top_of(beam[k]) - beam[k][1] - 0.01, 0), h, r, b, lit)

    def top_of(self, p):
        """The height of the antler's upper side over the point p."""
        q = self.st.m.pos[self.antlers]
        near = q[(np.hypot(q[:, 0] - p[0], q[:, 2] - p[2]) < 0.09) & (np.abs(q[:, 1] - p[1]) < 0.22)]
        return float(near[:, 1].max()) if len(near) else p[1] + 0.05

    # ------------------------------------------------------------------------------------------------ front
    def yoke_front(self):
        """Carved ribs down the breast strap on both sides, a plate in the middle, two short torn tiers under it, the keys of a crypt."""
        low = lambda f: np.interp(abs(f), *self.COLLAR_BACK)  # noqa: E731
        high = lambda f: np.interp(abs(f), *self.COLLAR_FRONT)  # noqa: E731
        for sd in (-1, 1):
            for i, f0 in enumerate((62, 86, 109, 131, 152)):
                rows = []
                a, z = high(f0) - 0.035, low(f0) + 0.02
                r = np.linalg.norm(self.yk(0.0, f0 * sd)[0] - self.YOKE[0])
                for t in np.linspace(0, 1, 6):
                    k = 0.055 * (1.2 if t == 0 else 1 - 0.35 * t if t < 0.99 else 0.10)
                    f = f0 + 9 * math.sin(t * 2.0) - 3
                    rows.append([self.yk(a + (z - a) * t, (f + e * math.degrees(k / r)) * sd, 0.062 + 0.030 * math.sin(math.pi * t) + (0.036 if e == 0 and t < 0.99 else 0) - 0.010 * abs(e))[0] for e in (-1, 0, 1)])
                rows = np.array(rows)
                self.rib(f"frib{sd}{i}", rows[::-1], self.b_yoke, "collar", rows.reshape(-1, 3).mean(0) - self.YOKE[0])
        #  the plate in the middle: a pointed shield of silver with a stone of green glass
        f = np.array([-15, -10, 0, 10, 15.0])
        s = np.array([-0.10, 0.02, 0.16, 0.30, 0.38])
        w = np.array([0.10, 0.62, 1.0, 1.0, 0.92])
        P0, N = self.yk(s[:, None], 180 + f[None] * w[:, None], 0.112 + 0.02 * np.cos(np.radians(f * 6))[None])
        self.note(self.st.plate("shield", P0, "moon", "shield", self.b_yoke, "Piers", N, thick=0.09, sides="tblr", dens=1.6), "collar")
        #  the tiers under the strap, on the breast only
        for i, (style, s0, ln, off) in enumerate((("f_ash", 0.04, 0.46, 0.160), ("f_char", 0.06, 0.27, 0.200))):
            n = 11
            f = np.linspace(136, 224, n)
            rag = self.ragged(n, 71 + i, 0.05, 0.07)
            rows = []
            for j, t in enumerate((1, 0.80, 0.45, 0)):
                row = []
                for k in range(n):
                    side = smooth(136, 150, f[k]) * smooth(224, 210, f[k])
                    s = low(min(f[k], 360 - f[k])) + s0 - (ln * (0.62 + 0.38 * side) + rag[k]) * t
                    row.append(self.yk(s, f[k], off * min(1, 0.15 + 2.4 * t) + 0.020 * (1 if k % 2 else -1) * t)[0])
                rows.append(row)
            rows = np.array(rows)
            p = self.note(self.st.grid(style, rows, "shroud", style, self.b_yoke, "Welon", uv="norm", inside=rows.reshape(-1, 3).mean(0) + V(0, 1, 4), share=style, dens=1.2), "collar")
            p.soft = True
        #  keys on a ring, on the left shoulder
        p, n = self.yk(low(118) + 0.05, 118, 0.10)
        b = self.whole(self.b_yoke, p)
        self.link3("keyring", p - V(0, 0.06, 0), V(0, 1, 0), n, b, "Piers", a=0.085, b=0.085, wire=0.018)
        self.note(self.st.pieces[-1], "collar", p)
        side = unit(np.cross(n, V(0, 1, 0)))
        for i, (ang, ln) in enumerate(((-0.30, 0.34), (0.16, 0.42))):
            d = unit(V(0, -1, 0) + side * ang)
            x = unit(np.cross(d, n))
            o = p - V(0, 0.13, 0) + n * 0.02 * i
            t = self.st.tube(f"key{i}", [o + d * 0.06, o + d * ln], 0.020, "moon", "post", b, "Piers", sides=3, share="keyshaft", dens=1.2)
            t.soft = True
            self.note(t, "collar", p)
            self.link3(f"keybow{i}", o + d * 0.02, d, n, b, "Piers", a=0.065, b=0.055, wire=0.018)
            self.note(self.st.pieces[-1], "collar", p)
            c = o + d * (ln - 0.05)
            w = [c - d * 0.04, c + d * 0.04]
            q = self.st.grid(f"keybit{i}", np.array([[a + n * 0.014, a + x * 0.09 + n * 0.014, a + x * 0.09 - n * 0.014, a - n * 0.014] for a in w]), "moon", "post", b, "Piers", closed=True, uv="norm", inside=c + x * 0.045, share="post",
                             caps=(w[0] + x * 0.045, w[1] + x * 0.045), dens=1.2)
            self.note(q, "collar", p)

    def brow(self):
        """The mourning veil: a silver band under the antlers, black cloth from it over the forehead, open at the eyes, long at the cheeks."""
        s = np.linspace(-66, 66, 9)
        path = [self.fc(0.90 - 0.10 * abs(f / 62) ** 2, f, 0.050)[0] for f in s]
        self.st.tube("band", path, 0.034, "moon", "silver", self.b_head, "Czolo", sides=4, share="band", dens=1.4)
        n = 9
        f = np.linspace(-66, 66, n)
        hem = np.array([0.02, 0.44, 0.55, 0.20, 0.08, 0.16, 0.57, 0.42, -0.02])
        rows = []
        for t in (1, 0.78, 0.4, 0):
            rows.append([self.fc(0.90 - 0.10 * abs(a / 62) ** 2 + (hem[k] - 0.90 + 0.10 * abs(a / 62) ** 2) * t, a, 0.040 + 0.016 * (1 if k % 2 else -1) * t + 0.02 * t)[0] for k, a in enumerate(f)])
        rows = np.array(rows)
        p = self.st.grid("browveil", rows, "shroud", "v_char", self.b_head, "Czolo", uv="norm", inside=rows.reshape(-1, 3).mean(0) - V(0, 2, -1.5), share="v_char", dens=1.5)
        p.soft = True
        p, nn = self.fc(0.86, 0, 0.075)
        up = unit(V(0, 0.75, 0.65))
        x = V(1, 0, 0)
        for i, (a, ln) in enumerate(((-0.62, 0.17), (-0.30, 0.25), (0, 0.33), (0.30, 0.25), (0.62, 0.17))):  # a small crown of five carved points
            c = self.fc(0.90 - 0.02 * abs(a) * 2, a * 62, 0.055)[0]
            d = unit(up + x * a * 0.8)
            g = np.array([[c + x * 0.045 * math.cos(t) + nn * 0.030 * math.sin(t) for t in (0, 1.57, 3.14, 4.71)]])
            self.st.grid(f"point{i}", np.concatenate([g, g * 0.65 + (c + d * ln * 0.5) * 0.35 + d * ln * 0.30]), "moon", "post", self.b_head, "Czolo", closed=True, uv="norm", inside=c, share="point", caps=(None, c + d * ln), dens=1.4)

    # ------------------------------------------------------------------------------------------------ fit
    def fitted(self, baked, frames):
        """The two halves of the first tier stay one cloth along the spine, then everything that lies on something follows it."""
        names = [p.name for p in self.st.pieces]
        a, b = (np.nonzero(baked.piece == names.index(f"t_char{sd}"))[0][-NC:] for sd in (-1, 1))
        baked.rest[a] = baked.rest[b] = (baked.rest[a] + baked.rest[b]) / 2
        w = baked.W[a] + baked.W[b]
        np.put_along_axis(w, np.argsort(-w, 1)[:, 4:], 0, 1)
        baked.W[a] = baked.W[b] = w / w.sum(1, keepdims=True)
        self.hosted(baked, frames)
        self.seat_strap(baked, names)

    def seat_strap(self, baked, names, gap=0.006):
        """The strap down the spine (and the ribs) right on the finished cloth: row by row up or down till its underside just clears it (a fold came through it before)."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        me = baked.ob.data
        me.calc_loop_triangles()
        tri = [tuple(t.vertices) for t in me.loop_triangles if names[baked.piece[t.vertices[0]]] in ("t_char1", "t_char-1")]
        bv = BVHTree.FromPolygons([Vector(q) for q in baked.rest.tolist()], tri)
        own = np.nonzero(baked.piece == names.index("spine"))[0]
        q = baked.rest[own]
        z = np.linspace(0.90, 1.56, 7)
        row = np.abs(self.start[own][:, 2][:, None] - z[None]).argmin(1)
        up = np.zeros(len(z))
        for i in range(len(z)):
            r = q[row == i]
            top = r[r[:, 1] > r[:, 1].max() - 0.045]
            need = []
            for x in np.linspace(q[:, 0].min(), q[:, 0].max(), 9):
                for d in (-0.03, 0, 0.03):
                    hit = bv.ray_cast(Vector((x, 9.0, float(r[:, 2].mean()) + d)), Vector((0, -1, 0)))[0]
                    if hit is not None:
                        o = np.argsort(top[:, 0])
                        need.append(hit[1] + gap - np.interp(x, top[o, 0], top[o, 1]))
            up[i] = max(need) if need else 0
        print("strap seated", np.round(up, 3))
        baked.rest[own] = q + np.stack([0 * up[row], up[row], 0 * up[row]], 1)
        #  and no fold of it over the flanks of a rib
        w = np.array([(a, b, 1 - a - b) for a in np.linspace(0, 1, 6) for b in np.linspace(0, 1, 6) if a + b < 1.001])
        for nm in [n for n in names if n[:4] in ("rib1", "rib-")]:
            k = names.index(nm)
            faces = np.array([t.vertices[:] for t in me.loop_triangles if baked.piece[t.vertices[0]] == k])
            for _ in range(5):
                T = baked.rest[faces]
                n = unit(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]).sum(0))
                up = {}
                for f, t in zip(faces, T):
                    for p in w @ t:
                        hit = bv.ray_cast(Vector((p + n * 0.4).tolist()), Vector((-n).tolist()), 0.6)
                        if hit[0] is not None and hit[3] - 0.4 < 0.004:
                            for v in f:
                                up[int(v)] = max(up.get(int(v), 0), 0.006 - (hit[3] - 0.4))
                for v in {v for v in up}:  # (points at one place stay together)
                    same = np.nonzero((baked.piece == k) & (np.abs(baked.rest - baked.rest[v]).max(1) < 1e-5))[0]
                    d = max(up.get(int(x), 0) for x in same)
                    for x in same:
                        up[int(x)] = d
                for v, d in up.items():
                    baked.rest[v] = baked.rest[v] + n * d
                if not up:
                    break
        L.set_points(baked.ob, baked.rest)

    # ------------------------------------------------------------------------------------------------ all of it
    def signature(self):
        self.shroud()
        self.ribs()
        self.rear()
        self.shreds()
        self.lanterns()
        self.candles()
        self.weepers()
        self.yoke_front()
        self.brow()
        self.bridle()
        self.reins()

    def build(self):
        st = super().build()
        for p in st.pieces:
            if p.style in ("stirrup", "tread", "nail", "buckle", "bowrim", "pommel"):
                p.slot = "moon"
            elif p.style == "cantle" or p.slot == "hide":
                p.slot = "night"
        return st

    RIB0 = 0.045
    GLOWS = ("pane", "roof", "flame", "cantle", "shield", "t_ash", "r_ash")

    def finish(self, paths):
        """The glass and the flames: no mirror, an emissive map (`_emisja.png`): the panes full, the candles a little less, the bow faint."""
        from PIL import Image
        em, wool = (np.zeros((L.ATLAS, L.ATLAS), np.float32) for _ in range(2))  # (wool: a glowing thread stays as dull as its cloth)
        sty, done = styles(), set()
        for k, p in enumerate(self.st.pieces):
            if p.kind != "grid" or p.rect in done or p.style not in self.GLOWS:
                continue
            done.add(p.rect)
            x, y, w, h = [int(q) for q in p.rect]
            cv = P.Canvas(w, h, p.W, p.H, row_v=p.row_v if p.uvmode == "trap" else None, row_len=p.row_len if p.uvmode == "trap" else None, closed=p.closed, seed=k * 7 + 1)
            P.paint_piece(cv, sty[p.style], p.fold, p.row_v)
            if "em" in cv.__dict__:
                a = np.pad(cv.__dict__["em"].astype(np.float32), 3, mode="edge")
                y0, x0 = max(0, y - 3), max(0, x - 3)
                a = a[y0 - y + 3:, x0 - x + 3:]
                s = em[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
                s[:] = a[:s.shape[0], :s.shape[1]]
                wool[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = p.slot == "shroud"
        mr = np.asarray(Image.open(paths[2]).convert("RGB"), np.float32) / 255
        k = (np.clip(em * 3.0, 0, 1) * (1 - wool))[..., None]
        mr = mr * (1 - k) + np.array([0, 0.45, 0.0]) * k
        Image.fromarray((np.clip(mr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(paths[2])
        Image.fromarray((em * 255 + 0.5).astype(np.uint8), "L").save(paths[0].replace("_atlas", "_emisja"))


for _s, _p in (("shroud", (0.90, 0.0, 0.0, 0.0)), ("wax", (0.62, 0.0, 0.0, 0.0)), ("glow", (0.45, 0.0, 0.0, 0.0))):
    if _s not in K.SLOTS:
        K.SLOTS.append(_s)
    K.SLOT_PROPS[_s] = _p

NOT_WORN = ("Latarnie", "Swiece", "Strzemiona", "Czolo", "Wodze", "Strzepy", "Zebra", "Piers")
CLOSE = [("calun: trzy warstwy", 150, 22, (0.2, 2.8, 1.5), 3.8), ("latarnia grobowa", 172, 12, (2.0, 4.9, -1.8), 2.2), ("swiece na porozu", 168, 22, (0.14, 5.6, -1.8), 3.4), ("tybinka: okno i lilie", 90, 6, (1.0, 3.1, 0.0), 2.2),
         ("napis i postrzepione brzegi", 105, 8, (1.1, 2.3, 1.7), 2.0), ("jarzmo ze srebrnych zeber, klucze", 40, 8, (0.5, 3.0, -2.0), 2.6), ("welon zalobny", 24, 14, (0.14, 4.9, -2.8), 2.0),
         ("tylny lek i zebra", 175, 36, (0.14, 3.8, 1.2), 2.4)]


if __name__ == "__main__":
    J.run(ShroudStag, styles, "gear_mountskin_shade", "Calun Morvane", "art/mounts/gear/gear_mountskin_shade.glb", "v3", close=CLOSE, not_worn=NOT_WORN,
          hangs=("Latarnie", "Swiece", "Wodze"), beside="przy trzech warstwach calunu")
