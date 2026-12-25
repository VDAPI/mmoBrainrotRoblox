"""Frozen Hold (frostpeak_hold), team models: python3 build.py [name,name]
1 unit = 1 stud, Z up, front = -Y (to the room), origin = floor in the middle of the foot. One mesh per colour: cave_hold_<name>_01_<colour>__<Roblox material>."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from kit_hold import *
import kit_hold as K


# ------------------------------------------------------------------------------------------------------ the masonry
def stones(m, x0, x1, z0, z1, y, n, seed, M=None, m2=None):
    """single hewn stones standing out of a plain wall: the masonry is read without drawing every joint"""
    r = random.Random(seed)
    for i in range(n):
        w, h = r.uniform(2.2, 4.2), r.choice((1.3, 1.5, 1.8)); x, z = r.uniform(x0 + w / 2, x1 - w / 2), z0 + round(r.uniform(0, z1 - z0 - h) / 1.7) * 1.7 + h / 2
        block(m2 if m2 and r.random() < .4 else m, (x, y + .25, z), (w, 1.1 + r.uniform(0, .4), h), i + seed * 50, M)


def merlons(x0, x1, z, y, n, seed, M=None, w=3.3, h=3.4, d=2.6, gone=()):
    r = random.Random(seed); s = (x1 - x0) / n
    for i in range(n):
        if i in gone: continue
        x = x0 + s * (i + .5); k = h * r.uniform(.86, 1.04); block('slate', (x, y, z + k / 2), (w, d, k), i + seed, M, j=.07)
        hull('snow', [(x + a * w * .54, y + b * d * .56, z + k - .05) for a in (-1, 1) for b in (-1, 1)] + [(x + r.uniform(-.8, .8), y + r.uniform(-.3, .3), z + k + r.uniform(.6, 1.1)), (x - w * .3, y, z + k + .6), (x - w * .5, y - d * .58, z + k - r.uniform(.3, .9))], M)


def slit(x, z, y, M=None, h=5):
    """an arrow slit: one narrow dark gap in a whole frame of dressed stone"""
    plate('void', [(x - .62, z - h / 2 - .3), (x + .62, z - h / 2 - .3), (x + .62, z + h / 2 + .3), (x - .62, z + h / 2 + .3)], y - .3, y + .4, M)
    for k in (-1, 1): box('trim', (x + k * 1.12, y - .15, z), (1.1, 1.3, h + .4), M)
    block('trim', (x, y - .2, z + h / 2 + .7), (3.9, 1.6, 1.2), 5, M, j=.03); block('trim', (x, y - .25, z - h / 2 - .7), (4.3, 1.8, 1.1), 7, M, j=.03)


def curtain(gone=(3,), sd=1):
    """a length of the curtain wall, 42 wide, 22 to the tops of the merlons; its back in the rock"""
    hull('dark', [(x, y, z) for x in (-21, 21) for y, z in ((-2.4, -3), (6, -3), (-2.4, .8), (-.6, 3.0), (6, 3.0))]); box('slate', (0, 2.7, 10), (42, 6, 14.6))
    for k in (-1, 1): hull('trim', [(k * 19 + a, y, z) for a in (-1.7, 1.7) for y, z in ((-2.6, -3), (3, -3), (-2.6, 5), (-1.6, 12.4), (-1.0, 14.4), (3, 14.4))])  # buttresses
    stones('slate', -16.6, 16.6, 3.4, 14.4, -.4, 15, sd, None, 'dark')
    for i in range(9): hull('trim', [(-18 + 4.5 * i + a, y, z) for a in (-.6, .6) for y, z in ((-.2, 14.6), (-1.6, 16.6), (-1.6, 17.2), (1, 17.2), (1, 14.6))])  # corbels
    block('trim', (0, .4, 17.6), (42, 4.6, 1.2), 5, None, j=.004); merlons(-21, 21, 18.2, -.5, 7, sd, None, gone=gone)
    stones('trim', -15, 15, 4, 13, -.35, 4, sd + 9)


def curtainb():
    """the same wall with a great banner of the order and a torn walkway"""
    curtain((0, 5), 4); f = lambda u, v: ((u - .5) * 8.4, -2.7 - .5 * math.sin(u * 7 + v * 2) * (.3 + v) - .3 * v, 15.2 - v * 11.6 + (2.6 * abs(u - .5) * 2 if v > .99 else 0))
    grid(f, 6, 6, 'cloth'); box('silver', (0, -2.6, 15.5), (9.8, .5, .5)); sign('silver', (0, 10.8), 2.4, -3.75, -3.3)
    for k in (-1, 1): box('trim', (k * 3.6, -1.4, 15.4), (.7, 3, .7))


def curtainx():
    """the wall broken by the ice: a ragged gap in the middle, glacier pressing through it"""
    r = random.Random(8)
    for k in (-1, 1):
        prof = [(21, -3), (9.5, -3), (8.0, 3), (10.5, 6), (8.8, 10), (12.0, 13), (11.0, 17.2), (21, 17.2)]; plate('slate', [(k * x, z) for x, z in prof], -.3, 5.7)
        hull('dark', [(k * x, y, z) for x in (8.6, 21) for y, z in ((-2.4, -3), (6, -3), (-2.4, .8), (-.6, 3.0), (6, 3))]); hull('trim', [(k * 19 + a, y, z) for a in (-1.7, 1.7) for y, z in ((-2.6, -3), (3, -3), (-2.6, 5), (-1, 14.4), (3, 14.4))])
        for i, z in enumerate((1.6, 4.6, 8.0, 11.6, 15)): block('trim' if i % 2 else 'slate', (k * (9.6 + (i % 3) * .9), -.2, z), (3.4, 2.4, 2.2), i + 9 * k, None, (0, r.uniform(-14, 14), 0))
        stones('slate', *((-20, -13) if k < 0 else (13, 20)), 4, 14, -.4, 4, k + 5, None, 'dark'); block('trim', (k * 16.5, .4, 17.6), (9.4, 4.6, 1.2), 5); merlons(*((-21, -12.6) if k < 0 else (12.6, 21)), 18.2, -.5, 2, 3 + k)
    SNOW[0] = .5; BIAS[0] = -.06
    grid(lambda u, v: (-11.5 + 23 * u, 3.6 - 6.4 * math.sin(pi * min(1, u * 1.02)) * (1 - v) ** .8 - 1.5 * v, -2 + 21 * v + 1.5 * math.sin(u * 9)), 7, 7, 'ICE', 1.0, 4); fringe(-9, 9, 1.2, 18.4, 8, 5, None, 3.4)
    for x, y, s, sd in ((-8, -6, 2.4, 1), (5.5, -8, 1.9, 2), (10.5, -5.4, 2.6, 3), (-3, -7.5, 1.3, 4)): block('trim' if sd % 2 else 'slate', (x, y, s * .3), (s * 1.5, s * 1.2, s), sd, None, (12 * sd, 17, 40 * sd), .1)
    SNOW[0] = 0; BIAS[0] = 0


def tower():
    """half a round tower in the corner of a hall: battered foot, corbelled fighting top; radius 11, 33 high"""
    ringbody('dark', [(0, -3), (13, -3), (12.6, 1), (11, 5), (0, 5)], 12); ringbody('slate', [(0, 5), (11, 5), (10.7, 21), (0, 21)], 12)
    ringbody('trim', [(0, 10.6), (11.35, 10.6), (11.35, 11.8), (0, 11.8)], 12); ringbody('trim', [(0, 23.2), (12.9, 23.2), (12.9, 24.6), (0, 24.6)], 12); ringbody('dark', [(0, 20.5), (11, 20.5), (12.4, 23.2), (0, 23.2)], 12)
    r = random.Random(4)
    for i in range(12):
        a = 30 * i + 15; M = at(rz=a) @ at(0, -10.72 + .2, 0)
        hull('trim', [(x, y, z) for x in (-.7, .7) for y, z in ((-.2, 19.6), (-2.2, 22.9), (-2.2, 23.3), (.6, 23.3), (.6, 19.6))], M)
        if i % 2: merlons(-2.7, 2.7, 24.6, -.9, 1, i, M, 4.2, 3.8, 2.4)
        if a < 130 or a > 230: stones('slate', -2.4, 2.4, 5.4, 20, -.5, 2, i + 60, M, 'dark')
    for a, z in ((-28, 15.6), (24, 15.6), (0, 8.0)): slit(0, z, -10.95 + .2, at(rz=a), 4.4)


def towerx():
    """the tower the glacier broke: the head is gone, ice wells out of it and runs down one side"""
    ringbody('dark', [(0, -3), (13, -3), (12.6, 1), (11, 5), (0, 5)], 12); r = random.Random(14)
    H = [14 + 8 * abs(math.sin(i * .8 + .6)) + r.uniform(-1.5, 1.5) for i in range(12)]
    V = [(math.cos(2 * pi * i / 12) * q, math.sin(2 * pi * i / 12) * q, z) for q, z in ((11, 5), (10.8, 13)) for i in range(12)] + [(math.cos(2 * pi * i / 12) * 10.7, math.sin(2 * pi * i / 12) * 10.7, H[i]) for i in range(12)] + [(math.cos(2 * pi * i / 12) * 8, math.sin(2 * pi * i / 12) * 8, H[i] - 1) for i in range(12)]
    add('slate', V, [(j * 12 + i, j * 12 + (i + 1) % 12, j * 12 + 12 + (i + 1) % 12, j * 12 + 12 + i) for j in range(3) for i in range(12)] + [tuple(reversed(range(12))), tuple(range(36, 48))])
    ringbody('trim', [(0, 10.6), (11.35, 10.6), (11.35, 11.8), (0, 11.8)], 12); slit(0, 8, -10.75, at(rz=-22), 4.4)
    for i in range(12): stones('slate', -2.4, 2.4, 5.4, 13, -.5, 2, i + 80, at(rz=30 * i + 15) @ at(0, -10.5, 0), 'trim')
    SNOW[0] = .6; hull('ICE', [(math.cos(a) * 8.6, math.sin(a) * 8.6, 13) for a in (0, 1, 2, 3, 4, 5)] + [(-4, -3, 27), (3, 1, 30), (5, -5, 25), (-6, 3, 23), (8.4, -4, 21), (0, -8.8, 21.5)]); SNOW[0] = .2
    for a, l, w in ((14, 17, 4.6), (34, 21, 5.2), (52, 13, 4)):  # tongues over the edge
        M = at(rz=a); hull('ICE', [(-w * .8, -7.5, 21), (w * .8, -7.5, 21), (-w, -11.6, 20.4), (w, -11.4, 19.4), (-w * .7, -12.8, 17), (w * .6, -12.6, 16), (-w * .4, -12.2, 21 - l * .8), (w * .3, -12.0, 21 - l), (0, -9.4, 21 - l), (-w * .6, -9.6, 14)], M)
    fringe(-6, 8, -11, 17.5, 9, 6, at(rz=30), 2.4, 6); SNOW[0] = 0
    for x, y, s, sd in ((-11, -11, 2.6, 1), (-7, -13.6, 1.8, 2), (13, -9, 2.2, 3)): block('trim' if sd % 2 else 'slate', (x, y, s * .35), (s * 1.5, s * 1.2, s), sd, None, (12 * sd, 17, 40 * sd), .1)


def archstones(m, w, z, y0, y1, n=7, t=2.2, M=None, rise=.72, key=None):
    """a low arch of wedge stones over an opening w wide, springing at z"""
    r = w / 2; e = lambda a, q: (math.cos(a) * q, z + math.sin(a) * (r * rise + q - r))
    for i in range(n):
        a, b = pi * i / n + .012, pi * (i + 1) / n - .012; R_ = r + t + (.7 if i == n // 2 else .2 * (i % 2)); plate(key if key and i == n // 2 else m, [e(a, r), e(a, R_), e(b, R_), e(b, r)], y0 - (.5 if i == n // 2 else .15 * (i % 2)), y1, M)


def gate():
    """the frame of a passage: a giants' arch between two small turrets, 21.6 clear, 34 wide, 27 high"""
    for k in (-1, 1):
        M = at(k * 14.6, 0, 0); hull('dark', [(a, b, z) for z, q in ((-3, 1), (2.2, 1)) for a, b in ((-3.8, -4.2), (3.8, -4.2), (-3.8, 5), (3.8, 5))] + [(a, b, 3.2) for a in (-3.2, 3.2) for b in (-3.6, 5)], M)
        box('slate', (0, .8, 12), (6.2, 8.4, 18), M); block('trim', (0, .6, 21.6), (7.8, 10, 1.5), 3 + k, M, j=.02); stones('slate', -3.1, 3.1, 3.6, 20, -3.45, 5, 20 + k, M, 'dark'); merlons(-3.8, 3.8, 22.3, -2.6, 2, 9 + k, M, 2.7, 3.2, 3)
    box('slate', (0, 2, 21.9), (23.4, 5, 3.2)); archstones('trim', 21.9, 15.4, -2.0, 5, 9, 2.4, None, .5); block('trim', (0, 1, 23.6), (22, 6.4, 1.1), 6, None, j=.01); merlons(-9.6, 9.6, 24.1, -.6, 4, 21, None, 2.9, 2.8, 2.2, (2,))


def gatex():
    """the frame of a passage half grown over: the right turret stands in ice, long icicles under the arch"""
    gate(); SNOW[0] = .5
    hull('ICE', [(11.4, 5, -3), (21, 5, -3), (11.6, -6, -3), (20.5, -7, -3), (11.6, -5.2, 6), (19, -6.4, 5), (12.2, -4.6, 15), (18.6, -4.8, 14), (13, -4, 21), (17.8, -3.8, 23), (19.4, 4, 22), (15, 0, 27.5)]); hull('ICE', [(17, -3, -3), (24, -3, -3), (18, -8.4, -3), (22.5, -7.4, -3), (18.4, -6.6, 7), (21, -4, 11), (22, 3, 9), (17, 3, 9)])
    SNOW[0] = 0; fringe(2, 11.5, -2.2, 19.6, 3.4, 4, None, 2.6, 5); mound(-15, -5, 6, 4, 2.2, 5)


def arcade(ice_=False, sd=1):
    """a bay of the courtyard's cloister, 27 wide, two floors, 33 to the merlons; its dark walks are 8 deep"""
    r = random.Random(sd); box('void', (0, 8.6, 15), (27, 1, 30)); box('dark', (0, 4.4, -1.3), (27, 9.4, 3.4))
    for i, x in enumerate((-13.5, -4.5, 4.5, 13.5)):
        e = 1 if 0 < i < 3 else .6; cx = x if 0 < i < 3 else x - math.copysign(.55, x)
        hull('trim', [(cx + a * e, b, z) for z, a, b in ((-3, 1.7, -1.9), (-3, 1.7, 1.9), (-3, -1.7, -1.9), (-3, -1.7, 1.9), (.6, 1.7, -1.9), (.6, -1.7, -1.9), (.6, 1.7, 1.9), (.6, -1.7, 1.9), (2.0, 1.5, -1.6), (2.0, -1.5, -1.6), (2.0, 1.5, 1.6), (2.0, -1.5, 1.6))])
        hull('slate', [(cx + math.cos(j * pi / 4 + .39) * 1.15 * e, math.sin(j * pi / 4 + .39) * 1.15, z) for j in range(8) for z in (1.6, 9.2)]); hull('trim', [(cx + a * e, b, z) for z, q in ((8.9, 1.15), (10.6, 2.0), (11.2, 2.0)) for a in (-q, q) for b in (-q * .95, q * .95)])
        hull('slate', [(cx + a * e, b, z) for z in (19.2, 25.4) for a in (-.95, .95) for b in (-1.1, 1.1)]); hull('trim', [(cx + a * e, b, z) for z, q in ((25, 1.0), (26.2, 1.6), (26.8, 1.6)) for a in (-q, q) for b in (-q, q)])
    for j, x in enumerate((-9, 0, 9)):
        M = at(x, 0, 0); archstones('trim', 6.6, 11.0, -1.2, 1.4, 7, 1.3, M, .62); archstones('trim', 7.0, 26.4, -1.0, 1.2, 5, 1.1, M, .4)
        plate('slate', [(-4.5, 11)] + [(math.cos(a) * 3.35, 11 + math.sin(a) * 2.05) for a in (pi, 2.3, 1.57, .84, 0)] + [(4.5, 11), (4.5, 15.6), (-4.5, 15.6)], -.8, 1.2, M)
        plate('slate', [(-4.5, 26.4)] + [(math.cos(a) * 3.5, 26.4 + math.sin(a) * 1.35) for a in (pi, 1.57, 0)] + [(4.5, 26.4), (4.5, 29.4), (-4.5, 29.4)], -.7, 1.2, M)
        for b in (-2.4, -.8, .8, 2.4): box('slate', (x + b, -.6, 18.2), (.62, .7, 2.2))
    block('trim', (0, 3, 16.2), (27, 10, 1.3), 2, None, j=.004); block('trim', (0, -.6, 19.6), (27, 1.4, .7), 3, None, j=.01); block('trim', (0, 3, 29.9), (27, 9.6, 1.1), 4, None, j=.004); merlons(-13.5, 13.5, 30.4, -.6, 5, sd, None, 3.2, 2.9, 2.4, (3,) if ice_ else (1,))


def pennant():
    """a pennon of the order for a pillar of the cloister; origin at the pillar's foot, 7 to 17 high (fine)"""
    f = lambda u, v: ((u - .5) * 3.9, -2.3 - .35 * math.sin(u * 4 + 1) * (.3 + v), 16.6 - v * 8.6 + (2.2 * abs(2 * u - 1) if v > .99 else 0)); V = [f(a / 3, b / 3) for b in range(4) for a in range(4)]; F = [(b * 4 + a, b * 4 + a + 1, b * 4 + a + 5, b * 4 + a + 4) for b in range(3) for a in range(3)]
    add('cloth', V, F, open_=(0, -1, 0)); add('cloth', V, F, open_=(0, 1, 0)); sign('silver', (0, 13), 1.25, -3.0, -2.5); box('silver', (0, -2.2, 16.8), (4.6, .9, .4))


def crest():
    """the shield of the order over a gate; origin at the gate's foot (fine)"""
    heater(at(0, -2.9, 20.9), 3.1); sign('silver', (0, 21.1), 1.9, -3.7, -3.2)


def arcadex():
    """the same bay full of ice: it pours out of two arches, over the balcony and hangs from it"""
    arcade(True, 6); SNOW[0] = .55
    hull('ICE', [(-1, 7, -3), (13.4, 7, -3), (0, -4.0, -3), (13.6, -4.6, -3), (1, -3.6, 3.4), (12.6, -4.0, 5), (4, -3, 9), (13, -2.6, 11.4), (9, 0, 13.2), (3, 6, 11), (13, 6, 12)]); hull('ICE', [(5.4, 7, 16), (13.6, 7, 16), (5.8, -2.6, 16.6), (13.6, -3.2, 16.4), (7, -2.0, 21), (13, -2.2, 24), (10, 4, 26), (6, 5, 22)])
    hull('ICE', [(-13, 7, 16.4), (-6, 7, 16.4), (-12.6, -2, 16.7), (-7, -2, 16.7), (-11, 1, 20), (-8, 4, 19.4)]); SNOW[0] = 0; fringe(4.6, 13.4, -2.2, 16, 7, 3, None, 3, 5); fringe(-12.6, -6, -2.0, 15.8, 4.5, 8, None, 2.4, 3)


def roofbeams(*sides):
    """a braced timber arch over a hall, 100 long (scale x), of straight hewn beams scarfed into one another under plates. Each side is (kind, x0, x1, top): 'pier' = a stub of
    masonry on the walk of the curtain wall carries the beam, 'pilaster' = a stone pilaster from the ground, its cap carries a post and the brace; x1 lies in the rock"""
    box('timber', (0, 0, 32.0), (33, 2.5, 2.3))
    for k, (kind, x0, x1, t) in zip((-1, 1), sides):
        xm = (x0 + x1) / 2; tip = x0 - (4.0 if kind == 'pier' else 8.4); beam = lambda a, b, r_: tube('timber', [a, b], r_, 4, None, pi / 4)
        beam((k * (x1 - .5), 0, t + 1.0), (k * 30.5, .15, 28.2), 1.75); beam((k * 33.4, -.15, 26.6), (k * 13.4, -.1, 32.1), 1.65)  # two straight lengths
        for x, z, a in ((32, 27.3, 24), (15, 31.8, 8)): M = at(k * x, 0, z, ry=k * a); box('timber', (0, 0, 0), (4.6, 3.3, 3.2), M); [box('timber', (q, 0, 0), (.7, 3.9, .7), M) for q in (-1.3, 1.3)]
        box('timber', (k * (tip + x1 + 1) / 2, 0, t + .95), (x1 + 1 - tip, 1.9, 2.1)); beam((k * (tip + 1.0), 0, t + 1.2), (k * (tip - 6.4), 0, 27.6), 1.0)
        if kind == 'pier':
            block('trim', (k * xm, 0, t - .55), (x1 - x0 + 1.4, 5.4, 1.3), 3 + k, None, j=.02); block('trim', (k * xm, 0, t - 3.2), (x1 - x0, 4.6, 5.0), 5 + k, None, j=.02)
        else:
            z = 12.6; hull('trim', [(k * x, y, h) for x, w, h in ((x0 - 1.2, 3.0, -3), (x0 - 1.2, 3.0, 1.6), (x0, 2.3, 2.8)) for y in (-w, w)] + [(k * x1, y, h) for y in (-3, 3) for h in (-3, 1.6)] + [(k * x1, y, 2.8) for y in (-2.3, 2.3)])
            box('trim', (k * xm, 0, z / 2 + .6), (x1 - x0, 4.4, z - 1)); [block('trim', (k * (xm - .25), 0, h), (x1 - x0, 5.0, 1.5), int(h) + k, None, j=.03) for h in (4.9, 8.9)]
            hull('trim', [(k * x, y, h) for x, w, h in ((x0, 2.2, z - .6), (x0 - 2.0, 3.0, z + 1), (x0 - 2.0, 3.0, z + 2.1)) for y in (-w, w)] + [(k * x1, y, h) for y in (-2.6, 2.6) for h in (z - .6, z + 2.1)])
            box('timber', (k * (x0 + .4), 0, (z + 1.8 + t) / 2), (2.2, 2.0, t - z - .8)); beam((k * (x0 - .4), 0, z + 1.9), (k * (tip + 1.4), 0, t + .8), 1.0)


