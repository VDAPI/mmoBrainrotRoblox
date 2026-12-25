"""Tier 90, the temple of light above the Ice Peaks: white enamel framed in gold, fluted columns, pointed arches, aureoles and clear crystal.
Three shapes carry the theme: a folded wing whose feathers step evenly like a colonnade, the column with its capital, and the ring of light with straight
rays. Everything is smooth and symmetrical: no claws, no rags. Spur of the ornaments: a feather of white enamel in a golden frame."""
import math

import geo
from geo import *
from mats import *

TIER = 90
MATS = {
    "biel": metal("#d9cdb5", lo="#8d7850", wear="#fffaf0", edge="#fff6dc", hammer=0.0, rough=0.3, metallic=0.08),
    "piorko": metal("#e3d8c2", lo="#937d55", wear="#fffaf0", edge="#fff6dc", hammer=0.0, engrave=0.38, pattern="feathers", scale=0.62, rough=0.34, metallic=0.05),
    "zloto": metal("#cb9236", lo="#4b2b0b", wear="#ffe39a", edge="#ffe9ad", hammer=0.12, rough=0.26, metallic=0.75),
    "zlotor": metal("#b98230", lo="#3b2008", wear="#ffdf94", edge="#ffe9ad", hammer=0.1, engrave=0.6, pattern="waves", scale=0.55, rough=0.3, metallic=0.75),
    "ostrze": metal("#e8dfc9", lo="#a78b56", wear="#fffdf4", edge="#fffbe8", hammer=0.05, rough=0.24, metallic=0.55),
    "ostrzez": metal("#dcb25a", lo="#8a5a1c", wear="#fff0bd", edge="#fffbe2", hammer=0.05, rough=0.22, metallic=0.7),
    "luska": scales("#d8cbaf", lo="#4f3a1c", wear="#fff3d4", size=0.085, metallic=0.2, rough=0.4),
    "ciemna": leather("#3b2d2e", lo="#120c0e", wear="#8d7360", wrap=0.1),
    "czern": metal("#2f2728", lo="#0d090a", wear="#8f7a5c", hammer=0.2, rough=0.45, metallic=0.4),
    "krysztal": gem("#d8e2fb", lo="#88a2e2", core="#fffdf2", veins=0.5, scale=0.7, rough=0.08),
    "kula": gem("#dbe2f8", lo="#97b1e8", core="#fff4cc", veins=0.9, scale=0.75, rough=0.06),
    "blask": gem("#fff0b4", lo="#ffc84e", core="#fffef2", veins=0.6, scale=0.8),
    "tkanina": cloth("#e9e0cd", lo="#a3916c", wear="#fffaf0", weave=0.3, trim="#c58d35"),
    "kartki": paper("#dcc48c", lo="#94702f"),
    "ciecwa": leather("#d8c18c", lo="#8a6d38", grain=0.1),
    "drzewce": wood("#4a3626", lo="#1b100a", wear="#8a6a4a"),
}
for _k, _d in dict(biel=0.8, piorko=1.15, zloto=0.8, zlotor=0.95, ostrze=0.85, ostrzez=0.8, luska=1.15, ciemna=0.7, czern=0.4, krysztal=1.1, kula=1.1, tkanina=0.5,
                   drzewce=0.3, ciecwa=0.3, kartki=0.35).items():
    MATS[_k]["density"] = _d

turned_ = shared(turned)


# ------------------------------------------------------------------------------------------------ small parts

def fit(m, k):
    """The charts of a piece built big and scaled by k, brought to its true size."""
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m


def slab(p, t, mat, b=0.022, rim=None, edge="zloto", **kw):
    """A plate with walls and a golden frame: chamfer b."""
    return plate(p, t, mat, bevel=b, edge=edge, sharp=False, rim=t - b * 0.7 if rim is None else rim, **kw)


def path(*parts):
    """An outline from smoothed stretches: each a list of points; two points stay straight."""
    out = []
    for p in parts:
        q = [(a[0], a[1]) for a in (curve(p, 3 * len(p) - 2) if len(p) > 2 else p)]
        out += q if not out or math.dist(out[-1], q[0]) > 1e-6 else q[1:]
    return poly(out if math.dist(out[0], out[-1]) > 1e-6 else out[:-1])


def sym(half):
    """A polygon from its right half (top to bottom)."""
    return poly(list(half) + [(-x, y) for x, y in half[::-1] if abs(x) > 1e-6])


def both_z(m):
    return join(m, m.copy().turn(y=180))


def along(P, t):
    """Point, direction and the normal to the right of a path at the share t of its length."""
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: v3(*[np.interp(np.clip(s, 0, 1) * al[-1], al, [q[i] for q in P]) for i in range(3)])
    d = unit(f(t + 0.02) - f(t - 0.02))
    return f(t), d, v3(d[1], -d[0], 0)


@shared
def grip(a, b, r=0.095, mat="luska"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


def flutes(n, deep=0.8):
    """Section of a fluted shaft: n round ribs with narrow grooves between."""
    out = []
    for k in range(n):
        for a, q in ((0.0, deep), (0.2, 0.985), (0.8, 0.985)):
            b = TAU * (k + a) / n
            out.append((q * math.cos(b), q * math.sin(b)))
    return out


@shared
def _column(h, r, n):
    sec = flutes(n)
    return sweep(line((0, 0, 0), (0, h, 0), 2), r, "biel", section=sec, caps=(False, False), smooth=False)


def column(a, b, r, n=7):
    """A fluted shaft of white stone."""
    return _column(round(b - a, 3), r, n).move(0, a, 0)


@shared
def _hoop(r, h, mat, thick):
    return turned([(r * 0.92, -h / 2), (r + thick, -h * 0.36), (r + thick * 1.2, 0), (r + thick, h * 0.36), (r * 0.92, h / 2)], mat, sides=10, e=0.8)


def hoop(r, y, h=0.07, mat="zloto", thick=0.026):
    """A gold ring at height y."""
    return _hoop(r, h, mat, thick).move(0, y, 0)


@shared
def capital(r, h, w=1.75, sides=8):
    """The head of a column: a golden astragal, a white bell, a stepped abacus; from the origin up, h tall."""
    return join(turned([(r * 0.95, 0), (r * 1.3, h * 0.06), (r * 1.3, h * 0.17), (r * 1.02, h * 0.23)], "zloto", sides=sides, e=0.8),
                turned([(r * 1.02, h * 0.2), (r * 1.1, h * 0.42), (r * w * 0.93, h * 0.76)], "biel", sides=sides),
                turned([(r * w * 0.92, h * 0.74), (r * w, h * 0.77), (r * w, h * 0.9), (r * w * 0.86, h * 0.92), (r * w * 0.8, h), (r * 0.6, h)], "zloto", sides=sides, e=0.8, smooth=False))


@shared
def vine_(l, r, turns, w, start, mat):
    return sweep(spiral(0, l, r, turns, max(5, int(abs(turns) * 8) + 1), start=start), w, mat, sides=4, caps=(False, False), up=(0, 1, 0), flat=1.6)


def coil(a, b, r, turns=1.0, w=0.02, start=0, mat="zloto"):
    """A golden band wound round a shaft."""
    return vine_(round(b - a, 3), r, turns, w, start, mat).move(0, a, 0)


FEATHER = [(-0.1, 0.0), (0.1, 0.0), (0.145, 0.3), (0.155, 0.6), (0.115, 0.84), (0.02, 1.0), (-0.1, 0.76), (-0.135, 0.42)]


@shared
def _feather(l, mat, edge):
    return plate(poly([(x * l, y * l) for x, y in FEATHER]), 0.036 * l ** 0.5 * 0.9, mat, bevel=0.034 * l ** 0.5 * 0.75, edge=edge)


def feather_(l, fat=1.0, left=False, mat="piorko", edge="zloto"):
    """A feather of enamel in a gold frame along +Y, its rounded tip leaning to +X (left: -X). Painted in three sizes only."""
    b = min((0.18, 0.32, 0.55), key=lambda q: abs(math.log(q / l)))
    k = l / b
    return _feather(b, mat, edge).scale(k * fat * (-1 if left else 1), k, k)


def fan(P, n, t, l, a, fat=1.0, z=0.011, left=False, mat="piorko", edge="zloto"):
    """n feathers along the path P: `t` = shares of the path (first, last), `l` = lengths and `a` = degrees from +Y towards +X (lists, spread
    evenly). Each is as wide as the gap to its neighbours asks for, times `fat`, so the wing closes. Every other one lies a step higher."""
    g = lambda q, i: float(np.interp(i / max(1, n - 1), np.linspace(0, 1, len(q)), q)) if isinstance(q, (tuple, list)) else q
    root = [along(P, g(t, i))[0] for i in range(n)]
    ax = [v3(math.sin(math.radians(g(a, i))), math.cos(math.radians(g(a, i))), 0) for i in range(n)]
    out = []
    # the first feather of each size carries the painting for all: a raised one near the tip, where nothing shades it
    for i in sorted(range(n), key=lambda i: (i % 2 == 0, -i)):
        q = g(l, i)
        near = [root[j] + ax[j] * g(l, j) * 0.72 - root[i] for j in (i - 1, i + 1) if 0 <= j < n]
        gap = max(np.linalg.norm(d - ax[i] * float(d @ ax[i])) for d in near)
        w = min(2.6, max(0.9, 1.12 * gap / (0.28 * q))) * g(fat, i)
        out.append(feather_(q, w, left, mat, edge).turn(z=-g(a, i)).move(root[i][0], root[i][1], root[i][2] + (z if i % 2 else -z)))
    return join(*out)


def bone_(P, r, mat="zloto", flat=0.9, sides=6):
    """The golden leading edge of a wing, ending in a point."""
    return sweep(P, r, mat, sides=sides, flat=flat, up=(0, 0, 1), caps=(True, False))


@shared
def lozenge(h, w=0.42, rim=1.35, mat="krysztal"):
    """A cut crystal in a golden setting, h = half its height, standing along Y on the XY plane, looking at +Z."""
    s = [(0, 1.0), (-w, 0.3), (-w, -0.2), (0, -1.0), (w, -0.2), (w, 0.3)]
    return join(turned([(h, 0), (h * 0.62, h * 0.26), (0, h * 0.34)], mat, section=s, smooth=False, e=0.6),
                turned([(h * rim * 1.12, -h * 0.2), (h * rim, h * 0.12), (h * 0.96, h * 0.1)], "zloto", section=s, smooth=False, e=0.7)).turn(x=90).scale(-1, 1, 1)


def lozenges(h, x, y, z, **kw):
    return join(lozenge(h, **kw).move(x, y, z), lozenge(h, **kw).turn(y=180).move(x, y, -z))


@shared
def _stud(mat):
    return turned([(0.03, -0.004), (0.026, 0.014), (0, 0.024)], mat, sides=6, e=0.7).turn(x=90)


def stud(x, y, z, r=0.03, mat="zloto"):
    return _stud(mat).scale(r / 0.03).move(x, y, z)


def studs(pts, z, r=0.03, mat="zloto"):
    m = join(*[stud(x, y, z, r, mat) for x, y in pts])
    return join(m, *[stud(-x, y, z, r, mat).turn(y=180) for x, y in pts])


@shared
def ray(l, w=0.05, t=0.03, mat="zloto"):
    """One straight ray of an aureole along +Y."""
    return turned([(w * 0.75, -0.02), (w, l * 0.12), (0, l)], mat, sides=4, flat=t / w, smooth=False, e=0.5)


def rays(R, items, at=(0, 0), w=0.05, t=0.03, mat="zloto"):
    """Rays on a circle: items = [(degrees from +Y towards +X, length), ...]."""
    return join(*[ray(l, w, t, mat).move(0, R, 0).turn(z=-a).move(*at, 0) for a, l in items])


@shared
def jewel(r, l, cage=4):
    """The end of a haft: a tall crystal in a golden cage that meets in a point; from the origin down, l long."""
    return join(turned([(r * 0.95, 0.03), (r * 1.4, 0.0), (r * 1.4, -0.05), (r * 1.05, -0.09), (0, -0.09)], "zloto", sides=8, e=0.8),
                turned([(r * 0.8, -0.07), (r * 1.25, -l * 0.42), (r * 0.6, -l * 0.7), (0, -l * 0.8)], "krysztal", sides=6, smooth=False),
                ring(sweep(curve([(r * 1.2, -0.05, 0), (r * 1.62, -l * 0.38, 0), (r * 0.9, -l * 0.68, 0), (0, -l * 0.8, 0)], 5), [r * 0.3, r * 0.36, r * 0.26, r * 0.2], "zloto", sides=4), cage, start=45),
                turned([(r * 0.2, -l * 0.68), (r * 0.62, -l * 0.74), (0, -l)], "zloto", sides=6, e=0.7))


@shared
def plinth(r, l):
    """The foot of a long staff: an upturned capital, a white cone and a golden point; from the origin down."""
    return join(turned([(r * 0.95, 0.02), (r * 1.45, 0), (r * 1.45, -0.05), (r * 1.15, -0.08)], "zloto", sides=8, e=0.8),
                turned([(r * 1.15, -0.06), (r * 1.6, -l * 0.42), (r * 0.7, -l * 0.74)], "biel", sides=8, smooth=False),
                ring(turned([(r * 0.24, 0), (r * 0.3, l * 0.3), (0, l * 0.42)], "zloto", sides=4, smooth=False).turn(z=-20).move(r * 1.2, -l * 0.48, 0), 4),
                turned([(r * 0.95, -l * 0.62), (r * 0.95, -l * 0.7), (0, -l)], "zloto", sides=6, e=0.7))


@shared
def cup(r, l, n=4, lean=0.45, w=0.44, mat="biel"):
    """White pointed leaves standing round a haft of radius r like the bell of a lily capital: from the origin up."""
    p = plate(poly([(-0.45 * w * l, 0), (0.45 * w * l, 0), (0.66 * w * l, 0.42 * l), (0, l), (-0.66 * w * l, 0.42 * l)]), 0.022, mat, bevel=0.024, edge="zloto")
    p.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + r + lean * l * (V[:, 1] / l) ** 1.8 - V[:, 0] ** 2 * 1.2], 1))
    return ring(p, n)


