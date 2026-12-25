"""Tier 85, the Ice Peaks: mammoth ivory and blue ice. Fat, bent tusks and swollen lengths of carved ivory held in dark iron, ice grown over the
iron in crusts, shards and icicles. Heavy and round where tier 95 is all crystal. Spur: a bent tusk; noble: the tusk in a silver socket, its point of ice."""
import math

import numpy as np
from shapely.geometry import LineString

from geo import *
from mats import *

TIER = 85
MATS = {
    "kosc": bone("#ead9b2", lo="#8a6238", wear="#fff6dc", cracks=0.5, rough=0.42, tip="#96714a"),
    "rzezba": metal("#e0ca9c", lo="#7c5429", wear="#fff2d2", edge="#fff2d2", engrave=0.7, hammer=0.1, rough=0.5, metallic=0.0, scale=0.9, pattern="feathers"),
    "relief": bone("#f0e1bb", lo="#a87f4c", wear="#fffaea", cracks=0.35, rough=0.45),
    "stal": metal("#5d6675", lo="#1a1e28", wear="#b9c8da", edge="#eaf6ff", hammer=0.6, rough=0.34, metallic=0.6, scale=0.8),
    "zelazo": metal("#4e4843", lo="#141212", wear="#ada296", hammer=0.8, rough=0.44, metallic=0.55),
    "kuta": metal("#43464f", lo="#101117", wear="#98a5b6", engrave=0.45, hammer=0.5, rough=0.42, metallic=0.5, scale=0.9, pattern="runes"),
    "lod": gem("#2f9cee", lo="#0d4a9c", core="#bdeeff", veins=0.55, scale=0.55, rough=0.18),
    "lodc": gem("#1766c4", lo="#08306e", core="#6cc6ff", veins=0.6, scale=0.55, rough=0.16),
    "lodj": gem("#79c9ff", lo="#2585dc", core="#e6f8ff", veins=0.6, scale=0.55, rough=0.16),
    "kula": gem("#1f86dc", lo="#083a80", core="#c8f4ff", veins=0.95, scale=0.8, rough=0.1),
    "srebro": metal("#c9d3e2", lo="#5a6880", wear="#ffffff", edge="#ffffff", hammer=0.3, rough=0.26, metallic=0.7),
    "skora": leather("#4a3024", lo="#150b07", wear="#93694c", wrap=0.115),
    "hebel": leather("#38251c", lo="#100805", wear="#80604a", grain=0.5),
    "kartki": paper("#cbbd98", lo="#77643f"),
    "lotka": feather("#5a6472", lo="#1c222c", tip="#a8dcff"),
    "ciecwa": leather("#a9b4bf", lo="#5a636e", grain=0.1),
}
for _k, _d in dict(skora=0.6, hebel=0.45, zelazo=0.8, kosc=0.75, rzezba=0.95, lod=0.85, lodj=0.85, lodc=0.85, kula=1.2, srebro=0.9).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ small parts

def fit(m, k):
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m