def truss():
    """the roof of the gate hall: both ends on the curtain walls"""
    roofbeams(('pier', 43.4, 49, 21.8), ('pier', 43.4, 49, 21.8))


def trussb():
    """the roof of the barracks: one end on the curtain wall, one on a pilaster"""
    roofbeams(('pier', 45.8, 50, 20.0), ('pilaster', 45.4, 52, 19.4))


def trussc():
    """the roof of the commander's hall: two pilasters"""
    roofbeams(('pilaster', 45.4, 52, 19.4), ('pilaster', 45.4, 52, 19.4))


def browlump(x, w, zlo, zhi, yf, yb, q):
    """a lump of a brow: broad and slanting at the top, narrowing to a crooked point below; a long one (a corner) is a hanging tongue"""
    h = zhi - zlo; t = q.uniform(-.4, .4) * w; m = zlo + h * (.55 if h < 14 else .7)
    hull('ICE', [(x + a * w * q.uniform(.8, 1.25), y, z + q.uniform(-1, 1)) for a in (-1, .1, 1) for y, z in ((yb, zhi - 1), (yf * .3, zhi + .3 - abs(a) * 1.6), (yf * (1.05 - .3 * abs(a)), m + h * .12))] + [(x + a * w * .8, yb, m) for a in (-1, 1)] + [(x + t + a * w * .42, y, zlo + h * .16 + q.uniform(-.5, .5)) for a in (-1, 1) for y in (yf * .55, yb * .6)] + [(x + t, yf * .4, zlo)])


def brow():
    """a brow of ice over the lip of an alcove: 62 wide, it hangs 6 studs out of the wall, its lower edge ragged, the ends run down the corners; origin on the lip"""
    q = random.Random(21); BIAS[0] = -.1
    for x, w, lo, hi, yf in ((-30, 3.4, -19, 1.5, -4.2), (-26, 4.4, -9.5, 4.6, -6.4), (-20.5, 4.4, -4.6, 3.6, -5.2), (-14.2, 4.2, -6.4, 6.0, -7.2), (-7.6, 4.0, -2.6, 4.2, -5.4), (-1.2, 4.4, -4.4, 6.6, -6.6), (5.4, 3.8, -2.0, 3.6, -5.0), (11.6, 4.4, -5.6, 5.0, -7.4), (18, 4.0, -3.4, 6.2, -5.6), (24, 4.6, -7.6, 4.0, -6.4), (29.8, 3.2, -21, 1.8, -3.8)): browlump(x, w, lo, hi, yf, 7, q)
    for x, z, L in ((-27, -8.4, 7), (-22.6, -4.4, 3.4), (-15.4, -5.8, 8), (-12.8, -5, 4), (-3, -3.4, 5.6), (.4, -3.8, 2.6), (10.4, -4.8, 6.6), (13.2, -4.6, 3), (22.4, -6.6, 5), (25.6, -7, 9)): icicle((x, -3.4, z), L, .5 + L * .085, x)
    BIAS[0] = 0


def browb():
    """the torn head of the shield wall, 120 wide, origin on the lip: on the left a leaning lump of the old wall still stands out over the hall, in the middle only single stones are
    left, on the right the glacier has come through and runs down over the window"""
    q = random.Random(33); BIAS[0] = -.12; x = -59; i = 0
    while x < 58:
        w = q.uniform(5, 9); c = x + w / 2; lo = 2.4 if abs(c) < 15 else 0; up = 1.6 * math.sin(c * .13)
        if i % 4 != 2: block('slate' if i % 3 else 'trim', (c, 1.5 - q.uniform(0, 2.4), lo + up + q.uniform(-1.6, 1.0)), (w, 9, q.uniform(2.8, 4.6)), i, None, (q.uniform(-7, 7), q.uniform(-9, 9), 0), .06)
        block('slate', (c + 1.5, 2.4 - q.uniform(0, 1.6), lo + up + 4.2), (w * 1.05, 8, 4.4), i + 40, None, (0, q.uniform(-6, 6), 0), .06); x += w; i += 1
    M = at(-20, -4.5, 3, rx=9, ry=-7)  # the lump: four courses, each longer than the one under it, a battlement on it
    for j, (a, b, y) in enumerate(((-9, 4, 0), (-12, 7, -1.2), (-10.5, 10, -2.0), (-13.5, 8.4, -2.8))):
        x = a
        while x < b: w = q.uniform(3.6, 6.6); block('trim' if (j + int(x)) % 5 == 0 else 'slate', (x + w / 2, y - q.uniform(0, .8), -2.4 + 3.1 * j), (w - .15, 8.5, 3.05), int(x * 5) + j, M, (0, 0, q.uniform(-3, 3)), .05); x += w
    for x in (-10, -2.6, 4.6): block('slate', (x, -4.0, 11.6), (4.4, 5, 5), int(x), M, (0, q.uniform(-6, 6), 0), .07)
    for k in (-1, 1):
        for j in range(9): w = (5.4, 3.4, 6.4, 4.0)[(j + (k > 0)) % 4]; block('trim' if j % 4 == 1 else 'slate', (k * (60.5 - w / 2), 1.4 - q.uniform(0, 1.4), -2.6 - 3.3 * j), (w, 7, 3.2), j + 70 * k, None, (0, q.uniform(-7, 7), 0), .07)
    for x, w, lo, hi, yf in ((-55.5, 4.6, -9, 4, -5.4), (-6.6, 3.2, -4.6, 6, -4.8), (17.5, 4.4, -5.4, 5, -5.6), (24.4, 4.6, -9.6, 7, -7.4), (29.6, 4.0, -15.5, 6, -6.4), (35.4, 5.4, -28.5, 8, -8.0), (40.6, 6.4, -13.5, 12.6, -13.0), (45.4, 4.6, -21.5, 7, -8.2), (51.8, 5.6, -8.4, 9, -10.4), (57.0, 4.2, -25, 4, -5.4), (33.2, 5.0, -7.5, 10, -12.0)): browlump(x, w, lo, hi, yf, 6, q)
    for x, z, L in ((-53, -6, 5), (-24, -2.8, 6), (-20.6, -2.6, 2.6), (21, -8, 5), (26, -7, 9), (31.4, -12, 4), (39.4, -10, 11), (42.4, -10.6, 5), (48.6, -12, 6.6), (53, -6, 3)): icicle((x, -3.4, z), L, .5 + L * .085, x)
    BIAS[0] = 0


# --------------------------------------------------------------------------------------------- the frost flower
def flowerpetal(M, L, W, out, curl, tones, seed, th=.1, seg=6):
    """a broad crystal petal hanging down: out = how far its belly swings out, curl = how the tip turns up; a keel along it, no outline"""
    r = random.Random(seed); V = []
    for i in range(seg + 1):
        t = i / seg; w = W * (math.sin(pi * min(1, t * .86 + .1)) ** .8) * (1 - .5 * max(0, (t - .5) / .5)) * (1 if t < 1 else .02); a = t * t * curl; y = -out * (math.sin(t * 1.7) + .12 * a); z = -L * (t - .34 * a * t); k = 1 + .08 * r.uniform(-1, 1)
        V += [(-w * k, y + w * .22, z), (0, y - w * .3 - L * th * .25, z), (w * k, y + w * .22, z), (0, y + w * .34 + L * th * .2, z)]
    F, tn = [], []
    for i in range(seg):
        t = i / (seg - 1)
        for j in range(4):
            q = (i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j); s = min(len(tones[j]) - 1, int(t * (len(tones[j]) - 1) + .5)); F.append(q); tn.append(tones[j][s])
    c = [Vector(v) for v in V]
    for q, t in zip(F, tn):
        i = q[0] // 4; mid = sum((c[k] for k in range(i * 4, i * 4 + 8)), Vector()) / 8; d = sum((c[k] for k in q), Vector()) / 4 - mid; add(t, [c[k] for k in q], [(0, 1, 2), (0, 2, 3)] if r.random() < .5 else [(0, 1, 3), (1, 2, 3)], M, open_=d)


def flower():
    """the Frost Flower: a bell of ice hanging head down from the crack in the glacier, brightest in the cup, its petals fading to navy tips; four thick crystals grow out of the cup"""
    hull(lambda n, t, c: 'ice3' if n.z < .1 and R.random() < .5 else 'ice2', [(math.cos(a) * q, math.sin(a) * q, z) for i in range(9) for a, q, z in ((i * .7, 3.6, 49.4), (i * .7 + .2, 5.8, 53.2), (i * .7 + .4, 4.4, 57))]); BIAS[0] = -.05
    for i in range(5):  # the twisted stem: five strands
        a = i * 2 * pi / 5; tube('ICE', [(math.cos(a + z * .09) * q, math.sin(a + z * .09) * q, z) for z, q in ((54, 2.4), (60, 2.0), (65, 3.4), (71, 7), (78, 11))], [2.3, 1.8, 2.0, 2.6, 2.6], 5)
    BIAS[0] = 0
    A, B, IN = ('glow', 'glow', 'ice3', 'ice3', 'ice2', 'ice2', 'ice1'), ('glow', 'ice3', 'ice3', 'ice2', 'ice2', 'ice1', 'ice1'), ('glow', 'glow', 'ice3', 'ice3', 'ice2', 'ice1', 'ice1')
    for i in range(8): flowerpetal(at(0, 0, 53, rz=45 * i + 8 + 4 * (i % 2)), 27 + 2.6 * (i % 3), 6.2, 23.5, 1.8, (A, B, IN, IN), i, seg=7)
    for i in range(7): flowerpetal(at(0, 0, 51.5, rz=51.4 * i + 30), 27 + 3 * (i % 2), 4.0, 13, 1.0, (A, B, IN, IN), 20 + i, seg=7)
    for d, L, w, s in (((.1, -.08, -1), 24, 3.0, 5), ((.36, .2, -1), 17.5, 2.4, 6), ((-.34, .24, -1), 19.5, 2.5, 7), ((-.02, -.4, -1), 14.5, 2.2, 8)): crystal((d[0] * 7, d[1] * 7, 46), d, L, w, s, None, ('core', 'lil', 'core', 'glow', 'core', 'lil'))


def roots():
    """the roots of the Frost Flower: thick ridges of ice spread under the vault of the courtyard, down to its corners"""
    Z = [(4, 66), (16, 63.5), (28, 60.5), (40, 56.0), (50, 50.0), (58, 45), (66, 40), (70, 33)]; r = random.Random(6); BIAS[0] = -.14
    for i in range(8):
        a0 = 45 * i + 22.5 + r.uniform(-5, 5); w = r.uniform(-7, 7); P = [(math.cos(math.radians(a0 + w * math.sin(q / 16))) * q, math.sin(math.radians(a0 + w * math.sin(q / 16))) * q, z) for q, z in Z[:8 if i % 3 else 7]]
        tube('ICE', P, [3.6, 3.1, 2.7, 2.4, 2.1, 1.9, 1.6, 1.0][:len(P)], 5)
        for j, d in ((2, 22), (3, -20), (4, 16)):  # branches
            q0, z0 = Z[j]; q1, z1 = Z[j + 1]; q2, z2 = Z[min(7, j + 2)]; b = lambda q, k: (math.cos(math.radians(a0 + d * k)) * q, math.sin(math.radians(a0 + d * k)) * q)
            tube('ICE', [(*b(q0, 0), z0), (*b(q1, .5), z1 + .4), (*b(q2 - 3, 1), z2 + 2)], [1.7, 1.3, .5], 4)
        if i % 2: icicle((*[math.cos(math.radians(a0)) * 40, math.sin(math.radians(a0)) * 40], 55), 9, 1.3, i); icicle((math.cos(math.radians(a0 + 5)) * 37, math.sin(math.radians(a0 + 5)) * 37, 57), 5.5, 1.0, i + 9)
    # the slit in the vault (skyhole of CaveShapes): two torn lips of ice, dark ice deep between them. Along X, 82 long, at y = 0.5 (the slit's line is z = -7)
    q = random.Random(17); top = lambda x: 65.6 - .0052 * abs(x) ** 2.02; n = 17; X = [-46 + 92 * i / n for i in range(n + 1)]; e = lambda x: min(1, (46 - abs(x)) / 9)
    grid(lambda u, v: (-45 + 90 * u, .5 + 13 * (v - .5), top(-45 + 90 * u) - 1.2 + 6 * math.sin(pi * v) * e(-45 + 90 * u)), 18, 4, lambda n, t, c: 'deep' if q.random() < .7 else 'ice1', .7, 5, None, (0, 0, -1))
    BIAS[0] = -.3
    for k in (-1, 1):
        for a, b in zip(X, X[1:]):
            m, w = (a + b) / 2, (b - a) / 2 * q.uniform(1.0, 1.35); g = q.uniform(1.3, 3.4) * e(m) + .2; d = q.uniform(.5, 1.7); z = top(m); o = q.uniform(8, 13.5) * (.5 + .5 * e(m))
            hull('ICE', [(m + c * w, .5 + k * y, z + h) for c in (-1, 1) for y, h in ((g + q.uniform(-.5, .5), .6), (g + .8 + q.uniform(-.4, .6), -d * .8), (5.2 + q.uniform(-1, 1.2), -d * .5), (o, 1.0))] + [(m + q.uniform(-1, 1), .5 + k * (g + 1.8), z - d * 1.25)])
    for x, y, L in ((-31, 2.6, 6), (-28.6, -2.4, 3.4), (-19, -3, 8), (21, 3, 5), (24, -2.4, 9), (33, 2.4, 4)): icicle((x, y, top(x) - 1.4), L, .5 + L * .085, x)
    BIAS[0] = 0


def rosette():
    """the paving under the flower: slabs of slate round a frozen bloom, 58 across, 0.4 over the floor (fine)"""
    r = random.Random(2)
    for q0, q1, n in ((17, 21.5, 14), (22, 28.5, 18)):
        for i in range(n):
            if r.random() < .12: continue
            a, b = 2 * pi * (i + .06) / n, 2 * pi * (i + .94) / n; z = r.uniform(.12, .34); P = [(math.cos(t) * q, math.sin(t) * q) for t, q in ((a, q0), (a, q1 + r.uniform(-1.2, .8)), (b, q1 + r.uniform(-1.2, .8)), (b, q0))]
            m = r.choice(('slate', 'slate', 'trim', 'dark')); add(m, [(x, y, -.6) for x, y in P] + [(x, y, z) for x, y in P], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)])
    ringbody('silver', [(15.6, -.5), (16.5, -.5), (16.5, .3), (15.6, .3)], 28)
    for i in range(6):
        for (l, w, a, z), m in zip(((14.6, 3.4, 0, .26), (11, 2.2, 30, .2)), ('ICE', 'deep')):
            M = at(rz=60 * i + a); O = [(0, 1.2), (w, l * .5), (w * .7, l * .75), (0, l), (-w * .7, l * .75), (-w, l * .5)]; V = [(x, y, -.5) for x, y in O] + [(x, y, z) for x, y in O] + [(0, l * .55, z + .16)]
            BIAS[0] = .12; add(m, V, [(5, 4, 3, 2, 1, 0)] + [(k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k) for k in range(6)] + [(6 + k, 6 + (k + 1) % 6, 12) for k in range(6)], M); BIAS[0] = 0


def keep():
    """the swallowed keep behind the courtyard's broken side: a leaning square tower and a stair turret in a cliff of glacier; 62 wide, 50 high"""
    M = at(5, 7, 0, ry=5, rx=-3)
    box('slate', (0, 5, 17), (22, 14, 44), M); hull('dark', [(x, y, z) for x, y, z in ((-13, -4, -3), (13, -4, -3), (-13, 6, -3), (13, 6, -3), (-11.2, -2.2, 6), (11.2, -2.2, 6), (-11.2, 6, 6), (11.2, 6, 6))], M)
    for z in (13, 25.5): block('trim', (0, 4.6, z), (23.4, 15.4, 1.3), 2, M, j=.01)
    for i in range(6): hull('trim', [(-10 + 4 * i + a, y, z) for a in (-.7, .7) for y, z in ((-1.8, 35.4), (-3.8, 38), (-3.8, 39), (0, 39), (0, 35.4))], M)
    block('trim', (0, 4, 39.6), (26, 17, 1.6), 8, M, j=.01); merlons(-13, 13, 40.4, -3.2, 5, 3, M, 3.6, 4, 2.8, (3,)); stones('slate', -11, 11, 7, 35, -2.25, 22, 5, M, 'dark')
    for x, z, w, h in ((-5.2, 18.5, 3.4, 6.5), (5.2, 18.5, 3.4, 6.5), (0, 30.5, 4.2, 6.5)):  # windows, a cold light still burns in one
        plate('trim', [(x - w * .8, z - h / 2 - .8), (x + w * .8, z - h / 2 - .8), (x + w * .8, z + h / 2), (x, z + h / 2 + w * .7), (x - w * .8, z + h / 2)], -2.9, -1.5, M)
        plate('blue' if x == 0 else 'void', [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2), (x + w / 2, z + h / 2 - .4), (x, z + h / 2 + w * .32), (x - w / 2, z + h / 2 - .4)], -3.0, -1.4, M); box('trim', (x, -3.1, z), (.35, .3, h), M)
    SNOW[0] = .5
    def cliff(u, v):  # the glacier: buttresses of ice, higher at the sides, a hollow where the tower stands
        x = -33 + 66 * u; k = abs(x - 5) / 30; f = 3.6 * math.sin(x * .32 + 1) + 2.2 * math.sin(x * .71 + v * 2); top = 15 + 33 * min(1, k) ** .7
        return (x, 9 - 15 * (1 - v) ** 1.4 * (.75 + .3 * math.sin(x * .5)) + f * (1 - v * .6) + (4 if k < .35 else 0) * v, -3 + (top + 3) * v)
    grid(cliff, 20, 9, 'ICE', .95, 3); SNOW[0] = .2
    for x, y, L, s in ((-27, 3, 15, 1), (-14, 3, 9, 2), (24, 2, 13, 4)): fringe(x - 5, x + 5, y - 2.5, 40 - 7 * (s % 3), L, s, None, 4, 5, 6)
    hull('ICE', [(-8, -5, 38), (-13, -5, 41), (-14, 6, 44), (-6, 6, 45), (-9, -6, 30), (-13.5, -5, 27), (-12, -3, 20), (-15, 4, 26)]); SNOW[0] = 0
    for x, y, d, L, r_, s in ((-20, -7, (-.3, -.35, 1), 13, 2.3, 1), (-16.5, -8.5, (.15, -.5, 1), 8.5, 1.7, 2), (-24, -5, (-.55, -.2, 1), 9, 1.9, 3), (20, -7.5, (.35, -.4, 1), 11, 2.1, 4), (24, -6, (.6, -.2, 1), 7, 1.6, 5)): crystal((x, y, -3), d, L + 3, r_, s)
    for x, y, s, q in ((-6, -11, 2.6, 1), (3, -12.5, 2, 2), (10, -9.5, 3, 3), (-1, -8.5, 1.6, 4)): block('slate' if q % 2 else 'trim', (x, y, s * .3), (s * 1.6, s * 1.2, s), q, None, (14 * q, 12, 33 * q), .1)


def well():
    """the frozen well: the water stood up in it and froze as a fountain; 9 high"""
    for i in range(9): M = at(rz=40 * i); block('trim' if i % 2 else 'slate', (0, -5.2, .6), (3.9, 2, 3.6), i, M, j=.08)
    SNOW[0] = .2; hull('ICE', [(math.cos(i) * 4.6, math.sin(i) * 4.6, z) for i in range(7) for z in (.2, 1.9)]); r = random.Random(3)
    for i in range(9):
        a = i * 2.4; q = 1 + i % 3; tube('ICE', [(math.cos(a) * .9, math.sin(a) * .9, 1), (math.cos(a) * 1.0, math.sin(a) * 1.0, 6.4 + i % 3), (math.cos(a) * (2.2 + q * .4), math.sin(a) * (2.2 + q * .4), 7.2 + i % 3), (math.cos(a) * (3.4 + q * .5), math.sin(a) * (3.4 + q * .5), 3.0 + r.uniform(-1, 1.4))], [.9, .8, .6, .06], 5)
    SNOW[0] = 0; mound(-5.5, -4, 4, 3, 1.4, 2)


