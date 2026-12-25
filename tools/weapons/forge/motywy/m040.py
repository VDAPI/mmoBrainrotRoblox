"""Tier 40, the graves and witches of Duskwood: old pale bone, dark iron, runes of teal witch-fire, charms on cords."""
import math

from geo import *
from mats import *

TIER = 40
MATS = {
    "stal": metal("#5c6365", lo="#15191b", wear="#c4cfce", edge="#d5dfdd", hammer=0.5, rough=0.36),
    "zelazo": metal("#3c3835", lo="#0e0d0d", wear="#91897f", engrave=0.16, scale=0.8, hammer=0.7, rough=0.5),
    "runy": metal("#25312f", lo="#0d2b2a", wear="#5fd8c6", edge="#aeb9b7", engrave=0.8, scale=0.9, hammer=0.4, rough=0.42, metallic=0.4, rust="#2fc4ad", rust_amount=0.55),
    "srebro": metal("#d3dcda", lo="#56706e", wear="#ffffff", rough=0.22, hammer=0.15),
    "kosc": bone("#cdb78a", lo="#5b4529", wear="#f3e8c9", cracks=0.55),
    "skora": leather("#3b2a21", lo="#100b09", wear="#7d6350", wrap=0.12),
    "hebel": leather("#35281f", lo="#0f0b09", wear="#745c49"),
    "okladka": stone("#383330", lo="#141211", wear="#736a60", cracks=0.25, rough=0.7),
    "drewno": wood("#3d2e25", lo="#120d0a", wear="#79614e"),
    "ogien": gem("#1fc4ae", lo="#075a55", core="#bafff0", veins=0.7),
    "szmata": cloth("#1d4a46", lo="#0a1c1c", wear="#3f8a80", weave=0.3),
    "kartki": paper("#cdb98c", lo="#77603a"),
    "ciecwa": leather("#7f7059", lo="#3f3427", grain=0.1),
}


# ------------------------------------------------------------------------------------------------ parts

@shared
def fang(l, r, bend=0.4, mat="kosc"):
    """A tooth or horn from the origin along +Y, hooked towards +X."""
    return horn([(0, 0, 0), (-bend * l * 0.22, l * 0.45, 0), (0, l * 0.8, 0), (bend * l * 0.5, l, 0)], r, mat, n=7, sides=7)


@shared
def longbone(l, r):
    """A thigh bone from the origin along +Y: a waisted shaft, two knuckles at either end."""
    q = [1.0, 1.3, 1.05, 0.78, 0.7, 0.78, 1.05, 1.3, 1.0]
    k = ball(r * 0.95, "kosc", sides=7, rings=5)
    return join(sweep(line((0, r * 0.4, 0), (0, l - r * 0.4, 0), 9), lambda t: r * q[int(round(t * 8))], "kosc", sides=8),
                copies(k, [dict(move=(x * r * 0.8, y, 0)) for x in (-1, 1) for y in (r * 0.65, l - r * 0.65)]))


@shared
def knuckle(l, r):
    """A small finger bone along +Y: flared flat ends. Cheap, for chains and fingers."""
    return turned([(r * q, l * h) for q, h in ((0.55, 0), (1.05, 0.1), (0.76, 0.26), (0.62, 0.5), (0.76, 0.74), (1.05, 0.9), (0.55, 1))], "kosc", sides=7)


@shared
def vertebra(r, h, mat="kosc"):
    """A bead of spine or bone along Y, its middle at the origin."""
    return turned([(r * 0.6, -h / 2), (r, -h * 0.36), (r * 0.84, 0), (r, h * 0.36), (r * 0.6, h / 2)], mat, sides=8)


@shared
def skull(tris=430):
    """A stylised skull one stud tall, looking at +Z, witch-fire in its sockets."""
    def f(x, y, z):
        x = np.abs(x)
        d = soft(egg(x, y, z, (0, 0.14, -0.06), (0.37, 0.35, 0.43)), egg(x, y, z, (0, -0.12, 0.13), (0.25, 0.27, 0.24)), k=0.08)
        d = soft(d, rod(x, y, z, (0.23, -0.09, 0.22), (0.31, -0.02, -0.05), 0.065), rod(x, y, z, (0.02, 0.12, 0.34), (0.23, 0.1, 0.25), 0.07),
                 egg(x, y, z, (0, -0.36, 0.17), (0.18, 0.1, 0.17)), k=0.05)
        return carve(d, egg(x, y, z, (0.135, 0.0, 0.38), (0.108, 0.1, 0.2)), egg(x, y, z, (0, -0.17, 0.42), (0.05, 0.08, 0.14)),
                     egg(x, y, z, (0.34, -0.22, 0.12), (0.1, 0.12, 0.14)), k=0.025)
    t = turned([(0.045, 0), (0.04, -0.09), (0.0, -0.13)], "kosc", sides=4)
    head = field(f, (-0.45, -0.5, -0.52), (0.45, 0.52, 0.5), "kosc", step=0.035, tris=tris)
    # the hollows are dark
    head.paint("okladka", lambda p: p[2] > 0.1 and (math.hypot(abs(p[0]) - 0.135, p[1]) < 0.088 and p[2] < 0.33 or math.hypot(p[0], (p[1] + 0.17) * 0.7) < 0.045))
    return join(head,
                copies(t, [dict(move=(0.17 * math.sin(a), -0.41, 0.15 + 0.15 * math.cos(a))) for a in (-1.1, -0.55, 0, 0.55, 1.1)]),
                copies(ball(0.05, "ogien", sides=7, rings=4), [dict(move=(0.125, -0.005, 0.225)), dict(move=(-0.125, -0.005, 0.225))]))


@shared
def trinket(kind):
    """What hangs on a cord, from the origin down -Y."""
    if kind == "kiel":
        return join(horn([(0, 0.02, 0), (0.03, -0.12, 0), (-0.03, -0.27, 0)], 0.042, "kosc", sides=5, n=5), ball(0.045, "zelazo", sides=6, rings=4))
    if kind == "kosc":
        return knuckle(0.23, 0.045).turn(z=180)
    if kind == "moneta":
        return turned([(0.0, -0.014), (0.07, -0.014), (0.07, 0.014), (0.0, 0.014)], "zelazo", sides=8).turn(x=90).move(0, -0.07, 0)
    if kind == "krysztal":
        return join(crystal(0.05, 0.22, "ogien", at=(0, -0.13, 0), sides=5), ball(0.04, "zelazo", sides=6, rings=4))
    if kind == "ptak":  # a crow's skull
        return join(ball(0.065, "kosc", at=(0, -0.05, 0), sides=7, rings=5), horn([(0, -0.07, 0), (0.0, -0.18, 0), (-0.03, -0.26, 0)], 0.045, "kosc", sides=5, n=4))
    # a crow feather or a torn strip
    return ribbon(curve([(0, 0.02, 0), (0.03, -0.17, 0.02), (-0.01, -0.34, -0.02), (0.07, -0.5, 0)], 8), [0.014, 0.042, 0.03, 0.055, 0.034, 0.046, 0.022, 0.003], "szmata", t=0.01)


def charms(at, items, lean=35, turn=-20):
    """Cords with bone, coins and feathers from one knot: they swing out towards +X (turn = degrees about Y).
    items = [(kind, cord length, spread in degrees), ...]."""
    out = [ball(0.04, "hebel", sides=6, rings=4)]
    for i, (kind, l, s) in enumerate(items):
        c = join(sweep(line((0, 0, 0), (0, -l - 0.02, 0), 2), 0.013, "hebel", sides=4, caps=(False, False)), trinket(kind).turn(y=35 * i).move(0, -l, 0))
        out.append(c.turn(x=s * 0.9).turn(z=lean + s * 0.5))
    return join(*out).turn(y=turn).move(*at)


@shared
def glyph(i):
    """A rune of witch-fire one stud tall, lying on the XY plane."""
    w = 0.13
    g = [[[(0, -0.5), (0, 0.5)], [(0, 0.45), (0.3, 0.15), (0, -0.08)]], [[(-0.22, -0.5), (0.0, 0), (-0.22, 0.5)], [(0.22, -0.5), (0.0, 0), (0.22, 0.5)]],
         [[(0, -0.5), (0, 0.5)], [(-0.3, 0.1), (0, 0.42), (0.3, 0.1)], [(-0.2, -0.3), (0.2, -0.1)]], [[(0.2, -0.5), (-0.2, -0.12), (0.2, 0.14), (-0.2, 0.5)]]][i % 4]
    return plate(unary_union([tooth(q, w) for q in g]), 0.02, "ogien", bevel=0, back=False)


def runes(places, z, k=0):
    """Glyphs [(x, y, height), ...] on both faces of a flat piece +-z thick."""
    m = join(*[glyph(i + k).scale(h, h, 0.5).move(x, y, z) for i, (x, y, h) in enumerate(places)])
    return join(m, join(*[glyph(i + k).scale(h, h, 0.5).turn(y=180).move(x, y, -z) for i, (x, y, h) in enumerate(places)]))


FEW = [("kiel", 0.12, -16), ("ptak", 0.16, 4), ("pioro", 0.08, 22)]
MANY = [("kosc", 0.2, -24), ("ptak", 0.3, -8), ("moneta", 0.18, 6), ("kiel", 0.28, 18), ("pioro", 0.12, 32), ("pioro", 0.2, -36)]


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 5), r, mat, sides=10, caps=(False, False))


def haft(r, *parts, sides=9):
    """A haft of stretches [(from, to, material), ...]; leather lies a little proud of the rest."""
    return join(*[sweep(line((0, a, 0), (0, b, 0), 3), r + (0.014 if m == "skora" else 0), m, sides=sides) for a, b, m in parts])


@shared
def thong(r, h=0.1):
    """Rough cord wound round a haft: three uneven turns."""
    return join(*[torus(r + 0.012, 0.024, "hebel", n=9, sides=5).turn(x=t, z=-t * 0.7).move(0, y * h, 0) for y, t in ((-0.35, 5), (0.0, -6), (0.36, 4))])


@shared
def cusp(y, r=0.15, l=0.3):
    """The iron foot of a haft: a collar with a crown of four teeth and a blunt spike."""
    return join(turned([(r * 0.7, 0.02), (r, -0.03), (r * 0.9, -0.1), (r * 1.08, -0.15), (r * 0.72, -0.2), (r * 0.42, -l * 0.97), (0, -l)], "zelazo", at=(0, y, 0), sides=8),
                ring(plate(poly([(r * 0.6, 0.02), (r * 1.05, 0.05), (r * 1.35, -0.08), (r * 1.3, -0.22), (r * 1.02, -0.15), (r * 0.6, -0.14)]), 0.04, "zelazo", bevel=0.03).move(0, y - 0.02, 0), 4, start=45))


