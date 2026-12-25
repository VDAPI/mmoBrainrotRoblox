"""Tier 70, the Burnt Wastes: everything leaps and curls like a fire. Charred bronze and black iron are cut into licking tongues, the blades burn
from a dark red heart to yellow edges. Spur of the ornaments: a tongue of flame with a smaller one parting from it."""
import math

from geo import *
from mats import *

TIER = 70
MATS = {
    "czern": metal("#33241c", lo="#0c0605", wear="#a87650", edge="#94633f", engrave=0.12, scale=0.7, hammer=0.45, rough=0.46),
    "braz": metal("#5e402c", lo="#190d08", wear="#cf9c6a", edge="#b07c50", engrave=0.1, scale=0.6, hammer=0.5, rough=0.42),
    "stal": metal("#8d827a", lo="#2e211d", wear="#f1dfcb", edge="#fff2dc", hammer=0.35, rough=0.3),
    "zloto": metal("#e2901c", lo="#7a2c06", wear="#ffe59c", edge="#fff0b4", engrave=0.15, scale=0.5, hammer=0.3, rough=0.26),
    "plomien": bone("#d42c02", lo="#7d1202", wear="#ffb24a", cracks=0.0, tip="#ff9a1e", rough=0.62),
    "lawa": gem("#5e1205", lo="#1a0705", core="#f2560c", veins=0.85, scale=1.0, rough=0.55),
    "zar": gem("#ff6410", lo="#c02205", core="#ffd65e", veins=0.5, scale=0.8, rough=0.2),
    "kula": gem("#ee4c0a", lo="#5e0c03", core="#ffd45c", veins=1.0, scale=0.55, rough=0.1),
    "zuzel": stone("#33231c", lo="#0e0706", wear="#80593f", cracks=0.95, glow="#ff5c12", rough=0.7),
    "wegiel": stone("#2a1c18", lo="#0c0606", wear="#7a5038", cracks=0.3, rough=0.75),
    "skora": leather("#422619", lo="#120906", wear="#86583a", wrap=0.12),
    "hebel": leather("#4d2a1a", lo="#170a06", wear="#92603c", grain=0.25),
    "kartki": paper("#c79a5c", lo="#75491f"),
    "ciecwa": leather("#74341a", lo="#3a1409", grain=0.1),
}
for _k, _d in dict(lawa=1.15, plomien=0.75, zuzel=0.6, wegiel=0.6, skora=0.7, hebel=0.5, czern=0.8, braz=0.8, kula=1.2, zar=0.9).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ fire: the shapes everything is made of

def lick(x=0.0, y=0.0, l=1.0, w=0.2, a=0.0, b=0.35, n=8):
    """Polygon of one tongue of flame rooted at (x, y): l long, w wide at its belly, leaning a degrees from +Y towards +X; it sways
    away and its tip curls back towards +X (b < 0: towards -X)."""
    P = curve([(0, 0), (-0.3 * b * l, 0.34 * l), (-0.06 * b * l, 0.7 * l), (0.55 * b * l, l)], n)
    W = np.interp(np.linspace(0, 1, n), [0, 0.22, 0.45, 0.7, 0.88, 1], [0.82, 1.0, 0.86, 0.46, 0.18, 0.004]) * w
    return affinity.translate(affinity.rotate(tooth(P, list(W)), -a, origin=(0, 0)), x, y)


def blaze(*licks):
    return unary_union([q if hasattr(q, "area") else lick(*q) for q in licks]).simplify(0.004)


def path(*parts):
    """An outline from smoothed stretches: each a list of points; two points stay straight."""
    out = []
    for p in parts:
        q = [(a[0], a[1]) for a in (curve(p, 3 * len(p) - 2) if len(p) > 2 else p)]
        out += q if not out or math.dist(out[-1], q[0]) > 1e-6 else q[1:]
    return poly(out if math.dist(out[0], out[-1]) > 1e-6 else out[:-1])


def fire(shape, t, bevel=0.05, mat="lawa", edge="plomien", **kw):
    """A flat piece that burns towards its rim."""
    return plate(shape, t, mat, bevel=bevel, edge=edge, **kw)


def inlay(shape, t, z, mat="zar"):
    """The same picture lying on both faces of something +-z thick."""
    m = plate(shape, t, mat, bevel=0, back=False).move(0, 0, z)
    return m, m.copy().scale(1, 1, -1)


@shared
def tongue(l, r, b=0.35, mat="plomien", flat=0.55, n=7, sides=4, tip=None):
    """A tongue of flame in the round, along +Y from the origin, its tip curling towards +X; `tip` = material of the upper half."""
    P = curve([(0, 0, 0), (-0.3 * b * l, 0.34 * l, 0), (-0.06 * b * l, 0.7 * l, 0), (0.55 * b * l, l, 0)], n)
    m = sweep(P, lambda t: float(np.interp(t, [0, 0.25, 0.5, 0.75, 0.999, 1], [0.7, 1, 0.82, 0.45, 0.06, 0])) * r, mat, sides=sides, flat=flat, up=(0, 0, 1),
              e=lambda t: min(1, 1.08 - 0.78 * t))
    return m.paint(tip, lambda p: p[1] > 0.52 * l) if tip else m


@shared
def claw(l, r, bend=0.5, mat="braz", sides=6, n=6):
    """A dark horn along +Y hooked towards +X."""
    return horn([(0, 0, 0), (-bend * l * 0.2, l * 0.42, 0), (0, l * 0.78, 0), (bend * l * 0.6, l, 0)], r, mat, n=n, sides=sides, power=0.75)


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 5), r, mat, sides=10, caps=(False, False))


def haft(r, *parts, sides=9):
    """A haft of stretches [(from, to, material), ...]; leather lies a little proud of the rest."""
    return join(*[sweep(line((0, a, 0), (0, b, 0), 3), r + (0.012 if m in ("skora", "hebel") else 0), m, sides=sides, caps=(False, False)) for a, b, m in parts])


@shared
def _collar(r, h, mat):
    return turned([(r * 0.92, -h), (r + 0.035, -h * 0.7), (r + 0.02, -h * 0.1), (r + 0.05, h * 0.35), (r + 0.035, h * 0.9), (r * 0.92, h)], mat, sides=9, e=0.8)


def collar(y, r=0.1, h=0.05, mat="braz"):
    return _collar(r, h, mat).move(0, y, 0)


@shared
def _calyx(r, l, n, lean, mat, tip):
    t = tongue(l, l * 0.17, 0.5, mat, flat=0.5, n=6, tip=tip)
    return ring(t.turn(z=-lean).move(r, 0, 0), n)


def calyx(y, r=0.1, l=0.3, n=4, lean=22, mat="braz", start=0, tip=None):
    """A ring of flame tongues licking up a haft."""
    return _calyx(r, l, n, lean, mat, tip).turn(y=start).move(0, y, 0)


@shared
def pommel(s=1.0, mat="braz"):
    """The foot of most hafts: an ember with a point, held by four tongues that lick downwards. From the origin down, 0.3 s long."""
    e = turned([(0.05, 0.02), (0.095, -0.07), (0.085, -0.15), (0, -0.3)], "zar", sides=6, smooth=False, e=0.6)
    cup = turned([(0.1, 0.06), (0.135, 0.03), (0.12, -0.02), (0.13, -0.05), (0.09, -0.07)], mat, sides=8, e=0.8)
    arm = horn([(0.1, 0.0, 0), (0.155, -0.08, 0), (0.12, -0.18, 0), (0.17, -0.27, 0)], 0.045, mat, sides=5, n=6)
    return join(e, cup, ring(arm, 4)).scale(s)


@shared
def glyph(i):
    """A rune of fire one stud tall on the XY plane."""
    if i % 3 == 0:  # an eye of fire with a tail
        q = poly([(0, 0.5), (0.2, 0.14), (0, -0.2), (-0.2, 0.14)]).difference(poly([(0, 0.26), (0.08, 0.13), (0, 0.0), (-0.08, 0.13)])).union(poly([(-0.05, -0.12), (0.05, -0.12), (0, -0.55)]))
    elif i % 3 == 1:  # a flame between two sparks
        q = unary_union([lick(0, -0.45, 0.95, 0.26, 0, 0.25, 6), poly([(0.26, 0.08), (0.32, -0.08), (0.26, -0.26), (0.2, -0.08)]), poly([(-0.26, 0.08), (-0.2, -0.08), (-0.26, -0.26), (-0.32, -0.08)])])
    else:  # two arrowheads, one over the other
        c = poly([(0, 0.5), (0.24, 0.05), (0.2, -0.08), (0, 0.24), (-0.2, -0.08), (-0.24, 0.05)])
        q = unary_union([c, affinity.translate(c, 0, -0.38)])
    return plate(q, 0.02, "zar", bevel=0, back=False)


def runes(places, z, k=0):
    m = join(*[glyph(i + k).scale(h, h, 0.5).move(x, y, z) for i, (x, y, h) in enumerate(places)])
    return join(m, join(*[glyph(i + k).scale(h, h, 0.5).turn(y=180).move(x, y, -z) for i, (x, y, h) in enumerate(places)]))


@shared
def ember(w, h, d=0.05, mat="braz"):
    """A lozenge of fire in a pointed setting on the XY plane, looking at +Z."""
    a = poly([(0, h), (w, 0), (0, -h), (-w, 0)])
    return join(plate(a.buffer(0.03, join_style=2), d, mat, bevel=0.022, sharp=False, rim=d * 0.4, back=False),
                turned([(1.0, 0), (0.7, 0.6), (0, 1.0)], "zar", sides=4, smooth=False, e=0.6).turn(x=90).scale(w * 0.92, h * 0.92, d * 0.5).move(0, 0, d))


def embers(w, h, x, y, z, d=0.04):
    return join(ember(w, h, d).move(x, y, z), ember(w, h, d).turn(y=180).move(x, y, -z))


def coil(a, b, r, turns, mat="braz", w=0.028, start=0.0):
    """A vine of metal climbing a haft."""
    return sweep(spiral(a, b, r, turns, max(8, int(abs(turns) * 8)), start), lambda t: w * (1 - 0.5 * abs(2 * t - 1) ** 3), mat, sides=5)