# --------------------------------------------------------------------------------------------------- the Breach
def wave():
    """the frozen wave of the glacier, pouring over the curtain wall: a hooked crest 50 high thrown over the battlement, white and torn along its edge, the hollow under it
    near black with bright streaks that sweep up into the crest; its right shoulder falls and runs out as a tongue on the paving; 100 wide"""
    A = [(8, 43.5), (0, 49), (-9, 51), (-18, 49), (-26, 43.6), (-31.6, 36), (-33.4, 27), (-29.4, 31.6), (-25, 36.6), (-18, 40), (-10, 38.6), (-4.4, 33), (-1.6, 23), (-1, 12), (-3, -2)]
    B = [(12, 10), (8, 13), (3, 14.6), (-3, 14.2), (-10, 12), (-17, 8.4), (-23, 4), (-26.5, -.8), (-25, -2), (-22, -2.6), (-18, -3), (-13, -3), (-8, -3), (0, -3), (4, -4)]; n, nu = len(A) - 1, 24
    r = random.Random(21); sm = lambda x: max(0, min(1, x)) ** 2 * (3 - 2 * max(0, min(1, x)))
    lift = [r.uniform(-2.6, 2.4) + (2.2 if i % 5 == 2 else 0) for i in range(nu + 1)]; throw = [r.uniform(-2.6, 2.2) for _ in range(nu + 1)]  # the torn line of the crest
    def f(u, v, j=0):
        i = min(n - 1, int(v * n)); t = v * n - i; s = sm((u - .47) / .45); y, z = ((A[i][q] + (A[i + 1][q] - A[i][q]) * t) * (1 - s) + (B[i][q] + (B[i + 1][q] - B[i][q]) * t) * s for q in (0, 1))
        k = 1 - .17 * (1 - min(1, u / .22)) ** 2 + .035 * math.sin(u * 23); y = y * (1 - .3 * (1 - min(1, u / .22))) if y < 0 else y; c = max(0, 1 - abs(v * n - 4.5) / 4) * (1 - .6 * s); q = min(nu, max(0, round(u * nu)))
        tip = max(0, 1 - u / .26); return Vector((-41 + 74 * u + 13 * s * u + 2.4 * math.sin(z * .09 + u * 5) - (13 * tip + 7 * (1 - s)) * max(0, z / 50) ** 2, y + 1.3 * math.sin(u * 31 + z * .05) + .7 * math.sin(u * 67 + z * .09) + throw[q] * c, (z * k if z > 0 else z) + (lift[q] - 5 * tip * tip) * c))
    P = [[f(i / nu, j / n) for i in range(nu + 1)] for j in range(n + 1)]; ST = [r.choice((0, 0, 1, 1, 2, 3)) for _ in range(60)]; ST = [3 if k % 7 == 3 else v for k, v in enumerate(ST)]; RAMP = ('deep0', 'ice1', 'ice2', 'ice3', 'rime')
    part = {}
    for j in range(2, n):  # (its back and its top are never seen)
        for i in range(nu):
            a, b, c, d = (j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i); s = sm((i / nu - .47) / .45)
            for q, tri in enumerate(((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d))):
                w = ST[(i + (j - 6) // 2 + q * (j % 2) + 9) % 60]  # one streak of the flow, leaning with the height
                if j < 2: k = 4 if w > 1 else 3 if w else 2
                elif j < 5: k = 4 if j == 4 and w or w > 2 else 3 if w else 2
                elif j < 6: k = 4 if w or s > .3 else 3
                elif j < 8: k = 3 if w > 1 else 2
                elif j < 10: k = (1, 1, 2, 3)[w]
                else: k = (0, 0, 1, 2)[w] if j < 12 else (0, 0, 0, 1)[w]
                part.setdefault(RAMP[k], []).append([P[y][x] for y, x in reversed(tri)])  # turned to the hall: the game draws no backs
    for m, T in part.items(): addraw(m, [p for t in T for p in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))])
    for i, d in ((0, -1), (nu, 1)):  # the ends: a thick section of the curl
        e = [P[j][i] for j in range(n + 1)]; h = 6
        for q in range(h): add('rime' if q < 2 else 'ice3' if q < 3 else 'ice2' if q < 4 else 'ice1', [e[h - q], e[h - q - 1], e[h + q + 1], e[h + q]], [(0, 1, 2, 3)] if q else [(0, 1, 2)], open_=(d, 0, 0))
    s = random.Random(4); foam = lambda nn, t, c: 'rime' if t > .5 or nn.z > .3 else 'ice3'
    for u, L, w in ((.012, 8, 1.9), (.045, 13.5, 2.6), (.08, 5.5, 1.5), (.15, 7, 1.9), (.178, 14, 2.8), (.25, 7, 2.0), (.33, 7, 1.7), (.365, 12, 2.4), (.475, 9.4, 2.1), (.55, 5, 1.5)):  # the claws of the crest: bunches, long and short
        x, y, z = f(u, 6 / n); b = s.uniform(-1.4, 1.4); L = min(L, z * .7); tube(foam, [(x, y + 1.5, z + 1.6), (x, y + .1, z), (x + b * .5, y + .4, z - L * .5), (x + b, y + 2.2 + L * .1, z - L)], [w * .95, w * .9, w * .5, .05], 4, None, s.uniform(0, 1))
    for u, v, L, w in ((.03, 4.2, 8, 2.6), (.1, 3.6, 6, 2.2), (.17, 4.4, 9.5, 2.8), (.25, 3.6, 6, 2.2), (.31, 4.3, 8.5, 2.6), (.4, 3.7, 6, 2.3), (.47, 4.4, 7.5, 2.4), (.56, 4, 5.5, 2), (.66, 4.2, 5, 1.8)):  # the torn spray: blades of ice thrown up and out of the crest
        p = f(u, v / n); d = Vector((-.85, -.8, .5 if v > 4 else .8)).normalized(); e = d.cross(Vector((0, 0, 1))).normalized(); q = d.cross(e); hull(lambda nn, t, c: 'rime' if nn.z > -.1 else 'ice3', [p - d * 2 + e * w, p - d * 2 - e * w, p - d * 1.5 + q * w * .7, p - d * 1.5 - q * w * .7, p + d * L * .45 + e * w * .55, p + d * L * .4 - e * w * .5, p + d * L])
    for x, y, w, h, s_ in ((-38, -4, 5.6, 34, 1), (-32, -8, 3.6, 32, 2), (-41, 5, 6, 36, 4)):  # frozen falls that hold the crest up at its open end
        q = random.Random(s_); hull(lambda nn, t, c: 'ice3' if nn.y < -.8 and s_ != 2 else 'ice2' if nn.y < -.3 else 'ice1', [(x + math.cos(a) * w * g * q.uniform(.8, 1.15), y + math.sin(a) * w * g * q.uniform(.8, 1.15), z) for a in [i * 1.05 for i in range(6)] for g, z in ((1.35, -3), (.72, h * .34), (.66, h * .7), (1.15, h))])
    # the curtain wall under the crest, torn open in the middle, the ice pouring over it and through it
    for k, x0, w, h, sd in ((1, -26, 15, 17, 5), (-1, 18, 13, 15.5, 6)):
        M = at(x0, -9, 0, rx=3); o = [(0, -3), (w * .9, -3), (w * .74, h * .3), (w, h * .5), (w * .78, h * .74), (w * .95, h), (0, h)]; plate('slate', [(k * x, z) for x, z in o], 0, 4, M); q = random.Random(sd)
        for c in range(4):
            x = q.uniform(0, 1.4)
            while x < w * .8: l = q.uniform(3.4, 5.4); block('trim' if q.random() < .38 else 'slate', (k * (x + l / 2), .1, 2.4 + c * 3.5), (l - .3, 1.0 + q.uniform(0, .7), 3.0), int(x * 9) + c, M); x += l
        block('trim', (k * w * .47, 1.2, h + .5), (w * .95, 5.4, 1.1), sd, M, j=.01)
        for i in range(3): x = k * (1.8 + i * w * .33); block('slate', (x, .6, h + 2.7), (3.2, 2.6, 3.4), i, M); hull('rime', [(x + a * 1.9, .6 + b * 1.6, h + 4.3) for a in (-1, 1) for b in (-1, 1)] + [(x - .4, .5, h + 5.5), (x - 1.2, -1.1, h + 3.5)], M)
    pour = lambda nn, t, c: 'rime' if nn.z > .45 else 'ice3' if nn.y < -.75 else 'ice2' if nn.y < -.2 else 'ice1'
    for x, z, w, e in ((-20.6, 17.5, 2.5, 4), (11.2, 16, 2.3, 6)): tube(pour, [(x + .6, -2, z + 3), (x, -8.6, z + 2.6), (x - .4, -11.6, z - 1), (x - .7, -11.8, z - 6), (x - .5, -11.2, e)], [w, w * 1.2, w, w * .6, .05], 4)
    q = random.Random(12); fall = [q.choice(('ice1', 'ice2', 'ice2', 'ice3')) for _ in range(40)]  # the ice that came through the breach: a fall in streaks, run out on the floor
    F = lambda u, v: (-3.6 + (u - .5) * (11 + 11 * v ** 1.6) + 1.2 * math.sin(v * 7 + u * 3), -3 - 5.5 * v - 7.5 * v ** 3 - (4.2 - 1.5 * v) * math.sin(pi * u) - .9 * math.sin(u * 25), 17.5 - 1.5 * abs(u - .5) * 6 - 18.5 * max(0, v - .12) ** .8 / .9)
    grid(F, 9, 5, lambda nn, t, c: 'rime' if nn.z > .62 and t > .5 else fall[int((c.x + 16 + c.z * .2) / 1.7) % 40], .25, 3)
    # the wall it tore: pushed out over the floor on both sides; its stones in front
    stump(at(-47, -31, 0, rz=45) @ at(0, 0, 0, rx=11, ry=5), 16, 27, 1, 3, (1,)); S_ = at(46, -24, 0, rz=-38) @ at(0, 0, 0, rx=15, ry=-9); stump(S_, 15, 24, -1, 8, (2,))
    hull('ice3', [S_ @ Vector(v) for v in ((-16, -1.6, -4), (-6, -2.0, -4), (-17, 6, -4), (-4, 6, -4), (-15.4, -1.4, 8), (-9.4, -2.2, 11), (-15, 5.4, 17.5), (-9, 5.4, 19), (-13, -.8, 15))])  # ice in the torn edge, one with the tongue
    M = at(35, -11, 11.6, rx=-24, ry=17, rz=-14); box('slate', (0, 0, 0), (13, 4, 5), M); block('trim', (0, 0, 2.9), (13.6, 4.8, 1), 4, M, j=.02); merlons(-6.5, 6.5, 3.4, -.4, 3, 5, M)  # a length of battlement carried on the tongue
    for i, (x, y, z, w) in enumerate(((-36, -27, 1.2, 4.2), (-29, -20, .8, 3.2), (-40, -33, .6, 2.4), (46, -36, 1.0, 3.6))): block('trim' if i % 3 else 'slate', (x, y, z), (w * 1.5, w * 1.1, w * .95), i, None, (17 * i, 23 * i, 41 * i), .1)
    lip()
    SNOW[0] = .8; mound(-34, -10, 9, 5, 3.4, 2, None, 9, .9); mound(20, -12, 8, 6, 2.4, 6, None, 9, .7); SNOW[0] = 0


def lip():
    """the torn lip of the wave's alcove: rock and hoarfrost hang over its straight edge, from the vault down its right corner, and broken courses of the wall stand out of the corner"""
    q = random.Random(44); W = lambda x, h, z: Vector(((x + 68.41) * -.7071 + (z - 139.31) * .7071, (x + 68.41) * .7071 + (z - 139.31) * .7071, h))  # map studs -> the model's
    for i, (x, h, z, w, hi, lo) in enumerate(((-66, 57, 119, 5, 4, 7), (-73.5, 55.5, 123.5, 4.4, 3, 3.4), (-80, 53.5, 128.5, 5.6, 4, 9), (-87, 51, 134, 4.4, 3.4, 4), (-92.5, 49, 138.5, 5.2, 5, 11), (-98, 46.4, 142.5, 4.8, 5, 6.4))):
        c = W(x, h, z); t = q.uniform(-.5, .5) * w  # a lump: broad in the vault, a crooked point under it
        hull(lambda n, t_, c_: 'rime' if n.z > .5 else 'slate', [c + Vector((a * w * q.uniform(.8, 1.2), y, hi * q.uniform(.6, 1))) for a in (-1, 1) for y in (-4.6, 5)] + [c + Vector((a * w * q.uniform(.75, 1.1), y, -lo * q.uniform(.15, .4))) for a in (-1, .1, 1) for y in (-3.8, 4)] + [c + Vector((t + a * w * .36, y, -lo * q.uniform(.7, .9))) for a in (-1, 1) for y in (-1.6, 2)] + [c + Vector((t, 0, -lo))])
    for i in range(7):  # down the corner: quoins of the old wall, long and short, some pushed out
        h = 43.6 - i * 3.5; c = W(-102.4, h, 148.2); l = (4, 6.4, 3.4, 7, 4.4, 8, 5)[i]; block('trim' if i == 4 else 'slate', c + Vector((-l * .5 + 5, -.6 + q.uniform(-.8, .6), 0)), (l + 3, 6.4, 3.3), i + 70, None, (q.uniform(-5, 5), q.uniform(-8, 8), q.uniform(-9, 9)), .1)


def gapwall():
    """the corner of the hall over the gate to the courtyard: the two halls touch there and the rock leaves a slot, through which pieces of the frost flower hung in the air.
    A torn pier of masonry fills it, from behind the battlement up into the vault; 14 wide; origin on the floor under the slot"""
    r = random.Random(9); box('slate', (0, 2.6, 31), (12.4, 6, 36)); z = 15
    for i in range(8):
        h = (4.4, 3.6, 4.2, 1.8, 4.6, 3.8, 4.4, 4.2)[i]; w = (15, 14, 14.6, 16.4, 13.6, 14.8, 13, 16)[i]; m = r.uniform(-3, 3)
        if i == 3: block('slate', (0, .6, z + h / 2), (w, 7, h), 4, None, (0, -3, 0), .04)  # a string course, snow on it
        else:
            for a, b in ((-w / 2, m), (m, w / 2)): block('slate', ((a + b) / 2, .7 + .16 * i + r.uniform(-.7, .4), z + h / 2), (b - a - .35, 5.4, h - .3), i * 7 + int(a), None, (0, r.uniform(-2, 2), r.uniform(-3, 3)), .07)
        z += h
        if i == 3: hull('snow', [(a * 6.6, y, z - .3) for a in (-1, 1) for y in (-3.2, 1)] + [(-4, -1.6, z + 1.5), (2, -1.8, z + 1.0), (4.6, 0, z + 1.6), (-1, -3.5, z - 1.1)])


def seat():
    """the giants' seat: the commander's statue thrown on its back, 37 long, helmet and shoulder to the hall, its great shield set up behind as the back of the
    seat, one hide over the waist"""
    a = math.radians(38); Z, Y = Vector((-1, 0, 0)), Vector((0, math.cos(a), -math.sin(a))); X = Y.cross(Z); s = 3.7; T = Matrix((X, Y, Z)).transposed().to_4x4()
    M = Matrix.Translation((17, 1.0, 3.9)) @ T @ Matrix.Scale(s, 4)
    knight(M, {'hip': 4.9, 'legs': [((-.75, -1.2, 2.7), (-.9, -.1, .3)), ((.85, -.3, 2.6), (1.0, -.1, .1))], 'arms': [((-2.35, -.1, 6.2), (-1.3, -1.45, 5.4)), ((2.3, .3, 6.2), (2.2, .1, 4.1))], 'head': (4, -52)}, 'trim', 'trim', 'slate', cloak=False, bigvisor=True)
    plate('slate', [(-.5, 7.6), (.3, 6.9), (.05, 6.2), (.62, 5.4), (.44, 5.35), (-.2, 6.15), (.1, 6.9), (-.62, 7.5)], -1.16, -.8, M)  # a crack over the breastplate
    pelt('hide', [(0, -5.4, 4.0), (0, -4.6, 6.0), (0, -2.8, 7.7), (0, 0, 8.4), (0, 3.0, 8.6), (0, 5.4, 9.8)], 9.5, .6, at(3.2, .2, -.3, rz=-7), 3)
    TT = at(4.0, 6.4, 15.2, rx=-9, ry=8); heater(TT, 8.2); sign('silver', (0, 1.2), 4.9, -1.5, -.6, TT)
    for x, y, q, sd in ((-14, 5, 2.6, 1), (22.5, -4, 3.0, 2), (24.5, 0, 2.2, 3), (-6, -7.8, 1.4, 4), (-22, -3, 1.3, 5)): block('slate' if sd % 2 else 'trim', (x, y, q * .4), (q * 1.6, q * 1.3, q), sd, None, (13 * sd, 9, 37 * sd), .1)
    mound(-13, 4, 8, 5, 2.4, 4, None, 9, .9)


def flame(m, c, h, w, seed, M=None):
    """a flame: three or four tongues of different height licking up from one root, each bent its own way; bright at the root, its tips darker"""
    r = random.Random(seed); k = 4 if w > 1.4 else 3; lo = {'fire': 'fire2', 'blue': 'blue2'}.get(m, m); tone = lambda n, t, c: lo if t < .4 else m
    for i in range(k):
        a = (1.6, .1, 3.2, 4.6)[i] + r.uniform(-.3, .3); l = h * (1, .52, .74, .4)[i]; q = w * (.56, .46, .46, .4)[i]; o = w * (.08, .66, .62, .6)[i]; X, Y = math.cos(a), math.sin(a) * .7; b = (1 if i % 2 else -1) * l * r.uniform(.03, .075)
        tube(tone, [(c[0] + X * o * .7, c[1] + Y * o * .7, c[2] - .08 * h), (c[0] + X * o * 1.15, c[1] + Y * o * 1.15, c[2] + l * .2), (c[0] + X * o * 1.3 - b, c[1] + Y * o, c[2] + l * .48), (c[0] + X * o * 1.1 + b * .8, c[1] + Y * o, c[2] + l * .76), (c[0] + X * o * 1.3 + b * 2, c[1] + Y * o, c[2] + l)], [q * .8, q, q * .62, q * .3, .03], 5, M, r.uniform(0, 1))


def bonfire():
    """the giants' fire: roof beams and doors of the Hold stacked in a cone, open to the hall, flames 22 high through them, in a ring of its stones"""
    r = random.Random(5)
    for a in (0, 38, 74, 112, 150, 186, 222, 322):
        a += r.uniform(-7, 7); q = math.radians(a); L = r.uniform(9.5, 13.5); tube('wood', [(math.cos(q) * 6.6, math.sin(q) * 6.6, -.8), (-math.cos(q) * r.uniform(.2, 1.2), -math.sin(q) * r.uniform(.2, 1.2), L)], [1.0, .75], 4, None, .6)
    for x, y, a in ((-1.5, -5.2, 12), (2.2, -4.2, -24)): tube('wood', [at(x, y, .8, rz=a) @ Vector((k * 4.4, 0, k * .3)) for k in (-1, 1)], .95, 5)  # two logs in the mouth of the cone
    for i in range(11): a = i * 2 * pi / 11; block('slate', (math.cos(a) * 8.8, math.sin(a) * 8.8, .7), (3.4, 2.4, 2.6), i, None, (r.uniform(-8, 8), 6, math.degrees(a) + 90), .12)
    def tongue(x, y, h, w, bend, seed, cool=0, n=6):
        """one lick of fire: narrow at the root, a belly, then an S drawn out to a point; heart, body and tips in three tones, the edges cooler than the middle"""
        q = random.Random(seed); P = [(0, .7, 0), (.1, 1, .1), (.28, .96, .5), (.5, .62, .2), (.75, .3, -.4), (1, .02, 1)]
        tone = lambda nn, t, c: (lambda k: 'flame2' if k < .34 else 'flame1' if k < .7 else 'flame')(t + cool + .3 * abs(nn.x) - .08 + q.uniform(-.09, .09))
        tube(tone, [(x + bend * k, y + .25 * bend * k * t, h * t) for t, _, k in P], [w * v for _, v, _ in P], n, None, q.uniform(0, 1))
    for a in ((-.4, 1.4, 21, 3.0, 2.0, 1, .08), (2.9, .6, 14.5, 2.2, -1.5, 2, .12, 5), (-3.2, .4, 16, 2.3, -1.7, 3, .12, 5), (.9, -1.4, 11.5, 2.5, 1.2, 4, -.1), (-1.6, -2.2, 7.6, 1.8, -.9, 5, -.16, 5), (3.4, -2.6, 6.2, 1.3, .9, 6, -.05, 5), (-4.2, -2.2, 5.6, 1.2, -1, 7, 0, 5)): tongue(*a)
    for x, z, s in ((3.6, 17, 1.0), (-1.8, 20.4, .8)): hull('flame1', [(x, .6, z - s * 1.3), (x - s * .5, .3, z), (x + s * .5, .3, z - s * .1), (x, 1, z), (x + s * .6, .6, z + s * 1.9)])  # torn off the tips


def lean():
    """the giants' shelter: a roof truss dragged from the barracks, hides sewn over it, a bed of furs; 26 wide, 17 high. Weathered wood and hides in cold greys and browns: the fire warms them"""
    bark = lambda n, t, c: 'wood_g' if n.z > .35 or n.x < -.55 else 'wood_d'  # a weathered side and a dark one on every pole
    for x in (-11, 0, 11): tube(bark, [(x, 8, -2), (x * .98, 5, 4.6), (x * .95, .8, 10), (x * .9, -4.5, 17.2)], [.9, .8, .85, .7], 4, None, .7)
    tube(bark, [(-14, -4.2, 16.2), (-5, -4.5, 17.0), (4, -4.2, 16.5), (13.5, -4.4, 17.2)], [.8, .95, .85, .7], 5, None, .7); [tube(bark, [(x, -7 + abs(x) * .1, -3), (x * 1.0, -5.2, 7), (x * .92, -4.4, 16.8)], [.95, .75, .7], 6) for x in (-12, 12)]
    for x in (-11.1, 0, 11.1): tube('hide_l', [(x - .9, -4.5, 16.2), (x + .9, -4.4, 17.1)], 1.15, 4)  # lashings
    r = random.Random(3); f = lambda u, v: (-13 + 26 * u, 8.2 - 13 * v + 1.2 * math.sin(u * pi * 4) ** 2 * .6, 1 + 15.6 * max(0, v) ** .85 - 1.5 * math.sin((u * 4 % 1) * pi) - 1.1 * math.sin(v * 5 + u * 9) * u * (1 - u))
    for j in range(3):
        for i in range(4):  # the hides: patches light and dark, each sags, its lower edge torn and in shade
            u0, u1, v0, v1 = i / 4, (i + 1) / 4 + .03, j / 3 - .05, (j + 1) / 3; V = []
            for b in range(3):
                for a in range(3): x, y, z = f(u0 + (u1 - u0) * a / 2, v0 + (v1 - v0) * b / 2); V.append((x + r.uniform(-.4, .4), y - (i + j) % 2 * .35 - (.4 if b == 0 else 0), z + (r.uniform(-1.3, .4) if b == 0 else r.uniform(-.25, .25))))
            add(('hide_d', 'hide_l', 'hide_d', 'hide_d', 'hide_l', 'hide_d', 'hide_l', 'hide_d', 'hide_d', 'hide_l', 'hide_d', 'hide_l')[j * 4 + i], V, [t for b in range(2) for a in range(2) for t in ((b * 3 + a, b * 3 + a + 1, b * 3 + a + 4), (b * 3 + a, b * 3 + a + 4, b * 3 + a + 3))], open_=(0, -1, -1))
    V = [(x, y + .4, z + .5) for x, y, z in (f(a / 2, b / 3) for b in range(4) for a in range(3))]; add('hide_d', V, [(b * 3 + a, b * 3 + a + 1, b * 3 + a + 4, b * 3 + a + 3) for b in range(3) for a in range(2)], open_=(0, 1, 1))
    hull('hide_l', [(-9, -3, .1), (8, -4, .1), (-10, 4, .1), (9, 4, .1), (-6, -1, 2.2), (5, -2, 2.4), (6, 3, 2.6), (-7, 3, 2.3)]); hull('hide_d', [(-8.6, 1.4, 2), (-3.4, 1, 2), (-8, 4, 2.4), (-4, 4, 2.4), (-6, 2.4, 4)]); hull('hide_d', [(-1, -4.2, .1), (7.4, -4.8, .1), (0, -.4, 2.7), (6.4, -.6, 2.8), (3, -2.6, 2.9)])
    A, B = Vector((-17.2, -8.6, -1)), Vector((-12.4, -5.6, 20)); tube(bark, [A.lerp(B, t) for t in (0, .4, .64, .9, 1)], [.8, 1.0, 1.5, 2.3, 1.3], 7); r = random.Random(7)  # the club leans on the ridge, iron spikes hammered in
    for i in range(7): p = A.lerp(B, .64 + .046 * i); b = i * 2.3; d = Vector((math.cos(b), math.sin(b), .2)); tube('hide_l', [p + d * 1.0, p + d * (2.6 + r.uniform(.4, 1.5))], [.42, .04], 4)
    for x, y in ((13.5, -7.6),): loft('wood_g', [(0, x, y, 1.5, 1.5), (1.7, x, y, 1.8, 1.8), (3.4, x, y, 1.5, 1.5)], 7); loft('wood_d', [(.7, x, y, 1.78, 1.78), (1.2, x, y, 1.86, 1.86)], 7)