def facets(m, seed=0):
    """The faces of a crystal in three depths of ice, as if light fell through it."""
    for i in range(len(m.F)):
        k = (i * 5 + seed + i // 7) % 6
        if k in (0, 3):
            m.M[i] = "lodj"
        elif k in (1, 5):
            m.M[i] = "lodc"
    return m


@shared
def ice(r, h, seed=0, sides=5):
    """A shard of ice from the origin along +Y."""
    return facets(shard(r, h, "lod", seed, sides), seed)


@shared
def big_ice(r, h, seed=0, sides=6):
    """A tall crystal from the origin up, widest at two fifths."""
    m = turned([(r * 0.45, -0.04), (r * 0.8, h * 0.12), (r, h * 0.42), (r * 0.72, h * 0.68), (0, h)], "lod", sides=sides, smooth=False, e=0.5)
    k = m.V[:, 1:2] / h
    m.V = m.V + v3(0.22 * r, 0, -0.18 * r) * k ** 2
    return facets(m, seed)


def drips(places, r=0.045):
    """Icicles: places = ((x, y, z, length), ...), hanging down."""
    return join(*[ice(0.05, 0.3, i % 2, 4).scale(r / 0.05, l / 0.3, r / 0.05).turn(x=180, y=40 * i).move(x, y, z) for i, (x, y, z, l) in enumerate(places)])


@shared
def _ferrule(mat, sides):
    return fit(turned([(0.9, -0.5), (1.17, -0.44), (1.17, -0.22), (1.07, -0.16), (1.07, 0.16), (1.17, 0.22), (1.17, 0.44), (0.9, 0.5)], mat, sides=sides, e=0.7), 0.13)


def ferrule(r, h, at=(0, 0, 0), d=(0, 1, 0), mat="zelazo", sides=8):
    """An iron band with raised rims round something of radius r."""
    c = _ferrule(mat, sides).scale(r, h, r)
    return c.point(d, at) if tuple(d) != (0, 1, 0) else c.move(*at)


def collars(r, ys, h=0.09, mat="zelazo"):
    return join(*[ferrule(r, h, (0, y, 0), mat=mat) for y in ys])


def spot(P, t):
    """Point and direction at the share t of a path."""
    P = [np.asarray(p, float) for p in P]
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    f = lambda s: np.array([np.interp(s, al, [p[k] for p in P]) for k in range(3)])
    s = t * al[-1]
    return f(s), unit(f(min(al[-1], s + 0.03)) - f(max(0, s - 0.03)))


def tusk(pts, r, n=10, sides=8, power=0.5, root=0.92, bands=(), mat="kosc", tip=0, bh=0.09, up=(0, 0, 1), band="zelazo"):
    """A fat tusk along a curve; bands = shares where iron goes round it, tip = how many of its last points are of ice."""
    P = curve(pts, n)
    f = lambda t: r * (root + (1 - root) * min(1, t * 5)) * max(0.0, 1 - t) ** power
    R = [f(i / (n - 1)) for i in range(n)]
    out = [sweep(P, R, mat, sides=sides, up=up, e=lambda t: 0.62 + 0.38 * min(1, t * 2.4))]
    for t in bands:
        p, d = spot(P, t)
        out.append(ferrule(f(t) * 1.02, bh, p, d, band))
    if tip:
        k = n - 1 - tip
        out.append(facets(sweep(P[k:], [q * 1.22 + 0.004 for q in R[k:-1]] + [0], "lod", sides=6, up=up, smooth=False, e=0.5)))
    return join(*out)


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def _segment(l, r, b, mat, sides):
    return turned([(r * 0.94, 0), (r * (1 + b), l * 0.2), (r * (1 + b), l * 0.76), (r * 0.94, l)], mat, sides=sides, e=0.9)


def segment(y0, y1, r=0.1, b=0.16, mat="kosc", sides=9):
    """A swollen length of ivory on a haft."""
    return _segment(round(y1 - y0, 3), r, b, mat, sides).move(0, y0, 0)


@shared
def hook(l, r, bend=0.6, mat="zelazo", sides=4):
    """An iron thorn from the origin along +Y, thrown to +X."""
    return sweep([v3(0, 0, 0), v3(-0.14 * bend * l, 0.38 * l, 0), v3(0.02 * l, 0.74 * l, 0), v3(bend * l * 0.62, l, 0)], [r, r * 0.95, r * 0.6, 0], mat, sides=sides, phase=45, smooth=False,
                 e=lambda t: 0.8 - 0.3 * t, up=(0, 0, 1), caps=(False, False))


def prong(pts, r, n=7, mat="zelazo", sides=5):
    return sweep(curve(pts, n), lambda t: 0 if t > 0.999 else r * (1.0 + 0.25 * math.sin(math.pi * min(1, t * 2))) * (1 - t) ** 0.6, mat, sides=sides, smooth=False, up=(0, 0, 1), e=lambda t: 0.8 - 0.3 * t)


@shared
def vine(y0, y1, r, turns, w=0.03, start=0.0):
    """An iron root wound round a haft."""
    return sweep(spiral(y0, y1, r, turns, max(6, int(abs(turns) * 8)), start), lambda t: w * (0.45 + 0.55 * math.sin(math.pi * min(1, max(0, t)))), "zelazo", sides=4, caps=(True, True), e=0.6)


@shared
def pommel(r, l, n=4):
    """Ice held in an iron cup, from the origin down."""
    return join(facets(crystal(r * 0.95, l * 0.8, "lod", at=(0, -l * 0.55, 0), sides=6, cut=0.6)), turned([(r * 0.7, 0.05), (r * 1.15, 0.02), (r * 1.2, -l * 0.2), (r * 0.7, -l * 0.3)], "zelazo", sides=8, e=0.7),
                ring(sweep([v3(r * 0.95, -l * 0.1, 0), v3(r * 1.32, -l * 0.42, 0), v3(r * 1.0, -l * 0.8, 0), v3(r * 0.45, -l, 0)], [r * 0.3, r * 0.32, r * 0.22, 0], "zelazo", sides=4, phase=45, smooth=False,
                           up=(0, 0, 1), e=0.6), n, start=45))


@shared
def dart(r, l):
    """The foot of a long haft: an iron cup, hooks and a point of ice, from the origin down."""
    return join(turned([(r * 0.9, 0.08), (r * 1.4, 0.03), (r * 1.4, -0.04), (r * 0.9, -0.1)], "zelazo", sides=8, e=0.7), facets(turned([(r * 0.8, -0.04), (r * 1.15, -l * 0.35), (0, -l)], "lod", sides=5, smooth=False, e=0.5)),
                ring(hook(0.2, 0.035, 0.4).turn(z=-155).move(r * 1.05, 0, 0), 3))


def both(m):
    return join(m, m.copy().turn(y=180))


def lozenge(w, h, t, z, stone="lod"):
    """An iron lozenge with ice in it on both faces."""
    o = plate(poly([(0, -h), (w, 0), (0, h), (-w, 0)]), t, "zelazo", bevel=w * 0.35, sharp=False, rim=t * 0.3, back=False)
    s = plate(poly([(0, -h * 0.66), (w * 0.6, 0), (0, h * 0.66), (-w * 0.6, 0)]), t * 0.8, stone, bevel=w * 0.28, sharp=False, rim=t * 0.1, back=False, facet=True).move(0, 0, t * 0.75)
    return both(join(o, s).move(0, 0, z))


def slab(shape, t, mat, bevel=0.03, rim=None, **kw):
    return plate(shape, t, mat, bevel=bevel, sharp=False, rim=t * 0.6 if rim is None else rim, **kw)


def stations(left, right, t0, t1):
    """Stations of a blade from two outlines [(y, x), ...]."""
    ys = sorted({q[0] for q in left} | {q[0] for q in right})
    f = lambda o, y: float(np.interp(y, [q[0] for q in o], [q[1] for q in o]))
    return [(y, f(left, y), f(right, y), t0 + (t1 - t0) * (y - ys[0]) / (ys[-1] - ys[0])) for y in ys]


def rimmed(outer, inner, w, jag=0.035, t=0.06):
    """A blade of steel whose cutting edge is a crust of ice: outer = points of the edge, inner = the rest of the outline, w = width of the crust."""
    P = [np.array(p[:2], float) for p in outer]
    c = np.array(poly(outer + inner).centroid.coords[0])
    n = len(P)
    o, z, q = [], [], []
    for i, p in enumerate(P):
        d = unit(P[min(n - 1, i + 1)] - P[max(0, i - 1)])
        m = np.array([-d[1], d[0]])
        m = m if m @ (c - p) > 0 else -m
        s = 0.3 + 0.7 * math.sin(math.pi * i / (n - 1))
        o.append(tuple(p + m * (jag if i % 2 else 0)))
        z.append(tuple(p + m * w * s * (1.25 if i % 2 else 0.7)))
        q.append(tuple(p + m * (w * s * (1.25 if i % 2 else 0.7) + 0.05)))
    return join(plate(poly(z + inner), t, "kuta", bevel=0.03, edge="stal", sharp=False, rim=t * 0.5), plate(poly(o + q[::-1]), t * 0.72, "lodj", bevel=min(0.07, w * 0.42), edge="lod", facet=True))


# ------------------------------------------------------------------------------------------------ one hand

S1 = stations([(0.52, -0.14), (0.78, -0.215), (1.0, -0.21), (1.05, -0.155), (1.36, -0.205), (1.56, -0.2), (1.61, -0.15), (1.92, -0.19), (2.12, -0.185), (2.17, -0.135), (2.5, -0.155), (3.0, 0)],
              [(0.52, 0.14), (0.78, 0.215), (1.6, 0.21), (2.3, 0.18), (2.62, 0.13), (3.0, 0)], 0.07, 0.03)


def sword1h():
    crust = poly([(0.13, 0.7), (0.255, 0.8), (0.24, 1.0), (0.29, 1.12), (0.235, 1.28), (0.275, 1.45), (0.225, 1.62), (0.255, 1.78), (0.205, 1.95), (0.225, 2.1), (0.17, 2.3), (0.15, 2.05), (0.17, 1.7), (0.13, 1.4), (0.165, 1.1)])
    arm = poly([(0, 0.35), (0.3, 0.37), (0.46, 0.33), (0.55, 0.23), (0.68, 0.18), (0.7, 0.3), (0.76, 0.44), (0.74, 0.62), (0.6, 0.64), (0.48, 0.56), (0.3, 0.53), (0, 0.56)])
    return join(
        grip(-0.33, 0.32), collars(0.1, (0.29, -0.3)), blade(S1, "stal", bevel=0.4, fuller=0.45), plate(crust, 0.05, "lodj", bevel=0.05, edge="lod", facet=True),
        mirror(join(slab(arm, 0.11, "rzezba", 0.04), slab(box(0.3, 0.33, 0.4, 0.57), 0.125, "zelazo", 0.02))),
        slab(poly([(-0.18, 0.34), (0, 0.24), (0.18, 0.34), (0.18, 0.54), (0.1, 0.62), (-0.1, 0.62), (-0.18, 0.54)]), 0.14, "zelazo", 0.045),
        # ice grows out of the guard up the blade
        both(join(ice(0.085, 0.62, 1).scale(1, 1, 0.55).move(0, 0.42, 0.085), ice(0.055, 0.36, 2).scale(1, 1, 0.6).turn(z=-13).move(0.06, 0.46, 0.08), ice(0.055, 0.32, 2).scale(1, 1, 0.6).turn(z=14).move(-0.06, 0.46, 0.08))),
        turned([(0.09, 0), (0.17, -0.05), (0.19, -0.13), (0.14, -0.21), (0.05, -0.23)], "rzezba", at=(0, -0.33, 0), sides=10), turned([(0.07, 0), (0.09, -0.03), (0, -0.12)], "zelazo", at=(0, -0.53, 0), sides=6, smooth=False),
    )


def saber_mid(s):
    return 0.02 + 0.32 * math.sin(2.0 * s) - 0.66 * s ** 2.3, 0.42 + 2.62 * s


def saber_stations():
    st = []
    for i in range(15):
        s = i / 14
        c, y = saber_mid(s)
        w = 0.1 + 0.1 * math.sin(min(1, s / 0.55) * math.pi / 2) if s < 0.55 else 0.2 * (1 - ((s - 0.55) / 0.45) ** 1.7)
        a = c - w + (0.06 if i in (5, 10) else -0.1 if i in (4, 9) else -0.03 if i in (3, 8) else 0)
        st.append((y, a, c + w, 0.062 * (1 - 0.5 * s)))
    return st


def saber1h():
    st = saber_stations()
    inlay = poly([(q[1] + (q[2] - q[1]) * 0.42, q[0]) for q in st[1:10]] + [(q[1] + (q[2] - q[1]) * (0.62 if i % 2 else 0.72), q[0]) for i, q in enumerate(st[1:10])][::-1])
    return join(
        grip(-0.34, 0.32), collars(0.1, (0.28, -0.3)), blade(st, "stal", bevel=0.55, single=False), plate(inlay, 0.07, "lod", bevel=0.03, edge="lodj"),
        slab(poly([(-0.36, 0.5), (-0.4, 0.38), (-0.26, 0.33), (0.0, 0.29), (0.24, 0.31), (0.3, 0.42), (0.16, 0.5), (0.0, 0.6), (-0.1, 0.48), (-0.24, 0.46)]), 0.12, "zelazo", 0.045),
        lozenge(0.075, 0.13, 0.03, 0.115).move(0, 0.42, 0),
        # the knuckle bow: one fat carved tusk
        tusk([(0.02, -0.41, 0), (0.24, -0.42, 0), (0.44, -0.26, 0), (0.5, 0.02, 0), (0.4, 0.26, 0), (0.2, 0.42, 0)], 0.115, n=12, power=0.33, root=0.7, mat="rzezba", bands=(0.24, 0.72), bh=0.07),
        pommel(0.12, 0.28, 4).move(0, -0.33, 0),
    )


def bent(y, k=0.16):
    """A haft that leans back above the hand and comes home under the head."""
    s = np.clip((y - 0.42) / 1.2, 0, 1)
    return -k * np.sin(np.pi * s) ** 1.2


def axe1h():
    # y of the head
    h = 1.72
    e = [p[:2] for p in curve([(0.34, 0.5), (0.68, 0.38), (0.88, 0.08), (0.88, -0.28), (0.7, -0.62), (0.44, -0.9)], 13)]
    inner = [(0.46, -0.62), (0.42, -0.38), (0.26, -0.2), (0.05, -0.17), (0.0, 0.17), (0.16, 0.2), (0.28, 0.3)]
    P = [v3(bent(y), y, 0) for y in np.linspace(0.42, 1.62, 9)]
    return join(
        grip(-0.32, 0.42), sweep(P, [0.105, 0.118, 0.128, 0.13, 0.13, 0.128, 0.122, 0.115, 0.11], "rzezba", sides=9), collars(0.106, (-0.29, 0.42), 0.11), *[ferrule(0.128, 0.16, *spot(P, t)) for t in (0.28,)],
        turned([(0.1, 0.02), (0.17, -0.04), (0.17, -0.11), (0.1, -0.15), (0, -0.16)], "rzezba", at=(0, -0.3, 0), sides=10),
        # the socket, a beak behind it
        slab(poly([(-0.16, 1.44), (0.14, 1.44), (0.2, 1.6), (0.2, 1.86), (0.12, 2.0), (-0.12, 2.02), (-0.2, 1.86), (-0.2, 1.6)]), 0.17, "zelazo", 0.05),
        prong([(-0.1, 1.86, 0), (-0.3, 2.0, 0), (-0.48, 1.92, 0), (-0.58, 1.7, 0)], 0.115, 8, "kuta"), hook(0.24, 0.06, -0.5).turn(z=16).move(-0.02, 1.96, 0),
        rimmed(e, inner, 0.17).move(0.1, h, 0), lozenge(0.12, 0.2, 0.05, 0.16).move(0, h + 0.02, 0),
        tusk([(0.12, 1.52, 0), (0.24, 1.36, 0), (0.24, 1.18, 0), (0.16, 1.06, 0)], 0.06, n=7, sides=6),
    )


def mace1h():
    y = 1.76
    wing = poly([(0.06, 1.14), (0.2, 1.16), (0.32, 1.3), (0.5, 1.26), (0.46, 1.42), (0.62, 1.66), (0.5, 1.76), (0.56, 2.0), (0.43, 2.0), (0.36, 2.22), (0.29, 2.0), (0.31, 1.78), (0.26, 1.54), (0.06, 1.4)])
    return join(
        grip(-0.32, 0.4), segment(0.4, 1.12, 0.108, 0.24), vine(0.46, 1.08, 0.132, 1.3, 0.042), collars(0.108, (-0.29, 0.4)), ferrule(0.125, 0.16, (0, 1.16, 0)),
        pommel(0.16, 0.36, 5).move(0, -0.28, 0),
        facets(ball(0.33, "lod", at=(0, y, 0), sides=7, rings=5, squash=1.15, smooth=False)).rough(0.05, 0.3, 4), ice(0.17, 0.52, 3).move(0, y, 0), *[ice(0.11, 0.42, 4).turn(z=-24).move(0.06, y + 0.06, 0).turn(y=a) for a in (30, 150, 270)],
        ring(slab(wing, 0.045, "kuta", 0.035, edge="stal"), 5, start=20),
    )


FLAIL = (0.58, 1.3, 0)


def flail1h():
    c, R = FLAIL, 0.3
    sp = join(turned([(0.075, -0.02), (0.07, 0.04), (0.04, 0.06)], "zelazo", sides=6), turned([(0.052, 0), (0.05, 0.05), (0, 0.26)], "zelazo", sides=4, smooth=False, e=0.5))
    dirs = [(1, 0.1, 0.0), (-1, 0.1, 0.0), (0, 0.1, 1), (0, 0.1, -1), (0.75, 0.75, 0.0), (-0.75, 0.75, 0.0), (0.0, -1, 0.0), (0.75, -0.65, 0.0), (-0.75, -0.65, 0.0)]
    return join(
        grip(-0.22, 0.36), segment(0.36, 0.86, 0.112, 0.2, "rzezba"), collars(0.108, (-0.2, 0.36), 0.11), ferrule(0.12, 0.16, (0, 0.88, 0)), pommel(0.135, 0.28, 4).move(0, -0.19, 0),
        turned([(0.13, 0), (0.11, 0.08), (0.05, 0.14)], "zelazo", at=(0, 0.94, 0), sides=8), ring(hook(0.2, 0.04, 0.5).turn(z=-28).move(0.12, 0.92, 0), 4, start=45), torus(0.075, 0.03, "zelazo", at=(0, 1.13, 0), axis="z", n=8, sides=5),
        chain(curve([(0, 1.14, 0), (0.0, 1.5, 0), (0.12, 1.86, 0), (0.36, 2.02, 0), (0.56, 1.92, 0), (c[0], c[1] + 0.36, 0)], 20), "zelazo", link=0.17, r=0.04, width=0.52),
        facets(ball(R, "lod", at=c, sides=8, rings=6, smooth=False), 1),
        *[turned([(R * 0.96, -0.05), (R + 0.045, -0.045), (R + 0.05, 0.045), (R * 0.96, 0.05)], "kuta", sides=12, e=0.6).turn(x=a, z=b).move(*c) for a, b in ((0, 8), (90, 45), (90, -45))],
        copies(sp, [lambda m, d=unit(d): m.point(d, v3(*c) + d * (R + 0.02)) for d in dirs]),
        drips([(c[0] + x, c[1] - 0.24, z, l) for x, z, l in ((0.14, 0.1, 0.3), (-0.12, 0.12, 0.36), (0.02, -0.16, 0.28), (-0.2, -0.05, 0.22), (0.24, -0.04, 0.24))]),
    )


def scepter():
    side_ = join(prong([(0.08, 1.14, 0), (0.3, 1.2, 0), (0.36, 1.4, 0), (0.28, 1.58, 0), (0.34, 1.76, 0)], 0.062, 9), prong([(0.28, 1.2, 0), (0.44, 1.2, 0), (0.5, 1.32, 0)], 0.045, 5))
    return join(
        grip(-0.3, 0.32, 0.09), segment(0.32, 0.66, 0.092, 0.2, "rzezba"), segment(0.7, 1.02, 0.09, 0.2, "rzezba"), collars(0.094, (-0.27, 0.32, 0.68)), ferrule(0.1, 0.14, (0, 1.03, 0)), dart(0.092, 0.26).move(0, -0.24, 0),
        *[hook(0.18, 0.035, 0.5).turn(z=-40).move(0.09, y, 0).turn(y=a) for y, a in ((0.68, 0), (0.68, 180))],
        turned([(0.09, 0), (0.17, 0.08), (0.15, 0.16), (0.08, 0.2)], "zelazo", at=(0, 1.06, 0), sides=8, e=0.7),
        big_ice(0.19, 0.82).move(0, 1.16, 0), *[ice(0.09, 0.42, 5).turn(z=-22).move(0.08, 1.16, 0).turn(y=a) for a in (45, 165, 285)],
        mirror(side_), join(prong([(0.08, 1.14, 0), (0.24, 1.2, 0), (0.27, 1.36, 0), (0.18, 1.5, 0)], 0.05, 6)).turn(y=90), join(prong([(0.08, 1.14, 0), (0.24, 1.2, 0), (0.27, 1.36, 0), (0.18, 1.5, 0)], 0.05, 6)).turn(y=-90),
    )


def wand():
    P = curve([(0, 0.24, 0), (0.035, 0.45, 0), (0.03, 0.66, 0), (-0.02, 0.86, 0)], 7)
    b = lambda pts: prong(pts, 0.042, 8)
    return join(
        grip(-0.26, 0.24, 0.096), sweep(P, [0.105, 0.145, 0.155, 0.145, 0.125, 0.105, 0.09], "kosc", sides=9), vine(0.27, 0.86, 0.15, 1.6, 0.045, 40), collars(0.098, (-0.23, 0.24), 0.08),
        # an iron fork under the hand
        turned([(0.1, 0.02), (0.13, -0.04), (0.08, -0.1)], "zelazo", at=(0, -0.24, 0), sides=8), hook(0.2, 0.045, 0.9).turn(z=-150).move(0.05, -0.27, 0), hook(0.2, 0.045, 0.9).turn(z=-150).move(0.05, -0.27, 0).turn(y=180), ice(0.055, 0.15, 6).turn(x=180).move(0, -0.28, 0),
        ferrule(0.1, 0.1, (-0.02, 0.87, 0)), big_ice(0.135, 0.56, 1).turn(z=-6).move(-0.02, 0.86, 0), ice(0.06, 0.3, 6).turn(z=-28).move(0.04, 0.88, 0),
        b([(-0.08, 0.84, 0), (-0.21, 0.94, 0), (-0.17, 1.12, 0), (-0.24, 1.3, 0)]), b([(0.04, 0.84, 0), (0.17, 0.92, 0.02), (0.16, 1.06, 0.03), (0.25, 1.18, 0.03)]), b([(0, 0.84, 0.05), (0.02, 0.94, 0.17), (-0.02, 1.1, 0.13), (0.04, 1.24, 0.12)]),
        b([(0, 0.84, -0.05), (-0.04, 0.94, -0.17), (0.02, 1.1, -0.14), (-0.02, 1.22, -0.14)]),
    )


# ------------------------------------------------------------------------------------------------ two hands

S2 = stations([(1.24, -0.12), (1.45, -0.25), (1.62, -0.24), (1.7, -0.17), (2.6, -0.185), (3.4, -0.18), (3.66, -0.2), (4.16, 0)], [(1.24, 0.12), (1.45, 0.25), (1.62, 0.24), (1.7, 0.17), (2.6, 0.185), (3.4, 0.18), (3.66, 0.2), (4.16, 0)], 0.085, 0.035)


def sword2h():
    vein = poly([(-0.05, 1.4), (0.05, 1.4), (0.075, 1.8), (0.045, 2.2), (0.065, 2.6), (0.035, 3.0), (0, 3.4), (-0.045, 2.9), (-0.055, 2.5), (-0.04, 2.1), (-0.07, 1.75)])
    return join(
        grip(-0.72, 0.94, 0.095), collars(0.097, (-0.68, 0.34, 0.92), 0.08), facets(ball(0.17, "lod", at=(0, -0.86, 0), sides=7, rings=5, smooth=False), 2), turned([(0.1, 0.06), (0.16, 0.0), (0.12, -0.05)], "zelazo", at=(0, -0.74, 0), sides=8),
        ring(ice(0.05, 0.17, 7, 4).turn(z=-125).move(0.1, -0.9, 0), 5),
        blade(S2, "stal", bevel=0.4, fuller=0.5), plate(vein, 0.075, "lodj", bevel=0.035, edge="lod", facet=True),
        # the guard: a mammoth's own tusks
        mirror(tusk([(0.05, 1.08, 0), (0.34, 1.0, 0), (0.64, 1.02, 0), (0.88, 1.2, 0), (0.94, 1.5, 0)], 0.135, n=11, sides=9, power=0.48, bands=(0.2,), bh=0.1)),
        slab(poly([(-0.2, 0.96), (0, 0.88), (0.2, 0.96), (0.22, 1.16), (0.14, 1.34), (0, 1.56), (-0.14, 1.34), (-0.22, 1.16)]), 0.16, "zelazo", 0.05), lozenge(0.1, 0.18, 0.04, 0.145).move(0, 1.14, 0),
    )


def axe2h():
    y = 2.84
    e = [p[:2] for p in curve([(0.42, 0.72), (0.72, 0.54), (0.92, 0.2), (0.94, -0.16), (0.8, -0.52), (0.54, -0.84), (0.3, -1.0)], 17)]
    big_ = rimmed(e, [(0.44, -0.72), (0.5, -0.46), (0.34, -0.2), (0.08, -0.17), (0.08, 0.17), (0.34, 0.2), (0.46, 0.42)], 0.18, 0.04, 0.07)
    e2 = [p[:2] for p in curve([(-0.34, 0.66), (-0.6, 0.48), (-0.72, 0.18), (-0.66, -0.14), (-0.46, -0.4)], 11)]
    small = rimmed(e2, [(-0.44, -0.14), (-0.36, -0.08), (-0.08, -0.15), (-0.08, 0.15), (-0.34, 0.16), (-0.42, 0.34)], 0.12, 0.03, 0.065)
    return join(
        grip(-0.56, 0.4), segment(0.44, 0.66, 0.1, 0.06, "rzezba"), grip(0.64, 1.2), segment(1.22, 1.72, 0.108, 0.2), segment(1.78, 2.3, 0.108, 0.2), collars(0.104, (-0.53, 0.42, 0.65, 1.2, 1.75)), ferrule(0.115, 0.16, (0, 2.32, 0)), vine(1.26, 1.7, 0.13, 1.0, 0.034),
        pommel(0.155, 0.34, 4).move(0, -0.52, 0), big_.move(0, y, 0), small.move(0, y, 0),
        slab(poly([(-0.13, 2.36), (0.13, 2.36), (0.2, 2.6), (0.2, 3.04), (0.1, 3.16), (-0.1, 3.16), (-0.2, 3.04), (-0.2, 2.6)]), 0.15, "zelazo", 0.05),
        # the ice stands up in the middle of the head
        both(join(ice(0.13, 0.92, 8).scale(1, 1, 0.7).move(0, 2.52, 0.12), ice(0.08, 0.5, 2).turn(z=-24).move(0.06, 2.66, 0.13), ice(0.08, 0.46, 2).turn(z=26).move(-0.06, 2.64, 0.13))),
        drips([(0.56, y - 0.72, 0, 0.34), (0.68, y - 0.58, 0.02, 0.26), (0.42, y - 0.86, 0, 0.26), (0.8, y - 0.38, -0.02, 0.24), (-0.56, y - 0.26, 0, 0.24), (-0.46, y - 0.34, 0, 0.18)], 0.05),
        *[ribbon(curve([(0.1, q, 0.02), (0.17, q - 0.2, 0.05), (0.13, q - l, 0.03)], 5), [0.045, 0.05, 0.012], "hebel", t=0.01).turn(y=a) for q, l, a in ((1.2, 0.42, 20), (1.18, 0.34, 70), (2.3, 0.42, 200))],
    )


SQ = [(1, 0.8), (0.86, 0.94), (-0.86, 0.94), (-1, 0.8), (-1, -0.8), (-0.86, -0.94), (0.86, -0.94), (1, -0.8)]


def hammer2h():
    y = 3.12
    block = lambda s: turned([(0, 0.18), (0.25, 0.18), (0.27, 0.27), (0.4, 0.33), (0.41, 0.66), (0.35, 0.74), (0, 0.74)], "kuta", axis=(s, 0, 0), section=SQ, smooth=False, e=0.65)
    band_ = lambda s: turned([(0.36, 0.42), (0.45, 0.43), (0.45, 0.57), (0.36, 0.58)], "stal", axis=(s, 0, 0), section=SQ, smooth=False, e=0.6)
    snow = lambda s: ice(0.12, 0.3, 9).scale(1.1, 0.8, 1.6).move(s * 0.5, 0.33, 0)
    head = join(
        block(1), block(-1), band_(1), band_(-1), facets(ball(0.3, "lod", sides=8, rings=6, smooth=False), 1), snow(1), snow(-1),
        both(join(ice(0.12, 0.36, 10).turn(x=78).move(0, 0.02, 0.12), ice(0.075, 0.42, 2).turn(x=70, z=32).move(0.06, 0.06, 0.1), ice(0.075, 0.42, 2).turn(x=70, z=-32).move(-0.06, 0.06, 0.1))),
        ice(0.13, 0.52, 11).move(0, 0.16, 0), ice(0.09, 0.36, 2).turn(z=-20).move(0.1, 0.18, 0), ice(0.09, 0.32, 2).turn(z=20).move(-0.1, 0.18, 0),
        # iron ribs from block to block
        *[sweep(curve([(-0.32, 0, 0.22), (0, 0.0, 0.36), (0.32, 0, 0.22)], 5), 0.05, "zelazo", sides=5, smooth=False).turn(x=a) for a in (45, 135, 225, 315)],
        drips([(s * x, -0.34, z, l) for s in (1, -1) for x, z, l in ((0.42, 0.26, 0.34), (0.56, 0.3, 0.24), (0.62, 0.06, 0.4), (0.46, -0.1, 0.28), (0.58, -0.28, 0.32))], 0.062),
    )
    return join(
        grip(-0.38, 0.4), segment(0.44, 0.66, 0.1, 0.06, "rzezba"), grip(0.64, 1.2), segment(1.22, 1.9, 0.112, 0.26, "rzezba"), segment(1.96, 2.62, 0.112, 0.26), vine(1.98, 2.58, 0.138, 1.2, 0.04), collars(0.106, (-0.35, 0.42, 0.65, 1.2)), ferrule(0.118, 0.12, (0, 1.93, 0)),
        ferrule(0.125, 0.18, (0, 2.68, 0)), ring(hook(0.26, 0.05, 0.4).turn(z=-34).move(0.11, 2.66, 0), 4, start=45), pommel(0.17, 0.38, 5).move(0, -0.33, 0), head.move(0, y, 0),
    )


def spear2h():
    st = stations([(2.96, -0.08), (3.18, -0.19), (3.36, -0.22), (3.44, -0.16), (3.72, -0.145), (4.14, 0)], [(2.96, 0.08), (3.18, 0.19), (3.36, 0.22), (3.44, 0.16), (3.72, 0.145), (4.14, 0)], 0.09, 0.03)
    return join(
        dart(0.12, 0.42).move(0, -1.32, 0), segment(-1.3, -0.86, 0.098, 0.28), segment(-0.82, -0.42, 0.092, 0.24, "rzezba"), grip(-0.4, 0.4, 0.09), segment(0.42, 0.64, 0.09, 0.05, "rzezba"), grip(0.62, 1.16, 0.09),
        segment(1.18, 1.72, 0.095, 0.28), segment(1.77, 2.28, 0.095, 0.28, "rzezba"), collars(0.095, (-0.84, -0.4, 0.4, 0.63, 1.17, 1.745)), ferrule(0.105, 0.16, (0, 2.32, 0)),
        # two tusks bow out under the blade, ice between them
        mirror(tusk([(0.05, 2.36, 0), (0.25, 2.44, 0), (0.34, 2.68, 0), (0.28, 2.98, 0)], 0.095, n=8, sides=7, power=0.55, bands=(0.2,), bh=0.07)),
        turned([(0.1, 0), (0.15, 0.08), (0.12, 0.2), (0.07, 0.26)], "zelazo", at=(0, 2.36, 0), sides=8), big_ice(0.13, 0.86, 2).move(0, 2.5, 0), *[ice(0.07, 0.42, 5).turn(z=-20).move(0.05, 2.54, 0).turn(y=a) for a in (90, 270)],
        blade(st, "stal", bevel=0.6), both(prong([(0.05, 2.56, 0.08), (0.12, 2.74, 0.12), (0.05, 2.95, 0.1), (0.0, 3.16, 0.07)], 0.036, 6)),
    )


def staff():
    # a crook made of one great tusk, the ice grows under its bow
    return join(
        dart(0.125, 0.42).move(0, -1.62, 0), segment(-1.6, -1.12, 0.1, 0.26), segment(-1.08, -0.6, 0.096, 0.22), grip(-0.58, 0.58, 0.096), segment(0.6, 1.2, 0.098, 0.2), segment(1.25, 1.85, 0.1, 0.22), vine(0.66, 1.8, 0.118, 2.2, 0.034), vine(-1.56, -1.12, 0.125, 1.0, 0.03),
        collars(0.1, (-1.1, -0.58, 0.58, 1.225)), ferrule(0.115, 0.14, (0, 1.88, 0)),
        tusk([(0, 1.9, 0), (-0.02, 2.2, 0), (-0.22, 2.56, 0), (-0.42, 2.94, 0), (-0.32, 3.36, 0), (0.02, 3.58, 0), (0.34, 3.42, 0), (0.44, 3.12, 0), (0.36, 2.9, 0)], 0.145, n=17, sides=9, power=0.42, root=0.8, bands=(0.2, 0.58), bh=0.12),
        big_ice(0.18, 0.98, 3).turn(z=-3).move(0.03, 2.38, 0), ice(0.1, 0.5, 5).turn(z=-34).move(0.08, 2.42, 0), ice(0.09, 0.42, 5).turn(x=30).move(0.02, 2.42, 0.06), ice(0.09, 0.42, 5).turn(x=-30).move(0.02, 2.42, -0.06),
        turned([(0.1, -0.1), (0.19, 0.0), (0.17, 0.1), (0.08, 0.14)], "zelazo", at=(0, 2.3, 0), sides=8), prong([(0.1, 2.3, 0), (0.28, 2.36, 0), (0.36, 2.52, 0), (0.3, 2.66, 0)], 0.055, 7),
        both(prong([(0.02, 2.3, 0.1), (0.05, 2.38, 0.22), (0.02, 2.56, 0.23), (0.06, 2.72, 0.17)], 0.045, 6)),
        drips([(-0.12, 3.44, 0, 0.26), (0.1, 3.46, 0.02, 0.2), (-0.26, 3.3, 0, 0.2)], 0.045),
    )


def runestaff():
    # two tusks stand up like a lyre round a tall crystal
    return join(
        dart(0.12, 0.46).move(0, -1.66, 0), segment(-1.62, -0.62, 0.092, 0.12, "rzezba"), grip(-0.6, 0.6, 0.094), segment(0.62, 1.16, 0.09, 0.16, "rzezba"), segment(1.24, 1.7, 0.086, 0.12, "zelazo"), segment(1.78, 2.34, 0.09, 0.22, "rzezba"),
        collars(0.098, (-0.6, 0.6, 1.2, 1.74), 0.11), ferrule(0.103, 0.11, (0, -1.2, 0)), ferrule(0.115, 0.16, (0, 2.36, 0)), *[hook(0.22, 0.04, 0.5).turn(z=-36).move(0.09, y, 0).turn(y=a) for y, a in ((1.2, 0), (1.74, 180), (-1.2, 90))],
        turned([(0.1, 0), (0.2, 0.1), (0.17, 0.2), (0.08, 0.26)], "zelazo", at=(0, 2.4, 0), sides=8),
        mirror(tusk([(0.06, 2.5, 0), (0.34, 2.5, 0), (0.52, 2.74, 0), (0.44, 3.04, 0), (0.36, 3.28, 0), (0.56, 3.58, 0)], 0.135, n=13, sides=9, power=0.5, bands=(0.22, 0.5), bh=0.1)),
        big_ice(0.19, 1.34, 4).move(0, 2.56, 0), *[ice(0.09, 0.56, 5).turn(z=-13).move(0.09, 2.56, 0).turn(y=a) for a in (90, 210, 330)],
        # splinters of ice bristle outside the tusks
        mirror(join(ice(0.075, 0.36, 7).turn(z=-86).move(0.5, 2.68, 0), ice(0.06, 0.26, 7).turn(z=-116).move(0.42, 2.54, 0), ice(0.055, 0.24, 7).turn(z=-58).move(0.52, 2.84, 0))),
    )


def holystaff():
    # an iron wheel looks forwards (+X): built facing +Z
    R, y = 0.4, 3.16
    ring_ = join(torus(R, 0.07, "zelazo", axis="z", n=18, sides=6, flat=0.85),
                 *[tusk([(0, R + 0.02, 0), (0.03, R + 0.13, 0), (0.0, R + 0.3, 0)], 0.06, n=5, sides=6).turn(z=a) for a in (0, 45, 90, 135, 225, 270, 315)],
                 *[ferrule(0.066, 0.1, (R * math.cos(math.radians(a)), R * math.sin(math.radians(a)), 0), (-math.sin(math.radians(a)), math.cos(math.radians(a)), 0), "kuta") for a in (0, 45, 90, 135, 180, 225, 270, 315)],
                 drips([(R * math.sin(math.radians(a)), -R * math.cos(math.radians(a)) - 0.03, 0.02, l) for a, l in ((24, 0.24), (62, 0.36), (78, 0.24), (-24, 0.2), (-66, 0.4), (-82, 0.22), (34, 0.3), (-36, 0.32))], 0.045),
                 big_ice(0.18, 0.96, 5).move(0, -0.36, 0), *[ice(0.1, 0.5, 5).turn(z=a).move(0, -0.32, 0.02) for a in (-34, 36)], *[ice(0.09, 0.34, 6).turn(x=a).move(0, -0.3, 0) for a in (32, -32)])
    return join(
        dart(0.13, 0.5).move(0, -1.56, 0), segment(-1.52, -0.62, 0.096, 0.18), grip(-0.6, 0.6, 0.094), segment(0.62, 1.5, 0.096, 0.18), segment(1.56, 2.34, 0.096, 0.2), collars(0.1, (-0.6, 0.6, 1.53)), collars(0.12, (-1.06,)), ferrule(0.115, 0.18, (0, 2.38, 0)),
        *[lozenge(0.06, 0.11, 0.03, 0.1).turn(y=90).move(0, q, 0) for q in (1.53, 2.38)],
        turned([(0.1, 0), (0.17, 0.08), (0.13, 0.2), (0.16, 0.28), (0.08, 0.36)], "zelazo", at=(0, 2.44, 0), sides=8), ring_.turn(y=90).move(0, y, 0),
        mirror(prong([(0, 2.5, 0.08), (0, 2.6, 0.26), (0, 2.78, 0.42), (0, 3.0, 0.56)], 0.06, 7), "z"),
    )


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    "shortbow": curve([(0, 0.26), (0.09, 0.5), (0.14, 0.8), (0.06, 1.1), (-0.14, 1.34), (-0.34, 1.48)], 13),
    "bow": curve([(0, 0.28), (0.18, 0.52), (0.3, 0.82), (0.26, 1.14), (0.06, 1.42), (-0.16, 1.62), (-0.26, 1.82)], 15),
    "longbow": curve([(0, 0.3), (0.12, 0.76), (0.14, 1.22), (0.05, 1.68), (-0.13, 2.08), (-0.32, 2.36)], 17),
}


