# Vaelthorn: every bottle icon (herbal_*, oil_*, strange_*) and hrimvald_seal, one function per icon.
#   /tmp/bpyenv/bin/python butelki.py [name ...] [--out /tmp/ikony/mikstury]
# Raw renders -> <out>/raw, finished 512 px RGBA -> <out>/tylko_2d/mikstury|zwoje (layout of tools/icons/import_graphics.py)
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
from lib import *  # noqa: E402,F403
from lib import R  # noqa: E402

ICONS = {}
VIEW = {}
F = -math.pi / 2


def icon(name, **view):
    def deco(fn):
        ICONS[name] = fn
        VIEW[name] = view
        return fn
    return deco


ROUND = [(0.0, 0.0), (0.55, 0.0, 1), (0.62, 0.05), (0.93, 0.42), (1.0, 0.85), (0.84, 1.34), (0.42, 1.68), (0.30, 1.84),
         (0.29, 2.10), (0.40, 2.16), (0.40, 2.24), (0.30, 2.28)]


# ------------------------------------------------------------------------------------------------ herbal draughts

HERBAL = {
    "hp": ("#4A0308", "#C0101C", "#FF6A4A", "#8E0F18", "#C8202A", "#4E8A34"),
    "mana": ("#04124E", "#1446D8", "#6FC4FF", "#1238B0", "#5C8CFF", "#3F8A6A"),
    "energy": ("#7A3C02", "#F0A810", "#FFF08A", "#C07808", "#FFD23A", "#6E9A2C"),
}


def herbal(kind, g):
    d, m, b, wx, fl, lf = HERBAL[kind]
    gl = glass("#C8D8CC")
    lq = liquid(d, m, b, fill=0.72, power=1.1, seed={"hp": 1, "mana": 2, "energy": 3}[kind])
    ml = m_leaf(lf)
    mf = pbr(fl, mixc(fl, "#200010", 0.4), rough=0.5, emit=fl, estr=0.10, rim=0.4)
    if g == 3:      # tall rounded square apothecary bottle, cork, twine, a twig
        prof = [(0, 0), (0.60, 0, 1), (0.70, 0.07), (0.74, 0.3), (0.74, 1.15), (0.66, 1.42), (0.33, 1.62), (0.27, 1.78), (0.27, 2.04),
                (0.37, 2.09), (0.37, 2.18), (0.28, 2.22)]
        s = sup(3.4, twist=math.pi / 4 + 0.5)
        _, _, p = bottle(prof, gl, lq, 1.34, s)
        cork(2.2, 0.26, 0.42)
        twine(1.72, 0.29, 4, 0.045)
        sprig((-0.05, -0.36, 1.78), (-0.75, -0.35, -0.35), 1.05, ml, 9, 0.26, mf, 0.13)
        sprig((0.05, -0.36, 1.78), (0.8, -0.35, -0.15), 0.72, ml, 7, 0.24, None)
    elif g == 4:    # broad shouldered flask, leather collar, wax, flowers both sides
        prof = [(0, 0), (0.62, 0, 1), (0.70, 0.08), (0.66, 0.18), (0.92, 0.62), (0.98, 0.98), (0.80, 1.36), (0.36, 1.62), (0.29, 1.80),
                (0.29, 2.12), (0.39, 2.17), (0.39, 2.25), (0.3, 2.28)]
        _, _, p = bottle(prof, gl, lq, 1.32, lobes(8, 0.07))
        band(0.70, 0.66, 0.0, 0.17, 0.03, m_bronze())
        band(0.34, 0.31, 1.66, 2.02, 0.05, m_leather("#6E4022"))
        cork(2.2, 0.27, 0.40)
        wax(2.30, 0.33, 0.17, wx, 6, 0.42)
        twine(1.80, 0.37, 3, 0.04, tail=False)
        for s in (-1, 1):
            sprig((s * 0.12, -0.42, 1.82), (s * 0.85, -0.3, -0.18), 1.0, ml, 9, 0.28, mf, 0.15)
        bloom((0, -0.52, 1.78), (0, -1, 0.35), 0.27, mf)
    else:           # crowned flask in a gilded vine cage, a wreath of herbs, gem stopper
        prof = [(0, 0), (0.58, 0, 1), (0.66, 0.1), (0.52, 0.24), (0.88, 0.62), (1.04, 1.06), (0.86, 1.46), (0.38, 1.70), (0.30, 1.88),
                (0.30, 2.14), (0.42, 2.19), (0.42, 2.27), (0.3, 2.3)]
        _, _, p = bottle(prof, gl, lq, 1.46)
        go = m_gold()
        band(0.68, 0.70, 0.0, 0.15, 0.05, go)
        ring(0.53, 0.06, 0.25, go)
        for i in range(6):
            a = F + math.pi * 2 * (i + 0.5) / 6
            n = 14
            pts = []
            for j in range(n + 1):
                z = 0.27 + 1.42 * j / n
                r = rad(p, z) + 0.03
                aa = a + 0.22 * math.sin(j / n * math.pi * 2)
                pts.append((r * math.cos(aa), r * math.sin(aa), z))
            tube(pts, 0.04, go)
        band(1.05, 1.05, 1.0, 1.11, 0.02, go)
        gem = pbr(m, d, rough=0.1, emit=m, estr=0.6, rim=0.6)
        ball((0, -1.09, 1.06), 0.17, go, (1, .5, 1))
        ball((0, -1.16, 1.06), 0.115, gem, (1, .5, 1))
        band(0.38, 0.33, 1.70, 2.0, 0.05, go)
        lathe(catmull([(0.30, 2.27), (0.36, 2.33, 1), (0.34, 2.42), (0.16, 2.46)], 4), go)
        crystal((0, 0, 2.42), (0, 0, 1), 0.44, 0.23, gem, 6, 0.55)
        for s in (-1, 1):
            sprig((s * 0.15, -0.42, 1.86), (s * 0.9, -0.3, 0.12), 1.05, ml, 10, 0.30, mf, 0.16, droop=0.75)
        for q, r in ((-0.27, 0.24), (0.27, 0.24), (0, 0.30)):
            bloom((q, -0.52 - (q == 0) * .08, 1.82 - (q == 0) * .06), (q, -1, 0.3), r, mf)


for _k in HERBAL:
    for _g in (3, 4, 5):
        icon(f"herbal_{_k}_{_g}")(lambda k=_k, g=_g: herbal(k, g))


# ------------------------------------------------------------------------------------------------ weapon oils

def arc(p0, p1, p2, n=10):
    return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(p0, p1, p2)) for t in np.linspace(0, 1, n)]


def horn(s):
    return arc((s * .36, .52), (s * .85, .5), (s * .92, 1.05)) + arc((s * .92, 1.05), (s * .62, .85), (s * .2, .82))


CREST = {
    "animal": [ell(0, -.32, .52, .42) , ell(-.66, .18, .19, .27, .35), ell(-.25, .56, .2, .3, .1), ell(.25, .56, .2, .3, -.1),
               ell(.66, .18, .19, .27, -.35)],
    "beast": [[(-.42, .7), (.42, .7), (.55, .3), (.46, -.45), (.2, -.9), (-.2, -.9), (-.46, -.45), (-.55, .3)],
              [(-.42, .3), (-.1, .12), (-.14, -.02), (-.4, .06)], [(.42, .3), (.4, .06), (.14, -.02), (.1, .12)],
              [(-.28, -.35), (.28, -.35), (.24, -.62), (.14, -.44), (.07, -.62), (0, -.44), (-.07, -.62), (-.14, -.44), (-.24, -.62)],
              horn(-1), horn(1)],
    "dragon": [[(1.02, .06), (.92, .28), (.58, .32), (.40, .56), (.10, .66), (-.25, .86), (-.80, 1.05), (-.42, .66), (-.22, .42), (-.60, .50),
                (-1.02, .46), (-.62, .22), (-.42, .02), (-.95, -.05), (-.55, -.25), (-.98, -.48), (-.52, -.52), (-.72, -.98), (.22, -.98), (.06, -.55),
                (.22, -.36), (.62, -.50), (.92, -.42), (.80, -.27), (.40, -.18), (.34, -.04), (.52, -.03), (.57, -.17), (.65, -.03), (.80, -.02),
                (.86, -.14)], [(.12, .22), (.42, .30), (.32, .13)]],
    "elemental": [[(0, 1.05), (.3, .55), (.3, -.75), (-.3, -.75), (-.3, .55)], [(.42, -.75), (.42, .1), (.68, .45), (.9, .05), (.8, -.75)],
                  [(-.42, -.75), (-.8, -.75), (-.9, .05), (-.68, .45), (-.42, .1)]],
    "humanoid": [ell(0, .1, .68, .8, 0, 18, 0, math.pi)[::1] + [(-.7, -.8), (-.3, -.92), (-.24, -.1), (-.09, -.1), (-.09, -.5), (.09, -.5), (.09, -.1),
                 (.24, -.1), (.3, -.92), (.7, -.8)], horn(-1), horn(1)],
    "undead": [ell(0, .25, .74, .72, 0, 26, -.75, math.pi + .75) + [(-.42, -.42), (-.42, -.88), (.42, -.88), (.42, -.42)],
               ell(-.3, .15, .2, .23), ell(.3, .15, .2, .23), [(0, -.08), (.12, -.32), (-.12, -.32)],
               [(-.17, -.55), (-.1, -.55), (-.1, -.9), (-.17, -.9)], [(.17, -.55), (.1, -.55), (.1, -.9), (.17, -.9)]],
}
OIL = {   # liquid dark, mid, bright, leather, disc metal, crest colour
    "animal": ("#3A1E06", "#B87A2C", "#FFD890", "#7A4A24", "#3A2616", "#F0D2A0"),
    "beast": ("#14240A", "#5C8E24", "#CFF27A", "#4C3A20", "#20260F", "#BFD98A"),
    "dragon": ("#1C0630", "#7A2AA8", "#F08CFF", "#3A2030", "#260E20", "#FF6A4A"),
    "elemental": ("#5A1E02", "#E8801C", "#FFE08A", "#5A3A22", "#1C2A38", "#7FE0FF"),
    "humanoid": ("#3A0A06", "#B8402C", "#FFB08A", "#5C2A1E", "#2A1C1A", "#DCE2EA"),
    "undead": ("#2A3440", "#A8B8CC", "#FFFFFF", "#3E4048", "#1E2630", "#F2ECD8"),
}