def shrink(m, k):
    """Charts of a piece built big and scaled by k."""
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m


# ------------------------------------------------------------------------------------------------ one hand

def sword1h():
    # a broad blade that sways like a candle flame; three tongues part from its back
    body = path([(0.13, 0.5), (0.185, 0.95), (0.13, 1.4), (0.2, 1.95), (0.15, 2.45), (0.07, 2.78), (0.09, 3.04)], [(0.09, 3.04), (-0.05, 2.78), (-0.15, 2.4), (-0.12, 1.95), (-0.18, 1.5), (-0.13, 1.0), (-0.13, 0.5)])
    b = blaze(body, (-0.04, 0.72, 0.86, 0.24, -17, -0.5), (-0.04, 1.36, 0.8, 0.22, -15, -0.5), (-0.03, 1.98, 0.68, 0.19, -12, -0.5), (0.05, 1.0, 0.7, 0.2, 14, 0.5), (0.06, 1.72, 0.62, 0.18, 11, 0.5))
    heart = path([(0.03, 0.72), (0.075, 1.0), (0.02, 1.42), (0.08, 1.95), (0.05, 2.35), (0.06, 2.62)], [(0.06, 2.62), (-0.03, 2.35), (-0.02, 1.95), (-0.075, 1.45), (-0.02, 1.0), (-0.03, 0.72)])
    arm = path([(0.0, 0.52), (0.2, 0.5), (0.4, 0.5), (0.5, 0.62), (0.44, 0.84)], [(0.44, 0.84), (0.62, 0.68), (0.64, 0.46), (0.5, 0.32)], [(0.5, 0.32), (0.56, 0.14)], [(0.56, 0.14), (0.38, 0.28), (0.2, 0.32), (0.0, 0.3)])
    return join(
        grip(-0.34, 0.34, 0.095), pommel(1.0).move(0, -0.33, 0), collar(-0.31), collar(0.3),
        mirror(plate(arm, 0.075, "czern", bevel=0.04, edge="braz", sharp=False, rim=0.025)),
        plate(blaze((0, 0.3, 0.72, 0.3, 0, 0.12), (0.06, 0.34, 0.42, 0.16, 26, 0.4), (-0.06, 0.34, 0.42, 0.16, -26, -0.4)), 0.1, "czern", bevel=0.05, edge="braz", sharp=False, rim=0.04),
        embers(0.05, 0.1, 0, 0.46, 0.095),
        fire(b, 0.055, 0.06, "lawa").warp(lambda V: V * np.stack([V[:, 0] * 0 + 1, V[:, 0] * 0 + 1, 1.1 - 0.17 * V[:, 1]], 1)),
        *inlay(heart, 0.008, 0.043, "czern"), runes([(0.0 + 0.03 * math.sin(3.4 * y), y, 0.17) for y in (1.02, 1.27, 1.52, 1.77, 2.02)], 0.05),
    )


def saber_stations():
    st = []
    for i in range(15):
        s = i / 14
        c = 0.0 + 0.5 * math.sin(2.35 * s) - 0.5 * s ** 2.2
        w = 0.1 + 0.075 * math.sin(min(1, s / 0.72) * math.pi / 2) ** 2 if s < 0.74 else 0.175 * (1 - ((s - 0.74) / 0.26) ** 1.6)
        st.append((0.42 + 2.55 * s, c - w, c + w, 0.052 * (1 - 0.55 * s)))
    return st


def saber1h():
    st = saber_stations()
    ys = [q[0] for q in st]
    back = lambda y: float(np.interp(y, ys, [q[1] for q in st]))
    # the whole back of the blade is on fire
    licks = blaze(*[(back(y) + 0.1, y, l, 0.24, a, b) for y, l, a, b in ((0.7, 0.66, -8, -0.6), (1.08, 0.7, -14, -0.6), (1.48, 0.7, -20, -0.6), (1.86, 0.64, -27, -0.6), (2.2, 0.54, -34, -0.6))])
    bow_ = curve([(0.06, 0.38, 0), (0.36, 0.3, 0), (0.48, 0.0, 0), (0.36, -0.28, 0), (0.06, -0.38, 0)], 11)
    pan = poly([(q[1] + 0.05, q[0]) for q in st[1:13]] + [(q[2] - 0.15, q[0]) for q in st[1:13][::-1]])
    return join(
        grip(-0.34, 0.32), collar(-0.32),
        # a horn bent into a knuckle bow
        sweep(bow_, [0.04, 0.05, 0.07, 0.085, 0.07, 0.05], "braz", sides=8, e=0.9),
        *[torus(r, 0.02, "czern", axis="y", n=9, sides=4).point(bow_[i + 1] - bow_[i - 1], bow_[i]) for i, r in ((3, 0.07), (7, 0.07))],
        turned([(0.1, 0.06), (0.14, 0.0), (0.12, -0.06), (0.05, -0.1), (0, -0.1)], "czern", at=(0, -0.34, 0), sides=8),
        claw(0.24, 0.055, 0.7).turn(z=-155).move(0.04, -0.36, 0), claw(0.22, 0.05, -0.7).turn(z=140).move(-0.06, -0.32, 0),
        plate(blaze((0, 0.28, 0.62, 0.26, 6, 0.3), (-0.05, 0.34, 0.44, 0.15, -46, 0.7), (0.08, 0.34, 0.3, 0.13, 42, -0.5)), 0.1, "czern", bevel=0.045, edge="braz", sharp=False, rim=0.04),
        embers(0.045, 0.085, 0.0, 0.42, 0.095),
        blade(st, "lawa", edge="stal", single=True, bevel=0.55), fire(licks, 0.03, 0.05, "plomien"),
        *[q.warp(lambda V: np.stack([V[:, 0], V[:, 1], np.sign(V[:, 2]) * (np.abs(V[:, 2]) - 0.052 + np.interp(V[:, 1], ys, [w[3] for w in st]))], 1)) for q in inlay(pan, 0.01, 0.05, "czern")],
        runes([(back(y) + 0.13, y, 0.15) for y in (0.95, 1.2, 1.45, 1.7, 1.95)], 0.047, 1),
    )


def axe1h():
    y = 1.6
    # the upper horn leaps up as a flame, the beard hangs far down the haft
    out = path([(0.0, 0.2), (0.22, 0.2), (0.44, 0.34), (0.5, 0.52), (0.42, 0.76)], [(0.42, 0.76), (0.74, 0.52), (0.94, 0.1), (0.9, -0.36), (0.62, -0.72), (0.34, -0.9)],
               [(0.34, -0.9), (0.46, -0.6), (0.38, -0.3), (0.2, -0.17), (0.0, -0.16)])
    win = path([(0.2, 0.04), (0.42, 0.16), (0.58, 0.26)], [(0.58, 0.26), (0.68, 0.0), (0.62, -0.3)], [(0.62, -0.3), (0.5, -0.1), (0.2, 0.04)])
    return join(
        haft(0.095, (-0.32, 0.55, "skora"), (0.5, 1.18, "skora"), (1.1, 1.38, "zuzel")),
        pommel(1.05).move(0, -0.26, 0), collar(-0.24), collar(0.52), collar(1.16), calyx(1.18, 0.09, 0.26, 4, 14, start=45),
        turned([(0.1, 0), (0.15, 0.05), (0.13, 0.2), (0.17, 0.42), (0.14, 0.56), (0.08, 0.64), (0, 0.66)], "czern", at=(0, 1.32, 0), sides=8),
        fire(out, 0.062, 0.115, "czern").move(0.06, y, 0), *[q.move(0.06, y, 0) for q in inlay(win, 0.008, 0.06, "lawa")],
        runes([(0.6, y + 0.12, 0.17), (0.66, y - 0.06, 0.16), (0.63, y - 0.24, 0.14)], 0.07),
        plate(blaze((0.02, -0.14, 0.5, 0.2, 62, -0.5), (0.02, 0.02, 0.44, 0.18, 88, -0.5), (0.0, -0.2, 0.62, 0.26, 0, 0.1)), 0.105, "czern", bevel=0.045, edge="braz", sharp=False, rim=0.03).move(0.02, y, 0),
        # the beak: a great dark horn
        horn([(-0.06, y + 0.04, 0), (-0.28, y + 0.22, 0), (-0.54, y + 0.26, 0), (-0.78, y + 0.06, 0)], 0.135, "braz", n=9, sides=7),
        *[torus(r, 0.022, "czern", n=9, sides=4).turn(z=a).move(x, y + h, 0) for r, a, x, h in ((0.125, 48, -0.17, 0.14), (0.11, 66, -0.31, 0.23))],
        tongue(0.36, 0.1, 0.5).move(0.02, y + 0.2, 0),
    )


def mace1h():
    y, R = 1.7, 0.32
    # eight horns and every one bends upwards, as fire does
    low = horn([(R * 0.75, -0.12, 0), (R + 0.18, -0.16, 0), (R + 0.3, 0.02, 0), (R + 0.24, 0.2, 0)], 0.085, "braz", sides=6, n=6)
    top = horn([(R * 0.45, 0.2, 0), (R * 0.95, 0.32, 0), (R * 0.95, 0.52, 0), (R * 0.62, 0.66, 0)], 0.075, "braz", sides=6, n=6)
    return join(
        haft(0.092, (-0.32, 0.55, "skora"), (0.5, 1.0, "skora"), (0.95, 1.45, "zuzel")),
        pommel(1.15).move(0, -0.24, 0), collar(-0.22), collar(0.52), collar(0.98, h=0.06), collar(1.2),
        calyx(1.22, 0.1, 0.42, 5, 26, start=20),
        # a lump of coal, cracked by its own heat
        turned([(0.12, -R), (R * 0.82, -R * 0.62), (R, 0.02), (R * 0.74, R * 0.66), (0.08, R)], "zuzel", at=(0, y, 0), sides=7, smooth=False),
        ring(tongue(0.4, 0.085, 0.6).turn(z=-22).move(0.12, 0.16, 0), 5, start=36).move(0, y, 0),
        ring(low, 5).move(0, y, 0), ring(top, 4, start=30).move(0, y, 0),
        tongue(0.52, 0.11, 0.3).move(0, y + R * 0.7, 0),
    )