def panel(P, wa, wb, t, mat="biel", b=0.022, s0=0.0, s1=1.0, n=14, rim=None):
    """A flat limb along the path: `wa` studs to its right (a bow's back), `wb` to its left (numbers or functions of the share), white in a golden frame."""
    A, B = [], []
    for i in range(n):
        s = s0 + (s1 - s0) * i / (n - 1)
        p, d, q = along(P, s)
        f = lambda w: w(s) if callable(w) else w
        A.append(p + q * f(wa))
        B.append(p - q * f(wb))
    return slab(poly([(p[0], p[1]) for p in A + B[::-1]]), t, mat, b, rim=rim)


def arch(w, y0, y1, n=4):
    """A pointed window: half width w, from y0 to its point at y1."""
    ys = y1 - (y1 - y0) * 0.5
    side = [(w * math.cos(math.radians(80 * i / n)) ** 0.8 if i < n else 0, ys + (y1 - ys) * math.sin(math.radians(90 * i / n))) for i in range(n + 1)]
    return sym([(0, y1)] + side[::-1][1:] + [(w, y0)])


# ------------------------------------------------------------------------------------------------ one hand

SWORD = [(0.52, -0.13, 0.13, 0.062), (0.78, -0.13, 0.13, 0.062), (0.9, -0.2, 0.2, 0.06), (1.0, -0.165, 0.165, 0.058), (2.5, -0.15, 0.15, 0.042), (3.08, 0, 0, 0.008)]


def sword1h():
    # wings lifted along the blade
    P = curve([(0.05, 0.43, 0), (0.28, 0.42, 0), (0.5, 0.5, 0), (0.68, 0.74, 0)], 9)
    w = join(bone_(P, [0.075, 0.07, 0.055, 0.045, 0.0]), fan(P, 5, (0.3, 0.9), (0.24, 0.32, 0.34), (146, 76), 1.0))
    return join(
        grip(-0.36, 0.34, 0.09), hoop(0.09, -0.34), hoop(0.09, 0.33), jewel(0.088, 0.36).move(0, -0.36, 0),
        blade(SWORD, "ostrze", edge="ostrzez", bevel=0.42, fuller=-0.35, fuller_mat="zloto"),
        mirror(w), slab(sym([(0, 0.92), (0.1, 0.62), (0.17, 0.46), (0.1, 0.32), (0, 0.3)]), 0.095, "biel", 0.035), lozenges(0.12, 0, 0.5, 0.095),
    )


def saber_stations():
    st = []
    for i in range(15):
        s = i / 14
        c = 0.02 + 0.3 * math.sin(2.3 * s) - 0.66 * s ** 2.5
        w = 0.105 + 0.05 * math.sin(math.pi / 2 * min(1, s / 0.62)) if s < 0.62 else 0.155 * (1 - ((s - 0.62) / 0.38) ** 1.7)
        st.append((0.44 + 2.58 * s, c - w, c + w, 0.054 * (1 - 0.6 * s)))
    return st


def saber1h():
    st = saber_stations()
    ys = [q[0] for q in st]
    # a strip of scales in a golden frame along the back
    a = [(q[1] + 0.012, q[0]) for q in st[1:12]]
    b = [(q[1] + 0.012 + (q[2] - q[1]) * 0.36 * (1 - max(0, i - 6) / 5.2), q[0]) for i, q in enumerate(st[1:12])]
    side = plate(poly(a + b[::-1]), 0.014, "luska", bevel=0.014, edge="zloto", sharp=False, rim=0.006, back=False)
    side.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.interp(V[:, 1], ys, [q[3] for q in st])], 1))
    bow_ = curve([(0.04, 0.42, 0), (0.3, 0.4, 0), (0.47, 0.16, 0), (0.42, -0.16, 0), (0.24, -0.36, 0), (0.05, -0.4, 0)], 13)
    return join(
        grip(-0.36, 0.34, 0.095, "biel"), coil(-0.3, 0.3, 0.098, 1.25, 0.018), hoop(0.095, -0.34), hoop(0.095, 0.34, 0.09), jewel(0.09, 0.34).move(0, -0.38, 0),
        blade(st, "ostrze", edge="ostrzez", single=True, bevel=0.66), side, side.copy().scale(1, 1, -1),
        # the knuckle guard is a folded wing
        sweep(bow_, [0.05, 0.062, 0.055, 0.042, 0.034, 0.03], "zloto", sides=6, flat=1.2, up=(0, 0, 1)),
        fan(bow_, 6, (0.16, 0.68), (0.28, 0.4, 0.42, 0.34), (118, 200), 1.0, left=True),
        slab(poly([(-0.17, 0.36), (0.16, 0.36), (0.22, 0.46), (0.1, 0.6), (0.02, 0.74), (-0.1, 0.6), (-0.2, 0.5)]), 0.095, "biel", 0.03), lozenges(0.095, 0.0, 0.49, 0.095),
        feather_(0.34, 1.2).turn(z=62).move(-0.12, 0.44, 0),
    )


def burst(r, n=8, inner=0.4):
    """A flat sun with straight rays, long and short in turn."""
    pts = []
    for i in range(2 * n):
        a = math.pi * i / n
        q = (r if i % 4 == 0 else r * 0.66) if i % 2 == 0 else r * inner * 0.55
        pts.append((q * math.sin(a), q * math.cos(a)))
    return poly(pts)


