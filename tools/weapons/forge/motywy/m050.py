"""Tier 50, the raptor hunters of the Scorched Wastes: warm grey steel forged into feathers and talons, windows of copper, amber eyes,
leopard hide and flight feathers dipped in fire. Spur of the ornaments: a flight feather."""
import math

import geo
from geo import *
from mats import *

TIER = 50
MATS = {
    "stal": metal("#7c746b", lo="#221d1a", wear="#d8cdbc", edge="#e6dccb", hammer=0.35, rough=0.36),
    "piorost": metal("#786f65", lo="#251f1b", wear="#d3c7b5", edge="#e8decd", engrave=0.55, pattern="feathers", scale=1.15, hammer=0.2, rough=0.34),
    "wic": metal("#554c44", lo="#171210", wear="#c2b5a2", engrave=0.12, scale=0.5, hammer=0.4, rough=0.42),
    "czern": metal("#3b332e", lo="#0f0b0a", wear="#97897a", hammer=0.6, rough=0.5),
    "miedz": metal("#b34d18", lo="#3f1406", wear="#ff9a4e", edge="#ffb46a", engrave=0.25, scale=0.5, hammer=0.45, rough=0.36, metallic=0.55),
    "zlota": metal("#c98a35", lo="#5a2f0c", wear="#ffe09a", edge="#fff0c8", engrave=0.4, pattern="feathers", scale=0.8, hammer=0.15, rough=0.28, metallic=0.6),
    "piorom": metal("#b8501c", lo="#4a1606", wear="#ffab5c", edge="#ffb868", engrave=0.6, pattern="feathers", scale=1.0, hammer=0.1, rough=0.3, metallic=0.5),
    "bursztyn": gem("#dd4a06", lo="#6b1602", core="#ffa62e", veins=0.6, scale=0.55),
    "zar": gem("#ff7a14", lo="#c93c04", core="#ffdc86", veins=0.6, scale=0.8),
    "luska": scales("#54402f", lo="#120c09", wear="#d8742e", size=0.085, metallic=0.3, rough=0.4),
    "luskam": scales("#8a3a14", lo="#1f0b05", wear="#e08a48", size=0.075, metallic=0.35, rough=0.38),
    "skora": leather("#6d2e18", lo="#1b0a06", wear="#b5653a", wrap=0.11),
    "hebel": leather("#3f281c", lo="#140b08", wear="#8a6344", grain=0.2),
    "pantera": leather("#a97e4b", lo="#6b4524", wear="#dcb67c", grain=0.15),
    "cetka": leather("#38200f", lo="#0f0704", wear="#4a2e1c", grain=0.1),
    "drewno": wood("#4a3123", lo="#170d09", wear="#8a6547"),
    "kosc": bone("#cbb48c", lo="#6a4f33", wear="#f5ead0", cracks=0.3, rings=0.25),
    "pioro": feather("#5a473b", lo="#1c1411", tip="#e04c08"),
    "piorob": feather("#4b3d35", lo="#1a1311", tip="#d9c4a0"),
    "dutka": bone("#b79e78", lo="#5c452e", cracks=0.1),
    "wstazka": cloth("#8a3312", lo="#35100a", wear="#d2703a"),
    "kartki": paper("#c9ac78", lo="#7a5a34"),
    "ciecwa": leather("#b0522a", lo="#5c2410", grain=0.1),
}
for _k, _d in dict(piorost=1.1, stal=0.85, wic=0.6, czern=0.5, skora=0.8, hebel=0.4, drewno=0.4, pantera=0.7, cetka=0.25, kosc=0.7, pioro=1.3, piorob=1.3, dutka=0.6,
                   luska=1.2, luskam=1.2, kartki=0.3).items():
    MATS[_k]["density"] = _d

band_, turned_ = shared(band), shared(turned)


# ------------------------------------------------------------------------------------------------ feathers

def vane(st, mat, shaft="dutka", t=0.02, sw=0.012, cup=0.08, q=0.7):
    """A feather along +Y from stations [(y, axis x, left width, right width, e), ...]; the last one ends in a point. The four half vanes share one
    chart whose X runs from the shaft outwards, so the barbs slant away from it on both sides. e = 1 the vane's colour, 0 its tip's colour.
    cup = how far the rims fall behind the shaft (share of the width). shaft=None: a plain ridge, cheaper."""
    n = len(st)
    V, right = [], max(a[3] for a in st) >= max(a[2] for a in st)
    k = 6
    for y, c, l, r, _ in st:
        s = min(sw, l * 0.6, r * 0.6) if shaft else 0.0
        z = lambda w: -cup * w * 1.6
        V += [(c - l, y, z(l)), (c - s, y, t), (c + s, y, t), (c + r, y, z(r)), (c - s, y, -t), (c + s, y, -t)]
    out = Mesh()
    out.V = np.array(V, float)
    ch, cs = next(geo._ids), next(geo._ids)

    def quad(i, a, b, rev, wide, chart, twin, m):
        """a, b = columns (inner, outer) of a strip."""
        f = [i * k + a, i * k + b, (i + 1) * k + b, (i + 1) * k + a]
        uv = []
        for j in (i, i + 1):
            y, c, l, r, _ = st[j]
            w = wide(l, r)
            uv.append(((0, y * q), (w * q, y * q)))
        uv = [uv[0][0], uv[0][1], uv[1][1], uv[1][0]]
        e = [st[i][4], st[i][4], st[i + 1][4], st[i + 1][4]]
        if rev:
            f, uv, e = f[::-1], uv[::-1], e[::-1]
        out.F.append(tuple(f)), out.UV.append(uv), out.E.append(e), out.M.append(m), out.C.append(chart), out.T.append(twin), out.S.append(True)
    for i in range(n - 1):
        quad(i, 2, 3, False, lambda l, r: r, ch, not right, mat)
        quad(i, 1, 0, True, lambda l, r: l, ch, right, mat)
        quad(i, 5, 3, True, lambda l, r: r, ch, True, mat)
        quad(i, 4, 0, False, lambda l, r: l, ch, True, mat)
        if shaft:
            quad(i, 1, 2, False, lambda l, r: sw * 2, cs, False, shaft)
            quad(i, 4, 5, True, lambda l, r: sw * 2, cs, True, shaft)
    return out.weld()


@shared
def feather_(kind="z", bend=0.16):
    """A hanging flight feather a stud long: z = dark with a burning tip, j = barred with cream."""
    mat = "pioro" if kind == "z" else "piorob"
    y = [0, 0.1, 0.17, 0.36, 0.5, 0.53, 0.72, 0.88, 1.0]
    l = [0.014, 0.016, 0.085, 0.12, 0.125, 0.12, 0.095, 0.05, 0.0]
    r = [0.014, 0.016, 0.12, 0.18, 0.19, 0.115, 0.155, 0.08, 0.0]
    e = [1, 1, 1, 1, 0.9, 0.85, 0.5, 0.1, 0.0] if kind == "z" else [1, 1, 1, 0.0, 1, 1, 0.0, 1, 1]
    return vane([(a, bend * a * a, b, c, d) for a, b, c, d in zip(y, l, r, e)], mat)


def dots(places, seed=0):
    """Leopard spots: [(x, y, radius), ...] flat faces on the XY plane looking at +Z."""
    rng = random.Random(seed)
    out = []
    for i, (x, y, r) in enumerate(places):
        one = _spot(i % 3)
        out.append(one.scale(r, r * rng.uniform(0.6, 1.5), 1).turn(z=rng.uniform(0, 360)).move(x, y, 0))
    return join(*out)


@shared
def _spot(k):
    p = [[(1.0, 0.0), (0.55, 0.75), (-0.35, 0.9), (-1.0, 0.1), (-0.5, -0.8), (0.5, -0.7)], [(1.0, 0.25), (0.2, 0.95), (-0.8, 0.55), (-0.95, -0.4), (-0.1, -0.35), (0.6, -0.75)],
         [(0.9, 0.3), (0.25, 0.6), (-0.7, 0.75), (-1.0, 0.0), (-0.15, -0.8), (0.7, -0.6)]][k]
    m = Mesh()
    pts, tri = geo._cut(poly(p))
    m.add([(a, b, 0) for a, b in pts], [list(f) for f in tri], [[(pts[j][0] * 0.05, pts[j][1] * 0.05) for j in f] for f in tri], [[1] * 3] * len(tri), "cetka")
    return m


@shared
def strap_(l=0.5):
    """A strip of leopard hide hanging from the origin, torn to two points."""
    p = [(0.02, 0), (0.05, -0.1), (0.062, -0.3), (0.07, -0.55), (0.085, -0.8), (0.03, -1.0), (0.015, -0.86), (-0.03, -0.95), (-0.075, -0.78), (-0.06, -0.5), (-0.055, -0.25), (-0.045, -0.1), (-0.02, 0)]
    s = [(-0.02, -0.17), (0.028, -0.3), (-0.022, -0.42), (0.03, -0.55), (-0.035, -0.64), (0.035, -0.76), (-0.03, -0.84)]
    s = [(x, y * l * 1.0, 0.021) for x, y in s]
    d = dots(s, seed=4)
    m = join(plate(poly([(x, y * l) for x, y in p]), 0.012, "pantera", bevel=0), d.move(0, 0, 0.014), d.copy().turn(y=180))
    return m.warp(lambda V: np.stack([V[:, 0] + 0.03 * np.sin(V[:, 1] / l * 5), V[:, 1], V[:, 2] + 0.035 * np.sin(V[:, 1] / l * 7)], 1))


def hang(at, items, lean=30, turn=-20, w=1.0):
    """A bunch from one copper knot, swinging out towards +X: items = [(kind z / j / p, length, spread in degrees, cord), ...]."""
    out = [ball(0.042, "miedz", sides=6, rings=4)]
    for i, (kind, l, s, *c) in enumerate(items):
        c = c[0] if c else 0.03
        if kind == "p":
            m = strap_(0.5).scale(1.05 * w, l / 0.5, 1)
        else:
            m = join(feather_(kind).scale(l * w * 1.08, l, l * w).turn(z=180, y=180 if i % 2 else 0), turned_([(0.0, 0.03), (0.026, 0.0), (0.03, -0.05), (0.02, -0.09), (0, -0.1)], "miedz", sides=5))
        m.turn(y=(18, -26, 34, -14, 8)[i % 5]).move(0, -c, 0)
        if c > 0.05:
            m = join(m, sweep(line((0, 0, 0), (0, -c, 0), 2), 0.012, "hebel", sides=4, caps=(False, False)))
        out.append(m.turn(x=s * 0.35 * (1 if i % 2 else -1)).turn(z=lean + s))
    return join(*out).turn(y=turn).move(*at)


def outline(*parts):
    """Smoothed stretches of points joined to one closed outline."""
    out = []
    for q in parts:
        out += [tuple(a[:2]) for a in curve(q, 2 * len(q) - 1)][:-1]
    return out


def barbs(l, w, bend=0.0, cuts=((0.42, 1), (0.6, -1), (0.7, 1)), depth=0.5, belly=0.45, root=0.3):
    """Outline of a feather cut from steel: l long, w half wide, its vane split into barbs at the cuts [(share, side), ...]."""
    def W(s):
        return w * (root + (1 - root) * math.sin(math.pi / 2 * s / belly)) if s < belly else w * max(0, 1 - ((s - belly) / (1 - belly)) ** 1.7)

    def at(s, x):
        return bend * s * s + x, s * l
    sides = {}
    for g in (1, -1):
        mine = [c for c, q in cuts if q == g]
        pts = []
        for s in (0, 0.14, 0.28, 0.45, 0.62, 0.78, 0.9):
            if all(not (c - 0.08 < s < c + 0.1) for c in mine):
                pts.append((s, W(s)))
        for c in mine:
            pts += [(c, W(c) * 1.05, 0), (c - 0.07, W(c) * (1 - depth), 1), (c + 0.07, W(c + 0.07) * 0.97, 2)]
        # the barb's point first, then back into the slit, then on
        pts.sort(key=lambda p: next((c + 0.001 * p[2] for c in mine if len(p) > 2 and abs(p[0] - c) < 0.09), p[0]))
        sides[g] = [at(p[0], g * p[1]) for p in pts]
    return poly(sides[1] + [at(1, 0)] + sides[-1][::-1])