FLAIL = (0.5, 1.42, 0)


def flail1h():
    c, R = v3(*FLAIL), 0.34
    top = curve([(0, 0.98, 0), (0.0, 1.45, 0), (0.1, 1.86, 0), (0.32, 2.0, 0), (0.5, 1.88, 0), (0.5, 1.7, 0)], 16)
    # a whirl of fire: every tongue on the ball leans the same way round
    one = tongue(0.31, 0.085, 0.8, "braz", flat=0.8, n=6, sides=5, tip="plomien")
    spots = [(a * 60, 0) for a in range(6)] + [(a * 90 + 25, 46) for a in range(4)] + [(a * 90 + 60, -46) for a in range(4)] + [(0, -90)]

    def put(a, b):
        a, b = math.radians(a), math.radians(b)
        d = v3(math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)) if abs(b) < 1.5 else v3(0, 0, -1)
        side = unit(np.cross(v3(0, 0, 1), d)) if abs(d[2]) < 0.99 else v3(1, 0, 0)
        return lambda m: m.point(d, c + d * (R - 0.03), up=np.cross(side, d))
    bands = [torus(R + 0.004, 0.026, "czern", axis=x, n=18, sides=5, flat=1.0).turn(**{t: q}).move(*c) for x, t, q in (("y", "z", 24), ("x", "z", 24))]
    return join(
        haft(0.092, (-0.2, 0.5, "skora"), (0.45, 0.72, "zuzel")),
        pommel(1.0).move(0, -0.14, 0), collar(-0.12), collar(0.48),
        turned([(0.09, 0), (0.135, 0.03), (0.12, 0.1), (0.15, 0.16), (0.09, 0.26), (0, 0.3)], "czern", at=(0, 0.68, 0), sides=8), calyx(0.74, 0.1, 0.3, 4, 16, start=45),
        chain(top, "braz", link=0.15, r=0.028).paint("plomien", lambda p: p[0] > 0.26),
        ball(R, "lawa", at=tuple(c), sides=14, rings=9), *bands,
        copies(one, [put(*q) for q in spots]),
        turned([(0.08, 0), (0.05, 0.06), (0, 0.09)], "czern", at=tuple(c + v3(0, R - 0.02, 0)), sides=7),
    )


def scepter():
    y = 1.08
    # a tulip of fire: dark tongues outside, burning ones between them, an ember for a heart
    big = horn([(0.09, y, 0), (0.27, y + 0.16, 0), (0.3, y + 0.42, 0), (0.17, y + 0.62, 0), (0.27, y + 0.84, 0)], 0.075, "czern", sides=5, n=10, flat=1.0)
    side = horn([(0.24, y + 0.12, 0), (0.4, y + 0.2, 0), (0.43, y + 0.38, 0), (0.34, y + 0.5, 0)], 0.045, "braz", sides=5, n=6)
    hot = tongue(0.72, 0.1, 0.35).turn(z=-8)
    return join(
        haft(0.085, (-0.32, 0.45, "skora"), (0.4, 1.0, "hebel")), sweep(line((0, 0.62, 0), (0, 0.9, 0), 3), 0.1, "zuzel", sides=9),
        pommel(0.95).move(0, -0.26, 0), collar(-0.24, 0.092), collar(0.43, 0.092), collar(0.62, 0.095), collar(0.9, 0.095),
        turned([(0.09, 0), (0.15, 0.05), (0.11, 0.12), (0.18, 0.22), (0.15, 0.3)], "braz", at=(0, y - 0.14, 0), sides=8),
        turned([(0.06, 0), (0.18, 0.2), (0.16, 0.36), (0.0, 0.62)], "zar", at=(0, y + 0.06, 0), sides=6, smooth=False),
        ring(big, 4, start=45), ring(side, 4, start=45), ring(hot.move(0.13, y + 0.14, 0), 4),
        tongue(0.5, 0.09, 0.3).move(0, y + 0.42, 0),
    )


def wand():
    # one twisted stick, a vine of fire round it, a single curling horn on top
    core = sweep(curve([(0, 0.2, 0), (0.0, 0.42, 0), (0.035, 0.6, 0), (-0.03, 0.82, 0), (0.02, 1.0, 0)], 9), [0.085, 0.08, 0.075, 0.075, 0.07], "wegiel", sides=7, twist=60)
    return join(
        grip(-0.22, 0.24, 0.088), pommel(0.72).move(0, -0.18, 0), collar(-0.18, 0.088, 0.035), collar(0.25, 0.09, 0.045),
        core, coil(0.28, 0.98, 0.083, 2.4, "zar", 0.024), coil(0.28, 0.98, 0.086, 2.4, "braz", 0.03, 150),
        *[tongue(0.24, 0.045, 0.6, "braz").turn(z=-34).move(0.06, 0, 0).turn(y=a).move(0, h, 0) for h, a in ((0.36, 10), (0.58, 170), (0.76, 290))],
        turned([(0.07, 0), (0.115, 0.03), (0.09, 0.1), (0.05, 0.14)], "braz", at=(0.01, 0.93, 0), sides=7),
        ring(tongue(0.3, 0.055, 0.5, "czern").turn(z=-26).move(0.07, 0, 0), 4, start=45).move(0.01, 0.97, 0),
        # the horn, black at its root, white-hot at the tip
        horn([(0.0, 0.98, 0), (0.13, 1.12, 0), (0.17, 1.28, 0), (0.04, 1.46, 0)], 0.085, "plomien", sides=7, n=9, power=0.7),
    )


# ------------------------------------------------------------------------------------------------ two hands

def flamberge():
    st = []
    n = 27
    for i in range(n):
        s = i / (n - 1)
        a = math.sin(s * math.pi * 6.4)
        w = 0.165 - 0.035 * s if s < 0.86 else 0.135 * ((1 - s) / 0.14) ** 0.75
        k = 0.055 * (1 - 0.35 * s) * min(1, s * 8) * (1 if s < 0.9 else (1 - s) / 0.1)
        st.append((1.24 + 2.92 * s, -w + a * k, w + a * k, 0.062 * (1 - 0.5 * s)))
    return st


def sword2h():
    st = flamberge()
    arm = path([(0.0, 1.12), (0.3, 1.13), (0.58, 1.12), (0.74, 1.2), (0.72, 1.42)], [(0.72, 1.42), (0.92, 1.24), (0.9, 1.02), (0.74, 0.92)], [(0.74, 0.92), (0.72, 0.78)], [(0.72, 0.78), (0.56, 0.94), (0.3, 0.94), (0.0, 0.92)])
    teeth = blaze((0.34, 1.06, 0.26, 0.1, 20, 0.6), (0.5, 1.06, 0.2, 0.09, 26, 0.6), arm)
    parry = blaze((0.1, 1.42, 0.5, 0.15, 38, -0.7), (0.08, 1.36, 0.34, 0.11, 66, -0.7))
    return join(
        grip(-0.74, 0.92, 0.095), pommel(1.15).move(0, -0.7, 0), collar(-0.68), collar(0.08, mat="czern", h=0.03), collar(0.88),
        mirror(plate(teeth, 0.07, "czern", bevel=0.035, edge="braz", sharp=False, rim=0.025)),
        plate(blaze((0, 0.84, 0.95, 0.34, 0, 0.1), (0.08, 0.98, 0.5, 0.18, 24, 0.4), (-0.08, 0.98, 0.5, 0.18, -24, -0.4)), 0.105, "czern", bevel=0.05, edge="braz", sharp=False, rim=0.04),
        embers(0.055, 0.12, 0, 1.06, 0.1),
        mirror(fire(parry, 0.04, 0.045, "plomien")),
        # a true flamberge: steel edges, a river of fire down the middle
        blade(st, "lawa", edge="stal", bevel=0.42, fuller=0.35, fuller_mat="zar"),
    )


def axe2h():
    y = 2.72
    # each blade is a wing of fire: its edge breaks into three tongues that point upwards
    out = path([(0.0, -0.15), (0.24, -0.16), (0.4, -0.36), (0.42, -0.86)], [(0.42, -0.86), (0.66, -0.68), (0.88, -0.42), (1.04, -0.02)], [(1.04, -0.02), (0.92, -0.08), (0.86, -0.04)],
               [(0.86, -0.04), (0.98, 0.14), (1.06, 0.46)], [(1.06, 0.46), (0.9, 0.34), (0.8, 0.36)], [(0.8, 0.36), (0.86, 0.6), (0.74, 0.98)], [(0.74, 0.98), (0.64, 0.66), (0.46, 0.36), (0.24, 0.17), (0.0, 0.16)])
    win = path([(0.2, 0.0), (0.42, 0.08), (0.62, 0.34)], [(0.62, 0.34), (0.68, 0.0), (0.56, -0.38)], [(0.56, -0.38), (0.44, -0.12), (0.2, 0.0)])
    side = join(fire(out, 0.062, 0.09, "czern"), *inlay(win, 0.008, 0.06, "lawa"), runes([(0.56, 0.08, 0.19), (0.55, -0.12, 0.16)], 0.069),
                plate(blaze((0.0, 0.0, 0.42, 0.24, 60, -0.4), (0.0, 0.0, 0.4, 0.22, 112, 0.4)), 0.09, "czern", bevel=0.04, edge="braz", sharp=False, rim=0.03))
    return join(
        haft(0.092, (-0.6, 0.45, "skora"), (0.4, 1.3, "skora"), (1.2, 2.5, "zuzel")),
        pommel(1.2).move(0, -0.5, 0), collar(-0.48), collar(0.42), collar(1.24), collar(1.72), collar(2.14), coil(1.3, 1.68, 0.1, 1.2), coil(1.76, 2.1, 0.1, 1.1, start=90),
        calyx(2.16, 0.1, 0.36, 4, 12, start=45),
        turned([(0.1, 0), (0.15, 0.05), (0.13, 0.2), (0.17, 0.42), (0.15, 0.6), (0.17, 0.68), (0.1, 0.76)], "czern", at=(0, 2.36, 0), sides=8),
        mirror(side.move(0.06, y, 0)),
        horn([(0, 3.06, 0), (-0.05, 3.28, 0), (0.02, 3.46, 0), (0.1, 3.66, 0)], 0.12, "braz", n=8, sides=7), collar(3.12, 0.11),
        ring(tongue(0.34, 0.06, 0.6).turn(z=-28).move(0.1, 3.06, 0), 4, start=45),
        embers(0.065, 0.13, 0, y, 0.155),
    )