def axe1h():
    y = 1.6
    c = (0.02, y)
    moon = path([(0.3, y + 0.62), (0.68, y + 0.46), (0.9, y + 0.16), (0.96, y - 0.18), (0.86, y - 0.52), (0.6, y - 0.82)],
                [(0.6, y - 0.82), (0.64, y - 0.5), (0.56, y - 0.28), (0.38, y - 0.16), (0.12, y - 0.12)], [(0.12, y - 0.12), (0.12, y + 0.12)],
                [(0.12, y + 0.12), (0.36, y + 0.14), (0.44, y + 0.28), (0.42, y + 0.44), (0.3, y + 0.62)])
    P = curve([(-0.08, y + 0.08, 0), (-0.24, y + 0.2, 0), (-0.34, y + 0.4, 0)], 5)
    return join(
        grip(-0.32, 0.44, 0.098), hoop(0.098, 0.44), hoop(0.098, -0.3), jewel(0.095, 0.36).move(0, -0.32, 0), column(0.46, 1.16, 0.096), coil(0.48, 1.12, 0.1, 1.0, 0.022), capital(0.094, 0.24).move(0, 1.12, 0),
        plate(moon, 0.045, "biel", bevel=0.085, edge="ostrzez"), both_z(plate(burst(0.2), 0.02, "zloto", bevel=0.02, back=False).move(0.0, 0, 0.045)).move(0.62, y - 0.02, 0),
        # the boss: a crystal in a ring
        turned([(0.1, -0.24), (0.15, -0.18), (0.15, 0.18), (0.1, 0.24)], "biel", at=(0, y, 0), sides=8, smooth=False), hoop(0.14, y - 0.2, 0.08), hoop(0.14, y + 0.2, 0.08),
        both_z(join(turned([(0.24, 0.0), (0.24, 0.12), (0.2, 0.17), (0.16, 0.15)], "zloto", sides=12, e=0.8), turned([(0.17, 0.14), (0.12, 0.2), (0, 0.22)], "krysztal", sides=8, smooth=False)).turn(x=90)).move(*c, 0),
        turned([(0.1, 0), (0.13, 0.04), (0.06, 0.1), (0, 0.4)], "zloto", at=(0, y + 0.22, 0), sides=6),
        # three feathers behind
        bone_(P, [0.06, 0.05, 0.0]), fan(P, 4, (0.05, 0.8), (0.36, 0.42, 0.4), (-112, -34), 1.0, left=True),
    )


def mace1h():
    y = 1.42
    fl = path([(0.1, -0.06), (0.24, 0.06), (0.3, 0.26), (0.3, 0.46)], [(0.3, 0.46), (0.22, 0.6)], [(0.22, 0.6), (0.36, 0.6), (0.46, 0.7)], [(0.46, 0.7), (0.52, 0.52)], [(0.52, 0.52), (0.66, 0.46)],
              [(0.66, 0.46), (0.5, 0.34), (0.42, 0.14), (0.38, -0.02)], [(0.38, -0.02), (0.47, -0.1)], [(0.47, -0.1), (0.3, -0.14), (0.1, -0.2)])
    return join(
        grip(-0.34, 0.62, 0.098), coil(-0.3, 0.58, 0.1, 1.6, 0.016), hoop(0.098, -0.32), hoop(0.098, 0.62, 0.09), jewel(0.095, 0.36).move(0, -0.32, 0),
        column(0.64, 1.02, 0.1), capital(0.1, 0.28, 1.6).move(0, 0.98, 0),
        turned([(0.12, -0.22), (0.18, -0.12), (0.12, 0.0)], "zlotor", at=(0, y, 0), sides=8),
        crystal(0.2, 0.98, "krysztal", sides=6, cut=0.6, at=(0, y + 0.4, 0), top=0.46, base=0.44),
        ring(join(slab(fl, 0.042, "biel", 0.028), studs([(0.37, 0.36)], 0.04, 0.045, "krysztal")), 6).move(0, y, 0),
        ring(turned([(0.03, 0), (0.035, 0.24), (0.0, 0.62)], "zloto", sides=4, smooth=False).turn(z=-16).move(0.13, -0.06, 0), 6, start=30).move(0, y, 0),
    )


FLAIL = (0.5, 1.35, 0)