def rubble():
    """tumbled stones of the wall under snow, 15 wide"""
    r = random.Random(3); SNOW[0] = .8
    for i in range(10): s = r.uniform(1.6, 4); a = i * 2.4; q = 1.1 * i ** .75; block(('slate', 'trim', 'dark')[i % 3], (math.cos(a) * q * 1.1, math.sin(a) * q * .7 + 2, s * .28 + max(0, 2 - i * .35)), (s * 1.6, s * 1.1, s), i, None, (r.uniform(-30, 30), r.uniform(-25, 25), r.uniform(0, 180)), .1)
    mound(-2, 4, 8, 5, 3.0, 6, None, 9, .9); mound(5.5, 1, 4, 3, 1.4, 8, None, 8, .9); SNOW[0] = 0


def steps():
    """the prints of giants in drifted snow (fine): 30 long, 9 wide, flat"""
    r = random.Random(8); K.R.seed(3)
    for j, (x, y, a, b) in enumerate(((0, -9, 5, 7), (1.4, 3, 4.4, 8), (-.8, 12, 3.6, 4.4))):
        O = [(x + math.cos(t * pi / 6) * a * r.uniform(.8, 1.15), y + math.sin(t * pi / 6) * b * r.uniform(.8, 1.1)) for t in range(12)]; add('snow', [(u, v, -.5) for u, v in O] + [(u, v, .06) for u, v in O] + [(x + (u - x) * .8, y + (v - y) * .8, .3) for u, v in O], [(t, (t + 1) % 12, 12 * k + 12 + (t + 1) % 12, 12 * k + 12 + t) if k == 0 else (12 + t, 12 + (t + 1) % 12, 24 + (t + 1) % 12, 24 + t) for k in (0, 1) for t in range(12)] + [tuple(range(24, 36))])
    for i, (x, y) in enumerate(((-1.6, -12), (1.8, -5), (-1.2, 2.5), (2.2, 9.5))):
        O = [(-.9, -2), (.9, -2), (1.35, .4), (1.1, 2.0), (-1.1, 2.0), (-1.35, .4)]; add('deep' if False else 'ice1', [(x + u, y + v, .1) for u, v in O] + [(x + u * .85, y + v * .85, .36) for u, v in O], [(t, (t + 1) % 6, 6 + (t + 1) % 6, 6 + t) for t in range(6)] + [tuple(range(6, 12))])


# ------------------------------------------------------------------------------------------- the hall of oaths
def window(poses, seed, cols):
    """an arched window of ice between two knights of stone who hold its arch on their shoulders; 27 wide, 30 high"""
    slab = [(-14, -3), (14, -3), (14, 25), (9.5, 30.5), (-9.5, 30.5), (-14, 25)]; box('dark', (0, 5.4, -.7), (28, 9, 4.6)); block('trim', (0, .6, 1.9), (27.4, 5.6, 1.4), 2, None, j=.006)
    for k in (-1, 1): plate('slate', [(k * x, z) for x, z in ((14, 2), (6.8, 2), (6.8, 19), (14, 19))], 2.6, 7); stones('slate', *((-13.6, -8) if k < 0 else (8, 13.6)), 3, 19, 2.4, 4, seed + k, None, 'dark')
    archstones('trim', 14.4, 18.6, -.9, 7, 9, 3.0, None, 1.0); plate('slate', [(-14, 18.8), (-10.4, 18.8), (-9.4, 23.5), (-6, 27.6), (0, 29.2), (6, 27.6), (9.4, 23.5), (10.4, 18.8), (14, 18.8), (14, 27), (8, 32), (-8, 32), (-14, 27)], 1.6, 6.8)
    r = random.Random(seed); xs = (-7.2, -4.6, -1.7, 1.6, 4.4, 7.2); zs = [2 + 23.8 * q / 9 for q in range(10)]; V = {}
    for j, z in enumerate(zs):
        for i, x in enumerate(xs): V[i, j] = (x + (r.uniform(-.9, .9) if 0 < i < 5 else 0), 4.2 + r.uniform(-.5, .5), z + (r.uniform(-.9, .9) if 0 < j < 9 else 0))
    def inside(c): return c[2] < 18.8 or math.hypot(c[0], c[2] - 18.8) < 7.6
    for j in range(9):
        for i in range(5):
            a, b, c, d = V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]
            for tri in (((a, b, c), (a, c, d)) if r.random() < .5 else ((a, b, d), (b, c, d))):
                m = [sum(p[q] for p in tri) / 3 for q in range(3)]
                if inside(m): q = math.hypot(m[0] - cols[0][0], (m[2] - cols[0][1]) * .8) / 13 + r.uniform(-.16, .16); add(cols[1][min(len(cols[1]) - 1, max(0, int(q * len(cols[1]))))], tri, [(0, 1, 2)], open_=(0, -1, 0))
    for x, z0, z1, l in ((-2.6, 2, 24.6, .5), (2.9, 2, 24.2, -.6)): tube('steel', [(x, 3.6, z0), (x + l, 3.4, 13), (x, 3.6, z1)], .3, 4)
    for z in (8.6, 15.4): tube('steel', [(-7.2, 3.6, z), (0, 3.2, z + .7), (7.2, 3.6, z)], .28, 4)
    for k, p in zip((-1, 1), poses): block('slate', (k * 10.4, -2.6, .6), (6.6, 6.4, 2.6), 4 + k); T = knight(at(k * 10.4, -2.4, 1.9, s=1.82), p, 'trim', 'trim', 'slate', cloak=p.get('cloak', True)); p.get('crack') and cracks(T, p['crack']); (p.get('extra') or (lambda M: 0))(at(k * 10.4, -2.4, 1.9, s=1.82))
    fringe(-9, 9, .6, 28.6, 5, seed, None, 2.4, 6)


def mantle(M, k=-1, L=5.6, w=2.3):
    """a cloak worn over one shoulder: it falls in front of the arm in heavy folds; k = the shoulder"""
    V = [(k * (.55 + w * i / 6 + .25 * j / 3), -1.0 - (.42 if i % 2 else 0) * (.4 + j / 4) - .32 * j / 3 + (.9 * max(0, i - 3) / 3), 8.35 - .16 * i - (L + (.5 if i % 2 else 0) - .22 * i) * j / 3) for j in range(4) for i in range(7)]
    F = [(j * 7 + i, j * 7 + i + 1, j * 7 + i + 8, j * 7 + i + 7) for j in range(3) for i in range(6)]; add('slate', V, F, M, open_=(0, -1, 0)); add('slate', [(x, y + .25, z) for x, y, z in V], F, M, open_=(0, 1, 0))
    hull('slate', [(k * a, b, c) for a, b, c in ((.1, -.95, 7.7), (.3, -1.0, 8.5), (1.6, -1.1, 8.5), (2.7, -.7, 7.7), (2.6, .7, 7.8), (1.4, .9, 8.7), (.2, .8, 8.7), (1.4, -.2, 8.95))], M); rock('trim', (k * .35, -1.15, 8.1), (.3, .2, .3), 2, 8, M)


def cracks(T, seed):
    """one thin grey crack from the shoulder of a statue to its belt"""
    r = random.Random(seed); P = [(.62, -.9, 2.5), (.44, -.99, 2.1), (.5, -1.0, 1.8), (.24, -.9, 1.45), (.2, -.78, 1.14)]; n = len(P)
    V = [(x + d * .045 * (1 - i / n), y + o, z) for i, (x, y, z) in enumerate(P) for d, o in ((-1, -.03), (1, -.03), (1, .2), (-1, .2))]; add('slate', V, [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n - 1) for j in range(4)] + [(0, 3, 2, 1), (4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1)], T)


KN = {  # the poses of the stone knights; left hand at -x. 'bear' holds the arch up, 'shoulder' leans his side on the window, 'kneel' is down on one knee behind his shield, 'watch' has set his foot on a stone and looks out
    'bear': {'legs': [((-.9, -.8, 2.5), (-1.25, .1, 0)), ((.9, -.3, 2.6), (1.3, .7, 0))], 'arms': [((-2.2, -.2, 8.9), (-1.3, .3, 10.9)), ((2.2, -.3, 8.8), (1.3, .2, 10.8))], 'head': (24, 10), 'cloak': True, 'sweep': .5, 'crack': 3},
    'shoulder': {'hip': 4.7, 'legs': [((-.9, -.4, 2.6), (-2.3, -.1, 0)), ((.3, -1.0, 2.5), (-.5, -1.1, 0))], 'arms': [((-1.0, -1.2, 5.6), (.7, -1.7, 6.2)), ((2.7, -1.0, 5.8), (.8, -1.6, 5.7))], 'head': (22, 30), 'lean': (4, 17, 10), 'extra': lambda M: mantle(M @ at(-.1, -.1, 0, ry=8), -1, 6.4)},
    'kneel': {'hip': 3.0, 'legs': [((-.9, -2.0, 3.0), (-1.0, -1.9, 0)), ((.9, -.5, .5), (1.0, 1.7, .3))], 'arms': [((-2.1, -1.2, 4.6), (-1.2, -2.5, 3.6)), ((2.1, -.8, 4.2), (1.0, -2.1, 3.2))], 'head': (34, -8), 'lean': (16, 0, 6), 'footrx': (0, 60), 'extra': lambda M: (heater(M @ at(1.3, -2.7, 2.1, rx=-14, rz=8, ry=5), 1.6, 'slate', 'trim'), mantle(M @ at(0, -.75, -1.7, rx=12), -1, 3.0, 2.4))},
    'watch': {'hip': 4.9, 'legs': [((-.9, -1.9, 3.7), (-1.0, -1.7, 1.5)), ((.8, 0, 2.6), (1.0, .5, 0))], 'arms': [((-2.0, -1.4, 5.6), (-.9, -2.0, 4.4)), ((2.4, .1, 6.3), (2.3, -1.3, 7.2))], 'head': (0, 38), 'lean': (8, 0, 12), 'extra': lambda M: (block('slate', (-1.0, -1.9, .5), (2.2, 2.6, 2.0), 4, M), halberd((2.3, -1.5, 0), (2.35, -1.3, 8.8), M, 'trim', 'trim', 1.25), mantle(M, -1, 6.0))},
}


def oathwin():
    window((KN['shoulder'], KN['watch']), 3, ((1.5, 17), ('core', 'lil', 'ice3', 'lil', 'vio', 'ice1', 'vio', 'deep')))


def oathwinb():
    window((KN['bear'], KN['kneel']), 8, ((-4, 8), ('ice2', 'ice1', 'ice2', 'vio', 'ice1', 'vio', 'deep', 'deep')))


def bigshield():
    """the shield of the order, 23 wide and 30 high, hung on the wall; the ice behind it has cracked it across, one piece hangs lower"""
    s = 11.5; box('dark', (0, 6.6, 17), (17, 4, 26)); y = lambda x: 2.2 + .012 * x * x
    O = [(x * s, 19 + z * s) for x, z in HEATER]; C = [(-11.2, 23), (-6.4, 20.4), (-3.6, 22.2), (.4, 16.6), (2.2, 18), (5.6, 11.4), (7.6, 10.6)]
    up = C + [(11.0, 15), (11.5, 20.2), (11.5, 31.9), (0, 33.3), (-11.5, 31.9)]; low = [(-11.4, 21.6), (-11.2, 19.6), (-9.0, 12.6), (-4.8, 7.4), (0, 3.4), (4.6, 7.2), (6.9, 9.6)] + [(5.0, 10.0), (1.7, 16.2), (-.1, 14.9), (-3.9, 20.5), (-6.8, 18.8)]
    for P, M, q in ((up, at(ry=0), 0), (low, at(-.7, -1.1, -1.7, ry=-4), 1)):
        n = len(P); cx, cz = sum(p[0] for p in P) / n, sum(p[1] for p in P) / n; I = [(cx + (x - cx) * .9, cz + (z - cz) * .9) for x, z in P]; plate('silver', P, 1.6, 4.4, M); plate('cloth', I, 1.0, 1.7, M)
    cut = lambda pts, f: pts
    plate('silver', petal2((0, 16.8), 14.5, 0), .35, 1.1)
    for k in (-1, 1): plate('silver', petal2((k * .9, 17.6), 11, k * 54), .35, 1.1)
    plate('silver', [(-4, 13.6), (0, 8.2), (4, 13.6), (0, 14.8)], .35, 1.1, at(-.7, -1.1, -1.7, ry=-4)); SNOW[0] = .15
    for i, (x, z, a) in enumerate(((-9.6, 21.4, -20), (-5, 20.6, 10), (-1.4, 19.4, -30), (1.4, 16.4, 25), (4.6, 12.6, -12), (7.4, 10, 20))):  # the ice bursts out of the crack
        r = random.Random(i); hull('ICE', [(x + r.uniform(-1.6, 1.6), 3, z + r.uniform(-1.8, 1.8)) for _ in range(5)] + [(x + r.uniform(-1.3, 1.3), -.2 - r.uniform(0, 1), z + r.uniform(-1.4, 1.4)) for _ in range(3)] + [(x + math.sin(a) * .8, -2.4 - i % 3, z + .5)])
    fringe(-10, -1, .8, 19.6, 6, 4, None, 1.8, 5, 2); fringe(2, 8, .6, 10.8, 5, 6, None, 1.6, 3, 2); SNOW[0] = 0
    mound(0, 1, 13, 6, 3.4, 4); [block('silver' if i == 1 else 'slate', (x, -5.4, .5), (2.4, 1.6, 1.2), i, None, (20 * i, 10, 50 * i)) for i, x in enumerate((-6, 3, 8))]


def oathsword():
    """the sword of the first knight, big as a boat, caught slantwise in a wall of ice; 34 wide, 24 high"""
    SNOW[0] = .4; BIAS[0] = -.05
    def f(u, v): x = -18 + 36 * u; return (x, 6 - 9 * (1 - v) ** 1.5 - 2.6 * math.sin(u * pi) - 1.4 * math.sin(x * .55 + v) + 9 * abs(2 * u - 1) ** 5, -3 + (17 + 11 * math.sin(.4 + u * 2.5)) * v)
    r = random.Random(4); cols = [r.random() for _ in range(12)]
    grid(f, 11, 6, lambda n, t, c: 'ice2' if t > .84 or t < .12 else 'deep' if .7 * cols[int(max(0, min(11, (c.x + 18) / 3)))] + .3 * r.random() < .62 else 'ice1', .5, 6); BIAS[0] = 0; M = at(-1, -3.8, 10, ry=-27, rx=8)
    for k, m in ((-1, 'silver'), (1, 'steel')): hull(m, [(-13, 0, k * .2), (9, 0, k * .2), (-9.6, 0, k * 1.5), (9, 0, k * 1.9), (0, -.55, .0), (-9, -.45, 0), (9, -.6, 0), (9, .5, 0), (-9, .4, 0)], M)
    hull('steel', [(9, -.7, -4.4), (9, .7, -4.4), (10.4, -.7, -4.0), (10.4, .7, -4), (9.4, -1, 0), (10.8, -1, 0), (9.4, 1, 0), (9, -.7, 4.4), (9, .7, 4.4), (10.4, -.7, 4.0), (10.4, .7, 4)], M); tube('cloth', [(10.6, 0, 0), (15.6, 0, 0)], .72, 6, M); rock('silver', (16.6, 0, 0), (1.3, 1.2, 1.3), 2, 10, M)
    for x, z, w, h, s in ((-9.5, 5.2, 6, 6, 1), (1, 9.6, 4.6, 5.4, 2), (5, 14, 3.4, 4, 3)):  # lumps of ice hold the blade
        r = random.Random(s); hull('ICE', [(x + r.uniform(-.5, .5) * w, -3.4 - r.uniform(.3, 1.3), z + r.uniform(-.5, .5) * h) for _ in range(7)] + [(x + a * w * .6, 1, z + b * h * .6) for a in (-1, 1) for b in (-1, 1)])
    fringe(-15, 14, 2.5, 22, 7, 9, None, 4, 9); SNOW[0] = 0; mound(-10, -4, 8, 4, 2.6, 3); mound(11, -4, 7, 4, 2.0, 7)


def oathring():
    """the ring of oaths in the floor: every knight had his own stone with a silver petal; 60 across, flat (fine)"""
    r = random.Random(7)
    for i in range(18):
        a, b = 2 * pi * (i + .05) / 18, 2 * pi * (i + .95) / 18; z = r.uniform(.14, .32); q0, q1 = 20.5, 28.5 + r.uniform(-.5, .5); P = [(math.cos(t) * q, math.sin(t) * q) for t, q in ((a, q0), (a, q1), (b, q1), (b, q0))]; add('trim' if i % 3 == 0 else 'slate', [(x, y, -.6) for x, y in P] + [(x, y, z) for x, y in P], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)])
        if i not in (4, 11, 12): M = at(rz=20 * i + 10 - 90) @ at(0, 22.2, z); add('silver', [(0, 0, 0), (1, 2.4, 0), (0, 5, 0), (-1, 2.4, 0), (0, 2.3, .13)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], M, open_=(0, 0, 1))
    ringbody('dark', [(17.6, -.5), (19.6, -.5), (19.6, .2), (17.6, .2)], 24)


def standards():
    """five standards of the companies on a long beam, stiff with frost; hung from the wall, 24 wide, feet at 9"""
    box('timber', (0, 0, 25.4), (25, 1.1, 1.1)); r = random.Random(2)
    for k in (-1, 1): box('iron', (k * 9, 2.6, 25.4), (.7, 6, .8)); box('iron', (k * 9, 1.6, 24.2), (.6, 3.4, .5), None, (38, 0, 0))
    for i, x in enumerate((-9.6, -4.8, 0, 4.8, 9.6)):
        L = (12, 15, 17, 14.2, 10.5)[i]; m = 'cloth2' if i % 2 else 'cloth'; f = lambda u, v: (x + (u - .5) * 4.1, -.7 - .4 * math.sin(u * 5 + i) * v - .2, 25 - L * v + (1.9 * abs(2 * u - 1) if v > .99 else 0)); V = [f(a / 4, b / 4) for b in range(5) for a in range(5)]; F = [(b * 5 + a, b * 5 + a + 1, b * 5 + a + 6, b * 5 + a + 5) for b in range(4) for a in range(4)]; add(m, V, F, open_=(0, -1, 0)); add(m, V, F, open_=(0, 1, 0))
        if i != 3: sign('silver', (x, 20), 1.3, -1.5, -1.25) if i % 2 == 0 else plate('silver', petal2((x, 17), 5, 0), -1.5, -1.25)
    fringe(-11, 11, .3, 24.6, 3.6, 7, None, 1.8, 7, 1)


# ------------------------------------------------------------------------------------------------ the barracks
def drip(x0, x1, y, z, L, seed, depth, back, n):
    """`fringe` with n icicles of four sides: the same root of hoar for a third of its triangles"""
    fringe(x0, x1, y, z, L, seed, None, depth, -1, back); q = random.Random(seed + 70)
    for i in range(n): l = L * q.uniform(.5, 1.15); icicle((x0 + (x1 - x0) * (i + q.uniform(.15, .85)) / n, y - .3 * depth, z + .3), l, .4 + l * .1, q.random(), None, 4)


def bunks(sd=1, out=()):
    """a row of three bunks of two floors, stone ends, blankets under hoar; on the wall over them a timber frame with the cloaks and shields of the watch; 27 wide, 27 high"""
    r = random.Random(sd)
    for x in (-13, -4.4, 4.4, 13): box('timber', (x, -.4, 6.2), (.9, .9, 15.4)); box('timber', (x, 7.4, 6.2), (.9, .9, 15.4)); box('wood', (x, 3.5, 2.6), (.6, 7.4, .8)); box('wood', (x, 3.5, 8.6), (.6, 7.4, .8))
    for i, x in enumerate((-8.7, 0, 8.7)):
        for z in (2.4, 8.4):
            if (i, z > 5) in out: hull('wood', [(x + a, y, h) for a, y, h in ((-3.9, 0, z + .4), (3.7, 0, .4), (-3.9, 7, z + .4), (3.7, 7, .4), (-3.9, 0, z - .1), (3.7, 7, -.1))]); continue
            box('wood', (x, 3.5, z + .5), (7.8, 7.6, .5)); box('timber', (x, -.4, z + .9), (7.9, .5, 1.3)); c = r.choice(('cloth', 'fur', 'cloth2')); hull(c, [(x + a, y, h) for a, y, h in ((-3.7, 1, z + .7), (2, 0, z + .7), (-3.7, 6.8, z + .7), (2.4, 6.8, z + .7), (-3.3, 1.6, z + 1.8), (1.6, 1.2, z + 1.6), (-3.2, 6, z + 1.9), (1.6, 6, z + 2.1), (1, -.8, z + .4), (-2.4, -.8, z + r.uniform(-1.4, .6)))])
            hull('snow', [(x + 2.6 + a, 3.5 + b, z + .8 + h) for a in (-.7, 1.1) for b in (-2.2, 2.2) for h in (0, .9)])
    for z in (3, 5, 7): box('timber', (-4.4 + 1.1, -1.0, z), (2.2, .4, .4))
    # the wall over them: posts, two rails, braces; cloaks on pegs, a shield
    for x in (-13, 0, 13): box('timber', (x, 8.0, 18), (1.3, 3.4, 20 + (2 if x == 0 else 0)))
    box('timber', (0, 7.4, 26.2), (29, 3.2, 1.4)); box('timber', (0, 7.0, 21.6), (27, 1.0, 1.0)); [tube('timber', [(k * 13, 7.2, 20), (k * 5.6, 7.2, 25.8)], .6, 4) for k in (-1, 1)]
    for j, (x, m, L, w) in enumerate(((-10.2, 'cloth', 6.6, 3.2), (-6.4, 'fur', 5.0, 2.8), (6.0, 'cloth', 7.4, 3.0), (10.0, 'cloth', 4.6, 2.8))[:4 if sd == 1 else 3]):
        hull(m, [(x + a * w * k, y, 21.8 - z) for a in (-1, 1) for k, y, z in ((.12, 6.0, 0), (.24, 5.6, L * .25), (.4, 5.2, L * .8 + a * .5), (.4, 6.9, L * .8), (.14, 6.8, 0))]); [hull(m, [(x + q * w + b * w * .17, y, 21.8 - z) for b in (-1, 1) for y, z in ((5.0 - .25 * (j % 2), L * .8), (6.8, L * .8), (5.6, L * (1.0 + .16 * ((j + int(q * 9)) % 3))))] + [(x + q * w * .3, 5.0, 21.8 - L * .2)]) for q in (-.42, 0, .42)]
    heater(at(-.2, 5.6, 19.4, ry=6 * sd % 11), 2.5, 'cloth', 'snow'); drip(-12, 12, 6.6, 25.6, 2.6, sd + 3, 1.5, 1.4, 3)
    drip(-12.6, 12.6, .2, 13.6, 3.4, sd, 1.8, 2, 4); mound(-11, -1, 4, 2.4, 1.2, sd, None, 8, .9)