def hammer2h():
    y = 3.12
    block = lambda x0, x1, h, mat, b=0.05: plate(box(x0, -h, x1, h), h, mat, bevel=b, sharp=False, rim=h - b).move(0, y, 0)
    crest = blaze((-0.2, 0.2, 0.42, 0.2, -30, -0.6), (0.0, 0.2, 0.62, 0.24, -4, 0.45), (0.22, 0.2, 0.46, 0.2, 20, 0.6))
    net = lambda s: plate(blaze((0.0, -0.22, 0.52, 0.12, 0, 0.6), (0.02, -0.2, 0.36, 0.09, 40, 0.6), (-0.02, -0.2, 0.36, 0.09, -40, -0.6)), 0.02, "zar", bevel=0, back=False)
    return join(
        haft(0.095, (-0.52, 0.4, "skora"), (0.35, 1.25, "skora"), (1.2, 2.85, "zuzel")),
        pommel(1.25).move(0, -0.4, 0), collar(-0.38), collar(0.38), collar(1.22), collar(1.7), collar(2.2), coil(1.28, 1.66, 0.103, 1.2), coil(1.76, 2.16, 0.103, 1.2, start=120),
        calyx(2.24, 0.1, 0.42, 4, 14), turned([(0.1, 0), (0.15, 0.05), (0.13, 0.14), (0.21, 0.3)], "braz", at=(0, 2.56, 0), sides=8),
        block(-0.34, 0.5, 0.27, "wegiel"), block(-0.13, 0.13, 0.315, "czern", 0.045), block(0.36, 0.52, 0.34, "czern", 0.045), block(-0.42, -0.28, 0.31, "czern", 0.045),
        # the striking face glows, straight from the hearth
        block(0.5, 0.78, 0.33, "kula", 0.075), copies(tongue(0.44, 0.08, 0.6, "braz", flat=0.6).turn(z=-80), [lambda c, a=a: c.move(0.4, 0.33, 0).turn(x=a).move(0, y, 0) for a in (45, 135, 225, 315)]),
        horn([(-0.38, y, 0), (-0.62, y + 0.1, 0), (-0.86, y + 0.06, 0), (-1.06, y - 0.2, 0)], 0.23, "braz", n=9, sides=7),
        *[torus(r, 0.03, "czern", n=10, sides=4).turn(z=a).move(x, y + h, 0) for r, a, x, h in ((0.21, 74, -0.52, 0.06), (0.17, 92, -0.7, 0.1))],
        plate(crest, 0.07, "czern", bevel=0.05, edge="braz").move(0, y + 0.08, 0),
        *[q for s in (1, -1) for q in (net(s).move(0.245, y, 0.27).turn(y=0 if s > 0 else 180, at=(0.245, 0, 0)),)],
        embers(0.075, 0.14, 0, y, 0.31, 0.045),
    )


def spear2h():
    y = 2.92
    # a leaf that wavers, and two flames parting from its foot
    leaf_ = path([(0.0, 0.0), (0.16, 0.24), (0.2, 0.44), (0.12, 0.66), (0.13, 0.86), (0.02, 1.2)], [(0.02, 1.2), (-0.03, 0.9), (-0.12, 0.7), (-0.13, 0.5), (-0.2, 0.28), (0.0, 0.0)])
    head = blaze(leaf_, (0.03, 0.04, 0.56, 0.13, 32, -0.7), (-0.03, 0.04, 0.48, 0.13, -34, 0.7))
    core = path([(0.0, 0.16), (0.07, 0.36), (0.04, 0.62), (0.03, 0.9)], [(0.03, 0.9), (-0.03, 0.62), (-0.06, 0.4), (0.0, 0.16)])
    wing = plate(blaze((0.02, 0, 0.5, 0.13, 62, -0.8), (0.02, -0.03, 0.34, 0.1, 98, -0.8)), 0.045, "braz", bevel=0.035)
    return join(
        haft(0.08, (-1.45, -0.56, "wegiel"), (-0.6, 0.6, "skora"), (0.55, 1.2, "hebel"), (1.15, 2.6, "wegiel")),
        *[collar(q, 0.085, 0.045) for q in (-1.0, -0.58, 0.58, 1.18, 1.75, 2.3)], coil(1.24, 1.7, 0.086, 1.6, "zar", 0.02), coil(1.82, 2.26, 0.086, 1.6, "zar", 0.02),
        turned([(0.08, 0.1), (0.12, 0.05), (0.09, 0), (0.1, -0.08), (0.05, -0.24), (0, -0.4)], "braz", at=(0, -1.42, 0), sides=6), calyx(-1.4, 0.07, -0.3, 3, -24),
        turned([(0.08, 0), (0.12, 0.05), (0.1, 0.12), (0.13, 0.26), (0.09, 0.44), (0.05, 0.6)], "czern", at=(0, 2.44, 0), sides=8),
        mirror(wing.move(0.02, 2.66, 0)), fire(head, 0.055, 0.06, "lawa").move(0, y - 0.1, 0), *[q.move(0, y - 0.1, 0) for q in inlay(core, 0.01, 0.054)],
    )


def pole(r, low, mats_=("wegiel", "skora", "hebel", "zuzel"), cuts=(-0.68, 0.68, 1.3), top=2.5):
    a = (low, *cuts, top)
    return join(haft(r, *zip(a, a[1:], mats_)), *[collar(q, r + 0.004) for q in cuts])


def staff():
    y = 2.98
    # four horns hold a bonfire
    h = horn([(0.09, y - 0.42, 0), (0.4, y - 0.24, 0), (0.54, y + 0.08, 0), (0.42, y + 0.36, 0), (0.56, y + 0.62, 0)], 0.09, "czern", sides=6, n=11, power=0.6)
    spur_ = horn([(0.46, y - 0.14, 0), (0.64, y - 0.06, 0), (0.66, y + 0.14, 0)], 0.045, "braz", sides=5, n=5)
    return join(
        pole(0.088, -1.7), coil(-1.6, -0.74, 0.094, 2.6, "zar", 0.022), coil(1.36, 2.36, 0.096, 2.2, "braz", 0.032), coil(1.36, 2.36, 0.092, 2.2, "zar", 0.022, 180),
        collar(-1.65, 0.092), pommel(1.15).move(0, -1.68, 0),
        turned([(0.09, 0), (0.14, 0.05), (0.1, 0.13), (0.16, 0.26), (0.11, 0.36)], "braz", at=(0, y - 0.72, 0), sides=8), calyx(2.3, 0.1, 0.3, 4, 24, start=45),
        ring(h, 4, start=45), ring(spur_, 4, start=45),
        ball(0.24, "kula", at=(0, y - 0.12, 0), sides=12, rings=8),
        tongue(1.02, 0.22, 0.35, n=8, sides=6, flat=0.8).move(0, y - 0.1, 0), ring(tongue(0.7, 0.15, 0.55).turn(z=-13).move(0.14, y - 0.12, 0), 5),
    )


def runestaff():
    # a crozier: the wood curls into itself like smoke, its back on fire, a coal in the eye
    C = curve([(0, 2.3, 0), (-0.06, 2.62, 0), (-0.24, 2.94, 0), (-0.28, 3.28, 0), (-0.06, 3.58, 0), (0.3, 3.54, 0), (0.46, 3.24, 0), (0.32, 2.98, 0), (0.12, 3.04, 0)], 25)
    mane = []
    for i, l in ((3, 0.34), (5, 0.5), (8, 0.4), (10, 0.6), (13, 0.44), (15, 0.54), (18, 0.36), (20, 0.32)):
        d = unit(C[i + 1] - C[i - 1])
        o = v3(-d[1], d[0], 0)
        a = math.degrees(math.atan2((o + d * 1.0)[0], (o + d * 1.0)[1]))
        mane.append((C[i][0] + o[0] * 0.02, C[i][1] + o[1] * 0.02, l, 0.1 + 0.24 * l, a, 0.75))
    return join(
        pole(0.088, -1.75, ("zuzel", "skora", "wegiel", "wegiel")), coil(1.36, 2.3, 0.096, 2.4, "braz", 0.034), coil(-1.66, -0.74, 0.096, 2.2, "braz", 0.03),
        *[tongue(0.26, 0.05, 0.7, "braz").turn(z=-36).move(0.07, 0, 0).turn(y=a).move(0, q, 0) for q, a in ((1.5, 0), (1.85, 150), (2.12, 280))],
        collar(-1.68, 0.092), turned([(0.09, 0.05), (0.14, 0.0), (0.09, -0.06), (0.12, -0.18), (0.0, -0.5)], "zar", at=(0, -1.7, 0), sides=5, smooth=False), calyx(-1.72, 0.09, -0.34, 4, -24),
        turned([(0.09, 0), (0.15, 0.05), (0.12, 0.16), (0.08, 0.28)], "braz", at=(0, 2.24, 0), sides=8),
        sweep(C, lambda t: 0.105 - 0.055 * t, "wegiel", sides=8), sweep([p + v3(0, 0, 0.0) for p in C[2:]], lambda t: 0.055 - 0.02 * t, "zar", sides=5, flat=2.05, up=(0, 0, 1)),
        fire(blaze(*mane), 0.045, 0.05, "plomien"),
        ball(0.15, "kula", at=(0.12, 3.28, 0), sides=12, rings=8), torus(0.155, 0.022, "braz", at=(0.12, 3.28, 0), axis="y", n=14, sides=4),
        tongue(0.24, 0.05, 0.6, "braz").turn(z=170).move(0.13, 3.14, 0),
    )