def oil(fam):
    d, m, b, lth, disc, cr = OIL[fam]
    ky = 0.52
    prof = [(0, 0), (0.55, 0.0, 1), (0.70, 0.05), (0.98, 0.45), (1.05, 0.92), (0.90, 1.38), (0.45, 1.66), (0.27, 1.80), (0.25, 2.0), (0.33, 2.05),
            (0.33, 2.12), (0.24, 2.15)]
    _, _, p = bottle(prof, glass("#D8D2B8"), liquid(d, m, b, fill=0.8, power=1.1, seed=4), 1.45, flat(ky))
    ir = m_silver() if fam == "undead" else m_bronze() if fam in ("animal", "humanoid") else m_iron()
    # metal hoop around the flat side, like a powder flask
    pts = [(rad(p, z) + .03, 0, z) for z in np.linspace(0.08, 1.72, 12)]
    w = [0.03 + 0.05 * math.sin(math.pi * i / 11) ** .5 if 0 < i < 11 else .02 for i in range(12)]
    tube(pts, w, ir)
    tube([(-x, y, z) for x, y, z in pts], w, ir)
    lathe([(0.0, -.03), (0.60, -.03), (0.66, 0.02), (0.66, 0.12), (0.60, 0.15)], ir, sec=flat(.7))
    # spout: a dropper with a hinged cap
    band(0.33, 0.29, 1.70, 1.98, 0.05, ir)
    lathe(catmull([(0.30, 2.08), (0.34, 2.12, 1), (0.34, 2.26, 1), (0.20, 2.34), (0.10, 2.5), (0.13, 2.58), (0.09, 2.66), (0, 2.68)], 4), ir)
    twine(1.84, 0.35, 2, 0.045, m_leather(lth), tail=False)
    # the charm hangs on a cord over the belly
    cd = m_leather(lth)
    for s in (-1, 1):
        tube([(s * .33, -.22, 1.84), (s * .36, -.50, 1.62), (s * .16, -.68, 1.42)], 0.04, cd)
    y = -0.66
    dk = pbr(disc, mixc(disc, "#000000", .5), metal=.4, rough=.5, bump=.4)
    aim(lathe([(0, 0), (0.60, 0), (0.60, 0.1), (0, 0.1)], dk, 56, smooth=False), (0, y + .06, 0.80), (0, -1, 0.05))
    aim(ring(0.61, 0.075, 0, ir), (0, y - .03, 0.80), (0, -1, 0.05))
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        ball((0.61 * math.cos(a), y - .1, .8 + .61 * math.sin(a)), .045, ir, sub=2)
    ball((0, y, 1.45), 0.09, ir, sub=2)
    me = pbr(cr, mixc(cr, "#3A2A1A", .55), metal=.15, rough=.35, bump=.25, scale=3, emit=cr, estr=.06, rim=.4)
    emblem(CREST[fam], me, 0.05, 0.035, (0, y - .12, 0.80 + (-.04 if fam in ("beast", "humanoid") else .02)), 0.45 if fam not in ("beast", "humanoid") else .43)


for _k in OIL:
    icon("oil_" + _k)(lambda k=_k: oil(k))


# ------------------------------------------------------------------------------------------------ strange potions

@icon("strange_fireflies")
def fireflies():
    prof = [(0, 0), (0.72, 0, 1), (0.84, 0.08), (0.88, 0.4), (0.88, 1.35), (0.80, 1.62), (0.62, 1.76), (0.60, 1.90), (0.68, 1.94), (0.68, 2.02), (0.6, 2.05)]
    _, _, p = bottle(prof, glass("#B8D0A0", body=.10), liquid("#040C06", "#123014", "#3E7A24", fill=.12, power=.8, swirl=.4), 1.70)
    ir = m_bronze()
    band(.86, .9, 0, .16, .04, ir)
    band(.66, .66, 1.74, 1.92, .05, ir)
    lathe(catmull([(.66, 2.0), (.78, 2.02, 1), (.78, 2.12, 1), (.5, 2.3), (.14, 2.42), (.12, 2.52), (0, 2.54)], 5), ir)
    tube([(-.78, 0, 1.86), (-.95, 0, 2.3), (-.55, 0, 2.86), (0, 0, 3.0), (.55, 0, 2.86), (.95, 0, 2.3), (.78, 0, 1.86)], .045, ir)
    grass = m_leaf("#4F8A2A")
    for i in range(9):
        a = R.uniform(0, 6.28)
        r = R.uniform(.1, .6)
        aim(leaf(grass, R.uniform(.7, 1.2), .13, .25), (r * math.cos(a), r * math.sin(a), .1), (R.uniform(-.3, .3), R.uniform(-.3, .3), 1), R.uniform(0, 6))
    for x, z, s in ((-.42, .62, 1.1), (.35, .45, .9), (.05, 1.05, 1.4), (-.35, 1.36, 1.0), (.46, 1.30, 1.15), (.5, .9, .7), (-.6, 1.0, .7)):
        y = -.35
        ball((x, y, z), .085 * s, glow("#FFE23A", 1.5, "#FFFFE8"), sub=2)
        ball((x, y, z), .25 * s, soft("#C8E82A", alpha=.42, power=3.2, lit=False, noise=0))


@icon("strange_owleyes")
def owleyes():
    prof = [(0, 0), (0.50, 0, 1), (0.60, 0.05), (0.90, 0.5), (0.98, 1.0), (0.90, 1.55), (0.62, 1.86), (0.34, 1.98), (0.30, 2.12), (0.38, 2.17), (0.38, 2.24), (0.3, 2.27)]
    _, _, p = bottle(prof, glass("#C8B890", body=.12), liquid("#1A0C04", "#5A300A", "#C87A1C", fill=.8, power=.9), 1.8, flat(.8))
    br = m_bronze()
    fea = pbr("#9A6A38", "#3A2210", rough=.6, bump=.4, stretch=(1, 1, .4), rim=.4)
    # feather mask: ear tufts, brows, beak
    for s in (-1, 1):
        for i in range(7):
            show(leaf(fea, .82 - i * .05, .25, .06, .2, "feather"), (s * (.18 + .07 * i), -.66 + .03 * i, 1.46 + .02 * i), (s * (.42 + i * .13), -.1, 1.15 - i * .15), s * -.3)
        e = lambda r, d, m, dy: aim(lathe([(0, d), (r * .6, d * .85), (r, 0)], m, 48), (s * .44, -.72 - dy, 1.14), (s * .12, -1, .08))
        aim(ring(.42, .085, 0, br), (s * .44, -.76, 1.14), (s * .12, -1, .08))
        e(.41, .12, glow("#FF9A14", 1.25, "#FFE678"), .02)
        e(.19, .05, pbr("#0A0604", "#000000", rough=.1, bump=0, rim=0), .13)
        ball((s * .44 - .10, -.95, 1.27), .055, glow("#FFFFFF", 1.4), sub=2)
    aim(lathe([(0, 0), (.14, .02), (.10, .2), (0, .44)], m_gold(), 5, smooth=False), (0, -.82, 1.06), (0, -.35, -1))
    band(.52, .58, 0, .1, .04, br)
    band(.36, .33, 1.95, 2.1, .04, br)
    cork(2.2, .27, .4)


@icon("strange_storm")
def storm():
    prof = [(0, 0), (0.88, 0, 1), (0.98, 0.08), (0.96, 0.25), (0.66, 0.95), (0.34, 1.58), (0.27, 1.8), (0.27, 2.05), (0.36, 2.10), (0.36, 2.18), (0.27, 2.2)]
    _, _, p = bottle(prof, glass("#B8D0E8", body=.08), liquid("#050A1E", "#16306A", "#4A7AC8", fill=.04, power=.75, swirl=.5), 1.62)
    cl = soft("#8AA4D0", "#1A2444", alpha=1.0, power=.7, noise=.3)
    for x, z, r in ((-.2, 1.12, .27), (.15, 1.08, .28), (-.02, 1.32, .25), (.32, .98, .2), (-.38, .96, .2)):
        ball((x, 0.05, z), r, cl, bumpy=.25)
    bolt = [(.05, 1.0), (-.32, .5), (-.06, .54), (-.26, .06), (.34, .66), (.06, .62), (.26, 1.0)]
    emblem([bolt], glow("#5AA8FF", 1.5, "#C8EAFF"), .03, .02, (0, -.38, 0.03))
    co = pbr("#D88A4A", "#5A2A10", metal=.8, rough=.3, bump=.3)
    ir = m_iron()
    band(.94, .98, 0, .13, .05, ir)
    for i in range(5):
        at(ring(.32 + .012 * i, .042, 0, co, seg=48), (0, 0, 1.98 - i * .09), (.06, .05, 0))
    lathe([(.30, 2.16), (.36, 2.2), (.36, 2.32), (.1, 2.38), (.055, 2.45), (.045, 2.85)], ir)
    ball((0, 0, 2.9), .13, co, sub=3)
    sp = glow("#4A9CFF", 1.4, "#A8DCFF")
    for s in ((1, .5), (-1, .35), (1, -.35), (-1, -.5)):
        x, y = s
        q = [(.1 * x, 0, 2.9 + .08 * y), (.26 * x, 0, 2.94 + .4 * y), (.34 * x, 0, 2.82 + .4 * y), (.62 * x, 0, 2.9 + .9 * y)]
        tube(q, [.035, .03, .025, .004], sp, smooth=False)


def body_xy(p, z, a, off=0.0, ky=1.0):
    r = rad(p, z) + off
    return (r * math.cos(a), r * math.sin(a) * ky, z)


def tag(loc, m, r=.17, cord=None, z1=None):
    """Small round charm hanging from the neck."""
    aim(lathe([(0, 0), (r, 0), (r, .04), (r * .8, .055), (r * .75, .035), (0, .035)], m, 32, smooth=False), loc, (-.1, -1, .1))
    if cord:
        tube([(loc[0], loc[1] + .02, loc[2] + r), (loc[0] - .06, loc[1] + .06, (loc[2] + z1) / 2 + .05), (loc[0] - .16, loc[1] + .12, z1)], .025, cord)


# useful ones ----------------------------------------------------------------------------------------

@icon("strange_gatherer")
def gatherer():      # squat crock-jar with a cloth lid, stuffed with herbs and a sickle charm
    prof = [(0, 0), (.80, 0, 1), (.92, .08), (1.02, .45), (.98, .95), (.78, 1.22), (.66, 1.32), (.66, 1.44), (.74, 1.48), (.74, 1.54), (.66, 1.56)]
    _, _, p = bottle(prof, glass("#C8D0A0"), liquid("#1C2A06", "#7E9A22", "#E8F08A", fill=.6, power=1.1), 1.2)
    cl = pbr("#C8A878", "#6A4A28", rough=.9, bump=.5, scale=5, rim=.4)
    lathe(catmull([(.98, 1.20), (.80, 1.36), (.72, 1.44), (.78, 1.56), (.72, 1.70), (.4, 1.80), (0, 1.82)], 5), cl, 96,
          lambda a, z: ((1 + .09 * math.cos(a * 13) * max(0, (1.50 - z) / .3), ) * 2))
    twine(1.42, .75, 3, .05)
    gr = m_leaf("#7FA83A")
    wh = pbr("#E8C060", "#8A5A18", rough=.6, rim=.5)
    for i, x in enumerate((-.5, -.25, 0, .25, .5)):
        d = Vector((x * 1.1, -.2, 1))
        L = 1.0 - abs(x) * .3
        base = Vector((x * .35, -.45, 1.55))
        tube([base, base + d * L * .6, base + d * L], [.03, .025, .02], gr)
        for j in range(7):
            for s in (-1, 1):
                show(leaf(wh, .24, .13, .05), base + d * L * (.52 + j * .085), (s * .75, -.3, .9))
    sprig((-.2, -.8, 1.46), (-.8, -.4, -.1), .85, gr, 7, .3)
    sprig((.2, -.8, 1.46), (.8, -.4, -.1), .85, gr, 7, .3)
    ir = m_silver()     # sickle
    c = [(.05 + .34 * math.cos(a), -1.12, .62 + .34 * math.sin(a)) for a in np.linspace(-1.9, 1.9, 9)]
    tube(c, [.05, .065, .075, .08, .075, .065, .05, .03, .008], ir)
    tube([c[0], (-.28, -1.12, .10)], .07, m_leather())