def shortbow():
    P = LIMBS["shortbow"]
    # each limb is a whole tusk
    tip = P[-1]
    one = join(
        sweep(P, [0.105, 0.122, 0.138, 0.148, 0.152, 0.15, 0.145, 0.138, 0.128, 0.116, 0.102, 0.088, 0.075], "kosc", sides=9, up=(0, 0, 1), flat=0.92, e=lambda t: 0.6 + 0.4 * min(1, t * 3)),
        *[ferrule(r, h, *spot(P, t)) for t, r, h in ((0.12, 0.128, 0.12), (0.88, 0.094, 0.13))], vine(0.0, 0.34, 0.135, 0.8, 0.036).turn(z=-18).move(0.02, 0.36, 0),
        *[ice(r, l, 12 + i % 2).turn(z=a).move(*(tip + v3(x, y, 0))) for i, (a, l, r, x, y) in enumerate(((52, 0.24, 0.05, -0.02, -0.02), (16, 0.27, 0.07, -0.01, -0.03), (-24, 0.3, 0.07, 0.03, -0.03), (-62, 0.3, 0.06, 0.05, -0.05), (-100, 0.2, 0.05, 0.05, -0.08)))],
        ice(0.05, 0.22, 13).turn(z=-54).move(*(P[9] + v3(0.07, 0.03, 0))),
    )
    s = -0.36
    return join(grip(-0.3, 0.3, 0.104), mirror(one, "y"), collars(0.107, (0.28, -0.28), 0.1), strand([(s, -1.44, 0), (s, 1.44, 0)], 0.015, "ciecwa"))