def flail1h():
    c, R = FLAIL, 0.335
    strap = turned([(R - 0.01, -0.05), (R + 0.028, -0.036), (R + 0.028, 0.036), (R - 0.01, 0.05)], "zloto", sides=18, e=0.8)
    pyr = join(turned([(0.09, -0.03), (0.085, 0.02), (0.06, 0.04)], "zloto", sides=6, e=0.8), turned([(0.06, 0.03), (0, 0.33)], "zloto", sides=4, smooth=False, e=0.6))
    gem_ = turned([(0.1, -0.02), (0.1, 0.03), (0.075, 0.045)], "zloto", sides=6, e=0.8, smooth=False), turned([(0.08, 0.03), (0.05, 0.075), (0, 0.09)], "krysztal", sides=6, smooth=False)
    corners = [unit((x, y, z)) for x in (1, -1) for y in (1, -1) for z in (1, -1)]
    tilt = rot(z=20, x=15)
    return join(
        grip(-0.22, 0.66, 0.1), hoop(0.1, -0.2), hoop(0.1, 0.66, 0.09), jewel(0.096, 0.3).move(0, -0.2, 0),
        capital(0.1, 0.24, 1.5).move(0, 0.68, 0), cup(0.08, 0.24, 4, -0.1).move(0, 0.9, 0), turned([(0.09, 0), (0.05, 0.2), (0, 0.24)], "zloto", at=(0, 0.9, 0), sides=6),
        torus(0.07, 0.026, "zloto", at=(0, 1.18, 0), axis="z", n=10, sides=5),
        chain(curve([(0, 1.22, 0), (0.0, 1.5, 0), (0.08, 1.84, 0), (0.28, 2.05, 0), (0.45, 1.98, 0), (0.5, 1.75, 0)], 16), "zloto", link=0.15, r=0.028),
        ball(R, "biel", at=c, sides=14, rings=8),
        *[strap.copy(twin=i > 0).turn(*q).warp(lambda V: V @ tilt.T).move(*c) for i, q in enumerate(((0, 0, 0), (90, 0, 0), (0, 0, 90)))],
        copies(pyr, [lambda m, d=d: m.point(tilt @ d, v3(*c) + tilt @ d * R * 0.97) for d in corners]),
        copies(join(*gem_), [lambda m, d=d: m.point(tilt @ v3(*d), v3(*c) + tilt @ v3(*d) * (R + 0.01)) for d in ((1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]),
    )


def scepter():
    # an open ring of light: a white crescent outside, a golden hoop inside, a crystal hung between
    y = 1.36
    moon = disc(0.42, 28).difference(affinity.translate(disc(0.335, 28), 0, 0.055)).difference(box(-0.09, 0.2, 0.09, 1))
    leaf_ = path([(0.05, -0.64), (0.22, -0.55), (0.43, -0.42), (0.56, -0.2), (0.6, 0.1)], [(0.6, 0.1), (0.46, -0.16), (0.28, -0.35), (0.05, -0.42)])
    return join(
        grip(-0.36, 0.46, 0.088), hoop(0.088, -0.34), hoop(0.088, 0.46, 0.09), plinth(0.088, 0.34).move(0, -0.36, 0), column(0.48, 0.74, 0.088), capital(0.088, 0.2).move(0, 0.7, 0),
        join(plate(moon, 0.055, "biel", bevel=0.035, edge="zloto"), torus(0.27, 0.024, "zloto", at=(0, 0.02, 0), axis="z", n=20, sides=5),
             mirror(slab(leaf_, 0.045, "biel", 0.024)), crystal(0.12, 0.5, "krysztal", sides=6, cut=0.6, at=(0, 0.02, 0)),
             turned([(0.075, -0.52), (0.1, -0.44), (0.035, -0.34), (0.05, -0.27), (0, -0.2)], "zloto", sides=6),
             # the spire through the top of the ring
             turned([(0, 0.18), (0.035, 0.26), (0.03, 0.34), (0.085, 0.4), (0.03, 0.47), (0, 0.72)], "zloto", sides=6, smooth=False),
             rays(0.4, [(38, 0.17), (-38, 0.17), (72, 0.15), (-72, 0.15)], w=0.045)).move(0, y, 0),
    )


def wand():
    # a slender column wound in gold, a lily of enamel and a tall crystal
    return join(
        grip(-0.24, 0.3, 0.092, "ciemna"), coil(-0.22, 0.28, 0.096, 1.0, 0.018), hoop(0.092, 0.31, 0.08),
        turned([(0.09, 0.03), (0.125, 0.0), (0.09, -0.04), (0.135, -0.1), (0.12, -0.16), (0.05, -0.2), (0.045, -0.23), (0, -0.28)], "zloto", at=(0, -0.24, 0), sides=9, e=0.8),
        column(0.32, 0.8, 0.078, 6), coil(0.34, 0.78, 0.083, 0.9, 0.02), hoop(0.078, 0.56, 0.05), capital(0.075, 0.18, 1.6).move(0, 0.76, 0),
        cup(0.062, 0.36, 4, 0.12, 0.46).move(0, 0.9, 0), ring(ray(0.32, 0.03, 0.03).turn(z=-9).move(0.09, 0.9, 0), 4, start=45),
        crystal(0.115, 0.62, "krysztal", sides=6, cut=0.62, at=(0, 1.2, 0), top=0.34, base=0.28),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2 = [(1.2, -0.17, 0.17, 0.075), (1.5, -0.17, 0.17, 0.073), (1.62, -0.29, 0.29, 0.07), (1.74, -0.19, 0.19, 0.068), (2.02, -0.19, 0.19, 0.064), (2.12, -0.255, 0.255, 0.062), (2.22, -0.185, 0.185, 0.06),
          (3.7, -0.16, 0.16, 0.042), (4.3, 0, 0, 0.008)]


def sword2h():
    # wings folded down over the hands
    P = curve([(0.05, 1.12, 0), (0.32, 1.25, 0), (0.66, 1.2, 0), (0.9, 0.92, 0)], 11)
    w = join(bone_(P, [0.09, 0.085, 0.07, 0.05, 0.0]), fan(P, 7, (0.24, 0.94), (0.3, 0.46, 0.5, 0.42), (178, 152), 1.0),
             fan(P, 5, (0.28, 0.82), (0.17, 0.24, 0.24), (174, 150), 1.0, z=0.034, edge="ostrzez"))
    return join(
        grip(-0.66, 0.96, 0.095, "ciemna"), *[hoop(0.095, q, 0.07) for q in (-0.64, 0.16, 0.95)], jewel(0.098, 0.46).move(0, -0.68, 0),
        blade(SWORD2, "ostrzez", edge="ostrze", bevel=0.34, fuller=0.35, fuller_mat="biel"),
        mirror(w), slab(sym([(0, 1.6), (0.12, 1.32), (0.2, 1.14), (0.13, 0.96), (0, 0.92)]), 0.115, "biel", 0.04), lozenges(0.17, 0, 1.16, 0.115),
        turned([(0.095, 0), (0.15, 0.05), (0.13, 0.12)], "zloto", at=(0, 0.9, 0), sides=8),
    )


def axe2h():
    y = 2.78
    # the inner side of each blade is cut in two round arches
    wing_ = path([(0.36, 0.78), (0.72, 0.62), (0.97, 0.3), (1.04, 0.0), (0.97, -0.3), (0.72, -0.62), (0.36, -0.78)],
                 [(0.36, -0.78), (0.5, -0.56), (0.48, -0.34), (0.32, -0.26)], [(0.32, -0.26), (0.36, -0.14)], [(0.36, -0.14), (0.1, -0.13)], [(0.1, -0.13), (0.1, 0.13)], [(0.1, 0.13), (0.36, 0.14)],
                 [(0.36, 0.14), (0.32, 0.26)], [(0.32, 0.26), (0.48, 0.34), (0.5, 0.56), (0.36, 0.78)])
    side = join(plate(wing_, 0.055, "biel", bevel=0.1, edge="ostrzez"), both_z(plate(burst(0.27), 0.022, "zloto", bevel=0.022, back=False).move(0, 0, 0.055)).move(0.66, 0, 0),
                studs([(0.66, 0.0)], 0.07, 0.05, "krysztal"))
    return join(
        grip(-0.42, 1.1, 0.098), hoop(0.098, -0.4), hoop(0.098, 0.34), hoop(0.098, 1.1, 0.09), plinth(0.1, 0.44).move(0, -0.4, 0),
        column(1.12, 2.24, 0.1), coil(1.16, 2.2, 0.104, 1.5, 0.022), hoop(0.1, 1.66), capital(0.1, 0.28).move(0, 2.18, 0),
        turned([(0.12, -0.36), (0.17, -0.3), (0.17, 0.3), (0.12, 0.36)], "biel", at=(0, y, 0), sides=8, smooth=False), hoop(0.16, y - 0.28, 0.09), hoop(0.16, y + 0.28, 0.09),
        mirror(side.move(0, y, 0)), lozenges(0.26, 0, y, 0.16),
        turned([(0.12, 0), (0.14, 0.05), (0.06, 0.12), (0.1, 0.2), (0.05, 0.27), (0, 0.6)], "zloto", at=(0, y + 0.3, 0), sides=6, smooth=False),
    )


def hammer2h():
    # the head is a drum of a column lying on its side, between its two capitals
    y = 3.1
    x_ = lambda prof, mat, sides=8, **kw: turned(prof, mat, sides=sides, axis=(1, 0, 0), **kw)
    sec = flutes(10, 0.85)
    drum = sweep(line((-0.44, 0, 0), (0.56, 0, 0), 2), 0.27, "biel", section=sec, caps=(False, False), smooth=False)
    front = join(x_([(0.27, 0.4), (0.33, 0.44), (0.33, 0.5), (0.3, 0.52)], "zloto", 8, phase=22.5, smooth=False), x_([(0.3, 0.5), (0.4, 0.62), (0.4, 0.8)], "biel", 8, phase=22.5, smooth=False),
                 x_([(0.42, 0.6), (0.44, 0.62), (0.44, 0.67), (0.4, 0.69)], "zloto", 8, phase=22.5, smooth=False), x_([(0.4, 0.78), (0.44, 0.8), (0.44, 0.87), (0.36, 0.93), (0.2, 0.93)], "zloto", 8, phase=22.5, smooth=False),
                 x_([(0.24, 0.92), (0.16, 1.0), (0, 1.04)], "krysztal", 8, phase=22.5, smooth=False))
    back = join(x_([(0.27, -0.28), (0.32, -0.32), (0.32, -0.38), (0.28, -0.4)], "zloto", 8, phase=22.5, smooth=False), x_([(0.28, -0.38), (0.35, -0.52), (0.33, -0.56)], "biel", 8, phase=22.5, smooth=False),
                x_([(0.33, -0.54), (0.36, -0.57), (0.36, -0.62), (0.2, -0.68), (0, -0.84)], "zloto", 8, phase=22.5, smooth=False))
    return join(
        grip(-0.36, 1.1, 0.098), hoop(0.098, -0.34), hoop(0.098, 0.34), hoop(0.098, 1.1, 0.09), jewel(0.1, 0.42).move(0, -0.34, 0),
        column(1.12, 2.62, 0.098), hoop(0.098, 1.6), hoop(0.098, 2.1), coil(1.64, 2.06, 0.102, 0.7, 0.022), capital(0.1, 0.3, 1.9).move(0, 2.54, 0),
        join(drum, front.outward().move(0.1, 0, 0), back.outward().move(-0.1, 0, 0)).move(0, y, 0),
        # a saddle over the drum with an arch on either cheek, and a spire
        slab(box(-0.07, -0.31, 0.19, 0.31), 0.3, "biel", 0.03).move(0, y, 0), both_z(slab(arch(0.085, -0.2, 0.22), 0.02, "krysztal", 0.02, back=False).move(0.0, 0, 0.3)).move(0.06, y, 0),
        turned([(0.13, 0), (0.15, 0.04), (0.07, 0.1), (0.1, 0.16), (0.04, 0.22), (0, 0.42)], "zloto", at=(0.06, y + 0.3, 0), sides=6, smooth=False),
    )


SPEAR = [(2.96, -0.1, 0.1, 0.06), (3.14, -0.25, 0.25, 0.062), (3.34, -0.21, 0.21, 0.06), (3.7, -0.16, 0.16, 0.05), (4.42, 0, 0, 0.008)]


def spear2h():
    P = curve([(0.05, 2.72, 0), (0.24, 2.76, 0), (0.4, 2.92, 0), (0.46, 3.16, 0)], 8)
    return join(
        grip(-0.5, 1.1, 0.09, "ciemna"), *[hoop(0.09, q, 0.08) for q in (-0.5, 0.36, 1.1)],
        column(-1.4, -0.5, 0.092), coil(-1.36, -0.54, 0.096, 1.0, 0.022), column(1.12, 2.44, 0.092), coil(1.16, 2.4, 0.096, 1.5, 0.022), hoop(0.092, 1.78, 0.08),
        plinth(0.1, 0.44).move(0, -1.38, 0), capital(0.094, 0.3, 1.7).move(0, 2.4, 0),
        turned([(0.13, 0), (0.09, 0.08), (0.11, 0.3)], "zlotor", at=(0, 2.68, 0), sides=8),
        blade(SPEAR, "ostrze", edge="ostrzez", bevel=0.42, fuller=-0.25),
        # wings lifted either side of the head
        mirror(join(bone_(P, [0.07, 0.065, 0.05, 0.0]), fan(P, 5, (0.25, 0.95), (0.3, 0.42, 0.44), (116, 40), 1.0))),
        slab(sym([(0, 3.72), (0.075, 3.4), (0.13, 3.14), (0.1, 2.92), (0, 2.78)]), 0.085, "biel", 0.03), lozenges(0.2, 0, 3.14, 0.085),
    )


def shaft(y0, y1, dark=False, turns=(1.2, 2.0)):
    """The haft of a staff: a plain grip between two fluted, gold-wound columns."""
    return join(grip(-0.72, 0.72, 0.09, "ciemna" if dark else "luska"), hoop(0.09, -0.72, 0.08), hoop(0.09, 0.72, 0.08), column(y0, -0.72, 0.092), column(0.72, y1, 0.092),
                coil(y0 + 0.04, -0.77, 0.096, turns[0], 0.022), coil(0.78, y1 - 0.05, 0.096, turns[1], 0.022))


def staff():
    # a ring of enamel with straight rays, the crystal hung in its middle
    y = 3.2
    rim_ = disc(0.46, 28, hole=0.34)
    arm = path([(0.04, -0.78), (0.14, -0.66), (0.24, -0.56), (0.4, -0.52)], [(0.4, -0.52), (0.3, -0.4), (0.18, -0.36), (0.04, -0.4)])
    return join(
        shaft(-1.7, 2.24), plinth(0.096, 0.46).move(0, -1.68, 0), capital(0.092, 0.28).move(0, 2.2, 0),
        join(slab(rim_, 0.055, "biel", 0.03), rays(0.44, [(0, 0.5), (45, 0.24), (-45, 0.24), (90, 0.36), (-90, 0.36), (135, 0.24), (-135, 0.24)], w=0.07, t=0.05),
             both_z(join(*[stud(0.4 * math.sin(math.radians(a)), 0.4 * math.cos(math.radians(a)), 0.053, 0.032) for a in (0, 45, -45, 90, -90, 135, -135)])),
             mirror(slab(arm, 0.05, "biel", 0.024)), turned([(0.09, -0.72), (0.13, -0.62), (0.06, -0.46), (0.08, -0.36), (0, -0.24)], "zloto", sides=6),
             crystal(0.14, 0.58, "krysztal", sides=6, cut=0.6)).move(0, y, 0),
        ring(ray(0.22, 0.04, 0.04).turn(z=-34).move(0.13, 2.42, 0), 4, start=45),
    )


def runestaff():
    # a burst of crystals before a toothed golden wheel
    y = 3.14
    spikes = [(0, 0.86, 0.12), (38, 0.6, 0.095), (-38, 0.6, 0.095), (76, 0.52, 0.085), (-76, 0.52, 0.085), (114, 0.46, 0.08), (-114, 0.46, 0.08)]
    sh = lambda l, r: turned([(r * 0.55, 0), (r, l * 0.42), (0, l)], "krysztal", sides=5, smooth=False, e=0.5)
    wheel = unary_union([disc(0.4, 28, hole=0.34), *[affinity.rotate(box(-0.022, 0.36, 0.022, 0.5), a, origin=(0, 0)) for a in range(19, 360, 38) if abs(((a + 180) % 360) - 180) < 150]])
    return join(
        shaft(-1.76, 2.3, turns=(1.0, 2.4)), jewel(0.1, 0.5).move(0, -1.74, 0), ring(feather_(0.32, 1.3).turn(z=-172).move(0.11, -1.42, 0), 4, start=45),
        capital(0.092, 0.28).move(0, 2.26, 0), cup(0.08, 0.42, 5, 0.35).move(0, 2.5, 0), hoop(0.1, 1.5),
        join(slab(wheel, 0.03, "zloto", 0.012), *[sh(l, r).move(0, 0.06, 0).turn(z=-a) for a, l, r in spikes],
             *[sh(0.42, 0.08).move(0, 0.04, 0).turn(z=-a).turn(x=q) for a, q in ((20, 42), (-20, -42), (40, -50), (-40, 50))],
             turned([(0.08, -0.4), (0.16, -0.2), (0.2, -0.02), (0.1, 0.12)], "zlotor", sides=8)).scale(1.15).move(0, y, 0),
    )


def raised(k=1.0, n=6, coverts=4):
    """A wing lifted straight up, in the XY plane, to the right of the Y axis: about 0.75 k tall and 0.6 k wide, its root at the origin."""
    P = [p * k for p in curve([(0, 0, 0), (0.17, 0.05, 0), (0.29, 0.22, 0), (0.31, 0.46, 0), (0.4, 0.74, 0)], 11)]
    return join(bone_(P, [0.06 * k, 0.062 * k, 0.05 * k, 0.04 * k, 0.0]), fan(P, n, (0.2, 0.86), (0.26 * k, 0.34 * k, 0.36 * k, 0.34 * k), (118, 42), 1.0, z=0.011 * k ** 0.5),
                fan(P, coverts, (0.28, 0.72), (0.17 * k, 0.19 * k), (112, 46), 1.0, z=0.03 * k, edge="ostrzez") if coverts else None)


def holystaff():
    # two raised wings and a burning aureole between them; it looks forwards (+X)
    y = 3.14
    halo = join(torus(0.29, 0.028, "blask", axis="z", n=24, sides=6), rays(0.29, [(0, 0.24), *[(q * s, l) for q, l in ((30, 0.12), (60, 0.16), (90, 0.12)) for s in (1, -1)]], w=0.04, t=0.03, mat="blask"),
                crystal(0.115, 0.5, "krysztal", sides=6, cut=0.6))
    return join(
        shaft(-1.66, 2.2, dark=True, turns=(1.0, 1.6)), turned([(0.09, 0.02), (0.14, 0), (0.12, -0.08), (0.16, -0.2), (0.08, -0.34), (0, -0.52)], "zloto", at=(0, -1.64, 0), sides=6, smooth=False),
        ring(feather_(0.34, 1.2).turn(z=-164).move(0.1, -1.32, 0), 3), capital(0.092, 0.3).move(0, 2.16, 0),
        join(turned([(0.1, 2.44), (0.15, 2.52), (0.08, 2.66), (0.12, 2.76), (0.04, 2.84), (0, 2.92)], "zloto", sides=8), halo.move(0, y, 0),
             mirror(raised(1.12).move(0.06, 2.56, 0))).turn(y=90),
    )


# ------------------------------------------------------------------------------------------------ bows

SHORT = [(0, 0.28, 0), (0.05, 0.42, 0), (0.24, 0.6, 0), (0.27, 0.86, 0), (0.08, 1.14, 0), (-0.14, 1.36, 0), (-0.3, 1.64, 0)]
BOW = [(0, 0.28, 0), (0.04, 0.46, 0), (0.24, 0.66, 0), (0.29, 0.98, 0), (0.1, 1.34, 0), (-0.18, 1.62, 0), (-0.26, 1.84, 0), (-0.12, 2.0, 0)]
LONG = [(0, 0.28, 0), (0.05, 0.6, 0), (0.2, 0.92, 0), (0.18, 1.34, 0), (-0.02, 1.78, 0), (-0.26, 2.14, 0), (-0.52, 2.52, 0)]


def string(x, y, r=0.013):
    return strand([(x, -y, 0), (x, y, 0)], r, "ciecwa")


def on(P, t, m, out=0.0):
    """A piece on a limb: its +Y runs up the limb, +X looks away from the archer."""
    p, d, _ = along(P, t)
    return m.move(out, 0, 0).turn(z=math.degrees(math.atan2(-d[0], d[1]))).move(*p)


def shortbow():
    # stubby wings spread on the back of each limb
    P = curve(SHORT, 17)
    one = join(
        panel(P, lambda s: 0.075 - 0.035 * s, lambda s: 0.075 - 0.03 * s, 0.058, s0=0.03, s1=0.98),
        fan(P, 6, (0.2, 0.62), (0.3, 0.44, 0.48, 0.42), (122, 78), 1.0), fan(P, 4, (0.24, 0.54), (0.2, 0.24), (112, 78), 1.0, z=0.04, edge="ostrzez"),
        capital(0.095, 0.2, 1.5).move(0, 0.24, 0), on(P, 0.16, lozenge(0.13).move(0, 0, 0.06)), on(P, 0.16, lozenge(0.13).turn(y=180).move(0, 0, -0.06)),
        on(P, 0.93, join(hoop(0.05, -0.04, 0.08), turned([(0.05, 0), (0.055, 0.05), (0, 0.26)], "zloto", sides=5, smooth=False))), on(P, 0.74, hoop(0.058, 0, 0.07)),
    )
    x, y = along(P, 0.93)[0][:2]
    return join(grip(-0.28, 0.28, 0.095, "ciemna"), mirror(one, "y"), string(x - 0.03, y))


def bow():
    # smooth white curves; each end opens into a plume that curls forwards
    P = curve(BOW, 21)
    wide = lambda s: 0.05 + 0.055 * math.sin(math.pi * min(1, s * 1.15)) ** 1.0
    tip, d, _ = along(P, 0.96)
    plume = join(*[feather_(l, 1.35).turn(z=-a).move(tip[0] + dx, tip[1] + dy, z) for l, a, dx, dy, z in
                   ((0.44, 62, 0.0, 0.0, 0.0), (0.38, 92, 0.0, -0.06, 0.016), (0.32, 24, -0.02, 0.0, -0.016), (0.3, 118, -0.02, -0.12, -0.012))])
    one = join(
        panel(P, wide, wide, 0.055, s0=0.03, s1=0.97, n=18), plume, on(P, 0.93, hoop(0.055, 0, 0.09)),
        capital(0.095, 0.22, 1.5).move(0, 0.24, 0),
        # a pointed arch of gold on the elbow
        on(P, 0.3, slab(poly([(-0.1, -0.2), (0.09, -0.24), (0.2, 0.0), (0.09, 0.24), (-0.1, 0.2), (-0.04, 0.0)]), 0.072, "zloto", 0.022)), on(P, 0.3, lozenge(0.12, 0.45).move(0.05, 0, 0.072)),
        on(P, 0.3, lozenge(0.12, 0.45).turn(y=180).move(0.05, 0, -0.072)),
        on(P, 0.6, hoop(0.095, 0, 0.06).scale(1, 1, 0.75)), on(P, 0.68, hoop(0.085, 0, 0.05).scale(1, 1, 0.8)),
    )
    x, y = along(P, 0.87)[0][:2]
    return join(grip(-0.28, 0.28, 0.095), mirror(one, "y"), string(x - 0.055, y))


def longbow():
    # a slim column that bends; feathers lie along its outer half up to the tip
    P = curve(LONG, 21)
    one = join(
        sweep(P[:20], lambda t: 0.082 - 0.035 * t, "biel", sides=7, flat=0.85, up=(0, 0, 1), caps=(False, False)),
        fan(P, 7, (0.42, 0.86), (0.36, 0.56, 0.56, 0.44), (30, -12), 1.0), fan(P, 4, (0.44, 0.7), (0.26, 0.3), (28, 8), 1.0, z=0.036, edge="ostrzez"),
        capital(0.092, 0.22, 1.5).move(0, 0.24, 0), *[on(P, t, hoop(0.082 - 0.035 * t, 0, 0.065)) for t in (0.18, 0.36, 0.9)],
        on(P, 0.27, slab(sym([(0, 0.24), (0.085, 0.06), (0.085, -0.06), (0, -0.24)]), 0.075, "zloto", 0.03)), on(P, 0.27, lozenge(0.12, 0.42).move(0, 0, 0.075)), on(P, 0.27, lozenge(0.12, 0.42).turn(y=180).move(0, 0, -0.075)),
        on(P, 0.97, turned([(0.045, -0.06), (0.05, 0.02), (0, 0.2)], "zloto", sides=5, smooth=False)),
        on(P, 0.1, ray(0.22, 0.04, 0.04).turn(z=-58), 0.05),
    )
    x, y = along(P, 0.95)[0][:2]
    return join(grip(-0.28, 0.28, 0.092, "ciemna"), mirror(one, "y"), string(x - 0.02, y))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

def lay(m):
    """Drawn in XY as (across, forwards), laid flat with its face up."""
    return m.turn(y=90)


def bolt(y0, y1, x, k=1.0):
    return join(sweep(line((x, y0, 0), (x, y1, 0), 2), 0.02 * k, "zloto", sides=5), turned([(0.03, -0.03), (0.055, 0.0), (0.03, 0.04)], "zloto", at=(x, y1, 0), sides=6),
                crystal(0.06 * k, 0.34 * k, "krysztal", sides=4, at=(x, y1 + 0.14 * k, 0), top=0.2 * k, base=0.14 * k))


def trigger(x, y, k=1.0):
    return sweep(curve([(x, y + 0.14 * k, 0), (x - 0.15 * k, y + 0.12 * k, 0), (x - 0.17 * k, y - 0.08 * k, 0), (x, y - 0.12 * k, 0)], 8), 0.022 * k, "zloto", sides=5)


def crossbow():
    # the prod is a pair of spread wings, their feathers falling back towards the string
    P = curve([(0.04, 1.26, 0), (0.3, 1.38, 0), (0.58, 1.32, 0), (0.82, 1.1, 0), (0.98, 0.78, 0)], 13)
    w = join(panel(P, 0.035, lambda s: 0.1 * (1 - s) + 0.02, 0.05, n=12), fan(P, 8, (0.1, 0.86), (0.34, 0.5, 0.54, 0.46, 0.34), (186, 160), 1.0, left=True),
             fan(P, 5, (0.14, 0.66), (0.22, 0.28, 0.26), (184, 150), 1.0, z=0.036, left=True, edge="ostrzez"),
             ray(0.2, 0.05, 0.05).turn(z=-150).move(0.97, 0.84, 0), ray(0.26, 0.05, 0.05).turn(z=-62).move(0.8, 1.13, 0))
    butt_ = path([(0.075, -0.24), (0.04, -0.46), (0.02, -0.68)], [(0.02, -0.68), (-0.36, -0.6)], [(-0.36, -0.6), (-0.3, -0.42), (-0.17, -0.28), (-0.12, -0.22)])
    return join(
        sweep(line((-0.02, -0.26, 0), (-0.02, 0.3, 0), 3), 0.098, "ciemna", sides=10), slab(butt_, 0.105, "biel", 0.035, edge="biel"), slab(poly([(0.035, -0.62), (0.035, -0.7), (-0.38, -0.62), (-0.37, -0.54)]), 0.12, "zloto", 0.02),
        both_z(plate(burst(0.13), 0.018, "zloto", bevel=0.018, back=False).move(0, 0, 0.105)).move(-0.13, -0.47, 0),
        slab(poly([(-0.13, 0.24), (0.08, 0.24), (0.08, 1.44), (-0.06, 1.44), (-0.13, 1.1), (-0.17, 0.5)]), 0.09, "biel", 0.026), slab(poly([(-0.16, 0.24), (0.1, 0.24), (0.1, 0.36), (-0.18, 0.38)]), 0.112, "zloto", 0.022),
        both_z(slab(affinity.rotate(arch(0.06, 0.0, 0.42), 0, origin=(0, 0)), 0.012, "zloto", 0.012, back=False).move(-0.04, 0.48, 0.088)),
        copies(slab(box(0.07, 0.36, 0.125, 1.46), 0.02, "zloto", 0.01), [dict(move=(0, 0, 0.05)), dict(move=(0, 0, -0.05))]),
        slab(poly([(-0.14, 1.1), (0.1, 1.1), (0.15, 1.26), (0.1, 1.46), (-0.06, 1.5), (-0.17, 1.3)]), 0.125, "biel", 0.035), both_z(lozenge(0.11, 0.5).move(0, 0, 0.122)).move(-0.01, 1.28, 0),
        lay(mirror(w)).move(0.01, 0, 0), strand([(0.05, 0.8, 0.96), (0.14, 0.52, 0.0), (0.05, 0.8, -0.96)], 0.013, "ciecwa"),
        bolt(0.54, 1.44, 0.14), trigger(-0.13, 0.44),
    )


def heavycrossbow():
    # a vaulted prod: two arches of white and gold with pointed windows, a windlass on the stock
    outer = [(p[0], p[1]) for p in curve([(0.0, 1.62), (0.3, 1.74), (0.62, 1.68), (0.94, 1.42), (1.12, 1.06), (1.16, 0.74)], 14)]
    inner = [(p[0], p[1]) for p in curve([(1.08, 0.74), (0.96, 1.02), (0.76, 1.24), (0.5, 1.36), (0.26, 1.36), (0.0, 1.34)], 12)]
    body = poly(outer + inner)
    Q = curve([(0.0, 1.48), (0.28, 1.55), (0.56, 1.52), (0.85, 1.33), (1.04, 1.04), (1.12, 0.74)], 16)
    wins = []
    for t, h, r in ((0.24, 0.12, 0.085), (0.4, 0.125, 0.085), (0.56, 0.115, 0.08), (0.71, 0.095, 0.068)):
        p, d, n = along(Q, t)
        wins.append(affinity.translate(affinity.rotate(arch(r, -h, h * 1.15, 3), math.degrees(math.atan2(d[1], d[0])), origin=(0, 0)), p[0], p[1]))
    crank = [v3(0.04, 0.6, 0.16), v3(0.04, 0.6, 0.4), v3(-0.18, 0.46, 0.41), v3(-0.18, 0.46, 0.66)]
    butt_ = path([(0.08, -0.24), (0.06, -0.5), (0.03, -0.84)], [(0.03, -0.84), (-0.4, -0.8)], [(-0.4, -0.8), (-0.32, -0.62)], [(-0.32, -0.62), (-0.26, -0.44), (-0.17, -0.3), (-0.12, -0.22)])
    end = join(ray(0.34, 0.07, 0.06).turn(z=-166).move(1.12, 0.84, 0), ray(0.3, 0.06, 0.055).turn(z=-70).move(1.0, 1.32, 0), ray(0.26, 0.06, 0.055).turn(z=-28).move(0.64, 1.64, 0), hoop(0.075, 0, 0.09).turn(z=8).move(1.12, 0.82, 0))
    return join(
        sweep(line((-0.02, -0.26, 0), (-0.02, 0.3, 0), 3), 0.104, "ciemna", sides=10),
        slab(butt_, 0.12, "luska", 0.035, edge="biel"), slab(poly([(0.05, -0.76), (0.05, -0.87), (-0.43, -0.83), (-0.38, -0.7)]), 0.14, "zloto", 0.024), slab(poly([(0.085, -0.24), (0.075, -0.34), (-0.2, -0.36), (-0.14, -0.24)]), 0.13, "zloto", 0.022),
        slab(poly([(-0.16, 0.24), (0.09, 0.24), (0.09, 1.7), (-0.08, 1.7), (-0.16, 1.3), (-0.2, 0.5)]), 0.115, "biel", 0.03), slab(poly([(-0.18, 0.24), (0.11, 0.24), (0.11, 0.36), (-0.21, 0.38)]), 0.138, "zloto", 0.024),
        both_z(join(*[slab(arch(0.06, 0.0, 0.34), 0.012, "zloto", 0.012, back=False).move(-0.05, q, 0.112) for q in (0.8,)])),
        lay(slab(box(-0.08, 0.36, 0.08, 1.74).difference(box(-0.024, 0.7, 0.024, 1.9)), 0.045, "zloto", 0.014)).move(0.12, 0, 0),
        # windlass: a drum between two stepped wheels
        turned([(0.16, -0.2), (0.18, -0.19), (0.18, -0.15), (0.12, -0.13), (0.09, -0.11), (0.09, 0.11), (0.12, 0.13), (0.18, 0.15), (0.18, 0.19), (0.16, 0.2)], "zloto", axis=(0, 0, 1), at=(0.04, 0.6, 0), sides=10, smooth=False),
        turned([(0.105, -0.1), (0.12, 0), (0.105, 0.1)], "ciecwa", axis=(0, 0, 1), at=(0.04, 0.6, 0), sides=10), both_z(turned([(0.14, 0.195), (0.1, 0.23), (0, 0.24)], "biel", axis=(0, 0, 1), sides=8, smooth=False)).move(0.04, 0.6, 0),
        sweep(crank, 0.03, "zloto", sides=6), sweep(line(crank[3] - v3(0, 0, 0.14), crank[3] + v3(0, 0, 0.05), 2), 0.052, "ciemna", sides=7),
        slab(poly([(-0.18, 1.24), (0.1, 1.24), (0.17, 1.44), (0.12, 1.72), (-0.08, 1.8), (-0.21, 1.52)]), 0.155, "biel", 0.04), both_z(lozenge(0.15, 0.5).move(0, 0, 0.152)).move(-0.02, 1.5, 0),
        lay(mirror(join(plate(body.difference(unary_union(wins)), 0.055, "zloto", bevel=0.024, sharp=False, rim=0.035), *[plate(w.buffer(0.015), 0.034, "piorko", bevel=0, back=False) for w in wins], end))),
        strand([(0.06, 0.8, 1.12), (0.19, 0.72, 0.0), (0.06, 0.8, -1.12)], 0.018, "ciecwa"), bolt(0.72, 1.7, 0.19, 1.2), trigger(-0.17, 0.46, 1.1),
    )


# ------------------------------------------------------------------------------------------------ the other hand

SHIELD = [(0, 1.1), (0.12, 0.96), (0.34, 0.88), (0.6, 0.94), (0.64, 0.6), (0.62, 0.14), (0.52, -0.34), (0.32, -0.76), (0, -1.12)]


def halfring(R, r, a0, a1, n=12):
    """An arc of an aureole on the XY plane, degrees from +Y towards +X."""
    return sweep([v3(R * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1))), R * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))), 0) for i in range(n)], r, "zloto", sides=5, up=(0, 0, 1))


