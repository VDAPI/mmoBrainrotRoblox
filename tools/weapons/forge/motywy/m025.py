"""Tier 25, the Wolf Thickets and the Wolf Den of Duskwood: blued steel, black fur and leather, wolf claws, moonstone."""
import math

from geo import *
from mats import *

TIER = 25
MATS = {
    "stal": metal("#6f7f99", lo="#1f2739", wear="#b9cdeb", edge="#cfdcf0", hammer=0.3, metallic=0.7),
    "okucie": metal("#3a4356", lo="#0f131c", wear="#8ba2c6", engrave=0.55, scale=0.7, hammer=0.4, rough=0.42),
    "srebro": metal("#c3cde0", lo="#4a5876", wear="#ffffff", engrave=0.35, scale=0.6, rough=0.25),
    "skora": leather("#33302f", lo="#0e0d0e", wear="#6d655f", wrap=0.13),
    "hebel": leather("#2c2a2c", lo="#0d0c0e", wear="#6b6460"),
    "drewno": wood("#46342a", lo="#17100d", wear="#826751"),
    "pazur": bone("#54463a", lo="#120e0c", wear="#c9b698", rings=0.5, tip="#221d1c"),
    "futro": fur("#34333a", lo="#0c0c10", wear="#74778a"),
    "ksiezyc": gem("#93acd6", lo="#3c5486", core="#eef5ff", veins=0.6),
    "kartki": paper(),
    "wstega": cloth("#2f3a58", lo="#0f1424", wear="#6d7fae"),
    "ciecwa": leather("#b9b4a6", lo="#6d675a", grain=0.1),
}


@shared
def claw(l, r, bend=0.45, mat="pazur"):
    """A wolf's claw from the origin along +Y, hooked towards +X."""
    return horn([(0, 0, 0), (-bend * l * 0.28, l * 0.42, 0), (0, l * 0.8, 0), (bend * l * 0.62, l, 0)], r, mat, n=8)


@shared
def grip(a, b, r=0.1, mat="skora"):
    """The clean round grip from y=a to y=b."""
    return sweep(line((0, a, 0), (0, b, 0), 5), r, mat, sides=10, caps=(False, False))


@shared
def star_pommel(y, r=0.15):
    return join(turned([(0.09, 0), (r * 0.9, -0.07), (r, -0.12), (r * 0.6, -0.2), (0, -0.3)], "okucie", at=(0, y, 0), sides=8),
                ring(spike(0.045, 0.1, "stal", sides=4).turn(z=-90).move(r * 0.85, y - 0.12, 0), 4))


def claw_ring(n, r, y, l, rad, lean=25, start=0):
    """Claws standing round a haft like fingers, closing over what they hold."""
    c = claw(l, rad, bend=-0.75).turn(z=-lean).move(r, y, 0)
    return ring(c, n, start=start)


def sword1h():
    return join(
        grip(-0.36, 0.36),
        turned([(0.1, 0), (0.17, -0.05), (0.19, -0.14), (0.14, -0.24), (0, -0.28)], "pazur", at=(0, -0.36, 0)),
        band(0.1, -0.34, 0.07, "okucie"),
        # the guard: a steel block and two claws hooked back towards the hand
        plate(poly([(-0.2, 0.36), (0.2, 0.36), (0.26, 0.47), (0.13, 0.6), (0, 0.72), (-0.13, 0.6), (-0.26, 0.47)]), 0.115, "okucie", bevel=0.04, sharp=False),
        mirror(horn([(0.16, 0.46, 0), (0.36, 0.5, 0), (0.52, 0.42, 0), (0.55, 0.2, 0)], 0.085, "pazur")),
        mirror(band(0.085, 0, 0.06, "okucie").turn(z=-80).move(0.24, 0.475, 0)),
        blade([(0.5, -0.2, 0.2, 0.06), (0.75, -0.185, 0.185, 0.06), (1.6, -0.165, 0.165, 0.052), (2.4, -0.15, 0.15, 0.045), (2.72, -0.12, 0.12, 0.04),
               (2.98, 0, 0, 0.01)], "stal", bevel=0.42, fuller=0.45, fuller_mat="okucie"),
    )


def saber1h():
    st = saber_stations()
    return join(
        grip(-0.34, 0.32),
        turned([(0.1, 0), (0.15, -0.04), (0.17, -0.14), (0.12, -0.2), (0, -0.21)], "pazur", at=(0, -0.33, 0)),
        band(0.1, 0.34, 0.12, "okucie", bulge=0.3),
        blade(st, "stal", single=True, bevel=0.7),
        # the bow of the guard: one great claw from the blade to the pommel
        horn([(0.02, 0.38, 0), (0.33, 0.33, 0), (0.42, 0.02, 0), (0.3, -0.27, 0), (0.05, -0.36, 0)], 0.075, "pazur", power=0.35, n=12),
        horn([(0, 0.36, 0), (-0.18, 0.38, 0), (-0.3, 0.5, 0)], 0.07, "pazur"),
        ring(spike(0.04, 0.12, "stal", sides=4).turn(z=-90).move(0.12, 0.35, 0), 2, start=90),
    )