def bow():
    P = LIMBS["bow"]
    mane = []
    for i, (t, l, lean) in enumerate(((0.2, 0.2, 58), (0.27, 0.3, 54), (0.34, 0.38, 50), (0.41, 0.36, 48), (0.48, 0.38, 46), (0.55, 0.32, 44), (0.62, 0.3, 42), (0.69, 0.24, 42), (0.76, 0.24, 42), (0.83, 0.18, 42))):
        p, d = spot(P, t)
        a = math.degrees(math.atan2(-d[0], d[1]))
        mane.append(ice(0.06, 0.3, 14 + i % 2, 4).scale(0.6 + l * 1.4, l / 0.3, 0.6 + l).turn(z=a - lean).move(*(p + v3(d[1], -d[0], 0) * 0.03)))
    one = join(
        sweep(P, lambda t: 0.104 - 0.045 * t, "kosc", sides=8, up=(0, 0, 1), e=lambda t: 0.62 + 0.38 * min(1, t * 3)), *mane, *[ferrule(r, 0.11, *spot(P, t)) for t, r in ((0.14, 0.1), (0.9, 0.066))],
        # iron hooks turned forwards
        prong([(-0.24, 1.76, 0), (-0.28, 1.92, 0), (-0.18, 2.06, 0), (0.0, 2.04, 0), (0.06, 1.92, 0)], 0.062, 9), hook(0.18, 0.035, 0.4).turn(z=48).move(-0.26, 1.88, 0),
    )
    s = -0.27
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), collars(0.104, (0.28, -0.28), 0.1), strand([(s, -1.84, 0), (s, 1.84, 0)], 0.013, "ciecwa"))