def shield():
    # a heater whose emblem is bigger than itself: the wings' tips step out past both its sides
    out = path([(0, 1.14), (0.12, 0.96), (0.32, 0.88), (0.56, 0.92)], [(0.56, 0.92), (0.61, 0.6), (0.6, 0.16), (0.5, -0.32), (0.31, -0.74), (0, -1.12)], [(0, -1.12), (-0.31, -0.74), (-0.5, -0.32), (-0.6, 0.16), (-0.61, 0.6), (-0.56, 0.92)],
               [(-0.56, 0.92), (-0.32, 0.88), (-0.12, 0.96), (0, 1.14)])
    b = lambda q: out.buffer(-q, join_style=2)
    P = curve([(0.1, -0.34, 0), (0.17, -0.1, 0), (0.3, 0.14, 0), (0.42, 0.42, 0), (0.6, 0.74, 0)], 12)
    wing_ = join(bone_(P, [0.05, 0.055, 0.05, 0.04, 0.0]).move(0, 0, 0.115), fan(P, 8, (0.04, 0.9), (0.3, 0.42, 0.5, 0.48, 0.42), (150, 62), 1.0, z=0.01).move(0, 0, 0.085),
                 fan(P, 6, (0.1, 0.78), (0.2, 0.26, 0.26), (142, 58), 1.0, z=0.008, edge="ostrzez").move(0, 0, 0.115))
    m = join(
        plate(b(0.012), 0.03, "czern", bevel=0), plate(b(0.05), 0.05, "biel", bevel=0, back=False, strips=6), slab(out.difference(b(0.09)), 0.085, "zloto", 0.024, back=False, strips=6),
        slab(b(0.13).difference(b(0.155)), 0.062, "zloto", 0.006, back=False, strips=6),
        mirror(wing_),
        halfring(0.3, 0.026, -118, 118, 15).move(0, 0.34, 0.075), rays(0.3, [(0, 0.22), *[(s * q, 0.13) for q in (28, 56, 84) for s in (1, -1)]], w=0.04, t=0.03).move(0, 0.34, 0.075),
        lozenge(0.42, 0.36, 1.22).move(0, 0.12, 0.13), sweep(line((0, -0.34, 0.09), (0, -0.98, 0.075), 3), [0.05, 0.04, 0.03], "zloto", sides=6), lozenge(0.09, 0.6).move(0, -0.52, 0.12), lozenge(0.06, 0.6).move(0, -0.74, 0.105),
    ).warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.where(V[:, 2] > 0.031, 0.1 * np.maximum(0, 1 - (np.abs(V[:, 0]) / 0.75) ** 1.8), 0)], 1))
    tops = join(ray(0.2, 0.06, 0.06).move(0, 1.08, 0.05), mirror(join(ray(0.2, 0.055, 0.055).turn(z=-30).move(0.56, 0.9, 0.04))), ray(0.18, 0.06, 0.06).turn(z=180).move(0, -1.06, 0.05))
    return join(m, tops).turn(y=90)