def bunksx():
    """the row next to the breach: two bunks crushed"""
    bunks(5, ((2, True), (2, False), (1, True)))


def armourstand():
    """armour of the Guard on its stand: helmet, breastplate, shield; empty; 9.5 high"""
    box('wood', (0, .5, .3), (4.6, 3.2, 1.6)); tube('timber', [(0, .6, 0), (0, .6, 8.2)], .4, 5); T = at(0, .4, 5.2, s=1.05)
    loft('steel', [(-1.6, 0, .05, 1.5, 1.1), (-.4, 0, 0, 1.05, .8), (.4, 0, -.05, 1.1, .85), (1.9, 0, -.2, 1.5, 1.12), (2.9, 0, 0, 1.35, .85), (3.2, 0, 0, .6, .5)], 9, T); ringbody('silver', [(1.0, -.35), (1.3, -.35), (1.3, .15), (1.0, .15)], 9, T @ at(s=(1, .78, 1)))
    [rock('steel', (k * 1.65, 0, 2.6), (.85, .85, .7), 9, 10, T) for k in (-1, 1)]; H = T @ at(0, 0, 3.4); loft('steel', [(0, 0, .04, .55, .56), (.6, 0, 0, .68, .74), (1.3, 0, .02, .62, .7), (1.9, 0, .12, .2, .24)], 8, H); hull('steel', [(-.55, -.36, 1.1), (.55, -.36, 1.1), (0, -1.05, .66), (-.48, -.4, .2), (.48, -.4, .2)], H); box('void', (0, -.72, 1.06), (.9, .5, .14), H)
    heater(at(2.5, -1.2, 2.5, rx=-13, rz=-9), 1.75); sign('silver', (0, .1), 1.2, -.55, -.25, at(2.5, -1.2, 2.5, rx=-13, rz=-9)); fringe(-1.8, 1.8, -.2, 7.4, 2.2, 4, None, .9, 4, .6)


def rack():
    """halberds and shields of the watch on a wall frame, 18 wide; over it the great cloth of the company under a beam, 27 high"""
    for z in (3, 9.4): box('timber', (0, .6, z), (16, .9, .9))
    for k in (-1, 1): box('timber', (k * 7.6, .8, 12), (1.2, 1.4, 27)); tube('timber', [(k * 7.6, .4, 20), (k * 12, .4, 24.8)], .6, 4)
    box('timber', (0, .8, 25.4), (27, 1.8, 1.5)); r = random.Random(4)
    for i, x in enumerate((-6, -3.6, -1.2, 5.8)): halberd((x + r.uniform(-.3, .3), -1.3, -.3), (x + r.uniform(-.7, .7), .1, 11.6 + r.uniform(-.6, .4)), None, 'wood', 'steel', 1.3)
    for x, z, s in ((2.6, 7.2, 2.3), (2.3, 2.5, 1.9)): heater(at(x, -.4, z, ry=r.uniform(-8, 8)), s); sign('silver', (x, z + .1), s * .62, -1.0, -.55)
    grid(lambda u, v: (-6.4 + 12.8 * u, -.5 - .7 * math.sin(u * 11) * (.3 + v), 24.8 - v * (9.0 + 2.2 * math.sin(u * 8 + 1) ** 2)), 8, 3, 'cloth'); plate('silver', petal2((0, 17.2), 6.2, 0), -1.7, -1.3); [plate('silver', petal2((k * .4, 17.2), 4.6, k * 56), -1.7, -1.3) for k in (-1, 1)]
    fringe(-12, 12, .2, 24.9, 3.0, 8, None, 1.6, 7, 1)
    hull('snow', [(x, y, z) for x in (-8, 8) for y, z in ((.1, 9.8), (1.1, 9.8), (.6, 10.4))]); mound(5, -.5, 4.6, 2, 1.2, 4, None, 8, .9)