@shared
def iron(y, r, h=0.09):
    return band(r, y, h, "zelazo", sides=9)


def tines(n, r, y, l, rad, lean=25, start=0, mat="zelazo", bend=-0.8):
    return ring(fang(l, rad, bend=bend, mat=mat).turn(z=-lean).move(r, y, 0), n, start=start)


# ------------------------------------------------------------------------------------------------ one hand

SWORD = [(0.52, -0.17, 0.17, 0.06), (0.7, -0.25, 0.24, 0.06), (0.86, -0.19, 0.2, 0.058), (1.35, -0.205, 0.195, 0.055), (1.42, -0.18, 0.2, 0.054),
         (1.95, -0.215, 0.2, 0.05), (2.0, -0.215, 0.175, 0.05), (2.42, -0.235, 0.225, 0.045), (2.55, -0.23, 0.235, 0.042), (3.02, 0, 0, 0.01)]


def sword1h():
    return join(
        grip(-0.36, 0.34),
        plate(poly([(-0.1, -0.34), (0.1, -0.34), (0.17, -0.46), (0.13, -0.6), (-0.13, -0.6), (-0.17, -0.46)]), 0.13, "kosc", bevel=0.045, sharp=False),
        band(0.1, -0.36, 0.08, "zelazo"), torus(0.135, 0.028, "hebel", at=(0, -0.47, 0), n=10, sides=5),
        # the cross: two thigh bones bound into an iron block
        plate(poly([(-0.15, 0.32), (0.15, 0.32), (0.17, 0.5), (0.1, 0.62), (0, 0.8), (-0.1, 0.62), (-0.17, 0.5)]), 0.12, "zelazo", bevel=0.04, sharp=False),
        mirror(join(sweep(line((0.12, 0.43, 0), (0.62, 0.43, 0), 6), [0.085, 0.075, 0.078, 0.09, 0.13, 0.12], "kosc", sides=4, phase=45, up=(0, 0, 1), smooth=False),
                    thong(0.075).turn(z=90).move(0.26, 0.43, 0), thong(0.08).turn(z=90).move(0.43, 0.43, 0))),
        blade(SWORD, "runy", edge="stal", bevel=0.5), runes([(0, 1.0 + 0.235 * i, 0.17) for i in range(6)], 0.05),
        turned([(0.09, 0.02), (0.075, -0.04), (0.04, -0.08), (0, -0.09)], "zelazo", at=(0, -0.6, 0), sides=7),
        charms((0.1, -0.42, 0.08), FEW, lean=60),
    )


def saber_stations():
    st = []
    for i in range(15):
        s = i / 14
        c = 0.02 + 0.36 * math.sin(2.1 * s) - 0.62 * s ** 2.1
        w = 0.1 + 0.07 * math.sin(min(1, s / 0.75) * math.pi / 2) ** 2 if s < 0.78 else 0.17 * (1 - ((s - 0.78) / 0.22) ** 1.7)
        st.append((0.42 + 2.6 * s, c - w, c + w, 0.052 * (1 - 0.6 * s)))
    for k, d in ((9, 0.05), (11, 0.045)):  # barbs on the back
        st[k] = (st[k][0], st[k][1] - d, *st[k][2:])
    return st


def saber1h():
    bow_ = curve([(0.1, 0.36, 0), (0.33, 0.27, 0), (0.42, 0.0, 0), (0.33, -0.26, 0), (0.08, -0.38, 0)], 9)
    beads = []
    for i, (p, q) in enumerate(zip(bow_, bow_[1:])):
        d = q - p
        beads.append(lambda c, p=p, q=q, d=d: c.scale(1, np.linalg.norm(d) / 0.16, 1).point(d, (p + q) / 2))
    return join(
        grip(-0.36, 0.34),
        turned([(0.1, 0.02), (0.14, -0.05), (0.12, -0.13), (0.075, -0.19), (0.1, -0.24), (0.05, -0.32), (0, -0.33)], "zelazo", at=(0, -0.34, 0), sides=8),
        # the knuckle bow is a spine: vertebra after vertebra on an iron wire
        strand(bow_, 0.045, "zelazo", sides=6), copies(vertebra(0.075, 0.13), beads),
        turned([(0.1, 0), (0.17, 0.02), (0.19, 0.06), (0.13, 0.12), (0.1, 0.15)], "zelazo", at=(0, 0.32, 0), sides=10),
        horn([(-0.04, 0.4, 0), (-0.22, 0.4, 0), (-0.34, 0.52, 0), (-0.33, 0.66, 0)], 0.075, "kosc", n=8),
        blade(saber_stations(), "runy", edge="stal", single=True, bevel=0.62),
        runes([((q[1] + q[2]) / 2 - 0.03, q[0], 0.15) for q in saber_stations()[4:10]], 0.05, 1),
        charms((0.05, -0.5, 0.06), [("ptak", 0.06, -26), ("kiel", 0.1, 0), ("pioro", 0.04, 20), ("pioro", 0.06, 40)], lean=66),
    )


def axe1h():
    # a hooked moon: it hangs on the socket by its upper horn only
    b = poly([(0.0, 0.18), (0.2, 0.2), (0.38, 0.17), (0.52, 0.24), (0.68, 0.46), (0.83, 0.22), (0.9, -0.08), (0.84, -0.42), (0.66, -0.8), (0.52, -0.5), (0.5, -0.34),
              (0.41, -0.32), (0.47, -0.18), (0.43, -0.03), (0.32, 0.02), (0.18, -0.1), (0.0, -0.14)])
    return join(
        haft(0.09, (-0.36, 0.5, "skora"), (0.5, 1.5, "drewno"), (0.98, 1.1, "skora")),
        cusp(-0.32, 0.14, 0.24), iron(0.52, 0.1), iron(1.36, 0.1), thong(0.1).move(0, 1.12, 0), thong(0.1).move(0, 0.8, 0),
        turned([(0.12, 0), (0.17, 0.06), (0.15, 0.3), (0.18, 0.52), (0.12, 0.62), (0.08, 0.68), (0, 0.72)], "zelazo", at=(0, 1.46, 0), sides=8),
        plate(b, 0.065, "runy", bevel=0.075, edge="stal").move(0.05, 1.9, 0), runes([(0.73, 2.1, 0.15), (0.75, 1.87, 0.19), (0.74, 1.62, 0.16)], 0.063),
        plate(poly([(0.0, -0.2), (0.26, -0.1), (0.34, 0.04), (0.26, 0.17), (0.0, 0.24)]), 0.1, "zelazo", bevel=0.04, sharp=False).move(0.06, 1.88, 0),
        horn([(-0.08, 1.98, 0), (-0.32, 2.04, 0), (-0.55, 1.98, 0), (-0.74, 1.8, 0)], 0.125, "kosc", n=9),
        band(0.115, 0, 0.09, "zelazo").turn(z=80).move(-0.2, 2.01, 0),
        charms((0.08, 1.14, 0.06), [("kosc", 0.12, -26), ("ptak", 0.2, -6), ("kiel", 0.14, 14), ("pioro", 0.05, 32)], lean=28),
    )


def mace1h():
    n = 6
    rib = plate(poly([(0.1, 0.0), (0.2, 0.0), (0.34, 0.34), (0.5, 0.62), (0.66, 0.84), (0.44, 0.74), (0.3, 0.6), (0.1, 0.5)]), 0.036, "stal", bevel=0.03)
    web = turned([(0.1, 0.0), (0.17, 0.02), (0.31, 0.34), (0.46, 0.64), (0.24, 0.56), (0.08, 0.6), (0, 0.84)], "runy", sides=n, smooth=False)
    return join(
        haft(0.095, (-0.36, 1.1, "skora"), (1.1, 1.5, "zelazo")),
        cusp(-0.3, 0.15, 0.27), iron(0.5, 0.1, 0.07), iron(1.08, 0.105, 0.12), iron(1.32, 0.105, 0.12),
        web.move(0, 1.48, 0), ring(rib.move(0, 1.48, 0), n),
        # a wreath of finger bones round the neck
        turned([(0.1, 0), (0.17, 0.04), (0.16, 0.12), (0.1, 0.16)], "zelazo", at=(0, 1.36, 0), sides=9),
        ring(knuckle(0.3, 0.058).turn(z=-22).move(0.17, 1.42, 0), 9, start=20),
        charms((0.1, 1.28, 0.05), MANY, lean=26),
    )


def flail1h():
    c = v3(0.5, 1.32, 0)
    R = 0.32
    top = curve([(0, 1.0, 0), (-0.02, 1.4, 0), (0.12, 1.84, 0), (0.38, 1.9, 0), (0.5, 1.66, 0)], 6)
    bones, rings = [], []
    for p, q in zip(top, top[1:]):
        d = q - p
        k = np.linalg.norm(d)
        bones.append(lambda m, p=p, d=d, k=k: m.scale(1, (k - 0.05) / 0.28, 1).point(d, p + unit(d) * 0.025))
        rings.append(lambda m, p=q, d=d: m.point(d, p))
    dirs = [(a * 60 + 30 * (b == 0), b * 48) for b in (-1, 0, 1) for a in range(6) if b == 0 or a % 2 == 0]

    def put(a, b):
        a, b = math.radians(a), math.radians(b)
        d = v3(math.cos(b) * math.cos(a), math.sin(b), math.cos(b) * math.sin(a))
        return lambda m: m.point(d, c + d * (R - 0.03), up=(0, 1, 0.01))
    return join(
        haft(0.095, (-0.34, 0.56, "skora"), (0.56, 0.95, "drewno")),
        cusp(-0.29, 0.14, 0.22), iron(0.58, 0.1, 0.08),
        turned([(0.1, 0), (0.16, 0.05), (0.13, 0.14), (0.15, 0.24), (0.07, 0.31), (0, 0.32)], "zelazo", at=(0, 0.72, 0), sides=8),
        tines(4, 0.12, 0.9, 0.2, 0.035, lean=18),
        copies(knuckle(0.28, 0.095), bones), copies(torus(0.07, 0.032, "zelazo", n=9, sides=5), rings),
        ball(R, "runy", at=c, sides=14, rings=9),
        *[torus(R + 0.004, 0.035, "zelazo", at=c, axis=x, n=18, sides=5) for x in ("y", "x")],
        turned([(0.12, 0), (0.1, 0.05), (0.04, 0.07)], "zelazo", at=c + v3(0, R - 0.02, 0), sides=8),
        copies(spike(0.065, 0.2, "stal", sides=5), [put(*q) for q in dirs]),
        charms((0.09, 0.66, 0.05), [("kosc", 0.1, -20), ("moneta", 0.16, 0), ("pioro", 0.06, 20)], lean=28),
    )


