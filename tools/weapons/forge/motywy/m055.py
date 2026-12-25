"""Tier 55, the Scorched Waste: knapped plates of black steel and obsidian riding on a bed of embers (the light shows between the plates and
along the edge), rust-brown forged lames like a scorpion's tail, hooked claws. Heavy, angular, no flames. Spur: a splinter with a glowing edge."""
import math
import random

import numpy as np
import shapely
from shapely.geometry import MultiPoint

from geo import *
from geo import _ids
from mats import *

TIER = 55
MATS = {
    "czern": metal("#22232a", lo="#07070a", wear="#76859c", edge="#c3d2ea", hammer=0.25, rough=0.36, metallic=0.4),
    "kuta": metal("#302d2e", lo="#0d0b0c", wear="#857c76", edge="#b8b0aa", hammer=0.9, rough=0.5, metallic=0.55),
    "zelazo": metal("#5b483a", lo="#140e0b", wear="#bfa88c", hammer=0.8, rough=0.46, rust="#6e2c17", rust_amount=0.25),
    "lama": metal("#5a2f20", lo="#160906", wear="#bd8460", hammer=0.45, rough=0.42, metallic=0.45),
    "luski": metal("#4e2a1d", lo="#1c0c07", wear="#7d4c36", hammer=0.6, rough=0.5, metallic=0.35),
    "zuzel": stone("#2d292a", lo="#0c0a0b", wear="#7d726c", cracks=1.0, glow="#ff4814", rough=0.7),
    "glaz": stone("#38343a", lo="#131114", wear="#8b8c98", cracks=0.5, rough=0.7),
    "zar": gem("#f5380c", lo="#a81404", core="#ff8c30", veins=0.6, scale=0.7, rough=0.42),
    "kula": gem("#b81a05", lo="#2a0302", core="#ff7f24", veins=0.7, scale=1.1),
    "zloto": metal("#d6b074", lo="#6a3a1c", wear="#f3d9a6", edge="#ffeec8", hammer=0.5, rough=0.38, metallic=0.6),
    "skora": leather("#4c2016", lo="#140604", wear="#935438", wrap=0.115),
    "hebel": leather("#33211b", lo="#0d0706", wear="#7a523e", grain=0.4),
    "drzewce": wood("#3b2019", lo="#110706", wear="#85503a", bark=0.35),
    "kartki": paper("#b99a68", lo="#6a4726"),
    "lotka": feather("#33130e", lo="#120605", tip="#ff5a1c"),
    "ciecwa": leather("#7e2b1c", lo="#3c0f08", grain=0.1),
}
for _k, _d in dict(czern=1.0, zar=0.7, skora=0.7, hebel=0.45, drzewce=0.45, kuta=0.8, zelazo=0.85, lama=0.95, zuzel=0.8, glaz=0.7, kula=1.2).items():
    MATS[_k]["density"] = _d


# ------------------------------------------------------------------------------------------------ knapped plates on embers

def cells(shape, seeds, gap):
    """The shape broken into the cells of its seeds, `gap` studs of light between them: [(polygon, seed), ...]."""
    if len(seeds) == 1:
        return [(q, seeds[0]) for q in shape.geoms] if shape.geom_type == "MultiPolygon" else [(shape, seeds[0])]
    v = shapely.voronoi_polygons(MultiPoint(seeds), extend_to=shape.buffer(1))
    out = []
    for c in v.geoms:
        s = next(q for q in seeds if c.buffer(1e-9).contains(Point(q)))
        q = shape.intersection(c.buffer(-gap / 2, join_style=2)) if gap else shape.intersection(c)
        for p in (q.geoms if hasattr(q, "geoms") else [q]):
            if p.geom_type == "Polygon" and p.area > 0.0015:
                out.append((p, s))
    return out


def flake(p, rim, t, mat, edge=0.006, top=None, two=True, outer=None, seed=0):
    """One knapped plate: facets rise from the outline to a crown a little off its middle. Where it lies on `outer` (the ground edge) it is `edge`
    thin and bright, elsewhere `rim` thick; the crown stands `t`."""
    p = shapely.geometry.polygon.orient(p.simplify(0.004), 1.0)
    P = np.array(p.exterior.coords)[:-1, :2]
    n = len(P)
    rng = random.Random(seed * 7919 + n)
    c = np.array(p.centroid.coords[0])
    k = 0.35 * math.sqrt(p.area)
    best = None
    for i in range(24):  # a crown every side of the outline can see
        q = c + (0 if i == 23 else k) * np.array([rng.uniform(-1, 1), rng.uniform(-1, 1)]) * (1 - i / 30)
        a = P - q
        b = np.roll(P, -1, 0) - q
        low = float((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).min())
        if best is None or low > best[0]:
            best = (low, q)
        if low > 0.003:
            break
    if best[0] <= 0:
        q = np.array(p.representative_point().coords[0])
        core = plate(p, t * 0.8, mat, bevel=min(0.04, t), sharp=False, rim=rim, back=two, facet=True)
        return core
    q = best[1]
    ground = [outer is not None and outer.distance(Point(a)) < 0.004 for a in P]
    z = [edge if g else rim for g in ground]
    e = [0.12 if g else 0.5 for g in ground]
    m = Mesh()
    V = [(a[0], a[1], h) for a, h in zip(P, z)] + [(q[0], q[1], t)]
    F = [(i, (i + 1) % n, n) for i in range(n)]
    U = [[tuple(P[i]), tuple(P[(i + 1) % n]), tuple(q)] for i in range(n)]
    E = [[e[i], e[(i + 1) % n], 1.0] for i in range(n)]
    c = m.add(V, F, U, E, mat, smooth=False)
    W = [(a[0], a[1], h) for a, h in zip(P, z)] + [(a[0], a[1], -h if two else 0.0) for a, h in zip(P, z)]
    m.add(W, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], [[tuple(P[i])] * 2 + [tuple(P[(i + 1) % n])] * 2 for i in range(n)],
          [[0.4] * 4] * n, mat, chart=c, twin=True, smooth=False)
    if two:
        m.add([(x, y, -h) for x, y, h in V], [f[::-1] for f in F], [u[::-1] for u in U], [q_[::-1] for q_ in E], mat, chart=c, twin=True, smooth=False)
    return m


def broken(shape, seeds, t, gap=0.024, rim=0.6, core=0.2, glow=None, mat="czern", two=True, seed=0, ground=True):
    """A thing of knapped plates on a bed of embers. t = the crown's height, rim and core = heights of the plates' sides and of the embers in
    shares of t; glow = outline of the embers when it is not the shape itself (wider = a glowing edge)."""
    bed = plate(glow if glow is not None else shape.buffer(-0.012, join_style=2), t * core, "zar", bevel=min(0.03, t * 0.6), sharp=True, back=two)
    out = [bed]
    for i, (p, s) in enumerate(cells(shape, seeds, gap)):
        out.append(flake(p, t * rim, t * (0.95 + 0.25 * ((i * 37 + seed) % 5) / 4), mat, two=two, outer=shape.exterior if ground else None, seed=seed + i))
    return join(*out)


def zigzag(path, w, n, start=1):
    """Seeds along a curved blade: n of them, left and right by turns, w off the middle line."""
    P = [np.array(p[:2], float) for p in path]
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])
    out = []
    for i in range(n):
        s = (i + 0.5) / n * al[-1]
        c = np.array([np.interp(s, al, [p[k] for p in P]) for k in (0, 1)])
        d = np.array([np.interp(min(al[-1], s + 0.05), al, [p[k] for p in P]) for k in (0, 1)]) - np.array([np.interp(max(0, s - 0.05), al, [p[k] for p in P]) for k in (0, 1)])
        d = d / np.linalg.norm(d)
        side = (start if i % 2 == 0 else -start) * (w(i / max(1, n - 1)) if callable(w) else w)
        out.append((float(c[0] + d[1] * side), float(c[1] - d[0] * side)))
    return out


# ------------------------------------------------------------------------------------------------ small parts

def fit(m, k):
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def tine(r, h, seed=0, sides=5, mat="czern"):
    """A raw splinter from the origin along +Y: flat facets, a slanted point."""
    rng = random.Random(seed)
    m = turned([(r * 0.7, 0), (r, h * 0.28), (r * 0.62, h * 0.62), (0, h)], mat, sides=sides, smooth=False, e=0.55, phase=20)
    k = v3(rng.uniform(-0.5, 0.5) * r, 0, rng.uniform(-0.5, 0.5) * r)
    m.V = m.V + k * ((m.V[:, 1:2] / h) ** 2)
    return m


@shared
def hexcollar(r, h, mat="zelazo", sides=6):
    """A forged collar, flat sided."""
    return turned([(r * 0.9, -h / 2), (r * 1.22, -h * 0.42), (r * 1.34, 0), (r * 1.22, h * 0.42), (r * 0.9, h / 2)], mat, sides=sides, smooth=False, e=0.7)


@shared
def claw(l, r, bend=0.5, mat="zelazo", sides=4, tip=None):
    """An angular forged claw from the origin along +Y, its point thrown to +X; tip = material of the outer half."""
    m = sweep([v3(0, 0, 0), v3(-0.16 * bend * l, 0.4 * l, 0), v3(-0.02 * l, 0.74 * l, 0), v3(bend * l * 0.6, l, 0)], [r, r * 0.92, r * 0.58, 0], mat, sides=sides, phase=45,
              smooth=False, e=lambda t: 0.8 - 0.35 * t, up=(0, 0, 1), caps=(False, False))
    return m.paint(tip, lambda p: p[1] > 0.42 * l) if tip else m


def thorns(n, y, r, l, rad, lean=40, bend=0.5, start=0.0, mat="zelazo", tip=None):
    """A ring of claws opening from a haft."""
    return ring(claw(l, rad, bend, mat, tip=tip).turn(z=-lean).move(r, y, 0), n, start=start)


@shared
def _lame(mat, sides):
    # one plate of a tail: a flared hem, then narrowing under the next one
    return turned([(0.66, -0.06), (1.12, 0.0), (1.16, 0.16), (0.98, 1.0), (0.66, 1.06)], mat, sides=sides, e=0.65, smooth=False)