@shared
def steelf(l, w, bend=0.0, t=0.035, mat="piorost", bevel=0.035, cuts=((0.42, 1), (0.6, -1), (0.7, 1)), quill="miedz", edge="stal", belly=0.45, root=0.3):
    """A feather of steel with a copper quill, along +Y from the origin."""
    m = plate(barbs(l, w, bend, cuts, belly=belly, root=root), t, mat, bevel=bevel, edge=edge)
    if quill:
        m = join(m, sweep([v3(bend * s * s, s * l, 0) for s in (-0.02, 0.3, 0.55, 0.8)], lambda s: t * 1.35 * (1 - s) ** 0.6, quill, sides=4, caps=(False, False)))
    return m


# ------------------------------------------------------------------------------------------------ steel, amber, hafts

@shared
def talon(l, r, bend=0.5, mat="stal", n=7, sides=6):
    """A claw from the origin along +Y, hooked towards +X."""
    return horn([(0, 0, 0), (-bend * l * 0.3, l * 0.42, 0), (-bend * l * 0.1, l * 0.8, 0), (bend * l * 0.45, l, 0)], r, mat, n=n, sides=sides, power=0.7)


def tendril(pts, r, mat="wic", n=9, sides=5, **kw):
    return horn(pts, r, mat, sides=sides, n=n, power=0.6, **kw)


ALM = [(0, 1.0), (-0.36, 0.55), (-0.5, 0.0), (-0.36, -0.55), (0, -1.0), (0.36, -0.55), (0.5, 0.0), (0.36, 0.55)]


@shared
def amber(h, rim=1.3):
    """An almond of amber in a steel setting, h = half its height, standing along Y on the XY plane, looking at +Z."""
    s = [(x, y) for x, y in ALM]
    return join(turned([(h, 0), (h * 0.72, h * 0.3), (h * 0.0, h * 0.42)], "bursztyn", section=s, smooth=False, e=0.6),
                turned([(h * 1.5, -h * 0.25), (h * rim * 1.08, h * 0.16), (h * 0.95, h * 0.1)], "stal", section=s, e=0.6)).turn(x=90).scale(-1, 1, 1)


def ambers(h, x, y, z, rim=1.3):
    return join(amber(h, rim).move(x, y, z), amber(h, rim).turn(y=180).move(x, y, -z))


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 5), r, mat, sides=10, caps=(False, False))


def ring_(r, y, h=0.08, mat="wic"):
    return band_(r, 0, h, mat, sides=9).move(0, y, 0)


@shared
def vine_(l, r, turns, w, start, mat):
    return sweep(spiral(0, l, r, turns, max(7, int(abs(turns) * 8)), start=start), lambda t: w * (0.35 + 0.65 * math.sin(math.pi * min(1, max(0, t))) ** 0.5), mat, sides=4, caps=(False, False))


def vines(a, b, r, turns=1.0, w=0.022, mat="wic", start=0):
    """Two steel shoots wound round a haft against each other."""
    return join(vine_(b - a, r, turns, w, start, mat), vine_(b - a, r, -turns, w, start + 180, mat)).move(0, a, 0)


@shared
def calyx(r, l, n=4, lean=0.45, mat="wic", w=0.42):
    """Pointed steel leaves standing round a haft of radius r: from the origin up."""
    leaf_ = plate(poly([(-0.6 * w * l, 0), (0.6 * w * l, 0), (0.75 * w * l, 0.35 * l), (0.3 * w * l, 0.72 * l), (0, l), (-0.3 * w * l, 0.72 * l), (-0.75 * w * l, 0.35 * l)]), 0.02, mat, bevel=0.028, edge="stal")
    leaf_.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + r + lean * l * (V[:, 1] / l) ** 1.8 - V[:, 0] ** 2 * 1.2], 1))
    return ring(leaf_, n)


@shared
def foot(r, l):
    """The end of a haft: an amber eye held by four talons that meet in a point; from the origin down, l long."""
    return join(turned([(r, 0.02), (r * 1.3, -0.02), (r * 1.12, -0.07), (r * 0.7, -0.1)], "wic", sides=8),
                turned([(r * 0.6, -0.06), (r * 0.95, -l * 0.42), (r * 0.5, -l * 0.7), (0, -l * 0.86)], "bursztyn", sides=6, smooth=False),
                ring(tendril([(r * 0.95, -0.04, 0), (r * 1.5, -l * 0.36, 0), (r * 0.95, -l * 0.7, 0), (0.0, -l, 0)], r * 0.42, "stal", n=6, sides=4), 4, start=45))


@shared
def eagle(tris=300):
    """A raptor's head of steel a stud long: it looks along +X, its crown towards +Y, the neck comes from below and behind; a copper beak."""
    def f(x, y, z):
        a = np.abs(z)
        d = soft(egg(x, y, a, (0.0, 0.05, 0), (0.33, 0.25, 0.22)), rod(x, y, z, (-0.05, 0.0, 0), (-0.3, -0.42, 0), 0.22, 0.27), k=0.1)
        d = soft(d, rod(x, y, z, (0.2, 0.05, 0), (0.46, 0.05, 0), 0.17, 0.125), k=0.05)
        d = soft(d, rod(x, y, z, (0.46, 0.05, 0), (0.62, -0.06, 0), 0.12, 0.08), rod(x, y, z, (0.62, -0.06, 0), (0.64, -0.3, 0), 0.075, 0.012), k=0.04)
        d = soft(d, rod(x, y, z, (0.15, -0.14, 0), (0.46, -0.14, 0), 0.1, 0.045), rod(x, y, a, (0.36, 0.17, 0.09), (-0.2, 0.27, 0.19), 0.05, 0.05), k=0.04)
        return carve(d, egg(x, y, a, (0.17, 0.07, 0.24), (0.11, 0.07, 0.08)), k=0.03)
    m = field(f, (-0.65, -0.75, -0.35), (0.75, 0.4, 0.35), "piorost", step=0.04, tris=tris)
    m.paint("miedz", lambda p: p[0] > 0.37 and p[1] < 0.22)
    return join(m, mirror(ball(0.055, "zar", at=(0.17, 0.07, 0.175), sides=7, rings=4), "z"),
                *[steelf(l, 0.1, 0.1, 0.025, quill=None, cuts=((0.55, 1),)).turn(z=a).move(x, y, 0) for l, a, x, y in ((0.55, 74, -0.1, 0.24), (0.5, 104, -0.24, 0.06), (0.4, 134, -0.34, -0.14))],
                *[mirror(steelf(0.42, 0.09, 0.08, 0.02, quill=None, cuts=((0.55, 1),)).turn(z=100 + i * 26).move(-0.16 - 0.08 * i, 0.1 - 0.19 * i, 0.2), "z") for i in range(2)])


def sized(m, k):
    """A piece built big and scaled by k: its charts brought to its true size."""
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m.scale(k)


# ------------------------------------------------------------------------------------------------ one hand

SWORD = [(0.5, -0.1, 0.1, 0.06), (0.7, -0.075, 0.075, 0.06), (1.0, -0.085, 0.09, 0.058), (1.36, -0.14, 0.14, 0.055), (1.44, -0.2, 0.15, 0.054), (1.5, -0.135, 0.16, 0.053),
         (1.8, -0.17, 0.2, 0.05), (1.86, -0.175, 0.265, 0.05), (1.93, -0.18, 0.19, 0.049), (2.14, -0.2, 0.21, 0.045), (2.2, -0.26, 0.21, 0.044), (2.27, -0.185, 0.21, 0.043),
         (2.6, -0.12, 0.2, 0.034), (3.05, 0.13, 0.13, 0.008)]


def sword1h():
    # the blade is a flight feather: a slim quill below, a vane split into barbs above
    arm = horn([(0.02, 0.44, 0), (0.26, 0.45, 0), (0.45, 0.34, 0), (0.48, 0.12, 0), (0.36, 0.0, 0)], 0.085, "stal", n=9, sides=6, flat=0.8, power=0.5)
    return join(
        grip(-0.36, 0.34), vines(-0.34, 0.3, 0.103, 0.9, 0.018, "miedz"),
        blade(SWORD, "piorost", edge="stal", bevel=0.4),
        sweep([v3(x, y, 0) for x, y in ((0, 0.5), (0, 0.9), (0.0, 1.4), (0.01, 1.9), (0.02, 2.3))], [0.07, 0.066, 0.06, 0.05, 0.02], "miedz", sides=6, caps=(False, False)),
        *[tendril([(s * 0.09, 0.5, 0.03), (s * 0.02, 0.72, 0.075), (-s * 0.09, 0.98, 0.05), (-s * 0.03, 1.3, 0.066)], 0.03, "stal", n=8, sides=4).scale(1, 1, z) for s in (1, -1) for z in (1, -1)],
        arm, arm.copy().turn(z=180, at=(0, 0.44, 0)),
        turned([(0.1, 0.3), (0.15, 0.34), (0.13, 0.42), (0.16, 0.5), (0.1, 0.58)], "wic", sides=8), ambers(0.095, 0, 0.45, 0.125),
        # the pommel: an amber eye between two hooks
        turned([(0.1, 0.02), (0.13, -0.02), (0.1, -0.07), (0.13, -0.16), (0.1, -0.26), (0, -0.33)], "wic", at=(0, -0.35, 0), sides=8), ambers(0.08, 0, -0.51, 0.1),
        tendril([(-0.05, -0.38, 0), (-0.2, -0.44, 0), (-0.22, -0.6, 0), (-0.12, -0.7, 0)], 0.05, "stal", n=7),
        hang((0.1, -0.5, 0.0), [("j", 0.62, 12), ("z", 0.7, -8), ("p", 0.42, -30)], lean=52),
    )


def saber_stations():
    st = []
    for i in range(15):
        s = i / 14
        c = 0.02 + 0.34 * math.sin(2.2 * s) - 0.7 * s ** 2.4
        w = 0.085 + 0.045 * math.sin(math.pi * min(1, s / 0.7) / 2) if s < 0.7 else 0.13 * (1 - ((s - 0.7) / 0.3) ** 1.5)
        st.append((0.42 + 2.54 * s, c - w, c + w, 0.05 * (1 - 0.6 * s)))
    return st


def saber1h():
    st = saber_stations()
    mid = lambda i, k=0.5: (st[i][1] * (1 - k) + st[i][2] * k, st[i][0])
    # barbs of a feather rise from the blade's back near the hand
    back = join(*[steelf(l, 0.055, -0.05, 0.03, quill=None, cuts=((0.6, -1),), belly=0.35).turn(z=a).move(st[i][1] + 0.05, st[i][0] - 0.05, 0) for i, l, a in ((1, 0.46, 24), (3, 0.4, 14), (5, 0.32, 2))])
    bow_ = curve([(0.08, 0.42, 0), (0.33, 0.4, 0), (0.45, 0.16, 0), (0.38, -0.16, 0), (0.2, -0.36, 0), (0.05, -0.42, 0)], 12)
    return join(
        grip(-0.38, 0.34, 0.098), vines(-0.36, 0.3, 0.1, 0.9, 0.018, "miedz", 40),
        blade(st, "piorost", edge="stal", single=True, bevel=0.6), back,
        sweep([v3(*mid(i, 0.36), 0) for i in range(0, 9)], [0.066, 0.06, 0.055, 0.05, 0.02], "miedz", sides=5, caps=(False, False)),
        # the shell: a feather bent round the knuckles
        sweep(bow_, lambda t: 0.035 + 0.025 * math.sin(math.pi * t), "stal", sides=6, flat=1.5, up=(0, 0, 1)),
        plate(poly([tuple(p[:2]) for p in bow_[1:8]] + [(0.3, -0.08), (0.3, 0.04), (0.2, 0.06), (0.24, 0.17), (0.13, 0.2), (0.17, 0.3)]), 0.026, "miedz", bevel=0.014, sharp=False),
        tendril([(0.42, 0.3, 0), (0.55, 0.36, 0), (0.6, 0.5, 0)], 0.045, "stal", n=5), tendril([(0.45, 0.12, 0), (0.58, 0.12, 0), (0.66, 0.22, 0)], 0.04, "stal", n=5),
        tendril([(-0.02, 0.4, 0), (-0.2, 0.4, 0), (-0.3, 0.52, 0), (-0.26, 0.68, 0)], 0.06, "stal", n=7),
        turned([(0.1, 0.3), (0.15, 0.34), (0.12, 0.42), (0.14, 0.48), (0.08, 0.56)], "wic", sides=8), ambers(0.08, 0.0, 0.42, 0.115),
        turned([(0.1, 0.02), (0.13, -0.03), (0.12, -0.11), (0.06, -0.17), (0, -0.19)], "wic", at=(0, -0.38, 0), sides=8),
        hang((0.05, -0.48, 0.0), [("z", 0.7, 4), ("j", 0.62, -14), ("p", 0.4, -40), ("z", 0.55, 20)], lean=72),
    )