def longbow():
    P = LIMBS["longbow"]
    J = [spot(P, t)[0] for t in (0, 0.27, 0.54, 0.8, 1.0)]
    R = (0.1, 0.092, 0.082, 0.07, 0.056)
    parts = []
    for i, (a, b) in enumerate(zip(J, J[1:])):
        d = b - a
        l = np.linalg.norm(d)
        parts.append(turned([(R[i] * 0.72, 0), (R[i] * 1.16, l * 0.3), (R[i] * 1.12, l * 0.6), (R[i + 1] * 0.72, l)], "kosc" if i % 2 == 0 else "rzezba", sides=8, axis=d, at=a, e=0.95))
    joint = lambda i: join(ferrule(R[i], 0.15, J[i], J[i + 1] - J[i - 1]), hook(0.2, 0.042, 0.5).turn(z=-40).move(*(J[i] + v3(R[i] * 0.7, 0, 0))), hook(0.13, 0.034, 0.5).turn(z=-112).move(*(J[i] + v3(R[i] * 0.7, 0, 0))))
    t = J[-1]
    one = join(*parts, joint(1), joint(2), joint(3), ferrule(0.062, 0.12, t, J[-1] - J[-2]),
               *[ice(r, l, 16 + i % 2).turn(z=a).move(*(t + v3(0.0, 0.0, 0))) for i, (a, l, r) in enumerate(((58, 0.2, 0.045), (30, 0.27, 0.06), (0, 0.24, 0.06), (-34, 0.3, 0.055), (-66, 0.24, 0.045)))],
               ice(0.045, 0.2, 17).turn(z=-50).move(*(spot(P, 0.92)[0] + v3(0.03, 0, 0))))
    s = -0.35
    return join(grip(-0.31, 0.31, 0.1), mirror(one, "y"), collars(0.104, (0.3, -0.3), 0.1), strand([(s, -2.34, 0), (s, 2.34, 0)], 0.012, "ciecwa"))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