def tail(path, r, n, mat="lama", sides=7, core="zar", tip=None, tipmat="zar", spines=0.0, back=None, over=1.0):
    """Overlapping forged lames along a path, embers between them, a claw at the end. r = number, list or function of the share; tip = length of the claw;
    spines = length of a thorn on every other lame, on the side `back`."""
    P = [np.asarray(p, float) for p in path]
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(P, P[1:])])])

    def at(s):
        return np.array([np.interp(s, al, [p[k] for p in P]) for k in range(3)])

    def rad(t):
        return r(t) if callable(r) else float(np.interp(t, np.linspace(0, 1, len(r)), r)) if isinstance(r, (list, tuple)) else r
    L = al[-1] / n
    r0 = rad(0.3)
    one = fit(_lame(mat, sides), r0)
    places, pins = [], []
    for i in range(n):
        a, b = at(i * L), at((i + 1) * L)
        q = rad((i + 0.5) / n)
        ln = np.linalg.norm(b - a) * over
        places.append(lambda c, a=a, b=b, q=q, ln=ln: c.scale(q, ln, q).point(b - a, a))
        if spines and i % 2 == 0:
            d = unit(b - a)
            o = unit(v3(*(back(a) if callable(back) else back)))
            o = unit(o - d * np.dot(o, d))
            pins.append(lambda c, a=a, o=o, d=d, q=q: c.point(unit(o + d * 0.55), a + d * ln * 0.3 + o * q * 0.8, up=np.cross(o, d)))
    end = P[-1]
    d = unit(P[-1] - P[-2])
    out = [copies(one, places), sweep(P, lambda t: rad(t) * 0.8, core, sides=5, caps=(True, True))]
    if tip:
        bend = unit(P[-1] - P[-2]) - unit(P[-2] - P[-3]) if len(P) > 2 else v3(0, 0, 0)
        q = rad(1.0)
        out.append(sweep([end - d * q * 0.3, end + (d + bend * 0.6) * tip * 0.45, end + (d + bend * 1.8) * tip], [q * 0.98, q * 0.66, 0], tipmat, sides=5, smooth=False,
                         e=lambda t: 0.8 - 0.4 * t))
    if pins:
        out.append(copies(claw(spines, spines * 0.26, 0.3, "zelazo"), pins))
    return join(*out)


@shared
def cage(r, l, n=4, mat="zelazo"):
    """A pommel: an ember held by angular prongs, from the origin down, l long."""
    return join(crystal(r * 0.98, l * 0.74, "zar", at=(0, -l * 0.5, 0), sides=6, cut=0.62),
                turned([(r * 0.7, 0.03), (r * 1.12, 0.0), (r * 1.16, -l * 0.12), (r * 0.7, -l * 0.2)], mat, sides=6, smooth=False, e=0.7),
                ring(sweep([v3(r * 0.85, -l * 0.08, 0), v3(r * 1.34, -l * 0.36, 0), v3(r * 1.1, -l * 0.72, 0), v3(r * 0.25, -l, 0)], [r * 0.32, r * 0.36, r * 0.25, 0], mat, sides=4,
                           smooth=False, phase=45, up=(0, 0, 1), e=0.6), n, start=45))


@shared
def dart(r, l, mat="czern"):
    """The spiked foot of a haft: from the origin down."""
    return join(turned([(r * 0.8, 0.04), (r * 1.3, 0), (r * 1.3, -0.05), (r * 0.8, -0.08)], "zelazo", sides=6, smooth=False, e=0.7),
                turned([(r * 0.8, -0.04), (r * 1.18, -l * 0.34), (r * 0.62, -l * 0.6), (0, -l)], mat, sides=5, smooth=False, e=0.5),
                ring(claw(l * 0.46, r * 0.34, 0.35).turn(z=-155).move(r * 1.05, -0.02, 0), 3))


def haft(r, *parts, sides=8):
    return join(*[sweep(line((0, a, 0), (0, b, 0), 2), r + (0.01 if m == "skora" else 0), m, sides=10 if m == "skora" else sides) for a, b, m in parts])


def collars(r, ys, h=0.07, mat="zelazo"):
    return join(*[hexcollar(r, h, mat).move(0, y, 0) for y in ys])


def eye(w, h, t, z, ember=True):
    """A forged lozenge with a slit of ember, on both faces (+-z)."""
    o = plate(poly([(0, -h), (w, 0), (0, h), (-w, 0)]), t, "kuta", bevel=w * 0.42, sharp=False, rim=t * 0.3, back=False)
    s = plate(poly([(0, -h * 0.62), (w * 0.34, 0), (0, h * 0.62), (-w * 0.34, 0)]), t * 0.35, "zar", bevel=w * 0.16, sharp=False, rim=t * 0.1, back=False).move(0, 0, t * 0.92)
    a = join(o, s).move(0, 0, z)
    return join(a, a.copy().turn(y=180))


# ------------------------------------------------------------------------------------------------ one hand

SWORD_R = [(0.12, 0.52), (0.2, 0.74), (0.165, 0.98), (0.25, 1.2), (0.185, 1.26), (0.21, 1.55), (0.275, 1.78), (0.205, 1.84), (0.235, 2.12), (0.16, 2.2), (0.18, 2.44), (0.11, 2.56), (0.0, 3.0)]
SWORD_L = [(-0.05, 2.74), (-0.15, 2.5), (-0.22, 2.32), (-0.17, 2.22), (-0.22, 1.98), (-0.275, 1.72), (-0.2, 1.62), (-0.2, 1.36), (-0.26, 1.08), (-0.18, 1.0), (-0.21, 0.76), (-0.12, 0.52)]


def sword1h():
    b = poly(SWORD_R + SWORD_L)
    glow = poly([(x + (0.034 if 0.6 < y < 2.9 else 0.0), y) for x, y in SWORD_R] + [(x + 0.012, y) for x, y in SWORD_L])
    arm = poly([(0.0, 0.33), (0.3, 0.36), (0.48, 0.3), (0.52, 0.12), (0.66, 0.3), (0.62, 0.44), (0.74, 0.62), (0.52, 0.56), (0.38, 0.5), (0.0, 0.57)])
    return join(
        grip(-0.34, 0.32), hexcollar(0.1, 0.07).move(0, 0.3, 0), hexcollar(0.1, 0.07).move(0, -0.34, 0),
        tail([v3(0, -0.34, 0), v3(0, -0.47, 0), v3(-0.045, -0.58, 0), v3(-0.15, -0.63, 0), v3(-0.26, -0.56, 0)], [0.105, 0.075], 5, tip=0.17),
        mirror(plate(arm, 0.085, "zelazo", bevel=0.04, sharp=False, rim=0.045, facet=True)),
        plate(poly([(-0.17, 0.36), (0, 0.24), (0.17, 0.36), (0.17, 0.52), (0.08, 0.66), (0, 0.84), (-0.08, 0.66), (-0.17, 0.52)]), 0.115, "kuta", bevel=0.05, sharp=False, rim=0.06, facet=True),
        eye(0.075, 0.13, 0.03, 0.11).move(0, 0.46, 0),
        broken(b, zigzag([(0, 0.5), (0, 2.9)], 0.075, 9) + [(0.0, 2.75)], 0.066, gap=0.024, glow=glow, seed=3),
    )


def saber_mid(s):
    return 0.02 + 0.3 * math.sin(2.0 * s) - 0.62 * s ** 2.3 + 0.1, 0.42 + 2.55 * s


def saber_stations():
    st = []
    for i in range(13):
        s = i / 12
        c, y = saber_mid(s)
        w = 0.09 + 0.09 * math.sin(min(1, s / 0.6) * math.pi / 2) if s < 0.6 else 0.18 * (1 - ((s - 0.6) / 0.4) ** 1.6)
        st.append((y, c - w - 0.1, c + w - 0.1, 0.06 * (1 - 0.5 * s)))
    return st


def saber1h():
    st = saber_stations()
    back = [(q[1], q[0]) for q in st]
    edge = []
    for i, q in enumerate(st[:-1]):  # teeth hang down the cutting edge
        edge.append((q[2] - 0.015, q[0]))
        if 1 <= i <= 10:
            n = st[i + 1]
            edge.append((q[2] + (n[2] - q[2]) * 0.55 + 0.055, q[0] + (n[0] - q[0]) * 0.42))
            edge.append((q[2] + (n[2] - q[2]) * 0.65 - 0.012, q[0] + (n[0] - q[0]) * 0.62))
    b = poly(edge + back[::-1])
    glow = poly([(x + (0.03 if y > 0.6 else 0), y - 0.012) for x, y in edge] + [(x + 0.02, y) for x, y in back[::-1]])
    mid = [((q[1] + q[2]) / 2, q[0]) for q in st]
    spine = [v3(q[1] + 0.005, q[0], 0) for q in st[:10]]
    return join(
        grip(-0.34, 0.33), hexcollar(0.1, 0.08).move(0, -0.33, 0),
        broken(b, zigzag(mid, 0.05, 10), 0.06, gap=0.022, glow=glow, seed=11),
        # an iron spine rides on the back
        sweep(spine, lambda t: 0.052 * (1 - 0.75 * t), "zelazo", sides=5, smooth=False), 
        plate(poly([(-0.16, 0.3), (0.1, 0.29), (0.26, 0.36), (0.19, 0.46), (0.12, 0.62), (0.0, 0.5), (-0.1, 0.72), (-0.13, 0.5), (-0.34, 0.6), (-0.24, 0.42)]), 0.12, "zelazo", bevel=0.05, sharp=False, rim=0.06, facet=True),
        eye(0.055, 0.09, 0.025, 0.115).move(0.0, 0.41, 0),
        # the knuckle bow: a tail that bites the pommel
        tail(curve([(0.16, 0.37, 0), (0.38, 0.26, 0), (0.46, 0.02, 0), (0.38, -0.22, 0), (0.12, -0.38, 0)], 10), lambda t: 0.062 - 0.014 * t, 9, sides=6),
        tail([v3(0.0, -0.34, 0), v3(0.0, -0.41, 0), v3(-0.02, -0.47, 0)], [0.115, 0.1], 2), claw(0.24, 0.095, 1.0, "zar").turn(z=165).move(-0.02, -0.41, 0),
    )