def quiver():
    # a column of the temple: fluted white, a stepped base, a capital for its mouth, and wings folded round it
    r = 0.27
    sec = flutes(12, 0.86)
    P = curve([(0.05, 0.3, 0), (0.24, 0.42, 0), (0.46, 0.5, 0), (0.72, 0.52, 0)], 9)
    # P is drawn unrolled: x = studs along the rim from the middle of the front (+X); every feather hangs flat on its own spot of the drum
    def hang(x, y, l, lean, fat, lift, **kw):
        return feather_(l, fat, **kw).turn(z=-lean).turn(x=3).move(0, y, r + lift).turn(y=90 + math.degrees(x / r))
    w = [sweep([v3((r + 0.05) * math.cos(p[0] / r), p[1], -(r + 0.05) * math.sin(p[0] / r)) for p in P], [0.05, 0.05, 0.042, 0.03], "zloto", sides=5, up=(0, 1, 0))]
    for n_, ls, a0, lift, fat, edge in ((6, (0.5, 0.66, 0.66, 0.5), 176, 0.018, 1.2, "zloto"), (5, (0.27, 0.32, 0.28), 174, 0.05, 1.45, "ostrzez")):
        for i in range(n_):
            q = along(P, 0.03 + 0.94 * i / (n_ - 1))[0]
            w.append(hang(q[0], q[1], float(np.interp(i / (n_ - 1), np.linspace(0, 1, len(ls)), ls)), a0 - 1.5 * i, fat, lift + 0.012 * (i % 2), edge=edge))
    w = join(*w)
    arrow = join(sweep(line((0, 0.3, 0), (0, 1.04, 0), 2), 0.018, "drzewce", sides=4), ring(plate(poly([(0.0, 0.7), (0.075, 0.76), (0.085, 1.0), (0.0, 1.06)]), 0.01, "biel", bevel=0), 3),
                 turned([(0.02, 1.0), (0.045, 1.08), (0, 1.26)], "krysztal", sides=4, smooth=False, e=0.5))
    spots = ((0.02, 0.0, 0.08), (0.09, 0.12, 0.0), (-0.09, 0.13, 0.05), (0.1, -0.12, 0.04), (-0.09, -0.12, 0.0), (0.0, 0.2, -0.05), (0.0, -0.21, -0.02))
    strap = curve([(0, 0.44, -0.28), (0, 0.34, -0.45), (0, -0.1, -0.52), (0, -0.62, -0.45), (0, -0.84, -0.27)], 11)
    return join(
        sweep(line((0, -0.98, 0), (0, 0.5, 0), 2), lambda t: r * (0.88 + 0.12 * t), "biel", section=sec, caps=(False, False), smooth=False),
        turned([(0, -1.24), (0.33, -1.24), (0.34, -1.22), (0.34, -1.14), (0.3, -1.12), (0.3, -1.06), (0.265, -1.03), (0.27, -0.99), (0.22, -0.97)], "zloto", sides=12, e=0.8, smooth=False),
        turned([(0.255, 0.44), (0.3, 0.47), (0.3, 0.52), (0.27, 0.54)], "zloto", sides=14, e=0.8), turned([(0.27, 0.53), (0.34, 0.7)], "biel", sides=14), turned([(0.33, 0.68), (0.365, 0.7), (0.365, 0.76), (0.3, 0.77), (0.28, 0.68), (0, 0.68)], "zloto", sides=14, e=0.8, smooth=False),
        mirror(w, "z"),
        lozenge(0.2, 0.4).turn(y=90).move(r + 0.05, 0.26, 0),
        # arches round the foot
        ring(slab(arch(0.06, -0.98, -0.58, 3), 0.016, "piorko", 0.016, back=False).move(0, 0, r * 0.88), 8, start=22.5),
        copies(arrow, [lambda c, p=p: c.turn(y=40 * p[1] * 9).turn(x=p[1] * 20, z=-p[0] * 40).move(p[0], p[2] - 0.02, p[1]) for p in spots]),
        sweep(strap, 0.07, "luska", sides=6, flat=0.4, up=(0, 0.3, -1)), *[slab(box(-0.095, -0.05, 0.095, 0.05), 0.05, "zloto", 0.02).move(0, y, z) for y, z in ((0.46, -0.31), (-0.82, -0.26))],
    )