def breakout():
    """the north wall of the barracks, kicked in by giants from outside: a ragged hole 65 wide, its left side 49 high, the right one half of that; the courses round it are
    pushed out and cracked far into the wall, whole pieces of masonry lie before it. Behind it the gut of the glacier narrows and gets lighter. The wall ends in the rock"""
    inn = [(-27, -3), (-32, 5), (-27.4, 11), (-32.6, 19), (-25.6, 27), (-27.6, 35), (-20.6, 42.6), (-13, 49.4), (-7.4, 45.4), (-3.4, 38.0), (4.0, 35.4), (7.4, 28.4), (15.2, 27.0), (20.6, 20.4), (30.0, 17.2), (27.4, 8), (33, -3)]
    out = [(-45, -3), (-45, 5), (-45, 12), (-45, 20), (-45, 30), (-43, 42), (-36, 52), (-22, 60), (-8, 64), (2, 64), (12, 62), (22, 59), (32, 54), (42, 44), (45, 28), (45, 12), (45, -3)]
    ringplate('slate', out, inn, -7.2, .6); r = random.Random(12)
    for k in (-1, 1):  # its ends: toothed courses that run into the rock, no straight edge
        z = 1.6; i = 0
        while z < 45:
            h = r.uniform(2.8, 4.2); w = (9.6, 5.4, 11.0, 7.0, 4.6)[i % 5] * r.uniform(.9, 1.15); block('trim' if i % 5 == 3 else 'slate', (k * (41 + w / 2), (-3.2 if k > 0 and z < 15 else -4.4) - r.uniform(0, 1.2) * (z > 15), z + h / 2), (w, 7.4, h - .1), i + 90 * k, None, (0, r.uniform(-3, 3), k * r.uniform(2, 13)), .06); z += h; i += 1
    for x0, x1 in ((-45, -29), (28, 35)): hull('dark', [(k, y, z) for k in (x0, x1) for y, z in ((-9.4, -3), (-2, -3), (-9.4, 1), (-7.4, 3), (-2, 3))])
    for i, ((x0, z0), (x1, z1)) in enumerate(zip(inn, inn[1:])):  # the torn edge: big stones, each pushed out and tipped its own way
        L = math.hypot(x1 - x0, z1 - z0); n = max(1, round(L / 5.6))
        for j in range(n):
            t = (j + .5) / n; x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t; o = 1 if x > -10 else -1; w = r.uniform(4.0, 8.4); h = r.uniform(3.0, 5.2); f = r.uniform(.2, 1) ** 1.6
            if z > 1: block('trim' if (i + j) % 3 == 0 else 'slate', (x + o * w * r.uniform(.1, .32), -6.2 - 3.4 * f, z), (w, 6.4, h), i * 7 + j, None, (r.uniform(-4, 16) * f * 2, r.choice((-1, 1)) * r.uniform(3, 22), r.uniform(-20, 20)), .09)
    # pieces of three courses that hang on yet, leaning out over the hole
    for x, z, a, k in ((-32.5, 29.5, -9, -1), (13.5, 33.0, 13, 1), (28.4, 21.6, 8, 1), (-35, 10.6, -6, -1)):
        M = at(x, -7.6, z, rx=10, ry=a)
        for j, (u, w) in enumerate(((0, 8.6), (1.7 * k, 6.8), (.5 * k, 9.2))): block('trim' if (j + int(z)) % 4 == 1 else 'slate', (u, -.5 * j, 3.3 * (j - 1)), (w, 4.4, 3.1), j + int(x), M, (0, 0, r.uniform(-4, 4)), .05)
    # cracks from the hole into the wall: a dark cut that jumps from joint to joint, a branch, stones pushed out beside it
    def crack(P, w):
        L = [Vector((x, 0, z)) for x, z in P]; n = len(L); A, B = [], []
        for i, p in enumerate(L):
            d = (L[min(i + 1, n - 1)] - L[max(i - 1, 0)]).normalized(); q = w * (1 - i / (n - 1)) ** .8 * (1.15 if i % 2 else .8) + .05; A.append((p.x - d.z * q, p.z + d.x * q)); B.append((p.x + d.z * q, p.z - d.x * q))
        for i in range(n - 1): plate('void', [A[i], A[i + 1], B[i + 1], B[i]], -7.5, -6.6)
    crack([(-25, 37), (-31.4, 41.4), (-32.6, 46.4), (-38, 49)], 1.0); crack([(-28, 21), (-34.6, 20), (-37, 24.4), (-43.4, 23.2)], .85); crack([(-9.5, 46), (-6.4, 52.6), (-8.6, 55.6), (-4.4, 61)], 1.0)
    crack([(5, 34), (11.8, 40.4), (11.0, 45.0), (18.4, 49.6), (18.0, 55)], 1.15); crack([(11.6, 43.4), (4.6, 47.4), (3.4, 52)], .5); crack([(26, 19.6), (30.4, 25.8), (30.8, 30.4), (37.4, 33.8), (43, 41)], 1.15); crack([(31, 29), (36.6, 26.4), (38.4, 21), (44, 19)], .55); crack([(29, 9), (33, 10.8), (34.6, 7.4), (41.6, 9.2)], .75)
    for x0, x1, z0, z1, n, s_ in ((-42, -33, 4, 40, 9, 4), (31, 43, 5, 38, 11, 9), (-24, 4, 51, 57, 5, 6), (12, 34, 42, 54, 7, 7), (17, 28, 29, 37, 4, 8)): stones('slate', x0, x1, z0, z1, -7.3, n, s_, None, 'trim')
    # the wall-walk: a cornice on corbels, whole at the right, snapped where the wall gave way
    for x0, x1, a in ((20.5, 29.6, 5), (30, 44, 0)): block('trim', ((x0 + x1) / 2, -8.2, 39.6 - a * .22), (x1 - x0, 4.4, 1.7), int(x0), None, (0, a, 0), .02); hull('snow', [(x, y, 40.2 - a * .22 + (25 - x) * math.sin(math.radians(a)) + h) for x in (x0 + .4, x1 - .4) for y, h in ((-10.5, 0), (-10.0, 1.1), (-6.6, 0), (-6.6, 2.6))])
    for x in (22.6, 27.2, 32, 36.8, 41.6): hull('trim', [(x + a, y, z) for a in (-.8, .8) for y, z in ((-6.6, 34.6), (-9.8, 38.0), (-9.8, 38.8), (-6.6, 38.8))])
    block('trim', (-38.4, -8.2, 38.0), (10, 4.4, 1.7), 77, None, (0, -4, 0), .03); hull('snow', [(x, y, 38.6 + h) for x in (-43, -33.8) for y, h in ((-10.5, 0), (-10, 1.2), (-6.6, 0), (-6.6, 2.4))]); [hull('trim', [(x + a, y, z) for a in (-.8, .8) for y, z in ((-6.6, 33.2), (-9.8, 36.6), (-9.8, 37.4), (-6.6, 37.4))]) for x in (-41, -36.4)]
    # the gut of the glacier: its rings narrow away from the hall, dark at the stones, palest at the far end
    ring = inn + [(14, -3), (0, -3), (-14, -3), inn[0]]; N = 2 * (len(ring) - 1); q = random.Random(5); V = []
    for k, y, up, sx in ((1.16, -.6, 0, 0), (.95, 6.4, 0, -.6), (.8, 8.6, 1.5, -1), (.52, 17, 4, -4)):  # (a ledge between the second and the third)
        for i in range(N + 1):
            a, b = ring[i // 2], ring[min(len(ring) - 1, i // 2 + 1)]; f = (i % 2) * .5; x, z = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f; j = k * 2.5 if k < 1.1 else 0
            V.append((-2 + sx + (x + 2) * k + q.uniform(-j, j), y + q.uniform(-1.6, 1.6) * (k < 1.1), 17 + (z - 17) * k + up + q.uniform(-j, j)))
        V[-1] = V[-1 - N]
    m = N + 1; F = [t for g in range(3) for i in range(N) for t in (((g * m + i, g * m + i + 1, g * m + m + i + 1), (g * m + i, g * m + m + i + 1, g * m + m + i)) if (i + g) % 2 else ((g * m + i, g * m + i + 1, g * m + m + i), (g * m + i + 1, g * m + m + i + 1, g * m + m + i)))]
    def tone(n, t, c): d = (c.y + 1) / 21 + q.uniform(-.09, .09) + .12 * n.z - .1 * n.x; return 'ice1' if d < .3 else 'ice2' if d < .66 else 'ice3' if d < .9 else 'snow'
    add(tone, V, F, open_=(0, -1, 0)); grid(lambda u, v: (-29 + 46 * u, 19.6 - 5.5 * abs(2 * u - .9) ** 2 - 4 * abs(2 * v - 1.1) ** 2, 1 + 42 * v + 2.2 * math.sin(u * 9)), 7, 6, lambda n, t, c: 'ice2' if n.z + .5 * n.x < -.16 else 'snow' if n.z - .4 * n.x > .3 and math.hypot(c.x + 7, c.z - 22) < 13 else 'ice3', 2.7, 8)
    for x, y, z, d, L, w in ((-25, 3, 4, (.62, -.25, .8), 15, 3.2), (-27, 5, 15, (.85, -.2, .32), 11, 2.4), (22, 4, 2, (-.62, -.25, .75), 13, 3.0), (17.5, 5, 20, (-.7, -.2, .34), 9, 2.2), (-15, 5, 46, (.32, -.3, -.8), 13, 2.6), (9, 10, -2, (-.3, -.35, .9), 13, 2.6), (3.6, 12, -2, (.14, -.3, .95), 9, 2.2), (-13, 11, -2, (.3, -.3, .9), 11, 2.8)): crystal((x, y, z), d, L, w, int(x), None, ('ice1', 'ice2', 'ice1', 'ice2', 'ice3', 'ice2'), 5)
    # hoar on the head of the wall (it swells out of the masonry, no edge of its own) and one heavy tongue of ice over the low shoulder
    def hoar(x0, x1, z0, z1, nu, sd, top):
        def f(u, v): x = x0 + (x1 - x0) * u; w = math.sin(x * .55 + sd) + .7 * math.sin(x * 1.27 + 2 * sd); return (x, -6.2 - 3.0 * math.sin(pi * min(1, .1 + u * .8)) * v ** .6 * (1 if v else 0), z0 + (z1 + top(x) - z0) * v + (1 - v) * w * 3.0)
        grid(f, nu, 3, lambda n, t, c: 'snow' if t > .3 + q.uniform(-.12, .12) else 'ice2', .35, sd)
    hoar(-41, -14, 47, 52, 9, 1, lambda x: 9 - abs(x + 14) * .42); hoar(0, 41, 47, 52, 12, 2, lambda x: 9 - abs(x - 4) * .36)
    SNOW[0] = .8; BIAS[0] = .4; g = random.Random(9)
    for x, w, z0, h, y0 in ((20.6, 6.6, 25.4, 16, -12.4), (27.4, 4.4, 30.4, 10.6, -11.4)): browlump(x, w, z0, z0 + h, y0, -1, g)
    SNOW[0] = BIAS[0] = 0
    for x, y, z, L in ((18.6, -8.6, 28.0, 7.4), (21.6, -8.2, 27, 3.6), (-14.6, -5.0, 47.6, 8.4), (-11.6, -5.2, 47.8, 4.2)): icicle((x, y, z), L, .6 + L * .09, x, None, 4)
    # the fan of rubble: a low heap in the hole, whole pieces of the wall thrown out on it, flat stones far out
    hull('dark', [(-29, -3, -3), (29, -3, -3), (-26, -4, 6.4), (-12, -3, 5.0), (3, -3, 3.6), (23, -4, 5.6), (-28, -12.6, -2), (-14, -14.4, .2), (8, -14.4, .2), (28, -12, -2), (-20, -10.4, 3.6), (-2, -10.6, 2.2), (17, -10, 3.4)])
    for x, y, z, s, R_ in ((-18.6, -10.0, 5.8, (11.4, 5.4, 8.0), (-34, 17, 19)), (15.6, -9.8, 4.6, (9.4, 5, 6.4), (27, -21, -31)), (-5.4, -5.6, 4.8, (7.2, 4.8, 4.8), (12, 27, 48)), (6.0, -11.6, 2.6, (6.4, 4.4, 3.8), (-14, 12, 62))):
        M = at(x, y, z, rz=R_[2], rx=R_[0], ry=R_[1]); w, d, h = s; block('slate', (0, 0, -h * .27), (w, d, h * .46), int(x), M, j=.06); block('trim', (w * .07, -.35, h * .2), (w * .84, d, h * .44), int(x) + 3, M, j=.06)
    SNOW[0] = 1; hull('ICE', [(-8, -3, 5.6), (6, -3, 4.6), (-9.4, -10.4, 4.0), (4.6, -10.8, 3.2), (-11, -14.6, .5), (-3, -16.8, .3), (5.4, -15.6, .4), (-10, -14, -2), (6, -14, -2), (-2, -9, 4.8)]); SNOW[0] = 0  # snow blown in through it
    for i in range(30):
        a = r.uniform(-1.3, 1.3); d = r.uniform(.2, 1) ** .8; x, y = math.sin(a) * 28 * d, -5 - 6.4 * d * max(.35, math.cos(a)); s = r.uniform(1.2, 3.9) * (1.25 - .55 * d); block(('slate', 'trim', 'slate', 'dark')[i % 4], (x, y, max(0, 5.4 * (1 - d)) + s * .3), (s * 1.6, s * 1.15, s), i, None, (r.uniform(-32, 32), r.uniform(-32, 32), r.uniform(0, 180)), .1)
    for i in range(16):
        a = r.uniform(-1.1, 1.1); d = r.uniform(19, 34); x, y = math.sin(a) * d * 1.15, -4 - math.cos(a) * d; s = r.uniform(1.2, 3.4) * (1.4 - d / 45); n = 5; O = [(x + math.cos(b * 1.26 + i) * s * r.uniform(.7, 1.2), y + math.sin(b * 1.26 + i) * s * r.uniform(.6, 1)) for b in range(n)]
        add('slate' if i % 3 else 'trim', [(u, v, -.4) for u, v in O] + [(u, v, r.uniform(.2, .44)) for u, v in O], [tuple(range(n, 2 * n))] + [(b, (b + 1) % n, n + (b + 1) % n, n + b) for b in range(n)])
    for M, sd in ((at(-37, -12.4, 3.6, rz=24) @ at(ry=-68, rx=-9), 1), (at(27.4, -9.4, 2.2, rz=-30) @ at(rx=68, ry=9), 2)):  # two bunks of two floors, thrown over
        for x in (-4.2, 4.2):
            for y in (-3.6, 3.6): box('timber', (x, y, 4), (.9, .9, 13.4 if (x + y) * (1.5 - sd) > 0 else 10.6), M)
        for z in (.6, 6.4): box('timber', (0, 0, z), (8.2, 7.4, .6), M, (0, 4 * sd - 6, 0)); box('timber', (0, -3.8, z + .9), (8, .5, 1.4), M)
        pelt('cloth', [(0, -3.4, 7.6), (0, -.4, 7.4), (0, 2.6, 7.8), (0, 4.6, 5.4), (0, 5.2, 2.2)], 6, .5, M, sd)


def hoarwall():
    """hoar and ice in the corner between a side wall and the vault of the barracks, 54 long, 40 out over the hall: it swells 1 to 5 studs out of the rock and sinks back into it, so it
    has no edge of its own; origin at the wall's foot, only for a vault 40 high whose ridge runs away from the wall"""
    q = random.Random(17); W = 17.0; L = W + 40
    def f(u, v):
        x = -27 + 54 * u; c = 40 * (.55 + .45 * math.sqrt(max(0, 1 - (x / 65) ** 2))); d = v * L; rim = min(1, 5 * u, 5 - 5 * u, 4 * v, 2.6 - 2.6 * v)
        t = -3 + rim * (6.2 + 1.7 * math.sin(x * .21 + d * .13 + 1) + 1.5 * math.sin(x * .43 - d * .22 + 2)) - max(0, d - W) * .05
        return (x, -t, c - W + d) if d < W - 4 else (x, -max(t, 0) - (d - W) if d > W else -t - 1.5, c - max(t, .5 - 3 * (rim < .3)) - (2.5 if d < W else 0))
    def tone(n, t, c): d = (17 - (c.z - 21)) if c.y > -5 else -c.y - 6; e = max(abs(c.x) / 26, abs(d - 5) / (15 if d < 5 else 26)); return 'snow' if e < .8 + q.uniform(-.07, .07) else 'ice1'
    grid(f, 13, 9, tone, .6, 6)
    for x, y, L_ in ((-15, -6, 6.4), (-12.4, -7.2, 3.4), (11, -11, 7.4), (22, -7, 4.4)): icicle((x, y, 40 * (.55 + .45 * math.sqrt(1 - (x / 65) ** 2)) - 4), L_, .6 + L_ * .09, x, None, 4)


def hoarseam():
    """hoar on the vault of the barracks before the breach, where its breath freezes: 64 wide at the breach, thinning out 46 studs into the hall; like `hoarwall` it swells 1 to 4 studs
    out of the rock and has no edge of its own; origin on the floor under the middle of the vault"""
    q = random.Random(23)
    def f(u, v):
        x, y = -34 + 68 * u, 24.5 - 50 * v; w = abs(x - 3 * math.sin(v * 5)) / (33 - 19 * v); e = min(1.0, 2.4 - 2.4 * w, 5 * v + .2, 3.2 - 3.2 * v)
        t = -2.6 + max(-.2, e) * (5.0 + 1.3 * math.sin(x * .33 + y * .16) + 1.3 * math.sin(x * .19 - y * .37 + 2)); return (x, y, 40 * (.55 + .45 * math.sqrt(1 - (y / 65) ** 2)) - t)
    def tone(n, t, c): d = 40 * (.55 + .45 * math.sqrt(1 - (min(64, abs(c.y)) / 65) ** 2)) - c.z; return 'snow' if d > .9 + q.uniform(-.4, .4) else 'ice1'
    grid(f, 13, 8, tone, .5, 4, None, (0, 0, -1))
    for x, y, L_ in ((-13, 8, 5.4), (-10.6, 6, 3), (12, 1, 6.2)): icicle((x, y, 40 * (.55 + .45 * math.sqrt(1 - (y / 65) ** 2)) - 2.6), L_, .6 + L_ * .09, x, None, 4)


def torch():
    """a giant's torch jammed between fallen stones: a young pine bound with pitch; 16 high, the one warm light of its hall"""
    tube('wood', [(0, 0, -2), (.6, -.3, 5), (1.8, -.6, 10.4)], [.62, .55, .8], 6); tube('iron', [(1.5, -.55, 9.2), (1.95, -.65, 11.2)], [1.05, 1.25], 7); flame('fire', (2.1, -.7, 10.9), 6.4, 1.9, 6); flame('fire2', (2.0, -.9, 10.9), 3.4, 1.35, 11)
    for x, y, s, q in ((-1.8, -.6, 1.9, 1), (1.5, 1.4, 2.1, 2), (.6, -2.0, 1.3, 3)): block('slate' if q % 2 else 'trim', (x, y, s * .35), (s * 1.4, s * 1.2, s), q, None, (10, 14, 40 * q), .1)


def mess():
    """the long table of the watch, one leg gone, the bowls frozen to it; a bench thrown over; 17 wide"""
    M = at(0, 0, 0, ry=6); box('timber', (0, 0, 3.9), (16, 5.2, .7), M); [box('wood', (x, y, 1.6), (.8, .8, 4.6)) for x in (-6.6, 0) for y in (-1.9, 1.9)]; box('wood', (-1, -5.2, 1.7), (13, 1.6, .5)); [box('wood', (x, -5.2, .7), (.6, 1.4, 1.9)) for x in (-6, 4)]; box('wood', (2, 5, .8), (12, .5, 1.7), None, (18, 0, 7))
    for x, y in ((-6, -1), (-3.4, 1.2), (-1, -1.2), (2.4, .8), (5, -1)): ringbody('silver', [(0, 0), (.45, 0), (.8, .55), (0, .5)], 7, M @ at(x, y, 4.25))
    hull('cloth', [(-7.4, -2.8, 4.4), (-3, -2.9, 4.4), (-7.6, 1, 4.4), (-4, .6, 4.4), (-6.6, -3.2, 2.0), (-4.4, -3.2, 2.6)], M); fringe(-7.4, 7.6, -2.3, 3.7, 2.6, 5, M, .9, 6, .6); mound(6, 3, 4, 3, 1.3, 2, None, 8, .9)


# ------------------------------------------------------------------------------------------- the commander's hall
def attached(F):
    """the faces that hang together with the first one (a torn cloth has no bits in the air)"""
    seen = set(F[0]); keep_ = [F[0]]; rest = F[1:]; go = True
    while go:
        go = False
        for q in rest[:]:
            if len(seen & set(q)) >= 2: seen |= set(q); keep_.append(q); rest.remove(q); go = True
    return keep_


def highchair():
    """the commander's high chair under his standard, which froze in the last gust; 20 wide, 32 high"""
    block('trim', (0, 1.5, -.9), (15, 10, 4.0), 1, None, j=.02); hull('slate', [(x, y, z) for x in (-3.8, 3.8) for y, z in ((-2.2, .9), (4.6, .9), (-2.2, 4.4), (4.6, 4.4))])
    plate('slate', [(-4.2, 1), (4.2, 1), (4.2, 14), (2.6, 17.4), (0, 19), (-2.6, 17.4), (-4.2, 14)], 2.6, 4.8); plate('cloth', [(-2.9, 4.6), (2.9, 4.6), (2.9, 12.8), (0, 15), (-2.9, 12.8)], 2.2, 2.7); sign('silver', (0, 10), 2.1, 1.9, 2.3)
    for k in (-1, 1): block('trim', (k * 4.0, .8, 4), (1.7, 7, 6.2), k + 2); hull('trim', [(k * 4 + a, y, z) for a in (-.8, .8) for y, z in ((-3, 6.4), (3.4, 6.4), (-3.4, 7.4), (3.4, 7.6))]); rock('silver', (k * 4, -3, 7.6), (.8, .9, .8), 2, 9)
    pelt('hide', [(.5, 2.3, 9.4), (.3, 1.8, 7.2), (.1, .9, 5.3), (0, -.8, 4.8), (.1, -2.5, 4.7), (.3, -3.5, 3.7), (.5, -3.7, 2.5)], 5.4, .5, None, 7)
    tube('steel', [(-8.4, .8, -3), (-8.4, .6, 31)], .42, 6); rock('silver', (-8.4, .6, 31.6), (.8, .8, 1.3), 3, 8); w = lambda u: u * 21 + .13 * 8.4
    def f(u, v):  # the standard: it streams to the right from its pole; hard folds hang slantwise across it, each a light and a dark side
        i = u * 20; w = abs((i / 5) % 1 * 2 - 1) * 2 - 1; return (-8.4 + 24 * u + 2.6 * v * min(1, u * 4) - 2.2 * u * u * v, .4 - 1.15 * w * min(1, u * 5) - 2.6 * math.sin(u * 3.4) * u, 30.8 - 13.2 * v * (1 - .1 * u) + 1.5 * math.sin(u * 5.6 + .4) - 3.4 * u * u + .35 * w * v)
    U, W = 20, 7; r = random.Random(12); hole = {(19, 3), (19, 1), (19, 2), (18, 2), (19, 4), (19, 5), (18, 5), (19, 6), (18, 6), (17, 6), (16, 6), (12, 6), (13, 6), (13, 5), (5, 6), (15, 3), (14, 4), (15, 4)}
    V = [Vector(f(i / U, j / W)) + Vector((r.uniform(-.2, .2), 0, r.uniform(-.9, .1) * (j == W))) for j in range(W + 1) for i in range(U + 1)]; F = [(j * (U + 1) + i, j * (U + 1) + i + 1, (j + 1) * (U + 1) + i + 1, (j + 1) * (U + 1) + i) for j in range(W) for i in range(U) if (i, j) not in hole]; F = attached(F)
    def frost(n, t, c): return 'ice2' if t < .3 and r.random() < .4 - t else 'cloth2' if n.x < 0 else 'cloth3'
    add(frost, V, F, open_=(0, -1, 0)); add('cloth3', [v + Vector((0, .2, 0)) for v in V], F, open_=(0, 1, 0))
    def petal(c, L, a, wd=.36):  # its sign: three petals out of one cup, laid on the folds
        k = math.radians(a); P = [(0, 0), (.22, .4), (.45, .62), (.66, .5), (.84, .26), (1, 0)]; m = 6
        def cloth(X, Z):  # the point of the standard in front of (X, Z), so the sign stands upright whatever the cloth does
            u, v = .4, .5
            for _ in range(12): u = (X + 8.4 - 2.6 * v + 2.2 * u * u * v) / 24; v = (30.8 - Z + 1.5 * math.sin(u * 5.6 + .4) - 3.4 * u * u) / (13.2 * (1 - .1 * u))
            return Vector((X, f(u, v)[1] - .5, Z))
        pt = lambda t, b: cloth(1.9 + c[0] + math.sin(k) * t * L + math.cos(k) * b, 23.6 + c[1] + math.cos(k) * t * L - math.sin(k) * b)
        V = [pt(t, (2 * q / m - 1) * max(.01, w) * wd * L) for t, w in P for q in range(m + 1)]; add('silver', V, [t for i in range(len(P) - 1) for q in range(m) for t in ((i * (m + 1) + q, i * (m + 1) + q + 1, (i + 1) * (m + 1) + q + 1), (i * (m + 1) + q, (i + 1) * (m + 1) + q + 1, (i + 1) * (m + 1) + q))], open_=(0, -1, 0))
    petal((0, -1.2), 6.4, 0); petal((-.5, -1.5), 5.2, -56); petal((.5, -1.5), 5.2, 56); petal((0, -4.0), 2.3, 0, .85)
    for i, (u, L) in enumerate(((.07, 3.4), (.17, 7.6), (.235, 2.2), (.47, 9.2), (.56, 4.6))): x, y, z = f(u, .985); tube('ice2', [(x, y, z + 1.0), (x, y, z - .1), (x + .15, y, z - L * .4), (x + .3 * (i % 3 - 1), y, z - L)], [.3, .62 + L * .04, .3 + L * .02, .03], 6, None, i)  # ice on the hem
    SNOW[0] = .7; hull('ICE', [(5, 6, -3), (12, 6, -3), (5.6, -2, -3), (11, -3, -3), (6, 5, 9), (9, 5, 11), (6.6, -.6, 5), (10, -.8, 4)]); SNOW[0] = 0


def fallen():
    """the Wall of the Fallen: the last fight of the Hold shut in the glacier; 86 wide, 40 high, 18 deep. One unbroken wall of bright ice lies behind the whole
    fight, the bodies are dark shapes pressed flat inside it, a clear sheet of ice closes the front and a slope of ice holds their legs"""
    r = random.Random(11)
    def back(n, t, c): q = math.hypot((c.x - 1) * .62, (c.z - 19) * .95) / 17; return 'ice3' if q < 1.02 + r.uniform(-.06, .06) else 'ice2' if q < 1.45 + r.uniform(-.1, .1) else 'ice1'
    grid(lambda u, v: (-43 + 86 * u, 12.2 + .5 * math.sin(u * 13 + v * 4) - 6.5 * abs(2 * u - 1) ** 4 - 9.5 * v ** 4, -3 + 43 * v), 13, 7, back, .5, 3)
    F = lambda x, z, s, rz, y=6.0, k=.42: at(x, y, z) @ at(s=(1, k, 1)) @ at(rz=rz, s=s)  # a body pressed into the sheet
    TONE[0] = lambda n, t, c: 'sh3'  # far in the ice: the pale shadows of others
    P = {'hip': 4.6, 'legs': [((-.8, -1.7, 2.7), (-.9, -2.3, 0)), ((.8, .6, 2.3), (1.0, 2.3, 0))], 'arms': [((-1.7, -1.7, 7.8), (-.6, -3.0, 8.6)), ((1.8, .3, 6.4), (.7, -.6, 6.8))], 'lean': (12, 0, 0), 'head': (-8, 0), 'sweep': 2.4}
    M = F(-33.5, 9, 1.35, 82, 10.4, .16); knight(M, P); polearm(M, P, 3, 7, 1.2)
    TONE[0] = lambda n, t, c: 'sh2' if n.z > .6 or n.x < -.93 else 'sh1'
    # the giant in the middle, club swung back over his head, his left hand on the shaft that is driven at him
    P = {'legs': [((-1.3, -2.0, 2.6), (-1.6, -3.0, 0)), ((1.4, 1.2, 2.2), (1.7, 3.0, 0))], 'arms': [((-2.8, -2.8, 7.2), (-1.8, -5.4, 6.0)), ((3.2, 1.6, 8.4), (2.4, 3.2, 10.8))], 'lean': (14, 0, 0), 'head': (4, 0)}
    M = F(9, .5, 2.5, -66, 5.6, .5); giant(M, P); C_ = [Vector(v) for v in ((2.3, 1.6, 9.9), (2.4, 3.6, 11.2), (2.4, 5.4, 12.2), (2.4, 7.4, 12.9), (2.4, 8.0, 13.0))]; tube('s', [M @ v for v in C_], [.8, .95, 1.6, 2.4, 1.5], 7)
    for t, h in ((.1, 1), (.45, -1), (.7, 1), (.95, -1)): c = M @ C_[2].lerp(C_[3], t); tube('s', [c, c + Vector((.9, 0, h * 4.0))], [.8, .05], 4)
    # a knight thrusts at him, both hands on the shaft
    P = {'hip': 4.1, 'legs': [((-.8, -2.2, 2.7), (-.8, -2.5, 0)), ((.8, .9, 2.1), (.9, 3.2, .1))], 'arms': [((-1.5, -2.3, 6.0), (-.7, -3.7, 6.5)), ((1.8, .1, 5.2), (.7, -.7, 5.5))], 'lean': (17, 0, 0), 'head': (-14, 0), 'sweep': 1.9}
    M = F(-19, 2.4, 2.0, 80, 5.4); knight(M, P); polearm(M, P, 4.6, 5.4, 1.5)
    # one leans back under his raised shield, the axe drawn back over his shoulder
    P = {'hip': 4.6, 'legs': [((-.9, -1.3, 2.7), (-1.0, -1.7, 0)), ((.8, .7, 2.3), (.9, 2.5, .1))], 'arms': [((-1.6, -2.0, 7.6), (-.6, -3.3, 8.6)), ((1.8, 1.0, 9.0), (.8, .9, 11.0))], 'lean': (-12, 0, 0), 'head': (-10, 0), 'sweep': .8}
    M = F(29.5, 2.2, 1.9, -76, 5.2); knight(M, P); heater(M @ at(-.5, -3.6, 8.4, rx=-24), 2.1, 's', 's'); halberd(M @ Vector((.8, -1.0, 9.9)), M @ Vector((.8, 5.6, 13.8)), None, 's', 's', 1.7)
    TONE[0] = None
    # the slope that holds their legs: dark at the floor, lit along its upper edge, one body with the wall
    def foot(u, v): x = -43 + 86 * u; h = 7.4 + 1.5 * math.sin(x * .29 + .8) + .9 * math.sin(x * .77 + 2) + 7 * abs(2 * u - 1) ** 3; return (x, -9.5 + 9.5 * v ** 1.35 + (1.4 * math.sin(x * .41) + .8 * math.sin(x * .93 + 1)) * (1 - v) + 4 * abs(2 * u - 1) ** 3 * (1 - v), -3 + (h + 3) * v ** .72)
    grid(foot, 16, 4, lambda n, t, c: ('ice1' if r.random() < .7 else 'deep') if t < .34 else ('ice2' if r.random() < .6 else 'ice1') if t < .6 else 'ice2' if r.random() < .7 else 'ice3', .55, 5)
    # the clear sheet before the fight
    sheet = lambda x, z: -.4 + 1.1 * math.sin(x * .13 + z * .1) + .5 * math.sin(x * .31 - z * .17)
    grid(lambda u, v: (-41 + 82 * u, sheet(-41 + 82 * u, 5 + 34 * v), 5 + 34 * v), 11, 5, 'pane', .5, 9)
    # the frame: the glacier swells out of the rock at both sides and over the fight, lower and lower to the middle
    SNOW[0] = .35; BIAS[0] = -.04
    for k in (-1, 1):
        q = random.Random(4 + k)
        for x, y, w, h in ((41.5, 3, 5.6, 40), (36.8, -1.0, 4.4, 25 + 6 * k), (41.5, -5.5, 5.0, 17 - 3 * k), (35.5, -6.4, 3.4, 8.5 + 1.5 * k)):
            hull('ICE', [(k * x + math.cos(a) * w * g * q.uniform(.82, 1.14), y + math.sin(a) * w * g * q.uniform(.8, 1.1), z * q.uniform(.94, 1.04)) for a in [n * 1.05 for n in range(6)] for g, z in ((1.05, -3), (.92, h * .45), (.5, h * .86))] + [(k * x + q.uniform(-1, 1), y + 1, h)])
    for x, w, h, d, s_ in ((-33, 6.4, 30.6, 3.6, 1), (-22.6, 6.6, 34.4, 2.2, 2), (-11, 7.4, 36.6, 3.4, 3), (1.5, 6.6, 37.6, 2.0, 6), (13.4, 7, 36.2, 3.8, 4), (24.8, 7, 33.6, 2.6, 5), (34.4, 6, 29.4, 4.2, 7)):
        q = random.Random(s_); hull('ICE', [(x + a * w * q.uniform(.85, 1.2), y + q.uniform(-.6, .6), z + q.uniform(-1, 1)) for a in (-1, -.35, .4, 1) for y, z in ((9, 41), (-d * .7, 41), (-d, 38.4), (-1.2, h + abs(a) * 2.2), (5, h + 2))])
    BIAS[0] = 0; SNOW[0] = 0
    for x, z, L in ((-31, 31, 8), (-28.4, 32, 3.6), (-15.6, 37, 5), (24, 34.6, 4), (30.6, 31.6, 9.5), (33.4, 30.6, 5)): icicle((x, -1.6, z), L, .5 + L * .085, x)


def maptable():
    """the table of the campaign: the Peaks carved in stone and snow as one crooked range, little towers and pennons; 19 wide"""
    box('timber', (0, 0, 3.9), (18, 12, .8)); box('wood', (0, 0, 4.5), (19, 13, .7)); [box('wood', (x, y, 1.4), (1.5, 1.5, 5)) for x in (-7.6, 7.6) for y in (-4.6, 4.6)]; box('paper', (0, 0, 4.95), (17.6, 11.6, .3)); r = random.Random(6)
    peak = ((-8.6, 0, .4), (-7.2, 2.6, 2.1), (-5.6, 3.8, 1.4), (-4.2, 3.2, 3.9), (-2.4, 2.2, 6.9), (-1.0, 3.4, 4.2), (.8, 3.9, 5.2), (2.2, 2.6, 2.6), (4.0, 3.2, 3.8), (5.6, 4.2, 2.2), (7.0, 3.4, 2.9), (8.6, 4.4, .5))
    n = len(peak); rows = []
    for e, h, j in ((-1, 0, 0), (-.52, .42, .5), (0, 1, 0), (.5, .4, .4), (1, 0, 0)):
        rows.append([Vector((x + r.uniform(-.35, .35) * (0 < i < n - 1), y - .4 + e * (1.0 + .5 * z ** .8 * (1.15 if i % 3 else .75)) + r.uniform(-j, j), 5 + z * h * (1 + r.uniform(-.25, .25) * (e != 0)))) for i, (x, y, z) in enumerate(peak)])
    V = [p for w in rows for p in w]; F = []
    for j in range(4):
        for i in range(n - 1): a = j * n + i; F += [(a, a + 1, a + n + 1), (a, a + n + 1, a + n)] if (i + j) % 2 else [(a, a + 1, a + n), (a + 1, a + n + 1, a + n)]
    add(lambda nn, t, c: 'snow' if c.z > 7.0 + .5 * math.sin(c.x * 2.1) or (c.z > 6.2 and nn.x < -.2) else 'slate', V, F, open_=(0, 0, 1))
    tube('ice2', [(-8, -4, 5.0), (-3, -2.6, 5.0), (1, -3.6, 5.0), (8, -2.4, 5.0)], .5, 4)
    for x, y, m in ((-3.4, -1.9, 'cloth'), (1.6, -1.7, 'cloth'), (4.4, -4.2, 'fire'), (6.4, -3.6, 'fire'), (-6, -3.4, 'cloth')): tube('silver', [(x, y, 5), (x, y, 7.4)], .09, 3); add(m if m == 'cloth' else 'hide', [(x, y, 7.4), (x + 1.4, y - .2, 7.0), (x, y, 6.5), (x + .3, y + .12, 7)], [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)])
    for x, y in ((0, -3.2), (-1.2, -1.4)): block('trim', (x, y, 5.6), (.9, .9, 1.4), 2); block('trim', (x, y, 6.5), (1.2, 1.2, .4), 3)
    box('lamp', (7.6, -.4, 6.2), (1.1, 1.1, 1.7)); box('wood', (7.6, -.4, 5.3), (1.6, 1.6, .3)); hull('wood', [(7.6 + a, -.4 + b, z) for a, b, z in ((-.9, -.9, 7), (.9, -.9, 7), (.9, .9, 7), (-.9, .9, 7), (0, 0, 7.8))])
    ringbody('wood', [(0, 0), (1.5, 0), (1.5, .5), (0, .5)], 8, at(-11.4, -2, 2.4)); [tube('wood', [(-11.4 + math.cos(a) * 1.2, -2 + math.sin(a) * 1.2, -.4), (-11.4 + math.cos(a) * .6, -2 + math.sin(a) * .6, 2.5)], .2, 4) for a in (0, 2.1, 4.2)]


def archive():
    """the shelves of the Guard: rolled maps, helmets of old commanders, a chest; 22 wide, 17 high"""
    for x in (-10.6, -3.6, 3.6, 10.6): box('timber', (x, 2, 7.2), (.9, 4.4, 17.4))
    for z in (1, 5.4, 9.8, 14.2): box('wood', (0, 2, z), (22, 4.4, .6))
    box('dark', (0, 4.2, 7.6), (22, .5, 16)); r = random.Random(4)
    for x0, z in ((-10, 5.8), (-3, 1.4), (4.2, 9.9), (4.2, 1.4), (-10, 10.2)):
        for i in range(5): a = x0 + 1 + (i % 3) * 1.6 + (i > 2) * .8; tube('paper', [(a, .1 + r.uniform(-.5, .3), z + .8 + (i > 2) * 1.25), (a, 3.6, z + .8 + (i > 2) * 1.25)], .7, 5)
    for x, z in ((-1.6, 5.7), (1.6, 5.7), (0, 10.1), (7, 5.7)): H = at(x, 1.6, z, s=1.5); loft('steel', [(0, 0, .04, .55, .56), (.6, 0, 0, .68, .74), (1.3, 0, .02, .62, .7), (1.9, 0, .12, .2, .24)], 7, H); box('void', (0, -.6, 1.0), (.95, .3, .16), H)
    box('wood', (12, -2.4, 1.2), (5, 3.4, 3), None, (0, 0, -16)); hull('timber', [(12 + a, -2.4 + b, z) for a in (-2.4, 2.4) for b, z in ((-1.7, 2.7), (1.7, 2.7), (-1, 3.8), (1, 3.8))]); fringe(-10, 10, .6, 14, 4, 5, None, 1.6, 7, 1); mound(-9, -1.5, 5, 3, 1.6, 3, None, 8, .9)