def haft(r, *parts, sides=9):
    return join(*[sweep(line((0, a, 0), (0, b, 0), 3), r + (0.012 if m in ("skora", "luskam") else 0), m, sides=sides) for a, b, m in parts])


def axe1h():
    y = 1.62
    # one wing: a long ground edge over three steel primaries
    edge = poly(outline([(0.3, 0.7), (0.68, 0.5), (0.9, 0.18), (0.95, -0.22), (0.86, -0.64), (0.58, -1.06)], [(0.58, -1.06), (0.67, -0.62), (0.65, -0.24), (0.52, 0.1), (0.34, 0.3), (0.14, 0.36)], [(0.14, 0.36), (0.22, 0.52), (0.3, 0.7)]))
    prim = [steelf(l, w, b, 0.032, mat="miedz", cuts=((0.4, 1), (0.6, 1)), quill="stal").turn(z=-a).move(0.04, y + dy, 0) for l, w, b, a, dy in
            ((0.74, 0.13, 0.05, 72, 0.16), (0.84, 0.13, 0.05, 92, 0.06), (0.94, 0.12, 0.05, 113, -0.04))]
    return join(
        haft(0.09, (-0.36, 0.48, "skora"), (0.48, 1.5, "drewno")), vines(0.55, 1.06, 0.098, 1.1, 0.026), ring_(0.1, 0.5), ring_(0.1, 1.1, 0.1),
        turned([(0.1, 0), (0.14, 0.04), (0.12, 0.1), (0.15, 0.26), (0.13, 0.46), (0.16, 0.54), (0.09, 0.62), (0, 0.72)], "wic", at=(0, 1.26, 0), sides=8, flat=0.9),
        *prim, plate(edge, 0.05, "piorost", bevel=0.075, edge="stal").move(0.02, y, 0),
        tendril([(0.06, y - 0.2, 0), (0.24, y - 0.24, 0), (0.44, y - 0.12, 0), (0.62, y - 0.24, 0)], 0.05, "stal", n=8),
        tendril([(0.05, y + 0.26, 0), (0.18, y + 0.36, 0), (0.24, y + 0.56, 0), (0.14, y + 0.7, 0)], 0.075, "stal", n=8),
        # the beak behind
        horn([(-0.05, y + 0.06, 0), (-0.25, y + 0.2, 0), (-0.4, y + 0.38, 0), (-0.38, y + 0.62, 0)], 0.12, "stal", n=8, flat=0.7),
        tendril([(-0.1, y - 0.12, 0), (-0.26, y - 0.14, 0), (-0.36, y - 0.28, 0)], 0.055, "stal", n=5),
        ambers(0.12, 0.0, y + 0.06, 0.125),
        foot(0.1, 0.3).move(0, -0.34, 0),
        hang((0.1, -0.3, 0.02), [("z", 0.6, 8), ("j", 0.58, -16), ("p", 0.44, 26)], lean=62),
    )


def mace1h():
    # six steel feathers curl outwards round a copper heart; one stands taller and hooks over
    f = steelf(0.84, 0.19, 0.4, 0.042, cuts=((0.46, 1), (0.68, 1)), quill="miedz", root=0.45, belly=0.55)
    return join(
        haft(0.092, (-0.32, 0.5, "skora"), (0.5, 1.3, "drewno")), vines(0.55, 1.05, 0.1, 0.8, 0.026), ring_(0.1, 0.5), ring_(0.1, 1.1, 0.1),
        turned([(0.1, 0), (0.15, 0.05), (0.12, 0.12), (0.16, 0.22), (0.12, 0.3)], "wic", at=(0, 1.12, 0), sides=9),
        turned([(0.1, 0), (0.17, 0.2), (0.2, 0.4), (0.13, 0.55), (0.0, 0.7)], "bursztyn", at=(0, 1.32, 0), sides=7, smooth=False),
        ring(f.turn(z=-6).move(0.16, 1.26, 0), 6),
        horn([(-0.34, 1.62, 0), (-0.52, 1.92, 0), (-0.44, 2.18, 0), (-0.16, 2.24, 0)], 0.1, "stal", n=8, flat=0.7),
        ring(talon(0.34, 0.045, -0.7, "stal", n=5, sides=5).turn(z=-30).move(0.12, 1.28, 0), 6, start=30),
        foot(0.1, 0.32).move(0, -0.32, 0),
        hang((0.09, -0.3, 0.05), [("z", 0.58, 6), ("j", 0.54, -14), ("p", 0.46, 24)], lean=62), hang((-0.07, -0.3, -0.06), [("z", 0.46, 0)], lean=52, turn=160),
    )


def flail1h():
    c = v3(0.5, 1.22, 0)
    petal = plate(barbs(0.72, 0.17, 0.0, cuts=((0.62, 1), (0.62, -1)), depth=0.4, root=0.4), 0.03, "piorost", bevel=0.03, edge="stal", strips=0)

    def cup(V):
        s = V[:, 1] / 0.72
        return np.stack([V[:, 0], V[:, 1], V[:, 2] + 0.05 + 1.0 * s - 1.1 * s ** 2.0 + 0.42 * s ** 6 - V[:, 0] ** 2 * 1.5], 1)
    petal.warp(cup)
    return join(
        haft(0.095, (-0.3, 0.5, "skora"), (0.5, 0.9, "wic")), vines(-0.28, 0.46, 0.106, 1.2, 0.018, "miedz"), ring_(0.104, 0.5, 0.09),
        turned([(0.1, 0), (0.15, 0.05), (0.12, 0.14), (0.07, 0.24), (0, 0.27)], "wic", at=(0, 0.8, 0), sides=8), calyx(0.1, 0.3, 4, 0.35).move(0, 0.74, 0),
        torus(0.07, 0.026, "stal", at=(0, 1.1, 0), axis="z", n=10, sides=5),
        chain(curve([(0, 1.12, 0), (0.0, 1.5, 0), (0.1, 1.86, 0), (0.28, 2.0, 0), (0.44, 1.9, 0), (0.5, 1.68, 0)], 16), "wic", link=0.14, r=0.028),
        # the head hangs like a bud: steel feathers over an amber heart, their tips turned out
        turned([(0, 0.24), (0.09, 0.2), (0.07, 0.14), (0.14, 0.08), (0.1, 0.02)][::-1], "wic", at=c + v3(0, 0.26, 0), sides=8),
        turned([(0.0, -0.44), (0.13, -0.2), (0.19, 0.05), (0.15, 0.24), (0.06, 0.34)], "bursztyn", at=c, sides=8, smooth=False),
        ring(petal.turn(z=180).move(0, 0.34, 0), 5).move(*c),
        ring(talon(0.3, 0.05, 0.9, "stal", n=5, sides=5).turn(z=-100).move(0.2, 0.2, 0), 5, start=54).move(*c),
        ring(talon(0.3, 0.042, 0.6, "stal", n=5, sides=5).turn(z=-150).move(0.21, -0.14, 0), 5, start=18).move(*c),
        turned([(0, -0.66), (0.05, -0.46), (0.09, -0.36), (0.05, -0.28)], "stal", at=c, sides=5),
        # feathers for a pommel
        turned([(0.1, 0.02), (0.14, -0.03), (0.11, -0.1), (0.05, -0.14)], "wic", at=(0, -0.28, 0), sides=8),
        *[feather_(k).scale(l, l, l).turn(z=180, y=a).turn(z=b).move(0.02 * math.cos(a), -0.32, 0.03 * math.sin(a)) for k, l, a, b in
          (("z", 0.32, 10, 56), ("z", 0.46, 90, 84), ("j", 0.36, 170, 66), ("z", 0.22, 250, 20))],
    )


def scepter():
    return join(
        haft(0.082, (-0.34, 0.42, "skora"), (0.42, 1.16, "drewno")), vines(0.46, 1.0, 0.09, 0.9, 0.024), ring_(0.09, 0.42), ring_(0.088, 1.04, 0.09),
        calyx(0.08, 0.34, 4, 0.5).move(0, 1.0, 0), turned([(0.08, 0), (0.13, 0.06), (0.09, 0.14)], "wic", at=(0, 1.1, 0), sides=8),
        ball(0.21, "bursztyn", at=(0, 1.46, 0), sides=14, rings=9),
        *[steelf(0.56, 0.1, 0.0, 0.03, cuts=((0.6, 1),), quill=None).warp(lambda V: np.stack([V[:, 2] + 0.1 + 0.62 * V[:, 1] - 0.62 * V[:, 1] ** 2 + 0.55 * V[:, 1] ** 4, V[:, 1], V[:, 0]], 1)).flip().move(0, 1.2, 0).turn(y=a)
          for a in (45, 135, 225, 315)],
        # one claw rises over the amber like a beak
        horn([(-0.14, 1.22, 0), (-0.33, 1.42, 0), (-0.27, 1.72, 0), (-0.02, 1.9, 0), (0.2, 1.8, 0)], 0.075, "stal", n=11, power=0.55),
        horn([(0.13, 1.22, 0), (0.32, 1.36, 0), (0.36, 1.56, 0), (0.28, 1.7, 0)], 0.055, "stal", n=8),
        # the foot opens into leaves of steel
        turned([(0.09, 0.02), (0.12, -0.02), (0.07, -0.1), (0.05, -0.2), (0, -0.4)], "bursztyn", at=(0, -0.28, 0), sides=6), calyx(0.07, 0.28, 3, 0.7, w=0.5).turn(x=180).move(0, -0.3, 0),
        hang((0.12, 1.12, 0.04), [("z", 0.7, 4), ("z", 0.6, 26), ("j", 0.5, -14)], lean=22),
    )


