"""Tier 25, the Wolf Thickets and the Wolf Den of Duskwood: blued steel, black fur and leather, wolf claws and heads, crescents, moonstone."""
import math

from geo import *
from mats import *

TIER = 25
MATS = {
    "stal": metal("#5f6e88", lo="#171d2b", wear="#b4c8e8", edge="#cfdcf0", hammer=0.3, metallic=0.7),
    "okucie": metal("#30384a", lo="#0b0e16", wear="#8198bd", engrave=0.3, scale=0.55, hammer=0.4, rough=0.42),
    "wilk": metal("#4a566d", lo="#0c0f18", wear="#a3b8da", hammer=0.5, rough=0.38),
    "srebro": metal("#c3cde0", lo="#4a5876", wear="#ffffff", engrave=0.35, scale=0.6, rough=0.25),
    "skora": leather("#2a2729", lo="#0b0a0c", wear="#5e5758", wrap=0.15, cross=True),
    "hebel": leather("#262428", lo="#0b0a0c", wear="#5f5960", grain=0.25),
    "pas": leather("#4c372b", lo="#1a100c", wear="#8a6c52", grain=0.3),
    "okladka": leather("#242227", lo="#0b0a0c", wear="#625b60", grain=0.0, rough=0.6),
    "drewno": wood("#3a2a22", lo="#120c0a", wear="#7a5f4a"),
    "pazur": bone("#352c28", lo="#0d0a0a", wear="#bfae92", rings=0.1, cracks=0.06, rough=0.32, tip="#141113"),
    "kiel": bone("#c4b594", lo="#5a4a37", wear="#f2e8d0", cracks=0.3),
    "futro": fur("#2d2d36", lo="#08080c", wear="#7f86a0"),
    "ksiezyc": gem("#93acd6", lo="#3c5486", core="#eef5ff", veins=0.6),
    "kartki": paper(),
    "wstega": cloth("#2f3a58", lo="#0f1424", wear="#6d7fae"),
    "ciecwa": leather("#8d8a84", lo="#45423f", grain=0.1),
}


# ------------------------------------------------------------------------------------------------ parts

@shared
def claw(l, r, bend=0.45, mat="pazur"):
    """A wolf's claw from the origin along +Y, hooked towards +X."""
    return horn([(0, 0, 0), (-bend * l * 0.28, l * 0.42, 0), (0, l * 0.8, 0), (bend * l * 0.62, l, 0)], r, mat, n=8)


@shared
def nail(l, r, bend=0.45, mat="pazur"):
    """The same, cheap: for the many small ones."""
    return horn([(0, 0, 0), (-bend * l * 0.28, l * 0.42, 0), (0, l * 0.8, 0), (bend * l * 0.62, l, 0)], r, mat, n=6, sides=5)


@shared
def grip(a, b, r=0.1, mat="skora"):
    """The clean round grip from y=a to y=b."""
    return sweep(line((0, a, 0), (0, b, 0), 5), r, mat, sides=10, caps=(False, False))


@shared
def star_pommel(y, r=0.15):
    """A steel foot: a collar, four fangs of steel pointing out and a blunt point."""
    return join(turned([(r * 0.66, 0.02), (r * 0.95, -0.03), (r, -0.1), (r * 0.62, -0.17), (r * 0.45, -0.2), (0, -0.34)], "okucie", at=(0, y, 0), sides=8),
                ring(plate(poly([(r * 0.5, 0.03), (r * 0.95, 0.02), (r * 1.5, -0.13), (r * 0.95, -0.12), (r * 0.5, -0.2)]), 0.035, "stal", bevel=0.028).move(0, y - 0.03, 0), 4, start=45))


@shared
def moon(r, y, x=0.0, sides=14, rings=9):
    """A full moon; its chart stands upright, so all of it is painted (see fringe)."""
    m = ball(r, "ksiezyc", at=(x, y, 0), sides=sides, rings=rings)
    m.UV = [[(-v, u) for u, v in f] for f in m.UV]
    return m


def luna(r, cut, shift, turn=0.0, n=30):
    """Polygon of a crescent moon of radius r: a disc without a smaller one (radius cut) moved by `shift`. It opens
    towards +X, turned by `turn` degrees."""
    p = disc(r, n).difference(affinity.translate(disc(cut, n), shift, 0))
    p = max(_rings_(p), key=lambda q: q.area)
    return affinity.rotate(p, turn, origin=(0, 0))


def _rings_(p):
    return list(getattr(p, "geoms", [p]))