LOOK = 38  # degrees: skulls look between the cheek (+Z) and forwards (+X)


def scepter():
    return join(
        haft(0.082, (-0.34, 0.42, "skora"), (0.42, 0.66, "zelazo"), (0.66, 1.1, "runy"), (1.1, 1.3, "zelazo")),
        cusp(-0.29, 0.13, 0.22), iron(0.42, 0.09), iron(0.68, 0.09), iron(0.88, 0.085, 0.06), iron(1.08, 0.09),
        turned([(0.08, 0), (0.1, 0.05), (0.17, 0.17), (0.2, 0.28), (0.14, 0.3)], "runy", at=(0, 1.1, 0), sides=8),
        skull().scale(0.46).turn(x=-6, y=LOOK).move(0, 1.62, 0),
        # iron thorns stand round the skull and leave its face free
        *[fang(l, 0.05, bend=-0.75, mat="stal").turn(z=-a).move(0.15, 1.28, 0).turn(y=t + LOOK) for l, a, t in
          ((0.74, 23, 0), (0.74, 23, 180), (0.64, 24, 48), (0.64, 24, 132), (0.6, 24, 90), (0.36, 48, -40), (0.36, 48, -140))],
        *[fang(0.26, 0.032, bend=0.6, mat="stal").turn(z=-62).move(0.24, 1.44, 0).turn(y=t + LOOK) for t in (0, 180)],
        charms((0.08, 0.98, 0.05), [("ptak", 0.12, -20), ("moneta", 0.2, 0), ("kiel", 0.12, 16), ("pioro", 0.1, 32)], lean=26),
    )