def axe1h():
    b = poly([(0.0, 0.2), (0.24, 0.17), (0.4, 0.3), (0.56, 0.48), (0.72, 0.34), (0.69, 0.27), (0.8, 0.12), (0.84, -0.1), (0.77, -0.16), (0.8, -0.36), (0.7, -0.6), (0.52, -0.86), (0.5, -0.6),
              (0.42, -0.4), (0.34, -0.36), (0.36, -0.24), (0.22, -0.13), (0.0, -0.16)])
    glow = b.union(affinity.translate(b.intersection(box(0.45, -1, 2, 0.4)), 0.035, -0.005))
    return join(
        haft(0.098, (-0.3, 0.5, "skora"), (0.5, 1.4, "drzewce"), (0.86, 1.1, "skora")),
        # thick lames swell to the butt, a claw ends it
        tail([v3(0, -0.24, 0), v3(0, -0.32, 0), v3(-0.02, -0.4, 0), v3(-0.05, -0.47, 0)], [0.118, 0.135], 3), claw(0.3, 0.125, 1.0, "kuta", tip="zar").turn(z=152).move(-0.05, -0.41, 0),
        collars(0.105, (0.5, 0.86, 1.1)),
        tail([v3(0, 1.1, 0), v3(0, 1.42, 0)], [0.105, 0.12], 3, over=1.1),
        # the socket: a wedge of black steel bound with straps
        plate(poly([(-0.17, 1.38), (0.16, 1.38), (0.2, 1.62), (0.17, 1.86), (0.1, 1.98), (-0.12, 1.98), (-0.2, 1.8)]), 0.17, "kuta", bevel=0.055, sharp=False, rim=0.1, facet=True),
        *[plate(box(-0.2, -0.035, 0.21, 0.035), 0.185, "zelazo", bevel=0.018, sharp=False, rim=0.16).turn(z=a).move(0, y, 0) for a, y in ((14, 1.5), (-10, 1.78))],
        broken(b, [(0.12, 0.02), (0.33, 0.06), (0.55, 0.3), (0.52, 0.02), (0.72, 0.1), (0.56, -0.24), (0.73, -0.3), (0.6, -0.55)], 0.07, gap=0.026, glow=glow, seed=5).move(0.1, 1.68, 0),
        claw(0.38, 0.1, -0.7, "czern").turn(z=24).move(-0.08, 1.9, 0), claw(0.28, 0.085, 0.6, "czern").turn(z=-10).move(0.07, 1.92, 0), claw(0.24, 0.075, 0.5, "czern").turn(z=74).move(-0.15, 1.72, 0),
    )


def burst(dirs, at, r, one, sizes):
    """Splinters from a middle: dirs = directions, sizes = their scales."""
    c = v3(*at)
    return copies(one, [lambda m, d=unit(v3(*d)), s=s: m.scale(s if s > 0.7 else 0.7, s, s if s > 0.7 else 0.7).point(d, c + d * r, up=(0.3, 0.2, 1)) for d, s in zip(dirs, sizes)])


def mace1h():
    y = 1.72
    big = [(0.1, 1, 0), (0.75, 0.75, 0.3), (-0.7, 0.8, 0.25), (0.2, 0.7, 0.85), (-0.1, 0.65, -0.9), (0.8, 0.45, -0.6)]
    mid = [(1, -0.05, 0.25), (-1, 0.1, -0.2), (-0.35, 0.02, 1), (0.45, 0.0, -1), (-0.75, 0.15, 0.75), (0.65, 0.05, 0.85), (-0.75, 0.25, -0.75)]
    low = [(0.9, -0.62, -0.2), (-0.9, -0.6, 0.15), (0.2, -0.6, 0.95), (-0.15, -0.62, -0.95)]
    return join(
        haft(0.092, (-0.3, 1.0, "skora")), collars(0.1, (0.5, 0.72, 0.94)), cage(0.13, 0.32).move(0, -0.3, 0),
        tail([v3(0, 1.0, 0), v3(0, 1.34, 0)], [0.1, 0.13], 3), thorns(5, 1.3, 0.11, 0.34, 0.05, 48, 0.75),
        # a lump of embers with black splinters bursting from it
        ball(0.32, "zar", at=(0, y, 0), sides=9, rings=6, smooth=False),
        burst(big, (0, y, 0), 0.1, tine(0.19, 0.52, 1), [1.12, 0.95, 0.9, 0.95, 0.9, 0.86]),
        burst(mid, (0, y, 0), 0.12, tine(0.17, 0.4, 2), [1, 0.95, 0.95, 1, 0.8, 0.8, 0.8]),
        burst(low, (0, y, 0), 0.12, tine(0.15, 0.32, 3), [1, 1, 0.95, 0.95]),
    )


FLAIL = (0.56, 1.36, 0)


def flail1h():
    c, R = FLAIL, 0.25
    dirs = []
    for k, (n, el) in enumerate(((3, 62), (6, 22), (6, -22), (3, -62))):
        for i in range(n):
            a, e = math.radians(360 * (i + 0.5 * (k % 2)) / n + 13), math.radians(el)
            dirs.append((math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a)))
    return join(
        haft(0.095, (-0.2, 0.44, "skora"), (0.44, 0.9, "drzewce")), cage(0.125, 0.28, 3).move(0, -0.19, 0), collars(0.1, (0.44,)),
        tail([v3(0, 0.48, 0), v3(0, 0.98, 0)], [0.108, 0.075], 5), thorns(4, 0.86, 0.075, 0.24, 0.04, 28, 0.6),
        torus(0.07, 0.026, "zelazo", at=(0, 1.05, 0), axis="z", n=8, sides=4),
        chain(curve([(0, 1.06, 0), (-0.02, 1.4, 0), (0.1, 1.76, 0), (0.34, 1.9, 0), (0.55, 1.78, 0), (c[0], c[1] + 0.3, 0)], 20), "zelazo", link=0.15, r=0.034, width=0.52),
        # a fallen star in three straps
        ball(R + 0.02, "zar", at=c, sides=9, rings=6, smooth=False),
        *[turned([(R, -0.05), (R + 0.05, -0.045), (R + 0.055, 0.045), (R, 0.05)], "kuta", sides=12, smooth=False, e=0.6).turn(x=a, z=b).move(*c) for a, b in ((0, 12), (90, 0))],
        burst(dirs, c, 0.12, tine(0.125, 0.36, 4, sides=4), [1.0 + 0.14 * ((i * 5) % 3 - 1) for i in range(len(dirs))]),
    )


def scepter():
    return join(
        haft(0.082, (-0.32, 0.4, "skora"), (0.4, 1.2, "drzewce")), dart(0.09, 0.26).move(0, -0.28, 0), collars(0.09, (0.4,)),
        tail([v3(0, 0.62, 0), v3(0, 0.98, 0)], 0.09, 4), collars(0.086, (0.52, 1.06), 0.06),
        turned([(0.08, 0), (0.14, 0.05), (0.12, 0.12), (0.19, 0.22), (0.14, 0.26)], "zelazo", at=(0, 1.04, 0), sides=6, smooth=False, e=0.7),
        # four hooked prongs open round a tall black crystal, a lesser one at either side
        ring(sweep([v3(0.12, 1.2, 0), v3(0.27, 1.27, 0), v3(0.31, 1.44, 0), v3(0.4, 1.6, 0)], [0.05, 0.058, 0.04, 0], "zelazo", sides=4, smooth=False, phase=45, up=(0, 0, 1), e=0.6), 4, start=45),
        ring(claw(0.2, 0.035, 0.5).turn(z=-120).move(0.17, 1.24, 0), 4, start=0),
        ball(0.15, "zar", at=(0, 1.3, 0), sides=7, rings=5, squash=1.2, smooth=False),
        tine(0.17, 0.82, 5, 6).move(0, 1.22, 0), 
        *[tine(0.1, 0.52, 6 + i).turn(z=-lean).move(0.07, 1.24, 0).turn(y=a) for i, (a, lean) in enumerate(((20, 17), (140, 20), (255, 15)))],
        ring(turned([(0, -0.2), (0.022, 0), (0, 0.24)], "zar", sides=4, smooth=False).turn(z=5).move(0.155, 1.5, 0), 6, start=30),
    )


def wand():
    b = poly([(-0.08, 0), (0.08, 0), (0.15, 0.12), (0.12, 0.22), (0.2, 0.34), (0.15, 0.42), (0.17, 0.56), (0.09, 0.66), (0.0, 0.98), (-0.05, 0.74), (-0.13, 0.62), (-0.1, 0.5), (-0.18, 0.4), (-0.13, 0.26),
              (-0.16, 0.12)])
    return join(
        grip(-0.28, 0.24, 0.095, "skora"),
        # a splinter grown out of its handle, tied with iron; the tail curls under the hand
        tail([v3(0, -0.24, 0), v3(0, -0.33, 0), v3(0.05, -0.43, 0), v3(0.15, -0.48, 0), v3(0.25, -0.44, 0)], [0.11, 0.075], 5, tip=0.15),
        tail([v3(0, 0.22, 0), v3(0, 0.5, 0)], [0.1, 0.12], 3), thorns(3, 0.3, 0.09, 0.2, 0.035, 34, 0.4, 20), thorns(3, 0.46, 0.1, 0.24, 0.04, 26, 0.4, 80),
        broken(b, [(0.0, 0.08), (-0.07, 0.24), (0.1, 0.3), (-0.08, 0.46), (0.08, 0.52), (-0.02, 0.76)], 0.105, gap=0.022, rim=0.45, core=0.3, seed=8).move(0, 0.46, 0),
        *[tine(0.06, 0.44, 9 + i, 4).turn(z=-11).move(0.06, 0.46, 0).turn(y=a) for i, a in enumerate((90, 270))],
    )


# ------------------------------------------------------------------------------------------------ two hands

def sword2h():
    r = [(0.13, 1.3), (0.2, 1.5), (0.17, 1.72), (0.23, 1.92), (0.155, 1.98), (0.19, 2.3), (0.24, 2.52), (0.16, 2.6), (0.185, 2.86), (0.225, 3.05), (0.15, 3.14), (0.165, 3.42), (0.21, 3.62), (0.12, 3.74), (0.0, 4.2)]
    l = [(-0.04, 3.96), (-0.13, 3.72), (-0.135, 3.4), (-0.21, 3.24), (-0.14, 3.16), (-0.16, 2.8), (-0.22, 2.6), (-0.15, 2.52), (-0.17, 2.16), (-0.24, 1.94), (-0.17, 1.86), (-0.2, 1.52), (-0.13, 1.3)]
    glow = poly([(x + 0.012, y) for x, y in r] + [(x - 0.012, y) for x, y in l])
    # a guard of two drooping black wings of steel
    arm = poly([(0.0, 1.0), (0.26, 1.02), (0.44, 0.94), (0.66, 0.72), (0.63, 0.92), (0.88, 0.92), (0.7, 1.04), (0.92, 1.2), (0.64, 1.16), (0.44, 1.18), (0.22, 1.24), (0.0, 1.24)])
    return join(
        grip(-0.68, 0.94, 0.094), collars(0.096, (-0.62, 0.38, 0.9)), dart(0.115, 0.36, "zar").move(0, -0.66, 0),
        mirror(plate(arm, 0.09, "zelazo", bevel=0.045, sharp=False, rim=0.045, facet=True)),
        plate(poly([(-0.17, 1.0), (0, 0.9), (0.17, 1.0), (0.2, 1.2), (0.1, 1.36), (0, 1.62), (-0.1, 1.36), (-0.2, 1.2)]), 0.12, "kuta", bevel=0.05, sharp=False, rim=0.065, facet=True),
        eye(0.08, 0.15, 0.03, 0.115).move(0, 1.16, 0),
        # plates left and right of one long burning seam
        broken(poly(r + l), [(s * 0.1, y) for y in (1.5, 2.02, 2.56, 3.1, 3.6) for s in (1, -1)] + [(0, 4.0)], 0.07, gap=0.026, glow=glow, seed=21),
    )