def saber_stations():
    st = []
    for i in range(14):
        s = i / 13
        y = 0.42 + 2.58 * s
        c = 0.02 - 0.3 * math.sin(s * 2.1) + 0.62 * s ** 1.6
        w = 0.13 + 0.075 * math.sin(max(0, s - 0.3) * 4.0) if s < 0.9 else 0.17 * (1 - s) / 0.1 * 0.8
        st.append((y, c - w, c + w, 0.055 * (1 - 0.55 * s)))
    for k in (7, 9):  # the torn back
        st[k] = (st[k][0], st[k][1] - 0.05, *st[k][2:])
    return st


def haft(a, b, r, wraps=(), seed=1, mat="drewno"):
    """A wooden haft with bound stretches: wraps = [(from, to), ...]."""
    m = [sweep(line((0, a, 0), (0, b, 0), 9), r, mat, sides=9, caps=(True, True))]
    for p, q in wraps:
        m.append(sweep(line((0, p, 0), (0, q, 0), 3), r + 0.02, "skora", sides=9, caps=(True, True)))
    return join(*m)


def axe1h():
    blade_ = axehead(0.95, -48, 36, neck=0.4, waist=0.35, beard=0.22)
    return join(
        haft(-0.34, 2.1, 0.09, [(-0.3, 0.42), (0.75, 1.05)]),
        star_pommel(-0.32, 0.13),
        band(0.1, 0.46, 0.08, "okucie"),
        band(0.1, 1.36, 0.08, "okucie"),
        turned([(0.12, 0), (0.17, 0.05), (0.17, 0.5), (0.13, 0.56), (0.15, 0.62), (0.06, 0.74), (0, 0.78)], "okucie", at=(0, 1.5, 0), sides=8),
        plate(blade_, 0.07, "okucie", bevel=0.17, edge="stal").move(0.03, 1.78, 0),
        # a claw for a beak, and small ones biting into the cheek
        claw(0.62, 0.12, bend=-0.6).turn(z=78).move(-0.1, 1.95, 0),
        copies(claw(0.26, 0.05, bend=0.5).turn(z=-100), [dict(move=(0.12, 1.98, 0.08)), dict(move=(0.12, 1.98, -0.08))]),
    )


def mace1h():
    flange = poly([(0.08, 0), (0.24, 0.1), (0.36, 0.34), (0.2, 0.6), (0.08, 0.68)])
    return join(
        haft(-0.32, 1.7, 0.09, [(-0.28, 0.42)]),
        star_pommel(-0.3, 0.14),
        band(0.1, 0.46, 0.09, "okucie"),
        band(0.1, 1.38, 0.16, "okucie"),
        ring(plate(flange, 0.045, "stal", bevel=0.05).move(0, 1.5, 0), 6),
        turned([(0.1, 0), (0.16, 0.08), (0.16, 0.6), (0.07, 0.72), (0.05, 0.75), (0, 0.98)], "okucie", at=(0, 1.48, 0), sides=6),
        ring(claw(0.5, 0.075, bend=0.55).turn(z=-38).move(0.12, 1.5, 0), 6, start=30),
    )


def flail1h():
    c = (0.42, 1.35, 0)
    top = curve([(0, 1.12, 0), (0.0, 1.55, 0), (0.2, 1.86, 0), (0.42, 1.72, 0)], 10)
    claws = []
    for i in range(3):
        for j in range(5):
            a, b = 72 * j + 36 * i, -62 + 52 * i
            claws.append(dict(turn=(0, 0, 0), a=a, b=b))
    one = claw(0.26, 0.07, bend=0.6)

    def put(a, b):
        def f(m):
            d = v3(math.cos(math.radians(b)) * math.cos(math.radians(a)), math.sin(math.radians(b)), math.cos(math.radians(b)) * math.sin(math.radians(a)))
            return m.point(d, v3(*c) + d * 0.24, up=(0, 1, 0.01))
        return f
    return join(
        haft(-0.2, 1.0, 0.09, [(-0.16, 0.5)]),
        star_pommel(-0.14, 0.13),
        band(0.1, 0.54, 0.09, "okucie"),
        turned([(0.1, 0), (0.15, 0.05), (0.13, 0.2), (0.08, 0.26), (0, 0.27)], "okucie", at=(0, 0.9, 0), sides=8),
        torus(0.07, 0.025, "stal", at=(0, 1.18, 0), axis="z", n=10, sides=5),
        chain(top, "stal", link=0.15, r=0.028),
        ball(0.28, "okucie", at=c, sides=10, rings=7),
        torus(0.285, 0.03, "stal", at=c, axis="y", n=16, sides=5),
        copies(one, [put(q["a"], q["b"]) for q in claws]),
    )


@shared
def moon(r, y, x=0.0):
    return ball(r, "ksiezyc", at=(x, y, 0), sides=14, rings=9)


def scepter():
    return join(
        haft(-0.42, 1.35, 0.085, [(-0.32, 0.36), (0.8, 1.0)]),
        turned([(0.09, 0), (0.13, -0.05), (0.1, -0.14), (0, -0.26)], "okucie", at=(0, -0.4, 0), sides=8),
        band(0.09, -0.36, 0.08, "okucie"), band(0.09, 0.4, 0.08, "okucie"),
        turned([(0.09, 0), (0.13, 0.05), (0.1, 0.13), (0.17, 0.24), (0.12, 0.3)], "okucie", at=(0, 1.12, 0), sides=8),
        moon(0.2, 1.62),
        claw_ring(4, 0.12, 1.36, 0.66, 0.075, lean=34),
        # a crescent moon embracing it
        plate(poly([(p[0], p[1]) for p in arc((0, 0, 0), 0.36, -150, 40, 14)] + [(p[0], p[1]) for p in arc((0.05, 0.05, 0), 0.27, 40, -150, 12)]),
              0.035, "stal", bevel=0.035).turn(z=-10).move(0, 1.62, 0),
    )