def across(m):
    """A piece drawn in XY as (across, forwards) laid flat, its face up (+X)."""
    return m.turn(y=90)


MAMMOTH = [(-0.17, -0.12), (-0.155, 0.0), (-0.13, 0.075), (-0.06, 0.1), (0.0, 0.075), (0.04, 0.13), (0.09, 0.14), (0.13, 0.09), (0.145, 0.0), (0.16, -0.08), (0.21, -0.1), (0.2, -0.125), (0.14, -0.115), (0.115, -0.03),
           (0.08, -0.03), (0.07, -0.13), (0.02, -0.13), (0.01, -0.05), (-0.06, -0.05), (-0.07, -0.13), (-0.115, -0.13), (-0.12, -0.05), (-0.145, -0.12)]


@shared
def mammoth(k=1.0, strips=0):
    """A mammoth in low relief on the XY plane, looking at +X."""
    return join(plate(poly([(x * k, y * k) for x, y in MAMMOTH]), 0.024, "relief", bevel=0.008, sharp=False, back=False, strips=strips),
                plate(tooth([(0.115 * k, -0.01 * k), (0.17 * k, -0.05 * k), (0.225 * k, -0.02 * k), (0.235 * k, 0.04 * k)], [0.03 * k, 0.03 * k, 0.02 * k, 0.004]), 0.034, "lodj", bevel=0.0, back=False, strips=strips // 3))


def trigger(y, x=-0.12, s=1.0):
    return join(sweep(curve([(x, y, 0), (x - 0.15 * s, y + 0.02, 0), (x - 0.16 * s, y + 0.2 * s, 0), (x, y + 0.26 * s, 0)], 7), 0.024, "zelazo", sides=4), hook(0.13, 0.024, 0.4).turn(z=80).move(x, y + 0.14 * s, 0))


def bolt(y, l, x, k=1.0):
    return join(sweep([v3(x, y, 0), v3(x, y + l, 0)], 0.024, "zelazo", sides=5), ice(0.085 * k, 0.4 * k, 18).scale(1.0, 1, 0.8).move(x, y + l - 0.03, 0))


def flare(m):
    """A butt widens to its end."""
    return m.warp(lambda V: V * np.stack([np.ones(len(V)), np.ones(len(V)), 1 + 0.75 * np.clip((-0.24 - V[:, 1]) / 0.5, 0, 1)], 1))


def crossbow():
    arm = [(0.0, 1.42), (0.3, 1.44), (0.6, 1.36), (0.84, 1.16), (0.96, 0.88), (0.9, 0.86), (0.76, 1.06), (0.54, 1.2), (0.3, 1.24), (0.0, 1.2)]
    crust = poly([(0.2, 1.4), (0.3, 1.5), (0.42, 1.44), (0.52, 1.47), (0.62, 1.38), (0.74, 1.35), (0.8, 1.22), (0.88, 1.14), (0.8, 1.14), (0.6, 1.3), (0.4, 1.38)])
    butt = [(0.07, -0.24), (0.08, -0.4), (0.04, -0.62), (-0.36, -0.68), (-0.36, -0.56), (-0.22, -0.36), (-0.14, -0.24)]
    return join(
        sweep(line((-0.03, -0.26, 0), (-0.03, 0.28, 0), 2), 0.104, "skora", sides=10), ferrule(0.107, 0.1, (-0.03, 0.27, 0)), ferrule(0.112, 0.12, (-0.03, -0.26, 0)),
        # a broad carved butt with a mammoth on either cheek, an iron shoe
        *[flare(m) for m in (slab(poly(butt), 0.13, "rzezba", 0.045, rim=0.085), slab(poly([(0.06, -0.58), (0.05, -0.7), (-0.4, -0.76), (-0.39, -0.63)]), 0.142, "zelazo", 0.03), mirror(mammoth(0.95).turn(z=80).move(-0.15, -0.46, 0.125), "z"))],
        slab(poly([(0.08, 0.24), (0.09, 1.3), (-0.08, 1.3), (-0.14, 0.9), (-0.15, 0.4), (-0.12, 0.24)]), 0.09, "zelazo", 0.03), slab(poly([(0.03, 0.42), (0.03, 0.82), (-0.09, 0.82), (-0.1, 0.42)]), 0.112, "relief", 0.03),
        copies(slab(box(-0.024, 0.32, 0.024, 1.44), 0.034, "kuta", 0.012), [dict(turn=(0, 90, 0), move=(0.1, 0, z)) for z in (0.06, -0.06)]),
        slab(poly([(0.13, 1.12), (0.14, 1.4), (0.05, 1.5), (-0.1, 1.46), (-0.14, 1.16)]), 0.13, "zelazo", 0.04),
        across(mirror(join(slab(poly(arm), 0.055, "kuta", 0.03), plate(crust, 0.035, "lodj", bevel=0.05, edge="lod", facet=True)))).move(0.02, 0, 0), mirror(join(ferrule(0.09, 0.12).scale(0.8, 1, 1).turn(x=72).move(0.02, 1.33, 0.36), tusk([(0.02, 1.06, 0.86), (0.02, 0.86, 0.95), (0.02, 0.74, 1.1), (0.02, 0.8, 1.26)], 0.082, n=8, sides=7, bands=(0.12,), bh=0.08, up=(1, 0, 0))), "z"),
        strand([(0.07, 0.88, 0.94), (0.14, 0.54, 0.0), (0.07, 0.88, -0.94)], 0.014, "ciecwa"), turned([(0.06, -0.08), (0.06, 0.08)], "zelazo", axis=(0, 0, 1), at=(0.11, 0.5, 0), sides=7), bolt(0.52, 0.86, 0.15), trigger(0.32),
        *[mirror(ice(0.05, 0.2, 7).turn(z=q).move(-0.12, y, 0.05), "z") for y, q in ((1.24, 160),)],
    )


def heavycrossbow():
    # the prod: two whole tusks in an iron block
    T = [(0.04, 1.42, 0.1), (0.05, 1.52, 0.42), (0.06, 1.42, 0.8), (0.06, 1.12, 1.08), (0.06, 0.8, 1.14)]
    crank = [v3(-0.02, 0.68, 0.16), v3(-0.02, 0.68, 0.36), v3(-0.02, 0.4, 0.4), v3(-0.02, 0.4, 0.44)]
    return join(
        sweep(line((-0.03, -0.27, 0), (-0.03, 0.3, 0), 2), 0.106, "skora", sides=10), ferrule(0.108, 0.1, (-0.03, 0.28, 0)), ferrule(0.112, 0.12, (-0.03, -0.27, 0)),
        # a long skeleton butt of ivory strapped with iron
        slab(poly([(0.07, -0.24), (0.05, -0.52), (0.05, -0.8), (-0.32, -0.88), (-0.28, -0.66), (-0.16, -0.42), (-0.14, -0.24)]), 0.115, "relief", 0.045, rim=0.07),
        slab(poly([(0.08, -0.74), (0.08, -0.86), (-0.38, -0.96), (-0.37, -0.82)]), 0.14, "zelazo", 0.03), *[slab(tooth([(0.08, q), (q * 0.55, q + e_)], 0.07), 0.128, "zelazo", 0.015) for q, e_ in ((-0.44, 0.03), (-0.66, 0.12))],
        slab(poly([(0.09, 0.26), (0.11, 0.42), (0.11, 1.6), (-0.1, 1.6), (-0.18, 1.2), (-0.18, 0.44), (-0.14, 0.26)]), 0.12, "zelazo", 0.035), mirror(slab(poly([(0.06, 0.96), (0.06, 1.24), (-0.12, 1.2), (-0.13, 0.96)]), 0.035, "rzezba", 0.02, back=False).move(0, 0, 0.115), "z"),
        copies(slab(box(-0.03, 0.4, 0.03, 1.72), 0.042, "kuta", 0.015), [dict(turn=(0, 90, 0), move=(0.14, 0, z)) for z in (0.075, -0.075)]),
        slab(poly([(0.14, 0.46), (0.16, 0.56), (0.16, 0.84), (0.12, 0.92), (-0.22, 0.92), (-0.24, 0.46)]), 0.155, "kuta", 0.04), slab(poly([(0.17, 1.26), (0.19, 1.58), (0.08, 1.76), (-0.14, 1.72), (-0.18, 1.3)]), 0.19, "zelazo", 0.05),
        mirror(join(tusk(T, 0.14, n=12, sides=9, power=0.42, bands=(0.3, 0.62), bh=0.11, up=(1, 0, 0)), ice(0.07, 0.3, 7).turn(x=52).move(0.06, 1.46, 0.62), ice(0.06, 0.24, 7).turn(x=74).move(0.06, 1.34, 0.86)), "z"),
        strand([(0.1, 0.96, 1.12), (0.2, 0.74, 0.0), (0.1, 0.96, -1.12)], 0.02, "ciecwa"),
        turned([(0.12, -0.19), (0.13, -0.15), (0.085, -0.12), (0.085, 0.12), (0.13, 0.15), (0.12, 0.19)], "kuta", axis=(0, 0, 1), at=(0.21, 0.52, 0), sides=9),
        # the windlass: a toothed wheel and an ivory handle
        plate(star(9, 0.19, 0.145), 0.03, "zelazo", bevel=0.012, sharp=False).move(-0.02, 0.68, 0.19), sweep(crank, 0.034, "zelazo", sides=5, smooth=False), segment(0, 0.24, 0.055, 0.25).turn(x=90).move(-0.02, 0.4, 0.42),
        plate(star(9, 0.19, 0.145), 0.03, "zelazo", bevel=0.012, sharp=False).move(-0.02, 0.68, -0.19),
        bolt(0.76, 0.9, 0.21, 1.25), trigger(0.34, -0.17, 1.15),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def shield():
    """A round field in a rim of five tusks, each running out over the root of the next: their points stand off like a wheel's."""
    R, n = 0.84, 5
    pol = lambda a, r, z=0.06: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)
    one = tusk([pol(0, R), pol(18, R + 0.02), pol(36, R + 0.03), pol(54, R + 0.05), pol(70, R + 0.12), pol(82, R + 0.27)], 0.135, n=11, sides=8, power=0.42, root=0.95, bands=(0.4,), bh=0.1)
    clamp = join(ferrule(0.15, 0.17, pol(6, R + 0.0), (-math.sin(0.1), math.cos(0.1), 0)), slab(poly([(0.0, -0.09), (0.2, 0), (0, 0.09), (-0.16, 0.05), (-0.16, -0.05)]), 0.05, "zelazo", 0.02, back=False).turn(z=186).move(*pol(6, R - 0.2, 0.08)))

    def lie(V):
        V[:, 2] = np.maximum(V[:, 2], -0.03)
        return V
    field_ = turned([(0, -0.03), (R + 0.02, -0.03), (R + 0.02, 0.04), (0.56, 0.1), (0.3, 0.13), (0, 0.14)], "kuta", axis=(0, 0, 1), sides=22, e=0.9)
    rays = []
    for i in range(16):
        a, l = i * 22.5, (0.4, 0.2, 0.3, 0.22)[i % 4]
        rays.append(ice(0.09, 0.4, 2, 5).scale(1.0 if i % 2 == 0 else 0.75, l / 0.4, 0.8).turn(x=6).move(0, 0.2, 0.12).turn(z=a))
    boss = join(turned([(0.27, 0.0), (0.26, 0.07), (0.2, 0.12), (0.15, 0.13), (0.13, 0.19), (0.07, 0.24), (0, 0.25)], "zelazo", at=(0, 0, 0.1), axis=(0, 0, 1), sides=14, e=0.7), facets(turned([(0.075, 0), (0.05, 0.06), (0, 0.08)], "lod", at=(0, 0, 0.32), axis=(0, 0, 1), sides=6, smooth=False)),
                *[prong([(0.2, 0, 0.18), (0.32, 0, 0.23), (0.44, 0.03, 0.17)], 0.04, 5).turn(z=a + 11) for a in (45, 135, 225, 315)])
    return join(field_, ring(one.warp(lie), n, axis="z", start=60), ring(clamp.warp(lie), n, axis="z", start=60), *rays, boss).turn(y=90)


def quiver():
    # a length of a giant tusk, bent, shod and lipped with iron
    fl = 0.8
    mid = lambda y: 0.1 * ((0.3 - y) / 1.5) ** 2 if y < 0.3 else 0.0
    rad = lambda y: 0.17 + 0.19 * ((max(-1.2, min(0.7, y)) + 1.2) / 1.9) ** 0.75
    lean = lambda m: m.warp(lambda V: np.stack([V[:, 0] * fl, V[:, 1], V[:, 2] - np.array([mid(y) for y in V[:, 1]])], 1))
    tube = lambda a, b, mat, k=5, o=0.0: turned([(rad(a + (b - a) * i / k) + o, a + (b - a) * i / k) for i in range(k + 1)], mat, sides=14, e=0.95)

    def hoop(y, h, o=0.035):
        a, b = rad(y - h / 2), rad(y + h / 2)
        return turned([(a - 0.02, y - h / 2), (a + o, y - h * 0.45), (a + o, y - h * 0.25), (a + o * 0.6, y - h * 0.2), (b + o * 0.6, y + h * 0.2), (b + o, y + h * 0.25), (b + o, y + h * 0.45), (b - 0.02, y + h / 2)], "zelazo", sides=14, e=0.7)

    def lay(m, y, o):
        """A plate drawn on XY laid on the +Z side at the height y."""
        def f(V):
            r = np.array([rad(q + y) for q in V[:, 1]]) + o + V[:, 2]
            a = V[:, 0] / rad(y)
            return np.stack([np.sin(a) * r, V[:, 1] + y, np.cos(a) * r], 1)
        return m.warp(f)
    tongue = lambda s: slab(poly([(-0.13, 0), (0.13, 0), (0.07, -0.1 * s), (0, -0.26 * s), (-0.07, -0.1 * s)] if s > 0 else [(0.13, 0), (-0.13, 0), (-0.07, 0.1), (0, 0.26), (0.07, 0.1)]), 0.03, "zelazo", 0.018, back=False, strips=4)
    arrow = join(sweep(line((0, 0.35, 0), (0, 1.02, 0), 2), 0.022, "hebel", sides=5), ice(0.062, 0.26, 19, 4).move(0, 1.0, 0), ring(plate(poly([(0.0, 0.7), (0.08, 0.76), (0.085, 0.93), (0.0, 0.99)]), 0.009, "lotka", bevel=0), 3))
    spots = [(0, 0, 0.02), (0.13, 0.1, -0.06), (-0.13, 0.12, -0.02), (0.11, -0.14, 0.0), (-0.12, -0.12, -0.08), (0.02, 0.23, -0.05), (0.0, -0.24, -0.04)]
    strap = curve([(0, 0.4, -0.36), (0, 0.34, -0.56), (0, 0.02, -0.66), (0, -0.42, -0.6), (0, -0.7, -0.36)], 11)
    # the mouth rises to one side
    slant = lambda V: np.stack([V[:, 0], V[:, 1] + np.where(V[:, 1] > 0.5, 0.18 * V[:, 2], 0), V[:, 2]], 1)
    return join(
        lean(tube(-1.02, 0.66, "rzezba", 7).warp(slant)), lean(hoop(0.6, 0.2).warp(slant)), lean(hoop(0.2, 0.09)), lean(hoop(-0.72, 0.16)),
        lean(turned([(0.0, -1.3), (0.06, -1.24), (0.15, -1.14), (0.215, -1.04), (0.235, -0.96), (0.2, -0.95)], "zelazo", sides=14, e=0.7)), lean(ring(join(lay(tongue(-1), -0.97, 0.012)), 4, start=0)),
        lean(ring(lay(tongue(1), 0.52, 0.012), 4, start=0)),
        turned([(0.33, 0), (0, 0.003)], "hebel", at=(0, 0.6, 0), sides=12).scale(fl, 1, 1).warp(slant),
        # a mammoth walks round the front, ice hangs from the lip
        *[lean(lay(mammoth(1.4, 12), -0.28, 0.004).turn(y=a)) for a in (90, 270)], *[facets(turned([(0.075, -0.02), (0.05, 0.04), (0, 0.06)], "lod", sides=6, smooth=False)).turn(x=90).move(0, 0.6, 0.41)],
        sweep(strap, 0.075, "hebel", sides=6, flat=0.32, up=(0, 0.3, -1)), *[ferrule(0.08, 0.1, *spot(strap, t)) for t in (0.2, 0.8)],
        drips([(x, 0.5, z, l) for x, z, l in ((0.12, 0.34, 0.24), (-0.13, 0.34, 0.2), (0.27, 0.12, 0.2), (-0.27, 0.12, 0.26), (0.27, -0.14, 0.18))], 0.04),
        copies(arrow, [lambda c, x=x, z=z, h=h: c.turn(x=z * 30, z=-x * 22).move(x * 0.95, h, z * 1.1) for x, z, h in spots]),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    f = D + 0.035
    board_ = slab(box(-W, -H, W, H), 0.035, "relief", 0.018)
    corner = slab(poly([(W + 0.016, H + 0.016), (W - 0.26, H + 0.016), (W - 0.18, H - 0.05), (W - 0.13, H - 0.05), (W - 0.12, H - 0.12), (W - 0.05, H - 0.13), (W - 0.05, H - 0.18), (W + 0.016, H - 0.26)]), 0.03, "zelazo", 0.014, back=True)
    c4 = mirror(mirror(corner, "x"), "y")
    # a burst of ice out of the ivory, held below by iron
    burst = join(*[ice(r, l, 2 + i % 2, 5).scale(1, 1, 0.55).turn(z=a).move(0.0 - 0.05 * math.sin(math.radians(a)), -0.13 + (0.04 if abs(a) < 60 else 0), 0.0) for i, (a, l, r) in enumerate(
        ((0, 0.52, 0.085), (18, 0.42, 0.065), (-18, 0.44, 0.065), (38, 0.36, 0.06), (-38, 0.35, 0.06), (62, 0.3, 0.055), (-62, 0.31, 0.055), (92, 0.25, 0.05), (-92, 0.24, 0.05)))])
    holder = join(slab(poly([(0, -0.42), (0.05, -0.28), (0.17, -0.27), (0.27, -0.16), (0.3, -0.02), (0.22, -0.11), (0.12, -0.16), (0.06, -0.12), (0, -0.04), (-0.06, -0.12), (-0.12, -0.16), (-0.22, -0.11), (-0.3, -0.02), (-0.27, -0.16), (-0.17, -0.27), (-0.05, -0.28)]), 0.05, "zelazo", 0.022, back=False),
                  plate(poly([(0, -0.28), (0.04, -0.2), (0, -0.12), (-0.04, -0.2)]), 0.075, "lodj", bevel=0.03, back=False))
    star_ = plate(star(4, 0.1, 0.03, 90), 0.03, "zelazo", bevel=0.018, back=False)
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]), plate(box(-W + 0.03, -H + 0.03, W - 0.03, H - 0.03), D - 0.028, "kartki", bevel=0),
        c4.move(0, 0, D + 0.02), c4.copy().move(0, 0, -2 * D - 0.04), both(join(burst.move(0, 0, f), holder.move(0, 0, f), star_.move(0, 0.44, f))),
        sweep(line((-W, -H - 0.01, 0), (-W, H + 0.01, 0), 3), D + 0.045, "kuta", sides=12), copies(turned([(D + 0.03, -0.05), (D + 0.075, -0.035), (D + 0.075, 0.035), (D + 0.03, 0.05)], "zelazo", sides=12, e=0.6), [dict(move=(-W, y, 0)) for y in (-0.44, -0.15, 0.15, 0.44)]),
        # the clasp: a small tusk over an iron hasp
        slab(box(-0.09, -0.09, 0.06, 0.09), 0.04, "zelazo", 0.02).move(W - 0.02, 0, f), slab(box(-0.05, -0.06, 0.05, 0.06), D + 0.05, "zelazo", 0.02).move(W + 0.035, 0, 0), tusk([(W - 0.04, 0.16, f + 0.05), (W + 0.05, 0.02, f + 0.055), (W - 0.02, -0.18, f + 0.05)], 0.04, n=7, sides=6, bands=(0.45,), bh=0.06),
    )