def ray(l, w, b):
    """A sun's ray as a waving flame along +Y."""
    n = 9
    P = [(b * l * math.sin(i / (n - 1) * 5.8) * (0.25 + 0.5 * i / (n - 1)), l * i / (n - 1)) for i in range(n)]
    return tooth(P, [w * (1 - i / (n - 1)) ** 0.75 + 0.004 for i in range(n)])


def holystaff():
    y = 3.12
    sun = join(
        ring(fire(ray(0.52, 0.17, 0.26), 0.036, 0.04, "plomien").move(0, 0.15, 0), 8, axis="z"), ring(plate(ray(0.36, 0.13, -0.26), 0.03, "zloto", bevel=0.035).move(0, 0.16, 0), 8, axis="z", start=22.5),
        turned([(0.2, -0.05), (0.24, -0.02), (0.24, 0.02), (0.2, 0.05), (0.15, 0.03)], "zloto", sides=16).turn(x=90), ball(0.18, "kula", sides=14, rings=8).scale(1, 1, 0.75))
    horns = horn([(0.06, 2.5, 0), (0.3, 2.52, 0), (0.42, 2.7, 0), (0.34, 2.9, 0)], 0.075, "braz", sides=6, n=8)
    return join(
        pole(0.085, -1.62, ("hebel", "skora", "hebel", "wegiel"), top=2.4), collar(1.8, 0.09, mat="zloto"), collar(-1.2, 0.09, mat="zloto"),
        coil(1.86, 2.3, 0.092, 1.3, "zar", 0.022),
        turned([(0.09, 0.08), (0.13, 0.03), (0.1, -0.02), (0.11, -0.1), (0.06, -0.24), (0, -0.46)], "zloto", at=(0, -1.56, 0), sides=6), calyx(-1.56, 0.09, -0.26, 4, -22),
        turned([(0.09, 0), (0.14, 0.05), (0.1, 0.14), (0.14, 0.24), (0.07, 0.4), (0.06, 0.5)], "czern", at=(0, 2.3, 0), sides=8),
        ring(horns, 2, start=90), ring(tongue(0.3, 0.055, 0.6, "braz").turn(z=-36).move(0.08, 2.44, 0), 2), sun.scale(1.08).turn(y=90).move(0, y, 0),
    )


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    # broad boards of fire, a deep recurve
    "shortbow": [(0, 0.28, 0), (0.17, 0.54, 0), (0.2, 0.86, 0), (0.0, 1.14, 0), (-0.26, 1.34, 0)],
    # a snake of a bow
    "bow": [(0, 0.28, 0), (0.05, 0.5, 0), (0.24, 0.78, 0), (0.24, 1.12, 0), (0.02, 1.4, 0), (-0.22, 1.6, 0), (-0.38, 1.78, 0)],
    # one long quiet bend of twisted stems
    "longbow": [(0, 0.28, 0), (0.09, 0.8, 0), (0.07, 1.3, 0), (-0.08, 1.75, 0), (-0.32, 2.14, 0), (-0.5, 2.34, 0)],
}


def limb_(k):
    return curve(LIMBS[k], 17)


def on_limb(P, t):
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    return f(t), unit(f(t + 0.02) - f(t - 0.02))


def off(P, t, a, l, w, b, mat=None, k=0.0):
    """A lick on a limb's back at the share t, leaning a degrees from the limb's own direction."""
    p, d = on_limb(P, t)
    return (p[0] + d[1] * k, p[1] - d[0] * k, l, w, math.degrees(math.atan2(d[0], d[1])) + a, b)


def cuff(P, t, r, h=0.05, mat="braz"):
    p, d = on_limb(P, t)
    return collar(0, r, h, mat).point(d, p)


def shortbow():
    P = limb_("shortbow")
    W = [0.17, 0.23, 0.26, 0.27, 0.25, 0.22, 0.2, 0.2, 0.22, 0.24, 0.24, 0.22, 0.2, 0.18, 0.17, 0.16, 0.15]
    board = blaze(tooth(P, W))
    licks = blaze(off(P, 0.12, 20, 0.52, 0.2, 0.6, k=0.05), off(P, 0.34, 20, 0.46, 0.18, 0.6, k=0.05), off(P, 0.58, 18, 0.4, 0.16, 0.6, k=0.04))
    end = blaze((-0.18, 1.2, 0.6, 0.24, -44, 0.7), (-0.14, 1.2, 0.46, 0.19, 0, 0.6), (-0.2, 1.24, 0.42, 0.17, -84, 0.6))
    one = join(
        plate(board, 0.07, "czern", bevel=0.045, edge="braz", sharp=False, rim=0.025), *inlay(tooth(P[2:8], [0.02, 0.1, 0.13, 0.12, 0.08, 0.02]), 0.012, 0.068),
        *inlay(tooth(P[9:15], [0.02, 0.1, 0.11, 0.1, 0.07, 0.02]), 0.012, 0.068),
        fire(licks, 0.045, 0.05, "plomien"), fire(end, 0.055, 0.06, "plomien"), cuff(P, 0.9, 0.1, 0.05), collar(0.3, 0.1, 0.06), calyx(0.3, 0.08, 0.3, 4, 14, start=45),
    )
    s = -0.5
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), strand([(s, -1.42, 0), (s, 1.42, 0)], 0.013, "ciecwa"), *[strand([(s, q * 1.42, 0), (-0.42, q * 1.5, 0)], 0.016, "ciecwa") for q in (1, -1)])


def bow():
    P = limb_("bow")
    thorns = [off(P, t, a, l, w, b, k=k) for t, a, l, w, b, k in ((0.22, 30, 0.34, 0.12, 0.6, 0.03), (0.44, 28, 0.32, 0.12, 0.6, 0.03), (0.62, 26, 0.28, 0.11, 0.6, 0.02), (0.36, -150, 0.22, 0.09, 0.5, -0.03))]
    e = P[-1]
    one = join(
        sweep(P, lambda t: 0.1 - 0.035 * t, "zuzel", sides=8, flat=0.85, up=(0, 0, 1)), collar(0.3, 0.1, 0.06),
        cuff(P, 0.3, 0.09), cuff(P, 0.55, 0.082), cuff(P, 0.8, 0.074),
        plate(blaze(*thorns), 0.035, "braz", bevel=0.03),
        # the ends curl forwards like a wave of fire
        horn([tuple(P[-2]), tuple(e), (e[0] - 0.12, e[1] + 0.18, 0), (e[0] - 0.02, e[1] + 0.36, 0), (e[0] + 0.16, e[1] + 0.32, 0)], 0.105, "plomien", sides=6, n=10, power=0.7, root=0.6),
        tongue(0.36, 0.07, -0.6).turn(z=38).move(e[0] - 0.05, e[1] + 0.02, 0), tongue(0.26, 0.05, 0.6).turn(z=-46).move(e[0] + 0.02, e[1] - 0.02, 0),
    )
    s = -0.45
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), strand([(s, -1.84, 0), (s, 1.84, 0)], 0.012, "ciecwa"))


def longbow():
    P = limb_("longbow")
    n = 28

    def stem(ph, amp, r0, mat, sides=6):
        out = []
        for i in range(n):
            t = i / (n - 1)
            p, d = on_limb(P, t)
            a = TAU * 2.4 * t + ph
            q = amp * math.sin(math.pi * min(1, t * 0.96 + 0.04)) ** 0.6 * (1 - 0.4 * t)
            out.append(p + v3(d[1], -d[0], 0) * q * math.cos(a) + v3(0, 0, 1) * q * math.sin(a))
        return sweep(out, lambda t: r0 * (1 - 0.5 * t) + 0.006, mat, sides=sides)
    e = P[-1]
    one = join(
        stem(0, 0.075, 0.06, "wegiel"), stem(math.pi, 0.075, 0.06, "braz"), stem(math.pi / 2, 0.045, 0.05, "zar", 5),
        collar(0.3, 0.098, 0.06), calyx(0.3, 0.08, 0.36, 3, 10, start=60), cuff(P, 0.47, 0.095, 0.04), cuff(P, 0.86, 0.07, 0.05),
        *[tongue(l, 0.07, 0.6).turn(z=-math.degrees(math.atan2(d[0], d[1])) - 22).move(*(p + v3(d[1], -d[0], 0) * 0.05)) for (p, d), l in ((on_limb(P, 0.22), 0.42), (on_limb(P, 0.44), 0.38), (on_limb(P, 0.66), 0.34))],
        # slim horns with the last ember on their tips
        horn([tuple(P[-3]), tuple(e), (e[0] - 0.13, e[1] + 0.13, 0), (e[0] - 0.08, e[1] + 0.34, 0)], 0.08, "plomien", sides=6, n=8, power=0.55, root=0.8),
    )
    s = -0.52
    return join(grip(-0.3, 0.3, 0.095), mirror(one, "y"), strand([(s, -2.38, 0), (s, 2.38, 0)], 0.011, "ciecwa"))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

BOX = [(1, 0.55), (0.55, 1), (-0.55, 1), (-1, 0.55), (-1, -0.55), (-0.55, -1), (0.55, -1), (1, -0.55)]


def lay(m):
    """What was drawn in XY (x = sideways, y = forwards) laid flat, its +Z face up."""
    return m.turn(y=90)


def maw(k, y0):
    """The end of a stock: four horns open round a fire, like a beast that swallowed a hearth."""
    c = -0.1 * k
    h = horn([(0.12 * k, 0.1, 0), (0.2 * k, -0.02, 0), (0.18 * k, -0.14 * k, 0), (0.06 * k, -0.2 * k, 0)], 0.06 * k, "braz", sides=6, n=7)
    return join(sweep(line((c, y0 + 0.12, 0), (c, y0, 0), 2), 0.17 * k, "braz", section=BOX, up=(0, 0, 1), flat=0.8), ball(0.11 * k, "zar", at=(c, y0 - 0.02, 0), sides=8, rings=6).scale(1, 0.8, 1, at=(c, y0, 0)),
                ring(h, 4, start=45).scale(1, 1, 0.86).move(c, y0, 0))