def tome():
    W, H, D = 0.41, 0.53, 0.14
    board_ = slab(box(-W, -H, W, H), 0.034, "biel", 0.018)
    # corners: quarter arcs with a step
    corner = slab(path([(W + 0.014, H + 0.014), (W - 0.27, H + 0.014)], [(W - 0.27, H + 0.014), (W - 0.24, H - 0.05)], [(W - 0.24, H - 0.05), (W - 0.13, H - 0.07), (W - 0.07, H - 0.13), (W - 0.05, H - 0.24)], [(W - 0.05, H - 0.24), (W + 0.014, H - 0.27)]), 0.026, "zloto", 0.014)
    P = curve([(0.04, -0.22, 0), (0.1, -0.1, 0), (0.155, 0.04, 0), (0.2, 0.24, 0)], 8)
    wing_ = join(bone_(P, [0.026, 0.028, 0.022, 0.0]).move(0, 0, 0.034), fan(P, 8, (0.02, 0.92), (0.13, 0.2, 0.25, 0.26, 0.22), (112, 34), 1.0, z=0.005).move(0, 0, 0.022))
    face = join(
        mirror(mirror(corner, "x"), "y"), *[stud(x * (W - 0.09), y * (H - 0.09), 0.024, 0.03, "krysztal") for x in (1, -1) for y in (1, -1)],
        mirror(wing_), halfring(0.2, 0.013, -150, 150, 17).move(0, 0.06, 0.012), rays(0.2, [(0, 0.15), *[(s * q, 0.07) for q in (24, 48, 72) for s in (1, -1)]], w=0.022, t=0.02).move(0, 0.06, 0.012),
        lozenge(0.17, 0.4, 1.2).move(0, 0.02, 0.05), sweep(line((0, -0.2, 0.02), (0, -0.42, 0.012), 2), [0.024, 0.014], "zloto", sides=5), lozenge(0.04, 0.7).move(0, -0.32, 0.034),
    )
    line_ = slab(box(-W + 0.18, -H + 0.04, W - 0.04, H - 0.04).difference(box(-W + 0.195, -H + 0.055, W - 0.055, H - 0.055)), 0.012, "zloto", 0.004, back=False)
    face = join(face, line_)
    clasp = join(slab(box(W - 0.14, -0.075, W + 0.05, 0.075), 0.026, "zloto", 0.014), lozenge(0.075, 0.62).move(W - 0.06, 0, 0.03))
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]),
        plate(box(-W + 0.03, -H + 0.035, W - 0.045, H - 0.035), D - 0.03, "kartki", bevel=0),
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.028, "luska", sides=12),
        copies(turned([(D + 0.02, -0.05), (D + 0.052, -0.035), (D + 0.052, 0.035), (D + 0.02, 0.05)], "zloto", sides=12, e=0.8), [dict(move=(-W, y, 0)) for y in (-0.49, -0.17, 0.17, 0.49)]),
        *[slab(box(-W + 0.1, -H, -W + 0.14, H), 0.012, "zloto", 0.008).move(0, 0, s * (D + 0.034)) for s in (1, -1)],
        face.move(0, 0, D + 0.034), face.copy().turn(y=180),
        slab(box(W - 0.03, -0.06, W + 0.05, 0.06), D + 0.045, "zloto", 0.02), clasp.move(0, 0, D + 0.05), clasp.copy().scale(1, 1, -1),
    )