def fan_blade():
    o = []
    a0, a1, n = -58, 60, 7
    for i in range(n):
        a = a0 + (a1 - a0) * i / (n - 1)
        r = 0.94 + (0.06 if i in (0, n - 1) else 0.02 * (i % 2))
        o.append((r * math.cos(math.radians(a)), r * math.sin(math.radians(a))))
        if i < n - 1:
            b = a + (a1 - a0) / (n - 1) * 0.62
            o.append(((r - 0.09) * math.cos(math.radians(b)), (r - 0.09) * math.sin(math.radians(b))))
    return poly(o + [(0.36, 0.42), (0.3, 0.16), (0.08, 0.14), (0.08, -0.14), (0.3, -0.16), (0.34, -0.4)])


def axe2h():
    b = fan_blade()
    sd = [(0.18, 0.0)] + [(0.47 * math.cos(math.radians(a)), 0.47 * math.sin(math.radians(a))) for a in (-46, 0, 46)] + \
         [(0.82 * math.cos(math.radians(a)), 0.82 * math.sin(math.radians(a))) for a in (-52, -28, -8, 14, 34, 54)]
    y = 2.72
    return join(
        haft(0.095, (-0.55, 0.42, "skora"), (0.42, 0.62, "drzewce"), (0.62, 1.2, "skora"), (1.2, 2.4, "drzewce")),
        cage(0.145, 0.36).move(0, -0.5, 0), collars(0.1, (0.42, 0.62, 1.2)),
        tail([v3(0, 1.5, 0), v3(0, 2.4, 0)], [0.105, 0.12], 7),
        mirror(broken(b, sd, 0.075, gap=0.026, seed=30).move(0.07, y, 0)),
        plate(poly([(-0.14, 2.36), (0.14, 2.36), (0.21, 2.56), (0.17, 2.74), (0.24, 2.94), (0.1, 3.02), (0.0, 3.4), (-0.1, 3.02), (-0.24, 2.94), (-0.17, 2.74), (-0.21, 2.56)]), 0.17, "zelazo", bevel=0.07, sharp=False, rim=0.06, facet=True),
        eye(0.09, 0.17, 0.04, 0.165).move(0, 2.72, 0),
        mirror(claw(0.36, 0.06, 0.6).turn(z=-42).move(0.12, 2.94, 0)), mirror(claw(0.28, 0.05, 0.6).turn(z=-140).move(0.14, 2.46, 0)),
    )


def hammer2h():
    y = 3.1
    H, Z = 0.36, 0.33
    side = box(-0.62, -H, 0.62, H)
    sd = [(-0.42, 0.15), (-0.38, -0.2), (-0.12, 0.05), (0.1, -0.22), (0.12, 0.24), (0.36, 0.0), (0.5, 0.26), (0.5, -0.26)]
    face = broken(side, sd, 0.05, gap=0.04, rim=0.75, core=0.2, two=False, seed=40, ground=False).move(0, 0, Z)
    lid = broken(box(-0.62, -Z, 0.62, Z), [(-0.4, 0.1), (-0.1, -0.14), (0.18, 0.12), (0.42, -0.08)], 0.05, gap=0.04, rim=0.75, core=0.2, two=False, seed=41, ground=False).turn(x=-90).move(0, H, 0)

    def cap(s, x, k):
        w, h = Z * k + 0.05, H * k + 0.05
        q = box(-w, -h, w, h)
        ch = q.difference(poly([(-w, -h), (-w + 0.12, -h), (-w, -h + 0.12)])).difference(poly([(w, h), (w - 0.12, h), (w, h - 0.12)])).difference(poly([(w, -h), (w - 0.12, -h), (w, -h + 0.12)])).difference(
            poly([(-w, h), (-w + 0.12, h), (-w, h - 0.12)]))
        f = join(plate(ch, 0.1, "kuta", bevel=0.045, sharp=False, rim=0.06, facet=True),
                 broken(ch.buffer(-0.1, join_style=2), [(-0.1, 0.12), (0.14, 0.18), (0.12, -0.1), (-0.12, -0.16)], 0.04, gap=0.05, rim=0.8, core=0.4, two=False, seed=42 + s, ground=False).move(0, 0, 0.1))
        return f.turn(y=90 * s).move(s * x, 0, 0)
    straps = [plate(box(-H - 0.075, -Z - 0.075, H + 0.075, Z + 0.075).difference(box(-H + 0.02, -Z + 0.02, H - 0.02, Z - 0.02)), 0.055, "zelazo", bevel=0.025, sharp=False, rim=0.035).turn(z=90).turn(y=90).move(x, 0, 0) for x in (-0.27, 0.27)]
    return join(
        haft(0.095, (-0.36, 0.42, "skora"), (0.42, 0.62, "drzewce"), (0.62, 1.2, "skora"), (1.2, 2.6, "drzewce")),
        cage(0.17, 0.4).move(0, -0.32, 0), collars(0.1, (0.42, 0.62, 1.2)),
        tail([v3(0, 1.5, 0), v3(0, 2.72, 0)], [0.105, 0.125], 9), thorns(4, 2.5, 0.11, 0.34, 0.055, 40, 0.6, 45),
        join(face, face.copy().turn(y=180), lid, lid.copy().turn(x=180), cap(1, 0.68, 1.0), cap(-1, 0.68, 0.94), *straps,
             *[mirror(tine(0.075, 0.24, 14).turn(x=90).move(x, 0, Z + 0.05), "z") for x in (-0.27, 0.27)]).move(0, y, 0),
        tine(0.12, 0.3, 15).move(-0.27, y + H, 0), tine(0.1, 0.24, 16).move(0.27, y + H, 0),
    )


def spear2h():
    b = poly([(0.06, 0), (0.12, 0.16), (0.3, 0.02), (0.25, 0.32), (0.17, 0.4), (0.2, 0.62), (0.13, 0.72), (0.13, 0.9), (0, 1.4), (-0.07, 1.06), (-0.14, 0.86), (-0.12, 0.7), (-0.2, 0.54), (-0.15, 0.42),
              (-0.24, 0.3), (-0.3, 0.02), (-0.12, 0.16), (-0.06, 0)])
    return join(
        haft(0.082, (-1.4, -0.44, "drzewce"), (-0.44, 0.44, "skora"), (0.44, 0.62, "drzewce"), (0.62, 1.16, "skora"), (1.16, 2.7, "drzewce")),
        dart(0.115, 0.5, "zar").move(0, -1.25, 0), collars(0.088, (-0.44, 0.44, 0.62, 1.16, -0.84), 0.06),
        tail([v3(0, 2.0, 0), v3(0, 2.76, 0)], [0.088, 0.12], 6), thorns(3, 2.02, 0.08, 0.24, 0.036, 32, 0.4), 
        broken(b, [(0, 0.12), (0.2, 0.18), (-0.2, 0.18), (0.08, 0.42), (-0.08, 0.5), (0.09, 0.72), (-0.04, 0.88), (0.02, 1.2)], 0.08, gap=0.022, seed=50).move(0, 2.7, 0),
        thorns(2, 2.74, 0.1, 0.3, 0.05, 40, 0.5, 90),
    )


def staff():
    # three angular iron prongs of unlike length close on a burning splinter
    prong = lambda k: sweep([v3(0.08, 2.5, 0), v3(0.32, 2.64, 0), v3(0.4, 2.88, 0), v3(0.31, 3.12, 0), v3(0.42, 3.32 + k, 0)], [0.075, 0.085, 0.075, 0.055, 0], "zelazo", sides=5, smooth=False, up=(0, 0, 1), e=0.6)
    knots = []
    for i, (y, a, s) in enumerate(((-1.0, 20, 1), (0.9, 200, 1), (1.42, 70, 1), (1.94, 310, 1))):
        knots += [hexcollar(0.098, 0.12, "kuta").turn(x=9, z=-8).move(0, y, 0), claw(0.26, 0.05, 0.5).turn(z=-34).move(0.08, y, 0).turn(y=a)]
    return join(
        haft(0.09, (-1.75, -0.6, "zuzel"), (-0.6, 0.6, "skora"), (0.6, 2.5, "zuzel")), collars(0.095, (-0.6, 0.6)), *knots,
        cage(0.13, 0.36, 3).move(0, -1.68, 0),
        tail([v3(0, 2.1, 0), v3(0, 2.56, 0)], [0.1, 0.135], 4),
        *[prong(k).turn(y=a) for k, a in ((0.22, 10), (0.0, 130), (0.1, 250))], *[claw(0.22, 0.045, 0.6).turn(z=-70).move(0.37, 2.8, 0).turn(y=a) for a in (10, 130, 250)],
        crystal(0.17, 1.05, "zar", at=(0, 2.98, 0), sides=6, cut=0.62, top=0.7, base=0.4),
        *[tine(0.12, 0.62 + 0.1 * i, 17 + i).turn(z=-9).move(0.13, 2.56, 0).turn(y=a) for i, a in enumerate((70, 190, 310))],
    )