def orb():
    # a mammoth's brow: two great tusks rise round a ball of ice (they stand at +-Z, the board looks from +X)
    y, R = 0.07, 0.262
    big_ = tusk([(0.02, -0.27, 0.1), (0.03, -0.24, 0.3), (0.02, -0.06, 0.41), (0.0, 0.16, 0.41), (0.0, 0.34, 0.33), (0.0, 0.47, 0.2)], 0.1, n=12, sides=9, power=0.42, bands=(0.24, 0.52), bh=0.075)
    leg = slab(poly([(0, 0.2), (0.05, 0.05), (0.13, 0.08), (0.09, -0.06), (0.05, -0.12), (-0.05, -0.12), (-0.09, -0.06), (-0.13, 0.08), (-0.05, 0.05)]), 0.04, "zelazo", 0.02, back=False).turn(x=-18).move(0, -0.26, 0.25)
    globe = facets(ball(R, "kula", at=(0, y, 0), sides=11, rings=8, smooth=False), 1)
    globe.M = ["kula" if (i % 4) else m for i, m in enumerate(globe.M)]
    return join(
        globe, mirror(big_, "z"),
        turned([(0, -0.42), (0.35, -0.42), (0.36, -0.38), (0.31, -0.34), (0.29, -0.28), (0.24, -0.23), (0.27, -0.18), (0.2, -0.13)], "kuta", sides=12, e=0.7), turned([(0.29, -0.345), (0.335, -0.33), (0.335, -0.29), (0.28, -0.275)], "rzezba", sides=12),
        ring(leg, 2, start=90), ring(leg.copy().scale(0.8, 0.8, 1, at=(0, -0.3, 0)), 2, start=0), ring(ice(0.05, 0.2, 2).turn(z=-22).move(0.17, -0.2, 0), 6, start=30),
        *[facets(turned([(0.045, 0), (0.03, 0.035), (0, 0.045)], "lod", sides=6, smooth=False)).turn(z=-90 - 0).move(0.325, -0.27, 0).turn(y=a) for a in (0, 180)],
    )