def wand():
    w = sweep(curve([(0, 0.3, 0), (0.03, 0.6, 0.02), (-0.03, 0.9, -0.02), (0.02, 1.12, 0)], 9), lambda t: 0.08 - 0.02 * t, "drewno", sides=7)
    return join(
        grip(-0.28, 0.3, 0.09),
        ring(horn([(0.09, 0.28, 0), (0.12, 0.6, 0.06), (0.06, 0.95, 0.1)], 0.03, "drewno", n=7, sides=5), 3),
        turned([(0.09, 0), (0.12, -0.03), (0.11, -0.1), (0.04, -0.14), (0, -0.15)], "okucie", at=(0, -0.26, 0), sides=8),
        tufts([(v3(0.085 * math.cos(a), y, 0.085 * math.sin(a)), v3(math.cos(a) * 0.45, -1, math.sin(a) * 0.45)) for y in (-0.16, 0.38) for a in
             [TAU * i / 8 + y for i in range(8)]], "futro", length=0.17, r=0.05),
        w,
        band(0.075, 0.4, 0.07, "okucie"),
        turned([(0.06, 0), (0.1, 0.04), (0.08, 0.14), (0.11, 0.2), (0.06, 0.24)], "okucie", at=(0, 1.0, 0), sides=7),
        claw(0.42, 0.1, bend=0.9).move(0, 1.14, 0),
        ring(claw(0.17, 0.035, bend=0.4).turn(z=-22).move(0.08, 1.15, 0), 3, start=90, arc=180),
        ball(0.085, "ksiezyc", at=(0.06, 1.3, 0), sides=9, rings=6),
    )


def sword2h():
    st = [(1.12, -0.24, 0.24, 0.07), (1.3, -0.3, 0.3, 0.07), (1.42, -0.19, 0.19, 0.065), (2.4, -0.185, 0.185, 0.058), (3.4, -0.17, 0.17, 0.05),
          (3.85, -0.14, 0.14, 0.045), (4.22, 0, 0, 0.01)]
    return join(
        grip(-0.72, 1.0, 0.1),
        star_pommel(-0.7, 0.17),
        band(0.1, -0.66, 0.09, "okucie"), band(0.1, 0.14 + 0.32, 0.06, "okucie"), band(0.1, 0.98, 0.1, "okucie"),
        plate(poly([(-0.26, 1.0), (0.26, 1.0), (0.34, 1.12), (0.16, 1.28), (0, 1.52), (-0.16, 1.28), (-0.34, 1.12)]), 0.13, "okucie", bevel=0.045, sharp=False),
        mirror(horn([(0.22, 1.1, 0), (0.5, 1.2, 0), (0.78, 1.12, 0), (0.86, 0.8, 0)], 0.105, "pazur", n=10)),
        mirror(band(0.1, 0, 0.08, "okucie").turn(z=-75).move(0.36, 1.155, 0)),
        copies(ball(0.075, "ksiezyc", sides=9, rings=6).scale(1, 1, 0.6), [dict(move=(0, 1.14, 0.13)), dict(move=(0, 1.14, -0.13))]),
        blade(st, "stal", bevel=0.4, fuller=0.45, fuller_mat="okucie"),
    )


def axe2h():
    b = axehead(1.15, -52, 52, neck=0.42, waist=0.35, pinch=0.7)
    return join(
        haft(-0.7, 3.1, 0.095, [(-0.62, -0.1 + 0.5), (0.62, 1.12), (1.9, 2.15)]),
        star_pommel(-0.66, 0.16),
        band(0.105, 1.2, 0.09, "okucie"), band(0.105, 2.24, 0.09, "okucie"),
        turned([(0.13, 0), (0.2, 0.06), (0.2, 0.75), (0.14, 0.84), (0.05, 0.9), (0, 1.12)], "okucie", at=(0, 2.35, 0), sides=8),
        mirror(plate(b, 0.075, "okucie", bevel=0.2, edge="stal").move(0.02, 2.74, 0)),
        mirror(claw(0.42, 0.08, bend=0.6).turn(z=-52).move(0.12, 3.05, 0)),
        mirror(claw(0.36, 0.07, bend=-0.6).turn(z=-128).move(0.12, 2.42, 0)),
        copies(moon(0.11, 0).scale(1, 1, 0.7), [dict(move=(0, 2.74, 0.19)), dict(move=(0, 2.74, -0.19))]),
    )