def runestaff():
    # a scorpion's pincers: two tails of lames curl round a black splinter with a burning heart
    a = curve([(0.07, 2.5, 0), (0.36, 2.62, 0), (0.52, 2.88, 0), (0.5, 3.14, 0), (0.4, 3.32, 0)], 11)
    b = curve([(-0.07, 2.5, 0), (-0.38, 2.66, 0), (-0.53, 3.0, 0), (-0.46, 3.36, 0), (-0.3, 3.56, 0)], 11)
    s = poly([(0, -0.06), (0.1, 0.1), (0.15, 0.36), (0.1, 0.44), (0.13, 0.62), (0, 1.1), (-0.06, 0.8), (-0.12, 0.66), (-0.1, 0.46), (-0.16, 0.34), (-0.1, 0.1)])
    return join(
        haft(0.088, (-1.7, -0.6, "drzewce"), (-0.6, 0.6, "skora"), (0.6, 2.5, "drzewce")), collars(0.095, (-0.6, 0.6)),
        # iron ivy: a flat bar wound up the haft, embers under it
        *[sweep(spiral(p, q, 0.094, n, int(n * 8)), 0.034, "zar", sides=4) for p, q, n in ((-1.5, -0.68, 2.0), (0.68, 2.3, 4.0))],
        dart(0.12, 0.5, "zar").move(0, -1.6, 0),
        tail([v3(0, 2.16, 0), v3(0, 2.5, 0)], [0.1, 0.13], 3),
        plate(poly([(-0.17, 2.44), (0.17, 2.44), (0.2, 2.6), (0.08, 2.72), (-0.08, 2.72), (-0.2, 2.6)]), 0.15, "kuta", bevel=0.06, sharp=False, rim=0.07, facet=True),
        tail(a, lambda t: 0.105 - 0.035 * t, 8, tip=0.26, spines=0.15, back=lambda p: (p[0], p[1] - 3.05, 0)),
        tail(b, lambda t: 0.11 - 0.035 * t, 9, tip=0.28, spines=0.15, back=lambda p: (p[0], p[1] - 3.05, 0)),
        broken(s, [(0.02, 0.06), (0.09, 0.3), (-0.09, 0.3), (0.06, 0.6), (-0.05, 0.62), (0, 0.9)], 0.1, gap=0.034, rim=0.5, seed=60).scale(1.25, 1, 1.2).move(0, 2.72, 0),
    )


def holystaff():
    # the black sun looks forwards (+X): built facing +Z, then turned
    ray = poly([(-0.085, 0.24), (0.085, 0.24), (0.1, 0.36), (0.02, 0.72), (-0.075, 0.42)])
    ray2 = poly([(-0.06, 0.26), (0.06, 0.26), (0.055, 0.36), (0.0, 0.5), (-0.045, 0.38)])
    one = join(plate(ray, 0.03, "zar", bevel=0.026), flake(ray.buffer(-0.022, join_style=2), 0.03, 0.062, "czern", seed=1))
    sun = join(
        ring(one, 8, axis="z"), ring(plate(ray2, 0.045, "zelazo", bevel=0.03), 8, axis="z", start=22.5),
        turned([(0.3, -0.05), (0.33, 0), (0.3, 0.05), (0.25, 0.09), (0.21, 0.05), (0.21, -0.05), (0.25, -0.09), (0.3, -0.0501)], "zelazo", sides=16, smooth=False, e=0.6).turn(x=90),
        torus(0.215, 0.06, "zar", axis="z", n=16, sides=5),
        ball(0.19, "czern", sides=12, rings=8),
    )
    y = 3.12
    return join(
        haft(0.086, (-1.75, -0.6, "drzewce"), (-0.6, 0.6, "skora"), (0.6, 2.4, "drzewce")), collars(0.092, (-0.6, 0.6, 1.0, 1.4, 1.8, -1.0, -1.4)),
        dart(0.13, 0.46).move(0, -1.62, 0), crystal(0.07, 0.2, "zar", at=(0, -1.7, 0.09), sides=5), crystal(0.07, 0.2, "zar", at=(0, -1.7, -0.09), sides=5),
        tail([v3(0, 2.1, 0), v3(0, 2.62, 0)], [0.1, 0.13], 4), thorns(4, 2.2, 0.09, 0.26, 0.042, 36, 0.5),
        # iron ribs carry the disc
        mirror(sweep([v3(0, 2.58, 0.05), v3(0, 2.7, 0.24), v3(0, 2.92, 0.33), v3(0, 3.1, 0.37)], [0.075, 0.07, 0.055, 0.02], "zelazo", sides=5, smooth=False, e=0.6), "z"),
        sun.turn(y=90).move(0, y, 0),
    )


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    "shortbow": curve([(0, 0.3), (0.16, 0.58), (0.2, 0.9), (0.02, 1.2), (-0.26, 1.4), (-0.42, 1.56)], 15),
    "bow": [v3(*p, 0) for p in ((0, 0.3), (0.13, 0.56), (0.28, 0.82), (0.17, 1.08), (0.05, 1.34), (-0.18, 1.52), (-0.42, 1.68), (-0.47, 1.86), (-0.55, 2.02))],
    "longbow": curve([(0, 0.3), (0.1, 0.8), (0.1, 1.3), (-0.06, 1.8), (-0.34, 2.24), (-0.58, 2.52)], 17),
}


def slab(P, w, teeth=(), depth=0.06, side=1):
    """A blade that follows the limb P (half widths w); teeth = shares where the outer rim breaks into a notch."""
    n = len(P)
    a, b = [], []
    for i, p in enumerate(P):
        d = unit(P[min(n - 1, i + 1)] - P[max(0, i - 1)])
        q = np.array([d[1], -d[0]])
        h = w[i] if isinstance(w, (list, tuple)) else w(i / (n - 1))
        a.append(tuple(p[:2] + q * h * (1.0 if side > 0 else 1)))
        b.append(tuple(p[:2] - q * h))
        if i in teeth:
            a.append(tuple(p[:2] + q * (h + depth) + d[:2] * 0.07))
            a.append(tuple(p[:2] + q * (h - 0.015) + d[:2] * 0.085))
    return poly(a + b[::-1])


def shortbow():
    P = LIMBS["shortbow"]
    b = slab(P[2:13], [0.075, 0.1, 0.115, 0.12, 0.11, 0.1, 0.09, 0.085, 0.08, 0.075, 0.07], teeth=(2, 4, 7), depth=0.07)
    one = join(
        tail([v3(0, 0.3, 0), P[2], P[3]], [0.12, 0.1], 3),
        broken(b, zigzag(P[2:13], 0.03, 6), 0.085, gap=0.024, rim=0.6, seed=70),
        hexcollar(0.075, 0.12).point(P[13] - P[11], P[12]),
        # great glowing sickles
        sweep(curve([P[12], (-0.42, 1.6, 0), (-0.36, 1.72, 0), (-0.18, 1.74, 0), (-0.04, 1.6, 0), (0.0, 1.46, 0)], 10), [0.062, 0.075, 0.08, 0.075, 0.06, 0.04, 0], "zar", sides=5, smooth=False, e=0.6),
        claw(0.24, 0.05, 0.4).turn(z=60).move(-0.42, 1.52, 0), claw(0.26, 0.05, 0.5).turn(z=-60).move(0.09, 0.42, 0),
    )
    s = -0.44
    return join(grip(-0.32, 0.32, 0.102), mirror(one, "y"), collars(0.104, (0.31, -0.31)), strand([(s, -1.52, 0), (s, 1.52, 0)], 0.014, "ciecwa"))


def bow():
    P = LIMBS["bow"]
    joint = lambda i, r: hexcollar(r, 0.15, "zelazo").point(P[i + 1] - P[i - 1], P[i])
    bar = lambda a, b, r0, r1, m="kuta": sweep([a, b], [r0, r1], m, sides=4, phase=45, smooth=False, up=(0, 0, 1), flat=0.8, e=0.55)
    # splinters stand on every bend, embers at the tips
    one = join(
        bar(v3(0, 0.28, 0), P[2], 0.105, 0.1), bar(P[2], P[4], 0.1, 0.085), bar(P[4], P[6], 0.088, 0.075), bar(P[6], P[8] , 0.072, 0.05),
        *[sweep([a + (b - a) * 0.25, a + (b - a) * 0.75], 0.02, "zar", sides=4).move(0, 0, z) for a, b, z in ((P[0], P[2], 0.066), (P[0], P[2], -0.066), (P[2], P[4], 0.06), (P[2], P[4], -0.06), (P[4], P[6], 0.052), (P[4], P[6], -0.052))],
        joint(2, 0.105), joint(4, 0.09), joint(6, 0.078),
        tine(0.075, 0.42, 22).turn(z=-62).move(*(P[2] + v3(0.02, 0, 0))), tine(0.055, 0.28, 23).turn(z=-20).move(*(P[2] + v3(0.03, 0.03, 0))),
        tine(0.06, 0.26, 23).turn(z=70).move(*P[4]),
        # the tip: a fork of three glowing points
        tine(0.066, 0.46, 24, 5, "zar").turn(z=-52).move(*P[6]), tine(0.055, 0.34, 25, 5, "zar").turn(z=-16).move(*P[7]), tine(0.05, 0.22, 26, 5, "zar").turn(z=26).move(*P[8]),
    )
    s = -0.555
    return join(grip(-0.32, 0.32, 0.1), mirror(one, "y"), collars(0.104, (0.31, -0.31), 0.1), strand([(s, -2.0, 0), (s, 2.0, 0)], 0.012, "ciecwa"))


def longbow():
    P = LIMBS["longbow"]
    feather = poly([(-0.03, 0), (0.055, 0.0), (0.15, 0.2), (0.1, 0.25), (0.115, 0.38), (0.0, 0.66), (-0.05, 0.3)])
    leaf_ = join(plate(affinity.translate(feather, 0.014, -0.012), 0.012, "zar", bevel=0.02), flake(feather, 0.03, 0.05, "czern", outer=feather.exterior, seed=2))

    def put(i, s, lean):
        d = unit(P[i + 1] - P[i - 1])
        a = math.degrees(math.atan2(-d[0], d[1]))
        return lambda c: c.scale(s).turn(z=a - lean).move(*(P[i] + v3(d[1], -d[0], 0) * 0.03))
    one = join(
        sweep(P, lambda t: 0.096 - 0.054 * t, "drzewce", sides=7, flat=0.85, up=(0, 0, 1)),
        # black blades overlap along the back like the lames of a wing
        copies(leaf_, [put(i, s, l) for i, s, l in ((2, 1.05, 34), (4, 1.0, 32), (6, 0.95, 30), (8, 0.9, 28), (10, 0.84, 26), (12, 0.75, 24))]),
        *[hexcollar(0.098 - 0.0035 * i, 0.06).point(P[i + 1] - P[i - 1], P[i]) for i in (2, 6, 10, 14)],
        sweep([P[14], P[16], P[16] + v3(-0.02, 0.14, 0)], [0.054, 0.06, 0], "zar", sides=5, smooth=False, e=0.6), claw(0.2, 0.042, 0.4).turn(z=-50).move(-0.52, 2.44, 0),
    )
    s = -0.585
    return join(grip(-0.32, 0.32, 0.1), mirror(one, "y"), collars(0.104, (0.31, -0.31)), mirror(claw(0.34, 0.06, 0.6).turn(z=-46).move(0.06, 0.4, 0), "y"),
                strand([(s, -2.46, 0), (s, 2.46, 0)], 0.012, "ciecwa"))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