@icon("strange_angler")
def angler():      # stoppered river bottle, a golden fish inside, bone hook on a line
    prof = [(0, 0), (.92, 0, 1), (1.05, .10), (1.16, .55), (1.06, 1.05), (.74, 1.38), (.40, 1.54), (.34, 1.70), (.34, 1.88), (.46, 1.93), (.46, 2.02), (.36, 2.05)]
    _, _, p = bottle(prof, glass("#A8D8E0", body=.1), liquid("#04202E", "#1C6E92", "#9CE8FF", fill=.22, power=.95), 1.2)
    fi = pbr("#FF9A3A", "#C8481A", rough=.3, bump=.4, scale=14, vor=True, contrast=(.02, .12), emit="#FF9A3A", estr=1.9, rim=.5)
    body = lathe(catmull([(0, -.62), (.16, -.5), (.28, -.15), (.26, .15), (.10, .46), (.05, .56)], 5), fi, 40, flat(.55))
    aim(body, (-.02, -.55, .62), (1, 0, .12))
    fin = pbr("#FFC25A", "#D8641A", rough=.4, bump=.3, emit="#FFB84A", estr=1.8)
    for v in (.75, -.75):
        show(leaf(fin, .48, .26, 0), (.48, -.55, .68), (1, 0, v), 0)
    show(leaf(fin, .36, .34, 0), (-.05, -.55, .84), (.6, 0, 1))
    show(leaf(fin, .25, .2, 0), (-.05, -.6, .42), (.5, -.1, -1))
    ball((-.40, -.72, .66), .06, glow("#FFFFFF", 1.0), sub=2)
    ball((-.41, -.77, .66), .035, pbr("#050505", "#000000", bump=0, rim=0), sub=2)
    for x, z, r in ((-.62, .85, .05), (-.7, 1.0, .07), (-.55, 1.1, .04), (.7, .3, .05)):
        ball((x, -.5, z), r, glass("#FFFFFF", edge=.3, body=.3), sub=2)
    cork(1.98, .32, .42)
    twine(1.68, .38, 4, .045, tail=False)
    tube([(.2, -.38, 1.72), (.85, -.55, 1.85), (1.35, -.6, 1.6), (1.45, -.6, 1.2)], .022, m_twine("#E8DCC0"))
    hk = m_silver()
    tube([(1.45, -.9, 1.22), (1.45, -.9, .62), (1.34, -.92, .34), (1.10, -.92, .30), (.96, -.92, .48), (.98, -.92, .68)], [.06, .065, .07, .07, .055, .008], hk)
    tube([(.98, -.92, .66), (1.10, -.92, .52)], [.012, .035], hk)
    show(leaf(pbr("#E03A2A", "#701008"), .55, .22, .1, kind="feather"), (1.45, -.92, 1.2), (.3, -.1, -.8))


@icon("strange_lightfoot")
def lightfoot():      # slender pale phial with two white wings
    prof = [(0, 0), (.36, 0, 1), (.44, .06), (.30, .2), (.40, .5), (.52, .95), (.48, 1.45), (.26, 1.8), (.20, 2.0), (.20, 2.3), (.29, 2.35), (.29, 2.42), (.2, 2.45)]
    _, _, p = bottle(prof, glass("#DCEAF4"), liquid("#3A5068", "#9CBED8", "#FFFFFF", fill=.65, power=1.1), 1.6)
    si = m_silver()
    band(.42, .42, 0, .1, .04, si)
    band(.24, .22, 1.92, 2.12, .05, si)
    lathe(catmull([(.2, 2.4), (.27, 2.46, 1), (.27, 2.54), (.1, 2.66), (.1, 2.74), (0, 2.8)], 4), si)
    fe = pbr("#F4F8FF", "#9AAAC0", rough=.6, bump=.35, stretch=(1, 1, .3), scale=6, emit="#DCE8FF", estr=.12, rim=.3)
    for s in (-1, 1):
        for row, (n, L, y) in enumerate(((7, 1.15, .02), (6, .75, -.1), (4, .45, -.2))):
            for i in range(n):
                t = i / (n - 1)
                d = (s * (1.0 - .35 * t), .0, .95 - 1.45 * t)
                o = leaf(fe, L * (1.05 - .45 * t), .30, -.10, .12, "feather")
                show(o, (s * (.44 + .02 * i), y - .1 - .012 * i, 1.28 - .055 * i), d, 0)
        ball((s * .46, -.2, 1.22), .13, si, (1, .7, 1.4))


@icon("strange_tracker")
def tracker():      # leather clad canteen, compass set in front, stitched strap
    ky = .55
    prof = [(0, 0), (.45, 0), (.86, .22), (1.08, .7), (1.08, 1.05), (.86, 1.5), (.40, 1.76), (.27, 1.88), (.27, 2.05), (.35, 2.08), (.35, 2.18), (.25, 2.2)]
    lt = m_leather("#9A5C2C")
    p = catmull(prof, 6)
    lathe(p, lt, 72, flat(ky))
    br = m_bronze()
    st = m_twine("#E8C890")
    for z in np.linspace(.18, 1.6, 11):
        for s in (-1, 1):
            x = rad(p, z) * .93
            tube([(s * x, -.30, z), (s * (x - .11), -.36, z + .05)], .024, st)
    aim(lathe([(0, 0), (.66, 0), (.66, .12), (.56, .15), (.55, .1), (0, .1)], br, 56, smooth=False), (0, -.52, .88), (0, -1, .06))
    aim(lathe([(0, 0), (.55, 0)], pbr("#F0E0B8", "#A88850", rough=.6, bump=.1), 48), (0, -.66, .885), (0, -1, .06))
    aim(ring(.60, .06, 0, br), (0, -.66, .885), (0, -1, .06))
    ink = pbr("#5A3A1C", "#2A1808", bump=0)
    emblem([star(4, .46, .1, 0)], ink, .004, .004, (0, -.68, .885))
    emblem([[(0, .50), (.11, 0), (-.11, 0)]], pbr("#D8281A", "#7A0E08", rough=.3, bump=0, emit="#D8281A", estr=.3), .015, .01, (0, -.72, .885), rot=(0, .6, 0))
    emblem([[(0, -.50), (.11, 0), (-.11, 0)]], m_silver(), .015, .01, (0, -.72, .885), rot=(0, .6, 0))
    ball((0, -.73, .885), .06, m_gold(), sub=2)
    band(.32, .30, 1.80, 1.98, .05, br)
    cork(2.12, .25, .36)
    for s in (-1, 1):
        tube([(s * .98, 0, 1.2), (s * 1.12, 0, 1.6), (s * .8, .1, 2.2), (s * .3, .15, 2.62), (0, .15, 2.7)], .055, lt)
        ball((s * .98, -.05, 1.2), .1, br, sub=2)
    fe = pbr("#4A4038", "#141010", rough=.5, bump=.3, stretch=(1, 1, .3), rim=.6)
    show(leaf(fe, .95, .3, .1, .1, "feather"), (.30, -.36, 1.86), (.75, -.3, -.75))
    show(leaf(pbr("#C8A070", "#5A3818", stretch=(1, 1, .3)), .75, .26, .1, .1, "feather"), (.30, -.42, 1.86), (.35, -.3, -.9))


# looks -----------------------------------------------------------------------------------------------

@icon("strange_petals")
def petals():      # round pink phial, blossoms at the neck, petals inside and falling
    _, _, p = bottle(ROUND, glass("#F0C8D8", body=.08), liquid("#6A1840", "#E87AA8", "#FFE4EE", fill=.35, power=1.0), 1.42)
    pe = pbr("#FFD0E0", "#F078A8", rough=.5, bump=.1, scale=2, emit="#FFB0CC", estr=.25, rim=.4)
    for i in range(13):
        a = F + R.uniform(-1.1, 1.1)
        z = R.uniform(.25, 1.3)
        x, y, _z = body_xy(p, z, a, -.22)
        aim(leaf(pe, .30, .24, .2, .1, "petal"), (x, y, z), (R.uniform(-1, 1), -.2, R.uniform(-1, 1)), R.uniform(-.6, .6))
    cork(2.22, .28, .4)
    br = pbr("#5A3828", "#1E100A", rough=.8, bump=.7)
    tube([(-1.05, -.35, 2.35), (-.5, -.42, 1.92), (.1, -.45, 1.86), (.7, -.4, 2.1), (1.08, -.3, 2.55)], [.02, .045, .055, .045, .015], br)
    tube([(-.5, -.42, 1.92), (-.85, -.45, 1.72)], [.035, .015], br)
    pf = pbr("#FFC4D8", "#E8709C", rough=.5, bump=.1, scale=2, emit="#FFA8C8", estr=.12, rim=.4)
    co = glow("#FFD23A", 1.0)
    for x, z, r in ((-1.0, 2.32, .22), (-.52, 1.98, .27), (0, 1.88, .33), (.5, 2.02, .28), (1.02, 2.46, .24), (-.86, 1.68, .18), (.8, 2.2, .17)):
        bloom((x, -.56, z), (x * .3, -1, .25), r, pf, co)


@icon("strange_shrink")
def shrink():      # a tiny green bottle kept inside a large empty one, mushroom on the bung
    prof = [(0, 0), (.80, 0, 1), (.90, .08), (.94, .5), (.90, 1.1), (.62, 1.55), (.34, 1.75), (.30, 1.9), (.30, 2.1), (.42, 2.15), (.42, 2.24), (.3, 2.27)]
    _, _, p = bottle(prof, glass("#A8D0C0", body=.38, edge=.7, wash=.14))
    q = [(0, 0), (.55, 0, 1), (.62, .05), (.93, .42), (1.0, .85), (.84, 1.34), (.42, 1.68), (.30, 1.84), (.29, 2.1), (.40, 2.16), (.40, 2.24), (.3, 2.28)]
    n0 = set(D.objects)
    _, _, pp = bottle(q, glass("#D0F0B0"), liquid("#143A04", "#5CC81E", "#E8FF9A", fill=.8, power=1.3), 1.42)
    cork(2.22, .30, .42)
    twine(1.9, .33, 3, .05, tail=False)
    for o in set(D.objects) - n0:
        at(o, (0, -.1, .12), scale=.52)
    ms = pbr("#5A7A2A", "#1E2E0A", rough=.9, bump=.8)
    for i in range(16):
        a = R.uniform(0, 6.28)
        r = R.uniform(.4, .72)
        ball((r * math.cos(a), r * math.sin(a), .1), R.uniform(.09, .17), ms, (1, 1, .6), sub=2, bumpy=.2)
    cork(2.2, .3, .36)
    ca = pbr("#D83A24", "#8A1408", rough=.3, bump=.15, rim=.4)
    wh = pbr("#F8EED8", "#B8A480", rough=.6, bump=.2)
    for x, s, t in ((-.02, 1.0, 0), (.30, .6, .4)):
        n0 = set(D.objects)
        lathe(catmull([(.13, 0), (.10, .2), (.09, .42)], 4), wh, 24)
        lathe(catmull([(.05, .36), (.38, .34), (.42, .42), (.30, .62), (.0, .70)], 5), ca, 36)
        for a, z, r in ((-1.6, .55, .07), (-2.4, .5, .05), (-.8, .52, .06), (-1.9, .42, .05), (-1.2, .43, .045)):
            rr = .37 if z < .5 else .31
            ball((rr * math.cos(a), rr * math.sin(a), z), r, wh, (1, .6, 1), sub=2)
        for o in set(D.objects) - n0:
            at(o, (x, -.05, 2.44 - t * .3), (0, t, 0), s)