@shared
def fringe(frames, l, closed, lift, thick, seed, bias):
    """A jagged edge of locks of fur: frames = ((root, out, down), ...), a lock at every odd one. One closed mesh."""
    q = random.Random(seed)
    n = len(frames)
    V, U = [], []
    u = 0.0
    for i, (p, o, d) in enumerate(frames):
        p, o, d = v3(*p), v3(*o), v3(*d)
        if i:
            u += np.linalg.norm(p - v3(*frames[i - 1][0]))
        s = np.cross(o, d) * bias
        k = i % 2
        ll = l * (q.uniform(0.66, 1.26) if k else q.uniform(0.38, 0.5))
        side = s * ll + np.cross(o, d) * q.uniform(-0.26, 0.26) * l * k
        a = p + o * (thick * (1.25 if k else 0.7) + lift * ll * 0.45) + d * ll * 0.42 + side * 0.4
        b = p + o * lift * ll * (1.0 if k else 0.8) + d * ll + side
        V += [p, a, b]
        U += [(u, 0.0), (u, ll * 0.42), (u, ll)]
    if closed:
        u += np.linalg.norm(v3(*frames[0][0]) - v3(*frames[-1][0]))
    F, UV = [], []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        far = lambda c: (u if closed and j == 0 else U[3 * j][0], U[3 * j + c][1])
        for c in (0, 1):
            F.append([3 * i + c, 3 * i + c + 1, 3 * j + c + 1, 3 * j + c])
            UV.append([U[3 * i + c], U[3 * i + c + 1], far(c + 1), far(c)])
        F.append([3 * i, 3 * j, 3 * j + 2, 3 * i + 2])
        UV.append([U[3 * i], far(0), far(2), U[3 * i + 2]])
    if not closed:
        F += [[0, 2, 1], [3 * n - 3, 3 * n - 2, 3 * n - 1]]
        UV += [[U[0], U[2], U[1]], [U[-3], U[-2], U[-1]]]
    # painted in pieces taller than wide (a wide one would lose the grain of its far end on the atlas)
    m = Mesh()
    wide = max(2, 2 * int(l * 0.4 / max(1e-6, u / n)))
    parts = {}
    for f, t in zip(F, UV):
        parts.setdefault(min(q for q in f) // 3 // wide if len(f) == 4 and not (closed and max(f) - min(f) > 3 * n - 6) else (n - 1) // wide, []).append((f, t))
    for rows in parts.values():
        m.add(V, [f for f, _ in rows], [t for _, t in rows], [[0.8] * len(f) for f, _ in rows], "futro")
    return m.weld().outward()


@shared
def pelt(r, l, n=8, lift=0.4, thick=0.05, seed=1, bias=0.12):
    """A skirt of n locks round the Y axis from y=0 down to -l."""
    fr = []
    for i in range(2 * n):
        a = -TAU * i / (2 * n)
        fr.append(((r * math.cos(a), 0, r * math.sin(a)), (math.cos(a), 0, math.sin(a)), (0, -1, 0)))
    return fringe(tuple(fr), l, True, lift, thick, seed, bias)


def ruff(y, r, l, n=8, layers=2, lift=0.45, step=0.42, up=False):
    """A bush of black fur round a haft: skirts one over another, the lower ones wider. up = the locks stand up."""
    out = []
    for i in range(layers):
        k = 1 - 0.12 * i
        out.append(pelt(r, l, n, lift).scale(k, k, k).turn(y=i * 180 / n + 17 * i).move(0, i * l * step, 0))
    m = join(*out)
    if up:
        m.V[:, 1] *= -1
        m.flip()
    return m.move(0, y, 0)


@shared
def wolf(tris=430, gape=1.0):
    """A wolf's head of dark steel, about a stud long, looking at +Z, up +Y: bared fangs, moonstone eyes, a mane of steel locks."""
    dy, dz = -0.13 * gape, -0.02 * gape

    def f(x, y, z):
        x = np.abs(x)
        d = soft(egg(x, y, z, (0, 0.03, -0.02), (0.25, 0.23, 0.3)), rod(x, y, z, (0, 0.0, 0.16), (0, -0.055, 0.58), 0.135, 0.08), k=0.07)
        d = soft(d, rod(x, y, z, (0.05, 0.1, 0.3), (0.2, 0.17, 0.1), 0.045), rod(x, y, z, (0.16, -0.08, 0.12), (0.08, -0.09, 0.5), 0.06, 0.045), k=0.04)
        d = soft(d, egg(x, y, z, (0, -0.01, 0.63), (0.055, 0.045, 0.05)), k=0.02)
        jaw = soft(rod(x, y, z, (0.1, -0.13, 0.02), (0.03, -0.14 + dy, 0.47 + dz), 0.075, 0.042), rod(x, y, z, (0, -0.13, 0.02), (0, -0.15 + dy, 0.48 + dz), 0.06, 0.05), k=0.05)
        d = soft(d, jaw, egg(x, y, z, (0, -0.08, -0.2), (0.24, 0.24, 0.24)), k=0.04)
        return carve(d, egg(x, y, z, (0.135, 0.075, 0.27), (0.06, 0.036, 0.09), (0, 25, 0)), k=0.015)
    head = field(f, (-0.4, -0.5, -0.48), (0.4, 0.4, 0.74), "wilk", step=0.032, tris=tris)
    ear = leaf(0.4, 0.21, 0.05, "wilk", n=4, belly=0.3, edge="stal", bevel=0.35).turn(z=-14, y=-20).turn(x=-24).move(0.15, 0.14, -0.02)
    lock = lambda l, w: leaf(l, w, 0.035, "wilk", n=3, belly=0.3, edge="stal", bevel=0.3)
    mane = [lock(0.4, 0.17).turn(x=-34).turn(z=-a).move(0.2 * math.sin(math.radians(a)), 0.2 * math.cos(math.radians(a)) - 0.02, -0.08) for a in (78, 116)]
    tooth_ = spike(0.03, 0.15, "kiel", sides=4)
    small = spike(0.018, 0.07, "kiel", sides=3)
    low = join(tooth_.copy().scale(0.8).turn(x=-6).move(0.045, -0.13 + dy, 0.45 + dz), small.copy().move(0.075, -0.115 + dy * 0.8, 0.34))
    return join(head, mirror(join(ear, *mane)), lock(0.34, 0.16).turn(x=-46).move(0, 0.2, -0.08),
                mirror(join(tooth_.turn(x=184).move(0.062, -0.1, 0.52), copies(small, [dict(turn=(180, 0, 0), move=(0.09, -0.115, z)) for z in (0.42, 0.34, 0.26)]))),
                mirror(low),
                mirror(ball(0.04, "ksiezyc", sides=6, rings=4).scale(1, 0.75, 0.8).move(0.135, 0.072, 0.235)))


def sidehead(k, **kw):
    """The wolf's head looking to +X, its cheeks to +-Z."""
    return wolf(**kw).scale(k).turn(y=90)


def fangs(at, items, lean=0, turn=0):
    """Fangs on cords from one knot: items = [(cord length, spread degrees, fang length), ...]."""
    out = [ball(0.036, "hebel", sides=6, rings=4)]
    for l, s, k in items:
        out.append(join(sweep(line((0, 0, 0), (0, -l, 0), 2), 0.012, "hebel", sides=4, caps=(False, False)), ball(0.03, "okucie", sides=6, rings=4).move(0, -l, 0),
                        nail(k, k * 0.17, 0.4, "kiel").turn(z=180).move(0, -l, 0)).turn(z=s + lean))
    return join(*out).turn(y=turn).move(*at)


def haft(a, b, r, wraps=(), seed=1, mat="drewno"):
    """A wooden haft with bound stretches: wraps = [(from, to), ...]."""
    m = [sweep(line((0, a, 0), (0, b, 0), 9), r, mat, sides=9, caps=(True, True))]
    for p, q in wraps:
        m.append(sweep(line((0, p, 0), (0, q, 0), 3), r + 0.014, "skora", sides=9, caps=(True, True)))
    return join(*m)


def iron(*ys, r=0.1, h=0.08):
    return join(*[band(r, y, h, "okucie", sides=9) for y in ys])


@shared
def vinework(y0, y1, r, turns, w=0.026, mat="okucie"):
    """Two steel tendrils winding up a haft against each other."""
    n = max(8, int(turns * 9))
    return join(sweep(spiral(y0, y1, r, turns, n), w, mat, sides=4, flat=0.7), sweep(spiral(y0, y1, r, -turns, n, start=90), w, mat, sides=4, flat=0.7))


# ------------------------------------------------------------------------------------------------ one hand

SWORD = [(0.5, -0.13, 0.13, 0.06), (0.74, -0.13, 0.13, 0.06), (0.8, -0.235, 0.235, 0.058), (0.93, -0.17, 0.17, 0.057), (1.6, -0.18, 0.18, 0.052), (2.35, -0.165, 0.165, 0.045),
         (2.7, -0.125, 0.125, 0.04), (3.02, 0, 0, 0.01)]


def sword1h():
    return join(
        grip(-0.36, 0.36),
        # a ball of horn in a steel cup
        turned([(0.1, 0.02), (0.15, -0.02), (0.13, -0.07)], "okucie", at=(0, -0.34, 0)),
        ball(0.17, "pazur", at=(0, -0.51, 0), sides=10, rings=7, squash=0.9), turned([(0.08, 0.05), (0.075, 0), (0.0, -0.06)], "stal", at=(0, -0.65, 0), sides=6),
        # the guard: a waning moon of steel lying on its back, two claws driven into its horns
        plate(luna(0.35, 0.31, 0.13, 90), 0.08, "okucie", bevel=0.05, edge="stal").move(0, 0.7, 0),
        plate(poly([(-0.17, 0.34), (0.17, 0.34), (0.2, 0.44), (0.09, 0.62), (0, 0.86), (-0.09, 0.62), (-0.2, 0.44)]), 0.125, "okucie", bevel=0.04, sharp=False),
        mirror(horn([(0.14, 0.42, 0), (0.38, 0.5, 0), (0.6, 0.42, 0), (0.62, 0.14, 0)], 0.1, "pazur", n=10)),
        mirror(band(0.092, 0, 0.09, "okucie").turn(z=-78).move(0.25, 0.47, 0)), mirror(band(0.07, 0, 0.05, "okucie").turn(z=-92).move(0.42, 0.495, 0)),
        blade(SWORD, "stal", bevel=0.42, fuller=0.45, fuller_mat="okucie"),
    )


def saber_stations():
    st = []
    for i in range(17):
        s = i / 16
        c = 0.03 + 0.5 * math.sin(2.2 * s) - 0.82 * s ** 2.0
        w = 0.095 + 0.095 * math.sin(min(1, s / 0.62) * math.pi / 2) ** 2 if s < 0.62 else 0.19 * (1 - ((s - 0.62) / 0.38) ** 1.8)
        st.append((0.42 + 2.62 * s, c - w, c + w, 0.055 * (1 - 0.6 * s)))
    for k, d in ((5, 0.07), (7, 0.07), (9, 0.06)):  # wolf's teeth on the back
        st[k] = (st[k][0], st[k][1] - d, *st[k][2:])
    return st


def saber1h():
    return join(
        grip(-0.36, 0.32),
        # a paw of horn for a pommel: it bends to the edge like the grip of a hunting knife
        turned([(0.1, 0.02), (0.14, -0.02), (0.13, -0.08)], "okucie", at=(0, -0.34, 0)),
        plate(poly([(-0.12, -0.38), (0.14, -0.38), (0.24, -0.55), (0.12, -0.6), (0.02, -0.56), (-0.08, -0.61), (-0.2, -0.54)]), 0.12, "pazur", bevel=0.045, sharp=False),
        turned([(0.1, 0), (0.17, 0.03), (0.18, 0.08), (0.12, 0.15), (0.09, 0.17)], "okucie", at=(0, 0.31, 0), sides=10),
        blade(saber_stations(), "stal", single=True, bevel=0.75),
        plate(poly([(-0.07, 0.42), (0.13, 0.42), (0.16, 0.62), (0.1, 0.72), (0.12, 0.98), (0.02, 0.72), (-0.05, 0.62)]), 0.068, "okucie", bevel=0.02, sharp=False),
        # the bow of the guard: one great claw from the blade to the pommel
        horn([(0.06, 0.39, 0), (0.36, 0.35, 0), (0.5, 0.06, 0), (0.41, -0.26, 0), (0.17, -0.45, 0)], 0.095, "pazur", power=0.32, n=13, sides=8),
        band(0.1, 0, 0.09, "okucie").turn(z=-98).move(0.19, 0.4, 0),
        band(0.08, 0, 0.06, "okucie").turn(z=178).move(0.485, 0.04, 0),
        claw(0.5, 0.085, bend=-0.75).turn(z=62).move(-0.06, 0.39, 0), band(0.08, 0, 0.07, "okucie").turn(z=66).move(-0.16, 0.42, 0),
    )


def axe1h():
    return join(
        haft(-0.32, 1.45, 0.09, [(-0.32, 0.5)]),
        star_pommel(-0.27, 0.13), iron(0.52, 0.92), vinework(0.58, 0.88, 0.1, 0.8),
        ruff(1.16, 0.1, 0.3, 8, 2),
        turned([(0.12, 0), (0.18, 0.05), (0.16, 0.12), (0.18, 0.5), (0.13, 0.58), (0.09, 0.64), (0.05, 0.7), (0, 0.86)], "okucie", at=(0, 1.22, 0), sides=8),
        # the blade is the moon in its last quarter
        plate(axehead(1.0, -74, 50, neck=0.36, waist=0.15, pinch=1.15, n=15), 0.065, "okucie", bevel=0.12, edge="stal").move(-0.03, 1.54, 0),
        plate(poly([(0.02, -0.2), (0.34, -0.11), (0.44, 0.0), (0.34, 0.11), (0.02, 0.2)]), 0.1, "okucie", bevel=0.04, sharp=False).move(0.05, 1.54, 0),
        copies(nail(0.3, 0.05, 0.5).turn(z=-90), [dict(move=(0.1, 1.54 + y, 0.07 * s)) for y in (0.09, -0.09) for s in (1, -1)]),
        # a great claw for a beak, a dew claw under it
        horn([(-0.06, 1.62, 0), (-0.34, 1.88, 0), (-0.62, 1.82, 0), (-0.74, 1.5, 0)], 0.155, "pazur", n=11, sides=8), band(0.145, 0, 0.12, "okucie").turn(z=50).move(-0.2, 1.75, 0),
        claw(0.32, 0.07, bend=0.7).turn(z=96).move(-0.12, 1.38, 0),
    )


def mace1h():
    flange = poly([(0.06, 0.02), (0.2, 0.04), (0.34, 0.3), (0.56, 0.52), (0.4, 0.58), (0.3, 0.94), (0.2, 0.76), (0.06, 0.72)])
    return join(
        haft(-0.32, 1.35, 0.09, [(-0.34, 0.5)]),
        star_pommel(-0.27, 0.15), iron(0.53, 0.86), vinework(0.58, 0.82, 0.1, 0.6), ruff(1.02, 0.1, 0.27, 8, 2),
        turned([(0.1, 0), (0.17, 0.05), (0.14, 0.14), (0.2, 0.24), (0.14, 0.3)], "okucie", at=(0, 1.02, 0), sides=9),
        ring(plate(flange, 0.05, "stal", bevel=0.05).move(0, 1.26, 0), 6),
        turned([(0.12, 0), (0.17, 0.1), (0.13, 0.6), (0.1, 0.72), (0.07, 0.78), (0, 1.04)], "okucie", at=(0, 1.26, 0), sides=6, phase=30),
        # claws reach up between the flanges and turn out like an opening paw
        ring(claw(0.56, 0.095, bend=0.75).turn(z=-58).move(0.13, 1.22, 0), 6, start=30),
    )


def flail1h():
    c = v3(0.56, 1.3, 0)
    R = 0.32
    top = curve([(0, 1.06, 0), (-0.02, 1.52, 0), (0.18, 1.92, 0), (0.46, 1.92, 0), (0.56, 1.6, 0)], 14)
    one = join(claw(0.36, 0.1, bend=0.7), turned([(0.12, -0.03), (0.13, 0.02), (0.085, 0.07)], "okucie", sides=7))

    def put(a, b):
        a, b = math.radians(a), math.radians(b)
        d = v3(math.cos(b) * math.cos(a), math.sin(b), math.cos(b) * math.sin(a))
        # they all hook downwards, as if the ball fell on its prey
        return lambda m: m.point(d, c + d * (R - 0.01), up=np.cross((0, -1, 0.02), d) * -1)
    return join(
        haft(-0.24, 0.9, 0.09, [(-0.24, 0.52)]),
        star_pommel(-0.18, 0.13), iron(0.55), ruff(0.86, 0.1, 0.24, 8, 2),
        turned([(0.1, 0), (0.16, 0.05), (0.13, 0.12), (0.15, 0.22), (0.08, 0.28), (0, 0.29)], "okucie", at=(0, 0.8, 0), sides=8),
        torus(0.07, 0.025, "stal", at=(0, 1.12, 0), axis="z", n=10, sides=5),
        chain(top, "stal", link=0.17, r=0.034),
        ball(R, "stal", at=c, sides=14, rings=8),
        *[torus(R + 0.004, 0.036, "okucie", at=c, axis=x, n=16, sides=4) for x in ("y", "x")],
        turned([(0.13, 0), (0.1, 0.05), (0.05, 0.1)], "stal", at=c + v3(0, R - 0.02, 0), sides=8),
        copies(one, [put(72 * i + 20, 8) for i in range(5)] + [put(90 * i + 50, -48) for i in range(4)]),
    )


def scepter():
    y = 1.56
    return join(
        haft(-0.34, 1.1, 0.085, [(-0.3, 0.42), (0.62, 0.84)]),
        turned([(0.08, 0.03), (0.13, -0.02), (0.1, -0.12), (0.12, -0.18), (0, -0.36)], "okucie", at=(0, -0.3, 0), sides=6),
        iron(0.44, 0.6, 0.86, r=0.088),
        turned([(0.09, 0), (0.14, 0.05), (0.1, 0.13), (0.18, 0.24), (0.13, 0.32)], "okucie", at=(0, 0.98, 0), sides=8),
        moon(0.215, y),
        # a crescent moon holds the full one: thick at the back, its horns close over it
        plate(luna(0.46, 0.36, 0.17, 12), 0.075, "okucie", bevel=0.05, edge="stal").move(0.0, y, 0),
        ring(nail(0.2, 0.05, 0.4).turn(z=-90).move(0.42, 0, 0), 4, axis="z", start=120, arc=132).move(0, y, 0),
        # and three claws from the cheeks
        *[claw(0.6, 0.075, bend=-0.95).turn(z=-38).move(0.12, 1.22, 0).turn(y=a) for a in (75, -75)],
        claw(0.42, 0.07, bend=-0.8).turn(z=-58).move(0.12, 1.22, 0),
        fangs((0.1, 0.92, 0.03), [(0.12, 14, 0.17), (0.2, 34, 0.2)], lean=8),
    )


def wand():
    w = sweep(curve([(0, 0.3, 0), (0.03, 0.6, 0.02), (-0.03, 0.9, -0.02), (0.02, 1.12, 0)], 9), lambda t: 0.08 - 0.02 * t, "drewno", sides=7)
    return join(
        grip(-0.3, 0.3, 0.092),
        ring(horn([(0.09, 0.28, 0), (0.13, 0.6, 0.06), (0.06, 1.05, 0.1)], 0.035, "drewno", n=7, sides=5), 3),
        turned([(0.09, 0.02), (0.13, -0.02), (0.12, -0.08), (0.08, -0.12), (0.1, -0.16), (0, -0.22)], "okucie", at=(0, -0.26, 0), sides=8),
        ruff(0.44, 0.09, 0.19, 8, 2, lift=0.45),
        w,
        turned([(0.07, 0), (0.1, 0.04), (0.08, 0.12), (0.12, 0.2), (0.09, 0.26)], "okucie", at=(0, 0.92, 0), sides=7),
        # one dew claw bent over a drop of moonlight, three small ones under it
        horn([(-0.03, 1.08, 0), (-0.13, 1.28, 0), (-0.02, 1.48, 0), (0.24, 1.5, 0), (0.34, 1.36, 0)], 0.125, "pazur", n=12, sides=8),
        moon(0.105, 1.3, 0.11, 10, 7),
        ring(nail(0.26, 0.045, -0.5).turn(z=-26).move(0.08, 1.1, 0), 3, start=-60, arc=120),
    )


# ------------------------------------------------------------------------------------------------ two hands

SWORD2 = [(1.12, -0.13, 0.13, 0.07), (1.5, -0.13, 0.13, 0.07), (1.62, -0.33, 0.33, 0.066), (1.76, -0.185, 0.185, 0.064), (2.6, -0.2, 0.2, 0.058), (3.4, -0.18, 0.18, 0.05),
          (3.85, -0.135, 0.135, 0.045), (4.24, 0, 0, 0.01)]


def sword2h():
    # two wolves back to back for a guard: they snarl to either side of the blade
    head = sidehead(0.6).turn(z=8).move(0.4, 1.14, 0)
    return join(
        grip(-0.72, 0.98, 0.098),
        star_pommel(-0.7, 0.18), iron(-0.6, 0.42, 0.9),
        plate(poly([(-0.17, 0.92), (0.17, 0.92), (0.24, 1.06), (0.16, 1.26), (-0.16, 1.26), (-0.24, 1.06)]), 0.13, "okucie", bevel=0.045, sharp=False),
        mirror(sweep(curve([(0.1, 1.05, 0), (0.24, 1.1, 0), (0.42, 1.14, 0)], 4), [0.13, 0.115, 0.13], "okucie", sides=8)),
        mirror(head), mirror(claw(0.4, 0.075, bend=-0.75).turn(z=-150).move(0.3, 1.04, 0)),
        copies(join(ball(0.085, "ksiezyc", sides=10, rings=6).scale(1, 1, 0.6), torus(0.092, 0.022, "stal", axis="z", n=12, sides=5)), [dict(move=(0, 1.1, 0.13)), dict(move=(0, 1.1, -0.13))]),
        blade(SWORD2, "stal", bevel=0.4, fuller=0.45, fuller_mat="okucie"),
    )


def axe2h():
    y = 2.72
    return join(
        haft(-0.68, 2.5, 0.095, [(-0.66, 0.5), (0.62, 1.2), (1.72, 1.96)]),
        star_pommel(-0.64, 0.17), iron(0.56, 1.24, 1.68, 2.0, r=0.1), vinework(1.3, 1.64, 0.105, 0.9), ruff(2.28, 0.105, 0.33, 9, 2),
        turned([(0.13, 0), (0.2, 0.06), (0.17, 0.14), (0.2, 0.22), (0.2, 0.66), (0.16, 0.74), (0.19, 0.84), (0.1, 0.92)], "okucie", at=(0, 2.28, 0), sides=8),
        # two half moons back to back, their horns nearly closing
        mirror(plate(axehead(1.06, -66, 66, neck=0.4, waist=0.17, pinch=1.0, n=17), 0.075, "okucie", bevel=0.12, edge="stal").move(0.04, y, 0)),
        # four claws spread between them, one stands on top
        mirror(claw(0.5, 0.1, bend=0.8).turn(z=-40).move(0.1, y + 0.3, 0)), mirror(claw(0.42, 0.085, bend=-0.8).turn(z=-138).move(0.12, y - 0.3, 0)),
        claw(0.46, 0.12, bend=0.0).move(0, 3.14, 0), band(0.115, 3.16, 0.08, "okucie"),
        copies(join(ball(0.12, "ksiezyc", sides=12, rings=7).scale(1, 1, 0.6), torus(0.13, 0.03, "stal", axis="z", n=14, sides=5)), [dict(move=(0, y, 0.19)), dict(move=(0, y, -0.19))]),
        fangs((0.11, 1.98, 0.03), [(0.14, 6, 0.2), (0.24, 22, 0.24), (0.16, 40, 0.18)]),
    )


def hammer2h():
    y = 3.06
    head = plate(poly([(0.1, -0.26), (0.52, -0.26), (0.62, -0.36), (0.84, -0.36), (0.84, 0.36), (0.62, 0.36), (0.52, 0.26), (0.1, 0.26)]), 0.33, "okucie", bevel=0.07, sharp=False, rim=0.27)
    slab = plate(poly([(-0.13, -0.17), (0.13, -0.17), (0.17, 0), (0.13, 0.17), (-0.13, 0.17), (-0.17, 0)]), 0.035, "stal", bevel=0.03, sharp=False, rim=0.012, back=False)
    return join(
        haft(-0.62, 2.8, 0.095, [(-0.62, 0.5), (0.62, 1.2), (1.9, 2.14)]),
        star_pommel(-0.58, 0.18), iron(0.56, 1.24, 1.86, 2.18, r=0.1), vinework(1.3, 1.8, 0.105, 1.3), ruff(2.66, 0.11, 0.34, 9, 2),
        turned([(0.12, 0), (0.2, 0.06), (0.17, 0.16), (0.2, 0.24)], "okucie", at=(0, 2.6, 0), sides=8),
        # a block of steel one way, a snarling wolf the other
        plate(poly([(-0.2, -0.3), (0.2, -0.3), (0.24, 0.0), (0.2, 0.32), (0.1, 0.4), (-0.1, 0.4), (-0.2, 0.3)]), 0.28, "okucie", bevel=0.05, sharp=False, rim=0.23).move(0, y, 0),
        head.move(0.08, y, 0), copies(slab, [lambda c: c.move(0.4, y, 0.32), lambda c: c.turn(y=180).move(0.4, y, -0.32)]),
        plate(box(-0.34, -0.34, 0.34, 0.34), 0.05, "stal", bevel=0.05, sharp=False, rim=0.03).turn(y=90).move(0.94, y, 0),
        wolf().scale(1.02).turn(y=-90).move(-0.3, y + 0.04, 0),
        ruff(0, 0.2, 0.26, 9, 1, lift=0.7).turn(z=-90).move(-0.16, y, 0),
        # its claws lie over the head
        copies(claw(0.52, 0.095, bend=0.8), [dict(turn=(0, 0, -22), move=(x, y + 0.36, z)) for x, z in ((0.0, 0), (0.05, 0.17), (0.05, -0.17))]),
        fangs((0.11, 2.12, 0.03), [(0.14, 6, 0.2), (0.24, 24, 0.24)]),
    )


def spear2h():
    return join(
        haft(-1.72, 2.8, 0.084, [(-0.42, 0.42), (0.6, 1.2), (1.9, 2.1)]),
        turned([(0.085, 0.05), (0.12, 0), (0.09, -0.08), (0.12, -0.14), (0.06, -0.3), (0, -0.44)], "okucie", at=(0, -1.62, 0), sides=6),
        ring(nail(0.24, 0.045, 0.6).turn(z=-158).move(0.09, -1.64, 0), 3),
        iron(-0.44, 0.44, 0.6, 1.22, 1.88, 2.12, r=0.088, h=0.07), ruff(2.62, 0.095, 0.4, 8, 3, step=0.36),
        turned([(0.09, 0), (0.14, 0.05), (0.1, 0.14), (0.14, 0.26), (0.09, 0.42)], "okucie", at=(0, 2.56, 0), sides=8),
        # the point rises through a new moon
        leaf(1.18, 0.42, 0.075, "okucie", edge="stal", bevel=0.55, belly=0.34).move(0, 2.96, 0),
        plate(luna(0.48, 0.47, 0.19, 90), 0.055, "okucie", bevel=0.06, edge="stal").move(0, 3.26, 0),
        mirror(claw(0.34, 0.065, bend=0.8).turn(z=-112).move(0.08, 2.9, 0)),
        fangs((0.09, 1.86, 0.02), [(0.1, 4, 0.18), (0.18, 20, 0.22)]),
    )


def crooked(a, b, r, seed, k=0.06):
    """A grown staff: straight round the grip, crooked above and below."""
    q = random.Random(seed)
    pts = [(q.uniform(-k, k), a, q.uniform(-k, k)), (q.uniform(-k, k) * 0.7, a * 0.62, q.uniform(-k, k) * 0.7), (0, -0.6, 0), (0, 0.6, 0),
           (q.uniform(-k, k), 0.6 + (b - 0.6) * 0.35, q.uniform(-k, k)), (q.uniform(-k, k), 0.6 + (b - 0.6) * 0.7, q.uniform(-k, k)), (0, b, 0)]
    return sweep(curve(pts, 20), lambda t: r * (0.8 + 0.25 * t), "drewno", sides=8)


def staff():
    # a paw: five claws of different length close over the full moon
    paw = [horn([(0.1, 2.72, 0), (0.34, 2.94, 0), (0.4, 2.94 + l * 0.5, 0), (0.2, 2.9 + l, 0)], 0.115, "pazur", n=9, sides=7).turn(y=a) for l, a in ((0.72, 20), (0.8, 92), (0.8, -52), (0.6, 160), (0.6, -120))]
    return join(
        crooked(-1.86, 2.6, 0.1, 3, 0.09),
        sweep(line((0, -0.55, 0), (0, 0.55, 0), 3), 0.106, "skora", sides=9),
        turned([(0.09, 0.04), (0.12, -0.04), (0.08, -0.14), (0, -0.34)], "okucie", at=(0.0, -1.78, 0), sides=6),
        # roots wind up the shaft and let go of it here and there
        sweep(spiral(0.7, 2.62, lambda t: 0.12 + 0.03 * math.sin(9 * t), 2.6, 26), 0.04, "drewno", sides=5),
        nail(0.26, 0.04, 0.6, "drewno").turn(z=-52).move(0.1, 1.5, 0), nail(0.3, 0.045, 0.6, "drewno").turn(z=44).move(-0.08, 1.98, 0), nail(0.22, 0.035, 0.6, "drewno").turn(z=48).move(-0.06, -1.1, 0),
        iron(0.58, -0.58, r=0.108, h=0.1), ruff(2.52, 0.13, 0.42, 9, 3, step=0.34),
        turned([(0.12, 0), (0.19, 0.08), (0.15, 0.18), (0.2, 0.28), (0.12, 0.36)], "okucie", at=(0, 2.48, 0), sides=8),
        moon(0.27, 3.16), *paw,
        fangs((0.13, 1.78, 0.02), [(0.12, 4, 0.18), (0.2, 22, 0.22)]),
    )


def runestaff():
    # a wolf howls at the moon it carries between its jaws
    return join(
        haft(-1.9, 2.5, 0.092, [(-0.55, 0.55), (1.3, 1.6)]),
        turned([(0.09, 0.06), (0.14, 0), (0.1, -0.1), (0.13, -0.18), (0.06, -0.32), (0, -0.44)], "okucie", at=(0, -1.8, 0), sides=6),
        *[band(0.095, y, 0.13, "okucie", sides=8) for y in (-1.5, -1.0, -0.6, 0.6, 1.2, 1.7)], vinework(-1.42, -1.08, 0.1, 0.8), vinework(0.7, 1.12, 0.1, 0.9), vinework(1.78, 2.1, 0.1, 0.8),
        ruff(2.36, 0.13, 0.42, 9, 3, step=0.34), ruff(2.58, 0.2, 0.3, 9, 1, lift=0.5),
        sweep(curve([(0, 2.3, 0), (-0.01, 2.6, 0), (0.06, 2.86, 0)], 5), [0.13, 0.19, 0.21, 0.23, 0.22], "wilk", sides=9),
        wolf(560, 1.9).scale(0.98).turn(x=-50).turn(y=90).move(0.08, 2.92, 0),
        moon(0.2, 3.27, 0.7),
        fangs((0.13, 2.1, 0.04), [(0.12, 6, 0.2), (0.22, 24, 0.24), (0.14, 40, 0.18)]),
    )


def holystaff():
    # the sun of claws faces forwards (+X): long and short by turns round a steel ring
    rays = join(ring(claw(0.56, 0.095, bend=0.8).move(0, 0.29, 0), 7, axis="z"), ring(nail(0.3, 0.055, bend=0.7).move(0, 0.31, 0), 7, axis="z", start=360 / 14))
    disc_ = join(torus(0.29, 0.065, "stal", axis="z", n=20, sides=6), plate(luna(0.28, 0.235, 0.075, 200), 0.09, "srebro", bevel=0.03, sharp=False), turned([(0.27, -0.03), (0.27, 0.03), (0, 0.035)], "okucie", sides=14).turn(x=90),
                 turned([(0.27, -0.03), (0.27, 0.03), (0, 0.035)], "okucie", sides=14).turn(x=-90), moon(0.205, -0.015, -0.045), rays)
    return join(
        haft(-1.86, 2.5, 0.09, [(-0.55, 0.55), (1.5, 1.72)]),
        turned([(0.09, 0.05), (0.14, -0.02), (0.1, -0.14), (0.05, -0.3), (0, -0.36)], "okucie", at=(0, -1.76, 0), sides=8), ring(nail(0.28, 0.05, 0.7).turn(z=-150).move(0.1, -1.72, 0), 4),
        iron(0.58, -0.58, 1.48, 1.74, r=0.095), vinework(0.68, 1.4, 0.1, 1.5),
        ruff(2.3, 0.1, 0.36, 8, 2),
        turned([(0.1, 0), (0.17, 0.07), (0.11, 0.18), (0.16, 0.32), (0.1, 0.46)], "okucie", at=(0, 2.26, 0), sides=8),
        disc_.turn(y=90).move(0, 3.06, 0),
        fangs((0.05, 1.86, 0.1), [(0.08, -8, 0.18), (0.16, 8, 0.22)], turn=-70),
    )


# ------------------------------------------------------------------------------------------------ bows

SHORT = [(0, 0.3), (0.16, 0.52), (0.24, 0.82), (0.08, 1.12), (-0.26, 1.28), (-0.46, 1.44), (-0.46, 1.62)]
BOW = [(0, 0.3), (0.12, 0.55), (0.12, 0.95), (-0.04, 1.34), (-0.32, 1.64), (-0.52, 1.84), (-0.58, 2.02)]
LONG = [(0, 0.3), (0.05, 0.7), (0.05, 1.2), (-0.08, 1.66), (-0.32, 2.04), (-0.54, 2.32), (-0.6, 2.54)]


def cuffs(P, places, r, h=0.09):
    """Steel collars across a limb: places = shares of the path."""
    out = []
    for t in places:
        i = min(len(P) - 2, max(1, int(round(t * (len(P) - 1)))))
        out.append(lambda c, i=i: c.point(P[i + 1] - P[i - 1], P[i]))
    return copies(turned([(r * 0.85, -h / 2), (r * 1.15, -h * 0.4), (r * 1.2, h * 0.4), (r * 0.85, h / 2)], "okucie", sides=8), out)


def shortbow():
    # stout: each limb a crescent of steel on black wood, a hooked claw for a tip
    P = curve(SHORT, 15)
    back = poly([(0.02, 0.36), (0.26, 0.46), (0.44, 0.66), (0.5, 0.9), (0.4, 1.14), (0.16, 1.34), (-0.16, 1.44), (0.0, 1.22), (0.1, 1.04), (0.14, 0.82), (0.08, 0.58)])
    one = join(
        sweep(P, [0.12, 0.105, 0.09, 0.08, 0.075, 0.075, 0.072, 0.066], "drewno", sides=8, flat=0.7, up=(0, 0, 1)),
        plate(back, 0.06, "okucie", bevel=0.06, edge="stal"),
        cuffs(P, (0.07,), 0.115, 0.12), cuffs(P, (0.62, 0.72), 0.085, 0.06),
        horn([(-0.46, 1.5, 0), (-0.48, 1.68, 0), (-0.34, 1.78, 0), (-0.18, 1.72, 0), (-0.14, 1.56, 0)], 0.1, "pazur", n=10), cuffs(P, (0.92,), 0.082, 0.1),
        nail(0.3, 0.06, 0.6).turn(z=-72).move(0.42, 0.86, 0),
    )
    return join(grip(-0.32, 0.32, 0.108), mirror(one, "y"), strand([(-0.47, -1.6, 0), (-0.47, 1.6, 0)], 0.013, "ciecwa"))


def bow():
    # each limb two claws grown one out of the other, the barbs of the lower stand free
    P = curve(BOW, 17)
    one = join(
        horn([(0, 0.3, 0), (0.15, 0.56, 0), (0.15, 0.95, 0), (0.05, 1.28, 0), (0.12, 1.52, 0)], 0.125, "pazur", n=12, sides=8, power=0.6),
        sweep(P[6:], [0.085, 0.08, 0.072, 0.064, 0.055, 0.05], "drewno", sides=8, flat=0.8, up=(0, 0, 1)),
        sweep(P[4:8], [0.1, 0.12, 0.115, 0.095], "okucie", sides=8), cuffs(P, (0.25, 0.5), 0.1, 0.07), cuffs(P, (0.06,), 0.118, 0.12), cuffs(P, (0.75,), 0.066, 0.08),
        plate(poly([(0.1, 0.44), (0.32, 0.62), (0.42, 0.92), (0.26, 0.8), (0.14, 0.74)]), 0.04, "stal", bevel=0.05),
        horn([(-0.5, 1.8, 0), (-0.6, 2.02, 0), (-0.52, 2.16, 0), (-0.36, 2.14, 0), (-0.3, 2.02, 0)], 0.075, "pazur", n=9), cuffs(P, (0.88,), 0.058, 0.08),
        nail(0.26, 0.05, 0.6).turn(z=-22).move(-0.12, 1.5, 0),
    )
    return join(grip(-0.32, 0.32, 0.1), mirror(one, "y"), strand([(-0.575, -1.95, 0), (-0.575, 1.95, 0)], 0.012, "ciecwa"))


def longbow():
    # slender black wood, bound in fur and thin steel; the tips are open crescents
    P = curve(LONG, 17)
    one = join(
        sweep(P, lambda t: 0.1 - 0.052 * t, "drewno", sides=8, flat=0.8, up=(0, 0, 1)),
        ruff(0.64, 0.095, 0.24, 7, 2, lift=0.35), cuffs(P, (0.06, 0.24, 0.3), 0.098, 0.06), cuffs(P, (0.5, 0.56, 0.62), 0.075, 0.04), cuffs(P, (0.88,), 0.056, 0.1),
        plate(luna(0.17, 0.155, 0.075, 160), 0.035, "okucie", bevel=0.035, edge="stal").move(-0.62, 2.56, 0),
        nail(0.22, 0.04, 0.5).turn(z=-46).move(0.06, 1.44, 0), nail(0.2, 0.036, 0.5).turn(z=-34).move(-0.12, 1.86, 0),
    )
    return join(grip(-0.32, 0.32, 0.1), mirror(one, "y"), strand([(-0.6, -2.46, 0), (-0.6, 2.46, 0)], 0.012, "ciecwa"),
                fangs((-0.56, 2.3, 0.0), [(0.1, -12, 0.18), (0.18, 4, 0.22), (0.12, 20, 0.16)]))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

BOX = [(1, 0.55), (0.55, 1), (-0.55, 1), (-1, 0.55), (-1, -0.55), (-0.55, -1), (0.55, -1), (1, -0.55)]


def across(m):
    """A piece drawn in XY as (across, forwards) laid flat, its face up (+X)."""
    return m.turn(y=90)


def stock(k, drop, fat):
    """The butt behind the hand: black wood, a saddle of hide, a steel heel."""
    p = lambda t: v3(-0.02 - drop * t ** 1.4, (-0.24 - 0.44 * t) * k, 0)

    def one(a, b, mat, x):
        return sweep([p(a + (b - a) * i / 2) for i in range(3)], lambda t: 0.1 + (fat - 0.1) * (a + (b - a) * t) ** 1.3 + x, mat, section=BOX, up=(0, 0, 1), flat=0.72)
    return join(one(0, 1, "drewno", 0), one(0.12, 0.62, "hebel", 0.018), one(0.6, 0.68, "okucie", 0.024), one(0.88, 1.03, "okucie", 0.028))


def crossbow():
    # light: the whole prod is one new moon
    prod = crescent(1.08, 0.17, 12, 168, 21)
    return join(
        sweep(line((-0.02, -0.25, 0), (-0.02, 0.28, 0), 3), 0.1, "skora", sides=10),
        stock(1.0, 0.13, 0.19), iron(0.29, r=0.1, h=0.08).move(-0.02, 0, 0),
        plate(poly([(-0.13, 0.3), (0.07, 0.3), (0.07, 1.46), (-0.08, 1.46), (-0.14, 1.16), (-0.1, 0.8)]), 0.085, "drewno", bevel=0.03, sharp=False, rim=0.06),
        copies(plate(poly([(0.06, 0.32), (0.13, 0.38), (0.13, 1.44), (0.06, 1.5)]), 0.022, "stal", bevel=0.01, sharp=False), [dict(move=(0, 0, 0.055)), dict(move=(0, 0, -0.055))]),
        plate(poly([(-0.15, 1.18), (0.1, 1.18), (0.14, 1.28), (0.12, 1.48), (-0.08, 1.5), (-0.17, 1.36)]), 0.12, "okucie", bevel=0.03, sharp=False, rim=0.09),
        across(plate(prod, 0.045, "okucie", bevel=0.05, edge="stal", sharp=False, rim=0.02)).move(0.01, 0.38, 0),
        mirror(join(band(0.045, 0, 0.09, "okucie", sides=8).turn(x=22).move(0.01, 0.74, 1.0), claw(0.3, 0.055, bend=0.8).turn(y=-90).turn(x=150).move(0.01, 0.72, 1.02)), "z"),
        mirror(claw(0.34, 0.06, bend=0.5).turn(y=-90).turn(x=14).move(0.03, 1.42, 0.085), "z"),
        strand([(0.05, 0.68, 1.02), (0.13, 0.5, 0.0), (0.05, 0.68, -1.02)], 0.013, "ciecwa"),
        turned([(0.05, -0.06), (0.06, 0), (0.05, 0.06)], "stal", axis=(0, 0, 1), at=(0.11, 0.47, 0), sides=8),
        turned([(0.02, 0), (0.02, 0.9), (0.05, 0.93), (0, 1.12)], "stal", at=(0.14, 0.5, 0), sides=4),
        horn([(-0.1, 0.5, 0), (-0.26, 0.46, 0), (-0.32, 0.3, 0)], 0.055, "pazur", n=6),
        ruff(0.0, 0.105, 0.2, 7, 1, lift=0.4).scale(1, 1, 0.8).turn(x=180).move(-0.02, 0.36, 0),
    )


def heavycrossbow():
    # broad stepped steel, a wolf's head under the muzzle, fingers of claws at the ends
    wing = poly([(0.1, 1.44), (0.5, 1.4), (0.86, 1.2), (1.08, 0.9), (1.2, 0.86), (1.24, 1.02), (1.02, 1.36), (0.8, 1.5), (0.74, 1.62), (0.64, 1.57), (0.42, 1.66), (0.36, 1.76), (0.28, 1.69), (0.1, 1.7)])
    body = poly([(-0.19, 0.32), (0.1, 0.32), (0.1, 1.54), (-0.12, 1.54), (-0.18, 1.3), (-0.13, 0.9)])
    crank = [v3(-0.02, 0.62, 0.16), v3(-0.02, 0.62, 0.42), v3(-0.24, 0.52, 0.43), v3(-0.24, 0.52, 0.64)]
    paw = join(*[claw(l, 0.06, bend=0.75).turn(y=-90).turn(x=a).move(0, y, z) for l, a, y, z in ((0.4, 168, 0.9, 1.2), (0.36, 138, 0.96, 1.22), (0.3, 104, 1.05, 1.21))])
    return join(
        sweep(line((-0.02, -0.26, 0), (-0.02, 0.32, 0), 3), 0.106, "skora", sides=10),
        stock(1.24, 0.2, 0.25), iron(0.32, r=0.106, h=0.09).move(-0.02, 0, 0),
        mirror(copies(nail(0.24, 0.045, 0.4), [dict(turn=(0, -90, 0), move=(x, -0.66, 0.155)) for x in (-0.12, -0.2, -0.28)]), "z"),
        plate(body, 0.12, "drewno", bevel=0.035, sharp=False, rim=0.085),
        across(plate(poly([(-0.075, 0.36), (0.075, 0.36), (0.075, 1.54), (0.05, 1.62), (-0.05, 1.62), (-0.075, 1.54)]).difference(box(-0.022, 0.6, 0.022, 1.95)), 0.05, "stal", bevel=0.012, sharp=False, rim=0.035)).move(0.12, 0, 0),
        plate(poly([(-0.2, 0.44), (0.11, 0.44), (0.12, 0.52), (0.12, 0.74), (0.11, 0.8), (-0.2, 0.8)]), 0.16, "okucie", bevel=0.03, sharp=False, rim=0.13),
        plate(poly([(-0.19, 1.3), (0.12, 1.3), (0.15, 1.42), (0.13, 1.56), (-0.12, 1.6), (-0.22, 1.5)]), 0.15, "okucie", bevel=0.03, sharp=False, rim=0.12),
        across(mirror(plate(wing, 0.055, "okucie", bevel=0.055, edge="stal", sharp=False, rim=0.025))),
        wolf().scale(0.55).turn(y=90).turn(z=90).turn(y=90).move(-0.03, 1.72, 0),
        mirror(join(paw, band(0.1, 0, 0.1, "okucie", sides=8).turn(x=26).move(0, 1.0, 1.15)), "z"),
        strand([(0.07, 0.94, 1.14), (0.18, 0.72, 0.0), (0.07, 0.94, -1.14)], 0.018, "ciecwa"),
        turned([(0.05, -0.07), (0.07, 0), (0.05, 0.07)], "stal", axis=(0, 0, 1), at=(0.14, 0.68, 0), sides=8),
        turned([(0.028, 0), (0.028, 0.86), (0.06, 0.89), (0, 1.04)], "stal", at=(0.185, 0.7, 0), sides=4),
        # the windlass
        turned([(0.15, 0.0), (0.15, 0.04), (0.09, 0.06), (0.09, 0.16), (0.13, 0.18), (0.13, 0.21), (0, 0.22)], "okucie", axis=(0, 0, 1), at=(-0.02, 0.62, 0.15), sides=10),
        sweep(crank, 0.03, "stal", sides=6), sweep(line(crank[3] - v3(0, 0, 0.12), crank[3] + v3(0, 0, 0.05), 2), 0.052, "drewno", sides=7),
        horn([(-0.14, 0.5, 0), (-0.32, 0.46, 0), (-0.38, 0.28, 0)], 0.065, "pazur", n=6),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def shield():
    R = 1.02
    n = 5
    planks = []
    for i in range(n):
        a, b = -R + 2 * R * i / n + 0.008, -R + 2 * R * (i + 1) / n - 0.008
        planks.append(plate(disc(R - 0.05, 30).intersection(box(a, -2, b, 2)), 0.05, "drewno", bevel=0.018, sharp=False, rim=0.035))
    # the rim: a broad crescent, thickest below; its points run up under the pelt
    rim = disc(R, 36).difference(affinity.translate(disc(R - 0.17, 36), 0, 0.075))
    bent = lambda m: m.warp(lambda V: V + np.stack([V[:, 0] * 0, V[:, 0] * 0, 0.12 * np.sin(np.clip((V[:, 1] - 0.24) * 5.5, 0, 3.6))], 1))
    face = join(
        *planks,
        plate(rim, 0.085, "okucie", bevel=0.03, edge="stal", sharp=False, rim=0.06),
        ring(turned([(0.045, 0), (0.035, 0.03), (0, 0.045)], "stal", sides=6).turn(x=90).move(0, -R + 0.1, 0.08), 8, axis="z", start=-105, arc=210),
        ring(plate(poly([(0, 1.2), (0.14, 0.96), (0.07, 0.68), (0, 0.54), (-0.07, 0.68), (-0.14, 0.96)]), 0.12, "stal", bevel=0.05), 3, axis="z", start=90, arc=180),
        # the boss: a moon in a ring of claws
        turned([(0.36, 0), (0.34, 0.08), (0.25, 0.12), (0.2, 0.13)], "okucie", sides=16).turn(x=90).move(0, 0, 0.04),
        torus(0.225, 0.03, "stal", at=(0, 0, 0.17), axis="z", n=18, sides=5),
        moon(0.21, 0.0, 0.0, 16, 8).scale(1, 1, 0.8).move(0, 0, 0.13),
        ring(bent(claw(0.44, 0.1, bend=0.75).move(0, 0.24, 0.1)), 8, axis="z", start=22.5),
    )
    # a black pelt over the upper rim, the wolf's own head in steel holds it
    hair = []
    for k, (rr, l, z) in enumerate(((R - 0.03, 0.36, 0.0), (R - 0.05, 0.34, 0.06), (R - 0.1, 0.34, 0.09))):
        m = 34 - 2 * k
        fr = []
        for i in range(m + 1):
            a = math.radians(166 - k * 3 - (152 - 6 * k) * i / m)
            d = v3(math.cos(a), math.sin(a), 0)
            out = unit(v3(0, 0, 1) + d * 0.4)
            # hangs outwards at the rim and down over the boards further in
            down = unit(d * (0.55 - 1.1 * k / 2) + v3(math.copysign(1, math.cos(a)) * abs(math.sin(a)) * 0.55, -0.45, 0) + v3(0, 0, 0.12))
            fr.append((tuple(d * rr + v3(0, 0, z)), tuple(out), tuple(down)))
        hair.append(fringe(tuple(fr), l, False, 0.25, 0.09, 5 + k, 0.0))
    return join(face, *hair, wolf().scale(0.62).turn(x=8).move(0, 0.92, 0.17)).turn(y=90)


def quiver():
    fl = 0.78
    r = lambda y: 0.25 + 0.1 * ((y + 1.2) / 1.9) ** 0.9
    body = sweep(line((0, -1.15, 0), (0, 0.66, 0), 6), lambda t: r(-1.15 + 1.81 * t), "hebel", sides=14, flat=fl, up=(1, 0, 0), caps=(True, False))
    # a whole pelt wrapped round it: skirts of long locks one over another, shorter upwards
    hair = []
    for i, y in enumerate((-0.42, -0.16, 0.08, 0.3, 0.5)):
        hair.append(pelt(0.3, 0.5, 11, 0.22, 0.07, 3 + i % 3).scale(r(y) / 0.3 + 0.03, 1 - 0.06 * i, r(y) / 0.3 + 0.03).turn(y=31 * i).scale(fl, 1, 1).move(0, y, 0))
    arrow = join(sweep(line((0, 0.4, 0), (0, 1.1, 0), 2), 0.022, "drewno", sides=5),
                 ring(plate(poly([(0.0, 0.78), (0.085, 0.86), (0.09, 1.08), (0.0, 1.2)]), 0.01, "wstega", bevel=0), 3),
                 turned([(0.022, 1.08), (0.04, 1.1), (0, 1.26)], "stal", sides=4))
    spots = [(0, 0, 0.0), (0.13, 0.1, -0.06), (-0.13, 0.12, -0.03), (0.1, -0.13, -0.02), (-0.12, -0.12, -0.1), (0.02, 0.23, -0.09), (0.0, -0.25, -0.05)]
    # a strap with a clasp of three claws over a crescent: on the flank (+Z)
    clasp = join(plate(luna(0.17, 0.145, 0.07, 90), 0.03, "stal", bevel=0.03), ball(0.055, "ksiezyc", at=(0, 0.03, 0.01), sides=9, rings=6),
                 copies(nail(0.3, 0.05, 0.5), [dict(turn=(0, 0, a), move=(x, -0.08, 0.02)) for x, a in ((-0.09, 196), (0.0, 180), (0.09, 164))]),
                 plate(poly([(-0.14, 0.0), (-0.1, -0.04), (0.1, -0.04), (0.14, 0.0), (0.1, 0.05), (-0.1, 0.05)]), 0.065, "okucie", bevel=0.025, sharp=False).move(0, -0.09, 0.02))
    tail = [ribbon([v3(0, 0, 0), v3(0.02, -0.18, 0.03), v3(0.0, -0.4, 0.0)], [0.05, 0.055, 0.015], "pas", t=0.012, side=(1, 0, 0))]
    strap = torus(0.45, 0.022, "pas", n=18, sides=6, flat=4).scale(0.84, 1, 1).turn(x=-16).move(0, -0.12, 0)
    return join(
        body, *hair, strap,
        # a high collar of steel cut into fangs
        turned([(0.33, 0), (0.385, 0.04), (0.37, 0.14), (0.405, 0.2), (0.36, 0.22), (0.31, 0.05)], "okucie", at=(0, 0.52, 0), sides=14).scale(0.82, 1, 1),
        ring(plate(poly([(-0.09, 0.0), (0.09, 0.0), (0.05, -0.12), (0, -0.28), (-0.05, -0.12)]), 0.03, "stal", bevel=0.03).move(0, 0.55, 0.385), 6, start=30).scale(0.82, 1, 1),
        # the foot: a steel cap in the same teeth
        turned([(0, -0.14), (0.12, -0.1), (0.24, -0.03), (0.29, 0.08), (0.27, 0.2), (0.22, 0.22)], "okucie", at=(0, -1.15, 0), sides=12).scale(0.82, 1, 1),
        ring(plate(poly([(-0.09, 0.0), (0.09, 0.0), (0.05, 0.12), (0, 0.26), (-0.05, 0.12)]), 0.025, "stal", bevel=0.03).move(0, -1.0, 0.285), 6, start=30).scale(0.82, 1, 1),
        plate(disc(0.33, 12), 0.01, "hebel", bevel=0).turn(x=90).scale(0.8, 1, 1).move(0, 0.6, 0),
        copies(arrow, [lambda c, x=x, z=z, h=h: c.turn(x=z * 20, z=-x * 20).move(x, h, z) for x, z, h in spots]),
        join(clasp.scale(1.35), *tail).move(0, 0.0, 0.48),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    board_ = plate(box(-W, -H, W, H), 0.032, "okladka", bevel=0.015, sharp=False, rim=0.02)
    # corners cut like the wolf's ears
    corner = plate(poly([(W + 0.012, H + 0.012), (W - 0.27, H + 0.012), (W - 0.18, H - 0.05), (W - 0.12, H - 0.055), (W - 0.15, H - 0.15), (W - 0.055, H - 0.12), (W - 0.05, H - 0.18), (W + 0.012, H - 0.27)]),
                   0.022, "stal", bevel=0.015, sharp=False, rim=0.01)
    howl = [(0.52, 0.02), (0.48, 0.09), (0.2, 0.12), (0.1, 0.21), (0.03, 0.24), (-0.14, 0.44), (-0.14, 0.2), (-0.32, 0.22), (-0.28, 0.1), (-0.44, 0.04), (-0.36, -0.07), (-0.5, -0.2), (-0.32, -0.21), (-0.36, -0.4),
            (-0.14, -0.28), (0.0, -0.21), (0.08, -0.25), (0.34, -0.2), (0.38, -0.12), (0.14, -0.06), (0.3, -0.03), (0.33, -0.1), (0.36, -0.03), (0.47, -0.03)]
    wolf_ = join(plate(poly(howl), 0.06, "stal", bevel=0.035, sharp=False, rim=0.02), plate(poly([(0.04, 0.09), (0.09, 0.13), (0.16, 0.1), (0.1, 0.07)]), 0.075, "ksiezyc", bevel=0))
    scratch = plate(tooth([(-0.05, 0.13), (0.02, 0), (0.05, -0.15)], [0.004, 0.032, 0.004]), 0.012, "okucie", bevel=0.01)
    face = join(
        mirror(mirror(corner, "x"), "y"),
        # a wolf howls inside a crescent, the full moon below
        plate(luna(0.315, 0.275, 0.075, 35, 34), 0.03, "okucie", bevel=0.022, edge="stal", sharp=False, rim=0.01).move(-0.02, 0.06, 0),
        wolf_.scale(0.52).turn(z=48).move(-0.02, 0.08, 0.004),
        moon(0.095, -0.2, -0.03, 12, 7).scale(1, 1, 0.6), torus(0.105, 0.022, "stal", at=(-0.03, -0.2, 0.005), axis="z", n=14, sides=5),
        plate(poly([(0, 0), (0.03, -0.08), (0, -0.16), (-0.03, -0.08)]), 0.025, "stal", bevel=0.02).move(-0.03, -0.31, 0),
        copies(scratch, [dict(move=(0.16 + 0.06 * i, -0.3 + 0.02 * i, 0)) for i in range(3)]),
    )
    return join(
        board_.move(0, 0, D), plate(box(-W, -H, W, H), 0.032, "okladka", bevel=0.015, sharp=False, rim=0.02).move(0, 0, -D),
        plate(box(-W + 0.03, -H + 0.035, W - 0.05, H - 0.035), D - 0.03, "kartki", bevel=0),
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.03, "okladka", sides=10, flat=1),
        copies(band(D + 0.03, 0, 0.08, "okucie", sides=10), [dict(move=(-W, y, 0)) for y in (-0.42, -0.14, 0.14, 0.42)]),
        mirror(mirror(corner.copy(), "x"), "y").move(0, 0, -D - 0.035),
        face.move(0, 0, D + 0.035),
        # a paw for a clasp: a furred strap and four claws over the edge
        plate(box(W - 0.06, -0.1, W + 0.07, 0.1), D + 0.05, "pas", bevel=0.02, sharp=False, rim=D + 0.02),
        fringe(tuple(((W - 0.02, 0.13 - 0.26 * i / 8, D + 0.05), (0, 0, 1), (-1, 0, 0)) for i in range(9)), 0.13, False, 0.1, 0.05, 4, 0.0),
        copies(nail(0.24, 0.042, bend=0.5).turn(y=90).turn(z=90), [dict(turn=(0, 0, a), move=(W - 0.05, y, D + 0.085)) for y, a in ((-0.1, 14), (-0.035, 4), (0.035, -4), (0.1, -14))]),
        ball(0.05, "ksiezyc", at=(W + 0.045, 0.0, D + 0.05), sides=8, rings=5),
    )


def orb():
    big = [horn([(0.24, -0.26, 0), (0.42, -0.12, 0), (0.42, 0.14, 0), (0.24, 0.12 + l, 0)], 0.1, "pazur", n=9, sides=7).turn(y=a) for l, a in ((0.24, 36), (0.24, 108), (0.24, 180), (0.24, 252), (0.24, 324))]
    return join(
        # a crown of steel turned over: its points stand on the fist
        turned([(0.0, -0.36), (0.24, -0.36), (0.37, -0.38), (0.4, -0.34), (0.34, -0.28), (0.25, -0.24), (0.24, -0.2)], "okucie", sides=15),
        ring(plate(poly([(0.0, -0.46), (0.05, -0.36), (0.14, -0.33), (0.07, -0.27), (0, -0.14), (-0.07, -0.27), (-0.14, -0.33), (-0.05, -0.36)]), 0.03, "stal", bevel=0.03).turn(x=-10).move(0, 0, 0.31), 5, start=54),
        pelt(0.27, 0.23, 12, 0.75, 0.06, 2).move(0, -0.13, 0), pelt(0.25, 0.2, 12, 0.8, 0.06, 6).turn(y=8).move(0, -0.05, 0),
        *big, moon(0.32, 0.1, 0.0, 18, 12),
    )


def relic():
    return join(
        grip(-0.4, -0.1, 0.066),
        turned([(0.06, 0.02), (0.1, -0.02), (0.07, -0.08), (0.07, -0.1), (0, -0.14)], "okucie", at=(0, -0.38, 0), sides=6),
        band(0.066, -0.35, 0.05, "okucie", sides=8), band(0.066, -0.13, 0.06, "okucie", sides=8), pelt(0.07, 0.13, 7, 0.55, 0.03, 4).move(0, -0.06, 0),
        turned([(0.06, 0), (0.16, 0.06), (0.18, 0.1), (0.12, 0.13)], "okucie", at=(0, -0.08, 0), sides=8),
        crystal(0.15, 0.46, "ksiezyc", at=(0, 0.25, 0), sides=6),
        # a cage of steel under a roof like a chapel's
        ring(sweep(curve([(0.13, 0.03, 0), (0.205, 0.25, 0), (0.12, 0.47, 0)], 7), 0.022, "stal", sides=5), 4),
        turned([(0.13, 0), (0.17, 0.02), (0.13, 0.06), (0.07, 0.12), (0.04, 0.18), (0.055, 0.2), (0, 0.32)], "okucie", at=(0, 0.42, 0), sides=8),
        ring(plate(luna(0.09, 0.08, 0.035, 90), 0.02, "stal", bevel=0.018).move(0.0, 0.5, 0.135), 4, start=45),
        # four claws bow over it
        ring(claw(0.52, 0.07, bend=-0.95).turn(z=-34).move(0.13, 0.0, 0), 4, start=45),
        ring(nail(0.24, 0.045, bend=0.8).turn(z=-70).move(0.11, 0.0, 0), 4),
    )


# what the ornaments of rarity (ozdoby.py) are made of and where they sit
def spur_(mat):
    """The claw of the ornaments: fewer sides, there are dozens of them."""
    return horn([(0, 0, 0), (-0.15, 0.42, 0), (0, 0.8, 0), (0.34, 1, 0)], 0.13, mat, sides=5, n=6, flat=0.75)


MOTIF = dict(spur=lambda: spur_("pazur"), noble=lambda: spur_("srebro"), trim="okucie", gem="ksiezyc", glow="ksiezyc", cloth="wstega")
SPOTS = {
    "sword1h": dict(blade=[(0.93, -0.17, 0.17, 0.057), (1.6, -0.18, 0.18, 0.052), (2.35, -0.165, 0.165, 0.045), (3.02, 0, 0, 0.01)], guard=0.47, r=0.1, neck=0.34),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.33),
    "sword2h": dict(blade=[(1.76, -0.185, 0.185, 0.064), (2.6, -0.2, 0.2, 0.058), (3.4, -0.18, 0.18, 0.05), (4.24, 0, 0, 0.01)], guard=1.0, r=0.1, neck=0.9),
    "axe1h": dict(socket=1.26, r=0.1), "mace1h": dict(socket=1.14, r=0.1), "flail1h": dict(socket=0.88, r=0.1, centre=(0.56, 1.3, 0), R=0.4),
    "scepter": dict(socket=1.02, r=0.09), "wand": dict(socket=0.95, r=0.075), "axe2h": dict(socket=2.3, r=0.1, hands=1.2),
    "hammer2h": dict(socket=2.6, r=0.1, hands=1.2), "spear2h": dict(socket=2.58, r=0.09, hands=1.2), "staff": dict(socket=2.5, r=0.115, hands=0.6),
    "runestaff": dict(socket=2.36, r=0.1, hands=0.6), "holystaff": dict(socket=2.28, r=0.1, hands=0.6, wings=90),
    "shortbow": dict(limb=curve(SHORT, 15), r=0.105, string=(-0.47, 1.65)), "bow": dict(limb=curve(BOW, 15), r=0.1, string=(-0.575, 2.0)),
    "longbow": dict(limb=curve(LONG, 15), r=0.09, string=(-0.6, 2.55)),
    "crossbow": dict(front=1.48, tip=(0.01, 0.74, 1.0), top=0.13), "heavycrossbow": dict(front=1.6, tip=(0.0, 1.0, 1.14), top=0.17, side=0.15),
    "shield": dict(outline=[(1.02 * math.cos(TAU * i / 24), 1.02 * math.sin(TAU * i / 24)) for i in range(24)] + [(0, 1.15)], middle=(0.0, 0.0)),
    "orb": dict(rim=-0.3, sink=0.85), "relic": dict(rim=0.0, sink=0.8), "quiver": dict(rim=0.6), "tome": dict(face=0.196),
}