def hammer2h():
    head = plate(poly([(0.1, -0.3), (0.62, -0.3), (0.7, -0.36), (0.82, -0.36), (0.82, 0.36), (0.7, 0.36), (0.62, 0.3), (0.1, 0.3)]), 0.34, "okucie", bevel=0.07,
                 sharp=False, rim=0.27)
    return join(
        haft(-0.62, 3.0, 0.095, [(-0.52, 0.45), (0.62, 1.1)]),
        star_pommel(-0.58, 0.17),
        band(0.105, 1.18, 0.09, "okucie"), band(0.105, 2.5, 0.12, "okucie"),
        plate(poly([(-0.26, -0.36), (0.26, -0.36), (0.26, 0.36), (0.12, 0.46), (-0.12, 0.46), (-0.26, 0.36)]), 0.3, "stal", bevel=0.05, sharp=False, rim=0.25).move(0, 3.1, 0),
        head.move(0.08, 3.1, 0),
        plate(poly([(0, -0.33), (0.09, -0.33), (0.09, 0.33), (0, 0.33)]), 0.31, "stal", bevel=0.03, sharp=False, rim=0.28).move(0.88, 3.1, 0),
        claw(0.85, 0.2, bend=-0.75).turn(z=72).move(-0.18, 3.16, 0),
        band(0.2, 0, 0.12, "okucie").turn(z=72).move(-0.3, 3.2, 0),
        ring(claw(0.36, 0.07, bend=0.5).turn(z=-18).move(0.08, 3.48, 0), 4, start=45),
        copies(moon(0.13, 0).scale(1, 1, 0.55), [dict(move=(0, 3.1, 0.3)), dict(move=(0, 3.1, -0.3))]),
    )


def spear2h():
    return join(
        haft(-1.72, 3.0, 0.085, [(-0.35, 0.35), (0.6, 1.15)]),
        turned([(0.09, 0), (0.12, -0.05), (0.08, -0.12), (0, -0.4)], "okucie", at=(0, -1.66, 0), sides=8),
        band(0.09, -1.62, 0.1, "okucie"), band(0.095, 1.22, 0.08, "okucie"),
        turned([(0.09, 0), (0.13, 0.04), (0.1, 0.12), (0.14, 0.3), (0.1, 0.42), (0.06, 0.6)], "okucie", at=(0, 2.72, 0), sides=8),
        leaf(1.05, 0.4, 0.075, "okucie", edge="stal", bevel=0.55, belly=0.3).move(0, 3.05, 0),
        mirror(claw(0.42, 0.07, bend=-0.7).turn(z=-58).move(0.08, 2.98, 0)),
        tufts([(v3(0.1 * math.cos(a), 2.74, 0.1 * math.sin(a)), v3(math.cos(a) * 0.4, -1, math.sin(a) * 0.4)) for a in [TAU * i / 9 for i in range(9)]], "futro",
            length=0.36, r=0.07),
    )


def crooked(a, b, r, seed, k=0.06):
    """A grown staff: straight round the grip, crooked above and below."""
    import random
    q = random.Random(seed)
    pts = [(q.uniform(-k, k), a, q.uniform(-k, k)), (q.uniform(-k, k) * 0.7, a * 0.62, q.uniform(-k, k) * 0.7), (0, -0.6, 0), (0, 0.6, 0),
           (q.uniform(-k, k), 0.6 + (b - 0.6) * 0.35, q.uniform(-k, k)), (q.uniform(-k, k), 0.6 + (b - 0.6) * 0.7, q.uniform(-k, k)), (0, b, 0)]
    return sweep(curve(pts, 20), lambda t: r * (0.8 + 0.25 * t), "drewno", sides=8)


def staff():
    return join(
        crooked(-1.98, 2.7, 0.1, 3),
        sweep(line((0, -0.5, 0), (0, 0.5, 0), 3), 0.105, "skora", sides=9),
        turned([(0.09, 0), (0.12, -0.06), (0.07, -0.2), (0, -0.3)], "okucie", at=(0, -1.8, 0), sides=8),
        sweep(spiral(0.7, 2.6, 0.115, 3.2, 26), 0.032, "drewno", sides=5),
        band(0.11, 0.58, 0.1, "okucie"), band(0.11, -0.58, 0.1, "okucie"),
        turned([(0.11, 0), (0.17, 0.08), (0.13, 0.2), (0.2, 0.36), (0.14, 0.42)], "okucie", at=(0, 2.55, 0), sides=8),
        moon(0.25, 3.2),
        # a paw: five claws of different length closing over the moon
        join(*[claw(l, 0.085, bend=-0.9).turn(z=-36).move(0.14, 2.88, 0).turn(y=a) for l, a in ((0.95, 0), (0.86, 60), (0.86, -60), (0.72, 130), (0.72, -130))]),
        tufts([(v3(0.13 * math.cos(a), 2.6, 0.13 * math.sin(a)), v3(math.cos(a) * 0.4, -1, math.sin(a) * 0.4)) for a in [TAU * i / 9 for i in range(9)]], "futro",
            length=0.34, r=0.08),
    )