@icon("strange_bubbles")
def bubbles():      # tall tube full of bubbles, held by coral, a shell stopper
    prof = [(0, 0), (.52, 0, 1), (.62, .08), (.64, .3), (.64, 1.7), (.56, 1.9), (.40, 2.0), (.38, 2.12), (.48, 2.16), (.48, 2.24), (.38, 2.26)]
    _, _, p = bottle(prof, glass("#A0E8DC", body=.08), liquid("#02282A", "#128A7E", "#A8FFF0", fill=.35, power=1.0, h=2.2), 1.86)
    bb = glass("#D8FFF8", body=.35, edge=.0, rough=.02)
    rimm = soft("#D8FFFA", alpha=.0, lit=False)
    del rimm
    for i in range(20):
        z = .2 + 1.6 * i / 19
        r = R.uniform(.05, .15) * (1.15 if i % 4 == 0 else .9)
        x = R.uniform(-.38, .38)
        ball((x, -.42 + abs(x) * .3, z), r, bb, sub=3)
        ball((x - r * .3, -.42 + abs(x) * .3 - r * .8, z + r * .4), r * .28, glow("#FFFFFF", 1.2), sub=1)
    cr = pbr("#F07858", "#8A2A20", rough=.6, bump=.6, scale=9, rim=.4)
    for a, h in ((-2.7, 1.5), (-.45, 1.75), (-2.0, .8), (-1.1, .75), (.5, 1.2), (2.7, 1.2)):
        pts = [body_xy(p, z, a + .15 * math.sin(z * 4), .06) for z in np.linspace(.0, h, 6)]
        tube(pts, [.12, .11, .10, .085, .07, .05], cr)
        for j in (2, 3, 4):
            q = Vector(pts[j])
            o = Vector((q.x, q.y, 0)).normalized()
            for s in (-1, 1):
                sd = Vector((-o.y, o.x, 0)) * s
                e = q + o * .14 + sd * .18 + Vector((0, 0, .22))
                tube([q, (q + e) / 2 + o * .05, e], [.075, .06, .045], cr)
                ball(e, .055, cr, sub=2)
    sh = pbr("#FFF0E0", "#D8A898", rough=.3, bump=.2, stretch=(6, 1, 1), scale=3, rim=.4)
    fan = [(0, 0)] + [((.50 + .035 * math.cos(t * 16)) * math.sin(t), .12 + (.52 + .035 * math.cos(t * 16)) * math.cos(t)) for t in np.linspace(-1.35, 1.35, 60)]
    emblem([fan], sh, .07, .05, (0, -.02, 2.26), 1.15)
    for t in np.linspace(-1.1, 1.1, 7):
        tube([(0, -.16, 2.34), (.5 * math.sin(t) * 1.1, -.16, 2.40 + .5 * math.cos(t) * 1.12)], [.02, .035], pbr("#E8B8A0", "#A86A58"))
    band(.44, .42, 2.0, 2.12, .05, m_gold())


@icon("strange_giant")
def giant():      # massive square jug banded with iron, a pair of troll tusks
    s = sup(6, twist=math.pi / 4)
    prof = [(0, 0), (1.02, 0, 1), (1.10, .1), (1.10, 1.15), (1.0, 1.32), (.55, 1.46), (.44, 1.56), (.44, 1.78), (.58, 1.83), (.58, 1.95), (.46, 1.97)]
    _, _, p = bottle(prof, glass("#D8B890"), liquid("#2A1404", "#A8641C", "#FFDC9A", fill=.75, power=1.1), 1.22, s)
    ir = m_iron()
    band(1.10, 1.12, -.02, .24, .06, ir, s)
    band(1.12, 1.10, .98, 1.16, .06, ir, s)
    for x in np.linspace(-.95, .95, 5):
        for z in (.11, 1.07):
            ball((x, -1.2, z), .06, ir, sub=2)
    for x in (-.62, .62):
        o = lathe([(.0, 0), (.12, 0), (.12, .05), (0, .05)], ir, 4, smooth=False, rot=math.pi / 4)
        at(o, (x, -1.14, .22), (0, 0, 0), (1, .5, 15))
    bo = m_bone()
    for sg in (-1, 1):
        tube([(sg * 1.0, -.55, .5), (sg * 1.42, -.6, .55), (sg * 1.72, -.55, 1.0), (sg * 1.62, -.5, 1.65), (sg * 1.32, -.45, 2.1)], [.26, .26, .21, .13, .01], bo)
        aim(ring(.27, .075, 0, ir), (sg * 1.22, -.58, .5), (1, 0, .12 * sg))
    cork(1.9, .42, .5)
    lt = m_leather()
    for t in (-.5, .5):
        at(ring(.50, .06, 0, lt), (0, 0, 1.68), (t * .16, t * .12, 0))
    fist = [[(-.34, -.4), (.34, -.4), (.42, .1), (.30, .45), (-.30, .45), (-.42, .1)]]
    emblem(fist, ir, .04, .03, (0, -1.18, .62), .9)
    up = [[(0, .4), (.34, 0), (.14, 0), (.14, -.38), (-.14, -.38), (-.14, 0), (-.34, 0)]]
    emblem(up, glow("#E8861A", 1.2, "#FFC45A"), .03, .015, (0, -1.27, .62), .72)


@icon("strange_autumn")
def autumn():      # pumpkin ribbed amber flask in a whirl of leaves
    prof = [(0, 0), (.55, 0), (.92, .18), (1.10, .6), (.98, 1.05), (.55, 1.32), (.30, 1.46), (.27, 1.65), (.27, 1.85), (.37, 1.9), (.37, 1.98), (.28, 2.0)]
    _, _, p = bottle(prof, glass("#E8C090"), liquid("#4A1402", "#D8641A", "#FFD27A", fill=.7, power=1.15), 1.14, lobes(9, .16), seg=108)
    wd = pbr("#6A4426", "#24140A", rough=.9, bump=.9)
    tube([(0, 0, 1.9), (.02, 0, 2.2), (.12, -.05, 2.42), (.3, -.08, 2.55)], [.25, .22, .15, .09], wd)
    twine(1.62, .32, 3, .045, tail=False)
    cs = [("#E87A1E", "#8A2A08"), ("#D8381C", "#6A1008"), ("#F2B83A", "#A8601A"), ("#A85A24", "#4A220C")]
    ms = [pbr(a, b, rough=.5, bump=.3, scale=3, emit=a, estr=.08, rim=.3) for a, b in cs]
    vein = pbr("#5A2408", "#2A1004")
    for i, (x, y, z, L, dx, dz) in enumerate(((-.95, -.62, .55, .85, -.3, 1), (.62, -.95, .15, .8, .8, .8), (-.35, -1.05, .05, .7, -1, .45), (-.15, -.5, 1.62, .75, -1, .25),
                                              (.18, -.5, 1.62, .85, 1, .15), (1.05, -.3, 1.35, .6, .5, 1), (-1.15, -.2, 1.75, .55, -.4, 1))):
        o = leaf(ms[i % 4], L, L * .72, .15, .15, "oak")
        show(o, (x, y, z), (dx, -.1, dz), R.uniform(-.3, .3))
        show(tube([(0, -.0, -.14), (0, .0, L * .5), (0, .1 * L, L * .85)], [.022, .018, .006], vein), (x, y - .05, z), (dx, -.1, dz))