def relic():
    # a lantern whose four posts are tusks, crossed over its roof
    post = tusk([(0.27, -0.5, 0), (0.24, -0.34, 0), (0.25, -0.08, 0), (0.27, 0.16, 0), (0.24, 0.36, 0), (0.12, 0.54, 0)], 0.075, n=11, sides=8, power=0.36, root=1.0, bands=(0.14, 0.72), bh=0.075)
    bar = slab(poly([(0, 0.2), (0.022, 0.1), (0.022, -0.26), (0.05, -0.37), (-0.05, -0.37), (-0.022, -0.26), (-0.022, 0.1)]), 0.02, "zelazo", 0.008).move(0, 0, 0.215)
    arch = slab(poly([(-0.17, 0.26), (-0.17, 0.1), (-0.1, 0.18), (0, 0.23), (0.1, 0.18), (0.17, 0.1), (0.17, 0.26)]), 0.022, "zelazo", 0.01).move(0, 0, 0.2)
    return join(
        turned([(0, -0.5), (0.26, -0.5), (0.29, -0.46), (0.25, -0.4), (0.22, -0.34), (0.13, -0.31)], "kuta", sides=8, phase=22.5, smooth=False, e=0.65), turned([(0.2, 0), (0.29, 0.03), (0.27, 0.07), (0.17, 0.17), (0.09, 0.24), (0.05, 0.3), (0.07, 0.34), (0, 0.38)], "kuta", at=(0, 0.22, 0), sides=8, phase=22.5, smooth=False, e=0.65),
        big_ice(0.15, 0.62, 6).move(0, -0.34, 0), *[ice(0.07, 0.34, 2).turn(z=-10).move(0.08, -0.34, 0).turn(y=a) for a in (15, 105, 195, 285)], ring(post, 4, start=45),
        ring(bar, 4), ring(arch, 4), turned([(0.03, 0), (0.04, 0.03), (0, 0.12)], "lodj", at=(0, 0.56, 0), sides=5, smooth=False),
        ring(join(torus(0.05, 0.014, "zelazo", axis="x", n=8, sides=4)).move(0.36, 0.13, 0), 4, start=45),
        drips([(0.2 * math.cos(a), 0.25, 0.2 * math.sin(a), 0.14) for a in (0.0, 1.57, 3.14, 4.71)], 0.028),
    )


# ------------------------------------------------------------------------------------------------ ornaments of rarity

HORN = curve([(0, 0), (-0.13, 0.32), (-0.04, 0.68), (0.3, 1.0)], 6)


def spur_():
    """A bent tusk in an iron ring."""
    return join(sweep(HORN, [0.14, 0.145, 0.125, 0.1, 0.066, 0], "kosc", sides=5, caps=(False, False), e=lambda t: 0.6 + 0.4 * min(1, t * 2)), sweep([v3(0, -0.02, 0), v3(-0.05, 0.13, 0)], [0.175, 0.17], "zelazo", sides=5, caps=(False, False), smooth=False, e=0.4))


def noble_():
    """A slimmer tusk in a silver socket and a silver ring, its point of ice."""
    P = curve([(0, 0), (-0.14, 0.32), (-0.04, 0.68), (0.32, 1.0)], 6)
    tip = sweep([P[3], P[4], P[5]], [0.096, 0.072, 0], "lod", sides=5, caps=(False, False), smooth=False, e=0.5)
    for i in range(0, len(tip.F), 2):
        tip.M[i] = "lodj"
    return join(sweep(P[1:4], [0.106, 0.108, 0.088], "kosc", sides=5, caps=(False, False)), sweep([v3(0, -0.02, 0), P[1]], [0.09, 0.125], "srebro", sides=5, caps=(False, False), smooth=False, e=0.5),
                sweep([P[3] - (P[3] - P[2]) * 0.25, P[3] + (P[4] - P[3]) * 0.18], [0.122, 0.118], "srebro", sides=5, caps=(False, False), smooth=False, e=0.4), tip)


MOTIF = dict(spur=spur_, noble=noble_, trim="srebro", gem="lodj", glow="lodj", cloth=None)
SPOTS = {
    "sword1h": dict(blade=S1, guard=0.46, r=0.1, neck=0.3, guard_t=0.15),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.29, guard_t=0.15),
    "sword2h": dict(blade=S2, guard=1.14, r=0.095, neck=0.94, guard_t=0.17),
    "axe1h": dict(socket=1.46, r=0.11, cheek=0.2), "mace1h": dict(socket=1.2, r=0.12), "flail1h": dict(socket=0.84, r=0.11, centre=FLAIL, R=0.42),
    "scepter": dict(socket=1.06, r=0.095), "wand": dict(socket=0.84, r=0.1, hands=0.42), "axe2h": dict(socket=2.36, r=0.11, hands=1.2, cheek=0.2),
    "hammer2h": dict(socket=2.7, r=0.12, hands=1.2, cheek=0.42), "spear2h": dict(socket=2.36, r=0.1, hands=1.15), "staff": dict(socket=2.24, r=0.12, hands=0.6, wing_y=2.06, wing_out=0.13),
    "runestaff": dict(socket=2.4, r=0.1, hands=0.6, wing_y=2.2, wing_out=0.12), "holystaff": dict(socket=2.44, r=0.105, hands=0.6, wings=90, wing_y=2.26, wing_out=0.13),
    "shortbow": dict(limb=LIMBS["shortbow"], r=0.13, string=(-0.36, 1.44)), "bow": dict(limb=LIMBS["bow"], r=0.09, string=(-0.27, 1.84)),
    "longbow": dict(limb=LIMBS["longbow"], r=0.09, string=(-0.35, 2.34)),
    "crossbow": dict(front=1.46, tip=(0.02, 0.92, 0.94), top=0.15), "heavycrossbow": dict(front=1.74, tip=(0.06, 0.98, 1.1), top=0.2, side=0.19, butt=0.13),
    "quiver": dict(rim=0.6), "tome": dict(face=0.21), "orb": dict(rim=-0.3), "relic": dict(rim=-0.44, sink=0.85),
}