def across(m):
    """A piece drawn in XY as (across, forwards) laid flat, its face up (+X)."""
    return m.turn(y=90)


def stock(pts, w, mat, bevel=0.035):
    """A body cut from its side view (X up, Y forwards), +-w wide."""
    return plate(poly(pts), w, mat, bevel=bevel, sharp=False, rim=w - bevel * 0.7, facet=True)


def cheek(pts, seeds, w, seed, h=0.04):
    """Knapped plates on both cheeks of a stock."""
    a = broken(poly(pts), seeds, h, gap=0.02, rim=0.7, core=0.3, two=False, seed=seed, ground=False).move(0, 0, w)
    return join(a, a.copy().scale(1, 1, -1))


def comb(w, l, y, x, tilt, seed):
    """Knapped plates on the top of a butt, seen by whoever carries it."""
    b = poly([(-w, 0), (w, 0), (w * 1.05, -l), (-w * 1.05, -l)])
    m = broken(b, [(-w * 0.4, -l * 0.15), (w * 0.5, -l * 0.35), (-w * 0.45, -l * 0.6), (w * 0.3, -l * 0.85)], 0.035, gap=0.03, rim=0.7, core=0.35, two=False, seed=seed, ground=False)
    return across(m).turn(z=tilt).move(x, y, 0)


def trigger(y, x=-0.12, s=1.0):
    return join(sweep([v3(x, y, 0), v3(x - 0.13 * s, y + 0.03, 0), v3(x - 0.14 * s, y + 0.18 * s, 0), v3(x, y + 0.26 * s, 0)], 0.022, "zelazo", sides=4, smooth=False),
                claw(0.13, 0.024, 0.4).turn(z=80).move(x, y + 0.14 * s, 0))


def bolt(y, l, x):
    return join(sweep([v3(x, y, 0), v3(x, y + l, 0)], 0.022, "drzewce", sides=5), tine(0.05, 0.24, 27, 4, "zar").move(x, y + l - 0.03, 0))


def crossbow():
    # wide wings of black steel, their lower edge torn and glowing
    w = [(0.06, 1.46), (0.26, 1.5), (0.52, 1.44), (0.8, 1.26), (1.0, 0.98), (1.06, 0.68), (0.97, 0.78), (0.9, 0.9), (0.84, 0.84), (0.76, 1.02), (0.68, 0.98), (0.58, 1.14), (0.48, 1.08), (0.36, 1.2), (0.06, 1.22)]
    wing = broken(poly(w), [(0.18, 1.34), (0.4, 1.36), (0.6, 1.28), (0.76, 1.14), (0.9, 0.98), (1.0, 0.8)], 0.06, gap=0.024, glow=poly([(x, y - (0.03 if i > 5 else 0)) for i, (x, y) in enumerate(w)]), seed=80)
    return join(
        sweep(line((-0.02, -0.26, 0), (-0.02, 0.28, 0), 2), 0.1, "skora", sides=10),
        stock([(0.07, -0.22), (0.06, -0.38), (0.02, -0.68), (-0.3, -0.68), (-0.24, -0.42), (-0.13, -0.22)], 0.1, "drzewce"),
        cheek([(0.02, -0.3), (0.0, -0.58), (-0.24, -0.58), (-0.18, -0.4), (-0.1, -0.3)], [(-0.04, -0.37), (-0.06, -0.52), (-0.18, -0.5)], 0.095, 81),
        comb(0.075, 0.33, -0.29, 0.058, -6, 86),
        stock([(0.05, -0.64), (0.05, -0.74), (-0.34, -0.74), (-0.32, -0.64)], 0.125, "zelazo", 0.03),
        stock([(0.06, 0.24), (0.08, 0.36), (0.08, 1.3), (-0.07, 1.3), (-0.14, 1.0), (-0.12, 0.7), (-0.16, 0.4), (-0.12, 0.24)], 0.09, "kuta"),
        cheek([(0.05, 0.4), (0.05, 1.1), (-0.04, 1.12), (-0.09, 0.9), (-0.08, 0.68), (-0.11, 0.44)], [(-0.02, 0.5), (-0.02, 0.76), (0.0, 1.0)], 0.085, 82, 0.03),
        copies(plate(box(-0.022, 0.3, 0.022, 1.5), 0.03, "zelazo", bevel=0.012, sharp=False), [dict(turn=(0, 90, 0), move=(0.1, 0, z)) for z in (0.055, -0.055)]),
        stock([(0.12, 1.14), (0.13, 1.4), (0.05, 1.5), (-0.1, 1.46), (-0.14, 1.2)], 0.13, "zelazo", 0.04),
        across(mirror(wing)).move(0.02, 0, 0), mirror(hexcollar(0.075, 0.1).turn(x=66).move(0.02, 1.36, 0.3), "z"),
        mirror(claw(0.26, 0.05, 0.9, "zar").turn(y=-90).turn(x=36).move(0.02, 0.98, 1.0), "z"),
        mirror(claw(0.3, 0.05, 0.5).turn(y=-90).turn(x=14).move(0.04, 1.42, 0.08), "z"),
        strand([(0.07, 0.8, 1.0), (0.14, 0.5, 0.0), (0.07, 0.8, -1.0)], 0.014, "ciecwa"), turned([(0.055, -0.07), (0.055, 0.07)], "zelazo", axis=(0, 0, 1), at=(0.11, 0.47, 0), sides=6, smooth=False),
        bolt(0.5, 0.9, 0.15), trigger(0.3),
    )


def heavycrossbow():
    # a wagon spring: straight forged leaves, each shorter one riveted under the last
    leaf_ = lambda n, y: tooth([(0, 1.5 - y), (0.42, 1.44 - y), (0.8, 1.2 - y), (1.08, 0.82 - y)][:n], [0.17, 0.17, 0.15, 0.1][:n])
    half = join(plate(leaf_(4, 0), 0.055, "kuta", bevel=0.03, sharp=False, rim=0.03, facet=True), plate(leaf_(3, 0.15), 0.05, "zelazo", bevel=0.03, sharp=False, rim=0.03, facet=True),
                plate(leaf_(2, 0.29), 0.05, "kuta", bevel=0.03, sharp=False, rim=0.03, facet=True),
                plate(tooth([(0.05, 1.42), (0.42, 1.36), (0.76, 1.13)], 0.05), 0.058, "zar", bevel=0.0))
    crank = [v3(-0.02, 0.66, 0.2), v3(-0.02, 0.66, 0.42), v3(-0.22, 0.56, 0.43), v3(-0.22, 0.56, 0.62)]
    return join(
        sweep(line((-0.02, -0.27, 0), (-0.02, 0.3, 0), 2), 0.106, "skora", sides=10),
        stock([(0.07, -0.22), (0.05, -0.46), (0.02, -0.8), (-0.38, -0.8), (-0.3, -0.5), (-0.14, -0.22)], 0.12, "drzewce"),
        cheek([(0.02, -0.3), (-0.02, -0.7), (-0.31, -0.7), (-0.24, -0.48), (-0.1, -0.3)], [(-0.04, -0.4), (-0.06, -0.62), (-0.22, -0.62), (-0.17, -0.44)], 0.115, 84),
        comb(0.095, 0.42, -0.3, 0.054, -5, 87),
        stock([(0.06, -0.74), (0.05, -0.88), (-0.43, -0.88), (-0.41, -0.74)], 0.15, "zelazo", 0.03),
        stock([(0.08, 0.26), (0.11, 0.4), (0.11, 1.6), (-0.1, 1.6), (-0.18, 1.2), (-0.15, 0.9), (-0.2, 0.44), (-0.15, 0.26)], 0.125, "kuta"),
        cheek([(0.07, 0.98), (0.07, 1.24), (-0.1, 1.24), (-0.1, 0.98)], [(-0.02, 1.05), (0.0, 1.18)], 0.12, 85, 0.035),
        copies(plate(box(-0.03, 0.36, 0.03, 1.8), 0.04, "zelazo", bevel=0.015, sharp=False), [dict(turn=(0, 90, 0), move=(0.14, 0, z)) for z in (0.07, -0.07)]),
        stock([(0.13, 0.44), (0.16, 0.56), (0.16, 0.8), (0.12, 0.9), (-0.22, 0.9), (-0.24, 0.44)], 0.165, "zelazo", 0.04),
        stock([(0.15, 1.3), (0.17, 1.62), (0.08, 1.78), (-0.14, 1.72), (-0.18, 1.34)], 0.17, "zelazo", 0.05),
        across(mirror(half)).move(0.02, 0, 0),
        mirror(join(hexcollar(0.095, 0.1).turn(x=66).move(0.02, 1.36, 0.46), hexcollar(0.09, 0.1).turn(x=48).move(0.02, 1.1, 0.86)), "z"),
        # its ends: iron claws gripping the string
        mirror(join(claw(0.34, 0.075, 0.7, "zelazo").turn(y=-90).turn(x=150).move(0.02, 0.92, 1.04), claw(0.24, 0.06, 0.6, "zelazo", tip="zar").turn(y=-90).turn(x=52).move(0.02, 0.9, 1.06)), "z"),
        mirror(tine(0.07, 0.3, 28).turn(x=12).move(0.04, 1.66, 0.12), "z"),
        strand([(0.08, 0.84, 1.08), (0.18, 0.7, 0.0), (0.08, 0.84, -1.08)], 0.02, "ciecwa"),
        # a windlass drum on top, embers between its rings
        turned([(0.095, -0.2), (0.095, 0.2)], "zar", axis=(0, 0, 1), at=(0.21, 0.5, 0), sides=8),
        copies(turned([(0.09, -0.04), (0.125, -0.035), (0.125, 0.035), (0.09, 0.04)], "zelazo", axis=(0, 0, 1), sides=8, smooth=False), [dict(move=(0.21, 0.5, z)) for z in (-0.18, -0.06, 0.06, 0.18)]),
        turned([(0.15, 0.0), (0.15, 0.05), (0.08, 0.06), (0.08, 0.1), (0, 0.11)], "kuta", axis=(0, 0, 1), at=(-0.02, 0.66, 0.16), sides=8, smooth=False),
        sweep(crank, 0.034, "zelazo", sides=5, smooth=False), sweep([crank[3] - v3(0, 0, 0.12), crank[3] + v3(0, 0, 0.06)], 0.055, "lama", sides=6),
        bolt(0.72, 1.1, 0.2), trigger(0.32, -0.16, 1.15),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def shield():
    half = [(0, 0.98), (0.3, 0.78), (0.62, 0.7), (0.76, 0.78), (0.74, 0.3), (0.7, -0.04), (0.52, -0.46), (0.26, -0.78), (0, -0.96)]
    out = poly(half + [(-x, y) for x, y in half[-2:0:-1]])
    rnd = random.Random(5)
    seeds = [(0.3, 0.55), (0.55, 0.52), (0.52, 0.2), (0.32, 0.22), (0.5, -0.12), (0.3, -0.12), (0.34, -0.42), (0.18, -0.6)]
    seeds = [(x + rnd.uniform(-0.05, 0.05), y + rnd.uniform(-0.05, 0.05)) for x, y in seeds] + [(-x + rnd.uniform(-0.05, 0.05), y + rnd.uniform(-0.05, 0.05)) for x, y in seeds] + [(0, 0.7), (0.02, 0.3), (-0.02, -0.15), (0, -0.7)]
    lift = lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + np.where(V[:, 2] > 0.004, 0.1 * np.maximum(0, 1 - np.abs(V[:, 0]) / 0.8), 0)], 1)
    field_ = join(plate(out, 0.03, "hebel", bevel=0, strips=2), broken(out.buffer(-0.06, join_style=2), seeds, 0.075, gap=0.026, rim=0.75, core=0.3, two=False, mat="glaz", seed=90, ground=False).move(0, 0, 0.028)).warp(lift)
    # three black arrowheads down the middle, one under the other
    chev = poly([(0, -0.34), (0.1, -0.08), (0.24, 0.12), (0.2, 0.2), (0.07, 0.1), (0, 0.24), (-0.07, 0.1), (-0.2, 0.2), (-0.24, 0.12), (-0.1, -0.08)])
    arrow = broken(chev, [(0.12, 0.02), (-0.12, 0.02)], 0.1, gap=0.02, rim=0.5, core=0.25, two=False, seed=91, glow=chev.buffer(0.028, join_style=2))
    arrows = [arrow.copy(twin=i > 0).scale(s, s, 1).move(0, y, 0.17) for i, (y, s) in enumerate(((0.44, 1.0), (0.08, 0.92), (-0.28, 0.8)))]
    side = [v3(x, y, 0.05) for x, y in ((0.74, 0.76), (0.75, 0.3), (0.7, -0.06), (0.53, -0.46), (0.28, -0.76), (0.04, -0.95))]
    top = [v3(x, y, 0.05) for x, y in ((0.7, 0.74), (0.56, 0.7), (0.3, 0.78), (0.02, 0.97))]

    def lie(V):
        V[:, 2] = np.maximum(V[:, 2], -0.03)
        return V
    rim = join(
        tail(side, [0.095, 0.09, 0.085], 13, sides=6, spines=0.17, back=(1, -0.35, 0)), tail(top, 0.075, 6, sides=6),
        tail(curve([(0.7, 0.72, 0.05), (0.88, 0.84, 0.07), (0.92, 1.0, 0.09)], 5), [0.11, 0.08], 3, sides=6, tip=0.22, tipmat="kuta"),
    ).warp(lie)
    return join(field_, *arrows, mirror(rim),
                plate(poly([(0, 1.14), (0.09, 0.96), (0.06, 0.8), (0, 0.72), (-0.06, 0.8), (-0.09, 0.96)]), 0.15, "czern", bevel=0.06, back=False, facet=True),
                hexcollar(0.13, 0.13).move(0, -0.94, 0.06).warp(lie), tail([v3(0, -0.9, 0.06), v3(0, -1.0, 0.07), v3(0.03, -1.08, 0.08)], [0.11, 0.095], 2, tip=0.2).warp(lie)).turn(y=90)