def wand():
    z = poly([(-0.07, 0), (0.07, 0), (0.12, 0.1), (0.06, 0.2), (0.1, 0.32), (0.17, 0.44), (0.09, 0.5), (0.07, 0.6), (0.13, 0.7), (0.05, 0.78), (0.0, 1.06), (-0.05, 0.84), (-0.13, 0.76),
              (-0.06, 0.64), (-0.09, 0.54), (-0.17, 0.4), (-0.1, 0.34), (-0.06, 0.24), (-0.12, 0.12)])
    return join(
        # a thigh bone for a handle
        sweep(line((0, -0.3, 0), (0, 0.42, 0), 7), [0.115, 0.1, 0.095, 0.093, 0.095, 0.1, 0.11], "kosc", sides=10),
        copies(ball(0.1, "kosc", sides=9, rings=6), [dict(move=(0.055, -0.33, 0)), dict(move=(-0.055, -0.33, 0))]),
        thong(0.1, 0.07).move(0, -0.295, 0), ball(0.03, "ogien", at=(0.0, -0.3, 0.125), sides=7, rings=4),
        sweep(spiral(0.29, 0.4, 0.108, 1.4, 14), 0.02, "hebel", sides=5),
        turned([(0.1, 0), (0.145, 0.02), (0.13, 0.07), (0.15, 0.12), (0.09, 0.16)], "zelazo", at=(0, 0.38, 0), sides=10),
        plate(z, 0.06, "runy", bevel=0.042, edge="kosc", sharp=False, rim=0.03).move(0, 0.48, 0),
        ring(fang(0.24, 0.035, bend=-0.4).turn(z=-10).move(0.1, 0.48, 0), 2, start=90),
        charms((0.1, 0.46, 0.05), [("krysztal", 0.08, -20), ("moneta", 0.05, 2), ("kiel", 0.05, 24)], lean=62),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2 = [(1.2, -0.12, 0.12, 0.06), (1.42, -0.12, 0.12, 0.06), (1.5, -0.2, 0.13, 0.06), (1.75, -0.17, 0.13, 0.058), (1.82, -0.17, 0.17, 0.058), (2.6, -0.165, 0.165, 0.054),
          (2.68, -0.165, 0.135, 0.053), (3.3, -0.155, 0.15, 0.048), (3.74, -0.15, 0.145, 0.042), (3.8, -0.18, 0.175, 0.04), (4.22, 0, 0, 0.01)]


def sword2h():
    arm = poly([(0.1, 1.05), (0.3, 1.03), (0.5, 1.06), (0.72, 1.04), (0.78, 0.94), (0.92, 0.84), (0.9, 1.0), (0.9, 1.2), (0.94, 1.36), (0.79, 1.27), (0.72, 1.17), (0.5, 1.15), (0.3, 1.2), (0.1, 1.24)])
    holes = [disc(0.034, 7).buffer(0) for _ in range(3)]
    for h, (x, y) in zip(holes, ((0.24, 1.12), (0.37, 1.115), (0.83, 1.1))):
        arm = arm.difference(affinity.translate(h, x, y))
    return join(
        grip(-0.72, 1.0, 0.095),
        iron(-0.62, 0.095), iron(0.4, 0.095, 0.05), iron(0.92, 0.095, 0.1),
        # the pommel: a caged ember
        ball(0.13, "ogien", at=(0, -0.83, 0), sides=10, rings=7), tines(4, 0.08, -0.7, 0.34, 0.05, lean=150, mat="kosc", bend=0.9),
        turned([(0.09, 0), (0.12, 0.03), (0.09, 0.07)], "zelazo", at=(0, -0.74, 0)),
        turned([(0.06, 0.02), (0.05, -0.02), (0, -0.09)], "zelazo", at=(0, -0.95, 0), sides=6),
        mirror(plate(arm, 0.085, "kosc", bevel=0.035, sharp=False, rim=0.04)),
        mirror(thong(0.085).turn(z=90).move(0.52, 1.1, 0)),
        plate(poly([(-0.16, 0.98), (0.16, 0.98), (0.19, 1.14), (0.12, 1.28), (0, 1.55), (-0.12, 1.28), (-0.19, 1.14)]), 0.115, "zelazo", bevel=0.04, sharp=False),
        copies(ball(0.07, "ogien", sides=8, rings=5).scale(1, 1.3, 0.6), [dict(move=(0, 1.14, 0.11)), dict(move=(0, 1.14, -0.11))]),
        mirror(fang(0.24, 0.04, bend=0.6, mat="stal").turn(z=-30).move(0.12, 1.24, 0)),
        blade(SWORD2, "stal", edge="stal", bevel=0.4, fuller=0.4, fuller_mat="ogien"),
        charms((0.06, -0.72, 0.06), [("krysztal", 0.12, -14), ("pioro", 0.06, 8), ("kiel", 0.1, 26)], lean=48),
    )


def axe2h():
    # two torn moons with barbed inner horns
    b = poly([(0.06, 0.15), (0.24, 0.13), (0.34, 0.24), (0.32, 0.4), (0.44, 0.36), (0.52, 0.52), (0.62, 0.78), (0.8, 0.5), (0.9, 0.12), (0.86, -0.28), (0.66, -0.68), (0.58, -0.4), (0.47, -0.46),
              (0.45, -0.26), (0.34, -0.13), (0.22, -0.11), (0.06, -0.15)])
    return join(
        haft(0.095, (-0.62, 0.5, "skora"), (0.5, 0.62, "zelazo"), (0.62, 1.25, "skora"), (1.25, 2.3, "drewno"), (1.6, 1.74, "skora"), (2.0, 2.12, "skora")),
        cusp(-0.56, 0.17, 0.26), iron(0.56, 0.1, 0.07), iron(1.27, 0.105), iron(2.3, 0.105), thong(0.1).move(0, 1.88, 0),
        turned([(0.12, 0), (0.18, 0.06), (0.16, 0.14), (0.2, 0.2), (0.2, 0.58), (0.16, 0.64), (0.18, 0.74), (0.1, 0.82)], "zelazo", at=(0, 2.32, 0), sides=8),
        mirror(plate(b, 0.07, "runy", bevel=0.085, edge="stal").move(0.05, 2.72, 0)),
        *[runes([(x * 0.69, 2.96, 0.17), (x * 0.73, 2.7, 0.21), (x * 0.69, 2.44, 0.17)], 0.068) for x in (1, -1)],
        copies(plate(poly([(0, -0.18), (0.1, 0), (0, 0.18), (-0.1, 0)]), 0.04, "ogien", bevel=0.05), [dict(move=(0, 2.7, 0.18)), dict(move=(0, 2.7, -0.18))]),
        horn([(0, 3.06, 0), (0.01, 3.3, 0), (-0.05, 3.56, 0)], 0.115, "kosc", n=7), thong(0.115).move(0, 3.13, 0),
        charms((0.1, 2.24, 0.05), MANY, lean=24), charms((-0.1, 2.24, -0.05), [("kiel", 0.14, -16), ("moneta", 0.2, 4), ("pioro", 0.1, 24)], lean=24, turn=170),
    )


def hammer2h():
    box_ = poly([(0.14, -0.27), (0.58, -0.27), (0.66, -0.36), (0.86, -0.36), (0.86, 0.36), (0.66, 0.36), (0.58, 0.27), (0.14, 0.27)])
    panel = plate(box(-0.18, -0.17, 0.18, 0.17), 0.03, "runy", bevel=0.02, sharp=False, rim=0.01, back=False)
    return join(
        runes([(0.38, 3.08, 0.3)], 0.335, 2),
        haft(0.095, (-0.55, 0.5, "skora"), (0.5, 0.62, "zelazo"), (0.62, 1.2, "skora"), (1.2, 1.6, "runy"), (1.6, 1.8, "zelazo"), (1.8, 2.4, "runy"), (2.4, 2.9, "zelazo")),
        cusp(-0.42, 0.18, 0.27), iron(0.56, 0.1, 0.07), iron(1.22, 0.105), iron(1.62, 0.1, 0.07), iron(1.8, 0.1, 0.07), iron(2.42, 0.105, 0.12),
        # the head: an iron-bound block one way, a great horn the other
        plate(poly([(-0.2, -0.24), (0.16, -0.24), (0.16, 0.3), (0.06, 0.4), (-0.1, 0.4), (-0.2, 0.3)]), 0.24, "zelazo", bevel=0.05, sharp=False, rim=0.2).move(0, 3.08, 0),
        plate(box_, 0.32, "zelazo", bevel=0.05, sharp=False, rim=0.28).move(0, 3.08, 0),
        copies(panel, [lambda c: c.move(0.38, 3.08, 0.31), lambda c: c.turn(y=180).move(0.38, 3.08, -0.31)]),
        plate(box(-0.24, -0.27, 0.24, 0.27), 0.035, "runy", bevel=0.03, sharp=False, rim=0.01, back=False).turn(y=90).move(0.85, 3.08, 0),
        plate(box(-0.31, -0.35, 0.31, 0.35).difference(box(-0.24, -0.28, 0.24, 0.28)), 0.05, "stal", bevel=0.02, sharp=False, rim=0.03).turn(y=90).move(0.87, 3.08, 0),
        horn([(-0.14, 3.1, 0), (-0.44, 3.16, 0), (-0.72, 3.14, 0), (-1.02, 2.98, 0)], 0.21, "kosc", n=9, sides=9, power=0.7),
        band(0.2, 0, 0.13, "zelazo").turn(z=85).move(-0.26, 3.13, 0), thong(0.185, 0.13).turn(z=88).move(-0.47, 3.16, 0),
        horn([(0, 3.44, 0), (0.0, 3.55, 0), (0.04, 3.7, 0)], 0.09, "kosc", n=5),
        charms((0.1, 2.52, 0.05), MANY, lean=20), charms((-0.42, 3.0, 0.05), [("kosc", 0.08, -6), ("pioro", 0.05, 16)], lean=6),
    )


def spear2h():
    head = poly([(0.05, 0), (0.09, 0.16), (0.3, 0.02), (0.24, 0.3), (0.17, 0.42), (0.16, 0.62), (0, 1.22), (-0.16, 0.62), (-0.17, 0.42), (-0.24, 0.3), (-0.3, 0.02), (-0.09, 0.16), (-0.05, 0)])
    return join(
        haft(0.082, (-1.5, -0.42, "drewno"), (-0.42, 0.42, "skora"), (0.42, 0.6, "zelazo"), (0.6, 1.15, "skora"), (1.15, 2.8, "drewno"), (1.75, 1.9, "skora")),
        turned([(0.085, 0.1), (0.115, 0.06), (0.09, 0), (0.125, -0.06), (0.105, -0.12), (0.105, -0.2), (0.05, -0.42), (0, -0.44)], "zelazo", at=(0, -1.42, 0), sides=6),
        *[iron(y, 0.088, 0.07) for y in (-0.44, 0.44, 0.6, 1.17, 2.3)],
        turned([(0.088, 0), (0.13, 0.05), (0.1, 0.14), (0.13, 0.26), (0.08, 0.4)], "zelazo", at=(0, 2.55, 0), sides=8),
        # two bones crossed under the head
        *[longbone(0.5, 0.058).move(0, -0.2, 0).turn(z=s * 28).move(0, 2.84, s * 0.055) for s in (1, -1)], thong(0.115).move(0, 2.84, 0),
        plate(head, 0.065, "runy", bevel=0.07, edge="stal").move(0, 2.86, 0),
        charms((0.08, 2.5, 0.05), [("kosc", 0.14, -20), ("moneta", 0.24, -2), ("ptak", 0.14, 16), ("pioro", 0.06, 32)], lean=26),
        charms((0.06, -1.24, 0.04), [("pioro", 0.03, -14), ("pioro", 0.05, 16)], lean=14), charms((0.06, 1.72, 0.04), [("pioro", 0.03, 0)], lean=16),
    )


def finger(points, r, claw_=0.1):
    """Three finger bones along the points and a dark nail."""
    P = [v3(*p) for p in points]
    m = []
    for i, (p, q) in enumerate(zip(P, P[1:-1])):
        m.append(knuckle(0.3, r).scale(1, np.linalg.norm(q - p) / 0.3, 1).point(q - p, p))
    m.append(horn([P[-2] - unit(P[-1] - P[-2]) * r * 0.5, (P[-2] + P[-1]) / 2 + unit(P[-2] - P[-3]) * r * 0.4, P[-1]], r * 0.95, "kosc", sides=6, n=5))
    return join(*m)


def staff():
    # bone and leather by turns; a dead hand holds a crowned skull out of the witch-fire
    hand = [finger([(0.1, 2.72, 0), (0.24, 2.92, 0), (0.29, 3.12, 0), (0.24, 3.32, 0)], 0.062).turn(y=t + LOOK) for t in (12, 62, 118, 168)]
    hand.append(finger([(0.1, 2.72, 0), (0.24, 2.84, 0), (0.29, 2.98, 0), (0.22, 3.08, 0)], 0.066).turn(y=-100 + LOOK))
    flame = horn([(-0.05, -0.12, 0), (0.07, 0.12, 0.05), (-0.03, 0.34, 0.02), (0.07, 0.66, 0)], 0.055, "ogien", sides=5, n=10, flat=0.7)
    return join(
        haft(0.092, (-1.62, -1.3, "skora"), (-1.32, -0.58, "kosc"), (-0.6, 0.6, "skora"), (0.58, 1.3, "kosc"), (1.3, 1.62, "skora"), (1.6, 2.2, "kosc"), (2.2, 2.66, "skora"), sides=8),
        *[vertebra(0.13, 0.15).move(0, y, 0) for y in (-1.24, -0.62, 0.62, 1.26, 1.64, 2.16)],
        *[iron(y, 0.1, 0.07) for y in (-1.34, 1.38, 1.54, 2.26)],
        # the foot: a loop of bone round an ember
        mirror(horn([(0.05, -1.56, 0), (0.17, -1.72, 0), (0.15, -1.9, 0), (0.0, -2.08, 0)], 0.075, "kosc", n=8, power=0.45)), crystal(0.07, 0.24, "ogien", at=(0, -1.76, 0), sides=6),
        iron(-1.56, 0.1),
        turned([(0.09, 0), (0.13, 0.04), (0.12, 0.12), (0.15, 0.18), (0.08, 0.24)], "zelazo", at=(0, 2.56, 0), sides=8),
        *hand,
        skull().scale(0.6).turn(x=-6, y=LOOK).move(0, 3.3, 0),
        # its broken iron crown
        *[plate(poly([(-0.075, -0.05), (0.075, -0.05), (0.03, 0.14), (0.0, h), (-0.03, 0.14)]), 0.022, "zelazo", bevel=0.02).turn(x=12).move(0, 3.51, 0.185).turn(y=t + LOOK) for t, h in
          ((0, 0.36), (60, 0.2), (-60, 0.27), (120, 0.28), (-120, 0.2), (180, 0.24))],
        torus(0.2, 0.03, "zelazo", at=(0, 3.49, 0), n=14, sides=5),
        *[flame.copy(twin=i > 0).scale(1, s, 1).move(0.3, 3.0, 0).turn(y=t + LOOK) for i, (t, s) in enumerate(((36, 1.0), (144, 0.9), (-20, 0.75), (200, 0.8)))],
        charms((0.12, 2.6, 0.05), MANY[1:], lean=22), charms((0.08, 2.0, 0.04), [("pioro", 0.05, 0)], lean=20),
    )


def runestaff():
    # a fork of two unlike horns, the stone hangs between them in the air
    a = curve([(0.05, 2.66, 0), (0.3, 2.86, 0), (0.44, 3.12, 0), (0.4, 3.42, 0), (0.54, 3.68, 0)], 12)
    b = curve([(-0.05, 2.66, 0), (-0.28, 2.92, 0), (-0.36, 3.26, 0), (-0.24, 3.58, 0), (-0.3, 3.92, 0)], 12)
    q = [0.115, 0.12, 0.12, 0.115, 0.11, 0.105, 0.1, 0.1, 0.085, 0.065, 0.04, 0.0]
    return join(
        haft(0.09, (-1.5, -0.95, "runy"), (-0.95, -0.58, "zelazo"), (-0.6, 0.6, "skora"), (0.58, 1.0, "zelazo"), (1.0, 1.7, "runy"), (1.7, 1.95, "zelazo"), (1.95, 2.4, "runy"), (2.4, 2.72, "skora")),
        *[iron(y, 0.095, h) for y, h in ((-0.95, 0.08), (-0.6, 0.1), (0.6, 0.1), (1.0, 0.08), (1.7, 0.08), (1.95, 0.08), (2.4, 0.1))],
        turned([(0.09, 0.1), (0.13, 0), (0.105, -0.16), (0.108, -0.36), (0.05, -0.6), (0, -0.62)], "zelazo", at=(0, -1.46, 0), sides=5, smooth=False),
        ring(fang(0.46, 0.05, bend=0.5).turn(z=-166).move(0.11, -1.44, 0), 3),
        sweep(a, q, "kosc", sides=8), sweep(b, q, "kosc", sides=8),
        # iron and runes sheathe their roots
        sweep(a[2:6], 0.128, "runy", sides=8), sweep(b[2:6], 0.128, "runy", sides=8),
        *[torus(0.125, 0.03, "zelazo", n=10, sides=5).point(p[i + 1] - p[i - 1], p[i]) for p in (a, b) for i in (2, 5)],
        turned([(0.1, 0), (0.17, 0.08), (0.15, 0.2), (0.08, 0.3)], "zelazo", at=(0, 2.52, 0), sides=8), thong(0.15, 0.14).move(0, 2.62, 0),
        horn([(-0.35, 3.1, 0), (-0.5, 3.16, 0), (-0.58, 3.32, 0)], 0.055, "kosc", n=6), horn([(0.44, 3.1, 0), (0.6, 3.06, 0), (0.72, 3.14, 0)], 0.05, "kosc", n=6),
        crystal(0.18, 0.54, "ogien", at=(0.06, 3.32, 0), sides=6, cut=0.6),
        torus(0.2, 0.022, "zelazo", at=(0.06, 3.32, 0), n=14, sides=4).turn(x=14, z=10, at=(0.06, 3.32, 0)),
        charms((0.12, 2.5, 0.05), [("kosc", 0.2, -24), ("moneta", 0.12, -6), ("kiel", 0.3, 8), ("pioro", 0.14, 28)], lean=18),
        charms((0.3, 2.8, 0.05), [("ptak", 0.12, -6), ("pioro", 0.05, 14)], lean=8),
    )


def holystaff():
    # the wheel cross looks forwards (+X): built facing +Z, then turned
    arm = poly([(-0.07, 0.1), (0.07, 0.1), (0.085, 0.36), (0.18, 0.56), (0.07, 0.5), (0.0, 0.66), (-0.07, 0.5), (-0.18, 0.56), (-0.085, 0.36)])
    wheel = join(
        ring(plate(arm, 0.055, "runy", bevel=0.035, edge="stal", sharp=False, rim=0.03), 4, axis="z", start=45),
        torus(0.33, 0.042, "zelazo", axis="z", n=24, sides=6),
        ring(spike(0.045, 0.3, "ogien", sides=4).move(0, 0.35, 0), 4, axis="z"),
        ring(spike(0.022, 0.16, "stal", sides=4).move(0, 0.35, 0), 8, axis="z", start=22.5),
        turned([(0, -0.1), (0.13, -0.09), (0.16, 0), (0.13, 0.09), (0, 0.1)], "zelazo", sides=12).turn(x=90),
        ball(0.105, "kosc", sides=10, rings=7).scale(1, 1, 1.35),
    )
    # a rosary of bone beads slung from the neck
    swag = curve([(0.1, 2.42, 0.02), (0.22, 2.02, 0.1), (0.34, 1.76, 0.12), (0.48, 1.94, 0.1), (0.44, 2.3, 0.04), (0.1, 2.52, 0)], 17)
    beads = copies(ball(0.052, "kosc", sides=7, rings=5), [dict(move=tuple(p)) for p in swag[1:-1]])
    return join(
        haft(0.09, (-1.3, -0.58, "drewno"), (-0.6, 0.6, "skora"), (0.58, 1.5, "drewno"), (1.0, 1.14, "skora"), (1.5, 1.72, "kosc"), (1.72, 2.5, "drewno")),
        *[turned([(0.085, 0.05), (r, 0.03), (r, -0.03), (0.085, -0.05)], "zelazo", at=(0, y, 0), sides=10) for r, y in ((0.13, -1.26), (0.155, -1.38), (0.175, -1.5), (0.15, -1.62))],
        turned([(0.1, 0.4), (0.1, 0), (0.125, -0.04), (0.11, -0.16), (0.05, -0.38), (0, -0.4)], "zelazo", at=(0, -1.66, 0), sides=8),
        *[iron(y, 0.095, 0.08) for y in (-0.6, 0.6, 1.5, 1.72)],
        turned([(0.09, 0), (0.14, 0.05), (0.11, 0.12), (0.12, 0.24), (0.17, 0.3), (0.1, 0.4)], "zelazo", at=(0, 2.3, 0), sides=8),
        wheel.turn(y=90).move(0, 3.1, 0),
        strand(swag, 0.016, "hebel"), beads,
        charms((0.34, 1.76, 0.12), [("kiel", 0.03, -14), ("kosc", 0.06, 10)], lean=4),
        charms((0.12, 2.36, -0.05), [("krysztal", 0.3, 0), ("moneta", 0.14, 18), ("pioro", 0.1, -26)], lean=20, turn=20),
        charms((0.08, 1.1, 0.04), [("moneta", 0.06, -8), ("pioro", 0.04, 12)], lean=16),
    )


# ------------------------------------------------------------------------------------------------ bows

LIMBS = {
    "shortbow": ([(0, 0.3), (0.13, 0.55), (0.2, 0.84), (0.06, 1.14), (-0.24, 1.32), (-0.45, 1.5), (-0.44, 1.64)], 15),
    "bow": ([(0, 0.3), (0.1, 0.56), (0.16, 0.86), (0.0, 1.24), (-0.3, 1.58), (-0.52, 1.84), (-0.6, 2.02)], 15),
    "longbow": ([(0, 0.3), (0.05, 0.7), (0.06, 1.15), (-0.06, 1.6), (-0.32, 2.02), (-0.55, 2.32), (-0.6, 2.54)], 15),
}


def limb_(kind):
    p, n = LIMBS[kind]
    return curve(p, n)


def cuffs(P, places, r, h=0.09, mat="zelazo"):
    """Iron collars across a limb: places = shares of the path."""
    out = []
    for t in places:
        i = min(len(P) - 2, max(1, int(round(t * (len(P) - 1)))))
        out.append(lambda c, i=i: c.point(P[i + 1] - P[i - 1], P[i]))
    return copies(turned([(r * 0.85, -h / 2), (r * 1.15, -h * 0.4), (r * 1.2, h * 0.4), (r * 0.85, h / 2)], mat, sides=8), out)


def shortbow():
    P = limb_("shortbow")
    up = dict(sides=8, up=(0, 0, 1))
    one = join(
        # two stout bones knuckled into iron, a horn for a tip
        sweep(P[0:6], [0.115, 0.1, 0.09, 0.09, 0.105, 0.12], "kosc", **up), sweep(P[5:12], [0.12, 0.1, 0.085, 0.08, 0.08, 0.08, 0.085], "kosc", **up),
        sweep(P[4:7], [0.118, 0.135, 0.12], "runy", **up), cuffs(P, (0.3, 0.42), 0.12, 0.07), cuffs(P, (0.06,), 0.118, 0.12), cuffs(P, (0.72,), 0.085, 0.1),
        sweep(P[10:], [0.085, 0.09, 0.08, 0.07, 0.06], "runy", **up),
        horn([P[-1] - v3(0, 0.05, 0), (-0.36, 1.71, 0), (-0.24, 1.72, 0), (-0.17, 1.62, 0)], 0.075, "kosc", n=7),
        fang(0.24, 0.05, bend=0.5, mat="stal").turn(z=-70).move(0.24, 0.86, 0),
    )
    s = -0.46
    return join(grip(-0.32, 0.32, 0.105), mirror(one, "y"), strand([(s, -1.55, 0), (s, 1.55, 0)], 0.013, "ciecwa"),
                charms((s, 1.3, 0), [("kiel", 0.08, -14), ("ptak", 0.12, 4), ("pioro", 0.05, 22)], lean=-8, turn=0))


def bow():
    P = limb_("bow")
    # the outer rib and the inner one part and meet: witch-fire burns between them
    c = [v3(*p) for p in P]
    out_ = curve([c[1], c[3] + v3(0.065, 0, 0), c[5] + v3(0.105, 0.02, 0), c[8] + v3(0.055, 0.04, 0), c[10]], 10)
    in_ = curve([c[1], c[3] + v3(-0.07, 0.05, 0), c[5] + v3(-0.125, 0, 0), c[8] + v3(-0.04, -0.05, 0), c[10]], 10)
    core = poly([(p[0], p[1]) for p in out_] + [(p[0], p[1]) for p in in_[::-1]])
    one = join(
        plate(core, 0.03, "runy", bevel=0.0),
        sweep(out_, lambda t: 0.036 + 0.028 * math.sin(math.pi * t), "kosc", sides=7), sweep(in_, lambda t: 0.034 + 0.02 * math.sin(math.pi * t), "kosc", sides=7),
        sweep(P[9:], [0.062, 0.058, 0.052, 0.046, 0.042, 0.04], "drewno", sides=8), sweep(P[0:3], [0.1, 0.085, 0.07], "zelazo", sides=8),
        horn([P[-1] - v3(-0.02, 0.1, 0), P[-1] + v3(0.0, 0.03, 0), (-0.52, 2.12, 0), (-0.38, 2.1, 0)], 0.055, "kosc", n=7),
        cuffs(P, (0.68,), 0.066, 0.12), cuffs(P, (0.93,), 0.045, 0.07),
        # barbs of rib on the back
        fang(0.36, 0.05, bend=0.7).turn(z=-34).move(0.13, 0.52, 0), fang(0.26, 0.04, bend=0.7).turn(z=-28).move(0.2, 0.98, 0), fang(0.24, 0.045, bend=0.5).turn(z=60).move(-0.06, 0.42, 0),
    )
    s = -0.575
    return join(grip(-0.32, 0.32, 0.1), mirror(one, "y"), iron(0.32, 0.1), iron(-0.32, 0.1), strand([(s, -1.9, 0), (s, 1.9, 0)], 0.012, "ciecwa"),
                charms((-0.05, -0.36, 0.09), [("ptak", 0.22, -8), ("krysztal", 0.3, 4), ("pioro", 0.3, 18), ("kiel", 0.2, -24)], lean=-12, turn=0))


def longbow():
    P = limb_("longbow")
    one = join(
        sweep(P, lambda t: 0.098 - 0.052 * t, "drewno", sides=8, flat=0.8, up=(0, 0, 1)),
        # thin witch-cloth and wire bindings, else plain black wood
        sweep([p for p in P[2:5]], [0.094, 0.09, 0.086], "runy", sides=8, flat=0.82, up=(0, 0, 1)), cuffs(P, (0.14, 0.29), 0.088, 0.05), cuffs(P, (0.5, 0.56, 0.62), 0.072, 0.035),
        sweep(P[11:14], [0.064, 0.062, 0.056], "runy", sides=8), cuffs(P, (0.79, 0.93), 0.06, 0.06),
        # a crozier curl at the tip
        sweep(curve([P[-1] - v3(0, 0.05, 0), (-0.58, 2.62, 0), (-0.47, 2.69, 0), (-0.38, 2.62, 0), (-0.42, 2.54, 0)], 9), lambda t: 0.05 - 0.028 * t, "kosc", sides=7),
        copies(fang(0.17, 0.034, bend=0.4).turn(z=-50), [dict(move=(0.09, 1.34, 0)), dict(move=(-0.1, 1.86, 0))]),
    )
    s = -0.6
    return join(grip(-0.32, 0.32, 0.1), mirror(one, "y"), iron(0.33, 0.1, 0.07), iron(-0.33, 0.1, 0.07), strand([(s, -2.45, 0), (s, 2.45, 0)], 0.012, "ciecwa"),
                charms((-0.04, -0.4, 0.09), [("kosc", 0.18, -10), ("pioro", 0.1, 10), ("pioro", 0.16, 24)], lean=-12, turn=0))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

BOX = [(1, 0.55), (0.55, 1), (-0.55, 1), (-1, 0.55), (-1, -0.55), (-0.55, -1), (0.55, -1), (1, -0.55)]


def across(m):
    """A piece drawn in XY as (across, forwards) laid flat, its face up (+X)."""
    return m.turn(y=90)


def butt(k, segs, r0, r1, y0, y1, drop, steel=0.09):
    """A stock's butt: segs = [(from, to, material, extra), ...] in shares of its length."""
    def p(t):
        return v3(-0.02 - drop * t ** 1.4, y0 + (y1 - y0) * t, 0)

    def one(a, b, mat, x):
        return sweep([p(a + (b - a) * i / 2) for i in range(3)], lambda t: r0 + (r1 - r0) * (a + (b - a) * t) ** 1.3 + x, mat, section=BOX, up=(0, 0, 1), flat=0.8)
    return join(*[one(*s) for s in segs], one(1 - steel, 1.0, "zelazo", 0.03))


def crossbow():
    path = curve([(-1.02, 0.86), (-0.78, 1.14), (-0.42, 1.3), (0, 1.34), (0.42, 1.3), (0.78, 1.14), (1.02, 0.86)], 17)
    prod = tooth([(p[0], p[1]) for p in path], [0.05 + 0.15 * math.sin(math.pi * i / 16) ** 0.6 for i in range(17)])
    return join(
        sweep(line((-0.02, -0.25, 0), (-0.02, 0.27, 0), 3), 0.1, "skora", sides=10),
        butt(1, [(0, 1, "drewno", 0), (0.18, 0.42, "kosc", 0.012), (0.42, 0.52, "hebel", 0.022), (0.52, 0.86, "kosc", 0.012)], 0.095, 0.17, -0.24, -0.68, 0.12),
        iron(0.27, 0.1, 0.08).move(-0.02, 0, 0),
        # a narrow fore-end with two iron rails and bone cheeks
        plate(poly([(-0.13, 0.28), (0.07, 0.28), (0.07, 1.42), (-0.08, 1.42), (-0.13, 1.1)]), 0.085, "drewno", bevel=0.03, sharp=False, rim=0.06),
        mirror(plate(poly([(-0.09, 0.62), (0.03, 0.56), (0.03, 1.1), (-0.06, 1.18), (-0.1, 0.9)]), 0.02, "kosc", bevel=0.015, sharp=False, rim=0.008, back=False).move(0, 0, 0.083), "z"),
        copies(plate(poly([(0.06, 0.3), (0.13, 0.36), (0.13, 1.4), (0.06, 1.46)]), 0.022, "stal", bevel=0.01, sharp=False), [dict(move=(0, 0, 0.055)), dict(move=(0, 0, -0.055))]),
        plate(poly([(-0.15, 1.18), (0.1, 1.18), (0.14, 1.28), (0.12, 1.46), (-0.08, 1.48), (-0.17, 1.36)]), 0.12, "zelazo", bevel=0.03, sharp=False, rim=0.09),
        across(plate(prod, 0.045, "runy", bevel=0.032, edge="stal", sharp=False, rim=0.025)).move(0.01, 0, 0),
        mirror(join(cuff_(0.075).turn(x=52).move(0.01, 1.0, 0.92), fang(0.24, 0.045, bend=0.5, mat="stal").turn(y=-90).turn(x=140).move(0.01, 0.88, 1.01)), "z"),
        mirror(fang(0.24, 0.045, bend=0.4, mat="stal").turn(x=26).move(0.05, 1.42, 0.08), "z"), spike(0.045, 0.24, "stal", sides=4).move(0.02, 1.44, 0),
        strand([(0.06, 0.9, 0.99), (0.13, 0.56, 0.0), (0.06, 0.9, -0.99)], 0.013, "ciecwa"),
        turned([(0.05, -0.06), (0.06, 0), (0.05, 0.06)], "stal", axis=(0, 0, 1), at=(0.11, 0.53, 0), sides=8),
        turned([(0.02, 0), (0.02, 0.86), (0.045, 0.88), (0, 1.02)], "drewno", at=(0.13, 0.55, 0), sides=5),
        sweep(curve([(-0.12, 0.32, 0), (-0.24, 0.36, 0), (-0.25, 0.52, 0), (-0.12, 0.58, 0)], 8), 0.02, "zelazo", sides=5), horn([(-0.1, 0.46, 0), (-0.18, 0.45, 0), (-0.22, 0.4, 0)], 0.025, "stal", n=5, sides=5),
        charms((-0.08, -0.3, 0.1), [("ptak", 0.1, -20), ("moneta", 0.16, 0), ("kiel", 0.1, 20), ("pioro", 0.06, 34)], lean=-55, turn=-50),
    )


@shared
def cuff_(r):
    return band(r * 0.8, 0, 0.07, "zelazo", sides=8)


def heavycrossbow():
    # the prod: three broad forged leaves, stepped, with claws for ends
    mid = poly([(-0.36, 1.5), (-0.3, 1.36), (0.3, 1.36), (0.36, 1.5), (0.3, 1.66), (0.1, 1.62), (0, 1.72), (-0.1, 1.62), (-0.3, 1.66)])
    wing = poly([(0.28, 1.4), (0.72, 1.24), (1.06, 0.92), (1.14, 0.72), (1.24, 0.78), (1.2, 1.04), (0.9, 1.42), (0.62, 1.58), (0.56, 1.66), (0.5, 1.6), (0.3, 1.63)])
    hook = fang(0.34, 0.065, bend=0.8, mat="stal")
    body = poly([(-0.19, 0.3), (0.1, 0.3), (0.1, 1.72), (-0.12, 1.72), (-0.17, 1.3), (-0.13, 0.9)])
    rect = [(0.86, 0.42), (0.86, -0.42), (0.6, -0.75), (-0.8, -0.75), (-1, -0.5), (-1, 0.5), (-0.8, 0.75), (0.6, 0.75)]
    crank = [v3(-0.02, 0.62, 0.16), v3(-0.02, 0.62, 0.42), v3(-0.24, 0.52, 0.43), v3(-0.24, 0.52, 0.64)]
    return join(
        sweep(line((-0.02, -0.26, 0), (-0.02, 0.3, 0), 3), 0.108, "skora", sides=10),
        # a musket stock, long and flared, bone slabs under leather straps
        sweep([v3(-0.02, -0.25, 0), v3(-0.06, -0.42, 0), v3(-0.13, -0.64, 0), v3(-0.19, -0.82, 0)], [0.11, 0.135, 0.18, 0.235], "drewno", section=rect[::-1], up=(0, 0, 1), flat=0.8),
        sweep([v3(-0.05, -0.36, 0), v3(-0.075, -0.47, 0)], [0.138, 0.155], "hebel", section=rect[::-1], up=(0, 0, 1), flat=0.82),
        *[plate(poly([(-0.1, -0.5), (0.0, -0.48), (0.03, -0.78), (-0.05, -0.76), (-0.08, -0.7), (-0.14, -0.74)]), 0.03, "kosc", bevel=0.02, sharp=False, rim=0.012, back=False).move(-0.02, 0, 0.115).turn(y=0 if s > 0 else 180, at=(-0.055, 0, 0)) for s in (1, -1)],
        across(plate(poly([(-0.07, -0.44), (0.07, -0.44), (0.1, -0.76), (-0.1, -0.76)]), 0.03, "kosc", bevel=0.025, sharp=False, rim=0.012, back=False)).turn(z=-12, at=(0, -0.4, 0)).move(0.07, 0, 0),
        sweep([v3(-0.18, -0.79, 0), v3(-0.205, -0.88, 0)], [0.25, 0.262], "zelazo", section=rect[::-1], up=(0, 0, 1), flat=0.84),
        iron(0.3, 0.108, 0.09).move(-0.02, 0, 0),
        plate(body, 0.12, "drewno", bevel=0.035, sharp=False, rim=0.085),
        mirror(plate(poly([(-0.1, 0.84), (0.05, 0.8), (0.05, 1.28), (-0.1, 1.24)]), 0.02, "kosc", bevel=0.015, sharp=False, rim=0.008, back=False).move(0, 0, 0.118), "z"),
        across(plate(poly([(-0.075, 0.34), (0.075, 0.34), (0.075, 1.7), (0.05, 1.78), (-0.05, 1.78), (-0.075, 1.7)]).difference(box(-0.022, 0.6, 0.022, 1.9)), 0.05, "stal", bevel=0.012, sharp=False, rim=0.035)).move(0.12, 0, 0),
        plate(poly([(-0.2, 0.44), (0.11, 0.44), (0.12, 0.52), (0.12, 0.74), (0.11, 0.8), (-0.2, 0.8)]), 0.16, "zelazo", bevel=0.03, sharp=False, rim=0.13),
        plate(poly([(-0.19, 1.3), (0.12, 1.3), (0.15, 1.42), (0.13, 1.66), (-0.12, 1.7), (-0.22, 1.5)]), 0.15, "zelazo", bevel=0.03, sharp=False, rim=0.12),
        across(mirror(plate(wing, 0.055, "runy", bevel=0.045, edge="stal", sharp=False, rim=0.03))).move(0.0, 0, 0),
        across(plate(mid, 0.085, "zelazo", bevel=0.03, sharp=False, rim=0.05)).move(0.0, 0, 0),
        mirror(join(hook.copy(twin=False).turn(y=-90).turn(x=168).move(0, 0.82, 1.18), hook.copy().scale(0.8).turn(y=90).turn(x=60).move(0, 0.92, 1.16), cuff_(0.13).turn(x=32).move(0, 0.94, 1.13)), "z"),
        mirror(fang(0.34, 0.06, bend=0.4, mat="stal").turn(x=16).move(0.06, 1.62, 0.1), "z"),
        strand([(0.07, 0.84, 1.12), (0.18, 0.72, 0.0), (0.07, 0.84, -1.12)], 0.018, "ciecwa"),
        turned([(0.05, -0.07), (0.07, 0), (0.05, 0.07)], "stal", axis=(0, 0, 1), at=(0.14, 0.68, 0), sides=8),
        turned([(0.028, 0), (0.028, 1.02), (0.06, 1.05), (0, 1.24)], "drewno", at=(0.185, 0.7, 0), sides=5),
        # the windlass
        turned([(0.15, 0.0), (0.15, 0.04), (0.09, 0.06), (0.09, 0.16), (0.13, 0.18), (0.13, 0.21), (0, 0.22)], "zelazo", axis=(0, 0, 1), at=(-0.02, 0.62, 0.15), sides=10),
        sweep(crank, 0.03, "stal", sides=6), sweep(line(crank[3] - v3(0, 0, 0.12), crank[3] + v3(0, 0, 0.05), 2), 0.052, "kosc", sides=7),
        sweep(curve([(-0.18, 0.34, 0), (-0.3, 0.38, 0), (-0.31, 0.56, 0), (-0.18, 0.62, 0)], 8), 0.024, "zelazo", sides=5),
        # a dead hand hangs from it
        charms((-0.14, 0.84, 0.12), [("kosc", 0.14, -14), ("kosc", 0.18, -4), ("kosc", 0.17, 6), ("kiel", 0.12, 18)], lean=-60, turn=-50),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def shield():
    half = [(0, 1.14), (0.2, 1.05), (0.45, 0.96), (0.68, 0.94), (0.92, 0.98), (0.9, 0.62), (0.9, 0.3), (0.84, -0.08), (0.7, -0.44), (0.46, -0.8), (0.2, -1.06), (0, -1.2)]
    shape = poly(half + [(-x, y) for x, y in half[-2:0:-1]])
    inner = shape.buffer(-0.12, join_style=2)
    line_ = lambda pts, w: plate(tooth(pts, w), 0.014, "ogien", bevel=0, back=False)
    rune = plate(poly([(0, -0.12), (0.05, 0), (0, 0.16), (-0.05, 0)]).union(box(-0.1, -0.012, 0.1, 0.012)), 0.014, "ogien", bevel=0, back=False)
    moon_ = plate(disc(0.12, 16).difference(affinity.translate(disc(0.11, 16), 0, 0.05)), 0.014, "ogien", bevel=0, back=False)
    z = 0.052
    face = join(
        plate(inner.buffer(0.03, join_style=2), 0.05, "zelazo", bevel=0.0, strips=10),
        plate(shape.difference(inner), 0.095, "zelazo", bevel=0.03, edge="stal", sharp=False, rim=0.06, strips=10),
        # circles, moons and needles of witch-fire
        plate(disc(0.6, 36, hole=0.578), 0.014, "ogien", bevel=0, back=False).move(0, 0.08, z), plate(disc(0.4, 28, hole=0.383), 0.014, "ogien", bevel=0, back=False).move(0, 0.08, z),
        line_([(0, 0.98), (0.0, 0.84), (0.0, 0.3)], [0.004, 0.06, 0.02]).move(0, 0, z), line_([(0, -0.2), (0.0, -0.72), (0.0, -0.98)], [0.02, 0.05, 0.004]).move(0, 0, z),
        moon_.move(0, 0.62, z), moon_.copy().turn(z=180).move(0, -0.42, z),
        copies(rune, [dict(move=(x, y, z)) for x, y in ((0.6, 0.08), (-0.6, 0.08), (0.42, 0.5), (-0.42, 0.5), (0.4, -0.36), (-0.4, -0.36))]),
        copies(plate(tooth([(0, 0.4), (0, 0.578)], 0.016), 0.014, "ogien", bevel=0, back=False), [dict(turn=(0, 0, a), move=(0, 0.08, z)) for a in range(30, 360, 60)]),
        turned([(0.3, 0), (0.29, 0.05), (0.24, 0.07), (0.22, 0.12), (0.13, 0.2), (0.0, 0.235)], "stal", sides=16).turn(x=90).move(0, 0.08, 0.04),
        ring(ball(0.026, "zelazo", sides=6, rings=4).move(0, 0.265, 0.1), 8, axis="z").move(0, 0.08, 0),
    )
    # old teeth and knuckles for rivets
    rim = shape.buffer(-0.06, join_style=2).exterior
    pts = [rim.interpolate(t, normalized=True) for t in [i / 14 for i in range(14)]]
    face = join(face, copies(ball(0.075, "kosc", sides=8, rings=5).scale(0.9, 1.15, 0.75), [dict(move=(p.x, p.y, 0.095)) for p in pts]))

    def bend(V):
        # the face arches, the back stays flat
        V[:, 2] += np.where(V[:, 2] > 0.004, 0.13 * (1 - (V[:, 0] / 0.95) ** 2), 0)
        return V
    face.warp(bend)
    hang = []
    for s in (1, -1):
        for y, kind in ((0.66, "ptak"), (0.42, "kosc"), (0.18, "kiel"), (-0.08, "pioro")):
            hang.append(trinket(kind).turn(z=s * 4).move(s * 0.75, y, 0.17))
        hang.append(sweep(line((s * 0.75, 0.86, 0.13), (s * 0.75, -0.08, 0.14), 3), 0.016, "hebel", sides=4))
    return join(face, *hang).turn(y=90)


def quiver():
    r = lambda t: 0.23 + 0.15 * t ** 0.9
    ry = lambda y: r((y + 1.2) / 1.85)
    fl = 0.78
    body = sweep(line((0, -1.2, 0), (0, 0.65, 0), 6), r, "hebel", sides=14, flat=fl, up=(1, 0, 0), caps=(True, False))

    def wrap(m, a, y0=0.0):
        """A flat piece (X across, Y up, +Z out) laid round the quiver at a degrees (0 = +Z, 90 = +X)."""
        def f(V):
            q = np.array([ry(y) for y in np.clip(V[:, 1], -1.2, 0.8)])
            t = math.radians(a) + V[:, 0] / q
            return np.stack([np.sin(t) * (q * fl + V[:, 2]), V[:, 1], np.cos(t) * (q + V[:, 2])], 1)
        return m.warp(f)
    slab = lambda pts: plate(poly(pts), 0.045, "kosc", bevel=0.03, sharp=False, rim=0.02, back=False, strips=3)
    split = [(-0.15, -1.1), (0.0, -1.14), (0.13, -1.08), (0.13, -0.5), (0.17, -0.2), (0.13, 0.05), (0.17, 0.34), (0.1, 0.46), (0.06, 0.16), (0.02, 0.44), (-0.06, 0.5), (-0.14, 0.44), (-0.1, 0.0), (-0.15, -0.45)]
    ribs = []
    for i, (a, k) in enumerate(((0, 1), (180, 1))):
        ribs.append(wrap(slab([(x * k, y) for x, y in split]), a))
    ribs += [wrap(slab([(-0.06, -0.95), (0.05, -1.0), (0.07, -0.3), (0.03, 0.3), (-0.05, 0.36), (-0.07, -0.2)]), a) for a in (75, -75)]
    lace = [strand([v3(math.sin(t) * (ry(y) * fl + 0.05), y, math.cos(t) * (ry(y) + 0.05)) for t, y in [(TAU * j / 14, y0 + 0.28 * j / 14) for j in range(15)]], 0.028, "hebel", sides=5) for y0 in (-0.85, -0.42, 0.0)]
    arrow = join(sweep(line((0, 0.3, 0), (0, 1.02, 0), 2), 0.022, "drewno", sides=5), ring(plate(poly([(0.0, 0.78), (0.075, 0.86), (0.08, 1.1), (0.0, 1.2)]), 0.009, "szmata", bevel=0), 3),
                 turned([(0.02, 1.0), (0.034, 1.04), (0, 1.22)], "ogien", sides=4))
    spots = [(0, 0, 0.05), (0.13, 0.08, -0.03), (-0.13, 0.1, 0.0), (0.1, -0.12, 0.03), (-0.12, -0.1, -0.05), (0.02, 0.2, -0.02), (0.0, -0.22, 0.0), (-0.02, 0.1, 0.06), (0.03, -0.1, -0.02)]
    return join(
        body, *ribs, *lace,
        turned([(0.35, 0), (0.405, 0.03), (0.4, 0.17), (0.425, 0.2), (0.385, 0.23), (0.35, 0.2), (0.33, 0.02)], "runy", at=(0, 0.46, 0), sides=14).scale(0.8, 1, 1),
        *[torus(0.407, 0.022, "stal", at=(0, y, 0), n=16, sides=5).scale(0.8, 1, 1) for y in (0.48, 0.67)],
        turned([(0, -0.08), (0.17, -0.07), (0.255, 0.0), (0.262, 0.1), (0.23, 0.12)], "zelazo", at=(0, -1.2, 0), sides=12).scale(0.82, 1, 1),
        torus(0.34, 0.03, "zelazo", at=(0, -0.62, 0), n=16, sides=5).scale(0.8, 1, 1),
        plate(disc(0.36, 12), 0.01, "okladka", bevel=0).turn(x=90).scale(0.8, 1, 1).move(0, 0.56, 0),
        copies(arrow, [lambda c, x=x, z=z, h=h: c.turn(x=z * 28, z=-x * 24).move(x * 0.95, h, z * 1.2) for x, z, h in spots]),
        turned([(0.07, 0), (0.05, 0.03), (0.0, 0.045)], "ogien", sides=7).turn(x=90).move(0, 0.56, 0.385), torus(0.075, 0.022, "stal", axis="z", at=(0, 0.56, 0.385), n=10, sides=5),
        charms((0.1, 0.44, 0.4), [("ptak", 0.12, -8), ("moneta", 0.2, 6), ("pioro", 0.14, 16)], lean=4, turn=0),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    board_ = plate(box(-W, -H, W, H), 0.035, "okladka", bevel=0.015, sharp=False, rim=0.022)
    corner = plate(poly([(W + 0.012, H + 0.012), (W - 0.2, H + 0.012), (W - 0.17, H - 0.05), (W - 0.1, H - 0.06), (W - 0.06, H - 0.1), (W - 0.05, H - 0.17), (W + 0.012, H - 0.2)]), 0.02, "stal", bevel=0.014, sharp=False, rim=0.01)
    shardA = plate(poly([(0.2, 0.4), (0.24, 0.31), (0.31, 0.28), (0.29, 0.16), (0.35, 0.02), (0.385, 0.1), (0.385, 0.3), (0.32, 0.36), (0.3, 0.43)]), 0.014, "kosc", bevel=0.012, sharp=False, rim=0.004)
    needle = plate(poly([(0, 0.4), (0.022, 0.26), (0.05, 0.2), (0, 0.18), (-0.05, 0.2), (-0.022, 0.26)]), 0.028, "stal", bevel=0.018)
    face = join(
        mirror(mirror(corner, "x"), "y"), mirror(mirror(shardA, "x"), "y"),
        plate(disc(0.26, 28, hole=0.222), 0.028, "zelazo", bevel=0.014, sharp=False, rim=0.008),
        plate(disc(0.225, 28, hole=0.165), 0.02, "kosc", bevel=0.012, sharp=False, rim=0.008), plate(disc(0.17, 20), 0.008, "runy", bevel=0),
        # the moon in the wheel and a long bone tongue under it
        plate(disc(0.12, 20).difference(affinity.translate(disc(0.1, 18), 0.0, 0.045)), 0.03, "kosc", bevel=0.014),
        plate(poly([(0, 0.13), (0.035, 0), (0, -0.09), (-0.035, 0)]), 0.034, "ogien", bevel=0.03),
        ring(needle, 4, axis="z"),
        plate(poly([(-0.1, -0.21), (0.1, -0.21), (0.03, -0.33), (0.0, -0.47), (-0.03, -0.33)]), 0.016, "kosc", bevel=0.014, sharp=False, rim=0.006),
    )
    return join(
        copies(board_, [dict(move=(0, 0, D)), dict(move=(0, 0, -D))]),
        plate(box(-W + 0.03, -H + 0.035, W - 0.045, H - 0.035), D - 0.03, "kartki", bevel=0),
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.012, "hebel", sides=14),
        copies(band(D + 0.02, 0, 0.09, "zelazo", sides=14, thick=0.014, bulge=0.05), [dict(move=(-W, y, 0)) for y in (-0.44, -0.16, 0.16, 0.44)]),
        face.move(0, 0, D + 0.036),
        mirror(corner.copy(), "y").turn(y=180).scale(-1, 1, 1).move(0, 0, -D - 0.034),
        # the clasp: an iron arrow-head over the edge
        plate(poly([(W - 0.16, 0), (W - 0.08, 0.1), (W + 0.05, 0.08), (W + 0.05, -0.08), (W - 0.08, -0.1)]), 0.032, "zelazo", bevel=0.02, sharp=False, rim=0.016).move(0, 0, D + 0.05),
        plate(box(W - 0.01, -0.06, W + 0.04, 0.06), D + 0.05, "hebel", bevel=0.015, sharp=False, rim=D + 0.035),
        ball(0.045, "ogien", at=(W - 0.03, 0, D + 0.085), sides=8, rings=5), torus(0.05, 0.014, "stal", axis="z", at=(W - 0.03, 0, D + 0.082), n=10, sides=4),
        charms((-W - 0.05, 0.3, D + 0.03), [("ptak", 0.1, -3), ("moneta", 0.24, 5), ("pioro", 0.16, -4)], lean=-4, turn=0),
    )


def orb():
    R = 0.285
    # finger bones grip the globe from above, iron crosses it in front
    fingers = []
    for t, l in ((38, 1.0), (92, 0.94), (148, 1.04), (-148, 0.96), (-92, 1.04), (-38, 0.94)):
        p = [v3((R + 0.035) * math.sin(math.radians(a * l)), (R + 0.035) * math.cos(math.radians(a * l)), 0) for a in (14, 58, 104)]
        tip = v3((R + 0.07) * math.sin(math.radians(146 * l)), (R + 0.03) * math.cos(math.radians(146 * l)), 0)
        fingers.append(finger([*p, tip], 0.05).turn(y=t))
    band_ = turned([(R - 0.01, -0.045), (R + 0.022, -0.04), (R + 0.03, 0), (R + 0.022, 0.04), (R - 0.01, 0.045)], "zelazo", sides=18, at=(0, -0.05, 0))
    meridian = torus(R + 0.01, 0.032, "zelazo", axis="z", n=24, sides=5, flat=1.5)
    return join(
        ball(R, "ogien", sides=20, rings=13), band_, meridian, *fingers,
        turned([(0.17, -0.09), (0.18, -0.05), (0.13, 0.0), (0.06, 0.04), (0.05, 0.06), (0.0, 0.17)], "zelazo", at=(0, R + 0.0, 0), sides=8),
        turned([(0.2, 0.08), (0.2, 0.04), (0.14, -0.01), (0.07, -0.05), (0.05, -0.07), (0.0, -0.17)], "zelazo", at=(0, -R - 0.0, 0), sides=8),
        ring(plate(poly([(-0.05, 0), (0.05, 0), (0.035, 0.08), (0, 0.17), (-0.035, 0.08)]), 0.02, "stal", bevel=0.018).turn(x=-34).move(0, -R + 0.03, 0.2), 6, start=30),
        ring(plate(poly([(0, -0.09), (0.06, 0), (0, 0.09), (-0.06, 0)]), 0.03, "stal", bevel=0.03).move(0, -0.05, R + 0.025), 2, start=90),
    )


def relic():
    # a small coffin that looks forwards: built facing +Z, then turned
    k = [(0.19, 0.44), (0.29, 0.2), (0.2, -0.5)]
    out_ = poly(k + [(-x, y) for x, y in k[::-1]])
    T = 0.17
    lid = out_.buffer(-0.045, join_style=2)
    panels = lid.buffer(-0.012, join_style=2).difference(box(-0.036, -1, 0.036, 1)).difference(box(-1, 0.05, 1, 0.13))
    frame = out_.buffer(0.012, join_style=2).difference(lid)
    m = join(
        plate(out_.buffer(-0.02, join_style=2), T, "runy", bevel=0.0),
        *[plate(p, 0.022, "kosc", bevel=0.014, sharp=False, rim=0.01, back=False).move(0, 0, T) for p in panels.geoms],
        copies(plate(frame, 0.045, "zelazo", bevel=0.012, sharp=False, rim=0.03), [dict(move=(0, 0, T)), dict(move=(0, 0, -T))]),
        plate(lid, 0.012, "drewno", bevel=0.0, back=True).move(0, 0, -T - 0.004),
        # iron posts at the six corners
        *[sweep(line((x, y, -T), (x, y, T), 2), 0.04, "zelazo", sides=6) for x, y in out_.exterior.coords[:-1]],
        plate(box(-0.3, 0.055, 0.3, 0.125), 0.05, "zelazo", bevel=0.014, sharp=False, rim=0.03).move(0, 0, T),
        # an eye in a star of bone
        plate(poly([(0, 0.17), (0.05, 0.06), (0.14, 0), (0.05, -0.06), (0, -0.2), (-0.05, -0.06), (-0.14, 0), (-0.05, 0.06)]), 0.05, "kosc", bevel=0.035).move(0, 0.09, T + 0.03),
        ball(0.045, "ogien", sides=8, rings=6).scale(0.8, 1.35, 0.7).move(0, 0.09, T + 0.07),
        turned([(0.13, -0.02), (0.14, 0.02), (0.06, 0.05), (0.045, 0.07), (0, 0.075)], "zelazo", at=(0, 0.44, 0), sides=8),
        torus(0.065, 0.02, "stal", at=(0, 0.565, 0), axis="z", n=12, sides=5).turn(y=20),
        *[fang(0.13, 0.028, bend=0.4, mat="stal").turn(z=-s * 55).move(s * 0.2, 0.46, z) for s in (1, -1) for z in (-T, T)],
        turned([(0.19, 0.03), (0.21, 0.0), (0.2, -0.05), (0, -0.055)], "zelazo", at=(0, -0.5, 0), sides=4, phase=45).scale(1.45, 1, 1.2),
    )
    a = charms((0, 0, 0), [("ptak", 0.06, -6), ("kiel", 0.16, 2), ("pioro", 0.04, 8)], lean=14, turn=0).scale(0.9)
    return join(m, a.copy(twin=False).move(0.32, 0.18, 0.02), a.copy().turn(y=180).move(-0.32, 0.18, 0.02)).turn(y=90)


# ------------------------------------------------------------------------------------------------ ornaments

def rib(tip=None):
    """A rib with its little head: broad, flat, strongly curved; the richer one is shod with silver from the middle on."""
    P = [(0, 0, 0), (-0.2, 0.3, 0), (-0.14, 0.68, 0), (0.3, 1, 0)]
    m = sweep(curve(P, 7), ([0.12, 0.072, 0.08, 0.108, 0.088, 0.056, 0] if tip else [0.135, 0.085, 0.095, 0.105, 0.09, 0.06, 0]), "kosc", sides=5, flat=0.6, up=(0, 0, 1), caps=(False, False), e=lambda t: 1 - 0.4 * t)
    return m.paint(tip, lambda p: p[1] > 0.44) if tip else m


MOTIF = dict(spur=rib, noble=lambda: rib("srebro"), trim="zelazo", gem="ogien", glow="ogien", cloth="szmata")
SPOTS = {
    "sword1h": dict(blade=[(0.86, -0.19, 0.2, 0.058), (1.95, -0.21, 0.2, 0.05), (2.55, -0.23, 0.23, 0.042), (3.02, 0, 0, 0.01)], guard=0.47, r=0.1, neck=0.33),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.33),
    "sword2h": dict(blade=[(1.5, -0.17, 0.13, 0.06), (2.6, -0.165, 0.16, 0.054), (3.74, -0.15, 0.145, 0.042), (4.22, 0, 0, 0.01)], guard=1.14, r=0.095, neck=0.96),
    "axe1h": dict(socket=1.45, r=0.1), "mace1h": dict(socket=1.42, r=0.1), "flail1h": dict(socket=0.74, r=0.1, centre=(0.5, 1.32, 0), R=0.36),
    "scepter": dict(socket=1.12, r=0.085, wings=LOOK), "wand": dict(socket=0.5, r=0.1, hands=0.42), "axe2h": dict(socket=2.3, r=0.1, hands=1.2),
    "hammer2h": dict(socket=2.55, cheek=0.24, r=0.1, hands=1.2), "spear2h": dict(socket=2.55, r=0.085, hands=1.15), "staff": dict(socket=2.55, r=0.1, hands=0.6, wings=LOOK),
    "runestaff": dict(socket=2.5, r=0.095, hands=0.6), "holystaff": dict(socket=2.35, r=0.095, hands=0.6, wings=90),
    "shortbow": dict(limb=limb_("shortbow"), r=0.1, string=(-0.46, 1.62)), "bow": dict(limb=limb_("bow"), r=0.1, string=(-0.575, 2.0)),
    "longbow": dict(limb=limb_("longbow"), r=0.085, string=(-0.6, 2.55)),
    "crossbow": dict(front=1.46, tip=(0.01, 0.9, 1.0), top=0.13), "heavycrossbow": dict(front=1.7, tip=(0.0, 0.95, 1.12), top=0.17),
    "tome": dict(face=0.196), "quiver": dict(rim=0.57), "orb": dict(rim=-0.29), "relic": dict(rim=0.41, sink=0.95),
}