def runestaff():
    return join(
        haft(-2.0, 2.75, 0.095, [(-0.5, 0.5), (1.9, 2.3)]),
        turned([(0.1, 0), (0.13, -0.05), (0.08, -0.16), (0, -0.28)], "okucie", at=(0, -1.95, 0), sides=6),
        *[band(0.1, y, 0.16, "okucie", sides=8) for y in (-1.2, -0.62, 0.62, 1.2, 1.8, 2.4)],
        turned([(0.1, 0), (0.18, 0.1), (0.2, 0.28), (0.12, 0.34)], "okucie", at=(0, 2.6, 0), sides=6),
        moon(0.3, 3.18),
        ring(plate(poly([(0.12, 2.78), (0.3, 2.86), (0.42, 3.15), (0.36, 3.5), (0.2, 3.78), (0.27, 3.45), (0.32, 3.15), (0.24, 2.96)]), 0.05, "stal", bevel=0.035), 4),
        claw(0.8, 0.13, bend=-1.0).turn(z=-30).move(0.12, 2.75, 0).turn(y=45),
        tufts([(v3(0.16 * math.cos(a), 2.68, 0.16 * math.sin(a)), v3(math.cos(a) * 0.7, -1, math.sin(a) * 0.7)) for a in [TAU * i / 12 for i in range(12)]], "futro",
            length=0.3, r=0.09),
    )


def holystaff():
    rays = ring(claw(0.52, 0.075, bend=0.7).move(0, 0.3, 0), 9, axis="z")
    return join(
        haft(-1.95, 2.75, 0.09, [(-0.5, 0.5)]),
        turned([(0.1, 0), (0.13, -0.06), (0.09, -0.2), (0, -0.3)], "okucie", at=(0, -1.85, 0), sides=8),
        band(0.1, 0.58, 0.1, "okucie"), band(0.1, -0.58, 0.1, "okucie"), band(0.1, 1.7, 0.1, "okucie"),
        turned([(0.1, 0), (0.16, 0.08), (0.11, 0.2), (0.15, 0.34), (0.1, 0.42)], "okucie", at=(0, 2.45, 0), sides=8),
        # the sun of claws faces forwards (+X)
        join(torus(0.27, 0.06, "stal", axis="z", n=18, sides=6), ball(0.2, "ksiezyc", sides=14, rings=8).scale(1, 1, 0.75), rays).turn(y=90).move(0, 3.12, 0),
        tufts([(v3(0.1 * math.cos(a), 2.5, 0.1 * math.sin(a)), v3(math.cos(a) * 0.35, -1, math.sin(a) * 0.35)) for a in [TAU * i / 8 for i in range(8)]], "futro",
            length=0.4, r=0.075),
    )


def limb_(h, depth):
    return curve([(0, 0.3, 0), (0.05, 0.3 + (h - 0.3) * 0.25, 0), (-depth * 0.35, 0.3 + (h - 0.3) * 0.62, 0), (-depth, h * 0.93, 0), (-depth * 0.92, h, 0)], 13)


def bow_(h, depth, r, hook, plates=2):
    """A recurve bow: riser straight along Y, the limbs to -X, claws for tips. h = half height."""
    limb = limb_(h, depth)
    one = join(
        sweep(limb, lambda t: r * (1.15 - 0.55 * t), "drewno", sides=8, flat=0.62, up=(0, 0, 1)),
        horn([(-depth * 0.98, h * 0.9, 0), (-depth * 0.93, h * 0.98, 0), (-depth * 0.72, h * 1.0, 0), (-depth * 0.55, h * 0.94, 0)], r * 0.8, "pazur"),
        sweep(limb[4:10], lambda t: r * (1.12 - 0.3 * t), "okucie", sides=8, flat=0.66, up=(0, 0, 1)) if plates > 1 else None,
        claw(hook, r * 0.55, bend=0.5).turn(z=-55).move(0.04, 0.42, 0) if hook else None,
        band(r * 1.1, 0.33, 0.09, "okucie"),
    )
    return join(
        grip(-0.32, 0.32, 0.105),
        mirror(one, "y"),
        strand([(-depth * 0.97, -h * 0.95, 0), (-depth * 0.97, h * 0.95, 0)], 0.012, "ciecwa"),
    )


def shortbow():
    return bow_(1.66, 0.5, 0.1, 0.3)


def bow():
    return bow_(2.05, 0.62, 0.105, 0.36)


def longbow():
    m = bow_(2.55, 0.66, 0.11, 0)
    return join(m, tufts([(v3(0.11 * math.cos(a), s * 0.4, 0.11 * math.sin(a)), v3(math.cos(a) * 0.5, s, math.sin(a) * 0.5)) for s in (1, -1) for a in
                        [TAU * i / 8 for i in range(8)]], "futro", length=0.26, r=0.07))