def orb():
    # a globe of light in the arms of two folded wings, on a little rotunda
    c, R = (0, 0.1, 0), 0.24
    P = curve([(0.04, -0.2, 0), (0.25, -0.12, 0), (0.33, 0.1, 0), (0.29, 0.32, 0), (0.17, 0.46, 0)], 11)
    w = join(bone_(P, [0.035, 0.045, 0.042, 0.034, 0.0]), fan(P, 6, (0.28, 0.9), (0.24, 0.3, 0.34, 0.3), (158, 138), 1.0, z=0.012), fan(P, 5, (0.36, 0.86), (0.17, 0.2, 0.18), (152, 128), 1.0, z=0.03, edge="ostrzez"))
    pillar = turned([(0.024, 0), (0.02, 0.02), (0.02, 0.13), (0.026, 0.15)], "biel", sides=6)
    return join(
        ball(R, "kula", at=c, sides=18, rings=12), mirror(w.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2]], 1))),
        # ribs that hold the globe before and behind, and the finial
        *[sweep(arc(c, R + 0.012, 200, 260, 6, "zy"), [0.02, 0.026, 0.03], "zloto", sides=5, up=(1, 0, 0)).scale(1, 1, s) for s in (1, -1)],
        turned([(0, 0.0), (0.05, 0.01), (0.03, 0.045), (0.05, 0.075), (0.02, 0.11), (0, 0.2)], "zloto", at=(0, 0.33, 0), sides=6, smooth=False),
        # the rotunda
        turned([(0, -0.42), (0.34, -0.42), (0.35, -0.41), (0.35, -0.38), (0.3, -0.37), (0.3, -0.34), (0.255, -0.33), (0, -0.33)], "zloto", sides=12, smooth=False, e=0.8),
        turned([(0.17, -0.34), (0.17, -0.17)], "luska", sides=12), ring(pillar.move(0.215, -0.335, 0), 8, start=22.5),
        turned([(0.15, -0.2), (0.25, -0.19), (0.27, -0.17), (0.27, -0.14), (0.2, -0.1), (0.14, -0.08)], "zloto", sides=12, smooth=False, e=0.8),
        both_z(lozenge(0.075, 0.5).turn(x=-20).move(0, -0.14, 0.25)),
    ).turn(y=90).scale(0.92)


def relic():
    # a crystal enshrined under a pointed arch, two wings rising from the plinth
    leg = sweep(curve([(0.17, -0.2, 0), (0.17, 0.1, 0), (0.13, 0.28, 0), (0.0, 0.42, 0)], 7), 0.026, "zloto", sides=5, caps=(True, False))
    step = lambda r0, r1, y0, y1, mat: turned([(0, y0), (r0, y0), (r1, y1), (0, y1)], mat, sides=8, phase=22.5, smooth=False, e=0.8)
    pin = turned([(0.03, 0), (0.022, 0.03), (0.022, 0.28), (0.034, 0.3), (0.02, 0.33), (0, 0.44)], "zloto", sides=6)
    return join(
        step(0.36, 0.34, -0.55, -0.48, "zloto"), step(0.3, 0.27, -0.48, -0.3, "luska"), step(0.33, 0.33, -0.32, -0.27, "zloto"), step(0.27, 0.2, -0.27, -0.2, "biel"),
        crystal(0.13, 0.58, "krysztal", sides=6, cut=0.36, at=(0, 0.06, 0), top=0.28, base=0.27),
        ring(leg, 4, start=45), turned([(0.03, 0), (0.055, 0.03), (0.02, 0.07), (0.045, 0.1), (0, 0.24)], "zloto", at=(0, 0.38, 0), sides=6, smooth=False),
        copies(pin, [dict(move=(x * 0.2, -0.22, z * 0.2)) for x in (1, -1) for z in (1, -1)]),
        # the four faces of the plinth: white shields
        ring(join(slab(sym([(0, 0.13), (0.075, 0.08), (0.1, 0.1), (0.085, -0.04), (0, -0.13)]), 0.022, "biel", 0.016), lozenge(0.045, 0.5).move(0, 0.0, 0.022)).turn(x=-8).move(0, -0.38, 0.3), 4),
        mirror(raised(0.86).turn(z=8).move(0.17, -0.26, 0)),
    ).turn(y=90)


# ------------------------------------------------------------------------------------------------ ornaments of rarity

def spur_():
    """One slim feather of white enamel in a golden frame, a stud long."""
    return plate(poly([(-0.07, 0.0), (0.07, 0.0), (0.115, 0.34), (0.17, 0.68), (0.24, 1.0), (0.02, 0.84), (-0.1, 0.56), (-0.13, 0.26)]), 0.05, "biel", bevel=0.042, edge="zloto")


def noble_():
    """The feather of the high temple: a full, smooth vane in bright gold, a golden shaft and a crystal set in its root."""
    p = [(-0.075, 0.0), (0.075, 0.0), (0.135, 0.3), (0.18, 0.64), (0.15, 1.0), (-0.03, 0.84), (-0.125, 0.55), (-0.14, 0.27)]
    shaft = turned([(0, 0.02), (0.068, 0.3), (0, 0.84)], "ostrzez", sides=4, smooth=False, e=0.8).turn(z=-4)
    return join(plate(poly(p), 0.05, "biel", bevel=0.05, edge="ostrzez"), shaft, turned([(0, -0.15), (0.085, 0.0), (0, 0.15)], "krysztal", sides=4, smooth=False, e=0.5).scale(0.8, 1, 1.1).move(0.0, 0.2, 0))


MOTIF = dict(spur=spur_, noble=noble_, trim="zloto", gem="krysztal", glow="blask", cloth="tkanina")
SPOTS = {
    "sword1h": dict(blade=SWORD, guard=0.5, r=0.09, neck=0.33, guard_t=0.12),
    "saber1h": dict(blade=saber_stations(), guard=0.49, r=0.095, neck=0.34, guard_t=0.12),
    "sword2h": dict(blade=SWORD2, guard=1.16, r=0.095, neck=0.95, guard_t=0.15),
    "axe1h": dict(socket=1.12, r=0.098, cheek=0.2, centre=(0.02, 1.6, 0)), "mace1h": dict(socket=1.0, r=0.1), "flail1h": dict(socket=0.68, r=0.1, centre=FLAIL, R=0.42),
    "scepter": dict(socket=0.72, r=0.088), "wand": dict(socket=0.76, r=0.078, hands=0.42), "axe2h": dict(socket=2.2, r=0.1, hands=1.12, cheek=0.2),
    "hammer2h": dict(socket=2.56, r=0.098, hands=1.12, cheek=0.32, centre=(0.06, 3.1, 0)), "spear2h": dict(socket=2.42, r=0.092, hands=1.12), "staff": dict(socket=2.22, r=0.092, hands=0.74),
    "runestaff": dict(socket=2.28, r=0.092, hands=0.74), "holystaff": dict(socket=2.18, r=0.092, hands=0.74, wings=90),
    "shortbow": dict(limb=curve(SHORT, 17), r=0.075, string=(-0.27, 1.5)), "bow": dict(limb=curve(BOW, 21), r=0.09, string=(-0.3, 1.8)), "longbow": dict(limb=curve(LONG, 21), r=0.08, string=(-0.48, 2.4)),
    "crossbow": dict(front=1.48, tip=(0.02, 0.9, 0.92), top=0.15, butt=0.12), "heavycrossbow": dict(front=1.78, tip=(0.0, 1.05, 1.08), top=0.2, butt=0.14),
    "shield": dict(outline=[(-0.6, 0.94), (0, 1.12), (0.6, 0.94), (0.6, 0.1), (0.32, -0.74), (0, -1.12), (-0.32, -0.74), (-0.6, 0.1)], middle=(0.0, 0.1)),
    "quiver": dict(rim=0.58), "orb": dict(rim=-0.34, sink=0.9), "relic": dict(rim=-0.36, sink=0.9),
}