def quiver():
    k = 0.8
    rad = lambda y: 0.16 + 0.18 * ((min(0.62, max(-1.1, y)) + 1.1) / 1.72) ** 0.85
    body = sweep(line((0, -1.08, 0), (0, 0.62, 0), 6), lambda t: rad(-1.08 + 1.7 * t) - 0.012, "zar", sides=12, flat=k, up=(1, 0, 0), caps=(True, False))

    def wrap(m, off, flare):
        """Drawn on the XY plane, laid round the +Z half; what hangs below the plate's own y = 0 stands off by `flare`."""
        def f(V):
            r = np.array([rad(y) for y in V[:, 1]]) + off + V[:, 2]
            a = V[:, 0]
            return np.stack([np.sin(a) * r * k, V[:, 1], np.cos(a) * r], 1)
        return m.warp(f)
    rows = []
    ys = (-0.9, -0.64, -0.38, -0.12, 0.14)
    for i, y in enumerate((*ys, 0.4)):
        # a chevron half way round (X = angle in radians): hem to a point in front, its ends drawn up to the flanks
        c = poly([(-1.57, 0.16), (-0.95, 0.05), (-0.45, -0.09), (0, -0.3), (0.45, -0.09), (0.95, 0.05), (1.57, 0.16), (1.57, 0.34), (0.95, 0.25), (0.45, 0.13), (0, -0.05), (-0.45, 0.13), (-0.95, 0.25), (-1.57, 0.34)])
        if i == len(ys):  # the last goes under the mouth
            c = c.intersection(box(-2, -1, 2, 0.13))
        m = plate(c, 0.03, "luski", bevel=0.03, edge="lama", sharp=False, rim=0.018, strips=8, back=False)
        m.UV = [[(u * 0.3, v) for u, v in q] for q in m.UV]  # drawn in radians, painted in studs
        m.V[:, 2] += 0.012 + 0.085 * np.clip((0.2 - 0.42 * np.minimum(1, np.abs(1 - np.abs(m.V[:, 0]) / 1.57)) + 0.16 - m.V[:, 1]) / 0.25, 0, 1.0) + 0.03 * np.maximum(0, 1 - np.abs(m.V[:, 0]) / 0.5)  # the hem stands off
        m.move(0, y, 0)
        a = wrap(m, 0.0, 0)
        rows += [a, a.copy().scale(1, 1, -1)]
        # rivet and a black splinter on the ridge
        s = tine(0.05, 0.26, 30, 4).turn(x=150).move(0, y - 0.06, rad(y - 0.1) + 0.06)
        rows.append(mirror(s, "z"))
    arrow = join(sweep(line((0, 0.35, 0), (0, 1.0, 0), 2), 0.02, "drzewce", sides=5), spike(0.028, 0.12, "czern", sides=4).move(0, 1.1, 0),
                 ring(plate(poly([(0.0, 0.72), (0.075, 0.8), (0.095, 1.0), (0.055, 1.02), (0.07, 1.13), (0.0, 1.17)]), 0.01, "lotka", bevel=0.012), 3))
    spots = [(0, 0, 0.04), (0.13, 0.09, -0.04), (-0.13, 0.1, 0.0), (0.12, -0.13, 0.02), (-0.12, -0.12, -0.05), (0.01, 0.21, -0.03), (0.0, -0.22, 0.0)]
    # the mouth: a forged hexagon with a broken crown
    lip = turned([(0.33, 0), (0.4, 0.03), (0.385, 0.15), (0.42, 0.2), (0.36, 0.22), (0.3, 0.1)], "kuta", at=(0, 0.48, 0), sides=10, smooth=False, e=0.6).scale(k, 1, 1)
    crown = [plate(poly([(-0.09, 0), (0.09, 0), (0.06, 0.08), (0.02, h), (-0.05, 0.07)]), 0.03, "zelazo", bevel=0.02).turn(x=12).move(0, 0.63, 0.375).turn(y=a).scale(k, 1, 1) for a, h in
             ((0, 0.24), (36, 0.15), (-36, 0.18), (72, 0.13), (-72, 0.12), (180, 0.24), (144, 0.15), (216, 0.18), (108, 0.12), (252, 0.13))]
    foot = join(tine(0.17, 0.3, 32, 6).turn(x=180).scale(k, 1, 1).move(0, -1.02, 0), ring(claw(0.26, 0.05, 0.3).turn(z=-165).move(0.15, -0.96, 0), 4, start=45),
                turned([(0.17, 0), (0.215, 0.02), (0.215, 0.08), (0.17, 0.1)], "zelazo", at=(0, -1.06, 0), sides=8, smooth=False).scale(k, 1, 1))
    return join(
        body, *rows, lip, *crown, foot, plate(disc(0.32, 10), 0.01, "hebel", bevel=0).turn(x=90).scale(k, 1, 1).move(0, 0.58, 0),
        eye(0.07, 0.11, 0.04, 0.385).move(0, 0.57, 0),
        copies(arrow, [lambda c, x=x, z=z, h=h: c.turn(x=z * 32, z=-x * 24).move(x * 0.95, h, z * 1.15) for x, z, h in spots]),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    board_ = plate(box(-W, -H, W, H), 0.03, "kuta", bevel=0.015, sharp=False, rim=0.02)
    f = D + 0.03
    inner = box(-W + 0.05, -H + 0.05, W - 0.05, H - 0.05)
    seeds = [(-0.31, 0.3), (-0.12, 0.46), (0.1, 0.33), (0.33, 0.42), (-0.2, 0.1), (0.24, 0.16), (-0.36, -0.08), (0.34, -0.1), (-0.17, -0.26), (0.12, -0.24), (-0.32, -0.44), (0.0, -0.47), (0.27, -0.38)]
    front = broken(inner, seeds, 0.04, gap=0.018, rim=0.75, core=0.35, two=False, mat="glaz", seed=95, ground=False)
    corner = plate(poly([(W + 0.014, H + 0.014), (W - 0.24, H + 0.014), (W - 0.18, H - 0.07), (W - 0.09, H - 0.09), (W - 0.07, H - 0.18), (W + 0.014, H - 0.24)]), 0.03, "zelazo", bevel=0.018, sharp=False, rim=0.012, facet=True)
    needle = poly([(0, 0.4), (0.03, 0.28), (0.018, 0.2), (0.06, 0.15), (0, 0.1), (-0.06, 0.15), (-0.018, 0.2), (-0.03, 0.28)])
    needle2 = poly([(0, 0.44), (0.03, 0.26), (0.018, 0.2), (0.06, 0.15), (0, 0.1), (-0.06, 0.15), (-0.018, 0.2), (-0.03, 0.26)])
    hook = plate(poly([(0.13, -0.12), (0.2, 0.0), (0.13, 0.12), (0.29, 0.05), (0.24, 0.0), (0.29, -0.05)]), 0.022, "czern", bevel=0.018)
    emblem = join(
        plate(disc(0.165, 14, hole=0.115), 0.028, "zar", bevel=0.014), plate(disc(0.12, 12), 0.012, "czern", bevel=0),
        plate(poly([(0, 0.1), (0.035, 0), (0, -0.1), (-0.035, 0)]), 0.03, "zar", bevel=0.03),
        plate(needle, 0.032, "zar", bevel=0.02), plate(needle2, 0.032, "zar", bevel=0.02).turn(z=180), mirror(hook))
    clasp = tail(curve([(W + 0.02, 0, -f + 0.02), (W + 0.12, 0, -0.08), (W + 0.12, 0, 0.09), (W + 0.02, 0, f + 0.05), (W - 0.1, 0, f + 0.06)], 9), lambda t: 0.075 - 0.02 * t, 7, sides=6, tip=0.17, tipmat="zelazo")
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]),
        plate(box(-W + 0.03, -H + 0.03, W - 0.03, H - 0.03), D - 0.028, "kartki", bevel=0),
        front.move(0, 0, f), corner_all(corner, f + 0.03), emblem.move(0, 0.0, f + 0.05),
        sweep(line((-W, -H, 0), (-W, H, 0), 3), D + 0.03, "zuzel", sides=10, smooth=True),
        copies(turned([(D + 0.02, -0.05), (D + 0.06, -0.04), (D + 0.06, 0.04), (D + 0.02, 0.05)], "zelazo", sides=10, smooth=False, e=0.6), [dict(move=(-W, y, 0)) for y in (-0.46, -0.16, 0.16, 0.46)]),
        clasp,
    )