def crossbow_(k, heavy):
    """+Y forwards, +X up, the prod across Z. The palm holds the stock under the trigger."""
    stock = poly([(-0.02, 1.5), (-0.14, 1.45), (-0.13, 0.3), (-0.1, 0.0), (-0.16, -0.28), (-0.34, -0.62), (0.06, -0.64), (0.1, -0.3), (0.09, 0.1), (0.1, 1.5)])
    P = [(0.02, 1.1, 1.05), (0.03, 1.32, 0.62), (0.02, 1.42, 0.0), (0.03, 1.32, -0.62), (0.02, 1.1, -1.05)]
    prod = sweep(curve(P, 17), lambda t: 0.1 - 0.13 * abs(t - 0.5), "stal", sides=6, flat=0.55, up=(1, 0, 0))
    m = join(
        plate(stock, 0.1, "drewno", bevel=0.035, sharp=False, rim=0.07),
        plate(poly([(-0.36, -0.66), (0.08, -0.68), (0.09, -0.54), (-0.3, -0.5)]), 0.125, "okucie", bevel=0.02, sharp=False, rim=0.1),
        plate(poly([(0.085, 0.05), (0.13, 0.05), (0.13, 1.5), (0.085, 1.5)]), 0.055, "okucie", bevel=0.012, sharp=False, rim=0.045),
        plate(poly([(-0.17, 1.2), (0.14, 1.2), (0.16, 1.36), (0.12, 1.56), (-0.1, 1.56), (-0.2, 1.4)]), 0.14, "okucie", bevel=0.03, sharp=False, rim=0.11),
        sweep(line((-0.03, -0.24, 0), (-0.03, 0.26, 0), 3), 0.12, "skora", sides=9),
        prod,
        mirror(horn([(0.02, 1.1, 1.03), (0.03, 1.02, 1.14), (0.03, 1.08, 1.27), (0.05, 1.22, 1.3)], 0.06, "pazur"), "z"),
        strand([(0.13, 1.08, 1.05), (0.13, 0.62, 0.0), (0.13, 1.08, -1.05)], 0.014, "ciecwa"),
        turned([(0.03, 0), (0.03, 0.85), (0.055, 0.9), (0, 1.1)], "stal", at=(0.155, 0.62, 0), sides=5),
        horn([(-0.12, 0.42, 0), (-0.26, 0.36, 0), (-0.32, 0.24, 0)], 0.045, "pazur", n=6),
        copies(claw(0.34, 0.06, bend=0.6).turn(z=20), [lambda c: c.move(0.05, 1.5, 0.1), lambda c: c.move(0.05, 1.5, -0.1)]),
        tufts([(v3(-0.05 + 0.13 * math.cos(a), -0.32, 0.12 * math.sin(a)), v3(math.cos(a) * 0.4, -1, math.sin(a) * 0.4)) for a in [TAU * i / 9 for i in range(9)]],
            "futro", length=0.24, r=0.07),
    )
    if heavy:
        m = join(
            m,
            turned([(0.17, -0.06), (0.17, 0.06)], "okucie", axis=(0, 0, 1), at=(0.0, 0.5, 0.17), sides=10),
            ring(spike(0.03, 0.08, "stal", sides=4).move(0, 0.16, 0), 8, axis="z").move(0, 0.5, 0.17),
            sweep([v3(0, 0.5, 0.2), v3(0, 0.5, 0.3), v3(-0.24, 0.42, 0.32), v3(-0.24, 0.42, 0.52)], 0.028, "stal", sides=6),
            sweep(line((-0.24, 0.42, 0.4), (-0.24, 0.42, 0.56), 2), 0.05, "drewno", sides=7),
            plate(poly([(-0.19, 0.36), (0.02, 0.36), (0.02, 0.68), (-0.19, 0.68)]), 0.15, "okucie", bevel=0.03, sharp=False, rim=0.12),
        )
    return m.scale(k) if k != 1 else m


def crossbow():
    return crossbow_(0.96, False)


def heavycrossbow():
    # thicker everywhere but the grip
    m = crossbow_(1.2, True)
    return m


def shield():
    R = 1.02
    n = 5
    planks = []
    for i in range(n):
        a, b = -R + 2 * R * i / n + 0.008, -R + 2 * R * (i + 1) / n - 0.008
        s = disc(R - 0.05, 30).intersection(box(a, -2, b, 2))
        planks.append(plate(s, 0.05, "drewno", bevel=0.018, sharp=False, rim=0.035, strips=0).move(0, 0, 0.0))
    face = join(
        *planks,
        plate(disc(R, 30, hole=R - 0.17), 0.085, "okucie", bevel=0.03, sharp=False, rim=0.06),
        ring(turned([(0.045, 0), (0.035, 0.03), (0, 0.045)], "stal", sides=6).turn(x=90).move(0, R - 0.085, 0.08), 12, axis="z", start=15),
        ring(plate(poly([(0, 1.13), (0.13, 0.94), (0.07, 0.66), (0, 0.56), (-0.07, 0.66), (-0.13, 0.94)]), 0.11, "stal", bevel=0.05), 4, axis="z"),
        # the boss: a moon in a ring of claws
        turned([(0.36, 0), (0.34, 0.08), (0.25, 0.12), (0.2, 0.13)], "okucie", sides=16).turn(x=90).move(0, 0, 0.04),
        ball(0.2, "ksiezyc", sides=16, rings=8).scale(1, 1, 0.8).move(0, 0, 0.12),
        ring(claw(0.42, 0.09, bend=0.6).move(0, 0.24, 0.1).warp(lambda V: V + np.stack([V[:, 0] * 0, V[:, 0] * 0, 0.10 * np.sin((V[:, 1] - 0.24) * 6)], 1)), 8, axis="z"),
    )
    # black fur over the upper rim
    hair = []
    for i in range(26):
        a = math.radians(28 + 124 * i / 25)
        for rr in (R + 0.0, R - 0.12):
            hair.append((v3(rr * math.cos(a), rr * math.sin(a), 0.07), v3(math.cos(a + 1.2) * 0.6 + math.cos(a) * 0.5, math.sin(a + 1.2) * 0.4 + math.sin(a) * 0.35, 0.35)))
    m = join(face, tufts(hair, "futro", length=0.26, r=0.085))
    return m.turn(y=90)