def wand():
    # a quill to write spells with: the plume below the hand, the nib a claw round a flame of amber
    return join(
        grip(-0.27, 0.3, 0.092), vines(-0.24, 0.28, 0.096, 0.8, 0.018, "miedz"),
        turned([(0.095, 0.0), (0.12, 0.03), (0.09, 0.08), (0.11, 0.13), (0.06, 0.22)], "wic", at=(0, 0.28, 0), sides=8), ring(amber(0.05).move(0, 0.36, 0.09), 3),
        turned([(0.095, 0.03), (0.12, 0.0), (0.09, -0.05), (0.05, -0.08)], "wic", at=(0, -0.26, 0), sides=8),
        feather_("z", 0.16).scale(0.8, 0.345, 0.6).turn(z=180).turn(z=4).move(0, -0.18, 0.02), feather_("z", 0.16).scale(0.75, 0.42, 0.6).turn(z=180, y=20).turn(z=42).move(0.02, -0.18, 0.05),
        feather_("j", 0.16).scale(0.68, 0.4, 0.56).turn(z=180, y=-25).turn(z=-36).move(0, -0.18, -0.04),
        sweep(line((0, 0.44, 0), (0, 1.02, 0), 4), [0.06, 0.042, 0.05], "drewno", sides=7), vines(0.46, 1.0, 0.052, 1.0, 0.026, "stal"),
        tendril([(0.04, 0.72, 0), (0.12, 0.8, 0), (0.13, 0.92, 0)], 0.026, "stal", n=5), tendril([(-0.03, 0.84, 0), (-0.11, 0.92, 0), (-0.13, 1.04, 0)], 0.026, "stal", n=5),
        turned([(0.04, 0), (0.095, 0.12), (0.075, 0.24), (0, 0.42)], "bursztyn", at=(0.015, 0.99, 0), sides=6, smooth=False),
        horn([(-0.05, 0.94, 0), (-0.15, 1.1, 0), (-0.1, 1.33, 0), (0.05, 1.45, 0), (0.2, 1.4, 0)], 0.055, "stal", n=11, power=0.55, flat=1.6),
        horn([(0.05, 0.94, 0), (0.14, 1.06, 0), (0.13, 1.2, 0), (0.18, 1.28, 0)], 0.04, "stal", n=7, flat=1.4),
        mirror(horn([(0, 0.94, 0.05), (0.02, 1.04, 0.13), (0.02, 1.18, 0.09)], 0.04, "stal", n=6), "z"),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2 = [(1.28, -0.12, 0.12, 0.065), (1.55, -0.1, 0.1, 0.064), (1.8, -0.12, 0.12, 0.062), (1.9, -0.2, 0.13, 0.06), (1.98, -0.13, 0.13, 0.06), (2.3, -0.135, 0.14, 0.056), (2.4, -0.14, 0.215, 0.055), (2.48, -0.14, 0.14, 0.054),
          (3.2, -0.13, 0.15, 0.046), (3.7, -0.09, 0.15, 0.038), (4.05, 0.0, 0.13, 0.026), (4.3, 0.1, 0.1, 0.008)]


def sword2h():
    # the cross is a pair of narrow folded wings: three long primaries to each side
    wing = join(*[steelf(l, 0.1, b, 0.042, cuts=((0.55, s), (0.75, s)), belly=0.5, root=0.6).turn(z=-a).move(0.05, y, z) for l, b, a, y, z, s in
                  ((0.9, -0.2, 90, 1.17, 0.0, -1), (0.72, -0.12, 99, 1.07, 0.035, -1), (0.52, -0.06, 109, 0.99, -0.035, -1))])
    return join(
        grip(-0.72, 0.95, 0.095), vines(-0.7, -0.36, 0.1, 0.5, 0.02, "miedz"), vines(0.3, 0.9, 0.1, 0.7, 0.02, "miedz"), ring_(0.097, -0.34, 0.06), ring_(0.097, 0.28, 0.06), ring_(0.097, 0.92, 0.1),
        mirror(wing), mirror(tendril([(0.08, 1.2, 0), (0.22, 1.3, 0), (0.24, 1.48, 0), (0.14, 1.6, 0)], 0.05, "stal", n=7)),
        plate(poly([(-0.14, 0.94), (0.14, 0.94), (0.2, 1.1), (0.12, 1.28), (0, 1.52), (-0.12, 1.28), (-0.2, 1.1)]), 0.1, "wic", bevel=0.05, sharp=False), ambers(0.13, 0, 1.12, 0.1),
        blade(SWORD2, "piorost", edge="stal", bevel=0.42),
        sweep([v3(x, y, 0) for x, y in ((0, 1.3), (0, 1.9), (0.0, 2.5), (0.01, 3.1), (0.03, 3.5))], [0.075, 0.07, 0.064, 0.05, 0.02], "miedz", sides=6, caps=(False, False)),
        foot(0.095, 0.3).move(0, -0.7, 0),
        hang((0.07, -0.68, 0.03), [("z", 0.52, 14), ("j", 0.48, -10)], lean=34), hang((-0.07, -0.68, -0.03), [("z", 0.48, 8), ("p", 0.4, -12)], lean=30, turn=170),
    )


def axe2h():
    y = 2.78
    # two hooked moons joined to the haft by steel feathers only: the light falls through
    moon = poly([tuple(p[:2]) for p in curve([(0.26, 0.92), (0.66, 0.72), (0.93, 0.36), (1.0, -0.06), (0.88, -0.5), (0.5, -0.88)], 13)] + [tuple(p[:2]) for p in curve([(0.5, -0.88), (0.63, -0.46), (0.64, -0.06), (0.56, 0.36), (0.26, 0.92)], 10)][1:-1])
    side = join(plate(moon, 0.055, "piorost", bevel=0.075, edge="stal"),
                steelf(0.88, 0.11, 0.06, 0.045, cuts=((0.42, 1), (0.58, -1)), belly=0.4).turn(z=-80).move(0.04, 0.12, 0),
                steelf(0.72, 0.11, -0.08, 0.04, mat="miedz", cuts=((0.5, 1),), quill="stal").turn(z=-108).move(0.04, 0.0, 0),
                tendril([(0.06, 0.24, 0), (0.24, 0.32, 0), (0.46, 0.46, 0), (0.56, 0.62, 0)], 0.055, "stal", n=8), tendril([(0.06, -0.14, 0), (0.22, -0.24, 0), (0.44, -0.3, 0), (0.6, -0.5, 0)], 0.05, "stal", n=8))
    return join(
        haft(0.095, (-0.6, 1.15, "skora"), (1.15, 2.5, "drewno")), ring_(0.104, 0.42, 0.06), ring_(0.104, 1.16, 0.09), ring_(0.1, 1.68, 0.08), ring_(0.1, 2.34, 0.1), vines(1.2, 1.66, 0.102, 0.6, 0.026), vines(1.72, 2.3, 0.102, 0.7, 0.026),
        mirror(side.move(0, y, 0)),
        turned([(0.1, 0), (0.15, 0.06), (0.13, 0.16), (0.17, 0.34), (0.15, 0.56), (0.18, 0.66), (0.08, 0.8), (0, 1.12)], "wic", at=(0, 2.4, 0), sides=8),
        ambers(0.17, 0, y + 0.04, 0.14),
        foot(0.1, 0.42).move(0, -0.58, 0), ring(talon(0.24, 0.04, 0.6, "stal", n=5, sides=5).turn(z=-120).move(0.1, -0.6, 0), 4),
        hang((0.1, 2.3, 0.04), [("z", 0.62, 6), ("z", 0.5, -16)], lean=20), hang((0.1, 1.64, 0.04), [("z", 0.66, 10), ("j", 0.5, -12)], lean=22), hang((-0.09, 2.2, -0.04), [("p", 0.5, 0), ("j", 0.55, 18)], lean=16, turn=165),
    )


def hammer2h():
    y = 3.1
    b = lambda x0, x1, h, mat, bv=0.05: plate(box(x0, -h, x1, h), h, mat, bevel=bv, sharp=False, rim=h - bv).move(0, y, 0)
    return join(
        haft(0.095, (-0.55, 1.15, "skora"), (1.15, 2.75, "drewno")), ring_(0.104, 0.42, 0.06), ring_(0.104, 1.16, 0.09), ring_(0.1, 2.36, 0.1), vines(1.2, 1.75, 0.102, 0.7, 0.026), vines(1.78, 2.32, 0.102, 0.7, 0.026, start=60), ring_(0.1, 1.77, 0.07),
        turned([(0.1, 0), (0.16, 0.06), (0.13, 0.16), (0.2, 0.36)], "wic", at=(0, 2.5, 0), sides=8),
        # an eagle looks back over a square block of steel
        b(-0.2, 0.3, 0.23, "wic"), b(0.24, 0.62, 0.28, "miedz", 0.04), b(0.6, 0.7, 0.33, "wic", 0.03), b(0.7, 0.96, 0.38, "stal", 0.06), b(0.94, 1.0, 0.29, "stal", 0.03),
        copies(steelf(0.62, 0.1, 0.1, 0.03, cuts=((0.55, 1), (0.72, 1)), quill="miedz").turn(z=-72), [dict(move=(-0.02, y + dy, z)) for dy, z in ((0.2, 0.26), (0.0, 0.29), (0.2, -0.26), (0.0, -0.29))]),
        sized(eagle(), 1.02).scale(-1, 1, 1).turn(z=-8).move(-0.3, y + 0.26, 0),
        ambers(0.15, 0.02, y - 0.06, 0.25),
        turned([(0.1, 0.02), (0.13, -0.02), (0.11, -0.1), (0.16, -0.18), (0.1, -0.28), (0, -0.4)], "wic", at=(0, -0.52, 0), sides=6), ring(talon(0.22, 0.05, 0.7, "stal", n=5, sides=5).turn(z=-95).move(0.11, -0.66, 0), 4, start=45), ambers(0.07, 0, -0.68, 0.13),
        hang((0.1, 2.52, 0.05), [("z", 0.95, 2), ("z", 0.78, 24), ("j", 0.6, -16)], lean=16),
    )


def spear2h():
    # a flight feather for a head, with a slit vane; three bunches down the haft
    head = barbs(1.25, 0.2, 0.0, cuts=((0.26, 1), (0.26, -1), (0.46, 1), (0.5, -1)), depth=0.55, belly=0.3, root=0.35)
    return join(
        haft(0.082, (-1.45, -0.46, "drewno"), (-0.46, 1.1, "skora"), (1.1, 2.8, "drewno")), *[ring_(0.088, y, 0.07) for y in (-0.46, 0.44, 1.1, 1.75, 2.36)],
        vines(-1.3, -0.52, 0.09, 1.0, 0.022), vines(1.15, 1.72, 0.09, 0.8, 0.022), vines(1.8, 2.33, 0.09, 0.8, 0.022),
        turned([(0.085, 0), (0.13, 0.06), (0.1, 0.16), (0.12, 0.24), (0.06, 0.5)], "wic", at=(0, 2.5, 0), sides=8),
        plate(head, 0.06, "piorost", bevel=0.075, edge="stal").move(0, 2.76, 0), sweep(line((0, 2.8, 0), (0, 3.62, 0), 4), [0.075, 0.07, 0.05, 0.015], "miedz", sides=6, caps=(False, False)),
        mirror(tendril([(0.08, 2.66, 0), (0.24, 2.7, 0), (0.34, 2.86, 0), (0.3, 3.04, 0)], 0.055, "stal", n=8)), ambers(0.085, 0, 2.66, 0.1),
        turned([(0.085, 0.05), (0.115, 0), (0.09, -0.08), (0.07, -0.2), (0, -0.56)], "stal", at=(0, -1.42, 0), sides=6), ring(talon(0.24, 0.036, 0.6, "stal", n=5, sides=5).turn(z=-140).move(0.08, -1.42, 0), 3),
        hang((0.08, 2.42, 0.04), [("z", 0.82, 4), ("j", 0.62, 24)], lean=18), hang((0.08, 1.74, 0.04), [("j", 0.56, 6), ("p", 0.42, -14)], lean=20),
        hang((0.08, -0.52, 0.03), [("z", 0.5, 4), ("p", 0.34, -16)], lean=22), hang((-0.08, -1.1, -0.03), [("z", 0.44, 0), ("j", 0.36, 18)], lean=20, turn=175),
    )


def staff():
    # a dream catcher: a ring that swells into a moon, an amber sun on a thread, feathers under it
    c, R = (0.12, 3.3), 0.46
    ring_moon = disc(R, 28).difference(affinity.translate(disc(0.335, 24), -0.1, 0.035))
    ring_moon = affinity.translate(ring_moon, *c)
    inlay = affinity.translate(affinity.scale(disc(R - 0.045, 28).difference(affinity.translate(disc(0.345, 24), -0.125, 0.035)), 1, 1), *c)
    inlay = inlay.intersection(box(c[0] + 0.02, 0, 9, 9))
    net = [((-0.3, 0.2), (0.05, -0.31)), ((-0.32, -0.12), (0.12, 0.32)), ((-0.2, -0.28), (-0.1, 0.38)), ((-0.36, 0.05), (0.26, -0.1))]
    return join(
        haft(0.088, (-1.62, -0.55, "drewno"), (-0.55, 0.6, "skora"), (0.6, 2.7, "drewno")), *[ring_(0.094, y, 0.08) for y in (-1.6, -0.56, 0.6, 1.3, 1.95, 2.55)],
        vines(-1.5, -0.6, 0.096, 1.2, 0.026), vines(0.65, 1.26, 0.096, 0.8, 0.026), vines(1.34, 1.92, 0.096, 0.8, 0.026, start=70), vines(2.0, 2.5, 0.096, 0.7, 0.026),
        foot(0.095, 0.42).move(0, -1.62, 0),
        calyx(0.09, 0.32, 4, 0.3).move(0, 2.52, 0), turned([(0.09, 0), (0.13, 0.06), (0.08, 0.16)], "wic", at=(0.0, 2.66, 0), sides=8), tendril([(-0.06, 2.66, 0), (-0.24, 2.78, 0), (-0.38, 3.02, 0), (-0.52, 3.08, 0)], 0.06, "stal", n=8),
        tendril([(0.06, 2.66, 0), (0.3, 2.74, 0), (0.5, 2.98, 0), (0.66, 3.0, 0)], 0.06, "stal", n=8),
        plate(ring_moon, 0.055, "stal", bevel=0.05, sharp=False, rim=0.02), plate(inlay, 0.066, "miedz", bevel=0.012, sharp=False),
        horn([(0.0, 3.72, 0), (-0.2, 3.72, 0), (-0.38, 3.8, 0)], 0.06, "stal", n=5), horn([(0.4, 3.62, 0), (0.56, 3.74, 0), (0.58, 3.9, 0)], 0.055, "stal", n=5), horn([(0.56, 3.36, 0), (0.7, 3.42, 0), (0.76, 3.54, 0)], 0.045, "stal", n=5),
        *[strand([(c[0] + a[0], c[1] + a[1], 0), (c[0] + b[0], c[1] + b[1], 0)], 0.01, "ciecwa", sides=3) for a, b in net],
        ball(0.12, "bursztyn", at=(c[0] - 0.05, c[1] + 0.0, 0), sides=10, rings=7), torus(0.128, 0.02, "miedz", at=(c[0] - 0.05, c[1], 0), axis="z", n=12, sides=4),
        ambers(0.1, 0, 2.7, 0.1),
        hang((0.3, 2.84, 0.03), [("z", 0.95, 2, 0.14), ("j", 0.6, 9, 0.06)], lean=-2), hang((0.52, 2.98, 0.0), [("z", 0.72, 0, 0.16)], lean=4), hang((-0.36, 3.0, 0.02), [("z", 0.66, 0, 0.2), ("j", 0.5, 8, 0.08)], lean=-8),
    )


def runestaff():
    # a great claw bent into a crozier, a ruff of steel feathers down its neck, scales of copper inside
    P = curve([(0.0, 2.4, 0), (-0.1, 2.72, 0), (-0.13, 3.05, 0), (-0.02, 3.42, 0), (0.28, 3.64, 0), (0.6, 3.5, 0), (0.7, 3.18, 0), (0.52, 2.95, 0), (0.32, 2.96, 0)], 20)
    rad = [0.1, 0.12, 0.14, 0.145, 0.14, 0.13, 0.115, 0.095, 0.07, 0.04, 0.0]
    ruff = []
    for i, l in ((3, 0.42), (5, 0.48), (7, 0.52), (9, 0.5), (11, 0.42), (13, 0.32)):
        d = unit(P[i + 1] - P[i - 1])
        out = v3(-d[1], d[0], 0)
        ruff.append(steelf(0.5, 0.09, -0.1, 0.03, cuts=((0.5, -1), (0.7, -1)), quill="miedz").scale(1, l / 0.5, 1).point(unit(out * 0.9 - d * 0.55), P[i] + out * 0.06))
    return join(
        haft(0.09, (-1.6, -1.05, "luskam"), (-1.05, -0.55, "drewno"), (-0.55, 0.6, "skora"), (0.6, 1.75, "drewno"), (1.75, 2.42, "luskam")), *[ring_(0.098, y, 0.09) for y in (-1.6, -1.04, -0.56, 0.6, 1.74, 2.36)],
        vines(0.65, 1.7, 0.1, 1.3, 0.034), tendril([(0.08, 1.2, 0), (0.22, 1.3, 0), (0.24, 1.48, 0)], 0.04, "wic", n=5), tendril([(-0.08, 0.9, 0), (-0.2, 1.0, 0), (-0.22, 1.16, 0)], 0.04, "wic", n=5), vines(-1.0, -0.6, 0.1, 0.6, 0.03),
        foot(0.1, 0.5).move(0, -1.62, 0), ring(talon(0.34, 0.045, 0.5, "stal", n=5, sides=5).turn(z=-150).move(0.1, -1.55, 0), 3),
        sweep(P, rad, "piorost", sides=8, flat=0.85, up=(0, 0, 1)), *ruff,
        # amber beads set along the inside of the claw
        copies(ball(0.062, "zar", sides=7, rings=5), [dict(move=tuple(P[i] + v3(*(np.array([P[i + 1][1] - P[i - 1][1], P[i - 1][0] - P[i + 1][0], 0]) / np.linalg.norm(P[i + 1] - P[i - 1]) * (rad[i // 2] * 0.92))))) for i in (6, 8, 10, 12, 14)]),
        turned([(0.1, 0), (0.17, 0.06), (0.13, 0.16), (0.14, 0.24)], "wic", at=(0, 2.36, 0), sides=8), ambers(0.12, -0.06, 2.66, 0.115),
        horn([(0.06, 2.5, 0), (0.24, 2.56, 0), (0.36, 2.44, 0), (0.36, 2.28, 0)], 0.06, "stal", n=7),
        hang((0.12, 2.4, 0.04), [("z", 0.6, 4), ("p", 0.4, -16)], lean=18), hang((0.1, 0.72, 0.04), [("j", 0.78, 4), ("z", 0.66, 26), ("j", 0.55, -14)], lean=16),
    )


def holystaff():
    # built facing +Z, turned at the end: a moon of rising feathers with the sun of amber in it
    y = 3.2
    gold = lambda l, b=0.12: steelf(l, 0.1, b, 0.03, mat="zlota", cuts=((0.5, 1), (0.7, 1)), quill="stal", edge="zlota")
    horns = mirror(horn([(0.0, y - 0.34, 0), (0.3, y - 0.27, 0), (0.5, y + 0.0, 0), (0.46, y + 0.32, 0), (0.28, y + 0.54, 0)], 0.105, "stal", n=11, flat=0.8, power=0.5))
    fly = mirror(join(*[gold(l).turn(z=-a).move(x, y + dy, -0.02 * i) for i, (l, a, x, dy) in enumerate(((0.62, 34, 0.44, -0.02), (0.6, 62, 0.36, -0.14), (0.52, 94, 0.24, -0.24)))]))
    ray = turned([(0.045, 0), (0.03, 0.08), (0, 0.2)], "zlota", sides=4)
    sun = join(ball(0.16, "bursztyn", sides=12, rings=8), torus(0.17, 0.028, "zlota", axis="z", n=16, sides=5), ring(ray.move(0, 0.16, 0), 9, axis="z", start=0)).move(0, y + 0.06, 0)
    return join(
        haft(0.088, (-1.55, -0.55, "drewno"), (-0.55, 0.6, "skora"), (0.6, 2.7, "drewno")), *[ring_(0.094, q, 0.08, "zlota") for q in (-1.54, -0.56, 0.6, 1.7, 2.5)],
        vines(-1.45, -0.6, 0.096, 1.0, 0.022, "zlota"), *[vine_(0.95, 0.096, 1.5, 0.03, 0, "zlota").move(0, 0.68, 0)], *[vine_(0.72, 0.096, -1.2, 0.03, 0, "zlota").move(0, 1.74, 0)],
        foot(0.095, 0.44).move(0, -1.56, 0),
        turned([(0.09, 0), (0.15, 0.06), (0.11, 0.14), (0.13, 0.24), (0.07, 0.4)], "zlota", at=(0, 2.46, 0), sides=8), sweep(line((0, 2.7, 0), (0, y + 0.0, 0), 2), 0.05, "stal", sides=6),
        horns, fly, sun, ambers(0.1, 0, y - 0.36, 0.09),
        mirror(hang((0.34, y - 0.3, 0), [("z", 0.6, 0, 0.12), ("j", 0.44, 10, 0.06)], lean=2, turn=0)),
    ).turn(y=90)


# ------------------------------------------------------------------------------------------------ bows

SHORT = [(0, 0.28), (0.1, 0.46), (0.3, 0.66), (0.34, 0.92), (0.14, 1.16), (-0.12, 1.3), (-0.34, 1.42), (-0.5, 1.58), (-0.46, 1.72)]
BOW = [(0, 0.28), (0.12, 0.6), (0.14, 0.98), (0.0, 1.38), (-0.26, 1.7), (-0.52, 1.9), (-0.62, 2.04)]
LONG = [(0, 0.28), (0.1, 0.7), (0.12, 1.15), (0.0, 1.62), (-0.24, 2.02), (-0.5, 2.26), (-0.6, 2.42)]


def string(x, y):
    return strand([(x, -y, 0), (x, y, 0)], 0.013, "ciecwa")


def along(P, t):
    """Point, direction and the bow's back at a share of the path."""
    k = t * (len(P) - 1)
    i = min(len(P) - 2, int(k))
    p = P[i] + (P[i + 1] - P[i]) * (k - i)
    d = unit(P[min(len(P) - 1, i + 2)] - P[max(0, i - 1)])
    return p, d, v3(d[1], -d[0], 0)


def on(P, t, m, lean=0.0, out=0.0):
    """m's +Y leaves the bow's back leaning `lean` (0 = straight out, 1 = along the limb)."""
    p, d, b = along(P, t)
    return m.point(unit(b * (1 - abs(lean)) + d * lean), p + b * out, up=(0, 0, 1))


def shortbow():
    # a gull's wing of steel: a high wrist, primaries on the back, feathers swinging from the tips
    P = curve(SHORT, 17)
    one = join(
        sweep(P, [0.1, 0.09, 0.1, 0.105, 0.085, 0.07, 0.06, 0.055, 0.045], "stal", sides=7, flat=0.7, up=(0, 0, 1)),
        sweep([p + v3(*(along(P, t)[2] * -0.045)) for p, t in ((P[i], i / 16) for i in range(2, 11))], [0.02, 0.06, 0.065, 0.05, 0.02], "miedz", sides=5, flat=1.35, up=(0, 0, 1)),
        *[on(P, t, steelf(0.5, 0.075, 0.1, 0.03, cuts=((0.55, 1),), quill=None).scale(1, l / 0.5, 1), le, -0.02) for t, l, le in ((0.3, 0.46, 0.66), (0.42, 0.42, 0.62), (0.54, 0.32, 0.6))],
        tendril([(-0.02, 0.36, 0), (-0.14, 0.44, 0), (-0.17, 0.6, 0)], 0.045, "stal", n=5),
        ring_(0.1, 0.3, 0.12), ring_(0.058, 0, 0.07, "miedz").point(P[14] - P[12], P[13]),
        horn([P[-2], P[-1] + v3(0.02, 0.05, 0), (-0.3, 1.82, 0), (-0.2, 1.74, 0)], 0.045, "stal", n=6),
        ambers(0.075, 0.03, 0.42, 0.085),
    )
    return join(grip(-0.3, 0.3, 0.1), vines(-0.27, 0.27, 0.102, 0.7, 0.018, "miedz"), mirror(one, "y"), string(-0.5, 1.54),
                hang((-0.44, 1.62, 0.0), [("j", 0.62, 4, 0.08), ("z", 0.5, 24, 0.05)], lean=-14), hang((-0.44, -1.36, 0), [("j", 0.42, 4, 0.05), ("z", 0.36, 26, 0.03)], lean=8))


def featherlimb(P, wide, inner, t, mat, cuts, s0=0.1, s1=1.0, n=18):
    """A flat limb cut like a feather: `wide` = studs to the back, `inner` to the string side, both functions of the share; cuts split the back into barbs."""
    a, b = [], []
    S = [s0 + (s1 - s0) * i / (n - 1) for i in range(n)]
    for s in S:
        p, d, q = along(P, s)
        near = next((c for c in cuts if 0 <= s - c < (s1 - s0) / (n - 1)), None)
        if near is not None:
            p0, d0, q0 = along(P, near)
            a.append(p0 + q0 * wide(near) * 1.25 + d0 * 0.05)
            a.append(p0 + q0 * wide(near) * 0.45 - d0 * 0.03)
        else:
            a.append(p + q * wide(s))
        b.append(p - q * inner(s))
    return plate(poly([(p[0], p[1]) for p in a + b[::-1]]), t, mat, bevel=0.03, sharp=False, rim=t * 0.35)


def bow():
    # each limb is one ivory feather, its steel shaft on the string side
    P = curve(BOW, 20)
    hump = lambda s: math.sin(math.pi * min(1, max(0, (s - 0.04) / 0.86))) ** 0.7
    one = join(
        featherlimb(P, lambda s: 0.03 + 0.2 * hump(s), lambda s: 0.03 + 0.02 * hump(s), 0.05, "kosc", (0.3, 0.46, 0.6, 0.72), s0=0.08, s1=0.93),
        sweep(P[:19], [0.095, 0.075, 0.068, 0.06, 0.052, 0.045, 0.036], "stal", sides=6, flat=0.95, up=(0, 0, 1)),
        horn([P[-3], P[-1], (-0.6, 2.14, 0), (-0.46, 2.2, 0)], 0.05, "stal", n=6), ring_(0.05, 0, 0.09, "miedz").point(P[17] - P[15], P[16]),
        turned([(0.1, 0), (0.135, 0.04), (0.11, 0.12), (0.1, 0.24), (0.05, 0.34)], "wic", at=(0.0, 0.26, 0), sides=8),
        tendril([(0.06, 0.4, 0.05), (0.2, 0.62, 0.075), (0.12, 0.86, 0.075), (0.22, 1.1, 0.06)], 0.03, "miedz", n=9, sides=4), tendril([(0.06, 0.4, -0.05), (0.2, 0.62, -0.075), (0.12, 0.86, -0.075), (0.22, 1.1, -0.06)], 0.03, "miedz", n=9, sides=4),
        ambers(0.07, 0.0, 0.38, 0.105),
    )
    return join(grip(-0.3, 0.3, 0.098), mirror(one, "y"), string(-0.585, 1.96), hang((0.04, -0.4, 0.1), [("z", 0.66, 4), ("j", 0.5, 22)], lean=-14, turn=0))


def longbow():
    # slender ivory in steel vines; the ends burst into tufts of steel feathers
    P = curve(LONG, 20)
    tip, d, _ = along(P, 0.97)
    a = math.degrees(math.atan2(-d[0], d[1]))
    tuft = join(*[steelf(0.5, 0.075, b, 0.03, cuts=((0.5, 1 if b > 0 else -1),), quill="miedz").scale(1, l / 0.5, 1).turn(z=a + q).move(*(tip - d * back)) for l, b, q, back in
                  ((0.46, 0.09, -14, 0.02), (0.5, 0.09, -42, 0.2), (0.42, 0.09, -58, 0.42), (0.36, -0.09, 26, 0.14))])
    twin = []
    for s in (1, -1):
        twin.append(sweep([P[i] + v3(0.062 * math.cos(0.75 * i + (0 if s > 0 else math.pi)) * 1.0, 0, 0.066 * math.sin(0.75 * i + (0 if s > 0 else math.pi))) for i in range(2, 13)], lambda t: 0.024 * (0.4 + math.sin(math.pi * t)), "stal", sides=4))
    one = join(
        sweep(P, lambda t: 0.09 - 0.045 * t, "kosc", sides=8, flat=0.85, up=(0, 0, 1)), *twin, tuft,
        ring_(0.092, 0.32, 0.12), ring_(0.068, 0, 0.08, "miedz").point(P[14] - P[12], P[13]), ring_(0.055, 0, 0.08, "miedz").point(P[18] - P[16], P[17]),
        on(P, 0.3, talon(0.3, 0.045, 0.5, "stal", n=5, sides=5), 0.5), on(P, 0.62, talon(0.24, 0.036, 0.5, "stal", n=5, sides=5), 0.5),
        ambers(0.07, 0.02, 0.42, 0.08),
    )
    return join(grip(-0.3, 0.3, 0.098, "hebel"), vines(-0.27, 0.27, 0.1, 0.8, 0.02, "miedz"), mirror(one, "y"), string(-0.58, 2.36),
                hang((0.02, -0.36, 0.1), [("j", 0.74, 0, 0.05), ("z", 0.78, 18), ("j", 0.6, -16), ("z", 0.55, 34)], lean=-10, turn=0))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

def lay(m):
    """Drawn in XY as (across, forwards), laid flat with its face up."""
    return m.turn(y=90)


OCT = [(1, 0.5), (0.55, 0.9), (-0.5, 0.9), (-1, 0.5), (-1, -0.5), (-0.5, -0.9), (0.55, -0.9), (1, -0.5)][::-1]


def stock(pts, rs, mat, flat=0.8):
    return sweep([v3(*p, 0) for p in pts], rs, mat, section=OCT, up=(0, 0, 1), flat=flat)


def bolt(y0, y1, x):
    return join(sweep(line((x, y0, 0), (x, y1, 0), 2), 0.02, "drewno", sides=5), turned([(0.02, 0), (0.05, 0.05), (0, 0.24)], "stal", at=(x, y1, 0), sides=4),
                *[vane([(0, 0, 0.0, 0.01, 1), (0.05, 0, 0.0, 0.055, 1), (0.22, 0, 0.0, 0.06, 0.2), (0.3, 0, 0.0, 0.0, 0)], "pioro", None, t=0.008, cup=0).turn(y=a).move(x, y0 + 0.02, 0) for a in (0, 120, 240)])


def crossbow():
    # a hawk with its wings spread: the prod is the arm, five primaries burst from each end
    path = curve([(0.0, 1.3), (0.34, 1.36), (0.66, 1.26), (0.88, 1.02), (0.96, 0.8)], 12)
    arm = tooth([(p[0], p[1]) for p in path], [0.2, 0.2, 0.19, 0.18, 0.17, 0.155, 0.14, 0.125, 0.11, 0.095, 0.08, 0.06])
    prim = [steelf(0.5, 0.075, 0.08, 0.028, cuts=((0.5, 1), (0.7, 1)), quill="miedz").scale(1, l / 0.5, 1).turn(z=-a).move(x, y, z) for l, a, x, y, z in
            ((0.42, 58, 0.34, 1.34, 0.0), (0.5, 62, 0.5, 1.28, 0.014), (0.58, 68, 0.64, 1.2, 0.0), (0.62, 78, 0.76, 1.06, 0.014), (0.54, 94, 0.86, 0.92, 0.0))]
    return join(
        sweep(line((-0.02, -0.25, 0), (-0.02, 0.28, 0), 3), 0.1, "skora", sides=10),
        stock([(-0.03, -0.24), (-0.06, -0.36), (-0.1, -0.52)], [0.1, 0.13, 0.165], "luskam"), stock([(-0.1, -0.5), (-0.125, -0.58), (-0.145, -0.66)], [0.18, 0.2, 0.215], "stal"),
        mirror(tendril([(-0.02, -0.2, 0.08), (0.03, -0.36, 0.125), (-0.12, -0.46, 0.15), (-0.06, -0.58, 0.17)], 0.03, "wic", n=8, sides=4), "z"),
        plate(poly([(-0.12, 0.26), (0.07, 0.26), (0.07, 1.42), (-0.04, 1.42), (-0.12, 1.1)]), 0.09, "drewno", bevel=0.03, sharp=False, rim=0.06),
        mirror(steelf(0.66, 0.07, 0.03, 0.022, cuts=((0.5, 1), (0.7, -1))).move(-0.03, 0.4, 0.095), "z"),
        copies(plate(box(0.06, 0.34, 0.12, 1.44), 0.022, "stal", bevel=0.01, sharp=False), [dict(move=(0, 0, 0.055)), dict(move=(0, 0, -0.055))]),
        plate(poly([(-0.14, 1.14), (0.1, 1.14), (0.14, 1.26), (0.1, 1.5), (-0.06, 1.5), (-0.17, 1.34)]), 0.125, "wic", bevel=0.035, sharp=False, rim=0.09), mirror(amber(0.09).turn(z=0).move(-0.01, 1.32, 0.125), "z"),
        lay(mirror(join(plate(arm, 0.045, "stal", bevel=0.035, sharp=False, rim=0.02), *prim))).move(0.01, 0, 0),
        mirror(copies(ball(0.04, "zar", sides=6, rings=4), [dict(move=(0.05, y, z)) for z, y in ((0.36, 1.355), (0.62, 1.28), (0.82, 1.1))]), "z"),
        mirror(talon(0.24, 0.045, 0.8, "stal").turn(y=90).turn(x=150).move(0.01, 0.84, 0.95), "z"),
        strand([(0.05, 0.8, 0.95), (0.13, 0.56, 0.0), (0.05, 0.8, -0.95)], 0.013, "ciecwa"), turned_([(0.05, -0.06), (0.06, 0), (0.05, 0.06)], "stal", axis=(0, 0, 1), sides=8).move(0.11, 0.53, 0),
        bolt(0.56, 1.46, 0.135),
        sweep(curve([(-0.1, 0.3, 0), (-0.24, 0.34, 0), (-0.25, 0.5, 0), (-0.12, 0.58, 0)], 7), 0.02, "wic", sides=4), horn([(-0.1, 0.46, 0), (-0.17, 0.45, 0), (-0.21, 0.4, 0)], 0.024, "stal", n=4, sides=4),
    )


def heavycrossbow():
    # the wings of a condor: a double arch, copper between, talons at the ends; a windlass
    outer = [(p[0], p[1]) for p in curve([(0.0, 1.62), (0.26, 1.66), (0.5, 1.78), (0.86, 1.62), (1.12, 1.22), (1.2, 0.78)], 14)]
    inner = [(p[0], p[1]) for p in curve([(1.12, 0.8), (0.98, 1.14), (0.76, 1.36), (0.5, 1.42), (0.26, 1.36), (0.0, 1.36)], 12)]
    wing = poly(outer + inner)
    win = [affinity.translate(affinity.rotate(affinity.scale(disc(0.1, 10), 1.55, 0.6), a, origin=(0, 0)), x, y) for a, x, y in ((14, 0.4, 1.555), (-32, 0.73, 1.51), (-56, 0.98, 1.24))]
    plume = wing.difference(unary_union(win))
    crank = [v3(-0.02, 0.62, 0.16), v3(-0.02, 0.62, 0.42), v3(-0.24, 0.52, 0.43), v3(-0.24, 0.52, 0.64)]
    return join(
        sweep(line((-0.02, -0.26, 0), (-0.02, 0.3, 0), 3), 0.106, "skora", sides=10),
        stock([(-0.02, -0.25), (-0.07, -0.42), (-0.13, -0.6)], [0.11, 0.15, 0.19], "luska", 0.85), stock([(-0.13, -0.58), (-0.165, -0.7), (-0.2, -0.86)], [0.21, 0.225, 0.255], "wic", 0.85), stock([(-0.2, -0.84), (-0.21, -0.9)], [0.27, 0.262], "stal", 0.85),
        mirror(amber(0.13).move(-0.15, -0.7, 0.185), "z"), mirror(tendril([(0.0, -0.24, 0.08), (0.03, -0.42, 0.14), (-0.14, -0.52, 0.16), (-0.04, -0.68, 0.17)], 0.032, "stal", n=8, sides=4), "z"),
        plate(poly([(-0.19, 0.3), (0.1, 0.3), (0.1, 1.72), (-0.1, 1.72), (-0.18, 1.3), (-0.14, 0.9)]), 0.12, "drewno", bevel=0.035, sharp=False, rim=0.085),
        lay(plate(poly([(-0.075, 0.34), (0.075, 0.34), (0.075, 1.74), (-0.075, 1.74)]).difference(box(-0.022, 0.6, 0.022, 1.9)), 0.05, "stal", bevel=0.012, sharp=False, rim=0.035)).move(0.12, 0, 0),
        plate(poly([(-0.2, 0.44), (0.11, 0.44), (0.13, 0.62), (0.11, 0.8), (-0.2, 0.8)]), 0.16, "wic", bevel=0.03, sharp=False, rim=0.13),
        plate(poly([(-0.2, 1.24), (0.1, 1.24), (0.15, 1.4), (0.12, 1.76), (-0.08, 1.8), (-0.22, 1.56)]), 0.16, "wic", bevel=0.035, sharp=False, rim=0.12), mirror(amber(0.12).move(-0.02, 1.5, 0.16), "z"),
                lay(mirror(join(plate(plume, 0.055, "stal", bevel=0.032, sharp=False, rim=0.03), *[plate(w.buffer(0.02), 0.034, "miedz", bevel=0) for w in win]))),
        lay(plate(poly([(-0.3, 1.36), (0.3, 1.36), (0.22, 1.52), (0.3, 1.68), (0.08, 1.66), (0, 1.8), (-0.08, 1.66), (-0.3, 1.68), (-0.22, 1.52)]), 0.085, "wic", bevel=0.03, sharp=False, rim=0.05)),
        mirror(join(talon(0.42, 0.08, 0.9, "stal").turn(y=90).turn(x=165).move(0, 0.92, 1.14), talon(0.36, 0.06, 0.8, "stal").turn(y=-90).turn(x=62).move(0, 1.24, 1.08), talon(0.28, 0.05, 0.8, "stal").turn(y=-90).turn(x=34).move(0, 1.58, 0.84)), "z"),
        strand([(0.06, 0.82, 1.12), (0.18, 0.72, 0.0), (0.06, 0.82, -1.12)], 0.018, "ciecwa"), turned([(0.05, -0.07), (0.07, 0), (0.05, 0.07)], "stal", axis=(0, 0, 1), at=(0.14, 0.68, 0), sides=8),
        bolt(0.7, 1.66, 0.19).scale(1.15, 1, 1.15, at=(0.19, 0, 0)),
        turned([(0.15, 0.0), (0.15, 0.04), (0.09, 0.06), (0.09, 0.16), (0.13, 0.18), (0.13, 0.21), (0, 0.22)], "stal", axis=(0, 0, 1), at=(-0.02, 0.62, 0.15), sides=10),
        sweep(crank, 0.03, "stal", sides=6), sweep(line(crank[3] - v3(0, 0, 0.12), crank[3] + v3(0, 0, 0.05), 2), 0.052, "skora", sides=7),
        sweep(curve([(-0.18, 0.34, 0), (-0.3, 0.38, 0), (-0.31, 0.56, 0), (-0.18, 0.62, 0)], 7), 0.024, "wic", sides=4),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def leafy(l, w, a, x, y, bend=0.0):
    """A pointed window: from (x, y) at a degrees (from +Y towards +X)."""
    n = 5
    r = [(w * math.sin(math.pi * i / n) ** 0.8 + bend * (i / n) ** 2, l * i / n) for i in range(n + 1)]
    q = [(-w * math.sin(math.pi * i / n) ** 0.8 + bend * (i / n) ** 2, l * i / n) for i in range(n - 1, 0, -1)]
    return affinity.translate(affinity.rotate(poly(r + q), -a, origin=(0, 0)), x, y)


def shield():
    # a tail feather as tall as a child: a spike above, two raised shoulders, the lower rim split into barbs
    half = [(0, 1.18), (0.1, 0.98), (0.3, 0.86), (0.52, 0.86), (0.82, 1.02), (0.76, 0.72), (0.76, 0.36), (0.83, 0.12), (0.7, 0.14), (0.72, -0.2), (0.74, -0.38), (0.6, -0.3), (0.55, -0.62), (0.52, -0.76), (0.38, -0.64), (0.24, -0.94), (0, -1.22)]
    out = poly(half + [(-x, y) for x, y in half[-2:0:-1]])
    wins = [leafy(0.62, 0.15, 14, 0.13, 0.24, 0.16), leafy(0.7, 0.14, 44, 0.12, -0.12, -0.06), leafy(0.62, 0.115, 42, 0.1, -0.5, -0.06), leafy(0.34, 0.07, 60, 0.46, 0.42, -0.02)]
    wins = [w.intersection(out.buffer(-0.075, join_style=2)) for w in wins]
    wins[3] = wins[3].difference(unary_union(wins[:2]).buffer(0.045))
    wins += [affinity.scale(w, -1, 1, origin=(0, 0)) for w in wins]
    allw = unary_union(wins)
    face = join(
        plate(out.buffer(-0.02, join_style=2), 0.03, "czern", bevel=0.0),
        plate(allw.buffer(0.02), 0.05, "luska", bevel=0, back=False),
        plate(out.difference(allw), 0.085, "stal", bevel=0.032, sharp=False, rim=0.045, back=False, strips=8),
        # the shaft of the feather
        sweep([v3(0, y, 0.08) for y in (0.98, 0.5, 0.0, -0.5, -1.12)], [0.02, 0.06, 0.07, 0.055, 0.01], "miedz", sides=6, flat=0.7, caps=(False, False)),
        mirror(join(*[tendril([(0.02, y, 0.09), (x1 * 0.5, y + dy * 0.35, 0.1), (x1, y + dy, 0.075)], 0.034, "stal", n=6, sides=4) for y, x1, dy in ((0.2, 0.44, 0.62), (-0.22, 0.6, 0.5), (-0.58, 0.5, 0.42))])),
    ).warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.where(V[:, 2] > 0.031, 0.14 * np.maximum(0, 1 - (np.abs(V[:, 0]) / 0.85) ** 1.6), 0)], 1))
    side = hang((0.76, 0.3, 0.09), [("z", 0.86, 0, 0.1), ("j", 0.62, 11, 0.04), ("j", 0.6, -10, 0.2)], lean=3, turn=0)
    return join(face, amber(0.23).scale(1.15, 1, 1).move(0, 0.2, 0.235), copies(ball(0.034, "zar", sides=6, rings=4), [dict(move=(0, y, 0.265)) for y in (-0.16, -0.27)]), amber(0.1).move(0, 0.68, 0.225),
                mirror(side)).turn(y=90)


def quiver():
    # a flat scabbard of leopard hide with a stitched keel, bent like a wing, shod with a talon of steel
    H = lambda y: (y + 1.24) / 1.9
    R = lambda y: 0.08 + 0.3 * math.sin(math.pi / 2 * min(1, max(0, H(y)) * 1.65)) ** 0.75
    cz = lambda y: -0.1 * (1 - min(1, max(0, H(y)))) ** 1.6 * 1.0
    prof = lambda u: 0.66 * max(0.0, 1 - u * u) ** 0.62
    U = [-1, -0.8, -0.4, 0, 0.4, 0.8, 1]
    sec = [(prof(u), u) for u in U] + [(-prof(u), u) for u in U[-2:0:-1]]
    ys = [-1.16, -0.9, -0.6, -0.25, 0.1, 0.4, 0.62]

    def shell(y0, y1, off, mat, n=4, caps=(False, False)):
        Y = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]
        return sweep([v3(0, y, cz(y)) for y in Y], [R(y) + off for y in Y], mat, section=sec, up=(0, 0, 1), caps=caps)

    def lie(m, side):
        """Drawn on XY (X towards the front keel +Z), laid on the +X or -X flank."""
        def f(V):
            r = np.array([R(y) for y in V[:, 1]])
            u = np.clip(V[:, 0] / r, -1, 1)
            x = r * np.array([prof(q) for q in u]) + V[:, 2]
            return np.stack([x * side, V[:, 1], V[:, 0] + np.array([cz(y) for y in V[:, 1]])], 1)
        m.warp(f)
        return m.flip() if side > 0 else m
    rng = random.Random(7)
    sp = []
    for i in range(400):
        y = rng.uniform(-0.62, 0.36)
        x = rng.uniform(-0.8, 0.8) * R(y)
        r = rng.uniform(0.022, 0.042)
        if all(math.hypot(x - a, y - b) > (r + c) * 1.35 for a, b, c in sp):
            sp.append((x, y, r))
    sp = sp[:44]
    vine1 = tooth([(-0.01, -0.98), (0.09, -0.8), (0.13, -0.5), (-0.04, -0.2), (-0.22, 0.05)], [0.06, 0.1, 0.075, 0.055, 0.01])
    vine2 = tooth([(0.0, -0.92), (-0.1, -0.74), (-0.08, -0.5), (0.1, -0.24), (0.27, 0.1)], [0.05, 0.08, 0.07, 0.05, 0.01])
    flank = lambda s: [lie(dots(sp, seed=3).move(0, 0, 0.012), s), lie(plate(vine1, 0.03, "stal", bevel=0.02, sharp=False, rim=0.012, back=False, strips=2), s), lie(plate(vine2, 0.022, "miedz", bevel=0.014, sharp=False, rim=0.01, back=False, strips=2), s),
                       # the mouth: a collar cut into three tall feathers
                       lie(plate(poly([(-0.36, 0.38), (0.36, 0.38), (0.37, 0.98), (0.25, 0.7), (0.16, 0.62), (0.0, 0.8), (-0.14, 0.62), (-0.25, 0.66), (-0.37, 0.84)]), 0.035, "stal", bevel=0.03, sharp=False, rim=0.018, back=True, strips=5), s),
                       lie(plate(poly([(-0.33, 0.44), (0.33, 0.44), (0.33, 0.52), (-0.33, 0.52)]), 0.046, "miedz", bevel=0.01, sharp=False, back=False, strips=4), s)]
    arrow = join(sweep(line((0, 0.2, 0), (0, 0.98, 0), 2), 0.02, "drewno", sides=4, caps=(False, False)), turned([(0.022, 0.98), (0.03, 1.12), (0, 1.16)], "miedz", sides=4),
                 ring(vane([(0.62, 0, 0.0, 0.01, 1), (0.68, 0, 0.0, 0.07, 1), (0.86, 0, 0.0, 0.085, 0.0), (1.0, 0, 0.0, 0.075, 1), (1.06, 0, 0, 0.0, 1)], "piorob", None, t=0.007, cup=0), 3))
    spots = [(0, 0.0, 0.2), (0.09, 0.15, 0.1), (-0.09, 0.14, 0.15), (0.09, -0.12, 0.2), (-0.09, -0.14, 0.12), (0.0, 0.27, 0.06), (0.0, -0.27, 0.12)]
    keel = [v3(0, y, cz(y) + R(y) + 0.01) for y in (0.3, 0.0, -0.3, -0.6, -0.86)]
    stitch = copies(torus(0.045, 0.014, "hebel", axis="y", n=6, sides=3).scale(0.9, 1.4, 1), [dict(turn=(20, 0, 0), move=(0, 0.3 - 0.13 * i, cz(0.3 - 0.13 * i) + R(0.3 - 0.13 * i) - 0.0)) for i in range(9)])
    back = lambda y: v3(0, y, cz(y) - R(y))
    band1 = curve([back(0.36) + v3(0, 0, 0.02), back(0.24) - v3(0, 0, 0.18), back(-0.1) - v3(0, 0, 0.27), back(-0.5) - v3(0, 0, 0.2), back(-0.78) + v3(0, 0, 0.02)], 11)
    return join(
        shell(-0.98, 0.6, 0.0, "pantera", 8), shell(-1.2, -0.84, 0.02, "stal", 5), plate(affinity.scale(disc(1, 12), 0.2, 0.3), 0.01, "cetka", bevel=0).turn(x=90).move(0, 0.52, 0),
        *flank(1), *flank(-1), stitch, sweep(keel, 0.022, "hebel", sides=4),
        # the chape is one great talon
        horn([v3(0, -1.1, cz(-1.1)), v3(0, -1.22, cz(-1.2) + 0.02), v3(0, -1.32, cz(-1.2) + 0.11), v3(0, -1.36, cz(-1.2) + 0.24)], 0.1, "stal", n=7, sides=8, flat=1.35, up=(0, 0, 1)),
        *[lie(steelf(0.5, 0.075, 0.0, 0.03, quill=q, cuts=((0.5, 1), (0.66, -1))).turn(z=g).move(x, -0.98, 0.02), sd) for sd in (1, -1) for x, g, q in ((-0.05, 8, None), (0.06, -6, None))],
        # tail feathers of steel open beside the chape
        *[steelf(0.44, 0.075, 0.05, 0.028, cuts=((0.5, 1), (0.7, 1))).scale(sx, 1, 1).turn(z=-g * sx).move(sx * 0.1 , y, 0).turn(y=-90).move(0, 0, cz(-1.0)) for sx in (1, -1) for g, y in ((34, -1.2), (62, -1.08))],
        # the strap with its steel sleeve
        ribbon(band1, 0.055, "hebel", t=0.02, side=(1, 0, 0)), sweep(band1[3:7], 0.06, "stal", sides=6), sweep(band1[4:6], 0.068, "skora", sides=6),
        amber(0.13).move(0, 0.5, R(0.5) + 0.02), mirror(steelf(0.34, 0.07, 0.06, 0.024, quill=None, cuts=((0.55, 1),)).turn(z=-60).move(0.03, 0.44, R(0.5) + 0.02)),
        copies(arrow, [lambda c, x=x, z=z, h=h: c.turn(x=z * 30, z=-x * 30).move(x * 0.8, h, z * 0.7) for x, z, h in spots]),
        hang((0.0, 0.34, R(0.34) + 0.05), [("z", 0.6, 0, 0.05), ("j", 0.46, 12)], lean=-2, turn=-70),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    board_ = plate(box(-W, -H, W, H), 0.032, "hebel", bevel=0.015, sharp=False, rim=0.02)
    hide = box(-W + 0.05, -H + 0.035, W - 0.035, H - 0.035)
    corner = poly([(W + 0.015, H + 0.015), (W - 0.3, H + 0.015), (W - 0.2, H - 0.035), (W - 0.13, H - 0.07), (W - 0.1, H - 0.14), (W - 0.17, H - 0.19), (W - 0.08, H - 0.19), (W - 0.04, H - 0.23), (W + 0.015, H - 0.34)])
    chip = poly([(W - 0.012, H - 0.015), (W - 0.13, H - 0.02), (W - 0.08, H - 0.07), (W - 0.055, H - 0.13), (W - 0.012, H - 0.19)])
    rng = random.Random(11)
    sp = []
    for i in range(900):
        x, y, r = rng.uniform(-0.33, 0.35), rng.uniform(-0.45, 0.45), rng.uniform(0.017, 0.04)
        if abs(x) < 0.06 or (abs(x) > 0.2 and abs(y) > 0.36) or (x > 0.12 and abs(y) < 0.1) or not all(math.hypot(x - a, y - b) > (r + c) * 1.35 for a, b, c in sp):
            continue
        sp.append((x, y, r))
    # a hawk of steel feathers with an amber eye for its heart
    wing = [steelf(l, 0.062, bd, 0.024, cuts=((0.5, 1), (0.7, 1)), quill="miedz", bevel=0.022).turn(z=-g).move(x, y, 0.008 + 0.006 * i) for i, (l, bd, g, x, y) in
            enumerate(((0.36, -0.05, 100, 0.03, -0.02), (0.4, -0.08, 76, 0.04, 0.03), (0.42, -0.1, 52, 0.04, 0.07), (0.38, -0.08, 28, 0.02, 0.1)))]
    tail = [steelf(0.36, 0.06, 0.0, 0.024, cuts=((0.5, 1), (0.7, -1)), quill="miedz", bevel=0.022).turn(z=180 + g).move(0, -0.08, z) for g, z in ((0, 0.018), (17, 0.01), (-17, 0.01))]
    face = join(
        plate(hide, 0.012, "pantera", bevel=0, back=False), dots(sp, seed=5).move(0, 0, 0.0145),
        mirror(join(*wing)), *tail,
        amber(0.14, 1.35).move(0, 0.02, 0.04),
        mirror(mirror(join(plate(corner, 0.034, "stal", bevel=0.016, sharp=False, rim=0.018, back=False), plate(chip, 0.042, "miedz", bevel=0.008, sharp=False, back=False)), "x"), "y"),
    )
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]),
        plate(box(-W + 0.03, -H + 0.035, W - 0.045, H - 0.035), D - 0.03, "kartki", bevel=0),
        # the spine: a rolled rod of copper leather with raised cords
        sweep(line((-W, -H + 0.0, 0), (-W, H, 0), 3), D + 0.02, "skora", sides=12), copies(band_(D + 0.03, 0, 0.07, "wic", sides=12, thick=0.012, bulge=0.05), [dict(move=(-W, y, 0)) for y in (-0.48, -0.2, 0.2, 0.48)]),
        face.move(0, 0, D + 0.032), plate(hide, 0.012, "pantera", bevel=0, back=False).turn(y=180).move(0, 0, -D - 0.032), dots(sp, seed=5).turn(y=180).move(0, 0, -D - 0.0465),
        mirror(mirror(plate(corner, 0.034, "stal", bevel=0.016, sharp=False, rim=0.018, back=False), "x"), "y").turn(y=180).move(0, 0, -D - 0.032),
        # the clasp: a strap with a hooked steel head
        plate(poly([(W - 0.2, 0), (W - 0.12, 0.085), (W - 0.02, 0.07), (W + 0.055, 0.075), (W + 0.055, -0.075), (W - 0.02, -0.07), (W - 0.12, -0.085)]), 0.026, "wic", bevel=0.016, sharp=False, rim=0.012).move(0, 0, D + 0.062),
        plate(box(W - 0.0, -0.06, W + 0.05, 0.06), D + 0.06, "miedz", bevel=0.015, sharp=False, rim=D + 0.045), amber(0.055).turn(z=90).move(W - 0.06, 0, D + 0.085),
        # a feather for a bookmark, on a copper bead
        hang((-W - 0.1, 0.46, D - 0.02), [("j", 0.66, 0, 0.1), ("z", 0.5, 12, 0.05)], lean=-9, turn=0),
    )


def orb():
    R, y = 0.215, 0.17
    # leaves of steel rise from a scaled stem and close round the amber like talons
    leaf_ = horn([(0.05, -0.2, 0), (0.17, -0.1, 0), (0.265, 0.08, 0), (0.255, 0.26, 0), (0.17, 0.4, 0)], 0.052, "stal", n=11, sides=5, flat=1.5, power=0.5)
    side = horn([(0.2, 0.0, 0), (0.31, 0.06, 0), (0.33, 0.18, 0), (0.28, 0.27, 0)], 0.036, "stal", n=7, sides=4, flat=1.3)
    return join(
        ball(R, "bursztyn", at=(0, y, 0), sides=20, rings=13),
        ring(leaf_, 4, start=45), ring(side, 4, start=45), ring(tendril([(0.05, -0.18, 0), (0.17, -0.09, 0), (0.235, 0.06, 0), (0.225, 0.16, 0)], 0.035, "wic", n=7, sides=4), 4),
        turned([(0.0, -0.4), (0.05, -0.32), (0.105, -0.2), (0.12, -0.1), (0.09, -0.02), (0.14, 0.0)], "luskam", sides=10),
        turned([(0.06, -0.31), (0.075, -0.33), (0.045, -0.37), (0.055, -0.4), (0, -0.48)][::-1], "stal", sides=6), ring(amber(0.075).move(0, -0.13, 0.115), 4, start=45),
        *[hang((0.0, -0.05, 0.0), [("z", 0.4, 0, 0.04)], lean=10, turn=0).move(0.2, 0, 0).turn(y=a) for a in (90, 270)],
        *[hang((0.0, -0.08, 0.0), [("j", 0.32, 0, 0.03)], lean=10, turn=0).move(0.17, 0, 0).turn(y=a) for a in (0, 180)],
    )


def relic():
    # a hunter's lantern: a flame of amber in a steel cage, a tail of feathers beneath
    y0, y1, r = -0.13, 0.24, 0.165
    six = dict(sides=6)
    post = sweep(curve([(r, y0, 0), (r + 0.012, y0 + 0.1, 0), (r, y1, 0)], 4), 0.02, "stal", sides=4)
    roof = turned([(r + 0.055, 0), (r + 0.045, 0.045), (0.1, 0.12), (0.045, 0.21), (0.03, 0.26), (0, 0.27)], "wic", at=(0, y1, 0), **six, smooth=False)
    hook = horn([(r + 0.02, y1 + 0.0, 0), (r + 0.09, y1 + 0.02, 0), (r + 0.11, y1 + 0.1, 0)], 0.03, "stal", n=5, sides=4)
    return join(
        turned([(0, 0), (r + 0.02, 0), (r + 0.045, 0.02), (r + 0.045, 0.045), (r + 0.01, 0.06), (0, 0.06)], "stal", at=(0, y0 - 0.05, 0), **six), turned([(0, -0.15), (0.05, -0.14), (0.12, -0.09), (r + 0.005, 0.0)], "luska", at=(0, y0 - 0.05, 0), sides=10),
        turned([(0, -0.07), (0.028, -0.04), (0.02, 0.0)], "miedz", at=(0, y0 - 0.19, 0), sides=6),
        turned([(0, 0), (0.09, 0.09), (0.1, 0.16), (0.06, 0.27), (0, 0.37)], "zar", at=(0, y0 - 0.0, 0), sides=6, smooth=False), ring(shard(0.045, 0.2, "bursztyn", 2, 5).turn(z=-14).move(0.07, y0, 0), 3, start=20),
        ring(post, 6), roof, turned([(r + 0.0, -0.02), (r + 0.05, -0.01), (r + 0.06, 0.02), (r + 0.02, 0.05)], "stal", at=(0, y1, 0), **six), ring(hook, 6),
        ring(tendril([(r + 0.035, y1 + 0.045, 0), (0.11, y1 + 0.14, 0), (0.05, y1 + 0.24, 0)], 0.022, "stal", n=5, sides=4), 6), ring(amber(0.045).turn(x=-36).move(0, y1 + 0.1, 0.125), 3, start=90),
        turned([(0.02, 0), (0.045, 0.02), (0.02, 0.05)], "miedz", at=(0, y1 + 0.24, 0), sides=6), torus(0.052, 0.017, "stal", at=(0, y1 + 0.335, 0), axis="z", n=10, sides=5).turn(y=20),
        *[feather_(k).scale(l * 1.15, l, l).turn(z=180).turn(z=10).move(q, y0 - 0.05 - d, 0).turn(y=a) for k, l, q, d, a in
          (("z", 0.33, 0.16, 0.0, 90), ("z", 0.32, 0.16, 0.0, 30), ("j", 0.3, 0.16, 0.0, 150), ("z", 0.33, 0.16, 0.0, 270), ("z", 0.32, 0.16, 0.0, 210), ("j", 0.3, 0.16, 0.0, 330))],
        feather_("z").scale(0.4, 0.33, 0.36).turn(z=180, y=90).move(0, y0 - 0.16, 0),
    )


# ------------------------------------------------------------------------------------------------ ornaments of rarity

def spur_():
    """A dark flight feather with a burning tip."""
    return vane([(0, 0, 0.03, 0.03, 1), (0.1, -0.02, 0.05, 0.06, 1), (0.34, -0.05, 0.1, 0.15, 1), (0.52, -0.04, 0.09, 0.17, 0.75), (0.56, -0.03, 0.09, 0.1, 0.7), (0.8, 0.05, 0.07, 0.11, 0.05), (1.0, 0.2, 0, 0, 0)],
                "pioro", None, t=0.045, cup=0.05)


def noble_():
    """A long feather of copper on a golden shaft, with a drop of amber for its eye."""
    m = vane([(0, 0, 0.03, 0.035, 1), (0.13, -0.03, 0.08, 0.125, 1), (0.62, -0.045, 0.085, 0.145, 0.85), (0.86, 0.0, 0.07, 0.115, 0.2), (1.0, 0.09, 0, 0, 0.0)],
             "piorom", "zlota", t=0.045, sw=0.02, cup=0.1)
    return join(m, turned([(0, -0.12), (0.05, 0.0), (0, 0.12)], "zar", sides=4, smooth=False).scale(1, 1, 1.35).move(-0.045, 0.3, 0))


MOTIF = dict(spur=spur_, noble=noble_, trim="zlota", gem="bursztyn", glow="zar", cloth="wstazka")
SPOTS = {
    "sword1h": dict(blade=[(0.9, -0.085, 0.085, 0.06), (1.4, -0.15, 0.15, 0.055), (2.2, -0.2, 0.21, 0.045), (2.6, -0.12, 0.2, 0.034), (3.05, 0.13, 0.13, 0.008)], guard=0.45, r=0.1, neck=0.33, guard_t=0.14, low=-0.66),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.33, guard_t=0.12, low=-0.55),
    "sword2h": dict(blade=[(1.6, -0.11, 0.11, 0.063), (2.5, -0.14, 0.14, 0.054), (3.2, -0.13, 0.15, 0.046), (3.7, -0.09, 0.15, 0.038), (4.3, 0.1, 0.1, 0.008)], guard=1.12, r=0.097, neck=0.96, guard_t=0.14, low=-0.98),
    "axe1h": dict(socket=1.2, r=0.1, low=-0.55), "mace1h": dict(socket=1.2, r=0.1, low=-0.55), "flail1h": dict(socket=0.8, r=0.1, centre=(0.5, 1.22, 0), R=0.36, low=-0.42),
    "scepter": dict(socket=1.14, r=0.085, low=-0.56), "wand": dict(socket=0.92, r=0.05, hands=0.42, low=-0.34),
    "axe2h": dict(socket=2.38, r=0.1, hands=1.1, low=-0.98), "hammer2h": dict(socket=2.55, r=0.1, hands=1.1, cheek=0.25, low=-0.9), "spear2h": dict(socket=2.5, r=0.088, hands=1.1),
    "staff": dict(socket=2.6, r=0.095, hands=0.65), "runestaff": dict(socket=2.45, r=0.1, hands=0.65), "holystaff": dict(socket=2.5, r=0.095, hands=0.65, wings=90),
    "shortbow": dict(limb=curve(SHORT, 17), r=0.09, string=(-0.5, 1.54)), "bow": dict(limb=curve(BOW, 20), r=0.1, string=(-0.585, 1.96)), "longbow": dict(limb=curve(LONG, 20), r=0.085, string=(-0.58, 2.36)),
    "crossbow": dict(front=1.48, tip=(0.02, 0.92, 0.94), top=0.13), "heavycrossbow": dict(front=1.76, tip=(0.0, 1.05, 1.1), top=0.16),
    "tome": dict(face=0.2), "quiver": dict(rim=0.45, sink=0.7), "orb": dict(rim=-0.06, sink=0.8), "relic": dict(rim=-0.16, sink=0.8),
}