def trigger(k=1.0):
    return join(sweep(curve([(-0.1, 0.3, 0), (-0.25 * k, 0.32, 0), (-0.27 * k, 0.5, 0), (-0.12, 0.6, 0)], 8), 0.022, "braz", sides=5), horn([(-0.1, 0.48, 0), (-0.17, 0.45, 0), (-0.2, 0.38, 0)], 0.026, "stal", n=4, sides=4))


def crossbow():
    P = [(0.02, 1.2), (0.36, 1.26), (0.66, 1.14), (0.88, 0.9), (1.0, 0.62)]
    spine = curve(P, 13)
    wing = blaze(tooth(spine, [0.24, 0.24, 0.23, 0.22, 0.21, 0.2, 0.18, 0.16, 0.14, 0.12, 0.09, 0.06, 0.01]), (0.3, 1.26, 0.38, 0.17, 24, 0.6), (0.54, 1.18, 0.4, 0.17, 40, 0.6), (0.76, 1.02, 0.36, 0.15, 58, 0.6), (0.9, 0.82, 0.28, 0.11, 80, 0.6))
    hot = tooth(spine[1:10], [0.02, 0.1, 0.12, 0.12, 0.11, 0.1, 0.08, 0.05, 0.01])
    prod = join(fire(wing, 0.05, 0.05, "czern"), *inlay(hot, 0.012, 0.049, "lawa"))
    stock = path([(0.09, 1.3), (0.09, 0.3)], [(0.09, 0.3), (0.05, 0.24)], [(0.05, 0.24), (-0.11, 0.28), (-0.17, 0.62), (-0.12, 0.95), (-0.15, 1.3)], [(-0.15, 1.3), (0.09, 1.3)])
    return join(
        sweep(line((-0.03, -0.25, 0), (-0.03, 0.28, 0), 3), 0.105, "skora", sides=10), collar(0.28, 0.105, 0.05).move(-0.03, 0, 0), collar(-0.25, 0.105, 0.045).move(-0.03, 0, 0),
        sweep(curve([(-0.03, -0.26, 0), (-0.06, -0.38, 0), (-0.1, -0.5, 0)], 4), [0.11, 0.14, 0.16], "zuzel", section=BOX, up=(0, 0, 1), flat=0.8), maw(0.95, -0.5),
        plate(stock, 0.095, "zuzel", bevel=0.035, sharp=False, rim=0.06), trigger(),
        plate(box(0.075, 0.32, 0.13, 1.36), 0.05, "czern", bevel=0.012, sharp=False, rim=0.035), mirror(sweep(line((0.13, 0.36, 0.05), (0.13, 1.4, 0.05), 2), 0.02, "braz", sides=5), "z"),
        lay(mirror(prod)).move(0.03, 0, 0),
        # flames run along the nose
        mirror(tongue(0.5, 0.09, 0.5, "braz", flat=0.45).turn(z=8).move(-0.05, 1.0, 0.1), "z"), plate(blaze((-0.02, 1.06, 0.42, 0.22, -16, -0.5), (0.02, 1.06, 0.36, 0.2, 14, 0.4)), 0.12, "czern", bevel=0.05, edge="braz", sharp=False, rim=0.05),
        strand([(0.08, 0.66, 0.97), (0.15, 0.5, 0.0), (0.08, 0.66, -0.97)], 0.013, "ciecwa"),
        turned([(0.02, 0), (0.02, 0.9)], "wegiel", at=(0.15, 0.5, 0), sides=5), fire(blaze((0, 0, 0.4, 0.16, 0, 0.15), (0.03, 0.02, 0.22, 0.09, 30, 0.5), (-0.03, 0.02, 0.22, 0.09, -30, -0.5)), 0.035, 0.04, "plomien").turn(y=90).move(0.15, 1.34, 0),
        mirror(ember(0.045, 0.1, 0.03).move(-0.04, 0.72, 0.09), "z"),
    )