def quiver():
    r = lambda t: 0.27 + 0.05 * t
    body = sweep(line((0, -1.2, 0), (0, 0.72, 0), 6), r, "hebel", sides=12, flat=0.78, up=(1, 0, 0), caps=(True, False))
    arrows = []
    for i, (x, z, h) in enumerate(((0, 0, 0.62), (0.13, 0.1, 0.5), (-0.13, 0.1, 0.55), (0.1, -0.14, 0.58), (-0.12, -0.12, 0.46), (0.0, 0.2, 0.42), (0.02, -0.22, 0.5))):
        arrows.append(lambda c, x=x, z=z, h=h: c.move(x * 0.9, h - 0.62, z))
    arrow = join(sweep(line((0, 0.4, 0), (0, 1.1, 0), 2), 0.02, "drewno", sides=5),
                 ring(plate(poly([(0.0, 0.86), (0.07, 0.92), (0.075, 1.16), (0.0, 1.2)]), 0.008, "futro", bevel=0), 3))
    hair = [(v3((r((y + 1.2) / 1.9)) * 0.8 * math.cos(a), y, r((y + 1.2) / 1.9) * math.sin(a)), v3(math.cos(a) * 0.35, -1, math.sin(a) * 0.35)) for y in (0.5, 0.22, -0.06, -0.34)
            for a in [TAU * (i + (y * 3 % 1)) / 13 for i in range(13)]]
    return join(
        body,
        turned([(0.3, 0), (0.35, 0.04), (0.36, 0.14), (0.33, 0.2), (0.29, 0.2), (0.27, 0.05)], "okucie", at=(0, 0.6, 0), sides=12).scale(0.8, 1, 1),
        turned([(0, -0.1), (0.2, -0.08), (0.31, 0.02), (0.29, 0.16)], "okucie", at=(0, -1.2, 0), sides=12).scale(0.8, 1, 1),
        plate(disc(0.27, 12), 0.01, "hebel", bevel=0).turn(x=90).scale(0.8, 1, 1).move(0, 0.62, 0),
        tufts(hair, "futro", length=0.36, r=0.12),
        copies(arrow, arrows),
        # the claw clasp on the flank
        join(torus(0.09, 0.025, "stal", axis="z", n=10, sides=5), claw(0.3, 0.05, bend=0.6).turn(z=200).move(0, -0.05, 0.01)).move(0, -0.42, 0.33),
        torus(0.31, 0.035, "hebel", at=(0, -0.42, 0), n=14, sides=5).scale(0.8, 1, 1),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    # boards in XY, +X = the open side with the clasp
    board_ = plate(box(-W, -H, W, H), 0.03, "hebel", bevel=0.015, sharp=False, rim=0.02)
    corner = plate(poly([(W + 0.01, H + 0.01), (W - 0.24, H + 0.01), (W - 0.14, H - 0.1), (W - 0.1, H - 0.16), (W + 0.01, H - 0.26)]), 0.018, "stal", bevel=0.015, sharp=False, rim=0.008)
    face = join(
        mirror(mirror(corner.move(0, 0, 0), "x"), "y"),
        plate(disc(0.27, 20, hole=0.2), 0.02, "okucie", bevel=0.02, sharp=False, rim=0.008),
        ball(0.12, "ksiezyc", at=(0, -0.05, 0), sides=12, rings=7).scale(1, 1, 0.55),
        # a wolf's head howling over the moon
        plate(poly([(-0.17, 0.02), (-0.13, 0.07), (-0.16, 0.11), (-0.1, 0.13), (-0.12, 0.19), (-0.05, 0.18), (-0.06, 0.26), (0.0, 0.2), (0.06, 0.25), (0.15, 0.33), (0.17, 0.3),
                    (0.11, 0.2), (0.17, 0.21), (0.15, 0.17), (0.08, 0.12), (0.09, 0.04), (0.05, 0.02)]), 0.035, "stal", bevel=0.018).move(0, 0.03, 0),
        copies(plate(tooth([(-0.05, 0.16), (0.03, 0), (0.06, -0.18)], [0.004, 0.035, 0.004]), 0.012, "stal", bevel=0.01), [dict(move=(0.1 + 0.07 * i, -0.33, 0)) for i in range(3)]),
    )
    paper_ = plate(box(-W + 0.03, -H + 0.035, W - 0.05, H - 0.035), D - 0.03, "kartki", bevel=0)
    return join(
        board_.move(0, 0, D), board_.copy().move(0, 0, -2 * D) if False else plate(box(-W, -H, W, H), 0.03, "hebel", bevel=0.015, sharp=False, rim=0.02).move(0, 0, -D),
        paper_,
        sweep(line((-W, -H, 0), (-W, H, 0), 5), D + 0.03, "hebel", sides=10, flat=1),
        copies(band(D + 0.03, 0, 0.09, "okucie", sides=10), [dict(move=(-W, y, 0)) for y in (-0.4, -0.13, 0.13, 0.4)]),
        face.move(0, 0, D + 0.035),
        mirror(corner.copy(twin=False), "y").move(0, 0, 0) if False else None,
        # a paw for a clasp: a strap and three claws over the edge
        plate(box(W - 0.12, -0.09, W + 0.06, 0.09), D + 0.05, "hebel", bevel=0.02, sharp=False, rim=D + 0.02),
        copies(claw(0.2, 0.04, bend=0.55).turn(z=82), [dict(move=(W + 0.04, y, D + 0.07)) for y in (-0.08, 0.0, 0.08)]),
        ball(0.05, "ksiezyc", at=(W + 0.02, 0.0, D + 0.05), sides=8, rings=5),
    )


def orb():
    base = join(
        turned([(0.0, -0.4), (0.3, -0.4), (0.33, -0.36), (0.25, -0.27), (0.2, -0.2), (0.23, -0.14)], "okucie", sides=12),
        ring(plate(poly([(0.0, -0.42), (0.13, -0.4), (0.06, -0.28), (0, -0.16), (-0.06, -0.28), (-0.13, -0.4)]), 0.03, "stal", bevel=0.03).turn(x=-14).move(0, 0, 0.31), 6),
        tufts([(v3(0.23 * math.cos(a), -0.18, 0.23 * math.sin(a)), v3(math.cos(a), -0.35, math.sin(a))) for a in [TAU * i / 14 for i in range(14)]], "futro", length=0.16, r=0.07),
        join(*[claw(l, 0.06, bend=-0.95).turn(z=-34).move(0.2, -0.24, 0).turn(y=a) for l, a in ((0.52, 0), (0.62, 72), (0.62, -72), (0.56, 144), (0.56, -144))]),
    )
    return join(base, ball(0.29, "ksiezyc", at=(0, 0.1, 0), sides=18, rings=12)).move(0, 0.0, 0)


def relic():
    return join(
        grip(-0.42, -0.08, 0.06),
        turned([(0.06, 0), (0.09, -0.03), (0.05, -0.1), (0, -0.15)], "okucie", at=(0, -0.4, 0), sides=6),
        band(0.06, -0.38, 0.05, "okucie", sides=8), band(0.06, -0.08, 0.08, "okucie", sides=8),
        turned([(0.06, 0), (0.15, 0.06), (0.17, 0.1), (0.12, 0.13)], "okucie", at=(0, -0.05, 0), sides=6),
        crystal(0.13, 0.4, "ksiezyc", at=(0, 0.26, 0), sides=6),
        ring(sweep(curve([(0.13, 0.05, 0), (0.2, 0.26, 0), (0.11, 0.47, 0)], 7), 0.022, "stal", sides=5), 6),
        turned([(0.13, 0), (0.15, 0.03), (0.06, 0.09), (0.04, 0.12), (0, 0.26)], "okucie", at=(0, 0.44, 0), sides=6),
        ring(claw(0.34, 0.045, bend=-0.6).turn(z=-30).move(0.13, 0.06, 0), 4, start=30),
        ring(claw(0.16, 0.03, bend=0.5).turn(z=-50).move(0.08, 0.47, 0), 4, start=30),
    )


# what the ornaments of rarity (ozdoby.py) are made of and where they sit
def spur_(mat):
    """The claw of the ornaments: fewer sides, there are dozens of them."""
    return horn([(0, 0, 0), (-0.15, 0.42, 0), (0, 0.8, 0), (0.34, 1, 0)], 0.13, mat, sides=5, n=6, flat=0.75)


MOTIF = dict(spur=lambda: spur_("pazur"), noble=lambda: spur_("srebro"), trim="okucie", gem="ksiezyc", glow="ksiezyc", cloth="wstega")
SPOTS = {
    "sword1h": dict(blade=[(0.7, -0.185, 0.185, 0.06), (1.6, -0.165, 0.165, 0.052), (2.4, -0.15, 0.15, 0.045), (2.98, 0, 0, 0.01)], guard=0.5, r=0.1, neck=0.33),
    "saber1h": dict(blade=saber_stations(), guard=0.42, r=0.1, neck=0.33),
    "sword2h": dict(blade=[(1.42, -0.19, 0.19, 0.065), (2.4, -0.185, 0.185, 0.058), (3.4, -0.17, 0.17, 0.05), (4.22, 0, 0, 0.01)], guard=1.14, r=0.1, neck=0.96),
    "axe1h": dict(socket=1.45, r=0.1), "mace1h": dict(socket=1.45, r=0.1), "flail1h": dict(socket=0.92, r=0.1, centre=(0.42, 1.35, 0), R=0.4),
    "scepter": dict(socket=1.15, r=0.09), "wand": dict(socket=1.0, r=0.075), "axe2h": dict(socket=2.3, r=0.1, hands=1.0),
    "hammer2h": dict(socket=2.55, r=0.1, hands=1.0), "spear2h": dict(socket=2.72, r=0.09, hands=1.0), "staff": dict(socket=2.55, r=0.115, hands=0.6),
    "runestaff": dict(socket=2.6, r=0.1, hands=0.6), "holystaff": dict(socket=2.45, r=0.1, hands=0.6, wings=90),
    "shortbow": dict(limb=limb_(1.66, 0.5), r=0.1, string=(-0.485, 1.66)), "bow": dict(limb=limb_(2.05, 0.62), r=0.105, string=(-0.6, 2.05)),
    "longbow": dict(limb=limb_(2.55, 0.66), r=0.11, string=(-0.64, 2.55)),
    "crossbow": dict(front=1.5, tip=(0.02, 1.06, 1.0), top=0.15), "heavycrossbow": dict(front=1.87, tip=(0.02, 1.32, 1.26), top=0.19),
}