def corner_all(c, z):
    m = mirror(mirror(c, "x"), "y")
    return join(m.move(0, 0, z), m.copy().move(0, 0, -2 * z))


def orb():
    y, R = 0.06, 0.265
    # a crater: broken slabs lean on each other, the globe lies in it, two tails hold it
    slabs = []
    for i in range(9):
        a = 40 * i + (7 if i % 2 else -5)
        h = (0.36, 0.25, 0.31, 0.22, 0.34, 0.27, 0.3, 0.23, 0.29)[i]
        slabs.append(tine(0.105, 0.36, 40 + i % 3, 5, "glaz" if i % 3 else "czern").scale(1, h / 0.36, 1).turn(z=-16 - 5 * (i % 2)).move(0.2, -0.36, 0).turn(y=a))
    low = [tine(0.1, 0.22, 43 + i % 2, 5, "glaz").turn(z=-52).move(0.2, -0.36, 0).turn(y=30 + 45 * i) for i in range(8)]
    arm = lambda k: tail(curve([(0.24, -0.3, 0), (0.41, -0.12, 0), (0.44, 0.12, 0), (0.33, 0.33, 0), (0.18, 0.41, 0)], 10), lambda t: 0.078 - 0.022 * t, 8, sides=7, tip=0.13, tipmat="kuta", spines=0.1, back=lambda p: (p[0], p[1], 0)).turn(y=k)
    return join(
        ball(R, "kula", at=(0, y, 0), sides=18, rings=12),
        turned([(0, -0.4), (0.3, -0.4), (0.33, -0.34), (0.26, -0.26), (0.2, -0.16), (0.1, -0.14)], "zuzel", sides=9, smooth=False),
        *slabs, *low, arm(90), arm(-90),
    )


def relic():
    # a bundle of basalt columns with a fire between them, bound in iron and horned: built facing +Z, then turned
    def column(h, mat):
        m = turned([(0.057, 0), (0.06, h * 0.5), (0.055, h), (0, h + 0.012)], mat, sides=6, smooth=False, e=0.55)
        m.V[:, 1] += np.where(m.V[:, 1] > h * 0.9, -0.75 * m.V[:, 0], 0)  # cut aslant
        return m
    hs = (0.62, 0.78, 0.68, 0.84, 0.58, 0.8, 0.66, 0.74)
    cols = [column(h, "czern" if i % 2 else "glaz").move(0.158, -0.42, 0).turn(y=45 * i + 22.5) for i, h in enumerate(hs)]
    hoop = lambda y, h, r: turned([(0.17, -h / 2), (r, -h * 0.42), (r + 0.018, 0), (r, h * 0.42), (0.17, h / 2)], "zelazo", at=(0, y, 0), sides=8, phase=22.5, smooth=False, e=0.65)
    brace = plate(poly([(0, 0.27), (0.05, 0.12), (0.17, 0.17), (0.13, 0.05), (0.055, -0.02), (0.035, -0.16), (0.0, -0.36), (-0.035, -0.16), (-0.055, -0.02), (-0.13, 0.05), (-0.17, 0.17), (-0.05, 0.12)]), 0.045, "zelazo",
                  bevel=0.028, sharp=False, rim=0.015, back=False, facet=True).move(0, 0.03, 0.235)
    horn_ = tail(curve([(0.17, 0.12, 0.0), (0.33, 0.13, 0.0), (0.39, 0.28, 0.0), (0.3, 0.44, 0.0)], 9), lambda t: 0.078 - 0.028 * t, 7, sides=6, tip=0.13, tipmat="kuta", spines=0.09, back=lambda p: (p[0], p[1] - 0.25, 0))
    return join(
        turned([(0.165, 0), (0.165, 0.54), (0, 0.55)], "zar", at=(0, -0.42, 0), sides=8), *cols, tine(0.1, 0.42, 47, 6).move(0, 0.14, 0),
        hoop(-0.33, 0.1, 0.228), hoop(0.12, 0.09, 0.224), brace, brace.copy().turn(y=180), eye(0.04, 0.065, 0.025, 0.272).move(0, 0.09, 0),
        turned([(0, -0.02), (0.27, -0.02), (0.29, 0.03), (0.22, 0.08), (0.1, 0.08)], "zuzel", at=(0, -0.47, 0), sides=8, phase=22.5, smooth=False),
        ring(claw(0.19, 0.055, 0.9).turn(z=-118).move(0.22, -0.39, 0), 8, start=0), mirror(horn_),
    ).turn(y=90)


# ------------------------------------------------------------------------------------------------ ornaments of rarity

SPUR = [(0.13, 0), (0.17, 0.2), (0.09, 0.34), (0.2, 0.62), (0.34, 1.0), (0.04, 0.78), (-0.12, 0.46), (-0.17, 0.26), (-0.12, 0)]


def spur_(mat="czern"):
    """A splinter of black steel, its hollow edge glowing."""
    p = poly(SPUR)
    return join(plate(poly([(0.14, 0.02), (0.225, 0.2), (0.15, 0.34), (0.265, 0.62), (0.36, 1.03), (0.0, 0.5)]), 0.035, "zar", bevel=0), flake(p, 0.05, 0.12, mat, edge=0.03, outer=p.exterior, seed=4))


def noble_():
    """The splinter framed in pale gold: a straight, chisel-cut shard, black steel in it and a slit of ember in the steel."""
    rim = poly([(0.09, 0), (0.155, 0.4), (0.115, 0.5), (0.25, 1.0), (-0.1, 0.68), (-0.16, 0.3), (-0.08, 0)])
    steel = poly([(0.045, 0.06), (0.1, 0.42), (0.17, 0.85), (-0.055, 0.64), (-0.105, 0.3)])
    slit = poly([(0.02, 0.14), (0.045, 0.42), (0.09, 0.7), (-0.02, 0.42)])
    return join(plate(rim, 0.05, "zloto", bevel=0), flake(steel, 0.062, 0.085, "czern", seed=4), plate(slit, 0.095, "zar", bevel=0))


MOTIF = dict(spur=spur_, noble=noble_, trim="zelazo", gem="zar", glow="zar", cloth=None)
SPOTS = {
    "sword1h": dict(blade=[(0.86, -0.19, 0.19, 0.06), (1.72, -0.24, 0.24, 0.06), (2.44, -0.17, 0.17, 0.05), (3.0, 0, 0, 0.01)], guard=0.46, r=0.1, neck=0.33),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.33),
    "sword2h": dict(blade=[(1.62, -0.19, 0.19, 0.066), (2.6, -0.18, 0.18, 0.06), (3.62, -0.16, 0.16, 0.05), (4.2, 0, 0, 0.01)], guard=1.16, r=0.095, neck=0.96, guard_t=0.14),
    "axe1h": dict(socket=1.4, r=0.1, cheek=0.18), "mace1h": dict(socket=1.2, r=0.1), "flail1h": dict(socket=0.8, r=0.1, centre=FLAIL, R=0.4),
    "scepter": dict(socket=1.06, r=0.085), "wand": dict(socket=0.5, r=0.1, hands=0.42), "axe2h": dict(socket=2.36, r=0.1, hands=1.2, cheek=0.2),
    "hammer2h": dict(socket=2.55, r=0.1, hands=1.2, cheek=0.42), "spear2h": dict(socket=2.6, r=0.088, hands=1.15), "staff": dict(socket=2.5, r=0.1, hands=0.6),
    "runestaff": dict(socket=2.44, r=0.095, hands=0.6, wings=0, wing_y=2.12, wing_out=0.14), "holystaff": dict(socket=2.5, r=0.095, hands=0.6, wings=90, wing_y=2.42, wing_out=0.3),
    "shortbow": dict(limb=LIMBS["shortbow"], r=0.1, string=(-0.44, 1.56)), "bow": dict(limb=LIMBS["bow"], r=0.09, string=(-0.555, 2.0)),
    "longbow": dict(limb=LIMBS["longbow"], r=0.09, string=(-0.585, 2.5)),
    "crossbow": dict(front=1.48, tip=(0.02, 0.92, 1.0), top=0.14), "heavycrossbow": dict(front=1.75, tip=(0.02, 0.98, 1.06), top=0.18, side=0.165, butt=0.15),
    "quiver": dict(rim=0.57), "tome": dict(face=0.22), "orb": dict(rim=-0.3), "relic": dict(rim=-0.44, sink=0.85),
}