@icon("strange_forest")
def forest():      # bark clad bottle with antler branches, green eyes glowing in the hollow
    prof = [(0, 0), (.80, 0, 1), (.86, .1), (.80, .5), (.84, 1.0), (.66, 1.5), (.40, 1.75), (.34, 1.95), (.36, 2.15)]
    bk = pbr("#7A5836", "#1E1208", rough=.9, bump=1.0, scale=5, stretch=(2.2, 2.2, .5), rim=.25)
    from mathutils import noise
    p = catmull(prof, 6)
    lathe(p, bk, 90, lambda a, z: ((1 + .10 * noise.noise(Vector((math.cos(a) * 4, math.sin(a) * 4, z * .8)))),) * 2)
    # hollow with glowing sap
    aim(lathe([(0, .16), (.35, .12), (.48, 0)], liquid("#0A2A08", "#2E8A1E", "#C8FF8A", fill=1, power=1.0)[0], 40), (0, -.72, .82), (0, -1, 0), scale=(1, 1.15, 1))
    pts = [(.5 * math.cos(a), -.80 + .05 * math.cos(2 * a), .82 + .58 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
    tube(pts, .085, bk, cyclic=True)
    ey = glow("#E8FF6A", 1.5, "#FFFFF0")
    for s in (-1, 1):
        aim(lathe([(0, -.16), (.075, -.03), (.06, .06), (0, .14)], ey, 16), (s * .23, -1.0, .92), (1, 0, .45 * s))
        tube([(s * .25, 0, 1.75), (s * .62, 0, 2.05), (s * .9, 0, 2.45), (s * .82, 0, 2.95)], [.13, .11, .08, .02], bk)
        tube([(s * .62, 0, 2.05), (s * 1.05, 0, 2.1), (s * 1.28, 0, 2.4)], [.09, .07, .015], bk)
        tube([(s * .88, 0, 2.4), (s * 1.15, 0, 2.6), (s * 1.2, 0, 2.85)], [.06, .05, .012], bk)
        tube([(s * .5, 0, 1.95), (s * .48, 0, 2.3), (s * .56, 0, 2.55)], [.07, .05, .012], bk)
    cork(2.12, .29, .4)
    gl = m_leaf("#6AB03A")
    for x, z, dx, dz in ((-.9, 2.5, -1, .3), (.9, 2.5, 1, .3), (-1.2, 2.3, -1, .4), (1.2, 2.3, 1, .4), (-.5, 2.4, -.4, 1), (.5, 2.4, .4, 1), (-.75, .1, -1, .5), (.75, .1, 1, .5), (-.6, .05, -.4, .8), (.65, .1, .3, .9)):
        aim(leaf(gl, .42, .24, .15), (x, -.12 if z > 1 else -.6, z), (dx, -.4, dz))
    ms = pbr("#6A9A2E", "#223A0A", rough=.9, bump=.8)
    for i in range(12):
        a = F + R.uniform(-1.6, 1.6)
        ball(body_xy(p, .06, a, .02), R.uniform(.1, .17), ms, (1, 1, .7), sub=2, bumpy=.25)


@icon("strange_golden")
def golden():      # a flask covered in golden scales
    prof = [(0, 0), (.42, 0), (.80, .2), (1.0, .65), (.92, 1.15), (.58, 1.6), (.30, 1.9), (.24, 2.1), (.24, 2.3), (.34, 2.35), (.34, 2.43), (.24, 2.45)]
    p = catmull(prof, 6)
    go = m_gold()
    lathe(p, pbr("#A8701A", "#3A1C04", metal=.7, rough=.4), 60)
    sc = pbr("#FFD264", "#B8701A", metal=.65, rough=.22, bump=.15, scale=3, rim=.5)
    rows = 11
    for j in range(rows):
        z = .16 + 1.72 * j / (rows - 1)
        r = rad(p, z)
        n = max(6, int(2 * math.pi * r / .34))
        for i in range(n):
            a = 2 * math.pi * (i + .5 * (j % 2)) / n
            if math.sin(a) > .35:
                continue
            o = leaf(sc, .40, .37, .10, .16, "petal")
            q = (r + .035) * math.cos(a), (r + .035) * math.sin(a), z + .17
            r2 = rad(p, max(.02, z - .1))
            n_ = Vector((math.cos(a), math.sin(a), 0))
            down = (n_ * ((r2 - r) + .06) + Vector((0, 0, -.2))).normalized()
            rt = down.cross(n_).normalized()
            fz = n_ - down * n_.dot(down)
            fz.normalize()
            M = Matrix((rt.to_4d() * 1, (-fz).to_4d(), down.to_4d(), (0, 0, 0, 1))).transposed()
            M[3] = (0, 0, 0, 1)
            for k in range(3):
                M[k][3] = q[k]
            o.matrix_world = M
    band(.30, .28, 1.98, 2.18, .05, go)
    lathe(catmull([(.24, 2.42), (.34, 2.46, 1), (.34, 2.56, 1), (.22, 2.62)], 4), go)
    ball((0, 0, 2.78), .2, pbr("#F0A02A", "#A85A0C", rough=.1, bump=.05, emit="#FFA02A", estr=.2))
    band(.44, .52, -.04, .1, .05, go)
    # a gap between the scales shows a drop of gold light
    ball((0, -1.02, .70), .23, go, (1, .4, 1.25))
    ball((0, -1.10, .70), .16, glow("#C85A08", 1.1, "#FFB83A"), (1, .4, 1.25))


@icon("strange_smoke")
def smokef():      # sooty open flask, dense smoke rolling out
    prof = [(0, 0), (.70, 0, 1), (.86, .1), (.98, .42), (.88, .82), (.50, 1.12), (.33, 1.28), (.32, 1.46), (.46, 1.54), (.46, 1.60)]
    _, _, p = bottle(prof, glass("#A89C90", body=.3, edge=.95), liquid("#120C0A", "#3A302C", "#FF8A3A", fill=.7, power=1.0), .78)
    ir = m_iron()
    band(.80, .90, 0, .16, .05, ir)
    band(.38, .36, 1.22, 1.40, .05, ir)
    for a in (-2.6, -1.57, -.54):
        rib(p, a, .1, 1.24, ir, .045)
    fume([(0, 1.5), (.08, 1.85), (-.12, 2.2), (.2, 2.6), (.1, 2.95)], (.22, .34, .5, .62, .5), "#D8CCC0", "#2C2420", 0.1, 3)
    fume([(0, 1.55), (.02, 1.8), (.3, 2.1), (.75, 2.5)], (.2, .28, .32, .3), "#C8BCB0", "#3A302A", -.35, 8)
    em = glow("#FF7A1E", 1.5, "#FFE08A")
    for x, z, r in ((-.2, 1.75, .035), (.35, 2.0, .04), (-.45, 2.1, .03), (.7, 2.8, .035), (-.62, 2.85, .03)):
        ball((x, -.6, z), r * 1.3, em, sub=1)


@icon("strange_wraith")
def wraith():      # tall clear phial with a pale ghost, wrapped in a chain
    prof = [(0, 0), (.60, 0, 1), (.70, .08), (.72, .5), (.74, 1.5), (.62, 1.95), (.34, 2.2), (.28, 2.34), (.28, 2.5), (.38, 2.55), (.38, 2.63), (.28, 2.65)]
    _, _, p = bottle(prof, glass("#A8DCE8", body=.12), liquid("#041A26", "#12465A", "#5AB8CC", fill=.12, power=.8, h=2.4, swirl=.5), 2.1)
    gh = soft("#E0FFFF", "#1E6A86", alpha=1.1, power=.85, noise=.15, strength=1.1)
    lathe(catmull([(.03, .22), (.10, .4), (.26, .75), (.36, 1.15), (.30, 1.42), (.33, 1.62), (.26, 1.84), (0, 1.96)], 6), gh, 48,
          lambda a, z: (1 + .10 * math.cos(5 * a) * max(0, 1.3 - z), ) * 2).matrix_world = Matrix.Translation((0, -.25, 0))
    for s in (-1, 1):
        tube([(s * .28, -.32, 1.35), (s * .50, -.40, 1.18), (s * .46, -.46, .92), (s * .54, -.44, .72)], [.11, .09, .06, .01], gh)
        ball((s * .125, -.56, 1.66), .075, pbr("#04141C", "#000000", bump=0, rim=0), (1, .5, 1.45), sub=2).rotation_euler = (0, s * .5, 0)
    ball((0, -.58, 1.40), .055, pbr("#04141C", "#000000", bump=0, rim=0), (1, .5, 2.4), sub=2)
    ir = m_iron()
    for k in range(2):
        for i in range(26):
            a = 2 * math.pi * i / 26
            z = .62 + .28 * math.cos(a + k * math.pi) - .1 * k * 0
            if k and math.sin(a) > 0:
                continue
            q = body_xy(p, z, a, .06)
            t = Vector((-math.sin(a), math.cos(a), .28 * -math.sin(a + k * math.pi)))
            o = ring(.085, .028, 0, ir, seg=20)
            at(o, scale=(1.4, 1, 1))
            o.matrix_world = Matrix.Translation(q) @ t.to_track_quat("X", "Z" if i % 2 else "Y").to_matrix().to_4x4() @ o.matrix_world
    ball((0, -.86, .62), .17, ir, (1, .5, 1.1))
    ball((0, -.95, .64), .045, pbr("#050505", "#000000", bump=0, rim=0), sub=2)
    band(.66, .72, 0, .13, .05, ir)
    cork(2.6, .27, .3)
    wax(2.66, .33, .16, "#2A5A6A", 6, .42)


@icon("strange_shadow")
def shadow():      # black faceted flask, violet crack of light, tendrils of darkness
    prof = [(0, 0), (.42, 0), (.98, .72), (.80, 1.30), (.30, 1.72), (.26, 2.0), (.36, 2.06), (.36, 2.14)]
    bl = pbr("#2A2038", "#08040E", rough=.10, bump=.05, scale=2, spec=1.0, rim=.55)
    lathe(prof, bl, 7, smooth=False, rot=F + math.pi / 7)
    ir = pbr("#6A5C80", "#1A1424", metal=.8, rough=.3)
    band(.34, .31, 1.66, 1.92, .05, ir)
    # eye-like slit
    aim(lathe([(0, .05), (.2, .04), (.34, 0)], glow("#6A1ED8", 1.35, "#C88AFF"), 40), (0, -.86, .92), (0, -1, .10), scale=(.42, 1.35, 1))
    aim(ring(.36, .06, 0, ir, seg=48), (0, -.85, .92), (0, -1, .10), scale=(.46, 1.35, 1))
    lathe([(.32, 2.1), (.36, 2.16), (.28, 2.36), (.0, 2.72)], bl, 5, smooth=False)
    dk = pbr("#3A2458", "#0A0612", rough=.5, bump=.3, rim=.8)
    for s in (-1, 1):
        for k, (h, w) in enumerate(((1.0, 1.0), (.55, 1.12), (.12, .92))):
            tube([(s * .3, .15, h * .6 + .1), (s * w, .0, h * .8 + .05), (s * (w + .32), -.05, h + .35), (s * (w + .15), -.05, h + .75), (s * (w + .38), 0, h + 1.02)],
                 [.16, .14, .10, .06, .005], dk)
    fume([(-1.15, .3), (-.6, .08), (0, .0), (.6, .06), (1.2, .28)], (.26, .36, .34, .38, .26), "#8A5AD0", "#0A0416", -.98, 4, 1.5)


@icon("strange_witchlight")
def witchlight():      # crooked neck violet flask, three witch lights
    prof = [(0, 0), (.5, 0), (.86, .16), (1.02, .55), (.86, 1.0), (.45, 1.25), (.30, 1.42)]
    gl = glass("#D0B0F0", body=.12)
    _, _, p = bottle(prof, gl, liquid("#16043A", "#6A22C8", "#E0B0FF", fill=.5, power=1.1), .95)
    nk = [(0, 0, 1.36), (-.05, 0, 1.6), (.12, 0, 1.85), (.02, 0, 2.1), (.18, 0, 2.32)]
    tube(nk, [.30, .25, .23, .22, .24], gl)
    vi = pbr("#8A6AA8", "#2A1A3A", metal=.7, rough=.3)
    aim(ring(.26, .06, 0, vi), (.18, 0, 2.32), (.4, 0, 1))
    at(cork(0, .23, .4), (.2, 0, 2.36), (0, .4, 0))
    at(ring(.30, .07, 0, vi), (0, 0, 1.42))
    ring(.55, .07, .03, vi)
    core = glow("#C07CFF", 1.7, "#FFFFFF")
    for x, y, z, r in ((-.92, -.4, 1.72, .17), (.88, -.4, 1.78, .19), (-.48, -.4, 2.42, .14)):
        fire((x, y, z - r), r * 4.0, r * 1.35, flame(0, r * 4.0, "#F0D0FF", "#A04CFF", "#4A14A0", 1, 1.35), lean=.12)
        ball((x, y - .1, z), r * .55, core)
    for x, z, r in ((-.32, .55, .13), (.30, .42, .11), (.12, .78, .09)):
        ball((x, -.75, z), r, core, sub=2)
    moon = ell(0, 0, .3, .3, 0, 26, .7, 2 * math.pi - .7) + ell(.13, 0, .21, .21, 0, 20, 2 * math.pi - 1.0, 1.0)
    del moon


@icon("strange_pilgrim")
def pilgrim():      # white-gold ampoule under a halo with rays
    prof = [(0, 0), (.45, 0, 1), (.54, .06), (.30, .22), (.55, .55), (.74, 1.0), (.60, 1.45), (.30, 1.68), (.22, 1.84), (.22, 2.0), (.31, 2.05), (.31, 2.12), (.22, 2.14)]
    _, _, p = bottle(prof, glass("#FFF4D8"), liquid("#B87A1E", "#FFD878", "#FFFFFF", fill=.75, power=1.05), 1.42)
    go = m_gold()
    band(.52, .52, 0, .12, .04, go)
    ring(.31, .06, .22, go)
    band(.28, .25, 1.74, 1.96, .05, go)
    lathe(catmull([(.22, 2.1), (.28, 2.16, 1), (.24, 2.26), (.08, 2.36), (0, 2.38)], 4), go)
    for a in (-2.35, -1.57, -.79):
        rib(p, a, .3, 1.68, go, .028)
    hl = glow("#F09A1E", 1.25, "#FFE07A")
    aim(ring(.74, .055, 0, hl), (0, .30, 2.05), (0, -1, .05))
    for i in range(16):
        a = 2 * math.pi * i / 16 + math.pi / 2
        if math.sin(a) < -.75:
            continue
        L = .42 if i % 2 == 0 else .24
        c, s = math.cos(a), math.sin(a)
        tube([(c * .86, .30, 2.05 + s * .86), (c * (.86 + L), .30, 2.05 + s * (.86 + L))], [.055, .004], go if i % 2 else hl, smooth=False)
    emblem([star(8, .30, .13)], go, .03, .02, (0, -.80, 1.0))
    ball((0, -.86, 1.0), .09, hl, sub=2)


@icon("strange_aurora")
def aurora():      # hexagonal prism, ribbons of northern light over snowy peaks
    n = 6
    prof = [(0, 0), (.80, 0), (.86, .08), (.86, 1.75), (.40, 2.1), (.30, 2.16), (.30, 2.38), (.42, 2.42), (.42, 2.50), (.30, 2.52)]
    ro = F + math.pi / 6
    _, _, p = bottle(prof, glass("#B8E8E0", body=.06, edge=.6), liquid("#020818", "#0A1C44", "#2A4A8A", fill=.05, power=.9, swirl=.3, h=2.6), 1.72, seg=n, smooth=False, rot=ro, k=0)
    for c0, c1, y, z0, h, ph in (("#3CFFA8", "#1E8AFF", -.36, .52, .95, 0), ("#C060FF", "#FF5AC0", -.15, .82, .85, 1.7), ("#8AFFD0", "#3CFFA8", -.45, .38, .5, 3.0)):
        g, done = lib.mat("aur")
        z = g("SeparateXYZ", Vector=g("TexCoord").outputs["Object"])
        t = g("MapRange", Value=z.outputs[2], From_Min=z0, From_Max=z0 + h)
        w = g("TexNoise", Vector=g("CombineXYZ", X=z.outputs[0], Y=0.0, Z=0.0), Scale=14.0, Detail=2.0)
        al = g.m("MULTIPLY", g.ramp(t.outputs[0], [(0, 0.0), (.10, 1.0), (.4, .7), (1, 0.0)]), g.ramp(w, [(.3, .35), (.65, 1.0)]))
        m = done(g.shade(al, g("BsdfTransparent"), g("Emission", Color=g.ramp(t.outputs[0], [(0, "#F0FFF8"), (.22, c0), (.8, c1)]), Strength=1.6)))
        v, f = [], []
        N = 60
        for i in range(N + 1):
            x = -.66 + 1.32 * i / N
            yy = y + .13 * math.sin(x * 6 + ph)
            zz = z0 + .16 * math.sin(x * 5 + ph)
            for q in range(9):
                v.append((x, yy, zz + h * q / 8))
        for i in range(N):
            for q in range(8):
                a = i * 9 + q
                f.append((a, a + 9, a + 10, a + 1))
        me = D.meshes.new("aur")
        me.from_pydata(v, [], f)
        link("aur", me, m)
    sn = pbr("#F4FAFF", "#5A7898", rough=.8, bump=.4, contrast=(.4, .5), emit="#A8D8F0", estr=.15)
    for x, h, r in ((-.42, .48, .3), (.05, .62, .36), (.45, .42, .28)):
        at(lathe([(r, 0), (r * .5, h * .5), (0, h)], sn, 6, smooth=False), (x, -.35, .08))
    si = m_silver()
    band(.86, .88, -.02, .14, .05, si, seg=n).matrix_world = Matrix.Rotation(ro, 4, "Z")
    band(.88, .82, 1.66, 1.80, .05, si, seg=n).matrix_world = Matrix.Rotation(ro, 4, "Z")
    band(.36, .34, 2.16, 2.32, .05, si)
    crystal((0, 0, 2.48), (0, 0, 1), .55, .26, pbr("#7AF0C8", "#5A4AD8", rough=.1, bump=0, scale=2, emit="#5AE0C0", estr=.4, rim=.6), 6, .5)


@icon("strange_ruby")
def ruby():      # a brilliant-cut ruby for a bottle, golden claw setting
    ru = liquid("#4A0014", "#D8103C", "#FF9AB0", fill=1.0, power=1.1, scale=1.0)[0]
    g, done = lib.mat("facet")
    # every facet its own tone, like a cut stone
    d = g("VectorMath", {"operation": "DOT_PRODUCT"}, i0=g("NewGeometry").outputs["Normal"], i1=(-.55, -.45, .7))
    wn = g("TexWhiteNoise", {"noise_dimensions": "3D"}, Vector=g("NewGeometry").outputs["True Normal"])
    k = g.m("ADD", g.m("MULTIPLY", d.outputs["Value"], .42), g.m("MULTIPLY", wn.outputs[0], .5))
    em = g("Emission", Color=g.ramp(k, [(.02, "#3A0010"), (.3, "#A80A2C"), (.6, "#F0305A"), (.86, "#FFC0CC")]), Strength=1.05)
    m = done(g.shade(g.m("MULTIPLY", g("Fresnel", IOR=1.6), 1.2, clamp=True), em, g("BsdfGlossy", Color=(1, .8, .85, 1), Roughness=.03)))
    del ru
    # faceted body: rings turned half a step make kite facets
    N = 10
    rings = [(0.02, 0.0, 0), (.62, .52, .5), (1.12, 1.05, 0), (1.12, 1.18, 0), (.92, 1.46, .5), (.58, 1.62, 0)]
    v, f = [], []
    for r, z, t in rings:
        for i in range(N):
            a = F + 2 * math.pi * (i + t) / N
            v.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(rings) - 1):
        same = rings[j][2] == rings[j + 1][2]
        up = rings[j][2] < rings[j + 1][2]
        for i in range(N):
            a, b, c, e = j * N + i, j * N + (i + 1) % N, (j + 1) * N + i, (j + 1) * N + (i + 1) % N
            if same:
                f.append((a, b, e, c))
            elif up:
                f += [(a, b, c), (b, e, c)]
            else:
                f += [(a, b, e), (a, e, c)]
    f.append(tuple((len(rings) - 1) * N + i for i in range(N)))
    me = D.meshes.new("gem")
    me.from_pydata(v, [], f)
    at(link("gem", me, m, False), (0, 0, .18))
    go = m_gold()
    lathe(catmull([(.62, -.06), (.70, 0, 1), (.66, .1), (.30, .16), (.26, .26), (.42, .46)], 5), go)
    for i in range(5):
        a = F + 2 * math.pi * (i + .5) / 5
        c, s = math.cos(a), math.sin(a)
        tube([(c * .3, s * .3, .24), (c * .72, s * .72, .62), (c * 1.14, s * 1.14, 1.16), (c * 1.12, s * 1.12, 1.42), (c * .98, s * .98, 1.52)], [.08, .07, .075, .06, .02], go)
    lathe(catmull([(.62, 1.76), (.56, 1.86), (.26, 1.96), (.22, 2.12), (.34, 2.2, 1), (.34, 2.28, 1), (.24, 2.32)], 5), go)
    ball((0, 0, 2.48), .22, m, sub=1)


@icon("strange_starlight")
def starlight():      # night sky sphere held by a golden crescent
    prof = [(0, .12), (.40, .16), (.78, .42), (.96, .90), (.86, 1.38), (.50, 1.72), (.27, 1.86), (.24, 2.0), (.24, 2.14), (.34, 2.18), (.34, 2.26), (.24, 2.28)]
    _, _, p = bottle(prof, glass("#B8C8F0", body=.05), liquid("#03051E", "#1A2470", "#6A8AF0", fill=.3, power=1.0), 1.6)
    st = glow("#FFF0B8", 1.6, "#FFFFFF")
    for i in range(46):
        a = F + R.uniform(-1.25, 1.25)
        z = R.uniform(.35, 1.5)
        ball(body_xy(p, z, a, -.10), R.choice((.014, .018, .026)), st, sub=1)
    for x, z, r in ((-.30, 1.18, .24), (.38, .74, .20), (.18, 1.38, .13), (-.42, .62, .13)):
        y = -math.sqrt(max(0, .9 ** 2 - x * x - (z - .92) ** 2)) + .02
        emblem([star(4, r, r * .2)], st, .01, .004, (x, y, z))
    go = m_gold()
    c = [(1.13 * math.cos(a), -.02, .92 + 1.13 * math.sin(a)) for a in np.linspace(-math.pi * 1.22, math.pi * .16, 15)]
    tube(c, [.01, .05, .09, .12, .14, .155, .16, .165, .16, .155, .14, .12, .09, .05, .01], go)
    lathe(catmull([(.62, -.32), (.66, -.26, 1), (.4, -.18), (.16, -.08), (.2, .02)], 5), go)
    band(.30, .28, 1.86, 2.02, .05, go)
    at(emblem([star(5, .36, .16)], go, .05, .04), (0, 0, 2.62))
    tube([(0, 0, 2.2), (0, 0, 2.5)], [.2, .08], go)


@icon("strange_dragonbreath")
def dragonbreath():      # black horned flask gripped by talons, fire from the neck
    prof = [(0, .1), (.5, .12), (.86, .36), (.98, .78), (.82, 1.2), (.46, 1.46), (.32, 1.6), (.31, 1.8), (.45, 1.88), (.45, 1.96)]
    _, _, p = bottle(prof, glass("#E8B080", body=.08), liquid("#5A0A00", "#F0500E", "#FFE86A", fill=.75, power=1.25), 1.25)
    sc = pbr("#5A4A48", "#120A0A", metal=.5, rough=.35, bump=.7, scale=9, vor=True, contrast=(.02, .14), rim=.4)
    lathe(catmull([(.62, -.05), (.7, .0), (.6, .16), (.3, .22)], 5), sc)
    for i in range(6):
        a = F + 2 * math.pi * (i + .5) / 6
        c, s = math.cos(a), math.sin(a)
        q = [(c * .5, s * .5, .05), (c * .96, s * .96, .28), (c * 1.09, s * 1.09, .72), (c * 1.0, s * 1.0, 1.04)]
        tube(q, [.16, .15, .12, .10], sc)
        tube([q[3], (c * .97, s * .97, 1.16), (c * .86, s * .86, 1.36)], [.105, .08, .004], m_bone("#D8C8A0"))
    lathe(catmull([(.36, 1.46), (.42, 1.54), (.40, 1.78), (.52, 1.86, 1), (.52, 1.98, 1), (.42, 2.0)], 4), sc)
    bo = m_bone("#C8B48A")
    for s in (-1, 1):
        tube([(s * .36, -.08, 1.68), (s * .82, -.12, 1.72), (s * 1.10, -.1, 2.05), (s * 1.02, -.06, 2.5)], [.17, .15, .10, .008], bo)
    fire((0, 0, 1.9), 1.35, .42, lean=.12)
    fire((-.24, -.12, 1.9), .85, .24, lean=-.22)
    fire((.26, -.12, 1.9), .75, .22, lean=.28, tw=.8)


@icon("strange_embers")
def embers():      # squat iron brazier-lantern with live coals behind glass
    prof = [(0, .1), (.80, .1), (.96, .24), (1.0, .6), (.92, 1.0), (.64, 1.24), (.52, 1.3)]
    p = catmull(prof, 6)
    lathe(p, glass("#E8A070", body=.05, edge=.5), 72)
    ir = pbr("#6A5E58", "#1A1412", metal=.8, rough=.42, bump=.6, scale=7, rim=.4)
    lathe([(0, 0), (.95, 0), (1.05, .06), (1.05, .2), (.92, .25), (0, .25)], ir)
    g, done = lib.mat("coal")
    no = g("TexNoise", Vector=g("TexCoord").outputs["Object"], Scale=2.0, Detail=4.0)
    col = g.ramp(no, [(.40, "#180A08"), (.48, "#8A1A04"), (.55, "#FF6A14"), (.66, "#FFE07A")])
    coal = done(g("Emission", Color=col, Strength=1.35))
    for i in range(34):
        a = R.uniform(0, 6.28)
        r = .78 * math.sqrt(R.random())
        rock((r * math.cos(a), r * math.sin(a), .32 + (.8 - r) * .55 * R.random()), R.uniform(.16, .26), coal)
    lathe([(0, .27), (.85, .27)], glow("#FF5A0A", 1.2), 40)
    for x, h in ((-.36, .5), (0, .72), (.36, .46)):
        fire((x, -.2, .55), h, .17, lean=x * .2)
    for i in range(8):
        a = F + 2 * math.pi * (i + .5) / 8
        rib(p, a, .2, 1.27, ir, .06, .03)
    band(1.0, 1.0, .58, .68, .05, ir)
    lathe(catmull([(.62, 1.22), (.74, 1.26, 1), (.72, 1.36), (.46, 1.52), (.24, 1.60), (.20, 1.74), (.28, 1.8, 1), (.1, 1.9), (0, 1.92)], 5), ir)
    at(ring(.24, .055, 0, ir, seg=40), (0, 0, 2.12), (math.pi / 2, 0, .3))
    for s in (-1, 1):
        aim(ring(.2, .05, 0, ir, seg=36), (s * 1.18, 0, .82), (0, -1, 0))
    em = glow("#FF8A1E", 1.6, "#FFF0B0")
    for x, z, r in ((-.95, 1.5, .045), (.85, 1.62, .05), (-.55, 1.85, .035), (1.1, 1.3, .03), (.5, 2.0, .035)):
        ball((x, -.3, z), r, em, sub=1)


@icon("strange_stoneskin")
def stoneskin():      # bottle grown over with cracked rock, light in the cracks
    prof = [(0, 0), (.80, 0), (.98, .3), (.96, .85), (.70, 1.3), (.36, 1.55), (.32, 1.75), (.32, 1.92), (.44, 1.97), (.44, 2.07)]
    p = catmull(prof, 5)
    lathe(p, glow("#8A3E0C", .9, "#F09A3A"), 48)
    st = pbr("#B4ACA0", "#4E4842", rough=.9, bump=.8, scale=4, rim=.35)
    s2 = pbr("#8E867C", "#36302C", rough=.9, bump=.8, scale=4, rim=.35)
    # fitted stone plates
    for j, (z, n, r) in enumerate(((.14, 9, .29), (.46, 10, .30), (.80, 10, .30), (1.12, 8, .28), (1.38, 6, .23), (1.62, 6, .18), (1.86, 6, .19))):
        for i in range(n):
            a = 2 * math.pi * (i + .5 * (j % 2) + R.uniform(-.1, .1)) / n
            x, y, zz = body_xy(p, z + R.uniform(-.03, .03), a, -.02)
            o = rock((0, 0, 0), 1, R.choice((st, st, s2)), rough=.2)
            o.matrix_world = Matrix.Translation((x, y, zz)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((r * .66, r * 1.22 * R.uniform(.9, 1.1), r * R.uniform(.78, .92), 1)) @ o.matrix_world
    for i in range(7):
        a = F + R.uniform(-1.5, 1.5)
        rock((1.08 * math.cos(a), 1.08 * math.sin(a), .02), R.uniform(.09, .17), s2)
    rock((0, 0, 2.2), .32, st, (1.1, 1, .75), .15)


@icon("strange_wyvern")
def wyvern():      # retort with a long curved beak venting green fume, wyvern fang charm
    prof = [(0, 0), (.45, 0), (.84, .22), (.98, .66), (.82, 1.1), (.46, 1.36), (.36, 1.46)]
    gl = glass("#D0F0A0", body=.12)
    _, _, p = bottle(prof, gl, liquid("#0E2404", "#5E9A14", "#E0FF6A", fill=.65, power=1.15), .95)
    path = [(0, 0, 1.36), (-.02, 0, 1.75), (.22, 0, 2.08), (.62, 0, 2.1), (.98, 0, 1.82), (1.22, 0, 1.45)]
    tube(path, [.38, .33, .29, .23, .17, .13], gl)
    tube([(x, y + .01, z) for x, y, z in path], [.24, .2, .17, .13, .09, .07], soft("#C8F05A", "#4A7A14", alpha=.9, power=.6))
    br = pbr("#7A8A5A", "#1E2610", metal=.75, rough=.35, bump=.4)
    ring(.40, .075, 1.42, br)
    aim(ring(.15, .045, 0, br, seg=40), (1.21, 0, 1.47), (.5, 0, -.8))
    lathe(catmull([(.66, -.12), (.72, -.06, 1), (.62, .04), (.5, .1)], 4), br)
    fume([(1.24, 1.36), (1.4, 1.0), (1.25, .6), (1.42, .3), (1.1, .1), (.7, .02)], (.16, .27, .36, .40, .36, .2), "#D8FF6A", "#2E5A0C", -.95, 5)
    sc = pbr("#6A8A3A", "#1A2A0A", rough=.4, bump=.6, scale=8, vor=True, contrast=(.02, .14), rim=.4)
    wing = [[(0, 0), (-.18, .55), (-.75, .95), (-.72, .50), (-.98, .42), (-.72, .12), (-.86, -.12), (-.45, -.12)]]
    emblem(wing, sc, .02, .02, (-.30, .12, 1.46), 1.05)
    for e in ((-.75, .95), (-.98, .42), (-.86, -.12)):
        tube([(-.30, .05, 1.46), (-.30 + e[0] * 1.05, .05, 1.46 + e[1] * 1.05)], [.06, .02], m_bone("#A8A070"))
    tube([(-.1, -.42, 1.42), (-.16, -.84, 1.15), (-.14, -1.0, .98)], .025, m_leather())
    tube([(-.14, -1.02, 1.0), (-.10, -1.06, .72), (-.0, -1.04, .42)], [.13, .10, .004], m_bone("#F0E4C4"))
    ring_ = aim(ring(.13, .04, 0, br, seg=32), (-.14, -1.02, .97), (0, 0, 1))
    del ring_


@icon("strange_frostbreath")
def frostbreath():      # frosted ball flask, icicles, a cold breath curling from the neck
    fr = glass("#D8F2FF", body=.15, frost=.9)
    prof = [(0, 0), (.55, 0, 1), (.62, .05), (.93, .40), (1.0, .80), (.84, 1.22), (.42, 1.48), (.32, 1.60), (.31, 1.78), (.44, 1.84), (.44, 1.92)]
    _, _, p = bottle(prof, fr, liquid("#1A5A8A", "#7CCCF4", "#FFFFFF", fill=.6, power=1.0), 1.22)
    ic = pbr("#E8FAFF", "#7ABCE8", rough=.12, bump=.15, scale=3, emit="#A8E0FF", estr=.25, rim=.6)
    for i in range(20):
        a = 2 * math.pi * i / 20
        q = body_xy(p, 1.86, a, .02)
        L = R.uniform(.22, .62)
        tube([q, (q[0] * 1.06, q[1] * 1.06, q[2] - L * .5), (q[0] * 1.06, q[1] * 1.06, q[2] - L)], [.085, .06, .004], ic)
    for i in range(16):
        a = F + R.uniform(-1.8, 1.8)
        q = body_xy(p, .30, a, .03)
        tube([q, (q[0] * .97, q[1] * .97, .1), (q[0] * .96, q[1] * .96, -.12 - R.random() * .15)], [.08, .06, .004], ic)
    fume([(0, 1.85), (.06, 2.12), (.42, 2.38), (.85, 2.42), (1.25, 2.25)], (.26, .30, .36, .36, .24), "#FFFFFF", "#5A9CC8", -.1, 2, 1.4)
    fume([(0, 1.95), (-.28, 2.3), (-.15, 2.65), (.2, 2.75)], (.22, .28, .28, .2), "#F4FCFF", "#6AA8D0", .1, 6, 1.4)
    fl = pbr("#FFFFFF", "#C8ECFF", rough=.3, bump=0, emit="#E8F8FF", estr=.5)
    for i in range(6):
        a = math.pi * i / 3 + math.pi / 2
        c, s = math.cos(a), math.sin(a)
        P = lambda r, t=0: (r * c - t * s, -1.06, .74 + r * s + t * c)
        tube([P(0), P(.44)], .035, fl, smooth=False)
        for r in (.2, .32):
            for t in (-1, 1):
                tube([P(r), P(r + .11, t * .11)], .026, fl, smooth=False)


@icon("strange_feathers")
def feathers():      # slate phial with a fan of harpy plumes and talon feet
    prof = [(0, .16), (.35, .16), (.68, .36), (.80, .78), (.66, 1.18), (.36, 1.42), (.27, 1.56), (.26, 1.76), (.36, 1.81), (.36, 1.89), (.27, 1.9)]
    _, _, p = bottle(prof, glass("#B8C8E0"), liquid("#141E3A", "#5470A8", "#DCE8FF", fill=.65, power=1.1), 1.2)
    a_ = pbr("#8AA0C8", "#26304A", rough=.5, bump=.4, stretch=(1, 1, .3), rim=.45)
    b_ = pbr("#E8DCC8", "#6A5A50", rough=.5, bump=.4, stretch=(1, 1, .3), rim=.4)
    c_ = pbr("#4A5878", "#121828", rough=.5, bump=.4, stretch=(1, 1, .3), rim=.5)
    sh = m_bone()
    for i, t in enumerate(np.linspace(-1.05, 1.05, 7)):
        L = 1.75 - abs(t) * .35
        m = (c_, a_, b_)[(0, 1, 2, 1, 2, 1, 0)[i]] if i != 3 else b_
        d = (math.sin(t), .12, math.cos(t))
        show(leaf(m, L, .46, -.12, .12, "feather"), (t * .12, .10 + abs(i - 3) * .03, 1.42), d)
        show(tube([(0, 0, 0), (0, -.02, L * .5), (0, -.12 * L * .8 - .02, L * .9)], [.03, .022, .006], sh), (t * .12, .07 + abs(i - 3) * .03, 1.42), d)
        if m is not b_:
            continue
    br = m_bronze()
    twine(1.60, .31, 4, .05, m_leather("#5A3420"), tail=False)
    lathe(catmull([(.26, 1.86), (.33, 1.92, 1), (.30, 2.02), (.1, 2.14), (0, 2.16)], 4), br)
    for i in range(4):
        a = F + 2 * math.pi * (i + .5) / 4
        c, s = math.cos(a), math.sin(a)
        tube([(c * .62, s * .62, .5), (c * .74, s * .74, .26), (c * .82, s * .82, .06), (c * 1.02, s * 1.02, -.06)], [.03, .08, .08, .006], br)
    ring(.70, .055, .42, br)
    tube([(.16, -.34, 1.55), (.34, -.62, 1.28), (.38, -.76, 1.05)], .025, m_leather())
    show(leaf(c_, .6, .24, .05, .1, "feather"), (.38, -.80, 1.08), (.12, -.1, -1))
    show(leaf(a_, .5, .22, .05, .1, "feather"), (.36, -.84, 1.08), (-.45, -.1, -1))


@icon("strange_rime")
def rime():      # bottle grown out of a cluster of ice crystals, little mirrors round it
    n = 6
    prof = [(0, 0), (.50, 0), (.72, .5), (.66, 1.35), (.30, 1.78), (.26, 2.0), (.36, 2.05), (.36, 2.13)]
    _, _, p = bottle(prof, glass("#C0F0FF", frost=.35), liquid("#063A5A", "#28B4E0", "#E8FFFF", fill=.6, power=1.1), 1.3, seg=n, smooth=False, rot=F + math.pi / 6, k=0)
    g, done = lib.mat("ice")
    d = g("VectorMath", {"operation": "DOT_PRODUCT"}, i0=g("NewGeometry").outputs["Normal"], i1=(-.6, -.35, .7))
    wn = g("TexWhiteNoise", {"noise_dimensions": "3D"}, Vector=g("NewGeometry").outputs["True Normal"])
    k = g.m("ADD", g.m("MULTIPLY", d.outputs["Value"], .5), g.m("MULTIPLY", wn.outputs[0], .42))
    em = g("Emission", Color=g.ramp(k, [(0, "#0E4468"), (.25, "#3A9CCC"), (.52, "#A0E8FF"), (.8, "#FFFFFF")]), Strength=.95)
    ic = done(g.shade(g.m("MULTIPLY", g("Fresnel", IOR=1.5), 1.0, clamp=True), em, g("BsdfGlossy", Color=(.9, 1, 1, 1), Roughness=.05)))
    for x, y, dx, L, r in ((-.55, .25, -.55, 1.75, .24), (.55, .25, .5, 1.95, .25), (-.65, -.25, -.85, 1.15, .20), (.68, -.25, .85, 1.2, .20), (-.35, -.6, -.35, .82, .19),
                           (.32, -.62, .32, .72, .18), (0, -.72, .02, .52, .16), (-.85, -.1, -1.3, .75, .15), (.88, -.1, 1.3, .7, .15), (-.15, .4, -.2, 2.1, .2)):
        crystal((x * .8, y, -.08), (dx * .8, -.05, 1), L, r, ic, 6, .3)
    crystal((0, 0, 2.08), (0, 0, 1), .62, .24, ic, 6, .55)
    band(.33, .31, 1.74, 1.94, .05, m_silver())


@icon("strange_runes")
def runes():      # stone tablet bottle, carved runes burning blue
    s = sup(7, .62, math.pi / 4)
    st = pbr("#6E7688", "#262A36", rough=.8, bump=.8, scale=4, rim=.35)

    def sec(a, z):
        c, d = math.cos(a), math.sin(a)
        k = (abs(c) ** 7 + abs(d) ** 7) ** (-1 / 7)
        return k, k * .5
    lathe(catmull([(0, 0), (.80, 0, 1), (.86, .08), (.86, 1.55), (.78, 1.72), (.40, 1.80), (.30, 1.88)], 5), st, 96, sec)
    del s
    bl = glow("#1E6AF0", 1.4, "#7CC4FF")
    gl = soft("#3A8CFF", alpha=.35, power=1.5, lit=False, noise=0)
    # three big rune staves
    R1 = [[(-.12, -.5), (-.12, .5)], [(-.12, .48), (.16, .22), (-.12, 0)], [(-.12, 0), (.18, -.5)]]
    R2 = [[(0, -.5), (0, .5)], [(-.22, .28), (0, .5), (.22, .28)], [(-.2, -.05), (.2, -.28)]]
    R3 = [[(-.14, -.5), (-.14, .5)], [(-.14, .5), (.18, .2)], [(-.14, .15), (.18, -.15)]]
    for x, ru in ((-.52, R1), (0, R2), (.52, R3)):
        for ln in ru:
            tube([(x + q * .95, -.46, .88 + w * .95) for q, w in ln], .052, bl, res=2, smooth=False)
    del gl
    for z in (.16, 1.58):
        tube([(-.74, -.45, z), (.74, -.45, z)], .025, bl, smooth=False)
    ir = m_silver()
    band(.40, .32, 1.76, 1.90, .05, ir)
    _, _, p = bottle([(.30, 1.88), (.27, 1.98), (.27, 2.16), (.38, 2.2), (.38, 2.28), (.28, 2.3)], glass("#B8D0F0"))
    cork(2.24, .27, .36)
    for x, z, ru, k in ((-1.12, 1.95, R3, .52), (1.12, 1.75, R1, .56), (.72, 2.45, R2, .46)):
        for ln in ru:
            tube([(x + q * k, -.2, z + w * k) for q, w in ln], .032, bl, res=2, smooth=False)


@icon("hrimvald_seal", turn=0)
def seal():      # rimed scroll closed by a great seal of ice
    pa = pbr("#E8DCC0", "#8C7C64", rough=.8, bump=.4, scale=3, stretch=(1, 1, 1), contrast=(.3, .6), rim=.35)
    dk = pbr("#5A4C3A", "#1C140C", rough=.9, bump=.3)
    ic = pbr("#E8FAFF", "#6AB4E4", rough=.12, bump=.2, scale=3, emit="#9CDCFF", estr=.22, rim=.6)
    fr = pbr("#F8FDFF", "#B8E0F4", rough=.9, bump=.8, scale=8, emit="#C8ECFF", estr=.15)
    n0 = set(D.objects)
    from mathutils import noise
    N, L = 150, 1.25      # spiral roll along X
    v, f = [], []
    for i in range(N + 1):
        t = i / N
        a = t * 2 * math.pi * 3.6
        r = .12 + .44 * t
        for j in range(15):
            q = j / 14 * 2 - 1
            e = L + .06 * noise.noise(Vector((a * .9, q * 3, 1))) - .10 * (1 - t)
            v.append((q * e, r * math.cos(a), r * math.sin(a)))
    for i in range(N):
        for j in range(14):
            k = i * 15 + j
            f.append((k, k + 1, k + 16, k + 15))
    me = D.meshes.new("roll")
    me.from_pydata(v, [], f)
    link("roll", me, pa)
    rb = pbr("#2A5A9A", "#0C1E40", rough=.5, bump=.3, rim=.4)
    aim(lathe([(.585, -.17), (.60, -.19), (.60, .19), (.585, .17)], rb, 60), (0, 0, 0), (1, 0, 0))
    for s in (-1, 1):
        emblem([[(-.13, 0), (.13, 0), (.17, -.62), (.02, -.5), (-.15, -.66)]], rb, .012, .008, (s * .22, -.66, -.38), rot=(0, s * -.28, 0))
        for i in range(15):     # rime on the ends and along the top
            a = R.uniform(0, 6.28)
            x = s * (L - R.uniform(-.06, .5) ** 1)
            ball((x, .57 * math.cos(a), .57 * math.sin(a)), R.uniform(.05, .13), fr, (1.3, 1, .7), sub=2, bumpy=.35)
        for i in range(5):
            crystal((s * (L - .1 - i * .12), -.25 + .1 * i, .48), (s * (.5 - .22 * i), -.3 + .1 * i, 1), R.uniform(.3, .55), .085, ic)
        for i in range(6):
            x = s * (L - .08 - i * .12)
            tube([(x, -.35, -.42), (x, -.36, -.62), (x, -.36, -.72 - R.random() * .3)], [.07, .05, .004], ic)
    # the seal
    def blot(a, z):
        k = 1 + .07 * math.sin(a * 5 + 1) + .05 * math.sin(a * 9)
        return k, k
    aim(lathe(catmull([(0, 0), (.62, 0), (.68, .08), (.62, .17), (.50, .18, 1), (.47, .12, 1), (0, .12)], 4), ic, 72, blot), (0, -.60, .02), (0, -1, .12))
    w = pbr("#1E5A9C", "#0A2A58", rough=.25, bump=.1, emit="#2A7AD0", estr=.3)
    aim(lathe([(0, 0), (.47, 0)], w, 48), (0, -.735, .035), (0, -1, .12))
    for i in range(6):
        a = math.pi * i / 3 + math.pi / 2
        c, s = math.cos(a), math.sin(a)
        P = lambda r, t=0: (r * c - t * s, -.76 - .12 * (r * s + t * c), .035 + r * s + t * c)
        tube([P(0), P(.38)], .035, fr, smooth=False)
        for t in (-1, 1):
            tube([P(.2), P(.31, t * .12)], .028, fr, smooth=False)
    for o in set(D.objects) - n0:
        at(o, (0, 0, 1.2), (0, -.42, .62))


def main():
    a = sys.argv[1:]
    out = "/tmp/ikony/mikstury"
    if "--out" in a:
        i = a.index("--out")
        out = a[i + 1]
        del a[i:i + 2]
    names = a or list(ICONS)
    raw = os.path.join(out, "raw")
    os.makedirs(raw, exist_ok=True)
    for n in names:
        t = time.time()
        reset(sum(map(ord, n)))
        ICONS[n]()
        v = VIEW[n]
        r = os.path.join(raw, n + ".png")
        t1 = time.time()
        render(r, **{k: x for k, x in v.items() if k in ("tilt", "turn", "roll")})
        d = os.path.join(out, "tylko_2d", "zwoje" if n == "hrimvald_seal" else "mikstury")
        os.makedirs(d, exist_ok=True)
        finish(r, os.path.join(d, n + ".png"), **{k: x for k, x in v.items() if k in ("fill", "bright", "sat")})
        print(f"## {n} build {t1 - t:.1f}s render {time.time() - t1:.1f}s", flush=True)


if __name__ == "__main__":
    main()