def brazier():
    """a basket of the blue fire of the Guard, 9.6 high"""
    for i in range(3): a = i * 2.1 + .5; tube('iron', [(math.cos(a) * 2.4, math.sin(a) * 2.4, -.5), (math.cos(a) * .9, math.sin(a) * .9, 3.6), (math.cos(a) * 1.9, math.sin(a) * 1.9, 6.6)], .24, 4)
    ringbody('iron', [(0, 4.8), (1.3, 4.8), (2.2, 6.6), (1.7, 6.6), (0, 5.6)], 8); [box('iron', (math.cos(a) * 2, math.sin(a) * 2, 7.1), (.34, .34, 1.5)) for a in [i * pi / 4 for i in range(8)]]; flame('blue', (0, 0, 5.8), 4.4, 1.5, 3); flame('blue2', (0, 0, 5.8), 2.2, 1.6, 4)


# ---------------------------------------------------------------------------------------------- the gate, and small things
def portgate():
    """the inner face of the Hold's gate over the way out: two flanking towers, a high arch, the portcullis drawn up into it and frozen there with a cold day behind; 46 wide, 34 high, clear 24 x 15"""
    for k in (-1, 1):
        M = at(k * 18, 1, 0); ringbody('dark', [(0, -3), (7.6, -3), (7.2, 1), (6, 3.6), (0, 3.6)], 8, M @ at(rz=22.5)); ringbody('slate', [(0, 3.6), (6, 3.6), (5.9, 22), (0, 22)], 8, M @ at(rz=22.5)); ringbody('trim', [(0, 21), (6, 21), (7.2, 23), (7.2, 24.2), (0, 24.2)], 8, M @ at(rz=22.5)); slit(0, 12, -5.6, M, 6.4)
        for a in (-45, 0, 45): merlons(-2.4, 2.4, 24.2, -5.6, 1, 6 + k, M @ at(rz=a), 3.4, 3.4, 2.2); a and stones('slate', -2, 2, 4, 21, -5.7, 3, 40 + a + k, M @ at(rz=a), 'dark')
        block('trim', (k * 12.4, 1.6, 20.2), (2.6, 7.2, 1.5), 4 + k)
    plate('slate', [(-12.6, 20.4), (-10, 23.4), (-5, 25.4), (0, 26), (5, 25.4), (10, 23.4), (12.6, 20.4), (12.6, 29.4), (-12.6, 29.4)], 1.4, 6.4); archstones('trim', 24.6, 20.6, -1.4, 6, 9, 2.6, None, .42); block('trim', (0, 3, 29.6), (24, 5, 1.1), 3, None, j=.01); merlons(-10, 10, 30, 1, 4, 7, None, 3, 3, 2.4, (1,))
    for x in range(-10, 11, 4): t = 15.2 + abs(x) * .06 + (.7 if x == 2 else 0); box('iron', (x, 1.8, (t + 26.4) / 2 + .8), (1.0, 1.0, 26.4 - t - 1.6)); hull('iron', [(x + a, 1.8 + b, t + 1.7) for a in (-.5, .5) for b in (-.5, .5)] + [(x, 1.8, t)])
    for z in (18.2, 21.4, 24.6): box('iron', (0, 1.6, z), (23.6, .6, .85))
    q = random.Random(3); grid(lambda u, v: (-13 + 26 * u, 6 - .8 * math.sin(u * 9 + v * 4), -3 + 30 * v), 6, 6, lambda n, t, c: 'ice2' if math.hypot(c.x * .9, c.z - 13) < 9 + q.uniform(-3, 3) else 'ice1', .7, 4)  # the way out behind it is walled with ice, the day comes through
    SNOW[0] = .3; hull('ICE', [(-12.4, 0, 20.4), (-12.4, 3, 20), (-6.6, .4, 24.8), (-8, 3, 25.6), (-12, .2, 25), (-11.6, 3, 26), (-10.4, -.9, 18.4), (-9.0, -.4, 20.6), (-11.6, .6, 15.8)]); hull('ICE', [(12.4, 0, 21.4), (12.4, 3, 21), (8.4, .4, 24.4), (8, 3, 25.4), (12, .2, 25), (11, -.7, 19.6), (10.2, 0, 21.4), (11.8, .6, 17.4)])
    q = random.Random(14)
    for x, L in ((-9.6, 4.4), (-8.0, 2.2), (-5.9, 3.0), (-3.0, 1.4), (1.3, 2.4), (4.9, 1.6), (7.6, 3.4), (9.4, 4.2)): z = 25.6 - .045 * x * x - .8; icicle((x, .2, z), L, .42 + L * .09, x)
    SNOW[0] = 0


def sentinel():
    """a knight of the watch who froze at his post: he stands in a split block of ice that closes over his head; 13 high"""
    TONE[0] = K.shade; knight(at(0, 1.2, .8, s=1.05), {'legs': [((-.8, -.2, 2.6), (-.9, .1, 0)), ((.8, -.4, 2.6), (1.0, -.2, 0))], 'arms': [((-2.0, -.3, 6.1), (-.9, -1.4, 5.6)), ((2.1, -.2, 6.2), (1.9, -1.3, 7.6))], 'head': (10, 14)}); heater(at(-1.0, -.7, 4.8), 1.8, 's', 's'); halberd((2, -.2, .6), (2.1, .2, 12.6), None, 's', 's', 1.2); TONE[0] = None
    r = random.Random(3); grid(lambda u, v: (-6 + 12 * u, 4.4 - 2.2 * abs(2 * u - 1) ** 2, -3 + (18 - 4 * abs(2 * u - 1.1)) * v), 5, 6, lambda n, t, c: 'glowd' if math.hypot(c.x, c.z - 8) < 5.4 + r.uniform(-1, 1) else 'ice2', .5, 3); SNOW[0] = .4; BIAS[0] = .1
    hull('ICE', [(-7, 5, -3), (-2.8, 5, -3), (-7.6, -3, -3), (-4.2, -3.6, -3), (-4.8, -2.4, 5), (-6.8, -1.8, 9), (-6.2, 4, 14), (-3.4, 1, 8), (-3.2, -1.8, 12.4), (-4.4, 0, 15)]); hull('ICE', [(7, 5, -3), (3.2, 5, -3), (7.6, -3, -3), (4.2, -3.8, -3), (4.8, -2.6, 3.4), (6.8, -1.6, 7), (6.4, 4, 14.6), (3.8, 2.4, 9), (3.4, -1.6, 13), (4.6, 0, 16)])
    hull('ICE', [(-6.4, 5, 11.6), (6.6, 5, 12.4), (-5.8, -1.2, 11.4), (5.8, -1.2, 12), (-3.4, -2.8, 13), (3.0, -2.8, 13.8), (-4, 1, 17.4), (1.6, 2, 19.4), (4.6, 1, 17), (0, -2.6, 12.6)]); hull('ICE', [(-4, 3, -3), (4, 3, -3), (-4, -4, -3), (4, -4.6, -3), (-2.6, -2.6, 1.7), (2, -3, 1.3), (0, 2, 2.2)])
    for x, L in ((-3.6, 3.4), (-1.6, 1.8), (2.6, 2.6), (3.8, 4.4)): icicle((x, -2.0, 12.6), L, .4 + L * .08, x)
    SNOW[0] = 0; BIAS[0] = 0


def windlass():
    """the windlass of the portcullis: its chain runs from the drum unbroken up the wall and into the vault; 14 wide"""
    for x in (-3.6, 3.6): hull('timber', [(x + a, y, z) for a in (-.6, .6) for y, z in ((-2.6, -1), (3, -1), (-.8, 6), (1.2, 6))])
    ringbody('wood', [(0, -3.4), (1.5, -3.4), (1.5, 3.4), (0, 3.4)], 8, at(0, .2, 4.8, ry=90)); [ringbody('iron', [(1.5, c - .5), (2.0, c - .5), (2.0, c + .5), (1.5, c + .5)], 8, at(0, .2, 4.8, ry=90)) for c in (-1.4, 0, 1.4)]
    for a in (20, 110): box('timber', (5.2, .2, 4.8), (.6, .6, 9), None, (a, 0, 0))
    A, B = Vector((0, 1.9, 5.2)), Vector((0, 4.6, 33)); d = (B - A).normalized(); n = 12; s = (B - A).length / n
    for i in range(n):  # links, every second one turned
        c = A + d * s * (i + .5); T = Matrix.Translation(c) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ at(rz=90 * (i % 2)); h, w, t = s * .72, .62, .2
        for q in (-1, 1): box('iron', (q * w, 0, 0), (t * 2, t * 2, h * 2 - .5), T); box('iron', (0, 0, q * (h - .1)), (w * 2, t * 2, t * 2), T)
    mound(-4, 3, 4.6, 3, 1.8, 3, None, 8, .9)


def lantern():
    """a traveller's lantern on a halberd shaft driven in the snow: the warm light by the way out; 9 high"""
    tube('wood', [(0, 0, -2), (.3, 0, 8.6)], .22, 5); tube('iron', [(.3, 0, 8.4), (1.2, -.2, 8.9), (1.8, -.3, 8.2)], .13, 4); L = at(1.8, -.3, 6.2); box('lamp', (0, 0, .8), (1.0, 1.0, 1.4), L); box('iron', (0, 0, 0), (1.5, 1.5, .3), L); hull('iron', [(-.85, -.85, 1.6), (.85, -.85, 1.6), (-.85, .85, 1.6), (.85, .85, 1.6), (0, 0, 2.3)], L); [box('iron', (a * .6, b * .6, .8), (.18, .18, 1.5), L) for a in (-1, 1) for b in (-1, 1)]
    mound(0, .4, 2.6, 2, 1.0, 5, None, 8, .9); hull('hide', [(-3.6, -.8, 0), (-1.6, -1, 0), (-3.4, 1, 0), (-1.8, 1, 0), (-3.2, -.4, 2), (-1.9, -.2, 2.2), (-2.4, .8, 2.4)])


def hang():
    """icicles from a vault: a thick ragged root 3 studs into the rock, 16 across; origin on the ceiling"""
    r = random.Random(8); BIAS[0] = -.06
    for x, y, w, h in ((0, 0, 5.6, 3.4), (5, 2, 3.6, 2.4), (-4.6, 2.6, 3.8, 2.2), (1, -4.4, 3.2, 2)): hull('ICE', [(x + math.cos(a) * w * q * r.uniform(.8, 1.1), y + math.sin(a) * w * q * r.uniform(.8, 1.1), z) for a in [i * .9 for i in range(7)] for q, z in ((1.1, 4), (.95, -h * .4), (.45, -h))])
    for i in range(13): a = i * 2.4; q = 1.9 * math.sqrt(i); L = (15, 9, 11, 5, 7, 3.4, 8, 4, 2.6, 5.6, 3, 4.4, 2.4)[i]; icicle((math.cos(a) * q, math.sin(a) * q, -.8), L, .5 + L * .085, i, None, 5)
    BIAS[0] = 0


def floe(seed=5, n=13, a=12, b=8.4, dent=()):
    """a sheet of frozen melt on the floor, about 24 across, its rim broken into plates (fine)"""
    r = random.Random(seed); q = [r.uniform(.78, 1.12) * (.62 if i in dent else 1) for i in range(n)]; O = [(math.cos(2 * pi * i / n) * a * q[i], math.sin(2 * pi * i / n) * b * q[i]) for i in range(n)]; I = [(x * .52 * r.uniform(.75, 1.2), y * .52 * r.uniform(.75, 1.2)) for x, y in O]
    V = [(x, y, -.4) for x, y in O] + [(x * .95, y * .95, .16) for x, y in O] + [(x, y, r.uniform(.3, .46)) for x, y in I] + [(0, 0, .46)]; F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
    p = seed % 3 + 2; add('ice1', V, [f for i, f in enumerate(F[:2 * n]) if i < n or i % 5 != p] + [f for i, f in enumerate(F[2 * n:]) if i % 6 == p], open_=(0, 0, 1)); add('ice2', V, [f for i, f in enumerate(F[:2 * n]) if i >= n and i % 5 == p] + [f for i, f in enumerate(F[2 * n:]) if i % 6 != p], open_=(0, 0, 1))  # clear in the middle, dark at the rim
    for i in range(n):  # broken plates round it
        if r.random() < .55: x, y = O[i]; k = r.uniform(1.12, 1.3); m = r.uniform(.8, 1.7); w = [(x * k + math.cos(t + i) * m * r.uniform(.7, 1.2), y * k + math.sin(t + i) * m * r.uniform(.6, 1)) for t in (0, 1.6, 3.1, 4.6)]; add('ice2' if i % 2 else 'ice1', [(u, v, -.4) for u, v in w] + [(u, v, .1 + r.uniform(0, .3)) for u, v in w], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], open_=None)


def snowfield(seed=12, w=23, d=9, h=2.4, lobes=3.4, lean_=0):
    """a drift against a wall: 46 long, its back (+Y) up to 2.4 high, the front run out thin and torn into tongues; origin at the wall's foot"""
    r = random.Random(seed); n = 14; rows = []; ph = r.uniform(0, 6)
    reach = [max(.16, (.62 + .3 * math.sin(lobes * 2 * pi * i / n + ph) + r.uniform(-.2, .16)) * min(1, 3.4 * min(i, n - i) / n + .12)) for i in range(n + 1)]
    for t, z in ((1, -.5), (.93, .1), (.62, .24), (.3, .56), (0, 1), (-.4, 1.05)):
        rows.append([Vector((-w + 2 * w * i / n + r.uniform(-.7, .7) + lean_ * t * reach[i] * d, 1.5 - (d + 1.5) * reach[i] * t if t >= 0 else 4.6, z if z <= .1 else max(.2, z * h * (.45 + .55 * math.sin(pi * min(1, max(0, i / n * 1.04)))) * r.uniform(.72, 1.2)))) for i in range(n + 1)])
    V = [p for q in rows for p in q]; F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(5) for i in range(n)]; F = [t for f in F for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))]; add('snow', V, F, open_=(0, -.3, 1))
    for i in range(5):  # crumbs blown before it
        x = r.uniform(-.8, .8) * w; k = reach[int((x + w) / (2 * w) * n)]; y = 1.5 - (d + 1.5) * k - r.uniform(.6, 2.6); a, b = r.uniform(.8, 2.4), r.uniform(.4, .9); add('snow', [(x + math.cos(q) * a, y + math.sin(q) * b, -.3) for q in (0, 1.1, 2.3, 3.5, 5)] + [(x, y, .3)], [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 0, 5)], open_=(0, 0, 1))


def stump(M, w, h, k, seed, gone=()):
    """a torn end of the curtain wall, w wide, h high, still with its battlement; k = the side that is torn (-1 left, 1 right)"""
    r = random.Random(seed); s = [(0, -5), (w * .72, -5), (w * .92, 1), (w * .7, h * .24), (w * .98, h * .42), (w * .74, h * .6), (w * 1.02, h * .8), (w * .86, h), (0, h)]
    plate('slate', [(k * x, z) for x, z in s], -.6, 5, M)
    for i, (x, z) in enumerate(s[2:8]): block('trim' if i % 2 else 'slate', (k * (x - .8), -.3, z), (4.2, 3.0, 2.5), i + seed, M, (0, r.uniform(-15, 15), 0), .08)
    stones('slate', *((.5, w * .6) if k > 0 else (-w * .6, -.5)), 2, h - 2, -.75, 6, seed, M, 'trim')
    n = max(2, round(w / 4.6)); [hull('trim', [(k * (1.2 + (w - 3) * i / n) + a, y, z) for a in (-.6, .6) for y, z in ((-.4, h - 3), (-1.8, h - .6), (-1.8, h), (1, h), (1, h - 3))], M) for i in range(n + 1)]
    block('trim', (k * w * .46, .2, h + .6), (w * .94, 4.8, 1.2), seed, M, j=.01); merlons(*((0, w * .9) if k > 0 else (-w * .9, 0)), h + 1.2, -.6, n, seed, M, 3.2, 3.8, 2.6, gone)


def pelt(m, path, w, th=.5, M=None, seed=0):
    """a fur with body: a strip along path [(x, y, z)] w wide (across = +X of M), thick in the middle, its edge in tufts"""
    r = random.Random(seed); P = [Vector(p) for p in path]; V = []; k = len(P); X = Vector((1, 0, 0))
    for i, p in enumerate(P):
        t = (P[min(i + 1, k - 1)] - P[max(i - 1, 0)]).normalized(); nn = X.cross(t).normalized(); nn = -nn if nn.z < 0 or (abs(nn.z) < .2 and nn.y > 0) else nn; e = .5 if i in (0, k - 1) else 1
        a, b = (w * .5 * (1.06 if i % 2 else .9) * r.uniform(.94, 1.06) * (.8 if e < 1 else 1) for _ in (0, 1)); q = th * e * r.uniform(.8, 1.25)
        V += [p - X * a - nn * .25 * th, p - X * a * .62 + nn * q * .9, p + nn * q * 1.25, p + X * b * .6 + nn * q * .9, p + X * b - nn * .25 * th, p - nn * .35 * th]
    F = [(i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j) for i in range(k - 1) for j in range(6)] + [tuple(range(6)), tuple(reversed(range(6 * k - 6, 6 * k)))]; add(m, V, F, M)
    for i, d in ((0, -1), (k - 1, 1)):  # tufts of its short ends
        t = (P[i] - P[i - d]).normalized()
        for q in (-.3, -.08, .16, .34): c = P[i] + X * q * w; tube(m, [c - t * .8, c + t * r.uniform(.3, .8) * (w / 7) + X * r.uniform(-.3, .3)], [w * .13, .05], 4, M)


def floeb():
    """a long crooked sheet, as if it had run out of the wall (fine)"""
    floe(11, 15, 17, 5.2, (2, 3, 9, 10))


def floec():
    """a sheet in two lobes with a bite out of it (fine)"""
    floe(23, 14, 10, 9.6, (0, 5, 6, 7))


def snowfieldb():
    """a long low drift, 60 x 7 (fine)"""
    snowfield(31, 30, 7.5, 1.5, 4.6, .5)


def snowfieldc():
    """a short deep drift for a corner, 26 x 12, 3.4 high (fine)"""
    snowfield(47, 13, 12, 3.4, 1.6, -.3)


def lane():
    """a paved way 48 x 15 over the hall's floor: worn slabs in uneven courses, some gone, some cracked; 0.4 high (fine)"""
    r = random.Random(17); y = -24
    while y < 23.5:
        h = r.uniform(3.2, 4.8); n = r.choice((3, 3, 4)); c = sorted(r.uniform(-.4, .4) + i for i in range(1, n)); xs = [-7.5 + r.uniform(-1.4, .6)] + [-7.5 + 15 * q / n for q in c] + [7.5 + r.uniform(-.6, 1.4)]
        for a, b in zip(xs, xs[1:]):
            if r.random() < .1: continue
            z = r.uniform(.14, .42); g = .16; P = [(a + g + r.uniform(0, .25), y + g), (b - g, y + g + r.uniform(0, .25)), (b - g - r.uniform(0, .25), y + h - g), (a + g, y + h - g - r.uniform(0, .25))]
            if r.random() < .3: P[r.randrange(4)] = ((a + b) / 2 + r.uniform(-1, 1), y + h / 2 + r.uniform(-.6, .6))  # a corner broken off
            add(r.choice(('slate', 'slate', 'trim')), [(u, v, -.6) for u, v in P] + [(u, v, z + r.uniform(-.05, .05)) for u, v in P], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])
        y += h


def dado():
    """the plinth of a hall: a low wall 44 wide and 8 high, broken down at one end, under three pilasters of slate 25 high, a blind arch in one bay"""
    r = random.Random(8); plate('slate', [(-22, -3), (22, -3), (22, 7.4), (6, 7.4), (3.6, 6.2), (1.2, 6.6), (-1.6, 4.2), (-5, 4.8), (-7, 7.4), (-22, 7.4)], -.4, 5); hull('trim', [(x, y, z) for x in (-22, 22) for y, z in ((-1.8, -3), (3, -3), (-1.8, 1.2), (-.5, 2.2), (3, 2.2))])
    for a, b in ((-22, -7.4), (6.4, 22)): block('trim', ((a + b) / 2, .3, 7.9), (b - a, 3.4, 1.1), int(b), None, j=.01)
    stones('trim', -21, 21, 2.4, 7, -.5, 6, 5, None, 'slate')
    for x, h in ((-20, 25), (6.8, 25), (20, 19.6)):  # the third pilaster has lost its head
        hull('trim', [(x + a, y, z) for a in (-2.1, 2.1) for y, z in ((-2.6, -3), (4, -3), (-2.6, 1.4), (4, 1.4))] + [(x + a, y, 2.6) for a in (-1.6, 1.6) for y in (-1.9, 4)]); plate('slate', [(x - 1.5, 2), (x + 1.5, 2), (x + 1.5, h - (3 if h < 20 else 1.6)), (x + .2, h - 1.6), (x - 1.5, h - 1.6)], -1.5, 5)
        for z in (9.6, 15.2): block('trim', (x, .6, z), (3.5, 4.8, 1.2), int(z) + int(x), None, j=.03)
        if h > 20: hull('trim', [(x + a * q, y, z) for z, q, y0 in ((22.8, 1.5, -1.6), (25, 2.5, -2.7), (26.2, 2.5, -2.7)) for a in (-1, 1) for y in (y0, 5)])
    archstones('trim', 9.4, 13.6, -.7, 3, 7, 1.6, at(13.4, 0, 0), .8); plate('void', [(8.8, 8.6), (18, 8.6), (18, 13.6), (16.6, 16.4), (13.4, 17.4), (10.2, 16.4), (8.8, 13.6)], 1.3, 3)
    for x, y, q in ((-1, -2.6, 1.7), (2.4, -3.4, 1.1), (-3.6, -4.0, 1.3)): block('slate', (x, y, q * .3), (q * 1.6, q * 1.2, q), int(q * 9), None, (11 * q, 14, 60 * q), .1)