def heavycrossbow():
    # a jointed bow of forged bars with fire between the joints
    P = curve([(0.0, 1.46, 0), (0.42, 1.52, 0), (0.8, 1.36, 0), (1.06, 1.08, 0), (1.16, 0.78, 0)], 17)
    RECT = [(1, 0.75), (0.75, 1), (-0.75, 1), (-1, 0.75), (-1, -0.75), (-0.75, -1), (0.75, -1), (1, -0.75)]
    limb = join(
        sweep(P, lambda t: 0.085 - 0.03 * t, "zar", sides=6, flat=0.8, up=(0, 0, 1)),
        *[sweep(P[a:b + 1], lambda t, a=a, b=b: (0.135 - 0.05 * (a + (b - a) * t) / 16) * (1 + 0.12 * math.cos(TAU * t)), "czern", section=RECT, up=(0, 0, 1), flat=0.62) for a, b in ((0, 4), (5, 8), (9, 12), (13, 16))],
        plate(blaze((0.5, 1.5, 0.36, 0.16, 24, 0.6), (0.84, 1.32, 0.34, 0.15, 48, 0.6), (1.06, 1.06, 0.3, 0.13, 74, 0.6)), 0.05, "braz", bevel=0.04),
        # spearheads at the ends
        fire(blaze(path([(0, 0.0), (0.1, 0.1), (0.05, 0.2), (0.0, 0.42)], [(0.0, 0.42), (-0.05, 0.2), (-0.1, 0.1), (0, 0.0)]), (0.02, 0.04, 0.2, 0.08, 50, -0.6)), 0.05, 0.05, "plomien").turn(z=196).move(1.16, 0.84, 0),
    )
    stock = path([(0.1, 1.6), (0.1, 0.32)], [(0.1, 0.32), (0.06, 0.26)], [(0.06, 0.26), (-0.12, 0.3), (-0.2, 0.66), (-0.14, 1.05), (-0.18, 1.6)], [(-0.18, 1.6), (0.1, 1.6)])
    drum = join(turned([(0.17, -0.02), (0.19, 0.02), (0.18, 0.06), (0.12, 0.07), (0.1, 0.13), (0.07, 0.15)], "braz", axis=(0, 0, 1), sides=12), ball(0.085, "zar", at=(0, 0, 0.12), sides=8, rings=6),
                ring(tongue(0.15, 0.04, 0.9, "braz", n=5).move(0, 0.16, 0), 8, axis="z").move(0, 0, 0.02),
                sweep([v3(0, 0, 0.16), v3(0, 0, 0.24), v3(-0.14, -0.14, 0.27), v3(-0.2, -0.2, 0.3)], 0.028, "stal", sides=5), sweep(line((-0.2, -0.2, 0.26), (-0.2, -0.2, 0.52), 3), 0.05, "hebel", sides=7))
    return join(
        sweep(line((-0.03, -0.25, 0), (-0.03, 0.3, 0), 3), 0.11, "skora", sides=10), collar(0.3, 0.11, 0.06).move(-0.03, 0, 0), collar(-0.25, 0.11, 0.05).move(-0.03, 0, 0),
        sweep(curve([(-0.03, -0.26, 0), (-0.05, -0.38, 0), (-0.09, -0.52, 0), (-0.13, -0.66, 0)], 5), [0.115, 0.135, 0.155, 0.19], "wegiel", section=BOX, up=(0, 0, 1), flat=0.8), maw(1.25, -0.66),
        plate(stock, 0.115, "wegiel", bevel=0.035, sharp=False, rim=0.08), trigger(1.15),
        mirror(plate(blaze((-0.04, 0.84, 0.5, 0.14, 0, 0.6), (-0.06, 0.8, 0.34, 0.12, -30, -0.6)), 0.03, "zar", bevel=0.0, back=False).move(0, 0, 0.115), "z"),
        plate(box(0.08, 0.36, 0.16, 1.7), 0.075, "czern", bevel=0.015, sharp=False, rim=0.055), mirror(sweep(line((0.15, 0.4, 0.075), (0.15, 1.84, 0.075), 2), 0.03, "stal", sides=6), "z"),
        plate(box(-0.2, 0.46, 0.17, 0.78), 0.15, "czern", bevel=0.035, sharp=False, rim=0.115), drum.move(-0.02, 0.62, 0.15), turned([(0.13, 0), (0.12, 0.05), (0.05, 0.08), (0, 0.08)], "braz", axis=(0, 0, -1), at=(-0.02, 0.62, -0.14), sides=10),
        plate(poly([(-0.2, 1.3), (0.15, 1.3), (0.17, 1.42), (0.15, 1.62), (-0.16, 1.62), (-0.23, 1.46)]), 0.15, "czern", bevel=0.04, sharp=False, rim=0.11),
        ring(tongue(0.44, 0.095, 0.5, "braz", flat=0.5).turn(z=-8).move(0.13, 0, 0), 4, start=45).move(-0.03, 1.5, 0),
        mirror(ember(0.06, 0.12, 0.035).move(-0.02, 1.46, 0.145), "z"),
        lay(mirror(limb)).move(0.0, 0, 0),
        strand([(0.1, 0.86, 1.14), (0.2, 0.78, 0.0), (0.1, 0.86, -1.14)], 0.017, "ciecwa"),
        turned([(0.028, 0), (0.028, 0.98), (0.075, 1.02), (0.05, 1.1), (0, 1.3)], "stal", at=(0.2, 0.72, 0), sides=5),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def shield_half():
    return path([(0.0, 1.22), (0.02, 1.02), (0.14, 0.86), (0.3, 0.8)], [(0.3, 0.8), (0.44, 0.84), (0.6, 0.98), (0.62, 1.16)], [(0.62, 1.16), (0.8, 0.96), (0.8, 0.66), (0.7, 0.5)], [(0.7, 0.5), (0.82, 0.48), (0.93, 0.62)],
                [(0.93, 0.62), (0.94, 0.3), (0.8, -0.1), (0.68, -0.18)], [(0.68, -0.18), (0.78, -0.26)], [(0.78, -0.26), (0.62, -0.52), (0.34, -0.84), (0.0, -1.2)], [(0.0, -1.2), (0.0, 1.22)])


def shield():
    """Its outline is a fire: a tall tongue in the middle, two curling beside it, smaller ones down the flanks, all gathered in a point."""
    h = shield_half()
    o = unary_union([h, affinity.scale(h, -1, 1, origin=(0, 0))]).buffer(0.002).simplify(0.003)
    inner = o.buffer(-0.1, join_style=2)
    inner = max(_parts(inner), key=lambda q: q.area)

    def bulge(V):
        V[:, 2] += np.where(V[:, 2] > 0.004, 0.17 * np.clip(1 - (V[:, 0] / 0.9) ** 2, 0, 1) * np.clip(1 - (V[:, 1] / 1.18) ** 4, 0, 1), 0)
        return V
    z = 0.052
    # rivers of fire: one flame rising from the point, one falling from the crown
    river = blaze(path([(0.0, -1.0), (0.12, -0.66), (0.06, -0.42), (0.0, -0.1)], [(0.0, -0.1), (-0.06, -0.42), (-0.12, -0.66), (0.0, -1.0)]), (0.03, -0.72, 0.62, 0.14, 24, -0.6), (-0.03, -0.72, 0.62, 0.14, -24, 0.6))
    fall = path([(0.0, 0.34), (0.09, 0.52), (0.045, 0.74), (0.0, 0.98)], [(0.0, 0.98), (-0.045, 0.74), (-0.09, 0.52), (0.0, 0.34)])
    flank = blaze((0.5, -0.02, 0.86, 0.17, 3, 0.3), (0.52, 0.0, 0.56, 0.12, 24, 0.5), (0.48, 0.0, 0.52, 0.12, -14, -0.6), poly([(0.4, 0.1), (0.48, -0.3), (0.6, 0.1)]))
    lay_ = lambda s, m="zar": plate(s, 0.014, m, bevel=0, back=False, strips=0).move(0, 0, z)
    face = join(
        plate(inner.buffer(0.03, join_style=2), 0.05, "wegiel", bevel=0.0, strips=10), plate(o.difference(inner), 0.1, "czern", bevel=0.042, edge="braz", sharp=False, rim=0.018, strips=10),
        lay_(river), lay_(fall), mirror(lay_(flank, "lawa")),
        # planks of char
        *[plate(box(x - 0.011, -0.7, x + 0.011, 0.72), 0.01, "czern", bevel=0, back=False).move(0, 0, z - 0.006) for x in (-0.24, 0.24)],
        turned([(0.3, 0), (0.29, 0.05), (0.245, 0.075), (0.225, 0.1), (0.13, 0.19), (0.0, 0.225)], "czern", sides=16).turn(x=90).move(0, 0.08, 0.045),
        ring(plate(blaze((0, 0.2, 0.24, 0.14, 0, 0.0)), 0.035, "braz", bevel=0.03), 8, axis="z").move(0, 0.08, 0.085),
        plate(lick(0.0, -0.12, 0.26, 0.12, 0, 0.35), 0.075, "zar", bevel=0.025, back=False).move(0, 0.08, 0.19),
    ).warp(bulge)
    p = [(0.62, 0.62), (0.76, 0.16), (0.56, -0.36), (0.3, -0.7)]
    return join(face, mirror(copies(turned([(0.05, 0), (0.035, 0.05), (0, 0.075)], "braz", sides=6).turn(x=90), [dict(move=(x, y, 0.1 + 0.17 * (1 - (x / 0.9) ** 2) * (1 - (y / 1.18) ** 4) - 0.01)) for x, y in p]))).turn(y=90)


def _parts(p):
    return list(getattr(p, "geoms", [p]))


def quiver():
    """No tube: three wreaths of black flames grow one out of another round a glowing heart, the whole slightly bent like a horn."""
    fl = 0.74
    r = lambda y: 0.265 + 0.105 * ((y + 1.15) / 1.8) ** 0.8 if y > -1.15 else 0.265
    core = sweep(line((0, -1.1, 0), (0, 0.6, 0), 6), lambda t: r(-1.1 + 1.7 * t) - 0.02, "zar", sides=12, flat=fl, up=(1, 0, 0), caps=(True, False))

    def wrap(m, a, flare=0.0, y0=0.0, l=1.0):
        """A piece cut in XY laid round the body at a degrees (0 = +Z); its tip stands off by `flare`."""
        def f(V):
            q = np.array([r(y) for y in np.clip(V[:, 1], -1.15, 0.8)]) + flare * np.clip((V[:, 1] - y0) / l, 0, 1) ** 2
            t = math.radians(a) + V[:, 0] / q
            return np.stack([np.sin(t) * (q * fl + V[:, 2]), V[:, 1], np.cos(t) * (q + V[:, 2])], 1)
        return m.warp(f)

    def leaf_(y0, l, w, a, b, flare=0.07, mat="czern", edge="braz", t=0.03, back=False):
        s = blaze((0, y0, l, w, 0, b, 7), (0.0, y0, l * 0.62, w * 0.6, 20 if b > 0 else -20, b, 5)).simplify(0.008)
        return wrap(plate(s, t, mat, bevel=0.026, edge=edge, sharp=False, rim=0.01, back=back, strips=2), a, flare, y0, l)
    rows = []
    for y0, l, w, st in ((-1.14, 0.86, 0.3, 0), (-0.72, 0.92, 0.36, 45), (-0.2, 0.84, 0.4, 0)):
        rows += [leaf_(y0, l, w, st + i * 90, 0.5 if i in (0, 3) else -0.5, 0.05 if st == 0 and i % 2 else 0.13, back=True) for i in range(4)]
    # the mouth: a ring and a crown of fire of uneven height
    crown = [leaf_(0.5, h, 0.22, a, b, 0.09, back=True) for a, h, b in ((0, 0.46, 0.5), (90, 0.3, 0.5), (180, 0.46, -0.5), (270, 0.3, -0.5))]
    crown += [wrap(plate(lick(0, 0.48, 0.42, 0.2, 0, b, 7), 0.02, "plomien", bevel=0.03), a, 0.1, 0.5, 0.4) for a, b in ((45, -0.5), (135, 0.5), (225, 0.5), (315, -0.5))]
    arrow = join(sweep(line((0, 0.2, 0), (0, 0.98, 0), 2), 0.02, "wegiel", sides=5), turned([(0.02, 0.94), (0.045, 0.97), (0.03, 1.0)], "braz", sides=5),
                 plate(blaze(path([(0, 0.98), (0.07, 1.06), (0.03, 1.16), (0.01, 1.32)], [(0.01, 1.32), (-0.03, 1.16), (-0.07, 1.06), (0, 0.98)])), 0.028, "plomien", bevel=0.03).scale(1, 1, 1.4))
    spots = ((0, 0.02, 0.03), (0.09, 0.14, -0.06), (-0.09, 0.16, 0.0), (0.09, -0.12, 0.0), (-0.1, -0.12, -0.07), (0.0, -0.22, -0.03), (0.0, 0.24, -0.12))
    m = join(
        core, *rows, *crown,
        turned([(0.35, -0.07), (0.4, -0.05), (0.385, 0), (0.41, 0.04), (0.385, 0.07), (0.34, 0.07)], "braz", at=(0, 0.52, 0), sides=14).scale(fl, 1, 1),
        plate(disc(0.35, 12), 0.01, "wegiel", bevel=0).turn(x=90).scale(fl, 1, 1).move(0, 0.55, 0),
        turned([(0.285, 0.06), (0.295, 0.02), (0.2, -0.05), (0.1, -0.07)], "braz", at=(0, -1.1, 0), sides=10).scale(fl, 1, 1), pommel(1.0).scale(1, 0.75, 1).move(0, -1.12, 0),
        # one horn at the mouth's side
        horn([(0, 0.44, 0.36), (0, 0.5, 0.52), (0, 0.66, 0.56), (0, 0.86, 0.47)], 0.085, "braz", sides=6, n=7),
        copies(arrow, [lambda c, p=p: c.turn(x=p[1] * 26, z=-p[0] * 24).move(p[0] * 1.2, p[2] - 0.02, p[1] * 1.25) for p in spots]),
    )
    # bent like a horn
    return m.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] - 0.09 * (np.clip(V[:, 1] + 1.0, 0, None) / 1.6) ** 2], 1))