def pennantb():
    """a plain pennon with a pale band and a split tail, one corner torn off (fine)"""
    f = lambda u, v: ((u - .5) * 3.9, -2.3 - .4 * math.sin(u * 5 + .4) * (.3 + v), 16.6 - v * (11.4 if u < .5 else 8.2) + (2.8 * (1 - abs(2 * u - 1)) if v > .99 else 0)); V = [f(a / 4, b / 4) for b in range(5) for a in range(5)]; F = [(b * 5 + a, b * 5 + a + 1, b * 5 + a + 6, b * 5 + a + 5) for b in range(4) for a in range(4) if (a, b) != (3, 3)]
    tone = lambda n, t, c: 'silver' if 12.2 < c.z < 14.4 and c.y > -9 and abs(c.x) > 9 else 'cloth'; add(tone, V, F, open_=(0, -1, 0)); add('cloth', V, F, open_=(0, 1, 0)); box('silver', (0, -2.2, 16.8), (4.6, .9, .4))
    V = [(x, y - .12, z) for x, y, z in (f(a / 4, b) for b in (.3, .46) for a in range(5))]; add('silver', V, [(a, a + 1, a + 6, a + 5) for a in range(4)], open_=(0, -1, 0))


def polearm(M, p, back, fwd, s=1.0, kind='halberd'):
    """a shaft through both hands of a figure (p['arms'], in the axes of M): `back` studs behind the rear hand, `fwd` before the front one"""
    a, b = M @ Vector(p['arms'][p.get('front', 0)][1]), M @ Vector(p['arms'][1 - p.get('front', 0)][1]); d = (a - b).normalized()
    if kind == 'halberd': halberd(b - d * back, a + d * fwd, None, 's', 's', s)
    else: tube('s', [b - d * back, a + d * fwd * .3, a + d * fwd * .72, a + d * fwd], kind, 7)


def ringplate(m, outer, inner, y0, y1):
    """a wall with a ragged hole: outer and inner outlines [(x, z)] of the same length, open below (first and last point on the floor line)"""
    n = len(outer); V = [(x, y, z) for y in (y0, y1) for P in (outer, inner) for x, z in P]; a = lambda s, p, i: s * 2 * n + p * n + i; F = []
    for i in range(n - 1): F += [(a(0, 0, i), a(0, 0, i + 1), a(0, 1, i + 1), a(0, 1, i)), (a(1, 0, i + 1), a(1, 0, i), a(1, 1, i), a(1, 1, i + 1)), (a(0, 1, i), a(0, 1, i + 1), a(1, 1, i + 1), a(1, 1, i)), (a(0, 0, i + 1), a(0, 0, i), a(1, 0, i), a(1, 0, i + 1))]
    for i in (0, n - 1): F.append((a(0, 0, i), a(0, 1, i), a(1, 1, i), a(1, 0, i)))
    add(m, V, F)


def wreck():
    """the giants' camp: a length of the curtain wall fell from above and stuck slantwise across the mouth of the alcove, still with its battlement; the stump of a tower stands behind
    the fire; 80 wide, 46 high; origin in the mouth of the alcove"""
    r = random.Random(6); M = at(-4, -3.2, 27.5, ry=-19, rx=5)  # the slab, its own axes: x along the wall
    bot = [(-30, -5.2), (-27, -7.0), (-24.5, -1.4), (-19, .4), (-14, -1.0), (-11, -7.4), (-6, -7.0), (-1, -10.4), (8, -6.2), (13, -8.8), (21, -5.6), (27, -9.4), (35, -6.4), (41, -8.6), (52, -7.0)]
    plate('dark', bot + [(52, 6.5), (-28, 6.5), (-31, 1.0)], -2.4, 3.6, M); block('trim', (12, .2, 7.1), (80, 7.4, 1.4), 3, M, j=.004); merlons(-27, 41, 7.8, -1.2, 10, 4, M, 4.2, 4.4, 3.2, (1, 4, 5))
    low = lambda x: next(z0 + (z1 - z0) * (x - x0) / (x1 - x0) for (x0, z0), (x1, z1) in zip(bot, bot[1:]) if x0 <= x <= x1)
    for c in range(6):  # the masonry: courses of hewn stones in three tones over the dark joints, some fallen out
        x, h = -29 + 2.4 * (c % 2), (2.7, 2.2, 2.9, 2.3, 2.7, 2.4)[c]; z = 6.2 - (0, 2.7, 4.9, 7.8, 10.1, 12.8)[c] - h / 2
        while x < 50:
            l = r.uniform(4.4, 8.6); q = r.random()
            if min(51, x + l) - x > 2 and max(low(max(-30, x + .4)), low(min(51.9, x + l - .4))) < z - h * .3 and q > .09:
                l0 = min(l, 51 - x); d = 3.0 + r.uniform(0, .9); X = [(x + .15, z - h / 2 + .13), (x + l0 - .15, z - h / 2 + .13), (x + l0 - .15, z + h / 2 - .13), (x + .15, z + h / 2 - .13)]; mx, i_ = x + l0 / 2, .3
                add('trim' if q < .2 else 'umber' if q < .5 else 'slate', [(a, -2.3, b) for a, b in X] + [(a + (i_ if a < mx else -i_), -d, b + (i_ if b < z else -i_)) for a, b in X], [(4, 5, 6, 7)] + [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], M, open_=None)
            x += l
    for x, w in ((-17, 3.2), (3.5, 6.4), (16.6, 2.2), (30, 2.6), (45, 5)):  # snow heaped on the walk, hanging over its edge
        hull('snow', [(x - w, -3.9, 7.7), (x + w, -3.8, 7.7), (x - w * .8, 3, 7.7), (x + w * .8, 3, 7.7), (x - w * .5, -2.2, 9.8), (x + w * .55, -2, 9.4), (x - w * .3, -4.2, 6.7), (x + w * .5, -4.2, 7.0), (x, 1, 10.2)], M)
    for i in range(7): hull('trim', [(-25 + 10 * i + a, y, z) for a in (-.8, .8) for y, z in ((-2.2, 3.2), (-3.8, 5.8), (-3.8, 6.5), (0, 6.5), (0, 3.2))], M)
    for i, (x, z) in enumerate(bot[1:-1]): block('trim' if i % 3 == 0 else 'slate', (x, .2, z + .6), (r.uniform(4, 6.4), 7, r.uniform(2.6, 3.8)), i, M, (r.uniform(-12, 12), r.uniform(-16, 16), 0), .08)
    # the pile that holds its low end
    hull('slate', [(-38, 7, -3), (-21, 8, -3), (-37, -7, -3), (-23, -8, -3), (-36.5, -3, 7), (-29, -4, 10), (-25, 5, 9), (-35, 6, 11)])
    for x, y, z, s, a in ((-26, -7.0, 1.2, 4.2, 20), (-33, -7.2, 1.8, 4.6, 60), (-22, -5.6, .8, 2.8, 100), (-34.5, -4.4, 8.4, 4.2, 140), (-28.6, -4.6, 8.6, 3.6, 10), (-19.4, -4, .6, 2.0, 80)): block('trim' if int(z) % 2 else 'slate', (x, y, z), (s * 1.6, s * 1.15, s), int(a), None, (a * .3 - 14, 17 - a * .2, a), .1)
    # the stump of the tower behind the fire: torn head, a floor beam, a slit
    T = at(-9.5, 11.5, 0, ry=3); n = 10; H = [24, 28.5, 30, 27, 21, 17.5, 15, 19, 22, 20]; q0 = [(math.cos(2 * pi * i / n), math.sin(2 * pi * i / n)) for i in range(n)]
    V = [(x * 9.6, y * 9.6, -3) for x, y in q0] + [(x * 8.4, y * 8.4, 4) for x, y in q0] + [(x * 8, y * 8, h) for (x, y), h in zip(q0, H)] + [(x * 5.4, y * 5.4, h - 1) for (x, y), h in zip(q0, H)] + [(x * 5.4, y * 5.4, 11) for x, y in q0]
    add('slate', V, [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(4) for i in range(n)] + [tuple(reversed(range(n))), tuple(range(4 * n, 5 * n))], T)
    ringbody('trim', [(0, 9.4), (8.5, 9.4), (8.5, 10.8), (0, 10.8)], n, T)
    # one ragged crack runs down across its belt with a branch to the left, single stones stand out beside it (a framed slit under the belt read as a rune)
    for P in ([(1.0, 17), (1.9, 14.2), (.7, 11.6), (1.5, 9.4), (.3, 6.6), (.9, 3.6), (.1, 4.4), (-.7, 6.8), (.5, 9.2), (-.3, 11.8), (.8, 14)], [(.2, 7.2), (-1.5, 5.4), (-2.3, 2.6), (-1.0, 4.8)]):
        plate('void', P, -8.75, -7.4, T)
    for x, z, w, rz, m in ((-3.6, 7.0, 3.4, -24, 'trim'), (3.9, 4.0, 3.0, 26, 'trim'), (-2.2, 13.4, 2.8, -10, 'slate')): block(m, (x, -7.6 + abs(x) * .16, z), (w, 1.4, 1.9), int(z), T, (0, 4, rz))
    # what the high end rests on: the wall behind it came down over the shelter, a scree of its stones up to the lower edge
    hull('slate', [(12, 8, 13), (14, 13, 23), (24, 12, 26), (34, 11, 29), (46, 9, 32), (47, 7, 21), (30, 6, 15), (17, 6, 14), (14, 18, 8), (47, 18, 8)])
    for i, (x, y, z, s, a) in enumerate(((10.5, 5, 20.2, 3.6, 12), (15.6, 4.2, 18.6, 4.0, -20), (17.6, 3, 22.8, 3.4, 8), (22.6, 4.4, 20.0, 4.4, 24), (25, 2.6, 24.6, 3.2, -14), (29.4, 4, 21.6, 4.0, -8), (32.6, 3, 26.0, 3.6, 18), (36.4, 4, 23.0, 4.4, 10), (41, 3, 27.2, 4.0, -22), (44.6, 4, 24.4, 4.2, 6))):
        block(('slate', 'umber', 'slate', 'trim')[i % 4], (x, y, z), (s * 1.6, s * 1.1, s), i + 60, None, (a * .6, -a, a * 1.4), .12)
    for x, z in ((20, 22.2), (34.5, 25.4)): hull('snow', [(x - 3, 2.4, z), (x + 3.2, 2.2, z + .4), (x - 2, 7, z + 1), (x + 2.4, 7, z + 1.4), (x - .6, 4.4, z + 2)])
    [tube('timber', [T @ Vector(a), T @ Vector(b)], .9, 4) for a, b in (((-4, 3, 13), (3.4, -10.5, 21)), ((5.5, 0, 12), (13, -4, 27)))]
    hull('slate', [(-1, 25, -3), (13, 25, -3), (.4, 17.6, -3), (11, 17.8, -3), (1.4, 18, 4), (8, 17.8, 5.6), (3, 21, 11), (9, 22, 12.5), (12, 23, 6)])  # the crag the vein runs in


def seam():
    """a crag of dark rock behind a vein of ore, so the vein lies on stone wherever it is; 9 wide, 9 high (fine)"""
    hull('slate', [(-4.6, .6, -3), (4.4, .4, -3), (-3.0, .15, 2.4), (2.6, .1, 3.0), (-1.4, .5, 6.6), (1.8, .4, 5.6), (-4.4, 5, 5.4), (4.6, 5, 6.4), (-1, 5, 9.2), (2, 7, 8.6), (-6.4, 7, -3), (6.2, 8, -3)])
    hull('slate', [(2.6, -.6, -3), (6.4, -.2, -3), (3.2, .2, 2.6), (5.8, 1, 3.4), (7.4, 5, -3), (5, 4, 4.6)]); hull('slate', [(-7, .2, -3), (-3.6, -.8, -3), (-6.2, 1.2, 1.8), (-4, .4, 2.2), (-7.4, 5, -3), (-5, 5, 4)])


def pier():
    """a battered pier under the left end of a passage's arch and the torn foot of a wall along the passage behind it (stands in the axes of `gate`)"""
    hull('slate', [(x, y, z) for x, y in ((-24, -13.4), (-9.2, -12.4), (-24, 5), (-9.0, 5)) for z in (-3, 2.4)]); hull('slate', [(-23, -12.0, 2.4), (-9.3, -11.2, 2.4), (-23, 5, 2.4), (-9.0, 5, 2.4), (-22, -9.4, 15), (-9.4, -8.6, 15), (-22, 5, 15), (-9.0, 5, 15)])
    block('trim', (-15.8, -2.6, 15.6), (13.0, 15.6, 1.6), 3, None, j=.02); block('trim', (-16.4, -3.8, 3.0), (14.4, 17.2, 1.2), 4, None, j=.02); merlons(-22.4, -9.6, 16.2, -7.6, 2, 5, None, 4.0, 3.6, 3, ()); stones('trim', -21, -11, 4.6, 14, -11.0, 5, 8, None, 'slate')
    for i in range(9): h = 9.4 - .5 * i + 1.3 * math.sin(i * 2.1); block('slate' if i % 3 else 'trim', (-11.05, 7 + 4.1 * i, h / 2 - 1.5), (4.0, 4.4, h + 3), i, None, (0, 0, 2 * math.sin(i)), .05)


def causeway():
    """the paving of the commander's hall from the threshold to the Wall of the Fallen: 112 long, 26 wide at the wall; great slabs, some sunk in snow, the last ones under the ice that
    ran out of the wall; flat (fine)"""
    r = random.Random(23); y = 56
    while y > -57:
        h = r.uniform(6.4, 9.4); t = (56 - y) / 112; w = 9 + 7 * t + r.uniform(-1.6, 1.6); n = 2 + (r.random() < .35 + .5 * t); o = 2.2 * math.sin(y * .07); c = [-w] + sorted((-w + 2 * w * i / n + r.uniform(-1.4, 1.4)) for i in range(1, n)) + [w]
        for a, b in zip(c, c[1:]):
            if r.random() < .09: continue
            a_, b_ = a + r.uniform(-.8, .8) * (a == -w) + .2, b + r.uniform(-1.4, .8) * (b == w) - .2; z = r.uniform(.2, .42); g = lambda k=.35: r.uniform(.12, k)
            P = [(a_ + g(), y - h + g()), (b_ - g(1.4), y - h + g()), (b_ - g(), y - h + g(1.6)), (b_ - g(), y - g()), (a_ + g(1.2), y - g()), (a_ + g(), y - g(1.4))]; P = [(x + o, v) for x, v in P]
            add('trim' if r.random() < .55 else 'slate', [(u, v, -.6) for u, v in P] + [(u, v, z + r.uniform(-.04, .04)) for u, v in P], [tuple(range(6, 12))] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)])
        y -= h
    def sheet(m, cx, cy, a, b, n, seed, z=.46, rot=0):
        q = random.Random(seed); O = [(math.cos(2 * pi * i / n) * a * q.uniform(.62, 1.15), math.sin(2 * pi * i / n) * b * q.uniform(.6, 1.15)) for i in range(n)]; k = math.radians(rot); O = [(cx + x * math.cos(k) - v * math.sin(k), cy + x * math.sin(k) + v * math.cos(k)) for x, v in O]
        V = [(*p, -.4) for p in O] + [(cx + (x - cx) * .95, cy + (v - cy) * .95, z - .12) for x, v in O] + [(cx + (x - cx) * .5 + q.uniform(-1, 1), cy + (v - cy) * .5, z) for x, v in O]
        add(m, V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [tuple(range(2 * n, 3 * n))], open_=(0, 0, 1))
    for i, (x, y, a, b, k) in enumerate(((-13, 34, 10, 5, 20), (11, 12, 13, 5.4, -14), (-17, -8, 15, 6, 8), (17, -30, 10, 5, 30), (0, 50, 8, 3, 0))): sheet('snow', x, y, a, b, 11, i + 3, .47, k)
    sheet('ice1', -3, -51, 28, 8.6, 15, 40, .4); sheet('ice2', -5, -52, 17, 5.4, 11, 41, .48); sheet('ice2', 21, -42, 6, 4, 8, 42, .46, 20)


_ICE1 = {'deep': 'ice1', 'ice3': 'ice2'}; _HOAR = {'ice1': 'snow', 'ice2': 'snow', 'ice3': 'snow', 'deep': 'snow'}
MERGES = {  # close colours share one mesh: model -> {colour: the colour it is drawn with}
    'pier': {'snow': 'trim'}, 'wreck': {'void': 'dark', 'ice1': 'snow', 'ice2': 'snow', 'deep': 'snow', 'ice3': 'snow'}, 'curtain': {'void': 'slate', 'dark': 'slate'}, 'curtainb': {'void': 'slate', 'dark': 'slate', 'silver': 'trim'}, 'curtainx': {'void': 'slate', 'dark': 'slate', **_ICE1}, 'tower': {'void': 'slate', 'dark': 'slate'}, 'towerx': {'dark': 'slate', 'void': 'slate', **_ICE1},
    'gate': {'void': 'slate', 'dark': 'slate', 'snow': 'trim'}, 'gatex': {'void': 'slate', 'dark': 'slate', 'snow': 'trim', **_ICE1}, 'portgate': {'dark': 'slate', **_ICE1}, 'arcade': {'dark': 'void', 'silver': 'trim'}, 'arcadex': {'dark': 'void', **_ICE1}, 'brow': {**_ICE1, 'snow': 'ice2'}, 'browb': {**_ICE1, 'snow': 'ice2', 'trim': 'slate'},
    'roots': {'ice3': 'ice2'}, 'rosette': {'dark': 'slate', **_ICE1}, 'keep': {'void': 'dark', 'ice3': 'snow', 'deep': 'ice1'}, 'well': {'slate': 'trim', 'snow': 'ice2', **_ICE1}, 'hang': _ICE1, 'floe': {'deep': 'ice1'}, 'rubble': {'dark': 'slate', **_HOAR},
    'wave': {'snow': 'rime', 'deep': 'deep0'}, 'floeb': {'deep': 'ice1'}, 'floec': {'deep': 'ice1'}, 'dado': {'void': 'slate'}, 'bonfire': {'timber': 'wood', 'hide': 'wood', 'trim': 'slate'}, 'flower': {}, 'seat': {'iron': 'silver', 'steel': 'silver', 'snow': 'trim', 'ice1': 'trim', 'ice2': 'trim', 'ice3': 'trim', 'deep': 'trim'}, 'lean': {},
    'oathwin': {'silver': 'trim', 'dark': 'void', 'steel': 'slate', 'deep': 'void', 'ice2': 'ice3', 'snow': 'ice3'}, 'oathwinb': {'silver': 'trim', 'dark': 'void', 'steel': 'slate', 'deep': 'void', 'snow': 'ice2', 'ice3': 'ice2'}, 'bigshield': {'dark': 'slate', 'snow': 'ice2', **_ICE1}, 'oathsword': {'snow': 'ice3', 'cloth': 'steel'}, 'oathring': {'dark': 'slate'}, 'standards': {'iron': 'timber', 'silver': 'snow', **_HOAR},
    'bunks': {'timber': 'wood', 'cloth2': 'cloth', **_HOAR}, 'bunksx': {'timber': 'wood', 'cloth2': 'cloth', **_HOAR}, 'armourstand': {'void': 'wood', 'timber': 'wood', 'silver': 'steel', **_HOAR}, 'rack': {'timber': 'wood', 'silver': 'snow', 'steel': 'snow', **_HOAR}, 'mess': {'timber': 'wood', **_HOAR},
    'breakout': {'dark': 'slate', 'wood': 'timber', 'deep': 'ice1'}, 'hoarwall': {'ice2': 'snow', 'ice3': 'snow', 'deep': 'ice1'}, 'hoarseam': {'ice2': 'snow', 'ice3': 'snow', 'deep': 'ice1'}, 'torch': {'trim': 'slate', 'iron': 'wood'},
    'highchair': {'steel': 'silver', 'snow': 'ice2', 'ice1': 'ice2', 'deep': 'ice2', 'ice3': 'ice2'}, 'fallen': {'snow': 'ice3', 'deep': 'ice1'}, 'maptable': {'silver': 'snow', 'trim': 'slate', 'ice1': 'ice2', 'deep': 'ice2', 'ice3': 'snow', 'timber': 'wood', 'hide': 'paper'}, 'archive': {'void': 'wood', 'dark': 'wood', 'timber': 'wood', **_HOAR},
    'windlass': {'timber': 'wood', **_HOAR}, 'lantern': {'iron': 'wood', 'hide': 'wood', **_HOAR}, 'sentinel': {'snow': 'ice2', 'sh3': 'ice1', **_ICE1},
}
MODELS = {f.__name__: f for f in (curtain, curtainb, curtainx, tower, towerx, gate, gatex, arcade, arcadex, truss, trussb, trussc, brow, browb, flower, roots, rosette, keep, well, wave, gapwall, seat, bonfire, lean, rubble, steps, oathwin, oathwinb, bigshield, oathsword, oathring, standards,
                                  bunks, bunksx, armourstand, rack, breakout, hoarwall, hoarseam, torch, mess, highchair, fallen, maptable, archive, brazier, portgate, sentinel, windlass, lantern, hang, floe, floeb, floec, snowfield, snowfieldb, snowfieldc, lane, dado, pennantb, pennant, crest, wreck, seam, pier, causeway)}


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]


def export(name):
    pre = f'cave_hold_{name}_01'; bpy.ops.wm.read_factory_settings(use_empty=True); G.clear(); K.MERGE[0] = MERGES.get(name, {}); K.R.seed(name); SNOW[0] = BIAS[0] = 0; TONE[0] = None; MODELS[name](); total = big = 0; lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for m, (V, F) in G.items():
        d = C[m]; me = bpy.data.meshes.new(pre); me.from_pydata(V, [], F); me.update(); mt = bpy.data.materials.new(m); mt.use_nodes = True; p = mt.node_tree.nodes['Principled BSDF']; col = (*lin(d[0]), 1)
        p.inputs['Base Color'].default_value = col; p.inputs['Roughness'].default_value = {'Metal': .45, 'Ice': .5, 'Glass': .3}.get(d[1], .9); mt.use_backface_culling = True
        if len(d) > 2 and d[2]: p.inputs['Emission Color'].default_value = col; p.inputs['Emission Strength'].default_value = d[2]
        if len(d) > 3: p.inputs['Alpha'].default_value = d[3]; mt.surface_render_method = 'BLENDED'
        me.materials.append(mt); n = sum(len(f.vertices) - 2 for f in me.polygons); total += n; big = max(big, n)
        for v in V: lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(f'{pre}_{m}__{d[1]}', me))
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, pre + '.glb'), export_format='GLB', export_yup=True, export_texcoords=False)
    print(f'MODEL {name}: {total} tris, {len(G)} parts ({" ".join(G)}), {[round(v, 1) for v in lo]} .. {[round(v, 1) for v in hi]}'); return total


T = sum(export(name) for name in (sys.argv[1].split(',') if len(sys.argv) > 1 else MODELS))
print('unique', T)