def tome():
    W, H, D = 0.41, 0.52, 0.13
    board_ = plate(box(-W, -H, W, H), 0.034, "wegiel", bevel=0.015, sharp=False, rim=0.02)
    # corners: two tongues along the edges and a horn over the corner itself
    corner = plate(blaze(poly([(W + 0.015, H + 0.015), (W - 0.15, H + 0.015), (W - 0.1, H - 0.1), (W + 0.015, H - 0.15)]), (W - 0.06, H - 0.03, 0.3, 0.09, -84, 0.5), (W - 0.03, H - 0.06, 0.32, 0.09, 176, -0.5), (W - 0.04, H - 0.04, 0.2, 0.09, 222, 0.4)),
                   0.022, "braz", bevel=0.016, sharp=False, rim=0.01)
    emblem = blaze((0.0, -0.3, 0.7, 0.23, 0, 0.0), (0.02, -0.16, 0.38, 0.11, 30, -0.6), (-0.02, -0.16, 0.38, 0.11, -30, 0.6), (0, -0.1, 0.32, 0.12, 180, 0.2))
    hot = blaze((0.0, -0.22, 0.5, 0.13, 0, 0.0), (0.02, -0.12, 0.26, 0.055, 30, -0.6), (-0.02, -0.12, 0.26, 0.055, -30, 0.6), poly([(-0.055, -0.21), (0.055, -0.21), (0, -0.33)]))
    face = join(
        mirror(mirror(corner, "x"), "y"), plate(emblem, 0.03, "braz", bevel=0.022, sharp=False, rim=0.01), plate(hot, 0.04, "zar", bevel=0.012, sharp=False),
        *[glyph(i).scale(0.15, 0.15, 0.5).move(x, y, 0.004) for i, (x, y) in enumerate(((0.23, 0.2), (-0.22, 0.22), (0.23, -0.2), (-0.22, -0.2)))],
    )
    over = copies(claw(0.12, 0.05, 0.4, sides=5), [dict(turn=(0, 0, -s * 45 * t if t > 0 else 180 + s * 45), move=(s * (W - 0.03), t * (H - 0.03), 0)) for s, t in ((1, 1), (1, -1))])
    return join(
        board_.move(0, 0, D), board_.copy().turn(y=180), plate(box(-W + 0.03, -H + 0.035, W - 0.045, H - 0.035), D - 0.028, "kartki", bevel=0),
        # the spine: a glowing roll with a horn of bronze wound round it
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.008, "zuzel", sides=12), sweep([p + v3(-W, 0, 0) for p in spiral(-H + 0.06, H - 0.06, D + 0.012, 4, 34)], 0.036, "braz", sides=5),
        *[_collar(D, 0.045, "braz").move(-W, y, 0) for y in (-H + 0.03, H - 0.03)], horn([(-W, H, 0), (-W - 0.05, H + 0.06, 0), (-W - 0.02, H + 0.13, 0)], 0.055, "braz", n=4, sides=5),
        face.move(0, 0, D + 0.032), face.copy().turn(y=180), over,
        plate(box(W - 0.14, -0.06, W + 0.045, 0.06), D + 0.05, "hebel", bevel=0.015, sharp=False, rim=D + 0.035),
        plate(star(7, 0.13, 0.075, 10, 22), 0.03, "braz", bevel=0.02, sharp=False, rim=0.012).move(W - 0.08, 0, D + 0.055), ember(0.035, 0.05, 0.02).move(W - 0.08, 0, D + 0.08),
    )


def orb():
    R = 0.255
    c = (0, 0.05, 0)
    # two great ringed horns rise beside the globe, a thorny fire carries it
    P = [(0, -0.3, 0.12), (0, -0.2, 0.32), (0, 0.04, 0.39), (0, 0.27, 0.32), (0, 0.45, 0.3)]
    H = horn(P, 0.1, "braz", sides=7, n=11, power=0.65, up=(1, 0, 0))
    C = curve(P, 11)
    rings_ = [torus(q, 0.017, "czern", n=9, sides=4).point(C[i + 1] - C[i - 1], C[i]) for i, q in ((3, 0.088), (5, 0.07), (7, 0.05))]
    side = join(H, *rings_, tongue(0.24, 0.05, 0.6, "czern").turn(x=62).move(0, -0.16, 0.32))
    front = plate(blaze((0, -0.16, 0.34, 0.2, 0, 0.1), (0.05, -0.14, 0.3, 0.12, 40, -0.7), (-0.05, -0.14, 0.3, 0.12, -40, 0.7), (0, -0.04, 0.22, 0.16, 180, 0.1)), 0.035, "czern", bevel=0.03, edge="braz")
    return join(
        ball(R, "kula", at=c, sides=20, rings=13), side, side.copy().turn(y=180),
        turned([(0, -0.42), (0.1, -0.4), (0.2, -0.32), (0.24, -0.24), (0.2, -0.17)], "czern", sides=10),
        *[front.copy(twin=i > 0).turn(y=90).scale(1, 0.82, 1).turn(z=-20).move(0.255, -0.17, 0).turn(y=a) for i, a in enumerate((0, 180))],
        ember(0.035, 0.07, 0.025).turn(y=90).turn(z=-14).move(0.285, -0.17, 0), ember(0.035, 0.07, 0.025).turn(y=90).turn(z=-14).move(0.285, -0.17, 0).turn(y=180),
        ring(tongue(0.36, 0.065, 0.5, "czern").turn(z=-34).move(0.16, -0.3, 0), 4, start=45), ring(claw(0.17, 0.045, 0.6, sides=5).turn(z=-140).move(0.13, -0.32, 0), 4, start=45),
    ).scale(0.93)


def relic():
    # a fire bowl on a ram's horn
    y = 0.1
    hornp = curve([(0, 0.02, 0), (0, -0.12, 0.0), (0, -0.28, 0.02), (0, -0.42, -0.08), (0, -0.46, -0.24), (0, -0.36, -0.32)], 12)
    fringe = plate(blaze((0, 0, 0.3, 0.13, 0, 0.5), (0.02, 0, 0.16, 0.08, 34, 0.5)), 0.024, "braz", bevel=0.025)
    hang = join(chain(curve([(0.3, y + 0.04, 0), (0.35, y - 0.08, 0), (0.34, y - 0.2, 0)], 6), "braz", link=0.06, r=0.012), turned([(0, -0.05), (0.03, 0), (0, 0.04)], "zar", at=(0.34, y - 0.26, 0), sides=4, smooth=False))
    return join(
        turned([(0.05, -0.12), (0.1, -0.1), (0.2, -0.04), (0.285, 0.08), (0.3, 0.16)], "lawa", at=(0, y - 0.04, 0), sides=14),
        turned([(0.28, 0.0), (0.315, 0.02), (0.32, 0.08), (0.285, 0.1)], "czern", at=(0, y + 0.04, 0), sides=14), plate(disc(0.29, 14), 0.01, "zar", bevel=0).turn(x=90).move(0, y + 0.1, 0),
        ring(horn([(0.08, y - 0.13, 0), (0.24, y - 0.07, 0), (0.33, y + 0.06, 0), (0.36, y + 0.2, 0), (0.3, y + 0.3, 0)], 0.036, "braz", sides=5, n=7, power=0.4), 6, start=30),
        ring(fringe.turn(y=90).move(0.305, y + 0.1, 0), 6),
        tongue(0.42, 0.11, 0.35, n=8, sides=6, flat=0.8).move(0, y + 0.08, 0), ring(tongue(0.3, 0.075, 0.5).turn(z=-10).move(0.13, y + 0.08, 0), 5, start=20),
        turned([(0.06, -0.06), (0.09, -0.04), (0.07, 0), (0.1, 0.05), (0.06, 0.07)], "czern", at=(0, -0.08, 0), sides=8),
        sweep(hornp, lambda t: 0.012 + 0.075 * (1 - t) ** 0.6, "braz", sides=8), *[torus(q, 0.016, "czern", n=9, sides=4).point(hornp[i + 1] - hornp[i - 1], hornp[i]) for i, q in ((4, 0.072), (6, 0.062), (8, 0.048))],
        *[ember(0.04, 0.06, 0.02).turn(y=a).move(0.315 * s, y + 0.09, 0) for a, s in ((90, 1), (-90, -1))],
        *[hang.copy(twin=a > 90).turn(y=a) for a in (90, 270)],
    )


# ------------------------------------------------------------------------------------------------ ornaments

def flame_(low=None):
    """A tongue of fire with a smaller one parting from it; the richer one grows out of gold."""
    a = sweep(curve([(0, 0, 0), (-0.14, 0.32, 0), (-0.02, 0.7, 0), (0.26, 1, 0)], 6), [0.09, 0.135, 0.115, 0.07, 0.035, 0], "plomien", sides=4, flat=0.6, up=(0, 0, 1), caps=(False, False), e=lambda t: min(1, 1.08 - 0.78 * t))
    b = sweep(curve([(-0.02, 0.18, 0), (0.17, 0.38, 0), (0.2, 0.56, 0), (0.34, 0.68, 0)], 4), [0.07, 0.075, 0.045, 0], "plomien", sides=4, flat=0.6, up=(0, 0, 1), caps=(False, False), e=lambda t: min(1, 1.08 - 0.78 * t))
    if low:
        a.paint(low, lambda p: p[1] < 0.5)
        b.paint(low, lambda p: p[1] < 0.36)
    return join(a, b)


MOTIF = dict(spur=flame_, noble=lambda: flame_("zloto"), trim="zloto", gem="zar", glow="zar", cloth=None)
SPOTS = {
    "sword1h": dict(blade=[(0.86, -0.19, 0.18, 0.055), (1.5, -0.19, 0.15, 0.05), (2.1, -0.16, 0.19, 0.045), (2.6, -0.1, 0.12, 0.04), (3.02, 0.08, 0.09, 0.02)], guard=0.44, r=0.1, neck=0.33),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.33),
    "sword2h": dict(blade=[(1.5, -0.17, 0.17, 0.06), (2.6, -0.16, 0.16, 0.054), (3.74, -0.14, 0.14, 0.042), (4.16, 0, 0, 0.01)], guard=1.05, r=0.095, neck=0.92),
    "axe1h": dict(socket=1.3, r=0.1), "mace1h": dict(socket=1.4, r=0.1), "flail1h": dict(socket=0.74, r=0.1, centre=FLAIL, R=0.34),
    "scepter": dict(socket=1.0, r=0.09, wings=0), "wand": dict(socket=0.92, r=0.085, hands=0.42), "axe2h": dict(socket=2.36, r=0.095, hands=1.2),
    "hammer2h": dict(socket=2.6, cheek=0.32, r=0.1, hands=1.2), "spear2h": dict(socket=2.5, r=0.085, hands=1.15), "staff": dict(socket=2.36, r=0.095, hands=0.7, wing_out=0.48, wing_y=2.72),
    "runestaff": dict(socket=2.3, r=0.095, hands=0.7), "holystaff": dict(socket=2.3, r=0.09, hands=0.7, wings=90, wing_out=0.4, wing_y=2.42),
    "shortbow": dict(limb=limb_("shortbow"), r=0.1, string=(-0.5, 1.42)), "bow": dict(limb=limb_("bow"), r=0.1, string=(-0.45, 1.84)), "longbow": dict(limb=limb_("longbow"), r=0.09, string=(-0.52, 2.38)),
    "crossbow": dict(front=1.42, tip=(0.03, 0.72, 0.96), top=0.15), "heavycrossbow": dict(front=1.7, tip=(0.0, 0.86, 1.12), top=0.18),
    "tome": dict(face=0.19), "quiver": dict(rim=0.55, sink=0.7), "orb": dict(rim=-0.22), "relic": dict(rim=0.16),
}
